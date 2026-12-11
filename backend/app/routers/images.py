"""Soil image upload API with server-side validation and OpenCV preprocessing."""
import logging
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile, status
from fastapi.responses import FileResponse, Response as RawResponse
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import cv2
import numpy as np

from ..config import settings
from ..database import get_db
from ..deps import get_current_farmer
from ..models import Farmer, SoilImage, SoilTest
from ..schemas import ImageLinkIn, SoilImageOut, ValidationReport
from ..services import storage
from ..services.image_validation import MIME_BY_FORMAT, ImageValidationError, validate_image_bytes
from ..services.preprocessing import augment, preprocess
from ..services import soil_cnn

log = logging.getLogger("soil")
router = APIRouter(prefix="/api/images", tags=["Soil images"])


def image_to_out(img: SoilImage) -> SoilImageOut:
    out = SoilImageOut.model_validate(img)
    base = f"/api/images/{img.id}/file"
    out.urls = {"original": f"{base}/original", "processed": f"{base}/processed",
                "segmented": f"{base}/segmented", "comparison": f"{base}/comparison",
                "augmentations": f"/api/images/{img.id}/augmentations"}
    return out


async def _read_capped(file: UploadFile | None) -> tuple[bytes | None, str | None]:
    if file is None:
        return None, None
    # Read at most limit+1 bytes so an oversized upload is detected without loading it all.
    data = await file.read(settings.max_upload_bytes + 1)
    return data, file.filename


def _validate(data, filename):
    try:
        return validate_image_bytes(data, filename, max_bytes=settings.max_upload_bytes,
                                    min_side=settings.min_image_side, max_pixels=settings.max_image_pixels)
    except ImageValidationError as exc:
        raise HTTPException(exc.status_code, exc.message, headers={"X-Failed-Check": exc.check})


def _parse_test_id(raw: str | None) -> int | None:
    if raw is None or str(raw).strip() in ("", "null", "none"):
        return None
    try:
        value = int(str(raw).strip())
    except ValueError:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "soil_test_id must be a whole number.")
    if value < 1:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "soil_test_id must be a positive number.")
    return value


def _owned_test(db: Session, farmer: Farmer, test_id: int | None) -> SoilTest | None:
    if test_id is None:
        return None
    test = db.get(SoilTest, test_id)
    if test is None or test.farmer_id != farmer.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Soil test #{test_id} was not found, so the image cannot be linked to it.")
    return test


def _owned_image(db: Session, farmer: Farmer, image_id: int) -> SoilImage:
    img = db.get(SoilImage, image_id)
    if img is None or img.farmer_id != farmer.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Image #{image_id} was not found.")
    return img


@router.post("/validate", response_model=ValidationReport,
             summary="Validate an image without saving it (shows every check that passed)")
async def validate_only(file: UploadFile | None = File(None, description="JPG, JPEG, PNG or WEBP")):
    data, filename = await _read_capped(file)
    v = _validate(data, filename)
    return ValidationReport(valid=True, filename=v.filename, detected_format=v.image_format,
                            file_size_bytes=len(v.data), width=v.width, height=v.height, checks=v.checks)


@router.post("", response_model=SoilImageOut, status_code=status.HTTP_201_CREATED,
             summary="Upload a soil image: validate, preprocess with OpenCV, store, record in PostgreSQL")
async def upload_image(
    file: UploadFile | None = File(None, description="JPG, JPEG, PNG or WEBP soil photo"),
    soil_test_id: str | None = Form(None, description="Optional id of one of your soil tests to link to"),
    farmer: Farmer = Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    test_id = _parse_test_id(soil_test_id)
    _owned_test(db, farmer, test_id)
    data, filename = await _read_capped(file)
    v = _validate(data, filename)

    existing = db.scalar(select(SoilImage).where(SoilImage.farmer_id == farmer.id, SoilImage.sha256 == v.sha256))
    if existing:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"This exact image was already uploaded as image #{existing.id}.",
                            headers={"X-Existing-Image-Id": str(existing.id)})

    result = preprocess(v.image, settings.processed_size,
                        orientation_applied=v.orientation_applied, exif_orientation=v.exif_orientation)
    try:
        names = storage.save_image_set(v.data, v.extension, result["processed"],
                                       result["comparison"], result["segmented"])
    except OSError:
        log.exception("Saving image files failed")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "The server could not save the image files. Check disk space and folder permissions.")

    record = SoilImage(
        farmer_id=farmer.id, soil_test_id=test_id, original_filename=v.filename,
        stored_filename=names["original"], processed_filename=names["processed"],
        segmented_filename=names["segmented"],
        comparison_filename=names["comparison"], image_format=v.image_format,
        file_size_bytes=len(v.data), sha256=v.sha256, width=v.width, height=v.height,
        processed_width=result["output_size"][0], processed_height=result["output_size"][1],
        preprocessing={"pipeline_version": result["pipeline_version"], "steps": result["steps"],
                       "validation_checks": v.checks,
                       "exif_orientation": v.exif_orientation,
                       "orientation_applied": v.orientation_applied,
                       "segmentation": result["segmentation"],
                       "colour_features_computed_after": result["colour_features_computed_after"]},
        quality=result["quality"], color_features=result["color_features"],
    )
    db.add(record)
    try:
        db.commit()
    except Exception:
        db.rollback()
        storage.delete_files(names)  # never leave orphan files when the DB insert fails
        raise
    db.refresh(record)
    return image_to_out(record)


@router.get("", summary="List uploaded images (paginated)")
def list_images(
    limit: int = Query(24, ge=1, le=100), offset: int = Query(0, ge=0),
    soil_test_id: int | None = Query(None, ge=1, description="Only images linked to this soil test"),
    farmer: Farmer = Depends(get_current_farmer), db: Session = Depends(get_db),
):
    query = select(SoilImage).where(SoilImage.farmer_id == farmer.id)
    if soil_test_id is not None:
        query = query.where(SoilImage.soil_test_id == soil_test_id)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = db.scalars(query.order_by(SoilImage.created_at.desc(), SoilImage.id.desc()).limit(limit).offset(offset)).all()
    return {"total": total, "limit": limit, "offset": offset, "items": [image_to_out(i) for i in items]}


@router.get("/{image_id}", response_model=SoilImageOut, summary="Image metadata, quality checks and colour statistics")
def get_image(image_id: int, farmer: Farmer = Depends(get_current_farmer), db: Session = Depends(get_db)):
    return image_to_out(_owned_image(db, farmer, image_id))


@router.patch("/{image_id}", response_model=SoilImageOut, summary="Link an image to a soil test, or unlink it")
def link_image(image_id: int, body: ImageLinkIn, farmer: Farmer = Depends(get_current_farmer), db: Session = Depends(get_db)):
    img = _owned_image(db, farmer, image_id)
    _owned_test(db, farmer, body.soil_test_id)
    img.soil_test_id = body.soil_test_id
    db.commit()
    db.refresh(img)
    return image_to_out(img)


@router.get("/{image_id}/file/{variant}", summary="Download the original, processed or before/after comparison image",
            response_class=FileResponse)
def get_image_file(image_id: int, variant: Literal["original", "processed", "segmented", "comparison"],
                   farmer: Farmer = Depends(get_current_farmer), db: Session = Depends(get_db)):
    img = _owned_image(db, farmer, image_id)
    name = {"original": img.stored_filename, "processed": img.processed_filename,
            "segmented": img.segmented_filename,
            "comparison": img.comparison_filename}[variant]
    media = {"original": MIME_BY_FORMAT.get(img.image_format, "application/octet-stream"),
             "processed": "image/png", "segmented": "image/png", "comparison": "image/jpeg"}[variant]
    headers = {"Cache-Control": "private, max-age=3600"}

    # Local disk streams from the path; S3 has no path, so the bytes are read
    # and returned directly.
    if storage.backend() == "local":
        path = storage.file_path(variant, name)
        if not path.is_file():
            raise HTTPException(status.HTTP_404_NOT_FOUND,
                                f"The {variant} file for image #{image_id} is missing from storage (the database record still exists).")
        return FileResponse(path, media_type=media, headers=headers)

    try:
        data = storage.read_bytes(variant, name)
    except FileNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND,
                            f"The {variant} file for image #{image_id} is missing from storage (the database record still exists).")
    return RawResponse(content=data, media_type=media, headers=headers)


@router.get("/{image_id}/augmentations",
            summary="Feature-preserving augmentation preview (generated on the fly, not stored)",
            response_class=RawResponse)
def augmentation_preview(image_id: int, count: int = Query(4, ge=1, le=8),
                         farmer: Farmer = Depends(get_current_farmer), db: Session = Depends(get_db)):
    """Build a contact sheet of augmented variants of the processed image.

    These are training-pipeline samples. They are generated on request and never
    stored, because augmentation belongs to model training rather than to the
    farmer's record. dataset/tools/build_dataset.py writes them to disk instead.
    """
    img = _owned_image(db, farmer, image_id)
    try:
        source = storage.imread("processed", img.processed_filename)
    except FileNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND,
                            f"The processed file for image #{image_id} is missing from storage.")
    if source is None:
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "The stored image could not be read.")

    variants = augment(source, count=count, seed=img.id)
    tile = 220
    cols = min(len(variants), 4)
    rows = (len(variants) + cols - 1) // cols
    bar = 26
    sheet = np.full((rows * (tile + bar), cols * tile, 3), 245, np.uint8)
    for i, v in enumerate(variants):
        r, c = divmod(i, cols)
        y, x = r * (tile + bar), c * tile
        sheet[y + bar:y + bar + tile, x:x + tile] = cv2.resize(v["image"], (tile, tile),
                                                               interpolation=cv2.INTER_AREA)
        cv2.putText(sheet, v["transform"][:26], (x + 6, y + 18),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (40, 40, 40), 1, cv2.LINE_AA)
    ok, png = cv2.imencode(".png", sheet)
    if not ok:
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "Could not encode the preview.")
    return RawResponse(content=png.tobytes(), media_type="image/png",
                       headers={"Cache-Control": "private, max-age=600"})


@router.get("/{image_id}/classify",
            summary="Soil type from the photograph (reports honestly when the model is untrained)")
def classify_image(image_id: int, farmer: Farmer = Depends(get_current_farmer),
                   db: Session = Depends(get_db)):
    img = _owned_image(db, farmer, image_id)
    # The ORIGINAL image, not the processed one. The CNN is trained on raw
    # photographs; the OpenCV pipeline (bilateral denoise, GrabCut background
    # removal, CLAHE) changes the pixel distribution the model learned from.
    # Measured on the held-out test set: 80.6% raw, 76.7% through "processed",
    # 75.0% through "segmented". Feeding a model something it was not trained
    # on costs accuracy, so it gets the original.
    try:
        source = storage.imread("original", img.stored_filename)
    except FileNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND,
                            f"The original file for image #{image_id} is missing from storage.")
    if source is None:
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "The stored image could not be read.")
    result = soil_cnn.predict(source)
    result["image_id"] = img.id
    result["grad_cam_url"] = f"/api/images/{img.id}/grad-cam" if result.get("available") else None
    return result


@router.get("/{image_id}/grad-cam",
            summary="Grad-CAM heatmap of the regions behind the soil-type prediction",
            response_class=RawResponse)
def grad_cam_image(image_id: int, farmer: Farmer = Depends(get_current_farmer),
                   db: Session = Depends(get_db)):
    img = _owned_image(db, farmer, image_id)
    try:
        source = storage.imread("processed", img.processed_filename)
    except FileNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND,
                            f"The processed file for image #{image_id} is missing from storage.")
    if source is None:
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "The stored image could not be read.")

    result = soil_cnn.grad_cam(source)
    if not result.get("available"):
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"Grad-CAM needs a trained soil-type model. {result.get('reason', '')}")
    ok, png = cv2.imencode(".png", result["overlay"])
    if not ok:
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "Could not encode the heatmap.")
    return RawResponse(content=png.tobytes(), media_type="image/png",
                       headers={"Cache-Control": "private, max-age=600"})


@router.delete("/{image_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete an image and its files")
def delete_image(image_id: int, farmer: Farmer = Depends(get_current_farmer), db: Session = Depends(get_db)):
    img = _owned_image(db, farmer, image_id)
    names = {"original": img.stored_filename, "processed": img.processed_filename,
             "segmented": img.segmented_filename, "comparison": img.comparison_filename}
    db.delete(img)
    db.commit()
    storage.delete_files(names)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
