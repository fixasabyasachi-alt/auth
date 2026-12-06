/* React Bits <StarBorder /> Component (Vanilla JS Port) */
(function () {
  const HOVERS = ['lap', 'brighten', 'reveal', 'none'];
  const BLEED = 48;
  const LAP = 0.9;
  const TAU = Math.PI * 2;
  const WHITE = [255, 255, 255];

  const clamp = (value, min, max) => Math.min(max, Math.max(min, value));
  const wrap = (value, total) => ((value % total) + total) % total;
  const ease = t => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(2 - 2 * t, 3) / 2);
  const mix = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
  const rgba = (rgb, alpha) =>
    `rgba(${Math.round(rgb[0])}, ${Math.round(rgb[1])}, ${Math.round(rgb[2])}, ${clamp(alpha, 0, 1).toFixed(3)})`;

  let colorContext = null;
  const toRgb = color => {
    colorContext = colorContext ?? document.createElement('canvas').getContext('2d');
    if (!colorContext) return WHITE;
    colorContext.fillStyle = '#000000';
    colorContext.fillStyle = color;
    const value = String(colorContext.fillStyle);
    if (value.startsWith('#')) {
      const hex = parseInt(value.slice(1, 7), 16);
      return [(hex >> 16) & 255, (hex >> 8) & 255, hex & 255];
    }
    const parts = value.match(/[\d.]+/g)?.map(Number) ?? WHITE;
    return [parts[0], parts[1], parts[2]];
  };

  const outline = (width, height, radius) => {
    const r = Math.max(0, Math.min(radius, width / 2, height / 2));
    const arc = (Math.PI * r) / 2;
    const across = Math.max(0, width - 2 * r);
    const down = Math.max(0, height - 2 * r);
    const segments = [
      { length: across, x: r, y: 0, dx: 1, dy: 0, angle: null },
      { length: arc, x: width - r, y: r, dx: 0, dy: 0, angle: -Math.PI / 2 },
      { length: down, x: width, y: r, dx: 0, dy: 1, angle: null },
      { length: arc, x: width - r, y: height - r, dx: 0, dy: 0, angle: 0 },
      { length: across, x: width - r, y: height, dx: -1, dy: 0, angle: null },
      { length: arc, x: r, y: height - r, dx: 0, dy: 0, angle: Math.PI / 2 },
      { length: down, x: 0, y: height - r, dx: 0, dy: -1, angle: null },
      { length: arc, x: r, y: r, dx: 0, dy: 0, angle: Math.PI }
    ];
    return {
      r,
      segments,
      total: Math.max(1, segments.reduce((sum, seg) => sum + seg.length, 0))
    };
  };

  const pointAt = (shape, distance, point) => {
    let s = wrap(distance, shape.total);
    for (const segment of shape.segments) {
      if (segment.length > 0 && s <= segment.length) {
        if (segment.angle === null) {
          point.x = segment.x + segment.dx * s;
          point.y = segment.y + segment.dy * s;
          point.nx = segment.dy;
          point.ny = -segment.dx;
        } else {
          const angle = segment.angle + s / shape.r;
          point.nx = Math.cos(angle);
          point.ny = Math.sin(angle);
          point.x = segment.x + point.nx * shape.r;
          point.y = segment.y + point.ny * shape.r;
        }
        return point;
      }
      s -= segment.length;
    }
    return point;
  };

  const project = (shape, px, py) => {
    let best = Infinity;
    let found = 0;
    let offset = 0;
    shape.segments.forEach(segment => {
      if (segment.length > 0) {
        let s = 0;
        let x = 0;
        let y = 0;
        if (segment.angle === null) {
          s = clamp((px - segment.x) * segment.dx + (py - segment.y) * segment.dy, 0, segment.length);
          x = segment.x + segment.dx * s;
          y = segment.y + segment.dy * s;
        } else {
          let angle = wrap(Math.atan2(py - segment.y, px - segment.x) - segment.angle, TAU);
          if (angle > Math.PI / 2) angle = angle > Math.PI * 1.25 ? 0 : Math.PI / 2;
          s = angle * shape.r;
          x = segment.x + Math.cos(segment.angle + angle) * shape.r;
          y = segment.y + Math.sin(segment.angle + angle) * shape.r;
        }
        const distance = (px - x) ** 2 + (py - y) ** 2;
        if (distance < best) {
          best = distance;
          found = offset + s;
        }
      }
      offset += segment.length;
    });
    return found;
  };

  function mountStarBorder(root, opts) {
    if (!root || root.dataset.starBorderMounted) return;
    root.dataset.starBorderMounted = '1';

    const raw = Object.assign({
      color: '#ff6b81',
      trailColor: '#ef233c',
      duration: 4,
      thickness: 1.2,
      radius: 12,
      trailLength: 0.32,
      stars: 1,
      glow: 0.65,
      sparkle: true,
      direction: 'clockwise',
      hover: 'lap',
      clickPulse: true,
      track: 'rgba(255, 255, 255, 0.14)'
    }, opts || {});

    const s = {
      light: false,
      color: raw.color,
      trailColor: raw.trailColor || raw.color,
      duration: Math.max(0.3, Number(raw.duration)),
      thickness: Math.max(0.5, Number(raw.thickness)),
      radius: Math.max(0, Number(raw.radius)),
      trailLength: clamp(Number(raw.trailLength), 0, 1),
      stars: clamp(Math.round(Number(raw.stars)), 1, 6),
      glow: clamp(Number(raw.glow), 0, 1),
      sparkle: Boolean(raw.sparkle),
      direction: raw.direction === 'counterclockwise' ? -1 : 1,
      hover: HOVERS.includes(raw.hover) ? raw.hover : 'lap',
      clickPulse: Boolean(raw.clickPulse)
    };

    root.classList.add('star-border');
    root.style.setProperty('--star-border-radius', `${s.radius}px`);
    root.style.setProperty('--star-border-thickness', `${s.thickness}px`);
    root.style.setProperty('--star-border-track', raw.track);

    const canvas = document.createElement('canvas');
    canvas.className = 'star-border__light';
    canvas.setAttribute('aria-hidden', 'true');
    root.prepend(canvas);

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const point = { x: 0, y: 0, nx: 0, ny: -1 };
    const state = {
      width: 0,
      height: 0,
      dpr: 1,
      phase: Math.random() * 100,
      velocity: 0,
      motion: 0,
      lap: -1,
      time: 0,
      reveal: 1,
      boost: 0,
      flash: 0,
      emit: 0,
      hovered: false,
      focused: false,
      pointerX: 0,
      pointerY: 0,
      visible: true
    };
    const pulses = [];
    const dust = [];
    const colors = { head: toRgb(s.color), tail: toRgb(s.trailColor) };
    let raf = 0;
    let last = performance.now();
    let resizePending = false;

    const applyMeasure = () => {
      state.width = root.offsetWidth;
      state.height = root.offsetHeight;
      state.dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.max(1, Math.round((state.width + BLEED * 2) * state.dpr));
      canvas.height = Math.max(1, Math.round((state.height + BLEED * 2) * state.dpr));
    };

    const wake = () => {
      if (raf || !root.isConnected || !state.visible) return;
      last = performance.now();
      raf = requestAnimationFrame(frame);
    };

    const measure = () => {
      resizePending = true;
      wake();
    };

    const local = event => {
      const rect = root.getBoundingClientRect();
      const scaleX = rect.width ? state.width / rect.width : 1;
      const scaleY = rect.height ? state.height / rect.height : 1;
      return [(event.clientX - rect.left) * scaleX, (event.clientY - rect.top) * scaleY];
    };

    const shapeFor = () =>
      outline(
        Math.max(1, state.width - s.thickness),
        Math.max(1, state.height - s.thickness),
        s.radius - s.thickness / 2
      );

    const stroke = (x1, y1, x2, y2, width, style) => {
      ctx.lineWidth = width;
      ctx.strokeStyle = style;
      ctx.beginPath();
      ctx.moveTo(x1, y1);
      ctx.lineTo(x2, y2);
      ctx.stroke();
    };

    const drawTrail = (cfg, shape, head, length, sign, intensity, tip = true) => {
      if (length < 0.5 || intensity <= 0) return;
      const steps = clamp(Math.ceil(length / 2), 2, 90);
      pointAt(shape, head, point);
      let px = point.x;
      let py = point.y;
      for (let i = 1; i <= steps; i++) {
        pointAt(shape, head - sign * length * (i / steps), point);
        const u = 1 - (i - 0.5) / steps;
        const fade = u * u * intensity;
        let tone = mix(colors.tail, colors.head, u);
        tone = mix(tone, WHITE, Math.pow(u, 6) * 0.65);
        ctx.lineCap = tip && i === 1 ? 'round' : 'butt';
        stroke(px, py, point.x, point.y, 2 + 6 * cfg.glow, rgba(tone, fade * 0.2 * cfg.glow));
        stroke(px, py, point.x, point.y, cfg.thickness, rgba(tone, fade));
        px = point.x;
        py = point.y;
      }
    };

    const drawHead = (cfg, x, y, intensity, twinkle) => {
      if (intensity <= 0) return;
      const tone = colors.head;
      const reach = 12 + 40 * cfg.glow;
      const bloom = ctx.createRadialGradient(x, y, 0, x, y, reach);
      const strength = 0.4 * cfg.glow * intensity;
      bloom.addColorStop(0, rgba(tone, strength));
      bloom.addColorStop(0.2, rgba(tone, strength * 0.4));
      bloom.addColorStop(0.5, rgba(tone, strength * 0.1));
      bloom.addColorStop(1, rgba(tone, 0));
      ctx.fillStyle = bloom;
      ctx.fillRect(x - reach, y - reach, reach * 2, reach * 2);
      if (!cfg.sparkle) return;

      const size = 1 + cfg.thickness * 0.6;
      const core = ctx.createRadialGradient(x, y, 0, x, y, size * 2.2);
      core.addColorStop(0, rgba(WHITE, intensity));
      core.addColorStop(0.4, rgba(mix(tone, WHITE, 0.5), intensity * 0.9));
      core.addColorStop(1, rgba(tone, 0));
      ctx.fillStyle = core;
      ctx.beginPath();
      ctx.arc(x, y, size * 2.2, 0, TAU);
      ctx.fill();

      const spike = (3 + 4 * cfg.glow + cfg.thickness * 1.5) * twinkle;
      const horizontal = ctx.createLinearGradient(x - spike, y, x + spike, y);
      horizontal.addColorStop(0, rgba(tone, 0));
      horizontal.addColorStop(0.5, rgba(WHITE, intensity * 0.95));
      horizontal.addColorStop(1, rgba(tone, 0));
      stroke(x - spike, y, x + spike, y, 1, horizontal);
      const vertical = ctx.createLinearGradient(x, y - spike, x, y + spike);
      vertical.addColorStop(0, rgba(tone, 0));
      vertical.addColorStop(0.5, rgba(WHITE, intensity * 0.95));
      vertical.addColorStop(1, rgba(tone, 0));
      stroke(x, y - spike, x, y + spike, 1, vertical);
    };

    const spawnDust = (x, y, nx, ny, speed) => {
      if (dust.length > 48) return;
      const push = 3 + Math.random() * 10;
      const drift = (Math.random() - 0.5) * 8;
      dust.push({
        x: x + nx * (Math.random() * 3 - 1),
        y: y + ny * (Math.random() * 3 - 1),
        vx: nx * push - ny * drift - speed * -ny * 0.04,
        vy: ny * push + nx * drift - speed * nx * 0.04,
        age: 0,
        life: 0.35 + Math.random() * 0.5,
        size: 0.45 + Math.random() * 0.7,
        seed: Math.random() * TAU
      });
    };

    const draw = (cfg, shape) => {
      const activeCfg = state.boost > 0.001 ? { ...cfg, glow: Math.min(1.5, cfg.glow + 0.4 * state.boost) } : cfg;
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      if (state.width < 2 || state.height < 2) return;
      const offset = (BLEED + activeCfg.thickness / 2) * state.dpr;
      ctx.setTransform(state.dpr, 0, 0, state.dpr, offset, offset);
      ctx.globalCompositeOperation = 'lighter';
      ctx.lineCap = 'butt';

      const total = shape.total;
      const spacing = total / activeCfg.stars;
      const speed = Math.abs(state.motion);
      const sign = state.motion >= 0 ? 1 : -1;
      const span = activeCfg.trailLength * activeCfg.duration;
      const length = Math.min(speed * span, spacing * 0.92, total * 0.6);
      const intensity = state.reveal * (1 + 0.4 * state.boost + 0.6 * state.flash);

      const ring = state.flash * 0.32 + state.boost * state.reveal * 0.12;
      if (ring > 0.005) {
        ctx.lineWidth = activeCfg.thickness + 2 * activeCfg.glow;
        ctx.strokeStyle = rgba(colors.head, ring);
        ctx.beginPath();
        ctx.roundRect(
          0,
          0,
          Math.max(1, state.width - activeCfg.thickness),
          Math.max(1, state.height - activeCfg.thickness),
          Math.max(0, shape.r)
        );
        ctx.stroke();
      }

      for (let i = 0; i < activeCfg.stars; i++) {
        const head = state.phase + i * spacing;
        drawTrail(activeCfg, shape, head, length, sign, Math.min(1, intensity));
      }

      pulses.forEach(pulse => {
        const progress = pulse.age / 0.65;
        const fade = Math.pow(1 - progress, 2);
        const travel = (total / 2) * (1 - Math.pow(1 - Math.min(1, pulse.age / 0.5), 2));
        const tail = Math.min(travel, total * 0.16);
        [1, -1].forEach(way => {
          const front = pulse.origin + way * travel;
          drawTrail(activeCfg, shape, front, tail, way, fade);
          pointAt(shape, front, point);
          drawHead(activeCfg, point.x, point.y, fade * 0.8, 0.8);
        });
      });

      for (let i = 0; i < activeCfg.stars; i++) {
        pointAt(shape, state.phase + i * spacing, point);
        const twinkle = 0.82 + 0.18 * Math.sin(state.time * 6.1 + i * 2.3) * Math.sin(state.time * 2.7 + i);
        drawHead(activeCfg, point.x, point.y, Math.min(1.3, intensity), twinkle);
      }

      dust.forEach(mote => {
        const left = 1 - mote.age / mote.life;
        const shimmer = 0.45 + 0.55 * Math.sin(state.time * 20 + mote.seed);
        const alpha = left * shimmer * state.reveal * 0.9;
        if (alpha <= 0.01) return;
        ctx.fillStyle = rgba(mix(colors.tail, WHITE, 0.6), alpha);
        ctx.beginPath();
        ctx.arc(mote.x, mote.y, mote.size * (0.6 + 0.4 * left), 0, TAU);
        ctx.fill();
      });
    };

    const frame = now => {
      raf = 0;
      if (resizePending) {
        resizePending = false;
        applyMeasure();
      }
      if (!root.isConnected) return;
      if (last && (now - last) < 50) {
        raf = requestAnimationFrame(frame);
        return;
      }
      const dt = Math.min(0.05, Math.max(0.001, (now - last) / 1000));
      last = now;
      state.time += dt;

      const shape = shapeFor();
      const total = shape.total;
      const spacing = total / s.stars;
      const engaged = state.hovered || state.focused;
      const cruise = (s.direction * total) / s.duration;

      const revealTarget = s.hover === 'reveal' && !engaged ? 0 : 1;
      state.reveal += (revealTarget - state.reveal) * (1 - Math.exp(-dt / (revealTarget > state.reveal ? 0.16 : 0.45)));
      const boostTarget = s.hover === 'brighten' && engaged ? 1 : 0;
      state.boost += (boostTarget - state.boost) * (1 - Math.exp(-dt / (boostTarget > state.boost ? 0.18 : 0.5)));
      state.flash *= Math.exp(-dt / 0.22);

      state.velocity += (cruise - state.velocity) * (1 - Math.exp(-dt / 0.45));
      let extra = 0;
      if (state.lap >= 0) {
        const before = ease(Math.min(1, state.lap / LAP));
        state.lap += dt;
        extra = (ease(Math.min(1, state.lap / LAP)) - before) * total * s.direction;
        if (state.lap >= LAP) state.lap = -1;
      }
      state.motion = state.velocity + extra / dt;
      state.phase = wrap(state.phase + state.velocity * dt + extra, total);

      const pace = Math.abs(state.motion) / Math.max(1, Math.abs(total / s.duration));
      if (s.sparkle && state.reveal > 0.05) {
        state.emit += dt * (2 + 6 * Math.min(2, pace)) * s.stars;
        while (state.emit > 1) {
          state.emit -= 1;
          pointAt(shape, state.phase + Math.floor(Math.random() * s.stars) * spacing, point);
          spawnDust(point.x, point.y, point.nx, point.ny, state.motion);
        }
      }
      for (let i = dust.length - 1; i >= 0; i--) {
        const mote = dust[i];
        mote.age += dt;
        mote.x += mote.vx * dt;
        mote.y += mote.vy * dt;
        mote.vx *= Math.exp(-dt * 2.2);
        mote.vy *= Math.exp(-dt * 2.2);
        if (mote.age >= mote.life) dust.splice(i, 1);
      }
      for (let i = pulses.length - 1; i >= 0; i--) {
        pulses[i].age += dt;
        if (pulses[i].age >= 0.65) pulses.splice(i, 1);
      }

      draw(s, shape);

      const keepAnimating = state.visible && (state.hovered || state.focused || state.lap >= 0 || pulses.length > 0 || dust.length > 0);
      if (keepAnimating) raf = requestAnimationFrame(frame);
      else last = 0;
    };

    const onEnter = event => {
      [state.pointerX, state.pointerY] = local(event);
      state.hovered = true;
      if (s.hover === 'lap' && state.lap < 0) state.lap = 0;
      wake();
    };
    const onLeave = () => {
      state.hovered = false;
      wake();
    };
    const pulse = origin => {
      if (!s.clickPulse) return;
      pulses.push({ origin, age: 0 });
      if (pulses.length > 4) pulses.shift();
      state.flash = 1;
      wake();
    };
    const onDown = event => {
      if (event.button !== 0 && event.pointerType === 'mouse') return;
      const [x, y] = local(event);
      pulse(project(shapeFor(), x - s.thickness / 2, y - s.thickness / 2));
    };

    const resizeObserver = new ResizeObserver(measure);
    resizeObserver.observe(root);
    const visibility = new IntersectionObserver(entries => {
      state.visible = entries.some(entry => entry.isIntersecting);
      if (state.visible) wake();
    });
    visibility.observe(root);
    root.addEventListener('pointerenter', onEnter);
    root.addEventListener('pointerleave', onLeave);
    root.addEventListener('pointerdown', onDown);
    measure();
  }

  function applyStarBorders(scope) {
    const root = scope || document;
    const targets = [
      { selector: '.btn-hero-primary, .btn-admin-login, .btn-submit, .ap-btn-primary, .btn:not(.ghost)', color: '#ffffff', trailColor: '#ff4d6d', radius: 12, glow: 0.25, sparkle: false, hover: 'reveal' },
      { selector: '.btn-hero-outline, .btn-client-login, .ap-btn-ghost, .btn.ghost', color: '#ff6b81', trailColor: '#ffffff', radius: 12, glow: 0.2, sparkle: false, hover: 'reveal' },
      { selector: '.ap-btn-danger', color: '#ff4d6d', trailColor: '#ef4444', radius: 10, glow: 0.2, sparkle: false, hover: 'reveal' }
    ];
    targets.forEach(cfg => {
      root.querySelectorAll(cfg.selector).forEach(el => {
        if (el.classList.contains('ap-btn-sm')) {
          mountStarBorder(el, { ...cfg, radius: 10, duration: 3.4, glow: 0.5 });
        } else if (el.classList.contains('btn-client-login') || el.classList.contains('btn-admin-login')) {
          mountStarBorder(el, { ...cfg, radius: 999, duration: 4 });
        } else {
          mountStarBorder(el, cfg);
        }
      });
    });
  }

  window.StarBorderInit = applyStarBorders;
  window.mountStarBorder = mountStarBorder;

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => applyStarBorders());
  } else {
    applyStarBorders();
  }
})();
