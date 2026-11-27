(() => {
  const prefersReduced = window.matchMedia?.('(prefers-reduced-motion: reduce)')?.matches;
  if (prefersReduced) return;

  function applyInitial() {
    document.documentElement.classList.add('motion-ready');
  }

  function observeReveals(root = document) {
    const els = Array.from(root.querySelectorAll('[data-reveal]'));
    if (!els.length) return;

    const io = new IntersectionObserver(
      (entries) => {
        for (const e of entries) {
          if (!e.isIntersecting) continue;
          e.target.classList.add('is-in');
          io.unobserve(e.target);
        }
      },
      { threshold: 0.12, rootMargin: '0px 0px -10% 0px' },
    );
    els.forEach((el) => io.observe(el));
  }

  function enhancePageTransitions() {
    // Hook into SPA navigation: fade content container during page swap.
    const content = document.getElementById('content');
    if (!content) return;

    const origNavigate = window.navigate;
    if (typeof origNavigate !== 'function') return;

    window.navigate = async (page) => {
      content.classList.remove('page-in');
      content.classList.add('page-out');

      // short delay to allow exit animation
      await new Promise((r) => setTimeout(r, 110));

      const res = origNavigate(page);
      await Promise.resolve(res);

      // wait a tick to ensure DOM updates
      await new Promise((r) => requestAnimationFrame(() => r()));
      observeReveals(content);
      content.classList.remove('page-out');
      content.classList.add('page-in');
    };

    // initial
    content.classList.add('page-in');
    observeReveals(content);
  }

  applyInitial();
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', enhancePageTransitions, { once: true });
  } else {
    enhancePageTransitions();
  }
})();

