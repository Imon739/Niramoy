"""URL routing for health pages."""
from django.urls import path
from . import views

app_name = 'health'

urlpatterns = [
    path('user/', views.user_dashboard_view, name='user_dashboard'),
    path('user/health-profile/', views.health_profile_view, name='health_profile'),
    path('user/meals/', views.meal_tracking_view, name='meal_tracking'),
    path('user/meals/add/', views.add_meal_view, name='add_meal'),
    path('user/meals/<int:meal_id>/delete/', views.delete_meal_view, name='delete_meal'),
    path('user/water/', views.water_tracking_view, name='water_tracking'),
    path('user/sleep/', views.sleep_tracking_view, name='sleep_tracking'),
    path('user/weight/', views.weight_tracking_view, name='weight_tracking'),
    path('user/settings/', views.settings_view, name='settings'),
    path('dietitian/', views.dietitian_dashboard_view, name='dietitian_dashboard'),
    path('admin/', views.admin_dashboard_view, name='admin_dashboard'),
    path('admin/foods/', views.food_database_view, name='food_database'),
    path('admin/settings/', views.admin_settings_view, name='admin_settings'),
]
