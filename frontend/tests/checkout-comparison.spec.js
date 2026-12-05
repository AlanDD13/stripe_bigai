import { expect, test } from '@playwright/test';

const api = 'http://127.0.0.1:8011';
// Test setup acts as the approver; the dashboard itself gets the token from the dev proxy.
const approver = { 'X-Approver-Token': 'playwright-approver' };

test('checkout comparison shows the requested amount while approval uses the reservation', async ({ page, request }) => {
  expect((await request.post(`${api}/reset`, { headers: approver })).ok()).toBeTruthy();
  const response = await request.post(`${api}/evaluate-cart`, { data: {
    merchant: 'Paperclip Store', merchant_domain: 'paperclip-store.example',
    items: [{ name: 'Eco 100-pack', price_eur: 34, qty: 1 }],
    checkout: { total_eur: 41.5, payee: 'paperclip-store.example' },
  } });
  expect(response.ok()).toBeTruthy();
  expect(await response.json()).toMatchObject({ decision: 'held', total_eur: 34 });
  await page.setViewportSize({ width: 1280, height: 720 });
  await page.goto('/');
  const comparison = page.getByRole('group', { name: 'Checkout price comparison' });
  await expect(comparison).toContainText('Quoted €34.00');
  await expect(comparison).toContainText('Checkout €41.50');
  await expect(comparison).toContainText('+€7.50');
  await expect(page.getByRole('button', { name: 'Approve €34.00' })).toBeInViewport({ ratio: 1 });
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBeTruthy();
  for (const [name, checkout] of [['Matching envelope quote', { total_eur: 12, payee: 'officedepot.example' }], ['Legacy binder cart', undefined]]) {
    const unchanged = await request.post(`${api}/evaluate-cart`, { data: {
      merchant: 'Office Depot', merchant_domain: 'officedepot.example',
      items: [{ name, price_eur: 12, qty: 1 }], checkout,
    } });
    expect(unchanged.ok()).toBeTruthy();
    await page.getByRole('button', { name: new RegExp(name) }).click();
    await expect(comparison).toHaveCount(0);
  }
});
