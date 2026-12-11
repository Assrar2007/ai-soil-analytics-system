"""SYNTHETIC test images generated with NumPy/OpenCV.

These are NOT soil photographs and NOT part of any dataset. They exist only so
the automated tests can exercise validation and preprocessing reproducibly.
"""
import cv2
import numpy as np


def soil_like_texture(width=800, height=600, seed=1) -> np.ndarray:
    rng = np.random.default_rng(seed)
    base = np.zeros((height, width, 3), np.float32)
    base[:] = (40, 70, 110)  # brownish BGR
    noise = rng.normal(0, 25, (height, width, 1)).astype(np.float32)
    grains = cv2.GaussianBlur(rng.normal(0, 40, (height, width, 1)).astype(np.float32), (0, 0), 3)[..., None]
    img = base + noise + grains
    for _ in range(150):  # pebble-like blobs
        cx, cy = int(rng.integers(0, width)), int(rng.integers(0, height))
        r = int(rng.integers(2, 9))
        shade = float(rng.integers(-40, 40))
        cv2.circle(img, (cx, cy), r, (float(base[0, 0, 0] + shade), float(base[0, 0, 1] + shade), float(base[0, 0, 2] + shade)), -1)
    return np.clip(img, 0, 255).astype(np.uint8)


def encode(img: np.ndarray, ext: str = ".jpg") -> bytes:
    ok, buf = cv2.imencode(ext, img)
    assert ok
    return buf.tobytes()


def exif_app1(orientation: int) -> bytes:
    """A minimal EXIF APP1 segment carrying only the Orientation tag."""
    import struct
    tiff = b"II*\x00" + struct.pack("<I", 8)
    tiff += struct.pack("<H", 1)                                  # one IFD entry
    tiff += struct.pack("<HHI", 0x0112, 3, 1)                     # Orientation, SHORT, count 1
    tiff += struct.pack("<HH", orientation, 0)                    # value (padded to 4 bytes)
    tiff += struct.pack("<I", 0)                                  # no next IFD
    payload = b"Exif\x00\x00" + tiff
    return b"\xff\xe1" + struct.pack(">H", len(payload) + 2) + payload


def jpeg_with_orientation(img, orientation: int) -> bytes:
    """Encode img as JPEG and insert an EXIF Orientation tag."""
    jpg = encode(img, ".jpg")
    return jpg[:2] + exif_app1(orientation) + jpg[2:]
