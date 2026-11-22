# Unscheduled Work

Work known but not yet assigned to a release. Items here are candidates for the next release or future releases.

Items here can be planned but not coded. Before code starts, the `release-triage` skill moves an item into a release roadmap and removes it from this file (`AGENTS.md` § Release planning). An item held for a specific future release carries a `Target: vX.Y.Z` note.

**Triage marker.** A triaged item ends with `Triage: <theme>; <next>; YYYY-MM-DD`, at the end of its last table cell or bullet (never put `|` in it). Add one whenever you add an item. An item without one is untriaged. The process is in the `release-triage` skill, § Backlog triage.

- **theme**: the [`priorities.md`](priorities.md) theme it serves, by its bold name up to the first comma or period (`Responsible AI chatbots`, `Security`), or `none`.
- **next**: `keep` (stays here); `in <ID>` (detail for a checklist line of that roadmap item, waiting to move into that item's plan); or a proposal waiting for the operator: `propose schedule`, `propose defer`, `propose drop`. Their "no" is written `keep (operator)`.

"Deferred plans" rows carry no marker.

---

## Refocus foundation completion

Goal: finish what SITE-I (The refocus) started ([`plans/completed/refocus-foundation.md`](plans/completed/refocus-foundation.md)), so the site reads as one consistent whole.

| Work Item | Plan | Notes |
|-----------|------|-------|
| Required refocus updates | (none) | First in this section. Anything the refocus requires that is not done yet: check the site against [`plans/completed/refocus-foundation.md`](plans/completed/refocus-foundation.md) and the decided copy in `docs/decisions.md`, then list what is missing here. Triage: Refocus foundation; keep; 2026-10-23 |
| Contradiction scan | (none) | Scan site copy, research pages and docs for statements that contradict each other or the decided copy in `docs/decisions.md`. Known cases: "Research hub wording after the About rewrite" and "`ai-model-producers` index mismatch" (Site gaps). Triage: Refocus foundation; keep; 2026-10-23 |
| Clean up sparse research areas | (none) | Research areas that are largely empty: tidy them, perhaps adding one object to each to show the work in progress. Triage: Refocus foundation; keep; 2026-10-23 |
| SEO updates | (none) | SITE-Y (Subject claim noindex) and SITE-Z (Trailing-slash URLs) are in beta.9 and their code is on `main`; what remains is their after-deploy checks (subject claim pages noindexed and out of `sitemap-0.xml`; sitemap URLs return 200 with no redirect and a matching canonical tag, then the sitemap is resubmitted; both saved to `seo-runs/`). Needs no code: "One-time GSC check" (a URL inspection sweep plus one Pages-report count). The rest, ordered do now, gated, low priority: "SEO post-restructure follow-ups" below. Triage: Refocus foundation; keep; 2026-10-23 |

---

## Pipeline performance & hardening

Goal: Reduce onboarding wall time and wasted API calls.

| Work Item | Plan | Notes |
|-----------|------|-------|

The other four items in this group shipped and moved to `plans/completed/`: onboard-reuse-verify-sources, ingestor-fail-fast-403, researcher-host-blocklist, ingestor-tighten-timeouts.

---

## Pipeline observability

Goal: Make per-object model spend visible so we can see which claims, sources, and entities are consuming the most tokens, and what the daily/weekly burn looks like.

| Work Item | Plan | Notes |
|-----------|------|-------|
| Token usage log + `inv tokens.summary` | [token-usage-log.md](plans/deferred/token-usage-log.md) | Append-only JSONL at `logs/token-log.jsonl` written by a thin wrapper around every `agent.run(...)`; `inv tokens.summary --by object\|time` reader; no DB, no UI Deferred 2026-10-06 (no reader-facing use yet). Triage: Simplicity and clarity; keep; 2026-10-23 |
| Same-study detection for the review packet | `docs/plans/completed/pipeline-rebuild.md` § Questions for Brandon (follow-up note after Q-B15 (map files)) | Two publishers reporting one study count as two sources today (card candidate C7 (two outlets reporting one study) in the plan's § Card candidates). The review packet's `sources_consulted[].shared_with` groups sources by canonical publisher host and newswire origin only (RE-AV (Review packet), RE-BA (Source pool rules)); `pipeline/common/source_classification.py` has no field or rule for a shared underlying study. Fix: detect a shared origin across publishers (same cited study, report or dataset) and show it in the packet's source-independence part. Added at the pipeline rebuild's Phase 4 close. Triage: Responsible AI chatbots; keep; 2026-10-23 |

---

## Analyst decomposition (cost lever)

Goal: Split the Analyst's frontier-model call into smaller sub-decisions so cheaper models can handle the parts that don't need full reasoning. Aligns with the "small decisions, small models" principle in `AGENTS.md`.

| Work Item | Plan | Notes |
|-----------|------|-------|
| Full 4-step decomposition (entity resolver, per-source stance, verdict synthesizer, narrative+title writer) | `analyst-decomposition_stub.md` (local draft) | Stub draft; needs token-usage baseline before committing. Keeps verdict+confidence on frontier; pushes the rest to Haiku-class. Biggest win is feeding frontier structured stances instead of raw source bodies (~10x smaller prompt). Source-trust Phase 2 (COI/independence weighting in analyst reasoning) is a forcing function: adding conditional source weighting further complicates analyst instructions and makes decomposition more urgent. Triage: Performance and cost; keep; 2026-10-23 |
| Narrative + title writer extraction (smallest slice) | (to be drafted from the stub) | Once verdict is fixed, this is structured writing with a mechanical title-polarity rule. Most defensibly Haiku-class sub-decision; could be promoted out of the broader plan as a single-step extraction. Triage: Performance and cost; keep; 2026-10-23 |

---

## Dedup detection on URL ingest and claim creation

Goal: Stop one source from being stored, and counted, twice. URL-level dedup shipped: canonical-URL matching and reuse of existing source files ([source-url-dedup_completed.md](plans/completed/source-url-dedup_completed.md), `pipeline/common/canonical_url.py`, `_apply_url_dedup`, `904c376`). What remains matters to the Responsible AI chatbots effort (roadmap item SITE-J): the same paper or page counted as two independent sources inflates `verification_level`.

No open rows.

Related (2026-10-04): URL dedup missed a different URL that landed on an existing slug, and the pipeline then cited the existing, unrelated file (fixed in `7896a59` by [claim-refresh-integrity-fixes.md](plans/completed/claim-refresh-integrity-fixes.md)).

---

## Security follow-ups

The dependency advisories below were deferred when the high and critical fixes landed in `3f69aed`.

| Work Item | Notes |
|-----------|-------|
| ~~Deeper security analysis~~ | **Done** 2026-10-06 (local-only, `security/`): a full review of the site, Workers, pipeline and agent tooling. Its known security issues are SEC-X (Known security issues) in the roadmap. The remaining hardening workstreams stay out of this public file until each is fixed or written up exploit-free; the next public pass adds one line per workstream. Triage: Security; keep; 2026-10-23 |
| `markdownlint-cli2` 0.24.1 `katex` chain (`katex` 0.16.47 through `micromark-extension-math`; low, prototype pollution) | SEC-BU (Dependency advisories, late November) cleared the rest of this chain, 2026-11-18. `micromark-extension-math` 3.1.0 pins `katex` ^0.16, and npm's only fix is a downgrade to `markdownlint-cli2` 0.16.0. Dev-only lint of our own Markdown. Recheck when `micromark-extension-math` moves to a newer `katex`. Triage: Security; keep; 2026-11-18 |
| Worker test tooling advisories (`miniflare` pulls flagged `sharp`, `undici` 7, `zod`; 6 high) | Rechecked by SEC-BU (Dependency advisories, late November), 2026-11-18: the latest `wrangler` 4.165.0 and `@cloudflare/vitest-pool-workers` 0.23.0 are still flagged; npm's fix is a downgrade to pool 0.12.21. Local test and deploy tools only; the Worker's production dependencies audit clean. Recheck when Cloudflare releases a fix. Triage: Security; keep (operator); 2026-11-18 |
| Astro build `picomatch` chain (`picomatch`, `micromatch`, `tinyglobby`, `vite`, `@astrojs/markdown-remark`, `@astrojs/check`; ReDoS) | Found by the same scan. npm's only suggested fix is a downgrade to `@astrojs/markdown-remark` 6.3.11 and `@astrojs/check` 0.9.7, so it is not a known security issue. Build-time only, on the repo's own glob patterns. Recheck after the next Astro 7 release. Triage: Security; keep; 2026-11-17 |

---

## Release gate follow-ups

Gaps in OPS-L (Release gate) from `docs/v1.0.0-roadmap.md`.

| Work Item | Notes |
|-----------|-------|
| One work item per checkout, shared by every session | `.claude/active-work.json` is one file per checkout, so parallel sessions in the same checkout share whatever item is registered: one session's registration lets another edit code. Options: key the record by session, or require a worktree per session. Triage: Simplicity and clarity; keep; 2026-10-23 |

---

## Design mockups

Plan: `docs/plans/design-mockups.md` (reviewed). Page plans get a mockup on a claude.ai design canvas, required by the release gate and made by a `design-mockup` skill; files live in `docs/mockups/`. Schedule with `release-triage` before M2 (code under `scripts/`). Triage: none; keep; 2026-10-23

---

## Ops Runbook

Goal: One reference doc covering the dev loop, pipeline operations, deploy process, and content schema changes. `docs/runbook.md` exists (2026-05-04) and covers the dev loop; the rest is unwritten (its own TODO lists the same sections).

| Work Item | Notes |
|-----------|-------|
| Production CMS login | Register a GitHub OAuth app, deploy [sveltia-cms-auth](https://github.com/sveltia/sveltia-cms-auth) on Cloudflare Workers with its credentials, and set `backend.base_url` in `public/admin/config.yml` (commented out today) to the Worker URL. Local-repository mode works meanwhile. Triage: none; keep; 2026-10-23 |
| Expand runbook.md | Deploy steps and a schema change checklist. The `dr` CLI reference, content pipeline, adding a claim or source, linting and pre-commit hook, environment variables sections, and the `inv audit`, `inv audit.prune` and `inv check` tasks are documented (RE-AX (Fold side tools)). Triage: Simplicity and clarity; keep; 2026-10-23 |
| Dev setup script that installs and configures invoke | Create, or improve if one exists, a dev setup script: one command that installs and configures everything the dev loop needs, so `inv` and the pre-commit hook do not depend on another project. **Today:** the repo `.venv/bin` has no `inv`, and the root `pyproject.toml` does not list invoke. `inv` resolves to `~/.local/bin/inv`, a shim running on parallax-ai's virtualenv (`/Users/brandon/dev/ai/parallax-ai/.venv/bin/python3.13`), so rebuilding or deleting that virtualenv breaks `inv` here. AGENTS.md § Tooling: dr vs inv says `uv tool install invoke`, which does not match what is installed. The pre-commit hook (`dr lint` then `inv check`) lives only in `.git/hooks/pre-commit` and is not tracked, so a fresh clone or a second machine has no hook; the script should install it from a tracked copy. **Decision needed: where invoke lives.** (A) Repo dev dependency in the root `pyproject.toml`, pinned in `uv.lock`, installed by `uv sync`; the hook calls `$REPO_ROOT/.venv/bin/inv`. Same version for every contributor and CI, nothing shared with other projects; costs one `uv sync` per clone and `source .venv/bin/activate` (or `uv run inv`) to call it. (B) `uv tool install invoke`, as AGENTS.md says: one global copy in its own uv-managed environment, not tied to another project, but unpinned and shared by every project on the machine. (C) Keep the shared `~/.local/bin/inv`: acceptable to the operator while it causes no problem, but it breaks when parallax-ai's virtualenv changes. Recommendation: A. Then make the script idempotent and update AGENTS.md, README.md and `docs/runbook.md` to match. Triage: Simplicity and clarity; keep; 2026-10-23 |
| Expand source `kind` enum | Add `statement` (social posts, press releases, direct submissions) and `filing` (company invoices, certificates, contracts). Schema change touches `content.config.ts`, pipeline `SourceFrontmatter`, and `_classify_source_type`. Triage: none; keep; 2026-10-23 |

---

## Automation (conditional)

Goal: Recurring audits, queue-based intake. Trigger: enough content exists that manual auditing is burdensome.

| Work Item | Plan | Notes |
|-----------|------|-------|
| Scheduled citation audits | [source-quality-followups.md § Scheduled citation audits](plans/deferred/source-quality-followups.md#scheduled-citation-audits-drafted) | Scheduled workflows, QUEUE.md intake Triage: none; keep; 2026-10-23 |

Downstream sync to parallax-ai: dropped 2026-10-06 (it ties the research repo to another codebase, and research may move to its own repo). The local draft is archived in `plans/drafts/archive/downstream-sync.md`.

---

## Deferred plans (2026-10-06)

Plans set aside because their remaining work does not serve the site's current focus (AGENTS.md, Plans & Backlog rule 8). Each file in `plans/deferred/` opens with the reason. Revive one by moving it back to `plans/` and scheduling it.

| Plan | Reason | Shipped already |
|---|---|---|
| [`public-feedback.md`](plans/deferred/public-feedback.md) | Pre-refocus `/feedback` form, admin CLI and GitHub promotion; the mailto path in roadmap RE-D (Research contribution paths) covers the reader need. Revisit if that inbox outgrows email | Its Worker, D1 and Resend stack shipped for petitions (`workers/api/`) |
| [`public-participation-forms.md`](plans/deferred/public-participation-forms.md) | Claim challenge, claim request and propose-a-criterion forms serve the archive's intake; depends on the feedback queue | nothing |
| External reviewer identity, roadmap RE-F (Human sign-off). No plan; local research in `plans/drafts/human-signoff-identity-research.md` | ORCID OAuth, IndieAuth, Mastodon/Bluesky for co-signing claims assume more than one reviewer. Revisit only if a decision adds reviewers beyond the operator | nothing |
| [`sec-edgar-path3_stub.md`](plans/deferred/sec-edgar-path3_stub.md) | Investor filings serve partnership and investment claims, not the Responsible AI chatbots claims; no entity carries `sec_cik` | Prerequisites only (schema, throttle, enum slots: `a40a09f`, `9a26ba8`, `0e5b1ff`, `98d094c`) |
| [`wayback-archive-job.md`](plans/deferred/wayback-archive-job.md) | Operator throughput; the reader-facing gap (sources with no archive link, fixed in `6937118`) is CR3 and CR4 of [`site-j-claims-readiness.md`](plans/completed/site-j-claims-readiness.md) | In-pipeline lookup on (`6409918`), TimeGate recovery (`a8e5dd5`) |
| [`source-quality-followups.md`](plans/deferred/source-quality-followups.md) | Backlog of pipeline source-quality ideas (Tier 2 and 3, trust schema, PDF publish, citation audits) | Its on-focus items have their own rows in this file |
| [`source-pdf-attachment.md`](plans/deferred/source-pdf-attachment.md) | Operator ingest path; would commit PDFs into `research/` | nothing |
| [`sign-by-email.md`](plans/deferred/sign-by-email.md) | Roadmap SITE-BG (Sign by email). Brandon set it aside 2026-10-30 for a few releases, before the header test with the probe Worker (plan T3). Revive: move the plan back, `git revert 325bbf0`, resume at T3 | Worker email handler, parser, migration 0005 and tests on `main` (a47d612), unused with no routing rule; site copy backed out (325bbf0) |
| [`parent-company-inference.md`](plans/deferred/parent-company-inference.md) | Operator convenience during onboarding | nothing |
| [`research-outputs-improvement-plan.md`](plans/deferred/research-outputs-improvement-plan.md) | Standards and operator-side work; its on-focus item, the confidence rubric, is in "Site gaps and deferred content", Opportunities | `verification_level` field. Inline ClaimReview (`1b9f3b7`) was removed (`docs/decisions.md` 2026-10-07) |
| [`token-usage-log.md`](plans/deferred/token-usage-log.md) | Operator spend tracking, no reader use yet | nothing |
| [`audit-trail-extensions.md`](plans/deferred/audit-trail-extensions.md) | Sidecar infrastructure (backfill, orphan CI, v3 transition log, ClaimReview fields); its reader-facing slice moved to [`published-claim-refresh-trail.md`](plans/completed/published-claim-refresh-trail.md) | Nothing from its checklist; its open question 2 (`reviewed_at` gate in CI) is done via `published-without-review` (`3ebc094`) |
| [`onboard-parallelize-templates.md`](plans/deferred/onboard-parallelize-templates.md) | Operator wall time only | nothing |
| [`acceptance-test-fixture_stub.md`](plans/deferred/acceptance-test-fixture_stub.md) | Test scaffolding as written; revive by retargeting it to a Responsible AI chatbots claim (verdict drift, RF6) | Related: `pipeline/tests/test_acceptance.py` (`72dcae8`), skipped without an Anthropic key |
| [`criterion-resolution-workflow_stub.md`](plans/deferred/criterion-resolution-workflow_stub.md) | `c` action in `dr review-queue` (pre-rebuild name; now `dr review`) is operator ergonomics; template claims carry `criteria_slug` | Vocabulary-unresolvable claims are blocked (`26bd518`) |
| [`data-lifecycle-policy_stub.md`](plans/deferred/data-lifecycle-policy_stub.md) | Draft-time reprocessing policy; the published-claim case moved to the refresh-trail plan | nothing |
| [`model-tier-enforcement_stub.md`](plans/deferred/model-tier-enforcement_stub.md) | Cost discipline; revisit with `token-usage-log.md` | nothing |
| [`operator-queue-batch-workflow_stub.md`](plans/deferred/operator-queue-batch-workflow_stub.md) | Batch tooling; absorbs dr-lint Phase 3 (`ONBOARD_QUEUE.md` loop) and dr-review-queue Phase 3 (queue types) | nothing |
| dr-lint Phase 4: scheduled agent triage ([`dr-lint.md`](plans/completed/dr-lint.md)) | Scheduled agents opening fix PRs; pairs with the deferred background-job work | Phases 1-2 (`pipeline/linter/`, CI `lint-content` job) |
| dr-review-queue Phase 2 remainder: reject note, back, filters ([`dr-review-queue.md`](plans/completed/dr-review-queue.md)) | Operator polish | Phase 1 (`f64adc3`, `3abd112`) and the `e` action |

---

## Router (full implementation, post-v1)

Goal: Implement the Router role as a real dispatcher (small classifications; matching incoming sources to criteria/claims). The v1 surface shipped via [triage-agent.md](plans/completed/triage-agent.md); the full Router was explicitly deferred post-v1. AGENTS.md § Agent Roles points here for tracking.

| Work Item | Notes |
|-----------|-------|
| Full Router per the deferred scope in [triage-agent.md](plans/completed/triage-agent.md) | Needs a fresh plan (or a drafts/ stub) before scheduling; `pipeline/router/` does not exist yet Triage: none; keep; 2026-10-23 |

---

## Responsible-ai matrix polish

Carry-forward items from [responsible-ai-overhaul.md](plans/completed/responsible-ai-overhaul.md) (all milestones shipped 2026-05; these were out of M8 scope).

| Work Item | Notes |
|-----------|-------|
| Ideal column tint in light theme | `--color-surface` is too close to `--color-bg` in light theme; needs a `--color-surface-subtle` (or similar) token. Deferred by the no-new-tokens constraint Triage: Responsible AI chatbots; keep; 2026-10-23 |
| Claims for the remaining stance rows | SITE-J (Responsible AI chatbots) plan step S16, left out of beta.7 (Brandon 2026-10-13): claims, as S15 did for renewable hosting, for real-time energy display, image generation, published financials, data used for training, open-weight models and ownership (company rows: `companies/<slug>` with `--only financial-transparency` or `--only corporate-structure`; pre-rebuild names, and company claims are refused since RE-AY (Companies out), so those two rows need another source of evidence: see the ownership-row row below and Q-AY1 (stance-row evidence) in the RE-AY (Companies out) roadmap section). Steps and verification: [plan](plans/completed/responsible-ai-chatbots-claims.md) S16. Triage: Responsible AI chatbots; keep; 2026-10-23 |
| Ownership row without a company criterion | Rework the Responsible AI matrix ownership row so it no longer needs `corporate-structure`'s `vocabulary` (`src/lib/matrixCheck.ts` validates the row against it at build time); then move `corporate-structure` from `templates:` to `inactive_templates:` in `research/templates.yaml` and drop its `inactive: true` key. Added by RE-AY (Companies out), which keeps `corporate-structure` loadable only for this row. Pair with Q-AY1 (stance-row evidence): the Published financials row has no company claim to rest on either (its criterion `financial-transparency` moved to `inactive_templates:`). Triage: Responsible AI chatbots; keep; 2026-10-23 |
| Company copy after Companies out | Public copy and site docs still describe company claims, which `dr draft` refuses since RE-AY (Companies out): `src/pages/research/companies/index.astro:30` (a listing of companies with a published claim, which stays empty), `src/pages/research/criteria/index.astro:37` ("the questions we ask of every company and product"), `docs/architecture/site.md` (the `/research/companies` listing), `docs/architecture/open-issues.md` (a company-claim sketch), the `src/lib/nav.ts` companies link, `scripts/rerun_v1_claims.py` (its usage example and `V1_ENTITIES` name companies) and `scripts/clear-openai.sh`. `dr lint`'s `unreferenced-entity` info rows (`pipeline/linter/checks.py` `check_unreferenced_entities`) tell the operator to add a company claim or delete the company file; the check could count `parent_company` references or skip `companies/`. Wording and whether to keep the companies listing are Brandon's call. Added by RE-AY (Companies out). Triage: Refocus foundation; keep; 2026-10-23 |
| Archived copies for the Responsible AI page's sources | Shelved from RE-AI (Archive snapshot correctness) and SITE-J (Responsible AI chatbots) 2026-10-13 by Brandon: archive.org answered HTTP 429 to every try on 2026-10-11, 2026-10-12 and 2026-10-13. Open: `uv run --directory pipeline dr recheck --sources 2026/web-content-accessibility-guidelines-wcag-overview 2026/searching-the-web-in-greenpt-chat` (no archived copy yet; the command is the pre-rebuild `dr wayback-backfill`) and `dr recheck --sources 2026/anthropic-claude-models-overview 2026/mistral-ai-models-overview` (archived links redirect to moved pages, Models row); then `dr recheck --sources` over the rest of the ids the page cites, which the 2026-10-11 run could not check. Triage: Responsible AI chatbots; keep; 2026-10-23 |

---

## Style guide page (`/styles`)

Goal: A living style reference page at `/styles` (converted from `public/font-preview.html`) that renders inside the site layout with the full a11y controller, showing all typography, colors, verdict badges, spacing tokens, and component states. Lets designers and contributors verify visual changes in context.

| Work Item | Notes |
|-----------|-------|
| Convert `public/font-preview.html` → `src/pages/styles/index.astro` | Move into site layout, wire up `<A11yControl>`, cover all design tokens and component variants Triage: none; keep; 2026-10-23 |

---

## Site gaps and deferred content

From architectural review (2026-04-18) and TODO.md:

### Deferred content (unsourced)

- **Structure AI Product Card data** -- Transparency/nutrition-label data exists in `parallax-ai/frontend/src/app/transparency/page.tsx` (models, energy, ethics, commitments). Treat as unsourced claims; need source files for each assertion. Triage: none; keep; 2026-10-23

### Site gaps

- **Entity reference validation** -- Claims reference entities by path string with no build-time validation. Use Astro's `reference('entities')` helper or add entity-ref checking to `scripts/check-citations.ts`. Triage: Simplicity and clarity; keep; 2026-10-23
- **Source reference upgrade** -- Replace `z.array(z.string())` with `z.array(z.string().min(1)).min(1)` for claims `sources` field. Current schema permits empty arrays. Triage: Simplicity and clarity; keep; 2026-10-23
- **`recheck_cadence_days` constraint** -- Schema accepts 0/negative values. Add `.int().min(1)` to the Zod definition. Triage: Simplicity and clarity; keep; 2026-10-23
- **GitHub Actions SHA pinning** -- `ci.yml` pins `astral-sh/setup-uv` (the first third-party action) and one job's `checkout`, `setup-node` and `upload-artifact` by full SHA; `deploy.yml` and the other `ci.yml` jobs still use mutable tags (`@v5`, `@v6`, `@v7`). Pin the rest by full SHA with a version comment, then turn on `sha_pinning_required` in repo settings. Hardening, not a known issue: the CI permission split is in SEC-X (Known security issues). Triage: Security; keep; 2026-10-23
- **Research hub wording after the About rewrite (2026-10-04)** -- beta.4 H2 rewrote only the first FAQ answer and the Limits line. The methodology steps, "Rechecks", the FAQ JSON-LD summary and the conflicts answer still say "an operator" / "the operator"; `src/pages/research/index.astro:121` still says the site "tracks claims about AI companies and products" though subject claims exist. Triage: Refocus foundation; keep; 2026-10-23
- **`ai-model-producers` index mismatch (2026-10-04)** -- the entity names the seven companies FLI graded in its Summer 2025 index; `/resources/ai-safety` covers the Summer 2026 index (nine, adding Alibaba Cloud and Mistral, with Zhipu shown as Z.ai) and `/resources/ai-safety-winter-2025` the Winter 2025 index (eight). Pick one index for the subject definition. Triage: Refocus foundation; keep; 2026-10-23
- **Sub-question coverage in claim bodies (2026-10-04)** -- the analyst can write a "Sub-question coverage" block with internal ids (`sq1` to `sq3`) into published bodies; one was removed by hand from `ai-producers-existential-score`. The analyst instructions say to describe an uncovered sub-question in plain words without its id (RE-AF (Sub-question coverage and the cited source list)). What remains: no rule bars ids for covered sub-questions, the MD032 example in `pipeline/analyst/instructions.md` still suggests a `**Sub-question coverage**:` label, and there is no cleaner step or `dr lint` rule. Triage: Responsible AI chatbots; keep; 2026-10-23
- **Sideways scroll at a 320px viewport (2026-11-07)** -- On `/research` at 320px wide, `document.documentElement.scrollWidth` is 349: the `.nav-toggle` button reaches 349px and the `.explainer-card` blocks 342px, with the methodology answer closed and the RE-G (Pipeline diagram) figure hidden, so the overflow predates the diagram. Found by the diagram's V3 check (Playwright, Chromium). Check the other pages at 320px when fixing; the `Base.astro` nav and the explainer card styles are the two suspects. Triage: Refocus foundation; keep; 2026-11-07
- **Link color contrast on card backgrounds (2026-10-30)** -- In the dark theme `--color-accent` (#42958b, `src/styles/tokens.css`) is 4.47:1 on `--color-surface` (#212226), just under the 4.5:1 minimum for normal text; 4.94:1 on the page background. Found by the SITE-AM (Watch page) browser check on the `/watch` "Now playing" line, but the token colors about 35 rules site-wide, so the fix is a token change checked across pages, not a one-off. `--color-section-label` is also under 3:1 in both normal themes (the Watch label moved off it; `A11yControl.astro` still uses it). Triage: Refocus foundation; keep; 2026-10-30

### Opportunities

- **Validation gaps** -- CI validates schema structure and citation integrity but not reasoning quality. Potential additions: confidence-to-verdict alignment, staleness detection, source URL liveness checks, archived URL population nudges, a check framework (Vitest) for scripted validators. Triage: Simplicity and clarity; keep; 2026-10-23
- **Confidence rubric** -- Define what `high`/`medium`/`low` confidence concretely means, in one place: extend the "Confidence levels" section of the methodology page (`src/pages/research/index.astro`). Use an LLM to check each claim against the rubric. Also proposed in [`research-outputs-improvement-plan.md`](plans/deferred/research-outputs-improvement-plan.md) (move 2). Triage: Reader participation; keep; 2026-10-23
- **Claim Updater instruction quality** -- Consider adversarial review, inter-rater consistency validation, and forbidden-combination gates (CI rejection of nonsensical confidence-verdict pairs). Triage: none; keep; 2026-10-23
- **Source freshness** -- confirm the ingestor reliably populates the optional `published_date` source field (`src/content.config.ts`); wire it if not. (Folded in from a scratch note, 2026-07-03.) Triage: Responsible AI chatbots; keep; 2026-10-23
- **Least invasive anonymous analytics (2026-10-06)** -- consider adding page-view counts from the least invasive anonymous option available (no cookies, no personal data, no cross-site tracking). Today the site has none. Two promises would need updating: `src/pages/privacy.astro` ("Reading the site") says the site runs no analytics or tracking scripts, and `src/layouts/Base.astro:2` keeps pages free of third-party requests. A self-hosted or server-side counter keeps the second promise; a hosted script breaks it. Triage: none; keep; 2026-10-23
- **treadlightly.ai keeps the Wayback Machine toolbar (2026-10-13)** -- work in the treadlightly.ai Next.js app, not this repo. On a web.archive.org capture (e.g. `https://web.archive.org/web/20261012151656/https://treadlightly.ai/help/web-search/`) the archive's toolbar shows, then disappears; likely the app's client render replaces nodes it did not create. Update the app wrapper so it does not remove or hide the toolbar when served from web.archive.org. Matters here because this site links archived copies of treadlightly.ai sources. Triage: Responsible AI chatbots; keep (operator); 2026-10-23

---

## Operator workflow and data lifecycle

Goal: Move from one-CLI-call-at-a-time to a queue + batch + error-file flow, and define how reprocessing interacts with existing content. Met by RE-AW (Recheck): `dr recheck --due` is the batch, a pending draft is how a reprocess meets existing content, and the findings file (`dr findings`) is the error file. Generated from the 2026-04-24 pre-launch triage; not v1 because manual operation suffices at the v1 launch scale (~20 claims).

| Work Item | Plan | Notes |
|-----------|------|-------|
| Source-triggered reassessment | (no plan yet) | v2; add a source, related claims re-evaluate. Operator confirmed v2. Triage: none; keep; 2026-10-23 |
| Record `restates` in a finding's `claim_spec` | `docs/v1.0.0-roadmap.md` § RE-AZ (Findings replay) | A finding does not record `dr draft --restates <ref> --pick <n>`, so `dr findings --replay` of an abandoned restatement run writes an ad hoc claim without the `restates:` link and without recording the pick. Fix: record `restates` and `pick` in `claim_spec` and have the replay take the `--restates` path. Added by RE-AZ (Findings replay). Triage: Simplicity and clarity; keep; 2026-10-23 |
| Spot a recorded config that cannot pass before a replay | `docs/v1.0.0-roadmap.md` § RE-AZ (Findings replay) | A finding whose recorded `max_sources` is below the fixed four-source threshold (`MIN_USABLE_SOURCES` in `pipeline/loop/run.py`) fails at ingest on every replay, so each `dr findings --replay` batch spends a full run on it. The SP2 (Rules, findings file, tie-breaker) probe finding `6f3f9e88f8b045ed90e553893c0617f7` (`max_sources: 3`) is one. Options: print `not replayed:` for such a config, or close it by hand. Added by RE-AZ (Findings replay). Triage: Performance and cost; keep; 2026-10-23 |
| Petition job run history | (none) | A `job_runs` table in D1 recording each cron run of the petition Worker (start, finish, reminders sent, rows cleaned, error), plus an `inv` command listing recent runs. Workers Logs (on since `7b6cc43`) keep runs only a few days; this keeps them permanently. One migration, about 40 lines around `scheduled()`, tests. Prompted by the 2026-10-13 18:17 UTC run that left no trace. Research jobs are planned as GitHub Actions (`plans/deferred/wayback-archive-job.md`), whose run logs already persist, so this is for the Worker only. Triage: Simplicity and clarity; keep; 2026-10-23 |
| Claim text defects from the beta.10 copy review | (none) | The 2026-11-17 copy review of 12 published claims found defects the pipeline wrote, fixed by hand for beta.10 (diff in Brandon's handoff note). Causes to fix in the pipeline: `seo_title` is cut to fit the 42-character limit mid-phrase ("does not use user data training", "most use third prefer") or loses its meaning (drops "can"); an unquoted colon in `seo_title` breaks the frontmatter; the analyst's "Sub-question coverage" labels, "(sq1)" tags and source slugs reach the narrative; "independent" is applied to sources that only restate one party's figure; a closing quote runs into the italic source title; a narrative repeats the takeaway as a "Takeaway:" line; 7 of 12 claims have an empty takeaway. Triage: Responsible AI chatbots; propose schedule; 2026-11-17 |
| Review queue: reject and request-revision actions | [`dr-review-queue.md`](plans/completed/dr-review-queue.md) § Phase 2 (`r` reject, proposed as a sidecar note that leaves `status: draft`) | `dr review` offers approve, delete, edit fields, skip, preview, open in editor, restate, view packet and quit (`_PROMPT` in `pipeline/orchestrator/review_queue.py`); there is no reject and no request-revision action, so a draft the operator does not accept is deleted, edited by hand, or left in the queue with no record of why. The research index page (`src/pages/research/index.astro`, FAQ JSON-LD and the Human review step) described all three actions; the 2026-11-04 whole-file copy review found the mismatch, approved 2026-11-06 (report `.claude/archive/copy-review/2026-11-04_index_copy_review/`, F3 and F9). Operator, 2026-11-06: reject and revise are both essential. Open design question from the plan: notes-only reject versus a `needs_revision` status. Related: the "dr-review-queue Phase 2 remainder" row under Deferred plans. Triage: Reader participation and a visible method; propose schedule; 2026-11-06 |
---

## Canonical verdict artifact (LLM-as-judge framing)

Goal: Treat the combined Analyst + Auditor output as the single trustworthy verdict, rather than the Analyst's draft with the audit sidecar as supporting metadata. Aligns with the evaluator-optimizer / LLM-as-judge pattern, where the *combined* judgment is the unit of trust. Pairs with audit-trail work but is a separate framing shift.

| Work Item | Notes |
|-----------|-------|
| Decide carrier | Either elevate `.audit.yaml` to "verdict record" (rename + reshape) or merge audit fields into claim frontmatter. Operator decision pending; previously deferred in `docs/plans/completed/v0.1.0-vocab-workflow-landing.md` Out-of-scope. Triage: none; keep; 2026-10-23 |
| Update canonical paragraphs once carrier decision lands | Generalized + v1 paragraphs in `AGENTS.md` and `docs/architecture/glossary.md` need to reflect the new artifact name and ownership. Triage: none; keep; 2026-10-23 |
| Schema migration | Whichever carrier wins, `src/content.config.ts` enum/shape needs updating; backfill all existing claims and `.audit.yaml` files. Triage: none; keep; 2026-10-23 |

Scheduling note: blocked on operator decision; not v0.1.0. Touches the deferred audit-trail-extensions.md (Stage 2/3) and data-lifecycle-policy_stub.md (both in plans/deferred/).

---

## Source type classification — edge cases to revisit

Carried from the retired 2026-04-22 follow-up doc. Everything else in that doc shipped, was folded into the research-page accordion, or referenced content removed in the 2026-05-11 launch-set prune.

- **SEC EDGAR filings** -- classified as `primary`; verify this is correct when [SEC EDGAR as a research origin](plans/deferred/sec-edgar-path3_stub.md) is picked up (its filer-vs-subject rule covers this). Triage: none; keep; 2026-10-23
- **B Lab / B Corp profiles** -- classified as `secondary`; confirm. Triage: Responsible AI chatbots; keep; 2026-10-23
- **UNESCO, NTIA, UNFCCC** -- classified as `secondary`; confirm. Triage: Responsible AI chatbots; keep; 2026-10-23
- **IBM, Deloitte reports** -- classified as `secondary`; some may lean tertiary. Spot-check. Triage: Responsible AI chatbots; keep; 2026-10-23

---

## Claim detail page — deferred improvements

From UI redesign plan (2026-04-24). Current implementation shows reviewer count in the meta row; reviewer name in expanded research details.

| Work Item | Notes |
|-----------|-------|
| Verdict change history | Append-only `history` array in `.audit.yaml` recording each pipeline run's verdict+confidence output. Site renders a timeline on the claim detail page. Requires pipeline write changes. Triage: Reader participation; keep; 2026-10-23 |
| Show-your-work reasoning panel (was Q11) | Reasoning-transparency scope carried over from the retired `pre-launch-questions.md`; partially implemented, treated as in flight. Open sub-decisions: inline analyst narrative on every claim vs. expand-on-click; auditor disagreement excerpts always visible vs. only when the verdict was contested; whether to expose the actual instruction text the analyst saw. Triage: Reader participation; keep; 2026-10-23 |

Related (2026-10-04): `dr claim-refresh` on a published claim changed its verdict with no history or corrections entry (fixed in `e6c96a5` and follow-up commits, 2026-10-07: refresh now snapshots the published state and approving a changed verdict adds a corrections entry).

---

## v1 vocab/lifecycle follow-ups (2026-04-26)

Cleanup items surfaced during the v0.1.0 vocab + multi-topic + claim-lifecycle landings (commits `7943577`, `1394bc6`, `df7537e`, `020409f`, `2ec0ed3`). All non-blocking for v0.1.0; nice-to-have polish.

| Work Item | Notes |
|-----------|-------|
| Multi-topic faceted filtering | `src/components/ClaimRow.astro` and `src/pages/criteria/index.astro` set `data-topic={topics[0]}` because `FilterBar` matches one attribute value per facet. Multi-topic claims/criteria filter only on their first topic. Fix needs richer `FilterBar` matching (split-by-space) or a different markup shape. Triage: none; keep; 2026-10-23 |
| Delete `research/claims/.gitkeep` after first regen | The bridge file was added in commit `1394bc6` so Astro's `walkMdFiles` doesn't ENOENT before regeneration. Regenerated claims now exist under `research/claims/`, so the condition is met; the file is still there. Delete it and confirm `npm run check` passes. Triage: Simplicity and clarity; keep; 2026-10-23 |
| Consider `pipeline/auditor/` → `pipeline/evaluator/` directory rename | Doc rename Auditor → Evaluator landed in `7943577`; the Python package keeps its old name for v1. Tracked in `docs/plans/completed/v0.1.0-vocab-workflow-landing.md` as deferred. Triage: Simplicity and clarity; keep; 2026-10-23 |

---

## Pipeline code-quality refactors (2026-05-08)

Surfaced during the post-tier1 simplify pass (commit `ce045ce`). Both are pre-existing; neither is blocking.

| Work Item | Notes |
|-----------|-------|
| `_write_audit_sidecar` decomposition | `pipeline/orchestrator/persistence.py:965-1169` is a function of about 200 lines with 17 parameters (`claim_path`, `comparison`, `model`, `ran_at`, `sources_consulted`, `agents_run`, `models_used`, `research_trace`, `sub_questions_block`, `failure`, `analyst_record`, `level_clamp`, `keep_other_models`, `drop_models`, `run_id`, `restatement`, `restates`) doing human_review preservation, models_used resolution, acquisition grafting, sub_questions block insertion, the refresh, analyst and restatement blocks, sidecar dict assembly and the write. Wrap inputs in a `SidecarInputs` dataclass and extract `_resolve_human_review` / `_resolve_models_used` helpers; the orchestration body should be ~20 lines. Triage: Simplicity and clarity; keep; 2026-10-23 |

---

## Pipeline markdown emitter bugs (2026-05-08)

Two markdownlint failures surfaced during a research-content WIP commit on 2026-05-08. Both originate from generated claim narratives, not hand-edited content. The two offending files were deleted to land the commit; regeneration after the fix should produce passing markdown.

| Work Item | Notes |
|-----------|-------|
| Empty-link references in claim narrative (MD042) | Narrative writer emits `[2026/claude](#)` and similar `(#)` placeholder links inline (4 occurrences in the deleted `research/claims/claude/excludes-image-generation.md`). Fix: emit plain-text source IDs (e.g., `[2026/claude]`) without the `(#)` href, or wire real internal links to the source pages. Suspect site of emission: the analyst/narrative writer prompt or a post-processing step that converts `[id]` references to links and falls back to `(#)` when no URL is resolved. Triage: Simplicity and clarity; keep; 2026-10-23 |
| Lists missing surrounding blank lines (MD032) | Narrative writer emits a bullet list (`- Source 4 …`) immediately after a paragraph with no blank line between (1 occurrence in the deleted `research/claims/claude/realtime-energy-display.md` line 31). Fix: ensure the renderer inserts a blank line before any bulleted list. Likely a join/concat step in the narrative writer or a Markdown formatter post-step. Triage: Simplicity and clarity; keep; 2026-10-23 |
| Trailing spaces in claim narrative (MD009) | The writer emitted three narrative lines ending in a space in `research/claims/subjects/us-data-centers/data-centers-100-renewable-claims-mean-certificates-matched-to-a-years-use-not-renewable-power-hour-by-hour.md` (2026-11-08 run); markdownlint MD009 blocked the commit until the spaces were stripped by hand (938ceb4). Fix: the writer strips trailing whitespace from every narrative line. Triage: Simplicity and clarity; keep; 2026-11-08 |

Related (2026-10-04): raw `【id】` citation tokens and "Source N" references are a newer narrative-format bug, fixed in `b051705` ([claim-refresh-integrity-fixes.md](plans/completed/claim-refresh-integrity-fixes.md)). A stray `---` in an ingested source body renders as a heading (RF19).

---

## claim-refresh review findings (2026-10-04)

Goal: fix the pipeline bugs that let one `dr claim-refresh` cite the wrong file, keep a failed fetch as evidence, and label a claim "Independently verified" without any independent source.

Run: `dr claim-refresh brave-browser/renewable-energy-hosting`, run_id `e1cbe5ebd5634cb195b527ea590230f3`. Models: researcher and ingestor on Infomaniak Ministral-3-14B, analyst and auditor on GreenPT gpt-oss-120b. Status: reproduced = re-run or re-executed here with the result shown; isolated = cause pinned in code and run log, not re-executed. Paths are under `pipeline/` unless noted.

| ID | Sev | Issue | Status | Likely cause | Repro | Related |
|----|-----|-------|--------|--------------|-------|---------|
| RF5 | High | Planner half: research drifted to generic AWS and Google pages on the Brave claim. | Isolated | Planner sub-question 2 names AWS/Google before any evidence and queries drop the entity anchor (`researcher/planner.py`). The ingest order and the cited source list are fixed in RE-AF (Sub-question coverage and the cited source list). | Run log: scorer kept list (line 32) puts the Brave URLs last. Not re-run: `step-research` output varies run to run. | Triage: Responsible AI chatbots; keep; 2026-10-23 |
| RF6 | High | Verdict is unstable on near-identical evidence: run `unverified`/medium; `dr step-analyze` `mostly-true`/low; analyst replay `true`/high; replay with corrected labels `unverified`/low. Prior committed verdict was `false`. Body also calls AWS's 2025 renewable matching a future "ambition". | Reproduced | Likely model variance plus prompt: the scope question (sync servers on AWS vs all Brave hosting) is left to the model each run and not stated in the body. Inputs differed slightly (step-analyze sees no labels; replays saw the Microsoft file under the colliding id). | Four analyst calls listed in Status; same claim, same source ids. | [Analyst decomposition](#analyst-decomposition-cost-lever). Triage: Performance and cost; keep; 2026-10-23 |
| RF12 | Medium | One stalled LLM call held an ingest slot for the full ~112 s budget and delayed the run about 39 s after the 8-source target was met, then printed `! ingest: Ingest timed out` though nothing was missing. | Isolated | `stop.set()` does not cancel in-flight tasks and `gather` waits for all (`loop/ingest.py:468`, `:483`); the GreenPT and Infomaniak providers pass no timeout to their HTTP clients (`common/models.py:334`, `:362`). | Run log: target reached 01:19:25, timeout logged 01:20:03. | [Pipeline performance & hardening](#pipeline-performance--hardening). Triage: Performance and cost; keep; 2026-10-23 |
| RF14 | Low | Poor slugs: `renewable20energy20and20data20centers20at20aws` (`%20` not decoded), `631793` (forum thread number), generic one-word tails (`transparency`, `sustainability`). | Reproduced | `common/utils.py:23-27`: no `unquote`, last segment only, no fallback for numeric or generic segments; overrides the LLM slug. | `slug_from_url` on the builder.aws and forum urls prints the two slugs above. | [Improve source slug generation](#improve-source-slug-generation). Triage: Simplicity and clarity; keep; 2026-10-23 |
| RF15 | Low | Progress line `failed=3` is 1 timeout plus 2 URLs never tried; the DNS failure (a failed fetch, no longer cited as a source since `3c6d0e5`) counts as fetched. | Isolated | `loop/run.py` (pre-rebuild `orchestrator/pipeline.py:382`) counts every not-ingested URL as failed; no "skipped" category. | Run log line `ingested 8/11 (cached=0, fetched=8, failed=3)` with one timeout warning. | Triage: Simplicity and clarity; keep; 2026-10-23 |
| RF16 | Low | Sidecar `pipeline_run.model` and the terminal line name `DR_MODEL`, which ran no agent; analyst and auditor ran the same model (weak auditor independence); 2 `sources_consulted` entries lack `acquisition`; `tool_outcomes: []`. | Isolated | `orchestrator/cli.py:911`, `:1117`; `orchestrator/persistence.py:475`. | Compare sidecar `models_used` with `pipeline_run.model`. | [model-tier-enforcement_stub.md](plans/deferred/model-tier-enforcement_stub.md) (deferred). Triage: Simplicity and clarity; keep; 2026-10-23 |
| RF17 | Low | URL scorer silently omitted 4 of 113 candidates (11 kept + 98 dropped). | Isolated | No kept + dropped = input check in `researcher/decomposed.py:469-485`. | Run log lines 26 and 32. | Triage: Simplicity and clarity; keep; 2026-10-23 |
| RF18 | Low | arXiv searched 7 queries for a single-product claim; all dropped. | Isolated | `environmental-impact` is in `ACADEMIC_TOPICS` (`common/models.py:126-130`). | Run log lines 19-25. | Triage: Performance and cost; keep; 2026-10-23 |
| RF19 | Low | `2024/new-approach-to-data-center-and-clean-energy-growth` body is wrapped in `---`, so its summary renders as an H2 heading on the source page. | Reproduced | Ingest model output; no body normalization before write. | Astro markdown processor on the file body outputs `<hr>` then `<h2 ...>`. | [Pipeline markdown emitter bugs](#pipeline-markdown-emitter-bugs-2026-05-08). Triage: Simplicity and clarity; keep; 2026-10-23 |
| RF20 | Low | The analyst sees only the ingest model's 1-3 sentence body (plus any data table it kept, since RE-BS (FLI claim sources move to the Summer 2026 index)), never page text, so ingest-model errors (a failed fetch cited as a source, fixed in `3c6d0e5`; key quotes not on the page, fixed in `589a8fc`) flow straight into the verdict. Also: `as_of` uses local date while `ran_at` is UTC, model text carries U+2011/U+00A0/U+202F characters, frontmatter style churn. | Isolated | `analyst/agent.py:302`; `orchestrator/persistence.py:319`. | Analyst request in the run log shows each source as summary, quotes and a short "Full text" paragraph. | [Analyst decomposition](#analyst-decomposition-cost-lever). Triage: Performance and cost; keep; 2026-10-23 |
| RF28 | Medium | The archive lookup reuses an old snapshot whose content predates what the source cites. Found 2026-10-10 in SITE-J (Responsible AI chatbots) S10, outside this run. `dr step-ingest https://apps.apple.com/us/app/earthly-insight/id6746950997 --write` recorded the 2025-12-10 capture, which lacks the 2026 version notes the page cites; `https://greenpt.com/terms` recorded a 2026-03-14 capture of an older page with no terms text. Worked around by asking Save Page Now for a fresh capture, deleting the file and re-running the ingest, which then took the new capture. Fix: when the nearest snapshot is older than some limit (or older than the page's stated update date), save a fresh capture before recording one. | Reproduced | Partly fixed in RE-AI (Archive snapshot correctness), `7b5dd4f`: after a live fetch, a capture older than 90 days or than `published_date` is refreshed by a checked Save Page Now capture. Open: the page's stated update date is not captured anywhere (version notes, "last updated" lines), so a recently updated page with an old `published_date` and a capture under 90 days old keeps that capture; when the refresh save fails or does not replay with 200 the old capture is kept (Q-AI2 in RE-AI), and only a log warning says so: the sidecar's archive record shows `found` with no error. Recording "stale capture kept, refresh failed: <reason>" in the archive record and on `dr wayback-backfill` stderr would make it visible. | [Plan](plans/completed/responsible-ai-chatbots-claims.md) S10 result | Archive lookup after each ingest (`6937118`). Triage: Responsible AI chatbots; keep; 2026-10-23 |

Follow-ups from the code review of the claim-refresh integrity fixes (`669dd71..1cca488`, 2026-10-04, [plan](plans/completed/claim-refresh-integrity-fixes.md)):

| ID | Sev | Issue | Likely cause | Related |
|----|-----|-------|--------------|---------|
| RF21 | Low | When the write-time guard renames a slug (another run wrote the same slug after `_ingest_urls` resolved it), the analyst prompt, `source_overrides` and sidecar keep the old id. Narrow window, needs two concurrent runs. Fix direction: make source ids final before anything downstream uses them (write source files right after ingest, or re-resolve slugs before building coverage and overrides). | `_write_source_files` returns the new id but source dicts were built earlier (`orchestrator/pipeline.py` `research_claim`) | Source id collision fix (`7896a59`). Triage: Simplicity and clarity; keep; 2026-10-23 |
| RF22 | Medium | **Partly done** (1e4988e, 2026-10-07): a model-written `archived_url` is dropped before validation, so it no longer rejects a source. Remaining: `validate_source_file` in the refresh path drops whole sources for a year before 2000 (real older reports). | Validation errors map to `invalid_source`; no repair step (clear the bad field) before rejecting | Failed-fetch fix (`3c6d0e5`), key-quote check (`589a8fc`). Triage: Responsible AI chatbots; keep; 2026-10-23 |
| RF25 | Low | `dr lint`'s level-vs-pool check counts a source as independent only from its file label or a claim override, like the site; the analyst falls back to a label derived from `source_type` when the file has none, so for a legacy source with no `independence` field the two can disagree. | `linter/checks.py` `check_verification_level_pool` vs `orchestrator/persistence.py` `load_source_dict` fallback | Entity's own sources labeled first-party (`ff6a919`). Triage: Simplicity and clarity; keep; 2026-10-23 |

---

## Claim restatement follow-ups (RE-AU (Restate inside the loop))

Goal: turn a weak or tie-broken draft into one the sources on disk can settle, without new research. The restater inside the loop (RE-AU (Restate inside the loop), which absorbed RE-AC (Claim restatement); the `dr claim-restate` command was never built) reads the run's pool plus the whole `research/sources/` pool, ranks restatements by how decisively the existing evidence settles them (either direction), and records them in the draft's audit sidecar; the operator runs a pick with `dr draft --restates <ref> --pick <n>`, or archives the claim with `dr review --archive`. The design is in `docs/plans/completed/claim-restate_superseded.md` and the plan in `docs/plans/completed/pipeline-rebuild.md` § SP3 (Restate inside the loop); this section keeps only the follow-ups.

| Work Item | Plan | Notes |
|-----------|------|-------|
| Follow-ups | | (pre-rebuild name `dr claim-draft`; now `dr draft`: its `--restates <ref> --pick <n>` link is done in RE-AU (Restate inside the loop).) A lint check that a template-backed claim's title matches its criterion text (needed once a criterion's text is edited); bounded web research for candidates marked `needs_new_research` (one `dr step-research` call per candidate, operator-triggered); a title-only change on `dr claim-refresh` (pre-rebuild name; for a published claim its successor is `dr recheck --claim <ref>`, RE-AW (Recheck)) requires a `--correction` at approval (cut from v1); lint rule `restatement-pending` for a proposal older than 30 days with no action (cut from v1). Triage: Responsible AI chatbots; keep; 2026-10-23 |
| Restater asks three times per run | `docs/v1.0.0-roadmap.md` § RE-AU (Restate inside the loop) | On `greenpt:gpt-oss-120b` the C3 (a third of a watt-hour per prompt) and C4 (ten times a web search) restater runs each needed all three requests (field names it invented, then `frame` values outside the list); one more miss gives a `partial` finding with no block. `instructions.md` now names every output field and value, which likely cuts the re-asks; unverified live. The block records no re-ask count. Filed 2026-10-14. Triage: Performance and cost; keep; 2026-10-23 |
| Restatement candidates credit one organization's disclosure to the claim's entity | `docs/v1.0.0-roadmap.md` § RE-AU (Restate inside the loop) | In the live probe, card C3 (a third of a watt-hour per prompt) had a top candidate reading "Generative AI disclosed that its median Gemini Apps text prompt uses 0.24 watt-hours", which is Google's disclosure. The same-entity rule allows a name the original statement uses; the ENTITY paragraph of `pipeline/loop/restater/instructions.md` now says so and forbids crediting one organization's disclosure to another. Unverified live. Filed 2026-10-14. Triage: Responsible AI chatbots; keep; 2026-10-23 |
| Contradictory restatement candidates all expected `true` | `docs/v1.0.0-roadmap.md` § RE-AU (Restate inside the loop) | In the live probe, card C4 (ten times a web search) offered 4 to 5 times, about 30 times and about 60 times a web search, each expected `true`. Part of this is the dropped `contradicting` quotes (fixed: the output models forbid unknown keys); `instructions.md` now says two candidates with different figures for one quantity cannot both expect `true`. No code check yet; unverified live. Filed 2026-10-14. Triage: Responsible AI chatbots; keep; 2026-10-23 |

---

## Unverified-claim sweep findings (2026-10-10)

Found while reading the five `verdict: unverified` claims and their sidecars for the claim restatement design (`docs/plans/completed/claim-restate_superseded.md`, § Pipeline defects found on the way). None is fixed by that plan. Six findings are beta.7 roadmap items: RE-AD (Evaluator grades the claim), RE-AE (Source pool independence: off-entity contamination, the entity exclude rule), RE-AF (Sub-question coverage and the cited source list: the comparative-claim baseline) and RE-AG (Analyst prompt: criterion notes and absence claims). The rows below are what remains.

| Work Item | Plan | Notes |
|-----------|------|-------|
| Viro `verification_level: claimed` should be `self-reported` | (none) | First-party `kind: documentation` is in the pool; see `docs/architecture/source-quality.md`. Content fix at review time. Triage: Responsible AI chatbots; keep; 2026-10-23 |
| Size the narrative-grading effect on published sidecars | (none) | `ecosia-ai/renewable-energy-hosting` shows the Evaluator grading the narrative on a `mixed` analyst verdict, so the effect is not limited to `unverified` claims. A `dr step-audit` sweep that writes nothing (pre-rebuild name; now `dr draft --claim <ref> --rerun evaluator --paid-dry-run`, one claim at a time) of all published claims would show which Evaluator labels change on their next refresh. Triage: Responsible AI chatbots; keep; 2026-10-23 |

---

## Beta.7 fix-run findings (2026-10-10)

Found by the design, cross-review, implementation and review passes of the beta.7 pipeline fixes RE-AD to RE-AJ (commits `c0efbd0` to `1e628f5`). Pending live checks and decisions for these items are in their roadmap sections.

| Work Item | Plan | Notes |
|-----------|------|-------|
| Profile match can claim a namesake's account | (none) | `profile_url_names_entity` (`pipeline/common/source_classification.py`) treats a LinkedIn, X, Facebook, Instagram or YouTube account whose handle equals an entity name as the entity's own. For a one-word name the handle can belong to a namesake: on a Gemini claim, posts from `x.com/gemini` (the Gemini exchange, which `products/gemini` already excludes as `gemini.com`) would be labelled `first-party` with an "Entity match" reason. Social posts are not report kinds, so the level effect is small; the label is wrong. Found in RE-AE (Source pool independence). Triage: Responsible AI chatbots; keep; 2026-10-23 |
| Rationale templates use em dashes | (none) | The `cap_rationale` templates in `docs/architecture/source-quality.md` § Rationale templates contain em dashes, against the project prose rule, and `pipeline/analyst/instructions.md` writes them as `--`; the analyst copies them into claims. The level fit's own template uses a colon. Found in RE-AE (Source pool independence). Triage: Simplicity and clarity; keep; 2026-10-23 |
| Ingest discards successes that finish after the target | (none) | With 2 concurrent workers, an ingest in flight when the target is hit still completes, including its archive save, and `kept = results[:target]` drops it (`_ingest_urls`, `pipeline/orchestrator/pipeline.py`): a paid fetch and ingest call whose result is thrown away. Found in RE-AF (Sub-question coverage and the cited source list). Triage: Performance and cost; keep; 2026-10-23 |
| Uncited fresh sources pay archive and arXiv lookups whose results are discarded | (none) | Each fresh source gets the archive lookup (TimeGate, replay and CDX checks, and a Save Page Now of up to 30s when the capture is older than 90 days, per RE-AI (Archive snapshot correctness)) and the arXiv author lookup in `ingest_one` before the cited filter drops it, so the uncited ones pay archive.org and arXiv calls whose results are discarded, every run. The arXiv lookup must stay before the analyst (it sets the label); the archive lookup could move after the cited filter, but every path that writes sources would need it. Uncited sources are also not remembered within a run, so a repeat fetch is possible for any caller that runs the loop more than once in one process; `dr onboard`, which did, is deleted by RE-AS (One claim path). Found in RE-AF (Sub-question coverage and the cited source list) and the beta.7 final review. Triage: Performance and cost; keep; 2026-10-23 |
| Generic source titles always count as cited | (none) | The cited source list matches titles as whole words, so a generic title ("Renewable Energy", or an entity homepage titled with the entity name) matches most narratives on that topic and keeps the source listed. The error only keeps a source. Found in RE-AF (Sub-question coverage and the cited source list). Triage: Responsible AI chatbots; keep; 2026-10-23 |
| Ingest model edits quotes, so the matcher drops them | (none) | The ingest model sometimes shortens or bracket-edits a key quote, and the quote check (`apply_quote_checks` in `pipeline/ingestor/validation.py`) then removes it as not on the page. On 2026-10-12 the USC Libraries source (`2025/hidden-costs-of-ai-practical-steps-to-reduce-energy-and-water-use`) lost its only image-energy quote ("image generation can demand 2.9 kWh for [thousand queries]... a 1,450-fold difference"; the page says "for the same number"), the fact the Responsible AI page cites it for; the W3C WCAG overview lost two of three quotes the same way. Fix belongs in the ingestor instructions (copy quotes verbatim, no brackets or ellipses) or a retry, not in the source files. Triage: Responsible AI chatbots; keep; 2026-10-23 |
| `validate_source_file` checks have no direct unit tests | (none) | `pipeline/tests/test_ingest_validation.py` covers the quote check (`apply_quote_checks`); the slug, year, URL and `archived_url` checks in `pipeline/ingestor/validation.py` are exercised only through `test_invalid_source_returns_invalid_source`. Triage: Simplicity and clarity; keep; 2026-10-23 |
| Entity affiliation matches a publisher on alias words | (none) | `entity_affiliated` (`pipeline/common/source_classification.py`) matches publisher names on whole words, aliases included. Brave's parent has the alias "Brave", so a first-party "Brave New World Press" page that names Brave Browser stays first-party for the claim. Triage: Responsible AI chatbots; keep; 2026-10-23 |
| Brand label guessed without a public-suffix list | (none) | `_brand_label` (`pipeline/common/source_classification.py`) takes the label left of the last dot, so brand top-level domains get the wrong label (`about.google` gives `about`). Gemini still matches through `gemini.google.com`. Triage: Responsible AI chatbots; keep; 2026-10-23 |
| Host mention matches a longer host | (none) | The host-mention pattern in `source_engages_entity` (`pipeline/common/source_classification.py`) counts `mistral.ai.example.com` as a mention of `mistral.ai`. Triage: Responsible AI chatbots; keep; 2026-10-23 |
| Off-entity rule and providers the claim names | (none) | An independent source that mentions a provider the claim names but not the entity is `unknown` for the claim ("the source does not mention E, and the claim does not name its publisher"). Whether such a source should stay independent is Brandon's call; free claim text gives no reliable provider list. Decision 2026-10-11: such a source stays `unknown` for the claim; the analyst may still cite it for context. Triage: Responsible AI chatbots; keep (operator); 2026-10-23 |
| Archive lookup runs twice on one ingest | (none) | When the ingest model calls `wayback_check` and the live fetch also succeeds, `archive_after_ingest` (`pipeline/ingestor/agent.py`) no longer reuses the model's link, so one source makes two TimeGate requests and up to two replay checks, which adds to archive.org 429 risk. Triage: Performance and cost; keep; 2026-10-23 |
| `dr wayback-backfill` fetches every live page (pre-rebuild name; now `dr recheck --sources`) | (none) | `_live_end` (`pipeline/orchestrator/cli.py`) makes one live GET per source, even when the old link replays 200 with no redirect, so a slow site adds up to about 20 s per source. Fetching only after `check_capture` rejects a captured redirect would avoid it. The live page's end today can also differ from where the ingest's fetch ended; a full fix stores the ingest's final URL in the source file or sidecar. Triage: Performance and cost; keep; 2026-10-23 |
| The CDX server is slow | (none) | Measured 2026-10-10: TimeGate answered in 0.3 to 0.7 s; CDX queries took 7 to 14 s or ran past 30 s (`filter=statuscode:200` with a negative limit was slowest). RE-AI runs CDX only after a TimeGate capture fails its check; any design that puts CDX on the ingest's main path needs its own timeout and budget (`pipeline/common/timeouts.py`). Triage: Performance and cost; keep; 2026-10-23 |
| Self-reported basis rule written twice | (none) | `check_verification_level_pool` (`pipeline/linter/checks.py`) and `fit_verdict_to_written_pool` (`pipeline/loop/fit.py`) each encode when `self-reported` has a first-party basis; a rule change must update both. Triage: Simplicity and clarity; keep; 2026-10-23 |
| Prompt-capture test helper duplicated | (none) | The copy in `pipeline/tests/test_cli.py` (`test_step_audit_sends_claim_title`) is gone: RE-AX (Fold side tools) mined it into `test_rerun_evaluator_grades_the_stored_statement` in `pipeline/tests/test_draft_rerun.py`, which uses `capturing_model` in `pipeline/tests/loop_harness.py`. Still two capture helpers: `_capturing_auditor` in `pipeline/tests/test_instruction_anchors.py` and `capturing_model`. Triage: Simplicity and clarity; keep; 2026-10-23 |
| A note points the analyst to a definition it never receives | (none) | The `excludes-frontier-models` note says "See controlled vocabulary for frontier-scale definition"; the definition is in `docs/architecture/glossary.md` and in no agent prompt. RE-AS (One claim path) copied the note into the criterion's `grading_rule` (`research/templates.yaml`), which both agents now receive, so the pointer reaches the prompts but the definition still does not. Inline the definition in the `grading_rule`; the edit is Brandon's (the `# TODO Brandon` marker). Triage: Responsible AI chatbots; keep; 2026-10-23 |
| Unwrapped key quotes may lower an independence label | (none) | Since `9e8e210` the ingest strips a model-written attribution tail from a key quote, so the tail no longer reaches `source_engages_entity` (`pipeline/common/source_classification.py`). An independent source that named the entity only in such a tail can become `independence: unknown` on re-ingest; about 6 tail quotes exist on disk (2026-10-11). Check those sources when they are next re-ingested. Triage: Responsible AI chatbots; keep; 2026-10-23 |
| Verdict hand-edited after `dr draft --claim <ref> --rerun analyst` goes unrecorded until re-audit | (none) | `dr draft --claim <ref> --rerun analyst` (pre-rebuild name `dr step-analyze --write`) clears the sidecar `audit` block (`24ee5a2`), so a verdict edited by hand afterwards is not caught as an unrecorded override until `dr draft --claim <ref> --rerun evaluator` (pre-rebuild name `dr step-audit --write`) runs. The runbook says to re-audit before approving. Found 2026-10-11. Triage: Responsible AI chatbots; keep; 2026-10-23 |
| An old takeaway survives a verdict change when the analyst writes none | (none) | `_write_claim_file` (`pipeline/orchestrator/persistence.py`) keeps the takeaway on disk whenever the analyst passes none, even when the verdict changed, so a takeaway written for the old verdict can sit under the new badge. The record's verdict still moves forward, so an operator's takeaway then counts as written for the new verdict. Options: drop the takeaway when the verdict changes and the analyst gives none, or keep it and flag it for review. Found by the RE-AK (Published fields survive the pipeline) review, 2026-10-11. Triage: Responsible AI chatbots; keep; 2026-10-23 |
| Live check: Evaluator grades the claim (RE-AD) | `docs/v1.0.0-roadmap.md` § RE-AD | Shelved from beta.7 2026-10-13 by Brandon; the fix shipped checked by unit tests only. Open: `uv run dr draft --claim <ref> --rerun evaluator --paid-dry-run` (paid model calls, writes nothing; pre-rebuild name `dr step-audit --claim <ref> --format json`) on the six claims in the RE-AD before table, record the after values there, then `--rerun evaluator` without `--paid-dry-run` only on claims still drafts (on a published claim it writes a pending draft). Paid model calls; operator runs. Triage: Responsible AI chatbots; keep; 2026-10-23 |

---

## Recheck findings (2026-11-07)

| Item | Detail |
|---|---|
| The analyst's narrative misreads a grade and the tie-breaker misdates a quote | Run `c38c6528` (same claim, 2026-11-07, after the wording moved to "none score above D+"): the analyst wrote that no lab scored above C+ "which is still below the D+ threshold" (C+ is above D+), and the tie-breaker read a 2025 source's "second consecutive edition" as the Summer 2026 edition. The evaluator's `unverified` was the sound reading: no cited source gives Summer 2026 existential-safety grades. The one source that does (`2026/ai-safety-index-summer-2026-fli-lab-grades`, on disk from run `67b7e7a9`) was not among the run's 14 candidates; only the restater found it. Verdict `true` by rule `tiebreaker-matched-analyst`, confidence medium; draft left pending, not approved. The same narrative puts a stray `*` before each citation ("others* (2026/...)"), which fails `markdownlint` MD037 and so blocked every commit while the draft sat in `research/pending/` (the hook lints the whole tree). The pair is parked in `handoff/pending-drafts-2026-11-07/`. Belongs with RE-BM (Tie-broken claims get a matching narrative) as a live example. Triage: Responsible AI chatbots; keep; 2026-11-07 |
| arXiv returned 429 on every search query of a run | `dr recheck --claim subjects/generative-ai/using-generative-ai-harms-cognitive-ability` (2026-11-07, 2026-11-07 run of an `ai-safety` academic topic): all 7 arXiv queries failed, 3 with `429 Unknown Error` from `export.arxiv.org`, 4 with an empty error message; the run went on with web sources only (13/16 ingested, analyst and evaluator agreed true/high). The tool throttles at one request per 3 s (`researcher/tools/arxiv.py:27`) and has no retry or backoff on 429, so one throttled minute drops arXiv for the whole run; the preceding FLI recheck's arXiv author lookups may have used up the allowance. Fix: retry 429 with backoff, and log the raw status when the message is empty. Triage: Performance and cost; keep; 2026-11-07 |
| First-party treadlightly.ai sources labeled `independent` or `unknown` | `research/sources/2026/about-treadlightly-ai.md` has `independence: independent` and `2026/treadlightlyai-think-for-yourself-prompt-light` has `unknown`; both are pages on treadlightly.ai, the parent's own site, so `first-party` is the only right value (the other four stored treadlightly.ai sources have it). Seen while adding the `own-site-source` lint check (RE-BR), which stops at `dangerousrobot.org` because these first-party sources are legitimate for TreadLightly AI claims. Fix: a lint warning when a source's `url` host is treadlightly.ai and `independence` is not `first-party`, or a researcher rule that pins the value for that host. Triage: Responsible AI chatbots; keep; 2026-11-07 |
| The recheck read a grade ceiling as a grade that was given | `dr recheck --claim subjects/ai-model-producers/ai-producers-existential-score` (2026-11-17, Brandon's paid RE-BR (Recheck ingest fixes) rerun): verdict `true` to `false`, confidence high, analyst and Evaluator agreed. Both read "no company exceeds C-" (aidb.digital, andrew.ooo) as some company scoring C-. FLI's own page (https://futureoflife.org/ai-safety-index-summer-2026/, Domains Breakdown table) gives Existential Safety D+ to Anthropic and OpenAI, D to Google DeepMind, F to the other six, so the sentence is true. The stored FLI source (`2026/ai-safety-index-summer-2026`) holds only a summary, without the grade table, and one stored blog (`2026/ai-safety-index-summer-2026-fli-lab-grades`, "no lab scoring above D+") was consulted but not cited. Also seen: `takeaway` empty again, and a garbled URL entry in the sidecar's research candidates. For RE-BR: no dangerousrobot.org source (pass); the arXiv page and the FLI 2025 PDF were scored below 3 and never fetched, so both ingest checks are inconclusive. Draft deleted (Brandon, 2026-11-17). Triage: Responsible AI chatbots; in RE-BS; 2026-11-17 |

## First research-content queue findings (2026-11-08)

Found in the nine `dr draft` runs of the first queue in [`research-content.md`](research-content.md) (drafts in 938ceb4). Content outcomes are in that doc; these rows are pipeline behavior.
`dr draft --claim <ref> --criterion <new-slug>` ran live for the first time on the rank 3 draft (slug `ai-producers-signed-extinction-risk-statement`, 2026-11-08), so the "Criterion attach never ran live" row above is gone.

| Item | Detail |
|---|---|
| Tie-broken verdict with a narrative that argues the other verdict | Rank 1 (renewable certificates): analyst `mixed`, Evaluator `mostly-true`, tie-breaker `mostly-true`; the claim file says `mostly-true` while its narrative ends "the claim is **mixed**". The defect RE-BM (Tie-broken claims get a matching narrative) covers. Triage: Simplicity and clarity; in RE-BM; 2026-11-08 |
| A three-way split settles on `unverified` with `confidence: high` | Rank 8 (courts and AI-invented citations): analyst `mixed`, Evaluator `mostly-false`, tie-breaker `unverified`; the file carries `unverified` with `confidence: high`. The scale makes confidence independent of the verdict, but "high confidence that no source engages the claim" reads as a contradiction on the page; check how the split path picks confidence. Triage: Simplicity and clarity; keep; 2026-11-08 |
| Top restatement candidate is an exact, fast-moving count | Rank 8's restater ranked first "Generative AI was cited in 1,598 court proceedings worldwide that were submitted to courts by June 2026": one article's exact tally of a number that grows daily, which `research-content.md` P4 (durable over moving facts) rules out; a floor ("more than a thousand") would have been durable. Fix candidate: a restater rule preferring floors and ranges over exact counts of growing tallies. Triage: Simplicity and clarity; keep; 2026-11-08 |
| The researcher's queries missed the direct source for two claims | Rank 8: the run's own 2026 source quotes a running tally (1,598 proceedings documented by June 2026) but no query asked that tally for its 2025 count, so the sentence's "over a hundred by 2025" went `unverified` (`quantifier-unsupported`). Rank 1: the run found Google's hour-by-hour commitment and a state attorneys-general letter about certificates, but no source explaining how a "100% renewable" figure is counted, so the annual-matching clause stayed unsupported and the verdict landed at `confidence: low`. Both are query-decomposition gaps, not missing evidence. The rank 8 floor rerun (2026-11-09) found three tallies (1,598; 2,217; over 1,400) in secondary articles but never the tracker they quote, and its narrative says no such tracker was identified. Triage: Simplicity and clarity; keep; 2026-11-08 |
| The analyst graded a consumer default from an enterprise privacy page | Rank 10 (four producers' training defaults, 2026-11-09): the researcher fetched OpenAI's Enterprise Privacy page and the analyst took its "we do not train on your data by default" as the consumer default, so the narrative says OpenAI does not train by default while the ChatGPT criterion draft of 2026-11-08 found the consumer default on. The same run read Anthropic's 2025-08-28 consumer-terms post ("giving users the choice") as opt-in without checking the toggle's preset, and the ingestor dated that post 2024-11-01, filing it under `sources/2024/`. Repeated on the 2026-11-09 rerun without the Meta clause: the same enterprise page decided a `false` verdict while Google, Anthropic and Meta verified, and that run's `takeaway` came out empty. A consumer-default question needs a consumer-plan source; the analyst instructions could require the source to name the plan it describes. Triage: Simplicity and clarity; propose schedule; 2026-11-09 |
| `--source` seeds are not consulted by a new draft run | A page stored with `dr draft --source URL` is reused only by `--rerun` (the claim's listed sources) and by the restater's pool; a fresh `dr draft --subject` run researches from scratch, so the two seeds stored for the 2026-11-09 rank 10 rerun (an explainer of ChatGPT's training toggle, TechCrunch on Anthropic's 2025 change) never reached it. The 2026-11-08 seeding decision assumes a starting point the loop does not offer; a `--seed URL` option that puts the stored source in the run's candidate set would close it. Triage: Simplicity and clarity; propose schedule; 2026-11-09 |
| A new draft's narrative denies evidence that is already on disk | Rank 1, third sentence (2026-11-21, "US data centers can claim "100% renewable" by holding renewable energy certificates while their sites draw ordinary grid power", `true`, high): the narrative ends "No source was found documenting any retractions, regulatory actions, or lawsuits that challenge the legitimacy of REC-based 100% renewable claims". Two runs the same day had stored the 2025 state attorneys general letter on exactly that challenge (`research/sources/2025/2025-09-2420ag20letter20to20tech20companies20on20recmopdf.md` and the Trellis article about it). A fresh run reads no stored source, so its counter-evidence search started from nothing and the analyst reported the miss as an absence. Same cause as the `--source` seeds row above. Fix candidates: put stored sources for the same entity in a new run's candidate set, or bar the analyst from stating an absence the run's queries cannot establish. Triage: Simplicity and clarity; propose schedule; 2026-11-21 |
| The source writer leaves two Markdown lint errors that block every commit | The same run (2026-11-21) wrote two source files that fail `markdownlint-cli2`, and the pre-commit hook lints untracked files too, so no commit on `main` passed until both were fixed by hand: a paragraph ending in a trailing space (MD009, `research/sources/2024/equinix-green-power-report-arrow-ecs-ukpdf.md`) and a list with no blank line before it (MD032, `research/sources/2026/report.md`). The writer already puts blank lines around headings and fenced tables (c6ac1bd); it needs the same for lists, and a strip of trailing spaces on each line. Triage: Simplicity and clarity; propose schedule; 2026-11-21 |
| The analyst reversed what a cited letter says | Rank 1, published claim (`subjects/us-data-centers/us-data-centers-can-claim-100-renewable-using-renewable-energy-certificates-while-their-sites-draw-ordinary-grid-power`, run 2026-11-21, `true`, high): the narrative said the state attorneys general letter shows the practice is "legally permissible under current accounting rules". The letter's only stored quote says the claims "appear deceptive". The Evaluator agreed with the verdict and did not flag the sentence. The verdict held, so the narrative and takeaway were corrected by hand before sign-off (406cc47). Fix candidate: the analyst instructions forbid describing a source's position beyond what its quotes state. Triage: Simplicity and clarity; keep; 2026-11-22 |
| A cited source has none of its quotes on the page | Same claim: `2026/how-data-centers-pay-for-renewable-energy` is cited, but all 4 of its key quotes are "not found in the fetched page text". The verdict did not depend on it (Data Center Knowledge, EPA and the attorneys general letter carry it), so the source stayed cited. Fix candidate: warn in `dr review` when a cited source has no found quote, or drop it from `sources:`. Triage: Simplicity and clarity; keep; 2026-11-22 |

---

## Validate and restate process review (2026-11-21)

Found by two independent read-only reviews (one Opus agent, one Fable agent) of the claim path and the restater, traced through the two 2026-11-21 runs on "100% renewable" claims: the year-matching claim (`subjects/us-data-centers/data-centers-100-renewable-claims-mean-certificates-matched-to-a-years-use-not-renewable-power-hour-by-hour`, run `e9c34650`, `unverified`) and the certificate-purchase claim (`subjects/us-data-centers/us-data-centers-100-renewable-claims-are-based-on-the-purchase-of-renewable-energy-certificates-recs`, run `8b4fc922`, `mixed`). "Checked" means the main session read the code or record after the reviews; "reported" means only the reviews say so. Both drafts are uncommitted. Five findings are beta.12 roadmap items: RE-BY (Graders read every ingested source), RE-BZ (Same-side verdict splits settle in code), RE-CA (Restater ranks by fidelity) and RE-CB (URL scorer returns candidate numbers). The rows below are what remains.

| Item | Detail |
|---|---|
| The graders do not share one meaning of `unverified` | Reported. The analyst instructions use "fail to engage ... at all"; the Evaluator and tie-breaker instructions use "no source directly engages the claim's central assertion". The scale (`pipeline/common/verdict-scale.md`) has no verdict for a two-part claim with one part backed and one part unaddressed, which is how the year-matching claim drew `true` and `unverified` from the same model on the same sources. Fix: one rule in the shared scale, and a rule for the part-backed case. Needs paid runs to validate. Triage: Responsible AI chatbots; keep; 2026-11-21 |
| The restater's `quote_verified` checks stored text, not the page | Reported. `pipeline/loop/restate.py` matches a candidate's quote against the stored title, summary, key quotes and body, which the ingest model wrote; a one-word fragment plus an ellipsis passes. In the year-matching sidecar the IBM source failed all 5 page checks, yet the restater's IBM quotes are marked verified, from a table the ingest model built. The decisiveness cap then almost never applies. Fix: check against page-checked passages, require two or more words in every fragment, or rename the field. Triage: Responsible AI chatbots; keep; 2026-11-21 |
| A picked restatement carries only its sentence, and its forecast is never compared | Reported. `dr draft --restates <ref> --pick <n>` passes the candidate text; the new run researches from scratch. The certificate-purchase run consulted 2 of the candidate's 4 supporting sources; forecast `true` (high), result `mixed` (medium). The other pick on disk forecast `true` (high) and got `true` (low). Neither sidecar records forecast against result. Fix: put the candidate's supporting sources in the new run's candidate set and record both values. Related: the row "`--source` seeds are not consulted by a new draft run". Triage: Responsible AI chatbots; keep; 2026-11-21 |
| Tables and bodies the ingest model writes are not checked against the page | Reported; adds to RF20 (the analyst sees only the ingest model's short body). Only key quotes are checked. The certificate-purchase claim's one counter-example (Switch's Citadel owns solar and wind farms) is a cell of a table the ingest model built from a listicle; no page-checked quote backs it, and it decided `mixed`. Fix: drop table cells not found on the page, and send graders the stored page passages of found quotes. Triage: Responsible AI chatbots; keep; 2026-11-21 |
| The sub-question coverage check matches exact words | Reported. `pipeline/loop/coverage.py` marks a source as addressing a sub-question only on an exact word match. In the certificate-purchase run the attorneys-general letter says "misusing" and the counter-evidence sub-question says "misuse", so the analyst was told no source addressed it; the narrative says so and the letter is left off the claim. Fix: match on word stems, or stop passing "no source addresses" to the analyst from this check. Triage: Responsible AI chatbots; keep; 2026-11-21 |
| The Evaluator and tie-breaker are told to cap confidence on labels they are not shown | Reported. Their instructions require a confidence cap from source independence; their prompt (`pipeline/auditor/bundle.py`) carries no independence or kind. Fix: pass the labels, or delete the paragraph. Triage: Simplicity and clarity; keep; 2026-11-21 |
| The rewriter leaves `seo_title` asserting the replaced verdict | Reported. The year-matching claim carries `seo_title: Data centers' 100% renewable = annual RECs` on an `unverified` verdict. Fix: the rewriter also rewrites `seo_title`. Related: the `seo_title` cause in the row "Claim text defects from the beta.10 copy review". Triage: Simplicity and clarity; keep; 2026-11-21 |
| Simplification candidates from the review | Reported; each needs its own check before removal. (1) The restater's `frame`, `expected_confidence`, `verification_level_estimate` and `why_unverified` fields: display only, wrong in both example blocks, and a cause of re-asks (row "Restater asks three times per run"). (2) The `needs_review` reason "2+ evidence gaps": fires in 13 of 26 sidecars for a list the Evaluator is told to write. (3) About 60 lines of `pipeline/analyst/instructions.md` that look unused (entity identification, title rules, vocabulary rule); `pipeline/tests/test_instruction_anchors.py` may pin phrases. (4) A restatement run gets a restatement block of its own, one more model call the "top candidate once" rule never uses. (5) The `[cited]`, `[consulted]` and `[archive]` pool markers: defined in the restater instructions with no rule that uses them. Triage: Simplicity and clarity; keep; 2026-11-21 |

---

## Pipeline rebuild close findings (2026-10-15)

Found by the Phase 4 close reviews of the pipeline rebuild (`docs/plans/completed/pipeline-rebuild.md`; RE-AR (One loop, one writer) to RE-AZ (Findings replay) and RE-BA (Source pool rules)) and left unfixed in the close fixes (`8f427c4`).

| Work Item | Plan | Notes |
|-----------|------|-------|
| A long ad hoc sentence fails at the write after the paid run | (none) | An ad hoc claim is named `slugify(statement).md` and `slugify` never truncates. `dr draft` checks no name length before the loop, so a sentence whose slug is about 245 characters or more runs the whole paid loop and then fails at the write (255-byte file name limit): around 250 characters the claim is written without its `.audit.yaml` sidecar, around 260 no claim is written, and either way the subject record and four fresh source files stay behind. The resulting `half-claim` finding is replayable, and every `dr findings --replay` repeats the paid run and fails the same way. Fix: in `dr draft` (`pipeline/orchestrator/cli.py`, beside the `planned.exists()` check, before the API key checks) refuse with a usage error when `len((slug + '.audit.yaml').encode()) > 255`, naming the limit; apply the same check to `--restates` candidates; do not cap `slugify` itself (it also builds source slugs). A separate guard in `replay_target` (`pipeline/orchestrator/replay.py`) can land on its own. Triage: Performance and cost; keep; 2026-10-23 |
| A forced draft onto an unparseable published claim runs the paid loop first | (none) | The pre-loop refusal of `--force` onto a published or archived claim reads the status through `_live_status`, which returns nothing for a file it cannot parse, so `dr draft --force` onto an unparseable published claim runs the full paid loop; `write_claim_run` (`pipeline/orchestrator/persistence.py`) then persists the cited sources and only afterwards refuses the claim, leaving fresh source files and a `half-claim` finding. The claim bytes stay unchanged, so RE-AK (Published fields survive the pipeline) holds. Fix: in `dr draft` (`pipeline/orchestrator/cli.py`), parse the existing claim's frontmatter before the loop and exit with a usage error on a parse error; or parse it in `write_claim_run` before `persist_sources`. Triage: Performance and cost; keep; 2026-10-23 |
| The stale-recheck lint check never fires on pipeline-written claims | (none) | The writer stores `next_recheck_due` quoted (`'2026-12-13'`), the parser keeps it a string, and `check_stale_recheck` (`pipeline/linter/checks.py`) flags only a date value, so a past due date on any pipeline-written claim is never reported. `dr recheck --due` still selects due claims (`due_claims` parses strings). Fix: accept a string and parse it with `datetime.date.fromisoformat`, as `_as_date` in `pipeline/orchestrator/recheck.py` does; `check_future_as_of` has the same gap for `as_of`. Triage: Simplicity and clarity; keep; 2026-10-23 |
| Claim pages will show the raw key `restater` in the agent list | (none) | The restater adds `restater` to `pipeline_run.agents` whenever it writes a restatement block, and `AGENT_LABELS` in `src/pages/research/claims/[...slug].astro` has no entry for it, so the page falls back to the raw key. Drafts are not built in production, so nothing shows today; approval leaves `pipeline_run.agents` alone, so the C3 card draft (a third of a watt-hour per prompt) would read "..., Tie-breaker, restater" once published. Fix: add `restater: "Restater"` to `AGENT_LABELS`. Triage: Responsible AI chatbots; keep; 2026-10-23 |
| `dr findings --help` replay example always fails | (none) | The help example `dr findings --replay --finding 6f3f9e88` resolves forward to the newest finding of its chain, `30e54a38`, which records `max_sources: 3` and cannot pass ingest; the `--finding` option help says "replay this finding only", but the newest finding of the chain is replayed. Fix: use a made-up id in the example and say the chain's newest finding is replayed (`findings` in `pipeline/orchestrator/cli.py`). Triage: Simplicity and clarity; keep; 2026-10-23 |
| Runbook replay step 4 misses two cases | (none) | `docs/runbook.md` § Replaying findings after a pipeline change, step 4: it does not say that a forced re-draft at a new path (`claim_ref: null`) is never replayable (close it by hand or rerun with `dr draft --claim <ref> --force`), and "a missing claim file" applies only to an abandoned `dr draft --claim` or `dr recheck` finding, since a `half-claim` finding with a missing file is replayed. Fix: add both clauses. Triage: Simplicity and clarity; keep; 2026-10-23 |
| Replay copies `dr draft` logic with no parity test | (none) | `pipeline/orchestrator/replay.py` repeats parts of `draft` in `pipeline/orchestrator/cli.py`: `_check_criterion`, the subject entity block (the minimal subject record is built in both files), and `_write_draft`. A change to one is not caught in the other. Fix: share one helper with `dr draft`; a parity test in a new test file can land first without touching either file. Triage: Simplicity and clarity; keep; 2026-10-23 |
| A replay whose findings update fails leaves its finding open | (none) | Since `8f427c4` an `OSError` while linking or closing findings fails that one replay, not the batch. But a replay that wrote its draft and then failed the findings update prints `<run_id>: failed (findings not updated: ...)` and leaves the finding open; a later replay refuses (the claim file exists) or skips it, so the operator closes it by hand. Possible fix: have `dr findings` show such a finding with the hint to close it by hand. Triage: Simplicity and clarity; keep; 2026-10-23 |
| An exception between loop steps reaches the operator as a traceback | (none) | `settle_verdict`, the cited-source filter and the URL index build run outside the loop's step driver (`pipeline/loop/run.py`), and `dr draft` calls `asyncio.run(run(spec, config))` with no guard (`pipeline/orchestrator/cli.py`), so an unexpected exception there prints a traceback and records no finding (the write block after it does record a `half-claim`). Fix: a loop-level guard that turns an unexpected exception into a `run_failed` finding. Triage: Simplicity and clarity; keep; 2026-10-23 |
| `dr findings` half-claims list includes hand-written claims | (none) | `half_claims` (`pipeline/orchestrator/persistence.py`) lists every claim without a sidecar, with no check that the pipeline wrote it, so a hand-written claim would be reported as a half-claim. None exist on disk today. Fix: list only claims the pipeline wrote (for example, ones a `half-claim` finding names). Triage: Simplicity and clarity; keep; 2026-10-23 |
| Pending-location and recheck-key tests read config text only | (none) | Two tests in `pipeline/tests/test_recheck.py` (the site ignores `research/pending/`; the sidecar recheck keys are declared in the schema) match text in `src/content.config.ts`, not a build. The build with a writer-made recheck block and a bad-value control was run by hand during RE-AW (Recheck), not committed. Fix: a build-level fixture test. Triage: Simplicity and clarity; keep; 2026-10-23 |
| Source pool rules never fired live | `docs/v1.0.0-roadmap.md` § RE-BA (Source pool rules) | The RE-BA (Source pool rules) live probe did not trigger the level fit, the newswire rule or the cached-source ingest target; unit tests carry them. Fix: one paid probe on a thin source pool that triggers all three. Paid model calls; operator runs. Triage: Responsible AI chatbots; keep; 2026-10-23 |
| A live edit is lost when a stopped recheck is rerun before promotion | (none) | A recheck that moved its pending claim and stopped before its sidecar (`_stage_pending`, `pipeline/orchestrator/persistence.py`) is rerun with `dr recheck --claim` (the `dr findings` advice); the rerun starts from that pending claim with no sidecar, so the new pair has no `seeded_live` and promotion keeps the pending values over an edit made on the live claim in between. Pinned by `test_a_live_edit_is_lost_when_a_recheck_stopped_between_its_moves_is_rerun_before_promotion` (`pipeline/tests/test_recheck.py`). Fix options: seed again from the live pair when the pending claim has no sidecar (a review edit on that orphaned claim is then dropped), or move the sidecar before the claim. Triage: Simplicity and clarity; keep; 2026-10-23 |
| An operator takeaway is lost after an analyst rerun stopped before its record write | (none) | `write_analyst_rerun` writes the claim through `_write_claim_file`, which writes the claim and then the sidecar `analyst_record` (`_store_analyst_record`, `pipeline/orchestrator/persistence.py`). A stop between the two leaves the new verdict on the claim and the old one in the record; a takeaway the operator then writes for the new verdict is replaced by the next analyst rerun that agrees. Same write order before the pipeline rebuild. Pinned by `test_an_operator_takeaway_is_lost_when_an_analyst_rerun_stopped_between_its_claim_and_record_writes` (`pipeline/tests/test_draft_rerun.py`). Fix: record the analyst's proposal with a marker before the claim write, as `--rerun evaluator` does with `rewritten_from`. Triage: Simplicity and clarity; keep; 2026-10-23 |
| A `.merge` copy can be left in `research/pending/` | (none) | Promotion writes the merged pending claim as a sibling `<claim>.md.<token>.merge` copy and moves it into place (`_merge_live_operator_fields`, `pipeline/orchestrator/persistence.py`). A copy is cleaned on success and on a retry after one stop, but two cases leave it: an `--approve` stopped at the seed-record write whose retry stops again at the record strip or the copy unlink (the third `--approve` finds no pending claim and does a plain approval), and deleting the pending draft with the review queue `d` key after a stop that left a copy (`_delete_files` removes only the claim and sidecar; reasoned, not run). The copy shows as untracked in `git status` and the empty pending folder stays; `dr lint`, `dr review` and the site loader ignore it, and the next promotion of that claim removes it. Fix: clean `*.merge` copies in the plain-approval path and in `_delete_files`, or git-ignore them. Triage: Simplicity and clarity; keep; 2026-10-23 |

---

## Decouple subject from entity model

Goal: Today subjects resolve to entity files under `research/entities/subjects/`. Decide whether non-entity subjects get a lighter-weight record (e.g., `research/subjects/<slug>.md` with minimal frontmatter) or whether the entity collection grows a `kind: subject` variant. Either way, researcher/analyst/auditor must stop assuming the subject has a website, parent_company, or other entity-shaped fields. Subjects can be abstract or natural-world topics — e.g., *love*, *hurricanes* — not just a company, product, or industry sector.

| Work Item | Notes |
|-----------|-------|
| Lighter-weight subject record | Decide between `research/subjects/<slug>.md` with minimal frontmatter or an entity-collection `kind: subject` variant. Triage: none; keep; 2026-10-23 |
| Update agent instructions for non-entity subjects | Researcher: don't try to find an "official" source for a subject like "love"; lean on encyclopedic/scholarly sources. Analyst: entity-stance reasoning collapses when the subject isn't an actor; verdict logic must handle subject-as-topic framing. Auditor: independence/COI heuristics keyed on the subject being an entity need a fallback path. Triage: none; keep; 2026-10-23 |

---

## Improve source slug generation

Goal: Produce more readable, stable, less collision-prone slugs for source files. Today the URL-derived slug feature (shipped 2026-05-03) prevents *new* duplicates but still emits awkward names (e.g., `full.md`, `pmc12036037.md`, `lee2025aicriticalthinkingsurveypdf.md`).

Correction (2026-10-04): it does not prevent collisions between different URLs with the same path tail, and a collision makes a claim cite the wrong file (fixed in `7896a59`). Undecoded `%20` and forum thread ids are further failure modes (RF14 in [claim-refresh review findings](#claim-refresh-review-findings-2026-10-04)).

| Work Item | Notes |
|-----------|-------|
| Audit current slug derivation logic | Locate the slug builder in the ingestor and catalog the failure modes: bare path tails (`/full` → `full.md`), opaque IDs (`pmc12036037`), squashed/unhyphenated PDF filenames (`lee2025aicriticalthinkingsurveypdf`). Triage: Simplicity and clarity; keep; 2026-10-23 |
| Prefer `<title>` or OG title over URL path | When the page yields a meaningful title, slugify *that* (truncated to ~6-8 words). Fall back to URL path tail only when title extraction fails. Triage: Simplicity and clarity; keep; 2026-10-23 |
| Add domain prefix for generic path tails | When the URL tail is a stop-word-ish slug (`full`, `index`, `article`, `default`, `home`) or shorter than N chars, prefix with a short host token (e.g., `nature-full`, `pmc-12036037`). Triage: Simplicity and clarity; keep; 2026-10-23 |
| Re-segment squashed PDF filenames | Detect `…YYYYsomethinglongstring` patterns and either insert hyphens at obvious boundaries or fall back to title-based slugs for PDFs. Triage: Simplicity and clarity; keep; 2026-10-23 |
| Backfill rename pass (optional) | One-shot script to rename existing badly-named sources and update claim `sources:` references. Lower priority; new ingests benefit immediately from the fix. Triage: Simplicity and clarity; keep; 2026-10-23

---

## Local source-search prefilter (analysis only)

Goal: Decide whether the researcher should search the local source corpus *before* (or alongside) external searches. The intuition is that as the corpus grows, an existing source already covers a new sub-question often enough to justify the lookup cost — but de-dup on ingest already prevents repeated work, so the marginal value may be small.

| Work Item | Notes |
|-----------|-------|
| Quantify the opportunity | Sample N recent claim runs and count how many fetched sources turned out to overlap (post-dedup canonical URL or near-duplicate content) with sources already in the corpus. If overlap is rare, the feature isn't worth building. Triage: Performance and cost; keep; 2026-10-23 |
| Compare against dedup coverage | Dedup catches identical URLs after fetch. A local prefilter would catch them *before* fetch — savings = (avoided fetches × ingest cost). Estimate per-run savings vs. corpus-search latency added to every researcher call. Triage: Performance and cost; keep; 2026-10-23 |
| Sketch retrieval shape if it pencils out | Options: (a) keyword/title BM25 over `research/sources/**/*.md`, (b) embedding index, (c) tag/topic facet match. Each has different freshness + accuracy tradeoffs. Document, don't build, until the value analysis lands. Triage: Performance and cost; keep; 2026-10-23 |
| Decision artifact | A short memo in `docs/plans/drafts/` with the numbers and a build/skip recommendation. No implementation work is on the table until that exists. Triage: Performance and cost; keep; 2026-10-23

---

## Curated list of exceptional sources/sites

Goal: Maintain a hand-curated allowlist (or "trusted set") of sources and sites known to be high-signal, primary, or otherwise exceptional — usable by researcher prompts as preferred starting points, by the auditor as a quality signal, and by readers as a transparency artifact.

Related: [`source-quality-followups.md`](plans/deferred/source-quality-followups.md) (deferred) tracks the same idea from the source-quality side ("Curated allowlist of independent AI research orgs"); reconcile when picked up.

| Work Item | Notes |
|-----------|-------|
| Define schema and storage | A YAML file (e.g., `research/exceptional-sources.yaml`) listing entries with `url`, `domain`, `name`, `kind` (primary/scholarly/regulator/etc), `why_exceptional`, optional `topics`. Decide whether entries are *sites* (domain-level), *sources* (URL-level), or both. Triage: none; keep; 2026-10-23 |
| Seed the list | First pass: regulators/standards bodies (NIST, FTC, UNESCO), academic indexes (arXiv, PubMed Central), credible reporters/labs (FMTI, AI Lab Watch, Epoch AI), and any others surfaced during current research. Triage: none; keep; 2026-10-23 |
| Wire into researcher prompts | Pass the curated list (or topic-filtered subset) into the researcher as a "prefer these when relevant" hint, not a hard filter. Triage: none; keep; 2026-10-23 |
| Wire into auditor / source-trust signal | Use membership as one input to source independence/trust scoring. Avoid making it the sole signal — curated lists go stale. Triage: none; keep; 2026-10-23 |
| Surface to readers (later) | A `/sources/exceptional` or `/about/sources` page renders the list with the `why_exceptional` rationale, making the editorial choice visible. Lower priority than backend wiring. Triage: none; keep; 2026-10-23

---

## SEO post-restructure follow-ups

Follow-ups to [`plans/completed/seo-post-restructure.md`](plans/completed/seo-post-restructure.md) and the 2026-04-29 SEO pass. Rows run in order: do now, then gated, then low priority. Run evidence goes in `seo-runs/` (git-ignored, so it stays in the operator's checkout); the 2026-05-11 URL inspection baseline is `seo-runs/urlinspect-2026-05-11/`.

| Work Item | Notes |
|-----------|-------|
| One-time GSC check | Do now (operator, no code, no gate): steps N1 to N3 in the "Do now" table of [`seo-external.md`](plans/seo-external.md). N1 runs `scripts/seo/inspect-urls.sh` into `seo-runs/urlinspect-YYYY-MM-DD/`; N2 inspects by hand the pages the script lacks (also add the two subject claim pages from the row above, and `/corrections`, `/privacy`, `/people/brandon-f`); N3 records the GSC Pages report's four counts once in `seo-runs/coverage-YYYY-MM-DD.json` (one capture; the four-week weekly watch after the 2026-05-11 redirects is past). Read against the baseline: whether `/claims` and `/companies` now point Google at `/research/...`; whether `/research/*` and `/resources/*` have left "URL is unknown to Google"; which form, with or without a trailing slash, Google picks as canonical (feeds SITE-Z (Trailing-slash URLs)). If legacy URLs are still "Indexed", check the Cloudflare rule (`dr_redirects_rule`) against `scripts/seo/redirects.json`. Triage: Refocus foundation; keep; 2026-10-23 |
| Request Indexing pass | Do after "One-time GSC check": step N4 in [`seo-external.md`](plans/seo-external.md), for pages the check shows as not indexed, in the order in `docs/seo-and-cloudflare-playbook.md` § "Force initial indexing of key pages" (`/resources/responsible-ai/` first); `scripts/seo/request-indexing-queue.txt` holds that list in the same order, in the slash form. Do it once the release carrying SITE-Z (Trailing-slash URLs) is deployed, so requests name the URL form the server answers with. About 10 requests a day. Evidence: the dated URL list in the N2 note (`seo-runs/urlinspect-YYYY-MM-DD/manual.md`). Triage: Refocus foundation; keep; 2026-10-23 |
| Wide default share image | Do now once an image exists (then a one-line code change). The default `ogImage` is `dr-logo-light-bg.png`, a 512×512 square (`src/layouts/Base.astro`, `e6494e0`), sent with `twitter:card` `summary_large_image`. Posts and petitions with an `image` use a 1200px-wide JPEG of it (`src/lib/share-image.ts`, SITE-T (Post share image), `413046b`); its height follows the source image. Open: a 1200×630 default for every other page (home, `/research/*`, `/resources/*`), set as the `Base.astro` default and checked against the site's logo and color use (`docs/architecture/site.md`). Evidence: opengraph.xyz or metatags.io previews of `/` and `/resources/responsible-ai`, saved to `seo-runs/`. Triage: Refocus foundation; keep; 2026-10-23 |
| End the pre-release noindex policy | Gated: after 1.0.0; the operator decides the trigger. `INDEX_ALPHA_DETAIL_PAGES = false` in `src/lib/seo.ts` keeps claim, source and entity pages noindexed until then. Before the flip: SITE-Y (Subject claim noindex) and SITE-Z (Trailing-slash URLs) are done, and decide whether archived claim pages are indexed (S14 in [`responsible-ai-chatbots-claims.md`](plans/completed/responsible-ai-chatbots-claims.md) § Indexing). At the flip: set the flag to `true`, rebuild and redeploy, follow `docs/seo-and-cloudflare-playbook.md` § "When the pre-release noindex period ends", run the [`seo-external.md`](plans/seo-external.md) validation milestone and resubmit the sitemap. Triage: Refocus foundation; keep (operator); 2026-10-23 |
| SearchAction does nothing | Low priority. The homepage WebSite JSON-LD (`src/pages/index.astro`) declares a `SearchAction` at `/research/claims/?q={search_term_string}`, but `src/components/FilterBar.astro` filters only on typing in its search box and ignores `?q=` in the URL. Either read `?q=` on load (also gives readers shareable search links) or remove the `potentialAction` block. Triage: Refocus foundation; keep; 2026-10-23 |

---

## Glossary of terms

Goal: Maintain a glossary covering AI, AI safety, data-center environmental technology, energy use, and energy-market terminology. The matrix and claim pages already lean on terms like RECs, PUE, additionality, and PPAs without defining them — a reader-facing glossary lets the rest of the site link to plain-language explanations instead of inlining them.

Initial tracking doc: [`reader-glossary.md`](reader-glossary.md) (working draft; not yet wired into the site).

| Work Item | Notes |
|-----------|-------|
| Grow the term list | Seed entries as they come up in research and matrix work. Group loosely by domain (AI / AI-safety / data-center / energy / energy-markets) once there are enough to justify it. Keep each definition short and source-backed where possible. Triage: Responsible AI chatbots; keep; 2026-10-23 |
| Decide reader-facing surface | Options: (a) standalone `/glossary` page, (b) per-term anchors that other pages link to, (c) tooltip/popover on first use. Pick once there are ~15+ terms. Triage: Responsible AI chatbots; keep; 2026-10-23 |
| Wire into matrix and claim pages | Replace inline parentheticals ("RECs", "PUE 1.06") with links to the glossary entry once the surface exists. Triage: Responsible AI chatbots; keep; 2026-10-23 |

---

## Petition Worker follow-ups

Deferred from the 2026-10-04 build review of `workers/api/` ([petition-signatures.md](plans/completed/petition-signatures.md), [architecture/petitions.md](architecture/petitions.md)). None block launch.

| Work Item | Notes |
|-----------|-------|
| Deploy the Worker from GitHub Actions | Today `wrangler deploy` is manual (runbook "Petitions"). Needs a Cloudflare API token as a repo secret. Triage: none; keep; 2026-10-23 |
| Cheaper public count reads if traffic grows | `GET /petitions/{slug}` is `no-store` (one D1 batch per page view). Options: `no-cache` plus an ETag (count plus newest `confirmed_at`), or Workers Cache API with a short TTL purged on confirm. Triage: Performance and cost; keep; 2026-10-23 |
| Cap the public names list | The JSON returns every opted-in name. Add a `LIMIT` and a "show all" fetch once the list is long. Triage: Performance and cost; keep; 2026-10-23 |
| Run the two deferred production tests | Testing table rows Export (runbook export query; CSV header must be exactly `name, email, display_consent, created_at, confirmed_at, petition_slug`) and No-JS path. Skipped at launch 2026-10-05; everything else passed. The No-JS half no longer applies as written: since SITE-AQ (Petition sign bot check) a tokenless sign is refused with a page naming contact@, so the check is that refusal page (SITE-BG (Sign by email), which would change it, is deferred). The Export half stands. Triage: Simplicity and clarity; keep; 2026-10-23 |
| Regular backup of signature data to the operator's laptop | Today the only copy of the signatures is the `dr-api` D1 database (D1 Time Travel allows point-in-time restore, 7 days on the Workers Free plan and 30 on Paid, but only inside Cloudflare). Want a scheduled off-Cloudflare copy. Options to weigh: a local scheduled job (launchd) running `wrangler d1 export dr-api --remote --output <dated>.sql`, kept encrypted (it holds emails) with old copies pruned; or a Worker cron writing a dump to R2 that the laptop pulls. Open questions: how often, how many copies to keep, where the key lives, and how this squares with the privacy promises: the privacy page (`/privacy#petitions`) says Cloudflare stores the list, signers can remove themselves, and the daily cleanup deletes emails of closed petitions. Old backups would keep removed signers and deleted emails unless they are pruned or the notice says so. Triage: Security; keep; 2026-10-23 |
| Clear reminder to export before closed-petition emails are deleted | The daily cleanup (`workers/api/src/index.ts`, cron in `wrangler.toml`) clears emails of closed petitions within a day of closing, and closing is a hand-run SQL update (runbook "Close a petition"). The only warning today is one line in the runbook. Options: a script or `inv` task that exports the CSV and then closes, refusing to close without an export; or the cleanup waits a set number of days after `closed_at` and the Worker emails the operator on close with the deletion date (a grace period changes what `/privacy#petitions` promises). Triage: none; keep; 2026-10-23 |
| Keep Worker page colors in sync with `tokens.css` | `workers/api/src/pages.ts` copies hex values by hand. A test could read `src/styles/tokens.css` and compare. Triage: Simplicity and clarity; keep; 2026-10-23 |
| Rethink the unconfirmed-signature reminder | The reminder (`REMINDER_AFTER_DAYS` in `workers/api/src/index.ts`) goes to every address that has not confirmed after 4 days, which includes people who never signed or chose to ignore the first email. A second unwanted email invites spam reports against dangerousrobot.org. Options: keep it once SITE-AQ (Petition sign bot check) ships; send it only when the first email shows signs of delivery trouble; or drop it. Triage: none; keep; 2026-10-23 |
| One-click unsubscribe for campaign updates | Gmail and Yahoo expect `List-Unsubscribe` and `List-Unsubscribe-Post` headers (one-click unsubscribe) on non-transactional mail. Today updates go by hand from a petition author's Gmail with addresses hidden (`/privacy#petitions`), where headers cannot be set, and opt-out is `inv petition-stop-updates`. Needed if updates move to Resend or volume grows: a Worker unsubscribe endpoint plus the headers on each send. Triage: none; keep; 2026-10-23 |
| Register dangerousrobot.org in Google Postmaster Tools | Shows the Gmail spam-complaint rate and domain reputation for petition emails, which the daily Google DMARC reports do not (those show only that SPF and DKIM pass). Operator task: add the domain and its DNS TXT verification record. Data appears only at meaningful volume (roughly 100+ messages a day). Triage: none; keep; 2026-10-23 |
| Send from a real address instead of `no-reply@` | `MAIL_FROM` in `workers/api/wrangler.toml` is `no-reply@dangerousrobot.org`; Reply-To already goes to `contact@`. A monitored sender such as `petitions@` is a small trust signal for recipients and mail filters. Needs the address set up and a Worker deploy. Triage: none; keep; 2026-10-23 |

## Petition flyer follow-ups

From the SITE-BC (Pledge QR code and print flyer) build reviews, 2026-10-19 ([petition-qr-flyer.md](plans/completed/petition-qr-flyer.md)). None block anything today.

| Work Item | Notes |
|-----------|-------|
| Flyer links print in the accent colour | Links inside a petition body keep the site's accent link colour on the flyer (`src/pages/petitions/[slug]/flyer.astro` sets no `a` rule), which breaks the flyer's accent-only-on-the-rules rule and may fade on a black-and-white copy. The current pledge has no links. Fix: `.flyer a { color: inherit }` plus an underline, then rerun `inv flyers`. Triage: none; keep; 2026-10-23 |
| Relative links in a flyer would point at `flyer.local` | `inv flyers` serves the built site to Chromium as `http://flyer.local`, so a relative link in a petition body would ship inside the PDF as an `http://flyer.local/...` link annotation. The current PDF has no link annotations (`pdfinfo` shows none), so this is latent. Fix: resolve links to `https://dangerousrobot.org` in the flyer page, or have the render script fail when the PDF contains `flyer.local`. Triage: none; keep; 2026-10-23 |
| QR title escaping test covers only `&` | `src/lib/qr.test.ts` checks that `qrSvg` escapes `&` in the SVG `<title>`; `<`, `>` and quotes are not tested. `petitionUrl` refuses such slugs today, so this guards a later caller. Triage: Security; keep; 2026-10-23 |
