from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from threading import Barrier
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import IntegrityError, close_old_connections
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.test import APIClient, APIRequestFactory

from menu.cart_merge import get_or_create_active_customer_cart
from menu.models import Cart, CartItem, Category, Coupon, CouponUsage, Customer, Food, Order
from menu.serializers import CartSerializer, OrderCreateSerializer, round_order_total_toman


User = get_user_model()


class CartPricingAndCouponDisplayTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.factory = APIRequestFactory()
        self.user = User.objects.create_user(
            username='pricinguser',
            email='pricing@example.com',
            password='TestPass123!',
        )
        self.customer = Customer.objects.create(
            user=self.user,
            address='Pricing Address',
        )
        self.category = Category.objects.create(name='Pricing Category')
        self.food = Food.objects.create(
            category=self.category,
            name='Pricing Food',
            price=Decimal('100.00'),
        )
        self.client.force_authenticate(user=self.user)

    def _cart_with_item(self, food=None, quantity=1):
        cart = Cart.objects.create(customer=self.customer)
        CartItem.objects.create(
            cart=cart,
            food=food or self.food,
            quantity=quantity,
        )
        return cart

    def _coupon(self, **overrides):
        now = timezone.now()
        values = {
            'code': 'PRICE10',
            'discount': Decimal('10.00'),
            'discount_type': Coupon.DISCOUNT_PERCENT,
            'active': True,
            'start_date': now - timedelta(days=1),
            'expiration_date': now + timedelta(days=7),
            'minimum_purchase': Decimal('0.00'),
            'max_usage': 0,
        }
        values.update(overrides)
        return Coupon.objects.create(**values)

    def _checkout(self, cart):
        request = self.factory.post('/')
        request.user = self.user
        serializer = OrderCreateSerializer(
            data={'cart_id': cart.id},
            context={'request': request},
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)
        return serializer.save()

    def test_percent_coupon_above_100_is_clamped_for_display_and_checkout(self):
        # Legacy / direct DB rows may exceed 100%; runtime must clamp.
        coupon = self._coupon(code='OVER100', discount=Decimal('150.00'))
        cart = self._cart_with_item()
        cart.coupon = coupon
        cart.save(update_fields=['coupon'])

        data = CartSerializer(cart).data
        self.assertEqual(data['discount_amount'], Decimal('100.00'))
        self.assertEqual(data['total_price'], Decimal('0'))

        order = self._checkout(cart)
        self.assertEqual(order.discount_amount, Decimal('100.00'))
        self.assertEqual(order.total_price, Decimal('0'))

    def test_fractional_cart_total_rounds_half_up_like_checkout(self):
        food = Food.objects.create(
            category=self.category,
            name='Half Up Food',
            price=Decimal('85.50'),
        )
        cart = self._cart_with_item(food=food)
        data = CartSerializer(cart).data

        self.assertEqual(data['subtotal'], Decimal('85.50'))
        self.assertEqual(data['total_price'], Decimal('86'))
        self.assertEqual(
            data['total_price'],
            round_order_total_toman(Decimal('85.50')),
        )

        order = self._checkout(cart)
        self.assertEqual(order.total_price, Decimal('86'))
        self.assertEqual(order.total_price, data['total_price'])

    def test_fractional_cart_total_below_half_rounds_down(self):
        food = Food.objects.create(
            category=self.category,
            name='Half Down Food',
            price=Decimal('85.49'),
        )
        cart = self._cart_with_item(food=food)
        data = CartSerializer(cart).data

        self.assertEqual(data['total_price'], Decimal('85'))
        order = self._checkout(cart)
        self.assertEqual(order.total_price, data['total_price'])

    def test_whole_toman_cart_total_stays_unchanged(self):
        cart = self._cart_with_item()
        data = CartSerializer(cart).data

        self.assertEqual(data['total_price'], Decimal('100'))
        order = self._checkout(cart)
        self.assertEqual(order.total_price, Decimal('100'))
        self.assertEqual(order.total_price, data['total_price'])

    def test_discounted_cart_total_matches_checkout_rounding(self):
        food = Food.objects.create(
            category=self.category,
            name='Compat Food',
            price=Decimal('101.00'),
        )
        coupon = self._coupon(code='COMPAT15PCT', discount=Decimal('15.00'))
        cart = self._cart_with_item(food=food)
        cart.coupon = coupon
        cart.save(update_fields=['coupon'])

        data = CartSerializer(cart).data
        self.assertEqual(data['subtotal'], Decimal('101.00'))
        self.assertEqual(data['discount_amount'], Decimal('15.15'))
        self.assertEqual(data['total_price'], Decimal('86'))
        self.assertIsNone(data['coupon_notice'])

        current = self.client.get('/carts/current/')
        self.assertEqual(current.status_code, status.HTTP_200_OK)
        self.assertEqual(Decimal(str(current.data['total_price'])), Decimal('86'))

        order = self._checkout(Cart.objects.get(pk=cart.pk))
        self.assertEqual(order.discount_amount, Decimal('15.15'))
        self.assertEqual(order.total_price, Decimal('86'))

    def test_valid_attached_coupon_still_reduces_displayed_total(self):
        coupon = self._coupon()
        cart = self._cart_with_item(quantity=2)
        cart.coupon = coupon
        cart.save(update_fields=['coupon'])

        response = self.client.get(f'/carts/{cart.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['coupon_code'], coupon.code)
        self.assertEqual(Decimal(str(response.data['discount_amount'])), Decimal('20.00'))
        self.assertEqual(Decimal(str(response.data['total_price'])), Decimal('180'))
        self.assertIsNone(response.data['coupon_notice'])

    def test_expired_coupon_is_not_applied_to_displayed_payable_total(self):
        coupon = self._coupon(
            code='EXPIREDNOW',
            expiration_date=timezone.now() - timedelta(hours=1),
        )
        cart = self._cart_with_item(quantity=2)
        cart.coupon = coupon
        cart.save(update_fields=['coupon'])

        response = self.client.get('/carts/current/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['coupon_code'], coupon.code)
        self.assertEqual(Decimal(str(response.data['discount_amount'])), Decimal('0'))
        self.assertEqual(Decimal(str(response.data['total_price'])), Decimal('200'))
        self.assertIn('پایان', response.data['coupon_notice'])

        cart.refresh_from_db()
        self.assertEqual(cart.coupon_id, coupon.id)

        request = self.factory.post('/')
        request.user = self.user
        serializer = OrderCreateSerializer(
            data={'cart_id': cart.id},
            context={'request': request},
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)
        with self.assertRaises(serializers.ValidationError):
            serializer.save()
        self.assertFalse(Order.objects.filter(customer=self.customer).exists())

    def test_inactive_coupon_does_not_reduce_displayed_payable_total(self):
        coupon = self._coupon(code='INACTIVENOW', active=False)
        cart = self._cart_with_item(quantity=2)
        cart.coupon = coupon
        cart.save(update_fields=['coupon'])

        data = CartSerializer(cart).data
        self.assertEqual(data['discount_amount'], Decimal('0'))
        self.assertEqual(data['total_price'], Decimal('200'))
        self.assertIn('فعال نیست', data['coupon_notice'])

    def test_coupon_below_minimum_purchase_is_not_applied_on_cart_display(self):
        coupon = self._coupon(
            code='MIN300',
            minimum_purchase=Decimal('300.00'),
        )
        cart = self._cart_with_item(quantity=1)
        cart.coupon = coupon
        cart.save(update_fields=['coupon'])

        data = CartSerializer(cart).data
        self.assertEqual(data['discount_amount'], Decimal('0'))
        self.assertEqual(data['total_price'], Decimal('100'))
        self.assertIn('حداقل', data['coupon_notice'])

    def test_coupon_at_capacity_does_not_reduce_cart_payable_total(self):
        coupon = self._coupon(code='FULLCAP', max_usage=1)
        other_user = User.objects.create_user(
            username='capacityother',
            email='capacityother@example.com',
            password='TestPass123!',
        )
        other_customer = Customer.objects.create(
            user=other_user,
            address='Other Address',
        )
        CouponUsage.objects.create(
            coupon=coupon,
            customer=other_customer,
            status=CouponUsage.Status.RESERVED,
        )
        cart = self._cart_with_item(quantity=2)
        cart.coupon = coupon
        cart.save(update_fields=['coupon'])

        data = CartSerializer(cart).data
        self.assertEqual(data['discount_amount'], Decimal('0'))
        self.assertEqual(data['total_price'], Decimal('200'))
        self.assertIn('ظرفیت', data['coupon_notice'])
        self.assertFalse(
            CouponUsage.objects.filter(coupon=coupon, customer=self.customer).exists()
        )


class ActiveCustomerCartAccessTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='cartowner',
            email='cartowner@example.com',
            password='TestPass123!',
        )
        self.customer = Customer.objects.create(
            user=self.user,
            address='Cart Address',
        )
        self.category = Category.objects.create(name='Cart Access Category')
        self.food = Food.objects.create(
            category=self.category,
            name='Cart Access Food',
            price=Decimal('50.00'),
        )
        self.client.force_authenticate(user=self.user)

    def test_current_creates_one_active_cart_when_none_exists(self):
        self.assertFalse(
            Cart.objects.filter(customer=self.customer, is_active=True).exists()
        )

        response = self.client.get('/carts/current/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            Cart.objects.filter(customer=self.customer, is_active=True).count(),
            1,
        )
        self.assertEqual(
            str(response.data['id']),
            str(Cart.objects.get(customer=self.customer, is_active=True).id),
        )

    def test_current_reuses_existing_active_cart(self):
        cart = Cart.objects.create(customer=self.customer)
        first = self.client.get('/carts/current/')
        second = self.client.get('/carts/current/')

        self.assertEqual(first.status_code, status.HTTP_200_OK)
        self.assertEqual(str(first.data['id']), str(cart.id))
        self.assertEqual(str(second.data['id']), str(cart.id))
        self.assertEqual(
            Cart.objects.filter(customer=self.customer, is_active=True).count(),
            1,
        )

    def test_duplicate_active_carts_are_consolidated_on_current(self):
        newer = Cart.objects.create(customer=self.customer)
        try:
            older = Cart.objects.create(customer=self.customer)
        except IntegrityError:
            self.skipTest('Database already enforces one active cart per customer.')

        Cart.objects.filter(pk=newer.pk).update(
            created_at=timezone.now(),
        )
        Cart.objects.filter(pk=older.pk).update(
            created_at=timezone.now() - timedelta(minutes=5),
        )
        CartItem.objects.create(cart=newer, food=self.food, quantity=1)
        CartItem.objects.create(cart=older, food=self.food, quantity=2)

        response = self.client.get('/carts/current/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(str(response.data['id']), str(newer.id))
        self.assertEqual(
            Cart.objects.filter(customer=self.customer, is_active=True).count(),
            1,
        )
        self.assertEqual(
            CartItem.objects.get(cart=newer, food=self.food).quantity,
            3,
        )
        older.refresh_from_db()
        self.assertFalse(older.is_active)

    def test_guest_cart_create_and_current_stay_token_scoped(self):
        guest_client = APIClient()
        created = guest_client.post('/carts/')
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        cart_id = created.data['id']
        token = created.data['guest_token']

        current = guest_client.get('/carts/current/', HTTP_X_CART_TOKEN=token)
        self.assertEqual(current.status_code, status.HTTP_200_OK)
        self.assertEqual(str(current.data['id']), str(cart_id))

        missing = guest_client.get('/carts/current/')
        self.assertEqual(missing.status_code, status.HTTP_401_UNAUTHORIZED)

        other = guest_client.post('/carts/')
        self.assertNotEqual(other.data['id'], cart_id)
        self.assertTrue(Cart.objects.get(pk=cart_id).is_active)
        self.assertIsNone(Cart.objects.get(pk=cart_id).customer_id)

    def test_guest_cart_merges_into_single_customer_cart(self):
        guest_client = APIClient()
        created = guest_client.post('/carts/')
        guest_id = created.data['id']
        token = created.data['guest_token']
        add = guest_client.post(
            f'/carts/{guest_id}/items/',
            {'food': self.food.id, 'quantity': 2},
            format='json',
            HTTP_X_CART_TOKEN=token,
        )
        self.assertEqual(add.status_code, status.HTTP_201_CREATED)

        merge = self.client.post(
            '/carts/merge/',
            {'cart_id': str(guest_id)},
            format='json',
            HTTP_X_CART_TOKEN=token,
        )
        self.assertEqual(merge.status_code, status.HTTP_200_OK)
        self.assertEqual(
            Cart.objects.filter(customer=self.customer, is_active=True).count(),
            1,
        )
        customer_cart = Cart.objects.get(customer=self.customer, is_active=True)
        self.assertEqual(
            CartItem.objects.get(cart=customer_cart, food=self.food).quantity,
            2,
        )
        guest_cart = Cart.objects.get(pk=guest_id)
        self.assertFalse(guest_cart.is_active)

    def test_failed_merge_keeps_guest_cart_and_does_not_leave_extra_active_carts(self):
        guest_client = APIClient()
        created = guest_client.post('/carts/')
        guest_id = created.data['id']
        token = created.data['guest_token']
        add = guest_client.post(
            f'/carts/{guest_id}/items/',
            {'food': self.food.id, 'quantity': 2},
            format='json',
            HTTP_X_CART_TOKEN=token,
        )
        self.assertEqual(add.status_code, status.HTTP_201_CREATED)

        with patch(
            'menu.cart_merge.CartItem.objects.create',
            side_effect=RuntimeError('merge failed'),
        ):
            merge = self.client.post(
                '/carts/merge/',
                {'cart_id': str(guest_id)},
                format='json',
                HTTP_X_CART_TOKEN=token,
            )

        self.assertEqual(merge.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        guest_cart = Cart.objects.get(pk=guest_id)
        self.assertTrue(guest_cart.is_active)
        self.assertIsNone(guest_cart.customer_id)
        self.assertEqual(guest_cart.items.get().quantity, 2)
        self.assertFalse(
            Cart.objects.filter(customer=self.customer, is_active=True).exists()
        )


class ActiveCustomerCartConcurrencyTests(TransactionTestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='concurrentcart',
            email='concurrentcart@example.com',
            password='TestPass123!',
        )
        self.customer = Customer.objects.create(
            user=self.user,
            address='Concurrent Address',
        )

    def test_concurrent_current_requests_create_only_one_active_cart(self):
        barrier = Barrier(4)
        cart_ids = []
        errors = []

        def fetch_current():
            close_old_connections()
            client = APIClient()
            client.force_authenticate(user=self.user)
            try:
                barrier.wait(timeout=5)
                response = client.get('/carts/current/')
                if response.status_code != status.HTTP_200_OK:
                    errors.append(response.status_code)
                else:
                    cart_ids.append(str(response.data['id']))
            except Exception as exc:
                errors.append(exc)
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(lambda _: fetch_current(), range(4)))

        self.assertEqual(errors, [])
        self.assertEqual(len(set(cart_ids)), 1)
        self.assertEqual(
            Cart.objects.filter(customer=self.customer, is_active=True).count(),
            1,
        )

    def test_concurrent_helper_calls_return_the_same_cart(self):
        barrier = Barrier(3)
        cart_ids = []
        errors = []

        def create_cart():
            close_old_connections()
            try:
                barrier.wait(timeout=5)
                cart = get_or_create_active_customer_cart(self.customer)
                cart_ids.append(str(cart.id))
            except Exception as exc:
                errors.append(exc)
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=3) as pool:
            list(pool.map(lambda _: create_cart(), range(3)))

        self.assertEqual(errors, [])
        self.assertEqual(len(set(cart_ids)), 1)
        self.assertEqual(
            Cart.objects.filter(customer=self.customer, is_active=True).count(),
            1,
        )
