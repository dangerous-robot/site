"""The restate step: ranked restatements of a claim whose verdict is weak or was tie-broken.

The step runs after the Evaluator (and the tie-breaker, when it ran) has
settled the pipeline verdict. It sends the restater the run's consulted
sources plus the best-matching sources already in ``research/sources/``,
then checks what comes back in code: evidence refs must name a sent source,
quotes are searched in the source text, decisiveness and confidence are
capped by what was verified, fidelity is capped when a scope word is added
or dropped, a candidate about another entity is dropped, and the candidates
are ranked by fidelity, then decisiveness, then verified supporting quotes;
the model's order breaks only a full tie.
The result is the sidecar's ``restatement`` block; the step writes nothing.
"""

from __future__ import annotations

import logging
import math
import re
from collections import Counter
from collections.abc import Iterable
from pathlib import Path

from common.frontmatter import parse_frontmatter
from common.models import Confidence, FailureInfo, Verdict, VerificationLevel, resolve_model
from common.utils import host_matches, url_host
from ingestor.validation import quote_in_text
from loop.analyse import _failure_from_exc, _run_agent_once
from loop.coverage import _STOP_WORDS, _words
from loop.restater.models import RestateBundle, RestatementProposal, RestateSource, RestaterDeps
from loop.spec import ClaimSpec, VerificationResult, VerifyConfig, _cfg_repo_root
from orchestrator.entity_resolution import ResolvedEntity
from orchestrator.persistence import load_source_dict

logger = logging.getLogger(__name__)

WEAK_VERDICTS = frozenset({Verdict.UNVERIFIED, Verdict.MIXED, Verdict.NOT_APPLICABLE})
# 2 adds fidelity, fidelity_claimed, keeps_scope and scope_check to each candidate.
SCHEMA_VERSION = 2

# Scope words, matched as whole words. The model grades its own candidates,
# so code caps the fidelity it claims when a scope word is added or dropped.
SCOPE_UNIVERSAL = ("all", "every", "any", "always", "never", "none", "entirely")
# A partial scope widened to one of these reads as broadened.
SCOPE_MAJORITY = ("most", "mostly", "usually", "typically")
# A threshold the candidate replaces with an exact figure keeps the point.
SCOPE_THRESHOLD = ("more than", "fewer than", "less than", "at least", "at most", "nearly", "roughly")
# "not all" says some members lack the fact, so it is a partial scope.
SCOPE_NEGATED_UNIVERSAL = ("not all", "not every")
SCOPE_PARTIAL = (
    "some", "many", "several", "few", "often", "sometimes", "half", "rarely",
    *SCOPE_MAJORITY, *SCOPE_THRESHOLD, *SCOPE_NEGATED_UNIVERSAL,
)
_YEAR = re.compile(r"(?:19|20)\d\d")
FIDELITY_CAP_BROADENED = 2
FIDELITY_CAP_SCOPE_LOST = 3
# An unscored candidate ranks below a scored 1; a midpoint default would let
# it outrank a candidate the model scored 2.
FIDELITY_UNSCORED = 0

# Pool ranking weights: a source that names the entity counts most, then one
# that uses the statement's words, then one that uses the sub-questions'.
_ENTITY_WEIGHT = 3
_STATEMENT_WEIGHT = 2
_SUB_QUESTION_WEIGHT = 1
_MAX_HITS = 3
_MIN_TERM_LENGTH = 3

_SELF_REPORTED_LEVELS = frozenset({VerificationLevel.CLAIMED, VerificationLevel.SELF_REPORTED})


def needs_restatement(comparison) -> str | None:
    """The trigger for a settled comparison: ``"weak-verdict"``, ``"tie-broken"`` or None.

    A weak pipeline verdict wins even when the tie-breaker ran; evidence
    gaps alone never trigger a restatement.
    """
    if comparison is None:
        return None
    verdict = comparison.pipeline_verdict
    if verdict is not None and Verdict(verdict) in WEAK_VERDICTS:
        return "weak-verdict"
    if comparison.tiebreaker_verdict is not None:
        return "tie-broken"
    return None


# --------------------------------------------------------------------------- #
# The same-entity rule                                                          #
# --------------------------------------------------------------------------- #


def _name_words(text: str) -> list[str]:
    # A trailing "s" is ignored on both sides, so "US data center operators"
    # names "US Data Centers".
    return [w[:-1] if len(w) > 1 and w.endswith("s") else w for w in _words(text)]


def names_entity(text: str, names: Iterable[str]) -> bool:
    """True when ``text`` names one of ``names``: whole words, case-insensitive."""
    words = _name_words(text)
    for name in names:
        target = _name_words(name)
        n = len(target)
        if n and any(words[i:i + n] == target for i in range(len(words) - n + 1)):
            return True
    return False


def _own_names(entity: ResolvedEntity) -> list[str]:
    return [entity.entity_name, entity.legal_name or "", *(entity.aliases or [])]


def _dedupe(names: Iterable[str]) -> tuple[str, ...]:
    seen: dict[str, str] = {}
    for name in names:
        name = (name or "").strip()
        if name and name.lower() not in seen:
            seen[name.lower()] = name
    return tuple(seen.values())


def allowed_names(resolved: ResolvedEntity, statement: str, repo_root: Path) -> tuple[str, ...]:
    """The names a candidate may use: the entity's own, plus any entity file's the statement names.

    A subject claim often names products ("a prompt to Gemini or ChatGPT");
    a candidate narrowed to one of them is still about the claim, while a
    switch to an entity the original never named is not.
    """
    names = list(_own_names(resolved))
    entities_dir = repo_root / "research" / "entities"
    for path in sorted(entities_dir.rglob("*.md")) if entities_dir.is_dir() else []:
        try:
            fm, _ = parse_frontmatter(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        file_names = [fm.get("name") or "", *(a for a in fm.get("aliases") or [] if isinstance(a, str))]
        if names_entity(statement, [n for n in file_names if n]):
            names.extend(file_names)
    return _dedupe(names)


# --------------------------------------------------------------------------- #
# The pool                                                                      #
# --------------------------------------------------------------------------- #


def _terms(text: str) -> set[str]:
    return {w for w in _words(text) if len(w) >= _MIN_TERM_LENGTH and w not in _STOP_WORDS}


def _query_terms(entity: ResolvedEntity, statement: str, sub_question_texts: Iterable[str]) -> dict[str, int]:
    weights: dict[str, int] = {}
    for text, weight in (
        *((t, _SUB_QUESTION_WEIGHT) for t in sub_question_texts),
        (statement, _STATEMENT_WEIGHT),
        *((n, _ENTITY_WEIGHT) for n in _own_names(entity) if n),
    ):
        for term in _terms(text):
            weights[term] = max(weights.get(term, 0), weight)
    return weights


def _source_tokens(sd: dict) -> list[str]:
    parts = [sd.get("title"), sd.get("publisher"), sd.get("summary"), *(sd.get("key_quotes") or []), sd.get("body")]
    return _words(" ".join(p for p in parts if isinstance(p, str)))


def _score(sd: dict, weights: dict[str, int]) -> float:
    tokens = _source_tokens(sd)
    counts = Counter(tokens)
    raw = sum(w * min(counts[t], _MAX_HITS) for t, w in weights.items() if counts[t])
    return raw / math.log(2 + len(tokens)) if raw else 0.0


def _excluded_domains(entity: ResolvedEntity) -> list[str]:
    hints = entity.search_hints
    entries = hints.exclude if hints is not None else []
    return [e.strip().lower().removeprefix("www.") for e in entries if "." in e and " " not in e.strip()]


def rank_disk_pool(
    repo_root: Path,
    *,
    entity: ResolvedEntity,
    statement: str,
    sub_question_texts: Iterable[str] = (),
    skip_ids: Iterable[str] = (),
) -> list[dict]:
    """Every stored source not in ``skip_ids`` that scores above zero, best first.

    The score sums each query term's weight times its hits (at most three),
    divided by the log of the source's length so a long page does not win
    by length; ties go by source id. A source whose host matches a
    domain-shaped ``search_hints.exclude`` entry is left out.
    """
    sources_dir = repo_root / "research" / "sources"
    if not sources_dir.is_dir():
        return []
    weights = _query_terms(entity, statement, sub_question_texts)
    excluded = _excluded_domains(entity)
    skip = set(skip_ids)
    scored: list[tuple[float, str, dict]] = []
    for path in sources_dir.rglob("*.md"):
        sid = path.relative_to(sources_dir).with_suffix("").as_posix()
        if sid in skip:
            continue
        sd = load_source_dict(sid, repo_root)
        if sd is None:
            continue
        host = url_host(sd.get("url"))
        if host and any(host_matches(host, d) for d in excluded):
            continue
        score = _score(sd, weights)
        if score > 0:
            scored.append((score, sid, sd))
    scored.sort(key=lambda t: (-t[0], t[1]))
    return [sd for _score_, _sid, sd in scored]


def _restate_source(sd: dict, marker: str) -> RestateSource:
    return RestateSource(
        id=sd.get("source_id") or "",
        marker=marker,
        title=sd.get("title") or "",
        publisher=sd.get("publisher") or "",
        kind=sd.get("kind") or "",
        independence=sd.get("independence") or "",
        summary=sd.get("summary") or "",
        key_quotes=[q for q in sd.get("key_quotes") or [] if isinstance(q, str)],
        body=sd.get("body") or "",
    )


# --------------------------------------------------------------------------- #
# The code-side checks                                                          #
# --------------------------------------------------------------------------- #


def _source_fields(sd: dict) -> list[str]:
    fields = [sd.get("title"), sd.get("summary"), *(sd.get("key_quotes") or []), sd.get("body")]
    return [f for f in fields if isinstance(f, str)]


def _refs(refs, sources_by_id: dict[str, dict]) -> list[dict]:
    # One quote rule for the ingest check and the restater (``quote_in_text``).
    return [
        {"source": r.source, "quote": r.quote,
         "quote_verified": any(quote_in_text(r.quote, f) for f in _source_fields(sources_by_id[r.source])),
         "note": r.note}
        for r in refs
        if r.source in sources_by_id
    ]


def _has_phrase(words: list[str], phrases: Iterable[str]) -> bool:
    for phrase in phrases:
        target = phrase.split()
        n = len(target)
        if any(words[i:i + n] == target for i in range(len(words) - n + 1)):
            return True
    return False


def _scope_words(text: str) -> list[str]:
    # Unlike ``_words``, a hyphenated word stays one word ("all-electric" is
    # not "all") and a percentage keeps its "%".
    return re.findall(r"[\w%]+(?:-[\w%]+)*", text.lower())


_NEGATED = {p.split()[1] for p in SCOPE_NEGATED_UNIVERSAL}


def _universal_words(words: list[str]) -> set[str]:
    # The "all" in "not all" belongs to a partial scope, not a universal one.
    return {w for i, w in enumerate(words)
            if w in SCOPE_UNIVERSAL and not (w in _NEGATED and i and words[i - 1] == "not")}


def _has_number(words: list[str]) -> bool:
    # A year ("in 2024") is a time frame, not a figure that can stand in for a threshold.
    return any(any(ch.isdigit() for ch in w) and not _YEAR.fullmatch(w) for w in words)


def scope_check(original: str, text: str) -> str:
    """How ``text`` treats the scope words of ``original``: ``broadened``, ``lost``, ``kept`` or ``none``.

    ``broadened``: the candidate has a universal word ("all", "every") the
    original lacks, or a majority word ("most", "usually") where the
    original has a partial word ("some", "not all") and no majority word.
    ``lost``: the original has a scope word and the candidate has none.
    ``kept``: the original has one and so does the candidate, or the
    original's only scope words are thresholds ("more than 4%") and both
    sentences have a number. ``none``: the original has none.

    Whole words only. Not caught: a synonym outside the lists, a bare group
    name that reads as "all", a dropped point with no scope word, and a
    scope word that moves to a different noun ("some data centers ... all
    sites"). False hits: "every year" reads as an added "every", and "do not
    always" reads as an added "always".
    """
    o_words, t_words = _scope_words(original), _scope_words(text)
    if _universal_words(t_words) - _universal_words(o_words):
        return "broadened"
    if (_has_phrase(t_words, SCOPE_MAJORITY) and not _has_phrase(o_words, SCOPE_MAJORITY)
            and _has_phrase(o_words, SCOPE_PARTIAL)):
        return "broadened"
    scope_words = (*SCOPE_UNIVERSAL, *SCOPE_PARTIAL)
    if not _has_phrase(o_words, scope_words):
        return "none"
    if _has_phrase(t_words, scope_words):
        return "kept"
    other = [p for p in scope_words if p not in SCOPE_THRESHOLD]
    threshold_only = not _has_phrase(o_words, other)
    return "kept" if threshold_only and _has_number(o_words) and _has_number(t_words) else "lost"


def capped_fidelity(claimed: int | None, keeps_scope: bool | None, check: str) -> int | None:
    """``claimed`` after the scope caps; an unscored candidate stays unscored."""
    if claimed is None:
        return None
    if check == "broadened":
        return min(claimed, FIDELITY_CAP_BROADENED)
    if check == "lost" or keeps_scope is False:
        return min(claimed, FIDELITY_CAP_SCOPE_LOST)
    return claimed


def _settles_nothing(c: dict) -> bool:
    # The decisiveness floor: a candidate the sources cannot settle sorts after
    # every one they can, whatever its fidelity, because the operator spends
    # one paid run on rank 1 and the most faithful candidate is often a near
    # copy of the unsettled original. Kept to this function and its use in
    # _rank_key so it can be removed alone.
    return (c.get("decisiveness") or 0) <= 1


def _verified_support(c: dict) -> int:
    return sum(1 for r in c.get("supporting") or [] if isinstance(r, dict) and r.get("quote_verified"))


def _rank_key(c: dict) -> tuple:
    return (_settles_nothing(c), -(c.get("fidelity") or FIDELITY_UNSCORED),
            -(c.get("decisiveness") or 0), -_verified_support(c))


def rank_candidates(candidates: list[dict]) -> list[dict]:
    """``candidates`` sorted by fidelity, then decisiveness, then verified supporting quotes; ranks from 1.

    A candidate at decisiveness 1 or below sorts after every other. The
    sort is stable and never reads the text, so a full tie keeps the
    model's order. Returns copies; the input is unchanged. A stored block
    is never re-ranked: picks resolve by its stored ``rank``.
    """
    return [{**c, "rank": i} for i, c in enumerate(sorted(candidates, key=_rank_key), 1)]


def evaluate_proposal(
    proposal: RestatementProposal,
    sources_by_id: dict[str, dict],
    names: tuple[str, ...],
    max_candidates: int,
    *,
    statement: str,
) -> tuple[list[dict], list[dict]]:
    """The ranked candidates and the dropped ones, after the code-side checks.

    A ref to a source that was not sent is dropped; a quote not found in its
    source is kept and marked unverified. Without a verified supporting
    quote decisiveness is at most 2, and an ``unverified`` candidate is at
    most 1; at 1 or less the candidate needs new research. A ``claimed`` or
    ``self-reported`` level caps confidence at low. Fidelity is capped at 2
    when the candidate widens ``statement``'s scope (``broadened``), and
    at 3 when it drops ``statement``'s scope word or the model says it does
    not keep the scope (``scope_check`` lists what counts). A candidate that
    names none of ``names`` is dropped. The rest are ranked by
    ``rank_candidates``.
    """
    kept: list[dict] = []
    dropped: list[dict] = []
    for c in proposal.candidates:
        if not names_entity(c.text, names):
            dropped.append({"text": c.text, "reason": f"names none of the claim's entity names: {', '.join(names)}"})
            continue
        supporting = _refs(c.supporting, sources_by_id)
        contradicting = _refs(c.contradicting, sources_by_id)
        decisiveness = c.decisiveness
        if not any(r["quote_verified"] for r in supporting):
            decisiveness = min(decisiveness, 2)
        if c.expected_verdict == Verdict.UNVERIFIED:
            decisiveness = min(decisiveness, 1)
        confidence = c.expected_confidence
        if c.verification_level_estimate in _SELF_REPORTED_LEVELS and confidence != Confidence.LOW:
            confidence = Confidence.LOW
        check = scope_check(statement, c.text)
        kept.append({
            "rank": 0,
            "text": c.text,
            "frame": c.frame.value,
            "expected_verdict": c.expected_verdict.value,
            "expected_confidence": confidence.value,
            "verification_level_estimate": c.verification_level_estimate.value,
            "decisiveness": decisiveness,
            "fidelity": capped_fidelity(c.fidelity, c.keeps_scope, check),
            "fidelity_claimed": c.fidelity,
            "keeps_scope": c.keeps_scope,
            "scope_check": check,
            "needs_new_research": c.needs_new_research or decisiveness <= 1,
            "supporting": supporting,
            "contradicting": contradicting,
            "rationale": c.rationale,
        })
    if kept and all(c["fidelity"] is None for c in kept):
        # Ranking then falls back to decisiveness alone; a model that never
        # scores fidelity is worth seeing in the log.
        logger.warning("restater scored no candidate's fidelity; %d ranked by decisiveness alone", len(kept))
    return rank_candidates(kept)[:max_candidates], dropped


# --------------------------------------------------------------------------- #
# The step                                                                      #
# --------------------------------------------------------------------------- #


async def restate_step(
    result: VerificationResult,
    spec: ClaimSpec,
    cfg: VerifyConfig,
    *,
    cited_ids: Iterable[str],
    trigger: str,
) -> tuple[dict | None, FailureInfo | None]:
    """One restater attempt; ``(block, None)`` or ``(None, failure)``.

    The pool is the run's consulted sources, all sent and first (``[cited]``
    when the claim lists them, ``[consulted]`` otherwise), then the ranked
    disk pool (``[archive]``) up to ``cfg.restate_pool_size`` in all.
    """
    from loop.restater.agent import build_restater_prompt, restater_agent

    repo_root = _cfg_repo_root(cfg)
    comparison = result.consistency
    cited = set(cited_ids)
    consulted = [sd for sd in result.sources if sd.get("source_id")]
    sub_question_texts = [sq.question for sq in result.sub_questions]
    sub_question_texts += [q for qs in result.queries_by_sub_question.values() for q in qs]
    disk = rank_disk_pool(
        repo_root, entity=spec.entity, statement=spec.statement,
        sub_question_texts=sub_question_texts, skip_ids=[sd["source_id"] for sd in consulted],
    )
    room = max(0, cfg.restate_pool_size - len(consulted))
    sent_disk = disk[:room]
    sources = [
        _restate_source(sd, "cited" if sd["source_id"] in cited else "consulted") for sd in consulted
    ] + [_restate_source(sd, "archive") for sd in sent_disk]
    sources_by_id = {sd["source_id"]: sd for sd in [*consulted, *sent_disk]}

    verdict = comparison.pipeline_verdict or comparison.primary_verdict
    confidence = comparison.pipeline_confidence or comparison.primary_confidence
    bundle = RestateBundle(
        statement=spec.statement,
        pipeline_verdict=Verdict(verdict).value,
        pipeline_confidence=Confidence(confidence).value,
        tiebreak_rule=comparison.rule_applied if comparison.tiebreaker_verdict is not None else None,
        # The narrative the claim will show: the rewritten one when the
        # settled verdict differs from the analyst's, since the analyst's
        # argues for another.
        narrative=(
            result.rewrite.narrative if result.rewrite is not None
            else result.analyst_output.verdict.narrative if result.analyst_output else ""
        ),
        evidence_gaps=list(comparison.evidence_gaps),
        entity_name=spec.entity.entity_name,
        entity_aliases=list(spec.entity.aliases or []),
        entity_type=getattr(spec.entity.entity_type, "value", str(spec.entity.entity_type)),
        entity_description=spec.entity.entity_description or "",
        max_candidates=cfg.restate_max_candidates,
        sources=sources,
    )
    names = allowed_names(spec.entity, spec.statement, repo_root)
    model_spec = cfg.model_for("restater")

    with restater_agent.override(model=resolve_model(model_spec)):
        proposal, _, exc = await _run_agent_once(
            restater_agent, build_restater_prompt(bundle), cfg.restater_timeout_s,
            deps=RestaterDeps(allowed_names=names),
        )
    if proposal is None:
        return None, _failure_from_exc(
            exc or RuntimeError("the restater returned no output"), step="restater", agent="restater",
            model=model_spec, timeout_s=cfg.restater_timeout_s,
        )

    candidates, dropped = evaluate_proposal(
        proposal, sources_by_id, names, cfg.restate_max_candidates, statement=spec.statement,
    )
    block = {
        "schema_version": SCHEMA_VERSION,
        "model": model_spec,
        "trigger": trigger,
        "original": {"statement": spec.statement, "verdict": bundle.pipeline_verdict,
                     "confidence": bundle.pipeline_confidence},
        "pool": {"consulted": len(consulted), "on_disk": len(disk), "sent": len(sources)},
        "why_unverified": proposal.why_unverified.value,
        "why_unverified_note": proposal.why_unverified_note,
        "candidates": candidates,
        "dropped": dropped,
        "picked": None,
    }
    return block, None
