import struct
import zlib

import cv2
import numpy as np
import pytest

from backend.app.config import settings

from .conftest import VALID_TEST, register
from .fixtures import encode, soil_like_texture

_seed = {"n": 100}


def unique_jpg():
    _seed["n"] += 1
    return encode(soil_like_texture(seed=_seed["n"]), ".jpg")


def upload(client, headers, name, data, mime="image/jpeg", **form):
    return client.post("/api/images", headers=headers, files={"file": (name, data, mime)}, data=form)


def test_upload_valid_jpeg_full_record(client, auth):
    r = upload(client, auth, "field photo.JPG", unique_jpg())
    assert r.status_code == 201, r.text
    img = r.json()
    assert img["image_format"] == "jpeg" and (img["width"], img["height"]) == (800, 600)
    assert (img["processed_width"], img["processed_height"]) == (512, 512)
    assert len(img["sha256"]) == 64 and img["soil_test_id"] is None
    steps = [s["step"] for s in img["preprocessing"]["steps"]]
    assert steps == ["decode", "exif_orientation", "resize_and_center_crop", "bilateral_denoise",
                     "grabcut_background_removal", "clahe_on_lightness", "not_applied"]
    assert img["preprocessing"]["orientation_applied"] == "none"
    assert "foreground_ratio" in img["preprocessing"]["segmentation"]
    assert img["quality"]["acceptable"] is True
    assert img["color_features"]["mean_hex"].startswith("#") and len(img["color_features"]["dominant_colors"]) == 3
    assert abs(sum(d["share"] for d in img["color_features"]["dominant_colors"]) - 1) < 0.01
    assert len(img["preprocessing"]["validation_checks"]) >= 7

    for variant, mime in [("original", "image/jpeg"), ("processed", "image/png"),
                          ("segmented", "image/png"), ("comparison", "image/jpeg")]:
        f = client.get(img["urls"][variant], headers=auth)
        assert f.status_code == 200 and f.headers["content-type"] == mime
        decoded = cv2.imdecode(np.frombuffer(f.content, np.uint8), cv2.IMREAD_COLOR)
        assert decoded is not None
    processed = cv2.imdecode(np.frombuffer(client.get(img["urls"]["processed"], headers=auth).content, np.uint8), cv2.IMREAD_COLOR)
    assert processed.shape == (512, 512, 3)


@pytest.mark.parametrize("ext,mime", [(".png", "image/png"), (".webp", "image/webp")])
def test_upload_png_and_webp(client, auth, ext, mime):
    _seed["n"] += 1
    r = upload(client, auth, f"soil{ext}", encode(soil_like_texture(seed=_seed["n"]), ext), mime)
    assert r.status_code == 201, r.text
    assert r.json()["image_format"] == ext[1:]


def test_grayscale_and_rgba_accepted(client, auth):
    gray = cv2.cvtColor(soil_like_texture(seed=900), cv2.COLOR_BGR2GRAY)
    assert upload(client, auth, "gray.png", encode(gray, ".png"), "image/png").status_code == 201
    rgba = cv2.cvtColor(soil_like_texture(seed=901), cv2.COLOR_BGR2BGRA)
    rgba[:, :, 3] = 128
    assert upload(client, auth, "alpha.png", encode(rgba, ".png"), "image/png").status_code == 201


def test_portrait_image_center_cropped(client, auth):
    tall = soil_like_texture(width=300, height=900, seed=902)
    img = upload(client, auth, "tall.jpg", encode(tall)).json()
    crop = next(s for s in img["preprocessing"]["steps"] if s["step"] == "resize_and_center_crop")["params"]
    assert crop["resized_to"] == [512, 1536] and crop["crop_box_xywh"] == [0, 512, 512, 512]
    assert crop["interpolation"] == "INTER_CUBIC"  # enlarged


def test_link_to_soil_test(client, auth):
    tid = client.post("/api/soil-tests", headers=auth, json=VALID_TEST).json()["id"]
    r = upload(client, auth, "a.jpg", unique_jpg(), soil_test_id=str(tid))
    assert r.status_code == 201 and r.json()["soil_test_id"] == tid
    linked = client.get(f"/api/soil-tests/{tid}/images", headers=auth).json()
    assert [i["id"] for i in linked] == [r.json()["id"]]
    assert client.get(f"/api/images?soil_test_id={tid}", headers=auth).json()["total"] == 1
    # empty string means "no link" (what an HTML form sends)
    assert upload(client, auth, "b.jpg", unique_jpg(), soil_test_id="").json()["soil_test_id"] is None


def test_link_errors(client, auth):
    other, _ = register(client)
    foreign = client.post("/api/soil-tests", headers=other, json=VALID_TEST).json()["id"]
    assert upload(client, auth, "a.jpg", unique_jpg(), soil_test_id=str(foreign)).status_code == 404
    assert upload(client, auth, "a.jpg", unique_jpg(), soil_test_id="999999").status_code == 404
    assert upload(client, auth, "a.jpg", unique_jpg(), soil_test_id="abc").status_code == 422
    assert upload(client, auth, "a.jpg", unique_jpg(), soil_test_id="-4").status_code == 422


def test_patch_link_and_unlink(client, auth):
    tid = client.post("/api/soil-tests", headers=auth, json=VALID_TEST).json()["id"]
    iid = upload(client, auth, "a.jpg", unique_jpg()).json()["id"]
    assert client.patch(f"/api/images/{iid}", headers=auth, json={"soil_test_id": tid}).json()["soil_test_id"] == tid
    assert client.patch(f"/api/images/{iid}", headers=auth, json={"soil_test_id": None}).json()["soil_test_id"] is None
    assert client.patch(f"/api/images/{iid}", headers=auth, json={"soil_test_id": 999999}).status_code == 404


# ---------------- validation failures ----------------
def png_bytes(w=200, h=200):
    return encode(soil_like_texture(width=w, height=h, seed=7), ".png")


def fake_png_header(width, height):
    """A tiny but valid-looking PNG whose header claims a huge size (decompression-bomb style)."""
    sig = b"\x89PNG\r\n\x1a\n"
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    return sig + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(b"\x00" * 100)) + chunk(b"IEND", b"")


@pytest.mark.parametrize("name,data,status,check", [
    ("notes.txt", b"hello", 415, "extension"),
    ("noext", b"hello", 415, "extension"),
    ("anim.gif", b"GIF89a....", 415, "extension"),
    ("empty.jpg", b"", 400, "not_empty"),
    ("fake.jpg", b"This is plain text pretending to be a JPEG", 415, "magic_bytes"),
    ("doc.jpg", b"%PDF-1.7 fake pdf content", 415, "magic_bytes"),
    ("gif-inside.png", b"GIF89a" + b"\x00" * 50, 415, "magic_bytes"),
    ("bomb.png", fake_png_header(30000, 30000), 422, "max_pixels"),
])
def test_rejections(client, auth, name, data, status, check):
    r = upload(client, auth, name, data, "image/jpeg")
    assert r.status_code == status, r.text
    assert r.headers.get("x-failed-check") == check
    assert r.json()["detail"]


def test_extension_content_mismatch(client, auth):
    r = upload(client, auth, "really_png.jpg", png_bytes(), "image/jpeg")
    assert r.status_code == 415 and "does not match" in r.json()["detail"]


def test_client_content_type_is_not_trusted(client, auth):
    # wrong Content-Type header but genuine JPEG content -> accepted
    assert upload(client, auth, "ok.jpg", unique_jpg(), "text/plain").status_code == 201


def test_truncated_files(client, auth):
    jpg = unique_jpg()
    r = upload(client, auth, "cut.jpg", jpg[: len(jpg) // 2])
    assert r.status_code == 422 and r.headers["x-failed-check"] == "complete_file"
    png = png_bytes()
    r = upload(client, auth, "cut.png", png[: len(png) - 40], "image/png")
    assert r.status_code == 422 and r.headers["x-failed-check"] == "complete_file"


def test_partially_corrupted_jpeg_never_crashes(client, auth):
    """Known limitation (documented in README): libjpeg can recover a JPEG whose middle
    bytes are damaged and OpenCV then decodes it (with visual artefacts). The guarantee is
    that the server never crashes: it either accepts the decodable image or returns 422."""
    jpg = bytearray(unique_jpg())
    for i in range(700, len(jpg) - 2):
        jpg[i] = 0xFF if i % 2 else 0x00
    r = upload(client, auth, "corrupt.jpg", bytes(jpg))
    assert r.status_code in (201, 422)


def test_garbage_after_valid_signature(client, auth):
    data = b"\xff\xd8\xff\xe0" + b"\x13" * 500 + b"\xff\xd9"
    r = upload(client, auth, "garbage.jpg", data)
    assert r.status_code == 422 and r.headers["x-failed-check"] == "decodable"


def test_too_small(client, auth):
    r = upload(client, auth, "tiny.png", encode(soil_like_texture(width=80, height=300, seed=3), ".png"), "image/png")
    assert r.status_code == 422 and r.headers["x-failed-check"] == "min_dimensions"


def test_too_large_file(client, auth, monkeypatch):
    monkeypatch.setattr(settings, "max_upload_bytes", 50_000)
    r = upload(client, auth, "big.jpg", unique_jpg())
    assert r.status_code == 413 and r.headers["x-failed-check"] == "max_size"


def test_huge_request_rejected_early(client, auth):
    big = b"\xff\xd8\xff" + b"0" * (settings.max_upload_bytes + 2 * 1024 * 1024)
    r = upload(client, auth, "huge.jpg", big)
    assert r.status_code == 413


def test_missing_file_field(client, auth):
    r = client.post("/api/images", headers=auth, data={"soil_test_id": ""})
    assert r.status_code == 400 and r.headers["x-failed-check"] == "file_present"


def test_path_like_filename_sanitised(client, auth):
    r = upload(client, auth, "../../etc/evil.jpg", unique_jpg())
    assert r.status_code == 201 and r.json()["original_filename"] == "evil.jpg"
    r = upload(client, auth, "C:\\Users\\x\\photo.jpg", unique_jpg())
    assert r.json()["original_filename"] == "photo.jpg"


def test_duplicate_upload(client, auth):
    data = unique_jpg()
    first = upload(client, auth, "a.jpg", data).json()["id"]
    r = upload(client, auth, "renamed.jpg", data)
    assert r.status_code == 409 and r.headers["x-existing-image-id"] == str(first)
    other, _ = register(client)
    assert upload(client, other, "a.jpg", data).status_code == 201  # duplicates are per farmer


def test_quality_warnings(client, auth):
    dark = (soil_like_texture(seed=11).astype(np.float32) * 0.15).astype(np.uint8)
    q = upload(client, auth, "dark.jpg", encode(dark)).json()["quality"]
    assert q["acceptable"] is False and any("dark" in w for w in q["warnings"])
    blurry = cv2.GaussianBlur(soil_like_texture(seed=12), (0, 0), 12)
    q = upload(client, auth, "blur.jpg", encode(blurry)).json()["quality"]
    assert any("blurry" in w for w in q["warnings"])


def test_validate_only_does_not_save(client, auth):
    before = client.get("/api/images", headers=auth).json()["total"]
    r = client.post("/api/images/validate", files={"file": ("v.jpg", unique_jpg(), "image/jpeg")})
    assert r.status_code == 200 and r.json()["valid"] is True and len(r.json()["checks"]) >= 7
    assert client.get("/api/images", headers=auth).json()["total"] == before
    r = client.post("/api/images/validate", files={"file": ("v.jpg", b"nope", "image/jpeg")})
    assert r.status_code == 415


def test_ownership_and_files(client, auth):
    other, _ = register(client)
    img = upload(client, auth, "mine.jpg", unique_jpg()).json()
    assert client.get(f"/api/images/{img['id']}", headers=other).status_code == 404
    assert client.get(img["urls"]["original"], headers=other).status_code == 404
    assert client.delete(f"/api/images/{img['id']}", headers=other).status_code == 404
    assert client.get(f"/api/images/{img['id']}/file/secret", headers=auth).status_code == 422


def test_delete_removes_files(client, auth):
    img = upload(client, auth, "del.jpg", unique_jpg()).json()
    files = list(settings.storage_dir.rglob("*"))
    count_before = len([f for f in files if f.is_file()])
    assert client.delete(f"/api/images/{img['id']}", headers=auth).status_code == 204
    count_after = len([f for f in settings.storage_dir.rglob("*") if f.is_file()])
    assert count_before - count_after == 4   # original, processed, segmented, comparison
    assert client.get(f"/api/images/{img['id']}", headers=auth).status_code == 404


def test_missing_file_on_disk(client, auth):
    img = upload(client, auth, "gone.jpg", unique_jpg()).json()
    from backend.app import database
    from backend.app.models import SoilImage
    with database._SessionLocal() as db:
        name = db.get(SoilImage, img["id"]).processed_filename
    (settings.storage_dir / "processed" / name).unlink()
    r = client.get(img["urls"]["processed"], headers=auth)
    assert r.status_code == 404 and "missing from storage" in r.json()["detail"]


def test_list_images_pagination(client):
    headers, _ = register(client)
    for _ in range(3):
        upload(client, headers, "p.jpg", unique_jpg())
    page = client.get("/api/images?limit=2", headers=headers).json()
    assert page["total"] == 3 and len(page["items"]) == 2
    assert client.get("/api/images?limit=500", headers=headers).status_code == 422


def test_dashboard_summary(client):
    headers, farmer = register(client, "Dash Board")
    tid = client.post("/api/soil-tests", headers=headers, json=VALID_TEST).json()["id"]
    upload(client, headers, "d.jpg", unique_jpg(), soil_test_id=str(tid))
    upload(client, headers, "e.jpg", unique_jpg())
    s = client.get("/api/dashboard/summary", headers=headers).json()
    assert s["farmer"]["full_name"] == "Dash Board"
    assert (s["soil_test_count"], s["image_count"], s["linked_image_count"]) == (1, 2, 1)
    assert s["recent_tests"][0]["image_count"] == 1 and len(s["recent_images"]) == 2
