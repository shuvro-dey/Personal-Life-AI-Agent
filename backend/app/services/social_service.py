import json
from typing import List, Optional, Tuple

from sqlalchemy import and_, func, or_
from sqlalchemy.orm import Session

from app.models.audit import AuditLog
from app.models.social import Comment, Friend, Group, GroupMember, Like, Post, Reaction, Save, Video
from app.models.user import User
from app.schemas.social import (
    REACTIONS,
    CommentResponse,
    GroupResponse,
    PostResponse,
    ReactionSummaryResponse,
    VideoResponse,
)


def record_social_audit(db: Session, user_id: int, action: str, details: dict) -> None:
    """Append an audit entry for social/media operations."""
    audit = AuditLog(
        user_id=user_id,
        action=action,
        details_json=json.dumps(details),
        status="success",
    )
    db.add(audit)
    db.commit()


def are_friends(db: Session, user_a: int, user_b: int) -> bool:
    """Return True if an accepted friendship exists between user_a and user_b in either direction."""
    row = (
        db.query(Friend.id)
        .filter(
            Friend.status == "accepted",
            or_(
                and_(Friend.user_id == user_a, Friend.friend_id == user_b),
                and_(Friend.user_id == user_b, Friend.friend_id == user_a),
            ),
        )
        .first()
    )
    return row is not None


def get_friend_ids(db: Session, user_id: int) -> List[int]:
    """Return all accepted friend user IDs for user_id."""
    rows = (
        db.query(Friend)
        .filter(
            Friend.status == "accepted",
            or_(Friend.user_id == user_id, Friend.friend_id == user_id),
        )
        .all()
    )
    return [r.friend_id if r.user_id == user_id else r.user_id for r in rows]


def is_group_member(db: Session, group_id: int, user_id: int) -> bool:
    """Return True if user_id belongs to group_id."""
    return (
        db.query(GroupMember.id)
        .filter(GroupMember.group_id == group_id, GroupMember.user_id == user_id)
        .first()
        is not None
    )


def is_post_visible(db: Session, post: Post, user_id: int) -> bool:
    """Evaluate post visibility: owner > group membership > public > friends > only_me."""
    if post.user_id == user_id:
        return True
    if post.group_id is not None:
        return is_group_member(db, post.group_id, user_id)
    if post.audience == "public":
        return True
    if post.audience == "friends":
        return are_friends(db, user_id, post.user_id)
    return False


def check_item_visibility(
    db: Session, item_type: str, item_id: int, user_id: int
) -> Tuple[bool, bool]:
    """Return (visible, exists) for a reactable post, photo, or video."""
    if item_type in ("post", "photo"):
        query = db.query(Post).filter(Post.id == item_id)
        if item_type == "photo":
            query = query.filter(Post.image_url.isnot(None))
        post = query.first()
        if not post:
            return False, False
        return is_post_visible(db, post, user_id), True

    if item_type == "video":
        video = db.query(Video).filter(Video.id == item_id).first()
        if not video:
            return False, False
        visible = video.user_id == user_id or are_friends(db, user_id, video.user_id)
        return visible, True

    return False, False


def get_reaction_summary(
    db: Session, item_type: str, item_id: int, user_id: int
) -> ReactionSummaryResponse:
    """Aggregate counts across the 6 reaction types plus the caller's own reaction."""
    counts = {r: 0 for r in REACTIONS}
    grouped = (
        db.query(Reaction.reaction, func.count(Reaction.id))
        .filter(Reaction.item_type == item_type, Reaction.item_id == item_id)
        .group_by(Reaction.reaction)
        .all()
    )
    for reaction_name, count in grouped:
        if reaction_name in counts:
            counts[reaction_name] = int(count)

    mine = (
        db.query(Reaction.reaction)
        .filter(
            Reaction.item_type == item_type,
            Reaction.item_id == item_id,
            Reaction.user_id == user_id,
        )
        .first()
    )
    return ReactionSummaryResponse(
        counts=counts,
        total=sum(counts.values()),
        my_reaction=mine[0] if mine else None,
    )


def sync_like_row(db: Session, post_id: int, user_id: int, liked: bool) -> None:
    """Keep the legacy likes table in sync with the 'like' reaction."""
    existing = (
        db.query(Like)
        .filter(Like.post_id == post_id, Like.user_id == user_id)
        .first()
    )
    if liked and not existing:
        db.add(Like(post_id=post_id, user_id=user_id))
    elif not liked and existing:
        db.delete(existing)


def set_reaction(
    db: Session, item_type: str, item_id: int, user_id: int, reaction: str
) -> None:
    """Set or replace the user's single reaction on an item."""
    existing = (
        db.query(Reaction)
        .filter(
            Reaction.item_type == item_type,
            Reaction.item_id == item_id,
            Reaction.user_id == user_id,
        )
        .first()
    )
    if existing:
        existing.reaction = reaction
    else:
        db.add(
            Reaction(
                item_type=item_type,
                item_id=item_id,
                user_id=user_id,
                reaction=reaction,
            )
        )
    if item_type in ("post", "photo"):
        sync_like_row(db, item_id, user_id, reaction == "like")


def remove_reaction(db: Session, item_type: str, item_id: int, user_id: int) -> None:
    """Remove the user's reaction on an item and clear legacy like if applicable."""
    existing = (
        db.query(Reaction)
        .filter(
            Reaction.item_type == item_type,
            Reaction.item_id == item_id,
            Reaction.user_id == user_id,
        )
        .first()
    )
    if not existing:
        return
    was_like = existing.reaction == "like"
    db.delete(existing)
    if item_type in ("post", "photo") and was_like:
        sync_like_row(db, item_id, user_id, False)


def serialize_post(db: Session, post: Post, current_user_id: int) -> PostResponse:
    """Serialize a Post with counts, caller flags, and reaction summary."""
    author = db.query(User).filter(User.id == post.user_id).first()
    likes_count = (
        db.query(func.count(Like.id)).filter(Like.post_id == post.id).scalar() or 0
    )
    liked_by_me = (
        db.query(Like.id)
        .filter(Like.post_id == post.id, Like.user_id == current_user_id)
        .first()
        is not None
    )
    comments_count = (
        db.query(func.count(Comment.id)).filter(Comment.post_id == post.id).scalar() or 0
    )
    saved_by_me = (
        db.query(Save.id)
        .filter(Save.post_id == post.id, Save.user_id == current_user_id)
        .first()
        is not None
    )
    return PostResponse(
        id=post.id,
        user_id=post.user_id,
        author_name=author.name if author else "Unknown",
        body=post.body,
        image_url=post.image_url,
        audience=post.audience,
        group_id=post.group_id,
        likes=int(likes_count),
        liked_by_me=liked_by_me,
        comments_count=int(comments_count),
        saved_by_me=saved_by_me,
        reactions=get_reaction_summary(db, "post", post.id, current_user_id),
        created_at=post.created_at,
        updated_at=post.updated_at,
    )


def serialize_comment(db: Session, comment: Comment) -> CommentResponse:
    """Serialize a Comment with author name."""
    author = db.query(User).filter(User.id == comment.user_id).first()
    return CommentResponse(
        id=comment.id,
        post_id=comment.post_id,
        user_id=comment.user_id,
        author_name=author.name if author else "Unknown",
        body=comment.body,
        created_at=comment.created_at,
    )


def serialize_group(db: Session, group: Group, current_user_id: int) -> GroupResponse:
    """Serialize a Group with member count and current user membership."""
    member_count = (
        db.query(func.count(GroupMember.id))
        .filter(GroupMember.group_id == group.id)
        .scalar()
        or 0
    )
    joined = is_group_member(db, group.id, current_user_id)
    return GroupResponse(
        id=group.id,
        owner_id=group.owner_id,
        name=group.name,
        description=group.description,
        ai_allowed=bool(group.ai_allowed),
        member_count=int(member_count),
        joined=joined,
        created_at=group.created_at,
    )


def serialize_video(db: Session, video: Video, current_user_id: int) -> VideoResponse:
    """Serialize a Video with stream URL and reaction summary."""
    author = db.query(User).filter(User.id == video.user_id).first()
    return VideoResponse(
        id=video.id,
        user_id=video.user_id,
        author_name=author.name if author else "Unknown",
        title=video.title,
        filename=video.filename,
        url=f"/api/videos/{video.id}/file",
        mime_type=video.mime_type,
        size_bytes=video.size_bytes,
        reactions=get_reaction_summary(db, "video", video.id, current_user_id),
        created_at=video.created_at,
    )
