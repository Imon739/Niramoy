"""Django Allauth adapters for NIRAMOY role-based Google OAuth authentication."""
import os
from django.contrib.auth.models import User
from django.urls import reverse
from allauth.account.adapter import DefaultAccountAdapter
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from .models import UserProfile, HealthProfile, DietitianProfile


def _is_authorized_admin_email(email):
    raw = os.getenv('ADMIN_EMAILS') or os.getenv('ADMIN_EMAIL') or ''
    admin_emails = {e.strip().lower() for e in raw.split(',') if e.strip()}
    return bool(email and email.strip().lower() in admin_emails)


def _is_dietitian_domain_email(email):
    email_lower = (email or '').strip().lower()
    if '@' not in email_lower:
        return False
    domain = email_lower.split('@', 1)[1]
    raw = os.getenv('DIETITIAN_EMAIL_DOMAIN') or ''
    domains = [d.strip().lower().lstrip('@') for d in raw.split(',') if d.strip()]
    return any(domain == d or domain.endswith('.' + d) for d in domains)


def resolve_role_for_email(email):
    """Resolve role from configured admin email and dietitian domain."""
    if _is_authorized_admin_email(email):
        return 'admin'
    if _is_dietitian_domain_email(email):
        return 'dietitian'
    return 'user'


def get_redirect_url_for_user(user):
    """Return the role-appropriate dashboard or pending approval URL."""
    frontend_url = os.getenv('FRONTEND_URL', '').strip().rstrip('/')
    profile = getattr(user, 'profile', None)
    role = profile.role if profile else 'user'
    if role == 'admin':
        return f'{frontend_url}/admin-dashboard.html' if frontend_url else reverse('health:admin_dashboard')
    if role == 'dietitian':
        dp = DietitianProfile.objects.filter(user=user).first()
        if dp and dp.is_verified and user.is_active:
            return f'{frontend_url}/dietitian-dashboard.html' if frontend_url else reverse('health:dietitian_dashboard')
        return f'{frontend_url}/pending-approval.html' if frontend_url else reverse('accounts:pending_approval')
    return f'{frontend_url}/dashboard.html' if frontend_url else reverse('health:user_dashboard')


class NiramoyAccountAdapter(DefaultAccountAdapter):
    """Custom account adapter enforcing role-based post-login redirects."""

    def get_login_redirect_url(self, request):
        if request.user.is_authenticated:
            return get_redirect_url_for_user(request.user)
        return super().get_login_redirect_url(request)


class NiramoySocialAccountAdapter(DefaultSocialAccountAdapter):
    """Custom social adapter linking Google OAuth logins to MySQL/TiDB UserProfile."""

    def pre_social_login(self, request, sociallogin):
        """Link Google account to an existing User by email without duplicates."""
        if sociallogin.is_existing:
            self._sync_google_profile(sociallogin.user, sociallogin)
            return

        email = (sociallogin.user.email or '').strip().lower()
        if not email:
            extra = sociallogin.account.extra_data or {}
            email = (extra.get('email') or '').strip().lower()
        if not email:
            return

        existing_user = User.objects.filter(email__iexact=email).first()
        if existing_user:
            sociallogin.connect(request, existing_user)
            self._sync_google_profile(existing_user, sociallogin)

    def save_user(self, request, sociallogin, form=None):
        """Create a new User with resolved role and store Google details."""
        user = super().save_user(request, sociallogin, form=form)
        self._sync_google_profile(user, sociallogin)
        return user

    def _sync_google_profile(self, user, sociallogin):
        """Update name, Google ID, picture URL, and role-specific profiles."""
        extra = sociallogin.account.extra_data or {}
        full_name = (extra.get('name') or user.get_full_name() or '').strip()
        picture = (extra.get('picture') or '').strip()
        google_uid = str(sociallogin.account.uid or '')

        resolved_role = resolve_role_for_email(user.email)
        if resolved_role == 'admin' and (not user.is_staff or not user.is_superuser):
            user.is_staff = True
            user.is_superuser = True
            user.save(update_fields=['is_staff', 'is_superuser'])

        profile, created = UserProfile.objects.get_or_create(
            user=user,
            defaults={
                'role': resolved_role,
                'full_name': full_name or user.username,
                'avatar_url': picture,
                'google_id': google_uid,
            }
        )
        changed = False
        if not created:
            if resolved_role == 'admin' and profile.role != 'admin':
                profile.role = 'admin'
                changed = True
            elif resolved_role == 'dietitian' and profile.role == 'user':
                profile.role = 'dietitian'
                changed = True
            if full_name and not profile.full_name:
                profile.full_name = full_name
                changed = True
            if picture and profile.avatar_url != picture:
                profile.avatar_url = picture
                changed = True
            if google_uid and not profile.google_id:
                profile.google_id = google_uid
                changed = True
            if changed:
                profile.save()

        if profile.role == 'dietitian':
            DietitianProfile.objects.get_or_create(user=user, defaults={'is_verified': False})
        elif profile.role == 'user':
            HealthProfile.objects.get_or_create(user=user)

    def get_login_redirect_url(self, request):
        if request.user.is_authenticated:
            return get_redirect_url_for_user(request.user)
        return super().get_login_redirect_url(request)
