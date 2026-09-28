from rest_framework import permissions
import copy

from .models import Cart

# class IsAdminOrReadOnly(permissions.BasePermission):
#     def has_permission(self, request, view):
#         # return bool(request.method == 'GET' or (request.user and request.user.is_staff))
#         if request.method in permissions.SAFE_METHODS:
#             return True
#         return bool(request.user and request.user.is_staff)

class IsAdminOrReadOnlyAuthenticated(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        if request.method == 'POST':
            return bool(request.user and request.user.is_authenticated)
        return bool(request.user and request.user.is_staff) 


class IsCartOwner(permissions.BasePermission):
    def has_permission(self, request, view):
        cart_pk = view.kwargs.get('cart_pk')
        if not cart_pk:
            return True
        return Cart.objects.filter(id=cart_pk, customer__user=request.user,
                                    is_active=True).exists()    
  

class CustomDjangoModelPermission(permissions.DjangoModelPermissions):
    def __init__(self):
        self.perms_map = copy.deepcopy(self.perms_map)
        self.perms_map['GET'] = ['%(app_label)s.view_%(model_name)s']
