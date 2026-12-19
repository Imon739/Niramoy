"""Admin registration for accounts models."""
from django.contrib import admin
from .models import UserProfile, HealthProfile, DietitianProfile
from .activity_logger import log_activity


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'role', 'full_name', 'phone', 'created_at']
    list_filter = ['role']
    search_fields = ['user__username', 'user__email', 'full_name']

    def save_model(self, request, obj, form, change):
        previous_role = None
        if change:
            previous_role = UserProfile.objects.filter(pk=obj.pk).values_list('role', flat=True).first()
        super().save_model(request, obj, form, change)
        if not change:
            log_activity(
                user=request.user,
                action='PROFILE_CREATE',
                description='Created account profile.',
                related_table='user_profiles',
                related_record_id=obj.pk,
                request=request,
            )
        elif previous_role != obj.role:
            log_activity(
                user=request.user,
                action='ROLE_CHANGE',
                description='Changed a user role.',
                related_table='user_profiles',
                related_record_id=obj.pk,
                request=request,
            )
        elif change:
            log_activity(
                user=request.user,
                action='USER_PROFILE_UPDATE',
                description='Updated a user profile.',
                related_table='user_profiles',
                related_record_id=obj.pk,
                request=request,
            )


@admin.register(HealthProfile)
class HealthProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'weight_kg', 'target_weight_kg', 'daily_calorie_target', 'activity_level']
    search_fields = ['user__username']


@admin.register(DietitianProfile)
class DietitianProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'specialization', 'years_of_experience', 'is_verified']
    list_filter = ['is_verified']
    search_fields = ['user__username', 'specialization']
