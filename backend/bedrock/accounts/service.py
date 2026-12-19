"""Shared account logic: lazy creation of account records, the /me payload, and the registration flow."""
from sqlalchemy import select
from ..models import ProRole, User
from ..roles import CAT_TO_ROLE as CAT2ROLE
from ..security import hash_password as hash_pw
from .constants import ACCOUNT_TYPES, CAT2TYPE, COUNTRIES, PROVINCES, RESERVED_USERNAMES
from .models import NotificationPrefs, RevokedToken, UserPreferences, UserProfile, UserRole, now
from . import validators as v

def fail(*a, **k): v.fail(*a, **k)

def legacy_types(s, u):
    """Account types for accounts created before this feature (from users.role and pro_roles)."""
    out = ["homeowner"] if u.role == "homeowner" else []
    out += [CAT2TYPE[r.category] for r in s.scalars(select(ProRole).where(ProRole.user_id == u.id)) if r.category in CAT2TYPE]
    return out

def ensure_account(s, u):
    """Create any missing account rows (older accounts have none) and return the profile."""
    p = s.get(UserProfile, u.id)
    if not p: p = UserProfile(user_id=u.id, created_at=now(), comm_methods=["email"]); s.add(p)
    if not s.get(UserPreferences, u.id): s.add(UserPreferences(user_id=u.id))
    if not s.get(NotificationPrefs, u.id): s.add(NotificationPrefs(user_id=u.id))
    if not s.scalars(select(UserRole).where(UserRole.user_id == u.id)).first():
        for t in legacy_types(s, u): s.add(UserRole(user_id=u.id, account_type=t))
    s.flush(); return p

def types_of(s, u): return [r.account_type for r in s.scalars(select(UserRole).where(UserRole.user_id == u.id))]

def primary_role(types):
    """users.role for a set of account types: customers keep 'homeowner' powers; otherwise the first professional type decides."""
    if any(ACCOUNT_TYPES[t]["kind"] == "customer" for t in types): return "homeowner"
    return CAT2ROLE[ACCOUNT_TYPES[types[0]]["category"]]

def display_name(p, u): return p.display_name or (f"{p.first_name} {p.last_name}".strip()) or p.username or u.email.split("@")[0]

def me_payload(s, u, ws):
    p = ensure_account(s, u); s.commit()
    cats = [r.category for r in s.scalars(select(ProRole).where(ProRole.user_id == u.id))]
    return {"id": u.id, "email": u.email, "role": u.role, "username": p.username, "display_name": display_name(p, u),
            "workspace": ws, "can_switch_to": ["customer"] + (["professional"] if cats else []), "account_types": types_of(s, u),
            "status": p.status}

def token_ok(s, payload):
    """Called by app.me() for every request: refuse signed-out tokens and tokens older than the last password change."""
    if payload.get("jti") and s.get(RevokedToken, payload["jti"]): return False
    p = s.get(UserProfile, int(payload["sub"]))
    return not (p and payload.get("tv", 0) < p.tokens_valid_after)

def clean_types(types):
    if not isinstance(types, list) or not types: fail("account_types", "Choose at least one account type.")
    out = []
    for t in types:
        if t not in ACCOUNT_TYPES: fail("account_types", f"'{t}' is not a valid account type.")
        if t not in out: out.append(t)
    return out

def sync_pro_roles(s, u, types):
    """Make pro_roles match the chosen professional types. A role with admin-verified steps is never dropped silently."""
    want = {ACCOUNT_TYPES[t]["category"] for t in types if ACCOUNT_TYPES[t]["kind"] == "professional"}
    have = {r.category: r for r in s.scalars(select(ProRole).where(ProRole.user_id == u.id))}
    for c in want - set(have): s.add(ProRole(user_id=u.id, category=c))  # starts as "registered account" only
    for c, r in have.items():
        if c not in want:
            if r.verified: fail("account_types", f"{c.replace('_', ' ').title()} has verified steps. Contact support to remove it.", 409)
            s.delete(r)

def set_types(s, u, types):
    sync_pro_roles(s, u, types)
    for r in s.scalars(select(UserRole).where(UserRole.user_id == u.id)):
        if r.account_type not in types: s.delete(r)
    have = set(types_of(s, u))
    for t in types:
        if t not in have: s.add(UserRole(user_id=u.id, account_type=t))
    if u.role != "administrator": u.role = primary_role(types)

def register_full(b, s):
    """Extended registration used when the request carries account_types. Everything is saved server-side."""
    r = {}
    r["first_name"] = v.text(60, 1)("first_name", b.first_name); r["last_name"] = v.text(60, 1)("last_name", b.last_name)
    r["username"] = v.username("username", b.username); r["phone"] = v.phone(True)("phone", b.phone)
    r["country"] = v.choice(COUNTRIES)("country", b.country); r["city"] = v.text(80, 1)("city", b.city)
    r["province"] = v.text(60)("province", b.province)
    if r["country"] == "Zimbabwe" and r["province"] not in PROVINCES: fail("province", "Choose your province.")
    if b.confirm_password is not None and b.confirm_password != b.password: fail("confirm_password", "The passwords do not match.")
    if b.accept_terms is not True: fail("accept_terms", "Please accept the Terms and Privacy Policy to continue.")
    types = clean_types(b.account_types)
    if r["username"] in RESERVED_USERNAMES:
        fail("username", "That username is not available.", 409)
    if s.scalar(select(User).where(User.email == b.email.lower())): fail("email", "That email is already registered. Try signing in instead.", 409)
    if s.scalar(select(UserProfile).where(UserProfile.username == r["username"])): fail("username", "That username is taken. Try another.", 409)
    pro_types = [t for t in types if ACCOUNT_TYPES[t]["kind"] == "professional"]
    home = b.workspace if "workspace" in b.model_fields_set else ("professional" if len(pro_types) == len(types) else "customer")
    if home == "professional" and not pro_types: home = "customer"
    u = User(email=b.email.lower(), pw=hash_pw(b.password), role=primary_role(types), home=home); s.add(u); s.flush()
    s.add(UserProfile(user_id=u.id, comm_methods=["email"], terms_accepted_at=now(), display_name=f"{r['first_name']} {r['last_name']}", **r))
    s.add(UserPreferences(user_id=u.id, country=r["country"], region=r["province"])); s.add(NotificationPrefs(user_id=u.id))
    set_types(s, u, types); s.commit()
    kind = "professional" if home == "professional" else "customer"
    return {"id": u.id, "role": u.role, "workspace": u.home, "username": r["username"], "account_types": types,
            "onboarding": kind, "next": f"onboarding.html?kind={kind}"}
