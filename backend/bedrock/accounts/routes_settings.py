"""Settings endpoints: GET/PATCH /users/preferences (general, appearance, privacy) and /users/notifications."""
from fastapi import APIRouter, Body, Depends
from sqlalchemy.orm import Session
from .deps import User, db, me
from . import validators as v
from .constants import ACCENTS, COUNTRIES, CURRENCIES, DENSITIES, LANGUAGES, NOTIFICATION_KEYS, THEMES, TIMEZONES, UNITS, VISIBILITY
from .models import NotificationPrefs, UserPreferences
from .service import ensure_account

router = APIRouter(tags=["settings"])

def language(f, x):
    for l in LANGUAGES:
        if l["code"] == x:
            if not l["available"]: v.fail(f, f"{l['label']} is coming soon. English is the only language available now.")
            return x
    v.fail(f, "Unknown language.")

PREF_RULES = {"language": language, "country": v.choice(COUNTRIES), "region": v.text(60), "timezone": v.choice(TIMEZONES), "currency": v.choice(CURRENCIES),
              "units": v.choice(UNITS), "theme": v.choice(THEMES), "accent": v.choice(ACCENTS), "density": v.choice(DENSITIES), "reduced_motion": v.boolean,
              "profile_visibility": v.choice(VISIBILITY), "portfolio_visibility": v.choice(VISIBILITY), "show_email": v.boolean, "show_phone": v.boolean}
NOTE_RULES = {k: v.boolean for k in NOTIFICATION_KEYS}

def read(row, keys): return {k: getattr(row, k) for k in keys}

@router.get("/users/preferences")
def get_prefs(u: User = Depends(me), s: Session = Depends(db)):
    ensure_account(s, u); s.commit(); return read(s.get(UserPreferences, u.id), PREF_RULES)

@router.patch("/users/preferences")
def patch_prefs(body: dict = Body(...), u: User = Depends(me), s: Session = Depends(db)):
    ensure_account(s, u); row = s.get(UserPreferences, u.id); v.apply_patch(row, body, PREF_RULES); s.commit(); return read(row, PREF_RULES)

@router.get("/users/notifications")
def get_notes(u: User = Depends(me), s: Session = Depends(db)):
    ensure_account(s, u); s.commit(); return read(s.get(NotificationPrefs, u.id), NOTE_RULES)

@router.patch("/users/notifications")
def patch_notes(body: dict = Body(...), u: User = Depends(me), s: Session = Depends(db)):
    ensure_account(s, u); row = s.get(NotificationPrefs, u.id); v.apply_patch(row, body, NOTE_RULES); s.commit(); return read(row, NOTE_RULES)
