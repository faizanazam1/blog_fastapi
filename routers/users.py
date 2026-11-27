from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, Response, UploadFile, status
from sqlalchemy.orm import Session

import models
from avatars import delete_avatar, save_avatar
from database import get_db
from routers.posts import get_page
from schemas import PasswordChange, PostResponse, RoleChange, UserResponse
from security import (
    COOKIE_NAME,
    get_current_user,
    get_current_user_optional,
    hash_password,
    require_owner,
    verify_password,
)
from templating import templates

router = APIRouter()


def get_user_by_username_or_404(db: Session, username: str):
    user = db.query(models.User).filter(models.User.username == username).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


def written_posts_page(db: Session, user, offset: int):
    query = db.query(models.Post).filter(models.Post.user_id == user.id)
    return get_page(query, offset)


def reposted_posts_page(db: Session, user, offset: int):
    query = (
        db.query(models.Post)
        .join(models.Repost, models.Repost.post_id == models.Post.id)
        .filter(models.Repost.user_id == user.id)
    )
    return get_page(query, offset, order_by=models.Repost.date_reposted.desc())


def cards_fragment(request: Request, posts, has_more: bool, current_user):
    response = templates.TemplateResponse(
        request, "_post_cards.html", {"posts": posts, "current_user": current_user}
    )
    response.headers["X-Has-More"] = "true" if has_more else "false"
    return response


@router.get("/users/{username}", include_in_schema=False)
def profile_page(
    request: Request,
    username: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user_optional),
):
    user = get_user_by_username_or_404(db, username)
    posts, more_posts = written_posts_page(db, user, 0)
    reposts, more_reposts = reposted_posts_page(db, user, 0)
    return templates.TemplateResponse(
        request,
        "profile.html",
        {
            "user": user,
            "posts": posts,
            "more_posts": more_posts,
            "reposts": reposts,
            "more_reposts": more_reposts,
            "title": user.username,
            "current_user": current_user,
        },
    )


@router.get("/fragments/users/{username}/posts", include_in_schema=False)
def user_posts_fragment(
    request: Request,
    username: str,
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user_optional),
):
    user = get_user_by_username_or_404(db, username)
    posts, has_more = written_posts_page(db, user, offset)
    return cards_fragment(request, posts, has_more, current_user)


@router.get("/fragments/users/{username}/reposts", include_in_schema=False)
def user_reposts_fragment(
    request: Request,
    username: str,
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user_optional),
):
    user = get_user_by_username_or_404(db, username)
    posts, has_more = reposted_posts_page(db, user, offset)
    return cards_fragment(request, posts, has_more, current_user)


@router.get("/api/users/{username}", response_model=UserResponse)
def get_user(username: str, db: Session = Depends(get_db)):
    return get_user_by_username_or_404(db, username)


@router.get("/api/users/{username}/posts", response_model=list[PostResponse])
def get_user_posts(
    username: str,
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    user = get_user_by_username_or_404(db, username)
    posts, _ = written_posts_page(db, user, offset)
    return posts


@router.get("/account", include_in_schema=False)
def account_page(request: Request, current_user=Depends(get_current_user)):
    return templates.TemplateResponse(
        request, "account.html", {"title": "Account", "current_user": current_user}
    )


@router.patch("/api/users/me/password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(
    data: PasswordChange,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if not verify_password(data.current_password, current_user.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect")
    current_user.password_hash = hash_password(data.new_password)
    db.commit()


@router.put("/api/users/me/avatar", response_model=UserResponse)
def upload_avatar(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    new_filename = save_avatar(file.file.read())
    delete_avatar(current_user.image_file)
    current_user.image_file = new_filename
    db.commit()
    db.refresh(current_user)
    return current_user


@router.delete("/api/users/me/avatar", response_model=UserResponse)
def remove_avatar(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    delete_avatar(current_user.image_file)
    current_user.image_file = None
    db.commit()
    db.refresh(current_user)
    return current_user


@router.delete("/api/users/{username}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    username: str,
    response: Response,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    user = get_user_by_username_or_404(db, username)
    deleting_self = user.id == current_user.id
    if not deleting_self and current_user.role != "owner":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only delete your own account")
    if user.role == "owner":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="The owner account can't be deleted")

    delete_avatar(user.image_file)
    db.delete(user)
    db.commit()
    if deleting_self:
        response.delete_cookie(COOKIE_NAME)


@router.patch("/api/users/{username}/role", response_model=UserResponse)
def change_role(
    username: str,
    data: RoleChange,
    db: Session = Depends(get_db),
    current_user=Depends(require_owner),
):
    user = get_user_by_username_or_404(db, username)
    if user.role == "owner":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="The owner's role can't be changed")
    user.role = data.role
    db.commit()
    db.refresh(user)
    return user
