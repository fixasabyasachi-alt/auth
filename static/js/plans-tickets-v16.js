/* ELITE AUTH — Subscription Plans, Seller API Gating & Rich Media Ticket Center */
(function () {
  let _activeTicketId = null;
  let _ticketPollTimer = null;
  let _cachedTickets = [];
  let _cachedPlans = [];
  let _cachedSub = null;
  let _ticketListTab = 'active'; // 'active' | 'history'

  // Pending media attachment state (for QR images, screenshots, files, voice notes)
  let _pendingAttachment = null; // { type: 'image'|'audio'|'file', name, data }
  let _mediaRecorder = null;
  let _audioChunks = [];
  let _recStream = null;
  let _recAudioCtx = null;
  let _recSource = null;
  let _recProcessor = null;
  let _recPcmChunks = [];
  let _recSampleRate = 44100;
  let _recTimer = null;
  let _recSeconds = 0;
  let _isRecording = false;
  let _lastTicketRenderSig = '';
  const _audioBlobUrlCache = new Map();

  function _audioDataUrlToBlobUrl(dataUrl) {
    if (!dataUrl || typeof dataUrl !== 'string' || !dataUrl.startsWith('data:')) return dataUrl || '';
    if (_audioBlobUrlCache.has(dataUrl)) return _audioBlobUrlCache.get(dataUrl);
    try {
      const comma = dataUrl.indexOf(',');
      if (comma < 0) return dataUrl;
      const meta = dataUrl.slice(5, comma);
      const mime = meta.split(';')[0] || 'audio/wav';
      const bstr = atob(dataUrl.slice(comma + 1));
      const u8 = new Uint8Array(bstr.length);
      for (let i = 0; i < bstr.length; i++) u8[i] = bstr.charCodeAt(i);
      const url = URL.createObjectURL(new Blob([u8], { type: mime }));
      _audioBlobUrlCache.set(dataUrl, url);
      return url;
    } catch (_) {
      return dataUrl;
    }
  }

  function _encodeMonoWav(floatChunks, inputRate, targetRate) {
    let totalLen = 0;
    for (let i = 0; i < floatChunks.length; i++) totalLen += floatChunks[i].length;
    const merged = new Float32Array(totalLen);
    let offset = 0;
    for (let i = 0; i < floatChunks.length; i++) {
      merged.set(floatChunks[i], offset);
      offset += floatChunks[i].length;
    }
    const outRate = targetRate || 16000;
    const ratio = inputRate / outRate;
    const outLen = Math.max(1, Math.floor(merged.length / ratio));
    const pcm = new Int16Array(outLen);
    for (let i = 0; i < outLen; i++) {
      const idx = Math.min(merged.length - 1, Math.floor(i * ratio));
      const s = Math.max(-1, Math.min(1, merged[idx]));
      pcm[i] = s < 0 ? s * 0x8000 : s * 0x7fff;
    }
    const dataBytes = pcm.length * 2;
    const buf = new ArrayBuffer(44 + dataBytes);
    const v = new DataView(buf);
    const writeStr = (pos, str) => { for (let i = 0; i < str.length; i++) v.setUint8(pos + i, str.charCodeAt(i)); };
    writeStr(0, 'RIFF');
    v.setUint32(4, 36 + dataBytes, true);
    writeStr(8, 'WAVE');
    writeStr(12, 'fmt ');
    v.setUint32(16, 16, true);
    v.setUint16(20, 1, true); // PCM
    v.setUint16(22, 1, true); // Mono
    v.setUint32(24, outRate, true);
    v.setUint32(28, outRate * 2, true);
    v.setUint16(32, 2, true);
    v.setUint16(34, 16, true);
    writeStr(36, 'data');
    v.setUint32(40, dataBytes, true);
    let p = 44;
    for (let i = 0; i < pcm.length; i++, p += 2) v.setInt16(p, pcm[i], true);
    return {
      blob: new Blob([buf], { type: 'audio/wav' }),
      durationSec: Math.max(1, Math.round(pcm.length / outRate)),
    };
  }

  function _parseVoiceDurationLabel(name) {
    const m = String(name || '').match(/(\d+)m(\d+)s/);
    if (!m) return '';
    return `${parseInt(m[1], 10)}:${m[2]}`;
  }

  function stopTicketPoll() {
    if (_ticketPollTimer) {
      clearInterval(_ticketPollTimer);
      _ticketPollTimer = null;
    }
  }

  function cleanupRecorder() {
    if (_recTimer) { clearInterval(_recTimer); _recTimer = null; }
    if (_recProcessor) {
      try { _recProcessor.disconnect(); } catch (_) {}
      _recProcessor = null;
    }
    if (_recSource) {
      try { _recSource.disconnect(); } catch (_) {}
      _recSource = null;
    }
    if (_recAudioCtx) {
      try { _recAudioCtx.close(); } catch (_) {}
      _recAudioCtx = null;
    }
    if (_mediaRecorder && _mediaRecorder.state !== 'inactive') {
      try { _mediaRecorder.stop(); } catch (_) {}
    }
    if (_recStream) {
      try { _recStream.getTracks().forEach(t => t.stop()); } catch (_) {}
    }
    _mediaRecorder = null;
    _recStream = null;
    _audioChunks = [];
    _recPcmChunks = [];
    _recSeconds = 0;
    _isRecording = false;
  }

  function statusBadge(status) {
    const s = (status || 'open').toLowerCase();
    if (s === 'approved') return `<span class="ap-badge ap-badge-green">APPROVED</span>`;
    if (s === 'closed') return `<span class="ap-badge ap-badge-gray">CLOSED</span>`;
    return `<span class="ap-badge ap-badge-amber">OPEN</span>`;
  }

  function typeBadge(ttype) {
    return (ttype || '').toLowerCase() === 'support'
      ? `<span class="ap-badge ap-badge-blue" style="font-size:10px;">SUPPORT</span>`
      : `<span class="ap-badge ap-badge-red" style="font-size:10px;">BUY PLAN</span>`;
  }

  function limitText(used, max) {
    return max === -1 ? `${used} / Unlimited` : `${used} / ${max}`;
  }

  function fmtRecTime(sec) {
    const m = Math.floor(sec / 60);
    const s = sec % 60;
    return `${m}:${s < 10 ? '0' : ''}${s}`;
  }

  function _me() {
    return window.AP_USER || window.INITIAL_USER || (typeof AP_USER !== 'undefined' ? AP_USER : null);
  }

  function _isOwner() {
    const u = _me();
    return Boolean(u && u.role === 'superadmin');
  }

  function isOwnerRole(role) {
    return role === 'superadmin' || role === 'owner';
  }

  async function refreshTicketBadge() {
    try {
      const res = await apFetch('/tickets');
      if (!res || !res.success) return;
      const badge = document.getElementById('ap-tickets-badge');
      if (badge) {
        const cnt = res.open_count || 0;
        if (cnt > 0) {
          badge.textContent = String(cnt);
          badge.style.display = 'inline-block';
        } else {
          badge.style.display = 'none';
        }
      }
    } catch (_) {}
  }

  window.apRefreshTicketBadge = refreshTicketBadge;

  window.apRenderSidebarTickets = function (tickets) {
    if (Array.isArray(tickets)) _cachedTickets = tickets;
    const list = _cachedTickets || [];
    const isOwner = _isOwner();
    const active = list.filter(t => (t.status || 'open').toLowerCase() !== 'closed');
    const closed = list.filter(t => (t.status || '').toLowerCase() === 'closed');

    const badge = document.getElementById('ap-tickets-badge');
    if (badge) {
      badge.textContent = String(active.length);
      badge.style.display = active.length > 0 ? 'inline-block' : 'none';
    }
    const hBadge = document.getElementById('ap-history-badge');
    if (hBadge && isOwner) {
      hBadge.textContent = String(closed.length);
      hBadge.style.display = closed.length > 0 ? 'inline-block' : 'none';
    }
    const wrap = document.getElementById('ap-sb-ticket-channels');
    if (!wrap) return;
    if (active.length === 0) {
      wrap.innerHTML = '';
      return;
    }
    wrap.innerHTML = active.map(t => {
      const isSelected = Number(_activeTicketId) === Number(t.id) && window.apCurrentPage === 'tickets';
      const subLabel = isOwner ? apEsc(t.username || '') : (t.requested_plan ? apEsc(t.requested_plan) : 'Support');
      return `
        <div class="ap-nav-item ap-sb-ticket-item ${isSelected ? 'active' : ''}" data-sb-tid="${t.id}"
             onclick="apOpenSidebarTicket(${t.id})"
             style="padding:6px 10px; font-size:12px; border-radius:8px; display:flex; align-items:center; justify-content:space-between; gap:6px;">
          <span style="display:flex; align-items:center; gap:6px; min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">
            <span style="color:#ff4d6d; font-weight:800;">#</span>
            <strong style="color:#f8fafc;">${apEsc(t.ticket_number)}</strong>
          </span>
          <span style="font-size:10.5px; color:var(--ap-muted); max-width:74px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${subLabel}</span>
        </div>
      `;
    }).join('');
  };

  window.apOpenSidebarTicket = async function (ticketId) {
    _activeTicketId = ticketId;
    document.querySelectorAll('.ap-nav-item').forEach(i => i.classList.remove('active'));
    document.querySelector(`.ap-sb-ticket-item[data-sb-tid="${ticketId}"]`)?.classList.add('active');
    window.apCurrentPage = 'tickets';
    const titleEl = document.getElementById('ap-page-title');
    const bcEl = document.getElementById('ap-bc-current');
    if (titleEl) titleEl.textContent = 'Support & Billing Tickets';
    if (bcEl) bcEl.textContent = 'Tickets';
    await window.apTicketsPage(ticketId);
  };

  window.apOpenUpgradeModal = function () {
    apNav('plans', document.getElementById('ap-nav-plans'));
  };

  window.apPlansPage = async function () {
    stopTicketPoll();
    cleanupRecorder();
    const content = document.getElementById('ap-content');
    if (!content) return;

    function _renderPlans(plans, sub) {
      const isOwner = _isOwner();
      const expLabel = sub.is_superadmin
        ? 'Lifetime (Owner)'
        : sub.is_expired
          ? `<span style="color:#ff4d6d;font-weight:800;">EXPIRED (${apEsc(sub.plan_expires_at || '')})</span>`
          : sub.plan_expires_at
            ? `${sub.days_remaining}d left <span style="color:var(--ap-muted);font-size:11px;">(${apEsc(sub.plan_expires_at)})</span>`
            : (sub.plan_key === 'free' ? 'Free Tier (No Expiry)' : 'Lifetime');
      const sellerLabel = sub.seller_api_active
        ? `<span class="ap-badge ap-badge-green">ACTIVE</span>${sub.seller_api_days_remaining ? ` <span style="font-size:11px;color:var(--ap-muted);">${sub.seller_api_days_remaining}d left</span>` : ''}`
        : `<span class="ap-badge ap-badge-red">LOCKED</span>`;

      content.innerHTML = `
        <div class="app-ws-container">
          <div class="ap-section-hdr" style="margin-bottom:20px;">
            <div>
              <h2 style="font-size:22px; font-weight:800; color:var(--ap-text);">Subscription Plans</h2>
              <p style="font-size:13.5px; color:var(--ap-muted); margin-top:3px;">
                Compare Free Trial, Developer Plan, and Seller Plan — open a ticket to upgrade or get support.
              </p>
            </div>
            <div style="display:flex; gap:10px; flex-wrap:wrap;">
              ${!isOwner ? `
                <button type="button" class="ap-btn ap-btn-primary" onclick="apOpenCreateTicketModal('Developer')">+ Buy Plan Ticket</button>
                <button type="button" class="ap-btn ap-btn-ghost" onclick="apOpenCreateTicketModal('')">+ Free Support Ticket</button>
              ` : `
                <button type="button" class="ap-btn ap-btn-primary" onclick="apNav('tickets', document.getElementById('ap-nav-tickets'))">Open Active Tickets</button>
                <button type="button" class="ap-btn ap-btn-ghost" onclick="apNav('ticket-history', document.getElementById('ap-nav-ticket-history'))">Closed History</button>
              `}
            </div>
          </div>

          <!-- Current Subscription & Usage Summary -->
          <div class="ap-grid ap-grid-4" style="margin-bottom:22px;">
            <div class="ap-card" style="padding:18px 20px;">
              <div class="ap-stat-lbl">Current Plan</div>
              <div class="ap-stat-val" style="font-size:20px; color:${sub.is_expired ? '#ff4d6d' : '#fff'};">${apEsc(sub.plan || 'Free')}</div>
              <div style="font-size:12px; color:var(--ap-muted); margin-top:4px;">${expLabel}</div>
            </div>
            <div class="ap-card" style="padding:18px 20px;">
              <div class="ap-stat-lbl">Applications Limit</div>
              <div class="ap-stat-val" style="font-size:20px;">${limitText(sub.apps_used || 0, sub.max_apps ?? 1)}</div>
              <div style="font-size:12px; color:var(--ap-muted); margin-top:4px;">${sub.is_expired ? 'All apps paused on expiry' : 'Active workspace quota'}</div>
            </div>
            <div class="ap-card" style="padding:18px 20px;">
              <div class="ap-stat-lbl">Users/App &amp; Licenses</div>
              <div class="ap-stat-val" style="font-size:18px;">${sub.max_users_per_app === -1 ? 'Unlimited' : (sub.max_users_per_app || 10).toLocaleString()} <span style="font-size:12px;color:var(--ap-muted);">/ app</span></div>
              <div style="font-size:12px; color:var(--ap-muted); margin-top:4px;">${limitText(sub.keys_used || 0, sub.max_keys ?? 10)} license keys</div>
            </div>
            <div class="ap-card" style="padding:18px 20px;">
              <div class="ap-stat-lbl">Seller API · Bots · Webhooks</div>
              <div style="margin-top:8px;">${sellerLabel}</div>
              <div style="font-size:11.5px; color:var(--ap-muted); margin-top:6px;">
                ${sub.seller_api_active ? 'Seller API, Discord &amp; Telegram Bot ready' : 'Requires Seller Plan (₹399/mo · ₹1,500/yr)'}
              </div>
            </div>
          </div>

          ${!isOwner ? `
            <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(280px, 1fr)); gap:16px; margin-bottom:22px;">
              <div class="ap-card" style="padding:18px 20px; border:1px solid rgba(59,130,246,0.3); display:flex; align-items:center; justify-content:space-between; gap:14px;">
                <div>
                  <div style="font-size:14.5px; font-weight:800; color:#fff;">Free Tier Support Ticket</div>
                  <div style="font-size:12px; color:var(--ap-muted); margin-top:3px;">Need help with setup, SDKs, or your account?</div>
                </div>
                <button type="button" class="ap-btn ap-btn-ghost ap-btn-sm" onclick="apOpenCreateTicketModal('')">Open Support</button>
              </div>
              <div class="ap-card" style="padding:18px 20px; border:1px solid rgba(239,35,60,0.45); display:flex; align-items:center; justify-content:space-between; gap:14px;">
                <div>
                  <div style="font-size:14.5px; font-weight:800; color:#fff;">Buy Developer / Seller Plan</div>
                  <div style="font-size:12px; color:var(--ap-muted); margin-top:3px;">Creates a live ticket under Tickets in your sidebar immediately.</div>
                </div>
                <button type="button" class="ap-btn ap-btn-primary ap-btn-sm" onclick="apOpenCreateTicketModal('Seller')">Buy Plan</button>
              </div>
            </div>
          ` : ''}

          <!-- 3 Plan Cards -->
          <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(260px, 1fr)); gap:18px; margin-bottom:22px;">
            ${plans.map(p => {
              const isCurrent = (sub.plan_key === (p.id || '').toLowerCase()) && !sub.is_expired;
              const highlight = p.id === 'Developer' || p.id === 'Seller';
              return `
                <div class="ap-card" style="padding:22px; display:flex; flex-direction:column; justify-content:space-between; border:1px solid ${p.id === 'Seller' ? 'rgba(239,35,60,0.52)' : 'var(--ap-border)'};">
                  <div>
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
                      <span style="font-size:18px; font-weight:800; color:#fff;">${apEsc(p.name)}</span>
                      <span class="ap-badge ${p.id === 'Free' ? 'ap-badge-amber' : (p.id === 'Developer' ? 'ap-badge-blue' : 'ap-badge-red')}">${apEsc(p.badge || p.id)}</span>
                    </div>
                    <div style="font-size:22px; font-weight:800; color:#ff4d6d; font-family:var(--ap-mono);">${apEsc(p.price_label)}</div>
                    ${p.price_yearly_label && p.id !== 'Free' ? `<div style="font-size:13px; font-weight:700; color:#cbd5e1; margin-top:3px; margin-bottom:14px; font-family:var(--ap-mono);">or ${apEsc(p.price_yearly_label)}</div>` : `<div style="margin-bottom:14px;"></div>`}
                    <ul style="list-style:none; padding:0; margin:0 0 18px; display:flex; flex-direction:column; gap:8px;">
                      ${(p.features || []).map(f => {
                        const isNo = f.toLowerCase().startsWith('no ');
                        return `
                          <li style="font-size:13px; color:${isNo ? '#94a3b8' : '#cbd5e1'}; display:flex; align-items:center; gap:8px;">
                            <span style="color:${isNo ? '#f87171' : '#22c55e'}; font-weight:800;">${isNo ? '✕' : '✓'}</span>
                            <span>${apEsc(f)}</span>
                          </li>
                        `;
                      }).join('')}
                    </ul>
                  </div>
                  ${p.id === 'Free' ? `
                    <button type="button" class="ap-btn ap-btn-ghost" style="width:100%; justify-content:center;" disabled>
                      ${isCurrent ? 'Current Plan' : 'Default Free Tier'}
                    </button>
                  ` : `
                    <button type="button" class="ap-btn ${highlight ? 'ap-btn-primary' : 'ap-btn-ghost'}" style="width:100%; justify-content:center;" onclick="apOpenCreateTicketModal('${apAttr(p.id)}')">
                      ${isCurrent ? 'Renew / Extend ' + apEsc(p.name) : 'Buy ' + apEsc(p.name) + ' (Open Ticket)'}
                    </button>
                  `}
                </div>
              `;
            }).join('')}
          </div>

          <!-- KeyAuth-Style Full Feature Comparison Matrix -->
          <div class="ap-card" style="padding:0; overflow:hidden;">
            <div style="padding:15px 20px; border-bottom:1px solid var(--ap-border);">
              <div style="font-size:15px; font-weight:800; color:#fff;">Complete Feature Comparison</div>
              <div style="font-size:12px; color:var(--ap-muted);">Official ELITE AUTH plan matrix — exact quotas &amp; module permissions</div>
            </div>
            <div style="overflow-x:auto;">
              <table class="ap-table" style="min-width:640px;">
                <thead>
                  <tr>
                    <th style="width:42%;">Features</th>
                    <th style="text-align:center;">Free Trial<div style="font-size:11px;font-weight:600;color:var(--ap-muted);">Free</div></th>
                    <th style="text-align:center;">Developer<div style="font-size:11px;font-weight:600;color:#ff6b81;">₹150/30d · ₹1,000/1yr</div></th>
                    <th style="text-align:center;">Seller<div style="font-size:11px;font-weight:600;color:#4ade80;">₹399/30d · ₹1,500/1yr</div></th>
                  </tr>
                </thead>
                <tbody>${renderComparisonRowsHtml()}</tbody>
              </table>
            </div>
          </div>
        </div>
      `;
    }

    // 0ms instant render from server-injected INITIAL_PLANS!
    const _curUser = _me();
    if (Array.isArray(window.INITIAL_PLANS) && window.INITIAL_PLANS.length > 0) {
      _cachedPlans = window.INITIAL_PLANS;
      _cachedSub = (_curUser && _curUser.subscription) || _cachedSub || {};
      _renderPlans(_cachedPlans, _cachedSub);
    } else if (_cachedPlans.length > 0) {
      _renderPlans(_cachedPlans, _cachedSub || (_curUser && _curUser.subscription) || {});
    } else {
      content.innerHTML = `<div class="ap-loading"><div class="ap-spinner"></div></div>`;
    }

    const plansRes = await apFetch('/plans');
    if (plansRes && plansRes.success) {
      _cachedPlans = plansRes.plans || _cachedPlans;
      _cachedSub = plansRes.subscription || _cachedSub;
      _renderPlans(_cachedPlans, _cachedSub);
    }
  };

  window.apTicketsPage = async function (openTicketId) {
    stopTicketPoll();
    cleanupRecorder();
    _pendingAttachment = null;
    const content = document.getElementById('ap-content');
    if (!content) return;

    const isOwner = _isOwner();
    if (!Array.isArray(_cachedTickets) || _cachedTickets.length === 0) {
      if (Array.isArray(window.INITIAL_TICKETS)) {
        _cachedTickets = window.INITIAL_TICKETS;
      }
    }

    const ticketsRes = await apFetch('/tickets');
    if (ticketsRes && ticketsRes.success) {
      _cachedTickets = ticketsRes.data || [];
    }
    window.apRenderSidebarTickets(_cachedTickets);

    const activeTickets = _cachedTickets.filter(t => (t.status || 'open').toLowerCase() !== 'closed');

    content.innerHTML = `
      <div class="app-ws-container">
        <div class="ap-section-hdr" style="margin-bottom:16px;">
          <div>
            <h2 style="font-size:21px; font-weight:800; color:var(--ap-text);">
              ${isOwner ? 'Active Open Tickets' : 'Your Active Tickets'} (${activeTickets.length})
            </h2>
            <p style="font-size:13px; color:var(--ap-muted); margin-top:2px;">
              ${isOwner
                ? 'Live chats with buyers — send QR, screenshots, voice notes, approve plans, or close tickets directly to History.'
                : 'Your open support &amp; plan purchase tickets. Only the Owner can close a ticket.'}
            </p>
          </div>
          <div style="display:flex; gap:10px; flex-wrap:wrap;">
            ${!isOwner ? `
              <button type="button" class="ap-btn ap-btn-primary ap-btn-sm" onclick="apOpenCreateTicketModal('Developer')">+ Buy Plan Ticket</button>
              <button type="button" class="ap-btn ap-btn-ghost ap-btn-sm" onclick="apOpenCreateTicketModal('')">+ Support Ticket</button>
            ` : `
              ${activeTickets.length > 0 ? `<button type="button" class="ap-btn ap-btn-danger ap-btn-sm" onclick="apClearAllTicketsNow()">Clear All Tickets (${activeTickets.length})</button>` : ''}
              <button type="button" class="ap-btn ap-btn-ghost ap-btn-sm" onclick="apNav('ticket-history', document.getElementById('ap-nav-ticket-history'))">Open Closed History</button>
            `}
            <button type="button" class="ap-btn ap-btn-ghost ap-btn-sm" onclick="apTicketsPage(_activeTicketId)">↻ Refresh</button>
          </div>
        </div>

        <div style="display:grid; grid-template-columns:minmax(260px, 320px) 1fr; gap:16px; align-items:start;" id="ap-tickets-layout">
          <div class="ap-card" style="padding:0; overflow:hidden;">
            <div style="padding:12px 16px; border-bottom:1px solid var(--ap-border); font-size:12.5px; font-weight:800; color:#fff; display:flex; align-items:center; justify-content:space-between;">
              <span>Open Tickets (${activeTickets.length})</span>
            </div>
            <div id="ap-ticket-list" style="max-height:600px; overflow-y:auto;">
              ${activeTickets.length === 0 ? `
                <div style="padding:36px 20px; text-align:center; color:var(--ap-muted); font-size:13px;">
                  No active tickets right now.${!isOwner ? '<br/>Go to <strong>Plans</strong> or click <strong>+ Buy Plan Ticket</strong> above.' : ''}
                </div>
              ` : activeTickets.map(t => `
                <div class="ap-ticket-row" data-tid="${t.id}" onclick="apOpenTicketChat(${t.id})"
                     style="padding:13px 15px; border-bottom:1px solid rgba(255,255,255,0.06); cursor:pointer; transition:background 0.15s; background:${Number(_activeTicketId) === Number(t.id) ? 'rgba(239,35,60,0.16)' : 'transparent'};">
                  <div style="display:flex; align-items:center; justify-content:space-between; gap:6px; margin-bottom:4px;">
                    <div style="display:flex; align-items:center; gap:6px;">
                      <span class="ap-mono" style="font-size:12.5px; font-weight:800; color:#ff4d6d;">${apEsc(t.ticket_number)}</span>
                      ${typeBadge(t.ticket_type)}
                    </div>
                    <div style="display:flex; align-items:center; gap:6px;">
                      ${statusBadge(t.status)}
                      ${isOwner ? `<button type="button" title="Close ticket & move to History" onclick="event.stopPropagation(); apSetTicketStatus(${t.id}, 'closed')" style="background:rgba(239,35,60,0.2); border:1px solid rgba(239,35,60,0.55); color:#fecdd3; border-radius:6px; padding:2px 7px; font-size:10.5px; font-weight:800; cursor:pointer;">✕ Close</button>` : ''}
                    </div>
                  </div>
                  <div style="font-size:13px; font-weight:700; color:#fff; margin-bottom:3px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">
                    ${apEsc(t.subject)}
                  </div>
                  <div style="display:flex; align-items:center; justify-content:space-between; font-size:11.5px; color:var(--ap-muted);">
                    <span>${isOwner ? 'Buyer: <strong style="color:#f8fafc;">' + apEsc(t.username) + '</strong>' : (t.requested_plan ? apEsc(t.requested_plan) + ' · ' + (t.requested_days <= 0 ? 'Lifetime' : t.requested_days + 'd') : 'Support')}</span>
                    <span>${t.message_count || 1} msg</span>
                  </div>
                </div>
              `).join('')}
            </div>
          </div>

          <div class="ap-card" id="ap-ticket-chat-panel" style="padding:0; min-height:560px; display:flex; flex-direction:column; overflow:hidden;">
            <div style="padding:60px 24px; text-align:center; color:var(--ap-muted); margin:auto;">
              <div style="font-size:15px; font-weight:700; color:#fff; margin-bottom:6px;">Select a Ticket to Open Live Chat</div>
              <div style="font-size:13px;">Click any Ticket # from the sidebar or left list.</div>
            </div>
          </div>
        </div>
      </div>
    `;

    const targetId = openTicketId || (activeTickets.some(x => Number(x.id) === Number(_activeTicketId)) ? _activeTicketId : (activeTickets[0] && activeTickets[0].id));
    if (targetId && activeTickets.some(x => Number(x.id) === Number(targetId))) {
      await window.apOpenTicketChat(targetId);
    } else {
      _activeTicketId = null;
    }
  };

  window.apTicketHistoryPage = async function (openTicketId) {
    stopTicketPoll();
    cleanupRecorder();
    _pendingAttachment = null;
    const content = document.getElementById('ap-content');
    if (!content) return;

    const isOwner = _isOwner();
    if (!isOwner) {
      content.innerHTML = `<div class="ap-card" style="padding:36px;text-align:center;max-width:520px;margin:24px auto;"><h3 style="color:#ff4d6d;margin-bottom:8px;">Owner Only</h3><p style="color:var(--ap-muted);font-size:13.5px;">Closed ticket history is strictly private to the Owner.</p></div>`;
      return;
    }

    const ticketsRes = await apFetch('/tickets');
    if (ticketsRes && ticketsRes.success) {
      _cachedTickets = ticketsRes.data || [];
    }
    window.apRenderSidebarTickets(_cachedTickets);

    const closedTickets = _cachedTickets.filter(t => (t.status || '').toLowerCase() === 'closed');

    content.innerHTML = `
      <div class="app-ws-container">
        <div class="ap-section-hdr" style="margin-bottom:16px;">
          <div>
            <h2 style="font-size:21px; font-weight:800; color:var(--ap-text);">Closed Ticket History (${closedTickets.length})</h2>
            <p style="font-size:13px; color:var(--ap-muted); margin-top:2px;">Owner-only archive of all closed tickets &amp; chat transcripts. Buyers cannot view or clear history.</p>
          </div>
          <div style="display:flex; gap:10px; flex-wrap:wrap;">
            ${closedTickets.length > 0 ? `
              <button type="button" class="ap-btn ap-btn-danger ap-btn-sm" onclick="apClearTicketHistory()">Clear All History (${closedTickets.length})</button>
            ` : ''}
            <button type="button" class="ap-btn ap-btn-ghost ap-btn-sm" onclick="apTicketHistoryPage(_activeTicketId)">↻ Refresh</button>
          </div>
        </div>

        <div style="display:grid; grid-template-columns:minmax(280px, 350px) 1fr; gap:16px; align-items:start;">
          <div class="ap-card" style="padding:0; overflow:hidden;">
            ${closedTickets.length > 0 ? `
              <div style="padding:10px 14px; border-bottom:1px solid rgba(239,35,60,0.25); background:rgba(239,35,60,0.08); display:flex; align-items:center; justify-content:space-between; gap:8px; flex-wrap:wrap;">
                <label style="display:inline-flex; align-items:center; gap:6px; font-size:11.5px; color:#f8fafc; cursor:pointer; font-weight:600;">
                  <input type="checkbox" id="ap-hist-select-all" onchange="apToggleAllHistCheckboxes(this.checked)" style="accent-color:#ef233c; width:14px; height:14px;"/>
                  Select All
                </label>
                <div style="display:flex; gap:6px;">
                  <button type="button" id="ap-btn-clear-selected-hist" class="ap-btn ap-btn-ghost ap-btn-sm" style="padding:4px 9px; font-size:11px; color:#fca5a5; border-color:rgba(239,35,60,0.4);" onclick="apClearSelectedHistory()">
                    Clear Selected (0)
                  </button>
                  <button type="button" class="ap-btn ap-btn-danger ap-btn-sm" style="padding:4px 9px; font-size:11px;" onclick="apClearTicketHistory()">
                    Clear All
                  </button>
                </div>
              </div>
            ` : ''}
            <div id="ap-ticket-list" style="max-height:600px; overflow-y:auto;">
              ${closedTickets.length === 0 ? `
                <div style="padding:40px 20px; text-align:center; color:var(--ap-muted); font-size:13px;">
                  No closed tickets in history yet.<br/>When you close a ticket, its transcript appears here.
                </div>
              ` : closedTickets.map(t => `
                <div class="ap-ticket-row" data-tid="${t.id}" onclick="apOpenTicketChat(${t.id})"
                     style="padding:13px 15px; border-bottom:1px solid rgba(255,255,255,0.06); cursor:pointer; transition:background 0.15s; background:${Number(_activeTicketId) === Number(t.id) ? 'rgba(239,35,60,0.16)' : 'transparent'};">
                  <div style="display:flex; align-items:center; justify-content:space-between; gap:6px; margin-bottom:4px;">
                    <div style="display:flex; align-items:center; gap:6px;">
                      <input type="checkbox" class="ap-hist-cb" value="${t.id}" onclick="event.stopPropagation(); apUpdateHistSelCount();" style="accent-color:#ef233c; width:14px; height:14px; cursor:pointer;"/>
                      <span class="ap-mono" style="font-size:12.5px; font-weight:800; color:#ff4d6d;">${apEsc(t.ticket_number)}</span>
                      ${typeBadge(t.ticket_type)}
                    </div>
                    <div style="display:flex; align-items:center; gap:6px;">
                      ${statusBadge(t.status)}
                      <button type="button" title="Clear this ticket from history"
                              onclick="event.stopPropagation(); apDeleteTicket(${t.id}, '${apAttr(t.ticket_number)}')"
                              style="background:rgba(239,35,60,0.16); border:1px solid rgba(239,35,60,0.4); color:#fca5a5; border-radius:6px; padding:2px 7px; font-size:11px; font-weight:700; cursor:pointer;">Clear</button>
                    </div>
                  </div>
                  <div style="font-size:13px; font-weight:700; color:#fff; margin-bottom:3px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">
                    ${apEsc(t.subject)}
                  </div>
                  <div style="display:flex; align-items:center; justify-content:space-between; font-size:11.5px; color:var(--ap-muted);">
                    <span>Buyer: <strong style="color:#f8fafc;">${apEsc(t.username)}</strong></span>
                    <span>${t.message_count || 1} msg</span>
                  </div>
                </div>
              `).join('')}
            </div>
          </div>

          <div class="ap-card" id="ap-ticket-chat-panel" style="padding:0; min-height:560px; display:flex; flex-direction:column; overflow:hidden;">
            <div style="padding:60px 24px; text-align:center; color:var(--ap-muted); margin:auto;">
              <div style="font-size:15px; font-weight:700; color:#fff; margin-bottom:6px;">Select a Closed Ticket to View Transcript</div>
              <div style="font-size:13px;">Full chat logs, QR screenshots, and voice notes are preserved until you clear them.</div>
            </div>
          </div>
        </div>
      </div>
    `;

    const targetId = openTicketId || (closedTickets.some(x => Number(x.id) === Number(_activeTicketId)) ? _activeTicketId : (closedTickets[0] && closedTickets[0].id));
    if (targetId && closedTickets.some(x => Number(x.id) === Number(targetId))) {
      await window.apOpenTicketChat(targetId);
    } else {
      _activeTicketId = null;
    }
  };

  window.apOpenImageLightbox = function (src, title) {
    let lb = document.getElementById('ap-img-lightbox');
    if (lb) lb.remove();
    lb = document.createElement('div');
    lb.id = 'ap-img-lightbox';
    lb.style.cssText = 'position:fixed;inset:0;z-index:10050;background:rgba(4,4,8,0.88);backdrop-filter:blur(10px);display:flex;flex-direction:column;align-items:center;justify-content:center;padding:24px;cursor:zoom-out;';
    lb.onclick = () => lb.remove();
    lb.innerHTML = `
      <div style="max-width:92vw;max-height:84vh;display:flex;flex-direction:column;align-items:center;gap:12px;" onclick="event.stopPropagation()">
        <img src="${src}" alt="${apAttr(title || 'Attachment')}" style="max-width:90vw;max-height:78vh;border-radius:12px;border:1px solid rgba(255,255,255,0.2);box-shadow:0 20px 60px rgba(0,0,0,0.8);"/>
        <div style="display:flex;gap:10px;align-items:center;">
          <a href="${src}" download="${apAttr(title || 'attachment.png')}" class="ap-btn ap-btn-primary ap-btn-sm" style="text-decoration:none;">Download Image</a>
          <button type="button" class="ap-btn ap-btn-ghost ap-btn-sm" onclick="document.getElementById('ap-img-lightbox')?.remove()">Close</button>
        </div>
      </div>
    `;
    document.body.appendChild(lb);
  };

  function renderAttachmentHtml(m) {
    const data = m.attachment_data || '';
    if (!data) return '';
    const atype = (m.attachment_type || '').toLowerCase();
    const aname = m.attachment_name || 'attachment';
    const mt = m.message ? '8px' : '0';
    if (atype === 'image' || data.startsWith('data:image/')) {
      return `<div style="margin-top:${mt};white-space:normal;"><img src="${data}" alt="${apAttr(aname)}" onclick="apOpenImageLightbox(this.src, '${apAttr(aname)}')" style="max-width:280px;max-height:260px;border-radius:10px;display:block;cursor:zoom-in;border:1px solid rgba(255,255,255,0.16);"/><div style="font-size:10.5px;color:var(--ap-muted);margin-top:4px;">${apEsc(aname)} · click to zoom</div></div>`;
    }
    if (atype === 'audio' || data.startsWith('data:audio/')) {
      const playUrl = _audioDataUrlToBlobUrl(data);
      const durLbl = _parseVoiceDurationLabel(aname);
      return `<div style="margin-top:${mt};min-width:240px;white-space:normal;"><div style="font-size:11px;color:#fecdd3;font-weight:700;margin-bottom:6px;display:flex;align-items:center;justify-content:space-between;gap:6px;"><span>🎤 Voice Note${durLbl ? ' · ' + apEsc(durLbl) : ''}</span></div><audio controls preload="auto" src="${playUrl}" style="width:100%;max-width:280px;height:38px;display:block;border-radius:8px;"></audio></div>`;
    }
    return `<div style="margin-top:${mt};white-space:normal;"><a href="${data}" download="${apAttr(aname)}" style="display:inline-flex;align-items:center;gap:7px;padding:7px 11px;border-radius:8px;background:rgba(255,255,255,0.08);border:1px solid rgba(255,255,255,0.18);color:#f8fafc;font-size:12px;font-weight:600;text-decoration:none;"><span>📎</span><span>${apEsc(aname)}</span></a></div>`;
  }

  function renderPendingPreview() {
    const bar = document.getElementById('ap-ticket-pending-bar');
    if (!bar) return;
    if (!_pendingAttachment) {
      bar.style.display = 'none';
      bar.innerHTML = '';
      return;
    }
    bar.style.display = 'flex';
    const att = _pendingAttachment;
    let body = '';
    if (att.type === 'image') {
      body = `<img src="${att.data}" style="width:44px;height:44px;object-fit:cover;border-radius:7px;border:1px solid rgba(255,255,255,0.18);"/>
              <div style="font-size:12px;color:#f8fafc;"><strong>${apEsc(att.name)}</strong><div style="font-size:11px;color:var(--ap-muted);">Image ready to send (QR / Screenshot)</div></div>`;
    } else if (att.type === 'audio') {
      const playUrl = _audioDataUrlToBlobUrl(att.data);
      const durLbl = _parseVoiceDurationLabel(att.name);
      body = `<audio controls preload="auto" src="${playUrl}" style="height:36px;max-width:250px;"></audio>
              <div style="font-size:11.5px;color:#fecdd3;font-weight:600;">Voice note ready${durLbl ? ' (' + apEsc(durLbl) + ')' : ''}</div>`;
    } else {
      body = `<div style="font-size:12.5px;color:#f8fafc;">📎 <strong>${apEsc(att.name)}</strong></div>`;
    }
    bar.innerHTML = `
      <div style="display:flex;align-items:center;gap:10px;flex:1;min-width:0;">${body}</div>
      <button type="button" class="ap-btn ap-btn-ghost ap-btn-sm" onclick="apClearTicketAttachment()" title="Remove attachment">✕ Remove</button>
    `;
  }

  window.apClearTicketAttachment = function () {
    _pendingAttachment = null;
    const f = document.getElementById('ap-ticket-file-input');
    if (f) f.value = '';
    renderPendingPreview();
  };

  function compressImageToDataUrl(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onerror = () => reject(new Error('Failed to read image'));
      reader.onload = () => {
        const rawUrl = reader.result;
        if (file.size <= 450 * 1024) {
          resolve(rawUrl);
          return;
        }
        const img = new Image();
        img.onerror = () => resolve(rawUrl);
        img.onload = () => {
          const maxDim = 1280;
          let w = img.width;
          let h = img.height;
          if (w > maxDim || h > maxDim) {
            const ratio = Math.min(maxDim / w, maxDim / h);
            w = Math.round(w * ratio);
            h = Math.round(h * ratio);
          }
          const canvas = document.createElement('canvas');
          canvas.width = w;
          canvas.height = h;
          const ctx = canvas.getContext('2d');
          ctx.drawImage(img, 0, 0, w, h);
          resolve(canvas.toDataURL('image/jpeg', 0.82));
        };
        img.src = rawUrl;
      };
      reader.readAsDataURL(file);
    });
  }

  window.apTriggerTicketFile = function () {
    const f = document.getElementById('ap-ticket-file-input');
    if (f) f.click();
  };

  window.apHandleTicketFileChange = async function (inputEl) {
    const file = inputEl && inputEl.files && inputEl.files[0];
    if (!file) return;
    if (file.size > 6 * 1024 * 1024) {
      apToast('File too large. Keep uploads under 2.5 MB (images auto-compress).', 'error');
      inputEl.value = '';
      return;
    }
    try {
      let dataUrl = '';
      let attType = 'file';
      if (file.type && file.type.startsWith('image/')) {
        attType = 'image';
        dataUrl = await compressImageToDataUrl(file);
      } else if (file.type && file.type.startsWith('audio/')) {
        attType = 'audio';
        dataUrl = await new Promise((res, rej) => {
          const r = new FileReader();
          r.onload = () => res(r.result);
          r.onerror = () => rej(new Error('Read failed'));
          r.readAsDataURL(file);
        });
      } else {
        if (file.size > 2.5 * 1024 * 1024) {
          apToast('Non-image files must be under 2.5 MB.', 'error');
          inputEl.value = '';
          return;
        }
        dataUrl = await new Promise((res, rej) => {
          const r = new FileReader();
          r.onload = () => res(r.result);
          r.onerror = () => rej(new Error('Read failed'));
          r.readAsDataURL(file);
        });
      }
      if (dataUrl.length > 3_700_000) {
        apToast('File still exceeds 2.5 MB limit after compression.', 'error');
        inputEl.value = '';
        return;
      }
      _pendingAttachment = { type: attType, name: file.name, data: dataUrl };
      renderPendingPreview();
    } catch (err) {
      apToast(err.message || 'Could not attach file', 'error');
    }
  };

  window.apToggleVoiceNote = async function () {
    const btn = document.getElementById('ap-ticket-voice-btn');
    const recBadge = document.getElementById('ap-ticket-rec-indicator');

    function _finishWavRecording() {
      const chunks = _recPcmChunks.slice();
      const sRate = _recSampleRate || 44100;
      cleanupRecorder();
      if (btn) {
        btn.style.background = '';
        btn.style.borderColor = '';
        btn.title = 'Record Voice Note (optional)';
      }
      if (recBadge) recBadge.style.display = 'none';
      if (!chunks.length) {
        apToast('No audio captured. Check microphone permissions.', 'error');
        return;
      }
      const { blob, durationSec } = _encodeMonoWav(chunks, sRate, 16000);
      if (blob.size < 1200) {
        apToast('Voice note too short — hold/record for at least 1 second.', 'info');
        return;
      }
      if (blob.size > 2.4 * 1024 * 1024) {
        apToast('Voice note too long (max ~60 seconds).', 'error');
        return;
      }
      const mm = Math.floor(durationSec / 60);
      const ss = String(durationSec % 60).padStart(2, '0');
      const reader = new FileReader();
      reader.onload = () => {
        _pendingAttachment = {
          type: 'audio',
          name: `voice-note-${mm}m${ss}s-${Date.now()}.wav`,
          data: reader.result,
        };
        renderPendingPreview();
      };
      reader.readAsDataURL(blob);
    }

    if (_isRecording) {
      _finishWavRecording();
      return;
    }

    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      apToast('Voice recording is not supported in this browser. You can attach audio files via + button.', 'error');
      return;
    }

    try {
      _recStream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 },
      });
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      _recAudioCtx = new AudioCtx();
      if (_recAudioCtx.state === 'suspended') {
        await _recAudioCtx.resume();
      }
      _recSampleRate = _recAudioCtx.sampleRate || 44100;
      _recPcmChunks = [];
      _recSeconds = 0;
      _isRecording = true;

      _recSource = _recAudioCtx.createMediaStreamSource(_recStream);
      _recProcessor = _recAudioCtx.createScriptProcessor(4096, 1, 1);
      _recProcessor.onaudioprocess = (ev) => {
        if (!_isRecording) return;
        const ch = ev.inputBuffer.getChannelData(0);
        _recPcmChunks.push(new Float32Array(ch));
      };
      // Connect through zero-gain node so audio graph pulls samples without echoing speaker output
      const muteGain = _recAudioCtx.createGain();
      muteGain.gain.value = 0;
      _recSource.connect(_recProcessor);
      _recProcessor.connect(muteGain);
      muteGain.connect(_recAudioCtx.destination);

      if (btn) {
        btn.style.background = 'rgba(239,35,60,0.35)';
        btn.style.borderColor = '#ff4d6d';
        btn.title = 'Click to Stop Recording';
      }
      if (recBadge) {
        recBadge.style.display = 'inline-flex';
        recBadge.textContent = '● REC 0:00 (click 🎤 to stop)';
      }
      _recTimer = setInterval(() => {
        _recSeconds += 1;
        if (recBadge) recBadge.textContent = `● REC ${fmtRecTime(_recSeconds)} (click 🎤 to stop)`;
        if (_recSeconds >= 60 && _isRecording) {
          _finishWavRecording();
        }
      }, 1000);
    } catch (err) {
      cleanupRecorder();
      apToast('Microphone permission denied or unavailable. You can send text/images normally.', 'error');
    }
  };

  window.apOpenTicketChat = async function (ticketId, silent) {
    _activeTicketId = ticketId;
    document.querySelectorAll('.ap-ticket-row').forEach(el => {
      el.style.background = Number(el.getAttribute('data-tid')) === Number(ticketId)
        ? 'rgba(239,35,60,0.16)'
        : 'transparent';
    });

    const panel = document.getElementById('ap-ticket-chat-panel');
    if (!panel) return;
    if (silent) {
      // Never interrupt a playing voice note during background poll
      const playingAudio = Array.from(panel.querySelectorAll('audio')).some(a => !a.paused && !a.ended);
      if (playingAudio) return;
    } else {
      _lastTicketRenderSig = '';
      cleanupRecorder();
      _pendingAttachment = null;
      panel.innerHTML = `<div class="ap-loading"><div class="ap-spinner"></div></div>`;
    }

    const res = await apFetch(`/tickets/${ticketId}`);
    if (!res || !res.success || !res.data) {
      if (!silent) panel.innerHTML = `<div style="padding:30px;text-align:center;color:#ff4d6d;">Failed to load ticket.</div>`;
      return;
    }

    const t = res.data;
    const isOwner = _isOwner();
    const msgs = t.messages || [];
    const newSig = `${t.id}:${t.status}:${msgs.length}:${msgs.length ? (msgs[msgs.length - 1].id || 0) : 0}`;
    if (silent && newSig === _lastTicketRenderSig) {
      return;
    }
    _lastTicketRenderSig = newSig;

    const existingInput = document.getElementById('ap-ticket-msg-input');
    const preservedDraft = silent && existingInput ? existingInput.value : '';

    panel.innerHTML = `
      <!-- Ticket Chat Header -->
      <div style="padding:16px 20px; border-bottom:1px solid var(--ap-border); background:rgba(255,255,255,0.03); display:flex; align-items:center; justify-content:space-between; gap:12px; flex-wrap:wrap;">
        <div>
          <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
            <span class="ap-mono" style="font-size:13.5px; font-weight:800; color:#ff4d6d;">${apEsc(t.ticket_number)}</span>
            ${typeBadge(t.ticket_type)}
            ${statusBadge(t.status)}
            ${t.requested_plan ? `<span class="ap-badge ap-badge-red">${apEsc(t.requested_plan)} · ${t.requested_days <= 0 ? 'Lifetime' : t.requested_days + ' Days'}</span>` : ''}
          </div>
          <div style="font-size:15px; font-weight:800; color:#fff; margin-top:4px;">${apEsc(t.subject)}</div>
          <div style="font-size:11.5px; color:var(--ap-muted); margin-top:3px;">
            User: <strong style="color:#f8fafc;">${apEsc(t.username)}</strong>
            ${t.payment_method ? ` · Method: <strong style="color:#cbd5e1;">${apEsc(t.payment_method)}</strong>` : ''}
            ${t.payment_reference ? ` · Ref/UTR: <code style="color:#4ade80;">${apEsc(t.payment_reference)}</code>` : ''}
          </div>
        </div>
        <div style="display:flex; gap:8px; flex-wrap:wrap; align-items:center;">
          ${isOwner ? `
            ${t.status !== 'closed' ? `
              <button type="button" class="ap-btn ap-btn-primary ap-btn-sm" style="background:rgba(239,35,60,0.22); border:1px solid rgba(239,35,60,0.65); color:#fecdd3;" onclick="apSetTicketStatus(${t.id}, 'closed')">✕ Close Ticket</button>
            ` : `
              <button type="button" class="ap-btn ap-btn-ghost ap-btn-sm" onclick="apSetTicketStatus(${t.id}, 'open')">Reopen Ticket</button>
            `}
            <button type="button" class="ap-btn ap-btn-danger ap-btn-sm" onclick="apDeleteTicket(${t.id}, '${apAttr(t.ticket_number)}')">Delete Ticket</button>
          ` : `
            <span style="font-size:11px; color:var(--ap-muted); padding:4px 9px; border-radius:6px; background:rgba(255,255,255,0.04); border:1px solid rgba(255,255,255,0.08);">
              Only Owner can close tickets
            </span>
          `}
        </div>
      </div>

      ${isOwner ? `
        <!-- Owner 1-Click Plan Approval & Activation Bar -->
        <div style="padding:12px 18px; border-bottom:1px solid rgba(239,35,60,0.28); background:rgba(239,35,60,0.08); display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
          <span style="font-size:11.5px; font-weight:800; color:#ff6b81; text-transform:uppercase; letter-spacing:0.6px;">Owner Activate:</span>
          <select id="ap-approve-plan" class="ap-select" onchange="const cb=document.getElementById('ap-approve-seller-api'); if(cb) cb.checked=(this.value==='Seller');" style="width:auto; min-width:155px; padding:6px 32px 6px 10px; font-size:12px;">
            <option value="Developer" ${(t.requested_plan === 'Developer' || t.requested_plan === 'Premium') ? 'selected' : ''}>Developer Plan (Unlimited Apps/Users/Keys)</option>
            <option value="Seller" ${t.requested_plan === 'Seller' ? 'selected' : ''}>Seller Plan (Unlimited + Seller API + Bot + Webhooks)</option>
            <option value="Free" ${t.requested_plan === 'Free' ? 'selected' : ''}>Free Trial (1 App / 10 Users)</option>
          </select>
          <input id="ap-approve-days" type="number" class="ap-input" value="${t.requested_days || 30}" min="0" placeholder="Days (0=Life)" title="Plan Days (0 = Lifetime)" style="width:92px; padding:6px 10px; font-size:12px;"/>
          <label style="display:inline-flex; align-items:center; gap:6px; font-size:12px; color:#f8fafc; cursor:pointer;">
            <input type="checkbox" id="ap-approve-seller-api" ${t.requested_plan === 'Seller' ? 'checked' : ''} style="accent-color:#ef233c; width:14px; height:14px;"/>
            Seller API
          </label>
          <input id="ap-approve-seller-days" type="number" class="ap-input" value="${t.requested_days || 30}" min="0" placeholder="API Days" title="Seller API Days (0 = Lifetime)" style="width:88px; padding:6px 10px; font-size:12px;"/>
          <button type="button" class="ap-btn ap-btn-primary ap-btn-sm" onclick="apApproveTicketPlan(${t.id})">
            ✓ Approve &amp; Activate
          </button>
        </div>
      ` : ''}

      <!-- Chat Messages -->
      <div id="ap-ticket-messages" style="flex:1; padding:18px 20px; max-height:390px; min-height:280px; overflow-y:auto; display:flex; flex-direction:column; gap:12px;">
        ${msgs.map(m => {
          if (m.sender_role === 'system') {
            return `
              <div style="align-self:center; max-width:90%; padding:8px 14px; border-radius:999px; background:rgba(34,197,94,0.14); border:1px solid rgba(34,197,94,0.35); color:#86efac; font-size:12px; font-weight:600; text-align:center;">
                ${apEsc(m.message)}
              </div>
            `;
          }
          const isOwnerMsg = isOwnerRole(m.sender_role);
          const isMe = (isOwner && isOwnerMsg) || (!isOwner && !isOwnerMsg);
          const attHtml = renderAttachmentHtml(m);
          return `
            <div style="align-self:${isMe ? 'flex-end' : 'flex-start'}; max-width:80%;">
              <div style="font-size:11px; color:var(--ap-muted); margin-bottom:4px; text-align:${isMe ? 'right' : 'left'};">
                <strong style="color:${isOwnerMsg ? '#ff4d6d' : '#f8fafc'};">${apEsc(m.sender_username)}</strong>
                ${isOwnerMsg ? '<span style="background:rgba(239,35,60,0.22);color:#ff6b81;padding:1px 6px;border-radius:4px;font-size:9.5px;font-weight:800;margin-left:5px;">OWNER</span>' : ''}
                <span style="margin-left:6px;opacity:0.7;">${apEsc(m.created_at || '')}</span>
              </div>
              <div style="padding:10px 14px; border-radius:14px; font-size:13px; line-height:1.5; word-break:break-word;
                          background:${isMe ? 'linear-gradient(135deg, rgba(239,35,60,0.28), rgba(185,16,44,0.24))' : 'rgba(255,255,255,0.06)'};
                          border:1px solid ${isMe ? 'rgba(255,100,120,0.35)' : 'rgba(255,255,255,0.12)'};
                          color:#f8fafc;">${m.message ? `<div style="white-space:pre-wrap;">${apEsc(m.message)}</div>` : ''}${attHtml}</div>
            </div>
          `;
        }).join('')}
      </div>

      <!-- Pending Attachment Preview Bar -->
      <div id="ap-ticket-pending-bar" style="display:none; padding:10px 16px; border-top:1px solid rgba(239,35,60,0.25); background:rgba(239,35,60,0.08); align-items:center; justify-content:space-between; gap:12px;"></div>

      <!-- Composer -->
      ${t.status === 'closed' && !isOwner ? `
        <div style="padding:14px 18px; border-top:1px solid var(--ap-border); text-align:center; color:var(--ap-muted); font-size:12.5px;">
          This ticket was closed by the Owner. The full transcript above is saved in your Ticket History.
        </div>
      ` : `
        <form onsubmit="apSendTicketMsg(event, ${t.id})" style="padding:12px 16px; border-top:1px solid var(--ap-border); display:flex; gap:8px; align-items:center; background:rgba(255,255,255,0.02); flex-wrap:wrap;">
          <input type="file" id="ap-ticket-file-input" accept="image/*,audio/*,.pdf,.txt,.zip,.json,.csv" style="display:none;" onchange="apHandleTicketFileChange(this)"/>
          <button type="button" class="ap-btn ap-btn-ghost" onclick="apTriggerTicketFile()" title="Attach QR Code, Payment Screenshot, or File"
                  style="width:38px; height:38px; padding:0; justify-content:center; font-size:20px; font-weight:700; border-radius:10px; flex-shrink:0;">+</button>
          <button type="button" id="ap-ticket-voice-btn" class="ap-btn ap-btn-ghost" onclick="apToggleVoiceNote()" title="Record Optional Voice Note"
                  style="width:38px; height:38px; padding:0; justify-content:center; font-size:16px; border-radius:10px; flex-shrink:0;">🎤</button>
          <span id="ap-ticket-rec-indicator" style="display:none; font-size:11.5px; font-weight:700; color:#ff6b81; background:rgba(239,35,60,0.18); padding:5px 10px; border-radius:999px;">● REC 0:00</span>
          <input id="ap-ticket-msg-input" type="text" class="ap-input" placeholder="Message, payment details, or send QR/screenshot/voice note..." value="${apAttr(preservedDraft)}" autocomplete="off" style="flex:1; min-width:160px;"/>
          <button type="submit" class="ap-btn ap-btn-primary">Send</button>
        </form>
      `}
    `;

    renderPendingPreview();

    const msgBox = document.getElementById('ap-ticket-messages');
    if (msgBox) msgBox.scrollTop = msgBox.scrollHeight;

    // Live 5s auto-poll while staying on tickets page (pauses during typing, recording, or pending attachment)
    stopTicketPoll();
    _ticketPollTimer = setInterval(() => {
      if (window.apCurrentPage !== 'tickets' || !_activeTicketId) {
        stopTicketPoll();
        return;
      }
      if (_isRecording || _pendingAttachment) return;
      const inp = document.getElementById('ap-ticket-msg-input');
      if (inp && document.activeElement === inp && inp.value.trim()) return;
      window.apOpenTicketChat(_activeTicketId, true);
    }, 5000);
  };

  window.apSendTicketMsg = async function (e, ticketId) {
    e.preventDefault();
    if (_isRecording) {
      apToast('Stop recording voice note first before sending.', 'info');
      return;
    }
    const inp = document.getElementById('ap-ticket-msg-input');
    const text = (inp && inp.value || '').trim();
    const att = _pendingAttachment;
    if (!text && !att) return;

    if (inp) inp.value = '';
    const payload = { message: text };
    if (att) {
      payload.attachment_type = att.type;
      payload.attachment_name = att.name;
      payload.attachment_data = att.data;
    }
    _pendingAttachment = null;
    renderPendingPreview();

    const res = await apFetch(`/tickets/${ticketId}/messages`, 'POST', payload);
    if (res && res.success) {
      await window.apOpenTicketChat(ticketId, true);
    } else {
      apToast((res && res.message) || 'Failed to send message', 'error');
    }
  };

  window.apApproveTicketPlan = async function (ticketId) {
    const plan = document.getElementById('ap-approve-plan')?.value || 'Premium';
    const plan_days = parseInt(document.getElementById('ap-approve-days')?.value || '30', 10);
    const seller_api_enabled = Boolean(document.getElementById('ap-approve-seller-api')?.checked);
    const seller_api_days = parseInt(document.getElementById('ap-approve-seller-days')?.value || String(plan_days), 10);

    const res = await apFetch(`/tickets/${ticketId}/approve`, 'POST', {
      plan,
      plan_days,
      seller_api_enabled,
      seller_api_days,
    });
    if (res && res.success) {
      apToast(res.message || 'Plan activated!', 'success');
      await window.apTicketsPage(ticketId);
    } else {
      apToast((res && res.message) || 'Activation failed', 'error');
    }
  };

  window.apSetTicketStatus = async function (ticketId, status) {
    const res = await apFetch(`/tickets/${ticketId}/status`, 'POST', { status });
    if (res && res.success) {
      apToast(status === 'closed' ? 'Ticket closed & moved to History!' : `Ticket reopened!`, 'success');
      _activeTicketId = status === 'closed' ? null : ticketId;
      if (window.apCurrentPage === 'ticket-history') {
        await window.apTicketHistoryPage(null);
      } else {
        await window.apTicketsPage(status === 'closed' ? null : ticketId);
      }
    } else {
      apToast((res && res.message) || 'Failed to update status', 'error');
    }
  };

  window.apDeleteTicket = async function (ticketId, ticketNum) {
    const ok = await apConfirm({
      title: `Delete ${ticketNum || 'Ticket'}`,
      message: 'This will permanently delete the ticket and its entire chat history & attachments. Continue?',
      confirmText: 'Delete Permanently',
      cancelText: 'Cancel',
      type: 'danger',
    });
    if (!ok) return;
    const res = await apFetch(`/tickets/${ticketId}`, 'DELETE');
    if (res && res.success) {
      apToast('Ticket permanently deleted.', 'success');
      _activeTicketId = null;
      if (window.apCurrentPage === 'ticket-history') {
        await window.apTicketHistoryPage(null);
      } else {
        await window.apTicketsPage(null);
      }
    } else {
      apToast((res && res.message) || 'Delete failed', 'error');
    }
  };

  window.apUpdateHistSelCount = function () {
    const checked = document.querySelectorAll('.ap-hist-cb:checked').length;
    const all = document.querySelectorAll('.ap-hist-cb').length;
    const btn = document.getElementById('ap-btn-clear-selected-hist');
    if (btn) btn.textContent = `Clear Selected (${checked})`;
    const sa = document.getElementById('ap-hist-select-all');
    if (sa) sa.checked = all > 0 && checked === all;
  };

  window.apToggleAllHistCheckboxes = function (checked) {
    document.querySelectorAll('.ap-hist-cb').forEach(cb => { cb.checked = Boolean(checked); });
    window.apUpdateHistSelCount();
  };

  window.apClearSelectedHistory = async function () {
    const ids = Array.from(document.querySelectorAll('.ap-hist-cb:checked'))
      .map(cb => parseInt(cb.value, 10))
      .filter(n => !isNaN(n));
    if (!ids.length) {
      apToast('Tick at least one ticket from History to clear.', 'info');
      return;
    }
    const ok = await apConfirm({
      title: `Clear ${ids.length} Selected Ticket(s)`,
      message: `Permanently delete the ${ids.length} selected closed ticket(s) and their transcripts from history?`,
      confirmText: `Clear Selected (${ids.length})`,
      cancelText: 'Cancel',
      type: 'danger',
    });
    if (!ok) return;
    const res = await apFetch('/tickets/clear-history', 'POST', { ticket_ids: ids });
    if (res && res.success) {
      apToast(res.message || 'Selected ticket history cleared!', 'success');
      if (ids.includes(Number(_activeTicketId))) _activeTicketId = null;
      await window.apTicketHistoryPage(null);
    } else {
      apToast((res && res.message) || 'Failed to clear selected history', 'error');
    }
  };

  window.apClearTicketHistory = async function () {
    const ok = await apConfirm({
      title: 'Clear All Ticket History',
      message: 'Permanently delete ALL closed tickets and their transcripts from the database? Active open tickets will not be affected.',
      confirmText: 'Clear All Closed History',
      cancelText: 'Cancel',
      type: 'danger',
    });
    if (!ok) return;
    const res = await apFetch('/tickets/clear-history', 'POST', {});
    if (res && res.success) {
      apToast(res.message || 'Ticket history cleared!', 'success');
      _activeTicketId = null;
      await window.apTicketHistoryPage(null);
    } else {
      apToast((res && res.message) || 'Failed to clear history', 'error');
    }
  };

  window.apClearAllTicketsNow = async function () {
    const ok = await apConfirm({
      title: 'Clear ALL Tickets & History',
      message: 'Permanently delete ALL open, approved, and closed tickets + chat history from database and MongoDB?',
      confirmText: 'Delete ALL Tickets',
      cancelText: 'Cancel',
      type: 'danger',
    });
    if (!ok) return;
    const res = await apFetch('/tickets/clear-history', 'POST', { include_open: true });
    if (res && res.success) {
      apToast(res.message || 'All tickets cleared!', 'success');
      _activeTicketId = null;
      _cachedTickets = [];
      window.apRenderSidebarTickets([]);
      await window.apTicketsPage(null);
    } else {
      apToast((res && res.message) || 'Failed to clear tickets', 'error');
    }
  };

  window.apOpenCreateTicketModal = function (presetPlan) {
    const isOwner = AP_USER?.role === 'superadmin';
    if (!isOwner) {
      const existing = (_cachedTickets || []).find(t => (t.status || 'open').toLowerCase() !== 'closed');
      if (existing) {
        apToast(`Only 1 active ticket per user is allowed (${existing.ticket_number}). Opening your existing ticket.`, 'info');
        window.apCurrentPage = 'tickets';
        window.apOpenSidebarTicket(existing.id);
        return;
      }
    }
    let m = document.getElementById('ap-create-ticket-modal');
    if (m) m.remove();

    const isPurchase = Boolean(presetPlan);
    m = document.createElement('div');
    m.className = 'ap-modal-overlay';
    m.id = 'ap-create-ticket-modal';
    m.innerHTML = `
      <div class="ap-modal" style="max-width:490px;">
        <div class="ap-modal-hd">
          <h3>${isPurchase ? 'Buy / Upgrade Plan Ticket' : 'Open Free Support Ticket'}</h3>
          <button class="ap-modal-close" onclick="document.getElementById('ap-create-ticket-modal')?.remove()">×</button>
        </div>
        <form onsubmit="apSubmitCreateTicket(event)" class="ap-modal-body">
          <div class="ap-form-row">
            <div class="ap-field">
              <label>Ticket Category</label>
              <select id="ap-tk-type" class="ap-select" onchange="const pf=document.getElementById('ap-tk-purchase-fields'); if(pf) pf.style.display=(this.value==='purchase'?'block':'none');">
                <option value="purchase" ${isPurchase ? 'selected' : ''}>Buy Plan / Billing Ticket</option>
                <option value="support" ${!isPurchase ? 'selected' : ''}>Free Tier / General Support</option>
              </select>
            </div>
            <div class="ap-field">
              <label>Subject</label>
              <input id="ap-tk-subject" placeholder="${isPurchase ? 'e.g. Buy Premium 30 Days' : 'e.g. Need help with Free Tier setup'}"/>
            </div>
          </div>
          <div id="ap-tk-purchase-fields" style="display:${isPurchase ? 'block' : 'none'};">
            <div class="ap-form-row">
              <div class="ap-field">
                <label>Select Plan</label>
                <select id="ap-tk-plan" class="ap-select" onchange="apUpdateTicketPricePreview()">
                  <option value="Developer" ${(presetPlan === 'Developer' || presetPlan === 'Premium') ? 'selected' : ''}>Developer Plan — ₹150/30d · ₹1,000/1yr</option>
                  <option value="Seller" ${presetPlan === 'Seller' ? 'selected' : ''}>Seller Plan — ₹399/30d · ₹1,500/1yr</option>
                </select>
              </div>
              <div class="ap-field">
                <label>Duration</label>
                <select id="ap-tk-days" class="ap-select" onchange="apUpdateTicketPricePreview()">
                  <option value="30" selected>30 Days (1 Month)</option>
                  <option value="365">365 Days (1 Year)</option>
                </select>
              </div>
            </div>
            <div id="ap-tk-price-banner" style="margin:-4px 0 12px; padding:8px 12px; border-radius:8px; background:rgba(239,35,60,0.1); border:1px solid rgba(239,35,60,0.28); font-size:12.5px; color:#fecdd3; font-weight:700;"></div>
            <div class="ap-form-row">
              <div class="ap-field">
                <label>Payment Method</label>
                <select id="ap-tk-method" class="ap-select">
                  <option value="UPI / QR">UPI / QR Code</option>
                  <option value="Crypto (USDT/LTC)">Crypto (USDT / LTC)</option>
                  <option value="PayPal">PayPal</option>
                  <option value="Bank Transfer">Bank Transfer</option>
                </select>
              </div>
              <div class="ap-field">
                <label>UTR / Transaction ID (Optional)</label>
                <input id="ap-tk-ref" placeholder="Paste UTR or ask for QR in chat"/>
              </div>
            </div>
          </div>
          <div class="ap-field">
            <label>Message to Owner</label>
            <textarea id="ap-tk-msg" rows="3" placeholder="${isPurchase ? 'Request payment QR or write payment details (you can send screenshots & voice notes inside ticket chat)...' : 'Describe your question or issue...'}"></textarea>
          </div>
          <button type="submit" class="ap-btn ap-btn-primary" style="width:100%; justify-content:center; margin-top:6px;">
            Create Ticket &amp; Open Live Chat
          </button>
        </form>
      </div>
    `;
    document.body.appendChild(m);
    window.apUpdateTicketPricePreview();
  };

  window.apUpdateTicketPricePreview = function () {
    const plan = document.getElementById('ap-tk-plan')?.value || 'Developer';
    const days = parseInt(document.getElementById('ap-tk-days')?.value || '30', 10);
    const el = document.getElementById('ap-tk-price-banner');
    if (!el) return;
    if (plan === 'Seller') {
      const price = days >= 365 ? '₹1,500 (1 Year)' : '₹399 (30 Days)';
      el.textContent = `Seller Plan · ${price} — Unlimited Apps & Users + File Mgmt + Seller API + Discord & Telegram Bot + Webhooks`;
    } else {
      const price = days >= 365 ? '₹1,000 (1 Year)' : '₹150 (30 Days)';
      el.textContent = `Developer Plan · ${price} — 10 Apps · 10,000 Users/App + File Mgmt + Variables + Blacklists + Team (No Seller API / Bots / Webhooks)`;
    }
  };

  function renderComparisonRowsHtml() {
    const ok = '<span style="color:#22c55e;font-weight:800;">✓</span>';
    const no = '<span style="color:#f87171;font-weight:700;">—</span>';
    const sections = [
      {
        title: 'Core Authentication',
        rows: [
          ['Applications', '<strong>1</strong>', '<strong>10</strong>', '<strong style="color:#4ade80;">Unlimited</strong>'],
          ['Users per App', '<strong>10</strong>', '<strong>10,000</strong>', '<strong style="color:#4ade80;">Unlimited</strong>'],
          ['License Keys', '<strong>10</strong>', '<strong>Unlimited</strong>', '<strong style="color:#4ade80;">Unlimited</strong>'],
          ['All Authentication Methods (KeyAuth v1.3)', ok, ok, ok],
          ['Token System &amp; Hash Checks', ok, ok, ok],
          ['HWID Protection', ok, ok, ok],
        ],
      },
      {
        title: 'Management & Administration',
        rows: [
          ['App, User, License &amp; Session Management', ok, ok, ok],
          ['File Management (Loaders / DLLs / Raw Links)', no, ok, ok],
          ['Variables Management (App Vars API)', no, ok, ok],
        ],
      },
      {
        title: 'Security & Protection',
        rows: [
          ['Blacklists (IP / HWID / Username)', no, ok, ok],
          ['Whitelists (Bypass Rules)', no, ok, ok],
          ['Verified Gmail &amp; Google Sign-In', ok, ok, ok],
        ],
      },
      {
        title: 'Communication & Integration',
        rows: [
          ['Seller API Access (/api/v1 &amp; Automation)', no, no, ok],
          ['Webhooks &amp; Webhook Testing', no, no, ok],
          ['Discord Bot Management', no, no, ok],
          ['Telegram Bot Notifications', no, no, ok],
        ],
      },
      {
        title: 'Team, Tools & Support',
        rows: [
          ['Team Management (Normal Team Access)', no, ok, ok],
          ['Web Loader &amp; Seller Logs', no, no, ok],
          ['Premade SDK Examples (C++, C#, Python, Java, Lua)', ok, ok, ok],
          ['Support Level', 'Standard', 'Fast', '<strong style="color:#ff6b81;">Priority</strong>'],
        ],
      },
    ];
    return sections.map(sec => `
      <tr style="background:rgba(239,35,60,0.08);">
        <td colspan="4" style="font-size:11.5px;font-weight:800;color:#ff6b81;text-transform:uppercase;letter-spacing:0.6px;padding:9px 14px;">${sec.title}</td>
      </tr>
      ${sec.rows.map(r => `
        <tr>
          <td style="font-weight:600;color:#e2e8f0;">${r[0]}</td>
          <td style="text-align:center;">${r[1]}</td>
          <td style="text-align:center;">${r[2]}</td>
          <td style="text-align:center;">${r[3]}</td>
        </tr>
      `).join('')}
    `).join('');
  }

  function renderLockedCard(title, message, targetPlan) {
    return `
      <div class="ap-card" style="padding:38px 26px; text-align:center; border:1px solid rgba(239,35,60,0.42); max-width:640px; margin:24px auto;">
        <div style="font-size:19px; font-weight:800; color:#fff; margin-bottom:8px;">${apEsc(title)}</div>
        <p style="font-size:13.5px; color:var(--ap-muted); margin:0 auto 20px; max-width:500px; line-height:1.55;">${apEsc(message)}</p>
        <div style="display:flex; gap:10px; justify-content:center; flex-wrap:wrap;">
          <button type="button" class="ap-btn ap-btn-primary" onclick="apNav('plans', document.getElementById('ap-nav-plans'))">
            Buy ${apEsc(targetPlan || 'Developer')} Plan →
          </button>
          <button type="button" class="ap-btn ap-btn-ghost" onclick="apNav('tickets', document.getElementById('ap-nav-tickets')); setTimeout(()=>window.apOpenCreateTicketModal && apOpenCreateTicketModal('${apAttr(targetPlan || 'Developer')}'), 200);">
            Open Buy Ticket
          </button>
        </div>
      </div>
    `;
  }

  // ── Variables Management Page (Developer Plan & Seller Plan) ───────────────
  window.apVariablesPage = async function () {
    const c = document.getElementById('ap-content');
    if (!c) return;
    let vr = null, ar = null;
    try {
      [vr, ar] = await Promise.all([apFetch('/variables'), apFetch('/applications')]);
    } catch (e) {
      vr = { success: false, message: (e && e.message) || 'Network timeout loading Variables.' };
    }
    if (!vr || vr.success === false) {
      c.innerHTML = `<div class="ap-card" style="padding:24px;text-align:center;max-width:540px;margin:24px auto;"><div class="ap-card-title" style="color:var(--ap-red);margin-bottom:6px;">Variables Unavailable</div><div class="ap-card-sub" style="margin-bottom:14px;">${apEsc((vr && vr.message) || 'Failed to load variables.')}</div><button type="button" class="ap-btn ap-btn-primary" onclick="apClearApiCache(); apVariablesPage()">Retry</button></div>`;
      return;
    }
    if (vr.variables_locked) {
      c.innerHTML = renderLockedCard('Variables Management Locked', vr.message, 'Developer');
      return;
    }
    const vars = vr?.data || [];
    const apps = ar?.data || [];
    c.innerHTML = `
      <div class="app-ws-container">
        <div class="ap-card" style="margin-bottom:18px;">
          <div class="ap-card-hd">
            <div>
              <div class="ap-card-title">Variables Management</div>
              <div class="ap-card-sub">Store server-side variables fetched securely by your loader via KeyAuth v1.3 <code>type=var&amp;varid=NAME</code>.</div>
            </div>
          </div>
          <form onsubmit="apSubmitVariable(event)" class="ap-card-body" style="display:grid; grid-template-columns:repeat(auto-fit, minmax(180px, 1fr)); gap:12px; align-items:end;">
            <div class="ap-field" style="margin:0;">
              <label>Application</label>
              <select id="ap-var-app" class="ap-select">
                <option value="0">All Applications</option>
                ${apps.map(a => `<option value="${a.id}">${apEsc(a.name)}</option>`).join('')}
              </select>
            </div>
            <div class="ap-field" style="margin:0;">
              <label>Variable Name (varid)</label>
              <input id="ap-var-name" class="ap-input" placeholder="e.g. loader_version" required/>
            </div>
            <div class="ap-field" style="margin:0;">
              <label>Variable Value</label>
              <input id="ap-var-val" class="ap-input" placeholder="e.g. 2.4.1 or download URL" required/>
            </div>
            <button type="submit" class="ap-btn ap-btn-primary" style="height:40px; justify-content:center;">+ Save Variable</button>
          </form>
        </div>

        <div class="ap-card">
          <div style="overflow-x:auto;">
            <table class="ap-table">
              <thead><tr><th>Application</th><th>Name (varid)</th><th>Value</th><th>Updated</th><th style="text-align:right;">Action</th></tr></thead>
              <tbody>
                ${vars.length === 0 ? `<tr><td colspan="5" class="ap-empty">No variables created yet.</td></tr>` : vars.map(v => `
                  <tr>
                    <td style="color:#ff6b81;font-weight:700;">${apEsc(v.app_name || 'All Apps')}</td>
                    <td class="ap-mono" style="font-weight:700;color:#fff;">${apEsc(v.var_name)}</td>
                    <td class="ap-mono" style="max-width:260px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${apEsc(v.var_value)}</td>
                    <td style="font-size:11.5px;color:var(--ap-muted);">${apEsc(v.updated_at || v.created_at || '')}</td>
                    <td style="text-align:right;">
                      <button type="button" class="ap-btn ap-btn-danger ap-btn-sm" onclick="apDeleteVariable(${v.id})">Delete</button>
                    </td>
                  </tr>
                `).join('')}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    `;
  };

  window.apSubmitVariable = async function (e) {
    e.preventDefault();
    const res = await apFetch('/variables', 'POST', {
      application_id: parseInt(document.getElementById('ap-var-app')?.value || '0', 10),
      var_name: (document.getElementById('ap-var-name')?.value || '').trim(),
      var_value: document.getElementById('ap-var-val')?.value || '',
    });
    if (res && res.success) {
      apToast(res.message || 'Variable saved!', 'success');
      await window.apVariablesPage();
    } else {
      apToast((res && res.message) || 'Failed to save variable', 'error');
    }
  };

  window.apDeleteVariable = async function (id) {
    const res = await apFetch(`/variables/${id}`, 'DELETE');
    if (res && res.success) {
      apToast('Variable deleted', 'success');
      await window.apVariablesPage();
    } else {
      apToast((res && res.message) || 'Delete failed', 'error');
    }
  };

  // ── Blacklists & Whitelists Page (Developer Plan & Seller Plan) ────────────
  window.apSecurityRulesPage = async function () {
    const c = document.getElementById('ap-content');
    if (!c) return;
    let rr = null, ar = null;
    try {
      [rr, ar] = await Promise.all([apFetch('/security-rules'), apFetch('/applications')]);
    } catch (e) {
      rr = { success: false, message: (e && e.message) || 'Network timeout loading Security Rules.' };
    }
    if (!rr || rr.success === false) {
      c.innerHTML = `<div class="ap-card" style="padding:24px;text-align:center;max-width:540px;margin:24px auto;"><div class="ap-card-title" style="color:var(--ap-red);margin-bottom:6px;">Security Rules Unavailable</div><div class="ap-card-sub" style="margin-bottom:14px;">${apEsc((rr && rr.message) || 'Failed to load security rules.')}</div><button type="button" class="ap-btn ap-btn-primary" onclick="apClearApiCache(); apSecurityRulesPage()">Retry</button></div>`;
      return;
    }
    if (rr.rules_locked) {
      c.innerHTML = renderLockedCard('Blacklists & Whitelists Locked', rr.message, 'Developer');
      return;
    }
    const rules = rr?.data || [];
    const apps = ar?.data || [];
    c.innerHTML = `
      <div class="app-ws-container">
        <div class="ap-card" style="margin-bottom:18px;">
          <div class="ap-card-hd">
            <div>
              <div class="ap-card-title">Blacklists &amp; Whitelists</div>
              <div class="ap-card-sub">Block or whitelist specific HWIDs, IP addresses, or usernames in real time on KeyAuth v1.3 authentication.</div>
            </div>
          </div>
          <form onsubmit="apSubmitSecurityRule(event)" class="ap-card-body" style="display:grid; grid-template-columns:repeat(auto-fit, minmax(150px, 1fr)); gap:12px; align-items:end;">
            <div class="ap-field" style="margin:0;">
              <label>Mode</label>
              <select id="ap-rule-mode" class="ap-select">
                <option value="blacklist">Blacklist (Block)</option>
                <option value="whitelist">Whitelist (Allow)</option>
              </select>
            </div>
            <div class="ap-field" style="margin:0;">
              <label>Target Type</label>
              <select id="ap-rule-type" class="ap-select">
                <option value="hwid">HWID</option>
                <option value="ip">IP Address</option>
                <option value="username">Username</option>
              </select>
            </div>
            <div class="ap-field" style="margin:0;">
              <label>Application</label>
              <select id="ap-rule-app" class="ap-select">
                <option value="0">All Applications</option>
                ${apps.map(a => `<option value="${a.id}">${apEsc(a.name)}</option>`).join('')}
              </select>
            </div>
            <div class="ap-field" style="margin:0;">
              <label>Target Value</label>
              <input id="ap-rule-val" class="ap-input" placeholder="IP / HWID / Username" required/>
            </div>
            <div class="ap-field" style="margin:0;">
              <label>Reason (Optional)</label>
              <input id="ap-rule-reason" class="ap-input" placeholder="e.g. Cracker / Bypass"/>
            </div>
            <button type="submit" class="ap-btn ap-btn-primary" style="height:40px; justify-content:center;">+ Add Rule</button>
          </form>
        </div>

        <div class="ap-card">
          <div style="overflow-x:auto;">
            <table class="ap-table">
              <thead><tr><th>Mode</th><th>Type</th><th>Application</th><th>Value</th><th>Reason</th><th style="text-align:right;">Action</th></tr></thead>
              <tbody>
                ${rules.length === 0 ? `<tr><td colspan="6" class="ap-empty">No blacklist or whitelist rules yet.</td></tr>` : rules.map(r => `
                  <tr>
                    <td><span class="ap-badge ${r.rule_mode === 'whitelist' ? 'ap-badge-green' : 'ap-badge-red'}">${apEsc((r.rule_mode || 'blacklist').toUpperCase())}</span></td>
                    <td class="ap-mono" style="font-weight:700;">${apEsc((r.target_type || '').toUpperCase())}</td>
                    <td>${apEsc(r.app_name || 'All Apps')}</td>
                    <td class="ap-mono" style="color:#fff;">${apEsc(r.target_value)}</td>
                    <td style="font-size:12px;color:var(--ap-muted);">${apEsc(r.reason || '—')}</td>
                    <td style="text-align:right;">
                      ${(r.is_system_protected && !_isOwner())
                        ? `<span class="ap-badge ap-badge-gray" style="font-size:11px;" title="Only the Main Owner can remove a System Security blacklist">🔒 Owner Only</span>`
                        : `<button type="button" class="ap-btn ap-btn-danger ap-btn-sm" onclick="apDeleteSecurityRule(${r.id})">Remove</button>`}
                    </td>
                  </tr>
                `).join('')}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    `;
  };

  window.apSubmitSecurityRule = async function (e) {
    e.preventDefault();
    const res = await apFetch('/security-rules', 'POST', {
      rule_mode: document.getElementById('ap-rule-mode')?.value || 'blacklist',
      target_type: document.getElementById('ap-rule-type')?.value || 'hwid',
      application_id: parseInt(document.getElementById('ap-rule-app')?.value || '0', 10),
      target_value: (document.getElementById('ap-rule-val')?.value || '').trim(),
      reason: (document.getElementById('ap-rule-reason')?.value || '').trim(),
    });
    if (res && res.success) {
      apToast(res.message || 'Rule added!', 'success');
      await window.apSecurityRulesPage();
    } else {
      apToast((res && res.message) || 'Failed to add rule', 'error');
    }
  };

  window.apDeleteSecurityRule = async function (id) {
    const res = await apFetch(`/security-rules/${id}`, 'DELETE');
    if (res && res.success) {
      apToast('Rule removed', 'success');
      await window.apSecurityRulesPage();
    } else {
      apToast((res && res.message) || 'Remove failed', 'error');
    }
  };

  // ── Telegram Bot Page (Seller Plan & Owner Only) ───────────────────────────
  window.apTelegramBotPage = async function () {
    const c = document.getElementById('ap-content');
    if (!c) return;
    let res = null;
    try {
      res = await apFetch('/telegram-bot');
    } catch (e) {
      res = { success: false, message: (e && e.message) || 'Network timeout loading Telegram Bot config.' };
    }
    if (!res || res.success === false) {
      c.innerHTML = `
        <div class="app-ws-container" style="max-width:600px;">
          <div class="ap-card" style="padding:24px;text-align:center;">
            <div class="ap-card-title" style="color:var(--ap-red);margin-bottom:6px;">Telegram Bot Unavailable</div>
            <div class="ap-card-sub" style="margin-bottom:16px;">${apEsc((res && res.message) || 'Could not load Telegram Bot configuration. Please retry.')}</div>
            <button class="ap-btn ap-btn-primary" onclick="apTelegramBotPage()">Retry</button>
          </div>
        </div>
      `;
      return;
    }
    if (res.telegram_locked) {
      c.innerHTML = renderLockedCard('Telegram Bot Locked', res.message, 'Seller');
      return;
    }
    const cfg = res.config || {};
    c.innerHTML = `
      <div class="app-ws-container" style="max-width:680px;">
        <div class="ap-card">
          <div class="ap-card-hd">
            <div>
              <div class="ap-card-title">Telegram Bot Integration</div>
              <div class="ap-card-sub">Connect your BotFather token &amp; Chat ID for live Seller Plan notifications.</div>
            </div>
            <span class="ap-badge ${cfg.is_enabled ? 'ap-badge-green' : 'ap-badge-gray'}">${cfg.is_enabled ? 'ENABLED' : 'DISABLED'}</span>
          </div>
          <form onsubmit="apSaveTelegramBot(event)" class="ap-card-body">
            <div class="ap-field">
              <label>Telegram Bot Token (from @BotFather)</label>
              <input id="ap-tg-token" class="ap-input" placeholder="123456:ABC-DEF..." value="${apAttr(cfg.bot_token || '')}" autocomplete="off"/>
            </div>
            <div class="ap-field">
              <label>Target Chat ID / Admin ID</label>
              <input id="ap-tg-chat" class="ap-input" placeholder="e.g. -1001234567890 or your numeric ID" value="${apAttr(cfg.chat_id || '')}" autocomplete="off"/>
            </div>
            <div style="display:flex; gap:18px; flex-wrap:wrap; margin:12px 0 18px;">
              <label style="display:inline-flex;align-items:center;gap:7px;font-size:13px;color:#f8fafc;cursor:pointer;">
                <input type="checkbox" id="ap-tg-enabled" ${cfg.is_enabled ? 'checked' : ''} style="accent-color:#ef233c;width:15px;height:15px;"/> Enable Bot Alerts
              </label>
              <label style="display:inline-flex;align-items:center;gap:7px;font-size:13px;color:#cbd5e1;cursor:pointer;">
                <input type="checkbox" id="ap-tg-login" ${cfg.notify_login !== 0 ? 'checked' : ''} style="accent-color:#ef233c;width:15px;height:15px;"/> Login Events
              </label>
              <label style="display:inline-flex;align-items:center;gap:7px;font-size:13px;color:#cbd5e1;cursor:pointer;">
                <input type="checkbox" id="ap-tg-reg" ${cfg.notify_register !== 0 ? 'checked' : ''} style="accent-color:#ef233c;width:15px;height:15px;"/> Register Events
              </label>
              <label style="display:inline-flex;align-items:center;gap:7px;font-size:13px;color:#cbd5e1;cursor:pointer;">
                <input type="checkbox" id="ap-tg-ban" ${cfg.notify_ban !== 0 ? 'checked' : ''} style="accent-color:#ef233c;width:15px;height:15px;"/> Ban Events
              </label>
            </div>
            <div style="display:flex; gap:10px; flex-wrap:wrap;">
              <button type="submit" class="ap-btn ap-btn-primary">Save Telegram Config</button>
              <button type="button" class="ap-btn ap-btn-ghost" onclick="apTestTelegramBot()">Send Test Message</button>
            </div>
          </form>
        </div>
      </div>
    `;
  };

  window.apSaveTelegramBot = async function (e) {
    e.preventDefault();
    const res = await apFetch('/telegram-bot', 'POST', {
      bot_token: document.getElementById('ap-tg-token')?.value || '',
      chat_id: document.getElementById('ap-tg-chat')?.value || '',
      is_enabled: Boolean(document.getElementById('ap-tg-enabled')?.checked),
      notify_login: Boolean(document.getElementById('ap-tg-login')?.checked),
      notify_register: Boolean(document.getElementById('ap-tg-reg')?.checked),
      notify_ban: Boolean(document.getElementById('ap-tg-ban')?.checked),
    });
    if (res && res.success) {
      apToast(res.message || 'Saved!', 'success');
      await window.apTelegramBotPage();
    } else {
      apToast((res && res.message) || 'Failed to save', 'error');
    }
  };

  window.apTestTelegramBot = async function () {
    const res = await apFetch('/telegram-bot/test', 'POST', {});
    if (res && res.success) {
      apToast(res.message || 'Test message sent!', 'success');
    } else {
      apToast((res && res.message) || 'Test failed', 'error');
    }
  };

  window.apAntiCrackPage = async function () {
    const c = document.getElementById('ap-content');
    if (!c) return;
    if (!_isOwner()) {
      apNav('applications', document.querySelector('.ap-nav-item[data-page="applications"]'));
      return;
    }
    let res = null;
    try {
      res = await apFetch('/anti-crack');
    } catch (e) {
      res = { success: false, message: (e && e.message) || 'Network timeout loading Anti-Crack Shield.' };
    }
    if (!res || !res.success) {
      c.innerHTML = `
        <div class="ap-card" style="padding:24px;text-align:center;max-width:540px;margin:24px auto;">
          <div class="ap-card-title" style="color:var(--ap-red);margin-bottom:6px;">Anti-Crack Shield Unavailable</div>
          <div class="ap-card-sub" style="margin-bottom:14px;">${apEsc((res && res.message) || 'Failed to load Anti-Crack Shield.')}</div>
          <button type="button" class="ap-btn ap-btn-primary" onclick="apClearApiCache(); apAntiCrackPage()">Retry</button>
        </div>`;
      return;
    }

    const apps = Array.isArray(res.apps) ? res.apps : [];
    const cats = res.categories || {};
    const totalDefault = res.total_default_signatures || 0;
    const logs = Array.isArray(res.logs) ? res.logs : [];
    const globalCustomTools = res.global_custom_tools || '';
    const activeBannedCount = logs.filter(l => String(l.action_taken || '').toUpperCase() !== 'UNBANNED BY OWNER').length;

    const appCardsHtml = apps.length
      ? apps.map(a => `
        <div class="ap-card" style="padding:18px; border:1px solid rgba(239,35,60,0.22); margin-bottom:14px;">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:12px;">
            <div>
              <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
                <span style="font-size:15px; font-weight:800; color:#fff;">${apEsc(a.name)}</span>
                <span class="ap-badge ap-badge-blue" style="font-size:10.5px;">Account: @${apEsc(a.owner_username || 'Owner')}</span>
              </div>
              <div style="font-size:11px; color:#94a3b8; margin-top:3px;">App ID: <code>${apEsc(a.app_id || a.id)}</code> · Active Signatures: <strong style="color:#4ade80;">${a.total_signatures || totalDefault}</strong></div>
            </div>
            <span class="ap-badge ${a.anti_crack_enabled ? 'ap-badge-green' : 'ap-badge-gray'}">
              ${a.anti_crack_enabled ? 'MANDATORY ON' : 'PAUSED'}
            </span>
          </div>

          <div style="display:flex; gap:18px; flex-wrap:wrap; margin-bottom:12px;">
            <label style="display:flex; align-items:center; gap:8px; font-size:12.5px; color:#e2e8f0; cursor:pointer;">
              <input type="checkbox" id="ap-ac-en-${a.id}" ${a.anti_crack_enabled ? 'checked' : ''} style="accent-color:#ef233c;width:15px;height:15px;"/>
              <span>Anti-Crack Protection Active</span>
            </label>
            <label style="display:flex; align-items:center; gap:8px; font-size:12.5px; color:#e2e8f0; cursor:pointer;">
              <input type="checkbox" id="ap-ac-ban-${a.id}" ${a.anti_crack_auto_ban ? 'checked' : ''} style="accent-color:#ef233c;width:15px;height:15px;"/>
              <span>Auto-Blacklist License Key, HWID, IP &amp; Account</span>
            </label>
          </div>

          <div style="display:flex; gap:10px; align-items:flex-end; flex-wrap:wrap;">
            <div style="flex:1; min-width:240px;">
              <label style="display:block; font-size:11.5px; font-weight:700; color:#cbd5e1; margin-bottom:5px;">
                App-Specific Extra Cracker Tools (Optional)
              </label>
              <input id="ap-ac-custom-${a.id}" class="ap-input" value="${apAttr(a.anti_crack_custom_tools || '')}" placeholder="e.g. custom_dumper.exe, local_sniffer"/>
            </div>
            <button type="button" class="ap-btn ap-btn-primary ap-btn-sm" style="height:38px;" onclick="apSaveAntiCrackConfig(${a.id})">Save App Shield</button>
          </div>
        </div>
      `).join('')
      : `<div class="ap-card" style="padding:22px; color:#94a3b8;">No applications created across the platform yet. Every new application gets Anti-Crack Shield enabled automatically.</div>`;

    const catCardsHtml = Object.entries(cats).map(([catName, sigs]) => `
      <div style="background:rgba(15,23,42,0.55); border:1px solid rgba(255,255,255,0.08); border-radius:12px; padding:14px;">
        <div style="font-size:12.5px; font-weight:800; color:#fda4af; margin-bottom:8px; display:flex; justify-content:space-between;">
          <span>${apEsc(catName)}</span>
          <span style="color:#94a3b8; font-weight:600;">${Array.isArray(sigs) ? sigs.length : 0}</span>
        </div>
        <div style="display:flex; flex-wrap:wrap; gap:6px;">
          ${(Array.isArray(sigs) ? sigs : []).map(s => `<span style="font-size:11px; padding:2px 8px; border-radius:6px; background:rgba(239,35,60,0.12); border:1px solid rgba(239,35,60,0.24); color:#e2e8f0; font-family:monospace;">${apEsc(s)}</span>`).join('')}
        </div>
      </div>
    `).join('');

    const logsRowsHtml = logs.length
      ? logs.map(l => {
          const isUnbanned = String(l.action_taken || '').toUpperCase() === 'UNBANNED BY OWNER';
          return `
        <tr>
          <td>
            <div style="font-weight:800; color:#fff;">@${apEsc(l.owner_username || 'Owner')}</div>
            <div style="font-size:11px; color:#94a3b8;">${apEsc(l.app_name || ('App #' + l.application_id))}</div>
          </td>
          <td>
            <span class="ap-badge ap-badge-red" style="font-family:monospace;">${apEsc(l.detected_tool || 'unknown')}</span>
            <div style="font-size:10.5px; color:#94a3b8; margin-top:3px;">${apEsc(l.detection_type || 'process')}</div>
          </td>
          <td style="font-size:12px; color:#e2e8f0;">
            ${l.username ? `<div>User: <code>${apEsc(l.username)}</code></div>` : ''}
            ${l.license_key ? `<div>Key: <code style="color:#fda4af;">${apEsc(l.license_key)}</code></div>` : ''}
            ${!l.username && !l.license_key ? '<span style="color:#64748b;">Pre-login PC</span>' : ''}
          </td>
          <td style="font-size:11.5px; font-family:monospace; color:#cbd5e1;">
            ${l.hwid ? `<div>HWID: ${apEsc(l.hwid)}</div>` : ''}
            ${(l.ip || l.ip_address) ? `<div>IP: ${apEsc(l.ip || l.ip_address)}</div>` : ''}
          </td>
          <td>
            ${isUnbanned
              ? `<span class="ap-badge ap-badge-green">UNBANNED</span>`
              : `<span class="ap-badge ap-badge-red">BLACKLISTED</span>`}
            <div style="font-size:10.5px; color:#94a3b8; margin-top:3px;">${apEsc(l.created_at || '')}</div>
          </td>
          <td style="text-align:right; white-space:nowrap;">
            ${isUnbanned
              ? `<span style="font-size:11.5px; color:#4ade80; font-weight:700;">Restored</span>`
              : `<button type="button" class="ap-btn ap-btn-primary ap-btn-sm" style="background:rgba(34,197,94,0.2); border:1px solid rgba(34,197,94,0.55); color:#86efac;" onclick="apUnbanAntiCrack(${l.id})">✓ Unban PC &amp; Key</button>`}
          </td>
        </tr>
      `;
        }).join('')
      : `<tr><td colspan="6" style="text-align:center; padding:30px; color:#64748b;">No blacklisted PCs or cracking attempts recorded yet.</td></tr>`;

    c.innerHTML = `
      <div style="max-width:1200px; margin:0 auto;">
        <div class="ap-card" style="padding:22px; margin-bottom:20px; border:1px solid rgba(239,35,60,0.35); background:linear-gradient(135deg, rgba(239,35,60,0.14), rgba(15,23,42,0.85));">
          <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
            <span class="ap-badge ap-badge-red">OWNER ONLY · HIDDEN FROM ALL USERS</span>
            <span class="ap-badge ap-badge-green">MANDATORY ON FOR EVERY APP</span>
            <span class="ap-badge ap-badge-blue">EMBEDDED IN MAIN SDK (${totalDefault}+ SIGNATURES)</span>
          </div>
          <h2 style="margin:10px 0 6px 0; font-size:20px; font-weight:800; color:#fff;">Anti-Crack &amp; Auto-Blacklist Master Control</h2>
          <p style="margin:0; font-size:13px; color:#cbd5e1; max-width:860px; line-height:1.55;">
            Anti-Crack is natively embedded into the main KeyAuth C++, C#, and Python SDKs and automatically enabled on every application created on ELITE AUTH. Regular users, developers, and sellers cannot see or disable this shield. When any PC runs IDA Pro, x64dbg, Cheat Engine, HTTP Debugger, Wireshark, or custom tools, the loader terminates immediately and permanently blacklists the PC HWID, IP, Account, and License Key. Sellers only see a <strong>BLACKLISTED</strong> status badge in their Users/Licenses tables — <strong>only you (Main Owner) can unban them here.</strong>
          </p>
        </div>

        <!-- Separate Owner-Only Blacklisted PCs, Users & License Keys Table -->
        <div class="ap-card" style="padding:20px; margin-bottom:20px; border:1px solid rgba(239,35,60,0.28);">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:14px;">
            <div>
              <h3 style="margin:0; font-size:16px; font-weight:800; color:#fff;">Blacklisted PCs, Users &amp; License Keys (${activeBannedCount} Active · ${logs.length} Total)</h3>
              <div style="font-size:12px; color:#94a3b8; margin-top:2px;">Complete cross-platform view across every Seller &amp; Developer account. Use <strong>Unban PC &amp; Key</strong> to lift HWID/IP/Key blacklists.</div>
            </div>
            <div style="display:flex; gap:8px;">
              <button type="button" class="ap-btn ap-btn-ghost ap-btn-sm" onclick="apClearApiCache(); apAntiCrackPage()">↻ Refresh</button>
              ${logs.length ? `<button type="button" class="ap-btn ap-btn-danger ap-btn-sm" onclick="apClearAntiCrackLogs()">Clear Log History</button>` : ''}
            </div>
          </div>
          <div class="ap-table-wrap">
            <table class="ap-table">
              <thead>
                <tr>
                  <th>Seller / App</th>
                  <th>Detected Cracker Tool</th>
                  <th>User / License Key</th>
                  <th>Blacklisted PC (HWID / IP)</th>
                  <th>Status / Time</th>
                  <th style="text-align:right;">Owner Action</th>
                </tr>
              </thead>
              <tbody>${logsRowsHtml}</tbody>
            </table>
          </div>
        </div>

        <!-- Global Custom Cracker Tools (Applies to ALL Apps) -->
        <div class="ap-card" style="padding:20px; margin-bottom:20px;">
          <h3 style="margin:0 0 6px 0; font-size:15px; font-weight:800; color:#fff;">Global Custom Cracker Tool List (Applies to ALL Applications)</h3>
          <p style="margin:0 0 12px 0; font-size:12px; color:#94a3b8;">Add any extra cracker process names here (comma or newline separated). Every active C++, C#, and Python loader pulls this list automatically on <code>init()</code> without rebuilding the SDK.</p>
          <textarea id="ap-ac-global-tools" class="ap-input" rows="2" placeholder="e.g. private_dumper.exe, keyauth_patcher, custom_injector">${apEsc(globalCustomTools)}</textarea>
          <div style="display:flex; justify-content:flex-end; margin-top:10px;">
            <button type="button" class="ap-btn ap-btn-primary ap-btn-sm" onclick="apSaveGlobalAntiCrackTools()">Save Global Signatures</button>
          </div>
        </div>

        <h3 style="font-size:14px; font-weight:800; color:#fff; margin:0 0 12px 0; letter-spacing:0.3px;">ALL PLATFORM APPLICATIONS (${apps.length})</h3>
        ${appCardsHtml}

        <div class="ap-card" style="padding:20px; margin-top:20px;">
          <div style="margin-bottom:12px;">
            <h3 style="margin:0; font-size:15px; font-weight:800; color:#fff;">Built-In Cracker Tool Database (${totalDefault} Signatures)</h3>
            <div style="font-size:12px; color:#94a3b8; margin-top:2px;">Embedded directly inside the main C++, C#, and Python SDKs.</div>
          </div>
          <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(260px, 1fr)); gap:12px;">
            ${catCardsHtml}
          </div>
        </div>
      </div>
    `;
  };

  window.apSaveGlobalAntiCrackTools = async function () {
    const val = document.getElementById('ap-ac-global-tools')?.value || '';
    const res = await apFetch('/anti-crack/global-tools', 'POST', { global_custom_tools: val });
    if (res && res.success) {
      apToast(res.message || 'Global signatures saved!', 'success');
      await window.apAntiCrackPage();
    } else {
      apToast((res && res.message) || 'Failed to save global signatures', 'error');
    }
  };

  window.apUnbanAntiCrack = async function (logId) {
    const ok = await apConfirm({
      title: 'Unban Blacklisted PC & License Key',
      message: 'This will remove the HWID, IP, and Username from the blacklist and restore the user account and license key. Continue?',
      confirmText: 'Unban & Restore',
      cancelText: 'Cancel',
      type: 'warning',
    });
    if (!ok) return;
    const res = await apFetch('/anti-crack/unban', 'POST', { log_id: logId });
    if (res && res.success) {
      apToast(res.message || 'Unbanned successfully!', 'success');
      await window.apAntiCrackPage();
    } else {
      apToast((res && res.message) || 'Failed to unban', 'error');
    }
  };

  window.apSaveAntiCrackConfig = async function (appId) {
    const enabled = Boolean(document.getElementById(`ap-ac-en-${appId}`)?.checked);
    const autoBan = Boolean(document.getElementById(`ap-ac-ban-${appId}`)?.checked);
    const customTools = document.getElementById(`ap-ac-custom-${appId}`)?.value || '';
    const res = await apFetch('/anti-crack/config', 'POST', {
      application_id: appId,
      anti_crack_enabled: enabled,
      anti_crack_auto_ban: autoBan,
      anti_crack_custom_tools: customTools,
    });
    if (res && res.success) {
      apToast(res.message || 'Anti-Crack settings saved!', 'success');
      await window.apAntiCrackPage();
    } else {
      apToast((res && res.message) || 'Failed to save settings', 'error');
    }
  };

  window.apClearAntiCrackLogs = async function () {
    const ok = await apConfirm({
      title: 'Clear Anti-Crack Logs',
      message: 'Clear all recorded cracker detection logs? Existing blacklisted HWIDs, IPs, and revoked keys will remain permanently blocked.',
      confirmText: 'Clear Logs',
      cancelText: 'Cancel',
      type: 'danger',
    });
    if (!ok) return;
    const res = await apFetch('/anti-crack/logs/clear', 'POST', {});
    if (res && res.success) {
      apToast(res.message || 'Logs cleared!', 'success');
      await window.apAntiCrackPage();
    } else {
      apToast((res && res.message) || 'Failed to clear logs', 'error');
    }
  };

  let _apTicketSubmitting = false;
  window.apSubmitCreateTicket = async function (e) {
    e.preventDefault();
    if (_apTicketSubmitting) return;
    _apTicketSubmitting = true;
    const submitBtn = e.submitter || e.target?.querySelector('button[type="submit"]');
    const origTxt = submitBtn ? submitBtn.textContent : '';
    if (submitBtn) { submitBtn.disabled = true; submitBtn.textContent = 'Submitting...'; }

    try {
      const ticket_type = document.getElementById('ap-tk-type')?.value || 'purchase';
      const requested_plan = ticket_type === 'purchase' ? (document.getElementById('ap-tk-plan')?.value || 'Developer') : '';
      const requested_days = ticket_type === 'purchase' ? parseInt(document.getElementById('ap-tk-days')?.value || '30', 10) : 0;
      const payment_method = ticket_type === 'purchase' ? (document.getElementById('ap-tk-method')?.value || '') : '';
      const payment_reference = ticket_type === 'purchase' ? (document.getElementById('ap-tk-ref')?.value || '') : '';
      const subject = (document.getElementById('ap-tk-subject')?.value || '').trim();
      const message = (document.getElementById('ap-tk-msg')?.value || '').trim();

      const res = await apFetch('/tickets', 'POST', {
        ticket_type,
        requested_plan,
        requested_days,
        payment_method,
        payment_reference,
        subject,
        message,
      });
      if (res && res.force_logout) return;
      if (res && res.success) {
        document.getElementById('ap-create-ticket-modal')?.remove();
        apToast(res.message || 'Ticket created!', 'success');
        const newTid = res.data && res.data.id;
        window.apCurrentPage = 'tickets';
        await window.apOpenSidebarTicket(newTid);
      } else if (res && res.ticket_limit_reached && res.existing_ticket_id) {
        document.getElementById('ap-create-ticket-modal')?.remove();
        apToast(res.message || 'Only 1 active ticket per user is allowed.', 'warning');
        window.apCurrentPage = 'tickets';
        await window.apOpenSidebarTicket(res.existing_ticket_id);
      } else {
        apToast((res && res.message) || 'Could not create ticket', 'error');
      }
    } finally {
      _apTicketSubmitting = false;
      if (submitBtn) { submitBtn.disabled = false; submitBtn.textContent = origTxt || 'Submit Ticket'; }
    }
  };

  window.apSyncMaintenanceBanner = async function () {
    const banner = document.getElementById('ap-maintenance-live-banner');
    if (!banner) return;
    try {
      const res = await apFetch('/maintenance-status');
      if (!res || !res.success || !res.maintenance_mode || res.maintenance_mode === 'off') {
        banner.style.display = 'none';
        banner.innerHTML = '';
        return;
      }
      const isFull = res.maintenance_mode === 'full_shutdown';
      const label = isFull ? 'FULL PLATFORM SHUTDOWN (Website + All APIs Paused)' : 'WEBSITE MAINTENANCE (Backend SDK & APIs Running)';
      const reason = apEsc(res.maintenance_reason || 'Scheduled maintenance.');
      const eta = res.maintenance_eta ? ` · ETA: ${apEsc(res.maintenance_eta)}` : '';
      banner.style.display = 'flex';
      banner.style.alignItems = 'center';
      banner.style.justifyContent = 'space-between';
      banner.style.flexWrap = 'wrap';
      banner.style.gap = '10px';
      banner.style.background = isFull ? 'rgba(220,38,38,0.18)' : 'rgba(245,158,11,0.16)';
      banner.style.border = `1px solid ${isFull ? 'rgba(248,113,113,0.45)' : 'rgba(251,191,36,0.45)'}`;
      banner.style.color = isFull ? '#fecaca' : '#fde68a';
      banner.style.borderRadius = '10px';
      banner.style.padding = '10px 14px';
      banner.style.marginBottom = '14px';
      banner.innerHTML = `
        <div style="font-size:12.5px; line-height:1.45;">
          <strong style="letter-spacing:0.4px;">${label}</strong> — ${reason}${eta}
          <span style="opacity:0.8; font-size:11.5px; display:block;">Owner Bypass Active: Only Main Owner can access the dashboard right now.</span>
        </div>
        <button type="button" class="ap-btn ap-btn-sm" style="background:rgba(255,255,255,0.12); color:#fff; border:1px solid rgba(255,255,255,0.22);" onclick="apNav('owner-controls', document.getElementById('ap-nav-owner-controls'))">Manage Maintenance</button>
      `;
    } catch (_) {}
  };

  window.apOwnerControlsPage = async function () {
    const c = document.getElementById('ap-content');
    if (!c) return;
    if (!_isOwner()) {
      apNav('applications', document.querySelector('.ap-nav-item[data-page="applications"]'));
      return;
    }
    let res = null;
    try {
      res = await apFetch('/owner-controls');
    } catch (e) {
      res = { success: false, message: (e && e.message) || 'Network timeout loading Owner Controls.' };
    }
    if (!res || !res.success || !res.policy) {
      c.innerHTML = `
        <div class="ap-card" style="padding:24px;text-align:center;max-width:540px;margin:24px auto;">
          <div class="ap-card-title" style="color:var(--ap-red);margin-bottom:6px;">Owner Controls Unavailable</div>
          <div class="ap-card-sub" style="margin-bottom:14px;">${apEsc((res && res.message) || 'Could not load Owner Controls.')}</div>
          <button type="button" class="ap-btn ap-btn-primary" onclick="apClearApiCache(); apOwnerControlsPage()">Retry</button>
        </div>`;
      return;
    }
    const p = res.policy;
    const mMode = p.maintenance_mode || 'off';
    const noticeTemplates = [
      {
        name: 'Sharp Security Warning',
        title: 'ELITE SHIELD V6.0 // TAMPER DETECTED',
        body: 'Nice try patching {app}. Debugger / hook ({tool}) triggered ELITE SHIELD v6.0. Session locked — HWID {hwid} and IP {ip} permanently blacklisted.'
      },
      {
        name: 'Strict Enterprise Lock',
        title: 'INTEGRITY VIOLATION // ACCESS TERMINATED',
        body: 'ELITE AUTH detected unauthorized tampering ({type}: {tool}) on {app}. Account {user} / License {key} has been permanently revoked and flagged.'
      },
      {
        name: 'Hacker Mock Notice',
        title: 'CAUGHT IN 4K // ELITE SHIELD',
        body: 'Thought {tool} would bypass {app}? ELITE SHIELD v6.0 already logged HWID {hwid}, IP {ip}, and burned key {key}. Better luck next time.'
      }
    ];

    c.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:14px; margin-bottom:20px;">
        <div>
          <h2 style="margin:0; font-size:21px; font-weight:800; color:#fff;">Main Owner Control Center</h2>
          <p style="margin:5px 0 0; font-size:13px; color:#94a3b8;">Strictly restricted to Main Owner (<code>superadmin</code>). Control global maintenance, outdated SDK enforcement, and crack alerts.</p>
        </div>
        <span class="ap-badge ${mMode === 'off' ? 'ap-badge-green' : 'ap-badge-red'}" style="padding:6px 12px; font-size:11.5px;">
          ${mMode === 'off' ? 'PLATFORM ONLINE' : (mMode === 'website_only' ? 'WEBSITE MAINTENANCE ON' : 'FULL SHUTDOWN ON')}
        </span>
      </div>

      <div style="display:grid; gap:18px;">
        <!-- 1. Dual Maintenance System -->
        <div class="ap-card" style="padding:20px; border:1px solid rgba(245,158,11,0.28);">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:14px;">
            <div>
              <h3 style="margin:0; font-size:16px; color:#fff; font-weight:800;">1. Dual-Mode Maintenance &amp; Owner Bypass</h3>
              <p style="margin:4px 0 0; font-size:12.5px; color:#94a3b8;">Only Main Owner can log in during maintenance and turn it off. Non-owner accounts &amp; signups are blocked automatically.</p>
            </div>
          </div>

          <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(220px, 1fr)); gap:12px; margin-bottom:14px;">
            <label style="display:flex; gap:10px; align-items:flex-start; padding:12px; border-radius:10px; border:1px solid rgba(255,255,255,0.1); background:rgba(15,23,42,0.55); cursor:pointer;">
              <input type="radio" name="ap-oc-maint-mode" value="off" ${mMode === 'off' ? 'checked' : ''} style="margin-top:3px; accent-color:#22c55e;"/>
              <div>
                <div style="font-weight:700; color:#4ade80; font-size:13px;">Live / Normal (OFF)</div>
                <div style="font-size:11.5px; color:#94a3b8; margin-top:2px;">Website, Dashboard, and all KeyAuth / SDK APIs work normally.</div>
              </div>
            </label>
            <label style="display:flex; gap:10px; align-items:flex-start; padding:12px; border-radius:10px; border:1px solid rgba(251,191,36,0.3); background:rgba(245,158,11,0.08); cursor:pointer;">
              <input type="radio" name="ap-oc-maint-mode" value="website_only" ${mMode === 'website_only' ? 'checked' : ''} style="margin-top:3px; accent-color:#f59e0b;"/>
              <div>
                <div style="font-weight:700; color:#fbbf24; font-size:13px;">Website Only Maintenance</div>
                <div style="font-size:11.5px; color:#cbd5e1; margin-top:2px;">Website pauses with Reason &amp; Owner Login. <strong>Customer apps &amp; backend APIs stay LIVE!</strong></div>
              </div>
            </label>
            <label style="display:flex; gap:10px; align-items:flex-start; padding:12px; border-radius:10px; border:1px solid rgba(239,68,68,0.35); background:rgba(220,38,38,0.09); cursor:pointer;">
              <input type="radio" name="ap-oc-maint-mode" value="full_shutdown" ${mMode === 'full_shutdown' ? 'checked' : ''} style="margin-top:3px; accent-color:#ef4444;"/>
              <div>
                <div style="font-weight:700; color:#fca5a5; font-size:13px;">Full Platform Shutdown</div>
                <div style="font-size:11.5px; color:#cbd5e1; margin-top:2px;"><strong>BOTH Website &amp; ALL SDK/KeyAuth APIs paused.</strong> Only Main Owner can enter.</div>
              </div>
            </label>
          </div>

          <div style="display:grid; grid-template-columns:2fr 1fr; gap:12px; margin-bottom:14px;">
            <div>
              <label style="display:block; font-size:11.5px; font-weight:700; color:#cbd5e1; margin-bottom:5px;">Public Maintenance Reason (Shown on Maintenance Screen &amp; API 503)</label>
              <input id="ap-oc-maint-reason" class="ap-input" value="${apAttr(p.maintenance_reason || '')}" placeholder="e.g. Upgrading ELITE SHIELD v6.0 edge nodes."/>
            </div>
            <div>
              <label style="display:block; font-size:11.5px; font-weight:700; color:#cbd5e1; margin-bottom:5px;">Estimated Return / ETA (Optional)</label>
              <input id="ap-oc-maint-eta" class="ap-input" value="${apAttr(p.maintenance_eta || '')}" placeholder="e.g. 15 mins / Soon"/>
            </div>
          </div>
          <button type="button" class="ap-btn ap-btn-primary ap-btn-sm" onclick="apSaveOwnerMaintenance()">Save Maintenance Mode</button>
        </div>

        <!-- 2. SDK Version Gate & Integrity Seal -->
        <div class="ap-card" style="padding:20px; border:1px solid rgba(56,189,248,0.28);">
          <h3 style="margin:0; font-size:16px; color:#fff; font-weight:800;">2. SDK Version Enforcement &amp; Anti-Modification Seal</h3>
          <p style="margin:4px 0 14px; font-size:12.5px; color:#94a3b8;">Block old SDK builds automatically and enforce ELITE SHIELD v6.0 integrity proofs so stripped or AI-modified SDKs fail server validation.</p>

          <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(210px, 1fr)); gap:12px; margin-bottom:12px;">
            <div>
              <label style="display:block; font-size:11.5px; font-weight:700; color:#cbd5e1; margin-bottom:5px;">Minimum Allowed SDK Version</label>
              <input id="ap-oc-min-sdk" class="ap-input" value="${apAttr(p.min_sdk_version || '6.0.0')}" placeholder="6.0.0"/>
            </div>
            <div>
              <label style="display:block; font-size:11.5px; font-weight:700; color:#cbd5e1; margin-bottom:5px;">Latest SDK Release Version</label>
              <input id="ap-oc-latest-sdk" class="ap-input" value="${apAttr(p.latest_sdk_version || '6.0.0')}" placeholder="6.0.0"/>
            </div>
            <div>
              <label style="display:block; font-size:11.5px; font-weight:700; color:#cbd5e1; margin-bottom:5px;">Public GitHub / SDK Download URL</label>
              <input id="ap-oc-sdk-url" class="ap-input" value="${apAttr(p.sdk_github_url || '')}" placeholder="https://github.com/.../ELITE-SDKs"/>
            </div>
          </div>

          <div style="margin-bottom:12px;">
            <label style="display:block; font-size:11.5px; font-weight:700; color:#cbd5e1; margin-bottom:5px;">Outdated SDK Error Message (Returned to old clients)</label>
            <input id="ap-oc-sdk-notice" class="ap-input" value="${apAttr(p.sdk_update_notice || '')}"/>
          </div>

          <label style="display:flex; align-items:center; gap:9px; font-size:12.5px; color:#e2e8f0; cursor:pointer; margin-bottom:14px;">
            <input type="checkbox" id="ap-oc-strict-integrity" ${p.sdk_strict_integrity !== false ? 'checked' : ''} style="accent-color:#38bdf8; width:15px; height:15px;"/>
            <span><strong>Strict SDK Core Self-Attestation</strong> — Reject requests if security functions (Ed25519 KAT, Anti-Crack Scan, Canonical Signing) were removed or tampered</span>
          </label>

          <button type="button" class="ap-btn ap-btn-primary ap-btn-sm" onclick="apSaveOwnerSdkPolicy()">Save SDK Policy</button>
        </div>

        <!-- 3. Owner-Only Global Crack Alert & Notice -->
        <div class="ap-card" style="padding:20px; border:1px solid rgba(239,35,60,0.3);">
          <h3 style="margin:0; font-size:16px; color:#fff; font-weight:800;">3. Global Crack-Attempt Client Notice &amp; Owner Alert Webhook</h3>
          <p style="margin:4px 0 12px; font-size:12.5px; color:#94a3b8;">Only you (Main Owner) see and configure this. When ANY app catches a cracker, your custom notice is shown to the attacker and your private Owner webhook fires alongside the app's webhook.</p>

          <div style="display:flex; flex-wrap:wrap; gap:8px; margin-bottom:12px;">
            ${noticeTemplates.map((t, idx) => `<button type="button" class="ap-btn ap-btn-sm" style="background:rgba(239,35,60,0.14); border:1px solid rgba(239,35,60,0.3); color:#fda4af;" onclick="apApplyCrackNoticePreset(${idx})">Preset: ${apEsc(t.name)}</button>`).join('')}
          </div>

          <div style="margin-bottom:12px;">
            <label style="display:block; font-size:11.5px; font-weight:700; color:#cbd5e1; margin-bottom:5px;">Alert Banner / Webhook Title</label>
            <input id="ap-oc-crack-title" class="ap-input" value="${apAttr(p.global_crack_alert_title || '')}"/>
          </div>

          <div style="margin-bottom:12px;">
            <label style="display:block; font-size:11.5px; font-weight:700; color:#cbd5e1; margin-bottom:5px;">
              Client Notice Template <span style="font-weight:400; color:#94a3b8;">(Variables: <code>{app}</code>, <code>{tool}</code>, <code>{type}</code>, <code>{user}</code>, <code>{key}</code>, <code>{hwid}</code>, <code>{ip}</code>)</span>
            </label>
            <textarea id="ap-oc-crack-notice" class="ap-input" rows="3" style="resize:vertical;">${apEsc(p.global_crack_client_notice || '')}</textarea>
          </div>

          <div style="margin-bottom:12px;">
            <label style="display:block; font-size:11.5px; font-weight:700; color:#cbd5e1; margin-bottom:5px;">
              Owner Private Discord / Alert Webhook URL ${p.has_global_webhook ? `<span style="color:#4ade80; font-weight:600;">(Configured: ${apEsc(p.global_crack_webhook_masked || '')})</span>` : '<span style="color:#94a3b8;">(Not set)</span>'}
            </label>
            <div style="display:flex; gap:10px; flex-wrap:wrap;">
              <input id="ap-oc-crack-webhook" class="ap-input" style="flex:1; min-width:240px;" placeholder="${p.has_global_webhook ? 'Leave blank to keep existing webhook, or paste new URL...' : 'https://discord.com/api/webhooks/...'}"/>
              ${p.has_global_webhook ? `<label style="display:flex; align-items:center; gap:6px; font-size:12px; color:#fca5a5; cursor:pointer;"><input type="checkbox" id="ap-oc-clear-wh" style="accent-color:#ef4444;"/> Clear Webhook</label>` : ''}
            </div>
          </div>

          <button type="button" class="ap-btn ap-btn-primary ap-btn-sm" onclick="apSaveOwnerCrackNotice()">Save Global Crack Notice</button>
        </div>

        <!-- 4. Google Sign-In OAuth Callback Setup -->
        <div class="ap-card" style="padding:20px; border:1px solid rgba(34,197,94,0.26);">
          <h3 style="margin:0; font-size:16px; color:#fff; font-weight:800;">4. Google Sign-In OAuth Redirect URI (Fix Error 400: redirect_uri_mismatch)</h3>
          <p style="margin:4px 0 10px; font-size:12.5px; color:#94a3b8;">Copy this exact callback URI into <strong>Google Cloud Console -> APIs &amp; Services -> Credentials -> OAuth Client -> Authorized redirect URIs</strong>:</p>
          <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:12px;">
            <code style="padding:8px 12px;border-radius:8px;background:#09090f;border:1px solid rgba(255,255,255,0.14);color:#86efac;font-size:12px;">https://www.eliteauth.online/auth/oauth/google/callback</code>
            <button type="button" class="ap-btn ap-btn-sm ap-btn-secondary" onclick="navigator.clipboard.writeText('https://www.eliteauth.online/auth/oauth/google/callback');apToast('Copied callback URI!','success')">Copy Callback URI</button>
          </div>
          <div style="margin-bottom:12px;">
            <label style="display:block; font-size:11.5px; font-weight:700; color:#cbd5e1; margin-bottom:5px;">Custom Google Redirect URI Override (Leave empty to use canonical www URI above)</label>
            <input id="ap-oc-google-uri" class="ap-input" value="${apAttr(p.google_redirect_uri || '')}" placeholder="https://www.eliteauth.online/auth/oauth/google/callback"/>
          </div>
          <button type="button" class="ap-btn ap-btn-primary ap-btn-sm" onclick="apSaveOwnerOauth()">Save OAuth Redirect URI</button>
        </div>
      </div>
    `;

    window.__apCrackPresets = noticeTemplates;
  };

  window.apApplyCrackNoticePreset = function (idx) {
    const list = window.__apCrackPresets || [];
    const item = list[idx];
    if (!item) return;
    const tEl = document.getElementById('ap-oc-crack-title');
    const bEl = document.getElementById('ap-oc-crack-notice');
    if (tEl) tEl.value = item.title;
    if (bEl) bEl.value = item.body;
    apToast(`Loaded preset: ${item.name}`, 'info');
  };

  window.apSaveOwnerMaintenance = async function () {
    const modeEl = document.querySelector('input[name="ap-oc-maint-mode"]:checked');
    const maintenance_mode = modeEl ? modeEl.value : 'off';
    const maintenance_reason = (document.getElementById('ap-oc-maint-reason')?.value || '').trim();
    const maintenance_eta = (document.getElementById('ap-oc-maint-eta')?.value || '').trim();
    const res = await apFetch('/owner-controls/maintenance', {
      method: 'POST',
      body: JSON.stringify({ maintenance_mode, maintenance_reason, maintenance_eta })
    });
    if (res && res.success) {
      apToast(res.message || 'Maintenance mode updated', 'success');
      await window.apSyncMaintenanceBanner();
      await window.apOwnerControlsPage();
    } else {
      apToast((res && res.message) || 'Failed to update maintenance mode', 'error');
    }
  };

  window.apSaveOwnerSdkPolicy = async function () {
    const min_sdk_version = (document.getElementById('ap-oc-min-sdk')?.value || '6.0.0').trim();
    const latest_sdk_version = (document.getElementById('ap-oc-latest-sdk')?.value || '6.0.0').trim();
    const sdk_github_url = (document.getElementById('ap-oc-sdk-url')?.value || '').trim();
    const sdk_update_notice = (document.getElementById('ap-oc-sdk-notice')?.value || '').trim();
    const sdk_strict_integrity = !!document.getElementById('ap-oc-strict-integrity')?.checked;
    const res = await apFetch('/owner-controls/sdk-policy', {
      method: 'POST',
      body: JSON.stringify({ min_sdk_version, latest_sdk_version, sdk_github_url, sdk_update_notice, sdk_strict_integrity })
    });
    if (res && res.success) {
      apToast(res.message || 'SDK policy saved', 'success');
    } else {
      apToast((res && res.message) || 'Failed to save SDK policy', 'error');
    }
  };

  window.apSaveOwnerCrackNotice = async function () {
    const global_crack_alert_title = (document.getElementById('ap-oc-crack-title')?.value || '').trim();
    const global_crack_client_notice = (document.getElementById('ap-oc-crack-notice')?.value || '').trim();
    const global_crack_webhook_url = (document.getElementById('ap-oc-crack-webhook')?.value || '').trim();
    const clear_global_webhook = !!document.getElementById('ap-oc-clear-wh')?.checked;
    const res = await apFetch('/owner-controls/crack-notice', {
      method: 'POST',
      body: JSON.stringify({ global_crack_alert_title, global_crack_client_notice, global_crack_webhook_url, clear_global_webhook })
    });
    if (res && res.success) {
      apToast(res.message || 'Global crack notice saved', 'success');
      await window.apOwnerControlsPage();
    } else {
      apToast((res && res.message) || 'Failed to save crack notice', 'error');
    }
  };

  window.apSaveOwnerOauth = async function () {
    const google_redirect_uri = (document.getElementById('ap-oc-google-uri')?.value || '').trim();
    const res = await apFetch('/owner-controls/oauth', {
      method: 'POST',
      body: JSON.stringify({ google_redirect_uri })
    });
    if (res && res.success) {
      apToast(res.message || 'OAuth Redirect URI saved', 'success');
    } else {
      apToast((res && res.message) || 'Failed to save OAuth settings', 'error');
    }
  };
})();
