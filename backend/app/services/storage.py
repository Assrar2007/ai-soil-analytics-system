"""File storage for uploaded and processed images (metadata lives in PostgreSQL)."""
from __future__ import annotations

import logging
import os
import uuid
from pathlib import Path

from ..config import settings  # noqa: F401
import cv2
import numpy as np

log = logging.getLogger("soil")
VARIANTS = ("original", "processed", "comparison")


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


def save_image_set(original_bytes: bytes, extension: str, processed: np.ndarray, comparison: np.ndarray) -> dict:
    stem = uuid.uuid4().hex
    names = {
        "original": f"{stem}{extension}",
        "processed": f"{stem}_processed.png",
        "comparison": f"{stem}_comparison.jpg",
    }
    ok_p, png = cv2.imencode(".png", processed)
    ok_c, jpg = cv2.imencode(".jpg", comparison, [cv2.IMWRITE_JPEG_QUALITY, 90])
    if not (ok_p and ok_c):
        raise OSError("OpenCV could not encode the processed images")
    written: list[Path] = []
    try:
        for variant, payload in (("original", original_bytes), ("processed", png.tobytes()), ("comparison", jpg.tobytes())):
            target = variant_dir(variant) / names[variant]
            _atomic_write(target, payload)
            written.append(target)
    except OSError:
        for p in written:
            p.unlink(missing_ok=True)
        raise
    return names


def file_path(variant: str, name: str) -> Path:
    path = (variant_dir(variant) / name).resolve()
    if variant_dir(variant).resolve() not in path.parents:  # path traversal guard
        raise ValueError("invalid path")
    return path


def delete_files(names: dict[str, str]) -> None:
    for variant, name in names.items():
        try:
            file_path(variant, name).unlink(missing_ok=True)
        except (OSError, ValueError) as exc:
            log.warning("Could not delete %s/%s: %s", variant, name, exc)
