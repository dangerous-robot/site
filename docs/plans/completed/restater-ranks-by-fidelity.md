# Restater ranks by fidelity

**Status**: Done; code, tests and docs (2026-11-24, commit da398f7). No paid run has used the fidelity fields yet
**Last updated**: 2026-11-23
**Roadmap**: `docs/v1.0.0-roadmap.md` RE-CA (Restater ranks by fidelity), beta.12, patch
**Decision**: Brandon, 2026-11-23: the restater model scores each candidate's fidelity 1 to 5 and says whether it keeps the original's scope, in the same call. Code ranks by fidelity, then decisiveness, then the count of verified supporting quotes, never by text. The named-organization question is out of scope.

## Problem

Read at commit `9773452`. `evaluate_proposal` (`pipeline/loop/restate.py:229-278`) caps decisiveness (`:254-257`) and sorts with `(-decisiveness, needs_new_research, text)` (`:274`), so ties fall to spelling. Nothing compares a candidate with the original statement. `RestatementCandidate` (`pipeline/loop/restater/models.py:53-77`) has no field for it, and `instructions.md:48` tells the model to rank "only by how decisively these sources settle them". In run `e9c34650`, rank 1 read as all US data centers and dropped the annual-against-hourly point; the "often rely on" candidate (expected `mostly-true`) ranked 4 of 4 among three ties by spelling.

## Model output

Two fields on `RestatementCandidate`, after `decisiveness`:

| Field | Type | Description the model sees | Missing or unreadable |
|---|---|---|---|
| `fidelity` | `int \| None`, default `None` | "How well the candidate keeps the original statement's point: 1 (a different claim) to 5 (the same point and scope)." | `None` |
| `keeps_scope` | `bool \| None`, default `None` | "True when the candidate's scope (a scope word such as some, most or all, or a named operator) is the original's or narrower; false when broader or gone." | `None` |

- `_coerce_fidelity` (`mode="before"`, as `ScoredCandidate._coerce_score`, `pipeline/researcher/scorer.py:78-90`): a bool, a non-number or a non-finite value gives `None`; a number or numeric string is rounded and clamped to 1..5. No `ge`/`le` on the field: an out-of-range value must never fail validation and spend the restater's retries.
- `_coerce_keeps_scope`: a bool stays; the strings `true`/`false` (any case) convert; anything else gives `None`.
- The model is still asked for both: `json_schema_extra={"required": [...]}` as in `scorer.py:58`, beside `extra="forbid"`. That key replaces the schema's `required` list, so it names all twelve candidate fields.
- Default `None`, ranked as `FIDELITY_UNSCORED = 0`, below every scored value. A midpoint default (the scorer's 3) would let an unscored candidate outrank a scored 2. When every candidate is unscored, the order falls back to decisiveness and quotes.

## Code-side guards

The model grades its own candidates, so code caps the fidelity it claims, as `:254-257` caps decisiveness. New in `restate.py`, all named:

- `SCOPE_UNIVERSAL = ("all", "every", "any", "always", "never", "none")`
- `SCOPE_PARTIAL = ("some", "many", "most", "mostly", "several", "few", "often", "sometimes", "usually", "typically", "more than", "fewer than", "less than", "at least", "at most", "nearly", "roughly")`
- `scope_check(original, text)` matches whole words with `_words` (`loop/coverage.py:28`), as `names_entity` does. It returns `broadened` when the candidate has a `SCOPE_UNIVERSAL` phrase the original lacks; else `lost` when the original has a listed phrase and the candidate has none; else `kept` when the original has one; else `none`.
- `FIDELITY_CAP_BROADENED = 2` for `broadened`. `FIDELITY_CAP_SCOPE_LOST = 3` for `lost`, and for `keeps_scope: false` from the model. A `None` fidelity stays `None`.
- `evaluate_proposal` gains a keyword `statement` (callers: `restate.py:355`, `pipeline/tests/test_packet_records.py:254`).

It cannot catch: a dropped point with no scope word (the `e9c34650` original has none, so its rank 1 gets `none`; only the model's score moves it), a bare group name that reads as "all", synonyms outside the list, or false hits such as "every year".

## Sort key and the stored block

- Key: `(decisiveness <= 1, -(fidelity or FIDELITY_UNSCORED), -decisiveness, -count of supporting refs with quote_verified)`. The first term is the decisiveness floor (Q1). A stable sort keeps the model's order for full ties; text is never used. `needs_new_research` leaves the key; it is still forced true at decisiveness 1 or below. The sort moves into `rank_candidates(candidates)`, which returns the list renumbered from 1, so tests can re-rank stored blocks. `quote_verified` matches stored text, not the page (`docs/UNSCHEDULED.md:426`); this item uses the field as it is.
- New keys on each stored candidate, after `decisiveness`: `fidelity` (after caps, or null), `fidelity_claimed` (the model's value, or null), `keeps_scope` (bool or null), `scope_check` (`kept`, `lost`, `broadened`, `none`). `SCHEMA_VERSION` becomes 2; nothing reads it today.
- Old blocks still read. `src/content.config.ts:177-185` types only `rank` and `text`, with `.loose()`; `pipeline/common/models.py` does not type the block. No schema change.
- Picks resolve by the stored `rank` key, not list position: `cli.py:1467`, `persistence.py:915-917`, `review_queue.py:482`. Nothing re-ranks a stored block, so `--pick 1` on an old block still runs its old rank 1, and a recorded `picked` keeps its candidate.
- Display: add fidelity (`?` when missing) to `packet.py:119` and `:259`, `cli.py:1482` and `review_queue.py:476`. The pins at `test_review_packet.py:294-295, 605-610` hold.

## Instructions

`pipeline/loop/restater/instructions.md`:

- OUTPUT, after `decisiveness` (pinned by `test_restate.py:381-388`): "`fidelity`: a whole number from 1 to 5" and "`keeps_scope`: `true` or `false`".
- `:48`: "Rank candidates only by how decisively these sources settle them." becomes "Score decisiveness only by how decisively these sources settle a candidate." The next sentence is the pinned guard (`test_restate.py:103`) and stays.
- `:57`: "never their order or their decisiveness scores" becomes "never their decisiveness or fidelity scores".
- `:90-91`: drop "and ranks last" unless Q1 is yes.
- New, after CANDIDATE FORM:

> SCOPE. Keep the original's scope word, or narrow it: "some" stays "some" or becomes a named operator, never "most" or "all". When the original has no scope word and the entity is a group (an industry, or "US Data Centers"), add the scope word the passages support ("some", "many", "most") or name an operator a passage names. Write "all", "every" or "any" only when the original does, or when a quoted passage states the fact for every member.
>
> FIDELITY (1 to 5): how well the candidate keeps the original statement's point. Judge it from the two sentences, apart from the evidence: a candidate the sources refute can score 5.
>
> - 5: the same point at the same scope; only the wording changes
> - 4: the same point, narrowed to one year, one service, one operator or one number
> - 3: the main point, with a secondary part dropped (a contrast, a comparison, a time frame)
> - 2: the same topic, but the point changed or the scope broadened
> - 1: a different claim about the same entity
>
> `keeps_scope` is `true` when the candidate's scope (a scope word such as "some", "most" or "all", or a named operator) is the original's or narrower, and `false` when it is broader or the original's scope word is gone.

Anchor test: `TestRestaterKeepsTheOriginal` in `pipeline/tests/test_instruction_anchors.py` (add the restater to its docstring) reads the file, collapses whitespace and asserts "a candidate the sources refute can score 5" and "Write "all", "every" or "any" only when the original does".

## Tests (no paid call)

Stored restatement blocks found:

| Block | Candidates | Under the new key, no fidelity | `scope_check` hits |
|---|---|---|---|
| `research/claims/gemini/no-training-on-user-data.audit.yaml` | 4 | unchanged | rank 4 `broadened` ("any users worldwide") |
| `research/claims/subjects/generative-ai/a-typical-text-prompt-...-led-bulb.audit.yaml` | 4, `picked: 2` | old rank 2 first (2 verified quotes against 1) | none |
| `research/claims/subjects/generative-ai/answering-...-web-search.audit.yaml` | 2 | unchanged | rank 2 `lost` ("roughly" gone) |
| Run `9a1063e1` block, git `938ceb4` only (claim deleted in `406cc47`) | 4 | unchanged | none |
| `pipeline/tests/fixtures/restate/` | none | n/a | n/a |
| Run `e9c34650` | not on disk | n/a | n/a |

- New `pipeline/tests/test_restate_ranking.py`:
  - A literal table copies each block's ranking fields and expects the orders above. The stored order stands in for the model's order, which stored blocks lost. A second check compares the table with the file and skips when the file or block is absent or its texts differ.
  - The `e9c34650` case is a test-owned table. Rank 1 is verbatim from `logs/info.log:40902` (run `8b4fc922`, `--pick 1`): "US Data Centers’ 100% renewable claims are based on the purchase of renewable energy certificates (RECs)." The other three texts are not on disk; the test writes stand-ins, one containing "often rely on". Ranks 2 to 4 tie on decisiveness and verified count, as the roadmap reports. Fidelity: rank 1 is 2 with `keeps_scope: false`, "often rely on" is 4, the stand-ins are 3. The test asserts "often rely on" ranks 1.
  - Limits: stored blocks carry no fidelity, so they show the new tie order, the scope check and old-block reads. They cannot show the model scoring well. The `e9c34650` values are the roadmap's judgment, not a model's.
- `pipeline/tests/test_restate.py`: coercion (missing, `"4"`, `4.6`, `9`, `0`, `"high"`, `True`); the schema still requires both fields; `scope_check` cases including the "every year" false hit; one `_run` case where fidelity beats decisiveness and full ties keep the model's order with texts in reverse spelling; a `keeps_scope: false` cap; an unscored candidate below a scored 1.

## Docs and pins

| File | Change |
|---|---|
| `docs/architecture/research-flow.md:80` | "candidates are ranked by how decisively the evidence settles them" becomes fidelity, then decisiveness, then verified quotes; name the fidelity cap |
| `docs/architecture/content-model.md:198`; `docs/architecture/glossary.md:113, 138, 174` | The four new keys and `schema_version` 2; the glossary's "ranked by how decisively" (`:113`) and "ranked" (`:138, 174`) name the new order |
| `docs/runbook.md:140` | The packet line shows fidelity |
| `docs/UNSCHEDULED.md:339` | "ranks restatements by how decisively" updated |
| `docs/research-content.md:134`, `AGENTS.md:125` | No change: "take the top restatement once" and "ranked restatements" still read true |
| `restate.py:9, 242-243`; `restater/agent.py:6-7` | Docstrings; the model's order now breaks full ties |

Test pins: `loop_harness.py:312-321` (key with text, `schema_version` 1) and `evaluated_candidate` (exact block); `test_restate.py:27-28, 358` (docstrings), `:534-555`, `:752`; `test_restate_acceptance.py:201` ("ranking is by text"); `test_packet_records.py:254`. `test_restate.py:207` keeps `schema_version: 1` as an old block.

The entity-as-subject rule (`restate.py:72-113`, applied at `:248-250`) stays as it is. `docs/UNSCHEDULED.md` has no row for it; `:345` is a different problem (misattribution). Its row belongs in § "Validate and restate process review (2026-11-21)" (`:419`).

## Open questions for Brandon

Q1. Decisiveness floor. What: should a candidate at decisiveness 1 or below sort after the rest whatever its fidelity? Why: the most faithful candidate is often a near-copy of the unsettled original, and the queue rule spends one paid run on the top candidate. If skipped: a fidelity 5, decisiveness 1 candidate can be rank 1. Recommendation: yes, `decisiveness <= 1` goes first in the key, and `instructions.md:90-91` keeps "ranks last".

Q1 is settled: Brandon confirmed the floor rule on 2026-11-24. Built as yes. To revert it alone: remove `_settles_nothing` and its place in `_rank_key` (`pipeline/loop/restate.py`), the two floor tests in `pipeline/tests/test_restate_ranking.py`, the floor sort in `expected_restatement_block` (`pipeline/tests/loop_harness.py`), "and ranks last" in `instructions.md`, and the floor clause in `research-flow.md`, `content-model.md` and the runbook's rank 1 sentence.

## Outcome

Built on `main` after `b48db38`, commit `da398f7`. No paid run.

- Line numbers moved after `b48db38`; the readers are as listed, at `cli.py:1469` and `:1486`, `persistence.py:963`, `packet.py:124` and `:265`, `review_queue.py:483` and `:488`, `content-model.md:200`, `UNSCHEDULED.md:341` and `:421`. `b48db38` did not change the restater's pool (`result.sources`, every ingested source). It changed `[cited]`: the marker now also covers a source the rewritten narrative names (`listed_ids` in `loop/run.py`). Ranking does not read the marker.
- `RestatementCandidate` has `fidelity` and `keeps_scope`, coerced as specified; 4.5 rounds up to 5. The schema the model sees requires all twelve fields; a test reads it from the agent's output tool.
- `loop/restate.py` has `scope_check`, `capped_fidelity`, `rank_candidates` and the floor in `_settles_nothing`. Key: `(decisiveness <= 1, -(fidelity or 0), -decisiveness, -verified supporting quotes)`. `SCHEMA_VERSION` is 2.
- Each stored candidate gains `fidelity`, `fidelity_claimed`, `keeps_scope` and `scope_check` after `decisiveness`. The packet, the `r` listing and the `dr draft` report show `fidelity N/5`, or `?/5` for an old block.
- Tests: `pipeline/tests/test_restate_ranking.py` (key levels, floor, scope check, caps, the four stored-block tables with a file check that ran on this checkout, the `e9c34650` table, an old block's pick and packet), coercion, schema and a `_run` case in `test_restate.py`, and `TestRestaterKeepsTheOriginal`.
- Docs: `research-flow.md`, `content-model.md`, `glossary.md`, `runbook.md` and `UNSCHEDULED.md` (the ranking sentence, and a row for the named-organization rule). `research-content.md` and `AGENTS.md` are unchanged: "take the top restatement once" still means rank 1.

Review fixes, one line each:

- Named operator: SCOPE in `instructions.md` now keeps the scope word and names an operator as the example ("some US data centers, such as Equinix, ..."), since code reads a dropped scope word as `lost` and the same-entity rule drops a candidate that names only the operator. A test shows that form reads `kept`.
- Widened partial scope: `SCOPE_MAJORITY` (`most`, `mostly`, `usually`, `typically`) gives `broadened` when the original has a partial word and no majority word. "not all" and "not every" count as partial, so dropping the "not" gives `broadened`. A scope word that moves to another noun is still not caught.
- Threshold: when the original's only scope words are in `SCOPE_THRESHOLD` and both sentences have a number (a bare year does not count), the result is `kept`. "roughly ten times" has no number, so it stays `lost`.
- Tokenizing: `scope_check` keeps a hyphenated word as one word and keeps "%". "half", "rarely" and "entirely" are in the lists. "100%" is not: the fixture sources use "100% renewable" for one operator's figure, so it would cap a candidate that quotes that figure. "do not always" still reads as `broadened`.
- Absolute words: the instructions no longer allow "all" when a passage covers every member, since code always caps an added absolute word at 2.
- Out-of-range fidelity: a score that rounds outside 1 to 5 (0, -3, 6, 10) is unscored, not clamped, so a model on a 0 to 10 scale cannot rank first.
- `unverified`: the instructions say an `unverified` candidate's decisiveness is 1 or 0; the decisiveness floor puts it last.
- `docs/UNSCHEDULED.md`: the named-organization row says it was left out of this item's scope and gives the Equinix case.
- Tests: anchors pin the new SCOPE sentences, the fidelity rubric's 4 line and the `unverified` sentence. A draft test checks a hand-written floor order against both the written block and the harness. A block with every candidate unscored logs one warning.
- Plan: the sort key above shows the floor first.

## Review history

| Date | Reviewer | Scope | Changes |
|------|----------|-------|---------|
| 2026-11-23 | agent (claude-opus-5-5, plan writer) | basic | Plan written from Brandon's 2026-11-23 decision; one open question on the decisiveness floor |
| 2026-11-24 | agent (claude-opus-5-5, read-only reviewer) | implementation | Ranking correct over 126 combinations; eight findings on the scope check, the instructions and one backlog row, all applied (see Outcome) |
| 2026-11-24 | human (Brandon) | basic | Confirmed the decisiveness floor rule |
