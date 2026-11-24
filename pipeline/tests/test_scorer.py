"""Tests for the URL scorer's sub-question awareness."""

from __future__ import annotations

import pytest
from pydantic_ai.models.test import TestModel

from common.models import SubQuestion
from researcher.scorer import (
    ScoredCandidate,
    ScoredURLs,
    SearchCandidate,
    _SCORER_INSTRUCTIONS,
    build_scorer_prompt,
    url_scorer_agent,
)


def _sub_questions() -> list[SubQuestion]:
    return [
        SubQuestion(id="sq1", question="Does the entity publish energy data?", rationale="first-party axis"),
        SubQuestion(id="sq2", question="Do third-party ESG sources profile the entity?", rationale="independent axis"),
        SubQuestion(id="sq3", question="Which provider hosts the models?", rationale="mechanism axis"),
    ]


def _candidates() -> list[SearchCandidate]:
    return [
        SearchCandidate(url="https://entity.example.com/transparency", title="Transparency report", snippet="Entity 2025 transparency report energy", from_query="q1"),
        SearchCandidate(url="https://esg-aggregator.example.com/entity", title="ESG aggregator profile", snippet="Independent ESG database profile of Entity", from_query="q2"),
        SearchCandidate(url="https://hosting.example.com/blog/entity", title="Cloud provider profile", snippet="Cloud hosting case study for Entity inference", from_query="q3"),
        SearchCandidate(url="https://news.example.com/dual", title="Dual-axis news article", snippet="News coverage with both ESG profile and cloud hosting details", from_query="q2"),
        SearchCandidate(url="https://random.example.com/recipes", title="Random off-topic", snippet="Pasta recipes for weeknight dinners", from_query="q4"),
        SearchCandidate(url="https://forum.example.com/discussion", title="Forum thread", snippet="Reddit discussion about Entity infrastructure", from_query="q3"),
    ]


@pytest.mark.asyncio
async def test_scorer_keeps_per_sub_question_addresses() -> None:
    """Each kept candidate's `addresses` list reflects which sub-questions it serves."""
    candidates = _candidates()
    sub_questions = _sub_questions()

    fixture = {
        "kept": [
            {"number": 1, "addresses": ["sq1"]},
            {"number": 2, "addresses": ["sq2"]},
            {"number": 3, "addresses": ["sq3"]},
            {"number": 4, "addresses": ["sq2", "sq3"]},
        ],
        "dropped": [5, 6],
        "rationale": "Off-topic and forum posts excluded; news article addresses two axes.",
    }

    with url_scorer_agent.override(model=TestModel(custom_output_args=fixture)):
        prompt = build_scorer_prompt("Entity", "Entity discloses energy", candidates, sub_questions)
        result = await url_scorer_agent.run(prompt)

    scored: ScoredURLs = result.output
    by_number = {c.number: c for c in scored.kept}

    assert by_number[1].addresses == ["sq1"]
    assert by_number[2].addresses == ["sq2"]
    assert by_number[3].addresses == ["sq3"]
    assert by_number[4].addresses == ["sq2", "sq3"]

    for kept in scored.kept:
        assert isinstance(kept, ScoredCandidate)
        assert kept.addresses, "kept candidates must carry at least one sub-question id"
        for addr in kept.addresses:
            assert addr in {sq.id for sq in sub_questions}

    assert scored.dropped == [5, 6]


def test_build_scorer_prompt_renders_sub_question_block() -> None:
    sub_questions = _sub_questions()
    candidates = _candidates()[:1]
    prompt = build_scorer_prompt("Entity", "test claim", candidates, sub_questions)

    assert "Sub-questions:" in prompt
    for sq in sub_questions:
        assert sq.id in prompt
        assert sq.question in prompt
    # Candidate listing still renders
    assert candidates[0].url in prompt


def test_build_scorer_prompt_numbers_each_candidate_from_one() -> None:
    candidates = _candidates()
    prompt = build_scorer_prompt("Entity", "test claim", candidates, _sub_questions())

    for i, c in enumerate(candidates, start=1):
        assert f"Candidate {i}\nURL: {c.url}\n" in prompt
    assert "Candidate 0" not in prompt
    assert f"Candidate {len(candidates) + 1}" not in prompt


def test_scorer_instructions_ask_for_numbers_not_urls() -> None:
    assert "Return URLs as-is" not in _SCORER_INSTRUCTIONS
    assert "as a URL string" not in _SCORER_INSTRUCTIONS
    assert "never write a URL" in _SCORER_INSTRUCTIONS
    assert "Every candidate number must appear in either `kept` or `dropped`" in _SCORER_INSTRUCTIONS


@pytest.mark.parametrize(("raw", "number"), [
    (3, 3),
    ("3", 3),
    (" 12 ", 12),
    ("Candidate 4", 4),
    ("candidate #4", 4),
    ("#5", 5),
    (2.0, 2),
    # Anything else must not land on a real candidate: an echoed URL with a
    # digit in its path would otherwise pick candidate 5.
    (2.5, 0),
    (True, 0),
    (None, 0),
    ("https://example.gov/reports/5", 0),
    ("five", 0),
])
def test_candidate_numbers_parse_forgivingly(raw, number) -> None:
    kept = ScoredCandidate.model_validate({"number": raw, "addresses": ["sq1"]})
    assert kept.number == number
    scored = ScoredURLs.model_validate({"kept": [], "dropped": [raw], "rationale": "r"})
    assert scored.dropped == [number]


def test_build_scorer_prompt_renders_website_when_provided() -> None:
    """Website + avoid kwargs surface in the entity block as disambiguation anchors."""
    sub_questions = _sub_questions()
    candidates = _candidates()[:1]
    prompt = build_scorer_prompt(
        "Entity", "test claim", candidates, sub_questions,
        website="https://entity.example.com",
        avoid=["other.example.org", "off-topic-thing"],
    )

    assert "Official website: https://entity.example.com" in prompt
    assert "Avoid results about: other.example.org, off-topic-thing" in prompt


def test_build_scorer_prompt_omits_website_when_absent() -> None:
    """Back-compat: callers that don't pass website still get a clean prompt."""
    prompt = build_scorer_prompt(
        "Entity", "test claim", _candidates()[:1], _sub_questions()
    )
    assert "Official website" not in prompt
    assert "Avoid results about" not in prompt
