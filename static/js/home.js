/* ── 144FPS MOMENTUM SMOOTH SCROLL ENGINE ─────────────────── */
(function initButterSmoothScroll() {
  let isScrolling = false;
  let targetY = window.pageYOffset || document.documentElement.scrollTop;
  let currentY = targetY;
  const ease = 0.082; // 144Hz silky inertia damping
  let rafId = null;

  function getMaxScroll() {
    return Math.max(
      document.body.scrollHeight,
      document.documentElement.scrollHeight,
      document.body.offsetHeight,
      document.documentElement.offsetHeight
    ) - window.innerHeight;
  }

  function onWheel(e) {
    const modal = document.getElementById('trial-modal');
    if (e.ctrlKey || (modal && modal.style.display === 'flex')) return;
    
    e.preventDefault();

    let delta = e.deltaY;
    if (e.deltaMode === 1) delta *= 35;
    else if (e.deltaMode === 2) delta *= window.innerHeight;
    
    targetY += delta * 1.1;
    targetY = Math.max(0, Math.min(targetY, getMaxScroll()));

    if (!isScrolling) {
      isScrolling = true;
      currentY = window.pageYOffset || document.documentElement.scrollTop;
      update();
    }
  }

  function update() {
    const diff = targetY - currentY;
    currentY += diff * ease;

    if (Math.abs(diff) < 0.4) {
      currentY = targetY;
      window.scrollTo(0, Math.round(currentY));
      isScrolling = false;
      return;
    }

    window.scrollTo(0, currentY);
    rafId = requestAnimationFrame(update);
  }

  window.addEventListener('scroll', () => {
    if (!isScrolling) {
      targetY = window.pageYOffset || document.documentElement.scrollTop;
      currentY = targetY;
    }
  }, { passive: true });

  window.addEventListener('wheel', onWheel, { passive: false });

  window.smoothScrollTo = function(targetElement, offset = -64) {
    if (!targetElement) return;
    const rect = targetElement.getBoundingClientRect();
    const newTarget = (window.pageYOffset || document.documentElement.scrollTop) + rect.top + offset;
    targetY = Math.max(0, Math.min(newTarget, getMaxScroll()));
    if (!isScrolling) {
      isScrolling = true;
      currentY = window.pageYOffset || document.documentElement.scrollTop;
      update();
    }
  };
})();

// Navbar scroll effect
const navbar = document.getElementById('navbar');
window.addEventListener('scroll', () => {
  navbar?.classList.toggle('scrolled', window.scrollY > 40);
}, { passive: true });

// Mobile menu toggle
const mobileMenuBtn = document.getElementById('mobile-menu-btn');
const mobileMenu = document.getElementById('mobile-menu');
if (mobileMenuBtn && mobileMenu) {
  mobileMenuBtn.addEventListener('click', (e) => {
    e.stopPropagation();
    mobileMenuBtn.classList.toggle('active');
    mobileMenu.classList.toggle('open');
  });

  // Close when clicking any link inside mobile menu
  mobileMenu.querySelectorAll('a').forEach(link => {
    link.addEventListener('click', () => {
      mobileMenuBtn.classList.remove('active');
      mobileMenu.classList.remove('open');
    });
  });

  // Close when clicking outside navbar
  document.addEventListener('click', (e) => {
    if (!navbar.contains(e.target)) {
      mobileMenuBtn.classList.remove('active');
      mobileMenu.classList.remove('open');
    }
  });
}

// Smooth scroll for anchor links (desktop & mobile)
document.querySelectorAll('a[href^="#"]').forEach(a => {
  a.addEventListener('click', e => {
    const href = a.getAttribute('href');
    if (!href || href === '#' || href === '#!') return;
    const target = document.querySelector(href);
    if (target) {
      e.preventDefault();
      if (window.smoothScrollTo) {
        window.smoothScrollTo(target, -64);
      } else {
        target.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    }
  });
});

let globalConfig = {};

// ── Notice banner ───────────────────────────────────────────
async function loadNotice() {
  try {
    const res = await fetch('/api/site/config');
    const data = await res.json();
    globalConfig = data;

    // Notice banner
    if (data.notice_active && data.notice) {
      const bar = document.getElementById('notice-bar');
      const txt = document.getElementById('notice-text');
      if (bar && txt) { txt.textContent = data.notice; bar.classList.remove('hidden'); }
    }

    // Hero character image
    const heroImg = document.getElementById('hero-char-img');
    const heroFallback = document.getElementById('hero-logo-fallback');
    const heroInner = document.getElementById('hero-inner');
    if (data.hero_image && heroImg) {
      heroImg.src = data.hero_image;
      heroImg.style.display = '';
      if (heroFallback) heroFallback.style.display = 'none';
      if (heroInner) heroInner.classList.add('has-image');
    }

    // Hero title & subtitle (optional)
    const titleEl = document.getElementById('hero-title-text');
    const subEl   = document.getElementById('hero-sub-text');
    if (titleEl && data.hero_title && data.hero_title !== 'Welcome to SynDex Official') {
      titleEl.innerHTML = data.hero_title;
    }
    if (subEl && data.hero_subtitle && data.hero_subtitle !== 'High-Performance Gaming Panels & Secure Bypass Services') {
      subEl.innerHTML = data.hero_subtitle;
    }

  } catch (_) {}
}

// ── Online count + visitor stats ───────────────────────────
async function loadOnlineCount() {
  try {
    const res = await fetch('/api/stats/visitors');
    const data = await res.json();
    if (data.success) {
      const online = data.online || 0;
      const total = data.total_visitors || 0;
      // Online badge in navbar
      const els = [document.getElementById('online-count'), document.getElementById('stat-online')];
      els.forEach(el => { if (el) el.textContent = online; });
      // Total visitors stat (if element exists)
      const totalEl = document.getElementById('stat-total-visitors');
      if (totalEl) totalEl.textContent = total >= 1000 ? (total/1000).toFixed(1)+'K' : total;
    }
  } catch (_) {
    // fallback
    const els = [document.getElementById('online-count'), document.getElementById('stat-online')];
    els.forEach(el => { if (el) el.textContent = '—'; });
  }
}

// ── Products rendering ──────────────────────────────────────
function badgeClass(color) {
  return { green: 'badge-green', gold: 'badge-gold', red: 'badge-red', blue: 'badge-blue' }[color] || 'badge-green';
}

function buildWaUrl(msg) {
  // Prefer the direct custom link if set
  const directLink = globalConfig.whatsapp_link || '';
  const num = (globalConfig.whatsapp || '').replace(/\D/g, '');
  const encoded = msg ? encodeURIComponent(msg) : '';

  if (directLink) {
    // Append text param — handle whether link already has query params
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

function buildProductCard(p) {
  const isPopular = !!p.is_popular;
  const origBdt = p.original_price_bdt || 0;
  const origUsd = p.original_price_usd || 0;

  // Calculate save %
  let savePercent = 0;
  if (origBdt && p.price_bdt && origBdt > p.price_bdt) {
    savePercent = Math.round((1 - p.price_bdt / origBdt) * 100);
  } else if (origUsd && p.price_usd && origUsd > p.price_usd) {
    savePercent = Math.round((1 - p.price_usd / origUsd) * 100);
  }

  // Price display
  const priceMain = p.price_bdt ? `<span class="pc-currency">BDT</span> <span class="pc-amount">${p.price_bdt}</span><span class="pc-period">/m</span>`
    : p.price_usd ? `<span class="pc-currency">$</span><span class="pc-amount">${p.price_usd}</span><span class="pc-period">/m</span>` : '';

  const origPrice = origBdt ? `<span class="pc-orig">BDT ${origBdt}</span>` : origUsd ? `<span class="pc-orig">$${origUsd}</span>` : '';
  const saveBadge = savePercent > 0 ? `<span class="pc-save">${savePercent}% Save</span>` : '';

  const badge = p.badge ? `<div class="pc-top-badge pc-badge-${p.badge_color||'green'}">${escHtml(p.badge)}</div>` : '';

  const featuresHTML = (p.features || []).map(f => `<li>${escHtml(f)}</li>`).join('');
  const waUrl = buildWaUrl(p.whatsapp_msg || `Hi, I want to buy ${p.name}`);

  return `
  <div class="product-card${isPopular ? ' product-card-popular' : ''}">
    ${isPopular ? `<div class="pc-popular-banner">
      <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/></svg>
      Most Popular
    </div>` : ''}
    ${badge}
    <div class="pc-body">
      <div class="pc-name">${escHtml(p.name)}</div>
      <div class="pc-price-row">
        ${priceMain}
      </div>
      ${(origPrice || saveBadge) ? `<div class="pc-orig-row">${origPrice}${saveBadge}</div>` : ''}
      <a href="${waUrl}" target="_blank" rel="noopener" class="pc-buy-btn${isPopular ? ' pc-buy-popular' : ''}">
        <svg viewBox="0 0 32 32" width="16" height="16" fill="currentColor"><path d="M16 0C7.163 0 0 7.163 0 16c0 2.824.738 5.476 2.032 7.782L0 32l8.468-2.003A15.94 15.94 0 0016 32c8.837 0 16-7.163 16-16S24.837 0 16 0zm7.29 22.371c-.4-.2-2.366-1.166-2.732-1.3-.366-.133-.633-.2-.9.2s-1.033 1.3-1.266 1.566c-.233.267-.466.3-.866.1s-1.682-.62-3.2-1.975c-1.183-1.053-1.982-2.355-2.215-2.755-.233-.4-.025-.617.175-.816.18-.18.4-.466.6-.7.2-.233.267-.4.4-.666.133-.267.067-.5-.033-.7s-.9-2.164-1.233-2.964c-.324-.78-.656-.672-.9-.685l-.766-.013c-.267 0-.7.1-1.067.5S7.7 11.7 7.7 13.7s1.433 3.832 1.633 4.098c.2.267 2.82 4.306 6.832 6.037.954.413 1.699.658 2.278.843.956.305 1.826.262 2.514.159.768-.115 2.366-.968 2.7-1.9.333-.932.333-1.732.233-1.9s-.366-.267-.766-.467z"/></svg>
        Purchase via WhatsApp
      </a>
      <div class="pc-renew">Lifetime Same Renewal Price</div>
      <ul class="pc-features">${featuresHTML}</ul>
      <button class="pc-see-more" onclick="toggleFeatures(this)">See all features ↓</button>
    </div>
  </div>`;
}

function whatsappSVG() {
  return `<svg viewBox="0 0 32 32" xmlns="http://www.w3.org/2000/svg"><path d="M16 0C7.163 0 0 7.163 0 16c0 2.824.738 5.476 2.032 7.782L0 32l8.468-2.003A15.94 15.94 0 0016 32c8.837 0 16-7.163 16-16S24.837 0 16 0zm0 29.333a13.275 13.275 0 01-6.782-1.857l-.486-.291-4.98 1.178 1.237-4.866-.32-.513A13.285 13.285 0 012.667 16C2.667 8.637 8.637 2.667 16 2.667S29.333 8.637 29.333 16 23.363 29.333 16 29.333zm7.29-9.968c-.4-.2-2.366-1.166-2.732-1.3-.366-.133-.633-.2-.9.2s-1.033 1.3-1.266 1.566c-.233.267-.466.3-.866.1s-1.682-.62-3.2-1.975c-1.183-1.053-1.982-2.355-2.215-2.755-.233-.4-.025-.617.175-.816.18-.18.4-.466.6-.7.2-.233.267-.4.4-.666.133-.267.067-.5-.033-.7s-.9-2.164-1.233-2.964c-.324-.78-.656-.672-.9-.685l-.766-.013c-.267 0-.7.1-1.067.5S7.7 11.7 7.7 13.7s1.433 3.832 1.633 4.098c.2.267 2.82 4.306 6.832 6.037.954.413 1.699.658 2.278.843.956.305 1.826.262 2.514.159.768-.115 2.366-.968 2.7-1.9.333-.932.333-1.732.233-1.9s-.366-.267-.766-.467z"/></svg>`;
}

async function loadProducts() {
  const grid = document.getElementById('products-grid');
  if (!grid) return;
  try {
    const res = await fetch('/api/products');
    const data = await res.json();
    if (data.success && data.data.length) {
      grid.innerHTML = data.data.map(buildProductCard).join('');
      truncateFeatures();
    } else {
      grid.innerHTML = '<div class="loading-spinner">No products available yet.</div>';
    }
  } catch (e) {
    grid.innerHTML = '<div class="loading-spinner">Failed to load products.</div>';
  }
}

function escHtml(s) {
  return String(s)
    .replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

// Check if client is logged in — update nav button
async function checkClientSession() {
  try {
    const res = await fetch('/api/client/me');
    const data = await res.json();
    const btn = document.getElementById('nav-client-btn');
    if (data.success && btn) {
      btn.textContent = 'My Dashboard';
      btn.href = '/client';
    }
  } catch (_) {}
}

// ── Trial Modal ─────────────────────────────────────────────
async function openTrialModal(e) {
  if (e) e.preventDefault();
  const modal = document.getElementById('trial-modal');
  const loading = document.getElementById('trial-modal-loading');
  const activeDiv = document.getElementById('trial-modal-active');
  const buyDiv = document.getElementById('trial-modal-buy');

  // Show modal with loading
  modal.style.display = 'flex';
  loading.style.display = 'block';
  activeDiv.style.display = 'none';
  buyDiv.style.display = 'none';

  try {
    const res = await fetch('/api/free/portal/active').then(r => r.json());
    loading.style.display = 'none';

    if (res.success && res.active) {
      const descEl = document.getElementById('trial-modal-desc');
      const linkEl = document.getElementById('trial-modal-link');
      if (descEl) descEl.textContent = `${res.title || 'Free Trial'} — ${res.days || 3} days free bypass access`;
      if (linkEl) linkEl.href = res.url;
      activeDiv.style.display = 'block';
    } else {
      const waEl = document.getElementById('trial-modal-wa');
      if (waEl) {
        const waUrl = buildWaUrl('Hi! I want to purchase a SynDex bypass subscription. Please help me.');
        waEl.href = waUrl;
      }
      buyDiv.style.display = 'block';
    }
  } catch (_) {
    loading.style.display = 'none';
    buyDiv.style.display = 'block';
  }
}

function closeTrialModal() {
  const modal = document.getElementById('trial-modal');
  if (modal) modal.style.display = 'none';
}

// Close modal on backdrop click
document.addEventListener('click', function(e) {
  const modal = document.getElementById('trial-modal');
  if (modal && e.target === modal) closeTrialModal();
});

// Close on Escape key
document.addEventListener('keydown', function(e) {
  if (e.key === 'Escape') closeTrialModal();
});

function typeHtml(element, html, speed, callback) {
  let i = 0;
  element.innerHTML = "";
  function step() {
    if (i < html.length) {
      if (html[i] === '<') {
        let tagEnd = html.indexOf('>', i);
        if (tagEnd !== -1) {
          i = tagEnd + 1;
        } else {
          i++;
        }
      } else {
        i++;
      }
      element.innerHTML = html.substring(0, i);
      setTimeout(step, speed);
    } else {
      if (callback) callback();
    }
  }
  step();
}

// Init
(async () => {
  await loadNotice(); // Fetch notice and config first
  await Promise.all([loadOnlineCount(), loadProducts(), checkClientSession()]);
  // Refresh online count every 30 seconds
  setInterval(loadOnlineCount, 30000);

  function runIntroPipeline() {
    // 1. Hands animation finishes (1.8s)
    setTimeout(() => {
      document.body.classList.add('intro-completed');

      // 2. Start typing the title
      const titleEl = document.getElementById('hero-title-text');
      const finalTitleHtml = titleEl ? titleEl.innerHTML : '';
      if (titleEl) {
        titleEl.style.opacity = '1';
        typeHtml(titleEl, finalTitleHtml, 25, () => {
          // 3. Title done! Start typing subtitle & fade in actions/stats
          const subEl = document.getElementById('hero-sub-text');
          const finalSubHtml = subEl ? subEl.innerHTML : '';
          if (subEl) {
            subEl.style.opacity = '1';

            const badge = document.querySelector('.hero-badge');
            const actions = document.querySelector('.hero-actions');
            if (badge) badge.classList.add('visible');
            if (actions) actions.classList.add('visible');

            typeHtml(subEl, finalSubHtml, 12, () => {
              // 4. Subtitle done! Slide down the navbar & fade-in character image
              const navbar = document.getElementById('navbar');
              if (navbar) navbar.classList.add('visible');
              
              const imgWrap = document.getElementById('hero-image-wrap');
              if (imgWrap) imgWrap.classList.add('visible');
            });
          } else {
            const navbar = document.getElementById('navbar');
            if (navbar) navbar.classList.add('visible');
            const imgWrap = document.getElementById('hero-image-wrap');
            if (imgWrap) imgWrap.classList.add('visible');
          }
        });
      } else {
        const navbar = document.getElementById('navbar');
        if (navbar) navbar.classList.add('visible');
        const imgWrap = document.getElementById('hero-image-wrap');
        if (imgWrap) imgWrap.classList.add('visible');
        
        const badge = document.querySelector('.hero-badge');
        const actions = document.querySelector('.hero-actions');
        if (badge) badge.classList.add('visible');
        if (actions) actions.classList.add('visible');
      }
    }, 1800);
  }

  // Smooth fade-out & slide-up scroll listener for hands background
  const handsContainer = document.getElementById('hands-container');
  window.addEventListener('scroll', () => {
    if (handsContainer && document.body.classList.contains('intro-completed')) {
      let scrollY = window.scrollY;
      let opacity = 1 - (scrollY / 350);
      if (opacity < 0) opacity = 0;
      if (opacity > 1) opacity = 1;
      
      let translateY = -scrollY * 0.45;
      
      handsContainer.style.opacity = opacity;
      handsContainer.style.transform = `translate3d(0, ${translateY}px, 0)`;
      handsContainer.style.visibility = (opacity === 0) ? 'hidden' : 'visible';
    }
  });

  function initHeroParticles() {
    const canvas = document.getElementById('hero-particles');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    
    let width = 0;
    let height = 0;
    
    const particles = [];
    const particleCount = 120; // dense field matching reference
    
    class Particle {
      constructor() {
        this.reset();
        this.y = Math.random() * (height || window.innerHeight);
      }
      
      reset() {
        const w = width || canvas.offsetWidth || window.innerWidth;
        const h = height || canvas.offsetHeight || window.innerHeight;
        this.x = Math.random() * w;
        this.y = h + 20; // start below fold
        
        const rand = Math.random();
        if (rand < 0.65) {
          // Small, sharp, foreground particles (in focus)
          this.radius = 0.5 + Math.random() * 1.0;
          this.speedX = -0.15 + Math.random() * 0.3;
          this.speedY = -0.2 - Math.random() * 0.35;
          this.maxOpacity = 0.35 + Math.random() * 0.45;
          this.isBokeh = false;
        } else if (rand < 0.9) {
          // Medium, soft-focus particles
          this.radius = 1.6 + Math.random() * 2.0;
          this.speedX = -0.1 + Math.random() * 0.2;
          this.speedY = -0.12 - Math.random() * 0.22;
          this.maxOpacity = 0.22 + Math.random() * 0.28;
          this.isBokeh = true;
        } else {
          // Large, out-of-focus background bokeh particles
          this.radius = 3.8 + Math.random() * 4.2;
          this.speedX = -0.06 + Math.random() * 0.12;
          this.speedY = -0.06 - Math.random() * 0.1;
          this.maxOpacity = 0.14 + Math.random() * 0.16;
          this.isBokeh = true;
        }
        
        this.opacity = Math.random() * this.maxOpacity;
        this.minOpacity = 0.04;
        this.opacitySpeed = 0.001 + Math.random() * 0.003;
        this.opacityDirection = Math.random() > 0.5 ? 1 : -1;
        
        // Wobble/drift wave
        this.wobbleSpeed = 0.002 + Math.random() * 0.006;
        this.wobbleValue = Math.random() * Math.PI * 2;
      }
      
      update(dt = 1) {
        this.wobbleValue += this.wobbleSpeed * dt;
        this.x += (this.speedX + Math.sin(this.wobbleValue) * 0.12) * dt;
        this.y += this.speedY * dt;
        
        // Twinkling fade in/out animation
        this.opacity += this.opacitySpeed * this.opacityDirection * dt;
        if (this.opacity > this.maxOpacity) {
          this.opacity = this.maxOpacity;
          this.opacityDirection = -1;
        } else if (this.opacity < this.minOpacity) {
          this.opacity = this.minOpacity;
          this.opacityDirection = 1;
        }
        
        const w = width || canvas.offsetWidth || window.innerWidth;
        if (this.y < -20 || this.x < -20 || this.x > w + 20) {
          this.reset();
        }
      }
      
      draw() {
        if (this.opacity <= 0) return;
        
        if (this.isBokeh) {
          const grad = ctx.createRadialGradient(
            this.x, this.y, 0,
            this.x, this.y, this.radius
          );
          grad.addColorStop(0, `rgba(200, 16, 46, ${this.opacity})`);
          grad.addColorStop(0.3, `rgba(200, 16, 46, ${this.opacity * 0.5})`);
          grad.addColorStop(1, 'rgba(200, 16, 46, 0)');
          
          ctx.fillStyle = grad;
          ctx.beginPath();
          ctx.arc(this.x, this.y, this.radius, 0, Math.PI * 2);
          ctx.fill();
        } else {
          ctx.fillStyle = `rgba(200, 16, 46, ${this.opacity})`;
          ctx.beginPath();
          ctx.arc(this.x, this.y, this.radius, 0, Math.PI * 2);
          ctx.fill();
        }
      }
    }
    
    for (let i = 0; i < particleCount; i++) {
      particles.push(new Particle());
    }
    
    let lastTime = performance.now();
    function animate(currentTime = performance.now()) {
      const currentWidth = canvas.offsetWidth;
      const currentHeight = canvas.offsetHeight;
      if (canvas.width !== currentWidth || canvas.height !== currentHeight) {
        width = canvas.width = currentWidth || window.innerWidth;
        height = canvas.height = currentHeight || window.innerHeight;
      }
      
      const dt = Math.min((currentTime - lastTime) / 16.667, 2.0);
      lastTime = currentTime;

      ctx.clearRect(0, 0, width, height);
      
      for (let i = 0; i < particles.length; i++) {
        const p = particles[i];
        p.update(dt);
        p.draw();
      }
      requestAnimationFrame(animate);
    }
    
    requestAnimationFrame(animate);
  }

  // Initialize particles immediately
  initHeroParticles();

  if (document.readyState === 'loading') {
    window.addEventListener('DOMContentLoaded', runIntroPipeline);
  } else {
    runIntroPipeline();
  }
})();

function toggleFeatures(btn) {
  const ul = btn.previousElementSibling;
  if (!ul) return;
  const isExpanded = ul.classList.contains('expanded');
  if (!isExpanded) {
    ul.classList.add('expanded');
    btn.innerHTML = 'See less ▲';
  } else {
    ul.classList.remove('expanded');
    btn.innerHTML = 'See all features ▼';
  }
}

// Hide "See all features" button if product has 4 or fewer items
function truncateFeatures() {
  document.querySelectorAll('.pc-features').forEach(ul => {
    const items = ul.querySelectorAll('li');
    const btn = ul.nextElementSibling;
    if (btn && items.length <= 4) {
      btn.style.display = 'none';
    }
  });
}

// FAQ Accordion Toggle
function toggleFaq(element) {
  const isActive = element.classList.contains('active');
  document.querySelectorAll('.faq-item').forEach(item => {
    item.classList.remove('active');
  });
  if (!isActive) {
    element.classList.add('active');
  }
}

