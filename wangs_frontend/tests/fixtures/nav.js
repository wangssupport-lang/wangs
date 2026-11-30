export function attachPageMonitors(page) {
  const consoleErrors = [];
  const failedRequests = [];

  page.on('console', (msg) => {
    if (msg.type() === 'error') {
      const text = msg.text();
      if (text.includes('ERR_TUNNEL_CONNECTION_FAILED')) return;
      consoleErrors.push(text);
    }
  });

  page.on('requestfailed', (req) => {
    const errText = req.failure()?.errorText || 'FAILED';
    if (errText === 'net::ERR_ABORTED') return;
    failedRequests.push({ url: req.url(), method: req.method(), error: errText });
  });

  page.on('response', (resp) => {
    if (resp.status() >= 500) {
      failedRequests.push({ url: resp.url(), method: resp.request().method(), status: resp.status() });
    }
  });

  return { consoleErrors, failedRequests };
}

export async function getHorizontalOverflow(page) {
  return page.evaluate(() => {
    const docEl = document.documentElement;
    return {
      innerWidth: window.innerWidth,
      scrollWidth: docEl.scrollWidth,
      overflowPx: Math.max(0, docEl.scrollWidth - window.innerWidth),
    };
  });
}
