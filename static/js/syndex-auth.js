/** SynDex Auth Platform — Applications, Credentials, License Keys, Webhooks, Platform Users, SDK */

// ── Shared helpers ──────────────────────────────────────────────────────────

function escapeHtml(s) {
  return String(s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

function escapeAttr(s) { return String(s||'').replace(/"/g,'&quot;'); }

function authCard(html) {
  return `<div class="card" style="animation:fadeUp .4s ease both">${html}</div>`;
}

function authEmpty(msg) {
  return `<div class="empty" style="padding:48px;text-align:center;color:var(--muted)"><p>${msg}</p></div>`;
}

function authStatusBadge(cred) {
  if (cred.banned) return `<span class="badge badge-red">Banned</span>`;
  if (!cred.active) return `<span class="badge badge-muted">Paused</span>`;
  return `<span class="badge badge-green">Active</span>`;
}


// ── Applications ────────────────────────────────────────────────────────────

async function renderAuthApps() {
  const res = await apiFetch('/api/auth-platform/applications');
  const apps = res.data || [];
  const content = document.getElementById('content');

  content.innerHTML = authCard(`
    <div class="card-header">
      <div>
        <div class="card-title">Applications</div>
        <div class="card-sub">Each app gets a unique 8-digit ID. Creating an app costs 10 credits.</div>
      </div>
      <button class="btn btn-primary btn-sm" onclick="openAuthAppModal()">+ New Application</button>
    </div>
    <div class="card-body" style="padding:0">
      ${apps.length === 0 ? authEmpty('No applications yet. Click "+ New Application" to create one.') : `
        <div style="overflow-x:auto">
        <table class="users-table">
          <thead><tr>
            <th>Name</th><th>App ID</th><th>Version</th><th>Secret</th><th>Credentials</th><th>Created</th><th>Actions</th>
          </tr></thead>
          <tbody>
            ${apps.map(a => `
            <tr>
              <td><strong>${escapeHtml(a.name)}</strong><br/><small style="color:var(--muted)">${escapeHtml(a.description||'')}</small></td>
              <td><span style="font-family:var(--mono);color:var(--accent);font-size:13px">${escapeHtml(a.app_id)}</span></td>
              <td><span class="badge badge-muted">${escapeHtml(a.version||'1.0.0')}</span></td>
              <td><span style="font-family:var(--mono);font-size:11px;color:var(--muted)">••••••••<button class="btn btn-ghost btn-sm" style="margin-left:6px;padding:2px 6px" onclick="copyToClip('${escapeAttr(a.secret||'')}')">Copy</button></span></td>
              <td><span class="badge badge-blue">${a.credential_count||0} users</span></td>
              <td style="font-size:11px;color:var(--muted)">${escapeHtml(a.created_at||'')}</td>
              <td>
                <div style="display:flex;gap:5px">
                  <button class="btn btn-ghost btn-sm" onclick="openAuthAppEditModal(${a.id},'${escapeAttr(a.name)}','${escapeAttr(a.description||'')}','${escapeAttr(a.version||'1.0.0')}')">Edit</button>
                  <button class="btn btn-red btn-sm" onclick="deleteAuthApp(${a.id})">🗑</button>
                </div>
              </td>
            </tr>`).join('')}
          </tbody>
        </table>
        </div>
      `}
    </div>
  `);

  _ensureAuthAppModal();
}


function copyToClip(text, btnElement = null) {
  if (text === null || text === undefined) text = '';
  text = String(text);
  const btn = btnElement || (window.event && window.event.target ? window.event.target.closest('button') : null);

  const onSuccess = () => {
    toast('Copied to clipboard!', 'success');
    if (btn) {
      const origText = btn.innerHTML;
      btn.innerHTML = '✓ Copied!';
      setTimeout(() => { btn.innerHTML = origText; }, 1500);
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
      if (successful) onSuccess();
      else toast('Copy failed', 'error');
    } catch (e) {
      toast('Copy failed', 'error');
    }
  };

  if (navigator.clipboard && window.isSecureContext) {
    navigator.clipboard.writeText(text).then(onSuccess).catch(fallbackCopy);
  } else {
    fallbackCopy();
  }
}

function _ensureAuthAppModal() {
  if (document.getElementById('auth-app-modal')) return;
  const m = document.createElement('div');
  m.className = 'modal-overlay hidden'; m.id = 'auth-app-modal';
  m.innerHTML = `
    <div class="modal">
      <div class="modal-header">
        <h3 id="auth-app-modal-title">New Application</h3>
        <button class="modal-close" onclick="closeModal('auth-app-modal')">×</button>
      </div>
      <div class="modal-body">
        <input type="hidden" id="auth-app-id"/>
        <div class="form-group">
          <label class="form-label">Application Name</label>
          <input class="form-input" id="auth-app-name" placeholder="e.g. My Cheat Loader"/>
        </div>
        <div class="form-group">
          <label class="form-label">Description</label>
          <input class="form-input" id="auth-app-desc" placeholder="Optional description"/>
        </div>
        <div class="form-group">
          <label class="form-label">Version</label>
          <input class="form-input" id="auth-app-ver" placeholder="1.0.0" value="1.0.0"/>
        </div>
        <p style="font-size:11px;color:var(--muted);margin-bottom:16px">💡 Creating an app costs <strong>10 credits</strong>. Editing is free.</p>
        <button class="btn btn-primary" style="width:100%;justify-content:center" onclick="submitAuthApp()">Save Application</button>
      </div>
    </div>`;
  document.body.appendChild(m);
}

function openAuthAppModal() {
  _ensureAuthAppModal();
  document.getElementById('auth-app-modal-title').textContent = 'New Application';
  document.getElementById('auth-app-id').value = '';
  document.getElementById('auth-app-name').value = '';
  document.getElementById('auth-app-desc').value = '';
  document.getElementById('auth-app-ver').value = '1.0.0';
  document.getElementById('auth-app-modal').classList.remove('hidden');
}

function openAuthAppEditModal(id, name, desc, ver) {
  _ensureAuthAppModal();
  document.getElementById('auth-app-modal-title').textContent = 'Edit Application';
  document.getElementById('auth-app-id').value = id;
  document.getElementById('auth-app-name').value = name;
  document.getElementById('auth-app-desc').value = desc;
  document.getElementById('auth-app-ver').value = ver;
  document.getElementById('auth-app-modal').classList.remove('hidden');
}

async function submitAuthApp() {
  const id = document.getElementById('auth-app-id').value;
  const name = document.getElementById('auth-app-name').value.trim();
  const description = document.getElementById('auth-app-desc').value.trim();
  const version = document.getElementById('auth-app-ver').value.trim() || '1.0.0';
  if (!name) { toast('Application name required', 'error'); return; }
  let res;
  if (id) {
    res = await apiFetch(`/api/auth-platform/applications/${id}/settings`, 'PUT', { name, description, version });
  } else {
    res = await apiFetch('/api/auth-platform/applications', 'POST', { name, description, version });
  }
  if (res.success) {
    toast(id ? 'Application updated!' : 'Application created!', 'success');
    closeModal('auth-app-modal');
    await renderAuthApps();
  } else {
    toast(res.message || 'Failed', 'error');
  }
}

async function deleteAuthApp(id) {
  if (!confirm('Delete this application? All credentials for it will also be deleted.')) return;
  const res = await apiFetch(`/api/auth-platform/applications/${id}`, 'DELETE');
  if (res.success) { toast('Application deleted', 'success'); await renderAuthApps(); }
  else toast(res.message || 'Failed', 'error');
}


// ── Auth Credentials ────────────────────────────────────────────────────────

async function renderAuthCreds() {
  const [credsRes, appsRes] = await Promise.all([
    apiFetch('/api/auth-platform/credentials'),
    apiFetch('/api/auth-platform/applications'),
  ]);
  const creds = credsRes.data || [];
  const apps = appsRes.data || [];

  document.getElementById('content').innerHTML = authCard(`
    <div class="card-header">
      <div>
        <div class="card-title">Auth Credentials</div>
        <div class="card-sub">Username/password pairs for your apps. Creating a user costs 1 credit.</div>
      </div>
      <button class="btn btn-primary btn-sm" onclick="openCredModal()">+ Add Credential</button>
    </div>
    <div class="card-body" style="padding:0">
      ${creds.length === 0 ? authEmpty('No credentials yet. Add one to get started.') : `
        <div style="overflow-x:auto">
        <table class="users-table">
          <thead><tr>
            <th>Username</th><th>Password</th><th>Application</th><th>HWID</th><th>Expires</th><th>Status</th><th>Actions</th>
          </tr></thead>
          <tbody>
            ${creds.map(c => `
            <tr>
              <td><strong style="font-family:var(--mono)">${escapeHtml(c.username)}</strong></td>
              <td><span style="font-family:var(--mono);color:var(--muted)">••••••</span>
                <button class="btn btn-ghost btn-sm" style="padding:2px 6px;margin-left:4px" onclick="copyToClip('${escapeAttr(c.password||'')}')">Copy</button>
              </td>
              <td><span class="badge badge-blue">${escapeHtml(c.app_name||'')}</span></td>
              <td style="font-size:11px;font-family:var(--mono)">${escapeHtml(c.hwid||'none')}</td>
              <td style="font-size:11px">${escapeHtml(c.expires_at||'')}</td>
              <td>${authStatusBadge(c)}</td>
              <td>
                <div style="display:flex;gap:4px;flex-wrap:wrap">
                  <button class="btn btn-ghost btn-sm" onclick="toggleCred(${c.id})">${c.active&&!c.banned?'Pause':'Resume'}</button>
                  <button class="btn btn-ghost btn-sm" onclick="openExtendCredModal(${c.id})">+Days</button>
                  <button class="btn btn-ghost btn-sm" onclick="banCred(${c.id},'${escapeAttr(c.banned||'')}')">${c.banned?'Unban':'Ban'}</button>
                  <button class="btn btn-red btn-sm" onclick="deleteCred(${c.id})">🗑</button>
                </div>
              </td>
            </tr>`).join('')}
          </tbody>
        </table>
        </div>
      `}
    </div>
  `);

  _ensureCredModals(apps);
}


function _ensureCredModals(apps) {
  if (document.getElementById('cred-modal')) return;
  const appOpts = (apps||[]).map(a => `<option value="${a.id}">${escapeHtml(a.name)} (${a.app_id})</option>`).join('');
  const m = document.createElement('div');
  m.className = 'modal-overlay hidden'; m.id = 'cred-modal';
  m.innerHTML = `
    <div class="modal">
      <div class="modal-header"><h3>Add Credential</h3><button class="modal-close" onclick="closeModal('cred-modal')">×</button></div>
      <div class="modal-body">
        <div class="form-group"><label class="form-label">Application</label>
          <select class="form-input role-select" id="cred-app-id" style="width:100%"><option value="">Select app...</option>${appOpts}</select></div>
        <div class="form-row">
          <div class="form-group"><label class="form-label">Username</label><input class="form-input" id="cred-username" placeholder="username"/></div>
          <div class="form-group"><label class="form-label">Password</label><input class="form-input" id="cred-password" placeholder="password"/></div>
        </div>
        <div class="form-row">
          <div class="form-group"><label class="form-label">Days</label><input class="form-input" id="cred-days" type="number" value="30" min="1"/></div>
          <div class="form-group"><label class="form-label">HWID</label>
            <select class="form-input role-select" id="cred-hwid" style="width:100%">
              <option value="none">None (No lock)</option>
              <option value="single">Single (Lock on first use)</option>
              <option value="multi">Multi (Allow any)</option>
            </select></div>
        </div>
        <div class="form-group"><label class="form-label">Notes (optional)</label><input class="form-input" id="cred-notes" placeholder="Optional notes"/></div>
        <button class="btn btn-primary" style="width:100%;justify-content:center;margin-top:8px" onclick="submitCred()">Create Credential</button>
      </div>
    </div>`;
  document.body.appendChild(m);

  const m2 = document.createElement('div');
  m2.className = 'modal-overlay hidden'; m2.id = 'cred-extend-modal';
  m2.innerHTML = `
    <div class="modal" style="max-width:340px">
      <div class="modal-header"><h3>Extend Expiry</h3><button class="modal-close" onclick="closeModal('cred-extend-modal')">×</button></div>
      <div class="modal-body">
        <input type="hidden" id="cred-extend-id"/>
        <div class="form-group"><label class="form-label">Extra Days</label><input class="form-input" id="cred-extend-days" type="number" value="30" min="1"/></div>
        <button class="btn btn-primary" style="width:100%;justify-content:center" onclick="submitExtendCred()">Add Days</button>
      </div>
    </div>`;
  document.body.appendChild(m2);
}

function openCredModal() { document.getElementById('cred-modal')?.classList.remove('hidden'); }
function openExtendCredModal(id) {
  document.getElementById('cred-extend-id').value = id;
  document.getElementById('cred-extend-days').value = 30;
  document.getElementById('cred-extend-modal').classList.remove('hidden');
}

async function submitCred() {
  const app_id = document.getElementById('cred-app-id').value;
  const username = document.getElementById('cred-username').value.trim();
  const password = document.getElementById('cred-password').value.trim();
  const days = parseInt(document.getElementById('cred-days').value) || 30;
  const hwid = document.getElementById('cred-hwid').value;
  const notes = document.getElementById('cred-notes').value.trim();
  if (!app_id || !username || !password) { toast('Application, username and password required', 'error'); return; }
  const res = await apiFetch('/api/auth-platform/credentials', 'POST', { application_id: parseInt(app_id), username, password, days, hwid, notes });
  if (res.success) { toast('Credential created!', 'success'); closeModal('cred-modal'); await renderAuthCreds(); }
  else toast(res.message || 'Failed', 'error');
}

async function toggleCred(id) {
  const res = await apiFetch(`/api/auth-platform/credentials/${id}/toggle`, 'POST');
  if (res.success) { toast('Status toggled', 'success'); await renderAuthCreds(); }
  else toast(res.message || 'Failed', 'error');
}

async function submitExtendCred() {
  const id = document.getElementById('cred-extend-id').value;
  const days = parseInt(document.getElementById('cred-extend-days').value) || 30;
  const res = await apiFetch(`/api/auth-platform/credentials/${id}/extend`, 'POST', { days });
  if (res.success) { toast(`+${days} days added`, 'success'); closeModal('cred-extend-modal'); await renderAuthCreds(); }
  else toast(res.message || 'Failed', 'error');
}

async function banCred(id, currentBan) {
  const action = currentBan ? 'unban' : 'ban';
  if (!confirm(`${action.charAt(0).toUpperCase()+action.slice(1)} this credential?`)) return;
  const reason = currentBan ? '' : (prompt('Ban reason (optional):') || '');
  const res = await apiFetch(`/api/auth-platform/credentials/${id}/ban`, 'POST', { reason });
  if (res.success) { toast(`Credential ${action}ned`, 'success'); await renderAuthCreds(); }
  else toast(res.message || 'Failed', 'error');
}

async function deleteCred(id) {
  if (!confirm('Delete this credential?')) return;
  const res = await apiFetch(`/api/auth-platform/credentials/${id}`, 'DELETE');
  if (res.success) { toast('Deleted', 'success'); await renderAuthCreds(); }
  else toast(res.message || 'Failed', 'error');
}


// ── License Keys ────────────────────────────────────────────────────────────

async function renderAuthKeys() {
  const res = await apiFetch('/api/auth-platform/keys');
  const keys = res.data || [];

  document.getElementById('content').innerHTML = authCard(`
    <div class="card-header">
      <div><div class="card-title">License Keys</div><div class="card-sub">ELITE-XXXXX format keys. Used for self-registration via client SDK.</div></div>
      <button class="btn btn-primary btn-sm" onclick="openKeyModal()">+ Generate Key</button>
    </div>
    <div class="card-body" style="padding:0">
      ${keys.length === 0 ? authEmpty('No license keys yet. Generate one to allow self-registration.') : `
        <div style="overflow-x:auto">
        <table class="users-table">
          <thead><tr><th>Key</th><th>Type</th><th>Assigned To</th><th>Days</th><th>Created</th><th>Expires</th><th>Used</th><th>Actions</th></tr></thead>
          <tbody>
            ${keys.map(k => `
            <tr>
              <td>
                <span style="font-family:var(--mono);font-size:12px;color:var(--accent);letter-spacing:0.5px">${escapeHtml(k.key_value)}</span>
                <button class="btn btn-ghost btn-sm" style="margin-left:6px;padding:2px 6px" onclick="copyToClip('${escapeAttr(k.key_value)}')">Copy</button>
              </td>
              <td><span class="badge badge-muted">${escapeHtml(k.key_type||'standard')}</span></td>
              <td style="font-size:12px">${escapeHtml(k.assigned_to||'—')}</td>
              <td>${k.days}</td>
              <td style="font-size:11px;color:var(--muted)">${escapeHtml(k.created_at||'')}</td>
              <td style="font-size:11px;color:var(--muted)">${escapeHtml(k.expires_at||'')}</td>
              <td>${k.used ? '<span class="badge badge-muted">Used</span>' : '<span class="badge badge-green">Unused</span>'}</td>
              <td><button class="btn btn-red btn-sm" onclick="deleteKey(${k.id})">🗑</button></td>
            </tr>`).join('')}
          </tbody>
        </table>
        </div>
      `}
    </div>
  `);

  _ensureKeyModal();
}

function _ensureKeyModal() {
  if (document.getElementById('key-modal')) return;
  const m = document.createElement('div');
  m.className = 'modal-overlay hidden'; m.id = 'key-modal';
  m.innerHTML = `
    <div class="modal" style="max-width:420px">
      <div class="modal-header"><h3>Generate License Key</h3><button class="modal-close" onclick="closeModal('key-modal')">×</button></div>
      <div class="modal-body">
        <div class="form-row">
          <div class="form-group">
            <label class="form-label">Key Type</label>
            <select class="form-input role-select" id="key-type" style="width:100%">
              <option value="standard">Standard</option>
              <option value="premium">Premium</option>
              <option value="lifetime">Lifetime</option>
              <option value="trial">Trial</option>
            </select>
          </div>
          <div class="form-group"><label class="form-label">Days</label><input class="form-input" id="key-days" type="number" value="30" min="1"/></div>
        </div>
        <div class="form-group"><label class="form-label">Assign To (optional)</label><input class="form-input" id="key-assign" placeholder="e.g. discord username"/></div>
        <div class="form-group"><label class="form-label">Notes (optional)</label><input class="form-input" id="key-notes" placeholder="Order ID, etc."/></div>
        <button class="btn btn-primary" style="width:100%;justify-content:center" onclick="submitKey()">Generate</button>
      </div>
    </div>`;
  document.body.appendChild(m);
}

function openKeyModal() { document.getElementById('key-modal')?.classList.remove('hidden'); }

async function submitKey() {
  const key_type = document.getElementById('key-type').value;
  const days = parseInt(document.getElementById('key-days').value) || 30;
  const assigned_to = document.getElementById('key-assign').value.trim();
  const notes = document.getElementById('key-notes').value.trim();
  const res = await apiFetch('/api/auth-platform/keys', 'POST', { key_type, days, assigned_to, notes });
  if (res.success) {
    toast('Key generated!', 'success');
    closeModal('key-modal');
    await renderAuthKeys();
  } else toast(res.message || 'Failed', 'error');
}

async function deleteKey(id) {
  if (!confirm('Delete this license key?')) return;
  const res = await apiFetch(`/api/auth-platform/keys/${id}`, 'DELETE');
  if (res.success) { toast('Key deleted', 'success'); await renderAuthKeys(); }
  else toast(res.message || 'Failed', 'error');
}


// ── Webhooks ────────────────────────────────────────────────────────────────

async function renderAuthWebhooks() {
  const res = await apiFetch('/api/auth-platform/webhooks');
  const whs = res.data || [];

  document.getElementById('content').innerHTML = authCard(`
    <div class="card-header">
      <div><div class="card-title">Webhooks</div><div class="card-sub">Receive real-time event notifications via HTTP POST.</div></div>
      <button class="btn btn-primary btn-sm" onclick="openWebhookModal()">+ Add Webhook</button>
    </div>
    <div class="card-body" style="padding:0">
      ${whs.length === 0 ? authEmpty('No webhooks configured yet.') : `
        <div style="overflow-x:auto">
        <table class="users-table">
          <thead><tr><th>URL</th><th>Events</th><th>Secret</th><th>Status</th><th>Last Trigger</th><th>Actions</th></tr></thead>
          <tbody>
            ${whs.map(w => `
            <tr>
              <td style="font-family:var(--mono);font-size:11px;max-width:200px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${escapeHtml(w.url)}</td>
              <td style="font-size:11px">${escapeHtml(w.events||'all')}</td>
              <td style="font-size:11px;color:var(--muted)">${w.secret ? '••••••' : '—'}</td>
              <td>${w.active ? '<span class="badge badge-green">Active</span>' : '<span class="badge badge-muted">Inactive</span>'}</td>
              <td style="font-size:11px;color:var(--muted)">${escapeHtml(w.last_trigger||'Never')}</td>
              <td><button class="btn btn-red btn-sm" onclick="deleteWebhook(${w.id})">🗑</button></td>
            </tr>`).join('')}
          </tbody>
        </table>
        </div>
      `}
    </div>
  `);
  _ensureWebhookModal();
}

function _ensureWebhookModal() {
  if (document.getElementById('webhook-modal')) return;
  const events = ['login','register','logout','ban','expire','keyuse'];
  const evChecks = events.map(e => `<label style="display:flex;align-items:center;gap:6px;font-size:13px;margin-bottom:6px"><input type="checkbox" id="wh-ev-${e}" style="accent-color:var(--accent)"/>${e}</label>`).join('');
  const m = document.createElement('div');
  m.className = 'modal-overlay hidden'; m.id = 'webhook-modal';
  m.innerHTML = `
    <div class="modal">
      <div class="modal-header"><h3>Add Webhook</h3><button class="modal-close" onclick="closeModal('webhook-modal')">×</button></div>
      <div class="modal-body">
        <div class="form-group"><label class="form-label">Endpoint URL</label><input class="form-input" id="wh-url" placeholder="https://your-server.com/webhook"/></div>
        <div class="form-group"><label class="form-label">Events</label>${evChecks}</div>
        <div class="form-group"><label class="form-label">Secret (optional)</label><input class="form-input" id="wh-secret" placeholder="Used to verify payload signature"/></div>
        <button class="btn btn-primary" style="width:100%;justify-content:center" onclick="submitWebhook()">Create Webhook</button>
      </div>
    </div>`;
  document.body.appendChild(m);
}

function openWebhookModal() { document.getElementById('webhook-modal')?.classList.remove('hidden'); }

async function submitWebhook() {
  const url = document.getElementById('wh-url').value.trim();
  if (!url) { toast('URL required', 'error'); return; }
  const events = ['login','register','logout','ban','expire','keyuse']
    .filter(e => document.getElementById(`wh-ev-${e}`)?.checked).join(',') || 'all';
  const secret = document.getElementById('wh-secret').value.trim();
  const res = await apiFetch('/api/auth-platform/webhooks', 'POST', { url, events, secret });
  if (res.success) { toast('Webhook created!', 'success'); closeModal('webhook-modal'); await renderAuthWebhooks(); }
  else toast(res.message || 'Failed', 'error');
}

async function deleteWebhook(id) {
  if (!confirm('Delete this webhook?')) return;
  const res = await apiFetch(`/api/auth-platform/webhooks/${id}`, 'DELETE');
  if (res.success) { toast('Webhook deleted', 'success'); await renderAuthWebhooks(); }
  else toast(res.message || 'Failed', 'error');
}


// ── Platform Users ───────────────────────────────────────────────────────────

async function renderAuthPlatformUsers() {
  const meRes = await apiFetch('/api/auth/me');
  const panelRole = meRes.user?.role || '';
  if (panelRole !== 'super_admin') {
    document.getElementById('content').innerHTML = authCard(`
      <div class="card-body empty"><p>Only <strong>Super Admin</strong> can manage Platform Users.</p></div>`);
    return;
  }

  const res = await apiFetch('/api/auth-platform/platform-users');
  const users = res.data || [];

  document.getElementById('content').innerHTML = authCard(`
    <div class="card-header">
      <div><div class="card-title">Platform Users</div><div class="card-sub">Auth platform accounts (separate from panel login accounts).</div></div>
      <button class="btn btn-primary btn-sm" onclick="openAuthPuModal()">+ Create User</button>
    </div>
    <div class="card-body" style="padding:0">
      ${users.length === 0 ? authEmpty('No platform users found.') : `
        <div style="overflow-x:auto">
        <table class="users-table">
          <thead><tr><th>Username</th><th>Email</th><th>Role</th><th>Plan</th><th>Credits</th><th>Owner ID</th><th>Created</th><th>Actions</th></tr></thead>
          <tbody>
            ${users.map(u => `
            <tr>
              <td><strong>${escapeHtml(u.username)}</strong>${u.display_name && u.display_name !== u.username ? `<br/><small style="color:var(--muted)">${escapeHtml(u.display_name)}</small>` : ''}</td>
              <td style="font-size:12px">${escapeHtml(u.email||'—')}</td>
              <td><span class="badge ${u.role==='superadmin'?'badge-red':u.role==='admin'?'badge-gold':'badge-muted'}">${escapeHtml(u.role)}</span></td>
              <td><span class="badge badge-blue">${escapeHtml(u.plan||'Free')}</span></td>
              <td style="font-family:var(--mono)">${u.credits}</td>
              <td style="font-family:var(--mono);font-size:10px;color:var(--muted)">${escapeHtml(u.owner_id||'')}</td>
              <td style="font-size:11px;color:var(--muted)">${escapeHtml(u.created_at||'')}</td>
              <td>
                <div style="display:flex;gap:5px">
                  <button class="btn btn-ghost btn-sm" onclick="openAuthPuEditModal(${u.id},'${escapeAttr(u.username)}','${escapeAttr(u.email||'')}','${escapeAttr(u.role)}','${escapeAttr(u.plan||'Free')}',${u.credits},'${escapeAttr(u.display_name||'')}')">Edit</button>
                  <button class="btn btn-red btn-sm" onclick="deleteAuthPu(${u.id})">🗑</button>
                </div>
              </td>
            </tr>`).join('')}
          </tbody>
        </table>
        </div>
      `}
    </div>
  `);
  _ensureAuthPuModal();
}

function _ensureAuthPuModal() {
  if (document.getElementById('auth-pu-modal')) return;
  const roles = ['superadmin','admin','reseller','free_user'].map(r => `<option value="${r}">${r}</option>`).join('');
  const m = document.createElement('div');
  m.className = 'modal-overlay hidden'; m.id = 'auth-pu-modal';
  m.innerHTML = `
    <div class="modal">
      <div class="modal-header"><h3 id="auth-pu-title">Create Platform User</h3><button class="modal-close" onclick="closeModal('auth-pu-modal')">×</button></div>
      <div class="modal-body">
        <input type="hidden" id="auth-pu-id"/>
        <div class="form-row">
          <div class="form-group"><label class="form-label">Username</label><input class="form-input" id="auth-pu-username"/></div>
          <div class="form-group"><label class="form-label">Password</label><input class="form-input" id="auth-pu-password" placeholder="Leave blank to keep current"/></div>
        </div>
        <div class="form-row">
          <div class="form-group"><label class="form-label">Email</label><input class="form-input" id="auth-pu-email" type="email"/></div>
          <div class="form-group"><label class="form-label">Display Name</label><input class="form-input" id="auth-pu-display"/></div>
        </div>
        <div class="form-row">
          <div class="form-group"><label class="form-label">Role</label>
            <select class="form-input role-select" id="auth-pu-role" style="width:100%">${roles}</select></div>
          <div class="form-group"><label class="form-label">Plan</label>
            <select class="form-input role-select" id="auth-pu-plan" style="width:100%">
              <option>Free</option><option>Basic</option><option>Business</option><option>Enterprise</option>
            </select></div>
        </div>
        <div class="form-group"><label class="form-label">Initial Credits</label><input class="form-input" id="auth-pu-credits" type="number" value="150" min="0"/></div>
        <button class="btn btn-primary" style="width:100%;justify-content:center" onclick="submitAuthPu()">Save User</button>
      </div>
    </div>`;
  document.body.appendChild(m);
}

function openAuthPuModal() {
  _ensureAuthPuModal();
  document.getElementById('auth-pu-title').textContent = 'Create Platform User';
  document.getElementById('auth-pu-id').value = '';
  document.getElementById('auth-pu-username').value = '';
  document.getElementById('auth-pu-password').value = '';
  document.getElementById('auth-pu-email').value = '';
  document.getElementById('auth-pu-display').value = '';
  document.getElementById('auth-pu-credits').value = 150;
  document.getElementById('auth-pu-modal').classList.remove('hidden');
}

function openAuthPuEditModal(id, username, email, role, plan, credits, display_name) {
  _ensureAuthPuModal();
  document.getElementById('auth-pu-title').textContent = 'Edit Platform User';
  document.getElementById('auth-pu-id').value = id;
  document.getElementById('auth-pu-username').value = username;
  document.getElementById('auth-pu-password').value = '';
  document.getElementById('auth-pu-email').value = email;
  document.getElementById('auth-pu-display').value = display_name || '';
  document.getElementById('auth-pu-role').value = role;
  document.getElementById('auth-pu-plan').value = plan;
  document.getElementById('auth-pu-credits').value = credits;
  document.getElementById('auth-pu-modal').classList.remove('hidden');
}

async function submitAuthPu() {
  const id = document.getElementById('auth-pu-id').value;
  const username = document.getElementById('auth-pu-username').value.trim();
  const password = document.getElementById('auth-pu-password').value;
  const email = document.getElementById('auth-pu-email').value.trim() || null;
  const display_name = document.getElementById('auth-pu-display').value.trim();
  const role = document.getElementById('auth-pu-role').value;
  const plan = document.getElementById('auth-pu-plan').value;
  const credits = parseInt(document.getElementById('auth-pu-credits').value) || 0;
  if (!username) { toast('Username required', 'error'); return; }
  const body = { username, email, role, plan, credits, display_name };
  if (password) body.password = password;
  let res;
  if (id) {
    res = await apiFetch(`/api/auth-platform/platform-users/${id}`, 'PUT', body);
  } else {
    if (!password) { toast('Password required for new user', 'error'); return; }
    res = await apiFetch('/api/auth-platform/platform-users', 'POST', body);
  }
  if (res.success) { toast(id ? 'User updated!' : 'User created!', 'success'); closeModal('auth-pu-modal'); await renderAuthPlatformUsers(); }
  else toast(res.message || 'Failed', 'error');
}

async function deleteAuthPu(id) {
  if (!confirm('Delete this platform user? All their apps and credentials will be deleted.')) return;
  const res = await apiFetch(`/api/auth-platform/platform-users/${id}`, 'DELETE');
  if (res.success) { toast('User deleted', 'success'); await renderAuthPlatformUsers(); }
  else toast(res.message || 'Failed', 'error');
}


// ── SDK ─────────────────────────────────────────────────────────────────────

async function renderAuthSdk() {
  const [langsRes, appsRes] = await Promise.all([
    apiFetch('/api/auth-platform/sdk/languages'),
    apiFetch('/api/auth-platform/applications'),
  ]);
  const langs = langsRes.data || [];
  const apps = appsRes.data || [];

  const appOpts = apps.map(a => `<option value="${a.app_id}">${escapeHtml(a.name)} (${a.app_id})</option>`).join('');

  document.getElementById('content').innerHTML = `
    <div class="card" style="margin-bottom:20px">
      <div class="card-header">
        <div><div class="card-title">SDK & API Downloads</div>
        <div class="card-sub">Download pre-configured SDK packages for your application. Each download generates an API key.</div></div>
      </div>
      <div class="card-body">
        <div class="form-group" style="max-width:400px">
          <label class="form-label">Select Application</label>
          <select class="form-input role-select" id="sdk-app-select" style="width:100%">
            <option value="">-- Choose an application --</option>${appOpts}
          </select>
        </div>
      </div>
    </div>
    <div id="sdk-lang-grid" style="display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:16px">
      ${langs.map(l => `
        <div class="card" style="text-align:center;padding:24px 16px;cursor:pointer;transition:border-color .2s" onmouseover="this.style.borderColor='var(--accent)'" onmouseout="this.style.borderColor=''">
          <div style="font-size:40px;margin-bottom:12px">${l.icon}</div>
          <div style="font-size:15px;font-weight:700;margin-bottom:4px">${l.label}</div>
          <div style="font-size:11px;color:var(--muted);margin-bottom:16px">*${l.ext} package</div>
          <button class="btn btn-primary btn-sm" style="width:100%;justify-content:center" onclick="downloadSdk('${l.id}')">
            ⬇ Download SDK
          </button>
        </div>`).join('')}
    </div>
    <div class="card" style="margin-top:24px">
      <div class="card-header"><div class="card-title">KeyAuth-Compatible API</div></div>
      <div class="card-body">
        <p style="font-size:13px;color:var(--muted);margin-bottom:16px">This panel exposes a KeyAuth-compatible POST / endpoint. Use your App Name and Owner ID in any KeyAuth-compatible loader.</p>
        <div style="background:var(--bg3);border:1px solid var(--border);border-radius:8px;padding:16px;font-family:var(--mono);font-size:12px;line-height:1.8;color:var(--text)">
          <div><span style="color:var(--accent)">POST</span> <span style="color:var(--green)">http://104.207.76.95:2104/</span></div>
          <div style="margin-top:8px;color:var(--muted)">Form fields:</div>
          <div style="margin-left:16px">
            type=init|login|register|logout<br/>
            name=&lt;app name&gt;<br/>
            ownerid=&lt;owner_id from Platform Users&gt;<br/>
            username=&lt;username&gt; (login/register)<br/>
            pass=&lt;password&gt; (login/register)<br/>
            key=&lt;license key&gt; (register only)<br/>
            hwid=&lt;hwid&gt; (optional)<br/>
            ver=&lt;version&gt; (init)
          </div>
        </div>
      </div>
    </div>`;
}

async function downloadSdk(langId) {
  let appId = document.getElementById('sdk-app-select')?.value;
  if (!appId) {
    const select = document.getElementById('sdk-app-select');
    if (select && select.options.length > 1) {
      select.selectedIndex = 1;
      appId = select.value;
    } else {
      appId = 'default';
    }
  }
  toast(`Generating ${langId} SDK...`, 'info');
  const url = `/api/auth-platform/sdk/${appId}/${langId}`;
  const a = document.createElement('a');
  a.href = url; a.download = `syndex-auth-sdk-${langId}-${appId}.zip`;
  document.body.appendChild(a); a.click(); document.body.removeChild(a);
  setTimeout(() => toast(`${langId.toUpperCase()} SDK download started!`, 'success'), 500);
}

