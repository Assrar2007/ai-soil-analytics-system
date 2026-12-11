"""S3-compatible object storage backend (Week 8, deployment).

Local disk is the default and stays the default. This backend activates only
when `S3_BUCKET` is set, and it speaks plain S3, so it works with AWS S3,
Google Cloud Storage's S3-compatible endpoint, MinIO, Cloudflare R2 or
DigitalOcean Spaces — anything that implements the protocol.

HOW FAR THIS HAS BEEN VERIFIED:

    Tested against `moto`, which implements the S3 protocol in-process. That is
    materially stronger than mocking the HTTP calls: the requests boto3 builds
    are really parsed, bucket and key semantics are really enforced, and a
    missing object really raises NoSuchKey. The same tests run unchanged
    against MinIO by pointing S3_ENDPOINT_URL at it.

    It has NOT been run against real AWS S3 or real GCS from this project; the
    development sandbox has no credentials and no network route to either.
    Protocol-correct is not the same as deployed, and the difference is mostly
    IAM policy, region and latency.

Why boto3 rather than the AWS CLI or raw signing: boto3 handles SigV4,
retries with exponential backoff, and multipart uploads. Hand-rolling request
signing to avoid a dependency would be the wrong trade for a file this small.
"""
from __future__ import annotations

import logging
from functools import lru_cache

from ..config import settings

log = logging.getLogger("soil")

VARIANTS = ("original", "processed", "segmented", "comparison")


class StorageError(Exception):
    """Raised when an object cannot be written, read or deleted."""


@lru_cache(maxsize=1)
def _client():
    """One cached boto3 client.

    boto3 is imported here rather than at module import so that a project
    running on local disk never needs it installed. `requirements.txt` lists it
    as optional for exactly this reason.
    """
    try:
        import boto3
        from botocore.config import Config
    except ImportError as exc:  # pragma: no cover - import guard
        raise StorageError(
            "S3_BUCKET is set but boto3 is not installed. "
            "Run: pip install -r requirements-s3.txt"
        ) from exc

    return boto3.client(
        "s3",
        endpoint_url=settings.s3_endpoint_url or None,
        region_name=settings.s3_region or None,
        # Credentials are deliberately NOT passed here. boto3 resolves them
        # from the environment, the shared credentials file, or the instance
        # role — which is what you want in a deployment, and means this project
        # never stores an AWS secret of its own.
        config=Config(
            retries={"max_attempts": 3, "mode": "standard"},
            signature_version="s3v4",
        ),
    )


def reset_client() -> None:
    """Drop the cached client. Used by tests that change the endpoint."""
    _client.cache_clear()


def key_for(variant: str, name: str) -> str:
    """The object key for a stored file.

    Keys are prefixed by variant so a bucket shared with other data stays
    navigable, and `S3_PREFIX` allows one bucket to serve several deployments.
    """
    if variant not in VARIANTS:
        raise ValueError(f"unknown variant {variant!r}")
    if "/" in name or "\\" in name or name in ("", ".", ".."):
        # The same guard the local backend applies: a crafted filename must not
        # be able to climb out of its prefix.
        raise ValueError(f"invalid object name {name!r}")
    prefix = settings.s3_prefix.strip("/")
    return f"{prefix}/{variant}/{name}" if prefix else f"{variant}/{name}"


def put(variant: str, name: str, data: bytes, content_type: str) -> str:
    key = key_for(variant, name)
    try:
        _client().put_object(Bucket=settings.s3_bucket, Key=key, Body=data,
                             ContentType=content_type)
    except Exception as exc:  # noqa: BLE001 - boto3 raises many client errors
        raise StorageError(f"Could not write {key} to S3: {exc}") from exc
    return key


def get(variant: str, name: str) -> bytes:
    key = key_for(variant, name)
    try:
        return _client().get_object(Bucket=settings.s3_bucket, Key=key)["Body"].read()
    except Exception as exc:  # noqa: BLE001
        if _is_missing(exc):
            raise FileNotFoundError(key) from exc
        raise StorageError(f"Could not read {key} from S3: {exc}") from exc


def exists(variant: str, name: str) -> bool:
    try:
        _client().head_object(Bucket=settings.s3_bucket, Key=key_for(variant, name))
        return True
    except Exception as exc:  # noqa: BLE001
        if _is_missing(exc):
            return False
        raise StorageError(f"Could not check S3 object: {exc}") from exc


def delete(variant: str, name: str) -> None:
    key = key_for(variant, name)
    try:
        _client().delete_object(Bucket=settings.s3_bucket, Key=key)
    except Exception as exc:  # noqa: BLE001
        # A failed delete leaves an orphan object, which costs money but breaks
        # nothing. Log it rather than failing the farmer's delete request.
        log.warning("Could not delete %s from S3: %s", key, exc)


def _is_missing(exc: Exception) -> bool:
    """True for "no such key" / 404, across the shapes boto3 reports it in."""
    code = getattr(exc, "response", {}).get("Error", {}).get("Code", "")
    if code in ("NoSuchKey", "404", "NotFound"):
        return True
    status = getattr(exc, "response", {}).get("ResponseMetadata", {}).get("HTTPStatusCode")
    return status == 404
