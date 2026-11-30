/* React Bits <SpotlightCard /> Component (Vanilla JS Port) */
(function () {
  const SHAPES = ['circle', 'beam'];
  const NOISE =
    "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='160'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='2' stitchTiles='stitch'/%3E%3CfeColorMatrix type='saturate' values='0'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E\")";

  const clamp = (value, min, max) => Math.min(max, Math.max(min, value));

  const falloff = (color, softness) => {
    const soft = clamp(softness, 0, 1);
    const core = Math.pow(1 - soft, 1.5) * 0.85;
    const stop = (alpha, at) =>
      `color-mix(in srgb, ${color} ${(alpha * 100).toFixed(2)}%, transparent) ${(at * 100).toFixed(2)}%`;
    const list = [stop(1, 0)];
    for (let i = 0; i <= 14; i++) {
      const t = core + ((1 - core) * i) / 14;
      const g = (t - core) / Math.max(1e-4, 1 - core);
      const smooth = 1 - g * g * (3 - 2 * g);
      const glow = Math.exp(-4.6 * g * g) * (1 - Math.pow(g, 6));
      list.push(stop(smooth + (glow - smooth) * soft, t));
    }
    return list.join(', ');
  };

  function mountSpotlightCard(root, opts) {
    if (!root || root.dataset.spotlightMounted) return;
    root.dataset.spotlightMounted = '1';

    const raw = Object.assign({
      spotlightColor: '#ff4d6d',
      intensity: 0.2,
      spotlightSize: 280,
      softness: 0.7,
      shape: 'circle',
      borderGlow: 0.75,
      proximity: 90,
      smoothing: 0.3,
      ambient: true,
      flare: true,
      grain: 0.03,
      surface: 'rgba(12, 12, 18, 0.38)',
      border: 'rgba(255, 255, 255, 0.14)',
      shadow: '0 24px 48px -24px rgba(0, 0, 0, 0.6)'
    }, opts || {});

    const s = {
      shape: SHAPES.includes(raw.shape) ? raw.shape : 'circle',
      fill: falloff(raw.spotlightColor, raw.softness),
      edge: falloff(raw.spotlightColor, 1),
      size: Math.max(20, Number(raw.spotlightSize)),
      intensity: clamp(Number(raw.intensity), 0, 1),
      borderGlow: clamp(Number(raw.borderGlow), 0, 1),
      proximity: Math.max(0, Number(raw.proximity)),
      smoothing: clamp(Number(raw.smoothing), 0, 1),
      ambient: Boolean(raw.ambient),
      flare: Boolean(raw.flare),
      grain: clamp(Number(raw.grain), 0, 1)
    };

    root.classList.add('spotlight-card');
    root.style.setProperty('--spotlight-card-surface', raw.surface);
    root.style.setProperty('--spotlight-card-border', raw.border);
    root.style.setProperty('--spotlight-card-shadow', raw.shadow);

    const light = document.createElement('span');
    light.className = 'spotlight-card__light';
    light.setAttribute('aria-hidden', 'true');

    const noise = document.createElement('span');
    noise.className = 'spotlight-card__grain';
    noise.style.backgroundImage = NOISE;
    noise.setAttribute('aria-hidden', 'true');

    const border = document.createElement('span');
    border.className = 'spotlight-card__border';
    border.setAttribute('aria-hidden', 'true');

    const edge = document.createElement('span');
    edge.className = 'spotlight-card__edge';
    edge.setAttribute('aria-hidden', 'true');

    root.prepend(noise);
    root.prepend(light);
    root.appendChild(border);
    root.appendChild(edge);

    const state = { x: 0, y: 0, presence: 0, flare: 0, time: Math.random() * 60, pressed: false, visible: true };
    const pointer = { x: 0, y: 0, active: false };
    const drawn = { light: '', edge: '', noise: '' };
    let focus = null;
    let raf = 0;
    let last = 0;

    const gradient = (size, x, y, stops) => {
      if (s.shape === 'beam') {
        const reach = Math.max(size * 0.6, y + size * 0.55);
        return `radial-gradient(${(size * 0.55).toFixed(1)}px ${reach.toFixed(1)}px at ${x.toFixed(1)}px 0px, ${stops})`;
      }
      return `radial-gradient(circle ${size.toFixed(1)}px at ${x.toFixed(1)}px ${y.toFixed(1)}px, ${stops})`;
    };

    const paint = () => {
      const size = s.size * (1 + 0.2 * state.flare);
      const boost = 1 + 0.7 * state.flare;
      const fill = gradient(size, state.x, state.y, s.fill);
      const rim = gradient(size * 0.6, state.x, s.shape === 'beam' ? 0 : state.y, s.edge);
      if (fill !== drawn.light) {
        drawn.light = fill;
        light.style.background = fill;
      }
      if (rim !== drawn.edge) {
        drawn.edge = rim;
        edge.style.background = rim;
      }
      light.style.opacity = String(Math.min(1, state.presence * s.intensity * boost));
      edge.style.opacity = String(Math.min(1, state.presence * s.borderGlow * boost));
      const grainy = s.grain > 0 ? gradient(size, state.x, state.y, '#000 0%, transparent 100%') : 'none';
      if (grainy !== drawn.noise) {
        drawn.noise = grainy;
        noise.style.webkitMaskImage = grainy;
        noise.style.maskImage = grainy;
      }
      noise.style.opacity = String(state.presence * s.grain);
    };

    const wake = () => {
      if (raf || !root.isConnected) return;
      last = performance.now();
      raf = requestAnimationFrame(tick);
    };

    const tick = now => {
      raf = 0;
      if (!root.isConnected) return;
      const dt = Math.min(0.05, Math.max(0.001, (now - last) / 1000));
      last = now;
      const rect = root.getBoundingClientRect();
      let tx = state.x;
      let ty = state.y;
      let target = 0;
      if (focus && root.contains(focus)) {
        const box = focus.getBoundingClientRect();
        tx = box.left + box.width / 2 - rect.left;
        ty = box.top + box.height / 2 - rect.top;
        target = 1;
      } else if (pointer.active) {
        tx = pointer.x - rect.left;
        ty = pointer.y - rect.top;
        const gap = Math.hypot(Math.max(0, -tx, tx - rect.width), Math.max(0, -ty, ty - rect.height));
        if (gap === 0) target = 1;
        else if (s.proximity > 0) target = Math.pow(Math.max(0, 1 - gap / s.proximity), 2);
      }
      if (target < 0.6 && s.ambient && state.visible) {
        state.time += dt;
        const drift = 0.6 - target;
        tx += (rect.width * (0.5 + 0.34 * Math.sin(state.time * 0.43)) - tx) * (drift / 0.6);
        ty += (rect.height * (0.5 + 0.3 * Math.sin(state.time * 0.61 + 1.3)) - ty) * (drift / 0.6);
        target = 0.6;
      }
      if (state.presence < 0.02 && target > 0 && !s.ambient) {
        state.x = tx;
        state.y = ty;
      }
      const follow = s.smoothing === 0 ? 1 : 1 - Math.exp(-dt / (0.015 + s.smoothing * 0.22));
      state.x += (tx - state.x) * follow;
      state.y += (ty - state.y) * follow;
      const fade = 1 - Math.exp(-dt / (target > state.presence ? 0.1 : 0.32));
      state.presence += (target - state.presence) * fade;
      if (Math.abs(target - state.presence) < 0.002) state.presence = target;
      const press = state.pressed && s.flare ? 1 : 0;
      state.flare += (press - state.flare) * (1 - Math.exp(-dt / (press ? 0.05 : 0.28)));
      if (Math.abs(press - state.flare) < 0.002) state.flare = press;
      paint();
      const moving = Math.abs(tx - state.x) > 0.1 || Math.abs(ty - state.y) > 0.1;
      const settled = !moving && state.presence === target && state.flare === press;
      if (!settled || (s.ambient && state.visible)) raf = requestAnimationFrame(tick);
    };

    const onMove = event => {
      pointer.x = event.clientX;
      pointer.y = event.clientY;
      pointer.active = true;
      if (state.presence > 0 || s.proximity > 0 || root.contains(event.target)) wake();
    };
    const onOut = event => {
      if (event.relatedTarget) return;
      pointer.active = false;
      wake();
    };
    const onDown = event => {
      pointer.x = event.clientX;
      pointer.y = event.clientY;
      pointer.active = true;
      state.pressed = true;
      wake();
    };
    const onUp = event => {
      if (event.pointerType !== 'mouse') pointer.active = false;
      if (!state.pressed && event.pointerType === 'mouse') return;
      state.pressed = false;
      wake();
    };
    const onFocusIn = event => {
      if (!(event.target instanceof Element) || !event.target.matches(':focus-visible')) return;
      focus = event.target;
      wake();
    };
    const onFocusOut = event => {
      if (root.contains(event.relatedTarget)) return;
      focus = null;
      wake();
    };
    const onScroll = () => {
      if (pointer.active || state.presence > 0) wake();
    };

    const observer = new IntersectionObserver(entries => {
      state.visible = entries.some(entry => entry.isIntersecting);
      if (state.visible) wake();
    });
    observer.observe(root);
    window.addEventListener('pointermove', onMove, { passive: true });
    window.addEventListener('pointerup', onUp, { passive: true });
    window.addEventListener('pointercancel', onUp, { passive: true });
    window.addEventListener('scroll', onScroll, { capture: true, passive: true });
    document.addEventListener('pointerout', onOut);
    root.addEventListener('pointerdown', onDown);
    root.addEventListener('focusin', onFocusIn);
    root.addEventListener('focusout', onFocusOut);
    wake();
  }

  function applySpotlightCards(scope) {
    const root = scope || document;
    root.querySelectorAll('[data-spotlight-card]').forEach(el => {
      const ds = el.dataset;
      mountSpotlightCard(el, {
        spotlightColor: ds.spotlightColor || '#ffffff',
        intensity: ds.intensity ? Number(ds.intensity) : 0.15,
        spotlightSize: ds.spotlightSize ? Number(ds.spotlightSize) : (ds.size ? Number(ds.size) : 240),
        softness: ds.softness ? Number(ds.softness) : 0.7,
        shape: ds.shape || 'circle',
        borderGlow: ds.borderGlow ? Number(ds.borderGlow) : 0.6,
        proximity: ds.proximity ? Number(ds.proximity) : 80,
        ambient: ds.ambient === 'true',
        flare: ds.flare !== 'false',
        grain: ds.grain ? Number(ds.grain) : 0
      });
    });
  }

  window.SpotlightCardInit = applySpotlightCards;
  window.mountSpotlightCard = mountSpotlightCard;

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => applySpotlightCards());
  } else {
    applySpotlightCards();
  }
})();
