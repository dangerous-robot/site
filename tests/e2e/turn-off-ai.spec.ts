// The Turn off AI index (search, device filter, old anchors) and its item
// pages, against the production build. Which items are published changes
// with each review, so the tests read the rows from the page.
import { expect, test, type Page } from '@playwright/test';

const INDEX = '/resources/turn-off-ai/';
const DEVICES = ['ios', 'android', 'mac', 'windows', 'linux', 'web'];
const rows = (page: Page) => page.locator('.list-row');
const visibleRows = (page: Page) => page.locator('.list-row:not([hidden])');

/** The first row, and a device it has no steps for, so a filter must hide it. */
async function firstRow(page: Page) {
  const row = rows(page).first();
  const slug = (await row.getAttribute('id'))!;
  const devices = ((await row.getAttribute('data-devices')) ?? '').split(' ');
  const missing = DEVICES.find((d) => !devices.includes(d));
  const title = (await row.locator('.row-title').textContent())!.trim();
  return { row, slug, missing, title };
}

test('the device filter narrows the list and keeps the choice in the address', async ({ page }) => {
  await page.goto(INDEX);
  const total = await rows(page).count();
  expect(total).toBeGreaterThan(0);
  await expect(page.locator('.list-count')).toHaveText(`${total} of ${total} guides`);
  const { row, missing } = await firstRow(page);
  test.skip(!missing, 'the first item covers every device');

  const button = page.locator(`.device-button[data-device="${missing}"]`);
  await button.click();
  await expect(page).toHaveURL(new RegExp(`\\?device=${missing}$`));
  await expect(button).toHaveAttribute('aria-pressed', 'true');
  await expect(row).toBeHidden();
  const shown = await visibleRows(page).count();
  await expect(page.locator('.list-count')).toHaveText(`${shown} of ${total} guides`);
  if (shown === 0) await expect(page.locator('.list-empty')).toHaveText(/^No guides for .+ yet\.$/);

  await page.getByRole('button', { name: 'Show all' }).click();
  await expect(page).toHaveURL(new RegExp(`${INDEX}$`));
  await expect(visibleRows(page)).toHaveCount(total);
});

test('a filtered row links to its item page with the device', async ({ page }) => {
  await page.goto(INDEX);
  const { row, slug } = await firstRow(page);
  const device = ((await row.getAttribute('data-devices')) ?? '').split(' ')[0];
  await page.goto(`${INDEX}?device=${device}`);
  await expect(page.locator(`#${slug} a.row-full`)).toHaveAttribute('href', `${INDEX}${slug}/?device=${device}`);
});

test('search narrows rows by title, subtitle and company', async ({ page }) => {
  await page.goto(INDEX);
  const { row, title } = await firstRow(page);
  await page.getByLabel('Find a product').fill(title.toLowerCase());
  await expect(row).toBeVisible();
  await expect(page).toHaveURL(/\?q=/);
  await page.getByLabel('Find a product').fill('no such product');
  await expect(visibleRows(page)).toHaveCount(0);
  await expect(page.locator('.list-empty')).toHaveText('No guides match "no such product".');
});

test('an old #anchor link opens its row, even through a filter that hides it', async ({ page }) => {
  await page.goto(INDEX);
  const { slug, missing } = await firstRow(page);
  await page.goto(`${INDEX}${missing ? `?device=${missing}` : ''}#${slug}`);
  const row = page.locator(`#${slug}`);
  await expect(row).toBeVisible();
  await expect(row).toHaveAttribute('open', '');
  await expect(page.locator('.device-button[aria-pressed="true"]')).toHaveCount(0);
});

test('an old step-heading link goes to that section of the item page', async ({ page }) => {
  await page.goto(INDEX);
  const { row, slug } = await firstRow(page);
  const href = (await row.locator('.row-sections a').first().getAttribute('href'))!;
  const hash = href.slice(href.indexOf('#'));
  await page.goto(`${INDEX}${hash}`);
  await expect(page).toHaveURL(new RegExp(`${INDEX}${slug}/${hash}$`));
});

test.describe('with scripts off', () => {
  test.use({ javaScriptEnabled: false });

  test('every row is listed and opens, and the controls stay hidden', async ({ page }) => {
    await page.goto(INDEX);
    await expect(page.locator('.list-controls')).toBeHidden();
    const total = await rows(page).count();
    expect(total).toBeGreaterThan(0);
    await expect(visibleRows(page)).toHaveCount(total);
    const { row } = await firstRow(page);
    await row.locator('summary').click();
    await expect(row.locator('.row-summary')).toBeVisible();
  });
});

test('an item page has its own title, share card and way back', async ({ page }) => {
  await page.goto(INDEX);
  const { slug, title } = await firstRow(page);
  await page.goto(`${INDEX}${slug}/`);
  await expect(page.locator('h1')).toHaveText(`Can I turn off ${title}?`);
  await expect(page).toHaveTitle(new RegExp(`^Can I turn off `));
  await expect(page.locator('meta[property="og:image"]')).toHaveAttribute('content', new RegExp(`/og/resources/turn-off-ai/${slug}\\.png$`));
  await expect(page.locator('nav[aria-label="Breadcrumb"] a', { hasText: "Turn Off AI You Didn't Ask For" })).toHaveAttribute('href', INDEX);
  const card = await page.request.get(`/og/resources/turn-off-ai/${slug}.png`);
  expect(card.headers()['content-type']).toBe('image/png');
});
