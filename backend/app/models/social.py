from datetime import datetime, timezone
from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from app.database import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Friend(Base):
    """Directional friend request / accepted friendship row between two users."""

    __tablename__ = "friends"
    __table_args__ = (
        UniqueConstraint("user_id", "friend_id", name="uq_friends_pair"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    friend_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String(20), default="pending", nullable=False, index=True)
    created_at = Column(DateTime, default=_utc_now, nullable=False)

    requester = relationship("User", foreign_keys=[user_id], back_populates="sent_friend_requests")
    recipient = relationship("User", foreign_keys=[friend_id], back_populates="received_friend_requests")


class Group(Base):
    """Community group with optional AI allowance flag."""

    __tablename__ = "groups"

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text, default="", nullable=False)
    ai_allowed = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=_utc_now, nullable=False)

    owner = relationship("User", foreign_keys=[owner_id], back_populates="owned_groups")
    members = relationship("GroupMember", back_populates="group", cascade="all, delete-orphan")
    posts = relationship("Post", back_populates="group", cascade="all, delete-orphan")


class GroupMember(Base):
    """Membership linking users to groups."""

    __tablename__ = "group_members"
    __table_args__ = (
        UniqueConstraint("group_id", "user_id", name="uq_group_member"),
    )

    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, ForeignKey("groups.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime, default=_utc_now, nullable=False)

    group = relationship("Group", back_populates="members")
    user = relationship("User", foreign_keys=[user_id], back_populates="group_memberships")


class Post(Base):
    """Social feed post or group post with optional uploaded image."""

    __tablename__ = "posts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    body = Column(Text, nullable=False)
    image_filename = Column(String(255), nullable=True)
    image_url = Column(String(500), nullable=True)
    audience = Column(String(20), default="public", nullable=False, index=True)
    group_id = Column(Integer, ForeignKey("groups.id", ondelete="CASCADE"), nullable=True, index=True)
    created_at = Column(DateTime, default=_utc_now, nullable=False, index=True)
    updated_at = Column(DateTime, default=_utc_now, onupdate=_utc_now, nullable=False)

    author = relationship("User", foreign_keys=[user_id], back_populates="posts")
    group = relationship("Group", back_populates="posts")
    comments = relationship("Comment", back_populates="post", cascade="all, delete-orphan")
    likes = relationship("Like", back_populates="post", cascade="all, delete-orphan")
    saves = relationship("Save", back_populates="post", cascade="all, delete-orphan")


class Comment(Base):
    """Comment on a visible social post."""

    __tablename__ = "comments"

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey("posts.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    body = Column(Text, nullable=False)
    created_at = Column(DateTime, default=_utc_now, nullable=False)

    post = relationship("Post", back_populates="comments")
    author = relationship("User", foreign_keys=[user_id], back_populates="comments")


class Like(Base):
    """Legacy post like record kept in sync with the 'like' reaction."""

    __tablename__ = "likes"
    __table_args__ = (
        UniqueConstraint("post_id", "user_id", name="uq_post_like_user"),
    )

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey("posts.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime, default=_utc_now, nullable=False)

    post = relationship("Post", back_populates="likes")
    user = relationship("User", foreign_keys=[user_id], back_populates="post_likes")


class Reaction(Base):
    """Unified 6-type reaction on posts, photos, or videos (one per user per item)."""

    __tablename__ = "reactions"
    __table_args__ = (
        UniqueConstraint("item_type", "item_id", "user_id", name="uq_reaction_item_user"),
        Index("ix_reactions_item", "item_type", "item_id"),
    )

    id = Column(Integer, primary_key=True, index=True)
    item_type = Column(String(20), nullable=False)
    item_id = Column(Integer, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    reaction = Column(String(32), nullable=False)
    created_at = Column(DateTime, default=_utc_now, nullable=False)

    user = relationship("User", foreign_keys=[user_id], back_populates="reactions")


class Save(Base):
    """Bookmarked / saved post per user."""

    __tablename__ = "saves"
    __table_args__ = (
        UniqueConstraint("post_id", "user_id", name="uq_save_post_user"),
    )

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey("posts.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime, default=_utc_now, nullable=False)

    post = relationship("Post", back_populates="saves")
    user = relationship("User", foreign_keys=[user_id], back_populates="saved_posts")


class Video(Base):
    """Locally stored video shared with friends."""

    __tablename__ = "videos"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), default="", nullable=False)
    filename = Column(String(255), unique=True, nullable=False)
    mime_type = Column(String(100), default="video/mp4", nullable=False)
    size_bytes = Column(BigInteger, default=0, nullable=False)
    created_at = Column(DateTime, default=_utc_now, nullable=False, index=True)

    author = relationship("User", foreign_keys=[user_id], back_populates="videos")
