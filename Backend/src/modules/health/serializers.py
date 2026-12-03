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
    food = serializers.PrimaryKeyRelatedField(queryset=Food.objects.all(), required=False)
    food_name = serializers.CharField(required=False, allow_blank=True)
    calories = serializers.FloatField(required=False)
    protein_g = serializers.SerializerMethodField()
    carbs_g = serializers.SerializerMethodField()
    fat_g = serializers.SerializerMethodField()

    class Meta:
        model = MealEntry
        fields = [
            'id', 'food', 'food_name', 'meal_type', 'quantity_g', 'calories',
            'protein_g', 'carbs_g', 'fat_g', 'date', 'time', 'notes', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['food_name'] = instance.food.name
        return data

    def create(self, validated_data):
        custom_name = (validated_data.pop('food_name', '') or '').strip()
        explicit_calories = validated_data.pop('calories', None)
        food = validated_data.get('food')
        qty_g = float(validated_data.get('quantity_g') or 100)
        if not food:
            food = Food.objects.filter(name__iexact=custom_name).first()
            if not food:
                cal_val = float(explicit_calories or 350)
                cal_per_100 = (cal_val * 100.0 / qty_g) if qty_g > 0 else cal_val
                food = Food.objects.create(
                    name=custom_name or 'Custom Meal',
                    calories_per_100g=cal_per_100,
                    protein_g=20.0,
                    carbs_g=35.0,
                    fat_g=10.0,
                    created_by=validated_data.get('user'),
                )
            validated_data['food'] = food
        if explicit_calories is not None:
            validated_data['calories'] = float(explicit_calories)
        entry = super().create(validated_data)
        if explicit_calories is not None:
            MealEntry.objects.filter(id=entry.id).update(calories=float(explicit_calories))
            entry.calories = float(explicit_calories)
        return entry

    def update(self, instance, validated_data):
        custom_name = (validated_data.pop('food_name', '') or '').strip()
        explicit_calories = validated_data.pop('calories', None)
        if custom_name and 'food' not in validated_data:
            qty_g = float(validated_data.get('quantity_g') or instance.quantity_g or 100)
            food = Food.objects.filter(name__iexact=custom_name).first()
            if not food:
                cal_val = float(explicit_calories or instance.calories or 350)
                cal_per_100 = (cal_val * 100.0 / qty_g) if qty_g > 0 else cal_val
                food = Food.objects.create(
                    name=custom_name,
                    calories_per_100g=cal_per_100,
                    protein_g=20.0,
                    carbs_g=35.0,
                    fat_g=10.0,
                    created_by=instance.user,
                )
            validated_data['food'] = food
        entry = super().update(instance, validated_data)
        if explicit_calories is not None:
            MealEntry.objects.filter(id=entry.id).update(calories=float(explicit_calories))
            entry.calories = float(explicit_calories)
        return entry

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
