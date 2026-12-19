import logging

from django.db import transaction

from .models import ActivityLog

logger = logging.getLogger(__name__)


def log_activity(
    user=None,
    action='',
    description='',
    related_table='',
    related_record_id=None,
    request=None,
    ip_address=None,
    user_agent=None,
):
    """Record a meaningful action without letting audit failures break it."""
    if not action or not description:
        logger.warning("Skipped activity log without an action or description.")
        return None

    try:
        if user is None and request is not None:
            user = getattr(request, 'user', None)

        authenticated_user = user if getattr(user, 'is_authenticated', False) else None
        role = ''
        username = ''
        email = ''
        full_name = ''
        if authenticated_user:
            username = authenticated_user.get_username()
            email = authenticated_user.email or ''
            full_name = authenticated_user.get_full_name() or ''
            profile = getattr(authenticated_user, 'profile', None)
            role = (getattr(profile, 'role', '') or '').upper()
            if profile and not full_name:
                full_name = profile.full_name or ''

        duplicate_key = (
            action.upper(),
            related_table,
            related_record_id,
            description,
        )
        if request is not None:
            logged_keys = getattr(request, '_activity_log_keys', set())
            if duplicate_key in logged_keys:
                return None
            logged_keys.add(duplicate_key)
            request._activity_log_keys = logged_keys

        meta = getattr(request, 'META', {}) if request is not None else {}
        ip_address = ip_address or meta.get('REMOTE_ADDR') or None
        user_agent = user_agent or meta.get('HTTP_USER_AGENT', '')
        with transaction.atomic():
            return ActivityLog.objects.create(
                user=authenticated_user,
                username=username,
                email=email,
                full_name=full_name,
                user_role=role,
                action=action.upper()[:100],
                description=description[:1000],
                related_table=related_table[:100],
                related_record_id=related_record_id,
                ip_address=ip_address,
                user_agent=user_agent[:2000],
            )
    except Exception:
        logger.exception("Could not save activity log for action %s.", action)
        return None
