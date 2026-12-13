// NIRAMOY Frontend JavaScript (ES6+)
document.addEventListener('DOMContentLoaded', () => {
  // Auto-dismiss toasts
  document.querySelectorAll('.toast[data-auto-dismiss]').forEach(el => {
    setTimeout(() => {
      el.style.opacity = '0';
      el.style.transition = 'opacity 0.3s';
      setTimeout(() => el.remove(), 300);
    }, 3000);
  });

  // Keyboard shortcut Cmd/Ctrl + K for global search
  document.addEventListener('keydown', (e) => {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
      e.preventDefault();
      document.getElementById('global-search-input')?.focus();
    }
  });
});

// Helper to get CSRF token from cookie
function getCookie(name) {
  let cookieValue = null;
  if (document.cookie && document.cookie !== '') {
    const cookies = document.cookie.split(';');
    for (let i = 0; i < cookies.length; i++) {
      const cookie = cookies[i].trim();
      if (cookie.substring(0, name.length + 1) === (name + '=')) {
        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
        break;
      }
    }
  }
  return cookieValue;
}

// Fetch API wrapper for DRF endpoints
async function apiFetch(url, options = {}) {
  const headers = {
    'Content-Type': 'application/json',
    'X-CSRFToken': getCookie('csrftoken') || '',
    ...(options.headers || {}),
  };
  const response = await fetch(url, { credentials: 'same-origin', ...options, headers });
  if (!response.ok) {
    const err = await response.json().catch(() => ({}));
    throw new Error(err.detail || err.error || 'Request failed');
  }
  return response.json().catch(() => ({}));
}

// Centralized feature-freeze helpers
function isFeatureFrozen(featureKey) {
  return Boolean(window.NIRAMOY_FROZEN && window.NIRAMOY_FROZEN[featureKey]);
}

function showFeatureUnavailableToast(customMessage) {
  const msg = customMessage || window.NIRAMOY_FROZEN_MESSAGE || 'This feature is temporarily unavailable.';
  let container = document.getElementById('messages');
  if (!container) {
    container = document.createElement('div');
    container.id = 'messages';
    document.body.appendChild(container);
  }
  const existing = Array.from(container.querySelectorAll('.toast')).find(
    el => el.dataset.frozenToast === '1'
  );
  if (existing) {
    clearTimeout(Number(existing.dataset.timerId || 0));
    existing.style.opacity = '1';
    const timerId = setTimeout(() => {
      existing.style.opacity = '0';
      existing.style.transition = 'opacity 0.3s';
      setTimeout(() => existing.remove(), 300);
    }, 3000);
    existing.dataset.timerId = String(timerId);
    return;
  }
  const toast = document.createElement('div');
  toast.className = 'toast';
  toast.dataset.autoDismiss = '';
  toast.dataset.frozenToast = '1';
  toast.textContent = msg;
  container.appendChild(toast);
  const timerId = setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transition = 'opacity 0.3s';
    setTimeout(() => toast.remove(), 300);
  }, 3000);
  toast.dataset.timerId = String(timerId);
}
