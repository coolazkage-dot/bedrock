"""Product records: create/update, search and filters, alternatives and comparison.

Units and package sizes are never assumed to be comparable:
- Search can filter by unit, but total costs only use products with the same unit.
- Alternatives are grouped only inside the same category and unit.
- Comparison warns when units or package sizes differ.
"""
from datetime import datetime
from typing import Optional

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .constants import (AVAILABILITY, CURRENCIES, PRICE_STATUS, TIERS, UNITS)
from .models import (InventoryRecord, PriceHistory, Product, ProductCategory,
                     Supplier, now)
from .pricing import iso, price_info


def parse_dt(value) -> Optional[datetime]:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.replace(tzinfo=None)
    text = str(value).strip()
    try:
        if len(text) == 10:
            return datetime.strptime(text, "%Y-%m-%d")
        return datetime.fromisoformat(text.replace("Z", "+00:00")).replace(tzinfo=None)
    except ValueError:
        raise HTTPException(422, "Use an ISO date, for example 2026-12-01 or 2026-12-01T10:00:00Z.")


def validate_product_data(db: Session, data: dict):
    if "unit" in data and data["unit"] not in UNITS:
        raise HTTPException(422, f"Unit must be one of: {', '.join(UNITS)}.")
    if "currency" in data and data["currency"] not in CURRENCIES:
        raise HTTPException(422, f"Currency must be one of: {', '.join(CURRENCIES)}.")
    if "availability" in data and data["availability"] not in AVAILABILITY:
        raise HTTPException(422, f"Availability must be one of: {', '.join(AVAILABILITY)}.")
    if "price_status" in data and data["price_status"] not in PRICE_STATUS:
        raise HTTPException(422, f"Price status must be one of: {', '.join(PRICE_STATUS)}.")
    if data.get("tier") is not None and data["tier"] not in TIERS:
        raise HTTPException(422, f"Tier must be one of: {', '.join(TIERS)}.")
    if "category_slug" in data and not db.get(ProductCategory, data["category_slug"]):
        raise HTTPException(422, f"Unknown category '{data['category_slug']}'. See GET /supply/categories.")
    if "specs" in data and not isinstance(data["specs"], dict):
        raise HTTPException(422, "Specifications must be a JSON object.")


def product_out(db: Session, product: Product, supplier: Optional[Supplier] = None,
                include_price_history: bool = False) -> dict:
    supplier = supplier or db.get(Supplier, product.supplier_id)
    category = db.get(ProductCategory, product.category_slug)
    out = {
        "id": product.id,
        "name": product.name,
        "brand": product.brand,
        "category_slug": product.category_slug,
        "category_name": category.name if category else product.category_slug,
        "category_group": category.group if category else "",
        "description": product.description,
        "image_url": product.image_url,
        "specs": product.specs or {},
        "unit": product.unit,
        "package_size": product.package_size,
        "price_info": None,
        "supplier": None,
        "sign_in_required_to_contact": False,
    }
    out.update(price_info(product))
    out["availability"] = product.availability
    out["delivery_options"] = product.delivery_options
    out["warranty"] = product.warranty
    out["tier"] = product.tier
    out["min_order_qty"] = product.min_order_qty
    out["created_at"] = iso(product.created_at)
    if supplier:
        from .engagement import supplier_rating
        out["supplier"] = {
            "id": supplier.id, "business_name": supplier.business_name, "town": supplier.town,
            "kind": supplier.kind, "verification_status": supplier.verification_status,
            "service_areas": supplier.service_areas or [],
            "contact_email": supplier.contact_email, "contact_phone": supplier.contact_phone,
            "whatsapp": supplier.whatsapp, "website": supplier.website, "is_demo": supplier.is_demo,
            "rating": supplier_rating(db, supplier.id),
        }
    out["price_info"] = {k: out[k] for k in (
        "price", "currency", "unit", "package_size", "price_display", "price_status",
        "price_status_label", "is_demo", "source", "source_url", "last_updated",
        "retrieved_at", "stale", "warnings")}
    if include_price_history:
        out["price_history"] = [
            {"price": h.price, "currency": h.currency, "price_status": h.price_status,
             "source": h.source, "observed_at": iso(h.observed_at), "note": h.note}
            for h in db.scalars(select(PriceHistory).where(PriceHistory.product_id == product.id)
                                .order_by(PriceHistory.observed_at.desc()))
        ]
    return out


def create_product(db: Session, supplier: Supplier, data: dict) -> Product:
    payload = dict(data)
    for key in ("last_updated", "retrieved_at"):
        if key in payload:
            payload[key] = parse_dt(payload[key])
    quantity_available = payload.pop("quantity_available", None)
    lead_time_days = payload.pop("lead_time_days", None)
    validate_product_data(db, payload)
    product = Product(supplier_id=supplier.id, **payload)
    if product.last_updated is None and product.price is not None:
        product.last_updated = now()  # the supplier submitted this price now
    db.add(product)
    db.flush()
    db.add(InventoryRecord(product_id=product.id, quantity_available=quantity_available,
                           status=product.availability, lead_time_days=lead_time_days, updated_at=now()))
    db.commit()
    return product


def update_product(db: Session, product: Product, body) -> Product:
    data = body.model_dump(exclude_unset=True)
    for key in ("last_updated", "retrieved_at"):
        if key in data:
            data[key] = parse_dt(data[key])
    validate_product_data(db, data)
    old_price = product.price
    old_currency = product.currency
    for key, value in data.items():
        setattr(product, key, value)
    if product.last_updated is None:
        product.last_updated = now()
    product.updated_at = now()
    if product.price != old_price or product.currency != old_currency:
        db.add(PriceHistory(product_id=product.id, price=product.price, currency=product.currency,
                            price_status=product.price_status, source=product.source or "supplier update",
                            observed_at=product.last_updated or now(), note="price changed by supplier"))
    db.commit()
    return product


def _matches_spec(product: Product, spec: Optional[str]) -> bool:
    if not spec:
        return True
    specs = product.specs or {}
    for part in spec.split(","):
        if "=" not in part:
            continue
        key, value = part.split("=", 1)
        actual = str(specs.get(key.strip(), "")).lower()
        if value.strip().lower() not in actual:
            return False
    return True


def _relevance(product: Product, terms: list[str]) -> int:
    haystack = " ".join([
        product.name, product.brand, product.description, product.category_slug,
        " ".join(f"{k} {v}" for k, v in (product.specs or {}).items()),
    ]).lower()
    return sum(2 if term in product.name.lower() else 1 for term in terms if term and term in haystack)


def find_products(db: Session, q: Optional[str] = None, category: Optional[str] = None,
                  group: Optional[str] = None, brand: Optional[str] = None,
                  supplier_id: Optional[int] = None, town: Optional[str] = None,
                  availability: Optional[str] = None, min_price: Optional[float] = None,
                  max_price: Optional[float] = None, currency: Optional[str] = None,
                  unit: Optional[str] = None, spec: Optional[str] = None,
                  in_stock_only: bool = False, sort: str = "relevance",
                  limit: int = 100) -> list[Product]:
    """Search products with filters. Location matches the supplier's town or service areas."""
    query = select(Product)
    if category:
        query = query.where(Product.category_slug == category)
    if group:
        slugs = [c.slug for c in db.scalars(select(ProductCategory).where(ProductCategory.group == group))]
        query = query.where(Product.category_slug.in_(slugs))
    if brand:
        query = query.where(Product.brand.ilike(brand))
    if supplier_id is not None:
        query = query.where(Product.supplier_id == supplier_id)
    if unit:
        query = query.where(Product.unit == unit)
    if currency:
        query = query.where(Product.currency == currency)
    if availability:
        query = query.where(Product.availability == availability)
    if in_stock_only:
        query = query.where(Product.availability.in_(["in_stock", "low_stock"]))
    if min_price is not None:
        query = query.where(Product.price.is_not(None), Product.price >= min_price)
    if max_price is not None:
        query = query.where(Product.price.is_not(None), Product.price <= max_price)

    products = list(db.scalars(query))
    suppliers = {s.id: s for s in db.scalars(select(Supplier))}
    terms = [t for t in (q or "").lower().split() if t]

    def keep(product: Product) -> bool:
        supplier = suppliers.get(product.supplier_id)
        if town and supplier:
            areas = supplier.service_areas or []
            if supplier.town != town and town not in areas:
                return False
        if terms and _relevance(product, terms) == 0:
            return False
        if not _matches_spec(product, spec):
            return False
        return True

    products = [p for p in products if keep(p)]

    if sort == "price_asc":
        products.sort(key=lambda p: (p.price is None, p.price if p.price is not None else 0, p.name.lower()))
    elif sort == "price_desc":
        products.sort(key=lambda p: (p.price is None, -(p.price or 0), p.name.lower()))
    elif sort == "newest":
        products.sort(key=lambda p: (p.last_updated or datetime.min), reverse=True)
    else:  # relevance
        if terms:
            products.sort(key=lambda p: (-_relevance(p, terms), p.price is None, p.price or 0))
        else:
            products.sort(key=lambda p: (p.price is None, p.price or 0, p.name.lower()))
    return products[:limit]


def search_results(db: Session, **filters) -> list[dict]:
    suppliers = {s.id: s for s in db.scalars(select(Supplier))}
    products = find_products(db, **filters)
    return [product_out(db, p, suppliers.get(p.supplier_id)) for p in products]


def tier_for(product: Product, peers: list[Product]) -> str:
    """Economy / standard / premium.

    Uses the supplier or administrator tier when set. Otherwise ranks priced
    products inside the same category + unit + package size group. Ranking by
    price is a cost tier only; it does not say that a product is better.
    """
    if product.tier in TIERS:
        return product.tier
    same = [p for p in peers if p.category_slug == product.category_slug and p.unit == product.unit
            and p.package_size == product.package_size and p.price is not None]
    priced = sorted(same, key=lambda p: p.price)
    if len(priced) < 2 or product.price is None:
        return "standard"
    rank = [p.id for p in priced].index(product.id) / (len(priced) - 1)
    return "economy" if rank <= 1 / 3 else "premium" if rank >= 2 / 3 else "standard"


def alternatives(db: Session, product: Product) -> dict:
    """Economy, standard and premium alternatives in the same category and unit."""
    peers = list(db.scalars(select(Product).where(Product.category_slug == product.category_slug,
                                                   Product.unit == product.unit)))
    suppliers = {s.id: s for s in db.scalars(select(Supplier))}
    tiers = {"economy": [], "standard": [], "premium": []}
    for peer in sorted(peers, key=lambda p: (p.price is None, p.price or 0)):
        tier = tier_for(peer, peers)
        item = product_out(db, peer, suppliers.get(peer.supplier_id))
        item["tier"] = tier
        item["is_current"] = peer.id == product.id
        tiers[tier].append(item)
    other_units = list(db.scalars(select(Product).where(Product.category_slug == product.category_slug,
                                                         Product.unit != product.unit)))
    package_sizes = {p.package_size for p in peers if p.package_size}
    return {
        "product_id": product.id,
        "category_slug": product.category_slug,
        "unit": product.unit,
        "tiers": tiers,
        "excluded_other_units": [{"id": p.id, "name": p.name, "unit": p.unit, "package_size": p.package_size}
                                 for p in other_units],
        "notes": [
            "Alternatives are grouped by the same category and the same unit of measurement.",
            "Price is a cost tier, not a quality ranking. Check specifications, warranty and durability for your project.",
            ("Package sizes differ in this group. Compare the package size and the price per unit carefully."
             if len(package_sizes) > 1 else "Package sizes in this group are the same."),
        ],
    }


def compare_products(db: Session, ids: list[int]) -> dict:
    if not ids:
        raise HTTPException(422, "Choose at least two products to compare.")
    ids = list(dict.fromkeys(ids))
    products = [db.get(Product, i) for i in ids]
    if any(p is None for p in products):
        raise HTTPException(404, "One or more products were not found.")
    suppliers = {s.id: s for s in db.scalars(select(Supplier))}
    items = [product_out(db, p, suppliers.get(p.supplier_id)) for p in products]
    units = {p.unit for p in products}
    categories = {p.category_slug for p in products}
    packages = {p.package_size for p in products}
    warnings = []
    if len(units) > 1:
        warnings.append("These products use different units. Their prices are not directly comparable and cannot be added together.")
    if len(categories) > 1:
        warnings.append("These products are in different categories.")
    if len(units) == 1 and len(packages) > 1:
        warnings.append("These products have different package sizes. Compare price per unit and package size carefully.")
    spec_keys = sorted({k for p in products for k in (p.specs or {})})
    rows = []
    for item in items:
        spec = item["specs"]
        rows.append({
            "product_id": item["id"], "name": item["name"], "brand": item["brand"],
            "supplier": (item["supplier"] or {}).get("business_name", ""),
            "price": item["price"], "currency": item["currency"], "unit": item["unit"],
            "package_size": item["package_size"], "price_display": item["price_display"],
            "price_status": item["price_status"], "last_updated": item["last_updated"],
            "availability": item["availability"], "warranty": item["warranty"],
            "specs": {k: spec.get(k, "") for k in spec_keys},
            "stale": item["stale"],
        })
    return {"products": items, "rows": rows, "spec_keys": spec_keys,
            "same_unit": len(units) == 1, "same_category": len(categories) == 1,
            "same_package_size": len(packages) == 1, "warnings": warnings,
            "note": "A higher price does not by itself mean better quality. Compare specifications, warranty and supplier terms."}
