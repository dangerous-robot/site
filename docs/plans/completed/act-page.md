# Act page and petitions list

**Status**: Complete (2026-11-25); ships in `1.0.0-beta.12.1`  
**Roadmap item**: SITE-CD (Act page and petitions list), `docs/v1.0.0-roadmap.md`  
**Branch**: `feat/act-page`, squash-merged to `main` on 2026-11-25.

## What a reader gets

- `/act/`: one page that says what a person can do about AI safety, with links to do each thing.
- `/petitions/`: open AI safety petitions run by named organizations, and the site's own closed pledge.
- The pledge page reads as closed and stays up.

## Decisions (operator, 2026-11-25)

| Question | Answer |
|---|---|
| URLs | `/act/` and `/petitions/`. The pledge keeps `/petitions/prohibit-ai-self-improvement/`. |
| Navigation | Act replaces Pledge in the top row. Petitions is the link under Act. |
| Which petitions | The organizer is a named nonprofit or a named group of public signers. The ask is a limit, pause or law on advanced AI. The sign page was loaded and seen open on the date shown. Fewer than 5 qualify: list those. |
| Release | Site line (a site push, `beta.12.1` if `main` holds no research or pipeline change). |
| Closing the pledge | The pledge file carries a `petition_closed` date, so the page is closed without a production change (operator, 2026-11-25: no production change during this work). The operator closes the database row after the site push. |
| Homepage spotlight | Act takes the spotlight. The pledge loses `featured`. |

## Design

All within `docs/architecture/site.md`: the tokens in `src/styles/tokens.css`, Georgia headings, system body text, the `chip` and card patterns already on the site. No new font, color or script.

- **Act page.** `Base` with the standard nav. The page is a numbered ladder of actions, from the smallest step to the largest, each a row with a large numeral, a verb heading, one or two sentences and one link. The ladder is the distinctive part: the numerals are set large in the heading face, and the steps rise in effort. No image, no client script.
- **Petitions index.** A list of entries. Each shows the petition name, the organizer, one plain sentence on the ask, a "Sign at {site}" link that opens the organizer's page, and "Checked open {date}". A note above the list gives the rule and says a listing is not an endorsement of every word. The closed pledge sits below under "Closed".
- **Data.** `src/data/petitions.ts`: a typed array (name, organizer, ask, url, checked date, optional note). One source for the index and the count on the Act page. A unit test checks each entry has an https URL and a check date that is not in the future.
- **Pledge closed.** `PetitionSign.astro` already hides the form when the Worker says closed, and `closeState` now applies the file's `petition_closed` date to the Worker's answer. The bot check script loads only when a reader starts the form, so a closed page never requests it. Other changes: the privacy line under the form hides with the form; the breadcrumb "Petitions" links `/petitions/`; the description and body drop the request to sign.
- **Spotlight.** `getSpotlight` returns the newest featured entry as before. With none featured, the homepage shows a fixed Act band in the spotlight slot. `site.md` § Homepage records the rule.
- **Navigation.** `nav.ts`: `{ href: '/act/', label: 'Act', links: [{ href: '/petitions/', label: 'Petitions' }] }`. The homepage menu entry for the pledge becomes Act, shown in the dropdown; a second visible entry points to the petitions list.
- **Resources page.** "Our resources" gains an entry for Act.

## Steps

1. [x] Data file and test for the outside petitions (after the open check of each sign page).
2. [x] `/petitions/` index page.
3. [x] `/act/` page.
4. [x] Pledge page changes for the closed state; content edits to the pledge file.
5. [x] `nav.ts`, homepage spotlight and menu, resources hub.
6. [x] e2e and unit tests that name "Pledge" or the old menu.
7. [x] Docs: `site.md` (routes, homepage, navigation), `petitions.md`, runbook line on re-checking the list, `CHANGELOG.md`.
8. [x] copy-review on the new and changed copy; fix findings.
9. [x] `npm run check`.
10. [x] Lighthouse, mobile, on a production build served from the worktree: `/`, `/act/`, `/petitions/`, the pledge page, `/resources/`. Reports: `handoff/act-page-lighthouse/` in the main checkout.
11. [x] Web Sustainability Guidelines check on the built pages: page weight, no third-party request, images lazy-loaded.
12. [x] Code review pass (independent agent, fixes in `5f2077f`); commit.

## Operator steps

- Done 2026-11-25: signer emails exported.
- After the site push: close the pledge row in production (`docs/runbook.md` "Close a petition"). The daily cleanup deletes the emails of a closed petition within a day, so export again first if new signers arrived.
- Read the copy and the petition choices before merge.
- No Worker deploy: the Worker already refuses a signature on a closed petition (`workers/api/src/index.ts`, sign, confirm and inbound email paths).
