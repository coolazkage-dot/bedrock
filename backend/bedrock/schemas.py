"""Request bodies, grouped by feature. Pydantic validates them before any route runs."""
from typing import Literal, Optional

from pydantic import BaseModel, EmailStr, Field


# ---- accounts
class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


class Login(BaseModel):
    """Sign in with an email OR a username ("identifier"); "email" still works for older callers."""
    password: str = Field(min_length=1, max_length=128)
    email: Optional[str] = None
    identifier: Optional[str] = None
    remember: bool = False


class Registration(Credentials):
    role: str = "homeowner"
    workspace: Literal["customer", "professional"] = "customer"
    category: Optional[str] = None
    # Fields for the full sign-up form. When account_types is sent, the account
    # service (bedrock/accounts/service.py: register_full) handles the request.
    account_types: Optional[list] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    username: Optional[str] = None
    phone: Optional[str] = None
    country: Optional[str] = None
    province: Optional[str] = None
    city: Optional[str] = None
    confirm_password: Optional[str] = None
    accept_terms: Optional[bool] = None


class WorkspaceSwitch(BaseModel):
    workspace: Literal["customer", "professional"]


# ---- projects and estimates
class ProjectIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    town: str


class EstimateIn(BaseModel):
    floor_area_m2: float = Field(gt=0, le=5000)
    quality: Literal["basic", "standard", "premium"] = "standard"
    town: str = "Harare"
    pool: bool = False
    solar: bool = False


# ---- property listings
class ListingIn(BaseModel):
    title: str = Field(min_length=3, max_length=140)
    kind: Literal["land", "house"]
    town: str
    address: str = Field(default="", max_length=200)
    lat: float
    lng: float
    price_usd: Optional[float] = Field(default=None, gt=0, le=1e8)
    price: Optional[float] = Field(default=None, gt=0, le=1e8)
    currency: Literal["USD", "ZWG"] = "USD"
    size_m2: float = Field(gt=0, le=1e7)
    bedrooms: Optional[int] = Field(default=None, ge=0, le=30)
    description: str = Field(default="", max_length=2000)
    contact: str = Field(min_length=3, max_length=120)
    # Land Intelligence fields (optional: older callers still work)
    category: Optional[Literal["residential", "commercial", "agricultural", "industrial", "mixed-use"]] = None
    province: Optional[str] = Field(default=None, max_length=60)
    neighbourhood: Optional[str] = Field(default=None, max_length=80)
    road_access: Optional[Literal["tarred", "gravel", "dirt", "track", "unknown"]] = None
    road_notes: Optional[str] = Field(default=None, max_length=300)
    water: Optional[Literal["available", "not_available", "nearby", "unknown", "not_applicable"]] = None
    water_notes: Optional[str] = Field(default=None, max_length=300)
    electricity: Optional[Literal["available", "not_available", "nearby", "unknown", "not_applicable"]] = None
    electricity_notes: Optional[str] = Field(default=None, max_length=300)
    sewer: Optional[Literal["available", "not_available", "nearby", "unknown", "not_applicable"]] = None
    drainage_notes: Optional[str] = Field(default=None, max_length=300)
    environmental_notes: Optional[str] = Field(default=None, max_length=1000)
    zoning: Optional[str] = Field(default=None, max_length=120)
    zoning_source: Optional[str] = Field(default=None, max_length=200)
    seller_name: Optional[str] = Field(default=None, max_length=120)
    seller_type: Optional[Literal["owner", "agent", "developer", "other"]] = None
    nearby_infrastructure: Optional[list] = None
    photos: Optional[list] = None


class DocumentIn(BaseModel):
    title: str = Field(min_length=2, max_length=140)
    kind: Literal["title_deed", "survey_diagram", "zoning_certificate", "rates_clearance", "agent_mandate", "other"] = "other"
    url: str = Field(default="", max_length=500)
    note: str = Field(default="", max_length=300)


class LandStatusIn(BaseModel):
    status: str
    what_checked: str = Field(default="", max_length=2000)
    scope: str = Field(default="", max_length=1000)
    evidence: str = Field(default="", max_length=2000)
    note: str = Field(default="", max_length=300)


# ---- quotations
class EnquiryIn(BaseModel):
    category: str
    kind: Literal["quotation", "information"] = "quotation"
    message: str = Field(min_length=5, max_length=1000)
    to_user_id: Optional[int] = None


class QuoteIn(BaseModel):
    amount_usd: float = Field(gt=0, le=1e8)
    note: str = Field(default="", max_length=1000)


# ---- administration
class VerificationIn(BaseModel):
    status: str
