"""Rule-based project assistant for BEDROCK AI (DEMO MODE when no external model is used).

It reads project context (saved design, saved estimate, materials, land listing,
professional directory) and answers using stored records and documented rules.
It never invents ownership, stock, prices, qualifications or approvals.
"""
import re
from typing import Optional

from ..estimation import engine as estimation_engine
from ..professionals import service as professionals_service
from ..supply import intelligence as supply_intelligence

SOURCE_LABELS = {
    "verified_database": "Verified database information (a recorded BEDROCK record; the record's own verification status applies)",
    "calculated_estimate": "Calculated estimate (from documented formulas; preliminary, not certified)",
    "ai_generated": "AI-generated suggestion (from a configured language model; check before use)",
    "external_information": "External information (general knowledge, not checked by BEDROCK)",
    "unverified_assumption": "Unverified assumption (defaults or general guidance, not confirmed for your situation)",
}

TERMS = {
    "quantity surveyor": "A quantity surveyor measures building work, prepares cost plans and bills of quantities, and helps control project costs. In Zimbabwe they are often registered with a professional body; BEDROCK does not verify registration unless a verification step is recorded.",
    "bill of quantities": "A Bill of Quantities (BoQ) is a detailed, measured list of work items and quantities prepared for pricing and contracts. BEDROCK material lists are preliminary planning quantities, not a certified BoQ.",
    "preliminary estimate": "A preliminary estimate is an early cost indication based on assumptions, areas and sample prices. It is not a quotation and not a certified cost plan.",
    "rebar": "Reinforcing bar (rebar) is steel bar placed in concrete to carry tension. Bar size and spacing must be designed by a qualified structural engineer.",
    "reticulated water": "A connection to a piped council or utility water supply. Check the local authority and the actual stand before relying on it.",
    "zoning": "Zoning is the local authority's rule for what may be built on a stand. BEDROCK can only show zoning text a seller supplied and checked; it cannot confirm zoning.",
    "title deed": "The legal document showing ownership of registered land. Ownership must be checked by a legal practitioner and the Deeds Office; BEDROCK does not verify ownership unless a verification record says exactly what was checked.",
    "structural engineer": "A civil/structural engineer designs and checks load-bearing elements such as foundations, slabs, beams and roofs. A roof or wall substitution must be reviewed by one.",
    "difference between quotation and estimate": "A quotation is a supplier's or contractor's offered price. An estimate is a calculated prediction based on assumptions. BEDROCK estimates are preliminary.",
    "solar inverter": "An inverter changes direct current (DC) from solar panels or batteries to alternating current (AC) for household use. Sizing needs a qualified solar installer.",
    "contiguous": "Contiguous means touching or sharing a boundary. A contiguous stand shares at least one boundary with another stand.",
}


def _source(kind: str, detail: str) -> dict:
    return {"type": kind, "label": SOURCE_LABELS[kind], "detail": detail}


def _detect(question: str) -> str:
    q = question.lower()
    if re.search(r"exceed|over ?budget|overrun|why .*budget|budget .*(over|exceed|higher)|cost .*more than", q):
        return "budget"
    if re.search(r"what can i build|can i build|build on (this|my|the) (land|plot|stand)|zoning|plot .*suitable|land .*suitable|what .* on this land", q):
        return "land"
    if re.search(r"what professionals|which professionals|who (do|would|will) i need|professionals .*need|need .* (architect|engineer|surveyor|contractor)|who should i (hire|appoint)|quantity surveyor.*do|what does .* do", q):
        if re.search(r"what does .* do\b", q) and not re.search(r"professional|need|hire", q):
            return "term"
        return "professionals"
    if re.search(r"what should happen next|what next|next step|what do i do next|where (do|should) i start|how do i start|what now", q):
        return "next_steps"
    if re.search(r"maintain|maintenance|repair|service the|replace .* roof|gutters|repaint|how often .* (paint|service)", q):
        return "maintenance"
    if re.search(r"how long .* (take|build)|timeline|programme|schedule|how many weeks|how many months", q):
        return "timeline"
    if re.search(r"^(what is|what are|define|meaning of|what does .* mean)\b", q):
        return "term"
    if re.search(r"summar|status of my project|overview of my project|where is my project", q):
        return "project_summary"
    return "supply"


def _fmt_money(value, currency):
    if value is None:
        return "Not combined (no stored conversion rate)"
    return f"{currency or 'USD'} {value:,.2f}"


def _land_answer(context: dict, question: str) -> dict:
    listing = context.get("listing")
    sources = [_source("unverified_assumption", "General planning guidance is not a zoning certificate or approval.")]
    if not listing:
        answer = ("I do not have a selected land listing, so I cannot check what is recorded for a specific stand. "
                  "Open BEDROCK Land, select a listing, then ask again. In general, what you can build depends on the "
                  "local authority's zoning, the stand's size and shape, access, services and any environmental rules. "
                  "BEDROCK does not confirm zoning or ownership. Useful evidence: zoning certificate or council letter, "
                  "survey diagram, title deed, site survey and services connection letter.")
        return {"intent": "land", "answer": answer, "structured": {"listing": None, "checks_needed": [
            "Zoning certificate or written planning confirmation from the local authority",
            "Survey diagram and boundary beacons", "Title deed checked by a legal practitioner",
            "Services: water, electricity, sewer or septic, storm drainage",
            "Site survey for slope, access and environmental restrictions",
        ]}, "sources": sources, "assumptions": ["No listing selected in this conversation."]}
    v = listing.get("verification") or {}
    sources.insert(0, _source("verified_database", f"Land listing #{listing['id']} record and verification history."))
    recorded = []
    for label, key in (("Category", "category"), ("Size", "size_m2"), ("Road access", "road_access"),
                       ("Water", "water"), ("Electricity", "electricity"), ("Sewer", "sewer"),
                       ("Zoning", "zoning"), ("Zoning source", "zoning_source"),
                       ("Environmental notes", "environmental_notes")):
        value = listing.get(key)
        if key == "size_m2" and value:
            value = f"{value:,.0f} m²"
        recorded.append(f"{label}: {value if value not in (None, '') else 'not recorded'}")
    verified_text = ("This listing is VERIFIED WITHIN A STATED SCOPE. " if v.get("verified_within_scope")
                     else f"This listing is NOT verified (status: {v.get('label', listing.get('verification_label'))}). ")
    if v.get("verified_within_scope"):
        verified_text += (f"What was checked: {v.get('what_checked') or 'not recorded'}. Scope: {v.get('scope') or 'not recorded'}. "
                          f"Evidence: {v.get('evidence') or 'not recorded'}. Checked by: {v.get('checked_by') or 'not recorded'} at {v.get('checked_at') or 'unknown time'}. ")
    answer = (f"For listing #{listing['id']} ({listing['title']}) in {listing.get('neighbourhood') or listing['town']}, {listing.get('province') or ''}: "
              + verified_text
              + "Recorded facts: " + "; ".join(recorded) + ". "
              + "General guidance: a residential stand is often used for a house subject to the local authority's zoning, "
              "coverage rules, access and services. BEDROCK cannot confirm that a house, multi-storey building, commercial use "
              "or subdivision is permitted on this stand. Ask the local authority for a zoning certificate or written planning "
              "confirmation, and have a land surveyor confirm boundaries and levels before you design or buy.")
    return {"intent": "land", "answer": answer,
            "structured": {"listing": listing, "checks_needed": [
                "Zoning certificate or written planning confirmation from the local authority",
                "Survey diagram and boundary beacons confirmed by a land surveyor",
                "Title deed and seller authority checked by a legal practitioner",
                "Site survey for slope, access, drainage and environmental restrictions",
            ]},
            "sources": sources,
            "assumptions": ["General planning guidance only; not legal advice, not a zoning certificate and not an approval."]}


def _professionals_answer(db, question: str, context: dict) -> dict:
    q = question.lower()
    categories = []
    if re.search(r"land|plot|stand|buy", q):
        categories += [("agent", "Property agent"), ("builder", "Land surveyor (via an other_professional account)")]
    if re.search(r"solar|electrical|electric", q):
        categories += [("builder", "Electrical contractor / builder")]
    if re.search(r"build|house|home|construct|project|design|architect|engineer|surveyor|need", q) or not categories:
        categories += [("architect", "Architect"), ("engineer", "Civil/structural engineer"),
                       ("quantity_surveyor", "Quantity surveyor"), ("builder", "Contractor / builder"),
                       ("project_manager", "Project manager")]
    # de-duplicate keeping order
    seen = set()
    needed = []
    for cat, label in categories:
        key = cat + label
        if key in seen:
            continue
        seen.add(key)
        needed.append((cat, label))
    directory = []
    for cat, label in needed:
        found = professionals_service.discover(db, category=cat, q=None)[:5]
        directory.append({"category": cat, "label": label, "registered_count": len(found),
                          "note": "Registered account only unless verified steps are shown.",
                          "professionals": [{"user_id": p["user_id"], "display_name": p["display_name"],
                                             "business_name": p["business_name"], "city": p["city"],
                                             "verified_steps": p["verified_steps"], "categories": [c["category"] for c in p["categories"]]}
                                            for p in found]})
    answer = ("A typical house project in Zimbabwe may need: an architect (or draughtsperson) for designs and council submission; "
              "a civil/structural engineer for foundations and structural elements; a quantity surveyor for cost control and a bill of quantities; "
              "a registered contractor/builder for construction; and a project manager for programme and coordination. "
              "Depending on the site and services you may also need a land surveyor, electrician, plumber, solar installer or geotechnical specialist. "
              "The directory counts below are registered BEDROCK accounts; only recorded verification steps have been checked by an administrator. "
              "Ask each professional for their registration details and insurance directly.")
    return {"intent": "professionals", "answer": answer, "structured": {"needed": [
        {"category": cat, "label": label} for cat, label in needed], "directory": directory},
        "sources": [_source("verified_database", "Professional directory records (self-submitted details plus recorded verification steps)."),
                    _source("unverified_assumption", "General guidance on typical project roles; confirm scope and qualifications directly.")],
        "assumptions": ["Typical project roles only. Which professionals you legally need depends on the project and local rules."]}


def _budget_answer(context: dict) -> dict:
    project = context.get("project")
    sources = []
    if not project:
        return {"intent": "budget_analysis", "answer": "Select a project first so I can look at its saved estimate and budget. I will not guess why costs changed without records.",
                "structured": {"budget_analysis": None}, "sources": [_source("verified_database", "No project context supplied.")],
                "assumptions": []}
    estimate = project.get("estimate")
    budget = project.get("budget")
    sources.append(_source("verified_database", f"Project #{project['id']} saved design/estimate inputs."))
    if not estimate:
        return {"intent": "budget_analysis",
                "answer": "This project has no saved estimate yet, so there is no cost breakdown to compare with a budget. Open BEDROCK Estimate, calculate a preliminary estimate and save it to the project. Then ask again.",
                "structured": {"budget_analysis": {"project_id": project["id"], "estimate": None, "budget": budget}},
                "sources": sources, "assumptions": ["No estimate was invented."]}
    totals = estimate["totals"]
    total = totals.get("total")
    currency = totals.get("currency")
    sources.append(_source("calculated_estimate", f"Saved estimate #{estimate['id']} with {len(estimate.get('top_cost_drivers') or [])} leading line(s)."))
    sources.append(_source("unverified_assumption", "Estimate includes sample benchmark rates and assumptions; check each line's source and confidence."))
    drivers = estimate.get("top_cost_drivers") or []
    driver_text = "; ".join(
        f"{d['item_description']} ({_fmt_money(d['total_price'], d['currency'])}, {d['group']}, {d['confidence']} confidence)"
        for d in drivers[:5]) or "no priced lines"
    analysis = {"estimate_id": estimate["id"], "total": total, "currency": currency,
                "subtotals": totals.get("subtotals"), "budget": budget, "top_cost_drivers": drivers,
                "status": None, "variance": None}
    if not budget:
        answer = (f"The latest saved estimate #{estimate['id']} totals {_fmt_money(total, currency)}. "
                  f"Largest cost lines: {driver_text}. No budget is stored on the project or estimate inputs, so I cannot say it is over budget. "
                  "Add a budget in BEDROCK Estimate to compare like-for-like.")
        return {"intent": "budget_analysis", "answer": answer,
                "structured": {"budget_analysis": analysis}, "sources": sources,
                "assumptions": ["No budget comparison was made because no budget is stored."]}
    amount = budget.get("amount")
    budget_currency = budget.get("currency") or "USD"
    answer = (f"The latest saved estimate #{estimate['id']} totals {_fmt_money(total, currency)}. "
              f"The stored budget is {_fmt_money(amount, budget_currency)}. ")
    if total is not None and currency == budget_currency:
        variance = round(total - amount, 2)
        analysis.update(status="over_budget" if variance > 0 else "under_budget", variance=variance)
        if variance > 0:
            answer += (f"The estimate is {_fmt_money(variance, currency)} ({variance / amount * 100:.1f}%) over budget. "
                       f"Largest cost lines to review: {driver_text}. Check quantities, assumptions and sample rates first; "
                       "then request real supplier quotations for the biggest lines and review quality/finish choices. "
                       "This is a preliminary estimate, so the gap may come from assumptions rather than real market prices.")
        else:
            answer += (f"The estimate is {_fmt_money(abs(variance), currency)} under budget on current assumptions. "
                       f"Keep a contingency and confirm with real quotations. Largest lines: {driver_text}.")
    else:
        analysis.update(status="not_comparable")
        answer += ("The budget and the estimate are not in the same currency and no stored conversion rate is available, "
                   "so I cannot calculate an overrun. Largest lines: " + driver_text + ".")
    return {"intent": "budget_analysis", "answer": answer,
            "structured": {"budget_analysis": analysis}, "sources": sources,
            "assumptions": ["Overrun analysis compares a preliminary estimate with the stored budget; it is not an audit of actual spending."]}


def _next_steps_answer(context: dict) -> dict:
    project = context.get("project")
    steps = []
    if not project:
        steps = ["Create a project (name and town) so designs, estimates and materials stay together.",
                 "Find a plot or house in BEDROCK Land and check its verification record and due diligence checklist.",
                 "Describe your building in BEDROCK Architect and save a preliminary concept to the project.",
                 "Calculate a preliminary estimate in BEDROCK Estimate and compare it with your budget.",
                 "Use BEDROCK SUPPLY to build a materials list and request quotations from suppliers.",
                 "Find registered professionals in BEDROCK Professionals and request quotations."]
    else:
        if not project.get("design"):
            steps.append("Save a design concept to this project in BEDROCK Architect.")
        if not project.get("estimate"):
            steps.append("Calculate and save a preliminary estimate for the project in BEDROCK Estimate.")
        if (project.get("materials") or {}).get("line_count", 0) == 0:
            steps.append("Add materials from the design to the project materials list in BEDROCK SUPPLY.")
        if (project.get("materials") or {}).get("missing_prices", 0):
            steps.append("Some material lines have no reliable price. Choose products or request quotations so prices are real and dated.")
        if not steps:
            steps = ["Check the latest estimate against your budget and review the largest cost lines.",
                     "Request quotations for the largest material lines and compare delivery and lead times.",
                     "Ask a registered professional to review the concept and structural assumptions before construction.",
                     "Agree a programme, payment schedule and site supervision before work starts."]
        if project.get("design") and (project.get("design") or {}).get("brief", {}).get("budget") is None and not project.get("budget"):
            steps.append("Set a budget in your design brief or estimate inputs so BEDROCK can compare it with the estimate.")
    return {"intent": "next_steps", "answer": "Suggested next steps for " + (f"project '{project['name']}'" if project else "starting a project") + ":\n- " + "\n- ".join(steps),
            "structured": {"next_steps": steps, "project_id": project["id"] if project else None},
            "sources": [_source("verified_database", "Saved project records used to choose the steps."),
                        _source("unverified_assumption", "Workflow guidance is general and not professional or legal advice.")],
            "assumptions": ["Workflow guidance only; timing and requirements depend on your project and local authority."]}


def _maintenance_answer(question: str, context: dict) -> dict:
    steps = ["Keep gutters, downpipes and roof drainage clear, especially before the rainy season.",
             "Check roof sheets, fixings, flashings and ridges for movement or corrosion after heavy rain or wind.",
             "Re-paint exterior walls and timber on the interval recommended by the product supplier; fix cracks and damp first.",
             "Service electrical DB, earth leakage and geyser/solar equipment through a qualified person.",
             "Check plumbing for leaks, service water tanks and pumps, and test borehole or booster equipment.",
             "Keep a simple maintenance log with dates, receipts and contractor names."]
    project = context.get("project")
    answer = ("A practical maintenance checklist" + (f" for project '{project['name']}'" if project else "") + ":\n- " + "\n- ".join(steps) +
              "\nBEDROCK has no record of the condition of your building unless you add it, so this is general guidance, not an inspection.")
    return {"intent": "maintenance", "answer": answer, "structured": {"checklist": steps},
            "sources": [_source("unverified_assumption", "General maintenance guidance; not an inspection or a warranty.")],
            "assumptions": ["General guidance only. Follow manufacturers' instructions and use qualified trades."]}


def _timeline_answer(context: dict) -> dict:
    project = context.get("project") or {}
    estimate = project.get("estimate")
    if estimate and (estimate.get("timeline") or {}):
        pass
    lines = []
    if estimate:
        # timeline is not stored in summary; recompute a preliminary range from area/quality when available.
        area = estimate.get("floor_area_m2") or 0
        quality = estimate.get("quality") or "standard"
        factor = {"basic": 0.9, "standard": 1.0, "premium": 1.15}.get(quality, 1.0)
        weeks = max(8, int((area / 25 * factor) + 0.999)) if area else None
        if weeks:
            lines.append(f"From the saved estimate's floor area ({area:.0f} m2, {quality} finish), a preliminary build period is about {weeks} week(s).")
    if not lines:
        lines.append("A typical small house build often takes about 4 to 8 months on site, but this depends on size, design, approvals, weather, cash flow and contractor capacity.")
    lines.append("Add design and approval time separately: council scrutiny and professional drawing time vary by local authority.")
    answer = " ".join(lines) + " This is a planning guide, not a programme or a promise. BEDROCK Estimate gives a calculated timeline with its assumptions."
    return {"intent": "timeline", "answer": answer,
            "structured": {"timeline_guidance": lines},
            "sources": [_source("calculated_estimate", "Timeline derived from saved estimate floor area and quality using the documented formula."),
                        _source("unverified_assumption", "General build duration guidance; actual duration is not guaranteed.")],
            "assumptions": ["Excludes design, approvals, dry-out periods and delays."]}


def _term_answer(question: str, context: dict) -> dict:
    q = question.lower()
    for term, definition in TERMS.items():
        if term in q:
            return {"intent": "term", "answer": definition, "structured": {"term": term, "definition": definition},
                    "sources": [_source("external_information", "General construction terminology. Not project-specific advice.")],
                    "assumptions": []}
    return {"intent": "general", "answer": "I can explain common construction terms. Try asking 'What is a bill of quantities?' or 'What does a quantity surveyor do?'. For your project, save a design or estimate so I can use your records.",
            "structured": {"terms_available": sorted(TERMS)}, "sources": [],
            "assumptions": []}


def _project_summary_answer(context: dict) -> dict:
    project = context.get("project")
    if not project:
        return {"intent": "project_summary", "answer": "No project is selected. Choose one of your projects so I can summarise its saved design, estimate and materials.",
                "structured": {"project": None}, "sources": [_source("verified_database", "Project list for this account.")], "assumptions": []}
    design = project.get("design")
    estimate = project.get("estimate")
    materials = project.get("materials") or {}
    parts = [f"Project '{project['name']}' in {project['town']}."]
    parts.append(f"Design: {design['name']} ({design['concept']}, {design['style']} style, version {design['version']})." if design else "Design: none saved yet.")
    if estimate:
        t = estimate["totals"]
        parts.append(f"Latest estimate #{estimate['id']}: " + (_fmt_money(t.get("total"), t.get("currency")) if t.get("total") is not None else "not combined (mixed currencies without a stored rate)") + ".")
    else:
        parts.append("Estimate: none saved yet.")
    parts.append(f"Materials list: {materials.get('line_count', 0)} line(s), {materials.get('priced_line_count', 0)} with a price.")
    return {"intent": "project_summary", "answer": " ".join(parts), "structured": {"project": project},
            "sources": [_source("verified_database", "Saved project, design, estimate and materials records."),
                        _source("calculated_estimate", "Stored estimate totals from the last saved calculation.")],
            "assumptions": ["Summary reflects saved records only; unsaved screen changes are not included."]}


def rule_answer(db, question: str, context: dict, town=None, max_price=None, target_currency=None) -> dict:
    """Produce a structured rule-based answer. Always returns intent, answer, structured, sources, assumptions."""
    intent = _detect(question)
    if intent == "land":
        return _land_answer(context, question)
    if intent == "professionals":
        return _professionals_answer(db, question, context)
    if intent == "budget":
        return _budget_answer(context)
    if intent == "next_steps":
        return _next_steps_answer(context)
    if intent == "maintenance":
        return _maintenance_answer(question, context)
    if intent == "timeline":
        return _timeline_answer(context)
    if intent == "term":
        return _term_answer(question, context)
    if intent == "project_summary":
        return _project_summary_answer(context)

    # Supply / product / material questions reuse the BEDROCK SUPPLY intelligence module.
    result = supply_intelligence.answer_question(db, question, town=town, max_price=max_price,
                                                 target_currency=target_currency)
    sub_intent = result.get("intent", "general")
    structured = {k: v for k, v in result.items() if k not in ("answer", "label", "mode", "question")}
    sources = []
    assumptions = []
    if sub_intent == "general":
        structured["suggestions"] = result.get("suggestions") or []
        project = context.get("project")
        if project:
            summary = _project_summary_answer(context)
            answer = (result.get("answer", "") + " " + summary["answer"]).strip()
            return {"intent": "general", "answer": answer, "structured": structured,
                    "sources": summary["sources"], "assumptions": ["The question was not about materials or products; project facts come from saved records."]}
        return {"intent": "general", "answer": result.get("answer", ""), "structured": structured,
                "sources": [_source("unverified_assumption", "Question did not match stored project or product data; no construction claim was made.")],
                "assumptions": ["Suggestions are general; nothing was invented."]}
    if sub_intent in ("materials", "design_materials"):
        sources.append(_source("verified_database", "BEDROCK SUPPLY product and supplier records used for matches."))
        sources.append(_source("calculated_estimate", f"Material quantities, waste and totals for {len(result.get('materials') or [])} line(s)."))
        sources.append(_source("unverified_assumption", "Quantity formulas and default house assumptions; not a professional Bill of Quantities."))
        for note in result.get("notes") or []:
            assumptions.append(note)
        for key, value in (result.get("assumptions") or {}).items():
            assumptions.append(f"{key}: {value}")
    elif sub_intent == "products":
        sources.append(_source("verified_database", f"{len(result.get('products') or [])} product record(s) from BEDROCK SUPPLY."))
        sources.append(_source("unverified_assumption", "Prices and availability depend on supplier records; check status, date and stock."))
    elif sub_intent == "suppliers":
        sources.append(_source("verified_database", f"{len(result.get('suppliers') or [])} supplier record(s) from BEDROCK SUPPLY."))
        sources.append(_source("unverified_assumption", "Supplier details are self-submitted; check the recorded verification status."))
    mode = "rule_based_demo"
    label = result.get("label") or "BEDROCK Intelligence (DEMO MODE: rule-based question reading, not an AI model)."
    return {"intent": sub_intent, "answer": result.get("answer", ""), "structured": structured,
            "sources": sources, "assumptions": assumptions[:20], "label": label, "rule_mode": mode}
