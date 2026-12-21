from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from menu.models import Category, Comment, Food

User = get_user_model()


class FoodCommentErrorResponseTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="erroruser",
            email="erroruser@example.com",
            password="UserPass123!",
        )
        self.other_user = User.objects.create_user(
            username="errorother",
            email="errorother@example.com",
            password="UserPass123!",
        )
        self.admin = User.objects.create_user(
            username="erroradmin",
            email="erroradmin@example.com",
            password="AdminPass123!",
            is_staff=True,
            is_superuser=True,
        )
        self.category = Category.objects.create(
            name="Error Category",
            description="Category for error tests",
        )
        self.food = Food.objects.create(
            category=self.category,
            name="Error Food",
            description="Food for error tests",
            price="25.00",
        )
        self.comment = Comment.objects.create(
            food=self.food,
            user=self.user,
            name=self.user.username,
            body="Visible comment",
            status=Comment.COMMENT_STATUS_APPROVED,
        )

    def test_food_detail_non_numeric_id_returns_not_found(self):
        response = self.client.get("/foods/not-an-id/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn("detail", response.data)

    def test_food_detail_missing_numeric_id_returns_not_found(self):
        response = self.client.get("/foods/99999999/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn("detail", response.data)

    def test_food_detail_valid_id_returns_ok(self):
        response = self.client.get(f"/foods/{self.food.id}/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["name"], "Error Food")

    def test_comment_detail_non_numeric_id_returns_not_found(self):
        response = self.client.get(
            f"/foods/{self.food.id}/comments/not-an-id/"
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_comment_detail_missing_id_returns_not_found(self):
        response = self.client.get(
            f"/foods/{self.food.id}/comments/99999999/"
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_comment_detail_on_missing_food_returns_not_found(self):
        response = self.client.get(
            f"/foods/99999999/comments/{self.comment.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_authenticated_comment_create_rejects_invalid_reply_target(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            f"/foods/{self.food.id}/comments/",
            {"body": "Reply", "to": "abc"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("to", response.data)

    def test_authenticated_comment_create_rejects_malformed_json(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            f"/foods/{self.food.id}/comments/",
            data="{bad",
            content_type="application/json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unauthenticated_food_create_returns_unauthorized(self):
        response = self.client.post(
            "/foods/",
            {
                "category": self.category.id,
                "name": "Nope",
                "description": "Nope",
                "price": "11.00",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_non_staff_food_update_returns_forbidden(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.patch(
            f"/foods/{self.food.id}/",
            {"price": "30.00"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.food.refresh_from_db()
        self.assertEqual(str(self.food.price), "25.00")

    def test_admin_food_create_rejects_invalid_category(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            "/foods/",
            {
                "category": "abc",
                "name": "Bad category",
                "description": "Bad",
                "price": "11.00",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("category", response.data)

    def test_admin_food_update_missing_id_returns_not_found(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            "/foods/99999999/",
            {"price": "30.00"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_non_owner_comment_update_returns_not_found(self):
        self.client.force_authenticate(user=self.other_user)

        response = self.client.patch(
            f"/foods/{self.food.id}/comments/{self.comment.id}/",
            {"body": "Hijack"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.comment.refresh_from_db()
        self.assertEqual(self.comment.body, "Visible comment")

    def test_unauthenticated_comment_update_returns_unauthorized(self):
        response = self.client.patch(
            f"/foods/{self.food.id}/comments/{self.comment.id}/",
            {"body": "Nope"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
