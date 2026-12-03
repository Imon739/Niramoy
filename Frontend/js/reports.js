/**
 * Reports & Analytics controller (User & Admin).
 */
async function initReportsPage() {
  const session = await bootstrapProtectedPage('Reports', ['user', 'admin']);
  if (!session) return;

  async function loadReport(url, activeBtn) {
    document.querySelectorAll('.report-tabs button').forEach((b) => b.classList.remove('active'));
    if (activeBtn) activeBtn.classList.add('active');
    try {
      const data = await apiFetch(url);
      document.getElementById('rep-avg-cal').textContent = data.avg_calories || '0 kcal';
      document.getElementById('rep-cal-target').textContent = data.cal_target || '2,200 kcal';
      document.getElementById('rep-cal-subtitle').textContent = `Daily totals vs ${data.cal_target || '2,200 kcal'} target`;
      document.getElementById('rep-weight').textContent = data.weight_change || '0.0 kg';
      document.getElementById('rep-days').textContent = data.days || 7;
      document.getElementById('rep-water').textContent = data.avg_water || '0 L';
      document.getElementById('rep-sleep').textContent = data.avg_sleep || '0h 0m';
      document.getElementById('rep-period-note').textContent = `Last ${data.days || 7} days consistency`;
      document.getElementById('rep-cal-days').textContent = `${data.cal_days_met} of ${data.days} days`;
      document.getElementById('rep-cal-bar').style.width = `${data.cal_pct || 0}%`;
      document.getElementById('rep-water-days').textContent = `${data.water_days_met} of ${data.days} days`;
      document.getElementById('rep-water-bar').style.width = `${data.water_pct || 0}%`;
      document.getElementById('rep-sleep-days').textContent = `${data.sleep_days_met} of ${data.days} days`;
      document.getElementById('rep-sleep-bar').style.width = `${data.sleep_pct || 0}%`;

      const bars = document.getElementById('rep-bars');
      if (bars && Array.isArray(data.daily_points)) {
        bars.innerHTML = data.daily_points.slice(-14).map((pt) => {
          const pct = Math.min(100, Math.round((pt.calories / 2500) * 100));
          return `<div><span><i style="height:${pct}%"></i></span><small>${escapeHtml(pt.label)}</small></div>`;
        }).join('');
      }
    } catch (e) {
      console.error(e);
    }
  }

  const weeklyBtn = document.getElementById('rep-tab-weekly');
  const monthlyBtn = document.getElementById('rep-tab-monthly');
  weeklyBtn?.addEventListener('click', () => loadReport('/api/reports/weekly/', weeklyBtn));
  monthlyBtn?.addEventListener('click', () => loadReport('/api/reports/monthly/', monthlyBtn));

  loadReport('/api/reports/weekly/', weeklyBtn);
}
