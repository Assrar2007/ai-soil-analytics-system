# API reference

Base URL while running locally: `http://127.0.0.1:8000`

Interactive documentation, generated from the code and always current:
**http://127.0.0.1:8000/docs** — you can send real requests from that page.

---

## Authenticating

Every endpoint except `/api/health`, registration and login needs a logged-in farmer.

Two ways to authenticate, both accepted everywhere:

- **Bearer token** — for Swagger UI, curl, Postman.
  Register or log in, copy `access_token`, then send
  `Authorization: Bearer <token>`.
- **Session cookie** — set automatically by register and login. The web interface uses
  this, which is also how `<img>` tags can load protected images.

In Swagger UI: log in, copy the token, press **Authorize** at the top right, paste it.

Tokens expire after 12 hours by default (`TOKEN_EXPIRE_HOURS` in `.env`).

---

## Error format

Every error returns the same shape:

```json
{ "detail": "Please correct the highlighted fields. pH: Must be at most 14" }
```

Validation errors add a per-field list, which is what the web interface uses to put a
message under the right input:

```json
{
  "detail": "Please correct the highlighted fields. pH: Must be at most 14",
  "errors": [{ "field": "ph", "message": "Must be at most 14" }]
}
```

| Status | Meaning |
|---|---|
| 400 | No file sent, or an empty file |
| 401 | Not logged in, or the token is invalid or expired |
| 404 | The record does not exist, or belongs to another farmer |
| 409 | Duplicate email, or a duplicate image upload |
| 413 | File or request too large |
| 415 | Unsupported file type, or content that does not match the extension |
| 422 | Invalid values, or an image that cannot be decoded |
| 500 | Unexpected server error (details go to the server log, not the response) |
| 503 | PostgreSQL unreachable |

Rejected uploads also carry an **`X-Failed-Check`** header naming the exact check that
failed, and duplicate uploads carry **`X-Existing-Image-Id`**.

---

## Farmers and authentication

### `POST /api/auth/register` → 201

```json
{ "full_name": "Asha Patil", "email": "asha@example.com", "password": "Soil2026a",
  "phone": "+91 98765 43210", "location": "Nashik" }
```

Password: at least 8 characters, with at least one letter and one digit. Emails are
lower-cased and must be unique (409 otherwise). Passwords are stored as PBKDF2-SHA256
hashes and never returned.

Returns the farmer and an `access_token`, and sets the session cookie.

```bash
curl -X POST http://127.0.0.1:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d "{\"full_name\":\"Asha Patil\",\"email\":\"asha@example.com\",\"password\":\"Soil2026a\"}"
```

### `POST /api/auth/login` → 200

```json
{ "email": "asha@example.com", "password": "Soil2026a" }
```

401 with "Incorrect email or password." for both a wrong password and an unknown
address, so the API does not reveal which emails are registered.

### `POST /api/auth/logout` → 200
Clears the session cookie. A bearer token stays valid until it expires.

### `GET /api/auth/me` → 200
The current farmer's profile.

### `PUT /api/auth/me` → 200
Updates `full_name`, `phone` and `location`. Email and password cannot be changed here.

---

## Soil test data

Units: **N, P and K in kg/ha**, pH on the 0–14 scale, organic matter and moisture in
percent. If your mentor's lab reports NPK in mg/kg, say so — the limits are in
`backend/app/schemas.py` and `database/schema.sql` and are quick to change.

### `POST /api/soil-tests` → 201

```json
{
  "sample_label": "Plot A - north corner",
  "field_location": "Survey no. 42, Nashik",
  "sample_date": "2026-11-14",
  "nitrogen": 312, "phosphorus": 8.5, "potassium": 240,
  "ph": 6.8, "organic_matter": 1.9, "moisture": 21,
  "notes": "Collected at 15 cm depth"
}
```

| Field | Rule |
|---|---|
| `sample_label` | required, 1–80 characters, cannot be only spaces |
| `field_location`, `notes` | optional; blank is stored as null |
| `sample_date` | optional, defaults to today; not in the future, not before 1990 |
| `nitrogen` | 0–2000 |
| `phosphorus` | 0–500 |
| `potassium` | 0–3000 |
| `ph` | 0–14 |
| `organic_matter` | 0–100 |
| `moisture` | 0–100 |

All six measurements are required and rounded to two decimals. `NaN`, `Infinity` and
unknown fields are rejected.

```bash
curl -X POST http://127.0.0.1:8000/api/soil-tests \
  -H "Authorization: Bearer TOKEN" -H "Content-Type: application/json" \
  -d "{\"sample_label\":\"Plot A\",\"nitrogen\":312,\"phosphorus\":8.5,\"potassium\":240,\"ph\":6.8,\"organic_matter\":1.9,\"moisture\":21}"
```

### `GET /api/soil-tests` → 200

Query parameters: `limit` (1–100, default 20), `offset`, `search` (matches label or
location, case-insensitive, wildcards treated literally), `sort` (`newest`, `oldest`,
`sample_date_desc`, `sample_date_asc`).

```json
{ "total": 12, "limit": 20, "offset": 0, "items": [ { "id": 7, "image_count": 2, "...": "..." } ] }
```

### `GET /api/soil-tests/stats` → 200
Count, average, minimum and maximum for all six measurements. With no records, the
count is 0 and every statistic is `null` rather than an error.

### `GET /api/soil-tests/{id}` → 200
### `PUT /api/soil-tests/{id}` → 200
Same body and rules as creation. Omitting `sample_date` keeps the existing date.

### `DELETE /api/soil-tests/{id}` → 204
Linked images are **kept** and unlinked (`soil_test_id` becomes null).

### `GET /api/soil-tests/{id}/interpretation` → 200

**Rule-based demonstration, not a trained model.** The response says so itself:

```json
{
  "method": "rule_based",
  "is_trained_model": false,
  "rules_version": "demo-1.0",
  "disclaimer": "Demonstration rules only. Not validated agronomic advice...",
  "nutrients": {
    "nitrogen": { "value_kg_ha": 312, "status": "medium",
                  "bands_kg_ha": { "low_below": 280, "high_above": 560 },
                  "note": "Within the medium band." }
  },
  "ph": { "value": 6.8, "class": "Neutral",
          "example_crops_often_grown": ["wheat", "soybean", "most vegetables", "pulses"] },
  "observations": ["Organic matter below 1% is generally considered low."]
}
```

The crop names are generic examples of what is commonly grown at that pH. They are not
a recommendation for your field.

### `GET /api/soil-tests/{id}/images` → 200
Every image linked to this soil test.

---

## Soil images

### `POST /api/images/validate` → 200

Multipart form with one `file`. Runs every server check and **saves nothing** — useful
for showing the validation working without filling the database.

```json
{ "valid": true, "filename": "soil.jpg", "detected_format": "jpeg",
  "file_size_bytes": 331327, "width": 800, "height": 600,
  "checks": ["Extension .jpg is allowed", "Size 331,327 bytes is within the 8 MB limit",
             "File signature identifies a JPEG image", "Extension matches file content",
             "Header dimensions 800x600 are within the pixel limit",
             "File is complete (end-of-image marker present)",
             "OpenCV decoded the pixels (800x600)", "Dimensions meet the 100px minimum"] }
```

### `POST /api/images` → 201

Multipart form: `file` (required), `soil_test_id` (optional; an empty value means no
link).

Validates, preprocesses with OpenCV, writes three files (original, processed PNG,
before/after comparison JPEG) and records everything in PostgreSQL.

```bash
curl -X POST http://127.0.0.1:8000/api/images \
  -H "Authorization: Bearer TOKEN" \
  -F "file=@C:\path\to\soil.jpg" -F "soil_test_id=1"
```

**Using this endpoint from the `/docs` page:** Swagger UI pre-fills the optional
`soil_test_id` box with the literal word `string`. Leave it as it is and the API
correctly answers 422 (`soil_test_id must be a whole number`). Clear the box, or type a
real soil test id, before pressing Execute.

Response (abbreviated):

```json
{
  "id": 1, "farmer_id": 1, "soil_test_id": 1,
  "original_filename": "soil.jpg", "image_format": "jpeg",
  "file_size_bytes": 331327, "sha256": "b66003e5...",
  "width": 800, "height": 600, "processed_width": 512, "processed_height": 512,
  "preprocessing": { "pipeline_version": "1.0", "steps": [ "..." ], "validation_checks": [ "..." ] },
  "quality": { "brightness_mean_0_255": 109.6, "contrast_std_0_255": 15.9,
               "sharpness_laplacian_var": 3125.6, "clipped_pixel_ratio": 0.0,
               "warnings": [], "acceptable": true,
               "note": "Automatic checks cannot confirm that the photo actually shows soil." },
  "color_features": { "mean_hex": "#6e4628", "mean_lab": [33.5, 14.0, 24.6],
                      "mean_hsv": [26.0, 64.0, 43.0],
                      "dominant_colors": [ { "hex": "#6c4427", "share": 0.49 } ],
                      "note": "Descriptive colour statistics of the photo only..." },
  "urls": { "original": "/api/images/1/file/original",
            "processed": "/api/images/1/file/processed",
            "comparison": "/api/images/1/file/comparison" }
}
```

**Rejections to try in your demonstration:**

| Input | Status | `X-Failed-Check` |
|---|---|---|
| `notes.txt` | 415 | `extension` |
| A 0-byte file | 400 | `not_empty` |
| A text file renamed `fake.jpg` | 415 | `magic_bytes` |
| A PNG renamed `photo.jpg` | 415 | `extension_matches_content` |
| Half of a JPEG | 422 | `complete_file` |
| Random bytes with a JPEG header | 422 | `decodable` |
| A 50×50 image | 422 | `min_dimensions` |
| A file over 8 MB | 413 | `max_size` |
| The same file twice | 409 | *(sends `X-Existing-Image-Id`)* |

### `GET /api/images` → 200
`limit` (1–100, default 24), `offset`, `soil_test_id`.

### `GET /api/images/{id}` → 200
Full metadata, preprocessing record, quality metrics and colour statistics.

### `PATCH /api/images/{id}` → 200
`{"soil_test_id": 3}` to link, `{"soil_test_id": null}` to unlink.

### `GET /api/images/{id}/file/{variant}` → 200
`variant` is `original`, `processed` or `comparison`. Returns the image file itself.
Any other variant is a 422. If the record exists but the file is missing from disk, the
404 says exactly that.

### `DELETE /api/images/{id}` → 204
Removes the record and all three files.

---

## Dashboard and health

### `GET /api/health` → 200
No login needed. Used by the status indicator in the interface.

```json
{ "api": "ok", "database": "ok", "database_info": "PostgreSQL 16.15" }
```

If PostgreSQL is unreachable, `database` is `"unavailable"` — and the status is still
200, because the API itself is answering.

### `GET /api/dashboard/summary` → 200
Soil test count, image count, linked image count, the statistics block, the five most
recent tests and the four most recent images.

---

## Security notes

- Passwords: PBKDF2-SHA256, 240,000 iterations, per-user random salt.
- Tokens: HMAC-SHA256 signed; any tampering is rejected.
- Every record is scoped to the logged-in farmer. Another farmer's record returns 404,
  not 403, so the API does not confirm that the id exists.
- Uploaded filenames are stripped of directory components; files are stored under
  random UUID names, and file paths are checked against directory traversal.
- `X-Content-Type-Options: nosniff` is set on every response.
- Request bodies far over the upload limit are rejected before being read.
- This is a local demonstration app: no HTTPS, no rate limiting. Keep it on `127.0.0.1`.
