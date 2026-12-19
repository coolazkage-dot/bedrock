"""Project context for BEDROCK AI. Built only from records the user is allowed to see."""
from typing import Optional

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..designs.models import Design
from ..estimation.models import Estimate
from ..land import service as land_service
from ..models import Listing, Project, User
from ..security import can_access_project
from ..supply import project_materials as materials_service
from ..supply.models import ProjectMaterial


def _num(value):
    return round(value, 2) if isinstance(value, (int, float)) else value


def _estimate_summary(estimate: Estimate) -> dict:
    result = estimate.result or {}
    totals = result.get("totals") or {}
    lines = result.get("lines") or []
    priced = [l for l in lines if isinstance(l, dict) and l.get("total_price") is not None]
    priced.sort(key=lambda l: -(l.get("total_price") or 0))
    return {
        "id": estimate.id, "name": estimate.name, "saved_at": estimate.created_at.isoformat() + "Z" if estimate.created_at else None,
        "town": estimate.town, "floor_area_m2": estimate.floor_area_m2, "quality": estimate.quality,
        "totals": {"total": totals.get("total"), "currency": totals.get("currency"),
                   "subtotals": totals.get("subtotals") or {},
                   "notes": totals.get("notes") or []},
        "by_group": result.get("by_group") or {},
        "budget": result.get("budget"),
        "top_cost_drivers": [
            {"item_description": l.get("item_description"), "group": l.get("group"),
             "total_price": l.get("total_price"), "currency": l.get("currency"),
             "source": l.get("source"), "confidence": l.get("confidence")}
            for l in priced[:6]
        ],
        "label": result.get("label", ""),
        "inputs": estimate.inputs or {},
    }


def build_context(db: Session, user: Optional[User], project_id: Optional[int] = None,
                  listing_id: Optional[int] = None) -> dict:
    context = {"projects": [], "project": None, "listing": None,
               "generated_from": "BEDROCK database records only"}
    if user is not None:
        projects = [p for p in db.scalars(select(Project).order_by(Project.id)) if can_access_project(db, p, user)]
        context["projects"] = [{"id": p.id, "name": p.name, "town": p.town} for p in projects]
    if project_id is not None:
        if user is None:
            raise HTTPException(401, "Sign in to use project context.")
        project = db.get(Project, project_id)
        if not project or not can_access_project(db, project, user):
            raise HTTPException(404, "Project not found.")
        design = db.scalar(select(Design).where(Design.project_id == project.id).order_by(Design.updated_at.desc()))
        estimate = db.scalar(select(Estimate).where(Estimate.project_id == project.id).order_by(Estimate.id.desc()))
        items = list(db.scalars(select(ProjectMaterial).where(ProjectMaterial.project_id == project.id)
                                .order_by(ProjectMaterial.id)))
        cost = materials_service.project_cost(db, project.id)
        material_lines = []
        for item in items[:40]:
            gross = item.quantity * (1 + (item.waste_pct or 0) / 100)
            material_lines.append({
                "id": item.id, "name": item.name, "requirement_key": item.requirement_key,
                "quantity": item.quantity, "quantity_with_waste": round(gross, 2), "unit": item.unit,
                "unit_price": item.unit_price, "currency": item.currency, "line_total": _num(item.unit_price * gross) if item.unit_price is not None else None,
                "price_status": item.price_status, "price_source": item.price_source,
                "origin": item.origin, "status": item.status, "delivery_status": item.delivery_status,
                "product_id": item.product_id,
            })
        project_ctx = {
            "id": project.id, "name": project.name, "town": project.town,
            "design": None, "estimate": _estimate_summary(estimate) if estimate else None,
            "materials": {
                "line_count": len(items),
                "priced_line_count": sum(1 for i in items if i.unit_price is not None),
                "total": cost.get("total"), "missing_prices": cost.get("missing_prices"),
                "lines": material_lines,
            },
            "budget": None,
            "data_notes": [
                "Designs are preliminary concepts, not construction drawings.",
                "Estimates are preliminary calculations, not certified Bills of Quantities.",
                "Material prices come from supplier records; check price status and date.",
            ],
        }
        if design:
            project_ctx["design"] = {
                "id": design.id, "name": design.name, "concept": design.concept_name or design.concept_id,
                "style": design.style, "roof": design.roof, "version": design.version,
                "brief": design.brief or {}, "room_count": len((design.layout or {}).get("rooms") or []),
                "label": "Preliminary concept saved by the user.",
            }
        budget = None
        if design and isinstance(design.brief, dict):
            budget = design.brief.get("budget")
        if budget is None and estimate and isinstance(estimate.inputs, dict):
            budget = estimate.inputs.get("budget")
        if budget is not None:
            project_ctx["budget"] = {"amount": budget, "currency": (estimate.inputs.get("budget_currency") if estimate else None) or "USD",
                                     "source": "Saved design brief or estimate inputs"}
        context["project"] = project_ctx
    elif project_id is None and user is not None:
        # Default to the first accessible project only if it is the only one? No: keep context explicit.
        pass

    if listing_id is not None:
        listing = db.get(Listing, listing_id)
        if listing and land_service.listing_visible(listing, user):
            context["listing"] = land_service.listing_out(db, listing, include_detail=True)
    return context
