"""The menu for whichever workspace the user is currently in."""
from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import ProRole, User
from ..navigation import CUSTOMER_NAV, PRIORITY, PRO_NAV
from ..security import bearer, current_user, workspace_of

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard")
def dashboard(user: User = Depends(current_user),
              credentials: HTTPAuthorizationCredentials = Depends(bearer),
              db: Session = Depends(get_db)):
    workspace = workspace_of(credentials)
    pro_roles = list(db.scalars(select(ProRole).where(ProRole.user_id == user.id)))
    response = {
        "workspace": workspace,
        "can_switch_to": ["customer"] + (["professional"] if pro_roles else []),
    }
    if workspace == "customer":
        return {**response, "nav": CUSTOMER_NAV}

    # Professional workspace: put this profession's tools first, then everything else.
    priority_items = [item for role in pro_roles for item in PRIORITY[role.category]]
    return {
        **response,
        "nav": list(dict.fromkeys(priority_items + PRO_NAV)),
        "priority": list(dict.fromkeys(priority_items)),
        "verification": [
            {"category": r.category,
             "status": ["registered account"] + [x for x in r.verified.split(",") if x]}
            for r in pro_roles
        ],
    }
