"""Projects and who can see them. Non-members get 404, so a project's existence never leaks."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Member, Project, User
from ..schemas import ProjectIn
from ..security import can_access_project, current_user, require_role
from ..towns import TOWN_FACTORS

router = APIRouter(prefix="/projects", tags=["projects"])


def project_out(project):
    return {"id": project.id, "name": project.name, "town": project.town}


@router.post("", status_code=201)
def create_project(body: ProjectIn,
                   user: User = Depends(require_role("homeowner", "administrator")),
                   db: Session = Depends(get_db)):
    if body.town not in TOWN_FACTORS:
        raise HTTPException(422, "Unknown town.")
    project = Project(name=body.name, town=body.town, owner_id=user.id)
    db.add(project)
    db.commit()
    return project_out(project)


@router.get("")
def list_projects(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [project_out(p) for p in db.scalars(select(Project)) if can_access_project(db, p, user)]


@router.get("/{project_id}")
def get_project(project_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project or not can_access_project(db, project, user):
        raise HTTPException(404, "Project not found.")
    return project_out(project)


@router.post("/{project_id}/members/{user_id}", status_code=201)
def add_member(project_id: int, user_id: int, user: User = Depends(current_user),
               db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    is_owner_or_admin = project and (user.role == "administrator" or project.owner_id == user.id)
    if not is_owner_or_admin:
        raise HTTPException(404, "Project not found.")
    if not db.get(User, user_id):
        raise HTTPException(404, "User not found.")
    db.merge(Member(project_id=project_id, user_id=user_id))
    db.commit()
    return {"ok": True}
