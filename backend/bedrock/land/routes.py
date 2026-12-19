"""Land Intelligence API routes: metadata, verification workflow, documents and public checks."""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Listing, User
from ..security import current_user, optional_user, require_role
from . import service
from .constants import (CATEGORY_LABELS, INFRA_STATUS, LAND_CATEGORIES, NOTE, PROVINCES,
                       ROAD_ACCESS, STATUS_LABELS, TOWN_META, VERIFICATION_STATUSES)
from .models import now
from ..schemas import DocumentIn, LandStatusIn
from ..towns import TOWN_FACTORS

router = APIRouter(prefix="/land", tags=["land"])


def _listing(db: Session, listing_id: int) -> Listing:
    listing = db.get(Listing, listing_id)
    if not listing:
        raise HTTPException(404, "Listing not found.")
    return listing


@router.get("/meta")
def land_meta():
    towns_by_province = {}
    for town in TOWN_FACTORS:
        province = TOWN_META.get(town, {}).get("province", "Other")
        towns_by_province.setdefault(province, []).append(
            {"town": town, **TOWN_META.get(town, {})})
    return {
        "provinces": PROVINCES, "towns_by_province": towns_by_province,
        "categories": [{"value": c, "label": CATEGORY_LABELS[c]} for c in LAND_CATEGORIES],
        "verification_statuses": [{"value": s, "label": STATUS_LABELS[s]} for s in VERIFICATION_STATUSES],
        "road_access": list(ROAD_ACCESS), "infrastructure_status": list(INFRA_STATUS),
        "note": NOTE,
        "map": {"provider": "OpenStreetMap", "tiles": "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
                "attribution": "© OpenStreetMap contributors"},
    }


@router.post("/listings/{listing_id}/submit")
def submit(listing_id: int, user: User = Depends(require_role("agent", "administrator")),
           db: Session = Depends(get_db)):
    listing = service.submit_listing(db, _listing(db, listing_id), user)
    return service.listing_out(db, listing, include_detail=True)


@router.post("/listings/{listing_id}/documents", status_code=201)
def add_document(listing_id: int, body: DocumentIn,
                 user: User = Depends(require_role("agent", "administrator")),
                 db: Session = Depends(get_db)):
    doc = service.add_document(db, _listing(db, listing_id), user, body.title, body.kind, body.url, body.note)
    return service.document_out(doc)


@router.get("/listings/{listing_id}/verification")
def verification(listing_id: int, user: Optional[User] = Depends(optional_user),
                 db: Session = Depends(get_db)):
    listing = _listing(db, listing_id)
    if not service.listing_visible(listing, user):
        raise HTTPException(404, "Listing not found.")
    return service.verification_history(db, listing)


@router.post("/admin/listings/{listing_id}/status")
def set_status(listing_id: int, body: LandStatusIn,
               admin: User = Depends(require_role("administrator")),
               db: Session = Depends(get_db)):
    """Administrator-only verification step. Records what was checked, by whom, when and evidence."""
    listing = service.set_status(db, _listing(db, listing_id), admin, body.status, body.what_checked,
                                 body.scope, body.evidence, body.note)
    return service.listing_out(db, listing, include_detail=True)
