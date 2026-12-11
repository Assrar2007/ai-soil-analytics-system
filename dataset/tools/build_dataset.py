"""Build a documented soil image dataset from photos you have collected yourself.

This tool does NOT download anything. It takes photos that YOU placed in
dataset/raw/<class_name>/ and turns them into a tidy, documented dataset:

  * validates every file with the same server-side checks the API uses
  * runs the same OpenCV preprocessing pipeline the API uses
  * writes 512x512 processed images to dataset/processed/<class_name>/
  * writes dataset/metadata.csv  (one row per image, with quality + colour stats)
  * writes dataset/dataset_summary.json (counts, failures, pipeline version)

Usage (from the project root, with the virtual environment active):

    python dataset/tools/build_dataset.py
    python dataset/tools/build_dataset.py --raw dataset/raw --out dataset/processed
    python dataset/tools/build_dataset.py --dry-run     (validate only, write nothing)

Expected input layout - the folder name becomes the label:

    dataset/raw/
        clay/        IMG_0001.jpg ...
        sandy/       IMG_0100.jpg ...
        loam/        ...

If you have no labels yet, put everything in dataset/raw/unlabelled/.

IMPORTANT: a label here is whatever YOU wrote on the folder. This script does not
classify soil and makes no claim that the labels are correct. Record where each
photo came from in dataset/DATASET.md.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

import cv2  # noqa: E402

from backend.app.config import settings  # noqa: E402
from backend.app.services.image_validation import ImageValidationError, validate_image_bytes  # noqa: E402
from backend.app.services.preprocessing import PIPELINE_VERSION, augment, preprocess  # noqa: E402

CSV_COLUMNS = [
    "label", "source_file", "processed_file", "format", "file_size_bytes", "sha256",
    "original_width", "original_height", "processed_width", "processed_height",
    "brightness", "contrast", "sharpness", "clipped_ratio", "quality_acceptable", "quality_warnings",
    "exif_orientation", "orientation_applied", "foreground_ratio",
    "mean_hex", "mean_L", "mean_a", "mean_b", "dominant_1_hex", "dominant_1_share", "pipeline_version",
]


def iter_images(raw_dir: Path):
    """Yield (label, path) for every file in dataset/raw/<label>/."""
    for label_dir in sorted(p for p in raw_dir.iterdir() if p.is_dir()):
        for path in sorted(label_dir.rglob("*")):
            if path.is_file() and not path.name.startswith("."):
                yield label_dir.name, path


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate and preprocess your collected soil photos.")
    parser.add_argument("--raw", default=str(PROJECT_ROOT / "dataset" / "raw"))
    parser.add_argument("--out", default=str(PROJECT_ROOT / "dataset" / "processed"))
    parser.add_argument("--size", type=int, default=settings.processed_size)
    parser.add_argument("--dry-run", action="store_true", help="Validate only; write no files.")
    parser.add_argument("--augment", type=int, default=0, metavar="N",
                        help="Also write N feature-preserving augmented copies per image "
                             "(training pipeline only; originals are never replaced).")
    args = parser.parse_args()

    raw_dir, out_dir = Path(args.raw), Path(args.out)
    if not raw_dir.is_dir():
        print(f"No raw folder at {raw_dir}. Create it and add your photos in sub-folders first.")
        return 1

    images = list(iter_images(raw_dir))
    if not images:
        print(f"No images found in {raw_dir}.")
        print("Expected layout: dataset/raw/<label>/photo.jpg  (e.g. dataset/raw/clay/IMG_001.jpg)")
        return 1

    rows, failures, seen_hashes = [], [], {}
    for label, path in images:
        try:
            data = path.read_bytes()
            v = validate_image_bytes(data, path.name, max_bytes=settings.max_upload_bytes,
                                     min_side=settings.min_image_side, max_pixels=settings.max_image_pixels)
        except ImageValidationError as exc:
            failures.append({"file": str(path.relative_to(raw_dir)), "label": label, "reason": exc.message, "check": exc.check})
            print(f"  SKIP  {path.name}: {exc.message}")
            continue
        except OSError as exc:
            failures.append({"file": str(path.relative_to(raw_dir)), "label": label, "reason": str(exc), "check": "read_file"})
            print(f"  SKIP  {path.name}: could not read the file ({exc})")
            continue

        if v.sha256 in seen_hashes:
            failures.append({"file": str(path.relative_to(raw_dir)), "label": label,
                             "reason": f"duplicate of {seen_hashes[v.sha256]}", "check": "duplicate"})
            print(f"  SKIP  {path.name}: duplicate of {seen_hashes[v.sha256]}")
            continue
        seen_hashes[v.sha256] = path.name

        result = preprocess(v.image, args.size, orientation_applied=v.orientation_applied,
                            exif_orientation=v.exif_orientation)
        processed_name = f"{label}__{path.stem}.png"
        if not args.dry_run:
            target_dir = out_dir / label
            target_dir.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(target_dir / f"{label}__{path.stem}_segmented.png"), result["segmented"])
            if args.augment:
                aug_dir = out_dir / label / "augmented"
                aug_dir.mkdir(parents=True, exist_ok=True)
                for n, a in enumerate(augment(result["processed"], count=args.augment, seed=abs(hash(path.name)) % 10000), 1):
                    cv2.imwrite(str(aug_dir / f"{label}__{path.stem}_aug{n}_{a['transform']}.png"), a["image"])
            if not cv2.imwrite(str(target_dir / processed_name), result["processed"]):
                failures.append({"file": str(path.relative_to(raw_dir)), "label": label,
                                 "reason": "OpenCV could not write the processed file", "check": "write_file"})
                continue

        q, c = result["quality"], result["color_features"]
        rows.append({
            "label": label, "source_file": str(path.relative_to(raw_dir)).replace("\\", "/"),
            "processed_file": f"{label}/{processed_name}", "format": v.image_format,
            "file_size_bytes": len(v.data), "sha256": v.sha256,
            "original_width": v.width, "original_height": v.height,
            "processed_width": args.size, "processed_height": args.size,
            "brightness": q["brightness_mean_0_255"], "contrast": q["contrast_std_0_255"],
            "sharpness": q["sharpness_laplacian_var"], "clipped_ratio": q["clipped_pixel_ratio"],
            "quality_acceptable": q["acceptable"], "quality_warnings": " | ".join(q["warnings"]),
            "exif_orientation": v.exif_orientation or "", "orientation_applied": v.orientation_applied,
            "foreground_ratio": result["segmentation"].get("foreground_ratio", ""),
            "mean_hex": c["mean_hex"], "mean_L": c["mean_lab"][0], "mean_a": c["mean_lab"][1], "mean_b": c["mean_lab"][2],
            "dominant_1_hex": c["dominant_colors"][0]["hex"], "dominant_1_share": c["dominant_colors"][0]["share"],
            "pipeline_version": PIPELINE_VERSION,
        })
        flag = "" if q["acceptable"] else "  (quality warning)"
        print(f"  OK    {path.name} -> {processed_name}{flag}")

    counts: dict[str, int] = {}
    for row in rows:
        counts[row["label"]] = counts.get(row["label"], 0) + 1
    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "generated_by": "dataset/tools/build_dataset.py",
        "pipeline_version": PIPELINE_VERSION,
        "processed_size": [args.size, args.size],
        "augmented_copies_per_image": args.augment,
        "images_found": len(images),
        "images_accepted": len(rows),
        "images_rejected": len(failures),
        "images_with_quality_warnings": sum(1 for r in rows if not r["quality_acceptable"]),
        "counts_per_label": counts,
        "rejections": failures,
        "note": "Labels are the folder names chosen by the person who collected the photos. "
                "This tool does not classify soil and does not verify the labels.",
    }

    if not args.dry_run:
        meta_path = PROJECT_ROOT / "dataset" / "metadata.csv"
        with open(meta_path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=CSV_COLUMNS)
            writer.writeheader()
            writer.writerows(rows)
        (PROJECT_ROOT / "dataset" / "dataset_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(f"\n{len(rows)} accepted, {len(failures)} rejected, out of {len(images)} files.")
    print(f"Labels: {counts or 'none'}")
    if args.dry_run:
        print("Dry run: nothing was written.")
    else:
        print("Wrote dataset/metadata.csv, dataset/dataset_summary.json and dataset/processed/<label>/*.png")
    return 0 if rows else 1


if __name__ == "__main__":
    raise SystemExit(main())
