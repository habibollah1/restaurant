from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from menu.models import Category, Comment, Food

User = get_user_model()


class CommentAPITest(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.user = User.objects.create_user(
            username="commentuser",
            email="commentuser@example.com",
            password="UserPass123!",
        )
        self.other_user = User.objects.create_user(
            username="otheruser",
            email="otheruser@example.com",
            password="UserPass123!",
        )
        self.admin = User.objects.create_user(
            username="commentadmin",
            email="commentadmin@example.com",
            password="AdminPass123!",
            is_staff=True,
            is_superuser=True,
        )

        self.category = Category.objects.create(
            name="Comment Category",
            description="Category for comment tests",
        )
        self.food = Food.objects.create(
            category=self.category,
            name="Comment Food",
            description="Food for comments",
            price="100.00",
        )
        self.other_food = Food.objects.create(
            category=self.category,
            name="Other Food",
            description="Other food for comments",
            price="80.00",
        )

        self.approved_comment = Comment.objects.create(
            food=self.food,
            user=self.user,
            name=self.user.username,
            body="Approved comment",
            status=Comment.COMMENT_STATUS_APPROVED,
        )
        self.waiting_comment = Comment.objects.create(
            food=self.food,
            user=self.user,
            name=self.user.username,
            body="Waiting comment",
            status=Comment.COMMENT_STATUS_WAITING,
        )
        self.not_approved_comment = Comment.objects.create(
            food=self.food,
            user=self.user,
            name=self.user.username,
            body="Not approved comment",
            status=Comment.COMMENT_STATUS_NOT_APPROVED,
        )

    def test_unauthenticated_user_sees_only_approved_comments(self):
        response = self.client.get(f"/foods/{self.food.id}/comments/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            response.data[0]["body"],
            "Approved comment",
        )

    def test_authenticated_regular_user_sees_only_approved_comments(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get(f"/foods/{self.food.id}/comments/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            response.data[0]["body"],
            "Approved comment",
        )

    def test_admin_can_see_all_comments(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(f"/foods/{self.food.id}/comments/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 3)
        bodies = {comment["body"] for comment in response.data}
        self.assertEqual(
            bodies,
            {"Approved comment", "Waiting comment", "Not approved comment"},
        )

    def test_unauthenticated_user_can_retrieve_approved_comment(self):
        response = self.client.get(
            f"/foods/{self.food.id}/comments/{self.approved_comment.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "a")

    def test_regular_user_cannot_retrieve_non_approved_comment(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get(
            f"/foods/{self.food.id}/comments/{self.waiting_comment.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_unauthenticated_user_cannot_retrieve_non_approved_comment(self):
        response = self.client.get(
            f"/foods/{self.food.id}/comments/{self.waiting_comment.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_admin_can_retrieve_waiting_comment(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(
            f"/foods/{self.food.id}/comments/{self.waiting_comment.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["body"], "Waiting comment")
        self.assertEqual(
            response.data["status"],
            Comment.COMMENT_STATUS_WAITING,
        )

    def test_admin_can_retrieve_not_approved_comment(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(
            f"/foods/{self.food.id}/comments/{self.not_approved_comment.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["body"], "Not approved comment")
        self.assertEqual(
            response.data["status"],
            Comment.COMMENT_STATUS_NOT_APPROVED,
        )

    def test_admin_cannot_retrieve_comment_from_another_food(self):
        other_food_comment = Comment.objects.create(
            food=self.other_food,
            user=self.user,
            name=self.user.username,
            body="Comment on other food",
            status=Comment.COMMENT_STATUS_WAITING,
        )
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(
            f"/foods/{self.food.id}/comments/{other_food_comment.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_authenticated_user_can_create_comment_with_waiting_status(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            f"/foods/{self.food.id}/comments/",
            {
                "body": "Great pizza",
                "status": Comment.COMMENT_STATUS_APPROVED,
                "name": "Ignored Name",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["body"], "Great pizza")
        self.assertEqual(response.data["status"], Comment.COMMENT_STATUS_WAITING)
        self.assertEqual(response.data["name"], "commentuser")
        self.assertEqual(
            response.data["user"],
            self.user.id,
        )
        self.assertEqual(int(response.data["food"]), self.food.id)

    def test_unauthenticated_user_cannot_create_comment(self):
        response = self.client.post(
            f"/foods/{self.food.id}/comments/",
            {
                "body": "Great pizza",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_comment_requires_body(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            f"/foods/{self.food.id}/comments/",
            {
                "name": "Ignored Name",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("body", response.data)

    def test_owner_can_update_own_comment_body(self):
        own_comment = Comment.objects.create(
            food=self.food,
            user=self.user,
            name=self.user.username,
            body="Old body",
            status=Comment.COMMENT_STATUS_WAITING,
        )
        self.client.force_authenticate(user=self.user)

        response = self.client.patch(
            f"/foods/{self.food.id}/comments/{own_comment.id}/",
            {
                "body": "Updated body",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["body"], "Updated body")
        self.assertEqual(response.data["name"], self.user.username)

        own_comment.refresh_from_db()
        self.assertEqual(own_comment.body, "Updated body")

    def test_non_owner_cannot_update_comment(self):
        own_comment = Comment.objects.create(
            food=self.food,
            user=self.other_user,
            name=self.other_user.username,
            body="Other owned comment",
            status=Comment.COMMENT_STATUS_WAITING,
        )
        self.client.force_authenticate(user=self.user)

        response = self.client.patch(
            f"/foods/{self.food.id}/comments/{own_comment.id}/",
            {
                "body": "Attempted update",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        own_comment.refresh_from_db()
        self.assertEqual(own_comment.body, "Other owned comment")

    def test_admin_can_update_comment(self):
        own_comment = Comment.objects.create(
            food=self.food,
            user=self.user,
            name=self.user.username,
            body="Admin update target",
            status=Comment.COMMENT_STATUS_WAITING,
        )
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            f"/foods/{self.food.id}/comments/{own_comment.id}/",
            {
                "body": "Updated by admin",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["body"], "Updated by admin")
        self.assertEqual(response.data["name"], self.user.username)

    def test_owner_can_delete_own_comment(self):
        own_comment = Comment.objects.create(
            food=self.food,
            user=self.user,
            name=self.user.username,
            body="Delete me",
            status=Comment.COMMENT_STATUS_WAITING,
        )
        self.client.force_authenticate(user=self.user)

        response = self.client.delete(
            f"/foods/{self.food.id}/comments/{own_comment.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(
            Comment.objects.filter(pk=own_comment.id).exists()
        )

    def test_non_owner_cannot_delete_comment(self):
        own_comment = Comment.objects.create(
            food=self.food,
            user=self.other_user,
            name=self.other_user.username,
            body="Not yours",
            status=Comment.COMMENT_STATUS_WAITING,
        )
        self.client.force_authenticate(user=self.user)

        response = self.client.delete(
            f"/foods/{self.food.id}/comments/{own_comment.id}/"
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(
            Comment.objects.filter(pk=own_comment.id).exists()
        )

    def test_reply_can_be_created_with_same_food(self):
        parent = Comment.objects.create(
            food=self.food,
            user=self.user,
            name=self.user.username,
            body="Parent comment",
            status=Comment.COMMENT_STATUS_APPROVED,
        )
        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            f"/foods/{self.food.id}/comments/",
            {
                "body": "Reply comment",
                "to": parent.id,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["to"], parent.id)
        self.assertEqual(response.data["status"], Comment.COMMENT_STATUS_WAITING)

        reply = Comment.objects.get(pk=response.data["id"])
        self.assertEqual(reply.to, parent)
        self.assertEqual(reply.food, self.food)

    def test_reply_to_comment_from_another_food_is_rejected(self):
        parent_on_other_food = Comment.objects.create(
            food=self.other_food,
            user=self.user,
            name=self.user.username,
            body="Parent on another food",
            status=Comment.COMMENT_STATUS_APPROVED,
        )
        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            f"/foods/{self.food.id}/comments/",
            {
                "body": "Invalid reply",
                "to": parent_on_other_food.id,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("to", response.data)

    def test_approved_nested_replies_are_serialized_recursively(self):
        parent = Comment.objects.create(
            food=self.food,
            user=self.user,
            name=self.user.username,
            body="Parent",
            status=Comment.COMMENT_STATUS_APPROVED,
        )
        child = Comment.objects.create(
            food=self.food,
            user=self.user,
            name=self.user.username,
            body="Child",
            status=Comment.COMMENT_STATUS_APPROVED,
            to=parent,
        )
        Comment.objects.create(
            food=self.food,
            user=self.user,
            name=self.user.username,
            body="Grandchild",
            status=Comment.COMMENT_STATUS_APPROVED,
            to=child,
        )

        response = self.client.get(f"/foods/{self.food.id}/comments/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        parent_response = next(
            item for item in response.data
            if item["body"] == "Parent"
        )

        self.assertEqual(len(parent_response["replies"]), 1)
        self.assertEqual(parent_response["replies"][0]["body"], "Child")
        self.assertEqual(parent_response["replies"][0]["user"], self.user.id)
        self.assertEqual(
            parent_response["replies"][0]["replies"][0]["body"],
            "Grandchild",
        )
''