from django.test import TestCase
from rest_framework.exceptions import ValidationError

from menu.models import Cart
from menu.serializers import CartSerializer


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
        