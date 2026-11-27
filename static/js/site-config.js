/** Site configuration management (super admin only). */

async function renderSiteConfig() {
  const me = await apiFetch('/api/auth/me');
  const isSuper = me.success && me.user?.role === 'super_admin';

  if (!isSuper) {
    document.getElementById('content').innerHTML = `
      <div class="card" style="max-width:520px">
        <div class="card-body empty">
          <p>Only <strong>Super Admin</strong> can configure site-wide settings.</p>
          <p style="margin-top:8px;font-size:12px">Your role: <span class="badge badge-muted">${me.user?.role || 'unknown'}</span></p>
        </div>
      </div>`;
    return;
  }

  const res = await apiFetch('/api/site/config');
  if (!res.success) {
    document.getElementById('content').innerHTML = `
      <div class="card" style="max-width:520px">
        <div class="card-body empty">
          <p style="color:var(--accent)">Failed to load site configuration.</p>
          <p style="margin-top:8px;font-size:12px">${escapeHtml(res.message || 'Unknown error')}</p>
        </div>
      </div>`;
    return;
  }

  const notice = res.notice || '';
  const noticeActive = !!res.notice_active;
  const maintenance = !!res.maintenance;
  const siteName = res.site_name || 'SynDex Official';
  const whatsapp = res.whatsapp || '';
  const whatsappLink = res.whatsapp_link || '';
  const discordLink = res.discord_link || '';
  const downloadLink = res.download_link || 'https://auth.excheatsofficial.xyz/';
  const suspendNotice = res.suspend_notice || 'Your account has been suspended. Please contact support.';
  const suspendWhatsapp = res.suspend_whatsapp || '';
  const heroImage = res.hero_image || '';
  const heroTitle = res.hero_title || '';
  const heroSubtitle = res.hero_subtitle || '';

  document.getElementById('content').innerHTML = `
    <div class="card" style="max-width:680px">
      <div class="card-header">
        <div>
          <div class="card-title">Site Settings</div>
          <div class="card-sub">Configure maintenance mode, notice banner, WhatsApp link, and file downloads.</div>
        </div>
      </div>
      <div class="card-body">
        <form onsubmit="submitSiteConfig(event)">
          <div class="form-group">
            <label class="form-label" for="config-site-name">Branding Title (Site Name)</label>
            <input class="form-input" id="config-site-name" required value="${escapeAttr(siteName)}" placeholder="e.g. SynDex Official"/>
          </div>

          <div class="form-group" style="margin-top:20px;padding:16px;background:rgba(232,50,44,0.06);border:1px solid rgba(232,50,44,0.15);border-radius:8px">
            <label class="form-label" style="display:flex;align-items:center;gap:10px;cursor:pointer;user-select:none;font-weight:bold;color:var(--accent)">
              <input type="checkbox" id="config-maintenance" ${maintenance ? 'checked' : ''} style="width:16px;height:16px;accent-color:var(--accent)"/>
              ⚠️ Enable Maintenance Mode
            </label>
            <p style="font-size:11px;color:var(--muted);margin-left:26px;margin-top:4px">
              When enabled, all non-admin visitors to the homepage and client area will see a beautiful maintenance screen and will not be able to interact with services.
            </p>
          </div>

          <div class="form-group" style="margin-top:24px">
            <label class="form-label" style="display:flex;align-items:center;gap:10px;cursor:pointer;user-select:none">
              <input type="checkbox" id="config-notice-active" ${noticeActive ? 'checked' : ''} style="width:16px;height:16px;accent-color:var(--accent)"/>
              Show Public Notice Banner
            </label>
            <p style="font-size:11px;color:var(--muted);margin-left:26px;margin-top:4px">
              When enabled, a moving header notice banner will appear at the top of the homepage and client dashboard.
            </p>
          </div>

          <div class="form-group" style="margin-top:12px">
            <label class="form-label" for="config-notice">Notice Banner Text</label>
            <textarea class="form-input" id="config-notice" rows="3" placeholder="e.g. 🔥 MAINTENANCE COMPLETED! Added Android 14 full compatibility. Purchase keys via WhatsApp! 🔥" style="font-family:inherit">${escapeHtml(notice)}</textarea>
          </div>

          <div class="form-group" style="margin-top:24px">
            <label class="form-label" for="config-whatsapp">WhatsApp Support/Purchase Phone Number</label>
            <input class="form-input" id="config-whatsapp" value="${escapeAttr(whatsapp)}" placeholder="e.g. +8801700000000 (include country code)"/>
            <p style="font-size:11px;color:var(--muted);margin-top:4px">
              This number is used to create direct chat/purchase links for visitors on the public homepage.
            </p>
          </div>

          <div class="form-group" style="margin-top:24px">
            <label class="form-label" for="config-whatsapp-link">WhatsApp Purchase/Chat Link</label>
            <input class="form-input" id="config-whatsapp-link" value="${escapeAttr(whatsappLink)}" placeholder="e.g. https://wa.me/message/..."/>
            <p style="font-size:11px;color:var(--muted);margin-top:4px">
              Direct link opened when developers click the WhatsApp option in the purchase modal.
            </p>
          </div>

          <div class="form-group" style="margin-top:24px">
            <label class="form-label" for="config-discord-link">Discord Server Invite Link</label>
            <input class="form-input" id="config-discord-link" value="${escapeAttr(discordLink)}" placeholder="e.g. https://discord.gg/..."/>
            <p style="font-size:11px;color:var(--muted);margin-top:4px">
              Direct invite link opened when developers click the Discord Server option in the purchase modal.
            </p>
          </div>

          <div class="form-group" style="margin-top:24px">
            <label class="form-label" for="config-download-link">Bypass File Download Link</label>
            <input class="form-input" id="config-download-link" value="${escapeAttr(downloadLink)}" placeholder="e.g. https://auth.excheatsofficial.xyz/download/bypass.zip"/>
            <p style="font-size:11px;color:var(--muted);margin-top:4px">
              This link is displayed as a premium download button inside the client dashboard.
            </p>
          </div>

          <div class="form-group" style="margin-top:24px;border-top:1px solid var(--border);padding-top:24px">
            <div style="font-size:13px;font-weight:600;color:var(--gold);margin-bottom:16px">🖼️ Homepage Hero Section</div>
            <label class="form-label" for="config-hero-image">Character / Model Image URL</label>
            <input class="form-input" id="config-hero-image" value="${escapeAttr(heroImage)}" placeholder="https://i.imgur.com/yourimage.png (PNG with transparent bg recommended)"/>
            <p style="font-size:11px;color:var(--muted);margin-top:4px">
              This image appears on the right side of the homepage hero. Use a PNG with transparent background for best results (character, mascot, etc).
            </p>
            ${heroImage ? `<div style="margin-top:10px;text-align:center"><img src="${escapeAttr(heroImage)}" style="max-height:120px;border-radius:8px;border:1px solid var(--border);object-fit:contain;background:var(--bg3);padding:8px" onerror="this.style.display='none'"/></div>` : ''}
          </div>

          <div class="form-group" style="margin-top:16px">
            <label class="form-label" for="config-hero-title">Hero Title (optional override)</label>
            <input class="form-input" id="config-hero-title" value="${escapeAttr(heroTitle)}" placeholder="Welcome to SynDex Official"/>
            <p style="font-size:11px;color:var(--muted);margin-top:4px">Leave blank to use default title.</p>
          </div>

          <div class="form-group" style="margin-top:16px">
            <label class="form-label" for="config-hero-subtitle">Hero Subtitle (optional override)</label>
            <input class="form-input" id="config-hero-subtitle" value="${escapeAttr(heroSubtitle)}" placeholder="High-Performance Gaming Panels &amp; Secure Bypass Services"/>
            <p style="font-size:11px;color:var(--muted);margin-top:4px">Leave blank to use default subtitle.</p>
          </div>

          <div class="form-group" style="margin-top:32px;border-top:1px solid var(--border);padding-top:24px">
            <div style="font-size:13px;font-weight:600;color:var(--accent);margin-bottom:16px">🚫 Suspension Settings</div>
            <label class="form-label" for="config-suspend-notice">Suspended Account Notice Message</label>
            <textarea class="form-input" id="config-suspend-notice" rows="3" placeholder="e.g. Your account has been suspended due to violation of terms. Contact admin to resolve." style="font-family:inherit">${escapeHtml(suspendNotice)}</textarea>
            <p style="font-size:11px;color:var(--muted);margin-top:4px">
              This message is shown to any client whose account has been suspended.
            </p>
          </div>

          <div class="form-group" style="margin-top:16px">
            <label class="form-label" for="config-suspend-whatsapp">Admin WhatsApp Number for Suspension Contact</label>
            <input class="form-input" id="config-suspend-whatsapp" value="${escapeAttr(suspendWhatsapp)}" placeholder="e.g. +8801700000000 (leave blank to use global WhatsApp)"/>
            <p style="font-size:11px;color:var(--muted);margin-top:4px">
              Suspended and expired clients will see a WhatsApp button pointing to this number. Leave blank to use the global WhatsApp number above.
            </p>
          </div>

          <button type="submit" class="btn btn-primary" style="margin-top:24px;width:100%;justify-content:center">Save Settings</button>
        </form>
      </div>
    </div>

    <!-- System Backup Card -->
    <div class="card" style="max-width:680px;margin-top:24px">
      <div class="card-header">
        <div>
          <div class="card-title">System Backup</div>
          <div class="card-sub">Manually backup system databases, client records, products, and visitor logs to Discord.</div>
        </div>
      </div>
      <div class="card-body">
        <p style="font-size:12px;color:var(--muted);margin-bottom:16px;line-height:1.5">
          This will compress all files in the <code>data/</code> folder (including visitor logs, products, client credentials, and settings) into a single ZIP archive and send it to your configured Discord webhook. No data will be deleted.
        </p>
        <button type="button" class="btn btn-primary" id="btn-trigger-backup" onclick="triggerManualBackup()" style="background:linear-gradient(135deg,#7289da,#5b73c7);border:none;width:100%;justify-content:center">
          📦 Backup Now to Discord
        </button>
      </div>
    </div>
  `;
}

async function submitSiteConfig(e) {
  e.preventDefault();
  const site_name = document.getElementById('config-site-name').value.trim();
  const maintenance = document.getElementById('config-maintenance').checked;
  const notice_active = document.getElementById('config-notice-active').checked;
  const notice = document.getElementById('config-notice').value.trim();
  const whatsapp = document.getElementById('config-whatsapp').value.trim();
  const whatsapp_link = document.getElementById('config-whatsapp-link').value.trim();
  const discord_link = document.getElementById('config-discord-link').value.trim();
  const download_link = document.getElementById('config-download-link').value.trim();
  const suspend_notice = document.getElementById('config-suspend-notice').value.trim();
  const suspend_whatsapp = document.getElementById('config-suspend-whatsapp').value.trim();

  const payload = {
    site_name,
    maintenance,
    notice_active,
    notice,
    whatsapp,
    whatsapp_link,
    discord_link,
    download_link,
    suspend_notice,
    suspend_whatsapp,
    hero_image: document.getElementById('config-hero-image')?.value.trim() || '',
    hero_title: document.getElementById('config-hero-title')?.value.trim() || '',
    hero_subtitle: document.getElementById('config-hero-subtitle')?.value.trim() || '',
  };

  const res = await apiFetch('/api/site/config', 'PATCH', payload);
  toast(res.message || (res.success ? 'Configuration saved' : 'Failed'), res.success ? 'success' : 'error');
  if (res.success) {
    await renderSiteConfig();
  }
}

async function triggerManualBackup() {
  const btn = document.getElementById('btn-trigger-backup');
  if (!btn) return;

  btn.disabled = true;
  btn.textContent = '📦 Creating & Sending Backup...';

  try {
    const res = await apiFetch('/api/site/backup', 'POST');
    toast(res.message || (res.success ? 'Backup sent successfully' : 'Backup failed'), res.success ? 'success' : 'error');
  } catch (err) {
    toast('An error occurred while creating/sending backup.', 'error');
  } finally {
    btn.disabled = false;
    btn.textContent = '📦 Backup Now to Discord';
  }
}
