# Site Architecture

Static Astro site, deployed to GitHub Pages, that publishes writing and editorial guides on AI literacy alongside structured research content (claims, sources, entities).

## Stack

| Component     | Detail                        |
|---------------|-------------------------------|
| Framework     | Astro 6.x (`^6.4.8`)         |
| Node          | >= 22                         |
| Output        | Static HTML (default adapter) |
| Hosting       | GitHub Pages                  |
| Custom domain | `dangerousrobot.org`          |

Runtime dependencies are Astro plus `@astrojs/sitemap` (sitemap integration), `@astrojs/rss` (the `/writing` feed), `js-yaml` (YAML parsing in the `content.config.ts` loaders), and `lucide-astro` (icons). Dev dependencies include `markdownlint-cli2`, `gray-matter`, `tsx` (used by lint and validation scripts), `@types/js-yaml`, and `@playwright/test` (browser tests for `/watch`).

## Content Collections

The site mixes pipeline-managed research content (under `research/`, outside `src/`) with hand-authored editorial content (under `src/content/resources/` and `src/content/writing/`). Astro's content layer loads both via loaders defined in `src/content.config.ts`.

Eight collections are defined:

| Collection  | Loader / source                        | Schema highlights                                        |
|-------------|----------------------------------------|----------------------------------------------------------|
| `claims`    | custom `claims-with-audit` loader      | title, entity, topics, verdict, confidence, as_of, sources, audit (sidecar), corrections (optional) |
| `sources`   | `glob()` from `research/sources`       | url, title, publisher, kind, summary, key_quotes         |
| `entities`  | `glob()` from `research/entities`      | name, type (company/product/subject), website, description |
| `criteria`  | `file()` from `research/templates.yaml` (single file) | slug, text, entity_type, topics, core, notes |
| `resources` | `glob()` from `src/content/resources`  | title, description, pubDate, layout, wallpaper, topics (resources-scoped enum), data, further_reading |
| `writing`   | `glob()` from `src/content/writing`    | title, description (max 200), pubDate, updatedDate, author, ai_assisted, draft, tags |
| `actions`   | `glob()` from `src/content/actions` (flat, `*.md`) | the writing fields minus tags, plus petition, petition_statement |
| `watchPlaylists` | custom `watch-youtube` loader (YouTube Data API v3 at build) | slug, youtubeId, order, name, creator, description, status (`ok`, `empty`, `failed`), dataMode, videos (embedded) |

The `sources` and `entities` collections use a `glob()` loader -- each entry is a Markdown file with YAML frontmatter. The Markdown body is rendered as HTML on detail pages via Astro's `render()` function.

The `claims` collection uses a custom loader (`claims-with-audit`) that reads each claim's `.md` file and, if a paired `.audit.yaml` sidecar exists, merges it into the claim's `audit` field. See [content-model.md](content-model.md) for the audit sidecar schema.

The `criteria` collection uses a `file()` loader, loading all entries from a single YAML file rather than individual Markdown files.

The `resources` collection holds editorial articles for the `/resources/` section (decision tools, comparison articles, reference guides). Its schema is independent of the research collections: it carries a layout discriminator (`article | matrix | list | tool`), a wallpaper variant, a small resources-scoped `topics` enum (`ai-literacy`, `ai-safety`, `consumer-guide`, `responsible-ai`), and an optional `data` payload that is validated per layout at render time. See AGENTS.md "Editorial content" section for the boundary between `research/` and `src/content/resources/`.

The `watchPlaylists` collection feeds `/watch`; see [Watch page data](#watch-page-data).

The `writing` collection holds blog posts for `/writing`. Posts are authored by hand or through the Sveltia CMS admin (see [Writing and the admin](#writing-and-the-admin)). Field reference and draft rules are in [content-model.md](content-model.md#writing).

### Content directory structure

```
research/
  claims/
    ecosia-ai/renewable-energy-hosting.md
    greenpt/renewable-energy-hosting.md
    subjects/ai-model-producers/ai-producers-existential-score.md
  entities/
    companies/ecosia.md        # parent record, not a claim target
    products/ecosia-ai.md
    products/greenpt.md
    subjects/ai-model-producers.md
  sources/
    2025/earthday-chatgpt-prompt-cost.md
    2025/fli-safety-index.md
    ...
  templates.yaml

src/content/resources/
  ai-safety.md
  responsible-ai.md
  should-i.md
  turn-off-ai.md

src/content/lists/            # operator-curated lists (curated-list skill)
  turn-off-ai/
    list.md                    # global criteria and research notes; not rendered
    items/<slug>.md            # one item each; state not-researched | researched | published
    items/images/

src/content/writing/
  why-dangerous-robot-exists.md

src/content/actions/
  prohibit-ai-self-improvement.md
```

Subdirectory structure within each `glob`-loaded collection is flexible -- the loader picks up all `**/*.md` files under the base path. The full relative path (minus extension) becomes the entry's `id`, which drives URL slugs.

## Page Routing

All routes are statically generated at build time via `getStaticPaths()`.

The site has four top-level URL spaces, plus a few single static pages (`/about`, `/act`, `/corrections`, `/privacy`, `/values`, `/credits`) and one profile page per reviewer (`/people/{handle}`):

- `/` -- the homepage: the site's thesis in excerpts, a spotlight on one featured entry (the Act page when nothing is featured), a "Where to start" menu, and two research claims (see [Homepage](#homepage)).
- `/petitions/{slug}` -- one page per `actions` entry, with the sign block (see [`petitions.md`](petitions.md)).
- `/petitions` -- open AI safety petitions run by other organizations (`src/data/petitions.ts`), the rule for listing one, and the site's own petitions with their status.
- `/act` -- four things a reader can do, smallest first, laid out as a staircase: each step sits one tread further in than the last on wide screens, and the treads flatten into a numbered list on phones. No image and no script.
- `/writing/*` -- blog posts, plus an RSS feed.
- `/research/*` -- the research tool: claims, entities, sources, criteria, taxonomy indexes, plus a `/research/` hub that explains how the tool works (FAQ + explainer).
- `/resources/*` -- the editorial section: hand-authored articles, comparison matrices, decision tools, and how-to guides.

| Route pattern                  | File                                              | Data source                                 |
|--------------------------------|---------------------------------------------------|---------------------------------------------|
| `/`                            | `src/pages/index.astro`                           | `claims`, `entities`, `criteria`, `actions` collections |
| `/writing`                     | `src/pages/writing/index.astro`                   | `writing` collection (newest first)         |
| `/writing/[...slug]`           | `src/pages/writing/[...slug].astro`               | `writing` collection                        |
| `/writing/rss.xml`             | `src/pages/writing/rss.xml.ts`                    | `writing` collection (drafts excluded)      |
| `/act`                         | `src/pages/act.astro`                             | Static copy; the petition count from `src/data/petitions.ts` |
| `/petitions`                   | `src/pages/petitions/index.astro`                 | `src/data/petitions.ts`, `actions` collection, petition Worker |
| `/petitions/[slug]`            | `src/pages/petitions/[slug].astro`                | `actions` collection                        |
| `/research`                    | `src/pages/research/index.astro`                  | Static explainer + FAQ content              |
| `/research/claims`             | `src/pages/research/claims/index.astro`           | `claims` collection                         |
| `/research/claims/[...slug]`   | `src/pages/research/claims/[...slug].astro`       | `claims` collection                         |
| `/research/sources`            | `src/pages/research/sources/index.astro`          | `sources` collection                        |
| `/research/sources/[...slug]`  | `src/pages/research/sources/[...slug].astro`      | `sources` collection                        |
| `/research/entities/[...slug]` | `src/pages/research/entities/[...slug].astro`     | `entities` collection                       |
| `/research/companies`          | `src/pages/research/companies/index.astro`        | `entities` (company type), only those with a published claim |
| `/research/products`           | `src/pages/research/products/index.astro`         | `entities` (product type), only those with a published claim |
| `/research/subjects`           | `src/pages/research/subjects/index.astro`         | `entities` (subject type)                   |
| `/research/topics`             | `src/pages/research/topics/index.astro`           | `claims` (cross-cutting taxonomy)           |
| `/research/topics/[topic]`     | `src/pages/research/topics/[topic].astro`         | `claims` (filtered by topic)                |
| `/research/criteria`           | `src/pages/research/criteria/index.astro`         | `criteria` collection                       |
| `/research/criteria/[slug]`    | `src/pages/research/criteria/[slug].astro`        | `criteria` collection                       |
| `/resources`                   | `src/pages/resources/index.astro`                 | `resources` collection (hub list)           |
| `/resources/[...slug]`         | `src/pages/resources/[...slug].astro`             | `resources` collection (layout dispatch)    |
| `/about`                       | `src/pages/about.astro`                           | Static content (what the site is, how it is made, who runs it, contact) |
| `/corrections`                 | `src/pages/corrections.astro`                     | Static content (links the GitHub correction issue form) |
| `/privacy`                     | `src/pages/privacy.astro`                         | Static content (what petition signing keeps, who can read it, retention, removal; linked from the footer and the sign form) |
| `/values`                      | `src/pages/values.astro`                          | Static content                              |
| `/credits`                     | `src/pages/credits.astro`                         | Static content                              |
| `/people/brandon-f`            | `src/pages/people/brandon-f.astro`                | Static bio + `claims` collection (published claims this person reviewed) |
| `/404`                         | `src/pages/404.astro`                             | Static content (noindex, GitHub Pages error page) |

The `[...slug]` rest parameter supports nested IDs (e.g., `anthropic/existential-safety-score` maps to `/research/claims/anthropic/existential-safety-score`).

Entities of type `subject` are listed at `/research/subjects/` and have detail pages at `/research/entities/subjects/[slug]`.

`/research/companies` and `/research/products` list only entities with at least one published claim; every entity keeps its detail page at `/research/entities/[...slug]`. As of 2026-10-04 that is no companies (the page shows "No companies have published claims yet.") and one product, Brave Browser.

### URL restructure (2026-05) and redirects

The research subpages were originally at top-level URLs (`/claims`, `/entities`, `/companies`, `/products`, `/subjects`, `/topics`, `/sources`, `/criteria`) and `/faq`. They moved under a `/research/` prefix in May 2026 to make room for the `/resources/` editorial section and to express the "research tool" vs "resources" split in the URL.

Redirects are configured in `astro.config.ts` via Astro's `redirects` map, including dynamic-segment passthroughs for the detail routes:

```ts
redirects: {
  "/faq": "/research",
  "/claims": "/research/claims",
  "/claims/[...slug]": "/research/claims/[...slug]",
  "/entities/[...slug]": "/research/entities/[...slug]",
  "/companies": "/research/companies",
  "/products": "/research/products",
  "/subjects": "/research/subjects",
  "/topics": "/research/topics",
  "/topics/[topic]": "/research/topics/[topic]",
  "/sources": "/research/sources",
  "/sources/[...slug]": "/research/sources/[...slug]",
  "/criteria": "/research/criteria",
  "/criteria/[slug]": "/research/criteria/[slug]",
}
```

**Implementation note: meta-refresh, not 301.** Astro emits these as static HTML pages with `<meta http-equiv="refresh" content="0;url=...">`, not as HTTP 301s, because GitHub Pages cannot serve real 301 redirects from a user-controlled config. For alpha and beta this is acceptable; full SEO link-equity consolidation would require fronting the site with a CDN that supports edge redirects (e.g., Cloudflare). All redirects are preserved permanently regardless.

Sitemap `serialize()` rules and `src/lib/seo.ts` `ALPHA_DETAIL_PATTERNS` are anchored to the new `/research/*` prefixes; they were updated in lockstep with the page move so the sitemap priorities and alpha-noindex behavior stayed correct.

### `/resources/` section: layout dispatch

The detail route at `/resources/[...slug]` reads the entry's `layout` discriminator and dispatches to one of four renderings inside the shared `ResourcePage.astro` shell:

| `layout`  | Renders                                                                          | Used by             |
|-----------|----------------------------------------------------------------------------------|---------------------|
| `article` | Plain Markdown body (with optional embedded components like `Lightbox`)          | `ai-safety.md`      |
| `matrix`  | `<ResponsibleAIMatrix>` reading `data` (products, dimensions, cells, footnotes)  | `responsible-ai.md` |
| `list`    | `<CuratedListIndex>` reading the `listItems` named by `data.list`: published items grouped by company (dev server also shows researched ones), each row with its answer label from the item's `answers`; search and device filter; a "Not covered yet" line naming the items not shown (read from the files, since the production loader drops them); ItemList JSON-LD. Item pages at `<page>/<slug>/` open with the answer lines, the `?device=` ones marked | `turn-off-ai.md`    |
| `tool`    | `<ShouldIDecisionTree>` (vanilla JS, module-scoped script)                       | `should-i.md`       |

Each layout still accepts a Markdown body slot for prose intro/outro. The layout-specific `data` payload lives in frontmatter as a typed-but-unvalidated `unknown`; per-layout components do their own runtime shape checks.

### `ResourcePage.astro` and the wallpaper / grain layer pattern

`src/layouts/ResourcePage.astro` wraps `Base.astro` and adds three decorative layers behind the content:

1. **Wallpaper** (`<Wallpaper variant={frontmatter.wallpaper}>`) -- a fixed-position, low-opacity SVG or PNG anchored bottom-right, with a CSS `mask-image` linear-gradient mask so it fades into the page background. Variants: `default`, `ai-safety`, `responsible-ai`, `none`.
2. **Paper grain** (`<PaperGrain>`) -- an inline SVG data-URI noise overlay using `mix-blend-mode` for subtle paper texture.
3. **Hero block** -- large display heading + optional subhead, sized via `--font-heading` and existing site tokens.

Both decorative layers honor `prefers-reduced-motion` and the site's `[data-motion="reduce"]` attribute (driven by `A11yControl.astro`). Styles are scoped under `.resources-page` in `src/styles/resources.css`, imported only by `ResourcePage.astro` and the hub.

**Theme-aware SVG inversion.** The SVG wallpapers are authored on a light background. Under `[data-theme="dark"]` they have `filter: invert(1)` applied via CSS so the linework reads correctly. The PNG wallpaper (`responsible-ai`) ships as-is; if dark-theme contrast is poor, the pattern is to add a `responsible-ai-dark.png` companion and switch via the same theme attribute.

Wallpaper assets and provenance live in `public/resources/wallpapers/` (see `CREDITS.md` in that directory).

### Homepage

`src/pages/index.astro` renders with `<Base chrome="minimal" layout="bare">`, so the site-wide nav from `Base.astro` is not drawn and the page supplies its own hamburger. Top to bottom:

1. **Hero** -- the "Dangerous Robot" wordmark as a masthead, the tagline ("A guide to AI's dangers, and what you can do about it."), and the two-sentence headline "The algorithm got your attention. The robot wants the wheel.", one sentence per line
2. **Spotlight** -- the newest entry with `featured: true` ("Feature on homepage" in the admin) across writing, petitions and resources, picked by `getSpotlight` in `src/lib/spotlight.ts`: a label (Writing, Petition or Resource), the title, and the entry's `description`. A petition quotes its `petition_statement` instead, when it has one, and adds a signature count chip and an "Add your signature" link to its `#sign`. Nothing featured: the band shows `ACT_SPOTLIGHT` from the same file, which links `/act/` and has a button to `/petitions/`.
3. **Where to start** -- a visible `<nav>` list of deep links, each with a label and a one-line note. An entry the spotlight already links is left out, so the list has four links while Act holds the spotlight and six when a featured entry takes it. The skip link ("Skip to where to start") targets it.
4. **The two dangers** -- a heading line from the thesis, then two columns ("The familiar kind", "The second kind"), each with a quote and a short line. One published claim card sits at the base of each column.
5. **Trust** -- closing lines from the thesis, the north star as the closing quote, and a link to the full statement at `/writing/why-dangerous-robot-exists`.

**The `menu` array.** One array in the frontmatter drives both the visible "Where to start" list (`label` + `note`) and the hamburger dropdown (`short`). Destinations are fixed: `/act`, `/petitions`, `/resources/ai-safety`, `/resources/responsible-ai`, `/values`, `/resources`. Research, Turn off AI and Should I use AI are left out until they are reworked (`docs/decisions.md`, 2026-10-05). Labels and notes are editorial. Each `short` label comes from `navLabel(href)` in `src/lib/nav.ts`; an entry sets its own `short` only when `nav.ts` does not list its `href`. The build fails if an entry sets `short` for an `href` that `nav.ts` lists, or if neither supplies one.

**The two placed claim cards.** Each column picks a published claim in this order: claims tagged `home-familiar` or `home-second` (by id), then the default in `PREFERRED_EXHIBITS` (`subjects/generative-ai/using-generative-ai-harms-cognitive-ability` and `subjects/ai-model-producers/ai-producers-existential-score`), then the next unused claim tagged `highlight` (subject claims first, then by id). Tagging a FALSE or MIXED claim for one column lets the homepage show that checking can come out either way. With no candidate the column renders without a card. Claim titles are bolded with entity names and criteria vocabulary, which is why the page loads the `entities` and `criteria` collections alongside published `claims`.

The thesis text on the page is in the `dangers` array and the markup; it is excerpted, not loaded from the first post. The page also emits a `WebSite` JSON-LD block.

### Writing and the admin

`/writing` lists posts newest first; `/writing/[...slug]` renders one post with a byline ("Written by {author}", or "Written by {author}, with AI assistance" when the post's `ai_assisted` flag is on; publish date; optional updated date). Both read posts through `getPosts()` in `src/lib/writing.ts`, which keeps drafts in dev (shown with a "Draft" tag) and drops them from production builds. `/writing/rss.xml` uses `@astrojs/rss` and never includes drafts, even in dev. `Base.astro` advertises the feed with a `<link rel="alternate" type="application/rss+xml">` in `<head>` on every page.

**Sveltia CMS admin.** `/admin` is not an Astro route: it is two static files in `public/admin/`. `index.html` loads Sveltia CMS from unpkg (marked `noindex`), and `config.yml` defines three collections mirroring the Zod schemas: `writing` (media in `public/images/writing`), `actions` (labelled Petitions; same media folder) and `resources`, which lists only `layout: article` entries (media in `public/images/resources`); the matrix, list and tool entries are edited by hand. `robots.txt` disallows `/admin/`.

- **Local-repository workflow (works now).** With the dev server running, open `http://localhost:4321/admin/index.html` in Chrome (the bare `/admin/` path 404s under Astro dev), choose "Work with Local Repository", and pick the repo root. Edits are written to `src/content/writing/` or `src/content/resources/` (images under `public/images/`) on disk; nothing is committed.
- **Production login (not set up).** The `github` backend needs the sveltia-cms-auth OAuth worker deployed on Cloudflare Workers and `backend.base_url` set in `config.yml`.

Step-by-step authoring instructions, by CMS or by hand, are in [`docs/runbook.md`](../runbook.md) "Writing posts".

### Watch page data

`/watch` (`src/pages/watch.astro`) shows curated YouTube playlists in a full-height two-column layout (Base layout `app`): a resizable left column with a playlist switcher and the selected playlist's video list, and a click-to-load `youtube-nocookie.com` player on the right. At 860px wide and below the columns stack (player first) and the page scrolls. It is not in the nav.

The curated list is `src/content/watch/playlists.yaml` (playlist ID, slug, order, editor description, optional creator and `max_videos`), validated by `curatedFileSchema` in `src/lib/watch/schema.ts`. Everything else comes from the YouTube Data API v3 at build time, through the `watch-youtube` loader in `src/content.config.ts`. No API data is committed, and the loader clears its store on every build, so the live page holds data no older than its last deploy (see [ci-deploy.md](ci-deploy.md#weekly-scheduled-deploy)).

Each `watchPlaylists` entry is one normalized playlist with its videos embedded. Videos that are missing (deleted or private to the owner), private, duplicated, not yet processed, live or upcoming, not embeddable, or lacking a usable title, date or thumbnail are dropped at build and counted. The page adds a formatted date to each video and passes the data to the client as one JSON block.

**Loader modes** (`resolveMode` in `src/lib/watch/env.ts`):

| Mode | When | Data |
|------|------|------|
| `fixture` | `WATCH_DATA=fixture`, even when a key is set | Invented responses in `src/lib/watch/fixtures/api/`, for `src/lib/watch/fixtures/playlists.fixture.yaml`. No network. CI's `check` job and the browser tests use it. |
| `live` | `YOUTUBE_API_KEY` is set | The YouTube Data API |
| `none` | Neither | No data. The page renders one page-level empty state and no switcher, player or list. |

The key is read through Vite's `loadEnv`, limited to `YOUTUBE_API_KEY`, so a key in the root `.env` reaches the loader and no other `.env` value does. A global API failure (quota, a rejected key) falls back to `none` with a warning, and the build still succeeds. A playlist whose videos the API cannot list is shown as failed; one missing from the API's playlist lookup is left out, with a `skipped` line.

**Log lines.** The loader prints playlist IDs and counts only, never API titles or descriptions, so build logs hold no YouTube data:

```text
[watch loader] fetched <playlist ID>: <n> videos (dropped: <k>, not embeddable: <e>)
[watch loader] skipped <playlist ID>: <reason>
[watch loader] mode=<live|fixture|none> playlists=<n> videos=<n>
[watch loader] warning: <call, HTTP status, API reason and message>
```

Under GitHub Actions each warning is also printed as a `::warning title=Watch page::` annotation. `WATCH_EXPECT_KEY=1` (set on the deploy build) adds a warning when no key is set. The loader never sends a `Referer` or `Origin` header.

### Watch page client

Client code is one controller per component in `src/components/watch/client/`. `main.ts` reads the JSON block, calls every controller's `init<Name>(root, bus, playlists)`, and owns the page state: the selected playlist, the video in the player, and whether a video has been loaded. It alone writes the URL (`?list=<slug>&v=<video ID>`, through `history.replaceState`), shows the selected playlist's panel, keeps each playlist's list scroll position, and announces playlist changes. Switching playlists never changes the video in the player.

Controllers talk only through one `EventTarget` bus, with the event names in `WATCH_EVENTS` (`src/lib/watch/contract.ts`):

| Event | Detail | Sent by |
|-------|--------|---------|
| `watch:playlist` | `{slug}` | `switcher.ts` on a menu pick or a "Back to now playing" click; `main.ts` at startup |
| `watch:video` | `{slug, id, play, notice}` | `list.ts` on a row click (`play: true`); `main.ts` for the arrival poster (`play: false`) |
| `watch:play` | `{slug, id}` | `player.ts` when the embed goes in |

| Module | Role |
|--------|------|
| `switcher.ts` | The playlist menu (a disclosure button over a scrim; Escape or a scrim click closes it and returns focus to the trigger), the "N of M" count, and the one-line now-playing status, which scrolls to the current row or switches back to its playlist first |
| `player.ts` | Poster, details and the embed. The embed goes in only once the player frame is at least half on screen (YouTube rule); a pick made further down scrolls the player into view first. Also Show more. |
| `list.ts` | Plays a row in the page on a plain click (rows are YouTube links without JavaScript) and marks the row of the video in the player, from first load |
| `resizer.ts` | Drag handle between the columns (`role="separator"`), 300 to 560px, also by arrow keys |
| `dom.ts` | DOM helpers |

Pure logic (URL state, the list width limits, the now-playing line) lives in `src/lib/watch/` with unit tests. Thumbnails load from `i.ytimg.com` with no referrer; `/privacy` records the `/watch` exception to the site's no-third-party-requests rule and links the YouTube Terms of Service, which the dist check requires.

### How dynamic routes work

Each dynamic route file exports `getStaticPaths()`, which:

1. Fetches the collection with `getCollection("claims")` (or equivalent). The claim route filters it: production builds only `published` and `archived` claims, while the dev server builds every status.
2. Maps each entry to `{ params: { slug: entry.id }, props: { entry } }`.
3. Astro generates one HTML file per entry at build time.

The page component receives the entry via `Astro.props`, calls `render()` to get the Markdown body as a `<Content />` component, and renders the detail template.

### Cross-linking

- The homepage links its two placed claim cards to `/research/claims/{id}` and its "Where to start" menu to `/act`, `/petitions`, two `/resources/*` entries, `/values` and `/resources`. The spotlight links to the featured entry (for a petition, `/petitions/{id}` and that page's `#sign`), or to `/act` and `/petitions` when nothing is featured.
- `/act` links `/petitions`, `/resources/responsible-ai`, `/resources/ai-safety`, the first post and `/values`. `/petitions` links each of the site's own petition pages, and those pages link back to it.
- The homepage's closing section links the first post, `/writing/why-dangerous-robot-exists`.
- Claim detail pages link back to their entity (`/research/entities/{entity}`) and to each source (`/research/sources/{sourceRef}`). The verdict badge links to `/research#methodology`. The reviewer line and the audit trail's "Reviewed {date} by" line show the reviewer's handle, linked to their profile at `/people/{handle}`; an unreviewed claim shows "Unreviewed" and no link.
- Reviewer identity lives in `src/lib/reviewers.ts`. `PEOPLE` lists each person's handle and full name; `REVIEWER_HANDLES` (not exported) maps the raw reviewer value in the audit sidecar, an email, matched trimmed and lowercase, to a handle; `operator()` returns the person who runs the site; `profileHref()` builds the profile link. `resolveReviewer()` gives pages the handle and link, and throws on an unmapped value, so the build fails rather than a reviewed claim showing no one. The raw value never reaches rendered HTML.
- The research index (conflicts of interest) and About name the operator by handle, linked to the profile. Copy about who reviews claims or correction reports (research index, corrections) says a person reviews, without naming one, so it holds when a second reviewer joins. The Values signature keeps the full name and links the profile. The profile page (`src/pages/people/{handle}.astro`) carries the full name, bio, the TreadLightlyAI disclosure, and the published claims that person reviewed, newest first. A photo at `src/assets/people/<handle>.<ext>` (jpg, jpeg, png, webp, avif), found at build time by `profilePhoto()` in `src/lib/people-photos.ts`, shows beside the name as a 160px circle (above it on phones); with no photo, none shows.
- `scripts/check-reviewer-display.ts` (`npm run check:reviewers`, run after a build) checks `dist/`: it fails if `reviewerHandle()` does not resolve a case or space variant of a mapped email, or resolves an empty or unknown one; if `dist/` has no claim pages; if a reviewed claim page lacks the handle or profile link; if an unreviewed claim links a profile; if a person in `PEOPLE` has no profile page; if a reviewed claim page has no `data-claim-status` attribute (set on the page's `<article class="claim-detail">`); if a profile's set of claim links differs from the set of reviewed claim pages whose status is `published`, naming each missing or extra claim path (archived and draft pages still get the other checks but are left out of this comparison, since the profile lists published claims only); or if no published claim page is reviewed (so it cannot pass with nothing to check).
- Entity detail pages query published claims and display those whose `entity` field matches.

## Layout

A single layout -- `src/layouts/Base.astro` -- wraps every page.

### Props

| Prop          | Type     | Default                                                        |
|---------------|----------|----------------------------------------------------------------|
| `title`       | `string` | Required. Rendered as `{title} - Dangerous Robot` in `<title>` |
| `titleIsFull` | `boolean` | `false`; `true` makes `title` the whole `<title>` with no suffix (the homepage only) |
| `socialTitle` | `string` | Overrides `og:title` and `twitter:title`; defaults to the `<title>` text |
| `description` | `string` | Falls back to the site's decided meta description              |
| `layout`      | `'reading' \| 'wide' \| 'bare'` | `'reading'` (narrow column). `'bare'` removes width constraints for bespoke pages such as the homepage |
| `chrome`      | `'standard' \| 'minimal'` | `'standard'` draws the site-wide nav; `'minimal'` leaves navigation to the page (the homepage) |
| `ogImage`     | `string` | `/dr-logo-light-bg.png`; writing posts and petitions with an `image` pass a 1200px JPEG of it (`src/lib/share-image.ts`) |
| `ogImageAlt`  | `string` | `Dangerous Robot logo`; a post image passes its `alt`          |
| `noindex`     | `boolean` | `false`; `true` emits `noindex,nofollow`                       |

### Structure

```
<html>
  <head>       -- charset, viewport, title, description, global styles
  <body>
    <nav>      -- site name, top row, current section's sub-row (standard chrome only)
    <main>     -- <slot /> receives page content
    <footer>   -- maker line (TreadLightlyAI linked) and one row of footer links
```

**Navigation source.** `src/lib/nav.ts` is the one source for the site nav. `SECTIONS` lists the top-row pages (Research, Resources, Act, About; Act holds Writing's place during the beta, see `decisions.md`) with each section's sub-links; Act's sub-link is Petitions; Research's sub-links are Topics, Claims, Companies and Products (Values is not among them). A section marked `primary: false` (Research, for now) keeps its sub-nav on its own pages but is left out of `PRIMARY_SECTIONS`, which `TOP_LINKS` renders; the collapsed (hamburger) menu shows the primary sections plus the current one, so Research pages keep their links on phones. Resources lists AI Safety Index and Responsible AI. `FOOTER_LINKS` holds the footer's one row of links: About, Values, Privacy and CC-BY-4.0 (marked `external`). Credits, GitHub and the version are on the About page ("The project"); `src/lib/version.ts` reads the version from `VERSION.md` for the About page and the beta banner (shown on `/research` pages only). `navLabel(href)` gives the homepage menu its short labels.

### Logo files

All in `public/`, 512x512 PNG:

| File | Look | Use |
|---|---|---|
| `dr-logo.png` | Black on transparent | Nav logo, homepage hero, JSON-LD `logo`; the nav inverts it in dark mode with a CSS filter |
| `dr-logo-light-bg.png` | Black on opaque off-white (`#f8f7f4`) | Default `ogImage`; anywhere transparency renders badly (social cards, email) |
| `dr-logo-inverted.png` | White on transparent | Dark backgrounds |

### Styling approach

- Global styles live in `src/styles/tokens.css` (design tokens, theme variants) and `src/styles/global.css` (resets, base typography, body styles), imported at the top of `Base.astro`.
- Component-scoped styles live in `<style>` blocks in each `.astro` file -- Astro scopes them automatically.
- No CSS framework or preprocessor. Design is dark-theme by default (light theme and contrast variants via `A11yControl`) with serif headings (`Georgia`) and system-ui body text.
- Content is constrained to `max-width: 48rem` with horizontal padding.

## Build Output

```bash
npm run build     # runs `astro build`
```

Produces a `dist/` directory containing static HTML, CSS, JS, and assets. There are no framework islands (no `client:` directives). Client-side behavior comes from vanilla `<script>` blocks in a dozen or so components and pages (`FilterBar`, `FacetBar`, `ShouldIDecisionTree`, `CuratedList`, `A11yControl`, the homepage hamburger menu, and others), which Astro bundles as module-scoped scripts.

The `public/CNAME` file is copied as-is to `dist/CNAME` during the build, which GitHub Pages needs for custom domain routing.

### Other scripts

| Script              | Command                                                   | Purpose                                  |
|---------------------|-----------------------------------------------------------|------------------------------------------|
| `npm run dev`       | `astro dev`                                               | Local dev server                         |
| `npm run preview`   | `astro preview`                                           | Preview the built site                   |
| `npm run lint:md`   | `markdownlint-cli2 'research/**/*.md'`                   | Lint research Markdown files             |
| `npm run check:citations` | `tsx scripts/check-citations.ts`                   | Validate source references in claims     |
| `npm run check:reviewers` | `tsx scripts/check-reviewer-display.ts`            | Check reviewer mentions in `dist/` (handle, profile links) |
| `npm run check:watch` | `tsx scripts/check-watch-page.ts`                       | Check `/watch` in `dist/` and scan `dist/` for API key leaks |
| `npm run check:flyers` | `tsx scripts/check-flyers.ts`                          | After a build: each open petition's flyer PDF in `public/flyers/` exists, is current and is linked; a closed one has no flyer page or link; no orphan flyer files |
| `npm run flyers`    | `tsx scripts/render-flyers.ts --dist <dir>`               | Render the petition flyer PDFs from a built site; run through `inv flyers`, which builds first |
| `npm run test:site` | `tsx --test 'src/lib/**/*.test.ts'`                       | Unit tests                               |
| `npm run test:e2e`  | `playwright test`                                         | `/watch` browser tests and the petition QR decode test |
| `npm run check`     | `check:types + test:site + build + lint:md + check:citations + check:reviewers + check:watch + check:flyers` | Local quality gate (CI's `check` job runs all but check:reviewers) |

### Tests

`/watch` is covered at three levels, all on fixture or synthetic data with no network:

| Layer | Command | What it covers |
|-------|---------|----------------|
| Unit | `npm run test:site` (`node:test`, `src/lib/**/*.test.ts`) | Duration parsing, the API client (paging, batching, retry, error mapping, key redaction, no `Referer` header), normalizing and dropping, mode resolution and log lines, URL state, list width limits and the now-playing line |
| Browser | `npm run test:e2e` (Playwright, Chromium, `tests/e2e/`) | Playlist switcher, video list, resizer, player, layout at each breakpoint, and flows across them, against a fixture build served on its own port (`WATCH_E2E_PORT`, default 4329, not the 4321 that `inv dev` uses). See [ci-deploy.md](ci-deploy.md#watch-page-checks). `tests/e2e/petition-qr.spec.ts` decodes the petition page's QR code (at 1280px and 768px) and the flyer page's with `zxing-wasm` and expects the page URL; it skips when the built page says the petition is closed. |
| Dist | `npm run check:watch` after a build | The built `/watch` page matches its data mode, and no API key reached `dist/` |

`inv check` and the pre-commit hook run the unit tests and the dist check; browser tests run in CI's `e2e` job and on demand. `check:flyers` is not in `inv check` (a pledge edit would block every commit until a new PDF was rendered); it runs in `npm run check`, CI's `check` job and the deploy build, so a stale flyer can be committed but not shipped.

## Deployment

The deploy pipeline is in `.github/workflows/deploy.yml`. It runs on every push to `main`, on manual dispatch, and every Monday at 06:17 UTC, which rebuilds `main` so the YouTube data on `/watch` stays within its 30-day storage limit.

Jobs:

1. **verify** -- Reuses the CI workflow (`ci.yml`) via `workflow_call`, so the CI checks gate every deploy.
2. **build** -- Checkout, setup Node 22, `npm ci`, `npm run build` (with the `YOUTUBE_API_KEY` secret), `npm run check:watch` in deploy context, `npm run check:flyers`, remove `dist/admin`, upload `dist/` as a Pages artifact.
3. **deploy** -- Deploys to the `github-pages` environment via `actions/deploy-pages@v5`.

The same CI workflow (`.github/workflows/ci.yml`) also runs on PRs. See [ci-deploy.md](ci-deploy.md) for details.

### Custom domain

`public/CNAME` contains `dangerousrobot.org`. This file lands in `dist/` at build time, telling GitHub Pages to serve the site at that domain.

## Configuration

`astro.config.ts` declares:

- `site: "https://dangerousrobot.org"` -- used by Astro for canonical URLs and sitemap generation.
- `trailingSlash: "always"` -- canonical URL form: page URLs end in a slash (`/about/`), the form GitHub Pages serves, in canonical tags, the sitemap and internal links. Files (`/writing/rss.xml`, images, PDFs) keep their own names.
- `redirects: { ... }` -- the old-URL-to-`/research/*` map described under "URL restructure" above.
- `integrations: [sitemap({ ... })]` -- per-section `serialize()` priorities and a `filter` that defers to `src/lib/seo.ts` for alpha-noindex paths.

No adapter is configured -- output defaults to `static`.
