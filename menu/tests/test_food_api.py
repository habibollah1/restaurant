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

class FoodFilteringSearchOrderingPaginationAPITest(TestCase):
    def setUp(self):
        self.client = APIClient()

        self.admin = User.objects.create_user(
            username="foodfilteradmin",
            email="foodfilteradmin@example.com",
            password="AdminPass123!",
            is_staff=True,
            is_superuser=True,
        )

        self.default_category = Category.objects.create(
            name="Pizza",
            description="Pizza category",
        )
        self.drinks_category = Category.objects.create(
            name="Drinks",
            description="Drinks category",
        )

        self.pizza = Food.objects.create(
            category=self.default_category,
            name="Margherita Pizza",
            description="Classic pizza",
            price=Decimal("100.00"),
            discount_percent=Decimal("10.00"),
        )

        self.cheap_drink = Food.objects.create(
            category=self.drinks_category,
            name="Cheap Tea",
            description="Cold drink",
            price=Decimal("5.00"),
        )

        self.expensive_drink = Food.objects.create(
            category=self.drinks_category,
            name="Premium Soda",
            description="Premium drink",
            price=Decimal("150.00"),
        )

        self.pepperoni = Food.objects.create(
            category=self.default_category,
            name="Pepperoni Pizza",
            description="Pepperoni",
            price=Decimal("120.00"),
        )

    def test_list_foods_can_filter_by_price(self):
        response = self.client.get("/foods/?price=5.00")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["name"],
            "Cheap Tea",
        )

    def test_list_foods_can_filter_by_combined_category_and_price(self):
        response = self.client.get(
            f"/foods/?category={self.drinks_category.id}&price=150.00"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["name"],
            "Premium Soda",
        )

    def test_list_foods_invalid_price_filter_returns_bad_request(self):
        response = self.client.get("/foods/?price=not-a-number")
        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertIn("price", response.data)

    def test_list_foods_invalid_category_filter_returns_bad_request(self):
        response = self.client.get("/foods/?category=9999")
        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertIn("category", response.data)

    def test_list_foods_can_search_by_category_name(self):
        response = self.client.get("/foods/?search=Drinks")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)
        self.assertTrue(
            all(
                item["category_name"] == "Drinks"
                for item in response.data["results"]
            )
        )

    def test_list_foods_search_is_case_insensitive(self):
        response = self.client.get("/foods/?search=pepperoni")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(response.data["count"], 1)
        self.assertTrue(
            any(
                "Pepperoni" in item["name"]
                for item in response.data["results"]
            )
        )

    def test_list_foods_search_without_match_returns_empty(self):
        response = self.client.get("/foods/?search=NoMatchFood")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 0)
        self.assertEqual(response.data["results"], [])

    def test_list_foods_empty_search_returns_all_foods(self):
        response = self.client.get("/foods/?search=")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(
            response.data["count"],
            4,
        )

    def test_list_foods_can_order_by_price_ascending(self):
        response = self.client.get("/foods/?ordering=price")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        prices = [
            Decimal(str(item["price"]))
            for item in response.data["results"]
        ]
        self.assertEqual(prices, sorted(prices))

    def test_list_foods_can_order_by_price_descending(self):
        response = self.client.get("/foods/?ordering=-price")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        prices = [
            Decimal(str(item["price"]))
            for item in response.data["results"]
        ]
        self.assertEqual(prices, sorted(prices, reverse=True))

    def test_list_foods_can_order_by_name_ascending(self):
        response = self.client.get("/foods/?ordering=name")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        names = [
            item["name"]
            for item in response.data["results"]
        ]
        self.assertEqual(names, sorted(names))

    def test_list_foods_invalid_ordering_returns_original_result(self):
        response = self.client.get("/foods/?ordering=unsupported_field")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(
            response.data["count"],
            4,
        )

    def test_list_foods_default_pagination_returns_first_page(self):
        Food.objects.create(
            category=self.default_category,
            name="Bulk Food 1",
            description="Bulk",
            price=Decimal("1.00"),
        )
        Food.objects.create(
            category=self.default_category,
            name="Bulk Food 2",
            description="Bulk",
            price=Decimal("2.00"),
        )
        Food.objects.create(
            category=self.default_category,
            name="Bulk Food 3",
            description="Bulk",
            price=Decimal("3.00"),
        )
        Food.objects.create(
            category=self.default_category,
            name="Bulk Food 4",
            description="Bulk",
            price=Decimal("4.00"),
        )
        Food.objects.create(
            category=self.default_category,
            name="Bulk Food 5",
            description="Bulk",
            price=Decimal("5.00"),
        )
        Food.objects.create(
            category=self.default_category,
            name="Bulk Food 6",
            description="Bulk",
            price=Decimal("6.00"),
        )
        Food.objects.create(
            category=self.default_category,
            name="Bulk Food 7",
            description="Bulk",
            price=Decimal("7.00"),
        )
        Food.objects.create(
            category=self.default_category,
            name="Bulk Food 8",
            description="Bulk",
            price=Decimal("8.00"),
        )
        Food.objects.create(
            category=self.default_category,
            name="Bulk Food 9",
            description="Bulk",
            price=Decimal("9.00"),
        )

        response = self.client.get("/foods/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 13)
        self.assertEqual(len(response.data["results"]), 10)
        self.assertIsNotNone(response.data["next"])
        self.assertIsNone(response.data["previous"])

    def test_list_foods_second_page_returns_remaining_foods(self):
        Food.objects.create(
            category=self.default_category,
            name="Bulk Food 1",
            description="Bulk",
            price=Decimal("1.00"),
        )
        Food.objects.create(
            category=self.default_category,
            name="Bulk Food 2",
            description="Bulk",
            price=Decimal("2.00"),
        )
        Food.objects.create(
            category=self.default_category,
            name="Bulk Food 3",
            description="Bulk",
            price=Decimal("3.00"),
        )
        Food.objects.create(
            category=self.default_category,
            name="Bulk Food 4",
            description="Bulk",
            price=Decimal("4.00"),
        )
        Food.objects.create(
            category=self.default_category,
            name="Bulk Food 5",
            description="Bulk",
            price=Decimal("5.00"),
        )
        Food.objects.create(
            category=self.default_category,
            name="Bulk Food 6",
            description="Bulk",
            price=Decimal("6.00"),
        )
        Food.objects.create(
            category=self.default_category,
            name="Bulk Food 7",
            description="Bulk",
            price=Decimal("7.00"),
        )
        Food.objects.create(
            category=self.default_category,
            name="Bulk Food 8",
            description="Bulk",
            price=Decimal("8.00"),
        )
        Food.objects.create(
            category=self.default_category,
            name="Bulk Food 9",
            description="Bulk",
            price=Decimal("9.00"),
        )

        response = self.client.get("/foods/?page=2")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 13)
        self.assertEqual(len(response.data["results"]), 3)
        self.assertIsNone(response.data["next"])
        self.assertIsNotNone(response.data["previous"])
