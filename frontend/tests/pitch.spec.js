import { mkdir } from 'node:fs/promises';
import { expect, test } from '@playwright/test';

test('pitch shows the market and opens the existing Office Spending workspace', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 720 });
  await page.goto('/pitch');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(/Let AI shop\.\s*Keep control\./);
  const market = page.getByRole('region', { name: 'Market research' });
  await expect(market.getByRole('link', { name: 'McKinsey & Company' })).toBeInViewport({ ratio: 1 });
  await expect(market.getByRole('link', { name: 'Okta’s 2026 consumer survey' })).toBeInViewport({ ratio: 1 });
  const launch = page.getByRole('main').getByRole('link', { name: 'Launch Office Spending' });
  await expect(launch).toBeInViewport({ ratio: 1 });
  await mkdir('.impeccable/review', { recursive: true });
  await page.screenshot({ path: '.impeccable/review/pitch-projector.png', animations: 'disabled' });
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await page.screenshot({ path: '.impeccable/review/pitch-mobile.png', animations: 'disabled', fullPage: true });
  await launch.click();
  await expect(page.getByRole('heading', { name: 'Office spending', exact: true })).toBeVisible();
  await page.goBack();
  await expect(launch).toBeVisible();
});
