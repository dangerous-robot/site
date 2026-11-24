"""Tests for the decomposed researcher pipeline."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from pydantic_ai.models.test import TestModel

from researcher.planner import PlannedQuery, ResearchPlan, research_planner_agent
from researcher.scorer import ScoredCandidate, ScoredURLs, SearchCandidate, url_scorer_agent
from researcher.decomposed import (
    SCORER_DROP_REASON,
    ResearchOutput,
    _select_research_origins,
    decomposed_research,
    execute_searches,
)
from loop.errors import StepError
from orchestrator.entity_resolution import ResolvedEntity
from common.models import BlockedReason, EntityType, SubQuestion


class _AgentResult:
    """Minimal stand-in for pydantic_ai RunResult when patching agent.run."""
    def __init__(self, output):
        self.output = output


def _stub_sub_questions() -> list[SubQuestion]:
    return [
        SubQuestion(id="sq1", question="First sub-question?", rationale="covers axis 1"),
        SubQuestion(id="sq2", question="Second sub-question?", rationale="covers axis 2"),
        SubQuestion(id="sq3", question="What would falsify it?", rationale="counter", kind="counter-evidence"),
    ]


def _plan(queries: list[str], rationale: str = "ok") -> ResearchPlan:
    """A plan whose ``queries`` serve sq1, plus the counter-evidence sub-question's own query."""
    return ResearchPlan(
        sub_questions=_stub_sub_questions(),
        queries=[PlannedQuery(text=q, sub_question_id="sq1") for q in queries]
        + [PlannedQuery(text="counter query", sub_question_id="sq3")],
        rationale=rationale,
    )


def _make_cfg(
    max_initial_queries: int = 3,
    llm_concurrency: int = 8,
    max_sources: int = 12,
    research_timeout_s: float = 60.0,
):
    """Build a minimal VerifyConfig-like object for unit tests.

    ``model="test"`` resolves to pydantic-ai's TestModel: the default model
    needs a provider key, and an agent call a test forgot to patch must not
    reach a real provider.
    """
    from loop import VerifyConfig
    return VerifyConfig(
        model="test",
        max_initial_queries=max_initial_queries,
        llm_concurrency=llm_concurrency,
        max_sources=max_sources,
        research_timeout_s=research_timeout_s,
    )


# --------------------------------------------------------------------------- #
# Test 1: Research planner output shape                                         #
# --------------------------------------------------------------------------- #

@pytest.mark.asyncio
async def test_research_planner_output_shape() -> None:
    with research_planner_agent.override(
        model=TestModel(
            custom_output_args={
                "sub_questions": [
                    {"id": "sq1", "question": "Q1?", "rationale": "axis 1"},
                    {"id": "sq2", "question": "Q2?", "rationale": "axis 2"},
                    {"id": "sq3", "question": "What would falsify it?", "rationale": "counter", "kind": "counter-evidence"},
                ],
                "queries": [
                    {"text": "q1", "sub_question_id": "sq1"},
                    {"text": "q2", "sub_question_id": "sq2"},
                    {"text": "q3", "sub_question_id": "sq3"},
                ],
                "rationale": "test rationale",
            },
        )
    ):
        result = await research_planner_agent.run("test prompt")

    plan = result.output
    assert isinstance(plan, ResearchPlan)
    assert len(plan.queries) > 0
    assert len(plan.sub_questions) >= 2
    assert [sq.kind for sq in plan.sub_questions] == ["coverage", "coverage", "counter-evidence"]
    assert isinstance(plan.rationale, str)
    assert len(plan.rationale) > 0


# --------------------------------------------------------------------------- #
# Test 2: Research planner cap enforcement                                       #
# --------------------------------------------------------------------------- #

@pytest.mark.asyncio
async def test_research_planner_cap_enforcement() -> None:
    """decomposed_research must truncate to max_initial_queries even if the model
    returns more queries."""
    six_queries = [f"query_{i}" for i in range(6)]
    cfg = _make_cfg(max_initial_queries=3)

    six_plan = _plan(six_queries, "many queries")

    captured_queries: list[list[str]] = []

    async def fake_execute_searches(queries, client, **_kwargs):
        captured_queries.append(list(queries))
        return []

    with (
        patch.object(research_planner_agent, "run", new=AsyncMock(return_value=_AgentResult(six_plan))),
        patch("researcher.decomposed.execute_searches", side_effect=fake_execute_searches),
    ):
        sem = asyncio.Semaphore(8)
        async with httpx.AsyncClient() as client:
            ro = await decomposed_research("test claim", "TestEntity", cfg, sem, client)
        kept = ro.urls
        errors = ro.errors

    # The planner returned 6 queries; hard-truncation must cap them at 3.
    assert len(captured_queries) == 1
    assert len(captured_queries[0]) == 3, (
        f"Expected 3 queries after truncation, got {len(captured_queries[0])}"
    )
    # The counter-evidence sub-question's query, last in the plan, survives the cap.
    assert captured_queries[0] == ["query_0", "query_1", "counter query"]
    assert isinstance(kept, list)
    assert isinstance(errors, list)


# --------------------------------------------------------------------------- #
# Test 3: URL scorer output shape                                               #
# --------------------------------------------------------------------------- #

@pytest.mark.asyncio
async def test_url_scorer_output_shape() -> None:
    with url_scorer_agent.override(
        model=TestModel(
            custom_output_args={
                "kept": [{"number": 1, "addresses": ["sq1"]}],
                "dropped": [2],
                "rationale": "test scoring",
            },
        )
    ):
        result = await url_scorer_agent.run("test prompt")

    scored = result.output
    assert isinstance(scored, ScoredURLs)
    assert all(isinstance(c, ScoredCandidate) for c in scored.kept)
    assert isinstance(scored.dropped, list)
    assert isinstance(scored.rationale, str)
    assert len(scored.rationale) > 0


# --------------------------------------------------------------------------- #
# Test 4: execute_searches deduplication                                        #
# --------------------------------------------------------------------------- #

@pytest.mark.asyncio
async def test_execute_searches_deduplication() -> None:
    """Same URL returned by two queries appears only once in the result."""
    shared_result = [{"url": "https://shared.com/article", "title": "Shared", "snippet": "snippet"}]

    with patch("researcher.decomposed.search_brave", new=AsyncMock(return_value=shared_result)):
        async with httpx.AsyncClient() as client:
            candidates = await execute_searches(["q1", "q2"], client)

    assert len(candidates) == 1
    assert candidates[0].url == "https://shared.com/article"
    assert isinstance(candidates[0], SearchCandidate)


# --------------------------------------------------------------------------- #
# Test 5: decomposed_research step sequencing                                   #
# --------------------------------------------------------------------------- #

@pytest.mark.asyncio
async def test_decomposed_research_step_sequencing() -> None:
    """decomposed_research returns the scorer's kept ScoredCandidate list."""
    cfg = _make_cfg(max_initial_queries=3)

    fake_candidates = [
        SearchCandidate(url="https://a.com", title="A", snippet="a", from_query="q1"),
        SearchCandidate(url="https://b.com", title="B", snippet="b", from_query="q1"),
        SearchCandidate(url="https://c.com", title="C", snippet="c", from_query="q2"),
    ]
    kept = [
        ScoredCandidate(number=1, addresses=["sq1"]),
        ScoredCandidate(number=2, addresses=["sq1", "sq2"]),
    ]

    fake_plan = _plan(["q1", "q2"], "good queries")
    fake_scored = ScoredURLs(kept=kept, dropped=[3], rationale="a and b are better")

    with (
        patch.object(research_planner_agent, "run", new=AsyncMock(return_value=_AgentResult(fake_plan))),
        patch.object(url_scorer_agent, "run", new=AsyncMock(return_value=_AgentResult(fake_scored))),
        patch("researcher.decomposed.execute_searches", new=AsyncMock(return_value=fake_candidates)),
    ):
        sem = asyncio.Semaphore(8)
        async with httpx.AsyncClient() as client:
            ro = await decomposed_research("test claim", "TestEntity", cfg, sem, client)

    assert isinstance(ro.urls, list)
    assert set(ro.urls) == {"https://a.com", "https://b.com"}
    assert ro.url_addresses["https://b.com"] == ["sq1", "sq2"]
    assert ro.errors == []


# --------------------------------------------------------------------------- #
# Test 6: Semaphore bounds concurrency                                          #
# --------------------------------------------------------------------------- #

@pytest.mark.asyncio
async def test_semaphore_bounds_concurrency() -> None:
    """No more than 3 LLM calls (planner + scorer) execute simultaneously
    when using Semaphore(3) across 10 concurrent decomposed_research calls."""
    max_concurrent = 0
    current_concurrent = 0
    lock = asyncio.Lock()

    fake_plan = _plan(["q1", "q2"], "ok")
    fake_scored = ScoredURLs(
        kept=[ScoredCandidate(number=1, addresses=["sq1"])],
        dropped=[],
        rationale="good",
    )
    fake_candidates = [
        SearchCandidate(url="https://x.com", title="X", snippet="x", from_query="q1"),
    ]

    async def counting_planner_run(*args, **kwargs):
        nonlocal max_concurrent, current_concurrent
        async with lock:
            current_concurrent += 1
            if current_concurrent > max_concurrent:
                max_concurrent = current_concurrent
        await asyncio.sleep(0.05)  # hold so concurrent entries overlap
        async with lock:
            current_concurrent -= 1
        return _AgentResult(fake_plan)

    async def counting_scorer_run(*args, **kwargs):
        nonlocal max_concurrent, current_concurrent
        async with lock:
            current_concurrent += 1
            if current_concurrent > max_concurrent:
                max_concurrent = current_concurrent
        await asyncio.sleep(0.05)
        async with lock:
            current_concurrent -= 1
        return _AgentResult(fake_scored)

    cfg = _make_cfg(max_initial_queries=2)
    sem = asyncio.Semaphore(3)

    async def run_one():
        async with httpx.AsyncClient() as client:
            return await decomposed_research("claim", "Entity", cfg, sem, client)

    with (
        patch.object(research_planner_agent, "run", side_effect=counting_planner_run),
        patch.object(url_scorer_agent, "run", side_effect=counting_scorer_run),
        patch("researcher.decomposed.execute_searches", new=AsyncMock(return_value=fake_candidates)),
    ):
        await asyncio.gather(*[run_one() for _ in range(10)])

    assert max_concurrent <= 3, (
        f"Expected at most 3 concurrent LLM calls, observed {max_concurrent}"
    )


# --------------------------------------------------------------------------- #
# Item A tests: scorer fallback behavior                                        #
# --------------------------------------------------------------------------- #

@pytest.mark.asyncio
async def test_scorer_drops_all_returns_empty() -> None:
    """When the scorer returns kept=[], decomposed_research returns ([], errors, trace)
    with a scorer_dropped_all StepError and trace["scorer_dropped_all"] == True."""
    cfg = _make_cfg(max_initial_queries=3)

    fake_candidates = [
        SearchCandidate(url="https://a.com", title="A", snippet="a", from_query="q1"),
        SearchCandidate(url="https://b.com", title="B", snippet="b", from_query="q1"),
    ]
    fake_plan = _plan(["q1"], "ok")
    fake_scored = ScoredURLs(kept=[], dropped=[1, 2], rationale="all irrelevant")

    with (
        patch.object(research_planner_agent, "run", new=AsyncMock(return_value=_AgentResult(fake_plan))),
        patch.object(url_scorer_agent, "run", new=AsyncMock(return_value=_AgentResult(fake_scored))),
        patch("researcher.decomposed.execute_searches", new=AsyncMock(return_value=fake_candidates)),
    ):
        sem = asyncio.Semaphore(8)
        async with httpx.AsyncClient() as client:
            ro = await decomposed_research("test claim", "TestEntity", cfg, sem, client)

    assert ro.urls == [], f"Expected empty urls list, got {ro.urls}"
    assert ro.trace.get("scorer_dropped_all") is True, "trace['scorer_dropped_all'] should be True"
    scorer_drop_errors = [e for e in ro.errors if e.error_type == "scorer_dropped_all"]
    assert len(scorer_drop_errors) == 1, f"Expected one scorer_dropped_all error, got {scorer_drop_errors}"
    assert "2" in scorer_drop_errors[0].message, "Error message should reference candidate count"


# --------------------------------------------------------------------------- #
# Item C tests: parent_company injected into prompts                            #
# --------------------------------------------------------------------------- #

@pytest.mark.asyncio
async def test_parent_company_injected_into_prompts() -> None:
    """When resolved_entity has parent_company='companies/anthropic', both the
    planner prompt and scorer prompt should contain 'Anthropic' (not the raw ref)."""
    cfg = _make_cfg(max_initial_queries=2)

    resolved = ResolvedEntity(
        entity_ref="products/claude",
        entity_name="Claude",
        entity_type=EntityType.PRODUCT,
        entity_description="An AI assistant by Anthropic",
        parent_company="companies/anthropic",
    )

    fake_candidates = [
        SearchCandidate(url="https://anthropic.com/claude", title="Claude", snippet="info", from_query="q1"),
    ]
    fake_plan = _plan(["q1", "q2"], "ok")
    fake_scored = ScoredURLs(
        kept=[ScoredCandidate(number=1, addresses=["sq1"])],
        dropped=[],
        rationale="relevant",
    )

    captured: dict = {}

    async def capture_planner(prompt, *args, **kwargs):
        captured["planner"] = prompt
        return _AgentResult(fake_plan)

    async def capture_scorer(prompt, *args, **kwargs):
        captured["scorer"] = prompt
        return _AgentResult(fake_scored)

    with (
        patch.object(research_planner_agent, "run", side_effect=capture_planner),
        patch.object(url_scorer_agent, "run", side_effect=capture_scorer),
        patch("researcher.decomposed.execute_searches", new=AsyncMock(return_value=fake_candidates)),
    ):
        sem = asyncio.Semaphore(8)
        async with httpx.AsyncClient() as client:
            await decomposed_research("test claim", "Claude", cfg, sem, client, resolved_entity=resolved)

    assert "Anthropic" in captured.get("planner", ""), (
        f"'Anthropic' not found in planner prompt: {captured.get('planner', '')!r}"
    )
    assert "Anthropic" in captured.get("scorer", ""), (
        f"'Anthropic' not found in scorer prompt: {captured.get('scorer', '')!r}"
    )
    assert "companies/anthropic" not in captured.get("planner", ""), "Raw ref should not appear in planner prompt"
    assert "companies/anthropic" not in captured.get("scorer", ""), "Raw ref should not appear in scorer prompt"


# --------------------------------------------------------------------------- #
# Item B tests: publisher quality hints                                         #
# --------------------------------------------------------------------------- #

def test_forum_domain_scores_low() -> None:
    """classify_url_publisher_quality returns 'forum' for a Reddit URL."""
    from common.publisher_quality import classify_url_publisher_quality
    result = classify_url_publisher_quality("https://reddit.com/r/MachineLearning/comments/abc123")
    assert result == "forum", f"Expected 'forum', got {result!r}"


# --------------------------------------------------------------------------- #
# Entity-exclude post-scorer filter (search_hints.exclude domain entries)      #
# --------------------------------------------------------------------------- #

@pytest.mark.asyncio
async def test_entity_exclude_drops_matching_domain_post_scorer() -> None:
    """A URL kept by the LLM scorer is still dropped when its host matches
    a domain-shaped entry in resolved_entity.search_hints.exclude."""
    from orchestrator.entity_resolution import SearchHints

    cfg = _make_cfg(max_initial_queries=2)
    resolved = ResolvedEntity(
        entity_ref="companies/treadlightlyai",
        entity_name="TreadLightly AI",
        entity_type=EntityType.COMPANY,
        entity_description="AI thinking tool.",
        website="https://treadlightly.ai",
        search_hints=SearchHints(include=[], exclude=["treadlightly.org", "off-roading"]),
    )

    fake_candidates = [
        SearchCandidate(url="https://treadlightly.ai/about", title="Canonical", snippet="", from_query="q1"),
        SearchCandidate(url="https://treadlightly.org/team", title="Wrong entity", snippet="", from_query="q1"),
    ]
    fake_plan = _plan(["q1"], "ok")
    fake_scored = ScoredURLs(
        kept=[
            ScoredCandidate(number=1, addresses=["sq1"]),
            ScoredCandidate(number=2, addresses=["sq1"]),
        ],
        dropped=[],
        rationale="LLM didn't catch the collision",
    )

    with (
        patch.object(research_planner_agent, "run", new=AsyncMock(return_value=_AgentResult(fake_plan))),
        patch.object(url_scorer_agent, "run", new=AsyncMock(return_value=_AgentResult(fake_scored))),
        patch("researcher.decomposed.execute_searches", new=AsyncMock(return_value=fake_candidates)),
    ):
        sem = asyncio.Semaphore(8)
        async with httpx.AsyncClient() as client:
            ro = await decomposed_research(
                "test claim", "TreadLightly AI", cfg, sem, client, resolved_entity=resolved,
            )

    assert ro.urls == ["https://treadlightly.ai/about"]
    assert "https://treadlightly.org/team" not in ro.url_addresses
    assert ro.trace.get("entity_exclude_dropped") == ["https://treadlightly.org/team"]


@pytest.mark.asyncio
async def test_website_and_avoid_render_in_scorer_prompt() -> None:
    """When resolved_entity has website + search_hints.exclude, both surface in the
    scorer prompt as disambiguation anchors."""
    from orchestrator.entity_resolution import SearchHints

    cfg = _make_cfg(max_initial_queries=2)
    resolved = ResolvedEntity(
        entity_ref="companies/treadlightlyai",
        entity_name="TreadLightly AI",
        entity_type=EntityType.COMPANY,
        entity_description="AI thinking tool.",
        website="https://treadlightly.ai",
        search_hints=SearchHints(include=[], exclude=["treadlightly.org"]),
    )
    fake_candidates = [
        SearchCandidate(url="https://x.example", title="x", snippet="x", from_query="q1"),
    ]
    fake_plan = _plan(["q1"], "ok")
    fake_scored = ScoredURLs(
        kept=[ScoredCandidate(number=1, addresses=["sq1"])],
        dropped=[],
        rationale="ok",
    )

    captured: dict = {}

    async def capture_scorer(prompt, *args, **kwargs):
        captured["scorer"] = prompt
        return _AgentResult(fake_scored)

    with (
        patch.object(research_planner_agent, "run", new=AsyncMock(return_value=_AgentResult(fake_plan))),
        patch.object(url_scorer_agent, "run", side_effect=capture_scorer),
        patch("researcher.decomposed.execute_searches", new=AsyncMock(return_value=fake_candidates)),
    ):
        sem = asyncio.Semaphore(8)
        async with httpx.AsyncClient() as client:
            await decomposed_research(
                "test claim", "TreadLightly AI", cfg, sem, client, resolved_entity=resolved,
            )

    prompt = captured.get("scorer", "")
    assert "Official website: https://treadlightly.ai" in prompt
    assert "treadlightly.org" in prompt


def test_primary_domain_classification() -> None:
    """classify_url_publisher_quality returns 'primary' for anthropic.com."""
    from common.publisher_quality import classify_url_publisher_quality
    result = classify_url_publisher_quality("https://anthropic.com/news/something")
    assert result == "primary", f"Expected 'primary', got {result!r}"


def test_publisher_quality_in_scorer_prompt() -> None:
    """build_scorer_prompt includes publisher_quality in the per-candidate text."""
    from researcher.scorer import build_scorer_prompt

    candidates = [
        SearchCandidate(url="https://reddit.com/r/ml/abc", title="Reddit post", snippet="discussion", from_query="q1", publisher_quality="forum"),
        SearchCandidate(url="https://anthropic.com/paper", title="Anthropic paper", snippet="research", from_query="q1", publisher_quality="primary"),
    ]
    prompt = build_scorer_prompt("TestEntity", "test claim", candidates, _stub_sub_questions())
    assert "publisher_quality" not in prompt.lower() or "Publisher quality:" in prompt, \
        "Expected the literal 'Publisher quality:' label in prompt"
    assert "Publisher quality: forum" in prompt, f"Expected 'Publisher quality: forum' in prompt:\n{prompt}"
    assert "Publisher quality: primary" in prompt, f"Expected 'Publisher quality: primary' in prompt:\n{prompt}"


# --------------------------------------------------------------------------- #
# Search-backend dispatch (RESEARCH_SEARCH_BACKEND)                             #
# --------------------------------------------------------------------------- #


class TestSearchBackendDispatch:
    """`execute_searches(..., backend=...)` routes to Brave or Tavily.

    Mirrors the contract laid out in
    ``docs/plans/completed/source-pool-expansion-tier1-search-backend.md``.
    """

    @pytest.mark.asyncio
    async def test_default_backend_calls_brave(self) -> None:
        """No env var, no kw-arg: Brave is called; Tavily is not."""
        brave_results = [{"url": "https://b.example", "title": "B", "snippet": "from-brave"}]
        with (
            patch("researcher.decomposed.search_brave", new=AsyncMock(return_value=brave_results)) as brave_mock,
            patch("researcher.decomposed.search_tavily", new=AsyncMock(return_value=[])) as tavily_mock,
        ):
            async with httpx.AsyncClient() as client:
                candidates = await execute_searches(["q1"], client)
        assert brave_mock.await_count == 1
        assert tavily_mock.await_count == 0
        assert [c.url for c in candidates] == ["https://b.example"]

    @pytest.mark.asyncio
    async def test_tavily_backend_calls_tavily(self, monkeypatch) -> None:
        """`backend='tavily'` routes through search_tavily and stamps origin."""
        monkeypatch.setenv("TAVILY_API_KEY", "k")
        tavily_results = [{"url": "https://t.example", "title": "T", "snippet": "from-tavily"}]
        acquisition: dict[str, dict] = {}
        with (
            patch("researcher.decomposed.search_brave", new=AsyncMock(return_value=[])) as brave_mock,
            patch("researcher.decomposed.search_tavily", new=AsyncMock(return_value=tavily_results)) as tavily_mock,
        ):
            async with httpx.AsyncClient() as client:
                candidates = await execute_searches(
                    ["q1"], client, backend="tavily", acquisition_out=acquisition,
                )
        assert tavily_mock.await_count == 1
        assert brave_mock.await_count == 0
        assert [c.url for c in candidates] == ["https://t.example"]
        assert acquisition == {
            "https://t.example": {"stage": "research", "origin": "tavily", "query": "q1"},
        }

    @pytest.mark.asyncio
    async def test_unknown_backend_falls_back_to_brave(self) -> None:
        """An unrecognized value logs and uses Brave; doesn't crash the pipeline."""
        brave_results = [{"url": "https://b.example", "title": "B", "snippet": "ok"}]
        with (
            patch("researcher.decomposed.search_brave", new=AsyncMock(return_value=brave_results)) as brave_mock,
            patch("researcher.decomposed.search_tavily", new=AsyncMock(return_value=[])) as tavily_mock,
        ):
            async with httpx.AsyncClient() as client:
                candidates = await execute_searches(["q1"], client, backend="duckduckgo")
        assert brave_mock.await_count == 1
        assert tavily_mock.await_count == 0
        assert candidates and candidates[0].url == "https://b.example"

    @pytest.mark.asyncio
    async def test_tavily_failure_falls_back_to_brave_per_query(self, monkeypatch) -> None:
        """Tavily raising for one query: Brave is called for that query.
        The acquisition entry records the actual origin (`brave`)."""
        monkeypatch.setenv("TAVILY_API_KEY", "k")
        brave_results = [{"url": "https://b.example", "title": "B", "snippet": "fallback"}]
        acquisition: dict[str, dict] = {}
        with (
            patch(
                "researcher.decomposed.search_tavily",
                new=AsyncMock(side_effect=RuntimeError("simulated outage")),
            ),
            patch(
                "researcher.decomposed.search_brave",
                new=AsyncMock(return_value=brave_results),
            ) as brave_mock,
        ):
            async with httpx.AsyncClient() as client:
                candidates = await execute_searches(
                    ["q1"], client, backend="tavily", acquisition_out=acquisition,
                )
        # Brave handled the fallback; acquisition reflects that.
        assert brave_mock.await_count == 1
        assert [c.url for c in candidates] == ["https://b.example"]
        assert acquisition == {
            "https://b.example": {"stage": "research", "origin": "brave", "query": "q1"},
        }

    @pytest.mark.asyncio
    async def test_tavily_rate_limit_emits_step_error_and_falls_back(self, monkeypatch) -> None:
        """A TavilyRateLimitError appends a `tavily_rate_limited` StepError
        and falls back to Brave for that query."""
        from researcher.tools.tavily import TavilyRateLimitError

        monkeypatch.setenv("TAVILY_API_KEY", "k")
        brave_results = [{"url": "https://b.example", "title": "B", "snippet": "fallback"}]
        errors: list[StepError] = []
        with (
            patch(
                "researcher.decomposed.search_tavily",
                new=AsyncMock(side_effect=TavilyRateLimitError("limit hit")),
            ),
            patch(
                "researcher.decomposed.search_brave",
                new=AsyncMock(return_value=brave_results),
            ),
        ):
            async with httpx.AsyncClient() as client:
                candidates = await execute_searches(
                    ["q1"], client, backend="tavily", errors_out=errors,
                )
        assert [c.url for c in candidates] == ["https://b.example"]
        rate_errs = [e for e in errors if e.error_type == "tavily_rate_limited"]
        assert len(rate_errs) == 1
        assert rate_errs[0].step == "research"

    @pytest.mark.asyncio
    async def test_tavily_with_no_api_key_falls_back(self, monkeypatch) -> None:
        """`backend='tavily'` with no key: every query falls back to Brave."""
        monkeypatch.delenv("TAVILY_API_KEY", raising=False)
        brave_results = [{"url": "https://b.example", "title": "B", "snippet": "ok"}]

        # search_tavily raises RuntimeError("TAVILY_API_KEY is not set")
        async def _real_tavily(*args, **kwargs):
            raise RuntimeError("TAVILY_API_KEY is not set")

        acquisition: dict[str, dict] = {}
        with (
            patch("researcher.decomposed.search_tavily", new=AsyncMock(side_effect=_real_tavily)),
            patch("researcher.decomposed.search_brave", new=AsyncMock(return_value=brave_results)) as brave_mock,
        ):
            async with httpx.AsyncClient() as client:
                candidates = await execute_searches(
                    ["q1", "q2"], client, backend="tavily", acquisition_out=acquisition,
                )
        # Both queries fell back to Brave.
        assert brave_mock.await_count == 2
        # All acquisition entries must reflect Brave as origin.
        assert candidates  # non-empty
        for entry in acquisition.values():
            assert entry["origin"] == "brave"


class TestVerifyConfigSearchBackend:
    """`VerifyConfig.search_backend` reads RESEARCH_SEARCH_BACKEND at construction."""

    def test_default_is_tavily(self, monkeypatch) -> None:
        monkeypatch.delenv("RESEARCH_SEARCH_BACKEND", raising=False)
        from loop import VerifyConfig
        assert VerifyConfig().search_backend == "tavily"

    def test_env_var_overrides_default(self, monkeypatch) -> None:
        monkeypatch.setenv("RESEARCH_SEARCH_BACKEND", "brave")
        from loop import VerifyConfig
        assert VerifyConfig().search_backend == "brave"

    def test_explicit_kwarg_wins(self, monkeypatch) -> None:
        """Explicit kwarg should beat the env var (tests can pin behavior)."""
        monkeypatch.setenv("RESEARCH_SEARCH_BACKEND", "brave")
        from loop import VerifyConfig
        assert VerifyConfig(search_backend="tavily").search_backend == "tavily"


@pytest.mark.asyncio
async def test_decomposed_research_writes_acquisition_trace() -> None:
    """`decomposed_research` populates `out.trace["acquisition"]` with one
    `{stage, origin, query}` entry per kept URL. Load-bearing for the
    audit-sidecar graft in `_write_audit_sidecar`."""
    cfg = _make_cfg(max_initial_queries=2)

    async def fake_execute(queries, client, *, backend, acquisition_out, errors_out, **_kw):
        # Simulate the dispatcher writing into acquisition_out.
        acquisition_out["https://a.com"] = {"stage": "research", "origin": backend, "query": queries[0]}
        acquisition_out["https://b.com"] = {"stage": "research", "origin": backend, "query": queries[0]}
        return [
            SearchCandidate(url="https://a.com", title="A", snippet="a", from_query=queries[0]),
            SearchCandidate(url="https://b.com", title="B", snippet="b", from_query=queries[0]),
        ]

    fake_plan = _plan(["q1"], "ok")
    fake_scored = ScoredURLs(
        kept=[
            ScoredCandidate(number=1, addresses=["sq1"]),
            ScoredCandidate(number=2, addresses=["sq1"]),
        ],
        dropped=[],
        rationale="all good",
    )
    with (
        patch.object(research_planner_agent, "run", new=AsyncMock(return_value=_AgentResult(fake_plan))),
        patch.object(url_scorer_agent, "run", new=AsyncMock(return_value=_AgentResult(fake_scored))),
        patch("researcher.decomposed.execute_searches", side_effect=fake_execute),
    ):
        sem = asyncio.Semaphore(8)
        async with httpx.AsyncClient() as client:
            ro = await decomposed_research("test claim", "TestEntity", cfg, sem, client)

    acquisition = ro.trace.get("acquisition")
    assert isinstance(acquisition, dict)
    assert acquisition["https://a.com"] == {"stage": "research", "origin": "tavily", "query": "q1"}
    assert acquisition["https://b.com"] == {"stage": "research", "origin": "tavily", "query": "q1"}


# --------------------------------------------------------------------------- #
# Path 2 — academic-API dispatch (arXiv selector + execute_searches wiring)    #
# --------------------------------------------------------------------------- #


class TestSelectResearchOrigins:
    """``_select_research_origins`` decides which academic origins fire.

    The general-web spine (Brave/Tavily) is dispatched independently via
    ``cfg.search_backend`` and is not part of the returned list -- the
    selector only governs academic origins.
    """

    def test_tagged_topic_with_arxiv_enabled_includes_arxiv(self) -> None:
        """An academic topic + ``arxiv`` in research_origins activates arXiv."""
        from loop import VerifyConfig
        cfg = VerifyConfig(research_origins=["tavily", "arxiv"])
        assert _select_research_origins(cfg, ["ai-safety"]) == ["arxiv"]

    def test_untagged_topic_excludes_arxiv(self) -> None:
        """A non-academic topic returns no academic origins, even when
        ``arxiv`` is in ``research_origins``."""
        from loop import VerifyConfig
        cfg = VerifyConfig(research_origins=["tavily", "arxiv"])
        assert _select_research_origins(cfg, ["data-privacy"]) == []

    def test_empty_topics_excludes_arxiv(self) -> None:
        """No criterion context (e.g., ``dr draft --entity``) keeps academic
        origins off; the operator can re-run dr draft --claim --force once a
        ``criteria_slug`` exists."""
        from loop import VerifyConfig
        cfg = VerifyConfig(research_origins=["tavily", "arxiv"])
        assert _select_research_origins(cfg, []) == []

    def test_arxiv_disabled_in_config_excludes_arxiv(self) -> None:
        """Explicit ``research_origins=['tavily']`` keeps arXiv off even on
        an academic topic. (The shipped default now includes ``arxiv``;
        operators opt out by overriding this list.)"""
        from loop import VerifyConfig
        cfg = VerifyConfig(research_origins=["tavily"])
        assert _select_research_origins(cfg, ["ai-safety"]) == []

    def test_general_web_origins_filtered_out(self) -> None:
        """``brave`` / ``tavily`` are dispatched via ``cfg.search_backend``
        and never appear in the selector's output, even when present in
        ``research_origins``."""
        from loop import VerifyConfig
        cfg = VerifyConfig(research_origins=["brave", "tavily", "arxiv"])
        assert _select_research_origins(cfg, ["ai-safety"]) == ["arxiv"]


class TestExecuteSearchesArxivDispatch:
    """``execute_searches`` fans out academic origins alongside the spine.

    The spine fires for every query regardless of ``extra_origins``; the
    selector's job is to decide whether arxiv (or, in Tier 2, S2 /
    OpenAlex) ALSO fires. Within a call, the first contributor of a
    canonical URL claims its acquisition entry.
    """

    @pytest.mark.asyncio
    async def test_arxiv_dispatched_when_in_extra_origins(self) -> None:
        """``extra_origins=['arxiv']`` runs the arxiv tool once per
        query; spine still runs."""
        spine_results = [{"url": "https://b.example", "title": "B", "snippet": "spine"}]
        arxiv_results = [
            {
                "url": "https://arxiv.org/abs/2106.04560",
                "title": "Carbon",
                "snippet": "abstract",
                "paper_id": "2106.04560",
                "raw_content": None,
            }
        ]
        acquisition: dict[str, dict] = {}
        with (
            patch(
                "researcher.decomposed.search_brave",
                new=AsyncMock(return_value=spine_results),
            ) as brave_mock,
            patch(
                "researcher.decomposed.search_arxiv",
                new=AsyncMock(return_value=arxiv_results),
            ) as arxiv_mock,
        ):
            async with httpx.AsyncClient() as client:
                candidates = await execute_searches(
                    ["q1"], client,
                    backend="brave",
                    extra_origins=["arxiv"],
                    acquisition_out=acquisition,
                )
        assert brave_mock.await_count == 1
        assert arxiv_mock.await_count == 1
        urls = {c.url for c in candidates}
        assert "https://b.example" in urls
        assert "https://arxiv.org/abs/2106.04560" in urls
        assert acquisition["https://b.example"] == {
            "stage": "research", "origin": "brave", "query": "q1",
        }
        assert acquisition["https://arxiv.org/abs/2106.04560"] == {
            "stage": "research",
            "origin": "arxiv",
            "query": "q1",
            "paper_id": "2106.04560",
        }

    @pytest.mark.asyncio
    async def test_arxiv_skipped_when_extra_origins_empty(self) -> None:
        """Empty ``extra_origins`` keeps arxiv off; spine still runs."""
        spine_results = [{"url": "https://b.example", "title": "B", "snippet": "ok"}]
        with (
            patch(
                "researcher.decomposed.search_brave",
                new=AsyncMock(return_value=spine_results),
            ) as brave_mock,
            patch(
                "researcher.decomposed.search_arxiv",
                new=AsyncMock(return_value=[]),
            ) as arxiv_mock,
        ):
            async with httpx.AsyncClient() as client:
                candidates = await execute_searches(["q1"], client, backend="brave")
        assert brave_mock.await_count == 1
        assert arxiv_mock.await_count == 0
        assert [c.url for c in candidates] == ["https://b.example"]

    @pytest.mark.asyncio
    async def test_arxiv_no_results_records_tool_outcome(self) -> None:
        """Empty arxiv results append a ``no_results`` entry to
        ``tool_outcomes_out`` -- not a StepError."""
        spine_results = [{"url": "https://b.example", "title": "B", "snippet": "ok"}]
        outcomes: list[dict] = []
        errors: list[StepError] = []
        with (
            patch(
                "researcher.decomposed.search_brave",
                new=AsyncMock(return_value=spine_results),
            ),
            patch(
                "researcher.decomposed.search_arxiv",
                new=AsyncMock(return_value=[]),
            ),
        ):
            async with httpx.AsyncClient() as client:
                await execute_searches(
                    ["q1"], client,
                    backend="brave",
                    extra_origins=["arxiv"],
                    tool_outcomes_out=outcomes,
                    errors_out=errors,
                )
        assert outcomes == [{"tool": "arxiv", "query": "q1", "outcome": "no_results"}]
        assert errors == []

    @pytest.mark.asyncio
    async def test_arxiv_timeout_emits_step_error(self) -> None:
        """``httpx.ReadTimeout`` from arxiv maps to
        ``StepError(error_type='timeout')``; spine results still flow."""
        spine_results = [{"url": "https://b.example", "title": "B", "snippet": "ok"}]
        errors: list[StepError] = []
        with (
            patch(
                "researcher.decomposed.search_brave",
                new=AsyncMock(return_value=spine_results),
            ),
            patch(
                "researcher.decomposed.search_arxiv",
                new=AsyncMock(side_effect=httpx.ReadTimeout("slow")),
            ),
        ):
            async with httpx.AsyncClient() as client:
                candidates = await execute_searches(
                    ["q1"], client,
                    backend="brave",
                    extra_origins=["arxiv"],
                    errors_out=errors,
                )
        assert [c.url for c in candidates] == ["https://b.example"]
        timeout_errs = [e for e in errors if e.error_type == "timeout"]
        assert len(timeout_errs) == 1
        assert timeout_errs[0].step == "research"

    @pytest.mark.asyncio
    async def test_arxiv_http_error_emits_step_error(self) -> None:
        """``httpx.HTTPStatusError`` from arxiv maps to
        ``StepError(error_type='http_error')``."""
        spine_results = [{"url": "https://b.example", "title": "B", "snippet": "ok"}]
        errors: list[StepError] = []

        # Simulate raise_for_status path inside search_arxiv.
        fake_response = httpx.Response(503, text="boom")
        fake_request = httpx.Request("GET", "https://export.arxiv.org/api/query")
        http_err = httpx.HTTPStatusError(
            "503 Service Unavailable", request=fake_request, response=fake_response,
        )
        with (
            patch(
                "researcher.decomposed.search_brave",
                new=AsyncMock(return_value=spine_results),
            ),
            patch(
                "researcher.decomposed.search_arxiv",
                new=AsyncMock(side_effect=http_err),
            ),
        ):
            async with httpx.AsyncClient() as client:
                await execute_searches(
                    ["q1"], client,
                    backend="brave",
                    extra_origins=["arxiv"],
                    errors_out=errors,
                )
        http_errs = [e for e in errors if e.error_type == "http_error"]
        assert len(http_errs) == 1


@pytest.mark.asyncio
async def test_topics_flow_through_to_select_research_origins() -> None:
    """End-to-end: ``topics`` provided to ``decomposed_research`` reaches
    ``_select_research_origins``. Load-bearing for Path 2 -- if this
    breaks, arxiv silently never fires even when configured."""
    from loop import VerifyConfig

    cfg = VerifyConfig(model="test", research_origins=["tavily", "arxiv"], max_initial_queries=2)

    # No-op execute_searches to skip the actual search call.
    async def _noop_execute(queries, client, **_kw):
        return []

    fake_plan = _plan(["q1"], "ok")

    captured_topics: list[list[str]] = []

    def _spy_selector(_cfg, topics):
        captured_topics.append(list(topics))
        return ["arxiv"]

    with (
        patch.object(research_planner_agent, "run", new=AsyncMock(return_value=_AgentResult(fake_plan))),
        patch("researcher.decomposed.execute_searches", side_effect=_noop_execute),
        patch("researcher.decomposed._select_research_origins", side_effect=_spy_selector),
    ):
        sem = asyncio.Semaphore(8)
        async with httpx.AsyncClient() as client:
            await decomposed_research(
                "test claim", "TestEntity", cfg, sem, client,
                topics=["ai-safety", "industry-analysis"],
            )

    assert captured_topics == [["ai-safety", "industry-analysis"]]


@pytest.mark.asyncio
async def test_topics_default_to_empty_when_unset() -> None:
    """``decomposed_research`` accepts ``topics=None`` (back-compat for
    callers like the onboard light-research path)
    and renders it as an empty list to the selector."""
    from loop import VerifyConfig

    cfg = VerifyConfig(model="test", research_origins=["tavily", "arxiv"], max_initial_queries=2)

    async def _noop_execute(queries, client, **_kw):
        return []

    fake_plan = _plan(["q1"], "ok")

    captured: list[list[str]] = []

    def _spy_selector(_cfg, topics):
        captured.append(list(topics))
        return []

    with (
        patch.object(research_planner_agent, "run", new=AsyncMock(return_value=_AgentResult(fake_plan))),
        patch("researcher.decomposed.execute_searches", side_effect=_noop_execute),
        patch("researcher.decomposed._select_research_origins", side_effect=_spy_selector),
    ):
        sem = asyncio.Semaphore(8)
        async with httpx.AsyncClient() as client:
            await decomposed_research("test claim", "TestEntity", cfg, sem, client)

    assert captured == [[]]


# --------------------------------------------------------------------------- #
# Entity metadata: legal_name injected into scorer prompt                     #
# --------------------------------------------------------------------------- #

def test_legal_name_injected_into_scorer_prompt() -> None:
    """build_scorer_prompt emits a `Legal name:` line when populated."""
    from researcher.scorer import build_scorer_prompt

    candidates = [
        SearchCandidate(url="https://openai.com/about", title="About OpenAI", snippet="info", from_query="q1"),
    ]
    prompt = build_scorer_prompt(
        "ChatGPT",
        "test claim",
        candidates,
        _stub_sub_questions(),
        legal_name="OpenAI, LLC",
    )
    assert "Legal name: OpenAI, LLC" in prompt, (
        f"Expected 'Legal name: OpenAI, LLC' in prompt:\n{prompt}"
    )


def test_legal_name_absent_no_line_in_prompt() -> None:
    """build_scorer_prompt omits the `Legal name:` line when the field is None."""
    from researcher.scorer import build_scorer_prompt

    candidates = [
        SearchCandidate(url="https://example.com", title="X", snippet="x", from_query="q1"),
    ]
    prompt = build_scorer_prompt(
        "TestEntity",
        "test claim",
        candidates,
        _stub_sub_questions(),
    )
    assert "Legal name:" not in prompt, (
        f"Did not expect a 'Legal name:' line when legal_name is None:\n{prompt}"
    )


# --------------------------------------------------------------------------- #
# Entity metadata: founded injected into scorer prompt                        #
# --------------------------------------------------------------------------- #

def test_founded_in_scorer_prompt_when_populated() -> None:
    """build_scorer_prompt emits a `Founded:` line when populated."""
    from researcher.scorer import build_scorer_prompt

    candidates = [
        SearchCandidate(url="https://anthropic.com/about", title="About", snippet="info", from_query="q1"),
    ]
    prompt = build_scorer_prompt(
        "Anthropic",
        "test claim",
        candidates,
        _stub_sub_questions(),
        founded=2021,
    )
    assert "Founded: 2021" in prompt, (
        f"Expected 'Founded: 2021' in prompt:\n{prompt}"
    )


def test_founded_omitted_from_scorer_prompt_when_unset() -> None:
    """build_scorer_prompt omits the `Founded:` line when founded is None."""
    from researcher.scorer import build_scorer_prompt

    candidates = [
        SearchCandidate(url="https://example.com", title="X", snippet="x", from_query="q1"),
    ]
    prompt = build_scorer_prompt(
        "TestEntity",
        "test claim",
        candidates,
        _stub_sub_questions(),
    )
    assert "Founded:" not in prompt, (
        f"Did not expect a 'Founded:' line when founded is None:\n{prompt}"
    )


@pytest.mark.asyncio
async def test_execute_searches_keeps_arxiv_abs_and_html_apart() -> None:
    """Search dedup stays page-exact; the abs page holds only the abstract."""
    results = [
        {"url": "https://arxiv.org/abs/2502.12447", "title": "A", "snippet": "a"},
        {"url": "https://arxiv.org/html/2502.12447v1", "title": "H", "snippet": "h"},
    ]
    with patch("researcher.decomposed.search_brave", new=AsyncMock(return_value=results)):
        async with httpx.AsyncClient() as client:
            candidates = await execute_searches(["q1"], client)

    assert [c.url for c in candidates] == [r["url"] for r in results]


async def _exclude_run(
    entity_name: str, website: str, exclude: list[str], urls: list[str],
    parent_company: str | None = None, repo_root: str = "",
):
    from orchestrator.entity_resolution import SearchHints

    cfg = _make_cfg(max_initial_queries=2)
    cfg.repo_root = repo_root
    resolved = ResolvedEntity(
        entity_ref="products/x",
        entity_name=entity_name,
        entity_type=EntityType.PRODUCT,
        entity_description="",
        website=website,
        parent_company=parent_company,
        search_hints=SearchHints(include=[], exclude=exclude),
    )
    fake_candidates = [
        SearchCandidate(url=u, title="t", snippet="", from_query="q1") for u in urls
    ]
    fake_scored = ScoredURLs(
        kept=[ScoredCandidate(number=i, addresses=["sq1"]) for i in range(1, len(urls) + 1)],
        dropped=[],
        rationale="kept all",
    )
    with (
        patch.object(research_planner_agent, "run", new=AsyncMock(return_value=_AgentResult(_plan(["q1"], "ok")))),
        patch.object(url_scorer_agent, "run", new=AsyncMock(return_value=_AgentResult(fake_scored))),
        patch("researcher.decomposed.execute_searches", new=AsyncMock(return_value=fake_candidates)),
    ):
        async with httpx.AsyncClient() as client:
            return await decomposed_research(
                "test claim", entity_name, cfg, asyncio.Semaphore(8), client,
                resolved_entity=resolved,
            )


@pytest.mark.asyncio
async def test_entity_exclude_spares_entity_profile_url() -> None:
    own = "https://www.linkedin.com/posts/earthly-insight_responsibility-activity-1"
    other = "https://www.linkedin.com/posts/earth-insight_other-activity-2"
    site = "https://earthlyinsight.com/about"
    ro = await _exclude_run(
        "Earthly Insight", "https://earthlyinsight.com", ["linkedin.com"], [own, other, site]
    )
    # The entity's own website ranks first; the spared post follows.
    assert ro.urls == [site, own]
    assert ro.trace["entity_exclude_spared"] == [own]
    assert ro.trace["entity_exclude_dropped"] == [other]


@pytest.mark.asyncio
async def test_entity_exclude_spares_parent_company_profile_url(tmp_path) -> None:
    companies = tmp_path / "research" / "entities" / "companies"
    companies.mkdir(parents=True)
    (companies / "infomaniak.md").write_text(
        "---\nname: Infomaniak\ntype: company\nwebsite: https://www.infomaniak.com\n---\n",
        encoding="utf-8",
    )
    parent_post = "https://www.linkedin.com/posts/infomaniak_euria-activity-1"
    ro = await _exclude_run(
        "Euria", "https://euria.infomaniak.com", ["linkedin.com"], [parent_post],
        parent_company="companies/infomaniak", repo_root=str(tmp_path),
    )
    assert ro.trace["entity_exclude_spared"] == [parent_post]
    assert ro.urls == [parent_post]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("entity_name", "website", "exclude", "url"),
    [
        ("Gemini", "https://gemini.google.com", "gemini.com", "https://www.gemini.com/gemini-dollar"),
        ("ChatGPT", "https://chatgpt.com", "apps.apple.com", "https://apps.apple.com/us/app/chatgpt/id6448311069"),
        ("Claude", "https://claude.ai", "anthropic.com", "https://www.anthropic.com/claude"),
    ],
)
async def test_entity_exclude_still_drops_entity_file_excludes(entity_name, website, exclude, url) -> None:
    ro = await _exclude_run(entity_name, website, [exclude], [url, f"{website}/about"])
    assert ro.urls == [f"{website}/about"]
    assert ro.trace["entity_exclude_dropped"] == [url]
    assert "entity_exclude_spared" not in ro.trace


# --------------------------------------------------------------------------- #
# Kept-URL ranking: entity host, then score, then scorer position              #
# --------------------------------------------------------------------------- #

async def _scored_run(kept: list[dict], resolved: ResolvedEntity | None):
    """Run decomposed_research with the scorer scripted through TestModel.

    Each ``kept`` entry names its candidate by ``url`` for readability; the
    scorer reply carries the candidate's number in its place.
    """
    urls = [k["url"] for k in kept]
    fake_candidates = [
        SearchCandidate(url=u, title="t", snippet="", from_query="q1") for u in urls
    ]
    reply = [
        {"number": n, **{k: v for k, v in entry.items() if k != "url"}}
        for n, entry in enumerate(kept, start=1)
    ]
    scorer_model = TestModel(
        custom_output_args={"kept": reply, "dropped": [], "rationale": "scored"},
    )
    with (
        patch.object(research_planner_agent, "run", new=AsyncMock(return_value=_AgentResult(_plan(["q1"], "ok")))),
        patch("researcher.decomposed.resolve_model", return_value=scorer_model),
        patch("researcher.decomposed.execute_searches", new=AsyncMock(return_value=fake_candidates)),
    ):
        async with httpx.AsyncClient() as client:
            return await decomposed_research(
                "test claim", resolved.entity_name if resolved else "Entity",
                _make_cfg(max_initial_queries=2), asyncio.Semaphore(8), client,
                resolved_entity=resolved,
            )


@pytest.mark.asyncio
async def test_kept_urls_ordered_entity_host_then_score() -> None:
    brave = "https://brave.com/blog/ecosia"
    generic = "https://generic.example/a"
    other = "https://other.example/b"
    parent = "https://cloud.google.com/sustainability"
    resolved = ResolvedEntity(
        entity_ref="products/brave",
        entity_name="Brave",
        entity_type=EntityType.PRODUCT,
        entity_description="",
        website="https://brave.com",
        parent_company="companies/google",
    )
    ro = await _scored_run(
        [
            {"url": generic, "addresses": ["sq1"], "score": 5},
            {"url": brave, "addresses": ["sq1"], "score": 3},
            {"url": other, "addresses": ["sq2"], "score": 4},
            {"url": parent, "addresses": ["sq2"], "score": 4},
        ],
        resolved,
    )
    # The parent company's host gets no boost: it ranks by score with the rest.
    assert ro.urls == [brave, generic, other, parent]


@pytest.mark.asyncio
async def test_kept_urls_without_resolved_entity_rank_by_score_then_position() -> None:
    ro = await _scored_run(
        [
            {"url": "https://a.example", "addresses": ["sq1"], "score": 3},
            {"url": "https://b.example", "addresses": ["sq1"], "score": 5},
            {"url": "https://c.example", "addresses": ["sq1"], "score": 3},
        ],
        None,
    )
    assert ro.urls == ["https://b.example", "https://a.example", "https://c.example"]


@pytest.mark.asyncio
async def test_unusual_scores_validate_and_keep_scorer_tags() -> None:
    """A small model's out-of-range or non-numeric score must not fail validation.

    A failure would retry and then fall back to every candidate tagged with
    every sub-question, losing the scorer's tags.
    """
    ro = await _scored_run(
        [
            {"url": "https://two.example", "addresses": ["sq1"], "score": 2},
            {"url": "https://seven.example", "addresses": ["sq2"], "score": 7},
            {"url": "https://high.example", "addresses": ["sq1"], "score": "high"},
            {"url": "https://none.example", "addresses": ["sq2"]},
        ],
        None,
    )
    assert ro.urls == [
        "https://seven.example", "https://high.example", "https://none.example", "https://two.example",
    ]
    assert not [e for e in ro.errors if e.error_type == "model_error"]
    assert ro.url_addresses == {
        "https://two.example": ["sq1"],
        "https://seven.example": ["sq2"],
        "https://high.example": ["sq1"],
        "https://none.example": ["sq2"],
    }


@pytest.mark.asyncio
async def test_same_page_candidates_merge_and_keep_the_highest_score() -> None:
    c = [
        SearchCandidate(url="https://p.example/x", title="X", snippet="x", from_query="q1"),
        SearchCandidate(url="https://q.example/y", title="Y", snippet="y", from_query="q1"),
        SearchCandidate(url="https://www.p.example/x/", title="X2", snippet="x", from_query="q1"),
    ]
    reply = {
        "kept": [
            {"number": 1, "addresses": ["sq1"], "score": 3},
            {"number": 2, "addresses": ["sq1"], "score": 4},
            {"number": 3, "addresses": ["sq2"], "score": 5},
        ],
        "dropped": [],
        "rationale": "r",
    }
    ro = await _run_reply(c, reply)

    # The merged page ranks on its best form's score 5, ahead of the 4.
    assert ro.urls == ["https://p.example/x", "https://q.example/y"]
    assert ro.url_addresses["https://p.example/x"] == ["sq1", "sq2"]


def test_scored_candidate_score_coercion() -> None:
    assert ScoredCandidate(number=1, addresses=["sq1"], score="4.5").score == 4.5
    assert ScoredCandidate(number=1, addresses=["sq1"], score="high").score == 3.0
    assert ScoredCandidate(number=1, addresses=["sq1"], score=None).score == 3.0
    assert ScoredCandidate(number=1, addresses=["sq1"]).score == 3.0


# --------------------------------------------------------------------------- #
# The scorer answers with candidate numbers                                     #
# --------------------------------------------------------------------------- #

ALL_SQ = ["sq1", "sq2", "sq3"]


def _numbered(n: int) -> list[SearchCandidate]:
    return [
        SearchCandidate(
            url=f"https://c{i}.example.gov/page", title=f"C{i}", snippet="s",
            from_query="q1", raw_content=f"body {i}",
        )
        for i in range(1, n + 1)
    ]


async def _run_reply(candidates: list[SearchCandidate], reply: dict) -> ResearchOutput:
    """Run the researcher on ``candidates`` with ``reply`` validated as the scorer's output."""
    scored = ScoredURLs.model_validate(reply)
    with (
        patch.object(research_planner_agent, "run", new=AsyncMock(return_value=_AgentResult(_plan(["q1"])))),
        patch.object(url_scorer_agent, "run", new=AsyncMock(return_value=_AgentResult(scored))),
        patch("researcher.decomposed.execute_searches", new=AsyncMock(return_value=candidates)),
    ):
        async with httpx.AsyncClient() as client:
            return await decomposed_research(
                "test claim", "TestEntity", _make_cfg(), asyncio.Semaphore(8), client,
            )


def _assert_every_candidate_counted(ro: ResearchOutput) -> None:
    t = ro.trace
    assert t["urls_kept"] + t["urls_dropped"] + t["urls_omitted"] == t["candidates_seen"]


def _assert_only_candidates(ro: ResearchOutput, candidates: list[SearchCandidate]) -> None:
    allowed = {c.url for c in candidates}
    assert set(ro.urls) <= allowed
    assert set(ro.url_addresses) <= allowed
    assert set(ro.prefetched_bodies) <= allowed


@pytest.mark.asyncio
async def test_a_candidate_the_scorer_omits_is_kept_at_the_default_score_and_logged(caplog) -> None:
    c = _numbered(3)
    reply = {
        "kept": [{"number": 1, "addresses": ["sq2"], "score": 5}],
        "dropped": [3],
        "rationale": "r",
    }
    with caplog.at_level("WARNING", logger="researcher.decomposed"):
        ro = await _run_reply(c, reply)

    # The kept candidate's score 5 ranks above the omitted one's default 3.
    assert ro.urls == [c[0].url, c[1].url]
    assert ro.url_addresses[c[1].url] == ALL_SQ
    assert ro.url_addresses[c[0].url] == ["sq2"]
    assert ro.prefetched_bodies[c[1].url] == "body 2"
    assert ro.trace["urls_kept"] == 1
    assert ro.trace["urls_dropped"] == 1
    assert ro.trace["urls_omitted"] == 1
    assert ro.trace["omitted"] == [c[1].url]
    assert [r["url"] for r in ro.trace["rejected"]] == [c[2].url]
    _assert_every_candidate_counted(ro)
    assert ro.errors == []
    assert any(c[1].url in r.getMessage() and r.levelname == "WARNING" for r in caplog.records)


@pytest.mark.asyncio
async def test_out_of_range_garbled_and_duplicate_numbers_never_reach_the_fetch_list(caplog) -> None:
    c = _numbered(4)
    reply = {
        "kept": [
            {"number": 1, "addresses": ["sq1"], "score": 4},
            {"number": "1", "addresses": ["sq2"], "score": 5},
            {"number": 7, "addresses": ["sq1"], "score": 5},
            {"number": 0, "addresses": ["sq1"], "score": 5},
            # The scorer wrote candidate 2's address with the wrong domain.
            {"number": "https://c2.example.org/page", "addresses": ["sq1"], "score": 5},
        ],
        "dropped": [9, "Candidate 3", 4],
        "rationale": "r",
    }
    with caplog.at_level("WARNING", logger="researcher.decomposed"):
        ro = await _run_reply(c, reply)

    _assert_only_candidates(ro, c)
    assert not any("example.org" in u for u in ro.urls)
    # The duplicate merges: highest score, both tags.
    assert ro.url_addresses[c[0].url] == ["sq1", "sq2"]
    # Candidate 2 went unanswered, so it is kept under its own address.
    assert ro.urls == [c[0].url, c[1].url]
    assert ro.url_addresses[c[1].url] == ALL_SQ
    assert ro.trace["scorer_unknown_numbers"] == [7, 0, 0, 9]
    assert ro.trace["urls_kept"] == 1
    assert ro.trace["urls_dropped"] == 2
    assert ro.trace["urls_omitted"] == 1
    _assert_every_candidate_counted(ro)
    assert any("7" in r.getMessage() and r.levelname == "WARNING" for r in caplog.records)


@pytest.mark.asyncio
async def test_a_number_in_both_lists_counts_as_kept() -> None:
    c = _numbered(2)
    reply = {"kept": [{"number": 1, "addresses": ["sq1"]}], "dropped": [1, 2], "rationale": "r"}
    ro = await _run_reply(c, reply)

    assert ro.urls == [c[0].url]
    assert ro.trace["rejected"] == [
        {"url": c[1].url, "title": "C2", "score": None, "reason": SCORER_DROP_REASON},
    ]
    assert (ro.trace["urls_kept"], ro.trace["urls_dropped"], ro.trace["urls_omitted"]) == (1, 1, 0)
    _assert_every_candidate_counted(ro)


@pytest.mark.asyncio
async def test_dropping_every_number_still_reports_scorer_dropped_all() -> None:
    c = _numbered(2)
    ro = await _run_reply(c, {"kept": [], "dropped": [2, 1], "rationale": "r"})

    assert ro.urls == []
    assert ro.trace["scorer_dropped_all"] is True
    assert [e.error_type for e in ro.errors] == ["scorer_dropped_all"]
    _assert_every_candidate_counted(ro)


@pytest.mark.asyncio
async def test_keeping_only_unknown_numbers_counts_as_dropping_all() -> None:
    c = _numbered(2)
    reply = {"kept": [{"number": 5, "addresses": ["sq1"]}], "dropped": [1, 2], "rationale": "r"}
    ro = await _run_reply(c, reply)

    assert ro.urls == []
    assert ro.trace["scorer_dropped_all"] is True
    assert ro.trace["urls_kept"] == 0


@pytest.mark.asyncio
async def test_an_empty_kept_list_with_an_omitted_candidate_is_not_dropped_all() -> None:
    c = _numbered(2)
    ro = await _run_reply(c, {"kept": [], "dropped": [1], "rationale": "r"})

    assert ro.urls == [c[1].url]
    assert "scorer_dropped_all" not in ro.trace
    assert ro.errors == []


@pytest.mark.asyncio
async def test_two_candidates_that_are_forms_of_one_paper_are_ingested_once() -> None:
    abs_url = "https://arxiv.org/abs/2502.12447"
    html_url = "https://arxiv.org/html/2502.12447v1"
    c = [
        SearchCandidate(url=abs_url, title="A", snippet="a", from_query="q1"),
        SearchCandidate(url=html_url, title="H", snippet="h", from_query="q1"),
    ]
    reply = {
        "kept": [{"number": 2, "addresses": ["sq1"]}, {"number": 1, "addresses": ["sq2"]}],
        "dropped": [],
        "rationale": "r",
    }
    ro = await _run_reply(c, reply)

    # The first one the scorer kept stands for the paper.
    assert ro.urls == [html_url]
    assert ro.url_addresses == {html_url: ["sq1", "sq2"]}
    assert ro.trace["urls_kept"] == 2


@pytest.mark.asyncio
async def test_an_omitted_form_of_a_kept_page_adds_no_tags() -> None:
    abs_url = "https://arxiv.org/abs/2502.12447"
    html_url = "https://arxiv.org/html/2502.12447v1"
    c = [
        SearchCandidate(url=abs_url, title="A", snippet="a", from_query="q1"),
        SearchCandidate(url=html_url, title="H", snippet="h", from_query="q1"),
    ]
    ro = await _run_reply(c, {"kept": [{"number": 1, "addresses": ["sq2"]}], "dropped": [], "rationale": "r"})

    assert ro.url_addresses == {abs_url: ["sq2"]}
    assert ro.trace["urls_omitted"] == 1


@pytest.mark.asyncio
async def test_an_answer_that_names_no_candidate_keeps_them_all_and_records_an_error() -> None:
    c = _numbered(2)
    reply = {"kept": [{"number": "https://c1.example.org/page", "addresses": ["sq1"]}], "dropped": [], "rationale": "r"}
    ro = await _run_reply(c, reply)

    assert ro.urls == [c[0].url, c[1].url]
    assert [e.error_type for e in ro.errors] == ["model_error"]
    assert "named no candidate" in ro.errors[0].message
    _assert_only_candidates(ro, c)
    _assert_every_candidate_counted(ro)


def test_a_kept_entry_with_no_number_is_an_unknown_number_not_a_failed_answer() -> None:
    scored = ScoredURLs.model_validate({"kept": [{"addresses": ["sq1"]}], "dropped": [], "rationale": "r"})
    assert scored.kept[0].number == 0
    # The model is still asked for the number.
    assert "number" in ScoredURLs.model_json_schema()["$defs"]["ScoredCandidate"]["required"]


@pytest.mark.asyncio
async def test_a_scorer_failure_still_ingests_two_forms_of_one_paper_once() -> None:
    abs_url = "https://arxiv.org/abs/2502.12447"
    html_url = "https://arxiv.org/html/2502.12447v1"
    c = [
        SearchCandidate(url=abs_url, title="A", snippet="a", from_query="q1"),
        SearchCandidate(url=html_url, title="H", snippet="h", from_query="q1"),
    ]
    with (
        patch.object(research_planner_agent, "run", new=AsyncMock(return_value=_AgentResult(_plan(["q1"])))),
        patch.object(url_scorer_agent, "run", new=AsyncMock(side_effect=RuntimeError("boom"))),
        patch("researcher.decomposed.execute_searches", new=AsyncMock(return_value=c)),
    ):
        async with httpx.AsyncClient() as client:
            ro = await decomposed_research("test claim", "TestEntity", _make_cfg(), asyncio.Semaphore(8), client)

    assert ro.urls == [abs_url]
    assert [e.error_type for e in ro.errors] == ["model_error"]
