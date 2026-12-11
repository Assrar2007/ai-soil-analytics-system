"""File storage for uploaded and processed images (metadata lives in PostgreSQL).

Two backends behind one interface:

    local disk   the default, and what every test and the demo use
    S3           active only when S3_BUCKET is set; see storage_s3.py

Callers should prefer `read_bytes()` over `file_path()`. An S3 object has no
filesystem path, so `file_path()` raises when the S3 backend is active — the
two functions that still need a real path (OpenCV decode, FileResponse) go
through `read_bytes()` and `response_for()` instead.
"""
from __future__ import annotations

import logging
import os
import uuid
from pathlib import Path

from ..config import settings
from . import storage_s3
import cv2
import numpy as np

log = logging.getLogger("soil")
VARIANTS = ("original", "processed", "segmented", "comparison")

CONTENT_TYPES = {
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".webp": "image/webp", ".bmp": "image/bmp",
}


def backend() -> str:
    """"s3" when a bucket is configured, otherwise "local"."""
    return "s3" if settings.s3_bucket else "local"


def content_type_for(name: str) -> str:
    return CONTENT_TYPES.get(Path(name).suffix.lower(), "application/octet-stream")


def variant_dir(variant: str) -> Path:
    if variant not in VARIANTS:
        raise ValueError(variant)
    path = settings.storage_dir / variant
    path.mkdir(parents=True, exist_ok=True)
    return path


def _atomic_write(path: Path, data: bytes) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "wb") as fh:
        fh.write(data)
    os.replace(tmp, path)


def save_image_set(original_bytes: bytes, extension: str, processed: np.ndarray,
                   comparison: np.ndarray, segmented: np.ndarray) -> dict:
    stem = uuid.uuid4().hex
    names = {
        "original": f"{stem}{extension}",
        "processed": f"{stem}_processed.png",
        "segmented": f"{stem}_segmented.png",
        "comparison": f"{stem}_comparison.jpg",
    }
    ok_p, png = cv2.imencode(".png", processed)
    ok_s, seg_png = cv2.imencode(".png", segmented)
    ok_c, jpg = cv2.imencode(".jpg", comparison, [cv2.IMWRITE_JPEG_QUALITY, 90])
    if not (ok_p and ok_s and ok_c):
        raise OSError("OpenCV could not encode the processed images")
    payloads = (("original", original_bytes), ("processed", png.tobytes()),
                ("segmented", seg_png.tobytes()), ("comparison", jpg.tobytes()))

    if backend() == "s3":
        written_keys: list[tuple[str, str]] = []
        try:
            for variant, payload in payloads:
                storage_s3.put(variant, names[variant], payload,
                               content_type_for(names[variant]))
                written_keys.append((variant, names[variant]))
        except Exception:
            # A half-written image set is worse than none: the database row
            # would point at objects that do not all exist.
            for variant, name in written_keys:
                storage_s3.delete(variant, name)
            raise
        return names

    written: list[Path] = []
    try:
        for variant, payload in payloads:
            target = variant_dir(variant) / names[variant]
            _atomic_write(target, payload)
            written.append(target)
    except OSError:
        for p in written:
            p.unlink(missing_ok=True)
        raise
    return names


def file_path(variant: str, name: str) -> Path:
    """The on-disk path. Local backend only — S3 objects have no path."""
    if backend() == "s3":
        raise RuntimeError(
            "file_path() is not available with the S3 backend; use read_bytes()"
        )
    path = (variant_dir(variant) / name).resolve()
    if variant_dir(variant).resolve() not in path.parents:  # path traversal guard
        raise ValueError("invalid path")
    return path


def read_bytes(variant: str, name: str) -> bytes:
    """Read a stored file from whichever backend is active.

    Raises FileNotFoundError when it is missing, from either backend, so
    callers handle one exception rather than two.
    """
    if backend() == "s3":
        return storage_s3.get(variant, name)
    path = file_path(variant, name)
    if not path.exists():
        raise FileNotFoundError(str(path))
    return path.read_bytes()


def exists(variant: str, name: str) -> bool:
    if backend() == "s3":
        return storage_s3.exists(variant, name)
    try:
        return file_path(variant, name).exists()
    except ValueError:
        return False


def imread(variant: str, name: str) -> np.ndarray | None:
    """Decode a stored image with OpenCV, from whichever backend is active.

    Raises FileNotFoundError when the file is missing and returns None when it
    exists but cannot be decoded, because callers answer those differently:
    404 for the first, 500 for the second.
    """
    data = read_bytes(variant, name)
    return cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)


def delete_files(names: dict[str, str]) -> None:
    for variant, name in names.items():
        if backend() == "s3":
            storage_s3.delete(variant, name)
            continue
        try:
            file_path(variant, name).unlink(missing_ok=True)
        except (OSError, ValueError) as exc:
            log.warning("Could not delete %s/%s: %s", variant, name, exc)
