from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from menu.models import Category, Food

User = get_user_model()


class FoodAPITest(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.admin = User.objects.create_user(
            username="foodadmin",
            email="foodadmin@example.com",
            password="AdminPass123!",
            is_staff=True,
            is_superuser=True,
        )

        self.user = User.objects.create_user(
            username="fooduser",
            email="fooduser@example.com",
            password="UserPass123!",
        )

        self.category = Category.objects.create(
            name="Pizza",
            description="Pizza category",
        )

        self.other_category = Category.objects.create(
            name="Drinks",
            description="Drinks category",
        )

        self.food = Food.objects.create(
            category=self.category,
            name="Margherita Pizza",
            description="Classic pizza",
            price=Decimal("100.00"),
            discount_percent=Decimal("10.00"),
        )

    def test_unauthenticated_user_can_list_foods(self):
        response = self.client.get("/foods/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["name"],
            "Margherita Pizza",
        )

    def test_unauthenticated_user_can_retrieve_food_detail(self):
        response = self.client.get(f"/foods/{self.food.id}/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["name"], "Margherita Pizza")
        self.assertEqual(response.data["category"]["name"], "Pizza")

    def test_authenticated_non_staff_user_cannot_create_food(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            "/foods/",
            {
                "category": self.category.id,
                "name": "New Food",
                "description": "New food",
                "price": "50.00",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_create_food(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            "/foods/",
            {
                "category": self.category.id,
                "name": "Pepperoni Pizza",
                "description": "Pepperoni pizza",
                "price": "120.00",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["name"], "Pepperoni Pizza")
        self.assertEqual(response.data["category"], self.category.id)
        self.assertEqual(response.data["price"], "120.00")

    def test_admin_create_food_requires_name(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            "/foods/",
            {
                "category": self.category.id,
                "description": "Missing name",
                "price": "50.00",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data)

    def test_admin_can_update_food_price(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            f"/foods/{self.food.id}/",
            {
                "price": "200.00",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.food.refresh_from_db()

        self.assertEqual(self.food.price, Decimal("200.00"))
        self.assertEqual(self.food.final_price, Decimal("180.00"))

    def test_admin_can_delete_food(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.delete(f"/foods/{self.food.id}/")

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(
            Food.objects.filter(pk=self.food.id).exists()
        )

    def test_list_foods_can_filter_by_category(self):
        Food.objects.create(
            category=self.other_category,
            name="Cola",
            description="Cold drink",
            price=Decimal("5.00"),
        )

        response = self.client.get(
            f"/foods/?category={self.other_category.id}"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["name"],
            "Cola",
        )

    def test_list_foods_can_search_by_name(self):
        Food.objects.create(
            category=self.category,
            name="Pepperoni Pizza",
            description="Pepperoni",
            price=Decimal("120.00"),
        )

        response = self.client.get("/foods/?search=Pepperoni")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(response.data["count"], 1)
        self.assertTrue(
            any(
                "Pepperoni" in item["name"]
                for item in response.data["results"]
            )
        )


class CategoryAPITest(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.admin = User.objects.create_user(
            username="categoryadmin",
            email="categoryadmin@example.com",
            password="AdminPass123!",
            is_staff=True,
            is_superuser=True,
        )

        self.category = Category.objects.create(
            name="Pizza",
            description="Pizza category",
        )

    def test_unauthenticated_user_can_list_categories(self):
        response = self.client.get("/categories/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)
        self.assertGreaterEqual(len(response.data), 1)

    def test_unauthenticated_user_can_retrieve_category(self):
        response = self.client.get(f"/categories/{self.category.id}/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["name"], "Pizza")
        self.assertEqual(response.data["slug"], "pizza")

    def test_admin_can_create_category(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            "/categories/",
            {
                "name": "Desserts",
                "description": "Sweet desserts",
                "featured": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["name"], "Desserts")
        self.assertEqual(response.data["slug"], "desserts")
        self.assertEqual(response.data["foods_count"], 0)

    def test_admin_can_update_category(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            f"/categories/{self.category.id}/",
            {
                "name": "Italian Pizza",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.category.refresh_from_db()

        self.assertEqual(self.category.name, "Italian Pizza")
        self.assertEqual(self.category.slug, "italian-pizza")

    def test_admin_can_delete_empty_category(self):
        self.client.force_authenticate(user=self.admin)

        category = Category.objects.create(
            name="Drinks",
            description="Drinks category",
        )

        response = self.client.delete(f"/categories/{category.id}/")

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(
            Category.objects.filter(pk=category.id).exists()
        )

    def test_admin_cannot_delete_category_with_foods(self):
        self.client.force_authenticate(user=self.admin)

        category_with_food = Category.objects.create(
            name="Drinks",
            description="Drinks category",
        )
        Food.objects.create(
            category=category_with_food,
            name="Cola",
            description="Cold drink",
            price=Decimal("5.00"),
        )

        response = self.client.delete(
            f"/categories/{category_with_food.id}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_409_CONFLICT,
        )
        self.assertIn("error", response.data)
        self.assertTrue(
            Category.objects.filter(pk=category_with_food.id).exists()
        )
''