# Graders read every ingested source

**Status**: Done (code, tests and docs 2026-11-24, commit b48db38; paid full run 2026-11-24: draft verdict `mostly-true`, all 10 ingested sources sent to the graders)
**Last updated**: 2026-11-24
**Roadmap**: `docs/v1.0.0-roadmap.md` RE-BY (Graders read every ingested source), beta.12, patch
**Decision**: Brandon, 2026-11-23: the Evaluator, the tie-breaker and the rewriter receive every ingested source; the cited filter decides only the list on the claim. An uncited source gets no file under `research/sources/`, and the sidecar marks each consulted id that has no file. The claim page lists cited sources only, as today.

## Review history

| Date | Reviewer | Scope | Changes |
|------|----------|-------|---------|
| 2026-11-23 | agent (claude-opus-5-5, plan writer) | basic | First draft. Rule F1 below is the agent's reading of the decision, not Brandon's words |
| 2026-11-24 | agent (claude-opus-5-5, read-only reviewer) | implementation | Fixes on the rerun paths: the analyst rerun lists sources by the full run's cited rule, the Evaluator rerun applies the entity match to sources it adds, `unlisted_consulted_sources` checks every entry's URL (see Review fixes in Outcome) |
| 2026-11-24 | human (Brandon) | basic | Yes to the two rules the build added: a source the rewritten narrative names joins the claim's list; a rerun sends the graders every consulted source that has a file |

## Problem

Code read at commit `9773452`. `_apply_cited_filter` (`pipeline/loop/analyse.py:372-414`) returns the sources the analyst named by id, by override or by title, and sets `result.uncited_urls`. `run` (`pipeline/loop/run.py:728-748`) passes that list to `_evaluate_and_settle` (the Evaluator and the tie-breaker) and to `_rewrite`. `persist_sources` (`pipeline/orchestrator/persistence.py:1253-1276`) skips every fresh source in `uncited_urls`, while `_build_sources_consulted` (`persistence.py:739`) still names it. In run `e9c34650` the graders saw 7 of 15 sources and missed a paper whose page-checked quotes say "on an annual basis".

## Data flow

"All" is every ingested source (`result.sources`). "Cited" is the filter's list. "Listed" is the final claim list (rule F1).

| Reader or writer | Today | After |
|---|---|---|
| Analyst | all | all (no change) |
| Evaluator | cited | all |
| Tie-breaker | cited | all |
| Rewriter | cited | all |
| Restater | all, cited ones marked `[cited]`, plus the disk pool | all, listed ones marked `[cited]`, plus the disk pool |
| Writer (`persist_sources`) | writes fresh cited sources | writes fresh listed sources |
| Sidecar `sources_consulted` | every ingested source | every ingested source, each with `written` |
| Claim `sources:` | cited | listed |
| Review packet (`packet.py:76-80`) | consulted plus cited, file read from disk | same, file read only when `written` is not false |

## Rule F1: the claim lists what its text names

My reading of the decision; Brandon to confirm. When the rewriter ran, the listed set is the cited set plus every source whose title the rewritten narrative names (`cited_source_ids` over a copy of the verdict with the rewritten narrative, no `cited_sources` and no overrides). When the rewriter did not run, the listed set is the cited set. A new helper in `loop/analyse.py`, called in `run.py` right after `_rewrite`, applies it:

1. Remove each added source's URL from `result.uncited_urls`, so `persist_sources` writes its file and lists it.
2. Restore the added source's `source_overrides` entries (entity-match relabels included) from a copy taken before the level fit. `fit_verdict_to_written_pool` drops overrides for unlisted ids (`pipeline/loop/fit.py:61-65`). Without this, an added source would count with its file label on the site.
3. Pass the listed ids to `_restate` in place of `cited_ids`.

The level fit does not run again: the filter keeps the cited list only when it fits the same level as the full list (`analyse.py:401`), so any list between the two fits that level too. The rewriter's `Source N` references resolve against the full list (`clean_citations` in `loop/rewrite.py:108`), so the title match sees them.

Scope: F1 covers the claim narrative. The Evaluator's `reasoning` and `evidence_gaps` may name an uncited source; the claim page prints them in the audit trail (`[...slug].astro:237-248`), where "Sources consulted" links the source's URL. When no rewriter runs, a source the graders relied on but the analyst did not cite still gets no file. That is the `e9c34650` case after RE-BZ (Same-side verdict splits settle in code): the settled verdict is the analyst's, so no rewrite.

Rejected:

- Write every ingested source: Brandon's decision says no.
- Give the rewriter the cited sources only: it would rewrite toward reasoning built on sources it cannot see.
- Prompt-only rule ("cite only `[cited]` sources"): nothing in code checks it.
- Strip unlisted titles from the rewritten narrative: it changes what the sentence says.
- List sources named in grader reasoning: the graders return no source ids (`IndependentAssessment`), and the reasoning is audit text, not the claim.

## Readers checked

| Reader | Effect | Action |
|---|---|---|
| Level fit (`fit_verdict_to_written_pool`, `_CAPPED_LEVELS` at `persistence.py:433`) | Runs once on the cited ids before the Evaluator, as today | F1 step 2; no re-fit |
| Sub-question coverage (`confirm_coverage`, `build_sub_questions_block`) | Computed over all sources before the analyst; `citations` already names ids with no file | None |
| Entity-match relabels (`apply_entity_match`) | Already applied in place to all sources | F1 step 2 |
| `uncited_urls` | Set by the filter, read by `persist_sources` and `_source_ids_in_research_order` | Shrunk by F1 step 1 |
| Evaluator prompt size | No body cap: `build_auditor_prompt` prints each `SourceContext.body` in full. How the ingestor builds the body: not checked | See Cost |
| Linter `unreferenced-source` (`linter/checks.py:655`) | Counts claim `sources:` only; no lint check requires a file per sidecar id (only the URL shape, `checks.py:939-944`) | None |
| Site schema (`src/content.config.ts:67-107`) | The `sources_consulted` object is not `.loose()` | Declare `written: z.boolean().optional()` |
| Claim page "Sources consulted" (`[...slug].astro:180-186`) | Links `/research/sources/<id>/` when a file with that id exists, else the URL. Ingest resolves slugs against disk at ingest time (`loop/ingest.py:491`), so a later claim can write a different page under an unwritten id | Link the URL when `written` is false |
| Review packet (`packet.py:80`, `_quotes_of`, `_independence_of`) | Reads `written` from the disk, with the same id risk | Skip the disk read when `written` is false |
| Review queue (`review_queue.py:140-151`) | Counts entries with `ingested` | None |
| `--rerun analyst`, `--rerun evaluator` (`cli.py:1758-1764`, `run.py:777-830`) | Load the claim's `sources:` only. `_carried_sources_consulted` (`persistence.py:1924-1937`) rebuilds the entries from the rerun's sources, so a rerun drops every uncited entry today | See Reruns |
| Recheck (`write_pending_recheck`) | Runs the full loop and `write_claim_run`, so it takes the change; `recheck_counts` reads listed entries only | None |
| Restater | Already reads all consulted sources | F1 step 3 |

## Reruns

A rerun ingests nothing. As built (Q1 below, settled by the lead), `--rerun analyst` and `--rerun evaluator` send the claim's listed sources plus every other consulted source that has a file (`unlisted_consulted_sources` in `orchestrator/persistence.py`). An entry marked `written: false` is never read; any other entry is read only when the file still holds the consulted page (the same URL, or the source index keys the entry's URL to the id), since a later claim can write another page under the id. `_carried_sources_consulted` keeps every existing entry unchanged and in order (its `written` value included) and adds a minimal entry with `written: true` for a loaded source the sidecar lacked. `--dry-run` and the run's output print the listed count, the count of other consulted sources sent, and the ids not sent. The sidecar records the ids not sent in `pipeline_run.sources_not_sent` (an empty list when all were sent); a full run rebuilds `pipeline_run` and leaves it out. The level fit on an analyst rerun counts the claim's listed sources only.

## Sidecar change

Today each `sources_consulted` entry holds `id`, `url`, `title`, `ingested` (always true), `quotes`, and optional `acquisition`, `archive`, `shared_with`, `recheck` (`persistence.py:776-808`). New: `written` (boolean) on every entry a new sidecar writes. It is false for a fresh source whose URL is in the final `uncited_urls`, else true; a cached source already has a file. It records the write-time fact. `_build_sources_consulted` sets it (it gains the final `uncited_urls`); `_write_audit_sidecar` copies entries with `dict(entry)` (`persistence.py:1138-1156`), so the key survives. Ingested ids with no file are fewer than consulted minus cited, because uncited cached sources keep their files. `pipeline/common/models.py` has no sidecar model, so the schema change is `content.config.ts` only. An old sidecar has no `written`; readers then fall back to the disk check, as today.

## Cost

Measured on the sidecar of `subjects/us-data-centers/us-data-centers-can-claim-100-renewable-...` (run `1a04767b`, not `e9c34650`): 19 consulted, 6 cited, 6 with no file. The 6 cited files total about 10.7 KB; the 13 files on disk total 25.5 KB (mean 2.0 KB, largest 4.4 KB). An Evaluator bundle of 19 sources is about 37 KB, near 9,000 tokens at 4 characters a token, against about 2,700 today. The tie-breaker reads the same bundle. The analyst already reads every source with bodies (`analyst/agent.py:338-349`) under the same 120 s limit as the Evaluator (`loop/spec.py:112-113`), and the restater reads up to `restate_pool_size = 24`. No cap is proposed. RE-BW (Ingestor reads PDF text) may make bodies longer: not checked.

## Tests (no paid call)

- Flips: `test_rewrite.py:262-265` (the rewriter prompt holds all ingested sources, not two). `test_draft_rerun.py` (325, 524) and `test_source_pool_rules.py:511` do not flip: their sidecars list only the claim's sources.
- `test_beta7_pins.py`, with `loop_harness.capturing_model`: the Evaluator and tie-breaker prompts hold every ingested title; the claim lists cited only; an uncited fresh source has no file and `written: false`; a cited one and an uncited cached one have `written: true`.
- `test_rewrite.py`, rule F1: a rewrite that names an uncited source's title lists it, writes its file, restores its entity-match override and marks it `[cited]` for the restater; a rewrite that names none changes nothing; no rewrite, no change.
- `test_draft_rerun.py`: an Evaluator rerun and an analyst rerun keep every unloaded sidecar entry and print the unseen count.
- `test_review_packet.py`: an id with `written: false` is never read from disk, even when a file with that id exists. The claim page link: no test mechanism found for `.astro` pages (not checked further); check by hand on the dev server.
- `test_review_packet.py:987`: require `written:` in the `sources_consulted` block; `test_linter.py`: `dr lint` passes on a sidecar with `written: false`.

## Docs to update

| File | Section | Change |
|---|---|---|
| `docs/architecture/research-flow.md` | Lines 73-76 and the sequence diagram line 113 | The graders and the rewriter read all ingested sources; the claim lists the cited sources plus those the rewritten narrative names (F1); `written` |
| `docs/architecture/content-model.md` | Line 135 table | Add `sources_consulted[].written` |
| `docs/architecture/glossary.md` | Line 112 ("the sources the Evaluator graded"); line 179 (review packet) | All ingested sources; packet reads `written` |
| `docs/architecture/pipeline-commands.md` | Lines 29-30 (`--rerun` rows) | Reruns send every consulted source that has a file, keep every sidecar entry and record `sources_not_sent` |
| `docs/runbook.md` | Lines 76 and 240 | Same rerun note |
| `AGENTS.md` | Checked by grep: no line states the graders' source list | None |

Pins from `grep -rn` in `pipeline/tests`: `test_restate.py:1233` ("two or more sub-questions" in research-flow and content-model), `test_review_packet.py:956` (research-flow "## 5. Sign-off without a PR"), `test_review_packet.py:987` (the schema block), `test_recheck.py` `test_the_archive_capture_paragraph_lists_only_commands_that_look_up_a_snapshot` (the "Save Page Now" paragraph of `pipeline-commands.md`, not the rerun rows). The grep found no pin on the lines above. Code read at `9773452`; `pipeline/ingestor/` and `test_recheck.py` have a peer's uncommitted edits, so their line numbers may move.

## Open questions

Brandon confirmed both answers below on 2026-11-24.

- Q1 (rerun input). Answer: yes. `--rerun evaluator` and `--rerun analyst` give the agents every consulted source that has a file, not only the claim's listed sources, and the sidecar records what they did not receive (`pipeline_run.sources_not_sent`). A consulted source with no file cannot be sent: the rerun prints its id and records it. Code: `unlisted_consulted_sources` and its call in `_rerun_claim` (`orchestrator/cli.py`); reverting that call alone returns the reruns to the listed sources.
- Q2 (rule F1). Answer: build F1 as stated above. A source the rewritten narrative names joins the claim's list and gets a file. Code: `list_named_sources` (`loop/analyse.py`), called in three places in `loop/run.py`: after `_rewrite` in `run`, after `_rewrite` in the evaluator branch of `rerun`, and before the level fit in the analyst branch of `rerun`. The two rerun writers (`write_evaluator_rerun`, `write_analyst_rerun`) read the result as `result.listed_ids`. The analyst-branch call goes past both answers; deleting that one call (keep `fit_ids` as the listed ids that loaded) reverts it alone.

Brandon's step, not part of the build: one paid rerun of the year-matching claim to see the effect, after his yes.

## Outcome

Built 2026-11-24, code read at `dd1511b`. No paid call.

- The Evaluator, the tie-breaker and the rewriter receive `result.sources` (every ingested source) in `loop/run.py`. The cited filter sets only the claim's list and `uncited_urls`.
- Rule F1: `list_named_sources` in `loop/analyse.py`, called after a successful rewrite, with a copy of `source_overrides` taken before the level fit. The restater marks the listed set `[cited]`.
- `sources_consulted[].written` on every entry a new sidecar writes (`_build_sources_consulted`), for example `{id: 2026/third-report, ..., ingested: true, written: false}`. Declared optional in `src/content.config.ts`.
- Readers changed: the claim page links an entry with `written: false` to its URL; the review packet reads no file for it (`packet.py`); `_carried_sources_consulted` keeps every entry.
- Reruns (Q1): see Reruns. Two readers the plan did not name changed: `write_analyst_rerun` and `write_evaluator_rerun` now take the claim's list from `result.listed_ids`, because F1 applies on a rerun too. The evaluator rerun applies F1 to the rewritten narrative, as Q1's recommendation said. The analyst rerun applies the full run's cited rule to the new analysis, before the level fit: the analyst now reads unlisted sources, so it can rely on one. This second use goes past the letter of F1 and needs Brandon's confirmation.
- New sidecar field for reruns: `pipeline_run.sources_not_sent` (string list), declared optional in `src/content.config.ts`.
- Readers the plan named that needed no change: the linter (a new test runs `dr lint`'s checks on a sidecar with `written: false`), the review queue, the recheck counts, the sub-question coverage.
- A scan of every stored sidecar (no write) found 21 unlisted consulted entries a rerun can send, 68 with no file, and none whose file holds another URL, so the URL check drops nothing today. A listed source whose file is gone is also recorded in `sources_not_sent`.
- Run `e9c34650`'s sidecar is not on disk. Its 2016 paper has no file, so a rerun cannot send it: Brandon's paid check needs a full `dr draft --claim <ref> --force` run, not `--rerun evaluator`.
- Prompt growth, measured without a model call on the sidecar of `subjects/us-data-centers/us-data-centers-can-claim-100-renewable-...`: 19 consulted, 6 listed, 7 more with a file, 6 with no file. The Evaluator prompt built from disk grows from 10,888 to 23,933 characters (about 2,700 to 6,000 tokens at 4 characters a token). This is a lower bound for a full run, which also sends the 6 bodies that have no file. No cap was built; the plan sets none. Body length after the PDF ingest change was not checked.
- Tests: `test_beta7_pins.py`, `test_rewrite.py`, `test_draft_rerun.py`, `test_review_packet.py`, `test_audit_trail.py`, `test_linter.py`; `test_sp1_parity.py` adds `written: true` to its golden. The claim page link is checked by a text pin, not on the dev server.

Review fixes, 2026-11-24:

- Analyst rerun: a source joins the claim's list by the full run's rule (title, `cited_sources`, or an analyst override), through `list_named_sources(..., by_id=True)`. The rewriter path keeps the title rule.
- Evaluator rerun: a source the rewrite adds gets its entity-match relabel (`result.added_overrides`), and `write_evaluator_rerun` adds it to `source_overrides`. The labels of sources the claim already lists stay as they are.
- `unlisted_consulted_sources` checks every entry the same way: the file's URL must be the same resource as the entry's, or the source index must key the entry's URL to that id. A `written: true` id that now holds another page is not sent. A redirect target is not recorded on disk, so an entry whose file holds one stays in not-sent.
- `sources_not_sent` also holds listed ids whose file is gone; `content-model.md` and the field comment in `loop/spec.py` say so.
- Backlog row in `docs/UNSCHEDULED.md` (Pipeline performance & hardening): no code bounds a source body's length in the grading prompts, and `SourceContext.id` is the bare slug.
