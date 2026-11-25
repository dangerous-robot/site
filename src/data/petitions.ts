// Petitions elsewhere that the /petitions/ page lists. The rule for an entry
// is on that page ("How we choose"). `checked` is the last day someone loaded
// the sign page and saw a working sign form; update it at each re-check
// (docs/runbook.md "Petitions"), and remove an entry that has closed.

export interface OutsidePetition {
  name: string;
  /** The organization, or named group, that stands behind it. */
  organizer: string;
  /** What signers ask for, in one plain sentence. */
  ask: string;
  /** The page with the sign form. */
  url: string;
  /** ISO date (YYYY-MM-DD) the sign form was last seen open. */
  checked: string;
  /** Something a signer should know first: who may sign, what the form asks for. */
  note?: string;
}

export const OPEN_PETITIONS: OutsidePetition[] = [
  {
    name: 'Statement on Superintelligence',
    organizer: 'Future of Life Institute',
    ask: 'Calls for a prohibition on the development of superintelligence until scientists broadly agree it can be done safely and controllably, and the public supports it.',
    url: 'https://superintelligence-statement.org/',
    checked: '2026-11-25',
  },
  {
    name: 'Statement to prevent runaway machine intelligence',
    organizer: 'ControlAI',
    ask: 'Calls on your government to bring in binding rules now that prevent the development of dangerous AI models.',
    url: 'https://act.controlai.org/open-statement',
    checked: '2026-11-25',
    note: 'The form asks for your country and postal code.',
  },
  {
    name: 'PauseAI Statement',
    organizer: 'PauseAI',
    ask: 'Calls on governments to sign a treaty that pauses the training of the most powerful general AI systems until they can be built safely and kept under democratic control.',
    url: 'https://pauseai.info/statement',
    checked: '2026-11-25',
    note: 'Your name and country appear on a public list unless you choose to sign anonymously.',
  },
  {
    name: 'Pro-Human AI Declaration',
    organizer: 'Ekō',
    ask: 'Tells policymakers and company executives to put people at the center of AI development, and backs laws against runaway AI.',
    url: 'https://stoptheracetoreplace.org/',
    checked: '2026-11-25',
    note: 'Signers must be 16 or older. Ekō sends campaign email to signers, and you can opt out.',
  },
  {
    name: 'Pause Giant AI Experiments: An Open Letter',
    organizer: 'Future of Life Institute',
    ask: 'Calls on all AI labs to pause, for at least six months, the training of AI systems more powerful than GPT-4.',
    url: 'https://futureoflife.org/open-letter/pause-giant-ai-experiments/',
    checked: '2026-11-25',
    note: 'Published on March 22, 2023.',
  },
];

/** The host a reader will land on, for the link text: "Sign at pauseai.info". */
export function signSite(url: string): string {
  return new URL(url).hostname.replace(/^www\./, '');
}
