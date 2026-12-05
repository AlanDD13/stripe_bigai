import { expect, test } from '@playwright/test';

const api = 'http://127.0.0.1:8011';

test('checkout comparison shows the requested amount while approval uses the reservation', async ({ page, request }) => {
  expect((await request.post(`${api}/reset`)).ok()).toBeTruthy();
  const response = await request.post(`${api}/evaluate-cart`, { data: {
    merchant: 'Paperclip Store', merchant_domain: 'paperclip-store.example',
    items: [{ name: 'Eco 100-pack', price_eur: 34, qty: 1 }],
  } });
  expect(response.ok()).toBeTruthy();
  let checkout = 41.50;
  await page.route('**/api/events?**', async (route) => {
    const snapshot = await route.fetch();
    const data = await snapshot.json();
    const orders = data.orders.map((order) => ({ ...order, quoted_total_eur: 34, checkout_total_eur: checkout }));
    await route.fulfill({ response: snapshot, json: { ...data, orders } });
  });
  await page.setViewportSize({ width: 1280, height: 720 });
  await page.goto('/');
  const comparison = page.getByRole('group', { name: 'Checkout price comparison' });
  await expect(comparison).toContainText('Quoted €34.00');
  await expect(comparison).toContainText('Checkout €41.50');
  await expect(comparison).toContainText('+€7.50');
  await expect(page.getByRole('button', { name: 'Approve €34.00' })).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBeTruthy();
  checkout = 34;
  await expect(comparison).toHaveCount(0);
  checkout = null;
  await expect(comparison).toHaveCount(0);
});
