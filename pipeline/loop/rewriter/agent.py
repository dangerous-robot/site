"""Rewriter agent: the claim's narrative and takeaway for a verdict the settlement moved.

It sees the settled verdict, the reasoning that decided it, the text written
for the replaced verdict and the sources the verdict was graded on. It does
not grade: the verdict and confidence it is given are final.
"""

from __future__ import annotations

from pathlib import Path

from pydantic_ai import Agent, ModelRetry, RunContext

from common.instructions import common, load_instructions
from loop.restater.agent import source_lines
from loop.rewriter.models import RewriteBundle, RewriteOutput, RewriterDeps

_INSTRUCTIONS = load_instructions(Path(__file__).resolve().parent, common("verdict-scale.md"))

rewriter_agent = Agent(
    "test",
    system_prompt=_INSTRUCTIONS,
    output_type=RewriteOutput,
    deps_type=RewriterDeps,
    retries=2,
)


@rewriter_agent.output_validator
def _takeaway_when_one_was_sent(ctx: RunContext[RewriterDeps], output: RewriteOutput) -> RewriteOutput:
    """Ask again when a takeaway was sent and none came back: the old one would stay on disk."""
    if ctx.deps is not None and ctx.deps.takeaway_sent and not output.takeaway:
        raise ModelRetry(
            "A takeaway was given, so return a rewritten takeaway for the settled verdict: "
            "one complete sentence of at most 200 characters, with no source citation."
        )
    return output


def build_rewriter_prompt(bundle: RewriteBundle) -> str:
    """The rewriter's user prompt for ``bundle``."""
    lines = [f"Claim statement: {bundle.statement}"]
    if bundle.grading_rule:
        lines += ["", "Grading rule (how the evidence maps to a verdict):", bundle.grading_rule.strip()]
    settled = f"Settled verdict: {bundle.verdict} ({bundle.confidence} confidence)"
    if bundle.rule_applied == "same-side-weaker":
        settled += (
            "; the analyst and the Evaluator gave verdicts on the same side of the scale, "
            "so the weaker one stands (same-side-weaker)"
        )
    elif bundle.rule_applied:
        settled += f"; settled by the tie-breaker ({bundle.rule_applied})"
    lines += ["", settled, f"Replaced verdict: {bundle.replaced_verdict}"]
    lines += ["", "Reasoning that decided the settled verdict:", bundle.deciding_reasoning.strip() or "(none)"]
    lines += ["", "Narrative written for the replaced verdict:", bundle.narrative.strip() or "(none)"]
    if bundle.takeaway:
        lines += ["", "Takeaway written for the replaced verdict:", bundle.takeaway.strip()]
    else:
        lines += ["", "Takeaway: none was given. Return no takeaway."]
    lines += ["", f"Entity: {bundle.entity_name}"]
    if bundle.entity_type:
        lines.append(f"Type: {bundle.entity_type}")
    lines += ["", "Sources:"]
    for i, src in enumerate(bundle.sources, 1):
        lines += source_lines(src, f"Source {i}")
    return "\n".join(lines)
