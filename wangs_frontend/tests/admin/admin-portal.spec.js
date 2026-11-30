import { test, expect } from '@playwright/test';
import { TEST_ACCOUNTS, hasCreds } from '../fixtures/accounts.js';
import { apiFetchJson, loginViaApi, seedBrowserSession } from '../fixtures/api.js';

test.describe('Admin Portal Governance & Safety', () => {
  test('unauthenticated /wangsadminspace blocks admin API calls', async ({ request }) => {
    const res = await apiFetchJson(request, '/admin/manufacturers/');
    expect([401, 403]).toContain(res.status);
  });

  test('authenticated staging admin can view Brand Sellers, Customer Reviews, and System Audit Trail', async ({ page, request }) => {
    test.skip(!hasCreds('admin'), 'BLOCKED: WANGS_TEST_ADMIN_USER/PASS not configured');
    const auth = await loginViaApi(request, TEST_ACCOUNTS.admin.username, TEST_ACCOUNTS.admin.password);
    expect(auth.status).toBe(200);
    await seedBrowserSession(page, auth.body);

    await page.goto('/wangsadminspace');
    await expect(page.locator('body')).toContainText(/Dashboard|Marketplace Volume Stats|ADMIN PORTAL/i);

    const openAdminTab = async (nameRegex) => {
      const btn = page.getByRole('button', { name: nameRegex }).first();
      await page.waitForTimeout(250);
      const box = await btn.boundingBox();
      if (!box || box.x < 0) {
        await page.locator('header button').first().click();
        await page.waitForTimeout(250);
      }
      await btn.click();
    };

    await openAdminTab(/Brand Sellers/i);
    await openAdminTab(/Customer Reviews/i);
    await expect(page.getByText(/All Customer Reviews/i)).toBeVisible();

    await openAdminTab(/System Audit Trail/i);
    await expect(page.getByText(/Seller, Customer & System Audit Trail/i)).toBeVisible();
  });
});
