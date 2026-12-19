"""User account models for NIRAMOY."""
from django.db import models
from django.contrib.auth.models import User


class UserProfile(models.Model):
    """Extended user profile with role and personal info."""
    ROLE_CHOICES = [
        ('user', 'User'),
        ('dietitian', 'Dietitian'),
        ('admin', 'Admin'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='user')
    full_name = models.CharField(max_length=150, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=10, choices=[
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other'),
    ], blank=True)
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    avatar_url = models.URLField(max_length=500, blank=True)
    google_id = models.CharField(max_length=255, blank=True)
    address = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} - {self.role}"

    class Meta:
        db_table = 'user_profiles'


class HealthProfile(models.Model):
    """Health-specific profile data."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='health_profile')
    height_cm = models.FloatField(null=True, blank=True)
    weight_kg = models.FloatField(null=True, blank=True)
    blood_group = models.CharField(max_length=5, blank=True)
    allergies = models.TextField(blank=True)
    medical_conditions = models.TextField(blank=True)
    dietary_preferences = models.CharField(max_length=50, choices=[
        ('none', 'None'),
        ('vegetarian', 'Vegetarian'),
        ('vegan', 'Vegan'),
        ('keto', 'Keto'),
        ('halal', 'Halal'),
    ], default='none')
    daily_calorie_target = models.IntegerField(default=2000)
    daily_water_target_ml = models.IntegerField(default=2500)
    daily_sleep_target_hours = models.FloatField(default=8.0)
    target_weight_kg = models.FloatField(null=True, blank=True)
    activity_level = models.CharField(max_length=20, choices=[
        ('sedentary', 'Sedentary'),
        ('light', 'Lightly Active'),
        ('moderate', 'Moderately Active'),
        ('active', 'Active'),
        ('very_active', 'Very Active'),
    ], default='moderate')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Health Profile - {self.user.username}"

    class Meta:
        db_table = 'health_profiles'


class DietitianProfile(models.Model):
    """Extended profile for dietitian users."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='dietitian_profile')
    specialization = models.CharField(max_length=200, blank=True)
    license_number = models.CharField(max_length=50, blank=True)
    years_of_experience = models.IntegerField(default=0)
    bio = models.TextField(blank=True)
    consultation_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Dietitian - {self.user.username}"

    class Meta:
        db_table = 'dietitian_profiles'


class ActivityLog(models.Model):
    """Store user activities in NIRAMOY."""

    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='activity_logs'
    )

    username = models.CharField(max_length=150, blank=True)
    email = models.EmailField(blank=True)
    full_name = models.CharField(max_length=150, blank=True)
    user_role = models.CharField(max_length=20, blank=True, db_index=True)
    action = models.CharField(max_length=100, db_index=True)

    description = models.TextField()

    related_table = models.CharField(
        max_length=100,
        blank=True
    )

    related_record_id = models.PositiveIntegerField(
        null=True,
        blank=True
    )

    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)

    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True
    )

    def __str__(self):
        return f"{self.username or self.user_id or 'Anonymous'} - {self.action}"

    class Meta:
        db_table = 'activity_logs'
        ordering = ['-created_at']
