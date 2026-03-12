# YouTube Transcript Fetcher

A Python tool to fetch transcripts from any YouTube video — available as both a **web app** and a **CLI script**.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Flask](https://img.shields.io/badge/Flask-3.x-lightgrey)
![License](https://img.shields.io/badge/license-MIT-green)

---

## Features

- **Fetch transcripts** from any YouTube video (manual or auto-generated)
- **Multi-language support** — auto-detect all available languages for a video
- **Web UI** with dark theme and four views:
  - **Plain Text** — clean readable transcript
  - **Table** — per-segment view with millisecond timestamps and duration
  - **JSON** — structured data with `text`, `start`, `duration`
  - **Sentences** — segments reconstructed into proper sentences with interpolated timing
- **Audio playback** — play any segment or sentence directly in the browser (audio only, no video)
- **Accurate stop timing** — polls actual playback position to stop precisely at segment end
- **Download** as `.txt` or `.json`
- **Copy** full transcript to clipboard
- **Video title** fetched automatically via YouTube oEmbed
- **URL history** — recent videos saved to browser `localStorage` with thumbnails
- **SSL verification toggle** — for corporate proxy environments
- **CLI** — scriptable command-line interface

---

## Requirements

- Python 3.10+
- Internet access to YouTube

---

## Setup

```bash
pip install -r requirements.txt
```

---

## Web App

```bash
python app.py
```

Open **http://localhost:5000** in your browser.

### Usage

1. Paste a YouTube URL or video ID into the input field
2. Select your preferred language (or click **Detect Languages** to see all available)
3. If you're behind a corporate proxy, enable **Disable SSL verification**
4. Click **Get Transcript**

### Views

| Tab | Description |
|---|---|
| Plain Text | All transcript text joined, easy to copy |
| Table | Per-segment rows with start time (ms precision), duration, and ▶ play button |
| JSON | Raw structured JSON with `text`, `start`, `duration` per segment |
| Sentences | Transcript reconstructed into complete sentences, each with a ▶ play button |

### Audio Playback

Click **▶** on any row to hear that segment or sentence played directly from the YouTube video (audio only). Click **⏸** or click again to stop. The active row highlights in red.

---

## CLI

```bash
python get_transcript.py <YouTube URL or video ID> [language_code] [--json] [--no-ssl-verify]
```

### Examples

```bash
# English transcript (plain text)
python get_transcript.py https://www.youtube.com/watch?v=dQw4w9WgXcQ

# Specific language
python get_transcript.py dQw4w9WgXcQ zh-TW

# JSON output with timestamps
python get_transcript.py dQw4w9WgXcQ en --json

# Behind a corporate proxy
python get_transcript.py dQw4w9WgXcQ en --no-ssl-verify

# Save to file
python get_transcript.py dQw4w9WgXcQ en --no-ssl-verify > transcript.txt
python get_transcript.py dQw4w9WgXcQ en --json --no-ssl-verify > transcript.json
```

### CLI Flags

| Flag | Description |
|---|---|
| `language_code` | Language preference (default: `en`) |
| `--json` | Output JSON array with `text`, `start`, `duration` |
| `--no-ssl-verify` | Disable SSL certificate verification |

---

## API Endpoints

The web app exposes two JSON endpoints:

### `POST /api/transcript`

Fetch transcript for a video.

**Request body:**
```json
{
  "video_input": "https://www.youtube.com/watch?v=VIDEO_ID",
  "language": "en",
  "no_ssl_verify": false
}
```

**Response:**
```json
{
  "video_id": "dQw4w9WgXcQ",
  "title": "Rick Astley - Never Gonna Give You Up",
  "language": "English",
  "language_code": "en",
  "is_generated": true,
  "entries": [
    { "text": "We're no strangers to love", "start": 18.64, "duration": 3.24 }
  ]
}
```

### `POST /api/languages`

List all available transcript languages for a video.

**Request body:**
```json
{
  "video_input": "VIDEO_ID_OR_URL",
  "no_ssl_verify": false
}
```

**Response:**
```json
{
  "video_id": "dQw4w9WgXcQ",
  "languages": [
    { "code": "en", "name": "English", "is_generated": true }
  ]
}
```

---

## Common Language Codes

| Language | Code |
|---|---|
| English | `en` |
| Traditional Chinese | `zh-TW` |
| Simplified Chinese | `zh-Hans` |
| Japanese | `ja` |
| Korean | `ko` |
| French | `fr` |
| Spanish | `es` |
| German | `de` |

---

## Corporate Proxy / SSL Issues

If you see an SSL certificate error, enable **Disable SSL verification** in the web UI, or use `--no-ssl-verify` in the CLI. This disables certificate checking for the YouTube connection only.

---

## Project Structure

```
.
├── app.py               # Flask web server + REST API
├── get_transcript.py    # Standalone CLI script
├── requirements.txt     # Python dependencies
├── templates/
│   └── index.html       # Single-page web UI
└── README.md
```

---

## License

MIT
