from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from menu.models import Cart, CartItem, Category, Customer, Food


class GuestCartMergeAPITest(TestCase):
    def setUp(self):
        self.client = APIClient()
        User = get_user_model()
        self.user = User.objects.create_user(
            username='mergeuser',
            email='merge@example.com',
            password='TestPass123!',
        )
        self.customer = Customer.objects.create(
            user=self.user,
            address='Merge Address',
        )
        self.other_user = User.objects.create_user(
            username='otheruser',
            email='other@example.com',
            password='TestPass123!',
        )
        self.other_customer = Customer.objects.create(
            user=self.other_user,
            address='Other Address',
        )
        self.category = Category.objects.create(
            name='Kebab',
            description='Kebab category',
        )
        self.kebab = Food.objects.create(
            category=self.category,
            name='Koobideh',
            description='Kebab',
            price='100.00',
        )
        self.doogh = Food.objects.create(
            category=self.category,
            name='Doogh',
            description='Drink',
            price='40.00',
        )

    def create_guest_cart(self, items):
        self.client.force_authenticate(user=None)
        cart_response = self.client.post('/carts/')
        cart_id = cart_response.data['id']
        token = cart_response.data['guest_token']
        for food, quantity in items:
            response = self.client.post(
                f'/carts/{cart_id}/items/',
                {'food': food.id, 'quantity': quantity},
                HTTP_X_CART_TOKEN=token,
            )
            self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        return cart_id, token

    def merge(self, token, cart_id=None, user=None):
        self.client.force_authenticate(user=user or self.user)
        payload = {}
        if cart_id is not None:
            payload['cart_id'] = str(cart_id)
        headers = {}
        if token is not None:
            headers['HTTP_X_CART_TOKEN'] = token
        return self.client.post('/carts/merge/', payload, format='json', **headers)

    def test_guest_items_move_into_empty_customer_cart(self):
        cart_id, token = self.create_guest_cart([(self.kebab, 2), (self.doogh, 1)])

        response = self.merge(token, cart_id)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['merged'])
        self.assertFalse(response.data['already_merged'])

        customer_cart = Cart.objects.get(customer=self.customer, is_active=True)
        quantities = {
            item.food_id: item.quantity
            for item in customer_cart.items.all()
        }
        self.assertEqual(quantities[self.kebab.id], 2)
        self.assertEqual(quantities[self.doogh.id], 1)
        self.assertEqual(
            Decimal(response.data['cart']['subtotal']),
            Decimal('240.00'),
        )

        guest_cart = Cart.objects.get(pk=cart_id)
        self.assertFalse(guest_cart.is_active)
        self.assertEqual(guest_cart.customer_id, self.customer.id)
        self.assertFalse(guest_cart.items.exists())

    def test_overlapping_food_quantities_are_added(self):
        customer_cart = Cart.objects.create(customer=self.customer, is_active=True)
        CartItem.objects.create(cart=customer_cart, food=self.kebab, quantity=1)
        cart_id, token = self.create_guest_cart([(self.kebab, 2), (self.doogh, 3)])

        response = self.merge(token, cart_id)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        customer_cart.refresh_from_db()
        self.assertEqual(
            CartItem.objects.get(cart=customer_cart, food=self.kebab).quantity,
            3,
        )
        self.assertEqual(
            CartItem.objects.get(cart=customer_cart, food=self.doogh).quantity,
            3,
        )
        self.assertEqual(customer_cart.items.count(), 2)

    def test_repeated_merge_does_not_increase_quantity_again(self):
        cart_id, token = self.create_guest_cart([(self.kebab, 2)])

        first = self.merge(token, cart_id)
        second = self.merge(token, cart_id)

        self.assertEqual(first.status_code, status.HTTP_200_OK)
        self.assertEqual(second.status_code, status.HTTP_200_OK)
        self.assertTrue(second.data['already_merged'])
        self.assertFalse(second.data['merged'])

        customer_cart = Cart.objects.get(customer=self.customer, is_active=True)
        self.assertEqual(
            CartItem.objects.get(cart=customer_cart, food=self.kebab).quantity,
            2,
        )

    def test_cart_id_without_matching_token_cannot_claim_guest_cart(self):
        cart_id, token = self.create_guest_cart([(self.kebab, 1)])
        other_id, other_token = self.create_guest_cart([(self.doogh, 1)])

        response = self.merge(other_token, cart_id)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        guest_cart = Cart.objects.get(pk=cart_id)
        self.assertTrue(guest_cart.is_active)
        self.assertIsNone(guest_cart.customer_id)
        self.assertEqual(guest_cart.items.get().quantity, 1)
        self.assertTrue(Cart.objects.get(pk=other_id).is_active)
        self.assertFalse(
            Cart.objects.filter(customer=self.customer, is_active=True).exists()
        )

    def test_merge_requires_guest_token(self):
        cart_id, _token = self.create_guest_cart([(self.kebab, 1)])

        response = self.merge(None, cart_id)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(Cart.objects.get(pk=cart_id).is_active)

    def test_guest_cannot_merge_without_login(self):
        cart_id, token = self.create_guest_cart([(self.kebab, 1)])

        response = self.client.post(
            '/carts/merge/',
            {'cart_id': str(cart_id)},
            format='json',
            HTTP_X_CART_TOKEN=token,
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertTrue(Cart.objects.get(pk=cart_id).is_active)

    def test_other_user_cannot_replay_merged_guest_token(self):
        cart_id, token = self.create_guest_cart([(self.kebab, 2)])
        self.merge(token, cart_id)

        response = self.merge(token, cart_id, user=self.other_user)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertFalse(
            CartItem.objects.filter(
                cart__customer=self.other_customer,
                food=self.kebab,
            ).exists()
        )

    def test_unavailable_food_is_skipped_and_reported(self):
        cart_id, token = self.create_guest_cart([(self.kebab, 1), (self.doogh, 2)])

        def orderable(food):
            return food is not None and food.id != self.doogh.id

        with patch('menu.cart_merge.food_is_orderable', side_effect=orderable):
            response = self.merge(token, cart_id)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['notices']), 1)
        self.assertEqual(response.data['notices'][0]['code'], 'unavailable')
        self.assertIn('Doogh', response.data['notices'][0]['message'])

        customer_cart = Cart.objects.get(customer=self.customer, is_active=True)
        self.assertEqual(customer_cart.items.count(), 1)
        self.assertEqual(customer_cart.items.get().food_id, self.kebab.id)

    def test_merged_prices_come_from_current_food_price(self):
        cart_id, token = self.create_guest_cart([(self.kebab, 2)])
        self.kebab.refresh_from_db()
        self.kebab.discount_percent = Decimal('10.00')
        self.kebab.save()

        response = self.merge(token, cart_id)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            Decimal(response.data['cart']['items'][0]['food']['final_price']),
            Decimal('90.00'),
        )
        self.assertEqual(
            Decimal(response.data['cart']['subtotal']),
            Decimal('180.00'),
        )

    def test_failed_merge_leaves_guest_cart_unchanged(self):
        cart_id, token = self.create_guest_cart([(self.kebab, 2)])

        with patch(
            'menu.cart_merge.CartItem.objects.create',
            side_effect=RuntimeError('merge failed'),
        ):
            with self.assertRaises(RuntimeError):
                self.merge(token, cart_id)

        guest_cart = Cart.objects.get(pk=cart_id)
        self.assertTrue(guest_cart.is_active)
        self.assertIsNone(guest_cart.customer_id)
        self.assertEqual(guest_cart.items.get().quantity, 2)
        self.assertFalse(
            CartItem.objects.filter(cart__customer=self.customer).exists()
        )
