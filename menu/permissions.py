from rest_framework import permissions
from django.core.exceptions import ValidationError
import copy

from .models import Cart


class IsAdminOrReadOnlyAuthenticated(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_staff)


class IsCartOwner(permissions.BasePermission):
    def has_permission(self, request, view):
        cart_pk = view.kwargs.get('cart_pk')
        if not cart_pk:
            return True
        try:
            return Cart.objects.filter(
                id=cart_pk,
                customer__user=request.user,
                is_active=True
            ).exists()
        except (ValueError, ValidationError):
            return False
  

class CustomDjangoModelPermission(permissions.DjangoModelPermissions):
    def __init__(self):
        self.perms_map = copy.deepcopy(self.perms_map)
        self.perms_map['GET'] = ['%(app_label)s.view_%(model_name)s']


class IsCommentOwnerOrAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        if request.user.is_staff:
            return True

        if request.method in ['PUT', 'PATCH', 'DELETE']:
            return obj.user_id == request.user.id

        return True
    