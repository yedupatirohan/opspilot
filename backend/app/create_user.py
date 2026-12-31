"""Run from backend/: python -m app.create_user"""
from getpass import getpass

from app.core.security import hash_password
from app.db.models import User
from app.db.session import get_db

if __name__ == "__main__":
    email = input("Email: ").strip().lower()
    password = getpass("Password (8+ characters, hidden while typing): ")
    if "@" not in email or len(password) < 8:
        raise SystemExit("Enter a valid email and at least 8 characters")
    for db in get_db():
        db.add(User(email=email, password_hash=hash_password(password)))
        db.commit()
    print("User created")
