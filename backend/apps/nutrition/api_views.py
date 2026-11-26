"""REST API views for nutrition app."""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django.utils import timezone
from apps.accounts.permissions import IsDietitianOrAdmin
from .models import DietPlan, DietPlanMeal, MealCompletion
from .serializers import DietPlanSerializer, DietPlanMealSerializer, MealCompletionSerializer


class DietPlanViewSet(viewsets.ModelViewSet):
    serializer_class = DietPlanSerializer
    permission_classes = [IsAuthenticated]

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
        serializer.save(dietitian=self.request.user)

    @action(detail=True, methods=['post'])
    def assign(self, request, pk=None):
        plan = self.get_object()
        plan.status = 'active'
        if request.data.get('assigned_to'):
            plan.assigned_to_id = request.data['assigned_to']
        plan.save()
        return Response(DietPlanSerializer(plan).data)


class DietPlanMealViewSet(viewsets.ModelViewSet):
    serializer_class = DietPlanMealSerializer
    permission_classes = [IsAuthenticated, IsDietitianOrAdmin]

    def get_queryset(self):
        return DietPlanMeal.objects.filter(plan__dietitian=self.request.user)


class MealCompletionViewSet(viewsets.ModelViewSet):
    serializer_class = MealCompletionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return MealCompletion.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user, completed_at=timezone.now())


class MyPlanAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        plan = DietPlan.objects.filter(assigned_to=request.user, status='active').prefetch_related('meals').first()
        if not plan:
            return Response({'detail': 'No active diet plan assigned.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(DietPlanSerializer(plan).data)
