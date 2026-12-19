"""Profile and role endpoints: GET/PATCH /users/profile, GET/PUT /users/roles, GET /users/public/{username}."""
from typing import Optional
from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from .deps import ProRole, User, bearer, db, me
from . import validators as v
from .constants import ACCOUNT_TYPES, COMM_METHODS, COUNTRIES, PROVINCES, RESERVED_USERNAMES, CAT_LABELS
from .models import ProfessionalProfile, UserPreferences, UserProfile
from .service import clean_types, display_name, ensure_account, set_types, types_of

router = APIRouter(tags=["profile"])
RULES = {"first_name": v.text(60, 1), "last_name": v.text(60, 1), "display_name": v.text(80), "username": v.username, "phone": v.phone(),
         "country": v.choice(COUNTRIES), "province": v.text(60), "city": v.text(80), "bio": v.text(600), "avatar": v.image(120_000),
         "comm_methods": v.strings(4, 12, COMM_METHODS)}

def profile_out(s, u, p):
    return {"id": u.id, "email": u.email, "username": p.username, "first_name": p.first_name, "last_name": p.last_name,
            "display_name": display_name(p, u), "phone": p.phone, "country": p.country, "province": p.province, "city": p.city, "bio": p.bio,
            "avatar": p.avatar, "comm_methods": p.comm_methods or [], "account_types": types_of(s, u), "status": p.status,
            "created_at": p.created_at.isoformat() + "Z"}

@router.get("/users/profile")
def get_profile(u: User = Depends(me), s: Session = Depends(db)):
    p = ensure_account(s, u); s.commit(); return profile_out(s, u, p)

@router.patch("/users/profile")
def patch_profile(body: dict = Body(...), u: User = Depends(me), s: Session = Depends(db)):
    p = ensure_account(s, u)
    if isinstance(body.get("username"), str):  # check the username BEFORE it is set, so the database never sees a clash
        name = v.username("username", body["username"])
        if name in RESERVED_USERNAMES: v.fail("username", "That username is not available.", 409)
        if s.scalar(select(UserProfile).where(UserProfile.username == name, UserProfile.user_id != u.id)): v.fail("username", "That username is taken. Try another.", 409)
    v.apply_patch(p, body, RULES)
    if p.country == "Zimbabwe" and p.province and p.province not in PROVINCES: s.rollback(); v.fail("province", "Choose a Zimbabwe province from the list.")
    if "first_name" in body or "last_name" in body:
        if not body.get("display_name") and "display_name" not in body: p.display_name = f"{p.first_name} {p.last_name}".strip()
    s.commit(); return profile_out(s, u, p)

def roles_out(s, u):
    return {"selected": types_of(s, u), "available": [{"key": k, "label": d["label"], "kind": d["kind"], "hint": d["hint"]} for k, d in ACCOUNT_TYPES.items()]}

@router.get("/users/roles")
def get_roles(u: User = Depends(me), s: Session = Depends(db)):
    ensure_account(s, u); s.commit(); return roles_out(s, u)

@router.put("/users/roles")
def put_roles(body: dict = Body(...), u: User = Depends(me), s: Session = Depends(db)):
    """Replace the set of account types. Professional types create a pro_roles row (unverified); removing one with verified steps is refused."""
    if u.role == "administrator": raise HTTPException(403, "Administrator accounts cannot change account types here.")
    ensure_account(s, u); set_types(s, u, clean_types(body.get("account_types"))); s.commit(); return roles_out(s, u)

def viewer(c=Depends(bearer), s: Session = Depends(db)) -> Optional[User]:
    try: return me(c, s)
    except HTTPException: return None

@router.get("/users/public/{username}")
def public_profile(username: str, w: Optional[User] = Depends(viewer), s: Session = Depends(db)):
    """What another person may see. Honours the privacy settings; a private profile looks like it does not exist."""
    p = s.scalar(select(UserProfile).where(UserProfile.username == username.lower()))
    u = s.get(User, p.user_id) if p else None
    if not p or not u: raise HTTPException(404, "Profile not found.")
    pr = s.get(UserPreferences, u.id) or UserPreferences(user_id=u.id)
    mine = w is not None and w.id == u.id
    ok = lambda level: mine or level == "public" or (level == "members" and w is not None)
    if not ok(pr.profile_visibility): raise HTTPException(404, "Profile not found.")
    out = {"username": p.username, "display_name": display_name(p, u), "city": p.city, "province": p.province, "country": p.country, "bio": p.bio, "avatar": p.avatar}
    if mine or pr.show_email: out["email"] = u.email
    if mine or pr.show_phone: out["phone"] = p.phone
    roles = list(s.scalars(select(ProRole).where(ProRole.user_id == u.id)))
    if roles:
        pp = s.get(ProfessionalProfile, u.id)
        out["professional"] = {"categories": [{"label": CAT_LABELS.get(r.category, r.category), "verified_steps": [x for x in r.verified.split(",") if x]} for r in roles],
                               "business_name": pp.business_name if pp else "", "services": pp.services if pp else [], "service_areas": pp.service_areas if pp else [],
                               "availability": pp.availability if pp else "accepting",
                               "portfolio": (pp.portfolio if pp and ok(pr.portfolio_visibility) else [])}
    return out
