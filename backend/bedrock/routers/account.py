"""The signed-in user's own account."""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import ProRole, User
from ..roles import PRO_CATS
from ..security import bearer, categories_of, current_user, workspace_of

router = APIRouter(prefix="/me", tags=["account"])


@router.get("")
def whoami(user: User = Depends(current_user),
           credentials: HTTPAuthorizationCredentials = Depends(bearer),
           db: Session = Depends(get_db)):
    # Still returns id, email and role, plus username, display name, workspace and account types.
    from ..accounts.service import me_payload
    return me_payload(db, user, workspace_of(credentials))


@router.post("/professional", status_code=201)
def add_professional_category(category: str, user: User = Depends(current_user),
                              db: Session = Depends(get_db)):
    if category not in PRO_CATS:
        raise HTTPException(422, "Unknown professional category.")
    db.merge(ProRole(user_id=user.id, category=category))
    db.commit()
    return {"categories": sorted(categories_of(db, user))}
