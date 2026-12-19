"""Product intelligence for BEDROCK AI answers (rule-based, DEMO MODE).

The reader below uses keyword and pattern matching, not a language model. It
turns a construction question into requirements, finds real products in the
BEDROCK SUPPLY database, and returns prices only from product records. Missing
prices stay "Price unavailable".
"""
import math
import re

from sqlalchemy import select

from ..towns import TOWN_FACTORS
from . import products as product_service
from .constants import KEYWORD_CATEGORIES, REQUIREMENT_CATEGORIES
from .cost_intelligence import derive_requirements, calculate_cost
from .models import Product, Supplier
from .pricing import iso
from .substitutions import substitutions_for_requirements

WORD_NUMBERS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7}
STOPWORDS = {
    "find", "show", "me", "a", "an", "the", "in", "near", "around", "for", "of", "and", "or",
    "affordable", "cheap", "cheapest", "low", "cost", "budget", "best", "good", "please",
    "i", "need", "want", "to", "buy", "get", "products", "product", "suppliers", "supplier",
    "where", "can", "do", "with", "on", "at", "from", "my", "house", "home", "build", "building",
    "three", "bedroom", "bedrooms", "two", "four", "one", "five", "under", "below", "less", "than",
    "usd", "price", "prices", "costs", "available", "stock", "system", "systems", "zimbabwe",
}


def detect_town(text: str, explicit=None):
    if explicit:
        return explicit
    lowered = text.lower()
    for name in sorted(TOWN_FACTORS, key=len, reverse=True):
        if name.lower() in lowered:
            return name
    return None


def number_before(text: str, keyword: str, fallback=None):
    match = re.search(r"(\d+|one|two|three|four|five|six|seven)[- ]" + keyword, text.lower())
    if not match:
        return fallback
    token = match.group(1)
    return WORD_NUMBERS.get(token) or int(token)


def parse_question(question: str, town=None, max_price=None) -> dict:
    text = question.strip()
    lowered = text.lower()
    town_name = detect_town(text, town)
    price_match = re.search(r"(?:under|below|less than|max(?:imum)?|up to|budget of|budget is)\s*(?:usd\s*)?\$?\s*([\d,]+(?:\.\d+)?)", lowered)
    found_price = max_price
    if found_price is None and price_match:
        found_price = float(price_match.group(1).replace(",", ""))
    wants_cheap = bool(re.search(r"affordable|cheap|cheapest|low[\s-]?cost|budget", lowered))
    wants_premium = bool(re.search(r"premium|luxury|high[\s-]?end|top quality", lowered))
    in_stock_only = bool(re.search(r"in stock|available now|ready for delivery", lowered))
    categories = []
    for pattern, key in KEYWORD_CATEGORIES:
        if re.search(pattern, lowered) and key not in categories:
            categories.append(key)
    house_cues = bool(re.search(r"\bhouse\b|\bhome\b|\bbedrooms?\b|residential|bungalow|duplex|building\b", lowered))
    bedrooms = number_before(text, "bed", None)
    bathrooms = number_before(text, "bath", None)
    quality = "premium" if wants_premium else "basic" if re.search(r"\bbasic\b|\beconomy\b|\blow[\s-]?cost\b", lowered) else "standard"

    if re.search(r"\bsuppliers?\b|\bstockists?\b|\bdealers?\b|\bhardware stores?\b|where (can|to) (i )?buy", lowered):
        intent = "suppliers"
    elif (re.search(r"(what|which) (materials|products|supplies)|materials? (do|will|would) i need|materials? needed|material list|bill of materials", lowered)
          or (house_cues and re.search(r"\bbuild\b|\bconstruct\b|\bmaterials?\b", lowered))
          or (house_cues and categories and re.search(r"\bneed\b|\brequire\b", lowered))):
        intent = "materials"
    elif categories or house_cues and "solar" in lowered:
        intent = "products"
    elif re.search(r"\bsolar\b", lowered):
        intent = "products"
        categories = ["solar_equipment", "batteries", "inverters"]
    else:
        intent = "general"

    if "solar" in lowered and house_cues and "solar_equipment" not in categories:
        categories = ["solar_equipment", "batteries", "inverters"]

    words = [w for w in re.findall(r"[a-z0-9]+", lowered) if w not in STOPWORDS and len(w) > 1]
    return {
        "question": text, "intent": intent, "town": town_name, "max_price": found_price,
        "sort": "price_asc" if wants_cheap else "relevance", "quality": quality,
        "wants_premium": wants_premium, "in_stock_only": in_stock_only,
        "categories": categories, "house_cues": house_cues, "bedrooms": bedrooms,
        "bathrooms": bathrooms, "keywords": words, "solar": "solar" in lowered,
    }


def _contact_options(supplier: Supplier):
    out = []
    if supplier.contact_email:
        out.append({"type": "email", "label": supplier.contact_email, "href": f"mailto:{supplier.contact_email}"})
    if supplier.contact_phone:
        out.append({"type": "phone", "label": supplier.contact_phone, "href": f"tel:{re.sub(r'[^0-9+]', '', supplier.contact_phone)}"})
    if supplier.whatsapp:
        number = re.sub(r"[^0-9]", "", supplier.whatsapp)
        out.append({"type": "whatsapp", "label": supplier.whatsapp, "href": f"https://wa.me/{number}"})
    if supplier.website:
        out.append({"type": "website", "label": supplier.website, "href": supplier.website})
    return out


def _rank_product(product: Product, supplier: Supplier, town, quality, max_price):
    if product.availability == "out_of_stock":
        return -1000
    score = 0
    if town and supplier:
        if supplier.town == town:
            score += 5
        elif town in (supplier.service_areas or []):
            score += 3
    if product.price is not None:
        score += 2
    if not product.is_demo:
        score += 3
    score += {"in_stock": 3, "low_stock": 2, "on_order": 1}.get(product.availability, 0)
    preferred = {"basic": "economy", "premium": "premium", "standard": "standard"}.get(quality, "standard")
    if product.tier == preferred:
        score += 2
    if max_price is not None and product.price is not None and product.price > max_price:
        score -= 20
    return score


def match_requirement(db, requirement: dict, town=None, quality="standard", max_price=None):
    """Find matching products for one material requirement.

    Only products sold in the same unit can price the requirement. Products in
    the same category with another unit are shown as suggestions with a warning.
    """
    categories = requirement.get("categories") or [requirement["category_slug"]]
    suppliers = {s.id: s for s in db.scalars(select(Supplier))}
    candidates = []
    for slug in categories:
        candidates.extend(db.scalars(select(Product).where(Product.category_slug == slug)))
    # remove duplicates
    seen = set()
    unique = []
    for p in candidates:
        if p.id not in seen:
            seen.add(p.id)
            unique.append(p)
    same_unit = [p for p in unique if p.unit == requirement["unit"]]
    other_unit = [p for p in unique if p.unit != requirement["unit"]]

    def build_list(pool):
        pool = [p for p in pool if p.availability != "out_of_stock"]
        ranked = sorted(pool, key=lambda p: (
            -_rank_product(p, suppliers.get(p.supplier_id), town, quality, max_price),
            p.price is None, p.price or 0, p.name.lower()))
        return ranked

    ranked = build_list(same_unit)
    unit_mismatch = False
    if not ranked and other_unit:
        ranked = build_list(other_unit)
        unit_mismatch = True
    from .recommendations import explain as explain_recommendation
    recommendation_context = {"unit": requirement["unit"], "town": town, "quality": quality,
                              "max_price": max_price, "application": requirement.get("name")}
    options = []
    for p in ranked[:6]:
        supplier_obj = suppliers.get(p.supplier_id)
        item = product_service.product_out(db, p, supplier_obj)
        item["unit_matches_requirement"] = (not unit_mismatch) and p.unit == requirement["unit"]
        item["recommendation"] = explain_recommendation(p, supplier_obj, recommendation_context, same_unit)
        options.append(item)
    best = options[0] if options else None
    best_product = next((p for p in ranked if p.id == best["id"]), None) if best else None
    alternatives = {"economy": [], "standard": [], "premium": []}
    if best_product:
        alt = product_service.alternatives(db, best_product)
        alternatives = alt["tiers"]
    supplier = suppliers.get(best_product.supplier_id) if best_product else None
    return {
        "requirement": requirement,
        "recommended_product": best,
        "options": options,
        "alternatives": alternatives,
        "unit_mismatch": unit_mismatch,
        "supplier": (best["supplier"] if best else None),
        "supplier_contact": _contact_options(supplier) if supplier else [],
        "note": ("No product is listed in BEDROCK SUPPLY for this material yet. Price unavailable."
                 if not best else
                 ("Matching products use a different unit of measurement. Unit price and total are not calculated."
                  if unit_mismatch else "")),
    }


def _supplier_summary(materials):
    seen = {}
    for material in materials:
        best = material.get("recommended_product")
        if not best or not best.get("supplier"):
            continue
        sid = best["supplier"]["id"]
        if sid not in seen:
            seen[sid] = {"supplier": best["supplier"], "contact_options": material["supplier_contact"],
                         "products": []}
        seen[sid]["products"].append({
            "product_id": best["id"], "name": best["name"], "price_display": best["price_display"],
            "unit": best["unit"], "availability": best["availability"],
        })
    return list(seen.values())


def recommend_materials(db, model: dict, town=None, target_currency=None, filter_keys=None):
    """Quantity plan + matching products + costs for a structured building model."""
    model = dict(model)
    if town:
        model["town"] = town
    plan = derive_requirements(model)
    requirements = plan["requirements"]
    if filter_keys:
        wanted = set(filter_keys)
        requirements = [r for r in requirements if r["key"] in wanted]
    town = model.get("town")
    quality = model.get("quality", "standard")

    materials = []
    cost_lines = []
    for requirement in requirements:
        match = match_requirement(db, requirement, town=town, quality=quality)
        best = match["recommended_product"]
        unit_price = None
        currency = "USD"
        price_status = ""
        price_source = ""
        line_price_updated_at = None
        if best and best.get("unit_matches_requirement") and best.get("price") is not None:
            unit_price = best["price"]
            currency = best["currency"]
            price_status = best["price_status"]
            price_source = best.get("source", "")
            line_price_updated_at = best.get("last_updated")
        gross = requirement["quantity_with_waste"]
        estimated_total = round(gross * unit_price, 2) if unit_price is not None else None
        match.update({
            "unit_price": unit_price,
            "currency": currency,
            "unit_price_display": ("Price unavailable" if unit_price is None
                                   else f"{currency} {unit_price:,.2f} per {requirement['unit']}"),
            "estimated_total": estimated_total,
            "estimated_total_display": ("Price unavailable" if estimated_total is None
                                        else f"{currency} {estimated_total:,.2f}"),
            "price_status": price_status,
            "price_source": price_source,
            "price_updated_at": line_price_updated_at,
        })
        materials.append(match)
        cost_lines.append({
            "name": requirement["name"], "quantity": requirement["quantity"],
            "waste_pct": requirement["waste_pct"], "unit": requirement["unit"],
            "unit_price": unit_price, "currency": currency,
            "price_status": price_status, "price_source": price_source,
            "price_updated_at": line_price_updated_at,
        })

    totals = calculate_cost(cost_lines, target_currency, db)
    keys = [r["key"] for r in requirements]
    slugs = [r["category_slug"] for r in requirements]
    return {
        "project": plan["model"],
        "materials": materials,
        "totals": totals,
        "suppliers": _supplier_summary(materials),
        "substitutions": substitutions_for_requirements(keys, slugs),
        "assumptions": plan["assumptions"],
        "notes": [
            plan["label"],
            "Prices come from BEDROCK SUPPLY product records. Price unavailable means no reliable price was found.",
            "Delivery, labour, professional fees and contingency are not included.",
            "Structural substitutions must be reviewed by a qualified professional.",
        ],
        "label": plan["label"],
    }


def _friendly_price(products):
    out = []
    for product in products:
        out.append(product)
    return out


def answer_question(db, question: str, town=None, max_price=None, target_currency=None) -> dict:
    parsed = parse_question(question, town=town, max_price=max_price)
    base = {"question": question, "mode": "rule_based_demo",
            "label": "BEDROCK Intelligence (DEMO MODE: rule-based question reading, not an AI model). Prices come from BEDROCK SUPPLY records only."}
    town_name = parsed["town"]
    intent = parsed["intent"]

    if intent == "general":
        return {**base, "intent": "general",
                "answer": ("This question is not about construction materials or products, so no product recommendations are shown.",
                           )[0],
                "products": [], "suppliers": [], "suggestions": [
                    "Ask for a material list, for example: What materials do I need to build a three-bedroom house?",
                    "Search BEDROCK SUPPLY for products, suppliers or prices."],
                "notes": ["Simple questions are not overloaded with product cards."]}

    if intent == "suppliers":
        categories = parsed["categories"]
        category_slugs = []
        for key in categories:
            category_slugs.extend(REQUIREMENT_CATEGORIES.get(key, []))
        from .suppliers import discover_suppliers
        suppliers = []
        for slug in (category_slugs or [None]):
            for supplier in discover_suppliers(db, town=town_name, category_slug=slug):
                if supplier["id"] not in [s["id"] for s in suppliers]:
                    suppliers.append(supplier)
        if not suppliers and town_name:
            suppliers = [s for s in discover_suppliers(db, category_slug=(category_slugs[0] if category_slugs else None))
                         if town_name in s.get("service_areas", [])]
        for supplier in suppliers:
            full = db.get(Supplier, supplier["id"])
            supplier["contact_options"] = _contact_options(full)
            supplier["products"] = product_service.search_results(db, supplier_id=supplier["id"],
                                                                   category=(category_slugs[0] if category_slugs else None),
                                                                   limit=10)
        label = ", ".join(categories) or "building products"
        place = f" in or near {town_name}" if town_name else ""
        answer = (f"{len(suppliers)} supplier(s) for {label}{place} are listed in BEDROCK SUPPLY. "
                  "Supplier details are as submitted by each business; check the verification status before you order."
                  if suppliers else
                  f"No supplier for {label}{place} is listed in BEDROCK SUPPLY yet. "
                  "Do not assume a supplier or stock level that is not shown here.")
        return {**base, "intent": "suppliers", "answer": answer, "understood": parsed,
                "suppliers": suppliers, "products": []}

    house_plan = parsed["house_cues"] or (parsed["solar"] and parsed["bedrooms"])
    if intent == "materials" and (house_plan or parsed["categories"]):
        keys = []
        for key in parsed["categories"]:
            if key == "floor_tiles" and "wall_tiles" in parsed["categories"]:
                keys.append("floor_tiles")
            elif key == "bricks" and "blocks" in parsed["categories"]:
                keys.append("bricks")
                keys.append("blocks")
            else:
                keys.append(key)
        if "roofing" in keys and parsed["solar"]:
            keys += ["solar_equipment", "batteries", "inverters"]
        if parsed["solar"] and "solar_equipment" not in keys and not parsed["categories"]:
            keys += ["solar_equipment", "batteries", "inverters"]
        model = {
            "town": town_name or "Harare",
            "bedrooms": parsed["bedrooms"] or 3,
            "bathrooms": parsed["bathrooms"] or 2,
            "quality": parsed["quality"],
            "roof_type": "gable",
            "roof_material": "metal_sheets",
            "solar": parsed["solar"],
            "floor_area_m2": 0,
        }
        # If the user asked for specific materials but no house size, we still use
        # the documented default house model, and show the assumptions.
        result = recommend_materials(db, model, town=town_name, target_currency=target_currency,
                                     filter_keys=(keys if not parsed["house_cues"] else None))
        if keys and parsed["house_cues"] and not parsed["solar"]:
            # Keep the full house list, but put the asked material first.
            result["materials"].sort(key=lambda m: 0 if m["requirement"]["key"] in keys else 1)
        material_count = len(result["materials"])
        priced = sum(1 for m in result["materials"] if m["estimated_total"] is not None)
        answer = (f"A preliminary plan for a {model['bedrooms']}-bedroom house in {model['town']} needs "
                  f"{material_count} material lines. {priced} line(s) have a reliable price from BEDROCK SUPPLY. "
                  "Quantities use documented assumptions and waste is shown separately. "
                  "This is not a professional Bill of Quantities.")
        return {**base, "intent": "materials", "answer": answer, "understood": parsed, **result}

    # product search (also solar systems for a house)
    if parsed["solar"] and house_plan:
        model = {"town": town_name or "Harare", "bedrooms": parsed["bedrooms"] or 3,
                 "bathrooms": parsed["bathrooms"] or 2, "quality": parsed["quality"], "solar": True}
        result = recommend_materials(db, model, town=town_name, target_currency=target_currency,
                                     filter_keys=["solar_equipment", "batteries", "inverters"])
        return {**base, "intent": "materials", "answer":
                ("A solar system for a three-bedroom house is shown as solar panels, batteries and an inverter. "
                 "Sizes are preliminary assumptions; a solar installer must confirm them."),
                "understood": parsed, **result}

    category_slugs = []
    for key in parsed["categories"]:
        category_slugs.extend(REQUIREMENT_CATEGORIES.get(key, []))
    if not category_slugs:
        category_slugs = [None]
    filters = {"town": town_name, "max_price": parsed["max_price"] or max_price,
               "sort": parsed["sort"], "in_stock_only": parsed["in_stock_only"], "limit": 24}
    if parsed["wants_premium"]:
        filters["sort"] = "price_desc"
    found = []
    for slug in category_slugs:
        for item in product_service.search_results(db, category=slug, **filters):
            if item["id"] not in [x["id"] for x in found]:
                found.append(item)
    place = f" in or near {town_name}" if town_name else ""
    label = ", ".join(parsed["categories"]) or "products"
    answer = (f"Found {len(found)} {label} product(s){place} in BEDROCK SUPPLY."
              if found else
              f"No {label} product{place} is listed in BEDROCK SUPPLY yet. Price unavailable until a supplier publishes it.")
    return {**base, "intent": "products", "answer": answer, "understood": parsed,
            "products": found, "suppliers": [],
            "notes": ["Prices are taken from product records. Check the price status, last updated date and availability."]}


def natural_search(db, query: str, town=None, max_price=None) -> dict:
    parsed = parse_question(query, town=town, max_price=max_price)
    result = answer_question(db, query, town=town, max_price=max_price)
    return {"query": query, "understood": parsed, "result": result}
