import { readFile } from 'node:fs/promises';
import { join } from 'node:path';
import satori from 'satori';
import sharp from 'sharp';

/*
 * A 1200x630 share card: logo and wordmark, the page's own title large, the
 * list name small. satori draws text as SVG paths from the embedded fonts,
 * so the card looks the same on every build machine; sharp turns it into a
 * PNG, which every share-card crawler reads.
 */

const FONTS = 'node_modules/@fontsource';
// Dark theme tokens (src/styles/tokens.css :root), the site's default look.
const BG = '#19191b';
const HEADING = '#d0d7c7';
const MUTED = '#9a9aa8';
const ACCENT = '#44978d';

let assets: Promise<{ fonts: Parameters<typeof satori>[1]['fonts']; logo: string }> | undefined;

function loadAssets() {
  assets ??= (async () => {
    const font = (pkg: string, file: string) => readFile(join(FONTS, pkg, 'files', file));
    const [wordmark, title, body, logo] = await Promise.all([
      font('orbitron', 'orbitron-latin-600-normal.woff'),
      font('space-grotesk', 'space-grotesk-latin-600-normal.woff'),
      font('space-grotesk', 'space-grotesk-latin-400-normal.woff'),
      readFile('public/dr-logo-inverted.png'),
    ]);
    return {
      fonts: [
        { name: 'Orbitron', data: wordmark, weight: 600, style: 'normal' },
        { name: 'Space Grotesk', data: title, weight: 600, style: 'normal' },
        { name: 'Space Grotesk', data: body, weight: 400, style: 'normal' },
      ],
      logo: `data:image/png;base64,${logo.toString('base64')}`,
    };
  })();
  return assets;
}

type Node = { type: string; props: Record<string, unknown> };
const el = (type: string, style: Record<string, unknown>, children?: unknown, extra: Record<string, unknown> = {}): Node =>
  ({ type, props: { style, children, ...extra } });

/** Longer titles step down so a long product name still fits in three lines. */
function titleSize(title: string): number {
  if (title.length <= 28) return 84;
  if (title.length <= 48) return 68;
  return 56;
}

export async function renderShareCard({ title, listName }: { title: string; listName: string }): Promise<Buffer> {
  const { fonts, logo } = await loadAssets();
  const card = el('div', {
    width: '1200px',
    height: '630px',
    boxSizing: 'border-box',
    display: 'flex',
    flexDirection: 'column',
    justifyContent: 'space-between',
    padding: '56px 80px 64px',
    background: BG,
    borderTop: `12px solid ${ACCENT}`,
    fontFamily: 'Space Grotesk',
  }, [
    el('div', { display: 'flex', alignItems: 'center', gap: '20px' }, [
      el('img', { width: '64px', height: '64px' }, undefined, { src: logo, width: 64, height: 64 }),
      el('div', { fontFamily: 'Orbitron', fontWeight: 600, fontSize: '30px', letterSpacing: '0.08em', color: HEADING }, 'DANGEROUS ROBOT'),
    ]),
    el('div', { display: 'flex', flexDirection: 'column', gap: '28px' }, [
      el('div', { display: 'flex', fontWeight: 600, fontSize: `${titleSize(title)}px`, lineHeight: 1.1, color: HEADING, maxWidth: '1040px' }, title),
      el('div', { display: 'flex', fontWeight: 400, fontSize: '32px', color: MUTED }, listName),
    ]),
  ]);
  const svg = await satori(card as Parameters<typeof satori>[0], { width: 1200, height: 630, fonts });
  return sharp(Buffer.from(svg)).png().toBuffer();
}
