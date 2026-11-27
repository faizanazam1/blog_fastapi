from datetime import UTC, datetime, timedelta

import jwt
from fastapi import Depends, HTTPException, Request, status
from pwdlib import PasswordHash
from sqlalchemy.orm import Session

import models
from config import ACCESS_TOKEN_EXPIRE_MINUTES, SECRET_KEY
from database import get_db

ALGORITHM = "HS256"
COOKIE_NAME = "access_token"

password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    return password_hash.verify(password, hashed)


def create_access_token(user_id: int) -> str:
    expires = datetime.now(UTC) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    return jwt.encode({"sub": str(user_id), "exp": expires}, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user_optional(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        return None
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.InvalidTokenError:
        return None
    return db.query(models.User).filter(models.User.id == int(payload["sub"])).first()


def get_current_user(user=Depends(get_current_user_optional)):
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="You need to log in")
    return user


def is_admin(user) -> bool:
    return user is not None and user.role in ("admin", "owner")


def can_manage_post(user, post) -> bool:
    if not is_admin(user):
        return False
    return user.role == "owner" or post.user_id == user.id


def can_edit_comment(user, comment) -> bool:
    return user is not None and comment.user_id == user.id


def can_delete_comment(user, comment) -> bool:
    return can_edit_comment(user, comment) or is_admin(user)


def require_admin(user=Depends(get_current_user)):
    if not is_admin(user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only admins can do that")
    return user


def require_owner(user=Depends(get_current_user)):
    if user.role != "owner":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the owner can do that")
    return user
