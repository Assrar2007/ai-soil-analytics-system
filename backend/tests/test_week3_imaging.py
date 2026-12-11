"""Week 3 imaging features: EXIF orientation, GrabCut background removal, augmentation."""
import cv2
import numpy as np
import pytest

from backend.app.services.image_validation import (
    apply_orientation, read_exif_orientation, validate_image_bytes,
)
from backend.app.services.preprocessing import augment, preprocess, remove_background

from .conftest import register
from .fixtures import encode, jpeg_with_orientation, soil_like_texture

LIMITS = dict(max_bytes=8 * 1024 * 1024, min_side=100, max_pixels=40_000_000)
_seed = {"n": 3000}


def unique_jpg():
    _seed["n"] += 1
    return encode(soil_like_texture(seed=_seed["n"]), ".jpg")


# ---------------- EXIF orientation ----------------
def test_reads_orientation_tag():
    img = soil_like_texture(width=400, height=200, seed=41)
    for o in range(1, 9):
        assert read_exif_orientation(jpeg_with_orientation(img, o), "jpeg") == o


def test_no_exif_returns_none():
    assert read_exif_orientation(encode(soil_like_texture(seed=42)), "jpeg") is None
    assert read_exif_orientation(encode(soil_like_texture(seed=42), ".png"), "png") is None


def test_malformed_exif_does_not_crash():
    jpg = encode(soil_like_texture(seed=43))
    broken = jpg[:2] + b"\xff\xe1\x00\x08Exif\x00\x00" + jpg[2:]   # truncated TIFF
    assert read_exif_orientation(broken, "jpeg") is None


@pytest.mark.parametrize("orientation,expect_swapped", [
    (1, False), (2, False), (3, False), (4, False),
    (5, True), (6, True), (7, True), (8, True),
])
def test_orientation_applied_to_pixels(orientation, expect_swapped):
    img = soil_like_texture(width=400, height=200, seed=44)
    out, name = apply_orientation(img, orientation)
    swapped = out.shape[:2] == (400, 200)
    assert swapped is expect_swapped
    assert (name == "none") is (orientation == 1)


def test_upload_corrects_portrait_photo():
    """A landscape frame tagged 'rotate 90' must come out portrait."""
    img = soil_like_texture(width=400, height=200, seed=45)
    v = validate_image_bytes(jpeg_with_orientation(img, 6), "phone.jpg", **LIMITS)
    assert v.exif_orientation == 6
    assert v.orientation_applied == "rotate 90° clockwise"
    assert (v.width, v.height) == (200, 400)
    assert any("EXIF orientation 6 corrected" in c for c in v.checks)


def test_orientation_1_is_left_alone():
    img = soil_like_texture(width=400, height=200, seed=46)
    v = validate_image_bytes(jpeg_with_orientation(img, 1), "flat.jpg", **LIMITS)
    assert v.orientation_applied == "none" and (v.width, v.height) == (400, 200)


def test_orientation_recorded_in_api_response(client, auth):
    img = soil_like_texture(width=400, height=300, seed=47)
    data = jpeg_with_orientation(img, 8)
    r = client.post("/api/images", headers=auth, files={"file": ("rotated.jpg", data, "image/jpeg")})
    assert r.status_code == 201, r.text
    pre = r.json()["preprocessing"]
    assert pre["exif_orientation"] == 8
    assert pre["orientation_applied"] == "rotate 90° anticlockwise"
    step = next(s for s in pre["steps"] if s["step"] == "exif_orientation")
    assert step["params"]["exif_orientation"] == 8


# ---------------- GrabCut ----------------
def test_grabcut_separates_foreground():
    img = soil_like_texture(width=400, height=300, seed=48)
    img[:70, :] = (15, 15, 15)      # dark bands at top and bottom stand in for background
    img[-70:, :] = (15, 15, 15)
    masked, mask, info = remove_background(img)
    assert info["applied"] is True
    assert 0.1 < info["foreground_ratio"] < 0.95
    assert masked.shape == img.shape and mask.shape == img.shape[:2]
    assert set(np.unique(mask)) <= {0, 1}
    assert masked[mask == 0].sum() == 0      # background really is blacked out


def test_grabcut_keeps_frame_when_it_cannot_segment():
    flat = np.full((240, 240, 3), 120, np.uint8)
    masked, mask, info = remove_background(flat)
    assert info["applied"] is False
    assert info["foreground_ratio"] == 1.0
    assert np.array_equal(masked, flat)      # nothing destroyed


def test_segmented_variant_is_stored_and_served(client, auth):
    img = client.post("/api/images", headers=auth,
                      files={"file": ("s.jpg", unique_jpg(), "image/jpeg")}).json()
    assert "segmented" in img["urls"]
    r = client.get(img["urls"]["segmented"], headers=auth)
    assert r.status_code == 200 and r.headers["content-type"] == "image/png"
    decoded = cv2.imdecode(np.frombuffer(r.content, np.uint8), cv2.IMREAD_COLOR)
    assert decoded.shape == (512, 512, 3)
    assert img["preprocessing"]["segmentation"]["foreground_ratio"] > 0


def test_segmentation_does_not_alter_the_enhanced_image(client, auth):
    """The processed image keeps the full frame even when segmentation runs."""
    img = preprocess(soil_like_texture(seed=49), 256)
    assert img["processed"].shape == (256, 256, 3)
    assert (img["processed"] > 0).mean() > 0.95      # not blacked out


# ---------------- augmentation ----------------
def test_augment_returns_requested_count_and_shapes():
    img = soil_like_texture(width=300, height=300, seed=50)
    out = augment(img, count=4, seed=1)
    assert len(out) == 4
    assert [o["transform"] for o in out] == ["flip_horizontal", "rotate_90", "rotate_small",
                                             "brightness_contrast"]
    for o in out:
        assert o["image"].dtype == np.uint8 and o["image"].ndim == 3


def test_augment_is_deterministic():
    img = soil_like_texture(seed=51)
    a, b = augment(img, 4, seed=7), augment(img, 4, seed=7)
    assert all(np.array_equal(x["image"], y["image"]) for x, y in zip(a, b))


def test_augment_preserves_colour():
    """Mean hue must survive augmentation: colour is the feature of interest."""
    img = soil_like_texture(width=320, height=320, seed=52)
    base = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)[:, :, 1:].reshape(-1, 2).mean(0)
    for o in augment(img, 8, seed=3):
        after = cv2.cvtColor(o["image"], cv2.COLOR_BGR2LAB)[:, :, 1:].reshape(-1, 2).mean(0)
        assert np.all(np.abs(base - after) < 6), o["transform"]


def test_augmentation_preview_endpoint(client, auth):
    img = client.post("/api/images", headers=auth,
                      files={"file": ("a.jpg", unique_jpg(), "image/jpeg")}).json()
    r = client.get(f"/api/images/{img['id']}/augmentations?count=4", headers=auth)
    assert r.status_code == 200 and r.headers["content-type"] == "image/png"
    sheet = cv2.imdecode(np.frombuffer(r.content, np.uint8), cv2.IMREAD_COLOR)
    assert sheet is not None and sheet.shape[1] == 4 * 220

    assert client.get(f"/api/images/{img['id']}/augmentations?count=99", headers=auth).status_code == 422
    other, _ = register(client)
    assert client.get(f"/api/images/{img['id']}/augmentations", headers=other).status_code == 404
