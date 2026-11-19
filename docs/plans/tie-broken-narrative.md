# Tie-broken claims get a matching narrative

**Status**: Reviewed; code and docs done, Brandon's paid live check left
**Last updated**: 2026-11-18
**Roadmap**: `docs/v1.0.0-roadmap.md` RE-BM (Tie-broken claims get a matching narrative), beta.11, minor
**Decision**: D2 (rewrite the summary for the settled verdict), 2026-10-15, as cited in the roadmap's RE-BM section. `docs/decisions.md` has no 2026-10-15 entry, so the roadmap text is the only written source.

Line numbers below are as of commit 5900986. The cited files under `pipeline/` did not change between 5900986 and b4b90e7, so the numbers still hold there.

## Review history

| Date | Reviewer | What changed |
|---|---|---|
| 2026-11-18 | agent review against b4b90e7 | C1 to C5 stand. Beta.10 became beta.11. Added the review findings R1 to R6 below (grade-limit anchor test, the rerun's key check, the half-claim agent list, the rerun's confidence cap, the harness default rewriter, the paid-dry-run report). Promoted from `docs/plans/drafts/` |
| 2026-11-18 | implementation | The Evaluator-rerun record keeps `takeaway_verdict` as null, not removed, as the rerun already writes it when no takeaway is on disk; the keep rule reads both the same. The verdict-only takeaway tests in `test_draft_rerun.py` now script a failing rewriter, since that write is the path a failed rewrite keeps |

## Review findings (2026-11-18)

| ID | Finding | Change |
|---|---|---|
| R1 | RE-BS (FLI claim sources move to the Summer 2026 index) put the grade-limit rule in `pipeline/common/verdict-scale.md`, and `test_grade_limit_is_read_as_a_limit_not_a_grade` lists every agent that loads it | The rewriter loads the verdict scale, so it joins that test's module list |
| R2 | `_rerun_claim` checks provider keys for the Evaluator and the tie-breaker only | The rewriter's model joins the `--rerun evaluator` key check |
| R3 | `_record_half_claim` builds the full run's agent list itself | It adds `rewriter` when `result.rewrite` is set or the earlier finding's step is `rewrite`, on the full-run and the rerun paths |
| R4 | `rerun` has no `level_clamp` (the writer reads it from the sidecar), so the loop cannot cap the confidence it sends on the rerun path | The rewriter gets the pipeline confidence uncapped on the rerun path; the writer records the confidence as written in the `rewrite` block |
| R5 | The rewriter falls back to the analyst's model, so deleting `DR_REWRITER_MODEL` in `conftest.py` does not keep a developer's analyst model out of the unit tests | `scripted_agents` always scripts the rewriter (a default that returns a narrative, and a takeaway only when one was sent), as it does the restater |
| R6 | `_print_verify_result` (`dr draft --paid-dry-run`) prints the analyst's narrative | It also prints the rewritten narrative when the rewriter ran |

## Problem

When the tie-breaker moves the verdict, `write_claim_run` takes `verdict` and `confidence` from the settled side (`pipeline/orchestrator/persistence.py:1355-1358`, `settled.pipeline_verdict`) but the body from `ao.verdict.narrative` (`:1372`) and the takeaway from `ao.verdict.takeaway` (`:1380`). A claim can read `verdict: false` above a narrative arguing it is true.

The fix is one new agent, the **rewriter**, that runs only when the tie-breaker settled on a verdict other than the analyst's. It rewrites the narrative and the takeaway for the settled verdict. It does not grade: verdict, confidence and `verification_level` stay as the pipeline set them.

## Decisions settled

| Q | Answer | Source |
|---|---|---|
| `seo_title` on a rewrite | Unchanged. The rewriter never returns one; `seo_title` shortens the statement, not the verdict | Brandon, 2026-11-03 |
| Verdict-changing `dr draft --claim <ref> --rerun evaluator` (`write_evaluator_rerun`) | In scope; it rewrites too | Brandon, 2026-11-03 |

## Calls made in this plan (reviewer may overturn)

| ID | Call | Why |
|---|---|---|
| C1 | Model slot `rewriter` falls back to `analyst_model`, then `model` | Writing the claim's narrative is the analyst's kind of work (the restater falls back to the Evaluator for the opposite reason, `pipeline/loop/spec.py:146-151`) |
| C2 | The restater, when it runs after a rewrite, gets the rewritten narrative | Its narrative is context for the verdict it is given; the analyst's argues for another verdict |
| C3 | On an Evaluator rerun the rewrite replaces the claim body and takeaway on disk even when an operator wrote them; the replaced text is kept in the sidecar `rewrite.replaced` block | The text was written for the old verdict, which is the bug; the claim is a draft or pending draft, so a person reviews it before it is live |
| C4 | The deciding reasoning sent is the tie-breaker's when `pipeline_verdict == tiebreaker_verdict`, else the Evaluator's (`comparison.reasoning`) | A three-way split can settle on the Evaluator's verdict (`pipeline/auditor/compare.py:169-184`); the tie-breaker's reasoning then argues for a third verdict |
| C5 | A takeaway is rewritten only when one was sent; when one was sent, the rewriter must return one | Adding a takeaway the analyst chose to omit is new content; returning none for a sent one would leave the old-verdict takeaway on disk under the keep rule (`persistence.py:559-568`, `takeaway is None` keeps the existing one) |

## Trigger rule

| Path | Rewrite runs when | Code |
|---|---|---|
| `run` (`dr draft`, `dr recheck`, `dr findings --replay`) | `comparison.tiebreaker_verdict is not None` and `comparison.pipeline_verdict != comparison.primary_verdict` | new `needs_rewrite(comparison) -> bool` in `pipeline/loop/rewrite.py` |
| `rerun(agent="evaluator")` | The same test. `primary_verdict` there is the claim file's verdict (`_stored_analysis`, `pipeline/orchestrator/cli.py:1621-1651`), so it matches `write_evaluator_rerun`'s "verdict changed" test (`persistence.py`, `str(old_verdict) != verdict`) | same function |

The test is on the verdicts, not `rule_applied`: `three-way-split-weakest` can settle on the analyst's verdict. It is narrower than the restater's trigger (`needs_restatement`, `pipeline/loop/restate.py:45-58`, fires on any `tiebreaker_verdict`), so a `tiebreaker-matched-analyst` run restates but does not rewrite. An agreed run never calls the rewriter.

## Inputs (`RewriteBundle`)

| Field | Run path | Evaluator-rerun path |
|---|---|---|
| `statement` | `spec.statement` | same |
| `grading_rule` | `spec.grading_rule` (the criterion's verdict mapping) | same |
| `verdict`, `confidence` | `pipeline_verdict`, `pipeline_confidence`, after the capped-level confidence cap `write_claim_run` applies (low on a capped level the fit set) | same cap as `write_evaluator_rerun` |
| `rule_applied` | `comparison.rule_applied` | same |
| `deciding_reasoning` | per C4 | per C4 |
| `replaced_verdict` | `primary_verdict` (the analyst's) | the claim file's verdict |
| `narrative`, `takeaway` | `result.analyst_output.verdict.narrative`, `.takeaway` | the claim body and `takeaway` on disk |
| `entity_name`, `entity_type` | `spec.entity` | same |
| `sources` | the cited sources the Evaluator saw (`cited_sources`, `pipeline/loop/run.py:684`) | every stored source the rerun graded (`rerun` passes the claim's listed sources, `run.py:745-765`) |

Each source is sent as title, publisher, kind, independence, summary, key quotes and body, the shape `RestateSource` uses (`pipeline/loop/restater/models.py`). No disk pool: the rewriter writes from what the verdict was graded on.

## Output model (`RewriteOutput`, `pipeline/loop/rewriter/models.py`)

| Field | Rule |
|---|---|
| `narrative: str` | 2-5 sentences for the given verdict, sources cited by title; same validators as `VerdictAssessment.narrative` (`pipeline/analyst/agent.py:215-218`) |
| `takeaway: str \| None` | max 200 chars, complete sentence (`_reject_if_truncated`, `agent.py:70`), no citation tokens (`NO_CITATION_FIELDS`, `pipeline/analyst/citations.py:57`); per C5 |

`model_config = ConfigDict(extra="forbid")`, so an extra key (a `verdict`, a `seo_title`) is re-asked. Only `narrative` and `takeaway` on the claim may change.

Code-side checks after the call, in `rewrite_step`:

- `clean_citations(narrative, sources)` (`citations.py:92`), as the analyst step does (`pipeline/loop/analyse.py:265-271`).
- A takeaway returned when none was sent is dropped; none returned when one was sent is a `ModelRetry` in an output validator (C5).
- Run path: recompute `result.uncited_by_title` with `uncited_by_title(ao.verdict.model_copy(update={"narrative": new}), result.sources)` (`citations.py:178`). Rerun path: the stored analysis has no `cited_sources` (`cli.py:1648`), so the recorded `uncited_by_title` is left as it is.

## Instructions (`pipeline/loop/rewriter/instructions.md`)

Loaded like the restater's: `load_instructions(<dir>, common("verdict-scale.md"))` (`pipeline/loop/restater/agent.py:20`). Content points:

- The verdict and confidence are settled; do not argue for another one or hedge toward the replaced verdict.
- State only what the sources say; cite each by title; keep any analyst sentence that is still true under the settled verdict.
- The grading rule decides how the evidence maps to the verdict.
- Rewrite the takeaway only when one is given; one sentence a reader would repeat; no source citations.

## Failure policy

Mirror the restater (`_restate`, `run.py:456-493`):

| Event | Result |
|---|---|
| Rewrite succeeds | `result.rewrite` set; on a split run, `rewriter` added to the split finding's `models_used`, and its retry appended when it needed one |
| Rewrite fails after its retries | `STEP_ON_EXHAUSTION["rewrite"] = "partial"` (`pipeline/loop/policy.py:77-84`). The run keeps the settled verdict; the writer writes the analyst's narrative and takeaway (today's output); `result.errors` gets "Rewriter failed; the claim keeps the analyst's narrative"; the finding becomes `step: rewrite, outcome: partial` with the split carried as the first `retries` entry (same shape as `run.py:489-493`). Never abandoned |
| Rewrite and restater both fail | One finding, `step: restate, outcome: partial`; its `retries` carry the split and the failed rewrite. `_restate`'s carry rule generalizes from "the split finding" to "the previous finding, split or partial". `dr review`'s "restatement unavailable" lookup (`pipeline/orchestrator/review_queue.py:79-86`, `step == "restate"`) is unchanged |
| Exit code | 0 when the claim is written, as for a restater `partial` |

## Sidecar record

New top-level key `rewrite`, written by `_write_audit_sidecar` beside `restatement`:

```yaml
rewrite:
  schema_version: 1
  model: <rewriter model spec>
  trigger: tie-broken          # or evaluator-rerun
  verdict: false               # the verdict the text was written for
  confidence: medium
  replaced_verdict: true
  replaced:
    narrative: <the analyst's narrative, or the claim body an Evaluator rerun replaced>
    takeaway: <the replaced takeaway, or null>
```

| Writer | `rewrite` block | `models_used.rewriter`, `pipeline_run.agents` |
|---|---|---|
| `write_claim_run` (and `write_pending_recheck`, which calls it) | the run's block; a run that did not rewrite drops an old one | listed only when the block is written, after `tiebreaker`, before `restater` (`persistence.py:1385-1389`) |
| `write_evaluator_rerun` | replaced when this rerun rewrote; carried unchanged otherwise | follows the block |
| `write_analyst_rerun` | dropped (the narrative is the analyst's again) | dropped (`drop_models`) |

Also: add `"rewrite"` to `_SIDECAR_KEYS` (`persistence.py:981`); add `rewrite: z.object({ schema_version: z.number().optional(), trigger: z.string().optional(), verdict: z.string().optional() }).loose().optional()` to the sidecar schema in `src/content.config.ts` beside `restatement` (`:166-177`). The site reads none of it.

## `analyst_record` takeaway rule

The keep rule treats a takeaway on disk as the pipeline's when it equals `analyst_record.takeaway` (`persistence.py:556-568`). So the rewritten takeaway must be recorded there:

- Run path: pass the rewritten takeaway as the `takeaway=` argument to `_write_claim_file` (`:1380`); `updated_analyst_record` then records it (`:623-626`). In the record `write_claim_run` passes to `_write_audit_sidecar` (`:1407-1411`), override `"takeaway"` with the rewritten one too.
- Rerun path: with a rewrite, the record is `{**prior, "verdict": new, "takeaway": <takeaway as written>, "rewritten_from": old}` with `takeaway_verdict` null; written in the same pre-claim sidecar edit as today (`drop_audit_and_record`). Without a rewrite (failed), today's `takeaway_verdict` logic stands.

Result: the next forced run with the same verdict may replace the rewritten takeaway; an operator edit made after the rewrite is kept while the verdict holds.

## Evaluator-rerun path

| Piece | Change |
|---|---|
| `rerun(agent="evaluator")` (`run.py:716-766`) | after `_evaluate_and_settle`, run `_rewrite` when `needs_rewrite`; sources are `result.sources` |
| `write_evaluator_rerun` (`persistence.py:1928`) | when the verdict changed and `result.rewrite` is set: write `rewrite.narrative` as the body and `rewrite.takeaway` as `takeaway` (when one was on disk) in the same claim write that sets verdict and confidence; record per the rule above; write the `rewrite` block with `trigger: evaluator-rerun` |
| `_rerun_claim` (`cli.py:1676`) | the `--dry-run` Models and Writes lines (`:1759-1767`) name the rewriter "when the tie-breaker moves the verdict"; the half-claim agent list (`:1829-1833`) adds `rewriter` when `result.rewrite` is set |
| `write_pending_rerun` | no change; it calls `write_evaluator_rerun` on the staged copy |

## Wiring checklist (every place an agent is named)

| File | Change |
|---|---|
| `pipeline/common/models.py:72`, `:79` | `"rewriter"` in `AgentName` and `AGENT_NAMES` |
| `pipeline/common/models.py:210` | `"rewriter"` in `FailureStep` |
| `pipeline/loop/spec.py` | `rewriter_model: str \| None = None`; `rewriter_timeout_s: float = 120.0` (the analyst's); `model_for` branch per C1 |
| `pipeline/loop/spec.py` `VerificationResult` | `rewrite: RewriteResult \| None` (narrative, takeaway, block), excluded from serialization |
| `pipeline/loop/run.py:213-220` | `"rewrite": "rewriter"` in `_STEP_AGENTS`; `_rewrite` helper; call between `_evaluate_and_settle` and step 5 (`:696`), with `say("  › Rewriting the summary")` |
| `pipeline/loop/policy.py:77` | `"rewrite": "partial"` |
| `pipeline/common/findings.py:18` | `"rewrite"` in `STEPS`, between `tiebreak` and `restate` |
| `pipeline/loop/restate.py:326` | bundle narrative from `result.rewrite` when set (C2) |
| `pipeline/orchestrator/cli.py:136` | `--rewriter-model` option, env `DR_REWRITER_MODEL` (required: `_ctx_per_agent_kwargs`, `:123-125`, builds a kwarg for every `AGENT_NAMES` entry) |
| `pipeline/orchestrator/persistence.py` | writer changes above |
| `src/content.config.ts` | `rewrite` block |
| `src/pages/research/claims/[...slug].astro:73-79` | `rewriter: "Rewriter"` in `AGENT_LABELS` |
| `pipeline/tests/conftest.py:52-60` | `_no_live_rewriter` fixture deleting `DR_REWRITER_MODEL`, like `_no_live_restater` |
| `pipeline/tests/loop_harness.py:409-465` | `rewriter` / `rewriter_model` scripted override with a default, like the restater's |

## Tests (scripted agents, no paid calls)

Run with `uv --directory pipeline run python -m pytest -m 'not acceptance'`.

| ID | File | Case |
|---|---|---|
| T1 | `test_rewrite.py` (new) | `needs_rewrite`: agreed, matched-analyst, matched-evaluator, three-way split on the analyst's verdict, three-way split on another |
| T2 | `test_rewrite.py` | output checks: citation tokens cleaned; extra takeaway dropped; missing takeaway re-asked; prompt carries the settled verdict and the deciding reasoning per C4, and only the cited sources |
| T3 | loop test via `loop_harness.py` | tie-broken run that moves the verdict: one rewriter call; claim body and takeaway are the rewriter's; `analyst_record.takeaway` equals the file's; `rewrite` block with `replaced`; `rewriter` in agents and `models_used`; split finding names the rewriter |
| T4 | same | agreed run, and a tie-break that matched the analyst: zero rewriter calls (counted on the scripted model), no block; the matched-analyst run still restates |
| T5 | same | rewriter fails after retries: claim written with the settled verdict and the analyst's narrative, `errors` line, finding `step: rewrite, outcome: partial` with the split in `retries`; restater still runs |
| T6 | same | rewriter and restater both fail: one `restate` partial finding carrying both |
| T7 | same | `uncited_by_title` recomputed from the rewritten narrative |
| T8 | writer test | next `--force` run, same verdict: the rewritten takeaway is replaced; an operator takeaway written after the rewrite is kept |
| T9 | `test_draft_rerun.py` / `test_loop_rerun.py` | Evaluator rerun that changes the verdict: body and takeaway rewritten; `takeaway_verdict` absent, `rewritten_from` set; operator body and takeaway land in `rewrite.replaced` |
| T10 | same | Evaluator rerun, verdict unchanged: no rewriter call; claim bytes unchanged; old `rewrite` block carried |
| T11 | same | Evaluator rerun, rewrite fails: today's verdict-only rewrite and `takeaway_verdict` tie; partial finding; exit 0 |
| T12 | same | analyst rerun drops the `rewrite` block and `models_used.rewriter` |
| T13 | recheck test | `write_pending_recheck` writes the rewritten narrative into the pending draft |
| T14 | `test_instructions.py` | rewriter loads its instructions with the verdict scale appended |

## Live check (paid; Brandon runs it)

No claim sidecar under `research/claims/` records a tie-break today (a grep for `tiebreaker_verdict` finds none), and the one `split` finding (`research/findings/2026/49ed4a98155a4e56a767a952e209be47.yaml`) matched the analyst. A full live run may not split, so the check follows `pipeline/tests/test_restate_acceptance.py`: scripted analyst, Evaluator and tie-breaker that move the verdict, live rewriter.

- `pipeline/tests/test_rewrite_acceptance.py`, marker `acceptance`, skipped by default.
- Brandon runs: `uv --directory pipeline run python -m pytest -m acceptance tests/test_rewrite_acceptance.py` with his `DR_*` model env.
- Pass: one rewriter call; the narrative argues for the settled verdict (Brandon reads it); takeaway present when one was sent; no citation tokens. One paid model call. A failure is not retried without asking Brandon (AGENTS.md § Paid runs).

## Docs to update

| Doc | Change |
|---|---|
| `docs/architecture/research-flow.md` | pipeline-execution bullets (`:76-77`): rewriter after the tie-breaker; sequence diagram (`:84-120`): `Rewriter` participant in an `alt verdict moved` block |
| `docs/architecture/pipeline-commands.md` | global options (`:5`): `--rewriter-model`; `--rerun evaluator` row (`:30`): body and takeaway rewritten; failure table (`:71-75`): rewriter fails row |
| `docs/architecture/content-model.md` | `models_used` row (`:121`); new `rewrite` block table after `restatement` (`:185-190`) |
| `docs/architecture/glossary.md` | agent tables (`:66-67`, `:88-89`, `:109-110`, `:133-134`): Rewriter rows; Finding row (`:111`): a partial run can be a failed rewriter |
| `docs/runbook.md` § Model slots | `--rewriter-model` (`DR_REWRITER_MODEL`, falls back to `--analyst-model`) |
| `AGENTS.md` § Agent Roles (`:124`) and `:11` | Rewriter row; the restater "never rewrites the claim" sentence gains the rewriter |

## Not in this plan

- A `dr review` packet line saying the narrative was rewritten (or that the rewrite failed). Today a reviewer sees it only in the sidecar. Candidate backlog row.
- `AGENT_LABELS` has no `restater` entry either (the page prints the raw key).
- The pipeline diagram on /research (`src/components/PipelineDiagram.astro`) shows no restater, and the rewriter stays out of it too.
- A forced run where the analyst gives no takeaway keeps the one on disk whatever its verdict (`persistence.py:559`); unchanged by this plan.

## Steps

- [x] 1. Review this plan; add a Review history row; promote to `docs/plans/tie-broken-narrative.md`; link it from the roadmap RE-BM Status line
- [x] 2. Register the work item (`python3 scripts/release-gate/work_item.py start`, `release-triage` skill)
- [x] 3. (6aaf02c) Wiring: `AgentName`, `AGENT_NAMES`, `FailureStep`, `STEPS`, `STEP_ON_EXHAUSTION`, `_STEP_AGENTS`, `VerifyConfig` fields and `model_for`, `--rewriter-model`, conftest fixture, harness override
- [x] 4. (10d3f12, b7d2f9e) `pipeline/loop/rewriter/` (`agent.py`, `models.py`, `instructions.md`) and `pipeline/loop/rewrite.py` (`needs_rewrite`, `rewrite_step`); T1, T2, T14
- [x] 5. (041b909) `_rewrite` in `run.py`, called from `run` and `rerun(agent="evaluator")`; finding carry rules; restater narrative (C2); T3-T7
- [x] 6. (28c0191) Writers: `write_claim_run`, `_write_audit_sidecar` `rewrite` key, `_SIDECAR_KEYS`, `write_analyst_rerun` drop; T8, T12, T13
- [x] 7. (4fac301) `write_evaluator_rerun` and `_rerun_claim` lines; T9-T11
- [x] 8. (256d189) `src/content.config.ts` block and `AGENT_LABELS` entry; `inv check` passes
- [x] 9. (8b17075) Docs table above
- [x] 10. Acceptance test written (e847dee, `pipeline/tests/test_rewrite_acceptance.py`); live check passed 2026-11-19 (642f380 fixed the test's duplicate argument): greenpt:gpt-oss-120b, one call, no retry; the narrative and takeaway argue for false, no citation tokens
- [ ] 11. Tick the RE-BM roadmap checklist with commit refs
