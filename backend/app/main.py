"""FastAPI application entry point.

Run from the project root:  python run.py   (or: uvicorn backend.app.main:app --reload)
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import DBAPIError, IntegrityError, InterfaceError, OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException

from .config import settings
from .database import check_database
from .routers import analysis, auth, dashboard, farms, images, soil_tests, voice

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("soil")

DESCRIPTION = """
Backend for **AI-Powered Soil Analytics System for Nutrient Assessment and Intelligent Crop Advisory**.

**How to test here:** 1) `POST /api/auth/register` (or `/login`) → copy `access_token`
2) click **Authorize** (top right) and paste the token → 3) try the soil test and image endpoints.

Scope notes: image preprocessing is classical OpenCV, **not** an AI model, and nutrient values are
**not** estimated from photos. The interpretation endpoint uses **simple demonstration rules**.
"""


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    if settings.secret_key_is_temporary:
        log.warning(
            "SECRET_KEY is not set in .env - using a temporary key for this process. "
            "Logins reset whenever the server restarts, and if you run more than one "
            "worker each gets a DIFFERENT key, so sign-ins will fail at random. "
            "Set SECRET_KEY before deploying.")
    ok, info = check_database()
    if ok:
        log.info("Connected to %s", info)
    else:
        log.error("PostgreSQL is NOT reachable (%s). The UI will load, but data requests return 503 until "
                  "the database is available. Check DATABASE_URL in .env and that PostgreSQL is running.", info)
    yield


app = FastAPI(title="Soil Analytics API", version="1.0.0", description=DESCRIPTION, lifespan=lifespan,
              docs_url="/docs", redoc_url="/redoc")


# ---------- Consistent error responses: {"detail": "...", "errors": [...]} ----------
@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    return JSONResponse({"detail": exc.detail}, status_code=exc.status_code, headers=getattr(exc, "headers", None))


FIELD_LABELS = {"ph": "pH", "organic_matter": "Organic matter", "sample_label": "Sample label",
                "sample_date": "Sample date", "field_location": "Field location", "full_name": "Full name"}


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    errors = []
    for err in exc.errors():
        loc = [str(p) for p in err.get("loc", []) if p not in ("body", "query", "path", "form")]
        field = loc[0] if loc else "request"
        msg = err.get("msg", "Invalid value").removeprefix("Value error, ")
        if err.get("type") == "missing":
            msg = "This field is required"
        elif err.get("type") == "extra_forbidden":
            msg = "Unknown field"
        elif err.get("type") in ("float_parsing", "int_parsing"):
            msg = "Must be a number"
        elif err.get("type") == "finite_number":
            msg = "Must be a finite number"
        else:
            ctx = err.get("ctx") or {}
            t = err.get("type")
            if t == "string_too_short":
                msg = "Cannot be blank" if ctx.get("min_length") == 1 else f"Must be at least {ctx.get('min_length')} characters"
            elif t == "string_too_long":
                msg = f"Must be at most {ctx.get('max_length')} characters"
            elif t in ("greater_than_equal", "greater_than"):
                msg = f"Must be at least {ctx.get('ge', ctx.get('gt'))}"
            elif t in ("less_than_equal", "less_than"):
                msg = f"Must be at most {ctx.get('le', ctx.get('lt'))}"
            elif t in ("date_parsing", "date_from_datetime_parsing"):
                msg = "Must be a valid date (YYYY-MM-DD)"
        errors.append({"field": field, "message": msg})
    summary = "; ".join(f"{FIELD_LABELS.get(e['field'], e['field'].replace('_', ' ').capitalize())}: {e['message']}" for e in errors[:4])
    return JSONResponse({"detail": f"Please correct the highlighted fields. {summary}", "errors": errors}, status_code=422)


@app.exception_handler(OperationalError)
@app.exception_handler(InterfaceError)
async def db_unavailable(request: Request, exc: Exception):
    log.error("Database unavailable: %s", exc.__class__.__name__)
    return JSONResponse({"detail": "The database is unavailable. Make sure PostgreSQL is running and DATABASE_URL in .env is correct, then try again."},
                        status_code=503)


@app.exception_handler(IntegrityError)
async def integrity_error(request: Request, exc: IntegrityError):
    log.warning("Integrity error: %s", exc.orig)
    return JSONResponse({"detail": "The data conflicts with an existing record or violates a database rule."}, status_code=409)


@app.exception_handler(DBAPIError)
async def db_error(request: Request, exc: DBAPIError):
    log.exception("Database error")
    return JSONResponse({"detail": "A database error occurred. Check the server log for details."}, status_code=500)


@app.middleware("http")
async def guard_and_headers(request: Request, call_next):
    length = request.headers.get("content-length")
    if length and length.isdigit() and int(length) > settings.max_upload_bytes + 1024 * 1024:
        return JSONResponse({"detail": f"Request is too large. Maximum upload size is {settings.max_upload_bytes // (1024 * 1024)} MB."},
                            status_code=413)
    try:
        response = await call_next(request)
    except Exception:
        log.exception("Unhandled error on %s %s", request.method, request.url.path)
        response = JSONResponse({"detail": "Unexpected server error. Check the server log."}, status_code=500)
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


app.include_router(auth.router)
app.include_router(farms.router)
app.include_router(soil_tests.router)
app.include_router(images.router)
app.include_router(analysis.router)
app.include_router(dashboard.router)
app.include_router(voice.router)

# ---------- Frontend (single-page app served by the same server) ----------
app.mount("/static", StaticFiles(directory=settings.frontend_dir), name="static")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(settings.frontend_dir / "index.html", headers={"Cache-Control": "no-cache"})


@app.get("/sw.js", include_in_schema=False)
def service_worker():
    """Served from the root so the worker's scope covers the whole app.

    A worker served from /static/ could only control /static/, which would leave
    navigations uncached and the PWA uninstallable.
    """
    return FileResponse(settings.frontend_dir / "sw.js", media_type="application/javascript",
                        headers={"Cache-Control": "no-cache", "Service-Worker-Allowed": "/"})


@app.get("/manifest.webmanifest", include_in_schema=False)
def manifest():
    return FileResponse(settings.frontend_dir / "manifest.webmanifest",
                        media_type="application/manifest+json",
                        headers={"Cache-Control": "no-cache"})


@app.get("/api/{path:path}", include_in_schema=False)
def api_not_found(path: str):
    raise HTTPException(404, f"No API endpoint at /api/{path}. See /docs for the list.")
