/**
 * Authentication, session handling, Google OAuth wiring, and role-based route protection.
 */
window.__NIRAMOY_SESSION = null;

async function fetchCurrentSession(force = false) {
  if (!force && window.__NIRAMOY_SESSION) {
    return window.__NIRAMOY_SESSION;
  }
  try {
    const data = await apiFetch('/api/auth/me/');
    if (data && data.csrfToken) setCsrfToken(data.csrfToken);
    window.__NIRAMOY_SESSION = data;
    return data;
  } catch (err) {
    if (err.status === 401 || err.status === 403) {
      window.__NIRAMOY_SESSION = null;
      return null;
    }
    throw err;
  }
}

function getHomeForSession(session) {
  if (!session || !session.profile) return APP_ROUTES.login;
  const role = session.profile.role || 'user';
  if (role === 'admin') return APP_ROUTES.adminDashboard;
  if (role === 'dietitian') {
    const dp = session.dietitian_profile;
    const isActive = session.user?.is_active !== false;
    if (dp && dp.is_verified && isActive) return APP_ROUTES.dietitianDashboard;
    return APP_ROUTES.pendingApproval;
  }
  return APP_ROUTES.userDashboard;
}

async function requireAuth(allowedRoles = null) {
  const session = await fetchCurrentSession();
  if (!session) {
    window.location.href = APP_ROUTES.login;
    return null;
  }
  const role = session.profile?.role || 'user';
  if (role === 'dietitian') {
    const dp = session.dietitian_profile;
    const isActive = session.user?.is_active !== false;
    const isPendingPage = window.location.pathname.endsWith(APP_ROUTES.pendingApproval);
    if ((!dp || !dp.is_verified || !isActive) && !isPendingPage) {
      window.location.href = APP_ROUTES.pendingApproval;
      return null;
    }
  }
  if (Array.isArray(allowedRoles) && allowedRoles.length && !allowedRoles.includes(role)) {
    window.location.href = getHomeForSession(session);
    return null;
  }
  return session;
}

async function logoutUser() {
  try {
    await apiFetch('/api/auth/logout/', { method: 'POST' });
  } catch (e) {
    // Redirect even if session already expired
  }
  window.__NIRAMOY_SESSION = null;
  window.location.href = APP_ROUTES.login;
}

function wireGoogleAuthButton(btnId) {
  const btn = document.getElementById(btnId);
  if (!btn) return;
  btn.href = `${API_BASE_URL}/accounts/google/login/?process=login`;
  btn.addEventListener('click', () => {
    btn.classList.add('is-loading');
    const txt = btn.querySelector('.google-btn-text');
    if (txt) txt.textContent = 'Redirecting to Google...';
  });
}

function initLoginPage() {
  wireGoogleAuthButton('google-login-btn');

  // If user already has an active backend session, take them to their dashboard
  fetchCurrentSession().then((session) => {
    if (session) window.location.href = getHomeForSession(session);
  }).catch(() => {});

  const form = document.getElementById('login-form');
  const errorEl = document.getElementById('login-error');
  const submitBtn = document.getElementById('login-submit');
  if (!form) return;

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    if (errorEl) {
      errorEl.style.display = 'none';
      errorEl.textContent = '';
    }
    const email = document.getElementById('login-email').value.trim();
    const password = document.getElementById('login-password').value;
    if (submitBtn) submitBtn.disabled = true;

    try {
      const data = await apiFetch('/api/auth/login/', {
        method: 'POST',
        body: JSON.stringify({ email, password }),
      });
      window.__NIRAMOY_SESSION = data;
      window.location.href = getHomeForSession(data);
    } catch (err) {
      if (errorEl) {
        errorEl.textContent = err.message || 'Invalid email or password.';
        errorEl.style.display = 'block';
      }
    } finally {
      if (submitBtn) submitBtn.disabled = false;
    }
  });
}

function initRegisterPage() {
  wireGoogleAuthButton('google-register-btn');

  fetchCurrentSession().then((session) => {
    if (session) window.location.href = getHomeForSession(session);
  }).catch(() => {});

  const form = document.getElementById('register-form');
  const errorEl = document.getElementById('register-error');
  const submitBtn = document.getElementById('register-submit');
  if (!form) return;

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    if (errorEl) {
      errorEl.style.display = 'none';
      errorEl.textContent = '';
    }
    const fullName = form.elements.name.value.trim();
    const email = form.elements.email.value.trim();
    const password = form.elements.password.value;
    const passwordConfirm = form.elements.password_confirm.value;
    const role = (form.elements.role.value || 'user').toLowerCase();

    if (password.length < 6) {
      if (errorEl) {
        errorEl.textContent = 'Password must be at least 6 characters.';
        errorEl.style.display = 'block';
      }
      return;
    }
    if (password !== passwordConfirm) {
      if (errorEl) {
        errorEl.textContent = 'Passwords do not match.';
        errorEl.style.display = 'block';
      }
      return;
    }

    if (submitBtn) submitBtn.disabled = true;
    try {
      const data = await apiFetch('/api/auth/register/', {
        method: 'POST',
        body: JSON.stringify({ full_name: fullName, email, password, role }),
      });
      window.__NIRAMOY_SESSION = data;
      window.location.href = getHomeForSession(data);
    } catch (err) {
      if (errorEl) {
        errorEl.textContent = err.message || 'Registration failed.';
        errorEl.style.display = 'block';
      }
    } finally {
      if (submitBtn) submitBtn.disabled = false;
    }
  });
}

async function initPendingApprovalPage() {
  const session = await fetchCurrentSession(true);
  if (!session) {
    window.location.href = APP_ROUTES.login;
    return;
  }
  const role = session.profile?.role;
  if (role !== 'dietitian' || (session.dietitian_profile?.is_verified && session.user?.is_active)) {
    window.location.href = getHomeForSession(session);
    return;
  }
  const emailEl = document.getElementById('pending-email');
  if (emailEl) emailEl.textContent = session.user?.email || '';

  document.getElementById('check-approval-btn')?.addEventListener('click', async () => {
    const fresh = await fetchCurrentSession(true);
    if (fresh && fresh.dietitian_profile?.is_verified && fresh.user?.is_active) {
      window.location.href = APP_ROUTES.dietitianDashboard;
    } else {
      showToast('Your account is still awaiting administrator verification.');
    }
  });

  document.getElementById('pending-logout-btn')?.addEventListener('click', (e) => {
    e.preventDefault();
    logoutUser();
  });
}
