"""Centralized, reversible feature-freeze configuration for NIRAMOY.

Set any flag in ``FROZEN_FEATURES`` to ``False`` to immediately re-enable
that feature across backend views, REST APIs, WebSockets, and frontend UI.
"""
from django.conf import settings
from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.filters import BaseFilterBackend
from rest_framework.response import Response

FEATURE_FROZEN_MESSAGE = 'This feature is temporarily unavailable.'

# Set a flag to False to re-enable the corresponding feature.
FROZEN_FEATURES = {
    'health_profile': True,
    'health_tracking': True,
    'nutrition_tracking': True,
    'food_database': True,
    'meal_plans': True,
    'messaging': True,
    'blog_writing': True,
    'blog_engagement': True,
    'realtime_notifications': True,
    'advanced_search_filtering': True,
    'export_reports': True,
    'reports_analytics': True,
}

SEARCH_FILTER_QUERY_KEYS = frozenset({'search', 'q', 'ordering', 'filter'})
EXPORT_FORMAT_VALUES = frozenset({'pdf', 'excel', 'xlsx', 'xls', 'csv'})


def get_frozen_features():
    """Return the active feature-freeze map, allowing Django settings overrides."""
    overrides = getattr(settings, 'FROZEN_FEATURES', None)
    if isinstance(overrides, dict):
        merged = dict(FROZEN_FEATURES)
        merged.update(overrides)
        return merged
    return dict(FROZEN_FEATURES)


def is_feature_frozen(feature_key):
    """Return True when the given feature key is currently frozen."""
    return bool(get_frozen_features().get(feature_key, False))


class FeatureTemporarilyUnavailable(APIException):
    """DRF exception returned when a frozen API endpoint or operation is called."""
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = FEATURE_FROZEN_MESSAGE
    default_code = 'feature_frozen'


def frozen_api_response():
    """Return a standardized HTTP 503 response for frozen API operations."""
    return Response(
        {'detail': FEATURE_FROZEN_MESSAGE, 'error': FEATURE_FROZEN_MESSAGE, 'frozen': True},
        status=status.HTTP_503_SERVICE_UNAVAILABLE,
    )


class FeatureFreezeMixin:
    """DRF ViewSet/APIView mixin that rejects frozen operations after auth checks.

    Set ``frozen_feature`` to a key in ``FROZEN_FEATURES``.
    Optionally set ``frozen_actions`` (for ViewSets) or ``frozen_methods`` (for APIViews);
    when both are None, all actions/methods on the view are frozen.
    """
    frozen_feature = None
    frozen_actions = None
    frozen_methods = None

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not self.frozen_feature or not is_feature_frozen(self.frozen_feature):
            return
        if self.frozen_actions is not None:
            action_name = getattr(self, 'action', None)
            if action_name in self.frozen_actions:
                raise FeatureTemporarilyUnavailable()
            return
        if self.frozen_methods is not None:
            if request.method in self.frozen_methods:
                raise FeatureTemporarilyUnavailable()
            return
        raise FeatureTemporarilyUnavailable()


def has_search_or_filter_params(query_params, extra_keys=()):
    """Return True if query_params contain non-empty search/filter/ordering values."""
    keys = set(SEARCH_FILTER_QUERY_KEYS)
    if isinstance(extra_keys, dict):
        keys.update(extra_keys.keys())
    elif extra_keys:
        keys.update(extra_keys)

    for key in keys:
        if key not in query_params:
            continue
        val = (query_params.get(key) or '').strip()
        if not val:
            continue
        if key in ('category', 'status', 'filter') and val.lower() == 'all':
            continue
        return True
    return False


def has_export_params(query_params):
    """Return True if query_params request a PDF/Excel/CSV export."""
    if (query_params.get('export') or '').strip():
        return True
    fmt = (query_params.get('format') or query_params.get('download') or '').strip().lower()
    return fmt in EXPORT_FORMAT_VALUES


class FreezeSearchFilterBackend(BaseFilterBackend):
    """DRF filter backend that rejects search/filter/ordering params when frozen."""

    def filter_queryset(self, request, queryset, view):
        if is_feature_frozen('advanced_search_filtering'):
            filter_fields = getattr(view, 'filterset_fields', ()) or ()
            if has_search_or_filter_params(request.query_params, extra_keys=filter_fields):
                raise FeatureTemporarilyUnavailable()
        return queryset


def feature_flags_context(request):
    """Expose feature-freeze flags and standard message to Django templates."""
    return {
        'frozen_features': get_frozen_features(),
        'feature_frozen_message': FEATURE_FROZEN_MESSAGE,
    }
