"""Server-side image validation.

Checks, in order (cheapest first, nothing is written to disk before all pass):
 1. a file was sent and has a name
 2. extension is in the allow-list (.jpg .jpeg .png .webp)
 3. file is not empty and not larger than MAX_UPLOAD_MB
 4. the *content* (magic bytes) is JPEG/PNG/WebP - the client-supplied
    Content-Type header is never trusted
 5. content type matches the extension (rejects e.g. a JPEG renamed to .png)
 6. dimensions read from the header are within limits (before full decoding,
    to defend against "decompression bomb" images)
 7. the file is complete (not truncated)
 8. OpenCV can actually decode the pixels
"""
from __future__ import annotations

import hashlib
import os
import struct
from dataclasses import dataclass, field

from ..config import settings  # noqa: F401  (ensures OPENCV_IO_MAX_IMAGE_PIXELS is set)
import cv2
import numpy as np

ALLOWED_EXTENSIONS = {".jpg": "jpeg", ".jpeg": "jpeg", ".png": "png", ".webp": "webp"}
MIME_BY_FORMAT = {"jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp"}


class ImageValidationError(Exception):
    def __init__(self, status_code: int, message: str, check: str):
        super().__init__(message)
        self.status_code = status_code
        self.message = message
        self.check = check


@dataclass
class ValidatedImage:
    image: np.ndarray          # decoded 3-channel BGR pixels
    data: bytes
    filename: str
    extension: str
    image_format: str
    width: int
    height: int
    sha256: str
    checks: list[str] = field(default_factory=list)


def detect_format(data: bytes) -> str | None:
    if data[:3] == b"\xff\xd8\xff":
        return "jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if data[:2] == b"BM":
        return "bmp"
    if data[:4] in (b"II*\x00", b"MM\x00*"):
        return "tiff"
    if data[:5] == b"%PDF-":
        return "pdf"
    if data[4:12] in (b"ftypheic", b"ftypheix", b"ftypmif1", b"ftypavif"):
        return "heic/avif"
    return None


def header_dimensions(data: bytes, fmt: str) -> tuple[int, int] | None:
    """Read width/height from the file header without decoding pixels."""
    try:
        if fmt == "png" and len(data) >= 24 and data[12:16] == b"IHDR":
            w, h = struct.unpack(">II", data[16:24])
            return w, h
        if fmt == "jpeg":
            i = 2
            while i + 9 < len(data):
                if data[i] != 0xFF:
                    i += 1
                    continue
                marker = data[i + 1]
                if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7 or marker == 0xFF:
                    i += 1 if marker == 0xFF else 2
                    continue
                seg_len = struct.unpack(">H", data[i + 2:i + 4])[0]
                if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                    h, w = struct.unpack(">HH", data[i + 5:i + 9])
                    return w, h
                i += 2 + seg_len
    except struct.error:
        return None
    return None  # WebP: rely on OpenCV's OPENCV_IO_MAX_IMAGE_PIXELS limit


def is_complete(data: bytes, fmt: str) -> bool:
    if fmt == "jpeg":
        return data.rstrip(b"\x00\r\n ").endswith(b"\xff\xd9")
    if fmt == "png":
        return b"IEND" in data[-64:]
    if fmt == "webp":
        declared = struct.unpack("<I", data[4:8])[0] + 8
        return len(data) >= declared
    return True


def validate_image_bytes(data: bytes | None, filename: str | None, *, max_bytes: int,
                         min_side: int, max_pixels: int) -> ValidatedImage:
    checks: list[str] = []

    if not filename:
        raise ImageValidationError(400, "No file was uploaded. Choose a soil image and try again.", "file_present")
    filename = os.path.basename(filename.replace("\\", "/"))[:255]
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ImageValidationError(
            415, f"Unsupported file extension '{ext or '(none)'}'. Allowed: JPG, JPEG, PNG, WEBP.", "extension")
    checks.append(f"Extension {ext} is allowed")

    if data is None or len(data) == 0:
        raise ImageValidationError(400, "The uploaded file is empty (0 bytes).", "not_empty")
    if len(data) > max_bytes:
        raise ImageValidationError(
            413, f"File is too large. Maximum size is {max_bytes // (1024 * 1024)} MB.", "max_size")
    checks.append(f"Size {len(data):,} bytes is within the {max_bytes // (1024 * 1024)} MB limit")

    fmt = detect_format(data)
    if fmt is None:
        raise ImageValidationError(415, "File content is not a recognised image. It may be a renamed non-image file.", "magic_bytes")
    if fmt not in MIME_BY_FORMAT:
        raise ImageValidationError(415, f"{fmt.upper()} images are not supported. Convert to JPG or PNG.", "magic_bytes")
    checks.append(f"File signature identifies a {fmt.upper()} image")

    if ALLOWED_EXTENSIONS[ext] != fmt:
        raise ImageValidationError(
            415, f"File extension {ext} does not match its actual content ({fmt.upper()}). Rename or re-export the file.",
            "extension_matches_content")
    checks.append("Extension matches file content")

    dims = header_dimensions(data, fmt)
    if dims is not None:
        w, h = dims
        if w * h > max_pixels:
            raise ImageValidationError(422, f"Image is {w}x{h} pixels, which exceeds the {max_pixels:,}-pixel limit.", "max_pixels")
        checks.append(f"Header dimensions {w}x{h} are within the pixel limit")

    if not is_complete(data, fmt):
        raise ImageValidationError(422, "The image file is incomplete or truncated. Re-export or re-download it.", "complete_file")
    checks.append("File is complete (end-of-image marker present)")

    buffer = np.frombuffer(data, dtype=np.uint8)
    image = cv2.imdecode(buffer, cv2.IMREAD_COLOR)  # always 3-channel BGR (alpha/greyscale converted)
    if image is None or image.size == 0:
        raise ImageValidationError(422, "The file could not be decoded as an image. It may be corrupted.", "decodable")
    height, width = image.shape[:2]
    checks.append(f"OpenCV decoded the pixels ({width}x{height})")

    if width < min_side or height < min_side:
        raise ImageValidationError(
            422, f"Image is too small ({width}x{height}). Minimum is {min_side}x{min_side} pixels.", "min_dimensions")
    if width * height > max_pixels:
        raise ImageValidationError(422, f"Image exceeds the {max_pixels:,}-pixel limit.", "max_pixels")
    checks.append(f"Dimensions meet the {min_side}px minimum")

    return ValidatedImage(
        image=image, data=data, filename=filename, extension=ext, image_format=fmt,
        width=width, height=height, sha256=hashlib.sha256(data).hexdigest(), checks=checks,
    )
