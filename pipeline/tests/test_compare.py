"""Tests for comparison logic -- pure functions, no mocking."""

from __future__ import annotations

from pathlib import Path

import pytest

from auditor.compare import compare
from auditor.models import IndependentAssessment
from common.models import Confidence, Verdict, VerdictSeverity


def _make_assessment(
    verdict: Verdict,
    confidence: Confidence,
    gaps: list[str] | None = None,
) -> IndependentAssessment:
    return IndependentAssessment(
        verdict=verdict,
        confidence=confidence,
        reasoning="Test reasoning.",
        evidence_gaps=gaps or [],
    )


class TestExactMatch:
    def test_true_true(self) -> None:
        result = compare(
            Verdict.TRUE, Confidence.HIGH,
            _make_assessment(Verdict.TRUE, Confidence.HIGH),
            "test/exact-match", "research/claims/test/exact-match.md",
        )
        assert result.verdict_agrees is True
        assert result.confidence_agrees is True
        assert result.verdict_severity == VerdictSeverity.MATCH
        assert result.needs_review is False

    def test_false_false(self) -> None:
        result = compare(
            Verdict.FALSE, Confidence.LOW,
            _make_assessment(Verdict.FALSE, Confidence.LOW),
            "test/false-match", "research/claims/test/false-match.md",
        )
        assert result.verdict_severity == VerdictSeverity.MATCH
        assert result.needs_review is False


class TestAdjacentSameConfidence:
    def test_true_mostly_true(self) -> None:
        result = compare(
            Verdict.TRUE, Confidence.HIGH,
            _make_assessment(Verdict.MOSTLY_TRUE, Confidence.HIGH),
            "test/adjacent", "research/claims/test/adjacent.md",
        )
        assert result.verdict_agrees is False
        assert result.confidence_agrees is True
        assert result.verdict_severity == VerdictSeverity.ADJACENT
        assert result.needs_review is False

    def test_mixed_mostly_false(self) -> None:
        result = compare(
            Verdict.MIXED, Confidence.MEDIUM,
            _make_assessment(Verdict.MOSTLY_FALSE, Confidence.MEDIUM),
            "test/adjacent-2", "research/claims/test/adjacent-2.md",
        )
        assert result.verdict_severity == VerdictSeverity.ADJACENT
        assert result.needs_review is False


class TestAdjacentConfidenceGap:
    def test_adjacent_verdict_big_confidence_gap_triggers_review(self) -> None:
        result = compare(
            Verdict.TRUE, Confidence.HIGH,
            _make_assessment(Verdict.MOSTLY_TRUE, Confidence.LOW),
            "test/adj-conf-gap", "research/claims/test/adj-conf-gap.md",
        )
        assert result.verdict_severity == VerdictSeverity.ADJACENT
        assert result.confidence_agrees is False
        assert result.needs_review is True

    def test_adjacent_verdict_small_confidence_gap_no_review(self) -> None:
        result = compare(
            Verdict.TRUE, Confidence.HIGH,
            _make_assessment(Verdict.MOSTLY_TRUE, Confidence.MEDIUM),
            "test/adj-small-gap", "research/claims/test/adj-small-gap.md",
        )
        assert result.verdict_severity == VerdictSeverity.ADJACENT
        assert result.needs_review is False


class TestMajorDisagreement:
    def test_true_mixed(self) -> None:
        result = compare(
            Verdict.TRUE, Confidence.HIGH,
            _make_assessment(Verdict.MIXED, Confidence.MEDIUM),
            "test/major", "research/claims/test/major.md",
        )
        assert result.verdict_severity == VerdictSeverity.MAJOR
        assert result.needs_review is True

    def test_mostly_true_mostly_false(self) -> None:
        result = compare(
            Verdict.MOSTLY_TRUE, Confidence.MEDIUM,
            _make_assessment(Verdict.MOSTLY_FALSE, Confidence.MEDIUM),
            "test/major-2", "research/claims/test/major-2.md",
        )
        assert result.verdict_severity == VerdictSeverity.MAJOR
        assert result.needs_review is True


class TestOppositeDisagreement:
    def test_true_false(self) -> None:
        result = compare(
            Verdict.TRUE, Confidence.HIGH,
            _make_assessment(Verdict.FALSE, Confidence.HIGH),
            "test/opposite", "research/claims/test/opposite.md",
        )
        assert result.verdict_severity == VerdictSeverity.OPPOSITE
        assert result.needs_review is True

    def test_true_mostly_false(self) -> None:
        result = compare(
            Verdict.TRUE, Confidence.HIGH,
            _make_assessment(Verdict.MOSTLY_FALSE, Confidence.LOW),
            "test/opposite-2", "research/claims/test/opposite-2.md",
        )
        assert result.verdict_severity == VerdictSeverity.OPPOSITE
        assert result.needs_review is True


class TestUnverified:
    def test_unverified_vs_ordinal(self) -> None:
        result = compare(
            Verdict.TRUE, Confidence.HIGH,
            _make_assessment(Verdict.UNVERIFIED, Confidence.LOW),
            "test/unverified", "research/claims/test/unverified.md",
        )
        assert result.verdict_severity == VerdictSeverity.MAJOR
        assert result.needs_review is True

    def test_ordinal_vs_unverified(self) -> None:
        result = compare(
            Verdict.UNVERIFIED, Confidence.LOW,
            _make_assessment(Verdict.MOSTLY_TRUE, Confidence.MEDIUM),
            "test/unverified-2", "research/claims/test/unverified-2.md",
        )
        assert result.verdict_severity == VerdictSeverity.MAJOR
        assert result.needs_review is True

    def test_both_unverified(self) -> None:
        result = compare(
            Verdict.UNVERIFIED, Confidence.LOW,
            _make_assessment(Verdict.UNVERIFIED, Confidence.LOW),
            "test/both-unverified", "research/claims/test/both-unverified.md",
        )
        assert result.verdict_severity == VerdictSeverity.MATCH
        assert result.needs_review is False


class TestEvidenceGapsTriggerReview:
    def test_match_with_many_gaps_triggers_review(self) -> None:
        result = compare(
            Verdict.TRUE, Confidence.HIGH,
            _make_assessment(Verdict.TRUE, Confidence.HIGH, gaps=[
                "No independent audit",
                "Self-reported data only",
            ]),
            "test/gaps", "research/claims/test/gaps.md",
        )
        assert result.verdict_agrees is True
        assert result.verdict_severity == VerdictSeverity.MATCH
        assert result.needs_review is True

    def test_match_with_one_gap_no_review(self) -> None:
        result = compare(
            Verdict.TRUE, Confidence.HIGH,
            _make_assessment(Verdict.TRUE, Confidence.HIGH, gaps=["Minor gap"]),
            "test/one-gap", "research/claims/test/one-gap.md",
        )
        assert result.needs_review is False

    def test_match_with_zero_gaps_no_review(self) -> None:
        result = compare(
            Verdict.TRUE, Confidence.HIGH,
            _make_assessment(Verdict.TRUE, Confidence.HIGH, gaps=[]),
            "test/no-gaps", "research/claims/test/no-gaps.md",
        )
        assert result.needs_review is False


class TestNeedsReviewReasons:
    def _reasons(self, primary: Verdict, p_conf: Confidence, assessed: Verdict, a_conf: Confidence, gaps: int = 0):
        from auditor.compare import needs_review_reasons

        result = compare(
            primary, p_conf,
            _make_assessment(assessed, a_conf, [f"gap {i}" for i in range(gaps)]),
            "test/x", "research/claims/test/x.md",
        )
        return needs_review_reasons(result)

    def test_major_gap_is_verdict_disagreement(self) -> None:
        assert self._reasons(Verdict.TRUE, Confidence.HIGH, Verdict.MIXED, Confidence.HIGH) == ["verdict disagreement"]

    def test_opposite_gap_is_verdict_disagreement(self) -> None:
        assert self._reasons(Verdict.TRUE, Confidence.HIGH, Verdict.FALSE, Confidence.HIGH) == ["verdict disagreement"]

    def test_adjacent_with_wide_confidence_gap(self) -> None:
        assert self._reasons(Verdict.TRUE, Confidence.HIGH, Verdict.MOSTLY_TRUE, Confidence.LOW) == ["confidence gap"]

    def test_two_evidence_gaps(self) -> None:
        assert self._reasons(Verdict.TRUE, Confidence.HIGH, Verdict.TRUE, Confidence.HIGH, gaps=2) == ["2+ evidence gaps"]

    def test_reasons_combine(self) -> None:
        assert self._reasons(Verdict.TRUE, Confidence.HIGH, Verdict.FALSE, Confidence.LOW, gaps=3) == [
            "verdict disagreement", "2+ evidence gaps",
        ]

    def test_no_reasons_when_not_flagged(self) -> None:
        assert self._reasons(Verdict.TRUE, Confidence.HIGH, Verdict.MOSTLY_TRUE, Confidence.MEDIUM, gaps=1) == []


# --------------------------------------------------------------------------- #
# RE-AT (Rules, findings file, tie-breaker): the settled verdict                   #
# --------------------------------------------------------------------------- #


class TestNeedsTiebreak:
    """The tie-breaker's trigger is "verdicts differ" only, never the gaps reason."""

    def _compare(self, primary: Verdict, assessed: Verdict, gaps: int = 0):
        return compare(
            primary, Confidence.HIGH,
            _make_assessment(assessed, Confidence.HIGH, [f"gap {i}" for i in range(gaps)]),
            "test/x", "research/claims/test/x.md",
        )

    def test_differing_verdicts_need_the_tiebreaker(self) -> None:
        from auditor.compare import needs_tiebreak

        assert needs_tiebreak(self._compare(Verdict.TRUE, Verdict.FALSE)) is True
        assert needs_tiebreak(self._compare(Verdict.UNVERIFIED, Verdict.TRUE)) is True
        assert needs_tiebreak(self._compare(Verdict.MIXED, Verdict.MOSTLY_TRUE)) is True

    def test_mostly_true_against_mostly_false_shares_no_side(self) -> None:
        from auditor.compare import needs_tiebreak

        result = self._compare(Verdict.MOSTLY_TRUE, Verdict.MOSTLY_FALSE)
        assert result.pipeline_verdict is None
        assert needs_tiebreak(result) is True

    def test_agreement_with_many_gaps_needs_no_tiebreaker(self) -> None:
        from auditor.compare import needs_tiebreak

        result = self._compare(Verdict.TRUE, Verdict.TRUE, gaps=3)
        assert result.needs_review is True, "needs_review keeps its meaning for the packet"
        assert needs_tiebreak(result) is False

    def test_agreement_settles_at_compare_time(self) -> None:
        result = self._compare(Verdict.MIXED, Verdict.MIXED)
        assert result.pipeline_verdict == Verdict.MIXED
        assert result.pipeline_confidence == Confidence.HIGH
        assert result.rule_applied == "agreed"
        assert result.tiebreaker_verdict is None

    def test_disagreement_is_unsettled_until_the_tiebreaker(self) -> None:
        result = self._compare(Verdict.MIXED, Verdict.TRUE)
        assert result.pipeline_verdict is None
        assert result.pipeline_confidence is None
        assert result.rule_applied is None


class TestSettleVerdict:
    def _settle(self, primary, p_conf, assessed, a_conf, tiebreak, t_conf):
        from auditor.compare import settle_verdict

        comparison = compare(
            primary, p_conf, _make_assessment(assessed, a_conf), "test/x", "research/claims/test/x.md",
        )
        return settle_verdict(comparison, _make_assessment(tiebreak, t_conf, ["one gap"]))

    def test_match_with_the_analyst(self) -> None:
        settled = self._settle(Verdict.MIXED, Confidence.MEDIUM, Verdict.TRUE, Confidence.HIGH, Verdict.MIXED, Confidence.LOW)
        assert settled.pipeline_verdict == Verdict.MIXED
        assert settled.pipeline_confidence == Confidence.MEDIUM
        assert settled.rule_applied == "tiebreaker-matched-analyst"
        assert settled.tiebreaker_verdict == Verdict.MIXED
        assert settled.tiebreaker_confidence == Confidence.LOW
        assert settled.tiebreaker_reasoning == "Test reasoning."

    def test_match_with_the_evaluator(self) -> None:
        settled = self._settle(Verdict.MIXED, Confidence.MEDIUM, Verdict.TRUE, Confidence.HIGH, Verdict.TRUE, Confidence.LOW)
        assert settled.pipeline_verdict == Verdict.TRUE
        assert settled.pipeline_confidence == Confidence.HIGH
        assert settled.rule_applied == "tiebreaker-matched-evaluator"

    def test_three_way_split_takes_the_weakest_with_its_confidence(self) -> None:
        settled = self._settle(Verdict.TRUE, Confidence.HIGH, Verdict.FALSE, Confidence.HIGH, Verdict.UNVERIFIED, Confidence.LOW)
        assert settled.pipeline_verdict == Verdict.UNVERIFIED
        assert settled.pipeline_confidence == Confidence.LOW
        assert settled.rule_applied == "three-way-split-weakest"

    def test_three_way_split_can_land_on_the_analyst(self) -> None:
        settled = self._settle(Verdict.MIXED, Confidence.LOW, Verdict.TRUE, Confidence.HIGH, Verdict.FALSE, Confidence.HIGH)
        assert settled.pipeline_verdict == Verdict.MIXED
        assert settled.pipeline_confidence == Confidence.LOW

    @pytest.mark.parametrize(
        ("analyst", "evaluator", "tiebreak", "expected"),
        [
            # The tie-breaker shares a side with the analyst.
            (("mostly-true", "medium"), ("mostly-false", "high"), ("true", "high"), ("mostly-true", "medium")),
            (("mostly-false", "low"), ("true", "high"), ("false", "high"), ("mostly-false", "low")),
            # The tie-breaker shares a side with the Evaluator.
            (("mixed", "low"), ("false", "high"), ("mostly-false", "medium"), ("mostly-false", "medium")),
            (("unverified", "high"), ("mostly-true", "high"), ("true", "low"), ("mostly-true", "low")),
        ],
    )
    def test_three_way_split_with_a_shared_side_takes_the_weaker_of_that_pair(
        self, analyst, evaluator, tiebreak, expected,
    ) -> None:
        settled = self._settle(
            Verdict(analyst[0]), Confidence(analyst[1]), Verdict(evaluator[0]), Confidence(evaluator[1]),
            Verdict(tiebreak[0]), Confidence(tiebreak[1]),
        )
        assert (settled.pipeline_verdict, settled.pipeline_confidence) == (Verdict(expected[0]), Confidence(expected[1]))
        assert settled.rule_applied == "three-way-split-same-side"
        assert settled.tiebreaker_verdict == Verdict(tiebreak[0])

    def test_three_way_split_with_no_shared_side_takes_the_lowest_confidence(self) -> None:
        settled = self._settle(Verdict.MOSTLY_TRUE, Confidence.HIGH, Verdict.FALSE, Confidence.MEDIUM, Verdict.MIXED, Confidence.HIGH)
        assert settled.pipeline_verdict == Verdict.MIXED
        assert settled.pipeline_confidence == Confidence.MEDIUM, "the lowest of the three, not the tie-breaker's"
        assert settled.rule_applied == "three-way-split-weakest"
        settled = self._settle(Verdict.MIXED, Confidence.HIGH, Verdict.TRUE, Confidence.HIGH, Verdict.FALSE, Confidence.LOW)
        assert settled.pipeline_verdict == Verdict.MIXED
        assert settled.pipeline_confidence == Confidence.LOW

    def test_settle_keeps_the_comparison_fields(self) -> None:
        settled = self._settle(Verdict.MIXED, Confidence.MEDIUM, Verdict.TRUE, Confidence.HIGH, Verdict.TRUE, Confidence.LOW)
        assert settled.primary_verdict == Verdict.MIXED
        assert settled.assessed_verdict == Verdict.TRUE
        assert settled.verdict_agrees is False
        assert settled.needs_review is True

    def test_settle_without_a_tiebreak_on_a_disagreement_is_refused(self) -> None:
        from auditor.compare import settle_verdict

        comparison = compare(
            Verdict.MIXED, Confidence.MEDIUM, _make_assessment(Verdict.TRUE, Confidence.HIGH),
            "test/x", "research/claims/test/x.md",
        )
        with pytest.raises(ValueError):
            settle_verdict(comparison, None)


class TestSameSidePair:
    """Two verdicts on one side settle on the weaker, at the lower confidence, with no tie-breaker."""

    @pytest.mark.parametrize(
        ("analyst", "evaluator", "expected"),
        [
            (("true", "high"), ("mostly-true", "low"), ("mostly-true", "low")),
            (("mostly-true", "low"), ("true", "high"), ("mostly-true", "low")),
            (("true", "low"), ("mostly-true", "high"), ("mostly-true", "low")),
            (("false", "medium"), ("mostly-false", "high"), ("mostly-false", "medium")),
            (("mostly-false", "high"), ("false", "medium"), ("mostly-false", "medium")),
        ],
    )
    def test_settles_at_compare_time_on_the_weaker_verdict(self, analyst, evaluator, expected) -> None:
        from auditor.compare import needs_tiebreak

        result = compare(
            Verdict(analyst[0]), Confidence(analyst[1]),
            _make_assessment(Verdict(evaluator[0]), Confidence(evaluator[1])),
            "test/x", "research/claims/test/x.md",
        )
        assert result.verdict_agrees is False
        assert (result.pipeline_verdict, result.pipeline_confidence) == (Verdict(expected[0]), Confidence(expected[1]))
        assert result.rule_applied == "same-side-weaker"
        assert result.tiebreaker_verdict is None
        assert needs_tiebreak(result) is False

    def test_needs_review_keeps_its_meaning(self) -> None:
        from auditor.compare import needs_review_reasons

        result = compare(
            Verdict.TRUE, Confidence.HIGH, _make_assessment(Verdict.MOSTLY_TRUE, Confidence.LOW),
            "test/x", "research/claims/test/x.md",
        )
        assert result.needs_review is True
        assert needs_review_reasons(result) == ["confidence gap"]

    def test_settle_verdict_returns_a_same_side_settlement_unchanged(self) -> None:
        from auditor.compare import settle_verdict

        result = compare(
            Verdict.TRUE, Confidence.HIGH, _make_assessment(Verdict.MOSTLY_TRUE, Confidence.MEDIUM),
            "test/x", "research/claims/test/x.md",
        )
        assert settle_verdict(result, None) is result
        assert settle_verdict(result, _make_assessment(Verdict.UNVERIFIED, Confidence.HIGH)) is result


# --------------------------------------------------------------------------- #
# Replay of the recorded splits                                                   #
# --------------------------------------------------------------------------- #

REPO_ROOT = Path(__file__).resolve().parents[2]
FINDINGS_DIR = REPO_ROOT / "research" / "findings" / "2026"

# Every recorded tie-break. No sidecar on disk still holds these grades (later
# runs replaced them), so the verdicts and confidences are copied here from the
# sidecar each run wrote: 59e2b989 and 9a1063e1 at commit 938ceb4, 49ed4a98 at
# commit 450603e, c38c6528 from the pending draft parked outside research/.
# No record keeps the confidences of 67b7e7a9 or e9c34650 (None here); those
# rows are replayed at every confidence. e9c34650 left no finding file; its
# verdicts are from the run's log line and the split's write-up.
# Columns: finding file, analyst, Evaluator, tie-breaker, the settlement the
# run recorded, the settlement now, whether the tie-breaker is called now.
RECORDED_SPLITS = [
    ("59e2b98965f14c229524687d48276823.yaml",
     ("mixed", "medium"), ("mostly-false", "medium"), ("unverified", "high"),
     ("unverified", "high", "three-way-split-weakest"),
     ("unverified", "medium", "three-way-split-weakest"), True),
    ("67b7e7a9152e48bd9a6bf6a86d63245c.yaml",
     ("mixed", None), ("unverified", None), ("unverified", None),
     ("unverified", None, "tiebreaker-matched-evaluator"),
     ("unverified", None, "tiebreaker-matched-evaluator"), True),
    ("49ed4a98155a4e56a767a952e209be47.yaml",
     ("mostly-true", "medium"), ("true", "medium"), ("mostly-true", "low"),
     ("mostly-true", "medium", "tiebreaker-matched-analyst"),
     ("mostly-true", "medium", "same-side-weaker"), False),
    ("9a1063e1ce8142648cfb83a96173951b.yaml",
     ("mixed", "medium"), ("mostly-true", "low"), ("mostly-true", "medium"),
     ("mostly-true", "low", "tiebreaker-matched-evaluator"),
     ("mostly-true", "low", "tiebreaker-matched-evaluator"), True),
    ("c38c6528d17a40abae560b0d3bdda737.yaml",
     ("true", "medium"), ("unverified", "high"), ("true", "medium"),
     ("true", "medium", "tiebreaker-matched-analyst"),
     ("true", "medium", "tiebreaker-matched-analyst"), True),
    (None,  # run e9c34650
     ("mostly-true", None), ("true", None), ("unverified", None),
     ("unverified", None, "three-way-split-weakest"),
     ("mostly-true", None, "same-side-weaker"), False),
]

_LOWER = {"high": 0, "medium": 1, "low": 2}


def _replay(analyst, evaluator, tiebreak):
    """Settle one split through ``compare``, ``needs_tiebreak`` and ``settle_verdict``; (result, called)."""
    from auditor.compare import needs_tiebreak, settle_verdict

    result = compare(
        Verdict(analyst[0]), Confidence(analyst[1]),
        _make_assessment(Verdict(evaluator[0]), Confidence(evaluator[1])),
        "replay", "replay.md",
    )
    called = needs_tiebreak(result)
    if called:
        result = settle_verdict(result, _make_assessment(Verdict(tiebreak[0]), Confidence(tiebreak[1])))
    return result, called


def _with_confidences(analyst, evaluator, tiebreak):
    """The row as recorded, or every confidence the row does not record."""
    import itertools

    levels = ["high", "medium", "low"]
    options = [[side[1]] if side[1] else levels for side in (analyst, evaluator, tiebreak)]
    for a, e, t in itertools.product(*options):
        yield (analyst[0], a), (evaluator[0], e), (tiebreak[0], t)


@pytest.mark.parametrize(
    ("finding", "analyst", "evaluator", "tiebreak", "recorded", "now", "called"),
    RECORDED_SPLITS,
    ids=[row[0][:8] if row[0] else "e9c34650" for row in RECORDED_SPLITS],
)
def test_replay_of_the_recorded_splits(finding, analyst, evaluator, tiebreak, recorded, now, called) -> None:
    if finding is not None:
        import yaml

        # The table above is the record; the finding file confirms it while
        # research content lives in this repo.
        path = FINDINGS_DIR / finding
        if path.exists():
            message = yaml.safe_load(path.read_text(encoding="utf-8"))["error"]["message"]
            assert message == f"analyst {analyst[0]}, evaluator {evaluator[0]}, tie-breaker {tiebreak[0]}"
    for a, e, t in _with_confidences(analyst, evaluator, tiebreak):
        result, tiebreaker_called = _replay(a, e, t)
        assert tiebreaker_called is called
        assert result.pipeline_verdict == Verdict(now[0])
        assert result.rule_applied == now[2]
        if now[1] is not None:
            assert result.pipeline_confidence == Confidence(now[1])
        elif now[2] == "same-side-weaker":
            assert result.pipeline_confidence == Confidence(max(a[1], e[1], key=_LOWER.__getitem__))


def test_replay_counts() -> None:
    """One recorded split changes verdict, one changes confidence, two skip the tie-breaker."""
    verdict_changes = [r for r in RECORDED_SPLITS if r[4][0] != r[5][0]]
    confidence_changes = [r for r in RECORDED_SPLITS if r[4][0] == r[5][0] and r[4][1] != r[5][1]]
    skipped = [r for r in RECORDED_SPLITS if not r[6]]
    assert len(RECORDED_SPLITS) == 6
    assert [r[1:4] for r in verdict_changes] == [(("mostly-true", None), ("true", None), ("unverified", None))]
    assert [r[0] for r in confidence_changes] == ["59e2b98965f14c229524687d48276823.yaml"]
    assert len(skipped) == 2
