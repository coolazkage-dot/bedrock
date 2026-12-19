"""API routes for the public professional directory."""
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User
from ..security import optional_user
from . import service

router = APIRouter(prefix="/professionals", tags=["professionals"])


@router.get("/meta")
def professional_meta():
    return service.meta()


@router.get("")
def list_professionals(category: Optional[str] = None, town: Optional[str] = None,
                       specialisation: Optional[str] = None, verified_only: bool = False,
                       q: Optional[str] = None, availability: Optional[str] = None,
                       viewer: Optional[User] = Depends(optional_user),
                       db: Session = Depends(get_db)):
    results = service.discover(db, category=category, town=town, specialisation=specialisation,
                               verified_only=verified_only, q=q, availability=availability, viewer=viewer)
    return {"count": len(results), "professionals": results,
            "note": "Only public profiles are listed. Verified steps are those recorded by a BEDROCK administrator."}


@router.get("/{user_id}")
def professional_detail(user_id: int, viewer: Optional[User] = Depends(optional_user),
                        db: Session = Depends(get_db)):
    return service.get_professional(db, user_id, viewer)
