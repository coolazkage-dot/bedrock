"""Catalogue ingestion: CSV upload, spreadsheet export support, and the data source registry.

External supplier APIs and feeds are NOT integrated. The registry records a
source and its terms; it never pretends an API exists. Real API or feed
integration must be added per supplier and must respect their terms.
"""
import csv
import io
import json

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .constants import DATA_SOURCE_KINDS
from .models import DataSource, now
from .pricing import iso
from . import products as product_service

CSV_COLUMNS = ["name", "brand", "category_slug", "description", "image_url", "specs", "unit",
               "package_size", "price", "currency", "availability", "last_updated",
               "price_status", "source_url", "retrieved_at", "delivery_options", "warranty",
               "tier", "quantity_available", "lead_time_days"]


def data_source_out(source: DataSource):
    return {"id": source.id, "supplier_id": source.supplier_id, "kind": source.kind,
            "name": source.name, "url": source.url, "terms_note": source.terms_note,
            "approved": source.approved, "last_retrieved_at": iso(source.last_retrieved_at),
            "created_at": iso(source.created_at)}


def register_source(db: Session, data: dict, approved: bool = False) -> DataSource:
    kind = data.get("kind")
    if kind not in DATA_SOURCE_KINDS:
        raise HTTPException(422, f"Source kind must be one of: {', '.join(DATA_SOURCE_KINDS)}.")
    data = dict(data)
    data.pop("approved", None)
    source = DataSource(**data, approved=approved)
    db.add(source)
    db.commit()
    return source


def list_sources(db: Session, supplier_id=None):
    query = select(DataSource)
    if supplier_id is not None:
        query = query.where(DataSource.supplier_id == supplier_id)
    return [data_source_out(s) for s in db.scalars(query.order_by(DataSource.id.desc()))]


def import_csv(db: Session, supplier, body) -> dict:
    """Import products from CSV text. Each row is validated; bad rows are reported and skipped."""
    text = body.csv_text.lstrip("\ufeff")
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise HTTPException(422, "The CSV file has no header row.")
    headers = [h.strip().lower() for h in reader.fieldnames]
    if "name" not in headers or "category_slug" not in headers or "unit" not in headers:
        raise HTTPException(422, "CSV needs at least these columns: name, category_slug, unit. "
                                 f"Supported columns: {', '.join(CSV_COLUMNS)}.")
    retrieved = product_service.parse_dt(body.retrieved_at) or now()
    created, errors = [], []
    for index, raw in enumerate(reader, start=2):
        row = {(k or "").strip().lower(): (v if v is not None else "") for k, v in raw.items()}
        if not any(str(v).strip() for v in row.values()):
            continue
        try:
            price_text = str(row.get("price", "")).strip()
            price = None if price_text == "" else float(price_text)
            qty_text = str(row.get("quantity_available", "")).strip()
            lead_text = str(row.get("lead_time_days", "")).strip()
            specs_text = str(row.get("specs", "")).strip()
            specs = json.loads(specs_text) if specs_text else {}
            data = {
                "name": str(row.get("name", "")).strip(),
                "brand": str(row.get("brand", "")).strip(),
                "category_slug": str(row.get("category_slug", "")).strip(),
                "description": str(row.get("description", "")).strip(),
                "image_url": str(row.get("image_url", "")).strip(),
                "specs": specs,
                "unit": str(row.get("unit", "")).strip(),
                "package_size": str(row.get("package_size", "")).strip(),
                "price": price,
                "currency": (str(row.get("currency", "")).strip() or "USD"),
                "availability": (str(row.get("availability", "")).strip() or "unknown"),
                "last_updated": str(row.get("last_updated", "")).strip() or None,
                "price_status": (str(row.get("price_status", "")).strip() or body.default_price_status),
                "source": body.source_name or "supplier CSV",
                "source_url": body.source_url or str(row.get("source_url", "")).strip(),
                "retrieved_at": str(row.get("retrieved_at", "")).strip() or retrieved.isoformat(),
                "delivery_options": str(row.get("delivery_options", "")).strip(),
                "warranty": str(row.get("warranty", "")).strip(),
                "tier": (str(row.get("tier", "")).strip() or None),
                "quantity_available": None if qty_text == "" else float(qty_text),
                "lead_time_days": None if lead_text == "" else int(lead_text),
            }
            if not data["name"]:
                raise HTTPException(422, "Missing product name.")
            if not data["category_slug"]:
                raise HTTPException(422, "Missing category_slug.")
            if not data["unit"]:
                raise HTTPException(422, "Missing unit.")
            product = product_service.create_product(db, supplier, data)
            created.append(product.id)
        except HTTPException as exc:
            errors.append({"row": index, "error": exc.detail if isinstance(exc.detail, str) else str(exc.detail)})
        except (ValueError, json.JSONDecodeError) as exc:
            errors.append({"row": index, "error": f"Invalid value: {exc}"})
    source = DataSource(supplier_id=supplier.id, kind="supplier_csv",
                        name=body.source_name or "supplier CSV", url=body.source_url,
                        approved=True, last_retrieved_at=now())
    db.add(source)
    db.commit()
    return {"created": len(created), "product_ids": created, "errors": errors,
            "source_id": source.id,
            "note": "Imported rows keep their source name and retrieval date. Demo or indicative rows must be labelled by the supplier."}
