"""Nutrition and diet plan models for NIRAMOY."""
from django.db import models
from django.contrib.auth.models import User


class DietPlan(models.Model):
    """Diet plan created by dietitians for users."""
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    dietitian = models.ForeignKey(
        User, on_delete=models.CASCADE,
        related_name='created_plans',
        limit_choices_to={'profile__role': 'dietitian'}
    )
    assigned_to = models.ForeignKey(
        User, on_delete=models.CASCADE,
        related_name='assigned_plans',
        null=True, blank=True
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    daily_calorie_target = models.IntegerField(default=2000)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.title} by {self.dietitian.username}"

    class Meta:
        db_table = 'diet_plans'
        ordering = ['-created_at']


class DietPlanMeal(models.Model):
    """Individual meal within a diet plan."""
    MEAL_TYPE_CHOICES = [
        ('breakfast', 'Breakfast'),
        ('morning_snack', 'Morning Snack'),
        ('lunch', 'Lunch'),
        ('afternoon_snack', 'Afternoon Snack'),
        ('dinner', 'Dinner'),
        ('evening_snack', 'Evening Snack'),
    ]

    plan = models.ForeignKey(DietPlan, on_delete=models.CASCADE, related_name='meals')
    meal_type = models.CharField(max_length=20, choices=MEAL_TYPE_CHOICES)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    foods = models.TextField(blank=True, help_text="Comma-separated food items")
    calories = models.IntegerField(default=0)
    protein_g = models.FloatField(default=0)
    carbs_g = models.FloatField(default=0)
    fat_g = models.FloatField(default=0)
    time_suggestion = models.TimeField(null=True, blank=True)
    day_number = models.IntegerField(default=1, help_text="Day of the plan")
    order = models.IntegerField(default=0)

    def __str__(self):
        return f"{self.plan.title} - Day {self.day_number} - {self.meal_type}"

    class Meta:
        db_table = 'diet_plan_meals'
        ordering = ['day_number', 'order']


class MealCompletion(models.Model):
    """Tracks completion of planned meals by users."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='meal_completions')
    plan_meal = models.ForeignKey(DietPlanMeal, on_delete=models.CASCADE, related_name='completions')
    date = models.DateField()
    is_completed = models.BooleanField(default=False)
    notes = models.TextField(blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.plan_meal} ({'Done' if self.is_completed else 'Pending'})"

    class Meta:
        db_table = 'meal_completions'
        unique_together = ['user', 'plan_meal', 'date']
        ordering = ['-date']
