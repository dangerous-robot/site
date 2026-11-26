import { getCollection, render, type CollectionEntry } from 'astro:content';
import { RESERVED_SLUGS, groupByCompany, itemDevices, sameHeading, stepGroupErrors, type DeviceId } from './curatedList';

export interface ListItem {
  entry: CollectionEntry<'listItems'>;
  slug: string;
  company: string;
  order: number;
  devices: DeviceId[];
  /** The body's `###` headings with the ids Astro gives them. */
  headings: { text: string; slug: string; devices: DeviceId[] }[];
  Content: Awaited<ReturnType<typeof render>>['Content'];
}

const cache = new Map<string, Promise<ListItem[]>>();

/**
 * A list's items in index order (by company, then `order`). Production shows
 * published items only; the dev server also shows researched items so the
 * operator can review one before approving it. Throws on a broken item, so
 * the build fails rather than shipping a filter that misdescribes the steps.
 */
export function loadList(list: string): Promise<ListItem[]> {
  // The dev server must show an edited item at once, so only the build caches.
  if (import.meta.env.DEV) return load(list);
  let p = cache.get(list);
  if (!p) {
    p = load(list);
    cache.set(list, p);
  }
  return p;
}

async function load(list: string): Promise<ListItem[]> {
  const showStates = import.meta.env.DEV ? ['published', 'researched'] : ['published'];
  const entries = await getCollection('listItems', (e) =>
    e.id.startsWith(`${list}/items/`) && showStates.includes(e.data.state));
  if (!import.meta.env.DEV && entries.length === 0) {
    throw new Error(`curated list "${list}" has no published items`);
  }
  const errors: string[] = [];
  const items = await Promise.all(entries.map(async (entry): Promise<ListItem> => {
    const slug = entry.id.split('/').pop()!;
    if (RESERVED_SLUGS.includes(slug)) errors.push(`${list}: item slug "${slug}" is reserved`);
    const { Content, headings } = await render(entry);
    const h3 = headings.filter((h) => h.depth === 3);
    errors.push(...stepGroupErrors(`${list}/${slug}`, h3.map((h) => h.text), entry.data.step_groups));
    return {
      entry,
      slug,
      company: entry.data.company,
      order: entry.data.order,
      devices: itemDevices(entry.data.step_groups),
      headings: h3.map((h) => ({
        text: h.text,
        slug: h.slug,
        devices: entry.data.step_groups.find((g) => sameHeading(g.heading, h.text))?.devices ?? [],
      })),
      Content,
    };
  }));
  if (errors.length) throw new Error(`curated list "${list}":\n  ${errors.join('\n  ')}`);
  return groupByCompany(items).flatMap((g) => g.items);
}
