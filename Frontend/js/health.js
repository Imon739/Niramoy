/**
 * Health tracking controllers: Health Profile, Meal Tracking, Water, Sleep, Weight, Settings.
 */
async function initHealthProfile() {
  const session = await bootstrapProtectedPage('Health Profile', ['user']);
  if (!session) return;

  const profile = session.profile || {};
  const user = session.user || {};
  const displayName = profile.full_name || user.username || 'User';

  document.getElementById('hp-avatar').textContent = initialsOf(displayName);
  document.getElementById('hp-display-name').textContent = displayName;
  document.getElementById('hp-member-since').textContent = `Member since ${formatShortDate(user.date_joined)}`;

  const form = document.getElementById('health-profile-form');
  try {
    const hp = await apiFetch('/api/auth/health-profile/');
    document.getElementById('hp-bmi').textContent = hp.bmi || '—';
    document.getElementById('hp-bmi-status').textContent = hp.bmi_category || 'Not calculated';

    if (form) {
      if (profile.gender) form.elements.gender.value = profile.gender;
      form.elements.height_cm.value = hp.height_cm ?? '';
      form.elements.weight_kg.value = hp.weight_kg ?? '';
      form.elements.target_weight_kg.value = hp.target_weight_kg ?? '';
      form.elements.activity_level.value = hp.activity_level || 'moderate';
      form.elements.dietary_preferences.value = hp.dietary_preferences || 'none';
      form.elements.daily_calorie_target.value = hp.daily_calorie_target || 2200;
      form.elements.allergies.value = hp.allergies || '';
      form.elements.medical_conditions.value = hp.medical_conditions || '';

      const fields = [hp.height_cm, hp.weight_kg, hp.target_weight_kg, hp.allergies, profile.gender];
      const filled = fields.filter((v) => v !== null && v !== undefined && String(v).trim() !== '').length;
      document.getElementById('hp-completion').textContent = `Profile ${Math.min(100, 40 + filled * 12)}%`;
    }
  } catch (e) {
    console.error(e);
  }

  const saveBtn = document.getElementById('save-profile-btn');
  saveBtn?.addEventListener('click', async () => {
    if (!form) return;
    try {
      const updatedHp = await apiFetch('/api/auth/health-profile/', {
        method: 'PUT',
        body: JSON.stringify({
          height_cm: parseFloat(form.elements.height_cm.value) || null,
          weight_kg: parseFloat(form.elements.weight_kg.value) || null,
          target_weight_kg: parseFloat(form.elements.target_weight_kg.value) || null,
          activity_level: form.elements.activity_level.value,
          dietary_preferences: form.elements.dietary_preferences.value,
          daily_calorie_target: parseInt(form.elements.daily_calorie_target.value, 10) || 2200,
          allergies: form.elements.allergies.value.trim(),
          medical_conditions: form.elements.medical_conditions.value.trim(),
        }),
      });
      await apiFetch('/api/auth/me/', {
        method: 'PUT',
        body: JSON.stringify({ gender: form.elements.gender.value }),
      });
      document.getElementById('hp-bmi').textContent = updatedHp.bmi || '—';
      document.getElementById('hp-bmi-status').textContent = updatedHp.bmi_category || 'Healthy range';
      saveBtn.innerHTML = `${renderIcon('check', 17)} Saved`;
      showToast('Health profile saved successfully.');
      setTimeout(() => { saveBtn.textContent = 'Save changes'; }, 1800);
    } catch (err) {
      showToast(err.message || 'Could not save health profile.');
    }
  });
}

async function initMealTracking() {
  const session = await bootstrapProtectedPage('Meal Tracking', ['user']);
  if (!session) return;

  let cachedFoods = [];
  let cachedMeals = [];

  async function refreshMeals() {
    try {
      const [summary, mealsRes, foodsRes] = await Promise.all([
        apiFetch('/api/dashboard/summary/'),
        apiFetch(`/api/meals/?date=${todayISO()}`),
        apiFetch('/api/foods/'),
      ]);

      cachedFoods = foodsRes.results || foodsRes || [];
      cachedMeals = mealsRes.results || mealsRes || [];

      document.getElementById('mt-cal-consumed').textContent = summary.calories_consumed || '0';
      document.getElementById('mt-cal-target').textContent = `of ${summary.calories_target || '2,200'} kcal`;
      document.getElementById('mt-donut').style.background = `conic-gradient(#16a36a ${summary.calories_donut_percent || 0}%, #e8f3ed 0)`;

      document.getElementById('mt-protein-prog').textContent = summary.protein_progress;
      document.getElementById('mt-protein-bar').style.width = `${summary.protein_percent || 0}%`;
      document.getElementById('mt-carbs-prog').textContent = summary.carbs_progress;
      document.getElementById('mt-carbs-bar').style.width = `${summary.carbs_percent || 0}%`;
      document.getElementById('mt-fats-prog').textContent = summary.fats_progress;
      document.getElementById('mt-fats-bar').style.width = `${summary.fats_percent || 0}%`;
      document.getElementById('mt-current-date').textContent = formatDayDate(todayISO());

      const datalist = document.getElementById('food-suggestions');
      if (datalist) {
        datalist.innerHTML = cachedFoods.slice(0, 50).map((f) => `<option value="${escapeHtml(f.name)}"></option>`).join('');
      }

      const tableEl = document.getElementById('meal-table-rows');
      if (tableEl) {
        if (!cachedMeals.length) {
          tableEl.innerHTML = '<div class="empty-state">No meals logged today yet. Click "Log a meal" above to add your first entry.</div>';
        } else {
          tableEl.innerHTML = cachedMeals.map((m) => {
            const typeLabel = m.meal_type.charAt(0).toUpperCase() + m.meal_type.slice(1);
            const pillClass = m.meal_type === 'breakfast' ? 'pill-orange' : (m.meal_type === 'lunch' ? '' : 'pill-blue');
            return `
              <div class="table-row" data-meal-id="${m.id}">
                <span><span class="pill ${pillClass}">${escapeHtml(typeLabel)}</span></span>
                <span><b>${escapeHtml(m.food_name)}</b><small>Balanced choice</small></span>
                <span>${Math.round(m.quantity_g)} g</span>
                <span>${m.protein_g} g</span>
                <span><b>${Math.round(m.calories)} kcal</b></span>
                <span class="row-actions">
                  <button type="button" aria-label="Edit ${escapeHtml(m.food_name)}" data-edit-meal="${m.id}">${renderIcon('edit', 16)}</button>
                  <button type="button" aria-label="Delete ${escapeHtml(m.food_name)}" data-delete-meal="${m.id}">${renderIcon('trash', 16)}</button>
                </span>
              </div>
            `;
          }).join('');

          tableEl.querySelectorAll('[data-edit-meal]').forEach((btn) => {
            btn.addEventListener('click', () => openEditMealModal(Number(btn.getAttribute('data-edit-meal'))));
          });
          tableEl.querySelectorAll('[data-delete-meal]').forEach((btn) => {
            btn.addEventListener('click', async () => {
              const id = btn.getAttribute('data-delete-meal');
              await apiFetch(`/api/meals/${id}/`, { method: 'DELETE' });
              showToast('Meal entry deleted.');
              refreshMeals();
            });
          });
        }
      }
    } catch (e) {
      console.error(e);
    }
  }

  function openEditMealModal(id) {
    const meal = cachedMeals.find((m) => m.id === id);
    if (!meal) return;
    document.getElementById('meal-modal-title').textContent = 'Edit meal';
    document.getElementById('meal-id-input').value = meal.id;
    const typeMap = { breakfast: 'Breakfast', lunch: 'Lunch', dinner: 'Dinner', snack: 'Snacks' };
    document.getElementById('meal-type-input').value = typeMap[meal.meal_type] || 'Breakfast';
    document.getElementById('meal-food-input').value = meal.food_name || '';
    document.getElementById('meal-qty-input').value = meal.notes || `${Math.round(meal.quantity_g)} g`;
    document.getElementById('meal-cal-input').value = Math.round(meal.calories);
    document.getElementById('meal-modal').style.display = 'grid';
  }

  document.getElementById('meal-search')?.addEventListener('input', (e) => {
    const q = e.target.value.toLowerCase();
    document.querySelectorAll('#meal-table-rows .table-row[data-meal-id]').forEach((row) => {
      row.style.display = row.textContent.toLowerCase().includes(q) ? '' : 'none';
    });
  });

  document.getElementById('open-meal-modal')?.addEventListener('click', () => {
    document.getElementById('meal-modal-title').textContent = 'Log a meal';
    document.getElementById('meal-id-input').value = '';
    document.getElementById('meal-food-input').value = '';
    document.getElementById('meal-qty-input').value = '';
    document.getElementById('meal-cal-input').value = '420';
    document.getElementById('meal-modal').style.display = 'grid';
  });

  document.getElementById('meal-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const mealId = document.getElementById('meal-id-input').value.trim();
    const rawType = document.getElementById('meal-type-input').value.toLowerCase();
    const mealType = rawType === 'snacks' ? 'snack' : rawType;
    const foodName = document.getElementById('meal-food-input').value.trim();
    const qtyStr = document.getElementById('meal-qty-input').value.trim();
    const qtyNumMatch = qtyStr.match(/[\d.]+/);
    const quantityG = qtyNumMatch ? parseFloat(qtyNumMatch[0]) : 100;
    const caloriesVal = parseFloat(document.getElementById('meal-cal-input').value) || 350;

    const matchedFood = cachedFoods.find((f) => f.name.toLowerCase() === foodName.toLowerCase());
    const payload = {
      meal_type: mealType,
      quantity_g: quantityG,
      calories: caloriesVal,
      date: todayISO(),
      time: nowTimeHHMMSS(),
      notes: qtyStr,
    };
    if (matchedFood) {
      payload.food = matchedFood.id;
    } else {
      payload.food_name = foodName;
    }

    try {
      if (mealId) {
        await apiFetch(`/api/meals/${mealId}/`, { method: 'PATCH', body: JSON.stringify(payload) });
        showToast(`Updated ${foodName} (${Math.round(caloriesVal)} kcal).`);
      } else {
        await apiFetch('/api/meals/', { method: 'POST', body: JSON.stringify(payload) });
        showToast(`Logged ${foodName} (${Math.round(caloriesVal)} kcal).`);
      }
      document.getElementById('meal-modal').style.display = 'none';
      refreshMeals();
    } catch (err) {
      showToast(err.message || 'Could not save meal.');
    }
  });

  refreshMeals();
}

async function initWaterTracking() {
  const session = await bootstrapProtectedPage('Water Tracking', ['user']);
  if (!session) return;

  async function refreshWater() {
    try {
      const [hp, res] = await Promise.all([
        apiFetch('/api/auth/health-profile/'),
        apiFetch('/api/water/'),
      ]);
      const entries = res.results || res || [];
      const goal = hp.daily_water_target_ml || 2500;
      const today = todayISO();
      const todayTotal = entries
        .filter((e) => e.date === today)
        .reduce((sum, e) => sum + Number(e.amount_ml || 0), 0);
      const pct = Math.min(100, Math.round((todayTotal / goal) * 100));

      document.getElementById('wt-total').textContent = `${todayTotal} ml`;
      document.getElementById('wt-goal').textContent = `Daily goal: ${goal} ml`;
      document.getElementById('wt-bar').style.width = `${pct}%`;

      const histEl = document.getElementById('wt-history');
      if (histEl) {
        if (!entries.length) {
          histEl.innerHTML = '<div class="empty-state">No water intake recorded yet. Click "+ 250 ml" above to log your first glass.</div>';
        } else {
          histEl.innerHTML = entries.slice(0, 10).map((entry) => `
            <div>
              <span class="iconbox soft">${renderIcon('calendar', 18)}</span>
              <p><b>${escapeHtml(formatDayDate(entry.date))}</b><small>Hydration entry</small></p>
              <strong>${entry.amount_ml} ml</strong>
            </div>
          `).join('');
        }
      }
    } catch (e) {
      console.error(e);
    }
  }

  async function logWater(amountMl) {
    try {
      await apiFetch('/api/water/', {
        method: 'POST',
        body: JSON.stringify({ amount_ml: Number(amountMl), date: todayISO(), time: nowTimeHHMMSS() }),
      });
      showToast(`Added ${amountMl} ml of water.`);
      refreshWater();
    } catch (err) {
      showToast(err.message || 'Could not log water.');
    }
  }

  document.querySelectorAll('[data-water-amount]').forEach((btn) => {
    btn.addEventListener('click', () => logWater(btn.getAttribute('data-water-amount')));
  });

  refreshWater();
}

async function initSleepTracking() {
  const session = await bootstrapProtectedPage('Sleep Tracking', ['user']);
  if (!session) return;

  async function refreshSleep() {
    try {
      const [hp, res] = await Promise.all([
        apiFetch('/api/auth/health-profile/'),
        apiFetch('/api/sleep/'),
      ]);
      const entries = res.results || res || [];
      const goal = hp.daily_sleep_target_hours || 8.0;
      const latest = entries[0];
      const hrs = latest ? latest.duration_hours : 0;
      const pct = Math.min(100, Math.round((hrs / goal) * 100));

      document.getElementById('sl-hours').textContent = `${hrs} hours`;
      document.getElementById('sl-goal').textContent = `Daily target: ${goal} hours`;
      document.getElementById('sl-bar').style.width = `${pct}%`;

      const histEl = document.getElementById('sl-history');
      if (histEl) {
        if (!entries.length) {
          histEl.innerHTML = '<div class="empty-state">No sleep records yet. Click "Log sleep" to add an entry.</div>';
        } else {
          histEl.innerHTML = entries.slice(0, 10).map((entry) => {
            const qLabel = entry.quality ? entry.quality.charAt(0).toUpperCase() + entry.quality.slice(1) : 'Good';
            return `
              <div>
                <span class="iconbox soft">${renderIcon('calendar', 18)}</span>
                <p><b>${escapeHtml(formatDayDate(entry.date))}</b><small>Quality: ${escapeHtml(qLabel)}</small></p>
                <strong>${entry.duration_hours} hours</strong>
              </div>
            `;
          }).join('');
        }
      }
    } catch (e) {
      console.error(e);
    }
  }

  document.getElementById('sleep-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const form = e.target;
    const hours = parseFloat(form.elements.duration_hours.value) || 7.5;
    const quality = form.elements.quality.value || 'good';
    const wake = new Date();
    const sleep = new Date(wake.getTime() - hours * 3600 * 1000);
    try {
      await apiFetch('/api/sleep/', {
        method: 'POST',
        body: JSON.stringify({
          date: todayISO(),
          sleep_time: sleep.toISOString(),
          wake_time: wake.toISOString(),
          quality,
        }),
      });
      document.getElementById('sleep-modal').style.display = 'none';
      showToast(`Logged ${hours} hours of sleep.`);
      refreshSleep();
    } catch (err) {
      showToast(err.message || 'Could not save sleep.');
    }
  });

  refreshSleep();
}

async function initWeightTracking() {
  const session = await bootstrapProtectedPage('Weight Tracking', ['user']);
  if (!session) return;

  async function refreshWeight() {
    try {
      const [hp, res] = await Promise.all([
        apiFetch('/api/auth/health-profile/'),
        apiFetch('/api/weight/'),
      ]);
      const entries = res.results || res || [];
      const cur = entries[0]?.weight_kg ?? hp.weight_kg ?? 72.0;
      const goal = hp.target_weight_kg ?? 68.0;

      document.getElementById('wg-current').textContent = `${cur} kg`;
      document.getElementById('wg-goal').textContent = `Daily target: ${goal} kg`;
      const inputEl = document.getElementById('wg-input');
      if (inputEl && !inputEl.value) inputEl.value = cur;

      const histEl = document.getElementById('wg-history');
      if (histEl) {
        if (!entries.length) {
          histEl.innerHTML = '<div class="empty-state">No weight entries yet. Click "Record weight" to start tracking.</div>';
        } else {
          histEl.innerHTML = entries.slice(0, 10).map((entry) => `
            <div>
              <span class="iconbox soft">${renderIcon('calendar', 18)}</span>
              <p><b>${escapeHtml(formatDayDate(entry.date))}</b><small>Check-in</small></p>
              <strong>${entry.weight_kg} kg</strong>
            </div>
          `).join('');
        }
      }
    } catch (e) {
      console.error(e);
    }
  }

  document.getElementById('weight-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const weightKg = parseFloat(e.target.elements.weight_kg.value) || 72.0;
    try {
      await apiFetch('/api/weight/', {
        method: 'POST',
        body: JSON.stringify({ weight_kg: weightKg, date: todayISO() }),
      });
      await apiFetch('/api/auth/health-profile/', {
        method: 'PUT',
        body: JSON.stringify({ weight_kg: weightKg }),
      }).catch(() => {});
      document.getElementById('weight-modal').style.display = 'none';
      showToast(`Recorded weight: ${weightKg} kg.`);
      refreshWeight();
    } catch (err) {
      showToast(err.message || 'Could not record weight.');
    }
  });

  refreshWeight();
}

async function initSettingsPage() {
  const session = await bootstrapProtectedPage('Settings', ['user', 'admin']);
  if (!session) return;

  const role = session.profile?.role || 'user';
  const email = session.user?.email || '';
  document.getElementById('settings-subtitle').textContent = `${role.charAt(0).toUpperCase() + role.slice(1)} settings and preferences.`;
  document.getElementById('settings-email-desc').textContent = `Personal details, email (${email}), and language`;
  const manageLink = document.getElementById('settings-manage-link');
  if (manageLink) manageLink.href = role === 'user' ? APP_ROUTES.healthProfile : '#';
  document.getElementById('settings-logout-btn')?.addEventListener('click', logoutUser);
}
