# Truthfulness review: Turn Off AI You Didn't Ask For

Date: 2026-11-25. Branch `feat/curated-list-poc`. Two independent reviews: one by Opus and one by Sonnet. The two agents worked from the same files and the same severity scale and did not see each other's findings. The review looks from a reader's view: is the page true for an ordinary person who wants an AI feature gone. It is not a legal or deep technical audit.

Scope: the page frontmatter and intro (`src/content/resources/turn-off-ai.md`), the reader-visible labels in `src/components/CuratedList.astro`, the three published items (Meta AI, Microsoft Copilot, Copilot in Microsoft 365 apps), the held item (Google AI Overviews), the two stubs, and the item images.

Method: the agents fetched each cited source by plain fetch. A step behind a login, a paid plan or a device counts as "could not verify", never as "supported". No one ran the steps on a device. All in-app steps are checked against vendor help text only.

Severity, by harm to the reader:
- **High:** the reader follows the page and it fails, or the page makes a promise the reader relies on that is false.
- **Medium:** a label, path or availability detail is off but the reader can still get there, or the page leaves out something material.
- **Low:** wording, over-hedging, stale but harmless detail.

"Agreement" shows which review found the item: O (Opus), S (Sonnet), or both. I checked both high findings, plus the two Microsoft 365 findings (F3 and F4), against the files and the Microsoft page on 2026-11-25. All four hold.

Paths: "R" is `src/content/resources/turn-off-ai.md`. Items are under `src/content/lists/turn-off-ai/items/`.

## Findings

| ID | Sev | Where | Problem for the reader | Agreement | Suggested fix |
|---|---|---|---|---|---|
| F1 | high | R:3 (description) | Promises "guides to disable Meta AI, Google AI Overviews, and Microsoft Copilot". The Google item is held, so the live page has no Google section. Google says AI Overviews "cannot be turned off". The Meta item says "No setting in any of these apps turns it off" (meta-ai.md:155). The description is the search-result snippet, so it sets the reader's expectation before they arrive. | both (O high, S high) | Drop Google until it publishes. Replace "disable" with "turn off, limit or hide". Name Copilot in Microsoft 365 apps. |
| F2 | high | R:28 (intro) | "Here's how to take it back out." Meta AI cannot be removed. Copilot cannot be turned off in phone and web Word, Excel and PowerPoint, or in classic Outlook for Windows. Each item's opening is honest, but the page-level promise is not. | both (O high, S medium) | Promise less: say what you can switch off, what you can only hide, and what stays. |
| F3 | medium | copilot-microsoft-365.md:143, 163-168 | The intro says "Outlook has one switch for all your devices", and the Outlook steps never mention classic Outlook. Microsoft: "no estimated date for when turning Copilot on or off will be available in classic Outlook on Windows." A classic Outlook user follows the steps and finds no switch. Only the closing callout (line 192) says so. | S | In the Outlook section, add: new Outlook only; classic Outlook for Windows has no switch. Say how to tell which Outlook you have. |
| F4 | medium | copilot-microsoft-365.md:143, 192 | The item says phone and web readers can't turn Copilot off, and stops there. Right after that note, Microsoft adds: "In the meantime, you can change your privacy settings to turn off Copilot." The item offers the privacy route only for older desktop versions. | S | Point phone and web readers to the privacy-setting route, with its side effects. |
| F5 | medium | meta-ai.md:179-189 | The "Ask Meta not to train AI" steps read as available to everyone. Proton (2025-10-27): a formal opt-out exists in the EU, UK and a few other countries, but "most people in the US and the rest of the world currently don't have this option." The section also turns nothing off, which the item says (line 185), but its heading does not. | O (S raised the heading) | Say the option may not appear outside the EU and UK. Mark the path unconfirmed elsewhere. Make the heading say it is not an off switch. |
| F6 | medium | R:24 (404 Media further reading) | The note gives "7,000+ websites ... 87% ... 69% ... 50%". The cited page is paywalled, and its free text gives only "55 percent". Other outlets give these numbers, but disagree on Google (86 or 87%) and say the sites were Californian. The audit covers ad-tracking opt-outs (Global Privacy Control, a browser signal), not AI settings, yet the note ends "Verifying they stay off is another", which implies AI switches get ignored. | both | Say it is about ad-tracking opt-outs on California sites. Cite the outlet or the webXray report that has the numbers. Drop the implied AI link. |
| F7 | medium | copilot.md:151-155 | "Find Copilot in the list", then Uninstall. Microsoft names two apps: "Copilot" and "Microsoft Copilot" (the renamed Microsoft 365 app). A reader may see two entries and remove the wrong one. Microsoft's uninstall instructions appear only on an IT admin page. | both (O ambiguity, S thin sourcing) | Name the entry to remove. Say what removing the other one does. Add: "If there is no Uninstall option, see the PowerShell steps." |
| F8 | medium | copilot-microsoft-365.md:184-186 | The downgrade step sends the reader to **Cancel subscription** and says to pick a plan with fewer features if one appears. A reader who sees no cheaper plan is one click from cancelling and losing the desktop apps. | S | Add: "If no cheaper plan appears, stop; do not confirm the cancel." |
| F9 | medium | meta-ai.md:163-183 | The WhatsApp mute and archive steps and all Instagram, Messenger and Facebook steps rest on one source, an Avast guide. Both reviews got HTTP 403 from it, and no Meta page confirms these labels. This is a coverage gap: the steps may be right, but no fetched source backs them today. | both | Find Meta help pages for these labels, or mark the steps unconfirmed. |
| F10 | low | copilot.md:169-175 | The **Ask Copilot** switch: the Microsoft source shows where it is but only describes turning it on, and does not say which PCs have it. | both | Add "Not every PC shows this setting." |
| F11 | low | copilot.md:147, 177-181 | The intro lists Windows key + C as a way in, but the key-remap step fixes only the Copilot key. | S | Say whether Win+C still opens Copilot, or mark it unconfirmed. |
| F12 | low | meta-ai.md:163 | "Archive it" to hide the chat. WhatsApp unarchives a chat when a new message arrives unless "Keep chats archived" is on. | S | Say it may come back when Meta AI sends something. |
| F13 | low | meta-ai.md:159 | "tap the menu icon (which icon is unconfirmed)". The Android help page names it: More (three vertical dots). | O | On Android, say **More** (three dots). |
| F14 | low | meta-ai.md:159 | "Either person in a one-to-one chat can turn it on." The source says anyone can turn it on or off, so the other person can undo it. | O | Add that the other person can also turn it off. |
| F15 | low | meta-ai.md (whole item) | Press reports (Axios, 2026-09-08) say Meta's Muse agent runs in WhatsApp chats. The item does not say whether Restricted chat or /reset-ai covers it. | O | Research Muse, or say the item covers Meta AI only. |
| F16 | low | meta-ai.md:172 | The Facebook "Allow comment summaries on your posts" label: one secondary guide calls it "Show comment summaries on posts", and no Meta page was found. | S | Confirm the label or mark it unconfirmed. |
| F17 | low | copilot.md:209 | The removal policy "applies only when the app hasn't been opened in 28 days". Microsoft lists other conditions too. | O | Add "among other conditions", or drop the 28 days. |
| F18 | low | copilot.md:205 | Says Copilot features in the Settings app are "unconfirmed". Microsoft's policy page lists one (agentic search; Enterprise and Education, Insider builds). | O | Say it exists and only those admins can turn it off today. |
| F19 | low | copilot-microsoft-365.md:192 | "Designer, Notepad and Paint can't be turned off." True for home users; admin policies exist for some Paint features. | O | "can't be turned off from the app". |
| F20 | low | copilot-microsoft-365.md:143 | Lists the Pro plan. The Copilot FAQ names Personal, Family and Premium; Pro appears only in the terms line. | O | Harmless; keep or drop. |
| F21 | low | R:16 | Consumer Reports: "The most thorough single resource available." An unsourced superlative, and the page returned 403. | both | Drop the superlative. |
| F22 | low | R:5 | `pubDate` 2026-03-04, but two of the further-reading articles are dated later (Kaspersky 2026-03-05, 404 Media 2026-04-14). | S | Update the date or add an updated date. |
| F23 | low | google.md:214 (held) | "the overviews still load": the extension listing says it hides them with CSS but does not say they still load. | O | "it hides them on the page; Google still sends them". |
| F24 | low | google.md:182 (held) | The DuckDuckGo section covers Search Assist only. The same help page also has a "Turn off Duck.ai" switch. | O | Add the Duck.ai switch. |

## Checked and supported

Both reviews found these supported by the vendor's current help text (not run on a device):

- **Meta AI (WhatsApp):** Restricted chat (path, group admins only, latest version, primary device, replaces Advanced chat privacy); deleting chats on Android and iPhone; /reset-ai and /reset-all-ais; "only available in limited countries".
- **Microsoft Copilot (Windows):** the PowerShell commands, word for word; the Copilot key setting and its options; Ask Copilot overriding the key choice; the Edge toolbar path; TurnOffWindowsCopilot not covering the new Copilot.
- **Copilot in Microsoft 365 apps:** the Windows and Mac paths and minimum versions; one app on one device; the Outlook paths and the Mac version; the privacy route and its side effects; personal accounts only; removing the ribbon button only hides Copilot; downgrade at renewal.
- **Google (held):** "cannot be turned off", the Web filter, the Chrome site-search steps, the DuckDuckGo noai page and extensions.
- **Further reading:** the Kaspersky description.
- **Images:** all three match their captions.
- **Page labels:** the reader-visible labels in `CuratedList.astro` make no false claims.

The agents' full lists, with URLs: see the source drafts listed below.

## Could not verify

- Avast guide (www.avast.com/c-turn-off-meta-ai): HTTP 403. See F9.
- Instagram help page: it renders with scripts, so the fetch returned only the heading. The delete-chat step is already marked unconfirmed.
- Consumer Reports: HTTP 403.
- 404 Media: paywalled. See F6.
- Any step on a real device or account: Windows (Ask Copilot, Startup, Uninstall on a home PC, Win+C), the phone apps, Mac, and Outlook.
- `apple-intelligence.md` and `gemini-google-apps.md`: stubs with no claims.

## Where the reviews split

- F2 (intro promise): Opus rated it high; Sonnet rated it medium. I rank it high: it is the line under the title, and two of three published items cannot be fully turned off.
- Only Sonnet found F3, F4 and F8 (Microsoft 365 reader traps). Only Opus found F5's regional limit and the Muse gap (F15). Neither review saw the other's findings, so a single-model finding is not a weaker finding.

## Source drafts

The two agent drafts were in the session scratchpad and are not kept. This report includes every finding from both.
