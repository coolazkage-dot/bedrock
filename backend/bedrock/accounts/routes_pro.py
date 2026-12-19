"""Professional profile and onboarding endpoints.
Submitted details (this file) are kept apart from verification (set only by an administrator in pro_roles.verified)."""
import json
from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from .deps import ProRole, User, VERIFY, db, me
from . import validators as v
from .constants import AVAILABILITY, BUSINESS_TYPES, CAT_LABELS, ONBOARDING_KINDS
from .models import OnboardingAnswer, ProfessionalProfile, now
from .service import ensure_account, types_of
from .constants import ACCOUNT_TYPES

router = APIRouter(tags=["professional"])
RULES = {"business_name": v.text(120), "business_type": v.choice(BUSINESS_TYPES), "business_registration_no": v.text(60), "website": v.url(300),
         "registration_body": v.text(120), "registration_number": v.text(60), "experience_years": v.integer(0, 70),
         "qualifications": v.objects(20, {"title": v.text(120, 1), "institution": v.text(120), "year": v.integer(1950, 2100)}),
         "specialisations": v.strings(20, 60), "services": v.strings(30, 60), "service_areas": v.strings(30, 60),
         "portfolio": v.objects(12, {"title": v.text(80, 1), "description": v.text(400), "url": v.url(300), "image": v.image(250_000)}),
         "availability": v.choice(AVAILABILITY)}
# editing submitted details invalidates the matching verified step (the administrator must check the new evidence)
RESETS = {"registration": ("registration_body", "registration_number"), "qualifications": ("qualifications",), "portfolio": ("portfolio",),
          "business": ("business_name", "business_type", "business_registration_no")}

def pro_rows(s, u): return list(s.scalars(select(ProRole).where(ProRole.user_id == u.id)))

def need_pro(s, u):
    rows = pro_rows(s, u)
    if not rows: raise HTTPException(403, "Add a professional account type first (Settings, Account, Manage account roles).")
    return rows

def get_pp(s, u):
    pp = s.get(ProfessionalProfile, u.id)
    if not pp: pp = ProfessionalProfile(user_id=u.id); s.add(pp); s.flush()
    return pp

def out(s, u, rows, pp, reset=()):
    submitted = {"identity": False, "business": bool(pp.business_name or pp.business_registration_no), "qualifications": bool(pp.qualifications),
                 "registration": bool(pp.registration_body or pp.registration_number), "portfolio": bool(pp.portfolio)}
    ver = []
    for r in rows:
        done = [x for x in r.verified.split(",") if x]
        steps = {k: ("verified" if k in done else "submitted" if submitted[k] else "not_submitted") for k in VERIFY}
        ver.append({"category": r.category, "label": CAT_LABELS.get(r.category, r.category), "status": ["registered account"] + done, "steps": steps})
    return {"profile": {k: getattr(pp, k) for k in RULES}, "verification": ver, "reset_verification": list(reset),
            "note": "Details you submit are not checked automatically. A step shows 'verified' only after a BEDROCK administrator has checked evidence."}

@router.get("/users/professional-profile")
def get_pro(u: User = Depends(me), s: Session = Depends(db)):
    rows = need_pro(s, u); pp = get_pp(s, u); s.commit(); return out(s, u, rows, pp)

@router.patch("/users/professional-profile")
def patch_pro(body: dict = Body(...), u: User = Depends(me), s: Session = Depends(db)):
    rows = need_pro(s, u); pp = get_pp(s, u)
    changed = v.apply_patch(pp, body, RULES); pp.updated_at = now(); reset = []
    for step, fields in RESETS.items():
        if any(f in changed for f in fields):
            for r in rows:
                have = [x for x in r.verified.split(",") if x]
                if step in have: r.verified = ",".join(x for x in have if x != step); reset.append(step)
    s.commit(); return out(s, u, rows, pp, sorted(set(reset)))

# ---------------- onboarding
def ob_state(row):
    return "done" if row and row.completed else "skipped" if row and row.skipped else "started" if row else "pending"

@router.get("/users/onboarding")
def onboarding_summary(u: User = Depends(me), s: Session = Depends(db)):
    ensure_account(s, u); s.commit()
    types = types_of(s, u); rows = {r.kind: r for r in s.scalars(select(OnboardingAnswer).where(OnboardingAnswer.user_id == u.id))}
    has = {"customer": any(ACCOUNT_TYPES[t]["kind"] == "customer" for t in types), "professional": bool(pro_rows(s, u))}
    return {k: (ob_state(rows.get(k)) if has[k] else "not_applicable") for k in ONBOARDING_KINDS}

def check_kind(s, u, kind):
    if kind not in ONBOARDING_KINDS: raise HTTPException(404, "Unknown onboarding type.")
    if kind == "professional": need_pro(s, u)

@router.get("/users/onboarding/{kind}")
def get_onboarding(kind: str, u: User = Depends(me), s: Session = Depends(db)):
    check_kind(s, u, kind); r = s.get(OnboardingAnswer, (u.id, kind))
    return {"kind": kind, "state": ob_state(r), "data": r.data if r else {}, "step": r.step if r else 0}

@router.put("/users/onboarding/{kind}")
def put_onboarding(kind: str, body: dict = Body(...), u: User = Depends(me), s: Session = Depends(db)):
    """Save progress. `data` is merged into what is already stored, so each step can be saved on its own."""
    check_kind(s, u, kind); data = body.get("data", {})
    if not isinstance(data, dict) or any(not isinstance(k, str) or len(k) > 40 for k in data): v.fail("data", "Answers must be an object.")
    r = s.get(OnboardingAnswer, (u.id, kind))
    if not r: r = OnboardingAnswer(user_id=u.id, kind=kind, data={}); s.add(r)
    merged = {**(r.data or {}), **data}
    if len(json.dumps(merged)) > 8000: v.fail("data", "Answers are too long.")
    r.data = merged; r.step = v.integer(0, 20, False)("step", body.get("step", r.step or 0))
    r.completed = bool(body.get("completed", r.completed)); r.skipped = bool(body.get("skipped", r.skipped)) and not r.completed
    r.updated_at = now(); s.commit()
    return {"kind": kind, "state": ob_state(r), "data": r.data, "step": r.step}
