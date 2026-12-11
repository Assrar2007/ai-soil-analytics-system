"""Voice endpoints (Week 8): Sarvam AI text-to-speech with an honest status.

Two endpoints. `/api/voice/status` is unauthenticated because the frontend
needs it before it can decide whether to offer a cloud-voice button at all, and
it exposes only whether a key exists — never the key.
"""
from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, Response, status as http_status
from pydantic import BaseModel, ConfigDict, Field

from ..deps import get_current_farmer
from ..models import Farmer
from ..services import sarvam_voice

log = logging.getLogger("soil")
router = APIRouter(tags=["voice"])


class SpeakRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=20000,
                      examples=["Your soil is low in nitrogen. Apply 120 kilograms per hectare of urea."])
    language: str = Field(default="en", examples=["hi"])
    speaker: str | None = Field(default=None, max_length=60)
    pace: float | None = Field(default=None, ge=0.5, le=2.0)


@router.get("/api/voice/status", summary="Whether cloud text-to-speech is configured")
def voice_status() -> dict:
    return sarvam_voice.status()


@router.post("/api/voice/speak", summary="Speak text with Sarvam AI",
             response_class=Response,
             responses={
                 200: {"content": {"audio/wav": {}}, "description": "WAV audio"},
                 503: {"description": "Cloud speech unavailable — use the browser voice"},
             })
def speak(body: SpeakRequest, farmer: Farmer = Depends(get_current_farmer)) -> Response:
    """Synthesise speech, or return 503 so the client falls back to the browser.

    Every failure is a 503 with a readable reason rather than a 500: from the
    caller's point of view "cloud speech is not available right now, use the
    browser voice" is the same outcome whether the key is wrong, the quota is
    spent or the service is down. The reason is passed through so the user can
    tell a fixable problem (wrong key) from a transient one (rate limit).
    """
    if not sarvam_voice.configured():
        return Response(
            content='{"detail":"Cloud speech is not configured. Using the browser voice.",'
                    '"retryable":false,"fallback":"browser"}',
            media_type="application/json",
            status_code=http_status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    try:
        audio = sarvam_voice.synthesize(body.text, body.language,
                                        speaker=body.speaker, pace=body.pace)
    except sarvam_voice.VoiceError as exc:
        # Log without the key, which never appears in VoiceError messages.
        log.warning("Sarvam synthesis failed (status=%s): %s", exc.status, exc)
        import json as _json
        return Response(
            content=_json.dumps({"detail": str(exc), "retryable": exc.retryable,
                                 "fallback": "browser"}),
            media_type="application/json",
            status_code=http_status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    return Response(
        content=audio,
        media_type="audio/wav",
        headers={
            "Cache-Control": "private, max-age=3600",
            "Content-Disposition": 'inline; filename="advice.wav"',
            # Lets the frontend state which engine spoke, rather than assume.
            "X-Voice-Engine": "sarvam-ai",
        },
    )
