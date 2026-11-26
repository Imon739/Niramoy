"""Admin registration for accounts models."""
from django.contrib import admin
from .models import UserProfile, HealthProfile, DietitianProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'role', 'full_name', 'phone', 'created_at']
    list_filter = ['role']
    search_fields = ['user__username', 'user__email', 'full_name']


@admin.register(HealthProfile)
class HealthProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'weight_kg', 'target_weight_kg', 'daily_calorie_target', 'activity_level']
    search_fields = ['user__username']


@admin.register(DietitianProfile)
class DietitianProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'specialization', 'years_of_experience', 'is_verified']
    list_filter = ['is_verified']
    search_fields = ['user__username', 'specialization']
