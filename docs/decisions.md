# Decisions

Settled product decisions for dangerousrobot.org, newest first. Plans in `docs/plans/` implement them and quote the wording they need. This repo is public: keep money, people and other private matters out of this file.

Decisions made before 2026-10-04 (mission, audience, positioning, trust model, content model, messaging, early roadmap) are in the private Drive discovery records and their Decisions Log, frozen on 2026-10-04 as history. The last Drive entries cover the version reset and the About and Values revision.

## 2026-11-28

- **Turn off AI guides state one answer per part and device.** An item's `answers` field says, for each part of the product on each device, whether a setting turns the AI off, only hides it, or neither. It replaces the result per step group of 2026-11-25. Labels: "Can turn off", "Can't turn off, can hide", "Can't turn off or hide", "Some parts turn off", "Depends on device". The Web device button is dropped; a browser counts as part of each device. Company and device pages are dropped. ([end-user review](reports/2026-11-25-turn-off-ai-end-user-review.md), [architecture audit](reports/2026-11-25-turn-off-ai-architecture-audit.md)) *(Brandon, 2026-11-28)*

## 2026-11-25

- **Curated lists are editorial content.** Items under `src/content/lists/` are site content, not research content: they follow the site license and release rules, not those of `research/`. The license note (`README.md`), the content table (`AGENTS.md`) and the release table (`runbook.md` § Releasing) say so ([architecture review](reports/2026-11-25-curated-list-architecture-review.md) R8). *(Brandon, 2026-11-25)*
- **Curated list items: result per step group, and a summary field.** Whether a step turns a feature fully off or only hides it is recorded on each group of steps, not once per item. Each item gets a `summary` field for index rows and share previews ([usability review](reports/2026-11-25-turn-off-ai-usability.md) Q1 and Q3). *(Brandon, 2026-11-25; the result per step group is replaced by per-device answers, 2026-11-28)*
- **Stance pages hold a position without a label.** Research pages are factual and not neutral. Stance pages (the homepage, Act, petitions, writing, Values) state the site's positions flat, with no "Our view:" and no declaration that the page takes a side, and stay factual. Site copy is not written to a technical-writing standard, and decided copy is used as written. Rules 2 and 10 of [`mission-and-voice.md`](mission-and-voice.md) carry the detail. *(Brandon, 2026-11-25. The agent drafted the wording of the two rules and Brandon has not read it: `UNSCHEDULED.md` "Site gaps")*
- **Act page and petitions list.** The site gets an Act page at `/act/` and a petitions list at `/petitions/`. Act replaces Pledge in the top navigation, with Petitions under it, and takes the homepage spotlight when no entry is featured. A petition from another organization is listed when a named organization or a named group of public signers stands behind it, it asks for a limit, a pause or a law on advanced AI, and its sign page was seen open on the date shown; fewer than five is fine. A listing is not an endorsement of every word. When more than five qualify, the list leaves out the ones whose ask has passed its date or covers one country. The dark-theme accent color is #44978d, so links pass contrast on card backgrounds. *(Final; the tie-break, the fifth petition, the spotlight fallback and the accent color were proposed by the agent and accepted by Brandon, 2026-11-25)*
- **The pledge closes.** The Prohibit AI Self-Improvement Pledge stops taking signatures on 2026-11-25. Its page, URL and signer list stay up for reference. How it closes: the page closes by a date in the pledge file, the database row is closed after the site change is live, and signatures that arrive in between are kept. *(Final; the closing steps were proposed by the agent and accepted by Brandon, 2026-11-25)*

## 2026-11-17

- **Two kinds of release.** Normal site pages carry no beta label, have a lower bar and can ship one or two at a time as a site push (`1.0.0-beta.N.1`). Research pages and the pipeline carry the beta label and ship as a beta release (next `1.0.0-beta.N`) with more checks. A push that carries any research, pipeline or claim change is a beta release and ships everything on `main`; a site push is allowed only when nothing but site files changed since the last tag. A normal page that shows claim data counts as site when only its copy or layout changes, and as research when its claims or verdicts change. Checks for each kind: [`runbook.md`](runbook.md) § Releasing. *(Final)*
- **Beta continues.** The beta label stays for another five to ten releases or more, until the research site is reliable and defensible. *(Final)*
- **Agents hold the line on releases.** A beta takes a sixth open entry only with Brandon's explicit OK. Agents push back when a request would add unscheduled work to the beta in progress, ship research content without a beta number, or skip a release check. No pull requests; commits go straight to `main`. *(Final)*

## 2026-11-09

- **Rank 8 of the first queue runs as a floor, not its top restatement.** The weak-verdict rule's "take the top restatement once" is skipped when that restatement is an exact count that grows daily (1,598 court proceedings by June 2026); the sentence is rewritten as a floor the record supports ("more than a thousand filings by mid-2026") and run once. One-off exception; the rule stands. *(Final)*

## 2026-11-08

- **Research content is its own stream.** Status and planning keep three streams apart: site updates, research pipeline code, and research content (claims, sources, drafts, rechecks). The content stream's principles, candidate queue and scouting step live in [`research-content.md`](research-content.md). *(Final)*
- **Corpus target: about ten elephant-in-the-room claims.** The site goes from two high-profile claims to about ten that test something most readers assume about AI's environmental or societal effects, both dangers covered; the ranked queue is in `research-content.md`. An `unverified` verdict is published only when the gap is itself the lesson. *(Final)*
- **No forecast in the site's voice.** A claim that rests on a projection names the forecaster in its sentence; the site never states a projection as its own finding (mission-and-voice rule 2, applied to claims). *(Final)*
- **Entity claims need no guide.** A claim about a product or company may be drafted without a guide page that requires it. *(Final)*
- **Seeding a run is allowed, with corroboration.** A hand-picked source may be stored before a run (`dr draft --source URL`) as a starting point; the pipeline's own search must corroborate it, and a verdict resting only on seeds stays `unverified`. Replaces the 2026-10-10 operator rule against seeding. *(Final)*
- **Counter-thesis claims case by case.** A claim whose verdict favors AI's producers is allowed when it teaches, decided one claim at a time. *(Final)*
- **Scouting before the pipeline.** A memory-only strong-model pass scores a candidate sentence (elephant, teaching value, durability, forecast check) and recommends run, hold or drop before any paid run; its brief is a `research/reports/` file with `report_type: brief`; it never seeds the run it recommends. *(Final)*
- **Claim sentences stay short.** A claim sentence stays well under 150 characters; detail goes to the narrative. *(Final)*
- **First queue: weak-verdict rule, budget and delegation.** Fourteen paid runs for the first queue (eleven planned, three restatements), which an agent may run within that budget; a weak verdict gets one restatement retry, then the draft is archived and the next reserve runs; a capped or abandoned run waits for the operator; every sign-off is the operator's. Rank 4 (training on conversations) runs as three product claims under `no-training-on-user-data`, with a new `products/meta-ai` entity. *(Final)*

## 2026-10-11

- **Operator's cap reason survives refresh.** When `fit_verdict_to_written_pool` lowers a claim's evidence level, it writes a `cap_rationale` only when the claim has none; a reason the operator wrote is kept on every later refresh, even when the level or confidence changes, until the operator changes it (confirmed 2026-10-11; RE-AK, Published fields survive the pipeline). *(Final)*
- **Criterion notes bind the analyst and the Evaluator.** When a criterion note in `research/templates.yaml` maps evidence to a verdict ("mixed = offsets only"), that mapping wins for its criterion; `pipeline/common/verdict-scale.md` governs everything the note does not name. The Evaluator receives the same notes, so a verdict that follows one is not flagged as a scale mismatch. Grading rules move to their own per-criterion field in beta.8 (RE-AL (Source pool and coverage quality)); `notes` then stays reader-facing. *(Final)*
- **An entity's own post survives the blocklist.** A URL on `research/blocklist.yaml` is kept when it is the entity's own profile post and its page text was fetched (RE-AE (Source pool independence)); the blocklist entry stays. *(Final)*
- **Archive refresh rules.** A capture older than 90 days is replaced by a fresh checked capture; when the fresh save fails or does not replay with 200, the old 200 capture is kept and the reason is logged (RE-AI (Archive snapshot correctness)). *(Final)*
- **Beta.7 fix-run findings scheduled.** The seven rows that change published output or operator text are RE-AK (Published fields survive the pipeline), beta.7; the seven source-pool and coverage rows are RE-AL (Source pool and coverage quality), beta.8. Existing `seo_title`s: backfill the analyst's titles once from git rather than clearing or keeping them. *(Final)*
- **Brave Browser dropped.** A browser is not a chatbot, so the product is out of scope for theme 1: the `brave-browser/renewable-energy-hosting` claim, the `products/brave-browser` and `companies/brave-software` entities and the seven sources only that claim cited are deleted. Live docs that used the claim as an example or test case name another claim; completed plans and architecture examples keep it as history. *(Final)*
- **A source about the provider does not verify the entity.** An independent source that engages a provider the claim names but never mentions the entity stays `unknown` for that claim; the analyst may cite it for context, and it cannot raise `verification_level`. *(Final)*
- **Parent domains are not excluded from product searches.** `products/claude`, `products/chatgpt` and `products/gemini` no longer exclude `anthropic.com`, `openai.com`, `deepmind.google` and `gemini.google`; a parent's own page is first-party for the product through `parent_company`. App-store entries and `gemini.com` (the exchange) stay excluded. *(Final)*
- **Evaluator reruns held.** The read-only and `--write` `dr step-audit` runs for RE-AD (Evaluator grades the claim) do not run yet (operator decision 2026-10-11). *(Final)*

## 2026-10-10

- **Theme 1 work confirmed.** RE-AC (Claim restatement) and the beta.7 pipeline fixes RE-AD to RE-AJ serve theme 1 in [`priorities.md`](priorities.md). beta.7 ships when SITE-J (Responsible AI chatbots) and all seven fixes have landed.

## 2026-10-09

- **URLs end in a slash.** The canonical form of every page URL is the trailing-slash form (`/about/`), the form GitHub Pages serves; `trailingSlash: "always"` in `astro.config.ts`, and canonical tags, the sitemap, internal links and the SEO scripts follow it. Decided because every no-slash sitemap URL was a 301. *(Final)*
- **Subject claim pages stay noindexed.** The "Indexing after 1.0.0" decision covers claim pages at any depth, including `/research/claims/subjects/{subject}/{claim}`; the path rule that missed them is a bug. *(Final)*

## 2026-10-08

- **Menus: temporary guide links during the beta.** While the site is not finished, the menus point visitors at the pages that are ready: the pledge takes Writing's place in the top nav and the homepage dropdown ("Where to start" leaves it out, since the spotlight shows it, and links All resources instead), and `/resources` lists the AI Safety Index, Responsible AI chatbots and Writing (the other resources stay at their URLs). These one-off placements stop before 1.0.0, when one clean menu order is applied across the site. *(Temporary)*

## 2026-10-07

- **Images: fair use, blocked is rare.** A rights-reserved image with no stated terms may be used when the post is about the work it comes from (a report's chart or cover, a book cover, a product screenshot), credited and linked to the source; the record says so in `license.permission`. Images are blocked only when the creator forbids reuse or requires payment, when a rights-reserved image would only decorate an unrelated post, or when the source is unknown. Rules: the `image-candidate` skill, step 5. *(Final)*
- **Plain tagline.** The homepage tagline is a plain statement for a first-time visitor: "A guide to AI's dangers, and what you can do about it." The social title follows it. "Convenience runs on reliance and pays out in compliance." stays in `mission-and-voice.md` for use elsewhere. *(Final)*
- **About names the operator in full.** About says "Brandon Faloona (brandon-f)", the handle linking the profile; other reviewer mentions keep the handle alone. *(Final)*
- **Beta banner on research only.** The release-stage banner shows on `/research` pages only. *(Final)*
- **Review copy names no one.** Sentences about who reviews claims or correction reports say a person reviews, without naming one, so they hold when a second reviewer joins. The handle and profile link stay on each claim's reviewer line. *(Final)*
- **Reviewer named by handle.** Pages that name the claim reviewer show the reviewer's handle (`brandon-f`), linked to `/people/<handle>`, which carries the full name, bio and reviewed claims. The Values signature keeps the full name. *(Final)*
- **Indexing after 1.0.0.** Claim, source and entity pages stay noindexed until after 1.0.0; Brandon decides the trigger then. This replaces the 2026-10-06 line that left the trigger to the SITE-J plan. *(Final)*
- **No ClaimReview markup.** Claim pages stop emitting ClaimReview JSON-LD: Google dropped its fact-check rich results in 2025. Verdicts stay in the claim files, so it can return. *(Final)*
- **Archive links in code.** The pipeline looks up each new source's archive.org link in code after ingest, not through the ingest model, and a `dr` command backfills existing sources. *(Final)*
- **Priorities ranked.** The order in [`priorities.md`](priorities.md) is confirmed. Each later change to the order gets one line here. *(Final)*

## 2026-10-06

- **Next large effort: Responsible AI chatbots, backed by claims.** Enhance the Responsible AI Chatbots page so its comparisons are supported by claims and sources where possible (roadmap §10; no plan yet). This replaces the chatbot guide ("Before you trust an AI chatbot") as the next release; the guide and its Drive proposals become an undecided proposal (a local draft). The noindex flip trigger, which was the first guide, is decided in the §10 plan. *(Final)*
- **Footer adds Privacy.** The footer's row of links is About, Values, Methodology, Privacy, CC-BY-4.0. `/privacy` says what the site keeps from petition signers, who can read it, how long it is kept, and how to be removed; the sign form's note links to it. This amends the 2026-10-05 shorter footer. *(Final)*
- **Decided copy.** The copy strings below are the record; plans and `docs/mission-and-voice.md` quote them. Most were decided in the Drive discovery records (2026-10-01 to 2026-10-03) and first written down in [`plans/completed/refocus-foundation.md`](plans/completed/refocus-foundation.md); rows changed since then say so. Do not reword them without a new entry here. *(Final)*

| Key | Text |
|---|---|
| Tagline | A guide to AI's dangers, and what you can do about it. (2026-10-07; was "Convenience runs on reliance and pays out in compliance.") |
| Hero line | The algorithm got your attention. The robot wants the wheel. (2026-10-05; one sentence per line) |
| North star (closes the homepage trust section) | The biggest decisions about AI are being made by a few people, without you. Act while the choice is still yours. |
| Homepage title tag | Dangerous Robot - A guide to AI's dangers, with evidence you can check |
| Homepage social title | Dangerous Robot: A guide to AI's dangers, and what you can do about it. (follows the tagline) |
| Meta description (homepage, and the default for pages without their own) | A guide to AI's dangers, with evidence you can check: what AI does to you and to everyone, what its makers say they cannot control, and what you can do about it. |
| Project description (GitHub repository "About", README intro) | A guide to AI's dangers for people deciding whether to trust AI with something that matters. Evidence you can check, a named person behind every claim, and what you can do about it. |
| Footer maker line | A community project from the maker of TreadLightlyAI. ("TreadLightlyAI" links to https://treadlightly.ai) |
| Positioning statement (source copy; not quoted on About since 2026-10-04) | For people deciding whether to trust AI with something that matters, Dangerous Robot is a guide to the danger, with evidence you can check. It shows the source and the person behind every claim, and says what you can do about it. |
| Disclosure sentence (above any list or comparison that includes TreadLightlyAI) | TreadLightlyAI is made by the same person who makes Dangerous Robot. It is listed under the same criteria and sources as every other product, and we publish no verdict on claims about it. |
| Verdict statement (first paragraph of the methodology section) | A verdict is our reading of the public record as of the date shown. AI agents draft it; the person named on the claim approves it. Every source is listed, and you can check them. One person reviews everything today. If we are wrong, tell us here. ("tell us here" links to `/corrections`) |
| Reviewer line (claim pages) | Reviewed and approved by brandon-f (the handle links to `/people/brandon-f`) (2026-10-07; was "Reviewed and approved by Brandon Faloona") |
| Byline (posts, AI drafted the text) | Written by Brandon Faloona, with AI assistance |
| Byline (posts, no AI drafting) | Written by Brandon Faloona |

Retired: the footer method line "Built with the help of AI. Every claim has a source, and a person who stands behind it." (left the footer 2026-10-05). Copy rules: plain words, no em dashes, not alarmist; "TreadLightlyAI" is one word; "general superintelligence", never "GSI"; incidents are "unauthorized access", never "felony".

## 2026-10-05

- **Homepage copy.** Tagline: "Convenience runs on reliance and pays out in compliance." Hero line: "The algorithm got your attention. The robot wants the wheel." (one sentence per line). The north star in the trust section is unchanged. *(Final)*
- **Actions type, pulled forward.** Petitions are an `actions` content collection served at `/petitions/{slug}`, ahead of the chatbot guide release that first scheduled the type. The pledge moved from `/writing/pledge-prohibit-ai-self-improvement-pledge` (which redirects) to `/petitions/prohibit-ai-self-improvement`, and petition fields left the `writing` schema. *(Final)*
- **Homepage spotlight.** A band between the hero and "Where to start" features one entry: the newest writing post, petition or resource with "Feature on homepage" switched on, shown with its description (a petition shows its statement, count and sign button). The pledge leaves the menu. This reverses the beta.4 rule that the menu is the only place the homepage lists destinations. *(Final)*
- **Shorter footer.** The footer keeps the maker line and one row of links: About, Values, Methodology, CC-BY-4.0. The method line ("Built with the help of AI. Every claim has a source, and a person who stands behind it.") leaves the footer; About's "How it is made" covers the same ground. Credits, GitHub and the version move to a "The project" section on About. *(Final)*
- **Three destinations out of the primary nav and homepage menu** until they are reworked: Research ("Company claims, checked"), Turn off AI, and Should I use AI. The pages stay published; Research keeps its sub-nav on its own pages, and the footer still links Methodology. *(Final)*

## 2026-10-04

- **Planning lives in the repo.** New product decisions are recorded here; plans and the roadmap stay in `docs/`. The Drive discovery records and Decisions Log are frozen as history and no longer edited. The discovery handoff in the claude.ai project is retired. *(Final)*
- **Pledge signatures are collected on the site.** A Cloudflare Worker and D1 database (the stack `docs/plans/deferred/public-feedback.md` chose) take name and email, confirm by email, and show a signer's name publicly only if they opt in. Only Brandon receives the signer list. No hosted form in the meantime: the pledge post and its homepage menu entry wait for the Worker, and beta.4 waits with them. Plan: [`docs/plans/completed/petition-signatures.md`](plans/completed/petition-signatures.md). *(Final)*
- **beta.4 scope.** Companies and Products list only entities with at least one published claim (detail pages stay); Values stays in the footer and homepage menu, not the top nav; `research/v1-launch-set.md` is deleted. Details in `docs/plans/completed/refocus-foundation.md`. *(Final)*
