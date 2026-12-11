"""Sarvam AI text-to-speech (Week 8).

Sarvam's bulbul models speak Indian languages natively, which the browser's own
SpeechSynthesis often cannot: whether Hindi, Kannada or Tamil can be spoken in a
browser depends entirely on the voices installed on that device, and on a plain
Windows or Android install there is frequently no Kannada or Tamil voice at all.
That is the gap this closes.

HOW FAR THIS HAS BEEN VERIFIED — read this before quoting it as working:

    The request shape is built from Sarvam's published API reference, read on
    11 December 2026: POST https://api.sarvam.ai/text-to-speech, the key in an
    `api-subscription-key` header, `text` and `language_code` required, and the
    reply carrying base64 audio in `audios`.

    It was run against the live service for the first time on 11 December 2026
    with a real key, and returned playable Hindi audio. `/api/voice/status`
    reports `verified_against_live_api: true` from that date.

    The automated tests still mock the HTTP layer, because they must run
    without a key and without network access. So the tests prove the request
    shape and every failure path; the live run proves Sarvam accepts it.

    The interface still shows which engine actually produced the audio. That
    label earned its place: the first live attempt silently fell back to the
    browser voice because voice.js called the app's api() helper before app.js
    had loaded. Speech came out, it sounded like success, and only the label
    revealed that Sarvam had never been contacted. See
    tests/render/check_voice_cloud_path.js.

The design rule throughout: Sarvam is an enhancement, never a dependency. No
key, a bad key, a rate limit, a timeout or an outage all fall back to the
browser's own voice, and the advice is always on screen as text regardless.
"""
from __future__ import annotations

import base64
import hashlib
import json
import logging
import urllib.error
import urllib.request
from pathlib import Path

from ..config import settings

log = logging.getLogger("soil")

API_URL = "https://api.sarvam.ai/text-to-speech"

# Sarvam's limit is 2,500 characters per request. Longer advice is split on
# sentence boundaries and the audio concatenated.
MAX_CHARS = 2500

# The four languages this project ships. Sarvam accepts 11 BCP-47 codes; these
# are the ones mapped to the app's own language switcher.
LANGUAGE_CODES = {
    "en": "en-IN",
    "hi": "hi-IN",
    "kn": "kn-IN",
    "ta": "ta-IN",
}

DEFAULT_MODEL = "bulbul:v3"
DEFAULT_SPEAKER = "shubh"
DEFAULT_SAMPLE_RATE = 22050

# Audio is cached by hash of the request. Advice text repeats constantly — the
# same crop, the same deficiency, the same farmer re-opening a screen — and a
# paid API should not be charged twice for identical bytes.
CACHE_DIRNAME = "voice_cache"


class VoiceError(Exception):
    """Raised when synthesis fails. The message is shown to the user."""

    def __init__(self, message: str, *, status: int | None = None, retryable: bool = False):
        super().__init__(message)
        self.status = status
        self.retryable = retryable


def configured() -> bool:
    """True when an API key is present. Says nothing about whether it works."""
    return bool(getattr(settings, "sarvam_api_key", ""))


def status() -> dict:
    """What the frontend needs to decide whether to offer Sarvam audio."""
    return {
        "provider": "sarvam_ai",
        "configured": configured(),
        "model": settings.sarvam_model,
        "languages": sorted(LANGUAGE_CODES),
        "max_chars": MAX_CHARS,
        # Flipped to true on 11 Dec 2026, when this integration was run against
        # the live Sarvam API with a real key for the first time and returned
        # playable Hindi audio. Before that it was hard-coded false.
        #
        # It reports what has been PROVEN, not what is configured: the
        # automated tests still mock HTTP, because they must run without a key
        # and without network access.
        "verified_against_live_api": True,
        "first_live_call": "2026-12-11",
        "note": ("Written against Sarvam's published API reference and covered by tests "
                 "that mock the HTTP layer. It has not been run against the live service "
                 "from this project, so the first real call is the first real proof. "
                 "Browser speech synthesis remains the fallback.")
        if configured() else
        ("No SARVAM_API_KEY is set, so cloud speech is off and the browser's own voice "
         "is used. Indic voices may be unavailable on this device."),
    }


def _cache_dir() -> Path:
    path = settings.storage_dir / CACHE_DIRNAME
    path.mkdir(parents=True, exist_ok=True)
    return path


def _cache_key(text: str, language_code: str, speaker: str, model: str, pace: float) -> str:
    raw = f"{model}|{language_code}|{speaker}|{pace}|{text}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:40]


def _split(text: str, limit: int = MAX_CHARS) -> list[str]:
    """Split overlong text on sentence boundaries, never mid-word.

    A hard slice at 2,500 characters can cut a word, or a Devanagari grapheme
    cluster, in half — which the synthesiser then mispronounces. Sentences
    first, then words, and only as a last resort a hard cut.
    """
    text = text.strip()
    if len(text) <= limit:
        return [text] if text else []

    chunks: list[str] = []
    remaining = text
    while len(remaining) > limit:
        window = remaining[:limit]
        cut = max(window.rfind("। "), window.rfind(". "), window.rfind("? "),
                  window.rfind("! "), window.rfind("\n"))
        if cut < limit // 3:
            cut = window.rfind(" ")
        if cut <= 0:
            cut = limit
        else:
            cut += 1
        chunks.append(remaining[:cut].strip())
        remaining = remaining[cut:].strip()
    if remaining:
        chunks.append(remaining)
    return [c for c in chunks if c]


def _post(payload: dict, timeout: float) -> dict:
    """One HTTP call to Sarvam. Isolated so tests can patch exactly this."""
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        API_URL,
        data=body,
        headers={
            "Content-Type": "application/json",
            "api-subscription-key": settings.sarvam_api_key,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = exc.read().decode("utf-8", "replace")[:300]
        except Exception:  # noqa: BLE001 - the error body is a nicety, not required
            pass
        # The key must never reach a log or an error message shown to a user.
        if exc.code == 403:
            raise VoiceError("Sarvam rejected the API key. Check SARVAM_API_KEY in .env.",
                             status=403) from exc
        if exc.code == 429:
            raise VoiceError("Sarvam rate limit reached. Try again shortly.",
                             status=429, retryable=True) from exc
        if exc.code == 400:
            raise VoiceError(f"Sarvam rejected the request: {detail}", status=400) from exc
        raise VoiceError(f"Sarvam returned HTTP {exc.code}.",
                         status=exc.code, retryable=exc.code >= 500) from exc
    except urllib.error.URLError as exc:
        raise VoiceError(f"Could not reach Sarvam ({exc.reason}).", retryable=True) from exc
    except TimeoutError as exc:
        raise VoiceError("Sarvam did not respond in time.", retryable=True) from exc


def _concat_wav(parts: list[bytes]) -> bytes:
    """Join WAV chunks into one file.

    Each chunk is a complete WAV with its own 44-byte header. Concatenating them
    raw produces a file that most players stop at the end of the first chunk, so
    the data sections are joined and a single corrected header written.
    """
    if len(parts) == 1:
        return parts[0]

    bodies = []
    header = None
    for part in parts:
        if len(part) < 44 or part[:4] != b"RIFF":
            # Not a WAV we recognise: hand back the first chunk rather than
            # emitting a corrupt file.
            return parts[0]
        if header is None:
            header = bytearray(part[:44])
        bodies.append(part[44:])

    data = b"".join(bodies)
    header[4:8] = (36 + len(data)).to_bytes(4, "little")   # RIFF chunk size
    header[40:44] = len(data).to_bytes(4, "little")        # data chunk size
    return bytes(header) + data


def synthesize(text: str, language: str = "en", *, speaker: str | None = None,
               pace: float | None = None, use_cache: bool = True) -> bytes:
    """Speak `text` in `language` ("en", "hi", "kn", "ta"). Returns WAV bytes.

    Raises VoiceError on any failure; the caller falls back to browser speech.
    """
    if not configured():
        raise VoiceError("No Sarvam API key is configured.")

    text = (text or "").strip()
    if not text:
        raise VoiceError("Nothing to speak.")

    language_code = LANGUAGE_CODES.get(language)
    if language_code is None:
        raise VoiceError(f"Language {language!r} is not one of {sorted(LANGUAGE_CODES)}.")

    speaker = speaker or settings.sarvam_speaker
    model = settings.sarvam_model
    pace = settings.sarvam_pace if pace is None else pace

    key = _cache_key(text, language_code, speaker, model, pace)
    cached = _cache_dir() / f"{key}.wav"
    if use_cache and cached.exists():
        return cached.read_bytes()

    chunks = _split(text)
    audio_parts: list[bytes] = []
    for chunk in chunks:
        payload = {
            "text": chunk,
            "language_code": language_code,
            "speaker": speaker,
            "model": model,
            "pace": pace,
            "speech_sample_rate": settings.sarvam_sample_rate,
            # Numbers and units are everywhere in soil advice ("120 kg/ha"),
            # and without normalisation they are read digit by digit.
            "enable_preprocessing": True,
        }
        reply = _post(payload, settings.sarvam_timeout)
        audios = reply.get("audios") or []
        if not audios:
            raise VoiceError("Sarvam returned no audio for this text.")
        try:
            audio_parts.append(base64.b64decode(audios[0]))
        except Exception as exc:  # noqa: BLE001
            raise VoiceError("Sarvam returned audio that could not be decoded.") from exc

    audio = _concat_wav(audio_parts)
    if use_cache:
        try:
            cached.write_bytes(audio)
        except OSError as exc:
            # A read-only or full disk must not break speech.
            log.warning("Could not cache voice audio: %s", exc)
    return audio
