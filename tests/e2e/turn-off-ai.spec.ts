// The Turn off AI index (search, device filter, answer labels, old anchors,
// the "Not covered yet" line) and its item pages, against the production
// build. Which items are published changes with each review, so the expected
// rows, labels and titles come from the content files. Tests that need a row
// skip, with that reason, while no item is published.
import { readFileSync, readdirSync } from 'node:fs';
import { expect, test, type Page } from '@playwright/test';
import { parseMarkdownFrontmatter } from '../../src/lib/frontmatter';
import { ANSWER_LABELS, DEVICE_IDS, answerDevices, groupByCompany, rowLabel, type AnswerLine } from '../../src/lib/curatedList';

const INDEX = '/resources/turn-off-ai/';
const ITEMS = 'src/content/lists/turn-off-ai/items';
const rows = (page: Page) => page.locator('.list-row');
const visibleRows = (page: Page) => page.locator('.list-row:not([hidden])');

interface Item { slug: string; title: string; company: string; order: number; state: string; answers: AnswerLine[] }
const items: Item[] = readdirSync(ITEMS).filter((f) => f.endsWith('.md')).map((f) => {
  const d = parseMarkdownFrontmatter(readFileSync(`${ITEMS}/${f}`, 'utf8')).data;
  return {
    slug: f.slice(0, -3),
    title: String(d.title),
    company: String(d.company),
    order: Number(d.order),
    state: String(d.state),
    answers: (d.answers ?? []) as AnswerLine[],
  };
});
// LIST_E2E_DEV=1 runs this spec against a dev server, which also shows researched items.
const shown = (state: string) => state === 'published' || (!!process.env.LIST_E2E_DEV && state === 'researched');
const published = groupByCompany(items.filter((i) => shown(i.state))).flatMap((g) => g.items);
const notCovered = groupByCompany(items.filter((i) => !shown(i.state))).flatMap((g) => g.items.map((i) => i.title));
const NONE_PUBLISHED = 'no item is published';
const first = published[0];
/** The first item missing a device, and that device, so a filter must hide it. */
const narrow = published.map((item) => ({ item, device: DEVICE_IDS.find((d) => !answerDevices(item.answers).includes(d)) })).find((x) => x.device);

test('the index lists each published item, and names every other as not covered yet', async ({ page }) => {
  await page.goto(INDEX);
  await expect(rows(page)).toHaveCount(published.length);
  if (published.length === 0) {
    // With no guides there is nothing to search, filter or open.
    await expect(page.locator('.list-controls')).toHaveCount(0);
  } else {
    await expect(page.locator('.list-count')).toHaveText(`${published.length} of ${published.length} guides`);
    await expect(page.locator('.list-empty')).toBeHidden();
  }
  const line = page.locator('.not-covered');
  if (notCovered.length === 0) {
    await expect(line).toHaveCount(0);
    return;
  }
  await expect(line).toHaveText(`Not covered yet: ${notCovered.join(', ')}. Further reading covers more products.`);
  await expect(line.getByRole('link', { name: 'Further reading' })).toHaveAttribute('href', '#further-reading');
});

test('an empty search names a planned guide, or says no guide matches', async ({ page }) => {
  test.skip(published.length === 0, NONE_PUBLISHED);
  await page.goto(INDEX);
  const search = page.getByLabel('Find a product');
  const empty = page.locator('.list-empty');
  const planned = notCovered[notCovered.length - 1];
  if (planned) {
    await search.fill(planned.toLowerCase());
    await expect(visibleRows(page)).toHaveCount(0);
    await expect(empty).toHaveText(`${planned} is not covered yet. Further reading covers more products.`);
    await expect(empty.getByRole('link', { name: 'Further reading' })).toHaveAttribute('href', '#further-reading');
  }
  await search.fill('no such product');
  await expect(page).toHaveURL(/\?q=no\+such\+product/);
  await expect(visibleRows(page)).toHaveCount(0);
  await expect(empty).toHaveText('No guide matches "no such product" yet. Further reading covers more products.');
});

test('each row shows its answer label, and a device button swaps in that device\'s label', async ({ page }) => {
  test.skip(published.length === 0, NONE_PUBLISHED);
  await page.goto(INDEX);
  for (const item of published) {
    await expect(page.locator(`#${item.slug} .row-label`)).toHaveText(ANSWER_LABELS[rowLabel(item.answers)!]);
  }
  for (const device of DEVICE_IDS) {
    await page.locator(`.device-button[data-device="${device}"]`).click();
    const shown = published.filter((i) => answerDevices(i.answers).includes(device));
    await expect(visibleRows(page)).toHaveCount(shown.length);
    await expect(page.locator('.list-count')).toHaveText(`${shown.length} of ${published.length} guides`);
    for (const item of shown) {
      await expect(page.locator(`#${item.slug} .row-label`)).toHaveText(ANSWER_LABELS[rowLabel(item.answers, device)!]);
    }
    await page.locator(`.device-button[data-device="${device}"]`).click();
  }
});

test('the device filter narrows the list and keeps the choice in the address', async ({ page }) => {
  test.skip(published.length === 0, NONE_PUBLISHED);
  test.skip(!narrow, 'every item covers every device');
  const { item, device } = narrow!;
  await page.goto(INDEX);
  const button = page.locator(`.device-button[data-device="${device}"]`);
  await button.click();
  await expect(page).toHaveURL(new RegExp(`\\?device=${device}$`));
  await expect(button).toHaveAttribute('aria-pressed', 'true');
  await expect(page.locator(`#${item.slug}`)).toBeHidden();
  // A search for that item finds it only off this device, and the empty line says so.
  const query = item.title.toLowerCase();
  if (!published.some((i) => i !== item && answerDevices(i.answers).includes(device!) && i.title.toLowerCase().includes(query))) {
    await page.getByLabel('Find a product').fill(query);
    await expect(visibleRows(page)).toHaveCount(0);
    await expect(page.locator('.list-empty')).toHaveText(`No ${await button.textContent()} guide matches "${query}". Further reading covers more products.`);
  }
  await page.getByRole('button', { name: 'Show all' }).click();
  await expect(page).toHaveURL(new RegExp(`${INDEX}$`));
  await expect(visibleRows(page)).toHaveCount(published.length);
});

test('an open row marks the chosen device\'s answer lines and lists the rest under other devices', async ({ page }) => {
  test.skip(published.length === 0, NONE_PUBLISHED);
  const device = answerDevices(first.answers)[0];
  await page.goto(`${INDEX}?device=${device}`);
  const row = page.locator(`#${first.slug}`);
  await row.locator('summary').click();
  const mine = first.answers.filter((l) => l.devices.includes(device));
  await expect(row.locator('.answer-line.is-mine')).toHaveCount(mine.length);
  await expect(row.locator('.answer-line:not(.is-mine)')).toHaveCount(first.answers.length - mine.length);
  await expect(row.locator('a.row-full')).toHaveAttribute('href', `${INDEX}${first.slug}/?device=${device}`);
});

test('an item page marks the ?device= answer lines, and none without it', async ({ page }) => {
  test.skip(published.length === 0, NONE_PUBLISHED);
  const device = answerDevices(first.answers)[0];
  await page.goto(`${INDEX}${first.slug}/`);
  await expect(page.locator('.item-answers .answer-line')).toHaveCount(first.answers.length);
  await expect(page.locator('.item-answers .answer-line.is-mine')).toHaveCount(0);
  await page.goto(`${INDEX}${first.slug}/?device=${device}`);
  await expect(page.locator('.item-answers .answer-line.is-mine')).toHaveCount(first.answers.filter((l) => l.devices.includes(device)).length);
  await expect(page.locator('.item-answers [data-head="mine"]')).toBeVisible();
});

test('search narrows rows by title', async ({ page }) => {
  test.skip(published.length === 0, NONE_PUBLISHED);
  await page.goto(INDEX);
  await page.getByLabel('Find a product').fill(first.title.toLowerCase());
  await expect(page.locator(`#${first.slug}`)).toBeVisible();
  await expect(page).toHaveURL(/\?q=/);
});

test('an old #anchor link opens its row, even through a filter that hides it', async ({ page }) => {
  test.skip(!narrow, 'every item covers every device');
  const { item, device } = narrow!;
  await page.goto(`${INDEX}?device=${device}#${item.slug}`);
  const row = page.locator(`#${item.slug}`);
  await expect(row).toBeVisible();
  await expect(row).toHaveAttribute('open', '');
  await expect(page.locator('.device-button[aria-pressed="true"]')).toHaveCount(0);
});

test('an old step-heading link goes to that section of the item page', async ({ page }) => {
  test.skip(published.length === 0, NONE_PUBLISHED);
  await page.goto(INDEX);
  const href = (await page.locator(`#${first.slug} .row-sections a`).first().getAttribute('href'))!;
  const hash = href.slice(href.indexOf('#'));
  await page.goto(`${INDEX}${hash}`);
  await expect(page).toHaveURL(new RegExp(`${INDEX}${first.slug}/${hash}$`));
});

test.describe('with scripts off', () => {
  test.use({ javaScriptEnabled: false });

  test('every row is listed and opens, and the controls stay hidden', async ({ page }) => {
    await page.goto(INDEX);
    await expect(page.locator('.list-controls:visible')).toHaveCount(0);
    await expect(visibleRows(page)).toHaveCount(published.length);
    test.skip(published.length === 0, NONE_PUBLISHED);
    const row = page.locator(`#${first.slug}`);
    await row.locator('summary').click();
    await expect(row.locator('.row-summary')).toBeVisible();
    await expect(row.locator('.answer-line')).toHaveCount(first.answers.length);
  });
});

test('an item page has its own title, share card and way back', async ({ page }) => {
  test.skip(published.length === 0, NONE_PUBLISHED);
  await page.goto(`${INDEX}${first.slug}/`);
  await expect(page.locator('h1')).toHaveText(`Can I turn off ${first.title}?`);
  await expect(page).toHaveTitle(/^Can I turn off /);
  await expect(page.locator('meta[property="og:image"]')).toHaveAttribute('content', new RegExp(`/og/resources/turn-off-ai/${first.slug}\\.png$`));
  await expect(page.locator('nav[aria-label="Breadcrumb"] a', { hasText: "Turn Off AI You Didn't Ask For" })).toHaveAttribute('href', INDEX);
  const card = await page.request.get(`/og/resources/turn-off-ai/${first.slug}.png`);
  expect(card.headers()['content-type']).toBe('image/png');
});

test('company and device pages are gone', async ({ request }) => {
  for (const path of ['company/microsoft/', 'on/windows/']) {
    expect((await request.get(`${INDEX}${path}`)).status(), path).toBe(404);
  }
});
