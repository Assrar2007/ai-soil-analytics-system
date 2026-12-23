"""Sarvam AI text-to-speech (Week 8).

IMPORTANT: every test here mocks the HTTP layer. The development sandbox cannot
reach api.sarvam.ai, so none of this proves the live service accepts our
requests. What it does prove is that the request we build matches Sarvam's
published reference, that every failure falls back rather than crashing, and
that the API key never escapes into a response or a log.

The live service was verified separately, with a real key, on 2026-12-11;
`/api/voice/status` reports that as `verified_against_live_api: true`.
"""
from __future__ import annotations

import base64
import json

import pytest

from backend.app.config import settings
from backend.app.services import sarvam_voice


def fake_wav(payload: bytes = b"\0" * 100) -> bytes:
    """A minimal but structurally valid WAV, so header handling is exercised."""
    data_size = len(payload)
    return (b"RIFF" + (36 + data_size).to_bytes(4, "little") + b"WAVE"
            + b"fmt " + (16).to_bytes(4, "little")
            + (1).to_bytes(2, "little") + (1).to_bytes(2, "little")
            + (22050).to_bytes(4, "little") + (44100).to_bytes(4, "little")
            + (2).to_bytes(2, "little") + (16).to_bytes(2, "little")
            + b"data" + data_size.to_bytes(4, "little") + payload)


@pytest.fixture
def with_key(monkeypatch, tmp_path):
    """A configured key and an isolated cache directory."""
    monkeypatch.setattr(settings, "sarvam_api_key", "test-key-not-real", raising=False)
    monkeypatch.setattr(settings, "sarvam_model", "bulbul:v3", raising=False)
    monkeypatch.setattr(settings, "sarvam_speaker", "shubh", raising=False)
    monkeypatch.setattr(settings, "sarvam_pace", 0.9, raising=False)
    monkeypatch.setattr(settings, "sarvam_sample_rate", 22050, raising=False)
    monkeypatch.setattr(settings, "sarvam_timeout", 5.0, raising=False)
    monkeypatch.setattr(settings, "storage_dir", tmp_path, raising=False)
    return settings


@pytest.fixture
def no_key(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "sarvam_api_key", "", raising=False)
    monkeypatch.setattr(settings, "storage_dir", tmp_path, raising=False)
    return settings


# ------------------------------------------------- the request we actually send

def test_request_matches_sarvams_published_shape(with_key, monkeypatch):
    """Guards against drift from the API reference read on 11 Dec 2026."""
    captured = {}

    def fake_post(payload, timeout):
        captured.update(payload)
        captured["_timeout"] = timeout
        return {"request_id": "x", "audios": [base64.b64encode(fake_wav()).decode()]}

    monkeypatch.setattr(sarvam_voice, "_post", fake_post)
    sarvam_voice.synthesize("Apply 120 kg per hectare of urea.", "hi")

    # Field names Sarvam requires. `text` is a string, not a list, and the
    # language field is `language_code` - both differ from older versions.
    assert captured["text"] == "Apply 120 kg per hectare of urea."
    assert captured["language_code"] == "hi-IN"
    assert captured["model"] == "bulbul:v3"
    assert captured["speaker"] == "shubh"
    assert captured["pace"] == 0.9
    assert captured["speech_sample_rate"] == 22050
    # Soil advice is full of numbers; without this they are read digit by digit.
    assert captured["enable_preprocessing"] is True
    assert isinstance(captured["text"], str)


@pytest.mark.parametrize("language,expected", [
    ("en", "en-IN"), ("hi", "hi-IN"), ("kn", "kn-IN"), ("ta", "ta-IN"),
])
def test_every_app_language_maps_to_a_sarvam_code(with_key, monkeypatch, language, expected):
    captured = {}
    monkeypatch.setattr(sarvam_voice, "_post", lambda p, t: (
        captured.update(p), {"audios": [base64.b64encode(fake_wav()).decode()]})[1])
    sarvam_voice.synthesize("test", language)
    assert captured["language_code"] == expected


def test_an_unknown_language_is_refused_rather_than_guessed(with_key):
    with pytest.raises(sarvam_voice.VoiceError, match="not one of"):
        sarvam_voice.synthesize("test", "fr")


# ------------------------------------------------------------ failure handling

@pytest.mark.parametrize("status,fragment,retryable", [
    (403, "rejected the API key", False),
    (429, "rate limit", True),
    (500, "HTTP 500", True),
])
def test_http_errors_become_readable_voice_errors(with_key, monkeypatch,
                                                  status, fragment, retryable):
    import urllib.error

    def fail(payload, timeout):
        raise urllib.error.HTTPError(sarvam_voice.API_URL, status, "err", {}, None)

    monkeypatch.setattr(sarvam_voice, "_post", sarvam_voice._post)
    monkeypatch.setattr("urllib.request.urlopen", fail)
    with pytest.raises(sarvam_voice.VoiceError) as exc:
        sarvam_voice.synthesize("test", "en")
    assert fragment.lower() in str(exc.value).lower()
    assert exc.value.retryable is retryable


def test_an_empty_audios_list_is_an_error_not_silence(with_key, monkeypatch):
    monkeypatch.setattr(sarvam_voice, "_post", lambda p, t: {"audios": []})
    with pytest.raises(sarvam_voice.VoiceError, match="no audio"):
        sarvam_voice.synthesize("test", "en")


def test_undecodable_audio_is_reported(with_key, monkeypatch):
    monkeypatch.setattr(sarvam_voice, "_post", lambda p, t: {"audios": ["!!!not base64!!!"]})
    with pytest.raises(sarvam_voice.VoiceError, match="could not be decoded"):
        sarvam_voice.synthesize("test", "en")


def test_no_key_means_no_call_is_attempted(no_key, monkeypatch):
    def explode(payload, timeout):
        raise AssertionError("no HTTP call should be made without a key")
    monkeypatch.setattr(sarvam_voice, "_post", explode)
    with pytest.raises(sarvam_voice.VoiceError, match="No Sarvam API key"):
        sarvam_voice.synthesize("test", "en")


# ------------------------------------------------------------- long text

def test_long_text_is_split_on_sentence_boundaries_not_mid_word(with_key):
    sentence = "Apply urea to the north field before sowing. "
    text = sentence * 120                       # comfortably over 2500 chars
    chunks = sarvam_voice._split(text)

    assert len(chunks) > 1
    assert all(len(c) <= sarvam_voice.MAX_CHARS for c in chunks)
    # Nothing may be cut mid-word: every chunk ends on punctuation or a word.
    for chunk in chunks[:-1]:
        assert chunk[-1] in ".!?।" or chunk[-1].isalnum()
    # No text is lost.
    assert "".join(c.replace(" ", "") for c in chunks) == text.replace(" ", "")


def test_short_text_is_a_single_chunk(with_key):
    assert sarvam_voice._split("Short advice.") == ["Short advice."]


def test_multiple_chunks_are_joined_into_one_playable_wav(with_key, monkeypatch):
    monkeypatch.setattr(sarvam_voice, "_post", lambda p, t: {
        "audios": [base64.b64encode(fake_wav(b"\1" * 200)).decode()]})
    audio = sarvam_voice.synthesize("Apply urea before sowing. " * 150, "en")

    assert audio[:4] == b"RIFF"
    # One header, not several: the length field must match the real data size.
    declared = int.from_bytes(audio[40:44], "little")
    assert declared == len(audio) - 44, "the joined WAV header must describe the joined data"
    assert audio.count(b"RIFF") == 1


# ---------------------------------------------------------------- caching

def test_identical_requests_are_served_from_cache(with_key, monkeypatch):
    calls = []

    def counting_post(payload, timeout):
        calls.append(payload)
        return {"audios": [base64.b64encode(fake_wav()).decode()]}

    monkeypatch.setattr(sarvam_voice, "_post", counting_post)
    first = sarvam_voice.synthesize("Apply urea.", "hi")
    second = sarvam_voice.synthesize("Apply urea.", "hi")

    assert first == second
    assert len(calls) == 1, "a paid API must not be charged twice for identical bytes"


def test_a_different_language_is_not_served_from_another_languages_cache(with_key, monkeypatch):
    calls = []
    monkeypatch.setattr(sarvam_voice, "_post", lambda p, t: (
        calls.append(p), {"audios": [base64.b64encode(fake_wav()).decode()]})[1])
    sarvam_voice.synthesize("Apply urea.", "hi")
    sarvam_voice.synthesize("Apply urea.", "ta")
    assert len(calls) == 2


# ------------------------------------------------------- endpoints and secrecy

def test_status_reports_the_verified_live_run(client, no_key):
    """Run live on 11 Dec 2026; the flag records that, not whether a key is set."""
    body = client.get("/api/voice/status").json()
    assert body["configured"] is False
    assert body["verified_against_live_api"] is True
    assert body["first_live_call"] == "2026-12-11"


def test_configured_and_verified_are_independent(client, with_key):
    """Having a key says nothing about the integration working, and vice versa.

    These two flags answer different questions: `configured` is "is a key set
    on this machine right now", `verified_against_live_api` is "has this code
    ever been proven against the real service". Collapsing them would let a
    pasted key masquerade as evidence.
    """
    body = client.get("/api/voice/status").json()
    assert body["configured"] is True
    assert body["verified_against_live_api"] is True


def test_status_never_leaks_the_key(client, with_key):
    raw = client.get("/api/voice/status").text
    assert "test-key-not-real" not in raw


def test_speak_requires_login(client, with_key):
    assert client.post("/api/voice/speak", json={"text": "hi", "language": "en"}).status_code == 401


def test_speak_returns_wav_when_sarvam_succeeds(client, auth, with_key, monkeypatch):
    monkeypatch.setattr(sarvam_voice, "_post", lambda p, t: {
        "audios": [base64.b64encode(fake_wav()).decode()]})
    r = client.post("/api/voice/speak", json={"text": "Apply urea.", "language": "hi"},
                    headers=auth)
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("audio/wav")
    assert r.headers["X-Voice-Engine"] == "sarvam-ai"
    assert r.content[:4] == b"RIFF"


def test_speak_returns_503_with_a_fallback_instruction_when_unconfigured(
        client, auth, no_key):
    r = client.post("/api/voice/speak", json={"text": "Apply urea.", "language": "en"},
                    headers=auth)
    assert r.status_code == 503
    body = r.json()
    assert body["fallback"] == "browser"
    assert body["retryable"] is False


def test_a_sarvam_failure_is_503_not_500(client, auth, with_key, monkeypatch):
    """A cloud outage must not look like an application crash."""
    def boom(payload, timeout):
        raise sarvam_voice.VoiceError("Sarvam rate limit reached.", status=429, retryable=True)

    monkeypatch.setattr(sarvam_voice, "_post", boom)
    r = client.post("/api/voice/speak", json={"text": "Apply urea.", "language": "en"},
                    headers=auth)
    assert r.status_code == 503
    assert r.json()["retryable"] is True
    assert r.json()["fallback"] == "browser"


def test_an_error_response_never_contains_the_key(client, auth, with_key, monkeypatch):
    import urllib.error

    def fail(payload, timeout):
        raise urllib.error.HTTPError(sarvam_voice.API_URL, 400, "bad", {}, None)

    monkeypatch.setattr("urllib.request.urlopen", fail)
    r = client.post("/api/voice/speak", json={"text": "Apply urea.", "language": "en"},
                    headers=auth)
    assert "test-key-not-real" not in r.text
