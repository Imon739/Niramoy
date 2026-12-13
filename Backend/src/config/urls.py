"""NIRAMOY URL Configuration."""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('djadmin/', admin.site.urls),
    path('', include('modules.accounts.urls')),
    path('accounts/', include('allauth.urls')),
    path('dashboard/', include('modules.health.urls')),
    path('nutrition/', include('modules.nutrition.urls')),
    path('blog/', include('modules.blog.urls')),
    path('chat/', include('modules.communication.urls')),
    path('reports/', include('modules.reports.urls')),
    # API endpoints
    path('api/auth/', include('modules.accounts.api_urls')),
    path('api/', include('modules.health.api_urls')),
    path('api/', include('modules.nutrition.api_urls')),
    path('api/', include('modules.blog.api_urls')),
    path('api/', include('modules.communication.api_urls')),
    path('api/', include('modules.reports.api_urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
