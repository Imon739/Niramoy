"""Health tracking models for NIRAMOY."""
from django.db import models
from django.contrib.auth.models import User


class Food(models.Model):
    """Food item database."""
    name = models.CharField(max_length=200)
    name_bn = models.CharField(max_length=200, blank=True, help_text="Bengali name")
    calories_per_100g = models.FloatField(default=0)
    protein_g = models.FloatField(default=0)
    carbs_g = models.FloatField(default=0)
    fat_g = models.FloatField(default=0)
    fiber_g = models.FloatField(default=0)
    category = models.CharField(max_length=50, choices=[
        ('grain', 'Grain & Cereal'),
        ('protein', 'Protein'),
        ('dairy', 'Dairy'),
        ('fruit', 'Fruit'),
        ('vegetable', 'Vegetable'),
        ('fat', 'Fat & Oil'),
        ('snack', 'Snack'),
        ('beverage', 'Beverage'),
        ('other', 'Other'),
    ], default='other')
    is_common = models.BooleanField(default=False)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        db_table = 'foods'
        ordering = ['name']


class MealEntry(models.Model):
    """Daily meal tracking entry."""
    MEAL_TYPE_CHOICES = [
        ('breakfast', 'Breakfast'),
        ('lunch', 'Lunch'),
        ('dinner', 'Dinner'),
        ('snack', 'Snack'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='meal_entries')
    food = models.ForeignKey(Food, on_delete=models.CASCADE)
    meal_type = models.CharField(max_length=20, choices=MEAL_TYPE_CHOICES)
    quantity_g = models.FloatField(default=100)
    calories = models.FloatField(default=0)
    date = models.DateField()
    time = models.TimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if self.food and self.quantity_g:
            self.calories = (self.food.calories_per_100g * self.quantity_g) / 100
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.user.username} - {self.food.name} ({self.meal_type})"

    class Meta:
        db_table = 'meal_entries'
        ordering = ['-date', '-time']


class WaterIntake(models.Model):
    """Daily water intake tracking."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='water_intakes')
    amount_ml = models.IntegerField()
    date = models.DateField()
    time = models.TimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.amount_ml}ml on {self.date}"

    class Meta:
        db_table = 'water_intakes'
        ordering = ['-date', '-time']


class SleepRecord(models.Model):
    """Sleep tracking record."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sleep_records')
    date = models.DateField()
    sleep_time = models.DateTimeField()
    wake_time = models.DateTimeField()
    duration_hours = models.FloatField(default=0)
    quality = models.CharField(max_length=20, choices=[
        ('poor', 'Poor'),
        ('fair', 'Fair'),
        ('good', 'Good'),
        ('excellent', 'Excellent'),
    ], default='good')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if self.sleep_time and self.wake_time:
            diff = self.wake_time - self.sleep_time
            self.duration_hours = round(diff.total_seconds() / 3600, 2)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.user.username} - {self.duration_hours}h on {self.date}"

    class Meta:
        db_table = 'sleep_records'
        ordering = ['-date']


class WeightRecord(models.Model):
    """Weight tracking over time."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='weight_records')
    weight_kg = models.FloatField()
    date = models.DateField()
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.weight_kg}kg on {self.date}"

    class Meta:
        db_table = 'weight_records'
        ordering = ['-date']
