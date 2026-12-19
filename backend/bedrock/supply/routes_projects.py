"""API routes: project materials list, cost intelligence, shopping list, report export and supplier quotations."""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Project, User
from ..security import can_access_project, current_user, require_role, require_workspace
from . import project_materials as materials_service
from . import quotations as quotation_service
from . import cost_intelligence
from .models import ProjectMaterial, QuotationRequest
from .schemas import (BuildingModelIn, ProjectMaterialIn, ProjectMaterialUpdate,
                      QuotationRequestIn, QuotationResponseIn)

router = APIRouter(tags=["supply-projects"])


def _project(db: Session, project_id: int, user: User) -> Project:
    project = db.get(Project, project_id)
    if not project or not can_access_project(db, project, user):
        raise HTTPException(404, "Project not found.")
    return project


def _material(db: Session, project_id: int, material_id: int) -> ProjectMaterial:
    item = db.get(ProjectMaterial, material_id)
    if not item or item.project_id != project_id:
        raise HTTPException(404, "Material line not found.")
    return item


# ---------------------------------------------------------------- project materials
@router.get("/projects/{project_id}/materials")
def list_project_materials(project_id: int, user: User = Depends(current_user),
                           db: Session = Depends(get_db)):
    _project(db, project_id, user)
    items = list(db.query(ProjectMaterial).filter(ProjectMaterial.project_id == project_id)
                 .order_by(ProjectMaterial.id))
    return {"project_id": project_id, "materials": [materials_service.material_out(i) for i in items],
            "cost": materials_service.project_cost(db, project_id)}


@router.post("/projects/{project_id}/materials", status_code=201)
def add_project_material(project_id: int, body: ProjectMaterialIn,
                         user: User = Depends(current_user), db: Session = Depends(get_db)):
    _project(db, project_id, user)
    item = materials_service.add_material(db, project_id, body.model_dump())
    return materials_service.material_out(item)


@router.post("/projects/{project_id}/materials/from-design", status_code=201)
def add_materials_from_design(project_id: int, body: BuildingModelIn,
                              user: User = Depends(current_user), db: Session = Depends(get_db)):
    project = _project(db, project_id, user)
    model = body.model_dump(exclude={"project_id", "add_to_project"})
    plan, created = materials_service.add_from_design(db, project.id, model)
    return {"project_id": project_id, "created": len(created),
            "materials": [materials_service.material_out(i) for i in created],
            "model": plan["model"], "assumptions": plan["assumptions"], "label": plan["label"]}


@router.post("/projects/{project_id}/materials/refresh-prices")
def refresh_material_prices(project_id: int, user: User = Depends(current_user),
                            db: Session = Depends(get_db)):
    _project(db, project_id, user)
    return materials_service.refresh_prices(db, project_id)


@router.get("/projects/{project_id}/materials/cost")
def project_material_cost(project_id: int, target_currency: Optional[str] = Query(None, pattern="^(USD|ZWG)$"),
                          user: User = Depends(current_user), db: Session = Depends(get_db)):
    _project(db, project_id, user)
    return materials_service.project_cost(db, project_id, target_currency)


@router.get("/projects/{project_id}/materials/shopping-list")
def project_shopping_list(project_id: int, user: User = Depends(current_user),
                          db: Session = Depends(get_db)):
    _project(db, project_id, user)
    return materials_service.shopping_list(db, project_id)


@router.get("/projects/{project_id}/materials/export")
def export_project_materials(project_id: int, format: str = Query("markdown", pattern="^(markdown|csv)$"),
                             user: User = Depends(current_user), db: Session = Depends(get_db)):
    project = _project(db, project_id, user)
    text, media_type = materials_service.export_report(db, project_id, format, project.name)
    extension = "csv" if format == "csv" else "md"
    return Response(content=text, media_type=media_type,
                    headers={"Content-Disposition": f'attachment; filename="materials-project-{project_id}.{extension}"'})


@router.patch("/projects/{project_id}/materials/{material_id}")
def update_project_material(project_id: int, material_id: int, body: ProjectMaterialUpdate,
                            user: User = Depends(current_user), db: Session = Depends(get_db)):
    _project(db, project_id, user)
    item = _material(db, project_id, material_id)
    return materials_service.material_out(materials_service.update_material(db, item, body))


@router.delete("/projects/{project_id}/materials/{material_id}")
def delete_project_material(project_id: int, material_id: int, user: User = Depends(current_user),
                            db: Session = Depends(get_db)):
    _project(db, project_id, user)
    item = _material(db, project_id, material_id)
    db.delete(item)
    db.commit()
    return {"deleted": True, "id": material_id}


# ---------------------------------------------------------------- supplier quotations
@router.post("/supply/quotations", status_code=201)
def create_quotation(body: QuotationRequestIn, user: User = Depends(require_workspace("customer")),
                     db: Session = Depends(get_db)):
    project = None
    if body.project_id is not None:
        project = _project(db, body.project_id, user)
    request = quotation_service.create_request(db, user, body, project)
    return quotation_service.request_out(db, request, include_responses=True)


@router.get("/supply/quotations/mine")
def my_quotation_requests(user: User = Depends(current_user), db: Session = Depends(get_db)):
    requests = list(db.query(QuotationRequest).filter(QuotationRequest.customer_id == user.id)
                    .order_by(QuotationRequest.id.desc()))
    return [quotation_service.request_out(db, r, include_responses=True) for r in requests]


@router.get("/supply/quotations/{request_id}")
def quotation_detail(request_id: int, user: User = Depends(current_user),
                     db: Session = Depends(get_db)):
    request = db.get(QuotationRequest, request_id)
    if not request or request.customer_id != user.id:
        raise HTTPException(404, "Quotation request not found.")
    return quotation_service.request_out(db, request, include_responses=True)


@router.post("/supply/quotations/{request_id}/responses", status_code=201)
def submit_quotation_response(request_id: int, body: QuotationResponseIn,
                              user: User = Depends(require_role("supplier", "administrator")),
                              db: Session = Depends(get_db)):
    response = quotation_service.submit_response(db, user, request_id, body)
    return quotation_service.response_out(db, response)


@router.get("/supply/supplier/quotations")
def supplier_quotation_requests(user: User = Depends(require_role("supplier", "administrator")),
                                db: Session = Depends(get_db)):
    return quotation_service.supplier_requests(db, user)


@router.post("/supply/quotations/{request_id}/select/{response_id}")
def select_quotation_response(request_id: int, response_id: int,
                              user: User = Depends(current_user), db: Session = Depends(get_db)):
    request = quotation_service.select_response(db, user, request_id, response_id)
    return quotation_service.request_out(db, request, include_responses=True)
