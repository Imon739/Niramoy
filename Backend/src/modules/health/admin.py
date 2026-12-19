"""Admin registration for health models."""
from django.contrib import admin
from .models import Food, MealEntry, WaterIntake, SleepRecord, WeightRecord


@admin.register(Food)
class FoodAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'calories_per_100g', 'protein_g', 'carbs_g', 'fat_g']
    list_filter = ['category', 'is_common']
    search_fields = ['name', 'name_bn']


@admin.register(MealEntry)
class MealEntryAdmin(admin.ModelAdmin):
    list_display = ['user', 'food', 'meal_type', 'quantity_g', 'calories', 'date']
    list_filter = ['meal_type', 'date']
    search_fields = ['user__username', 'food__name']


@admin.register(WaterIntake)
class WaterIntakeAdmin(admin.ModelAdmin):
    list_display = ['user', 'amount_ml', 'date', 'time']
    list_filter = ['date']


@admin.register(SleepRecord)
class SleepRecordAdmin(admin.ModelAdmin):
    list_display = ['user', 'date', 'duration_hours', 'quality']
    list_filter = ['quality', 'date']


@admin.register(WeightRecord)
class WeightRecordAdmin(admin.ModelAdmin):
    list_display = ['user', 'weight_kg', 'date']
    list_filter = ['date']
