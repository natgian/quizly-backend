import os
import re
import tempfile
import uuid
from urllib.parse import parse_qs, urlparse

from rest_framework.exceptions import ValidationError

import yt_dlp

VIDEO_ID_RE = re.compile(r"[A-Za-z0-9_-]{11}")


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
