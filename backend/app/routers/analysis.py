"""Soil analysis, crop ranking and fertiliser advice (Weeks 5 and 6)."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import Response as RawResponse
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_farmer
from ..models import Farmer
from ..services import deficiency, fertilizer, fusion, soil_cnn, trends
from ..services.advisory import interpret
from ..services.crops import CROPS, SEASONS, rank_crops
from sqlalchemy import select
from ..models import SoilTest

router = APIRouter(tags=["Soil analysis & advisory"])


def _test_and_farm(db: Session, farmer: Farmer, test_id: int):
    from .soil_tests import get_owned_test

    test = get_owned_test(db, farmer, test_id)
    return test, test.farm


def _find_crop(name: str | None) -> dict | None:
    if not name:
        return None
    wanted = name.strip().lower()
    for crop in CROPS:
        if crop["name"].lower() == wanted or crop["name"].lower().split(" (")[0] == wanted:
            return crop
    raise HTTPException(status.HTTP_404_NOT_FOUND,
                        f"No crop named “{name}”. See GET /api/crops for the list.")


@router.get("/api/ml/status", summary="Which models are loaded, and what they were trained on")
def ml_status():
    return {
        "deficiency_model": deficiency.model_info(),
        "soil_type_cnn": soil_cnn.model_info(),
        "note": "Any model reported here with trained_on_real_data false must not be presented "
                "as a validated result.",
    }


@router.get("/api/crops", summary="The crop compatibility table used for ranking")
def list_crops():
    return {
        "count": len(CROPS),
        "seasons": SEASONS,
        "crops": [{"key": c["key"], "name": c["name"], "family": c["family"], "ph_ideal": list(c["ph_ideal"]),
                   "ph_tolerable": list(c["ph_ok"]), "water_need": c["water"],
                   "seasons": c["seasons"],
                   "recommended_npk_kg_ha": {"N": c["npk"][0], "P2O5": c["npk"][1], "K2O": c["npk"][2]},
                   "note": c["note"]} for c in CROPS],
        "source": "Commonly published pH ranges and nutrient demands for Indian conditions, "
                  "gathered for a demonstration. Not validated for any specific district.",
    }


@router.get("/api/soil-tests/{test_id}/analysis",
            summary="Soil health score, deficiency prediction and SHAP explanation")
def analysis(test_id: int, farmer: Farmer = Depends(get_current_farmer), db: Session = Depends(get_db)):
    test, farm = _test_and_farm(db, farmer, test_id)
    prediction = deficiency.predict(test)
    image_prediction = _latest_image_prediction(db, test)
    return {
        "soil_test_id": test.id,
        "farm": {"id": farm.id, "name": farm.name} if farm else None,
        "soil_health_score": deficiency.soil_health_score(test),
        "deficiency_diagnosis": prediction,
        "soil_type_from_image": image_prediction,
        "hybrid_fusion": fusion.fuse(prediction, image_prediction),
        "threshold_interpretation": interpret(test),
        "explainability": {
            "shap_contributions": prediction.get("shap_contributions"),
            "note": prediction.get("shap_note"),
        },
    }


def _latest_image_prediction(db: Session, test) -> dict | None:
    """Classify the newest photograph linked to this soil test, if there is one."""
    import cv2

    from ..models import SoilImage
    from ..services import storage

    image = db.scalars(
        select(SoilImage).where(SoilImage.soil_test_id == test.id)
        .order_by(SoilImage.created_at.desc(), SoilImage.id.desc()).limit(1)
    ).first()
    if image is None:
        return None
    # The original photograph, matching what the CNN was trained on. See the
    # note in routers/images.py: classifying the OpenCV-processed variant
    # instead costs about four points of accuracy.
    try:
        source = storage.imread("original", image.stored_filename)
    except FileNotFoundError:
        return None
    if source is None:
        return None
    result = soil_cnn.predict(source)
    result["image_id"] = image.id
    return result


@router.get("/api/soil-tests/{test_id}/crops", summary="Crops ranked by suitability for this soil")
def crop_recommendations(
    test_id: int,
    season: Literal["kharif", "rabi", "summer", "perennial"] | None = Query(None),
    limit: int = Query(8, ge=1, le=20),
    farmer: Farmer = Depends(get_current_farmer), db: Session = Depends(get_db),
):
    test, farm = _test_and_farm(db, farmer, test_id)
    return rank_crops(test, farm, season=season, limit=limit)


@router.get("/api/soil-tests/{test_id}/fertiliser", summary="Fertiliser quantities and schedule")
def fertiliser_plan(
    test_id: int,
    crop: str | None = Query(None, description="Crop name from GET /api/crops. Omitted, a general cereal dose is used."),
    area_acres: float | None = Query(None, gt=0, le=100000, description="Defaults to the farm's area"),
    farmer: Farmer = Depends(get_current_farmer), db: Session = Depends(get_db),
):
    test, farm = _test_and_farm(db, farmer, test_id)
    chosen = _find_crop(crop)
    area = area_acres if area_acres is not None else (float(farm.area_acres) if farm and farm.area_acres else None)
    plan = fertilizer.calculate(test, chosen, area_acres=area)
    plan["soil_improvement"] = fertilizer.soil_improvement(test)
    plan["farm"] = {"id": farm.id, "name": farm.name} if farm else None
    return plan


@router.get("/api/soil-tests/{test_id}/advisory",
            summary="Everything for one soil test: score, diagnosis, crops, fertiliser, improvement")
def full_advisory(
    test_id: int,
    season: Literal["kharif", "rabi", "summer", "perennial"] | None = Query(None),
    farmer: Farmer = Depends(get_current_farmer), db: Session = Depends(get_db),
):
    """One call for the report and the advisory screen, so they cannot disagree."""
    test, farm = _test_and_farm(db, farmer, test_id)
    prediction = deficiency.predict(test)
    ranking = rank_crops(test, farm, season=season, limit=6)
    top = _find_crop(ranking["ranking"][0]["crop"]) if ranking["ranking"] else None
    area = float(farm.area_acres) if farm and farm.area_acres else None
    plan = fertilizer.calculate(test, top, area_acres=area)
    plan["soil_improvement"] = fertilizer.soil_improvement(test)

    return {
        "soil_test": {
            "id": test.id, "sample_label": test.sample_label,
            "sample_date": test.sample_date.isoformat(),
            "nitrogen": float(test.nitrogen), "phosphorus": float(test.phosphorus),
            "potassium": float(test.potassium), "ph": float(test.ph),
            "organic_matter": float(test.organic_matter), "moisture": float(test.moisture),
        },
        "farm": {"id": farm.id, "name": farm.name,
                 "area_acres": float(farm.area_acres) if farm.area_acres else None} if farm else None,
        "soil_health_score": deficiency.soil_health_score(test),
        "deficiency_diagnosis": prediction,
        "crop_recommendations": ranking,
        "fertiliser_plan": plan,
        "disclaimer": "Generated from threshold rules, a model trained on synthetic data, and "
                      "published reference values. Not validated agronomic advice.",
    }


# ---------------- Week 7: history, trends and degradation ----------------

@router.get("/api/farms/{farm_id}/trends",
            summary="Soil parameter trends and degradation alerts for one farm")
def farm_trends(farm_id: int, farmer: Farmer = Depends(get_current_farmer),
                db: Session = Depends(get_db)):
    from .farms import get_owned_farm

    farm = get_owned_farm(db, farmer, farm_id)
    tests = db.scalars(
        select(SoilTest).where(SoilTest.farm_id == farm.id)
        .order_by(SoilTest.sample_date.asc(), SoilTest.id.asc())
    ).all()
    result = trends.analyse(tests)
    result["farm"] = {"id": farm.id, "name": farm.name}
    return result


@router.get("/api/trends", summary="Soil parameter trends across all your soil tests")
def all_trends(farmer: Farmer = Depends(get_current_farmer), db: Session = Depends(get_db)):
    tests = db.scalars(
        select(SoilTest).where(SoilTest.farmer_id == farmer.id)
        .order_by(SoilTest.sample_date.asc(), SoilTest.id.asc())
    ).all()
    return trends.analyse(tests)


# Deliberately NOT /api/soil-tests/compare. That path collides with
# /api/soil-tests/{test_id}, and which one wins depends only on the order the
# routers happen to be registered in main.py — so "compare" was being parsed as
# a test id and rejected as "must be a number". A separate path cannot break
# that way when routers are reordered.
@router.get("/api/compare", summary="Compare two or more soil tests side by side")
def compare_tests(
    ids: str = Query(..., description="Comma-separated soil test ids, e.g. 3,7,11"),
    farmer: Farmer = Depends(get_current_farmer), db: Session = Depends(get_db),
):
    try:
        wanted = [int(part) for part in ids.split(",") if part.strip()]
    except ValueError:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY,
                            "ids must be comma-separated whole numbers, e.g. 3,7,11")
    unique = list(dict.fromkeys(wanted))
    if len(unique) < 2:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY,
                            "Choose at least two different soil tests to compare.")
    if len(unique) > 10:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY,
                            "Compare at most ten soil tests at a time.")

    tests = db.scalars(select(SoilTest).where(SoilTest.farmer_id == farmer.id,
                                              SoilTest.id.in_(unique))).all()
    found = {t.id for t in tests}
    missing = [i for i in unique if i not in found]
    if missing:
        raise HTTPException(status.HTTP_404_NOT_FOUND,
                            f"Soil test(s) not found: {', '.join(map(str, missing))}")
    return trends.compare(tests)


# ---------------- Week 8: PDF reports ----------------

def _slug(text: str) -> str:
    keep = [c if (c.isalnum() or c in " -_") else "" for c in text]
    return ("".join(keep).strip().replace(" ", "_") or "report")[:60]


@router.get("/api/soil-tests/{test_id}/report.pdf",
            summary="Download a PDF report (soil analysis or crop advisory)",
            response_class=RawResponse)
def download_report(
    test_id: int,
    kind: Literal["soil", "advisory"] = Query("soil", description="Which report to build"),
    season: Literal["kharif", "rabi", "summer", "perennial"] | None = Query(None),
    farmer: Farmer = Depends(get_current_farmer), db: Session = Depends(get_db),
):
    from ..services import reports

    test, farm = _test_and_farm(db, farmer, test_id)

    if kind == "soil":
        prediction = deficiency.predict(test)
        image_prediction = _latest_image_prediction(db, test)
        payload = {
            "soil_health_score": deficiency.soil_health_score(test),
            "deficiency_diagnosis": prediction,
            "soil_type_from_image": image_prediction,
            "hybrid_fusion": fusion.fuse(prediction, image_prediction),
        }
        history = None
        if farm is not None:
            siblings = db.scalars(
                select(SoilTest).where(SoilTest.farm_id == farm.id)
                .order_by(SoilTest.sample_date.asc(), SoilTest.id.asc())
            ).all()
            history = trends.analyse(siblings)
        pdf = reports.soil_report(farmer, test, payload, history)
        filename = f"soil_analysis_{_slug(test.sample_label)}.pdf"
    else:
        advisory = full_advisory(test_id, season, farmer, db)
        pdf = reports.advisory_report(farmer, test, advisory)
        filename = f"crop_advisory_{_slug(test.sample_label)}.pdf"

    return RawResponse(
        content=pdf, media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"',
                 "Cache-Control": "private, no-store"},
    )
