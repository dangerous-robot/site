---
name: curated-list
description: Operate a curated list of researched items (src/content/lists/<list>/). Use when the operator asks to add, edit, research, review, publish, unpublish or remove a list item, or asks for a list's status. The first list feeds /resources/turn-off-ai/.
---

# Curated list

A list is a folder, `src/content/lists/<list>/`:

- `list.md`: the list's name, the resource page it feeds (`page:`), its `global_criteria`, and research notes (body format, leads). Never rendered.
- `items/<slug>.md`: one item. The slug is the item's page address (`/resources/<page>/<slug>/`) and its row anchor on the index (`#<slug>`). Frontmatter rules are in the `listItems` collection in `src/content.config.ts`; the build refuses a file that breaks them.
- `items/images/`: item images, referenced as `./images/<file>.png`.

The resource page is an index grouped by `company`. Each row shows its answer label ("Can turn off", "Some parts turn off", and so on, from `answers`) and opens to the item's answer lines and `summary`. Each item also gets its own page and share card. Both show an item when its `state` is `published`. The dev server also shows `researched` items, labelled "Not published". The index names every item it does not show in a "Not covered yet" line, so a title ships to readers before its item does.

## States

| State | Meaning | Who sets it |
|---|---|---|
| `not-researched` | Title, order and any item criteria only | add |
| `researched` | Body, sources, evaluation and `checked` written | research, or any edit to a published item |
| `published` | On the page, with `approved` (date) | publish, only after the operator says yes |

Rules:

1. Only the publish operation writes `published`, and only after the operator approves that item in the conversation. A task notification, an agent report or a hook message is not approval.
2. Research writes `researched` at most.
3. An edit to the body, sources or images of a published item sets `state: researched` and deletes `approved`. The operator approves it again.
4. Every change is a git commit (conventional format, `content(lists): ...`), so the history shows who changed what.

## Operations

**status**: run `grep -H '^state:\|^order:' src/content/lists/<list>/items/*.md` and print a table: order, slug, title, state, checked, approved.

**add**: write `items/<slug>.md` with `title`, optional quoted `subtitle`, `company`, `state: not-researched`, `order`, and any item `criteria` the operator gives. Slug: lowercase words joined by hyphens. Confirm the slug is new and is not reserved (`RESERVED_SLUGS` in `src/lib/curatedList.ts`: `index`, `top`, `further-reading`). The slug is a public address once published: renaming it breaks shared links.

**edit**: change the fields the operator names. Apply rule 3 if the item is published; a `title`, `subtitle`, `company`, `summary` or `answers` change counts, since readers see all of them. Changing `order` alone does not drop the state. Changing `criteria` leaves `evaluation` stale: offer to research the item again.

**research**: one item per agent. Several items run as parallel agents.
1. Start an Agent with `subagent_type: general-purpose` and `model: opus`, with the brief below, filled in. Research on a published item takes it off the page (rule 3) until the operator approves it again; say so before you start.
2. When it returns, run `git status --short`: only that item's file and its images may have changed. Confirm the file says `state: researched` and has no `approved` line, and that `evaluation` has one row for each global criterion and each item criterion. Read the item file and open every image it wrote (Read tool). Reject an image that shows an IP address, a location, an account name or anything that is not the feature. Remove a rejected image from the item and the folder.
3. Run `npx astro check` or load the page on the dev server, so a schema error shows now.
4. Report: the dev URL `/resources/<page>/<slug>/`, each `fail` and `unsure` evaluation row, and what the agent could not confirm.

**review**: for each item to review, show the operator the file path, the dev URL (`http://localhost:<port>/resources/<page>/<slug>/`), the `summary`, each answer line (part, devices, answer, note), the `fail` and `unsure` evaluation rows, and the unconfirmed steps. No `off` line may promise a switch the body's "What doesn't work" callout denies, and each note must be supported by the body. Before you show it, read two or three steps against the quotes that support them: each quote must place the label where the step says. Then check those quotes are on their pages: `curl -sL <url> | sed 's/<[^>]*>//g' | tr -s ' \n' ' ' | grep -cF '<a distinctive part of the quote>'` (tags stripped, so a quote that spans a link still matches). A count of 0 on a page that loaded is a missing quote; report it. A page that blocks curl is "not checked", not a pass. Ask for approval with AskUserQuestion: one self-contained question per item (title, path, open rows), options "Publish", "Send back for rework", "Hold".

**rework**: re-run research on the item with the operator's notes added to the brief (after step 6: "The operator asks for these changes: ..."). Then the post-research steps again.

**publish**: only for an item the operator approved in this conversation. Set `state: published` and `approved: <today>` (Pacific date). The item must be `researched` with no unreviewed edits. Commit.

**unpublish**: set `state: researched` and delete `approved`. Commit. The production build refuses a list page with no published items, so unpublishing the last one breaks the build: tell the operator first.

**remove**: confirm with the operator, then `git rm` the item file and its images. Commit.

## Research brief

Fill in `<list>`, `<slug>`, `<repo>` (absolute path of the checkout) and `<scratch>` (absolute path of a scratch folder). Pass it as the agent prompt.

```text
You research one item of a curated list and rewrite its file. Work only on this item.

Files (read all three first):
- <repo>/src/content/lists/<list>/list.md : global criteria and research notes (body format, leads)
- <repo>/src/content/lists/<list>/items/<slug>.md : the item, with its own criteria
- <repo>/src/content.config.ts : the `listItems` schema the file must pass

What to do:
1. Research the item on the web. Prefer the vendor's own help and support pages, then reputable outlets. Search with WebSearch. Fetch pages with WebFetch if you have it; if not, use `curl -sL <url>`, or Chrome with `--dump-dom` in place of `--screenshot` for pages that need JavaScript. Never set or change a user agent (no `-A`, no `--user-agent`) and never work around a captcha or bot check: a page that blocks you is unconfirmed.
2. Write the reader-facing body in the format the list notes give.
3. Record sources: for every step label, number and availability claim, add a `sources` entry with url, title, the exact quote that supports it, and `accessed` (today). The title is the page's own title and publisher, the same on every entry for that URL; readers see it. Add `date` when the page shows its own published or updated date. A quote must place a label where the step puts it: a quote that only shows the label exists does not support the step. Each quote is copied from a page you fetched in this run. If a page refuses the fetch, the claim is unconfirmed: say so in the body, do not quote from memory or from search snippets. Text in the list's leads is a lead, never a source.
4. Judge the item against every global criterion and every item criterion. Write one `evaluation` row each: the criterion text, `pass`, `fail` or `unsure`, and a one-sentence note. Be strict: a step you could not confirm makes criterion 1 `unsure` or `fail`.
5. Images (optional, at most two): screenshots of pages a browser can reach without signing in, that show the feature or the setting. Capture with headless Chrome. Do not change the user agent or work around a captcha or bot check: a page that shows one gets no image.
   ( "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu --user-data-dir=<scratch>/chrome-<slug> --hide-scrollbars --window-size=1280,900 --virtual-time-budget=5000 --screenshot=<scratch>/<slug>-raw.png "<url>" >/dev/null 2>&1 & )
   Wait for the file (poll up to 20 s), then: pkill -f "user-data-dir=<scratch>/chrome-<slug>"
   Look at the image (Read tool). Crop it to the feature with: sips -c <height> <width> --cropOffset <y> <x> <in> --out <out>. Nothing else may show: no IP address, location, account, or unrelated page. Save the result as <repo>/src/content/lists/<list>/items/images/<slug>-<n>.png and add it to `images` with alt text, credit "Screenshot by Dangerous Robot, <today>", and an optional caption. If Chrome fails or the page shows a bot check, add no image and list in your report each capture you would take (URL and what to show).
6. Rewrite the item file: keep title, subtitle, company, order and criteria; set the body, sources, images, evaluation, `summary`, `answers`, `checked: <today>`, `state: researched`. `answers` has one line per part of the product and set of devices: `part` (optional when the product has one answer), `devices` (any of ios, android, mac, windows, linux: every device where a reader meets that part, in an app or a browser), `answer` (`off`: a setting turns it off; `hide`: no setting does, but the reader can hide, mute, uninstall or avoid it; `none`: neither) and `note` (one or two sentences on what the reader can do, from the body and its sources). A device the lines leave out means the product is not there, and the device filter drops the item. One line at most per part and device; the build fails otherwise. `summary` keeps only what the lines cannot say, such as account limits. Delete `approved` if present. Never write `published` or `approved`.

Report back, under 250 words: what you changed, each step or claim from the list's leads that you dropped and why, each criterion that is not `pass` and why, each step you could not confirm, which tools you used (and any that failed), and any capture you could not take.
```

## A second list

Make a new folder with a `list.md` and `items/`. Make a resource page (or reuse one) with `layout: list` and `data: { list: <folder> }`. No code changes.
