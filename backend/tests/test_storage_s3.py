"""S3 storage backend (Week 8, deployment).

These run against `moto`, which implements the S3 protocol in-process. That is
materially stronger than mocking boto3: the requests boto3 builds are really
parsed, bucket and key semantics are really enforced, and a missing object
really raises NoSuchKey rather than whatever a mock was told to raise.

What they still do not prove: that real AWS S3 or real GCS accepts these calls
with real credentials. The difference is IAM policy, region and latency, none
of which moto models. See docs/DEPLOYMENT.md.
"""
from __future__ import annotations

import pytest

boto3 = pytest.importorskip("boto3")
moto = pytest.importorskip("moto")

from backend.app.config import settings
from backend.app.services import storage, storage_s3

BUCKET = "soil-analytics-test"


@pytest.fixture
def s3(monkeypatch):
    """A live in-process S3 with the app pointed at it."""
    with moto.mock_aws():
        client = boto3.client("s3", region_name="ap-south-1")
        client.create_bucket(
            Bucket=BUCKET,
            CreateBucketConfiguration={"LocationConstraint": "ap-south-1"},
        )
        monkeypatch.setattr(settings, "s3_bucket", BUCKET, raising=False)
        monkeypatch.setattr(settings, "s3_prefix", "soil-analytics", raising=False)
        monkeypatch.setattr(settings, "s3_region", "ap-south-1", raising=False)
        monkeypatch.setattr(settings, "s3_endpoint_url", "", raising=False)
        storage_s3.reset_client()
        yield client
        storage_s3.reset_client()


# ------------------------------------------------------- backend selection

def test_local_is_the_default(monkeypatch):
    monkeypatch.setattr(settings, "s3_bucket", "", raising=False)
    assert storage.backend() == "local"


def test_setting_a_bucket_switches_backend(s3):
    assert storage.backend() == "s3"


def test_file_path_refuses_on_s3_rather_than_returning_a_wrong_path(s3):
    """An S3 object has no filesystem path; returning one would be a lie."""
    with pytest.raises(RuntimeError, match="read_bytes"):
        storage.file_path("original", "abc.jpg")


# ------------------------------------------------------------ round trips

def test_put_and_get_round_trip(s3):
    storage_s3.put("original", "photo.jpg", b"\xff\xd8soil-bytes", "image/jpeg")
    assert storage_s3.get("original", "photo.jpg") == b"\xff\xd8soil-bytes"


def test_read_bytes_goes_through_the_s3_backend(s3):
    storage_s3.put("processed", "p.png", b"PNGDATA", "image/png")
    assert storage.read_bytes("processed", "p.png") == b"PNGDATA"


def test_a_missing_object_raises_filenotfound_like_the_local_backend(s3):
    """Both backends must raise the same exception so callers handle one."""
    with pytest.raises(FileNotFoundError):
        storage.read_bytes("original", "never-uploaded.jpg")


def test_exists_reports_correctly(s3):
    assert storage.exists("original", "nope.jpg") is False
    storage_s3.put("original", "yes.jpg", b"x", "image/jpeg")
    assert storage.exists("original", "yes.jpg") is True


def test_delete_removes_the_object(s3):
    storage_s3.put("original", "gone.jpg", b"x", "image/jpeg")
    storage.delete_files({"original": "gone.jpg"})
    assert storage.exists("original", "gone.jpg") is False


def test_deleting_a_missing_object_does_not_raise(s3):
    """A failed delete leaves an orphan, which costs money but breaks nothing."""
    storage.delete_files({"original": "was-never-there.jpg"})


# ------------------------------------------------------------------- keys

def test_keys_are_namespaced_by_prefix_and_variant(s3):
    storage_s3.put("segmented", "s.png", b"x", "image/png")
    keys = [o["Key"] for o in s3.list_objects_v2(Bucket=BUCKET).get("Contents", [])]
    assert keys == ["soil-analytics/segmented/s.png"]


def test_an_empty_prefix_is_handled_without_a_leading_slash(s3, monkeypatch):
    monkeypatch.setattr(settings, "s3_prefix", "", raising=False)
    assert storage_s3.key_for("original", "a.jpg") == "original/a.jpg"


@pytest.mark.parametrize("name", ["../escape.jpg", "a/b.jpg", "..", "", "x\\y.jpg"])
def test_crafted_names_cannot_escape_their_prefix(s3, name):
    """The same guard the local backend applies to path traversal."""
    with pytest.raises(ValueError):
        storage_s3.key_for("original", name)


def test_an_unknown_variant_is_refused(s3):
    with pytest.raises(ValueError):
        storage_s3.key_for("not-a-variant", "a.jpg")


def test_content_type_is_set_from_the_filename(s3):
    storage_s3.put("processed", "p.png", b"x", storage.content_type_for("p.png"))
    head = s3.head_object(Bucket=BUCKET, Key="soil-analytics/processed/p.png")
    assert head["ContentType"] == "image/png"


# -------------------------------------------------- the whole image set

def _image_set():
    import numpy as np
    img = np.full((64, 64, 3), 120, dtype=np.uint8)
    return b"\xff\xd8original-jpeg-bytes", ".jpg", img, img, img


def test_save_image_set_writes_all_four_variants_to_s3(s3):
    names = storage.save_image_set(*_image_set())
    assert set(names) == {"original", "processed", "segmented", "comparison"}
    for variant, name in names.items():
        assert storage.exists(variant, name), f"{variant} was not written"


def test_a_saved_set_can_be_decoded_back_through_imread(s3):
    names = storage.save_image_set(*_image_set())
    decoded = storage.imread("processed", names["processed"])
    assert decoded is not None
    assert decoded.shape[2] == 3


def test_a_partial_failure_leaves_no_orphan_objects(s3, monkeypatch):
    """A half-written set would leave the database pointing at missing objects."""
    real_put = storage_s3.put
    calls = {"n": 0}

    def fail_on_third(variant, name, data, content_type):
        calls["n"] += 1
        if calls["n"] == 3:
            raise storage_s3.StorageError("simulated S3 outage mid-upload")
        return real_put(variant, name, data, content_type)

    monkeypatch.setattr(storage_s3, "put", fail_on_third)
    with pytest.raises(storage_s3.StorageError):
        storage.save_image_set(*_image_set())

    remaining = s3.list_objects_v2(Bucket=BUCKET).get("Contents", [])
    assert remaining == [], f"orphan objects left behind: {[o['Key'] for o in remaining]}"


# ------------------------------------------- end to end through the real API

def test_upload_and_download_an_image_entirely_through_s3(client, auth, s3):
    """The strongest check here: the real endpoints, with nothing on local disk.

    storage.py passing is not enough - the routers used to call file_path()
    and FileResponse(), neither of which an S3 object can satisfy.
    """
    from backend.tests.fixtures import soil_like_texture, encode

    upload = client.post(
        "/api/images",
        headers=auth,
        files={"file": ("field.jpg", encode(soil_like_texture()), "image/jpeg")},
    )
    assert upload.status_code == 201, upload.text
    image_id = upload.json()["id"]

    # Every object must be in the bucket, and nothing on disk.
    keys = [o["Key"] for o in s3.list_objects_v2(Bucket=BUCKET).get("Contents", [])]
    assert len(keys) == 4, f"expected 4 objects, got {keys}"

    # And each variant must come back down through the API.
    for variant in ("original", "processed", "segmented", "comparison"):
        got = client.get(f"/api/images/{image_id}/file/{variant}", headers=auth)
        assert got.status_code == 200, f"{variant}: {got.status_code} {got.text[:200]}"
        assert len(got.content) > 0


def test_a_missing_s3_object_is_a_404_not_a_500(client, auth, s3):
    """A deleted object must read as "missing from storage", not a crash."""
    from backend.tests.fixtures import soil_like_texture, encode

    upload = client.post("/api/images", headers=auth,
                         files={"file": ("f.jpg", encode(soil_like_texture()), "image/jpeg")})
    image_id = upload.json()["id"]

    for key in [o["Key"] for o in s3.list_objects_v2(Bucket=BUCKET)["Contents"]]:
        s3.delete_object(Bucket=BUCKET, Key=key)

    got = client.get(f"/api/images/{image_id}/file/original", headers=auth)
    assert got.status_code == 404
    assert "missing from storage" in got.text
