"""Dashboard summary and health check."""
from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import check_database, get_db
from ..deps import get_current_farmer
from ..models import Farm, Farmer, SoilImage, SoilTest
from .images import image_to_out
from .soil_tests import _image_counts, compute_stats, to_out

router = APIRouter(tags=["Dashboard & health"])


@router.get("/api/health", summary="Is the API running and is PostgreSQL reachable?")
def health():
    ok, info = check_database()
    return {"api": "ok", "database": "ok" if ok else "unavailable", "database_info": info}


@router.get("/api/dashboard/summary", summary="Counts, averages and recent activity for the dashboard")
def summary(farmer: Farmer = Depends(get_current_farmer), db: Session = Depends(get_db)):
    farm_total = db.scalar(select(func.count()).where(Farm.farmer_id == farmer.id))
    image_total = db.scalar(select(func.count()).where(SoilImage.farmer_id == farmer.id))
    linked = db.scalar(select(func.count()).where(SoilImage.farmer_id == farmer.id, SoilImage.soil_test_id.is_not(None)))
    recent_tests = db.scalars(select(SoilTest).where(SoilTest.farmer_id == farmer.id)
                              .order_by(SoilTest.created_at.desc(), SoilTest.id.desc()).limit(5)).all()
    counts = _image_counts(db, [t.id for t in recent_tests])
    recent_images = db.scalars(select(SoilImage).where(SoilImage.farmer_id == farmer.id)
                               .order_by(SoilImage.created_at.desc(), SoilImage.id.desc()).limit(4)).all()
    stats = compute_stats(db, farmer.id)
    return {
        "farmer": {"id": farmer.id, "full_name": farmer.full_name},
        "farm_count": farm_total,
        "soil_test_count": stats.count,
        "image_count": image_total,
        "linked_image_count": linked,
        "averages": stats.model_dump(),
        "recent_tests": [to_out(t, counts.get(t.id, 0)) for t in recent_tests],
        "recent_images": [image_to_out(i) for i in recent_images],
    }
