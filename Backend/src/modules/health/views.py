"""Health tracking, dashboards, and food database views for NIRAMOY."""
from datetime import date, datetime, timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.models import User
from django.db.models import Sum
from django.utils import timezone
from config.feature_flags import (
    FEATURE_FROZEN_MESSAGE,
    has_search_or_filter_params,
    is_feature_frozen,
)
from modules.accounts.models import HealthProfile, DietitianProfile, UserProfile
from modules.accounts.views import get_base_context, role_required
from modules.accounts.activity_logger import log_activity
from modules.nutrition.models import DietPlan
from .models import Food, MealEntry, WaterIntake, SleepRecord, WeightRecord


def _compute_today_summary(user):
    today = timezone.localdate()
    hp, _ = HealthProfile.objects.get_or_create(user=user)
    target_cal = hp.daily_calorie_target or 2200
    water_goal = hp.daily_water_target_ml or 2500
    sleep_goal = hp.daily_sleep_target_hours or 8.0

    meals_today = MealEntry.objects.filter(user=user, date=today).select_related('food')
    calories_consumed = round(sum(m.calories for m in meals_today))
    protein_total = round(sum((m.food.protein_g * m.quantity_g) / 100.0 for m in meals_today))
    carbs_total = round(sum((m.food.carbs_g * m.quantity_g) / 100.0 for m in meals_today))
    fat_total = round(sum((m.food.fat_g * m.quantity_g) / 100.0 for m in meals_today))

    exceeded = calories_consumed > target_cal
    calories_over = max(0, calories_consumed - target_cal)
    calories_remaining = max(0, target_cal - calories_consumed)
    calories_percent = min(100, round((calories_consumed / target_cal) * 100)) if target_cal else 0

    # Snacking & eating habit insights (calculated dynamically from DB)
    snack_count = meals_today.filter(meal_type='snack').count()
    snack_warning = snack_count >= 4
    high_cal_count = meals_today.filter(calories__gte=600).count()

    # Weekly habits (last 7 days)
    weekly_habits = []
    for i in range(6, -1, -1):
        d = today - timedelta(days=i)
        day_cal = MealEntry.objects.filter(user=user, date=d).aggregate(s=Sum('calories'))['s'] or 0
        pct = min(100, round((day_cal / target_cal) * 100)) if target_cal else 0
        weekly_habits.append({
            'label': d.strftime('%a'),
            'calories': round(day_cal),
            'percent': pct,
            'over': day_cal > target_cal,
        })

    # Water
    water_ml = WaterIntake.objects.filter(user=user, date=today).aggregate(s=Sum('amount_ml'))['s'] or 0
    water_l = round(water_ml / 1000.0, 2)
    water_goal_l = round(water_goal / 1000.0, 2)
    water_percent = min(100, round((water_ml / water_goal) * 100)) if water_goal else 0
    water_remaining_glasses = max(0, round((water_goal - water_ml) / 250))

    # Sleep
    last_sleep = SleepRecord.objects.filter(user=user).first()
    if last_sleep:
        hrs = int(last_sleep.duration_hours)
        mins = int(round((last_sleep.duration_hours - hrs) * 60))
        sleep_display = f"{hrs}h {mins}m"
        sleep_quality = last_sleep.get_quality_display()
        sleep_percent = min(100, round((last_sleep.duration_hours / sleep_goal) * 100))
    else:
        sleep_display = "0h 0m"
        sleep_quality = "No data"
        sleep_percent = 0

    # Weight
    latest_weight = WeightRecord.objects.filter(user=user).first()
    first_weight = WeightRecord.objects.filter(user=user).last()
    cur_w = latest_weight.weight_kg if latest_weight else (hp.weight_kg or 72.0)
    start_w = first_weight.weight_kg if first_weight else cur_w
    target_w = hp.target_weight_kg or 68.0
    weight_diff = round(cur_w - start_w, 1)
    weight_remaining = round(max(0, cur_w - target_w), 1)
    total_to_lose = max(0.1, start_w - target_w)
    weight_percent = min(100, max(0, round(((start_w - cur_w) / total_to_lose) * 100))) if start_w > target_w else 50

    return {
        'current_date_label': today.strftime('%A, %d %B').upper(),
        'calories_consumed': f"{calories_consumed:,}",
        'calories_consumed_raw': calories_consumed,
        'calories_target': f"{target_cal:,}",
        'calories_target_raw': target_cal,
        'calories_exceeded': exceeded,
        'calories_over': f"{calories_over:,}",
        'calories_remaining': f"{calories_remaining:,}",
        'calories_percent': calories_percent,
        'calories_donut_percent': calories_percent,
        'protein_progress': f"{protein_total} of 120 g",
        'protein_percent': min(100, round((protein_total / 120) * 100)),
        'carbs_progress': f"{carbs_total} of 250 g",
        'carbs_percent': min(100, round((carbs_total / 250) * 100)),
        'fats_progress': f"{fat_total} of 70 g",
        'fats_percent': min(100, round((fat_total / 70) * 100)),
        'water_current': water_l,
        'water_goal': water_goal_l,
        'water_percent': water_percent,
        'water_remaining': water_remaining_glasses,
        'sleep_hours': sleep_display,
        'sleep_quality': sleep_quality,
        'sleep_percent': sleep_percent,
        'weight_current': f"{cur_w:.1f}",
        'weight_current_display': f"{cur_w:.1f} kg",
        'weight_start': f"{start_w:.1f} kg",
        'weight_target': f"{target_w:.1f} kg",
        'weight_change': f"{weight_diff:+.1f} kg",
        'weight_remaining': weight_remaining,
        'weight_percent': weight_percent,
        'snack_count': snack_count,
        'snack_warning': snack_warning,
        'high_cal_count': high_cal_count,
        'weekly_habits': weekly_habits,
        'meals_today': meals_today,
    }


@role_required('user')
def user_dashboard_view(request):
    ctx = get_base_context(request, 'Dashboard')
    summary = _compute_today_summary(request.user)
    ctx.update(summary)

    # Today's meals list formatted for dashboard card
    todays_meals = []
    for m in summary['meals_today']:
        todays_meals.append({
            'time': m.time.strftime('%I:%M').lstrip('0') if m.time else '12:00',
            'period': m.time.strftime('%p') if m.time else 'PM',
            'icon': 'check',
            'type': m.get_meal_type_display(),
            'food': m.food.name,
            'calories': f"{round(m.calories)} kcal",
            'muted': False,
        })
    ctx['todays_meals'] = todays_meals
    ctx['meals_logged'] = len(todays_meals)

    # Next meal from active diet plan
    active_plan = DietPlan.objects.filter(assigned_to=request.user, status='active').first()
    if active_plan:
        next_m = active_plan.meals.first()
        if next_m:
            ctx['next_meal_type'] = next_m.get_meal_type_display()
            ctx['next_meal_time'] = next_m.time_suggestion.strftime('%I:%M %p') if next_m.time_suggestion else '12:30 PM'
            ctx['next_meal_name'] = next_m.title
            ctx['next_meal_desc'] = next_m.foods or next_m.description
            ctx['next_meal_calories'] = next_m.calories
            ctx['next_meal_protein'] = f"{round(next_m.protein_g)}g"

    return render(request, 'dashboard/user_dashboard.html', ctx)


@role_required('user')
def health_profile_view(request):
    ctx = get_base_context(request, 'Health Profile')
    hp, created = HealthProfile.objects.get_or_create(user=request.user)
    if created:
        log_activity(
            user=request.user,
            action='HEALTH_PROFILE_CREATE',
            description='Created health profile.',
            related_table='health_profiles',
            related_record_id=hp.id,
            request=request,
        )
    profile = request.user.profile

    if request.method == 'POST':
        hp.height_cm = float(request.POST.get('height_cm') or hp.height_cm or 170)
        hp.weight_kg = float(request.POST.get('weight_kg') or hp.weight_kg or 70)
        hp.target_weight_kg = float(request.POST.get('target_weight_kg') or hp.target_weight_kg or 68)
        hp.activity_level = request.POST.get('activity_level', hp.activity_level)
        hp.dietary_preferences = request.POST.get('dietary_preferences', hp.dietary_preferences)
        hp.allergies = request.POST.get('allergies', '')
        hp.medical_conditions = request.POST.get('medical_conditions', '')
        hp.daily_calorie_target = int(request.POST.get('daily_calorie_target') or hp.daily_calorie_target or 2200)
        hp.save()

        gender = request.POST.get('gender', '').lower()
        if gender in ('male', 'female', 'other'):
            profile.gender = gender
        profile.save()
        log_activity(
            user=request.user,
            action='HEALTH_PROFILE_UPDATE',
            description='Updated health profile.',
            related_table='health_profiles',
            related_record_id=hp.id,
            request=request,
        )
        messages.success(request, 'Health profile saved successfully.')
        return redirect('health:health_profile')

    bmi = None
    bmi_label = 'Not calculated'
    if hp.height_cm and hp.weight_kg and hp.height_cm > 0:
        h_m = hp.height_cm / 100.0
        bmi = round(hp.weight_kg / (h_m * h_m), 1)
        if bmi < 18.5:
            bmi_label = 'Underweight'
        elif bmi < 25:
            bmi_label = 'Healthy range'
        elif bmi < 30:
            bmi_label = 'Overweight'
        else:
            bmi_label = 'Obese'

    ctx['hp'] = hp
    ctx['profile'] = profile
    ctx['bmi'] = bmi or '23.5'
    ctx['bmi_label'] = bmi_label
    return render(request, 'health/health_profile.html', ctx)


@role_required('user')
def meal_tracking_view(request):
    ctx = get_base_context(request, 'Meal Tracking')
    summary = _compute_today_summary(request.user)
    ctx.update(summary)
    meals_list = []
    for m in summary['meals_today']:
        meals_list.append({
            'id': m.id,
            'type': m.get_meal_type_display(),
            'name': m.food.name,
            'qty': f"{round(m.quantity_g)} g",
            'protein': round((m.food.protein_g * m.quantity_g) / 100.0, 1),
            'calories': round(m.calories),
        })
    ctx['meals'] = meals_list
    ctx['foods'] = Food.objects.all()[:50]
    ctx['current_date'] = timezone.localdate().strftime('%A, %B %d')
    return render(request, 'health/meal_tracking.html', ctx)


@role_required('user')
def add_meal_view(request):
    if request.method == 'POST':
        meal_id = request.POST.get('meal_id', '').strip()
        meal_type = request.POST.get('type', 'breakfast').lower()
        if meal_type == 'snacks':
            meal_type = 'snack'
        if meal_type not in ('breakfast', 'lunch', 'dinner', 'snack'):
            meal_type = 'snack'
        food_name = request.POST.get('food', '').strip()
        qty_str = request.POST.get('qty', '100').strip()
        calories_val = float(request.POST.get('calories') or 350)

        qty_g = 100.0
        for token in qty_str.split():
            try:
                qty_g = float(token)
                break
            except ValueError:
                continue

        food = Food.objects.filter(name__iexact=food_name).first()
        if not food:
            cal_per_100 = (calories_val * 100.0 / qty_g) if qty_g > 0 else calories_val
            food = Food.objects.create(
                name=food_name or 'Custom Meal',
                calories_per_100g=cal_per_100,
                protein_g=20.0,
                carbs_g=35.0,
                fat_g=10.0,
                created_by=request.user,
            )
            log_activity(
                user=request.user,
                action='FOOD_CREATE',
                description='Added a custom food item.',
                related_table='foods',
                related_record_id=food.id,
                request=request,
            )

        if meal_id and meal_id.isdigit():
            entry = MealEntry.objects.filter(id=int(meal_id), user=request.user).first()
            if entry:
                entry.food = food
                entry.meal_type = meal_type
                entry.quantity_g = qty_g
                entry.notes = qty_str
                entry.save()
                MealEntry.objects.filter(id=entry.id).update(calories=calories_val)
                log_activity(
                    user=request.user,
                    action='MEAL_UPDATE',
                    description='Updated a meal entry.',
                    related_table='meal_entries',
                    related_record_id=entry.id,
                    request=request,
                )
                messages.success(request, f"Updated {food.name} ({round(calories_val)} kcal).")
                return redirect('health:meal_tracking')

        entry = MealEntry.objects.create(
            user=request.user,
            food=food,
            meal_type=meal_type,
            quantity_g=qty_g,
            calories=calories_val,
            date=timezone.localdate(),
            time=timezone.localtime().time(),
            notes=qty_str,
        )
        MealEntry.objects.filter(id=entry.id).update(calories=calories_val)
        log_activity(
            user=request.user,
            action='MEAL_CREATE',
            description='Logged a meal entry.',
            related_table='meal_entries',
            related_record_id=entry.id,
            request=request,
        )
        messages.success(request, f"Logged {food.name} ({round(calories_val)} kcal).")
    return redirect('health:meal_tracking')


@role_required('user')
def delete_meal_view(request, meal_id):
    if request.method == 'POST':
        entry = MealEntry.objects.filter(id=meal_id, user=request.user).first()
        if entry:
            entry_id = entry.id
            entry.delete()
            log_activity(
                user=request.user,
                action='MEAL_DELETE',
                description='Deleted a meal entry.',
                related_table='meal_entries',
                related_record_id=entry_id,
                request=request,
            )
            messages.success(request, 'Meal entry deleted.')
    return redirect('health:meal_tracking')


@role_required('user')
def water_tracking_view(request):
    ctx = get_base_context(request, 'Water Tracking')
    today = timezone.localdate()
    if request.method == 'POST':
        amount = int(request.POST.get('amount_ml') or 250)
        intake = WaterIntake.objects.create(
            user=request.user,
            amount_ml=amount,
            date=today,
            time=timezone.localtime().time(),
        )
        log_activity(
            user=request.user,
            action='WATER_INTAKE_CREATE',
            description='Recorded water intake.',
            related_table='water_intakes',
            related_record_id=intake.id,
            request=request,
        )
        messages.success(request, f'Added {amount} ml of water.')
        return redirect('health:water_tracking')

    hp, _ = HealthProfile.objects.get_or_create(user=request.user)
    goal = hp.daily_water_target_ml or 2500
    total_today = WaterIntake.objects.filter(user=request.user, date=today).aggregate(s=Sum('amount_ml'))['s'] or 0
    history = WaterIntake.objects.filter(user=request.user)[:10]
    ctx.update({
        'water_total': total_today,
        'water_goal': goal,
        'water_percent': min(100, round((total_today / goal) * 100)) if goal else 0,
        'history': history,
    })
    return render(request, 'health/water_tracking.html', ctx)


@role_required('user')
def sleep_tracking_view(request):
    ctx = get_base_context(request, 'Sleep Tracking')
    today = timezone.localdate()
    if request.method == 'POST':
        hours = float(request.POST.get('duration_hours') or 7.5)
        quality = request.POST.get('quality', 'good')
        wake_dt = timezone.now()
        sleep_dt = wake_dt - timedelta(hours=hours)
        record = SleepRecord.objects.create(
            user=request.user,
            date=today,
            sleep_time=sleep_dt,
            wake_time=wake_dt,
            duration_hours=hours,
            quality=quality,
        )
        log_activity(
            user=request.user,
            action='SLEEP_RECORD_CREATE',
            description='Recorded sleep.',
            related_table='sleep_records',
            related_record_id=record.id,
            request=request,
        )
        messages.success(request, f'Logged {hours} hours of sleep.')
        return redirect('health:sleep_tracking')

    hp, _ = HealthProfile.objects.get_or_create(user=request.user)
    goal = hp.daily_sleep_target_hours or 8.0
    latest = SleepRecord.objects.filter(user=request.user).first()
    hours = latest.duration_hours if latest else 0
    history = SleepRecord.objects.filter(user=request.user)[:10]
    ctx.update({
        'sleep_hours': hours,
        'sleep_goal': goal,
        'sleep_percent': min(100, round((hours / goal) * 100)) if goal else 0,
        'history': history,
    })
    return render(request, 'health/sleep_tracking.html', ctx)


@role_required('user')
def weight_tracking_view(request):
    ctx = get_base_context(request, 'Weight Tracking')
    today = timezone.localdate()
    if request.method == 'POST':
        w = float(request.POST.get('weight_kg') or 72.0)
        record = WeightRecord.objects.create(user=request.user, weight_kg=w, date=today)
        HealthProfile.objects.filter(user=request.user).update(weight_kg=w)
        log_activity(
            user=request.user,
            action='WEIGHT_RECORD_CREATE',
            description='Recorded a weight measurement.',
            related_table='weight_records',
            related_record_id=record.id,
            request=request,
        )
        messages.success(request, f'Recorded weight: {w} kg.')
        return redirect('health:weight_tracking')

    hp, _ = HealthProfile.objects.get_or_create(user=request.user)
    goal = hp.target_weight_kg or 68.0
    latest = WeightRecord.objects.filter(user=request.user).first()
    current = latest.weight_kg if latest else (hp.weight_kg or 72.0)
    history = WeightRecord.objects.filter(user=request.user)[:10]
    ctx.update({
        'weight_current': current,
        'weight_goal': goal,
        'history': history,
    })
    return render(request, 'health/weight_tracking.html', ctx)


@role_required('user')
def settings_view(request):
    ctx = get_base_context(request, 'Settings')
    return render(request, 'health/settings.html', ctx)


@role_required('dietitian')
def dietitian_dashboard_view(request):
    from modules.communication.models import ChatMessage
    ctx = get_base_context(request, 'Dashboard')
    total_users = User.objects.filter(profile__role='user').count()
    active_plans = DietPlan.objects.filter(dietitian=request.user, status='active').count()
    draft_plans = DietPlan.objects.filter(dietitian=request.user, status='draft').count()
    unread_msgs = ChatMessage.objects.filter(conversation__dietitian=request.user, is_read=False).exclude(sender=request.user).count()

    recent_users = []
    for u in User.objects.filter(profile__role='user').select_related('profile', 'health_profile')[:4]:
        hp = getattr(u, 'health_profile', None)
        recent_users.append({
            'name': u.profile.full_name or u.username,
            'email': u.email,
            'goal': hp.get_dietary_preferences_display() if hp else 'Balanced diet',
            'weight': f"{hp.weight_kg} kg" if hp and hp.weight_kg else '—',
            'status': 'Active' if u.is_active else 'Inactive',
            'last_active': u.last_login.strftime('%b %d') if u.last_login else 'Today',
        })

    ctx.update({
        'total_users': total_users,
        'active_plans': active_plans,
        'draft_plans': draft_plans,
        'unread_msgs': unread_msgs,
        'recent_users': recent_users,
    })
    return render(request, 'dashboard/dietitian_dashboard.html', ctx)


@role_required('admin')
def admin_dashboard_view(request):
    from modules.blog.models import BlogPost
    from modules.communication.models import ChatMessage
    ctx = get_base_context(request, 'Dashboard')
    total_users = User.objects.filter(profile__role='user').count()
    total_dietitians = User.objects.filter(profile__role='dietitian', is_active=True).count()
    pending_approvals = DietitianProfile.objects.filter(is_verified=False, user__is_active=True).select_related('user', 'user__profile')
    active_plans = DietPlan.objects.filter(status='active').count()

    ctx.update({
        'total_users': total_users,
        'total_dietitians': total_dietitians,
        'pending_count': pending_approvals.count(),
        'pending_approvals': pending_approvals[:5],
        'active_plans': active_plans,
        'total_meals_logged': MealEntry.objects.count(),
        'total_messages': ChatMessage.objects.count(),
        'total_blogs': BlogPost.objects.filter(status='published').count(),
        'total_foods': Food.objects.count(),
    })
    return render(request, 'dashboard/admin_dashboard.html', ctx)


@role_required('admin')
def food_database_view(request):
    ctx = get_base_context(request, 'Food Database')
    if request.method == 'POST':
        action = request.POST.get('action', 'add')
        food_id = request.POST.get('food_id')
        if action == 'delete' and food_id:
            food = Food.objects.filter(id=food_id).first()
            if food:
                food_pk = food.id
                food.delete()
                log_activity(
                    user=request.user,
                    action='FOOD_DELETE',
                    description='Removed a food database item.',
                    related_table='foods',
                    related_record_id=food_pk,
                    request=request,
                )
                messages.success(request, 'Food item deleted.')
        elif food_id and food_id.isdigit():
            food = get_object_or_404(Food, id=int(food_id))
            food.name = request.POST.get('name', food.name).strip()
            food.category = request.POST.get('category', food.category).lower()
            food.calories_per_100g = float(request.POST.get('calories') or food.calories_per_100g)
            food.protein_g = float(request.POST.get('protein') or 0)
            food.carbs_g = float(request.POST.get('carbs') or 0)
            food.fat_g = float(request.POST.get('fat') or 0)
            food.fiber_g = float(request.POST.get('fiber') or 0)
            food.save()
            log_activity(
                user=request.user,
                action='FOOD_UPDATE',
                description='Updated a food database item.',
                related_table='foods',
                related_record_id=food.id,
                request=request,
            )
            messages.success(request, f'Updated "{food.name}".')
        else:
            food = Food.objects.create(
                name=request.POST.get('name', '').strip(),
                category=request.POST.get('category', 'other').lower(),
                calories_per_100g=float(request.POST.get('calories') or 100),
                protein_g=float(request.POST.get('protein') or 0),
                carbs_g=float(request.POST.get('carbs') or 0),
                fat_g=float(request.POST.get('fat') or 0),
                fiber_g=float(request.POST.get('fiber') or 0),
                is_common=True,
                created_by=request.user,
            )
            log_activity(
                user=request.user,
                action='FOOD_CREATE',
                description='Added a food database item.',
                related_table='foods',
                related_record_id=food.id,
                request=request,
            )
            messages.success(request, 'Food item added to database.')
        return redirect('health:food_database')

    q = request.GET.get('q', '').strip()
    foods = Food.objects.all()
    if is_feature_frozen('advanced_search_filtering') and has_search_or_filter_params(request.GET):
        messages.error(request, FEATURE_FROZEN_MESSAGE)
        q = ''
    elif q:
        foods = foods.filter(name__icontains=q)
    ctx['foods'] = foods
    ctx['query'] = q
    return render(request, 'admin_panel/food_database.html', ctx)


@role_required('admin')
def admin_settings_view(request):
    ctx = get_base_context(request, 'Settings')
    return render(request, 'health/settings.html', ctx)
