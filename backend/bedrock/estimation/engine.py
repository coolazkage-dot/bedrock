"""Preliminary construction cost estimation engine.

Every line carries: item description, quantity, unit, unit price, total price,
currency, source, source date, assumptions and a confidence/verification status.
No total is produced without these lines. This is a PRELIMINARY estimate from
documented assumptions plus any matching supplier price records. It is NOT a
certified Bill of Quantities, not a quotation and not a guarantee.

Two price sources are used, and each line says which one it used:
1. A matching product in BEDROCK SUPPLY (same category and same unit), with its
   supplier, price status, source and last-updated date.
2. A SAMPLE benchmark rate from this file. These are demonstration figures,
   not verified market prices. They are labelled as such on every line.
"""
import math
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select

from ..supply.constants import STALE_PRICE_DAYS
from ..supply.cost_intelligence import ROOF_FACTOR, derive_requirements
from ..supply.models import Product, Supplier
from ..supply.pricing import add_amounts, iso
from ..towns import TOWN_FACTORS

SAMPLE_SOURCE = "BEDROCK sample benchmark rate (not a verified market price)"
SAMPLE_SOURCE_DATE = "2026-12"
QUALITY_FACTOR = {"basic": 0.9, "standard": 1.0, "premium": 1.25}
LABOUR_RATE_PER_M2 = {"basic": 120.0, "standard": 170.0, "premium": 230.0}
POOL_ALLOWANCE = {"basic": 8000.0, "standard": 13000.0, "premium": 22000.0}
GARAGE_ALLOWANCE = {"basic": 4500.0, "standard": 6500.0, "premium": 9500.0}

# Sample material rates in USD per unit. Used only when no matching supplier product exists.
SAMPLE_MATERIAL_RATES = {
    "cement": ("bag", 11.50), "concrete": ("m3", 110.00), "sand": ("m3", 28.00),
    "quarry_stones": ("m3", 38.00), "bricks": ("brick", 0.35), "blocks": ("block", 0.90),
    "steel_reinforcement": ("tonne", 980.00), "roofing_sheet": ("sheet", 18.00),
    "roofing_m2": ("m2", 14.50), "timber": ("m", 4.20), "ceiling_boards": ("m2", 7.50),
    "floor_tiles": ("m2", 12.50), "wall_tiles": ("m2", 9.80), "paint": ("litre", 6.50),
    "windows": ("unit", 160.00), "doors": ("unit", 185.00), "lighting": ("unit", 12.00),
    "switches": ("unit", 4.00), "sockets": ("unit", 6.00), "cables": ("roll", 58.00),
    "toilets": ("unit", 145.00), "basins": ("unit", 85.00), "showers": ("set", 120.00),
    "water_pipes": ("m", 2.10), "drainage_pipes": ("m", 3.50), "water_tanks": ("unit", 260.00),
    "waterproofing": ("m2", 8.50), "insulation": ("m2", 6.00),
    "solar_equipment": ("unit", 205.00), "batteries": ("unit", 640.00), "inverters": ("unit", 470.00),
}

ASSUMPTIONS = {
    "material_quantities": "Quantities from supply.cost_intelligence.derive_requirements (documented per line).",
    "sample_material_rates": "BEDROCK sample benchmark rates. Demonstration figures, not verified market prices. Quality factors: basic 0.9, standard 1.0, premium 1.25.",
    "supplier_prices": "When a matching product exists in BEDROCK SUPPLY (same category and unit, not out of stock), its price is used with the supplier, price status and date. Tier preference follows the chosen quality.",
    "labour_rate_per_m2": "basic 120, standard 170, premium 230 USD per m2 of floor area, multiplied by the town factor.",
    "town_factor": "Town cost factors from bedrock/towns.py (Harare = 1.0).",
    "transport": "3% of priced materials unless a fixed transport cost is given.",
    "equipment": "4% of priced materials.",
    "professional_fees": "8% of priced materials plus labour (preliminary allowance for design, engineering and quantity surveying). Not a fee quotation.",
    "contingency": "10% of all other lines by default. User can change this.",
    "pool": "Lump-sum sample allowance by quality (basic 8000, standard 13000, premium 22000 USD).",
    "garage": "Lump-sum sample allowance by quality when a garage is requested (basic 4500, standard 6500, premium 9500 USD).",
    "timeline": "Build weeks = ceil(floor area / 25) x quality factor (basic 0.9, standard 1.0, premium 1.15), minimum 8 weeks. Excludes design, approvals and dry-out periods.",
    "currency": "Lines stay in their source currency. Totals are combined only with an explicit stored exchange rate and timestamp. Without a rate, subtotals are shown per currency.",
    "waste": "Waste allowances come from the quantity plan (or the user override) and are included in each material quantity.",
}

EXCLUSIONS = [
    "Land acquisition and transfer costs", "Council plan scrutiny and building permit fees",
    "Connection fees for water, electricity and sewer", "Site retention or professional supervision beyond the fee allowance",
    "Escalation beyond the estimate date", "Value Added Tax or other taxes unless stated",
    "Landscaping, boundary walls and paving unless added as manual project lines",
]

CONFIDENCE_LABEL = {
    "high": "High: confirmed supplier price or user-entered assumption",
    "medium": "Medium: supplier-submitted price or documented benchmark",
    "low": "Low: sample benchmark rate, demonstration price or stale price",
}


def _parse_dt(value):
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).replace(tzinfo=None)
    except ValueError:
        return None


def _is_stale(last_updated) -> bool:
    dt = _parse_dt(last_updated)
    if dt is None:
        return True
    return (datetime.now(timezone.utc).replace(tzinfo=None) - dt).days > STALE_PRICE_DAYS


def _date_only(value) -> str:
    dt = _parse_dt(value)
    return dt.date().isoformat() if dt else "unknown"


def _pick_supply_product(db, requirement: dict, quality: str, town: str):
    """Pick the best matching product record for a requirement, or None.

    Rules: same unit, not out of stock, price present. Prefer the tier that
    matches the quality, then non-demo records, then in-town suppliers, then
    the lower price. Returns (product, supplier).
    """
    if db is None:
        return None, None
    categories = requirement.get("categories") or [requirement["category_slug"]]
    wanted_tier = {"basic": "economy", "standard": "standard", "premium": "premium"}.get(quality, "standard")
    candidates = list(db.scalars(select(Product).where(Product.category_slug.in_(categories),
                                                       Product.unit == requirement["unit"])))
    suppliers = {s.id: s for s in db.scalars(select(Supplier))}
    usable = []
    for p in candidates:
        if p.availability == "out_of_stock" or p.price is None:
            continue
        s = suppliers.get(p.supplier_id)
        usable.append((p, s))
    if not usable:
        return None, None

    def key(pair):
        p, s = pair
        tier_rank = 0 if p.tier == wanted_tier else 1
        demo_rank = 1 if p.is_demo else 0
        stale_rank = 1 if _is_stale(p.last_updated) else 0
        town_rank = 0 if (s and (s.town == town or town in (s.service_areas or []))) else 1
        return (tier_rank, demo_rank, stale_rank, town_rank, p.price or 0, p.id)

    return sorted(usable, key=key)[0]


def _line(group, description, quantity, unit, unit_price, currency, source, source_date,
          assumptions, confidence, verification_status, **extra):
    quantity = round(float(quantity), 2)
    total = round(quantity * unit_price, 2) if unit_price is not None else None
    return {
        "group": group,
        "item_description": description,
        "quantity": quantity,
        "unit": unit,
        "unit_price": round(unit_price, 2) if unit_price is not None else None,
        "total_price": total,
        "currency": currency,
        "source": source,
        "source_date": source_date,
        "assumptions": assumptions,
        "confidence": confidence,
        "confidence_label": CONFIDENCE_LABEL.get(confidence, confidence),
        "verification_status": verification_status,
        **extra,
    }


def _material_lines(db, model: dict, quality: str, town: str, use_supply_prices: bool):
    plan = derive_requirements(model)
    lines = []
    sources = []
    for req in plan["requirements"]:
        gross = req["quantity_with_waste"]
        product, supplier = _pick_supply_product(db, req, quality, town) if use_supply_prices else (None, None)
        if product is not None:
            stale = _is_stale(product.last_updated)
            demo = bool(product.is_demo or product.price_status == "demo")
            confidence = "low" if (stale or demo) else ("high" if product.price_status == "supplier_confirmed" else "medium")
            status = ("DEMO supplier price (not verified market data)" if demo else
                      "Stale supplier price (confirm before use)" if stale else
                      "Supplier-submitted price (not independently verified)")
            source = f"{supplier.business_name if supplier else 'supplier'} — {product.name}"
            source_date = _date_only(product.last_updated)
            verification = product.price_status
            extra = {"product_id": product.id, "supplier_id": product.supplier_id,
                     "supplier_name": supplier.business_name if supplier else "",
                     "stale": stale, "requirement_key": req["key"]}
        else:
            rate_key = "roofing_sheet" if req["key"] == "roofing" and req["unit"] == "sheet" else (
                "roofing_m2" if req["key"] == "roofing" else req["key"])
            unit, base = SAMPLE_MATERIAL_RATES.get(rate_key, (req["unit"], 0.0))
            unit_price = round(base * QUALITY_FACTOR[quality], 2)
            confidence = "low"
            status = "Sample benchmark rate (not a verified market price)"
            source = SAMPLE_SOURCE
            source_date = SAMPLE_SOURCE_DATE
            verification = "sample_benchmark"
            extra = {"requirement_key": req["key"]}
            lines.append(_line(
                "materials", req["name"], gross, req["unit"], unit_price, "USD", source, source_date,
                f"{req['assumption']}; quality {quality} factor {QUALITY_FACTOR[quality]}; waste {req['waste_pct']}%",
                confidence, status, **extra,
            ))
            sources.append({"source": source, "source_date": source_date, "type": "sample_benchmark"})
            continue
        lines.append(_line(
            "materials", req["name"], gross, req["unit"], product.price, product.currency, source, source_date,
            f"{req['assumption']}; waste {req['waste_pct']}%; selected supplier product in matching category and unit",
            confidence, status, **extra,
        ))
        sources.append({"source": source, "source_date": source_date, "type": "supplier_product",
                         "price_status": product.price_status})
    return lines, plan, sources


def calculate_estimate(db, req) -> dict:
    if req.town not in TOWN_FACTORS:
        raise ValueError(f"Unknown town. Choose one of: {', '.join(TOWN_FACTORS)}")
    quality = req.quality
    town_factor = TOWN_FACTORS[req.town]
    model = {
        "town": req.town, "bedrooms": req.bedrooms, "bathrooms": req.bathrooms,
        "floor_area_m2": req.floor_area_m2, "quality": quality,
        "roof_type": req.roof_type, "roof_material": req.roof_material,
        "walls": req.walls, "solar": req.solar,
    }
    if req.waste_pct is not None:
        model["waste_pct"] = req.waste_pct

    material_lines, plan, sources = _material_lines(db, model, quality, req.town, req.use_supply_prices)
    lines = list(material_lines)
    materials = add_amounts([{"amount": l["total_price"], "currency": l["currency"]} for l in material_lines])
    by_currency = materials["subtotals"]

    if req.include_labour:
        rate = req.labour_rate_per_m2 if req.labour_rate_per_m2 is not None else round(LABOUR_RATE_PER_M2[quality] * town_factor, 2)
        basis = ("user override" if req.labour_rate_per_m2 is not None
                 else f"sample labour rate for {quality} finish x town factor {town_factor}")
        lines.append(_line(
            "labour", "Building labour (all trades)", req.floor_area_m2, "m2", rate, "USD",
            "BEDROCK sample labour benchmark (not a verified market price)", SAMPLE_SOURCE_DATE,
            f"Floor area x rate per m2 ({basis}). Includes skilled and general labour; excludes overtime and variations.",
            "high" if req.labour_rate_per_m2 is not None else "low",
            "User-entered assumption" if req.labour_rate_per_m2 is not None else "Sample benchmark rate",
            requirement_key="labour",
        ))

    if req.pool:
        lines.append(_line(
            "extras", "Swimming pool allowance", 1, "allowance", POOL_ALLOWANCE[quality], "USD",
            SAMPLE_SOURCE, SAMPLE_SOURCE_DATE,
            f"Lump-sum sample allowance for a {quality} pool. Shape, size and site conditions can change the cost.",
            "low", "Sample benchmark rate", requirement_key="pool",
        ))
    if req.garage:
        lines.append(_line(
            "extras", "Garage allowance", 1, "allowance", round(GARAGE_ALLOWANCE[quality] * town_factor, 2), "USD",
            SAMPLE_SOURCE, SAMPLE_SOURCE_DATE,
            f"Lump-sum sample allowance for a {quality} garage/carport; town factor {town_factor}. The floor plan may already include the garage area.",
            "low", "Sample benchmark rate", requirement_key="garage",
        ))

    def base_pct_lines(group, pct, description, assumption, override_amount=None):
        if override_amount is not None:
            lines.append(_line(group, description, 1, "allowance", override_amount, "USD", "User-entered assumption",
                               datetime.now(timezone.utc).replace(tzinfo=None).date().isoformat(), assumption, "high", "User-entered assumption"))
            return
        if not by_currency:
            return
        for currency, amount in by_currency.items():
            value = round(amount * pct / 100, 2)
            if value <= 0:
                continue
            lines.append(_line(group, description, 1, "allowance", value, currency, SAMPLE_SOURCE,
                               SAMPLE_SOURCE_DATE, f"{assumption} Applied to priced materials in {currency} ({pct:g}%).",
                               "low", "Calculated allowance"))

    base_pct_lines("transport", req.transport_pct, "Transport of materials to site",
                   "Transport allowance as a percentage of priced materials unless a fixed cost is given.",
                   override_amount=req.transport_cost) if req.include_transport else None
    if req.include_equipment:
        base_pct_lines("equipment", req.equipment_pct, "Construction equipment and small plant",
                       "Equipment allowance as a percentage of priced materials.")

    if req.include_professional_fees:
        # Base: priced materials per currency, plus labour (USD) if included.
        fee_base = dict(by_currency)
        if req.include_labour:
            labour_total = next((l["total_price"] for l in lines if l["group"] == "labour" and l["unit_price"] is not None), 0) or 0
            fee_base["USD"] = fee_base.get("USD", 0) + labour_total
        for currency, amount in fee_base.items():
            value = round(amount * req.professional_fee_pct / 100, 2)
            if value <= 0:
                continue
            lines.append(_line("professional_fees", "Professional fees allowance (design, engineering, quantity surveying)",
                               1, "allowance", value, currency, SAMPLE_SOURCE, SAMPLE_SOURCE_DATE,
                               f"{req.professional_fee_pct:g}% of priced materials and labour in {currency}. Preliminary allowance only; not a fee quotation.",
                               "low", "Calculated allowance"))

    # Contingency on all lines above, per currency.
    before_contingency = add_amounts([{"amount": l["total_price"], "currency": l["currency"]} for l in lines])
    for currency, amount in before_contingency["subtotals"].items():
        value = round(amount * req.contingency_pct / 100, 2)
        if value <= 0:
            continue
        lines.append(_line("contingency", "Contingency allowance", 1, "allowance", value, currency,
                           SAMPLE_SOURCE, SAMPLE_SOURCE_DATE,
                           f"{req.contingency_pct:g}% of all lines above in {currency}. Covers minor unforeseen work only; user can change this rate.",
                           "low", "Calculated allowance"))

    totals = add_amounts([{"amount": l["total_price"], "currency": l["currency"]} for l in lines],
                         req.target_currency, db)
    groups = {}
    for group in ("materials", "labour", "extras", "transport", "equipment", "professional_fees", "contingency"):
        group_lines = [l for l in lines if l["group"] == group]
        if group_lines:
            groups[group] = add_amounts([{"amount": l["total_price"], "currency": l["currency"]} for l in group_lines],
                                        req.target_currency, db)

    # Budget comparison only in a currency we actually have a total for.
    budget = None
    if req.budget is not None:
        total_value = totals["total"]
        total_currency = totals["currency"]
        if total_value is not None and total_currency == req.budget_currency:
            variance = round(total_value - req.budget, 2)
            budget = {
                "budget": req.budget, "currency": req.budget_currency,
                "estimate_total": total_value, "variance": variance,
                "variance_pct": round(variance / req.budget * 100, 1) if req.budget else None,
                "status": "over_budget" if variance > 0 else "under_budget",
                "note": "Compared like-for-like in " + req.budget_currency + ".",
            }
        else:
            budget = {"budget": req.budget, "currency": req.budget_currency,
                      "estimate_total": total_value, "variance": None, "status": "not_comparable",
                      "note": "Budget currency differs from the available total, or no conversion rate is stored. No comparison is made."}

    priced_lines = sum(1 for l in lines if l["total_price"] is not None)
    supplier_lines = sum(1 for l in material_lines if l.get("product_id") is not None)
    if supplier_lines == len(material_lines) and supplier_lines > 0:
        overall_conf = "medium"
    elif supplier_lines > 0:
        overall_conf = "low"
    else:
        overall_conf = "low"

    weeks = max(8, math.ceil(req.floor_area_m2 / 25 * QUALITY_FACTOR[quality]))

    return {
        "label": ("Preliminary estimate from documented assumptions and available price records. "
                  "Not a certified Bill of Quantities, not a supplier quotation and not a guarantee."),
        "mode": "preliminary_estimate",
        "ai_generated": False,
        "project": {**plan["model"], "town": req.town, "quality": quality,
                    "pool": req.pool, "solar": req.solar, "garage": req.garage},
        "inputs": req.model_dump(),
        "lines": lines,
        "totals": totals,
        "by_group": groups,
        "timeline": {
            "weeks": weeks,
            "basis": "ceil(floor area / 25 m2 per week x quality factor), minimum 8 weeks",
            "phases": [
                "Design and approvals (not included in build weeks)",
                f"Site setup and foundations (about {max(1, round(weeks * 0.2))} week(s))",
                f"Walls, roof and services (about {max(2, round(weeks * 0.45))} week(s))",
                f"Finishes, fittings and handover (about {max(2, weeks - max(1, round(weeks * 0.2)) - max(2, round(weeks * 0.45)))} week(s))",
            ],
            "note": "Preliminary sequence only. Weather, approvals, cash flow and site conditions change the programme.",
        },
        "budget": budget,
        "confidence": {
            "overall": overall_conf,
            "label": CONFIDENCE_LABEL[overall_conf],
            "priced_lines": priced_lines,
            "total_lines": len(lines),
            "material_lines_from_suppliers": supplier_lines,
            "material_lines": len(material_lines),
            "note": "Confidence reflects the price source, not construction quality or contractor reliability.",
        },
        "assumptions": ASSUMPTIONS,
        "assumptions_edited": {
            "quality": quality, "contingency_pct": req.contingency_pct,
            "labour_rate_per_m2": req.labour_rate_per_m2, "transport_pct": req.transport_pct,
            "transport_cost": req.transport_cost, "equipment_pct": req.equipment_pct,
            "professional_fee_pct": req.professional_fee_pct, "waste_pct": req.waste_pct,
            "use_supply_prices": req.use_supply_prices,
        },
        "sources": [{"type": "sample_benchmark", "source": SAMPLE_SOURCE, "source_date": SAMPLE_SOURCE_DATE}] + sources,
        "exclusions": EXCLUSIONS,
        "material_quantities_label": plan["label"],
        "requirement_assumptions": plan["assumptions"],
    }


def compare_scenarios(db, req, qualities=None) -> dict:
    qualities = qualities or ["basic", "standard", "premium"]
    results = {}
    for quality in qualities:
        variant = req.model_copy(update={"quality": quality, "save": False})
        results[quality] = calculate_estimate(db, variant)
    return {
        "label": "Scenario comparison of preliminary estimates. Each scenario has its own documented lines and sources.",
        "scenarios": [{"quality": q, "totals": r["totals"], "timeline": r["timeline"],
                       "material_lines": len([l for l in r["lines"] if l["group"] == "materials"]),
                       "line_count": len(r["lines"])} for q, r in results.items()],
        "full": results,
        "note": "Economy, standard and premium differ by finish quality, material tier and sample allowances. Check each scenario's lines before using a figure.",
    }
