"""Request/response models with validation rules."""
import re
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")
PHONE_RE = re.compile(r"^\+?[0-9 ()-]{7,20}$")


def _clean_optional(v):
    if v is None:
        return None
    v = str(v).strip()
    return v or None


# ---------- Farmers / auth ----------
class FarmerRegister(BaseModel):
    model_config = ConfigDict(extra="forbid")
    full_name: str = Field(min_length=2, max_length=120, examples=["Asha Patil"])
    email: str = Field(max_length=254, examples=["asha@example.com"])
    password: str = Field(min_length=8, max_length=128, examples=["Soil2026!"])
    phone: str | None = Field(default=None, max_length=20, examples=["+91 98765 43210"])
    location: str | None = Field(default=None, max_length=120, examples=["Nashik, Maharashtra"])

    @field_validator("full_name")
    @classmethod
    def _name(cls, v: str) -> str:
        v = " ".join(v.split())
        if len(v) < 2:
            raise ValueError("Name must have at least 2 characters")
        return v

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        v = v.strip().lower()
        if not EMAIL_RE.match(v):
            raise ValueError("Enter a valid email address")
        return v

    @field_validator("password")
    @classmethod
    def _password(cls, v: str) -> str:
        if not re.search(r"[A-Za-z]", v) or not re.search(r"\d", v):
            raise ValueError("Password must contain at least one letter and one number")
        return v

    @field_validator("phone")
    @classmethod
    def _phone(cls, v):
        v = _clean_optional(v)
        if v is not None and not PHONE_RE.match(v):
            raise ValueError("Phone may contain only digits, spaces, +, - and brackets (7-20 characters)")
        return v

    @field_validator("location")
    @classmethod
    def _loc(cls, v):
        return _clean_optional(v)


class FarmerLogin(BaseModel):
    email: str = Field(max_length=254, examples=["asha@example.com"])
    password: str = Field(min_length=1, max_length=128, examples=["Soil2026!"])

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        return v.strip().lower()


class FarmerUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    full_name: str = Field(min_length=2, max_length=120)
    phone: str | None = Field(default=None, max_length=20)
    location: str | None = Field(default=None, max_length=120)

    @field_validator("full_name")
    @classmethod
    def _name(cls, v: str) -> str:
        return FarmerRegister._name(v)

    @field_validator("phone")
    @classmethod
    def _phone(cls, v):
        return FarmerRegister._phone(v)

    @field_validator("location")
    @classmethod
    def _loc(cls, v):
        return _clean_optional(v)


class FarmerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    full_name: str
    email: str
    phone: str | None
    location: str | None
    created_at: datetime


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_seconds: int
    farmer: FarmerOut


# ---------- Farms ----------
IRRIGATION_SOURCES = ["rainfed", "canal", "borewell", "well", "drip", "sprinkler", "tank", "other"]


class FarmIn(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    name: str = Field(min_length=1, max_length=80, examples=["North field"])
    village: str | None = Field(default=None, max_length=120, examples=["Ozar"])
    district: str | None = Field(default=None, max_length=120, examples=["Nashik"])
    state: str | None = Field(default=None, max_length=120, examples=["Maharashtra"])
    area_acres: float | None = Field(default=None, gt=0, le=100000, description="Area in acres")
    soil_type: str | None = Field(default=None, max_length=60,
                                  description="As reported by the farmer, e.g. black, red, alluvial")
    irrigation_source: str | None = Field(default=None, max_length=40,
                                          description=f"One of: {', '.join(IRRIGATION_SOURCES)}")
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("name")
    @classmethod
    def _name(cls, v: str) -> str:
        v = " ".join(v.split())
        if not v:
            raise ValueError("Farm name cannot be blank")
        return v

    @field_validator("village", "district", "state", "soil_type", "notes")
    @classmethod
    def _opt(cls, v):
        return _clean_optional(v)

    @field_validator("irrigation_source")
    @classmethod
    def _irrigation(cls, v):
        v = _clean_optional(v)
        if v is None:
            return None
        v = v.lower()
        if v not in IRRIGATION_SOURCES:
            raise ValueError(f"Must be one of: {', '.join(IRRIGATION_SOURCES)}")
        return v

    @field_validator("area_acres")
    @classmethod
    def _area(cls, v):
        return None if v is None else round(v, 2)


class FarmOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    farmer_id: int
    name: str
    village: str | None
    district: str | None
    state: str | None
    area_acres: float | None
    soil_type: str | None
    irrigation_source: str | None
    notes: str | None
    created_at: datetime
    updated_at: datetime
    soil_test_count: int = 0
    image_count: int = 0
    latest_sample_date: date | None = None


class FarmPage(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[FarmOut]


class FarmDetail(BaseModel):
    farm: FarmOut
    statistics: "SoilTestStats"
    recent_tests: list["SoilTestOut"]


# ---------- Soil tests ----------
class SoilTestIn(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    farm_id: int | None = Field(default=None, ge=1, description="Id of one of your farms, or null")
    sample_label: str = Field(min_length=1, max_length=80, examples=["Plot A - north corner"])
    field_location: str | None = Field(default=None, max_length=120, examples=["Survey no. 42, Nashik"])
    sample_date: date | None = Field(default=None, description="Defaults to today. Cannot be in the future.")
    nitrogen: float = Field(ge=0, le=2000, description="Available nitrogen (N), kg/ha", examples=[310])
    phosphorus: float = Field(ge=0, le=500, description="Available phosphorus (P), kg/ha", examples=[18.5])
    potassium: float = Field(ge=0, le=3000, description="Available potassium (K), kg/ha", examples=[240])
    ph: float = Field(ge=0, le=14, description="Soil pH (0-14)", examples=[6.8])
    organic_matter: float = Field(ge=0, le=100, description="Organic matter, % by weight", examples=[2.1])
    moisture: float = Field(ge=0, le=100, description="Moisture content, %", examples=[22])
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("sample_label")
    @classmethod
    def _label(cls, v: str) -> str:
        v = " ".join(v.split())
        if not v:
            raise ValueError("Sample label cannot be blank")
        return v

    @field_validator("field_location", "notes")
    @classmethod
    def _opt(cls, v):
        return _clean_optional(v)

    @field_validator("sample_date")
    @classmethod
    def _date(cls, v):
        if v is None:
            return v
        if v > date.today():
            raise ValueError("Sample date cannot be in the future")
        if v.year < 1990:
            raise ValueError("Sample date must be 1990 or later")
        return v

    @field_validator("nitrogen", "phosphorus", "potassium", "ph", "organic_matter", "moisture")
    @classmethod
    def _round(cls, v: float) -> float:
        return round(v, 2)


class SoilTestOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    farmer_id: int
    farm_id: int | None = None
    farm_name: str | None = None
    sample_label: str
    field_location: str | None
    sample_date: date
    nitrogen: float
    phosphorus: float
    potassium: float
    ph: float
    organic_matter: float
    moisture: float
    notes: str | None
    created_at: datetime
    updated_at: datetime
    image_count: int = 0


class SoilTestPage(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[SoilTestOut]


class StatBlock(BaseModel):
    average: float | None
    minimum: float | None
    maximum: float | None


class SoilTestStats(BaseModel):
    count: int
    nitrogen: StatBlock
    phosphorus: StatBlock
    potassium: StatBlock
    ph: StatBlock
    organic_matter: StatBlock
    moisture: StatBlock


# ---------- Images ----------
class SoilImageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    farmer_id: int
    soil_test_id: int | None
    original_filename: str
    image_format: str
    file_size_bytes: int
    sha256: str
    width: int
    height: int
    processed_width: int
    processed_height: int
    preprocessing: dict
    quality: dict
    color_features: dict
    created_at: datetime
    urls: dict[str, str] = {}


class ImageLinkIn(BaseModel):
    soil_test_id: int | None = Field(description="Soil test to link to, or null to unlink")


class ValidationReport(BaseModel):
    valid: bool
    filename: str
    detected_format: str
    file_size_bytes: int
    width: int
    height: int
    checks: list[str]
