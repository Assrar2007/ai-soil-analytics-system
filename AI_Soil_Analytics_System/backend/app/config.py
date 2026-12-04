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


class Settings:
    def __init__(self) -> None:
        self.database_url: str = os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg2://soil_user:CHANGE_ME@localhost:5432/soil_analytics",
        )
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


settings = Settings()

# Defence against decompression bombs: OpenCV refuses to decode images larger than this.
# Must be set before cv2 is imported anywhere.
os.environ.setdefault("OPENCV_IO_MAX_IMAGE_PIXELS", str(settings.max_image_pixels))
