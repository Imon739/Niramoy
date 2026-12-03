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
    user_id = serializers.IntegerField(source='user.id', read_only=True)
    username = serializers.CharField(source='user.username', read_only=True)
    email = serializers.EmailField(source='user.email', read_only=True)
    is_active = serializers.BooleanField(source='user.is_active', read_only=True)
    last_login = serializers.DateTimeField(source='user.last_login', read_only=True)
    weight_kg = serializers.SerializerMethodField()
    dietary_preferences = serializers.SerializerMethodField()

    class Meta:
        model = UserProfile
        fields = [
            'id', 'user_id', 'username', 'email', 'role', 'full_name', 'phone',
            'date_of_birth', 'gender', 'avatar', 'avatar_url', 'address',
            'is_active', 'last_login', 'weight_kg', 'dietary_preferences',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'user_id', 'role', 'is_active', 'last_login', 'created_at', 'updated_at']

    def get_weight_kg(self, obj):
        hp = getattr(obj.user, 'health_profile', None)
        return hp.weight_kg if hp else None

    def get_dietary_preferences(self, obj):
        hp = getattr(obj.user, 'health_profile', None)
        return hp.get_dietary_preferences_display() if hp else 'General'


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
    user_id = serializers.IntegerField(source='user.id', read_only=True)
    full_name = serializers.CharField(source='user.profile.full_name', read_only=True)
    email = serializers.EmailField(source='user.email', read_only=True)
    is_active = serializers.BooleanField(source='user.is_active', read_only=True)

    class Meta:
        model = DietitianProfile
        fields = [
            'id', 'user_id', 'full_name', 'email', 'specialization', 'license_number',
            'years_of_experience', 'bio', 'consultation_fee', 'is_verified', 'is_active',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'user_id', 'is_verified', 'is_active', 'created_at', 'updated_at']
