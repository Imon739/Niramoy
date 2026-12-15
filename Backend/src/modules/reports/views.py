"""Reports views for users and admins."""
from datetime import timedelta
from django.shortcuts import render
from django.contrib import messages
from django.db.models import Avg, Sum
from django.utils import timezone
from config.feature_flags import FEATURE_FROZEN_MESSAGE, has_export_params, is_feature_frozen
from modules.accounts.models import HealthProfile
from modules.accounts.views import get_base_context, role_required
from modules.health.models import MealEntry, WaterIntake, SleepRecord, WeightRecord


def _build_report_data(user, days=7):
    today = timezone.localdate()
    start = today - timedelta(days=days - 1)
    hp, _ = HealthProfile.objects.get_or_create(user=user)
    cal_target = hp.daily_calorie_target or 2200
    water_target = hp.daily_water_target_ml or 2500
    sleep_target = hp.daily_sleep_target_hours or 8.0

    cal_days_met = 0
    water_days_met = 0
    sleep_days_met = 0
    total_cal = 0
    active_cal_days = 0
    daily_points = []

    for i in range(days):
        d = start + timedelta(days=i)
        c = MealEntry.objects.filter(user=user, date=d).aggregate(s=Sum('calories'))['s'] or 0
        w = WaterIntake.objects.filter(user=user, date=d).aggregate(s=Sum('amount_ml'))['s'] or 0
        s = SleepRecord.objects.filter(user=user, date=d).aggregate(a=Avg('duration_hours'))['a'] or 0
        if c > 0:
            total_cal += c
            active_cal_days += 1
            if c <= cal_target:
                cal_days_met += 1
        if w >= water_target:
            water_days_met += 1
        if s >= sleep_target:
            sleep_days_met += 1
        daily_points.append({'label': d.strftime('%a'), 'calories': round(c)})

    avg_cal = round(total_cal / active_cal_days) if active_cal_days else 0
    avg_water = round((WaterIntake.objects.filter(user=user, date__gte=start).aggregate(s=Sum('amount_ml'))['s'] or 0) / (days * 1000.0), 1)
    avg_sleep_val = SleepRecord.objects.filter(user=user, date__gte=start).aggregate(a=Avg('duration_hours'))['a'] or 0
    hrs = int(avg_sleep_val)
    mins = int(round((avg_sleep_val - hrs) * 60))

    weights = WeightRecord.objects.filter(user=user, date__gte=start).order_by('date')
    weight_change = round(weights.last().weight_kg - weights.first().weight_kg, 1) if weights.count() >= 2 else 0.0

    return {
        'avg_calories': f"{avg_cal:,} kcal",
        'cal_target': f"{cal_target:,} kcal",
        'weight_change': f"{weight_change:+.1f} kg",
        'avg_water': f"{avg_water} L",
        'avg_sleep': f"{hrs}h {mins}m",
        'cal_days_met': cal_days_met,
        'cal_pct': round((cal_days_met / days) * 100),
        'water_days_met': water_days_met,
        'water_pct': round((water_days_met / days) * 100),
        'sleep_days_met': sleep_days_met,
        'sleep_pct': round((sleep_days_met / days) * 100),
        'days': days,
        'daily_points': daily_points,
    }


def _unavailable_report_data(days=7):
    return {
        'avg_calories': '—',
        'cal_target': '—',
        'weight_change': '—',
        'avg_water': '—',
        'avg_sleep': '—',
        'cal_days_met': 0,
        'cal_pct': 0,
        'water_days_met': 0,
        'water_pct': 0,
        'sleep_days_met': 0,
        'sleep_pct': 0,
        'days': days,
        'daily_points': [],
    }


@role_required('user')
def reports_view(request):
    ctx = get_base_context(request, 'Reports')
    if (
        is_feature_frozen('export_reports')
        and not is_feature_frozen('reports_analytics')
        and has_export_params(request.GET)
    ):
        messages.error(request, FEATURE_FROZEN_MESSAGE)
    data = (
        _unavailable_report_data()
        if is_feature_frozen('reports_analytics')
        else _build_report_data(request.user, days=7)
    )
    ctx.update(data)
    return render(request, 'reports/reports.html', ctx)


@role_required('admin')
def admin_reports_view(request):
    ctx = get_base_context(request, 'Reports')
    if (
        is_feature_frozen('export_reports')
        and not is_feature_frozen('reports_analytics')
        and has_export_params(request.GET)
    ):
        messages.error(request, FEATURE_FROZEN_MESSAGE)
    data = (
        _unavailable_report_data()
        if is_feature_frozen('reports_analytics')
        else _build_report_data(request.user, days=7)
    )
    ctx.update(data)
    ctx['is_admin_report'] = True
    return render(request, 'reports/reports.html', ctx)
