"""NIRAMOY URL Configuration."""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('djadmin/', admin.site.urls),
    path('', include('apps.accounts.urls')),
    path('accounts/', include('allauth.urls')),
    path('dashboard/', include('apps.health.urls')),
    path('nutrition/', include('apps.nutrition.urls')),
    path('blog/', include('apps.blog.urls')),
    path('chat/', include('apps.communication.urls')),
    path('reports/', include('apps.reports.urls')),
    # API endpoints
    path('api/auth/', include('apps.accounts.api_urls')),
    path('api/', include('apps.health.api_urls')),
    path('api/', include('apps.nutrition.api_urls')),
    path('api/', include('apps.blog.api_urls')),
    path('api/', include('apps.communication.api_urls')),
    path('api/', include('apps.reports.api_urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
