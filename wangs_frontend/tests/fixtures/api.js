import { TEST_ACCOUNTS } from './accounts.js';

export async function apiFetchJson(request, path, options = {}) {
  const url = path.startsWith('http')
    ? path
    : `${TEST_ACCOUNTS.apiBaseUrl.replace(/\/$/, '')}${path.startsWith('/') ? path : `/${path}`}`;
  const resp = await request.fetch(url, {
    method: options.method || 'GET',
    headers: {
      'Content-Type': 'application/json',
      ...(options.token ? { Authorization: `Bearer ${options.token}` } : {}),
      ...(options.headers || {}),
    },
    data: options.data,
  });
  let body = null;
  try {
    body = await resp.json();
  } catch {
    body = null;
  }
  return { status: resp.status(), ok: resp.ok(), body };
}

export async function loginViaApi(request, username, password) {
  const res = await apiFetchJson(request, '/auth/login/', {
    method: 'POST',
    data: { username, password },
  });
  return res;
}

export async function seedBrowserSession(page, authPayload) {
  await page.addInitScript((payload) => {
    if (payload?.token) localStorage.setItem('wangs_token', payload.token);
    if (payload?.refresh) localStorage.setItem('wangs_refresh_token', payload.refresh);
    if (payload?.user) localStorage.setItem('wangs_user', JSON.stringify(payload.user));
    if (payload?.manufacturer_profile) {
      localStorage.setItem('wangs_mfg_profile', JSON.stringify(payload.manufacturer_profile));
    }
  }, authPayload);
}
