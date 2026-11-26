"""Serializers for nutrition app."""
from rest_framework import serializers
from .models import DietPlan, DietPlanMeal, MealCompletion


class DietPlanMealSerializer(serializers.ModelSerializer):
    class Meta:
        model = DietPlanMeal
        fields = [
            'id', 'plan', 'meal_type', 'title', 'description', 'foods',
            'calories', 'protein_g', 'carbs_g', 'fat_g', 'time_suggestion',
            'day_number', 'order'
        ]
        read_only_fields = ['id']


class DietPlanSerializer(serializers.ModelSerializer):
    meals = DietPlanMealSerializer(many=True, read_only=True)
    dietitian_name = serializers.CharField(source='dietitian.profile.full_name', read_only=True)
    assigned_user_name = serializers.CharField(source='assigned_to.profile.full_name', read_only=True)

    class Meta:
        model = DietPlan
        fields = [
            'id', 'title', 'description', 'dietitian', 'dietitian_name',
            'assigned_to', 'assigned_user_name', 'status', 'start_date',
            'end_date', 'daily_calorie_target', 'notes', 'meals',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'dietitian', 'created_at', 'updated_at']


class MealCompletionSerializer(serializers.ModelSerializer):
    class Meta:
        model = MealCompletion
        fields = ['id', 'plan_meal', 'date', 'is_completed', 'notes', 'completed_at']
        read_only_fields = ['id', 'completed_at']
