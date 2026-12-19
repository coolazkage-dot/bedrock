"""API routes: product intelligence for AI answers, design material plans, natural search and substitutions."""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Project, User
from ..security import can_access_project, current_user, optional_user
from . import intelligence
from . import project_materials as materials_service
from .categories import ensure_categories
from .cost_intelligence import ASSUMPTIONS
from .models import Product
from .schemas import AskIn, BuildingModelIn
from .substitutions import list_substitutions

router = APIRouter(tags=["intelligence"])


def _add_ai_materials(db: Session, project_id: int, result: dict) -> int:
    """Add the recommended products from an AI materials answer to a project materials list."""
    added = 0
    for entry in result.get("materials", []):
        req = entry["requirement"]
        best = entry.get("recommended_product")
        if not best or not best.get("unit_matches_requirement"):
            continue
        materials_service.add_material(db, project_id, {
            "name": req["name"], "requirement_key": req["key"],
            "category_slug": req["category_slug"], "quantity": req["quantity"],
            "unit": req["unit"], "waste_pct": req["waste_pct"], "product_id": best["id"],
            "notes": req["assumption"][:300],
        }, origin="ai")
        added += 1
    return added


@router.post("/intelligence/ask")
def ask(body: AskIn, user: Optional[User] = Depends(optional_user), db: Session = Depends(get_db)):
    """Answer a construction question with a material list, quantities and real product matches.

    Public. If `project_id` is sent with a valid sign-in, matched products are
    added to that project's materials list.
    """
    ensure_categories(db)
    if body.project_id is not None:
        if not user:
            raise HTTPException(401, "Sign in to add recommendations to a project.")
        project = db.get(Project, body.project_id)
        if not project or not can_access_project(db, project, user):
            raise HTTPException(404, "Project not found.")
        result = intelligence.answer_question(db, body.question, town=body.town, max_price=body.max_price)
        added = 0
        if result.get("intent") == "materials":
            added = _add_ai_materials(db, body.project_id, result)
        return {**result, "project_id": body.project_id, "added_to_project": added}
    return intelligence.answer_question(db, body.question, town=body.town, max_price=body.max_price)


@router.post("/projects/{project_id}/materials/from-ask")
def ask_add_to_project(project_id: int, body: AskIn, user: User = Depends(current_user),
                       db: Session = Depends(get_db)):
    """Ask a construction question and add the matched products to a project materials list."""
    ensure_categories(db)
    project = db.get(Project, project_id)
    if not project or not can_access_project(db, project, user):
        raise HTTPException(404, "Project not found.")
    result = intelligence.answer_question(db, body.question, town=body.town, max_price=body.max_price)
    added = 0
    if result.get("intent") == "materials":
        added = _add_ai_materials(db, project_id, result)
    return {**result, "project_id": project_id, "added_to_project": added}


@router.post("/intelligence/design-materials")
def design_materials(body: BuildingModelIn, user: Optional[User] = Depends(optional_user),
                     db: Session = Depends(get_db)):
    """Material quantities, product matches, alternatives and costs for a structured building model (BEDROCK ARCHITECT)."""
    ensure_categories(db)
    model = body.model_dump(exclude={"project_id", "add_to_project"})
    result = intelligence.recommend_materials(db, model, town=model.get("town"))
    answer = (f"Material plan for a {model['bedrooms']}-bedroom, {result['project']['floor_area_m2']:.0f} m2 house "
              f"in {result['project']['town']}. {len(result['materials'])} material lines; "
              "quantities use documented assumptions and are not a professional Bill of Quantities.")
    out = {"intent": "design_materials", "answer": answer, "mode": "rule_based_demo", **result}
    if body.add_to_project:
        if body.project_id is None:
            raise HTTPException(422, "Send project_id with add_to_project.")
        if not user:
            raise HTTPException(401, "Sign in to add materials to a project.")
        project = db.get(Project, body.project_id)
        if not project or not can_access_project(db, project, user):
            raise HTTPException(404, "Project not found.")
        out["added_to_project"] = _add_ai_materials(db, body.project_id, result)
        out["project_id"] = body.project_id
    return out


@router.post("/projects/{project_id}/materials/from-design-with-products")
def design_materials_for_project(project_id: int, body: BuildingModelIn,
                                 user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Create design material lines for a project and select the best matching product for each line."""
    ensure_categories(db)
    project = db.get(Project, project_id)
    if not project or not can_access_project(db, project, user):
        raise HTTPException(404, "Project not found.")
    model = body.model_dump(exclude={"project_id", "add_to_project"})
    result = intelligence.recommend_materials(db, model, town=model.get("town"))
    plan, created = materials_service.add_from_design(db, project_id, model)
    selected = 0
    by_key = {m["requirement"]["key"]: m for m in result["materials"]}
    for item in created:
        match = by_key.get(item.requirement_key)
        if not match:
            continue
        best = match.get("recommended_product")
        if not best or not best.get("unit_matches_requirement"):
            continue
        product = db.get(Product, best["id"])
        if product and product.unit == item.unit:
            item.product_id = product.id
            item.unit_price = product.price
            item.currency = product.currency
            item.price_status = product.price_status
            item.price_source = product.source
            item.price_updated_at = product.last_updated
            selected += 1
    db.commit()
    return {"project_id": project_id, "created": len(created), "selected_products": selected,
            "cost": materials_service.project_cost(db, project_id),
            "materials": [materials_service.material_out(i) for i in created],
            "assumptions": plan["assumptions"],
            "label": result["label"]}


@router.get("/supply/natural-search")
def natural_search(q: str = Query(..., min_length=2, max_length=400), town: Optional[str] = None,
                   max_price: Optional[float] = None, db: Session = Depends(get_db)):
    """Plain-language product or supplier search, for example 'Find affordable roofing sheets in Gweru'."""
    ensure_categories(db)
    return intelligence.natural_search(db, q, town=town, max_price=max_price)


@router.get("/supply/substitutions")
def get_substitutions(category: Optional[str] = None):
    return list_substitutions(category)


@router.get("/supply/assumptions")
def get_assumptions():
    return {"assumptions": ASSUMPTIONS,
            "note": "Documented assumptions used for preliminary quantities. Not a professional Bill of Quantities."}
