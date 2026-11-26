---
name: Turn off AI you didn't ask for
page: src/content/resources/turn-off-ai.md
global_criteria:
  - Each step names the exact on-screen labels, and a source fetched in this run places each label where the step says it is. A vendor's own help page counts as current. A third-party source needs a date in the last 12 months. A step no source supports is marked unconfirmed in the body.
  - Steps that work come first. A step that only hides the feature says so.
  - The body says what the reader cannot turn off.
  - Every number and every claim about availability (platforms, regions, editions) has a source, and each is attributed to the right subject.
  - A non-technical reader can follow it. A technical step (registry, PowerShell, Group Policy) is marked as one.
  - Plain, direct copy in the site voice (docs/mission-and-voice.md). No marketing words, no hype, no scolding.
---

# Turn off AI: research notes

Readers are ordinary people who found AI switched on in a product they already use and want it off. Each item tells them how, for one feature, one product, or one kind of setting across products.

## Body format

- Open with one or two sentences: what the feature is, where it shows up, and whether it can be fully turned off.
- One `###` heading per app, platform or edition, then a numbered list of steps. Bold the exact on-screen labels (**Settings**, **Block**).
- Mark a technical step in its heading, for example "### Windows 11 Pro (Group Policy, technical)".
- End with a blockquote whose first line is `**What doesn't work**` alone, followed by what the reader cannot turn off, or what only looks like it works. It renders as the site's callout, with that line as its label.
- Write "unconfirmed" in the step itself when no fetched source supports it.
- No `##` headings (the page uses them for item titles). No links in headings.
- Frontmatter `summary`: one or two sentences. The first answers "can I turn it off?" the way the body does ("No.", "Partly.", "On a Windows PC or a Mac, yes").
- Frontmatter `step_groups`: one entry per `###` heading, in order, with the devices the steps cover and whether they turn the feature `off`, only `hides` it, or change nothing about it (`none`).

## Leads

The page published 2026-03-04 (git history of `src/content/resources/turn-off-ai.md`) is a lead for what to check, never a source.
