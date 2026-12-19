"""Database tables."""
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


def utcnow_naive():
    """UTC timestamp stored without tzinfo for compatibility with existing columns."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    pw: Mapped[str]
    role: Mapped[str] = mapped_column(String(32))
    home: Mapped[str] = mapped_column(String(12), default="customer")  # workspace used at sign-in


class Project(Base):
    __tablename__ = "projects"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    town: Mapped[str] = mapped_column(String(60))
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))


class Member(Base):
    __tablename__ = "project_members"
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)


class Listing(Base):
    __tablename__ = "listings"
    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    title: Mapped[str] = mapped_column(String(140))
    kind: Mapped[str] = mapped_column(String(10), index=True)
    town: Mapped[str] = mapped_column(String(60), index=True)
    address: Mapped[str] = mapped_column(String(200), default="")
    lat: Mapped[float] = mapped_column(Float)
    lng: Mapped[float] = mapped_column(Float)
    price_usd: Mapped[float] = mapped_column(Float, index=True)
    size_m2: Mapped[float] = mapped_column(Float)
    bedrooms: Mapped[Optional[int]] = mapped_column(nullable=True)
    description: Mapped[str] = mapped_column(Text, default="")
    contact: Mapped[str] = mapped_column(String(120))
    # Set only by an administrator after checking title deeds / agent.
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    # Land Intelligence additions (extra columns; see bedrock.migrate for older databases).
    status: Mapped[str] = mapped_column(String(32), default="unverified")
    category: Mapped[str] = mapped_column(String(24), default="residential")
    province: Mapped[str] = mapped_column(String(60), default="")
    neighbourhood: Mapped[str] = mapped_column(String(80), default="")
    currency: Mapped[str] = mapped_column(String(4), default="USD")
    verified_scope: Mapped[str] = mapped_column(Text, default="")
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    verified_by: Mapped[str] = mapped_column(String(120), default="")


class SupplierEnquiry(Base):
    """Customer enquiry to a supplier about a product. No automatic replies are created."""
    __tablename__ = "supply_enquiries"
    id: Mapped[int] = mapped_column(primary_key=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"), index=True)
    product_id: Mapped[Optional[int]] = mapped_column(ForeignKey("products.id"), nullable=True)
    customer_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    name: Mapped[str] = mapped_column(String(100), default="")
    email: Mapped[str] = mapped_column(String(120), default="")
    phone: Mapped[str] = mapped_column(String(40), default="")
    quantity: Mapped[str] = mapped_column(String(60), default="")
    message: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(12), default="open")  # open | replied | closed
    reply: Mapped[str] = mapped_column(Text, default="")
    replied_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow_naive)


class SupplierReview(Base):
    """Supplier rating from a genuine completed transaction (a fulfilled selected quotation)."""
    __tablename__ = "supplier_reviews"
    id: Mapped[int] = mapped_column(primary_key=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"), index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    quotation_response_id: Mapped[int] = mapped_column(ForeignKey("supply_quotation_responses.id"), unique=True)
    rating: Mapped[int] = mapped_column()
    comment: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow_naive)


class SupplierVerificationEvent(Base):
    """Record of a supplier verification action: what was checked, by whom, when, against what evidence."""
    __tablename__ = "supplier_verification_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"), index=True)
    status: Mapped[str] = mapped_column(String(16))
    what_checked: Mapped[str] = mapped_column(Text, default="")
    evidence: Mapped[str] = mapped_column(Text, default="")
    checked_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    checked_by_name: Mapped[str] = mapped_column(String(120), default="")
    checked_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow_naive)
    note: Mapped[str] = mapped_column(String(200), default="")


class ProRole(Base):
    """A user may hold several professional categories, each verified separately."""
    __tablename__ = "pro_roles"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    category: Mapped[str] = mapped_column(String(24), primary_key=True)
    # Comma-separated VERIFICATION_STEPS, set only by an administrator.
    verified: Mapped[str] = mapped_column(String(120), default="")


class Enquiry(Base):
    __tablename__ = "enquiries"
    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    category: Mapped[str] = mapped_column(String(24))
    to_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    kind: Mapped[str] = mapped_column(String(12))
    message: Mapped[str] = mapped_column(Text)


class Quote(Base):
    __tablename__ = "quotes"
    id: Mapped[int] = mapped_column(primary_key=True)
    enquiry_id: Mapped[int] = mapped_column(ForeignKey("enquiries.id"))
    pro_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    amount_usd: Mapped[float] = mapped_column(Float)
    note: Mapped[str] = mapped_column(Text, default="")
