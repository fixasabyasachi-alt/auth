/* React Bits <AnimatedContent /> Component (Vanilla JS + GSAP ScrollTrigger Port) */
(function () {
  const WIPES = {
    up: 'linear-gradient(to top, #000 calc(var(--ac-wipe) * 140% - 40%), transparent calc(var(--ac-wipe) * 140%))',
    down: 'linear-gradient(to bottom, #000 calc(var(--ac-wipe) * 140% - 40%), transparent calc(var(--ac-wipe) * 140%))',
    left: 'linear-gradient(to left, #000 calc(var(--ac-wipe) * 140% - 40%), transparent calc(var(--ac-wipe) * 140%))',
    right: 'linear-gradient(to right, #000 calc(var(--ac-wipe) * 140% - 40%), transparent calc(var(--ac-wipe) * 140%))',
    center:
      'radial-gradient(farthest-corner at 50% 50%, #000 calc(var(--ac-wipe) * 140% - 40%), transparent calc(var(--ac-wipe) * 140%))'
  };

  let pluginRegistered = false;
  function ensureGsap() {
    if (typeof window.gsap === 'undefined') return false;
    if (!pluginRegistered && typeof window.ScrollTrigger !== 'undefined') {
      window.gsap.registerPlugin(window.ScrollTrigger);
      pluginRegistered = true;
    }
    return true;
  }

  function animateFallback(el, opts) {
    const targets = opts.stagger > 0 && el.children.length ? Array.from(el.children) : [el];
    const axis = opts.direction === 'horizontal' ? 'X' : 'Y';
    const sign = opts.reverse ? -1 : 1;
    const dist = opts.distance * sign;

    targets.forEach((t, idx) => {
      t.style.opacity = String(opts.animateOpacity ? opts.initialOpacity : 1);
      t.style.transform = `translate${axis}(${dist}px) scale(${opts.scale})`;
      if (opts.blur > 0) t.style.filter = `blur(${opts.blur}px)`;
      t.style.transition = `transform ${opts.duration}s cubic-bezier(0.22,1,0.36,1) ${opts.delay + idx * opts.stagger}s, opacity ${opts.duration}s ease ${opts.delay + idx * opts.stagger}s, filter ${opts.duration}s ease ${opts.delay + idx * opts.stagger}s`;
    });

    const play = () => {
      targets.forEach(t => {
        t.style.opacity = '1';
        t.style.transform = 'none';
        t.style.filter = 'none';
      });
      setTimeout(() => {
        targets.forEach(t => {
          t.style.transition = '';
          t.style.transform = '';
          t.style.filter = '';
        });
      }, (opts.duration + opts.delay + targets.length * opts.stagger) * 1000 + 80);
    };

    if (opts.trigger === 'mount') {
      requestAnimationFrame(() => requestAnimationFrame(play));
      return;
    }

    const io = new IntersectionObserver(entries => {
      if (entries.some(e => e.isIntersecting)) {
        play();
        if (opts.once) io.disconnect();
      }
    }, { threshold: opts.threshold });
    io.observe(el);
  }

  function mountAnimatedContent(el, rawOpts) {
    if (!el || el.dataset.acMounted) return;
    el.dataset.acMounted = '1';

    const opts = Object.assign({
      distance: 80,
      direction: 'vertical',
      reverse: false,
      duration: 0.8,
      ease: 'power3.out',
      initialOpacity: 0,
      animateOpacity: true,
      scale: 1,
      blur: 0,
      rotate: 0,
      tilt: 0,
      wipe: 'none',
      threshold: 0.1,
      delay: 0,
      stagger: 0,
      staggerFrom: 'start',
      trigger: 'scroll',
      once: true,
      scrub: false
    }, rawOpts || {});

    el.style.visibility = 'visible';

    if (!ensureGsap()) {
      animateFallback(el, opts);
      return;
    }

    const gsap = window.gsap;
    const targets = opts.stagger > 0 && el.children.length ? Array.from(el.children) : [el];
    const horizontal = opts.direction === 'horizontal';
    const axis = horizontal ? 'x' : 'y';
    const sign = opts.reverse ? -1 : 1;
    const mask = WIPES[opts.wipe];

    const from = {
      [axis]: opts.distance * sign,
      scale: opts.scale,
      opacity: opts.animateOpacity ? opts.initialOpacity : 1
    };
    const to = {
      [axis]: 0,
      scale: 1,
      opacity: 1,
      duration: opts.duration,
      ease: opts.ease
    };

    if (opts.blur > 0) {
      from.filter = `blur(${opts.blur}px)`;
      to.filter = 'blur(0px)';
    }
    if (opts.rotate) {
      from.rotation = opts.rotate * sign;
      to.rotation = 0;
    }
    if (opts.tilt) {
      const tiltAxis = horizontal ? 'rotationY' : 'rotationX';
      from[tiltAxis] = horizontal ? -opts.tilt * sign : opts.tilt * sign;
      to[tiltAxis] = 0;
      from.transformPerspective = 900;
      to.transformPerspective = 900;
    }
    if (mask) {
      gsap.set(targets, { maskImage: mask, webkitMaskImage: mask });
      from['--ac-wipe'] = 0;
      to['--ac-wipe'] = 1;
    }
    if (opts.stagger > 0) {
      to.stagger = { each: opts.stagger, from: opts.staggerFrom };
    }

    const settle = () => {
      if (opts.scrub) return;
      gsap.set(targets, {
        clearProps: mask ? 'filter,transform,maskImage,webkitMaskImage' : 'filter,transform'
      });
    };

    const tl = gsap.timeline({
      paused: true,
      onComplete: settle
    });
    tl.fromTo(targets, from, to, opts.scrub ? 0 : Math.max(opts.delay, 0));

    if (opts.trigger === 'mount' || typeof window.ScrollTrigger === 'undefined') {
      tl.play();
      return;
    }

    const start = `top ${(1 - opts.threshold) * 100}%`;
    if (opts.scrub) {
      window.ScrollTrigger.create({
        trigger: el,
        start,
        end: `top ${Math.max((1 - opts.threshold) * 100 - 45, 5)}%`,
        scrub: opts.scrub === true ? true : Math.max(Number(opts.scrub) || 0, 0.01),
        animation: tl
      });
      return;
    }

    window.ScrollTrigger.create({
      trigger: el,
      start,
      once: opts.once,
      onEnter: () => tl.play(),
      onLeaveBack: opts.once
        ? undefined
        : () => {
            if (mask) gsap.set(targets, { maskImage: mask, webkitMaskImage: mask });
            tl.reverse();
          }
    });
  }

  function applyAnimatedContent(scope) {
    const root = scope || document;
    root.querySelectorAll('[data-animated-content]').forEach(el => {
      const ds = el.dataset;
      mountAnimatedContent(el, {
        distance: ds.distance !== undefined ? Number(ds.distance) : 80,
        direction: ds.direction || 'vertical',
        reverse: ds.reverse === 'true',
        duration: ds.duration !== undefined ? Number(ds.duration) : 0.8,
        ease: ds.ease || 'power3.out',
        blur: ds.blur !== undefined ? Number(ds.blur) : 0,
        scale: ds.scale !== undefined ? Number(ds.scale) : 1,
        tilt: ds.tilt !== undefined ? Number(ds.tilt) : 0,
        wipe: ds.wipe || 'none',
        threshold: ds.threshold !== undefined ? Number(ds.threshold) : 0.1,
        delay: ds.delay !== undefined ? Number(ds.delay) : 0,
        stagger: ds.stagger !== undefined ? Number(ds.stagger) : 0,
        staggerFrom: ds.staggerFrom || 'start',
        trigger: ds.trigger || 'scroll',
        once: ds.once !== 'false'
      });
    });
  }

  window.AnimatedContentInit = applyAnimatedContent;
  window.mountAnimatedContent = mountAnimatedContent;

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => applyAnimatedContent());
  } else {
    applyAnimatedContent();
  }
})();
