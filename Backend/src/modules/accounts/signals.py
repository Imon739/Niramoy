from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver

from allauth.account.signals import user_signed_up

from .activity_logger import log_activity
from .models import HealthProfile, UserProfile


@receiver(user_logged_in, dispatch_uid='accounts.log_authenticated_login')
def log_authenticated_login(sender, request, user, **kwargs):
    is_google_login = request and '/accounts/google/' in request.path
    action = 'GOOGLE_LOGIN' if is_google_login else 'LOGIN'
    description = 'Signed in with Google.' if is_google_login else 'Signed in.'
    log_activity(
        user=user,
        action=action,
        description=description,
        related_table='auth_user',
        related_record_id=user.pk,
        request=request,
    )


@receiver(user_signed_up, dispatch_uid='accounts.log_google_registration')
def log_google_registration(request, user, **kwargs):
    if kwargs.get('sociallogin') is None:
        return
    profile = UserProfile.objects.filter(user=user).first()
    log_activity(
        user=user,
        action='GOOGLE_REGISTER',
        description='Registered with Google.',
        related_table='auth_user',
        related_record_id=user.pk,
        request=request,
    )
    if profile:
        log_activity(
            user=user,
            action='PROFILE_CREATE',
            description='Created account profile.',
            related_table='user_profiles',
            related_record_id=profile.pk,
            request=request,
        )
    health_profile = HealthProfile.objects.filter(user=user).first()
    if health_profile:
        log_activity(
            user=user,
            action='HEALTH_PROFILE_CREATE',
            description='Created health profile.',
            related_table='health_profiles',
            related_record_id=health_profile.pk,
            request=request,
        )
