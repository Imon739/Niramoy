/**
 * Admin & Dietitian management controllers:
 * Users (Admin User Management & Dietitian My Users), Dietitians Approval, Food Database, Dietitian Profile & Settings.
 */
async function initUsersPage() {
  const session = await fetchCurrentSession();
  if (!session) {
    window.location.href = APP_ROUTES.login;
    return;
  }
  const role = session.profile?.role || 'user';
  const isAdmin = role === 'admin';
  const activeNav = isAdmin ? 'Users' : 'My Users';
  const authed = await bootstrapProtectedPage(activeNav, ['admin', 'dietitian']);
  if (!authed) return;

  document.getElementById('users-page-title').textContent = isAdmin ? 'User management' : 'My users';
  document.getElementById('users-page-sub').textContent = isAdmin
    ? 'Manage registered users and account access.'
    : 'Monitor health progress and manage assigned clients.';

  let allRows = [];
  const searchInput = document.getElementById('users-search-input');
  const countEl = document.getElementById('users-count');
  const rowsEl = document.getElementById('users-table-rows');

  function renderRows() {
    const q = (searchInput?.value || '').trim().toLowerCase();
    const filtered = allRows.filter((u) => !q || `${u.full_name} ${u.email}`.toLowerCase().includes(q));
    if (countEl) countEl.textContent = `${filtered.length} users`;
    if (!rowsEl) return;

    if (!filtered.length) {
      rowsEl.innerHTML = '<div class="empty-state">No users found.</div>';
      return;
    }

    rowsEl.innerHTML = filtered.map((u) => {
      const name = u.full_name || u.username || u.email;
      const weight = u.weight_kg ? `${u.weight_kg} kg` : '—';
      const status = u.is_active !== false ? 'Active' : 'Inactive';
      const lastActive = u.last_login ? formatShortDate(u.last_login) : (isAdmin ? 'Never' : 'Recently');
      return `
        <div class="table-row">
          <span class="person-cell">
            <span class="avatar avatar-sm">${escapeHtml(initialsOf(name))}</span>
            <span><b>${escapeHtml(name)}</b><small>${escapeHtml(u.email)}</small></span>
          </span>
          <span>${escapeHtml(u.dietary_preferences || 'General')}</span>
          <span>${escapeHtml(weight)}</span>
          <span><span class="pill ${status !== 'Active' ? 'pill-gray' : ''}">${status}</span></span>
          <span>${escapeHtml(lastActive)}</span>
          <span>
            ${isAdmin ? `<button type="button" data-toggle-user="${u.id}" title="Toggle Active/Inactive" style="border:0;background:transparent">${renderIcon('shield', 16)}</button>` : ''}
          </span>
        </div>
      `;
    }).join('');

    if (isAdmin) {
      rowsEl.querySelectorAll('[data-toggle-user]').forEach((btn) => {
        btn.addEventListener('click', async () => {
          await apiFetch(`/api/auth/users/${btn.getAttribute('data-toggle-user')}/toggle_active/`, { method: 'POST' });
          showToast('User status updated.');
          loadUsers();
        });
      });
    }
  }

  async function loadUsers() {
    try {
      const endpoint = isAdmin ? '/api/auth/users/' : '/api/auth/clients/';
      const res = await apiFetch(endpoint);
      const list = res.results || res || [];
      allRows = isAdmin
        ? list.filter((item) => Number(item.user_id) !== Number(authed.user?.id))
        : list;
      renderRows();
    } catch (e) {
      console.error(e);
    }
  }

  searchInput?.addEventListener('input', renderRows);
  document.getElementById('users-search-form')?.addEventListener('submit', (e) => {
    e.preventDefault();
    renderRows();
  });

  loadUsers();
}

async function initDietitiansPage() {
  const session = await bootstrapProtectedPage('Dietitians', ['admin']);
  if (!session) return;

  function showTab(tab) {
    ['pending', 'approved', 'suspended'].forEach((t) => {
      const panel = document.getElementById(`dt-tab-${t}`);
      const btn = document.getElementById(`dt-btn-${t}`);
      if (panel) panel.style.display = t === tab ? 'block' : 'none';
      if (btn) btn.classList.toggle('active', t === tab);
    });
  }

  ['pending', 'approved', 'suspended'].forEach((t) => {
    document.getElementById(`dt-btn-${t}`)?.addEventListener('click', () => showTab(t));
  });

  async function loadDietitians() {
    try {
      const res = await apiFetch('/api/auth/dietitians/');
      const all = res.results || res || [];
      const pending = all.filter((d) => !d.is_verified && d.is_active !== false);
      const approved = all.filter((d) => d.is_verified && d.is_active !== false);
      const suspended = all.filter((d) => d.is_active === false);

      document.getElementById('dt-pending-count').textContent = pending.length;

      const pendingEl = document.getElementById('dt-pending-list');
      pendingEl.innerHTML = pending.length ? pending.map((dp) => `
        <div>
          <span class="avatar">${escapeHtml(initialsOf(dp.full_name || dp.email))}</span>
          <p><b>${escapeHtml(dp.full_name || dp.email)}</b><small>${escapeHtml(dp.specialization || 'Nutritionist')} · ${dp.years_of_experience || 0} years experience</small></p>
          <span>Applied ${escapeHtml(formatShortDate(dp.created_at))}</span>
          <button type="button" class="btn btn-soft" data-dp-approve="${dp.id}">Approve</button>
          <button type="button" class="btn btn-danger" data-dp-reject="${dp.id}">Reject</button>
        </div>
      `).join('') : '<div class="empty-state">No pending applications require attention.</div>';

      const approvedEl = document.getElementById('dt-approved-list');
      approvedEl.innerHTML = approved.length ? approved.map((dp) => `
        <div>
          <span class="avatar">${escapeHtml(initialsOf(dp.full_name || dp.email))}</span>
          <p><b>${escapeHtml(dp.full_name || dp.email)}</b><small>${escapeHtml(dp.specialization || 'Clinical Dietitian')} · ${dp.years_of_experience || 0} years</small></p>
          <span class="pill">Verified</span>
          <button type="button" class="btn btn-danger" data-dp-reject="${dp.id}">Suspend</button>
        </div>
      `).join('') : '<div class="empty-state">No approved dietitians found.</div>';

      const suspendedEl = document.getElementById('dt-suspended-list');
      suspendedEl.innerHTML = suspended.length ? suspended.map((dp) => `
        <div>
          <span class="avatar">${escapeHtml(initialsOf(dp.full_name || dp.email))}</span>
          <p><b>${escapeHtml(dp.full_name || dp.email)}</b><small>${escapeHtml(dp.email)}</small></p>
          <button type="button" class="btn btn-soft" data-dp-approve="${dp.id}">Re-approve</button>
        </div>
      `).join('') : '<div class="empty-state">No suspended records require attention.</div>';

      document.querySelectorAll('[data-dp-approve]').forEach((btn) => {
        btn.addEventListener('click', async () => {
          await apiFetch(`/api/auth/dietitians/${btn.getAttribute('data-dp-approve')}/approve/`, { method: 'POST' });
          showToast('Dietitian approved.');
          loadDietitians();
        });
      });

      document.querySelectorAll('[data-dp-reject]').forEach((btn) => {
        btn.addEventListener('click', async () => {
          await apiFetch(`/api/auth/dietitians/${btn.getAttribute('data-dp-reject')}/reject/`, { method: 'POST' });
          showToast('Dietitian suspended/rejected.');
          loadDietitians();
        });
      });
    } catch (e) {
      console.error(e);
    }
  }

  loadDietitians();
}

async function initFoodDatabasePage() {
  const session = await bootstrapProtectedPage('Food Database', ['admin']);
  if (!session) return;

  let foodsCache = [];
  const searchInput = document.getElementById('food-search-input');
  const countEl = document.getElementById('foods-count');
  const rowsEl = document.getElementById('food-table-rows');

  function renderFoods() {
    const q = (searchInput?.value || '').trim().toLowerCase();
    const filtered = foodsCache.filter((f) => !q || f.name.toLowerCase().includes(q));
    if (countEl) countEl.textContent = `${filtered.length} food items`;
    if (!rowsEl) return;

    if (!filtered.length) {
      rowsEl.innerHTML = '<div class="empty-state">No food items in database.</div>';
      return;
    }

    rowsEl.innerHTML = filtered.map((f) => `
      <div class="table-row">
        <span><b>${escapeHtml(f.name)}</b></span>
        <span><span class="pill pill-gray">${escapeHtml(f.category)}</span></span>
        <span>100 g</span>
        <span>${f.calories_per_100g} kcal</span>
        <span>${f.protein_g} g</span>
        <span>${f.carbs_g} g</span>
        <span>${f.fat_g} g</span>
        <span>${f.fiber_g} g</span>
        <span class="row-actions">
          <button type="button" data-edit-food="${f.id}" title="Edit food">${renderIcon('edit', 16)}</button>
          <button type="button" data-delete-food="${f.id}" title="Delete food">${renderIcon('trash', 16)}</button>
        </span>
      </div>
    `).join('');

    rowsEl.querySelectorAll('[data-edit-food]').forEach((btn) => {
      btn.addEventListener('click', () => openEditFoodModal(Number(btn.getAttribute('data-edit-food'))));
    });

    rowsEl.querySelectorAll('[data-delete-food]').forEach((btn) => {
      btn.addEventListener('click', async () => {
        await apiFetch(`/api/foods/${btn.getAttribute('data-delete-food')}/`, { method: 'DELETE' });
        showToast('Food item deleted.');
        loadFoods();
      });
    });
  }

  async function loadFoods() {
    try {
      const res = await apiFetch('/api/foods/');
      foodsCache = res.results || res || [];
      renderFoods();
    } catch (e) {
      console.error(e);
    }
  }

  function openAddFoodModal() {
    document.getElementById('food-modal-title').textContent = 'Add food item';
    document.getElementById('food-id-input').value = '';
    document.getElementById('food-name-input').value = '';
    document.getElementById('food-cat-input').value = 'protein';
    document.getElementById('food-cal-input').value = '100';
    document.getElementById('food-prot-input').value = '10';
    document.getElementById('food-carb-input').value = '12';
    document.getElementById('food-fat-input').value = '3';
    document.getElementById('food-fib-input').value = '2';
    document.getElementById('food-modal').style.display = 'grid';
  }

  function openEditFoodModal(id) {
    const f = foodsCache.find((item) => item.id === id);
    if (!f) return;
    document.getElementById('food-modal-title').textContent = 'Edit food item';
    document.getElementById('food-id-input').value = f.id;
    document.getElementById('food-name-input').value = f.name;
    document.getElementById('food-cat-input').value = f.category || 'other';
    document.getElementById('food-cal-input').value = f.calories_per_100g;
    document.getElementById('food-prot-input').value = f.protein_g;
    document.getElementById('food-carb-input').value = f.carbs_g;
    document.getElementById('food-fat-input').value = f.fat_g;
    document.getElementById('food-fib-input').value = f.fiber_g;
    document.getElementById('food-modal').style.display = 'grid';
  }

  document.getElementById('open-food-modal-btn')?.addEventListener('click', openAddFoodModal);
  searchInput?.addEventListener('input', renderFoods);
  document.getElementById('food-search-form')?.addEventListener('submit', (e) => {
    e.preventDefault();
    renderFoods();
  });

  document.getElementById('food-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const id = document.getElementById('food-id-input').value.trim();
    const payload = {
      name: document.getElementById('food-name-input').value.trim(),
      category: document.getElementById('food-cat-input').value,
      calories_per_100g: parseFloat(document.getElementById('food-cal-input').value) || 100,
      protein_g: parseFloat(document.getElementById('food-prot-input').value) || 0,
      carbs_g: parseFloat(document.getElementById('food-carb-input').value) || 0,
      fat_g: parseFloat(document.getElementById('food-fat-input').value) || 0,
      fiber_g: parseFloat(document.getElementById('food-fib-input').value) || 0,
      is_common: true,
    };

    try {
      if (id) {
        await apiFetch(`/api/foods/${id}/`, { method: 'PATCH', body: JSON.stringify(payload) });
        showToast(`Updated "${payload.name}".`);
      } else {
        await apiFetch('/api/foods/', { method: 'POST', body: JSON.stringify(payload) });
        showToast('Food item added to database.');
      }
      document.getElementById('food-modal').style.display = 'none';
      loadFoods();
    } catch (err) {
      showToast(err.message || 'Could not save food.');
    }
  });

  loadFoods();
}

async function initDietitianProfileSettingsPage() {
  const session = await bootstrapProtectedPage('Profile & Settings', ['dietitian']);
  if (!session) return;

  const form = document.getElementById('dt-profile-form');
  function populate(s) {
    const user = s.user || {};
    const profile = s.profile || {};
    const dp = s.dietitian_profile || {};
    const displayName = profile.full_name || user.username || 'Dietitian';

    document.getElementById('dtp-avatar').textContent = initialsOf(displayName);
    document.getElementById('dtp-name').textContent = displayName;
    document.getElementById('dtp-spec').textContent = dp.specialization || 'Clinical Dietitian';
    document.getElementById('dtp-verified').textContent = dp.is_verified ? 'Verified' : 'Pending';
    document.getElementById('dtp-years').textContent = `${dp.years_of_experience || 0} years`;
    document.getElementById('dtp-license').textContent = dp.license_number || 'RD-NIRAMOY';
    document.getElementById('dtp-settings-email').textContent = `Email (${user.email || ''}), language, and account details`;

    if (form) {
      form.elements.full_name.value = profile.full_name || '';
      form.elements.email.value = user.email || '';
      form.elements.phone.value = profile.phone || '';
      form.elements.license_number.value = dp.license_number || '';
      form.elements.specialization.value = dp.specialization || '';
      form.elements.years_of_experience.value = dp.years_of_experience ?? 0;
      form.elements.bio.value = dp.bio || '';
    }
  }

  populate(session);

  function switchTab(tab) {
    document.getElementById('tab-profile').style.display = tab === 'profile' ? 'block' : 'none';
    document.getElementById('tab-settings').style.display = tab === 'settings' ? 'block' : 'none';
    document.getElementById('tab-btn-profile').classList.toggle('active', tab === 'profile');
    document.getElementById('tab-btn-settings').classList.toggle('active', tab === 'settings');
  }

  document.getElementById('tab-btn-profile')?.addEventListener('click', () => switchTab('profile'));
  document.getElementById('tab-btn-settings')?.addEventListener('click', () => switchTab('settings'));
  document.getElementById('dtp-manage-btn')?.addEventListener('click', () => switchTab('profile'));
  document.getElementById('dtp-logout-btn')?.addEventListener('click', logoutUser);

  form?.addEventListener('submit', async (e) => {
    e.preventDefault();
    try {
      const updated = await apiFetch('/api/auth/me/', {
        method: 'PUT',
        body: JSON.stringify({
          full_name: form.elements.full_name.value.trim(),
          phone: form.elements.phone.value.trim(),
          specialization: form.elements.specialization.value.trim(),
          license_number: form.elements.license_number.value.trim(),
          years_of_experience: parseInt(form.elements.years_of_experience.value, 10) || 0,
          bio: form.elements.bio.value.trim(),
        }),
      });
      window.__NIRAMOY_SESSION = updated;
      populate(updated);
      showToast('Profile updated successfully.');
    } catch (err) {
      showToast(err.message || 'Could not update profile.');
    }
  });
}
