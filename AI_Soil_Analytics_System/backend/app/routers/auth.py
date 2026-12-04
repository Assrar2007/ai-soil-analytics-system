"""Farmer registration, login, logout and profile (example-inspired optional feature)."""
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import COOKIE_NAME, get_current_farmer
from ..models import Farmer
from ..schemas import FarmerLogin, FarmerOut, FarmerRegister, FarmerUpdate, TokenOut
from ..security import create_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["Farmers & authentication"])


def _issue(response: Response, farmer: Farmer) -> TokenOut:
    token, ttl = create_token(farmer.id)
    # HttpOnly cookie lets the browser UI (and <img> tags) authenticate; API clients use the bearer token.
    response.set_cookie(COOKIE_NAME, token, max_age=ttl, httponly=True, samesite="lax", path="/")
    return TokenOut(access_token=token, expires_in_seconds=ttl, farmer=FarmerOut.model_validate(farmer))


@router.post("/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED,
             summary="Register a farmer account (also logs in)")
def register(body: FarmerRegister, response: Response, db: Session = Depends(get_db)):
    if db.scalar(select(Farmer.id).where(Farmer.email == body.email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists. Log in instead.")
    farmer = Farmer(full_name=body.full_name, email=body.email, phone=body.phone, location=body.location,
                    password_hash=hash_password(body.password))
    db.add(farmer)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists. Log in instead.")
    db.refresh(farmer)
    return _issue(response, farmer)


@router.post("/login", response_model=TokenOut, summary="Log in and receive an access token")
def login(body: FarmerLogin, response: Response, db: Session = Depends(get_db)):
    farmer = db.scalar(select(Farmer).where(Farmer.email == body.email))
    if farmer is None or not verify_password(body.password, farmer.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password.")
    return _issue(response, farmer)


@router.post("/logout", summary="Log out (clears the browser session cookie)")
def logout(response: Response):
    response.delete_cookie(COOKIE_NAME, path="/")
    return {"detail": "Logged out."}


@router.get("/me", response_model=FarmerOut, summary="Current farmer profile")
def me(farmer: Farmer = Depends(get_current_farmer)):
    return farmer


@router.put("/me", response_model=FarmerOut, summary="Update name, phone and location")
def update_me(body: FarmerUpdate, farmer: Farmer = Depends(get_current_farmer), db: Session = Depends(get_db)):
    farmer = db.merge(farmer)
    farmer.full_name, farmer.phone, farmer.location = body.full_name, body.phone, body.location
    db.commit()
    db.refresh(farmer)
    return farmer
