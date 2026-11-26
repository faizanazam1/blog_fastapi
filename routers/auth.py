from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

import models
from config import ACCESS_TOKEN_EXPIRE_MINUTES, COOKIE_SECURE
from database import get_db
from schemas import LoginRequest, UserCreate, UserResponse
from security import (
    COOKIE_NAME,
    create_access_token,
    get_current_user,
    get_current_user_optional,
    hash_password,
    verify_password,
)
from templating import templates

router = APIRouter()


def check_username_free(db: Session, username: str):
    if db.query(models.User).filter(models.User.username == username).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username already exists")


def check_email_free(db: Session, email: str):
    if db.query(models.User).filter(models.User.email == email).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")


def set_login_cookie(response: Response, user: models.User):
    response.set_cookie(
        key=COOKIE_NAME,
        value=create_access_token(user.id),
        max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        httponly=True,
        samesite="lax",
        secure=COOKIE_SECURE,
    )


@router.get("/login", include_in_schema=False)
def login_page(request: Request, current_user=Depends(get_current_user_optional)):
    return templates.TemplateResponse(
        request, "login.html", {"title": "Log In", "current_user": current_user}
    )


@router.get("/register", include_in_schema=False)
def register_page(request: Request, current_user=Depends(get_current_user_optional)):
    return templates.TemplateResponse(
        request, "register.html", {"title": "Register", "current_user": current_user}
    )


@router.post("/api/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(user: UserCreate, response: Response, db: Session = Depends(get_db)):
    check_username_free(db, user.username)
    check_email_free(db, user.email)
    new_user = models.User(
        username=user.username,
        email=user.email,
        password_hash=hash_password(user.password),
        role="user",
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    set_login_cookie(response, new_user)
    return new_user


@router.post("/api/login", response_model=UserResponse)
def login(data: LoginRequest, response: Response, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.username == data.username).first()
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect username or password")
    set_login_cookie(response, user)
    return user


@router.post("/api/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response):
    response.delete_cookie(COOKIE_NAME)


@router.get("/api/users/me", response_model=UserResponse)
def read_me(current_user=Depends(get_current_user)):
    return current_user
