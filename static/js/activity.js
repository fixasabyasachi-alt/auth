// ── Activity ──
function renderActivity() {
  document.getElementById('content').innerHTML = `
    <div class="card">
      <div class="card-header"><div class="card-title">Recent Activity</div></div>
      <div class="card-body">
        <div id="activity-log" class="bot-log" style="height:300px">Loading...</div>
      </div>
    </div>
  `;
  apiFetch('/api/bot/status').then(res => {
    const el = document.getElementById('activity-log');
    if (!el) return;
    const log = res.log || [];
    if (!log.length) { el.innerHTML = '<span style="color:var(--muted)">No activity yet.</span>'; return; }
    el.innerHTML = log.reverse().map(l => {
      const cls = l.includes('✅')||l.includes('[+]')?'ok':l.includes('❌')||l.includes('[-]')?'err':l.includes('⚠️')?'warn':'';
      return `<div class="log-line ${cls}">${l}</div>`;
    }).join('');
  });
}

