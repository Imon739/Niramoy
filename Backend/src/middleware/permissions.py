"""Role-based permissions for NIRAMOY."""
from rest_framework import permissions


def get_user_role(user):
    if not user or not user.is_authenticated:
        return None
    profile = getattr(user, 'profile', None)
    return profile.role if profile else 'user'


class IsAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return get_user_role(request.user) == 'admin'


class IsDietitian(permissions.BasePermission):
    def has_permission(self, request, view):
        if get_user_role(request.user) != 'dietitian':
            return False
        dp = getattr(request.user, 'dietitian_profile', None)
        return bool(dp and dp.is_verified and request.user.is_active)


class IsUser(permissions.BasePermission):
    def has_permission(self, request, view):
        return get_user_role(request.user) == 'user'


class IsDietitianOrAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        role = get_user_role(request.user)
        if role == 'admin':
            return True
        if role == 'dietitian':
            dp = getattr(request.user, 'dietitian_profile', None)
            return bool(dp and dp.is_verified and request.user.is_active)
        return False
