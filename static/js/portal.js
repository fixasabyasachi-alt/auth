/** Free Portal — create, manage, claim history. */

let portalData = null;
let portalClaims = [];

function portalPublicUrl(token) {
  return `${window.location.origin}/free/${token}`;
}

function formatClaimTime(iso) {
  if (!iso) return 'N/A';
  const d = new Date(iso);
  const ageMs = Date.now() - d.getTime();
  const hours = Math.floor(ageMs / 3600000);
  if (hours < 48) return `${hours}h ago`;
  return d.toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: '2-digit', hour: '2-digit', minute: '2-digit' });
}

function formatClaimDate(iso) {
  if (!iso) return 'N/A';
  return new Date(iso).toLocaleDateString('en-GB', {
    day: '2-digit', month: 'short', year: '2-digit', hour: '2-digit', minute: '2-digit',
  });
}

async function renderPortal() {
  const res = await apiFetch('/api/portal');
  portalData = res.portal || null;
  portalClaims = res.claims || [];

  if (!portalData) {
    document.getElementById('content').innerHTML = renderPortalCreateView();
    return;
  }

  document.getElementById('content').innerHTML = renderPortalManageView();
  bindPortalManageEvents();
}

function renderPortalCreateView() {
  return `
    <div class="card" style="max-width:520px">
      <div class="card-header">
        <div class="card-title">Create Your Portal</div>
        <span class="badge badge-blue">Free Trial</span>
      </div>
      <div class="card-body">
        <p style="font-size:12px;color:var(--muted);margin-bottom:20px">
          Create a public link. Anyone who visits can enter their UID and claim a free trial (one claim per IP).
        </p>
        <div class="form-group">
          <label class="form-label">Portal Title</label>
          <input class="form-input" id="portal-title" value="Free Trial"/>
        </div>
        <div class="form-row">
          <div class="form-group">
            <label class="form-label">Free Days</label>
            <input class="form-input" id="portal-days" type="number" value="3" min="1"/>
          </div>
          <div class="form-group">
            <label class="form-label">BlueStack Mode</label>
            <div class="toggle-wrap" style="margin-top:8px">
              <button type="button" class="toggle on" id="portal-bluestack" onclick="this.classList.toggle('on')"></button>
              <span class="toggle-label" style="font-size:12px">BlueStack</span>
            </div>
          </div>
        </div>
        <div class="form-group">
          <label class="form-label">Auto Remove UIDs</label>
          <div class="toggle-wrap">
            <button type="button" class="toggle on" id="portal-auto-remove" onclick="this.classList.toggle('on')"></button>
            <span class="toggle-label" style="font-size:12px">Auto remove claimed UIDs after 2 hours</span>
          </div>
        </div>
        <button type="button" class="btn btn-primary" style="width:100%;justify-content:center" onclick="createPortal()">
          + Create Portal
        </button>
      </div>
    </div>`;
}

function renderPortalManageView() {
  const p = portalData;
  const url = portalPublicUrl(p.token);
  const filtered = filterPortalClaims(document.getElementById('portal-claim-search')?.value || '');

  return `
    <p style="font-size:12px;color:var(--muted);margin-bottom:16px;max-width:900px">
      Create a public claim page — share your link and let anyone grab a free trial.
    </p>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;align-items:start">
      <div>
        <div class="card" style="margin-bottom:16px">
          <div class="card-header"><div class="card-title">Public Link</div></div>
          <div class="card-body">
            <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
              <input class="form-input" id="portal-url" readonly value="${escapeHtml(url)}" style="font-size:11px;font-family:var(--mono);flex:1"/>
              <button type="button" class="btn btn-ghost btn-sm" onclick="copyPortalLink()">Copy</button>
              <button type="button" class="btn btn-ghost btn-sm" onclick="previewPortalLink()">Preview</button>
            </div>
          </div>
        </div>
        <div class="card">
          <div class="card-header"><div class="card-title">Portal Settings</div></div>
          <div class="card-body">
            <div class="form-group">
              <label class="form-label">Portal Title</label>
              <input class="form-input" id="portal-title" value="${escapeHtml(p.title)}"/>
            </div>
            <div class="form-group">
              <label class="form-label">Free Days</label>
              <input class="form-input" id="portal-days" type="number" value="${p.days}" min="1"/>
            </div>
            <div class="form-group">
              <label class="form-label">BlueStack mode</label>
              <div class="toggle-wrap">
                <button type="button" class="toggle ${p.bluestack ? 'on' : ''}" id="portal-bluestack" onclick="this.classList.toggle('on')"></button>
                <span class="toggle-label">Register UIDs in BlueStack Mode</span>
              </div>
            </div>
            <div class="form-group">
              <label class="form-label">Portal enabled</label>
              <div class="toggle-wrap">
                <button type="button" class="toggle ${p.enabled ? 'on' : ''}" id="portal-enabled" onclick="this.classList.toggle('on')"></button>
                <span class="toggle-label">Allow new claims</span>
              </div>
            </div>
            <div class="form-group">
              <label class="form-label">Auto Remove UIDs</label>
              <div class="toggle-wrap">
                <button type="button" class="toggle ${p.auto_remove !== false ? 'on' : ''}" id="portal-auto-remove" onclick="this.classList.toggle('on')"></button>
                <span class="toggle-label">Auto remove claimed UIDs after 2 hours</span>
              </div>
            </div>
            <div style="display:flex;gap:8px;margin-top:8px">
              <button type="button" class="btn btn-primary" onclick="savePortal()">Save Changes</button>
              <button type="button" class="btn btn-red" onclick="deletePortal()">Delete Portal</button>
            </div>
          </div>
        </div>
      </div>
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Claim History <span class="badge badge-muted">${portalClaims.length}</span></div>
          </div>
          <div style="display:flex;gap:6px">
            <button type="button" class="btn btn-ghost btn-sm" onclick="unlockAllPortalIps()">Unlock all IPs</button>
            <button type="button" class="btn btn-red btn-sm" onclick="deleteAllPortalClaims()">Delete all claims</button>
          </div>
        </div>
        <div style="padding:12px 16px 0">
          <input class="uid-search" id="portal-claim-search" placeholder="Search UID or IP..." oninput="refreshClaimTable()"/>
        </div>
        <div class="card-body" style="padding:0;max-height:420px;overflow-y:auto" id="portal-claims-table">
          ${renderClaimsTable(filtered)}
        </div>
      </div>
    </div>`;
}

function renderClaimsTable(claims) {
  if (!claims.length) {
    return '<div class="empty"><p>No claims yet.</p></div>';
  }
  return `
    <table class="users-table">
      <thead><tr><th>UID</th><th>IP</th><th>CLAIMED</th><th>AGE</th><th></th></tr></thead>
      <tbody>
        ${claims.map((c) => `
          <tr>
            <td><code style="font-family:var(--mono)">${escapeHtml(c.uid)}</code></td>
            <td style="font-size:12px;color:var(--muted)">${escapeHtml(c.ip)}</td>
            <td style="font-size:12px">${formatClaimDate(c.claimed_at)}</td>
            <td style="font-size:12px;color:var(--muted)">${formatClaimTime(c.claimed_at)}</td>
            <td>
              <button type="button" class="remove-btn" title="Delete" onclick="deletePortalClaim('${escapeAttr(c.uid)}')">×</button>
            </td>
          </tr>
        `).join('')}
      </tbody>
    </table>`;
}

function escapeHtml(s) {
  return String(s ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function escapeAttr(s) {
  return escapeHtml(s).replace(/'/g, '&#39;');
}

function filterPortalClaims(q) {
  q = (q || '').toLowerCase();
  if (!q) return portalClaims;
  return portalClaims.filter(
    (c) => String(c.uid).includes(q) || String(c.ip).toLowerCase().includes(q),
  );
}

function refreshClaimTable() {
  const el = document.getElementById('portal-claims-table');
  if (!el) return;
  const q = document.getElementById('portal-claim-search')?.value || '';
  el.innerHTML = renderClaimsTable(filterPortalClaims(q));
}

function bindPortalManageEvents() {
  /* search bound inline */
}

async function createPortal() {
  const title = document.getElementById('portal-title').value;
  const days = parseInt(document.getElementById('portal-days').value, 10) || 3;
  const bluestack = document.getElementById('portal-bluestack').classList.contains('on');
  const auto_remove = document.getElementById('portal-auto-remove')?.classList.contains('on') ?? true;
  const res = await apiFetch('/api/portal', 'POST', { title, days, bluestack, enabled: true, auto_remove });
  toast(res.message || (res.success ? 'Portal created' : 'Failed'), res.success ? 'success' : 'error');
  if (res.success) await renderPortal();
}

async function savePortal() {
  const title = document.getElementById('portal-title').value;
  const days = parseInt(document.getElementById('portal-days').value, 10) || 3;
  const bluestack = document.getElementById('portal-bluestack').classList.contains('on');
  const enabled = document.getElementById('portal-enabled').classList.contains('on');
  const auto_remove = document.getElementById('portal-auto-remove')?.classList.contains('on') ?? true;
  const res = await apiFetch('/api/portal', 'PUT', { title, days, bluestack, enabled, auto_remove });
  toast(res.message || (res.success ? 'Saved' : 'Failed'), res.success ? 'success' : 'error');
  if (res.success) await renderPortal();
}

async function deletePortal() {
  if (!confirm('Delete this portal and all claim history?')) return;
  const res = await apiFetch('/api/portal', 'DELETE');
  toast(res.message || (res.success ? 'Deleted' : 'Failed'), res.success ? 'success' : 'error');
  if (res.success) await renderPortal();
}

function copyPortalLink() {
  const url = document.getElementById('portal-url')?.value;
  if (!url) return;
  navigator.clipboard.writeText(url).then(
    () => toast('Link copied!', 'success'),
    () => toast('Copy failed', 'error'),
  );
}

function previewPortalLink() {
  const url = document.getElementById('portal-url')?.value;
  if (url) window.open(url, '_blank');
}

async function deletePortalClaim(uid) {
  if (!confirm(`Remove claim for UID ${uid}?`)) return;
  const res = await apiFetch(`/api/portal/claims/${encodeURIComponent(uid)}`, 'DELETE');
  toast(res.message || (res.success ? 'Removed' : 'Failed'), res.success ? 'success' : 'error');
  if (res.success) await renderPortal();
}

async function deleteAllPortalClaims() {
  if (!confirm('Delete ALL claims? UIDs will be removed from the server too.')) return;
  const res = await apiFetch('/api/portal/claims', 'DELETE');
  toast(res.message || (res.success ? 'Done' : 'Failed'), res.success ? 'success' : 'error');
  if (res.success) await renderPortal();
}

async function unlockAllPortalIps() {
  const res = await apiFetch('/api/portal/unlock-ips', 'POST', {});
  toast(res.message || (res.success ? 'Unlocked' : 'Failed'), res.success ? 'success' : 'error');
}
