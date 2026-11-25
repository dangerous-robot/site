# Architecture review: the generic curated list

Date: 2026-11-25. Branch `feat/curated-list-poc`, code as of 6dfda42. Two independent, adversarial reviews: one by Fable and one by Opus. Neither saw the other or the earlier reviews, and each read the code before the plan (`docs/plans/curated-list-poc.md`).

Scope: the generic mechanism: the `listItems` collection (`src/content.config.ts`), `src/lib/listSchema.ts`, `src/components/CuratedList.astro`, the `list` layout in `src/pages/resources/[...slug].astro`, `list.md`, and the `curated-list` skill. The Turn off AI list appears only as the example.

"Agreement" shows which review found the item: F (Fable), O (Opus), or both. "Observed" means a command or the built `dist/` showed it. "Read" means it follows from the code. I checked R1 and R3 in the worktree on 2026-11-25. For R1, the filter in `src/lib/remarkResearchMarkup.ts:33-39` covers only `research/`. For R3, `dist/_astro/google-1.CMw5t7JE.png` is in the 1:05 PM build.

## Verdict

Both reviews say to keep the design. Files in git, a three-state field, a schema check at build, one renderer and a skill are the right size. The build proves less than the skill promises: "a published item has a date, a source and an evaluation row". It does not prove that the operator approved this text, that the text met its criteria, or that the Markdown is safe. It is a proof of concept for one how-to list, not yet a generic mechanism.

- **Before merge:** R1.
- **Before a second list:** R2 to R5, and the decision in R8.
- **Before a list passes about 12 to 20 items:** R9. The usability review and the wireframes cover the reader side of R9.

## Findings

### High

| ID | Where | Problem and failure | Agreement | Fix |
|---|---|---|---|---|
| R1 | `src/lib/remarkResearchMarkup.ts:33-39`, `astro.config.ts:13-18` | The filter that strips raw HTML and `javascript:` links runs only on files under `research/`. An agent writes list item bodies from third-party pages, and they live in `src/content/lists/`. Copied markup such as `<img onerror=...>` or a `javascript:` link would reach dangerousrobot.org. The review step reads rendered text, not markup. Observed: `isResearchFile()` returns false for a list item path. | F | Add `src/content/lists/` to the filter and add a test case. One small change. |
| R2 | `src/content.config.ts:535-536, 575-580`, `SKILL.md:26-28` | Approval is a date anyone can type. Code enforces none of the three safety rules: operator approval, an edit drops the item to `researched`, and every label has a source. A typo fix in a published body, a research agent that writes `published` itself, or a copied item file all ship unreviewed text. `src/content/` is also outside the release gate. The code comment says the build refuses an unapproved publish; the plan (line 134) admits that it does not. | both | At approval, store a digest of the reader-visible fields (title, subtitle, body, images, sources). Fail the build on a mismatch. For a real guard, approval is an `inv` command that the operator runs and agents are denied, the same pattern as the Worker deploy. A cheap partial check: require `approved >= checked`. |
| R3 | `src/content.config.ts:546-551` | Images from unpublished items ship in the production build. The `image()` schema helper imports every item's images whatever its state. Observed: the held Google item's PNG is in `dist/_astro/`; its text is not. A screenshot that shows an account name, or one the operator rejected, would go public at a hashed URL. | both (O high, F medium) | Keep draft images out of the collection until publish (see R4), or make `src` a string and import images for published items only. Add a build check. |
| R4 | `SKILL.md:28, 40, 51`, `CuratedList.astro:28-30` | One file holds both the live text and the draft. A recheck rewrites the file and sets `researched`, so the live item leaves the page until re-approved. A batch of 10 rechecks on a 30-item list removes a third of the page. A list with zero published items throws, and that fails the whole site build and deploy for an unrelated push. | both (F high, O medium) | Research writes `items/<slug>.draft.md`, and publish replaces the live file. Render an empty list with a notice (and `noindex`) in place of the throw, once R5 validates the list name. |

### Medium

| ID | Where | Problem and failure | Agreement | Fix |
|---|---|---|---|---|
| R5 | `list.md:1-11`, `content.config.ts:539, 560-564` | Nothing reads or validates `list.md`. Its `page:` and the page's `data.list` point at each other with no check. Evaluation rows copy the criterion text, so after a criterion changes, published items still "pass" the old wording. A `fail` row can publish. | both | Load `list.md` as a `lists` collection with a schema. Give criteria short ids. For a published item, require one row per current criterion and no `fail` row. |
| R6 | `content.config.ts:540-566`, `CuratedList.astro:67-119, 194-261`, `SKILL.md:81-83` | "A second list needs no code changes" holds only for a list shaped like the first. Each list shares one schema, one renderer and how-to CSS. An unknown key such as `price:` is dropped silently (observed), and so is a typo such as `critera:`. Every source needs a quote, which a list of picks may not have. | both (O high, F medium) | Make the item schema `.strict()`. Choose one extension point, such as a `fields` record declared in `list.md` and shown as a facts row. Move the how-to rules out of the skill into `list.md`. Correct the claim in `SKILL.md:83` now. |
| R7 | `CuratedList.astro:39, 80, 123`, `SKILL.md:35` | Item anchors share one id space with body heading ids (`outlook`, `whatsapp`) and layout ids. Two items with a "### Windows 11" heading, or an item file named `outlook.md`, give duplicate ids, and a shared link lands on the wrong item. Today there are no duplicates (observed). Only the skill reserves the `top` and `further-reading` anchors. | both | Prefix body heading ids with the item slug. Fail the build on a duplicate or reserved anchor. |
| R8 | `AGENTS.md:62-76`, `README.md:58`, `docs/runbook.md:280-283`, `release_common.py:46-54` | Agent-researched, sourced content sits in `src/content/`, so by folder it is an MIT "site file". It can ship in a site push (`beta.N.1`) with no research checks. Its license is unclear, and long verbatim third-party quotes and vendor screenshots can't be relicensed. If research moves to its own repo, which side lists go to is undecided. | both | **Decision for Brandon:** are lists research content or editorial content? If research, move them to `research/lists/`; the R1 filter then applies with no change. If editorial, add `src/content/lists/` to the release table and state the license. In both cases, keep quotes short and credit screenshots to their owners. |
| R9 | `CuratedList.astro:67-77, 79-120`, `resources.css:193-234` | One page and one sideways-scrolling row of pills do not reach 50 items. Each item is about 8.5 KB of HTML (measured), so 100 items is about 860 KB before images. The weight is workable; the navigation is not. A search result for one product lands on a page of 50. | both | Nothing for the proof of concept. Before about 12 to 20 items: groups, filtering, or one page per item. See the usability report and wireframes. |
| R10 | `package.json:15-20`, `tests/e2e/` | No test or check covers the list rules: production shows only published items, there is no dev label in `dist/`, anchors are unique, and the schema state rules hold. A refactor of the `showStates` line could show drafts in production and nothing would fail. | F (O noted the missing schema test) | Add a `check:lists` script to `npm run check`, plus a unit test of the `listItems` state rules. |

### Low

| ID | Where | Problem | Agreement | Fix |
|---|---|---|---|---|
| R11 | `resourceSchema.ts:63-116`, `CuratedList.astro:44-60` | The structured data is two unlinked nodes, an `Article` and an `ItemList`, with URLs from two sources (a constant and the request URL). Correct today. Whether fragment URLs count in an `ItemList` is not checked. | both | Add a `list` case to `buildResourceSchema` and nest the ItemList as `mainEntity`. |
| R12 | `CuratedList.astro:25-27`, `[...slug].astro:39-46` | The "published items of list X" filter is written twice. `dateModified` follows `checked`, not publication. | both | One `getListItems()` helper in `src/lib/`. Use `max(approved, checked)`. |
| R13 | `content.config.ts:544` | `order` has no uniqueness check and no tie-break, and inserting an item means renumbering. | both | Tie-break on the slug, fail on duplicates, and number in gaps of 10. Or keep the order as one array in `list.md`. |
| R14 | `meta-ai.md:23-140` | Sources are stored once per quote (25 entries for 5 URLs). Item files are 15 to 19 KB, mostly frontmatter, and a hand edit is error-prone. The quote check is a manual sample. | both | Key sources by URL with a `quotes` array. Optionally, add a network script that re-fetches sources and finds each quote. |
| R15 | `SKILL.md:39-41` | The skill allows research in parallel, but its post-research check expects only one item's files to change. | O | Check only paths under the item's own slug, or use one worktree per agent. |
| R16 | `content.config.ts:565` | List items have no recheck interval; claims do. How-to steps go stale fast. | O | An optional `recheck_days` in `list.md`, with a build warning. |
| R17 | `content.config.ts:425-430`, `listSchema.ts:7-12` | `further_reading` exists in two shapes with one name. | F | Use one shape, or rename the list version. |
| R18 | `docs/architecture/site.md:21-32`, `docs/runbook.md:45`, `resources.css:125, 259` | Docs are out of date: "eight collections" with no `listItems` row, and the old "guide" layout name. | both | Update. |
| R19 | various | Smaller risks. A `slug:` frontmatter key replaces the entry id and drops the item silently. The dev preview depends on `import.meta.env.DEV`. The skill hard-codes the macOS Chrome path and `sips`. | F | Cover with R10; note the Mac dependency in the skill. |

## Code against plan

| Plan | Code |
|---|---|
| "A second list needs new files, not new code" (line 7) | True only for the same item shape (R6) |
| `resourceSchema.ts` handles `list` (line 107) | No `list` case; it falls through to the Article default (R11) |
| Topic text stays in `list.md` (line 83) | `SKILL.md:68-75` holds how-to rules |
| Any edit drops the state (line 57) | No code enforces it (R2) |
| Global criterion 1 needs a source from the last 12 months (line 64) | `list.md` now counts a vendor page fetched in the run as current; the plan's copy is stale |

## What is sound

- One Markdown file per item in git, with readable diffs and history.
- The schema checks the state rules at build: `published` needs `approved`, `checked`, a source and an evaluation.
- Production renders only `published`; unpublished text is absent from `dist/` (observed).
- The dev preview labels unpublished items on the real page, which makes review possible.
- The page and the list are coupled by one string, and the collection base path is one string.
- No pipeline code: the research step is a brief.
- Images use `astro:assets`, with alt text and credit required.
- The CMS cannot change an item's state today. It has no lists collection, and its resources filter hides `layout: list`. Adding a lists collection to the CMS would reopen this.

## Source drafts

The two agent drafts were in the session scratchpad and are not kept. This report includes every finding from both.
