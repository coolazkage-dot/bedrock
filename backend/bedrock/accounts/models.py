"""New tables for the account system. They are ADDED beside the existing tables; the `users` table is not changed,
so existing accounts keep working. Missing rows for older accounts are created on first use (see service.ensure_account)."""
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from ..base import Base

def now(): return datetime.now(timezone.utc).replace(tzinfo=None)  # stored as UTC

class UserProfile(Base):
    __tablename__ = "user_profiles"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    username: Mapped[Optional[str]] = mapped_column(String(30), unique=True, index=True, nullable=True)  # stored lower-case
    first_name: Mapped[str] = mapped_column(String(60), default="")
    last_name: Mapped[str] = mapped_column(String(60), default="")
    display_name: Mapped[str] = mapped_column(String(80), default="")
    phone: Mapped[str] = mapped_column(String(25), default="")
    country: Mapped[str] = mapped_column(String(60), default="Zimbabwe")
    province: Mapped[str] = mapped_column(String(60), default="")
    city: Mapped[str] = mapped_column(String(80), default="")
    bio: Mapped[str] = mapped_column(Text, default="")
    avatar: Mapped[str] = mapped_column(Text, default="")  # small data-URL image (browser shrinks it before upload)
    comm_methods: Mapped[list] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(24), default="active")  # active | deletion_requested
    deletion_requested_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    terms_accepted_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    tokens_valid_after: Mapped[float] = mapped_column(Float, default=0.0)  # sign-in tokens issued before this are refused
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)

class UserRole(Base):  # every account type the person chose (14 possible). Professional ones are mirrored in ProRole.
    __tablename__ = "user_roles"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    account_type: Mapped[str] = mapped_column(String(32), primary_key=True)
    added_at: Mapped[datetime] = mapped_column(DateTime, default=now)

class UserPreferences(Base):
    __tablename__ = "user_preferences"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    language: Mapped[str] = mapped_column(String(5), default="en")
    country: Mapped[str] = mapped_column(String(60), default="Zimbabwe")
    region: Mapped[str] = mapped_column(String(60), default="")
    timezone: Mapped[str] = mapped_column(String(40), default="Africa/Harare")
    currency: Mapped[str] = mapped_column(String(4), default="USD")
    units: Mapped[str] = mapped_column(String(10), default="metric")
    theme: Mapped[str] = mapped_column(String(8), default="system")
    accent: Mapped[str] = mapped_column(String(12), default="turquoise")
    density: Mapped[str] = mapped_column(String(12), default="comfortable")
    reduced_motion: Mapped[bool] = mapped_column(Boolean, default=False)
    profile_visibility: Mapped[str] = mapped_column(String(8), default="public")
    portfolio_visibility: Mapped[str] = mapped_column(String(8), default="public")
    show_email: Mapped[bool] = mapped_column(Boolean, default=False)
    show_phone: Mapped[bool] = mapped_column(Boolean, default=False)

class NotificationPrefs(Base):
    __tablename__ = "notification_prefs"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    project_updates: Mapped[bool] = mapped_column(Boolean, default=True)
    new_enquiries: Mapped[bool] = mapped_column(Boolean, default=True)
    quotations: Mapped[bool] = mapped_column(Boolean, default=True)
    messages: Mapped[bool] = mapped_column(Boolean, default=True)
    milestones: Mapped[bool] = mapped_column(Boolean, default=True)
    land_updates: Mapped[bool] = mapped_column(Boolean, default=True)
    maintenance: Mapped[bool] = mapped_column(Boolean, default=True)
    marketing: Mapped[bool] = mapped_column(Boolean, default=False)

class ProfessionalProfile(Base):  # what the person SUBMITTED. Verification lives in ProRole.verified and is set only by an administrator.
    __tablename__ = "professional_profiles"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    business_name: Mapped[str] = mapped_column(String(120), default="")
    business_type: Mapped[str] = mapped_column(String(14), default="individual")
    business_registration_no: Mapped[str] = mapped_column(String(60), default="")
    website: Mapped[str] = mapped_column(String(300), default="")
    registration_body: Mapped[str] = mapped_column(String(120), default="")
    registration_number: Mapped[str] = mapped_column(String(60), default="")
    experience_years: Mapped[Optional[int]] = mapped_column(nullable=True)
    qualifications: Mapped[list] = mapped_column(JSON, default=list)   # [{title, institution, year}]
    specialisations: Mapped[list] = mapped_column(JSON, default=list)
    services: Mapped[list] = mapped_column(JSON, default=list)
    service_areas: Mapped[list] = mapped_column(JSON, default=list)
    portfolio: Mapped[list] = mapped_column(JSON, default=list)        # [{title, description, url, image}]
    availability: Mapped[str] = mapped_column(String(14), default="accepting")
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now)

class OnboardingAnswer(Base):
    __tablename__ = "onboarding_answers"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    kind: Mapped[str] = mapped_column(String(14), primary_key=True)  # customer | professional
    data: Mapped[dict] = mapped_column(JSON, default=dict)
    step: Mapped[int] = mapped_column(default=0)
    completed: Mapped[bool] = mapped_column(Boolean, default=False)
    skipped: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now)

class RevokedToken(Base):  # a token that was signed out with POST /auth/logout
    __tablename__ = "revoked_tokens"
    jti: Mapped[str] = mapped_column(String(32), primary_key=True)
    revoked_at: Mapped[datetime] = mapped_column(DateTime, default=now)

class SupportMessage(Base):
    __tablename__ = "support_messages"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    kind: Mapped[str] = mapped_column(String(10))  # contact | problem | feedback
    subject: Mapped[str] = mapped_column(String(140), default="")
    message: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)

class PasswordReset(Base):  # only a hash of the emailed token is stored
    __tablename__ = "password_resets"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    used: Mapped[bool] = mapped_column(Boolean, default=False)
