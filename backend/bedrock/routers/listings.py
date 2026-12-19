"""Land and houses for sale. New listings stay hidden until an administrator verifies them.

Land Intelligence additions live in bedrock.land. This router keeps the old endpoints
and field names working while adding filters and detail lookups.
"""
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..land import service as land_service
from ..land.constants import LAND_CATEGORIES
from ..land.models import LandDetail
from ..models import Listing, User
from ..schemas import LandStatusIn, ListingIn
from ..security import optional_user, require_role
from ..towns import TOWN_FACTORS

router = APIRouter(prefix="/listings", tags=["listings"])

# Rough rectangle around Zimbabwe (south, north, west, east): a sanity check only, NOT a border.
ZW_BOX = (-22.5, -15.6, 25.2, 33.1)


def listing_out(listing, db: Optional[Session] = None):
    """Old callers get the same keys plus the Land Intelligence fields."""
    if db is None:
        # Minimal fallback for callers without a database session.
        return {
            "id": listing.id, "title": listing.title, "kind": listing.kind, "town": listing.town,
            "address": listing.address, "lat": listing.lat, "lng": listing.lng,
            "price_usd": listing.price_usd, "price": listing.price_usd,
            "currency": getattr(listing, "currency", "USD") or "USD",
            "size_m2": listing.size_m2, "bedrooms": listing.bedrooms,
            "description": listing.description, "contact": listing.contact,
            "verified": listing.verified, "is_demo": listing.is_demo,
            "status": land_service.effective_status(listing),
            "verification_status": land_service.effective_status(listing),
            "category": getattr(listing, "category", "residential") or "residential",
            "province": getattr(listing, "province", ""), "neighbourhood": getattr(listing, "neighbourhood", ""),
            "verified_scope": getattr(listing, "verified_scope", ""),
        }
    return land_service.listing_out(db, listing)


def inside_zimbabwe(lat, lng):
    south, north, west, east = ZW_BOX
    return south <= lat <= north and west <= lng <= east


@router.post("", status_code=201)
def create_listing(body: ListingIn, user: User = Depends(require_role("agent", "administrator")),
                   db: Session = Depends(get_db)):
    listing = land_service.create_listing(db, user, body)
    return land_service.listing_out(db, listing, include_detail=True)


@router.get("")
def search_listings(kind: Optional[Literal["land", "house"]] = None,
                    town: Optional[str] = None,
                    province: Optional[str] = None,
                    neighbourhood: Optional[str] = None,
                    category: Optional[str] = None,
                    road_access: Optional[str] = None,
                    water: Optional[str] = None,
                    electricity: Optional[str] = None,
                    max_price: Optional[float] = None,
                    min_price: Optional[float] = None,
                    min_size: Optional[float] = None,
                    max_size: Optional[float] = None,
                    min_bedrooms: Optional[int] = None,
                    verified_only: bool = False,
                    south: Optional[float] = None, north: Optional[float] = None,
                    west: Optional[float] = None, east: Optional[float] = None,
                    limit: int = Query(100, ge=1, le=200),
                    db: Session = Depends(get_db)):
    # Public search shows verified listings plus clearly labelled demo records.
    query = select(Listing).where((Listing.verified == True) | (Listing.is_demo == True))  # noqa: E712
    if verified_only:
        query = query.where(Listing.verified == True)  # noqa: E712
    if kind is not None:
        query = query.where(Listing.kind == kind)
    if town is not None:
        query = query.where(Listing.town == town)
    land_conditions = []
    if province is not None:
        land_conditions.append(LandDetail.province == province)
    if neighbourhood is not None:
        land_conditions.append(LandDetail.neighbourhood.ilike(f"%{neighbourhood}%"))
    if category is not None:
        if category not in LAND_CATEGORIES:
            raise HTTPException(422, f"Category must be one of: {', '.join(LAND_CATEGORIES)}.")
        land_conditions.append(LandDetail.category == category)
    if road_access is not None:
        land_conditions.append(LandDetail.road_access == road_access)
    if water is not None:
        land_conditions.append(LandDetail.water == water)
    if electricity is not None:
        land_conditions.append(LandDetail.electricity == electricity)
    if land_conditions:
        query = query.join(LandDetail, LandDetail.listing_id == Listing.id).where(*land_conditions)
    if max_price is not None:
        query = query.where(Listing.price_usd <= max_price)
    if min_price is not None:
        query = query.where(Listing.price_usd >= min_price)
    if min_size is not None:
        query = query.where(Listing.size_m2 >= min_size)
    if max_size is not None:
        query = query.where(Listing.size_m2 <= max_size)
    if min_bedrooms is not None:
        query = query.where(Listing.bedrooms >= min_bedrooms)
    if south is not None:
        query = query.where(Listing.lat >= south)
    if north is not None:
        query = query.where(Listing.lat <= north)
    if west is not None:
        query = query.where(Listing.lng >= west)
    if east is not None:
        query = query.where(Listing.lng <= east)
    rows = list(db.scalars(query.order_by(Listing.price_usd).limit(limit)))
    return [land_service.listing_out(db, x) for x in rows]


@router.get("/mine")
def my_listings(user: User = Depends(require_role("agent", "administrator")),
                db: Session = Depends(get_db)):
    rows = list(db.scalars(select(Listing).where(Listing.owner_id == user.id)))
    return [land_service.listing_out(db, x, include_detail=True) for x in rows]


@router.get("/{listing_id}")
def get_listing(listing_id: int, user: Optional[User] = Depends(optional_user),
                db: Session = Depends(get_db)):
    listing = db.get(Listing, listing_id)
    if not listing or not land_service.listing_visible(listing, user):
        raise HTTPException(404, "Listing not found.")
    return land_service.listing_out(db, listing, include_detail=True)


@router.post("/{listing_id}/verify")
def verify_listing(listing_id: int, user: User = Depends(require_role("administrator")),
                   db: Session = Depends(get_db)):
    """Legacy quick verification. Records a verification event with the administrator's name."""
    listing = db.get(Listing, listing_id)
    if not listing:
        raise HTTPException(404, "Listing not found.")
    land_service.set_status(
        db, listing, user, "verified_within_scope",
        what_checked="Administrator used the quick verify endpoint. No detailed checklist was recorded.",
        scope="Administrator review only; scope not itemised. Use the Land Intelligence status endpoint for a full record.",
        evidence="Quick verify endpoint (legacy).", note="Quick verification.",
    )
    return listing_out(listing, db)
