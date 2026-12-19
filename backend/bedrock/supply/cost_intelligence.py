"""Cost intelligence: documented quantity assumptions, waste allowances and cost totals.

IMPORTANT: these are preliminary planning quantities from simple rules. They are
not a professional Bill of Quantities and are not certified. Every assumption
used for a line is returned with the line so the calculation can be checked.
"""
import math
from typing import Optional

from fastapi import HTTPException

from .pricing import add_amounts
from .constants import REQUIREMENT_CATEGORIES

# Every number used below is an assumption. Change them here and they change everywhere.
ASSUMPTIONS = {
    "default_floor_area_m2": "bedrooms * 22 + 40 m2 when no floor area is given.",
    "footprint_area_m2": "floor area / 1.6 when no footprint is given (allows for two-storey houses).",
    "wall_area_m2": "floor area * 2.6 when no wall area is given (includes internal walls).",
    "concrete_m3": "footprint * 0.05 m3 (strip footing and ground slab allowance).",
    "cement_bags": "wall_area * 0.9 + floor area * 0.6 + concrete m3 * 7 bags (50 kg bags).",
    "sand_m3": "wall_area * 0.02 + concrete m3 * 0.5 m3.",
    "quarry_stones_m3": "concrete m3 * 0.8 m3.",
    "bricks_per_m2": "55 face bricks per m2 of wall.",
    "blocks_per_m2": "12.5 concrete blocks per m2 of wall.",
    "steel_reinforcement_tonnes": "floor area * 0.0045 tonnes per m2.",
    "roof_area_m2": "footprint * roof factor (flat 1.05, mono 1.15, gable 1.25, hip 1.30).",
    "roof_sheets": "roof area / 0.8 m2 effective coverage per sheet.",
    "timber_m": "roof area * 2.5 m (trusses, battens and purlins).",
    "ceiling_boards_m2": "floor area m2.",
    "floor_tiles_m2": "floor area * tiled share (default 0.8).",
    "wall_tiles_m2": "bathrooms * 12 m2.",
    "paint_litres": "wall_area * 2 coats / 10 m2 per litre.",
    "windows": "window count if given, otherwise bedrooms + 2.",
    "doors": "door count if given, otherwise bedrooms + bathrooms + 1.",
    "lighting_points": "bedrooms + bathrooms + 2.",
    "sockets": "bedrooms * 3 + 4.",
    "cables_rolls": "floor area * 0.06 rolls (100 m roll).",
    "water_pipes_m": "floor area * 0.35 m.",
    "drainage_pipes_m": "floor area * 0.12 m.",
    "sanitary_fittings": "one toilet, basin and shower per bathroom.",
    "water_tank": "one water tank per house.",
    "waterproofing_m2": "bathrooms * 6 m2 + flat roof area.",
    "insulation_m2": "floor area m2 (ceiling insulation) for standard and premium finish.",
    "solar_equipment": "floor area / 8 panels (about 450 W each) when solar is requested.",
    "floor_area_share": "3-bedroom default house: 106 m2 (40 + 3 * 22).",
}
ROOF_FACTOR = {"flat": 1.05, "mono": 1.15, "gable": 1.25, "hip": 1.30}
WALL_HEIGHT_M = 2.8
SHEET_COVERAGE_M2 = 0.8
DEFAULT_WASTE = {
    "cement": 3, "sand": 5, "quarry_stones": 5, "bricks": 5, "blocks": 5, "concrete": 5,
    "steel_reinforcement": 5, "roofing": 10, "timber": 10, "ceiling_boards": 10,
    "floor_tiles": 10, "wall_tiles": 10, "paint": 5, "doors": 0, "windows": 0,
    "lighting": 0, "sockets": 5, "cables": 5, "water_pipes": 5, "drainage_pipes": 5,
    "toilets": 0, "basins": 0, "showers": 0, "water_tanks": 0, "waterproofing": 10,
    "insulation": 5, "solar_equipment": 0, "batteries": 0, "inverters": 0,
}


def _requirement(key, name, category_slug, quantity, unit, waste_pct, assumption):
    categories = REQUIREMENT_CATEGORIES.get(key, [category_slug])
    gross = quantity * (1 + waste_pct / 100)
    # Counted units (bricks, bags, sheets, units) are rounded UP to whole pieces.
    if unit in ("brick", "block", "sheet", "bag", "unit", "roll", "length", "set", "pack"):
        quantity = math.ceil(round(quantity, 6))
        gross = math.ceil(round(gross, 6))
    else:
        quantity = round(quantity, 2)
        gross = round(gross, 2)
    return {
        "key": key, "name": name, "category_slug": category_slug, "categories": categories,
        "quantity": quantity, "unit": unit, "waste_pct": waste_pct,
        "waste_quantity": round(gross - quantity, 2 if unit not in ("brick", "block", "sheet", "bag", "unit", "roll") else 0),
        "quantity_with_waste": gross, "assumption": assumption,
    }


def derive_requirements(model: dict) -> dict:
    """Turn a structured building model into material quantities with documented assumptions.

    model keys follow supply.schemas.BuildingModelIn.
    """
    bedrooms = int(model.get("bedrooms") or 3)
    bathrooms = int(model.get("bathrooms") or 2)
    floor_area = float(model.get("floor_area_m2") or 0) or (bedrooms * 22 + 40)
    footprint = float(model.get("footprint_area_m2") or 0) or (floor_area / 1.6)
    wall_area = float(model.get("wall_area_m2") or 0) or (floor_area * 2.6)
    wall_height = float(model.get("wall_height_m") or WALL_HEIGHT_M)
    roof_type = model.get("roof_type") or "gable"
    roof_material = model.get("roof_material") or "metal_sheets"
    tile_share = float(model.get("tile_floor_share") if model.get("tile_floor_share") is not None else 0.8)
    quality = model.get("quality") or "standard"
    walls = model.get("walls") or "bricks"
    waste_override = model.get("waste_pct")
    solar = bool(model.get("solar"))

    def waste(key):
        return float(waste_override) if waste_override is not None else DEFAULT_WASTE.get(key, 5)

    concrete_m3 = footprint * 0.05
    roof_area = footprint * ROOF_FACTOR.get(roof_type, 1.25)
    wall_tiles = bathrooms * 12
    ceiling_area = floor_area

    items = []
    cement_bags = wall_area * 0.9 + floor_area * 0.6 + concrete_m3 * 7
    items.append(_requirement("cement", "Cement", "cement", cement_bags, "bag", waste("cement"),
                              "wall area x 0.9 + floor area x 0.6 + concrete m3 x 7 bags"))
    items.append(_requirement("concrete", "Concrete", "concrete", concrete_m3, "m3", waste("concrete"),
                              "footprint x 0.05 m3"))
    items.append(_requirement("sand", "Sand", "sand", wall_area * 0.02 + concrete_m3 * 0.5, "m3", waste("sand"),
                              "wall area x 0.02 + concrete m3 x 0.5 m3"))
    items.append(_requirement("quarry_stones", "Quarry stones", "quarry-stones", concrete_m3 * 0.8, "m3",
                              waste("quarry_stones"), "concrete m3 x 0.8 m3"))
    if walls == "blocks":
        items.append(_requirement("blocks", "Concrete blocks", "blocks", wall_area * 12.5, "block", waste("blocks"),
                                  f"wall area x 12.5 blocks per m2 (wall height assumption {wall_height} m noted)"))
    else:
        items.append(_requirement("bricks", "Face bricks", "bricks", wall_area * 55, "brick", waste("bricks"),
                                  "wall area x 55 bricks per m2"))
    items.append(_requirement("steel_reinforcement", "Steel reinforcement", "steel-reinforcement",
                              floor_area * 0.0045, "tonne", waste("steel_reinforcement"),
                              "floor area x 0.0045 tonnes per m2"))
    if roof_material == "metal_sheets":
        sheets = roof_area / SHEET_COVERAGE_M2
        items.append(_requirement("roofing", "Roofing sheets", "roofing-materials", sheets, "sheet",
                                  waste("roofing"), f"roof area ({roof_type}, factor {ROOF_FACTOR.get(roof_type, 1.25)}) / 0.8 m2 per sheet"))
    elif roof_material == "concrete_tiles":
        items.append(_requirement("roofing", "Concrete roof tiles", "roofing-materials", roof_area, "m2",
                                  waste("roofing"), "roof area x roof factor"))
    else:
        items.append(_requirement("roofing", "Clay roof tiles", "roofing-materials", roof_area, "m2",
                                  waste("roofing"), "roof area x roof factor"))
    items.append(_requirement("timber", "Roofing timber", "timber", roof_area * 2.5, "m", waste("timber"),
                              "roof area x 2.5 m"))
    items.append(_requirement("ceiling_boards", "Ceiling boards", "ceiling-boards", ceiling_area, "m2",
                              waste("ceiling_boards"), "floor area m2"))
    items.append(_requirement("floor_tiles", "Floor tiles", "floor-tiles", floor_area * tile_share, "m2",
                              waste("floor_tiles"), f"floor area x tiled share ({tile_share})"))
    items.append(_requirement("wall_tiles", "Wall tiles", "wall-tiles", wall_tiles, "m2", waste("wall_tiles"),
                              "bathrooms x 12 m2"))
    items.append(_requirement("paint", "Paint", "paint", wall_area * 2 / 10, "litre", waste("paint"),
                              "wall area x 2 coats / 10 m2 per litre"))
    windows = model.get("window_count")
    doors = model.get("door_count")
    items.append(_requirement("windows", "Windows", "windows", windows if windows is not None else bedrooms + 2,
                              "unit", waste("windows"), "window count if given, otherwise bedrooms + 2"))
    items.append(_requirement("doors", "Doors", "doors", doors if doors is not None else bedrooms + bathrooms + 1,
                              "unit", waste("doors"), "door count if given, otherwise bedrooms + bathrooms + 1"))
    lighting = bedrooms + bathrooms + 2
    items.append(_requirement("lighting", "Light fittings", "lighting", lighting, "unit", 0,
                              "bedrooms + bathrooms + 2 lighting points"))
    items.append(_requirement("switches", "Switches", "switches", lighting, "unit", waste("switches"),
                              "one switch position per lighting point"))
    items.append(_requirement("sockets", "Sockets", "sockets", bedrooms * 3 + 4, "unit", waste("sockets"),
                              "bedrooms x 3 + 4 sockets"))
    items.append(_requirement("cables", "Electrical cable", "cables", floor_area * 0.06, "roll", waste("cables"),
                              "floor area x 0.06 rolls (100 m roll)"))
    items.append(_requirement("toilets", "Toilets", "toilets", bathrooms, "unit", 0, "one per bathroom"))
    items.append(_requirement("basins", "Basins", "basins", bathrooms, "unit", 0, "one per bathroom"))
    items.append(_requirement("showers", "Showers", "showers", bathrooms, "unit", 0, "one per bathroom"))
    items.append(_requirement("water_pipes", "Water pipes", "water-pipes", floor_area * 0.35, "m", waste("water_pipes"),
                              "floor area x 0.35 m"))
    items.append(_requirement("drainage_pipes", "Drainage pipes", "drainage-pipes", floor_area * 0.12, "m",
                              waste("drainage_pipes"), "floor area x 0.12 m"))
    items.append(_requirement("water_tanks", "Water tank", "water-tanks", 1, "unit", 0, "one per house"))
    waterproofing = bathrooms * 6 + (roof_area if roof_type == "flat" else 0)
    if waterproofing > 0:
        items.append(_requirement("waterproofing", "Waterproofing", "waterproofing", waterproofing, "m2",
                                  waste("waterproofing"), "bathrooms x 6 m2 + flat roof area"))
    if quality != "basic":
        items.append(_requirement("insulation", "Ceiling insulation", "insulation", floor_area, "m2",
                                  waste("insulation"), "floor area m2 (standard and premium finish)"))
    if solar:
        items.append(_requirement("solar_equipment", "Solar panels", "solar-equipment", floor_area / 8, "unit", 0,
                                  "floor area / 8 panels (about 450 W each)"))
        items.append(_requirement("batteries", "Battery storage", "batteries", 1, "unit", 0, "one battery bank"))
        items.append(_requirement("inverters", "Inverter", "inverters", 1, "unit", 0, "one inverter"))
    return {
        "model": {
            "floor_area_m2": round(floor_area, 2), "footprint_area_m2": round(footprint, 2),
            "wall_area_m2": round(wall_area, 2), "roof_type": roof_type,
            "roof_material": roof_material, "roof_area_m2": round(roof_area, 2),
            "bedrooms": bedrooms, "bathrooms": bathrooms, "quality": quality, "town": model.get("town", "Harare"),
        },
        "requirements": items,
        "assumptions": ASSUMPTIONS,
        "waste_note": "Waste allowances are shown separately from the net quantity. Adjust waste_pct to change them.",
        "label": "Preliminary planning quantities from documented assumptions. Not a professional Bill of Quantities.",
    }


def calculate_cost(lines: list[dict], target_currency: Optional[str] = None, db=None) -> dict:
    """Cost a list of material lines.

    Each line: {quantity, waste_pct, unit_price, currency, unit, name}.
    A line total uses quantity_with_waste = quantity * (1 + waste_pct / 100).
    Lines with no price show "Price unavailable" and are not counted as zero-cost.
    """
    out_lines = []
    gross_entries = []
    net_entries = []
    waste_entries = []
    for line in lines:
        quantity = float(line.get("quantity") or 0)
        waste_pct = float(line.get("waste_pct") or 0)
        net = quantity
        waste_qty = quantity * waste_pct / 100
        gross = quantity + waste_qty
        price = line.get("unit_price")
        currency = line.get("currency") or "USD"
        line_total = round(gross * price, 2) if price is not None else None
        waste_cost = round(waste_qty * price, 2) if price is not None else None
        net_cost = round(net * price, 2) if price is not None else None
        gross_entries.append({"amount": line_total, "currency": currency})
        net_entries.append({"amount": net_cost, "currency": currency})
        waste_entries.append({"amount": waste_cost, "currency": currency})
        out_lines.append({
            "name": line.get("name", ""), "quantity": quantity, "unit": line.get("unit", ""),
            "waste_pct": waste_pct, "waste_quantity": round(waste_qty, 3),
            "quantity_with_waste": round(gross, 3), "unit_price": price, "currency": currency,
            "line_total": line_total,
            "price_display": "Price unavailable" if price is None else f"{currency} {price:,.2f}",
            "line_total_display": "Price unavailable" if line_total is None else f"{currency} {line_total:,.2f}",
            "price_status": line.get("price_status", ""),
            "price_source": line.get("price_source", ""),
            "price_updated_at": line.get("price_updated_at"),
        })
    materials = add_amounts(net_entries, target_currency, db)
    waste = add_amounts(waste_entries, target_currency, db)
    total = add_amounts(gross_entries, target_currency, db)
    return {
        "lines": out_lines,
        "materials_subtotal": materials,
        "waste_allowance": waste,
        "total": total,
        "missing_prices": sum(1 for line in lines if line.get("unit_price") is None),
        "note": "Estimated material cost only. Delivery, labour, professional fees and contingency are separate.",
    }
