"""REST API views for health app."""
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from middleware.permissions import IsAdmin
from .models import Food, MealEntry, WaterIntake, SleepRecord, WeightRecord
from .serializers import (
    FoodSerializer, MealEntrySerializer, WaterIntakeSerializer,
    SleepRecordSerializer, WeightRecordSerializer
)
from .views import _compute_today_summary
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


class FoodViewSet(ActivityTrackedViewSetMixin, viewsets.ModelViewSet):
    serializer_class = FoodSerializer
    queryset = Food.objects.all()
    search_fields = ['name', 'name_bn', 'category']
    filterset_fields = ['category', 'is_common']
    activity_label = 'food database item'
    activity_action_prefix = 'FOOD'

    def get_permissions(self):
        if self.action in ('create', 'update', 'partial_update', 'destroy'):
            return [IsAuthenticated(), IsAdmin()]
        return [IsAuthenticated()]


class MealEntryViewSet(ActivityTrackedViewSetMixin, viewsets.ModelViewSet):
    serializer_class = MealEntrySerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['meal_type', 'date']
    activity_label = 'meal entry'
    activity_action_prefix = 'MEAL'

    def get_queryset(self):
        return MealEntry.objects.filter(user=self.request.user).select_related('food')

    def perform_create(self, serializer):
        self._log_change(serializer.save(user=self.request.user), 'create')


class WaterIntakeViewSet(ActivityTrackedViewSetMixin, viewsets.ModelViewSet):
    serializer_class = WaterIntakeSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['date']
    activity_label = 'water intake record'
    activity_action_prefix = 'WATER_INTAKE'

    def get_queryset(self):
        return WaterIntake.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        self._log_change(serializer.save(user=self.request.user), 'create')


class SleepRecordViewSet(ActivityTrackedViewSetMixin, viewsets.ModelViewSet):
    serializer_class = SleepRecordSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['date', 'quality']
    activity_label = 'sleep record'
    activity_action_prefix = 'SLEEP_RECORD'

    def get_queryset(self):
        return SleepRecord.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        self._log_change(serializer.save(user=self.request.user), 'create')


class WeightRecordViewSet(ActivityTrackedViewSetMixin, viewsets.ModelViewSet):
    serializer_class = WeightRecordSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['date']
    activity_label = 'weight record'
    activity_action_prefix = 'WEIGHT_RECORD'

    def get_queryset(self):
        return WeightRecord.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        self._log_change(serializer.save(user=self.request.user), 'create')


class DashboardSummaryAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        summary = _compute_today_summary(request.user)
        summary.pop('meals_today', None)
        return Response(summary)
