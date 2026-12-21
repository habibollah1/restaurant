from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from menu.models import Category, Comment, Food

User = get_user_model()


class CommentInvalidFoodIdTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="invalidfooduser",
            email="invalidfooduser@example.com",
            password="UserPass123!",
        )
        self.admin = User.objects.create_user(
            username="invalidfoodadmin",
            email="invalidfoodadmin@example.com",
            password="AdminPass123!",
            is_staff=True,
            is_superuser=True,
        )
        self.category = Category.objects.create(
            name="Invalid Food Category",
            description="Category for invalid food id tests",
        )
        self.food = Food.objects.create(
            category=self.category,
            name="Invalid Food Target",
            description="Food for invalid id tests",
            price="30.00",
        )
        self.approved_comment = Comment.objects.create(
            food=self.food,
            user=self.user,
            name=self.user.username,
            body="Approved comment",
            status=Comment.COMMENT_STATUS_APPROVED,
        )

    def test_unauthenticated_non_numeric_food_id_returns_bad_request(self):
        response = self.client.get("/foods/not-an-id/comments/")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertNotEqual(
            response.status_code,
            status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
        self.assertIn("food_pk", response.data)

    def test_unauthenticated_missing_numeric_food_id_returns_not_found(self):
        response = self.client.get("/foods/99999999/comments/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_valid_food_id_with_comments_returns_ok(self):
        response = self.client.get(f"/foods/{self.food.id}/comments/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["body"], "Approved comment")

    def test_valid_food_id_without_comments_returns_empty_list(self):
        empty_food = Food.objects.create(
            category=self.category,
            name="Food Without Comments",
            description="No comments yet",
            price="40.00",
        )

        response = self.client.get(f"/foods/{empty_food.id}/comments/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, [])

    def test_authenticated_user_non_numeric_food_id_returns_bad_request(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get("/foods/not-an-id/comments/")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("food_pk", response.data)

    def test_admin_missing_numeric_food_id_returns_not_found(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get("/foods/99999999/comments/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_unauthenticated_non_numeric_food_id_detail_returns_bad_request(self):
        response = self.client.get(
            f"/foods/not-an-id/comments/{self.approved_comment.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("food_pk", response.data)

    def test_authenticated_create_on_missing_food_returns_not_found(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            "/foods/99999999/comments/",
            {"body": "Should not be created"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertFalse(
            Comment.objects.filter(body="Should not be created").exists()
        )

    def test_unauthenticated_create_on_invalid_food_id_still_requires_auth(self):
        response = self.client.post(
            "/foods/not-an-id/comments/",
            {"body": "Should not be created"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
