import re
import sys

# Ensure stdout/stderr use UTF-8 on Windows so exception messages
# with special characters don't crash the Werkzeug dev server.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from flask import Flask, jsonify, render_template, request, Response
from requests import Session
import urllib3
from werkzeug.exceptions import HTTPException
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    NoTranscriptFound,
    TranscriptsDisabled,
    VideoUnavailable,
)

app = Flask(__name__)

_VIDEO_ID_PATTERNS = [
    r"(?:v=|\/)([0-9A-Za-z_-]{11}).*",
    r"(?:youtu\.be\/)([0-9A-Za-z_-]{11})",
]


def extract_video_id(url_or_id: str) -> str:
    for pattern in _VIDEO_ID_PATTERNS:
        match = re.search(pattern, url_or_id)
        if match:
            return match.group(1)
    return url_or_id.strip()


def build_api(no_ssl_verify: bool) -> YouTubeTranscriptApi:
    session = Session()
    if no_ssl_verify:
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        session.verify = False
    return YouTubeTranscriptApi(http_client=session)


def fetch_video_title(video_id: str, no_ssl_verify: bool) -> str:
    """Fetch video title via YouTube oEmbed (no API key required)."""
    try:
        url = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={video_id}&format=json"
        r = Session().get(url, timeout=6, verify=not no_ssl_verify)
        if r.ok:
            return r.json().get("title", "")
    except Exception:
        pass
    return ""


def safe_error(exc: Exception) -> str:
    """Convert an exception to an ASCII-safe string for JSON responses."""
    return str(exc).encode("utf-8", errors="replace").decode("utf-8")


# ── Global error handler so unhandled exceptions never crash the server ─────
@app.errorhandler(Exception)
def handle_unexpected_error(exc):
    # Pass HTTP exceptions (404, 405, etc.) back to Flask's default handling
    if isinstance(exc, HTTPException):
        return exc
    app.logger.exception("Unhandled exception")
    return jsonify({"error": f"Unexpected server error: {safe_error(exc)}"}), 500


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/favicon.ico")
def favicon():
    return Response(status=204)


@app.route("/api/transcript", methods=["POST"])
def get_transcript():
    data = request.get_json(force=True)
    video_input = (data.get("video_input") or "").strip()
    language = (data.get("language") or "en").strip()
    no_ssl_verify = bool(data.get("no_ssl_verify", False))

    if not video_input:
        return jsonify({"error": "Please provide a YouTube URL or video ID."}), 400

    video_id = extract_video_id(video_input)

    try:
        api = build_api(no_ssl_verify)
        transcript_list = api.list(video_id)

        try:
            transcript = transcript_list.find_transcript([language])
        except NoTranscriptFound:
            available = [t.language_code for t in transcript_list]
            transcript = transcript_list.find_generated_transcript(available)

        fetched = transcript.fetch()

    except TranscriptsDisabled:
        return jsonify({"error": "Transcripts are disabled for this video."}), 422
    except VideoUnavailable:
        return jsonify({"error": "Video unavailable or does not exist."}), 422
    except Exception as exc:
        return jsonify({"error": safe_error(exc)}), 500

    entries = [
        {"text": s.text, "start": round(s.start, 3), "duration": round(s.duration, 3)}
        for s in fetched
    ]

    title = fetch_video_title(video_id, no_ssl_verify)

    return jsonify({
        "video_id": video_id,
        "title": title,
        "language": transcript.language,
        "language_code": transcript.language_code,
        "is_generated": transcript.is_generated,
        "entries": entries,
    })


@app.route("/api/languages", methods=["POST"])
def list_languages():
    data = request.get_json(force=True)
    video_input = (data.get("video_input") or "").strip()
    no_ssl_verify = bool(data.get("no_ssl_verify", False))

    if not video_input:
        return jsonify({"error": "Please provide a YouTube URL or video ID."}), 400

    video_id = extract_video_id(video_input)

    try:
        api = build_api(no_ssl_verify)
        transcript_list = api.list(video_id)
        languages = [
            {
                "code": t.language_code,
                "name": t.language,
                "is_generated": t.is_generated,
            }
            for t in transcript_list
        ]
        return jsonify({"video_id": video_id, "languages": languages})
    except VideoUnavailable:
        return jsonify({"error": "Video unavailable or does not exist."}), 422
    except Exception as exc:
        return jsonify({"error": safe_error(exc)}), 500


if __name__ == "__main__":
    # use_reloader=False prevents a double-process setup that can swallow
    # the first request when the reloader restarts mid-flight.
    app.run(debug=True, port=5000, use_reloader=False)
