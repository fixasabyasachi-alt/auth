/* ── Client Area JavaScript ── */

const API = (path, method='GET', body=null) =>
  fetch(path, {
    method,
    headers: body ? {'Content-Type':'application/json'} : {},
    body: body ? JSON.stringify(body) : null,
  }).then(r => r.json());

// ── UI helpers ──────────────────────────────────────────────

function showMsg(id, text, type='error') {
  const el = document.getElementById(id);
  if (!el) return;
  el.className = `auth-msg ${type}`;
  el.textContent = text;
  el.classList.remove('hidden');
}

function showUidMsg(text, type='error') {
  const el = document.getElementById('uid-add-msg');
  if (!el) return;
  el.className = `uid-msg ${type}`;
  el.textContent = text;
  el.classList.remove('hidden');
  setTimeout(() => el.classList.add('hidden'), 5000);
}

function showHwidMsg(text, type='error') {
  const el = document.getElementById('hwid-msg');
  if (!el) return;
  el.className = `uid-msg ${type}`;
  el.textContent = text;
  el.classList.remove('hidden');
  setTimeout(() => el.classList.add('hidden'), 5000);
}

function escHtml(s) {
  return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

function hideSplash() {
  const splash = document.getElementById('auth-splash');
  if (splash) { splash.classList.add('hidden'); setTimeout(() => splash.remove(), 400); }
}

async function loadClientTrialLink() {
  const linkEl = document.getElementById('client-always-trial-link');
  if (!linkEl) return;
  try {
    const res = await API('/api/free/portal/active');
    if (res.success && res.active) {
      linkEl.href = res.url;
    } else {
      linkEl.href = buildWaUrl("Hi! I want to request a free trial code/access for SynDex.");
    }
  } catch (_) {
    linkEl.href = buildWaUrl("Hi! I want to request a free trial code/access for SynDex.");
  }
}

function showAuth() {
  document.getElementById('client-auth')?.classList.remove('hidden');
  document.getElementById('client-dashboard')?.classList.add('hidden');
  document.getElementById('client-suspended')?.classList.add('hidden');
  document.getElementById('client-expired')?.classList.add('hidden');
  loadClientTrialLink();
}

let currentClient = null;
let globalConfig = {};

// Build a WhatsApp URL using the custom link or phone number from config
function buildWaUrl(msg, overrideNum) {
  const directLink = globalConfig.whatsapp_link || '';
  const num = overrideNum
    ? String(overrideNum).replace(/\D/g, '')
    : (globalConfig.whatsapp || '').replace(/\D/g, '');
  const encoded = msg ? encodeURIComponent(msg) : '';

  if (directLink && !overrideNum) {
    if (encoded) {
      return directLink.includes('?')
        ? `${directLink}&text=${encoded}`
        : `${directLink}?text=${encoded}`;
    }
    return directLink;
  }
  if (num) {
    return encoded ? `https://wa.me/${num}?text=${encoded}` : `https://wa.me/${num}`;
  }
  return encoded ? `https://wa.me/?text=${encoded}` : 'https://wa.me/';
}


// ── Suspended / Expired screens ─────────────────────────────

function showSuspendedScreen(user) {
  document.getElementById('client-auth')?.classList.add('hidden');
  document.getElementById('client-dashboard')?.classList.add('hidden');
  document.getElementById('client-expired')?.classList.add('hidden');

  const reasonEl = document.getElementById('suspended-reason');
  const waBtn = document.getElementById('suspended-wa-btn');

  const reason = user.suspend_reason || globalConfig.suspend_notice || 'Your account has been suspended. Please contact support.';
  if (reasonEl) reasonEl.innerHTML = `<strong>Reason:</strong><br/>${escHtml(reason)}`;

  if (waBtn) {
    const waUrl = buildWaUrl(`Hello, my SynDex account (${user.username || ''}) has been suspended. Please help me resolve this.`,
      globalConfig.suspend_whatsapp || null);
    waBtn.href = waUrl;
    waBtn.style.display = 'block';
  }

  document.getElementById('client-suspended')?.classList.remove('hidden');
}

function showExpiredScreen() {
  document.getElementById('client-auth')?.classList.add('hidden');
  document.getElementById('client-dashboard')?.classList.add('hidden');
  document.getElementById('client-suspended')?.classList.add('hidden');

  const waBtn = document.getElementById('expired-wa-btn');
  if (waBtn) {
    const waUrl = buildWaUrl(
      'Hello, my SynDex account has expired. Please help me renew it.',
      globalConfig.suspend_whatsapp || null
    );
    waBtn.href = waUrl;
    waBtn.style.display = 'block';
  }

  document.getElementById('client-expired')?.classList.remove('hidden');
}

// ── Expiry check (client-side) ──────────────────────────────

function isExpired(user) {
  if (!user.expires_at) return false;
  try {
    const exp = new Date(user.expires_at);
    exp.setHours(23, 59, 59, 999); // end of that day
    return Date.now() > exp.getTime();
  } catch (_) { return false; }
}

// ── Dashboard ───────────────────────────────────────────────

function showDashboard(user) {
  document.getElementById('client-auth')?.classList.add('hidden');
  document.getElementById('client-suspended')?.classList.add('hidden');
  document.getElementById('client-expired')?.classList.add('hidden');
  const dash = document.getElementById('client-dashboard');
  if (dash) dash.classList.remove('hidden');

  const dn = user.display_name || user.username || '?';
  const avatarEl = document.getElementById('client-avatar-initial');
  const nameEl = document.getElementById('client-display-name');
  if (avatarEl) avatarEl.textContent = dn[0].toUpperCase();
  if (nameEl) nameEl.textContent = dn;

  // Show expiry in role tag
  const roleTag = document.getElementById('client-role-tag');
  if (roleTag) {
    if (user.expires_at) {
      const exp = new Date(user.expires_at);
      const dateStr = exp.toLocaleDateString('en-GB', { day:'2-digit', month:'short', year:'numeric' });
      roleTag.textContent = `Expires: ${dateStr}`;
      roleTag.style.color = 'var(--gold)';
    } else {
      roleTag.textContent = 'Client';
      roleTag.style.color = '';
    }
  }

  updateVerificationState(user);
}

function showVerMsg(text, type='error') {
  const el = document.getElementById('ver-msg');
  if (!el) return;
  el.className = `uid-msg ${type}`;
  el.textContent = text;
  el.classList.remove('hidden');
}

function updateVerificationState(user) {
  currentClient = user;
  const verCard = document.getElementById('verification-card');
  const uidCard = document.getElementById('client-uid-card');
  const prodSec = document.getElementById('client-products-section');
  const dlBox = document.getElementById('client-download-box');
  const hwidCard = document.getElementById('hwid-card');

  if (user.verified) {
    verCard?.classList.add('hidden');
    uidCard?.classList.remove('hidden');
    dlBox?.classList.remove('hidden');
    hwidCard?.classList.remove('hidden');

    // Populate the bypass download button link dynamically
    const dlBtn = document.getElementById('client-download-btn');
    if (dlBtn && globalConfig.download_link) {
      dlBtn.href = globalConfig.download_link;
    }

    // Update HWID card
    updateHwidCard(user);
  } else {
    verCard?.classList.remove('hidden');
    uidCard?.classList.add('hidden');
    dlBox?.classList.add('hidden');
    hwidCard?.classList.add('hidden');

    if (user.full_name && user.whatsapp_number && user.gmail && user.address) {
      // Step 2: Show code entry
      document.getElementById('ver-step-profile').classList.add('hidden');
      document.getElementById('ver-step-code').classList.remove('hidden');
      document.getElementById('ver-card-title').textContent = "Verify Your Account";
      document.getElementById('ver-card-sub').textContent = "Enter the 6-digit codes generated for your WhatsApp and Gmail.";
      document.getElementById('ver-badge').className = "uid-badge uid-badge-expired";
      document.getElementById('ver-badge').textContent = "Pending";

      if (user.whatsapp_code && user.gmail_code) {
        document.getElementById('hint-wa').textContent = user.whatsapp_code;
        document.getElementById('hint-gm').textContent = user.gmail_code;
        document.getElementById('c-whatsapp-code').value = user.whatsapp_code;
        document.getElementById('c-gmail-code').value = user.gmail_code;
      }
    } else {
      // Step 1: Show profile setup
      document.getElementById('ver-step-profile').classList.remove('hidden');
      document.getElementById('ver-step-code').classList.add('hidden');
      document.getElementById('ver-card-title').textContent = "Setup Your Profile";
      document.getElementById('ver-card-sub').textContent = "Please fill in your details to activate your bypass features.";
      document.getElementById('ver-badge').className = "uid-badge uid-badge-none";
      document.getElementById('ver-badge').textContent = "Required";
    }
  }
}

// ── HWID card ────────────────────────────────────────────────

/**
 * Generate a stable device fingerprint from browser environment.
 * Uses canvas rendering + screen + navigator properties for uniqueness.
 */
async function generateDeviceFingerprint() {
  const parts = [];

  // Screen properties
  parts.push(`${screen.width}x${screen.height}x${screen.colorDepth}`);
  parts.push(`tz:${Intl.DateTimeFormat().resolvedOptions().timeZone || 'none'}`);
  parts.push(`lang:${navigator.language || 'none'}`);
  parts.push(`cpu:${navigator.hardwareConcurrency || 0}`);
  parts.push(`mem:${navigator.deviceMemory || 0}`);
  parts.push(`pf:${navigator.platform || 'none'}`);

  // Canvas fingerprint
  try {
    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext('2d');
    ctx.textBaseline = 'top';
    ctx.font = '14px Arial';
    ctx.fillStyle = '#e8322c';
    ctx.fillRect(0, 0, 100, 30);
    ctx.fillStyle = '#ffffff';
    ctx.fillText('SynDex.HWID', 2, 4);
    ctx.strokeStyle = '#f5a623';
    ctx.beginPath();
    ctx.arc(50, 15, 10, 0, Math.PI * 2);
    ctx.stroke();
    parts.push(`cv:${canvas.toDataURL().slice(-40)}`);
  } catch (_) { parts.push('cv:none'); }

  // WebGL renderer
  try {
    const gl = document.createElement('canvas').getContext('webgl');
    const ext = gl.getExtension('WEBGL_debug_renderer_info');
    if (ext) parts.push(`gl:${gl.getParameter(ext.UNMASKED_RENDERER_WEBGL).slice(0,20)}`);
  } catch (_) { parts.push('gl:none'); }

  // Hash the combined string
  const raw = parts.join('|');
  try {
    const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(raw));
    const hex = Array.from(new Uint8Array(buf)).map(b => b.toString(16).padStart(2,'0')).join('');
    return 'BFID-' + hex.toUpperCase().slice(0, 32);
  } catch (_) {
    // Fallback simple hash
    let h = 0;
    for (let i = 0; i < raw.length; i++) { h = (Math.imul(31, h) + raw.charCodeAt(i)) | 0; }
    return 'BFID-' + Math.abs(h).toString(16).toUpperCase().padStart(8,'0');
  }
}

let _detectedHWID = null;

function updateHwidCard(user) {
  const badge = document.getElementById('hwid-status-badge');
  const unlockedSec = document.getElementById('hwid-unlocked-section');
  const lockedSec = document.getElementById('hwid-locked-section');
  const lockedVal = document.getElementById('hwid-locked-value');

  if (user.hwid) {
    if (badge) { badge.className = 'uid-badge uid-badge-active'; badge.textContent = '🔒 Locked'; }
    unlockedSec?.classList.add('hidden');
    lockedSec?.classList.remove('hidden');
    if (lockedVal) lockedVal.textContent = user.hwid;
  } else {
    if (badge) { badge.className = 'uid-badge uid-badge-none'; badge.textContent = 'Unlocked'; }
    unlockedSec?.classList.remove('hidden');
    lockedSec?.classList.add('hidden');
    // Auto-detect and display fingerprint
    const detectedEl = document.getElementById('hwid-detected');
    if (detectedEl) {
      if (_detectedHWID) {
        detectedEl.textContent = _detectedHWID;
      } else {
        detectedEl.textContent = 'Detecting...';
        generateDeviceFingerprint().then(fp => {
          _detectedHWID = fp;
          detectedEl.textContent = fp;
        });
      }
    }
  }
}

async function registerHWID() {
  const btn = document.getElementById('hwid-btn');

  // Get auto-detected HWID
  if (!_detectedHWID) {
    _detectedHWID = await generateDeviceFingerprint();
    const el = document.getElementById('hwid-detected');
    if (el) el.textContent = _detectedHWID;
  }
  const hwid = _detectedHWID;

  if (!confirm(`Lock your account to this device?\n\nDevice ID: ${hwid}\n\nThis cannot be undone without contacting admin. Continue?`)) return;

  btn.disabled = true;
  btn.textContent = 'Locking...';

  const res = await API('/api/client/hwid/register', 'POST', { hwid });
  if (res.success) {
    showHwidMsg('HWID locked successfully! Your bypass is now device-locked.', 'success');
    const me = await API('/api/client/me');
    if (me.success && me.user) updateHwidCard(me.user);
  } else {
    showHwidMsg(res.message || 'Failed to lock HWID', 'error');
  }
  btn.disabled = false;
  btn.textContent = '🔒 Lock to This Device';
}

// ── Profile handlers ─────────────────────────────────────────

async function submitClientProfile(e) {
  e.preventDefault();
  const btn = document.getElementById('ver-profile-btn');
  if (btn) { btn.disabled = true; btn.textContent = 'Saving details...'; }

  try {
    const full_name = document.getElementById('p-fullname')?.value?.trim() || '';
    const whatsapp_number = document.getElementById('p-whatsapp')?.value?.trim() || '';
    const gmail = document.getElementById('p-gmail')?.value?.trim() || '';
    const address = document.getElementById('p-address')?.value?.trim() || '';

    const res = await API('/api/client/profile/save', 'POST', {
      full_name, whatsapp_number, gmail,
      address: address || 'Not Provided'
    });

    if (res.success) {
      showVerMsg('Profile saved successfully! Codes generated.', 'success');
      const me = await API('/api/client/me');
      if (me.success && me.user) updateVerificationState(me.user);
    } else {
      showVerMsg(res.message || 'Failed to save profile details', 'error');
    }
  } catch (err) {
    console.error('submitClientProfile error:', err);
    showVerMsg('Please reload your page (Ctrl + F5) and try again.', 'error');
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = 'Save & Verify Details'; }
  }
}

async function submitClientVerification(e) {
  e.preventDefault();
  const btn = document.getElementById('ver-verify-btn');
  if (btn) { btn.disabled = true; btn.textContent = 'Verifying...'; }

  try {
    const whatsapp_code = document.getElementById('c-whatsapp-code')?.value?.trim() || '';
    const gmail_code = document.getElementById('c-gmail-code')?.value?.trim() || '';

    const res = await API('/api/client/profile/verify', 'POST', { whatsapp_code, gmail_code });
    if (res.success) {
      showVerMsg('Account successfully verified! Activating dashboard...', 'success');
      setTimeout(async () => {
        const me = await API('/api/client/me');
        if (me.success && me.user) {
          updateVerificationState(me.user);
          await Promise.all([refreshUIDStatus(), loadClientProducts()]);
        }
      }, 1500);
    } else {
      showVerMsg(res.message || 'Verification failed. Please check codes.', 'error');
    }
  } catch (err) {
    showVerMsg('An error occurred. Please refresh the page and try again.', 'error');
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = 'Verify Account'; }
  }
}

async function resendClientVerification() {
  const btn = document.getElementById('ver-resend-btn');
  btn.disabled = true;
  btn.textContent = 'Resending...';

  const res = await API('/api/client/profile/resend', 'POST', {});
  if (res.success) {
    showVerMsg('New verification codes generated!', 'success');
    const me = await API('/api/client/me');
    if (me.success && me.user) updateVerificationState(me.user);
  } else {
    showVerMsg(res.message || 'Failed to resend verification codes', 'error');
  }
  btn.disabled = false;
  btn.textContent = 'Resend';
}

// ── Auth handlers ────────────────────────────────────────────

async function handleLogin(e) {
  e.preventDefault();
  const btn = document.getElementById('login-btn');
  btn.disabled = true;
  btn.textContent = 'Signing in…';
  const username = document.getElementById('l-username').value.trim();
  const password = document.getElementById('l-password').value;
  const res = await API('/api/client/login', 'POST', { username, password });
  if (res.success) {
    await loadNotice(); // load config first for suspend/expiry screens
    const user = res.user;

    if (user.suspended) {
      showSuspendedScreen(user);
      hideSplash();
      return;
    }
    if (isExpired(user)) {
      showExpiredScreen();
      hideSplash();
      return;
    }

    showDashboard(user);
    refreshUIDStatus();
    loadClientProducts();
  } else {
    showMsg('login-msg', res.message || 'Login failed', 'error');
    btn.disabled = false;
    btn.textContent = 'Sign In';
  }
}

async function handleLogout() {
  await API('/api/client/logout', 'POST', {});
  showAuth();
}

// ── UID management ───────────────────────────────────────────

let currentUID = null;

async function refreshUIDStatus() {
  const res = await API('/api/client/uid/status');
  const badge = document.getElementById('uid-status-badge');
  const activeSection = document.getElementById('uid-active-section');
  const addSection = document.getElementById('uid-add-section');
  const uidVal = document.getElementById('uid-value-display');
  const uidMeta = document.getElementById('uid-meta-info');

  if (res.uid) {
    currentUID = res.uid;
    if (badge) { badge.className = res.active ? 'uid-badge uid-badge-active' : 'uid-badge uid-badge-expired'; badge.textContent = res.active ? '✓ Active' : '⚠ Expired'; }
    if (uidVal) uidVal.textContent = res.uid;
    if (uidMeta) {
      const d = res.data;
      if (d) {
        const parts = [];
        if (d.name) parts.push(`Name: ${d.name}`);
        if (d.days) parts.push(`${d.days} days`);
        if (d.expired) parts.push('⚠ Expired');
        uidMeta.textContent = parts.join(' · ');
      }
    }
    activeSection?.classList.remove('hidden');
    addSection?.classList.add('hidden');
  } else {
    currentUID = null;
    if (badge) { badge.className = 'uid-badge uid-badge-none'; badge.textContent = 'No UID'; }
    activeSection?.classList.add('hidden');
    addSection?.classList.remove('hidden');
  }
  if (res.note) showUidMsg(res.note, 'success');
}

async function addUID(e) {
  e.preventDefault();
  const btn = document.getElementById('add-uid-btn');
  const input = document.getElementById('uid-input');
  const uid = input.value.trim();
  if (!uid) return;
  btn.disabled = true;
  btn.textContent = 'Adding…';
  const res = await API('/api/client/uid/add', 'POST', { uid, days: 30 });
  if (res.success) {
    input.value = '';
    showUidMsg('UID added successfully!', 'success');
    await refreshUIDStatus();
  } else {
    showUidMsg(res.message || 'Failed to add UID', 'error');
  }
  btn.disabled = false;
  btn.textContent = '+ Add UID';
}

async function removeUID() {
  if (!currentUID) return;
  if (!confirm(`Remove UID ${currentUID}? This cannot be undone.`)) return;
  const btn = document.getElementById('remove-uid-btn');
  btn.disabled = true;
  btn.textContent = 'Removing…';
  const res = await API('/api/client/uid/remove', 'POST', { uid: currentUID });
  if (res.success) {
    showUidMsg('UID removed.', 'success');
    await refreshUIDStatus();
  } else {
    showUidMsg(res.message || 'Failed to remove UID', 'error');
  }
  btn.disabled = false;
  btn.textContent = '🗑 Remove UID';
}

// ── Trial Subscription ──────────────────────────────────────

async function loadTrialCard() {
  const card = document.getElementById('trial-card');
  const activeSection = document.getElementById('trial-active-section');
  const buySection = document.getElementById('trial-buy-section');
  const loadingSection = document.getElementById('trial-loading');
  const badge = document.getElementById('trial-badge');
  if (!card) return;

  card.classList.remove('hidden');

  try {
    const res = await API('/api/free/portal/active');

    loadingSection.style.display = 'none';

    if (res.success && res.active) {
      // Active portal exists
      activeSection.classList.remove('hidden');
      buySection.classList.add('hidden');

      const titleEl = document.getElementById('trial-portal-title');
      const daysEl = document.getElementById('trial-portal-days');
      const linkEl = document.getElementById('trial-portal-link');

      if (titleEl) titleEl.textContent = res.title || 'Free Trial Available!';
      if (daysEl) daysEl.textContent = `${res.days || 3} days free bypass access`;
      if (linkEl) linkEl.href = res.url;

      if (badge) { badge.className = 'uid-badge uid-badge-active'; badge.textContent = 'Available'; }
    } else {
      // No active portal — show buy option
      activeSection.classList.add('hidden');
      buySection.classList.remove('hidden');

      const waBtn = document.getElementById('trial-wa-btn');
      if (waBtn) {
        const waUrl = buildWaUrl('Hi! I want to purchase a SynDex bypass subscription. Please help me.');
        waBtn.href = waUrl;
      }

      if (badge) { badge.className = 'uid-badge uid-badge-expired'; badge.textContent = 'Unavailable'; }
    }
  } catch (_) {
    if (loadingSection) loadingSection.style.display = 'none';
    if (buySection) buySection.classList.remove('hidden');
    const waBtn = document.getElementById('trial-wa-btn');
    if (waBtn) waBtn.href = buildWaUrl('Hi! I want to purchase a SynDex bypass subscription.');
  }
}

// ── Notice banner ────────────────────────────────────────────

async function loadNotice() {
  try {
    const data = await API('/api/site/config');
    globalConfig = data;
    if (data.notice_active && data.notice) {
      const notice = document.getElementById('client-notice');
      const txt = document.getElementById('client-notice-text');
      if (notice && txt) { txt.textContent = data.notice; notice.classList.remove('hidden'); }
    }
  } catch (_) {}
}

// ── Products (mini preview) ──────────────────────────────────

function badgeClass(color) {
  return { green:'badge-green', gold:'badge-gold', red:'badge-red', blue:'badge-blue' }[color] || 'badge-green';
}

async function loadClientProducts() {
  const grid = document.getElementById('client-products-grid');
  if (!grid) return;
  try {
    const data = await API('/api/products');
    if (data.success && data.data.length) {
      grid.innerHTML = data.data.map(p => {
        const price = [p.price_usd?`$${p.price_usd}`:null, p.price_bdt?`${p.price_bdt} BDT`:null, p.price_inr?`${p.price_inr} INR`:null].filter(Boolean).join(' / ');
        const waUrl = buildWaUrl(p.whatsapp_msg || `Hi, I want to buy ${p.name}`);

        const imgHTML = p.image_url
          ? `<img src="${escHtml(p.image_url)}" alt="${escHtml(p.name)}" style="width:100%;height:120px;object-fit:contain;border-bottom:1px solid var(--border);padding:8px" loading="lazy"/>`
          : `<div style="height:120px;background:var(--bg3);display:flex;align-items:center;justify-content:center;color:var(--muted);font-size:24px;border-bottom:1px solid var(--border)">🎮</div>`;

        return `<div class="product-card" style="display:flex;flex-direction:column;overflow:hidden">
          ${imgHTML}
          <div class="product-body" style="padding:16px;flex:1;display:flex;flex-direction:column;justify-content:space-between">
            <div>
              <div class="product-name" style="font-weight:600;font-size:15px;margin-bottom:6px">${escHtml(p.name)}</div>
              ${p.badge?`<div class="product-badge ${badgeClass(p.badge_color)}" style="display:inline-block;margin-bottom:8px">${escHtml(p.badge)}</div>`:''}
              ${price?`<div class="product-price" style="font-weight:700;color:var(--red);margin-bottom:12px">${escHtml(price)}</div>`:''}
            </div>
            <a href="${waUrl}" target="_blank" rel="noopener" class="btn-whatsapp" style="margin-top:auto">
              Purchase via WhatsApp
            </a>
          </div>
        </div>`;
      }).join('');
    }
  } catch (_) {}
}

// ── Init ─────────────────────────────────────────────────────

(async () => {
  try {
    await loadNotice(); // Load config first (needed for suspend screens)
    const res = await API('/api/client/me');
    if (res.success && res.user) {
      const user = res.user;

      if (user.suspended) {
        showSuspendedScreen(user);
      } else if (isExpired(user)) {
        showExpiredScreen();
      } else {
        showDashboard(user);
        await Promise.all([refreshUIDStatus(), loadClientProducts()]);
      }
    } else {
      showAuth();
    }
  } catch (err) {
    console.error("Initialization error:", err);
    showAuth();
  } finally {
    hideSplash();
  }
})();
