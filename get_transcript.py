import re
import sys
import json

from requests import Session
import urllib3
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    TranscriptsDisabled,
    NoTranscriptFound,
    VideoUnavailable,
)


def extract_video_id(url_or_id: str) -> str:
    """Extract video ID from a YouTube URL, or return the value as-is if it looks like a bare ID."""
    patterns = [
        r"(?:v=|\/)([0-9A-Za-z_-]{11}).*",
        r"(?:youtu\.be\/)([0-9A-Za-z_-]{11})",
    ]
    for pattern in patterns:
        match = re.search(pattern, url_or_id)
        if match:
            return match.group(1)
    return url_or_id


def build_http_client(no_ssl_verify: bool = False) -> Session:
    """Return a requests Session, optionally with SSL verification disabled."""
    session = Session()
    if no_ssl_verify:
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        session.verify = False
    return session


def get_transcript(
    video_input: str,
    languages: list[str] | None = None,
    output_format: str = "text",
    no_ssl_verify: bool = False,
) -> str:
    """
    Fetch the transcript for a YouTube video.

    Args:
        video_input: YouTube video URL or video ID.
        languages: Preferred language codes in descending priority, e.g. ['en', 'zh-Hans'].
                   Falls back to any available language if none match.
        output_format: 'text' for plain text, 'json' for structured JSON with timestamps.
        no_ssl_verify: Disable SSL certificate verification (useful behind a corporate proxy).

    Returns:
        Transcript as a string (plain text or JSON).
    """
    video_id = extract_video_id(video_input)
    langs = languages or ["en"]

    http_client = build_http_client(no_ssl_verify=no_ssl_verify)
    api = YouTubeTranscriptApi(http_client=http_client)

    try:
        transcript_list = api.list(video_id)

        try:
            transcript = transcript_list.find_transcript(langs)
        except NoTranscriptFound:
            available_codes = [t.language_code for t in transcript_list]
            transcript = transcript_list.find_generated_transcript(available_codes)

        fetched = transcript.fetch()

    except TranscriptsDisabled:
        raise RuntimeError("Transcripts are disabled for this video.")
    except VideoUnavailable:
        raise RuntimeError("The video is unavailable or does not exist.")
    except Exception as exc:
        raise RuntimeError(f"Failed to fetch transcript: {exc}") from exc

    # FetchedTranscript supports iteration; each item has .text / .start / .duration
    entries = [
        {"text": snippet.text, "start": snippet.start, "duration": snippet.duration}
        for snippet in fetched
    ]

    if output_format == "json":
        return json.dumps(entries, ensure_ascii=False, indent=2)

    return "\n".join(e["text"] for e in entries)


def main() -> None:
    if len(sys.argv) < 2:
        print(
            "Usage: python get_transcript.py <YouTube URL or video ID> "
            "[language_code] [--json] [--no-ssl-verify]"
        )
        print("Examples:")
        print("  python get_transcript.py https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        print("  python get_transcript.py dQw4w9WgXcQ en")
        print("  python get_transcript.py dQw4w9WgXcQ zh-Hans --json")
        print("  python get_transcript.py dQw4w9WgXcQ en --no-ssl-verify")
        sys.exit(1)

    video_input = sys.argv[1]
    languages = ["en"]
    output_format = "text"
    no_ssl_verify = False

    remaining = sys.argv[2:]
    non_flag_args = [a for a in remaining if not a.startswith("--")]
    if non_flag_args:
        languages = [non_flag_args[0]]
    if "--json" in remaining:
        output_format = "json"
    if "--no-ssl-verify" in remaining:
        no_ssl_verify = True

    # Windows consoles may not support all Unicode; reconfigure stdout to UTF-8
    if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

    try:
        result = get_transcript(
            video_input,
            languages=languages,
            output_format=output_format,
            no_ssl_verify=no_ssl_verify,
        )
        print(result)
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
