// Checks the built site, so run after `astro build`. Every published curated
// list item has its own page and share card; no other item has either, and
// the dev-only "Not published" label never ships. A list may have no
// published item; its index then lists every item as not covered yet.
import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs';
import { basename, join } from 'node:path';
import { parseMarkdownFrontmatter } from '../src/lib/frontmatter';
import { RESERVED_SLUGS, notCoveredLineTitles } from '../src/lib/curatedList';

const LISTS = 'src/content/lists';
// Override only to run the check against a scratch copy of the build.
const DIST = process.env.LIST_PAGES_CHECK_DIST ?? 'dist';
const DEV_LABEL = 'Not published: dev preview only';

const errors: string[] = [];
let pages = 0;
let held = 0;

for (const list of existsSync(LISTS) ? readdirSync(LISTS) : []) {
  const listFile = join(LISTS, list, 'list.md');
  const itemsDir = join(LISTS, list, 'items');
  if (!existsSync(listFile) || !existsSync(itemsDir)) continue;
  // `page: src/content/resources/<page>.md` names the resource page the list feeds.
  const page = basename(String(parseMarkdownFrontmatter(readFileSync(listFile, 'utf8')).data.page ?? ''), '.md');
  if (!page) {
    errors.push(`${listFile}: no page`);
    continue;
  }
  if (!existsSync(join(DIST, 'og', 'resources', page, 'index.png'))) errors.push(`${list}: index share card missing`);
  const index = join(DIST, 'resources', page, 'index.html');
  const hasIndex = existsSync(index);
  if (!hasIndex) errors.push(`${list}: index page ${index} missing`);
  const notCovered = hasIndex ? notCoveredLineTitles(/<p class="not-covered"[^>]*>([\s\S]*?)<\/p>/.exec(readFileSync(index, 'utf8'))?.[1] ?? '') : [];
  for (const file of readdirSync(itemsDir).filter((f) => f.endsWith('.md'))) {
    const slug = basename(file, '.md');
    const { data } = parseMarkdownFrontmatter(readFileSync(join(itemsDir, file), 'utf8'));
    if (RESERVED_SLUGS.includes(slug)) errors.push(`${list}/${file}: slug "${slug}" is reserved`);
    const html = join(DIST, 'resources', page, slug, 'index.html');
    const card = join(DIST, 'og', 'resources', page, `${slug}.png`);
    if (data.state === 'published') {
      pages++;
      if (!existsSync(html)) errors.push(`${list}/${file}: published, but ${html} is missing`);
      if (!existsSync(card)) errors.push(`${list}/${file}: published, but ${card} is missing`);
    } else {
      held++;
      for (const f of [html, card]) if (existsSync(f)) errors.push(`${list}/${file} is ${data.state}, but ${f} was built`);
      if (hasIndex && !notCovered.includes(String(data.title))) errors.push(`${list}/${file} is ${data.state}, but the index's "Not covered yet" line does not name it`);
    }
  }
}

function* htmlFiles(dir: string): Generator<string> {
  for (const name of readdirSync(dir)) {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) yield* htmlFiles(p);
    else if (name.endsWith('.html')) yield p;
  }
}
let scanned = 0;
if (existsSync(DIST)) {
  for (const f of htmlFiles(DIST)) {
    scanned++;
    if (readFileSync(f, 'utf8').includes(DEV_LABEL)) errors.push(`${f} shows the dev-only label "${DEV_LABEL}"`);
  }
}
if (scanned === 0) errors.push(`no HTML under ${DIST}: build first`);

if (errors.length) {
  console.error(`check-list-pages: ${errors.length} problem(s)`);
  for (const e of errors) console.error(`  ${e}`);
  process.exit(1);
}
console.log(`check-list-pages: ${pages} item page(s) and cards built, ${held} held item(s) absent, ${scanned} HTML files free of the dev label`);
