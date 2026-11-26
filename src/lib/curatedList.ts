/** Devices a list item's steps can apply to, in the order the index shows them. */
export const DEVICE_IDS = ['ios', 'android', 'mac', 'windows', 'linux', 'web'] as const;
export type DeviceId = (typeof DEVICE_IDS)[number];

export const STEP_RESULTS = ['off', 'hides', 'none'] as const;

/** Item slugs that would collide with the index's anchors, the share card `index`, or the routes kept for device (`on/<device>`) and company pages. */
export const RESERVED_SLUGS: readonly string[] = ['on', 'company', 'index', 'top', 'further-reading'];

/** Markdown renders straight quotes as curly ones; the frontmatter keeps them straight. */
export const sameHeading = (a: string, b: string) => normalize(a) === normalize(b);
const normalize = (s: string) => s.replace(/[\u2018\u2019]/g, "'").replace(/[\u201C\u201D]/g, '"').trim();

/**
 * Each `###` heading in an item body needs one step group, in body order, so
 * the device filter and the off-or-hides result never describe steps that
 * are not on the page.
 */
export function stepGroupErrors(slug: string, headings: string[], groups: { heading: string }[]): string[] {
  const errors: string[] = [];
  const named = groups.map((g) => g.heading);
  for (const h of headings) {
    if (!named.some((g) => sameHeading(g, h))) errors.push(`${slug}: heading "${h}" has no step group`);
  }
  for (const g of named) {
    if (!headings.some((h) => sameHeading(g, h))) errors.push(`${slug}: step group "${g}" matches no ### heading`);
  }
  // Same names, different counts: a heading or a group appears twice.
  if (errors.length === 0 && named.length !== headings.length) {
    errors.push(`${slug}: ${named.length} step group(s) for ${headings.length} ### heading(s)`);
  } else if (errors.length === 0 && named.some((g, i) => !sameHeading(g, headings[i]))) {
    errors.push(`${slug}: step groups are not in the body's heading order`);
  }
  return errors;
}

export function itemDevices(groups: { devices: readonly DeviceId[] }[]): DeviceId[] {
  const seen = new Set(groups.flatMap((g) => g.devices));
  return DEVICE_IDS.filter((d) => seen.has(d));
}

export function itemPageTitle(template: string, title: string): string {
  return template.replaceAll('{title}', title);
}

/** Companies in the order of their first item; items keep their given order. */
export function groupByCompany<T extends { company: string; order: number }>(items: T[]): { company: string; items: T[] }[] {
  const sorted = [...items].sort((a, b) => a.order - b.order);
  const groups = new Map<string, T[]>();
  for (const item of sorted) {
    const list = groups.get(item.company) ?? [];
    list.push(item);
    groups.set(item.company, list);
  }
  return [...groups].map(([company, items]) => ({ company, items }));
}
