"""Database tables for BEDROCK SUPPLY (products, suppliers, inventory, pricing, quotations, project materials).

New tables only. Existing tables are unchanged.
"""
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (JSON, Boolean, DateTime, Float, ForeignKey, Integer, String,
                        Text, UniqueConstraint)
from sqlalchemy.orm import Mapped, mapped_column

from ..base import Base


def now():
    """UTC timestamp without timezone info (stored as UTC)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class ProductCategory(Base):
    """Extensible product taxonomy: group -> category."""
    __tablename__ = "product_categories"
    slug: Mapped[str] = mapped_column(String(60), primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    group: Mapped[str] = mapped_column(String(60), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    sort: Mapped[int] = mapped_column(Integer, default=0)


class Supplier(Base):
    """A supplier business profile. Verification is set only by an administrator."""
    __tablename__ = "suppliers"
    id: Mapped[int] = mapped_column(primary_key=True)
    owner_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    business_name: Mapped[str] = mapped_column(String(140))
    kind: Mapped[str] = mapped_column(String(40), default="other")
    description: Mapped[str] = mapped_column(Text, default="")
    town: Mapped[str] = mapped_column(String(60), index=True)
    address: Mapped[str] = mapped_column(String(200), default="")
    service_areas: Mapped[list] = mapped_column(JSON, default=list)
    contact_email: Mapped[str] = mapped_column(String(120), default="")
    contact_phone: Mapped[str] = mapped_column(String(40), default="")
    whatsapp: Mapped[str] = mapped_column(String(40), default="")
    website: Mapped[str] = mapped_column(String(300), default="")
    delivery_services: Mapped[str] = mapped_column(Text, default="")
    delivery_options: Mapped[list] = mapped_column(JSON, default=list)
    verification_status: Mapped[str] = mapped_column(String(16), default="unverified")
    verification_note: Mapped[str] = mapped_column(String(200), default="")
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class Product(Base):
    """One product or material line, sold in one unit of measurement at one package size."""
    __tablename__ = "products"
    id: Mapped[int] = mapped_column(primary_key=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"), index=True)
    name: Mapped[str] = mapped_column(String(160), index=True)
    brand: Mapped[str] = mapped_column(String(80), default="", index=True)
    category_slug: Mapped[str] = mapped_column(ForeignKey("product_categories.slug"), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    image_url: Mapped[str] = mapped_column(String(500), default="")
    specs: Mapped[dict] = mapped_column(JSON, default=dict)
    unit: Mapped[str] = mapped_column(String(20), index=True)  # bag, brick, m2, tonne...
    package_size: Mapped[str] = mapped_column(String(60), default="")  # e.g. "50 kg bag", "1.2 m x 2.4 m sheet"
    price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)  # None => Price unavailable
    currency: Mapped[str] = mapped_column(String(4), default="USD")
    availability: Mapped[str] = mapped_column(String(16), default="unknown", index=True)
    last_updated: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    price_status: Mapped[str] = mapped_column(String(24), default="indicative", index=True)
    source: Mapped[str] = mapped_column(String(120), default="supplier_submitted")
    source_url: Mapped[str] = mapped_column(String(400), default="")
    retrieved_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    delivery_options: Mapped[str] = mapped_column(String(300), default="")
    warranty: Mapped[str] = mapped_column(String(200), default="")
    tier: Mapped[Optional[str]] = mapped_column(String(12), nullable=True)  # economy | standard | premium
    min_order_qty: Mapped[Optional[float]] = mapped_column(Float, nullable=True)  # minimum order quantity in product unit
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class InventoryRecord(Base):
    """Stock record kept separate from the product price record."""
    __tablename__ = "inventory_records"
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), primary_key=True)
    quantity_available: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="unknown")
    lead_time_days: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    note: Mapped[str] = mapped_column(String(200), default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class PriceHistory(Base):
    """Historical price observations for a product."""
    __tablename__ = "price_history"
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    currency: Mapped[str] = mapped_column(String(4), default="USD")
    price_status: Mapped[str] = mapped_column(String(24), default="indicative")
    source: Mapped[str] = mapped_column(String(120), default="")
    observed_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    note: Mapped[str] = mapped_column(String(200), default="")


class ExchangeRate(Base):
    """An explicit conversion rate with the time it was retrieved. No rate is invented."""
    __tablename__ = "exchange_rates"
    id: Mapped[int] = mapped_column(primary_key=True)
    base_currency: Mapped[str] = mapped_column(String(4))
    quote_currency: Mapped[str] = mapped_column(String(4))
    rate: Mapped[float] = mapped_column(Float)
    source: Mapped[str] = mapped_column(String(120), default="")
    fetched_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class DataSource(Base):
    """Registry of where product data came from (supplier, CSV, API, feed, manual check)."""
    __tablename__ = "supply_data_sources"
    id: Mapped[int] = mapped_column(primary_key=True)
    supplier_id: Mapped[Optional[int]] = mapped_column(ForeignKey("suppliers.id"), nullable=True)
    kind: Mapped[str] = mapped_column(String(24))
    name: Mapped[str] = mapped_column(String(120))
    url: Mapped[str] = mapped_column(String(400), default="")
    terms_note: Mapped[str] = mapped_column(String(300), default="")
    approved: Mapped[bool] = mapped_column(Boolean, default=False)
    last_retrieved_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class ProjectMaterial(Base):
    """One line on a project's materials list."""
    __tablename__ = "project_materials"
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    requirement_key: Mapped[str] = mapped_column(String(40), default="")  # cement, floor_tiles...
    name: Mapped[str] = mapped_column(String(140))
    category_slug: Mapped[str] = mapped_column(String(60), default="")
    quantity: Mapped[float] = mapped_column(Float, default=0)
    unit: Mapped[str] = mapped_column(String(20), default="unit")
    waste_pct: Mapped[float] = mapped_column(Float, default=0)  # kept separately from quantity
    product_id: Mapped[Optional[int]] = mapped_column(ForeignKey("products.id"), nullable=True)
    unit_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)  # snapshot or user-entered
    currency: Mapped[str] = mapped_column(String(4), default="USD")
    price_status: Mapped[str] = mapped_column(String(24), default="indicative")
    price_source: Mapped[str] = mapped_column(String(120), default="")
    price_updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    origin: Mapped[str] = mapped_column(String(16), default="manual")  # manual | design | ai
    status: Mapped[str] = mapped_column(String(14), default="required")  # required | selected | purchased | delivered
    delivery_status: Mapped[str] = mapped_column(String(14), default="not_ordered")
    notes: Mapped[str] = mapped_column(String(300), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class SavedProduct(Base):
    __tablename__ = "saved_products"
    __table_args__ = (UniqueConstraint("user_id", "product_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class QuotationRequest(Base):
    __tablename__ = "supply_quotation_requests"
    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    project_id: Mapped[Optional[int]] = mapped_column(ForeignKey("projects.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(140))
    delivery_town: Mapped[str] = mapped_column(String(60))
    delivery_location: Mapped[str] = mapped_column(String(200), default="")
    notes: Mapped[str] = mapped_column(Text, default="")
    needed_by: Mapped[str] = mapped_column(String(40), default="")
    status: Mapped[str] = mapped_column(String(12), default="open")  # open | selected | closed
    selected_response_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class QuotationItem(Base):
    __tablename__ = "supply_quotation_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("supply_quotation_requests.id"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    quantity: Mapped[float] = mapped_column(Float)
    unit: Mapped[str] = mapped_column(String(20), default="unit")
    note: Mapped[str] = mapped_column(String(200), default="")


class QuotationResponse(Base):
    """A real offer submitted by a supplier. Never created automatically."""
    __tablename__ = "supply_quotation_responses"
    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("supply_quotation_requests.id"), index=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"), index=True)
    submitted_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    total_amount: Mapped[float] = mapped_column(Float)
    currency: Mapped[str] = mapped_column(String(4), default="USD")
    delivery_cost: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    lead_time_days: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    valid_until: Mapped[str] = mapped_column(String(40), default="")
    notes: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(12), default="submitted")  # submitted | selected | declined | completed
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
