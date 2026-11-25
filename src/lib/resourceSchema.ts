import type { CollectionEntry } from 'astro:content';

type ResourceEntry = CollectionEntry<'resources'>;

const SITE_ORIGIN = 'https://dangerousrobot.org';
const ORG = { '@type': 'Organization', name: 'Dangerous Robot' } as const;

/**
 * Walks any nested structure and collects every value found at keys named
 * `last_verified` or `last_checked`. Returns the max parsable date as ISO, or
 * undefined if none found.
 */
export function collectFreshestDate(value: unknown): string | undefined {
  const dates: number[] = [];

  function walk(v: unknown, parentKey?: string): void {
    if (v == null) return;
    if (Array.isArray(v)) {
      for (const item of v) walk(item);
      return;
    }
    // An unquoted YAML date is a Date, which is an object with no own keys;
    // check it before walking objects or it would never be counted.
    if (typeof v === 'object' && !(v instanceof Date)) {
      for (const [k, child] of Object.entries(v as Record<string, unknown>)) {
        walk(child, k);
      }
      return;
    }
    if (parentKey === 'last_verified' || parentKey === 'last_checked') {
      const t = v instanceof Date ? v.getTime() : new Date(String(v)).getTime();
      if (!Number.isNaN(t)) dates.push(t);
    }
  }

  walk(value);
  if (dates.length === 0) return undefined;
  return new Date(Math.max(...dates)).toISOString();
}

interface MatrixProduct {
  key?: string;
  name?: string;
  url?: string;
}

function buildMatrixItemList(products: MatrixProduct[]): Record<string, unknown> {
  return {
    '@type': 'ItemList',
    itemListElement: products.map((product, i) => {
      const item: Record<string, unknown> = {
        '@type': 'ListItem',
        position: i + 1,
        name: product.name,
      };
      if (product.url) item.url = product.url;
      return item;
    }),
  };
}

/** `freshest`: a modified date the entry's own data cannot show, such as a list layout's newest item check. */
export function buildResourceSchema(entry: ResourceEntry, freshest?: Date): Record<string, unknown> {
  const { title, description, layout, pubDate } = entry.data;
  const data = entry.data.data as Record<string, unknown> | undefined;

  const url = `${SITE_ORIGIN}/resources/${entry.id}/`;
  const datePublished = pubDate.toISOString();
  const dateModified = freshest?.toISOString() ?? collectFreshestDate(data) ?? datePublished;

  const base: Record<string, unknown> = {
    '@context': 'https://schema.org',
    headline: title,
    description,
    url,
    datePublished,
    dateModified,
    author: { ...ORG },
    publisher: { ...ORG },
  };

  switch (layout) {
    case 'tool': {
      return {
        ...base,
        '@type': 'WebApplication',
        name: title,
        applicationCategory: 'BusinessApplication',
        browserRequirements: 'Requires JavaScript',
        operatingSystem: 'Any',
        offers: { '@type': 'Offer', price: '0', priceCurrency: 'USD' },
      };
    }

    case 'matrix': {
      const products = Array.isArray(data?.products) ? (data!.products as MatrixProduct[]) : [];
      return {
        ...base,
        '@type': 'Article',
        mainEntityOfPage: url,
        mainEntity: buildMatrixItemList(products),
      };
    }

    case 'article':
    default: {
      const article: Record<string, unknown> = {
        ...base,
        '@type': 'Article',
        mainEntityOfPage: url,
      };
      if (entry.id === 'ai-safety') {
        article.about = { '@type': 'Thing', name: 'FLI AI Safety Index' };
      }
      return article;
    }
  }
}
