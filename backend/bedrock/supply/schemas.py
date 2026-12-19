"""Request bodies for BEDROCK SUPPLY endpoints."""
from typing import Literal, Optional

from pydantic import BaseModel, Field


class CategoryIn(BaseModel):
    slug: str = Field(min_length=2, max_length=60, pattern=r"^[a-z0-9-]+$")
    name: str = Field(min_length=2, max_length=80)
    group: str = Field(min_length=2, max_length=60)
    description: str = Field(default="", max_length=500)


class SupplierIn(BaseModel):
    business_name: str = Field(min_length=2, max_length=140)
    kind: str = "other"
    description: str = Field(default="", max_length=2000)
    town: str = Field(min_length=2, max_length=60)
    address: str = Field(default="", max_length=200)
    service_areas: list[str] = Field(default_factory=list)
    contact_email: str = Field(default="", max_length=120)
    contact_phone: str = Field(default="", max_length=40)
    whatsapp: str = Field(default="", max_length=40)
    website: str = Field(default="", max_length=300)
    delivery_services: str = Field(default="", max_length=1000)
    delivery_options: list[str] = Field(default_factory=list)


class SupplierUpdate(BaseModel):
    business_name: Optional[str] = Field(default=None, min_length=2, max_length=140)
    kind: Optional[str] = None
    description: Optional[str] = Field(default=None, max_length=2000)
    town: Optional[str] = None
    address: Optional[str] = Field(default=None, max_length=200)
    service_areas: Optional[list[str]] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    whatsapp: Optional[str] = None
    website: Optional[str] = None
    delivery_services: Optional[str] = Field(default=None, max_length=1000)
    delivery_options: Optional[list[str]] = None


class SupplierVerifyIn(BaseModel):
    status: Literal["unverified", "pending", "verified", "rejected"]
    note: str = Field(default="", max_length=200)
    what_checked: str = Field(default="", max_length=1000)
    evidence: str = Field(default="", max_length=1000)


class ProductIn(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    brand: str = Field(default="", max_length=80)
    category_slug: str
    description: str = Field(default="", max_length=3000)
    image_url: str = Field(default="", max_length=500)
    specs: dict = Field(default_factory=dict)
    unit: str
    package_size: str = Field(default="", max_length=60)
    price: Optional[float] = Field(default=None, ge=0, le=1e9)
    currency: str = "USD"
    availability: str = "unknown"
    last_updated: Optional[str] = None  # ISO date or datetime
    price_status: str = "indicative"
    source: str = Field(default="supplier_submitted", max_length=120)
    source_url: str = Field(default="", max_length=400)
    retrieved_at: Optional[str] = None
    delivery_options: str = Field(default="", max_length=300)
    warranty: str = Field(default="", max_length=200)
    tier: Optional[Literal["economy", "standard", "premium"]] = None
    min_order_qty: Optional[float] = Field(default=None, ge=0, le=1e9)
    quantity_available: Optional[float] = Field(default=None, ge=0)
    lead_time_days: Optional[int] = Field(default=None, ge=0, le=365)


class ProductUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=160)
    brand: Optional[str] = Field(default=None, max_length=80)
    category_slug: Optional[str] = None
    description: Optional[str] = Field(default=None, max_length=3000)
    image_url: Optional[str] = Field(default=None, max_length=500)
    specs: Optional[dict] = None
    unit: Optional[str] = None
    package_size: Optional[str] = Field(default=None, max_length=60)
    price: Optional[float] = Field(default=None, ge=0, le=1e9)
    currency: Optional[str] = None
    availability: Optional[str] = None
    last_updated: Optional[str] = None
    price_status: Optional[str] = None
    source: Optional[str] = Field(default=None, max_length=120)
    source_url: Optional[str] = Field(default=None, max_length=400)
    retrieved_at: Optional[str] = None
    delivery_options: Optional[str] = Field(default=None, max_length=300)
    warranty: Optional[str] = Field(default=None, max_length=200)
    tier: Optional[Literal["economy", "standard", "premium"]] = None
    min_order_qty: Optional[float] = Field(default=None, ge=0, le=1e9)


class InventoryIn(BaseModel):
    quantity_available: Optional[float] = Field(default=None, ge=0)
    status: Literal["in_stock", "low_stock", "out_of_stock", "on_order", "unknown"] = "unknown"
    lead_time_days: Optional[int] = Field(default=None, ge=0, le=365)
    note: str = Field(default="", max_length=200)


class PriceObservationIn(BaseModel):
    price: Optional[float] = Field(default=None, ge=0, le=1e9)
    currency: str = "USD"
    price_status: str = "indicative"
    source: str = Field(default="", max_length=120)
    observed_at: Optional[str] = None
    note: str = Field(default="", max_length=200)


class ExchangeRateIn(BaseModel):
    base_currency: Literal["USD", "ZWG"]
    quote_currency: Literal["USD", "ZWG"]
    rate: float = Field(gt=0)
    source: str = Field(default="", max_length=120)
    fetched_at: Optional[str] = None


class CsvImportIn(BaseModel):
    csv_text: str = Field(min_length=10)
    source_name: str = Field(default="supplier CSV", max_length=120)
    source_url: str = Field(default="", max_length=400)
    retrieved_at: Optional[str] = None
    default_price_status: str = "indicative"


class DataSourceIn(BaseModel):
    supplier_id: Optional[int] = None
    kind: Literal["supplier_api", "external_feed", "spreadsheet_import", "manual_verified", "supplier_submitted"]
    name: str = Field(min_length=2, max_length=120)
    url: str = Field(default="", max_length=400)
    terms_note: str = Field(default="", max_length=300)


class ProjectMaterialIn(BaseModel):
    name: str = Field(min_length=1, max_length=140)
    requirement_key: str = Field(default="", max_length=40)
    category_slug: str = Field(default="", max_length=60)
    quantity: float = Field(gt=0, le=1e9)
    unit: str
    waste_pct: float = Field(default=0, ge=0, le=50)
    product_id: Optional[int] = None
    unit_price: Optional[float] = Field(default=None, ge=0, le=1e9)
    currency: str = "USD"
    notes: str = Field(default="", max_length=300)


class ProjectMaterialUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=140)
    quantity: Optional[float] = Field(default=None, gt=0, le=1e9)
    unit: Optional[str] = None
    waste_pct: Optional[float] = Field(default=None, ge=0, le=50)
    product_id: Optional[int] = None
    unit_price: Optional[float] = Field(default=None, ge=0, le=1e9)
    currency: Optional[str] = None
    notes: Optional[str] = Field(default=None, max_length=300)
    status: Optional[Literal["required", "selected", "purchased", "delivered"]] = None
    delivery_status: Optional[Literal["not_ordered", "ordered", "in_transit", "delivered", "delayed"]] = None


class BuildingModelIn(BaseModel):
    """Structured building model from BEDROCK ARCHITECT, or plain assumptions."""
    project_id: Optional[int] = None
    town: str = "Harare"
    bedrooms: int = Field(default=3, ge=1, le=12)
    bathrooms: int = Field(default=2, ge=1, le=10)
    floor_area_m2: float = Field(default=0, ge=0, le=5000)
    footprint_area_m2: float = Field(default=0, ge=0, le=5000)
    wall_area_m2: float = Field(default=0, ge=0, le=20000)
    wall_height_m: float = Field(default=2.8, gt=0, le=6)
    roof_type: Literal["flat", "mono", "gable", "hip"] = "gable"
    roof_material: Literal["metal_sheets", "concrete_tiles", "clay_tiles"] = "metal_sheets"
    window_count: Optional[int] = Field(default=None, ge=0, le=200)
    door_count: Optional[int] = Field(default=None, ge=0, le=200)
    tile_floor_share: float = Field(default=0.8, gt=0, le=1)
    quality: Literal["basic", "standard", "premium"] = "standard"
    solar: bool = False
    walls: Literal["bricks", "blocks"] = "bricks"
    waste_pct: Optional[float] = Field(default=None, ge=0, le=30)
    add_to_project: bool = False


class AskIn(BaseModel):
    question: str = Field(min_length=3, max_length=1000)
    town: Optional[str] = None
    max_price: Optional[float] = Field(default=None, gt=0)
    project_id: Optional[int] = None


class QuotationItemIn(BaseModel):
    product_id: int
    quantity: float = Field(gt=0, le=1e9)
    note: str = Field(default="", max_length=200)


class QuotationRequestIn(BaseModel):
    title: str = Field(min_length=2, max_length=140)
    project_id: Optional[int] = None
    delivery_town: str
    delivery_location: str = Field(default="", max_length=200)
    notes: str = Field(default="", max_length=2000)
    needed_by: str = Field(default="", max_length=40)
    items: list[QuotationItemIn] = Field(min_length=1, max_length=100)


class QuotationResponseIn(BaseModel):
    total_amount: float = Field(gt=0, le=1e10)
    currency: Literal["USD", "ZWG"] = "USD"
    delivery_cost: Optional[float] = Field(default=None, ge=0, le=1e9)
    lead_time_days: Optional[int] = Field(default=None, ge=0, le=365)
    valid_until: str = Field(default="", max_length=40)
    notes: str = Field(default="", max_length=2000)


class SupplierEnquiryIn(BaseModel):
    supplier_id: Optional[int] = None
    product_id: Optional[int] = None
    name: str = Field(default="", max_length=100)
    email: str = Field(default="", max_length=120)
    phone: str = Field(default="", max_length=40)
    quantity: str = Field(default="", max_length=60)
    message: str = Field(min_length=5, max_length=2000)


class SupplierReplyIn(BaseModel):
    reply: str = Field(min_length=2, max_length=2000)


class SupplierReviewIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str = Field(default="", max_length=1000)
