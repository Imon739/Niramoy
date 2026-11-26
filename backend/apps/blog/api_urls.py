"""REST API URL routing for blog."""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import api_views

router = DefaultRouter()
router.register(r'blog/published', api_views.PublishedBlogViewSet, basename='api-blog-published')
router.register(r'blog/manage', api_views.BlogManagementViewSet, basename='api-blog-manage')

urlpatterns = [
    path('', include(router.urls)),
]
