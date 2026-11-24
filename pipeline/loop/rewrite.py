"""The rewrite step: the claim's narrative and takeaway for a verdict the settlement moved.

The step runs after the pipeline settled on a verdict other than the
analyst's (on an Evaluator rerun, other than the claim file's), through the
tie-breaker or a same-side pair. It sends the
rewriter the settled verdict, the reasoning that decided it, the text written
for the replaced verdict and the sources the verdict was graded on. It never
grades: verdict, confidence and level stay as the pipeline set them. The
result is the text the writer puts on the claim and the sidecar's
``rewrite`` block; the step writes nothing.
"""

from __future__ import annotations

from analyst.citations import clean_citations
from common.models import Confidence, FailureInfo, resolve_model
from loop.analyse import _failure_from_exc, _run_agent_once
from loop.restate import _restate_source
from loop.rewriter.models import RewriteBundle, RewriteResult, RewriterDeps
from loop.spec import ClaimSpec, VerificationResult, VerifyConfig
from orchestrator.persistence import _CAPPED_LEVELS, _enum_value

SCHEMA_VERSION = 1


def needs_rewrite(comparison) -> bool:
    """True when the settled verdict is not the analyst's, with or without a tie-breaker.

    The test is on the verdicts, not ``rule_applied``: a three-way split can
    settle on the analyst's verdict, and then the narrative already fits. A
    same-side pair settled on the Evaluator's weaker verdict needs the
    rewrite too, or the narrative argues for the stronger one.
    """
    return (
        comparison is not None
        and comparison.pipeline_verdict is not None
        and comparison.pipeline_verdict != comparison.primary_verdict
    )


def rewrite_trigger(comparison) -> str:
    """The ``trigger`` a full run records: ``"tie-broken"``, or ``"same-side"`` when no tie-breaker ran."""
    return "tie-broken" if comparison.tiebreaker_verdict is not None else "same-side"


def deciding_reasoning(comparison) -> str:
    """The reasoning of the side the pipeline settled on.

    A three-way split can settle on the Evaluator's verdict, and the
    tie-breaker's reasoning then argues for a third one. A same-side pair
    settles with no tie-breaker, on the Evaluator's verdict when it moves.
    """
    if comparison.pipeline_verdict == comparison.tiebreaker_verdict:
        return comparison.tiebreaker_reasoning or ""
    return comparison.reasoning


async def rewrite_step(
    result: VerificationResult,
    spec: ClaimSpec,
    cfg: VerifyConfig,
    *,
    sources: list[dict],
    trigger: str,
) -> tuple[RewriteResult | None, FailureInfo | None]:
    """One rewriter attempt; ``(rewrite, None)`` or ``(None, failure)``.

    ``sources`` are the sources the verdict was graded on. The text replaced
    is ``result.analyst_output``'s, which on an Evaluator rerun is the claim
    file's. A takeaway comes back only when one was sent.
    """
    from loop.rewriter.agent import build_rewriter_prompt, rewriter_agent

    comparison = result.consistency
    verdict = result.analyst_output.verdict
    confidence = comparison.pipeline_confidence.value
    if result.level_clamp and _enum_value(verdict.verification_level) in _CAPPED_LEVELS:
        # The cap ``write_claim_run`` applies. A rerun has no level fit note
        # in memory, so its writer records the confidence as written.
        confidence = Confidence.LOW.value
    bundle = RewriteBundle(
        statement=spec.statement,
        grading_rule=spec.grading_rule,
        verdict=comparison.pipeline_verdict.value,
        confidence=confidence,
        rule_applied=comparison.rule_applied,
        deciding_reasoning=deciding_reasoning(comparison),
        replaced_verdict=comparison.primary_verdict.value,
        narrative=(verdict.narrative or "").strip(),
        takeaway=verdict.takeaway or None,
        entity_name=spec.entity.entity_name,
        entity_type=getattr(spec.entity.entity_type, "value", str(spec.entity.entity_type)),
        sources=[_restate_source(sd, "cited") for sd in sources],
    )
    model_spec = cfg.model_for("rewriter")

    with rewriter_agent.override(model=resolve_model(model_spec)):
        output, _, exc = await _run_agent_once(
            rewriter_agent, build_rewriter_prompt(bundle), cfg.rewriter_timeout_s,
            deps=RewriterDeps(takeaway_sent=bundle.takeaway is not None),
        )
    if output is None:
        return None, _failure_from_exc(
            exc or RuntimeError("the rewriter returned no output"), step="rewriter", agent="rewriter",
            model=model_spec, timeout_s=cfg.rewriter_timeout_s,
        )

    narrative, _unresolved = clean_citations(output.narrative, sources)
    takeaway = output.takeaway if bundle.takeaway is not None else None
    block = {
        "schema_version": SCHEMA_VERSION,
        "model": model_spec,
        "trigger": trigger,
        "verdict": bundle.verdict,
        "confidence": bundle.confidence,
        "replaced_verdict": bundle.replaced_verdict,
        "replaced": {"narrative": bundle.narrative, "takeaway": bundle.takeaway},
    }
    return RewriteResult(narrative=narrative, takeaway=takeaway, block=block), None
