/**
 * Shared Dashboard App-Shell (Sidebar, Topbar, Notifications, Live WS Notifications)
 * Preserves the exact HTML structure and CSS classes of dashboard/base_dashboard.html.
 */
function getNavItemsForRole(role) {
  if (role === 'admin') {
    return [
      { label: 'Dashboard', icon: 'grid', url: APP_ROUTES.adminDashboard },
      { label: 'Users', icon: 'users', url: APP_ROUTES.users },
      { label: 'Dietitians', icon: 'shield', url: APP_ROUTES.dietitians },
      { label: 'Food Database', icon: 'food', url: APP_ROUTES.foodDatabase },
      { label: 'Reports', icon: 'report', url: APP_ROUTES.reports },
      { label: 'Settings', icon: 'settings', url: APP_ROUTES.settings },
    ];
  }
  if (role === 'dietitian') {
    return [
      { label: 'Dashboard', icon: 'grid', url: APP_ROUTES.dietitianDashboard },
      { label: 'My Users', icon: 'users', url: APP_ROUTES.users },
      { label: 'Meal Plans', icon: 'plan', url: APP_ROUTES.mealPlans },
      { label: 'Blog Management', icon: 'resource', url: APP_ROUTES.blogManagement },
      { label: 'Messages', icon: 'chat', url: APP_ROUTES.chat },
      { label: 'Profile & Settings', icon: 'settings', url: APP_ROUTES.dietitianProfileSettings },
    ];
  }
  return [
    { label: 'Dashboard', icon: 'grid', url: APP_ROUTES.userDashboard },
    { label: 'Health Profile', icon: 'user', url: APP_ROUTES.healthProfile },
    { label: 'Meal Tracking', icon: 'meal', url: APP_ROUTES.mealTracking },
    { label: 'Water Tracking', icon: 'water', url: APP_ROUTES.waterTracking },
    { label: 'Sleep Tracking', icon: 'moon', url: APP_ROUTES.sleepTracking },
    { label: 'Weight Tracking', icon: 'scale', url: APP_ROUTES.weightTracking },
    { label: 'Nutrition', icon: 'plan', url: APP_ROUTES.nutrition },
    { label: 'Health Blog', icon: 'resource', url: APP_ROUTES.healthBlog },
    { label: 'Reports', icon: 'report', url: APP_ROUTES.reports },
    { label: 'Chat', icon: 'chat', url: APP_ROUTES.chat },
    { label: 'Settings', icon: 'settings', url: APP_ROUTES.settings },
  ];
}

function renderDashboardShell(session, activePage) {
  const user = session.user || {};
  const profile = session.profile || {};
  const role = profile.role || 'user';
  const displayName = profile.full_name || `${user.first_name || ''} ${user.last_name || ''}`.trim() || user.username || 'User';
  const initials = initialsOf(displayName);
  const avatarUrl = profile.avatar_url || '';
  const navItems = getNavItemsForRole(role);

  const sidebarEl = document.getElementById('sidebar');
  if (sidebarEl) {
    const navHtml = navItems.map((item) => `
      <button type="button" class="${item.label === activePage ? 'active' : ''}" data-nav-url="${item.url}" data-page="${escapeHtml(item.label)}">
        ${renderIcon(item.icon, 20)}
        <span>${escapeHtml(item.label)}</span>
      </button>
    `).join('');

    const avatarHtml = avatarUrl
      ? `<img src="${escapeHtml(avatarUrl)}" alt="${escapeHtml(displayName)}" class="avatar-img">`
      : `<span class="avatar">${escapeHtml(initials)}</span>`;

    sidebarEl.innerHTML = `
      <div class="sidebar-head">
        <a href="${APP_ROUTES.home}" class="logo" aria-label="NIRAMOY">
          <img src="images/niramoy-logo.png" alt="NIRAMOY">
        </a>
        <button type="button" class="mobile-close" id="mobile-close" aria-label="Close menu">
          ${renderIcon('close', 20)}
        </button>
      </div>
      <nav>${navHtml}</nav>
      <button type="button" class="signout" id="sidebar-signout">
        ${renderIcon('logout', 20)}
        <span>Sign out</span>
      </button>
      <div class="sidebar-profile">
        ${avatarHtml}
        <p>
          <b>${escapeHtml(displayName)}</b>
          <small>${escapeHtml(user.email || '')}</small>
        </p>
        ${renderIcon('more', 18)}
      </div>
    `;

    sidebarEl.querySelectorAll('nav button[data-nav-url]').forEach((btn) => {
      btn.addEventListener('click', () => {
        window.location.href = btn.getAttribute('data-nav-url');
      });
    });
    document.getElementById('sidebar-signout')?.addEventListener('click', logoutUser);
  }

  const topbarEl = document.getElementById('topbar');
  if (topbarEl) {
    topbarEl.innerHTML = `
      <button type="button" class="mobile-menu" id="mobile-menu" aria-label="Open menu">
        ${renderIcon('menu', 20)}
      </button>
      <div class="global-search">
        ${renderIcon('search', 18)}
        <input placeholder="Search anything..." id="global-search-input">
      </div>
      <div class="top-actions">
        <button type="button" class="notification-btn" id="notification-btn" aria-label="Notifications">
          ${renderIcon('bell', 20)}
        </button>
        <span class="top-divider"></span>
        <div class="help">
          ${renderIcon('heart', 18)}
          Health score <b id="topbar-health-score">84</b>
        </div>
      </div>
      <div class="notifications" id="notifications-panel" style="display:none">
        <div>
          <h3>Notifications</h3>
          <span class="pill" id="notif-badge">0 new</span>
        </div>
        <div id="notifications-list">
          <div class="empty-state" style="padding:18px">No unread notifications.</div>
        </div>
      </div>
    `;
  }

  const overlay = document.getElementById('mobile-overlay');
  document.getElementById('mobile-menu')?.addEventListener('click', () => {
    sidebarEl?.classList.add('open');
    if (overlay) overlay.style.display = 'block';
  });
  document.getElementById('mobile-close')?.addEventListener('click', () => {
    sidebarEl?.classList.remove('open');
    if (overlay) overlay.style.display = 'none';
  });
  overlay?.addEventListener('click', () => {
    sidebarEl?.classList.remove('open');
    overlay.style.display = 'none';
  });

  document.getElementById('notification-btn')?.addEventListener('click', () => {
    const panel = document.getElementById('notifications-panel');
    if (panel) panel.style.display = panel.style.display === 'none' ? 'block' : 'none';
  });

  document.getElementById('global-search-input')?.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') {
      const q = e.target.value.trim();
      if (!q) return;
      const targetSearch = document.querySelector('.search-box input, #meal-search, #conv-search');
      if (targetSearch) {
        targetSearch.value = q;
        targetSearch.dispatchEvent(new Event('input', { bubbles: true }));
      }
    }
  });

  loadNotifications();
  connectNotificationSocket();
}

async function loadNotifications() {
  try {
    const data = await apiFetch('/api/notifications/');
    const all = data.results || data || [];
    const unread = all.filter((n) => !n.is_read).slice(0, 5);
    const btn = document.getElementById('notification-btn');
    const badge = document.getElementById('notif-badge');
    const list = document.getElementById('notifications-list');

    if (badge) badge.textContent = `${unread.length} new`;
    if (btn) {
      let dot = document.getElementById('notif-dot');
      if (unread.length && !dot) {
        dot = document.createElement('i');
        dot.id = 'notif-dot';
        btn.appendChild(dot);
      } else if (!unread.length && dot) {
        dot.remove();
      }
    }
    if (list) {
      if (!unread.length) {
        list.innerHTML = '<div class="empty-state" style="padding:18px">No unread notifications.</div>';
      } else {
        list.innerHTML = unread.map((n) => `
          <button type="button" data-notif-id="${n.id}" data-notif-link="${escapeHtml(n.link || '')}">
            <span class="iconbox soft">${renderIcon('bell', 17)}</span>
            <p><b>${escapeHtml(n.title)}</b><small>${escapeHtml(n.message)}</small></p>
          </button>
        `).join('');
        list.querySelectorAll('button[data-notif-id]').forEach((item) => {
          item.addEventListener('click', () => {
            markNotifRead(item.getAttribute('data-notif-id'), item.getAttribute('data-notif-link'));
          });
        });
      }
    }
  } catch (e) {
    // Non-fatal
  }
}

async function markNotifRead(id, link) {
  try {
    await apiFetch(`/api/notifications/${id}/mark_read/`, { method: 'POST' });
  } catch (e) {}
  if (link) {
    window.location.href = mapBackendLink(link);
  } else {
    loadNotifications();
  }
}

function connectNotificationSocket() {
  try {
    const ws = new WebSocket(`${WS_BASE_URL}/ws/notifications/`);
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data || '{}');
      if (data.type === 'notification') {
        showToast(data.title || 'New notification');
        loadNotifications();
      }
    };
  } catch (e) {
    // Ignore if notifications WebSocket is disabled
  }
}

async function bootstrapProtectedPage(activePage, allowedRoles = null) {
  const session = await requireAuth(allowedRoles);
  if (!session) return null;
  renderDashboardShell(session, activePage);
  hydrateIcons();
  return session;
}
