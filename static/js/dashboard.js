// ── Dashboard ──
async function renderDashboard() {
  const res = await apiFetch('/api/uid/list');
  uidsData = res.success ? (res.data || []) : [];

  const total = uidsData.length;
  const active = uidsData.filter(u => !u.expired && (u.status === 'active' || !u.status)).length;
  const expired = uidsData.filter(u => u.expired || (u.status && u.status !== 'active')).length;
  const bluestack = uidsData.filter(u => u.bluestack).length;
  const expiringSoon = uidsData.filter(u => {
    if (!u.expiry_date) return false;
    const days = Math.floor((new Date(u.expiry_date) - Date.now()) / 86400000);
    return days >= 0 && days <= 7;
  }).length;

  const meRes = await apiFetch('/api/auth/me');
  const limit = meRes.success && meRes.user ? meRes.user.limit : 5;

  document.getElementById('limit-badge').textContent = `Active limit: ${active}/${limit}`;

  document.getElementById('content').innerHTML = `
    <div class="stats-grid" data-reveal>
      <div class="stat-card" data-reveal style="--accent-c:var(--muted)">
        <div class="stat-label">● Total UIDs</div>
        <div class="stat-value">${total}</div>
        <div class="stat-sub">Registered in system</div>
      </div>
      <div class="stat-card" data-reveal style="--accent-c:var(--green)">
        <div class="stat-label" style="color:var(--green)">● Active</div>
        <div class="stat-value" style="color:var(--green)">${active}</div>
        <div class="stat-sub">Currently valid</div>
      </div>
      <div class="stat-card" data-reveal style="--accent-c:var(--red)">
        <div class="stat-label" style="color:var(--red)">● Expired</div>
        <div class="stat-value" style="color:var(--red)">${expired}</div>
        <div class="stat-sub">Need renewal</div>
      </div>
      <div class="stat-card" data-reveal style="--accent-c:var(--gold)">
        <div class="stat-label" style="color:var(--gold)">● BlueStack</div>
        <div class="stat-value" style="color:var(--gold)">${bluestack}</div>
        <div class="stat-sub">BlueStack mode</div>
      </div>
      <div class="stat-card" data-reveal style="--accent-c:var(--accent)">
        <div class="stat-label" style="color:var(--accent)">● Expiring Soon</div>
        <div class="stat-value">${expiringSoon}</div>
        <div class="stat-sub">Within 7 days</div>
      </div>
    </div>

    <div class="card" data-reveal>
      <div class="card-header">
        <div>
          <div class="card-title">Registered UIDs</div>
        </div>
        <div style="display:flex;gap:8px;align-items:center">
          <span style="font-size:12px;color:var(--green)">${active} active</span>
          <span style="font-size:12px;color:var(--muted)">/ ${expired} expired</span>
        </div>
      </div>
      <div>
        <div style="padding:12px 16px 0">
          <input class="uid-search" placeholder="🔍 Search UID or name..." oninput="filterUIDs(this.value)" id="uid-search"/>
        </div>
        <div id="uid-list">
          ${renderUIDs(uidsData)}
        </div>
      </div>
    </div>
  `;
}

function renderUIDs(uids) {
  if (!uids.length) return `<div class="empty"><p>No UIDs registered yet.<br>Click <strong>+ Add UID</strong> to get started.</p></div>`;
  const colors = ['#e8322c','#3b82f6','#22c55e','#f59e0b','#a855f7','#06b6d4'];
  return uids.map((u, i) => {
    const color = colors[i % colors.length];
    const letter = (u.adder_name || u.uid || '?')[0].toUpperCase();
    const name = u.adder_name || 'Unknown';
    const expDate = u.expiry_date ? new Date(u.expiry_date) : null;
    const daysLeft = expDate ? Math.floor((expDate - Date.now()) / 86400000) : null;
    const expiryClass = daysLeft !== null && daysLeft <= 14 ? 'expiry-warn' : 'expiry-ok';
    const expiryText = daysLeft !== null ? `${daysLeft}d left` : 'N/A';
    const expiryFmt = expDate ? expDate.toLocaleDateString('en-GB',{day:'2-digit',month:'short',year:'numeric'}) : '';

    const isActive = !u.expired && (u.status === 'active' || !u.status);
    return `
    <div class="uid-row" id="uid-row-${u.uid}">
      <div class="dot ${isActive ? 'dot-green' : 'dot-red'}"></div>
      <div class="uid-avatar" style="background:${color}22;color:${color}">${letter}</div>
      <div class="uid-info">
        <div class="uid-name">${name.toUpperCase()}</div>
        <div class="uid-meta">
          <span style="font-size:11px;background:var(--bg3);padding:1px 6px;border-radius:4px;border:1px solid var(--border)">${u.uid}</span>
          ${u.bluestack ? `<span class="uid-tag" style="margin-left:6px">BlueStack</span>` : ''}
          <span style="margin-left:6px">· ${expiryFmt}</span>
        </div>
      </div>
      <span class="uid-expiry ${expiryClass}">${expiryText}</span>
      <button class="remove-btn" onclick="removeUID('${u.uid}')">×</button>
    </div>`;
  }).join('');
}

function filterUIDs(q) {
  const filtered = uidsData.filter(u =>
    (u.uid || '').includes(q) || (u.adder_name || '').toLowerCase().includes(q.toLowerCase())
  );
  document.getElementById('uid-list').innerHTML = renderUIDs(filtered);
}

