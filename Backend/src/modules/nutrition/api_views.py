"""REST API views for nutrition app."""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django.utils import timezone
from middleware.permissions import IsDietitianOrAdmin
from .models import DietPlan, DietPlanMeal, MealCompletion
from .serializers import DietPlanSerializer, DietPlanMealSerializer, MealCompletionSerializer
from modules.accounts.activity_logger import log_activity


class ActivityTrackedViewSetMixin:
    activity_label = ''
    activity_action_prefix = ''

    def _log_change(self, instance, verb, record_id=None):
        labels = {
            'create': ('CREATE', 'Created'),
            'update': ('UPDATE', 'Updated'),
            'delete': ('DELETE', 'Deleted'),
        }
        action_suffix, description_verb = labels[verb]
        log_activity(
            user=self.request.user,
            action=f'{self.activity_action_prefix}_{action_suffix}',
            description=f'{description_verb} {self.activity_label}.',
            related_table=instance._meta.db_table,
            related_record_id=instance.pk if record_id is None else record_id,
            request=self.request,
        )

    def perform_create(self, serializer):
        self._log_change(serializer.save(), 'create')

    def perform_update(self, serializer):
        self._log_change(serializer.save(), 'update')

    def perform_destroy(self, instance):
        record_id = instance.pk
        instance.delete()
        self._log_change(instance, 'delete', record_id)


class DietPlanViewSet(ActivityTrackedViewSetMixin, viewsets.ModelViewSet):
    serializer_class = DietPlanSerializer
    permission_classes = [IsAuthenticated]
    activity_label = 'diet plan'
    activity_action_prefix = 'DIET_PLAN'

    def get_queryset(self):
        user = self.request.user
        role = getattr(getattr(user, 'profile', None), 'role', 'user')
        if role in ('dietitian', 'admin'):
            return DietPlan.objects.filter(dietitian=user).prefetch_related('meals')
        return DietPlan.objects.filter(assigned_to=user).prefetch_related('meals')

    def get_permissions(self):
        if self.action in ('create', 'update', 'partial_update', 'destroy', 'assign'):
            return [IsAuthenticated(), IsDietitianOrAdmin()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        self._log_change(serializer.save(dietitian=self.request.user), 'create')

    @action(detail=True, methods=['post'])
    def assign(self, request, pk=None):
        plan = self.get_object()
        plan.status = 'active'
        if request.data.get('assigned_to'):
            plan.assigned_to_id = request.data['assigned_to']
        plan.save()
        log_activity(
            user=request.user,
            action='DIET_PLAN_ASSIGN',
            description='Updated a diet plan assignment.',
            related_table='diet_plans',
            related_record_id=plan.id,
            request=request,
        )
        return Response(DietPlanSerializer(plan).data)


class DietPlanMealViewSet(ActivityTrackedViewSetMixin, viewsets.ModelViewSet):
    serializer_class = DietPlanMealSerializer
    permission_classes = [IsAuthenticated, IsDietitianOrAdmin]
    activity_label = 'diet plan meal'
    activity_action_prefix = 'DIET_PLAN_MEAL'

    def get_queryset(self):
        return DietPlanMeal.objects.filter(plan__dietitian=self.request.user)


class MealCompletionViewSet(ActivityTrackedViewSetMixin, viewsets.ModelViewSet):
    serializer_class = MealCompletionSerializer
    permission_classes = [IsAuthenticated]
    activity_label = 'planned meal completion'
    activity_action_prefix = 'MEAL_COMPLETION'

    def get_queryset(self):
        return MealCompletion.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        self._log_change(
            serializer.save(user=self.request.user, completed_at=timezone.now()),
            'create',
        )


class MyPlanAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        plan = DietPlan.objects.filter(assigned_to=request.user, status='active').prefetch_related('meals').first()
        if not plan:
            return Response({'detail': 'No active diet plan assigned.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(DietPlanSerializer(plan).data)
