"""Project materials list: lines, quantities, prices, shopping list and report export."""
import csv
import io
from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .constants import CURRENCIES, STALE_PRICE_DAYS, UNITS
from .cost_intelligence import calculate_cost, derive_requirements
from .models import Product, ProjectMaterial, Supplier, now
from .pricing import iso


def _line_total(item):
    return round(item.quantity_with_waste * item.unit_price, 2) if item.unit_price is not None else None


def material_out(item: ProjectMaterial) -> dict:
    gross = item.quantity * (1 + (item.waste_pct or 0) / 100)
    stale = False
    warnings = []
    if item.unit_price is None:
        warnings.append("Price unavailable.")
    if item.price_updated_at is None:
        stale = True
        warnings.append("Price date unknown.")
    elif now() - item.price_updated_at > timedelta(days=STALE_PRICE_DAYS):
        stale = True
        warnings.append(f"Stale price: older than {STALE_PRICE_DAYS} days. Update or confirm with the supplier.")
    total = round(gross * item.unit_price, 2) if item.unit_price is not None else None
    return {
        "id": item.id, "project_id": item.project_id, "name": item.name,
        "requirement_key": item.requirement_key, "category_slug": item.category_slug,
        "quantity": item.quantity, "unit": item.unit, "waste_pct": item.waste_pct,
        "waste_quantity": round(gross - item.quantity, 3), "quantity_with_waste": round(gross, 3),
        "product_id": item.product_id, "unit_price": item.unit_price, "currency": item.currency,
        "price_display": "Price unavailable" if item.unit_price is None else f"{item.currency} {item.unit_price:,.2f}",
        "line_total": total,
        "line_total_display": "Price unavailable" if total is None else f"{item.currency} {total:,.2f}",
        "price_status": item.price_status, "price_source": item.price_source,
        "price_updated_at": iso(item.price_updated_at), "stale": stale, "warnings": warnings,
        "origin": item.origin, "status": item.status, "delivery_status": item.delivery_status,
        "notes": item.notes, "created_at": iso(item.created_at), "updated_at": iso(item.updated_at),
    }


def _apply_product(item: ProjectMaterial, product: Product, keep_user_price=False):
    item.product_id = product.id
    if not keep_user_price:
        item.unit_price = product.price
        item.currency = product.currency
        item.price_status = product.price_status
        item.price_source = product.source
        item.price_updated_at = product.last_updated
    else:
        item.price_status = "user_entered"
        item.price_source = "user-entered price"


def add_material(db: Session, project_id: int, data: dict, origin: str = "manual") -> ProjectMaterial:
    if data.get("unit") not in UNITS:
        raise HTTPException(422, f"Unit must be one of: {', '.join(UNITS)}.")
    if data.get("currency", "USD") not in CURRENCIES:
        raise HTTPException(422, "Currency must be USD or ZWG.")
    product = None
    if data.get("product_id") is not None:
        product = db.get(Product, data["product_id"])
        if not product:
            raise HTTPException(404, "Product not found.")
        if product.unit != data["unit"]:
            raise HTTPException(422, f"The selected product is sold per {product.unit}, not per {data['unit']}. "
                                     "Use the product's unit so quantities and prices stay comparable.")
    item = ProjectMaterial(project_id=project_id, name=data["name"], requirement_key=data.get("requirement_key", ""),
                           category_slug=data.get("category_slug", ""), quantity=data["quantity"],
                           unit=data["unit"], waste_pct=data.get("waste_pct", 0),
                           notes=data.get("notes", ""), origin=origin)
    user_price = data.get("unit_price") is not None
    if product:
        _apply_product(item, product, keep_user_price=user_price)
        if not item.category_slug:
            item.category_slug = product.category_slug
    else:
        item.unit_price = data.get("unit_price")
        item.currency = data.get("currency", "USD")
        if user_price:
            item.price_status = "user_entered"
            item.price_source = "user"
            item.price_updated_at = now()
    db.add(item)
    db.commit()
    return item


def update_material(db: Session, item: ProjectMaterial, body) -> ProjectMaterial:
    data = body.model_dump(exclude_unset=True)
    if "unit" in data and data["unit"] not in UNITS:
        raise HTTPException(422, f"Unit must be one of: {', '.join(UNITS)}.")
    if "currency" in data and data["currency"] not in CURRENCIES:
        raise HTTPException(422, "Currency must be USD or ZWG.")
    if "unit" in data and item.product_id and "product_id" not in data:
        product = db.get(Product, item.product_id)
        if product and product.unit != data["unit"]:
            raise HTTPException(422, f"The selected product is sold per {product.unit}. Remove the product first to change the unit.")
    user_price = "unit_price" in data and data["unit_price"] is not None
    for key, value in data.items():
        if key in ("price_status", "price_source"):
            continue
        setattr(item, key, value)
    if "product_id" in data:
        if item.product_id is None:
            item.price_status = "indicative"
            item.price_source = ""
        else:
            product = db.get(Product, item.product_id)
            if not product:
                raise HTTPException(404, "Product not found.")
            if product.unit != item.unit:
                db.rollback()
                raise HTTPException(422, f"The selected product is sold per {product.unit}, not per {item.unit}.")
            _apply_product(item, product, keep_user_price=user_price)
    elif user_price:
        item.price_status = "user_entered"
        item.price_source = "user"
        item.price_updated_at = now()
    item.updated_at = now()
    db.commit()
    return item


def add_from_design(db: Session, project_id: int, model: dict, replace_design_lines: bool = True):
    plan = derive_requirements(model)
    if replace_design_lines:
        for old in db.scalars(select(ProjectMaterial).where(ProjectMaterial.project_id == project_id,
                                                            ProjectMaterial.origin == "design")):
            db.delete(old)
    created = []
    for req in plan["requirements"]:
        item = ProjectMaterial(
            project_id=project_id, requirement_key=req["key"], name=req["name"],
            category_slug=req["category_slug"], quantity=req["quantity"], unit=req["unit"],
            waste_pct=req["waste_pct"], origin="design", status="required",
            notes=req["assumption"][:300],
        )
        db.add(item)
        created.append(item)
    db.commit()
    return plan, created


def refresh_prices(db: Session, project_id: int):
    """Update each line that has a selected product from that product's current record."""
    updated = 0
    missing = 0
    for item in db.scalars(select(ProjectMaterial).where(ProjectMaterial.project_id == project_id)):
        if not item.product_id:
            continue
        product = db.get(Product, item.product_id)
        if not product:
            continue
        item.unit_price = product.price
        item.currency = product.currency
        item.price_status = product.price_status
        item.price_source = product.source
        item.price_updated_at = product.last_updated
        item.updated_at = now()
        if product.price is None:
            missing += 1
        else:
            updated += 1
    db.commit()
    return {"updated": updated, "price_unavailable": missing}


def project_cost(db: Session, project_id: int, target_currency=None):
    items = list(db.scalars(select(ProjectMaterial).where(ProjectMaterial.project_id == project_id)
                            .order_by(ProjectMaterial.id)))
    lines = [{
        "name": item.name, "quantity": item.quantity, "waste_pct": item.waste_pct, "unit": item.unit,
        "unit_price": item.unit_price, "currency": item.currency, "price_status": item.price_status,
        "price_source": item.price_source, "price_updated_at": iso(item.price_updated_at),
    } for item in items]
    return calculate_cost(lines, target_currency, db)


def shopping_list(db: Session, project_id: int):
    items = list(db.scalars(select(ProjectMaterial).where(ProjectMaterial.project_id == project_id)
                            .order_by(ProjectMaterial.id)))
    suppliers = {s.id: s for s in db.scalars(select(Supplier))}
    groups = {}
    unpriced = []
    for item in items:
        if not item.product_id:
            unpriced.append(material_out(item))
            continue
        product = db.get(Product, item.product_id)
        supplier = suppliers.get(product.supplier_id) if product else None
        key = supplier.id if supplier else 0
        if key not in groups:
            groups[key] = {"supplier": {
                "id": supplier.id, "business_name": supplier.business_name, "town": supplier.town,
                "verification_status": supplier.verification_status,
                "contact_email": supplier.contact_email, "contact_phone": supplier.contact_phone,
                "whatsapp": supplier.whatsapp, "website": supplier.website,
            } if supplier else None, "lines": []}
        line = material_out(item)
        line["product_name"] = product.name if product else ""
        groups[key]["lines"].append(line)
    totals = project_cost(db, project_id)
    return {"groups": list(groups.values()), "lines_without_product": unpriced,
            "totals": totals,
            "note": "Group lines by supplier before ordering. Confirm availability and delivery with each supplier."}


def export_report(db: Session, project_id: int, fmt: str = "markdown", project_name: str = ""):
    items = list(db.scalars(select(ProjectMaterial).where(ProjectMaterial.project_id == project_id)
                            .order_by(ProjectMaterial.id)))
    cost = project_cost(db, project_id)
    suppliers = {s.id: s for s in db.scalars(select(Supplier))}
    rows = []
    for item in items:
        out = material_out(item)
        product = db.get(Product, item.product_id) if item.product_id else None
        supplier = suppliers.get(product.supplier_id) if product else None
        out["product_name"] = product.name if product else ""
        out["supplier_name"] = supplier.business_name if supplier else ""
        out["package_size"] = product.package_size if product else ""
        rows.append(out)
    if fmt == "csv":
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["Material", "Quantity", "Unit", "Waste %", "Quantity with waste", "Product",
                         "Supplier", "Unit price", "Currency", "Estimated total", "Price status",
                         "Price source", "Last updated", "Status", "Delivery status"])
        for r in rows:
            writer.writerow([r["name"], r["quantity"], r["unit"], r["waste_pct"], r["quantity_with_waste"],
                             r["product_name"], r["supplier_name"],
                             "" if r["unit_price"] is None else r["unit_price"], r["currency"],
                             "" if r["line_total"] is None else r["line_total"],
                             r["price_status"], r["price_source"], r["price_updated_at"] or "",
                             r["status"], r["delivery_status"]])
        return buf.getvalue(), "text/csv"
    lines = [f"# Materials report{f' — {project_name}' if project_name else ''}", "",
             "Estimated material cost only. Not a professional Bill of Quantities.", "",
             "| Material | Qty | Unit | Waste % | Qty incl. waste | Product | Supplier | Unit price | Estimated total | Price status | Last updated | Status |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append("| " + " | ".join(str(x) for x in [
            r["name"], r["quantity"], r["unit"], r["waste_pct"], r["quantity_with_waste"],
            r["product_name"] or "—", r["supplier_name"] or "—", r["price_display"] or "Price unavailable",
            r["line_total_display"] or "Price unavailable", r["price_status"] or "—",
            (r["price_updated_at"] or "unknown")[:10], r["status"],
        ]) + " |")
    totals = cost["total"]
    lines += ["", f"**Estimated material total:** {totals['total']} {totals['currency']}" if totals.get("total") is not None
              else "**Estimated material total:** Price unavailable / mixed currencies without a stored conversion rate.",
              "", "Subtotals by currency: " + (", ".join(f"{k} {v:,.2f}" for k, v in totals["subtotals"].items()) or "none")]
    for note in totals.get("notes", []):
        lines.append(f"- {note}")
    return "\n".join(lines) + "\n", "text/markdown"
