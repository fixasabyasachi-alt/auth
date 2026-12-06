/** SynDex Auth Platform — Dashboard JS (Wisbyte-style) */

var AP_USER = window.INITIAL_USER || null;
window.AP_USER = AP_USER;
let apActiveAppId = localStorage.getItem('ap-active-app-id') || null;
let apAppsList = [];
let apAppSearchQuery = '';
let apActiveIntegrationTab = 'csharp';
const AP = '/api/auth-platform';
const _apGetCache = new Map();
const _AP_CACHE_TTL_MS = 180000;
window.apClearApiCache = function () { _apGetCache.clear(); };
// Pre-warm GET cache from server-injected initial payload for 0ms instant navigation
try {
  const _nowTs = Date.now();
  if (Array.isArray(window.INITIAL_APPS)) {
    _apGetCache.set('/applications', { ts: _nowTs, data: { success: true, data: window.INITIAL_APPS, applications: window.INITIAL_APPS } });
  }
  if (Array.isArray(window.INITIAL_PLANS) && window.INITIAL_PLANS.length) {
    _apGetCache.set('/plans', { ts: _nowTs, data: { success: true, plans: window.INITIAL_PLANS, subscription: (window.INITIAL_USER && window.INITIAL_USER.subscription) || {} } });
  }
  if (Array.isArray(window.INITIAL_TICKETS)) {
    const _openCnt = window.INITIAL_TICKETS.filter(t => (t.status || 'open').toLowerCase() !== 'closed').length;
    _apGetCache.set('/tickets', { ts: _nowTs, data: { success: true, data: window.INITIAL_TICKETS, open_count: _openCnt } });
  }
  if (window.INITIAL_OWNER_POLICY && typeof window.INITIAL_OWNER_POLICY === 'object') {
    _apGetCache.set('/owner-controls', { ts: _nowTs, data: { success: true, policy: window.INITIAL_OWNER_POLICY } });
  }
  if (window.INITIAL_DASH && typeof window.INITIAL_DASH === 'object') {
    const _d = window.INITIAL_DASH;
    if (_d.sdk_languages) _apGetCache.set('/sdk/languages', { ts: _nowTs, data: _d.sdk_languages });
    if (_d.variables) _apGetCache.set('/variables', { ts: _nowTs, data: _d.variables });
    if (_d.security_rules) _apGetCache.set('/security-rules', { ts: _nowTs, data: _d.security_rules });
    if (_d.files) _apGetCache.set('/files', { ts: _nowTs, data: _d.files });
    if (_d.anti_crack) _apGetCache.set('/anti-crack', { ts: _nowTs, data: _d.anti_crack });
  }
} catch (_) {}

function apGetServerUrl() {
  if (typeof window !== 'undefined' && window.location && window.location.origin) {
    const orig = window.location.origin.trim().replace(/\/+$/, '');
    if (orig.startsWith('http') && !orig.includes('localhost') && !orig.includes('127.0.0.1')) {
      return orig;
    }
  }
  return (window.ELITE_SERVER_URL || (typeof window !== 'undefined' && window.location ? window.location.origin : '')).replace(/\/+$/, '');
}

// ── API helper ────────────────────────────────────────────────────────────────
async function apFetch(path, method = 'GET', body = null) {
  try {
    let opts = {};
    if (typeof method === 'object' && method !== null) {
      opts = Object.assign({}, method);
      if (!opts.headers) opts.headers = {};
      if (!opts.headers['Content-Type'] && !(opts.body instanceof FormData)) {
        opts.headers['Content-Type'] = 'application/json';
      }
      if (opts.body && typeof opts.body === 'object' && !(opts.body instanceof FormData)) {
        opts.body = JSON.stringify(opts.body);
      }
    } else {
      opts = { method: (method || 'GET').toUpperCase(), headers: { 'Content-Type': 'application/json' } };
      if (body !== null && body !== undefined) {
        opts.body = typeof body === 'string' ? body : JSON.stringify(body);
      }
    }
    const reqMethod = (opts.method || 'GET').toUpperCase();
    const isCacheableGet = reqMethod === 'GET' && !path.startsWith('/tickets/') && !path.includes('nocache');
    if (isCacheableGet) {
      const hit = _apGetCache.get(path);
      if (hit && (Date.now() - hit.ts) < _AP_CACHE_TTL_MS) {
        return hit.data;
      }
    } else if (reqMethod !== 'GET') {
      _apGetCache.clear();
    }
    let timeoutId = null;
    if (!opts.signal && typeof AbortController !== 'undefined') {
      const ctrl = new AbortController();
      opts.signal = ctrl.signal;
      timeoutId = setTimeout(() => ctrl.abort(), 8500);
    }
    const r = await fetch(AP + path, opts).finally(() => {
      if (timeoutId) clearTimeout(timeoutId);
    });
    if (r.status === 401) { window.location.href = '/login'; return { success: false }; }
    const parsed = await r.json().catch(() => ({ success: false, message: 'Parse error' }));
    if (parsed && parsed.force_logout) {
      try {
        localStorage.removeItem('ap-active-app-id');
        sessionStorage.clear();
      } catch (_) {}
      window.location.replace(parsed.redirect || '/login?kicked=spam');
      return parsed;
    }
    if (isCacheableGet && parsed && parsed.success) {
      _apGetCache.set(path, { ts: Date.now(), data: parsed });
    }
    return parsed;
  } catch (e) {
    console.error('apFetch error:', e);
    return { success: false, message: e.message };
  }
}

// ── Toast ─────────────────────────────────────────────────────────────────────
function apToast(msg, type = 'success') {
  const wrap = document.getElementById('ap-toasts');
  if (!wrap) return;
  const t = document.createElement('div');
  t.className = `ap-toast ap-toast-${type}`;
  t.textContent = msg;
  wrap.appendChild(t);
  setTimeout(() => t.remove(), 3500);
}

// ── Custom Cyberpunk Confirmation Dialog ──────────────────────────────────────
function apConfirm(options) {
  if (typeof options === 'string') {
    options = { message: options };
  }

  const {
    title = 'Confirm Action',
    message = 'Are you sure you want to proceed?',
    confirmText = 'Confirm',
    cancelText = 'Cancel',
    type = 'warning', // 'warning' | 'danger' | 'purple' | 'success'
    icon = null
  } = options || {};

  return new Promise((resolve) => {
    let overlay = document.getElementById('ap-custom-confirm-overlay');
    if (!overlay) {
      overlay = document.createElement('div');
      overlay.id = 'ap-custom-confirm-overlay';
      overlay.className = 'ap-confirm-backdrop';
      document.body.appendChild(overlay);
    }

    let iconSvg = icon;
    let badgeBg = 'rgba(245, 158, 11, 0.15)';
    let badgeBorder = 'rgba(245, 158, 11, 0.35)';
    let badgeColor = '#fbbf24';
    let btnGradient = 'linear-gradient(135deg, #f59e0b 0%, #d97706 100%)';
    let btnColor = '#000000';
    let btnGlow = 'rgba(245, 158, 11, 0.35)';

    if (type === 'danger') {
      badgeBg = 'rgba(239, 68, 68, 0.15)';
      badgeBorder = 'rgba(239, 68, 68, 0.35)';
      badgeColor = '#f87171';
      btnGradient = 'linear-gradient(135deg, #ef4444 0%, #dc2626 100%)';
      btnColor = '#ffffff';
      btnGlow = 'rgba(239, 68, 68, 0.4)';
      if (!iconSvg) {
        iconSvg = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="24" height="24"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/><line x1="10" y1="11" x2="10" y2="17"/><line x1="14" y1="11" x2="14" y2="17"/></svg>`;
      }
    } else if (type === 'purple') {
      badgeBg = 'rgba(239, 68, 68, 0.15)';
      badgeBorder = 'rgba(239, 68, 68, 0.35)';
      badgeColor = '#ff4d6d';
      btnGradient = 'linear-gradient(135deg, #ef233c 0%, #7e22ce 100%)';
      btnColor = '#ffffff';
      btnGlow = 'rgba(239, 68, 68, 0.4)';
      if (!iconSvg) {
        iconSvg = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="24" height="24"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>`;
      }
    } else { // warning
      if (!iconSvg) {
        iconSvg = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="24" height="24"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>`;
      }
    }

    overlay.innerHTML = `
      <div class="ap-confirm-modal" role="dialog" aria-modal="true">
        <div style="display:flex; gap:16px; align-items:flex-start;">
          <div style="width:48px; height:48px; min-width:48px; border-radius:14px; background:${badgeBg}; border:1px solid ${badgeBorder}; color:${badgeColor}; display:flex; align-items:center; justify-content:center; box-shadow:0 0 24px ${badgeBg};">
            ${iconSvg}
          </div>
          <div style="flex:1;">
            <h3 style="font-size:18px; font-weight:800; color:#ffffff; margin:0 0 6px 0; letter-spacing:-0.2px;">
              ${apEsc(title)}
            </h3>
            <p style="font-size:13.5px; color:#cbd5e1; line-height:1.55; margin:0; word-break:break-word;">
              ${apEsc(message)}
            </p>
          </div>
        </div>

        <div style="display:flex; justify-content:flex-end; gap:10px; margin-top:24px; padding-top:18px; border-top:1px solid rgba(239,68,68,0.18);">
          <button type="button" id="ap-confirm-cancel-btn" style="padding:10px 20px; font-size:13.5px; font-weight:700; border-radius:10px; background:rgba(255,255,255,0.06); border:1px solid rgba(255,255,255,0.14); color:#94a3b8; cursor:pointer; transition:all 0.18s ease;">
            ${apEsc(cancelText)}
          </button>
          <button type="button" id="ap-confirm-ok-btn" style="padding:10px 22px; font-size:13.5px; font-weight:800; border-radius:10px; background:${btnGradient}; color:${btnColor}; border:none; cursor:pointer; box-shadow:0 4px 18px ${btnGlow}; transition:all 0.18s ease; display:flex; align-items:center; gap:6px;">
            ${apEsc(confirmText)}
          </button>
        </div>
      </div>
    `;

    overlay.style.display = 'flex';

    const okBtn = document.getElementById('ap-confirm-ok-btn');
    const cancelBtn = document.getElementById('ap-confirm-cancel-btn');

    if (okBtn) {
      setTimeout(() => okBtn.focus(), 50);
      okBtn.onmouseenter = () => { okBtn.style.transform = 'translateY(-1px)'; };
      okBtn.onmouseleave = () => { okBtn.style.transform = 'translateY(0)'; };
    }
    if (cancelBtn) {
      cancelBtn.onmouseenter = () => { cancelBtn.style.background = 'rgba(255,255,255,0.12)'; cancelBtn.style.color = '#ffffff'; };
      cancelBtn.onmouseleave = () => { cancelBtn.style.background = 'rgba(255,255,255,0.06)'; cancelBtn.style.color = '#94a3b8'; };
    }

    const cleanup = () => {
      overlay.style.display = 'none';
      overlay.innerHTML = '';
      window.removeEventListener('keydown', keyHandler);
    };

    const handleConfirm = () => {
      cleanup();
      resolve(true);
    };

    const handleCancel = () => {
      cleanup();
      resolve(false);
    };

    const keyHandler = (e) => {
      if (e.key === 'Escape') {
        e.preventDefault();
        handleCancel();
      } else if (e.key === 'Enter') {
        e.preventDefault();
        handleConfirm();
      }
    };

    okBtn.onclick = handleConfirm;
    cancelBtn.onclick = handleCancel;
    overlay.onclick = (e) => {
      if (e.target === overlay) handleCancel();
    };
    window.addEventListener('keydown', keyHandler);
  });
}
window.apConfirm = apConfirm;

// ── Escape ────────────────────────────────────────────────────────────────────
function apEsc(s) {
  return String(s || '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}
function apAttr(s) { return String(s || '').replace(/"/g,'&quot;'); }

// ── Modal helpers ─────────────────────────────────────────────────────────────
function apOpenModal(id) { document.getElementById(id)?.classList.remove('hidden'); }
function apCloseModal(id) { document.getElementById(id)?.classList.add('hidden'); }

// ── Badge helpers ─────────────────────────────────────────────────────────────
function roleBadge(role) {
  const map = { superadmin: 'ap-badge-red', admin: 'ap-badge-gold', reseller: 'ap-badge-blue', free_user: 'ap-badge-gray' };
  const label = role === 'superadmin' ? 'OWNER' : (role === 'admin' ? 'MANAGER' : (role === 'free_user' ? 'FREE' : role));
  return `<span class="ap-badge ${map[role] || 'ap-badge-gray'}">${apEsc(label)}</span>`;
}
function planBadge(plan) {
  const map = { Business: 'ap-badge-red', Enterprise: 'ap-badge-red', Basic: 'ap-badge-blue', Free: 'ap-badge-gray' };
  return `<span class="ap-badge ${map[plan] || 'ap-badge-gray'}">${apEsc(plan)}</span>`;
}
function credBadge(c) {
  if (c.banned) return `<span class="ap-badge ap-badge-red">Banned</span>`;
  if (!c.active) return `<span class="ap-badge ap-badge-gray">Paused</span>`;
  return `<span class="ap-badge ap-badge-green">Active</span>`;
}

// ── Navigation ────────────────────────────────────────────────────────────────
const AP_PAGES = {
  dashboard:        { title: 'Dashboard',       bc: 'Overview' },
  applications:     { title: 'Applications',    bc: 'Applications' },
  files:            { title: 'Files & Loaders', bc: 'Files' },
  'discord-bot':    { title: 'Discord Bot Manager', bc: 'Discord Bot' },
  'telegram-bot':   { title: 'Telegram Bot Manager', bc: 'Telegram Bot' },
  variables:        { title: 'Variables Management', bc: 'Variables' },
  'security-rules': { title: 'Blacklists & Whitelists', bc: 'Security Rules' },
  'anti-crack':     { title: 'Anti-Crack & Auto-Blacklist Shield', bc: 'Anti-Crack Shield' },
  'owner-controls': { title: 'Owner Maintenance & Global Notices', bc: 'Maintenance & Notices' },
  'promo-claims':   { title: 'Free Seller Plan Claims', bc: 'Free Plan Claims' },
  credentials:      { title: 'Create User',     bc: 'Create User' },
  keys:             { title: 'Licenses',        bc: 'Licenses' },
  webhooks:         { title: 'Webhooks',        bc: 'Webhooks' },
  apikeys:          { title: 'Developer API Keys', bc: 'API Keys' },
  examples:         { title: 'Website Integration & Docs', bc: 'Docs & Examples' },
  sdk:              { title: 'SDK & API',       bc: 'SDK' },
  'ap-integration': { title: 'Integration',     bc: 'Integration' },
  'create-account': { title: 'Create Account & Sub-Users', bc: 'Create Account' },
  'platform-users': { title: 'Create Account & Sub-Users',  bc: 'Create Account' },
  settings:         { title: 'Account Settings', bc: 'Settings' },
  team:             { title: 'Team Access',     bc: 'Team Access' },
  plans:            { title: 'Subscription Plans', bc: 'Plans' },
  tickets:          { title: 'Support & Billing Tickets', bc: 'Tickets' },
  'ticket-history': { title: 'Closed Ticket History', bc: 'History' }
};
let apCurrentPage = 'dashboard';

function apCloseMobileMenu() {
  const sb = document.getElementById('ap-sb');
  const bd = document.getElementById('ap-sb-backdrop');
  if (sb) sb.classList.remove('open');
  if (bd) bd.classList.remove('open');
  document.body.classList.remove('ap-mobile-nav-open');
}
window.apCloseMobileMenu = apCloseMobileMenu;

function apToggleMobileMenu() {
  const sb = document.getElementById('ap-sb');
  const bd = document.getElementById('ap-sb-backdrop');
  if (!sb) return;
  sb.classList.remove('collapsed');
  const next = !sb.classList.contains('open');
  sb.classList.toggle('open', next);
  if (bd) bd.classList.toggle('open', next);
  document.body.classList.toggle('ap-mobile-nav-open', next);
}
window.apToggleMobileMenu = apToggleMobileMenu;

function apNav(page, el) {
  apCloseMobileMenu();
  if (el) {
    document.querySelectorAll('.ap-nav-item').forEach(i => i.classList.remove('active'));
    el.classList.add('active');
  }
  apCurrentPage = page;
  window.apCurrentPage = page;
  sessionStorage.setItem('ap-current-view', 'page');
  sessionStorage.setItem('ap-current-page', page);
  sessionStorage.removeItem('ap-active-app-id');
  sessionStorage.removeItem('ap-active-app-tab');
  try {
    const cleanUrl = `/dashboard/${page}`;
    if (window.location.pathname !== cleanUrl || window.location.hash) {
      history.replaceState(null, '', cleanUrl);
    }
  } catch (e) {}

  if (!AP_USER?.is_team_member) {
    document.getElementById('ap-sb-app-workspace')?.style.setProperty('display', 'none');
  }

  const cfg = AP_PAGES[page] || { title: page, bc: page };
  document.getElementById('ap-page-title').textContent = cfg.title;
  document.getElementById('ap-bc-current').textContent = cfg.bc;
  apRenderPage(page);
}

let _apRenderToken = 0;
async function apRenderPage(page) {
  const c = document.getElementById('ap-content');
  if (!c) return;
  const myToken = ++_apRenderToken;
  const instantPages = new Set(['applications', 'plans', 'tickets', 'ticket-history', 'examples', 'ap-integration', 'settings', 'owner-controls', 'variables', 'security-rules', 'sdk', 'files', 'anti-crack']);
  let spinnerTimer = null;
  if (!instantPages.has(page)) {
    spinnerTimer = setTimeout(() => {
      if (myToken === _apRenderToken && c.dataset.renderedPage !== page) {
        c.innerHTML = `<div class="ap-loading"><div class="ap-spinner"></div></div>`;
      }
    }, 480);
  }
  c.dataset.renderedPage = '';
  try {
    switch (page) {
      case 'dashboard':      await apDashboard(); break;
      case 'applications':   await apApps(); break;
      case 'credentials':    await apCreds(); break;
      case 'keys':           await apKeys(); break;
      case 'webhooks':       await apWebhooks(); break;
      case 'apikeys':        await apApiKeys(); break;
      case 'examples':       apExamples(); break;
      case 'sdk':            await apSdk(); break;
      case 'files':          await apFilesPage(); break;
      case 'discord-bot':    await apDiscordBotPage(); break;
      case 'telegram-bot':   await apTelegramBotPage(); break;
      case 'variables':      await apVariablesPage(); break;
      case 'security-rules': await apSecurityRulesPage(); break;
      case 'anti-crack':
        if (AP_USER?.role !== 'superadmin') {
          if (spinnerTimer) clearTimeout(spinnerTimer);
          apNav('applications', document.querySelector('.ap-nav-item[data-page="applications"]'));
          return;
        }
        await apAntiCrackPage();
        break;
      case 'owner-controls':
        if (AP_USER?.role !== 'superadmin') {
          if (spinnerTimer) clearTimeout(spinnerTimer);
          apNav('applications', document.querySelector('.ap-nav-item[data-page="applications"]'));
          return;
        }
        await window.apOwnerControlsPage();
        break;
      case 'promo-claims':
        if (AP_USER?.role !== 'superadmin') {
          if (spinnerTimer) clearTimeout(spinnerTimer);
          apNav('applications', document.querySelector('.ap-nav-item[data-page="applications"]'));
          return;
        }
        await window.apPromoClaimsPage();
        break;
      case 'ap-integration': apIntegration(); break;
      case 'create-account':
      case 'platform-users': await apPlatformUsers(); break;
      case 'settings':       apSettings(); break;
      case 'team':           await apTeam(); break;
      case 'plans':          await apPlansPage(); break;
      case 'tickets':        await apTicketsPage(); break;
      case 'ticket-history': await apTicketHistoryPage(); break;
      default: c.innerHTML = `<div class="ap-empty">Page not found</div>`;
    }
    if (spinnerTimer) clearTimeout(spinnerTimer);
    c.dataset.renderedPage = page;
  } catch (err) {
    if (spinnerTimer) clearTimeout(spinnerTimer);
    console.error('Page render error:', err);
    c.innerHTML = `
      <div class="ap-card" style="padding:24px; text-align:center; max-width:500px; margin:40px auto;">
        <h3 style="color:var(--ap-red); font-size:16px; margin-bottom:8px;">Failed to load ${apEsc(page)}</h3>
        <p style="font-size:13px; color:var(--ap-muted); margin-bottom:16px;">${apEsc(err.message || 'An error occurred while loading this section.')}</p>
        <button class="ap-btn ap-btn-primary" onclick="apNav('${page}')">Retry</button>
      </div>
    `;
  }
}

async function apLogout() {
  try {
    await fetch('/api/auth/logout', { method: 'POST', credentials: 'same-origin' });
  } catch (_) {}
  try {
    localStorage.removeItem('ap-active-app-id');
    sessionStorage.clear();
  } catch (_) {}
  window.location.replace('/login');
}
// ── Dashboard ─────────────────────────────────────────────────────────────────
async function apPopulateAppSelectorDropdownOnly() {
  const select = document.getElementById('ap-active-app-select');
  if (!select) return;
  select.innerHTML = '<option value="">Select App...</option>';
  (Array.isArray(apAppsList) ? apAppsList : []).forEach(a => {
    if (!a) return;
    const opt = document.createElement('option');
    opt.value = a.id;
    opt.textContent = a.name || `App #${a.id}`;
    if (String(a.id) === String(apActiveAppId)) {
      opt.selected = true;
    }
    select.appendChild(opt);
  });
}

async function apPopulateAppSelector() {
  if (window.INITIAL_APPS && Array.isArray(window.INITIAL_APPS) && window.INITIAL_APPS.length > 0 && apAppsList.length === 0) {
    apAppsList = window.INITIAL_APPS;
    await apPopulateAppSelectorDropdownOnly();
    return;
  }
  const res = await apFetch('/applications');
  apAppsList = Array.isArray(res?.data) ? res.data : (Array.isArray(res?.applications) ? res.applications : []);
  await apPopulateAppSelectorDropdownOnly();
}

async function apSetActiveApp(appId) {
  if (!appId) {
    apActiveAppId = null;
    localStorage.removeItem('ap-active-app-id');
  } else {
    apActiveAppId = String(appId);
    localStorage.setItem('ap-active-app-id', apActiveAppId);
  }
  
  const select = document.getElementById('ap-active-app-select');
  if (select) select.value = appId || '';

  if (apCurrentPage === 'dashboard') {
    await apDashboard();
  } else if (apCurrentPage === 'ap-integration') {
    apIntegration();
  }
}

function apSearchApps(q) {
  apAppSearchQuery = q.toLowerCase().trim();
  if (apCurrentPage === 'dashboard') {
    apDashboard();
  }
}

function apToggleSecretView() {
  const input = document.getElementById('ka-app-secret');
  const btn = document.querySelector('.ka-field-btn.eye');
  if (input && btn) {
    if (input.type === 'password') {
      input.type = 'text';
      btn.textContent = 'Hide';
    } else {
      input.type = 'password';
      btn.textContent = 'Show';
    }
  }
}

function apTogglePauseMock(id) {
  let pausedApps = JSON.parse(localStorage.getItem('ap-paused-apps') || '[]');
  const sId = String(id);
  if (pausedApps.includes(sId)) {
    pausedApps = pausedApps.filter(x => x !== sId);
    apToast('Application resumed!', 'success');
  } else {
    pausedApps.push(sId);
    apToast('Application paused!', 'warning');
  }
  localStorage.setItem('ap-paused-apps', JSON.stringify(pausedApps));
  apDashboard();
}

async function apRenameAppPrompt(id, name, desc, ver) {
  const newName = prompt('Enter new application name:', name);
  if (newName && newName.trim()) {
    const res = await apFetch(`/applications/${id}/settings`, 'PUT', { name: newName.trim(), description: desc, version: ver });
    if (res.success) {
      apToast('Application renamed successfully!', 'success');
      await apPopulateAppSelector();
      if (apCurrentPage === 'dashboard') {
        await apDashboard();
      }
    } else {
      apToast(res.message, 'error');
    }
  }
}

function apRegenSecretMock() {
  apToast('Secret key regeneration requires a premium developer license tier.', 'error');
  apOpenUpgradeModal();
}

async function apDashboard() {
  const [appsRes, credsRes, keysRes] = await Promise.all([
    apFetch('/applications').catch(() => ({ data: [] })),
    apFetch('/credentials').catch(() => ({ data: [] })),
    apFetch('/keys').catch(() => ({ data: [] }))
  ]);
  const apps  = appsRes?.data  || [];
  apAppsList = apps;
  const creds = credsRes?.data || [];
  const keys  = keysRes?.data  || [];
  
  await apPopulateAppSelectorDropdownOnly();

  let activeApp = apAppsList.find(a => String(a.id) === String(apActiveAppId));
  if (!activeApp && apAppsList.length > 0) {
    activeApp = apAppsList[0];
    apActiveAppId = String(activeApp.id);
    localStorage.setItem('ap-active-app-id', apActiveAppId);
  }

  let pausedApps = JSON.parse(localStorage.getItem('ap-paused-apps') || '[]');
  const pausedAppsCount = apAppsList.filter(a => pausedApps.includes(String(a.id))).length;
  const activeAppsCount = Math.max(0, apAppsList.length - pausedAppsCount);

  let filteredApps = apAppsList;
  if (apAppSearchQuery) {
    filteredApps = apAppsList.filter(a => a.name.toLowerCase().includes(apAppSearchQuery) || (a.description && a.description.toLowerCase().includes(apAppSearchQuery)));
  }

  // ── New original dashboard layout ──
  document.getElementById('ap-content').innerHTML = `

    <!-- Welcome strip -->
    <div class="sdx-welcome-strip">
      <div class="sdx-welcome-left">
        <div class="sdx-welcome-title">Welcome back, <span>${apEsc(AP_USER?.username || 'Developer')}</span></div>
        <div class="sdx-welcome-sub">Platform overview &mdash; ${new Date().toLocaleDateString('en-GB',{weekday:'long',year:'numeric',month:'long',day:'numeric'})}</div>
      </div>
      <div class="sdx-welcome-right">
        <div class="sdx-mini-stat">
          <div class="sdx-mini-stat-val">${apps.length}</div>
          <div class="sdx-mini-stat-lbl">Apps</div>
        </div>
        <div class="sdx-mini-stat-sep"></div>
        <div class="sdx-mini-stat">
          <div class="sdx-mini-stat-val">${activeAppsCount}</div>
          <div class="sdx-mini-stat-lbl">Active</div>
        </div>
        <div class="sdx-mini-stat-sep"></div>
        <div class="sdx-mini-stat">
          <div class="sdx-mini-stat-val">${creds.length}</div>
          <div class="sdx-mini-stat-lbl">Users</div>
        </div>
        <div class="sdx-mini-stat-sep"></div>
        <div class="sdx-mini-stat">
          <div class="sdx-mini-stat-val">${keys.length}</div>
          <div class="sdx-mini-stat-lbl">Keys</div>
        </div>
        ${AP_USER?.plan === 'Free' ? `
        <button class="sdx-upgrade-pill" onclick="apOpenUpgradeModal()">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="11" height="11"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>
          Upgrade
        </button>` : `<span class="sdx-plan-badge">${apEsc(AP_USER?.plan || 'Free')}</span>`}
      </div>
    </div>

    <!-- Main body: 2 columns -->
    <div class="sdx-body-grid">

      <!-- LEFT: Credentials + Stats -->
      <div class="sdx-left-col">

        <!-- Credential panel -->
        <div class="sdx-panel">
          <div class="sdx-panel-hd">
            <div class="sdx-panel-icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
            </div>
            <div>
              <div class="sdx-panel-title">SDK Credentials</div>
              <div class="sdx-panel-sub">Copy these into your client application</div>
            </div>
          </div>

          ${activeApp ? `
          <div class="sdx-cred-table">
            <div class="sdx-cred-row">
              <div class="sdx-cred-lbl">App Name</div>
              <div class="sdx-cred-val-wrap">
                <span class="sdx-cred-val">${apEsc(activeApp.name)}</span>
                <button class="sdx-copy-btn" onclick="apCopy('${apAttr(activeApp.name)}')">Copy</button>
              </div>
            </div>
            <div class="sdx-cred-row">
              <div class="sdx-cred-lbl">Owner ID</div>
              <div class="sdx-cred-val-wrap">
                <span class="sdx-cred-val sdx-mono">${apEsc(AP_USER?.owner_id || '')}</span>
                <button class="sdx-copy-btn" onclick="apCopy('${apAttr(AP_USER?.owner_id || '')}')">Copy</button>
              </div>
            </div>
            <div class="sdx-cred-row">
              <div class="sdx-cred-lbl">Secret Key</div>
              <div class="sdx-cred-val-wrap">
                <span class="sdx-cred-val sdx-mono" id="sdx-secret-val" style="letter-spacing:2px">••••••••••••••••</span>
                <button class="sdx-copy-btn" onclick="apCopy('${apAttr(activeApp.secret)}')">Copy</button>
                <button class="sdx-eye-btn" id="sdx-eye-toggle" onclick="(function(btn){
                  const el=document.getElementById('sdx-secret-val');
                  if(el.dataset.shown){delete el.dataset.shown;el.textContent='••••••••••••••••';el.style.letterSpacing='2px';btn.textContent='Reveal';}
                  else{el.dataset.shown=1;el.textContent='${apAttr(activeApp.secret)}';el.style.letterSpacing='normal';btn.textContent='Hide';}
                })(this)">Reveal</button>
              </div>
            </div>
            <div class="sdx-cred-row">
              <div class="sdx-cred-lbl">Version</div>
              <div class="sdx-cred-val-wrap">
                <span class="sdx-cred-val sdx-mono">${apEsc(activeApp.version || '1.0.0')}</span>
                <button class="sdx-copy-btn" onclick="apCopy('${apAttr(activeApp.version || '1.0.0')}')">Copy</button>
              </div>
            </div>
          </div>
          <div class="sdx-cred-actions">
            <button class="sdx-action-btn sdx-action-warn" onclick="apRegenSecretMock()">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><polyline points="23 4 23 10 17 10"/><polyline points="1 20 1 14 7 14"/><path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"/></svg>
              Rotate Secret
            </button>
          </div>
          <div class="sdx-info-note">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="12" height="12"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>
            Keep your secret key private &mdash; never embed it in decompilable code.
          </div>
          ` : `
          <div class="sdx-no-app">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="32" height="32"><rect x="3" y="3" width="18" height="18" rx="3"/><path d="M9 9h6M9 12h6M9 15h4"/></svg>
            <p>No application selected</p>
            <span>Select or create an app on the right to get started.</span>
          </div>
          `}
        </div>

        <!-- Quick Stats row — 2x2 grid for better visibility -->
        <div class="sdx-stats-row">
          <div class="sdx-stat-tile">
            <div class="sdx-stat-ico" style="background:rgba(59,130,246,.12);color:#3b82f6">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M9 9h6M9 12h6M9 15h4"/></svg>
            </div>
            <div class="sdx-stat-info">
              <div class="sdx-stat-n">${apps.length}</div>
              <div class="sdx-stat-l">Total Apps</div>
            </div>
          </div>
          <div class="sdx-stat-tile">
            <div class="sdx-stat-ico" style="background:rgba(34,197,94,.10);color:#22c55e">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16"><polyline points="20 6 9 17 4 12"/></svg>
            </div>
            <div class="sdx-stat-info">
              <div class="sdx-stat-n">${activeAppsCount}</div>
              <div class="sdx-stat-l">Running</div>
            </div>
          </div>
          <div class="sdx-stat-tile">
            <div class="sdx-stat-ico" style="background:rgba(239,68,68,.10);color:#ef4444">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/></svg>
            </div>
            <div class="sdx-stat-info">
              <div class="sdx-stat-n">${creds.length}</div>
              <div class="sdx-stat-l">Total Users</div>
            </div>
          </div>
          <div class="sdx-stat-tile">
            <div class="sdx-stat-ico" style="background:rgba(251,191,36,.10);color:#fbbf24">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
            </div>
            <div class="sdx-stat-info">
              <div class="sdx-stat-n">${keys.length}</div>
              <div class="sdx-stat-l">License Keys</div>
            </div>
          </div>
        </div>
      </div>

      <!-- RIGHT: Applications as card boxes -->
      <div class="sdx-right-col">
        <div class="sdx-panel sdx-apps-panel">
          <div class="sdx-apps-hd">
            <div>
              <div class="sdx-panel-title">My Applications</div>
              <div class="sdx-panel-sub">Click a card to select &bull; Double-click to activate</div>
            </div>
            <button class="sdx-create-btn" onclick="apOpenAppModal()">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="13" height="13"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
              New App
            </button>
          </div>

          <div class="sdx-app-grid">
            ${filteredApps.length === 0 ? `
              <div class="sdx-empty-apps">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="48" height="48"><rect x="2" y="3" width="20" height="14" rx="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/></svg>
                <p>${apAppSearchQuery ? 'No apps match your search.' : 'No applications yet.'}</p>
                <span>${apAppSearchQuery ? '' : 'Click New App above to create your first application.'}</span>
              </div>
            ` : filteredApps.map(a => {
              const isSelected = String(a.id) === String(apActiveAppId);
              const isPaused   = pausedApps.includes(String(a.id));
              const initials   = a.name.substring(0,2).toUpperCase();
              return `
              <div class="sdx-app-card ${isSelected ? 'sdx-app-card-active' : ''}" ondblclick="apSetActiveApp(${a.id})">
                <div class="sdx-app-card-top">
                  <div class="sdx-app-card-avatar" style="${isSelected ? 'background:rgba(59,130,246,.2);color:#3b82f6;border-color:rgba(59,130,246,.3)' : ''}">${initials}</div>
                  <div class="sdx-app-card-hd">
                    <div class="sdx-app-card-name">${apEsc(a.name)}</div>
                    <span class="sdx-app-badge ${isPaused ? 'sdx-badge-off' : 'sdx-badge-on'}">${isPaused ? 'Paused' : 'Active'}</span>
                  </div>
                </div>
                <div class="sdx-app-card-meta">
                  <div class="sdx-app-card-meta-item">
                    <div class="sdx-app-card-meta-lbl">Version</div>
                    <div class="sdx-app-card-meta-val">v${apEsc(a.version || '1.0.0')}</div>
                  </div>
                  <div class="sdx-app-card-meta-item">
                    <div class="sdx-app-card-meta-lbl">Users</div>
                    <div class="sdx-app-card-meta-val">${a.credential_count || 0}</div>
                  </div>
                  <div class="sdx-app-card-meta-item">
                    <div class="sdx-app-card-meta-lbl">App ID</div>
                    <div class="sdx-app-card-meta-val sdx-mono">${apEsc(String(a.app_id || a.id))}</div>
                  </div>
                </div>
                <div class="sdx-app-card-btns">
                  ${isSelected
                    ? `<button class="sdx-card-btn sdx-card-btn-active">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="11" height="11"><polyline points="20 6 9 17 4 12"/></svg>
                        Selected
                       </button>`
                    : `<button class="sdx-card-btn sdx-card-btn-use" onclick="apSetActiveApp(${a.id})">Use</button>`}
                  <button class="sdx-card-btn sdx-card-btn-edit" onclick="apOpenAppModal(${a.id},'${apAttr(a.name)}','${apAttr(a.description||'')}','${apAttr(a.version||'1.0.0')}')">Edit</button>
                  <button class="sdx-card-btn sdx-card-btn-pause" onclick="apTogglePauseMock(${a.id})">${isPaused ? 'Resume' : 'Pause'}</button>
                  <button class="sdx-card-btn sdx-card-btn-del" onclick="apDelApp(${a.id})">Delete</button>
                </div>
              </div>
              `;
            }).join('')}
          </div>
        </div>
      </div>
    </div>
  `;
}


// ══════════════════════════════════════════════════════════════════════════════
// ── APP-CENTRIC WORKSPACE ARCHITECTURE ─────────────────────────────────────────
// ══════════════════════════════════════════════════════════════════════════════

let apActiveApp = null;
let apActiveAppTab = 'overview';
let apDocsCurrentLang = 'cpp';

function apToggleSecretView(realSecret) {
  const secretEl = document.getElementById('ws-app-secret');
  const toggleBtn = document.getElementById('ws-secret-toggle-btn');
  if (!secretEl || !toggleBtn) return;
  if (secretEl.textContent === '••••••••') {
    secretEl.textContent = realSecret;
    toggleBtn.textContent = 'Hide';
  } else {
    secretEl.textContent = '••••••••';
    toggleBtn.textContent = 'Show';
  }
}

// ── Applications Hub ──────────────────────────────────────────────────────────
async function apApps() {
  apActiveApp = null;
  apActiveAppId = null;
  localStorage.removeItem('ap-active-app-id');
  document.getElementById('ap-sb-app-workspace')?.style.setProperty('display', 'none');
  const pageTitle = document.getElementById('ap-page-title');
  if (pageTitle) pageTitle.textContent = 'Applications';
  const bc = document.getElementById('ap-bc-current');
  if (bc) bc.textContent = 'Applications';

  const content = document.getElementById('ap-content');
  if (!content) return;

  function _renderAppsGrid(apps) {
    if (AP_USER?.is_team_member && AP_USER?.assigned_app_id) {
      apOpenApp(AP_USER.assigned_app_id);
      return;
    }
    const totalUsers = apps.reduce((s, a) => s + (a.credential_count || 0), 0);
    const totalKeys = apps.reduce((s, a) => s + (a.key_count || 0), 0);
    const totalAllKeys = totalKeys + totalUsers;

    content.innerHTML = `
      <div class="app-ws-container">
        <!-- Top Pill Tabs (React Bits Style) -->
        <div class="rb-pill-tabs" role="tablist">
          <button type="button" class="rb-pill-tab active" onclick="apNav('applications')">Applications</button>
          <button type="button" class="rb-pill-tab" onclick="apNav('files')">Files &amp; Loaders</button>
          <button type="button" class="rb-pill-tab" onclick="apNav('sdk')">SDKs</button>
          <button type="button" class="rb-pill-tab" onclick="apNav('team')">Team</button>
          <button type="button" class="rb-pill-tab" onclick="apNav('settings')">API Key &amp; Settings</button>
        </div>

        <!-- Metric Stat Cards -->
        <div class="ap-grid ap-grid-4" style="margin-bottom:22px;">
          <div class="ap-card"><div class="ap-stat-lbl">Total Applications</div><div class="ap-stat-val">${apps.length}</div></div>
          <div class="ap-card">
            <div class="ap-stat-lbl">Registered Users</div>
            <div class="ap-stat-val" style="color:var(--ap-green)">${totalUsers}</div>
            <div style="font-size:11px;color:var(--ap-muted);margin-top:4px;">User Accounts</div>
          </div>
          <div class="ap-card">
            <div class="ap-stat-lbl">License Keys</div>
            <div class="ap-stat-val" style="color:var(--ap-amber)">${totalAllKeys}</div>
            <div style="font-size:11px;color:var(--ap-muted);margin-top:4px;">Total Keys</div>
          </div>
          <div class="ap-card"><div class="ap-stat-lbl">Server Status</div><div class="ap-stat-val" style="color:var(--ap-blue);font-size:18px;">● ONLINE</div></div>
        </div>

        <!-- Section Header -->
        <div class="ap-section-hdr" style="margin-bottom:22px;">
          <div>
            <h2 style="font-size:22px; font-weight:800; color:var(--ap-text);">Your Applications</h2>
            <p style="font-size:13.5px; color:var(--ap-muted); margin-top:3px;">Manage KeyAuth-compatible applications, secrets, license keys, and HWID users.</p>
          </div>
          ${!AP_USER?.is_team_member ? `
            <button class="ap-btn ap-btn-primary" style="padding:11px 22px; font-size:13.5px; font-weight:700; display:flex; align-items:center; gap:8px;" onclick="apOpenAppModal()">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="16" height="16"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
              + Create Application
            </button>
          ` : ''}
        </div>

        <!-- Applications Grid -->
        ${apps.length === 0 ? `
          <div class="ap-card" style="text-align:center; padding:70px 24px; border:1px dashed var(--ap-border);">
            <div style="width:70px; height:70px; border-radius:18px; background:rgba(239,35,60,0.15); color:#ff4d6d; display:flex; align-items:center; justify-content:center; margin:0 auto 20px;">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="34" height="34"><rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/></svg>
            </div>
            <h3 style="font-size:18px; font-weight:700; color:var(--ap-text); margin-bottom:8px;">No applications found</h3>
            <p style="font-size:14px; color:var(--ap-muted); max-width:440px; margin:0 auto 24px;">Get started by creating your first software application to manage users, keys, and security.</p>
            <button class="ap-btn ap-btn-primary" style="padding:12px 24px; font-size:14px; font-weight:700;" onclick="apOpenAppModal()">+ Create Application</button>
          </div>
        ` : `
          <div style="display:grid; grid-template-columns:repeat(auto-fill, minmax(360px, 1fr)); gap:22px;">
            ${apps.map(a => {
              const usersCount = a.credential_count || 0;
              const keysCount = a.key_count || 0;
              const teamCount = a.team_count || 0;
              return `
                <div class="ap-card" style="margin:0; padding:24px; display:flex; flex-direction:column; justify-content:space-between; border:1px solid var(--ap-border); border-radius:18px; background:var(--ap-card); backdrop-filter:blur(16px); box-shadow:0 14px 36px rgba(0,0,0,0.38), inset 0 1px 0 rgba(255,255,255,0.14);">
                  <div>
                    <div style="display:flex; align-items:flex-start; justify-content:space-between; margin-bottom:16px;">
                      <div style="display:flex; align-items:center; gap:12px;">
                        <div style="width:46px; height:46px; border-radius:14px; background:linear-gradient(135deg, rgba(255,59,92,0.25), rgba(185,16,44,0.35)); border:1px solid rgba(255,140,160,0.35); color:#ff4d6d; display:flex; align-items:center; justify-content:center; box-shadow:0 4px 18px rgba(239,35,60,0.3); flex-shrink:0;">
                          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="22" height="22"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
                        </div>
                        <div>
                          <div style="font-size:17px; font-weight:800; color:var(--ap-text); line-height:1.2;">${apEsc(a.name)}</div>
                          <div style="font-size:12px; color:var(--ap-muted); margin-top:3px;">Version ${apEsc(a.version || '1.0.0')}</div>
                        </div>
                      </div>
                      <span class="ap-badge ${a.paused ? 'ap-badge-amber' : 'ap-badge-green'}" style="font-size:11px; padding:3px 10px;">${a.paused ? 'Paused' : 'Active'}</span>
                    </div>

                    <p style="font-size:13px; color:var(--ap-muted); margin-bottom:16px; line-height:1.45; min-height:36px; overflow:hidden; text-overflow:ellipsis; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical;">
                      ${apEsc(a.description || 'No description provided for this application.')}
                    </p>

                    <!-- App ID and Key info -->
                    <div style="background:rgba(255,255,255,0.04); border:1px solid rgba(255,255,255,0.08); border-radius:12px; padding:11px 14px; margin-bottom:16px; font-family:var(--ap-mono); font-size:12px;">
                      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
                        <span style="color:var(--ap-muted); font-weight:600;">APP ID:</span>
                        <div style="display:flex; align-items:center; gap:8px;">
                          <span style="color:var(--ap-text); font-weight:700;">${apEsc(a.app_id || a.id)}</span>
                          <button class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:2px 8px; font-size:11px; height:22px;" onclick="apCopy('${apAttr(a.app_id || a.id)}')">Copy</button>
                        </div>
                      </div>
                      <div style="display:flex; justify-content:space-between; align-items:center;">
                        <span style="color:var(--ap-muted); font-weight:600;">SECRET:</span>
                        <div style="display:flex; align-items:center; gap:8px;">
                          <span style="color:var(--ap-muted);">••••••••••••</span>
                          <button class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:2px 8px; font-size:11px; height:22px;" onclick="apCopy('${apAttr(a.secret || '')}')">Copy</button>
                        </div>
                      </div>
                    </div>

                    <!-- Quick Stats Counters -->
                    <div style="display:flex; gap:10px; margin-bottom:18px;">
                      <div style="flex:1; background:rgba(255,255,255,0.03); border:1px solid rgba(255,255,255,0.06); border-radius:10px; padding:8px 10px; text-align:center;">
                        <div style="font-size:10.5px; font-weight:700; color:var(--ap-muted); text-transform:uppercase;">Users</div>
                        <div style="font-size:17px; font-weight:800; color:var(--ap-text); margin-top:2px;">${usersCount}</div>
                      </div>
                      <div style="flex:1; background:rgba(255,255,255,0.03); border:1px solid rgba(255,255,255,0.06); border-radius:10px; padding:8px 10px; text-align:center;">
                        <div style="font-size:10.5px; font-weight:700; color:var(--ap-muted); text-transform:uppercase;">Licenses</div>
                        <div style="font-size:17px; font-weight:800; color:var(--ap-text); margin-top:2px;">${keysCount}</div>
                      </div>
                      <div style="flex:1; background:rgba(255,255,255,0.03); border:1px solid rgba(255,255,255,0.06); border-radius:10px; padding:8px 10px; text-align:center;">
                        <div style="font-size:10.5px; font-weight:700; color:var(--ap-muted); text-transform:uppercase;">Team</div>
                        <div style="font-size:17px; font-weight:800; color:var(--ap-text); margin-top:2px;">${teamCount}</div>
                      </div>
                    </div>
                  </div>

                  <!-- Manage Application Button -->
                  <div>
                    <button class="ap-btn ap-btn-primary" style="width:100%; padding:12px; font-size:13.5px; font-weight:700; display:flex; align-items:center; justify-content:center; gap:8px;" onclick="apOpenApp(${a.id})">
                      <span>Manage App</span>
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="15" height="15"><polyline points="9 18 15 12 9 6"/></svg>
                    </button>
                    <div style="display:flex; justify-content:space-between; margin-top:10px;">
                      <button class="ap-btn ap-btn-ghost ap-btn-sm" style="font-size:11.5px; color:var(--ap-muted);" onclick="apOpenAppModal(${a.id},'${apAttr(a.name)}','${apAttr(a.description||'')}','${apAttr(a.version||'1.0.0')}')">Edit Details</button>
                      <button class="ap-btn ap-btn-ghost ap-btn-sm" style="font-size:11.5px; color:#ef4444;" onclick="apDelApp(${a.id})">Delete</button>
                    </div>
                  </div>
                </div>
              `;
            }).join('')}
          </div>
        `}
      </div>
    `;
    apEnsureAppModal();
  }

  // Fast zero-spinner path: render immediately from server-injected INITIAL_APPS (even when 0 apps!)
  let renderedInitial = false;
  if (Array.isArray(window.INITIAL_APPS)) {
    if (!apAppsList || apAppsList.length === 0) apAppsList = window.INITIAL_APPS;
    _renderAppsGrid(apAppsList);
    renderedInitial = true;
    window.INITIAL_APPS = null; // consume once so future refreshes fetch live
    return;
  }
  if (Array.isArray(apAppsList) && apAppsList.length > 0) {
    _renderAppsGrid(apAppsList);
    renderedInitial = true;
  }

  // Background refresh
  const res = await apFetch('/applications');
  if (res && res.data) {
    apAppsList = res.data;
    _renderAppsGrid(apAppsList);
  } else if (!renderedInitial) {
    _renderAppsGrid([]);
  }
}

// ── Open Dedicated Application Workspace ──────────────────────────────────────
async function apOpenApp(appId, tab = 'overview') {
  apCloseMobileMenu();
  apActiveAppId = String(appId);
  apActiveAppTab = tab;
  localStorage.setItem('ap-active-app-id', apActiveAppId);
  sessionStorage.setItem('ap-current-view', 'app');
  sessionStorage.setItem('ap-active-app-id', apActiveAppId);
  sessionStorage.setItem('ap-active-app-tab', tab);
  try {
    const cleanUrl = `/dashboard/app/${appId}/${tab}`;
    if (window.location.pathname !== cleanUrl || window.location.hash) {
      history.replaceState(null, '', cleanUrl);
    }
  } catch(e) {}

  let app = (apAppsList || []).find(a => String(a.id) === String(appId));
  if (!app) {
    const res = await apFetch('/applications');
    const apps = res.data || [];
    apAppsList = apps;
    app = apps.find(a => String(a.id) === String(appId));
  }

  if (!app) {
    apToast('Application not found', 'error');
    apApps();
    return;
  }
  apActiveApp = app;
  apActiveAppTab = tab;

  // Update Topbar Title & Breadcrumb
  const pageTitle = document.getElementById('ap-page-title');
  if (pageTitle) pageTitle.textContent = app.name;
  const bc = document.getElementById('ap-bc-current');
  if (bc) bc.innerHTML = `<span style="cursor:pointer;" onclick="apCloseApp()">Applications</span> › <strong>${apEsc(app.name)}</strong>`;

  // Update Sidebar
  const sbWs = document.getElementById('ap-sb-app-workspace');
  if (sbWs) {
    sbWs.style.removeProperty('display');
    const nameEl = document.getElementById('ap-sb-app-name');
    if (nameEl) nameEl.textContent = app.name;
    document.querySelectorAll('#ap-sb-app-workspace .ap-nav-item').forEach(i => {
      i.classList.toggle('active', i.getAttribute('data-app-tab') === tab);
    });
  }

  // Check Permissions
  let userPerms = (AP_USER?.permissions || 'all').toLowerCase();
  const isTeam = Boolean(AP_USER?.is_team_member);

  const canUsers = !isTeam || userPerms.includes('users') || userPerms === 'all';
  const canKeys = !isTeam || userPerms.includes('keys') || userPerms.includes('license') || userPerms === 'all';
  const canDocs = !isTeam || userPerms.includes('docs') || userPerms.includes('api') || userPerms === 'all';
  const canSettings = !isTeam || userPerms.includes('settings') || userPerms === 'all';
  const canTeam = !isTeam;

  const content = document.getElementById('ap-content');
  if (!content) return;

  content.innerHTML = `
    <div class="app-ws-container">

      <!-- Application Top Suite Banner (Spacious & Bold) -->
      <div class="app-ws-header">
        <div class="app-ws-top-row">
          ${!isTeam ? `
            <button class="app-ws-back-btn" onclick="apCloseApp()">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="16" height="16"><polyline points="15 18 9 12 15 6"/></svg>
              <span>Back to Applications</span>
            </button>
          ` : `<div></div>`}

          <div style="display:flex; align-items:center; gap:10px;">
            <span class="ap-badge ap-badge-green" style="padding:5px 12px; font-size:12px; font-weight:700;">Active</span>
            <span class="ap-badge ap-badge-gray" style="padding:5px 12px; font-size:12px; font-weight:600;">v${apEsc(app.version || '1.0.0')}</span>
          </div>
        </div>

        <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:20px;">
          <div class="app-ws-identity">
            <div class="app-ws-icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="34" height="34"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
            </div>
            <div>
              <div class="app-ws-title">${apEsc(app.name)}</div>
              <div class="app-ws-pills">
                <div class="app-ws-pill">
                  <span>APP ID:</span>
                  <span class="app-ws-pill-val" id="ws-app-id">${apEsc(app.app_id || app.id)}</span>
                  <span class="app-ws-pill-copy" onclick="apCopy('${apAttr(app.app_id || app.id)}')">Copy</span>
                </div>
                <div class="app-ws-pill">
                  <span>SECRET:</span>
                  <span class="app-ws-pill-val" id="ws-app-secret">••••••••</span>
                  <span class="app-ws-pill-copy" onclick="apToggleSecretView('${apAttr(app.secret || '')}')" id="ws-secret-toggle-btn">Show</span>
                  <span class="app-ws-pill-copy" onclick="apCopy('${apAttr(app.secret || '')}')">Copy</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Application Workspace Navigation Tabs (Enlarged) -->
      <div class="app-ws-tabs" id="app-workspace-tabs">
        <div class="app-ws-tab ${tab === 'overview' ? 'active' : ''}" data-tab="overview" onclick="apSwitchAppTab('overview', this)">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></svg>
          Overview
        </div>
        ${canUsers ? `
          <div class="app-ws-tab ${tab === 'users' ? 'active' : ''}" data-tab="users" onclick="apSwitchAppTab('users', this)">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>
            Users
          </div>
        ` : ''}
        ${canKeys ? `
          <div class="app-ws-tab ${tab === 'licenses' ? 'active' : ''}" data-tab="licenses" onclick="apSwitchAppTab('licenses', this)">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16"><path d="M21 2l-2 2m-7.61 7.61a5.5 5.5 0 1 1-7.778 7.778 5.5 5.5 0 0 1 7.777-7.777zm0 0L15.5 7.5m0 0l3 3L22 7l-3-3m-3.5 3.5L19 4"/></svg>
            Licenses
          </div>
        ` : ''}
        ${canDocs ? `
          <div class="app-ws-tab ${tab === 'docs' ? 'active' : ''}" data-tab="docs" onclick="apSwitchAppTab('docs', this)">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>
            API &amp; Docs
          </div>
        ` : ''}

        ${canSettings ? `
          <div class="app-ws-tab ${tab === 'settings' ? 'active' : ''}" data-tab="settings" onclick="apSwitchAppTab('settings', this)">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>
            Settings
          </div>
        ` : ''}
      </div>

      <!-- Tab Content Area -->
      <div id="app-ws-content"></div>

    </div>
  `;

  await apExecuteAppTab(tab);
}

function apCloseApp() {
  apActiveApp = null;
  apActiveAppId = null;
  localStorage.removeItem('ap-active-app-id');
  sessionStorage.setItem('ap-current-view', 'page');
  sessionStorage.removeItem('ap-active-app-id');
  sessionStorage.removeItem('ap-active-app-tab');
  sessionStorage.setItem('ap-current-page', 'applications');
  try {
    history.replaceState(null, '', `/dashboard/applications`);
  } catch(e) {}
  document.getElementById('ap-sb-app-workspace')?.style.setProperty('display', 'none');
  const appItem = document.querySelector('.ap-nav-item[data-page="applications"]');
  apNav('applications', appItem);
}

function apSwitchAppTab(tab, el = null) {
  apCloseMobileMenu();
  if (!apActiveApp) return;
  apActiveAppTab = tab;
  sessionStorage.setItem('ap-active-app-tab', tab);
  try {
    const cleanUrl = `/dashboard/app/${apActiveApp.id}/${tab}`;
    if (window.location.pathname !== cleanUrl || window.location.hash) {
      history.replaceState(null, '', cleanUrl);
    }
  } catch(e) {}

  document.querySelectorAll('#app-workspace-tabs .app-ws-tab').forEach(t => {
    t.classList.toggle('active', t.getAttribute('data-tab') === tab);
  });
  document.querySelectorAll('#ap-sb-app-workspace .ap-nav-item').forEach(i => {
    i.classList.toggle('active', i.getAttribute('data-app-tab') === tab);
  });

  apExecuteAppTab(tab);
}

async function apExecuteAppTab(tab) {
  if (!apActiveApp) return;
  const target = document.getElementById('app-ws-content');
  if (!target) return;
  target.innerHTML = `<div class="ap-loading"><div class="ap-spinner"></div></div>`;

  try {
    switch(tab) {
      case 'overview':  await apRenderAppOverview(apActiveApp); break;
      case 'users':     await apRenderAppUsers(apActiveApp); break;
      case 'licenses':  await apRenderAppLicenses(apActiveApp); break;
      case 'docs':      await apRenderAppDocs(apActiveApp); break;
      case 'settings':  await apRenderAppSettings(apActiveApp); break;
      default:          await apRenderAppOverview(apActiveApp);
    }
  } catch (err) {
    console.error('apExecuteAppTab error on tab ' + tab + ':', err);
    target.innerHTML = `
      <div class="ap-card" style="margin:0; padding:28px; text-align:center;">
        <p style="color:#ef4444; font-weight:700; margin-bottom:12px;">Failed to load ${apEsc(tab)}: ${apEsc(err.message)}</p>
        <button class="ap-btn ap-btn-primary ap-btn-sm" onclick="apExecuteAppTab('${tab}')">Retry</button>
      </div>`;
  }
}

// ── Tab 1: Overview (Spacious 4-in-a-row Layout) ──────────────────────────────
async function apRenderAppOverview(app) {
  const [cr, kr] = await Promise.all([
    apFetch('/credentials?application_id=' + app.id),
    apFetch('/keys?application_id=' + app.id)
  ]);
  const users = cr.data || [];
  const keys = kr.data || [];

  const activeUsers = users.filter(u => u.active && !u.banned).length;
  const unusedKeys = keys.filter(k => !k.used).length;

  const target = document.getElementById('app-ws-content');
  if (!target) return;

  target.innerHTML = `
    <!-- Metrics: Perfect 4-Column Fluid Ultra-Wide Grid -->
    <div class="app-metrics-grid">
      <div class="app-metric-card">
        <div class="app-metric-lbl">Total Users</div>
        <div class="app-metric-val">${users.length}</div>
        <div class="app-metric-sub" style="color:#22c55e;">${activeUsers} active accounts</div>
      </div>
      <div class="app-metric-card">
        <div class="app-metric-lbl">License Keys</div>
        <div class="app-metric-val">${keys.length}</div>
        <div class="app-metric-sub" style="color:#ff4d6d;">${unusedKeys} available tokens</div>
      </div>
      <div class="app-metric-card">
        <div class="app-metric-lbl">Security Status</div>
        <div class="app-metric-val" style="color:#22c55e; font-size:36px;">Protected</div>
        <div class="app-metric-sub">HWID lock enforced</div>
      </div>
      <div class="app-metric-card">
        <div class="app-metric-lbl">API Protocol</div>
        <div class="app-metric-val" style="color:#38bdf8; font-size:36px;">KeyAuth</div>
        <div class="app-metric-sub" style="color:#38bdf8;">v1.2 active &amp; ready</div>
      </div>
    </div>

    <!-- Quick Actions: Ultra-Wide 4-Column Row -->
    <div style="margin-bottom:32px;">
      <h3 style="font-size:21px; font-weight:800; color:var(--ap-text); margin-bottom:18px; letter-spacing:0.2px;">Quick Actions</h3>
      <div class="app-ql-grid">
        <div class="app-ql-card" onclick="apSwitchAppTab('users'); setTimeout(()=>apOpenAddAppUserModal(${app.id}), 150);">
          <div>
            <div class="app-ql-icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="28" height="28"><path d="M16 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="8.5" cy="7" r="4"/><line x1="20" y1="8" x2="20" y2="14"/><line x1="23" y1="11" x2="17" y2="11"/></svg>
            </div>
            <div class="app-ql-title">Create User</div>
            <div class="app-ql-desc">Add a new user credential for this app with custom expiry and HWID lock.</div>
          </div>
        </div>

        <div class="app-ql-card" onclick="apSwitchAppTab('licenses'); setTimeout(()=>apOpenGenerateAppKeyModal(${app.id}), 150);">
          <div>
            <div class="app-ql-icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="28" height="28"><path d="M21 2l-2 2m-7.61 7.61a5.5 5.5 0 1 1-7.778 7.778 5.5 5.5 0 0 1 7.777-7.777zm0 0L15.5 7.5m0 0l3 3L22 7l-3-3m-3.5 3.5L19 4"/></svg>
            </div>
            <div class="app-ql-title">Generate Licenses</div>
            <div class="app-ql-desc">Bulk-generate redeemable license tokens for your software customers.</div>
          </div>
        </div>

        <div class="app-ql-card" onclick="apSwitchAppTab('docs');">
          <div>
            <div class="app-ql-icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="28" height="28"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>
            </div>
            <div class="app-ql-title">API &amp; Docs</div>
            <div class="app-ql-desc">Grab pre-configured C++, C#, and Python code ready to paste into your loader.</div>
          </div>
        </div>

        <div class="app-ql-card" onclick="apSwitchAppTab('settings');">
          <div>
            <div class="app-ql-icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="28" height="28"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>
            </div>
            <div class="app-ql-title">App Settings</div>
            <div class="app-ql-desc">Configure application security, HWID lock policies, and app details.</div>
          </div>
        </div>
      </div>
    </div>

    <!-- Integration Details Box (Ultra-Wide Spacious) -->
    <div class="ap-card" style="margin:0; padding:28px 34px; border-radius:18px; border:1px solid rgba(239,68,68,0.22);">
      <h3 style="font-size:21px; font-weight:800; color:var(--ap-text); margin-bottom:18px;">App Integration Endpoint</h3>
      <div class="app-int-box">
        <div style="display:flex; align-items:center; gap:14px; flex-wrap:wrap;">
          <span style="background:rgba(34,197,94,0.18); color:#22c55e; border:1px solid rgba(34,197,94,0.35); padding:6px 14px; border-radius:8px; font-weight:800; font-size:13px;">POST</span>
          <span style="color:#ffffff; font-weight:700; font-size:15.5px; font-family:var(--ap-mono);">${window.location.origin}/</span>
          <span style="color:#94a3b8; font-size:13.5px;">(KeyAuth API v1.2 Protocol)</span>
        </div>
        <button class="ap-btn ap-btn-ghost" style="padding:10px 22px; font-size:14px; font-weight:700;" onclick="apCopy('${window.location.origin}/')">Copy Endpoint</button>
      </div>
    </div>
  `;
}

// ── Tab 2: Users (Spacious & Clean) ───────────────────────────────────────────
async function apRenderAppUsers(app) {
  const res = await apFetch('/credentials?application_id=' + app.id);
  const users = res.data || [];

  const target = document.getElementById('app-ws-content');
  if (!target) return;

  target.innerHTML = `
    <div class="ap-card" style="margin:0; padding:26px 30px; border-radius:18px;">
      <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:24px; flex-wrap:wrap; gap:16px;">
        <div>
          <h3 style="font-size:19px; font-weight:800; color:var(--ap-text);">User Accounts</h3>
          <p style="font-size:13px; color:var(--ap-muted2); margin-top:4px;">Manage client user accounts, expiry, and hardware ID lock for ${apEsc(app.name)}.</p>
        </div>
        <button class="ap-btn ap-btn-primary" style="padding:11px 22px; font-size:14px; font-weight:700;" onclick="apOpenAddAppUserModal(${app.id})">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="16" height="16"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
          Create User
        </button>
      </div>

      <!-- Search & Filter Bar (Compact & Styled) -->
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:16px; gap:16px; flex-wrap:wrap;">
        <div style="position:relative; width:340px; max-width:100%;">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="15" height="15" style="position:absolute; left:14px; top:50%; transform:translateY(-50%); color:var(--ap-muted2); pointer-events:none;"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
          <input type="text" id="ws-user-search" placeholder="Search user or HWID..." style="width:100%; padding:10px 14px 10px 38px; font-size:13px; border-radius:10px; background:var(--ap-bg3); border:1px solid rgba(239,68,68,0.25); color:var(--ap-text); outline:none; transition:border-color 0.2s;" onfocus="this.style.borderColor='rgba(239,68,68,0.6)'" onblur="this.style.borderColor='rgba(239,68,68,0.25)'" oninput="apFilterAppUsersTable()"/>
        </div>
        <div style="display:flex; align-items:center; gap:14px;">
          <button class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:6px 14px; font-size:12.5px; color:#ff4d6d; border:1px solid rgba(239,68,68,0.35); font-weight:700;" onclick="const m=document.getElementById('users-select-all'); if(m){ m.checked = !m.checked; apToggleSelectAllUsers(m); }">
            Select All
          </button>
          <div style="font-size:12.5px; color:var(--ap-muted2); font-weight:600;" id="ws-users-count-tag">
            Showing ${users.length} ${users.length === 1 ? 'account' : 'accounts'}
          </div>
        </div>
      </div>

      <!-- Bulk Actions Floating Bar (Visible when >= 1 user checked) -->
      <div id="users-bulk-bar" style="display:none; align-items:center; justify-content:space-between; background:linear-gradient(90deg, rgba(239,35,60,0.18), rgba(185,16,44,0.18)); border:1px solid rgba(239,68,68,0.45); border-radius:14px; padding:12px 20px; margin-bottom:18px; gap:12px; flex-wrap:wrap; box-shadow:0 4px 20px rgba(0,0,0,0.3);">
        <div style="display:flex; align-items:center; gap:10px;">
          <span class="ap-badge ap-badge-red" id="users-selected-count-badge" style="font-size:12px; font-weight:800; padding:4px 12px; background:rgba(239,68,68,0.25); border:1px solid #ff4d6d; color:#ffffff;">0 selected</span>
          <span style="font-size:13.5px; color:var(--ap-text); font-weight:700;">Bulk Options:</span>
        </div>
        <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
          <!-- Bulk HWID Reset -->
          <button class="ap-btn ap-btn-ghost ap-btn-sm" style="color:#fbbf24; border:1px solid rgba(245,158,11,0.4); background:rgba(245,158,11,0.1); font-weight:700; padding:6px 14px;" onclick="apBulkResetUsersHwid(${app.id})">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14" style="margin-right:4px;"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 9.9-1"/></svg>
            Reset / Unlock HWID
          </button>

          <!-- Bulk Extend -->
          <button class="ap-btn ap-btn-ghost ap-btn-sm" style="color:#38bdf8; border:1px solid rgba(56,189,248,0.4); background:rgba(56,189,248,0.1); font-weight:700; padding:6px 14px;" onclick="apBulkExtendUsersModal(${app.id})">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14" style="margin-right:4px;"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
            Extend Time
          </button>

          <!-- Bulk Delete -->
          <button class="ap-btn ap-btn-ghost ap-btn-sm" style="color:#ef4444; border:1px solid rgba(239,68,68,0.4); background:rgba(239,68,68,0.1); font-weight:700; padding:6px 14px;" onclick="apBulkDeleteUsers(${app.id})">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14" style="margin-right:4px;"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
            Delete Selected
          </button>

          <!-- Deselect / Clear -->
          <button class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:6px 12px; font-size:12px; color:var(--ap-muted2);" onclick="apClearUsersSelection()">
            Deselect All
          </button>
        </div>
      </div>

      <!-- Users Table -->
      <div style="overflow-x:auto;">
        <table class="ap-table" id="ws-users-table" style="font-size:13.5px;">
          <thead>
            <tr>
              <th style="padding:14px 16px; width:44px; text-align:center;">
                <input type="checkbox" id="users-select-all" style="width:16px; height:16px; accent-color:#ef4444; cursor:pointer;" onchange="apToggleSelectAllUsers(this)" title="Select All Users"/>
              </th>
              <th style="padding:14px 18px;">Username</th>
              <th style="padding:14px 18px;">Password</th>
              <th style="padding:14px 18px;">Hardware ID (HWID)</th>
              <th style="padding:14px 18px;">Expires At</th>
              <th style="padding:14px 18px;">Status</th>
              <th style="padding:14px 18px; text-align:right;">Actions</th>
            </tr>
          </thead>
          <tbody>
            ${users.length === 0 ? `
              <tr><td colspan="7" class="ap-empty" style="text-align:center; padding:44px 20px; font-size:14px;">No users found for this application. Click "Create User" to add one.</td></tr>
            ` : users.map(u => `
              <tr data-username="${apAttr(u.username)}" data-hwid="${apAttr(u.hwid || '')}" class="user-data-row">
                <td style="padding:16px 16px; text-align:center;">
                  <input type="checkbox" class="user-row-checkbox" value="${u.id}" data-username="${apAttr(u.username)}" style="width:16px; height:16px; accent-color:#ef4444; cursor:pointer;" onchange="apUpdateUsersBulkBar()"/>
                </td>
                <td style="padding:16px 18px;">
                  <div style="display:flex; align-items:center; gap:8px;">
                    <strong style="font-size:14.5px; color:#ffffff;">${apEsc(u.username)}</strong>
                    <button class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:2px 7px; font-size:11px;" onclick="apCopy('${apAttr(u.username)}')">Copy</button>
                  </div>
                  ${u.notes ? `<small style="color:var(--ap-muted2); font-size:11.5px; display:block; margin-top:3px;">${apEsc(u.notes)}</small>` : ''}
                </td>
                <td style="padding:16px 18px; font-family:var(--ap-mono); font-size:12.5px;">
                  <span id="pw-mask-${u.id}">••••••••</span>
                  <span id="pw-real-${u.id}" style="display:none; color:#ff4d6d; font-weight:700;">${apEsc(u.password)}</span>
                  <button class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:2px 7px; font-size:11px; margin-left:6px;" onclick="
                    const m = document.getElementById('pw-mask-${u.id}');
                    const r = document.getElementById('pw-real-${u.id}');
                    if (r.style.display === 'none') { r.style.display = 'inline'; m.style.display = 'none'; this.textContent = 'Hide'; }
                    else { r.style.display = 'none'; m.style.display = 'inline'; this.textContent = 'Show'; }
                  ">Show</button>
                  <button class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:2px 7px; font-size:11px;" onclick="apCopy('${apAttr(u.password)}')">Copy</button>
                </td>
                <td style="padding:16px 18px; font-family:var(--ap-mono); font-size:12px;">
                  ${u.hwid && u.hwid !== 'none' && u.hwid !== 'unlocked' ? `
                    <span style="display:inline-flex; align-items:center; gap:5px; color:#ffffff;">
                      <span style="color:#ef4444;">🔒</span>
                      <span>${apEsc(u.hwid.substring(0, 14))}...</span>
                    </span>
                    <button class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:3px 8px; font-size:11px; color:#f59e0b; margin-left:8px; border:1px solid rgba(245,158,11,0.3);" onclick="apResetUserHWID(${u.id})">
                      🔓 Unlock / Reset
                    </button>
                  ` : (u.hwid === 'unlocked' ? `
                    <span class="ap-badge ap-badge-blue" style="padding:3px 8px; font-size:11px;">🔓 Unlocked (Multi-PC)</span>
                  ` : `
                    <span style="display:inline-flex; align-items:center; gap:5px; color:var(--ap-muted2);">
                      <span>🔒</span> Auto-Lock (Unbound)
                    </span>
                  `)}
                </td>
                <td style="padding:16px 18px; font-size:13px; color:var(--ap-text);">${apEsc(u.expires_at || 'Never')}</td>
                <td style="padding:16px 18px;">
                  ${u.is_security_blacklisted
                    ? '<span class="ap-badge ap-badge-red" style="padding:4px 10px; font-size:11px; font-weight:800;">BLACKLISTED</span>'
                    : (u.banned ? '<span class="ap-badge ap-badge-red" style="padding:4px 10px; font-size:11px;">Banned</span>' : (u.active ? '<span class="ap-badge ap-badge-green" style="padding:4px 10px; font-size:11px;">Active</span>' : '<span class="ap-badge ap-badge-gray" style="padding:4px 10px; font-size:11px;">Paused</span>'))}
                </td>
                <td style="padding:16px 18px; text-align:right;">
                  <button class="ap-btn ap-btn-outline ap-btn-sm" style="font-size:12px; padding:4px 10px; margin-right:6px; color:#ff4d6d; border-color:rgba(239,68,68,0.4);" onclick="apOpenExtendUserModal(${u.id}, '${apAttr(u.username)}')">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="12" height="12"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
                    Extend
                  </button>
                  ${(u.is_security_blacklisted && AP_USER?.role !== 'superadmin') ? `
                    <span class="ap-badge ap-badge-gray" style="padding:4px 9px; font-size:11px; margin-right:4px;" title="Only the Main Owner can unban a Security Blacklisted user">🔒 Owner Only</span>
                  ` : `
                    <button class="ap-btn ap-btn-ghost ap-btn-sm" style="font-size:12px; padding:4px 10px;" onclick="apToggleCredBan(${u.id}, ${Boolean(u.banned)})">
                      ${u.banned ? 'Unban' : 'Ban'}
                    </button>
                  `}
                  <button class="ap-btn ap-btn-danger ap-btn-sm" style="margin-left:6px; font-size:12px; padding:4px 10px;" onclick="apDeleteAppUser(${u.id})">
                    Delete
                  </button>
                </td>
              </tr>
            `).join('')}
          </tbody>
        </table>
      </div>
    </div>
  `;
}

// ── Bulk Actions for User Accounts ──────────────────────────────────────────

function apToggleSelectAllUsers(masterCheckbox) {
  const isChecked = masterCheckbox.checked;
  const checkboxes = document.querySelectorAll('#ws-users-table .user-row-checkbox');
  checkboxes.forEach(cb => {
    const row = cb.closest('tr');
    if (row && row.style.display !== 'none') {
      cb.checked = isChecked;
    }
  });
  apUpdateUsersBulkBar();
}

function apUpdateUsersBulkBar() {
  const checkboxes = Array.from(document.querySelectorAll('#ws-users-table .user-row-checkbox'));
  const checked = checkboxes.filter(cb => cb.checked);
  const master = document.getElementById('users-select-all');
  const bar = document.getElementById('users-bulk-bar');
  const badge = document.getElementById('users-selected-count-badge');

  if (master) {
    master.checked = checked.length > 0 && checked.length === checkboxes.length;
    master.indeterminate = checked.length > 0 && checked.length < checkboxes.length;
  }

  if (bar) {
    if (checked.length > 0) {
      bar.style.display = 'flex';
      if (badge) badge.textContent = `${checked.length} selected`;
    } else {
      bar.style.display = 'none';
    }
  }
}

function apClearUsersSelection() {
  const master = document.getElementById('users-select-all');
  if (master) {
    master.checked = false;
    master.indeterminate = false;
  }
  document.querySelectorAll('#ws-users-table .user-row-checkbox').forEach(cb => {
    cb.checked = false;
  });
  apUpdateUsersBulkBar();
}

async function apBulkResetUsersHwid(appId) {
  const checked = Array.from(document.querySelectorAll('#ws-users-table .user-row-checkbox:checked'));
  const ids = checked.map(cb => parseInt(cb.value)).filter(Boolean);
  if (ids.length === 0) {
    apToast('No users selected', 'warning');
    return;
  }

  const ok = await apConfirm({
    title: 'Bulk Reset HWID',
    message: `Are you sure you want to unlock / reset HWID for all ${ids.length} selected user accounts? Their hardware bindings will be cleared so they can bind to new devices.`,
    confirmText: 'Reset HWIDs',
    type: 'warning'
  });
  if (!ok) return;

  const res = await apFetch('/credentials/bulk-reset-hwid', {
    method: 'POST',
    body: JSON.stringify({ ids })
  });

  if (res && res.success) {
    apToast(res.message || `HWID reset for ${ids.length} accounts!`, 'success');
    await apRenderAppUsers(apActiveApp);
  } else {
    apToast(res?.message || 'Failed to reset HWID', 'error');
  }
}

async function apBulkDeleteUsers(appId) {
  const checked = Array.from(document.querySelectorAll('#ws-users-table .user-row-checkbox:checked'));
  const ids = checked.map(cb => parseInt(cb.value)).filter(Boolean);
  if (ids.length === 0) {
    apToast('No users selected', 'warning');
    return;
  }

  const ok = await apConfirm({
    title: 'Bulk Delete Users',
    message: `Are you sure you want to permanently delete all ${ids.length} selected user accounts? This action cannot be reversed.`,
    confirmText: `Delete ${ids.length} Users`,
    type: 'danger'
  });
  if (!ok) return;

  const res = await apFetch('/credentials/bulk-delete', {
    method: 'POST',
    body: JSON.stringify({ ids })
  });

  if (res && res.success) {
    apToast(res.message || `Deleted ${ids.length} accounts!`, 'success');
    await apRenderAppUsers(apActiveApp);
  } else {
    apToast(res?.message || 'Failed to delete users', 'error');
  }
}

function apBulkExtendUsersModal(appId) {
  const checked = Array.from(document.querySelectorAll('#ws-users-table .user-row-checkbox:checked'));
  const ids = checked.map(cb => parseInt(cb.value)).filter(Boolean);
  if (ids.length === 0) {
    apToast('No users selected', 'warning');
    return;
  }

  let modal = document.getElementById('ws-bulk-extend-modal');
  if (!modal) {
    modal = document.createElement('div');
    modal.className = 'ap-modal-overlay hidden';
    modal.id = 'ws-bulk-extend-modal';
    document.body.appendChild(modal);
  }

  modal.innerHTML = `
    <div class="ap-modal" style="width:440px; max-width:calc(100vw - 32px); background:var(--ap-bg2); border:1px solid rgba(239,68,68,0.3); border-radius:18px; box-shadow:0 12px 40px rgba(0,0,0,0.6);">
      <div class="ap-modal-hd" style="display:flex; justify-content:space-between; align-items:center; padding:20px 24px; border-bottom:1px solid var(--ap-border);">
        <div style="display:flex; align-items:center; gap:10px;">
          <div style="width:38px; height:38px; border-radius:10px; background:rgba(56,189,248,0.18); color:#38bdf8; display:flex; align-items:center; justify-content:center;">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="20" height="20"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
          </div>
          <div>
            <h3 style="font-size:16px; font-weight:800; color:var(--ap-text);">Extend Expiry</h3>
            <p style="font-size:12px; color:var(--ap-muted2); margin-top:2px;">Extending ${ids.length} selected user accounts</p>
          </div>
        </div>
        <button class="ap-modal-close" style="background:none; border:none; color:var(--ap-muted); cursor:pointer; padding:6px;" onclick="document.getElementById('ws-bulk-extend-modal').classList.add('hidden')">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>

      <form style="padding:22px 24px;" onsubmit="apSubmitBulkExtendUsers(event, ${appId})">
        <label style="display:block; font-size:12.5px; font-weight:700; color:var(--ap-muted); margin-bottom:8px;">Days to Add</label>
        <div style="display:grid; grid-template-columns:repeat(4, 1fr); gap:8px; margin-bottom:14px;">
          <button type="button" class="ap-btn ap-btn-ghost ap-btn-sm" style="border:1px solid rgba(239,68,68,0.3); font-weight:700;" onclick="document.getElementById('bulk-extend-days').value=7">7 Days</button>
          <button type="button" class="ap-btn ap-btn-ghost ap-btn-sm" style="border:1px solid rgba(239,68,68,0.3); font-weight:700;" onclick="document.getElementById('bulk-extend-days').value=30">30 Days</button>
          <button type="button" class="ap-btn ap-btn-ghost ap-btn-sm" style="border:1px solid rgba(239,68,68,0.3); font-weight:700;" onclick="document.getElementById('bulk-extend-days').value=90">90 Days</button>
          <button type="button" class="ap-btn ap-btn-ghost ap-btn-sm" style="border:1px solid rgba(239,68,68,0.3); font-weight:700;" onclick="document.getElementById('bulk-extend-days').value=365">1 Year</button>
        </div>
        <input type="number" class="ap-input" id="bulk-extend-days" value="30" min="1" max="3650" style="width:100%; box-sizing:border-box; margin-bottom:20px; font-size:14px;"/>

        <div style="display:flex; justify-content:flex-end; gap:12px;">
          <button type="button" class="ap-btn ap-btn-ghost" onclick="document.getElementById('ws-bulk-extend-modal').classList.add('hidden')">Cancel</button>
          <button type="submit" class="ap-btn ap-btn-primary" style="padding:10px 22px; font-weight:700;">Extend ${ids.length} Users</button>
        </div>
      </form>
    </div>
  `;

  modal.classList.remove('hidden');
}

async function apSubmitBulkExtendUsers(e, appId) {
  e.preventDefault();
  const days = parseInt(document.getElementById('bulk-extend-days')?.value || 30);
  const checked = Array.from(document.querySelectorAll('#ws-users-table .user-row-checkbox:checked'));
  const ids = checked.map(cb => parseInt(cb.value)).filter(Boolean);

  const res = await apFetch('/credentials/bulk-extend', {
    method: 'POST',
    body: JSON.stringify({ ids, days })
  });

  if (res && res.success) {
    apToast(res.message || `Extended ${ids.length} accounts by ${days} days!`, 'success');
    document.getElementById('ws-bulk-extend-modal')?.classList.add('hidden');
    await apRenderAppUsers(apActiveApp);
  } else {
    apToast(res?.message || 'Failed to extend users', 'error');
  }
}

// ── Tab 3: Licenses (Spacious & Clean) ─────────────────────────────────────────
async function apRenderAppLicenses(app) {
  const res = await apFetch('/keys?application_id=' + app.id);
  const keys = res.data || [];

  const target = document.getElementById('app-ws-content');
  if (!target) return;

  target.innerHTML = `
    <div class="ap-card" style="margin:0; padding:26px 30px; border-radius:18px;">
      <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:24px; flex-wrap:wrap; gap:16px;">
        <div>
          <h3 style="font-size:19px; font-weight:800; color:var(--ap-text);">License Keys</h3>
          <p style="font-size:13px; color:var(--ap-muted2); margin-top:4px;">Generate and distribute software activation tokens for ${apEsc(app.name)}.</p>
        </div>
        <button class="ap-btn ap-btn-primary" style="padding:11px 22px; font-size:14px; font-weight:700;" onclick="apOpenGenerateAppKeyModal(${app.id})">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="16" height="16"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
          Generate Licenses
        </button>
      </div>

      <!-- Keys Bulk Bar -->
      <div id="keys-bulk-bar" style="display:none; align-items:center; justify-content:space-between; background:linear-gradient(90deg, rgba(239,35,60,0.18), rgba(185,16,44,0.18)); border:1px solid rgba(239,68,68,0.45); border-radius:14px; padding:12px 20px; margin-bottom:18px; gap:12px; flex-wrap:wrap; box-shadow:0 4px 20px rgba(0,0,0,0.3);">
        <div style="display:flex; align-items:center; gap:10px;">
          <span class="ap-badge ap-badge-red" id="keys-selected-count-badge" style="font-size:12px; font-weight:800; padding:4px 12px; background:rgba(239,68,68,0.25); border:1px solid #ff4d6d; color:#ffffff;">0 selected</span>
          <span style="font-size:13.5px; color:var(--ap-text); font-weight:700;">Bulk Options:</span>
        </div>
        <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
          <!-- Copy Selected Keys -->
          <button class="ap-btn ap-btn-ghost ap-btn-sm" style="color:#ff4d6d; border:1px solid rgba(239,68,68,0.4); background:rgba(239,68,68,0.1); font-weight:700; padding:6px 14px;" onclick="apBulkCopyKeys()">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14" style="margin-right:4px;"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>
            Copy Selected Keys
          </button>

          <!-- Delete Selected -->
          <button class="ap-btn ap-btn-ghost ap-btn-sm" style="color:#ef4444; border:1px solid rgba(239,68,68,0.4); background:rgba(239,68,68,0.1); font-weight:700; padding:6px 14px;" onclick="apBulkDeleteKeys(${app.id})">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14" style="margin-right:4px;"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
            Delete Selected
          </button>

          <!-- Clear -->
          <button class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:6px 12px; font-size:12px; color:var(--ap-muted2);" onclick="apClearKeysSelection()">
            Deselect All
          </button>
        </div>
      </div>

      <!-- Keys Table -->
      <div style="overflow-x:auto;">
        <table class="ap-table" id="ws-keys-table" style="font-size:13.5px;">
          <thead>
            <tr>
              <th style="padding:14px 16px; width:44px; text-align:center;">
                <input type="checkbox" id="keys-select-all" style="width:16px; height:16px; accent-color:#ef4444; cursor:pointer;" onchange="apToggleSelectAllKeys(this)" title="Select All Licenses"/>
              </th>
              <th style="padding:14px 18px;">License Key</th>
              <th style="padding:14px 18px;">Duration</th>
              <th style="padding:14px 18px;">Status</th>
              <th style="padding:14px 18px;">Used By</th>
              <th style="padding:14px 18px;">Created</th>
              <th style="padding:14px 18px; text-align:right;">Actions</th>
            </tr>
          </thead>
          <tbody>
            ${keys.length === 0 ? `
              <tr><td colspan="7" class="ap-empty" style="text-align:center; padding:44px 20px; font-size:14px;">No licenses generated for this app yet. Click "Generate Licenses" to create tokens.</td></tr>
            ` : keys.map(k => `
              <tr class="key-data-row">
                <td style="padding:16px 16px; text-align:center;">
                  <input type="checkbox" class="key-row-checkbox" value="${k.id}" data-key="${apAttr(k.key_value)}" style="width:16px; height:16px; accent-color:#ef4444; cursor:pointer;" onchange="apUpdateKeysBulkBar()"/>
                </td>
                <td style="padding:16px 18px; font-family:var(--ap-mono); font-size:14px; font-weight:700; color:#ffffff;">
                  <span>${apEsc(k.key_value)}</span>
                  <button class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:2px 8px; font-size:11px; margin-left:8px;" onclick="apCopy('${apAttr(k.key_value)}')">Copy</button>
                </td>
                <td style="padding:16px 18px; font-size:13px; font-weight:600;">${k.days} Days</td>
                <td style="padding:16px 18px;">
                  ${(k.is_blacklisted || String(k.assigned_to || '').startsWith('BLACKLISTED:'))
                    ? '<span class="ap-badge ap-badge-red" style="padding:4px 10px; font-size:11px; font-weight:800;">BLACKLISTED</span>'
                    : (k.used
                      ? '<span class="ap-badge ap-badge-gray" style="padding:4px 10px; font-size:11px;">Used</span>'
                      : '<span class="ap-badge ap-badge-green" style="padding:4px 10px; font-size:11px;">Available</span>')}
                </td>
                <td style="padding:16px 18px; font-size:13px; color:#cbd5e1;">${apEsc(k.assigned_to || '—')}</td>
                <td style="padding:16px 18px; font-size:12px; color:var(--ap-muted2);">${apEsc(k.created_at || '—')}</td>
                <td style="padding:16px 18px; text-align:right;">
                  <button class="ap-btn ap-btn-outline ap-btn-sm" style="font-size:12px; padding:4px 10px; margin-right:6px; color:#ff4d6d; border-color:rgba(239,68,68,0.4);" onclick="apOpenExtendKeyModal(${k.id}, '${apAttr(k.key_value)}')">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="12" height="12"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
                    Extend
                  </button>
                  <button class="ap-btn ap-btn-danger ap-btn-sm" style="padding:4px 10px; font-size:12px;" onclick="apDeleteAppKey(${k.id})">Delete</button>
                </td>
              </tr>
            `).join('')}
          </tbody>
        </table>
      </div>
    </div>
  `;
}

let apAppDocsCurrentLang = 'curl';
window._appDocsSnippets = {};

function apSelectAppDocsLang(lang) {
  apAppDocsCurrentLang = lang;
  document.querySelectorAll('.app-docs-lang-btn').forEach(b => {
    b.classList.toggle('ap-btn-primary', b.getAttribute('data-lang') === lang);
    b.classList.toggle('ap-btn-secondary', b.getAttribute('data-lang') !== lang);
  });
  const codeEl = document.getElementById('app-docs-code-pre');
  const labelEl = document.getElementById('app-docs-code-lang-label');
  if (codeEl && window._appDocsSnippets) {
    codeEl.textContent = window._appDocsSnippets[lang] || '';
  }
  if (labelEl) {
    const titles = { curl: 'cURL / Shell Command', python: 'Python (requests)', node: 'Node.js / JavaScript (fetch)', php: 'PHP (cURL / WooCommerce / Sellix)' };
    labelEl.textContent = titles[lang] || lang.toUpperCase();
  }
}

async function apRegenAppApiKey(appId) {
  const ok = await apConfirm({
    title: 'Regenerate REST API Key',
    message: 'Are you sure you want to regenerate the REST API key for this application? The previous key will be immediately revoked!',
    confirmText: 'Regenerate Key',
    cancelText: 'Cancel',
    type: 'danger'
  });
  if (!ok) return;
  const res = await apFetch(`/applications/${appId}/apikey/regenerate`, 'POST');
  if (res.success) {
    apToast('New REST API Key generated successfully!', 'success');
    if (apActiveApp) {
      await apRenderAppDocs(apActiveApp);
    }
  } else {
    apToast(res.message || 'Failed to regenerate API key', 'error');
  }
}

// ── Tab 4: Application-Specific REST API Documentation & API Key Management ─────

// ── Bulk Actions for Licenses ───────────────────────────────────────────────

function apToggleSelectAllKeys(masterCheckbox) {
  const isChecked = masterCheckbox.checked;
  const checkboxes = document.querySelectorAll('#ws-keys-table .key-row-checkbox');
  checkboxes.forEach(cb => {
    const row = cb.closest('tr');
    if (row && row.style.display !== 'none') {
      cb.checked = isChecked;
    }
  });
  apUpdateKeysBulkBar();
}

function apUpdateKeysBulkBar() {
  const checkboxes = Array.from(document.querySelectorAll('#ws-keys-table .key-row-checkbox'));
  const checked = checkboxes.filter(cb => cb.checked);
  const master = document.getElementById('keys-select-all');
  const bar = document.getElementById('keys-bulk-bar');
  const badge = document.getElementById('keys-selected-count-badge');

  if (master) {
    master.checked = checked.length > 0 && checked.length === checkboxes.length;
    master.indeterminate = checked.length > 0 && checked.length < checkboxes.length;
  }

  if (bar) {
    if (checked.length > 0) {
      bar.style.display = 'flex';
      if (badge) badge.textContent = `${checked.length} selected`;
    } else {
      bar.style.display = 'none';
    }
  }
}

function apClearKeysSelection() {
  const master = document.getElementById('keys-select-all');
  if (master) {
    master.checked = false;
    master.indeterminate = false;
  }
  document.querySelectorAll('#ws-keys-table .key-row-checkbox').forEach(cb => {
    cb.checked = false;
  });
  apUpdateKeysBulkBar();
}

function apBulkCopyKeys() {
  const checked = Array.from(document.querySelectorAll('#ws-keys-table .key-row-checkbox:checked'));
  const keyVals = checked.map(cb => cb.getAttribute('data-key')).filter(Boolean);
  if (keyVals.length === 0) return;
  const text = keyVals.join('\n');
  apCopy(text);
  apToast(`Copied ${keyVals.length} license keys!`, 'success');
}

async function apBulkDeleteKeys(appId) {
  const checked = Array.from(document.querySelectorAll('#ws-keys-table .key-row-checkbox:checked'));
  const ids = checked.map(cb => parseInt(cb.value)).filter(Boolean);
  if (ids.length === 0) {
    apToast('No licenses selected', 'warning');
    return;
  }

  const ok = await apConfirm({
    title: 'Bulk Delete Licenses',
    message: `Are you sure you want to permanently delete ${ids.length} selected license keys? This action cannot be reversed.`,
    confirmText: `Delete ${ids.length} Licenses`,
    type: 'danger'
  });
  if (!ok) return;

  const res = await apFetch('/keys/bulk-delete', {
    method: 'POST',
    body: JSON.stringify({ ids })
  });

  if (res && res.success) {
    apToast(res.message || `Deleted ${ids.length} licenses!`, 'success');
    await apRenderAppLicenses(apActiveApp);
  } else {
    apToast(res?.message || 'Failed to delete licenses', 'error');
  }
}


// ── Global Page: Files & Loader Hosting ─────────────────────────────────────
let apGlobalFilesList = [];
let apGlobalFilesApps = [];

async function apFilesPage() {
  const c = document.getElementById('ap-content');
  if (!c) return;

  const [filesRes, appsRes] = await Promise.all([
    apFetch('/files'),
    apFetch('/applications')
  ]);

  if (!filesRes || (filesRes.success === false && !filesRes.files_locked)) {
    c.innerHTML = `<div class="ap-card" style="padding:24px;text-align:center;max-width:540px;margin:24px auto;"><div class="ap-card-title" style="color:var(--ap-red);margin-bottom:6px;">Files Unavailable</div><div class="ap-card-sub" style="margin-bottom:14px;">${apEsc((filesRes && filesRes.message) || 'Failed to load files.')}</div><button type="button" class="ap-btn ap-btn-primary" onclick="apClearApiCache(); apFilesPage()">Retry</button></div>`;
    return;
  }

  if (filesRes && filesRes.files_locked) {
    c.innerHTML = `
      <div class="ap-card" style="padding:36px 26px; text-align:center; border:1px solid rgba(239,35,60,0.4);">
        <div style="font-size:18px; font-weight:800; color:#fff; margin-bottom:8px;">File Management Locked</div>
        <p style="font-size:13.5px; color:var(--ap-muted); max-width:520px; margin:0 auto 18px;">
          ${apEsc(filesRes.message || 'File Management is not included in Free Trial. Upgrade to Developer Plan (₹150/30d) or Seller Plan (₹399/30d).')}
        </p>
        <div style="display:flex;gap:10px;justify-content:center;flex-wrap:wrap;"><button class="ap-btn ap-btn-primary" onclick="apNav('plans', document.getElementById('ap-nav-plans'))">Buy Plan →</button><button class="ap-btn ap-btn-ghost" onclick="apNav('tickets', document.getElementById('ap-nav-tickets'))">Open Buy Ticket</button></div>
      </div>`;
    return;
  }

  const files = filesRes?.files || [];
  const apps = appsRes?.data || [];
  apGlobalFilesList = files;
  apGlobalFilesApps = apps;

  const totalDownloads = files.reduce((acc, f) => acc + (parseInt(f.download_count) || 0), 0);
  const totalSizeBytes = files.reduce((acc, f) => acc + (parseInt(f.file_size) || 0), 0);
  const totalSizeFormatted = apFormatBytes(totalSizeBytes);

  c.innerHTML = `
    <div style="display:flex; flex-direction:column; gap:24px;">
      
      <!-- Top Action & Info Bar -->
      <div class="ap-card" style="margin:0; padding:26px 30px; border-radius:18px;">
        <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:20px; flex-wrap:wrap; gap:16px;">
          <div>
            <div style="display:flex; align-items:center; gap:10px;">
              <h3 style="font-size:20px; font-weight:800; color:var(--ap-text);">Files &amp; Loader Hosting</h3>
              <span class="ap-badge ap-badge-red" style="font-size:11px; font-weight:700;">GitHub Style Raw CDN</span>
            </div>
            <p style="font-size:13px; color:var(--ap-muted2); margin-top:4px;">
              Upload DLLs, EXEs, cheat packages, or updates. Get instant, permanent direct raw download links for your loaders, bypasses, and software.
            </p>
          </div>
          <button class="ap-btn ap-btn-primary" style="padding:11px 22px; font-size:14px; font-weight:700;" onclick="apOpenUploadGlobalFileModal()">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="16" height="16"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
            Upload File / DLL
          </button>
        </div>

        <!-- Metrics Grid -->
        <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(200px, 1fr)); gap:16px; margin-top:16px;">
          <div style="background:var(--ap-bg-card); border:1px solid var(--ap-border); border-radius:12px; padding:16px 20px;">
            <div style="font-size:12px; font-weight:600; color:var(--ap-muted2); text-transform:uppercase; letter-spacing:0.5px;">Total Hosted Files</div>
            <div style="font-size:24px; font-weight:800; color:var(--ap-text); margin-top:4px;" id="global-files-stat-count">${files.length}</div>
          </div>
          <div style="background:var(--ap-bg-card); border:1px solid var(--ap-border); border-radius:12px; padding:16px 20px;">
            <div style="font-size:12px; font-weight:600; color:var(--ap-muted2); text-transform:uppercase; letter-spacing:0.5px;">Total Downloads</div>
            <div style="font-size:24px; font-weight:800; color:#22c55e; margin-top:4px;">${totalDownloads.toLocaleString()}</div>
          </div>
          <div style="background:var(--ap-bg-card); border:1px solid var(--ap-border); border-radius:12px; padding:16px 20px;">
            <div style="font-size:12px; font-weight:600; color:var(--ap-muted2); text-transform:uppercase; letter-spacing:0.5px;">Storage Used</div>
            <div style="font-size:24px; font-weight:800; color:#ff4d6d; margin-top:4px;">${totalSizeFormatted}</div>
          </div>
          <div style="background:var(--ap-bg-card); border:1px solid var(--ap-border); border-radius:12px; padding:16px 20px;">
            <div style="font-size:12px; font-weight:600; color:var(--ap-muted2); text-transform:uppercase; letter-spacing:0.5px;">Direct CDN Engine</div>
            <div style="font-size:14px; font-weight:700; color:#38bdf8; margin-top:8px; font-family:var(--ap-mono); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">Direct Raw Stream</div>
          </div>
        </div>
      </div>

      <!-- Live Search & Filtering -->
      <div class="ap-card" style="margin:0; padding:22px 30px; border-radius:18px;">
        <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:18px; flex-wrap:wrap; gap:14px;">
          <div style="display:flex; align-items:center; gap:12px; flex-wrap:wrap;">
            <div class="ap-search-wrapper" style="width:280px; max-width:100%; margin:0;">
              <div class="ap-search-icon">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="14" height="14"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
              </div>
              <input type="text" class="ap-search-input" placeholder="Search files by name..." oninput="apFilterGlobalFiles(this.value, document.getElementById('global-files-app-filter')?.value)"/>
            </div>

            <!-- Application Filter Dropdown -->
            <select class="ap-input" id="global-files-app-filter" style="padding:8px 14px; font-size:13px; min-width:180px;" onchange="apFilterGlobalFiles(document.querySelector('.ap-search-input')?.value, this.value)">
              <option value="">All Applications</option>
              ${apps.map(a => `<option value="${a.id}">${apEsc(a.name)}</option>`).join('')}
            </select>
          </div>

          <div style="font-size:12.5px; color:var(--ap-muted2);">
            Showing <strong id="global-files-shown-count" style="color:var(--ap-text);">${files.length}</strong> files
          </div>
        </div>

        <!-- Files Table Container -->
        <div id="global-files-table-wrap">
          ${apBuildGlobalFilesTableHtml(files)}
        </div>
      </div>

    </div>
  `;
}

function apBuildGlobalFilesTableHtml(files) {
  if (!files || files.length === 0) {
    return `
      <div style="text-align:center; padding:50px 20px; background:rgba(255,255,255,0.015); border-radius:14px; border:1px dashed var(--ap-border);">
        <div style="width:56px; height:56px; border-radius:16px; background:rgba(239,68,68,0.12); color:#ff4d6d; display:flex; align-items:center; justify-content:center; margin:0 auto 16px;">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="28" height="28"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="12" y1="18" x2="12" y2="12"/><line x1="9" y1="15" x2="12" y2="18"/><line x1="15" y1="15" x2="12" y2="18"/></svg>
        </div>
        <h4 style="font-size:16px; font-weight:700; color:var(--ap-text);">No files uploaded yet</h4>
        <p style="font-size:13px; color:var(--ap-muted2); max-width:420px; margin:6px auto 18px;">
          Upload your software's DLLs, executables, or configurations to generate instant permanent direct download links.
        </p>
        <button class="ap-btn ap-btn-primary ap-btn-sm" onclick="apOpenUploadGlobalFileModal()">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
          Upload Your First File
        </button>
      </div>
    `;
  }

  return `
    <div style="overflow-x:auto;">
      <table class="ap-table" style="width:100%; border-collapse:collapse;">
        <thead>
          <tr>
            <th style="padding:12px 16px; text-align:left;">File &amp; Name</th>
            <th style="padding:12px 16px; text-align:left;">Application</th>
            <th style="padding:12px 16px; text-align:left;">Size</th>
            <th style="padding:12px 16px; text-align:left;">Uploaded</th>
            <th style="padding:12px 16px; text-align:center;">Downloads</th>
            <th style="padding:12px 16px; text-align:left;">Direct Raw URL (GitHub Style)</th>
            <th style="padding:12px 16px; text-align:right;">Actions</th>
          </tr>
        </thead>
        <tbody>
          ${files.map(f => {
            const ext = (f.extension || 'FILE').toUpperCase();
            let badgeStyle = 'background:rgba(239,68,68,0.18); color:#ff4d6d; border:1px solid rgba(239,68,68,0.35);';
            if (ext === 'DLL') badgeStyle = 'background:rgba(239,35,60,0.22); color:#fecdd3; border:1px solid rgba(255,140,160,0.45);';
            else if (ext === 'EXE') badgeStyle = 'background:rgba(56,189,248,0.18); color:#38bdf8; border:1px solid rgba(56,189,248,0.35);';
            else if (ext === 'ZIP' || ext === 'RAR' || ext === '7Z') badgeStyle = 'background:rgba(245,158,11,0.18); color:#fbbf24; border:1px solid rgba(245,158,11,0.35);';
            else if (ext === 'SYS' || ext === 'BIN') badgeStyle = 'background:rgba(239,68,68,0.18); color:#f87171; border:1px solid rgba(239,68,68,0.35);';

            const dlUrl = f.download_url || `${window.location.origin}/files/download/${f.file_id}/${f.filename}`;

            return `
              <tr class="global-file-row" data-filename="${apAttr((f.filename || '').toLowerCase())}" data-appid="${f.application_id}">
                <td style="padding:14px 16px;">
                  <div style="display:flex; align-items:center; gap:12px;">
                    <span style="${badgeStyle} font-size:10px; font-weight:800; padding:3px 7px; border-radius:6px; letter-spacing:0.5px; font-family:var(--ap-mono);">
                      ${ext}
                    </span>
                    <div>
                      <div style="font-weight:700; color:var(--ap-text); font-size:14px;">${apEsc(f.filename)}</div>
                      <div style="font-size:11.5px; color:var(--ap-muted2); font-family:var(--ap-mono); margin-top:2px;">ID: ${apEsc(f.file_id)}</div>
                    </div>
                  </div>
                </td>
                <td style="padding:14px 16px;">
                  <span class="ap-badge ap-badge-red" style="font-size:11px; font-weight:700;">
                    ${apEsc(f.app_name || 'App #' + f.application_id)}
                  </span>
                </td>
                <td style="padding:14px 16px; font-size:13px; color:var(--ap-muted); font-family:var(--ap-mono); white-space:nowrap;">
                  ${f.formatted_size || apFormatBytes(f.file_size)}
                </td>
                <td style="padding:14px 16px; font-size:12.5px; color:var(--ap-muted2); white-space:nowrap;">
                  ${apEsc(f.created_at || 'Just now')}
                </td>
                <td style="padding:14px 16px; text-align:center;">
                  <span class="ap-badge ap-badge-blue" style="font-size:11.5px; font-weight:700;">
                    ${parseInt(f.download_count) || 0}
                  </span>
                </td>
                <td style="padding:14px 16px; min-width:240px; max-width:320px;">
                  <div style="display:flex; align-items:center; background:rgba(0,0,0,0.35); border:1px solid var(--ap-border); border-radius:8px; padding:4px 8px; gap:8px;">
                    <span style="font-size:11.5px; font-family:var(--ap-mono); color:#94a3b8; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; flex:1;">
                      ${dlUrl}
                    </span>
                    <button class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:3px 8px; font-size:11px; font-weight:700; flex-shrink:0; color:#ff4d6d; border:1px solid rgba(239,68,68,0.3);" onclick="apCopy('${dlUrl}', this)">
                      Copy Link
                    </button>
                  </div>
                </td>
                <td style="padding:14px 16px; text-align:right;">
                  <div style="display:flex; align-items:center; justify-content:flex-end; gap:8px;">
                    <!-- Test Download -->
                    <a href="${dlUrl}" target="_blank" download class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:5px 9px;" title="Direct Download Test">
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
                    </a>
                    <!-- Integration Code -->
                    <button class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:5px 9px; color:#38bdf8;" title="View Loader / C++ Integration Code" onclick="apShowFileCodeModal('${apAttr(f.file_id)}', '${apAttr(f.filename)}', '${apAttr(dlUrl)}')">
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>
                    </button>
                    <!-- Delete -->
                    <button class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:5px 9px; color:#ef4444;" title="Delete File" onclick="apDeleteGlobalAppFile(${f.id}, '${apAttr(f.filename)}')">
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
                    </button>
                  </div>
                </td>
              </tr>
            `;
          }).join('')}
        </tbody>
      </table>
    </div>
  `;
}

function apFilterGlobalFiles(query, appId) {
  query = (query || '').toLowerCase().trim();
  appId = (appId || '').toString().trim();
  const rows = document.querySelectorAll('#global-files-table-wrap .global-file-row');
  let count = 0;
  rows.forEach(r => {
    const fn = r.getAttribute('data-filename') || '';
    const rowApp = r.getAttribute('data-appid') || '';
    const matchesQuery = !query || fn.includes(query);
    const matchesApp = !appId || rowApp === appId;
    if (matchesQuery && matchesApp) {
      r.style.display = '';
      count++;
    } else {
      r.style.display = 'none';
    }
  });
  const counter = document.getElementById('global-files-shown-count');
  if (counter) counter.textContent = count;
}

function apOpenUploadGlobalFileModal() {
  const apps = apGlobalFilesApps || [];
  if (apps.length === 0) {
    apToast('Please create an application first before uploading files', 'warning');
    return;
  }

  let modal = document.getElementById('ws-upload-file-modal');
  if (!modal) {
    modal = document.createElement('div');
    modal.className = 'ap-modal-overlay hidden';
    modal.id = 'ws-upload-file-modal';
    document.body.appendChild(modal);
  }

  modal.innerHTML = `
    <div class="ap-modal" style="width:520px; max-width:calc(100vw - 32px); background:var(--ap-bg2); border:1px solid rgba(239,68,68,0.3); border-radius:18px; box-shadow:0 12px 40px rgba(0,0,0,0.6);">
      <div class="ap-modal-hd" style="display:flex; justify-content:space-between; align-items:center; padding:20px 24px; border-bottom:1px solid var(--ap-border);">
        <div style="display:flex; align-items:center; gap:10px;">
          <div style="width:38px; height:38px; border-radius:10px; background:rgba(239,35,60,0.18); color:#ff4d6d; display:flex; align-items:center; justify-content:center;">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="20" height="20"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="12" y1="18" x2="12" y2="12"/><line x1="9" y1="15" x2="12" y2="18"/><line x1="15" y1="15" x2="12" y2="18"/></svg>
          </div>
          <div>
            <h3 style="font-size:16px; font-weight:800; color:var(--ap-text);">Upload File / DLL</h3>
            <p style="font-size:12px; color:var(--ap-muted2); margin-top:2px;">Host files with permanent GitHub-style direct download links</p>
          </div>
        </div>
        <button class="ap-modal-close" style="background:none; border:none; color:var(--ap-muted); cursor:pointer; padding:6px;" onclick="document.getElementById('ws-upload-file-modal').classList.add('hidden')">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>

      <form id="app-upload-file-form" style="padding:22px 24px;" onsubmit="apSubmitGlobalFileUpload(event)">
        
        <!-- Application Selector -->
        <div style="margin-bottom:16px;">
          <label style="display:block; font-size:12px; font-weight:700; color:var(--ap-muted); margin-bottom:6px;">Target Application</label>
          <select class="ap-input" id="upload-app-select" style="width:100%; box-sizing:border-box;">
            ${apps.map(a => `<option value="${a.id}">${apEsc(a.name)}</option>`).join('')}
          </select>
        </div>

        <!-- Drag & Drop Zone -->
        <div id="file-drop-zone" style="border:2px dashed rgba(239,68,68,0.35); border-radius:14px; padding:28px 20px; text-align:center; background:rgba(255,255,255,0.015); cursor:pointer; transition:all 0.2s;" onclick="document.getElementById('file-input-field').click()">
          <input type="file" id="file-input-field" style="display:none;" onchange="apHandleFileSelect(this)"/>
          <div style="width:48px; height:48px; border-radius:12px; background:rgba(239,68,68,0.15); color:#ff4d6d; display:flex; align-items:center; justify-content:center; margin:0 auto 12px;">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="24" height="24"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
          </div>
          <div style="font-size:14px; font-weight:700; color:var(--ap-text);" id="file-drop-title">Click to browse or drop file here</div>
          <div style="font-size:12px; color:var(--ap-muted2); margin-top:4px;" id="file-drop-subtitle">Supports .dll, .exe, .zip, .sys, .bin, configs, etc. (up to 250MB)</div>
        </div>

        <div style="margin-top:18px;">
          <label style="display:block; font-size:12px; font-weight:700; color:var(--ap-muted); margin-bottom:6px;">Custom File Name (Optional)</label>
          <input type="text" class="ap-input" id="upload-custom-name" placeholder="e.g. CheatBypass.dll (leave blank to keep original)" style="width:100%; box-sizing:border-box;"/>
        </div>

        <div style="margin-top:14px;">
          <label style="display:block; font-size:12px; font-weight:700; color:var(--ap-muted); margin-bottom:6px;">Custom Download ID (Optional)</label>
          <input type="text" class="ap-input" id="upload-custom-id" placeholder="e.g. cheat_v1 (alphanumeric, auto-generated if blank)" style="width:100%; box-sizing:border-box;"/>
        </div>

        <!-- Progress bar container -->
        <div id="upload-progress-wrap" style="display:none; margin-top:16px;">
          <div style="display:flex; justify-content:space-between; font-size:12px; margin-bottom:6px;">
            <span style="color:var(--ap-muted);">Uploading file...</span>
            <span id="upload-progress-pct" style="color:#ff4d6d; font-weight:700;">0%</span>
          </div>
          <div style="width:100%; height:6px; background:rgba(255,255,255,0.08); border-radius:3px; overflow:hidden;">
            <div id="upload-progress-bar" style="width:0%; height:100%; background:linear-gradient(90deg, #ef233c, #ef4444); transition:width 0.2s;"></div>
          </div>
        </div>

        <div style="display:flex; justify-content:flex-end; gap:12px; margin-top:22px;">
          <button type="button" class="ap-btn ap-btn-ghost" onclick="document.getElementById('ws-upload-file-modal').classList.add('hidden')">Cancel</button>
          <button type="submit" class="ap-btn ap-btn-primary" id="upload-submit-btn" style="padding:10px 22px; font-weight:700;">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
            Upload Now
          </button>
        </div>
      </form>
    </div>
  `;

  // Drag & drop handlers
  const dropZone = modal.querySelector('#file-drop-zone');
  if (dropZone) {
    ['dragenter', 'dragover'].forEach(evt => {
      dropZone.addEventListener(evt, (e) => {
        e.preventDefault();
        dropZone.style.borderColor = '#ff4d6d';
        dropZone.style.background = 'rgba(239,68,68,0.08)';
      });
    });
    ['dragleave', 'drop'].forEach(evt => {
      dropZone.addEventListener(evt, (e) => {
        e.preventDefault();
        dropZone.style.borderColor = 'rgba(239,68,68,0.35)';
        dropZone.style.background = 'rgba(255,255,255,0.015)';
      });
    });
    dropZone.addEventListener('drop', (e) => {
      if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0]) {
        const inp = document.getElementById('file-input-field');
        inp.files = e.dataTransfer.files;
        apHandleFileSelect(inp);
      }
    });
  }

  modal.classList.remove('hidden');
}

async function apSubmitGlobalFileUpload(e) {
  e.preventDefault();
  const input = document.getElementById('file-input-field');
  if (!input || !input.files || !input.files[0]) {
    apToast('Please select a file to upload', 'error');
    return;
  }

  const appId = document.getElementById('upload-app-select')?.value;
  if (!appId) {
    apToast('Please select a target application', 'error');
    return;
  }

  const file = input.files[0];
  const customName = (document.getElementById('upload-custom-name')?.value || '').trim();
  const customId = (document.getElementById('upload-custom-id')?.value || '').trim();

  const fd = new FormData();
  fd.append('file', file);
  fd.append('application_id', appId);
  if (customName) fd.append('custom_name', customName);
  if (customId) fd.append('file_id', customId);

  const submitBtn = document.getElementById('upload-submit-btn');
  const progressWrap = document.getElementById('upload-progress-wrap');
  const progressBar = document.getElementById('upload-progress-bar');
  const progressPct = document.getElementById('upload-progress-pct');

  if (submitBtn) {
    submitBtn.disabled = true;
    submitBtn.innerHTML = `<div class="ap-spinner" style="width:14px; height:14px; margin-right:6px;"></div> Uploading...`;
  }
  if (progressWrap) progressWrap.style.display = 'block';

  try {
    const xhr = new XMLHttpRequest();
    xhr.open('POST', `/api/auth-platform/files/upload`);
    
    xhr.upload.onprogress = (evt) => {
      if (evt.lengthComputable && progressBar && progressPct) {
        const pct = Math.round((evt.loaded / evt.total) * 100);
        progressBar.style.width = pct + '%';
        progressPct.textContent = pct + '%';
      }
    };

    xhr.onload = async () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        let data = {};
        try { data = JSON.parse(xhr.responseText || '{}'); } catch(e) {}
        if (data.success) {
          apToast(data.message || 'File uploaded successfully!', 'success');
          document.getElementById('ws-upload-file-modal')?.classList.add('hidden');
          if (apCurrentPage === 'files') {
            await apFilesPage();
          } else if (apActiveApp) {
            await apRenderAppFiles(apActiveApp);
          }
        } else {
          apToast(data.message || 'Failed to upload file', 'error');
          if (submitBtn) {
            submitBtn.disabled = false;
            submitBtn.innerHTML = 'Upload Now';
          }
        }
      } else {
        try {
          const errData = JSON.parse(xhr.responseText || '{}');
          apToast(errData.message || 'Upload failed', 'error');
        } catch(e) {
          apToast('Upload failed with status ' + xhr.status, 'error');
        }
        if (submitBtn) {
          submitBtn.disabled = false;
          submitBtn.innerHTML = 'Upload Now';
        }
      }
    };

    xhr.onerror = () => {
      apToast('Network error while uploading', 'error');
      if (submitBtn) {
        submitBtn.disabled = false;
        submitBtn.innerHTML = 'Upload Now';
      }
    };

    xhr.send(fd);
  } catch(err) {
    console.error('Upload exception:', err);
    apToast('An error occurred during upload', 'error');
    if (submitBtn) {
      submitBtn.disabled = false;
      submitBtn.innerHTML = 'Upload Now';
    }
  }
}

async function apDeleteGlobalAppFile(fileId, fileName) {
  const ok = await apConfirm({
    title: 'Delete File',
    message: `Are you sure you want to permanently delete '${fileName}'? Direct download links using this file will stop working immediately.`,
    confirmText: 'Delete File',
    type: 'danger'
  });
  if (!ok) return;

  const res = await apFetch(`/files/${fileId}`, { method: 'DELETE' });
  if (res && res.success) {
    apToast('File deleted successfully', 'success');
    await apFilesPage();
  } else {
    apToast(res?.message || 'Failed to delete file', 'error');
  }
}


// ── Tab: Application Files & DLL Hosting (GitHub-Style Direct URLs) ─────────

let apCurrentAppFiles = [];

function apFormatBytes(bytes) {
  if (!bytes || bytes === 0) return '0 B';
  const k = 1024;
  const sizes = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

async function apRenderAppFiles(app) {
  const target = document.getElementById('app-ws-content');
  if (!target) return;
  target.innerHTML = `<div class="ap-loading"><div class="ap-spinner"></div></div>`;

  let files = [];
  try {
    const res = await apFetch(`/applications/${app.id}/files`);
    files = res?.files || [];
    apCurrentAppFiles = files;
  } catch(e) {
    console.error('Failed to load files:', e);
  }

  const totalDownloads = files.reduce((acc, f) => acc + (parseInt(f.download_count) || 0), 0);
  const totalSizeBytes = files.reduce((acc, f) => acc + (parseInt(f.file_size) || 0), 0);
  const totalSizeFormatted = apFormatBytes(totalSizeBytes);

  target.innerHTML = `
    <div style="display:flex; flex-direction:column; gap:24px;">
      
      <!-- Top Action & Info Bar -->
      <div class="ap-card" style="margin:0; padding:26px 30px; border-radius:18px;">
        <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:20px; flex-wrap:wrap; gap:16px;">
          <div>
            <div style="display:flex; align-items:center; gap:10px;">
              <h3 style="font-size:20px; font-weight:800; color:var(--ap-text);">Files &amp; Loader Hosting</h3>
              <span class="ap-badge ap-badge-red" style="font-size:11px; font-weight:700;">GitHub Style Raw CDN</span>
            </div>
            <p style="font-size:13px; color:var(--ap-muted2); margin-top:4px;">
              Upload DLLs, EXEs, cheat packages, or updates. Get instant, permanent direct raw download links for your loaders, bypasses, and software.
            </p>
          </div>
          <button class="ap-btn ap-btn-primary" style="padding:11px 22px; font-size:14px; font-weight:700;" onclick="apOpenUploadAppFileModal(${app.id})">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="16" height="16"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
            Upload File / DLL
          </button>
        </div>

        <!-- Metrics Grid -->
        <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(200px, 1fr)); gap:16px; margin-top:16px;">
          <div style="background:var(--ap-bg-card); border:1px solid var(--ap-border); border-radius:12px; padding:16px 20px;">
            <div style="font-size:12px; font-weight:600; color:var(--ap-muted2); text-transform:uppercase; letter-spacing:0.5px;">Hosted Files</div>
            <div style="font-size:24px; font-weight:800; color:var(--ap-text); margin-top:4px;" id="files-stat-count">${files.length}</div>
          </div>
          <div style="background:var(--ap-bg-card); border:1px solid var(--ap-border); border-radius:12px; padding:16px 20px;">
            <div style="font-size:12px; font-weight:600; color:var(--ap-muted2); text-transform:uppercase; letter-spacing:0.5px;">Total Downloads</div>
            <div style="font-size:24px; font-weight:800; color:#22c55e; margin-top:4px;" id="files-stat-downloads">${totalDownloads.toLocaleString()}</div>
          </div>
          <div style="background:var(--ap-bg-card); border:1px solid var(--ap-border); border-radius:12px; padding:16px 20px;">
            <div style="font-size:12px; font-weight:600; color:var(--ap-muted2); text-transform:uppercase; letter-spacing:0.5px;">Storage Used</div>
            <div style="font-size:24px; font-weight:800; color:#ff4d6d; margin-top:4px;" id="files-stat-size">${totalSizeFormatted}</div>
          </div>
          <div style="background:var(--ap-bg-card); border:1px solid var(--ap-border); border-radius:12px; padding:16px 20px;">
            <div style="font-size:12px; font-weight:600; color:var(--ap-muted2); text-transform:uppercase; letter-spacing:0.5px;">Direct CDN Engine</div>
            <div style="font-size:14px; font-weight:700; color:#38bdf8; margin-top:8px; font-family:var(--ap-mono); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">Direct Raw Stream</div>
          </div>
        </div>
      </div>

      <!-- Live Search & Filtering -->
      <div class="ap-card" style="margin:0; padding:22px 30px; border-radius:18px;">
        <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:18px; flex-wrap:wrap; gap:14px;">
          <div class="ap-search-wrapper" style="width:320px; max-width:100%; margin:0;">
            <div class="ap-search-icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="14" height="14"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
            </div>
            <input type="text" class="ap-search-input" placeholder="Search files by name..." oninput="apFilterAppFiles(this.value)"/>
          </div>
          <div style="font-size:12.5px; color:var(--ap-muted2);">
            Showing <strong id="files-shown-count" style="color:var(--ap-text);">${files.length}</strong> files
          </div>
        </div>

        <!-- Files Table Container -->
        <div id="app-files-table-wrap">
          ${apBuildFilesTableHtml(files, app.id)}
        </div>
      </div>

    </div>
  `;
}

function apBuildFilesTableHtml(files, appId) {
  if (!files || files.length === 0) {
    return `
      <div style="text-align:center; padding:50px 20px; background:rgba(255,255,255,0.015); border-radius:14px; border:1px dashed var(--ap-border);">
        <div style="width:56px; height:56px; border-radius:16px; background:rgba(239,68,68,0.12); color:#ff4d6d; display:flex; align-items:center; justify-content:center; margin:0 auto 16px;">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="28" height="28"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="12" y1="18" x2="12" y2="12"/><line x1="9" y1="15" x2="12" y2="18"/><line x1="15" y1="15" x2="12" y2="18"/></svg>
        </div>
        <h4 style="font-size:16px; font-weight:700; color:var(--ap-text);">No files uploaded yet</h4>
        <p style="font-size:13px; color:var(--ap-muted2); max-width:420px; margin:6px auto 18px;">
          Upload your software's DLLs, executables, or configurations to generate instant permanent direct download links.
        </p>
        <button class="ap-btn ap-btn-primary ap-btn-sm" onclick="apOpenUploadAppFileModal(${appId})">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
          Upload Your First File
        </button>
      </div>
    `;
  }

  return `
    <div style="overflow-x:auto;">
      <table class="ap-table" style="width:100%; border-collapse:collapse;">
        <thead>
          <tr>
            <th style="padding:12px 16px; text-align:left;">File &amp; Name</th>
            <th style="padding:12px 16px; text-align:left;">Size</th>
            <th style="padding:12px 16px; text-align:left;">Uploaded</th>
            <th style="padding:12px 16px; text-align:center;">Downloads</th>
            <th style="padding:12px 16px; text-align:left;">Direct Raw URL (GitHub Style)</th>
            <th style="padding:12px 16px; text-align:right;">Actions</th>
          </tr>
        </thead>
        <tbody>
          ${files.map(f => {
            const ext = (f.extension || 'FILE').toUpperCase();
            let badgeStyle = 'background:rgba(239,68,68,0.18); color:#ff4d6d; border:1px solid rgba(239,68,68,0.35);';
            if (ext === 'DLL') badgeStyle = 'background:rgba(239,35,60,0.22); color:#fecdd3; border:1px solid rgba(255,140,160,0.45);';
            else if (ext === 'EXE') badgeStyle = 'background:rgba(56,189,248,0.18); color:#38bdf8; border:1px solid rgba(56,189,248,0.35);';
            else if (ext === 'ZIP' || ext === 'RAR' || ext === '7Z') badgeStyle = 'background:rgba(245,158,11,0.18); color:#fbbf24; border:1px solid rgba(245,158,11,0.35);';
            else if (ext === 'SYS' || ext === 'BIN') badgeStyle = 'background:rgba(239,68,68,0.18); color:#f87171; border:1px solid rgba(239,68,68,0.35);';

            const dlUrl = f.download_url || `${window.location.origin}/files/download/${f.file_id}/${f.filename}`;

            return `
              <tr class="file-row" data-filename="${apAttr((f.filename || '').toLowerCase())}">
                <td style="padding:14px 16px;">
                  <div style="display:flex; align-items:center; gap:12px;">
                    <span style="${badgeStyle} font-size:10px; font-weight:800; padding:3px 7px; border-radius:6px; letter-spacing:0.5px; font-family:var(--ap-mono);">
                      ${ext}
                    </span>
                    <div>
                      <div style="font-weight:700; color:var(--ap-text); font-size:14px;">${apEsc(f.filename)}</div>
                      <div style="font-size:11.5px; color:var(--ap-muted2); font-family:var(--ap-mono); margin-top:2px;">ID: ${apEsc(f.file_id)}</div>
                    </div>
                  </div>
                </td>
                <td style="padding:14px 16px; font-size:13px; color:var(--ap-muted); font-family:var(--ap-mono); white-space:nowrap;">
                  ${f.formatted_size || apFormatBytes(f.file_size)}
                </td>
                <td style="padding:14px 16px; font-size:12.5px; color:var(--ap-muted2); white-space:nowrap;">
                  ${apEsc(f.created_at || 'Just now')}
                </td>
                <td style="padding:14px 16px; text-align:center;">
                  <span class="ap-badge ap-badge-blue" style="font-size:11.5px; font-weight:700;">
                    ${parseInt(f.download_count) || 0}
                  </span>
                </td>
                <td style="padding:14px 16px; min-width:240px; max-width:320px;">
                  <div style="display:flex; align-items:center; background:rgba(0,0,0,0.35); border:1px solid var(--ap-border); border-radius:8px; padding:4px 8px; gap:8px;">
                    <span style="font-size:11.5px; font-family:var(--ap-mono); color:#94a3b8; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; flex:1;">
                      ${dlUrl}
                    </span>
                    <button class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:3px 8px; font-size:11px; font-weight:700; flex-shrink:0; color:#ff4d6d; border:1px solid rgba(239,68,68,0.3);" onclick="apCopy('${dlUrl}', this)">
                      Copy Link
                    </button>
                  </div>
                </td>
                <td style="padding:14px 16px; text-align:right;">
                  <div style="display:flex; align-items:center; justify-content:flex-end; gap:8px;">
                    <!-- Test Download -->
                    <a href="${dlUrl}" target="_blank" download class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:5px 9px;" title="Direct Download Test">
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
                    </a>
                    <!-- Integration Code -->
                    <button class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:5px 9px; color:#38bdf8;" title="View Loader / C++ Integration Code" onclick="apShowFileCodeModal('${apAttr(f.file_id)}', '${apAttr(f.filename)}', '${apAttr(dlUrl)}')">
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>
                    </button>
                    <!-- Delete -->
                    <button class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:5px 9px; color:#ef4444;" title="Delete File" onclick="apDeleteAppFile(${f.id}, '${apAttr(f.filename)}', ${appId})">
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
                    </button>
                  </div>
                </td>
              </tr>
            `;
          }).join('')}
        </tbody>
      </table>
    </div>
  `;
}

function apFilterAppFiles(q) {
  q = (q || '').toLowerCase().trim();
  const rows = document.querySelectorAll('#app-files-table-wrap .file-row');
  let count = 0;
  rows.forEach(r => {
    const fn = r.getAttribute('data-filename') || '';
    if (!q || fn.includes(q)) {
      r.style.display = '';
      count++;
    } else {
      r.style.display = 'none';
    }
  });
  const counter = document.getElementById('files-shown-count');
  if (counter) counter.textContent = count;
}

function apOpenUploadAppFileModal(appId) {
  let modal = document.getElementById('ws-upload-file-modal');
  if (!modal) {
    modal = document.createElement('div');
    modal.className = 'ap-modal-overlay hidden';
    modal.id = 'ws-upload-file-modal';
    document.body.appendChild(modal);
  }

  modal.innerHTML = `
    <div class="ap-modal" style="width:520px; max-width:calc(100vw - 32px); background:var(--ap-bg2); border:1px solid rgba(239,68,68,0.3); border-radius:18px; box-shadow:0 12px 40px rgba(0,0,0,0.6);">
      <div class="ap-modal-hd" style="display:flex; justify-content:space-between; align-items:center; padding:20px 24px; border-bottom:1px solid var(--ap-border);">
        <div style="display:flex; align-items:center; gap:10px;">
          <div style="width:38px; height:38px; border-radius:10px; background:rgba(239,35,60,0.18); color:#ff4d6d; display:flex; align-items:center; justify-content:center;">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="20" height="20"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="12" y1="18" x2="12" y2="12"/><line x1="9" y1="15" x2="12" y2="18"/><line x1="15" y1="15" x2="12" y2="18"/></svg>
          </div>
          <div>
            <h3 style="font-size:16px; font-weight:800; color:var(--ap-text);">Upload File / DLL</h3>
            <p style="font-size:12px; color:var(--ap-muted2); margin-top:2px;">Host files with permanent GitHub-style direct download links</p>
          </div>
        </div>
        <button class="ap-modal-close" style="background:none; border:none; color:var(--ap-muted); cursor:pointer; padding:6px;" onclick="document.getElementById('ws-upload-file-modal').classList.add('hidden')">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>

      <form id="app-upload-file-form" style="padding:22px 24px;" onsubmit="apSubmitAppFileUpload(event, ${appId})">
        
        <!-- Drag & Drop Zone -->
        <div id="file-drop-zone" style="border:2px dashed rgba(239,68,68,0.35); border-radius:14px; padding:28px 20px; text-align:center; background:rgba(255,255,255,0.015); cursor:pointer; transition:all 0.2s;" onclick="document.getElementById('file-input-field').click()">
          <input type="file" id="file-input-field" style="display:none;" onchange="apHandleFileSelect(this)"/>
          <div style="width:48px; height:48px; border-radius:12px; background:rgba(239,68,68,0.15); color:#ff4d6d; display:flex; align-items:center; justify-content:center; margin:0 auto 12px;">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="24" height="24"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
          </div>
          <div style="font-size:14px; font-weight:700; color:var(--ap-text);" id="file-drop-title">Click to browse or drop file here</div>
          <div style="font-size:12px; color:var(--ap-muted2); margin-top:4px;" id="file-drop-subtitle">Supports .dll, .exe, .zip, .sys, .bin, configs, etc. (up to 250MB)</div>
        </div>

        <div style="margin-top:18px;">
          <label style="display:block; font-size:12px; font-weight:700; color:var(--ap-muted); margin-bottom:6px;">Custom File Name (Optional)</label>
          <input type="text" class="ap-input" id="upload-custom-name" placeholder="e.g. CheatBypass.dll (leave blank to keep original)" style="width:100%; box-sizing:border-box;"/>
        </div>

        <div style="margin-top:14px;">
          <label style="display:block; font-size:12px; font-weight:700; color:var(--ap-muted); margin-bottom:6px;">Custom Download ID (Optional)</label>
          <input type="text" class="ap-input" id="upload-custom-id" placeholder="e.g. cheat_v1 (alphanumeric, auto-generated if blank)" style="width:100%; box-sizing:border-box;"/>
        </div>

        <!-- Progress bar container -->
        <div id="upload-progress-wrap" style="display:none; margin-top:16px;">
          <div style="display:flex; justify-content:space-between; font-size:12px; margin-bottom:6px;">
            <span style="color:var(--ap-muted);">Uploading file...</span>
            <span id="upload-progress-pct" style="color:#ff4d6d; font-weight:700;">0%</span>
          </div>
          <div style="width:100%; height:6px; background:rgba(255,255,255,0.08); border-radius:3px; overflow:hidden;">
            <div id="upload-progress-bar" style="width:0%; height:100%; background:linear-gradient(90deg, #ef233c, #ef4444); transition:width 0.2s;"></div>
          </div>
        </div>

        <div style="display:flex; justify-content:flex-end; gap:12px; margin-top:22px;">
          <button type="button" class="ap-btn ap-btn-ghost" onclick="document.getElementById('ws-upload-file-modal').classList.add('hidden')">Cancel</button>
          <button type="submit" class="ap-btn ap-btn-primary" id="upload-submit-btn" style="padding:10px 22px; font-weight:700;">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
            Upload Now
          </button>
        </div>
      </form>
    </div>
  `;

  // Drag & drop handlers
  const dropZone = modal.querySelector('#file-drop-zone');
  if (dropZone) {
    ['dragenter', 'dragover'].forEach(evt => {
      dropZone.addEventListener(evt, (e) => {
        e.preventDefault();
        dropZone.style.borderColor = '#ff4d6d';
        dropZone.style.background = 'rgba(239,68,68,0.08)';
      });
    });
    ['dragleave', 'drop'].forEach(evt => {
      dropZone.addEventListener(evt, (e) => {
        e.preventDefault();
        dropZone.style.borderColor = 'rgba(239,68,68,0.35)';
        dropZone.style.background = 'rgba(255,255,255,0.015)';
      });
    });
    dropZone.addEventListener('drop', (e) => {
      if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0]) {
        const inp = document.getElementById('file-input-field');
        inp.files = e.dataTransfer.files;
        apHandleFileSelect(inp);
      }
    });
  }

  modal.classList.remove('hidden');
}

function apHandleFileSelect(input) {
  if (!input.files || !input.files[0]) return;
  const f = input.files[0];
  const title = document.getElementById('file-drop-title');
  const sub = document.getElementById('file-drop-subtitle');
  if (title) title.innerHTML = `<span style="color:#22c55e;">\u2713 Selected:</span> ${apEsc(f.name)}`;
  if (sub) sub.textContent = `Size: ${apFormatBytes(f.size)}`;
  
  const customName = document.getElementById('upload-custom-name');
  if (customName && !customName.value) {
    customName.value = f.name;
  }
}

async function apSubmitAppFileUpload(e, appId) {
  e.preventDefault();
  const input = document.getElementById('file-input-field');
  if (!input || !input.files || !input.files[0]) {
    apToast('Please select a file to upload', 'error');
    return;
  }

  const file = input.files[0];
  const customName = (document.getElementById('upload-custom-name')?.value || '').trim();
  const customId = (document.getElementById('upload-custom-id')?.value || '').trim();

  const fd = new FormData();
  fd.append('file', file);
  if (customName) fd.append('custom_name', customName);
  if (customId) fd.append('file_id', customId);

  const submitBtn = document.getElementById('upload-submit-btn');
  const progressWrap = document.getElementById('upload-progress-wrap');
  const progressBar = document.getElementById('upload-progress-bar');
  const progressPct = document.getElementById('upload-progress-pct');

  if (submitBtn) {
    submitBtn.disabled = true;
    submitBtn.innerHTML = `<div class="ap-spinner" style="width:14px; height:14px; margin-right:6px;"></div> Uploading...`;
  }
  if (progressWrap) progressWrap.style.display = 'block';

  try {
    const xhr = new XMLHttpRequest();
    xhr.open('POST', `/api/auth-platform/applications/${appId}/files`);
    
    xhr.upload.onprogress = (evt) => {
      if (evt.lengthComputable && progressBar && progressPct) {
        const pct = Math.round((evt.loaded / evt.total) * 100);
        progressBar.style.width = pct + '%';
        progressPct.textContent = pct + '%';
      }
    };

    xhr.onload = async () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        let data = {};
        try { data = JSON.parse(xhr.responseText || '{}'); } catch(e) {}
        if (data.success) {
          apToast(data.message || 'File uploaded successfully!', 'success');
          document.getElementById('ws-upload-file-modal')?.classList.add('hidden');
          await apRenderAppFiles(apActiveApp);
        } else {
          apToast(data.message || 'Failed to upload file', 'error');
          if (submitBtn) {
            submitBtn.disabled = false;
            submitBtn.innerHTML = 'Upload Now';
          }
        }
      } else {
        try {
          const errData = JSON.parse(xhr.responseText || '{}');
          apToast(errData.message || 'Upload failed', 'error');
        } catch(e) {
          apToast('Upload failed with status ' + xhr.status, 'error');
        }
        if (submitBtn) {
          submitBtn.disabled = false;
          submitBtn.innerHTML = 'Upload Now';
        }
      }
    };

    xhr.onerror = () => {
      apToast('Network error while uploading', 'error');
      if (submitBtn) {
        submitBtn.disabled = false;
        submitBtn.innerHTML = 'Upload Now';
      }
    };

    xhr.send(fd);
  } catch(err) {
    console.error('Upload exception:', err);
    apToast('An error occurred during upload', 'error');
    if (submitBtn) {
      submitBtn.disabled = false;
      submitBtn.innerHTML = 'Upload Now';
    }
  }
}

async function apDeleteAppFile(fileId, fileName, appId) {
  const ok = await apConfirm({
    title: 'Delete File',
    message: `Are you sure you want to permanently delete '${fileName}'? Direct download links using this file will stop working immediately.`,
    confirmText: 'Delete File',
    type: 'danger'
  });
  if (!ok) return;

  const res = await apFetch(`/files/${fileId}`, { method: 'DELETE' });
  if (res && res.success) {
    apToast('File deleted successfully', 'success');
    await apRenderAppFiles(apActiveApp);
  } else {
    apToast(res?.message || 'Failed to delete file', 'error');
  }
}

function apShowFileCodeModal(fileId, fileName, url) {
  let modal = document.getElementById('ws-file-code-modal');
  if (!modal) {
    modal = document.createElement('div');
    modal.className = 'ap-modal-overlay hidden';
    modal.id = 'ws-file-code-modal';
    document.body.appendChild(modal);
  }

  const cppCode = `// ===================================================================
// C++ Loader Integration (URLDownloadToFile / WinINet)
// ===================================================================
#include <windows.h>
#include <urlmon.h>
#include <iostream>
#pragma comment(lib, "urlmon.lib")

bool DownloadPayload() {
    LPCSTR downloadUrl = "${url}";
    LPCSTR destination = "C:\\\\Windows\\\\Temp\\\\${fileName}";

    std::cout << "[+] Downloading ${fileName} from ELITE AUTH..." << std::endl;
    HRESULT hr = URLDownloadToFileA(NULL, downloadUrl, destination, 0, NULL);
    if (SUCCEEDED(hr)) {
        std::cout << "[+] Successfully downloaded: " << destination << std::endl;
        return true;
    } else {
        std::cout << "[-] Failed to download file. Error: 0x" << std::hex << hr << std::endl;
        return false;
    }
}`;

  const csharpCode = `// ===================================================================
// C# .NET Loader Integration
// ===================================================================
using System;
using System.IO;
using System.Net;

class Loader {
    public static void DownloadFile() {
        string url = "${url}";
        string path = Path.Combine(Path.GetTempPath(), "${fileName}");

        using (var client = new WebClient()) {
            Console.WriteLine("[+] Downloading " + "${fileName}" + "...");
            client.DownloadFile(url, path);
            Console.WriteLine("[+] Saved to: " + path);
        }
    }
}`;

  const pythonCode = `# ===================================================================
# Python Loader Integration
# ===================================================================
import requests

url = "${url}"
filename = "${fileName}"

print(f"[+] Downloading {filename} from ELITE AUTH...")
response = requests.get(url, stream=True)
if response.status_code == 200:
    with open(filename, "wb") as f:
        for chunk in response.iter_content(chunk_size=8192):
            f.write(chunk)
    print(f"[+] Successfully saved {filename}")
else:
    print(f"[-] Download failed: {response.status_code}")`;

  const curlCode = `# ===================================================================
# cURL & PowerShell Direct Download
# ===================================================================

# cURL:
curl -L -o "${fileName}" "${url}"

# PowerShell:
Invoke-WebRequest -Uri "${url}" -OutFile "${fileName}"`;

  modal.innerHTML = `
    <div class="ap-modal" style="width:680px; max-width:calc(100vw - 32px); background:var(--ap-bg2); border:1px solid rgba(239,68,68,0.3); border-radius:18px; box-shadow:0 12px 40px rgba(0,0,0,0.6);">
      <div class="ap-modal-hd" style="display:flex; justify-content:space-between; align-items:center; padding:20px 24px; border-bottom:1px solid var(--ap-border);">
        <div style="display:flex; align-items:center; gap:10px;">
          <div style="width:38px; height:38px; border-radius:10px; background:rgba(56,189,248,0.18); color:#38bdf8; display:flex; align-items:center; justify-content:center;">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="20" height="20"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>
          </div>
          <div>
            <h3 style="font-size:16px; font-weight:800; color:var(--ap-text);">Loader Integration Code</h3>
            <p style="font-size:12px; color:var(--ap-muted2); margin-top:2px;">Direct download snippets for ${apEsc(fileName)}</p>
          </div>
        </div>
        <button class="ap-modal-close" style="background:none; border:none; color:var(--ap-muted); cursor:pointer; padding:6px;" onclick="document.getElementById('ws-file-code-modal').classList.add('hidden')">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>

      <div style="padding:20px 24px;">
        <!-- Language Switcher Tabs -->
        <div style="display:flex; gap:8px; margin-bottom:14px; border-bottom:1px solid var(--ap-border); padding-bottom:10px;">
          <button class="ap-btn ap-btn-primary ap-btn-sm file-code-tab-btn" data-lang="cpp" onclick="apSwitchCodeTab('cpp', this)">C++ (WinINet)</button>
          <button class="ap-btn ap-btn-ghost ap-btn-sm file-code-tab-btn" data-lang="csharp" onclick="apSwitchCodeTab('csharp', this)">C# (.NET)</button>
          <button class="ap-btn ap-btn-ghost ap-btn-sm file-code-tab-btn" data-lang="python" onclick="apSwitchCodeTab('python', this)">Python</button>
          <button class="ap-btn ap-btn-ghost ap-btn-sm file-code-tab-btn" data-lang="curl" onclick="apSwitchCodeTab('curl', this)">cURL / PowerShell</button>
        </div>

        <!-- Snippets -->
        <div style="position:relative;">
          <pre id="file-code-block" style="background:#09090d; border:1px solid rgba(255,255,255,0.08); border-radius:12px; padding:16px; font-family:var(--ap-mono); font-size:12px; color:#f8fafc; line-height:1.6; max-height:300px; overflow-y:auto; white-space:pre-wrap; margin:0;"></pre>
          <button class="ap-btn ap-btn-primary ap-btn-sm" style="position:absolute; top:12px; right:12px;" onclick="apCopy(document.getElementById('file-code-block').textContent, this)">
            Copy Snippet
          </button>
        </div>

        <div style="display:flex; justify-content:space-between; align-items:center; margin-top:16px; background:rgba(239,68,68,0.08); border:1px solid rgba(239,68,68,0.22); border-radius:10px; padding:10px 14px;">
          <div style="font-size:12px; color:#ff4d6d; font-family:var(--ap-mono); overflow:hidden; text-overflow:ellipsis; white-space:nowrap; max-width:480px;">
            ${url}
          </div>
          <button class="ap-btn ap-btn-ghost ap-btn-sm" style="color:#ff4d6d; font-weight:700;" onclick="apCopy('${url}', this)">
            Copy Link
          </button>
        </div>
      </div>
    </div>
  `;

  window._fileCodeSnippets = {
    cpp: cppCode,
    csharp: csharpCode,
    python: pythonCode,
    curl: curlCode
  };

  const codeBlock = modal.querySelector('#file-code-block');
  if (codeBlock) codeBlock.textContent = cppCode;

  modal.classList.remove('hidden');
}

function apSwitchCodeTab(lang, btn) {
  document.querySelectorAll('.file-code-tab-btn').forEach(b => {
    b.className = 'ap-btn ap-btn-ghost ap-btn-sm file-code-tab-btn';
  });
  if (btn) btn.className = 'ap-btn ap-btn-primary ap-btn-sm file-code-tab-btn';

  const codeBlock = document.getElementById('file-code-block');
  if (codeBlock && window._fileCodeSnippets && window._fileCodeSnippets[lang]) {
    codeBlock.textContent = window._fileCodeSnippets[lang];
  }
}


async function apRenderAppDocs(app) {
  const target = document.getElementById('app-ws-content');
  if (!target) return;

  target.innerHTML = `<div class="ap-loading"><div class="ap-spinner"></div></div>`;

  const keyRes = await apFetch(`/applications/${app.id}/apikey`);
  if (keyRes?.seller_api_locked) {
    target.innerHTML = `
      <div class="ap-card" style="padding:36px 28px; text-align:center; border:1px solid rgba(239,35,60,0.45); max-width:620px; margin:16px auto;">
        <div style="width:56px; height:56px; margin:0 auto 14px; border-radius:14px; background:rgba(239,35,60,0.16); border:1px solid rgba(239,35,60,0.4); display:flex; align-items:center; justify-content:center; color:#ff4d6d;">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="26" height="26"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
        </div>
        <h3 style="font-size:20px; font-weight:800; color:#fff; margin-bottom:8px;">Seller API Locked</h3>
        <p style="font-size:13.5px; color:var(--ap-muted); line-height:1.6; margin-bottom:20px;">
          ${apEsc(keyRes.message || 'Seller API access requires an active Premium or Seller subscription plan.')}
        </p>
        <div style="display:flex;gap:10px;justify-content:center;flex-wrap:wrap;"><button type="button" class="ap-btn ap-btn-primary" onclick="apNav('plans', document.getElementById('ap-nav-plans'))">Buy Seller Plan →</button><button type="button" class="ap-btn ap-btn-ghost" onclick="apNav('tickets', document.getElementById('ap-nav-tickets'))">Open Buy Ticket</button></div>
      </div>
    `;
    return;
  }
  const apiKey = keyRes?.api_key || 'elite_' + (app.secret || 'key_unavailable');
  const baseUrl = window.location.origin;
  const apiEndpoint = `${baseUrl}/api/v1`;

  const snippets = {
    curl: `# ─────────────────────────────────────────────────────────
# ELITE REST API Integration Guide
# Application: ${app.name} (ID: ${app.id})
# Base API URL: ${apiEndpoint}
# ─────────────────────────────────────────────────────────

# 1. GENERATE LICENSE KEY (WooCommerce / Sellix / Storefront):
curl -X POST "${apiEndpoint}/keys/generate" \\
  -H "x-api-key: ${apiKey}" \\
  -H "Content-Type: application/json" \\
  -d '{"days": 30, "count": 1, "notes": "Order #5892", "assigned_to": "customer@email.com"}'

# 2. VERIFY LICENSE KEY:
curl -X POST "${apiEndpoint}/keys/verify" \\
  -H "x-api-key: ${apiKey}" \\
  -H "Content-Type: application/json" \\
  -d '{"key": "ELITE-XXXXX-XXXXX"}'

# 3. DELETE LICENSE KEY:
curl -X DELETE "${apiEndpoint}/keys/ELITE-XXXXX-XXXXX" \\
  -H "x-api-key: ${apiKey}"

# 4. CREATE / REGISTER USER ACCOUNT:
curl -X POST "${apiEndpoint}/users/create" \\
  -H "x-api-key: ${apiKey}" \\
  -H "Content-Type: application/json" \\
  -d '{"username": "player1", "password": "SecurePassword123", "days": 30, "hwid": "none"}'

# 5. EXTEND SUBSCRIPTION TIME (+30 Days):
curl -X POST "${apiEndpoint}/users/extend" \\
  -H "x-api-key: ${apiKey}" \\
  -H "Content-Type: application/json" \\
  -d '{"username": "player1", "days": 30}'

# 6. REDUCE SUBSCRIPTION TIME (-7 Days):
curl -X POST "${apiEndpoint}/users/extend" \\
  -H "x-api-key: ${apiKey}" \\
  -H "Content-Type: application/json" \\
  -d '{"username": "player1", "days": -7}'

# 7. RESET HARDWARE ID (HWID Lock):
curl -X POST "${apiEndpoint}/users/reset-hwid" \\
  -H "x-api-key: ${apiKey}" \\
  -H "Content-Type: application/json" \\
  -d '{"username": "player1"}'

# 8. BAN USER ACCOUNT:
curl -X POST "${apiEndpoint}/users/ban" \\
  -H "x-api-key: ${apiKey}" \\
  -H "Content-Type: application/json" \\
  -d '{"username": "player1", "reason": "Chargeback attempt"}'

# 9. UNBAN USER ACCOUNT:
curl -X POST "${apiEndpoint}/users/unban" \\
  -H "x-api-key: ${apiKey}" \\
  -H "Content-Type: application/json" \\
  -d '{"username": "player1"}'

# 10. DELETE USER ACCOUNT:
curl -X DELETE "${apiEndpoint}/users/player1" \\
  -H "x-api-key: ${apiKey}"

# 11. GET USER INFORMATION & EXPIRY:
curl -X GET "${apiEndpoint}/users/info?username=player1" \\
  -H "x-api-key: ${apiKey}"

# 12. GET APPLICATION OVERVIEW & STATS:
curl -X GET "${apiEndpoint}/app/info" \\
  -H "x-api-key: ${apiKey}"`,

    python: `# ─────────────────────────────────────────────────────────
# Python REST API Integration Client
# Application: ${app.name} (ID: ${app.id})
# ─────────────────────────────────────────────────────────
import requests

BASE_URL = "${apiEndpoint}"
API_KEY  = "${apiKey}"
HEADERS  = {
    "x-api-key": API_KEY,
    "Content-Type": "application/json"
}

class EliteAPI:
    @staticmethod
    def generate_keys(days=30, count=1, notes="Store Sale", assigned_to=""):
        """Generate one or multiple license keys for ${app.name}."""
        res = requests.post(f"{BASE_URL}/keys/generate", headers=HEADERS, json={
            "days": days, "count": count, "notes": notes, "assigned_to": assigned_to
        })
        return res.json()

    @staticmethod
    def verify_key(license_key):
        """Verify if a license key is valid, unexpired, and unused."""
        res = requests.post(f"{BASE_URL}/keys/verify", headers=HEADERS, json={"key": license_key})
        return res.json()

    @staticmethod
    def delete_key(license_key):
        """Delete an existing license key."""
        res = requests.delete(f"{BASE_URL}/keys/{license_key}", headers=HEADERS)
        return res.json()

    @staticmethod
    def create_user(username, password, days=30, hwid="none", notes="Registered via Store"):
        """Create a new user account inside ${app.name}."""
        res = requests.post(f"{BASE_URL}/users/create", headers=HEADERS, json={
            "username": username, "password": password, "days": days, "hwid": hwid, "notes": notes
        })
        return res.json()

    @staticmethod
    def modify_user_time(username, days):
        """Add time (e.g. +30) or reduce time (e.g. -5) for an existing user."""
        res = requests.post(f"{BASE_URL}/users/extend", headers=HEADERS, json={
            "username": username, "days": days
        })
        return res.json()

    @staticmethod
    def reset_hwid(username):
        """Reset the user's Hardware ID lock so they can log in on a new device."""
        res = requests.post(f"{BASE_URL}/users/reset-hwid", headers=HEADERS, json={
            "username": username
        })
        return res.json()

    @staticmethod
    def ban_user(username, reason="Terms violation"):
        """Ban user and invalidate active sessions."""
        res = requests.post(f"{BASE_URL}/users/ban", headers=HEADERS, json={
            "username": username, "reason": reason
        })
        return res.json()

    @staticmethod
    def unban_user(username):
        """Unban a previously banned user."""
        res = requests.post(f"{BASE_URL}/users/unban", headers=HEADERS, json={
            "username": username
        })
        return res.json()

    @staticmethod
    def delete_user(username):
        """Permanently delete a user account."""
        res = requests.delete(f"{BASE_URL}/users/{username}", headers=HEADERS)
        return res.json()

    @staticmethod
    def get_user_info(username):
        """Get live user status, expiration, HWID status, and ban state."""
        res = requests.get(f"{BASE_URL}/users/info", headers=HEADERS, params={"username": username})
        return res.json()

    @staticmethod
    def get_app_stats():
        """Get live stats for ${app.name}."""
        res = requests.get(f"{BASE_URL}/app/info", headers=HEADERS)
        return res.json()

if __name__ == "__main__":
    print("1. Generating 1 License Key:")
    key_result = EliteAPI.generate_keys(days=30, count=1, notes="Python Test Key")
    print(key_result)

    print("\n2. App Stats:")
    print(EliteAPI.get_app_stats())`,

    node: `// ─────────────────────────────────────────────────────────
// Node.js / JavaScript REST API Integration Client
// Application: ${app.name} (ID: ${app.id})
// ─────────────────────────────────────────────────────────

const BASE_URL = "${apiEndpoint}";
const API_KEY  = "${apiKey}";

const headers = {
  "x-api-key": API_KEY,
  "Content-Type": "application/json"
};

// 1. Generate License Key(s)
async function generateLicenseKey(days = 30, count = 1, notes = "Store Sale", assignedTo = "") {
  const res = await fetch(\`\${BASE_URL}/keys/generate\`, {
    method: 'POST',
    headers,
    body: JSON.stringify({ days, count, notes, assigned_to: assignedTo })
  });
  return res.json();
}

// 2. Verify License Key
async function verifyLicenseKey(licenseKey) {
  const res = await fetch(\`\${BASE_URL}/keys/verify\`, {
    method: 'POST',
    headers,
    body: JSON.stringify({ key: licenseKey })
  });
  return res.json();
}

// 3. Delete License Key
async function deleteLicenseKey(licenseKey) {
  const res = await fetch(\`\${BASE_URL}/keys/\${encodeURIComponent(licenseKey)}\`, {
    method: 'DELETE',
    headers
  });
  return res.json();
}

// 4. Create User Account
async function createUser(username, password, days = 30) {
  const res = await fetch(\`\${BASE_URL}/users/create\`, {
    method: 'POST',
    headers,
    body: JSON.stringify({ username, password, days, hwid: 'none' })
  });
  return res.json();
}

// 5. Add or Reduce Time (+30 adds 30 days, -7 subtracts 7 days)
async function modifyUserDays(username, days) {
  const res = await fetch(\`\${BASE_URL}/users/extend\`, {
    method: 'POST',
    headers,
    body: JSON.stringify({ username, days })
  });
  return res.json();
}

// 6. Reset Hardware ID (HWID Lock)
async function resetHwid(username) {
  const res = await fetch(\`\${BASE_URL}/users/reset-hwid\`, {
    method: 'POST',
    headers,
    body: JSON.stringify({ username })
  });
  return res.json();
}

// 7. Ban / Unban User
async function banUser(username, reason = 'Store ban') {
  const res = await fetch(\`\${BASE_URL}/users/ban\`, {
    method: 'POST',
    headers,
    body: JSON.stringify({ username, reason })
  });
  return res.json();
}

async function unbanUser(username) {
  const res = await fetch(\`\${BASE_URL}/users/unban\`, {
    method: 'POST',
    headers,
    body: JSON.stringify({ username })
  });
  return res.json();
}

// 8. Delete User
async function deleteUser(username) {
  const res = await fetch(\`\${BASE_URL}/users/\${encodeURIComponent(username)}\`, {
    method: 'DELETE',
    headers
  });
  return res.json();
}

// Example Execution
(async () => {
  const newKey = await generateLicenseKey(30, 1, 'Website Store Purchase');
  console.log('Generated Key:', newKey);
})();`,

    php: `<?php
// ─────────────────────────────────────────────────────────
// PHP WooCommerce / Sellix / Custom Web Store Integration
// Application: ${app.name} (ID: ${app.id})
// ─────────────────────────────────────────────────────────

$API_BASE_URL = "${apiEndpoint}";
$APP_API_KEY  = "${apiKey}";

function callEliteAPI($endpoint, $method = 'POST', $data = []) {
    global $API_BASE_URL, $APP_API_KEY;
    $ch = curl_init($API_BASE_URL . $endpoint);
    curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
    curl_setopt($ch, CURLOPT_CUSTOMREQUEST, $method);
    curl_setopt($ch, CURLOPT_HTTPHEADER, [
        "x-api-key: " . $APP_API_KEY,
        "Content-Type: application/json"
    ]);
    if (!empty($data)) {
        curl_setopt($ch, CURLOPT_POSTFIELDS, json_encode($data));
    }
    $response = curl_exec($ch);
    $httpCode = curl_getinfo($ch, CURLINFO_HTTP_CODE);
    curl_close($ch);
    return json_decode($response, true);
}

// 1. Generate License Key upon completed store order:
$keyResponse = callEliteAPI('/keys/generate', 'POST', [
    'days'        => 30,
    'count'       => 1,
    'notes'       => 'Order #9812 - customer@gmail.com',
    'assigned_to' => 'customer@gmail.com'
]);
$generatedKey = $keyResponse['key'] ?? null;

// 2. Verify Key:
$verify = callEliteAPI('/keys/verify', 'POST', ['key' => 'ELITE-XXXXX-XXXXX']);

// 3. Create User Account directly:
$userCreated = callEliteAPI('/users/create', 'POST', [
    'username' => 'buyer_account',
    'password' => 'GeneratedPassword123!',
    'days'     => 30
]);

// 4. Add or Reduce Days (+30 adds, -10 reduces):
$timeChange = callEliteAPI('/users/extend', 'POST', [
    'username' => 'buyer_account',
    'days'     => 30
]);

// 5. Reset HWID on customer request:
$resetHwid = callEliteAPI('/users/reset-hwid', 'POST', ['username' => 'buyer_account']);

// 6. Ban / Unban User:
$ban = callEliteAPI('/users/ban', 'POST', ['username' => 'buyer_account', 'reason' => 'Dispute opened']);
$unban = callEliteAPI('/users/unban', 'POST', ['username' => 'buyer_account']);

// 7. Delete User:
$deleteUser = callEliteAPI('/users/buyer_account', 'DELETE');

// 8. Delete Key:
$deleteKey = callEliteAPI('/keys/ELITE-XXXXX-XXXXX', 'DELETE');
?>`
  };

  window._appDocsSnippets = snippets;

  target.innerHTML = `
    <!-- Top Dedicated API Key Card -->
    <div class="ap-card" style="margin:0 0 24px; padding:24px 28px; border-radius:18px; border:1px solid rgba(239,68,68,0.3); background:linear-gradient(135deg, rgba(20,20,35,0.85), rgba(10,10,20,0.95)); box-shadow:0 0 30px rgba(239,68,68,0.1);">
      <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:16px; margin-bottom:16px;">
        <div>
          <div style="display:flex; align-items:center; gap:10px; margin-bottom:6px;">
            <h3 style="font-size:20px; font-weight:800; color:#ffffff; margin:0;">Application REST API &amp; Storefront Integration</h3>
            <span class="ap-badge ap-badge-red" style="font-size:11px; font-weight:800; padding:4px 10px;">DEDICATED APP KEY</span>
          </div>
          <p style="font-size:13.5px; color:var(--ap-muted2); margin:0; max-width:800px; line-height:1.5;">
            This API Key connects exclusively to <strong>${apEsc(app.name)}</strong> (App ID: ${app.id}). Give this API key and documentation to external websites, storefronts (Sellix, WooCommerce, Shoppy, custom bots) to automate license generation, HWID resets, duration modification, and user management.
          </p>
        </div>
        <div style="display:flex; gap:10px;">
          <button class="ap-btn ap-btn-primary" style="padding:10px 18px; font-size:13px; font-weight:700;" onclick="apCopy('${apiKey}')">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="14" height="14"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>
            Copy API Key
          </button>
          <button class="ap-btn ap-btn-secondary" style="padding:10px 16px; font-size:13px; font-weight:600; color:#f87171; border-color:rgba(239,68,68,0.35);" onclick="apRegenAppApiKey(${app.id})">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14"><path d="M23 4v6h-6"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/></svg>
            Regenerate Key
          </button>
        </div>
      </div>

      <!-- Key Input Box -->
      <div style="display:flex; align-items:center; gap:12px; background:#07070d; border:1px solid rgba(239,68,68,0.3); border-radius:12px; padding:12px 16px;">
        <span style="font-size:12px; font-weight:800; color:#ff4d6d; letter-spacing:0.8px; white-space:nowrap;">API KEY:</span>
        <input type="text" readonly value="${apiKey}" style="flex:1; background:transparent; border:none; color:#f1f5f9; font-family:var(--ap-mono); font-size:14px; font-weight:600; outline:none;" onclick="this.select()"/>
        <span style="font-size:12px; color:var(--ap-muted2); white-space:nowrap;">Header: <code style="color:#38bdf8;">x-api-key: ${apiKey.substring(0, 16)}...</code></span>
      </div>
    </div>

    <!-- Interactive Code Integration Snippets -->
    <div class="ap-card" style="margin:0 0 24px; padding:24px 28px; border-radius:18px;">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:18px; flex-wrap:wrap; gap:14px;">
        <div>
          <h4 style="font-size:17px; font-weight:800; color:var(--ap-text); margin:0;">Storefront &amp; Website Integration Code</h4>
          <p style="font-size:13px; color:var(--ap-muted2); margin-top:3px;">Select your preferred language. Code snippets are pre-filled with your application's live API key.</p>
        </div>
        <button class="ap-btn ap-btn-primary ap-btn-sm" style="padding:8px 16px; font-size:13px; font-weight:700;" onclick="apCopy(document.getElementById('app-docs-code-pre').innerText)">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="13" height="13"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>
          Copy Snippet
        </button>
      </div>

      <!-- Language Switcher Tabs -->
      <div style="display:flex; gap:10px; margin-bottom:16px; flex-wrap:wrap;">
        <button class="ap-btn app-docs-lang-btn ${apAppDocsCurrentLang === 'curl' ? 'ap-btn-primary' : 'ap-btn-secondary'}" data-lang="curl" style="padding:8px 18px; font-size:13px; font-weight:700;" onclick="apSelectAppDocsLang('curl')">cURL / Shell</button>
        <button class="ap-btn app-docs-lang-btn ${apAppDocsCurrentLang === 'python' ? 'ap-btn-primary' : 'ap-btn-secondary'}" data-lang="python" style="padding:8px 18px; font-size:13px; font-weight:700;" onclick="apSelectAppDocsLang('python')">Python (requests)</button>
        <button class="ap-btn app-docs-lang-btn ${apAppDocsCurrentLang === 'node' ? 'ap-btn-primary' : 'ap-btn-secondary'}" data-lang="node" style="padding:8px 18px; font-size:13px; font-weight:700;" onclick="apSelectAppDocsLang('node')">Node.js / JS</button>
        <button class="ap-btn app-docs-lang-btn ${apAppDocsCurrentLang === 'php' ? 'ap-btn-primary' : 'ap-btn-secondary'}" data-lang="php" style="padding:8px 18px; font-size:13px; font-weight:700;" onclick="apSelectAppDocsLang('php')">PHP (WooCommerce / Sellix)</button>
      </div>

      <!-- Code Box -->
      <div style="position:relative; background:#040407; border:1px solid rgba(239,68,68,0.25); border-radius:14px; overflow:hidden;">
        <div style="background:#0a0a12; padding:10px 18px; display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid rgba(255,255,255,0.06); font-size:12px; color:var(--ap-muted2);">
          <span style="font-family:var(--ap-mono); font-weight:700; color:#ff4d6d;" id="app-docs-code-lang-label">cURL / Shell Command</span>
          <span>Pre-filled with Application Key</span>
        </div>
        <pre id="app-docs-code-pre" style="padding:20px 22px; color:#e2e8f0; font-family:var(--ap-mono); font-size:13px; line-height:1.65; overflow-x:auto; margin:0; max-height:450px;">${apEsc(snippets[apAppDocsCurrentLang] || snippets.curl)}</pre>
      </div>
    </div>

    <!-- Complete REST Endpoints Reference -->
    <div class="ap-card" style="margin:0; padding:26px 28px; border-radius:18px;">
      <h4 style="font-size:18px; font-weight:800; color:var(--ap-text); margin-bottom:6px;">REST API Endpoints Reference</h4>
      <p style="font-size:13.5px; color:var(--ap-muted2); margin-bottom:20px;">
        Authenticate all requests with the header: <code style="color:#38bdf8; background:rgba(56,189,248,0.1); padding:2px 8px; border-radius:6px;">x-api-key: ${apiKey}</code>
      </p>

      <div style="display:flex; flex-direction:column; gap:16px;">

        <!-- 1. Generate Keys -->
        <div style="background:var(--ap-bg3); border:1px solid rgba(255,255,255,0.07); border-radius:14px; padding:18px 22px;">
          <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:10px; margin-bottom:10px;">
            <div style="display:flex; align-items:center; gap:10px;">
              <span class="ap-badge ap-badge-green" style="font-weight:800; font-size:11px; padding:4px 8px;">POST</span>
              <code style="font-size:14px; font-weight:700; color:#ffffff;">/api/v1/keys/generate</code>
            </div>
            <span style="font-size:12.5px; color:#38bdf8; font-weight:600;">Generate License Keys</span>
          </div>
          <p style="font-size:13px; color:var(--ap-muted2); margin-bottom:10px;">Generates 1 to 50 license keys bound to <strong>${apEsc(app.name)}</strong>.</p>
          <div style="background:#050508; border-radius:8px; padding:10px 14px; font-family:var(--ap-mono); font-size:12.5px; color:#94a3b8;">
            <span style="color:#ff4d6d;">Body (JSON):</span> {"days": 30, "count": 1, "notes": "Order #1234", "assigned_to": "buyer@email.com"}
          </div>
        </div>

        <!-- 2. Verify Key -->
        <div style="background:var(--ap-bg3); border:1px solid rgba(255,255,255,0.07); border-radius:14px; padding:18px 22px;">
          <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:10px; margin-bottom:10px;">
            <div style="display:flex; align-items:center; gap:10px;">
              <span class="ap-badge ap-badge-green" style="font-weight:800; font-size:11px; padding:4px 8px;">POST</span>
              <code style="font-size:14px; font-weight:700; color:#ffffff;">/api/v1/keys/verify</code>
            </div>
            <span style="font-size:12.5px; color:#38bdf8; font-weight:600;">Verify License Key</span>
          </div>
          <p style="font-size:13px; color:var(--ap-muted2); margin-bottom:10px;">Validates whether a license key exists, is unused, and not expired.</p>
          <div style="background:#050508; border-radius:8px; padding:10px 14px; font-family:var(--ap-mono); font-size:12.5px; color:#94a3b8;">
            <span style="color:#ff4d6d;">Body (JSON):</span> {"key": "ELITE-XXXXX-XXXXX"}
          </div>
        </div>

        <!-- 3. Delete Key -->
        <div style="background:var(--ap-bg3); border:1px solid rgba(255,255,255,0.07); border-radius:14px; padding:18px 22px;">
          <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:10px; margin-bottom:10px;">
            <div style="display:flex; align-items:center; gap:10px;">
              <span class="ap-badge ap-badge-red" style="font-weight:800; font-size:11px; padding:4px 8px;">DELETE</span>
              <code style="font-size:14px; font-weight:700; color:#ffffff;">/api/v1/keys/{key_or_id}</code>
            </div>
            <span style="font-size:12.5px; color:#f87171; font-weight:600;">Delete License Key</span>
          </div>
          <p style="font-size:13px; color:var(--ap-muted2); margin-bottom:10px;">Permanently deletes a license key by its token value or database ID.</p>
        </div>

        <!-- 4. Create User -->
        <div style="background:var(--ap-bg3); border:1px solid rgba(255,255,255,0.07); border-radius:14px; padding:18px 22px;">
          <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:10px; margin-bottom:10px;">
            <div style="display:flex; align-items:center; gap:10px;">
              <span class="ap-badge ap-badge-green" style="font-weight:800; font-size:11px; padding:4px 8px;">POST</span>
              <code style="font-size:14px; font-weight:700; color:#ffffff;">/api/v1/users/create</code>
            </div>
            <span style="font-size:12.5px; color:#38bdf8; font-weight:600;">Create User Account</span>
          </div>
          <p style="font-size:13px; color:var(--ap-muted2); margin-bottom:10px;">Registers an active user credential directly in <strong>${apEsc(app.name)}</strong>.</p>
          <div style="background:#050508; border-radius:8px; padding:10px 14px; font-family:var(--ap-mono); font-size:12.5px; color:#94a3b8;">
            <span style="color:#ff4d6d;">Body (JSON):</span> {"username": "gamer1", "password": "SecretPassword123", "days": 30, "hwid": "none"}
          </div>
        </div>

        <!-- 5. Extend or Reduce Time -->
        <div style="background:var(--ap-bg3); border:1px solid rgba(255,255,255,0.07); border-radius:14px; padding:18px 22px;">
          <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:10px; margin-bottom:10px;">
            <div style="display:flex; align-items:center; gap:10px;">
              <span class="ap-badge ap-badge-green" style="font-weight:800; font-size:11px; padding:4px 8px;">POST</span>
              <code style="font-size:14px; font-weight:700; color:#ffffff;">/api/v1/users/extend</code>
            </div>
            <span style="font-size:12.5px; color:#22c55e; font-weight:600;">Extend or Reduce Subscription Time</span>
          </div>
          <p style="font-size:13px; color:var(--ap-muted2); margin-bottom:10px;">
            Modify user subscription time: pass a positive number (e.g. <code style="color:#22c55e;">"days": 30</code>) to add days, or a negative number (e.g. <code style="color:#f87171;">"days": -7</code>) to reduce days.
          </p>
          <div style="background:#050508; border-radius:8px; padding:10px 14px; font-family:var(--ap-mono); font-size:12.5px; color:#94a3b8;">
            <span style="color:#ff4d6d;">Body (JSON):</span> {"username": "gamer1", "days": 30}
          </div>
        </div>

        <!-- 6. Reset HWID -->
        <div style="background:var(--ap-bg3); border:1px solid rgba(255,255,255,0.07); border-radius:14px; padding:18px 22px;">
          <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:10px; margin-bottom:10px;">
            <div style="display:flex; align-items:center; gap:10px;">
              <span class="ap-badge ap-badge-green" style="font-weight:800; font-size:11px; padding:4px 8px;">POST</span>
              <code style="font-size:14px; font-weight:700; color:#ffffff;">/api/v1/users/reset-hwid</code>
            </div>
            <span style="font-size:12.5px; color:#38bdf8; font-weight:600;">Reset Hardware ID (HWID Lock)</span>
          </div>
          <p style="font-size:13px; color:var(--ap-muted2); margin-bottom:10px;">Clears the hardware ID lock for the specified user so they can bind a new computer.</p>
          <div style="background:#050508; border-radius:8px; padding:10px 14px; font-family:var(--ap-mono); font-size:12.5px; color:#94a3b8;">
            <span style="color:#ff4d6d;">Body (JSON):</span> {"username": "gamer1"}
          </div>
        </div>

        <!-- 7. Ban / Unban User -->
        <div style="background:var(--ap-bg3); border:1px solid rgba(255,255,255,0.07); border-radius:14px; padding:18px 22px;">
          <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:10px; margin-bottom:10px;">
            <div style="display:flex; align-items:center; gap:10px;">
              <span class="ap-badge ap-badge-green" style="font-weight:800; font-size:11px; padding:4px 8px;">POST</span>
              <code style="font-size:14px; font-weight:700; color:#ffffff;">/api/v1/users/ban &amp; /unban</code>
            </div>
            <span style="font-size:12.5px; color:#f87171; font-weight:600;">Ban / Unban User</span>
          </div>
          <p style="font-size:13px; color:var(--ap-muted2); margin-bottom:10px;">Immediately revoke access or reactivate a banned user account.</p>
          <div style="background:#050508; border-radius:8px; padding:10px 14px; font-family:var(--ap-mono); font-size:12.5px; color:#94a3b8;">
            <span style="color:#ff4d6d;">Ban Body:</span> {"username": "gamer1", "reason": "Violation"} | <span style="color:#22c55e;">Unban Body:</span> {"username": "gamer1"}
          </div>
        </div>

        <!-- 8. Delete User -->
        <div style="background:var(--ap-bg3); border:1px solid rgba(255,255,255,0.07); border-radius:14px; padding:18px 22px;">
          <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:10px; margin-bottom:10px;">
            <div style="display:flex; align-items:center; gap:10px;">
              <span class="ap-badge ap-badge-red" style="font-weight:800; font-size:11px; padding:4px 8px;">DELETE</span>
              <code style="font-size:14px; font-weight:700; color:#ffffff;">/api/v1/users/{username_or_id}</code>
            </div>
            <span style="font-size:12.5px; color:#f87171; font-weight:600;">Delete User Account</span>
          </div>
          <p style="font-size:13px; color:var(--ap-muted2); margin-bottom:10px;">Permanently removes the user account from the application.</p>
        </div>

        <!-- 9. User Info & App Stats -->
        <div style="background:var(--ap-bg3); border:1px solid rgba(255,255,255,0.07); border-radius:14px; padding:18px 22px;">
          <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:10px; margin-bottom:10px;">
            <div style="display:flex; align-items:center; gap:10px;">
              <span class="ap-badge ap-badge-blue" style="font-weight:800; font-size:11px; padding:4px 8px;">GET</span>
              <code style="font-size:14px; font-weight:700; color:#ffffff;">/api/v1/users/info?username=... &amp; /api/v1/app/info</code>
            </div>
            <span style="font-size:12.5px; color:#38bdf8; font-weight:600;">Info &amp; Statistics</span>
          </div>
          <p style="font-size:13px; color:var(--ap-muted2); margin-bottom:10px;">Retrieve live status, expiry dates, HWID locks, and total application user/license counts.</p>
        </div>

      </div>
    </div>
  `;
}

// ── Tab 5: Team Access (Spacious & Clean) ──────────────────────────────────────
async function apRenderAppTeam(app) {
  const res = await apFetch('/applications/' + app.id + '/team');
  const team = res.data || [];

  const target = document.getElementById('app-ws-content');
  if (!target) return;

  target.innerHTML = `
    <div class="ap-card" style="margin:0; padding:26px 30px; border-radius:18px;">
      <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:24px; flex-wrap:wrap; gap:16px;">
        <div>
          <h3 style="font-size:19px; font-weight:800; color:var(--ap-text);">Dedicated Team Access</h3>
          <p style="font-size:13px; color:var(--ap-muted2); margin-top:4px;">
            Create sub-accounts with custom roles and permissions exclusively for ${apEsc(app.name)}.
          </p>
        </div>
        <button class="ap-btn ap-btn-primary" style="padding:11px 22px; font-size:14px; font-weight:700;" onclick="apOpenAddTeamModal(${app.id})">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="16" height="16"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
          Add Team Member
        </button>
      </div>

      <!-- Team Table -->
      <div style="overflow-x:auto;">
        <table class="ap-table" style="font-size:13.5px;">
          <thead>
            <tr>
              <th style="padding:14px 18px;">Username</th>
              <th style="padding:14px 18px;">Role</th>
              <th style="padding:14px 18px;">Granted Permissions</th>
              <th style="padding:14px 18px;">Created Date</th>
              <th style="padding:14px 18px; text-align:right;">Actions</th>
            </tr>
          </thead>
          <tbody>
            ${team.length === 0 ? `
              <tr><td colspan="5" class="ap-empty" style="text-align:center; padding:44px 20px; font-size:14px;">No team members added for this app yet. Click "Add Team Member" to assign dedicated staff.</td></tr>
            ` : team.map(m => {
              const perms = (m.permissions || 'users,keys,docs').split(',').map(p => p.trim());
              return `
                <tr>
                  <td style="padding:16px 18px;">
                    <strong style="font-size:14.5px; color:#ffffff;">${apEsc(m.username)}</strong>
                  </td>
                  <td style="padding:16px 18px;">
                    <span class="team-role-tag">${apEsc(m.role_title || 'Developer')}</span>
                  </td>
                  <td style="padding:16px 18px;">
                    ${perms.map(p => {
                      const labels = { users: 'Users', keys: 'Licenses', docs: 'API Docs', settings: 'Settings' };
                      return `<span class="perm-pill">${labels[p] || p}</span>`;
                    }).join(' ')}
                  </td>
                  <td style="padding:16px 18px; font-size:12px; color:var(--ap-muted2);">${apEsc(m.created_at || '—')}</td>
                  <td style="padding:16px 18px; text-align:right;">
                    <button class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:4px 10px; font-size:12px;" onclick="apOpenEditTeamModal(${app.id}, ${m.id}, '${apAttr(m.username)}', '${apAttr(m.role_title)}', '${apAttr(m.permissions)}')">
                      Edit
                    </button>
                    <button class="ap-btn ap-btn-danger ap-btn-sm" style="margin-left:6px; padding:4px 10px; font-size:12px;" onclick="apDeleteTeamMember(${app.id}, ${m.id})">
                      Remove
                    </button>
                  </td>
                </tr>
              `;
            }).join('')}
          </tbody>
        </table>
      </div>
    </div>
  `;
}

// ── Tab 6: App Settings ───────────────────────────────────────────────────────
async function apRenderAppSettings(app) {
  app = app || apActiveApp || (apAppsList || []).find(a => String(a.id) === String(apActiveAppId));
  const target = document.getElementById('app-ws-content');
  if (!target || !app) return;

  let appHooks = [];
  try {
    const whRes = await apFetch(`/webhooks?application_id=${app.id}`);
    if (whRes && Array.isArray(whRes.data)) {
      appHooks = whRes.data;
    }
  } catch (err) {
    console.warn('Failed to fetch webhooks for app', app.id, err);
  }

  target.innerHTML = `
    <div style="display:grid; grid-template-columns:1fr; gap:26px;">
      <!-- General Settings -->
      <div class="ap-card" style="margin:0; padding:26px 30px; border-radius:18px;">
        <h3 style="font-size:18px; font-weight:800; color:var(--ap-text); margin-bottom:18px;">General Settings</h3>
        <div class="ap-field">
          <label style="font-size:12px; font-weight:700;">Application Name</label>
          <input type="text" id="ws-edit-name" class="ap-input" style="padding:12px 14px; font-size:14px;" value="${apAttr(app.name)}" />
        </div>
        <div class="ap-field">
          <label style="font-size:12px; font-weight:700;">Description</label>
          <input type="text" id="ws-edit-desc" class="ap-input" style="padding:12px 14px; font-size:14px;" value="${apAttr(app.description || '')}" placeholder="Brief overview of software" />
        </div>
        <div class="ap-form-row">
          <div class="ap-field">
            <label style="font-size:12px; font-weight:700;">Version</label>
            <input type="text" id="ws-edit-ver" class="ap-input" style="padding:12px 14px; font-size:14px;" value="${apAttr(app.version || '1.0.0')}" />
          </div>
          <div class="ap-field">
            <label style="font-size:12px; font-weight:700;">Download Link / Client URL</label>
            <input type="text" id="ws-edit-dl" class="ap-input" style="padding:12px 14px; font-size:14px;" value="${apAttr(app.download_link || '')}" placeholder="https://example.com/client.exe" />
          </div>
        </div>
        <button class="ap-btn ap-btn-primary" style="padding:12px 24px; font-size:14px; font-weight:700;" onclick="apSaveAppSettings(${app.id})">Save Changes</button>
      </div>

      <!-- Per-Application Webhooks -->
      <div class="ap-card" style="margin:0; padding:26px 30px; border-radius:18px;">
        <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:14px; flex-wrap:wrap; margin-bottom:8px;">
          <div>
            <h3 style="font-size:18px; font-weight:800; color:var(--ap-text); margin-bottom:6px;">Login Webhooks</h3>
            <p style="font-size:12.5px; color:var(--ap-muted2); line-height:1.6; max-width:640px;">Is application ke users jab login / register karenge, log automatic is webhook par jayega. Webhook tab tak save rahega jab tak aap khud delete na karo.</p>
          </div>
          <span class="ap-badge ap-badge-red">${appHooks.length} webhook${appHooks.length === 1 ? '' : 's'}</span>
        </div>

        <div style="display:flex; flex-direction:column; gap:10px; margin:16px 0 20px;">
          ${appHooks.length === 0 ? `<div style="border:1px dashed rgba(239,68,68,0.3); border-radius:12px; padding:16px; color:var(--ap-muted2); font-size:12.5px;">Koi webhook add nahi hua. Neeche Discord webhook URL daalo.</div>` : appHooks.map(wh => `
            <div style="border:1px solid rgba(239,68,68,0.22); background:rgba(239,68,68,0.04); border-radius:12px; padding:12px 14px; display:flex; justify-content:space-between; align-items:center; gap:12px; flex-wrap:wrap;">
              <div style="min-width:0;">
                <div style="font-family:var(--ap-mono); font-size:12px; color:#ff4d6d; word-break:break-all;">${apEsc(wh.url)}</div>
                <div style="font-size:11px; color:var(--ap-muted2); margin-top:4px;">Events: ${apEsc(wh.events || 'all')} • Last trigger: ${apEsc(wh.last_trigger || 'never')}</div>
              </div>
              <div style="display:flex; gap:8px; flex-shrink:0;">
                <button class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:5px 12px; font-size:11.5px;" onclick="apTestAppWebhook(${wh.id})">Test</button>
                <button class="ap-btn ap-btn-danger ap-btn-sm" style="padding:5px 12px; font-size:11.5px;" onclick="apDeleteAppWebhook(${app.id}, ${wh.id})">Delete</button>
              </div>
            </div>
          `).join('')}
        </div>

        <div class="ap-field">
          <label style="font-size:12px; font-weight:700;">Discord Webhook URL</label>
          <input type="text" id="ws-wh-url" class="ap-input" style="padding:12px 14px; font-size:13.5px;" placeholder="https://discord.com/api/webhooks/..." />
        </div>
        <div style="display:flex; gap:16px; flex-wrap:wrap; margin:10px 0 16px;">
          ${['login','register','keyuse','ban'].map(ev => `<label style="display:flex; align-items:center; gap:6px; font-size:12px; color:var(--ap-muted);"><input type="checkbox" id="ws-wh-${ev}" ${(ev === 'login' || ev === 'register') ? 'checked' : ''}/> ${ev}</label>`).join('')}
        </div>
        <button class="ap-btn ap-btn-primary" style="padding:11px 22px; font-size:13px; font-weight:700;" onclick="apAddAppWebhook(${app.id})">Save Webhook</button>
      </div>

      <!-- Security & Danger Zone -->
      ${!AP_USER?.is_team_member ? `
        <div class="ap-card" style="margin:0; padding:26px 30px; border-radius:18px; border:1px solid rgba(239,68,68,0.3);">
          <h3 style="font-size:18px; font-weight:800; color:#ef4444; margin-bottom:8px;">Danger Zone</h3>
          <p style="font-size:13px; color:var(--ap-muted2); margin-bottom:20px;">Regenerating application secret or deleting the application cannot be undone.</p>
          <div style="display:flex; gap:14px; flex-wrap:wrap;">
            <button class="ap-btn ap-btn-ghost" style="padding:11px 20px; font-size:13.5px; font-weight:600; border-color:rgba(239,68,68,0.4);" onclick="apResetSecretFromWs(${app.id})">Regenerate App Secret</button>
            <button class="ap-btn ap-btn-danger" style="padding:11px 20px; font-size:13.5px; font-weight:600;" onclick="apDelApp(${app.id})">Delete Application</button>
          </div>
        </div>
      ` : ''}
    </div>
  `;
}

function apWhEvents() {
  const evs = ['login', 'register', 'keyuse', 'ban'].filter(e => document.getElementById('ws-wh-' + e)?.checked);
  return evs.join(',') || 'login,register';
}

function apReloadAppSettings() {
  const app = apActiveApp || (apAppsList || []).find(a => String(a.id) === String(apActiveAppId));
  if (app) apRenderAppSettings(app);
}

async function apSaveAppSettings(appId) {
  const name = document.getElementById('ws-edit-name')?.value.trim();
  const description = document.getElementById('ws-edit-desc')?.value.trim();
  const version = document.getElementById('ws-edit-ver')?.value.trim() || '1.0.0';
  const download_link = document.getElementById('ws-edit-dl')?.value.trim() || '';
  if (!name) {
    apToast('Application name required', 'error');
    return;
  }
  const res = await apFetch(`/applications/${appId}/settings`, 'POST', { name, description, version, download_link });
  if (res.success) {
    apToast('Settings saved successfully', 'success');
    if (res.data) {
      apActiveApp = Object.assign({}, apActiveApp, res.data);
      const idx = apAppsList.findIndex(a => String(a.id) === String(appId));
      if (idx !== -1) apAppsList[idx] = Object.assign({}, apAppsList[idx], res.data);
      const titleEl = document.getElementById('ap-page-title');
      if (titleEl) titleEl.textContent = res.data.name;
    }
    apReloadAppSettings();
  } else {
    apToast(res.message || 'Failed to save settings', 'error');
  }
}

async function apResetSecretFromWs(appId) {
  const ok = await apConfirm({
    title: 'Regenerate App Secret',
    message: 'Are you sure you want to regenerate the secret key for this application? Any loader or SDK using the old secret will need to be updated.',
    confirmText: 'Regenerate Secret',
    danger: true
  });
  if (!ok) return;
  const res = await apFetch(`/applications/${appId}/reset-secret`, 'POST', {});
  if (res.success && res.secret) {
    apToast('Secret key regenerated successfully!', 'success');
    if (apActiveApp) apActiveApp.secret = res.secret;
    const idx = apAppsList.findIndex(a => String(a.id) === String(appId));
    if (idx !== -1) apAppsList[idx].secret = res.secret;
    apReloadAppSettings();
  } else {
    apToast(res.message || 'Failed to regenerate secret', 'error');
  }
}

async function apAddAppWebhook(appId) {
  const input = document.getElementById('ws-wh-url');
  const url = input?.value.trim();
  if (!url) { apToast('Discord Webhook URL required', 'error'); return; }
  const btn = event?.target;
  if (btn) { btn.disabled = true; btn.textContent = 'Saving...'; }
  try {
    const res = await apFetch('/webhooks', 'POST', { application_id: appId, url, events: apWhEvents() });
    if (res.success) {
      apToast('Webhook saved & active!', 'success');
      if (input) input.value = '';
      apReloadAppSettings();
    } else {
      apToast(res.message || 'Failed to save webhook', 'error');
    }
  } catch (err) {
    apToast('Error: ' + err.message, 'error');
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = 'Save Webhook'; }
  }
}

async function apDeleteAppWebhook(appId, wid) {
  if (!confirm('Is webhook ko delete karna hai? Ye permanently hat jayega.')) return;
  const res = await apFetch(`/webhooks/${wid}`, 'DELETE');
  if (res.success) { apToast('Webhook deleted', 'success'); apReloadAppSettings(); }
  else apToast(res.message || 'Delete failed', 'error');
}

async function apTestAppWebhook(wid) {
  const btn = event?.target;
  if (btn) { btn.disabled = true; btn.textContent = 'Testing...'; }
  try {
    const res = await apFetch(`/webhooks/${wid}/test`, 'POST', {});
    if (res.success) {
      apToast('Discord test log delivered successfully! Check your Discord channel.', 'success');
      apReloadAppSettings();
    } else {
      apToast(res.message || 'Delivery failed. Check webhook URL.', 'error');
    }
  } catch (err) {
    apToast('Test error: ' + err.message, 'error');
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = 'Test'; }
  }
}

async function apSubmitEditTeamMember(appId, memberId) {
  const role_title = document.getElementById('ws-edit-team-role')?.value.trim();
  const password = document.getElementById('ws-edit-team-pass')?.value;

  const perms = [];
  if (document.getElementById('edit-perm-users')?.checked) perms.push('users');
  if (document.getElementById('edit-perm-keys')?.checked) perms.push('keys');
  if (document.getElementById('edit-perm-docs')?.checked) perms.push('docs');
  if (document.getElementById('edit-perm-settings')?.checked) perms.push('settings');

  const payload = {
    role_title,
    permissions: perms.join(',')
  };
  if (password) payload.password = password;

  const res = await apFetch('/applications/' + appId + '/team/' + memberId, 'PUT', payload);
  if (res.success) {
    apToast('Team member updated successfully!');
    apCloseModal('ws-edit-team-modal');
    if (apActiveApp) apRenderAppTeam(apActiveApp);
  } else {
    apToast(res.message || 'Failed', 'error');
  }
}


function apCopy(text, btnElement = null) {
  if (text === null || text === undefined) text = '';
  text = String(text);

  const btn = btnElement || (window.event && window.event.target ? window.event.target.closest('button') : null);

  const onSuccess = () => {
    apToast('Copied to clipboard!', 'success');
    if (btn) {
      const origText = btn.innerHTML;
      const origBg = btn.style.background;
      const origColor = btn.style.color;
      btn.innerHTML = '✓ Copied!';
      btn.style.background = 'rgba(34, 197, 94, 0.25)';
      btn.style.color = '#22c55e';
      setTimeout(() => {
        btn.innerHTML = origText;
        btn.style.background = origBg;
        btn.style.color = origColor;
      }, 1500);
    }
  };

  const fallbackCopy = () => {
    try {
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.style.position = 'fixed';
      ta.style.left = '-9999px';
      ta.style.top = '0';
      ta.setAttribute('readonly', '');
      document.body.appendChild(ta);
      ta.select();
      ta.setSelectionRange(0, 99999);
      const successful = document.execCommand('copy');
      document.body.removeChild(ta);
      if (successful) {
        onSuccess();
      } else {
        apToast('Copy failed, please select and copy manually', 'error');
      }
    } catch (err) {
      apToast('Copy failed', 'error');
    }
  };

  if (navigator.clipboard && window.isSecureContext) {
    navigator.clipboard.writeText(text).then(onSuccess).catch(fallbackCopy);
  } else {
    fallbackCopy();
  }
}

function apEnsureAppModal() {
  if (document.getElementById('ap-app-modal')) return;
  const m = document.createElement('div');
  m.className = 'ap-modal-overlay hidden'; m.id = 'ap-app-modal';
  m.innerHTML = `<div class="ap-modal">
    <div class="ap-modal-hd"><h3 id="ap-app-modal-ttl">New Application</h3><button class="ap-modal-close" onclick="apCloseModal('ap-app-modal')">×</button></div>
    <div class="ap-modal-body">
      <input type="hidden" id="ap-app-id"/>
      <div class="ap-field"><label>App Name *</label><input id="ap-app-name" placeholder="e.g. My Loader"/></div>
      <div class="ap-field"><label>Description</label><input id="ap-app-desc" placeholder="Optional"/></div>
      <div class="ap-field"><label>Version</label><input id="ap-app-ver" value="1.0.0" placeholder="1.0.0"/></div>
      <p class="ap-hint" style="margin-bottom:16px">Limit: 1 app per minute · max 5 per 5 minutes.</p>
      <button id="ap-app-save-btn" class="ap-btn ap-btn-primary" style="width:100%;justify-content:center" onclick="apSubmitApp()">Save</button>
    </div>
  </div>`;
  document.body.appendChild(m);
}

function apOpenAppModal(id, name, desc, ver) {
  apEnsureAppModal();
  const btn = document.getElementById('ap-app-save-btn');
  if (btn) { btn.disabled = false; btn.textContent = 'Save'; }
  document.getElementById('ap-app-modal-ttl').textContent = id ? 'Edit Application' : 'New Application';
  document.getElementById('ap-app-id').value = id || '';
  document.getElementById('ap-app-name').value = name || '';
  document.getElementById('ap-app-desc').value = desc || '';
  document.getElementById('ap-app-ver').value = ver || '1.0.0';
  apOpenModal('ap-app-modal');
}

let _apSubmittingApp = false;
async function apSubmitApp() {
  if (_apSubmittingApp) return;
  const id = document.getElementById('ap-app-id').value;
  const name = document.getElementById('ap-app-name').value.trim();
  const description = document.getElementById('ap-app-desc').value.trim();
  const version = document.getElementById('ap-app-ver').value.trim() || '1.0.0';
  if (!name) { apToast('App name required', 'error'); return; }

  _apSubmittingApp = true;
  const btn = document.getElementById('ap-app-save-btn');
  if (btn) { btn.disabled = true; btn.textContent = id ? 'Saving...' : 'Creating...'; }
  try {
    const res = id
      ? await apFetch(`/applications/${id}/settings`, 'PUT', { name, description, version })
      : await apFetch('/applications', 'POST', { name, description, version });
    if (res && res.force_logout) return;
    if (res && res.success) {
      apToast(id ? 'App updated' : 'App created', 'success');
      apCloseModal('ap-app-modal');
      if (!id && res.data && Array.isArray(apAppsList)) {
        apAppsList = [res.data, ...apAppsList.filter(a => String(a.id) !== String(res.data.id))];
        window.INITIAL_APPS = apAppsList;
      }
      apRefreshCredits();
      if (apCurrentPage === 'dashboard') {
        await apDashboard();
      } else {
        await apApps();
      }
      apPopulateAppSelector();
    } else {
      apToast((res && res.message) || 'Failed', 'error');
    }
  } finally {
    _apSubmittingApp = false;
    if (btn) { btn.disabled = false; btn.textContent = 'Save'; }
  }
}

async function apDelApp(id) {
  const ok = await apConfirm({
    title: 'Delete Application',
    message: 'Are you sure you want to delete this application and all of its associated credentials and keys? This cannot be undone.',
    confirmText: 'Delete Application',
    cancelText: 'Cancel',
    type: 'danger'
  });
  if (!ok) return;
  const res = await apFetch(`/applications/${id}`, 'DELETE');
  if (res.success) {
    apToast('Deleted','success');
    await apPopulateAppSelector();
    if (apCurrentPage === 'dashboard') {
      await apDashboard();
    } else {
      await apApps();
    }
  }
  else apToast(res.message || 'Failed','error');
}

async function apRefreshCredits() {
  const res = await fetch('/api/auth-platform/me');
  const data = await res.json().catch(()=>({}));
  if (data.success) { AP_USER = data.user; window.AP_USER = AP_USER; document.getElementById('ap-credits-val').textContent = data.user.credits; }
}

// ── Auth Credentials (AuthCloud Users Layout) ──────────────────────────────
async function apCreds() {
  const [cr, ar] = await Promise.all([apFetch('/credentials'), apFetch('/applications')]);
  const creds = cr.data || [];
  const apps  = ar.data || [];
  const activeApp = apps.find(a => String(a.id) === String(apActiveAppId)) || apps[0] || { name: 'EX AI Optimizer', id: 0 };
  const appMap = Object.fromEntries(apps.map(a => [a.id, a.name]));

  const activeCount = creds.filter(c => c.active && !c.banned).length;
  const bannedCount = creds.filter(c => c.banned).length;
  const expiredCount = creds.filter(c => dbIsExpired ? dbIsExpired(c.expires_at) : false).length;

  document.getElementById('ap-content').innerHTML = `
    <div class="authcloud-container">
      <!-- Breadcrumb -->
      <div class="authcloud-breadcrumb">
        <span>Manage Apps</span>
        <span>&rsaquo;</span>
        <span>${apEsc(activeApp.name || 'EX AI Optimizer')}</span>
        <span>&rsaquo;</span>
        <span class="current">Users</span>
      </div>

      <!-- Header -->
      <div class="authcloud-header">
        <div class="authcloud-header-left">
          <div class="authcloud-icon-box">
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/>
              <circle cx="9" cy="7" r="4"/>
              <path d="M23 21v-2a4 4 0 0 0-3-3.87"/>
              <path d="M16 3.13a4 4 0 0 1 0 7.75"/>
            </svg>
          </div>
          <div>
            <div class="authcloud-title">Users</div>
            <div class="authcloud-sub">Create Users, control access and inspect account details.</div>
          </div>
        </div>

        <div class="authcloud-header-actions">
          <button class="authcloud-btn-sync" onclick="apCreds()" title="Sync list">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M21.5 2v6h-6M21.34 15.57a10 10 0 1 1-.57-8.38l5.67-5.67"/></svg>
            Sync
          </button>
          <button class="authcloud-btn-secondary" onclick="apOpenCredModal()" title="Create multiple">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="2" ry="2"/><line x1="12" y1="8" x2="12" y2="16"/><line x1="8" y1="12" x2="16" y2="12"/></svg>
            Create Multiple
          </button>
          <button class="authcloud-btn-primary" onclick="apOpenCredModal()">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
            + Create User
          </button>
        </div>
      </div>

      <!-- Stat Cards (4 blocks) -->
      <div class="authcloud-stats-grid">
        <div class="authcloud-stat-card">
          <div class="authcloud-stat-label">Total Users</div>
          <div class="authcloud-stat-val">${creds.length}</div>
        </div>
        <div class="authcloud-stat-card">
          <div class="authcloud-stat-label">Active</div>
          <div class="authcloud-stat-val">${activeCount}</div>
        </div>
        <div class="authcloud-stat-card">
          <div class="authcloud-stat-label">Expired</div>
          <div class="authcloud-stat-val">${expiredCount}</div>
        </div>
        <div class="authcloud-stat-card">
          <div class="authcloud-stat-label">Banned</div>
          <div class="authcloud-stat-val">${bannedCount}</div>
        </div>
      </div>

      <!-- Search & Filter Bar -->
      <div class="authcloud-filter-bar">
        <div class="authcloud-search-wrap">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
          <input type="text" id="ap-cred-search" placeholder="Search users by name or HWID..." oninput="apFilterCreds()"/>
        </div>
        <div>
          <select class="authcloud-dropdown-select" onchange="apFilterCredStatus(this.value)">
            <option value="all">All users</option>
            <option value="active">Active only</option>
            <option value="banned">Banned only</option>
          </select>
        </div>
      </div>

      <!-- Table Section -->
      <div class="authcloud-card-table">
        <div style="overflow-x:auto">
          <table class="authcloud-table">
            <thead>
              <tr>
                <th style="width:36px;padding-left:18px"><input type="checkbox" class="ac-checkbox" onclick="document.querySelectorAll('.ac-row-chk').forEach(c=>c.checked=this.checked)"/></th>
                <th>USERNAME</th>
                <th>STATUS</th>
                <th>HWID</th>
                <th>SUBSCRIPTION</th>
                <th>HWID LOCK</th>
                <th>EXPIRES</th>
                <th>GENERATED BY</th>
                <th style="text-align:right;padding-right:18px">ACTIONS</th>
              </tr>
            </thead>
            <tbody id="ap-creds-tbody">
              ${creds.length === 0
                ? `<tr><td colspan="9" style="text-align:center;padding:54px 20px;color:#64748b;">
                    <div style="font-size:26px;margin-bottom:8px">👥</div>
                    <div style="font-size:14px;font-weight:600;color:#94a3b8">No users found</div>
                    <div style="font-size:12px;margin-top:4px">Click "+ Create User" to add account credentials.</div>
                  </td></tr>`
                : creds.map(c => `
                <tr class="ap-cred-row" data-search="${apAttr((c.username||'') + ' ' + (c.hwid||'') + ' ' + (appMap[c.application_id]||''))}" data-status="${c.banned?'banned':c.active?'active':'paused'}">
                  <td style="padding-left:18px"><input type="checkbox" class="ac-checkbox ac-row-chk"/></td>
                  <td>
                    <div class="ac-user-col">
                      <div class="ac-username">
                        <span>${apEsc(c.username)}</span>
                        <span class="ac-copy-icon" title="Copy username" onclick="apCopy('${apAttr(c.username||'')}')">
                          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>
                        </span>
                      </div>
                      <div class="ac-user-sub">Password configured</div>
                    </div>
                  </td>
                  <td>
                    ${c.is_security_blacklisted
                      ? `<span class="ac-badge-banned" style="font-weight:800;">BLACKLISTED</span>`
                      : (c.banned
                        ? `<span class="ac-badge-banned">Banned</span>`
                        : c.active
                          ? `<span class="ac-badge-active">Active</span>`
                          : `<span class="ac-badge-paused">Paused</span>`)}
                  </td>
                  <td>
                    ${(!c.hwid || c.hwid === 'none')
                      ? `<span style="color:#64748b;font-size:13px">None</span>`
                      : `<div style="display:inline-flex;align-items:center;gap:6px;font-family:var(--ap-mono);font-size:11.5px;color:#94a3b8">
                          <span>${apEsc(c.hwid.length > 18 ? c.hwid.slice(0,18)+'…' : c.hwid)}</span>
                          <span class="ac-copy-icon" onclick="apCopy('${apAttr(c.hwid)}')">
                            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>
                          </span>
                        </div>`}
                  </td>
                  <td>
                    <span style="color:#cbd5e1;font-size:13px;font-weight:500">Default</span>
                  </td>
                  <td>
                    <label class="ac-toggle" title="Toggle Lock Mode">
                      <input type="checkbox" ${c.hwid && c.hwid !== 'none' && c.hwid !== 'multi' ? 'checked' : ''} onchange="apToggleHwidLock(${c.id}, this.checked)"/>
                      <span class="ac-slider"></span>
                    </label>
                  </td>
                  <td>
                    <span style="color:#cbd5e1;font-size:12.5px">${apEsc(c.expires_at || 'Lifetime')}</span>
                  </td>
                  <td>
                    ${c.notes && c.notes.includes('API')
                      ? `<span class="ac-badge-gen">&lt;/&gt; API</span>`
                      : `<div class="ac-badge-user-gen">
                          <span class="ac-user-avatar-mini">${(AP_USER?.username || 'A').charAt(0).toUpperCase()}</span>
                          <span>${apEsc(AP_USER?.username || 'alex1455')}</span>
                        </div>`}
                  </td>
                  <td style="text-align:right;padding-right:18px">
                    <div style="display:inline-flex;align-items:center;gap:6px">
                      <button class="ac-action-dots" onclick="apToggleCredActionMenu(${c.id}, event)" title="Actions">•••</button>
                    </div>
                  </td>
                </tr>`).join('')}
            </tbody>
          </table>
        </div>
      </div>
    </div>`;

  apEnsureCredModals(apps);
}

function apFilterCreds() {
  const q = (document.getElementById('ap-cred-search')?.value || '').toLowerCase().trim();
  document.querySelectorAll('.ap-cred-row').forEach(row => {
    const s = row.getAttribute('data-search') || '';
    row.style.display = s.toLowerCase().includes(q) ? '' : 'none';
  });
}

function apFilterCredStatus(val) {
  document.querySelectorAll('.ap-cred-row').forEach(row => {
    const st = row.getAttribute('data-status') || '';
    if (val === 'all' || st === val) {
      row.style.display = '';
    } else {
      row.style.display = 'none';
    }
  });
}

async function apToggleHwidLock(id, isLocked) {
  const newHwid = isLocked ? 'single' : 'none';
  const res = await apFetch(`/credentials/${id}/hwid`, 'POST', { hwid: newHwid }).catch(()=>null);
  apToast(isLocked ? 'HWID Lock Enabled' : 'HWID Lock Disabled', 'info');
}

function apToggleCredActionMenu(id, event) {
  event.stopPropagation();
  const existing = document.getElementById('ac-context-dropdown');
  if (existing) existing.remove();

  const menu = document.createElement('div');
  menu.id = 'ac-context-dropdown';
  menu.style.cssText = `
    position: fixed;
    z-index: 99999;
    background: #0d121f;
    border: 1px solid #1e293b;
    border-radius: 9px;
    padding: 6px;
    box-shadow: 0 10px 30px rgba(0,0,0,0.8);
    display: flex;
    flex-direction: column;
    min-width: 140px;
  `;
  menu.innerHTML = `
    <button class="pro-btn-action" style="justify-content:flex-start;border:none;background:transparent" onclick="apToggleCred(${id});document.getElementById('ac-context-dropdown')?.remove();">Pause/Resume</button>
    <button class="pro-btn-action" style="justify-content:flex-start;border:none;background:transparent" onclick="apExtendCredModal(${id});document.getElementById('ac-context-dropdown')?.remove();">+ Days</button>
    <button class="pro-btn-action" style="justify-content:flex-start;border:none;background:transparent;color:#fb923c" onclick="apBanCred(${id});document.getElementById('ac-context-dropdown')?.remove();">Ban / Unban</button>
    <div style="height:1px;background:#1e293b;margin:4px 0"></div>
    <button class="pro-btn-action btn-del" style="justify-content:flex-start;border:none;background:transparent" onclick="apDelCred(${id});document.getElementById('ac-context-dropdown')?.remove();">Delete User</button>
  `;
  document.body.appendChild(menu);

  const rect = event.target.getBoundingClientRect();
  menu.style.top = (rect.bottom + 6) + 'px';
  menu.style.left = (rect.right - 140) + 'px';

  const closeFn = () => {
    menu.remove();
    document.removeEventListener('click', closeFn);
  };
  setTimeout(() => document.addEventListener('click', closeFn), 10);
}

function dbIsExpired(dtStr) {
  if (!dtStr) return false;
  return false;
}

function apEnsureCredModals(apps) {
  if (document.getElementById('ap-cred-modal')) {
    const appSelect = document.getElementById('ap-cred-app');
    if (appSelect) {
      appSelect.innerHTML = `<option value="">Select Target Application...</option>` +
        (apps||[]).map(a=>`<option value="${a.id}">${apEsc(a.name)} (${a.app_id})</option>`).join('');
    }
    return;
  }
  const opts = (apps||[]).map(a=>`<option value="${a.id}">${apEsc(a.name)} (${a.app_id})</option>`).join('');
  const m = document.createElement('div');
  m.className = 'ap-modal-overlay hidden'; m.id = 'ap-cred-modal';
  m.innerHTML = `
    <div style="background:#090d16;border:1px solid #1e293b;border-radius:14px;width:480px;max-width:calc(100vw - 32px);box-shadow:0 20px 60px rgba(0,0,0,0.8);overflow:hidden;">
      <div style="padding:18px 22px;background:#0d121f;border-bottom:1px solid #1e293b;display:flex;align-items:center;justify-content:space-between">
        <div style="display:flex;align-items:center;gap:12px">
          <div class="authcloud-icon-box" style="width:36px;height:36px">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>
          </div>
          <div>
            <h3 style="font-size:16px;font-weight:700;color:#fff;margin:0">Create User</h3>
            <div style="font-size:11px;color:#64748b;margin-top:2px">Configure access credentials &amp; hardware lock</div>
          </div>
        </div>
        <button class="ap-modal-close" onclick="apCloseModal('ap-cred-modal')">×</button>
      </div>
      <div style="padding:22px">
        <div class="ap-field">
          <label style="color:#94a3b8;font-size:11px;font-weight:600;letter-spacing:.6px">APPLICATION *</label>
          <select id="ap-cred-app" style="background:#0d121f;border:1px solid #1e293b;color:#f1f5f9;border-radius:8px;padding:10px 12px;width:100%">
            <option value="">Select Target Application...</option>
            ${opts}
          </select>
        </div>
        <div class="ap-form-row" style="margin-bottom:14px">
          <div class="ap-field" style="margin-bottom:0">
            <label style="color:#94a3b8;font-size:11px;font-weight:600;letter-spacing:.6px">USERNAME *</label>
            <input id="ap-cred-user" style="background:#0d121f;border:1px solid #1e293b;color:#f1f5f9;border-radius:8px;padding:10px 12px;width:100%" placeholder="e.g. GLITCHH"/>
          </div>
          <div class="ap-field" style="margin-bottom:0">
            <label style="color:#94a3b8;font-size:11px;font-weight:600;letter-spacing:.6px">PASSWORD *</label>
            <input id="ap-cred-pass" style="background:#0d121f;border:1px solid #1e293b;color:#f1f5f9;border-radius:8px;padding:10px 12px;width:100%" placeholder="password"/>
          </div>
        </div>
        <div class="ap-form-row" style="margin-bottom:14px">
          <div class="ap-field" style="margin-bottom:0">
            <label style="color:#94a3b8;font-size:11px;font-weight:600;letter-spacing:.6px">DAYS *</label>
            <input id="ap-cred-days" type="number" style="background:#0d121f;border:1px solid #1e293b;color:#f1f5f9;border-radius:8px;padding:10px 12px;width:100%" value="30" min="1"/>
          </div>
          <div class="ap-field" style="margin-bottom:0">
            <label style="color:#94a3b8;font-size:11px;font-weight:600;letter-spacing:.6px">HWID LOCK</label>
            <select id="ap-cred-hwid" style="background:#0d121f;border:1px solid #1e293b;color:#f1f5f9;border-radius:8px;padding:10px 12px;width:100%">
              <option value="single" selected>Locked (Lock on first login)</option>
              <option value="none">None (No Lock)</option>
              <option value="multi">Multi (Any device)</option>
            </select>
          </div>
        </div>
        <div class="ap-field">
          <label style="color:#94a3b8;font-size:11px;font-weight:600;letter-spacing:.6px">NOTES / ORDER ID</label>
          <input id="ap-cred-notes" style="background:#0d121f;border:1px solid #1e293b;color:#f1f5f9;border-radius:8px;padding:10px 12px;width:100%" placeholder="Optional notes"/>
        </div>
        <button class="authcloud-btn-primary" style="width:100%;justify-content:center;padding:12px;font-size:14px;border-radius:9px;margin-top:6px" onclick="apSubmitCred()">
          Create User
        </button>
      </div>
    </div>`;
  document.body.appendChild(m);

  const m2 = document.createElement('div');
  m2.className = 'ap-modal-overlay hidden'; m2.id = 'ap-extend-modal';
  m2.innerHTML = `
    <div style="background:#090d16;border:1px solid #1e293b;border-radius:14px;width:340px;max-width:calc(100vw - 32px);box-shadow:0 20px 60px rgba(0,0,0,0.8);overflow:hidden;">
      <div style="padding:16px 20px;background:#0d121f;border-bottom:1px solid #1e293b;display:flex;align-items:center;justify-content:space-between">
        <h3 style="font-size:15px;font-weight:700;color:#fff;margin:0">Extend Expiry</h3>
        <button class="ap-modal-close" onclick="apCloseModal('ap-extend-modal')">×</button>
      </div>
      <div style="padding:20px">
        <input type="hidden" id="ap-extend-id"/>
        <div class="ap-field">
          <label style="color:#94a3b8;font-size:11px;font-weight:600">EXTRA DAYS</label>
          <input id="ap-extend-days" type="number" style="background:#0d121f;border:1px solid #1e293b;color:#f1f5f9;border-radius:8px;padding:10px 12px;width:100%" value="30" min="1"/>
        </div>
        <button class="authcloud-btn-primary" style="width:100%;justify-content:center;padding:11px" onclick="apSubmitExtend()">
          Add Days
        </button>
      </div>
    </div>`;
  document.body.appendChild(m2);
}

function apOpenCredModal() { apOpenModal('ap-cred-modal'); }
function apExtendCredModal(id) {
  document.getElementById('ap-extend-id').value = id;
  document.getElementById('ap-extend-days').value = 30;
  apOpenModal('ap-extend-modal');
}

async function apSubmitCred() {
  const app_id=document.getElementById('ap-cred-app').value;
  const username=document.getElementById('ap-cred-user').value.trim();
  const password=document.getElementById('ap-cred-pass').value.trim();
  const days=parseInt(document.getElementById('ap-cred-days').value)||30;
  const hwid=document.getElementById('ap-cred-hwid').value;
  const notes=document.getElementById('ap-cred-notes').value.trim();
  if (!app_id||!username||!password){apToast('Application, username and password required','error');return;}
  const res=await apFetch('/credentials','POST',{application_id:parseInt(app_id),username,password,days,hwid,notes});
  if(res.success){apToast('User successfully created!','success');apCloseModal('ap-cred-modal');apRefreshCredits();await apCreds();}
  else apToast(res.message||'Failed','error');
}
async function apToggleCred(id){const res=await apFetch(`/credentials/${id}/toggle`,'POST');if(res.success){apToast('Updated status','success');await apCreds();}else apToast(res.message,'error');}
async function apSubmitExtend(){const id=document.getElementById('ap-extend-id').value;const days=parseInt(document.getElementById('ap-extend-days').value)||30;const res=await apFetch(`/credentials/${id}/extend`,'POST',{days});if(res.success){apToast(`+${days} days added`,'success');apCloseModal('ap-extend-modal');await apCreds();}else apToast(res.message,'error');}
async function apBanCred(id, ban) {
  const ok = await apConfirm({
    title: ban ? 'Unban User Account' : 'Ban User Account',
    message: ban ? 'Are you sure you want to unban this user account? They will regain access.' : 'Are you sure you want to ban this user account? They will immediately lose access.',
    confirmText: ban ? 'Unban User' : 'Ban User',
    cancelText: 'Cancel',
    type: ban ? 'purple' : 'danger'
  });
  if (!ok) return;
  const reason = ban ? '' : 'Banned by admin';
  const res = await apFetch(`/credentials/${id}/ban`, 'POST', { reason });
  if (res.success) {
    apToast(ban ? 'Unbanned' : 'Banned', 'success');
    await apCreds();
  } else apToast(res.message, 'error');
}

async function apDelCred(id) {
  const ok = await apConfirm({
    title: 'Delete User Account',
    message: 'Are you sure you want to permanently delete this user account? This cannot be undone.',
    confirmText: 'Delete User',
    cancelText: 'Cancel',
    type: 'danger'
  });
  if (!ok) return;
  const res = await apFetch(`/credentials/${id}`, 'DELETE');
  if (res.success) {
    apToast('Deleted user', 'success');
    await apCreds();
  } else apToast(res.message, 'error');
}

// ── License Keys (AuthCloud Licenses Layout) ──────────────────────────────────
async function apKeys() {
  const [res, ar] = await Promise.all([apFetch('/keys'), apFetch('/applications')]);
  const keys = res.data || [];
  const apps = ar.data || [];
  const activeApp = apps.find(a => String(a.id) === String(apActiveAppId)) || apps[0] || { name: 'EX AI Optimizer', id: 0 };

  const unusedCount = keys.filter(k => !k.used).length;
  const usedCount = keys.filter(k => k.used).length;

  document.getElementById('ap-content').innerHTML = `
    <div class="authcloud-container">
      <!-- Breadcrumb -->
      <div class="authcloud-breadcrumb">
        <span>Manage Apps</span>
        <span>&rsaquo;</span>
        <span>${apEsc(activeApp.name || 'EX AI Optimizer')}</span>
        <span>&rsaquo;</span>
        <span class="current">Licenses</span>
      </div>

      <!-- Header -->
      <div class="authcloud-header">
        <div class="authcloud-header-left">
          <div class="authcloud-icon-box" style="color:#ff4d6d;background:rgba(239,35,60,0.12);border-color:rgba(239,35,60,0.25)">
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M21 2l-2 2m-7.61 7.61a5.5 5.5 0 1 1-7.778 7.778 5.5 5.5 0 0 1 7.777-7.777zm0 0L15.5 7.5m0 0l3 3L22 7l-3-3m-3.5 3.5L19 4"/>
            </svg>
          </div>
          <div>
            <div class="authcloud-title">Licenses</div>
            <div class="authcloud-sub">Generate license keys, inspect redemptions and handle access tiers.</div>
          </div>
        </div>

        <div class="authcloud-header-actions">
          <button class="authcloud-btn-sync" onclick="apKeys()" title="Sync list">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M21.5 2v6h-6M21.34 15.57a10 10 0 1 1-.57-8.38l5.67-5.67"/></svg>
            Sync
          </button>
          <button class="authcloud-btn-primary" onclick="apOpenKeyModal()">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
            + Create License
          </button>
        </div>
      </div>

      <!-- Stat Cards (4 blocks) -->
      <div class="authcloud-stats-grid">
        <div class="authcloud-stat-card">
          <div class="authcloud-stat-label">Total Licenses</div>
          <div class="authcloud-stat-val">${keys.length}</div>
        </div>
        <div class="authcloud-stat-card">
          <div class="authcloud-stat-label">Available</div>
          <div class="authcloud-stat-val" style="color:#4ade80">${unusedCount}</div>
        </div>
        <div class="authcloud-stat-card">
          <div class="authcloud-stat-label">Redeemed / Used</div>
          <div class="authcloud-stat-val" style="color:#94a3b8">${usedCount}</div>
        </div>
        <div class="authcloud-stat-card">
          <div class="authcloud-stat-label">Active App</div>
          <div class="authcloud-stat-val" style="color:#ff4d6d;font-size:20px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${apEsc(activeApp.name||'EX AI')}</div>
        </div>
      </div>

      <!-- Search & Filter Bar -->
      <div class="authcloud-filter-bar">
        <div class="authcloud-search-wrap">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
          <input type="text" id="ap-key-search" placeholder="Search licenses by token or user..." oninput="apFilterKeys()"/>
        </div>
        <div>
          <select class="authcloud-dropdown-select" onchange="apFilterKeyStatus(this.value)">
            <option value="all">All licenses</option>
            <option value="unused">Unused only</option>
            <option value="used">Used only</option>
          </select>
        </div>
      </div>

      <!-- Table Section -->
      <div class="authcloud-card-table">
        <div style="overflow-x:auto">
          <table class="authcloud-table">
            <thead>
              <tr>
                <th style="width:36px;padding-left:18px"><input type="checkbox" class="ac-checkbox" onclick="document.querySelectorAll('.ac-key-chk').forEach(c=>c.checked=this.checked)"/></th>
                <th>LICENSE KEY</th>
                <th>STATUS</th>
                <th>LEVEL / TIER</th>
                <th>DAYS</th>
                <th>ASSIGNED TO</th>
                <th>EXPIRES</th>
                <th>GENERATED BY</th>
                <th style="text-align:right;padding-right:18px">ACTIONS</th>
              </tr>
            </thead>
            <tbody id="ap-keys-tbody">
              ${keys.length === 0
                ? `<tr><td colspan="9" style="text-align:center;padding:54px 20px;color:#64748b;">
                    <div style="font-size:26px;margin-bottom:8px">🔑</div>
                    <div style="font-size:14px;font-weight:600;color:#94a3b8">No license keys yet</div>
                    <div style="font-size:12px;margin-top:4px">Click "+ Create License" to issue license keys.</div>
                  </td></tr>`
                : keys.map(k => `
                <tr class="ap-key-row" data-search="${apAttr((k.key_value||'') + ' ' + (k.assigned_to||'') + ' ' + (k.key_type||''))}" data-status="${k.used?'used':'unused'}">
                  <td style="padding-left:18px"><input type="checkbox" class="ac-checkbox ac-key-chk"/></td>
                  <td>
                    <div class="ac-user-col">
                      <div class="ac-username">
                        <span style="font-family:var(--ap-mono);color:#ff4d6d">${apEsc(k.key_value)}</span>
                        <span class="ac-copy-icon" title="Copy key" onclick="apCopy('${apAttr(k.key_value||'')}')">
                          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>
                        </span>
                      </div>
                      <div class="ac-user-sub">${k.notes ? apEsc(k.notes) : 'License token'}</div>
                    </div>
                  </td>
                  <td>
                    ${(k.is_blacklisted || String(k.assigned_to || '').startsWith('BLACKLISTED:'))
                      ? `<span class="ac-badge-banned" style="font-weight:800;">BLACKLISTED</span>`
                      : (k.used
                        ? `<span class="ac-badge-paused">Redeemed</span>`
                        : `<span class="ac-badge-active">Available</span>`)}
                  </td>
                  <td>
                    <span class="ap-badge ${k.key_type==='lifetime'?'ap-badge-gold':k.key_type==='premium'?'ap-badge-red':'ap-badge-gray'}" style="text-transform:capitalize">
                      ${apEsc(k.key_type || 'Standard')}
                    </span>
                  </td>
                  <td>
                    <span style="color:#cbd5e1;font-size:13px;font-weight:600">${k.days} <span style="font-size:11px;color:#64748b">days</span></span>
                  </td>
                  <td>
                    <span style="color:${k.assigned_to?'#f1f5f9':'#64748b'};font-size:12.5px">${apEsc(k.assigned_to || 'None')}</span>
                  </td>
                  <td>
                    <span style="color:#94a3b8;font-size:12px">${apEsc(k.expires_at || 'Lifetime')}</span>
                  </td>
                  <td>
                    <div class="ac-badge-user-gen">
                      <span class="ac-user-avatar-mini" style="background:#ef233c">${(AP_USER?.username || 'A').charAt(0).toUpperCase()}</span>
                      <span>${apEsc(AP_USER?.username || 'alex1455')}</span>
                    </div>
                  </td>
                  <td style="text-align:right;padding-right:18px">
                    <button class="ac-action-dots" onclick="apDelKey(${k.id})" title="Delete license">
                      <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
                    </button>
                  </td>
                </tr>`).join('')}
            </tbody>
          </table>
        </div>
      </div>
    </div>`;

  apEnsureKeyModal();
}

function apFilterKeys() {
  const q = (document.getElementById('ap-key-search')?.value || '').toLowerCase().trim();
  document.querySelectorAll('.ap-key-row').forEach(row => {
    const s = row.getAttribute('data-search') || '';
    row.style.display = s.toLowerCase().includes(q) ? '' : 'none';
  });
}

function apFilterKeyStatus(val) {
  document.querySelectorAll('.ap-key-row').forEach(row => {
    const st = row.getAttribute('data-status') || '';
    if (val === 'all' || st === val) {
      row.style.display = '';
    } else {
      row.style.display = 'none';
    }
  });
}

function apEnsureKeyModal() {
  if (document.getElementById('ap-key-modal')) return;
  const m = document.createElement('div');
  m.className = 'ap-modal-overlay hidden'; m.id = 'ap-key-modal';
  m.innerHTML = `
    <div style="background:#090d16;border:1px solid #1e293b;border-radius:14px;width:480px;max-width:calc(100vw - 32px);box-shadow:0 20px 60px rgba(0,0,0,0.8);overflow:hidden;">
      <div style="padding:18px 22px;background:#0d121f;border-bottom:1px solid #1e293b;display:flex;align-items:center;justify-content:space-between">
        <div style="display:flex;align-items:center;gap:12px">
          <div class="authcloud-icon-box" style="width:36px;height:36px;color:#ff4d6d;background:rgba(239,35,60,0.12);border-color:rgba(239,35,60,0.25)">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 2l-2 2m-7.61 7.61a5.5 5.5 0 1 1-7.778 7.778 5.5 5.5 0 0 1 7.777-7.777zm0 0L15.5 7.5m0 0l3 3L22 7l-3-3m-3.5 3.5L19 4"/></svg>
          </div>
          <div>
            <h3 style="font-size:16px;font-weight:700;color:#fff;margin:0">Create a new license</h3>
            <div style="font-size:11px;color:#64748b;margin-top:2px">Produce custom masked redeemable license keys</div>
          </div>
        </div>
        <button class="ap-modal-close" onclick="apCloseModal('ap-key-modal')">×</button>
      </div>
      <div style="padding:22px">
        <div class="ap-field" style="margin-bottom:14px">
          <label style="color:#94a3b8;font-size:11px;font-weight:700;letter-spacing:.6px">LICENSE AMOUNT *</label>
          <input id="ap-key-count" type="number" style="background:#0d121f;border:1px solid #1e293b;color:#f1f5f9;border-radius:8px;padding:10px 12px;width:100%" value="1" min="1" max="100"/>
        </div>
        <div class="ap-field" style="margin-bottom:14px">
          <label style="color:#94a3b8;font-size:11px;font-weight:700;letter-spacing:.6px">LICENSE MASK *</label>
          <input id="ap-key-mask" style="background:#0d121f;border:1px solid #1e293b;color:#f1f5f9;border-radius:8px;padding:10px 12px;width:100%" value="******-******-******-******-******-******" placeholder="******-******-******-******-******-******"/>
          <div style="display:flex; align-items:center; gap:20px; margin-top:8px;">
            <label style="display:flex; align-items:center; gap:7px; font-size:12px; color:#94a3b8; cursor:pointer;">
              <input type="checkbox" id="ap-key-lowercase" style="accent-color:#ef4444; width:15px; height:15px;"/> Lowercase Letters
            </label>
            <label style="display:flex; align-items:center; gap:7px; font-size:12px; color:#94a3b8; cursor:pointer;">
              <input type="checkbox" id="ap-key-uppercase" checked style="accent-color:#ef4444; width:15px; height:15px;"/> Uppercase Letters
            </label>
          </div>
        </div>
        <div class="ap-field" style="margin-bottom:14px">
          <label style="color:#94a3b8;font-size:11px;font-weight:700;letter-spacing:.6px">EXPIRY DURATION *</label>
          <select id="ap-key-days" style="background:#0d121f;border:1px solid #1e293b;color:#f1f5f9;border-radius:8px;padding:10px 12px;width:100%">
            <option value="1">1 Day</option>
            <option value="3">3 Days</option>
            <option value="7">7 Days</option>
            <option value="30" selected>30 Days (1 Month)</option>
            <option value="90">90 Days</option>
            <option value="365">365 Days (1 Year)</option>
            <option value="9999">Lifetime</option>
          </select>
        </div>
        <div class="ap-field" style="margin-bottom:20px">
          <label style="color:#94a3b8;font-size:11px;font-weight:700;letter-spacing:.6px">LICENSE NOTE (OPTIONAL)</label>
          <input id="ap-key-notes" style="background:#0d121f;border:1px solid #1e293b;color:#f1f5f9;border-radius:8px;padding:10px 12px;width:100%" placeholder="Batch note, reseller tag, etc."/>
        </div>
        <div style="display:flex; justify-content:flex-end; gap:10px; margin-top:8px;">
          <button type="button" style="padding:10px 18px; border-radius:8px; background:#1e293b; color:#cbd5e1; border:none; font-size:13px; font-weight:600; cursor:pointer;" onclick="apCloseModal('ap-key-modal')">Cancel</button>
          <button type="button" class="authcloud-btn-primary" style="padding:10px 22px; font-size:13px; font-weight:700; border-radius:8px; cursor:pointer;" onclick="apSubmitKey()">
            Create License
          </button>
        </div>
      </div>
    </div>`;
  document.body.appendChild(m);
}

function apOpenKeyModal() { apEnsureKeyModal(); apOpenModal('ap-key-modal'); }
async function apSubmitKey(){
  const count = parseInt(document.getElementById('ap-key-count')?.value) || 1;
  const days = parseInt(document.getElementById('ap-key-days')?.value) || 30;
  const mask = (document.getElementById('ap-key-mask')?.value || '').trim();
  const uppercase = document.getElementById('ap-key-uppercase')?.checked ?? true;
  const lowercase = document.getElementById('ap-key-lowercase')?.checked ?? false;
  const notes = (document.getElementById('ap-key-notes')?.value || '').trim();

  const res = await apFetch('/keys', 'POST', {
    count,
    days,
    key_type: 'standard',
    mask,
    uppercase,
    lowercase,
    notes
  });
  if (res.success) {
    apToast(`${count} License key(s) generated!`, 'success');
    apCloseModal('ap-key-modal');
    await apKeys();
  } else {
    apToast(res.message || 'Failed', 'error');
  }
}
async function apDelKey(id) {
  const ok = await apConfirm({
    title: 'Delete License Key',
    message: 'Are you sure you want to permanently delete this license key?',
    confirmText: 'Delete Key',
    cancelText: 'Cancel',
    type: 'danger'
  });
  if (!ok) return;
  const res = await apFetch(`/keys/${id}`, 'DELETE');
  if (res.success) {
    apToast('Key deleted!', 'success');
    await apKeys();
  } else apToast(res.message, 'error');
}

// ── Webhooks ──────────────────────────────────────────────────────────────────
async function apWebhooks() {
  const res = await apFetch('/webhooks');
  if (res && res.webhooks_locked) {
    document.getElementById('ap-content').innerHTML = `
      <div class="ap-card" style="padding:36px 26px; text-align:center; border:1px solid rgba(239,35,60,0.4);">
        <div style="font-size:18px; font-weight:800; color:#fff; margin-bottom:8px;">Webhooks &amp; Logs Locked</div>
        <p style="font-size:13.5px; color:var(--ap-muted); max-width:520px; margin:0 auto 18px;">
          ${apEsc(res.message || 'Webhooks & Logs are included exclusively in the Seller Plan (₹399 / 30 Days or ₹1,500 / 1 Year).')}
        </p>
        <div style="display:flex;gap:10px;justify-content:center;flex-wrap:wrap;"><button class="ap-btn ap-btn-primary" onclick="apNav('plans', document.getElementById('ap-nav-plans'))">Buy Seller Plan →</button><button class="ap-btn ap-btn-ghost" onclick="apNav('tickets', document.getElementById('ap-nav-tickets'))">Open Buy Ticket</button></div>
      </div>`;
    return;
  }
  const whs = res.data || [];
  document.getElementById('ap-content').innerHTML = `
    <div class="ap-card">
      <div class="ap-card-hd">
        <div><div class="ap-card-title">Discord &amp; Event Webhooks</div><div class="ap-card-sub">Real-time HTTP POST notifications &amp; Discord embed logs for auth events.</div></div>
        <button class="ap-btn ap-btn-primary ap-btn-sm" onclick="apOpenWHModal()">+ Add Webhook</button>
      </div>
      <div style="overflow-x:auto">
        <table class="ap-table">
          <thead><tr><th>Application</th><th>Endpoint URL</th><th>Events</th><th>Status</th><th>Last Trigger</th><th style="text-align:right">Actions</th></tr></thead>
          <tbody>
            ${whs.length===0?`<tr><td colspan="6" class="ap-empty">No webhooks configured yet. Click "+ Add Webhook" above.</td></tr>`:
            whs.map(w=>`<tr>
              <td style="font-size:12px;font-weight:700;color:#ff4d6d;">${apEsc(w.app_name || (w.application_id ? 'App #' + w.application_id : 'All Applications'))}</td>
              <td class="ap-mono" style="font-size:11px;max-width:240px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${apEsc(w.url)}</td>
              <td style="font-size:11px">${apEsc(w.events||'all')}</td>
              <td>${w.active?`<span class="ap-badge ap-badge-green">Active</span>`:`<span class="ap-badge ap-badge-gray">Inactive</span>`}</td>
              <td style="font-size:11px;color:var(--ap-muted2)">${apEsc(w.last_trigger||'Never')}</td>
              <td style="text-align:right;white-space:nowrap">
                <button class="ap-btn ap-btn-secondary ap-btn-sm" style="margin-right:6px;" onclick="apTestWH(${w.id}, this)">Test</button>
                <button class="ap-btn ap-btn-danger ap-btn-sm" onclick="apDelWH(${w.id})">Delete</button>
              </td>
            </tr>`).join('')}
          </tbody>
        </table>
      </div>
    </div>`;
  apEnsureWHModal();
}

function apEnsureWHModal() {
  if (document.getElementById('ap-wh-modal')) {
    const appSelect = document.getElementById('ap-wh-app');
    if (appSelect) {
      let activeApp = apAppsList.find(a => String(a.id) === String(apActiveAppId)) || (apAppsList.length > 0 ? apAppsList[0] : null);
      let opts = '<option value="0">All Applications (Global Webhook)</option>';
      opts += apAppsList.map(a => `<option value="${a.id}" ${activeApp && activeApp.id === a.id ? 'selected' : ''}>${apEsc(a.name)} (ID: ${a.id})</option>`).join('');
      appSelect.innerHTML = opts;
    }
    return;
  }
  const evts = ['login','register','keyuse','ban','expire','logout'];
  const chks = evts.map(e=>`<label style="display:flex;align-items:center;gap:7px;font-size:13px;margin-bottom:7px"><input type="checkbox" id="ap-wh-ev-${e}" checked style="accent-color:var(--ap-red)"/>${e}</label>`).join('');
  
  let activeApp = apAppsList.find(a => String(a.id) === String(apActiveAppId)) || (apAppsList.length > 0 ? apAppsList[0] : null);
  let opts = '<option value="0">All Applications (Global Webhook)</option>';
  opts += apAppsList.map(a => `<option value="${a.id}" ${activeApp && activeApp.id === a.id ? 'selected' : ''}>${apEsc(a.name)} (ID: ${a.id})</option>`).join('');

  const m = document.createElement('div');
  m.className = 'ap-modal-overlay hidden'; m.id = 'ap-wh-modal';
  m.innerHTML = `<div class="ap-modal">
    <div class="ap-modal-hd"><h3>Add Discord / Event Webhook</h3><button class="ap-modal-close" onclick="apCloseModal('ap-wh-modal')">×</button></div>
    <div class="ap-modal-body">
      <div class="ap-field">
        <label>Target Application</label>
        <select class="ap-select" id="ap-wh-app" style="width:100%;margin-bottom:12px">${opts}</select>
      </div>
      <div class="ap-field">
        <label>Discord / Endpoint URL *</label>
        <input class="ap-input" id="ap-wh-url" placeholder="https://discord.com/api/webhooks/..."/>
      </div>
      <div class="ap-field">
        <label>Subscribed Events</label>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:4px;background:#06060c;padding:10px 14px;border-radius:8px;border:1px solid rgba(255,255,255,0.06);margin-bottom:12px;">
          ${chks}
        </div>
      </div>
      <div class="ap-field">
        <label>Secret Key (optional)</label>
        <input class="ap-input" id="ap-wh-secret" placeholder="Optional signature secret"/>
      </div>
      <button class="ap-btn ap-btn-primary" style="width:100%;justify-content:center;margin-top:8px" onclick="apSubmitWH()">Save Webhook</button>
    </div>
  </div>`;
  document.body.appendChild(m);
}

function apOpenWHModal() { apOpenModal('ap-wh-modal'); }
async function apSubmitWH(){
  const urlEl = document.getElementById('ap-wh-url');
  const url = urlEl?.value.trim() || '';
  if (!url) { apToast('Discord Webhook URL required', 'error'); return; }
  const appId = parseInt(document.getElementById('ap-wh-app')?.value || '0', 10);
  const evts = ['login','register','keyuse','ban','expire','logout'].filter(e => document.getElementById(`ap-wh-ev-${e}`)?.checked).join(',') || 'all';
  const secret = document.getElementById('ap-wh-secret')?.value?.trim() || '';
  const btn = event?.target;
  if (btn) { btn.disabled = true; btn.textContent = 'Saving...'; }
  try {
    const res = await apFetch('/webhooks', 'POST', { url, application_id: appId, events: evts, secret });
    if (res.success) {
      apToast('Webhook saved & active!', 'success');
      apCloseModal('ap-wh-modal');
      if (urlEl) urlEl.value = '';
      if (document.getElementById('ws-wh-url')) {
        apReloadAppSettings();
      }
      if (document.getElementById('ap-content') && (typeof apCurrentPage !== 'undefined' ? apCurrentPage === 'webhooks' : true)) {
        await apWebhooks();
      }
    } else {
      apToast(res.message || 'Failed to save webhook', 'error');
    }
  } catch (err) {
    apToast('Error: ' + err.message, 'error');
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = 'Save Webhook'; }
  }
}

async function apTestWH(id, btn) {
  if (btn) { btn.disabled = true; btn.textContent = 'Testing...'; }
  try {
    const res = await apFetch(`/webhooks/${id}/test`, 'POST');
    if (res.success) {
      apToast('Discord test log delivered successfully! Check your Discord channel.', 'success');
      await apWebhooks();
    } else {
      apToast(res.message || 'Delivery failed. Check webhook URL.', 'error');
    }
  } catch (e) {
    apToast('Test error: ' + e.message, 'error');
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = 'Test'; }
  }
}

async function apDelWH(id) {
  const ok = await apConfirm({
    title: 'Delete Webhook',
    message: 'Are you sure you want to delete this webhook endpoint?',
    confirmText: 'Delete Webhook',
    cancelText: 'Cancel',
    type: 'danger'
  });
  if (!ok) return;
  const res = await apFetch(`/webhooks/${id}`, 'DELETE');
  if (res.success) {
    apToast('Deleted', 'success');
    await apWebhooks();
  } else apToast(res.message, 'error');
}

// ── SDK & Loaders (System Section) ───────────────────────────────────────────
let apSdkCurrentLang = 'cpp';
window._sdkSnippets = {};

function apSelectSdkLang(lang) {
  apSdkCurrentLang = lang;
  document.querySelectorAll('.sdk-lang-btn').forEach(b => {
    b.classList.toggle('ap-btn-primary', b.getAttribute('data-lang') === lang);
    b.classList.toggle('ap-btn-secondary', b.getAttribute('data-lang') !== lang);
  });
  const codeEl = document.getElementById('sdk-code-pre');
  const labelEl = document.getElementById('sdk-code-lang-label');
  const dlBtn = document.getElementById('sdk-download-active-btn');
  if (codeEl && window._sdkSnippets) {
    codeEl.textContent = window._sdkSnippets[lang] || '';
  }
  if (labelEl) {
    const titles = { cpp: 'C++ (KeyAuth SDK Loader)', csharp: 'C# (.NET Console / WinForms Loader)', python: 'Python Client Loader', curl: 'cURL / Protocol Handshake' };
    labelEl.textContent = titles[lang] || lang.toUpperCase();
  }
  if (dlBtn) {
    const dlLabels = {
      cpp: '⬇ Download C++ SDK (.zip)',
      csharp: '⬇ Download C# (.NET) SDK (.zip)',
      python: '⬇ Download Python SDK (.zip)',
      curl: '📦 Download All SDKs (.zip)'
    };
    dlBtn.innerHTML = dlLabels[lang] || '⬇ Download SDK (.zip)';
  }
}

function apDownloadActiveSdk() {
  const lang = (apSdkCurrentLang === 'curl') ? 'all' : apSdkCurrentLang;
  apDownloadSdk(lang);
}

function apCopyAllAppCredentials(btnEl = null) {
  let activeApp = apAppsList.find(a => String(a.id) === String(apActiveAppId));
  if (!activeApp && apAppsList.length > 0) activeApp = apAppsList[0];
  if (!activeApp) {
    apToast('No application selected', 'error');
    return;
  }
  const appName = activeApp.name || '';
  const ownerId = AP_USER?.owner_id || '';
  const appSecret = activeApp.secret || '';
  const appVersion = activeApp.version || '1.0.0';
  const serverUrl = apGetServerUrl();

  const textToCopy = 
`Application Name : ${appName}
Owner ID         : ${ownerId}
Secret Key       : ${appSecret}
Version          : ${appVersion}
Server URL       : ${serverUrl}/`;

  apCopy(textToCopy, btnEl);
  apToast('All application credentials copied serial by serial!', 'success');
}

async function apSdkAppChanged(appId) {
  const app = apAppsList.find(a => String(a.app_id || a.id) === String(appId));
  if (app) {
    apActiveAppId = String(app.id);
    localStorage.setItem('ap-active-app-id', apActiveAppId);
  }
  await apSdk();
}

async function apSdk() {
  const [langsRes, appsRes] = await Promise.all([apFetch('/sdk/languages'), apFetch('/applications')]);
  let langs = Array.isArray(langsRes.data) && langsRes.data.length > 0
    ? langsRes.data
    : ['cpp', 'python', 'csharp', 'java', 'lua', 'powershell'];
  const apps  = appsRes.data || [];
  if (apps.length > 0) apAppsList = apps;

  const langInfo = {
    all:        { icon: '📦', label: 'All SDKs',   ext: 'zip' },
    python:     { icon: '🐍', label: 'Python',     ext: 'py' },
    csharp:     { icon: '🟦', label: 'C# (.NET)',  ext: 'cs' },
    java:       { icon: '☕', label: 'Java',       ext: 'java' },
    cpp:        { icon: '⚙️', label: 'C++ Loader', ext: 'cpp' },
    lua:        { icon: '🌙', label: 'Lua',        ext: 'lua' },
    powershell: { icon: '📦', label: 'PowerShell', ext: 'ps1' }
  };

  if (!langs.some(l => (l.id || l) === 'all')) {
    langs = [{ id: 'all', label: 'All SDKs', icon: '📦', ext: '.zip' }, ...langs];
  }
  
  let activeApp = apAppsList.find(a => String(a.id) === String(apActiveAppId)) || (apps.length > 0 ? apps[0] : null);
  const currentAppId = activeApp ? (activeApp.app_id || activeApp.id) : (apps.length > 0 ? (apps[0].app_id || apps[0].id) : 'default');
  const appName = activeApp ? activeApp.name : 'Sample App';
  const ownerId = AP_USER?.owner_id || 'YOUR_OWNER_ID';
  const appSecret = activeApp ? (activeApp.secret || '') : '';
  const appVersion = activeApp ? (activeApp.version || '1.0.0') : '1.0.0';
  const serverUrl = apGetServerUrl();

  let opts = '';
  if (apps.length > 0) {
    opts = apps.map(a => `<option value="${a.app_id || a.id}" ${(a.app_id == currentAppId || a.id == currentAppId) ? 'selected' : ''}>${apEsc(a.name)} (ID: ${a.id})</option>`).join('');
  } else {
    opts = `<option value="default" selected>Default Template Application</option>`;
  }

  const sdkSnippets = {
    cpp: `// C++ KeyAuth SDK Integration for ${appName}
#include <iostream>
#include <string>
#include "KeyAuth.hpp"

using namespace KeyAuth;

// Application Credentials
std::string name     = "${appName}";
std::string ownerid  = "${ownerId}";
std::string secret   = "${appSecret}";
std::string version  = "${appVersion}";
std::string url      = "${serverUrl}/"; // ELITE Server Endpoint

api KeyAuthApp(name, ownerid, secret, version, url);

int main() {
    KeyAuthApp.init();
    if (!KeyAuthApp.response.success) {
        std::cout << "Init failed: " << KeyAuthApp.response.message << std::endl;
        return 1;
    }
    std::cout << "Connected to ${appName} authentication server!" << std::endl;

    // Login Example:
    std::string user, pass;
    std::cout << "Enter username: "; std::cin >> user;
    std::cout << "Enter password: "; std::cin >> pass;
    KeyAuthApp.login(user, pass);

    if (KeyAuthApp.response.success) {
        std::cout << "Login successful! Welcome, " << user << std::endl;
    } else {
        std::cout << "Access Denied: " << KeyAuthApp.response.message << std::endl;
    }
    return 0;
}`,

    csharp: `// C# .NET Integration for ${appName}
using System;
using KeyAuth;

namespace LoaderApp
{
    class Program
    {
        public static api KeyAuthApp = new api(
            name: "${appName}",
            ownerid: "${ownerId}",
            secret: "${appSecret}",
            version: "${appVersion}",
            apiUrl: "${serverUrl}/"
        );

        static void Main(string[] args)
        {
            KeyAuthApp.init();
            if (!KeyAuthApp.response.success)
            {
                Console.WriteLine("Init Failed: " + KeyAuthApp.response.message);
                return;
            }

            Console.WriteLine("Server Connected: ${appName}");
            Console.Write("Enter Username: ");
            string username = Console.ReadLine();
            Console.Write("Enter Password: ");
            string password = Console.ReadLine();

            KeyAuthApp.login(username, password);
            if (KeyAuthApp.response.success)
            {
                Console.WriteLine("Access Granted! Session Initialized.");
            }
            else
            {
                Console.WriteLine("Access Denied: " + KeyAuthApp.response.message);
            }
        }
    }
}`,

    python: `# Python Authentication Client for ${appName}
import requests

SERVER_URL = "${serverUrl}/"
NAME       = "${appName}"
OWNER_ID   = "${ownerId}"
SECRET     = "${appSecret}"
VERSION    = "${appVersion}"

def init():
    r = requests.post(SERVER_URL, data={
        "type": "init", "name": NAME, "ownerid": OWNER_ID, "secret": SECRET, "ver": VERSION
    })
    return r.json()

def login(username, password):
    r = requests.post(SERVER_URL, data={
        "type": "login", "username": username, "pass": password, "name": NAME, "ownerid": OWNER_ID
    })
    return r.json()

def license_login(key):
    r = requests.post(SERVER_URL, data={
        "type": "license", "key": key, "name": NAME, "ownerid": OWNER_ID
    })
    return r.json()

if __name__ == "__main__":
    print("Init Result:", init())
    print("Login Result:", login("user1", "pass123"))`,

    curl: `# cURL / Direct Protocol Handshake for ${appName}

# 1. Initialize API Connection:
curl -X POST "${serverUrl}/" \\
  -d "type=init" \\
  -d "name=${encodeURIComponent(appName)}" \\
  -d "ownerid=${ownerId}" \\
  -d "secret=${appSecret}" \\
  -d "ver=${appVersion}"

# 2. Authenticate User Credentials:
curl -X POST "${serverUrl}/" \\
  -d "type=login" \\
  -d "username=TARGET_USERNAME" \\
  -d "pass=TARGET_PASSWORD" \\
  -d "name=${encodeURIComponent(appName)}" \\
  -d "ownerid=${ownerId}"

# 3. Redeem License Key:
curl -X POST "${serverUrl}/" \\
  -d "type=license" \\
  -d "key=ELITE-XXXXX-XXXXX" \\
  -d "name=${encodeURIComponent(appName)}" \\
  -d "ownerid=${ownerId}"`
  };

  window._sdkSnippets = sdkSnippets;

  document.getElementById('ap-content').innerHTML = `
    <!-- Top Configuration Header & App Selector -->
    <div class="ap-card" style="margin-bottom:20px; padding:22px 26px; border-radius:18px;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:16px;">
        <div>
          <h3 style="font-size:20px; font-weight:800; color:var(--ap-text); margin:0;">SDKs &amp; Client Loaders</h3>
          <p style="font-size:13.5px; color:var(--ap-muted2); margin-top:4px; margin-bottom:0;">
            Download pre-configured client loaders (C++, C#, Python) with embedded HWID protection &amp; anti-tamper security.
          </p>
        </div>
        <div style="display:flex; align-items:center; gap:12px;">
          <label style="font-size:13px; font-weight:700; color:var(--ap-text); white-space:nowrap;">Application:</label>
          <select id="ap-sdk-app" class="ap-select" onchange="apSdkAppChanged(this.value)" style="min-width:250px; background-color:#130e18; border:1px solid rgba(239,68,68,0.35); border-radius:11px; padding:10px 36px 10px 14px; color:#f8fafc; font-size:13.5px; font-weight:600; outline:none;">
            ${opts}
          </select>
        </div>
      </div>
    </div>

    <!-- Application Credentials Quick-Copy Card -->
    <div class="ap-card" style="margin-bottom:20px; padding:24px 28px; border-radius:18px; border:1px solid rgba(239,68,68,0.35); background:linear-gradient(135deg, rgba(20,20,35,0.85), rgba(10,10,20,0.95)); box-shadow:0 0 30px rgba(239,68,68,0.1);">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:20px; flex-wrap:wrap; gap:16px;">
        <div>
          <div style="display:flex; align-items:center; gap:10px;">
            <h4 style="font-size:18px; font-weight:800; color:#ffffff; margin:0;">Application Details &amp; Credentials</h4>
            <span class="ap-badge ap-badge-red" style="font-size:11px; font-weight:800; padding:4px 10px; cursor:pointer;" onclick="apCopyAllAppCredentials(this)">📋 CLICK TO COPY ALL</span>
          </div>
          <p style="font-size:13px; color:var(--ap-muted2); margin-top:5px; margin-bottom:0;">
            Quickly copy your application credentials to configure your software, cheat loader, or launcher.
          </p>
        </div>
        <button class="ap-btn ap-btn-primary" style="padding:10px 22px; font-size:13.5px; font-weight:700; display:flex; align-items:center; gap:8px; box-shadow:0 0 20px rgba(239,68,68,0.35);" onclick="apCopyAllAppCredentials(this)">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="16" height="16"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>
          📋 Copy All Application Details
        </button>
      </div>

      <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(220px, 1fr)); gap:12px;">
        <!-- App Name -->
        <div style="background:#07070d; border:1px solid rgba(255,255,255,0.08); border-radius:12px; padding:12px 16px;">
          <div style="font-size:11px; font-weight:700; color:var(--ap-muted2); text-transform:uppercase; letter-spacing:0.5px;">Application Name</div>
          <div style="display:flex; align-items:center; justify-content:space-between; margin-top:6px; gap:8px;">
            <span style="font-family:var(--ap-mono); font-size:14px; font-weight:700; color:#ffffff; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${apEsc(appName)}</span>
            <button class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:4px 10px; font-size:11.5px; font-weight:700;" onclick="apCopy('${apAttr(appName)}')">Copy</button>
          </div>
        </div>

        <!-- Owner ID -->
        <div style="background:#07070d; border:1px solid rgba(255,255,255,0.08); border-radius:12px; padding:12px 16px;">
          <div style="font-size:11px; font-weight:700; color:var(--ap-muted2); text-transform:uppercase; letter-spacing:0.5px;">Owner ID</div>
          <div style="display:flex; align-items:center; justify-content:space-between; margin-top:6px; gap:8px;">
            <span style="font-family:var(--ap-mono); font-size:14px; font-weight:700; color:#ef4444; letter-spacing:0.8px;">${apEsc(ownerId)}</span>
            <button class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:4px 10px; font-size:11.5px; font-weight:700;" onclick="apCopy('${apAttr(ownerId)}')">Copy</button>
          </div>
        </div>

        <!-- App Secret -->
        <div style="background:#07070d; border:1px solid rgba(255,255,255,0.08); border-radius:12px; padding:12px 16px;">
          <div style="font-size:11px; font-weight:700; color:var(--ap-muted2); text-transform:uppercase; letter-spacing:0.5px;">Secret Key</div>
          <div style="display:flex; align-items:center; justify-content:space-between; margin-top:6px; gap:8px;">
            <span style="font-family:var(--ap-mono); font-size:13px; font-weight:600; color:#ff4d6d; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;" title="${apAttr(appSecret)}">${appSecret ? (appSecret.substring(0, 16) + '...') : '—'}</span>
            <button class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:4px 10px; font-size:11.5px; font-weight:700;" onclick="apCopy('${apAttr(appSecret)}')">Copy</button>
          </div>
        </div>

        <!-- Version -->
        <div style="background:#07070d; border:1px solid rgba(255,255,255,0.08); border-radius:12px; padding:12px 16px;">
          <div style="font-size:11px; font-weight:700; color:var(--ap-muted2); text-transform:uppercase; letter-spacing:0.5px;">Version</div>
          <div style="display:flex; align-items:center; justify-content:space-between; margin-top:6px; gap:8px;">
            <span style="font-family:var(--ap-mono); font-size:14px; font-weight:700; color:#38bdf8;">${apEsc(appVersion)}</span>
            <button class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:4px 10px; font-size:11.5px; font-weight:700;" onclick="apCopy('${apAttr(appVersion)}')">Copy</button>
          </div>
        </div>

        <!-- Server Endpoint URL -->
        <div style="background:#07070d; border:1px solid rgba(255,255,255,0.08); border-radius:12px; padding:12px 16px; grid-column:1/-1;">
          <div style="font-size:11px; font-weight:700; color:var(--ap-muted2); text-transform:uppercase; letter-spacing:0.5px;">Server Endpoint URL</div>
          <div style="display:flex; align-items:center; justify-content:space-between; margin-top:6px; gap:8px;">
            <span style="font-family:var(--ap-mono); font-size:14px; font-weight:700; color:#22c55e;">${serverUrl}/</span>
            <button class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:4px 10px; font-size:11.5px; font-weight:700;" onclick="apCopy('${serverUrl}/')">Copy</button>
          </div>
        </div>
      </div>

      <!-- 1-Click Copy All Bar -->
      <div style="margin-top:14px; background:#040408; border:1px dashed rgba(239,68,68,0.4); border-radius:12px; padding:12px 18px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
        <div style="font-size:12.5px; color:#cbd5e1; display:flex; align-items:center; gap:8px;">
          <span style="color:#22c55e; font-weight:800;">✓ Ready to paste:</span>
          <span>Copies Application Name, Owner ID, Secret Key, Version, and Server URL serial by serial.</span>
        </div>
        <button class="ap-btn ap-btn-primary ap-btn-sm" style="padding:8px 20px; font-size:12.5px; font-weight:700;" onclick="apCopyAllAppCredentials(this)">
          📋 Copy All Details Now
        </button>
      </div>
    </div>

    <!-- Client Loader Source Code & Direct Download Card -->
    <div class="ap-card" style="margin-bottom:20px; padding:22px 26px; border-radius:18px;">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:18px; flex-wrap:wrap; gap:14px;">
        <div>
          <h4 style="font-size:16px; font-weight:800; color:var(--ap-text); margin:0;">Client Loader Source Code &amp; SDK Download</h4>
          <p style="font-size:13px; color:var(--ap-muted2); margin-top:3px; margin-bottom:0;">
            Select language below to view pre-filled loader code and download its ready-to-use SDK package.
          </p>
        </div>
        <div style="display:flex; gap:10px; align-items:center;">
          <button id="sdk-download-active-btn" class="ap-btn ap-btn-primary" style="padding:9px 18px; font-size:13px; font-weight:700;" onclick="apDownloadActiveSdk()">
            ⬇ Download C++ SDK (.zip)
          </button>
          <button class="ap-btn ap-btn-secondary" style="padding:9px 16px; font-size:13px; font-weight:700;" onclick="apCopy(document.getElementById('sdk-code-pre').innerText)">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="13" height="13"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>
            Copy Code
          </button>
        </div>
      </div>

      <!-- Language Buttons -->
      <div style="display:flex; gap:10px; margin-bottom:16px; flex-wrap:wrap;">
        <button class="ap-btn sdk-lang-btn ${apSdkCurrentLang === 'cpp' ? 'ap-btn-primary' : 'ap-btn-secondary'}" data-lang="cpp" style="padding:8px 18px; font-size:13px; font-weight:700;" onclick="apSelectSdkLang('cpp')">C++ (KeyAuth)</button>
        <button class="ap-btn sdk-lang-btn ${apSdkCurrentLang === 'csharp' ? 'ap-btn-primary' : 'ap-btn-secondary'}" data-lang="csharp" style="padding:8px 18px; font-size:13px; font-weight:700;" onclick="apSelectSdkLang('csharp')">C# (.NET)</button>
        <button class="ap-btn sdk-lang-btn ${apSdkCurrentLang === 'python' ? 'ap-btn-primary' : 'ap-btn-secondary'}" data-lang="python" style="padding:8px 18px; font-size:13px; font-weight:700;" onclick="apSelectSdkLang('python')">Python</button>
        <button class="ap-btn sdk-lang-btn ${apSdkCurrentLang === 'curl' ? 'ap-btn-primary' : 'ap-btn-secondary'}" data-lang="curl" style="padding:8px 18px; font-size:13px; font-weight:700;" onclick="apSelectSdkLang('curl')">cURL Handshake</button>
        <a href="https://github.com/EliteAuth" target="_blank" rel="noopener" class="ap-btn ap-btn-ghost" style="margin-left:auto; padding:8px 16px; font-size:12.5px; font-weight:700; border:1px solid rgba(255,255,255,0.16); color:#e2e8f0; text-decoration:none;">
          GitHub Open-Source SDKs ↗
        </a>
      </div>

      <!-- Code Box -->
      <div style="position:relative; background:#040407; border:1px solid rgba(239,68,68,0.25); border-radius:14px; overflow:hidden;">
        <div style="background:#0a0a12; padding:10px 18px; display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid rgba(255,255,255,0.06); font-size:12px; color:var(--ap-muted2);">
          <span style="font-family:var(--ap-mono); font-weight:700; color:#ff4d6d;" id="sdk-code-lang-label">C++ (KeyAuth SDK Loader)</span>
          <span>Ready to compile</span>
        </div>
        <pre id="sdk-code-pre" style="padding:20px 22px; color:#e2e8f0; font-family:var(--ap-mono); font-size:13px; line-height:1.65; overflow-x:auto; margin:0; max-height:420px;">${apEsc(sdkSnippets[apSdkCurrentLang] || sdkSnippets.cpp)}</pre>
      </div>
    </div>

    <!-- All SDK Download Packages Grid -->
    <div class="ap-card" style="margin-bottom:20px; padding:22px 26px; border-radius:18px;">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:16px;">
        <div>
          <h4 style="font-size:16px; font-weight:800; color:var(--ap-text); margin:0;">All SDK Language Packages</h4>
          <p style="font-size:12.5px; color:var(--ap-muted2); margin-top:2px; margin-bottom:0;">Pick and download individual language libraries or the complete bundle.</p>
        </div>
        <button class="ap-btn ap-btn-primary ap-btn-sm" style="padding:8px 16px; font-size:12.5px; font-weight:700;" onclick="apDownloadSdk('all')">
          📦 Download All-in-One Suite (.ZIP)
        </button>
      </div>
      <div style="display:grid; grid-template-columns:repeat(auto-fill, minmax(140px, 1fr)); gap:14px;">
        ${langs.map(l => {
          const id = l.id || l;
          const info = langInfo[id] || { icon: '📦', label: l.label || l, ext: 'zip' };
          return `
            <div class="ap-card" style="margin:0; text-align:center; padding:18px 12px; border-radius:14px; background:var(--ap-bg3); border:1px solid rgba(255,255,255,0.06); transition:all .2s; cursor:pointer;" onmouseover="this.style.borderColor='rgba(239,68,68,0.5)'; this.style.transform='translateY(-2px)';" onmouseout="this.style.borderColor='rgba(255,255,255,0.06)'; this.style.transform='none';">
              <div style="font-size:32px; margin-bottom:8px;">${info.icon}</div>
              <div style="font-size:13px; font-weight:700; color:var(--ap-text); margin-bottom:12px;">${info.label}</div>
              <button class="ap-btn ${id === 'all' ? 'ap-btn-primary' : 'ap-btn-secondary'} ap-btn-sm" style="width:100%; justify-content:center; padding:6px 0; font-size:12px; font-weight:700;" onclick="apDownloadSdk('${id}')">
                ⬇ Download
              </button>
            </div>
          `;
        }).join('')}
      </div>
    </div>

    <!-- Handshake & Endpoint Architecture Reference -->
    <div class="ap-card" style="margin:0; padding:22px 26px; border-radius:18px;">
      <h4 style="font-size:16px; font-weight:800; color:var(--ap-text); margin-bottom:6px;">Loader Protocol &amp; Handshake Specification</h4>
      <p style="font-size:13px; color:var(--ap-muted2); margin-bottom:14px;">
        Compatible with standard KeyAuth loaders and custom JSON clients. Hardware ID (HWID) auto-lock and heartbeat verification run automatically.
      </p>
      <div style="background:#06060c; border:1px solid rgba(255,255,255,0.08); border-radius:12px; padding:16px 20px; font-family:var(--ap-mono); font-size:12.5px; line-height:2; color:var(--ap-text);">
        <div><span style="color:#ef4444; font-weight:700;">KEYAUTH PROTOCOL URL:</span> <span style="color:#22c55e;">${serverUrl}/api/1.3/</span> <span style="color:#94a3b8; font-size:11.5px;">(or ${serverUrl}/)</span></div>
        <div><span style="color:#38bdf8; font-weight:700;">DIRECT REST LOGIN:</span> <span style="color:#22c55e;">${serverUrl}/api/sdk/user-login</span></div>
        <div style="margin-top:6px; color:var(--ap-muted2);">
          Application ID: <span style="color:#ff4d6d; font-weight:700;">${currentAppId}</span> | 
          Owner ID: <span style="color:#ef4444; font-weight:700;">${apEsc(ownerId)}</span> | 
          Secret Key: <span style="color:#94a3b8;">${appSecret ? appSecret.substring(0, 12) + '...' : '—'}</span>
        </div>
      </div>
    </div>
  `;
}
async function apDownloadAllSdks() {
  let appId = document.getElementById('ap-sdk-app')?.value;
  if (!appId || appId === '') {
    let activeApp = apAppsList.find(a => String(a.id) === String(apActiveAppId));
    if (!activeApp && apAppsList.length > 0) activeApp = apAppsList[0];
    appId = activeApp ? (activeApp.app_id || activeApp.id) : 'default';
  }
  apToast('Packing ELITE Master SDK Suite…', 'info');
  const url = `/api/auth-platform/sdk/all/${appId}`;
  const filename = `ELITE_All_SDKs_${appId}.zip`;
  
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  setTimeout(() => apToast('ELITE All-in-One Master SDK downloaded!', 'success'), 700);
}

async function apDownloadSdk(langId) {
  let appId = document.getElementById('ap-sdk-app')?.value;
  if (!appId || appId === '') {
    let activeApp = apAppsList.find(a => String(a.id) === String(apActiveAppId));
    if (!activeApp && apAppsList.length > 0) activeApp = apAppsList[0];
    appId = activeApp ? (activeApp.app_id || activeApp.id) : 'default';
  }
  apToast(`Generating ${langId} SDK…`,'info');
  const url = `/api/auth-platform/sdk/${appId}/${langId}`;
  const filename = `ELITE_${langId}_${appId}.zip`;
  
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  setTimeout(() => apToast(`${langId.toUpperCase()} SDK download started!`, 'success'), 600);
}

// ── Platform Users & Sub-Account Management (Owner Only) ─────────────────────
async function apPlatformUsers() {
  if (AP_USER?.role !== 'superadmin') {
    document.getElementById('ap-content').innerHTML = `<div class="ap-card"><div class="ap-card-body ap-empty">Only the <strong>Owner</strong> can access Account Management. Managers can manage normal Team Access accounts from the Team Access tab.</div></div>`;
    return;
  }
  const res = await apFetch('/platform-users');
  const users = res.data || [];
  
  // Calculate stats
  const totalUsers = users.length;
  const totalApps = users.reduce((acc, u) => acc + (u.app_count || 0), 0);
  const clientAccounts = users.filter(u => u.username !== 'Dhruv' && u.role !== 'superadmin');

  document.getElementById('ap-content').innerHTML = `
    <!-- Top Stats Row -->
    <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(200px, 1fr)); gap:16px; margin-bottom:20px;">
      <div class="ap-card" style="padding:16px 20px; border-left:4px solid var(--ap-purple);">
        <div style="font-size:11px; text-transform:uppercase; color:var(--ap-muted); font-weight:700; letter-spacing:0.5px;">Total Accounts</div>
        <div style="font-size:24px; font-weight:800; color:var(--ap-text); margin-top:4px;">${totalUsers}</div>
        <div style="font-size:11px; color:var(--ap-muted); margin-top:2px;">${clientAccounts.length} client sub-accounts</div>
      </div>
      <div class="ap-card" style="padding:16px 20px; border-left:4px solid var(--ap-blue);">
        <div style="font-size:11px; text-transform:uppercase; color:var(--ap-muted); font-weight:700; letter-spacing:0.5px;">Client Applications</div>
        <div style="font-size:24px; font-weight:800; color:var(--ap-text); margin-top:4px;">${totalApps}</div>
        <div style="font-size:11px; color:var(--ap-muted); margin-top:2px;">Completely isolated from Admin</div>
      </div>
      <div class="ap-card" style="padding:16px 20px; border-left:4px solid var(--ap-green);">
        <div style="font-size:11px; text-transform:uppercase; color:var(--ap-muted); font-weight:700; letter-spacing:0.5px;">Account Isolation</div>
        <div style="font-size:24px; font-weight:800; color:var(--ap-green); margin-top:4px;">Strict 100%</div>
        <div style="font-size:11px; color:var(--ap-muted); margin-top:2px;">Discord Bot restricted</div>
      </div>
    </div>

    <div class="ap-card">
      <div class="ap-card-hd">
        <div>
          <div class="ap-card-title" style="display:flex; align-items:center; gap:8px;">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18" style="color:var(--ap-purple);"><path d="M16 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="8.5" cy="7" r="4"/><line x1="20" y1="8" x2="20" y2="14"/><line x1="23" y1="11" x2="17" y2="11"/></svg>
            <span>Create Account &amp; Client Manager</span>
          </div>
          <div class="ap-card-sub">Create dedicated client accounts. All their applications, licenses, and users are strictly isolated and will never appear on your main dashboard.</div>
        </div>
        <button class="ap-btn ap-btn-primary ap-btn-sm" style="display:flex; align-items:center; gap:6px; box-shadow:0 0 15px rgba(239,68,68,0.3);" onclick="apOpenPUModal()">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="13" height="13"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
          + Create Account
        </button>
      </div>
      <div style="overflow-x:auto">
        <table class="ap-table">
          <thead>
            <tr>
              <th>Account / User</th>
              <th>Plan &amp; Role</th>
              <th>Isolated Apps</th>
              <th>Credits</th>
              <th>Password (Admin View)</th>
              <th style="text-align:right;">Actions</th>
            </tr>
          </thead>
          <tbody>
            ${users.length===0?`<tr><td colspan="6" class="ap-empty">No accounts found. Click "+ Create Account" to add one.</td></tr>`:
            users.map(u => {
              const isRoot = u.role === 'superadmin' || u.username === 'Dhruv';
              const pw = u.plain_password || '';
              return `<tr>
                <td>
                  <div style="display:flex; align-items:center; gap:10px;">
                    <div style="width:32px; height:32px; border-radius:8px; background:var(--ap-bg3); border:1px solid var(--ap-border); display:flex; align-items:center; justify-content:center; font-weight:700; color:var(--ap-text); font-size:12px;">
                      ${(u.username[0] || '?').toUpperCase()}
                    </div>
                    <div>
                      <strong style="font-size:13px; color:var(--ap-text);">${apEsc(u.username)}</strong>
                      ${u.display_name && u.display_name !== u.username ? `<span style="font-size:11px; color:var(--ap-muted); margin-left:6px;">(${apEsc(u.display_name)})</span>` : ''}
                      <div style="font-size:11px; color:var(--ap-muted); margin-top:2px;">${apEsc(u.email || 'No email attached')}</div>
                    </div>
                  </div>
                </td>
                <td>
                  <div style="display:flex; flex-direction:column; gap:4px; align-items:flex-start;">
                    ${planBadge(u.plan || 'Free')}
                    ${u.subscription?.is_expired
                      ? `<span class="ap-badge ap-badge-red" style="font-size:10px;">EXPIRED · APPS PAUSED</span>`
                      : (u.subscription?.plan_expires_at
                          ? `<span style="font-size:10.5px;color:#4ade80;font-weight:600;">${u.subscription.days_remaining}d left (${apEsc(u.subscription.plan_expires_at.slice(0,10))})</span>`
                          : `<span style="font-size:10.5px;color:var(--ap-muted);">${isRoot ? 'Lifetime Root' : (u.subscription?.plan_key === 'free' ? 'Free Trial (1 App/10u)' : 'Lifetime')}</span>`)}
                    <span class="ap-badge ${u.subscription?.seller_api_active ? 'ap-badge-green' : 'ap-badge-gray'}" style="font-size:10px;">
                      Seller API: ${u.subscription?.seller_api_active ? 'ACTIVE' : 'LOCKED'}
                    </span>
                  </div>
                </td>
                <td>
                  <span class="ap-badge ap-badge-blue" style="font-size:11px; font-weight:700; padding:3px 8px;">
                    📁 ${u.app_count || 0} Apps
                  </span>
                  <div style="font-size:10px; color:var(--ap-muted); margin-top:3px;">${u.key_count || 0} Keys · ${u.user_count || 0} Users</div>
                </td>
                <td class="ap-mono" style="font-weight:700; color:var(--ap-text);">${u.credits}</td>
                <td>
                  <div style="display:inline-flex; align-items:center; gap:6px; background:var(--ap-bg3); border:1px solid var(--ap-border); border-radius:6px; padding:3px 8px;">
                    <span id="pw-txt-${u.id}" class="ap-mono" style="font-size:12px; letter-spacing:1px; min-width:80px;">••••••••</span>
                    <button class="ap-btn ap-btn-ghost ap-btn-xs" style="padding:2px 5px; height:auto; color:var(--ap-muted);" title="Show / Hide Password" onclick="apTogglePassword(${u.id}, '${apAttr(pw)}')">
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
                    </button>
                    <button class="ap-btn ap-btn-ghost ap-btn-xs" style="padding:2px 5px; height:auto; color:var(--ap-muted);" title="Copy Password" onclick="apCopyText('${apAttr(pw)}', 'Password copied!')">
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>
                    </button>
                  </div>
                </td>
                <td style="text-align:right;">
                  <div style="display:inline-flex; align-items:center; gap:6px;">
                    ${isRoot ? `
                      <span class="ap-badge ap-badge-red" style="font-size:11px; padding:4px 10px; font-weight:800; border:1px solid rgba(239,68,68,0.4);">🛡️ Protected Root</span>
                      <button class="ap-btn ap-btn-ghost ap-btn-sm" onclick="apOpenPUModal(${u.id},'${apAttr(u.username)}','${apAttr(u.email||'')}','${apAttr(u.role)}','${apAttr(u.plan||'Enterprise')}',${u.credits},'${apAttr(u.display_name||'')}','${apAttr(u.assigned_app_ids||'all')}')">Edit</button>
                    ` : `
                      <button class="ap-btn ap-btn-primary ap-btn-sm" style="background:linear-gradient(135deg,#ef233c,#c8102e); border:none; padding:4px 10px; font-size:11.5px; display:flex; align-items:center; gap:5px;" onclick="apImpersonateUser(${u.id}, '${apAttr(u.username)}')">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="12" height="12"><path d="M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4M10 17l5-5-5-5M15 12H3"/></svg>
                        Login as User
                      </button>
                      <button class="ap-btn ap-btn-ghost ap-btn-sm" onclick="apOpenPUModal(${u.id},'${apAttr(u.username)}','${apAttr(u.email||'')}','${apAttr(u.role)}','${apAttr(u.plan||'Free')}',${u.credits},'${apAttr(u.display_name||'')}','${apAttr(u.assigned_app_ids||'all')}',${u.subscription?.days_remaining || 0},${u.subscription?.seller_api_enabled ? 1 : 0},${u.subscription?.seller_api_days_remaining || 0})">Edit</button>
                      <button class="ap-btn ap-btn-danger ap-btn-sm" onclick="apDelPU(${u.id}, '${apAttr(u.username)}')">Delete</button>
                    `}
                  </div>
                </td>
              </tr>`;
            }).join('')}
          </tbody>
        </table>
      </div>
    </div>`;
  apEnsurePUModal();
}

function apTogglePassword(id, realPw) {
  const el = document.getElementById(`pw-txt-${id}`);
  if (!el) return;
  if (el.textContent === '••••••••') {
    el.textContent = realPw || '(No plain password stored)';
    el.style.color = '#22c55e';
    el.style.fontWeight = '700';
  } else {
    el.textContent = '••••••••';
    el.style.color = '';
    el.style.fontWeight = '';
  }
}

function apCopyText(text, msg) {
  if (!text) {
    apToast('No password available to copy', 'error');
    return;
  }
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).then(() => {
      apToast(msg || 'Copied to clipboard!', 'success');
    }).catch(() => {
      _fallbackCopy(text, msg);
    });
  } else {
    _fallbackCopy(text, msg);
  }
}

function _fallbackCopy(text, msg) {
  const t = document.createElement('textarea');
  t.value = text;
  document.body.appendChild(t);
  t.select();
  document.execCommand('copy');
  document.body.removeChild(t);
  apToast(msg || 'Copied to clipboard!', 'success');
}

async function apImpersonateUser(uid, username) {
  const ok = await apConfirm({
    title: `Login as ${username}`,
    message: `You are about to switch session to '${username}'. You will see their isolated dashboard and their applications. You can switch back to Owner at any time with 1 click.`,
    confirmText: 'Login to Account',
    cancelText: 'Cancel',
    type: 'primary'
  });
  if (!ok) return;

  try {
    const res = await apFetch(`/platform-users/${uid}/impersonate`, 'POST');
    if (res.success) {
      apToast(`Logged in as ${username}! Loading isolated dashboard...`, 'success');
      setTimeout(() => {
        window.location.href = '/dashboard';
      }, 400);
    } else {
      apToast(res.message || 'Login failed', 'error');
    }
  } catch (err) {
    apToast(err.message || 'Network error', 'error');
  }
}

function apEnsurePUModal() {
  if (document.getElementById('ap-pu-modal')) return;
  const roles = ['free_user', 'reseller', 'admin'].map(r => `<option value="${r}">${r}</option>`).join('');
  const m = document.createElement('div');
  m.className = 'ap-modal-overlay hidden'; m.id = 'ap-pu-modal';
  m.innerHTML = `<div class="ap-modal" style="max-width:540px;">
    <div class="ap-modal-hd">
      <h3 id="ap-pu-ttl" style="display:flex; align-items:center; gap:8px;">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18" style="color:var(--ap-purple);"><path d="M16 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="8.5" cy="7" r="4"/><line x1="20" y1="8" x2="20" y2="14"/><line x1="23" y1="11" x2="17" y2="11"/></svg>
        <span>Create Account</span>
      </h3>
      <button class="ap-modal-close" onclick="apCloseModal('ap-pu-modal')">×</button>
    </div>
    <div class="ap-modal-body">
      <p style="font-size:12px; color:var(--ap-muted); margin-bottom:14px;">
        This account gets their own isolated platform dashboard. Any applications they create will be isolated to them and will not show on your admin dashboard. (Discord Bot is restricted).
      </p>
      <input type="hidden" id="ap-pu-id"/>
      <div class="ap-form-row">
        <div class="ap-field">
          <label>Username *</label>
          <input id="ap-pu-user" placeholder="e.g. client_alex" autocomplete="off"/>
        </div>
        <div class="ap-field">
          <label>Password *</label>
          <input id="ap-pu-pass" placeholder="Enter account password" autocomplete="off"/>
          <p class="ap-hint" id="ap-pu-pass-hint">You will be able to see this password anytime.</p>
        </div>
      </div>
      <div class="ap-form-row">
        <div class="ap-field">
          <label>Display Name</label>
          <input id="ap-pu-display" placeholder="e.g. Alex Cheat Dev"/>
        </div>
        <div class="ap-field">
          <label>Email Address</label>
          <input id="ap-pu-email" type="email" placeholder="client@example.com"/>
        </div>
      </div>
      <div class="ap-form-row">
        <div class="ap-field">
          <label>Subscription Plan</label>
          <select id="ap-pu-plan" class="ap-select" onchange="const s=document.getElementById('ap-pu-seller-api'); if(s) s.checked=(this.value==='Seller');">
            <option value="Free">Free Trial (1 App, 10 Users/App, 10 Keys — Free)</option>
            <option value="Developer" selected>Developer Plan (10 Apps, 10,000 Users/App, File Mgmt — ₹150/30d · ₹1,000/1yr)</option>
            <option value="Seller">Seller Plan (Unlimited + Seller API + Discord/Telegram Bot + Webhooks — ₹399/30d · ₹1,500/1yr)</option>
          </select>
        </div>
        <div class="ap-field">
          <label>Plan Duration (Days, 0 = Lifetime)</label>
          <input id="ap-pu-plan-days" type="number" value="30" min="0" placeholder="30"/>
        </div>
      </div>
      <div class="ap-form-row">
        <div class="ap-field">
          <label style="display:flex;align-items:center;gap:8px;cursor:pointer;margin-top:6px;">
            <input type="checkbox" id="ap-pu-seller-api" checked style="accent-color:#ef233c;width:15px;height:15px;"/>
            <span>Enable Seller API Access</span>
          </label>
          <p class="ap-hint">Uncheck to restrict Seller API (/api/v1).</p>
        </div>
        <div class="ap-field">
          <label>Seller API Duration (Days, 0 = Match Plan)</label>
          <input id="ap-pu-seller-days" type="number" value="30" min="0" placeholder="30"/>
        </div>
      </div>
      <input type="hidden" id="ap-pu-credits" value="9999"/>
      <div class="ap-field" style="margin-top:14px; margin-bottom:14px;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
          <label style="font-weight:700; font-size:12.5px; color:#f1f5f9; margin:0;">Application Access (Tick to Assign)</label>
          <div style="display:flex; gap:6px;">
            <button type="button" class="ap-btn ap-btn-ghost ap-btn-xs" style="padding:2px 8px; font-size:11px; color:#ff4d6d; border:1px solid rgba(239,35,60,0.3); border-radius:4px;" onclick="apSelectAllPUApps(true)">Tick All</button>
            <button type="button" class="ap-btn ap-btn-ghost ap-btn-xs" style="padding:2px 8px; font-size:11px; color:var(--ap-muted); border:1px solid var(--ap-border); border-radius:4px;" onclick="apSelectAllPUApps(false)">Untick All</button>
          </div>
        </div>
        <div id="ap-pu-apps-list" style="max-height:160px; overflow-y:auto; background:#07070d; border:1px solid rgba(239,68,68,0.3); border-radius:8px; padding:8px 12px; display:flex; flex-direction:column; gap:6px;">
          <div style="color:var(--ap-muted); font-size:12px; padding:6px;">Loading applications...</div>
        </div>
        <p class="ap-hint" style="margin-top:5px; font-size:11px; color:var(--ap-muted2);">Select each application this user should be allowed to view and manage.</p>
      </div>
      <div class="ap-field" style="margin-bottom:12px;">
        <label>Account Role</label>
        <select id="ap-pu-role" class="ap-select" onchange="if(this.value==='superadmin'){const s=document.getElementById('ap-pu-seller-api'); if(s) s.checked=true; const p=document.getElementById('ap-pu-plan'); if(p) p.value='Seller'; const pd=document.getElementById('ap-pu-plan-days'); if(pd) pd.value=0;}">
          <option value="free_user">Free User</option>
          <option value="admin">Admin / Plan User</option>
          <option value="superadmin">Super Admin (Full Owner Access)</option>
        </select>
      </div>
      <button class="ap-btn ap-btn-primary" style="width:100%; justify-content:center; margin-top:8px; background:linear-gradient(135deg, #ef233c, #c8102e); border:none;" onclick="apSubmitPU()">
        Save &amp; Create Account
      </button>
    </div>
  </div>`;
  document.body.appendChild(m);
}

function apSelectAllPUApps(check) {
  document.querySelectorAll('.ap-pu-app-cb').forEach(cb => {
    cb.checked = check;
  });
}

async function apOpenPUModal(id, user, email, role, plan, credits, display_name, assigned_app_ids, plan_days, seller_api_enabled, seller_api_days) {
  apEnsurePUModal();
  document.getElementById('ap-pu-ttl').innerHTML = id ? 'Edit Account &amp; Subscription' : 'Create Account';
  document.getElementById('ap-pu-id').value = id || '';
  document.getElementById('ap-pu-user').value = user || '';
  document.getElementById('ap-pu-pass').value = '';
  document.getElementById('ap-pu-email').value = email || '';
  document.getElementById('ap-pu-display').value = display_name || '';
  if (role) document.getElementById('ap-pu-role').value = role;
  const normPlan = /seller|manager|enterprise/i.test(plan || '') ? 'Seller' : (/developer|premium|pro|paid/i.test(plan || '') ? 'Developer' : (plan ? 'Free' : 'Developer'));
  document.getElementById('ap-pu-plan').value = normPlan;
  const pdEl = document.getElementById('ap-pu-plan-days');
  if (pdEl) pdEl.value = (plan_days !== undefined && plan_days !== null) ? plan_days : (normPlan === 'Free' ? 0 : 30);
  const saEl = document.getElementById('ap-pu-seller-api');
  if (saEl) saEl.checked = (seller_api_enabled !== undefined) ? Boolean(seller_api_enabled) : (normPlan === 'Seller');
  const sdEl = document.getElementById('ap-pu-seller-days');
  if (sdEl) sdEl.value = (seller_api_days !== undefined && seller_api_days !== null) ? seller_api_days : (normPlan === 'Free' ? 0 : 30);
  document.getElementById('ap-pu-credits').value = credits !== undefined ? credits : 9999;
  
  const hint = document.getElementById('ap-pu-pass-hint');
  if (hint) {
    hint.textContent = id ? 'Leave blank to keep existing password' : 'You will be able to see this password anytime in admin.';
  }
  apOpenModal('ap-pu-modal');

  const appListEl = document.getElementById('ap-pu-apps-list');
  if (appListEl) {
    appListEl.innerHTML = '<div style="color:var(--ap-muted); font-size:12px; padding:6px;">Loading applications...</div>';
    let apps = apAppsList;
    if (!apps || !apps.length) {
      try {
        const res = await apFetch('/applications');
        apps = res?.data || res?.applications || [];
        apAppsList = apps;
      } catch (_) {
        apps = [];
      }
    }

    const assignedStr = String(assigned_app_ids || '').trim();
    const assignedSet = new Set(assignedStr ? assignedStr.split(',').map(x => x.trim()) : []);

    if (!apps.length) {
      appListEl.innerHTML = '<div style="font-size:12px; color:var(--ap-muted); padding:8px; text-align:center;">No applications found. Create an application first.</div>';
    } else {
      appListEl.innerHTML = apps.map(app => {
        const isChecked = assignedSet.has(String(app.id));
        return `
          <label style="display:flex; align-items:center; gap:9px; padding:6px 8px; border-radius:6px; cursor:pointer; font-size:12.5px; color:#f1f5f9; background:rgba(255,255,255,0.02); transition:background 0.15s;" onmouseover="this.style.background='rgba(239,68,68,0.1)'" onmouseout="this.style.background='rgba(255,255,255,0.02)'">
            <input type="checkbox" class="ap-pu-app-cb" value="${app.id}" ${isChecked ? 'checked' : ''} style="accent-color:#ef4444; width:15px; height:15px; cursor:pointer; flex-shrink:0;"/>
            <span style="font-weight:600; color:#ffffff;">${apEsc(app.name)}</span>
            <span style="font-size:11px; color:#ff4d6d; margin-left:4px;">(ID: ${app.id})</span>
            <span style="font-size:11px; color:var(--ap-muted); margin-left:auto;">v${apEsc(app.version || '1.0.0')}</span>
          </label>
        `;
      }).join('');
    }
  }
}

async function apSubmitPU() {
  const id = document.getElementById('ap-pu-id').value;
  const username = document.getElementById('ap-pu-user').value.trim();
  const password = document.getElementById('ap-pu-pass').value;
  const email = document.getElementById('ap-pu-email').value.trim() || null;
  const display_name = document.getElementById('ap-pu-display').value.trim();
  const role = document.getElementById('ap-pu-role').value || 'free_user';
  const plan = document.getElementById('ap-pu-plan').value || 'Premium';
  const plan_days = parseInt(document.getElementById('ap-pu-plan-days')?.value || '0', 10);
  const seller_api_enabled = Boolean(document.getElementById('ap-pu-seller-api')?.checked);
  const seller_api_days = parseInt(document.getElementById('ap-pu-seller-days')?.value || '0', 10);
  const credits = parseInt(document.getElementById('ap-pu-credits').value) || 0;
  
  if (!username) { apToast('Username is required', 'error'); return; }
  if (!id && !password) { apToast('Password is required when creating an account', 'error'); return; }

  const checked = Array.from(document.querySelectorAll('.ap-pu-app-cb:checked')).map(cb => cb.value.trim());
  const assigned_app_ids = checked.join(',');

  const body = { username, email, role, plan, plan_days, seller_api_enabled, seller_api_days, credits, display_name, assigned_app_ids };
  if (password) body.password = password;
  
  const res = id ? await apFetch(`/platform-users/${id}`, 'PUT', body) : await apFetch('/platform-users', 'POST', body);
  if (res.success) {
    apToast(id ? 'Account updated!' : 'Account created successfully!', 'success');
    apCloseModal('ap-pu-modal');
    await apPlatformUsers();
  } else {
    apToast(res.message || 'Operation failed', 'error');
  }
}

async function apDelPU(id, username) {
  if (AP_USER?.id === id) { apToast('You cannot delete your own active account!', 'error'); return; }
  const ok = await apConfirm({
    title: `Delete Account '${username}'`,
    message: `Are you sure you want to delete this account? All their isolated applications and data will be permanently removed.`,
    confirmText: 'Delete Account',
    cancelText: 'Cancel',
    type: 'danger'
  });
  if (!ok) return;
  const res = await apFetch(`/platform-users/${id}`, 'DELETE');
  if (res.success) {
    apToast('Account deleted successfully', 'success');
    await apPlatformUsers();
  } else {
    apToast(res.message || 'Delete failed', 'error');
  }
}

async function apBootstrap() {
  try {
    if (window.INITIAL_USER && typeof window.INITIAL_USER === 'object') {
      AP_USER = window.INITIAL_USER;
      window.AP_USER = AP_USER;
    } else {
      const res = await fetch('/api/auth/me');
      const data = await res.json().catch(() => ({}));
      if (!data.success) {
        // Fallback try legacy endpoint
        const res2 = await fetch('/api/auth-platform/me');
        const data2 = await res2.json().catch(() => ({}));
        if (!data2.success) {
          window.location.href = '/login';
          return;
        }
        AP_USER = data2.user;
        window.AP_USER = AP_USER;
      } else {
        AP_USER = data.user;
        window.AP_USER = AP_USER;
      }
    }

    if (window.INITIAL_APPS && Array.isArray(window.INITIAL_APPS)) {
      apAppsList = window.INITIAL_APPS;
    }

    // Fill user chip
    const avatar = document.getElementById('ap-avatar');
    const name   = document.getElementById('ap-user-name');
    const role   = document.getElementById('ap-user-role');
    if (avatar) avatar.textContent = (AP_USER?.username?.[0] || '?').toUpperCase();
    if (name)   name.textContent   = AP_USER?.display_name || AP_USER?.username || 'User';
    if (role)   role.textContent   = (AP_USER?.role || 'user').toUpperCase();
    
    const creditsEl = document.getElementById('ap-credits-val');
    if (creditsEl) creditsEl.textContent = AP_USER?.credits ?? 0;

    // Fill topbar profile avatar & menu
    const topbarAvatar = document.getElementById('ap-topbar-avatar');
    if (topbarAvatar) topbarAvatar.textContent = (AP_USER?.username?.[0] || '?').toUpperCase();
    const menuUsername = document.getElementById('ap-menu-username');
    if (menuUsername) menuUsername.textContent = AP_USER?.display_name || AP_USER?.username || 'User';

    // Configure sidebar items based on role & active subscription
    if (AP_USER?.role === 'superadmin') {
      document.getElementById('ap-nav-create-account')?.style.removeProperty('display');
      document.getElementById('ap-nav-pUsers')?.style.removeProperty('display');
      document.getElementById('ap-nav-discord-bot')?.style.removeProperty('display');
      document.getElementById('ap-nav-telegram-bot')?.style.removeProperty('display');
      document.getElementById('ap-nav-ticket-history')?.style.removeProperty('display');
      document.getElementById('ap-nav-anti-crack')?.style.removeProperty('display');
      document.getElementById('ap-nav-owner-controls')?.style.removeProperty('display');
      document.getElementById('ap-nav-promo-claims')?.style.removeProperty('display');
      if (typeof window.apSyncMaintenanceBanner === 'function') {
        window.apSyncMaintenanceBanner();
      }
    } else {
      document.getElementById('ap-nav-create-account')?.style.setProperty('display', 'none', 'important');
      document.getElementById('ap-nav-pUsers')?.style.setProperty('display', 'none', 'important');
      document.getElementById('ap-nav-ticket-history')?.style.setProperty('display', 'none', 'important');
      document.getElementById('ap-nav-anti-crack')?.style.setProperty('display', 'none', 'important');
      document.getElementById('ap-nav-owner-controls')?.style.setProperty('display', 'none', 'important');
      document.getElementById('ap-nav-promo-claims')?.style.setProperty('display', 'none', 'important');
      document.getElementById('ap-nav-discord-bot')?.style.removeProperty('display');
      if (AP_USER?.subscription?.telegram_bot_active) {
        document.getElementById('ap-nav-telegram-bot')?.style.removeProperty('display');
      } else {
        document.getElementById('ap-nav-telegram-bot')?.style.setProperty('display', 'none', 'important');
      }
    }

    // Render live sidebar ticket channels (# Ticket #1, #2...) immediately at 0ms
    if (typeof window.apRenderSidebarTickets === 'function') {
      window.apRenderSidebarTickets(window.INITIAL_TICKETS || []);
    }

    // Populate active app selector list instantly when server-rendered INITIAL_APPS is present
    if (Array.isArray(window.INITIAL_APPS)) {
      apPopulateAppSelectorDropdownOnly();
    } else {
      await apPopulateAppSelector();
    }

    // Restore navigation / app workspace state on page reload / refresh
    let restored = false;
    const path = window.location.pathname || '';
    const hash = window.location.hash || '';

    // 1. Check if an application workspace was open (/dashboard/app/:appId/:tab, #/app/:appId/:tab or sessionStorage)
    const appMatch = path.match(/\/dashboard\/app\/(\d+)(?:\/([a-zA-Z0-9_-]+))?/) || hash.match(/^#\/app\/(\d+)(?:\/([a-zA-Z0-9_-]+))?/);
    const savedAppId = appMatch ? appMatch[1] : (sessionStorage.getItem('ap-current-view') === 'app' ? sessionStorage.getItem('ap-active-app-id') : null);
    const savedAppTab = appMatch ? (appMatch[2] || 'overview') : (sessionStorage.getItem('ap-active-app-tab') || 'overview');

    if (savedAppId) {
      const foundApp = (apAppsList || []).find(a => String(a.id) === String(savedAppId));
      if (foundApp) {
        await apOpenApp(savedAppId, savedAppTab);
        restored = true;
      }
    }

    if (!restored) {
      if (AP_USER?.is_team_member && AP_USER?.assigned_app_id) {
        document.getElementById('ap-sb-main-nav')?.style.setProperty('display', 'none');
        await apOpenApp(AP_USER.assigned_app_id);
      } else {
        const pathMatch = path.match(/\/dashboard\/([a-zA-Z0-9_-]+)/);
        const hashMatch = hash.match(/^#\/([a-zA-Z0-9_-]+)/);
        const pageFromUrl = (pathMatch && pathMatch[1] !== 'app') ? pathMatch[1] : (hashMatch ? hashMatch[1] : null);
        const savedPage = pageFromUrl || (sessionStorage.getItem('ap-current-page') || 'applications');
        const validPages = ['applications', 'files', 'dashboard', 'credentials', 'keys', 'webhooks', 'apikeys', 'examples', 'sdk', 'ap-integration', 'create-account', 'platform-users', 'settings', 'team', 'discord-bot', 'telegram-bot', 'variables', 'security-rules', 'anti-crack', 'owner-controls', 'promo-claims', 'plans', 'tickets', 'ticket-history'];
        const targetPage = validPages.includes(savedPage) ? savedPage : 'applications';

        const navItem = document.querySelector(`.ap-nav-item[data-page="${targetPage}"]`);
        apNav(targetPage, navItem);
      }
    }
  } catch (err) {
    console.error('Bootstrap error:', err);
    const content = document.getElementById('ap-content');
    if (content) {
      content.innerHTML = `<div class="ap-card" style="padding:24px; text-align:center;"><p style="color:var(--ap-red);">Error loading dashboard: ${apEsc(err.message)}</p><button class="ap-btn ap-btn-primary" onclick="apNav('dashboard')" style="margin-top:12px;">Retry Loading</button></div>`;
    }
  }
}

function apHandleRouteNavigation() {
  const path = window.location.pathname || '';
  const hash = window.location.hash || '';
  const appMatch = path.match(/\/dashboard\/app\/(\d+)(?:\/([a-zA-Z0-9_-]+))?/) || hash.match(/^#\/app\/(\d+)(?:\/([a-zA-Z0-9_-]+))?/);
  if (appMatch) {
    const targetAppId = appMatch[1];
    const targetTab = appMatch[2] || 'overview';
    if (!apActiveApp || String(apActiveApp.id) !== String(targetAppId)) {
      apOpenApp(targetAppId, targetTab);
    } else if (apActiveAppTab !== targetTab) {
      apSwitchAppTab(targetTab);
    }
  } else {
    const pathMatch = path.match(/\/dashboard\/([a-zA-Z0-9_-]+)/);
    const hashMatch = hash.match(/^#\/([a-zA-Z0-9_-]+)/);
    const targetPage = (pathMatch && pathMatch[1] !== 'app') ? pathMatch[1] : (hashMatch ? hashMatch[1] : 'applications');
    const validPages = ['applications', 'files', 'dashboard', 'credentials', 'keys', 'webhooks', 'apikeys', 'examples', 'sdk', 'ap-integration', 'create-account', 'platform-users', 'settings', 'team', 'discord-bot', 'telegram-bot', 'variables', 'security-rules', 'anti-crack', 'owner-controls', 'promo-claims', 'plans', 'tickets', 'ticket-history'];
    const resolvedPage = validPages.includes(targetPage) ? targetPage : 'applications';
    if (apActiveApp) {
      document.getElementById('ap-sb-app-workspace')?.style.setProperty('display', 'none');
      apActiveApp = null;
      apActiveAppId = null;
    }
    const navItem = document.querySelector(`.ap-nav-item[data-page="${resolvedPage}"]`);
    apNav(resolvedPage, navItem);
  }
}

window.addEventListener('popstate', apHandleRouteNavigation);
window.addEventListener('hashchange', apHandleRouteNavigation);

if (document.readyState === 'complete') {
  apBootstrap();
} else {
  document.addEventListener('DOMContentLoaded', apBootstrap, { once: true });
}

// ── Integration / Syndex.cs ────────────────────────────────────────────────

function apIntegration() {
  const baseUrl = apGetServerUrl();
  let activeApp = apAppsList.find(a => String(a.id) === String(apActiveAppId));
  if (!activeApp && apAppsList.length > 0) activeApp = apAppsList[0];

  if (!activeApp) {
    document.getElementById('ap-content').innerHTML = `
      <div class="ap-card">
        <div class="ap-card-body ap-empty">
          Please create or select an <strong>Application</strong> from the sidebar to view integration code and download SDKs.
        </div>
      </div>`;
    return;
  }

  const appName = activeApp.name || "YourAppName";
  const appVer = activeApp.version || "1.0.0";
  const appSecret = activeApp.secret || "";
  const appId = activeApp.app_id;
  const ownerId = AP_USER?.owner_id || "YOUR_OWNER_ID";

  // Tab configurations
  const tabs = {
    csharp: { label: '🟦 C#', title: 'Elite.cs — C# SDK', sub: 'Add authorization to your C# application with Windows HWID & Heartbeat.' },
    cpp:    { label: '⚙️ C++', title: 'elite.h / elite.cpp — C++ SDK', sub: 'Native C++ SDK with libcurl integration.' },
    python: { label: '🐍 Python', title: 'elite.py — Python SDK', sub: 'Python SDK package with request-based wrapper.' },
    java:   { label: '☕ Java', title: 'Elite.java — Java SDK', sub: 'Java SDK utilizing built-in HttpClient.' },
    lua:    { label: '🌙 Lua', title: 'elite.lua — Lua SDK', sub: 'Lua SDK compatible with Luasec/HTTP wrappers.' }
  };

  const activeTab = tabs[apActiveIntegrationTab] || tabs.csharp;

  // Generate code block based on active tab
  let codeSnippet = "";
  if (apActiveIntegrationTab === 'csharp') {
    codeSnippet = `using Elite;
using Elite.Auth;
using System;
using System.Windows.Forms;

namespace Elite_App
{
    public partial class Form1 : Form
    {
        // 1. Initialize ELITE Client
        public static api ExApp = new api(
            name: "${appName}",
            ownerid: "${ownerId}",
            version: "${appVer}",
            secret: "${appSecret}"
        );

        public Form1()
        {
            InitializeComponent();
            ExApp.init(); // Initialize the SDK on load
        }

        // 2. Login Button Click
        private void loginButton_Click(object sender, EventArgs e)
        {
            ExApp.login(User.Text, Pass.Text);
            if (ExApp.response.success)
            {
                Form2 form = new Form2();
                form.Show();
                this.Hide();
            }
            else
            {
                labelStatus.Text = ExApp.response.message;
            }
        }

        // 3. Register Button Click
        private void registerButton_Click(object sender, EventArgs e)
        {
            ExApp.register(User.Text, Pass.Text, LicenseKey.Text);
            if (ExApp.response.success)
            {
                MessageBox.Show("Registered successfully! Welcome to ELITE.");
            }
            else
            {
                labelStatus.Text = ExApp.response.message;
            }
        }
    }
}`;
  } else if (apActiveIntegrationTab === 'cpp') {
    codeSnippet = `#include "elite.h"
#include <iostream>

// 1. Initialize ELITE Client
elite::auth::api app(
    "${appName}",
    "${ownerId}",
    "${appVer}",
    "http://127.0.0.1:9224"
);

int main() {
    app.init();

    // 2. Login
    app.login("username", "password");
    if (app.response.success) {
        std::cout << "Welcome to ELITE, " << app.user_data.username << "!\\n";
    } else {
        std::cout << "Error: " << app.response.message << "\\n";
    }

    // 3. Register with license key
    // app.register_user("username", "password", "license_key");

    return 0;
}`;
  } else if (apActiveIntegrationTab === 'python') {
    codeSnippet = `from elite import api

# 1. Initialize ELITE Client
app = api(
    name="${appName}",
    ownerid="${ownerId}",
    version="${appVer}"
)
app.init()

# 2. Login
app.login("username", "password")
if app.response.success:
    print(f"Welcome to ELITE, {app.user_data.username}!")
else:
    print(f"Login failed: {app.response.message}")

# 3. Register with license key
# app.register("username", "password", "license_key")`;
  } else if (apActiveIntegrationTab === 'java') {
    codeSnippet = `import elite.auth.api;

public class Main {
    public static void main(String[] args) {
        // 1. Initialize
        api app = new api(
            "${appName}",
            "${ownerId}",
            "${appVer}"
        );
        app.init();

        // 2. Login
        app.login("username", "password");
        if (app.response.success) {
            System.out.println("Welcome to ELITE, " + app.user_data.username + "!");
        } else {
            System.out.println("Login failed: " + app.response.message);
        }
    }
}`;
  } else if (apActiveIntegrationTab === 'lua') {
    codeSnippet = `local Elite = require("elite")

-- 1. Initialize
local app = Elite.new()
app.name = "${appName}"
app.ownerid = "${ownerId}"
app.version = "${appVer}"
app:init()

-- 2. Login
app:login("username", "password")
if app.response.success then
    print("Welcome to ELITE, " .. app.user_data.username)
else
    print("Login failed: " .. app.response.message)
end`;
  }

  // Generate Download Button based on active tab
  let downloadBtnHtml = "";
  if (apActiveIntegrationTab === 'csharp') {
    downloadBtnHtml = `
      <button class="ap-btn ap-btn-primary ap-btn-sm" onclick="apDownloadIntegrationFile('csharp', 'Elite.cs')">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="13" height="13"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
        Download Elite.cs
      </button>`;
  } else if (apActiveIntegrationTab === 'cpp') {
    downloadBtnHtml = `
      <button class="ap-btn ap-btn-primary ap-btn-sm" onclick="apDownloadIntegrationZip('cpp')">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="13" height="13"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
        Download C++ SDK (ZIP)
      </button>`;
  } else if (apActiveIntegrationTab === 'python') {
    downloadBtnHtml = `
      <button class="ap-btn ap-btn-primary ap-btn-sm" onclick="apDownloadIntegrationFile('python', 'elite.py')">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="13" height="13"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
        Download elite.py
      </button>`;
  } else if (apActiveIntegrationTab === 'java') {
    downloadBtnHtml = `
      <button class="ap-btn ap-btn-primary ap-btn-sm" onclick="apDownloadIntegrationFile('java', 'Elite.java')">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="13" height="13"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
        Download Elite.java
      </button>`;
  } else if (apActiveIntegrationTab === 'lua') {
    downloadBtnHtml = `
      <button class="ap-btn ap-btn-primary ap-btn-sm" onclick="apDownloadIntegrationFile('lua', 'elite.lua')">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="13" height="13"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
        Download elite.lua
      </button>`;
  }

  // Generate tab switcher HTML
  const tabSwitcherHtml = Object.keys(tabs).map(key => {
    const isSelected = key === apActiveIntegrationTab;
    return `
      <button class="ap-btn ${isSelected ? 'ap-btn-primary' : 'ap-btn-ghost'} ap-btn-sm" style="margin-right:6px" onclick="apSetActiveIntegrationTab('${key}')">
        ${tabs[key].label}
      </button>
    `;
  }).join('');

  document.getElementById('ap-content').innerHTML = `
    <!-- Multi-Language Tab Bar -->
    <div style="margin-bottom:14px;background:var(--bg2);border:1px solid var(--border);border-radius:8px;padding:8px 12px;display:flex;align-items:center">
      <span style="font-size:11px;font-weight:700;color:var(--text2);margin-right:14px;letter-spacing:.8px;text-transform:uppercase">Language:</span>
      <div style="display:flex;flex-wrap:wrap">${tabSwitcherHtml}</div>
    </div>

    <div class="ap-card" style="margin-bottom:18px">
      <div class="ap-card-hd">
        <div>
          <div class="ap-card-title">${activeTab.title}</div>
          <div class="ap-card-sub">${activeTab.sub}</div>
        </div>
        ${downloadBtnHtml}
      </div>
      <div class="ap-card-body" style="padding:0">

        <!-- Info bar -->
        <div style="background:var(--bg3);border-bottom:1px solid var(--border);padding:10px 18px;font-size:11px;color:var(--text2);display:flex;gap:24px;flex-wrap:wrap">
          <span>📦 Integration Target: <code style="color:var(--text);background:var(--bg4);padding:1px 6px;border-radius:4px">${apEsc(tabs[apActiveIntegrationTab].label)}</code></span>
          <span>🔗 Server URL: <code style="color:var(--red);background:var(--bg4);padding:1px 6px;border-radius:4px">${apEsc(baseUrl)}/</code></span>
          <span>✅ Selected App: <code style="color:var(--green);background:var(--bg4);padding:1px 6px;border-radius:4px">${apEsc(appName)}</code></span>
          <span>🆔 Owner ID: <code style="color:var(--red);background:var(--bg4);padding:1px 6px;border-radius:4px;font-family:var(--ap-mono)">${apEsc(ownerId)}</code></span>
        </div>

        <!-- Quick start -->
        <div style="padding:18px 20px;border-bottom:1px solid var(--border)">
          <div style="font-size:11px;font-weight:700;color:var(--text2);margin-bottom:10px;letter-spacing:.8px;text-transform:uppercase">Integration Template</div>
          <pre style="background:var(--bg);border:1px solid var(--border);border-radius:8px;padding:16px;font-size:12px;line-height:1.8;color:#abb2bf;overflow-x:auto;font-family:var(--ap-mono)">${apEsc(codeSnippet)}</pre>
        </div>

        <!-- Methods -->
        <div style="padding:18px 20px">
          <div style="font-size:11px;font-weight:700;color:var(--text2);margin-bottom:12px;letter-spacing:.8px;text-transform:uppercase">Methods</div>
          <div style="overflow-x:auto">
          <table class="ap-table">
            <thead><tr><th>Method</th><th>Parameters</th><th>Description</th></tr></thead>
            <tbody>
              <tr><td><code style="color:var(--red);font-family:var(--ap-mono)">init()</code></td><td style="color:var(--text3)">—</td><td>Initialize app session. Must call before anything else.</td></tr>
              <tr><td><code style="color:var(--red);font-family:var(--ap-mono)">login(user, pass)</code></td><td style="color:var(--text3)">username, password</td><td>Authenticate user. HWID is auto-detected.</td></tr>
              <tr><td><code style="color:var(--red);font-family:var(--ap-mono)">register(user, pass, key)</code></td><td style="color:var(--text3)">username, password, license key</td><td>Register new user with license key.</td></tr>
              <tr><td><code style="color:var(--red);font-family:var(--ap-mono)">logout()</code></td><td style="color:var(--text3)">—</td><td>End the current session.</td></tr>
            </tbody>
          </table>
          </div>
        </div>
      </div>
    </div>

    <!-- REST API -->
    <div class="ap-card">
      <div class="ap-card-hd">
        <div class="ap-card-title">REST API — POST /</div>
        <span class="ap-badge ap-badge-green">application/x-www-form-urlencoded</span>
      </div>
      <div class="ap-card-body">
        <p style="font-size:12px;color:var(--text3);margin-bottom:14px">
          Send form-encoded POST to <code style="background:var(--bg3);padding:2px 7px;border-radius:4px;color:var(--red)">${apEsc(baseUrl)}/</code>
        </p>
        <div style="overflow-x:auto">
        <table class="ap-table">
          <thead><tr><th>type=</th><th>Required fields</th><th>Description</th></tr></thead>
          <tbody>
            <tr><td><span class="ap-badge ap-badge-gold">init</span></td><td style="font-family:var(--ap-mono);font-size:11px">name, ownerid, ver</td><td>Start session. Returns sessionid + appinfo.</td></tr>
            <tr><td><span class="ap-badge ap-badge-blue">login</span></td><td style="font-family:var(--ap-mono);font-size:11px">name, ownerid, username, pass, hwid</td><td>Auth user. Returns user info + subscription.</td></tr>
            <tr><td><span class="ap-badge ap-badge-green">register</span></td><td style="font-family:var(--ap-mono);font-size:11px">name, ownerid, username, pass, key, hwid</td><td>Register with license key.</td></tr>
            <tr><td><span class="ap-badge ap-badge-gray">forgot</span></td><td style="font-family:var(--ap-mono);font-size:11px">name, ownerid, username, email</td><td>Forgot password.</td></tr>
            <tr><td><span class="ap-badge ap-badge-gray">logout</span></td><td style="font-family:var(--ap-mono);font-size:11px">name, ownerid, sessionid</td><td>End session.</td></tr>
          </tbody>
        </table>
        </div>
      </div>
    </div>
  `;
}

function apSetActiveIntegrationTab(tab) {
  apActiveIntegrationTab = tab;
  apIntegration();
}

function apDownloadIntegrationFile(language, filename, customName) {
  let activeApp = apAppsList.find(a => String(a.id) === String(apActiveAppId));
  if (!activeApp && apAppsList.length > 0) activeApp = apAppsList[0];
  const appId = activeApp ? (activeApp.app_id || activeApp.id) : 'default';
  
  apToast(`Downloading ${customName || filename}…`, 'info');
  const a = document.createElement('a');
  a.href = `/api/auth-platform/sdk/file/${appId}/${language}/${filename}`;
  a.download = customName || filename;
  document.body.appendChild(a); a.click(); document.body.removeChild(a);
  apToast(`${customName || filename} downloaded!`, 'success');
}

function apDownloadIntegrationZip(language) {
  let activeApp = apAppsList.find(a => String(a.id) === String(apActiveAppId));
  if (!activeApp && apAppsList.length > 0) activeApp = apAppsList[0];
  const appId = activeApp ? (activeApp.app_id || activeApp.id) : 'default';
  
  apToast(`Generating ${language} SDK package…`, 'info');
  const a = document.createElement('a');
  a.href = `/api/auth-platform/sdk/${appId}/${language}`;
  a.download = `syndex-auth-sdk-${language}-${appId}.zip`;
  document.body.appendChild(a); a.click(); document.body.removeChild(a);
  apToast(`${language.toUpperCase()} SDK downloaded!`, 'success');
}

// ── Theme Switcher Logic ──────────────────────────────────────────────────────
// Fixed obsidian glass + crimson theme
function apApplyTheme(theme) {
  document.documentElement.className = 'theme-crimson';
  localStorage.setItem('ap-theme', 'crimson');
}

function apCycleTheme() {
  apApplyTheme('crimson');
}

// Auto-run theme application at startup
(function() {
  localStorage.setItem('ap-theme', 'crimson');
  document.documentElement.className = 'theme-crimson';
})();

// ── Settings View Rendering ──────────────────────────────────────────────────
function apSettings() {
  const currentTheme = localStorage.getItem('ap-theme') || 'wispbyte';
  document.getElementById('ap-content').innerHTML = `
    <div class="settings-container">
      <!-- Profile Card -->
      <div class="ap-card">
        <div class="ap-card-hd">
          <div>
            <div class="ap-card-title">Developer Settings</div>
            <div class="ap-card-sub">Manage your profile details and developer credentials</div>
          </div>
        </div>
        <div class="ap-card-body">
          <div id="settings-error" class="apl-error hidden"></div>
          <form id="settings-form" onsubmit="apSaveSettings(event)">
            <div class="ap-field">
              <label>Username</label>
              <input type="text" value="${apEsc(AP_USER?.username)}" disabled style="opacity:0.6; cursor:not-allowed;"/>
              <p class="ap-hint">Username cannot be changed.</p>
            </div>
            
            <div class="ap-form-row">
              <div class="ap-field">
                <label>Display Name</label>
                <input type="text" id="set-display-name" value="${apEsc(AP_USER?.display_name || AP_USER?.username)}" required minlength="3"/>
              </div>
              <div class="ap-field">
                <label>Email Address</label>
                <input type="email" id="set-email" value="${apEsc(AP_USER?.email || '')}" placeholder="developer@example.com"/>
              </div>
            </div>

            <div class="ap-field">
              <label>Update Password</label>
              <input type="password" id="set-password" placeholder="Leave empty to keep current password" minlength="4"/>
            </div>

            <button type="submit" class="ap-btn ap-btn-primary" style="margin-top:8px;">Save Settings</button>
          </form>
        </div>
      </div>

      <!-- Optional 2FA Card (Google / PC Authenticator TOTP) -->
      <div class="ap-card" style="margin-top:18px; border:1px solid rgba(56,189,248,0.25);">
        <div class="ap-card-hd">
          <div>
            <div class="ap-card-title">Two-Factor Authentication (2FA — Optional)</div>
            <div class="ap-card-sub">Protect your account with Google Authenticator or any PC TOTP app (WinAuth, Bitwarden, KeePassXC, 1Password). Completely optional — enable only if you want it.</div>
          </div>
          <span id="ap-2fa-badge" class="ap-badge ap-badge-gray">Checking...</span>
        </div>
        <div class="ap-card-body" id="ap-2fa-body">
          <div style="color:#94a3b8; font-size:13px;">Loading 2FA status...</div>
        </div>
      </div>
    </div>
  `;
  apLoad2faCard();
}

async function apLoad2faCard() {
  const body = document.getElementById('ap-2fa-body');
  const badge = document.getElementById('ap-2fa-badge');
  if (!body || !badge) return;
  const res = await apFetch('/2fa/status');
  if (!res || !res.success) {
    body.innerHTML = `<div style="color:#fca5a5;font-size:13px;">Could not load 2FA status.</div>`;
    return;
  }
  if (!res.supported) {
    badge.className = 'ap-badge ap-badge-gray';
    badge.textContent = 'MAIN ACCOUNT ONLY';
    body.innerHTML = `<div style="color:#94a3b8;font-size:13px;">2FA is managed on the primary developer account.</div>`;
    return;
  }
  if (res.totp_enabled) {
    badge.className = 'ap-badge ap-badge-green';
    badge.textContent = 'ENABLED';
    body.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;margin-bottom:14px;">
        <div style="font-size:13px;color:#cbd5e1;">
          Authenticator 2FA is <strong style="color:#4ade80;">ACTIVE</strong> on your account. Backup codes remaining: <strong>${Number(res.backup_remaining || 0)}</strong>
        </div>
      </div>
      <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center;">
        <input id="ap-2fa-disable-cred" type="password" class="ap-input" style="max-width:260px;" placeholder="Enter 6-digit code or password"/>
        <button type="button" class="ap-btn ap-btn-sm" style="background:rgba(239,68,68,0.16);border:1px solid rgba(239,68,68,0.4);color:#fca5a5;" onclick="apDisable2fa()">Disable 2FA</button>
      </div>
    `;
  } else {
    badge.className = 'ap-badge ap-badge-gray';
    badge.textContent = 'OFF (OPTIONAL)';
    body.innerHTML = `
      <p style="font-size:13px;color:#94a3b8;margin:0 0 14px;">2FA is currently off. You can log in directly with your password/Google, or click below to link an Authenticator app on your phone or PC.</p>
      <button type="button" class="ap-btn ap-btn-primary ap-btn-sm" onclick="apStart2faSetup()">Enable Google / PC 2FA</button>
      <div id="ap-2fa-setup-area" style="margin-top:16px;"></div>
    `;
  }
}

async function apStart2faSetup() {
  const area = document.getElementById('ap-2fa-setup-area');
  if (!area) return;
  area.innerHTML = `<div style="color:#94a3b8;font-size:13px;">Generating secure TOTP secret...</div>`;
  const res = await apFetch('/2fa/setup', 'POST', {});
  if (!res || !res.success) {
    area.innerHTML = `<div style="color:#fca5a5;font-size:13px;">${apEsc((res && res.message) || 'Setup failed')}</div>`;
    return;
  }
  window.__ap2faSetupToken = res.setup_token || '';
  area.innerHTML = `
    <div style="display:flex;gap:18px;flex-wrap:wrap;align-items:flex-start;padding:16px;border-radius:12px;background:rgba(15,23,42,0.65);border:1px solid rgba(255,255,255,0.1);">
      <div style="background:#fff;padding:8px;border-radius:10px;line-height:0;">
        <img src="${apAttr(res.qr_data_uri)}" width="150" height="150" alt="2FA QR Code" style="display:block;"/>
      </div>
      <div style="flex:1;min-width:240px;">
        <div style="font-size:13px;font-weight:700;color:#fff;margin-bottom:6px;">Step 1: Scan QR or Copy Manual Key (Phone or PC)</div>
        <div style="font-size:12px;color:#94a3b8;margin-bottom:8px;">Scan with Google Authenticator, or paste this Base32 secret into PC apps (WinAuth / Bitwarden / KeePassXC):</div>
        <div style="display:flex;gap:8px;align-items:center;margin-bottom:12px;flex-wrap:wrap;">
          <code style="padding:7px 10px;border-radius:8px;background:#09090f;border:1px solid rgba(255,255,255,0.14);color:#7dd3fc;font-size:12.5px;letter-spacing:1px;">${apEsc(res.secret)}</code>
          <button type="button" class="ap-btn ap-btn-sm ap-btn-secondary" onclick="navigator.clipboard.writeText('${apAttr(res.secret)}');apToast('2FA key copied!','success')">Copy Key</button>
        </div>
        <div style="font-size:13px;font-weight:700;color:#fff;margin-bottom:6px;">Step 2: Enter 6-digit code to activate</div>
        <div style="display:flex;gap:10px;flex-wrap:wrap;">
          <input id="ap-2fa-verify-code" class="ap-input" style="max-width:170px;letter-spacing:2px;font-family:monospace;" placeholder="123456" maxlength="10"/>
          <button type="button" class="ap-btn ap-btn-primary ap-btn-sm" onclick="apConfirm2faEnable()">Verify &amp; Activate 2FA</button>
        </div>
      </div>
    </div>
  `;
}

async function apConfirm2faEnable() {
  const code = (document.getElementById('ap-2fa-verify-code')?.value || '').trim();
  const setup_token = window.__ap2faSetupToken || '';
  if (!code) { apToast('Enter the 6-digit code from your app', 'error'); return; }
  const res = await apFetch('/2fa/enable', 'POST', { setup_token, code });
  if (!res || !res.success) {
    apToast((res && res.message) || 'Invalid 6-digit code', 'error');
    return;
  }
  apToast('2FA Enabled!', 'success');
  const codes = Array.isArray(res.backup_codes) ? res.backup_codes : [];
  await apLoad2faCard();
  if (codes.length) {
    const body = document.getElementById('ap-2fa-body');
    if (body) {
      const box = document.createElement('div');
      box.style.cssText = 'margin-top:14px;padding:14px;border-radius:10px;background:rgba(34,197,94,0.1);border:1px solid rgba(34,197,94,0.35);';
      box.innerHTML = `
        <div style="font-size:13px;font-weight:800;color:#4ade80;margin-bottom:6px;">Save Your One-Time Backup Recovery Codes</div>
        <div style="font-size:12px;color:#cbd5e1;margin-bottom:8px;">Keep these safe in case you lose your phone or PC authenticator:</div>
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(110px,1fr));gap:6px;font-family:monospace;font-size:12px;color:#fff;">
          ${codes.map(c => `<span style="padding:4px 8px;background:rgba(0,0,0,0.4);border-radius:6px;text-align:center;">${apEsc(c)}</span>`).join('')}
        </div>
      `;
      body.appendChild(box);
    }
  }
}

async function apDisable2fa() {
  const cred = (document.getElementById('ap-2fa-disable-cred')?.value || '').trim();
  if (!cred) { apToast('Enter your current 6-digit 2FA code or password', 'error'); return; }
  const res = await apFetch('/2fa/disable', 'POST', { code: cred });
  if (res && res.success) {
    apToast(res.message || '2FA disabled', 'success');
    await apLoad2faCard();
  } else {
    apToast((res && res.message) || 'Could not disable 2FA', 'error');
  }
}

async function apSaveSettings(e) {
  e.preventDefault();
  const errEl = document.getElementById('settings-error');
  if (errEl) errEl.classList.add('hidden');

  const display_name = document.getElementById('set-display-name').value.trim();
  const email = document.getElementById('set-email').value.trim();
  const password = document.getElementById('set-password').value;

  if (!display_name) {
    if (errEl) {
      errEl.textContent = 'Display name required';
      errEl.classList.remove('hidden');
    }
    return;
  }

  const payload = { display_name, email };
  if (password) {
    payload.password = password;
  }

  const res = await apFetch('/profile', 'PUT', payload);
  if (!res.success) {
    if (errEl) {
      errEl.textContent = res.message || 'Failed to update settings';
      errEl.classList.remove('hidden');
    }
    apToast(res.message || 'Failed to save settings', 'error');
    return;
  }

  // Update local user state and refresh UI
  if (AP_USER) {
    AP_USER.display_name = display_name;
    AP_USER.email = email;
  }

  const passEl = document.getElementById('set-password');
  if (passEl) passEl.value = '';

  // Refresh sidebar display name + avatar letter
  const nameEl = document.getElementById('ap-user-name');
  if (nameEl) nameEl.textContent = display_name;
  const avatarEl = document.getElementById('ap-avatar');
  if (avatarEl) avatarEl.textContent = (display_name[0] || '?').toUpperCase();
  const menuUsername = document.getElementById('ap-menu-username');
  if (menuUsername) menuUsername.textContent = display_name;

  apToast('Settings and password updated successfully!', 'success');
}

// ── Premium Upgrade Modal ────────────────────────────────────────────────────
function apEnsureUpgradeModal() {
  if (document.getElementById('ap-upgrade-modal')) return;
  const m = document.createElement('div');
  m.className = 'ap-modal-overlay hidden'; m.id = 'ap-upgrade-modal';
  m.innerHTML = `<div class="ap-modal" style="width:720px; max-width:calc(100vw - 32px);">
    <div class="ap-modal-hd"><h3>Developer Subscriptions</h3><button class="ap-modal-close" onclick="apCloseModal('ap-upgrade-modal')">×</button></div>
    <div class="ap-modal-body">
      <div style="text-align:center; margin-bottom:20px;">
        <h4 style="font-size:16px; font-weight:700; color:var(--ap-text);">Elevate Your Application Security</h4>
        <p style="font-size:12px; color:var(--ap-muted); margin-top:4px;">Gain unlimited access, priority support, and advanced diagnostics.</p>
      </div>
      
      <div class="pricing-plans">
        <!-- Standard -->
        <div class="pricing-card">
          <div class="pricing-name">Free Tier</div>
          <div class="pricing-price">$0 <span>/ month</span></div>
          <ul class="pricing-features">
            <li>✔️ 50 Credits included</li>
            <li>✔️ 1 Active Application</li>
            <li>✔️ Standard SDKs</li>
            <li>❌ Webhook Alerts</li>
            <li>❌ 24/7 Priority Support</li>
          </ul>
          <button class="ap-btn ap-btn-ghost pricing-btn" disabled>Current Plan</button>
        </div>

        <!-- Pro -->
        <div class="pricing-card popular">
          <div class="pricing-card-badge">Best Value</div>
          <div class="pricing-name" style="color:var(--ap-red);">Pro Developer</div>
          <div class="pricing-price">$9.99 <span>/ month</span></div>
          <ul class="pricing-features">
            <li>✔️ 500 Credits / month</li>
            <li>✔️ 5 Active Applications</li>
            <li>✔️ Advanced SDK Generation</li>
            <li>✔️ Webhook Integration</li>
            <li>✔️ Discord Support channel</li>
          </ul>
          <button class="ap-btn ap-btn-primary pricing-btn" onclick="apBuyPremium('Pro Developer')">Upgrade Plan</button>
        </div>

        <!-- Enterprise -->
        <div class="pricing-card">
          <div class="pricing-name">Enterprise</div>
          <div class="pricing-price">$24.99 <span>/ month</span></div>
          <ul class="pricing-features">
            <li>✔️ Unlimited Credits</li>
            <li>✔️ Unlimited Applications</li>
            <li>✔️ Priority SDK Generation</li>
            <li>✔️ Dedicated Webhook servers</li>
            <li>✔️ 24/7 Phone & Ticket Support</li>
          </ul>
          <button class="ap-btn ap-btn-ghost pricing-btn" style="border-color:var(--ap-border2);" onclick="apBuyPremium('Enterprise')">Select Plan</button>
        </div>
      </div>
    </div>
  </div>`;
  document.body.appendChild(m);
}

function apOpenUpgradeModal() {
  apEnsureUpgradeModal();
  apOpenModal('ap-upgrade-modal');
}

function apBuyPremium(planName) {
  apCloseModal('ap-upgrade-modal');
  apShowPurchaseOptionsModal();
}

function apShowPurchaseOptionsModal() {
  apEnsurePurchaseOptionsModal();
}

async function apEnsurePurchaseOptionsModal() {
  let m = document.getElementById('ap-purchase-options-modal');
  if (m) {
    m.remove();
  }

  let whatsappLink = "https://wa.me/message/FANMTSQG4YRKJ1?src=qr";

  try {
    const res = await fetch('/api/site/config');
    const data = await res.json();
    if (data.success) {
      if (data.whatsapp_link) whatsappLink = data.whatsapp_link;
    }
  } catch (e) {
    console.error("Failed to load checkout config:", e);
  }

  m = document.createElement('div');
  m.className = 'ap-modal-overlay hidden';
  m.id = 'ap-purchase-options-modal';
  m.innerHTML = `<div class="ap-modal" style="width:400px; max-width:calc(100vw - 32px);">
    <div class="ap-modal-hd">
      <h3>Choose Purchase Option</h3>
      <button class="ap-modal-close" onclick="apCloseModal('ap-purchase-options-modal')">×</button>
    </div>
    <div class="ap-modal-body" style="padding:24px; display:flex; flex-direction:column; gap:16px; align-items:stretch;">
      <p style="font-size:12px; color:var(--ap-muted); text-align:center; margin-bottom:8px;">
        To purchase developer credits or upgrade your plan, contact support below.
      </p>
      
      <a href="${whatsappLink}" target="_blank" class="ap-btn" style="background:#25d366; color:#fff; border:none; display:flex; align-items:center; justify-content:center; gap:10px; padding:12px 20px; font-weight:600; font-size:13px; text-decoration:none; border-radius:8px; text-align:center; transition:opacity 0.2s;" onmouseover="this.style.opacity=0.9" onmouseout="this.style.opacity=1">
        <svg width="18" height="18" fill="currentColor" viewBox="0 0 24 24">
          <path d="M12.004 2C6.51 2 2.014 6.5 2.014 12c0 2.14.67 4.12 1.82 5.75L2 22l4.4-.92c1.6.87 3.42 1.37 5.37 1.37 5.5 0 10-4.5 10-10S17.5 2 12.004 2zm0 1.66c4.6 0 8.34 3.74 8.34 8.34s-3.74 8.34-8.34 8.34c-1.88 0-3.62-.62-5.02-1.68l-.36-.27-2.6.55.56-2.5-.3-.38A8.3 8.3 0 0 1 3.67 12c0-4.6 3.74-8.34 8.34-8.34zm-3.6 3.12c-.22 0-.46.03-.68.22-.22.18-.84.8-.84 1.97s.84 2.3 1 2.5c.13.2 1.62 2.5 3.96 3.5.55.24 1 .38 1.33.48.56.17 1.07.15 1.47.1.45-.07 1.38-.57 1.58-1.12.2-.55.2-1.03.14-1.13-.06-.1-.23-.16-.48-.28s-1.48-.73-1.7-.8c-.23-.1-.4-.14-.56.1-.17.24-.65.82-.8 1-.15.15-.3.17-.55.05A7 7 0 0 1 8.9 10.3a7.8 7.8 0 0 1-1.33-1.66c-.15-.25-.02-.4.1-.52.12-.1.25-.3.38-.45.13-.15.17-.25.25-.42.08-.17.04-.32-.02-.45-.06-.13-.56-1.37-.77-1.87-.2-.5-.43-.42-.58-.42z"/>
        </svg>
        Purchase via WhatsApp
      </a>
    </div>
  </div>`;
  document.body.appendChild(m);
  apOpenModal('ap-purchase-options-modal');
}

// ── Developer API Keys Page ──────────────────────────────────────────────────
async function apApiKeys() {
  const c = document.getElementById('ap-content');
  c.innerHTML = `<div class="ap-loading"><div class="ap-spinner"></div></div>`;

  const res = await apFetch('/apikeys');
  if (res?.seller_api_locked) {
    c.innerHTML = `
      <div class="ap-card" style="padding:40px 28px; text-align:center; border:1px solid rgba(239,35,60,0.45); max-width:600px; margin:32px auto;">
        <h2 style="font-size:22px; font-weight:800; color:#fff; margin-bottom:8px;">Seller API Access Locked</h2>
        <p style="font-size:13.5px; color:var(--ap-muted); line-height:1.6; margin-bottom:22px;">
          ${apEsc(res.message || 'Seller API requires an active Premium or Seller subscription plan.')}
        </p>
        <div style="display:flex;gap:10px;justify-content:center;flex-wrap:wrap;"><button type="button" class="ap-btn ap-btn-primary" onclick="apNav('plans', document.getElementById('ap-nav-plans'))">Buy Seller Plan →</button><button type="button" class="ap-btn ap-btn-ghost" onclick="apNav('tickets', document.getElementById('ap-nav-tickets'))">Open Buy Ticket</button></div>
      </div>
    `;
    return;
  }
  const keys = res.api_keys || res.data || [];
  const ownerId = AP_USER?.owner_id || 'YOUR_OWNER_ID';

  let rowsHtml = '';
  if (keys.length === 0) {
    rowsHtml = `<tr><td colspan="5" style="text-align:center; padding:32px; color:var(--ap-muted);">No API keys generated yet. Click "+ Generate API Key" to create one.</td></tr>`;
  } else {
    keys.forEach(k => {
      rowsHtml += `
        <tr>
          <td><strong style="color:#fff;">${apEsc(k.language || 'Website Integration')}</strong></td>
          <td>
            <div style="display:flex; align-items:center; gap:8px;">
              <code style="background:var(--ap-bg3); border:1px solid var(--ap-border); padding:4px 8px; border-radius:6px; color:var(--ap-red); font-family:monospace; font-size:12px;">${apEsc(k.key_value)}</code>
              <button class="ap-btn ap-btn-secondary" style="padding:4px 8px; font-size:11px;" onclick="navigator.clipboard.writeText('${apAttr(k.key_value)}'); apToast('API Key copied to clipboard!');">Copy</button>
            </div>
          </td>
          <td><span class="ap-badge ap-badge-blue">${apEsc(k.app_name || 'All Apps')}</span></td>
          <td style="font-size:12px; color:var(--ap-muted);">${apEsc(k.created_at || '—')}</td>
          <td style="text-align:right;">
            <button class="ap-btn ap-btn-danger" style="padding:4px 10px; font-size:11px;" onclick="apDeleteApiKey(${k.id})">Delete</button>
          </td>
        </tr>
      `;
    });
  }

  c.innerHTML = `
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:24px; flex-wrap:wrap; gap:16px;">
      <div>
        <h2 style="font-size:22px; font-weight:700; color:#fff; margin-bottom:4px;">Developer API Keys</h2>
        <p style="font-size:13px; color:var(--ap-muted);">Use API Keys to connect external websites, stores, and panels to SynDex Auth via REST API.</p>
      </div>
      <div style="display:flex; gap:10px;">
        <button class="ap-btn ap-btn-secondary" onclick="apNav('examples')">View Code Examples →</button>
        <button class="ap-btn ap-btn-primary" onclick="apOpenCreateApiKeyModal()">+ Generate API Key</button>
      </div>
    </div>

    <!-- Quick Info Cards -->
    <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(280px, 1fr)); gap:16px; margin-bottom:24px;">
      <div class="ap-card" style="padding:20px;">
        <div style="font-size:11px; text-transform:uppercase; color:var(--ap-muted); letter-spacing:0.5px; margin-bottom:6px;">Your Owner ID (Master Token)</div>
        <div style="display:flex; align-items:center; justify-content:space-between; gap:10px;">
          <code style="font-size:16px; font-weight:700; color:var(--ap-green); font-family:monospace;">${apEsc(ownerId)}</code>
          <button class="ap-btn ap-btn-secondary" style="padding:4px 10px; font-size:11px;" onclick="navigator.clipboard.writeText('${apAttr(ownerId)}'); apToast('Owner ID copied!');">Copy</button>
        </div>
        <div style="font-size:11px; color:var(--ap-muted2); margin-top:8px;">Can be passed as Bearer Token or x-api-key header for master access.</div>
      </div>

      <div class="ap-card" style="padding:20px;">
        <div style="font-size:11px; text-transform:uppercase; color:var(--ap-muted); letter-spacing:0.5px; margin-bottom:6px;">Public API Base URL</div>
        <div style="display:flex; align-items:center; justify-content:space-between; gap:10px;">
          <code style="font-size:13px; color:var(--ap-blue); font-family:monospace;">${window.location.origin}/api/v1</code>
          <button class="ap-btn ap-btn-secondary" style="padding:4px 10px; font-size:11px;" onclick="navigator.clipboard.writeText('${window.location.origin}/api/v1'); apToast('API Base URL copied!');">Copy</button>
        </div>
        <div style="font-size:11px; color:var(--ap-muted2); margin-top:8px;">Pass <code>x-api-key: YOUR_KEY</code> in HTTP headers.</div>
      </div>
    </div>

    <!-- API Keys Table -->
    <div class="ap-card" style="overflow:hidden;">
      <div style="padding:16px 20px; border-bottom:1px solid var(--ap-border); display:flex; justify-content:space-between; align-items:center;">
        <h3 style="font-size:15px; font-weight:700; color:#fff;">Active Website API Keys</h3>
        <span style="font-size:12px; color:var(--ap-muted);">${keys.length} key(s) active</span>
      </div>
      <div style="overflow-x:auto;">
        <table class="ap-table" style="width:100%;">
          <thead>
            <tr>
              <th>Key Name / Label</th>
              <th>API Key Value</th>
              <th>Target App</th>
              <th>Created Date</th>
              <th style="text-align:right;">Actions</th>
            </tr>
          </thead>
          <tbody>
            ${rowsHtml}
          </tbody>
        </table>
      </div>
    </div>
  `;
}

function apOpenCreateApiKeyModal() {
  let modal = document.getElementById('ap-create-key-modal');
  if (modal) modal.remove();

  let appOptions = '<option value="">All Applications (Master)</option>';
  apAppsList.forEach(a => {
    appOptions += `<option value="${a.id}">${apEsc(a.name)} (v${apEsc(a.version)})</option>`;
  });

  modal = document.createElement('div');
  modal.className = 'ap-modal-overlay';
  modal.id = 'ap-create-key-modal';
  modal.innerHTML = `
    <div class="ap-modal" style="width:460px; max-width:calc(100vw - 32px);">
      <div class="ap-modal-hd">
        <h3>Generate New API Key</h3>
        <button class="ap-modal-close" onclick="apCloseModal('ap-create-key-modal')">×</button>
      </div>
      <div class="ap-modal-body" style="padding:24px; display:flex; flex-direction:column; gap:16px;">
        <div class="ap-field">
          <label style="font-size:12px; color:var(--ap-muted); margin-bottom:6px; display:block;">API Key Name / Integration Label</label>
          <input type="text" id="new-apikey-name" class="ap-input" placeholder="e.g. WooCommerce Store, Discord Bot, Sellix Webhook" style="width:100%;" />
        </div>
        <div class="ap-field">
          <label style="font-size:12px; color:var(--ap-muted); margin-bottom:6px; display:block;">Select Application</label>
          <select id="new-apikey-app" class="ap-input" style="width:100%;">
            ${appOptions}
          </select>
        </div>
        <div style="display:flex; justify-content:flex-end; gap:10px; margin-top:8px;">
          <button class="ap-btn ap-btn-secondary" onclick="apCloseModal('ap-create-key-modal')">Cancel</button>
          <button class="ap-btn ap-btn-primary" onclick="apSubmitCreateApiKey()">Generate Key</button>
        </div>
      </div>
    </div>
  `;
  document.body.appendChild(modal);
  apOpenModal('ap-create-key-modal');
}

async function apSubmitCreateApiKey() {
  const name = document.getElementById('new-apikey-name')?.value.trim() || 'Website Integration';
  const appId = document.getElementById('new-apikey-app')?.value || null;

  const res = await apFetch('/apikeys', 'POST', { name, application_id: appId });
  if (res.success) {
    apCloseModal('ap-create-key-modal');
    apToast('New API key generated successfully!');
    await apApiKeys();
  } else {
    alert(res.message || 'Failed to create API key');
  }
}

async function apDeleteApiKey(keyId) {
  const ok = await apConfirm({
    title: 'Revoke API Key',
    message: 'Are you sure you want to revoke and delete this API key? Any website or software using it will immediately lose access.',
    confirmText: 'Revoke Key',
    cancelText: 'Cancel',
    type: 'danger'
  });
  if (!ok) return;
  const res = await apFetch(`/apikeys/${keyId}`, 'DELETE');
  if (res.success) {
    apToast('API key revoked.');
    await apApiKeys();
  } else {
    alert(res.message || 'Failed to delete API key');
  }
}

// ── Docs & Code Examples Page ────────────────────────────────────────────────
function apExamples() {
  const c = document.getElementById('ap-content');
  const origin = window.location.origin;

  const phpCode = '<?php\n'
    + '// Call SynDex Auth Server from PHP (WooCommerce / Custom Checkout)\n'
    + '$serverUrl = "' + origin + '/api/v1/keys/generate";\n'
    + '$apiKey    = "YOUR_API_KEY_HERE"; // Get from API Keys tab\n\n'
    + '$postData = [\n'
    + '    "days"        => 30, // Duration in days\n'
    + '    "count"       => 1,\n'
    + '    "assigned_to" => "customer@email.com",\n'
    + '    "notes"       => "Order #1042 on MyStore.com"\n'
    + '];\n\n'
    + '$ch = curl_init($serverUrl);\n'
    + 'curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);\n'
    + 'curl_setopt($ch, CURLOPT_POST, true);\n'
    + 'curl_setopt($ch, CURLOPT_POSTFIELDS, json_encode($postData));\n'
    + 'curl_setopt($ch, CURLOPT_HTTPHEADER, [\n'
    + '    "Content-Type: application/json",\n'
    + '    "x-api-key: " . $apiKey\n'
    + ']);\n\n'
    + '$response = curl_exec($ch);\n'
    + 'curl_close($ch);\n\n'
    + '$result = json_decode($response, true);\n'
    + 'if ($result && $result["success"]) {\n'
    + '    $licenseKey = $result["key"];\n'
    + '    echo "Generated License Key: " . $licenseKey;\n'
    + '} else {\n'
    + '    echo "Error: " . ($result["message"] ?? "Failed to connect");\n'
    + '}\n'
    + '?>';

  const nodeCode = '// npm install axios\n'
    + 'const axios = require(\'axios\');\n\n'
    + 'async function createCustomerLicense(customerEmail, days = 30) {\n'
    + '  try {\n'
    + '    const res = await axios.post(\'' + origin + '/api/v1/keys/generate\', {\n'
    + '      days: days,\n'
    + '      count: 1,\n'
    + '      assigned_to: customerEmail,\n'
    + '      notes: "Order created for " + customerEmail\n'
    + '    }, {\n'
    + '      headers: {\n'
    + '        \'Content-Type\': \'application/json\',\n'
    + '        \'x-api-key\': \'YOUR_API_KEY_HERE\'\n'
    + '      }\n'
    + '    });\n\n'
    + '    if (res.data.success) {\n'
    + '      console.log(\'Customer License Key:\', res.data.key);\n'
    + '      return res.data.key;\n'
    + '    }\n'
    + '  } catch (err) {\n'
    + '    console.error(\'Key generation error:\', err.response?.data || err.message);\n'
    + '  }\n'
    + '}';

  const pyCode = 'import requests\n\n'
    + 'API_KEY = "YOUR_API_KEY_HERE"\n'
    + 'URL = "' + origin + '/api/v1/keys/generate"\n\n'
    + 'headers = {\n'
    + '    "x-api-key": API_KEY,\n'
    + '    "Content-Type": "application/json"\n'
    + '}\n\n'
    + 'payload = {\n'
    + '    "days": 30,\n'
    + '    "count": 1,\n'
    + '    "assigned_to": "customer@gmail.com",\n'
    + '    "notes": "Order #4892"\n'
    + '}\n\n'
    + 'resp = requests.post(URL, json=payload, headers=headers)\n'
    + 'data = resp.json()\n\n'
    + 'if data.get("success"):\n'
    + '    print("New License Key:", data["key"])\n'
    + 'else:\n'
    + '    print("Error:", data.get("message"))';

  const curlCode = 'curl -X POST ' + origin + '/api/v1/keys/generate \\\n'
    + '  -H "Content-Type: application/json" \\\n'
    + '  -H "x-api-key: YOUR_API_KEY_HERE" \\\n'
    + '  -d \'{"days": 30, "count": 1, "assigned_to": "customer@gmail.com"}\'';

  c.innerHTML = `
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:24px; flex-wrap:wrap; gap:16px;">
      <div>
        <h2 style="font-size:22px; font-weight:700; color:#fff; margin-bottom:4px;">Website Integration & Code Examples</h2>
        <p style="font-size:13px; color:var(--ap-muted);">Copy-paste ready backend code for connecting your website to SynDex Auth.</p>
      </div>
      <div style="display:flex; gap:10px;">
        <a href="/docs" target="_blank" class="ap-btn ap-btn-primary" style="text-decoration:none;">Open Full Docs Page ↗</a>
        <button class="ap-btn ap-btn-secondary" onclick="apNav('apikeys')">Manage API Keys →</button>
      </div>
    </div>

    <!-- Tabs Container -->
    <div class="ap-card" style="padding:24px; margin-bottom:24px;">
      <div style="display:flex; gap:8px; border-bottom:1px solid var(--ap-border); padding-bottom:12px; margin-bottom:20px; flex-wrap:wrap;">
        <button class="ap-btn ap-btn-primary ap-ex-tab active" onclick="apSwitchExTab(this, 'ex-php')">PHP / WooCommerce</button>
        <button class="ap-btn ap-btn-secondary ap-ex-tab" onclick="apSwitchExTab(this, 'ex-node')">Node.js / Express / Next.js</button>
        <button class="ap-btn ap-btn-secondary ap-ex-tab" onclick="apSwitchExTab(this, 'ex-python')">Python</button>
        <button class="ap-btn ap-btn-secondary ap-ex-tab" onclick="apSwitchExTab(this, 'ex-curl')">cURL Request</button>
      </div>

      <!-- PHP Pane -->
      <div id="ex-php" class="ap-ex-pane">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
          <strong style="color:#fff; font-size:14px;">PHP: Auto-Generate License Key on Checkout</strong>
          <button class="ap-btn ap-btn-secondary" style="padding:4px 10px; font-size:11px;" onclick="apCopyCode('code-php-ex')">Copy Code</button>
        </div>
        <pre id="code-php-ex" style="background:#07090e; border:1px solid var(--ap-border); padding:16px; border-radius:8px; font-family:monospace; font-size:12.5px; color:#e2e8f0; overflow-x:auto; line-height:1.55;">${apEsc(phpCode)}</pre>
      </div>

      <!-- Node Pane -->
      <div id="ex-node" class="ap-ex-pane" style="display:none;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
          <strong style="color:#fff; font-size:14px;">Node.js / Express / Next.js API Route</strong>
          <button class="ap-btn ap-btn-secondary" style="padding:4px 10px; font-size:11px;" onclick="apCopyCode('code-node-ex')">Copy Code</button>
        </div>
        <pre id="code-node-ex" style="background:#07090e; border:1px solid var(--ap-border); padding:16px; border-radius:8px; font-family:monospace; font-size:12.5px; color:#e2e8f0; overflow-x:auto; line-height:1.55;">${apEsc(nodeCode)}</pre>
      </div>

      <!-- Python Pane -->
      <div id="ex-python" class="ap-ex-pane" style="display:none;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
          <strong style="color:#fff; font-size:14px;">Python (Requests)</strong>
          <button class="ap-btn ap-btn-secondary" style="padding:4px 10px; font-size:11px;" onclick="apCopyCode('code-py-ex')">Copy Code</button>
        </div>
        <pre id="code-py-ex" style="background:#07090e; border:1px solid var(--ap-border); padding:16px; border-radius:8px; font-family:monospace; font-size:12.5px; color:#e2e8f0; overflow-x:auto; line-height:1.55;">${apEsc(pyCode)}</pre>
      </div>

      <!-- cURL Pane -->
      <div id="ex-curl" class="ap-ex-pane" style="display:none;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
          <strong style="color:#fff; font-size:14px;">cURL Command</strong>
          <button class="ap-btn ap-btn-secondary" style="padding:4px 10px; font-size:11px;" onclick="apCopyCode('code-curl-ex')">Copy Code</button>
        </div>
        <pre id="code-curl-ex" style="background:#07090e; border:1px solid var(--ap-border); padding:16px; border-radius:8px; font-family:monospace; font-size:12.5px; color:#e2e8f0; overflow-x:auto; line-height:1.55;">${apEsc(curlCode)}</pre>
      </div>
    </div>

    <!-- API Reference Table -->
    <div class="ap-card" style="padding:24px;">
      <h3 style="font-size:16px; font-weight:700; color:#fff; margin-bottom:14px;">REST API Endpoints Reference</h3>
      <table class="ap-table" style="width:100%;">
        <thead>
          <tr>
            <th>Method</th>
            <th>Endpoint</th>
            <th>Parameters</th>
            <th>Description</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><span class="ap-badge ap-badge-green">POST</span></td>
            <td><code>/api/v1/keys/generate</code></td>
            <td><code>days, count, assigned_to</code></td>
            <td>Generate new timed license keys</td>
          </tr>
          <tr>
            <td><span class="ap-badge ap-badge-red" style="background:#ef4444;color:#fff">DELETE</span></td>
            <td><code>/api/v1/keys/delete</code></td>
            <td><code>key</code></td>
            <td>Permanently delete / remove a license key</td>
          </tr>
          <tr>
            <td><span class="ap-badge ap-badge-blue">GET</span></td>
            <td><code>/api/v1/keys/verify</code></td>
            <td><code>?key=ELITE-XXXXX-XXXXX</code></td>
            <td>Verify if a license key is valid/used/expired</td>
          </tr>
          <tr>
            <td><span class="ap-badge ap-badge-green">POST</span></td>
            <td><code>/api/v1/users/create</code></td>
            <td><code>username, password, days</code></td>
            <td>Directly create user account upon order</td>
          </tr>
          <tr>
            <td><span class="ap-badge ap-badge-red" style="background:#ef4444;color:#fff">DELETE</span></td>
            <td><code>/api/v1/users/delete</code></td>
            <td><code>username</code></td>
            <td>Permanently delete / remove a user account</td>
          </tr>
          <tr>
            <td><span class="ap-badge ap-badge-green">POST</span></td>
            <td><code>/api/v1/users/extend</code></td>
            <td><code>username, days</code></td>
            <td>Add extra subscription days to a user</td>
          </tr>
          <tr>
            <td><span class="ap-badge ap-badge-green">POST</span></td>
            <td><code>/api/v1/users/reset-hwid</code></td>
            <td><code>username</code></td>
            <td>Reset customer's HWID lock</td>
          </tr>
          <tr>
            <td><span class="ap-badge ap-badge-blue">GET</span></td>
            <td><code>/api/v1/app/info</code></td>
            <td>—</td>
            <td>Get application stats and user count</td>
          </tr>
        </tbody>
      </table>
    </div>
  `;
}

function apSwitchExTab(btn, paneId) {
  document.querySelectorAll('.ap-ex-tab').forEach(b => {
    b.classList.remove('active', 'ap-btn-primary');
    b.classList.add('ap-btn-secondary');
  });
  document.querySelectorAll('.ap-ex-pane').forEach(p => p.style.display = 'none');
  btn.classList.add('active', 'ap-btn-primary');
  btn.classList.remove('ap-btn-secondary');
  const pane = document.getElementById(paneId);
  if (pane) pane.style.display = 'block';
}

function apCopyCode(elementId) {
  const el = document.getElementById(elementId);
  if (!el) return;
  navigator.clipboard.writeText(el.innerText || el.textContent);
  apToast('Code copied to clipboard!');
}



// ════════════════════════════════════════════════════════════════════════════════
// ── APP WORKSPACE SUITE: DEDICATED MODALS & ACTIONS ─────────────────────────────
// ════════════════════════════════════════════════════════════════════════════════

// ── Search Filters ────────────────────────────────────────────────────────────
function apFilterAppUsersTable() {
  const query = (document.getElementById('ws-user-search')?.value || '').toLowerCase().trim();
  const rows = document.querySelectorAll('#ws-users-table tbody tr');
  let visible = 0;
  rows.forEach(tr => {
    const user = (tr.getAttribute('data-username') || '').toLowerCase();
    const hwid = (tr.getAttribute('data-hwid') || '').toLowerCase();
    const match = !query || user.includes(query) || hwid.includes(query);
    tr.style.display = match ? '' : 'none';
    if (match) visible++;
  });
  const tag = document.getElementById('ws-users-count-tag');
  if (tag) tag.textContent = `Showing ${visible} ${visible === 1 ? 'account' : 'accounts'}`;
}

function apFilterAppKeysTable() {
  const query = (document.getElementById('ws-key-search')?.value || '').toLowerCase().trim();
  const rows = document.querySelectorAll('#ws-keys-table tbody tr');
  let visible = 0;
  rows.forEach(tr => {
    const text = tr.innerText.toLowerCase();
    const match = !query || text.includes(query);
    tr.style.display = match ? '' : 'none';
    if (match) visible++;
  });
  const tag = document.getElementById('ws-keys-count-tag');
  if (tag) tag.textContent = `Showing ${visible} ${visible === 1 ? 'key' : 'keys'}`;
}

// ── 1. Create User Modal for Application ──────────────────────────────────────
function apOpenAddAppUserModal(appId) {
  let modal = document.getElementById('ws-app-user-modal');
  if (!modal) {
    modal = document.createElement('div');
    modal.className = 'ap-modal-overlay hidden';
    modal.id = 'ws-app-user-modal';
    document.body.appendChild(modal);
  }

  modal.innerHTML = `
    <div class="ap-modal" style="width:500px; max-width:calc(100vw - 32px); background:var(--ap-bg2); border:1px solid rgba(239,68,68,0.3); border-radius:18px; box-shadow:0 12px 40px rgba(0,0,0,0.6);">
      <div class="ap-modal-hd" style="display:flex; justify-content:space-between; align-items:center; padding:20px 24px; border-bottom:1px solid var(--ap-border);">
        <div style="display:flex; align-items:center; gap:10px;">
          <div style="width:38px; height:38px; border-radius:10px; background:rgba(239,35,60,0.18); color:#ff4d6d; display:flex; align-items:center; justify-content:center;">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="18" height="18"><path d="M16 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="8.5" cy="7" r="4"/><line x1="20" y1="8" x2="20" y2="14"/><line x1="23" y1="11" x2="17" y2="11"/></svg>
          </div>
          <div>
            <h3 style="font-size:17.5px; font-weight:800; color:var(--ap-text);">Create User Account</h3>
            <p style="font-size:12px; color:var(--ap-muted2); margin-top:2px;">Add client credentials for application access</p>
          </div>
        </div>
        <button class="ap-modal-close" onclick="apCloseModal('ws-app-user-modal')">&times;</button>
      </div>

      <div class="ap-modal-body" style="padding:22px 24px;">
        <input type="hidden" id="ws-new-user-appid"/>
        <div class="ap-field" style="margin-bottom:16px;">
          <label style="font-size:12px; font-weight:700; color:#cbd5e1; margin-bottom:6px; display:block;">Username *</label>
          <input type="text" id="ws-new-user-name" placeholder="client_user123" class="ap-input" style="width:100% !important; padding:11px 14px !important; font-size:13.5px; border-radius:10px; background:var(--ap-bg3); border:1px solid rgba(239,68,68,0.22); color:var(--ap-text); outline:none;"/>
        </div>

        <div style="margin-bottom:16px;">
          <label style="display:block; font-size:12px; font-weight:700; color:#cbd5e1; margin-bottom:6px;">Password *</label>
          <div style="position:relative; display:flex; align-items:center;">
            <input type="text" id="ws-new-user-pass" value="" placeholder="Type password, or click Generate →" class="ap-input" style="width:100% !important; padding:11px 110px 11px 14px !important; font-size:13.5px; border-radius:10px; background:var(--ap-bg3); border:1px solid rgba(239,68,68,0.22); color:var(--ap-text); font-family:var(--ap-mono); outline:none;"/>
            <button type="button" class="input-corner-btn" onclick="
              const pass = Math.random().toString(36).slice(-8) + Math.random().toString(36).slice(-4);
              document.getElementById('ws-new-user-pass').value = pass;
              apToast('Random password generated', 'info');
            ">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="12" height="12"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
              Generate
            </button>
          </div>
          <small style="font-size:11.5px; color:var(--ap-muted2); margin-top:4px; display:block;">You can type your own password manually, or click Generate.</small>
        </div>

        <div class="ap-field" style="margin-bottom:16px;">
          <label style="font-size:12px; font-weight:700; color:#cbd5e1; margin-bottom:6px; display:block;">Access Duration</label>
          <select id="ws-new-user-days" class="ap-select" style="width:100% !important; padding:11px 14px !important; font-size:13.5px; border-radius:10px; background:var(--ap-bg3); border:1px solid rgba(239,68,68,0.22); color:var(--ap-text); outline:none;">
            <option value="1">1 Day (Trial)</option>
            <option value="3">3 Days</option>
            <option value="7">7 Days (1 Week)</option>
            <option value="30" selected>30 Days (1 Month)</option>
            <option value="90">90 Days (3 Months)</option>
            <option value="365">365 Days (1 Year)</option>
            <option value="9999">Lifetime Access</option>
          </select>
        </div>

        <div class="ap-field" style="margin-bottom:16px;">
          <label style="font-size:12px; font-weight:700; color:#cbd5e1; margin-bottom:6px; display:block;">Hardware ID (HWID Lock Mode)</label>
          <select id="ws-new-user-hwid-mode" class="ap-select" style="width:100% !important; padding:11px 14px !important; font-size:13.5px; border-radius:10px; background:var(--ap-bg3); border:1px solid rgba(239,68,68,0.22); color:var(--ap-text); outline:none;" onchange="
            const mode = this.value;
            const customBox = document.getElementById('ws-new-user-custom-hwid-box');
            const hint = document.getElementById('ws-hwid-hint');
            if (mode === 'custom') {
              customBox.style.display = 'block';
              hint.textContent = 'User will only be permitted to login from the specific HWID entered below.';
            } else if (mode === 'unlocked') {
              customBox.style.display = 'none';
              hint.textContent = 'Unlocked: User can login from any PC / multiple machines without HWID lock.';
            } else {
              customBox.style.display = 'none';
              hint.textContent = 'Auto-Lock: Locks to the customer\'s PC on first login. You can reset or unlock anytime.';
            }
          ">
            <option value="none" selected>🔒 Auto-Lock on First Login (Recommended)</option>
            <option value="unlocked">🔓 Unlocked (Multi-PC / No Lock)</option>
            <option value="custom">⚙️ Specific Custom HWID</option>
          </select>

          <div id="ws-new-user-custom-hwid-box" style="display:none; margin-top:8px;">
            <input type="text" id="ws-new-user-hwid" value="none" placeholder="Paste specific HWID here..." class="ap-input" style="width:100% !important; padding:10px 14px !important; font-size:13px; border-radius:10px; background:var(--ap-bg3); border:1px solid rgba(239,68,68,0.3); color:var(--ap-text); font-family:var(--ap-mono); outline:none;"/>
          </div>
          <small id="ws-hwid-hint" style="color:var(--ap-muted2); font-size:11px; margin-top:5px; display:block;">
            Auto-Lock: Locks to the customer's PC on first login. You can reset or unlock anytime from the table.
          </small>
        </div>

        <div class="ap-field" style="margin-bottom:20px;">
          <label style="font-size:12px; font-weight:700; color:#cbd5e1; margin-bottom:6px; display:block;">Notes (Optional)</label>
          <input type="text" id="ws-new-user-notes" placeholder="Customer name, discord tag, etc." class="ap-input" style="width:100% !important; padding:11px 14px !important; font-size:13.5px; border-radius:10px; background:var(--ap-bg3); border:1px solid rgba(239,68,68,0.22); color:var(--ap-text); outline:none;"/>
        </div>

        <button class="ap-btn ap-btn-primary" style="width:100%; padding:13px; font-size:14.5px; font-weight:700; justify-content:center;" onclick="apSubmitAddAppUser()">
          Create User Account
        </button>
      </div>
    </div>
  `;

  document.getElementById('ws-new-user-appid').value = appId;
  document.getElementById('ws-new-user-name').value = '';
  document.getElementById('ws-new-user-pass').value = '';
  document.getElementById('ws-new-user-days').value = '30';
  document.getElementById('ws-new-user-hwid-mode').value = 'none';
  document.getElementById('ws-new-user-hwid').value = 'none';
  document.getElementById('ws-new-user-notes').value = '';
  apOpenModal('ws-app-user-modal');
}

async function apSubmitAddAppUser() {
  const appId = parseInt(document.getElementById('ws-new-user-appid')?.value) || (apActiveApp?.id);
  const username = (document.getElementById('ws-new-user-name')?.value || '').trim();
  const password = (document.getElementById('ws-new-user-pass')?.value || '').trim();
  const days = parseInt(document.getElementById('ws-new-user-days')?.value) || 30;
  const hwidMode = document.getElementById('ws-new-user-hwid-mode')?.value || 'none';
  let hwid = 'none';
  if (hwidMode === 'custom') {
    hwid = (document.getElementById('ws-new-user-hwid')?.value || '').trim() || 'none';
  } else {
    hwid = hwidMode;
  }
  const notes = (document.getElementById('ws-new-user-notes')?.value || '').trim();

  if (!username || !password) {
    apToast('Username and password are required', 'error');
    return;
  }

  const res = await apFetch('/credentials', 'POST', {
    application_id: appId,
    username,
    password,
    days,
    hwid,
    notes
  });

  if (res.success) {
    apToast('User created successfully!', 'success');
    apCloseModal('ws-app-user-modal');
    if (apActiveApp) {
      await apRenderAppUsers(apActiveApp);
    }
    apShowCreatedUserModal({ username, password, days, hwidMode, hwid });
  } else {
    apToast(res.message || 'Failed to create user', 'error');
  }
}

// ── Created User Result Modal (With Direct Copy Buttons) ───────────────
function apShowCreatedUserModal({ username, password, days, hwidMode, hwid }) {
  let modal = document.getElementById('ws-created-user-modal');
  if (!modal) {
    modal = document.createElement('div');
    modal.className = 'ap-modal-overlay hidden';
    modal.id = 'ws-created-user-modal';
    document.body.appendChild(modal);
  }

  const credentialsPair = `${username}:${password}`;
  const formattedInfo = `Username : ${username}\nPassword : ${password}\nDuration : ${days} Days`;

  modal.innerHTML = `
    <div class="ap-modal" style="width:500px; max-width:calc(100vw - 32px); background:var(--ap-bg2); border:1px solid rgba(239,68,68,0.35); border-radius:18px; box-shadow:0 14px 44px rgba(0,0,0,0.65);">
      <div class="ap-modal-hd" style="display:flex; justify-content:space-between; align-items:center; padding:20px 24px; border-bottom:1px solid var(--ap-border);">
        <div style="display:flex; align-items:center; gap:12px;">
          <div style="width:40px; height:40px; border-radius:12px; background:rgba(34,197,94,0.18); color:#22c55e; display:flex; align-items:center; justify-content:center;">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="22" height="22"><polyline points="20 6 9 17 4 12"/></svg>
          </div>
          <div>
            <h3 style="font-size:18px; font-weight:800; color:var(--ap-text);">User Account Created</h3>
            <p style="font-size:12px; color:var(--ap-muted2); margin-top:2px;">Client credentials are ready for use</p>
          </div>
        </div>
        <button class="ap-modal-close" onclick="apCloseModal('ws-created-user-modal')">&times;</button>
      </div>

      <div class="ap-modal-body" style="padding:22px 24px;">
        <!-- Username Card -->
        <div style="margin-bottom:12px;">
          <label style="font-size:11.5px; font-weight:700; color:var(--ap-muted2); text-transform:uppercase; letter-spacing:0.6px; display:block; margin-bottom:6px;">Username</label>
          <div style="display:flex; align-items:center; justify-content:space-between; gap:10px; background:#080612; border:1px solid rgba(239,68,68,0.25); border-radius:12px; padding:10px 14px;">
            <span style="font-family:var(--ap-mono); font-size:14.5px; font-weight:700; color:#ffffff;">${apEsc(username)}</span>
            <button class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:4px 12px; font-size:12px; font-weight:700; border:1px solid rgba(239,68,68,0.3);" onclick="apCopy('${apAttr(username)}')">
              📋 Copy
            </button>
          </div>
        </div>

        <!-- Password Card -->
        <div style="margin-bottom:16px;">
          <label style="font-size:11.5px; font-weight:700; color:var(--ap-muted2); text-transform:uppercase; letter-spacing:0.6px; display:block; margin-bottom:6px;">Password</label>
          <div style="display:flex; align-items:center; justify-content:space-between; gap:10px; background:#080612; border:1px solid rgba(239,68,68,0.25); border-radius:12px; padding:10px 14px;">
            <span style="font-family:var(--ap-mono); font-size:14.5px; font-weight:700; color:#ff4d6d;">${apEsc(password)}</span>
            <button class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:4px 12px; font-size:12px; font-weight:700; border:1px solid rgba(239,68,68,0.3);" onclick="apCopy('${apAttr(password)}')">
              📋 Copy
            </button>
          </div>
        </div>

        <!-- Big 1-Click Copy All Button -->
        <div style="display:flex; gap:10px; margin-bottom:16px;">
          <button class="ap-btn ap-btn-primary" style="flex:1; padding:12px; font-size:14px; font-weight:800; justify-content:center; box-shadow:0 0 20px rgba(239,68,68,0.35);" onclick="apCopy('${apAttr(credentialsPair)}')">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="16" height="16"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>
            📋 Copy Username &amp; Password
          </button>
          <button class="ap-btn ap-btn-secondary" style="padding:12px 14px; font-size:12.5px; font-weight:700;" onclick="apCopy(decodeURIComponent('${encodeURIComponent(formattedInfo)}'))" title="Copy formatted text to send to customer">
            💬 Copy for Buyer
          </button>
        </div>

        <!-- Account details row -->
        <div style="display:flex; justify-content:space-between; align-items:center; background:rgba(255,255,255,0.03); border:1px solid rgba(255,255,255,0.07); border-radius:10px; padding:10px 14px; font-size:12.5px;">
          <div><span style="color:var(--ap-muted2);">Duration:</span> <strong style="color:#ffffff;">${days} Days</strong></div>
          <div><span style="color:var(--ap-muted2);">HWID Mode:</span> <span class="ap-badge ap-badge-blue" style="padding:2px 8px; font-size:11px;">${hwidMode === 'unlocked' ? '🔓 Unlocked' : (hwidMode === 'custom' ? '⚙️ Custom' : '🔒 Auto-Lock')}</span></div>
        </div>
      </div>

      <div class="ap-modal-ft" style="padding:14px 24px; border-top:1px solid var(--ap-border); display:flex; justify-content:flex-end;">
        <button class="ap-btn ap-btn-secondary" style="padding:9px 22px; font-size:13px; font-weight:700;" onclick="apCloseModal('ws-created-user-modal')">Done</button>
      </div>
    </div>
  `;

  apOpenModal('ws-created-user-modal');
}

async function apDeleteAppUser(credId) {
  const ok = await apConfirm({
    title: 'Delete User Account',
    message: 'Are you sure you want to permanently delete this user credential? This user will immediately lose access to your software.',
    confirmText: 'Delete User',
    cancelText: 'Cancel',
    type: 'danger'
  });
  if (!ok) return;
  const res = await apFetch('/credentials/' + credId, 'DELETE');
  if (res.success) {
    apToast('User deleted', 'success');
    if (apActiveApp) {
      await apRenderAppUsers(apActiveApp);
    }
  } else {
    apToast(res.message || 'Failed to delete user', 'error');
  }
}

async function apToggleCredBan(credId, isBanned) {
  const res = await apFetch('/credentials/' + credId + '/ban', 'POST', {
    reason: isBanned ? '' : 'Banned by admin'
  });
  if (res.success) {
    apToast(isBanned ? 'User unbanned' : 'User banned', 'success');
    if (apActiveApp) {
      await apRenderAppUsers(apActiveApp);
    }
  } else {
    apToast(res.message || 'Operation failed', 'error');
  }
}

async function apResetUserHWID(credId) {
  const ok = await apConfirm({
    title: 'Reset Hardware ID Lock',
    message: 'Reset Hardware ID lock for this user? This allows them to login from a new PC.',
    confirmText: 'Reset HWID',
    cancelText: 'Cancel',
    type: 'warning',
    icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="24" height="24"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 9.9-1"/></svg>`
  });
  if (!ok) return;
  const res = await apFetch('/credentials/' + credId + '/reset-hwid', 'POST');
  if (res.success) {
    apToast('HWID reset successfully! Key unbound.', 'success');
    if (apActiveApp) {
      await apRenderAppUsers(apActiveApp);
    }
  } else {
    apToast(res.message || 'Failed to reset HWID', 'error');
  }
}

// ── 2. Generate Licenses Modal for Application ────────────────────────────────
function apOpenGenerateAppKeyModal(appId) {
  let modal = document.getElementById('ws-app-key-modal');
  if (!modal) {
    modal = document.createElement('div');
    modal.className = 'ap-modal-overlay hidden';
    modal.id = 'ws-app-key-modal';
    modal.innerHTML = `
      <div class="ap-modal" style="width:500px; max-width:calc(100vw - 32px); background:var(--ap-bg2); border:1px solid rgba(239,68,68,0.3); border-radius:16px;">
        <div class="ap-modal-hd" style="display:flex; justify-content:space-between; align-items:center; padding:20px 24px; border-bottom:1px solid var(--ap-border);">
          <div style="display:flex; align-items:center; gap:10px;">
            <div style="width:36px; height:36px; border-radius:10px; background:rgba(239,35,60,0.18); color:#ff4d6d; display:flex; align-items:center; justify-content:center;">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="18" height="18"><path d="M21 2l-2 2m-7.61 7.61a5.5 5.5 0 1 1-7.778 7.778 5.5 5.5 0 0 1 7.777-7.777zm0 0L15.5 7.5m0 0l3 3L22 7l-3-3m-3.5 3.5L19 4"/></svg>
            </div>
            <div>
              <h3 style="font-size:17px; font-weight:800; color:var(--ap-text);">Create a new license</h3>
              <p style="font-size:12px; color:var(--ap-muted2); margin-top:2px;">Produce custom masked redeemable license keys</p>
            </div>
          </div>
          <button class="ap-modal-close" onclick="apCloseModal('ws-app-key-modal')">&times;</button>
        </div>
        <div class="ap-modal-body" style="padding:22px 24px;">
          <input type="hidden" id="ws-new-key-appid"/>
          <div class="ap-field" style="margin-bottom:16px;">
            <label style="font-size:12px; font-weight:700; color:var(--ap-text); margin-bottom:6px; display:block;">License Amount *</label>
            <input type="number" id="ws-new-key-count" value="1" min="1" max="100" class="ap-input" style="width:100%; padding:10px 14px; font-size:13.5px; border-radius:10px; background:var(--ap-bg3); border:1px solid rgba(239,68,68,0.22); color:var(--ap-text);"/>
          </div>
          <div class="ap-field" style="margin-bottom:16px;">
            <label style="font-size:12px; font-weight:700; color:var(--ap-text); margin-bottom:6px; display:block;">License Mask *</label>
            <input type="text" id="ws-new-key-mask" value="******-******-******-******-******-******" placeholder="******-******-******-******-******-******" class="ap-input" style="width:100%; padding:10px 14px; font-size:13.5px; border-radius:10px; background:var(--ap-bg3); border:1px solid rgba(239,68,68,0.22); color:var(--ap-text);"/>
            <div style="display:flex; align-items:center; gap:20px; margin-top:8px;">
              <label style="display:flex; align-items:center; gap:8px; font-size:12.5px; color:var(--ap-muted); cursor:pointer;">
                <input type="checkbox" id="ws-new-key-lowercase" style="accent-color:#ef4444; width:16px; height:16px;"/> Lowercase Letters
              </label>
              <label style="display:flex; align-items:center; gap:8px; font-size:12.5px; color:var(--ap-muted); cursor:pointer;">
                <input type="checkbox" id="ws-new-key-uppercase" checked style="accent-color:#ef4444; width:16px; height:16px;"/> Uppercase Letters
              </label>
            </div>
          </div>
          <div class="ap-field" style="margin-bottom:16px;">
            <label style="font-size:12px; font-weight:700; color:var(--ap-text); margin-bottom:6px; display:block;">Expiry Duration *</label>
            <select id="ws-new-key-days" class="ap-select" style="width:100%; padding:10px 14px; font-size:13.5px; border-radius:10px; background:var(--ap-bg3); border:1px solid rgba(239,68,68,0.22); color:var(--ap-text);">
              <option value="1">1 Day</option>
              <option value="3">3 Days</option>
              <option value="7">7 Days</option>
              <option value="30" selected>30 Days (1 Month)</option>
              <option value="90">90 Days</option>
              <option value="365">365 Days (1 Year)</option>
              <option value="9999">Lifetime</option>
            </select>
          </div>
          <div class="ap-field" style="margin-bottom:20px;">
            <label style="font-size:12px; font-weight:700; color:var(--ap-text); margin-bottom:6px; display:block;">License Note (Optional)</label>
            <input type="text" id="ws-new-key-notes" placeholder="Batch note, reseller tag, etc." class="ap-input" style="width:100%; padding:10px 14px; font-size:13.5px; border-radius:10px; background:var(--ap-bg3); border:1px solid rgba(239,68,68,0.22); color:var(--ap-text);"/>
          </div>
          <div style="display:flex; justify-content:flex-end; gap:12px; margin-top:24px;">
            <button type="button" class="ap-btn" style="padding:10px 20px; font-size:13.5px; font-weight:600; background:#1e293b; color:#cbd5e1; border-radius:8px; border:none; cursor:pointer;" onclick="apCloseModal('ws-app-key-modal')">Cancel</button>
            <button type="button" class="ap-btn ap-btn-primary" style="padding:10px 24px; font-size:13.5px; font-weight:700; background:#2563eb; color:#fff; border-radius:8px; border:none; cursor:pointer;" onclick="apSubmitGenerateAppKey()">
              Create License
            </button>
          </div>
        </div>
      </div>
    `;
    document.body.appendChild(modal);
  }

  document.getElementById('ws-new-key-appid').value = appId;
  document.getElementById('ws-new-key-count').value = 1;
  document.getElementById('ws-new-key-mask').value = '******-******-******-******-******-******';
  document.getElementById('ws-new-key-uppercase').checked = true;
  document.getElementById('ws-new-key-lowercase').checked = false;
  document.getElementById('ws-new-key-days').value = '30';
  document.getElementById('ws-new-key-notes').value = '';
  apOpenModal('ws-app-key-modal');
}

async function apSubmitGenerateAppKey() {
  const appId = parseInt(document.getElementById('ws-new-key-appid')?.value) || (apActiveApp?.id);
  const count = parseInt(document.getElementById('ws-new-key-count')?.value) || 1;
  const days = parseInt(document.getElementById('ws-new-key-days')?.value) || 30;
  const mask = (document.getElementById('ws-new-key-mask')?.value || '').trim();
  const uppercase = document.getElementById('ws-new-key-uppercase')?.checked ?? true;
  const lowercase = document.getElementById('ws-new-key-lowercase')?.checked ?? false;
  const notes = (document.getElementById('ws-new-key-notes')?.value || '').trim();

  const res = await apFetch('/keys', 'POST', {
    application_id: appId,
    count,
    days,
    key_type: 'standard',
    mask,
    uppercase,
    lowercase,
    notes
  });

  if (res.success) {
    apToast(`${count} License key(s) generated successfully!`, 'success');
    apCloseModal('ws-app-key-modal');
    if (apActiveApp) {
      await apRenderAppLicenses(apActiveApp);
    }
    const createdKeys = res.keys || (Array.isArray(res.data) ? res.data : [res.data]);
    apShowGeneratedKeysModal(createdKeys, days);
  } else {
    apToast(res.message || 'Failed to generate keys', 'error');
  }
}

// ── Bulk & Single Generated Keys Result Modal (With 1-Click Copy) ──────────
function apShowGeneratedKeysModal(keys, days) {
  let modal = document.getElementById('ws-bulk-keys-modal');
  if (!modal) {
    modal = document.createElement('div');
    modal.className = 'ap-modal-overlay hidden';
    modal.id = 'ws-bulk-keys-modal';
    document.body.appendChild(modal);
  }

  const keyList = Array.isArray(keys) ? keys : [keys];
  const keyValues = keyList.map(k => (typeof k === 'object' ? (k.key_value || k.key || '') : String(k))).filter(Boolean);
  const allKeysText = keyValues.join('\n');

  if (keyValues.length === 1) {
    const singleKey = keyValues[0];
    modal.innerHTML = `
      <div class="ap-modal" style="width:480px; max-width:calc(100vw - 32px); background:var(--ap-bg2); border:1px solid rgba(239,68,68,0.35); border-radius:18px; box-shadow:0 14px 44px rgba(0,0,0,0.65);">
        <div class="ap-modal-hd" style="display:flex; justify-content:space-between; align-items:center; padding:20px 24px; border-bottom:1px solid var(--ap-border);">
          <div style="display:flex; align-items:center; gap:12px;">
            <div style="width:40px; height:40px; border-radius:12px; background:rgba(34,197,94,0.18); color:#22c55e; display:flex; align-items:center; justify-content:center;">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="22" height="22"><polyline points="20 6 9 17 4 12"/></svg>
            </div>
            <div>
              <h3 style="font-size:18px; font-weight:800; color:var(--ap-text);">License Key Generated</h3>
              <p style="font-size:12px; color:var(--ap-muted2); margin-top:2px;">Activation token is ready for use</p>
            </div>
          </div>
          <button class="ap-modal-close" onclick="apCloseModal('ws-bulk-keys-modal')">&times;</button>
        </div>

        <div class="ap-modal-body" style="padding:22px 24px;">
          <label style="font-size:11.5px; font-weight:700; color:var(--ap-muted2); text-transform:uppercase; letter-spacing:0.6px; display:block; margin-bottom:8px;">License Key</label>
          <div style="display:flex; align-items:center; justify-content:space-between; gap:12px; background:#080612; border:1px solid rgba(239,68,68,0.35); border-radius:14px; padding:14px 18px; margin-bottom:18px; box-shadow:0 4px 20px rgba(0,0,0,0.5);">
            <span style="font-family:var(--ap-mono); font-size:17.5px; font-weight:800; color:#a7f3d0; letter-spacing:1px;">${apEsc(singleKey)}</span>
            <button class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:5px 12px; font-size:12px; font-weight:700; border:1px solid rgba(239,68,68,0.3);" onclick="apCopy('${apAttr(singleKey)}')">
              📋 Copy
            </button>
          </div>

          <!-- Big Action Button -->
          <button class="ap-btn ap-btn-primary" style="width:100%; padding:13px; font-size:14.5px; font-weight:800; justify-content:center; box-shadow:0 0 25px rgba(239,68,68,0.4); margin-bottom:14px;" onclick="apCopy('${apAttr(singleKey)}')">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="16" height="16"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>
            📋 Copy License Key
          </button>

          <!-- Details Row -->
          <div style="display:flex; justify-content:space-between; align-items:center; background:rgba(255,255,255,0.03); border:1px solid rgba(255,255,255,0.07); border-radius:10px; padding:10px 14px; font-size:12.5px;">
            <div><span style="color:var(--ap-muted2);">Duration:</span> <strong style="color:#ffffff;">${days || 30} Days</strong></div>
            <div><span style="color:var(--ap-muted2);">Status:</span> <span class="ap-badge ap-badge-green" style="padding:2px 8px; font-size:11px;">Available</span></div>
          </div>
        </div>

        <div class="ap-modal-ft" style="padding:14px 24px; border-top:1px solid var(--ap-border); display:flex; justify-content:flex-end;">
          <button class="ap-btn ap-btn-secondary" style="padding:9px 22px; font-size:13px; font-weight:700;" onclick="apCloseModal('ws-bulk-keys-modal')">Done</button>
        </div>
      </div>
    `;
  } else {
    modal.innerHTML = `
      <div class="ap-modal" style="width:540px; max-width:calc(100vw - 32px); background:var(--ap-bg2); border:1px solid rgba(239,68,68,0.35); border-radius:18px; box-shadow:0 14px 44px rgba(0,0,0,0.65);">
        <div class="ap-modal-hd" style="display:flex; justify-content:space-between; align-items:center; padding:20px 24px; border-bottom:1px solid var(--ap-border);">
          <div style="display:flex; align-items:center; gap:12px;">
            <div style="width:40px; height:40px; border-radius:12px; background:rgba(34,197,94,0.18); color:#22c55e; display:flex; align-items:center; justify-content:center;">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="22" height="22"><polyline points="20 6 9 17 4 12"/></svg>
            </div>
            <div>
              <h3 style="font-size:18px; font-weight:800; color:var(--ap-text);">License Keys Generated</h3>
              <p style="font-size:12.5px; color:var(--ap-muted2); margin-top:2px;">
                Created <strong style="color:#22c55e;">${keyValues.length}</strong> license token${keyValues.length > 1 ? 's' : ''} (${days || 30} Days duration)
              </p>
            </div>
          </div>
          <button class="ap-modal-close" onclick="apCloseModal('ws-bulk-keys-modal')">&times;</button>
        </div>

        <div class="ap-modal-body" style="padding:22px 24px;">
          <div style="display:flex; gap:10px; margin-bottom:14px;">
            <button class="ap-btn ap-btn-primary" style="flex:1; padding:12px; font-size:14px; font-weight:800; justify-content:center; box-shadow:0 0 20px rgba(239,68,68,0.35);" onclick="
              navigator.clipboard.writeText(decodeURIComponent('${encodeURIComponent(allKeysText)}')).then(() => {
                apToast('📋 All ${keyValues.length} keys copied to clipboard!', 'success');
              }).catch(() => {
                apCopy(decodeURIComponent('${encodeURIComponent(allKeysText)}'));
              });
            ">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="16" height="16"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>
              📋 Copy All Keys (${keyValues.length})
            </button>
            <button class="ap-btn ap-btn-secondary" style="padding:12px 16px; font-size:13px; font-weight:700;" onclick="
              const blob = new Blob([decodeURIComponent('${encodeURIComponent(allKeysText)}')], { type: 'text/plain;charset=utf-8' });
              const url = URL.createObjectURL(blob);
              const a = document.createElement('a');
              a.href = url;
              a.download = 'license_keys_${Date.now()}.txt';
              a.click();
              URL.revokeObjectURL(url);
              apToast('Downloaded keys as .txt', 'info');
            ">
              💾 Download .txt
            </button>
          </div>

          <div style="margin-bottom:8px;">
            <label style="font-size:12px; font-weight:700; color:var(--ap-muted2); display:block; margin-bottom:6px;">All Generated Keys:</label>
            <textarea readonly style="width:100%; height:170px; padding:12px 14px; font-family:var(--ap-mono); font-size:13.5px; font-weight:700; line-height:1.7; border-radius:12px; background:var(--ap-bg3); border:1px solid rgba(239,68,68,0.25); color:#a7f3d0; resize:vertical; outline:none;" onclick="this.select()">${apEsc(allKeysText)}</textarea>
          </div>
          <small style="font-size:11.5px; color:var(--ap-muted2); display:block; text-align:center;">Click anywhere inside the box to select all, or click "Copy All Keys".</small>
        </div>

        <div class="ap-modal-ft" style="padding:14px 24px; border-top:1px solid var(--ap-border); display:flex; justify-content:flex-end;">
          <button class="ap-btn ap-btn-secondary" style="padding:9px 22px; font-size:13px; font-weight:700;" onclick="apCloseModal('ws-bulk-keys-modal')">Done</button>
        </div>
      </div>
    `;
  }

  apOpenModal('ws-bulk-keys-modal');
}

// ── Extend User Modal ────────────────────────────────────────────────
function apOpenExtendUserModal(credId, username) {
  let modal = document.getElementById('ws-extend-user-modal');
  if (!modal) {
    modal = document.createElement('div');
    modal.className = 'ap-modal-overlay hidden';
    modal.id = 'ws-extend-user-modal';
    document.body.appendChild(modal);
  }

  modal.innerHTML = `
    <div class="ap-modal" style="width:460px; max-width:calc(100vw - 32px); background:var(--ap-bg2); border:1px solid rgba(239,68,68,0.3); border-radius:18px; box-shadow:0 12px 40px rgba(0,0,0,0.6);">
      <div class="ap-modal-hd" style="display:flex; justify-content:space-between; align-items:center; padding:20px 24px; border-bottom:1px solid var(--ap-border);">
        <div style="display:flex; align-items:center; gap:10px;">
          <div style="width:38px; height:38px; border-radius:10px; background:rgba(239,35,60,0.18); color:#ff4d6d; display:flex; align-items:center; justify-content:center;">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="18" height="18"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
          </div>
          <div>
            <h3 style="font-size:17.5px; font-weight:800; color:var(--ap-text);">Extend User Time</h3>
            <p style="font-size:12px; color:var(--ap-muted2); margin-top:2px;">User: <span style="color:#ff4d6d; font-weight:700;">${apEsc(username)}</span></p>
          </div>
        </div>
        <button class="ap-modal-close" onclick="apCloseModal('ws-extend-user-modal')">&times;</button>
      </div>

      <div class="ap-modal-body" style="padding:22px 24px;">
        <input type="hidden" id="ws-extend-user-id" value="${credId}"/>
        
        <label style="font-size:12px; font-weight:700; color:#cbd5e1; margin-bottom:8px; display:block;">Quick Presets (+Days)</label>
        <div style="display:grid; grid-template-columns:repeat(3, 1fr); gap:8px; margin-bottom:16px;">
          <button type="button" class="ap-btn ap-btn-secondary" style="font-size:12.5px; padding:9px 6px; justify-content:center;" onclick="document.getElementById('ws-extend-user-days').value=1">+1 Day</button>
          <button type="button" class="ap-btn ap-btn-secondary" style="font-size:12.5px; padding:9px 6px; justify-content:center;" onclick="document.getElementById('ws-extend-user-days').value=7">+7 Days</button>
          <button type="button" class="ap-btn ap-btn-secondary" style="font-size:12.5px; padding:9px 6px; justify-content:center;" onclick="document.getElementById('ws-extend-user-days').value=30">+30 Days</button>
          <button type="button" class="ap-btn ap-btn-secondary" style="font-size:12.5px; padding:9px 6px; justify-content:center;" onclick="document.getElementById('ws-extend-user-days').value=60">+60 Days</button>
          <button type="button" class="ap-btn ap-btn-secondary" style="font-size:12.5px; padding:9px 6px; justify-content:center;" onclick="document.getElementById('ws-extend-user-days').value=90">+90 Days</button>
          <button type="button" class="ap-btn ap-btn-secondary" style="font-size:12.5px; padding:9px 6px; justify-content:center;" onclick="document.getElementById('ws-extend-user-days').value=365">+365 Days</button>
        </div>

        <div class="ap-field" style="margin-bottom:20px;">
          <label style="font-size:12px; font-weight:700; color:#cbd5e1; margin-bottom:6px; display:block;">Custom Days to Add</label>
          <input type="number" id="ws-extend-user-days" value="30" min="1" max="9999" class="ap-input" style="width:100% !important; padding:11px 14px !important; font-size:14px; border-radius:10px; background:var(--ap-bg3); border:1px solid rgba(239,68,68,0.22); color:var(--ap-text); outline:none;"/>
        </div>

        <button class="ap-btn ap-btn-primary" style="width:100%; padding:13px; font-size:14.5px; font-weight:700; justify-content:center;" onclick="apSubmitExtendUser()">
          Extend Subscription Time
        </button>
      </div>
    </div>
  `;
  apOpenModal('ws-extend-user-modal');
}

async function apSubmitExtendUser() {
  const credId = document.getElementById('ws-extend-user-id')?.value;
  const days = parseInt(document.getElementById('ws-extend-user-days')?.value) || 0;
  if (!credId || days < 1) {
    apToast('Please enter a valid number of days (≥ 1)', 'error');
    return;
  }
  const res = await apFetch('/credentials/' + credId + '/extend', 'POST', { days });
  if (res.success) {
    apToast(`User subscription extended by ${days} days!`, 'success');
    apCloseModal('ws-extend-user-modal');
    if (apActiveApp) {
      await apRenderAppUsers(apActiveApp);
    }
  } else {
    apToast(res.message || 'Failed to extend time', 'error');
  }
}

// ── Extend License Key Modal ─────────────────────────────────────────
function apOpenExtendKeyModal(keyId, keyValue) {
  let modal = document.getElementById('ws-extend-key-modal');
  if (!modal) {
    modal = document.createElement('div');
    modal.className = 'ap-modal-overlay hidden';
    modal.id = 'ws-extend-key-modal';
    document.body.appendChild(modal);
  }

  modal.innerHTML = `
    <div class="ap-modal" style="width:460px; max-width:calc(100vw - 32px); background:var(--ap-bg2); border:1px solid rgba(239,68,68,0.3); border-radius:18px; box-shadow:0 12px 40px rgba(0,0,0,0.6);">
      <div class="ap-modal-hd" style="display:flex; justify-content:space-between; align-items:center; padding:20px 24px; border-bottom:1px solid var(--ap-border);">
        <div style="display:flex; align-items:center; gap:10px;">
          <div style="width:38px; height:38px; border-radius:10px; background:rgba(239,35,60,0.18); color:#ff4d6d; display:flex; align-items:center; justify-content:center;">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="18" height="18"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
          </div>
          <div>
            <h3 style="font-size:17.5px; font-weight:800; color:var(--ap-text);">Extend License Duration</h3>
            <p style="font-size:12px; color:var(--ap-muted2); margin-top:2px;">Key: <span style="color:#ff4d6d; font-family:var(--ap-mono); font-weight:700;">${apEsc(keyValue)}</span></p>
          </div>
        </div>
        <button class="ap-modal-close" onclick="apCloseModal('ws-extend-key-modal')">&times;</button>
      </div>

      <div class="ap-modal-body" style="padding:22px 24px;">
        <input type="hidden" id="ws-extend-key-id" value="${keyId}"/>
        
        <label style="font-size:12px; font-weight:700; color:#cbd5e1; margin-bottom:8px; display:block;">Quick Presets (+Days)</label>
        <div style="display:grid; grid-template-columns:repeat(3, 1fr); gap:8px; margin-bottom:16px;">
          <button type="button" class="ap-btn ap-btn-secondary" style="font-size:12.5px; padding:9px 6px; justify-content:center;" onclick="document.getElementById('ws-extend-key-days').value=1">+1 Day</button>
          <button type="button" class="ap-btn ap-btn-secondary" style="font-size:12.5px; padding:9px 6px; justify-content:center;" onclick="document.getElementById('ws-extend-key-days').value=7">+7 Days</button>
          <button type="button" class="ap-btn ap-btn-secondary" style="font-size:12.5px; padding:9px 6px; justify-content:center;" onclick="document.getElementById('ws-extend-key-days').value=30">+30 Days</button>
          <button type="button" class="ap-btn ap-btn-secondary" style="font-size:12.5px; padding:9px 6px; justify-content:center;" onclick="document.getElementById('ws-extend-key-days').value=60">+60 Days</button>
          <button type="button" class="ap-btn ap-btn-secondary" style="font-size:12.5px; padding:9px 6px; justify-content:center;" onclick="document.getElementById('ws-extend-key-days').value=90">+90 Days</button>
          <button type="button" class="ap-btn ap-btn-secondary" style="font-size:12.5px; padding:9px 6px; justify-content:center;" onclick="document.getElementById('ws-extend-key-days').value=365">+365 Days</button>
        </div>

        <div class="ap-field" style="margin-bottom:20px;">
          <label style="font-size:12px; font-weight:700; color:#cbd5e1; margin-bottom:6px; display:block;">Custom Days to Add</label>
          <input type="number" id="ws-extend-key-days" value="30" min="1" max="9999" class="ap-input" style="width:100% !important; padding:11px 14px !important; font-size:14px; border-radius:10px; background:var(--ap-bg3); border:1px solid rgba(239,68,68,0.22); color:var(--ap-text); outline:none;"/>
        </div>

        <button class="ap-btn ap-btn-primary" style="width:100%; padding:13px; font-size:14.5px; font-weight:700; justify-content:center;" onclick="apSubmitExtendKey()">
          Extend License Duration
        </button>
      </div>
    </div>
  `;
  apOpenModal('ws-extend-key-modal');
}

async function apSubmitExtendKey() {
  const keyId = document.getElementById('ws-extend-key-id')?.value;
  const days = parseInt(document.getElementById('ws-extend-key-days')?.value) || 0;
  if (!keyId || days < 1) {
    apToast('Please enter a valid number of days (≥ 1)', 'error');
    return;
  }
  const res = await apFetch('/keys/' + keyId + '/extend', 'POST', { days });
  if (res.success) {
    apToast(`License duration extended by ${days} days!`, 'success');
    apCloseModal('ws-extend-key-modal');
    if (apActiveApp) {
      await apRenderAppLicenses(apActiveApp);
    }
  } else {
    apToast(res.message || 'Failed to extend license duration', 'error');
  }
}

async function apDeleteAppKey(keyId) {
  const ok = await apConfirm({
    title: 'Delete License Key',
    message: 'Are you sure you want to delete this license key? Any customer who has not redeemed it yet will not be able to activate.',
    confirmText: 'Delete Key',
    cancelText: 'Cancel',
    type: 'danger'
  });
  if (!ok) return;
  const res = await apFetch('/keys/' + keyId, 'DELETE');
  if (res.success) {
    apToast('License key deleted', 'success');
    if (apActiveApp) {
      await apRenderAppLicenses(apActiveApp);
    }
  } else {
    apToast(res.message || 'Failed to delete key', 'error');
  }
}

// ── 3. Team Access Modals for Dedicated Application ───────────────────────────
function apOpenAddTeamModal(appId) {
  let modal = document.getElementById('ws-app-team-modal');
  if (!modal) {
    modal = document.createElement('div');
    modal.className = 'ap-modal-overlay hidden';
    modal.id = 'ws-app-team-modal';
    modal.innerHTML = `
      <div class="ap-modal" style="width:500px; max-width:calc(100vw - 32px); background:var(--ap-bg2); border:1px solid rgba(239,68,68,0.3); border-radius:16px;">
        <div class="ap-modal-hd" style="display:flex; justify-content:space-between; align-items:center; padding:20px 24px; border-bottom:1px solid var(--ap-border);">
          <div style="display:flex; align-items:center; gap:10px;">
            <div style="width:36px; height:36px; border-radius:10px; background:rgba(239,35,60,0.18); color:#ff4d6d; display:flex; align-items:center; justify-content:center;">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="18" height="18"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>
            </div>
            <div>
              <h3 style="font-size:17px; font-weight:800; color:var(--ap-text);">Add Team Member</h3>
              <p style="font-size:12px; color:var(--ap-muted2); margin-top:2px;">Grant dedicated access exclusively to this app</p>
            </div>
          </div>
          <button class="ap-modal-close" onclick="apCloseModal('ws-app-team-modal')">&times;</button>
        </div>
        <div class="ap-modal-body" style="padding:22px 24px;">
          <input type="hidden" id="ws-team-appid"/>
          <div class="ap-field" style="margin-bottom:16px;">
            <label style="font-size:12px; font-weight:700; color:var(--ap-text); margin-bottom:6px; display:block;">Username *</label>
            <input type="text" id="ws-team-username" placeholder="developer_alex" class="ap-input" style="width:100%; padding:10px 14px; font-size:13.5px; border-radius:10px; background:var(--ap-bg3); border:1px solid rgba(239,68,68,0.22); color:var(--ap-text);"/>
          </div>
          <div class="ap-field" style="margin-bottom:16px;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
              <label style="font-size:12px; font-weight:700; color:var(--ap-text);">Password *</label>
              <button type="button" class="ap-btn ap-btn-ghost ap-btn-sm" style="font-size:11px; padding:2px 8px;" onclick="document.getElementById('ws-team-password').value = Math.random().toString(36).slice(-8) + Math.random().toString(36).slice(-4);">Generate</button>
            </div>
            <input type="text" id="ws-team-password" placeholder="Enter password for team member" class="ap-input" style="width:100%; padding:10px 14px; font-size:13.5px; border-radius:10px; background:var(--ap-bg3); border:1px solid rgba(239,68,68,0.22); color:var(--ap-text);"/>
          </div>
          <div class="ap-field" style="margin-bottom:18px;">
            <label style="font-size:12px; font-weight:700; color:var(--ap-text); margin-bottom:6px; display:block;">Role Title</label>
            <input type="text" id="ws-team-role" value="Developer" placeholder="e.g. Developer, Support, Manager" class="ap-input" style="width:100%; padding:10px 14px; font-size:13.5px; border-radius:10px; background:var(--ap-bg3); border:1px solid rgba(239,68,68,0.22); color:var(--ap-text);"/>
          </div>
          <div class="ap-field" style="margin-bottom:22px;">
            <label style="font-size:12px; font-weight:700; color:var(--ap-text); margin-bottom:8px; display:block;">App Permissions</label>
            <div style="background:var(--ap-bg3); border:1px solid rgba(239,68,68,0.18); border-radius:10px; padding:12px 16px; display:grid; grid-template-columns:1fr 1fr; gap:10px;">
              <label style="display:flex; align-items:center; gap:8px; font-size:13px; color:var(--ap-text); cursor:pointer;">
                <input type="checkbox" id="ws-perm-users" checked/> Users
              </label>
              <label style="display:flex; align-items:center; gap:8px; font-size:13px; color:var(--ap-text); cursor:pointer;">
                <input type="checkbox" id="ws-perm-keys" checked/> Licenses
              </label>
              <label style="display:flex; align-items:center; gap:8px; font-size:13px; color:var(--ap-text); cursor:pointer;">
                <input type="checkbox" id="ws-perm-docs" checked/> API & Docs
              </label>
              <label style="display:flex; align-items:center; gap:8px; font-size:13px; color:var(--ap-text); cursor:pointer;">
                <input type="checkbox" id="ws-perm-settings"/> Settings
              </label>
            </div>
            <small style="color:var(--ap-muted2); font-size:11.5px; margin-top:6px; display:block;">They will only be able to view and manage the permissions selected above.</small>
          </div>
          <button class="ap-btn ap-btn-primary" style="width:100%; padding:12px; font-size:14px; font-weight:700; justify-content:center;" onclick="apSubmitAddTeam()">
            Add Team Member
          </button>
        </div>
      </div>
    `;
    document.body.appendChild(modal);
  }

  document.getElementById('ws-team-appid').value = appId;
  document.getElementById('ws-team-username').value = '';
  document.getElementById('ws-team-password').value = Math.random().toString(36).slice(-8) + Math.random().toString(36).slice(-4);
  document.getElementById('ws-team-role').value = 'Developer';
  document.getElementById('ws-perm-users').checked = true;
  document.getElementById('ws-perm-keys').checked = true;
  document.getElementById('ws-perm-docs').checked = true;
  document.getElementById('ws-perm-settings').checked = false;
  apOpenModal('ws-app-team-modal');
}

async function apSubmitAddTeam() {
  const appId = parseInt(document.getElementById('ws-team-appid')?.value) || (apActiveApp?.id);
  const username = (document.getElementById('ws-team-username')?.value || '').trim();
  const password = (document.getElementById('ws-team-password')?.value || '').trim();
  const role_title = (document.getElementById('ws-team-role')?.value || 'Developer').trim();

  if (!username || !password) {
    apToast('Username and password are required', 'error');
    return;
  }

  const perms = [];
  if (document.getElementById('ws-perm-users')?.checked) perms.push('users');
  if (document.getElementById('ws-perm-keys')?.checked) perms.push('keys');
  if (document.getElementById('ws-perm-docs')?.checked) perms.push('docs');
  if (document.getElementById('ws-perm-settings')?.checked) perms.push('settings');
  const permissions = perms.join(',') || 'docs';

  const res = await apFetch('/applications/' + appId + '/team', 'POST', {
    username,
    password,
    role_title,
    permissions
  });

  if (res.success) {
    apToast('Team member added successfully!', 'success');
    apCloseModal('ws-app-team-modal');
    if (apActiveApp) {
      await apRenderAppTeam(apActiveApp);
    }
  } else {
    apToast(res.message || 'Failed to add team member', 'error');
  }
}

function apOpenEditTeamModal(appId, memberId, username, roleTitle, permsStr) {
  let modal = document.getElementById('ws-edit-team-modal');
  if (!modal) {
    modal = document.createElement('div');
    modal.className = 'ap-modal-overlay hidden';
    modal.id = 'ws-edit-team-modal';
    modal.innerHTML = `
      <div class="ap-modal" style="width:480px; max-width:calc(100vw - 32px); background:var(--ap-bg2); border:1px solid rgba(239,68,68,0.3); border-radius:16px;">
        <div class="ap-modal-hd" style="display:flex; justify-content:space-between; align-items:center; padding:20px 24px; border-bottom:1px solid var(--ap-border);">
          <h3 style="font-size:17px; font-weight:800; color:var(--ap-text);" id="ws-edit-team-title">Edit Team Member</h3>
          <button class="ap-modal-close" onclick="apCloseModal('ws-edit-team-modal')">&times;</button>
        </div>
        <div class="ap-modal-body" style="padding:22px 24px;">
          <input type="hidden" id="ws-edit-team-appid"/>
          <input type="hidden" id="ws-edit-team-memid"/>
          <div class="ap-field" style="margin-bottom:16px;">
            <label style="font-size:12px; font-weight:700; color:var(--ap-text); margin-bottom:6px; display:block;">Username</label>
            <input type="text" id="ws-edit-team-username" disabled style="width:100%; padding:10px 14px; font-size:13.5px; border-radius:10px; background:var(--ap-bg3); border:1px solid var(--ap-border); color:var(--ap-muted2); opacity:0.7; cursor:not-allowed;"/>
          </div>
          <div class="ap-field" style="margin-bottom:16px;">
            <label style="font-size:12px; font-weight:700; color:var(--ap-text); margin-bottom:6px; display:block;">Role Title</label>
            <input type="text" id="ws-edit-team-role" class="ap-input" style="width:100%; padding:10px 14px; font-size:13.5px; border-radius:10px; background:var(--ap-bg3); border:1px solid rgba(239,68,68,0.22); color:var(--ap-text);"/>
          </div>
          <div class="ap-field" style="margin-bottom:16px;">
            <label style="font-size:12px; font-weight:700; color:var(--ap-text); margin-bottom:6px; display:block;">Change Password</label>
            <input type="password" id="ws-edit-team-pass" placeholder="Leave empty to keep existing password" class="ap-input" style="width:100%; padding:10px 14px; font-size:13.5px; border-radius:10px; background:var(--ap-bg3); border:1px solid rgba(239,68,68,0.22); color:var(--ap-text);"/>
          </div>
          <div class="ap-field" style="margin-bottom:22px;">
            <label style="font-size:12px; font-weight:700; color:var(--ap-text); margin-bottom:8px; display:block;">App Permissions</label>
            <div style="background:var(--ap-bg3); border:1px solid rgba(239,68,68,0.18); border-radius:10px; padding:12px 16px; display:grid; grid-template-columns:1fr 1fr; gap:10px;">
              <label style="display:flex; align-items:center; gap:8px; font-size:13px; color:var(--ap-text); cursor:pointer;">
                <input type="checkbox" id="ws-edit-perm-users"/> Users
              </label>
              <label style="display:flex; align-items:center; gap:8px; font-size:13px; color:var(--ap-text); cursor:pointer;">
                <input type="checkbox" id="ws-edit-perm-keys"/> Licenses
              </label>
              <label style="display:flex; align-items:center; gap:8px; font-size:13px; color:var(--ap-text); cursor:pointer;">
                <input type="checkbox" id="ws-edit-perm-docs"/> API & Docs
              </label>
              <label style="display:flex; align-items:center; gap:8px; font-size:13px; color:var(--ap-text); cursor:pointer;">
                <input type="checkbox" id="ws-edit-perm-settings"/> Settings
              </label>
            </div>
          </div>
          <button class="ap-btn ap-btn-primary" style="width:100%; padding:12px; font-size:14px; font-weight:700; justify-content:center;" onclick="apSubmitEditTeam()">
            Save Changes
          </button>
        </div>
      </div>
    `;
    document.body.appendChild(modal);
  }

  document.getElementById('ws-edit-team-appid').value = appId;
  document.getElementById('ws-edit-team-memid').value = memberId;
  document.getElementById('ws-edit-team-username').value = username;
  document.getElementById('ws-edit-team-role').value = roleTitle || 'Developer';
  document.getElementById('ws-edit-team-pass').value = '';

  const perms = (permsStr || '').toLowerCase();
  document.getElementById('ws-edit-perm-users').checked = perms.includes('users') || perms.includes('all');
  document.getElementById('ws-edit-perm-keys').checked = perms.includes('keys') || perms.includes('license') || perms.includes('all');
  document.getElementById('ws-edit-perm-docs').checked = perms.includes('docs') || perms.includes('api') || perms.includes('all');
  document.getElementById('ws-edit-perm-settings').checked = perms.includes('settings') || perms.includes('all');

  apOpenModal('ws-edit-team-modal');
}

async function apSubmitEditTeam() {
  const appId = parseInt(document.getElementById('ws-edit-team-appid')?.value) || (apActiveApp?.id);
  const memberId = parseInt(document.getElementById('ws-edit-team-memid')?.value);
  const role_title = (document.getElementById('ws-edit-team-role')?.value || 'Developer').trim();
  const password = (document.getElementById('ws-edit-team-pass')?.value || '');

  const perms = [];
  if (document.getElementById('ws-edit-perm-users')?.checked) perms.push('users');
  if (document.getElementById('ws-edit-perm-keys')?.checked) perms.push('keys');
  if (document.getElementById('ws-edit-perm-docs')?.checked) perms.push('docs');
  if (document.getElementById('ws-edit-perm-settings')?.checked) perms.push('settings');
  const permissions = perms.join(',') || 'docs';

  const body = { role_title, permissions };
  if (password) body.password = password;

  const res = await apFetch('/applications/' + appId + '/team/' + memberId, 'PUT', body);
  if (res.success) {
    apToast('Team member updated successfully!', 'success');
    apCloseModal('ws-edit-team-modal');
    if (apActiveApp) {
      await apRenderAppTeam(apActiveApp);
    }
  } else {
    apToast(res.message || 'Failed to update team member', 'error');
  }
}

async function apDeleteTeamMember(appId, memberId) {
  const ok = await apConfirm({
    title: 'Remove Team Member',
    message: 'Are you sure you want to remove this team member? They will lose access to this application.',
    confirmText: 'Remove Member',
    cancelText: 'Cancel',
    type: 'danger'
  });
  if (!ok) return;
  const res = await apFetch('/applications/' + appId + '/team/' + memberId, 'DELETE');
  if (res.success) {
    apToast('Team member removed', 'success');
    if (apActiveApp) {
      await apRenderAppTeam(apActiveApp);
    }
  } else {
    apToast(res.message || 'Failed to remove team member', 'error');
  }
}



// ════════════════════════════════════════════════════════════════════════════════
// ── SYSTEM: GLOBAL TEAM ACCESS MANAGEMENT ───────────────────────────────────────
// ════════════════════════════════════════════════════════════════════════════════

let apGlobalTeamList = [];
let apAllAppsForTeam = [];

async function apTeam() {
  const content = document.getElementById('ap-content');
  if (!content) return;
  content.innerHTML = '<div class="ap-loading"><div class="ap-spinner"></div></div>';

  const [tr, ar] = await Promise.all([
    apFetch('/team'),
    apFetch('/applications')
  ]);

  if (tr && tr.team_locked) {
    content.innerHTML = `
      <div class="ap-card" style="padding:36px 26px; text-align:center; border:1px solid rgba(239,35,60,0.4);">
        <div style="font-size:18px; font-weight:800; color:#fff; margin-bottom:8px;">Team Management Locked</div>
        <p style="font-size:13.5px; color:var(--ap-muted); max-width:520px; margin:0 auto 18px;">
          ${apEsc(tr.message || 'Team Management is not included in Free Trial. Upgrade to Developer Plan (₹150/30d) or Seller Plan (₹399/30d).')}
        </p>
        <div style="display:flex;gap:10px;justify-content:center;flex-wrap:wrap;"><button class="ap-btn ap-btn-primary" onclick="apNav('plans', document.getElementById('ap-nav-plans'))">Buy Plan →</button><button class="ap-btn ap-btn-ghost" onclick="apNav('tickets', document.getElementById('ap-nav-tickets'))">Open Buy Ticket</button></div>
      </div>`;
    return;
  }

  const team = tr.data || [];
  apGlobalTeamList = team;
  const apps = ar.data || [];
  apAllAppsForTeam = apps;

  content.innerHTML = `
    <div class="app-ws-container">
      <!-- Team Access Header Banner -->
      <div class="app-ws-header" style="margin-bottom:24px;">
        <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:20px;">
          <div class="app-ws-identity">
            <div class="app-ws-icon" style="background:linear-gradient(135deg, #0ea5e9, #38bdf8 50%, #818cf8); box-shadow:0 8px 30px rgba(56,189,248,0.4);">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="36" height="36"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>
            </div>
            <div>
              <div class="app-ws-title">Team Access &amp; Staff</div>
              <p style="font-size:14px; color:var(--ap-muted2); margin-top:6px; line-height:1.4;">
                Create staff, managers, and developer sub-accounts with custom application assignments and granular role privileges.
              </p>
            </div>
          </div>
          <button class="ap-btn ap-btn-primary" style="padding:12px 24px; font-size:14.5px; font-weight:700; display:flex; align-items:center; gap:8px;" onclick="apOpenAddGlobalTeamModal()">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="18" height="18"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
            Add Team Member
          </button>
        </div>
      </div>

      <!-- Team Members Card & Table -->
      <div class="ap-card" style="margin:0; padding:28px 32px; border-radius:18px;">
        <!-- Compact Search & Stats -->
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:22px; gap:16px; flex-wrap:wrap;">
          <div style="position:relative; width:340px; max-width:100%;">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="15" height="15" style="position:absolute; left:14px; top:50%; transform:translateY(-50%); color:var(--ap-muted2); pointer-events:none;"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
            <input type="text" id="ws-team-search" placeholder="Search team members..." style="width:100%; padding:10px 14px 10px 38px; font-size:13px; border-radius:10px; background:var(--ap-bg3); border:1px solid rgba(239,68,68,0.25); color:var(--ap-text); outline:none;" oninput="apFilterGlobalTeamTable()"/>
          </div>
          <div style="font-size:13px; color:var(--ap-muted2); font-weight:600;" id="ws-team-count-tag">
            ${team.length} ${team.length === 1 ? 'member' : 'members'} registered
          </div>
        </div>

        <!-- Table -->
        <div style="overflow-x:auto;">
          <table class="ap-table" id="ws-team-global-table" style="font-size:13.5px;">
            <thead>
              <tr>
                <th style="padding:14px 18px;">Staff Member</th>
                <th style="padding:14px 18px;">Role Title</th>
                <th style="padding:14px 18px;">Assigned Application(s)</th>
                <th style="padding:14px 18px;">Granted Permissions</th>
                <th style="padding:14px 18px;">Created Date</th>
                <th style="padding:14px 18px; text-align:right;">Actions</th>
              </tr>
            </thead>
            <tbody>
              ${team.length === 0 ? `
                <tr><td colspan="6" class="ap-empty" style="text-align:center; padding:48px 20px; font-size:14px;">No team members created yet. Click "Add Team Member" above to create sub-accounts with custom app access.</td></tr>
              ` : team.map(m => {
                const perms = (m.permissions || 'users,keys,docs').split(',').map(p => p.trim());
                const permLabels = { users: 'Users', keys: 'Licenses', docs: 'API Docs', settings: 'Settings' };
                const appsAssigned = m.assigned_apps || [];
                return `
                  <tr data-username="${apAttr(m.username)}" data-role="${apAttr(m.role_title)}">
                    <td style="padding:16px 18px;">
                      <div style="display:flex; align-items:center; gap:12px;">
                        <div style="width:36px; height:36px; border-radius:10px; background:linear-gradient(135deg, rgba(255, 59, 92, 0.9), rgba(185, 16, 44, 0.9)); color:#fff; display:flex; align-items:center; justify-content:center; font-weight:800; font-size:14px;">
                          ${(m.username[0] || 'T').toUpperCase()}
                        </div>
                        <div>
                          <strong style="font-size:14.5px; color:#ffffff; display:block;">${apEsc(m.username)}</strong>
                          <span style="font-size:11.5px; color:var(--ap-muted2);">Sub-account</span>
                        </div>
                      </div>
                    </td>
                    <td style="padding:16px 18px;">
                      <span class="team-role-tag" style="background:rgba(56,189,248,0.14); color:#38bdf8; border:1px solid rgba(56,189,248,0.3); padding:4px 12px; border-radius:8px; font-size:12px; font-weight:700;">
                        ${apEsc(m.role_title || 'Developer')}
                      </span>
                    </td>
                    <td style="padding:16px 18px;">
                      <div style="display:flex; gap:6px; flex-wrap:wrap; max-width:320px;">
                        ${appsAssigned.length === 0 ? `
                          <span style="font-size:12px; color:var(--ap-muted2);">None</span>
                        ` : appsAssigned.map(a => `
                          <span style="background:rgba(239,35,60,0.18); color:#ff4d6d; border:1px solid rgba(239,68,68,0.3); padding:3px 9px; border-radius:6px; font-size:12px; font-weight:600;">
                            ${apEsc(a.name)}
                          </span>
                        `).join('')}
                      </div>
                    </td>
                    <td style="padding:16px 18px;">
                      <div style="display:flex; gap:6px; flex-wrap:wrap;">
                        ${perms.map(p => `
                          <span class="perm-pill" style="background:rgba(34,197,94,0.15); color:#22c55e; border:1px solid rgba(34,197,94,0.3); padding:3px 9px; border-radius:6px; font-size:11.5px; font-weight:600;">
                            ${permLabels[p] || p}
                          </span>
                        `).join('')}
                      </div>
                    </td>
                    <td style="padding:16px 18px; font-size:12.5px; color:var(--ap-muted2);">${apEsc(m.created_at || '—')}</td>
                    <td style="padding:16px 18px; text-align:right;">
                      <button class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:6px 14px; font-size:12px; font-weight:700;" onclick="apOpenEditGlobalTeamModal(${m.id})">
                        Edit
                      </button>
                      <button class="ap-btn ap-btn-danger ap-btn-sm" style="margin-left:6px; padding:6px 14px; font-size:12px; font-weight:700;" onclick="apDeleteGlobalTeamMember(${m.id})">
                        Remove
                      </button>
                    </td>
                  </tr>
                `;
              }).join('')}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;
}

function apFilterGlobalTeamTable() {
  const query = (document.getElementById('ws-team-search')?.value || '').toLowerCase().trim();
  const rows = document.querySelectorAll('#ws-team-global-table tbody tr');
  let visible = 0;
  rows.forEach(tr => {
    const user = (tr.getAttribute('data-username') || '').toLowerCase();
    const role = (tr.getAttribute('data-role') || '').toLowerCase();
    const match = !query || user.includes(query) || role.includes(query);
    tr.style.display = match ? '' : 'none';
    if (match) visible++;
  });
  const tag = document.getElementById('ws-team-count-tag');
  if (tag) tag.textContent = `${visible} ${visible === 1 ? 'member' : 'members'} found`;
}

function apOpenAddGlobalTeamModal() {
  let modal = document.getElementById('global-team-modal');
  if (!modal) {
    modal = document.createElement('div');
    modal.className = 'ap-modal-overlay hidden';
    modal.id = 'global-team-modal';
    document.body.appendChild(modal);
  }

  const apps = apAllAppsForTeam || [];

  modal.innerHTML = `
    <div class="ap-modal" style="width:520px; max-width:calc(100vw - 32px); background:var(--ap-bg2); border:1px solid rgba(239,68,68,0.32); border-radius:18px; box-shadow:0 12px 40px rgba(0,0,0,0.6);">
      <div class="ap-modal-hd" style="display:flex; justify-content:space-between; align-items:center; padding:20px 26px; border-bottom:1px solid var(--ap-border);">
        <div style="display:flex; align-items:center; gap:12px;">
          <div style="width:40px; height:40px; border-radius:12px; background:linear-gradient(135deg, #0ea5e9, #38bdf8); color:#fff; display:flex; align-items:center; justify-content:center; box-shadow:0 4px 16px rgba(56,189,248,0.35);">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="20" height="20"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>
          </div>
          <div>
            <h3 style="font-size:18px; font-weight:800; color:var(--ap-text);">Add Team Member</h3>
            <p style="font-size:12px; color:var(--ap-muted2); margin-top:2px;">Create staff credentials with custom app assignments</p>
          </div>
        </div>
        <button class="ap-modal-close" onclick="apCloseModal('global-team-modal')">&times;</button>
      </div>

      <div class="ap-modal-body" style="padding:22px 26px;">
        <!-- Username -->
        <div style="margin-bottom:16px;">
          <label style="display:block; font-size:12px; font-weight:700; color:#cbd5e1; margin-bottom:6px;">Username *</label>
          <input type="text" id="gt-username" placeholder="e.g. staff_alex" class="ap-input" style="width:100% !important; padding:11px 14px !important; font-size:13.5px; border-radius:10px; background:var(--ap-bg3); border:1px solid rgba(239,68,68,0.22); color:var(--ap-text); outline:none;"/>
        </div>

        <!-- Password (Empty by default with Corner Generate button) -->
        <div style="margin-bottom:16px;">
          <label style="display:block; font-size:12px; font-weight:700; color:#cbd5e1; margin-bottom:6px;">Password *</label>
          <div style="position:relative; display:flex; align-items:center;">
            <input type="text" id="gt-password" value="" placeholder="Type password, or click Generate →" class="ap-input" style="width:100% !important; padding:11px 110px 11px 14px !important; font-size:13.5px; border-radius:10px; background:var(--ap-bg3); border:1px solid rgba(239,68,68,0.22); color:var(--ap-text); font-family:var(--ap-mono); outline:none;"/>
            <button type="button" class="input-corner-btn" onclick="
              const pass = Math.random().toString(36).slice(-8) + Math.random().toString(36).slice(-4);
              document.getElementById('gt-password').value = pass;
              apToast('Random password generated', 'info');
            ">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="12" height="12"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
              Generate
            </button>
          </div>
          <small style="font-size:11.5px; color:var(--ap-muted2); margin-top:4px; display:block;">You can type your own password manually, or click Generate.</small>
        </div>

        <!-- Role Title -->
        <div style="margin-bottom:18px;">
          <label style="display:block; font-size:12px; font-weight:700; color:#cbd5e1; margin-bottom:6px;">Role Title</label>
          <input type="text" id="gt-role" value="Developer" placeholder="e.g. Support Staff, Moderator, Developer" class="ap-input" style="width:100% !important; padding:11px 14px !important; font-size:13.5px; border-radius:10px; background:var(--ap-bg3); border:1px solid rgba(239,68,68,0.22); color:var(--ap-text); outline:none;"/>
        </div>

        <!-- Application Access (Clean Paired Checkboxes) -->
        <div style="margin-bottom:18px;">
          <label style="display:block; font-size:12px; font-weight:700; color:#cbd5e1; margin-bottom:8px;">Application Access</label>
          <div style="background:var(--ap-bg3); border:1px solid rgba(239,68,68,0.22); border-radius:12px; padding:12px; max-height:165px; overflow-y:auto; display:flex; flex-direction:column; gap:8px;">
            <label class="team-checkbox-item" style="background:rgba(239,35,60,0.14) !important; border-color:rgba(239,68,68,0.35) !important;">
              <input type="checkbox" id="gt-app-all" checked onchange="
                const checked = this.checked;
                document.querySelectorAll('.gt-app-item').forEach(cb => { cb.checked = checked; cb.disabled = checked; });
              "/>
              <div class="team-checkbox-label" style="color:#ff4d6d !important; font-weight:700 !important;">
                <span>All Current &amp; Future Applications</span>
              </div>
            </label>
            ${apps.map(a => `
              <label class="team-checkbox-item">
                <input type="checkbox" class="gt-app-item" value="${a.id}" checked disabled/>
                <div class="team-checkbox-label">
                  <span style="color:#ffffff;">${apEsc(a.name)}</span>
                  <span style="font-size:11px; color:#94a3b8; font-family:var(--ap-mono); background:rgba(255,255,255,0.06); padding:2px 7px; border-radius:5px;">ID: ${apEsc(a.app_id || a.id)}</span>
                </div>
              </label>
            `).join('')}
          </div>
          <small style="font-size:11.5px; color:var(--ap-muted2); margin-top:5px; display:block;">Uncheck "All Applications" if you want to assign access to specific app(s) only.</small>
        </div>

        <!-- Granted Privileges (Clean 2x2 Paired Grid) -->
        <div style="margin-bottom:22px;">
          <label style="display:block; font-size:12px; font-weight:700; color:#cbd5e1; margin-bottom:8px;">Granted Privileges</label>
          <div style="display:grid; grid-template-columns:1fr 1fr; gap:10px;">
            <label class="team-checkbox-item">
              <input type="checkbox" id="gt-perm-users" checked/>
              <div class="team-checkbox-label">Manage Users</div>
            </label>
            <label class="team-checkbox-item">
              <input type="checkbox" id="gt-perm-keys" checked/>
              <div class="team-checkbox-label">Manage Licenses</div>
            </label>
            <label class="team-checkbox-item">
              <input type="checkbox" id="gt-perm-docs" checked/>
              <div class="team-checkbox-label">API &amp; Docs</div>
            </label>
            <label class="team-checkbox-item">
              <input type="checkbox" id="gt-perm-settings"/>
              <div class="team-checkbox-label">App Settings</div>
            </label>
          </div>
        </div>

        <button class="ap-btn ap-btn-primary" style="width:100%; padding:13px; font-size:14.5px; font-weight:700; justify-content:center;" onclick="apSubmitAddGlobalTeam()">
          Create Team Member Account
        </button>
      </div>
    </div>
  `;

  document.getElementById('gt-username').value = '';
  document.getElementById('gt-password').value = '';
  apOpenModal('global-team-modal');
}

async function apSubmitAddGlobalTeam() {
  const username = (document.getElementById('gt-username')?.value || '').trim();
  const password = (document.getElementById('gt-password')?.value || '').trim();
  const role_title = (document.getElementById('gt-role')?.value || 'Developer').trim();

  if (!username || !password) {
    apToast('Username and password are required', 'error');
    return;
  }

  // Application assignment
  let assigned_app_ids = 'all';
  const isAllApps = document.getElementById('gt-app-all')?.checked;
  if (!isAllApps) {
    const selected = [];
    document.querySelectorAll('.gt-app-item:checked').forEach(cb => selected.push(cb.value));
    if (selected.length === 0) {
      apToast('Please select at least one application to assign', 'error');
      return;
    }
    assigned_app_ids = selected.join(',');
  }

  // Permissions
  const perms = [];
  if (document.getElementById('gt-perm-users')?.checked) perms.push('users');
  if (document.getElementById('gt-perm-keys')?.checked) perms.push('keys');
  if (document.getElementById('gt-perm-docs')?.checked) perms.push('docs');
  if (document.getElementById('gt-perm-settings')?.checked) perms.push('settings');
  const permissions = perms.join(',') || 'docs';

  const res = await apFetch('/team', 'POST', {
    username,
    password,
    role_title,
    permissions,
    assigned_app_ids
  });

  if (res.success) {
    apToast('Team member added successfully!', 'success');
    apCloseModal('global-team-modal');
    await apTeam();
  } else {
    apToast(res.message || 'Failed to add team member', 'error');
  }
}

function apOpenEditGlobalTeamModal(memberId) {
  const member = (apGlobalTeamList || []).find(m => m.id === memberId);
  if (!member) {
    apToast('Member not found', 'error');
    return;
  }

  let modal = document.getElementById('global-team-edit-modal');
  if (!modal) {
    modal = document.createElement('div');
    modal.className = 'ap-modal-overlay hidden';
    modal.id = 'global-team-edit-modal';
    document.body.appendChild(modal);
  }

  const apps = apAllAppsForTeam || [];
  const assignedStr = (member.assigned_app_ids || 'all').toLowerCase();
  const isAll = assignedStr === 'all' || !assignedStr;
  const assignedList = assignedStr.split(',').map(s => s.trim());
  const permsStr = (member.permissions || 'users,keys,docs').toLowerCase();

  modal.innerHTML = `
    <div class="ap-modal" style="width:520px; max-width:calc(100vw - 32px); background:var(--ap-bg2); border:1px solid rgba(239,68,68,0.32); border-radius:18px; box-shadow:0 12px 40px rgba(0,0,0,0.6);">
      <div class="ap-modal-hd" style="display:flex; justify-content:space-between; align-items:center; padding:20px 26px; border-bottom:1px solid var(--ap-border);">
        <h3 style="font-size:18px; font-weight:800; color:var(--ap-text);">Edit Team Member</h3>
        <button class="ap-modal-close" onclick="apCloseModal('global-team-edit-modal')">&times;</button>
      </div>

      <div class="ap-modal-body" style="padding:22px 26px;">
        <input type="hidden" id="gt-edit-id" value="${member.id}"/>

        <!-- Username (Readonly) -->
        <div style="margin-bottom:16px;">
          <label style="display:block; font-size:12px; font-weight:700; color:#cbd5e1; margin-bottom:6px;">Username</label>
          <input type="text" value="${apEsc(member.username)}" disabled style="width:100% !important; padding:11px 14px !important; font-size:13.5px; border-radius:10px; background:var(--ap-bg3); border:1px solid var(--ap-border); color:var(--ap-muted2); opacity:0.75; cursor:not-allowed;"/>
        </div>

        <!-- Role Title -->
        <div style="margin-bottom:16px;">
          <label style="display:block; font-size:12px; font-weight:700; color:#cbd5e1; margin-bottom:6px;">Role Title</label>
          <input type="text" id="gt-edit-role" value="${apAttr(member.role_title || 'Developer')}" class="ap-input" style="width:100% !important; padding:11px 14px !important; font-size:13.5px; border-radius:10px; background:var(--ap-bg3); border:1px solid rgba(239,68,68,0.22); color:var(--ap-text); outline:none;"/>
        </div>

        <!-- New Password (Optional with Corner Generate button) -->
        <div style="margin-bottom:18px;">
          <label style="display:block; font-size:12px; font-weight:700; color:#cbd5e1; margin-bottom:6px;">Update Password</label>
          <div style="position:relative; display:flex; align-items:center;">
            <input type="text" id="gt-edit-pass" value="" placeholder="Leave blank to keep current, or type new →" class="ap-input" style="width:100% !important; padding:11px 110px 11px 14px !important; font-size:13.5px; border-radius:10px; background:var(--ap-bg3); border:1px solid rgba(239,68,68,0.22); color:var(--ap-text); font-family:var(--ap-mono); outline:none;"/>
            <button type="button" class="input-corner-btn" onclick="
              const pass = Math.random().toString(36).slice(-8) + Math.random().toString(36).slice(-4);
              document.getElementById('gt-edit-pass').value = pass;
              apToast('New random password generated', 'info');
            ">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" width="12" height="12"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
              Generate
            </button>
          </div>
        </div>

        <!-- Application Access (Clean Paired Checkboxes) -->
        <div style="margin-bottom:18px;">
          <label style="display:block; font-size:12px; font-weight:700; color:#cbd5e1; margin-bottom:8px;">Application Access</label>
          <div style="background:var(--ap-bg3); border:1px solid rgba(239,68,68,0.22); border-radius:12px; padding:12px; max-height:165px; overflow-y:auto; display:flex; flex-direction:column; gap:8px;">
            <label class="team-checkbox-item" style="background:rgba(239,35,60,0.14) !important; border-color:rgba(239,68,68,0.35) !important;">
              <input type="checkbox" id="gt-edit-app-all" ${isAll ? 'checked' : ''} onchange="
                const checked = this.checked;
                document.querySelectorAll('.gt-edit-app-item').forEach(cb => { cb.checked = checked; cb.disabled = checked; });
              "/>
              <div class="team-checkbox-label" style="color:#ff4d6d !important; font-weight:700 !important;">
                <span>All Current &amp; Future Applications</span>
              </div>
            </label>
            ${apps.map(a => {
              const checked = isAll || assignedList.includes(String(a.id));
              return `
                <label class="team-checkbox-item">
                  <input type="checkbox" class="gt-edit-app-item" value="${a.id}" ${checked ? 'checked' : ''} ${isAll ? 'disabled' : ''}/>
                  <div class="team-checkbox-label">
                    <span style="color:#ffffff;">${apEsc(a.name)}</span>
                    <span style="font-size:11px; color:#94a3b8; font-family:var(--ap-mono); background:rgba(255,255,255,0.06); padding:2px 7px; border-radius:5px;">ID: ${apEsc(a.app_id || a.id)}</span>
                  </div>
                </label>
              `;
            }).join('')}
          </div>
        </div>

        <!-- Granted Privileges (Clean 2x2 Paired Grid) -->
        <div style="margin-bottom:22px;">
          <label style="display:block; font-size:12px; font-weight:700; color:#cbd5e1; margin-bottom:8px;">Granted Privileges</label>
          <div style="display:grid; grid-template-columns:1fr 1fr; gap:10px;">
            <label class="team-checkbox-item">
              <input type="checkbox" id="gt-edit-perm-users" ${permsStr.includes('users') || permsStr === 'all' ? 'checked' : ''}/>
              <div class="team-checkbox-label">Manage Users</div>
            </label>
            <label class="team-checkbox-item">
              <input type="checkbox" id="gt-edit-perm-keys" ${permsStr.includes('keys') || permsStr.includes('license') || permsStr === 'all' ? 'checked' : ''}/>
              <div class="team-checkbox-label">Manage Licenses</div>
            </label>
            <label class="team-checkbox-item">
              <input type="checkbox" id="gt-edit-perm-docs" ${permsStr.includes('docs') || permsStr.includes('api') || permsStr === 'all' ? 'checked' : ''}/>
              <div class="team-checkbox-label">API &amp; Docs</div>
            </label>
            <label class="team-checkbox-item">
              <input type="checkbox" id="gt-edit-perm-settings" ${permsStr.includes('settings') || permsStr === 'all' ? 'checked' : ''}/>
              <div class="team-checkbox-label">App Settings</div>
            </label>
          </div>
        </div>

        <button class="ap-btn ap-btn-primary" style="width:100%; padding:13px; font-size:14.5px; font-weight:700; justify-content:center;" onclick="apSubmitEditGlobalTeam()">
          Save Member Changes
        </button>
      </div>
    </div>
  `;

  document.getElementById('gt-edit-pass').value = '';
  apOpenModal('global-team-edit-modal');
}

async function apSubmitEditGlobalTeam() {
  const memberId = parseInt(document.getElementById('gt-edit-id')?.value);
  const role_title = (document.getElementById('gt-edit-role')?.value || 'Developer').trim();
  const password = (document.getElementById('gt-edit-pass')?.value || '');

  // Application assignment
  let assigned_app_ids = 'all';
  const isAllApps = document.getElementById('gt-edit-app-all')?.checked;
  if (!isAllApps) {
    const selected = [];
    document.querySelectorAll('.gt-edit-app-item:checked').forEach(cb => selected.push(cb.value));
    if (selected.length === 0) {
      apToast('Please select at least one application to assign', 'error');
      return;
    }
    assigned_app_ids = selected.join(',');
  }

  // Permissions
  const perms = [];
  if (document.getElementById('gt-edit-perm-users')?.checked) perms.push('users');
  if (document.getElementById('gt-edit-perm-keys')?.checked) perms.push('keys');
  if (document.getElementById('gt-edit-perm-docs')?.checked) perms.push('docs');
  if (document.getElementById('gt-edit-perm-settings')?.checked) perms.push('settings');
  const permissions = perms.join(',') || 'docs';

  const body = { role_title, permissions, assigned_app_ids };
  if (password) body.password = password;

  const res = await apFetch('/team/' + memberId, 'PUT', body);
  if (res.success) {
    apToast('Team member updated successfully!', 'success');
    apCloseModal('global-team-edit-modal');
    await apTeam();
  } else {
    apToast(res.message || 'Failed to update member', 'error');
  }
}

async function apDeleteGlobalTeamMember(memberId) {
  const ok = await apConfirm({
    title: 'Remove Team Member',
    message: 'Are you sure you want to remove this team member? They will lose access to all assigned applications.',
    confirmText: 'Remove Member',
    cancelText: 'Cancel',
    type: 'danger'
  });
  if (!ok) return;
  const res = await apFetch('/team/' + memberId, 'DELETE');
  if (res.success) {
    apToast('Team member deleted', 'success');
    await apTeam();
  } else {
    apToast(res.message || 'Failed to delete member', 'error');
  }
}




// ── Page: Official ELITE AUTH Discord Bot + Free 6-Month Seller Promo ───────

let _apBotLogsTimer = null;

async function apDiscordBotPage() {
  const c = document.getElementById('ap-content');
  if (!c) return;

  if (_apBotLogsTimer) {
    clearInterval(_apBotLogsTimer);
    _apBotLogsTimer = null;
  }

  let data = {};
  try {
    data = (await apFetch('/discord-bot')) || {};
  } catch (e) {
    console.error('Failed to load Discord bot overview:', e);
    data = { success: false, message: (e && e.message) || 'Network timeout loading Discord Bot.' };
  }
  if (!data || data.success === false) {
    c.innerHTML = `<div class="ap-card" style="padding:24px;text-align:center;max-width:540px;margin:24px auto;"><div class="ap-card-title" style="color:var(--ap-red);margin-bottom:6px;">Discord Bot Unavailable</div><div class="ap-card-sub" style="margin-bottom:14px;">${apEsc((data && data.message) || 'Failed to load Discord Bot settings.')}</div><button type="button" class="ap-btn ap-btn-primary" onclick="apClearApiCache(); apDiscordBotPage()">Retry</button></div>`;
    return;
  }

  const bot = data.official_bot || {};
  const promo = data.promo_status || {};
  const sub = data.subscription || {};
  const ownKeys = Array.isArray(data.own_seller_keys) ? data.own_seller_keys : [];
  const ownerConf = data.is_owner ? (data.owner_config || {}) : null;
  const logs = data.logs || [];
  const canUseBot = Boolean(data.is_owner || sub.seller_api_active);
  const inviteUrl = bot.invite_url || 'https://discord.com/oauth2/authorize?client_id=1578885162849140886&permissions=8&integration_type=0&scope=bot%20applications.commands';
  const serverInvite = bot.server_invite || 'https://discord.gg/FaGsjCRHfZ';

  // Free / Non-Seller User View: Join Discord Server + Buy Seller Plan + Free 6-Month Seller Plan Requirements
  if (!canUseBot) {
    c.innerHTML = `
      <div style="display:flex; flex-direction:column; gap:22px;">
        <div class="ap-card" style="margin:0; padding:26px 30px; border-radius:18px; border:1px solid rgba(88,101,242,0.38);">
          <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:16px;">
            <div style="display:flex; align-items:center; gap:14px;">
              <div style="width:50px; height:50px; border-radius:14px; background:linear-gradient(135deg, rgba(88,101,242,0.25), rgba(239,35,60,0.22)); border:1px solid rgba(88,101,242,0.5); color:#818cf8; display:flex; align-items:center; justify-content:center;">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="26" height="26"><path d="M18 6h-2a6 6 0 0 0-12 0H2a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2a6 6 0 0 0 12 0h2a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2z"/><circle cx="8" cy="12" r="1.5"/><circle cx="16" cy="12" r="1.5"/></svg>
              </div>
              <div>
                <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
                  <h3 style="font-size:20px; font-weight:800; color:var(--ap-text); margin:0;">Join Official ELITE AUTH Discord</h3>
                  <span class="ap-badge ap-badge-red" style="font-size:11px;">Seller Plan Required for Bot</span>
                </div>
                <p style="font-size:13px; color:var(--ap-muted2); margin:5px 0 0;">
                  Join our official ELITE AUTH Discord community for support, SDK updates, and free 6-Month Seller Plan activation.
                </p>
              </div>
            </div>
            <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
              <a href="${apAttr(serverInvite)}" target="_blank" rel="noopener" class="ap-btn ap-btn-primary" style="padding:11px 20px; font-weight:800; font-size:13px; background:linear-gradient(135deg,#5865f2,#4752c4); text-decoration:none;">
                Join Discord Server
              </a>
              <button type="button" class="ap-btn ap-btn-primary" style="padding:11px 20px; font-weight:800; font-size:13px;" onclick="apNav('plans', document.getElementById('ap-nav-plans'))">
                Buy Seller Plan →
              </button>
            </div>
          </div>
        </div>

        <div class="ap-card" style="margin:0; padding:26px 30px; border-radius:18px; background:rgba(239,35,60,0.07); border:1px solid rgba(239,35,60,0.35);">
          <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:12px; margin-bottom:14px;">
            <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
              <h4 style="font-size:17px; font-weight:800; color:#fff; margin:0;">🎁 Free 6-Month Seller Plan on Discord</h4>
              ${promo.claimed
                ? `<span class="ap-badge ap-badge-green">✅ Already Claimed (${apEsc(promo.claimed_gmail)})</span>`
                : `<span class="ap-badge ap-badge-green">Free Users Eligible</span>`}
            </div>
            <a href="${apAttr(serverInvite)}" target="_blank" rel="noopener" class="ap-btn ap-btn-primary ap-btn-sm" style="text-decoration:none;">
              Join Discord Server →
            </a>
          </div>
          <p style="font-size:13px; color:#cbd5e1; margin:0 0 14px;">
            Follow these exact requirements in the ELITE AUTH Discord server to unlock <strong>6 Months Free Seller Plan + Seller API + Discord Bot Access</strong>:
          </p>
          <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(230px, 1fr)); gap:12px; font-size:12.5px;">
            <div style="padding:12px 14px; border-radius:10px; background:rgba(0,0,0,0.35); border:1px solid rgba(255,255,255,0.08);">
              <strong style="color:#ff4d6d;">1. Registered Website Gmail</strong>
              <div style="color:#94a3b8; margin-top:4px;">Your account must be registered on ELITE AUTH with a valid <code>@gmail.com</code> (Current: <code>${apEsc(AP_USER?.email || 'your@gmail.com')}</code>).</div>
            </div>
            <div style="padding:12px 14px; border-radius:10px; background:rgba(0,0,0,0.35); border:1px solid rgba(255,255,255,0.08);">
              <strong style="color:#38bdf8;">2. Post Gmail in Promo Channel</strong>
              <div style="color:#94a3b8; margin-top:4px;">Open <code>${apEsc(bot.promo_channel_name || '#request-to-get-6month-seller-plan')}</code> on our Discord server and send your registered Gmail.</div>
            </div>
            <div style="padding:12px 14px; border-radius:10px; background:rgba(0,0,0,0.35); border:1px solid rgba(255,255,255,0.08);">
              <strong style="color:#22c55e;">3. Auto Verify (✅ / ❌)</strong>
              <div style="color:#94a3b8; margin-top:4px;">Our Official Bot checks your Gmail automatically: ✅ activates Seller Plan + Seller API for 6 months (1 Discord ID = 1 lifetime claim).</div>
            </div>
            <div style="padding:12px 14px; border-radius:10px; background:rgba(0,0,0,0.35); border:1px solid rgba(255,255,255,0.08);">
              <strong style="color:#fbbf24;">4. After 6 Months Expiry</strong>
              <div style="color:#94a3b8; margin-top:4px;">Nothing is deleted! When 6 months finish, your applications &amp; keys auto-pause cleanly until you buy/renew your plan.</div>
            </div>
          </div>
        </div>
      </div>
    `;
    return;
  }

  // Seller Plan & Main Owner View: Add Bot in Server + ELITE AUTH Role + /set_channel + /add_application + Slash Commands
  const isOnline = Boolean(bot.online);
  const statusBadge = isOnline
    ? `<span class="ap-badge ap-badge-green" style="padding:5px 12px; font-size:12px; font-weight:700;">🟢 Official Bot Live (${apEsc(bot.name || 'ELITE AUTH')})</span>`
    : `<span class="ap-badge ap-badge-blue" style="padding:5px 12px; font-size:12px; font-weight:700;">⚡ Ready</span>`;

  c.innerHTML = `
    <div style="display:flex; flex-direction:column; gap:22px;">

      <!-- 1. Add Official Bot to Your Server Hero -->
      <div class="ap-card" style="margin:0; padding:26px 30px; border-radius:18px; border:1px solid rgba(88,101,242,0.38);">
        <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:16px;">
          <div style="display:flex; align-items:center; gap:14px;">
            <div style="width:50px; height:50px; border-radius:14px; background:linear-gradient(135deg, rgba(88,101,242,0.24), rgba(239,35,60,0.24)); border:1px solid rgba(88,101,242,0.5); color:#818cf8; display:flex; align-items:center; justify-content:center;">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="26" height="26"><path d="M18 6h-2a6 6 0 0 0-12 0H2a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2a6 6 0 0 0 12 0h2a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2z"/><circle cx="8" cy="12" r="1.5"/><circle cx="16" cy="12" r="1.5"/></svg>
            </div>
            <div>
              <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
                <h3 style="font-size:20px; font-weight:800; color:var(--ap-text); margin:0;">Official ELITE AUTH Discord Bot</h3>
                ${statusBadge}
              </div>
              <p style="font-size:13px; color:var(--ap-muted2); margin:5px 0 0;">
                Add our Official ELITE AUTH Bot to your Discord server, link multiple applications via Seller API, and manage keys/users directly inside Discord.
              </p>
            </div>
          </div>

          <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
            <a href="${apAttr(inviteUrl)}" target="_blank" rel="noopener" class="ap-btn ap-btn-primary" style="padding:11px 22px; font-weight:800; font-size:13.5px; background:linear-gradient(135deg,#5865f2,#4752c4); text-decoration:none; display:inline-flex; align-items:center; gap:7px; box-shadow:0 6px 20px rgba(88,101,242,0.35);">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="15" height="15"><path d="M16 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="8.5" cy="7" r="4"/><line x1="20" y1="8" x2="20" y2="14"/><line x1="23" y1="11" x2="17" y2="11"/></svg>
              Add Bot in Server
            </a>
            <a href="${apAttr(serverInvite)}" target="_blank" rel="noopener" class="ap-btn ap-btn-ghost" style="padding:11px 18px; font-weight:700; font-size:13px; border:1px solid rgba(239,35,60,0.45); color:#fda4af; text-decoration:none;">
              Join ELITE AUTH Discord Server
            </a>
          </div>
        </div>
      </div>

      <!-- 2. Multi-Server Discord Bot Setup + Commands -->
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:22px;" class="ap-bot-grid">

        <!-- Left: Mandatory Discord Server Setup Steps & Your Seller API Keys -->
        <div style="display:flex; flex-direction:column; gap:20px;">
          <div class="ap-card" style="margin:0; padding:24px 26px; border-radius:18px; border:1px solid rgba(239,35,60,0.3);">
            <h4 style="font-size:16px; font-weight:800; color:#f8fafc; margin:0 0 12px;">🛡️ Discord Server Setup (Required)</h4>
            <div style="display:flex; flex-direction:column; gap:10px; font-size:12.5px;">
              <div style="padding:10px 12px; border-radius:10px; background:rgba(0,0,0,0.32); border:1px solid rgba(255,255,255,0.07);">
                <strong style="color:#818cf8;">Step 1: Add Bot in Your Server</strong>
                <div style="color:#94a3b8; margin-top:3px;">Click <strong>Add Bot in Server</strong> above and authorize ELITE AUTH Bot in your Discord server.</div>
              </div>
              <div style="padding:10px 12px; border-radius:10px; background:rgba(0,0,0,0.32); border:1px solid rgba(255,255,255,0.07);">
                <strong style="color:#ff4d6d;">Step 2: Create <code>ELITE AUTH</code> Role (Exact Uppercase)</strong>
                <div style="color:#94a3b8; margin-top:3px;">In your Discord Server Settings → Roles, create a role named exactly <code>ELITE AUTH</code> and assign it to yourself. Only <code>ELITE AUTH</code> role members can execute bot commands!</div>
              </div>
              <div style="padding:10px 12px; border-radius:10px; background:rgba(0,0,0,0.32); border:1px solid rgba(255,255,255,0.07);">
                <strong style="color:#22c55e;">Step 3: Lock Admin Channel (<code>/set_channel</code>)</strong>
                <div style="color:#94a3b8; margin-top:3px;">Go to your private admin channel in Discord and run <code>/set_channel</code>. All commands will be restricted exclusively to that channel.</div>
              </div>
              <div style="padding:10px 12px; border-radius:10px; background:rgba(0,0,0,0.32); border:1px solid rgba(255,255,255,0.07);">
                <strong style="color:#38bdf8;">Step 4: Link Apps via <code>/add_application</code> &amp; <code>/select_application</code></strong>
                <div style="color:#94a3b8; margin-top:3px;">Run <code>/add_application</code> with your app name &amp; Seller API Key (add as many apps as needed), then run <code>/select_application</code> before running <code>/genkey</code>. Every server stays 100% isolated.</div>
              </div>
            </div>
          </div>

          <div class="ap-card" style="margin:0; padding:22px 24px; border-radius:18px;">
            <h4 style="font-size:15px; font-weight:800; color:#f8fafc; margin:0 0 10px;">🔑 Your Seller API Keys (Copy for <code>/add_application</code>)</h4>
            ${ownKeys.length === 0 ? `
              <div style="font-size:12.5px; color:#94a3b8; padding:10px; border:1px dashed rgba(255,255,255,0.14); border-radius:10px;">
                Create an Application first in <strong>Applications</strong>, then copy its Seller API Key here or from <strong>Seller API Keys</strong>.
              </div>
            ` : `
              <div style="display:flex; flex-direction:column; gap:8px;">
                ${ownKeys.map(ok => `
                  <div style="display:flex; align-items:center; justify-content:space-between; gap:10px; padding:10px 12px; border-radius:10px; background:rgba(0,0,0,0.35); border:1px solid rgba(255,255,255,0.08);">
                    <div style="min-width:0;">
                      <div style="font-size:13px; font-weight:700; color:#fff;">${apEsc(ok.app_name)}</div>
                      <div style="font-family:var(--ap-mono); font-size:11px; color:#94a3b8; overflow:hidden; text-overflow:ellipsis;">${apEsc((ok.key_value || '').slice(0, 14))}••••••••</div>
                    </div>
                    <button type="button" class="ap-btn ap-btn-primary ap-btn-sm" data-copy="${apAttr(ok.key_value)}" onclick="apCopy(this.dataset.copy || '')">Copy Seller Key</button>
                  </div>
                `).join('')}
              </div>
            `}
          </div>
        </div>

        <!-- Right: Complete Slash Command Reference -->
        <div class="ap-card" style="margin:0; padding:24px 26px; border-radius:18px;">
          <h4 style="font-size:15.5px; font-weight:800; color:var(--ap-text); margin:0 0 14px;">⚡ All Discord Bot Slash Commands</h4>
          <div style="display:flex; flex-direction:column; gap:8px; font-size:12px;">
            <div style="background:rgba(0,0,0,0.3); border:1px solid var(--ap-border); border-radius:8px; padding:8px 11px;">
              <div style="font-family:var(--ap-mono); color:#22c55e; font-weight:700;">/set_channel [channel]</div>
              <div style="color:var(--ap-muted2); font-size:11px; margin-top:2px;">Lock commands in your Discord server to this channel only</div>
            </div>
            <div style="background:rgba(0,0,0,0.3); border:1px solid var(--ap-border); border-radius:8px; padding:8px 11px;">
              <div style="font-family:var(--ap-mono); color:#ff4d6d; font-weight:700;">/add_application name:&lt;Name&gt; seller_key:&lt;SellerAPI&gt;</div>
              <div style="color:var(--ap-muted2); font-size:11px; margin-top:2px;">Link multiple apps via their Seller API Keys (isolated per server)</div>
            </div>
            <div style="background:rgba(0,0,0,0.3); border:1px solid var(--ap-border); border-radius:8px; padding:8px 11px;">
              <div style="font-family:var(--ap-mono); color:#818cf8; font-weight:700;">/select_application · /applications · /remove_application</div>
              <div style="color:var(--ap-muted2); font-size:11px; margin-top:2px;">Select active application from your server's added list</div>
            </div>
            <div style="background:rgba(0,0,0,0.3); border:1px solid var(--ap-border); border-radius:8px; padding:8px 11px;">
              <div style="font-family:var(--ap-mono); color:#4ade80; font-weight:700;">/genkey days:&lt;Days&gt; [count] [username] [password] [hwid_lock]</div>
              <div style="color:var(--ap-muted2); font-size:11px; margin-top:2px;">Generate raw license keys OR named user/pass with HWID Lock ON/OFF</div>
            </div>
            <div style="background:rgba(0,0,0,0.3); border:1px solid var(--ap-border); border-radius:8px; padding:8px 11px;">
              <div style="font-family:var(--ap-mono); color:#fbbf24; font-weight:700;">/pausekey target:&lt;Key/User&gt; action:&lt;pause/unpause&gt;</div>
              <div style="color:var(--ap-muted2); font-size:11px; margin-top:2px;">Pause or resume any license key or user account</div>
            </div>
            <div style="background:rgba(0,0,0,0.3); border:1px solid var(--ap-border); border-radius:8px; padding:8px 11px;">
              <div style="font-family:var(--ap-mono); color:#38bdf8; font-weight:700;">/extendkey target:&lt;Key/User&gt; days:&lt;ExtraDays&gt;</div>
              <div style="color:var(--ap-muted2); font-size:11px; margin-top:2px;">Add days to any license key or user subscription</div>
            </div>
            <div style="background:rgba(0,0,0,0.3); border:1px solid var(--ap-border); border-radius:8px; padding:8px 11px;">
              <div style="font-family:var(--ap-mono); color:#f43f5e; font-weight:700;">/delkey target:&lt;Key/User&gt;</div>
              <div style="color:var(--ap-muted2); font-size:11px; margin-top:2px;">Permanently delete a license key or user account</div>
            </div>
            <div style="background:rgba(0,0,0,0.3); border:1px solid var(--ap-border); border-radius:8px; padding:8px 11px;">
              <div style="font-family:var(--ap-mono); color:#ec4899; font-weight:700;">/resethwid · /banuser · /userinfo</div>
              <div style="color:var(--ap-muted2); font-size:11px; margin-top:2px;">Reset user HWID, ban/unban user, or inspect account status</div>
            </div>
          </div>
        </div>
      </div>

      ${ownerConf ? apRenderOwnerDiscordConfigCard(ownerConf, logs) : ''}

    </div>
  `;

  if (ownerConf) {
    _apBotLogsTimer = setInterval(apRefreshDiscordBotLogs, 4500);
  }
}

function apRenderOwnerDiscordConfigCard(ownerConf, logs) {
  const claims = Array.isArray(ownerConf.promo_claims) ? ownerConf.promo_claims : [];
  const hb = ownerConf.hosted_bot_status || {};
  const velatrixCfg = JSON.stringify({
    api_base: ownerConf.api_base || apGetServerUrl(),
    bot_secret: ownerConf.worker_secret || '',
    host_label: 'Velatrix Hosting',
  }, null, 2);
  const hbBadge = hb.online
    ? `<span class="ap-badge ap-badge-green" style="font-size:11px;">🟢 Bot Host Online (${apEsc(hb.host || 'Velatrix')} · ${Number(hb.latency_ms || 0)}ms)</span>`
    : `<span class="ap-badge ap-badge-gray" style="font-size:11px;">⚫ Bot Host Offline (Upload bot_host/ to Velatrix)</span>`;
  return `
    <div class="ap-card" style="margin:0; padding:26px 28px; border-radius:18px; border:1px solid rgba(251,191,36,0.38); background:linear-gradient(145deg,#181024 0%,#0b0913 100%);">
      <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:12px; margin-bottom:18px; padding-bottom:12px; border-bottom:1px solid rgba(255,255,255,0.08);">
        <div>
          <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
            <h4 style="font-size:16px; font-weight:800; color:#fde047; margin:0;">👑 Main Owner Only — Official Bot &amp; Promo Channel Setup</h4>
            ${hbBadge}
          </div>
          <p style="font-size:12px; color:#cbd5e1; margin:3px 0 0;">Configure the single Official ELITE AUTH Discord Bot token, Official Server invite link, and 6-Month Free Seller Plan verification channel ID.</p>
        </div>
        <div style="display:flex; gap:8px; flex-wrap:wrap;">
          <button type="button" class="ap-btn ap-btn-ghost ap-btn-sm" onclick="apSyncDiscordCommands(this)">↻ Sync Commands</button>
          <button type="button" class="ap-btn ap-btn-ghost ap-btn-sm" style="border-color:rgba(34,197,94,0.45); color:#86efac;" onclick="apPollPromoChannelNow(this)">✅ Check Promo Channel Now</button>
        </div>
      </div>

      <form onsubmit="apSaveOwnerDiscordConfig(event)" style="display:grid; grid-template-columns:repeat(auto-fit, minmax(250px, 1fr)); gap:14px; margin-bottom:18px;">
        <div>
          <label style="display:block; font-size:12px; font-weight:700; color:#f1f5f9; margin-bottom:5px;">
            Official Bot Token ${ownerConf.has_token ? '<span class="ap-badge ap-badge-green" style="font-size:10px;">Saved</span>' : ''}
          </label>
          <input type="password" id="owner-bot-token" class="ap-input" style="font-family:var(--ap-mono);" value="${ownerConf.has_token ? '••••••••••••••••••••••••••••••••' : ''}" placeholder="Paste Official Discord Bot Token" autocomplete="off" onfocus="if(this.value.includes('•••')) this.value='';" onblur="if(!this.value && ${ownerConf.has_token ? 'true' : 'false'}) this.value='••••••••••••••••••••••••••••••••';"/>
        </div>
        <div>
          <label style="display:block; font-size:12px; font-weight:700; color:#f1f5f9; margin-bottom:5px;">Official ELITE AUTH Server Invite URL</label>
          <input type="text" id="owner-server-invite" class="ap-input" value="${apAttr(ownerConf.server_invite || 'https://discord.gg/FaGsjCRHfZ')}" placeholder="https://discord.gg/your-invite"/>
        </div>
        <div>
          <label style="display:block; font-size:12px; font-weight:700; color:#f1f5f9; margin-bottom:5px;">Official Server (Guild) ID</label>
          <input type="text" id="owner-guild-id" class="ap-input" style="font-family:var(--ap-mono);" value="${apAttr(ownerConf.guild_id || '')}" placeholder="Right-click Server -> Copy Server ID"/>
        </div>
        <div>
          <label style="display:block; font-size:12px; font-weight:700; color:#f1f5f9; margin-bottom:5px;">Promo Channel ID (#request-to-get-6month-seller-plan)</label>
          <input type="text" id="owner-promo-channel" class="ap-input" style="font-family:var(--ap-mono);" value="${apAttr(ownerConf.promo_channel_id || '')}" placeholder="Right-click Channel -> Copy Channel ID"/>
        </div>
        <div>
          <label style="display:block; font-size:12px; font-weight:700; color:#f1f5f9; margin-bottom:5px;">Bot Invite URL (Auto-generated from Client ID if empty)</label>
          <input type="text" id="owner-bot-invite" class="ap-input" value="${apAttr(ownerConf.bot_invite_url || '')}" placeholder="https://discord.com/oauth2/authorize?client_id=..."/>
        </div>
        <div style="display:flex; align-items:flex-end; gap:12px; flex-wrap:wrap;">
          <label style="display:flex; align-items:center; gap:8px; font-size:13px; color:#f8fafc; padding-bottom:10px; cursor:pointer;">
            <input type="checkbox" id="owner-bot-enabled" ${ownerConf.bot_enabled ? 'checked' : ''} style="accent-color:#22c55e; width:16px; height:16px;"/>
            Official Bot Enabled
          </label>
          <button type="submit" id="owner-bot-save-btn" class="ap-btn ap-btn-primary" style="flex:1; min-width:170px; font-weight:800;">Save Official Bot Setup</button>
        </div>
      </form>

      <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(250px, 1fr)); gap:12px; margin-bottom:16px; padding:12px 14px; border-radius:10px; background:rgba(0,0,0,0.4); border:1px solid rgba(255,255,255,0.08);">
        <div>
          <div style="font-size:11px; color:#94a3b8; font-weight:700;">Interactions Endpoint URL (Developer Portal -> General Info)</div>
          <div style="display:flex; gap:6px; align-items:center; margin-top:4px; flex-wrap:wrap;">
            <code style="font-size:11.5px; color:#a5b4fc; word-break:break-all;">${apEsc(ownerConf.interactions_url || '')}</code>
            <button type="button" class="ap-btn ap-btn-ghost ap-btn-sm" onclick="apCopy('${apAttr(ownerConf.interactions_url || '')}')">Copy</button>
          </div>
        </div>
        <div>
          <div style="font-size:11px; color:#94a3b8; font-weight:700;">Ready-to-Host Python Bot Package (Pre-filled config.json)</div>
          <div style="display:flex; gap:6px; align-items:center; margin-top:6px; flex-wrap:wrap;">
            <a class="ap-btn ap-btn-primary ap-btn-sm" href="/api/auth-platform/discord-bot/download-bot-zip" download="eliteauth-bot-host.zip" style="text-decoration:none; background:#16a34a; border-color:rgba(74,222,128,0.45);">⬇ Download Ready Bot ZIP</a>
            <button type="button" class="ap-btn ap-btn-ghost ap-btn-sm" onclick="apCopy('${apAttr(ownerConf.worker_secret || '')}')">Copy Secret</button>
            <button type="button" class="ap-btn ap-btn-primary ap-btn-sm" onclick="apCopy(decodeURIComponent('${encodeURIComponent(velatrixCfg)}')); apToast('Velatrix config.json copied!', 'success')">Copy config.json</button>
          </div>
        </div>
      </div>

      <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(250px, 1fr)); gap:16px;">
        <div>
          <div style="font-size:12px; font-weight:800; color:#cbd5e1; margin-bottom:8px;">Recent 6-Month Promo Claims (${claims.length})</div>
          <div style="background:#09090d; border:1px solid rgba(255,255,255,0.08); border-radius:10px; padding:10px 12px; height:160px; overflow-y:auto; font-size:11.5px; font-family:var(--ap-mono);">
            ${claims.length === 0 ? '<div style="color:#64748b; padding-top:45px; text-align:center;">No promo claims yet.</div>' : claims.map(cl => `
              <div style="margin-bottom:5px; color:#cbd5e1;">✅ <strong>${apEsc(cl.gmail)}</strong> · Discord <code>${apEsc(cl.discord_user_id)}</code> · <span style="color:#86efac;">${apEsc(cl.created_at)}</span></div>
            `).join('')}
          </div>
        </div>
        <div>
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
            <span style="font-size:12px; font-weight:800; color:#cbd5e1;">Live Official Bot Logs</span>
            <button type="button" class="ap-btn ap-btn-ghost ap-btn-sm" style="font-size:11px; padding:2px 8px;" onclick="apRefreshDiscordBotLogs()">Refresh</button>
          </div>
          <div id="discord-bot-logs-box" style="background:#09090d; border:1px solid rgba(255,255,255,0.08); border-radius:10px; padding:10px 12px; height:160px; overflow-y:auto; font-family:var(--ap-mono); font-size:11px; line-height:1.55; color:#94a3b8;">
            ${apRenderBotLogsHtml(logs)}
          </div>
        </div>
      </div>
    </div>
  `;
}

function apRenderBotLogsHtml(logs) {
  if (!logs || logs.length === 0) {
    return `<div style="color:#64748b; text-align:center; padding-top:55px;">No bot activity logged yet.</div>`;
  }
  return logs.slice().reverse().map(l => {
    let color = '#94a3b8';
    if (l.level === 'success') color = '#22c55e';
    else if (l.level === 'error') color = '#ef4444';
    else if (l.level === 'warning') color = '#fbbf24';
    else if (l.level === 'info') color = '#38bdf8';
    return `<div style="margin-bottom:3px;"><span style="color:#64748b;">[${apEsc(l.time)}]</span> <span style="color:${color}; font-weight:700;">[${apEsc((l.level || 'info').toUpperCase())}]</span> <span style="color:#f8fafc;">${apEsc(l.message)}</span> ${l.user !== 'System' ? `<span style="color:#818cf8;">(${apEsc(l.user)})</span>` : ''}</div>`;
  }).join('');
}

async function apRefreshDiscordBotLogs() {
  const box = document.getElementById('discord-bot-logs-box');
  if (!box) return;
  try {
    const res = await apFetch('/discord-bot/logs');
    if (res && res.logs) box.innerHTML = apRenderBotLogsHtml(res.logs);
  } catch (e) {}
}

async function apSaveOwnerDiscordConfig(e) {
  e.preventDefault();
  const btn = document.getElementById('owner-bot-save-btn');
  if (btn) { btn.disabled = true; btn.textContent = 'Saving...'; }
  const rawTok = (document.getElementById('owner-bot-token')?.value || '').trim();
  const payload = {
    bot_token: rawTok.includes('•••') ? '' : rawTok,
    server_invite: (document.getElementById('owner-server-invite')?.value || '').trim(),
    guild_id: (document.getElementById('owner-guild-id')?.value || '').trim(),
    promo_channel_id: (document.getElementById('owner-promo-channel')?.value || '').trim(),
    bot_invite_url: (document.getElementById('owner-bot-invite')?.value || '').trim(),
    bot_enabled: Boolean(document.getElementById('owner-bot-enabled')?.checked),
  };
  const res = await apFetch('/discord-bot/owner-config', 'POST', payload);
  if (res && res.success) {
    apToast(res.message || 'Official Bot configuration saved!', 'success');
    await apDiscordBotPage();
  } else {
    apToast(res?.message || 'Failed to save Official Bot configuration', 'error');
    if (btn) { btn.disabled = false; btn.textContent = 'Save Official Bot Setup'; }
  }
}

async function apSyncDiscordCommands(btnEl) {
  if (btnEl) { btnEl.disabled = true; btnEl.textContent = 'Syncing...'; }
  const res = await apFetch('/discord-bot/sync-commands', 'POST', {});
  if (res && res.success) {
    apToast(res.message || 'Slash commands synced!', 'success');
    await apDiscordBotPage();
  } else {
    apToast(res?.message || 'Sync failed — save Official Bot Token first.', 'error');
    if (btnEl) { btnEl.disabled = false; btnEl.textContent = '↻ Sync Commands'; }
  }
}

async function apPollPromoChannelNow(btnEl) {
  if (btnEl) { btnEl.disabled = true; btnEl.textContent = 'Checking...'; }
  const res = await apFetch('/discord-bot/poll-promo', 'POST', {});
  if (btnEl) { btnEl.disabled = false; btnEl.textContent = '✅ Check Promo Channel Now'; }
  if (res && res.success) {
    apToast(res.message || 'Promo channel synced!', 'success');
    await apDiscordBotPage();
  } else {
    apToast(res?.message || 'Check failed — verify Bot Token & Promo Channel ID.', 'error');
  }
}


// ── Owner-Only: 6-Month Free Seller Plan Claims, Reset Limit, Whitelist & Auto-Role ──
let _apPromoClaimsData = { claims: [], whitelist: [], promo_role_id: '', guild_id: '', promo_channel_id: '' };

function _apRenderPromoClaimsRows(query = '') {
  const tbody = document.getElementById('ap-promo-claims-tbody');
  if (!tbody) return;
  const q = (query || '').trim().toLowerCase();
  const rows = (_apPromoClaimsData.claims || []).filter(r => {
    if (!q) return true;
    return (
      String(r.gmail || '').toLowerCase().includes(q) ||
      String(r.discord_username || '').toLowerCase().includes(q) ||
      String(r.discord_user_id || '').toLowerCase().includes(q) ||
      String(r.username || '').toLowerCase().includes(q)
    );
  });
  if (!rows.length) {
    tbody.innerHTML = `<tr><td colspan="6" style="text-align:center;padding:28px;color:var(--ap-text-muted);">No Free Seller Plan claims found yet.</td></tr>`;
    return;
  }
  tbody.innerHTML = rows.map(r => {
    const dName = r.discord_username || 'Discord User';
    const fallbackUrl = `https://cdn.discordapp.com/embed/avatars/${Math.abs(parseInt((r.discord_user_id || '0').slice(-3), 10) || 0) % 6}.png`;
    const avatarUrl = r.discord_avatar || fallbackUrl;
    const planText = `${r.plan_granted || 'Seller'} (${r.days_granted || 180}d)`;
    const expText = r.current_plan_expires_at ? `Exp: ${r.current_plan_expires_at}` : '';
    return `
      <tr>
        <td>
          <div style="display:flex;align-items:center;gap:10px;">
            <img src="${apEsc(avatarUrl)}" onerror="this.onerror=null;this.src='${fallbackUrl}'" alt="" style="width:34px;height:34px;border-radius:50%;object-fit:cover;border:1px solid rgba(255,255,255,0.16);background:#18181f;"/>
            <div>
              <div style="font-weight:700;color:#fff;font-size:13px;">${apEsc(dName)}</div>
              <div style="font-family:monospace;font-size:11px;color:#94a3b8;">ID: ${apEsc(r.discord_user_id || '')}</div>
            </div>
          </div>
        </td>
        <td style="font-weight:600;color:#f8fafc;">${apEsc(r.gmail || '')}</td>
        <td>
          <div style="font-weight:600;color:#e2e8f0;">${apEsc(r.username || 'N/A')}</div>
          <div style="font-size:11px;color:#94a3b8;">${apEsc(r.current_plan || 'Seller')}</div>
        </td>
        <td>
          <span class="ap-badge ap-badge-green">${apEsc(planText)}</span>
          ${expText ? `<div style="font-size:11px;color:#94a3b8;margin-top:3px;">${apEsc(expText)}</div>` : ''}
        </td>
        <td style="font-size:12px;color:#94a3b8;">${apEsc(r.created_at || '')}</td>
        <td style="text-align:right;">
          <button class="ap-btn ap-btn-danger ap-btn-sm" onclick="apResetPromoClaim(${Number(r.id)}, '${apEsc(r.gmail || '')}')">Reset Limit</button>
        </td>
      </tr>
    `;
  }).join('');
}

window.apPromoClaimsPage = async function () {
  const c = document.getElementById('ap-content');
  if (!c) return;
  if (AP_USER?.role !== 'superadmin') {
    c.innerHTML = `<div class="ap-card" style="padding:24px;">Access Denied: Main Owner only.</div>`;
    return;
  }
  const res = await apFetch('/discord-bot/promo-claims?nocache=1');
  if (!res || !res.success) {
    c.innerHTML = `
      <div class="ap-card" style="padding:24px;text-align:center;max-width:520px;margin:40px auto;">
        <h3 style="color:var(--ap-red);margin-bottom:8px;">Could Not Load Free Plan Claims</h3>
        <p style="color:var(--ap-text-muted);margin-bottom:14px;">${apEsc(res?.message || 'Request failed')}</p>
        <button class="ap-btn ap-btn-primary" onclick="apPromoClaimsPage()">Retry</button>
      </div>`;
    return;
  }
  _apPromoClaimsData = {
    claims: res.claims || [],
    whitelist: res.whitelist || [],
    promo_role_id: res.promo_role_id || '',
    promo_enabled: res.promo_enabled !== undefined ? Boolean(res.promo_enabled) : true,
    promo_plan: res.promo_plan || 'Seller',
    promo_days: Number(res.promo_days || 180),
    guild_id: res.guild_id || '',
    promo_channel_id: res.promo_channel_id || '',
  };

  const pEnabled = _apPromoClaimsData.promo_enabled;
  const pPlan = _apPromoClaimsData.promo_plan;
  const pDays = _apPromoClaimsData.promo_days;

  const wlHtml = (_apPromoClaimsData.whitelist || []).length
    ? _apPromoClaimsData.whitelist.map(did => `
        <span class="ap-badge ap-badge-green" style="display:inline-flex;align-items:center;gap:8px;padding:6px 10px;font-family:monospace;">
          ${apEsc(did)}
          <button type="button" onclick="apRemovePromoWhitelist('${apEsc(did)}')" style="background:none;border:none;color:#fca5a5;cursor:pointer;font-weight:900;font-size:14px;line-height:1;">&times;</button>
        </span>
      `).join('')
    : `<span style="font-size:12px;color:#94a3b8;">No Discord IDs whitelisted yet. Standard 1-claim-per-Discord limit applies to everyone.</span>`;

  c.innerHTML = `
    <div style="display:flex;flex-direction:column;gap:18px;max-width:1180px;">
      <div class="ap-card" style="border:1px solid rgba(34,197,94,0.35);">
        <div class="ap-card-hd" style="flex-wrap:wrap;gap:12px;">
          <div>
            <div class="ap-card-title" style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
              Discord Free Plan Promotion Controls
              <span class="ap-badge ${pEnabled ? 'ap-badge-green' : 'ap-badge-red'}">${pEnabled ? 'ACTIVE' : 'PAUSED'} · ${apEsc(pPlan)} (${pDays} Days)</span>
            </div>
            <div class="ap-card-sub">Switch anytime between <strong>Seller Plan</strong> or <strong>Developer Plan</strong>, set exact days, or pause/resume promo claims instantly.</div>
          </div>
        </div>
        <form onsubmit="apSavePromoSettings(event)" class="ap-card-body" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:14px;align-items:end;">
          <div>
            <label style="display:block;font-size:12px;font-weight:700;color:#e2e8f0;margin-bottom:6px;">Promotion Status</label>
            <label style="display:flex;align-items:center;gap:10px;padding:9px 12px;border-radius:10px;background:rgba(255,255,255,0.04);border:1px solid var(--ap-border);cursor:pointer;font-size:13px;font-weight:700;color:${pEnabled ? '#4ade80' : '#fca5a5'};">
              <input type="checkbox" id="ap-promo-enabled" ${pEnabled ? 'checked' : ''} style="accent-color:#22c55e;width:16px;height:16px;"/>
              <span id="ap-promo-enabled-lbl">${pEnabled ? 'Promo Active (ON)' : 'Promo Paused (OFF)'}</span>
            </label>
          </div>
          <div>
            <label style="display:block;font-size:12px;font-weight:700;color:#e2e8f0;margin-bottom:6px;">Plan Granted by Bot</label>
            <select id="ap-promo-plan" class="ap-select">
              <option value="Seller" ${pPlan === 'Seller' ? 'selected' : ''}>Seller Plan (Full Seller API + Bots)</option>
              <option value="Developer" ${pPlan === 'Developer' ? 'selected' : ''}>Developer Plan (5 Apps + Variables)</option>
            </select>
          </div>
          <div>
            <label style="display:block;font-size:12px;font-weight:700;color:#e2e8f0;margin-bottom:6px;">Validity Duration (Days)</label>
            <input id="ap-promo-days" type="number" min="1" max="3650" value="${pDays}" class="ap-input" style="font-family:var(--ap-mono);font-weight:700;" required/>
            <div style="display:flex;gap:5px;flex-wrap:wrap;margin-top:6px;">
              ${[7, 30, 90, 180, 365].map(d => `<button type="button" class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:3px 8px;font-size:11px;" onclick="document.getElementById('ap-promo-days').value=${d}">${d}d</button>`).join('')}
            </div>
          </div>
          <div>
            <button type="submit" class="ap-btn ap-btn-primary" style="width:100%;justify-content:center;font-weight:800;">Save Promo Plan Config</button>
          </div>
        </form>
      </div>

      <div class="ap-card" style="border:1px solid rgba(56,189,248,0.28);">
        <div class="ap-card-hd" style="flex-wrap:wrap;gap:12px;">
          <div>
            <div class="ap-card-title">Live Promo Channel Sync Status (${apEsc(res.has_bot_token ? 'Bot Token Connected' : 'Bot Token Not Saved Yet')})</div>
            <div class="ap-card-sub">
              Channel ID: <code>${apEsc(res.promo_channel_id || '1578914696059289632')}</code> &middot;
              ${res.has_bot_token
                ? 'Click <strong>Sync Channel Messages Now</strong> to process pending Discord Gmails immediately, OR run the updated <code>bot.py</code> on Velatrix / free Python host.'
                : 'Go to <strong>Discord Bot &rarr; Owner Setup</strong> and save your Official Bot Token first!'}
            </div>
          </div>
          <button type="button" class="ap-btn ap-btn-primary ap-btn-sm" onclick="apSyncPromoFromClaimsPage(this)">↻ Sync Channel Messages Now</button>
        </div>
        ${res.cron_sync_url ? `
          <div class="ap-card-body" style="padding-top:4px;display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
            <span style="font-size:12px;color:#94a3b8;font-weight:700;">24/7 Auto-Poll URL (cron-job.org):</span>
            <input class="ap-input" value="${apEsc(res.cron_sync_url)}" readonly onclick="this.select()" style="flex:1;min-width:200px;font-family:monospace;font-size:11.5px;"/>
            <button type="button" class="ap-btn ap-btn-outline ap-btn-sm" onclick="navigator.clipboard?.writeText('${apEsc(res.cron_sync_url)}'); apToast('Cron Sync URL copied!', 'success')">Copy URL</button>
          </div>` : ''}
      </div>

      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px;">
        <div class="ap-card">
          <div class="ap-card-hd">
            <div>
              <div class="ap-card-title">Testing Whitelist (Unlimited Claims)</div>
              <div class="ap-card-sub">Whitelisted Discord User IDs bypass the 1-claim limit so you can test multiple Gmails cleanly.</div>
            </div>
          </div>
          <form onsubmit="apAddPromoWhitelist(event)" class="ap-card-body" style="display:flex;flex-direction:column;gap:12px;">
            <div style="display:flex;gap:8px;flex-wrap:wrap;">
              <input id="ap-wl-discord-id" class="ap-input" placeholder="Paste Discord User ID (e.g. 123456789012345678)" style="flex:1;min-width:160px;" autocomplete="off"/>
              <button type="submit" class="ap-btn ap-btn-primary">Whitelist</button>
            </div>
            <div style="display:flex;flex-wrap:wrap;gap:8px;">${wlHtml}</div>
          </form>
        </div>

        <div class="ap-card">
          <div class="ap-card-hd">
            <div>
              <div class="ap-card-title">Auto-Assign Promo Discord Role</div>
              <div class="ap-card-sub">Bot automatically gives this Discord Role ID whenever it grants ✅ Free ${apEsc(pPlan)} Plan (${pDays}d).</div>
            </div>
          </div>
          <form onsubmit="apSavePromoRole(event)" class="ap-card-body" style="display:flex;flex-direction:column;gap:12px;">
            <div style="display:flex;gap:8px;flex-wrap:wrap;">
              <input id="ap-promo-role-id" class="ap-input" placeholder="Enter Discord Role ID (digits)" value="${apEsc(_apPromoClaimsData.promo_role_id || '')}" style="flex:1;min-width:160px;" autocomplete="off"/>
              <button type="submit" class="ap-btn ap-btn-primary">Save Role</button>
            </div>
            <div style="font-size:12px;color:#94a3b8;">
              Make sure the ELITE AUTH bot role sits higher than this target role in your Discord Server Settings &rarr; Roles.
            </div>
          </form>
        </div>
      </div>

      <div class="ap-card">
        <div class="ap-card-hd" style="flex-wrap:wrap;gap:12px;">
          <div>
            <div class="ap-card-title">Free ${apEsc(pPlan)} Plan Claims (${_apPromoClaimsData.claims.length})</div>
            <div class="ap-card-sub">All users who claimed a free plan via Gmail verification in Discord. Click <strong>Reset Limit</strong> to allow re-testing.</div>
          </div>
          <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
            <input id="ap-promo-claims-search" class="ap-input" oninput="_apRenderPromoClaimsRows(this.value)" placeholder="Search Gmail, Discord name or ID..." style="width:220px;max-width:100%;"/>
            <button class="ap-btn ap-btn-outline ap-btn-sm" onclick="apPromoClaimsPage()">Refresh</button>
          </div>
        </div>
        <div style="overflow-x:auto;">
          <table class="ap-table">
            <thead>
              <tr>
                <th>Discord User</th>
                <th>Claimed Gmail</th>
                <th>Website Account</th>
                <th>Plan Granted</th>
                <th>Claimed At</th>
                <th style="text-align:right;">Action</th>
              </tr>
            </thead>
            <tbody id="ap-promo-claims-tbody"></tbody>
          </table>
        </div>
      </div>
    </div>
  `;
  _apRenderPromoClaimsRows('');
};

window.apResetPromoClaim = async function (claimId, gmail) {
  const ok = await apConfirm({
    title: 'Reset Free Plan Claim Limit',
    message: `Reset claim limit for ${gmail || 'this user'}? This removes their claim record and reverts their free Seller trial back to Free so they can test claiming again.`,
    confirmText: 'Reset Limit',
    type: 'danger',
  });
  if (!ok) return;
  const res = await apFetch(`/discord-bot/promo-claims/${claimId}/reset`, 'POST', {});
  if (res && res.success) {
    apToast(res.message || 'Claim limit reset!', 'success');
    _apPromoClaimsData.claims = res.claims || [];
    const q = document.getElementById('ap-promo-claims-search')?.value || '';
    _apRenderPromoClaimsRows(q);
  } else {
    apToast(res?.message || 'Reset failed', 'error');
  }
};

window.apAddPromoWhitelist = async function (e) {
  e.preventDefault();
  const inp = document.getElementById('ap-wl-discord-id');
  const did = (inp?.value || '').trim();
  if (!did || !/^\d+$/.test(did)) {
    apToast('Enter a valid numeric Discord User ID.', 'error');
    return;
  }
  const res = await apFetch('/discord-bot/promo-whitelist', 'POST', { action: 'add', discord_user_id: did });
  if (res && res.success) {
    apToast(res.message || 'Whitelisted!', 'success');
    await window.apPromoClaimsPage();
  } else {
    apToast(res?.message || 'Failed to whitelist Discord ID', 'error');
  }
};

window.apRemovePromoWhitelist = async function (did) {
  const res = await apFetch('/discord-bot/promo-whitelist', 'POST', { action: 'remove', discord_user_id: did });
  if (res && res.success) {
    apToast(res.message || 'Removed from whitelist', 'success');
    await window.apPromoClaimsPage();
  } else {
    apToast(res?.message || 'Failed to remove whitelist', 'error');
  }
};

window.apSavePromoRole = async function (e) {
  e.preventDefault();
  const roleId = (document.getElementById('ap-promo-role-id')?.value || '').trim();
  if (roleId && !/^\d+$/.test(roleId)) {
    apToast('Discord Role ID must contain digits only.', 'error');
    return;
  }
  const res = await apFetch('/discord-bot/promo-role', 'POST', { promo_role_id: roleId });
  if (res && res.success) {
    apToast(res.message || 'Seller Role saved!', 'success');
    _apPromoClaimsData.promo_role_id = res.promo_role_id || '';
  } else {
    apToast(res?.message || 'Failed to save Seller Role', 'error');
  }
};

window.apSavePromoSettings = async function (e) {
  e.preventDefault();
  const promo_enabled = Boolean(document.getElementById('ap-promo-enabled')?.checked);
  const promo_plan = document.getElementById('ap-promo-plan')?.value || 'Seller';
  const promo_days = parseInt(document.getElementById('ap-promo-days')?.value || '180', 10);
  if (isNaN(promo_days) || promo_days < 1 || promo_days > 3650) {
    apToast('Days must be between 1 and 3650.', 'error');
    return;
  }
  const res = await apFetch('/discord-bot/promo-settings', 'POST', {
    promo_enabled,
    promo_plan,
    promo_days,
  });
  if (res && res.success) {
    apToast(res.message || 'Promo config saved!', 'success');
    await window.apPromoClaimsPage();
  } else {
    apToast(res?.message || 'Failed to save promo config', 'error');
  }
};


window.apSyncPromoFromClaimsPage = async function (btnEl) {
  if (btnEl) { btnEl.disabled = true; btnEl.textContent = 'Syncing Discord...'; }
  const res = await apFetch('/discord-bot/poll-promo', 'POST', {});
  if (btnEl) { btnEl.disabled = false; btnEl.textContent = '↻ Sync Channel Messages Now'; }
  if (res && res.ok) {
    apToast(res.message || 'Promo channel synced!', 'success');
    await window.apPromoClaimsPage();
  } else {
    apToast(res?.message || 'Sync failed — check Bot Token & Channel permissions.', 'error');
  }
};


// ── Lightweight Button Pointer Highlight (No GPU 3D Layer Thrash) ──────────────
document.addEventListener('pointermove', function(e) {
  if (e.pointerType === 'touch') return;
  const btn = e.target.closest?.('.ap-btn, .authcloud-btn-primary, .btn-hero-primary, button');
  if (btn) {
    const r = btn.getBoundingClientRect();
    btn.style.setProperty('--rx', (e.clientX - r.left).toFixed(0) + 'px');
    btn.style.setProperty('--ry', (e.clientY - r.top).toFixed(0) + 'px');
  }
}, { passive: true });
