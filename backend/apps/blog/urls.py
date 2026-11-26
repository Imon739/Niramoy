"""URL routing for blog pages."""
from django.urls import path
from . import views

app_name = 'blog'

urlpatterns = [
    path('', views.health_blog_view, name='health_blog'),
    path('manage/', views.blog_management_view, name='blog_management'),
    path('<slug:slug>/', views.blog_detail_view, name='blog_detail'),
]
