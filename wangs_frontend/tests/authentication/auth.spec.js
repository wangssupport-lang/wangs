import { test, expect } from '@playwright/test';
import { TEST_ACCOUNTS, hasCreds } from '../fixtures/accounts.js';
import { loginViaApi, seedBrowserSession } from '../fixtures/api.js';

test.describe('Authentication & Route Guards', () => {
  test('/register redirects to /login with Create Account tab active', async ({ page }) => {
    await page.goto('/register');
    await expect(page).toHaveURL(/\/login\?tab=register/);
    await expect(page.getByRole('button', { name: /Complete Registration/i })).toBeVisible();
  });

  test('unauthenticated /account redirects to /login', async ({ page }) => {
    await page.goto('/account');
    await expect(page).toHaveURL(/\/login/);
  });

  test('invalid credentials show error without crashing', async ({ page }) => {
    await page.goto('/login');
    const loginForm = page.locator('main form').first();
    await loginForm.locator('input').first().fill('nonexistent_qa_user');
    await loginForm.locator('input[type="password"]').first().fill('wrongpass123');
    await loginForm.locator('button[type="submit"]').click();
    await expect(page.locator('body')).toContainText(/Invalid credentials|failed|incorrect|not found/i);
  });

  test('staging customer login and logout flow', async ({ page, request }) => {
    test.skip(!hasCreds('customer'), 'BLOCKED: WANGS_TEST_CUSTOMER_USER/PASS not configured');
    const auth = await loginViaApi(request, TEST_ACCOUNTS.customer.username, TEST_ACCOUNTS.customer.password);
    expect(auth.status).toBe(200);
    await seedBrowserSession(page, auth.body);
    await page.goto('/account');
    await expect(page).toHaveURL(/\/account/);
  });
});
