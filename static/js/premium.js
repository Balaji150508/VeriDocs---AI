/* VeriDocs AI — Premium Interactions v2 */
/* Cursor, animations, hover effects, accessibility */

(function() {
  'use strict';

  var isTouchDevice = ('ontouchstart' in window) || navigator.maxTouchPoints > 0;

  /* =============================================
     CUSTOM CURSOR — accurate, no lag, no flicker
     ============================================= */
  function initCursor() {
    if (isTouchDevice) return;

    // Add class to body to suppress default cursor
    document.body.classList.add('has-custom-cursor');

    var cursor = document.createElement('div');
    cursor.id = 'vd-cursor';
    Object.assign(cursor.style, {
      position: 'fixed',
      pointerEvents: 'none',
      zIndex: '99999',
      width: '8px',
      height: '8px',
      borderRadius: '50%',
      background: 'rgba(165,180,252,0.9)',
      transform: 'translate(-50%, -50%)',
      transition: 'width .18s ease, height .18s ease, background .18s ease, opacity .18s ease',
      willChange: 'transform',
      top: '0', left: '0',
      opacity: '0',
    });

    var ring = document.createElement('div');
    ring.id = 'vd-cursor-ring';
    Object.assign(ring.style, {
      position: 'fixed',
      pointerEvents: 'none',
      zIndex: '99998',
      width: '32px',
      height: '32px',
      borderRadius: '50%',
      border: '1.5px solid rgba(99,102,241,0.5)',
      transform: 'translate(-50%, -50%)',
      transition: 'width .25s ease, height .25s ease, border-color .25s ease, opacity .18s ease',
      willChange: 'transform',
      top: '0', left: '0',
      opacity: '0',
    });

    document.body.appendChild(cursor);
    document.body.appendChild(ring);

    var mx = -100, my = -100;
    var rx = -100, ry = -100;
    var rafId = null;

    // Use direct positioning (no interpolation on main dot = zero lag)
    document.addEventListener('mousemove', function(e) {
      mx = e.clientX;
      my = e.clientY;
      cursor.style.left = mx + 'px';
      cursor.style.top  = my + 'px';
      cursor.style.opacity = '1';
      ring.style.opacity = '1';
    }, { passive: true });

    // Ring lags slightly for trail effect
    function animateRing() {
      rx += (mx - rx) * 0.14;
      ry += (my - ry) * 0.14;
      ring.style.left = rx + 'px';
      ring.style.top  = ry + 'px';
      rafId = requestAnimationFrame(animateRing);
    }
    animateRing();

    // Hide cursor when leaving window
    document.addEventListener('mouseleave', function() {
      cursor.style.opacity = '0';
      ring.style.opacity = '0';
    });
    document.addEventListener('mouseenter', function() {
      cursor.style.opacity = '1';
      ring.style.opacity = '1';
    });

    // Hover states using event delegation
    var INTERACTIVE = 'a, button, .btn, .service-card, .stat-card, .app-card, ' +
                      '.nav-item, .service-select-card, [onclick], label, .upload-zone, ' +
                      '.drop-zone, .modal-close, .nav-brand, .type-btn';

    document.addEventListener('mouseover', function(e) {
      var el = e.target.closest(INTERACTIVE);
      if (!el) return;

      // Different states per element type
      if (el.disabled || el.classList.contains('disabled')) {
        cursor.style.background = 'rgba(100,116,139,0.6)';
        cursor.style.width = '6px'; cursor.style.height = '6px';
        ring.style.borderColor = 'rgba(100,116,139,0.3)';
        ring.style.width = '28px'; ring.style.height = '28px';
      } else if (el.matches('.btn-primary, .btn-secondary') || el.closest('.btn-primary, .btn-secondary')) {
        cursor.style.background = 'rgba(255,255,255,0.95)';
        cursor.style.width = '12px'; cursor.style.height = '12px';
        ring.style.borderColor = 'rgba(139,92,246,0.7)';
        ring.style.width = '44px'; ring.style.height = '44px';
      } else if (el.matches('.service-card, .stat-card, .app-card, .service-select-card')) {
        cursor.style.background = 'rgba(165,180,252,0.9)';
        cursor.style.width = '14px'; cursor.style.height = '14px';
        ring.style.borderColor = 'rgba(99,102,241,0.6)';
        ring.style.width = '50px'; ring.style.height = '50px';
      } else if (el.matches('.upload-zone, .drop-zone')) {
        cursor.style.background = 'rgba(99,102,241,0.9)';
        cursor.style.width = '20px'; cursor.style.height = '20px';
        ring.style.borderColor = 'rgba(99,102,241,0.5)';
        ring.style.width = '56px'; ring.style.height = '56px';
      } else {
        cursor.style.background = 'rgba(165,180,252,0.9)';
        cursor.style.width = '10px'; cursor.style.height = '10px';
        ring.style.borderColor = 'rgba(99,102,241,0.6)';
        ring.style.width = '38px'; ring.style.height = '38px';
      }
    });

    document.addEventListener('mouseout', function(e) {
      var el = e.target.closest(INTERACTIVE);
      if (!el) return;
      cursor.style.background = 'rgba(165,180,252,0.9)';
      cursor.style.width = '8px'; cursor.style.height = '8px';
      ring.style.borderColor = 'rgba(99,102,241,0.5)';
      ring.style.width = '32px'; ring.style.height = '32px';
    });

    // Click feedback
    document.addEventListener('mousedown', function() {
      cursor.style.transform = 'translate(-50%, -50%) scale(0.7)';
      ring.style.transform = 'translate(-50%, -50%) scale(0.85)';
    });
    document.addEventListener('mouseup', function() {
      cursor.style.transform = 'translate(-50%, -50%) scale(1)';
      ring.style.transform = 'translate(-50%, -50%) scale(1)';
    });
  }

  /* =============================================
     RIPPLE EFFECT
     ============================================= */
  function initRipple() {
    var style = document.createElement('style');
    style.textContent = '@keyframes vd-ripple { to { transform: scale(1); opacity: 0; } }';
    document.head.appendChild(style);

    document.addEventListener('click', function(e) {
      var btn = e.target.closest('.btn-primary, .btn-secondary');
      if (!btn || btn.disabled) return;
      var rect = btn.getBoundingClientRect();
      var size = Math.max(rect.width, rect.height) * 1.6;
      var r = document.createElement('span');
      Object.assign(r.style, {
        position: 'absolute',
        borderRadius: '50%',
        background: 'rgba(255,255,255,0.22)',
        pointerEvents: 'none',
        width: size + 'px',
        height: size + 'px',
        left: (e.clientX - rect.left - size / 2) + 'px',
        top:  (e.clientY - rect.top  - size / 2) + 'px',
        transform: 'scale(0)',
        animation: 'vd-ripple 0.5s ease forwards',
      });
      if (getComputedStyle(btn).position === 'static') btn.style.position = 'relative';
      btn.appendChild(r);
      setTimeout(function() { r.remove(); }, 550);
    });
  }

  /* =============================================
     SCROLL REVEAL (IntersectionObserver)
     ============================================= */
  function initScrollReveal() {
    if (!window.IntersectionObserver) return;
    var SELECTORS = '.service-card, .step-card, .stat-card, .app-card, ' +
                    '.agent-card, .disc-card, .timeline-item, .about-grid > div';
    var els = document.querySelectorAll(SELECTORS);
    var io = new IntersectionObserver(function(entries) {
      entries.forEach(function(entry, i) {
        if (entry.isIntersecting) {
          entry.target.style.animation = 'fadeInUp 0.45s ease both';
          io.unobserve(entry.target);
        }
      });
    }, { threshold: 0.08, rootMargin: '0px 0px -40px 0px' });
    els.forEach(function(el) {
      el.style.opacity = '0';
      io.observe(el);
    });
  }

  /* =============================================
     STAGGERED GRID ENTRANCE
     ============================================= */
  function initStagger() {
    var grids = '.services-grid, .steps-grid, .stats-grid, .applications-list, .agents-grid';
    document.querySelectorAll(grids).forEach(function(grid) {
      Array.from(grid.children).forEach(function(child, i) {
        child.style.animationDelay = (i * 0.07) + 's';
      });
    });
  }

  /* =============================================
     NUMBER COUNTER (dashboard stats)
     ============================================= */
  function initCounters() {
    if (!window.IntersectionObserver) return;
    var els = document.querySelectorAll('.stat-val');
    els.forEach(function(el) {
      var n = parseInt(el.textContent.replace(/[^0-9]/g, ''));
      if (!isNaN(n) && n > 0) el.setAttribute('data-count', n);
    });
    var targets = document.querySelectorAll('.stat-val[data-count]');
    if (!targets.length) return;

    var io = new IntersectionObserver(function(entries) {
      entries.forEach(function(entry) {
        if (!entry.isIntersecting) return;
        var el = entry.target;
        var end = parseInt(el.getAttribute('data-count'));
        var start = 0, dur = 1000, t0 = null;
        function step(ts) {
          if (!t0) t0 = ts;
          var p = Math.min((ts - t0) / dur, 1);
          el.textContent = Math.round((1 - Math.pow(1 - p, 3)) * end);
          if (p < 1) requestAnimationFrame(step);
          else el.textContent = end;
        }
        requestAnimationFrame(step);
        io.unobserve(el);
      });
    }, { threshold: 0.5 });
    targets.forEach(function(el) { io.observe(el); });
  }

  /* =============================================
     HERO AMBIENT GLOW (cursor follow)
     ============================================= */
  function initHeroGlow() {
    if (isTouchDevice) return;
    var hero = document.querySelector('.hero');
    if (!hero) return;
    var glow = document.createElement('div');
    Object.assign(glow.style, {
      position: 'absolute', borderRadius: '50%',
      width: '350px', height: '350px',
      background: 'radial-gradient(circle, rgba(99,102,241,0.07) 0%, transparent 70%)',
      pointerEvents: 'none',
      transition: 'left 0.4s ease, top 0.4s ease',
      transform: 'translate(-50%, -50%)',
      zIndex: '0',
    });
    hero.style.position = 'relative';
    hero.appendChild(glow);
    hero.addEventListener('mousemove', function(e) {
      var r = hero.getBoundingClientRect();
      glow.style.left = (e.clientX - r.left) + 'px';
      glow.style.top  = (e.clientY - r.top) + 'px';
    }, { passive: true });
  }

  /* =============================================
     CARD SUBTLE TILT
     ============================================= */
  function initCardTilt() {
    if (isTouchDevice) return;
    var cards = document.querySelectorAll('.service-card, .pipeline-card, .step-card');
    cards.forEach(function(card) {
      card.addEventListener('mousemove', function(e) {
        var r = card.getBoundingClientRect();
        var x = (e.clientX - r.left) / r.width  - 0.5;
        var y = (e.clientY - r.top)  / r.height - 0.5;
        card.style.transform = 'perspective(700px) rotateX(' + (-y * 5) + 'deg) rotateY(' + (x * 5) + 'deg) translateY(-5px)';
        card.style.transition = 'none';
      }, { passive: true });
      card.addEventListener('mouseleave', function() {
        card.style.transition = 'transform 0.4s ease';
        card.style.transform = '';
      });
    });
  }

  /* =============================================
     INIT
     ============================================= */
  initCursor();
  initRipple();
  initHeroGlow();

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function() {
      initScrollReveal();
      initStagger();
      initCounters();
      initCardTilt();
    });
  } else {
    initScrollReveal();
    initStagger();
    initCounters();
    initCardTilt();
  }

})();
