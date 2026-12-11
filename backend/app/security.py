"""Password hashing (PBKDF2-SHA256, standard library) and JWT access tokens (HS256).

Tokens are standards-compliant JSON Web Tokens (RFC 7519) issued with PyJWT.
Claims used:
    sub  subject  - the farmer's id, as a string (the RFC requires a string)
    exp  expiry   - set from TOKEN_EXPIRE_HOURS; PyJWT rejects expired tokens
    iat  issued   - when the token was created
    jti  token id - a random identifier, so individual tokens can be told apart
    typ            - "access", to distinguish future token kinds
"""
import hashlib
import hmac
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import jwt

from .config import settings

PBKDF2_ITERATIONS = 240_000
JWT_ALGORITHM = "HS256"


# ---------------------------------------------------------------- passwords
def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, iterations, salt_hex, digest_hex = stored.split("$")
        if algo != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), int(iterations))
        return hmac.compare_digest(digest.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


# ---------------------------------------------------------------- JWT
def create_token(farmer_id: int) -> tuple[str, int]:
    """Return (encoded JWT, lifetime in seconds)."""
    ttl = settings.token_expire_hours * 3600
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(farmer_id),
        "iat": now,
        "exp": now + timedelta(seconds=ttl),
        "jti": uuid.uuid4().hex,
        "typ": "access",
    }
    token = jwt.encode(payload, settings.secret_key, algorithm=JWT_ALGORITHM)
    return token, ttl


def decode_token(token: str) -> int | None:
    """Return the farmer id if the JWT is authentic and unexpired, else None.

    Only HS256 is accepted, so a token whose header claims "alg": "none" or
    another algorithm is rejected rather than trusted.
    """
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[JWT_ALGORITHM],
            options={"require": ["sub", "exp"]},
        )
    except jwt.InvalidTokenError:
        return None
    if payload.get("typ") != "access":
        return None
    try:
        return int(payload["sub"])
    except (KeyError, TypeError, ValueError):
        return None
