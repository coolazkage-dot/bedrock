"""Administrator-only actions."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import ProRole, User
from ..roles import VERIFICATION_STEPS
from ..schemas import VerificationIn
from ..security import require_role
from ..seed import replace_demo_listings

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/seed-demo")
def seed_demo(user: User = Depends(require_role("administrator")), db: Session = Depends(get_db)):
    return {"seeded": replace_demo_listings(db, owner_id=user.id)}


@router.post("/pro-roles/{user_id}/{category}/verify")
def verify_professional(user_id: int, category: str, body: VerificationIn,
                        admin: User = Depends(require_role("administrator")),
                        db: Session = Depends(get_db)):
    pro_role = db.get(ProRole, (user_id, category))
    if not pro_role:
        raise HTTPException(404, "Professional role not found.")
    if body.status not in VERIFICATION_STEPS:
        raise HTTPException(422, f"Status must be one of: {', '.join(VERIFICATION_STEPS)}.")
    done = [x for x in pro_role.verified.split(",") if x]
    if body.status not in done:
        done.append(body.status)
    pro_role.verified = ",".join(done)
    db.commit()
    return {"verified": done}
