from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import serializers, status
from rest_framework.test import APITestCase

from quiz_app.models import Quiz, Question

User = get_user_model()


class QuizListTests(APITestCase):
    """Test case for the QuizListView API endpoint."""

    def setUp(self):
        """Set up the test case by creating two users and authenticating the client with user1."""
        self.url = reverse("quiz-list")
        self.user1 = User.objects.create_user(
            username="testuser1",
            email="testuser1@mail.com",
            password="passwordUser1",
        )
        self.user2 = User.objects.create_user(
            username="testuser2",
            email="testuser2@mail.com",
            password="passwordUser2",
        )

        self.quiz = Quiz.objects.create(
            owner=self.user1,
            title="Quiz Title",
            description="Quiz Description",
            video_url="https://www.youtube.com/watch?v=example",
        )

        self.question = Question.objects.create(
            quiz=self.quiz,
            question_title="Question Title",
            question_options=["Option A", "Option B", "Option C", "Option D"],
            answer="Option C",
        )

        self.client.force_authenticate(user=self.user1)

    def test_list_quizzes_200_success(self):
        """Ensure we can list quizzes and their associated questions successfully."""

        response = self.client.get(self.url)

        timestamp_field = serializers.DateTimeField()

        expected_response = [
            {
                "id": self.quiz.id,
                "title": "Quiz Title",
                "description": "Quiz Description",
                "created_at": timestamp_field.to_representation(self.quiz.created_at),
                "updated_at": timestamp_field.to_representation(self.quiz.updated_at),
                "video_url": "https://www.youtube.com/watch?v=example",
                "questions": [
                    {
                        "id": self.question.id,
                        "question_title": "Question Title",
                        "question_options": ["Option A", "Option B", "Option C", "Option D"],
                        "answer": "Option C",
                    }
                ],
            }
        ]

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data, expected_response)

    def test_list_quizzes_200_success_only_returns_own_quizzes(self):
        """Ensure that only quizzes owned by the authenticated user are returned."""
        Quiz.objects.create(
            owner=self.user2,
            title="Other Quiz Title",
            description="Other Quiz Description",
            video_url="https://www.youtube.com/watch?v=example2",
        )

        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["id"], self.quiz.id)

    def test_list_quizzes_401_fail_not_authenticated(self):
        """Ensure returns a 401 error if the user is not authenticated."""
        self.client.force_authenticate(user=None)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
