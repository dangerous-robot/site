import { getCollection, render, type CollectionEntry } from 'astro:content';
import { parseMarkdownFrontmatter } from './frontmatter';
import { RESERVED_SLUGS, answerDevices, groupByCompany, unknownDeviceErrors, type AnswerLine, type DeviceId } from './curatedList';
import type { ListData } from './listSchema';

export interface ListItem {
  entry: CollectionEntry<'listItems'>;
  slug: string;
  company: string;
  order: number;
  answers: AnswerLine[];
  devices: DeviceId[];
  /** The body's `###` headings with the ids Astro gives them, in page order. */
  headings: { text: string; slug: string }[];
  Content: Awaited<ReturnType<typeof render>>['Content'];
}

const cache = new Map<string, Promise<ListItem[]>>();

/**
 * A list's items in index order (by company, then `order`). Production shows
 * published items only, and may show none; the dev server also shows
 * researched items so the operator can review one before approving it.
 */
export function loadList(listData: Pick<ListData, 'list' | 'devices'>): Promise<ListItem[]> {
  // The dev server must show an edited item at once, so only the build caches.
  if (import.meta.env.DEV) return load(listData);
  let p = cache.get(listData.list);
  if (!p) {
    p = load(listData);
    cache.set(listData.list, p);
  }
  return p;
}

const shownStates = () => (import.meta.env.DEV ? ['published', 'researched'] : ['published']);

async function load({ list, devices }: Pick<ListData, 'list' | 'devices'>): Promise<ListItem[]> {
  const pageDevices = devices.map((d) => d.id);
  const entries = await getCollection('listItems', (e) =>
    e.id.startsWith(`${list}/items/`) && shownStates().includes(e.data.state));
  const errors: string[] = [];
  const items = await Promise.all(entries.map(async (entry): Promise<ListItem> => {
    const slug = entry.id.split('/').pop()!;
    if (RESERVED_SLUGS.includes(slug)) errors.push(`${list}: item slug "${slug}" is reserved`);
    errors.push(...unknownDeviceErrors(`${list}/${slug}`, entry.data.answers, pageDevices));
    const { Content, headings } = await render(entry);
    return {
      entry,
      slug,
      company: entry.data.company,
      order: entry.data.order,
      answers: entry.data.answers,
      devices: answerDevices(entry.data.answers),
      headings: headings.filter((h) => h.depth === 3).map((h) => ({ text: h.text, slug: h.slug })),
      Content,
    };
  }));
  if (errors.length) throw new Error(`curated list "${list}":\n  ${errors.join('\n  ')}`);
  return groupByCompany(items).flatMap((g) => g.items);
}

// Vite resolves this glob from this file at build time, so the result does
// not depend on the working directory.
const itemFiles = import.meta.glob<string>('../content/lists/*/items/*.md', { query: '?raw', import: 'default', eager: true });

/**
 * Titles of the items the index does not show, in index order, for the "Not
 * covered yet" line. Read straight from the files: the production loader
 * drops unpublished entries so their images never reach `dist/`, and only
 * the titles are needed here. The collection schema checks these files in
 * dev, so a file with no title is skipped rather than named "undefined".
 */
export function notCoveredTitles(list: string): string[] {
  const prefix = `../content/lists/${list}/items/`;
  const shown = shownStates();
  const items = Object.entries(itemFiles)
    .filter(([path]) => path.startsWith(prefix))
    .map(([, text]) => parseMarkdownFrontmatter(text).data)
    .filter((d) => typeof d.title === 'string' && !shown.includes(String(d.state)))
    .map((d) => ({ title: d.title as string, company: String(d.company), order: Number(d.order) }));
  return groupByCompany(items).flatMap((g) => g.items.map((i) => i.title));
}
