# Soil Analytics — container image.
#
# BUILT AND RUN: 11 December 2026, GitHub Actions run #1, first attempt, 1m45s.
#
# It was not built during development - the sandbox could not reach Docker Hub
# to pull python:3.13-slim. The `docker` job in .github/workflows/ci.yml does
# it instead, and it does not only build: it starts the container against a
# real PostgreSQL and waits for this HEALTHCHECK to report the database
# connected, because "it builds" and "it serves" are different claims. Both
# passed.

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
#
# INSTALL_ML decides whether PyTorch comes along:
#
#   false (default)  ~400 MB image. The soil-type CNN reports unavailable and
#                    Grad-CAM returns 409 - every other feature works. This is
#                    what CI builds, because pulling torch on every run would
#                    add minutes for no extra coverage.
#   true             ~3 GB image, and the CNN works. This is what a real
#                    deployment needs:
#                        docker build --build-arg INSTALL_ML=true -t soil .
#
# Deploying with INSTALL_ML=false and wondering why soil-type classification is
# missing is the obvious trap, so the startup log says which build this is.
ARG INSTALL_ML=false

COPY requirements.txt requirements-ml.txt ./
RUN pip install --no-cache-dir -r requirements.txt && \
    if [ "$INSTALL_ML" = "true" ]; then \
        pip install --no-cache-dir -r requirements-ml.txt; \
    fi

ENV SOIL_IMAGE_HAS_ML=${INSTALL_ML}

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
  CMD curl -fsS "http://127.0.0.1:${PORT:-8000}/api/health" | grep -q '"database":"ok"' || exit 1

# PORT and WEB_CONCURRENCY are read at RUN time, not build time, because
# platforms-as-a-service assign the port themselves and refuse a container that
# does not bind it. Render, for example, injects $PORT and marks a deploy
# failed with "no open ports detected" if the app listens somewhere else. A
# hard-coded --port 8000 works on a VM and fails there.
#
# WEB_CONCURRENCY defaults to 2. Set it to 1 on a small instance: each worker
# holds its own copy of every loaded model, so two workers on a 512 MB plan are
# killed by the OOM reaper mid-request.
ENV PORT=8000
ENV WEB_CONCURRENCY=2

# Shell form, so the variables expand; `exec` so uvicorn becomes PID 1 and
# receives SIGTERM directly, which is what makes a restart shut down cleanly
# rather than being killed after the grace period.
CMD exec python -m uvicorn backend.app.main:app \
      --host 0.0.0.0 --port "${PORT}" --workers "${WEB_CONCURRENCY}"
