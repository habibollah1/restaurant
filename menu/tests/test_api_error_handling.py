from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.test import APIClient

from menu.models import Category, Comment, Food
from menu.views import CommentViewSet

User = get_user_model()

SENSITIVE_MARKERS = (
    "Traceback",
    "RuntimeError",
    "sensitive-internal-boom",
    "menu/views.py",
    "menu\\views.py",
    "SECRET_KEY",
    "DJANGO_SECRET_KEY",
    "Authorization",
)


class APIErrorHandlingTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="apierroruser",
            email="apierroruser@example.com",
            password="UserPass123!",
        )
        self.category = Category.objects.create(name="API Error Category")
        self.food = Food.objects.create(
            category=self.category,
            name="API Error Food",
            description="Food for API error tests",
            price="18.00",
        )
        Comment.objects.create(
            food=self.food,
            user=self.user,
            name=self.user.username,
            body="Approved",
            status=Comment.COMMENT_STATUS_APPROVED,
        )

    def _assert_no_sensitive_leak(self, response):
        content = response.content.decode("utf-8", errors="replace")
        for marker in SENSITIVE_MARKERS:
            self.assertNotIn(marker, content)

    def test_bad_request_returns_json_without_traceback(self):
        response = self.client.get("/foods/not-an-id/comments/")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("food_pk", response.data)
        self._assert_no_sensitive_leak(response)

    def test_unauthorized_returns_json_without_traceback(self):
        response = self.client.post(
            f"/foods/{self.food.id}/comments/",
            {"body": "Nope"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertIn("detail", response.data)
        self._assert_no_sensitive_leak(response)

    def test_forbidden_returns_json_without_traceback(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.patch(
            f"/foods/{self.food.id}/",
            {"price": "20.00"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertIn("detail", response.data)
        self._assert_no_sensitive_leak(response)

    def test_not_found_returns_json_without_traceback(self):
        response = self.client.get("/foods/99999999/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn("detail", response.data)
        self._assert_no_sensitive_leak(response)

    @override_settings(DEBUG=False, ALLOWED_HOSTS=["testserver"])
    def test_production_unhandled_error_returns_generic_json(self):
        self.client.raise_request_exception = False
        with patch.object(
            CommentViewSet,
            "list",
            side_effect=RuntimeError("sensitive-internal-boom"),
        ):
            with self.assertLogs("config.errors", level="ERROR") as captured:
                response = self.client.get(f"/foods/{self.food.id}/comments/")

        self.assertEqual(
            response.status_code,
            status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
        self.assertEqual(response["Content-Type"], "application/json")
        self.assertEqual(response.json(), {"detail": "A server error occurred."})
        self._assert_no_sensitive_leak(response)
        self.assertTrue(
            any("Unhandled exception" in message for message in captured.output)
        )
        self.assertTrue(
            any("sensitive-internal-boom" in message for message in captured.output)
        )

    @override_settings(DEBUG=False, ALLOWED_HOSTS=["testserver"])
    def test_production_error_logs_do_not_include_auth_header(self):
        self.client.raise_request_exception = False
        self.client.force_authenticate(user=self.user)
        with patch.object(
            CommentViewSet,
            "list",
            side_effect=RuntimeError("sensitive-internal-boom"),
        ):
            with self.assertLogs("config.errors", level="ERROR") as captured:
                response = self.client.get(
                    f"/foods/{self.food.id}/comments/",
                    HTTP_AUTHORIZATION="JWT super-secret-access-token",
                )

        self.assertEqual(
            response.status_code,
            status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
        joined = "\n".join(captured.output)
        self.assertNotIn("super-secret-access-token", joined)
        self.assertNotIn("JWT super-secret-access-token", joined)
        self._assert_no_sensitive_leak(response)

    @override_settings(DEBUG=False, ALLOWED_HOSTS=["testserver"])
    def test_production_predicted_errors_remain_json(self):
        bad_request = self.client.get("/foods/not-an-id/comments/")
        unauthorized = self.client.post(
            f"/foods/{self.food.id}/comments/",
            {"body": "Nope"},
            format="json",
        )
        missing = self.client.get("/foods/99999999/")

        self.client.force_authenticate(user=self.user)
        forbidden = self.client.patch(
            f"/foods/{self.food.id}/",
            {"price": "20.00"},
            format="json",
        )

        self.assertEqual(bad_request.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(unauthorized.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(forbidden.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(missing.status_code, status.HTTP_404_NOT_FOUND)

        for response in (bad_request, unauthorized, forbidden, missing):
            self.assertIn("application/json", response["Content-Type"])
            self._assert_no_sensitive_leak(response)

    @override_settings(DEBUG=False, ALLOWED_HOSTS=["testserver"])
    def test_production_unknown_api_path_returns_json_not_found(self):
        response = self.client.get("/this-route-does-not-exist/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(response["Content-Type"], "application/json")
        self.assertEqual(response.json(), {"detail": "Not found."})
        self._assert_no_sensitive_leak(response)
