import { expect, test } from '@playwright/test';
import { mkdir } from 'node:fs/promises';

const api = 'http://127.0.0.1:8011';
// Test setup acts as the approver; the dashboard itself gets the token from the dev proxy.
const approver = { 'X-Approver-Token': 'playwright-approver' };

async function submitCart(request, { merchant, domain, name, price, marketPrice }) {
  const response = await request.post(`${api}/evaluate-cart`, { data: {
    agent_id: 'office-agent', merchant, merchant_domain: domain,
    items: [{ name, price_eur: price, market_price_eur: marketPrice, qty: 1, category: 'office supplies' }],
  } });
  expect(response.ok()).toBeTruthy();
  return response.json();
}

test.beforeEach(async ({ request }) => { expect((await request.post(`${api}/reset`, { headers: approver })).ok()).toBeTruthy(); });

test('suspected scam shows the backend warnings and can be blocked for future orders', async ({ page, request }) => {
  const shop = { merchant: 'Office Depot Deals', domain: '0fficedepot-deals.shop', name: '100 blue pens', price: 9, marketPrice: 34 };
  expect((await submitCart(request, shop)).decision).toBe('refused');
  await page.setViewportSize({ width: 1280, height: 720 });
  await page.goto('/');
  const purchase = page.locator('.order').filter({ hasText: shop.name });
  await expect(purchase.getByText('Suspected scam', { exact: true })).toBeVisible();
  await expect(purchase.getByRole('heading', { name: 'Shop warning signs' })).toBeVisible();
  await expect(purchase.getByText(/below the usual/)).toBeVisible();
  await expect(purchase.getByRole('button', { name: 'Trust this shop' })).toHaveCount(0);
  await expect(purchase.getByRole('button', { name: 'Block this shop' })).toBeInViewport({ ratio: 1 });
  await mkdir('.impeccable/review', { recursive: true });
  await page.screenshot({ path: '.impeccable/review/shop-projector.png', animations: 'disabled' });
  await purchase.getByRole('button', { name: 'Block this shop' }).click();
  await expect(purchase.getByText('Blocked shop', { exact: true })).toBeVisible();
  await expect(purchase.getByRole('button', { name: 'Block this shop' })).toHaveCount(0);
  const shops = page.locator('.shops');
  await expect(shops.getByText(shop.domain, { exact: true })).not.toBeVisible();
  await shops.locator('summary').click();
  await expect(shops.getByRole('listitem').filter({ hasText: shop.domain })).toContainText('Blocked shop');
  const retry = await submitCart(request, { ...shop, name: 'Another pen pack' });
  expect(retry.decision).toBe('refused');
  expect(retry.reasons).toContain(`You blocked ${shop.domain}`);
  const shopEntry = shops.getByRole('listitem').filter({ hasText: shop.domain });
  await shopEntry.getByRole('button', { name: `Unblock ${shop.domain}` }).click();
  await expect(shopEntry).toContainText('Trusted');
  await expect(shopEntry.getByRole('button', { name: /Unblock/ })).toHaveCount(0);
});

test('trusting a clean new shop leaves its held purchase open and applies to the next cart', async ({ page, request }) => {
  const shop = { merchant: 'Paperclip Store', domain: 'paperclip-store.example', name: 'Office paper', price: 12, marketPrice: 12 };
  expect((await submitCart(request, shop)).decision).toBe('held');
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/');
  const purchase = page.locator('.order').filter({ hasText: shop.name });
  await expect(purchase.getByText('New shop', { exact: true })).toBeVisible();
  await mkdir('.impeccable/review', { recursive: true });
  await page.screenshot({ path: '.impeccable/review/shop-mobile.png', fullPage: true, animations: 'disabled' });
  await purchase.getByRole('button', { name: 'Trust this shop' }).click();
  await expect(purchase.getByText('Trusted', { exact: true })).toBeVisible();
  await expect(purchase.getByRole('button', { name: 'Block this shop' })).toHaveCount(0);
  await expect(purchase.getByRole('button', { name: 'Approve €12.00' })).toBeVisible();
  const next = await submitCart(request, { ...shop, name: 'Office folders' });
  expect(next.decision).toBe('captured');
  await expect(page.locator('.order').filter({ hasText: 'Office folders' }).getByText('Paid automatically')).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBeTruthy();
});
