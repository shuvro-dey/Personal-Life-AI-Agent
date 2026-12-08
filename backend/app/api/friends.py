from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database import get_db
from app.models.social import Friend
from app.models.user import User
from app.schemas.social import (
    FriendActionRequest,
    FriendListResponse,
    FriendRequestsResponse,
    FriendStatusResponse,
    FriendUserResponse,
    UserSearchResponse,
)
from app.services.social_service import get_friend_ids, record_social_audit

router = APIRouter(tags=["Friends & Users"])


@router.get("/users/search", response_model=UserSearchResponse)
def search_users(
    q: str = Query("", max_length=120),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Search registered users by name or email (excluding the caller)."""
    term = q.strip()
    query = db.query(User).filter(User.id != current_user.id)
    if term:
        pattern = f"%{term}%"
        query = query.filter(or_(User.name.ilike(pattern), User.email.ilike(pattern)))
    users = query.order_by(User.name.asc()).limit(25).all()
    return UserSearchResponse(users=[FriendUserResponse.model_validate(u) for u in users])


@router.post("/friends/request", response_model=FriendStatusResponse, status_code=status.HTTP_201_CREATED)
def send_friend_request(
    payload: FriendActionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Send a friend request; auto-accepts if the target already sent a pending request."""
    target_id = payload.user_id
    if target_id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot friend yourself")

    target_user = db.query(User).filter(User.id == target_id).first()
    if not target_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    existing = (
        db.query(Friend)
        .filter(
            or_(
                and_(Friend.user_id == current_user.id, Friend.friend_id == target_id),
                and_(Friend.user_id == target_id, Friend.friend_id == current_user.id),
            )
        )
        .first()
    )
    if existing:
        if existing.status == "accepted":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Already friends")
        if existing.user_id == current_user.id:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Friend request already sent")
        existing.status = "accepted"
        db.commit()
        record_social_audit(db, current_user.id, "friend_accept", {"target_user_id": target_id})
        return FriendStatusResponse(status="accepted")

    db.add(Friend(user_id=current_user.id, friend_id=target_id, status="pending"))
    db.commit()
    record_social_audit(db, current_user.id, "friend_request", {"target_user_id": target_id})
    return FriendStatusResponse(status="pending")


@router.post("/friends/accept", response_model=FriendStatusResponse)
def accept_friend_request(
    payload: FriendActionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Accept an incoming pending friend request."""
    req = (
        db.query(Friend)
        .filter(
            Friend.user_id == payload.user_id,
            Friend.friend_id == current_user.id,
            Friend.status == "pending",
        )
        .first()
    )
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No pending friend request")

    req.status = "accepted"
    db.commit()
    record_social_audit(db, current_user.id, "friend_accept", {"target_user_id": payload.user_id})
    return FriendStatusResponse(status="accepted")


@router.post("/friends/reject")
def reject_friend_request(
    payload: FriendActionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Reject an incoming pending friend request."""
    req = (
        db.query(Friend)
        .filter(
            Friend.user_id == payload.user_id,
            Friend.friend_id == current_user.id,
            Friend.status == "pending",
        )
        .first()
    )
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No pending friend request")

    db.delete(req)
    db.commit()
    return {"ok": True}


@router.get("/friends", response_model=FriendListResponse)
def list_friends(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List accepted friends for the current user."""
    ids = get_friend_ids(db, current_user.id)
    if not ids:
        return FriendListResponse(friends=[])
    users = db.query(User).filter(User.id.in_(ids)).order_by(User.name.asc()).all()
    return FriendListResponse(friends=[FriendUserResponse.model_validate(u) for u in users])


@router.get("/friends/requests", response_model=FriendRequestsResponse)
def list_friend_requests(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List incoming and outgoing pending friend requests."""
    incoming_users = (
        db.query(User)
        .join(Friend, Friend.user_id == User.id)
        .filter(Friend.friend_id == current_user.id, Friend.status == "pending")
        .order_by(Friend.created_at.desc())
        .all()
    )
    outgoing_users = (
        db.query(User)
        .join(Friend, Friend.friend_id == User.id)
        .filter(Friend.user_id == current_user.id, Friend.status == "pending")
        .order_by(Friend.created_at.desc())
        .all()
    )
    return FriendRequestsResponse(
        incoming=[FriendUserResponse.model_validate(u) for u in incoming_users],
        outgoing=[FriendUserResponse.model_validate(u) for u in outgoing_users],
    )
