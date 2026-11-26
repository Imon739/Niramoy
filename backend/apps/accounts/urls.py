"""URL routing for accounts pages."""
from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('', views.home_view, name='home'),
    path('accounts/login/', views.login_view, name='login'),
    path('accounts/register/', views.register_view, name='register'),
    path('accounts/logout/', views.logout_view, name='logout'),
    path('accounts/pending-approval/', views.pending_approval_view, name='pending_approval'),
    path('dietitian/users/', views.dietitian_users_view, name='dietitian_users'),
    path('dietitian/profile-settings/', views.dietitian_profile_settings_view, name='dietitian_profile_settings'),
    path('admin-panel/users/', views.admin_users_view, name='admin_users'),
    path('admin-panel/users/<int:user_id>/toggle/', views.admin_toggle_user_view, name='admin_toggle_user'),
    path('admin-panel/dietitians/', views.admin_dietitians_view, name='admin_dietitians'),
    path('admin-panel/dietitians/<int:dp_id>/<str:action>/', views.admin_dietitian_action_view, name='admin_dietitian_action'),
]
