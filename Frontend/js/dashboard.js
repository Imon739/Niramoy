/**
 * Dashboard controllers: User Dashboard, Dietitian Dashboard, and Admin Dashboard.
 */
async function initUserDashboard() {
  const session = await bootstrapProtectedPage('Dashboard', ['user']);
  if (!session) return;

  const profile = session.profile || {};
  const firstName = (profile.full_name || session.user?.username || 'User').split(/\s+/)[0];
  const greetEl = document.getElementById('welcome-greeting');
  if (greetEl) greetEl.textContent = `Good morning, ${firstName}!`;

  try {
    const s = await apiFetch('/api/dashboard/summary/');
    const setText = (id, val) => {
      const el = document.getElementById(id);
      if (el && val !== undefined && val !== null) el.textContent = val;
    };

    setText('current-date-label', s.current_date_label || '');
    setText('cal-consumed', s.calories_consumed);
    setText('cal-target', ` / ${s.calories_target} kcal`);
    setText('donut-cal-consumed', s.calories_consumed);

    const calCard = document.getElementById('calorie-metric');
    const calIcon = document.getElementById('cal-iconbox');
    const calPill = document.getElementById('cal-pill');
    const calBar = document.getElementById('cal-bar');
    const calNote = document.getElementById('cal-note');
    if (calBar) {
      calBar.style.width = `${s.calories_percent || 0}%`;
      calBar.style.background = s.calories_exceeded ? '#dc5656' : '#16a36a';
    }
    if (s.calories_exceeded) {
      calCard?.classList.add('exceeded');
      if (calIcon) { calIcon.className = 'iconbox red'; calIcon.innerHTML = renderIcon('bell'); }
      if (calPill) { calPill.className = 'pill pill-red'; calPill.textContent = 'Limit exceeded'; }
      if (calNote) calNote.textContent = `${s.calories_over} kcal exceeded`;
    } else {
      calCard?.classList.remove('exceeded');
      if (calIcon) { calIcon.className = 'iconbox green'; calIcon.innerHTML = renderIcon('meal'); }
      if (calPill) { calPill.className = 'pill'; calPill.textContent = 'On track'; }
      if (calNote) calNote.textContent = `${s.calories_remaining} kcal remaining`;
    }

    const donut = document.getElementById('cal-donut');
    if (donut) {
      donut.style.background = `conic-gradient(#16a36a ${s.calories_donut_percent || 0}%, #e8f3ed 0)`;
    }

    setText('protein-progress', s.protein_progress);
    setText('protein-percent', `${s.protein_percent}%`);
    setText('carbs-progress', s.carbs_progress);
    setText('carbs-percent', `${s.carbs_percent}%`);
    setText('fats-progress', s.fats_progress);
    setText('fats-percent', `${s.fats_percent}%`);

    setText('water-current', s.water_current);
    setText('water-goal', ` / ${s.water_goal} L`);
    setText('water-remaining', `${s.water_remaining} more glasses today`);
    const waterBar = document.getElementById('water-bar');
    if (waterBar) waterBar.style.width = `${s.water_percent || 0}%`;

    setText('sleep-hours', s.sleep_hours);
    setText('sleep-quality', s.sleep_quality);
    const sleepBar = document.getElementById('sleep-bar');
    if (sleepBar) sleepBar.style.width = `${s.sleep_percent || 0}%`;

    setText('weight-current', s.weight_current);
    setText('weight-change', s.weight_change);
    setText('weight-remaining', `${s.weight_remaining} kg to your target`);
    const weightBar = document.getElementById('weight-bar');
    if (weightBar) weightBar.style.width = `${s.weight_percent || 0}%`;

    setText('w-start', s.weight_start);
    setText('w-cur', s.weight_current_display);
    setText('w-target', s.weight_target);

    if (s.next_meal) {
      setText('next-meal-meta', `${s.next_meal.type} · ${s.next_meal.time}`);
      setText('next-meal-name', s.next_meal.name);
      setText('next-meal-desc', s.next_meal.desc);
      setText('next-meal-cal', `${s.next_meal.calories} kcal`);
      setText('next-meal-prot', `${s.next_meal.protein} protein`);
    }

    // Today's meals
    setText('meals-logged-count', `${s.meals_logged || 0} meals logged today`);
    const mealListEl = document.getElementById('todays-meals-list');
    if (mealListEl) {
      const todays = s.todays_meals || [];
      if (!todays.length) {
        mealListEl.innerHTML = '<div class="empty-state">No meals logged today yet. Click "Add meal" to log your first meal.</div>';
      } else {
        mealListEl.innerHTML = todays.map((m) => `
          <div>
            <span class="meal-time">${escapeHtml(m.time)}<small>${escapeHtml(m.period)}</small></span>
            <span class="meal-check">${renderIcon('check', 15)}</span>
            <p><b>${escapeHtml(m.type)}</b><small>${escapeHtml(m.food)}</small></p>
            <strong>${escapeHtml(m.calories)}</strong>
          </div>
        `).join('');
      }
    }

    // Habit insights
    const habitCard = document.getElementById('habit-insights-card');
    if (habitCard && (s.calories_exceeded || s.snack_warning)) {
      habitCard.classList.add('has-warning');
    }
    const insCalIcon = document.getElementById('insight-cal-icon');
    if (insCalIcon) {
      insCalIcon.className = `iconbox ${s.calories_exceeded ? 'red' : 'green'}`;
      insCalIcon.innerHTML = renderIcon(s.calories_exceeded ? 'bell' : 'check');
    }
    setText('insight-cal-title', `${s.calories_consumed} kcal today`);
    setText(
      'insight-cal-desc',
      s.calories_exceeded
        ? 'Your calorie consumption is higher than your daily target.'
        : `${s.calories_remaining} kcal remain in your daily target.`
    );

    const insSnackIcon = document.getElementById('insight-snack-icon');
    if (insSnackIcon) insSnackIcon.className = `iconbox ${s.snack_warning ? 'red' : 'orange'}`;
    const sc = Number(s.snack_count || 0);
    setText('insight-snack-title', `${sc} snack${sc === 1 ? '' : 's'} logged today`);
    setText(
      'insight-snack-desc',
      s.snack_warning ? 'Frequent snacking detected today.' : 'Snack frequency is within your usual range.'
    );

    const hc = Number(s.high_cal_count || 0);
    const insHighIcon = document.getElementById('insight-high-icon');
    if (insHighIcon) insHighIcon.className = `iconbox ${hc ? 'orange' : 'green'}`;
    setText('insight-high-title', `${hc} high-calorie meal${hc === 1 ? '' : 's'}`);
    setText(
      'insight-high-desc',
      hc ? 'One repeated lunch pattern was detected this week.' : 'No unusual eating pattern detected.'
    );

    const weeklyEl = document.getElementById('weekly-habits-bars');
    if (weeklyEl && Array.isArray(s.weekly_habits)) {
      weeklyEl.innerHTML = s.weekly_habits.map((d) => `
        <div>
          <span><i style="height: ${d.percent}%" class="${d.over ? 'over' : ''}"></i></span>
          <small>${escapeHtml(d.label)}</small>
        </div>
      `).join('');
    }
  } catch (e) {
    console.error(e);
  }

  // Weight progress chart
  async function renderWeightChart(days) {
    try {
      const res = await apiFetch('/api/weight/');
      const all = (res.results || res || []).slice().reverse();
      const cutoff = new Date();
      cutoff.setDate(cutoff.getDate() - days);
      const pts = all.filter((r) => new Date(r.date) >= cutoff);
      const list = pts.length ? pts : all;
      const labelsEl = document.getElementById('weight-labels');
      const lineEl = document.getElementById('weight-line');
      const polyEl = document.getElementById('weight-poly');
      if (!list.length) {
        if (labelsEl) labelsEl.innerHTML = '<span>No weight records yet</span>';
        return;
      }
      const weights = list.map((r) => parseFloat(r.weight_kg));
      const minW = Math.min(...weights) - 1;
      const maxW = Math.max(...weights) + 1;
      const span = Math.max(1, maxW - minW);
      const coords = list.map((r, i) => {
        const x = list.length === 1 ? 280 : 15 + (i / (list.length - 1)) * 530;
        const y = 140 - ((parseFloat(r.weight_kg) - minW) / span) * 110;
        return `${Math.round(x)},${Math.round(y)}`;
      }).join(' ');
      if (lineEl) lineEl.setAttribute('points', coords);
      if (polyEl) polyEl.setAttribute('points', `${coords} 545,160 15,160`);
      if (labelsEl) labelsEl.innerHTML = list.slice(-7).map((r) => `<span>${escapeHtml(r.date.slice(5))}</span>`).join('');
    } catch (e) {}
  }

  document.querySelectorAll('#weight-period button').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('#weight-period button').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      renderWeightChart(parseInt(btn.dataset.days || '30', 10));
    });
  });
  renderWeightChart(30);
}

async function initDietitianDashboard() {
  const session = await bootstrapProtectedPage('Dashboard', ['dietitian']);
  if (!session) return;

  const displayName = session.profile?.full_name || session.user?.username || 'Dietitian';
  const greetEl = document.getElementById('dietitian-greeting');
  if (greetEl) greetEl.textContent = `Good morning, ${displayName}`;

  try {
    const data = await apiFetch('/api/dashboard/overview/');
    document.getElementById('dt-total-users').textContent = data.total_users ?? 0;
    document.getElementById('dt-active-plans').textContent = data.active_plans ?? 0;
    document.getElementById('dt-draft-plans').textContent = data.draft_plans ?? 0;
    document.getElementById('dt-unread-msgs').textContent = data.unread_msgs ?? 0;

    const tbody = document.getElementById('dt-recent-users');
    if (tbody) {
      const rows = (data.recent_users || []).map((u) => `
        <div class="table-row">
          <span class="person-cell">
            <span class="avatar avatar-sm">${escapeHtml(initialsOf(u.name))}</span>
            <span><b>${escapeHtml(u.name)}</b><small>${escapeHtml(u.email)}</small></span>
          </span>
          <span>${escapeHtml(u.goal)}</span>
          <span>${escapeHtml(u.weight)}</span>
          <span><span class="pill ${u.status !== 'Active' ? 'pill-gray' : ''}">${escapeHtml(u.status)}</span></span>
          <span>${escapeHtml(u.last_active)}</span>
          <span></span>
        </div>
      `).join('');
      tbody.innerHTML = `
        <div class="table-row table-head"><span>User</span><span>Dietary preference</span><span>Weight</span><span>Status</span><span>Last active</span><span></span></div>
        ${rows || '<div class="empty-state">No assigned users found.</div>'}
      `;
    }
  } catch (e) {
    console.error(e);
  }
}

async function initAdminDashboard() {
  const session = await bootstrapProtectedPage('Dashboard', ['admin']);
  if (!session) return;

  async function loadAdminOverview() {
    try {
      const data = await apiFetch('/api/dashboard/overview/');
      document.getElementById('adm-total-users').textContent = data.total_users ?? 0;
      document.getElementById('adm-total-dietitians').textContent = data.total_dietitians ?? 0;
      document.getElementById('adm-pending-count').textContent = data.pending_count ?? 0;
      document.getElementById('adm-active-plans').textContent = data.active_plans ?? 0;
      document.getElementById('adm-meals-logged').textContent = data.total_meals_logged ?? 0;
      document.getElementById('adm-total-messages').textContent = data.total_messages ?? 0;
      document.getElementById('adm-total-blogs').textContent = data.total_blogs ?? 0;
      document.getElementById('adm-total-foods').textContent = data.total_foods ?? 0;

      const listEl = document.getElementById('adm-pending-list');
      if (listEl) {
        const pending = data.pending_approvals || [];
        if (!pending.length) {
          listEl.innerHTML = '<div class="empty-state">No pending dietitian approvals right now.</div>';
        } else {
          listEl.innerHTML = pending.map((dp) => `
            <div>
              <span class="avatar">${escapeHtml(initialsOf(dp.full_name))}</span>
              <p><b>${escapeHtml(dp.full_name)}</b><small>${escapeHtml(dp.specialization || 'Clinical Nutrition')} · ${dp.years_of_experience || 0} years experience</small></p>
              <span>Applied ${escapeHtml(formatShortDate(dp.created_at))}</span>
              <button type="button" class="btn btn-soft" data-approve-id="${dp.id}">Approve</button>
              <button type="button" class="btn btn-danger" data-reject-id="${dp.id}">Reject</button>
            </div>
          `).join('');

          listEl.querySelectorAll('[data-approve-id]').forEach((btn) => {
            btn.addEventListener('click', async () => {
              await apiFetch(`/api/auth/dietitians/${btn.getAttribute('data-approve-id')}/approve/`, { method: 'POST' });
              showToast('Dietitian approved.');
              loadAdminOverview();
            });
          });
          listEl.querySelectorAll('[data-reject-id]').forEach((btn) => {
            btn.addEventListener('click', async () => {
              await apiFetch(`/api/auth/dietitians/${btn.getAttribute('data-reject-id')}/reject/`, { method: 'POST' });
              showToast('Dietitian rejected.');
              loadAdminOverview();
            });
          });
        }
      }
    } catch (e) {
      console.error(e);
    }
  }

  loadAdminOverview();
}
