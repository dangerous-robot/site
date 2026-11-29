import { defineCollection, type SchemaContext } from 'astro:content';
import { z } from 'astro/zod';
import { glob, file, type Loader } from 'astro/loaders';
import yaml from 'js-yaml';
import { parseMarkdownFrontmatter } from './lib/frontmatter';
import fs from 'node:fs/promises';
import nodePath from 'node:path';
import { pathToFileURL } from 'node:url';
import { loadEnv } from 'vite';
import { VERDICT_ORDER } from './lib/verdict';
import { httpUrl } from './lib/httpUrl';
import { ANSWERS, DEVICE_IDS, answerErrors } from './lib/curatedList';
import { CURATED_PATHS, createWatchClient, resolveMode } from './lib/watch/env';
import { createConsoleLog, loadWatchData } from './lib/watch/load';
import { curatedFileSchema, watchPlaylistSchema } from './lib/watch/schema';


const sources = defineCollection({
  loader: glob({ pattern: '**/*.md', base: 'research/sources' }),
  schema: z.object({
    url: httpUrl,
    archived_url: httpUrl.optional(),
    title: z.string(),
    publisher: z.string(),
    published_date: z.coerce.date().optional(),
    accessed_date: z.coerce.date(),
    kind: z.enum([
      'report',
      'article',
      'documentation',
      'dataset',
      'blog',
      'video',
      'index',
      'paper',
    ]),
    source_type: z.enum(['primary', 'secondary', 'tertiary']).optional(),
    independence: z.enum(['first-party', 'independent', 'unknown']).optional(),
    summary: z.string().max(200),
    key_quotes: z.array(z.string()).optional(),
  }),
});

const auditSchema = z.object({
  schema_version: z.number(),
  pipeline_run: z.object({
    ran_at: z.coerce.date(),
    model: z.string(),
    agents: z.array(z.string()),
    // The claim run that wrote this sidecar (one per `dr draft`).
    run_id: z.string().optional(),
    // The level fit's note when it lowered the analyst's verification level.
    level_clamp: z.string().optional(),
    // A rerun's consulted source ids that no file holds, so its agents never
    // read them. Only a rerun writes it.
    sources_not_sent: z.array(z.string()).optional(),
  }),
  // Per-agent model lineage. Optional during the v1 transition: existing sidecars
  // written before this field landed validate without it; new sidecars always carry it.
  models_used: z.record(z.string(), z.string()).optional(),
  // The research trace. Loose: the pipeline owns its fields; the review
  // packet reads `rejected` (the scorer's dropped candidates).
  research: z.object({
    rejected: z.array(z.object({
      url: z.string(),
      title: z.string().optional(),
      score: z.number().nullable().optional(),
      reason: z.string(),
    }).loose()).optional(),
  }).loose().nullable().optional(),
  sources_consulted: z.array(z.object({
    id: z.string(),
    url: httpUrl,
    title: z.string(),
    ingested: z.boolean(),
    // False when the run gave the source no file under research/sources/ (the
    // claim does not list it). Sidecars written before the field have none.
    written: z.boolean().optional(),
    acquisition: z.object({
      stage: z.enum(['research', 'ingest']),
      origin: z.enum(['brave', 'tavily', 'arxiv', 's2', 'openalex', 'edgar']).optional(),
      recovered_via: z.enum(['archive_org']).optional(),
      outcome: z.enum(['matched', 'recovered']).optional(),
      query: z.string().optional(),
      paper_id: z.string().optional(),
      filing_accession: z.string().optional(),
    }).optional(),
    archive: z.object({
      status: z.enum(['found', 'failed', 'not-attempted']),
      error: z.string().optional(),
    }).optional(),
    // Each key quote's check against the fetched page: `found` is null for a
    // cached source (`checked_against: not-rechecked`); `passage` is the page
    // text around a found quote, `reason` why one was not found.
    quotes: z.array(z.object({
      text: z.string(),
      found: z.boolean().nullable(),
      checked_against: z.string(),
      passage: z.string().nullable().optional(),
      reason: z.string().optional(),
    }).loose()).optional(),
    // Ids of the other consulted sources on the same canonical host or from
    // the same newswire origin.
    shared_with: z.array(z.string()).optional(),
    // A recheck's re-check of a cached source older than the claim's cadence:
    // whether the page was fetched again, when, the archive link's check
    // (ok, bad, unverified, none or skipped) and why a fetch failed.
    recheck: z.object({
      refetched: z.boolean(),
      checked_at: z.string().optional(),
      archive: z.string().optional(),
      reason: z.string().nullable().optional(),
    }).loose().optional(),
  })),
  // The planner's sub-questions. `kind` and `snippet_only` are optional so
  // sidecars written before they existed still validate.
  sub_questions: z.array(z.object({
    id: z.string(),
    question: z.string(),
    rationale: z.string(),
    kind: z.enum(['coverage', 'counter-evidence']).optional(),
    queries: z.array(z.string()),
    // Source ids whose fetched text confirmed the scorer's tag.
    citations: z.array(z.string()),
    // Source ids the scorer tagged whose text never mentions the sub-question's terms.
    snippet_only: z.array(z.string()).optional(),
  })).optional(),
  audit: z.object({
    analyst_verdict: z.string(),
    auditor_verdict: z.string(),
    analyst_confidence: z.string(),
    auditor_confidence: z.string(),
    verdict_agrees: z.boolean(),
    confidence_agrees: z.boolean(),
    needs_review: z.boolean(),
    auditor_reasoning: z.string().optional(),
    evidence_gaps: z.array(z.string()).optional(),
    needs_review_reasons: z.array(z.string()).optional(),
    // The settled verdict. Absent on a sidecar written before the tie-breaker
    // existed, where analyst_verdict is the pipeline's; null when a
    // disagreement was never settled.
    pipeline_verdict: z.string().nullable().optional(),
    pipeline_confidence: z.string().nullable().optional(),
    rule_applied: z.string().nullable().optional(),
    // Present only when the analyst and the Evaluator disagreed.
    tiebreaker_verdict: z.string().optional(),
    tiebreaker_confidence: z.string().optional(),
    tiebreaker_reasoning: z.string().optional(),
  }).nullable(),
  // A refreshed published claim awaiting re-approval: the published state
  // it replaced. Loose: the review packet reads it, the site does not.
  refresh: z.object({
    refreshed_at: z.coerce.date().optional(),
    previous: z.object({}).loose().optional(),
    dropped_sources: z.array(z.string()).optional(),
  }).loose().optional(),
  human_review: z.object({
    reviewed_at: z.coerce.date().nullable(),
    reviewer: z.string().nullable(),
    notes: z.string().nullable(),
    pr_url: httpUrl.nullable(),
    // Set at approval when the reviewer's verdict differs from the analyst's.
    verdict_override: z.object({
      from: z.enum(VERDICT_ORDER),
      to: z.enum(VERDICT_ORDER),
    }).nullable().optional(),
  }),
  // The analyst's own output as written, kept beside the claim. Loose: the
  // pipeline owns its fields and the site reads none of them.
  analyst_record: z.object({
    uncited_by_title: z.array(z.string()).optional(),
  }).loose().optional(),
  // The rewriter's record when the tie-breaker moved the verdict: the verdict
  // the narrative was rewritten for and the text it replaced. Loose: the
  // pipeline owns its fields and the site reads none of them.
  rewrite: z.object({
    schema_version: z.number().optional(),
    trigger: z.string().optional(),
    verdict: z.string().optional(),
  }).loose().optional(),
  // Ranked restatement candidates for a weak or tie-broken verdict, until the
  // claim is approved or archived (kept while a pick awaits its run). Loose so one off-list value from a model
  // (a frame, say) cannot fail the site build.
  restatement: z.object({
    schema_version: z.number().optional(),
    trigger: z.string().optional(),
    why_unverified: z.string().optional(),
    candidates: z.array(z.object({
      rank: z.number(),
      text: z.string(),
    }).loose()).optional(),
    picked: z.number().nullable().optional(),
  }).loose().optional(),
  // The ref of the claim this one restates (dr draft --restates).
  restates: z.string().optional(),
  // Pending drafts' sidecars, and a live sidecar between a promotion's two
  // moves: the operator text on both claims at seed time, which promotion's
  // merge compares and updates. Removed from the live sidecar after the
  // claim move (an approval removes one a stop left).
  seeded_live: z.object({}).loose().optional(),
});


/** Recursively collect all .md files under a directory (Node 18+ compatible). */
async function walkMdFiles(dir: string, base: string = dir): Promise<string[]> {
  const results: string[] = [];
  const entries = await fs.readdir(dir, { withFileTypes: true });
  for (const entry of entries) {
    const fullPath = nodePath.join(dir, entry.name);
    if (entry.isDirectory()) {
      results.push(...await walkMdFiles(fullPath, base));
    } else if (entry.isFile() && entry.name.endsWith('.md')) {
      results.push(nodePath.relative(base, fullPath));
    }
  }
  return results;
}

const claims = defineCollection({
  loader: {
    name: 'claims-with-audit',
    load: async ({ store, parseData, generateDigest, renderMarkdown, watcher }) => {
      store.clear();

      const claimsBase = nodePath.resolve('research/claims');

      watcher?.add(claimsBase);
      const mdFiles = await walkMdFiles(claimsBase);

      for (const relPath of mdFiles) {
        const absPath = nodePath.join(claimsBase, relPath);

        // id: relative path without .md extension, e.g. "ecosia/renewable-energy-hosting"
        const id = relPath.replace(/\.md$/, '').replace(/\\/g, '/');

        const content = await fs.readFile(absPath, 'utf-8');
        const { data: frontmatter, body } = parseMarkdownFrontmatter(content);

        // Attempt to read paired sidecar
        const auditPath = absPath.replace(/\.md$/, '.audit.yaml');
        let parsedAudit: z.infer<typeof auditSchema> | undefined;

        try {
          const auditContent = await fs.readFile(auditPath, 'utf-8');
          parsedAudit = yaml.load(auditContent) as z.infer<typeof auditSchema>;
        } catch (err: unknown) {
          if ((err as NodeJS.ErrnoException).code === 'ENOENT') {
            // No sidecar — expected for existing claims
            parsedAudit = undefined;
          } else {
            console.warn(`[claims loader] malformed sidecar: ${auditPath} — ${(err as Error).message}`);
            parsedAudit = undefined;
          }
        }

        const mergedData = {
          ...frontmatter,
          ...(parsedAudit !== undefined ? { audit: parsedAudit } : {}),
        };

        const parsed = await parseData({ id, data: mergedData });
        const digest = generateDigest(content + (parsedAudit ? JSON.stringify(parsedAudit) : ''));
        // The file URL lets the research Markdown plugin recognize this as research content.
        const rendered = await renderMarkdown(body, { fileURL: pathToFileURL(absPath) });

        store.set({ id, data: parsed, body, filePath: nodePath.join('research/claims', relPath), digest, rendered });
      }
    },
  },
  schema: z.object({
    title: z.string(),
    statement: z.string().optional(),
    entity: z.string(),
    topics: z.array(z.enum([
      'ai-safety',
      'environmental-impact',
      'product-comparison',
      'consumer-guide',
      'ai-literacy',
      'data-privacy',
      'industry-analysis',
      'regulation-policy',
    ])).min(1).max(3),
    // Operational definitions for each verdict live in docs/architecture/glossary.md.
    verdict: z.enum(VERDICT_ORDER),
    confidence: z.enum(['high', 'medium', 'low']),
    // Source-pool diversity signal. Set by the analyst from `independence` + `kind`
    // on the claim's sources. See docs/architecture/source-quality.md.
    verification_level: z.enum([
      'claimed',
      'self-reported',
      'partially-verified',
      'independently-verified',
      'multiply-verified',
    ]).optional(),
    // One-sentence explanation when the confidence cap fires. Required reading
    // when `verification_level` is `claimed` or `self-reported`. See architecture doc.
    cap_rationale: z.string().max(400).optional(),
    // Per-claim overrides of source-level fields, used when a source classified
    // `independent` is actually restating a primary disclosure for this claim.
    // See docs/architecture/source-quality.md § Source overrides on claims.
    source_overrides: z.array(z.object({
      source: z.string(),
      independence: z.enum(['first-party', 'independent', 'unknown']).optional(),
      reason: z.string(),
    })).optional(),
    // One-sentence reader-facing takeaway rendered under the verdict badge on the
    // claim page. Optional during v1; the analyst pipeline doesn't yet generate it,
    // so operators add it by hand during review. Capped to keep it scannable.
    takeaway: z.string().max(200).optional(),
    // Short title for <title> tags (≤42 chars, leaving room for " - Dangerous Robot").
    // Falls back to `title` when absent. Useful when the research label exceeds SERP limits.
    seo_title: z.string().max(42).optional(),
    criteria_slug: z.string().optional(),
    status: z.enum(['draft', 'published', 'archived']).default('draft'),
    // Pipeline phase advanced by the Orchestrator while a claim is in
    // progress; absent on terminal states. See docs/plans/claim-lifecycle-states.md.
    phase: z.enum(['researching', 'ingesting', 'analyzing', 'evaluating']).optional(),
    as_of: z.coerce.date(),
    sources: z.array(z.string()),
    recheck_cadence_days: z.number().default(60),
    next_recheck_due: z.coerce.date().optional(),
    // Free-form operator-set tags. Behavioral tags are documented in AGENTS.md.
    tags: z.array(z.string()).default([]),
    audit: auditSchema.optional(),
    // Public correction notes, newest first by convention. A correction keeps the
    // verdict it replaced visible, so readers can see what changed.
    corrections: z.array(z.object({
      date: z.coerce.date(),
      summary: z.string(),
      previous_verdict: z.enum(VERDICT_ORDER),
    })).optional(),
  }),
});

const entities = defineCollection({
  loader: glob({ pattern: '**/*.md', base: 'research/entities' }),
  schema: z.object({
    name: z.string(),
    type: z.enum(['company', 'product', 'subject']),
    website: httpUrl.optional(),
    legal_name: z.string().min(1).optional(),
    verification_status: z.enum([
      'verified',
      'unverified-startup',
      'unverified-other',
    ]).optional(),
    aliases: z.array(z.string()).optional(),
    description: z.string(),
    founded: z.number().int().min(1800).max(new Date().getFullYear()).optional(),
    parent_company: z.string().regex(/^companies\/[a-z0-9-]+$/, {
      message: 'parent_company must be a slug ref of the form "companies/<slug>"',
    }).optional(),
    search_hints: z.object({
      include: z.array(z.string()).optional(),
      exclude: z.array(z.string()).optional(),
    }).optional(),
    sec_cik: z.string().regex(/^\d{10}$/, { message: 'sec_cik must be a 10-digit CIK' }).optional(),
  }),
});

const criteria = defineCollection({
  loader: file('research/templates.yaml', {
    parser: (text) => {
      const data = yaml.load(text) as { templates: Record<string, unknown>[] };
      return data.templates;
    },
  }),
  schema: z.object({
    slug: z.string(),
    text: z.string(),
    entity_type: z.enum(['company', 'product', 'subject']),
    topics: z.array(z.enum([
      'ai-safety',
      'environmental-impact',
      'product-comparison',
      'consumer-guide',
      'ai-literacy',
      'data-privacy',
      'industry-analysis',
      'regulation-policy',
    ])).min(1).max(3),
    core: z.boolean().default(false),
    notes: z.string().optional(),
    grading_rule: z.string().optional(),
    subjects: z.array(z.string().regex(/^subjects\/[a-z0-9-]+$/)).optional(),
    vocabulary: z.record(z.string(), z.array(z.string())).optional(),
    inactive: z.boolean().optional(),
  }).superRefine((data, ctx) => {
    const isSubject = data.entity_type === 'subject';
    const hasSubjects = !!data.subjects && data.subjects.length > 0;
    if (isSubject && !hasSubjects) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ['subjects'],
        message: "subjects: required and non-empty when entity_type === 'subject'",
      });
    }
    if (!isSubject && hasSubjects) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ['subjects'],
        message: "subjects: forbidden when entity_type !== 'subject'",
      });
    }
  }),
});

const resources = defineCollection({
  loader: glob({ pattern: '**/*.md', base: 'src/content/resources' }),
  schema: z.object({
    title: z.string(),
    description: z.string().max(200),
    pubDate: z.coerce.date(),
    layout: z.enum(['article', 'matrix', 'list', 'tool']).default('article'),
    wallpaper: z.enum(['default', 'ai-safety', 'responsible-ai', 'none']).default('default'),
    topics: z.array(z.enum([
      'ai-literacy', 'ai-safety', 'consumer-guide', 'responsible-ai',
    ])).min(1).max(3),
    /** Layout-specific structured payload. Validated per-layout at render time. */
    data: z.unknown().optional(),
    noindex: z.boolean().default(false),
    /** Feature on the homepage; the newest featured entry across writing, petitions and resources is shown. */
    featured: z.boolean().default(false),
    /** External resources to surface with the entry on the hub page. */
    further_reading: z.array(z.object({
      title: z.string(),
      url: httpUrl,
      publisher: z.string().optional(),
      last_checked: z.coerce.date().optional(),
    })).optional(),
  }),
});

/** One image shown under a post's byline, with its credit (see media/candidates/ for the record behind it). */
const postImage = (image: SchemaContext['image']) => z.object({
  src: image(),
  alt: z.string().min(1),
  credit: z.string().min(1),
  /** Black art on white: invert it in the dark theme so it doesn't sit as a bright block. */
  invert_in_dark: z.boolean().default(false),
}).optional();

const writing = defineCollection({
  loader: glob({ pattern: '**/*.md', base: 'src/content/writing' }),
  schema: ({ image }) => z.object({
    title: z.string(),
    description: z.string().max(200),
    pubDate: z.coerce.date(),
    updatedDate: z.coerce.date().optional(),
    author: z.string().default('Brandon Faloona'),
    ai_assisted: z.boolean().default(false),
    draft: z.boolean().default(false),
    tags: z.array(z.string()).default([]),
    /** Feature on the homepage; the newest featured entry across writing, petitions and resources is shown. */
    featured: z.boolean().default(false),
    image: postImage(image),
  }),
});

/** Things a reader can do. Today every action is a petition, served at /petitions/{id}. */
const actions = defineCollection({
  // Flat folder: the route is /petitions/[slug], so an id may not contain a slash.
  loader: glob({ pattern: '*.md', base: 'src/content/actions' }),
  schema: ({ image }) => z.object({
    title: z.string(),
    description: z.string().max(200),
    pubDate: z.coerce.date(),
    updatedDate: z.coerce.date().optional(),
    author: z.string().default('Brandon Faloona'),
    ai_assisted: z.boolean().default(false),
    draft: z.boolean().default(false),
    /** Slug of a petition row in the dr-api Worker; renders a sign block under the text. */
    petition: z.string(),
    /** The text signers put their name to; the sign block sets it large above the count. */
    petition_statement: z.string().optional(),
    /**
     * The day signing stopped. The page then reads as closed whatever the
     * Worker answers, so it never offers a form the Worker would refuse (or,
     * before the petition row is closed, would still accept).
     */
    // A blank key reads as null, which z.coerce.date() would turn into 1970.
    petition_closed: z.preprocess((v) => (v === null || v === '' ? undefined : v), z.coerce.date().optional()),
    /** Feature on the homepage; the newest featured entry across writing, petitions and resources is shown. */
    featured: z.boolean().default(false),
    image: postImage(image),
  }),
});

/**
 * /watch playlists, fetched from the YouTube Data API at build.
 * No API data is committed: the 30-day storage limit is met by rebuilding.
 */
const watchPlaylists = defineCollection({
  loader: {
    name: 'watch-youtube',
    load: async ({ store, parseData, watcher }) => {
      // Always refetch, so a stale local data store never outlives the
      // 30-day limit on API data.
      store.clear();

      // Root .env does not reach process.env inside the loader (checked
      // 2026-10-12), so the key alone is read through Vite. The prefix keeps
      // every other .env value out of this process's reach.
      const env = resolveMode({
        WATCH_DATA: process.env.WATCH_DATA,
        WATCH_EXPECT_KEY: process.env.WATCH_EXPECT_KEY,
        GITHUB_ACTIONS: process.env.GITHUB_ACTIONS,
        YOUTUBE_API_KEY: loadEnv(import.meta.env.MODE, process.cwd(), 'YOUTUBE_API_KEY').YOUTUBE_API_KEY,
      });

      // Keyless builds read the live list too, so a bad edit to it fails
      // every build, not only the deploy that has a key.
      const curatedPath = nodePath.resolve(CURATED_PATHS[env.mode === 'fixture' ? 'fixture' : 'live']);
      watcher?.add(curatedPath);
      const curated = curatedFileSchema.parse(yaml.load(await fs.readFile(curatedPath, 'utf-8'))).playlists;

      const result = await loadWatchData({
        curated,
        client: await createWatchClient(env),
        env,
        log: createConsoleLog(env),
      });
      for (const playlist of result.playlists) {
        const data = await parseData({ id: playlist.slug, data: { ...playlist } });
        store.set({ id: playlist.slug, data });
      }
    },
  },
  schema: watchPlaylistSchema,
});

/**
 * One item of an operator-curated list: src/content/lists/<list>/items/<slug>.md.
 * The list's own file (<list>/list.md, global criteria and research notes) sits
 * outside this glob; the curated-list skill reads it. Only the operator sets
 * `published`, so the build refuses one without an approval date.
 */
const listItemsGlob = glob({ pattern: '*/items/*.md', base: 'src/content/lists' });

/**
 * A production build loads published items only. An entry in the store has
 * its `image()` files emitted into `dist/` whether or not a page renders it,
 * so a held item's screenshot would otherwise go public with the next deploy.
 * Dev keeps every state for the preview. The build and the dev server share
 * the content cache, so after a build a running dev server shows unpublished
 * items again only once it restarts. `npm run check:list-images` guards this.
 */
const listItemsLoader: Loader = {
  name: 'list-items',
  load: async (ctx) => {
    if (import.meta.env.DEV) return listItemsGlob.load(ctx);
    const published = (entry?: { data?: { state?: unknown } }) => entry?.data?.state === 'published';
    const store = new Proxy(ctx.store, {
      get(target, prop, receiver) {
        if (prop === 'set') {
          return (entry: Parameters<typeof target.set>[0]) => (published(entry) ? target.set(entry) : false);
        }
        // Hiding a cached unpublished entry stops the loader re-adding its images unparsed.
        if (prop === 'get') {
          return (key: string) => {
            const entry = target.get(key);
            return published(entry) ? entry : undefined;
          };
        }
        const value = Reflect.get(target, prop, receiver);
        return typeof value === 'function' ? value.bind(target) : value;
      },
    });
    await listItemsGlob.load({ ...ctx, store });
    // Entries cached by a dev server survive the load; drop the unpublished ones.
    for (const [id, entry] of ctx.store.entries()) {
      if (!published(entry)) ctx.store.delete(id);
    }
  },
};

const listItems = defineCollection({
  loader: listItemsLoader,
  schema: ({ image }) => z.object({
    title: z.string().min(1),
    subtitle: z.string().optional(),
    /** The index groups items by company. */
    company: z.string().min(1),
    state: z.enum(['not-researched', 'researched', 'published']),
    order: z.number().int(),
    /** What the answer lines cannot say, such as account limits. Index row, page description, share card. */
    summary: z.string().min(1).optional(),
    /**
     * Per part and device: can the reader turn it off, hide it, or neither.
     * `devices` lists every device where a reader meets the part, in an app
     * or a browser; the device filter leaves the item out on any other. One
     * line at most per part and device (`answerErrors`).
     */
    answers: z.array(z.object({
      part: z.string().min(1).optional(),
      devices: z.array(z.enum(DEVICE_IDS)).min(1),
      answer: z.enum(ANSWERS),
      note: z.string().min(1),
    })).default([]),
    criteria: z.array(z.string().min(1)).default([]),
    images: z.array(z.object({
      src: image(),
      alt: z.string().min(1),
      credit: z.string().min(1),
      caption: z.string().optional(),
    })).default([]),
    sources: z.array(z.object({
      url: httpUrl,
      title: z.string().min(1),
      quote: z.string().min(1),
      accessed: z.coerce.date(),
      /** The page's own published or updated date, when it shows one. */
      date: z.coerce.date().optional(),
    })).default([]),
    evaluation: z.array(z.object({
      criterion: z.string().min(1),
      result: z.enum(['pass', 'fail', 'unsure']),
      note: z.string().min(1),
    })).default([]),
    checked: z.coerce.date().optional(),
    approved: z.coerce.date().optional(),
  }).superRefine((d, ctx) => {
    const need = (ok: boolean, path: string, message: string) => {
      if (!ok) ctx.addIssue({ code: z.ZodIssueCode.custom, path: [path], message });
    };
    if (d.state !== 'not-researched') {
      need(!!d.checked, 'checked', `${d.state} needs a checked date`);
      need(d.evaluation.length > 0, 'evaluation', `${d.state} needs an evaluation`);
      need(!!d.summary, 'summary', `${d.state} needs a summary`);
      need(d.answers.length > 0, 'answers', `${d.state} needs answers`);
    }
    for (const message of answerErrors('answers', d.answers)) need(false, 'answers', message);
    if (d.state === 'published') {
      need(!!d.approved, 'approved', 'published needs the operator\'s approval date');
      need(d.sources.length > 0, 'sources', 'published needs at least one source');
    } else {
      need(!d.approved, 'approved', 'only a published item carries an approval date');
    }
  }),
});

export const collections = { sources, claims, entities, criteria, resources, writing, actions, watchPlaylists, listItems };
