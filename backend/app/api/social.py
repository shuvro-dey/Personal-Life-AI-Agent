from fastapi import APIRouter, Depends, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import and_, func, or_
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.config import get_settings
from app.database import get_db
from app.models.social import Comment, Group, GroupMember, Like, Post, Reaction, Save
from app.models.user import User
from app.schemas.social import (
    AUDIENCE_OPTIONS,
    CommentCreate,
    CommentItemResponse,
    CommentsListResponse,
    FeedResponse,
    PostItemResponse,
    PostUpdate,
    ReactionActionResponse,
    ReactionRequest,
)
from app.services.media_service import (
    IMAGE_MIME_MAP,
    delete_media_file,
    detect_image_ext,
    resolve_safe_media_path,
    save_media_bytes,
)
from app.services.social_service import (
    check_item_visibility,
    get_friend_ids,
    get_reaction_summary,
    is_group_member,
    is_post_visible,
    remove_reaction,
    serialize_comment,
    serialize_post,
    set_reaction,
    sync_like_row,
)

settings = get_settings()
router = APIRouter(tags=["Feed, Posts & Reactions"])


def _get_visible_post_or_404(db: Session, post_id: int, user_id: int) -> Post:
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post or not is_post_visible(db, post, user_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    return post


def _get_owned_post_or_error(db: Session, post_id: int, user_id: int) -> Post:
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    if post.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your post")
    return post


@router.get("/feed", response_model=FeedResponse)
def get_feed(
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return own posts, friends' public/friends posts, and joined group posts."""
    friend_ids = get_friend_ids(db, current_user.id)
    conditions = [Post.user_id == current_user.id]
    if friend_ids:
        conditions.append(
            and_(
                Post.group_id.is_(None),
                Post.audience.in_(("public", "friends")),
                Post.user_id.in_(friend_ids),
            )
        )
    joined_group_ids = [
        row[0]
        for row in db.query(GroupMember.group_id)
        .filter(GroupMember.user_id == current_user.id)
        .all()
    ]
    if joined_group_ids:
        conditions.append(Post.group_id.in_(joined_group_ids))

    posts = (
        db.query(Post)
        .filter(or_(*conditions))
        .order_by(Post.created_at.desc(), Post.id.desc())
        .limit(limit)
        .all()
    )
    return FeedResponse(posts=[serialize_post(db, p, current_user.id) for p in posts])


@router.post("/posts", response_model=PostItemResponse, status_code=status.HTTP_201_CREATED)
async def create_post(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a post from JSON or multipart/form-data (with optional <=5 MB image)."""
    ctype = (request.headers.get("content-type") or "").lower()
    image_filename = None

    if "multipart/form-data" in ctype:
        form = await request.form()
        raw_body = form.get("body")
        raw_audience = form.get("audience") or "public"
        raw_group_id = form.get("group_id")
        upload = form.get("file")
        if upload and (isinstance(upload, UploadFile) or hasattr(upload, "read")):
            data = await upload.read()
            if upload.filename or data:
                if len(data) > settings.SOCIAL_MAX_IMAGE_BYTES:
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail="Image must be <= 5 MB",
                    )
                ext = detect_image_ext(data, upload.filename or "")
                if not ext:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Invalid image (png/jpeg/gif/webp only)",
                    )
                image_filename, _ = save_media_bytes(settings.SOCIAL_UPLOAD_DIR, ext, data)
    else:
        try:
            payload = await request.json()
        except Exception:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON body")
        if not isinstance(payload, dict):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="JSON object expected")
        raw_body = payload.get("body")
        raw_audience = payload.get("audience") or "public"
        raw_group_id = payload.get("group_id")

    if not isinstance(raw_body, str) or not raw_body.strip():
        delete_media_file(settings.SOCIAL_UPLOAD_DIR, image_filename)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Post body is required")
    body_text = raw_body.strip()
    if len(body_text) > 5000:
        delete_media_file(settings.SOCIAL_UPLOAD_DIR, image_filename)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Post body max 5000 chars")

    audience = str(raw_audience)
    if audience not in AUDIENCE_OPTIONS:
        delete_media_file(settings.SOCIAL_UPLOAD_DIR, image_filename)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="audience must be public, friends, or only_me",
        )

    group_id = None
    if raw_group_id not in (None, "", 0, "0"):
        try:
            group_id = int(raw_group_id)
        except (TypeError, ValueError):
            delete_media_file(settings.SOCIAL_UPLOAD_DIR, image_filename)
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid group_id")

        group = db.query(Group).filter(Group.id == group_id).first()
        if not group:
            delete_media_file(settings.SOCIAL_UPLOAD_DIR, image_filename)
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Group not found")
        if not is_group_member(db, group_id, current_user.id):
            delete_media_file(settings.SOCIAL_UPLOAD_DIR, image_filename)
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not a member of this group",
            )

    post = Post(
        user_id=current_user.id,
        body=body_text,
        image_filename=image_filename,
        audience=audience,
        group_id=group_id,
    )
    db.add(post)
    db.flush()
    if image_filename:
        post.image_url = f"/api/posts/{post.id}/image"
    db.commit()
    db.refresh(post)
    return PostItemResponse(post=serialize_post(db, post, current_user.id))


@router.get("/posts/{post_id}/image")
def get_post_image(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Serve a post's uploaded image if the post is visible to the current user."""
    post = _get_visible_post_or_404(db, post_id, current_user.id)
    if not post.image_filename:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Image not found")
    path = resolve_safe_media_path(settings.SOCIAL_UPLOAD_DIR, post.image_filename)
    if not path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Image file missing")
    ext = path.suffix.lstrip(".").lower()
    return FileResponse(path=str(path), media_type=IMAGE_MIME_MAP.get(ext, "application/octet-stream"))


@router.put("/posts/{post_id}", response_model=PostItemResponse)
def update_post(
    post_id: int,
    payload: PostUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update a post's body or audience (owner only)."""
    post = _get_owned_post_or_error(db, post_id, current_user.id)
    if payload.body is None and payload.audience is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Nothing to update")
    if payload.body is not None:
        cleaned = payload.body.strip()
        if not cleaned:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Body cannot be empty")
        post.body = cleaned
    if payload.audience is not None:
        post.audience = payload.audience
    db.commit()
    db.refresh(post)
    return PostItemResponse(post=serialize_post(db, post, current_user.id))


@router.delete("/posts/{post_id}")
def delete_post(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a post, its reactions, and its uploaded image (owner only)."""
    post = _get_owned_post_or_error(db, post_id, current_user.id)
    delete_media_file(settings.SOCIAL_UPLOAD_DIR, post.image_filename)
    db.query(Reaction).filter(
        Reaction.item_id == post_id,
        Reaction.item_type.in_(("post", "photo")),
    ).delete(synchronize_session=False)
    db.delete(post)
    db.commit()
    return {"ok": True}


@router.post("/posts/{post_id}/like")
def like_post(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Legacy like endpoint mapped onto the 'like' reaction."""
    _get_visible_post_or_404(db, post_id, current_user.id)
    set_reaction(db, "post", post_id, current_user.id, "like")
    db.commit()
    count = db.query(func.count(Like.id)).filter(Like.post_id == post_id).scalar() or 0
    return {"likes": int(count)}


@router.delete("/posts/{post_id}/like")
def unlike_post(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Legacy unlike endpoint preserving non-like reactions."""
    _get_visible_post_or_404(db, post_id, current_user.id)
    existing = (
        db.query(Reaction)
        .filter(
            Reaction.item_type == "post",
            Reaction.item_id == post_id,
            Reaction.user_id == current_user.id,
        )
        .first()
    )
    if existing and existing.reaction == "like":
        remove_reaction(db, "post", post_id, current_user.id)
    else:
        sync_like_row(db, post_id, current_user.id, False)
    db.commit()
    count = db.query(func.count(Like.id)).filter(Like.post_id == post_id).scalar() or 0
    return {"likes": int(count)}


@router.get("/reactions", response_model=ReactionActionResponse)
def get_reactions(
    item_type: str = Query(...),
    item_id: int = Query(..., ge=1),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return aggregate reaction counts and caller's reaction for a visible item."""
    if item_type not in ("post", "video", "photo"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid item_type")
    visible, exists = check_item_visibility(db, item_type, item_id, current_user.id)
    if not exists or not visible:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    return ReactionActionResponse(reactions=get_reaction_summary(db, item_type, item_id, current_user.id))


@router.post("/reactions", response_model=ReactionActionResponse)
def toggle_or_set_reaction(
    payload: ReactionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Toggle or switch the user's reaction on a post, photo, or video."""
    visible, exists = check_item_visibility(db, payload.item_type, payload.item_id, current_user.id)
    if not exists or not visible:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")

    existing = (
        db.query(Reaction)
        .filter(
            Reaction.item_type == payload.item_type,
            Reaction.item_id == payload.item_id,
            Reaction.user_id == current_user.id,
        )
        .first()
    )
    if existing and existing.reaction == payload.reaction:
        remove_reaction(db, payload.item_type, payload.item_id, current_user.id)
    else:
        set_reaction(db, payload.item_type, payload.item_id, current_user.id, payload.reaction)
    db.commit()

    summary = get_reaction_summary(db, payload.item_type, payload.item_id, current_user.id)
    likes = summary.counts["like"] if payload.item_type in ("post", "photo") else None
    return ReactionActionResponse(reactions=summary, likes=likes)


@router.delete("/reactions", response_model=ReactionActionResponse)
def delete_reaction(
    item_type: str = Query(...),
    item_id: int = Query(..., ge=1),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Remove the caller's reaction from a visible item."""
    if item_type not in ("post", "video", "photo"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid item_type")
    visible, exists = check_item_visibility(db, item_type, item_id, current_user.id)
    if not exists or not visible:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    remove_reaction(db, item_type, item_id, current_user.id)
    db.commit()
    return ReactionActionResponse(reactions=get_reaction_summary(db, item_type, item_id, current_user.id))


@router.get("/posts/{post_id}/comments", response_model=CommentsListResponse)
def list_comments(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List comments on a visible post."""
    _get_visible_post_or_404(db, post_id, current_user.id)
    rows = (
        db.query(Comment)
        .filter(Comment.post_id == post_id)
        .order_by(Comment.created_at.asc(), Comment.id.asc())
        .all()
    )
    return CommentsListResponse(comments=[serialize_comment(db, c) for c in rows])


@router.post("/posts/{post_id}/comments", response_model=CommentItemResponse, status_code=status.HTTP_201_CREATED)
def add_comment(
    post_id: int,
    payload: CommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Add a comment to a visible post."""
    _get_visible_post_or_404(db, post_id, current_user.id)
    text = payload.body.strip()
    if not text:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Comment body is required")
    comment = Comment(post_id=post_id, user_id=current_user.id, body=text)
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return CommentItemResponse(comment=serialize_comment(db, comment))


@router.post("/posts/{post_id}/save")
def save_post(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Bookmark a visible post."""
    _get_visible_post_or_404(db, post_id, current_user.id)
    existing = (
        db.query(Save)
        .filter(Save.post_id == post_id, Save.user_id == current_user.id)
        .first()
    )
    if not existing:
        db.add(Save(post_id=post_id, user_id=current_user.id))
        db.commit()
    return {"ok": True}


@router.delete("/posts/{post_id}/save")
def unsave_post(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Remove a post bookmark."""
    _get_visible_post_or_404(db, post_id, current_user.id)
    db.query(Save).filter(Save.post_id == post_id, Save.user_id == current_user.id).delete()
    db.commit()
    return {"ok": True}


@router.get("/saved", response_model=FeedResponse)
def list_saved_posts(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return posts saved by the current user (filtering out any that became invisible)."""
    rows = (
        db.query(Post)
        .join(Save, Save.post_id == Post.id)
        .filter(Save.user_id == current_user.id)
        .order_by(Save.created_at.desc(), Save.id.desc())
        .all()
    )
    visible_posts = [p for p in rows if is_post_visible(db, p, current_user.id)]
    return FeedResponse(posts=[serialize_post(db, p, current_user.id) for p in visible_posts])
