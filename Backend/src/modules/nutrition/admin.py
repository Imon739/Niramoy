"""Admin registration for nutrition models."""
from django.contrib import admin
from .models import DietPlan, DietPlanMeal, MealCompletion


class DietPlanMealInline(admin.TabularInline):
    model = DietPlanMeal
    extra = 0


@admin.register(DietPlan)
class DietPlanAdmin(admin.ModelAdmin):
    list_display = ['title', 'dietitian', 'assigned_to', 'status', 'daily_calorie_target', 'start_date', 'end_date']
    list_filter = ['status']
    inlines = [DietPlanMealInline]


@admin.register(MealCompletion)
class MealCompletionAdmin(admin.ModelAdmin):
    list_display = ['user', 'plan_meal', 'date', 'is_completed']
    list_filter = ['is_completed', 'date']
