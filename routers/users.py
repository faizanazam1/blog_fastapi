from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

import models
from database import get_db
from routers.auth import check_email_free, check_username_free
from routers.posts import get_user_or_404
from schemas import PostResponse, UserResponse, UserUpdate
from security import get_current_user_optional
from templating import templates

router = APIRouter()


@router.get("/users/{user_id}/posts", include_in_schema=False, name="user_posts")
def user_posts_page(
    request: Request,
    user_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user_optional),
):
    user = get_user_or_404(db, user_id)
    posts = (
        db.query(models.Post)
        .filter(models.Post.user_id == user_id)
        .order_by(models.Post.date_posted.desc())
        .all()
    )
    return templates.TemplateResponse(
        request,
        "user_posts.html",
        {"posts": posts, "user": user, "title": f"{user.username}'s Posts", "current_user": current_user},
    )


@router.get("/api/users/{user_id}", response_model=UserResponse)
def get_user(user_id: int, db: Session = Depends(get_db)):
    return get_user_or_404(db, user_id)


@router.get("/api/users/{user_id}/posts", response_model=list[PostResponse])
def get_user_posts(user_id: int, db: Session = Depends(get_db)):
    get_user_or_404(db, user_id)
    return db.query(models.Post).filter(models.Post.user_id == user_id).all()


@router.patch("/api/users/{user_id}", response_model=UserResponse)
def update_user(user_id: int, user_update: UserUpdate, db: Session = Depends(get_db)):
    user = get_user_or_404(db, user_id)

    if user_update.username is not None and user_update.username != user.username:
        check_username_free(db, user_update.username)
    if user_update.email is not None and user_update.email != user.email:
        check_email_free(db, user_update.email)

    for field, value in user_update.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return user


@router.delete("/api/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id: int, db: Session = Depends(get_db)):
    user = get_user_or_404(db, user_id)
    db.delete(user)
    db.commit()
