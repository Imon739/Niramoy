
"""REST API views for accounts app."""

from datetime import datetime, time, timedelta

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.db.models import Count, Q
from django.utils import timezone
from django.utils.dateparse import parse_date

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
            log_activity(
                action='LOGIN_FAILED',
                description='Failed sign-in attempt.',
                request=request,
            )
            return Response(
                {'error': 'Invalid credentials.'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        profile, _ = UserProfile.objects.get_or_create(user=user)
        login(request, user)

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
        log_activity(
            user=user,
            action='PROFILE_CREATE',
            description='Created account profile.',
            related_table='user_profiles',
            related_record_id=profile.id,
            request=request,
        )

        if role == 'user':
            health_profile = HealthProfile.objects.create(user=user)
            log_activity(
                user=user,
                action='HEALTH_PROFILE_CREATE',
                description='Created health profile.',
                related_table='health_profiles',
                related_record_id=health_profile.id,
                request=request,
            )

        elif role == 'dietitian':
            DietitianProfile.objects.create(user=user)

        log_activity(
            user=user,
            action='REGISTER',
            description='Created an account.',
            related_table='auth_user',
            related_record_id=user.id,
            request=request,
        )
        login(request, user)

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
            description='Signed out.',
            related_table='auth_user',
            related_record_id=user.id,
            request=request,
        )

        logout(request)

        return Response({'detail': 'Logged out.'})


class CurrentUserAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile, created = UserProfile.objects.get_or_create(
            user=request.user
        )
        if created:
            log_activity(
                user=request.user,
                action='PROFILE_CREATE',
                description='Created account profile.',
                related_table='user_profiles',
                related_record_id=profile.id,
                request=request,
            )

        return Response({
            'user': UserSerializer(request.user).data,
            'profile': UserProfileSerializer(profile).data,
        })

    def put(self, request):
        profile, created = UserProfile.objects.get_or_create(
            user=request.user
        )

        serializer = UserProfileSerializer(
            profile,
            data=request.data,
            partial=True
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()
        log_activity(
            user=request.user,
            action='PROFILE_CREATE' if created else 'PROFILE_UPDATE',
            description='Created account profile.' if created else 'Updated account profile.',
            related_table='user_profiles',
            related_record_id=profile.id,
            request=request,
        )

        return Response(serializer.data)


class HealthProfileAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        hp, created = HealthProfile.objects.get_or_create(
            user=request.user
        )
        if created:
            log_activity(
                user=request.user,
                action='HEALTH_PROFILE_CREATE',
                description='Created health profile.',
                related_table='health_profiles',
                related_record_id=hp.id,
                request=request,
            )

        return Response(HealthProfileSerializer(hp).data)

    def put(self, request):
        hp, created = HealthProfile.objects.get_or_create(
            user=request.user
        )

        serializer = HealthProfileSerializer(
            hp,
            data=request.data,
            partial=True
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()
        log_activity(
            user=request.user,
            action='HEALTH_PROFILE_CREATE' if created else 'HEALTH_PROFILE_UPDATE',
            description='Created health profile.' if created else 'Updated health profile.',
            related_table='health_profiles',
            related_record_id=hp.id,
            request=request,
        )

        return Response(serializer.data)


class UserManagementViewSet(viewsets.ModelViewSet):
    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated, IsAdmin]

    queryset = UserProfile.objects.select_related('user').all()

    def perform_update(self, serializer):
        profile = serializer.save()
        log_activity(
            user=self.request.user,
            action='USER_PROFILE_UPDATE',
            description='Updated a user profile.',
            related_table='user_profiles',
            related_record_id=profile.id,
            request=self.request,
        )

    def perform_destroy(self, instance):
        profile_id = instance.id
        instance.delete()
        log_activity(
            user=self.request.user,
            action='USER_PROFILE_DELETE',
            description='Removed a user profile.',
            related_table='user_profiles',
            related_record_id=profile_id,
            request=self.request,
        )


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
        log_activity(
            user=request.user,
            action='DIETITIAN_APPROVE',
            description='Approved a dietitian account.',
            related_table='dietitian_profiles',
            related_record_id=dp.id,
            request=request,
        )

        return Response({'status': 'approved'})

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        dp = self.get_object()

        dp.is_verified = False
        dp.user.is_active = False

        dp.user.save()
        dp.save()
        log_activity(
            user=request.user,
            action='DIETITIAN_REJECT',
            description='Rejected or suspended a dietitian account.',
            related_table='dietitian_profiles',
            related_record_id=dp.id,
            request=request,
        )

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
                'username': activity.username,
                'user_role': activity.user_role,
                'action': activity.action,
                'description': activity.description,
                'related_table': activity.related_table,
                'related_record_id': activity.related_record_id,
                'created_at': activity.created_at.isoformat(),
            }
            for activity in activities
        ]

        return Response(data)


class AdminActivityHistoryAPIView(APIView):
    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request):
        activities = ActivityLog.objects.select_related('user', 'user__profile').all()
        username = request.query_params.get('username', '').strip()
        role = request.query_params.get('role', '').strip().upper()
        action = request.query_params.get('action', '').strip()
        start_value = request.query_params.get('start_date', '').strip()
        end_value = request.query_params.get('end_date', '').strip()
        start_date = parse_date(start_value) if start_value else None
        end_date = parse_date(end_value) if end_value else None

        if start_value and not start_date:
            return Response({'error': 'start_date must be YYYY-MM-DD.'}, status=status.HTTP_400_BAD_REQUEST)
        if end_value and not end_date:
            return Response({'error': 'end_date must be YYYY-MM-DD.'}, status=status.HTTP_400_BAD_REQUEST)
        if start_date and end_date and start_date > end_date:
            return Response({'error': 'start_date must not be after end_date.'}, status=status.HTTP_400_BAD_REQUEST)
        if username:
            activities = activities.filter(
                Q(username__icontains=username)
                | Q(user__username__icontains=username)
                | Q(email__icontains=username)
                | Q(user__email__icontains=username)
            )
        if role:
            activities = activities.filter(
                Q(user_role=role) | Q(user__profile__role=role.lower())
            )
        if action:
            activities = activities.filter(action__icontains=action)
        if start_date:
            activities = activities.filter(
                created_at__gte=timezone.make_aware(datetime.combine(start_date, time.min))
            )
        if end_date:
            activities = activities.filter(
                created_at__lte=timezone.make_aware(datetime.combine(end_date, time.max))
            )

        now = timezone.now()
        stats = {
            'total_activities': ActivityLog.objects.count(),
            'last_24_hours': ActivityLog.objects.filter(created_at__gte=now - timedelta(days=1)).count(),
            'last_7_days': ActivityLog.objects.filter(created_at__gte=now - timedelta(days=7)).count(),
            'last_30_days': ActivityLog.objects.filter(created_at__gte=now - timedelta(days=30)).count(),
            'by_role': list(
                ActivityLog.objects.values('user_role').annotate(total=Count('id')).order_by('-total')
            ),
            'most_active_users': list(
                ActivityLog.objects.values('user_id', 'username', 'user_role')
                .annotate(total=Count('id'))
                .order_by('-total')[:5]
            ),
        }
        data = [
            {
                'id': activity.id,
                'user_id': activity.user_id,
                'username': activity.username or (activity.user.username if activity.user else ''),
                'email': activity.email or (activity.user.email if activity.user else ''),
                'full_name': activity.full_name or (
                    getattr(getattr(activity.user, 'profile', None), 'full_name', '')
                    or (activity.user.get_full_name() if activity.user else '')
                ),
                'user_role': activity.user_role or (
                    getattr(getattr(activity.user, 'profile', None), 'role', '').upper()
                ),
                'action': activity.action,
                'description': activity.description,
                'related_table': activity.related_table,
                'related_record_id': activity.related_record_id,
                'ip_address': activity.ip_address,
                'user_agent': activity.user_agent,
                'created_at': activity.created_at.isoformat(),
            }
            for activity in activities.order_by('-created_at')[:100]
        ]
        return Response({'results': data, 'stats': stats})
