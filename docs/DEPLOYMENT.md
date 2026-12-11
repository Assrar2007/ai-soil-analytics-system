# Deployment

## What has actually been run, and what has not

Being precise about this matters more than the instructions themselves.

| Path | Status |
|---|---|
| `python run.py` (development, single worker) | **Run and tested.** This is how the project was developed. |
| `uvicorn backend.app.main:app --workers 2` (production mode) | **Run and tested.** Health check, static files and the service worker route were all verified serving under two workers. |
| `Dockerfile` | **Never built.** A daemon was eventually started in development, but it could not reach Docker Hub to pull the base image. Buildkit parses the file; that is all that has been checked. CI now has a job that builds and runs it. |
| `docker-compose.yml` | **Validated, never started.** `docker compose config` resolves the whole stack cleanly — which caught a real defect: the file requires `POSTGRES_PASSWORD` and `.env.example` did not define it, so a first `docker compose up` would have failed. Now fixed and re-validated. |
| `.github/workflows/ci.yml` | **Never run on GitHub.** It runs the same commands that pass locally, plus a `docker` job that builds the image and waits for its health check. The first GitHub Actions run is the real test, and it is the cheapest evidence available — about four minutes after a push. |
| S3 object storage | **Tested against the S3 protocol, never against AWS.** 23 tests run the real endpoints against `moto`, an in-process S3 implementation. No AWS or GCS credentials exist in this project and the development sandbox has no route to either, so "protocol-correct" is as far as this goes. See section 9. |
| HTTPS / reverse proxy | **Not set up.** The configuration below is a reference, not something that has been stood up. |

If any of the untested paths fails for you, that is expected to be a real possibility, not a surprise.

---

## 1. Requirements

- Python 3.10–3.13 (3.13 is what the project is developed and tested on; **3.14 has no OpenCV or psycopg2 wheels yet**, so creating the virtual environment with 3.14 will fail at install)
- PostgreSQL 14 or newer
- About 500 MB of disk for dependencies, plus whatever uploaded images need

## 2. Configuration

Every setting comes from the environment, read from a `.env` file at the project root. There is no configuration in code.

**`SECRET_KEY` deserves attention before you deploy.** The app does *not* refuse to start without one — it generates a random key for that process and logs a warning:

```
WARNING  SECRET_KEY is not set in .env - using a temporary key; logins reset when the server restarts.
```

That is convenient for a first run and wrong for a server: every restart invalidates every session, and with more than one worker the workers hold *different* keys, so a token issued by one is rejected by another and logins appear to fail at random. Set it explicitly.

```bash
cp .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"   # paste into SECRET_KEY
```

| Variable | Required | Meaning |
|---|---|---|
| `DATABASE_URL` | yes | `postgresql+psycopg2://user:password@host:5432/soil_analytics` |
| `SECRET_KEY` | yes | Signs JWTs. At least 32 bytes. Changing it logs everyone out. |
| `TEST_DATABASE_URL` | tests only | Must contain `test` in the database name — the suite wipes it |
| `STORAGE_DIR` | no | Where uploaded and processed images are written. Default `./storage` |
| `TOKEN_EXPIRE_HOURS` | no | Session length, default 12 |
| `HOST` / `PORT` | no | Default `127.0.0.1:8000` |
| `MAX_UPLOAD_MB` | no | Largest accepted image, default 8. Keep any proxy's own limit above this so the app returns the error, not the proxy |

Never commit `.env`. It is in `.gitignore`.

## 3. Running it

### Development

```bash
python run.py
```

### Production (tested)

```bash
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --workers 2
```

Notes that come from how the app is built:

- **Bind to `127.0.0.1`, not `0.0.0.0`**, and put a TLS-terminating proxy in front. The app speaks plain HTTP and does not redirect to HTTPS itself.
- **Each worker loads its own copy of the models.** The deficiency model is small; a trained CNN would not be. Raise the worker count against available memory, not against CPU count alone.
- **`STORAGE_DIR` must be shared** if you ever run workers on more than one machine. Images are written to the filesystem, not to the database.
- The database schema is created at start-up if it is missing. There is no migration tool: a schema change on an existing database needs to be applied by hand. `tests/test_schema_and_pipeline.py` fails if the ORM and the schema drift apart, which is how that is caught.

### Docker (never built — verify before relying on it)

```bash
# .env must contain POSTGRES_PASSWORD and SECRET_KEY; there are no defaults
docker compose up --build
```

## 4. HTTPS

This matters more than usual here, for two specific reasons:

1. **The service worker will not register over plain HTTP** (except on `localhost`). Without HTTPS the app still works, but it is not installable and has no offline shell — so the Week 8 features are simply absent.
2. The session JWT travels in a cookie and an `Authorization` header. Over plain HTTP on a shared network, both are readable.

A minimal nginx front end:

```nginx
server {
    listen 443 ssl http2;
    server_name soil.example.org;

    ssl_certificate     /etc/letsencrypt/live/soil.example.org/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/soil.example.org/privkey.pem;

    # Soil photographs from a phone camera are routinely several megabytes.
    # The default of 1 MB rejects them with a 413 before the app sees them.
    client_max_body_size 12M;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host              $host;
        proxy_set_header X-Real-IP         $remote_addr;
        proxy_set_header X-Forwarded-For   $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}

server {
    listen 80;
    server_name soil.example.org;
    return 301 https://$host$request_uri;
}
```

Certificates: `certbot --nginx -d soil.example.org`.

## 5. Backups

Two things need backing up, and restoring only one of them leaves the app inconsistent:

```bash
pg_dump "$DATABASE_URL" > soil_$(date +%F).sql     # records
tar czf storage_$(date +%F).tar.gz storage/        # the images those records point at
```

A database row for an image whose file is gone will render a broken image; a file with no row is invisible to the app.

## 6. After deploying, check these

```bash
curl -fsS https://soil.example.org/api/health      # {"api":"ok","database":"ok",...}
# and check the start-up log does NOT contain: "SECRET_KEY is not set"
curl -fsS -o /dev/null -w '%{http_code}\n' https://soil.example.org/sw.js        # 200
curl -fsS -o /dev/null -w '%{http_code}\n' https://soil.example.org/manifest.webmanifest   # 200
```

Then, in a browser: open the site, confirm the install prompt appears (Chrome address bar or menu), turn off the network and reload — you should get the offline page, not a browser error.

If `/api/health` reports `"database":"unavailable"`, the app is running and the database is not; the UI shows this as a banner rather than failing silently.

## 7. What is deliberately not here

- **No autoscaling or load-balancer configuration.** The app has been load-tested on one development machine only — see `docs/LOAD_TESTING.md` for the method and the figures. Those numbers compare endpoints and worker counts on that machine; they are not a capacity plan for other hardware.
- **No secrets manager integration.** `.env` is what is implemented.
- **No trained soil-type CNN.** `ml/models/soil_cnn.pt` is not in the repository and is `.gitignore`d, because no labelled dataset was available to train it honestly. The app runs without it and reports `available: false`; see `ml/tools/train_soil_cnn.py` to train one.


---

## 9. Object storage (S3, GCS, MinIO, R2)

### Local disk is the default and stays the default

With `S3_BUCKET` unset, images are written under `STORAGE_DIR` exactly as
before, `boto3` is never imported, and nothing in this section applies. That is
what the demo and every non-S3 test use.

### Switching to object storage

```bash
pip install -r requirements-s3.txt
```

```ini
S3_BUCKET=my-soil-bucket
S3_PREFIX=soil-analytics
S3_REGION=ap-south-1
S3_ENDPOINT_URL=              # empty for AWS S3
```

**Credentials are deliberately not read from `.env`.** boto3 resolves them from
the environment, `~/.aws/credentials`, or an instance role. This project
therefore never stores an AWS secret of its own, and on EC2, ECS or EKS the
correct answer is an instance role with no long-lived key at all.

Because the backend speaks plain S3, the same code works with:

| Service | `S3_ENDPOINT_URL` |
|---|---|
| AWS S3 | leave empty |
| Google Cloud Storage | `https://storage.googleapis.com` (use an HMAC key) |
| MinIO | your server, e.g. `http://localhost:9000` |
| Cloudflare R2 | `https://<account>.r2.cloudflarestorage.com` |
| DigitalOcean Spaces | `https://<region>.digitaloceanspaces.com` |

### What the tests do and do not prove

`backend/tests/test_storage_s3.py` runs against **moto**, which implements the
S3 protocol in-process. This is materially stronger than mocking boto3: the
requests boto3 builds are really parsed, bucket and key semantics are really
enforced, and a missing object really raises `NoSuchKey`.

Covered, including through the real HTTP endpoints:

- Upload writes all four variants to the bucket and **nothing to local disk**
- Each variant downloads back through `/api/images/{id}/file/{variant}`
- A deleted object returns **404, not 500**
- A failure part-way through an upload **removes the objects already written**,
  so the database never points at a half-written set
- Crafted filenames (`../escape.jpg`, `a/b.jpg`) cannot escape their prefix
- `file_path()` raises on S3 rather than returning a path that does not exist

Not covered: real AWS or GCS with real credentials. The difference is IAM
policy, region behaviour and latency, none of which moto models. **Run it
against a real bucket before trusting it in production.**

### Running the S3 tests against MinIO instead

The same tests work against a real server. Start MinIO, create the bucket,
then point the suite at it:

```bash
export S3_ENDPOINT_URL=http://localhost:9000
export AWS_ACCESS_KEY_ID=minioadmin AWS_SECRET_ACCESS_KEY=minioadmin
pytest backend/tests/test_storage_s3.py
```

This is the cheapest way to close the gap above without an AWS account.

### Migrating images that are already on disk

There is no migration command. Filenames in the database are stored as bare
names, not paths, so copying the existing tree into the bucket under the same
prefix is sufficient:

```bash
aws s3 sync ./storage s3://my-soil-bucket/soil-analytics/
```

Verify before deleting anything local: open one image of each variant in the
app with `S3_BUCKET` set.
