from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

import models
from database import get_db
from schemas import PostCreate, PostResponse, PostUpdate
from security import can_manage_post, get_current_user_optional, require_admin
from templating import templates

router = APIRouter()

PAGE_SIZE = 10


def get_post_or_404(db: Session, post_id: int):
    post = db.query(models.Post).filter(models.Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    return post


def get_user_or_404(db: Session, user_id: int):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


def get_page(query, offset: int, limit: int = PAGE_SIZE):
    posts = query.order_by(models.Post.date_posted.desc()).offset(offset).limit(limit + 1).all()
    return posts[:limit], len(posts) > limit


def check_can_manage(user, post):
    if not can_manage_post(user, post):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can't change this post")


@router.get("/", include_in_schema=False, name="home")
@router.get("/posts", include_in_schema=False, name="posts")
def home(
    request: Request,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user_optional),
):
    posts, has_more = get_page(db.query(models.Post), offset=0)
    return templates.TemplateResponse(
        request,
        "home.html",
        {"posts": posts, "has_more": has_more, "title": "Home", "current_user": current_user},
    )


@router.get("/posts/new", include_in_schema=False)
def new_post_page(request: Request, current_user=Depends(require_admin)):
    return templates.TemplateResponse(
        request, "post_form.html", {"post": None, "title": "New Post", "current_user": current_user}
    )


@router.get("/posts/{post_id}", include_in_schema=False)
def post_page(
    request: Request,
    post_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user_optional),
):
    post = get_post_or_404(db, post_id)
    comments = (
        db.query(models.Comment)
        .filter(models.Comment.post_id == post_id, models.Comment.parent_id.is_(None))
        .order_by(models.Comment.date_posted)
        .all()
    )
    return templates.TemplateResponse(
        request,
        "post.html",
        {
            "post": post,
            "comments": comments,
            "comment_count": len(post.comments),
            "title": post.title[:50],
            "current_user": current_user,
        },
    )


@router.get("/posts/{post_id}/edit", include_in_schema=False)
def edit_post_page(
    request: Request,
    post_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_admin),
):
    post = get_post_or_404(db, post_id)
    check_can_manage(current_user, post)
    return templates.TemplateResponse(
        request, "post_form.html", {"post": post, "title": "Edit Post", "current_user": current_user}
    )


@router.get("/fragments/posts", include_in_schema=False)
def posts_fragment(
    request: Request,
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user_optional),
):
    posts, has_more = get_page(db.query(models.Post), offset)
    response = templates.TemplateResponse(
        request, "_post_cards.html", {"posts": posts, "current_user": current_user}
    )
    response.headers["X-Has-More"] = "true" if has_more else "false"
    return response


@router.get("/api/posts", response_model=list[PostResponse])
def get_posts(
    offset: int = Query(0, ge=0),
    limit: int = Query(PAGE_SIZE, ge=1, le=50),
    db: Session = Depends(get_db),
):
    posts, _ = get_page(db.query(models.Post), offset, limit)
    return posts


@router.post("/api/posts", response_model=PostResponse, status_code=status.HTTP_201_CREATED)
def create_post(post: PostCreate, db: Session = Depends(get_db), current_user=Depends(require_admin)):
    new_post = models.Post(title=post.title, content=post.content, user_id=current_user.id)
    db.add(new_post)
    db.commit()
    db.refresh(new_post)
    return new_post


@router.get("/api/posts/{post_id}", response_model=PostResponse)
def get_post(post_id: int, db: Session = Depends(get_db)):
    return get_post_or_404(db, post_id)


@router.patch("/api/posts/{post_id}", response_model=PostResponse)
def update_post(
    post_id: int,
    post_data: PostUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_admin),
):
    post = get_post_or_404(db, post_id)
    check_can_manage(current_user, post)
    for field, value in post_data.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(post, field, value)
    db.commit()
    db.refresh(post)
    return post


@router.delete("/api/posts/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_post(post_id: int, db: Session = Depends(get_db), current_user=Depends(require_admin)):
    post = get_post_or_404(db, post_id)
    check_can_manage(current_user, post)
    db.delete(post)
    db.commit()
