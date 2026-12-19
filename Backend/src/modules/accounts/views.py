"""Template context helper and auth views for NIRAMOY."""
from functools import wraps
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse
from config.feature_flags import (
    FEATURE_FROZEN_MESSAGE,
    has_search_or_filter_params,
    is_feature_frozen,
)
from .models import UserProfile, HealthProfile, DietitianProfile
from .activity_logger import log_activity
from .adapters import resolve_role_for_email

def get_nav_items(role):
    if role == 'admin':
        return [
            {'label': 'Dashboard', 'icon': 'grid', 'url': reverse('health:admin_dashboard')},
            {'label': 'Users', 'icon': 'users', 'url': reverse('accounts:admin_users')},
            {'label': 'Dietitians', 'icon': 'shield', 'url': reverse('accounts:admin_dietitians')},
            {'label': 'Food Database', 'icon': 'food', 'url': reverse('health:food_database')},
            {'label': 'Reports', 'icon': 'report', 'url': reverse('reports:admin_reports')},
            {'label': 'Settings', 'icon': 'settings', 'url': reverse('health:admin_settings')},
        ]
    if role == 'dietitian':
        return [
            {'label': 'Dashboard', 'icon': 'grid', 'url': reverse('health:dietitian_dashboard')},
            {'label': 'My Users', 'icon': 'users', 'url': reverse('accounts:dietitian_users')},
            {'label': 'Meal Plans', 'icon': 'plan', 'url': reverse('nutrition:meal_plans')},
            {'label': 'Blog Management', 'icon': 'resource', 'url': reverse('blog:blog_management')},
            {'label': 'Messages', 'icon': 'chat', 'url': reverse('communication:messages')},
            {'label': 'Profile & Settings', 'icon': 'settings', 'url': reverse('accounts:dietitian_profile_settings')},
        ]
    return [
        {'label': 'Dashboard', 'icon': 'grid', 'url': reverse('health:user_dashboard')},
        {'label': 'Health Profile', 'icon': 'user', 'url': reverse('health:health_profile')},
        {'label': 'Meal Tracking', 'icon': 'meal', 'url': reverse('health:meal_tracking')},
        {'label': 'Water Tracking', 'icon': 'water', 'url': reverse('health:water_tracking')},
        {'label': 'Sleep Tracking', 'icon': 'moon', 'url': reverse('health:sleep_tracking')},
        {'label': 'Weight Tracking', 'icon': 'scale', 'url': reverse('health:weight_tracking')},
        {'label': 'Nutrition', 'icon': 'plan', 'url': reverse('nutrition:nutrition')},
        {'label': 'Health Blog', 'icon': 'resource', 'url': reverse('blog:health_blog')},
        {'label': 'Reports', 'icon': 'report', 'url': reverse('reports:reports')},
        {'label': 'Chat', 'icon': 'chat', 'url': reverse('communication:chat')},
        {'label': 'Settings', 'icon': 'settings', 'url': reverse('health:settings')},
    ]


def get_base_context(request, active_page='Dashboard'):
    user = request.user
    profile = getattr(user, 'profile', None)
    role = profile.role if profile else 'user'
    page_features = {
        'Dashboard': 'health_tracking',
        'Health Profile': 'health_profile',
        'Meal Tracking': 'health_tracking',
        'Water Tracking': 'health_tracking',
        'Sleep Tracking': 'health_tracking',
        'Weight Tracking': 'health_tracking',
        'Settings': 'health_profile',
        'My Users': 'health_tracking',
        'Meal Plans': 'meal_plans',
        'Nutrition': 'nutrition_tracking',
        'Blog Management': 'blog_writing',
        'Messages': 'messaging',
        'Chat': 'messaging',
        'Reports': 'reports_analytics',
        'Food Database': 'food_database',
    }
    page_feature = page_features.get(active_page)
    if page_feature and is_feature_frozen(page_feature):
        messages.info(request, FEATURE_FROZEN_MESSAGE)

    display_name = (profile.full_name if profile and profile.full_name else user.get_full_name() or user.username)
    parts = display_name.replace('Dr. ', '').split()
    initials = ''.join(p[0].upper() for p in parts[:2]) if parts else 'U'
    first_name = parts[0] if parts else user.username

    unread_notifications = []
    unread_count = 0
    if not is_feature_frozen('realtime_notifications'):
        try:
            from modules.communication.models import Notification
            unread_notifications = list(Notification.objects.filter(user=user, is_read=False)[:5])
            unread_count = Notification.objects.filter(user=user, is_read=False).count()
        except Exception:
            pass

    return {
        'nav_items': get_nav_items(role),
        'active_page': active_page,
        'user_role': role,
        'user_display_name': display_name,
        'user_first_name': first_name,
        'user_initials': initials,
        'user_avatar_url': profile.avatar_url if profile else '',
        'unread_notifications': unread_notifications,
        'unread_notification_count': unread_count,
    }


def redirect_by_role(role, user=None):
    if role == 'admin':
        return redirect('health:admin_dashboard')
    if role == 'dietitian':
        if user is not None:
            dp = DietitianProfile.objects.filter(user=user).first()
            if not dp or not dp.is_verified or not user.is_active:
                return redirect('accounts:pending_approval')
        return redirect('health:dietitian_dashboard')
    return redirect('health:user_dashboard')


def role_required(*allowed_roles):
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped(request, *args, **kwargs):
            profile = getattr(request.user, 'profile', None)
            role = profile.role if profile else 'user'
            if role not in allowed_roles:
                messages.error(request, 'You do not have permission to access that page.')
                return redirect_by_role(role, request.user)
            if role == 'dietitian':
                dp = DietitianProfile.objects.filter(user=request.user).first()
                if not dp or not dp.is_verified or not request.user.is_active:
                    return redirect('accounts:pending_approval')
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator


def home_view(request):
    if request.user.is_authenticated:
        profile = getattr(request.user, 'profile', None)
        return redirect_by_role(profile.role if profile else 'user', request.user)
    return render(request, 'landing.html')


def login_view(request):
    if request.user.is_authenticated:
        profile = getattr(request.user, 'profile', None)
        return redirect_by_role(profile.role if profile else 'user', request.user)

    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        user_obj = User.objects.filter(email__iexact=email).first()
        username = user_obj.username if user_obj else email
        user = authenticate(request, username=username, password=password)
        if user is not None:
            if not user.is_active:
                messages.error(request, 'Your account is inactive. Please contact support.')
            else:
                profile, _ = UserProfile.objects.get_or_create(user=user)
                login(request, user)
                return redirect_by_role(profile.role, user)
        else:
            log_activity(
                action='LOGIN_FAILED',
                description='Failed sign-in attempt.',
                request=request,
            )
            messages.error(request, 'Invalid email or password.')

    return render(request, 'accounts/login.html')


def register_view(request):
    if request.user.is_authenticated:
        profile = getattr(request.user, 'profile', None)
        return redirect_by_role(profile.role if profile else 'user', request.user)

    if request.method == 'POST':
        full_name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '')
        password_confirm = request.POST.get('password_confirm', '')
        role = (request.POST.get('role') or request.POST.get('registerRole') or 'user').lower()
        if role not in ('user', 'dietitian'):
            role = 'user'
        if resolve_role_for_email(email) == 'dietitian':
            role = 'dietitian'

        if not email or len(password) < 6:
            messages.error(request, 'Please provide a valid email and a password of at least 6 characters.')
        elif password_confirm and password != password_confirm:
            messages.error(request, 'Passwords do not match.')
        elif User.objects.filter(email__iexact=email).exists():
            messages.error(request, 'An account with this email already exists.')
        else:
            base_username = email.split('@')[0]
            username = base_username
            counter = 1
            while User.objects.filter(username=username).exists():
                username = f"{base_username}{counter}"
                counter += 1

            user = User.objects.create_user(username=username, email=email, password=password)
            profile = UserProfile.objects.create(user=user, role=role, full_name=full_name or username)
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
                DietitianProfile.objects.create(user=user, is_verified=False)

            log_activity(
                user=user,
                action='REGISTER',
                description='Created an account.',
                related_table='auth_user',
                related_record_id=user.id,
                request=request,
            )
            login(request, user, backend='django.contrib.auth.backends.ModelBackend')
            if role == 'dietitian':
                messages.info(request, 'Your dietitian application has been submitted for Admin approval.')
                return redirect('accounts:pending_approval')
            messages.success(request, 'Welcome to NIRAMOY! Your account has been created.')
            return redirect_by_role(role, user)

    return render(request, 'accounts/register.html')


@login_required
def pending_approval_view(request):
    profile = getattr(request.user, 'profile', None)
    role = profile.role if profile else 'user'
    if role != 'dietitian':
        return redirect_by_role(role, request.user)
    dp = DietitianProfile.objects.filter(user=request.user).first()
    if dp and dp.is_verified and request.user.is_active:
        return redirect('health:dietitian_dashboard')
    return render(request, 'accounts/pending_approval.html', {'dietitian_profile': dp})


def logout_view(request):
    if request.user.is_authenticated:
        log_activity(
            user=request.user,
            action='LOGOUT',
            description='Signed out.',
            related_table='auth_user',
            related_record_id=request.user.id,
            request=request,
        )
    logout(request)
    return redirect('accounts:login')


@role_required('dietitian')
def dietitian_users_view(request):
    from modules.nutrition.models import DietPlan
    ctx = get_base_context(request, 'My Users')
    users_qs = User.objects.filter(profile__role='user').select_related('profile', 'health_profile')
    q = request.GET.get('q', '').strip()
    if is_feature_frozen('advanced_search_filtering') and has_search_or_filter_params(request.GET):
        messages.error(request, FEATURE_FROZEN_MESSAGE)
        q = ''
    elif q:
        users_qs = users_qs.filter(profile__full_name__icontains=q) | users_qs.filter(email__icontains=q)
    log_activity(
    user=request.user,
    action='DIETITIAN_VIEW_CLIENTS',
    description='Viewed the client directory.',
    related_table='auth_user',
    request=request,
    )
    rows = []
    for u in users_qs:
        hp = getattr(u, 'health_profile', None)
        rows.append({
            'id': u.id,
            'name': u.profile.full_name or u.username,
            'email': u.email,
            'goal': hp.get_dietary_preferences_display() if hp else 'Balanced diet',
            'weight': f"{hp.weight_kg} kg" if hp and hp.weight_kg else '—',
            'status': 'Active' if u.is_active else 'Inactive',
            'last_active': u.last_login.strftime('%b %d, %Y') if u.last_login else 'Recently',
            'has_plan': DietPlan.objects.filter(assigned_to=u, status='active').exists(),
        })
    ctx['users_list'] = rows
    ctx['query'] = q
    ctx['is_admin_view'] = False
    return render(request, 'admin_panel/users.html', ctx)


@role_required('dietitian')
def dietitian_profile_settings_view(request):
    ctx = get_base_context(request, 'Profile & Settings')
    profile = request.user.profile
    dp, _ = DietitianProfile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        profile.full_name = request.POST.get('full_name', profile.full_name)
        profile.phone = request.POST.get('phone', profile.phone)
        profile.save()
        log_activity(
            user=request.user,
            action='PROFILE_UPDATE',
            description='Updated account profile.',
            related_table='user_profiles',
            related_record_id=profile.id,
            request=request,
        )
        dp.specialization = request.POST.get('specialization', dp.specialization)
        dp.license_number = request.POST.get('license_number', dp.license_number)
        dp.years_of_experience = int(request.POST.get('years_of_experience', dp.years_of_experience) or 0)
        dp.bio = request.POST.get('bio', dp.bio)
        dp.save()
        log_activity(
            user=request.user,
            action='DIETITIAN_PROFILE_UPDATE',
            description='Updated dietitian profile.',
            related_table='dietitian_profiles',
            related_record_id=dp.id,
            request=request,
        )
        messages.success(request, 'Profile updated successfully.')
        return redirect('accounts:dietitian_profile_settings')
    ctx['profile'] = profile
    ctx['dietitian_profile'] = dp
    return render(request, 'dashboard/dietitian_profile_settings.html', ctx)


@role_required('admin')
def admin_users_view(request):
    ctx = get_base_context(request, 'Users')
    users_qs = User.objects.select_related('profile', 'health_profile').exclude(id=request.user.id)
    q = request.GET.get('q', '').strip()
    if is_feature_frozen('advanced_search_filtering') and has_search_or_filter_params(request.GET):
        messages.error(request, FEATURE_FROZEN_MESSAGE)
        q = ''
    elif q:
        users_qs = users_qs.filter(profile__full_name__icontains=q) | users_qs.filter(email__icontains=q)
    rows = []
    for u in users_qs:
        prof = getattr(u, 'profile', None)
        hp = getattr(u, 'health_profile', None)
        rows.append({
            'id': u.id,
            'name': (prof.full_name if prof and prof.full_name else u.username),
            'email': u.email,
            'role': prof.role.title() if prof else 'User',
            'goal': hp.get_dietary_preferences_display() if hp else 'General',
            'weight': f"{hp.weight_kg} kg" if hp and hp.weight_kg else '—',
            'status': 'Active' if u.is_active else 'Inactive',
            'last_active': u.last_login.strftime('%b %d, %Y') if u.last_login else 'Never',
        })
    ctx['users_list'] = rows
    ctx['query'] = q
    ctx['is_admin_view'] = True
    return render(request, 'admin_panel/users.html', ctx)


@role_required('admin')
def admin_toggle_user_view(request, user_id):
    if request.method == 'POST':
        target = User.objects.filter(id=user_id).first()
        if target and target != request.user:
            target.is_active = not target.is_active
            target.save()
            log_activity(
                user=request.user,
                action='USER_ACTIVATE' if target.is_active else 'USER_DEACTIVATE',
                description='Changed a user account activation status.',
                related_table='auth_user',
                related_record_id=target.id,
                request=request,
            )
            messages.success(request, f"User {target.email} status updated.")
    return redirect('accounts:admin_users')


@role_required('admin')
def admin_dietitians_view(request):
    ctx = get_base_context(request, 'Dietitians')
    pending = DietitianProfile.objects.filter(is_verified=False, user__is_active=True).select_related('user', 'user__profile')
    approved = DietitianProfile.objects.filter(is_verified=True, user__is_active=True).select_related('user', 'user__profile')
    suspended = DietitianProfile.objects.filter(user__is_active=False).select_related('user', 'user__profile')
    ctx['pending_dietitians'] = pending
    ctx['approved_dietitians'] = approved
    ctx['suspended_dietitians'] = suspended
    return render(request, 'admin_panel/dietitians.html', ctx)


@role_required('admin')
def admin_dietitian_action_view(request, dp_id, action):
    if request.method == 'POST':
        dp = DietitianProfile.objects.filter(id=dp_id).select_related('user').first()
        if dp:
            if action == 'approve':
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
                messages.success(request, f"{dp.user.profile.full_name or dp.user.username} approved.")
            elif action == 'reject':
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
                messages.success(request, f"{dp.user.profile.full_name or dp.user.username} rejected/suspended.")
    return redirect('accounts:admin_dietitians')
