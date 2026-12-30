import json
import logging
import os
import re
import tempfile
import uuid
from urllib.parse import parse_qs, urlparse

from django.conf import settings

from rest_framework.exceptions import APIException, ValidationError

from google import genai
import whisper
import yt_dlp

logger = logging.getLogger(__name__)

VIDEO_ID_RE = re.compile(r"[A-Za-z0-9_-]{11}")

QUIZ_PROMPT = """
                Based on the following transcript, generate a quiz in valid JSON format. The quiz must follow this exact structure:
                {{
                    "title": "Create a concise quiz title based on the topic of the transcript.",
                    "description": "Summarize the transcript in no more than 150 characters. Do not include any quiz questions or answers.",
                    "questions": [
                        {{
                            "question_title": "The question goes here.",
                            "question_options": ["Option A", "Option B", "Option C", "Option D"],
                            "answer": "The correct answer from the above options"
                        }},
                        ...
                        (exactly 10 questions)
                    ]
                }}

                Requirements:
                - Each question must have exactly 4 distinct answer options.
                - Only one correct answer is allowed per question, and it must be present in 'question_options'.
                - The output must be valid JSON and parsable as-is (e.g., using Python's json.loads).
                - Do not include explanations, comments, or any text outside the JSON.

                Use this transcript: {transcript}
                """


def extract_video_id(url):
    """Return the video ID found in the URL or None."""
    parsed = urlparse(url.strip())
    host = parsed.hostname or ""
    host = host.removeprefix("www.").removeprefix("m.")
    parts = parsed.path.strip("/").split("/")

    if host == "youtu.be":
        return parts[0]

    if host == "youtube.com":
        if parts == ["watch"]:
            query = parse_qs(parsed.query)
            if "v" in query:
                return query["v"][0]
        elif len(parts) >= 2 and parts[0] in ["shorts", "live", "embed", "v"]:
            return parts[1]

    return None


def normalize_youtube_url(url):
    """Normalize a Youtube URL to the format https://www.youtube.com/watch?v=<video_id>."""
    video_id = extract_video_id(url)

    if video_id is None or not VIDEO_ID_RE.fullmatch(video_id):
        raise ValidationError("Invalid Youtube URL")

    return f"https://www.youtube.com/watch?v={video_id}"


def download_youtube_audio(url):
    """Download the audio of a Youtube video into the temp directory."""
    tmp_filename = os.path.join(tempfile.gettempdir(), f"{uuid.uuid4().hex}.%(ext)s")
    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": tmp_filename,
        "quiet": True,
        "noplaylist": True,
        "js_runtimes": {"deno": {}, "node": {}},
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            return ydl.prepare_filename(info)
    except yt_dlp.utils.DownloadError as error:
        raise ValidationError("Could not download audio from Youtube URL") from error


def transcribe_audio(file_path):
    """Transcribe the audio file at the given file path using the Whisper model."""
    model = whisper.load_model(settings.WHISPER_MODEL)

    try:
        result = model.transcribe(file_path)
    except RuntimeError as error:
        raise APIException("Could not transcribe audio") from error

    return result["text"]


def generate_quiz_from_transcript(transcript):
    """Generate a quiz based on the provided transcript using the Gemini API."""
    client = genai.Client()
    prompt = QUIZ_PROMPT.format(transcript=transcript)

    try:
        interaction = client.interactions.create(
            model="gemini-fehler-test",
            input=prompt,
            store=False,
        )
    except Exception as error:
        logger.exception("Gemini request failed")
        raise APIException("Could not generate quiz") from error

    try:
        return json.loads(interaction.output_text)
    except json.JSONDecodeError as error:
        raise APIException("Gemini returned invalid JSON") from error


def create_quiz_from_url(url):
    """Create a quiz from a Youtube URL by downloading the audio, transcribing it and generating a quiz based on the transcript."""
    path = download_youtube_audio(normalize_youtube_url(url))

    try:
        transcript = transcribe_audio(path)
    finally:
        os.remove(path)

    return generate_quiz_from_transcript(transcript)
