"""API routes for the preliminary estimation engine."""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Project, User
from ..security import can_access_project, current_user, optional_user, require_role
from . import engine
from .models import Estimate, now
from .schemas import EstimateRequest, ScenarioRequest

router = APIRouter(tags=["estimation"])


def estimate_out(estimate: Estimate) -> dict:
    result = dict(estimate.result or {})
    result.update({
        "id": estimate.id, "name": estimate.name, "project_id": estimate.project_id,
        "saved_at": estimate.created_at.isoformat() + "Z" if estimate.created_at else None,
    })
    return result


def _project_for(db: Session, project_id: int, user: User) -> Project:
    project = db.get(Project, project_id)
    if not project or not can_access_project(db, project, user):
        raise HTTPException(404, "Project not found.")
    return project


def _save(db: Session, req: EstimateRequest, result: dict, user: Optional[User]) -> Estimate:
    if req.project_id is not None:
        if not user:
            raise HTTPException(401, "Sign in to save an estimate to a project.")
        _project_for(db, req.project_id, user)
    estimate = Estimate(
        user_id=user.id if user else None, project_id=req.project_id, name=req.name,
        town=req.town, floor_area_m2=req.floor_area_m2, quality=req.quality,
        currency=result["totals"].get("currency") or (next(iter(result["totals"]["subtotals"]), "USD")),
        inputs=req.model_dump(), result=result,
    )
    db.add(estimate)
    db.commit()
    return estimate


@router.post("/estimates/calculate")
def calculate(body: EstimateRequest, user: Optional[User] = Depends(optional_user),
              db: Session = Depends(get_db)):
    """Calculate a preliminary estimate with line-level sources and assumptions.

    Include `save=true` (and sign in if `project_id` is given) to store it.
    """
    try:
        result = engine.calculate_estimate(db, body)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    if body.save:
        estimate = _save(db, body, result, user)
        return {**result, "id": estimate.id, "project_id": estimate.project_id,
                "saved_at": estimate.created_at.isoformat() + "Z"}
    return result


@router.post("/estimates/compare")
def compare(body: ScenarioRequest, db: Session = Depends(get_db)):
    try:
        return engine.compare_scenarios(db, body, body.qualities)
    except ValueError as exc:
        raise HTTPException(422, str(exc))


@router.get("/projects/{project_id}/estimates")
def project_estimates(project_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    _project_for(db, project_id, user)
    rows = list(db.scalars(select(Estimate).where(Estimate.project_id == project_id)
                           .order_by(Estimate.id.desc())))
    return [estimate_out(e) for e in rows]


@router.post("/projects/{project_id}/estimates", status_code=201)
def save_project_estimate(project_id: int, body: EstimateRequest, user: User = Depends(current_user),
                          db: Session = Depends(get_db)):
    _project_for(db, project_id, user)
    body.project_id = project_id
    result = engine.calculate_estimate(db, body)
    estimate = _save(db, body, result, user)
    return estimate_out(estimate)


@router.get("/estimates/{estimate_id}")
def get_estimate(estimate_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    estimate = db.get(Estimate, estimate_id)
    if not estimate:
        raise HTTPException(404, "Estimate not found.")
    if estimate.project_id:
        _project_for(db, estimate.project_id, user)
    elif estimate.user_id != user.id and user.role != "administrator":
        raise HTTPException(404, "Estimate not found.")
    return estimate_out(estimate)


@router.delete("/estimates/{estimate_id}")
def delete_estimate(estimate_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    estimate = db.get(Estimate, estimate_id)
    if not estimate:
        raise HTTPException(404, "Estimate not found.")
    if estimate.user_id != user.id and user.role != "administrator":
        raise HTTPException(403, "Only the person who saved this estimate can delete it.")
    db.delete(estimate)
    db.commit()
    return {"deleted": True, "id": estimate_id}
