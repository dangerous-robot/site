# Changelog

What changed on Dangerous Robot in each release since version 1.0.0-beta.3, newest first. Each release has three parts:

- **Site**: the pages you read and use.
- **Research pipeline**: the software that finds sources and drafts claims for a person to review.
- **Research content**: the claims published, rechecked or removed.

Changes to the build and test tooling are left out. When a claim's verdict changes, its page shows a dated "Corrected" note with the previous verdict, and the [corrections page](/corrections/) explains how that works.

## Unreleased (version 1.0.0-beta.11)

### Site

- The site's version number moved from the About page to the [Research page](/research/), with a link to this changelog.
- New: this changelog.

### Research pipeline

- When the tie-breaker settles a claim on a different verdict from the first draft, the pipeline now rewrites the claim's summary and takeaway to match that verdict. A rerun of the Evaluator's check that changes the verdict does the same.
- When a source says no company scored above a grade, the pipeline reads that grade as an upper limit, not as the grade each company got. The limit counts only for the companies the source graded.
- A stored source now keeps a data table from its page, such as a table of grades, so the pipeline can read it.

### Research content

No changes yet.

## Version 1.0.0-beta.10 (November 17, 2026)

### Site

- The [Research page](/research/) explains how to suggest a source or ask for a new claim.
- A diagram on the Research page shows how a claim moves from a question to a published verdict, and where a person reviews it.
- Wording edits on the [About](/about/) and [Values](/values/) pages.

### Research pipeline

- A scheduled job rechecks published claims when they are due. Its results wait for a person to review them before anything changes on the site. The job's first run comes after the next release.
- The pipeline no longer uses Dangerous Robot's own claim pages as sources, and it cuts very long source pages to a size the model can read.
- When a draft claim is rewritten from the start, its earlier sign-off is cleared, so a person reviews the new version.

### Research content

- Nine new claims published, on AI energy use, data centers, training on user chats, AI safety, teens and AI companions, and AI in courts.
- The homepage claim on FLI's AI Safety Index has a new title, [None of the major AI Model Producers score above D+ on existential safety in the latest FLI AI Safety Index](/research/claims/subjects/ai-model-producers/ai-producers-existential-score/), and draws on FLI's Summer 2026 index. Its verdict stays True.
- Two claims rechecked, with no change of verdict.
- Wording fixes to 11 claims after a copy review.

## Version 1.0.0-beta.9 (October 30, 2026)

### Site

- New [Watch page](/watch/) with YouTube playlists. The video player loads only when you press Play.
- Subject claim pages are kept out of search results, like the other claim pages.
- Page addresses end in a slash, so links and the sitemap no longer go through a redirect.
- Petitions: an unconfirmed signature is deleted after 7 days again, as the [privacy page](/privacy/) says (live from November 3, 2026).
- The Research page's common questions link to the About page instead of repeating it.

### Research pipeline

No changes.

### Research content

No changes.

## Version 1.0.0-beta.8 (October 20, 2026)

### Site

- The petition sign form has a bot check, so a script cannot sign a stranger's email address up for confirmation emails.
- Each open petition shows a QR code for its page, and a one-page flyer to print.

### Research pipeline

- The pipeline was rebuilt. Each claim now takes one path: find sources, draft a verdict, have the Evaluator check it, settle a disagreement with a tie-breaker, and hand a review packet to the person who signs off. Published claims can be rechecked the same way.

### Research content

No changes.

## Version 1.0.0-beta.7 (October 13, 2026)

### Site

- The [Responsible AI chatbots](/resources/responsible-ai/) page compares chatbots side by side. Each cell cites a source or a reviewed claim, or says it is not yet sourced.
- The [Values](/values/) page adds the position "People have a right to informed choices about AI".
- Claim pages name the Evaluator, the AI agent that checks each draft verdict, and use a scale as the claim icon.

### Research pipeline

- The Evaluator grades the claim's statement itself, with the summary as context.
- Sources about a different organization no longer raise a claim's verification level.
- An archived copy of a source is recorded only when it loads the same page.
- The pipeline does not publish a claim whose verdict a person overrode until that override is reviewed.

### Research content

- Six claims published on whether AI chatbots run on renewable energy, cited on the [Responsible AI chatbots](/resources/responsible-ai/) page.
- One claim removed: "Brave Browser is hosted on renewable energy", with the sources that only it cited.

## Version 1.0.0-beta.6.2 (October 13, 2026)

### Site

- The petition sign form has a box to get occasional email updates about the campaign.
- A signer who has not confirmed gets one reminder email 4 days after signing.

### Research pipeline

No changes.

### Research content

No changes.

## Version 1.0.0-beta.6.1 (October 13, 2026)

### Site

- After you sign a petition, a message asks you to confirm by email and says an unconfirmed signature is deleted after 7 days.

### Research pipeline

No changes.

### Research content

No changes.

## Version 1.0.0-beta.6 (October 8, 2026)

### Site

- A [reviewer profile page](/people/brandon-f/), and claim pages show the reviewer's handle.
- Claim pages show the Evaluator's reasoning and the reasons a claim was flagged.
- A post or petition can carry an image, shown under the byline and used when the page is shared.
- The [AI Safety Index](/resources/ai-safety/) page covers FLI's Summer 2026 index. The Winter 2025 page has its own address.
- The menus link the pledge in place of Writing, and the Resources page lists the guides that are ready, plus Writing.
- Light-background and inverted versions of the logo.
- Third-party images are marked as keeping their own licenses.

### Research pipeline

- When a recheck changes a published claim's verdict, the published version stays live until a person approves the change. The approval adds a dated correction note that keeps the previous verdict visible.
- After it stores a source, the pipeline records a dated archived copy of the page.

### Research content

- All 29 stored sources point to a dated archived copy on the Internet Archive.

## Version 1.0.0-beta.5 (October 6, 2026)

### Site

- New [privacy page](/privacy/), linked from the footer.
- On a petition, the sign form comes before the article.
- The [self-improvement pledge](/petitions/prohibit-ai-self-improvement/) defines its terms, is aimed at AI developers and credits both authors.
- The [Values](/values/) page opening covers writing and petitions.
- Draft claims are left out of the live site.

### Research pipeline

No changes.

### Research content

No changes.

## Version 1.0.0-beta.4 (October 6, 2026)

### Site

- The homepage has a new tagline and opening line, and a spotlight on one featured page, first the AI Safety Index.
- The footer is shorter.
- Petitions have their own section at [/petitions/](/petitions/), with a public tally of signatures.
- The [self-improvement pledge](/petitions/prohibit-ai-self-improvement/) is published, with a form to sign it.

### Research pipeline

- Claim summaries cite sources by title, not by internal reference codes.
- A source is accepted only when its page, or an archived copy of it, was actually fetched.
- The pipeline's default model, gpt-oss-120b, now runs on GreenPT, because Infomaniak stopped serving it.

### Research content

- "Brave Browser is hosted on renewable energy" was refreshed, and its verdict changed from False to Unverified. This claim was removed in version 1.0.0-beta.7.
- One claim's text had raw citation codes replaced with source titles.

## Version 1.0.0-beta.3 (October 4, 2026)

The first tagged release. Earlier work is not listed here.

### Site

- A new homepage built around the two kinds of AI danger.
- A [Writing](/writing/) section with an RSS feed.
- New [About](/about/) and [Corrections](/corrections/) pages.
- Claim pages name the person who reviews each verdict, and each verdict label links to what it means.
- A signed [Values](/values/) page.

### Research pipeline

Not listed for this release.

### Research content

- Three claims were live at this release, among them the homepage claim on [FLI's AI Safety Index](/research/claims/subjects/ai-model-producers/ai-producers-existential-score/).
