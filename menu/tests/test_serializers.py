from decimal import Decimal
from django.test import TestCase
from django.utils import timezone
from django.contrib.auth import get_user_model
from rest_framework.test import APIRequestFactory
from rest_framework.exceptions import ValidationError

from menu.models import Cart, CartItem, Category, Coupon, Customer, Food
from menu.serializers import CartItemSerializer, CartSerializer


from menu.serializers import (
    CartItemSerializer,
    AddCartItemSerializer,
    UpdateCartItemSerializer,
)

User = get_user_model()


class CartSerializerTest(TestCase):

    def test_guest_token_is_included_in_serialized_data(self):
        cart = Cart.objects.create()

        serializer = CartSerializer(cart)

        self.assertEqual(
            serializer.data['guest_token'],
            cart.guest_token
        )

    def test_guest_token_is_read_only(self):
        cart = Cart.objects.create()

        original_token = cart.guest_token

        serializer = CartSerializer(
            cart,
            data={
                'guest_token': 'fake-token'
            },
            partial=True
        )

        self.assertTrue(serializer.is_valid())

        serializer.save()
        cart.refresh_from_db()

        self.assertEqual(
            cart.guest_token,
            original_token
        )

    def setUp(self):
        self.category = Category.objects.create(
            name="Pizza"
        )

        self.food = Food.objects.create(
            category=self.category,
            name="Margherita Pizza",
            description="Classic pizza",
            price=Decimal("100.00"),
        )

        self.cart = Cart.objects.create()


    def test_empty_cart_has_zero_total(self):
        serializer = CartSerializer(self.cart)

        self.assertEqual(
            serializer.data['subtotal'],
            Decimal('0')
        )

        self.assertEqual(
            serializer.data['discount_amount'],
            Decimal('0')
        )

        self.assertEqual(
            serializer.data['total_price'],
            Decimal('0')
        )


    def test_subtotal_is_calculated_correctly(self):
        CartItem.objects.create(
            cart=self.cart,
            food=self.food,
            quantity=2,
        )

        serializer = CartSerializer(self.cart)

        self.assertEqual(
            serializer.data['subtotal'],
            Decimal('200.00')
        )


    def test_percent_coupon_discount_is_calculated_correctly(self):
        coupon = Coupon.objects.create(
            code="PERCENT10",
            discount=Decimal('10.00'),
            discount_type=Coupon.DISCOUNT_PERCENT,
            expiration_date=timezone.now() + timezone.timedelta(days=7),
        )

        CartItem.objects.create(
            cart=self.cart,
            food=self.food,
            quantity=2,
        )

        self.cart.coupon = coupon
        self.cart.save()

        serializer = CartSerializer(self.cart)

        self.assertEqual(
            serializer.data['subtotal'],
            Decimal('200.00')
        )

        self.assertEqual(
            serializer.data['discount_amount'],
            Decimal('20.00')
        )

        self.assertEqual(
            serializer.data['total_price'],
            Decimal('180.00')
        )


    def test_amount_coupon_discount_cannot_exceed_subtotal(self):
        coupon = Coupon.objects.create(
            code="AMOUNT500",
            discount=Decimal('500.00'),
            discount_type=Coupon.DISCOUNT_AMOUNT,
            expiration_date=timezone.now() + timezone.timedelta(days=7),
        )

        CartItem.objects.create(
            cart=self.cart,
            food=self.food,
            quantity=1,
        )

        self.cart.coupon = coupon
        self.cart.save()

        serializer = CartSerializer(self.cart)

        self.assertEqual(
            serializer.data['subtotal'],
            Decimal('100.00')
        )

        self.assertEqual(
            serializer.data['discount_amount'],
            Decimal('100.00')
        )

        self.assertEqual(
            serializer.data['total_price'],
            Decimal('0.00')
        )


    def test_coupon_code_is_included_in_serialized_data(self):
        coupon = Coupon.objects.create(
            code="TEST2026",
            discount=Decimal('10.00'),
            discount_type=Coupon.DISCOUNT_PERCENT,
            expiration_date=timezone.now() + timezone.timedelta(days=7),
        )

        self.cart.coupon = coupon
        self.cart.save()

        serializer = CartSerializer(self.cart)

        self.assertEqual(
            serializer.data['coupon_code'],
            "TEST2026"
        )


class CartItemSerializerTest(TestCase):

    def setUp(self):
        self.category = Category.objects.create(name="Pizza")

        self.food = Food.objects.create(
            category=self.category,
            name="Margherita",
            description="Classic pizza",
            price=Decimal("100.00"),
            discount_percent=Decimal("20.00"),
        )

        self.cart = Cart.objects.create()

        self.cart_item = CartItem.objects.create(
            cart=self.cart,
            food=self.food,
            quantity=3,
        )

    def test_food_details_are_included(self):
        serializer = CartItemSerializer(self.cart_item)

        self.assertEqual(serializer.data["food"]["id"], self.food.id)
        self.assertEqual(serializer.data["food"]["name"], self.food.name)

    def test_quantity_is_included(self):
        serializer = CartItemSerializer(self.cart_item)

        self.assertEqual(serializer.data["quantity"], 3)

    def test_item_total_uses_final_price(self):
        serializer = CartItemSerializer(self.cart_item)

        self.assertEqual(
            Decimal(str(serializer.data["item_total"])),
            Decimal("240.00"),
        )


class UpdateCartItemSerializerTest(TestCase):

    def setUp(self):
        self.category = Category.objects.create(name="Pizza")

        self.food = Food.objects.create(
            category=self.category,
            name="Margherita",
            description="Classic pizza",
            price=Decimal("100.00"),
        )

        self.cart = Cart.objects.create()

        self.cart_item = CartItem.objects.create(
            cart=self.cart,
            food=self.food,
            quantity=2,
        )

    def test_valid_quantity(self):
        serializer = UpdateCartItemSerializer(
            self.cart_item,
            data={"quantity": 5},
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_quantity_cannot_be_zero(self):
        serializer = UpdateCartItemSerializer(
            self.cart_item,
            data={"quantity": 0},
        )

        self.assertFalse(serializer.is_valid())

    def test_quantity_cannot_be_negative(self):
        serializer = UpdateCartItemSerializer(
            self.cart_item,
            data={"quantity": -1},
        )

        self.assertFalse(serializer.is_valid())

    def test_quantity_cannot_exceed_maximum(self):
        serializer = UpdateCartItemSerializer(
            self.cart_item,
            data={"quantity": 32768},
        )

        self.assertFalse(serializer.is_valid())

    def test_quantity_32767_is_valid(self):
        serializer = UpdateCartItemSerializer(
            self.cart_item,
            data={"quantity": 32767},
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)


class AddCartItemSerializerTest(TestCase):

    def setUp(self):
        self.factory = APIRequestFactory()

        self.category = Category.objects.create(name="Pizza")

        self.food = Food.objects.create(
            category=self.category,
            name="Margherita",
            description="Classic pizza",
            price=Decimal("100.00"),
        )

        self.cart = Cart.objects.create()

        self.user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="testpassword123",
        )

        self.customer = Customer.objects.create(
            user=self.user,
            address="Test address",
        )

        self.user_cart = Cart.objects.create(
            customer=self.customer,
        )

    def get_guest_serializer(self, data, cart=None, token=None):
        request = self.factory.post(
            "/",
            data,
            format="json",
            HTTP_X_CART_TOKEN=token or "",
        )

        request.user = type(
            "AnonymousUser",
            (),
            {"is_authenticated": False},
        )()

        return AddCartItemSerializer(
            data=data,
            context={
                "request": request,
                "cart_pk": cart.pk if cart else self.cart.pk,
            },
        )

    def get_user_serializer(self, data, cart=None):
        request = self.factory.post("/", data, format="json")
        request.user = self.user

        return AddCartItemSerializer(
            data=data,
            context={
                "request": request,
                "cart_pk": cart.pk if cart else self.user_cart.pk,
            },
        )

    def test_valid_guest_cart_item_creation(self):
        serializer = self.get_guest_serializer(
            {"food": self.food.id, "quantity": 2},
            token=self.cart.guest_token,
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

        item = serializer.save()

        self.assertEqual(item.cart, self.cart)
        self.assertEqual(item.food, self.food)
        self.assertEqual(item.quantity, 2)

    def test_valid_authenticated_cart_item_creation(self):
        serializer = self.get_user_serializer(
            {"food": self.food.id, "quantity": 2},
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

        item = serializer.save()

        self.assertEqual(item.cart, self.user_cart)
        self.assertEqual(item.quantity, 2)

    def test_existing_cart_item_quantity_is_increased(self):
        existing_item = CartItem.objects.create(
            cart=self.cart,
            food=self.food,
            quantity=2,
        )

        serializer = self.get_guest_serializer(
            {"food": self.food.id, "quantity": 3},
            token=self.cart.guest_token,
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

        item = serializer.save()

        existing_item.refresh_from_db()

        self.assertEqual(item.pk, existing_item.pk)
        self.assertEqual(existing_item.quantity, 5)
        self.assertEqual(
            CartItem.objects.filter(
                cart=self.cart,
                food=self.food,
            ).count(),
            1,
        )

    def test_missing_guest_token_is_rejected(self):
        serializer = self.get_guest_serializer(
            {"food": self.food.id, "quantity": 1},
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

        with self.assertRaises(ValidationError):
            serializer.save()

    def test_invalid_guest_token_cannot_access_cart(self):
        serializer = self.get_guest_serializer(
            {"food": self.food.id, "quantity": 1},
            token="invalid-token",
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

        with self.assertRaises(Exception):
            serializer.save()

    def test_guest_cannot_access_another_guest_cart(self):
        another_cart = Cart.objects.create()

        serializer = self.get_guest_serializer(
            {"food": self.food.id, "quantity": 1},
            cart=another_cart,
            token=self.cart.guest_token,
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

        with self.assertRaises(Exception):
            serializer.save()

    def test_guest_cannot_access_authenticated_cart(self):
        serializer = self.get_guest_serializer(
            {"food": self.food.id, "quantity": 1},
            cart=self.user_cart,
            token=self.cart.guest_token,
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

        with self.assertRaises(Exception):
            serializer.save()

    def test_authenticated_user_cannot_access_another_users_cart(self):
        another_user = User.objects.create_user(
            username="anotheruser",
            email="another@example.com",
            password="testpassword123",
        )

        another_customer = Customer.objects.create(
            user=another_user,
            address="Another address",
        )

        another_cart = Cart.objects.create(
            customer=another_customer,
        )

        serializer = self.get_user_serializer(
            {"food": self.food.id, "quantity": 1},
            cart=another_cart,
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

        with self.assertRaises(Exception):
            serializer.save()

    def test_inactive_cart_cannot_receive_items(self):
        self.cart.is_active = False
        self.cart.save(update_fields=["is_active"])

        serializer = self.get_guest_serializer(
            {"food": self.food.id, "quantity": 1},
            token=self.cart.guest_token,
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

        with self.assertRaises(Exception):
            serializer.save()

    def test_final_quantity_cannot_exceed_32767(self):
        CartItem.objects.create(
            cart=self.cart,
            food=self.food,
            quantity=32767,
        )

        serializer = self.get_guest_serializer(
            {"food": self.food.id, "quantity": 1},
            token=self.cart.guest_token,
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

        with self.assertRaises(ValidationError):
            serializer.save()

    def test_quantity_cannot_be_zero(self):
        serializer = self.get_guest_serializer(
            {"food": self.food.id, "quantity": 0},
            token=self.cart.guest_token,
        )

        self.assertFalse(serializer.is_valid())

    def test_quantity_cannot_be_negative(self):
        serializer = self.get_guest_serializer(
            {"food": self.food.id, "quantity": -1},
            token=self.cart.guest_token,
        )

        self.assertFalse(serializer.is_valid())

    def test_quantity_cannot_exceed_32767(self):
        serializer = self.get_guest_serializer(
            {"food": self.food.id, "quantity": 32768},
            token=self.cart.guest_token,
        )

        self.assertFalse(serializer.is_valid())

    def test_food_is_required(self):
        serializer = self.get_guest_serializer(
            {"quantity": 1},
            token=self.cart.guest_token,
        )

        self.assertFalse(serializer.is_valid())

