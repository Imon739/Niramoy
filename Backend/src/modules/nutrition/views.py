"""Nutrition & meal plan views for NIRAMOY."""
from datetime import time as dt_time
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.models import User
from django.utils import timezone
from config.feature_flags import is_feature_frozen
from modules.accounts.views import get_base_context, role_required
from modules.accounts.activity_logger import log_activity
from modules.communication.models import Notification
from .models import DietPlan, DietPlanMeal, MealCompletion


@role_required('user')
def nutrition_view(request):
    ctx = get_base_context(request, 'Nutrition')
    today = timezone.localdate()
    plan = DietPlan.objects.filter(assigned_to=request.user, status='active').prefetch_related('meals').first()
    if not plan:
        plan = DietPlan.objects.filter(assigned_to=request.user).prefetch_related('meals').first()

    completed_ids = set()
    meals_data = []
    planned_calories = 0
    if plan:
        completed_ids = set(
            MealCompletion.objects.filter(
                user=request.user, plan_meal__plan=plan, date=today, is_completed=True
            ).values_list('plan_meal_id', flat=True)
        )
        for m in plan.meals.all():
            planned_calories += m.calories
            meals_data.append({
                'id': m.id,
                'type': m.get_meal_type_display(),
                'time': m.time_suggestion.strftime('%I:%M %p') if m.time_suggestion else '12:00 PM',
                'food': m.title,
                'qty': m.foods or m.description or '1 serving',
                'macros': f"{round(m.protein_g)}g P · {round(m.carbs_g)}g C · {round(m.fat_g)}g F",
                'calories': m.calories,
                'completed': m.id in completed_ids,
                'is_snack': 'snack' in m.meal_type,
            })

    ctx.update({
        'plan': plan,
        'meals': meals_data,
        'planned_calories': planned_calories,
        'completed_count': len(completed_ids),
        'total_meals': len(meals_data),
    })
    return render(request, 'nutrition/nutrition.html', ctx)


@role_required('user')
def toggle_meal_completion_view(request, meal_id):
    if request.method == 'POST':
        plan_meal = get_object_or_404(DietPlanMeal, id=meal_id, plan__assigned_to=request.user)
        today = timezone.localdate()
        comp, created = MealCompletion.objects.get_or_create(
            user=request.user, plan_meal=plan_meal, date=today,
            defaults={'is_completed': True, 'completed_at': timezone.now()}
        )
        if not created:
            comp.is_completed = not comp.is_completed
            comp.completed_at = timezone.now() if comp.is_completed else None
            comp.save()
        log_activity(
            user=request.user,
            action='MEAL_COMPLETION_UPDATE' if not created else 'MEAL_COMPLETION_CREATE',
            description='Updated planned meal completion.',
            related_table='meal_completions',
            related_record_id=comp.id,
            request=request,
        )
    return redirect('nutrition:nutrition')


@role_required('dietitian')
def meal_plans_view(request):
    ctx = get_base_context(request, 'Meal Plans')
    if request.method == 'POST':
        action = request.POST.get('action', 'draft')
        plan_id = request.POST.get('plan_id')
        if action == 'delete' and plan_id:
            plan = DietPlan.objects.filter(id=plan_id, dietitian=request.user).first()
            if plan:
                plan_id = plan.id
                plan.delete()
                log_activity(
                    user=request.user,
                    action='DIET_PLAN_DELETE',
                    description='Deleted a diet plan.',
                    related_table='diet_plans',
                    related_record_id=plan_id,
                    request=request,
                )
                messages.success(request, 'Meal plan deleted.')
            return redirect('nutrition:meal_plans')

        if action == 'toggle_status' and plan_id:
            plan = get_object_or_404(DietPlan, id=plan_id, dietitian=request.user)
            plan.status = 'completed' if plan.status == 'active' else 'active'
            plan.save()
            log_activity(
                user=request.user,
                action='DIET_PLAN_UPDATE',
                description='Updated diet plan status.',
                related_table='diet_plans',
                related_record_id=plan.id,
                request=request,
            )
            messages.success(request, f'Plan status updated to {plan.get_status_display()}.')
            return redirect('nutrition:meal_plans')

        title = request.POST.get('title', '').strip()
        assigned_user_id = request.POST.get('assigned_to')
        assigned_user = User.objects.filter(id=assigned_user_id).first() if assigned_user_id else None
        start_date = request.POST.get('start_date') or timezone.localdate()
        end_date = request.POST.get('end_date') or timezone.localdate()
        target = int(request.POST.get('daily_calorie_target') or 2200)
        instructions = request.POST.get('notes', '').strip()
        status_val = 'active' if action == 'assign' else 'draft'

        if plan_id:
            plan = get_object_or_404(DietPlan, id=plan_id, dietitian=request.user)
            plan.title = title
            plan.assigned_to = assigned_user
            plan.start_date = start_date
            plan.end_date = end_date
            plan.daily_calorie_target = target
            plan.notes = instructions
            plan.status = status_val
            plan.save()
            plan.meals.all().delete()
            plan_action = 'DIET_PLAN_UPDATE'
        else:
            plan = DietPlan.objects.create(
                title=title,
                dietitian=request.user,
                assigned_to=assigned_user,
                start_date=start_date,
                end_date=end_date,
                daily_calorie_target=target,
                notes=instructions,
                status=status_val,
            )
            plan_action = 'DIET_PLAN_CREATE'

        log_activity(
            user=request.user,
            action=plan_action,
            description='Saved a diet plan.',
            related_table='diet_plans',
            related_record_id=plan.id,
            request=request,
        )
        if status_val == 'active' and assigned_user:
            log_activity(
                user=request.user,
                action='DIET_PLAN_ASSIGN',
                description='Assigned a diet plan to a user.',
                related_table='diet_plans',
                related_record_id=plan.id,
                request=request,
            )

        meal_specs = [
            ('breakfast', 'Breakfast', dt_time(8, 0), 1),
            ('lunch', 'Lunch', dt_time(12, 30), 2),
            ('afternoon_snack', 'Snack', dt_time(16, 0), 3),
            ('dinner', 'Dinner', dt_time(19, 30), 4),
        ]
        for idx, (m_type, prefix, sched, order) in enumerate(meal_specs):
            food_title = request.POST.get(f'{prefix}-food', '').strip()
            if food_title:
                DietPlanMeal.objects.create(
                    plan=plan,
                    meal_type=m_type,
                    title=food_title,
                    foods=request.POST.get(f'{prefix}-qty', '1 serving'),
                    calories=int(request.POST.get(f'{prefix}-calories') or 400),
                    protein_g=float(request.POST.get(f'{prefix}-protein') or 25),
                    carbs_g=float(request.POST.get(f'{prefix}-carbs') or 45),
                    fat_g=float(request.POST.get(f'{prefix}-fat') or 14),
                    time_suggestion=sched,
                    order=order,
                )

        if status_val == 'active' and assigned_user:
            if not is_feature_frozen('realtime_notifications'):
                Notification.objects.create(
                    user=assigned_user,
                    title='New meal plan assigned',
                    message=f'Dr. {request.user.profile.full_name or request.user.username} assigned "{plan.title}".',
                    notification_type='plan_assigned',
                    link='/nutrition/',
                )
            messages.success(request, f'Meal plan "{plan.title}" assigned to {assigned_user.profile.full_name or assigned_user.username}.')
        else:
            messages.success(request, f'Meal plan "{plan.title}" saved as draft.')
        return redirect('nutrition:meal_plans')

    plans = DietPlan.objects.filter(dietitian=request.user).select_related('assigned_to', 'assigned_to__profile').prefetch_related('meals')
    users = User.objects.filter(profile__role='user').select_related('profile')
    ctx['plans'] = plans
    ctx['client_users'] = users
    return render(request, 'nutrition/meal_plans.html', ctx)
