"""Fill a running Soil Analytics instance with demonstration data.

WHAT THIS IS FOR
A live demonstration needs records already in place: an empty app shows empty
states, and Trends needs several readings before it can chart anything. This
script creates three farms with contrasting soil, a year of soil tests for each,
and a few soil photographs, so every screen has something real to show.

WHAT THIS IS NOT
The soil test values are *illustrative*, chosen to demonstrate the software.
They are not measurements from any real field, and the photographs are
generated textures, not soil photographs. Nothing here is evidence that the
application's advice is agronomically correct. The script prints this reminder
when it finishes, so it cannot quietly become "our dataset".

USAGE
    python tools/seed_demo_data.py --email you@example.com --password YourPass1

The account is created if it does not exist, and logged into if it does.
Seeding the account you already present from means you do not have to log out.

    --url     http://127.0.0.1:8000   where the app is running
    --reset   delete this account's existing farms, tests and images first
    --no-images   skip the photo uploads (faster)
"""
from __future__ import annotations

import argparse
import io
import sys
from datetime import date

try:
    import httpx
except ImportError:
    sys.exit("httpx is missing. Run: venv\\Scripts\\pip install httpx")

try:
    import cv2
    import numpy as np
except ImportError:
    cv2 = None


# --------------------------------------------------------------------------
# The demonstration data
#
# Three farms that tell different stories, so the advisory and trend screens
# produce visibly different output rather than three versions of the same thing.
# --------------------------------------------------------------------------

FARMS = [
    {
        "farm": {
            "name": "North plot",
            "village": "Ozar",
            "district": "Nashik",
            "state": "Maharashtra",
            "area_acres": 4.5,
            "soil_type": "black",
            "irrigation_source": "borewell",
            "notes": "Continuous cotton for three seasons. Residue removed each year.",
        },
        # Declining across the year: this is the farm that raises alerts.
        "tests": [
            ("Pre-kharif", "2026-03-04", 268, 14.0, 192, 6.1, 0.9, 16.5),
            ("Post-kharif", "2026-07-11", 241, 12.1, 178, 5.8, 0.75, 14.0),
            ("Mid-season", "2026-09-19", 218, 10.4, 163, 5.5, 0.62, 12.4),
            ("Pre-rabi", "2026-11-28", 196, 8.8, 148, 5.3, 0.51, 11.2),
        ],
    },
    {
        "farm": {
            "name": "Canal field",
            "village": "Ozar",
            "district": "Nashik",
            "state": "Maharashtra",
            "area_acres": 2.8,
            "soil_type": "alluvial",
            "irrigation_source": "canal",
            "notes": "Rice then wheat. Farmyard manure applied before each kharif.",
        },
        # Well managed and stable: the contrast case, high soil health score.
        "tests": [
            ("Pre-kharif", "2026-03-06", 438, 23.5, 268, 6.7, 2.4, 23.0),
            ("Post-kharif", "2026-07-14", 446, 24.8, 274, 6.8, 2.5, 24.5),
            ("Pre-rabi", "2026-11-30", 452, 25.6, 281, 6.75, 2.6, 23.8),
        ],
    },
    {
        "farm": {
            "name": "Upper terrace",
            "village": "Ozar",
            "district": "Nashik",
            "state": "Maharashtra",
            "area_acres": 1.2,
            "soil_type": "laterite",
            "irrigation_source": "rainfed",
            "notes": "Sloping rainfed terrace. Acidic, never limed.",
        },
        # Acidic and phosphorus-poor: drives a different crop ranking and
        # triggers the lime recommendation in soil improvement.
        "tests": [
            ("Pre-kharif", "2026-03-08", 203, 7.4, 131, 5.0, 1.1, 13.5),
            ("Pre-rabi", "2026-12-01", 188, 6.9, 126, 4.9, 1.0, 12.1),
        ],
    },
]

# Soil photographs to generate: (label, BGR base colour, which farm/test index)
PHOTOS = [
    ("black cotton soil", (38, 42, 50), 0, 3),
    ("alluvial loam", (62, 92, 132), 1, 2),
    ("red laterite", (44, 62, 128), 2, 1),
    ("unlinked sample", (70, 104, 142), None, None),
]


def soil_texture(base_bgr, width=900, height=700, seed=1):
    """A synthetic soil-like texture. NOT a photograph of soil."""
    rng = np.random.default_rng(seed)
    img = np.zeros((height, width, 3), np.float32)
    img[:] = base_bgr
    img += rng.normal(0, 22, (height, width, 1)).astype(np.float32)
    img += cv2.GaussianBlur(
        rng.normal(0, 38, (height, width, 1)).astype(np.float32), (0, 0), 3)[..., None]
    for _ in range(220):                       # pebbles and clods
        cx, cy = int(rng.integers(0, width)), int(rng.integers(0, height))
        r = int(rng.integers(2, 11))
        shade = float(rng.integers(-38, 38))
        cv2.circle(img, (cx, cy), r,
                   tuple(float(c + shade) for c in base_bgr), -1)
    return np.clip(img, 0, 255).astype(np.uint8)


# --------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", default="http://127.0.0.1:8000")
    ap.add_argument("--email", required=True)
    ap.add_argument("--password", required=True)
    ap.add_argument("--name", default="Demo Farmer")
    ap.add_argument("--reset", action="store_true",
                    help="delete this account's existing farms, tests and images first")
    ap.add_argument("--no-images", action="store_true")
    args = ap.parse_args()

    base = args.url.rstrip("/")
    client = httpx.Client(base_url=base, timeout=30)

    # Is the server even up? A clear message beats a stack trace.
    try:
        health = client.get("/api/health").json()
    except Exception as exc:
        return fail(f"Cannot reach {base} - is run.bat running?\n  {exc}")
    if health.get("database") != "ok":
        return fail(f"The app is running but the database is not reachable: {health}")
    print(f"Server OK  ({health['database_info']})")

    # Log in, or register if this is a new account.
    login = client.post("/api/auth/login",
                        json={"email": args.email, "password": args.password})
    if login.status_code == 200:
        token = login.json()["access_token"]
        print(f"Logged in as {args.email}")
    else:
        reg = client.post("/api/auth/register", json={
            "full_name": args.name, "email": args.email, "password": args.password})
        if reg.status_code == 409:
            # The account exists, so the earlier login failed on the password
            # rather than because the account was missing. Saying "could not
            # register" here points at the wrong problem entirely.
            return fail(f"The password is wrong for {args.email}.\n"
                        f"    That account exists - the login was refused, so the script tried to\n"
                        f"    create it and the server correctly refused that too.\n"
                        f"    Check for a leftover placeholder like YOUR_ in front of the password.")
        if reg.status_code != 201:
            return fail(f"Could not log in or register: {reg.status_code} {reg.text[:200]}")
        token = reg.json()["access_token"]
        print(f"Created account {args.email}")

    auth = {"Authorization": f"Bearer {token}"}

    if args.reset:
        clear_account(client, auth)

    # ---- farms and soil tests -------------------------------------------
    created_tests = {}          # (farm index, test index) -> soil test id
    for f_i, entry in enumerate(FARMS):
        r = client.post("/api/farms", headers=auth, json=entry["farm"])
        if r.status_code != 201:
            if "already" in r.text or r.status_code == 409:
                return fail(f"Farm {entry['farm']['name']!r} already exists. "
                            f"Re-run with --reset to start clean.")
            return fail(f"Creating farm failed: {r.status_code} {r.text[:200]}")
        farm_id = r.json()["id"]
        print(f"\nFarm: {entry['farm']['name']}  ({entry['farm']['area_acres']} acres)")

        for t_i, (label, when, n, p, k, ph, om, moist) in enumerate(entry["tests"]):
            body = {"farm_id": farm_id, "sample_label": label, "sample_date": when,
                    "nitrogen": n, "phosphorus": p, "potassium": k,
                    "ph": ph, "organic_matter": om, "moisture": moist}
            tr = client.post("/api/soil-tests", headers=auth, json=body)
            if tr.status_code != 201:
                return fail(f"Creating soil test failed: {tr.status_code} {tr.text[:200]}")
            created_tests[(f_i, t_i)] = tr.json()["id"]
            print(f"   {when}  {label:<12} N {n:<5} P {p:<5} K {k:<5} pH {ph}")

    # ---- soil photographs ------------------------------------------------
    if not args.no_images:
        if cv2 is None:
            print("\nSkipping photos: OpenCV not importable in this interpreter.")
        else:
            print()
            for i, (label, colour, f_i, t_i) in enumerate(PHOTOS):
                img = soil_texture(colour, seed=11 + i)
                ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 92])
                if not ok:
                    continue
                data = {"soil_test_id": str(created_tests[(f_i, t_i)])} if f_i is not None else {}
                ir = client.post("/api/images", headers=auth,
                                 files={"file": (f"{label.replace(' ', '_')}.jpg",
                                                 io.BytesIO(buf.tobytes()), "image/jpeg")},
                                 data=data)
                if ir.status_code != 201:
                    print(f"   photo {label!r} rejected: {ir.status_code} {ir.text[:160]}")
                    continue
                linked = "linked" if f_i is not None else "not linked to a test"
                print(f"   photo uploaded: {label:<20} {linked}")

    summary(client, auth)
    return 0


def clear_account(client, auth):
    """Remove this account's records so the script can be re-run cleanly."""
    for path, key in (("/api/images", "images"), ("/api/soil-tests", "soil tests"),
                      ("/api/farms", "farms")):
        removed = 0
        while True:
            page = client.get(f"{path}?limit=100", headers=auth).json()
            items = page.get("items", [])
            if not items:
                break
            for item in items:
                if client.delete(f"{path}/{item['id']}", headers=auth).status_code in (200, 204):
                    removed += 1
            if len(items) < 100:
                break
        print(f"Removed {removed} {key}")


def summary(client, auth):
    s = client.get("/api/dashboard/summary", headers=auth).json()
    print("\n" + "-" * 68)
    print(f"  Farms {s.get('farm_count', '?')}   "
          f"Soil tests {s.get('soil_test_count', '?')}   "
          f"Soil images {s.get('image_count', '?')}")
    print("-" * 68)
    print("""
  These soil values are ILLUSTRATIVE - chosen to demonstrate the software,
  not measured from any field. The photographs are generated textures, not
  photographs of soil. Nothing seeded here is evidence that the advice the
  app produces is agronomically correct.

  Open the app and try:
    My farms      three farms with contrasting soil
    Trends        pick "North plot" - declining soil raises alerts
    Crop advisory newest North plot test - crops, fertiliser, schedule
    Compare       first and last North plot tests side by side
    Settings      switch to Hindi, then revisit Crop advisory
""")


def fail(message: str) -> int:
    print(f"\n[X] {message}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
