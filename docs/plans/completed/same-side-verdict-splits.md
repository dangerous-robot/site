# Same-side verdict splits settle in code

**Status**: Done; code, tests and docs (2026-11-23). Brandon confirmed R3's confidence rule, R4 and the loss of restatement candidates on a same-side split (2026-11-23)
**Last updated**: 2026-11-23
**Roadmap**: `docs/v1.0.0-roadmap.md` RE-BZ (Same-side verdict splits settle in code), beta.12, patch
**Decision**: Brandon, 2026-11-23: a same-side pair settles on the weaker verdict with the lower of the two confidences.

## Review history

| Date | Reviewer | What changed |
|---|---|---|
| 2026-11-23 | self-review against 7362e99 | Rules R1 to R4 written from Brandon's answer; R3's confidence rule and R4 were the agent's proposals; Brandon confirmed both on 2026-11-23 |

## Problem

Any verdict difference between the analyst and the Evaluator calls the tie-breaker, `true` against `mostly-true` included (`needs_tiebreak`, `pipeline/auditor/compare.py`). Three different verdicts settle on the weakest by `VERDICT_STRENGTH`, where `unverified` ranks below `mixed`. In run `e9c34650` the analyst gave `mostly-true`, the Evaluator `true` and the tie-breaker `unverified`, and the claim settled `unverified` although two of three graders put it on the true side.

## Terms

- **Side**: `true` and `mostly-true` are the true side; `false` and `mostly-false` are the false side. `mixed`, `unverified` and `not-applicable` have no side (`_polarity` returns 0).
- **Weaker**: lower `VERDICT_STRENGTH`. On one side the weaker verdict is the `mostly-` one.
- **Lower confidence**: `low` is lower than `medium`, which is lower than `high` (`CONFIDENCE_ORDER`).

## Rules

| ID | Case | Settled verdict | Confidence | `rule_applied` | Tie-breaker called |
|---|---|---|---|---|---|
| R1 | The analyst and the Evaluator differ and share a side (`true` with `mostly-true`, or `false` with `mostly-false`) | the weaker of the two | the lower of the two | `same-side-weaker` | no |
| R2 | The tie-breaker ran, its verdict equals neither, and two of the three verdicts share a side | the weaker of those two | the lower of those two | `three-way-split-same-side` | yes |
| R3 | The tie-breaker ran, its verdict equals neither, and no two verdicts share a side | the weakest of the three, as today | the lowest of the three (Brandon, 2026-11-23; before, it was the confidence of the grader whose verdict won) | `three-way-split-weakest` | yes |
| R4 | The settled verdict differs from the analyst's and no tie-breaker ran (R1 with the analyst on the stronger verdict) | n/a | n/a | n/a | The rewriter runs, as it does after a tie-break (Brandon, 2026-11-23) |

Unchanged: an agreement (`agreed`), and a tie-breaker verdict equal to either side's (`tiebreaker-matched-analyst`, `tiebreaker-matched-evaluator`, with that side's confidence).

After R1 the tie-breaker runs only when the analyst and the Evaluator do not share a side, so in R2 the pair that shares a side always includes the tie-breaker.

R3's confidence rule answers the `docs/UNSCHEDULED.md` row "A three-way split settles on `unverified` with `confidence: high`": three graders who gave three verdicts with no shared side do not support a `high`.

R4 keeps the claim's narrative and takeaway in step with its verdict (the rule RE-BM (Tie-broken claims get a matching narrative) set). The rewriter receives the Evaluator's reasoning as the deciding reasoning. It costs one rewriter call on a same-side split where the analyst held the stronger verdict; the tie-breaker call it replaces cost more.

## Where it changes

| File | Change |
|---|---|
| `pipeline/auditor/compare.py` | `compare` settles R1 when it builds the result. `needs_tiebreak` is true only when the result has no `pipeline_verdict`. `settle_verdict` returns a settled result unchanged and applies R2 and R3 |
| `pipeline/loop/rewrite.py` | `needs_rewrite` drops the test for a tie-breaker verdict (R4); `deciding_reasoning` already falls back to the Evaluator's reasoning. Check the prompt line "settled by the tie-breaker" in `pipeline/loop/rewriter/agent.py` reads true for `same-side-weaker` |
| `pipeline/loop/restate.py` | No change expected: `needs_restatement` reads "tie-broken" from `tiebreaker_verdict`, which stays unset under R1 |
| `pipeline/orchestrator/` (`cli.py`, `packet.py`, `persistence.py`) | Check each reader of `rule_applied`, `verdict_agrees` and `pipeline_verdict` prints or stores a same-side settlement correctly (for example a "Settled:" line that names a tie-breaker verdict that does not exist) |
| `docs/architecture/research-flow.md` | States R1 to R4 where it describes the tie-breaker (the bullets near "A disagreement ... goes to the tie-breaker" and the sequence diagram) |
| `docs/architecture/content-model.md` | The new `rule_applied` values, if the file lists them |
| `docs/UNSCHEDULED.md` | Remove the row "A three-way split settles on `unverified` with `confidence: high`" |

## Tests (no paid call)

- Unit tests for R1 to R4 in the existing compare and loop test files, including: `true` with `mostly-true` in both orders, `false` with `mostly-false`, confidence `high` with `low`, and `mostly-true` with `mostly-false` (no shared side, so the tie-breaker still runs).
- A replay test over the tie-breaks recorded in `research/findings/2026/` and the claim sidecars they name. For each recorded split it feeds the stored analyst, Evaluator and tie-breaker verdicts and confidences through the new functions and asserts the outcome. The roadmap's replay of the earlier form of the rule changed 1 of 6 (run `e9c34650`, to `mostly-true`) and skipped 2 of 6 tie-breaker calls; the test records what R1 to R3 give and the plan's Outcome section states any difference from those counts.
- The loop test that scripts a same-side split asserts the tie-breaker agent is never called.

## Outcome

Replay (`test_replay_of_the_recorded_splits` and `test_replay_counts` in `pipeline/tests/test_compare.py`): of six recorded splits, one changes verdict (run `e9c34650`, `unverified` to `mostly-true`), two skip the tie-breaker call (`e9c34650` and `49ed4a98`), and one keeps its verdict with a new confidence (`59e2b989`, `unverified` at `high` becomes `unverified` at `medium`, from R3). The verdict and skip counts match the roadmap's replay; the confidence change is new.

Only five of the six splits have a finding file in `research/findings/2026/`; run `e9c34650` left none. No sidecar on disk still holds a split's grades, so the test carries them as a table with the finding file beside each row, copied from the sidecars in git history and the parked pending draft. No record keeps the confidences of `67b7e7a9` and `e9c34650`; the test replays those two rows at every confidence. Neither verdict depends on them.

R3 needs no rank-tie rule: with no shared side, the third verdict has no side and is weaker than both side verdicts, so the weakest is always one verdict.

Readers changed:

| Reader | Change |
|---|---|
| `pipeline/orchestrator/cli.py` (Draft Report) | The "Settled:" line printed only after a tie-breaker; it now prints for any settled disagreement and names a tie-breaker verdict only when one ran |
| `pipeline/orchestrator/packet.py` (verdict chain) | "Tie-breaker: not run (analyst and Evaluator agreed)" was false for a same-side pair; that pair now reads "not run (verdicts on the same side; the weaker one stands)" |
| `pipeline/loop/rewriter/agent.py` (prompt) | "settled by the tie-breaker" is not said for `same-side-weaker` |
| `pipeline/loop/run.py` (rewrite trigger) | A full run's `rewrite.trigger` is `same-side` when no tie-breaker ran, else `tie-broken` |
| `pipeline/orchestrator/cli.py` (`--rerun evaluator --dry-run`, help) | The tie-breaker runs "when the verdicts differ and share no side"; the rewriter "when the settled verdict moves" |

A same-side settlement writes no finding: a split finding records a third grader's call for a person to triage, and none ran. Unchanged and checked: `restate.py`, `persistence.py`, `review_queue.py`, `recheck.py`, `auditor/report.py`, the linter and `--rerun evaluator`.
