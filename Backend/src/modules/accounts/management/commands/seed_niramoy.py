"""Management command to seed NIRAMOY with realistic initial data."""
from datetime import timedelta, time as dt_time
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.contrib.sites.models import Site
from django.utils import timezone
from modules.accounts.models import UserProfile, HealthProfile, DietitianProfile
from modules.health.models import Food, MealEntry, WaterIntake, SleepRecord, WeightRecord
from modules.nutrition.models import DietPlan, DietPlanMeal
from modules.blog.models import BlogPost
from modules.communication.models import Conversation, ChatMessage, Notification


class Command(BaseCommand):
    help = 'Seed NIRAMOY database with demo users, foods, meals, diet plans, and blog posts'

    def handle(self, *args, **options):
        Site.objects.update_or_create(id=1, defaults={'domain': '127.0.0.1:8000', 'name': 'NIRAMOY'})
        today = timezone.localdate()

        # 1. Users
        user_obj, _ = User.objects.get_or_create(username='alex', defaults={'email': 'user@smarthealth.demo'})
        user_obj.set_password('user123')
        user_obj.save()
        UserProfile.objects.update_or_create(
            user=user_obj, defaults={'role': 'user', 'full_name': 'Alex Morgan', 'gender': 'male'}
        )
        HealthProfile.objects.update_or_create(
            user=user_obj,
            defaults={
                'height_cm': 175, 'weight_kg': 72.0, 'target_weight_kg': 68.0,
                'daily_calorie_target': 2200, 'daily_water_target_ml': 2500,
                'daily_sleep_target_hours': 8.0, 'allergies': 'Peanuts',
            }
        )

        diet_obj, _ = User.objects.get_or_create(username='drmaya', defaults={'email': 'dietitian@smarthealth.demo'})
        diet_obj.set_password('diet123')
        diet_obj.save()
        UserProfile.objects.update_or_create(
            user=diet_obj, defaults={'role': 'dietitian', 'full_name': 'Dr. Maya Chen', 'phone': '+880 1712 345 678'}
        )
        DietitianProfile.objects.update_or_create(
            user=diet_obj,
            defaults={
                'specialization': 'Weight Management & Clinical Nutrition',
                'license_number': 'RD-10294',
                'years_of_experience': 8,
                'bio': 'Registered dietitian focused on sustainable, evidence-based nutrition care.',
                'is_verified': True,
            }
        )

        admin_obj, _ = User.objects.get_or_create(username='sysadmin', defaults={'email': 'admin@smarthealth.demo'})
        admin_obj.set_password('admin123')
        admin_obj.is_staff = True
        admin_obj.is_superuser = True
        admin_obj.save()
        UserProfile.objects.update_or_create(
            user=admin_obj, defaults={'role': 'admin', 'full_name': 'System Admin'}
        )

        # Ensure configured admin emails (including 2nd admin) have admin privileges if present
        import os
        raw_admins = os.getenv('ADMIN_EMAILS') or os.getenv('ADMIN_EMAIL') or ''
        for idx, adm_email in enumerate([e.strip().lower() for e in raw_admins.split(',') if e.strip()], start=1):
            adm_user = User.objects.filter(email__iexact=adm_email).first()
            if not adm_user:
                base_u = adm_email.split('@')[0]
                uname = base_u if not User.objects.filter(username=base_u).exists() else f"{base_u}_admin{idx}"
                adm_user = User.objects.create_user(username=uname, email=adm_email)
                adm_user.set_unusable_password()
            adm_user.is_staff = True
            adm_user.is_superuser = True
            adm_user.save()
            UserProfile.objects.update_or_create(
                user=adm_user, defaults={'role': 'admin', 'full_name': f'Admin ({adm_email.split("@")[0]})'}
            )

        # Pending dietitian for admin approval testing
        pend_obj, _ = User.objects.get_or_create(username='emilyfoster', defaults={'email': 'emily@smarthealth.demo'})
        pend_obj.set_password('diet123')
        pend_obj.save()
        UserProfile.objects.update_or_create(
            user=pend_obj, defaults={'role': 'dietitian', 'full_name': 'Dr. Emily Foster'}
        )
        DietitianProfile.objects.update_or_create(
            user=pend_obj,
            defaults={'specialization': 'MSc Clinical Nutrition', 'years_of_experience': 6, 'is_verified': False}
        )

        # 2. Foods
        foods_seed = [
            ('Oatmeal with banana', 'grain', 152, 5.6, 27.0, 2.5, 4.0),
            ('Grilled chicken rice bowl', 'protein', 165, 14.0, 18.0, 4.0, 1.5),
            ('Greek yogurt & almonds', 'snack', 105, 9.0, 4.5, 5.5, 1.0),
            ('Brown rice', 'grain', 123, 2.7, 25.6, 1.0, 1.6),
            ('Chicken breast', 'protein', 165, 31.0, 0.0, 3.6, 0.0),
            ('Atlantic salmon', 'protein', 208, 20.0, 0.0, 13.0, 0.0),
            ('Broccoli', 'vegetable', 34, 2.8, 7.0, 0.4, 2.6),
        ]
        food_objs = {}
        for name, cat, cal, p, c, f, fib in foods_seed:
            obj, _ = Food.objects.get_or_create(
                name=name,
                defaults={
                    'category': cat, 'calories_per_100g': cal,
                    'protein_g': p, 'carbs_g': c, 'fat_g': f, 'fiber_g': fib, 'is_common': True,
                }
            )
            food_objs[name] = obj

        # 3. Today's Meals for Alex
        if not MealEntry.objects.filter(user=user_obj, date=today).exists():
            MealEntry.objects.create(user=user_obj, food=food_objs['Oatmeal with banana'], meal_type='breakfast', quantity_g=250, date=today, time=dt_time(8, 10))
            MealEntry.objects.create(user=user_obj, food=food_objs['Grilled chicken rice bowl'], meal_type='lunch', quantity_g=370, date=today, time=dt_time(12, 35))
            MealEntry.objects.create(user=user_obj, food=food_objs['Greek yogurt & almonds'], meal_type='snack', quantity_g=180, date=today, time=dt_time(16, 20))

        # 4. Water, Sleep, Weight
        if not WaterIntake.objects.filter(user=user_obj, date=today).exists():
            WaterIntake.objects.create(user=user_obj, amount_ml=1500, date=today, time=dt_time(11, 0))
        if not SleepRecord.objects.filter(user=user_obj).exists():
            now = timezone.now()
            SleepRecord.objects.create(user=user_obj, date=today, sleep_time=now - timedelta(hours=7.5), wake_time=now, duration_hours=7.5, quality='good')
        if not WeightRecord.objects.filter(user=user_obj).exists():
            WeightRecord.objects.create(user=user_obj, weight_kg=73.4, date=today - timedelta(days=6))
            WeightRecord.objects.create(user=user_obj, weight_kg=72.0, date=today)

        # 5. Diet Plan
        plan, created = DietPlan.objects.get_or_create(
            title='Balanced Weight Management',
            dietitian=diet_obj,
            assigned_to=user_obj,
            defaults={
                'status': 'active',
                'start_date': today,
                'end_date': today + timedelta(days=28),
                'daily_calorie_target': 2200,
                'notes': 'Drink a glass of water before meals. Keep added salt low and follow the listed portions.',
            }
        )
        if created:
            DietPlanMeal.objects.create(plan=plan, meal_type='breakfast', title='Veggie omelette & whole-grain toast', foods='2 eggs + 2 slices', calories=410, protein_g=28, carbs_g=38, fat_g=16, time_suggestion=dt_time(8, 0), order=1)
            DietPlanMeal.objects.create(plan=plan, meal_type='lunch', title='Herbed chicken quinoa bowl', foods='1 bowl (420 g)', calories=560, protein_g=42, carbs_g=64, fat_g=14, time_suggestion=dt_time(12, 30), order=2)
            DietPlanMeal.objects.create(plan=plan, meal_type='afternoon_snack', title='Apple with almond butter', foods='1 apple + 1 tbsp', calories=210, protein_g=5, carbs_g=29, fat_g=10, time_suggestion=dt_time(16, 0), order=3)
            DietPlanMeal.objects.create(plan=plan, meal_type='dinner', title='Baked salmon, rice & greens', foods='150 g + 1 cup', calories=520, protein_g=38, carbs_g=56, fat_g=17, time_suggestion=dt_time(19, 30), order=4)

        # 6. Blog Posts
        BlogPost.objects.get_or_create(
            slug='building-a-balanced-plate',
            defaults={
                'title': 'Building a Balanced Plate That Keeps You Energized',
                'author': diet_obj,
                'category': 'nutrition',
                'excerpt': 'A practical guide to portions, food variety, and steady energy throughout your day.',
                'content': 'A balanced plate is one of the simplest tools for creating nutritious meals without complicated calculations. Fill half your plate with colorful vegetables, one quarter with a lean protein, and the remaining quarter with whole grains.\n\nProtein and fiber work together to help you feel satisfied. Add healthy fats such as avocado, nuts, seeds, or olive oil in moderate portions.',
                'status': 'published',
                'published_at': timezone.now(),
            }
        )
        BlogPost.objects.get_or_create(
            slug='smart-snacking-for-busy-days',
            defaults={
                'title': 'Smart Snacking for Busy Days',
                'author': diet_obj,
                'category': 'tips',
                'excerpt': 'Choose satisfying snacks that support your goals instead of causing an energy crash.',
                'content': 'A useful snack combines protein, fiber, and a sensible portion. Try yogurt with fruit, roasted chickpeas, or apple slices with nut butter.',
                'status': 'published',
                'published_at': timezone.now(),
            }
        )

        # 7. Chat Conversation
        conv, c_created = Conversation.objects.get_or_create(user=user_obj, dietitian=diet_obj)
        if c_created:
            ChatMessage.objects.create(conversation=conv, sender=diet_obj, content='Hi Alex! I reviewed your food log. Great job meeting your protein goal this week.')
            ChatMessage.objects.create(conversation=conv, sender=user_obj, content='Thank you! I have been adding Greek yogurt as a snack.')
            Notification.objects.create(user=user_obj, title='Welcome to NIRAMOY', message='Your personalized meal plan is active.', notification_type='plan_assigned')

        self.stdout.write(self.style.SUCCESS('NIRAMOY database seeded successfully!'))
