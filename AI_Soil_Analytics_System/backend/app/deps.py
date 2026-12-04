"""Shared FastAPI dependencies."""
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .database import get_db
from .models import Farmer
from .security import decode_token

COOKIE_NAME = "soil_session"
bearer_scheme = HTTPBearer(auto_error=False, description="Paste the access_token returned by /api/auth/login")


def get_current_farmer(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Farmer:
    token = credentials.credentials if credentials else request.cookies.get(COOKIE_NAME)
    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not logged in. Log in or send 'Authorization: Bearer <token>'.")
    farmer_id = decode_token(token)
    if farmer_id is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session is invalid or has expired. Please log in again.")
    farmer = db.get(Farmer, farmer_id)
    if farmer is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Account no longer exists. Please register again.")
    return farmer
