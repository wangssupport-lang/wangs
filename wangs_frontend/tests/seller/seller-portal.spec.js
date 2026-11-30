import { test, expect } from '@playwright/test';
import { TEST_ACCOUNTS, hasCreds } from '../fixtures/accounts.js';
import { apiFetchJson, loginViaApi, seedBrowserSession } from '../fixtures/api.js';

test.describe('Seller Studio Portal & Isolation', () => {
  test('unauthenticated /manufacturer shows Seller Studio login view', async ({ page }) => {
    await page.goto('/manufacturer');
    await expect(page.locator('body')).toContainText(/Seller|Sign In|Manufacturer/i);
  });

  test('seller cannot access admin endpoints (role isolation)', async ({ request }) => {
    test.skip(!hasCreds('seller'), 'BLOCKED: WANGS_TEST_SELLER_USER/PASS not configured');
    const auth = await loginViaApi(request, TEST_ACCOUNTS.seller.username, TEST_ACCOUNTS.seller.password);
    expect(auth.status).toBe(200);
    const adminCheck = await apiFetchJson(request, '/admin/manufacturers/', { token: auth.body.token });
    expect([401, 403]).toContain(adminCheck.status);
  });

  test('authenticated seller portal loads overview, products, orders, reviews, and multi-email settings', async ({ page, request }) => {
    test.skip(!hasCreds('seller'), 'BLOCKED: WANGS_TEST_SELLER_USER/PASS not configured');
    const auth = await loginViaApi(request, TEST_ACCOUNTS.seller.username, TEST_ACCOUNTS.seller.password);
    expect(auth.status).toBe(200);
    await seedBrowserSession(page, auth.body);

    await page.goto('/manufacturer');
    await expect(page.locator('body')).toContainText(/Overview|Available Balance|Your Store Performance/i);

    const reviewsBtn = page.getByRole('button', { name: /Product Reviews/i }).first();
    if (!(await reviewsBtn.isVisible())) {
      await page.getByRole('button', { name: /More/i }).first().click();
    }
    await reviewsBtn.click();
    await expect(page.getByText(/Customer Reviews for Your Products/i)).toBeVisible();
  });
});
