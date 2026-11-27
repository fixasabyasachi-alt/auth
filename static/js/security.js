/**
 * SynDex Official — Anti-Tamper & Security Protection Script
 * Disables right-click, intercepts developer tool shortcut keys,
 * and detects developer tools opening to trigger an auto-exit.
 */

(function() {
  'use strict';

  // Flag to prevent double execution of exit
  let exiting = false;

  function triggerExit() {
    if (exiting) return;
    exiting = true;

    // Clear the whole page content immediately to block any view of sensitive code/data
    document.body.innerHTML = `
      <div style="
        position: fixed;
        top: 0;
        left: 0;
        width: 100vw;
        height: 100vh;
        background: #000;
        color: #e8322c;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        font-family: 'Rajdhani', 'Outfit', sans-serif;
        z-index: 9999999;
        text-align: center;
        padding: 20px;
        box-sizing: border-box;
      ">
        <div style="font-size: 80px; margin-bottom: 20px; animation: pulse 1.5s infinite;">⚠️</div>
        <h1 style="font-size: 36px; margin: 0 0 10px 0; text-transform: uppercase; letter-spacing: 2px; font-weight: 700; color: #fff;">
          Security Action Triggered
        </h1>
        <p style="font-size: 16px; color: #888; max-width: 450px; line-height: 1.6; margin: 0 0 30px 0;">
          Right-click and Developer Menu access are strictly prohibited on SynDex Official to ensure secure and fair operations.
        </p>
        <div style="font-size: 14px; color: #e8322c; font-family: monospace; letter-spacing: 1px;">
          WIPING SESSION & EXITING SITE...
        </div>
      </div>
      <style>
        @keyframes pulse {
          0%, 100% { transform: scale(1); }
          50% { transform: scale(1.1); }
        }
      </style>
    `;

    // Wipe session storage and local storage to force logouts and protect client details
    try {
      sessionStorage.clear();
      localStorage.clear();
    } catch (e) {}

    // Redirect to about:blank after a brief delay
    setTimeout(function() {
      window.location.replace("about:blank");
    }, 1200);
  }

  // ── 1. DISABLE RIGHT CLICK (CONTEXT MENU) ──────────────────────────────────
  document.addEventListener('contextmenu', function(e) {
    e.preventDefault();
    triggerExit();
  });

  // ── 2. DISABLE KEYBOARD SHORTCUTS FOR DEVTOOLS & VIEW SOURCE ───────────────
  document.addEventListener('keydown', function(e) {
    // F12 key
    if (e.keyCode === 123) {
      e.preventDefault();
      triggerExit();
    }
    // Ctrl+Shift+I (Inspect Element)
    if (e.ctrlKey && e.shiftKey && e.keyCode === 73) {
      e.preventDefault();
      triggerExit();
    }
    // Ctrl+Shift+J (Developer Console)
    if (e.ctrlKey && e.shiftKey && e.keyCode === 74) {
      e.preventDefault();
      triggerExit();
    }
    // Ctrl+Shift+C (Inspect Element Selector)
    if (e.ctrlKey && e.shiftKey && e.keyCode === 67) {
      e.preventDefault();
      triggerExit();
    }
    // Ctrl+U (View Source)
    if (e.ctrlKey && e.keyCode === 85) {
      e.preventDefault();
      triggerExit();
    }
    // Ctrl+S (Save Page)
    if (e.ctrlKey && e.keyCode === 83) {
      e.preventDefault();
      triggerExit();
    }
  });

  // ── 3. DEVTOOLS ACTIVE DETECTION (TIMING/DEBUGGER TECHNIQUE) ───────────────
  // If DevTools is open, the 'debugger' statement pauses execution.
  // Measuring the duration between before and after the debugger statement tells us if it was hit.
  setInterval(function() {
    const startTime = performance.now();
    debugger;
    const endTime = performance.now();
    if (endTime - startTime > 100) {
      triggerExit();
    }
  }, 1000);

  // ── 4. WINDOW SIZE RATIO DETECTION (DOCKED DEVTOOLS) ───────────────────────
  // Detects if the inner window size is significantly smaller than the outer window size.
  // To avoid false positives on mobile orientation changes or initial loads, we use a generous threshold.
  const threshold = 160;
  function checkWindowSize() {
    const widthDifference = window.outerWidth - window.innerWidth > threshold;
    const heightDifference = window.outerHeight - window.innerHeight > threshold;
    if (widthDifference || heightDifference) {
      triggerExit();
    }
  }

  // Check size periodically and on resize
  window.addEventListener('resize', checkWindowSize);
  setInterval(checkWindowSize, 1000);

})();
