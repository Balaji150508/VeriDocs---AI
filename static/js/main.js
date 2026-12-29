// VeriDocs AI — Global JavaScript

// ============================================================
// PROXY BASE PATH FIX
// Detects the CloudFront/nginx proxy prefix automatically.
// When running at /code/ports/5000/*, all Flask links like
// /auth/login must become /code/ports/5000/auth/login.
// ============================================================
(function() {
  // Calculate the app base path from current URL
  // e.g. pathname = /code/ports/5000/   →  base = /code/ports/5000
  //      pathname = /                   →  base = (empty)
  var knownRoutes = [
    '/auth/', '/api/', '/dashboard', '/services', '/application',
    '/demo', '/csstest', '/logout', '/static/'
  ];
  var pathname = window.location.pathname;
  var base = '';

  // Find where the Flask app routes begin
  for (var i = 0; i < knownRoutes.length; i++) {
    var idx = pathname.indexOf(knownRoutes[i]);
    if (idx > 0) {
      base = pathname.substring(0, idx);
      break;
    }
  }
  // Also handle root landing page: /code/ports/5000/
  if (!base && pathname !== '/') {
    // Strip trailing slash segments until we hit a port pattern
    var m = pathname.match(/^(\/code\/ports\/\d+)/);
    if (m) base = m[1];
  }

  // Store globally so other scripts can use it
  window.APP_BASE = base;

  // Fix all <a href="/..."> links on page load
  function fixLinks() {
    if (!base) return;
    document.querySelectorAll('a[href]').forEach(function(a) {
      var href = a.getAttribute('href');
      if (href && href.startsWith('/') && !href.startsWith(base)) {
        a.setAttribute('href', base + href);
      }
    });
    document.querySelectorAll('form[action]').forEach(function(f) {
      var action = f.getAttribute('action');
      if (action && action.startsWith('/') && !action.startsWith(base)) {
        f.setAttribute('action', base + action);
      }
    });
  }

  // Run immediately and again after DOM loads
  fixLinks();
  document.addEventListener('DOMContentLoaded', fixLinks);

  // Override fetch to fix API paths
  var _fetch = window.fetch;
  window.fetch = function(url, opts) {
    if (base && typeof url === 'string' && url.startsWith('/') && !url.startsWith(base)) {
      url = base + url;
    }
    return _fetch.call(this, url, opts);
  };

  // Override window.location navigation
  var _assign = window.location.assign.bind(window.location);
  var _replace = window.location.replace.bind(window.location);

  // Fix location.href setter via a navigation interceptor on click
  // (Cannot override location.href directly in all browsers)
  document.addEventListener('click', function(e) {
    if (!base) return;
    var el = e.target.closest('a[href]');
    if (!el) return;
    var href = el.getAttribute('href');
    if (href && href.startsWith('/') && !href.startsWith(base) &&
        !href.startsWith('#') && !href.startsWith('http')) {
      e.preventDefault();
      window.location.href = base + href;
    }
  }, true);

})();

// Helper: build a URL with the proxy base prefix
function appUrl(path) {
  var base = window.APP_BASE || '';
  if (!path.startsWith('/')) path = '/' + path;
  return base + path;
}

// ============================================================
// MAIN APP LOGIC
// ============================================================
document.addEventListener('DOMContentLoaded', function() {
  // Mobile menu toggle
  var menuToggle = document.getElementById('menu-toggle');
  var navMenu = document.getElementById('nav-menu');
  if (menuToggle && navMenu) {
    menuToggle.addEventListener('click', function() {
      navMenu.classList.toggle('open');
    });
  }

  // Auto-dismiss flash messages
  document.querySelectorAll('.flash-message').forEach(function(el) {
    setTimeout(function() {
      el.style.transition = 'opacity 0.5s';
      el.style.opacity = '0';
      setTimeout(function() { el.remove(); }, 500);
    }, 4000);
  });

  // Smooth scroll for anchor links
  document.querySelectorAll('a[href^="#"]').forEach(function(a) {
    a.addEventListener('click', function(e) {
      var target = document.querySelector(a.getAttribute('href'));
      if (target) { e.preventDefault(); target.scrollIntoView({ behavior: 'smooth' }); }
    });
  });
});

// Shared fetch helper
async function apiFetch(url, options) {
  options = options || {};
  var defaults = {
    headers: { 'Content-Type': 'application/json' },
    credentials: 'same-origin',
  };
  if (options.body && typeof options.body !== 'string' && !(options.body instanceof FormData)) {
    options.body = JSON.stringify(options.body);
  }
  if (options.body instanceof FormData && options.headers) {
    delete options.headers['Content-Type'];
  }
  // fetch is already patched above to prepend base
  var res = await fetch(url, Object.assign({}, defaults, options));
  if (res && res.status === 401) {
    window.location.href = appUrl('/auth/login');
    return null;
  }
  return res;
}

function showNotification(message, type) {
  type = type || 'info';
  var existing = document.querySelector('.inline-notification');
  if (existing) existing.remove();
  var el = document.createElement('div');
  el.className = 'inline-notification';
  el.style.cssText = 'position:fixed;top:80px;right:20px;z-index:9999;padding:0.875rem 1.25rem;border-radius:8px;font-size:0.9rem;max-width:380px;box-shadow:0 4px 20px rgba(0,0,0,0.15);animation:fadeIn 0.3s ease;';
  var colors = {
    success: ['#dcfce7','#166534'],
    error:   ['#fee2e2','#991b1b'],
    info:    ['#eef2ff','#4338ca'],
    warning: ['#fff7ed','#92400e']
  };
  var c = colors[type] || colors.info;
  el.style.background = c[0];
  el.style.color = c[1];
  el.textContent = message;
  document.body.appendChild(el);
  setTimeout(function() {
    el.style.opacity = '0';
    el.style.transition = 'opacity 0.5s';
    setTimeout(function() { el.remove(); }, 500);
  }, 4000);
}
