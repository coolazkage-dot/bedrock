"""Land Intelligence service: listing details, documents and the verification workflow.

Honesty rules:
- Nothing is verified automatically.
- Uploading a document changes the status to \"documents received\" only, never \"verified\".
- \"Verified within stated scope\" requires an administrator to record what was checked
  and the evidence used. The public view shows that scope, the reviewer and the time.
"""
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Listing, User
from ..towns import TOWN_FACTORS
from .constants import (INFRA_STATUS, LAND_CATEGORIES, NOTE, ROAD_ACCESS, STATUS_LABELS,
                       TOWN_META, VERIFICATION_STATUSES)
from .models import LandDetail, ListingDocument, ListingVerificationEvent, now


def iso(dt):
    return dt.isoformat() + "Z" if dt else None


def effective_status(listing: Listing) -> str:
    if listing.status and listing.status != "unverified":
        return listing.status
    if listing.verified:
        return "verified_within_scope"
    return "unverified"


def _province_for(town: str, province: str = "") -> str:
    if province:
        return province
    return TOWN_META.get(town, {}).get("province", "")


def ensure_detail(db: Session, listing: Listing) -> LandDetail:
    detail = db.get(LandDetail, listing.id)
    if detail is None:
        detail = LandDetail(
            listing_id=listing.id,
            category=listing.category or "residential",
            province=_province_for(listing.town, listing.province),
            neighbourhood=listing.neighbourhood or "",
            currency=listing.currency or "USD",
        )
        db.add(detail)
        db.flush()
    return detail


def event_out(event: ListingVerificationEvent) -> dict:
    return {
        "id": event.id, "status": event.status, "status_label": STATUS_LABELS.get(event.status, event.status),
        "what_checked": event.what_checked, "scope": event.scope, "evidence": event.evidence,
        "checked_by_name": event.checked_by_name, "checked_at": iso(event.checked_at), "note": event.note,
    }


def document_out(document: ListingDocument) -> dict:
    return {"id": document.id, "title": document.title, "kind": document.kind, "url": document.url,
            "note": document.note, "is_public": document.is_public, "uploaded_at": iso(document.uploaded_at)}


def detail_out(detail: LandDetail) -> dict:
    return {
        "category": detail.category, "province": detail.province, "neighbourhood": detail.neighbourhood,
        "currency": detail.currency, "road_access": detail.road_access, "road_notes": detail.road_notes,
        "water": detail.water, "water_notes": detail.water_notes,
        "electricity": detail.electricity, "electricity_notes": detail.electricity_notes,
        "sewer": detail.sewer, "drainage_notes": detail.drainage_notes,
        "environmental_notes": detail.environmental_notes,
        "zoning": detail.zoning, "zoning_source": detail.zoning_source,
        "seller_name": detail.seller_name, "seller_type": detail.seller_type,
        "nearby_infrastructure": detail.nearby_infrastructure or [],
        "photos": detail.photos or [],
    }


def _events(db: Session, listing_id: int):
    return list(db.scalars(select(ListingVerificationEvent)
                           .where(ListingVerificationEvent.listing_id == listing_id)
                           .order_by(ListingVerificationEvent.id)))


def verified_event(db: Session, listing_id: int):
    """The latest event that granted verification within scope, if any."""
    events = [e for e in _events(db, listing_id) if e.status == "verified_within_scope"]
    return events[-1] if events else None


def verification_out(db: Session, listing: Listing) -> dict:
    status = effective_status(listing)
    events = _events(db, listing.id)
    current = verified_event(db, listing.id) if status == "verified_within_scope" else None
    last = events[-1] if events else None
    return {
        "status": status, "label": STATUS_LABELS.get(status, status),
        "verified_within_scope": status == "verified_within_scope",
        "what_checked": current.what_checked if current else (last.what_checked if last else ""),
        "scope": current.scope if current else (last.scope if last else ""),
        "evidence": current.evidence if current else (last.evidence if last else ""),
        "checked_by": current.checked_by_name if current else (last.checked_by_name if last else ""),
        "checked_at": iso(current.checked_at if current else (last.checked_at if last else None)),
        "note": last.note if last else "",
        "timeline": [event_out(e) for e in events],
        "note_text": NOTE,
    }


def listing_out(db: Session, listing: Listing, include_detail: bool = False) -> dict:
    detail = ensure_detail(db, listing)
    v = verification_out(db, listing)
    out = {
        "id": listing.id, "title": listing.title, "kind": listing.kind, "town": listing.town,
        "address": listing.address, "lat": listing.lat, "lng": listing.lng,
        "price_usd": listing.price_usd, "price": listing.price_usd,
        "currency": detail.currency or "USD",
        "size_m2": listing.size_m2, "bedrooms": listing.bedrooms,
        "description": listing.description, "contact": listing.contact,
        "verified": listing.verified, "is_demo": listing.is_demo,
        "status": v["status"], "verification_status": v["status"],
        "verification_label": v["label"], "verified_within_scope": v["verified_within_scope"],
        "verified_scope": listing.verified_scope or v["scope"],
        "verified_at": iso(listing.verified_at or (verified_event(db, listing.id).checked_at if verified_event(db, listing.id) else None)),
        "verified_by": listing.verified_by or v["checked_by"],
        "category": detail.category, "province": detail.province,
        "neighbourhood": detail.neighbourhood,
        "road_access": detail.road_access, "water": detail.water,
        "electricity": detail.electricity, "sewer": detail.sewer,
        "zoning": detail.zoning, "photos": detail.photos or [],
        "price_per_m2": round(listing.price_usd / listing.size_m2, 2) if listing.size_m2 else None,
    }
    if include_detail:
        out.update(detail_out(detail))
        out["verification"] = v
        docs = list(db.scalars(select(ListingDocument)
                               .where(ListingDocument.listing_id == listing.id,
                                      ListingDocument.is_public == True)  # noqa: E712
                               .order_by(ListingDocument.id)))
        out["documents"] = [document_out(d) for d in docs]
    return out


def create_listing(db: Session, user: User, body) -> Listing:
    data = body.model_dump()
    town = data["town"]
    if town not in TOWN_FACTORS:
        raise HTTPException(422, "Unknown town.")
    from ..routers.listings import inside_zimbabwe
    if not inside_zimbabwe(data["lat"], data["lng"]):
        raise HTTPException(422, "These coordinates are outside Zimbabwe. Check latitude (negative) and longitude.")
    category = data.pop("category", None) or "residential"
    if category not in LAND_CATEGORIES:
        raise HTTPException(422, f"Land category must be one of: {', '.join(LAND_CATEGORIES)}.")
    if data.get("kind") == "house" and category not in ("residential", "commercial", "mixed-use"):
        raise HTTPException(422, "A house listing cannot be agricultural or industrial land.")
    price = data.pop("price", None)
    if data.get("price_usd") is None:
        data["price_usd"] = price
    if data["price_usd"] is None or data["price_usd"] <= 0:
        raise HTTPException(422, "Give an asking price above 0.")
    detail_fields = {}
    for key in ("currency", "road_access", "road_notes", "water", "water_notes", "electricity",
                "electricity_notes", "sewer", "drainage_notes", "environmental_notes", "zoning",
                "zoning_source", "seller_name", "seller_type", "nearby_infrastructure", "photos"):
        if key in data:
            detail_fields[key] = data.pop(key)
    detail_fields = {k: v for k, v in detail_fields.items() if v is not None}
    if detail_fields.get("currency", "USD") not in ("USD", "ZWG"):
        raise HTTPException(422, "Currency must be USD or ZWG.")
    if detail_fields.get("road_access", "unknown") not in ROAD_ACCESS:
        raise HTTPException(422, f"Road access must be one of: {', '.join(ROAD_ACCESS)}.")
    for key in ("water", "electricity", "sewer"):
        if key in detail_fields and detail_fields[key] not in INFRA_STATUS:
            raise HTTPException(422, f"{key} must be one of: {', '.join(INFRA_STATUS)}.")
    listing = Listing(owner_id=user.id, status="submitted", category=category,
                      province=_province_for(town, data.pop("province", "") or ""),
                      neighbourhood=data.pop("neighbourhood", "") or "",
                      currency=detail_fields.get("currency", "USD"), **data)
    db.add(listing)
    db.flush()
    detail = LandDetail(listing_id=listing.id, category=category,
                        province=listing.province, neighbourhood=listing.neighbourhood,
                        currency=listing.currency, **{k: v for k, v in detail_fields.items()
                                                      if k != "currency"})
    db.add(detail)
    db.add(ListingVerificationEvent(
        listing_id=listing.id, status="submitted", what_checked="",
        checked_by_user_id=user.id, checked_by_name="Listing submitted by the listing agent",
        note="Awaiting document upload and administrator review. Not verified.",
    ))
    db.commit()
    return listing


def is_owner_or_admin(user, listing) -> bool:
    return bool(user and (user.role == "administrator" or listing.owner_id == user.id))


def submit_listing(db: Session, listing: Listing, user: User):
    if not is_owner_or_admin(user, listing):
        raise HTTPException(403, "Only the listing owner or an administrator can submit it.")
    if listing.status == "verified_within_scope":
        raise HTTPException(409, "This listing is already verified. An administrator must record any change.")
    listing.status = "submitted"
    listing.verified = False
    db.add(ListingVerificationEvent(
        listing_id=listing.id, status="submitted", what_checked="Listing details submitted for checking",
        checked_by_user_id=user.id, checked_by_name=user.email, note="Not verified yet.",
    ))
    db.commit()
    return listing


def add_document(db: Session, listing: Listing, user: User, title: str, kind: str, url: str, note: str):
    if not is_owner_or_admin(user, listing):
        raise HTTPException(403, "Only the listing owner or an administrator can attach documents.")
    document = ListingDocument(listing_id=listing.id, title=title, kind=kind, url=url, note=note,
                               uploaded_by_user_id=user.id)
    db.add(document)
    if listing.status in ("unverified", "submitted", "documents_received"):
        listing.status = "documents_received"
        listing.verified = False
        db.add(ListingVerificationEvent(
            listing_id=listing.id, status="documents_received",
            what_checked="Document uploaded: " + title,
            scope="Document received only. Contents are not yet checked.",
            evidence=url or note or title,
            checked_by_user_id=user.id, checked_by_name=user.email,
            note="Uploading a document does not verify the listing.",
        ))
    db.commit()
    return document


def set_status(db: Session, listing: Listing, admin: User, status: str, what_checked: str = "",
               scope: str = "", evidence: str = "", note: str = ""):
    """Administrator workflow step. Every change is recorded with who, when and why."""
    if status not in VERIFICATION_STATUSES:
        raise HTTPException(422, f"Status must be one of: {', '.join(VERIFICATION_STATUSES)}.")
    if status == "verified_within_scope":
        if not what_checked.strip():
            raise HTTPException(422, "Record what was actually checked before marking a listing verified.")
        if not evidence.strip():
            raise HTTPException(422, "Record the evidence used (for example: title deed checked against Deeds Office copy).")
    listing.status = status
    listing.verified = status == "verified_within_scope"
    if listing.verified:
        listing.verified_scope = scope.strip() or what_checked.strip()
        listing.verified_at = now()
        listing.verified_by = admin.email
    else:
        listing.verified_scope = ""
        listing.verified_at = None
        listing.verified_by = ""
    db.add(ListingVerificationEvent(
        listing_id=listing.id, status=status, what_checked=what_checked.strip(),
        scope=scope.strip(), evidence=evidence.strip(),
        checked_by_user_id=admin.id, checked_by_name=admin.email, note=note.strip(),
    ))
    db.commit()
    return listing


def verification_history(db: Session, listing: Listing) -> dict:
    docs = list(db.scalars(select(ListingDocument).where(ListingDocument.listing_id == listing.id)
                           .order_by(ListingDocument.id)))
    return {"listing_id": listing.id, "verification": verification_out(db, listing),
            "documents": [document_out(d) for d in docs], "note": NOTE}


def listing_visible(listing: Listing, user=None) -> bool:
    if listing.verified or listing.is_demo:
        return True
    return is_owner_or_admin(user, listing)
