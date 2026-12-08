from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class MusicTrackResponse(BaseModel):
    id: int
    user_id: int
    title: str
    artist: str
    album: str
    duration: Optional[float] = None
    filename: str
    mime_type: str
    size_bytes: int
    play_count: int
    is_favorite: bool
    last_played_at: Optional[datetime] = None
    stream_url: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MusicTrackWrapperResponse(BaseModel):
    track: MusicTrackResponse


class MusicTracksListResponse(BaseModel):
    items: List[MusicTrackResponse]
    total: int


class MusicMetaUpdate(BaseModel):
    duration: Optional[float] = Field(default=None, gt=0, le=86400)
    title: Optional[str] = Field(default=None, max_length=200)
    artist: Optional[str] = Field(default=None, max_length=200)
    album: Optional[str] = Field(default=None, max_length=200)


class MusicPlaylistCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: str = Field(default="", max_length=500)


class MusicPlaylistUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    description: Optional[str] = Field(default=None, max_length=500)


class MusicPlaylistResponse(BaseModel):
    id: int
    user_id: int
    name: str
    description: str
    track_count: int = 0
    created_at: datetime
    updated_at: datetime


class MusicPlaylistDetailResponse(BaseModel):
    id: int
    user_id: int
    name: str
    description: str
    tracks: List[MusicTrackResponse]
    created_at: datetime
    updated_at: datetime


class MusicPlaylistWrapperResponse(BaseModel):
    playlist: MusicPlaylistResponse


class MusicPlaylistDetailWrapperResponse(BaseModel):
    playlist: MusicPlaylistDetailResponse


class MusicPlaylistsListResponse(BaseModel):
    items: List[MusicPlaylistResponse]


class MusicPlaylistAddTrackRequest(BaseModel):
    track_id: int = Field(..., ge=1)


class MusicPlaylistTrackItemResponse(BaseModel):
    id: int
    user_id: int
    playlist_id: int
    track_id: int
    position: int
    created_at: datetime


class MusicPlaylistTrackWrapperResponse(BaseModel):
    item: MusicPlaylistTrackItemResponse
