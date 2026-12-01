/* ELITE AUTH — Subscription Plans, Seller API Gating & Live Ticket Chat Center */
(function () {
  let _activeTicketId = null;
  let _ticketPollTimer = null;
  let _cachedTickets = [];
  let _cachedPlans = [];
  let _cachedSub = null;

  function stopTicketPoll() {
    if (_ticketPollTimer) {
      clearInterval(_ticketPollTimer);
      _ticketPollTimer = null;
    }
  }

  function statusBadge(status) {
    const s = (status || 'open').toLowerCase();
    if (s === 'approved') return `<span class="ap-badge ap-badge-green">APPROVED</span>`;
    if (s === 'closed') return `<span class="ap-badge ap-badge-gray">CLOSED</span>`;
    return `<span class="ap-badge ap-badge-amber">OPEN</span>`;
  }

  function limitText(used, max) {
    return max === -1 ? `${used} / Unlimited` : `${used} / ${max}`;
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

  window.apOpenUpgradeModal = function () {
    apNav('tickets', document.getElementById('ap-nav-tickets'));
  };

  window.apTicketsPage = async function (openTicketId) {
    stopTicketPoll();
    const content = document.getElementById('ap-content');
    if (!content) return;
    content.innerHTML = `<div class="ap-loading"><div class="ap-spinner"></div></div>`;

    const [plansRes, ticketsRes] = await Promise.all([
      apFetch('/plans'),
      apFetch('/tickets'),
    ]);

    _cachedPlans = plansRes?.plans || [];
    _cachedSub = plansRes?.subscription || (window.AP_USER && AP_USER.subscription) || {};
    _cachedTickets = ticketsRes?.data || [];

    const isSA = (window.AP_USER && AP_USER.role === 'superadmin');
    const sub = _cachedSub;
    const badge = document.getElementById('ap-tickets-badge');
    if (badge) {
      const oc = ticketsRes?.open_count || 0;
      badge.textContent = String(oc);
      badge.style.display = oc > 0 ? 'inline-block' : 'none';
    }

    const expLabel = sub.is_superadmin
      ? 'Lifetime (Root)'
      : sub.is_expired
        ? `<span style="color:#ff4d6d;font-weight:800;">EXPIRED (${apEsc(sub.plan_expires_at || '')})</span>`
        : sub.plan_expires_at
          ? `${sub.days_remaining}d left <span style="color:var(--ap-muted);font-size:11px;">(${apEsc(sub.plan_expires_at)})</span>`
          : (sub.plan_key === 'free' ? 'Free Trial (No Expiry)' : 'Lifetime');

    const sellerLabel = sub.seller_api_active
      ? `<span class="ap-badge ap-badge-green">ACTIVE</span>${sub.seller_api_days_remaining ? ` <span style="font-size:11px;color:var(--ap-muted);">${sub.seller_api_days_remaining}d left</span>` : ''}`
      : `<span class="ap-badge ap-badge-red">LOCKED</span>`;

    content.innerHTML = `
      <div class="app-ws-container">
        <!-- Top Header -->
        <div class="ap-section-hdr" style="margin-bottom:20px;">
          <div>
            <h2 style="font-size:22px; font-weight:800; color:var(--ap-text);">
              ${isSA ? 'Purchase Requests &amp; Support Tickets' : 'Subscription Plans &amp; Purchase Tickets'}
            </h2>
            <p style="font-size:13.5px; color:var(--ap-muted); margin-top:3px;">
              ${isSA
                ? 'Review incoming plan purchase requests, chat live with buyers, and approve &amp; activate plans with 1 click.'
                : 'View your plan limits, unlock Seller API, submit a payment request ticket, and chat live with Superadmin.'}
            </p>
          </div>
          <div style="display:flex; gap:10px; flex-wrap:wrap;">
            ${!isSA ? `
              <button type="button" class="ap-btn ap-btn-primary" onclick="apOpenCreateTicketModal('Premium')">
                + Buy / Upgrade Plan
              </button>
            ` : ''}
            <button type="button" class="ap-btn ap-btn-ghost" onclick="apOpenCreateTicketModal('')">
              + New Support Ticket
            </button>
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
            <div class="ap-stat-lbl">Users &amp; License Keys</div>
            <div class="ap-stat-val" style="font-size:18px;">${limitText(sub.users_used || 0, sub.max_users ?? 10)} <span style="font-size:12px;color:var(--ap-muted);">users</span></div>
            <div style="font-size:12px; color:var(--ap-muted); margin-top:4px;">${limitText(sub.keys_used || 0, sub.max_keys ?? 10)} license keys</div>
          </div>
          <div class="ap-card" style="padding:18px 20px;">
            <div class="ap-stat-lbl">Seller API Access</div>
            <div style="margin-top:8px;">${sellerLabel}</div>
            <div style="font-size:11.5px; color:var(--ap-muted); margin-top:6px;">
              ${sub.seller_api_active ? 'Full /api/v1 &amp; bot integration ready' : 'Requires Premium or Seller plan'}
            </div>
          </div>
        </div>

        ${!isSA ? `
          <!-- Official KeyAuth-Style Plans Grid -->
          <div style="margin-bottom:26px;">
            <h3 style="font-size:16px; font-weight:800; color:var(--ap-text); margin-bottom:14px;">Available Plans</h3>
            <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(260px, 1fr)); gap:18px;">
              ${_cachedPlans.map(p => {
                const isCurrent = (sub.plan_key === (p.id || '').toLowerCase()) && !sub.is_expired;
                const highlight = p.id === 'Premium' || p.id === 'Seller';
                return `
                  <div class="ap-card" style="padding:22px; display:flex; flex-direction:column; justify-content:space-between; border:1px solid ${p.id === 'Seller' ? 'rgba(239,35,60,0.48)' : 'var(--ap-border)'};">
                    <div>
                      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
                        <span style="font-size:18px; font-weight:800; color:#fff;">${apEsc(p.name)}</span>
                        <span class="ap-badge ${p.id === 'Free' ? 'ap-badge-amber' : 'ap-badge-red'}">${apEsc(p.badge || p.id)}</span>
                      </div>
                      <div style="font-size:24px; font-weight:800; color:#ff4d6d; margin-bottom:14px; font-family:var(--ap-mono);">${apEsc(p.price_label)}</div>
                      <ul style="list-style:none; padding:0; margin:0 0 18px; display:flex; flex-direction:column; gap:8px;">
                        ${(p.features || []).map(f => `
                          <li style="font-size:13px; color:#cbd5e1; display:flex; align-items:center; gap:8px;">
                            <span style="color:${f.toLowerCase().includes('no seller') ? '#f87171' : '#22c55e'}; font-weight:800;">${f.toLowerCase().includes('no seller') ? '✕' : '✓'}</span>
                            <span>${apEsc(f)}</span>
                          </li>
                        `).join('')}
                      </ul>
                    </div>
                    ${p.id === 'Free' ? `
                      <button type="button" class="ap-btn ap-btn-ghost" style="width:100%; justify-content:center;" disabled>
                        ${isCurrent ? 'Current Plan' : 'Default Trial Tier'}
                      </button>
                    ` : `
                      <button type="button" class="ap-btn ${highlight ? 'ap-btn-primary' : 'ap-btn-ghost'}" style="width:100%; justify-content:center;" onclick="apOpenCreateTicketModal('${apAttr(p.id)}')">
                        ${isCurrent ? 'Renew / Extend ' + apEsc(p.id) : 'Buy ' + apEsc(p.id) + ' (Open Ticket)'}
                      </button>
                    `}
                  </div>
                `;
              }).join('')}
            </div>
          </div>
        ` : ''}

        <!-- Tickets & Live Chat Split View -->
        <div style="display:grid; grid-template-columns:minmax(290px, 360px) 1fr; gap:18px; align-items:start;" id="ap-tickets-layout">
          <!-- Ticket List -->
          <div class="ap-card" style="padding:0; overflow:hidden;">
            <div style="padding:15px 18px; border-bottom:1px solid var(--ap-border); display:flex; align-items:center; justify-content:space-between;">
              <strong style="font-size:14px; color:#fff;">${isSA ? 'All Incoming Tickets' : 'Your Tickets'} (${_cachedTickets.length})</strong>
              <button type="button" class="ap-btn ap-btn-ghost ap-btn-sm" onclick="apTicketsPage(_activeTicketId)">Refresh</button>
            </div>
            <div id="ap-ticket-list" style="max-height:560px; overflow-y:auto;">
              ${_cachedTickets.length === 0 ? `
                <div style="padding:36px 20px; text-align:center; color:var(--ap-muted); font-size:13px;">
                  No tickets yet.<br/>Click <strong>+ Buy / Upgrade Plan</strong> to create a ticket and chat with Admin.
                </div>
              ` : _cachedTickets.map(t => `
                <div class="ap-ticket-row" data-tid="${t.id}" onclick="apOpenTicketChat(${t.id})"
                     style="padding:14px 18px; border-bottom:1px solid rgba(255,255,255,0.06); cursor:pointer; transition:background 0.15s; background:${_activeTicketId === t.id ? 'rgba(239,35,60,0.14)' : 'transparent'};">
                  <div style="display:flex; align-items:center; justify-content:space-between; gap:8px; margin-bottom:5px;">
                    <span class="ap-mono" style="font-size:12px; font-weight:800; color:#ff4d6d;">${apEsc(t.ticket_number)}</span>
                    ${statusBadge(t.status)}
                  </div>
                  <div style="font-size:13.5px; font-weight:700; color:#fff; margin-bottom:4px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">
                    ${apEsc(t.subject)}
                  </div>
                  <div style="display:flex; align-items:center; justify-content:space-between; font-size:11.5px; color:var(--ap-muted);">
                    <span>${isSA ? 'User: <strong style="color:#f8fafc;">' + apEsc(t.username) + '</strong>' : (t.requested_plan ? apEsc(t.requested_plan) + ' · ' + (t.requested_days <= 0 ? 'Lifetime' : t.requested_days + 'd') : 'Support')}</span>
                    <span>${t.message_count || 1} msg</span>
                  </div>
                </div>
              `).join('')}
            </div>
          </div>

          <!-- Live Chat Area -->
          <div class="ap-card" id="ap-ticket-chat-panel" style="padding:0; min-height:520px; display:flex; flex-direction:column; overflow:hidden;">
            <div style="padding:60px 24px; text-align:center; color:var(--ap-muted); margin:auto;">
              <div style="font-size:15px; font-weight:700; color:#fff; margin-bottom:6px;">Select a Ticket to Open Live Chat</div>
              <div style="font-size:13px;">Choose any ticket from the left list or create a new purchase ticket.</div>
            </div>
          </div>
        </div>
      </div>
    `;

    // Auto-open requested ticket or first ticket
    const targetId = openTicketId || _activeTicketId || (_cachedTickets[0] && _cachedTickets[0].id);
    if (targetId && _cachedTickets.some(x => x.id === targetId)) {
      await window.apOpenTicketChat(targetId);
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
    if (!silent) {
      panel.innerHTML = `<div class="ap-loading"><div class="ap-spinner"></div></div>`;
    }

    const res = await apFetch(`/tickets/${ticketId}`);
    if (!res || !res.success || !res.data) {
      if (!silent) panel.innerHTML = `<div style="padding:30px;text-align:center;color:#ff4d6d;">Failed to load ticket.</div>`;
      return;
    }

    const t = res.data;
    const isSA = (window.AP_USER && AP_USER.role === 'superadmin');
    const msgs = t.messages || [];

    const existingInput = document.getElementById('ap-ticket-msg-input');
    const preservedDraft = silent && existingInput ? existingInput.value : '';

    panel.innerHTML = `
      <!-- Ticket Chat Header -->
      <div style="padding:16px 20px; border-bottom:1px solid var(--ap-border); background:rgba(255,255,255,0.03); display:flex; align-items:center; justify-content:space-between; gap:12px; flex-wrap:wrap;">
        <div>
          <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
            <span class="ap-mono" style="font-size:13px; font-weight:800; color:#ff4d6d;">${apEsc(t.ticket_number)}</span>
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
        <div style="display:flex; gap:8px;">
          ${t.status !== 'closed' ? `
            <button type="button" class="ap-btn ap-btn-ghost ap-btn-sm" onclick="apSetTicketStatus(${t.id}, 'closed')">Close Ticket</button>
          ` : (isSA ? `
            <button type="button" class="ap-btn ap-btn-ghost ap-btn-sm" onclick="apSetTicketStatus(${t.id}, 'open')">Reopen</button>
          ` : '')}
        </div>
      </div>

      ${isSA ? `
        <!-- Superadmin 1-Click Plan Approval & Activation Bar -->
        <div style="padding:12px 18px; border-bottom:1px solid rgba(239,35,60,0.28); background:rgba(239,35,60,0.08); display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
          <span style="font-size:11.5px; font-weight:800; color:#ff6b81; text-transform:uppercase; letter-spacing:0.6px;">Admin Activate:</span>
          <select id="ap-approve-plan" class="ap-select" style="width:auto; min-width:130px; padding:6px 32px 6px 10px; font-size:12px;">
            <option value="Premium" ${t.requested_plan === 'Premium' ? 'selected' : ''}>Premium (10 Apps + Seller API)</option>
            <option value="Seller" ${t.requested_plan === 'Seller' ? 'selected' : ''}>Seller (Unlimited + Seller API)</option>
            <option value="Free" ${t.requested_plan === 'Free' ? 'selected' : ''}>Free Trial (1 App / 10 Users)</option>
          </select>
          <input id="ap-approve-days" type="number" class="ap-input" value="${t.requested_days || 30}" min="0" placeholder="Days (0=Life)" title="Plan Days (0 = Lifetime)" style="width:92px; padding:6px 10px; font-size:12px;"/>
          <label style="display:inline-flex; align-items:center; gap:6px; font-size:12px; color:#f8fafc; cursor:pointer;">
            <input type="checkbox" id="ap-approve-seller-api" checked style="accent-color:#ef233c; width:14px; height:14px;"/>
            Seller API
          </label>
          <input id="ap-approve-seller-days" type="number" class="ap-input" value="${t.requested_days || 30}" min="0" placeholder="API Days" title="Seller API Days (0 = Lifetime)" style="width:88px; padding:6px 10px; font-size:12px;"/>
          <button type="button" class="ap-btn ap-btn-primary ap-btn-sm" onclick="apApproveTicketPlan(${t.id})">
            ✓ Approve &amp; Activate
          </button>
        </div>
      ` : ''}

      <!-- Chat Messages -->
      <div id="ap-ticket-messages" style="flex:1; padding:18px 20px; max-height:380px; min-height:280px; overflow-y:auto; display:flex; flex-direction:column; gap:12px;">
        ${msgs.map(m => {
          if (m.sender_role === 'system') {
            return `
              <div style="align-self:center; max-width:90%; padding:8px 14px; border-radius:999px; background:rgba(34,197,94,0.14); border:1px solid rgba(34,197,94,0.35); color:#86efac; font-size:12px; font-weight:600; text-align:center;">
                ${apEsc(m.message)}
              </div>
            `;
          }
          const isMe = (isSA && m.sender_role === 'superadmin') || (!isSA && m.sender_role !== 'superadmin');
          const isAdminMsg = m.sender_role === 'superadmin';
          return `
            <div style="align-self:${isMe ? 'flex-end' : 'flex-start'}; max-width:78%;">
              <div style="font-size:11px; color:var(--ap-muted); margin-bottom:4px; text-align:${isMe ? 'right' : 'left'};">
                <strong style="color:${isAdminMsg ? '#ff4d6d' : '#f8fafc'};">${apEsc(m.sender_username)}</strong>
                ${isAdminMsg ? '<span style="background:rgba(239,35,60,0.2);color:#ff6b81;padding:1px 6px;border-radius:4px;font-size:9.5px;font-weight:800;margin-left:5px;">SUPERADMIN</span>' : ''}
                <span style="margin-left:6px;opacity:0.7;">${apEsc(m.created_at || '')}</span>
              </div>
              <div style="padding:10px 14px; border-radius:14px; font-size:13px; line-height:1.5; white-space:pre-wrap; word-break:break-word;
                          background:${isMe ? 'linear-gradient(135deg, rgba(239,35,60,0.28), rgba(185,16,44,0.24))' : 'rgba(255,255,255,0.06)'};
                          border:1px solid ${isMe ? 'rgba(255,100,120,0.35)' : 'rgba(255,255,255,0.12)'};
                          color:#f8fafc;">${apEsc(m.message)}</div>
            </div>
          `;
        }).join('')}
      </div>

      <!-- Composer -->
      ${t.status === 'closed' && !isSA ? `
        <div style="padding:14px 18px; border-top:1px solid var(--ap-border); text-align:center; color:var(--ap-muted); font-size:12.5px;">
          This ticket is closed. Open a new ticket if you need further assistance.
        </div>
      ` : `
        <form onsubmit="apSendTicketMsg(event, ${t.id})" style="padding:14px 18px; border-top:1px solid var(--ap-border); display:flex; gap:10px; align-items:center; background:rgba(255,255,255,0.02);">
          <input id="ap-ticket-msg-input" type="text" class="ap-input" placeholder="Type your message, payment details, or reply..." value="${apAttr(preservedDraft)}" autocomplete="off" style="flex:1;"/>
          <button type="submit" class="ap-btn ap-btn-primary">Send</button>
        </form>
      `}
    `;

    const msgBox = document.getElementById('ap-ticket-messages');
    if (msgBox) msgBox.scrollTop = msgBox.scrollHeight;

    // Live 5s auto-poll while user stays on tickets page
    stopTicketPoll();
    _ticketPollTimer = setInterval(() => {
      if (window.apCurrentPage !== 'tickets' || !_activeTicketId) {
        stopTicketPoll();
        return;
      }
      const inp = document.getElementById('ap-ticket-msg-input');
      if (inp && document.activeElement === inp && inp.value.trim()) return;
      window.apOpenTicketChat(_activeTicketId, true);
    }, 5000);
  };

  window.apSendTicketMsg = async function (e, ticketId) {
    e.preventDefault();
    const inp = document.getElementById('ap-ticket-msg-input');
    const text = (inp && inp.value || '').trim();
    if (!text) return;
    inp.value = '';
    const res = await apFetch(`/tickets/${ticketId}/messages`, 'POST', { message: text });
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
      apToast(`Ticket marked ${status}`, 'success');
      await window.apTicketsPage(ticketId);
    } else {
      apToast((res && res.message) || 'Failed to update status', 'error');
    }
  };

  window.apOpenCreateTicketModal = function (presetPlan) {
    let m = document.getElementById('ap-create-ticket-modal');
    if (m) m.remove();

    const isPurchase = Boolean(presetPlan);
    m = document.createElement('div');
    m.className = 'ap-modal-overlay';
    m.id = 'ap-create-ticket-modal';
    m.innerHTML = `
      <div class="ap-modal" style="max-width:490px;">
        <div class="ap-modal-hd">
          <h3>${isPurchase ? 'Buy / Upgrade Plan Ticket' : 'Open Support / Purchase Ticket'}</h3>
          <button class="ap-modal-close" onclick="document.getElementById('ap-create-ticket-modal')?.remove()">×</button>
        </div>
        <form onsubmit="apSubmitCreateTicket(event)" class="ap-modal-body">
          <div class="ap-form-row">
            <div class="ap-field">
              <label>Request Type</label>
              <select id="tkt-type" class="ap-select">
                <option value="purchase" ${isPurchase ? 'selected' : ''}>Buy / Renew Plan</option>
                <option value="support" ${!isPurchase ? 'selected' : ''}>General Support</option>
              </select>
            </div>
            <div class="ap-field">
              <label>Select Plan</label>
              <select id="tkt-plan" class="ap-select">
                <option value="Premium" ${presetPlan === 'Premium' ? 'selected' : ''}>Premium (10 Apps + Seller API)</option>
                <option value="Seller" ${presetPlan === 'Seller' ? 'selected' : ''}>Seller / Manager (Unlimited + Seller API)</option>
                <option value="Seller API" ${presetPlan === 'Seller API' ? 'selected' : ''}>Seller API Access</option>
              </select>
            </div>
          </div>
          <div class="ap-form-row">
            <div class="ap-field">
              <label>Subscription Duration</label>
              <select id="tkt-days" class="ap-select">
                <option value="30" selected>30 Days (1 Month)</option>
                <option value="90">90 Days (3 Months)</option>
                <option value="365">365 Days (1 Year)</option>
                <option value="0">Lifetime</option>
              </select>
            </div>
            <div class="ap-field">
              <label>Payment Method</label>
              <select id="tkt-method" class="ap-select">
                <option value="UPI">UPI / QR</option>
                <option value="Crypto (USDT / LTC)">Crypto (USDT / LTC)</option>
                <option value="PayPal">PayPal</option>
                <option value="Other / Discuss in Chat">Other / Discuss in Chat</option>
              </select>
            </div>
          </div>
          <div class="ap-field">
            <label>Payment Reference / UTR / Txn ID (Optional)</label>
            <input id="tkt-ref" class="ap-input" placeholder="e.g. UTR 432198765432 or Txn Hash (or send later in chat)"/>
          </div>
          <div class="ap-field">
            <label>Message to Superadmin</label>
            <textarea id="tkt-msg" class="ap-input" rows="3" placeholder="Tell us your payment details or questions — a live chat ticket will open immediately..."></textarea>
          </div>
          <button type="submit" class="ap-btn ap-btn-primary" style="width:100%; justify-content:center; padding:11px;">
            Create Ticket &amp; Open Live Chat →
          </button>
        </form>
      </div>
    `;
    document.body.appendChild(m);
  };

  window.apSubmitCreateTicket = async function (e) {
    e.preventDefault();
    const ticket_type = document.getElementById('tkt-type')?.value || 'purchase';
    const requested_plan = document.getElementById('tkt-plan')?.value || 'Premium';
    const requested_days = parseInt(document.getElementById('tkt-days')?.value || '30', 10);
    const payment_method = document.getElementById('tkt-method')?.value || '';
    const payment_reference = (document.getElementById('tkt-ref')?.value || '').trim();
    const message = (document.getElementById('tkt-msg')?.value || '').trim();

    const res = await apFetch('/tickets', 'POST', {
      ticket_type,
      requested_plan,
      requested_days,
      payment_method,
      payment_reference,
      message,
    });
    if (res && res.success && res.data) {
      document.getElementById('ap-create-ticket-modal')?.remove();
      apToast(`Ticket ${res.data.ticket_number} created!`, 'success');
      if (window.apCurrentPage !== 'tickets') {
        window.apCurrentPage = 'tickets';
      }
      await window.apTicketsPage(res.data.id);
    } else {
      apToast((res && res.message) || 'Failed to create ticket', 'error');
    }
  };

  document.addEventListener('DOMContentLoaded', () => {
    setTimeout(refreshTicketBadge, 800);
  });
})();
