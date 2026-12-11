"""ORM models. database/schema.sql contains the equivalent hand-written SQL."""
from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint, Date, DateTime, ForeignKey, Integer, Numeric, String, Text,
    UniqueConstraint, func, Index,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class Farmer(Base):
    __tablename__ = "farmers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(254), nullable=False, unique=True)
    phone: Mapped[str | None] = mapped_column(String(20))
    location: Mapped[str | None] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    farms: Mapped[list["Farm"]] = relationship(back_populates="farmer", cascade="all, delete-orphan", passive_deletes=True)
    soil_tests: Mapped[list["SoilTest"]] = relationship(back_populates="farmer", cascade="all, delete-orphan", passive_deletes=True)
    soil_images: Mapped[list["SoilImage"]] = relationship(back_populates="farmer", cascade="all, delete-orphan", passive_deletes=True)


class Farm(Base):
    """A field or plot belonging to a farmer. Soil tests and images are recorded against it."""
    __tablename__ = "farms"
    __table_args__ = (
        UniqueConstraint("farmer_id", "name", name="uq_farms_farmer_name"),
        CheckConstraint("area_acres IS NULL OR (area_acres > 0 AND area_acres <= 100000)", name="ck_farms_area"),
        Index("ix_farms_farmer_created", "farmer_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    village: Mapped[str | None] = mapped_column(String(120))
    district: Mapped[str | None] = mapped_column(String(120))
    state: Mapped[str | None] = mapped_column(String(120))
    area_acres: Mapped[float | None] = mapped_column(Numeric(10, 2))
    soil_type: Mapped[str | None] = mapped_column(String(60))          # as reported by the farmer
    irrigation_source: Mapped[str | None] = mapped_column(String(40))  # rainfed, canal, borewell, drip, ...
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    farmer: Mapped[Farmer] = relationship(back_populates="farms")
    soil_tests: Mapped[list["SoilTest"]] = relationship(back_populates="farm", passive_deletes=True)


class SoilTest(Base):
    __tablename__ = "soil_tests"
    __table_args__ = (
        CheckConstraint("nitrogen >= 0 AND nitrogen <= 2000", name="ck_soil_tests_nitrogen"),
        CheckConstraint("phosphorus >= 0 AND phosphorus <= 500", name="ck_soil_tests_phosphorus"),
        CheckConstraint("potassium >= 0 AND potassium <= 3000", name="ck_soil_tests_potassium"),
        CheckConstraint("ph >= 0 AND ph <= 14", name="ck_soil_tests_ph"),
        CheckConstraint("organic_matter >= 0 AND organic_matter <= 100", name="ck_soil_tests_organic_matter"),
        CheckConstraint("moisture >= 0 AND moisture <= 100", name="ck_soil_tests_moisture"),
        Index("ix_soil_tests_farmer_created", "farmer_id", "created_at"),
        Index("ix_soil_tests_farm", "farm_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id", ondelete="CASCADE"), nullable=False)
    farm_id: Mapped[int | None] = mapped_column(ForeignKey("farms.id", ondelete="SET NULL"))
    sample_label: Mapped[str] = mapped_column(String(80), nullable=False)
    field_location: Mapped[str | None] = mapped_column(String(120))
    sample_date: Mapped[date] = mapped_column(Date, nullable=False)
    nitrogen: Mapped[float] = mapped_column(Numeric(7, 2), nullable=False)        # kg/ha (available N)
    phosphorus: Mapped[float] = mapped_column(Numeric(7, 2), nullable=False)      # kg/ha (available P)
    potassium: Mapped[float] = mapped_column(Numeric(7, 2), nullable=False)       # kg/ha (available K)
    ph: Mapped[float] = mapped_column(Numeric(4, 2), nullable=False)
    organic_matter: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)  # percent
    moisture: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)        # percent
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    farmer: Mapped[Farmer] = relationship(back_populates="soil_tests")
    farm: Mapped["Farm | None"] = relationship(back_populates="soil_tests")
    images: Mapped[list["SoilImage"]] = relationship(back_populates="soil_test", passive_deletes=True)


class SoilImage(Base):
    __tablename__ = "soil_images"
    __table_args__ = (
        UniqueConstraint("farmer_id", "sha256", name="uq_soil_images_farmer_sha256"),
        CheckConstraint("file_size_bytes > 0", name="ck_soil_images_size"),
        Index("ix_soil_images_farmer_created", "farmer_id", "created_at"),
        Index("ix_soil_images_soil_test", "soil_test_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id", ondelete="CASCADE"), nullable=False)
    soil_test_id: Mapped[int | None] = mapped_column(ForeignKey("soil_tests.id", ondelete="SET NULL"))
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    processed_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    segmented_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    comparison_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    image_format: Mapped[str] = mapped_column(String(10), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    width: Mapped[int] = mapped_column(Integer, nullable=False)
    height: Mapped[int] = mapped_column(Integer, nullable=False)
    processed_width: Mapped[int] = mapped_column(Integer, nullable=False)
    processed_height: Mapped[int] = mapped_column(Integer, nullable=False)
    preprocessing: Mapped[dict] = mapped_column(JSONB, nullable=False)
    quality: Mapped[dict] = mapped_column(JSONB, nullable=False)
    color_features: Mapped[dict] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    farmer: Mapped[Farmer] = relationship(back_populates="soil_images")
    soil_test: Mapped[SoilTest | None] = relationship(back_populates="images")
