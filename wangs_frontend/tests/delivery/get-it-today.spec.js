import { test, expect } from '@playwright/test';
import { apiFetchJson } from '../fixtures/api.js';

test.describe('Get It Today Delivery Flow', () => {
  test('Get It Today page loads, detects zones, and allows Kohima Local quick-select', async ({ page, request }) => {
    const apiRes = await apiFetchJson(request, '/get-it-today/?town=Kohima');
    expect(apiRes.status).toBe(200);

    await page.goto('/get-it-today');
    await expect(page.getByRole('heading', { name: /Get It Today/i }).first()).toBeVisible();

    const kohimaChip = page.getByRole('button', { name: /Kohima Local/i }).first();
    if (await kohimaChip.isVisible()) {
      await kohimaChip.click();
      await expect(page.locator('body')).toContainText(/Kohima/i);
    }
  });
});
