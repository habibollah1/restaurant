from decimal import Decimal
from django.test import SimpleTestCase, TestCase
from django.utils import timezone
from django.contrib.auth import get_user_model
from rest_framework.test import APIRequestFactory
from rest_framework.exceptions import ValidationError

from menu.models import (
    Cart,
    CartItem,
    Category,
    Coupon,
    CouponUsage,
    Customer,
    Food,
    Comment,
    Order,
    OrderItem,
)

from menu.serializers import (
    CartItemSerializer,
    CartSerializer,
    CommentSerializer,
    RecursiveCommentSerializer,
    CouponSerializer,
    CategorySerializer,
    FoodWriteSerializer,
    FoodListSerializer,
    FoodDetailSerializer,
    round_order_total_toman,
    OrderCreateSerializer,
    OrderCustomerSerializer,
    OrderForAdminSerializer,
    OrderFoodItemSerializer,
    OrderItemSerializer,
    OrderSerializer,
    UpdateCartItemSerializer,
    UpdateOrderSerializer,
    AddCartItemSerializer,
)

User = get_user_model()


class RoundOrderTotalTomanTests(SimpleTestCase):

    def test_examples_from_financial_rule(self):
        self.assertEqual(
            round_order_total_toman(Decimal("85.25")),
            Decimal("85"),
        )
        self.assertEqual(
            round_order_total_toman(Decimal("85.49")),
            Decimal("85"),
        )
        self.assertEqual(
            round_order_total_toman(Decimal("85.50")),
            Decimal("86"),
        )
        self.assertEqual(
            round_order_total_toman(Decimal("85.85")),
            Decimal("86"),
        )

    def test_whole_toman_unchanged(self):
        self.assertEqual(
            round_order_total_toman(Decimal("144.00")),
            Decimal("144"),
        )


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


class OrderSerializerTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="orderuser",
            email="orderuser@example.com",
            password="testpassword123",
        )
        self.customer, _ = Customer.objects.get_or_create(
            user=self.user,
            defaults={"address": "Test address"},
        )

        self.category = Category.objects.create(name="Order Category")
        self.food = Food.objects.create(
            category=self.category,
            name="Order Food",
            description="Test description",
            price=Decimal("100.00"),
            discount_percent=20,
        )

        self.order = Order.objects.create(
            customer=self.customer,
            subtotal=Decimal("80.00"),
            discount_amount=Decimal("10.00"),
            total_price=Decimal("70.00"),
        )

        self.order_item = OrderItem.objects.create(
            order=self.order,
            food=self.food,
            quantity=2,
            price=self.food.final_price,
        )

    def test_order_food_item_serializer(self):
        data = OrderFoodItemSerializer(self.food).data

        self.assertEqual(data["id"], self.food.id)
        self.assertEqual(data["name"], self.food.name)
        self.assertEqual(set(data.keys()), {"id", "name"})

    def test_order_item_serializer(self):
        data = OrderItemSerializer(self.order_item).data

        self.assertEqual(data["id"], self.order_item.id)
        self.assertEqual(data["quantity"], 2)
        self.assertEqual(
            Decimal(str(data["price"])),
            self.food.final_price,
        )
        self.assertEqual(
            Decimal(str(data["item_total"])),
            Decimal("160.00"),
        )
        self.assertEqual(data["food"]["id"], self.food.id)

    def test_order_item_total_with_different_quantity(self):
        self.order_item.quantity = 3
        self.order_item.save(update_fields=["quantity"])

        data = OrderItemSerializer(self.order_item).data

        self.assertEqual(
            Decimal(str(data["item_total"])),
            Decimal("240.00"),
        )

    def test_order_serializer(self):
        data = OrderSerializer(self.order).data

        self.assertEqual(data["id"], self.order.id)
        self.assertEqual(data["status"], self.order.status)
        self.assertEqual(
            Decimal(str(data["subtotal"])),
            Decimal("80.00"),
        )
        self.assertEqual(
            Decimal(str(data["discount_amount"])),
            Decimal("10.00"),
        )
        self.assertEqual(
            Decimal(str(data["total_price"])),
            Decimal("70.00"),
        )
        self.assertEqual(len(data["items"]), 1)

    def test_order_serializer_with_coupon(self):
        coupon = Coupon.objects.create(
            code="ORDERTEST10",
            discount=Decimal("10.00"),
            discount_type=Coupon.DISCOUNT_AMOUNT,
            expiration_date=timezone.now() + timezone.timedelta(days=10),
        )

        self.order.coupon = coupon
        self.order.save(update_fields=["coupon"])

        data = OrderSerializer(self.order).data

        self.assertEqual(data["coupon_code"], coupon.code)

    def test_order_serializer_fields_are_read_only(self):
        serializer = OrderSerializer()

        self.assertEqual(
            set(serializer.fields.keys()),
            {
                "id",
                "items",
                "subtotal",
                "discount_amount",
                "total_price",
                "coupon_code",
                "status",
                "datetime_created",
            },
        )
        self.assertTrue(
            all(field.read_only for field in serializer.fields.values())
        )


class OrderCustomerSerializerTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="customerorder",
            email="customerorder@example.com",
            password="testpassword123",
            first_name="Ali",
            last_name="Ahmadi",
        )
        self.customer, _ = Customer.objects.get_or_create(
            user=self.user,
            defaults={"address": "Customer address"},
        )

    def test_order_customer_serializer(self):
        data = OrderCustomerSerializer(self.customer).data

        self.assertEqual(data["id"], self.customer.id)
        self.assertEqual(data["first_name"], "Ali")
        self.assertEqual(data["last_name"], "Ahmadi")
        self.assertEqual(data["email"], "customerorder@example.com")

    def test_customer_address_is_not_exposed(self):
        data = OrderCustomerSerializer(self.customer).data

        self.assertNotIn("address", data)


class OrderForAdminSerializerTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="adminorder",
            email="adminorder@example.com",
            password="testpassword123",
            first_name="Admin",
            last_name="User",
        )
        self.customer, _ = Customer.objects.get_or_create(
            user=self.user,
            defaults={"address": "Admin customer address"},
        )

        self.category = Category.objects.create(name="Admin Order Category")
        self.food = Food.objects.create(
            category=self.category,
            name="Admin Order Food",
            price=Decimal("50.00"),
            discount_percent=0,
        )

        self.order = Order.objects.create(
            customer=self.customer,
            subtotal=Decimal("100.00"),
            discount_amount=Decimal("0.00"),
            total_price=Decimal("100.00"),
        )

        OrderItem.objects.create(
            order=self.order,
            food=self.food,
            quantity=2,
            price=self.food.final_price,
        )

    def test_admin_order_serializer(self):
        data = OrderForAdminSerializer(self.order).data

        self.assertEqual(data["id"], self.order.id)
        self.assertEqual(data["customer"]["id"], self.customer.id)
        self.assertEqual(data["customer"]["first_name"], "Admin")
        self.assertEqual(data["customer"]["email"], "adminorder@example.com")
        self.assertEqual(len(data["items"]), 1)
        self.assertEqual(data["items"][0]["food"]["id"], self.food.id)

    def test_admin_order_serializer_without_coupon(self):
        data = OrderForAdminSerializer(self.order).data

        self.assertNotIn("coupon_code", data)

    def test_admin_order_serializer_fields_are_read_only(self):
        serializer = OrderForAdminSerializer()

        self.assertTrue(
            all(field.read_only for field in serializer.fields.values())
        )


class UpdateOrderSerializerTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="updateorder",
            email="updateorder@example.com",
            password="testpassword123",
        )
        self.customer, _ = Customer.objects.get_or_create(
            user=self.user,
            defaults={"address": "Update address"},
        )
        self.order = Order.objects.create(customer=self.customer)

    def test_update_order_status_with_valid_value(self):
        valid_status = self.order.status

        serializer = UpdateOrderSerializer(
            self.order,
            data={"status": valid_status},
            partial=True,
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_update_order_status_with_invalid_value(self):
        serializer = UpdateOrderSerializer(
            self.order,
            data={"status": "INVALID"},
            partial=True,
        )

        self.assertFalse(serializer.is_valid())

    def test_update_order_serializer_only_accepts_status(self):
        serializer = UpdateOrderSerializer()

        self.assertEqual(
            set(serializer.fields.keys()),
            {"status"},
        )


class OrderCreateSerializerTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="createorder",
            email="createorder@example.com",
            password="testpassword123",
        )
        self.customer, _ = Customer.objects.get_or_create(
            user=self.user,
            defaults={"address": "Create order address"},
        )

        self.category = Category.objects.create(name="Create Order Category")
        self.food = Food.objects.create(
            category=self.category,
            name="Create Order Food",
            price=Decimal("100.00"),
            discount_percent=20,
        )

        self.cart = Cart.objects.create(customer=self.customer)

        self.factory = APIRequestFactory()
        self.request = self.factory.post("/")
        self.request.user = self.user

    def get_serializer(self, cart_id=None):
        if cart_id is None:
            cart_id = self.cart.id

        return OrderCreateSerializer(
            data={"cart_id": cart_id},
            context={"request": self.request},
        )

    def add_cart_item(self, quantity=2):
        return CartItem.objects.create(
            cart=self.cart,
            food=self.food,
            quantity=quantity,
        )

    def create_coupon(
        self,
        code="TESTORDER10",
        discount=Decimal("10.00"),
        discount_type=Coupon.DISCOUNT_AMOUNT,
        active=True,
        start_date=None,
        expiration_date=None,
        minimum_purchase=Decimal("0.00"),
        max_usage=0,
    ):
        now = timezone.now()

        return Coupon.objects.create(
            code=code,
            discount=discount,
            discount_type=discount_type,
            active=active,
            start_date=start_date or now - timezone.timedelta(days=1),
            expiration_date=expiration_date or now + timezone.timedelta(days=10),
            minimum_purchase=minimum_purchase,
            max_usage=max_usage,
        )

    def test_valid_cart_id(self):
        serializer = self.get_serializer()

        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_invalid_cart_id(self):
        import uuid

        serializer = self.get_serializer(cart_id=uuid.uuid4())

        self.assertFalse(serializer.is_valid())
        self.assertIn("cart_id", serializer.errors)

    def test_another_users_cart_is_rejected(self):
        another_user = User.objects.create_user(
            username="anotherorderuser",
            email="anotherorder@example.com",
            password="testpassword123",
        )
        another_customer, _ = Customer.objects.get_or_create(
            user=another_user,
            defaults={"address": "Another address"},
        )
        another_cart = Cart.objects.create(customer=another_customer)

        serializer = self.get_serializer(cart_id=another_cart.id)

        self.assertFalse(serializer.is_valid())
        self.assertIn("cart_id", serializer.errors)

    def test_inactive_cart_is_rejected(self):
        self.cart.is_active = False
        self.cart.save(update_fields=["is_active"])

        serializer = self.get_serializer()

        self.assertFalse(serializer.is_valid())
        self.assertIn("cart_id", serializer.errors)

    def test_empty_cart_cannot_create_order(self):
        serializer = self.get_serializer()

        self.assertTrue(serializer.is_valid(), serializer.errors)

        with self.assertRaises(ValidationError):
            serializer.save()

        self.assertEqual(Order.objects.count(), 0)

    def test_unorderable_food_cannot_create_order(self):
        self.food.price = Decimal("0.00")
        self.food.save(update_fields=["price"])
        self.add_cart_item()

        serializer = self.get_serializer()
        self.assertTrue(serializer.is_valid(), serializer.errors)

        with self.assertRaises(ValidationError) as ctx:
            serializer.save()

        self.assertIn("قابل سفارش", str(ctx.exception.detail))
        self.assertEqual(Order.objects.count(), 0)
        self.cart.refresh_from_db()
        self.assertTrue(self.cart.is_active)

    def test_order_is_created_successfully(self):
        self.add_cart_item()

        serializer = self.get_serializer()
        self.assertTrue(serializer.is_valid(), serializer.errors)

        order = serializer.save()

        self.assertIsInstance(order, Order)
        self.assertEqual(order.customer, self.customer)
        self.assertEqual(Order.objects.count(), 1)

    def test_order_subtotal_uses_food_final_price(self):
        self.add_cart_item(quantity=2)

        serializer = self.get_serializer()
        self.assertTrue(serializer.is_valid(), serializer.errors)

        order = serializer.save()

        self.assertEqual(
            order.subtotal,
            self.food.final_price * 2,
        )

    def test_order_without_coupon(self):
        self.add_cart_item(quantity=2)

        serializer = self.get_serializer()
        self.assertTrue(serializer.is_valid(), serializer.errors)

        order = serializer.save()

        expected_subtotal = self.food.final_price * 2

        self.assertEqual(order.subtotal, expected_subtotal)
        self.assertEqual(order.discount_amount, Decimal("0.00"))
        self.assertEqual(order.total_price, expected_subtotal)
        self.assertIsNone(order.coupon)

    def test_order_items_are_created(self):
        self.add_cart_item(quantity=3)

        serializer = self.get_serializer()
        self.assertTrue(serializer.is_valid(), serializer.errors)

        order = serializer.save()

        self.assertEqual(order.items.count(), 1)

        order_item = order.items.first()

        self.assertEqual(order_item.food, self.food)
        self.assertEqual(order_item.quantity, 3)
        self.assertEqual(order_item.price, self.food.final_price)

    def test_order_item_price_is_snapshotted(self):
        self.add_cart_item()

        serializer = self.get_serializer()
        self.assertTrue(serializer.is_valid(), serializer.errors)

        order = serializer.save()
        order_item = order.items.get()

        old_price = order_item.price

        self.food.price = Decimal("200.00")
        self.food.save()

        order_item.refresh_from_db()

        self.assertEqual(order_item.price, old_price)

    def test_cart_is_deactivated_after_order_creation(self):
        self.add_cart_item()

        serializer = self.get_serializer()
        self.assertTrue(serializer.is_valid(), serializer.errors)

        serializer.save()

        self.cart.refresh_from_db()

        self.assertFalse(self.cart.is_active)

    def test_percentage_coupon_discount(self):
        coupon = self.create_coupon(
            discount=Decimal("10.00"),
            discount_type=Coupon.DISCOUNT_PERCENT,
        )
        self.add_cart_item(quantity=2)

        self.cart.coupon = coupon
        self.cart.save(update_fields=["coupon"])

        serializer = self.get_serializer()
        self.assertTrue(serializer.is_valid(), serializer.errors)

        order = serializer.save()

        self.assertEqual(order.subtotal, Decimal("160.00"))
        self.assertEqual(order.discount_amount, Decimal("16.00"))
        self.assertEqual(order.total_price, Decimal("144"))

    def test_fixed_coupon_discount(self):
        coupon = self.create_coupon(
            discount=Decimal("20.00"),
            discount_type=Coupon.DISCOUNT_AMOUNT,
        )
        self.add_cart_item(quantity=2)

        self.cart.coupon = coupon
        self.cart.save(update_fields=["coupon"])

        serializer = self.get_serializer()
        self.assertTrue(serializer.is_valid(), serializer.errors)

        order = serializer.save()

        self.assertEqual(order.discount_amount, Decimal("20.00"))
        self.assertEqual(order.total_price, Decimal("140"))

    def test_whole_toman_total_is_unchanged(self):
        self.add_cart_item(quantity=2)

        serializer = self.get_serializer()
        self.assertTrue(serializer.is_valid(), serializer.errors)

        order = serializer.save()

        self.assertEqual(order.total_price, Decimal("160"))
        self.assertEqual(order.total_price, order.total_price.to_integral_value())

    def test_fractional_total_below_half_rounds_down(self):
        food = Food.objects.create(
            category=self.category,
            name="Rounding Down Food",
            price=Decimal("101.00"),
            discount_percent=0,
        )
        CartItem.objects.create(cart=self.cart, food=food, quantity=1)
        coupon = self.create_coupon(
            code="ROUNDDOWNAMT",
            discount=Decimal("15.75"),
            discount_type=Coupon.DISCOUNT_AMOUNT,
        )
        self.cart.coupon = coupon
        self.cart.save(update_fields=["coupon"])

        serializer = self.get_serializer()
        self.assertTrue(serializer.is_valid(), serializer.errors)
        order = serializer.save()

        # 101.00 - 15.75 = 85.25 → 85
        self.assertEqual(order.subtotal, Decimal("101.00"))
        self.assertEqual(order.discount_amount, Decimal("15.75"))
        self.assertEqual(order.total_price, Decimal("85"))

    def test_fractional_total_half_rounds_up(self):
        food = Food.objects.create(
            category=self.category,
            name="Rounding Half Food",
            price=Decimal("100.00"),
            discount_percent=0,
        )
        CartItem.objects.create(cart=self.cart, food=food, quantity=1)
        coupon = self.create_coupon(
            code="ROUNDHALFAMT",
            discount=Decimal("14.50"),
            discount_type=Coupon.DISCOUNT_AMOUNT,
        )
        self.cart.coupon = coupon
        self.cart.save(update_fields=["coupon"])

        serializer = self.get_serializer()
        self.assertTrue(serializer.is_valid(), serializer.errors)
        order = serializer.save()

        # 100.00 - 14.50 = 85.50 → 86
        self.assertEqual(order.total_price, Decimal("86"))

    def test_fractional_total_above_half_rounds_up(self):
        food = Food.objects.create(
            category=self.category,
            name="Rounding Up Food",
            price=Decimal("101.00"),
            discount_percent=0,
        )
        CartItem.objects.create(cart=self.cart, food=food, quantity=1)
        coupon = self.create_coupon(
            code="ROUNDUP15",
            discount=Decimal("15.00"),
            discount_type=Coupon.DISCOUNT_PERCENT,
        )
        self.cart.coupon = coupon
        self.cart.save(update_fields=["coupon"])

        serializer = self.get_serializer()
        self.assertTrue(serializer.is_valid(), serializer.errors)
        order = serializer.save()

        # discount = 15.15, raw total = 85.85 → 86
        self.assertEqual(order.subtotal, Decimal("101.00"))
        self.assertEqual(order.discount_amount, Decimal("15.15"))
        self.assertEqual(order.total_price, Decimal("86"))
        self.assertEqual(
            order.total_price,
            order.total_price.to_integral_value(),
        )

    def test_percent_coupon_never_stores_fractional_order_total(self):
        food = Food.objects.create(
            category=self.category,
            name="Percent Fractional Food",
            price=Decimal("99.00"),
            discount_percent=0,
        )
        CartItem.objects.create(cart=self.cart, food=food, quantity=1)
        coupon = self.create_coupon(
            code="PCTFRAC33",
            discount=Decimal("33.00"),
            discount_type=Coupon.DISCOUNT_PERCENT,
        )
        self.cart.coupon = coupon
        self.cart.save(update_fields=["coupon"])

        serializer = self.get_serializer()
        self.assertTrue(serializer.is_valid(), serializer.errors)
        order = serializer.save()

        self.assertEqual(
            order.total_price,
            order.total_price.to_integral_value(),
        )
        # 99 - 32.67 = 66.33 → 66
        self.assertEqual(order.discount_amount, Decimal("32.67"))
        self.assertEqual(order.total_price, Decimal("66"))

    def test_fixed_coupon_discount_cannot_exceed_subtotal(self):
        coupon = self.create_coupon(
            discount=Decimal("500.00"),
            discount_type=Coupon.DISCOUNT_AMOUNT,
        )
        self.add_cart_item(quantity=1)

        self.cart.coupon = coupon
        self.cart.save(update_fields=["coupon"])

        serializer = self.get_serializer()
        self.assertTrue(serializer.is_valid(), serializer.errors)

        order = serializer.save()

        self.assertEqual(order.discount_amount, order.subtotal)
        self.assertEqual(order.total_price, Decimal("0.00"))
        self.assertEqual(order.status, Order.STATUS_ORDER_PAID)
        usage = CouponUsage.objects.get(order=order)
        self.assertEqual(usage.status, CouponUsage.Status.CONSUMED)

    def test_inactive_coupon_is_rejected(self):
        coupon = self.create_coupon(active=False)
        self.add_cart_item()

        self.cart.coupon = coupon
        self.cart.save(update_fields=["coupon"])

        serializer = self.get_serializer()
        self.assertTrue(serializer.is_valid(), serializer.errors)

        with self.assertRaises(ValidationError):
            serializer.save()

        self.assertEqual(Order.objects.count(), 0)

    def test_expired_coupon_is_rejected(self):
        coupon = self.create_coupon(
            expiration_date=timezone.now() - timezone.timedelta(days=1),
        )
        self.add_cart_item()

        self.cart.coupon = coupon
        self.cart.save(update_fields=["coupon"])

        serializer = self.get_serializer()
        self.assertTrue(serializer.is_valid(), serializer.errors)

        with self.assertRaises(ValidationError):
            serializer.save()

    def test_future_coupon_is_rejected(self):
        coupon = self.create_coupon(
            start_date=timezone.now() + timezone.timedelta(days=1),
        )
        self.add_cart_item()

        self.cart.coupon = coupon
        self.cart.save(update_fields=["coupon"])

        serializer = self.get_serializer()
        self.assertTrue(serializer.is_valid(), serializer.errors)

        with self.assertRaises(ValidationError):
            serializer.save()

    def test_minimum_purchase_requirement_is_checked(self):
        coupon = self.create_coupon(
            minimum_purchase=Decimal("1000.00"),
        )
        self.add_cart_item()

        self.cart.coupon = coupon
        self.cart.save(update_fields=["coupon"])

        serializer = self.get_serializer()
        self.assertTrue(serializer.is_valid(), serializer.errors)

        with self.assertRaises(ValidationError):
            serializer.save()

    def test_coupon_usage_is_linked_to_order(self):
        coupon = self.create_coupon()
        self.add_cart_item()

        self.cart.coupon = coupon
        self.cart.save(update_fields=["coupon"])

        serializer = self.get_serializer()
        self.assertTrue(serializer.is_valid(), serializer.errors)

        order = serializer.save()

        usage = CouponUsage.objects.get(
            coupon=coupon,
            customer=self.customer,
        )

        self.assertEqual(usage.order, order)
        self.assertEqual(usage.status, CouponUsage.Status.RESERVED)
        self.assertIsNone(usage.consumed_at)

    def test_previously_used_coupon_is_rejected(self):
        coupon = self.create_coupon()

        previous_order = Order.objects.create(
            customer=self.customer,
            coupon=coupon,
            status=Order.STATUS_ORDER_PAID,
        )

        CouponUsage.objects.create(
            coupon=coupon,
            customer=self.customer,
            order=previous_order,
            status=CouponUsage.Status.CONSUMED,
        )

        self.add_cart_item()

        self.cart.coupon = coupon
        self.cart.save(update_fields=["coupon"])

        serializer = self.get_serializer()
        self.assertTrue(serializer.is_valid(), serializer.errors)

        with self.assertRaises(ValidationError):
            serializer.save()

    def test_coupon_max_usage_limit_is_checked(self):
        coupon = self.create_coupon(max_usage=1)

        another_user = User.objects.create_user(
            username="maxusageuser",
            email="maxusage@example.com",
            password="testpassword123",
        )
        another_customer, _ = Customer.objects.get_or_create(
            user=another_user,
            defaults={"address": "Another address"},
        )

        previous_order = Order.objects.create(
            customer=another_customer,
        )

        CouponUsage.objects.create(
            coupon=coupon,
            customer=another_customer,
            order=previous_order,
            status=CouponUsage.Status.RESERVED,
        )

        self.add_cart_item()

        self.cart.coupon = coupon
        self.cart.save(update_fields=["coupon"])

        serializer = self.get_serializer()
        self.assertTrue(serializer.is_valid(), serializer.errors)

        with self.assertRaises(ValidationError):
            serializer.save()

# --- Food & Category serializer tests (Phase 1) ---

class CategorySerializerTest(TestCase):

    def setUp(self):
        self.category = Category.objects.create(
            name="Test Category",
            description="Category description",
            featured=True,
        )

    def test_category_serializer_contains_expected_fields(self):
        serializer = CategorySerializer(self.category)

        self.assertEqual(serializer.data["name"], "Test Category")
        self.assertEqual(serializer.data["slug"], "test-category")
        self.assertEqual(serializer.data["description"], "Category description")
        self.assertTrue(serializer.data["featured"])

    def test_slug_is_read_only(self):
        original_slug = self.category.slug

        serializer = CategorySerializer(
            self.category,
            data={"slug": "changed-slug"},
            partial=True,
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        self.category.refresh_from_db()

        self.assertEqual(self.category.slug, original_slug)

    def test_category_serializer_accepts_valid_writable_fields(self):
        serializer = CategorySerializer(
            data={
                "name": "New Category",
                "description": "New description",
                "featured": False,
            }
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

        category = serializer.save()

        self.assertEqual(category.name, "New Category")
        self.assertEqual(category.slug, "new-category")


class FoodWriteSerializerTest(TestCase):

    def setUp(self):
        self.category = Category.objects.create(
            name="Food Category"
        )

    def test_valid_food_is_created(self):
        serializer = FoodWriteSerializer(
            data={
                "category": self.category.id,
                "name": "Margherita Pizza",
                "description": "Classic pizza",
                "price": "100.00",
            }
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

        food = serializer.save()

        self.assertEqual(food.name, "Margherita Pizza")
        self.assertEqual(food.price, Decimal("100.00"))
        self.assertEqual(food.final_price, Decimal("100.00"))
        self.assertEqual(food.slug, "margherita-pizza")

    def test_food_requires_category(self):
        serializer = FoodWriteSerializer(
            data={
                "name": "Margherita Pizza",
                "description": "Classic pizza",
                "price": "100.00",
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("category", serializer.errors)

    def test_food_requires_name(self):
        serializer = FoodWriteSerializer(
            data={
                "category": self.category.id,
                "description": "Classic pizza",
                "price": "100.00",
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("name", serializer.errors)

    def test_food_requires_description(self):
        serializer = FoodWriteSerializer(
            data={
                "category": self.category.id,
                "name": "Margherita Pizza",
                "price": "100.00",
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("description", serializer.errors)

    def test_food_requires_price(self):
        serializer = FoodWriteSerializer(
            data={
                "category": self.category.id,
                "name": "Margherita Pizza",
                "description": "Classic pizza",
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("price", serializer.errors)

    def test_food_price_cannot_be_below_minimum_value(self):
        serializer = FoodWriteSerializer(
            data={
                "category": self.category.id,
                "name": "Margherita Pizza",
                "description": "Classic pizza",
                "price": "0.00",
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("price", serializer.errors)

    def test_food_price_with_discount_is_reflected_after_model_update(self):
        serializer = FoodWriteSerializer(
            data={
                "category": self.category.id,
                "name": "Pepperoni Pizza",
                "description": "Pepperoni pizza",
                "price": "100.00",
            }
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

        food = serializer.save()
        food.discount_percent = Decimal("10.00")
        food.save(update_fields=["discount_percent"])
        food.refresh_from_db()

        self.assertEqual(food.final_price, Decimal("90.00"))


class FoodListSerializerTest(TestCase):

    def setUp(self):
        self.category = Category.objects.create(name="Food Category")
        self.food = Food.objects.create(
            category=self.category,
            name="Margherita Pizza",
            description="A" * 150,
            price=Decimal("100.00"),
            discount_percent=Decimal("20.00"),
        )

    def test_food_list_contains_expected_fields(self):
        serializer = FoodListSerializer(self.food)

        self.assertEqual(serializer.data["id"], self.food.id)
        self.assertEqual(serializer.data["name"], self.food.name)
        self.assertEqual(serializer.data["category_name"], "Food Category")
        self.assertEqual(
            Decimal(str(serializer.data["price"])),
            Decimal("100.00")
        )
        self.assertEqual(
            Decimal(str(serializer.data["final_price"])),
            Decimal("80.00")
        )

    def test_long_description_is_truncated(self):
        serializer = FoodListSerializer(self.food)

        self.assertLessEqual(len(serializer.data["description"]), 100)


class FoodDetailSerializerTest(TestCase):

    def setUp(self):
        self.category = Category.objects.create(name="Food Category")
        self.related_food = Food.objects.create(
            category=self.category,
            name="Pepperoni Pizza",
            description="Pepperoni pizza",
            price=Decimal("120.00"),
        )
        self.food = Food.objects.create(
            category=self.category,
            name="Margherita Pizza",
            description="Classic pizza",
            price=Decimal("100.00"),
        )
        self.food.related_foods.add(self.related_food)

    def test_food_detail_contains_nested_category_and_related_foods(self):
        serializer = FoodDetailSerializer(self.food)

        self.assertEqual(serializer.data["id"], self.food.id)
        self.assertEqual(serializer.data["category"]["name"], "Food Category")
        self.assertEqual(len(serializer.data["related_foods"]), 1)
        self.assertIn("datetime_created", serializer.data)


class CouponSerializerTest(TestCase):

    def setUp(self):
        self.coupon = Coupon.objects.create(
            code="EXISTING2026",
            discount=Decimal("20.00"),
            discount_type=Coupon.DISCOUNT_PERCENT,
            expiration_date=timezone.now() + timezone.timedelta(days=7),
            minimum_purchase=Decimal("100.00"),
            max_usage=5,
            active=True,
        )

    def test_coupon_serializer_excludes_start_date(self):
        serializer = CouponSerializer(self.coupon)

        self.assertNotIn("start_date", serializer.data)

    def test_coupon_serializer_contains_expected_fields(self):
        serializer = CouponSerializer(self.coupon)

        self.assertEqual(
            set(serializer.data.keys()),
            {
                "id",
                "code",
                "discount",
                "discount_type",
                "expiration_date",
                "minimum_purchase",
                "active",
                "max_usage",
            },
        )

    def test_coupon_code_is_read_only(self):
        serializer = CouponSerializer(
            self.coupon,
            data={"code": "CHANGEDCODE"},
            partial=True,
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        self.coupon.refresh_from_db()

        self.assertEqual(self.coupon.code, "EXISTING2026")

    def test_coupon_serializer_valid_create_generates_code(self):
        serializer = CouponSerializer(
            data={
                "code": "IGNORED",
                "discount": "10.00",
                "discount_type": "percent",
                "expiration_date": timezone.now() + timezone.timedelta(days=7),
                "minimum_purchase": "50.00",
                "max_usage": 0,
                "active": True,
            }
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

        coupon = serializer.save()

        self.assertEqual(coupon.discount, Decimal("10.00"))
        self.assertEqual(coupon.discount_type, "percent")
        self.assertEqual(coupon.max_usage, 0)
        self.assertEqual(len(coupon.code), 10)
        self.assertNotEqual(coupon.code, "IGNORED")

    def test_coupon_serializer_requires_discount(self):
        serializer = CouponSerializer(
            data={
                "discount_type": "percent",
                "expiration_date": timezone.now() + timezone.timedelta(days=7),
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("discount", serializer.errors)

    def test_coupon_serializer_requires_discount_type(self):
        serializer = CouponSerializer(
            data={
                "discount": "10.00",
                "expiration_date": timezone.now() + timezone.timedelta(days=7),
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("discount_type", serializer.errors)

    def test_coupon_serializer_requires_expiration_date(self):
        serializer = CouponSerializer(
            data={
                "discount": "10.00",
                "discount_type": "percent",
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("expiration_date", serializer.errors)

    def test_coupon_serializer_rejects_percent_over_100(self):
        serializer = CouponSerializer(
            data={
                "discount": "150.00",
                "discount_type": "percent",
                "expiration_date": timezone.now() + timezone.timedelta(days=7),
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("discount", serializer.errors)

    def test_coupon_serializer_rejects_negative_discount(self):
        serializer = CouponSerializer(
            data={
                "discount": "-5.00",
                "discount_type": "amount",
                "expiration_date": timezone.now() + timezone.timedelta(days=7),
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("discount", serializer.errors)

class CommentSerializerTest(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="commentserializeruser",
            email="commentserializeruser@example.com",
            password="testpassword123",
        )

        self.category = Category.objects.create(
            name="Serializer Comment Category",
        )
        self.food = Food.objects.create(
            category=self.category,
            name="Serializer Comment Food",
            description="Food description",
            price=Decimal("100.00"),
        )
        self.other_food = Food.objects.create(
            category=self.category,
            name="Other Serializer Food",
            description="Other food",
            price=Decimal("80.00"),
        )

        self.factory = APIRequestFactory()
        self.request = self.factory.post(
            f"/foods/{self.food.id}/comments/",
            format="json",
        )
        self.request.user = self.user

    def test_comment_serializer_contains_expected_fields(self):
        parent = Comment.objects.create(
            food=self.food,
            user=self.user,
            name=self.user.username,
            body="Parent",
            status=Comment.COMMENT_STATUS_APPROVED,
        )
        serializer = CommentSerializer(parent)

        self.assertEqual(
            set(serializer.data.keys()),
            {
                "id",
                "food",
                "user",
                "name",
                "body",
                "status",
                "to",
                "datetime_created",
                "replies",
            },
        )

    def test_comment_serializer_creates_root_comment_with_context(self):
        serializer = CommentSerializer(
            data={"body": "Great pizza"},
            context={
                "request": self.request,
                "food_pk": self.food.id,
            },
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

        comment = serializer.save()

        self.assertEqual(comment.food, self.food)
        self.assertEqual(comment.user, self.user)
        self.assertEqual(comment.name, self.user.username)
        self.assertEqual(comment.body, "Great pizza")
        self.assertEqual(comment.status, Comment.COMMENT_STATUS_WAITING)

    def test_comment_serializer_requires_body(self):
        serializer = CommentSerializer(
            data={"name": "Ignored Name"},
            context={
                "request": self.request,
                "food_pk": self.food.id,
            },
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("body", serializer.errors)

    def test_comment_serializer_creates_reply_to_same_food(self):
        parent = Comment.objects.create(
            food=self.food,
            user=self.user,
            name=self.user.username,
            body="Parent comment",
            status=Comment.COMMENT_STATUS_APPROVED,
        )

        serializer = CommentSerializer(
            data={
                "body": "Reply body",
                "to": parent.id,
            },
            context={
                "request": self.request,
                "food_pk": self.food.id,
            },
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

        reply = serializer.save()

        self.assertEqual(reply.food, self.food)
        self.assertEqual(reply.to, parent)
        self.assertEqual(reply.status, Comment.COMMENT_STATUS_WAITING)

    def test_comment_serializer_rejects_reply_to_other_food(self):
        parent = Comment.objects.create(
            food=self.other_food,
            user=self.user,
            name=self.user.username,
            body="Parent on another food",
            status=Comment.COMMENT_STATUS_APPROVED,
        )

        serializer = CommentSerializer(
            data={
                "body": "Invalid reply",
                "to": parent.id,
            },
            context={
                "request": self.request,
                "food_pk": self.food.id,
            },
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

        with self.assertRaises(ValidationError):
            serializer.save()

    def test_comment_serializer_body_and_to_are_writable(self):
        serializer = CommentSerializer()

        self.assertTrue(serializer.fields["body"].read_only is False)
        self.assertTrue(serializer.fields["to"].read_only is False)

        self.assertTrue(serializer.fields["name"].read_only is True)
        self.assertTrue(serializer.fields["status"].read_only is True)
        self.assertTrue(serializer.fields["user"].read_only is True)
        self.assertTrue(serializer.fields["food"].read_only is True)


class RecursiveCommentSerializerTest(TestCase):

    def test_recursive_serializer_returns_nested_replies(self):
        parent = Comment(
            name="Parent",
            body="Parent body",
        )
        child = Comment(
            name="Child",
            body="Child body",
        )
        parent._comment_replies = [child]

        serializer = RecursiveCommentSerializer(parent)

        self.assertEqual(serializer.data["name"], "Parent")
        self.assertEqual(serializer.data["replies"][0]["name"], "Child")
        self.assertEqual(serializer.data["replies"][0]["replies"], [])
        self.assertIn("user", serializer.data)
        self.assertIn("user", serializer.data["replies"][0])
