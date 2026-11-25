# Usability review and wireframes: Turn Off AI You Didn't Ask For

Date: 2026-11-25. Branch `feat/curated-list-poc`. Three Fable agents worked on this. One reviewed the current page, and two drew wireframes in opposite directions: one keeps a single page, the other splits the guide into an index plus one page per item. The readers are ordinary people who want one AI feature off. Many arrive from search on a phone. The page has 3 published items and will grow to 20+.

Wireframes (open in a browser):
- `/Users/brandon/dev/ai/dangerous-robot/site-worktrees/curated-list/docs/mockups/turn-off-ai-findability/single-page/index.html`
- `/Users/brandon/dev/ai/dangerous-robot/site-worktrees/curated-list/docs/mockups/turn-off-ai-findability/split-pages/index.html`

## Recommendation

Build the **hybrid index with expandable summaries** from the split direction (`split-pages/hybrid-summaries.html`).

The two wireframe agents worked separately and arrived at nearly the same index: rows grouped by company, each opening in place, with a search box. The difference is where the full steps live.

- The single-page "collapsed rows" variant keeps the steps inside the row.
- The hybrid gives each item its own page.

Only the hybrid meets redesign requirement 3: each product has its own address, title and share preview. On one page, every shared link and every search result shows the generic page title and lands at the top of the page (U3, U4).

The hybrid is also the cheapest split variant. It needs one new item field, `company`. It keeps today's `#meta-ai` links working, and it works with JavaScript off. Add device pages (the "static collection pages" variant) at about 10 items. Leave the client-side filters until readers show a need.

If per-item pages are out of scope, the single-page fallback is "collapsed rows that open in place" (`single-page/collapsed-rows.html`).

### Decisions for Brandon before a build

- **Q1. Result per step, not per item:** "fully off" versus "only hides" belongs to each step group, not to the item. Microsoft Copilot has both, and Meta AI has no off switch at all. One badge per item loses information, and device and result filters can combine wrongly. Choose one: a three-value field (off, partly, only hides), a badge only where the whole item has one answer, or no result filter.
- **Q2. Who fills the new fields:** the items have no `company`, `devices` or result fields. The research step can fill them, or the operator can fill them at approval.
- **Q3. Summary text:** the hybrid summary and the share description come from the start of the item body. Meta AI's answer ("No setting in any of these apps turns it off") is its third sentence, so a cut misses it. Either hold items to the one-or-two-sentence opener rule in `list.md`, or add a `summary` field. This also helps truthfulness findings F1 and F2 (the page promises more than the items deliver).
- **Q4. Item page title:** the share preview uses "How to turn off Meta AI", and the page heading stays "Meta AI". Confirm the wording.

## Usability review of the current page

The review used full-page screenshots (1280 and 520 wide), the dev server HTML and the source. Not tested: a real phone, a screen reader, keyboard order in a browser, the light theme, the production build. Today the phone page is about 3,000 px per item, so 20 items is likely 60,000 px or more (70+ screens). Paths are relative to the worktree.

### Findings

#### High

| ID | Where | Problem for the reader | Worse at 20+ |
|---|---|---|---|
| U1 | Whole page; `src/components/CuratedList.astro:79-120` | Every item is printed in full on one page. A reader who wants one product must pass every product before it. No item is collapsed, and no short list of all products exists. | Yes, the main scaling problem. Length grows by about 3,000 phone pixels per item. |
| U2 | "Jump to" row, phone top and desktop top; `src/styles/resources.css:219-229` | The only index is one row of pills that scrolls sideways. On the phone 2 of 5 pills are visible and the third is cut ("Microsof"). On desktop the fourth pill is cut and "Further reading" is hidden. No arrow or fade shows that more pills exist. Pills are in editor order, not A to Z, and the row has no search or filter. | Yes. At 20 items about 18 products are hidden behind a sideways swipe that nothing announces. |
| U3 | `<title>` and description; `src/content/resources/turn-off-ai.md:2-3` | A search for "turn off Copilot in Word" can only land on a page titled "Turn Off AI You Didn't Ask For". The result does not name the product. One URL carries all products, so one title and one description serve all of them. The description names three products by hand, and one of them (Google AI Overviews) is not published. | Yes. One title cannot name 20 products, and the hand-written description goes stale with each added item. |
| U4 | Sharing one item; `CuratedList.astro:80-87`, default share image at `src/layouts/Base.astro:46` | Each item has an anchor (`#meta-ai`), but the page shows no way to copy it. A phone reader has no hover and cannot read the anchor from the address bar unless they came through a pill. A shared `#copilot` link shows the same preview as the page: generic title, generic description, the site logo. | Yes. The receiver of a link cannot tell which of 20 products it is about. |
| U5 | Item figure; `CuratedList.astro:93-102` | The screenshot sits after all steps and after the "What doesn't work" callout, up to several screens from the step it shows. The Meta AI image is the WhatsApp Android delete steps, but it appears below the Facebook, Messenger and objection-request sections. A reader on step 3 does not know a picture exists. | Same per item. More images per item make it worse. |

#### Medium

| ID | Where | Problem for the reader | Worse at 20+ |
|---|---|---|---|
| U6 | Item structure; item files, for example `src/content/lists/turn-off-ai/items/meta-ai.md:157-185` | Inside an item the reader must find their app or device (WhatsApp, Mac, Outlook) by reading the bold sub-headings. Items have 4 to 7 sub-sections and no list of them at the top. Sub-headings are 16 px bold, the same size as body text, so they are weak scan targets on a phone. | Same per item, but 20 items give 100+ sub-headings on one page. |
| U7 | Sub-heading anchors (generated ids such as `#outlook`, `#whatsapp`) | Sub-sections get ids from their text, per item file. Two items with the same sub-heading ("Outlook", "Windows 11", "On iPhone") will likely produce the same id twice on one page. A link to the second one jumps to the first. Not seen today with 4 items. | Yes. Likely once Gemini, Apple Intelligence and more Microsoft items use shared device names. |
| U8 | "What doesn't work" callout; end of each item body | The most useful sentence in an item ("There is no off switch for Meta AI") is in the last box, after 13 steps. The item lead says it too, so the callout repeats for careful readers and is missed by readers who stop after their step. The callout text is one dense paragraph of 5 to 7 claims. | Same per item. |
| U9 | Step copy; for example `meta-ai.md:159`, `:167`, `copilot.md` startup section | Research notes appear inside steps: "(which icon is unconfirmed)", "this is unconfirmed for them". An ordinary reader cannot act on that. They do not know if they should try the step. Steps also pack two platforms in one number (Android and iPhone in step 3; Facebook and Instagram in step 3 of the objection request). | Same per item. |
| U10 | PowerShell block, phone; Copilot item | The first command is cut off at the right edge on the phone ("Microsoft.Copil"). The reader must scroll the box sideways. No copy button exists for it, for the Edge address `edge://settings/...` or for the `udm=14` URL (those two wrap and stay readable), so a phone reader selects them by long-press. | Same per item. |
| U11 | Trust line; `CuratedList.astro:104-118` | "Last checked" is the last line of an item, in the smallest and faintest text, below a closed "Sources (5)" toggle. A reader who decides whether to trust the steps sees it only after reading them. The page top shows no date at all. The label does not say what was checked (steps tried on a device, or sources read). | Yes. With 20 items checked on different dates, the reader cannot see which are fresh without scrolling to each item's end. |
| U12 | Sources toggle; `src/styles/resources.css:318-325` | "Sources (5)" has its marker removed, so it looks like plain gray text. Nothing shows it opens. Source links open a new tab with no sign of that. The reader sees source titles only, not what each source supports. | Same per item. |
| U13 | Sticky "Jump to" bar; `resources.css:149-150`, `:164-176`, `:231-244`, `CuratedList.astro:369-374` | The bar stays on screen and takes about 55 px of a phone screen. The script marks the pill for the current item, but that pill likely looks the same as the others: the highlight rule (`resources.css:150`) is overridden by a later rule of equal weight (`resources.css:231`). Not seen in a browser. The row also does not scroll to the current pill. When the reader is on item 12, the highlighted pill is off screen, so the bar shows the first two or three products. | Yes. The bar costs screen space and shows the wrong products for most of the page. |
| U14 | Return-to-top arrow; `CuratedList.astro:84-86` | The arrow sits beside each item title, where the reader starts, not at the item end, where they finish. It is an unlabelled 28 px circle. A reader at the end of a long item has no way back to the index except the sticky bar. | Yes, longer scroll back. |
| U15 | Print and offline; no print rules in `src/styles/` (searched `@media print`, found none; `scroll-behavior` found by the same search) | Printing gives all items, on dark-theme colors unless the browser strips them, with the sources closed. A reader cannot print or save one item. Images are lazy-loaded, so a page saved offline before scrolling can miss them. | Yes. Printing one product means printing 20. |
| U16 | Bookmarks and return visits | A bookmark saves the page, or the last pill tapped. The reader who returns to check "did Copilot come back?" starts again at the top. The page gives no "what changed" note. | Yes. |

#### Low

| ID | Where | Problem for the reader | Worse at 20+ |
|---|---|---|---|
| U17 | Item heading; `CuratedList.astro:82-87` | The "Return to top" link is inside the `h2`. A screen reader's heading list likely reads "Meta AI Return to top" for each item. | Yes, 20 times. |
| U18 | Item subtitle and labels; `CuratedList.astro:176-183` | The line that tells the reader "this covers WhatsApp, Instagram, Facebook, Messenger" is 12 px uppercase mono with wide spacing, in the faintest text color. It is the best cue that the reader is in the right item, and it is the hardest text to read. Computed contrast is about 5:1 in dark and light themes, so it passes; size and case are the problem. | Same per item. |
| U19 | Tap targets | Pills are about 40 px tall in the phone screenshot, the arrow is 28 px, the sources toggle is one text line. All are above the 24 px minimum; the arrow and the toggle are well below the 44 px that suits thumbs. Inline links in steps sit close together ("Chrome ... or Firefox"). | Same. |
| U20 | Further reading; `turn-off-ai.md:12-24` | The last section sends readers to Consumer Reports and Kaspersky guides after the full list. It is the last pill, hidden off screen. Low value where it sits, and hard to reach. | Yes, it moves further down. |
| U21 | Intro; `turn-off-ai.md:27-28` | The intro says what the page is about but not what the reader gets: which products, that each has steps and a list of what cannot be turned off. The reader learns the page covers their product only from the pill row. | Yes, with U2 (the sideways pill row). |
| U22 | Section landmarks; `CuratedList.astro:80` | Item sections have no accessible name, and the nav label "Jump to section" does not say the sections are products. Minor. | Same. |
| U23 | Meta AI image on phone (phone screenshot, below the Meta AI callout) | The image area is an empty box in the phone screenshot. This is likely a headless capture artifact from lazy loading, not a page fault: the image URL returns a 42 KB WebP from the dev server. Check on a real phone. | n/a |

### Works well

- Each item opens with a plain lead that says what the feature is and whether an off switch exists.
- Steps are numbered, short, and put on-screen labels in bold, so labels match what the reader sees.
- Each item says what only hides a feature ("This only hides the button") and marks the technical method as technical.
- "What doesn't work" is honest and rare among guides of this kind. The content is right; the position is the problem (U8, callout at the end of the item).
- Every item has sources with access dates and a "Last checked" date. Items with a screenshot credit and date it.
- Anchors per item exist. Each item leaves 80 px above its heading after a jump (`scroll-margin-top`), which likely clears the sticky bar; the site header is not sticky. Not tested in a browser. The page has a skip link, one `h1`, ordered headings and a visible focus ring.
- The page works with scripts off: the pills are plain links.
- Image alt text describes the steps in the screenshot.

### Requirements for a redesign

1. A reader who arrives for one product sees that product's name and first step within one phone screen, from search or from a shared link, with no pass through other products.
2. A reader can see every product name at once (or find one by typing), in an order they can predict, on a 375 px screen. This must hold at 30 items.
3. Each product has its own address with its own title, description and preview, so search results and shared links name the product. One item can be bookmarked, shared and printed alone.
4. The top of each item states the outcome (off switch exists or not), the apps or devices covered, and the date last checked. Sources stay one tap away.
5. The page keeps working with scripts off, and keeps the current heading order, focus ring and skip link.

## Wireframes compared

| Variant | Direction | File | Phone scan at 23 items | Own URL and preview per item | Scripts off | Cost |
|---|---|---|---|---|---|---|
| Filter bar over the open list | one page | `single-page/filter-bar-open-list.html` | No: every item stays open | No | Today's page plus a grouped index | Lowest |
| Collapsed rows that open in place | one page | `single-page/collapsed-rows.html` | Yes, about 4 screens | No (the anchor opens the row) | Today's page with company headings | Medium |
| Index beside the reading column | one page | `single-page/side-index.html` | Behind a "Find a product" press | No | Index above the items, about 1,100 px | Highest |
| Directory index with client-side filters | split | `split-pages/directory-filters.html` | Yes, A to Z | Yes | A to Z list with no filters | Highest of the split variants |
| Static collection pages (one per device) | split | `split-pages/collection-pages.html` | Yes, grouped | Yes, plus device pages | No change | Medium |
| Hybrid index with expandable summaries | split | `split-pages/hybrid-summaries.html` | Yes, grouped | Yes | Rows still open (native `<details>`) | Lowest of the split variants |

Shared across all six variants:
- Wireframes show 22 or 23 entries. Only Meta AI, Microsoft Copilot and Copilot in Microsoft 365 apps are real. The rest are visible placeholders, with no vendor steps.
- Each board shows desktop (1280) and phone (390) side by side.
- Departures from the site's current patterns are listed in each agent's notes below, and the split boards mark them in gold. Main departures: the "Jump to" pill row is removed, a new filter-toggle component, new item buttons (Copy link, Save, Print), result and device tags, and a breadcrumb on resource pages.

Facts that affect any build:
- A closed `<details>` element whose id is the link target does not open on arrival without script (seen in Chrome). The collapsed-rows variant must render rows open and close them with script before first paint.
- "Save" on a static site means one of three things: a bookmark, the phone's share sheet, or a list in localStorage. A localStorage list stays on one device and is lost when the reader clears site data. The single-page boards show a localStorage list; the split boards leave it out.
- Printing one item: on one page, a print stylesheet with `:has(:target)` does it. On a split design, the reader prints the item page.

Limits of the wireframe checks:
- The single-page boards were rendered in headless Chrome.
- The split boards were rendered only as macOS Quick Look thumbnails. The share preview card, the lower half of the long lists and the hybrid item page bottom were not seen in a render.
- No one tested Safari, Firefox, a real phone or a screen reader.

## Appendix A: single-page agent notes


Recommendation: build "Collapsed rows that open in place". It is the only single-page variant where a phone reader can scan the whole list of 23 (about 4 phone screens), and with JavaScript off it falls back to today's page.

### Files

| File | What it shows |
|---|---|
| `/Users/brandon/dev/ai/dangerous-robot/site-worktrees/curated-list/docs/mockups/turn-off-ai-findability/single-page/index.html` | Links to the three variants |
| `/Users/brandon/dev/ai/dangerous-robot/site-worktrees/curated-list/docs/mockups/turn-off-ai-findability/single-page/filter-bar-open-list.html` | Filter bar over the open list |
| `/Users/brandon/dev/ai/dangerous-robot/site-worktrees/curated-list/docs/mockups/turn-off-ai-findability/single-page/collapsed-rows.html` | Collapsed rows that open in place |
| `/Users/brandon/dev/ai/dangerous-robot/site-worktrees/curated-list/docs/mockups/turn-off-ai-findability/single-page/side-index.html` | Index beside the reading column |

Each file shows a 390px phone frame and a 1280px desktop frame side by side, phone first. Both frames scroll. On a laptop screen, scroll right to see the whole desktop frame. Search, filter chips, Save and the "Preview with JavaScript off" checkbox work, through one small inline script. "Copy link" copies the mockup file's own address, and "Print this one" does nothing. Each file has 23 items: the 3 published titles with their real subtitles, intros and step-group headings, and 20 placeholders named "Company C / Product 1". Step text is drawn as gray bars.


### The three variants

| Variant | What it is |
|---|---|
| Filter bar over the open list | Today's page with every item open. A search box stays pinned at the top. Filter rows (device, result, company) and a grouped index sit under the intro. |
| Collapsed rows that open in place | The page is a list of 23 short rows grouped by company. A row opens in place to show its steps. An open row's header stays pinned while the reader is inside it. |
| Index beside the reading column | Desktop: a pinned index with search and filters sits left of the reading column. Phone: a pinned one-line bar ("Find a product") opens the same index over the page. Every item stays open. |

### How each task works

| Task | Filter bar over the open list | Collapsed rows that open in place | Index beside the reading column |
|---|---|---|---|
| Find | Search box in the pinned bar, or the grouped index (open on desktop, closed on phone) | Scan the rows. The closed list measured 2,783px in the 390px frame, about 4 phone screens at 660px each. Phone rows are 95 to 115px tall and leave out the device tags. | Desktop: the index is always in view. Phone: press "Find a product". |
| Read | Scroll the open item, as today | Open a row. Its header stays pinned and closes the row. Closing scrolls back to the row's header. | Scroll the open item, as today. The index marks the item in view. |
| Search | Typing hides the items and index entries that do not match | Typing hides the rows that do not match | Typing shortens the index and hides the items that do not match |
| Filter | Three chip rows: device, result, company | Two chip rows: device, result. The company headings replace a company filter. | Two chip rows in the index: device, result |
| Save | "Save" under the item title. Saved items list above the index. | "Save" inside the open row. Saved items list above the rows. | "Save" under the item title. Saved items list at the top of the index. |
| Share | "Copy link" copies the page address with the item's `#anchor`. The phone's own share button sends the page top, unless a scroll script keeps the address in step with the item in view (not in the mockup). | "Copy link", as in the filter bar variant. Opening a row also puts its anchor in the address, so the phone's own share button sends the item. The link opens that row on arrival. | Same as the filter bar variant |
| Bookmark | A bookmark lands on the item only if the address already has the `#anchor`: after "Copy link", an index link or a shared link | A bookmark made with a row open lands on that item and opens the row | Same as the filter bar variant |
| Print one item | "Print this one" prints only that item | Same | Same |

Save keeps a list of item ids in the browser's localStorage. The list stays on that one device and browser. The mockups hold it in memory only.

"Print this one" needs no script beyond setting the address: a print stylesheet hides every item except the one in the address (`:has(:target)`).

### JavaScript off

| Variant | What still works | What the reader loses |
|---|---|---|
| Filter bar over the open list | Every item, the grouped index (rendered open), anchors, the pinned bar with its "All 23" link | Search, chips, Save, Copy link, Print this one. These controls are not rendered. |
| Collapsed rows that open in place | Every item, rendered open under its company heading. Anchors land on the item. | The collapsed list, plus the same five controls. The page is as long as today's. |
| Index beside the reading column | Every item and the index. On the phone the index sits in the page flow above the items, about 1,100px tall. | The pinned phone bar, the "you are here" mark, plus the same five controls |

For the collapsed rows, the server must render every row open and a script must close them. A closed `<details>` whose own id is the link target does not open on arrival without script: in a Chrome test the page scrolled to the row and left it closed. Rendering closed would break every shared link for a reader with JavaScript off. The cost is that an inline script has to close the rows before first paint, or the page flashes open.

Use the checkbox at the top of each mockup to see these states.

### Cost to build

Sizes are relative to each other. I did not estimate hours.

| Piece | Needed by | Size |
|---|---|---|
| New frontmatter per item: `company`, `devices`, and a result value per step group or per item | All three (company for grouping; the others for the chips) | Small schema change. The content work is the larger part: the operator must set and check these for every item. |
| Search and chip filtering script | All three | Small (about 40 lines in the mockup) |
| Copy link, Save, saved list | All three | Small |
| Print stylesheet for one item | All three | Small |
| Filter toggle and item button styles | All three | Small. New components, see Departures. |
| Rows from `<details>`, pinned open header, open-on-arrival script, close-before-paint script, anchor in the address on open, scroll back to the header on close | Collapsed rows | Medium |
| Pinned search bar and grouped index, replacing the pill row | Filter bar | Small to medium. The pill row's fixed-height rule applies. |
| Two-column wide layout, pinned index with its own scroll, phone bar and panel, scroll-spy over 23 items | Side index | Large. It is two layouts. |

Overall: the filter bar is the cheapest, the collapsed rows are in the middle, and the side index costs the most.

### Departures from the current site

| Departure | Variant | Why |
|---|---|---|
| The "Jump to" pill row is gone | All three | 23 pills in one sideways-scrolling row cannot be scanned. A grouped list replaces it. |
| Items are grouped by company, not by the `order` field | All three | A reader looks for a company name first. The curated order no longer shows. |
| Filter toggle: the pill shape as a button with a pressed state and a check mark | All three | The site has no toggle. `.chip` is a static label and the pills are links. |
| Item buttons (Copy link, Save, Print this one): small outline pills, 44px tall on the phone | All three | New component. It borrows the `.return-top` border and background. |
| Result and device tags on items and step groups | All three | Uses the site's `.chip` style. New use, no new style. |
| Search input text is 1rem, not the 0.9rem of `SearchInput.astro` | All three | iOS Safari zooms the page when an input under 16px takes focus. |
| Item cards with a border | Collapsed rows | Reuses the "Further reading" card style. Items have no border today. |
| No pinned navigation at the page level | Collapsed rows | The list is the index. Only an open row's header is pinned. |
| Wide layout (80rem) with a left column | Side index | The page uses the 48rem reading layout today. The reading column keeps 48rem. |
| Phone panel over the content | Side index | Uses the menu colors and shadow of the /watch playlist menu. |

The pinned bars in the filter bar and side index variants keep one fixed height, to respect the rule in `src/styles/resources.css:156` (a height change between pinned and not pinned makes the page bounce).

### The result filter needs a decision

"Fully off" against "only hides" is not one fact per item. Microsoft Copilot has an uninstall step and an unpin step that the item itself says "only hides the button". Meta AI has no off switch at all. The mockups handle this two ways at once:

- Each step group can carry a tag ("Off or removed", "Hidden or limited"). The tags on the three real items come from their own text and still need the operator's check.
- An item matches a result chip when any of its step groups has that tag.

The device and result chips do not combine per step group. An item with an iPhone step group that only hides the feature and a Windows step group that removes it matches "iPhone" plus "Off or removed", which is wrong for an iPhone reader. A correct filter needs a device value on each step group too, or the result chip stays out.

The labels on the 20 placeholder items are samples.

### Limits of keeping one page

These apply to all three variants. The index-plus-item-pages direction does not have the first three.

- Every shared `#anchor` link shows the same page title and preview in a message or a social post.
- A search engine sends the reader to the top of the page, not to the item they searched for. The reader then has to find the item again.
- The page carries all 23 items and their screenshots. Lazy image loading covers most of the weight, but the HTML grows with every item.
- Saved items stay on one device. This is true in either direction.

### Recommendation

Build "Collapsed rows that open in place".

- At 20+ items it is the only variant where the phone page is short. The other two keep every item open, so the page is 23 items long and the reader depends on search or the index.
- A reader who arrives from a shared link gets the item open, with the rest of the list one press away.
- With JavaScript off it is today's page with company headings.

Its risks:

- Closing a long row must return the reader to its header. The mockup does this with an explicit scroll, tested in Chrome only: closing Meta AI from 2,000px inside it put its header 8px below the top of the phone frame.
- Browser "find in page" might not look inside closed rows in every browser. I did not test this. The page's own search box covers titles only, not step text.
- The close-before-paint script must be right, or the page flashes.

If the build must be the cheapest, "Filter bar over the open list" gives search, chips and links for the least work. I do not recommend "Index beside the reading column": it costs the most and its phone layout hides the list behind a press.

Suggested order for the recommended variant: first the rows, company grouping, search, Copy link and open-on-arrival, which need only the `company` field. Add the device and result chips when the new fields exist and the operator has checked them.

### What I checked

I rendered all three files in headless Chrome at a 1790px window and read the screenshots: the default state, a device filter with a saved item, a search with the phone panel open, and the JavaScript-off preview for the collapsed rows and the side index. For the collapsed rows I also ran a script in the phone frame that measured the list, opened Meta AI, checked the address, and closed the row from 2,000px inside it. I did not test the clipboard copy, Safari, Firefox, or a real phone.

## Appendix B: split-page agent notes


Direction: an index page plus one page per item (`/resources/turn-off-ai/meta-ai/`).

Wireframes: `/Users/brandon/dev/ai/dangerous-robot/site-worktrees/curated-list/docs/mockups/turn-off-ai-findability/split-pages/index.html`

| File | Variant |
|---|---|
| `directory-filters.html` | Directory index with client-side filters |
| `collection-pages.html` | Static collection pages |
| `hybrid-summaries.html` | Hybrid index with expandable summaries |

Each file shows the index and the Meta AI item page at 1280 and 390 wide, side by side. The index shows 22 entries: the 3 published titles and 19 placeholders ("Item 4" to "Item 22", "Company B" to "Company H").

### Recommendation

Build the hybrid index with expandable summaries first, and add the device pages from the static collection pages variant when the list passes about 10 items. Leave the client-side filters until readers show they need them.

Reasons:

- The hybrid index needs one new item field (company, for the grouping). The other two variants need company, devices and result on every item before they work at all, and the research pipeline has to fill them. The hybrid defers devices and result until the device pages are added.
- The hybrid index keeps today's `#meta-ai` links working. The other two can do the same only if their rows keep the item ids.
- With 3 published items, a filter bar has nothing to filter. Device pages earn their place at about 10 items, and they also give search engines a page for "turn off AI on iPhone".
- Client-side filters cost the most and are the only part that fails with JavaScript off.

The item page is the same in all three variants, so that work is not at risk whichever index is chosen.

### What is the same in all three

**Item page** (`/resources/turn-off-ai/<item>/`):

- Breadcrumb: Resources / Turn Off AI You Didn't Ask For / Meta AI.
- Eyebrow with the guide name, then the item title as the h1, the subtitle, and "Last checked".
- "Jump to" pills for the sections of the one item (WhatsApp, Instagram, and so on).
- Body, "What doesn't work" callout, screenshot, sources: unchanged from the current component.
- A "Keep or send" row: Share (phone share sheet), Copy link, Print.
- Onward links, which differ per variant (see each variant).

**Save and bookmark.** On a static site, "save" means one of four things: a browser bookmark, the phone's share sheet (send it to yourself), a printed or PDF copy, or a list kept in the browser's local storage. The wireframes use the first three. A saved list in local storage is not drawn: it does not follow the reader to another device, and it is lost when the reader clears site data.

**Share preview.** Each item URL gets its own preview card:

- Title: "How to turn off Meta AI: WhatsApp, Instagram, Facebook, Messenger" (item title plus subtitle).
- Description: the start of the item body, cut at about 155 characters. Items have no description field today. For Meta AI the cut ends before "No setting in any of these apps turns it off", so a short `summary` field would serve better (see Q5).
- Image: `Base.astro` defaults `og:image` to the site logo. A per-item card (item title on the site background) needs a build step. The logo is acceptable to start.

**Departures from the current site** (each is also marked in gold on the wireframes):

- Breadcrumb on resource pages. The `Breadcrumb` component exists, but `ResourcePage.astro` does not use it.
- "Last checked" moves from the bottom of an item to under its title. A reader from search sees the date before the steps.
- The "Keep or send" row is new. It uses the bold pill style.
- The result badge ("Fully off", "Only hides") is new. It uses the accent color and gray only. The verdict colors are not used, because they mean claim ratings.
- The device tags are new: small mono labels with the border color.
- The sticky "Jump to" row of item titles is removed from the index. 22 pills do not fit.

### Variant: directory index with client-side filters

**What it is.** A flat A to Z list of every item. Above it: a search box and three filter rows (device, company, result). Filter state is in the URL.

| Task | How it works |
|---|---|
| Find | Type a product or company, or tap a device pill. Each row links to the item page. The subtitle separates the two Copilot items. |
| Read | Item page. |
| Filter | Device, company and result pills. On a phone the device row stays visible and scrolls sideways. Company and result sit under one collapsed control. |
| Search | The box matches item title, subtitle and company as the reader types. No fuzzy matching. No match shows a message and a link to the full list. |
| Save, bookmark | Bookmark an item URL, or a filtered index URL such as `?device=iphone&result=only-hides`. |
| Share | Item URL with its own preview. A filtered index URL can also be sent. It shows the index preview, not a filtered one. |
| Several items | The filtered URL is the answer for "everything on my phone". The reader opens each item from it. |
| Onward links | Previous and next in A to Z order. With JS, the back link returns to the filtered list. |

**JavaScript off.** The script adds the search box and the filter rows, so they are not shown. The full A to Z list of links works. A `?device=iphone` URL shows the unfiltered list.

**SEO and URLs.** One indexable page per item. Filtered views are query strings on the index, with the canonical URL set to the bare index, so they are not indexed. No page ranks for "turn off AI on iPhone".

**Cost to build.** Highest of the three.

- Item pages (shared cost, see below).
- Three new front-matter fields, and pipeline work to fill them.
- Filter and search script, URL state, the result count, the empty state, and tests for each.
- Phone filter layout.

### Variant: static collection pages

**What it is.** The index groups all items by company, under device tiles. Each device has a pre-built page (`/resources/turn-off-ai/iphone/`) that lists its items under two headings: "You can turn these off" and "You can only hide or limit these".

| Task | How it works |
|---|---|
| Find | Tap a device tile or a company link, or scroll the grouped list. Find-in-page works, since every title is on the index. |
| Read | Item page. |
| Filter | By device: the device pages. By result: the two headings on each device page. By company: the groups on the index. Two filters cannot be combined, except device with result. |
| Search | None on the page. A reader who searches for a product name on a search engine lands on the item page. |
| Save, bookmark | Bookmark an item page or a device page. |
| Share | Item URL or device page URL, each with its own preview ("Turn Off AI on Your iPhone"). |
| Several items | The device page is the answer for "everything on my phone". It has its own URL. |
| Onward links | No previous and next, because an item sits in several collections. The item page lists "More for iPhone" and "More for Android". |

**JavaScript off.** No change. Only Share and Copy link on the item page need it.

**SEO and URLs.** One indexable page per item, plus 5 device pages that can rank for device searches. Device names share a path level with items, so `iphone`, `android`, `windows`, `mac` and `web` become reserved slugs. The alternative is `/resources/turn-off-ai/on/iphone/`. Each device page needs one or two sentences of its own copy, or it is a thin page. That copy is stubbed in the wireframe.

**Cost to build.** Medium.

- Item pages (shared cost).
- The same three new fields and pipeline work.
- One more route for device pages, and the grouped index.
- Intro copy for 5 device pages.
- No filter script.

### Variant: hybrid index with expandable summaries

**What it is.** The index groups all items by company. Each row opens in place (a native `<details>` element) to show the item's first two sentences, its section headings as links into the item page, and a "Full steps" button. Each item also has its full page.

| Task | How it works |
|---|---|
| Find | Scan the company groups, or type in the search box. Opening a row answers "is this the one, and can it be turned off?" before the reader leaves the list. |
| Read | Summary on the index, full steps on the item page. |
| Filter | None by device or result. Company is the grouping. |
| Search | The box narrows rows by title, subtitle and company. |
| Save, bookmark | Bookmark an item page. `/resources/turn-off-ai/#meta-ai` also still works and opens that row. |
| Share | Item URL with its own preview. |
| Several items | "Open all summaries", then print, gives a short version of every item. Full steps stay on the item pages. This is the weakest answer of the three for "everything on my phone". |
| Onward links | Next in index order, and a link back to the list. |

**JavaScript off.** Rows still open and close. The search box and "Open all summaries" are not shown. An old `#meta-ai` link lands on the row, closed. One tap opens it.

**SEO and URLs.** One indexable page per item. The index repeats each item's first sentences, so the item page is the canonical URL for that text and the summary stays short. Existing links to `#meta-ai`, `#copilot` and `#copilot-microsoft-365` keep working.

**Cost to build.** Lowest.

- Item pages (shared cost).
- One new field: company. The summary comes from the item body (first two sentences) and its `###` headings. A `summary` field is the alternative (see Q5).
- A small search script and an "open the row named in the URL" script.
- With no company field, the index can stay in `order` with no groups. That stops working well at about 10 items.

### Shared build cost and open questions

**Build items for any split design:**

- A new route for item pages, next to `src/pages/resources/[...slug].astro`. That file is a rest route, so check that `/resources/turn-off-ai/meta-ai/` goes to the new route. Build item pages for `published` items only, plus `researched` in dev, as `CuratedList.astro` does now.
- `CuratedList.astro` splits into an index component and an item component.
- The `ItemList` structured data changes its URLs from `#meta-ai` anchors to item pages. Each item page can carry `Article` data and the `BreadcrumbList` that `Breadcrumb.astro` already writes.
- The "modified" date on the index stays the newest `checked` date. Each item page uses its own.
- Old anchor links: a static host cannot redirect on a `#fragment`. Keep the item ids on the index rows so old links land on the right row.
- A print stylesheet for item pages.

**Open questions for the operator:**

- Q1. Result is per step in the published items, not per item. Microsoft Copilot has an uninstall step and an unpin step. A single "Fully off" or "Only hides" badge per item loses that. Options: a three-value field (off, partly, only hides), or a badge only where the whole item has one answer.
- Q2. The three published items have no company, device or result fields. The wireframes show device tags taken from each item's own headings and steps, and mark every result on a real item as "not set". Who fills these fields: the research pipeline, or the operator at approval?
- Q3. Does Meta AI belong under "iPhone" and "Android" only? The item names apps, not devices. A "which app" filter may fit Meta better than a device filter.
- Q5. Summary text. The hybrid summary and the share description both use the start of the item body. Meta AI's intro runs five sentences, and the answer ("No setting in any of these apps turns it off") is the third. `list.md` already asks for a one or two sentence opener that says whether the feature can be turned off. Options: hold items to that rule, or add a `summary` field.
- Q4. Item page title for search: "How to turn off Meta AI" is drawn in the share preview only. The h1 stays "Meta AI". Confirm the wording before build.

### How the wireframes were checked

Headless Chrome and the DevTools browser were not available in this session. The boards were rendered with macOS Quick Look thumbnails (WebKit) and read as images. Seen: the top of every index at both widths, all phone state frames, the collection page, the item page down to the callout, and the bottom of the item page (the "Keep or send" row, previous and next, the related lists) for the directory and collection variants. Not seen in a render: the share preview card, the lower half of the long index lists, and the hybrid item page bottom. No check was made in Chrome or Firefox.
