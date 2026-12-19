"""Public professional directory built from real account and profile records.

Honesty rules:
- Only steps marked by a BEDROCK administrator in `pro_roles.verified` appear as verified.
- Nothing is invented: missing profile fields stay empty.
- Privacy settings (profile_visibility, portfolio_visibility, show_email, show_phone) are respected.
"""
from typing import Optional

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..accounts.constants import ACCOUNT_TYPES, AVAILABILITY, CAT_LABELS
from ..accounts.models import ProfessionalProfile, UserPreferences, UserProfile
from ..accounts.service import display_name
from ..models import ProRole, User
from .constants import CATEGORY_LABELS, SPECIALISATIONS


def _prefs(db, user_id):
    return db.get(UserPreferences, user_id)


def _can_view(prefs, viewer, owner_id, level_field="profile_visibility"):
    if viewer is not None and viewer.id == owner_id:
        return True
    level = getattr(prefs, level_field, "public") if prefs else "public"
    if level == "public":
        return True
    if level == "members" and viewer is not None:
        return True
    return False


def professional_out(db: Session, user: User, profile: UserProfile, pro_profile: Optional[ProfessionalProfile],
                     roles: list[ProRole], viewer: Optional[User] = None) -> dict:
    prefs = _prefs(db, user.id)
    owner = viewer is not None and (viewer.id == user.id or viewer.role == "administrator")
    categories = []
    for role in roles:
        steps = [s for s in (role.verified or "").split(",") if s]
        categories.append({
            "category": role.category,
            "label": CATEGORY_LABELS.get(role.category, CAT_LABELS.get(role.category, role.category)),
            "verified_steps": steps,
            "verified": bool(steps),
            "verification_note": "Only steps recorded by a BEDROCK administrator appear here.",
        })
    verified_steps = sorted({s for c in categories for s in c["verified_steps"]})
    pp = pro_profile
    portfolio_ok = owner or _can_view(prefs, viewer, user.id, "portfolio_visibility")
    out = {
        "user_id": user.id,
        "username": profile.username,
        "display_name": display_name(profile, user),
        "city": profile.city, "province": profile.province, "country": profile.country,
        "bio": profile.bio, "avatar": profile.avatar,
        "categories": categories,
        "verified_steps": verified_steps,
        "verified": bool(verified_steps),
        "verification_label": ("Some steps verified by a BEDROCK administrator" if verified_steps else "Registered account only — no verification steps recorded"),
        "business_name": pp.business_name if pp else "",
        "business_type": pp.business_type if pp else "individual",
        "experience_years": pp.experience_years if pp else None,
        "qualifications": pp.qualifications if pp else [],
        "specialisations": pp.specialisations if pp else [],
        "services": pp.services if pp else [],
        "service_areas": pp.service_areas if pp else [],
        "availability": pp.availability if pp else "accepting",
        "portfolio": (pp.portfolio if pp and portfolio_ok else []),
        "portfolio_restricted": bool(pp and pp.portfolio and not portfolio_ok),
        "website": pp.website if pp else "",
        "note": "Registered account details are self-submitted. Only recorded verification steps are checked.",
    }
    if owner or (prefs and prefs.show_email):
        out["email"] = user.email
    if owner or (prefs and prefs.show_phone):
        out["phone"] = profile.phone
    return out


def _load_rows(db: Session):
    profiles = {p.user_id: p for p in db.scalars(select(UserProfile))}
    pros = {p.user_id: p for p in db.scalars(select(ProfessionalProfile))}
    users = {u.id: u for u in db.scalars(select(User))}
    roles = {}
    for r in db.scalars(select(ProRole)):
        roles.setdefault(r.user_id, []).append(r)
    return users, profiles, pros, roles


def discover(db: Session, category: Optional[str] = None, town: Optional[str] = None,
             specialisation: Optional[str] = None, verified_only: bool = False,
             q: Optional[str] = None, availability: Optional[str] = None,
             viewer: Optional[User] = None) -> list[dict]:
    users, profiles, pros, roles = _load_rows(db)
    results = []
    for user_id, user_roles in roles.items():
        user = users.get(user_id)
        profile = profiles.get(user_id)
        if not user or not profile or profile.status != "active":
            continue
        if not _can_view(_prefs(db, user_id), viewer, user_id, "profile_visibility"):
            continue
        if category and not any(r.category == category for r in user_roles):
            continue
        if verified_only and not any((r.verified or "").strip() for r in user_roles):
            continue
        pp = pros.get(user_id)
        out = professional_out(db, user, profile, pp, user_roles, viewer)
        if town:
            areas = [a.lower() for a in (out["service_areas"] or [])]
            if town.lower() not in areas and (profile.city or "").lower() != town.lower():
                continue
        if specialisation:
            wanted = specialisation.lower()
            if not any(wanted in s.lower() for s in out["specialisations"]):
                continue
        if availability and out["availability"] != availability:
            continue
        if q:
            haystack = " ".join([out["display_name"] or "", out["business_name"] or "", out["bio"] or "",
                                 out["city"] or "", " ".join(out["specialisations"]),
                                 " ".join(out["services"])]).lower()
            if q.lower() not in haystack:
                continue
        results.append(out)
    results.sort(key=lambda x: (-len(x["verified_steps"]), not x["verified"],
                                (x["display_name"] or "").lower()))
    return results


def get_professional(db: Session, user_id: int, viewer: Optional[User] = None) -> dict:
    user = db.get(User, user_id)
    profile = db.get(UserProfile, user_id)
    roles = list(db.scalars(select(ProRole).where(ProRole.user_id == user_id)))
    if not user or not profile or not roles:
        raise HTTPException(404, "Professional not found.")
    if not _can_view(_prefs(db, user_id), viewer, user_id, "profile_visibility"):
        raise HTTPException(404, "Professional not found.")
    return professional_out(db, user, profile, db.get(ProfessionalProfile, user_id), roles, viewer)


def meta() -> dict:
    return {
        "categories": [{"value": k, "label": CATEGORY_LABELS.get(k, v["label"])} for k, v in ACCOUNT_TYPES.items() if v["kind"] == "professional"],
        "specialisations": SPECIALISATIONS,
        "availability": list(AVAILABILITY),
        "note": "Verification steps are recorded only by BEDROCK administrators after checking evidence.",
    }
