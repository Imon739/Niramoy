"""REST API URL routing for nutrition."""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import api_views

router = DefaultRouter()
router.register(r'diet-plans', api_views.DietPlanViewSet, basename='api-diet-plans')
router.register(r'diet-plan-meals', api_views.DietPlanMealViewSet, basename='api-diet-plan-meals')
router.register(r'meal-completions', api_views.MealCompletionViewSet, basename='api-meal-completions')

urlpatterns = [
    path('diet-plans/my-plan/', api_views.MyPlanAPIView.as_view(), name='api-my-plan'),
    path('', include(router.urls)),
]
