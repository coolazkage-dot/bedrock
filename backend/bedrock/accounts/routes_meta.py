"""GET /meta/options: the fixed lists the pages need (public, no sign-in). One source of truth: constants.py."""
from fastapi import APIRouter
from . import constants as c

router = APIRouter(tags=["meta"])

@router.get("/meta/options")
def options():
    return {"account_types": [{"key": k, **v} for k, v in c.ACCOUNT_TYPES.items()], "provinces": c.PROVINCES, "countries": c.COUNTRIES,
            "timezones": c.TIMEZONES, "languages": c.LANGUAGES, "currencies": c.CURRENCIES, "units": c.UNITS, "themes": c.THEMES,
            "accents": c.ACCENTS, "densities": c.DENSITIES, "visibility": c.VISIBILITY, "comm_methods": c.COMM_METHODS,
            "availability": c.AVAILABILITY, "business_types": c.BUSINESS_TYPES, "services": c.SERVICES,
            "notification_keys": c.NOTIFICATION_KEYS, "support_kinds": c.SUPPORT_KINDS}
