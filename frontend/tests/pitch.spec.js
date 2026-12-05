import { mkdir } from 'node:fs/promises';
import { expect, test } from '@playwright/test';

test('pitch shows the three demo moments and opens the Office Spending workspace', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 720 });
  await page.goto('/pitch');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(/Let AI shop\.\s*Keep control\./);
  const demo = page.getByRole('region', { name: 'Three moments in the demo' });
  await expect(demo.getByText('€23.40')).toBeInViewport({ ratio: 1 });
  await expect(demo.getByText('€89.00')).toBeInViewport({ ratio: 1 });
  await expect(demo.getByText('€34.50')).toBeInViewport({ ratio: 1 });
  await expect(demo.getByText('The shop requested €42.00.')).toBeInViewport({ ratio: 1 });
  const photo = page.getByRole('img', { name: /Maria at her studio desk/ });
  await expect(photo).toBeVisible();
  await expect.poll(() => photo.evaluate(img => img.naturalWidth)).toBeGreaterThan(0);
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
  await expect(page.getByRole('heading', { name: 'Start with procurement platforms' })).toBeVisible();
  await expect(page.getByRole('link', { name: 'McKinsey & Company', exact: true })).toBeVisible();
});
