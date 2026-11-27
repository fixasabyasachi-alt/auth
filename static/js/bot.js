// ── Bot actions ──
function openBotModal() { document.getElementById('bot-modal').classList.remove('hidden'); }

async function startBot() {
  const token   = document.getElementById('bot-token').value.trim();
  const guild   = document.getElementById('bot-guild').value.trim();
  const channel = document.getElementById('bot-channel').value.trim();
  const webhook = document.getElementById('bot-webhook').value.trim();
  const role    = document.getElementById('bot-role').value.trim();
  if (!token) { toast('Bot token is required', 'error'); return; }

  toast('Verifying token...', 'info');
  const verify = await apiFetch('/api/bot/verify', 'POST', {token});
  if (!verify.success) { toast('Invalid token: ' + verify.message, 'error'); return; }
  toast(`Token OK — ${verify.username}`, 'success');

  const res = await apiFetch('/api/bot/start', 'POST', {token, guild_id:guild, channel_id:channel, webhook_url:webhook, role_id:role});
  toast(res.message, res.success ? 'success' : 'error');
  if (res.success) closeModal('bot-modal');
}

async function stopBot() {
  const res = await apiFetch('/api/bot/stop', 'POST', {});
  toast(res.message, 'info');
}

