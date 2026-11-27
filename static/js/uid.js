// ── UID actions ──
function openAddModal() { document.getElementById('add-modal').classList.remove('hidden'); }

async function submitAdd() {
  const uid  = document.getElementById('add-uid').value.trim();
  const days = parseInt(document.getElementById('add-days').value) || 30;
  const bs   = document.getElementById('add-bluestack').classList.contains('on');
  if (!uid) { toast('UID is required', 'error'); return; }

  const name = document.getElementById('add-name')?.value?.trim() || '';
  const body = { uid, days, bluestack: bs };
  if (name) body.name = name;
  const res = await apiFetch('/api/uid/add', 'POST', body);
  if (res.success) {
    toast(`UID ${uid} registered!`, 'success');
    closeModal('add-modal');
    document.getElementById('add-uid').value = '';
    if (currentPage === 'dashboard') await renderDashboard();
  } else {
    toast(res.message || 'Failed to add UID', 'error');
  }
}

async function removeUID(uid) {
  if (!confirm(`Remove UID ${uid}?`)) return;
  const res = await apiFetch('/api/uid/remove', 'POST', {uid});
  if (res.success) {
    toast(`UID ${uid} removed`, 'success');
    document.getElementById(`uid-row-${uid}`)?.remove();
    uidsData = uidsData.filter(u => u.uid !== uid);
  } else {
    toast(res.message || 'Failed', 'error');
  }
}

async function deleteAll() {
  if (!confirm('Delete ALL registered UIDs? This cannot be undone.')) return;
  let count = 0;
  for (const u of uidsData) {
    const res = await apiFetch('/api/uid/remove', 'POST', {uid: u.uid});
    if (res.success) count++;
  }
  toast(`Removed ${count} UIDs`, 'success');
  if (currentPage === 'dashboard') await renderDashboard();
}

function copyApiKey() {
  const val = document.getElementById('apikey-display').value;
  navigator.clipboard.writeText(val);
  toast('API key copied!', 'success');
}

