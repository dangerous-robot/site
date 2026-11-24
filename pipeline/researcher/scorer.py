"""URL Scorer: scores search candidates by relevance to a claim (tool-free, Haiku)."""
from __future__ import annotations

import math
import re
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, field_validator
from pydantic_ai import Agent

from common.models import SubQuestion


class SearchCandidate(BaseModel):
    url: str
    title: str
    snippet: str
    from_query: str
    publisher_quality: str = "secondary"
    # Full pre-extracted body when the search backend supplied one
    # (Tavily's `raw_content`; Brave returns ``None``). Carried through
    # the scorer untouched so the ingestor can skip a live fetch.
    raw_content: str | None = None


# The keep threshold ("worth fetching"); a missing or unreadable score gets it.
DEFAULT_SCORE = 3.0


# No candidate has this number, so a reply the parser cannot read lands on the
# "unknown number" path in code instead of failing validation.
UNKNOWN_NUMBER = 0

# Whole-string match only: pulling digits out of any text would read an echoed
# URL such as ``https://example.gov/reports/5`` as candidate 5.
_NUMBER_TEXT = re.compile(r"\s*(?:candidate\s*)?#?\s*(\d+)\s*", re.IGNORECASE)


def _coerce_number(v: object) -> int:
    # Forgiving for the same reason as the score: a failed validation retries
    # and then falls back to every candidate tagged with every sub-question.
    if isinstance(v, bool):
        return UNKNOWN_NUMBER
    if isinstance(v, int):
        return v
    if isinstance(v, float):
        return int(v) if v.is_integer() else UNKNOWN_NUMBER
    if isinstance(v, str):
        match = _NUMBER_TEXT.fullmatch(v)
        return int(match.group(1)) if match else UNKNOWN_NUMBER
    return UNKNOWN_NUMBER


CandidateNumber = Annotated[int, BeforeValidator(_coerce_number)]


class ScoredCandidate(BaseModel):
    # A missing number is read as unknown, not as a failed answer, but the
    # schema the model sees still asks for it.
    model_config = ConfigDict(json_schema_extra={"required": ["number", "addresses"]})

    number: CandidateNumber = Field(
        default=UNKNOWN_NUMBER,
        description="The candidate's number from the prompt (the `Candidate N` line).",
    )
    addresses: list[str] = Field(
        description=(
            "Sub-question ids (each matches a SubQuestion.id within the same "
            "ResearchPlan) this candidate is judged to address. Non-empty by "
            "construction; only kept candidates carry `addresses`."
        ),
    )
    score: float = Field(
        default=DEFAULT_SCORE,
        description="The candidate's highest per-sub-question score (1 to 5).",
    )

    @field_validator("score", mode="before")
    @classmethod
    def _coerce_score(cls, v: object) -> float:
        # Unbounded and forgiving on purpose: a failed validation retries and
        # then falls back to every candidate tagged with every sub-question,
        # which loses all scores and tags over one odd value.
        if isinstance(v, bool):
            return DEFAULT_SCORE
        try:
            score = float(v)  # type: ignore[arg-type]
        except (TypeError, ValueError):
            return DEFAULT_SCORE
        return score if math.isfinite(score) else DEFAULT_SCORE


class ScoredURLs(BaseModel):
    kept: list[ScoredCandidate]
    dropped: list[CandidateNumber]
    rationale: str


_SCORER_INSTRUCTIONS = """\
You are a source relevance scorer. Given a claim, entity name, a list of sub-questions decomposing the claim, and a list of search result candidates (title + snippet only), score each candidate per sub-question for relevance.

Scoring scale (applied per sub-question):
- 5: Directly addresses this sub-question with likely primary-source or independent evidence
- 4: Clearly relevant to this sub-question, likely to contain useful facts or data
- 3: Possibly relevant; worth fetching to check
- 2: Tangentially related; unlikely to contain sub-question-specific evidence
- 1: Not relevant; about a different topic, entity, or time period

Rules:
- Score each candidate against EACH sub-question separately on the title and snippet only — do not assume body content.
- Keep a candidate (in the `kept` list) when it scores >= 3 on AT LEAST ONE sub-question.
- For each kept candidate, set `addresses` to the list of sub-question ids on which it scored >= 3. `addresses` must be non-empty.
- For each kept candidate, set `score` to its highest score across the sub-questions.
- Never drop a candidate because it repeats or duplicates another candidate; duplicates are merged after scoring. Score each one on its own.
- Drop a candidate (in the `dropped` list) only when it scores < 3 on EVERY sub-question.
- Each candidate is numbered (`Candidate 1`, `Candidate 2`, ...). Refer to a candidate by its number only: set `number` on a kept candidate and list numbers in `dropped`. Read the URL to judge the candidate, but never write a URL in your answer.
- Every candidate number must appear in either `kept` or `dropped`. No omissions.
- Include a brief `rationale` summarizing the scoring decisions across sub-questions.
- When parent company is provided, sources about the parent company are relevant to claims about the subsidiary.
- Each candidate has a `publisher_quality` label: `primary` (company or regulatory), `secondary` (academic, research, news), `tertiary` (advocacy, community), or `forum` (Reddit, Quora, HN, etc.).
- Use publisher quality as a per-sub-question tiebreaker: prefer primary > secondary > tertiary. Score forum candidates <= 2 unless no higher-quality alternatives exist in this candidate set.
- ENTITY DISAMBIGUATION: when an `Official website` is provided, the entity is the organization at that domain. Score candidates whose URL belongs to a *different* organization that merely shares a similar name as 1 (level: "different entity"), even if their snippet superficially matches a sub-question. The canonical website's own pages and well-known third-party coverage of the *same* organization (its press, regulator filings, profile databases) remain in scope.
- When `Avoid results about` is provided, candidates clearly about those topics or organizations score 1.
"""

url_scorer_agent = Agent(
    "test",
    output_type=ScoredURLs,
    system_prompt=_SCORER_INSTRUCTIONS,
    retries=2,
)


def build_scorer_prompt(
    entity: str | None,
    claim: str,
    candidates: list[SearchCandidate],
    sub_questions: list[SubQuestion],
    parent_company: str | None = None,
    website: str | None = None,
    avoid: list[str] | None = None,
    legal_name: str | None = None,
    founded: int | None = None,
) -> str:
    entity_block = f"Entity: {entity or '(unknown)'}\n"
    if legal_name:
        entity_block += f"Legal name: {legal_name}\n"
    if founded is not None:
        entity_block += f"Founded: {founded}\n"
    if parent_company:
        entity_block += f"Parent company: {parent_company}\n"
    if website:
        entity_block += f"Official website: {website}\n"
    if avoid:
        entity_block += f"Avoid results about: {', '.join(avoid)}\n"
    sub_question_block = "Sub-questions:\n" + "\n".join(
        f"- {sq.id}: {sq.question} (rationale: {sq.rationale})"
        for sq in sub_questions
    )
    candidate_text = "\n".join(
        f"Candidate {n}\nURL: {c.url}\nTitle: {c.title}\nSnippet: {c.snippet}\nPublisher quality: {c.publisher_quality}\n"
        for n, c in enumerate(candidates, start=1)
    )
    return (
        entity_block
        + f"Claim: {claim}\n\n"
        + sub_question_block
        + f"\n\nCandidates:\n{candidate_text}"
    )
