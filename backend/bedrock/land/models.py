"""Tables for land and property details, documents and the verification timeline.

These are new tables keyed by `listings.id`. The existing `listings` table keeps its
old columns; extra columns are added by bedrock.migrate on start-up.
"""
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..base import Base


def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class LandDetail(Base):
    """Extra facts about a listing. Unknown values stay 'unknown'; nothing is invented."""
    __tablename__ = "land_details"
    listing_id: Mapped[int] = mapped_column(ForeignKey("listings.id"), primary_key=True)
    category: Mapped[str] = mapped_column(String(24), default="residential", index=True)
    province: Mapped[str] = mapped_column(String(60), default="", index=True)
    neighbourhood: Mapped[str] = mapped_column(String(80), default="", index=True)
    currency: Mapped[str] = mapped_column(String(4), default="USD")
    road_access: Mapped[str] = mapped_column(String(24), default="unknown")
    road_notes: Mapped[str] = mapped_column(String(300), default="")
    water: Mapped[str] = mapped_column(String(24), default="unknown")
    water_notes: Mapped[str] = mapped_column(String(300), default="")
    electricity: Mapped[str] = mapped_column(String(24), default="unknown")
    electricity_notes: Mapped[str] = mapped_column(String(300), default="")
    sewer: Mapped[str] = mapped_column(String(24), default="unknown")
    drainage_notes: Mapped[str] = mapped_column(String(300), default="")
    environmental_notes: Mapped[str] = mapped_column(Text, default="")
    zoning: Mapped[str] = mapped_column(String(120), default="")
    zoning_source: Mapped[str] = mapped_column(String(200), default="")
    seller_name: Mapped[str] = mapped_column(String(120), default="")
    seller_type: Mapped[str] = mapped_column(String(24), default="owner")  # owner | agent | developer | other
    nearby_infrastructure: Mapped[list] = mapped_column(JSON, default=list)  # [{name, kind, distance_km?, notes?}]
    photos: Mapped[list] = mapped_column(JSON, default=list)  # [{url, caption}]
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class ListingDocument(Base):
    """A document attached to a listing. Uploading a document does NOT verify anything."""
    __tablename__ = "listing_documents"
    id: Mapped[int] = mapped_column(primary_key=True)
    listing_id: Mapped[int] = mapped_column(ForeignKey("listings.id"), index=True)
    title: Mapped[str] = mapped_column(String(140))
    kind: Mapped[str] = mapped_column(String(40), default="other")  # title_deed | survey_diagram | zoning_certificate | rates_clearance | agent_mandate | other
    url: Mapped[str] = mapped_column(String(500), default="")
    note: Mapped[str] = mapped_column(String(300), default="")
    uploaded_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    is_public: Mapped[bool] = mapped_column(Boolean, default=True)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class ListingVerificationEvent(Base):
    """One recorded verification action: what was checked, by whom, when, against what evidence."""
    __tablename__ = "listing_verification_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    listing_id: Mapped[int] = mapped_column(ForeignKey("listings.id"), index=True)
    status: Mapped[str] = mapped_column(String(32))
    what_checked: Mapped[str] = mapped_column(Text, default="")
    scope: Mapped[str] = mapped_column(Text, default="")
    evidence: Mapped[str] = mapped_column(Text, default="")
    checked_by_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    checked_by_name: Mapped[str] = mapped_column(String(120), default="")
    checked_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    note: Mapped[str] = mapped_column(String(300), default="")
