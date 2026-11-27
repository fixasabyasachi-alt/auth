/** Panel login accounts (super admin). */

async function renderPanelUsers() {
  const me = await apiFetch('/api/auth/me');
  const isSuper = me.success && me.user?.role === 'super_admin';

  if (!isSuper) {
    document.getElementById('content').innerHTML = `
      <div class="card" style="max-width:520px">
        <div class="card-body empty">
          <p>Only <strong>Super Admin</strong> can create and manage panel login accounts.</p>
          <p style="margin-top:8px;font-size:12px">Your role: <span class="badge badge-muted">${me.user?.role || 'unknown'}</span></p>
        </div>
      </div>`;
    return;
  }

  const res = await apiFetch('/api/panel/users');
  const users = res.data || [];

  document.getElementById('content').innerHTML = `
    <div class="card">
      <div class="card-header">
        <div>
          <div class="card-title">Panel Accounts</div>
          <div class="card-sub">Create login usernames for this management panel</div>
        </div>
        <button class="btn btn-primary btn-sm" type="button" onclick="openCreatePanelUserModal()">+ Create User</button>
      </div>
      <div class="card-body" style="padding:0">
        ${users.length === 0 ? '<div class="empty"><p>No panel users yet.</p></div>' : `
          <table class="users-table">
            <thead><tr>
              <th>Username</th><th>Display name</th><th>Role</th><th>Limit</th><th>Actions</th>
            </tr></thead>
            <tbody>
              ${users.map((u) => `
                <tr>
                  <td><strong>${escapeHtml(u.username)}</strong></td>
                  <td>${escapeHtml(u.display_name)}</td>
                  <td><span class="badge ${panelRoleBadge(u.role)}">${panelRoleLabel(u.role)}</span></td>
                  <td><span class="badge badge-muted">${u.limit || 5}</span></td>
                  <td style="display:flex;gap:6px;flex-wrap:wrap">
                    <button class="btn btn-ghost btn-sm" type="button" onclick="openEditPanelUserModal('${escapeAttr(u.username)}','${escapeAttr(u.display_name)}','${escapeAttr(u.role)}',${u.limit || 5})">Edit</button>
                    <button class="btn btn-red btn-sm" type="button" onclick="deletePanelUser('${escapeAttr(u.username)}')">Delete</button>
                  </td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        `}
      </div>
    </div>
    <div style="margin-top:12px;padding:12px;background:var(--bg2);border:1px solid var(--border);border-radius:8px;font-size:12px;color:var(--muted)">
      <strong style="color:var(--text)">Roles:</strong>
      Super Admin — full access + create users · Admin — panel access · User — standard access
    </div>
  `;
}

function panelRoleBadge(r) {
  return { super_admin: 'badge-purple', admin: 'badge-gold', user: 'badge-blue', bypass_bot: 'badge-red' }[r] || 'badge-muted';
}

function panelRoleLabel(r) {
  return { super_admin: 'Super Admin', admin: 'Admin', user: 'User', bypass_bot: '⏱ Bypass Bot' }[r] || r;
}

function escapeHtml(s) {
  return String(s)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function escapeAttr(s) {
  return escapeHtml(s).replace(/'/g, '&#39;');
}

function openCreatePanelUserModal() {
  document.getElementById('panel-user-modal-title').textContent = 'Create Panel User';
  document.getElementById('panel-user-username').value = '';
  document.getElementById('panel-user-username').disabled = false;
  document.getElementById('panel-user-password').value = '';
  document.getElementById('panel-user-password').required = true;
  document.getElementById('panel-user-display').value = '';
  document.getElementById('panel-user-role').value = 'user';
  document.getElementById('panel-user-limit').value = '5';
  document.getElementById('panel-user-modal').classList.remove('hidden');
  document.getElementById('panel-user-form').dataset.mode = 'create';
}

function openEditPanelUserModal(username, displayName, role, limit) {
  document.getElementById('panel-user-modal-title').textContent = 'Edit Panel User';
  document.getElementById('panel-user-username').value = username;
  document.getElementById('panel-user-username').disabled = true;
  document.getElementById('panel-user-password').value = '';
  document.getElementById('panel-user-password').required = false;
  document.getElementById('panel-user-display').value = displayName;
  document.getElementById('panel-user-role').value = role;
  document.getElementById('panel-user-limit').value = limit || '5';
  document.getElementById('panel-user-modal').classList.remove('hidden');
  document.getElementById('panel-user-form').dataset.mode = 'edit';
}

async function submitPanelUserForm(e) {
  e.preventDefault();
  const mode = document.getElementById('panel-user-form').dataset.mode;
  const username = document.getElementById('panel-user-username').value.trim();
  const password = document.getElementById('panel-user-password').value;
  const display_name = document.getElementById('panel-user-display').value.trim();
  const role = document.getElementById('panel-user-role').value;
  const limit = parseInt(document.getElementById('panel-user-limit').value) || 5;

  if (mode === 'create' && !password) {
    toast('Password is required for new users', 'error');
    return;
  }

  let res;
  if (mode === 'create') {
    res = await apiFetch('/api/panel/users', 'POST', {
      username,
      password,
      display_name: display_name || username,
      role,
      limit,
    });
  } else {
    const body = { display_name: display_name || username, role, limit };
    if (password) body.password = password;
    res = await apiFetch(`/api/panel/users/${encodeURIComponent(username)}`, 'PATCH', body);
  }

  toast(res.message || (res.success ? 'Saved' : 'Failed'), res.success ? 'success' : 'error');
  if (res.success) {
    closeModal('panel-user-modal');
    await renderPanelUsers();
    loadPanelUser();
  }
}

async function deletePanelUser(username) {
  if (!confirm(`Delete panel user "${username}"?`)) return;
  const res = await apiFetch(`/api/panel/users/${encodeURIComponent(username)}`, 'DELETE');
  toast(res.message || (res.success ? 'Deleted' : 'Failed'), res.success ? 'success' : 'error');
  if (res.success) await renderPanelUsers();
}
