from rest_framework import viewsets

from quiz_app.models import Quiz
from quiz_app.api.serializers import QuizSerializer


class QuizViewSet(viewsets.ModelViewSet):
    """ViewSet for managing quizzes, allowing users to perform CRUD operations on their quizzes."""

    queryset = Quiz.objects.all()
    serializer_class = QuizSerializer

    def get_queryset(self):
        """Override the default queryset to filter quizzes by the authenticated user."""
        queryset = super().get_queryset()
        user = self.request.user

        return queryset.filter(owner=user)
