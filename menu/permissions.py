from rest_framework import permissions
import copy


class IsAdminOrReadOnlyAuthenticated(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_staff)
  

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


class IsCartOwnerOrGuest(permissions.BasePermission):

    def has_object_permission(self, request, view, obj):
        # Authenticated user
        if request.user.is_authenticated:
            return (
                obj.customer is not None
                and obj.customer.user_id == request.user.id
            )

        # Guest user
        guest_token = request.headers.get('X-Cart-Token')

        return (
            obj.customer is None
            and obj.guest_token
            and obj.guest_token == guest_token
        )

class IsCartItemOwnerOrGuest(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        cart = obj.cart

        # Authenticated user
        if request.user.is_authenticated:
            return (
                cart.customer is not None
                and cart.customer.user_id == request.user.id
            )

        # Guest user
        guest_token = request.headers.get('X-Cart-Token')

        return (
            cart.customer is None
            and cart.guest_token
            and cart.guest_token == guest_token
        )
    