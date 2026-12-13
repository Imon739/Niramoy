
"""REST API views for accounts app."""

from datetime import timedelta

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.utils import timezone

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    UserProfile,
    HealthProfile,
    DietitianProfile,
    ActivityLog
)
from .activity_logger import log_activity
from .serializers import (
    UserSerializer,
    UserProfileSerializer,
    HealthProfileSerializer,
    DietitianProfileSerializer
)

from config.feature_flags import (
    FeatureTemporarilyUnavailable,
    has_search_or_filter_params,
    is_feature_frozen,
)
from middleware.permissions import IsAdmin


class LoginAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get('email', '').strip()
        password = request.data.get('password', '')

        user_obj = User.objects.filter(email__iexact=email).first()
        username = user_obj.username if user_obj else email

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if not user:
            return Response(
                {'error': 'Invalid credentials.'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        login(request, user)

        profile, _ = UserProfile.objects.get_or_create(user=user)

        log_activity(
            user=user,
            action='LOGIN',
            description=f'{profile.role.capitalize()} logged in successfully',
            related_table='auth_user',
            related_record_id=user.id
        )

        return Response({
            'user': UserSerializer(user).data,
            'profile': UserProfileSerializer(profile).data,
        })


class RegisterAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get('email', '').strip().lower()
        password = request.data.get('password', '')
        full_name = request.data.get('full_name', '').strip()
        role = request.data.get('role', 'user').lower()

        if role not in ('user', 'dietitian'):
            role = 'user'

        if not email or len(password) < 6:
            return Response(
                {'error': 'Valid email and password (6+ chars) required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if User.objects.filter(email__iexact=email).exists():
            return Response(
                {'error': 'Email already registered.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        username = email.split('@')[0]

        if User.objects.filter(username=username).exists():
            username = f"{username}_{User.objects.count() + 1}"

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )

        profile = UserProfile.objects.create(
            user=user,
            role=role,
            full_name=full_name or username
        )

        if role == 'user':
            HealthProfile.objects.create(user=user)

        elif role == 'dietitian':
            DietitianProfile.objects.create(user=user)

        login(request, user)

        log_activity(
            user=user,
            action='REGISTER',
            description=f'New {profile.role} account registered',
            related_table='auth_user',
            related_record_id=user.id
        )

        return Response({
            'user': UserSerializer(user).data,
            'profile': UserProfileSerializer(profile).data,
        }, status=status.HTTP_201_CREATED)


class LogoutAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user

        log_activity(
            user=user,
            action='LOGOUT',
            description=f'{user.username} logged out',
            related_table='auth_user',
            related_record_id=user.id
        )

        logout(request)

        return Response({'detail': 'Logged out.'})


class CurrentUserAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile, _ = UserProfile.objects.get_or_create(
            user=request.user
        )

        return Response({
            'user': UserSerializer(request.user).data,
            'profile': UserProfileSerializer(profile).data,
        })

    def put(self, request):
        profile, _ = UserProfile.objects.get_or_create(
            user=request.user
        )

        serializer = UserProfileSerializer(
            profile,
            data=request.data,
            partial=True
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data)


class HealthProfileAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        hp, _ = HealthProfile.objects.get_or_create(
            user=request.user
        )

        return Response(HealthProfileSerializer(hp).data)

    def put(self, request):
        hp, _ = HealthProfile.objects.get_or_create(
            user=request.user
        )

        serializer = HealthProfileSerializer(
            hp,
            data=request.data,
            partial=True
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data)


class UserManagementViewSet(viewsets.ModelViewSet):
    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated, IsAdmin]

    queryset = UserProfile.objects.select_related('user').all()


class DietitianApprovalViewSet(viewsets.ModelViewSet):
    serializer_class = DietitianProfileSerializer
    permission_classes = [IsAuthenticated, IsAdmin]

    queryset = DietitianProfile.objects.select_related(
        'user',
        'user__profile'
    ).all()

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        dp = self.get_object()

        dp.is_verified = True
        dp.user.is_active = True

        dp.user.save()
        dp.save()

        return Response({'status': 'approved'})

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        dp = self.get_object()

        dp.is_verified = False
        dp.user.is_active = False

        dp.user.save()
        dp.save()

        return Response({'status': 'rejected'})


class ActivityHistoryAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if is_feature_frozen('advanced_search_filtering') and has_search_or_filter_params(request.query_params, ('filter',)):
            raise FeatureTemporarilyUnavailable()

        filter_type = request.query_params.get('filter', 'all')

        activities = ActivityLog.objects.filter(
            user=request.user
        ).order_by('-created_at')

        if filter_type == 'last_7_days':
            seven_days_ago = timezone.now() - timedelta(days=7)

            activities = activities.filter(
                created_at__gte=seven_days_ago
            )

        data = [
            {
                'id': activity.id,
                'action': activity.action,
                'description': activity.description,
                'related_table': activity.related_table,
                'related_record_id': activity.related_record_id,
                'created_at': activity.created_at.isoformat(),
            }
            for activity in activities
        ]

        return Response(data)
