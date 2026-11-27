// ── Users ──
async function renderUsers() {
  const res = await apiFetch('/api/users');
  const users = res.data || [];
  const running = res.success;

  document.getElementById('content').innerHTML = `
    <div class="card">
      <div class="card-header">
        <div>
          <div class="card-title">Guild Members</div>
          <div class="card-sub">${running ? `${users.length} members fetched from Discord` : 'Start the bot to load guild members'}</div>
        </div>
        <button class="btn btn-ghost btn-sm" onclick="renderUsers()">↻ Refresh</button>
      </div>
      <div class="card-body" style="padding:0">
        ${!running ? `
          <div class="empty">
            <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/></svg>
            <p>Bot not running.<br>Go to <strong>Bot Settings</strong> and start the bot to see members.</p>
          </div>
        ` : users.length === 0 ? `<div class="empty"><p>No members found.</p></div>` : `
          <table class="users-table">
            <thead><tr>
              <th>User</th><th>ID</th><th>Role</th><th>Joined</th><th>Action</th>
            </tr></thead>
            <tbody>
              ${users.map(u => {
                const avatar = u.avatar
                  ? `<img src="https://cdn.discordapp.com/avatars/${u.id}/${u.avatar}.png?size=32" style="width:28px;height:28px;border-radius:50%;vertical-align:middle;margin-right:8px"/>`
                  : `<span style="display:inline-flex;width:28px;height:28px;border-radius:50%;background:var(--accent);color:#fff;align-items:center;justify-content:center;font-size:11px;font-weight:700;margin-right:8px;vertical-align:middle">${(u.username||'?')[0].toUpperCase()}</span>`;
                const joined = u.joined ? new Date(u.joined).toLocaleDateString('en-GB') : 'N/A';
                return `<tr>
                  <td>${avatar}<strong>${u.username}</strong></td>
                  <td><code style="font-family:var(--mono);font-size:11px;color:var(--muted)">${u.id}</code></td>
                  <td>
                    <select class="role-select" onchange="setRole('${u.id}', this.value)">
                      <option value="free" ${u.role==='free'?'selected':''}>Free User</option>
                      <option value="member" ${u.role==='member'?'selected':''}>Member</option>
                      <option value="admin" ${u.role==='admin'?'selected':''}>Admin</option>
                      <option value="super_admin" ${u.role==='super_admin'?'selected':''}>⭐ Super Admin</option>
                    </select>
                  </td>
                  <td style="color:var(--muted);font-size:12px">${joined}</td>
                  <td>
                    <span class="badge ${roleBadgeClass(u.role)}">${roleLabel(u.role)}</span>
                  </td>
                </tr>`;
              }).join('')}
            </tbody>
          </table>
        `}
      </div>
    </div>
    <div style="margin-top:12px;padding:12px;background:var(--bg2);border:1px solid var(--border);border-radius:8px;font-size:12px;color:var(--muted)">
      <strong style="color:var(--text)">Role Permissions:</strong>
      ⭐ <strong>Super Admin</strong> — all permissions (add, remove, info, toggle, manage users) ·
      🛡 <strong>Admin</strong> — add, remove, info, toggle ·
      👤 <strong>Member</strong> — info only ·
      🆓 <strong>Free</strong> — no bot access
    </div>
  `;
}

function roleBadgeClass(r) {
  return {super_admin:'badge-purple',admin:'badge-gold',member:'badge-blue',free:'badge-muted'}[r]||'badge-muted';
}
function roleLabel(r) {
  return {super_admin:'⭐ Super Admin',admin:'🛡 Admin',member:'👤 Member',free:'🆓 Free'}[r]||r;
}

async function setRole(userId, role) {
  const res = await apiFetch('/api/users/role', 'POST', {user_id: userId, role});
  toast(res.message || 'Role updated', res.success ? 'success' : 'error');
}

