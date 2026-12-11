"""Farm management: add, view, update and delete the fields a farmer works."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_farmer
from ..models import Farm, Farmer, SoilImage, SoilTest
from ..schemas import FarmDetail, FarmIn, FarmOut, FarmPage, SoilTestOut

router = APIRouter(prefix="/api/farms", tags=["Farm management"])


def _counts(db: Session, farm_ids: list[int]) -> dict[int, dict]:
    """Soil test count, image count and newest sample date for each farm."""
    if not farm_ids:
        return {}
    rows = db.execute(
        select(SoilTest.farm_id, func.count(SoilTest.id), func.max(SoilTest.sample_date))
        .where(SoilTest.farm_id.in_(farm_ids)).group_by(SoilTest.farm_id)
    ).all()
    out = {fid: {"soil_test_count": n, "image_count": 0, "latest_sample_date": latest}
           for fid, n, latest in rows}
    img_rows = db.execute(
        select(SoilTest.farm_id, func.count(SoilImage.id))
        .join(SoilImage, SoilImage.soil_test_id == SoilTest.id)
        .where(SoilTest.farm_id.in_(farm_ids)).group_by(SoilTest.farm_id)
    ).all()
    for fid, n in img_rows:
        out.setdefault(fid, {"soil_test_count": 0, "image_count": 0, "latest_sample_date": None})
        out[fid]["image_count"] = n
    return out


def to_out(farm: Farm, stats: dict | None = None) -> FarmOut:
    out = FarmOut.model_validate(farm)
    if stats:
        out.soil_test_count = stats.get("soil_test_count", 0)
        out.image_count = stats.get("image_count", 0)
        out.latest_sample_date = stats.get("latest_sample_date")
    return out


def get_owned_farm(db: Session, farmer: Farmer, farm_id: int) -> Farm:
    farm = db.get(Farm, farm_id)
    if farm is None or farm.farmer_id != farmer.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Farm #{farm_id} was not found.")
    return farm


@router.post("", response_model=FarmOut, status_code=status.HTTP_201_CREATED, summary="Add a farm")
def create_farm(body: FarmIn, farmer: Farmer = Depends(get_current_farmer), db: Session = Depends(get_db)):
    farm = Farm(farmer_id=farmer.id, **body.model_dump())
    db.add(farm)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, f"You already have a farm named “{body.name}”.")
    db.refresh(farm)
    return to_out(farm)


@router.get("", response_model=FarmPage, summary="List your farms")
def list_farms(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    search: str | None = Query(None, max_length=80, description="Matches name, village or district"),
    sort: Literal["name", "newest", "oldest"] = "name",
    farmer: Farmer = Depends(get_current_farmer), db: Session = Depends(get_db),
):
    query = select(Farm).where(Farm.farmer_id == farmer.id)
    if search and search.strip():
        escaped = search.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        term = f"%{escaped}%"
        query = query.where(or_(Farm.name.ilike(term, escape="\\"),
                                Farm.village.ilike(term, escape="\\"),
                                Farm.district.ilike(term, escape="\\")))
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    order = {"name": (Farm.name.asc(),), "newest": (Farm.created_at.desc(), Farm.id.desc()),
             "oldest": (Farm.created_at.asc(), Farm.id.asc())}[sort]
    farms = db.scalars(query.order_by(*order).limit(limit).offset(offset)).all()
    stats = _counts(db, [f.id for f in farms])
    return FarmPage(total=total, limit=limit, offset=offset,
                    items=[to_out(f, stats.get(f.id)) for f in farms])


@router.get("/{farm_id}", response_model=FarmDetail, summary="Farm details, with soil statistics")
def get_farm(farm_id: int, farmer: Farmer = Depends(get_current_farmer), db: Session = Depends(get_db)):
    from .soil_tests import compute_stats, to_out as test_to_out

    farm = get_owned_farm(db, farmer, farm_id)
    stats = _counts(db, [farm.id]).get(farm.id)
    recent = db.scalars(
        select(SoilTest).where(SoilTest.farm_id == farm.id)
        .order_by(SoilTest.sample_date.desc(), SoilTest.id.desc()).limit(5)
    ).all()
    image_counts = db.execute(
        select(SoilImage.soil_test_id, func.count())
        .where(SoilImage.soil_test_id.in_([t.id for t in recent] or [0]))
        .group_by(SoilImage.soil_test_id)
    ).all()
    counts = {tid: n for tid, n in image_counts}
    return FarmDetail(
        farm=to_out(farm, stats),
        statistics=compute_stats(db, farmer.id, farm_id=farm.id),
        recent_tests=[test_to_out(t, counts.get(t.id, 0)) for t in recent],
    )


@router.put("/{farm_id}", response_model=FarmOut, summary="Update a farm")
def update_farm(farm_id: int, body: FarmIn, farmer: Farmer = Depends(get_current_farmer),
                db: Session = Depends(get_db)):
    farm = get_owned_farm(db, farmer, farm_id)
    for key, value in body.model_dump().items():
        setattr(farm, key, value)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, f"You already have a farm named “{body.name}”.")
    db.refresh(farm)
    return to_out(farm, _counts(db, [farm.id]).get(farm.id))


@router.delete("/{farm_id}", status_code=status.HTTP_204_NO_CONTENT,
               summary="Delete a farm (its soil tests are kept but unlinked)")
def delete_farm(farm_id: int, farmer: Farmer = Depends(get_current_farmer), db: Session = Depends(get_db)):
    farm = get_owned_farm(db, farmer, farm_id)
    db.delete(farm)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{farm_id}/soil-tests", response_model=list[SoilTestOut],
            summary="Soil test history for one farm")
def farm_soil_tests(farm_id: int, limit: int = Query(100, ge=1, le=200),
                    farmer: Farmer = Depends(get_current_farmer), db: Session = Depends(get_db)):
    from .soil_tests import _image_counts, to_out as test_to_out

    get_owned_farm(db, farmer, farm_id)
    tests = db.scalars(
        select(SoilTest).where(SoilTest.farm_id == farm_id)
        .order_by(SoilTest.sample_date.desc(), SoilTest.id.desc()).limit(limit)
    ).all()
    counts = _image_counts(db, [t.id for t in tests])
    return [test_to_out(t, counts.get(t.id, 0)) for t in tests]
