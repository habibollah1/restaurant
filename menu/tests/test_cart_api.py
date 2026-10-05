from decimal import Decimal

from django.test import TestCase
from rest_framework.test import APIClient

from menu.models import Cart, CartItem, Food, Category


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