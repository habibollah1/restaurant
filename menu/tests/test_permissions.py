from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIRequestFactory

from menu.models import Cart, CartItem, Category, Customer, Food
from menu.permissions import (
    IsAdminOrReadOnlyAuthenticated,
    IsCartOwnerOrGuest,
    IsCartItemOwnerOrGuest,
    IsCommentOwnerOrAdmin,
)


class IsCartOwnerOrGuestTest(TestCase):

    def setUp(self):
        User = get_user_model()

        self.user = User.objects.create_user(
            username="cartuser",
            email="cart@example.com",
            password="testpassword123",
        )

        self.other_user = User.objects.create_user(
            username="otheruser",
            email="other@example.com",
            password="testpassword123",
        )

        self.customer = Customer.objects.create(
            user=self.user,
            address="Tehran, Iran",
        )

        self.other_customer = Customer.objects.create(
            user=self.other_user,
            address="Tehran, Iran",
        )

        self.guest_cart = Cart.objects.create()

        self.user_cart = Cart.objects.create(
            customer=self.customer
        )

        self.other_user_cart = Cart.objects.create(
            customer=self.other_customer
        )

        self.factory = APIRequestFactory()
        self.permission = IsCartOwnerOrGuest()

    def test_guest_can_access_own_cart_with_token(self):
        request = self.factory.get(
            "/carts/",
            HTTP_X_CART_TOKEN=self.guest_cart.guest_token
        )

        request.user = type(
            "AnonymousUser",
            (),
            {"is_authenticated": False}
        )()

        self.assertTrue(
            self.permission.has_object_permission(
                request,
                None,
                self.guest_cart
            )
        )

    def test_guest_cannot_access_cart_without_token(self):
        request = self.factory.get("/carts/")

        request.user = type(
            "AnonymousUser",
            (),
            {"is_authenticated": False}
        )()

        self.assertFalse(
            self.permission.has_object_permission(
                request,
                None,
                self.guest_cart
            )
        )

    def test_guest_cannot_access_another_guest_cart(self):
        another_guest_cart = Cart.objects.create()

        request = self.factory.get(
            "/carts/",
            HTTP_X_CART_TOKEN=self.guest_cart.guest_token
        )

        request.user = type(
            "AnonymousUser",
            (),
            {"is_authenticated": False}
        )()

        self.assertFalse(
            self.permission.has_object_permission(
                request,
                None,
                another_guest_cart
            )
        )

    def test_user_can_access_own_cart(self):
        request = self.factory.get("/carts/")
        request.user = self.user

        self.assertTrue(
            self.permission.has_object_permission(
                request,
                None,
                self.user_cart
            )
        )

    def test_user_cannot_access_another_user_cart(self):
        request = self.factory.get("/carts/")
        request.user = self.user

        self.assertFalse(
            self.permission.has_object_permission(
                request,
                None,
                self.other_user_cart
            )
        )


from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser

User = get_user_model()


class IsAdminOrReadOnlyAuthenticatedPermissionMatrixTest(TestCase):
    def setUp(self):
        self.factory = APIRequestFactory()
        self.permission = IsAdminOrReadOnlyAuthenticated()

        self.regular_user = User.objects.create_user(
            username="appendedregular",
            email="appendedregular@example.com",
            password="TestPass123!",
        )
        self.staff_user = User.objects.create_user(
            username="appendedstaff",
            email="appendedstaff@example.com",
            password="TestPass123!",
            is_staff=True,
        )
        self.anonymous_user = AnonymousUser()

    def _has_permission(self, user, method):
        request = self.factory.generic(method, "/permission-test/")
        request.user = user
        return self.permission.has_permission(request, None)

    def test_anonymous_user_can_read(self):
        self.assertTrue(self._has_permission(self.anonymous_user, "GET"))

    def test_anonymous_user_cannot_write(self):
        self.assertFalse(self._has_permission(self.anonymous_user, "POST"))

    def test_anonymous_user_cannot_delete(self):
        self.assertFalse(self._has_permission(self.anonymous_user, "DELETE"))

    def test_regular_user_can_read(self):
        self.assertTrue(self._has_permission(self.regular_user, "GET"))

    def test_regular_user_cannot_post(self):
        self.assertFalse(self._has_permission(self.regular_user, "POST"))

    def test_regular_user_cannot_put(self):
        self.assertFalse(self._has_permission(self.regular_user, "PUT"))

    def test_regular_user_cannot_patch(self):
        self.assertFalse(self._has_permission(self.regular_user, "PATCH"))

    def test_regular_user_cannot_delete(self):
        self.assertFalse(self._has_permission(self.regular_user, "DELETE"))

    def test_staff_user_can_read(self):
        self.assertTrue(self._has_permission(self.staff_user, "GET"))

    def test_staff_user_can_create(self):
        self.assertTrue(self._has_permission(self.staff_user, "POST"))

    def test_staff_user_can_update(self):
        self.assertTrue(self._has_permission(self.staff_user, "PUT"))

    def test_staff_user_can_patch(self):
        self.assertTrue(self._has_permission(self.staff_user, "PATCH"))

    def test_staff_user_can_delete(self):
        self.assertTrue(self._has_permission(self.staff_user, "DELETE"))


class IsCommentOwnerOrAdminPermissionMatrixTest(TestCase):
    def setUp(self):
        self.factory = APIRequestFactory()
        self.permission = IsCommentOwnerOrAdmin()

        self.owner = User.objects.create_user(
            username="appendedcommentowner",
            email="appendedcommentowner@example.com",
            password="TestPass123!",
        )
        self.other_user = User.objects.create_user(
            username="appendedcommentother",
            email="appendedcommentother@example.com",
            password="TestPass123!",
        )
        self.admin = User.objects.create_user(
            username="appendedcommentadmin",
            email="appendedcommentadmin@example.com",
            password="TestPass123!",
            is_staff=True,
        )
        self.anonymous_user = AnonymousUser()

        self.owner_comment = type(
            "OwnerComment",
            (),
            {"user_id": self.owner.id},
        )()

    def _request(self, method, path="/comments/1/", data=None):
        if method in {"GET", "HEAD", "OPTIONS"}:
            return self.factory.generic(method, path)
        return self.factory.generic(
            method,
            path,
            data or {},
            content_type="application/json",
        )

    def test_anonymous_user_can_read_comments(self):
        request = self._request("GET")
        request.user = self.anonymous_user
        self.assertTrue(
            self.permission.has_permission(request, None)
        )

    def test_authenticated_user_can_read_comments(self):
        request = self._request("GET")
        request.user = self.owner
        self.assertTrue(
            self.permission.has_permission(request, None)
        )

    def test_admin_can_read_comments(self):
        request = self._request("GET")
        request.user = self.admin
        self.assertTrue(
            self.permission.has_permission(request, None)
        )

    def test_anonymous_user_cannot_create_comment(self):
        request = self._request("POST", data={"body": "comment"})
        request.user = self.anonymous_user
        self.assertFalse(
            self.permission.has_permission(request, None)
        )

    def test_authenticated_user_can_create_comment(self):
        request = self._request("POST", data={"body": "comment"})
        request.user = self.owner
        self.assertTrue(
            self.permission.has_permission(request, None)
        )

    def test_admin_can_create_comment(self):
        request = self._request("POST", data={"body": "comment"})
        request.user = self.admin
        self.assertTrue(
            self.permission.has_permission(request, None)
        )

    def test_owner_can_read_own_comment_object(self):
        request = self._request("GET")
        request.user = self.owner
        self.assertTrue(
            self.permission.has_object_permission(
                request,
                None,
                self.owner_comment,
            )
        )

    def test_other_user_can_read_owned_comment_object(self):
        request = self._request("GET")
        request.user = self.other_user
        self.assertTrue(
            self.permission.has_object_permission(
                request,
                None,
                self.owner_comment,
            )
        )

    def test_owner_can_update_own_comment(self):
        request = self._request("PATCH", data={"body": "updated"})
        request.user = self.owner
        self.assertTrue(
            self.permission.has_object_permission(
                request,
                None,
                self.owner_comment,
            )
        )

    def test_owner_can_delete_own_comment(self):
        request = self._request("DELETE")
        request.user = self.owner
        self.assertTrue(
            self.permission.has_object_permission(
                request,
                None,
                self.owner_comment,
            )
        )

    def test_other_user_cannot_update_comment(self):
        request = self._request("PATCH", data={"body": "updated"})
        request.user = self.other_user
        self.assertFalse(
            self.permission.has_object_permission(
                request,
                None,
                self.owner_comment,
            )
        )

    def test_other_user_cannot_delete_comment(self):
        request = self._request("DELETE")
        request.user = self.other_user
        self.assertFalse(
            self.permission.has_object_permission(
                request,
                None,
                self.owner_comment,
            )
        )

    def test_admin_can_update_comment(self):
        request = self._request("PATCH", data={"body": "updated"})
        request.user = self.admin
        self.assertTrue(
            self.permission.has_object_permission(
                request,
                None,
                self.owner_comment,
            )
        )

    def test_admin_can_delete_comment(self):
        request = self._request("DELETE")
        request.user = self.admin
        self.assertTrue(
            self.permission.has_object_permission(
                request,
                None,
                self.owner_comment,
            )
        )





class IsCartAndCartItemOwnerOrGuestMissingPermissionMatrixTest(TestCase):
    def setUp(self):
        User = get_user_model()

        self.user = User.objects.create_user(
            username="missingcartuser",
            email="missingcartuser@example.com",
            password="TestPass123!",
        )
        self.other_user = User.objects.create_user(
            username="missingcartother",
            email="missingcartother@example.com",
            password="TestPass123!",
        )

        self.customer = Customer.objects.create(
            user=self.user,
            address="User address",
        )
        self.other_customer = Customer.objects.create(
            user=self.other_user,
            address="Other address",
        )

        self.cart = Cart.objects.create(customer=self.customer)
        self.guest_cart = Cart.objects.create()

        self.category = Category.objects.create(name="Missing Permission Category")
        self.food = Food.objects.create(
            category=self.category,
            name="Missing Permission Food",
            price="100.00",
        )
        self.cart_item = CartItem.objects.create(
            cart=self.cart,
            food=self.food,
            quantity=1,
        )
        self.guest_item = CartItem.objects.create(
            cart=self.guest_cart,
            food=self.food,
            quantity=1,
        )

        self.cart_permission = IsCartOwnerOrGuest()
        self.cart_item_permission = IsCartItemOwnerOrGuest()
        self.factory = APIRequestFactory()

    def test_cart_guest_with_wrong_token_cannot_access_cart(self):
        request = self.factory.get(
            "/carts/",
            HTTP_X_CART_TOKEN="wrong-token-value",
        )
        request.user = type(
            "AnonymousUser",
            (),
            {"is_authenticated": False},
        )()

        self.assertFalse(
            self.cart_permission.has_object_permission(
                request,
                None,
                self.guest_cart,
            )
        )

    def test_cart_guest_cannot_access_authenticated_users_cart(self):
        request = self.factory.get(
            "/carts/",
            HTTP_X_CART_TOKEN=self.guest_cart.guest_token,
        )
        request.user = type(
            "AnonymousUser",
            (),
            {"is_authenticated": False},
        )()
        self.assertFalse(
            self.cart_permission.has_object_permission(
                request,
                None,
                self.cart,
            )
        )

    def test_authenticated_user_cannot_access_guest_cart(self):
        request = self.factory.get("/carts/")
        request.user = self.user
        self.assertFalse(
            self.cart_permission.has_object_permission(
                request,
                None,
                self.guest_cart,
            )
        )

    def test_cart_item_guest_with_wrong_token_cannot_access_item(self):
        request = self.factory.get(
            "/cart-items/",
            HTTP_X_CART_TOKEN="wrong-token-value",
        )
        request.user = type(
            "AnonymousUser",
            (),
            {"is_authenticated": False},
        )()

        self.assertFalse(
            self.cart_item_permission.has_object_permission(
                request,
                None,
                self.guest_item,
            )
        )
