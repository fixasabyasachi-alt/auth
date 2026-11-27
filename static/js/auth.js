/** Panel session user display and logout. */

async function loadPanelUser() {
  const res = await apiFetch('/api/auth/me');
  if (!res.success || !res.user) return;

  const { display_name, role } = res.user;
  const letter = (display_name || '?')[0].toUpperCase();

  const avatar = document.getElementById('user-avatar');
  const nameEl = document.getElementById('user-display-name');
  const roleEl = document.getElementById('user-role-label');

  if (avatar) avatar.textContent = letter;
  if (nameEl) nameEl.textContent = display_name;
  if (roleEl) roleEl.textContent = role.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());

  const panelNav = document.getElementById('nav-panel-users');
  if (panelNav) panelNav.style.display = role === 'super_admin' ? '' : 'none';

  const superAdminNavs = ['nav-clients', 'nav-products', 'nav-site-config'];
  superAdminNavs.forEach(id => {
    const el = document.getElementById(id);
    if (el) el.style.display = role === 'super_admin' ? '' : 'none';
  });

  // Show Platform Users nav only for super_admin
  const authPuNav = document.getElementById('nav-auth-platform-users');
  if (authPuNav) authPuNav.style.display = role === 'super_admin' ? '' : 'none';
}

async function logout() {
  await apiFetch('/api/auth/logout', 'POST', {});
  window.location.href = '/login';
}
