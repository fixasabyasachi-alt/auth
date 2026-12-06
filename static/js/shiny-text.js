/* React Bits <ShinyText /> Component (Vanilla JS Port) */
(function () {
  const EASINGS = {
    linear: t => t,
    smooth: t => 0.5 - Math.cos(Math.PI * t) / 2,
    snappy: t => (t < 0.5 ? 16 * Math.pow(t, 5) : 1 - Math.pow(-2 * t + 2, 5) / 2)
  };
  const TRIGGERS = ['loop', 'hover', 'view'];
  const FALLOFF = [0, 0.2, 0.4, 0.6, 0.8, 1];
  const clamp = (value, min, max) => Math.min(max, Math.max(min, value));

  let paint = null;
  const parseColor = value => {
    if (typeof document === 'undefined') return null;
    if (!paint) paint = document.createElement('canvas').getContext('2d');
    if (!paint) return null;
    paint.fillStyle = '#000000';
    paint.fillStyle = value;
    const resolved = String(paint.fillStyle);
    if (resolved.startsWith('#')) {
      return [1, 3, 5].map(i => parseInt(resolved.slice(i, i + 2), 16)).concat(1);
    }
    const parts = resolved.match(/[\d.]+/g);
    if (!parts || parts.length < 3) return null;
    return [Number(parts[0]), Number(parts[1]), Number(parts[2]), parts.length > 3 ? Number(parts[3]) : 1];
  };

  const blend = (from, to, amount) => {
    const channel = (a, b) =>
      Math.round(Math.pow(Math.pow(a / 255, 2.2) * (1 - amount) + Math.pow(b / 255, 2.2) * amount, 1 / 2.2) * 255);
    const alpha = from[3] * (1 - amount) + to[3] * amount;
    if (alpha <= 0) return 'rgba(0, 0, 0, 0)';
    const weigh = (a, b) => (a * from[3] * (1 - amount) + b * to[3] * amount) / alpha;
    const r = from[3] === to[3] ? channel(from[0], to[0]) : Math.round(weigh(from[0], to[0]));
    const g = from[3] === to[3] ? channel(from[1], to[1]) : Math.round(weigh(from[1], to[1]));
    const b = from[3] === to[3] ? channel(from[2], to[2]) : Math.round(weigh(from[2], to[2]));
    return `rgba(${r}, ${g}, ${b}, ${Math.round(alpha * 1000) / 1000})`;
  };

  function mountShinyText(targetEl, opts) {
    if (!targetEl || targetEl.dataset.shinyMounted) return;
    targetEl.dataset.shinyMounted = '1';

    // Always mount inside an inline <span> so block/flex layout and pill backgrounds on targetEl stay intact
    let root = targetEl;
    if (targetEl.tagName !== 'SPAN' || getComputedStyle(targetEl).backgroundColor !== 'rgba(0, 0, 0, 0)') {
      const text = targetEl.textContent;
      if (!text || !text.trim()) return;
      const span = document.createElement('span');
      span.textContent = text;
      targetEl.textContent = '';
      targetEl.appendChild(span);
      root = span;
      root.dataset.shinyMounted = '1';
    }

    const s = Object.assign({
      color: '#d4d4d8',
      shineColor: '#ffffff',
      speed: 2.2,
      delay: 0.4,
      angle: 120,
      shineWidth: 42,
      softness: 0.8,
      bands: 1,
      glow: 0,
      direction: 'left',
      easing: 'smooth',
      trigger: 'hover',
      yoyo: false,
      followPointer: false,
      pauseOnHover: false,
      disabled: false
    }, opts || {});

    const settings = {
      color: s.color,
      shineColor: s.shineColor,
      speed: Math.max(0.1, Number(s.speed)),
      delay: Math.max(0, Number(s.delay)),
      angle: Number(s.angle),
      shineWidth: clamp(Number(s.shineWidth), 2, 200),
      softness: clamp(Number(s.softness), 0, 1),
      bands: clamp(Math.round(Number(s.bands)), 1, 3),
      glow: clamp(Number(s.glow), 0, 1),
      sign: s.direction === 'right' ? 1 : -1,
      ease: EASINGS[s.easing] ?? EASINGS.smooth,
      trigger: TRIGGERS.includes(s.trigger) ? s.trigger : 'loop',
      yoyo: Boolean(s.yoyo),
      followPointer: Boolean(s.followPointer),
      pauseOnHover: Boolean(s.pauseOnHover),
      disabled: Boolean(s.disabled)
    };

    root.classList.add('shiny-text');
    root.style.backgroundImage = `linear-gradient(${settings.color}, ${settings.color})`;

    let glowEl = null;
    if (settings.glow > 0) {
      glowEl = document.createElement('span');
      glowEl.className = 'shiny-text__glow';
      glowEl.setAttribute('aria-hidden', 'true');
      glowEl.textContent = root.textContent;
      root.appendChild(glowEl);
    }

    const base = parseColor(settings.color);
    const shine = parseColor(settings.shineColor);
    const clear = shine ? [shine[0], shine[1], shine[2], 0] : null;

    const state = {
      pos: null,
      vel: 0,
      phase: 'idle',
      from: 0,
      to: 0,
      start: 0,
      duration: 1,
      resume: 0,
      flip: false,
      inside: false,
      target: 0,
      visible: true,
      seen: false
    };

    let raf = 0;
    let timer = 0;
    let last = 0;

    const extent = () => settings.shineWidth / 2 + (settings.bands - 1) * settings.shineWidth * 1.3 + 2;
    const entry = () => (settings.sign > 0 ? -extent() : 100 + extent());
    const exit = () => (settings.sign > 0 ? 100 + extent() : -extent());
    const nearest = () => (state.target < 50 ? -extent() : 100 + extent());

    const gradient = (pos, fill) => {
      const half = settings.shineWidth / 2;
      const core = half * (1 - settings.softness);
      const fade = half - core;
      const stops = [];
      for (let band = 0; band < settings.bands; band++) {
        const center = pos - settings.sign * band * settings.shineWidth * 1.3;
        const strength = 1 - band * 0.28;
        for (const side of [-1, 1]) {
          for (const f of FALLOFF) {
            const at = center + side * (core + fade * (1 - f));
            const amount = f * f * (3 - 2 * f) * strength;
            stops.push([at, amount]);
          }
        }
      }
      stops.sort((a, b) => a[0] - b[0]);
      const list = stops.map(([at, amount]) => `${blend(fill, shine, amount)} ${at.toFixed(2)}%`);
      return `linear-gradient(${settings.angle}deg, ${blend(fill, shine, 0)} 0%, ${list.join(', ')}, ${blend(fill, shine, 0)} 100%)`;
    };

    const draw = () => {
      if (!base || !shine) {
        root.style.backgroundImage = `linear-gradient(${settings.color}, ${settings.color})`;
        return;
      }
      if (state.pos === null || settings.disabled) {
        root.style.backgroundImage = `linear-gradient(${settings.color}, ${settings.color})`;
        if (glowEl) glowEl.style.backgroundImage = 'none';
        return;
      }
      root.style.backgroundImage = gradient(state.pos, base);
      if (glowEl && clear) {
        glowEl.style.backgroundImage = gradient(state.pos, clear);
        glowEl.style.opacity = String(settings.glow);
      }
    };

    const sweep = (from, to, now) => {
      const span = Math.abs(exit() - entry()) || 1;
      state.phase = 'sweep';
      state.from = from;
      state.to = to;
      state.start = now;
      state.duration = settings.speed * 1000 * Math.max(0.15, Math.abs(to - from) / span);
    };

    const wake = () => {
      if (raf || !root.isConnected) return;
      window.clearTimeout(timer);
      timer = 0;
      last = performance.now();
      raf = requestAnimationFrame(tick);
    };

    const tick = now => {
      raf = 0;
      if (!root.isConnected) return;
      if (last && (now - last) < 75) {
        raf = requestAnimationFrame(tick);
        return;
      }
      const dt = Math.min(0.05, Math.max(0, (now - last) / 1000));
      last = now;
      if (settings.disabled) {
        state.pos = null;
        state.phase = 'idle';
        draw();
        return;
      }
      const following = settings.followPointer && state.inside;
      if (following) {
        if (state.pos === null) state.pos = nearest();
        const stiffness = 220;
        state.vel += ((state.target - state.pos) * stiffness - state.vel * 2 * Math.sqrt(stiffness)) * dt;
        state.pos += state.vel * dt;
        state.phase = 'follow';
        draw();
        raf = requestAnimationFrame(tick);
        return;
      }
      if (state.phase === 'follow') {
        state.vel = 0;
        sweep(state.pos ?? nearest(), nearest(), now);
      }
      if (state.phase === 'sweep') {
        if (settings.pauseOnHover && state.inside) {
          state.start += dt * 1000;
          raf = requestAnimationFrame(tick);
          return;
        }
        const t = clamp((now - state.start) / state.duration, 0, 1);
        state.pos = state.from + (state.to - state.from) * settings.ease(t);
        draw();
        if (t < 1) {
          raf = requestAnimationFrame(tick);
          return;
        }
        if (settings.trigger !== 'loop') {
          state.phase = 'idle';
          state.pos = null;
          draw();
          return;
        }
        state.phase = 'wait';
        state.resume = now + settings.delay * 1000;
      }
      if (state.phase === 'wait') {
        if (!state.visible) return;
        if (now < state.resume) {
          window.clearTimeout(timer);
          timer = window.setTimeout(wake, state.resume - now);
          return;
        }
        if (settings.yoyo) {
          state.flip = !state.flip;
          sweep(state.flip ? exit() : entry(), state.flip ? entry() : exit(), now);
        } else {
          sweep(entry(), exit(), now);
        }
        raf = requestAnimationFrame(tick);
        return;
      }
      if (state.phase === 'idle' && settings.trigger === 'loop' && state.visible) {
        state.flip = false;
        sweep(entry(), exit(), now);
        raf = requestAnimationFrame(tick);
      }
    };

    const observer = new IntersectionObserver(entries => {
      state.visible = entries.some(item => item.isIntersecting);
      if (state.visible) wake();
    });
    observer.observe(root);

    draw();
    wake();
  }

  // Auto-apply ShinyText across headings, brands, titles, and text elements
  const RULES = [
    { selector: '.brand-highlight, .wm-brand', color: '#ef233c', shineColor: '#ffffff', speed: 3.2, delay: 2.2, glow: 0, trigger: 'loop' },
    { selector: '.wm-prefix', color: '#94a3b8', shineColor: '#ffffff', speed: 2.8, delay: 1.5, trigger: 'hover' },
    { selector: '.ah-feat-label', color: '#ef233c', shineColor: '#ffd6de', speed: 2.4, delay: 0.8, trigger: 'hover' },
    { selector: '.tag', color: '#e2e8f0', shineColor: '#ffffff', speed: 2.4, delay: 0.8, trigger: 'hover' },
    { selector: '.ah-title-main, .ah-feat-title, .ah-cta-title, .ah-dev-name, .docs-header h1, .wrap h1, .brand-title, .ap-page-title, .ap-sb-logo-name, .ap-section-hdr h2', color: '#e2e8f0', shineColor: '#ffffff', speed: 2.6, delay: 0.8, trigger: 'hover' },
    { selector: '.ah-feat-name, .ap-card h3, .card h2, .ap-card strong', color: '#cbd5e1', shineColor: '#ffffff', speed: 2.8, delay: 1.0, trigger: 'hover' },
    { selector: '.ah-sub, .sub, .login-heading, .ah-feat-desc, .ah-cta-sub, .ap-section-hdr p, .ap-stat-lbl', color: '#94a3b8', shineColor: '#f8fafc', speed: 3.2, delay: 1.2, trigger: 'hover' },
    { selector: '.nav-brand, .footer-brand, .brand span', color: '#d4d4d8', shineColor: '#ffffff', speed: 2.6, delay: 1.0, trigger: 'hover' },
    { selector: '.nav-links a, .ap-nav-item span', color: '#cbd5e1', shineColor: '#ffffff', speed: 2.8, delay: 1.0, trigger: 'hover' },
    { selector: '.stat-num, .ap-stat-val', color: '#e2e8f0', shineColor: '#ffffff', speed: 2.4, delay: 0.8, trigger: 'hover' }
  ];

  function applyShinyText(scope) {
    const root = scope || document;
    // Wrap plain text inside .nav-brand / .footer-brand safely if it has <em>
    root.querySelectorAll('.nav-brand, .footer-brand, .brand span').forEach(el => {
      if (el.dataset.shinyWrapped) return;
      el.dataset.shinyWrapped = '1';
      el.childNodes.forEach(node => {
        if (node.nodeType === 3 && node.textContent.trim()) {
          const sp = document.createElement('span');
          sp.textContent = node.textContent;
          node.replaceWith(sp);
          mountShinyText(sp, { color: '#e2e8f0', shineColor: '#ffffff', speed: 2.3, delay: 0.4 });
        }
      });
      const em = el.querySelector('em');
      if (em) mountShinyText(em, { color: '#ef233c', shineColor: '#ffd6de', speed: 2.0, delay: 0.4 });
    });

    RULES.forEach(rule => {
      if (rule.selector.includes('.nav-brand')) return;
      root.querySelectorAll(rule.selector).forEach(el => {
        // Skip if element contains nested block/SVG elements that would break background-clip:text
        if (el.querySelector('svg, img, input, button')) return;
        mountShinyText(el, rule);
      });
    });
  }

  window.ShinyTextInit = applyShinyText;
  window.mountShinyText = mountShinyText;

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => applyShinyText());
  } else {
    applyShinyText();
  }
})();
