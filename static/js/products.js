/** Products management (super admin only). */

async function renderProducts() {
  const me = await apiFetch('/api/auth/me');
  const isSuper = me.success && me.user?.role === 'super_admin';

  if (!isSuper) {
    document.getElementById('content').innerHTML = `
      <div class="card" style="max-width:520px">
        <div class="card-body empty">
          <p>Only <strong>Super Admin</strong> can configure products listed on the public homepage.</p>
          <p style="margin-top:8px;font-size:12px">Your role: <span class="badge badge-muted">${me.user?.role || 'unknown'}</span></p>
        </div>
      </div>`;
    return;
  }

  const res = await apiFetch('/api/products');
  const products = res.data || [];

  document.getElementById('content').innerHTML = `
    <div class="card">
      <div class="card-header">
        <div>
          <div class="card-title">Homepage Products</div>
          <div class="card-sub">Create and edit gaming products shown on the public homepage.</div>
        </div>
        <button class="btn btn-primary btn-sm" type="button" onclick="openCreateProductModal()">+ Add Product</button>
      </div>
      <div class="card-body" style="padding:0">
        ${products.length === 0 ? '<div class="empty"><p>No products configured yet.</p></div>' : `
          <table class="users-table">
            <thead><tr>
              <th>Image</th><th>Name</th><th>Prices</th><th>Badge</th><th>Features</th><th>Actions</th>
            </tr></thead>
            <tbody>
              ${products.map((p) => `
                <tr>
                  <td>
                    ${p.image_url 
                      ? `<img src="${escapeAttr(p.image_url)}" style="width:36px;height:36px;object-fit:contain;border-radius:4px;border:1px solid var(--border)" />` 
                      : `<div style="width:36px;height:36px;background:var(--bg3);border-radius:4px;display:flex;align-items:center;justify-content:center;color:var(--muted);font-size:10px">No Img</div>`
                    }
                  </td>
                  <td><strong>${escapeHtml(p.name)}</strong></td>
                  <td style="font-size:12px;line-height:1.4">
                    USD: <span style="color:var(--accent)">$${p.price_usd}</span><br/>
                    BDT: <span style="color:var(--gold)">৳${p.price_bdt}</span><br/>
                    INR: <span style="color:var(--blue)">₹${p.price_inr}</span>
                  </td>
                  <td>
                    ${p.badge 
                      ? `<span class="badge" style="background-color:${getBadgeBg(p.badge_color)};color:#fff">${escapeHtml(p.badge)}</span>` 
                      : '<span class="badge badge-muted">None</span>'
                    }
                  </td>
                  <td style="font-size:11px;color:var(--muted);max-width:200px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">
                    ${(p.features || []).join(' · ')}
                  </td>
                  <td style="display:flex;gap:6px;flex-wrap:wrap">
                    <button class="btn btn-ghost btn-sm" type="button" onclick="openEditProductModal('${escapeAttr(p.id)}')">Edit</button>
                    <button class="btn btn-red btn-sm" type="button" onclick="deleteProduct('${escapeAttr(p.id)}')">Delete</button>
                  </td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        `}
      </div>
    </div>
  `;

  ensureProductModal();
}

function getBadgeBg(c) {
  return { red: '#e8322c', gold: '#f5a623', blue: '#0070f3', green: '#00c853', purple: '#8b00dd' }[c] || '#666';
}

function ensureProductModal() {
  if (document.getElementById('product-modal')) return;

  const m = document.createElement('div');
  m.className = 'modal-overlay hidden';
  m.id = 'product-modal';
  m.innerHTML = `
    <div class="modal" style="max-width:560px">
      <div class="modal-header">
        <h3 id="product-modal-title">Add Product</h3>
        <button class="modal-close" type="button" onclick="closeModal('product-modal')">×</button>
      </div>
      <div class="modal-body" style="max-height:80vh;overflow-y:auto">
        <form id="product-form" data-mode="create" onsubmit="submitProductForm(event)">
          <input type="hidden" id="product-id" />
          
          <div class="form-group">
            <label class="form-label" for="product-name">Product Name</label>
            <input class="form-input" id="product-name" required placeholder="e.g. SynDex VIP Bypass (1 Month)" autocomplete="off"/>
          </div>

          <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px">
            <div class="form-group">
              <label class="form-label" for="product-price-usd">Price (USD)</label>
              <input class="form-input" id="product-price-usd" type="number" step="0.01" min="0" required value="10.00"/>
            </div>
            <div class="form-group">
              <label class="form-label" for="product-price-bdt">Price (BDT)</label>
              <input class="form-input" id="product-price-bdt" type="number" step="0.01" min="0" required value="1200.00"/>
            </div>
            <div class="form-group">
              <label class="form-label" for="product-price-inr">Price (INR)</label>
              <input class="form-input" id="product-price-inr" type="number" step="0.01" min="0" required value="850.00"/>
            </div>
          </div>

          <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px">
            <div class="form-group">
              <label class="form-label" for="product-badge">Badge Text (Optional)</label>
              <input class="form-input" id="product-badge" placeholder="e.g. HOT, 20% OFF"/>
            </div>
            <div class="form-group">
              <label class="form-label" for="product-badge-color">Badge Color</label>
              <select class="form-input" id="product-badge-color">
                <option value="green">Green (Normal)</option>
                <option value="red">Red (Danger / Sale)</option>
                <option value="gold">Gold (Popular / VIP)</option>
                <option value="blue">Blue (Info)</option>
                <option value="purple">Purple (Premium)</option>
              </select>
            </div>
          </div>

          <div class="form-group">
            <label class="form-label" for="product-image-url">Image URL</label>
            <input class="form-input" id="product-image-url" placeholder="e.g. https://domain.com/image.png (or blank)"/>
          </div>

          <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px">
            <div class="form-group">
              <label class="form-label" for="product-orig-usd">Original Price USD (strikethrough)</label>
              <input class="form-input" id="product-orig-usd" type="number" step="0.01" min="0" value="0" placeholder="0 = hide"/>
            </div>
            <div class="form-group">
              <label class="form-label" for="product-orig-bdt">Original Price BDT (strikethrough)</label>
              <input class="form-input" id="product-orig-bdt" type="number" step="0.01" min="0" value="0" placeholder="0 = hide"/>
            </div>
          </div>

          <div class="form-group">
            <label class="form-label" style="display:flex;align-items:center;gap:10px;cursor:pointer">
              <input type="checkbox" id="product-is-popular" style="width:15px;height:15px;accent-color:var(--accent)"/>
              ⭐ Mark as "Most Popular" (highlighted card)
            </label>
          </div>

          <div class="form-group">
            <label class="form-label" for="product-whatsapp-msg">WhatsApp Pre-filled Purchase Message</label>
            <input class="form-input" id="product-whatsapp-msg" placeholder="e.g. Hello, I want to purchase SynDex VIP 1 Month"/>
          </div>

          <div class="form-group">
            <label class="form-label" for="product-features">Features list (One per line)</label>
            <textarea class="form-input" id="product-features" rows="5" placeholder="e.g.&#10;Anti-Ban Premium&#10;Works on Android/PC&#10;Instant Activation&#10;24/7 Support" style="font-family:inherit"></textarea>
          </div>

          <button type="submit" class="btn btn-primary" style="width:100%;justify-content:center;margin-top:12px">Save Product</button>
        </form>
      </div>
    </div>
  `;
  document.body.appendChild(m);
}

function openCreateProductModal() {
  ensureProductModal();
  document.getElementById('product-modal-title').textContent = 'Add Product';
  document.getElementById('product-id').value = '';
  document.getElementById('product-name').value = '';
  document.getElementById('product-price-usd').value = '10.00';
  document.getElementById('product-price-bdt').value = '1200.00';
  document.getElementById('product-price-inr').value = '850.00';
  document.getElementById('product-badge').value = '';
  document.getElementById('product-badge-color').value = 'green';
  document.getElementById('product-image-url').value = '';
  document.getElementById('product-orig-usd').value = '0';
  document.getElementById('product-orig-bdt').value = '0';
  document.getElementById('product-is-popular').checked = false;
  document.getElementById('product-whatsapp-msg').value = '';
  document.getElementById('product-features').value = '';
  document.getElementById('product-form').dataset.mode = 'create';
  document.getElementById('product-modal').classList.remove('hidden');
}

async function openEditProductModal(pid) {
  ensureProductModal();
  const res = await apiFetch('/api/products');
  const products = res.data || [];
  const p = products.find((x) => x.id === pid);
  if (!p) {
    toast('Product not found', 'error');
    return;
  }

  document.getElementById('product-modal-title').textContent = 'Edit Product';
  document.getElementById('product-id').value = p.id;
  document.getElementById('product-name').value = p.name;
  document.getElementById('product-price-usd').value = p.price_usd;
  document.getElementById('product-price-bdt').value = p.price_bdt;
  document.getElementById('product-price-inr').value = p.price_inr;
  document.getElementById('product-badge').value = p.badge || '';
  document.getElementById('product-badge-color').value = p.badge_color || 'green';
  document.getElementById('product-image-url').value = p.image_url || '';
  document.getElementById('product-orig-usd').value = p.original_price_usd || 0;
  document.getElementById('product-orig-bdt').value = p.original_price_bdt || 0;
  document.getElementById('product-is-popular').checked = !!p.is_popular;
  document.getElementById('product-whatsapp-msg').value = p.whatsapp_msg || '';
  document.getElementById('product-features').value = (p.features || []).join('\n');
  document.getElementById('product-form').dataset.mode = 'edit';
  document.getElementById('product-modal').classList.remove('hidden');
}

async function submitProductForm(e) {
  e.preventDefault();
  const mode = document.getElementById('product-form').dataset.mode;
  const id = document.getElementById('product-id').value;
  const name = document.getElementById('product-name').value.trim();
  const price_usd = parseFloat(document.getElementById('product-price-usd').value) || 0;
  const price_bdt = parseFloat(document.getElementById('product-price-bdt').value) || 0;
  const price_inr = parseFloat(document.getElementById('product-price-inr').value) || 0;
  const badge = document.getElementById('product-badge').value.trim();
  const badge_color = document.getElementById('product-badge-color').value;
  const image_url = document.getElementById('product-image-url').value.trim();
  const whatsapp_msg = document.getElementById('product-whatsapp-msg').value.trim();
  const featuresStr = document.getElementById('product-features').value;
  const features = featuresStr.split('\n').map((f) => f.strip ? f.strip() : f.trim()).filter((f) => f);

  const payload = {
    name, price_usd, price_bdt, price_inr,
    badge, badge_color, image_url, whatsapp_msg, features,
    original_price_usd: parseFloat(document.getElementById('product-orig-usd').value) || 0,
    original_price_bdt: parseFloat(document.getElementById('product-orig-bdt').value) || 0,
    is_popular: document.getElementById('product-is-popular').checked,
  };

  let res;
  if (mode === 'create') {
    res = await apiFetch('/api/products', 'POST', payload);
  } else {
    res = await apiFetch(`/api/products/${encodeURIComponent(id)}`, 'PATCH', payload);
  }

  toast(res.message || (res.success ? 'Saved product successfully' : 'Failed'), res.success ? 'success' : 'error');
  if (res.success) {
    closeModal('product-modal');
    await renderProducts();
  }
}

async function deleteProduct(pid) {
  if (!confirm('Are you sure you want to delete this product? It will be removed from the public homepage immediately.')) return;
  const res = await apiFetch(`/api/products/${encodeURIComponent(pid)}`, 'DELETE');
  toast(res.message || (res.success ? 'Product deleted' : 'Failed'), res.success ? 'success' : 'error');
  if (res.success) await renderProducts();
}
