/**
 * Devices a list item's answers can apply to, in the order the index shows
 * them. A browser counts as part of each device, so there is no web device.
 */
export const DEVICE_IDS = ['ios', 'android', 'mac', 'windows', 'linux'] as const;
export type DeviceId = (typeof DEVICE_IDS)[number];

/** `off`: a setting turns it off. `hide`: no setting does, but the reader can hide or avoid it. `none`: neither. */
export const ANSWERS = ['off', 'hide', 'none'] as const;
export type Answer = (typeof ANSWERS)[number];

/** An answer for a whole device or item: one line's answer, or a mix of them. */
export type AnswerLabel = Answer | 'some' | 'hidesome' | 'depends';

export const ANSWER_LABELS: Record<AnswerLabel, string> = {
  off: 'Can turn off',
  hide: "Can't turn off, can hide",
  none: "Can't turn off or hide",
  some: 'Some parts turn off',
  hidesome: "Can't turn off, can hide some",
  depends: 'Depends on device',
};

export interface AnswerLine {
  part?: string;
  devices: readonly DeviceId[];
  answer: Answer;
  note: string;
}

/** Item slugs that would collide with the index's anchors or the share card `index`. */
export const RESERVED_SLUGS: readonly string[] = ['index', 'top', 'further-reading'];

/** A part named twice for one device would give that device two answers. */
export function answerErrors(slug: string, lines: readonly AnswerLine[]): string[] {
  const seen = new Set<string>();
  const errors: string[] = [];
  for (const line of lines) {
    for (const d of line.devices) {
      const key = `${line.part ?? ''}\u0000${d}`;
      if (seen.has(key)) errors.push(`${slug}: ${line.part ? `part "${line.part}"` : 'the answer'} has two lines for ${d}`);
      seen.add(key);
    }
  }
  return errors;
}

/** The devices an item's lines list, in display order. */
export function answerDevices(lines: readonly AnswerLine[]): DeviceId[] {
  const seen = new Set(lines.flatMap((l) => l.devices));
  return DEVICE_IDS.filter((d) => seen.has(d));
}

/** The label for one device, or undefined when the item is not on that device. */
export function deviceLabel(lines: readonly AnswerLine[], device: DeviceId): AnswerLabel | undefined {
  const answers = new Set(lines.filter((l) => l.devices.includes(device)).map((l) => l.answer));
  if (answers.size === 0) return undefined;
  if (answers.size === 1) return [...answers][0];
  return answers.has('off') ? 'some' : 'hidesome';
}

/**
 * The row label: the chosen device's label, or with no device chosen, the
 * label every device shares, else "Depends on device".
 */
export function rowLabel(lines: readonly AnswerLine[], device?: DeviceId): AnswerLabel | undefined {
  if (device) return deviceLabel(lines, device);
  const labels = new Set(answerDevices(lines).map((d) => deviceLabel(lines, d)));
  if (labels.size === 0) return undefined;
  return labels.size === 1 ? [...labels][0] : 'depends';
}

/**
 * Items the device filter keeps. `devices` is `answerDevices` of the item: an
 * item whose lines do not list the device is not on it.
 */
export function onDevice<T extends { devices: readonly string[] }>(items: T[], device?: string): T[] {
  return device ? items.filter((i) => i.devices.includes(device)) : items;
}

/**
 * "Every device" when a line lists all the page's devices, else their labels
 * in page order. A device the page has no label for shows as its id
 * (`unknownDeviceErrors` fails the build on one).
 */
export function deviceNames(devices: readonly DeviceId[], labels: readonly { id: DeviceId; label: string }[]): string {
  const listed = labels.filter((l) => devices.includes(l.id));
  if (listed.length === labels.length && labels.length > 1) return 'Every device';
  const unlabeled = devices.filter((d) => !labels.some((l) => l.id === d));
  return [...listed.map((l) => l.label), ...unlabeled].join(', ');
}

/** A line's device needs a button on the resource page, or no filter can find the item there. */
export function unknownDeviceErrors(slug: string, lines: readonly AnswerLine[], pageDevices: readonly DeviceId[]): string[] {
  const unknown = answerDevices(lines).filter((d) => !pageDevices.includes(d));
  return unknown.length ? [`${slug}: answers list ${unknown.join(', ')}, which the resource page's devices do not name`] : [];
}

/**
 * The meta and search-result description. The summary alone leaves out the
 * answer (it keeps only what the answer lines cannot say), so the label leads.
 */
export function itemDescription(title: string, lines: readonly AnswerLine[], summary?: string): string | undefined {
  const label = rowLabel(lines);
  if (!label) return summary;
  return summary ? `${title}: ${ANSWER_LABELS[label]}. ${summary}` : `${title}: ${ANSWER_LABELS[label]}.`;
}

/** "A", "A and B", "A, B, and C". */
export function joinTitles(titles: readonly string[]): string {
  return new Intl.ListFormat('en', { style: 'long', type: 'conjunction' }).format(titles);
}

/**
 * The index line when no row shows. `query` is the search as typed, `device`
 * the chosen device's label, `planned` the not-covered titles the search
 * matches, and `offDevice` whether a guide matches the search but the device
 * filter hides it.
 */
export function emptyLine(o: { query: string; device?: string; planned: readonly string[]; offDevice: boolean }): string {
  if (o.query && o.device && o.offDevice) return `No ${o.device} guide matches "${o.query}".`;
  if (o.query && o.planned.length) return `${joinTitles(o.planned)} ${o.planned.length > 1 ? 'are' : 'is'} not covered yet.`;
  if (o.query) return `No guide matches "${o.query}" yet.`;
  return `No guides for ${o.device} yet.`;
}

export function itemPageTitle(template: string, title: string): string {
  return template.replaceAll('{title}', title);
}

const ENTITIES: Record<string, string> = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: '\u00a0' };

/**
 * The titles a built index's "Not covered yet" line names, from the inner
 * HTML of that `<p>`. The line joins titles with ", ", so a title with ", "
 * in it would read as two.
 */
export function notCoveredLineTitles(html: string): string[] {
  const text = html
    .replace(/<[^>]*>/g, '')
    .replace(/&(#x[0-9a-f]+|#[0-9]+|[a-z]+);/gi, (m, e: string) =>
      e[0] === '#' ? String.fromCodePoint(e[1] === 'x' || e[1] === 'X' ? parseInt(e.slice(2), 16) : Number(e.slice(1))) : (ENTITIES[e.toLowerCase()] ?? m))
    .replace(/\s+/g, ' ')
    .trim();
  const m = /^Not covered yet: (.*?)\.(?: Further reading covers more products\.)?$/.exec(text);
  return m ? m[1].split(', ') : [];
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
