from django.contrib.auth import get_user_model
from django.test import SimpleTestCase
from django.urls import reverse
from rest_framework import serializers, status
from rest_framework.exceptions import ValidationError
from rest_framework.test import APITestCase

from quiz_app.api.services import normalize_youtube_url
from quiz_app.models import Quiz, Question

User = get_user_model()


class NormalizeYoutubeURLTests(SimpleTestCase):
    """Test case for the normalize_youtube_url function to ensure it correctly normalizes various YouTube URL formats."""

    def test_valid_urls(self):
        """Ensure that various valid YouTube URL formats are normalized to a standard format."""
        video_id = "abcdef12345"
        expected_url = f"https://www.youtube.com/watch?v={video_id}"
        urls = [
            f"https://youtu.be/{video_id}",
            f"https://m.youtube.com/watch?v={video_id}&t=5",
            f"https://www.youtube.com/shorts/{video_id}",
        ]

        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(normalize_youtube_url(url), expected_url)

    def test_invalid_urls(self):
        """Ensure that invalid YouTube URLs raise a ValueError when passed to the normalize_youtube_url function."""
        urls = ["https://youtu.be/short", "https://example.com/watch?v=abcdef12345"]

        for url in urls:
            with self.subTest(url=url):
                with self.assertRaises(ValidationError):
                    normalize_youtube_url(url)
