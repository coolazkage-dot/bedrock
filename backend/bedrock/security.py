"""Passwords, tokens and the dependencies that enforce who may do what."""
import hashlib
import hmac
import secrets
import time

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import SECRET, TOKEN_LIFETIME_SECONDS
from .database import get_db
from .models import Member, ProRole, Project, User
from .roles import CAT_TO_ROLE

bearer = HTTPBearer(auto_error=False)


# ---- passwords (scrypt, never stored in plain text)
def hash_password(password, salt=None):
    """Return a salted scrypt hash. Callers validate password length at the API boundary."""
    if not isinstance(password, str):
        raise TypeError("password must be a string")
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1)
    return salt.hex() + "$" + digest.hex()


def verify_password(password, stored):
    """Verify a stored scrypt hash without turning corrupt records into server errors."""
    if not isinstance(password, str) or not isinstance(stored, str):
        return False
    try:
        salt_hex, digest_hex = stored.split("$", 1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
        if len(salt) != 16 or len(expected) != 64:
            return False
        actual = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1)
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError, UnicodeError):
        return False


# ---- tokens
def create_token(user, workspace=None, ttl=TOKEN_LIFETIME_SECONDS):
    """The token carries the workspace (customer or professional) the user is acting in.

    `jti` lets /auth/logout revoke this token. `tv` (token version time) lets a
    password change or reset retire older tokens. See accounts/service.token_ok.
    """
    claims = {
        "sub": str(user.id),
        "ws": workspace or user.home,
        "exp": time.time() + ttl,
        "jti": secrets.token_hex(8),
        "tv": time.time(),
    }
    return jwt.encode(claims, SECRET, "HS256")


def workspace_of(credentials):
    try:
        return jwt.decode(credentials.credentials, SECRET, ["HS256"]).get("ws", "customer")
    except Exception:
        return "customer"


def _token_still_valid(db, payload):
    """Refuse signed-out tokens and tokens issued before the last password change."""
    from .accounts.service import token_ok
    return token_ok(db, payload)


# ---- who is calling?
def current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer),
                 db: Session = Depends(get_db)):
    user = None
    if credentials:
        try:
            payload = jwt.decode(credentials.credentials, SECRET, ["HS256"])
            if _token_still_valid(db, payload):
                user = db.get(User, int(payload["sub"]))
        except Exception:
            user = None
    if not user:
        raise HTTPException(401, "Please sign in again.")
    return user


def optional_user(credentials: HTTPAuthorizationCredentials = Depends(bearer),
                  db: Session = Depends(get_db)):
    """Like current_user, but returns None when nobody is signed in."""
    try:
        return current_user(credentials, db)
    except HTTPException:
        return None


def categories_of(db, user):
    """The professional categories this user has signed up under."""
    return {r.category for r in db.scalars(select(ProRole).where(ProRole.user_id == user.id))}


# ---- what may they do?
def require_role(*roles):
    """Dependency factory: allow the user's own role or any role implied by their categories."""
    def dependency(user: User = Depends(current_user), db: Session = Depends(get_db)):
        has_role = user.role in roles
        has_category_role = any(CAT_TO_ROLE.get(c) in roles for c in categories_of(db, user))
        if not (has_role or has_category_role):
            raise HTTPException(403, "Your role cannot do this.")
        return user
    return dependency


def require_workspace(name):
    """Dependency factory: the token must have been issued for this workspace."""
    def dependency(user: User = Depends(current_user),
                   credentials: HTTPAuthorizationCredentials = Depends(bearer)):
        if workspace_of(credentials) != name:
            raise HTTPException(403, f"Switch to your {name} workspace to do this.")
        return user
    return dependency


def can_access_project(db, project: Project, user: User):
    return (user.role == "administrator"
            or project.owner_id == user.id
            or db.get(Member, (project.id, user.id)) is not None)
