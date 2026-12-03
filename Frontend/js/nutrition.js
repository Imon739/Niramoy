/**
 * Nutrition & Meal Plans controllers.
 */
async function initNutritionPage() {
  const session = await bootstrapProtectedPage('Nutrition', ['user']);
  if (!session) return;

  const container = document.getElementById('nutrition-content');
  if (!container) return;

  async function loadMyPlan() {
    let plan = null;
    try {
      plan = await apiFetch('/api/diet-plans/my-plan/');
    } catch (err) {
      if (err.status !== 404) console.error(err);
    }

    if (!plan) {
      const listRes = await apiFetch('/api/diet-plans/').catch(() => ({}));
      const list = listRes.results || listRes || [];
      plan = list[0] || null;
    }

    const dateBadge = document.getElementById('nutrition-dates');
    if (!plan) {
      if (dateBadge) dateBadge.style.display = 'none';
      container.innerHTML = `
        <section class="card" style="padding:24px">
          <div class="empty-state">
            No meal plan has been assigned to you yet. Your dietitian will assign a personalized plan soon.
          </div>
        </section>
      `;
      return;
    }

    if (dateBadge) {
      dateBadge.style.display = 'inline-flex';
      dateBadge.innerHTML = `${renderIcon('calendar', 17)} ${escapeHtml(plan.start_date || 'Active')} – ${escapeHtml(plan.end_date || 'Ongoing')}`;
    }

    const compRes = await apiFetch('/api/meal-completions/').catch(() => ({}));
    const completions = (compRes.results || compRes || []).filter((c) => c.date === todayISO());
    const compByMealId = new Map(completions.map((c) => [c.plan_meal, c]));

    const meals = plan.meals || [];
    const plannedCalories = meals.reduce((sum, m) => sum + Number(m.calories || 0), 0);
    const completedCount = meals.filter((m) => compByMealId.get(m.id)?.is_completed).length;
    const typeLabels = {
      breakfast: 'Breakfast',
      morning_snack: 'Morning Snack',
      lunch: 'Lunch',
      evening_snack: 'Evening Snack',
      dinner: 'Dinner',
    };

    container.innerHTML = `
      <section class="card plan-banner">
        <div>
          <span class="pill">${escapeHtml((plan.status || 'active').toUpperCase())} PLAN</span>
          <h2>${escapeHtml(plan.title)}</h2>
          <p>${escapeHtml(plan.notes || plan.description || 'Follow the scheduled portions and stay hydrated throughout the day.')}</p>
          <span>
            <span class="avatar avatar-sm">DR</span>
            ${escapeHtml(plan.dietitian_name || 'Dietitian')} · Assigned to you
          </span>
        </div>
        <div>
          <small>DAILY TARGET</small>
          <b>${plan.daily_calorie_target} kcal</b>
          <span>${plannedCalories} kcal scheduled · Balanced macros</span>
        </div>
      </section>

      <section class="card" style="padding:19px">
        <div class="card-head">
          <div>
            <h2>Today's meal schedule</h2>
            <p>${meals.length} meals · ${plannedCalories} kcal planned</p>
          </div>
          <span class="pill">${completedCount} of ${meals.length} complete</span>
        </div>
        <div class="plan-meals" style="margin-top:12px">
          ${meals.length ? meals.map((m) => {
            const comp = compByMealId.get(m.id);
            const done = Boolean(comp?.is_completed);
            const isSnack = String(m.meal_type || '').includes('snack');
            const label = typeLabels[m.meal_type] || m.meal_type;
            return `
              <div class="${done ? 'completed' : ''}">
                <button type="button" data-toggle-meal="${m.id}" data-comp-id="${comp ? comp.id : ''}" data-done="${done ? '1' : '0'}"
                  aria-label="Mark ${escapeHtml(label)} complete"
                  style="display:grid;place-items:center;width:24px;height:24px;border:1px solid ${done ? '#16a36a' : '#ccd8d2'};border-radius:50%;color:${done ? 'white' : 'transparent'};background:${done ? '#16a36a' : 'white'};">
                  ${renderIcon('check', 16)}
                </button>
                <span class="plan-food">${renderIcon(isSnack ? 'food' : 'meal', 21)}</span>
                <p>
                  <small>${escapeHtml(label)} · ${escapeHtml(m.time_suggestion || '12:00 PM')}</small>
                  <b>${escapeHtml(m.title)}</b>
                  <span>${escapeHtml(m.foods || m.description || '1 serving')} · ${Math.round(m.protein_g)}g P · ${Math.round(m.carbs_g)}g C · ${Math.round(m.fat_g)}g F</span>
                </p>
                <strong>${m.calories} kcal</strong>
                ${renderIcon('arrow', 18)}
              </div>
            `;
          }).join('') : '<div class="empty-state">No meals added to this plan yet.</div>'}
        </div>
      </section>
    `;

    container.querySelectorAll('[data-toggle-meal]').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const mealId = Number(btn.getAttribute('data-toggle-meal'));
        const compId = btn.getAttribute('data-comp-id');
        const wasDone = btn.getAttribute('data-done') === '1';
        try {
          if (compId) {
            await apiFetch(`/api/meal-completions/${compId}/`, {
              method: 'PATCH',
              body: JSON.stringify({ is_completed: !wasDone }),
            });
          } else {
            await apiFetch('/api/meal-completions/', {
              method: 'POST',
              body: JSON.stringify({ plan_meal: mealId, date: todayISO(), is_completed: true }),
            });
          }
          loadMyPlan();
        } catch (err) {
          showToast(err.message || 'Could not update meal status.');
        }
      });
    });
  }

  loadMyPlan();
}

async function initMealPlansPage() {
  const session = await bootstrapProtectedPage('Meal Plans', ['dietitian']);
  if (!session) return;

  let plansCache = [];
  let clientsCache = [];

  async function loadClients() {
    try {
      const res = await apiFetch('/api/auth/clients/');
      clientsCache = res.results || res || [];
      const select = document.getElementById('plan-user-input');
      if (select) {
        select.innerHTML = clientsCache.length
          ? clientsCache.map((u) => `<option value="${u.id}">${escapeHtml(u.full_name || u.email)}</option>`).join('')
          : '<option value="">No client users found</option>';
      }
    } catch (e) {
      console.error(e);
    }
  }

  async function loadPlans() {
    try {
      const res = await apiFetch('/api/diet-plans/');
      plansCache = res.results || res || [];
      const grid = document.getElementById('plans-grid');
      if (!grid) return;

      if (!plansCache.length) {
        grid.innerHTML = '<div class="card empty-state" style="grid-column:1/-1">No meal plans created yet. Click "Create meal plan" to get started.</div>';
        return;
      }

      grid.innerHTML = plansCache.map((p) => {
        const statusClass = p.status === 'draft' ? 'pill-gray' : (p.status === 'completed' ? 'pill-blue' : '');
        const statusLabel = p.status ? p.status.charAt(0).toUpperCase() + p.status.slice(1) : 'Active';
        const clientName = p.assigned_user_name || 'Unassigned';
        return `
          <section class="card manage-plan">
            <div class="card-head">
              <span class="pill ${statusClass}">${escapeHtml(statusLabel)}</span>
              <button type="button" data-toggle-plan="${p.id}" aria-label="Change status" style="border:0;background:transparent">
                ${renderIcon('more')}
              </button>
            </div>
            <span class="iconbox green">${renderIcon('plan', 24)}</span>
            <h3>${escapeHtml(p.title)}</h3>
            <p><span class="avatar avatar-sm">${escapeHtml(initialsOf(clientName))}</span> ${escapeHtml(clientName)}</p>
            <div>
              <span><small>DATES</small><b>${escapeHtml(p.start_date || '—')} – ${escapeHtml(p.end_date || '—')}</b></span>
              <span><small>DAILY TARGET</small><b>${p.daily_calorie_target} kcal</b></span>
            </div>
            <div class="plan-actions">
              <button type="button" class="btn btn-soft" data-edit-plan="${p.id}">${renderIcon('edit', 16)} Edit</button>
              <button type="button" data-delete-plan="${p.id}" aria-label="Delete plan" style="padding:8px 10px;border:1px solid #e4e9e6;border-radius:8px;color:#a15a5a;background:white">
                ${renderIcon('trash', 17)}
              </button>
            </div>
          </section>
        `;
      }).join('');

      grid.querySelectorAll('[data-toggle-plan]').forEach((btn) => {
        btn.addEventListener('click', async () => {
          const p = plansCache.find((item) => item.id === Number(btn.getAttribute('data-toggle-plan')));
          if (!p) return;
          const nextStatus = p.status === 'active' ? 'completed' : 'active';
          await apiFetch(`/api/diet-plans/${p.id}/`, { method: 'PATCH', body: JSON.stringify({ status: nextStatus }) });
          showToast(`Plan status updated to ${nextStatus}.`);
          loadPlans();
        });
      });

      grid.querySelectorAll('[data-edit-plan]').forEach((btn) => {
        btn.addEventListener('click', () => openEditPlanModal(Number(btn.getAttribute('data-edit-plan'))));
      });

      grid.querySelectorAll('[data-delete-plan]').forEach((btn) => {
        btn.addEventListener('click', async () => {
          const id = btn.getAttribute('data-delete-plan');
          await apiFetch(`/api/diet-plans/${id}/`, { method: 'DELETE' });
          showToast('Meal plan deleted.');
          loadPlans();
        });
      });
    } catch (e) {
      console.error(e);
    }
  }

  function openPlanModal() {
    document.getElementById('plan-modal-title').textContent = 'Create personalized meal plan';
    document.getElementById('plan-id-input').value = '';
    document.getElementById('plan-title-input').value = '';
    document.getElementById('plan-start-input').value = todayISO();
    document.getElementById('plan-end-input').value = todayISO();
    document.getElementById('plan-target-input').value = '2200';
    document.getElementById('plan-notes-input').value = '';
    document.getElementById('plan-modal').style.display = 'grid';
  }

  function openEditPlanModal(id) {
    const p = plansCache.find((item) => item.id === id);
    if (!p) return;
    document.getElementById('plan-modal-title').textContent = 'Edit personalized meal plan';
    document.getElementById('plan-id-input').value = p.id;
    document.getElementById('plan-title-input').value = p.title || '';
    if (p.assigned_to) document.getElementById('plan-user-input').value = p.assigned_to;
    if (p.start_date) document.getElementById('plan-start-input').value = p.start_date;
    if (p.end_date) document.getElementById('plan-end-input').value = p.end_date;
    document.getElementById('plan-target-input').value = p.daily_calorie_target || 2200;
    document.getElementById('plan-notes-input').value = p.notes || '';
    document.getElementById('plan-modal').style.display = 'grid';
  }

  document.getElementById('open-plan-modal-btn')?.addEventListener('click', openPlanModal);

  let submitAction = 'assign';
  document.querySelectorAll('#plan-form button[data-plan-action]').forEach((btn) => {
    btn.addEventListener('click', () => { submitAction = btn.getAttribute('data-plan-action'); });
  });

  document.getElementById('plan-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const form = e.target;
    const planId = document.getElementById('plan-id-input').value.trim();
    const statusVal = submitAction === 'draft' ? 'draft' : 'active';
    const assignedTo = document.getElementById('plan-user-input').value;

    const planPayload = {
      title: document.getElementById('plan-title-input').value.trim(),
      assigned_to: assignedTo ? Number(assignedTo) : null,
      start_date: document.getElementById('plan-start-input').value || todayISO(),
      end_date: document.getElementById('plan-end-input').value || todayISO(),
      daily_calorie_target: parseInt(document.getElementById('plan-target-input').value, 10) || 2200,
      notes: document.getElementById('plan-notes-input').value.trim(),
      status: statusVal,
    };

    try {
      let savedPlan;
      if (planId) {
        savedPlan = await apiFetch(`/api/diet-plans/${planId}/`, { method: 'PATCH', body: JSON.stringify(planPayload) });
        showToast('Meal plan updated.');
      } else {
        savedPlan = await apiFetch('/api/diet-plans/', { method: 'POST', body: JSON.stringify(planPayload) });
        const mealDefs = [
          { key: 'Breakfast', type: 'breakfast', time: '08:00:00', order: 1 },
          { key: 'Lunch', type: 'lunch', time: '13:00:00', order: 2 },
          { key: 'Dinner', type: 'dinner', time: '19:30:00', order: 3 },
          { key: 'Snack', type: 'evening_snack', time: '16:30:00', order: 4 },
        ];
        for (const md of mealDefs) {
          const food = form.elements[`${md.key}-food`]?.value?.trim();
          if (!food) continue;
          await apiFetch('/api/diet-plan-meals/', {
            method: 'POST',
            body: JSON.stringify({
              plan: savedPlan.id,
              meal_type: md.type,
              title: food,
              foods: form.elements[`${md.key}-qty`]?.value?.trim() || '1 serving',
              calories: parseInt(form.elements[`${md.key}-calories`]?.value || '350', 10),
              protein_g: parseFloat(form.elements[`${md.key}-protein`]?.value || '15'),
              time_suggestion: md.time,
              order: md.order,
            }),
          });
        }
        showToast(statusVal === 'active' ? 'Meal plan assigned successfully.' : 'Meal plan saved as draft.');
      }
      document.getElementById('plan-modal').style.display = 'none';
      loadPlans();
    } catch (err) {
      showToast(err.message || 'Could not save meal plan.');
    }
  });

  await loadClients();
  loadPlans();
}
