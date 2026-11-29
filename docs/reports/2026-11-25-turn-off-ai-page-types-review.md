# Page types review: Turn Off AI You Didn't Ask For

Status: review, 2026-11-25. Branch `feat/turn-off-ai-phase2`. Scope: the structure and data model of the four page types (index, item page, company page, device page), tested against reader scenarios. Wording is out of scope.

All URLs below are the dev preview at `http://localhost:4336`, which also shows `researched` content. Production today has one published item (Copilot in Microsoft 365 apps) and no company or device pages, because every company and device file is `researched`. Statements about 20+ guides are projections from the data model, not observations.

Finding IDs use the prefix PT (page types). They do not reuse the U (usability review) or F (truthfulness review) IDs from the two earlier reports in this folder.

## Summary

| Page type | Scenarios handled well | Scenarios handled poorly or not at all |
|---|---|---|
| Index `/resources/turn-off-ai/` | Finding a guide by product or company name; filtering by device; arriving from an old `#meta-ai` link; scripts off (every row listed and opens); phone width | A product named only in a guide body (OneNote, Edge, Notepad); a product with AI but no switch on the chosen device (the row vanishes); a product not covered yet; scanning 20+ rows for a verdict; reaching device pages without scripts |
| Item page `/<slug>/` | Arriving from search or a shared link; fully off, partly off, no setting at all (in prose); several products in one guide; the reader's device listed first in "Jump to" | Which sections turn off and which only hide (not shown); conditions and "no switch on this device" live only in prose and the end callout, which "Jump to" does not list; images detached from their steps; what changed since the last check |
| Company page `/company/<slug>/` | Knowing only the company; a company with several guides | A company with one guide (repeats the index row); a guide that covers several companies; company summary drifting from its items; no route to that company's steps by device |
| Device page `/on/<device>/` | Off on some devices and not others (rows are step groups, not items); a device with only hide steps (Linux); a shared link to one device | Account-wide or subscription steps; conditions (work account, classic Outlook, region); feature present with no switch; product not available; adjacent steps; 20+ guides in one flat list; freshness |

Counts: 5 high, 6 medium, 5 low.

Most findings share one cause. A step group can say only three things: `heading`, `devices` and `result` (`src/content.config.ts:590-594`). The item page keeps everything else in prose. The device page shows only the heading, so everything else is lost there.

## High

### PT1 (account-wide steps are tagged as a device)

- **Scenario:** a step done once in an account or subscription that changes the feature on every device. Examples: "Drop Copilot from your subscription", the Meta training objection, and the Outlook switch that "covers Outlook on all your devices".
- **What the reader sees:** `devices` means two things: where you do the step, and where the feature changes. The subscription step is tagged `[web]` (`items/copilot-microsoft-365.md:21-23`). `/on/web/` lists "Copilot in Microsoft 365 apps: Drop Copilot from your subscription" under "You can turn these off", beside Outlook. `/on/ios/` does not list it, though a plan without Copilot may be a route for Word on an iPhone. Unsure: the item body does not say whether the plan change removes Copilot from the phone apps, and truthfulness finding F4 (privacy route for phone and web readers) names another route.
- **Why it fails:** the iPhone reader with Word misses an account-wide step that may apply to them. The Web reader reads a plan change (with cost, and the risk of cancelling, truthfulness finding F8 (downgrade step one click from cancel)) as a switch.
- **Proposed change (medium, data-model change):** add a group field `scope: device | account` (or split `devices` into `done_on` and `applies_to`). Device pages list account-scope groups in their own short section, "Settings in your account (all devices)", on every device the item covers.

### PT2 (conditions are not in the data)

- **Scenario:** a step works only with a personal account, a certain plan, a region, an app edition or version, or only for a technical reader. A step has a side effect (it turns other features off too).
- **What the reader sees:** conditions exist only in body prose and headings. `/on/windows/` lists "Copilot in Microsoft 365 apps: Outlook" under "You can turn these off", but classic Outlook for Windows has no switch (`items/copilot-microsoft-365.md:7`, `:210`). It lists "Word, Excel, PowerPoint and OneNote on Windows" as off with no hint that a work or school account shows no setting. "If your app has no Enable Copilot checkbox" sits under "You can turn these off", with no warning that it also turns off text predictions and suggested replies (`:190`). Meta AI's region limit is in the company summary only. "(technical)" survives on the device page only because it is in the heading text (`items/copilot.md:12`).
- **Why it fails:** the device page promises an off switch the reader may not have. This is the anti-goal in `turn-off-ai-phase2-design.md` ("A device page that implies an off switch the item lacks on that device"), reached through a condition, not a device.
- **Proposed change (medium, data-model change):** add an optional `conditions` list per group from a fixed set: `personal-account`, `plan`, `region`, `app-version`, `technical`, `side-effects`, `may-return`. Render each as a short qualifier on the device row and under the item page heading ("Personal account only", "New Outlook only" as a free-text `note`). The build can require a `technical` tag when the heading says "technical".

### PT3 (`result` is measured against different things)

- **Scenario:** a guide with sub-features (the taskbar button, the Copilot key, comment summaries) under one headline feature.
- **What the reader sees:** the rule says `off` "turns the feature off" (`list.md`, step_groups bullet), but authors apply it to the group's own sub-feature. "Windows 11: turn off Ask Copilot on the taskbar" is `off` (`items/copilot.md:15-17`), so `/on/windows/` opens with "You can turn these off: Microsoft Copilot: Windows 11: turn off Ask Copilot on the taskbar", while the item's answer is "Partly". Facebook "Allow comment summaries" turns that feature fully off but is tagged `hides` (`items/meta-ai.md:15-17`). Uninstalling the Copilot app (removes it; updates may bring it back) and unpinning a button are both `hides`.
- **Why it fails:** a Windows reader scanning the top section concludes Copilot can be turned off. The same action gets different tags in different guides, so device sections mix unlike things.
- **Proposed change (small, rule and re-tag; medium if new fields):** define `result` against the item's headline feature, and say so in `list.md` and the curated-list skill. Add an optional group field `part` (the sub-feature name, "the taskbar button") so a sub-feature can be `off` without reading as the whole product. Use the `may-return` condition from PT2 (conditions are not in the data) for uninstalls.

### PT4 (no switch and not available both read as absence)

- **Scenario:** the feature runs on a device but has no setting there (Word on iPhone). A product is not available on a device at all (a hypothetical: a phone-only app on a Linux computer). This is open question Q1 (device pages cannot list what has no setting) in `turn-off-ai-phase2-design.md:78`.
- **What the reader sees:** `/on/ios/` shows Outlook under "You can turn these off" and says nothing about Word, Excel or PowerPoint. The intro asks the reader to infer it ("A product with no entry here may have no setting for it"). On the index, the device filter matches only devices that have a step group (`src/lib/curatedList.ts:37-40`, `src/components/CuratedListIndex.astro:467`), so a guide whose only news for a device is "no switch" disappears from that filter, and an empty filter says "No guides for X yet".
- **Why it fails:** the device page and filter treat four states the same: no setting, not available, not researched, and no AI. "Can't be turned off on your iPhone" is the answer the reader came for, and it is the one the page cannot give. At 20+ guides, a reader can no longer check each guide by hand.
- **Proposed change (medium, data-model change):** add per-item `no_setting: [devices]` and `not_on: [devices]`. The device page gets a section "No setting on <device>" whose rows link to the item's "What doesn't work" callout (needs an id, see PT7 (item page hides the structure it has)). The index filter matches `no_setting` devices too, so the row stays visible with its summary.

### PT5 (freshness: a re-check can unpublish a guide, and changes are invisible)

- **Scenario:** a vendor moves a setting; the guide is re-checked; a reader returns to see whether anything changed.
- **What the reader sees:** an edit to a published item's body sets `state: researched` and removes `approved` (`.claude/skills/curated-list/SKILL.md`, rule 3 and research step 6). Production loads published items only (`src/content.config.ts:549-576`, `src/lib/curatedListLoad.ts:35`). Item pages show one "Last checked" date (`[item].astro:72`); device rows show none (`on/[device].astro:56-63`); company files have no date. There is no field for what changed. The usability review raised the missing "what changed" note as U16 (bookmarks and return visits).
- **Why it fails:** if a release is built while a re-checked guide waits for approval, two things can happen. With other published guides, its item page returns 404, its row leaves the index, its device rows leave every device page, and its company page can disappear; shared links break at the moment the guide matters most. With no other published guide (today's state), the production build fails (`src/lib/curatedListLoad.ts:38-40`; the skill's unpublish step warns of this). If no release is built, the old steps stay live with no sign that they are being checked. Unsure: `turn-off-ai-index-design.md` (Constraints) batches edits on a branch until approval, which avoids the gap when followed; this review did not check whether that holds for routine re-checks on `main`.
- **Proposed change (large, data-model and workflow change):** keep the last approved version live while a revision waits (for example, revisions in a separate file or field, approved as a unit). Add a `changes` list (date and one line) shown under "Last checked", and an optional `notice` the operator can set ("Microsoft moved this setting on <date>; we are checking"). Show the item's checked date on device rows.

## Medium

### PT6 (device page is one flat list)

- **Scenario:** 20+ guides; a reader who knows only their device.
- **What the reader sees:** rows are "<item title>: <group heading>", sorted by result, then item order (`src/lib/curatedList.ts:81-88`). `/on/windows/` already has 14 rows from 3 guides; Microsoft Copilot rows sit in two sections, split by Google rows. Rows carry no summary, product or company grouping.
- **Why it fails:** projection: at 20+ guides the Windows page holds 60 or more rows. The reader cannot find "Copilot" without reading every row, and one product's steps are spread across sections.
- **Proposed change (medium, no data-model change):** group rows by item inside each section, with the item title once as a subheading and its groups beneath it. Or group by item first and mark each group's result. Add a short in-page index of products at the top.

### PT7 (item page hides the structure it has)

- **Scenario:** a reader from search on an item page; a reader arriving with `?device=ios`.
- **What the reader sees:** `step_groups` results and devices never appear on the item page. "Jump to" lists headings only (`[item].astro:74-83`). The "What doesn't work" callout has no id and is not in "Jump to" (rendered as a bare `<blockquote>`). With `?device=ios` the iPhone reader sees "Outlook (iPhone/iPad)" marked first, but nothing at the top says Word on iPhone has no switch.
- **Why it fails:** the reader must read every section to learn which steps turn things off and which only hide. The answer to "what can't I do on my device" sits at the end, after all the steps (usability finding U8, most useful sentence last, still applies).
- **Proposed change (small, no data-model change):** under each `###` heading, render the group's result and device labels ("Turns it off · Windows PC"). Add "What doesn't work" to "Jump to" with a fixed id. With PT4 (no switch and not available both read as absence) in place, a `?device=` visit can also show "No setting on iPhone/iPad for: Word, Excel, PowerPoint" at the top.

### PT8 (one product, one company and search are tied to item fields)

- **Scenario:** one guide covers several products; one product appears in several guides (Edge is in Microsoft Copilot today; a separate Edge guide would be a second); a guide about one kind of setting across companies, which `list.md` allows ("one kind of setting across products").
- **What the reader sees:** `company` is a single required string (`src/content.config.ts:584`), so a cross-company guide must pick one company and appears on one company page only. Index search reads title, subtitle and company only (`CuratedListIndex.astro:81`). A search for "OneNote", "Notepad", "Designer", "Paint" or "taskbar" finds nothing, though the guides cover them.
- **Why it fails:** readers search by the app in front of them, not by the guide's name. Projection: at 20+ guides more products sit only in bodies.
- **Proposed change (medium, data-model change):** add `products: string[]` (the apps a guide covers) and feed it to search and to a product line on the row. Allow `company` to be a list, or add `companies`, so a cross-company guide appears on each company page.

### PT9 (page types barely link to each other)

- **Scenario:** a reader on an item page wants the same device's other settings; a reader with scripts off; a reader who knows only their device.
- **What the reader sees:** the index links to a device page only after the reader presses a device button, through a script-built link (`src/components/CuratedListIndex.astro:63`, `:486-489`). With scripts off, the controls stay `hidden` (checked in the served HTML), so no device page link exists on the index. Item pages link to neither their company nor any device page; the design notes defer the company link (`turn-off-ai-phase2-design.md:21`). Company pages do not link to device pages.
- **Why it fails:** device pages are hard to find for the reader who needs them most (knows only their device), and impossible to find with scripts off.
- **Proposed change (small, no data-model change):** add a static "By device" row of plain links to built device pages on the index, visible with scripts off. On item pages, link the company name and each device label to their pages.

### PT10 (adjacent steps are framed as doing nothing)

- **Scenario:** a step that changes something next to the feature: ask Meta not to train on your posts, delete chat history, stop data sharing. This is open question Q2 (keep the third device section or drop `none` groups) in `turn-off-ai-phase2-design.md:79`.
- **What the reader sees:** `result: none` puts the step under "These do not turn off, hide or limit AI on <device>" (`on/[device].astro:41`). A device page cannot exist on `none` steps alone (`src/lib/curatedList.ts:103-105`).
- **Why it fails:** the heading tells the reader what the step does not do, not what it does. Projection: privacy and training steps are likely to recur across 20+ guides, and readers who came for them have no category to scan.
- **Proposed change (small, enum rename and copy):** rename `none` to `related` with a short required `about` field ("your data and AI training"). Head the section "Related settings" and show the `about` text on each row.

### PT11 (index rows give no verdict until opened)

- **Scenario:** a reader scanning 20+ guides for which ones can be turned off.
- **What the reader sees:** a closed row shows title, subtitle and the dev label (`CuratedListIndex.astro:83-87`). The answer ("No.", "Partly.") is inside the opened row. "Open all summaries" helps, but on a phone 20 open summaries are long. The result filter and badge are a non-goal in `turn-off-ai-index-design.md` (usability report question Q1, result per step, not per item).
- **Why it fails:** the reader must open each row to learn the one fact that sorts them.
- **Proposed change (small, data-model change):** add an optional `verdict` enum per item (`yes`, `partly`, `no`, `depends`), checked at build time against the summary's first word, and show it as a short word in the closed row. A derived badge from `step_groups` alone would show "off" for Microsoft Copilot because of the taskbar group (see PT3 (`result` is measured against different things)), so a hand-set field is safer.

## Low

### PT12 (the device set is fixed in code)

- **Scenario:** future guides for ChromeOS, smart TVs, smart speakers, cars, watches, or Samsung features; iPhone and iPad with different settings.
- **What the reader sees:** `DEVICE_IDS` is a constant with six values (`src/lib/curatedList.ts:2`). "Web" means both "a web app" and "a setting you change in a browser" (see PT1 (account-wide steps are tagged as a device)).
- **Why it fails:** a guide for a TV must tag `web` or nothing. Readers of those devices get no filter or page.
- **Proposed change (small, code change):** move device ids into the resource page's `devices` list (`src/lib/listSchema.ts:15`) and validate items against it.

### PT13 (company page adds little and drifts)

- **Scenario:** a company with one guide; a company whose guides change.
- **What the reader sees:** `/company/meta/` and `/company/google/` repeat the index row under a hand-written summary that restates the item summary. The Microsoft summary (`companies/microsoft.md`) describes only the Microsoft 365 guide, while `/company/microsoft/` also lists the Microsoft Copilot guide. The skill asks for a re-review when an item publishes; no build check enforces it.
- **Why it fails:** the company page is a weaker copy of the index row, and its summary can contradict its own list.
- **Proposed change (small, no data-model change):** build a company page only for two or more guides, and link the index heading straight to the item page otherwise. On company pages with several guides, show each guide's devices. Add a check that the company summary was approved on or after its newest item's approval date.

### PT14 (products not covered yet look like "no AI")

- **Scenario:** a reader searches for Apple Intelligence or Gemini, which exist as `not-researched` items.
- **What the reader sees:** "No guides match" on the index; their item pages return 404 (`/apple-intelligence/`).
- **Why it fails:** the reader cannot tell "not covered yet" from "nothing to turn off". Unsure: listing planned products may set expectations the site cannot meet on schedule.
- **Proposed change (small, no data-model change):** list the titles of `not-researched` items in one line under the index ("Not covered yet: Apple Intelligence, Gemini"), and include them in search with that label.

### PT15 (images are not tied to a step group)

- **Scenario:** a guide with screenshots for several sections.
- **What the reader sees:** all images render after the body and callout (`src/components/ListItemBody.astro:20-25`). The image schema has no field for its section (`src/content.config.ts:596-601`). Usability finding U5 (image far from its step) raised this for the one-page list; it still applies.
- **Why it fails:** a reader on a step does not know a picture of it exists. Projection: worse as guides gain images.
- **Proposed change (small, data-model change):** add an optional `heading` to each image and render it after that group's steps.

### PT16 (a device row has no summary of its own)

- **Scenario:** a reader gets a shared link to a device page and wants to know what each row does before opening it.
- **What the reader sees:** a row is only "<item title>: <group heading>" (`on/[device].astro:58-60`). Headings are written for the item page, so some read oddly alone: "Copilot in Microsoft 365 apps: If your app has no Enable Copilot checkbox".
- **Why it fails:** the reader must open each guide to learn what a row does. The design notes keep the item summary off device pages on purpose, which is right; there is no per-group text to use instead.
- **Proposed change (small, data-model change):** add an optional per-group `summary` (one short sentence for the device page). Most of its value comes with PT2 (conditions are not in the data), so do them together.

## What works

- Device rows are step groups, not items, so a partly-off product never reads as fully off on a device where it has no step group. `/on/ios/` shows only Outlook for Microsoft 365.
- The build fails when `step_groups` and `###` headings disagree (`src/lib/curatedList.ts:19-35`), so device pages cannot point at steps that do not exist.
- Each item, company and device page has its own title, share card and address, which covers the search and shared-link journeys.
- With scripts off, the index lists every row and each row opens (controls stay `hidden`; rows are `<details>`).
- At 520 px wide, the top 1500 px of the index, the Microsoft 365 item page, `/company/microsoft/` and `/on/windows/` show no sideways scroll. This review did not check the Copilot item, where usability finding U10 (PowerShell block cut off on the phone) reported a clipped code block.
