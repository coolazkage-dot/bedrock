"""Inventory: stock quantity, availability status and lead time for a product."""
from sqlalchemy.orm import Session

from .constants import AVAILABILITY
from .models import InventoryRecord, Product, now
from .pricing import iso


def inventory_out(record):
    if not record:
        return None
    return {"quantity_available": record.quantity_available, "status": record.status,
            "lead_time_days": record.lead_time_days, "note": record.note,
            "updated_at": iso(record.updated_at)}


def get_inventory(db: Session, product_id: int):
    return db.get(InventoryRecord, product_id)


def set_inventory(db: Session, product: Product, body):
    """Update the stock record and keep product.availability in step."""
    if body.status not in AVAILABILITY:
        raise ValueError("Unknown availability status.")
    record = db.get(InventoryRecord, product.id)
    if not record:
        record = InventoryRecord(product_id=product.id)
        db.add(record)
    record.quantity_available = body.quantity_available
    record.status = body.status
    record.lead_time_days = body.lead_time_days
    record.note = body.note
    record.updated_at = now()
    product.availability = body.status
    product.updated_at = now()
    db.commit()
    return record
