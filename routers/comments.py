from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

import models
from database import get_db
from routers.posts import get_post_or_404
from schemas import CommentCreate, CommentResponse, CommentUpdate
from security import can_delete_comment, can_edit_comment, get_current_user

router = APIRouter()


def get_comment_or_404(db: Session, comment_id: int):
    comment = db.query(models.Comment).filter(models.Comment.id == comment_id).first()
    if not comment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found")
    return comment


def find_top_level_parent(db: Session, post_id: int, parent_id: int):
    parent = get_comment_or_404(db, parent_id)
    if parent.post_id != post_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="That comment is on a different post")
    if parent.parent_id is not None:
        parent = parent.parent
    return parent


@router.post(
    "/api/posts/{post_id}/comments",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_comment(
    post_id: int,
    data: CommentCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    get_post_or_404(db, post_id)
    parent_id = None
    if data.parent_id is not None:
        parent_id = find_top_level_parent(db, post_id, data.parent_id).id

    comment = models.Comment(
        content=data.content,
        post_id=post_id,
        user_id=current_user.id,
        parent_id=parent_id,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment


@router.patch("/api/comments/{comment_id}", response_model=CommentResponse)
def update_comment(
    comment_id: int,
    data: CommentUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    comment = get_comment_or_404(db, comment_id)
    if not can_edit_comment(current_user, comment):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only edit your own comments")
    comment.content = data.content
    db.commit()
    db.refresh(comment)
    return comment


@router.delete("/api/comments/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_comment(
    comment_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    comment = get_comment_or_404(db, comment_id)
    if not can_delete_comment(current_user, comment):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can't delete this comment")
    db.delete(comment)
    db.commit()
