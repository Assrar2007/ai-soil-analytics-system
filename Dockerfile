# Soil Analytics — container image.
#
# NOT YET BUILT. A Docker daemon was eventually started in the development
# environment, but it could not reach Docker Hub to pull python:3.13-slim, so
# this image has still never been built. What HAS been checked: buildkit parses
# this file, and `docker compose config` resolves the compose stack cleanly.
#
# The first real build happens in CI. .github/workflows/ci.yml has a `docker`
# job that builds this image, runs it against a real PostgreSQL, and waits for
# the health check to report the database connected - because "it builds" and
# "it serves" are different claims. Push the repository and that job is the
# evidence; until it has run green, treat this file as unverified.

FROM python:3.13-slim AS runtime

# libGL and libglib are OpenCV's runtime dependencies. The headless wheel still
# links against them, and without them `import cv2` fails at container start
# with an error that does not mention OpenCV.
RUN apt-get update && apt-get install --no-install-recommends -y \
        libgl1 libglib2.0-0 curl \
    && rm -rf /var/lib/apt/lists/*

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Dependencies first, so a code change does not reinstall them.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ backend/
COPY frontend/ frontend/
COPY ml/ ml/
COPY run.py .

# Uploaded and processed images live here; mount a volume over it so they
# survive the container being replaced.
RUN mkdir -p /app/storage && \
    useradd --create-home --uid 10001 soil && \
    chown -R soil:soil /app
USER soil

ENV HOST=0.0.0.0 PORT=8000 STORAGE_DIR=/app/storage
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD curl -fsS http://127.0.0.1:8000/api/health | grep -q '"database":"ok"' || exit 1

# Two workers is a starting point. Each holds its own copy of the loaded
# models, so raise it only alongside the memory available.
CMD ["python", "-m", "uvicorn", "backend.app.main:app", \
     "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
