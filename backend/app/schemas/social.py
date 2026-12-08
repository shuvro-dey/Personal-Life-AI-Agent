from datetime import datetime
from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field

REACTIONS = ("like", "love", "care", "haha", "salam", "dhonnobad")
REACTION_ITEMS = ("post", "video", "photo")
AUDIENCE_OPTIONS = ("public", "friends", "only_me")

ReactionType = Literal["like", "love", "care", "haha", "salam", "dhonnobad"]
ReactionItemType = Literal["post", "video", "photo"]
AudienceType = Literal["public", "friends", "only_me"]


class FriendActionRequest(BaseModel):
    user_id: int = Field(..., ge=1)


class FriendUserResponse(BaseModel):
    id: int
    name: str
    email: str

    model_config = ConfigDict(from_attributes=True)


class FriendListResponse(BaseModel):
    friends: List[FriendUserResponse]


class FriendRequestsResponse(BaseModel):
    incoming: List[FriendUserResponse]
    outgoing: List[FriendUserResponse]


class FriendStatusResponse(BaseModel):
    status: str


class UserSearchResponse(BaseModel):
    users: List[FriendUserResponse]


class ReactionSummaryResponse(BaseModel):
    counts: Dict[str, int]
    total: int
    my_reaction: Optional[str] = None


class ReactionRequest(BaseModel):
    item_type: ReactionItemType
    item_id: int = Field(..., ge=1)
    reaction: ReactionType


class ReactionActionResponse(BaseModel):
    reactions: ReactionSummaryResponse
    likes: Optional[int] = None


class PostUpdate(BaseModel):
    body: Optional[str] = Field(default=None, min_length=1, max_length=5000)
    audience: Optional[AudienceType] = None


class PostResponse(BaseModel):
    id: int
    user_id: int
    author_name: str
    body: str
    image_url: Optional[str] = None
    audience: str
    group_id: Optional[int] = None
    likes: int = 0
    liked_by_me: bool = False
    comments_count: int = 0
    saved_by_me: bool = False
    reactions: ReactionSummaryResponse
    created_at: datetime
    updated_at: datetime


class FeedResponse(BaseModel):
    posts: List[PostResponse]


class PostItemResponse(BaseModel):
    post: PostResponse


class CommentCreate(BaseModel):
    body: str = Field(..., min_length=1, max_length=2000)


class CommentResponse(BaseModel):
    id: int
    post_id: int
    user_id: int
    author_name: str
    body: str
    created_at: datetime


class CommentsListResponse(BaseModel):
    comments: List[CommentResponse]


class CommentItemResponse(BaseModel):
    comment: CommentResponse


class GroupCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: str = Field(default="", max_length=1000)
    ai_allowed: bool = False


class GroupResponse(BaseModel):
    id: int
    owner_id: int
    name: str
    description: str
    ai_allowed: bool
    member_count: int
    joined: bool
    created_at: datetime


class GroupsListResponse(BaseModel):
    groups: List[GroupResponse]


class GroupPostCreate(BaseModel):
    body: str = Field(..., min_length=1, max_length=5000)


class VideoResponse(BaseModel):
    id: int
    user_id: int
    author_name: str
    title: str
    filename: str
    url: str
    mime_type: str
    size_bytes: int
    reactions: ReactionSummaryResponse
    created_at: datetime


class VideosListResponse(BaseModel):
    videos: List[VideoResponse]


class VideoCreateResponse(BaseModel):
    id: int
    title: str
    url: str
    video: VideoResponse
