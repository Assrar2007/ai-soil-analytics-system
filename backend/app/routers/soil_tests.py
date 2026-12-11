"""Soil test data API: NPK, pH, organic matter, moisture."""
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_farmer
from ..models import Farm, Farmer, SoilImage, SoilTest
from ..schemas import SoilImageOut, SoilTestIn, SoilTestOut, SoilTestPage, SoilTestStats, StatBlock
from ..services.advisory import interpret
from .images import image_to_out

router = APIRouter(prefix="/api/soil-tests", tags=["Soil test data"])
MEASURES = ("nitrogen", "phosphorus", "potassium", "ph", "organic_matter", "moisture")


def _image_counts(db: Session, ids: list[int]) -> dict[int, int]:
    if not ids:
        return {}
    rows = db.execute(select(SoilImage.soil_test_id, func.count()).where(SoilImage.soil_test_id.in_(ids))
                      .group_by(SoilImage.soil_test_id)).all()
    return {tid: n for tid, n in rows}


def to_out(test: SoilTest, count: int = 0) -> SoilTestOut:
    out = SoilTestOut.model_validate(test)
    out.image_count = count
    out.farm_name = test.farm.name if test.farm is not None else None
    return out


def _owned_farm_id(db: Session, farmer: Farmer, farm_id: int | None) -> int | None:
    """Validate that a farm id belongs to this farmer. None means 'not linked'."""
    if farm_id is None:
        return None
    farm = db.get(Farm, farm_id)
    if farm is None or farm.farmer_id != farmer.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND,
                            f"Farm #{farm_id} was not found, so the soil test cannot be linked to it.")
    return farm_id


def get_owned_test(db: Session, farmer: Farmer, test_id: int) -> SoilTest:
    test = db.get(SoilTest, test_id)
    if test is None or test.farmer_id != farmer.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Soil test #{test_id} was not found.")
    return test


@router.post("", response_model=SoilTestOut, status_code=status.HTTP_201_CREATED, summary="Submit a soil test")
def create_test(body: SoilTestIn, farmer: Farmer = Depends(get_current_farmer), db: Session = Depends(get_db)):
    data = body.model_dump()
    data["sample_date"] = data["sample_date"] or date.today()
    data["farm_id"] = _owned_farm_id(db, farmer, data.get("farm_id"))
    test = SoilTest(farmer_id=farmer.id, **data)
    db.add(test)
    db.commit()
    db.refresh(test)
    return to_out(test)


@router.get("", response_model=SoilTestPage, summary="Soil test history (paginated, searchable)")
def list_tests(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    search: str | None = Query(None, max_length=80, description="Matches sample label or location"),
    farm_id: int | None = Query(None, ge=1, description="Only tests recorded for this farm"),
    sort: Literal["newest", "oldest", "sample_date_desc", "sample_date_asc"] = "newest",
    farmer: Farmer = Depends(get_current_farmer), db: Session = Depends(get_db),
):
    query = select(SoilTest).where(SoilTest.farmer_id == farmer.id)
    if farm_id is not None:
        query = query.where(SoilTest.farm_id == farm_id)
    if search and search.strip():
        # Escape LIKE wildcards so user input is matched literally.
        escaped = search.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        term = f"%{escaped}%"
        query = query.where(or_(SoilTest.sample_label.ilike(term, escape="\\"),
                                SoilTest.field_location.ilike(term, escape="\\")))
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    order = {
        "newest": (SoilTest.created_at.desc(), SoilTest.id.desc()),
        "oldest": (SoilTest.created_at.asc(), SoilTest.id.asc()),
        "sample_date_desc": (SoilTest.sample_date.desc(), SoilTest.id.desc()),
        "sample_date_asc": (SoilTest.sample_date.asc(), SoilTest.id.asc()),
    }[sort]
    tests = db.scalars(query.order_by(*order).limit(limit).offset(offset)).all()
    counts = _image_counts(db, [t.id for t in tests])
    return SoilTestPage(total=total, limit=limit, offset=offset, items=[to_out(t, counts.get(t.id, 0)) for t in tests])


def compute_stats(db: Session, farmer_id: int, farm_id: int | None = None) -> SoilTestStats:
    cols = []
    for m in MEASURES:
        c = getattr(SoilTest, m)
        cols += [func.avg(c), func.min(c), func.max(c)]
    stmt = select(func.count(SoilTest.id), *cols).where(SoilTest.farmer_id == farmer_id)
    if farm_id is not None:
        stmt = stmt.where(SoilTest.farm_id == farm_id)
    row = db.execute(stmt).one()
    blocks = {}
    for i, m in enumerate(MEASURES):
        avg, mn, mx = row[1 + i * 3: 4 + i * 3]
        blocks[m] = StatBlock(average=round(float(avg), 2) if avg is not None else None,
                              minimum=float(mn) if mn is not None else None,
                              maximum=float(mx) if mx is not None else None)
    return SoilTestStats(count=row[0], **blocks)


@router.get("/stats", response_model=SoilTestStats, summary="Averages, minimum and maximum of all soil tests")
def stats(farmer: Farmer = Depends(get_current_farmer), db: Session = Depends(get_db)):
    return compute_stats(db, farmer.id)


@router.get("/{test_id}", response_model=SoilTestOut, summary="Get one soil test")
def get_test(test_id: int, farmer: Farmer = Depends(get_current_farmer), db: Session = Depends(get_db)):
    test = get_owned_test(db, farmer, test_id)
    return to_out(test, _image_counts(db, [test.id]).get(test.id, 0))


@router.put("/{test_id}", response_model=SoilTestOut, summary="Update a soil test")
def update_test(test_id: int, body: SoilTestIn, farmer: Farmer = Depends(get_current_farmer), db: Session = Depends(get_db)):
    test = get_owned_test(db, farmer, test_id)
    data = body.model_dump()
    data["sample_date"] = data["sample_date"] or test.sample_date
    data["farm_id"] = _owned_farm_id(db, farmer, data.get("farm_id"))
    for key, value in data.items():
        setattr(test, key, value)
    db.commit()
    db.refresh(test)
    return to_out(test, _image_counts(db, [test.id]).get(test.id, 0))


@router.delete("/{test_id}", status_code=status.HTTP_204_NO_CONTENT,
               summary="Delete a soil test (linked images are kept but unlinked)")
def delete_test(test_id: int, farmer: Farmer = Depends(get_current_farmer), db: Session = Depends(get_db)):
    test = get_owned_test(db, farmer, test_id)
    db.delete(test)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{test_id}/interpretation", summary="Rule-based interpretation (demo, not a trained model)")
def interpretation(test_id: int, farmer: Farmer = Depends(get_current_farmer), db: Session = Depends(get_db)):
    return interpret(get_owned_test(db, farmer, test_id))


@router.get("/{test_id}/images", response_model=list[SoilImageOut], summary="Images linked to a soil test")
def test_images(test_id: int, farmer: Farmer = Depends(get_current_farmer), db: Session = Depends(get_db)):
    get_owned_test(db, farmer, test_id)
    images = db.scalars(select(SoilImage).where(SoilImage.soil_test_id == test_id).order_by(SoilImage.id.desc())).all()
    return [image_to_out(i) for i in images]
