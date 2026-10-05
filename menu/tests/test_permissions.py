from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIRequestFactory

from menu.models import Customer, Cart
from menu.permissions import IsCartOwnerOrGuest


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
        