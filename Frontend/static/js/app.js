const API_BASE_URL = 'https://niramoy-backend-ob7o.onrender.com';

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

      if (
        cookie.substring(0, name.length + 1) ===
        (name + '=')
      ) {
        cookieValue = decodeURIComponent(
          cookie.substring(name.length + 1)
        );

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


  // Make sure relative API URLs go to Render backend
  const fullUrl = url.startsWith('http')
    ? url
    : API_BASE_URL + url;


  const response = await fetch(fullUrl, {
    credentials: 'include',
    ...options,
    headers,
  });


  if (!response.ok) {

    const err = await response
      .json()
      .catch(() => ({}));

    throw new Error(
      err.detail ||
      err.error ||
      'Request failed'
    );
  }


  return response
    .json()
    .catch(() => ({}));
}