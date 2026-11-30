import { test, expect } from '@playwright/test';
import { attachPageMonitors, getHorizontalOverflow } from '../fixtures/nav.js';

const PUBLIC_ROUTES = ['/', '/products', '/brands', '/get-it-today', '/gift-boxes', '/login', '/contact', '/refunds'];

test.describe('Responsive Layout & Performance', () => {
  for (const route of PUBLIC_ROUTES) {
    test(`no horizontal overflow or 500s on ${route}`, async ({ page }) => {
      const { consoleErrors, failedRequests } = attachPageMonitors(page);
      await page.goto(route);
      await page.waitForLoadState('domcontentloaded');

      const overflow = await getHorizontalOverflow(page);
      expect(overflow.overflowPx).toBeLessThanOrEqual(2);
      expect(consoleErrors).toEqual([]);
      expect(failedRequests).toEqual([]);
    });
  }

  test('collects Web Vitals / navigation timing on homepage', async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('load');

    const perf = await page.evaluate(() => {
      const nav = performance.getEntriesByType('navigation')[0];
      const fcp = performance.getEntriesByName('first-contentful-paint')[0];
      const resources = performance.getEntriesByType('resource');
      const jsBytes = resources
        .filter((r) => r.initiatorType === 'script' || r.name.endsWith('.js'))
        .reduce((acc, r) => acc + (r.transferSize || 0), 0);
      return {
        domContentLoadedMs: nav ? Math.round(nav.domContentLoadedEventEnd) : null,
        loadMs: nav ? Math.round(nav.loadEventEnd) : null,
        fcpMs: fcp ? Math.round(fcp.startTime) : null,
        jsTransferKb: Math.round(jsBytes / 1024),
      };
    });
    expect(perf.domContentLoadedMs).not.toBeNull();
    expect(perf.domContentLoadedMs).toBeLessThan(15000);
  });
});
