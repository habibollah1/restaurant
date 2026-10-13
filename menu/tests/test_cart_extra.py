from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient, APIRequestFactory

from menu.models import Cart, CartItem, Category, Customer, Food
from menu.permissions import IsCartItemOwnerOrGuest

User = get_user_model()


class CartExtraModelTest(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="cartextramodel",
            email="cartextramodel@example.com",
            password="testpassword123",
        )
        self.customer = Customer.objects.create(
            user=self.user,
            address="Tehran, Iran",
        )
        self.category = Category.objects.create(name="Cart Extra Category")
        self.food = Food.objects.create(
            category=self.category,
            name="Cart Extra Food",
            description="Test food",
            price="100.00",
        )
        self.cart = Cart.objects.create(customer=self.customer)
        self.item = CartItem.objects.create(
            cart=self.cart,
            food=self.food,
            quantity=2,
        )

    def test_guest_cart_string_representation(self):
        guest_cart = Cart.objects.create()

        self.assertIn("Guest Cart", str(guest_cart))

    def test_authenticated_cart_string_representation(self):
        self.assertIn("Customer", str(self.cart))

    def test_cart_item_string_representation(self):
        self.assertEqual(
            str(self.item),
            f"{self.food.name} x 2",
        )

    def test_cart_is_deleted_when_customer_is_deleted(self):
        cart_id = self.cart.id
        item_id = self.item.id

        self.customer.delete()

        self.assertFalse(Cart.objects.filter(pk=cart_id).exists())
        self.assertFalse(CartItem.objects.filter(pk=item_id).exists())


class IsCartItemOwnerOrGuestTest(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="cartextrauser",
            email="cartextrauser@example.com",
            password="UserPass123!",
        )
        self.other_user = User.objects.create_user(
            username="cartextraother",
            email="cartextraother@example.com",
            password="UserPass123!",
        )

        self.category = Category.objects.create(
            name="Cart Extra Category",
            description="Category",
        )
        self.food = Food.objects.create(
            category=self.category,
            name="Cart Extra Food",
            description="Food",
            price="100.00",
        )

        self.guest_cart = Cart.objects.create()
        self.user_cart = Cart.objects.create(
            customer=Customer.objects.create(
                user=self.user,
                address="User address",
            )
        )
        self.other_cart = Cart.objects.create(
            customer=Customer.objects.create(
                user=self.other_user,
                address="Other address",
            )
        )

        self.user_item = CartItem.objects.create(
            cart=self.user_cart,
            food=self.food,
            quantity=3,
        )
        self.other_item = CartItem.objects.create(
            cart=self.other_cart,
            food=self.food,
            quantity=4,
        )
        self.guest_item = CartItem.objects.create(
            cart=self.guest_cart,
            food=self.food,
            quantity=2,
        )

    def test_guest_can_access_own_item_with_token(self):
        factory = APIRequestFactory()
        request = factory.get(
            "/",
            HTTP_X_CART_TOKEN=self.guest_cart.guest_token,
        )
        request.user = type(
            "AnonymousUser",
            (),
            {"is_authenticated": False},
        )()

        permission = IsCartItemOwnerOrGuest()

        self.assertTrue(
            permission.has_object_permission(
                request,
                None,
                self.guest_item,
            )
        )

    def test_guest_cannot_access_item_without_token(self):
        factory = APIRequestFactory()
        request = factory.get("/")
        request.user = type(
            "AnonymousUser",
            (),
            {"is_authenticated": False},
        )()

        permission = IsCartItemOwnerOrGuest()

        self.assertFalse(
            permission.has_object_permission(
                request,
                None,
                self.guest_item,
            )
        )

    def test_guest_cannot_access_another_guest_item(self):
        another_cart = Cart.objects.create()
        another_item = CartItem.objects.create(
            cart=another_cart,
            food=self.food,
            quantity=1,
        )
        request = APIClient().get(
            "/",
            HTTP_X_CART_TOKEN=self.guest_cart.guest_token,
        )
        request.user = type(
            "AnonymousUser",
            (),
            {"is_authenticated": False},
        )()

        permission = IsCartItemOwnerOrGuest()

        self.assertFalse(
            permission.has_object_permission(
                request,
                None,
                another_item,
            )
        )

    def test_authenticated_user_can_access_own_item(self):
        request = APIClient().get("/")
        request.user = self.user

        permission = IsCartItemOwnerOrGuest()

        self.assertTrue(
            permission.has_object_permission(
                request,
                None,
                self.user_item,
            )
        )

    def test_authenticated_user_cannot_access_another_users_item(self):
        request = APIClient().get("/")
        request.user = self.user

        permission = IsCartItemOwnerOrGuest()

        self.assertFalse(
            permission.has_object_permission(
                request,
                None,
                self.other_item,
            )
        )


class CartExtraAPIContractTest(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.user = User.objects.create_user(
            username="contractuser",
            email="contractuser@example.com",
            password="UserPass123!",
        )
        self.customer = Customer.objects.create(
            user=self.user,
            address="User address",
        )
        self.category = Category.objects.create(
            name="Contract Category",
            description="Category",
        )
        self.food = Food.objects.create(
            category=self.category,
            name="Contract Food",
            description="Food",
            price="100.00",
        )

    def get_access_token(self):
        response = self.client.post(
            "/auth/jwt/create/",
            {"username": "contractuser", "password": "UserPass123!"},
            format="json",
        )
        return response.data["access"]

    def test_authenticated_user_without_customer_profile_cannot_get_current_cart(self):
        from django.contrib.auth import get_user_model

        User = get_user_model()
        User.objects.create_user(
            username="profilelesscontract",
            email="profilelesscontract@example.com",
            password="UserPass123!",
        )

        response = self.client.post(
            "/auth/jwt/create/",
            {"username": "profilelesscontract", "password": "UserPass123!"},
            format="json",
        )
        self.client.credentials(
            HTTP_AUTHORIZATION=f"JWT {response.data['access']}"
        )

        response = self.client.get("/carts/current/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_get_cart_list_endpoint_is_not_routable(self):
        token = self.get_access_token()
        self.client.credentials(HTTP_AUTHORIZATION=f"JWT {token}")

        response = self.client.get("/carts/")

        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_update_cart_using_put_is_not_allowed(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get("/carts/current/")
        cart_id = response.data["id"]

        response = self.client.put(
            f"/carts/{cart_id}/",
            {},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_delete_cart_using_delete_is_not_allowed(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get("/carts/current/")
        cart_id = response.data["id"]

        response = self.client.delete(f"/carts/{cart_id}/")

        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_add_cart_item_requires_food(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get("/carts/current/")
        cart_id = response.data["id"]

        response = self.client.post(
            f"/carts/{cart_id}/items/",
            {"quantity": 2},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("food", response.data)

    def test_update_cart_item_rejects_invalid_quantity(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get("/carts/current/")
        cart_id = response.data["id"]

        add_response = self.client.post(
            f"/carts/{cart_id}/items/",
            {"food": self.food.id, "quantity": 2},
            format="json",
        )
        item_id = add_response.data["id"]

        response = self.client.patch(
            f"/carts/{cart_id}/items/{item_id}/",
            {"quantity": 32768},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("quantity", response.data)
''