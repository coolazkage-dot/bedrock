"""Password reset endpoints with one-time, hashed tokens and SMTP delivery."""
import hashlib, logging, secrets, smtplib, ssl, time
from datetime import timedelta
from email.message import EmailMessage
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from .deps import User, db, hash_pw
from . import validators as v
from .models import PasswordReset, UserProfile, now
from .service import ensure_account
from ..config import (ENVIRONMENT, FRONTEND_URL, SMTP_FROM, SMTP_HOST, SMTP_PASSWORD,
                      SMTP_PORT, SMTP_SSL, SMTP_STARTTLS, SMTP_USER)
from ..rate_limit import enforce_rate_limit

log = logging.getLogger(__name__)

router = APIRouter(tags=["auth"])


def _h(tok):
    return hashlib.sha256(tok.encode()).hexdigest()

def email_is_configured():
    return bool(SMTP_HOST and SMTP_FROM and (SMTP_USER or SMTP_SSL or SMTP_STARTTLS))

def send_reset_link(email, link):
    if not email_is_configured():
        if ENVIRONMENT == "development":
            log.warning("Password reset email is not configured; no reset link was sent.")
        return False
    message = EmailMessage()
    message["Subject"] = "Reset your BEDROCK password"
    message["From"] = SMTP_FROM
    message["To"] = email
    message.set_content(
        "A password reset was requested for your BEDROCK account.\n\n"
        f"Use this link within one hour: {link}\n\n"
        "If you did not request this, ignore this email."
    )
    context = ssl.create_default_context()
    if SMTP_SSL:
        with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=context, timeout=15) as server:
            if SMTP_USER:
                server.login(SMTP_USER, SMTP_PASSWORD)
            server.send_message(message)
    else:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15) as server:
            server.ehlo()
            if SMTP_STARTTLS:
                server.starttls(context=context)
                server.ehlo()
            if SMTP_USER:
                server.login(SMTP_USER, SMTP_PASSWORD)
            server.send_message(message)
    return True

class Forgot(BaseModel): identifier: str = Field(min_length=1, max_length=255)
@router.post("/auth/forgot-password")
def forgot(b: Forgot, request: Request, s: Session = Depends(db)):
    """Always answers the same way, so nobody can use this to find out which emails or usernames exist."""
    who = b.identifier.strip().lower()
    enforce_rate_limit(request, "password-reset", who, limit=3, window_seconds=3600)
    u = None
    if "@" in who: u = s.scalar(select(User).where(User.email == who))
    else:
        p = s.scalar(select(UserProfile).where(UserProfile.username == who)); u = s.get(User, p.user_id) if p else None
    if u and email_is_configured():
        tok = secrets.token_urlsafe(32)
        link = f"{FRONTEND_URL}/reset.html?token={tok}"
        try:
            if send_reset_link(u.email, link):
                s.add(PasswordReset(token_hash=_h(tok), user_id=u.id, expires_at=now() + timedelta(hours=1)))
                s.commit()
        except (OSError, smtplib.SMTPException) as exc:
            s.rollback()
            log.error("Password reset email delivery failed (%s).", type(exc).__name__)
    elif u and ENVIRONMENT == "development":
        log.warning("Password reset requested but SMTP is not configured; configure SMTP to enable resets.")
    return {"ok": True, "message": "If that account exists, a reset link has been sent."}

class Reset(BaseModel): token: str = Field(min_length=10, max_length=100); new_password: str = Field(min_length=12, max_length=128)
@router.post("/auth/reset-password")
def reset(b: Reset, s: Session = Depends(db)):
    r = s.get(PasswordReset, _h(b.token))
    if not r or r.used or r.expires_at < now(): v.fail("token", "This reset link is invalid or has expired. Request a new one.", 400)
    u = s.get(User, r.user_id); p = ensure_account(s, u)
    u.pw = hash_pw(b.new_password); p.tokens_valid_after = time.time(); r.used = True; s.commit()  # also signs out every existing session
    return {"ok": True}
