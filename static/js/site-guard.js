/* ELITE AUTH — Client Security & Anti-DevTools Shield */
(function () {
  'use strict';

  var ua = (navigator.userAgent || '');
  if (/(googlebot|bingbot|bingpreview|msnbot|duckduckbot|slurp|yandex|baiduspider|applebot|discordbot|facebookexternalhit|twitterbot)/i.test(ua)) {
    return;
  }

  var LOCK_ID = '__elite_guard_lock__';
  var isLocked = false;
  var originalTitle = document.title;

  /* 1. Framebuster — prevent embedding in iframes/cloners */
  try {
    if (window.top !== window.self) {
      window.top.location = window.self.location;
    }
  } catch (_) {
    try {
      document.documentElement.innerHTML = '';
    } catch (__) {}
  }

  /* 2. Helper: allow typing/copy inside inputs and code blocks */
  function isEditableOrCode(el) {
    if (!el || !el.closest) return false;
    return Boolean(
      el.closest('input, textarea, select, [contenteditable="true"], pre, code, .ap-code, .code-box, .ap-mono, [data-allow-copy]')
    );
  }

  /* 3. Block right-click context menu */
  document.addEventListener('contextmenu', function (e) {
    e.preventDefault();
    e.stopPropagation();
    return false;
  }, true);

  /* 4. Block image / element dragging */
  document.addEventListener('dragstart', function (e) {
    if (!isEditableOrCode(e.target)) {
      e.preventDefault();
      return false;
    }
  }, true);

  /* 5. Block text selection outside form inputs & code snippets */
  document.addEventListener('selectstart', function (e) {
    if (!isEditableOrCode(e.target)) {
      e.preventDefault();
      return false;
    }
  }, true);

  /* 5b. Inject @media print hide rule & disable getDisplayMedia screen-capture API */
  try {
    var ps = document.createElement('style');
    ps.textContent = '@media print{html,body{display:none!important;visibility:hidden!important;opacity:0!important;}}';
    (document.head || document.documentElement).appendChild(ps);
  } catch (_) {}
  try {
    if (navigator.mediaDevices && navigator.mediaDevices.getDisplayMedia) {
      navigator.mediaDevices.getDisplayMedia = function () {
        return Promise.reject(new DOMException('Screen capture is disabled on ELITE AUTH.', 'NotAllowedError'));
      };
    }
  } catch (_) {}

  /* 5c. Temporary privacy blackout curtain on screenshot attempts */
  var curtainTimer = 0;
  function flashScreenshotCurtain() {
    var id = '__elite_ss_curtain__';
    var el = document.getElementById(id);
    if (!el && document.body) {
      el = document.createElement('div');
      el.id = id;
      el.style.cssText = 'position:fixed;inset:0;z-index:2147483646;background:#040307;display:flex;align-items:center;justify-content:center;color:#ff4d6d;font-family:Inter,Outfit,sans-serif;font-weight:800;font-size:18px;letter-spacing:1.2px;text-transform:uppercase;user-select:none;';
      el.innerHTML = '<div style="padding:22px 32px;border:1px solid rgba(239,35,60,0.45);border-radius:16px;background:rgba(16,10,16,0.92);box-shadow:0 20px 60px rgba(0,0,0,0.85);">SCREENSHOT &amp; CAPTURE RESTRICTED — ELITE AUTH</div>';
      document.body.appendChild(el);
    }
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText('ELITE AUTH — Screenshot Restricted').catch(function () {});
      }
    } catch (_) {}
    clearTimeout(curtainTimer);
    curtainTimer = setTimeout(function () {
      var c = document.getElementById(id);
      if (c) c.remove();
    }, 1800);
  }

  /* 6. Block DevTools, View-Source, Save-Page, Print, and Screenshot shortcuts */
  document.addEventListener('keydown', function (e) {
    var key = (e.key || '').toLowerCase();
    var code = e.keyCode || e.which || 0;
    var ctrl = e.ctrlKey || e.metaKey;
    var shift = e.shiftKey;
    var alt = e.altKey;

    var isScreenshot =
      key === 'printscreen' || code === 44 ||
      (e.metaKey && shift && (key === 's' || key === '3' || key === '4' || key === '5'));

    if (isScreenshot) {
      e.preventDefault();
      e.stopPropagation();
      flashScreenshotCurtain();
      return false;
    }

    var blocked =
      code === 123 || key === 'f12' ||                          // F12
      (ctrl && shift && (key === 'i' || key === 'j' || key === 'c' || key === 'k' || key === 'e' || key === 'm')) ||
      (e.metaKey && alt && (key === 'i' || key === 'j' || key === 'c' || key === 'u')) ||
      (ctrl && (key === 'u' || key === 's' || key === 'p'));    // Ctrl+U (source), Ctrl+S (save), Ctrl+P (print)

    if (blocked) {
      e.preventDefault();
      e.stopPropagation();
      e.stopImmediatePropagation();
      if (key === 'p' && ctrl) {
        flashScreenshotCurtain();
      } else if (code === 123 || key === 'f12' || (ctrl && shift && (key === 'i' || key === 'j' || key === 'c'))) {
        triggerLock('Developer shortcut blocked');
      }
      return false;
    }
  }, true);

  document.addEventListener('keyup', function (e) {
    var key = (e.key || '').toLowerCase();
    var code = e.keyCode || e.which || 0;
    if (key === 'printscreen' || code === 44) {
      flashScreenshotCurtain();
    }
  }, true);

  /* 7. Build & enforce Developer Mode Blocked overlay */
  function buildOverlay(reason) {
    var wrap = document.createElement('div');
    wrap.id = LOCK_ID;
    wrap.setAttribute('role', 'alertdialog');
    wrap.setAttribute('aria-modal', 'true');
    wrap.style.cssText = [
      'position:fixed', 'inset:0', 'z-index:2147483647',
      'background:radial-gradient(circle at 50% 35%, rgba(200,16,46,0.22), #050408 70%)',
      'backdrop-filter:blur(24px)', '-webkit-backdrop-filter:blur(24px)',
      'display:flex', 'align-items:center', 'justify-content:center',
      'padding:24px', 'font-family:Inter,Outfit,system-ui,sans-serif',
      'color:#f8fafc', 'user-select:none', '-webkit-user-select:none'
    ].join(';');

    wrap.innerHTML =
      '<div style="max-width:460px;width:100%;background:rgba(12,10,16,0.88);border:1px solid rgba(239,35,60,0.45);border-radius:20px;padding:34px 28px;text-align:center;box-shadow:0 30px 90px rgba(0,0,0,0.85),0 0 50px rgba(200,16,46,0.22);">' +
        '<div style="width:62px;height:62px;margin:0 auto 18px;border-radius:16px;background:rgba(239,35,60,0.16);border:1px solid rgba(239,35,60,0.45);display:flex;align-items:center;justify-content:center;color:#ff4d6d;">' +
          '<svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>' +
        '</div>' +
        '<div style="font-size:11px;font-weight:700;letter-spacing:2px;text-transform:uppercase;color:#ff4d6d;margin-bottom:8px;">ELITE AUTH SECURITY</div>' +
        '<h2 style="font-size:24px;font-weight:800;margin:0 0 10px;color:#ffffff;">Developer Mode Blocked</h2>' +
        '<p style="font-size:13.5px;line-height:1.65;color:#cbd5e1;margin:0 0 20px;">Inspecting, debugging, or downloading source templates from this site is restricted. Close Developer Tools and reload to continue.</p>' +
        '<div style="font-family:monospace;font-size:11.5px;color:#fca5a5;background:rgba(239,35,60,0.1);border:1px solid rgba(239,35,60,0.28);border-radius:10px;padding:8px 12px;margin-bottom:20px;">STATUS: ACCESS RESTRICTED (' + (reason || 'DEVTOOLS DETECTED') + ')</div>' +
        '<button type="button" onclick="window.location.reload()" style="padding:11px 24px;border-radius:12px;border:1px solid rgba(255,140,160,0.4);background:linear-gradient(135deg,#ef233c,#b9102c);color:#fff;font-size:13px;font-weight:700;cursor:pointer;box-shadow:0 8px 24px rgba(239,35,60,0.35);">Reload Page</button>' +
      '</div>';

    return wrap;
  }

  function triggerLock(reason) {
    if (isLocked) {
      if (!document.getElementById(LOCK_ID) && document.body) {
        document.body.appendChild(buildOverlay(reason));
      }
      return;
    }
    isLocked = true;
    document.title = 'Access Restricted — ELITE AUTH';
    if (document.documentElement) {
      document.documentElement.style.overflow = 'hidden';
    }
    if (document.body) {
      // Blur and hide underlying children without breaking reload button
      Array.prototype.forEach.call(document.body.children, function (child) {
        if (child.id !== LOCK_ID) {
          child.style.filter = 'blur(20px)';
          child.style.pointerEvents = 'none';
          child.style.visibility = 'hidden';
        }
      });
      if (!document.getElementById(LOCK_ID)) {
        document.body.appendChild(buildOverlay(reason));
      }
    }
    try { console.clear(); } catch (_) {}
  }

  function releaseLock() {
    if (!isLocked) return;
    isLocked = false;
    document.title = originalTitle;
    var existing = document.getElementById(LOCK_ID);
    if (existing) existing.remove();
    if (document.documentElement) {
      document.documentElement.style.overflow = '';
    }
    if (document.body) {
      Array.prototype.forEach.call(document.body.children, function (child) {
        child.style.filter = '';
        child.style.pointerEvents = '';
        child.style.visibility = '';
      });
    }
  }

  /* Watch for tampering with the lock overlay while locked */
  try {
    var observer = new MutationObserver(function () {
      if (isLocked && document.body && !document.getElementById(LOCK_ID)) {
        document.body.innerHTML = '';
        document.body.appendChild(buildOverlay('TAMPER DETECTED'));
      }
    });
    document.addEventListener('DOMContentLoaded', function () {
      if (document.body) {
        observer.observe(document.body, { childList: true });
      }
    });
  } catch (_) {}

  /* 8. Multi-signal DevTools detection */
  function isMobileDevice() {
    return /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent || '');
  }

  function checkDockedDevTools() {
    if (isMobileDevice()) return false;
    if (!window.outerWidth || !window.outerHeight || !window.innerWidth || !window.innerHeight) return false;
    var wDiff = Math.abs((window.outerWidth || 0) - (window.innerWidth || 0));
    var hDiff = Math.abs((window.outerHeight || 0) - (window.innerHeight || 0));
    return wDiff > 180 || hDiff > 220;
  }

  function checkDebuggerTrap() {
    var t0 = performance.now();
    debugger;
    var dt = performance.now() - t0;
    return dt > 120;
  }

  function runChecks() {
    if (checkDockedDevTools()) {
      triggerLock('DEVTOOLS PANEL OPEN');
      return;
    }
    if (checkDebuggerTrap()) {
      triggerLock('DEBUGGER ATTACHED');
      return;
    }
    // Console object probe (triggers getter when DevTools console inspects it)
    var consoleOpened = false;
    var probe = new Image();
    try {
      Object.defineProperty(probe, 'id', {
        get: function () {
          consoleOpened = true;
          return 'blocked';
        }
      });
      console.debug('%c', probe);
    } catch (_) {}

    if (consoleOpened) {
      triggerLock('CONSOLE INSPECTOR ACTIVE');
    } else if (isLocked && !checkDockedDevTools()) {
      releaseLock();
    }
  }

  /* Run periodic checks */
  setInterval(runChecks, 900);
  window.addEventListener('resize', function () {
    if (checkDockedDevTools()) triggerLock('DEVTOOLS PANEL OPEN');
    else if (isLocked) releaseLock();
  });

  /* 9. Neutralize console output in production */
  try {
    var noop = function () {};
    ['log', 'info', 'warn', 'table', 'dir', 'trace'].forEach(function (m) {
      if (console && typeof console[m] === 'function') {
        console[m] = noop;
      }
    });
  } catch (_) {}
})();
