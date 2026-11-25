// Shared by PetitionSign.astro's build-time render and its browser script,
// so the no-JS text and the live text cannot drift apart. Keep this file free
// of astro:content imports and Node-only APIs: it ships to the browser.

/** Public JSON from GET /petitions/{slug} on the dr-api Worker. */
export interface PetitionState {
  status: 'open' | 'closed';
  closed_at: string | null;
  count: number;
  names: string[];
}

export const PETITION_API: string = import.meta.env.PUBLIC_PETITION_API ?? 'https://api.dangerousrobot.org';

// Public Turnstile site key for the sign form's bot check. No fallback: a test key
// shipped by mistake would show a widget whose tokens the live Worker rejects.
// The deploy workflow refuses to build without it; .env.example has the test key.
export const TURNSTILE_SITE_KEY: string = import.meta.env.PUBLIC_TURNSTILE_SITE_KEY ?? '';

// The Worker deletes unconfirmed signatures after UNCONFIRMED_TTL_DAYS
// (workers/api/src/index.ts) and sends this same sentence to the no-JS page.
// The site keeps its own copy so the modal is right whichever deploys first.
export const CHECK_EMAIL_TEXT =
  "Check your email for a link to confirm your signature. If you don't confirm within 7 days, your signature will be deleted.";

/**
 * Reads a petition from the Worker. Resolves null on any failure (Worker down,
 * row not created yet, timeout), so a page can build and render without it.
 */
export async function fetchPetitionState(slug: string): Promise<PetitionState | null> {
  try {
    const res = await fetch(`${PETITION_API}/petitions/${slug}`, { signal: AbortSignal.timeout(3000) });
    return res.ok ? await res.json() : null;
  } catch {
    return null;
  }
}

/** Same format as formatPostDate in src/lib/writing.ts. */
function formatClosedDate(iso: string): string {
  return new Date(iso).toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric', timeZone: 'UTC' });
}

/**
 * The Worker's answer with the page's own closing date applied: an action's
 * `petition_closed` closes the petition on the site even while the Worker's
 * row is open. The Worker's own closing date wins when it has one.
 */
export function closeState(s: PetitionState, closedOn?: string): PetitionState {
  return closedOn && s.status !== 'closed' ? { ...s, status: 'closed', closed_at: closedOn } : s;
}

/** "on March 3, 2027" beside the Closed chip; empty while open or undated. */
export function closedText(s: Pick<PetitionState, 'status' | 'closed_at'>): string {
  return s.status === 'closed' && s.closed_at ? `on ${formatClosedDate(s.closed_at)}` : '';
}

/** Thousands separators so a large tally reads at a glance. */
export function formatCount(count: number): string {
  return count.toLocaleString('en-US');
}

export function signatureWord(count: number): string {
  return count === 1 ? 'signature' : 'signatures';
}

/** The sign block's heading: an invitation while open, a plain label once closed. */
export function signHeading(closed: boolean): string {
  return closed ? 'Closed to new signatures' : 'Add your signature';
}

export const CLOSED_NOTE_TEXT =
  'The text and the public signers stay here for reference.';

export function statusLabel(s: Pick<PetitionState, 'status'>): string {
  return s.status === 'closed' ? 'Closed' : 'Open';
}

/** The homepage spotlight's one-line tally: "152 signed", or "Closed, 152 signed". */
export function petitionSummary(s: PetitionState): string {
  const signed = `${formatCount(s.count)} signed`;
  return s.status === 'closed' ? `Closed, ${signed}` : signed;
}
