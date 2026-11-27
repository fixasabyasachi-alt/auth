function initApiKeyField() {
  const el = document.getElementById('apikey-display');
  if (el) el.value = getPanelConfig().apiKey;
}

// ── Settings / Bot ──
function renderSettings() {
  document.getElementById('content').innerHTML = `
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px">
      <div>
        <div class="card" style="margin-bottom:16px">
          <div class="card-header"><div class="card-title">🤖 Primary Discord Bot</div>
            <span id="bot-online-badge" class="badge badge-muted">● Offline</span>
          </div>
          <div class="card-body">
            <p style="font-size:12px;color:var(--muted);margin-bottom:16px">
              Configure and host your Discord bot. The bot will run in the background once started.
            </p>

            <div class="bot-status-bar">
              <div class="dot" id="bot-dot" style="background:var(--muted)"></div>
              <span class="bot-status-text" id="bot-status-text">Offline</span>
              <div style="margin-left:auto;display:flex;gap:8px">
                <button class="btn btn-primary btn-sm" onclick="openBotModal()">Configure & Start</button>
                <button class="btn btn-red btn-sm" onclick="stopBot()">Stop</button>
              </div>
            </div>

            <div class="form-group">
              <label class="form-label">Bot Log</label>
              <div class="bot-log" id="bot-log"><span style="color:var(--muted)">Bot not started...</span></div>
            </div>
          </div>
        </div>

        <div class="card">
          <div class="card-header"><div class="card-title">🔑 API Key</div></div>
          <div class="card-body">
            <div class="form-group">
              <label class="form-label">REST API Key</label>
              <div style="display:flex;gap:8px">
                <input class="form-input" type="password" id="apikey-display" value="" readonly/>
                <button class="btn btn-ghost btn-sm" onclick="copyApiKey()">Copy</button>
              </div>
            </div>
            <div style="display:flex;gap:8px;flex-wrap:wrap">
              <span class="badge badge-green">Enabled</span>
              <span class="badge badge-muted">Active limit: 59</span>
              <span class="badge badge-muted">Daily: 59</span>
            </div>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-header"><div class="card-title">⚡ Bot Commands</div></div>
        <div class="card-body">
          <p style="font-size:12px;color:var(--muted);margin-bottom:16px">Available slash commands when bot is running:</p>
          ${[
            ['/add', 'Add a UID to the bypass list', 'admin'],
            ['/remove', 'Remove a UID from the list', 'admin'],
            ['/info', 'Get info about a UID', 'member'],
            ['/trialtoggle', 'Toggle trial status for a UID', 'admin'],
            ['/list', 'List all registered UIDs', 'admin'],
          ].map(([cmd, desc, perm]) => `
            <div style="display:flex;align-items:center;gap:10px;padding:10px 0;border-bottom:1px solid var(--border)">
              <code style="background:var(--bg3);padding:3px 8px;border-radius:5px;font-family:var(--mono);font-size:12px;color:var(--accent);border:1px solid var(--border);white-space:nowrap">${cmd}</code>
              <span style="flex:1;font-size:12px;color:var(--muted)">${desc}</span>
              <span class="badge ${perm==='admin'?'badge-gold':'badge-blue'}">${perm}</span>
            </div>
          `).join('')}
          <div style="margin-top:16px;padding:12px;background:var(--bg3);border-radius:8px;font-size:12px;color:var(--muted);border:1px solid var(--border)">
            💡 Administrators always have access. The allowed role grants non-admin members access to commands.
          </div>
        </div>
      </div>
    </div>
  `;

  // Start polling bot status
  initApiKeyField();
  pollBotStatus();
  if (botLogInterval) clearInterval(botLogInterval);
  botLogInterval = setInterval(pollBotStatus, 3000);
}

async function pollBotStatus() {
  const res = await apiFetch('/api/bot/status');
  const statusEl = document.getElementById('bot-status-text');
  const dotEl = document.getElementById('bot-dot');
  const badgeEl = document.getElementById('bot-online-badge');
  const logEl = document.getElementById('bot-log');
  if (!statusEl) { clearInterval(botLogInterval); return; }

  const statusMap = {
    online:      { text:'Online', color:'var(--green)', badge:'badge-green' },
    offline:     { text:'Offline', color:'var(--muted)', badge:'badge-muted' },
    connecting:  { text:'Connecting...', color:'var(--gold)', badge:'badge-gold' },
    degraded:    { text:'Degraded', color:'var(--gold)', badge:'badge-gold' },
  };
  const s = statusMap[res.status] || statusMap.offline;
  statusEl.textContent = s.text;
  dotEl.style.background = s.color;
  dotEl.style.boxShadow = `0 0 6px ${s.color}`;
  badgeEl.className = `badge ${s.badge}`;
  badgeEl.textContent = `● ${s.text}`;

  if (logEl && res.log && res.log.length) {
    logEl.innerHTML = res.log.map(l => {
      const cls = l.includes('✅') || l.includes('[+]') ? 'ok'
                : l.includes('❌') || l.includes('[-]') ? 'err'
                : l.includes('⚠️') ? 'warn' : '';
      return `<div class="log-line ${cls}">${l}</div>`;
    }).join('');
    logEl.scrollTop = logEl.scrollHeight;
  }
}

