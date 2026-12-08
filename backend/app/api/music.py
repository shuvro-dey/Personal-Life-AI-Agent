from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Query, UploadFile, status
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.config import get_settings
from app.database import get_db
from app.models.music import MusicPlaylist, MusicPlaylistTrack, MusicTrack
from app.models.user import User
from app.schemas.music import (
    MusicMetaUpdate,
    MusicPlaylistAddTrackRequest,
    MusicPlaylistCreate,
    MusicPlaylistDetailResponse,
    MusicPlaylistDetailWrapperResponse,
    MusicPlaylistResponse,
    MusicPlaylistsListResponse,
    MusicPlaylistTrackItemResponse,
    MusicPlaylistTrackWrapperResponse,
    MusicPlaylistUpdate,
    MusicPlaylistWrapperResponse,
    MusicTrackResponse,
    MusicTracksListResponse,
    MusicTrackWrapperResponse,
)
from app.services.media_service import (
    AUDIO_MIME_MAP,
    build_range_response,
    delete_media_file,
    detect_audio_ext,
    extract_wav_duration,
    resolve_safe_media_path,
    save_media_bytes,
)
from app.services.social_service import record_social_audit

settings = get_settings()
router = APIRouter(prefix="/music", tags=["Offline Music"])

VALID_SORTS = {"recent", "oldest", "plays", "title"}


def _serialize_track(track: MusicTrack) -> MusicTrackResponse:
    return MusicTrackResponse(
        id=track.id,
        user_id=track.user_id,
        title=track.title,
        artist=track.artist,
        album=track.album,
        duration=track.duration,
        filename=track.filename,
        mime_type=track.mime_type,
        size_bytes=track.size_bytes,
        play_count=track.play_count,
        is_favorite=bool(track.is_favorite),
        last_played_at=track.last_played_at,
        stream_url=f"/api/music/stream/{track.id}",
        created_at=track.created_at,
    )


def _get_owned_track(db: Session, track_id: int, user_id: int) -> MusicTrack:
    track = db.query(MusicTrack).filter(MusicTrack.id == track_id).first()
    if not track:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Track not found")
    if track.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your track")
    return track


def _get_owned_playlist(db: Session, playlist_id: int, user_id: int) -> MusicPlaylist:
    playlist = db.query(MusicPlaylist).filter(MusicPlaylist.id == playlist_id).first()
    if not playlist:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Playlist not found")
    if playlist.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your playlist")
    return playlist


def _serialize_playlist(db: Session, playlist: MusicPlaylist) -> MusicPlaylistResponse:
    track_count = (
        db.query(func.count(MusicPlaylistTrack.id))
        .filter(MusicPlaylistTrack.playlist_id == playlist.id)
        .scalar()
        or 0
    )
    return MusicPlaylistResponse(
        id=playlist.id,
        user_id=playlist.user_id,
        name=playlist.name,
        description=playlist.description,
        track_count=int(track_count),
        created_at=playlist.created_at,
        updated_at=playlist.updated_at,
    )


@router.post("/upload", response_model=MusicTrackWrapperResponse, status_code=status.HTTP_201_CREATED)
async def upload_track(
    file: UploadFile = File(...),
    title: str = Form(""),
    artist: str = Form(""),
    album: str = Form(""),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Upload a personal offline audio track (mp3/wav/ogg/m4a <= 50 MB)."""
    if not file.filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Audio file needs a filename")

    data = await file.read()
    if len(data) > settings.MUSIC_MAX_AUDIO_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File too large (max 50 MB per song)",
        )
    ext = detect_audio_ext(data, file.filename)
    if not ext:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported audio (mp3/wav/ogg/m4a only, verified by file contents)",
        )

    clean_title = (title or "").strip() or Path(file.filename).stem
    clean_title = clean_title[:200]
    clean_artist = (artist or "").strip()[:200]
    clean_album = (album or "").strip()[:200]
    duration = extract_wav_duration(data) if ext == "wav" else None

    stored_name, _ = save_media_bytes(settings.MUSIC_UPLOAD_DIR, ext, data)
    track = MusicTrack(
        user_id=current_user.id,
        title=clean_title,
        artist=clean_artist,
        album=clean_album,
        duration=duration,
        filename=stored_name,
        mime_type=AUDIO_MIME_MAP[ext],
        size_bytes=len(data),
    )
    db.add(track)
    db.commit()
    db.refresh(track)
    record_social_audit(db, current_user.id, "music_upload", {"track_id": track.id, "ext": ext})
    return MusicTrackWrapperResponse(track=_serialize_track(track))


@router.get("/tracks", response_model=MusicTracksListResponse)
def list_tracks(
    q: str = Query("", max_length=200),
    fav: bool = Query(False),
    sort: str = Query("recent"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List, search, filter, and sort the user's offline music tracks."""
    if sort not in VALID_SORTS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid sort option")

    query = db.query(MusicTrack).filter(MusicTrack.user_id == current_user.id)
    if q.strip():
        pattern = f"%{q.strip()}%"
        query = query.filter(
            or_(
                MusicTrack.title.ilike(pattern),
                MusicTrack.artist.ilike(pattern),
                MusicTrack.album.ilike(pattern),
            )
        )
    if fav:
        query = query.filter(MusicTrack.is_favorite == True)

    if sort == "oldest":
        query = query.order_by(MusicTrack.created_at.asc(), MusicTrack.id.asc())
    elif sort == "plays":
        query = query.order_by(MusicTrack.play_count.desc(), MusicTrack.last_played_at.desc(), MusicTrack.id.desc())
    elif sort == "title":
        query = query.order_by(func.lower(MusicTrack.title).asc(), MusicTrack.id.asc())
    else:
        query = query.order_by(MusicTrack.created_at.desc(), MusicTrack.id.desc())

    tracks = query.offset(offset).limit(limit).all()
    total = db.query(func.count(MusicTrack.id)).filter(MusicTrack.user_id == current_user.id).scalar() or 0
    return MusicTracksListResponse(items=[_serialize_track(t) for t in tracks], total=int(total))


@router.get("/tracks/{track_id}", response_model=MusicTrackWrapperResponse)
def get_track(
    track_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get metadata for a single owned music track."""
    track = _get_owned_track(db, track_id, current_user.id)
    return MusicTrackWrapperResponse(track=_serialize_track(track))


@router.post("/tracks/{track_id}/meta", response_model=MusicTrackWrapperResponse)
def update_track_meta(
    track_id: int,
    payload: MusicMetaUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update track duration (when unset) or title/artist/album metadata."""
    track = _get_owned_track(db, track_id, current_user.id)
    if payload.duration is not None and track.duration is None:
        track.duration = round(float(payload.duration), 2)
    if payload.title is not None:
        track.title = payload.title.strip()
    if payload.artist is not None:
        track.artist = payload.artist.strip()
    if payload.album is not None:
        track.album = payload.album.strip()
    db.commit()
    db.refresh(track)
    return MusicTrackWrapperResponse(track=_serialize_track(track))


@router.post("/tracks/{track_id}/favorite", response_model=MusicTrackWrapperResponse)
def toggle_favorite(
    track_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Toggle favorite state on a track."""
    track = _get_owned_track(db, track_id, current_user.id)
    track.is_favorite = not bool(track.is_favorite)
    db.commit()
    db.refresh(track)
    return MusicTrackWrapperResponse(track=_serialize_track(track))


@router.post("/tracks/{track_id}/played", response_model=MusicTrackWrapperResponse)
def mark_played(
    track_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Increment play count and update last_played_at timestamp."""
    track = _get_owned_track(db, track_id, current_user.id)
    track.play_count += 1
    track.last_played_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(track)
    return MusicTrackWrapperResponse(track=_serialize_track(track))


@router.delete("/tracks/{track_id}")
def delete_track(
    track_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete an owned track and its local audio file."""
    track = _get_owned_track(db, track_id, current_user.id)
    delete_media_file(settings.MUSIC_UPLOAD_DIR, track.filename)
    db.delete(track)
    db.commit()
    return {"deleted": True}


@router.get("/stream/{track_id}")
def stream_track(
    track_id: int,
    range_header: Optional[str] = Header(default=None, alias="Range"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Stream audio bytes with HTTP Range (206/416) for the track owner."""
    track = _get_owned_track(db, track_id, current_user.id)
    file_path = resolve_safe_media_path(settings.MUSIC_UPLOAD_DIR, track.filename)
    return build_range_response(file_path, track.mime_type, range_header)


@router.get("/playlists", response_model=MusicPlaylistsListResponse)
def list_playlists(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List the current user's music playlists."""
    playlists = (
        db.query(MusicPlaylist)
        .filter(MusicPlaylist.user_id == current_user.id)
        .order_by(MusicPlaylist.id.desc())
        .all()
    )
    return MusicPlaylistsListResponse(items=[_serialize_playlist(db, pl) for pl in playlists])


@router.post("/playlists", response_model=MusicPlaylistWrapperResponse, status_code=status.HTTP_201_CREATED)
def create_playlist(
    payload: MusicPlaylistCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new offline music playlist."""
    name = payload.name.strip()
    if not name:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Playlist name is required")
    playlist = MusicPlaylist(
        user_id=current_user.id,
        name=name,
        description=(payload.description or "").strip(),
    )
    db.add(playlist)
    db.commit()
    db.refresh(playlist)
    return MusicPlaylistWrapperResponse(playlist=_serialize_playlist(db, playlist))


@router.get("/playlists/{playlist_id}", response_model=MusicPlaylistDetailWrapperResponse)
def get_playlist(
    playlist_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve a playlist with its ordered tracks."""
    playlist = _get_owned_playlist(db, playlist_id, current_user.id)
    rows = (
        db.query(MusicTrack)
        .join(MusicPlaylistTrack, MusicPlaylistTrack.track_id == MusicTrack.id)
        .filter(
            MusicPlaylistTrack.playlist_id == playlist.id,
            MusicPlaylistTrack.user_id == current_user.id,
        )
        .order_by(MusicPlaylistTrack.position.asc(), MusicPlaylistTrack.id.asc())
        .all()
    )
    detail = MusicPlaylistDetailResponse(
        id=playlist.id,
        user_id=playlist.user_id,
        name=playlist.name,
        description=playlist.description,
        tracks=[_serialize_track(t) for t in rows],
        created_at=playlist.created_at,
        updated_at=playlist.updated_at,
    )
    return MusicPlaylistDetailWrapperResponse(playlist=detail)


@router.put("/playlists/{playlist_id}", response_model=MusicPlaylistWrapperResponse)
def update_playlist(
    playlist_id: int,
    payload: MusicPlaylistUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update a playlist's name or description."""
    playlist = _get_owned_playlist(db, playlist_id, current_user.id)
    if payload.name is not None:
        cleaned = payload.name.strip()
        if not cleaned:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Playlist name cannot be empty")
        playlist.name = cleaned
    if payload.description is not None:
        playlist.description = payload.description.strip()
    db.commit()
    db.refresh(playlist)
    return MusicPlaylistWrapperResponse(playlist=_serialize_playlist(db, playlist))


@router.delete("/playlists/{playlist_id}")
def delete_playlist(
    playlist_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete an owned playlist."""
    playlist = _get_owned_playlist(db, playlist_id, current_user.id)
    db.delete(playlist)
    db.commit()
    return {"deleted": True}


@router.post(
    "/playlists/{playlist_id}/tracks",
    response_model=MusicPlaylistTrackWrapperResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_playlist_track(
    playlist_id: int,
    payload: MusicPlaylistAddTrackRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Add an owned track to an owned playlist."""
    playlist = _get_owned_playlist(db, playlist_id, current_user.id)
    _get_owned_track(db, payload.track_id, current_user.id)

    max_pos = (
        db.query(func.coalesce(func.max(MusicPlaylistTrack.position), -1))
        .filter(MusicPlaylistTrack.playlist_id == playlist.id)
        .scalar()
    )
    entry = MusicPlaylistTrack(
        user_id=current_user.id,
        playlist_id=playlist.id,
        track_id=payload.track_id,
        position=int(max_pos) + 1,
    )
    db.add(entry)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Track is already in this playlist")
    db.refresh(entry)
    return MusicPlaylistTrackWrapperResponse(
        item=MusicPlaylistTrackItemResponse(
            id=entry.id,
            user_id=entry.user_id,
            playlist_id=entry.playlist_id,
            track_id=entry.track_id,
            position=entry.position,
            created_at=entry.created_at,
        )
    )


@router.delete("/playlists/{playlist_id}/tracks/{track_id}")
def remove_playlist_track(
    playlist_id: int,
    track_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Remove a track from an owned playlist."""
    playlist = _get_owned_playlist(db, playlist_id, current_user.id)
    entry = (
        db.query(MusicPlaylistTrack)
        .filter(
            MusicPlaylistTrack.playlist_id == playlist.id,
            MusicPlaylistTrack.track_id == track_id,
            MusicPlaylistTrack.user_id == current_user.id,
        )
        .first()
    )
    if not entry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Track not in playlist")
    db.delete(entry)
    db.commit()
    return {"deleted": True}
