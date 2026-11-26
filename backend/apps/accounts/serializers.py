"""Serializers for accounts app."""
from django.contrib.auth.models import User
from rest_framework import serializers
from .models import UserProfile, HealthProfile, DietitianProfile


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'is_active', 'date_joined']
        read_only_fields = ['id', 'date_joined']


class UserProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    email = serializers.EmailField(source='user.email', read_only=True)

    class Meta:
        model = UserProfile
        fields = [
            'id', 'username', 'email', 'role', 'full_name', 'phone',
            'date_of_birth', 'gender', 'avatar', 'avatar_url', 'address', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'role', 'created_at', 'updated_at']


class HealthProfileSerializer(serializers.ModelSerializer):
    bmi = serializers.SerializerMethodField()
    bmi_category = serializers.SerializerMethodField()

    class Meta:
        model = HealthProfile
        fields = [
            'id', 'height_cm', 'weight_kg', 'target_weight_kg', 'blood_group',
            'allergies', 'medical_conditions', 'dietary_preferences',
            'daily_calorie_target', 'daily_water_target_ml', 'daily_sleep_target_hours',
            'activity_level', 'bmi', 'bmi_category', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_bmi(self, obj):
        if obj.height_cm and obj.weight_kg and obj.height_cm > 0:
            h_m = obj.height_cm / 100.0
            return round(obj.weight_kg / (h_m * h_m), 1)
        return None

    def get_bmi_category(self, obj):
        bmi = self.get_bmi(obj)
        if bmi is None:
            return 'Unknown'
        if bmi < 18.5:
            return 'Underweight'
        if bmi < 25.0:
            return 'Healthy range'
        if bmi < 30.0:
            return 'Overweight'
        return 'Obese'


class DietitianProfileSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source='user.profile.full_name', read_only=True)
    email = serializers.EmailField(source='user.email', read_only=True)

    class Meta:
        model = DietitianProfile
        fields = [
            'id', 'full_name', 'email', 'specialization', 'license_number',
            'years_of_experience', 'bio', 'consultation_fee', 'is_verified',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'is_verified', 'created_at', 'updated_at']
