/** SPA-style page routing inside the panel. */

let currentPage = 'dashboard';

const pageConfig = {
  dashboard: { title: 'Dashboard', sub: 'Manage your registered UIDs', actions: true },
  settings: { title: 'Bot Settings', sub: 'Discord bot configuration & hosting', actions: false },
  portal: { title: 'Free Portal', sub: 'Create a public claim page — share your link and let anyone grab a free trial', actions: false },
  'panel-users': { title: 'Panel Users', sub: 'Create and manage panel login accounts', actions: false },
  clients: { title: 'Clients', sub: 'Manage client accounts and their registered UIDs', actions: false },
  products: { title: 'Products', sub: 'Configure products listed on the public homepage', actions: false },
  'site-config': { title: 'Site Config', sub: 'Manage notice banner, maintenance mode, and WhatsApp number', actions: false },
  users: { title: 'Discord Users', sub: 'Guild members and role management', actions: false },
  activity: { title: 'My Activity', sub: 'Recent actions and API calls', actions: false },
  api: { title: 'API Docs', sub: 'Integration reference & endpoints', actions: false },
  // ── Auth Platform ──
  'auth-apps': { title: 'Applications', sub: 'Manage your protected applications', actions: false },
  'auth-creds': { title: 'Create User', sub: 'Username/password pairs for your apps', actions: false },
  'auth-keys': { title: 'License Keys', sub: 'Generate and manage license keys', actions: false },
  'auth-webhooks': { title: 'Webhooks', sub: 'Real-time event notifications', actions: false },
  'auth-platform-users': { title: 'Platform Users', sub: 'Manage auth platform accounts', actions: false },
  'auth-sdk': { title: 'SDK & API', sub: 'Download SDKs and manage API keys', actions: false },
};

function navigate(page) {
  currentPage = page;
  document.querySelectorAll('.nav-item').forEach((el) => el.classList.remove('active'));
  document.querySelector(`[data-page="${page}"]`)?.classList.add('active');

  const cfg = pageConfig[page];
  document.getElementById('page-title').textContent = cfg ? cfg.title : page;
  document.getElementById('page-sub').textContent = cfg ? cfg.sub : '';
  document.getElementById('topbar-actions').style.display = (cfg && cfg.actions) ? 'flex' : 'none';
  renderPage(page);
}

async function renderPage(page) {
  const c = document.getElementById('content');
  c.innerHTML = '<div style="padding:40px;text-align:center;color:var(--muted)">Loading...</div>';

  switch (page) {
    case 'dashboard':      await renderDashboard(); break;
    case 'settings':       renderSettings(); break;
    case 'portal':         renderPortal(); break;
    case 'panel-users':    await renderPanelUsers(); break;
    case 'clients':        await renderClients(); break;
    case 'products':       await renderProducts(); break;
    case 'site-config':    await renderSiteConfig(); break;
    case 'users':          await renderUsers(); break;
    case 'activity':       renderActivity(); break;
    case 'api':            renderApi(); break;
    // Auth Platform
    case 'auth-apps':             await renderAuthApps(); break;
    case 'auth-creds':            await renderAuthCreds(); break;
    case 'auth-keys':             await renderAuthKeys(); break;
    case 'auth-webhooks':         await renderAuthWebhooks(); break;
    case 'auth-platform-users':   await renderAuthPlatformUsers(); break;
    case 'auth-sdk':              await renderAuthSdk(); break;
    default: break;
  }
}
