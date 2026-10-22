from decimal import Decimal
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from rest_framework.throttling import ScopedRateThrottle
from django.contrib.auth import get_user_model
from datetime import timedelta
from django.utils import timezone
from django.core.cache import cache
from unittest.mock import patch

from menu.models import Cart, CartItem, CouponUsage, Food, Category, Customer, Coupon


class GuestCartAPITest(TestCase):

    def setUp(self):
        self.client = APIClient()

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

    def test_guest_can_add_item_to_cart(self):
        cart_response = self.client.post('/carts/')

        cart_id = cart_response.data['id']
        guest_token = cart_response.data['guest_token']

        response = self.client.post(
            f'/carts/{cart_id}/items/',
            {
                'food': self.food.id,
                'quantity': 2
            },
            HTTP_X_CART_TOKEN=guest_token
        )

        self.assertEqual(response.status_code, 201)

        item = CartItem.objects.get(
            cart_id=cart_id,
            food=self.food
        )

        self.assertEqual(item.quantity, 2)

    def test_guest_cannot_add_item_with_wrong_token(self):
        cart_response = self.client.post('/carts/')

        cart_id = cart_response.data['id']

        response = self.client.post(
            f'/carts/{cart_id}/items/',
            {
                'food': self.food.id,
                'quantity': 2
            },
            HTTP_X_CART_TOKEN='wrong-token'
        )

        self.assertEqual(response.status_code, 404)

        self.assertFalse(
            CartItem.objects.filter(cart_id=cart_id).exists()
        )


    def test_guest_adding_same_food_increases_quantity(self):
        cart_response = self.client.post('/carts/')

        cart_id = cart_response.data['id']
        guest_token = cart_response.data['guest_token']

        first_response = self.client.post(
            f'/carts/{cart_id}/items/',
            {
                'food': self.food.id,
                'quantity': 2
            },
            HTTP_X_CART_TOKEN=guest_token
        )

        self.assertEqual(first_response.status_code, 201)

        second_response = self.client.post(
            f'/carts/{cart_id}/items/',
            {
                'food': self.food.id,
                'quantity': 3
            },
            HTTP_X_CART_TOKEN=guest_token
        )

        self.assertEqual(second_response.status_code, 201)

        self.assertEqual(
            CartItem.objects.filter(cart_id=cart_id).count(),
            1
        )

        cart_item = CartItem.objects.get(
            cart_id=cart_id,
            food=self.food
        )

        self.assertEqual(cart_item.quantity, 5)


    def test_guest_can_update_cart_item(self):
        cart_response = self.client.post('/carts/')

        cart_id = cart_response.data['id']
        guest_token = cart_response.data['guest_token']

        item_response = self.client.post(
            f'/carts/{cart_id}/items/',
            {
                'food': self.food.id,
                'quantity': 2
            },
            HTTP_X_CART_TOKEN=guest_token
        )

        item_id = item_response.data['id']

        response = self.client.patch(
            f'/carts/{cart_id}/items/{item_id}/',
            {
                'quantity': 7
            },
            format='json',
            HTTP_X_CART_TOKEN=guest_token
        )

        self.assertEqual(response.status_code, 200)

        item = CartItem.objects.get(id=item_id)

        self.assertEqual(item.quantity, 7)


    def test_guest_can_delete_cart_item(self):
        cart_response = self.client.post('/carts/')

        cart_id = cart_response.data['id']
        guest_token = cart_response.data['guest_token']

        item_response = self.client.post(
            f'/carts/{cart_id}/items/',
            {
                'food': self.food.id,
                'quantity': 2
            },
            HTTP_X_CART_TOKEN=guest_token
        )

        item_id = item_response.data['id']

        response = self.client.delete(
            f'/carts/{cart_id}/items/{item_id}/',
            HTTP_X_CART_TOKEN=guest_token
        )

        self.assertEqual(response.status_code, 204)

        self.assertFalse(
            CartItem.objects.filter(id=item_id).exists()
        )


    def test_guest_can_retrieve_cart_summary(self):
        cart_response = self.client.post('/carts/')

        cart_id = cart_response.data['id']
        guest_token = cart_response.data['guest_token']

        response = self.client.post(
            f'/carts/{cart_id}/items/',
            {
                'food': self.food.id,
                'quantity': 2
            },
            HTTP_X_CART_TOKEN=guest_token
        )

        self.assertEqual(response.status_code, 201)

        cart_response = self.client.get(
            f'/carts/{cart_id}/',
            HTTP_X_CART_TOKEN=guest_token
        )

        self.assertEqual(cart_response.status_code, 200)

        self.assertEqual(
            cart_response.data['id'],
            cart_id
        )

        self.assertEqual(
            len(cart_response.data['items']),
            1
        )

        self.assertEqual(
            cart_response.data['items'][0]['quantity'],
            2
        )

        self.assertEqual(
            cart_response.data['subtotal'],
            Decimal('200.00')
        )

        self.assertEqual(
            cart_response.data['discount_amount'],
            Decimal('0')
        )

        self.assertEqual(
            cart_response.data['total_price'],
            Decimal('200.00')
        )

        self.assertIsNone(
            cart_response.data['coupon_code']
        )

    def test_guest_cannot_add_item_without_token(self):
        cart_response = self.client.post('/carts/')

        cart_id = cart_response.data['id']

        response = self.client.post(
            f'/carts/{cart_id}/items/',
            {
                'food': self.food.id,
                'quantity': 2
            }
        )

        self.assertEqual(response.status_code, 400)

        self.assertFalse(
            CartItem.objects.filter(cart_id=cart_id).exists()
        )

    def test_guest_cannot_add_item_over_max_quantity(self):
        cart_response = self.client.post('/carts/')

        cart_id = cart_response.data['id']
        guest_token = cart_response.data['guest_token']

        response = self.client.post(
            f'/carts/{cart_id}/items/',
            {
                'food': self.food.id,
                'quantity': 32768
            },
            HTTP_X_CART_TOKEN=guest_token
        )

        self.assertEqual(response.status_code, 400)

        self.assertFalse(
            CartItem.objects.filter(cart_id=cart_id).exists()
        )

    def test_guest_cannot_increase_quantity_over_max_limit(self):
        cart_response = self.client.post('/carts/')

        cart_id = cart_response.data['id']
        guest_token = cart_response.data['guest_token']

        first_response = self.client.post(
            f'/carts/{cart_id}/items/',
            {
                'food': self.food.id,
                'quantity': 32760
            },
            HTTP_X_CART_TOKEN=guest_token
        )

        self.assertEqual(first_response.status_code, 201)

        second_response = self.client.post(
            f'/carts/{cart_id}/items/',
            {
                'food': self.food.id,
                'quantity': 8
            },
            HTTP_X_CART_TOKEN=guest_token
        )

        self.assertEqual(second_response.status_code, 400)

        cart_item = CartItem.objects.get(
            cart_id=cart_id,
            food=self.food
        )

        self.assertEqual(cart_item.quantity, 32760)

    def test_guest_cannot_retrieve_cart_with_wrong_token(self):
        cart_response = self.client.post('/carts/')

        cart_id = cart_response.data['id']

        response = self.client.get(
            f'/carts/{cart_id}/',
            HTTP_X_CART_TOKEN='wrong-token'
        )

        self.assertEqual(response.status_code, 404)

    def test_guest_cannot_update_cart_item_with_wrong_token(self):
        cart_response = self.client.post('/carts/')

        cart_id = cart_response.data['id']
        guest_token = cart_response.data['guest_token']

        item_response = self.client.post(
            f'/carts/{cart_id}/items/',
            {
                'food': self.food.id,
                'quantity': 2
            },
            HTTP_X_CART_TOKEN=guest_token
        )

        item_id = item_response.data['id']

        response = self.client.patch(
            f'/carts/{cart_id}/items/{item_id}/',
            {
                'quantity': 10
            },
            format='json',
            HTTP_X_CART_TOKEN='wrong-token'
        )

        self.assertEqual(response.status_code, 404)

        item = CartItem.objects.get(id=item_id)
        self.assertEqual(item.quantity, 2)


    def test_guest_cannot_delete_cart_item_with_wrong_token(self):
        cart_response = self.client.post('/carts/')

        cart_id = cart_response.data['id']
        guest_token = cart_response.data['guest_token']

        item_response = self.client.post(
            f'/carts/{cart_id}/items/',
            {
                'food': self.food.id,
                'quantity': 2
            },
            HTTP_X_CART_TOKEN=guest_token
        )

        item_id = item_response.data['id']

        response = self.client.delete(
            f'/carts/{cart_id}/items/{item_id}/',
            HTTP_X_CART_TOKEN='wrong-token'
        )

        self.assertEqual(response.status_code, 404)

        self.assertTrue(
            CartItem.objects.filter(id=item_id).exists()
        )

    def test_guest_cannot_update_cart_item_with_zero_quantity(self):
        cart_response = self.client.post('/carts/')

        cart_id = cart_response.data['id']
        guest_token = cart_response.data['guest_token']

        item_response = self.client.post(
            f'/carts/{cart_id}/items/',
            {
                'food': self.food.id,
                'quantity': 2
            },
            HTTP_X_CART_TOKEN=guest_token
        )

        item_id = item_response.data['id']

        response = self.client.patch(
            f'/carts/{cart_id}/items/{item_id}/',
            {'quantity': 0},
            format='json',
            HTTP_X_CART_TOKEN=guest_token
        )

        self.assertEqual(response.status_code, 400)

        item = CartItem.objects.get(id=item_id)
        self.assertEqual(item.quantity, 2)


class AuthenticatedCartAPITest(TestCase):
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

    def test_authenticated_user_can_get_current_cart(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        cart_id = response.data['id']

        self.assertEqual(response.status_code, 200)

        self.assertIsNotNone(response.data['id'])

        self.assertEqual(
            response.data['subtotal'],
            Decimal('0')
        )

        self.assertEqual(
            response.data['total_price'],
            Decimal('0')
        )

        self.assertIsNone(
            response.data['coupon_code']
        )

        self.assertTrue(
            Cart.objects.filter(
                customer=self.customer,
                is_active=True
            ).exists()
        )

    def test_authenticated_user_cannot_retrieve_another_users_cart(self):
        User = get_user_model()

        other_user = User.objects.create_user(
            username='otheruser',
            email='other@example.com',
            password='TestPass123!'
        )

        other_customer = Customer.objects.get(
            user=other_user
        )

        other_cart = Cart.objects.create(
            customer=other_customer,
            is_active=True
        )

        self.client.force_authenticate(user=self.user)

        response = self.client.get(
            f'/carts/{other_cart.id}/'
        )

        self.assertEqual(response.status_code, 404)

    def test_authenticated_user_gets_existing_current_cart(self):
        cart = Cart.objects.create(
            customer=self.customer,
            is_active=True
        )

        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        cart_id = response.data['id']

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data['id'],
            str(cart.id)
        )

        self.assertEqual(
            Cart.objects.filter(
                customer=self.customer,
                is_active=True
            ).count(),
            1
        )

    def test_authenticated_user_cannot_retrieve_another_users_cart(self):
        User = get_user_model()

        other_user = User.objects.create_user(
            username='otheruser',
            email='other@example.com',
            password='TestPass123!'
        )

        other_customer = Customer.objects.create(
            user=other_user,
            address='Other Address'
        )

        other_cart = Cart.objects.create(
            customer=other_customer,
            is_active=True
        )

        self.client.force_authenticate(user=self.user)

        response = self.client.get(
            f'/carts/{other_cart.id}/'
        )

        self.assertEqual(response.status_code, 404)

    def test_authenticated_user_can_add_item_to_own_cart(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        cart_id = response.data['id']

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
        self.assertEqual(response.data['food'], self.food.id)
        self.assertEqual(response.data['quantity'], 2)

        self.assertTrue(
            CartItem.objects.filter(
                cart_id=cart_id,
                food=self.food,
                quantity=2
            ).exists()
        )

    def test_authenticated_user_adding_same_food_increases_quantity(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        cart_id = response.data['id']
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
            f'/carts/{cart_id}/items/',
            {
                'food': self.food.id,
                'quantity': 3,
            },
            format='json'
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['quantity'], 5)

        item = CartItem.objects.get(
            cart_id=cart_id,
            food=self.food
        )

        self.assertEqual(item.quantity, 5)

    def test_authenticated_user_cannot_add_item_to_another_users_cart(self):
        User = get_user_model()

        other_user = User.objects.create_user(
            username='otheruser',
            email='other@example.com',
            password='TestPass123!'
        )

        other_customer = Customer.objects.create(
            user=other_user,
            address='Other Address'
        )

        other_cart = Cart.objects.create(
            customer=other_customer,
            is_active=True
        )

        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            f'/carts/{other_cart.id}/items/',
            {
                'food': self.food.id,
                'quantity': 2,
            },
            format='json'
        )

        self.assertEqual(response.status_code, 404)

        self.assertFalse(
            CartItem.objects.filter(
                cart=other_cart,
                food=self.food
            ).exists()
        )


    def test_authenticated_user_can_update_own_cart_item(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        cart_id = response.data['id']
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

        item_id = response.data['id']

        response = self.client.patch(
            f'/carts/{cart_id}/items/{item_id}/',
            {
                'quantity': 5,
            },
            format='json'
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['quantity'], 5)

        item = CartItem.objects.get(id=item_id)

        self.assertEqual(item.quantity, 5)


    def test_authenticated_user_cannot_update_another_users_cart_item(self):
        User = get_user_model()

        other_user = User.objects.create_user(
            username='otheruser',
            email='other@example.com',
            password='TestPass123!'
        )

        other_customer = Customer.objects.create(
            user=other_user,
            address='Other Address'
        )

        other_cart = Cart.objects.create(
            customer=other_customer,
            is_active=True
        )

        other_item = CartItem.objects.create(
            cart=other_cart,
            food=self.food,
            quantity=2
        )

        self.client.force_authenticate(user=self.user)

        response = self.client.patch(
            f'/carts/{other_cart.id}/items/{other_item.id}/',
            {
                'quantity': 5,
            },
            format='json'
        )

        self.assertEqual(response.status_code, 404)

        other_item.refresh_from_db()

        self.assertEqual(other_item.quantity, 2)


    def test_authenticated_user_can_delete_own_cart_item(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        cart_id = response.data['id']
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

        item_id = response.data['id']

        response = self.client.delete(
            f'/carts/{cart_id}/items/{item_id}/'
        )

        self.assertEqual(response.status_code, 204)

        self.assertFalse(
            CartItem.objects.filter(id=item_id).exists()
        )

    def test_authenticated_user_can_get_cart_summary(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        cart_id = response.data['id']
        self.assertEqual(response.status_code, 200)

        cart_id = response.data['id']

        response = self.client.post(
            f'/carts/{cart_id}/items/',
            {
                'food': self.food.id,
                'quantity': 3,
            },
            format='json'
        )

        self.assertEqual(response.status_code, 201)

        response = self.client.get(
            f'/carts/{cart_id}/'
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['subtotal'], Decimal('300.00'))
        self.assertEqual(response.data['discount_amount'], Decimal('0.00'))
        self.assertEqual(response.data['total_price'], Decimal('300.00'))
        self.assertIsNone(response.data['coupon_code'])

    def test_authenticated_user_cannot_update_item_with_zero_quantity(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        cart_id = response.data['id']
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

        item_id = response.data['id']

        response = self.client.patch(
            f'/carts/{cart_id}/items/{item_id}/',
            {
                'quantity': 0,
            },
            format='json'
        )

        self.assertEqual(response.status_code, 400)

        item = CartItem.objects.get(id=item_id)
        self.assertEqual(item.quantity, 2)

    def test_authenticated_user_cannot_update_item_in_inactive_cart(self):
        self.client.force_authenticate(user=self.user)

        inactive_cart = Cart.objects.create(
            customer=self.customer,
            is_active=False
        )

        item = CartItem.objects.create(
            cart=inactive_cart,
            food=self.food,
            quantity=2
        )

        response = self.client.patch(
            f'/carts/{inactive_cart.id}/items/{item.id}/',
            {
                'quantity': 5,
            },
            format='json'
        )

        self.assertEqual(response.status_code, 404)

        item.refresh_from_db()
        self.assertEqual(item.quantity, 2)


    def test_authenticated_user_can_apply_valid_coupon(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        cart_id = response.data['id']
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

        coupon = Coupon.objects.create(
            code='SAVE20',
            discount=20,
            discount_type='percent',
            expiration_date=timezone.now() + timedelta(days=7),
            minimum_purchase=Decimal('100.00'),
            max_usage=10,
            active=True
        )

        response = self.client.post(
            f'/carts/{cart_id}/apply_coupon/',
            {
                'code': coupon.code
            },
            format='json'
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['coupon_code'], 'SAVE20')

    def test_authenticated_user_cart_calculates_coupon_discount(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        cart_id = response.data['id']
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

        coupon = Coupon.objects.create(
            code='SAVE20',
            discount=20,
            discount_type='percent',
            expiration_date=timezone.now() + timedelta(days=7),
            minimum_purchase=Decimal('100.00'),
            max_usage=10,
            active=True
        )

        response = self.client.post(
            f'/carts/{cart_id}/apply_coupon/',
            {
                'code': coupon.code
            },
            format='json'
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data['subtotal'],
            Decimal('200.00')
        )

        self.assertEqual(
            response.data['discount_amount'],
            Decimal('40.00')
        )

        self.assertEqual(
            response.data['total_price'],
            Decimal('160.00')
        )

    def test_authenticated_user_cannot_apply_invalid_coupon(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        cart_id = response.data['id']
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
            f'/carts/{cart_id}/apply-coupon/',
            {
                'code': 'NOTEXIST'
            },
            format='json'
        )

        self.assertEqual(response.status_code, 404)

        cart = Cart.objects.get(id=cart_id)

        self.assertIsNone(cart.coupon)


    def test_authenticated_user_cannot_apply_coupon_below_minimum_purchase(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        cart_id = response.data['id']
        self.assertEqual(response.status_code, 200)

        self.client.post(
            f"/carts/{response.data['id']}/items/",
            {
                'food': self.food.id,
                'quantity': 1,
            },
            format='json'
        )

        coupon = Coupon.objects.create(
            code='MIN200',
            discount=20,
            discount_type='percent',
            expiration_date=timezone.now() + timedelta(days=7),
            minimum_purchase=Decimal('200.00'),
            max_usage=10,
            active=True
        )

        response = self.client.post(
            f'/carts/{cart_id}/apply_coupon/',
            {
                'code': coupon.code
            },
            format='json'
        )

        self.assertEqual(response.status_code, 400)

        cart = Cart.objects.get(
            customer=self.customer,
            is_active=True
        )

        self.assertIsNone(cart.coupon)


    def test_authenticated_user_cannot_apply_expired_coupon(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        cart_id = response.data['id']
        self.assertEqual(response.status_code, 200)

        self.client.post(
            f"/carts/{response.data['id']}/items/",
            {
                'food': self.food.id,
                'quantity': 2,
            },
            format='json'
        )

        coupon = Coupon.objects.create(
            code='EXPIRED',
            discount=20,
            discount_type='percent',
            expiration_date=timezone.now() - timedelta(days=1),
            minimum_purchase=Decimal('100.00'),
            max_usage=10,
            active=True
        )

        response = self.client.post(
            f'/carts/{cart_id}/apply_coupon/',
            {
                'code': coupon.code
            },
            format='json'
        )

        self.assertEqual(response.status_code, 400)

        cart = Cart.objects.get(
            customer=self.customer,
            is_active=True
        )

        self.assertIsNone(cart.coupon)

    def test_authenticated_user_cannot_apply_inactive_coupon(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        cart_id = response.data['id']
        self.assertEqual(response.status_code, 200)

        self.client.post(
            f"/carts/{response.data['id']}/items/",
            {
                'food': self.food.id,
                'quantity': 2,
            },
            format='json'
        )

        coupon = Coupon.objects.create(
            code='INACTIVE',
            discount=20,
            discount_type='percent',
            expiration_date=timezone.now() + timedelta(days=7),
            minimum_purchase=Decimal('100.00'),
            max_usage=10,
            active=False
        )

        response = self.client.post(
            f'/carts/{cart_id}/apply_coupon/',
            {
                'code': coupon.code
            },
            format='json'
        )

        self.assertEqual(response.status_code, 400)

        cart = Cart.objects.get(
            customer=self.customer,
            is_active=True
        )

        self.assertIsNone(cart.coupon)

    def test_authenticated_user_cannot_apply_coupon_when_max_usage_reached(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        cart_id = response.data['id']
        self.assertEqual(response.status_code, 200)

        self.client.post(
            f"/carts/{response.data['id']}/items/",
            {
                'food': self.food.id,
                'quantity': 2,
            },
            format='json'
        )

        coupon = Coupon.objects.create(
            code='FULLUSE',
            discount=20,
            discount_type='percent',
            expiration_date=timezone.now() + timedelta(days=7),
            minimum_purchase=Decimal('100.00'),
            max_usage=1,
            active=True
        )

        CouponUsage.objects.create(
            coupon=coupon,
            customer=Customer.objects.create(
                user=get_user_model().objects.create_user(
                    username='otheruser',
                    email='other@example.com',
                    password='TestPass123!'
                ),
                address='Other Address'
            )
        )

        response = self.client.post(
            f'/carts/{cart_id}/apply_coupon/',
            {'code': coupon.code},
            format='json'
        )

        self.assertEqual(response.status_code, 400)

        cart = Cart.objects.get(
            customer=self.customer,
            is_active=True
        )

        self.assertIsNone(cart.coupon)

    def test_authenticated_user_cannot_reuse_same_coupon(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        cart_id = response.data['id']
        self.assertEqual(response.status_code, 200)

        self.client.post(
            f"/carts/{response.data['id']}/items/",
            {
                'food': self.food.id,
                'quantity': 2,
            },
            format='json'
        )

        coupon = Coupon.objects.create(
            code='ONCEONLY',
            discount=20,
            discount_type='percent',
            expiration_date=timezone.now() + timedelta(days=7),
            minimum_purchase=Decimal('100.00'),
            max_usage=10,
            active=True
        )

        CouponUsage.objects.create(
            coupon=coupon,
            customer=self.customer
        )

        response = self.client.post(
            f'/carts/{cart_id}/apply_coupon/',
            {'code': coupon.code},
            format='json'
        )

        self.assertEqual(response.status_code, 400)

        cart = Cart.objects.get(
            customer=self.customer,
            is_active=True
        )

        self.assertIsNone(cart.coupon)

    def test_authenticated_user_applying_coupon_creates_coupon_usage(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        cart_id = response.data['id']
        self.assertEqual(response.status_code, 200)

        self.client.post(
            f"/carts/{response.data['id']}/items/",
            {
                'food': self.food.id,
                'quantity': 2,
            },
            format='json'
        )

        coupon = Coupon.objects.create(
            code='TRACKUSE',
            discount=20,
            discount_type='percent',
            expiration_date=timezone.now() + timedelta(days=7),
            minimum_purchase=Decimal('100.00'),
            max_usage=10,
            active=True
        )

        response = self.client.post(
            f'/carts/{cart_id}/apply_coupon/',
            {'code': coupon.code},
            format='json'
        )

        self.assertEqual(response.status_code, 200)

        cart_after_apply = Cart.objects.get(pk=cart_id)
        self.assertEqual(cart_after_apply.coupon, coupon)

        self.assertFalse(
            CouponUsage.objects.filter(
                coupon=coupon,
                customer=self.customer
            ).exists()
        )

    def test_authenticated_user_can_apply_percent_coupon_correctly(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        cart_id = response.data['id']
        self.assertEqual(response.status_code, 200)

        self.client.post(
            f"/carts/{response.data['id']}/items/",
            {
                'food': self.food.id,
                'quantity': 2,
            },
            format='json'
        )

        coupon = Coupon.objects.create(
            code='PERCENT20',
            discount=20,
            discount_type='percent',
            expiration_date=timezone.now() + timedelta(days=7),
            minimum_purchase=Decimal('100.00'),
            max_usage=10,
            active=True
        )

        response = self.client.post(
            f'/carts/{cart_id}/apply_coupon/',
            {'code': coupon.code},
            format='json'
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['subtotal'], Decimal('200.00'))
        self.assertEqual(response.data['discount_amount'], Decimal('40.00'))
        self.assertEqual(response.data['total_price'], Decimal('160.00'))

    def test_authenticated_user_can_apply_amount_coupon_correctly(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        cart_id = response.data['id']
        self.assertEqual(response.status_code, 200)

        self.client.post(
            f"/carts/{response.data['id']}/items/",
            {
                'food': self.food.id,
                'quantity': 2,
            },
            format='json'
        )

        coupon = Coupon.objects.create(
            code='AMOUNT50',
            discount=Decimal('50.00'),
            discount_type='amount',
            expiration_date=timezone.now() + timedelta(days=7),
            minimum_purchase=Decimal('100.00'),
            max_usage=10,
            active=True
        )

        response = self.client.post(
            f'/carts/{cart_id}/apply_coupon/',
            {'code': coupon.code},
            format='json'
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['subtotal'], Decimal('200.00'))
        self.assertEqual(response.data['discount_amount'], Decimal('50.00'))
        self.assertEqual(response.data['total_price'], Decimal('150.00'))

    def test_amount_coupon_cannot_make_total_price_negative(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        cart_id = response.data['id']
        self.assertEqual(response.status_code, 200)

        self.client.post(
            f"/carts/{response.data['id']}/items/",
            {
                'food': self.food.id,
                'quantity': 2,
            },
            format='json'
        )

        coupon = Coupon.objects.create(
            code='BIGAMOUNT',
            discount=Decimal('300.00'),
            discount_type='amount',
            expiration_date=timezone.now() + timedelta(days=7),
            minimum_purchase=Decimal('100.00'),
            max_usage=10,
            active=True
        )

        response = self.client.post(
            f'/carts/{cart_id}/apply_coupon/',
            {'code': coupon.code},
            format='json'
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['subtotal'], Decimal('200.00'))
        self.assertEqual(response.data['discount_amount'], Decimal('200.00'))
        self.assertEqual(response.data['total_price'], Decimal('0.00'))


    def test_authenticated_user_can_replace_existing_coupon(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        cart_id = response.data['id']
        self.assertEqual(response.status_code, 200)

        self.client.post(
            f"/carts/{response.data['id']}/items/",
            {
                'food': self.food.id,
                'quantity': 2,
            },
            format='json'
        )

        first_coupon = Coupon.objects.create(
            code='FIRST20',
            discount=20,
            discount_type='percent',
            expiration_date=timezone.now() + timedelta(days=7),
            minimum_purchase=Decimal('100.00'),
            max_usage=10,
            active=True
        )

        second_coupon = Coupon.objects.create(
            code='SECOND30',
            discount=30,
            discount_type='percent',
            expiration_date=timezone.now() + timedelta(days=7),
            minimum_purchase=Decimal('100.00'),
            max_usage=10,
            active=True
        )

        response = self.client.post(
            f'/carts/{cart_id}/apply_coupon/',
            {'code': first_coupon.code},
            format='json'
        )

        self.assertEqual(response.status_code, 200)

        response = self.client.post(
            f'/carts/{cart_id}/apply_coupon/',
            {'code': second_coupon.code},
            format='json'
        )

        self.assertEqual(response.status_code, 200)

        cart = Cart.objects.get(
            customer=self.customer,
            is_active=True
        )

        self.assertEqual(cart.coupon, second_coupon)
        self.assertNotEqual(cart.coupon, first_coupon)

    def test_replacing_coupon_removes_previous_coupon_usage(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get('/carts/current/')
        cart_id = response.data['id']
        self.assertEqual(response.status_code, 200)

        self.client.post(
            f"/carts/{response.data['id']}/items/",
            {
                'food': self.food.id,
                'quantity': 2,
            },
            format='json'
        )

        first_coupon = Coupon.objects.create(
            code='OLDCOUPON',
            discount=20,
            discount_type='percent',
            expiration_date=timezone.now() + timedelta(days=7),
            minimum_purchase=Decimal('100.00'),
            max_usage=10,
            active=True
        )

        second_coupon = Coupon.objects.create(
            code='NEWCOUPON',
            discount=30,
            discount_type='percent',
            expiration_date=timezone.now() + timedelta(days=7),
            minimum_purchase=Decimal('100.00'),
            max_usage=10,
            active=True
        )

        response = self.client.post(
            f'/carts/{cart_id}/apply_coupon/',
            {'code': first_coupon.code},
            format='json'
        )

        self.assertEqual(response.status_code, 200)

        cart_after_first_apply = Cart.objects.get(pk=cart_id)
        self.assertEqual(cart_after_first_apply.coupon, first_coupon)

        self.assertFalse(
            CouponUsage.objects.filter(
                coupon=first_coupon,
                customer=self.customer
            ).exists()
        )

        response = self.client.post(
            f'/carts/{cart_id}/apply_coupon/',
            {'code': second_coupon.code},
            format='json'
        )

        self.assertEqual(response.status_code, 200)

        cart_after_second_apply = Cart.objects.get(pk=cart_id)
        self.assertEqual(cart_after_second_apply.coupon, second_coupon)

        self.assertFalse(
            CouponUsage.objects.filter(
                coupon=first_coupon,
                customer=self.customer
            ).exists()
        )

        self.assertFalse(
            CouponUsage.objects.filter(
                coupon=second_coupon,
                customer=self.customer
            ).exists()
        )


class ApplyCouponThrottlingTests(TestCase):

    def setUp(self):
        self.client = APIClient()
        cache.clear()

        self.throttle_rates_patcher = patch.object(
            ScopedRateThrottle,
            "THROTTLE_RATES",
            {"apply_coupon": "1/minute"},
        )
        self.throttle_rates_patcher.start()
        self.addCleanup(self.throttle_rates_patcher.stop)

        User = get_user_model()
        self.user = User.objects.create_user(
            username="couponthrottleuser",
            email="couponthrottle@example.com",
            password="TestPass123!",
        )
        self.customer = Customer.objects.create(
            user=self.user,
            address="Test Address",
        )
        self.category = Category.objects.create(
            name="Pizza",
            description="Pizza category",
        )
        self.food = Food.objects.create(
            category=self.category,
            name="Margherita Pizza",
            description="Classic pizza",
            price="100.00",
        )

    def test_apply_coupon_throttle(self):
        self.client.force_authenticate(user=self.user)

        cart_response = self.client.get("/carts/current/")
        self.assertEqual(cart_response.status_code, status.HTTP_200_OK)
        cart_id = cart_response.data["id"]

        self.client.post(
            f"/carts/{cart_id}/items/",
            {"food": self.food.id, "quantity": 2},
            format="json",
        )

        coupon = Coupon.objects.create(
            code="SAVE20",
            discount=20,
            discount_type="percent",
            expiration_date=timezone.now() + timedelta(days=7),
            minimum_purchase=Decimal("100.00"),
            max_usage=10,
            active=True,
        )

        first_response = self.client.post(
            f"/carts/{cart_id}/apply_coupon/",
            {"code": coupon.code},
            format="json",
        )
        second_response = self.client.post(
            f"/carts/{cart_id}/apply_coupon/",
            {"code": coupon.code},
            format="json",
        )

        self.assertNotEqual(
            first_response.status_code,
            status.HTTP_429_TOO_MANY_REQUESTS,
            "The first request should not be throttled.",
        )
        self.assertEqual(
            first_response.status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            second_response.status_code,
            status.HTTP_429_TOO_MANY_REQUESTS,
            (
                "The second request should be throttled. "
                f"First response: {first_response.status_code}, "
                f"second response: {second_response.status_code}"
            ),
        )

    