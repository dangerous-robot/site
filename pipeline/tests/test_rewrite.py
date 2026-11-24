"""RE-BM (Tie-broken claims get a matching narrative): the rewriter and the rewrite step.

Plan: ``docs/plans/tie-broken-narrative.md``. Every agent runs on a scripted
model (``tests/loop_harness.py``); no case makes a paid call.
"""

from __future__ import annotations

import pytest
from pydantic_ai.messages import ModelResponse, ToolCallPart
from pydantic_ai.models.function import AgentInfo, FunctionModel

from analyst.agent import AnalystOutput, EntityResolution, VerdictAssessment
from auditor.compare import compare, settle_verdict
from auditor.models import IndependentAssessment
from common.models import Confidence, Verdict
from loop import VerificationResult
from loop.rewrite import deciding_reasoning, needs_rewrite, rewrite_step
from tests.loop_harness import (
    ENTITY_NAME,
    REWRITTEN_NARRATIVE,
    analyst_args,
    auditor_args,
    capturing_model,
    claim_spec,
    default_rewriter_model,
    failing_model,
    loop_config,
    rewriter_args,
    scripted_agents,
    write_entity,
)

# A tie-break that moves the verdict: analyst true, Evaluator and tie-breaker false.
MOVED = {
    "analyst": analyst_args(verdict="true", narrative="Report at report confirms the claim: it is true."),
    "auditor": auditor_args(verdict="false"),
    "tiebreaker": auditor_args(verdict="false"),
}

SOURCES = [
    {"source_id": "2026/report-one", "title": "Report One", "publisher": "Pub", "kind": "report",
     "independence": "independent", "summary": "Gives a lower share.", "key_quotes": ["The share was 3%."],
     "body": "The share was 3%."},
    {"source_id": "2026/report-two", "title": "Report Two", "publisher": "Pub", "kind": "article",
     "independence": "independent", "summary": "Agrees.", "body": "About 3%."},
]


def _assessment(verdict: str, reasoning: str) -> IndependentAssessment:
    return IndependentAssessment(verdict=Verdict(verdict), confidence=Confidence.MEDIUM,
                                 reasoning=reasoning, evidence_gaps=[])


def _comparison(analyst: str, evaluator: str, tiebreaker: str | None = None):
    c = compare(Verdict(analyst), Confidence.MEDIUM, _assessment(evaluator, "Evaluator reasoning."), "c", "c.md")
    if tiebreaker is None:
        return c
    return settle_verdict(c, _assessment(tiebreaker, "Tie-breaker reasoning."))


def _result(comparison, *, takeaway: str | None = "Every source confirms the figure.") -> VerificationResult:
    verdict = VerdictAssessment(**{
        **analyst_args(verdict=comparison.primary_verdict.value,
                       narrative="Report One confirms the claim: it is true."),
        "takeaway": takeaway,
    })
    ao = AnalystOutput(
        entity=EntityResolution(entity_name=ENTITY_NAME, entity_type="subject", entity_description="A test entity."),
        verdict=verdict,
    )
    return VerificationResult(
        entity=ENTITY_NAME, claim_text="c", urls_found=[], urls_ingested=[], urls_failed=[],
        sources=list(SOURCES), analyst_output=ao, consistency=comparison,
    )


async def _step(tmp_path, comparison, *, model, takeaway: str | None = "Every source confirms the figure."):
    write_entity(tmp_path)
    with scripted_agents(rewriter_model=model):
        return await rewrite_step(
            _result(comparison, takeaway=takeaway), claim_spec(tmp_path), loop_config(tmp_path),
            sources=SOURCES, trigger="tie-broken",
        )


def _answers(answers: list[dict], calls: list[str]) -> FunctionModel:
    async def _fn(messages, info: AgentInfo) -> ModelResponse:
        calls.append("rewriter")
        args = answers[min(len(calls), len(answers)) - 1]
        return ModelResponse(parts=[ToolCallPart(tool_name=info.output_tools[0].name, args=args)])

    return FunctionModel(_fn)


# --------------------------------------------------------------------------- #
# T1: the trigger                                                               #
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    ("analyst", "evaluator", "tiebreaker", "expected"),
    [
        ("true", "true", None, False),           # agreed
        ("true", "false", "true", False),        # tie-breaker matched the analyst
        ("true", "false", "false", True),        # tie-breaker matched the Evaluator
        ("mixed", "true", "false", False),       # three-way split on the analyst's verdict
        ("true", "mixed", "false", True),        # three-way split on the Evaluator's verdict
        ("true", "false", "mixed", True),        # three-way split on the tie-breaker's verdict
        ("true", "mostly-true", None, True),     # same-side pair, the analyst held the stronger verdict
        ("mostly-true", "true", None, False),    # same-side pair, the analyst held the weaker verdict
    ],
)
def test_needs_rewrite_only_when_the_settled_verdict_is_not_the_analysts(
    analyst, evaluator, tiebreaker, expected,
) -> None:
    assert needs_rewrite(_comparison(analyst, evaluator, tiebreaker)) is expected


def test_needs_rewrite_is_false_with_no_comparison() -> None:
    assert needs_rewrite(None) is False


def test_deciding_reasoning_is_the_settled_sides() -> None:
    assert deciding_reasoning(_comparison("true", "false", "false")) == "Tie-breaker reasoning."
    assert deciding_reasoning(_comparison("true", "false", "mixed")) == "Tie-breaker reasoning."
    # A three-way split that settles on the Evaluator's verdict (C4).
    assert deciding_reasoning(_comparison("true", "mixed", "false")) == "Evaluator reasoning."
    # A same-side pair settled with no tie-breaker.
    assert deciding_reasoning(_comparison("true", "mostly-true")) == "Evaluator reasoning."


async def test_a_same_side_prompt_names_no_tiebreaker(tmp_path) -> None:
    prompts: list[str] = []
    model = capturing_model(prompts, rewriter_args(takeaway="Mostly true."))
    await _step(tmp_path, _comparison("true", "mostly-true"), model=model)
    assert "Settled verdict: mostly-true (medium confidence)" in prompts[0]
    assert "tie-breaker" not in prompts[0].lower()
    assert "same side" in prompts[0]


# --------------------------------------------------------------------------- #
# T2: the step's output checks and prompt                                      #
# --------------------------------------------------------------------------- #


async def test_citation_tokens_are_replaced_with_titles(tmp_path) -> None:
    model = capturing_model([], rewriter_args(
        narrative="As Source 1 shows, the share was 3% 【2026/report-two】.",
        takeaway="The share was lower than claimed.",
    ))
    rewrite, failure = await _step(tmp_path, _comparison("true", "false", "false"), model=model)
    assert failure is None
    assert rewrite.narrative == "As *Report One* shows, the share was 3% (*Report Two*)."
    assert rewrite.takeaway == "The share was lower than claimed."


async def test_a_takeaway_returned_when_none_was_sent_is_dropped(tmp_path) -> None:
    model = capturing_model([], rewriter_args(takeaway="An extra takeaway."))
    rewrite, _ = await _step(tmp_path, _comparison("true", "false", "false"), model=model, takeaway=None)
    assert rewrite.takeaway is None
    assert rewrite.block["replaced"] == {"narrative": "Report One confirms the claim: it is true.", "takeaway": None}


async def test_a_missing_takeaway_is_asked_for_again(tmp_path) -> None:
    calls: list[str] = []
    model = _answers([rewriter_args(), rewriter_args(takeaway="The share was lower than claimed.")], calls)
    rewrite, failure = await _step(tmp_path, _comparison("true", "false", "false"), model=model)
    assert failure is None
    assert calls == ["rewriter", "rewriter"]
    assert rewrite.takeaway == "The share was lower than claimed."


async def test_a_verdict_key_is_rejected_and_asked_for_again(tmp_path) -> None:
    calls: list[str] = []
    model = _answers([{**rewriter_args(takeaway="Lower than claimed."), "verdict": "true"},
                      rewriter_args(takeaway="Lower than claimed.")], calls)
    rewrite, failure = await _step(tmp_path, _comparison("true", "false", "false"), model=model)
    assert failure is None and len(calls) == 2


async def test_a_rewriter_that_never_answers_returns_a_failure(tmp_path) -> None:
    rewrite, failure = await _step(tmp_path, _comparison("true", "false", "false"), model=failing_model())
    assert rewrite is None
    assert (failure.step, failure.agent) == ("rewriter", "rewriter")


@pytest.mark.parametrize(
    ("analyst", "evaluator", "tiebreaker", "settled", "reasoning"),
    [
        ("true", "false", "false", "false", "Tie-breaker reasoning."),
        ("true", "mixed", "false", "mixed", "Evaluator reasoning."),
    ],
)
async def test_prompt_carries_the_settled_verdict_and_the_deciding_reasoning(
    tmp_path, analyst, evaluator, tiebreaker, settled, reasoning,
) -> None:
    prompts: list[str] = []
    model = capturing_model(prompts, rewriter_args(takeaway="Lower than claimed."))
    rewrite, _ = await _step(tmp_path, _comparison(analyst, evaluator, tiebreaker), model=model)
    prompt = prompts[0]
    assert f"Settled verdict: {settled} (medium confidence)" in prompt
    assert f"Replaced verdict: {analyst}" in prompt
    assert reasoning in prompt
    other = {"Tie-breaker reasoning.", "Evaluator reasoning."} - {reasoning}
    assert not any(r in prompt for r in other)
    assert "Report One confirms the claim: it is true." in prompt
    assert "Every source confirms the figure." in prompt
    assert "Source 1\nTitle: Report One" in prompt and "Source 2\nTitle: Report Two" in prompt
    assert rewrite.block == {
        "schema_version": 1, "model": "test", "trigger": "tie-broken", "verdict": settled,
        "confidence": "medium", "replaced_verdict": analyst,
        "replaced": {"narrative": "Report One confirms the claim: it is true.",
                     "takeaway": "Every source confirms the figure."},
    }


def test_rewriter_model_falls_back_to_the_analysts_then_the_default() -> None:
    from loop import VerifyConfig

    assert VerifyConfig(model="m").model_for("rewriter") == "m"
    assert VerifyConfig(model="m", analyst_model="a").model_for("rewriter") == "a"
    assert VerifyConfig(model="m", analyst_model="a", rewriter_model="r").model_for("rewriter") == "r"


def test_rewriter_output_has_only_the_narrative_and_the_takeaway() -> None:
    from loop.rewriter.models import RewriteOutput

    assert set(RewriteOutput.model_fields) == {"narrative", "takeaway"}


# --------------------------------------------------------------------------- #
# T3 to T7: the step inside ``loop.run``                                        #
# --------------------------------------------------------------------------- #


async def _run(tmp_path, *, config=None, **agents):
    import loop

    write_entity(tmp_path)
    with scripted_agents(**agents):
        return await loop.run(claim_spec(tmp_path), config or loop_config(tmp_path, transport_backoff_s=(0.0, 0.0)))


async def test_a_tie_break_that_moves_the_verdict_rewrites_once(tmp_path) -> None:
    calls: list[str] = []
    prompts: list[str] = []
    analyst = {**MOVED["analyst"], "cited_sources": ["2026/report", "2026/second-report"]}
    result = await _run(
        tmp_path, analyst=analyst, auditor=MOVED["auditor"], tiebreaker=MOVED["tiebreaker"],
        rewriter_model=capturing_model(prompts, rewriter_args(), calls=calls, name="rewriter"),
    )
    assert calls == ["rewriter"]
    assert result.rewrite is not None and result.rewrite.narrative == REWRITTEN_NARRATIVE
    assert result.rewrite.block["trigger"] == "tie-broken"
    assert result.rewrite.block["replaced_verdict"] == "true" and result.rewrite.block["verdict"] == "false"
    # The analyst's output is left as it was: the writer picks the rewrite.
    assert result.analyst_output.verdict.narrative == "Report at report confirms the claim: it is true."
    finding = result.finding
    assert (finding.step, finding.outcome) == ("tiebreak", "split")
    assert finding.models_used["rewriter"] == "test"
    # The sources the verdict was graded on: every ingested source, cited or not.
    assert prompts[0].count("\nSource ") == 4
    for slug in ("report", "second-report", "third-report", "fourth-report"):
        assert f"Title: Report at {slug}" in prompts[0]


# --------------------------------------------------------------------------- #
# The claim lists each source its rewritten narrative names                     #
# --------------------------------------------------------------------------- #

CITES_ONE_ANALYST = {**analyst_args(verdict="true", level="claimed", confidence="low",
                             narrative="Report at report confirms the claim: it is true."),
              "cited_sources": ["2026/report"]}


async def _listing_run(tmp_path, *, rewriter: dict | None = None, auditor: str = "false", restater_prompts=None):
    import loop
    from tests.loop_harness import ingest_model, restater_args

    write_entity(tmp_path)
    agents = {}
    if restater_prompts is not None:
        agents["restater_model"] = capturing_model(restater_prompts, restater_args())
    # The entity's own publisher, so the entity match relabels every source.
    with scripted_agents(
        ingestor=ingest_model(publisher=ENTITY_NAME), analyst=CITES_ONE_ANALYST,
        auditor=auditor_args(verdict=auditor), tiebreaker=auditor_args(verdict=auditor),
        rewriter=rewriter, **agents,
    ):
        result = await loop.run(claim_spec(tmp_path), loop_config(tmp_path))
    return result


def _write(tmp_path, result):
    from common.frontmatter import parse_frontmatter
    from orchestrator.persistence import write_claim_run

    path = write_claim_run(result, claim_spec(tmp_path), loop_config(tmp_path), repo_root=tmp_path, claim_slug="probe")
    fm, _body = parse_frontmatter(path.read_text(encoding="utf-8"))
    return path, fm


def _source_file(tmp_path, slug: str):
    return tmp_path / "research" / "sources" / "2026" / f"{slug}.md"


async def test_a_rewrite_that_names_an_uncited_source_lists_it(tmp_path) -> None:
    restated: list[str] = []
    result = await _listing_run(
        tmp_path, rewriter=rewriter_args(narrative="Report at third-report gives a lower share."),
        restater_prompts=restated,
    )
    assert result.uncited_urls == {"https://example.org/second-report", "https://example.org/fourth-report"}
    # The restater sees the added source as one the claim lists.
    assert "[cited] 2026/third-report" in restated[0]
    assert "[consulted] 2026/second-report" in restated[0]
    path, fm = _write(tmp_path, result)
    assert fm["sources"] == ["2026/report", "2026/third-report"]
    assert _source_file(tmp_path, "third-report").exists()
    assert not _source_file(tmp_path, "second-report").exists()
    # The entity-match relabel the level fit dropped comes back with the source.
    overrides = {o["source"]: o for o in fm["source_overrides"]}
    assert set(overrides) == {"2026/report", "2026/third-report"}
    assert overrides["2026/third-report"]["independence"] == "first-party"
    assert overrides["2026/third-report"]["reason"].startswith("Entity match:")
    sidecar = _sidecar_of(path)
    written = {e["id"]: e["written"] for e in sidecar["sources_consulted"]}
    assert written == {"2026/report": True, "2026/second-report": False,
                       "2026/third-report": True, "2026/fourth-report": False}


async def test_a_rewrite_that_names_no_uncited_source_changes_nothing(tmp_path) -> None:
    restated: list[str] = []
    result = await _listing_run(
        tmp_path, rewriter=rewriter_args(narrative="Report at report gives a lower share."),
        restater_prompts=restated,
    )
    assert result.rewrite is not None
    assert result.uncited_urls == {f"https://example.org/{s}" for s in ("second-report", "third-report", "fourth-report")}
    assert "[consulted] 2026/third-report" in restated[0]
    _path, fm = _write(tmp_path, result)
    assert fm["sources"] == ["2026/report"]
    assert [o["source"] for o in fm["source_overrides"]] == ["2026/report"]


async def test_with_no_rewrite_the_list_is_the_cited_one(tmp_path) -> None:
    result = await _listing_run(tmp_path, auditor="true")
    assert result.rewrite is None
    assert result.uncited_urls == {f"https://example.org/{s}" for s in ("second-report", "third-report", "fourth-report")}
    _path, fm = _write(tmp_path, result)
    assert fm["sources"] == ["2026/report"]
    assert not _source_file(tmp_path, "third-report").exists()


@pytest.mark.parametrize(
    ("auditor", "tiebreaker"),
    [
        (auditor_args(verdict="true"), None),                                # agreed
        (auditor_args(verdict="false"), auditor_args(verdict="true")),       # matched the analyst
    ],
)
async def test_no_rewrite_when_the_analysts_verdict_stands(tmp_path, auditor, tiebreaker) -> None:
    calls: list[str] = []
    restated: list[str] = []
    result = await _run(
        tmp_path, analyst=MOVED["analyst"], auditor=auditor, tiebreaker=tiebreaker,
        rewriter_model=default_rewriter_model(calls),
        restater_model=_counting_restater(restated),
    )
    assert calls == []
    assert result.rewrite is None
    if tiebreaker is not None:
        assert result.consistency.rule_applied == "tiebreaker-matched-analyst"
        assert restated == ["restater"], "a tie-break that matched the analyst still restates"


async def test_a_same_side_pair_that_moves_the_verdict_rewrites_once(tmp_path) -> None:
    calls: list[str] = []
    restated: list[str] = []
    tiebroken: list[str] = []
    result = await _run(
        tmp_path, analyst=analyst_args(verdict="true", narrative="Report at report confirms the claim: it is true."),
        auditor=auditor_args(verdict="mostly-true"),
        tiebreaker_model=failing_model(calls=tiebroken),
        rewriter_model=default_rewriter_model(calls),
        restater_model=_counting_restater(restated),
    )
    assert tiebroken == []
    assert calls == ["rewriter"]
    assert result.rewrite.block["trigger"] == "same-side"
    assert result.rewrite.block["verdict"] == "mostly-true" and result.rewrite.block["replaced_verdict"] == "true"
    assert restated == [], "a polar same-side settlement is neither weak nor tie-broken"
    assert result.finding is None


async def test_no_rewrite_when_the_analyst_held_the_weaker_same_side_verdict(tmp_path) -> None:
    calls: list[str] = []
    tiebroken: list[str] = []
    result = await _run(
        tmp_path, analyst=analyst_args(verdict="mostly-true"), auditor=auditor_args(verdict="true"),
        tiebreaker_model=failing_model(calls=tiebroken), rewriter_model=default_rewriter_model(calls),
    )
    assert tiebroken == [] and calls == []
    assert result.consistency.pipeline_verdict == Verdict.MOSTLY_TRUE
    assert result.rewrite is None


def _counting_restater(calls: list[str]) -> FunctionModel:
    from tests.loop_harness import default_restater_model

    inner = default_restater_model()

    async def _fn(messages, info):
        calls.append("restater")
        return await inner.function(messages, info)

    return FunctionModel(_fn)


async def test_a_rewriter_failure_keeps_the_claim_writable(tmp_path) -> None:
    calls: list[str] = []
    restated: list[str] = []
    result = await _run(
        tmp_path, **MOVED, rewriter_model=failing_model(calls=calls), restater_model=_counting_restater(restated),
    )
    assert calls == ["run", "run"], "a flaw: one retry, then the run goes on"
    assert result.rewrite is None
    assert result.consistency.pipeline_verdict == Verdict.FALSE
    assert "Rewriter failed; the claim keeps the analyst's narrative" in result.errors
    finding = result.finding
    assert (finding.step, finding.outcome, finding.rule) == ("rewrite", "partial", "flaw-retry")
    assert finding.retries[0]["error_type"] == "verdict_split"
    assert finding.retries[0]["message"] == "analyst true, evaluator false, tie-breaker false"
    assert restated == ["restater"], "the restater still runs"
    assert finding.models_used["restater"] == "test"


async def test_a_rewriter_and_restater_failure_leave_one_restate_finding(tmp_path) -> None:
    result = await _run(tmp_path, **MOVED, rewriter_model=failing_model(), restater_model=failing_model())
    finding = result.finding
    assert (finding.step, finding.outcome) == ("restate", "partial")
    assert [r["step"] for r in finding.retries[:2]] == ["tiebreak", "rewrite"]
    assert finding.retries[1]["error_type"] == "model_error"
    assert {"rewriter", "restater", "tiebreaker"} <= set(finding.models_used)
    assert result.errors[-2:] == [
        "Rewriter failed; the claim keeps the analyst's narrative",
        "Restater failed; the claim is written without a restatement",
    ]


async def test_uncited_by_title_is_recomputed_from_the_rewritten_narrative(tmp_path) -> None:
    analyst = {**MOVED["analyst"], "cited_sources": ["2026/report", "2026/second-report"]}
    # The analyst names "Report at report" only; the rewrite names both.
    agreed = await _run(tmp_path / "a", analyst=analyst, auditor=auditor_args(verdict="true"))
    assert agreed.uncited_by_title == ["2026/second-report"]
    moved = await _run(
        tmp_path / "b", analyst=analyst, auditor=MOVED["auditor"], tiebreaker=MOVED["tiebreaker"],
        rewriter=rewriter_args(narrative="Report at report and Report at second-report give a lower share."),
    )
    assert moved.uncited_by_title == []


async def test_the_restater_sees_the_rewritten_narrative(tmp_path) -> None:
    prompts: list[str] = []
    from tests.loop_harness import restater_args

    await _run(tmp_path, **MOVED, restater_model=capturing_model(prompts, restater_args()))
    assert REWRITTEN_NARRATIVE in prompts[0]
    assert "it is true." not in prompts[0]


# --------------------------------------------------------------------------- #
# T3, T8, T12, T13: the writers                                                  #
# --------------------------------------------------------------------------- #

AGENT_FLAGS = ("researcher", "analyst", "auditor", "ingestor", "tiebreaker", "rewriter", "restater")
ANALYST_TAKEAWAY = "Every source confirms the figure."
MOVED_WITH_TAKEAWAY = {**MOVED, "analyst": {**MOVED["analyst"], "takeaway": ANALYST_TAKEAWAY}}


def _draft(tmp_path, *extra: str, **agents):
    from click.testing import CliRunner

    from orchestrator.cli import main
    from tests.loop_harness import ENTITY_REF, SENTENCE

    # Every agent named on the command line, so a developer's .env (DR_*_MODEL) cannot leak in.
    models = ["--model", "test", *[x for a in AGENT_FLAGS for x in (f"--{a}-model", "test")]]
    with scripted_agents(**agents):
        result = CliRunner().invoke(main, [
            *models, "draft", "--entity", ENTITY_REF, SENTENCE, "--skip-wayback",
            "--repo-root", str(tmp_path), *extra,
        ])
    assert result.exit_code == 0, result.output
    return result


def _claim(tmp_path):
    from common.frontmatter import parse_frontmatter
    from tests.loop_harness import written_claims

    path = written_claims(tmp_path)[0]
    fm, body = parse_frontmatter(path.read_text(encoding="utf-8"))
    return path, fm, body


def _sidecar_of(path) -> dict:
    import yaml

    return yaml.safe_load(path.with_suffix(".audit.yaml").read_text(encoding="utf-8"))


def _set(path, **fields) -> None:
    from common.frontmatter import parse_frontmatter, serialize_frontmatter

    fm, body = parse_frontmatter(path.read_text(encoding="utf-8"))
    fm.update(fields)
    path.write_text(serialize_frontmatter(fm, body), encoding="utf-8")


def test_a_tie_broken_draft_writes_the_rewritten_narrative_and_takeaway(tmp_path) -> None:
    from tests.loop_harness import REWRITTEN_TAKEAWAY

    write_entity(tmp_path)
    _draft(tmp_path, **MOVED_WITH_TAKEAWAY)
    path, fm, body = _claim(tmp_path)
    assert fm["verdict"] == "false"
    assert body.strip() == REWRITTEN_NARRATIVE
    assert fm["takeaway"] == REWRITTEN_TAKEAWAY
    sidecar = _sidecar_of(path)
    assert sidecar["analyst_record"]["takeaway"] == REWRITTEN_TAKEAWAY
    assert sidecar["rewrite"] == {
        "schema_version": 1, "model": "test", "trigger": "tie-broken", "verdict": "false",
        "confidence": "medium", "replaced_verdict": "true",
        "replaced": {"narrative": "Report at report confirms the claim: it is true.", "takeaway": ANALYST_TAKEAWAY},
    }
    agents = sidecar["pipeline_run"]["agents"]
    assert agents.index("tiebreaker") + 1 == agents.index("rewriter")
    assert sidecar["models_used"]["rewriter"] == "test"
    assert list(sidecar).index("rewrite") < list(sidecar).index("restatement")


def test_an_agreed_draft_writes_no_rewrite_block(tmp_path) -> None:
    write_entity(tmp_path)
    _draft(tmp_path, analyst=MOVED["analyst"], auditor=auditor_args(verdict="true"))
    path, _fm, body = _claim(tmp_path)
    sidecar = _sidecar_of(path)
    assert "rewrite" not in sidecar and "rewriter" not in sidecar["models_used"]
    assert body.strip() == "Report at report confirms the claim: it is true."


def test_a_later_forced_run_replaces_the_rewritten_takeaway_and_keeps_an_operators(tmp_path) -> None:
    write_entity(tmp_path)
    _draft(tmp_path, **MOVED_WITH_TAKEAWAY)
    path, _fm, _body = _claim(tmp_path)
    # Same verdict, agreed: the rewritten takeaway was the pipeline's, so the new one replaces it.
    agreed_false = {"analyst": {**analyst_args(verdict="false"), "takeaway": "The analyst's new takeaway."},
                    "auditor": auditor_args(verdict="false")}
    _draft(tmp_path, "--force", **agreed_false)
    _path, fm, _body = _claim(tmp_path)
    assert fm["takeaway"] == "The analyst's new takeaway."
    assert "rewrite" not in _sidecar_of(path), "a run that did not rewrite drops the block"

    # An operator takeaway written after a rewrite is kept while the verdict holds.
    _draft(tmp_path, "--force", **MOVED_WITH_TAKEAWAY)
    _set(path, takeaway="The operator wrote this.")
    _draft(tmp_path, "--force", **agreed_false)
    _path, fm, _body = _claim(tmp_path)
    assert fm["takeaway"] == "The operator wrote this."


def test_an_analyst_rerun_drops_the_rewrite_block_and_the_rewriter(tmp_path) -> None:
    import asyncio

    import loop
    from orchestrator.persistence import load_source_dict, write_analyst_rerun

    write_entity(tmp_path)
    _draft(tmp_path, **MOVED_WITH_TAKEAWAY)
    path, fm, _body = _claim(tmp_path)
    assert "rewrite" in _sidecar_of(path)
    sources = [load_source_dict(s, tmp_path) for s in fm["sources"]]
    spec, cfg = claim_spec(tmp_path), loop_config(tmp_path)
    with scripted_agents(analyst=analyst_args(verdict="false")):
        result = asyncio.run(loop.rerun(spec, cfg, sources, agent="analyst"))
    write_analyst_rerun(path, result, spec, cfg, repo_root=tmp_path)
    sidecar = _sidecar_of(path)
    assert "rewrite" not in sidecar
    assert "rewriter" not in sidecar["models_used"]


def test_a_recheck_writes_the_rewritten_narrative_into_the_pending_draft(tmp_path) -> None:
    import asyncio

    import loop
    from common.frontmatter import parse_frontmatter
    from orchestrator.persistence import pending_path_for, write_pending_recheck

    write_entity(tmp_path)
    _draft(tmp_path, analyst=MOVED["analyst"], auditor=auditor_args(verdict="true"))
    live, _fm, _body = _claim(tmp_path)
    _set(live, status="published")
    spec, cfg = claim_spec(tmp_path), loop_config(tmp_path)
    with scripted_agents(**MOVED):
        result = asyncio.run(loop.run(spec, cfg))
    pending = write_pending_recheck(result, spec, cfg, repo_root=tmp_path, live_path=live)
    assert pending == pending_path_for(live, tmp_path)
    fm, body = parse_frontmatter(pending.read_text(encoding="utf-8"))
    assert fm["verdict"] == "false"
    assert body.strip() == REWRITTEN_NARRATIVE
    assert _sidecar_of(pending)["rewrite"]["trigger"] == "tie-broken"
    _live_fm, live_body = parse_frontmatter(live.read_text(encoding="utf-8"))
    assert live_body.strip() == "Report at report confirms the claim: it is true."


# --------------------------------------------------------------------------- #
# T9 to T11: ``dr draft --claim <ref> --rerun evaluator``                        #
# --------------------------------------------------------------------------- #


def _rerun_evaluator(tmp_path, claim, **agents):
    from click.testing import CliRunner

    from orchestrator.cli import main

    ref = claim.relative_to(tmp_path / "research" / "claims").with_suffix("").as_posix()
    models = ["--model", "test", *[x for a in AGENT_FLAGS for x in (f"--{a}-model", "test")]]
    with scripted_agents(**agents):
        result = CliRunner().invoke(main, [
            *models, "draft", "--claim", ref, "--rerun", "evaluator", "--repo-root", str(tmp_path),
        ])
    assert result.exit_code == 0, result.output
    return result


def _findings(tmp_path) -> list[dict]:
    import yaml

    return [yaml.safe_load(p.read_text(encoding="utf-8"))
            for p in sorted((tmp_path / "research" / "findings").rglob("*.yaml"))]


def _operator_true_claim(tmp_path):
    """An agreed ``true`` draft whose body and takeaway an operator then rewrote."""
    write_entity(tmp_path)
    _draft(tmp_path, analyst={**MOVED["analyst"], "takeaway": ANALYST_TAKEAWAY}, auditor=auditor_args(verdict="true"))
    path, _fm, _body = _claim(tmp_path)
    from common.frontmatter import parse_frontmatter, serialize_frontmatter

    fm, _body = parse_frontmatter(path.read_text(encoding="utf-8"))
    fm["takeaway"] = "The operator's takeaway for true."
    path.write_text(serialize_frontmatter(fm, "The operator's narrative for true.\n"), encoding="utf-8")
    return path


def test_an_evaluator_rerun_that_moves_the_verdict_rewrites_the_body_and_takeaway(tmp_path) -> None:
    from tests.loop_harness import REWRITTEN_TAKEAWAY

    path = _operator_true_claim(tmp_path)
    calls: list[str] = []
    _rerun_evaluator(tmp_path, path, auditor=MOVED["auditor"], tiebreaker=MOVED["tiebreaker"],
                     rewriter_model=default_rewriter_model(calls))
    assert calls == ["rewriter"]
    _path, fm, body = _claim(tmp_path)
    assert (fm["verdict"], fm["takeaway"], body.strip()) == ("false", REWRITTEN_TAKEAWAY, REWRITTEN_NARRATIVE)
    sidecar = _sidecar_of(path)
    record = sidecar["analyst_record"]
    assert (record["verdict"], record["takeaway"], record["rewritten_from"]) == ("false", REWRITTEN_TAKEAWAY, "true")
    assert record.get("takeaway_verdict") is None
    block = sidecar["rewrite"]
    assert block["trigger"] == "evaluator-rerun"
    assert (block["verdict"], block["replaced_verdict"], block["confidence"]) == ("false", "true", fm["confidence"])
    assert block["replaced"] == {"narrative": "The operator's narrative for true.",
                                 "takeaway": "The operator's takeaway for true."}
    assert sidecar["pipeline_run"]["agents"] == ["auditor", "tiebreaker", "rewriter"]
    assert sidecar["models_used"]["rewriter"] == "test"


def test_an_evaluator_rerun_that_keeps_the_verdict_makes_no_rewriter_call_and_carries_the_block(tmp_path) -> None:
    write_entity(tmp_path)
    _draft(tmp_path, **MOVED_WITH_TAKEAWAY)
    path, _fm, _body = _claim(tmp_path)
    before_claim, before_block = path.read_bytes(), _sidecar_of(path)["rewrite"]
    calls: list[str] = []
    _rerun_evaluator(tmp_path, path, auditor=auditor_args(verdict="false"), rewriter_model=default_rewriter_model(calls))
    assert calls == []
    assert path.read_bytes() == before_claim
    sidecar = _sidecar_of(path)
    assert sidecar["rewrite"] == before_block
    assert sidecar["models_used"]["rewriter"] == "test"


def test_an_evaluator_rerun_whose_rewrite_fails_writes_only_the_verdict(tmp_path) -> None:
    path = _operator_true_claim(tmp_path)
    _rerun_evaluator(tmp_path, path, auditor=MOVED["auditor"], tiebreaker=MOVED["tiebreaker"],
                     rewriter_model=failing_model())
    _path, fm, body = _claim(tmp_path)
    assert (fm["verdict"], fm["takeaway"]) == ("false", "The operator's takeaway for true.")
    assert body.strip() == "The operator's narrative for true."
    record = _sidecar_of(path)["analyst_record"]
    assert (record["takeaway_verdict"], record["rewritten_from"]) == ("true", "true")
    assert "rewrite" not in _sidecar_of(path)
    [finding] = _findings(tmp_path)
    assert (finding["step"], finding["outcome"]) == ("rewrite", "partial")
    assert finding["retries"][0]["error_type"] == "verdict_split"


def test_the_evaluator_rerun_dry_run_names_the_rewriter(tmp_path) -> None:
    from click.testing import CliRunner

    from orchestrator.cli import main

    path = _operator_true_claim(tmp_path)
    ref = path.relative_to(tmp_path / "research" / "claims").with_suffix("").as_posix()
    models = ["--model", "test", *[x for a in AGENT_FLAGS for x in (f"--{a}-model", "test")]]
    result = CliRunner().invoke(main, [
        *models, "draft", "--claim", ref, "--rerun", "evaluator", "--dry-run", "--repo-root", str(tmp_path),
    ])
    assert result.exit_code == 0, result.output
    assert "rewriter test (when the settled verdict moves)" in result.output
    assert "the claim's verdict, narrative and takeaway" in result.output


def test_the_paid_dry_run_report_prints_the_rewritten_summary(tmp_path) -> None:
    write_entity(tmp_path)
    result = _draft(tmp_path, "--paid-dry-run", **MOVED)
    assert "--- Rewritten Summary ---" in result.output
    assert REWRITTEN_NARRATIVE in result.output


def test_site_schema_and_claim_page_know_the_rewriter() -> None:
    """The sidecar's ``rewrite`` block is declared, optional, and the claim page labels the agent."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    source = (root / "src" / "content.config.ts").read_text(encoding="utf-8")
    block = source[source.index("const auditSchema = z.object({"):]
    declaration = block[block.index("\n  rewrite: z.object({"):block.index("\n  restatement:")]
    assert "}).loose().optional()," in declaration
    page = (root / "src" / "pages" / "research" / "claims" / "[...slug].astro").read_text(encoding="utf-8")
    assert 'rewriter: "Rewriter",' in page
