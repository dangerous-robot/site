"""RE-BM (Tie-broken claims get a matching narrative): the rewriter and the rewrite step.

Plan: ``docs/plans/tie-broken-narrative.md``. Every agent runs on a scripted
model (``tests/loop_harness.py``); no case makes a paid call.
"""

from __future__ import annotations

import pytest
from pydantic_ai.messages import ModelResponse, ToolCallPart, UserPromptPart
from pydantic_ai.models.function import AgentInfo, FunctionModel

from analyst.agent import AnalystOutput, EntityResolution, VerdictAssessment
from auditor.compare import compare, settle_verdict
from auditor.models import IndependentAssessment
from common.models import Confidence, Verdict
from loop import VerificationResult
from loop.rewrite import deciding_reasoning, needs_rewrite, rewrite_step
from tests.loop_harness import (
    ENTITY_NAME,
    analyst_args,
    capturing_model,
    claim_spec,
    loop_config,
    rewriter_args,
    scripted_agents,
    write_entity,
)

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
    from tests.loop_harness import failing_model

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
