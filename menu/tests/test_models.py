from decimal import Decimal
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.contrib.auth import get_user_model

from menu.models import (
    Cart,
    CartItem,
    Category,
    Customer,
    Food,
    Coupon,
    CouponUsage,
    Comment,
    Order,
    OrderItem,
)


class CategoryModelTest(TestCase):

    def test_category_creation(self):
        category = Category.objects.create(
            name="Pizza",
            description="Different types of pizza"
        )

        self.assertEqual(category.name, "Pizza")
        self.assertEqual(category.description, "Different types of pizza")
        self.assertEqual(category.slug, "pizza")
        self.assertFalse(category.featured)

    def test_category_slug_is_generated_from_name(self):
        category = Category.objects.create(
            name="Fast Food"
        )

        self.assertEqual(category.slug, "fast-food")

    def test_persian_name_generates_persian_slug(self):
        category = Category.objects.create(
            name="پاستا"
        )

        self.assertEqual(category.slug, "پاستا")
        self.assertNotEqual(category.slug, "")

    def test_english_name_generates_english_slug(self):
        category = Category.objects.create(
            name="Italian Pizza"
        )

        self.assertEqual(category.slug, "italian-pizza")

    def test_empty_slug_is_generated_from_name(self):
        category = Category.objects.create(
            name="خورشت‌ها",
            slug="",
        )

        self.assertEqual(category.slug, "خورشتها")
        self.assertTrue(category.slug)

    def test_custom_slug_is_preserved(self):
        category = Category.objects.create(
            name="کباب‌ها",
            slug="kebab-special",
        )

        self.assertEqual(category.slug, "kebab-special")

        category.name = "کباب مخصوص"
        category.save()
        category.refresh_from_db()

        self.assertEqual(category.slug, "kebab-special")

    def test_unslugifiable_name_still_gets_non_empty_slug(self):
        category = Category.objects.create(name="!!!")

        self.assertEqual(category.slug, "category")
        self.assertTrue(category.slug)

    def test_duplicate_generated_slug_gets_unique_suffix(self):
        first = Category.objects.create(name="برگر")
        second = Category.objects.create(name="برگر ")

        self.assertEqual(first.slug, "برگر")
        self.assertEqual(second.slug, "برگر-2")

    def test_category_str(self):
        category = Category.objects.create(
            name="Pizza"
        )

        self.assertEqual(str(category), "Pizza")


class FoodModelTest(TestCase):

    def setUp(self):
        self.category = Category.objects.create(
            name="Pizza"
        )

    def test_food_creation_without_discount(self):
        food = Food.objects.create(
            category=self.category,
            name="Margherita Pizza",
            description="Classic pizza",
            price=Decimal("100.00"),
        )

        self.assertEqual(food.price, Decimal("100.00"))
        self.assertEqual(food.discount_percent, Decimal("0"))
        self.assertEqual(food.final_price, Decimal("100.00"))

    def test_food_final_price_with_discount(self):
        food = Food.objects.create(
            category=self.category,
            name="Pepperoni Pizza",
            description="Pizza with pepperoni",
            price=Decimal("100.00"),
            discount_percent=Decimal("20.00"),
        )

        self.assertEqual(food.final_price, Decimal("80.00"))

    def test_food_final_price_with_decimal_discount(self):
        food = Food.objects.create(
            category=self.category,
            name="Special Pizza",
            description="Special pizza",
            price=Decimal("99.99"),
            discount_percent=Decimal("15.00"),
        )

        self.assertEqual(food.final_price, Decimal("84.99"))

    def test_food_str(self):
        food = Food.objects.create(
            category=self.category,
            name="Margherita Pizza",
            description="Classic pizza",
            price=Decimal("100.00"),
        )

        self.assertEqual(str(food), "Margherita Pizza")

    def test_final_price_updates_when_price_changes(self):
        food = Food.objects.create(
            category=self.category,
            name="Pizza",
            description="Test pizza",
            price=Decimal("100.00"),
            discount_percent=Decimal("20.00"),
        )

        self.assertEqual(food.final_price, Decimal("80.00"))

        food.price = Decimal("200.00")
        food.save(update_fields=["price"])

        food.refresh_from_db()

        self.assertEqual(food.price, Decimal("200.00"))
        self.assertEqual(food.final_price, Decimal("160.00"))


    def test_final_price_updates_when_discount_changes(self):
        food = Food.objects.create(
            category=self.category,
            name="Pizza",
            description="Test pizza",
            price=Decimal("100.00"),
            discount_percent=Decimal("20.00"),
        )

        self.assertEqual(food.final_price, Decimal("80.00"))

        food.discount_percent = Decimal("30.00")
        food.save(update_fields=["discount_percent"])

        food.refresh_from_db()

        self.assertEqual(food.discount_percent, Decimal("30.00"))
        self.assertEqual(food.final_price, Decimal("70.00"))

    def test_food_price_cannot_be_zero(self):
        food = Food(
            category=self.category,
            name="Invalid Pizza",
            description="Test pizza",
            price=Decimal("0.00"),
        )

        with self.assertRaises(ValidationError):
            food.full_clean()

    def test_food_discount_percent_cannot_exceed_100(self):
        food = Food(
            category=self.category,
            name="Invalid Pizza",
            description="Test pizza",
            price=Decimal("100.00"),
            discount_percent=Decimal("101.00"),
        )

        with self.assertRaises(ValidationError):
            food.full_clean()



class CouponModelTest(TestCase):

    def test_coupon_generates_code_automatically(self):
        coupon = Coupon.objects.create(
            discount=Decimal("20.00"),
            discount_type=Coupon.DISCOUNT_PERCENT,
            expiration_date=timezone.now() + timezone.timedelta(days=7),
        )

        self.assertIsNotNone(coupon.code)
        self.assertEqual(len(coupon.code), 10)

    def test_coupon_generated_code_is_unique(self):
        coupon1 = Coupon.objects.create(
            discount=Decimal("20.00"),
            discount_type=Coupon.DISCOUNT_PERCENT,
            expiration_date=timezone.now() + timezone.timedelta(days=7),
        )

        coupon2 = Coupon.objects.create(
            discount=Decimal("30.00"),
            discount_type=Coupon.DISCOUNT_PERCENT,
            expiration_date=timezone.now() + timezone.timedelta(days=7),
        )

        self.assertNotEqual(coupon1.code, coupon2.code)

    def test_coupon_keeps_provided_code(self):
        coupon = Coupon.objects.create(
            code="SUMMER2026",
            discount=Decimal("20.00"),
            discount_type=Coupon.DISCOUNT_PERCENT,
            expiration_date=timezone.now() + timezone.timedelta(days=7),
        )

        self.assertEqual(coupon.code, "SUMMER2026")

    def test_coupon_str(self):
        coupon = Coupon.objects.create(
            code="SUMMER2026",
            discount=Decimal("20.00"),
            discount_type=Coupon.DISCOUNT_PERCENT,
            expiration_date=timezone.now() + timezone.timedelta(days=7),
        )

        self.assertEqual(
            str(coupon),
            "Coupon SUMMER2026: 20.00 percent"
        )

class CustomerModelTest(TestCase):

    def setUp(self):
        from django.contrib.auth import get_user_model

        User = get_user_model()

        self.user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="testpassword123",
        )

    def test_customer_creation(self):
        customer = Customer.objects.create(
            user=self.user,
            address="Tehran, Iran",
        )

        self.assertEqual(customer.user, self.user)
        self.assertEqual(customer.address, "Tehran, Iran")
        self.assertIsNone(customer.coordinates)

    def test_customer_str(self):
        customer = Customer.objects.create(
            user=self.user,
            address="Tehran, Iran",
        )

        self.assertEqual(
            str(customer),
            "testuser - Tehran, Iran"
        )


class CommentModelTest(TestCase):

    def setUp(self):
        from django.contrib.auth import get_user_model

        User = get_user_model()

        self.user = User.objects.create_user(
            username="commentuser",
            email="comment@example.com",
            password="testpassword123",
        )

        self.category = Category.objects.create(
            name="Pizza"
        )

        self.food = Food.objects.create(
            category=self.category,
            name="Margherita Pizza",
            description="Classic pizza",
            price=Decimal("100.00"),
        )

    def test_comment_creation(self):
        comment = Comment.objects.create(
            food=self.food,
            user=self.user,
            name="Great Pizza",
            body="This pizza was delicious.",
        )

        self.assertEqual(comment.food, self.food)
        self.assertEqual(comment.user, self.user)
        self.assertEqual(comment.body, "This pizza was delicious.")
        self.assertEqual(
            comment.status,
            Comment.COMMENT_STATUS_WAITING
        )

    def test_comment_default_status_is_waiting(self):
        comment = Comment.objects.create(
            food=self.food,
            name="Test Comment",
            body="Test body",
        )

        self.assertEqual(
            comment.status,
            Comment.COMMENT_STATUS_WAITING
        )

    def test_comment_can_have_reply(self):
        parent_comment = Comment.objects.create(
            food=self.food,
            user=self.user,
            name="Parent",
            body="Parent comment",
        )

        reply = Comment.objects.create(
            food=self.food,
            user=self.user,
            name="Reply",
            body="Reply to parent",
            to=parent_comment,
        )

        self.assertEqual(reply.to, parent_comment)
        self.assertIn(reply, parent_comment.replies.all())

    def test_comment_str(self):
        comment = Comment.objects.create(
            food=self.food,
            user=self.user,
            name="Great Pizza",
            body="Very good!",
        )

        self.assertEqual(str(comment), "Great Pizza")


class OrderModelTest(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model

        User = get_user_model()

        self.user = User.objects.create_user(
            username="orderuser",
            email="order@example.com",
            password="testpassword123",
        )

        self.customer = Customer.objects.create(
            user=self.user,
            address="Tehran, Iran",
        )

        self.category = Category.objects.create(
            name="Pizza"
        )

        self.food = Food.objects.create(
            category=self.category,
            name="Margherita Pizza",
            description="Classic pizza",
            price=Decimal("100.00"),
        )

        self.coupon = Coupon.objects.create(
            code="ORDER2026",
            discount=Decimal("20.00"),
            discount_type=Coupon.DISCOUNT_PERCENT,
            expiration_date=timezone.now() + timezone.timedelta(days=7),
        )

    def test_order_creation(self):
        order = Order.objects.create(
            customer=self.customer,
            subtotal=Decimal("200.00"),
            discount_amount=Decimal("20.00"),
            total_price=Decimal("180.00"),
        )

        self.assertEqual(order.customer, self.customer)
        self.assertEqual(order.subtotal, Decimal("200.00"))
        self.assertEqual(order.discount_amount, Decimal("20.00"))
        self.assertEqual(order.total_price, Decimal("180.00"))
        self.assertEqual(order.status, Order.STATUS_ORDER_UNPAID)
        self.assertIsNone(order.coupon)

    def test_order_default_status_is_unpaid(self):
        order = Order.objects.create(
            customer=self.customer,
        )

        self.assertEqual(
            order.status,
            Order.STATUS_ORDER_UNPAID
        )

    def test_order_can_have_coupon(self):
        order = Order.objects.create(
            customer=self.customer,
            subtotal=Decimal("200.00"),
            discount_amount=Decimal("20.00"),
            total_price=Decimal("180.00"),
            coupon=self.coupon,
        )

        self.assertEqual(order.coupon, self.coupon)

    def test_customer_can_have_multiple_orders(self):
        order1 = Order.objects.create(
            customer=self.customer,
            total_price=Decimal("100.00"),
        )

        order2 = Order.objects.create(
            customer=self.customer,
            total_price=Decimal("200.00"),
        )

        self.assertEqual(self.customer.orders.count(), 2)
        self.assertIn(order1, self.customer.orders.all())
        self.assertIn(order2, self.customer.orders.all())

    def test_customer_cannot_be_deleted_if_has_order(self):
        Order.objects.create(
            customer=self.customer,
            total_price=Decimal("100.00"),
        )

        with self.assertRaises(ProtectedError):
            self.customer.delete()


    def test_coupon_is_set_to_null_when_coupon_is_deleted(self):
        order = Order.objects.create(
            customer=self.customer,
            coupon=self.coupon,
            total_price=Decimal("80.00"),
        )

        self.coupon.delete()

        order.refresh_from_db()

        self.assertIsNone(order.coupon)




class OrderItemModelTest(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model

        User = get_user_model()

        self.user = User.objects.create_user(
            username="orderitemuser",
            email="orderitem@example.com",
            password="testpassword123",
        )

        self.customer = Customer.objects.create(
            user=self.user,
            address="Tehran, Iran",
        )

        self.category = Category.objects.create(
            name="Pizza"
        )

        self.food = Food.objects.create(
            category=self.category,
            name="Margherita Pizza",
            description="Classic pizza",
            price=Decimal("100.00"),
        )

        self.food2 = Food.objects.create(
            category=self.category,
            name="Pepperoni Pizza",
            description="Pepperoni pizza",
            price=Decimal("150.00"),
        )

        self.order = Order.objects.create(
            customer=self.customer,
            subtotal=Decimal("250.00"),
            total_price=Decimal("250.00"),
        )

    def test_order_item_creation(self):
        item = OrderItem.objects.create(
            order=self.order,
            food=self.food,
            quantity=2,
            price=Decimal("100.00"),
        )

        self.assertEqual(item.order, self.order)
        self.assertEqual(item.food, self.food)
        self.assertEqual(item.quantity, 2)
        self.assertEqual(item.price, Decimal("100.00"))

    def test_order_item_str(self):
        item = OrderItem.objects.create(
            order=self.order,
            food=self.food,
            quantity=2,
            price=Decimal("100.00"),
        )

        self.assertEqual(
            str(item),
            "Margherita Pizza x 2"
        )

    def test_order_can_have_multiple_different_foods(self):
        item1 = OrderItem.objects.create(
            order=self.order,
            food=self.food,
            quantity=1,
            price=Decimal("100.00"),
        )

        item2 = OrderItem.objects.create(
            order=self.order,
            food=self.food2,
            quantity=2,
            price=Decimal("150.00"),
        )

        self.assertEqual(self.order.items.count(), 2)
        self.assertIn(item1, self.order.items.all())
        self.assertIn(item2, self.order.items.all())

    def test_same_food_cannot_be_added_twice_to_order(self):
        OrderItem.objects.create(
            order=self.order,
            food=self.food,
            quantity=1,
            price=Decimal("100.00"),
        )

        with self.assertRaises(IntegrityError):
            OrderItem.objects.create(
                order=self.order,
                food=self.food,
                quantity=2,
                price=Decimal("100.00"),
            )

    def test_order_item_quantity_cannot_be_zero(self):
        item = OrderItem(
            order=self.order,
            food=self.food,
            quantity=0,
            price=Decimal("100.00"),
        )

        with self.assertRaises(ValidationError):
            item.full_clean()



    def test_order_items_are_deleted_when_order_is_deleted(self):
        item = OrderItem.objects.create(
            order=self.order,
            food=self.food,
            quantity=2,
            price=Decimal("100.00"),
        )

        self.order.delete()

        self.assertFalse(
            OrderItem.objects.filter(pk=item.pk).exists()
        )

    def test_food_cannot_be_deleted_if_used_in_order_item(self):
        OrderItem.objects.create(
            order=self.order,
            food=self.food,
            quantity=1,
            price=Decimal("100.00"),
        )

        with self.assertRaises(ProtectedError):
            self.food.delete()


class CartModelTest(TestCase):

    def test_guest_cart_gets_guest_token(self):
        cart = Cart.objects.create()

        self.assertIsNone(cart.customer)
        self.assertIsNotNone(cart.guest_token)
        self.assertEqual(len(cart.guest_token), 43)

    def test_guest_cart_tokens_are_unique(self):
        cart1 = Cart.objects.create()
        cart2 = Cart.objects.create()

        self.assertNotEqual(
            cart1.guest_token,
            cart2.guest_token
        )

    def test_authenticated_cart_does_not_get_guest_token(self):

        User = get_user_model()

        user = User.objects.create_user(
            username="cartuser",
            email="cart@example.com",
            password="testpassword123",
        )

        customer = Customer.objects.create(
            user=user,
            address="Tehran, Iran",
        )

        cart = Cart.objects.create(
            customer=customer
        )

        self.assertIsNotNone(cart.customer)
        self.assertIsNone(cart.guest_token)


class CartItemModelTest(TestCase):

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

    def test_cart_item_creation(self):
        item = CartItem.objects.create(
            cart=self.cart,
            food=self.food,
            quantity=2,
        )

        self.assertEqual(item.cart, self.cart)
        self.assertEqual(item.food, self.food)
        self.assertEqual(item.quantity, 2)

    def test_same_food_cannot_be_added_twice_to_cart(self):
        CartItem.objects.create(
            cart=self.cart,
            food=self.food,
            quantity=1,
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                CartItem.objects.create(
                    cart=self.cart,
                    food=self.food,
                    quantity=2,
                )

    def test_cart_item_quantity_cannot_be_zero(self):
        item = CartItem(
            cart=self.cart,
            food=self.food,
            quantity=0,
        )

        with self.assertRaises(ValidationError):
            item.full_clean()

    def test_cart_items_are_deleted_when_cart_is_deleted(self):
        item = CartItem.objects.create(
            cart=self.cart,
            food=self.food,
            quantity=2,
        )

        self.cart.delete()

        self.assertFalse(
            CartItem.objects.filter(pk=item.pk).exists()
        )

    def test_food_cannot_be_deleted_if_used_in_cart_item(self):
        CartItem.objects.create(
            cart=self.cart,
            food=self.food,
            quantity=1,
        )

        with self.assertRaises(ProtectedError):
            self.food.delete()


class CouponUsageModelTest(TestCase):

    def setUp(self):
        User = get_user_model()

        self.user = User.objects.create_user(
            username="usageuser",
            email="usage@example.com",
            password="testpassword123",
        )
        self.customer = Customer.objects.create(
            user=self.user,
            address="Tehran, Iran",
        )
        self.coupon = Coupon.objects.create(
            code="USAGE2026",
            discount=Decimal("20.00"),
            discount_type=Coupon.DISCOUNT_PERCENT,
            expiration_date=timezone.now() + timezone.timedelta(days=7),
        )

    def test_coupon_usage_creation(self):
        usage = CouponUsage.objects.create(
            coupon=self.coupon,
            customer=self.customer,
        )

        self.assertEqual(usage.coupon, self.coupon)
        self.assertEqual(usage.customer, self.customer)
        self.assertIsNone(usage.order)
        self.assertIsNotNone(usage.used_at)
        self.assertEqual(usage.status, CouponUsage.Status.RESERVED)
        self.assertIsNone(usage.consumed_at)

    def test_same_customer_cannot_use_same_coupon_twice(self):
        CouponUsage.objects.create(
            coupon=self.coupon,
            customer=self.customer,
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                CouponUsage.objects.create(
                    coupon=self.coupon,
                    customer=self.customer,
                )

    def test_reserved_coupon_usage_is_released_when_order_is_deleted(self):
        order = Order.objects.create(
            customer=self.customer,
            subtotal=Decimal("100.00"),
            total_price=Decimal("100.00"),
        )
        usage = CouponUsage.objects.create(
            coupon=self.coupon,
            customer=self.customer,
            order=order,
            status=CouponUsage.Status.RESERVED,
        )

        self.assertEqual(usage.order, order)

        order.delete()

        self.assertFalse(
            CouponUsage.objects.filter(pk=usage.pk).exists()
        )

    def test_consumed_coupon_usage_survives_order_delete_with_null_order(self):
        order = Order.objects.create(
            customer=self.customer,
            subtotal=Decimal("100.00"),
            total_price=Decimal("100.00"),
            status=Order.STATUS_ORDER_PAID,
        )
        usage = CouponUsage.objects.create(
            coupon=self.coupon,
            customer=self.customer,
            order=order,
            status=CouponUsage.Status.CONSUMED,
        )

        order.delete()
        usage.refresh_from_db()

        self.assertTrue(
            CouponUsage.objects.filter(pk=usage.pk).exists()
        )
        self.assertIsNone(usage.order)
        self.assertEqual(usage.status, CouponUsage.Status.CONSUMED)

    def test_coupon_usage_is_deleted_when_coupon_is_deleted(self):
        usage = CouponUsage.objects.create(
            coupon=self.coupon,
            customer=self.customer,
        )

        self.coupon.delete()

        self.assertFalse(
            CouponUsage.objects.filter(pk=usage.pk).exists()
        )

    def test_coupon_usage_is_deleted_when_customer_is_deleted(self):
        usage = CouponUsage.objects.create(
            coupon=self.coupon,
            customer=self.customer,
        )

        self.customer.delete()

        self.assertFalse(
            CouponUsage.objects.filter(pk=usage.pk).exists()
        )


class CommentUserDeletionModelTest(TestCase):

    def setUp(self):
        from django.contrib.auth import get_user_model

        User = get_user_model()

        self.user = User.objects.create_user(
            username="commentdeletionuser",
            email="commentdeletion@example.com",
            password="testpassword123",
        )

        self.category = Category.objects.create(name="Comment Deletion Category")
        self.food = Food.objects.create(
            category=self.category,
            name="Comment Deletion Food",
            description="Food description",
            price=Decimal("100.00"),
        )

    def test_comment_user_is_set_to_null_when_user_is_deleted(self):
        comment = Comment.objects.create(
            food=self.food,
            user=self.user,
            name=self.user.username,
            body="User deletion test",
        )

        self.user.delete()
        comment.refresh_from_db()

        self.assertIsNone(comment.user)
        self.assertTrue(Comment.objects.filter(pk=comment.pk).exists())
