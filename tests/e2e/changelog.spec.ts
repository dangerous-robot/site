// Imports test from @playwright/test, not ./helpers: those fixtures are for
// /watch and its YouTube requests.
import { expect, test } from '@playwright/test';

test('the changelog page renders the release sections', async ({ page }) => {
  const response = await page.goto('/changelog/');
  expect(response?.status()).toBe(200);
  await expect(page.locator('h1')).toHaveCount(1);
  await expect(page.locator('h1')).toHaveText('Changelog');
  // The heading format is checked against VERSION.md in src/lib/changelog.test.ts.
  await expect(page.locator('h2').first()).toContainText(/^(Unreleased|Version) /);
  await expect(page.locator('h3', { hasText: 'Research content' }).first()).toBeVisible();
});

test('the research page version line links the changelog', async ({ page }) => {
  await page.goto('/research/');
  const line = page.locator('.research-overview p', { hasText: 'The site is at version' });
  await expect(line.locator('a[href="/changelog/"]')).toHaveText('changelog');
});
