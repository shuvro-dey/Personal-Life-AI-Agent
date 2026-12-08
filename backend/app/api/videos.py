from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, UploadFile, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.config import get_settings
from app.database import get_db
from app.models.social import Reaction, Video
from app.models.user import User
from app.schemas.social import VideoCreateResponse, VideosListResponse
from app.services.media_service import (
    VIDEO_MIME_MAP,
    build_range_response,
    delete_media_file,
    detect_video_ext,
    resolve_safe_media_path,
    save_media_bytes,
)
from app.services.social_service import are_friends, get_friend_ids, serialize_video

settings = get_settings()
router = APIRouter(prefix="/videos", tags=["Videos"])


@router.post("", response_model=VideoCreateResponse, status_code=status.HTTP_201_CREATED)
async def upload_video(
    file: UploadFile = File(...),
    title: str = Form(""),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Upload a local video (mp4/webm/mov <= 100 MB, magic-byte verified)."""
    data = await file.read()
    if len(data) > settings.SOCIAL_MAX_VIDEO_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Video must be <= 100 MB",
        )
    ext = detect_video_ext(data, file.filename or "")
    if not ext:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid video (mp4/webm/mov only)",
        )
    clean_title = (title or "").strip()[:200]
    stored_name, _ = save_media_bytes(settings.SOCIAL_UPLOAD_DIR, ext, data)
    video = Video(
        user_id=current_user.id,
        title=clean_title,
        filename=stored_name,
        mime_type=VIDEO_MIME_MAP[ext],
        size_bytes=len(data),
    )
    db.add(video)
    db.commit()
    db.refresh(video)
    serialized = serialize_video(db, video, current_user.id)
    return VideoCreateResponse(
        id=video.id,
        title=video.title,
        url=serialized.url,
        video=serialized,
    )


@router.get("", response_model=VideosListResponse)
def list_videos(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List videos belonging to the current user and their accepted friends."""
    friend_ids = get_friend_ids(db, current_user.id)
    if friend_ids:
        cond = or_(Video.user_id == current_user.id, Video.user_id.in_(friend_ids))
    else:
        cond = Video.user_id == current_user.id
    rows = db.query(Video).filter(cond).order_by(Video.created_at.desc(), Video.id.desc()).all()
    return VideosListResponse(videos=[serialize_video(db, v, current_user.id) for v in rows])


@router.get("/{video_id}/file")
def stream_video(
    video_id: int,
    range_header: Optional[str] = Header(default=None, alias="Range"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Stream video bytes with HTTP Range (206/416) to owner or accepted friends."""
    video = db.query(Video).filter(Video.id == video_id).first()
    if not video:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video not found")
    if video.user_id != current_user.id and not are_friends(db, current_user.id, video.user_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed")

    file_path = resolve_safe_media_path(settings.SOCIAL_UPLOAD_DIR, video.filename)
    return build_range_response(file_path, video.mime_type, range_header)


@router.delete("/{video_id}")
def delete_video(
    video_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a video, its reactions, and its file on disk (owner only)."""
    video = db.query(Video).filter(Video.id == video_id).first()
    if not video:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video not found")
    if video.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your video")

    db.query(Reaction).filter(
        Reaction.item_type == "video",
        Reaction.item_id == video_id,
    ).delete(synchronize_session=False)
    delete_media_file(settings.SOCIAL_UPLOAD_DIR, video.filename)
    db.delete(video)
    db.commit()
    return {"ok": True}
