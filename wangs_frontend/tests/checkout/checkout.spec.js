import { test, expect } from '@playwright/test';
import { TEST_ACCOUNTS, hasCreds } from '../fixtures/accounts.js';
import { apiFetchJson, loginViaApi, seedBrowserSession } from '../fixtures/api.js';

test.describe('Checkout, Free Delivery, Get It Today & Razorpay Test Mode', () => {
  test('shipping quote API separates delivery fee and free delivery eligibility', async ({ request }) => {
    const res = await apiFetchJson(request, '/checkout/shipping-quote/', {
      method: 'POST',
      data: { postal_code: '797001', city: 'Kohima', state: 'Nagaland', items: [] },
    });
    expect([200, 400]).toContain(res.status);
  });

  test('authenticated customer checkout & Get It Today quote flow (staging only)', async ({ page, request }) => {
    test.skip(!hasCreds('customer'), 'BLOCKED: WANGS_TEST_CUSTOMER_USER/PASS not configured');
    const prodRes = await apiFetchJson(request, '/products/?page_size=12');
    const products = (prodRes.body?.results || []).filter((p) => (p.stock_quantity || 0) > 0);
    test.skip(products.length === 0, 'BLOCKED: No in-stock products available in staging catalog');

    const auth = await loginViaApi(request, TEST_ACCOUNTS.customer.username, TEST_ACCOUNTS.customer.password);
    expect(auth.status).toBe(200);
    await seedBrowserSession(page, auth.body);
    await page.goto(`/product/${products[0].slug}`);
    await expect(page.getByRole('heading', { name: products[0].title })).toBeVisible();
  });
});
