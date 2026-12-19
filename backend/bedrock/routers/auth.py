"""Register, log in and switch between the customer and professional workspaces."""
import time

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import SECRET
from ..database import get_db
from ..models import ProRole, User
from ..roles import CAT_TO_ROLE, PRO_CATS, ROLE_TO_CAT, SELF_SERVE_ROLES
from ..schemas import Credentials, Login, Registration, WorkspaceSwitch
from ..security import (bearer, categories_of, create_token, current_user,
                        hash_password, verify_password)
from ..rate_limit import enforce_rate_limit

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=201)
def register(body: Registration, db: Session = Depends(get_db)):
    if body.account_types is not None:
        # Full sign-up form (profile, username, several account types).
        from ..accounts.service import register_full
        return register_full(body, db)

    category = body.category or ROLE_TO_CAT.get(body.role)

    if body.workspace == "professional":
        if category not in PRO_CATS:
            raise HTTPException(422, f"Choose your professional category: {', '.join(PRO_CATS)}.")
        role = CAT_TO_ROLE[category]
    elif body.role in SELF_SERVE_ROLES:
        role = body.role
    else:
        raise HTTPException(422, "Choose a valid role.")

    if db.scalar(select(User).where(User.email == body.email.lower())):
        raise HTTPException(409, "That email is already registered.")

    is_professional = body.workspace == "professional" or role in ROLE_TO_CAT
    user = User(
        email=body.email.lower(),
        pw=hash_password(body.password),
        role=role,
        home="professional" if is_professional else "customer",
    )
    db.add(user)
    db.flush()
    if is_professional and category:
        # Starts as "registered account" only: nothing is verified automatically.
        db.add(ProRole(user_id=user.id, category=category))
    db.commit()
    return {"id": user.id, "role": user.role, "workspace": user.home}


@router.post("/login")
def login(body: Login, request: Request, db: Session = Depends(get_db)):
    who = (body.identifier or body.email or "").strip().lower()
    enforce_rate_limit(request, "login", who, limit=8, window_seconds=300)
    user = None
    if "@" in who:
        user = db.scalar(select(User).where(User.email == who))
    elif who:
        from ..accounts.models import UserProfile
        profile = db.scalar(select(UserProfile).where(UserProfile.username == who))
        user = db.get(User, profile.user_id) if profile else None
    if not user or not verify_password(body.password, user.pw):
        raise HTTPException(401, "Email or password is incorrect.")
    ttl = 30 * 86400 if body.remember else 3600  # "Remember me" keeps the token for 30 days
    return {"access_token": create_token(user, ttl=ttl), "token_type": "bearer",
            "role": user.role, "workspace": user.home, "expires_in": ttl}


@router.post("/switch")
def switch_workspace(body: WorkspaceSwitch, user: User = Depends(current_user),
                     credentials: HTTPAuthorizationCredentials = Depends(bearer),
                     db: Session = Depends(get_db)):
    if body.workspace == "professional" and not categories_of(db, user):
        raise HTTPException(403, "Add a professional category first. "
                                 "Verification is separate and is not required to switch.")
    # Keep the same session length ("Remember me").
    ttl = max(60, jwt.decode(credentials.credentials, SECRET, ["HS256"])["exp"] - time.time())
    return {"access_token": create_token(user, body.workspace, ttl=ttl), "workspace": body.workspace}
