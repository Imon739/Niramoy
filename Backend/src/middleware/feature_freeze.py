"""Backend guards for the reversible authentication-only feature freeze."""
from django.http import HttpResponse, JsonResponse

from config.feature_flags import FEATURE_FROZEN_MESSAGE, is_feature_frozen


API_FEATURE_PREFIXES = (
    ('/api/auth/health-profile/', 'health_profile'),
    ('/api/dashboard/summary/', 'health_tracking'),
    ('/api/meals/', 'health_tracking'),
    ('/api/water/', 'health_tracking'),
    ('/api/sleep/', 'health_tracking'),
    ('/api/weight/', 'health_tracking'),
    ('/api/foods/', 'food_database'),
    ('/api/diet-plans/', 'meal_plans'),
    ('/api/diet-plan-meals/', 'meal_plans'),
    ('/api/meal-completions/', 'meal_plans'),
    ('/api/notifications/', 'realtime_notifications'),
    ('/api/conversations/', 'messaging'),
    ('/api/chat/', 'messaging'),
    ('/api/reports/', 'reports_analytics'),
)

ADMIN_FEATURE_PREFIXES = (
    ('/djadmin/health/food/', 'food_database'),
    ('/djadmin/health/', 'health_tracking'),
    ('/djadmin/nutrition/', 'meal_plans'),
    ('/djadmin/blog/', 'blog_writing'),
    ('/djadmin/communication/', 'messaging'),
    ('/djadmin/accounts/healthprofile/', 'health_profile'),
)

FEATURE_PAGE_PREFIXES = (
    ('/dashboard/user/health-profile/', 'health_profile'),
    ('/dashboard/user/settings/', 'health_profile'),
    ('/dashboard/admin/foods/', 'food_database'),
    ('/dashboard/', 'health_tracking'),
    ('/nutrition/manage/', 'meal_plans'),
    ('/nutrition/', 'nutrition_tracking'),
    ('/chat/', 'messaging'),
    ('/reports/', 'reports_analytics'),
    ('/dietitian/users/', 'health_tracking'),
    ('/blog/manage/', 'blog_writing'),
)


def _matching_feature(path, rules):
    for prefix, feature in rules:
        if path.startswith(prefix) and is_feature_frozen(feature):
            return feature
    return None


class FeatureFreezeMiddleware:
    """Reject disabled backend APIs and mutations while preserving page templates."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path_info

        if path.startswith('/api/'):
            feature = _matching_feature(path, API_FEATURE_PREFIXES)
            if feature:
                return JsonResponse(
                    {
                        'detail': FEATURE_FROZEN_MESSAGE,
                        'error': FEATURE_FROZEN_MESSAGE,
                        'frozen': True,
                    },
                    status=503,
                )

        admin_feature = _matching_feature(path, ADMIN_FEATURE_PREFIXES)
        if admin_feature:
            return HttpResponse(FEATURE_FROZEN_MESSAGE, status=503, content_type='text/plain')

        page_feature = _matching_feature(path, FEATURE_PAGE_PREFIXES)
        if page_feature and request.method in ('POST', 'PUT', 'PATCH', 'DELETE'):
            return HttpResponse(FEATURE_FROZEN_MESSAGE, status=503, content_type='text/plain')

        return self.get_response(request)
