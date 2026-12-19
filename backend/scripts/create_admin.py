"""Create the first BEDROCK administrator interactively. Run from backend/.

Example: python scripts/create_admin.py admin@example.com
No default credentials are created and the password is never echoed.
"""
import getpass
import re
import sys

from sqlalchemy import select

from bedrock.database import SessionLocal
from bedrock.models import User
from bedrock.security import hash_password


def main() -> int:
    if len(sys.argv) != 2 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", sys.argv[1]):
        print("Usage: python scripts/create_admin.py admin@example.com")
        return 2
    email = sys.argv[1].strip().lower()
    password = getpass.getpass("New administrator password (minimum 14 characters): ")
    confirm = getpass.getpass("Confirm password: ")
    if password != confirm:
        print("Passwords do not match.")
        return 2
    if len(password) < 14 or len(password) > 128:
        print("Use a password between 14 and 128 characters.")
        return 2
    with SessionLocal() as db:
        if db.scalar(select(User).where(User.email == email)):
            print("An account with that email already exists; no changes made.")
            return 1
        db.add(User(email=email, pw=hash_password(password), role="administrator", home="customer"))
        db.commit()
    print(f"Administrator account created for {email}. Store its password in a password manager.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
