/* ELITE AUTH — Instant Link Prefetcher & Low-Bandwidth Speed Booster */
(function () {
  'use strict';
  try {
    var conn = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
    var slow = conn && (conn.saveData || /2g/i.test(conn.effectiveType || ''));
    if (slow) {
      window.__ELITE_LOW_BW = true;
      document.documentElement.classList.add('elite-low-bw');
    }
  } catch (_) {}

  var prefetched = {};
  function isUnsafePrefetchPath(p) {
    if (!p || p === '/' || p === '/login' || p === '/register' || p === '/logout') return true;
    if (p.indexOf('/dashboard') === 0 || p.indexOf('/auth') === 0 || p.indexOf('/api/') === 0) return true;
    return false;
  }

  function prefetchUrl(href) {
    if (!href || prefetched[href]) return;
    try {
      var u = new URL(href, window.location.origin);
      if (u.origin !== window.location.origin) return;
      if (u.pathname === window.location.pathname) return;
      if (isUnsafePrefetchPath(u.pathname)) return;
      prefetched[href] = true;
      var l = document.createElement('link');
      l.rel = 'prefetch';
      l.as = 'document';
      l.href = u.pathname + u.search;
      document.head.appendChild(l);
    } catch (_) {}
  }

  function warmNav() {
    if (window.location.pathname.indexOf('/dashboard') === 0) return;
    var handler = function (ev) {
      var a = ev.target && ev.target.closest ? ev.target.closest('a[href]') : null;
      if (a) prefetchUrl(a.href);
    };
    document.addEventListener('pointerenter', handler, { capture: true, passive: true });
    document.addEventListener('touchstart', handler, { capture: true, passive: true });

    // Background idle prefetch ONLY for read-only public pages (never /login or /register!)
    if (!window.__ELITE_LOW_BW) {
      var core = ['/docs', '/integrate', '/status', '/security'];
      var run = function () {
        for (var i = 0; i < core.length; i++) prefetchUrl(core[i]);
      };
      if (window.requestIdleCallback) window.requestIdleCallback(run, { timeout: 1200 });
      else setTimeout(run, 600);
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', warmNav, { once: true });
  } else {
    warmNav();
  }
})();
