"""REST API views for health app."""
from django.contrib.auth.models import User
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from middleware.permissions import IsAdmin
from modules.accounts.models import HealthProfile, DietitianProfile
from modules.nutrition.models import DietPlan
from .models import Food, MealEntry, WaterIntake, SleepRecord, WeightRecord
from .serializers import (
    FoodSerializer, MealEntrySerializer, WaterIntakeSerializer,
    SleepRecordSerializer, WeightRecordSerializer
)
from .views import _compute_today_summary


class FoodViewSet(viewsets.ModelViewSet):
    serializer_class = FoodSerializer
    queryset = Food.objects.all()
    search_fields = ['name', 'name_bn', 'category']
    filterset_fields = ['category', 'is_common']

    def get_permissions(self):
        if self.action in ('create', 'update', 'partial_update', 'destroy'):
            return [IsAuthenticated(), IsAdmin()]
        return [IsAuthenticated()]


class MealEntryViewSet(viewsets.ModelViewSet):
    serializer_class = MealEntrySerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['meal_type', 'date']

    def get_queryset(self):
        return MealEntry.objects.filter(user=self.request.user).select_related('food')

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class WaterIntakeViewSet(viewsets.ModelViewSet):
    serializer_class = WaterIntakeSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['date']

    def get_queryset(self):
        return WaterIntake.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class SleepRecordViewSet(viewsets.ModelViewSet):
    serializer_class = SleepRecordSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['date', 'quality']

    def get_queryset(self):
        return SleepRecord.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class WeightRecordViewSet(viewsets.ModelViewSet):
    serializer_class = WeightRecordSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['date']

    def get_queryset(self):
        return WeightRecord.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        record = serializer.save(user=self.request.user)
        HealthProfile.objects.filter(user=self.request.user).update(weight_kg=record.weight_kg)


class DashboardSummaryAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        summary = _compute_today_summary(request.user)
        meals_today = summary.pop('meals_today', [])
        todays_meals = [
            {
                'id': m.id,
                'time': m.time.strftime('%I:%M').lstrip('0') if m.time else '12:00',
                'period': m.time.strftime('%p') if m.time else 'PM',
                'type': m.get_meal_type_display(),
                'food': m.food.name,
                'calories': f"{round(m.calories)} kcal",
                'calories_raw': round(m.calories),
            }
            for m in meals_today
        ]
        summary['todays_meals'] = todays_meals
        summary['meals_logged'] = len(todays_meals)
        active_plan = DietPlan.objects.filter(assigned_to=request.user, status='active').first()
        next_meal = None
        if active_plan:
            next_m = active_plan.meals.first()
            if next_m:
                next_meal = {
                    'type': next_m.get_meal_type_display(),
                    'time': next_m.time_suggestion.strftime('%I:%M %p') if next_m.time_suggestion else '12:30 PM',
                    'name': next_m.title,
                    'desc': next_m.foods or next_m.description,
                    'calories': next_m.calories,
                    'protein': f"{round(next_m.protein_g)}g",
                }
        summary['next_meal'] = next_meal
        return Response(summary)


class DashboardOverviewAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from modules.blog.models import BlogPost
        from modules.communication.models import ChatMessage
        role = getattr(getattr(request.user, 'profile', None), 'role', 'user')
        if role == 'admin':
            pending_qs = DietitianProfile.objects.filter(is_verified=False, user__is_active=True).select_related('user', 'user__profile')
            pending_list = [
                {
                    'id': dp.id,
                    'full_name': dp.user.profile.full_name or dp.user.username,
                    'specialization': dp.specialization or 'Clinical Nutrition',
                    'years_of_experience': dp.years_of_experience,
                    'created_at': dp.created_at,
                }
                for dp in pending_qs[:5]
            ]
            return Response({
                'total_users': User.objects.filter(profile__role='user').count(),
                'total_dietitians': User.objects.filter(profile__role='dietitian', is_active=True).count(),
                'pending_count': pending_qs.count(),
                'pending_approvals': pending_list,
                'active_plans': DietPlan.objects.filter(status='active').count(),
                'total_meals_logged': MealEntry.objects.count(),
                'total_messages': ChatMessage.objects.count(),
                'total_blogs': BlogPost.objects.filter(status='published').count(),
                'total_foods': Food.objects.count(),
            })
        if role == 'dietitian':
            recent_users = []
            for u in User.objects.filter(profile__role='user').select_related('profile', 'health_profile')[:4]:
                hp = getattr(u, 'health_profile', None)
                recent_users.append({
                    'name': u.profile.full_name or u.username,
                    'email': u.email,
                    'goal': hp.get_dietary_preferences_display() if hp else 'Balanced diet',
                    'weight': f"{hp.weight_kg} kg" if hp and hp.weight_kg else '—',
                    'status': 'Active' if u.is_active else 'Inactive',
                    'last_active': u.last_login.strftime('%b %d') if u.last_login else 'Today',
                })
            return Response({
                'total_users': User.objects.filter(profile__role='user').count(),
                'active_plans': DietPlan.objects.filter(dietitian=request.user, status='active').count(),
                'draft_plans': DietPlan.objects.filter(dietitian=request.user, status='draft').count(),
                'unread_msgs': ChatMessage.objects.filter(conversation__dietitian=request.user, is_read=False).exclude(sender=request.user).count(),
                'recent_users': recent_users,
            })
        return Response({'detail': 'Forbidden'}, status=403)
