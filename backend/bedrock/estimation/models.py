"""Saved preliminary estimates. The full line-item breakdown is stored for audit."""
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from ..base import Base


def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Estimate(Base):
    __tablename__ = "estimates"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    project_id: Mapped[Optional[int]] = mapped_column(ForeignKey("projects.id"), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(140), default="Preliminary estimate")
    town: Mapped[str] = mapped_column(String(60), default="Harare")
    floor_area_m2: Mapped[float] = mapped_column(default=0.0)
    quality: Mapped[str] = mapped_column(String(12), default="standard")
    currency: Mapped[str] = mapped_column(String(4), default="USD")
    inputs: Mapped[dict] = mapped_column(JSON, default=dict)
    result: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
