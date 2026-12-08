from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database import get_db
from app.models.social import Group, GroupMember, Post
from app.models.user import User
from app.schemas.social import (
    FeedResponse,
    GroupCreate,
    GroupPostCreate,
    GroupResponse,
    GroupsListResponse,
    PostItemResponse,
)
from app.services.social_service import (
    is_group_member,
    record_social_audit,
    serialize_group,
    serialize_post,
)

router = APIRouter(prefix="/groups", tags=["Groups"])


def _require_group(db: Session, group_id: int) -> Group:
    group = db.query(Group).filter(Group.id == group_id).first()
    if not group:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Group not found")
    return group


@router.post("", response_model=GroupResponse, status_code=status.HTTP_201_CREATED)
def create_group(
    payload: GroupCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a group and enroll the creator as its first member."""
    name = payload.name.strip()
    if not name:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Group name is required")
    group = Group(
        owner_id=current_user.id,
        name=name,
        description=(payload.description or "").strip(),
        ai_allowed=bool(payload.ai_allowed),
    )
    db.add(group)
    db.flush()
    db.add(GroupMember(group_id=group.id, user_id=current_user.id))
    db.commit()
    db.refresh(group)
    record_social_audit(db, current_user.id, "group_create", {"group_id": group.id, "name": group.name})
    return serialize_group(db, group, current_user.id)


@router.get("", response_model=GroupsListResponse)
def list_groups(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all groups with member counts and whether the current user has joined."""
    groups = db.query(Group).order_by(Group.created_at.desc(), Group.id.desc()).all()
    return GroupsListResponse(groups=[serialize_group(db, g, current_user.id) for g in groups])


@router.post("/{group_id}/join")
def join_group(
    group_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Join an existing group (idempotent)."""
    _require_group(db, group_id)
    if not is_group_member(db, group_id, current_user.id):
        db.add(GroupMember(group_id=group_id, user_id=current_user.id))
        db.commit()
    return {"ok": True}


@router.post("/{group_id}/leave")
def leave_group(
    group_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Leave a group."""
    _require_group(db, group_id)
    db.query(GroupMember).filter(
        GroupMember.group_id == group_id,
        GroupMember.user_id == current_user.id,
    ).delete()
    db.commit()
    return {"ok": True}


@router.get("/{group_id}/posts", response_model=FeedResponse)
def list_group_posts(
    group_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List posts inside a group (members only)."""
    _require_group(db, group_id)
    if not is_group_member(db, group_id, current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this group",
        )
    posts = (
        db.query(Post)
        .filter(Post.group_id == group_id)
        .order_by(Post.created_at.desc(), Post.id.desc())
        .all()
    )
    return FeedResponse(posts=[serialize_post(db, p, current_user.id) for p in posts])


@router.post("/{group_id}/posts", response_model=PostItemResponse, status_code=status.HTTP_201_CREATED)
def create_group_post(
    group_id: int,
    payload: GroupPostCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a post inside a group (members only)."""
    _require_group(db, group_id)
    if not is_group_member(db, group_id, current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this group",
        )
    text = payload.body.strip()
    if not text:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Post body is required")
    post = Post(
        user_id=current_user.id,
        body=text,
        audience="public",
        group_id=group_id,
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return PostItemResponse(post=serialize_post(db, post, current_user.id))
