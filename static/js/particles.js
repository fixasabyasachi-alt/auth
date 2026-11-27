(() => {
  // Particles disabled
  return;
})();

  const DPR = Math.min(2, window.devicePixelRatio || 1);
  let w = 0;
  let h = 0;
  let raf = 0;

  const palette = [
    { r: 255, g: 71, b: 87 },   // red neon
    { r: 59, g: 130, b: 246 },  // blue
    { r: 34, g: 197, b: 94 },   // green
    { r: 168, g: 85, b: 247 },  // purple
  ];

  const state = {
    mouseX: 0,
    mouseY: 0,
    lastMove: 0,
    particles: [],
  };

  function resize() {
    const rect = canvas.getBoundingClientRect();
    w = Math.max(1, Math.floor(rect.width));
    h = Math.max(1, Math.floor(rect.height));
    canvas.width = Math.floor(w * DPR);
    canvas.height = Math.floor(h * DPR);
    canvas.style.width = `${w}px`;
    canvas.style.height = `${h}px`;
    ctx.setTransform(DPR, 0, 0, DPR, 0, 0);

    const target = Math.min(110, Math.max(55, Math.floor((w * h) / 18000)));
    while (state.particles.length < target) state.particles.push(spawn(true));
    while (state.particles.length > target) state.particles.pop();
  }

  function rand(min, max) {
    return min + Math.random() * (max - min);
  }

  function spawn(initial = false) {
    const c = palette[(Math.random() * palette.length) | 0];
    const size = rand(0.8, 2.2);
    const speed = rand(0.08, 0.28);
    return {
      x: initial ? rand(0, w) : rand(-20, w + 20),
      y: initial ? rand(0, h) : rand(-20, h + 20),
      vx: rand(-1, 1) * speed,
      vy: rand(-1, 1) * speed,
      r: size,
      a: rand(0.25, 0.75),
      cr: c.r,
      cg: c.g,
      cb: c.b,
      tw: rand(0.004, 0.012),
      ph: rand(0, Math.PI * 2),
    };
  }

  function step() {
    ctx.clearRect(0, 0, w, h);

    const now = performance.now();
    const useMouse = now - state.lastMove < 1600;
    const mx = state.mouseX;
    const my = state.mouseY;

    for (let i = 0; i < state.particles.length; i++) {
      const p = state.particles[i];

      p.x += p.vx;
      p.y += p.vy;
      p.ph += p.tw;

      if (useMouse) {
        const dx = mx - p.x;
        const dy = my - p.y;
        const d2 = dx * dx + dy * dy;
        if (d2 < 140 * 140) {
          const d = Math.max(1, Math.sqrt(d2));
          const pull = (1 - d / 140) * 0.045;
          p.x += (dx / d) * pull * 10;
          p.y += (dy / d) * pull * 10;
        }
      }

      if (p.x < -40 || p.x > w + 40 || p.y < -40 || p.y > h + 40) {
        state.particles[i] = spawn(false);
        continue;
      }

      const twinkle = 0.55 + Math.sin(p.ph) * 0.25;
      const alpha = p.a * twinkle;

      ctx.beginPath();
      ctx.fillStyle = `rgba(${p.cr},${p.cg},${p.cb},${alpha})`;
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx.fill();
    }

    // subtle connection lines
    for (let i = 0; i < state.particles.length; i++) {
      const a = state.particles[i];
      for (let j = i + 1; j < state.particles.length; j++) {
        const b = state.particles[j];
        const dx = a.x - b.x;
        const dy = a.y - b.y;
        const d2 = dx * dx + dy * dy;
        if (d2 > 120 * 120) continue;
        const t = 1 - Math.sqrt(d2) / 120;
        ctx.strokeStyle = `rgba(255,255,255,${t * 0.05})`;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(a.x, a.y);
        ctx.lineTo(b.x, b.y);
        ctx.stroke();
      }
    }

    raf = requestAnimationFrame(step);
  }

  function onMove(e) {
    const rect = canvas.getBoundingClientRect();
    state.mouseX = (e.clientX ?? 0) - rect.left;
    state.mouseY = (e.clientY ?? 0) - rect.top;
    state.lastMove = performance.now();
  }

  window.addEventListener('resize', resize, { passive: true });
  window.addEventListener('pointermove', onMove, { passive: true });

  resize();
  step();

  document.addEventListener('visibilitychange', () => {
    if (document.hidden) {
      cancelAnimationFrame(raf);
      raf = 0;
    } else if (!raf) {
      step();
    }
  });
})();

