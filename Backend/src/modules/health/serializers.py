"""Serializers for health app."""
from rest_framework import serializers
from .models import Food, MealEntry, WaterIntake, SleepRecord, WeightRecord


class FoodSerializer(serializers.ModelSerializer):
    class Meta:
        model = Food
        fields = [
            'id', 'name', 'name_bn', 'calories_per_100g', 'protein_g',
            'carbs_g', 'fat_g', 'fiber_g', 'category', 'is_common', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class MealEntrySerializer(serializers.ModelSerializer):
    food_name = serializers.CharField(source='food.name', read_only=True)
    protein_g = serializers.SerializerMethodField()
    carbs_g = serializers.SerializerMethodField()
    fat_g = serializers.SerializerMethodField()

    class Meta:
        model = MealEntry
        fields = [
            'id', 'food', 'food_name', 'meal_type', 'quantity_g', 'calories',
            'protein_g', 'carbs_g', 'fat_g', 'date', 'time', 'notes', 'created_at'
        ]
        read_only_fields = ['id', 'calories', 'created_at']

    def get_protein_g(self, obj):
        return round((obj.food.protein_g * obj.quantity_g) / 100.0, 1)

    def get_carbs_g(self, obj):
        return round((obj.food.carbs_g * obj.quantity_g) / 100.0, 1)

    def get_fat_g(self, obj):
        return round((obj.food.fat_g * obj.quantity_g) / 100.0, 1)


class WaterIntakeSerializer(serializers.ModelSerializer):
    class Meta:
        model = WaterIntake
        fields = ['id', 'amount_ml', 'date', 'time', 'created_at']
        read_only_fields = ['id', 'created_at']


class SleepRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = SleepRecord
        fields = ['id', 'date', 'sleep_time', 'wake_time', 'duration_hours', 'quality', 'notes', 'created_at']
        read_only_fields = ['id', 'duration_hours', 'created_at']


class WeightRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = WeightRecord
        fields = ['id', 'weight_kg', 'date', 'notes', 'created_at']
        read_only_fields = ['id', 'created_at']
