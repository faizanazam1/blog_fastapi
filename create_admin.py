from getpass import getpass

import models
from database import Base, SessionLocal, engine
from security import hash_password


def create_owner(username: str, email: str, password: str):
    db = SessionLocal()
    try:
        if db.query(models.User).filter(models.User.role == "owner").first():
            raise SystemExit("An owner already exists. There can only be one.")
        if db.query(models.User).filter(models.User.username == username).first():
            raise SystemExit("That username is already taken.")
        if db.query(models.User).filter(models.User.email == email).first():
            raise SystemExit("That email is already registered.")

        owner = models.User(
            username=username,
            email=email,
            password_hash=hash_password(password),
            role="owner",
        )
        db.add(owner)
        db.commit()
        print(f"Owner '{username}' created.")
    finally:
        db.close()


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)

    username = input("Username: ").strip()
    email = input("Email: ").strip()
    password = getpass("Password (min 8 characters): ")
    if len(password) < 8:
        raise SystemExit("Password must be at least 8 characters.")
    if password != getpass("Repeat password: "):
        raise SystemExit("Passwords don't match.")

    create_owner(username, email, password)
