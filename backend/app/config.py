"""Application settings loaded from environment variables / the .env file."""
import os
import secrets
import logging
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

log = logging.getLogger("soil")


def _int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError:
        log.warning("Ignoring invalid integer for %s=%r, using %s", name, raw, default)
        return default


def normalise_database_url(url: str) -> str:
    """Accept the DATABASE_URL shapes hosting platforms actually hand out.

    Render, Heroku, Railway and Fly all supply `postgres://user:pass@host/db`.
    SQLAlchemy 2 removed the `postgres` dialect name, so that exact string
    fails at startup with:

        Can't load plugin: sqlalchemy.dialects:postgres

    which reads like a missing dependency rather than a URL that needs one
    word changed. Normalising here means the same value works whether it came
    from a hosting platform or from a hand-written .env.

    `postgresql://` without a driver is also normalised, so the driver this
    project pins (psycopg2) is the one used rather than whatever SQLAlchemy
    happens to default to.
    """
    if url.startswith("postgres://"):
        return "postgresql+psycopg2://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg2://" + url[len("postgresql://"):]
    return url


class Settings:
    def __init__(self) -> None:
        self.database_url: str = normalise_database_url(os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg2://soil_user:CHANGE_ME@localhost:5432/soil_analytics",
        ))
        secret = os.getenv("SECRET_KEY", "")
        if not secret or secret.startswith("CHANGE_ME"):
            # Safe fallback for a first run: random per process (logins reset on restart).
            secret = secrets.token_hex(32)
            self.secret_key_is_temporary = True
        else:
            self.secret_key_is_temporary = False
        self.secret_key: str = secret

        storage = Path(os.getenv("STORAGE_DIR", "storage"))
        self.storage_dir: Path = storage if storage.is_absolute() else PROJECT_ROOT / storage

        self.max_upload_bytes: int = _int("MAX_UPLOAD_MB", 8) * 1024 * 1024
        self.min_image_side: int = _int("MIN_IMAGE_SIDE", 100)
        self.max_image_pixels: int = _int("MAX_IMAGE_PIXELS", 40_000_000)
        self.processed_size: int = _int("PROCESSED_SIZE", 512)
        self.token_expire_hours: int = _int("TOKEN_EXPIRE_HOURS", 12)
        self.frontend_dir: Path = PROJECT_ROOT / "frontend"

        # Object storage (Week 8, deployment). Local disk unless S3_BUCKET is
        # set. Credentials are NOT read here: boto3 resolves them from the
        # environment, the shared credentials file or an instance role, so this
        # project never stores an AWS secret of its own.
        self.s3_bucket: str = os.getenv("S3_BUCKET", "").strip()
        self.s3_prefix: str = os.getenv("S3_PREFIX", "soil-analytics").strip()
        self.s3_region: str = os.getenv("S3_REGION", "").strip()
        # Set for GCS, MinIO, R2 or Spaces; leave empty for AWS S3.
        self.s3_endpoint_url: str = os.getenv("S3_ENDPOINT_URL", "").strip()

        # Sarvam AI text-to-speech (Week 8). Optional: with no key the app uses
        # the browser's own voice. The key is read here and never logged.
        self.sarvam_api_key: str = os.getenv("SARVAM_API_KEY", "").strip()
        self.sarvam_model: str = os.getenv("SARVAM_MODEL", "bulbul:v3").strip() or "bulbul:v3"
        self.sarvam_speaker: str = os.getenv("SARVAM_SPEAKER", "shubh").strip() or "shubh"
        self.sarvam_sample_rate: int = _int("SARVAM_SAMPLE_RATE", 22050)
        self.sarvam_timeout: float = float(_int("SARVAM_TIMEOUT_SECONDS", 30))
        pace = os.getenv("SARVAM_PACE", "").strip()
        try:
            self.sarvam_pace: float = float(pace) if pace else 1.0
        except ValueError:
            log.warning("Ignoring invalid SARVAM_PACE=%r, using 1.0", pace)
            self.sarvam_pace = 1.0


settings = Settings()

# Defence against decompression bombs: OpenCV refuses to decode images larger than this.
# Must be set before cv2 is imported anywhere.
os.environ.setdefault("OPENCV_IO_MAX_IMAGE_PIXELS", str(settings.max_image_pixels))
