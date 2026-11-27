/** Client accounts management (super admin only). */

async function renderClients() {
  const me = await apiFetch('/api/auth/me');
  const isSuper = me.success && me.user?.role === 'super_admin';

  if (!isSuper) {
    document.getElementById('content').innerHTML = `
      <div class="card" style="max-width:520px">
        <div class="card-body empty">
          <p>Only <strong>Super Admin</strong> can manage client accounts.</p>
          <p style="margin-top:8px;font-size:12px">Your role: <span class="badge badge-muted">${me.user?.role || 'unknown'}</span></p>
        </div>
      </div>`;
    return;
  }

  const res = await apiFetch('/api/client/admin/list');
  const clients = res.data || [];

  document.getElementById('content').innerHTML = `
    <div class="card">
      <div class="card-header">
        <div>
          <div class="card-title">Client Accounts</div>
          <div class="card-sub">Create accounts, manage verification, UIDs, suspensions, expiry, and HWID locks.</div>
        </div>
        <button class="btn btn-primary btn-sm" type="button" onclick="openCreateClientModal()">+ Create Client</button>
      </div>
      <div class="card-body" style="padding:0">
        ${clients.length === 0 ? '<div class="empty"><p>No client accounts registered yet. Click "+ Create Client" to add one.</p></div>' : `
          <div style="overflow-x:auto">
          <table class="users-table">
            <thead><tr>
              <th>Username</th>
              <th>Display Name</th>
              <th>Profile Details</th>
              <th>Status</th>
              <th>Expiry</th>
              <th>Active UID</th>
              <th>HWID</th>
              <th>Actions</th>
            </tr></thead>
            <tbody>
              ${clients.map((c) => {
                const uid = c.current_uid || null;
                const verified = !!c.verified;
                const suspended = !!c.suspended;
                const expiresAt = c.expires_at || null;
                const hwid = c.hwid || null;

                // Check expiry
                let expired = false;
                if (expiresAt) {
                  const exp = new Date(expiresAt);
                  exp.setHours(23,59,59,999);
                  expired = Date.now() > exp.getTime();
                }

                return `
                <tr style="${suspended ? 'opacity:0.6' : ''}">
                  <td>
                    <div style="display:flex;align-items:center;gap:10px">
                      <div style="width:32px;height:32px;border-radius:50%;background:${suspended?'rgba(128,128,128,0.15)':'rgba(232,50,44,0.1)'};border:1px solid ${suspended?'rgba(128,128,128,0.25)':'rgba(232,50,44,0.25)'};color:${suspended?'var(--muted)':'var(--accent)'};display:flex;align-items:center;justify-content:center;font-weight:bold;font-size:12px">CL</div>
                      <strong>${escapeHtml(c.username)}</strong>
                    </div>
                  </td>
                  <td><span style="color:var(--text);font-weight:500">${escapeHtml(c.display_name)}</span></td>
                  <td style="font-size:12px;line-height:1.6;padding:12px 8px">
                    ${c.full_name ? `👤 <strong>Name:</strong> ${escapeHtml(c.full_name)}<br/>` : '<span style="color:var(--muted)">👤 Profile Not Set</span><br/>'}
                    ${c.whatsapp_number ? `📱 <strong>WhatsApp:</strong> <span style="color:var(--gold);font-weight:500">${escapeHtml(c.whatsapp_number)}</span><br/>` : ''}
                    ${c.gmail ? `📧 <strong>Gmail:</strong> ${escapeHtml(c.gmail)}<br/>` : ''}
                    ${c.address ? `📍 <strong>Address:</strong> ${escapeHtml(c.address)}` : ''}
                  </td>
                  <td>
                    ${suspended
                      ? `<span class="badge badge-muted" style="background:rgba(128,128,128,0.15);color:#aaa">🚫 Suspended</span>`
                      : verified
                        ? `<span class="badge badge-green">✓ Verified</span>`
                        : `<span class="badge badge-muted">⚠ Pending</span>`
                    }
                    ${c.suspend_reason ? `<div style="font-size:10px;color:var(--muted);margin-top:4px;max-width:120px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap" title="${escapeAttr(c.suspend_reason)}">${escapeHtml(c.suspend_reason)}</div>` : ''}
                  </td>
                  <td style="font-size:12px">
                    ${expiresAt
                      ? `<div class="${expired ? 'badge badge-muted' : 'badge badge-gold'}" style="display:inline-block">${expired ? '⏰ Expired' : '📅 ' + expiresAt}</div>`
                      : `<span style="color:var(--muted)">No limit</span>`
                    }
                  </td>
                  <td>
                    ${uid
                      ? `<span class="badge badge-gold" style="font-family:monospace;letter-spacing:0.5px">${escapeHtml(uid)}</span>`
                      : `<span class="badge badge-muted">None</span>`
                    }
                  </td>
                  <td style="font-size:11px">
                    ${hwid
                      ? `<span style="color:var(--gold);font-family:monospace;font-size:10px" title="${escapeAttr(hwid)}">🔒 ${hwid.length > 10 ? hwid.slice(0,10)+'…' : hwid}</span>`
                      : `<span style="color:var(--muted)">Unlocked</span>`
                    }
                  </td>
                  <td>
                    <div style="display:flex;flex-direction:column;gap:5px;min-width:130px">
                      <div style="display:flex;gap:5px;flex-wrap:wrap">
                        <button class="btn btn-primary btn-sm" type="button" onclick="openCopyTicketModal('${escapeAttr(c.username)}')">🎫 Ticket</button>
                        ${uid ? `<button class="btn btn-ghost btn-sm" type="button" onclick="resetClientUid('${escapeAttr(c.username)}')">↺ UID</button>` : ''}
                      </div>
                      <div style="display:flex;gap:5px;flex-wrap:wrap">
                        ${suspended
                          ? `<button class="btn btn-primary btn-sm" type="button" onclick="toggleSuspend('${escapeAttr(c.username)}',false)">✅ Unsuspend</button>`
                          : `<button class="btn btn-ghost btn-sm" type="button" onclick="openSuspendModal('${escapeAttr(c.username)}')">🚫 Suspend</button>`
                        }
                        <button class="btn btn-ghost btn-sm" type="button" onclick="openExpiryModal('${escapeAttr(c.username)}','${escapeAttr(expiresAt||'')}')">📅 Expiry</button>
                      </div>
                      <div style="display:flex;gap:5px;flex-wrap:wrap">
                        <button class="btn btn-ghost btn-sm" type="button" onclick="openHwidModal('${escapeAttr(c.username)}','${escapeAttr(hwid||'')}')">🔒 HWID</button>
                        <button class="btn btn-red btn-sm" type="button" onclick="deleteClient('${escapeAttr(c.username)}')">🗑</button>
                      </div>
                    </div>
                  </td>
                </tr>
                `;
              }).join('')}
            </tbody>
          </table>
          </div>
        `}
      </div>
    </div>
  `;

  ensureClientModals();
}

// ─────────────────────────────────────────────────────────────────────────────
// MODAL SETUP
// ─────────────────────────────────────────────────────────────────────────────

function ensureClientModals() {
  ensureClientCreationModals();
  ensureSuspendModal();
  ensureExpiryModal();
  ensureHwidModal();
}

function ensureClientCreationModals() {
  if (document.getElementById('admin-client-modal')) return;

  // 1. Create client modal
  const m1 = document.createElement('div');
  m1.className = 'modal-overlay hidden';
  m1.id = 'admin-client-modal';
  m1.innerHTML = `
    <div class="modal" style="max-width:420px">
      <div class="modal-header">
        <h3>Create Client Account</h3>
        <button class="modal-close" type="button" onclick="closeModal('admin-client-modal')">×</button>
      </div>
      <div class="modal-body">
        <form id="admin-client-form" onsubmit="submitCreateClient(event)">
          <div class="form-group">
            <label class="form-label" for="ac-username">Client Username</label>
            <input class="form-input" id="ac-username" required minlength="3" placeholder="e.g. gameplayer12" autocomplete="off"/>
          </div>
          <div class="form-group">
            <label class="form-label" for="ac-password">Client Password</label>
            <input class="form-input" id="ac-password" required minlength="4" placeholder="Enter secure password" autocomplete="off"/>
            <button type="button" class="btn btn-ghost btn-sm" style="margin-top:6px;padding:4px 8px;font-size:11px" onclick="generateRandomAcPassword()">Generate Password</button>
          </div>
          <div class="form-group">
            <label class="form-label" for="ac-display">Display Name (Optional)</label>
            <input class="form-input" id="ac-display" placeholder="e.g. VIP Gamer"/>
          </div>
          <div class="form-group">
            <label class="form-label" for="ac-expires">Access Expiry Date (Optional)</label>
            <input class="form-input" id="ac-expires" type="date" />
            <p style="font-size:11px;color:var(--muted);margin-top:4px">Leave blank for unlimited access.</p>
          </div>
          <button type="submit" class="btn btn-primary" style="width:100%;justify-content:center;margin-top:16px">Create Client</button>
        </form>
      </div>
    </div>
  `;
  document.body.appendChild(m1);

  // 2. Copy ticket modal
  const m2 = document.createElement('div');
  m2.className = 'modal-overlay hidden';
  m2.id = 'copy-ticket-modal';
  m2.innerHTML = `
    <div class="modal" style="max-width:520px">
      <div class="modal-header">
        <h3>Copy Purchase Details</h3>
        <button class="modal-close" type="button" onclick="closeModal('copy-ticket-modal')">×</button>
      </div>
      <div class="modal-body">
        <p style="font-size:12px;color:var(--muted);margin-bottom:12px">
          Below is the purchase template formatted for copying. Enter client password to prefill preview:
        </p>
        <div class="form-group" style="display:grid;grid-template-columns:1fr 1fr;gap:10px">
          <div>
            <label class="form-label" for="ticket-username">Username</label>
            <input class="form-input" id="ticket-username" disabled/>
          </div>
          <div>
            <label class="form-label" for="ticket-password">Password</label>
            <input class="form-input" id="ticket-password" placeholder="e.g. type password here" oninput="updateTicketPreview()"/>
          </div>
        </div>
        <div class="form-group" style="margin-top:14px">
          <label class="form-label">Ticket Preview</label>
          <pre id="ticket-preview-box" style="background:var(--bg3);border:1px solid var(--border);border-radius:6px;padding:12px;font-family:monospace;font-size:11px;color:var(--text);white-space:pre-wrap;max-height:220px;overflow-y:auto;user-select:all"></pre>
        </div>
        <button type="button" class="btn btn-primary" style="width:100%;justify-content:center;margin-top:12px" onclick="copyTicketToClipboard()">Copy Ticket to Clipboard</button>
      </div>
    </div>
  `;
  document.body.appendChild(m2);
}

function ensureSuspendModal() {
  if (document.getElementById('suspend-modal')) return;
  const m = document.createElement('div');
  m.className = 'modal-overlay hidden';
  m.id = 'suspend-modal';
  m.innerHTML = `
    <div class="modal" style="max-width:440px">
      <div class="modal-header">
        <h3>Suspend Client Account</h3>
        <button class="modal-close" type="button" onclick="closeModal('suspend-modal')">×</button>
      </div>
      <div class="modal-body">
        <p style="font-size:13px;color:var(--muted);margin-bottom:16px">
          The client will see a full-screen suspension notice with your message and a WhatsApp contact button.
        </p>
        <input type="hidden" id="suspend-username"/>
        <div class="form-group">
          <label class="form-label" for="suspend-reason">Suspension Reason / Notice Message</label>
          <textarea class="form-input" id="suspend-reason" rows="4" placeholder="e.g. Your account has been suspended due to violation of terms. Contact admin to resolve." style="font-family:inherit"></textarea>
        </div>
        <p style="font-size:11px;color:var(--muted);margin-top:6px">
          💡 Set the admin WhatsApp number in <strong>Site Config</strong> so clients can contact you.
        </p>
        <button type="button" class="btn btn-red" style="width:100%;justify-content:center;margin-top:16px" onclick="submitSuspend()">🚫 Suspend Account</button>
      </div>
    </div>
  `;
  document.body.appendChild(m);
}

function ensureExpiryModal() {
  if (document.getElementById('expiry-modal')) return;
  const m = document.createElement('div');
  m.className = 'modal-overlay hidden';
  m.id = 'expiry-modal';
  m.innerHTML = `
    <div class="modal" style="max-width:400px">
      <div class="modal-header">
        <h3>Set Access Expiry</h3>
        <button class="modal-close" type="button" onclick="closeModal('expiry-modal')">×</button>
      </div>
      <div class="modal-body">
        <input type="hidden" id="expiry-username"/>
        <div class="form-group">
          <label class="form-label" for="expiry-date">Expiry Date</label>
          <input class="form-input" id="expiry-date" type="date"/>
          <p style="font-size:11px;color:var(--muted);margin-top:4px">After this date, the client will see an "Account Expired" screen. Leave blank to remove the limit.</p>
        </div>
        <div style="display:flex;gap:10px;margin-top:16px">
          <button type="button" class="btn btn-ghost" style="flex:1;justify-content:center" onclick="submitExpiry(null)">Remove Limit</button>
          <button type="button" class="btn btn-primary" style="flex:1;justify-content:center" onclick="submitExpiry()">Set Expiry</button>
        </div>
      </div>
    </div>
  `;
  document.body.appendChild(m);
}

function ensureHwidModal() {
  if (document.getElementById('hwid-admin-modal')) return;
  const m = document.createElement('div');
  m.className = 'modal-overlay hidden';
  m.id = 'hwid-admin-modal';
  m.innerHTML = `
    <div class="modal" style="max-width:420px">
      <div class="modal-header">
        <h3>Manage HWID Lock</h3>
        <button class="modal-close" type="button" onclick="closeModal('hwid-admin-modal')">×</button>
      </div>
      <div class="modal-body">
        <input type="hidden" id="hwid-admin-username"/>
        <div class="form-group">
          <label class="form-label" for="hwid-admin-value">Hardware ID (HWID)</label>
          <input class="form-input" id="hwid-admin-value" placeholder="Leave blank to remove HWID lock" style="font-family:monospace" autocomplete="off"/>
          <p style="font-size:11px;color:var(--muted);margin-top:4px">Set a HWID to lock this client to a specific device. Leave blank and click Save to remove the lock.</p>
        </div>
        <div style="display:flex;gap:10px;margin-top:16px">
          <button type="button" class="btn btn-ghost" style="flex:1;justify-content:center" onclick="submitHwid(true)">🔓 Remove Lock</button>
          <button type="button" class="btn btn-primary" style="flex:1;justify-content:center" onclick="submitHwid(false)">🔒 Set HWID</button>
        </div>
      </div>
    </div>
  `;
  document.body.appendChild(m);
}

// ─────────────────────────────────────────────────────────────────────────────
// ACTIONS
// ─────────────────────────────────────────────────────────────────────────────

function generateRandomAcPassword() {
  const chars = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!@#';
  let pass = '';
  for (let i = 0; i < 10; i++) pass += chars.charAt(Math.floor(Math.random() * chars.length));
  document.getElementById('ac-password').value = pass;
}

function openCreateClientModal() {
  ensureClientCreationModals();
  document.getElementById('ac-username').value = '';
  document.getElementById('ac-password').value = '';
  document.getElementById('ac-display').value = '';
  document.getElementById('ac-expires').value = '';
  generateRandomAcPassword();
  document.getElementById('admin-client-modal').classList.remove('hidden');
}

async function submitCreateClient(e) {
  e.preventDefault();
  const username = document.getElementById('ac-username').value.trim();
  const password = document.getElementById('ac-password').value;
  const display_name = document.getElementById('ac-display').value.trim();
  const expires_at = document.getElementById('ac-expires').value || null;

  const res = await apiFetch('/api/client/admin/create', 'POST', { username, password, display_name, expires_at });
  if (res.success) {
    closeModal('admin-client-modal');
    toast('Client created successfully!', 'success');
    await renderClients();
    openCopyTicketModal(username, password);
  } else {
    toast(res.message || 'Failed to create client', 'error');
  }
}

function openCopyTicketModal(username, password = '') {
  ensureClientCreationModals();
  document.getElementById('ticket-username').value = username;
  document.getElementById('ticket-password').value = password || '';
  document.getElementById('copy-ticket-modal').classList.remove('hidden');
  updateTicketPreview();
}

function updateTicketPreview() {
  const u = document.getElementById('ticket-username').value;
  const p = document.getElementById('ticket-password').value || '[Password]';

  const ticketText =
`# ✅ Thank You For Purchasing

Thanks for **choosing** us ❤️

> **📌 Usage**
> Bind your UID to use the bypass.
> Unbind old UID before binding a new one.
> **📥 Download**
> Download File Click [Here](https://auth.excheatsofficial.xyz/)
> 
> **🔐 Login**
> Username: ${u}
> Password: ${p}
> 🌐 Website Click [Here](https://auth.excheatsofficial.xyz/)

**Need help? Contact support anytime.**`;

  document.getElementById('ticket-preview-box').textContent = ticketText;
}

async function copyTicketToClipboard() {
  const text = document.getElementById('ticket-preview-box').textContent;
  try {
    await navigator.clipboard.writeText(text);
    toast('Ticket copied to clipboard!', 'success');
    closeModal('copy-ticket-modal');
  } catch (e) {
    toast('Failed to copy. Please select and copy manually.', 'error');
  }
}

async function resetClientUid(username) {
  if (!confirm(`Reset the UID for client "${username}"? This will also remove the UID from the bypass system.`)) return;
  const res = await apiFetch(`/api/client/admin/${encodeURIComponent(username)}/reset-uid`, 'POST');
  toast(res.message || (res.success ? 'UID Reset Successful' : 'Failed'), res.success ? 'success' : 'error');
  if (res.success) await renderClients();
}

async function deleteClient(username) {
  if (!confirm(`Are you sure you want to delete client account "${username}"? This will completely remove their access and any active UID.`)) return;
  const res = await apiFetch(`/api/client/admin/${encodeURIComponent(username)}`, 'DELETE');
  toast(res.message || (res.success ? 'Client Deleted' : 'Failed'), res.success ? 'success' : 'error');
  if (res.success) await renderClients();
}

// ── Suspend ───────────────────────────────────────────────────

function openSuspendModal(username) {
  ensureSuspendModal();
  document.getElementById('suspend-username').value = username;
  document.getElementById('suspend-reason').value = '';
  document.getElementById('suspend-modal').classList.remove('hidden');
}

async function submitSuspend() {
  const username = document.getElementById('suspend-username').value;
  const reason = document.getElementById('suspend-reason').value.trim();
  const res = await apiFetch(`/api/client/admin/${encodeURIComponent(username)}/suspend`, 'POST', { suspended: true, reason });
  toast(res.message || (res.success ? 'Client suspended' : 'Failed'), res.success ? 'success' : 'error');
  if (res.success) { closeModal('suspend-modal'); await renderClients(); }
}

async function toggleSuspend(username, suspended) {
  const action = suspended ? 'unsuspend' : 'suspend';
  if (!confirm(`${action.charAt(0).toUpperCase() + action.slice(1)} client "${username}"?`)) return;
  const res = await apiFetch(`/api/client/admin/${encodeURIComponent(username)}/suspend`, 'POST', { suspended, reason: '' });
  toast(res.message || (res.success ? `Client ${action}ed` : 'Failed'), res.success ? 'success' : 'error');
  if (res.success) await renderClients();
}

// ── Expiry ────────────────────────────────────────────────────

function openExpiryModal(username, currentExpiry) {
  ensureExpiryModal();
  document.getElementById('expiry-username').value = username;
  document.getElementById('expiry-date').value = currentExpiry || '';
  document.getElementById('expiry-modal').classList.remove('hidden');
}

async function submitExpiry(removeLimit = false) {
  const username = document.getElementById('expiry-username').value;
  let expires_at = null;
  if (!removeLimit) {
    expires_at = document.getElementById('expiry-date').value || null;
  }
  const res = await apiFetch(`/api/client/admin/${encodeURIComponent(username)}/expires`, 'POST', { expires_at });
  toast(res.message || (res.success ? 'Expiry updated' : 'Failed'), res.success ? 'success' : 'error');
  if (res.success) { closeModal('expiry-modal'); await renderClients(); }
}

// ── HWID ──────────────────────────────────────────────────────

function openHwidModal(username, currentHwid) {
  ensureHwidModal();
  document.getElementById('hwid-admin-username').value = username;
  document.getElementById('hwid-admin-value').value = currentHwid || '';
  document.getElementById('hwid-admin-modal').classList.remove('hidden');
}

async function submitHwid(remove = false) {
  const username = document.getElementById('hwid-admin-username').value;
  const hwid = remove ? '' : (document.getElementById('hwid-admin-value').value.trim() || '');
  const res = await apiFetch(`/api/client/admin/${encodeURIComponent(username)}/hwid`, 'POST', { hwid });
  toast(res.message || (res.success ? 'HWID updated' : 'Failed'), res.success ? 'success' : 'error');
  if (res.success) { closeModal('hwid-admin-modal'); await renderClients(); }
}
