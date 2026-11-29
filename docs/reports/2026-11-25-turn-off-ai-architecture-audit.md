# Architecture audit: Turn Off AI You Didn't Ask For

Status: review, 2026-11-25. Branch `feat/turn-off-ai-phase2`. This audit reads the four reviews of the feature, the two design notes and the code, and asks whether the feature has the right shape. It does not repeat the reviews' findings one by one.

Short answer: the index and the item pages fit the reader's job. The company pages, the device pages and the `step_groups` tags do not earn their cost today, and most of the newest review's proposed fields exist only to repair them. Recommendations A1 (hold the company and device pages) and A2 (replace `step_groups` with one `devices` line) remove the cause of 10 of that review's 16 findings. A3 (show the answer in the index row) removes an eleventh. Together the three reverse four dated decisions, named under each.

IDs in this report: T (theme), B (blind spot), A (recommendation). Other IDs keep the prefix of their report: F (truthfulness review), R (architecture review), U (usability review), PT (page types review).

## What this audit rests on

| Evidence | Source | Limit |
|---|---|---|
| The four reviews, two design notes, `docs/decisions.md`, roadmap entries SITE-CE (guide refresh) to SITE-CI (company and device pages) | Read in full (the usability appendices in part) | None |
| Schema, list logic, loader, index and item page | Read `src/content.config.ts:533-673`, `src/lib/curatedList.ts`, `src/lib/curatedListLoad.ts`, the markup and script of `src/components/CuratedListIndex.astro`, `src/pages/resources/[resource]/[item].astro:1-90` | Not read: the index styles, `ListFacetPage.astro`, `ListItemBody.astro` (searched only), `scripts/check-list-pages.ts` |
| Rendered device and company pages | `curl` of `/on/windows/`, `/on/ios/`, `/company/microsoft/` on the dev server | Text only. No browser, no phone |
| What is live | `git show origin/main:src/content/resources/turn-off-ai.md` and `git merge-base` | Likely, not certain: the local copy of `origin/main` may be stale |
| Approval history | `handoff/2026-11-25-curated-list-poc.md` and `handoff/2026-11-25-turn-off-ai-index.md` in the main checkout | The notes give no reason for the holds |

No reader data exists for this feature. Every statement in this report about what readers want is a judgment, and so is every such statement in the four reviews.

## Themes and root causes

### T1 (the tags are a second, weaker copy of the prose)

Each item says the same thing twice: once in the body and summary, and once in `step_groups` (heading, devices, result). The prose holds the qualifications ("personal account only", "classic Outlook has no switch", "this also turns off text predictions"). The tags cannot. A page built from the tags alone drops every qualification.

- `result` is read in one place only: the device page section headings (`src/pages/resources/[resource]/on/[device].astro:54`). The index and the item page never use it.
- 8 of the 16 page types findings ask for a new field so the tags can say what the prose already says: PT1 (account-wide steps), PT2 (conditions), PT3 (result measured against different things), PT4 (no switch reads as absence), PT8 (products and companies), PT10 (adjacent steps), PT11 (verdict), PT16 (device row summary). Together they propose 11 fields and one renamed value: `scope`, `conditions`, `note`, `part`, `no_setting`, `not_on`, `products`, `companies`, `about`, `verdict`, a per-group `summary`, and `none` renamed to `related`.
- The tags are not stable. Commit 4b644ca retagged two groups hours after the build. Three tags still read wrong against their own item: "Drop Copilot from your subscription" is `off` on `web`, "If your app has no Enable Copilot checkbox" is `off` although it turns other features off too, and "Outlook" is `off` on `windows` although classic Outlook for Windows has no switch (`src/content/lists/turn-off-ai/items/copilot-microsoft-365.md:7-23`).

Root cause: the design treats a judgment ("does this turn it off?") as data. The honest answer is a sentence with conditions. Each new field is one more condition moved out of the sentence, and the list of conditions has no end.

### T2 (page-level promises come back, now built by machine)

The truthfulness review's two high findings were F1 (description promises to disable what cannot be disabled) and F2 (intro promises to take AI back out). Both were about a page-level line that promised more than the items delivered, and both were fixed by hand. The device page then adds a new page-level promise, the heading "You can turn these off", and fills it from agent-written tags. `/on/windows/` on the dev server lists "Copilot in Microsoft 365 apps: Outlook" and "Microsoft Copilot: Windows 11: turn off Ask Copilot on the taskbar" under that heading. The page types review reports these cases in PT1 (account-wide steps), PT2 (conditions) and PT3 (result measured against different things), and answers with more tags. It does not question the heading.

Root cause: any page that sorts steps into "off" and "not off" makes a claim per row that no human wrote as a sentence. The operator approves an item by reading its page, not by reading its rows on six device pages. The skill now asks for that second read (`.claude/skills/curated-list/SKILL.md:18`), which adds review work per item for a page type no reader has asked for.

### T3 (the system is sized for 20+ items; the list has one)

- The usability review's wireframes show 22 or 23 rows; 3 were real and 20 were placeholders. "20+" appears in both design notes as the reason for the index, the filter, the device pages and the search box.
- One item is approved. Three are researched and held. Two are stubs.
- The first commit of the mechanism (7465351) is dated 2026-11-25, 2:37 PM. The company and device pages (4287315) are dated 8:35 PM the same day. All four reviews are dated the same day.
- Likely none of it is live. `origin/main` still holds the page from 2026-03-04 with `layout: guide`. Release `1.0.0-beta.12.2` (index and item pages) is tagged locally and not pushed.
- In a build of that release, the index would show a search box, six device buttons, "1 of 1 guides" and "Open all summaries" above one row. This is read from `CuratedListIndex.astro:47-68` and its script, not seen in a build.

Root cause: the reviews were asked "will this hold at 20 items?" and each answered with structure. No review was asked "how many items can one reviewer keep true?", which sets the real size of the list.

### T4 (approval is the scarce resource, and every addition spends it)

- Every reader-visible field is gated on approval, and any edit to a published item unpublishes it (skill rule 3).
- This cost has already been paid once. The proof of concept published Meta AI and Microsoft Copilot. The index rebuild added `summary` and `step_groups`, which sent both back for approval, and the operator held both. The handoff note records "not now, no change" and gives no reason, so the cause is unsure. The result is on record: a schema change took the list from three published items to one.
- The company and device pages add nine more approval files (three company summaries, six device intros) and two title templates for a list of four researched items. A company summary must be reviewed again each time one of its items publishes or unpublishes.
- Two reviews found that a re-check takes a live guide offline until it is approved again: R4 (one file holds the live text and the draft) and PT5 (a re-check can unpublish a guide). It is still open. Re-checking is the routine operation once the list exists.
- Approval is still a date anyone can type: R2 (approval is not enforced), found by both architecture reviewers, still open.

Root cause: the design counts build cost and never counts approval cost. An item file is 17 to 20 KB, 72% to 82% of its lines are frontmatter, and it holds 24 to 31 source quotes and 6 or 7 evaluation rows. Twenty items is about 500 quotes for one person to stand behind.

### T5 (each review answered its own question)

| Review | Question it was asked | Question it did not ask |
|---|---|---|
| Truthfulness | Is each line supported by the vendor's help text? | Do the steps work on a device? Nobody ran one. |
| Architecture | Is the generic list mechanism sound? | Is "generic" worth anything before a second list exists? |
| Usability | How does one page reach 20+ items? | Should the list reach 20+ items? |
| Page types | Do four page types handle these reader scenarios? | Should there be four page types? |

The reviews total 82 findings (24, 19, 23 and 16) on a feature with one approved item, all written in one day by agents reviewing agents' work. Three of the four reviewed the one-page component that no longer exists, so many usability findings are closed or moot, and nothing records which. The findings arrive faster than one person can sort them.

## Blind spots

### B1 (no step was run on a device)

All four reviews checked text against text. The truthfulness review says so: "No one ran the steps on a device." The reader's whole need is that the steps work today. "Last checked: November 25, 2026" does not tell the reader that the check was a read of help pages. The usability review noted this in U11 (trust line is last and does not say what was checked), and no later review picked it up. No proposed field makes a step more likely to work.

### B2 (nobody costed keeping items current)

The architecture review raised a recheck interval as a low finding, R16 (list items have no recheck interval). No review estimated the work of re-checking an item, or asked how many items one reviewer can re-check before the oldest is stale. The item sources themselves record a setting with "no estimated date" and a plan offered "for a limited time". Unsure: I have no measure of how long one research and approval cycle takes the operator. That number should set the list size.

### B3 (what an item is)

`src/content/lists/turn-off-ai/list.md:15` allows three kinds of item: "one feature, one product, or one kind of setting across products". Microsoft Copilot is a product on one device with seven sub-feature steps. Copilot in Microsoft 365 apps is five products on five devices. Google AI Overviews is one feature with no switch and four workarounds. The device page puts their step groups in one flat list as if they were the same kind of thing. PT3 (result measured against different things) and PT8 (products tied to item fields) both come from this, and neither names it.

### B4 (what this guide offers that others do not)

The page's own further reading describes the Consumer Reports guide as covering Apple, Google, Meta, Microsoft and Samsung. No review asks what a reader gets here that they do not get there. From the reviews' own "works well" lists, the likely answer is the "What doesn't work" callout, the plain "No." or "Partly." answer, and dated sources. None of those needs company pages, device pages or tags. This is my judgment, not a finding from data.

### B5 ("generic curated list" no longer describes the code)

The architecture review's R6 (a second list needs no code only if it has the same shape) said the mechanism was generic only for how-to lists. Since then the shared schema gained `company`, `devices`, `off`/`hides`/`none`, and three title templates. The skill still says "A second list ... No code changes" (`.claude/skills/curated-list/SKILL.md:85-87`). A second list does not exist. The code is a Turn off AI feature with generic names.

### B6 (what the next push does to the live page)

No review compared the release with the live site. The live page is likely the March guide: three full sections (Meta AI, Google AI Overviews, Microsoft Copilot), with the open critical items listed under SITE-CE (guide refresh) in `docs/v1.0.0-roadmap.md:1196`. Release `1.0.0-beta.12.2` replaces it with an index of one guide. That trade may be right, since the March steps are unverified, but nobody wrote it down as a decision. The page types review's "Production today has one published item" describes a build, not the site. `docs/decisions.md:106` also keeps Turn off AI out of the primary nav "until reworked", and nothing says whether one guide counts as reworked.

## Is the structure the right shape?

The reader's job, as every review states it: one product, one device, usually from search or a shared link, wanting to know if it can be turned off and how.

| Page type | Serves the job? | Cost per new item | Verdict |
|---|---|---|---|
| Item page | Yes. Own title, address and share card; opens with the answer. | The item itself | Keep. It is the product. |
| Index | Yes, as a way to find an item. | `company`, `summary` | Keep, simpler: A3 (show the answer in the index row). |
| Device filter on the index | Partly. It narrows a list the reader can already scan at 4 items. | Device tags | Keep as a filter with one line of tags per item: A2 (one `devices` line). |
| Company page | No. At one guide per company it repeats the index group. At two it repeats two rows under a hand-written summary that can drift: PT13 (company page adds little and drifts). | A summary to approve and re-review | Hold: A1 (hold the company and device pages). |
| Device page | Not shown. It answers "what can I change on my iPhone?", a browsing job no review evidenced. It is the only user of `result` and the source of theme T2 (page-level promises come back). | Per-group tags, read again under each device heading; six intros | Hold: A1 (hold the company and device pages). |

A filtered index (`/resources/turn-off-ai/?device=ios`) already lists the guides with steps for a device, with each summary one tap away, at an address the reader can bookmark. The summary carries the conditions in a sentence the operator approved. That is a device page without the per-row promise. What the static device page adds is its own title and share card for a search such as "AI settings on iPhone". No evidence shows that readers search this way.

## Ranked recommendations

Ranked by what holds at 4 items as well as at 20. Sizes are relative; I did not estimate hours.

### Order of work

A2 (one `devices` line), A3 (answer in the index row), A4 (approved version stays live) and A6 (less to read per item) each change the one approved item or the tagged release. Do them as one batch with one re-approval of that item. Done one at a time, they would spend the approval cost that theme T4 (approval is the scarce resource) describes, three or four times.

Release `1.0.0-beta.12.2` is tagged but not pushed. Two orders are possible, and the choice is Brandon's:

- **Batch first, then release.** The first public version of the rebuild has the simpler model. The March page stays live longer.
- **Release as tagged, batch in the next site push.** The rebuild goes live sooner with `step_groups` in the item file. No reader sees `result` in that release, so the reader-visible cost is small.

A1 (hold the company and device pages) needs no work: it is a decision not to merge.

### A1 (hold the company and device pages; do not merge the branch)

- **Change:** leave branch `feat/turn-off-ai-phase2` unmerged. Revisit when the list has enough published items that readers cannot scan it, and a reader need for a device or company view shows up.
- **Reverses:** "Both filter buttons and device pages" and "Company pages with a company summary, and device pages, in phase 2" (both Brandon, 2026-11-25, in `turn-off-ai-index-design.md`), and roadmap item SITE-CI (Turn off AI company and device pages).
- **Removes:** the whole branch, 6 commits and 717 added lines in 29 files. That is two collections (`listCompanies`, `listDevices`), nine content files and their approvals, two routes, two share card routes, two title templates, the facet loader, and the skill rule to re-read each step group under each device heading. It makes moot PT1 (account-wide steps), PT6 (flat device list), PT9 (page types barely link), PT10 (adjacent steps framed as nothing), PT13 (company page drifts), PT16 (device row has no summary), most of PT12 (fixed device set), and both open questions in `turn-off-ai-phase2-design.md`.
- **Worth carrying over:** commit e6f8f14 (index rows open with the question they answer) touches only the index, 8 lines. Commit 4b644ca (two retags) is moot under A2 (one `devices` line).
- **Cost:** the work is built and tested; holding it sets aside one evening's build. A branch that waits will need a rebase later.
- **Reader gains:** no page that says "You can turn these off" over a row with conditions the row cannot show. Loses: a device landing page with its own title. Unsure how much that is worth.

### A2 (replace `step_groups` with one `devices` line per item)

- **Change:** drop `step_groups` (heading, devices, result). Add `devices: [ios, windows, ...]` on the item, meaning "this guide says something about this device", including "there is no switch". The index filter reads it.
- **Reverses:** "Fully off against only hides is recorded per group of steps" (`docs/decisions.md:10`). The index design already made a result filter and badge a non-goal, so with A1 (hold the company and device pages) nothing reads `result`.
- **Removes:** the `result` enum and the judgment calls behind it, the heading-match build check (`stepGroupErrors`, `sameHeading`), about 15 to 25 frontmatter lines per item, one review step, and the script that reorders "Jump to" for `?device=`. It answers PT2 (conditions), PT3 (result measured against different things) and PT4 (no switch reads as absence) with no new field.
- **Cost:** small code change. The reader loses "your device's sections first" in "Jump to". A middle path keeps `devices` per group and drops only `result`; it keeps that feature and the heading check, and leaves PT4 (no switch reads as absence) open.
- **Reader gains:** a guide whose only news for a device is "no switch here" stays in that device's filter, with its summary. Nothing on any page is sorted by a tag the operator did not read as a sentence.

### A3 (show the answer in the index row; hide controls until the list needs them)

- **Change:** print the summary in each row, open, and drop the `<details>` collapse and "Open all summaries". Hold summaries to the two-sentence rule in `list.md` (the approved one has three long sentences). Render the search box and device buttons only above a set number of published items. I suggest 6; the number is arbitrary.
- **Reverses:** the "hybrid index with expandable summaries" (Brandon, 2026-11-25, in `turn-off-ai-index-design.md`), in one respect: rows no longer collapse. The search box and device filter goals stay, behind a threshold.
- **Removes:** the proposed `verdict` field from PT11 (index rows give no verdict until opened), the "Open all summaries" button, and a control bar above a one-row list. The script that opens a row for an old `#meta-ai` link shrinks to a scroll.
- **Cost:** small. At 20+ items the index is longer on a phone than collapsed rows would be (projection); collapse can come back then.
- **Reader gains:** "No.", "Partly." or "On a Windows PC or a Mac, yes" is visible for every guide without a tap.

### A4 (keep the approved version live while a revision waits)

- **Change:** research on a published item writes `items/<slug>.draft.md`; publish replaces the live file. This is the fix from R4 (one file holds the live text and the draft). Render an empty list with a notice in place of the build error when no item is published.
- **Removes:** the "research takes the item off the page" rule, the branch-and-batch workaround in the index design's constraints, and the whole-site build failure when the last item is unpublished.
- **Do not build with it:** the `changes` list and `notice` field from PT5 (a re-check can unpublish a guide). "Last checked" with a newer date is enough until readers ask what changed.
- **Cost:** medium. The loader must ignore draft files in production and show them in dev; the skill's research and publish steps change.
- **Reader gains:** a shared link does not return 404 while a guide is being re-checked. This is the only addition in this report. I rank it above every proposed field because re-checking is the steady work of this list.

### A5 (set the list size by re-check capacity, and say what "checked" means)

- **Change:** decide a re-check interval and how many items the operator can re-check within it. That count is the ceiling for published items, not 20. Change "Last checked" to say what was checked, for example "Checked against Microsoft's help pages on <date>". If the operator tries a step on a real device, the line can say so in words.
- **Removes:** the planning assumption behind theme T3 (the system is sized for 20+ items). No code beyond one label.
- **Cost:** a decision for Brandon, and new copy for approval. Unsure: whether the operator has the devices and accounts to try steps at all.
- **Reader gains:** a trust line that states the method, which answers blind spot B1 (no step was run on a device), and a short list that is current over a long list that is not.

### A6 (cut what the operator must read per item)

- **Change:** keep `evaluation` rows only where the result is `fail` or `unsure`. A row that says `pass` is the research agent grading itself, and no page renders any of them. Key `sources` by URL with a list of quotes, as R14 (sources stored once per quote) proposed.
- **Removes:** about 30 lines per item of repeated criterion text, and repeated source entries (25 entries for about 5 pages in one item).
- **Cost:** small schema change.
- **Reader gains:** nothing directly. The operator's review is shorter, and review time is what limits how many guides exist.

### A7 (small fixes worth keeping from the reviews)

No new fields in any of these.

| Fix | From | Size | Reader gains |
|---|---|---|---|
| Give the "What doesn't work" callout an id and list it in "Jump to" | PT7 (item page hides the structure it has), U8 (most useful sentence last) | Small | One tap to what cannot be turned off |
| Add each item's `###` heading text to the index search string | PT8 (search tied to item fields) | Small; the headings are already loaded | A search for "OneNote" or "taskbar" finds its guide |
| Fail the build when `approved` is earlier than `checked` | R2 (approval is not enforced), its cheap partial check | Small | Text changed after approval is less likely to ship |
| Correct "A second list ... No code changes" in the skill | Blind spot B5 ("generic" no longer describes the code) | One line | None; it stops a wrong plan for a second list |
| Mark each of the 82 review findings fixed, moot or open in one table | Theme T5 (each review answered its own question) | An hour of agent work; no approval needed | None; it gives the operator one list to decide from |

## Proposed additions: build or not

| Proposal | From | Verdict | Why |
|---|---|---|---|
| `scope: device \| account`, or `done_on` and `applies_to` | PT1 (account-wide steps) | Do not build | Only device pages need it. |
| `conditions` list and free-text `note` | PT2 (conditions) | Do not build | The summary and body already say it in a sentence the operator approved. |
| `part` (sub-feature name) | PT3 (result measured against different things) | Do not build | It repairs `result`, which A2 (one `devices` line) removes. |
| `no_setting`, `not_on` | PT4 (no switch reads as absence) | Do not build | The item-level `devices` line covers the filter case. |
| Draft kept apart from the live version | PT5 (a re-check can unpublish a guide), R4 (one file holds the live text and the draft) | Build, as A4 (approved version stays live) | Found twice; the routine operation depends on it. |
| `changes` list, `notice` | PT5 (a re-check can unpublish a guide) | Do not build yet | No reader has asked what changed. |
| Group device rows by item | PT6 (flat device list) | Moot | No device pages. |
| Result and device labels under each heading | PT7 (item page hides the structure it has) | Do not build | Needs the tags A2 (one `devices` line) removes; headings already name the device. |
| `products` list | PT8 (search tied to item fields) | Not now | Try heading text in search first. Revisit when search has enough rows to matter. |
| `companies` list | PT8 (search tied to item fields) | Do not build | No cross-company item exists. |
| Static "By device" links, item-to-company links | PT9 (page types barely link) | Moot | No device or company pages. |
| Rename `none` to `related`, add `about` | PT10 (adjacent steps framed as nothing) | Moot | The section exists only on device pages. |
| `verdict` enum | PT11 (index rows give no verdict until opened) | Do not build | The summary's first words are the verdict; A3 (answer in the index row) shows them. |
| Device ids in the list's config | PT12 (fixed device set) | Do not build | No TV, watch or car item exists. |
| Company page only at two guides, plus an approval-date check | PT13 (company page drifts) | Moot | No company pages. |
| "Not covered yet" line | PT14 (products not covered look like "no AI") | Do not build | It promises coverage on no schedule; the review marks the same doubt. |
| Image `heading` | PT15 (images not tied to a step group) | Do not build | At most two images per item. Unsure: an image placed in the body Markdown may do this with no field. |
| Per-group `summary` | PT16 (device row has no summary) | Moot | No device pages. |
| Approval digest and an operator-only `inv` command | R2 (approval is not enforced) | Later | Real protection, but A4 (approved version stays live) comes first. |
| `lists` collection with criterion ids | R5 (nothing validates `list.md`) | Do not build | Serves a second list that does not exist. |
| `fields` record as an extension point | R6 (generic only for the same shape) | Do not build | Same. |
| Recheck interval with a build warning | R16 (no recheck interval) | Decide the interval under A5 (list size by re-check capacity); skip the build warning | A build that changes with the date and no commit is hard to reason about. |
| Save list, Copy link, Print buttons | Usability wireframes | Do not build | Item pages already give each guide an address to bookmark, share and print. |

## What to remove that exists today

| Remove | Where | Under |
|---|---|---|
| Company and device pages, their collections, cards, checks and nine content files | Branch `feat/turn-off-ai-phase2` only | A1 (hold the company and device pages) |
| `step_groups`, `STEP_RESULTS`, `stepGroupErrors`, `sameHeading`, the `?device=` reorder script | `src/content.config.ts`, `src/lib/curatedList.ts`, `src/lib/curatedListLoad.ts`, `[item].astro` | A2 (one `devices` line) |
| Collapsed rows, "Open all summaries", and the control bar on a short list | `src/components/CuratedListIndex.astro` | A3 (answer in the index row) |
| The error on a list with no published items | `src/lib/curatedListLoad.ts:38-40` | A4 (approved version stays live) |
| `pass` evaluation rows; one source entry per quote | Item frontmatter and schema | A6 (less to read per item) |
| The claim that a second list needs no code | `.claude/skills/curated-list/SKILL.md:85-87` | A7 (small fixes) |

I would keep the per-item share cards, the breadcrumb, the published-only loader and the image check. They are built, each serves the item page, and none adds work per item.

## Claims I am unsure of

- That nothing from the rebuild is live, and that the live page is the March guide. Both rest on a local `origin/main` that may be stale.
- Why the operator held Meta AI and Microsoft Copilot after the schema change. The handoff note gives no reason; the added fields may not be the cause.
- That a device landing page has little search value. No search data was available.
- That open summaries stay readable on a phone at 20+ items.
- That the three `off` tags named in theme T1 (the tags are a second, weaker copy of the prose) are wrong. They read wrong against the item's own prose; the operator approved the item with them.
- The threshold of 6 items in A3 (answer in the index row), which is arbitrary.
