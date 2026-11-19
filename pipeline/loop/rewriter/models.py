"""The rewriter's input bundle, its output model and the step's result.

The output holds only the narrative and the takeaway: verdict, confidence,
level and ``seo_title`` stay as the pipeline set them, and an extra key is
asked again rather than dropped.
"""

from __future__ import annotations

from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, Field, field_validator

from analyst.agent import _reject_if_truncated, _surround_lists_with_blanks
from analyst.citations import has_citation_reference
from loop.restater.models import RestateSource


class RewriteBundle(BaseModel):
    """Everything the rewriter's prompt is built from."""

    statement: str
    grading_rule: str | None = None
    verdict: str
    confidence: str
    rule_applied: str | None = None
    # The reasoning of the side whose verdict the pipeline settled on.
    deciding_reasoning: str = ""
    replaced_verdict: str
    narrative: str = ""
    takeaway: str | None = None
    entity_name: str
    entity_type: str = ""
    # The sources the verdict was graded on, in prompt order: "Source N" is
    # ``sources[N - 1]``.
    sources: list[RestateSource] = Field(default_factory=list)


class RewriteOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    narrative: str = Field(
        description="2-5 sentences for the settled verdict. Cite sources by title. Factual, not evaluative."
    )
    takeaway: str | None = Field(
        default=None,
        description="One sentence a reader would want to repeat (max 200 chars); only when one was given.",
        max_length=200,
    )

    @field_validator("narrative")
    @classmethod
    def _normalize_narrative_lists(cls, v: str) -> str:
        return _surround_lists_with_blanks(v)

    @field_validator("takeaway")
    @classmethod
    def _takeaway_complete_sentence_without_citations(cls, v: str | None) -> str | None:
        if v is None:
            return v
        _reject_if_truncated(v, require_sentence_end=True)
        if has_citation_reference(v):
            raise ValueError(
                "cites a source (【...】 token or \"Source N\"); the takeaway names no source"
            )
        return v


@dataclass(frozen=True)
class RewriterDeps:
    """What the rewriter's output check needs: whether a takeaway was sent."""

    takeaway_sent: bool


class RewriteResult(BaseModel):
    """The rewritten text and the sidecar's ``rewrite`` block; the writer writes both."""

    narrative: str
    takeaway: str | None = None
    block: dict
