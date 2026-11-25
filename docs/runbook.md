# Dangerous Robot Runbook

## Dev server

Start: `inv dev` (Invoke task runner)

Default port: **4321**. Use this port when inspecting changes. Avoid starting duplicate servers -- they bump to 4322/4323.

**Hot reload:** Astro/Vite HMR picks up changes to `.astro`, `.ts`, `.js`, `.css`, and content files (`.md`, `.yaml`) automatically. A running server on 4321 does not need to be restarted for these.

**Restart required for:**
- `astro.config.mjs`
- `src/content.config.ts` (schema changes)
- `.env` / environment variables
- New npm packages

## Writing posts

Posts live in `src/content/writing/<slug>.md` and publish at `/writing/<slug>`. The schema is the `writing` collection in `src/content.config.ts`. RSS: `/writing/rss.xml`.

**With the CMS (local):** Sveltia CMS, config in `public/admin/config.yml`.
1. With the dev server running, open http://localhost:4321/admin/index.html in a Chromium browser such as Chrome, Edge, or Brave (the bare `/admin/` path 404s under Astro dev). Firefox and Safari cannot use the local-repository mode.
2. Click **Work with Local Repository** and pick the repo root folder.
3. Create or edit a post. Files are written straight to disk; nothing is committed.
4. Review the diff and commit as usual.

**By hand:** create `src/content/writing/<slug>.md` with frontmatter:

```yaml
---
title: "Post title"
description: "One sentence, 200 characters max."
pubDate: 2026-10-02
author: "Brandon Faloona"   # optional, this is the default
ai_assisted: false          # optional; true when AI drafted the text
draft: false                # optional
tags: [ai-literacy]         # optional
---
```

**Byline:** the post page prints "Written by {author}". With `ai_assisted: true` it prints "Written by {author}, with AI assistance" (the CMS field is "AI assisted"). Set it on when AI drafted the text. Guest authors keep their own names.

**Drafts:** `draft: true` posts show in dev (marked Draft) and are left out of production builds and the RSS feed.

**Resources:** the CMS **Resources** collection edits plain articles (`layout: article`) in `src/content/resources/`, published at `/resources/<slug>`. The matrix, guide and tool pages (`responsible-ai`, `turn-off-ai`, `should-i`) carry structured `data`, so the CMS hides them; edit those by hand. Images go in `public/images/resources/`.

**Production login (TODO):** the CMS can only sign in to GitHub on the live site once these are done:
1. Register a GitHub OAuth app.
2. Deploy https://github.com/sveltia/sveltia-cms-auth on Cloudflare Workers with that app's credentials.
3. Set `backend.base_url` in `public/admin/config.yml` to the Worker URL.

## Corrections

Readers report errors through the GitHub issue form `.github/ISSUE_TEMPLATE/correction.yml`, linked from `/corrections`. Reports arrive as issues with the `correction` label. A published correction is recorded in the claim's optional `corrections` frontmatter (`date`, `summary`, `previous_verdict`), which the claim page shows under the meta row. A recheck's pending draft keeps existing `corrections` entries, and so does a forced rewrite of a draft.

**Issue labels (operator step, once).** GitHub skips a template label that does not exist in the repo, so create the labels the issue templates apply:

```bash
gh label create correction -R dangerous-robot/site --description "Reader-reported error on a page or claim"
gh label create source-submission -R dangerous-robot/site --description "Reader-submitted source"
gh label create claim-request -R dangerous-robot/site --description "Reader-requested claim"
```

Legal and safety matters go to `contact@dangerousrobot.org`, a domain alias the operator creates and points at an inbox. The same address takes corrections, source submissions and claim requests from readers without a GitHub account (subject lines on `/corrections`, the research index and `CONTRIBUTING.md`); it is shown on `/about#contact`.

**Interaction limits (operator setting, not code).** To keep the correction form and the issue tracker usable, limit who can open issues and comment on the repo. This is a GitHub setting, not part of the site build:

```bash
gh api -X PUT repos/dangerous-robot/site/interaction-limits -f limit=existing_users -f expiry=six_months
```

The same setting is in the repo's Moderation settings. A limit expires (anywhere from one day to six months) and then lapses on its own, so renew it before the expiry date. Nothing in the repo records that date; put it in your own calendar.

## Refreshing a published claim

A published or archived claim is never rewritten in place. `dr recheck` re-runs it and writes the result as a pending draft beside the live claim, so the live page stays up while you decide. `dr draft --claim <entity>/<claim-slug> --force` (and `dr draft --force`) on a published or archived claim is a usage error that names `dr recheck --claim`; only a draft is overwritten in place. To rerun one agent over a claim's stored sources (and every other consulted source that has a file), use `dr draft --claim <ref> --rerun analyst|evaluator`: `analyst` rewrites the analysis and nulls the sidecar's `audit` block until `--rerun evaluator` grades it, and `evaluator` re-grades the stored statement and keeps the other agents' records, but when the settled verdict differs from the claim's it also writes that verdict and confidence into the claim, and the rewriter rewrites the narrative and `takeaway` for it (read them before approving; when the rewrite failed, they still argue the old verdict); a draft is rewritten in place, and a published or archived claim gets a pending draft (steps 3 to 6 below apply to it too; add `--dry-run` to check it without a model call, or `--paid-dry-run` to print the paid run and write nothing). Rechecks and reruns cost model calls and archive.org captures.

1. See what is due: `uv run dr recheck --due --dry-run`. It lists each due published claim with its due date and calls no model. A claim is due when its `next_recheck_due` has passed or, without one, when `as_of` plus `recheck_cadence_days` (default 60) has passed. A claim that already has a pending draft is not listed.
2. Run one claim, `uv run dr recheck --claim <entity>/<claim-slug>`, or every due claim, `uv run dr recheck --due`. A batch runs the claims one after another under one LLM limit and prints one summary line per claim (ran, recovered or abandoned, and whether the verdict changed). An abandoned claim leaves only a finding (`uv run dr findings`), including a claim the batch could not start (its entity file does not load) and a run that raised; the batch carries on and exits 0.
3. The pending draft is `research/pending/<entity-dir>/<claim-slug>.md` plus its `.audit.yaml`. The live claim and its sidecar are untouched, and the site does not read `research/pending/`. `dr lint` checks the pending draft as a draft and counts the sources only it cites as referenced.
4. Run `uv run dr review`. The pending draft is listed under the live claim's ref with a Recheck row in its header facts: "verdict unchanged, N of M quotes still found, K sources re-fetched" (with a second row "N quotes not rechecked" when a cited source inside its cadence kept its stored quotes unchecked) or "verdict changed: X to Y". Sources older than the claim's cadence were fetched again and their quotes and archive link re-checked; each outcome is in the pending sidecar's `sources_consulted[].recheck`, and the shared source files are not rewritten. `uv run dr review --format json` prints the same record without writing anything.
5. Promote it with `a` in the walkthrough or `uv run dr review --claim <entity>/<claim-slug> --approve`. Both ask you to type the live claim slug back and refuse when stdin is not a terminal, so a piped command cannot sign off. Promotion moves the pending files over the live ones and the same approval completes the sign-off. If the verdict changed, approval needs a correction: press `a` and write one line for readers saying what changed and why, or pass `--correction "..."`. It becomes a dated entry under the verdict, with the previous verdict shown. A plain `dr review --claim <ref>` sign-off of a pending draft is refused, pointing at `--approve`. To discard a pending draft, press `d` in the walkthrough; it deletes only the pending pair.
6. Commit the claim, its sidecar and any new sources only after approval. If the process stopped between the moves and the approval, the live claim is a draft with a `refresh` block, `dr lint` warns `refresh-pending-review`, and a second `--approve` finishes it. If it stopped after moving the sidecar and before moving the claim, the live claim is still published with the pending sidecar (carrying the `refresh` block) beside it, and the pending claim file has no sidecar: a second `--approve` finishes the move and the approval. For an archived live claim that state cannot be told apart, so move the pending claim file over the live one by hand, then approve (the approval removes the `seeded_live` block); an edit made on the live claim after the first `--approve` is then lost. A promotion that stopped during its merge can leave a `<claim>.md.<token>.merge` file beside the pending claim; the next `--approve` reads it and removes it. A recheck that is abandoned writes nothing but its finding and leaves the claim as it was: run it again. A recheck whose writer fails (`<ref>: failed (half-claim)`) also leaves the live pair and any earlier pending pair as they were, because the pending pair is written in a `.dr-recheck-*` directory at the repo root and moved into `research/pending/` only after every write succeeded; the only files it can leave are the new source files it wrote under `research/sources/`, which the next run reuses. The claim stays due, and the finding is in `dr findings`.

If you change the verdict with `e` before approving, approval records the change as `human_review.verdict_override`. A published verdict that matches neither the pipeline's nor a recorded override fails lint (`verdict-sidecar-mismatch`).

## Scheduled rechecks

The `Scheduled recheck` workflow (`.github/workflows/recheck.yml`) runs `scripts/scheduled-recheck.sh` on Mondays at 07:17 UTC, an hour after the weekly deploy, and on a manual dispatch from the Actions tab. Every run with a claim due is a paid run. The job:

1. Skips, green, while the `actions/recheck` branch has commits not in `main`: the last batch is still unreviewed.
2. Runs `uv run dr recheck --due`, then `uv run dr findings`, in `pipeline/`. The command exits 0 unless it failed to start, so read the summary lines and the findings (both are copied into the run's step summary), not the exit code, to see which claims were abandoned.
3. Commits every change under `research/` (pending drafts, new sources, findings) as `github-actions[bot]` and pushes it to `actions/recheck`, never to `main`. A run with nothing due pushes nothing.
4. Never runs `dr review` or any sign-off.

Secrets: `GREENPT_API_KEY` and `TAVILY_API_KEY` as GitHub Actions repository secrets, read by the recheck step only. The names are the environment variables the pipeline reads (`_required_env_for_model` in `pipeline/orchestrator/cli.py` maps each configured model to its variable; `_check_provider_api_keys` fails the run before any model call when one is missing). A model from another provider needs that provider's variable added to the step and to the secrets; when `search_backend` is `brave`, add the Brave key (`_check_search_key`). A run with nothing due never reads the keys.

Reviewing a batch:

1. `git fetch origin actions/recheck` and check the branch out in a worktree under `site-worktrees/` (use the main checkout's `pipeline/.venv`).
2. There, `uv run dr review` from `pipeline/`; approve or leave each pending draft as usual, and close the run's findings (§ Triaging findings).
3. Commit the sign-offs on the branch and merge it into `main`; it ships with the next tagged release (§ Releasing). Once the branch is merged the next scheduled run proceeds; deleting the branch is optional.

A push made with the workflow's own token starts no other workflow, so the branch gets no CI run; its content is checked when it merges to `main`. GitHub turns off scheduled workflows in a public repository after 60 days without repository activity; if a Monday run goes missing, re-enable "Scheduled recheck" in the Actions tab. To exercise the job without a paid run, set `DR` to a stub command (the variables are listed at the top of the script) and `RECHECK_PUSH=0`, in a throwaway clone.

## Adding a product or subject

Entity files are hand-written; no command writes a product file. Claims are then drafted one criterion at a time, and each run costs model calls and archive.org captures.

1. Write the product file by hand at `research/entities/products/<slug>.md` (name, description, website, parent company, search hints; copy a neighbour).
2. Draft one claim per criterion: `uv run dr draft --criterion <slug> --entity products/<slug>`. The criterion's sentence is rendered once with the entity name and stored as the claim's `statement`; the claim is written to `research/claims/<entity-dir>/<criteria_slug>.md` with `criteria_slug` and the criterion's topics. The product criteria are `renewable-energy-hosting`, `no-training-on-user-data`, `discloses-models-used`, `discloses-energy-sourcing`, `realtime-energy-display`, `excludes-image-generation`, `excludes-frontier-models` and `open-source-models-only`. These replace the deleted `scripts/onboard-chatgpt.sh` and `scripts/onboard-openai.sh`. A criterion whose entity type does not match the entity is a usage error. Add `--dry-run` first: it makes no model or search call, writes nothing, refuses where the real run would, and prints the claim path, the models and the search backend.
3. For a subject with no entity file, `uv run dr draft --subject <slug> "<sentence>"` writes a minimal subject record (`research/entities/subjects/<slug>.md`: name from the slug, description from the sentence) together with the claim, and never overwrites an existing record. A run that is abandoned (too few usable sources, or a step other than the rewriter or the restater that failed its retries) writes neither; its finding is the only record. A run whose rewriter or restater failed still writes the claim and records a `partial` finding.
4. An ad hoc draft needs a criterion before `dr review --approve` can publish it. Before sign-off, run `uv run dr draft --claim <entity>/<claim-slug> --criterion <new-slug>`. It runs no model, moves no file, appends the entry to `research/templates.yaml` and sets `criteria_slug`. It is refused when the slug already exists, the claim already has `criteria_slug`, the claim is not a draft, or the entity is a company (`dr draft` refuses a company entity in every mode with one usage error, exit 2: companies are read-only parent records, not a claim target).
5. Review as usual (`uv run dr review`), then commit the entity file, claims, sidecars and sources.

## Triaging findings

An abandoned, recovered, tie-broken or partial run leaves a record under `research/findings/<yyyy>/`. Nothing in the pipeline asks a person anything mid-run, so this is where a run's problems surface. A `partial` finding means the claim was written but the rewriter or the restater failed. With `step: rewrite`, the claim shows the settled verdict above the analyst's narrative, which may argue for another verdict: edit the narrative and the takeaway by hand before approval, or run the claim again (`dr draft --claim <ref> --force`, a paid run). With `step: restate`, the sidecar carries no `restatement` block.

1. After runs, check `uv run dr findings`. It lists open findings newest first, then half-claims. `--summary` counts open findings by step, rule and outcome; `--all` includes closed ones.
2. A finding that points at a pipeline bug becomes a row in `docs/UNSCHEDULED.md`, with the finding's run id in the row. Close the finding: `uv run dr findings --close <id> --note "<where it went>"`. An id prefix works while it is unambiguous.
3. A finding that is model variance or a flaky source (a `recovered` run, a one-off timeout) is closed with a note saying so.
4. A half-claim is a crash between the writes. A draft claim without a sidecar is replaced with `uv run dr draft --claim <ref> --force`; a published or archived one is rerun into a pending draft with `uv run dr recheck --claim <ref>` (`dr findings` names the right one). A pending recheck under `research/pending/` with no sidecar is listed under its live ref: a recheck stopped between moving its claim and its sidecar is replaced with `uv run dr recheck --claim <ref>`, and a promotion stopped between its moves is finished with `uv run dr review --claim <ref> --approve`. A `.dr-recheck-*` directory at the repo root is a recheck killed while writing; nothing reads it, so remove it by hand. A subject record with no claim is reused by the next `dr draft --subject <slug>`, or removed by hand. The tools never delete anything.
5. Commit the finding files you want kept; `dr lint` ignores the directory.

## Replaying findings after a pipeline change

After a pipeline change that might fix what an abandoned run hit, re-run the finding instead of retyping the command.

1. `uv run dr findings --replay --finding <id>` replays one finding (an id prefix works while it is unambiguous). `uv run dr findings --replay` replays every open finding, oldest first, one after another under one LLM limit. Each replayed finding is one full paid run, so replay one finding first.
2. The run uses the finding's recorded claim spec and config, with today's per-agent model settings. A `dr draft` finding writes a draft; a `dr recheck` finding writes a pending draft. Review either as usual.
3. A success prints `<id>: closed (replay <new id> wrote <path>)` (for a `dr recheck` finding, `wrote pending draft <path>`) and closes the finding with `by: replay`. A failure prints `<id>: failed (finding <new id>)`, records a new finding with `replays: <id>` and leaves the old one open, so `dr findings` shows both. A chain of such findings is replayed once, through its newest finding (also when `--finding` names an older one), and a success closes the whole chain.
4. Skipped with a `skipped:` line and left open: `recovered`, `split` and `partial` findings (their claim was written; close them by hand) and `dr draft --rerun analyst` and `dr draft --rerun evaluator` findings (one-agent reruns, recorded under that command; the line names the `uv run dr draft --claim <ref> --rerun <agent>` command to run again, since a replay is a full run that would force-write over the draft). A replay that cannot start prints `not replayed: <reason>`, writes nothing and leaves the finding open: a `dr draft` finding whose claim is now published or archived (the line points at `uv run dr recheck --claim <ref>`), a missing claim file, an entity that does not load, or a criterion that `research/templates.yaml` no longer has for that entity.
5. Exit codes: a batch exits 0 unless it could not start (a missing API key, bad options). With `--finding`, 0 means the finding was closed and 1 means it was not.

## Picking a restatement

A draft with a weak verdict (`unverified`, `mixed`, `not-applicable`) or a tie-broken one carries ranked restatement candidates in its sidecar. The original stays as drafted. `dr review` prints the candidates in the draft's packet.

1. Run `uv run dr review` and read the candidates in the draft's packet: each candidate's rank, expected verdict and confidence, `decisiveness` (0 to 4), `fidelity` (1 to 5, how well it keeps the original's point and scope; `?` when unscored) and text. Rank 1 is the most faithful candidate above decisiveness 1, when there is one. `uv run dr review --claim <entity-dir>/<claim-slug> --format text | less` prints the same for one claim. The rest of the block is in `uv run dr review --claim <entity-dir>/<claim-slug> --format json`, under `restatement`: `why_unverified`, and each candidate's `supporting` quotes and `needs_new_research`. A candidate with `needs_new_research: true` is a lead, not a finding; running it does the research.
2. Press `r` at the key prompt and enter the candidate number. It records `restatement.picked: <n>` on the original (on a pending recheck, on the pending sidecar, which the printed command then reads) and prints the exact `dr draft --restates <entity-dir>/<claim-slug> --pick <n>` command. Nothing runs inside `dr review`. You can approve or archive the original in the same walkthrough: while a pick is recorded and no claim restates the original yet, approving or archiving keeps the block. Without a pick, both remove it.
3. After the walkthrough, run the printed command, whether or not you approved or archived the original. There is no sentence to type; the text and the entity come from the sidecar. It runs the candidate as a new draft (a second run and a second sign-off) and writes `restates:` in the new sidecar. It is refused before any model call when the block or candidate `<n>` is missing, or when the candidate's file would be the original's. `--dry-run` checks it without a model call, `--paid-dry-run` shows the paid run without writing; `--force` replaces an existing draft at the same path.
4. Attach a criterion to the new draft: `uv run dr draft --claim <new-ref> --criterion <slug>`, as in "Adding a product or subject".
5. Sign off the new draft (`uv run dr review`). Decide the original separately: approve it, archive it or leave it as a draft.

"Restatement unavailable (finding `<run-id>`)" in the packet or the `dr draft` output, or a non-empty `restatement_unavailable` field (the run id) in `dr review --format json`, means the Restater failed after its retries; the claim was still written, without a `restatement` block, and the run left a `partial` finding. The `r` key is refused for it. Read the finding with `uv run dr findings` and triage it as in "Triaging findings".

## Model slots

Every agent runs on `--model` unless its own override is set: `--researcher-model` (`DR_RESEARCHER_MODEL`), `--analyst-model` (`DR_ANALYST_MODEL`), `--auditor-model` (`DR_AUDITOR_MODEL`), `--ingestor-model` (`DR_INGESTOR_MODEL`), `--tiebreaker-model` (`DR_TIEBREAKER_MODEL`), `--rewriter-model` (`DR_REWRITER_MODEL`, which falls back to `--analyst-model`, then `--model`) and `--restater-model` (`DR_RESTATER_MODEL`, which falls back to `--auditor-model`, then `--model`). These are options of `dr` itself, so they go before the subcommand (`uv run dr --tiebreaker-model <model> draft ...`). The tie-breaker is the third judge on a disagreement with no shared side between the analyst and the Evaluator. Without `DR_TIEBREAKER_MODEL` it runs on the same model as the rest of the run, so set that variable to a stronger model if you want a disagreement settled by a different one.

## Archive links for sources

The pipeline gives each new source an `archived_url` after ingesting it: an existing archive.org capture that replays with HTTP 200 for the same page if there is one, otherwise it asks archive.org to capture the page and checks that capture the same way. When the live fetch succeeded and the capture found is older than 90 days or than the page's `published_date`, it asks for a fresh capture and keeps the old one if that fails. `dr draft --paid-dry-run` and `dr draft --source --paid-dry-run` write nothing and only look for an existing snapshot; `dr draft --dry-run` makes no archive.org call. `docs/architecture/pipeline-commands.md` says which commands can capture.

- Add links to existing sources: `uv run dr recheck --sources <year>/<slug> ...`. A source with no link gets one only when archive.org returns a checked capture; the command exits 1 if any source got none.
- Check existing links with the same command. A link that replays with HTTP 200 for the same page prints `unchanged`. A bad link (an error page, a redirect to another page, a capture of another URL) is replaced by an existing good capture; when none exists the old link is kept, the reason is printed and the exit code is 1. No capture is saved to replace a bad link. The message ends `no other 200 capture found` when archive.org answered every step, or with a rerun hint when a step failed (for example a 429), since a good capture may still exist. A link archive.org could not check is left as is and exits 1.
- The command also checks the live page's text against each source's `key_quotes` and prints how many were found and each missing quote; quotes never change the exit code. It writes only `archived_url`.
- `--sources` fetches the live page first: a capture that replays as a redirect to where the live page now ends counts as the page, as in the ingest. When the live page does not load, only captures of the URL itself count.
- A failed lookup is recorded in the claim sidecar as `sources_consulted[].archive` with `status: failed` and the reason (for example `archive.org TimeGate check failed (HTTP 429)`). The source is still written, without a link; run `dr recheck --sources <year>/<slug>` later.
- A link without a 14-digit timestamp (`https://web.archive.org/web/<url>`) does not name a capture. The pipeline no longer writes one.

## Petitions: open, close, export, remove

Signatures live in the `dr-api` D1 database behind the `dr-api` Worker (`workers/api/`, served at `api.dangerousrobot.org`). Design and privacy rules: `docs/architecture/petitions.md`. Run every command below from `workers/api/` (`cd workers/api` first, as its own command). Drop `--remote` to run against the local database that `wrangler dev` uses.

**Deploy (after a Worker change).** The Worker is not deployed by GitHub Actions. From the repo root:

```bash
inv worker-deploy
```

It runs `npm ci`, the type check and tests in `workers/api/`, then `wrangler d1 migrations apply dr-api --remote` (which lists pending migrations and asks before applying them) and `wrangler deploy`. It stops at the first failure. First deploy only, before it: `npx wrangler secret put RESEND_API_KEY` from `workers/api/` (paste the Resend sending key).

**Open a petition.** Add the row, then add `src/content/actions/<slug>.md` with `petition: <slug>` (CMS collection "Petitions"). The page is `/petitions/<slug>`, with the sign block under the body. Switch on "Feature on homepage" (`featured: true`) to put it in the homepage spotlight; any writing post or resource can be featured the same way, and the newest featured entry wins.

```bash
npx wrangler d1 execute dr-api --remote --command "INSERT INTO petitions (slug, title, post_url, status, opened_at) VALUES ('<slug>', '<title>', 'https://dangerousrobot.org/petitions/<slug>', 'open', strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))"
```

**Move a petition's page.** The Worker's message pages link back to `post_url`; update it after the new page is deployed.

```bash
npx wrangler d1 execute dr-api --remote --command "UPDATE petitions SET post_url = 'https://dangerousrobot.org/petitions/<slug>' WHERE slug = '<slug>'"
```

**Close a petition.** Two steps. First set `petition_closed: <YYYY-MM-DD>` in the action file ("Closed on" in the admin) and deploy: the page then shows no sign form. Then close the row with the command below, so the Worker refuses signatures; until then a signature sent straight to the Worker still counts. Export first if you need the emails: the daily cleanup deletes the email column for closed petitions (names, consent and dates stay), except for confirmed signers who asked for updates, whose emails stay until they opt out.

```bash
npx wrangler d1 execute dr-api --remote --command "UPDATE petitions SET status = 'closed', closed_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') WHERE slug = '<slug>'"
```

**Re-check the outside petitions.** `/petitions/` lists petitions run by other organizations, from `src/data/petitions.ts`. Each month, and before a release that touches the page, load each entry's sign page in a browser. A working sign form: set `checked` to today. Closed, or no form: remove the entry. A new petition is added only when it meets the rule on the page ("How we choose").

**Export confirmed signatures to CSV.** The file holds emails: write it outside the repo (never into the checkout), keep it on your machine, and delete it when done.

```bash
mkdir -p ~/dr-exports
npx wrangler d1 execute dr-api --remote --json --command "SELECT name, email, display_consent, created_at, confirmed_at, petition_slug FROM signatures WHERE petition_slug = '<slug>' AND confirmed_at IS NOT NULL ORDER BY confirmed_at" \
  | jq -r '["name","email","display_consent","created_at","confirmed_at","petition_slug"] as $k | ($k | @csv), (.[0].results[] | [.[$k[]]] | @csv)' > ~/dr-exports/signatures-<slug>.csv
```

**Remove a signer on request** (a message to `contact@dangerousrobot.org`). Emails are stored lowercased. This is a hard delete; check the row count in the output.

```bash
npx wrangler d1 execute dr-api --remote --command "DELETE FROM signatures WHERE email = lower('<address>')"
```

After a petition closes the email is gone (unless the signer asked for updates), so match on `name` and `petition_slug` instead.

**List emails.** `inv petition-emails --kind unconfirmed` prints addresses still waiting to confirm (add `--petition <slug>` for one petition); `inv petition-emails --kind updates --petition <slug>` prints the update list for one petition: signers who ticked "Send me occasional email updates about this campaign" and confirmed. Both read the live database through your wrangler login and print one address per line, so redirect to a file outside the repo (`~/dr-exports/`) and delete it when done.

**Send an update.** From a petition author's Gmail, with every address in BCC (the privacy page promises addresses are hidden from other recipients). Say in each update that replying or writing to `contact@dangerousrobot.org` stops them.

**Stop updates on request.** `inv petition-stop-updates <address>` turns updates off on every petition that address signed; the signature stays. On a closed petition, the next daily cleanup then deletes the address.

**Report.** `inv petition-report --petition <slug>` lists every signature on a petition in two groups, confirmed then unconfirmed, with columns email, date signed, show? (name may be shown publicly), updates? (ticked the updates box), reminder? (the 4-day reminder went out before they confirmed), and a count line: total, confirmed, unconfirmed, on the update list (confirmed and ticked updates), reminded. Emails of a closed petition show as `(deleted)` once the daily cleanup has run. Read-only, but it prints addresses, so do not redirect it into the repo.

**Confirm by hand.** When a signer says they signed but never confirmed (the email went to spam, or they replied instead), `inv petition-confirm --petition <slug> --names "Ford, Childs"` lists matching signatures (partial, case-insensitive name match) with their id and whether the name may be shown publicly (`display_consent` 1); then `inv petition-confirm --petition <slug> --ids 12,15` sets `confirmed_at` on those rows. Rows already confirmed, or on a closed petition, are left alone. A confirmed signer who ticked updates joins the update list at once.

**Confirmation reminders.** The daily cron (11:17 UTC) emails unconfirmed signers once, 4 days after signing, at most 20 a run, with fresh links that replace the first email's. Nothing to run; reminders count against Resend's daily quota but not the form's hourly cap.

**Then rebuild the site.** The petition page carries the signer list as it stood at the last build (`src/components/PetitionSign.astro` reads it from the Worker at build time). Readers with JavaScript load the live list, so the name leaves their view at once; readers without JavaScript and search crawlers keep seeing it until the next deploy. Check the row count above first, because the build reads the live database. A deploy runs on a push to `main` or a manual run of the "Deploy to GitHub Pages" workflow (`docs/architecture/ci-deploy.md`); with nothing to push, start one from the repository's Actions tab or with `gh workflow run deploy.yml --ref main`.

**Flyer.** Each open petition page links a one-page print flyer, `public/flyers/<slug>.pdf`, with a manifest beside it (`<slug>.json`). After any change to a petition's Markdown, its URL or the flyer templates (`src/pages/petitions/[slug]/flyer.astro`, `src/components/PetitionQr.astro`, `src/lib/qr.ts`), and after opening a new petition, run from the repo root (not `workers/api/`):

```bash
inv flyers
```

It builds the site, renders each open petition's flyer with Playwright's Chromium (`npx playwright install chromium` once per machine) and refuses to write a PDF longer than one page; shorten the text if it says so. Commit everything under `public/flyers/`. `npm run check:flyers`, in `npm run check`, CI and the deploy build, fails when a flyer is missing or out of date, so a stale flyer can be committed but never deployed; it is not in `inv check` or the pre-commit hook. Global CSS changes do not trip it, so rerun `inv flyers` by hand after those. After a rerun that changes the QR code or its layout, scan the PDF with a phone, from the screen and from a printed sheet at about half a metre, before committing. A closed petition gets no flyer page and no link (`inv flyers` skips it); its files may stay in `public/flyers/`, and `public/robots.txt` keeps `/flyers/` out of crawlers. Delete a flyer's files only when its petition action is renamed, drafted or deleted (`check:flyers` names them). Change `QR_LOGO_FRACTION` in `src/lib/qr.ts` only with `npm run test:e2e -- petition-qr` passing (it decodes the codes with the logo in place).

**Local testing.** `cp .dev.vars.example .dev.vars` (emails print to the terminal instead of sending), `npx wrangler d1 migrations apply dr-api --local`, insert a petition row without `--remote`, then `npx wrangler dev`. Start the site with `PUBLIC_PETITION_API=http://localhost:8787` so the sign block talks to the local Worker. Unit tests: `npm test`.

## Content pipeline

Five commands do all the work; `docs/architecture/pipeline-commands.md` has every flag and what each writes.

| Task | Command |
|---|---|
| Draft a claim | `uv run dr draft --entity products/<slug> "<sentence>"`, or `--criterion <slug> --entity <ref>`, or `--subject <slug> "<sentence>"`; add `--dry-run` for a free check (no model or search call, nothing written) |
| Rerun one agent over a claim's stored sources and every other consulted source that has a file | `uv run dr draft --claim <ref> --rerun analyst` or `--rerun evaluator`; the output names each consulted source it could not send (no file) |
| Recheck a published claim | `uv run dr recheck --claim <ref>` or `--due` (see Refreshing a published claim) |
| Sign off | `uv run dr review` at a terminal, or an agent interview where Brandon runs each printed command (AGENTS.md § Tooling: dr vs inv) |
| Triage what went wrong | `uv run dr findings` |
| Check the content tree | `uv run dr lint` |

## Adding a claim or a source

A claim is drafted with `dr draft` (see Adding a product or subject); its sources are found and ingested by the run. To add one page as a source without drafting a claim, such as an editorial page, run `uv run dr draft --source <url>`. It writes `research/sources/<year>/<slug>.md` and nothing else, and asks archive.org to capture the page when no snapshot exists. Add `--paid-dry-run` to print the source file without writing it or asking for a capture (`--dry-run` checks the model key only, for free), and `--force` to overwrite the file of the same URL. With `--force`, a page that is already stored is re-ingested into its existing file, whatever year and slug the model picks; runs reuse a stored source and a recheck never rewrites it, so this is how a stored source picks up an ingestor change. A source no claim cites is reported by `dr lint` as `unreferenced-source`.

## Linting and the pre-commit hook

`uv run dr lint` runs the static content checks (no model call, no network) and exits 1 on errors. CI, the pre-commit hook and `inv audit` all call it. `inv audit` prints the summary (`dr lint --format summary`). `uv run dr lint --prune` deletes every file reported as `unreferenced-source` and the year directories it empties, and deletes nothing while lint reports an error; it cannot be undone except from git, and a source cited only by a pending draft under `research/pending/` is kept. `inv audit.prune` lists the orphaned files by year and deletes them only with `--apply`.

The pre-commit hook is committed as `scripts/git-hooks/pre-commit`. It runs `dr lint`, then `inv check` (site type-check, site tests, build, Markdown lint, citation check and the pipeline unit tests), and takes several minutes. Install it once per checkout, from the repo root:

```bash
uv sync
ln -sf ../../scripts/git-hooks/pre-commit .git/hooks/pre-commit
```

The hook calls the root `.venv/bin/dr` and fails the commit when it is missing, so run `uv sync` at the repo root first. In a git worktree `.git` is a file, so link the hook into the directory `git rev-parse --git-path hooks` prints instead.

## Releasing

Every push of `main` is a tagged release, and each push needs Brandon's yes for that push. The deploy workflow refuses to build a commit that is not tagged (`scripts/check-release-tag.sh`, `docs/architecture/ci-deploy.md` § Release Tag Check). Local commits need nothing.

### Which kind of push

From the repo root, list what changed since the last tag:

```bash
last="$(git describe --tags --abbrev=0)"
git log --oneline "$last"..HEAD
git diff --stat "$last"..HEAD -- research pipeline src/pages/research
```

| Kind | Version | When |
|---|---|---|
| Beta release | `1.0.0-beta.N`, the next whole number | The push carries any research change: anything under `research/`, `pipeline/` or `src/pages/research/`, `scripts/scheduled-recheck.sh` or `.github/workflows/recheck.yml` (they run the pipeline), or a change to the claims or verdicts a normal page shows (Responsible AI chatbots, the homepage claim cards). It ships everything on `main`. |
| Site push | `1.0.0-beta.N.1`, then `.2` | Nothing but site files changed since the last tag: normal pages (copy and layout), writing posts, petitions, curated list items (`src/content/lists/`), styles, site code, docs and tooling. |

Unsure which: it is a beta release. A site page that is ready while `main` holds research or pipeline work waits for that beta, or the beta ships now with everything. The tag check in the deploy (`scripts/check-release-tag.sh`) refuses a four-part version when a research file changed since the tag it follows, and lists those files. Before the push, the agent checks the same thing and names the files that decided it.

### Checks before the push

Site push:

1. `inv check` passes on the commit being pushed.
2. Each changed page has had a copy review (`copy-review` skill).
3. The release's section of `CHANGELOG.md` lists what a reader would notice under Site, Research pipeline and Research content, checked against `git log <last tag>..HEAD`, and has had a copy review. Format: `docs/plans/changelog.md`.
4. The agent lists the commits since the last tag, grouped as site, research pipeline and research content, names the version it will tag, and Brandon says yes to that list.
5. Before asking for that yes, the agent has a dev server running (`inv dev`, port 4321; reuse one that is already up) and gives Brandon the local address of each changed page to review (Brandon, 2026-11-19).

Beta release: the five above, and:

- Every entry on the `**Next beta (beta.N):**` line of the roadmap's `## Plan` is closed, or Brandon has moved it off the line. An entry whose only open lines are checks that can run only after the push (a first scheduled run, a CI job on the deploy) counts as closed for this check; those lines stay open and close after the live check.
- Each new or changed published claim has Brandon's sign-off and a copy review.
- After the deploy, a live check: open each changed page and each new or changed claim on dangerousrobot.org and confirm it shows the change. Record the result in the Releases row, change "tagged" to "deployed" on the `## Plan` line, and update the **Status** line of each item whose after-push check closed or was deferred.

An agent that is asked to skip a check says so and names the check before doing anything else.

### Steps

1. Set the first line of `VERSION.md` to the new version.
2. Add the row to the Releases table of the active roadmap (`docs/v1.0.0-roadmap.md`) with the version in backticks, what shipped and "Tagged YYYY-MM-DD" (Pacific date).
   In the same commit, for a beta release, roll the roadmap forward so the next status report starts from true lines:
   - the roadmap header's **Working version** names the new version;
   - the `**Next beta (beta.N):**` line of `## Plan` becomes `**beta.N (tagged YYYY-MM-DD):**`, replacing the previous released beta's line, and the next beta's line becomes `**Next beta (beta.N+1):**` with its open-entry count;
   - the Site line no longer lists items that ship in this release;
   - rows of § Changes in flight in `docs/research-content.md` whose target is beta.N are removed;
   - an item whose only open lines are after-push checks says so on its **Status** line.
3. In `CHANGELOG.md`, add the date to the release's heading in the same commit: `## Version <version>` becomes `## Version <version> (Month D, YYYY)`, with the same Pacific date. `npm run test:site` fails when `VERSION.md` names the new version and the heading has no date. A group with no entries is left out. After the tag, start the next `## Version <next version>` section, with no date, when the first change for the next release lands.
4. Commit, then tag, check and push. One push command carries the branch and the tag, so the branch never arrives without its tag:

```bash
git tag -a v1.0.0-beta.N -m "v1.0.0-beta.N"
bash scripts/check-release-tag.sh   # passes once the tag is on HEAD
git push --atomic origin main v1.0.0-beta.N
```

The pre-push hook (`scripts/git-hooks/pre-push`) runs the same check on any push to `main` and stops the push when it fails; it also refuses a push of a commit other than HEAD, because the check reads `VERSION.md` from the working tree. Install it once per checkout with `inv install-hooks`, which also links the pre-commit hook when none is installed.

If `main` reaches `origin` without a tag on its newest commit, the deploy fails at its first build step and the live site keeps the previous release. The Monday rebuild fails the same way until it is fixed. To fix it: if `VERSION.md` already names a version with no tag, tag that commit and push the tag; if `VERSION.md` was not bumped (its tag sits on an older commit), bump it, add the Releases row, commit, tag and push. Then rerun the deploy from the Actions tab or with `gh workflow run deploy.yml --ref main`.

## Separate agent credentials (OPS-K)

Operator steps for OPS-K (Separate agent credentials, `docs/v1.0.0-roadmap.md`): agent sessions push with a deploy key that only reaches this repo and call `gh` with a read-only token, so an agent cannot change repo settings or branch protection. Brandon runs every step by hand, in order. Today `origin` is the SSH alias `github-dangerousrobot` (`git remote -v`), which pushes as the `dangerous-robot` owner account, and `gh` holds the owner logins.

Items marked **(check against the GitHub docs)** were not verified from the repo or from `gh --help` (gh 2.72.0).

**1. Deploy key for agent pushes.**

1. Make a key with no passphrase (agents push without a prompt; the key reaches only this repo):

```bash
ssh-keygen -t ed25519 -C "dangerous-robot/site agent push" -N "" -f ~/.ssh/dr_site_agent_deploy
```

2. Add `~/.ssh/dr_site_agent_deploy.pub` in the repo's Settings > Deploy keys > Add deploy key, with **Allow write access** ticked. Use the settings page rather than `gh repo deploy-key add --allow-write`: `gh repo deploy-key add --help` says a key added through gh is tied to gh's token and is removed if that token or the GitHub CLI app's access is revoked, while a key added on the settings page depends on no gh login. A deploy key belongs to one repository **(check against the GitHub docs)**.
3. Add a second alias to `~/.ssh/config`, modeled on the existing `github-dangerousrobot` entry (that entry was not read for this runbook):

```
Host github-dangerousrobot-agent
  HostName github.com
  User git
  IdentityFile ~/.ssh/dr_site_agent_deploy
  IdentitiesOnly yes
```

4. Point this checkout's `origin` at it (worktrees share the setting):

```bash
git -C ~/dev/ai/dangerous-robot/site remote set-url origin github-dangerousrobot-agent:dangerous-robot/site.git
```

The owner alias `github-dangerousrobot` stays for pushes by hand. An agent can still name it explicitly, so keep its key behind a passphrase that agent sessions do not have cached.

**2. Read-only token for agent `gh` calls.**

1. Signed in as `dangerous-robot`, create a fine-grained personal access token (Settings > Developer settings > Fine-grained tokens): resource owner `dangerous-robot`, **Only select repositories** with `dangerous-robot/site`, expiry 90 days, permissions read-only: Metadata, Contents, Issues, Pull requests, Actions (for `gh run list` and `gh run view`) **(check the permission names against the GitHub docs)**. No Administration permission.
2. Save it where agents cannot read it, for example `~/dev/secrets/dr-site-agent-gh-token`, mode 600. Put the expiry date in your calendar.
3. Give agents the token as `GH_TOKEN` in the environment that starts agent sessions (the shell function or script that launches `claude`), for example:

```bash
GH_TOKEN="$(cat ~/dev/secrets/dr-site-agent-gh-token)" claude
```

Do not export it in `~/.zshrc`: every `gh` call by hand would then run as the agent.

**Recommended: `GH_TOKEN`, not a second `gh auth login --with-token`.** `gh auth login --help` says to favor `GH_TOKEN` for fine-grained tokens, and `gh help environment` says it takes precedence over stored credentials. The token also belongs to the `dangerous-robot` account, so logging it in with `gh auth login` would put it under the same account name as the owner's full login and likely replace it **(check against the GitHub docs)**.

**3. Owner logins in a separate `gh` profile.**

Move the owner logins (`dangerous-robot`, and `bfaloona`, an admin) out of the default `gh` config, so an agent shell without `GH_TOKEN` is not logged in at all instead of falling back to the owner.

1. Log out of the default profile first: the macOS keychain may hold one entry per account for every profile, and logging out later could delete the owner profile's entry **(check against the GitHub docs)**.

```bash
gh auth logout --hostname github.com --user dangerous-robot
gh auth logout --hostname github.com --user bfaloona
```

2. Log in to the owner profile and give it an alias in `~/.zshrc`:

```bash
GH_CONFIG_DIR=~/.config/gh-owner gh auth login --hostname github.com --git-protocol ssh
GH_CONFIG_DIR=~/.config/gh-owner gh auth login --hostname github.com --git-protocol ssh   # second account
alias gh-owner='GH_CONFIG_DIR=$HOME/.config/gh-owner gh'
```

3. Switch accounts inside it by hand: `gh-owner auth switch --user dangerous-robot` (or `--user bfaloona`). The commands elsewhere in this runbook that change repo settings (labels, interaction limits) now run as `gh-owner`.

Anything that runs `gh` unattended in your own shell (hooks, scheduled jobs) loses its login at step 1; give it `GH_TOKEN` or `GH_CONFIG_DIR` explicitly. `gh auth:*` is already off the agent allow list (`docs/v1.0.0-roadmap.md:164`), so an agent's `gh auth` call asks you first.

This narrows what an agent does by default. Agents still run as your macOS user, so it is not a hard boundary.

**4. Branch protection on `main`.**

Blocks force pushes and branch deletion, including for admins, and requires no pull request and no status check. A required check would block every release: every release is a direct push of `main` with a tag (CLAUDE.md § Git Conventions), and `ci.yml` runs only on `pull_request` and `workflow_call`, never on a push.

```bash
gh-owner api -X PUT repos/dangerous-robot/site/branches/main/protection --input - <<'EOF'
{
  "required_status_checks": null,
  "enforce_admins": true,
  "required_pull_request_reviews": null,
  "restrictions": null,
  "allow_force_pushes": false,
  "allow_deletions": false
}
EOF
```

The `null` values need `--input`; `-f` sends strings. Field names follow the classic branch protection endpoint **(check against the GitHub docs)**. On the settings page instead: Settings > Branches > add a classic rule for `main`, leave "Require a pull request" and "Require status checks" off, turn on "Do not allow bypassing the above settings", leave "Allow force pushes" and "Allow deletions" off **(check the labels against the GitHub docs)**. Tags are not covered by this rule.

**5. Verify each step.**

| Step | Command | Pass |
|---|---|---|
| 1 | `ssh -T github-dangerousrobot-agent` | the greeting names `dangerous-robot/site` (a deploy key's greeting names the repo, **check against the GitHub docs**) |
| 1 | `git -C ~/dev/ai/dangerous-robot/site push --dry-run origin main` | no permission error; the next agent release push is the full proof |
| 2 | in an agent session: `gh auth status` | the account is from `GH_TOKEN` |
| 2 | in an agent session: `gh issue list -R dangerous-robot/site --limit 1` | exit 0 (the read works, so the next check's failure means something) |
| 2 | in an agent session: `gh api -X PATCH repos/dangerous-robot/site -f description="$(gh repo view dangerous-robot/site --json description --jq .description)"` | fails. Sets the description to its current value, so a success changes nothing but means the token can write: revoke it. GitHub may answer 404 rather than 403 for a write it refuses |
| 3 | `env -u GH_TOKEN gh auth status` | not logged in |
| 3 | `gh-owner auth status` | both owner accounts, one active |
| 4 | `gh-owner api repos/dangerous-robot/site/branches/main/protection --jq '{admins: .enforce_admins.enabled, force: .allow_force_pushes.enabled, delete: .allow_deletions.enabled, prs: .required_pull_request_reviews, checks: .required_status_checks}'` | `admins: true`, `force: false`, `delete: false`, `prs` and `checks` null |
| 4 | in an agent session: `gh api repos/dangerous-robot/site/branches/main/protection` | fails (the token has no Administration permission; whether a read-only token can read this endpoint, **check against the GitHub docs**) |

Then tick the OPS-K checklist in `docs/v1.0.0-roadmap.md`.

## Environment variables

`AGENTS.md` § Environment variables lists the variables the pipeline reads (search backend, API keys). The model slots and their `DR_*` variables are under Model slots above.

<!-- TODO: plan additional runbook sections
Sections still needed:
- Deploy process (GitHub Actions)
-->
