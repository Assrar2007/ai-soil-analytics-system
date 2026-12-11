# Testing guide

Two parts: the automated suite, and a manual script you can follow in front of your
mentor. Work through the manual script at least once before the demonstration — it is
also where your screenshots come from.

---

## Part 1 — Automated tests

```
test.bat
```

or

```bash
source venv/bin/activate
python -m pytest backend/tests -v
```

Expected: **137 passed**.

The suite needs `TEST_DATABASE_URL` in `.env` to point at `soil_analytics_test`. It
refuses to run unless that database name contains `test`, because it drops and recreates
every table, so your real data cannot be destroyed by a typo.

### If tests fail

| Message | Cause | Fix |
|---|---|---|
| `TEST_DATABASE_URL is not set` | Missing from `.env` | Add it (README section 3) |
| `must contain 'test'` | It points at your real database | Point it at `soil_analytics_test` |
| `Cannot connect ... OperationalError` | PostgreSQL is not running, or the password is wrong | Start PostgreSQL; check the password in `.env` |
| `ModuleNotFoundError` | Virtual environment not active | `venv\Scripts\activate`, or use `test.bat` |

Run one group at a time while investigating:

```bash
python -m pytest backend/tests/test_images.py -v
python -m pytest backend/tests -k "validation or reject" -v
```

---

## Part 2 — Manual script

Start the server (`run.bat`) and open http://127.0.0.1:8000.

Prepare these files on your desktop first:

- a **real soil photo** (JPG or PNG, at least 100×100);
- a text file renamed to `fake.jpg` — make it in Notepad, type a few words, save as
  `fake.txt`, then rename it to `fake.jpg`;
- a PNG renamed to `wrong.jpg`;
- optionally a file over 8 MB renamed to `big.jpg`.

Tick each row as you go.

### A. Accounts

| # | Action | Expected |
|---|---|---|
| A1 | Open the site while logged out | The login page appears |
| A2 | Press **Log in** with both fields empty | "This field is required" under each field |
| A3 | Log in with an unregistered email | "Incorrect email or password." |
| A4 | Go to **Create an account**, enter name `A`, email `abc`, password `pass` | Three separate errors: name too short, invalid email, password too short |
| A5 | Fix them and register | The dashboard appears, greeting you by first name |
| A6 | Check the top right | Green dot, "Database connected" |
| A7 | Press **Log out**, then use the browser Back button | You stay logged out |

### A2. Farms

| # | Action | Expected |
|---|---|---|
| A8 | **My farms** with no farms yet | An empty state inviting you to add one |
| A9 | **Add a farm**, press save with the name empty | "Farm name is required" |
| A10 | Fill in a name, village, area and irrigation, save | The farm detail page opens |
| A11 | Add a second farm with the same name | "You already have a farm named …" |
| A12 | Search the farm list | Only matching farms remain |
| A13 | On a farm, press **Record a soil test** | The form opens with that farm already selected |
| A14 | Delete a farm that has soil tests | The dialog warns the tests are kept but unlinked |
| A15 | Check **History** afterwards | The test is still there, with a dash in the Farm column |

### B. Soil test data

| # | Action | Expected |
|---|---|---|
| B1 | **New soil test**, press **Save soil test** immediately | Every required field shows its own message |
| B2 | Enter nitrogen `5000` | "Must be between 0 and 2000" |
| B3 | Enter phosphorus `-5` | "Must be between 0 and 500" |
| B4 | Set the sample date to tomorrow | "Sample date cannot be in the future" |
| B5 | Enter valid values and save | The detail page opens with a success message |
| B6 | Check the measurement tiles | Six values with low/medium/high badges |
| B7 | Check the interpretation panel | Badge reading "Rule-based demo · not a trained model" and a disclaimer |
| B8 | Press **Edit**, change nitrogen, save | The new value appears; the sample date is unchanged |
| B9 | Add three more tests, then open the dashboard | Averages, minimum and maximum update |
| B10 | In **History**, search for part of a label | Only matching rows remain |
| B11 | Search for text that matches nothing | "No soil tests match …" |
| B12 | Change the sort to "Sample date, oldest" | Row order changes |

### B2. Camera capture

Needs a device with a camera. `127.0.0.1` counts as a secure context, so this works
locally without HTTPS; on a phone over the network you need HTTPS.

| # | Action | Expected |
|---|---|---|
| B13 | **Upload soil image** → **Use the camera** | The browser asks for permission, then a live preview appears |
| B14 | Deny permission, then reopen the tab | A clear message explaining how to allow it, not a crash |
| B15 | Allow it and press **Switch camera** on a phone | The view switches between front and rear |
| B16 | On a laptop with one camera | **Switch camera** stays disabled |
| B17 | Press **Take photo** | The captured photo appears in the preview, named `camera-<timestamp>.jpg` |
| B18 | Upload it | It passes validation and is preprocessed like any file |
| B19 | Navigate away while the camera is live | The camera light goes out |

### C. Image validation — the failures matter most

| # | Action | Expected |
|---|---|---|
| C1 | **Upload soil image**, press **Upload and process** with nothing chosen | "Choose a soil photo first." |
| C2 | Choose `fake.jpg` (the renamed text file), upload | Red panel: "File content is not a recognised image…", failed check `magic_bytes`, HTTP 415 |
| C3 | Choose `wrong.jpg` (the renamed PNG), upload | "…does not match its actual content (PNG)", check `extension_matches_content` |
| C4 | Choose a `.txt` file | Rejected on the extension |
| C5 | Choose `big.jpg` if you made one | "File is too large. Maximum size is 8 MB." |
| C6 | Choose your real soil photo, press **Check image only** | Eight green ticks; the note says nothing was saved |
| C7 | Confirm nothing was saved | The dashboard image count has not changed |

### D. Upload and OpenCV preprocessing

| # | Action | Expected |
|---|---|---|
| D1 | With the real photo chosen, pick a soil test in **Link to soil test** and press **Upload and process** | Green message: saved as image #n and linked to soil test #m |
| D2 | Look at the before/after panel | Two images side by side, labelled, the right one clearer |
| D3 | Look at **Pipeline steps** | Four steps with their actual parameters, plus the note on why white balance is not applied |
| D4 | Look at **Photo quality** | Brightness, contrast, sharpness, clipped pixels; warnings if the photo is dark or blurry |
| D5 | Look at **Colour statistics** | A dominant-colour bar, mean hex, L\*a\*b\* and HSV, with the note that colour is not a nutrient measurement |
| D6 | Upload the **same file again** | "This exact image was already uploaded as image #n", with a link to it |
| D7 | Take a deliberately blurry or very dark photo and upload it | An amber warning naming the problem; the upload still succeeds |
| D8 | Open the linked soil test | The photo appears under "Linked soil images" |

### D2. Orientation, background removal and augmentation

| # | Action | Expected |
|---|---|---|
| D9 | Upload a portrait photo taken on a phone | It appears upright, not sideways |
| D10 | Open the image record | "EXIF orientation" shows the tag and the transform applied |
| D11 | Look at **Background removed** | The sample is isolated; the surroundings are black |
| D12 | Upload a photo that fills the frame with soil | Segmentation keeps most of the frame, which is correct |
| D13 | Look at **Augmentation preview** | Four labelled variants: flip, rotate 90, small rotation, brightness |

### E. History and records

| # | Action | Expected |
|---|---|---|
| E1 | **History → Soil images** | Thumbnails of the processed images |
| E2 | Open one image | Metadata, SHA-256, pipeline, quality and colour panels |
| E3 | Change its linked soil test and press **Save link** | Confirmation message; the link updates |
| E4 | Set it back to "Not linked" | "Image unlinked." |
| E5 | Delete a soil test that has a linked photo | Dialog warns the images are kept but unlinked |
| E6 | Check **History → Soil images** afterwards | The photo is still there, now unlinked |
| E7 | Delete an image | It disappears from the list and the dashboard count drops |
| E8 | Upload a photo linked to a test, then click **Upload soil image** in the sidebar again | A clean page: no previous result, no preview, and "Do not link" selected |
| E9 | Upload a second photo without choosing a test | It is saved unlinked, and the dashboard's "Images linked to a test" count does not rise |

### F. Failure handling — do not skip this

| # | Action | Expected |
|---|---|---|
| F1 | Stop the PostgreSQL service (Windows: Services → `postgresql-x64-NN` → Stop) | — |
| F2 | Reload the page | The page still loads; a red banner explains the database is unreachable and what to check |
| F3 | Try to save a soil test | A clear error, not a crash |
| F4 | Check the status indicator | Red, "Database unavailable" |
| F5 | Start PostgreSQL again and wait about 20 seconds | The banner disappears by itself — **no restart needed** |
| F6 | Save a soil test | It works |
| F7 | Stop the server with Ctrl+C, then reload the page | "The server cannot be reached", with instructions |

To stop and start PostgreSQL from an **administrator** command prompt:

```
net stop postgresql-x64-16
net start postgresql-x64-16
```

Use the service name that matches your installed version.

### G. API documentation

| # | Action | Expected |
|---|---|---|
| G1 | Open http://127.0.0.1:8000/docs | All 22 endpoints, grouped |
| G2 | `POST /api/auth/login` → **Try it out** → your credentials → Execute | 200 and an `access_token` |
| G3 | Copy the token, press **Authorize**, paste it | Padlocks close |
| G4 | `POST /api/soil-tests` → Try it out → Execute with the sample body | 201 and the created record |
| G5 | Change `"ph"` to `20` and execute again | 422 with a per-field error |
| G6 | `POST /api/images` → choose your photo → **clear the `soil_test_id` box** → Execute | 201 with the full preprocessing record. Left as `string`, it correctly returns 422 |
| G7 | `GET /api/health` | `{"api":"ok","database":"ok", ...}` |

### H. Appearance

| # | Action | Expected |
|---|---|---|
| H1 | Narrow the browser window to about phone width | The sidebar becomes a top bar; nothing overflows sideways |
| H2 | Navigate using only Tab and Enter | Focus is always visible |
| H3 | Reload on a soil test detail page | The same page reloads, not the dashboard |

---

## What was verified before delivery, and what was not

**Verified against PostgreSQL 16 on Linux, 9 December 2026:**

- the 137 automated tests, all passing;
- a scripted Chromium walkthrough, 27 checks, covering the flows in sections A–E and
  H, plus 6 further checks covering E8 and E9 after a navigation bug was found;
- a second scripted walkthrough of 20 checks for the farm, camera, orientation,
  segmentation and augmentation features, run with Chromium's fake camera device
  (`--use-fake-device-for-media-stream`) so capture could be tested without hardware;
- database-down, recovery and orphan-file behaviour (section F) — tested
  programmatically by pointing the app at an unreachable database and back;
- the dataset tool, on synthetic images, duplicates, a renamed text file, an unsupported
  extension, an empty folder, a missing folder and `--dry-run`.

**Not verified, so please check on your machine:**

- the `.bat` files, which could not be run on Linux;
- behaviour on Windows generally, including PostgreSQL installed as a Windows service;
- real soil photographs from a real camera — all testing used synthetic generated
  textures and Chromium's synthetic camera feed, so colour and quality numbers on
  real photos are unknown to me;
- camera capture on an actual phone, including front/rear switching and the HTTPS
  requirement when the app is reached over a network rather than on localhost;
- browsers other than Chromium.

---

## Weeks 4-8 test coverage (added 9 December 2026)

The suite grew from 137 to **187 backend tests**, plus **8 end-to-end browser tests**.

### `backend/tests/test_advisory.py` (41 tests)

Crop ranking, fertiliser arithmetic, trends, model gating, reports and the
endpoints that expose them.

The fertiliser tests assert **exact** values rather than ranges, on purpose. A
recommendation that is quietly 15% out would satisfy a loose assertion and could cost a
farmer a season, so the numbers are pinned to what the chemistry says:

- DAP + urea together supply exactly the nitrogen required (±0.15 kg/ha)
- DAP alone supplies exactly the phosphorus required
- the three-stage schedule splits the urea total without losing or inventing any
- per-acre is per-hectare ÷ 2.4710538147
- bag counts always round **up**, so a farmer never buys too little

The trend tests check direction is judged by *distance from ideal*, not by the number
going up: pH rising from 6.5 to 8.5 must be reported as declining, because it is moving
away from neutral. Changes below a per-measure noise floor must read as stable.

The honesty tests are a safety net against a future change quietly dropping a
disclaimer: every deficiency response must carry `trained_on_real_data: false`, and
fusion must refuse both when the image model is missing **and** when it exists but was
not trained on real data.

### `backend/tests/test_pwa_and_assets.py` (9 tests)

Cheap tests for things that break silently:

- the service worker is served from `/` with `Service-Worker-Allowed: /` — served from
  `/static/` it would control nothing and the app would not be installable
- the manifest is valid JSON and every icon it names resolves
- **every asset the worker precaches actually exists** — a renamed file would otherwise
  make the whole install fail at runtime with no warning
- `index.html` loads no third-party resources (the font is self-hosted, so an offline
  install is not unstyled)

### `tests/e2e/test_advisory_screens.py` (8 tests)

Run separately, against a live server, because they need a browser:

```bash
pip install -r requirements-e2e.txt
python -m playwright install chromium
python run.py                       # one terminal
python -m pytest tests/e2e -q       # another
```

They catch what only a browser notices: a page that throws on load, a route that falls
through to the wrong page, a service worker that fails to register, markup that renders
empty because a field vanished from the response. The last test asserts that **no page
threw a JavaScript error during the entire walkthrough**.

Navigation in these tests waits for `location.hash` to settle rather than calling
`goto()` and continuing. Without that they are flaky: the app may still be finishing a
render that ends in its own `go()` call, which moves the hash back underneath the test.
Three consecutive runs were used to confirm stability.

---

## Cross-browser testing (added 10 December 2026)

The end-to-end suite takes an engine from the `E2E_BROWSER` environment
variable, so the same nine tests run against all three engines without a second
copy of the code.

```bash
python run.py                                    # one terminal

python -m playwright install firefox webkit      # once
set E2E_BROWSER=chromium && python -m pytest tests/e2e -q
set E2E_BROWSER=firefox  && python -m pytest tests/e2e -q
set E2E_BROWSER=webkit   && python -m pytest tests/e2e -q
```

(On macOS or Linux use `E2E_BROWSER=firefox python -m pytest tests/e2e -q`.)

**Status: all three engines pass.** Verified 10 December 2026 on Windows 11 with
Playwright 1.49.1:

| Engine | Version | Result |
|---|---|---|
| Chromium | 131.0.6778.33 (build v1148) | **9 passed** in 18.4 s |
| Firefox | 132.0 (build v1466) | **9 passed** in 21.7 s |
| WebKit | 18.2 (build v2104) | **9 passed** in 21.6 s |

27 test runs across three rendering engines, no failures, and no
engine-specific workarounds anywhere in the test code.

WebKit was the one worth running: it is the engine behind Safari and iOS, where
service workers and `getUserMedia` behave least like Chromium. Hash routing, the
inline SVG charts, service worker registration and the language switch all
behave identically there.

What this does **not** cover: these are headless engines on a desktop. Real
Safari on an iPhone and Chrome on a low-end Android handset remain untested —
the camera capture path in particular, which needs a physical device.

## Contextual help

Nineteen help topics, in all four languages, covering the six soil measures and
the statistics most likely to be misread: p-value, R², the confidence interval,
and the degradation projection.

Check by hand:

1. Open a soil test. Each measure label has a small **i**. Press one — a panel
   explains the measure and the band it falls in.
2. Press **Escape**, then click elsewhere. Both close it, and focus returns to
   the button that opened it.
3. Switch to Kannada or Tamil and press **i** again. The help text is
   translated, not left in English.
4. Tab to an **i** with the keyboard and press Enter. It opens, and the Close
   button receives focus.
5. Go offline (DevTools → Network → Offline), reload, and press **i** again. It
   still works: `help.js` is precached by the service worker.

Automated: `node tests/render/check_help_system.js` asserts every declared
topic has text in every language, that an unknown topic renders **no** button
rather than an empty bubble, that the button is `type="button"` so it cannot
submit the soil-test form it sits inside, and that hostile text is escaped.

`backend/tests/test_pwa_and_assets.py` additionally asserts that every script
`index.html` loads is precached by the service worker — the check that was
missing when `help.js` was first added and worked online but not offline.
