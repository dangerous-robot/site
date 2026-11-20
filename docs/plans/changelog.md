# SITE-BS: Changelog

**Status**: `done` (Brandon reads the copy before the beta.11 tag)
**Work item**: SITE-BS (Changelog) in `docs/v1.0.0-roadmap.md`, beta.11, minor.

## Goal

A changelog in the repo (`CHANGELOG.md`) and a public `/changelog/` page that renders it for readers who are not developers. The only link to the page is on the `/research` version line.

## Decisions

- Brandon, 2026-11-18: each release lists Site, Research pipeline and Research content. Tooling-only changes are left out. The only link to the page is on the `/research` version line. The backfill starts at beta.3.
- Brandon, 2026-11-19:
  - Research content is summarized, not listed claim by claim: "Nine new claims published", "Two claims rechecked". A claim is named, with a link, only when it is important, for example a homepage claim. A changed verdict is not a changelog entry (Brandon, 2026-11-19): the claim records it in its `corrections` list, and the claim page shows it as a dated "Corrected" note.
  - There is no per-claim link list and no `#corrections` anchor. A correction shows on its claim page; the changelog intro links `/corrections/` once.
  - The Watch page is credited to beta.9.
  - Present-tense headings and no empty groups, as § Format says. The two "Brave Browser is hosted on renewable energy" entries (beta.4 verdict change, beta.7 removal) are left out.

## Format of CHANGELOG.md

- `# Changelog`, an intro paragraph, then one `##` section per release, newest first.
- Heading: `## Version 1.0.0-beta.N (Month D, YYYY)`, with the tag date (`git log -1 --format=%cs <tag>`). Site pushes (`beta.N.1`) get their own section.
- While a beta is in progress, its section is already named `## Version 1.0.0-beta.N`, with no date. The release commit adds the date. The file is written in the present tense at every stage: no "Unreleased", no "yet".
- A release lists up to three `###` groups, in this order: `Site`, `Research pipeline`, `Research content`. A group with no entries is left out, heading included.
- Entries name only changes a reader would notice or care about, in one short clause each. No reasons, mechanics, timing of later steps, or minor moves and wording edits. No work-item IDs, commit hashes, file paths or command names.
- Left out: CI, dependency and security bumps, agent tooling and release checks.
- Links are site-relative and end in a slash (`trailingSlash: "always"`). A link to a claim must point to a published or archived claim, because drafts are not built in production.

## Build

| Step | File |
|---|---|
| Changelog content, backfilled from beta.3 | `CHANGELOG.md` |
| Page: `Base` with `layout="reading"`, `Breadcrumb`, then the Markdown, as on `/privacy` | `src/pages/changelog.astro` |
| Version line: "The site is at version X (changelog)." | `src/pages/research/index.astro` |
| Format check, run by `npm run test:site` (so `npm run check`, `inv check` and CI run it) | `src/lib/changelog.ts`, `src/lib/changelog.test.ts` |
| e2e: the page renders, and `/research/` links to it | `tests/e2e/changelog.spec.ts` |
| Release step: write the changelog entry before the tag | `docs/runbook.md` § Releasing |
| Status report names the changelog entry while it is open | `.claude/skills/release-triage/SKILL.md` § Reporting release status |
| Copy review register | `.claude/copy-review.md` § Registers: `CHANGELOG.md` is `changelog` |

The page imports `CHANGELOG.md` as a Markdown component. The file's own `# Changelog` is the page's only `h1`. The Markdown goes through `remarkResearchMarkup` (`astro.config.ts`); a file outside `research/` keeps its links and HTML.

## Format check

`changelogProblems(text, version, claimStatus)` in `src/lib/changelog.ts` returns a list of problems:

- The top `##` heading is `Version V` or `Version V (date)`. With the `VERSION.md` version it needs the date, because the release commit adds it. With any other version it has no date: that section is the release in progress.
- Every `##` section has one or more of the three `###` groups, in order, and no others. A group heading with nothing under it is a problem.
- Every `/research/claims/<path>/` link names a claim whose status is `published` or `archived`.

## Checks that see a new page

| Check | Effect |
|---|---|
| Sitemap | `/changelog/` is added and stays indexable; the noindex rule matches only claim pages |
| `check:watch`, `check:flyers`, `check:citations`, `check:reviewers` | Not affected |
| `lint:md` | Lints only `research/**/*.md` |
| Release tag check | `CHANGELOG.md` is not a research path; the `/research` edit makes this item ship with beta.11 |
| Link checker | None exists; the format check covers claim links in this file |

## Status checklist

- [x] Plan and decisions
- [x] `CHANGELOG.md` backfilled from beta.3 to beta.10, plus the beta.11 section
- [x] `/changelog/` page and the `/research` link
- [x] Format check and e2e test
- [x] Runbook § Releasing step and the release-status line
- [x] Copy review of the file and the page
- [ ] Brandon reads the copy before the beta.11 tag
