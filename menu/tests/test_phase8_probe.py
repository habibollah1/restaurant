from django.contrib.auth import get_user_model
from django.test import TestCase
from decimal import Decimal
from rest_framework import status
from rest_framework.test import APIClient
from menu.models import Category, Food

User = get_user_model()


class Phase8ProbeTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.category = Category.objects.create(name="Pizza")
        self.other = Category.objects.create(name="Drinks")
        self.food = Food.objects.create(category=self.category, name="Pizza Food", description="x", price="100.00", discount_percent=0)
        Food.objects.create(category=self.other, name="Drink Food", description="y", price="5.00", discount_percent=0)

    def test_probe(self):
        for q in ["/foods/?price=5.00", "/foods/?price=abc", "/foods/?ordering=price", "/foods/?ordering=-price", "/foods/?ordering=unsupported_field", "/foods/?search=pizza", "/foods/?search=PIZZA", "/foods/?search=drinks", "/foods/?search=NoMatch", "/foods/?search=", "/foods/?category=9999"]:
            resp = self.client.get(q)
            print(f"PROBE {q} -> {resp.status_code} count={getattr(resp.data, 'get', lambda x: None)('count') if hasattr(resp,'data') else None}")
            if hasattr(resp, 'data') and 'results' in resp.data:
                print('   results_names:', [x['name'] for x in resp.data['results']])
            elif hasattr(resp, 'data'):
                print('   data:', resp.data)
