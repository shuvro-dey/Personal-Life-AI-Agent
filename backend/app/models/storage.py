from datetime import datetime, timezone
from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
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


class StorageFolder(Base):
    """User-owned folder inside Personal Cloud Storage (supports nesting and soft deletion)."""

    __tablename__ = "storage_folders"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    parent_id = Column(Integer, ForeignKey("storage_folders.id", ondelete="CASCADE"), nullable=True, index=True)
    name = Column(String(255), nullable=False)
    is_trashed = Column(Boolean, default=False, nullable=False, index=True)
    trashed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=_utc_now, nullable=False)
    updated_at = Column(DateTime, default=_utc_now, onupdate=_utc_now, nullable=False)

    user = relationship("User", back_populates="storage_folders")
    parent = relationship("StorageFolder", remote_side=[id], back_populates="children")
    children = relationship("StorageFolder", back_populates="parent", cascade="all, delete-orphan")
    files = relationship("StorageFile", back_populates="folder")


class StorageFile(Base):
    """Metadata for a user-uploaded file in Personal Cloud Storage."""

    __tablename__ = "storage_files"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    folder_id = Column(Integer, ForeignKey("storage_folders.id", ondelete="SET NULL"), nullable=True, index=True)
    original_name = Column(String(255), nullable=False)
    stored_filename = Column(String(255), unique=True, nullable=False)
    relative_storage_key = Column(String(500), nullable=False)
    mime_type = Column(String(150), nullable=False)
    file_extension = Column(String(32), nullable=False)
    file_category = Column(String(32), nullable=False, index=True)
    size_bytes = Column(BigInteger, nullable=False)
    sha256_hash = Column(String(64), nullable=True)
    extracted_text = Column(Text, nullable=True)
    ai_summary = Column(Text, nullable=True)
    is_starred = Column(Boolean, default=False, nullable=False, index=True)
    is_trashed = Column(Boolean, default=False, nullable=False, index=True)
    trashed_at = Column(DateTime, nullable=True)
    last_accessed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=_utc_now, nullable=False, index=True)
    updated_at = Column(DateTime, default=_utc_now, onupdate=_utc_now, nullable=False)

    user = relationship("User", back_populates="storage_files")
    folder = relationship("StorageFolder", back_populates="files")
    shares = relationship("StorageShare", back_populates="file", cascade="all, delete-orphan")


class StorageShare(Base):
    """Explicit ownership and permission grant sharing a file with another user."""

    __tablename__ = "storage_shares"
    __table_args__ = (
        UniqueConstraint("file_id", "shared_with_user_id", name="uq_storage_share_file_user"),
    )

    id = Column(Integer, primary_key=True, index=True)
    file_id = Column(Integer, ForeignKey("storage_files.id", ondelete="CASCADE"), nullable=False, index=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    shared_with_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    permission = Column(String(20), default="view", nullable=False)
    created_at = Column(DateTime, default=_utc_now, nullable=False)

    file = relationship("StorageFile", back_populates="shares")
    owner = relationship("User", foreign_keys=[owner_id])
    shared_with_user = relationship("User", foreign_keys=[shared_with_user_id])
