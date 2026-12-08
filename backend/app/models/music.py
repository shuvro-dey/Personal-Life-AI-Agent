from datetime import datetime, timezone
from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from app.database import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class MusicTrack(Base):
    """User-owned offline music track stored locally on disk."""

    __tablename__ = "music_tracks"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), default="", nullable=False)
    artist = Column(String(200), default="", nullable=False)
    album = Column(String(200), default="", nullable=False)
    duration = Column(Float, nullable=True)
    filename = Column(String(255), unique=True, nullable=False)
    mime_type = Column(String(100), default="audio/mpeg", nullable=False)
    size_bytes = Column(BigInteger, default=0, nullable=False)
    play_count = Column(Integer, default=0, nullable=False)
    is_favorite = Column(Boolean, default=False, nullable=False, index=True)
    last_played_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=_utc_now, nullable=False, index=True)

    user = relationship("User", foreign_keys=[user_id], back_populates="music_tracks")
    playlist_entries = relationship("MusicPlaylistTrack", back_populates="track", cascade="all, delete-orphan")


class MusicPlaylist(Base):
    """User-owned offline music playlist."""

    __tablename__ = "music_playlists"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text, default="", nullable=False)
    created_at = Column(DateTime, default=_utc_now, nullable=False)
    updated_at = Column(DateTime, default=_utc_now, onupdate=_utc_now, nullable=False)

    user = relationship("User", foreign_keys=[user_id], back_populates="music_playlists")
    entries = relationship("MusicPlaylistTrack", back_populates="playlist", cascade="all, delete-orphan")


class MusicPlaylistTrack(Base):
    """Ordered association between a MusicPlaylist and a MusicTrack."""

    __tablename__ = "music_playlist_tracks"
    __table_args__ = (
        UniqueConstraint("playlist_id", "track_id", name="uq_music_playlist_track"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    playlist_id = Column(Integer, ForeignKey("music_playlists.id", ondelete="CASCADE"), nullable=False, index=True)
    track_id = Column(Integer, ForeignKey("music_tracks.id", ondelete="CASCADE"), nullable=False, index=True)
    position = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=_utc_now, nullable=False)

    user = relationship("User", foreign_keys=[user_id])
    playlist = relationship("MusicPlaylist", back_populates="entries")
    track = relationship("MusicTrack", back_populates="playlist_entries")
