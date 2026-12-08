from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.orm import relationship
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    name = Column(String(120), nullable=False)
    preferred_language = Column(String(10), default="en", nullable=False)
    timezone = Column(String(50), default="Asia/Dhaka", nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    shopping_lists = relationship("ShoppingList", back_populates="user", cascade="all, delete-orphan")
    shopping_items = relationship("ShoppingItem", back_populates="user", cascade="all, delete-orphan")
    reminders = relationship("Reminder", back_populates="user", cascade="all, delete-orphan")
    study_sessions = relationship("StudySession", back_populates="user", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="user", cascade="all, delete-orphan")
    storage_folders = relationship("StorageFolder", back_populates="user", cascade="all, delete-orphan")
    storage_files = relationship("StorageFile", back_populates="user", cascade="all, delete-orphan")
    sent_friend_requests = relationship("Friend", foreign_keys="Friend.user_id", back_populates="requester", cascade="all, delete-orphan")
    received_friend_requests = relationship("Friend", foreign_keys="Friend.friend_id", back_populates="recipient", cascade="all, delete-orphan")
    owned_groups = relationship("Group", back_populates="owner", cascade="all, delete-orphan")
    group_memberships = relationship("GroupMember", back_populates="user", cascade="all, delete-orphan")
    posts = relationship("Post", back_populates="author", cascade="all, delete-orphan")
    comments = relationship("Comment", back_populates="author", cascade="all, delete-orphan")
    post_likes = relationship("Like", back_populates="user", cascade="all, delete-orphan")
    reactions = relationship("Reaction", back_populates="user", cascade="all, delete-orphan")
    saved_posts = relationship("Save", back_populates="user", cascade="all, delete-orphan")
    videos = relationship("Video", back_populates="author", cascade="all, delete-orphan")
    music_tracks = relationship("MusicTrack", back_populates="user", cascade="all, delete-orphan")
    music_playlists = relationship("MusicPlaylist", back_populates="user", cascade="all, delete-orphan")
