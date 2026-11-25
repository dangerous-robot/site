import { z } from 'astro/zod';
import { httpUrl } from './httpUrl';

/** `data` for a resource page with `layout: list`: which curated list it shows. */
export const listDataSchema = z.object({
  list: z.string().min(1),
  further_reading: z.array(z.object({
    title: z.string(),
    url: httpUrl,
    source: z.string(),
    description: z.string(),
  })).default([]),
});
