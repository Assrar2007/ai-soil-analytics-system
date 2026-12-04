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

Expected: **80 passed**.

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

**Verified against PostgreSQL 16 on Linux, 14 November 2026:**

- the 80 automated tests, all passing;
- a scripted Chromium walkthrough, 27 checks, all passing, covering the flows in
  sections A–E and H above, plus 6 further checks covering E8 and E9 after a navigation
  bug was found and fixed;
- database-down, recovery and orphan-file behaviour (section F) — tested
  programmatically by pointing the app at an unreachable database and back;
- the dataset tool, on synthetic images, duplicates, a renamed text file, an unsupported
  extension, an empty folder, a missing folder and `--dry-run`.

**Not verified, so please check on your machine:**

- the `.bat` files, which could not be run on Linux;
- behaviour on Windows generally, including PostgreSQL installed as a Windows service;
- real soil photographs from a real camera — all testing used synthetic generated
  textures, so colour and quality numbers on real photos are unknown to me;
- browsers other than Chromium.
