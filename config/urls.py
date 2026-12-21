"""URL configuration for config project."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.permissions import BasePermission

# Register OpenAPI auth extensions (JWT header scheme).
import config.schema  # noqa: F401

admin.site.site_header = 'Menu'


class SchemaAccessPermission(BasePermission):
    """Keep schema/docs public in development and staff-only in production."""

    def has_permission(self, request, view):
        if settings.DEBUG:
            return True
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.is_staff
        )


urlpatterns = [
    path('admin/', admin.site.urls),
    path(
        'api/schema/',
        SpectacularAPIView.as_view(permission_classes=[SchemaAccessPermission]),
        name='schema',
    ),
    path(
        'api/docs/',
        SpectacularSwaggerView.as_view(
            url_name='schema',
            permission_classes=[SchemaAccessPermission],
        ),
        name='swagger-ui',
    ),
    path('', include('menu.urls')),
    path('auth/', include('core.auth_urls')),
    path('payments/', include('payments.urls')),
]

if settings.DEBUG:
    urlpatterns += [
        path('__debug__/', include('debug_toolbar.urls')),
    ]
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler404 = 'config.errors.handler404'
handler500 = 'config.errors.handler500'
