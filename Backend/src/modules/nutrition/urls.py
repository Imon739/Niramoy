"""URL routing for nutrition pages."""
from django.urls import path
from . import views

app_name = 'nutrition'

urlpatterns = [
    path('', views.nutrition_view, name='nutrition'),
    path('complete/<int:meal_id>/', views.toggle_meal_completion_view, name='toggle_meal_completion'),
    path('manage/', views.meal_plans_view, name='meal_plans'),
]
