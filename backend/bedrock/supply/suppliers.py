"""Supplier profiles, catalogue ownership and discovery."""
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..towns import TOWN_FACTORS
from .constants import SUPPLIER_KINDS, SUPPLIER_VERIFICATION
from .models import Product, Supplier, now
from .pricing import iso


def supplier_out(supplier, products_count: int = 0, db=None):
    out = {
        "id": supplier.id, "business_name": supplier.business_name, "kind": supplier.kind,
        "description": supplier.description, "town": supplier.town, "address": supplier.address,
        "service_areas": supplier.service_areas or [], "contact_email": supplier.contact_email,
        "contact_phone": supplier.contact_phone, "whatsapp": supplier.whatsapp,
        "website": supplier.website, "delivery_services": supplier.delivery_services,
        "delivery_options": supplier.delivery_options or [],
        "verification_status": supplier.verification_status,
        "verification_note": supplier.verification_note,
        "is_demo": supplier.is_demo,
        "products_count": products_count,
        "created_at": iso(supplier.created_at), "updated_at": iso(supplier.updated_at),
    }
    if db is not None:
        from .engagement import supplier_rating
        out["rating"] = supplier_rating(db, supplier.id)
        out["verification"] = verification_out(db, supplier)
    return out


def verification_out(db: Session, supplier: Supplier) -> dict:
    from ..models import SupplierVerificationEvent
    events = list(db.scalars(select(SupplierVerificationEvent)
                             .where(SupplierVerificationEvent.supplier_id == supplier.id)
                             .order_by(SupplierVerificationEvent.id)))
    current = next((e for e in reversed(events) if e.status == supplier.verification_status), None)
    return {
        "status": supplier.verification_status,
        "verified": supplier.verification_status == "verified",
        "what_checked": current.what_checked if current else "",
        "evidence": current.evidence if current else "",
        "checked_by": current.checked_by_name if current else "",
        "checked_at": iso(current.checked_at) if current else None,
        "note": supplier.verification_note,
        "timeline": [{"status": e.status, "what_checked": e.what_checked, "evidence": e.evidence,
                      "checked_by": e.checked_by_name, "checked_at": iso(e.checked_at), "note": e.note}
                     for e in events],
        "note_text": ("Verification is recorded only by a BEDROCK administrator after checking evidence. "
                      "Verified means the recorded checks were done; it is not a guarantee of every product or price."),
    }


def owned_supplier(db: Session, user) -> Supplier:
    supplier = db.scalar(select(Supplier).where(Supplier.owner_user_id == user.id))
    if not supplier:
        raise HTTPException(404, "Create your supplier profile first (POST /supply/suppliers).")
    return supplier


def validate_supplier_fields(body):
    if body.kind not in SUPPLIER_KINDS:
        raise HTTPException(422, f"Supplier kind must be one of: {', '.join(SUPPLIER_KINDS)}.")
    if body.town not in TOWN_FACTORS:
        raise HTTPException(422, f"Unknown town. Choose one of: {', '.join(TOWN_FACTORS)}.")
    for area in body.service_areas:
        if area not in TOWN_FACTORS:
            raise HTTPException(422, f"Unknown service area '{area}'. Choose towns from the supported list.")


def create_supplier(db: Session, user, body) -> Supplier:
    validate_supplier_fields(body)
    if db.scalar(select(Supplier).where(Supplier.owner_user_id == user.id)):
        raise HTTPException(409, "You already have a supplier profile. Update it with PATCH /supply/suppliers/mine.")
    supplier = Supplier(owner_user_id=user.id, verification_status="unverified",
                        **body.model_dump())
    db.add(supplier)
    db.commit()
    return supplier


def update_supplier(db: Session, supplier: Supplier, body) -> Supplier:
    data = body.model_dump(exclude_unset=True)
    kind = data.get("kind", supplier.kind)
    town = data.get("town", supplier.town)
    if kind not in SUPPLIER_KINDS:
        raise HTTPException(422, f"Supplier kind must be one of: {', '.join(SUPPLIER_KINDS)}.")
    if town not in TOWN_FACTORS:
        raise HTTPException(422, "Unknown town.")
    for area in data.get("service_areas", supplier.service_areas or []):
        if area not in TOWN_FACTORS:
            raise HTTPException(422, f"Unknown service area '{area}'.")
    for key, value in data.items():
        setattr(supplier, key, value)
    supplier.updated_at = now()
    db.commit()
    return supplier


def verify_supplier(db: Session, supplier: Supplier, status: str, note: str = "",
                    what_checked: str = "", evidence: str = "", admin=None) -> Supplier:
    """Administrator only: change business verification status and record what was checked."""
    from ..models import SupplierVerificationEvent
    if status not in SUPPLIER_VERIFICATION:
        raise HTTPException(422, f"Status must be one of: {', '.join(SUPPLIER_VERIFICATION)}.")
    supplier.verification_status = status
    supplier.verification_note = note
    supplier.updated_at = now()
    db.add(SupplierVerificationEvent(
        supplier_id=supplier.id, status=status,
        what_checked=(what_checked or note or "Administrator review").strip(),
        evidence=evidence.strip(),
        checked_by_user_id=admin.id if admin else None,
        checked_by_name=admin.email if admin else "administrator", note=note.strip(),
    ))
    db.commit()
    return supplier


def discover_suppliers(db: Session, kind=None, town=None, category_slug=None, q=None,
                       verified_only: bool = False):
    query = select(Supplier)
    if kind:
        query = query.where(Supplier.kind == kind)
    if town:
        query = query.where(Supplier.town == town)
    if verified_only:
        query = query.where(Supplier.verification_status == "verified")
    suppliers = list(db.scalars(query.order_by(Supplier.business_name)))
    results = []
    for supplier in suppliers:
        products = list(db.scalars(select(Product).where(Product.supplier_id == supplier.id)))
        if category_slug and not any(p.category_slug == category_slug for p in products):
            continue
        if q:
            haystack = f"{supplier.business_name} {supplier.description} {supplier.town} {' '.join(supplier.service_areas or [])} {supplier.kind}".lower()
            if q.lower() not in haystack:
                continue
        out = supplier_out(supplier, len(products), db)
        out["categories"] = sorted({p.category_slug for p in products})
        results.append(out)
    return results
