import { z } from 'astro/zod';
import { httpUrl } from './httpUrl';
import { DEVICE_IDS } from './curatedList';

/** `data` for a resource page with `layout: list`: which curated list it shows. */
export const listDataSchema = z.object({
  list: z.string().min(1),
  /** Title of each item page; `{title}` is the item's title. */
  item_title: z.string().min(1).default('{title}'),
  /** Device filter buttons on the index, in display order. */
  devices: z.array(z.object({ id: z.enum(DEVICE_IDS), label: z.string().min(1) })).default([]),
  further_reading: z.array(z.object({
    title: z.string(),
    url: httpUrl,
    source: z.string(),
    description: z.string(),
  })).default([]),
});

export type ListData = z.infer<typeof listDataSchema>;
