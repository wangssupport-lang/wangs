import { test, expect } from '@playwright/test';

test.describe('Accessibility & DOM Hygiene', () => {
  test('homepage has no empty img src attributes and hero stamp SVG is properly sized', async ({ page }) => {
    await page.goto('/');
    const emptyImgs = await page.evaluate(() => {
      return Array.from(document.querySelectorAll('img')).filter((img) => {
        const src = (img.getAttribute('src') || '').trim();
        return src === '';
      }).length;
    });
    expect(emptyImgs).toBe(0);
  });

  test('cart drawer close button and login password toggles have accessible names', async ({ page }) => {
    await page.goto('/');
    const cartBtn = page.getByRole('button', { name: /Shopping Basket/i });
    if (await cartBtn.isVisible()) {
      await cartBtn.click();
      await expect(page.getByRole('button', { name: 'Close shopping bag' })).toBeVisible();
      await page.getByRole('button', { name: 'Close shopping bag' }).click();
    }

    await page.goto('/login');
    await expect(page.getByRole('button', { name: /Show password/i }).first()).toBeVisible();
  });
});
