/** HTTP client for panel API (same-origin, session cookie). */
const API = '';

async function apiFetch(path, method = 'GET', body = null) {
  try {
    const opts = { method, headers: { 'Content-Type': 'application/json' } };
    if (body) opts.body = JSON.stringify(body);
    const r = await fetch(API + path, opts);
    if (r.status === 401) {
      window.location.href = '/login';
      return { success: false, message: 'Unauthorized' };
    }
    return await r.json();
  } catch (e) {
    return { success: false, message: e.message };
  }
}
