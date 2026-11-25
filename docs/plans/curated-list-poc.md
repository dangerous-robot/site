# Curated list proof of concept (SITE-CE, Turn off AI guide refresh)

**Status**: built, 2026-11-25 (proof of concept on branch `feat/curated-list-poc`; merge pending). Work item: SITE-CE (Turn off AI guide refresh), site line of `docs/v1.0.0-roadmap.md`.

## Goal

An operator curates a list of researched items. Each item has a title, a body, optional images, optional item criteria, and a state (`not-researched`, `researched`, `published`). Global criteria apply to every item in a list. Only the operator moves an item to `published`. The first list rebuilds `/resources/turn-off-ai/`. A second list needs new files, not new code.

## Architecture

| Part | What | Why |
|---|---|---|
| Content collection `listItems` | One markdown file per item: `src/content/lists/<list>/items/<slug>.md` | Astro already validates, renders and builds markdown. State lives in git, so every change has history. |
| List file | `src/content/lists/<list>/list.md`: name, the resource page it feeds, global criteria, research notes | Read by the skill and the research agent, never rendered. It sits outside the collection glob (`*/items/*.md`). |
| Component `CuratedList.astro` | Renders the published items of one list, in `order` | One generic renderer; the resource page names the list in `data.list`. |
| Resource layout `list` | Replaces layout `guide` and `TurnOffGuide.astro` (the only user) | The page keeps its URL, intro and further reading. |
| Project skill `.claude/skills/curated-list/SKILL.md` | The operator interface: add, edit, research, review, publish, unpublish, remove, status. Holds the research brief for the Opus agent | Judgment stays with Opus, so there is no pipeline code. A session in this repo can do every request. |

Rejected: a plugin (reuse across repos is not needed yet); a Python tool like RAIA's `catalog.py` (the schema check at build time covers validation); the research pipeline in `pipeline/` (built for claims and verdicts, not how-to items).

## Item format

```yaml
---
title: Meta AI
subtitle: WhatsApp, Instagram, Facebook, Messenger   # optional line under the title
state: published            # not-researched | researched | published
order: 1
criteria:                   # item criteria, in addition to the list's global criteria
  - Say whether blocking Meta AI stops Meta training on the reader's data.
images:                     # optional; files beside the item, same shape as post images
  - src: ./images/meta-ai-1.png
    alt: ...
    credit: Screenshot by Dangerous Robot, 2026-11-25
    caption: ...            # optional
sources:                    # one per fact a step relies on
  - url: https://...
    title: ...
    quote: "..."            # the words that support the step
    accessed: 2026-11-25
evaluation:                 # one row per global and item criterion, written by research
  - criterion: ...
    result: pass            # pass | fail | unsure
    note: ...
checked: 2026-11-25         # date of the last research pass
approved: 2026-11-25        # date the operator approved publication
---
Reader-facing markdown body.
```

Build-time rules (zod `superRefine`): `published` needs `approved`, `checked`, at least one source and an evaluation; `researched` needs `checked` and an evaluation. `not-researched` needs only `title`, `state`, `order`.

## State rules (in the skill)

- Research writes `researched` at most, and `checked`, `sources`, `evaluation`, the body and images.
- Only the skill's publish step writes `published`, with `approved` set to today, and only after the operator says yes in the conversation.
- Any edit to the body, sources or images of a published item sets it back to `researched` and removes `approved`. A typo fix is no exception in this proof of concept.
- Unpublish sets `researched` and removes `approved`. Remove deletes the item file and its images, after the operator confirms.

## Global criteria (turn-off-ai list)

From the SITE-CE (Turn off AI guide refresh) issue list (CRIT-1 to CRIT-5) and the page's purpose:

1. Each step names the exact menu labels, and a source from the last 12 months supports each label, or the body says plainly that the step is unconfirmed.
2. Steps that work come first. A step that only hides the feature says so.
3. The body says what the reader cannot turn off.
4. Every number and every claim about availability (platforms, regions, editions) has a source; none is attributed to the wrong subject.
5. A non-technical reader can follow it; any technical step (registry, PowerShell) is marked as such.
6. Plain, direct copy in the site voice (`docs/mission-and-voice.md`); no marketing words.

## Research step

The skill starts one `general-purpose` agent with `model: opus` per item. The brief gives it the list file, the item file, the format above and these instructions: search the web, prefer the vendor's own help pages, quote sources, write the body, judge each criterion, set `researched`. The agent reports what it could not confirm and which tools it used.

Source rules in the brief:

- Each quote is copied from a page the agent fetched in this run.
- A page that refuses the fetch makes the step unconfirmed.
- Text on the old page is a lead, never a source.

Screenshots: plain headless Chrome, saved beside the item, with no user-agent change or other way around a bot check (Google Search shows headless Chrome a captcha, so it gets capture requests instead); only pages a browser can reach without signing in. The agent crops each image to the feature, so no IP address, location or account detail shows. The operator session reads every image before the item references it or a commit includes it. If the agent cannot capture a page, it returns capture requests (URL and what to show); the item stays text-only unless the operator supplies an image.

The skill lives in the worktree, which this session's Skill tool does not load. This session reads the worktree's `SKILL.md` and follows it word for word for research, review and publish. All topic text stays in `list.md`.

Review: before asking, the operator session shows the item path, the dev URL, and every `fail` and `unsure` evaluation row, and re-fetches two or three sources to check the quotes. Approvals come as answers from the operator; a task notification is not approval.

Images need no row on the credits page: they are Dangerous Robot captures of public pages, with a credit line on each figure.

## Page

`turn-off-ai.md` keeps its title, description, intro and further reading; `layout: list`, `data: { list: turn-off-ai, further_reading: [...] }`. The component keeps the current look: pill nav, one section per item with the `return-top` link, item body as markdown, figures with credit, "Last checked" line, a collapsed sources list, further reading.

Kept / dropped from `TurnOffGuide.astro`:

| Feature | Fate |
|---|---|
| Pill nav, section anchors (`meta-ai`, `google`, `copilot` from item slugs), return-to-top, callout and last-verified styles | Kept |
| Structured steps, "what doesn't work" callout, where-it-shows line | Become markdown in the body; `subtitle` covers where-it-shows |
| FAQPage JSON-LD and HowTo JSON-LD (built from structured steps) | Replaced by the page's Article JSON-LD plus a separate ItemList of published item titles; structured steps no longer exist |

Dev preview: in `astro dev` only, researched items render with a "Not published" label so the operator can review them on the page. A production build shows published items only.

## Steps

1. Move this plan to `docs/plans/` with a Review history row; update the SITE-CE roadmap entry (kind now a planned site feature, plan link); register the work item in the worktree.
2. Collection `listItems` in `src/content.config.ts`; `resources.layout` gains `list`, loses `guide`.
3. `CuratedList.astro` (sources list and "Not published" label reuse the callout and footnote patterns); `[...slug].astro` and `resourceSchema.ts` handle `list`, and the HowTo helpers go; delete `TurnOffGuide.astro`; update `docs/architecture/site.md`.
4. Seed `list.md` and five items as `not-researched`: meta-ai, google, copilot, apple-intelligence, gemini-google-apps. Each of the first three carries one item criterion from CRIT-2 to CRIT-5. Rewrite `turn-off-ai.md`.
5. Write the skill.
6. Code review by the advisor; fix.
7. Research google first (it has a proven image path); advisor reviews it; adjust brief; operator approves; publish.
8. Research meta-ai and copilot (in parallel); operator approves each; publish.
9. Worktree dev server on port 4331; screenshot; item/state list; grep served HTML for `id="meta-ai"` present and `id="apple-intelligence"` absent; `npm run check:types`, `npm run test:site`, `npm run build`.
10. Commit on `feat/curated-list-poc`; merge to main only on Brandon's word.

## Risks

- RISK-1 (lost reader content): Apple Intelligence and Gemini items stay off the page until researched, and the old page has no such sections, so nothing is lost.
- RISK-2 (SEO): HowTo and FAQPage structured data go away.
- RISK-3 (copyright): screenshots are of public pages, used to show a setting; credit line on each.

## Review history

| Date | Reviewer | Result |
|---|---|---|
| 2026-11-25 | Advisor (Fable 5.2), design and plan | Approved with changes: one collection, publish-only-by-operator rule, sourced quotes, screenshot privacy, worktree skill loading, registration order. All applied. |

## Outcome (2026-11-25)

- Six items: meta-ai, copilot and copilot-microsoft-365 published (Brandon approved each); google researched and held by Brandon; apple-intelligence and gemini-google-apps not researched. copilot-microsoft-365 was added when google was held.
- Sources gained an optional `date`; criterion 1 now counts a vendor help page fetched in the run as current and needs a quote that places each label (`list.md` is the current text).
- The skill gained `rework`. Research never changes the user agent or works around a bot check.
- Open: the page description still names Google AI Overviews; it follows the google decision. Google rework notes from review: source the `udm=14&q=%s` URL and the address-bar-only claim; mark the custom search engine technical; move the Edge steps out of the Chrome heading; give readers the store page, not the add-ons API, as the Firefox source; drop the user count from the image alt text.
- Known limits: approval is enforced by the skill, not the build (the build checks only that a published item has an approval date); a wrong `data.list` shows an empty page in dev and fails the production build.
