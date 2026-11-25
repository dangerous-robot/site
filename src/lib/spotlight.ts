import type { ImageMetadata } from 'astro';
import { getCollection } from 'astro:content';
import { getPosts } from './writing';
import { getActions, petitionHref } from './actions';

/** What the homepage spotlight band needs, whichever collection the entry came from. */
export interface Spotlight {
  label: string;
  href: string;
  title: string;
  description: string;
  pubDate: Date;
  petition?: { slug: string; statement?: string };
  image?: { src: ImageMetadata; invert_in_dark: boolean };
  /** A second, button-styled link under the text. */
  cta?: { href: string; label: string };
}

/** Shown when no entry is featured, so the band always gives the reader something to do. */
export const ACT_SPOTLIGHT: Omit<Spotlight, 'pubDate'> = {
  label: 'Act',
  href: '/act/',
  title: 'Four things you can do about AI safety',
  description: 'Sign a petition, choose better tools or turn AI off, pass it on, and write to the people who represent you.',
  cta: { href: '/petitions/', label: 'See the petitions' },
};

/**
 * The newest entry marked `featured` across writing, petitions and resources,
 * or the Act band when nothing is featured. Drafts are already dropped from production by the
 * collection getters, so a featured draft only shows in dev.
 */
export async function getSpotlight(): Promise<Omit<Spotlight, 'pubDate'>> {
  const [posts, actions, resources] = await Promise.all([
    getPosts(),
    getActions(),
    getCollection('resources'),
  ]);
  const candidates: Spotlight[] = [
    ...posts.filter((p) => p.data.featured).map((p) => ({
      label: 'Writing',
      href: `/writing/${p.id}/`,
      title: p.data.title,
      description: p.data.description,
      pubDate: p.data.pubDate,
      image: p.data.image,
    })),
    // A closed petition has nothing to ask of a homepage reader.
    ...actions.filter((a) => a.data.featured && !a.data.petition_closed).map((a) => ({
      label: 'Petition',
      href: petitionHref(a),
      title: a.data.title,
      description: a.data.description,
      pubDate: a.data.pubDate,
      petition: { slug: a.data.petition, statement: a.data.petition_statement },
      image: a.data.image,
    })),
    ...resources.filter((r) => r.data.featured).map((r) => ({
      label: 'Resource',
      href: `/resources/${r.id}/`,
      title: r.data.title,
      description: r.data.description,
      pubDate: r.data.pubDate,
    })),
  ];
  return candidates.sort((a, b) => b.pubDate.getTime() - a.pubDate.getTime())[0] ?? ACT_SPOTLIGHT;
}
