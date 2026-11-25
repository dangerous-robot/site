// Checks the built site, so run after `astro build`. A curated list item that
// is not published must have no image in dist/: an image there is public at
// the next deploy, whether or not a page links it. Published items' images
// must be there, which shows the check can see list images at all.
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { basename, extname, join } from 'node:path';
import { parseMarkdownFrontmatter } from '../src/lib/frontmatter';

const LISTS = 'src/content/lists';
// Override only to run the check against a scratch copy of the build.
const DIST = process.env.LIST_IMAGES_CHECK_DIST ?? 'dist';
const ASSETS = join(DIST, '_astro');

const built = existsSync(ASSETS) ? readdirSync(ASSETS) : [];
// Astro names an emitted image <stem>.<hash>[_<variant>].<ext>.
const emitted = (stem: string) => built.filter((f) => f.startsWith(`${stem}.`));

const errors: string[] = [];
let held = 0;
let shipped = 0;

for (const list of existsSync(LISTS) ? readdirSync(LISTS) : []) {
  const itemsDir = join(LISTS, list, 'items');
  if (!existsSync(itemsDir)) continue;
  for (const file of readdirSync(itemsDir).filter((f) => f.endsWith('.md'))) {
    const { data } = parseMarkdownFrontmatter(readFileSync(join(itemsDir, file), 'utf8'));
    const images = Array.isArray(data.images) ? data.images : [];
    for (const img of images) {
      const src = (img as { src?: unknown }).src;
      if (typeof src !== 'string') continue;
      const stem = basename(src, extname(src));
      const found = emitted(stem);
      if (data.state === 'published') {
        shipped++;
        if (found.length === 0) errors.push(`${list}/${file}: published image ${src} is missing from ${ASSETS}`);
      } else {
        held++;
        for (const f of found) errors.push(`${list}/${file} is ${data.state}, but its image ships as ${join(ASSETS, f)}`);
      }
    }
  }
}

if (errors.length) {
  console.error(`check-list-images: ${errors.length} problem(s)`);
  for (const e of errors) console.error(`  ${e}`);
  process.exit(1);
}
console.log(`check-list-images: ${shipped} published image(s) built, ${held} held image(s) absent`);
