# AI-Powered Soil Analytics System for Nutrient Assessment and Intelligent Crop Advisory

A local web application for recording soil test results, uploading soil photographs,
validating and preprocessing those photographs with OpenCV, and storing everything in
PostgreSQL.

---

## Read this first: what this project does and does not do

This matters more than any feature list, and the same wording appears in the
application itself.

**It does:**

- store soil test values a farmer or lab measured: nitrogen, phosphorus, potassium,
  pH, organic matter and moisture;
- accept soil photographs through an API and check them thoroughly on the server;
- preprocess those photographs with OpenCV and show the before/after result;
- store soil records and image information in PostgreSQL;
- show a dashboard, a history and a rule-based reading of each soil test.

**It does not:**

- **estimate nutrient values from photographs.** Nothing here predicts N, P, K, pH,
  organic matter or moisture from an image. That is not something a phone photo can do
  reliably, and no part of this project attempts it.
- **contain a trained AI or machine-learning model.** The image work is classical
  computer vision: resizing, denoising, contrast equalisation and colour statistics.
  Useful, well-understood, and not AI.
- **give validated agronomic advice.** The interpretation on each soil test page is a
  set of simple threshold rules, labelled as a demonstration everywhere it appears.
  The thresholds follow commonly published low/medium/high soil-test bands but have not
  been validated by this project for any crop, region or lab method.

The project title mentions AI and crop advisory. No dataset, trained model or advisory
rules were supplied with the brief, so rather than fake them, the application states the
limitation on screen. If you later train a real model, the dataset tooling here gives
you a documented, consistent starting point.

---

## 1. Technology, and why

| Layer | Choice | Reason |
|---|---|---|
| Backend | Python 3.10+ with FastAPI | Validates request data automatically and generates interactive API documentation at `/docs`, which doubles as the API testing tool for your screenshots. |
| Database | PostgreSQL 13+ via SQLAlchemy 2 | Required by the mentor's task. SQLAlchemy creates the tables automatically, and `database/schema.sql` holds the equivalent SQL. |
| Image processing | OpenCV (`opencv-python-headless`) | Required by the mentor's task. The headless build avoids GUI libraries that often fail to install on Windows. |
| Frontend | Plain HTML, CSS and JavaScript, served by the same server | No Node.js, no build step, no second terminal window. One command starts everything. |
| Auth | PBKDF2-SHA256 passwords, HMAC-signed tokens, standard library only | Avoids packages like `bcrypt` and `python-jose` that need compilers or break between versions on Windows. |

Everything runs from one command on one port. That is the main reason for these choices:
a demo that needs two terminals and a build step is a demo that fails in front of a mentor.

---

## 2. Install

You need **Python 3.10 or newer** and **PostgreSQL 13 or newer** installed.
During PostgreSQL installation, remember the password you set for the `postgres` user.

### Windows

Double-click **`setup.bat`**, or from a command prompt in the project folder:

```
setup.bat
```

It creates a virtual environment, installs the dependencies and copies `.env.example`
to `.env`.

### macOS / Linux

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
```

---

## 3. Create the databases

Two databases: the real one, and a test one that the automated tests wipe.

**Using psql** (from the project folder):

```
psql -U postgres -f database/setup_database.sql
```

Open `database/setup_database.sql` first and replace `CHANGE_ME` with a password of
your choice.

**Using pgAdmin instead:** create a login role `soil_user` with a password, then create
two databases, `soil_analytics` and `soil_analytics_test`, both owned by `soil_user`.

Then open **`.env`** in a text editor and set the same password in both lines:

```
DATABASE_URL=postgresql+psycopg2://soil_user:YOUR_PASSWORD@localhost:5432/soil_analytics
TEST_DATABASE_URL=postgresql+psycopg2://soil_user:YOUR_PASSWORD@localhost:5432/soil_analytics_test
SECRET_KEY=paste-a-long-random-string-here
```

Generate a secret key with:

```
python -c "import secrets; print(secrets.token_hex(32))"
```

If you skip `SECRET_KEY`, the app still runs but generates a temporary key each time,
so everyone is logged out whenever the server restarts.

You do **not** need to create the tables yourself. The application creates them on
first connection. `database/schema.sql` is provided for reference and for marking, and
an automated test checks that it matches the application's tables exactly.

---

## 4. Run

**Windows:** double-click **`run.bat`**.

**macOS / Linux:**

```bash
source venv/bin/activate
python run.py
```

Then open **http://127.0.0.1:8000** and register an account.

API documentation: **http://127.0.0.1:8000/docs**

To stop the server, press Ctrl+C in its window.

---

## 5. Five-minute demonstration

1. Open http://127.0.0.1:8000 and register an account.
   The top right shows **Database connected**.
2. **New soil test.** Try saving with an empty form first — every field shows its own
   error. Enter a sample label and values such as N 312, P 8.5, K 240, pH 6.8,
   organic matter 1.9, moisture 21, then save.
   The detail page shows the values with low/medium/high badges and the rule-based
   reading, clearly marked as a demonstration.
3. **Upload soil image.** First choose any `.txt` file renamed to `.jpg` — the server
   rejects it and names the exact check that failed. Then choose a real soil photo and
   press **Check image only** to see every check pass without saving anything.
4. Press **Upload and process.** You get the before/after OpenCV comparison, the
   pipeline steps with their parameters, the quality metrics and the colour statistics.
   Upload the same file again — it is detected as a duplicate.
5. **History.** Both tabs, search, and the image counts per test.
6. **Stop PostgreSQL**, reload the page: a clear red banner explains what is wrong.
   Start PostgreSQL again and the banner clears by itself within about 20 seconds,
   without restarting the app.

---

## 6. Testing

### Automated tests

```
test.bat
```

or

```bash
source venv/bin/activate
python -m pytest backend/tests -v
```

**80 tests, all passing** (verified against PostgreSQL 16 on 14 November 2026).
They use `TEST_DATABASE_URL` and refuse to run unless that database name contains
`test`, so your real data cannot be wiped by accident.

What they cover:

| Area | Examples |
|---|---|
| Accounts | registration, login, duplicate email, wrong password, tampered token, logout, profile update |
| Soil test values | each field's range limits, boundary values, missing fields, unknown fields, `NaN` and `Infinity`, malformed JSON, future and impossible dates |
| Soil test API | pagination, search (including a literal `%`), four sort orders, update, delete, statistics |
| Privacy | one farmer cannot read, edit or delete another farmer's tests or images |
| Image validation | wrong extension, empty file, text and PDF renamed to `.jpg`, GIF content, extension/content mismatch, truncated JPEG and PNG, undecodable data, too small, too large, oversized header ("decompression bomb"), path-like filenames |
| Image handling | JPEG, PNG, WebP, greyscale, transparency, portrait crop geometry, duplicate detection, linking and unlinking, file deletion, missing file on disk |
| Preprocessing | output size, determinism, hue preserved by CLAHE, quality warnings for dark and blurry images, uniform image |
| Failure handling | database down returns a clear 503, frontend still loads, automatic recovery, a failed insert leaves no orphan files, PostgreSQL CHECK constraints |
| Schema | `database/schema.sql` matches the application's tables, column for column and constraint for constraint |

### Manual browser testing

A scripted browser walkthrough was also run with Playwright (Chromium), covering 27
checks: login redirect, empty-form validation, wrong password, registration, soil test
entry with invalid then valid values, upload rejection, validate-only, upload with
linking, the comparison image rendering, duplicate detection, history search and its
empty state, the images tab, unlinking, dashboard counts, deletion with its confirmation
dialog, the mobile layout at 390px, the unknown-route page and logout. All 27 passed.

A further 6 checks cover the navigation bug described below: that re-clicking the
current page resets the link dropdown, the result panel and the preview, that the next
upload is correctly unlinked, that a full page reload restores nothing, and that the
dashboard counts match the database. All 6 passed.

That script was a build-time verification tool, not a deliverable, so it is not included;
`docs/TESTING.md` lists the same steps for you to repeat by hand.

### Bugs found during testing and fixed

- **A photo could be linked to the wrong soil test.** Clicking a navigation link to the
  page you are already on fires no `hashchange` event, so the upload page never
  re-rendered: the previous link selection, preview and result panel all stayed on
  screen, and the next upload silently reused the earlier selection. Found by noticing
  the dashboard reported three linked images when only two had been linked, then
  confirmed directly in the database. Any same-page navigation now re-renders a clean
  page, and the chosen soil test is tracked in JavaScript rather than read back from the
  dropdown, so what is uploaded always matches what is on screen.
- Upload buttons stayed disabled and stuck on "Uploading…" after a rejected file,
  because `event.currentTarget` is null after an `await`.
- Searching for `%` in history matched every record — LIKE wildcards are now escaped.
- The drop zone's dashed border collapsed because a `<label>` is inline by default.
- The before/after image stretched too wide on large screens.
- The dashboard recomputed its statistics three times per request.

---

## 7. Project structure

```
AI_Soil_Analytics_System/
├── README.md                     this file
├── run.py                        starts the server
├── setup.bat / run.bat / test.bat   Windows helpers
├── requirements.txt              runtime dependencies (pinned)
├── requirements-dev.txt          + pytest and httpx
├── .env.example                  configuration template, no real secrets
├── backend/
│   ├── app/
│   │   ├── main.py               app setup, error handlers, static files
│   │   ├── config.py             settings from .env
│   │   ├── database.py           engine, session, reconnection, health check
│   │   ├── models.py             farmers, soil_tests, soil_images
│   │   ├── schemas.py            request/response validation rules
│   │   ├── security.py           password hashing and signed tokens
│   │   ├── deps.py               "who is logged in" dependency
│   │   ├── routers/              auth, soil_tests, images, dashboard
│   │   └── services/
│   │       ├── image_validation.py   the eight server-side checks
│   │       ├── preprocessing.py      the OpenCV pipeline
│   │       ├── storage.py            file storage, atomic writes
│   │       └── advisory.py           rule-based interpretation (demo)
│   └── tests/                    80 automated tests
├── frontend/
│   ├── index.html
│   ├── css/styles.css
│   └── js/app.js                 single-page app, no build step
├── database/
│   ├── schema.sql                tables, keys, indexes, CHECK constraints
│   ├── setup_database.sql        creates the role and the two databases
│   └── demo_queries.sql          queries for the Database screenshots
├── dataset/
│   ├── DATASET.md                collection protocol, source/licence table
│   ├── tools/build_dataset.py    validates and preprocesses your photos
│   ├── raw/                      you put photos here (empty)
│   └── processed/                generated output (empty)
├── docs/
│   ├── API.md                    every endpoint, with curl examples
│   ├── TESTING.md                manual test script, including failure cases
│   └── SCREENSHOTS.md            exactly which screenshots to capture
└── screenshots/
    ├── Backend_API/              empty — your real captures go here
    ├── Database/
    └── WebpageUI_Screenshots/
```

Uploaded images are written to `storage/` (created on first run), which is deliberately
outside the three screenshot folders and excluded from version control.

---

## 8. The four mentor requirements, and where each one lives

### 1. Soil image upload API and server-side validation

`POST /api/images` and `POST /api/images/validate`
(`backend/app/services/image_validation.py`).

Eight checks run in order, cheapest first, and **nothing is written to disk until all
of them pass**:

1. a file was actually sent;
2. the extension is `.jpg`, `.jpeg`, `.png` or `.webp`;
3. the file is not empty and not over the size limit (8 MB by default);
4. the **content** is really JPEG, PNG or WebP, read from its magic bytes — the
   browser's `Content-Type` header is never trusted;
5. the extension matches the real content, so a PNG renamed to `.jpg` is refused;
6. the dimensions in the file header are within the pixel limit, checked **before**
   decoding, so a small file claiming to be 30000×30000 cannot exhaust memory;
7. the file is complete, not truncated mid-download;
8. OpenCV can actually decode the pixels, and the result meets the 100×100 minimum.

Failures return the right HTTP status (400, 413, 415 or 422), a message written for a
person rather than a programmer, and an `X-Failed-Check` header naming the check.
Duplicate uploads are detected by SHA-256 and return 409 with the existing image's id.

### 2. Soil test data API

`backend/app/routers/soil_tests.py` — create, list, read, update, delete, statistics and
interpretation. NPK, pH, organic matter and moisture are each range-checked in the API
*and* constrained in PostgreSQL, so bad data cannot get in even if the API is bypassed.

### 3. OpenCV preprocessing and dataset collection

`backend/app/services/preprocessing.py`:

| Step | Parameters | Why |
|---|---|---|
| Decode | `cv2.imdecode(IMREAD_COLOR)` | Guarantees 3-channel BGR; greyscale and transparency are converted. |
| Resize + centre crop | 512×512, `INTER_AREA` shrinking / `INTER_CUBIC` enlarging | A fixed square size makes images from different cameras comparable, and is the shape image models expect. `INTER_AREA` avoids aliasing when shrinking. |
| Bilateral denoise | `d=5, sigmaColor=40, sigmaSpace=5` | Removes sensor noise while keeping the edges of soil grains and aggregates. |
| CLAHE on lightness | LAB colour space, L channel only, `clipLimit=2.0`, `8×8` tiles | Evens out shadows and uneven field light so texture is visible. Applied only to lightness, so the soil's hue is not altered. |
| White balance | **deliberately not applied** | Grey-world balancing assumes a scene averages to grey. A close-up of brown soil does not, so it would distort the real colour. Proper correction needs a reference card in the frame. |

Every image also gets quality metrics (brightness, contrast, Laplacian sharpness,
clipped-pixel ratio, with plain-language warnings) and colour statistics (mean RGB,
CIE L\*a\*b\*, HSV, and three dominant colours by k-means). All of it is stored as JSONB
and shown in the interface.

Dataset collection: `dataset/tools/build_dataset.py` and `dataset/DATASET.md`.
**No dataset has been obtained** — see section 10.

### 4. PostgreSQL integration

Three related tables (`database/schema.sql`):

```
farmers ──┬──< soil_tests ──< soil_images
          └──< soil_images
```

- `farmers 1 ──< soil_tests`, `ON DELETE CASCADE`.
- `soil_tests 1 ──< soil_images`, optional, `ON DELETE SET NULL` — deleting a soil test
  keeps its photos and simply unlinks them, because a photo is evidence in its own right.
- `UNIQUE (farmer_id, sha256)` stops the same photo being stored twice per farmer.
- `CHECK` constraints enforce every value range at the database level.
- Image **files** live on disk; the database holds their metadata, checksum, validation
  results, pipeline parameters, quality metrics and colour statistics.

---

## 9. Error handling

| Situation | What happens |
|---|---|
| PostgreSQL is down at startup | The server still starts and logs a clear explanation. The web page loads and shows a red banner saying what to check. |
| PostgreSQL goes down while running | Requests return HTTP 503 with a message naming `DATABASE_URL` and PostgreSQL. The page shows the banner. |
| PostgreSQL comes back | The connection recovers automatically and the banner clears within about 20 seconds. No restart needed. |
| Invalid form values | Each field shows its own message, both in the browser and from the server. |
| Rejected image | The exact reason and the failed check are shown, with the file preview kept so you can try another. |
| Database insert fails after files were written | The files are deleted, so no orphans are left behind. |
| Image file missing from disk | A 404 explains that the record exists but the file is gone, rather than a stack trace. |
| Session expires | A message appears and you are returned to the login page. |
| Server unreachable | The page says so and tells you how to restart it. |

---

## 10. Honest limitations

1. **No dataset has been obtained.** The collection process, tooling and documentation
   are complete and tested, but `dataset/raw/` and `dataset/processed/` are empty.
   Inventing a source or a licence would have been worse than leaving it empty.
   See `dataset/DATASET.md`.
2. **No trained model.** No accuracy figure appears anywhere in this project, because
   there is nothing to measure.
3. **The advisory rules are illustrative.** The thresholds are commonly published
   soil-test bands, not values validated for your region, crop or lab method.
4. **A partially corrupted JPEG may still be accepted.** libjpeg can recover a JPEG
   whose middle bytes are damaged, and OpenCV then decodes it with visible artefacts.
   The guarantee made and tested is that the server never crashes: it either accepts a
   decodable image or returns 422.
5. **The server cannot confirm a photo shows soil.** It validates that the file is a
   genuine, complete, decodable image. Upload a photo of a wall and it will be accepted.
6. **No HTTPS, rate limiting or email verification.** This is a local demonstration
   application, not a deployment. Run it on `127.0.0.1`.
7. **The `.bat` files could not be tested.** They were written on Linux, where there is
   no `cmd.exe`. The underlying commands are all verified; if a `.bat` file misbehaves,
   the manual commands in sections 2 to 4 work.
8. **Not tested on real soil photographs.** All automated testing used synthetic
   textures generated with NumPy. Real photos should work identically — the validation
   and pipeline are format-based, not content-based — but you should confirm with your
   own photos before the demonstration.
9. **Fonts load from Google Fonts.** Offline, the interface falls back to a system font
   and looks slightly different. Nothing breaks.
10. **Single user per browser session,** and images are served through the API rather
    than a CDN, so a page with many large images loads slowly.

---

## 11. Submitting

1. Run the application and work through section 5 so you know it works on your machine.
2. Run `test.bat` and screenshot the result.
3. Capture real screenshots following **`docs/SCREENSHOTS.md`**, saving them into the
   three `screenshots/` folders.
4. Fill in the source and licence table in `dataset/DATASET.md` if you collect images.
5. **Delete `.env`** before zipping — it contains your database password.
   `.env.example` stays.
6. Optionally delete `venv/`, `storage/` and `__pycache__/` to make the archive smaller.

### About the screenshots already in the folders

The three `screenshots/` folders contain 47 screenshots captured from this application
actually running against a live PostgreSQL 16 database. They are real captures, not
mockups. Each folder has a README listing every file and how it was produced.

Two honest caveats, repeated in those READMEs:

- The soil photos used are **synthetic textures generated with OpenCV**, because the
  build environment had no camera and no dataset. The validation, preprocessing and
  database records are genuine; the images are not photographs of soil.
- The API screenshots were taken from the same app served with Swagger UI's JavaScript
  loaded locally rather than from its CDN, which the build environment could not reach.
  On your machine, plain `http://127.0.0.1:8000/docs` shows exactly the same page.
- The database screenshots are real `psql` sessions, not pgAdmin.

**Re-capture them on your machine with your own soil photos before submitting.** Keep
the same file names and overwrite. Screenshots from your own run are stronger evidence,
and `docs/SCREENSHOTS.md` lists exactly what to capture.
