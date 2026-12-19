"""Account endpoints: POST /auth/logout, GET /users/account, email, password, deletion request, support messages."""
import time
from typing import Literal, Optional
import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from .deps import SECRET, User, bearer, check_pw, db, hash_pw, me, require, token
from .models import RevokedToken, SupportMessage, now
from .service import ensure_account, types_of
from . import validators as v

router = APIRouter(tags=["account"])

@router.post("/auth/logout")
def logout(c: HTTPAuthorizationCredentials = Depends(bearer), s: Session = Depends(db)):
    """Revoke the token that was used to sign in. Always answers ok, so signing out never fails on the page."""
    try:
        jti = jwt.decode(c.credentials, SECRET, ["HS256"]).get("jti") if c else None
        if jti and not s.get(RevokedToken, jti): s.add(RevokedToken(jti=jti)); s.commit()
    except Exception: pass
    return {"ok": True}

@router.get("/users/account")
def account(u: User = Depends(me), s: Session = Depends(db)):
    p = ensure_account(s, u); s.commit()
    return {"email": u.email, "username": p.username, "role": u.role, "account_types": types_of(s, u), "status": p.status,
            "created_at": p.created_at.isoformat() + "Z", "deletion_requested_at": p.deletion_requested_at.isoformat() + "Z" if p.deletion_requested_at else None}

class EmailChange(BaseModel): new_email: EmailStr; password: str
@router.post("/users/account/email")
def change_email(b: EmailChange, u: User = Depends(me), s: Session = Depends(db)):
    if not check_pw(b.password, u.pw): v.fail("password", "Your password is incorrect.", 403)
    new = b.new_email.lower()
    if new == u.email: v.fail("new_email", "That is already your email address.")
    if s.scalar(select(User).where(User.email == new)): v.fail("new_email", "That email is already registered.", 409)
    u.email = new; s.commit(); return {"email": u.email}

class PasswordChange(BaseModel): current_password: str; new_password: str = Field(min_length=12, max_length=128)
@router.post("/users/account/password")
def change_password(b: PasswordChange, u: User = Depends(me), c: HTTPAuthorizationCredentials = Depends(bearer), s: Session = Depends(db)):
    """Changing the password signs out every other device; the response carries a fresh token for this one."""
    if not check_pw(b.current_password, u.pw): v.fail("current_password", "Your current password is incorrect.", 403)
    if b.new_password == b.current_password: v.fail("new_password", "Choose a password you have not used just now.")
    p = ensure_account(s, u); u.pw = hash_pw(b.new_password); p.tokens_valid_after = time.time(); s.commit()
    claims = jwt.decode(c.credentials, SECRET, ["HS256"])
    return {"access_token": token(u, claims.get("ws"), ttl=max(60, claims["exp"] - time.time())), "token_type": "bearer"}

class DeleteRequest(BaseModel): password: str; reason: str = Field(default="", max_length=500)
@router.post("/users/account/delete-request")
def request_deletion(b: DeleteRequest, u: User = Depends(me), s: Session = Depends(db)):
    """Records the request only. Nothing is deleted automatically: an administrator contacts the person first."""
    if not check_pw(b.password, u.pw): v.fail("password", "Your password is incorrect.", 403)
    p = ensure_account(s, u); p.status = "deletion_requested"; p.deletion_requested_at = now()
    s.add(SupportMessage(user_id=u.id, kind="contact", subject="Account deletion request", message=b.reason or "(no reason given)")); s.commit()
    return {"status": p.status, "message": "Your request is recorded. A BEDROCK administrator will contact you before anything is deleted."}
@router.delete("/users/account/delete-request")
def cancel_deletion(u: User = Depends(me), s: Session = Depends(db)):
    p = ensure_account(s, u); p.status = "active"; p.deletion_requested_at = None; s.commit(); return {"status": p.status}

class SupportIn(BaseModel):
    kind: Literal["contact", "problem", "feedback"]; subject: str = Field(default="", max_length=140); message: str = Field(min_length=5, max_length=3000)
@router.post("/users/support", status_code=201)
def send_support(b: SupportIn, u: User = Depends(me), s: Session = Depends(db)):
    m = SupportMessage(user_id=u.id, **b.model_dump()); s.add(m); s.commit(); return {"id": m.id}
@router.get("/admin/support")
def list_support(u: User = Depends(require("administrator")), s: Session = Depends(db)):
    return [{"id": m.id, "user_id": m.user_id, "kind": m.kind, "subject": m.subject, "message": m.message, "created_at": m.created_at.isoformat() + "Z"}
            for m in s.scalars(select(SupportMessage).order_by(SupportMessage.id.desc()).limit(200))]
