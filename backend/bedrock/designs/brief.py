"""Rule-based architectural brief reader (DEMO MODE: keyword matching, not a language model).

It turns a plain-language design request into a structured brief. Every value comes
from the words in the request or from a documented default in DEFAULTS.
"""
import re

WORD_NUMBERS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8}
TOWNS = ["Harare", "Bulawayo", "Mutare", "Gweru", "Masvingo", "Kwekwe", "Chinhoyi", "Marondera",
         "Binduna", "Bindura", "Victoria Falls", "Kariba", "Gwanda", "Beitbridge"]

DEFAULTS = {
    "bedrooms": 3, "bathrooms": 2, "garage": 0, "town": "Harare", "quality": "standard",
    "style": "contemporary", "roof_preference": "gable", "walls_preference": "bricks",
}
LABEL = "Rule-based brief parsing (DEMO MODE, not a language model). Values marked as defaults were not stated in the request."


def _count_before(text, keyword, fallback):
    match = re.search(r"(\d+|one|two|three|four|five|six|seven|eight)[- ]" + keyword, text)
    if not match:
        return fallback
    token = match.group(1)
    return WORD_NUMBERS.get(token) or int(token)


def parse_brief(text: str) -> dict:
    t = (text or "").lower()
    defaults_used = []

    def counted(key, keyword, lo, hi):
        value = _count_before(t, keyword, None)
        if value is None:
            defaults_used.append(key)
            return DEFAULTS[key]
        return max(lo, min(hi, value))

    bedrooms = counted("bedrooms", "bed", 1, 8)
    bathrooms = counted("bathrooms", "bath", 1, 6)

    garage = 0
    if re.search(r"double\s+garage|two[- ]car\s+garage|garage\s+for\s+two", t):
        garage = 2
    elif re.search(r"\bgarage\b|carport|car port", t):
        garage = 1

    town = next((name for name in sorted(set(TOWNS), key=len, reverse=True) if name.lower() in t), None)
    if town is None:
        defaults_used.append("town")
        town = DEFAULTS["town"]
    if town == "Binduna":
        town = "Bindura"

    budget = None
    budget_match = re.search(r"(?:budget|cost|maximum|max|up to|under)\s*(?:of|is|:)?\s*(?:usd\s*)?\$\s*([\d,]+(?:\.\d+)?)\s*(k|m|million|thousand)?", t)
    if not budget_match:
        budget_match = re.search(r"\$\s*([\d,]+(?:\.\d+)?)\s*(k|m|million|thousand)?", t)
    if budget_match:
        amount = float(budget_match.group(1).replace(",", ""))
        suffix = budget_match.group(2) or ""
        if suffix in ("k", "thousand"):
            amount *= 1000
        elif suffix in ("m", "million"):
            amount *= 1000000
        budget = amount

    quality = ("premium" if re.search(r"luxur|premium|high[- ]end|top quality|upmarket", t)
               else "basic" if re.search(r"\bbasic\b|affordable|low[- ]cost|economy", t)
               else "standard")
    if not re.search(r"luxur|premium|high[- ]end|top quality|upmarket|\bbasic\b|affordable|low[- ]cost|economy", t):
        defaults_used.append("quality")

    style = ("modern" if re.search(r"modern|contemporary", t) else
             "traditional" if re.search(r"traditional|classic|colonial", t) else
             "minimalist" if re.search(r"minimal", t) else
             "mediterranean" if re.search(r"mediterranean|spanish", t) else
             "contemporary")
    if style == "contemporary":
        defaults_used.append("style")

    roof = ("flat" if re.search(r"flat roof", t) else
            "mono" if re.search(r"mono[- ]?pitch|skillion", t) else
            "hip" if re.search(r"hip roof|\bhipped\b", t) else
            "gable")
    if "roof" not in t:
        defaults_used.append("roof_preference")

    walls = "blocks" if re.search(r"concrete block|cement block|\bblocks?\b", t) else "bricks"
    if not re.search(r"concrete block|cement block|\bblocks?\b|\bbricks?\b", t):
        defaults_used.append("walls_preference")

    def stated(pattern):
        match = re.search(pattern, t)
        return match.group(0).strip() if match else None

    requirements = []
    rooms = [
        {"name": "Bedrooms", "type": "bed", "count": bedrooms},
        {"name": "Bathrooms", "type": "bath", "count": bathrooms},
        {"name": "Kitchen", "type": "living", "count": 1},
        {"name": "Dining area", "type": "living", "count": 1},
        {"name": "Living area", "type": "living", "count": 1},
    ]
    if re.search(r"open[- ]plan|open plan", t):
        requirements.append("Open-plan kitchen, dining and living area")
    else:
        defaults_used.append("open_plan")
    if garage:
        requirements.append(("Double garage" if garage == 2 else "Single garage"))
        rooms.append({"name": "Garage", "type": "garage", "count": 1})
    if re.search(r"walk[- ]in|closet|wardrobe", t):
        requirements.append("Walk-in closet in the master bedroom")
    if re.search(r"ensuite|en-suite", t):
        requirements.append("Ensuite bathroom for the master bedroom")
    if re.search(r"\bpool\b|swimming", t):
        requirements.append("Swimming pool")
    if re.search(r"entertain|braai|patio|veranda|verandah", t):
        requirements.append("Outdoor entertainment area")
    if re.search(r"balcon", t):
        requirements.append("Balcony")
    if re.search(r"study|office", t):
        requirements.append("Home study / office")
    if re.search(r"double[- ]stor|two[- ]stor|two storey|2 storey|upstairs", t):
        requirements.append("Two-storey layout preferred")
    if re.search(r"natural light|daylight|sunlight", t):
        requirements.append("Natural lighting")
    if re.search(r"ventilation|airflow|cross[- ]ventilat", t):
        requirements.append("Good ventilation")

    accessibility = {
        "step_free_access": bool(re.search(r"step[- ]free|wheelchair|accessible|level access", t)),
        "ramp": bool(re.search(r"\bramp\b|ramped", t)),
        "wide_doors": bool(re.search(r"wide doors?|wheelchair", t)),
        "single_storey_preferred": bool(re.search(r"single[- ]stor|one[- ]level|bungalow|no stairs", t)),
    }
    energy = {
        "solar": bool(re.search(r"\bsolar\b|photovoltaic|\bpv\b", t)),
        "backup_power": bool(re.search(r"inverter|battery|backup power|generator", t)),
        "rainwater_harvesting": bool(re.search(r"rain ?water|water harvesting", t)),
        "solar_water_heating": bool(re.search(r"solar (water )?(heater|geyser|hot water)", t)),
    }
    site_constraints = {
        "plot_width_m": float(m.group(1)) if (m := re.search(r"plot\s+(?:width\s+)?(\d+(?:\.\d+)?)\s*m", t)) else None,
        "plot_length_m": float(m.group(1)) if (m := re.search(r"plot\s+(?:length\s+)?(\d+(?:\.\d+)?)\s*m", t)) else None,
        "slope": stated(r"(?:gently|steeply|steep|flat|sloping)\s+(?:sloping\s+)?(?:site|plot|slope)"),
        "front_facing": (m.group(1).upper() if (m := re.search(r"faces?\s+(north|south|east|west)", t)) else None),
    }
    materials_preferences = {
        "walls": walls,
        "roof": roof,
        "finishes_tier": quality,
        "roof_material": ("concrete_tiles" if re.search(r"concrete (roof )?tiles?", t) else
                          "clay_tiles" if re.search(r"clay (roof )?tiles?", t) else "metal_sheets"),
    }

    return {
        "summary": " ".join((text or "").split())[:400],
        "town": town,
        "budget": budget,
        "style": style,
        "quality": quality,
        "bedrooms": bedrooms,
        "bathrooms": bathrooms,
        "garage": garage,
        "pool": "Swimming pool" in requirements,
        "solar": energy["solar"],
        "balcony": "Balcony" in requirements,
        "walk_in_closet": any("Walk-in" in r for r in requirements),
        "entertainment_area": any("entertainment" in r for r in requirements),
        "open_plan": any("Open-plan" in r for r in requirements),
        "roof_preference": roof,
        "walls_preference": walls,
        "rooms": rooms,
        "requirements": requirements,
        "site_constraints": site_constraints,
        "accessibility": accessibility,
        "energy": energy,
        "materials_preferences": materials_preferences,
        "assumptions": [f"{k}: default {DEFAULTS[k]} (not stated in the request)" for k in sorted(set(defaults_used))],
        "defaults_used": sorted(set(defaults_used)),
        "label": LABEL,
        "ai_generated": False,
    }
