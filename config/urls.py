"""URL configuration for config project."""

from django.conf import settings
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = 'Menu'


urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('menu.urls')),
    path('auth/', include('djoser.urls')),
    path('auth/', include('djoser.urls.jwt')),
]

if settings.DEBUG:
    urlpatterns += [
        path('__debug__/', include('debug_toolbar.urls')),
    ]
