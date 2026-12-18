from rest_framework import generics

from quiz_app.models import Quiz
from quiz_app.api.serializers import QuizSerializer


class QuizListView(generics.ListAPIView):
    """View to list quizzes owned by the authenticated user, including their associated questions."""

    queryset = Quiz.objects.all()
    serializer_class = QuizSerializer

    def get_queryset(self):
        """Override the default queryset to filter quizzes by the authenticated user."""
        queryset = super().get_queryset()
        user = self.request.user

        return queryset.filter(owner=user)
