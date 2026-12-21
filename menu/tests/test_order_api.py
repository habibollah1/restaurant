from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from rest_framework.test import APIClient

from menu.models import (
    Category,
    Coupon,
    CouponUsage,
    Food,
    Customer,
    Cart,
    Order,
    OrderItem,
)


class OrderAPITest(TestCase):

    def setUp(self):
        self.client = APIClient()

        User = get_user_model()

        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='TestPass123!'
        )

        self.customer = Customer.objects.create(
            user=self.user,
            address='Test Address'
        )

        self.category = Category.objects.create(
            name='Pizza',
            description='Pizza category'
        )

        self.food = Food.objects.create(
            category=self.category,
            name='Margherita Pizza',
            description='Classic pizza',
            price='100.00'
        )

    def test_authenticated_user_can_create_order_from_cart(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        self.assertEqual(response.status_code, 200)

        cart_id = response.data['id']

        response = self.client.post(
            f'/carts/{cart_id}/items/',
            {
                'food': self.food.id,
                'quantity': 2,
            },
            format='json'
        )

        self.assertEqual(response.status_code, 201)

        response = self.client.post(
            '/orders/',
            {
                'cart_id': cart_id,
            },
            format='json'
        )

        self.assertEqual(response.status_code, 201)

        order = Order.objects.get(id=response.data['id'])

        self.assertEqual(order.customer, self.customer)
        self.assertEqual(order.status, 'u')


    def test_creating_order_deactivates_cart(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        self.assertEqual(response.status_code, 200)

        cart_id = response.data['id']

        self.client.post(
            f'/carts/{cart_id}/items/',
            {
                'food': self.food.id,
                'quantity': 2,
            },
            format='json'
        )

        response = self.client.post(
            '/orders/',
            {
                'cart_id': cart_id,
            },
            format='json'
        )
        

        self.assertEqual(response.status_code, 201)

        cart = Cart.objects.get(id=cart_id)

        self.assertFalse(cart.is_active)

    def test_order_contains_correct_items_and_prices(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        self.assertEqual(response.status_code, 200)

        cart_id = response.data['id']

        response = self.client.post(
            f'/carts/{cart_id}/items/',
            {
                'food': self.food.id,
                'quantity': 2,
            },
            format='json'
        )
        self.assertEqual(response.status_code, 201)

        response = self.client.post(
            '/orders/',
            {
                'cart_id': cart_id,
            },
            format='json'
        )

        self.assertEqual(response.status_code, 201)

        order = Order.objects.get(id=response.data['id'])

        self.assertEqual(order.subtotal, Decimal('200.00'))
        self.assertEqual(order.discount_amount, Decimal('0.00'))
        self.assertEqual(order.total_price, Decimal('200.00'))

        self.assertEqual(order.items.count(), 1)

        order_item = order.items.first()

        self.assertEqual(order_item.food, self.food)
        self.assertEqual(order_item.quantity, 2)
        self.assertEqual(order_item.price, Decimal('100.00'))

    def test_unauthenticated_user_cannot_create_order(self):
        response = self.client.post(
            '/orders/',
            {
                'cart_id': '00000000-0000-0000-0000-000000000000',
            },
            format='json'
        )

        self.assertEqual(response.status_code, 401)

    def test_user_can_see_only_own_orders(self):
        User = get_user_model()

        user2 = User.objects.create_user(
            username='user2',
            email='user2@example.com',
            password='TestPass123!'
        )

        customer2 = Customer.objects.create(
            user=user2,
            address='Address 2'
        )

        order1 = Order.objects.create(
            customer=self.customer,
            subtotal=Decimal('100.00'),
            discount_amount=Decimal('0.00'),
            total_price=Decimal('100.00')
        )

        Order.objects.create(
            customer=customer2,
            subtotal=Decimal('200.00'),
            discount_amount=Decimal('0.00'),
            total_price=Decimal('200.00')
        )

        self.client.force_authenticate(user=self.user)

        response = self.client.get('/orders/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['id'], order1.id)

    def test_user_cannot_retrieve_another_users_order(self):
        User = get_user_model()

        user2 = User.objects.create_user(
            username='user2',
            email='user2@example.com',
            password='TestPass123!'
        )

        customer2 = Customer.objects.create(
            user=user2,
            address='Address 2'
        )

        order = Order.objects.create(
            customer=customer2,
            subtotal=Decimal('100.00'),
            discount_amount=Decimal('0.00'),
            total_price=Decimal('100.00')
        )

        self.client.force_authenticate(user=self.user)

        response = self.client.get(f'/orders/{order.id}/')

        self.assertEqual(response.status_code, 404)


    def test_regular_user_cannot_update_order(self):
        self.client.force_authenticate(user=self.user)

        order = Order.objects.create(
            customer=self.customer,
            subtotal=Decimal('100.00'),
            discount_amount=Decimal('0.00'),
            total_price=Decimal('100.00')
        )

        response = self.client.patch(
            f'/orders/{order.id}/',
            {
                'status': 'C'
            },
            format='json'
        )

        self.assertEqual(response.status_code, 403)

    def test_regular_user_cannot_delete_order(self):
        self.client.force_authenticate(user=self.user)

        order = Order.objects.create(
            customer=self.customer,
            subtotal=Decimal('100.00'),
            discount_amount=Decimal('0.00'),
            total_price=Decimal('100.00')
        )

        response = self.client.delete(
            f'/orders/{order.id}/'
        )

        self.assertEqual(response.status_code, 403)

    def test_admin_direct_status_patch_is_rejected(self):
        User = get_user_model()

        admin = User.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='AdminPass123!'
        )

        order = Order.objects.create(
            customer=self.customer,
            subtotal=Decimal('100.00'),
            discount_amount=Decimal('0.00'),
            total_price=Decimal('100.00'),
            status='u'
        )

        self.client.force_authenticate(user=admin)

        response = self.client.patch(
            f'/orders/{order.id}/',
            {'status': 'C'},
            format='json'
        )

        self.assertEqual(response.status_code, 400)

        order.refresh_from_db()
        self.assertEqual(order.status, 'u')

    def test_admin_can_delete_order(self):
        User = get_user_model()

        admin = User.objects.create_superuser(
            username='admin2',
            email='admin2@example.com',
            password='AdminPass123!'
        )

        order = Order.objects.create(
            customer=self.customer,
            subtotal=Decimal('100.00'),
            discount_amount=Decimal('0.00'),
            total_price=Decimal('100.00')
        )

        self.client.force_authenticate(user=admin)

        response = self.client.delete(
            f'/orders/{order.id}/'
        )

        self.assertEqual(response.status_code, 204)

        self.assertFalse(
            Order.objects.filter(id=order.id).exists()
        )

    def test_user_can_retrieve_own_order(self):
        order = Order.objects.create(
            customer=self.customer,
            subtotal=Decimal('100.00'),
            discount_amount=Decimal('0.00'),
            total_price=Decimal('100.00')
        )

        self.client.force_authenticate(user=self.user)

        response = self.client.get(
            f'/orders/{order.id}/'
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['id'], order.id)
        self.assertEqual(
            Decimal(str(response.data['total_price'])),
            Decimal('100.00')
        )

    def test_cannot_create_order_from_empty_cart(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        self.assertEqual(response.status_code, 200)

        cart_id = response.data['id']

        response = self.client.post(
            '/orders/',
            {
                'cart_id': cart_id,
            },
            format='json'
        )

        self.assertEqual(response.status_code, 400)

    def test_user_cannot_create_order_from_another_users_cart(self):
        User = get_user_model()

        user2 = User.objects.create_user(
            username='user2',
            email='user2@example.com',
            password='TestPass123!'
        )

        customer2 = Customer.objects.create(
            user=user2,
            address='Address 2'
        )

        cart = Cart.objects.create(
            customer=customer2,
            is_active=True
        )

        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            '/orders/',
            {
                'cart_id': str(cart.id),
            },
            format='json'
        )

        self.assertEqual(response.status_code, 400)

    
    def test_order_with_percent_coupon_calculates_discount(self):

        coupon = Coupon.objects.create(
            discount=10,
            discount_type='percent',
            expiration_date=timezone.now() + timedelta(days=7),
            minimum_purchase=Decimal('0.00'),
            max_usage=0,
            active=True
        )

        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        self.assertEqual(response.status_code, 200)

        cart_id = response.data['id']

        response = self.client.post(
            f'/carts/{cart_id}/items/',
            {
                'food': self.food.id,
                'quantity': 2,
            },
            format='json'
        )

        self.assertEqual(response.status_code, 201)

        response = self.client.post(
            f'/carts/{cart_id}/apply_coupon/',
            {
                'code': coupon.code,
            },
            format='json'
        )

        self.assertEqual(response.status_code, 200)

        cart = Cart.objects.get(id=cart_id)
        self.assertEqual(cart.coupon, coupon)

        response = self.client.post(
            '/orders/',
            {
                'cart_id': cart_id,
            },
            format='json'
        )

        self.assertEqual(response.status_code, 201)

        order = Order.objects.get(id=response.data['id'])

        self.assertEqual(order.subtotal, Decimal('200.00'))
        self.assertEqual(order.discount_amount, Decimal('20.00'))
        self.assertEqual(order.total_price, Decimal('180.00'))


    def test_order_with_amount_coupon_cannot_have_negative_total(self):


        coupon = Coupon.objects.create(
            discount=500,
            discount_type='amount',
            expiration_date=timezone.now() + timedelta(days=7),
            minimum_purchase=Decimal('0.00'),
            max_usage=0,
            active=True
        )

        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        cart_id = response.data['id']

        self.client.post(
            f'/carts/{cart_id}/items/',
            {
                'food': self.food.id,
                'quantity': 1,
            },
            format='json'
        )

        self.client.post(
            f'/carts/{cart_id}/apply_coupon/',
            {
                'code': coupon.code,
            },
            format='json'
        )

        response = self.client.post(
            '/orders/',
            {
                'cart_id': cart_id,
            },
            format='json'
        )

        self.assertEqual(response.status_code, 201)

        order = Order.objects.get(id=response.data['id'])

        self.assertEqual(order.subtotal, Decimal('100.00'))
        self.assertEqual(order.discount_amount, Decimal('100.00'))
        self.assertEqual(order.total_price, Decimal('0.00'))
        self.assertEqual(order.status, Order.STATUS_ORDER_PAID)
        self.assertEqual(response.data['status'], Order.STATUS_ORDER_PAID)
        usage = CouponUsage.objects.get(order=order)
        self.assertEqual(usage.status, CouponUsage.Status.CONSUMED)
        self.assertIsNotNone(usage.consumed_at)
        self.assertFalse(order.payments.exists())

    def test_order_cannot_use_expired_coupon(self):

        coupon = Coupon.objects.create(
            discount=10,
            discount_type='percent',
            expiration_date=timezone.now() - timedelta(days=1),
            minimum_purchase=Decimal('0.00'),
            max_usage=0,
            active=True
        )

        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        cart_id = response.data['id']

        self.client.post(
            f'/carts/{cart_id}/items/',
            {
                'food': self.food.id,
                'quantity': 1,
            },
            format='json'
        )

        response = self.client.post(
            f'/carts/{cart_id}/apply_coupon/',
            {
                'code': coupon.code,
            },
            format='json'
        )

        self.assertEqual(response.status_code, 400)

    def test_order_cannot_use_coupon_below_minimum_purchase(self):

        coupon = Coupon.objects.create(
            discount=10,
            discount_type='percent',
            expiration_date=timezone.now() + timedelta(days=7),
            minimum_purchase=Decimal('500.00'),
            max_usage=0,
            active=True
        )

        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        cart_id = response.data['id']

        self.client.post(
            f'/carts/{cart_id}/items/',
            {
                'food': self.food.id,
                'quantity': 1,
            },
            format='json'
        )

        response = self.client.post(
            f'/carts/{cart_id}/apply_coupon/',
            {
                'code': coupon.code,
            },
            format='json'
        )

        self.assertEqual(response.status_code, 400)

    def test_coupon_usage_is_linked_to_order(self):

        coupon = Coupon.objects.create(
            discount=10,
            discount_type='percent',
            expiration_date=timezone.now() + timedelta(days=7),
            minimum_purchase=Decimal('0.00'),
            max_usage=0,
            active=True
        )

        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        cart_id = response.data['id']

        self.client.post(
            f'/carts/{cart_id}/items/',
            {
                'food': self.food.id,
                'quantity': 1,
            },
            format='json'
        )

        self.client.post(
            f'/carts/{cart_id}/apply_coupon/',
            {
                'code': coupon.code,
            },
            format='json'
        )

        response = self.client.post(
            '/orders/',
            {
                'cart_id': cart_id,
            },
            format='json'
        )

        self.assertEqual(response.status_code, 201)

        order = Order.objects.get(id=response.data['id'])

        usage = CouponUsage.objects.get(
            coupon=coupon,
            customer=self.customer
        )

        self.assertEqual(usage.order, order)


class OrderItemAPITest(TestCase):

    def setUp(self):
        self.client = APIClient()

        User = get_user_model()

        self.user = User.objects.create_user(
            username="itemuser",
            email="itemuser@example.com",
            password="TestPass123!",
        )

        self.customer = Customer.objects.create(
            user=self.user,
            address="Test Address",
        )

        self.other_user = User.objects.create_user(
            username="otheritemuser",
            email="otheritemuser@example.com",
            password="TestPass123!",
        )

        self.other_customer = Customer.objects.create(
            user=self.other_user,
            address="Other Address",
        )

        self.category = Category.objects.create(
            name="Order Item Category",
            description="Test category",
        )

        self.food = Food.objects.create(
            category=self.category,
            name="Order Item Food",
            description="Test food",
            price=Decimal("100.00"),
        )

        self.order = Order.objects.create(
            customer=self.customer,
            subtotal=Decimal("200.00"),
            discount_amount=Decimal("0.00"),
            total_price=Decimal("200.00"),
        )

        self.order_item = OrderItem.objects.create(
            order=self.order,
            food=self.food,
            quantity=2,
            price=Decimal("100.00"),
        )

        self.second_order = Order.objects.create(
            customer=self.customer,
            subtotal=Decimal("100.00"),
            discount_amount=Decimal("0.00"),
            total_price=Decimal("100.00"),
        )

        self.second_order_item = OrderItem.objects.create(
            order=self.second_order,
            food=self.food,
            quantity=1,
            price=Decimal("100.00"),
        )

        self.other_order = Order.objects.create(
            customer=self.other_customer,
            subtotal=Decimal("100.00"),
            discount_amount=Decimal("0.00"),
            total_price=Decimal("100.00"),
        )

        self.other_order_item = OrderItem.objects.create(
            order=self.other_order,
            food=self.food,
            quantity=1,
            price=Decimal("100.00"),
        )

    def get_results(self, response):
        if isinstance(response.data, dict) and "results" in response.data:
            return response.data["results"]

        return response.data

    def test_user_can_list_own_order_items(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get(
            f"/orders/{self.order.id}/items/"
        )

        self.assertEqual(response.status_code, 200)

        results = self.get_results(response)

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["id"], self.order_item.id)

        returned_ids = [item["id"] for item in results]

        self.assertNotIn(
            self.second_order_item.id,
            returned_ids,
        )

    def test_user_cannot_retrieve_another_users_order_item(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get(
            f"/orders/{self.other_order.id}/items/"
            f"{self.other_order_item.id}/"
        )

        self.assertEqual(response.status_code, 404)

    def test_admin_can_list_order_items(self):
        admin = get_user_model().objects.create_superuser(
            username="itemadmin",
            email="itemadmin@example.com",
            password="AdminPass123!",
        )

        self.client.force_authenticate(user=admin)

        response = self.client.get(
            f"/orders/{self.other_order.id}/items/"
        )

        self.assertEqual(response.status_code, 200)

        results = self.get_results(response)

        self.assertEqual(len(results), 1)
        self.assertEqual(
            results[0]["id"],
            self.other_order_item.id,
        )

    def test_order_item_must_belong_to_requested_order(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get(
            f"/orders/{self.order.id}/items/"
            f"{self.second_order_item.id}/"
        )

        self.assertEqual(response.status_code, 404)

    def test_order_items_are_read_only(self):
        self.client.force_authenticate(user=self.user)

        post_response = self.client.post(
            f"/orders/{self.order.id}/items/",
            {
                "food": self.food.id,
                "quantity": 1,
            },
            format="json",
        )

        self.assertEqual(post_response.status_code, 405)

        patch_response = self.client.patch(
            f"/orders/{self.order.id}/items/{self.order_item.id}/",
            {"quantity": 5},
            format="json",
        )

        self.assertEqual(patch_response.status_code, 405)

        delete_response = self.client.delete(
            f"/orders/{self.order.id}/items/{self.order_item.id}/"
        )

        self.assertEqual(delete_response.status_code, 405)
