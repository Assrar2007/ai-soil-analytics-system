"""Fill a running Soil Analytics instance with presentation demonstration data.

WHAT THIS IS FOR
A live demonstration needs records already in place. An empty app shows empty
states, Trends cannot chart a single reading, and the regression predictor
refuses to fit fewer than three points spanning sixty days. This script creates
five farms with genuinely different stories, a year of soil tests for each, and
real soil photographs, so every screen has something to show and no two screens
show the same thing.

HOW THIS DIFFERS FROM seed_demo_data.py
  - Five farms covering five different soil types, not three.
  - Every optional field is filled: field_location and per-test notes included.
  - Photographs are REAL IMAGES from the downloaded soil dataset, not generated
    textures, so the CNN prediction and the Grad-CAM heat map are meaningful.
  - After each upload the script asks the API what the CNN predicted and prints
    it beside the soil type the farmer reported, so you know before you present
    which cases agree and which do not.

WHAT THIS IS NOT
The soil test values are ILLUSTRATIVE. They were chosen to exercise the
software, and they are not measurements from any real field. The photographs
are real, but they come from a public research dataset, not from these
fictional farms. Nothing seeded here is evidence that the advice this
application produces is agronomically correct. The script prints this reminder
when it finishes, so it cannot quietly become "our data".

USAGE
    venv\\Scripts\\python tools/seed_presentation_data.py ^
        --url https://soil-analytics.eastasia.cloudapp.azure.com ^
        --email demo@example.in --password YourPassword1

    --reset        delete this account's farms, tests and images first
    --no-images    skip photo uploads (much faster, but no CNN demo)
    --dataset DIR  where the class folders live; auto-detected if omitted
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

try:
    import httpx
except ImportError:
    sys.exit("httpx is missing. Run: venv\\Scripts\\pip install httpx")

ROOT = Path(__file__).resolve().parents[1]

# The dataset lives outside git. Two layouts have been used during the project,
# so look for both rather than failing on the one that happens to be absent.
DATASET_CANDIDATES = [
    ROOT / "ml" / "data" / "soil_types",
    ROOT / "dataset" / "raw",
]


# --------------------------------------------------------------------------
# The demonstration farms.
#
# Five farms, five soil types, five different stories. The point is that no two
# screens look alike: one farm is deteriorating, one is stable, one is acidic,
# one is recovering, one is dry. Each drives a visibly different advisory.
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
            "notes": "Continuous cotton for three seasons. Residue removed each year "
                     "and no organic matter returned. The worst-managed plot here.",
        },
        "photo_class": "black",
        "photos": 2,
        # Declining on every measure across the year. This is the farm that makes
        # the trend chart slope downwards and the regression raise alerts.
        "tests": [
            ("Pre-kharif", "2026-02-18", 274, 15.1, 198, 6.2, 0.95, 17.2,
             "Survey no. 42, north corner",
             "Baseline before sowing. Previous season's residue burnt."),
            ("Post-kharif", "2026-06-11", 248, 13.0, 184, 5.9, 0.82, 15.1,
             "Survey no. 42, north corner",
             "After cotton harvest. No farmyard manure applied."),
            ("Mid-season", "2026-09-04", 221, 10.9, 167, 5.6, 0.66, 13.0,
             "Survey no. 42, centre",
             "Leaf yellowing reported by the farmer in the lower half."),
            ("Pre-rabi", "2026-11-28", 196, 8.8, 148, 5.3, 0.51, 11.2,
             "Survey no. 42, north corner",
             "Organic matter now below half a percent. Needs intervention."),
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
            "notes": "Rice then wheat rotation. Farmyard manure before each kharif. "
                     "The contrast case: everything done reasonably well.",
        },
        "photo_class": "alluvial",
        "photos": 2,
        # Stable and healthy. Shows what the advisory says when nothing is wrong,
        # and gives the soil health score something high to display.
        "tests": [
            ("Pre-kharif", "2026-03-06", 438, 23.5, 268, 6.7, 2.40, 23.0,
             "Survey no. 17, canal side",
             "Farmyard manure applied three weeks before sampling."),
            ("Post-kharif", "2026-07-14", 446, 24.8, 274, 6.8, 2.50, 24.5,
             "Survey no. 17, canal side",
             "Rice harvested. Straw incorporated rather than removed."),
            ("Pre-rabi", "2026-11-30", 452, 25.6, 281, 6.75, 2.60, 23.8,
             "Survey no. 17, canal side",
             "Stable across the year. No corrective action indicated."),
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
            "notes": "Sloping rainfed terrace, never limed. Strongly acidic, which "
                     "locks up phosphorus regardless of how much is applied.",
        },
        "photo_class": "laterite",
        "photos": 1,
        # Acidic and phosphorus-poor: drives a different crop ranking entirely and
        # triggers the lime recommendation in soil improvement.
        "tests": [
            ("Pre-kharif", "2026-03-08", 203, 7.4, 131, 5.0, 1.10, 13.5,
             "Terrace 3, upper bench",
             "pH 5.0. Farmer reports poor response to DAP in past seasons."),
            ("Mid-monsoon", "2026-08-02", 196, 7.1, 128, 4.95, 1.05, 16.8,
             "Terrace 3, upper bench",
             "Moisture higher after rain, chemistry unchanged."),
            ("Pre-rabi", "2026-12-01", 188, 6.9, 126, 4.9, 1.00, 12.1,
             "Terrace 3, lower bench",
             "Still acidic. Liming is the limiting intervention, not fertiliser."),
        ],
    },
    {
        "farm": {
            "name": "Red hill block",
            "village": "Dindori",
            "district": "Nashik",
            "state": "Maharashtra",
            "area_acres": 3.1,
            "soil_type": "red",
            "irrigation_source": "drip",
            "notes": "Compost and green manure started in early 2026 after a poor "
                     "season. Included to show an IMPROVING trend, not a decline.",
        },
        "photo_class": "red",
        "photos": 1,
        # Rising across the year. Without this farm every trend chart slopes the
        # same way, and the regression looks like it can only detect decline.
        "tests": [
            ("Pre-kharif", "2026-02-24", 188, 9.2, 141, 5.9, 0.70, 12.8,
             "Block B, upper slope",
             "Starting point. Compost programme begins after this sample."),
            ("Post-kharif", "2026-06-20", 214, 11.4, 158, 6.1, 0.95, 14.6,
             "Block B, upper slope",
             "Two compost applications. Organic matter responding."),
            ("Mid-season", "2026-09-12", 243, 13.8, 177, 6.25, 1.25, 16.1,
             "Block B, mid slope",
             "Green manure ploughed in during August."),
            ("Pre-rabi", "2026-12-02", 271, 16.2, 195, 6.4, 1.55, 17.4,
             "Block B, upper slope",
             "Organic matter more than doubled in ten months."),
        ],
    },
    {
        "farm": {
            "name": "Dry west parcel",
            "village": "Dindori",
            "district": "Nashik",
            "state": "Maharashtra",
            "area_acres": 6.0,
            "soil_type": "arid",
            "irrigation_source": "rainfed",
            "notes": "Rainfed and chronically dry. Nutrients are adequate but water "
                     "is the binding constraint, which the crop advisory should reflect.",
        },
        "photo_class": "arid",
        "photos": 1,
        # Nutrients are not the problem here; moisture is. A good advisory should
        # rank drought-tolerant crops, not simply recommend more fertiliser.
        "tests": [
            ("Pre-kharif", "2026-03-12", 231, 12.6, 171, 7.6, 0.58, 7.2,
             "West parcel, near the bund",
             "Moisture 7.2% before the monsoon. Alkaline."),
            ("Mid-monsoon", "2026-08-09", 236, 12.9, 174, 7.55, 0.60, 14.9,
             "West parcel, near the bund",
             "Only the monsoon lifts moisture into a workable range."),
            ("Pre-rabi", "2026-12-03", 228, 12.4, 169, 7.65, 0.55, 6.8,
             "West parcel, centre",
             "Back to 6.8% moisture. Rabi sowing is not viable without irrigation."),
        ],
    },
]


def find_dataset(explicit: str | None) -> Path | None:
    """Locate the folder holding one subfolder per soil class."""
    if explicit:
        p = Path(explicit).expanduser().resolve()
        return p if p.is_dir() else None
    for candidate in DATASET_CANDIDATES:
        if candidate.is_dir():
            return candidate
    return None


def pick_images(dataset: Path, soil_class: str, count: int) -> list[Path]:
    """Choose images deterministically, so re-running seeds the same photos.

    Sorted order rather than random: a demonstration you have rehearsed should
    not show different pictures the second time you run it.
    """
    folder = dataset / soil_class
    if not folder.is_dir():
        return []
    files = sorted(
        p for p in folder.iterdir()
        if p.suffix.lower() in {".jpg", ".jpeg", ".png"} and p.is_file()
    )
    if not files:
        return []
    # Spread the choices across the folder instead of taking the first few, which
    # in several public datasets are near-duplicates of one another.
    step = max(1, len(files) // max(1, count))
    return [files[i * step] for i in range(count) if i * step < len(files)]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", default="http://127.0.0.1:8000")
    ap.add_argument("--email", required=True)
    ap.add_argument("--password", required=True)
    ap.add_argument("--name", default="Demonstration account")
    ap.add_argument("--reset", action="store_true")
    ap.add_argument("--no-images", action="store_true")
    ap.add_argument("--dataset", default=None)
    args = ap.parse_args()

    base = args.url.rstrip("/")
    client = httpx.Client(base_url=base, timeout=60, follow_redirects=True)

    try:
        health = client.get("/api/health").json()
    except Exception as exc:
        return fail(f"Cannot reach {base}\n  {exc}")
    if health.get("database") != "ok":
        return fail(f"The app is up but the database is not reachable: {health}")
    print(f"Server OK  ({health.get('database_info', 'database ok')})")

    # Find the photographs before creating anything, so a missing dataset is
    # reported now rather than after half the records exist.
    dataset = None
    if not args.no_images:
        dataset = find_dataset(args.dataset)
        if dataset is None:
            print("\n  No soil image dataset found. Looked in:")
            for c in DATASET_CANDIDATES:
                print(f"    {c}")
            print("  Continuing WITHOUT photographs. Pass --dataset DIR to include them,")
            print("  or --no-images to silence this.\n")
        else:
            print(f"Dataset    {dataset}")

    login = client.post("/api/auth/login",
                        json={"email": args.email, "password": args.password})
    if login.status_code == 200:
        token = login.json()["access_token"]
        print(f"Logged in as {args.email}")
    else:
        reg = client.post("/api/auth/register", json={
            "full_name": args.name, "email": args.email, "password": args.password})
        if reg.status_code == 409:
            return fail(f"That account exists but the password was refused for {args.email}.")
        if reg.status_code != 201:
            return fail(f"Could not log in or register: {reg.status_code} {reg.text[:200]}")
        token = reg.json()["access_token"]
        print(f"Created account {args.email}")

    auth = {"Authorization": f"Bearer {token}"}

    if args.reset:
        clear_account(client, auth)

    predictions = []          # (farm name, reported type, predicted, confidence)

    for entry in FARMS:
        r = client.post("/api/farms", headers=auth, json=entry["farm"])
        if r.status_code != 201:
            if r.status_code == 409 or "already" in r.text:
                return fail(f"Farm {entry['farm']['name']!r} already exists. "
                            f"Re-run with --reset to start clean.")
            return fail(f"Creating farm failed: {r.status_code} {r.text[:200]}")
        farm_id = r.json()["id"]
        f = entry["farm"]
        print(f"\nFarm: {f['name']}  ({f['area_acres']} acres, {f['soil_type']}, {f['irrigation_source']})")

        last_test_id = None
        for (label, when, n, p, k, ph, om, moist, where, note) in entry["tests"]:
            body = {"farm_id": farm_id, "sample_label": label, "sample_date": when,
                    "field_location": where, "notes": note,
                    "nitrogen": n, "phosphorus": p, "potassium": k,
                    "ph": ph, "organic_matter": om, "moisture": moist}
            tr = client.post("/api/soil-tests", headers=auth, json=body)
            if tr.status_code != 201:
                return fail(f"Creating soil test failed: {tr.status_code} {tr.text[:200]}")
            last_test_id = tr.json()["id"]
            print(f"   {when}  {label:<13} N {n:<5} P {p:<5} K {k:<5} pH {ph:<5} OM {om}")

        # ---- photographs ------------------------------------------------
        if dataset is None:
            continue
        images = pick_images(dataset, entry["photo_class"], entry["photos"])
        if not images:
            print(f"   (no images found for class {entry['photo_class']!r})")
            continue
        for img_path in images:
            with open(img_path, "rb") as fh:
                ir = client.post(
                    "/api/images", headers=auth,
                    files={"file": (img_path.name, fh, "image/jpeg")},
                    data={"soil_test_id": str(last_test_id)},
                )
            if ir.status_code != 201:
                print(f"   photo {img_path.name} rejected: {ir.status_code} {ir.text[:160]}")
                continue
            image_id = ir.json()["id"]
            print(f"   photo uploaded: {img_path.name}")

            # Ask what the CNN made of it. Knowing this BEFORE the presentation
            # is the whole point: you can choose which image to open on stage,
            # and you will not be surprised by a wrong answer in front of judges.
            cr = client.get(f"/api/images/{image_id}/classify", headers=auth)
            if cr.status_code == 200:
                c = cr.json()
                if c.get("available"):
                    predictions.append((entry["farm"]["name"], entry["photo_class"],
                                        c.get("label"), c.get("confidence")))
                else:
                    predictions.append((entry["farm"]["name"], entry["photo_class"],
                                        "unavailable", None))

    summary(client, auth, predictions)
    return 0


def clear_account(client, auth):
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


def summary(client, auth, predictions):
    s = client.get("/api/dashboard/summary", headers=auth).json()
    print("\n" + "-" * 72)
    print(f"  Farms {s.get('farm_count', '?')}   "
          f"Soil tests {s.get('soil_test_count', '?')}   "
          f"Soil images {s.get('image_count', '?')}")
    print("-" * 72)

    if predictions:
        print("\n  SOIL-TYPE CNN, photograph by photograph")
        print(f"  {'Farm':<18}{'reported':<12}{'CNN said':<12}{'confidence'}")
        for farm, reported, predicted, conf in predictions:
            mark = "  " if predicted == reported else " *"
            c = f"{conf * 100:.1f}%" if isinstance(conf, (int, float)) else "-"
            print(f"{mark}{farm:<18}{reported:<12}{str(predicted):<12}{c}")
        wrong = [p for p in predictions if p[2] != p[1]]
        if wrong:
            print("\n  * marks a disagreement between the reported soil type and the model.")
            print("    Do not hide these. Alluvial scores F1 0.42 on 52 training images,")
            print("    and saying so before a judge finds it is worth more than the")
            print("    headline 86.11% accuracy is.")

    print("""
  THE SOIL TEST VALUES ABOVE ARE ILLUSTRATIVE. They were chosen to exercise
  the software and are not measurements from any real field. The photographs
  are real, but they come from a public research dataset (CC BY-NC 4.0), not
  from these farms, which are fictional. Nothing seeded here is evidence that
  this application's advice is agronomically correct.

  Worth opening, in this order:
    My farms       five farms, five soil types, five different stories
    Trends         "North plot" declines and raises alerts
                   "Red hill block" rises - the model detects both directions
    Crop advisory  newest "Upper terrace" test - acidity drives lime, not NPK
                   newest "Dry west parcel" test - water, not fertiliser
    Image record   open a photo, scroll to "Soil type from photograph",
                   then press "Show Grad-CAM"
    Compare        first and last "North plot" tests side by side
    Settings       switch to Hindi, then revisit Crop advisory
""")


def fail(message: str) -> int:
    print(f"\n[X] {message}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
