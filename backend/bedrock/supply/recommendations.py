"""Explainable product recommendation engine.

Scores matching products on the same unit only, using:
price value, quality tier, availability, location, delivery information,
intended application / technical specifications and price freshness.

The score is a buying aid, not a quality guarantee. Every score comes with reasons
and warnings so the customer can see why a product was recommended.
"""
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from .constants import REQUIREMENT_CATEGORIES, STALE_PRICE_DAYS
from .models import Product, Supplier
from .pricing import now_utc


def _stale(product: Product) -> bool:
    if product.last_updated is None:
        return True
    return (now_utc() - product.last_updated).days > STALE_PRICE_DAYS


def _application_hit(product: Product, application: Optional[str]) -> bool:
    if not application:
        return False
    terms = [t for t in application.lower().replace(",", " ").split() if len(t) > 2]
    haystack = " ".join([product.name, product.description, product.category_slug,
                         " ".join(f"{k} {v}" for k, v in (product.specs or {}).items())]).lower()
    return any(term in haystack for term in terms)


def explain(product: Product, supplier: Optional[Supplier], requirement: dict, peers: Optional[list[Product]] = None) -> dict:
    """Return {score, reasons, warnings} for one product against a requirement."""
    reasons = []
    warnings = []
    score = 0.0
    unit = requirement.get("unit")
    town = requirement.get("town")
    quality = requirement.get("quality") or "standard"
    max_price = requirement.get("max_price")
    application = requirement.get("application") or requirement.get("intended_application")
    delivery_required = bool(requirement.get("delivery_required"))

    if unit and product.unit != unit:
        return {"score": 0, "reasons": [], "warnings": ["Different unit of measurement; not scored against this requirement."]}

    # 1. Price value (max 30): lowest-priced peer gets 30, others scale by lowest/price.
    priced_peers = [p for p in (peers or []) if p.price is not None and p.price > 0
                    and p.category_slug == product.category_slug and p.unit == product.unit]
    if product.price is not None and product.price > 0:
        if priced_peers:
            lowest = min(p.price for p in priced_peers)
            score += 30.0 * min(1.0, lowest / product.price)
            if product.price == lowest:
                reasons.append("Lowest listed price among comparable products (same category and unit).")
            else:
                reasons.append(f"Price is {product.price / lowest:.2f}x the lowest comparable listed price.")
        else:
            score += 20.0
            reasons.append("Only priced product in its comparison group.")
        if max_price is not None and product.price > max_price:
            warnings.append("Price is above the stated budget limit.")
            score -= 10
        if product.price_status == "demo":
            warnings.append("Demo/sample price, not verified market data.")
    else:
        warnings.append("Price unavailable.")
        score += 0

    # 2. Quality tier match (max 15).
    wanted = {"basic": "economy", "standard": "standard", "premium": "premium"}.get(quality, "standard")
    if product.tier == wanted:
        score += 15
        reasons.append(f"Matches the requested '{quality}' quality tier.")
    elif product.tier:
        reasons.append(f"Tier is '{product.tier}' (requested '{quality}'). Price tier is not a quality guarantee.")
        score += 5
    else:
        score += 7
        reasons.append("No tier recorded; compared by price only.")

    # 3. Availability (max 15).
    availability_score = {"in_stock": 15, "low_stock": 10, "on_order": 4, "unknown": 3, "out_of_stock": -50}
    score += availability_score.get(product.availability, 0)
    if product.availability == "in_stock":
        reasons.append("Marked in stock by the supplier (confirm before ordering).")
    elif product.availability in ("low_stock", "on_order", "unknown"):
        warnings.append(f"Availability is '{product.availability}': confirm with the supplier.")
    elif product.availability == "out_of_stock":
        warnings.append("Out of stock.")

    # 4. Location (max 15).
    if town and supplier:
        if supplier.town == town:
            score += 15
            reasons.append(f"Supplier is based in {town}.")
        elif town in (supplier.service_areas or []):
            score += 10
            reasons.append(f"Supplier lists {town} as a service area.")
        else:
            warnings.append(f"Supplier is in {supplier.town}; delivery to {town} is not confirmed.")
    elif not town:
        score += 8

    # 5. Delivery (max 10).
    has_delivery = bool((supplier and (supplier.delivery_services or supplier.delivery_options)) or product.delivery_options)
    if delivery_required:
        if has_delivery:
            score += 10
            reasons.append("Supplier has delivery information recorded.")
        else:
            warnings.append("Delivery requested but no delivery information is recorded.")
    elif has_delivery:
        score += 5

    # 6. Application / specification match (max 10).
    if application:
        if _application_hit(product, application):
            score += 10
            reasons.append("Name, description or specifications mention the intended application.")
        else:
            warnings.append("Specifications do not clearly mention the intended application; check them.")
    else:
        score += 4

    # 7. Freshness and honesty of data (max 5).
    if product.price is not None and not _stale(product):
        score += 5
        reasons.append("Price date is within the freshness window.")
    elif product.price is not None:
        warnings.append("Price is stale or its date is unknown; confirm with the supplier.")
    if product.is_demo:
        warnings.append("Demo catalogue product.")
        score -= 5

    score = round(max(0.0, min(100.0, score)), 1)
    return {"score": score, "reasons": reasons, "warnings": warnings}


def recommend(db: Session, category: Optional[str] = None, requirement_key: Optional[str] = None,
              unit: Optional[str] = None, town: Optional[str] = None, quality: str = "standard",
              max_price: Optional[float] = None, application: Optional[str] = None,
              delivery_required: bool = False, in_stock_only: bool = False,
              limit: int = 10) -> dict:
    categories = []
    if requirement_key:
        categories = REQUIREMENT_CATEGORIES.get(requirement_key) or [category or requirement_key]
    elif category:
        categories = [category]
    query = select(Product)
    if categories:
        query = query.where(Product.category_slug.in_(categories))
    if unit:
        query = query.where(Product.unit == unit)
    products = list(db.scalars(query))
    if in_stock_only:
        products = [p for p in products if p.availability in ("in_stock", "low_stock")]
    suppliers = {s.id: s for s in db.scalars(select(Supplier))}
    by_group = {}
    for p in products:
        by_group.setdefault((p.category_slug, p.unit), []).append(p)
    requirement = {"unit": unit, "town": town, "quality": quality, "max_price": max_price,
                   "application": application, "delivery_required": delivery_required}
    scored = []
    for p in products:
        supplier = suppliers.get(p.supplier_id)
        explanation = explain(p, supplier, requirement, by_group.get((p.category_slug, p.unit), []))
        scored.append((p, supplier, explanation))
    scored.sort(key=lambda item: (-item[2]["score"], item[0].price is None, item[0].price or 0, item[0].name.lower()))
    from . import products as product_service
    results = []
    for rank, (product, supplier, explanation) in enumerate(scored[:limit], start=1):
        item = product_service.product_out(db, product, supplier)
        item["recommendation"] = {**explanation, "rank": rank}
        results.append(item)
    return {
        "requirements": requirement,
        "categories": categories,
        "count": len(results),
        "recommendations": results,
        "note": ("Scores use listed prices, recorded availability, location, delivery information, specifications and price freshness. "
                 "They are a buying aid, not a quality guarantee. Confirm stock, price and technical suitability with the supplier."),
    }
