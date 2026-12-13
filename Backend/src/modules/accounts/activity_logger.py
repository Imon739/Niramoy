
from .models import ActivityLog


def log_activity(
    user,
    action,
    description,
    related_table='',
    related_record_id=None
):
    """Save a user's activity in the database."""

    ActivityLog.objects.create(
        user=user,
        action=action,
        description=description,
        related_table=related_table,
        related_record_id=related_record_id
    )
