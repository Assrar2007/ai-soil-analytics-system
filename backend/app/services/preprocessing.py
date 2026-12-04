"""OpenCV preprocessing pipeline for soil photographs.

This is classical image processing, NOT a machine-learning model. It prepares
images consistently so that a future model (or a human) can compare them.
It does not and cannot measure N, P, K, pH, organic matter or moisture.
"""
from __future__ import annotations

from ..config import settings  # noqa: F401
import cv2
import numpy as np

PIPELINE_VERSION = "1.0"


def _to_hex(bgr) -> str:
    b, g, r = (int(round(float(c))) for c in bgr)
    return f"#{r:02x}{g:02x}{b:02x}"


def resize_and_center_crop(image: np.ndarray, size: int) -> tuple[np.ndarray, dict]:
    h, w = image.shape[:2]
    scale = size / min(h, w)
    new_w, new_h = max(size, round(w * scale)), max(size, round(h * scale))
    interp = cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC
    resized = cv2.resize(image, (new_w, new_h), interpolation=interp)
    x0, y0 = (new_w - size) // 2, (new_h - size) // 2
    crop = resized[y0:y0 + size, x0:x0 + size]
    return crop, {"scale": round(scale, 4), "interpolation": "INTER_AREA" if scale < 1 else "INTER_CUBIC",
                  "resized_to": [new_w, new_h], "crop_box_xywh": [x0, y0, size, size]}


def quality_metrics(image: np.ndarray) -> dict:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    brightness = float(hsv[:, :, 2].mean())
    contrast = float(gray.std())
    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    clipped = float(((gray >= 250) | (gray <= 5)).mean())
    warnings = []
    if brightness < 50:
        warnings.append("Image is very dark; retake in daylight or brighter, even light.")
    if brightness > 225:
        warnings.append("Image is very bright and may be overexposed.")
    if clipped > 0.20:
        warnings.append(f"{clipped:.0%} of pixels are pure black or white, so detail is lost.")
    if sharpness < 40:
        warnings.append("Image looks blurry (low Laplacian variance); hold the camera steady and focus on the soil.")
    if contrast < 8:
        warnings.append("Very low contrast; the image may be nearly uniform.")
    return {
        "brightness_mean_0_255": round(brightness, 1),
        "contrast_std_0_255": round(contrast, 1),
        "sharpness_laplacian_var": round(sharpness, 1),
        "clipped_pixel_ratio": round(clipped, 4),
        "warnings": warnings,
        "acceptable": not warnings,
        "note": "Automatic checks cannot confirm that the photo actually shows soil.",
    }


def color_features(image: np.ndarray, clusters: int = 3) -> dict:
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float64)
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV).reshape(-1, 3).astype(np.float64)
    mean_bgr = image.reshape(-1, 3).mean(axis=0)

    # Dominant colours with k-means on a deterministic subsample.
    pixels = image.reshape(-1, 3)[::7].astype(np.float32)
    cv2.setRNGSeed(42)
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
    _, labels, centers = cv2.kmeans(pixels, clusters, None, criteria, 3, cv2.KMEANS_PP_CENTERS)
    counts = np.bincount(labels.flatten(), minlength=clusters)
    order = np.argsort(-counts)
    dominant = [{"hex": _to_hex(centers[i]), "share": round(float(counts[i] / counts.sum()), 3)} for i in order]

    return {
        "mean_hex": _to_hex(mean_bgr),
        "mean_rgb": [round(float(mean_bgr[2]), 1), round(float(mean_bgr[1]), 1), round(float(mean_bgr[0]), 1)],
        # OpenCV 8-bit LAB -> CIE scale: L*=L*100/255, a*=a-128, b*=b-128
        "mean_lab": [round(lab[:, 0].mean() * 100 / 255, 2), round(lab[:, 1].mean() - 128, 2), round(lab[:, 2].mean() - 128, 2)],
        "mean_hsv": [round(hsv[:, 0].mean() * 2, 1), round(hsv[:, 1].mean() / 255 * 100, 1), round(hsv[:, 2].mean() / 255 * 100, 1)],
        "dominant_colors": dominant,
        "note": "Descriptive colour statistics of the photo only. Colour depends on lighting and camera; "
                "these values are not nutrient measurements.",
    }


def build_comparison(before: np.ndarray, after: np.ndarray) -> np.ndarray:
    size = before.shape[0]
    bar = 34
    gap = 8
    canvas = np.full((size + bar, size * 2 + gap, 3), 245, dtype=np.uint8)
    canvas[bar:, :size] = before
    canvas[bar:, size + gap:] = after
    font = cv2.FONT_HERSHEY_SIMPLEX
    cv2.putText(canvas, "Before: resized + cropped", (10, 23), font, 0.6, (40, 40, 40), 1, cv2.LINE_AA)
    cv2.putText(canvas, "After: denoise + CLAHE", (size + gap + 10, 23), font, 0.6, (40, 40, 40), 1, cv2.LINE_AA)
    return canvas


def preprocess(image: np.ndarray, size: int) -> dict:
    """Run the pipeline. Returns processed image, comparison image and metadata."""
    steps = [{
        "step": "decode",
        "detail": "Decoded with cv2.imdecode(IMREAD_COLOR) into 3-channel BGR; alpha and greyscale are converted.",
        "why": "Every later step needs the same colour layout.",
    }]

    cropped, crop_info = resize_and_center_crop(image, size)
    steps.append({
        "step": "resize_and_center_crop",
        "params": {"target": [size, size], **crop_info},
        "why": "A fixed, aspect-preserving square size makes images directly comparable and is the input "
               "shape most image models expect. INTER_AREA avoids aliasing when shrinking.",
    })

    quality = quality_metrics(cropped)

    denoised = cv2.bilateralFilter(cropped, d=5, sigmaColor=40, sigmaSpace=5)
    steps.append({
        "step": "bilateral_denoise",
        "params": {"d": 5, "sigmaColor": 40, "sigmaSpace": 5},
        "why": "Reduces camera sensor noise while keeping edges of soil grains and aggregates.",
    })

    colors = color_features(denoised)

    lab = cv2.cvtColor(denoised, cv2.COLOR_BGR2LAB)
    l_channel, a_channel, b_channel = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = cv2.cvtColor(cv2.merge((clahe.apply(l_channel), a_channel, b_channel)), cv2.COLOR_LAB2BGR)
    steps.append({
        "step": "clahe_on_lightness",
        "params": {"colour_space": "LAB", "channel": "L", "clipLimit": 2.0, "tileGridSize": [8, 8]},
        "why": "Evens out shadows and uneven field lighting and makes texture visible. Applied only to "
               "lightness so the soil's hue (a*, b*) is not altered.",
    })
    steps.append({
        "step": "not_applied",
        "detail": "Automatic white balance (e.g. grey-world) is deliberately NOT applied.",
        "why": "Grey-world assumes the scene averages to grey; a close-up of brown soil does not, so it would "
               "distort the real soil colour. Reliable colour correction needs a reference card in the photo.",
    })

    return {
        "processed": enhanced,
        "comparison": build_comparison(cropped, enhanced),
        "steps": steps,
        "quality": quality,
        "color_features": colors,
        "output_size": [size, size],
        "pipeline_version": PIPELINE_VERSION,
        "colour_features_computed_after": "bilateral_denoise (before CLAHE)",
    }
