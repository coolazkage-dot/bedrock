"""Conceptual cost estimate. SAMPLE demo rates, not verified market prices."""
from fastapi import HTTPException

from .schemas import EstimateIn
from .towns import TOWN_FACTORS

RATE_PER_M2 = {"basic": 420, "standard": 620, "premium": 880}
POOL_COST = 13000
SOLAR_COST = 3200
CONTINGENCY = 0.1


def estimate(request: EstimateIn):
    if request.town not in TOWN_FACTORS:
        raise HTTPException(422, f"Unknown town. Choose one of: {', '.join(TOWN_FACTORS)}")
    base = request.floor_area_m2 * RATE_PER_M2[request.quality] * TOWN_FACTORS[request.town]
    extras = (POOL_COST if request.pool else 0) + (SOLAR_COST if request.solar else 0)
    total = base + extras
    return {
        "base": round(base),
        "extras": extras,
        "contingency": round(total * CONTINGENCY),
        "total": round(total * (1 + CONTINGENCY)),
        "label": "Conceptual estimate using SAMPLE rates. Not a Bill of Quantities and not a budget guarantee.",
    }
