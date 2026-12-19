"""API routes: rule-based brief reader and saved design concepts with revisions."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Project, User
from ..security import can_access_project, current_user
from . import brief as brief_reader
from .models import Design, DesignRevision, now
from .schemas import BriefIn, DesignIn, DesignUpdate, RevisionIn

router = APIRouter(tags=["architect"])

PRELIMINARY_LABEL = (
    "Preliminary concept generated from rule-based layout templates. It is not a construction drawing, "
    "not structurally checked and not approved by any authority. A registered professional must review it."
)


def _snapshot(design: Design) -> dict:
    return {
        "name": design.name, "concept_id": design.concept_id, "concept_name": design.concept_name,
        "style": design.style, "roof": design.roof, "brief": design.brief or {},
        "layout": design.layout or {}, "notes": design.notes,
    }


def design_out(design: Design, include_revisions: bool = False, db: Session = None) -> dict:
    out = {
        "id": design.id, "user_id": design.user_id, "project_id": design.project_id,
        "name": design.name, "concept_id": design.concept_id, "concept_name": design.concept_name,
        "style": design.style, "roof": design.roof, "brief": design.brief or {},
        "layout": design.layout or {}, "version": design.version, "notes": design.notes,
        "created_at": design.created_at.isoformat() + "Z" if design.created_at else None,
        "updated_at": design.updated_at.isoformat() + "Z" if design.updated_at else None,
        "status": "preliminary_concept", "label": PRELIMINARY_LABEL,
    }
    if include_revisions and db is not None:
        out["revisions"] = [
            {"id": r.id, "version": r.version, "note": r.note, "created_at": r.created_at.isoformat() + "Z"}
            for r in sorted(design_revisions(design, db), key=lambda x: x.id)
        ]
    return out


def design_revisions(design: Design, db):
    if db is None:
        return []
    return list(db.scalars(select(DesignRevision).where(DesignRevision.design_id == design.id)
                           .order_by(DesignRevision.id)))


def _access(db: Session, design: Design, user: User) -> Design:
    if design.user_id == user.id or user.role == "administrator":
        return design
    if design.project_id:
        project = db.get(Project, design.project_id)
        if project and can_access_project(db, project, user):
            return design
    raise HTTPException(404, "Design not found.")


def _validate_project(db: Session, project_id, user: User):
    if project_id is None:
        return
    project = db.get(Project, project_id)
    if not project or not can_access_project(db, project, user):
        raise HTTPException(404, "Project not found.")


def _add_revision(db: Session, design: Design, note: str = ""):
    db.add(DesignRevision(design_id=design.id, version=design.version, snapshot=_snapshot(design), note=note))


@router.post("/architect/brief")
def read_brief(body: BriefIn):
    """Convert a natural-language design request into a structured architectural brief (rule-based)."""
    return brief_reader.parse_brief(body.text)


@router.post("/designs", status_code=201)
def create_design(body: DesignIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    _validate_project(db, body.project_id, user)
    design = Design(user_id=user.id, **body.model_dump())
    db.add(design)
    db.flush()
    _add_revision(db, design, "Initial saved concept")
    db.commit()
    return design_out(design, True, db)


@router.get("/designs/mine")
def my_designs(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = list(db.scalars(select(Design).where(Design.user_id == user.id).order_by(Design.updated_at.desc())))
    return [design_out(d) for d in rows]


@router.get("/designs/{design_id}")
def get_design(design_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    design = db.get(Design, design_id)
    if not design or not _can_see(db, design, user):
        raise HTTPException(404, "Design not found.")
    out = design_out(design)
    out["revisions"] = [
        {"id": r.id, "version": r.version, "note": r.note,
         "created_at": r.created_at.isoformat() + "Z"} for r in design_revisions(design, db)
    ]
    return out


def _can_see(db: Session, design: Design, user: User) -> bool:
    try:
        _access(db, design, user)
        return True
    except HTTPException:
        return False


@router.patch("/designs/{design_id}")
def update_design(design_id: int, body: DesignUpdate, user: User = Depends(current_user),
                  db: Session = Depends(get_db)):
    design = db.get(Design, design_id)
    if not design:
        raise HTTPException(404, "Design not found.")
    _access(db, design, user)
    data = body.model_dump(exclude_unset=True, exclude={"revision_note"})
    if "project_id" in data:
        _validate_project(db, data["project_id"], user)
    for key, value in data.items():
        setattr(design, key, value)
    design.version = (design.version or 1) + 1
    design.updated_at = now()
    _add_revision(db, design, body.revision_note or "Design edited")
    db.commit()
    return design_out(design, True, db)


@router.post("/designs/{design_id}/revisions", status_code=201)
def save_revision(design_id: int, body: RevisionIn, user: User = Depends(current_user),
                  db: Session = Depends(get_db)):
    design = db.get(Design, design_id)
    if not design:
        raise HTTPException(404, "Design not found.")
    _access(db, design, user)
    design.version = (design.version or 1) + 1
    design.updated_at = now()
    _add_revision(db, design, body.note or "Revision saved")
    db.commit()
    return design_out(design, True, db)


@router.post("/designs/{design_id}/restore/{revision_id}")
def restore_revision(design_id: int, revision_id: int, user: User = Depends(current_user),
                     db: Session = Depends(get_db)):
    design = db.get(Design, design_id)
    if not design:
        raise HTTPException(404, "Design not found.")
    _access(db, design, user)
    revision = db.get(DesignRevision, revision_id)
    if not revision or revision.design_id != design.id:
        raise HTTPException(404, "Revision not found.")
    for key, value in (revision.snapshot or {}).items():
        if key in ("name", "concept_id", "concept_name", "style", "roof", "brief", "layout", "notes"):
            setattr(design, key, value)
    design.version = (design.version or 1) + 1
    design.updated_at = now()
    _add_revision(db, design, f"Restored from version {revision.version} (revision {revision.id})")
    db.commit()
    return design_out(design, True, db)


@router.delete("/designs/{design_id}")
def delete_design(design_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    design = db.get(Design, design_id)
    if not design:
        raise HTTPException(404, "Design not found.")
    if design.user_id != user.id and user.role != "administrator":
        raise HTTPException(403, "Only the owner can delete this design.")
    db.execute(delete(DesignRevision).where(DesignRevision.design_id == design.id))
    db.delete(design)
    db.commit()
    return {"deleted": True, "id": design_id}
