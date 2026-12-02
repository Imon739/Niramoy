"""REST API views for accounts app."""
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import UserProfile, HealthProfile, DietitianProfile
from .serializers import (
    UserSerializer, UserProfileSerializer, HealthProfileSerializer, DietitianProfileSerializer
)
from middleware.permissions import IsAdmin
from utils.firebase_auth import verify_firebase_token


class LoginAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        firebase_token = request.data.get('firebase_token')
        if firebase_token:
            claims = verify_firebase_token(firebase_token)
            if not claims:
                return Response({'error': 'Invalid Firebase token.'}, status=status.HTTP_401_UNAUTHORIZED)
            email = claims.get('email', '')
            user = User.objects.filter(email__iexact=email).first()
            if not user:
                user = User.objects.create_user(
                    username=email.split('@')[0],
                    email=email,
                    password=User.objects.make_random_password()
                )
                UserProfile.objects.create(user=user, role='user', full_name=claims.get('name', ''))
                HealthProfile.objects.create(user=user)
            login(request, user)
            return Response({
                'user': UserSerializer(user).data,
                'profile': UserProfileSerializer(user.profile).data,
            })

        email = request.data.get('email', '').strip()
        password = request.data.get('password', '')
        user_obj = User.objects.filter(email__iexact=email).first()
        username = user_obj.username if user_obj else email
        user = authenticate(request, username=username, password=password)
        if not user:
            return Response({'error': 'Invalid credentials.'}, status=status.HTTP_401_UNAUTHORIZED)
        login(request, user)
        profile, _ = UserProfile.objects.get_or_create(user=user)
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
            return Response({'error': 'Valid email and password (6+ chars) required.'}, status=status.HTTP_400_BAD_REQUEST)
        if User.objects.filter(email__iexact=email).exists():
            return Response({'error': 'Email already registered.'}, status=status.HTTP_400_BAD_REQUEST)

        username = email.split('@')[0]
        if User.objects.filter(username=username).exists():
            username = f"{username}_{User.objects.count() + 1}"
        user = User.objects.create_user(username=username, email=email, password=password)
        profile = UserProfile.objects.create(user=user, role=role, full_name=full_name or username)
        if role == 'user':
            HealthProfile.objects.create(user=user)
        elif role == 'dietitian':
            DietitianProfile.objects.create(user=user)
        login(request, user)
        return Response({
            'user': UserSerializer(user).data,
            'profile': UserProfileSerializer(profile).data,
        }, status=status.HTTP_201_CREATED)


class LogoutAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        logout(request)
        return Response({'detail': 'Logged out.'})


class CurrentUserAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        return Response({
            'user': UserSerializer(request.user).data,
            'profile': UserProfileSerializer(profile).data,
        })

    def put(self, request):
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        serializer = UserProfileSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class HealthProfileAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        hp, _ = HealthProfile.objects.get_or_create(user=request.user)
        return Response(HealthProfileSerializer(hp).data)

    def put(self, request):
        hp, _ = HealthProfile.objects.get_or_create(user=request.user)
        serializer = HealthProfileSerializer(hp, data=request.data, partial=True)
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
    queryset = DietitianProfile.objects.select_related('user', 'user__profile').all()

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
