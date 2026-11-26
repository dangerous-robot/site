import type { APIRoute } from 'astro';
import { getCollection } from 'astro:content';
import { listDataSchema } from '../../../../lib/listSchema';
import { loadList } from '../../../../lib/curatedListLoad';
import { itemPageTitle } from '../../../../lib/curatedList';
import { renderShareCard } from '../../../../lib/shareCard';

/** Share cards for curated list pages: `index` for the list, one per item. */
export async function getStaticPaths() {
  const pages = await getCollection('resources', (e) => e.data.layout === 'list');
  const paths: { params: { resource: string; card: string }; props: { title: string; listName: string } }[] = [];
  for (const page of pages) {
    const listData = listDataSchema.parse(page.data.data);
    const listName = page.data.title;
    paths.push({ params: { resource: page.id, card: 'index' }, props: { title: listName, listName: 'Dangerous Robot resources' } });
    for (const item of await loadList(listData.list)) {
      paths.push({
        params: { resource: page.id, card: item.slug },
        props: { title: itemPageTitle(listData.item_title, item.entry.data.title), listName },
      });
    }
  }
  return paths;
}

export const GET: APIRoute = async ({ props }) => {
  const png = await renderShareCard(props as { title: string; listName: string });
  return new Response(new Uint8Array(png), { headers: { 'Content-Type': 'image/png' } });
};
