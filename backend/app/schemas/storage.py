from datetime import datetime
from typing import List, Optional, Literal
from pydantic import BaseModel, Field, ConfigDict


class StorageUsageResponse(BaseModel):
    quota_bytes: int
    used_bytes: int
    active_used_bytes: int
    trash_used_bytes: int
    available_bytes: int
    used_percentage: float
    total_files: int
    total_folders: int
    trashed_items: int


class BreadcrumbItem(BaseModel):
    id: Optional[int] = None
    name: str


class StorageFolderCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    parent_id: Optional[int] = None


class StorageFolderUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    parent_id: Optional[int] = None
    move_to_root: bool = False


class StorageFolderResponse(BaseModel):
    id: int
    user_id: int
    parent_id: Optional[int] = None
    name: str
    is_trashed: bool
    trashed_at: Optional[datetime] = None
    item_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StorageShareCreate(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    permission: Literal["view", "download"] = "download"


class StorageShareResponse(BaseModel):
    id: int
    file_id: int
    owner_id: int
    shared_with_user_id: int
    shared_with_name: str
    shared_with_email: str
    permission: str
    created_at: datetime


class StorageFileResponse(BaseModel):
    id: int
    user_id: int
    folder_id: Optional[int] = None
    folder_name: Optional[str] = None
    original_name: str
    mime_type: str
    file_extension: str
    file_category: str
    size_bytes: int
    is_starred: bool
    is_trashed: bool
    trashed_at: Optional[datetime] = None
    last_accessed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    has_extracted_text: bool = False
    has_ai_summary: bool = False
    is_shared_with_me: bool = False
    shared_permission: Optional[str] = None
    owner_name: Optional[str] = None
    owner_email: Optional[str] = None
    share_count: int = 0


class StorageFileDetailResponse(StorageFileResponse):
    sha256_hash: Optional[str] = None
    ai_summary: Optional[str] = None
    extracted_text_preview: Optional[str] = None
    shares: List[StorageShareResponse] = []


class StorageFileUpdate(BaseModel):
    original_name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    folder_id: Optional[int] = None
    move_to_root: bool = False
    is_starred: Optional[bool] = None


class StorageBrowseResponse(BaseModel):
    section: str
    current_folder: Optional[StorageFolderResponse] = None
    breadcrumbs: List[BreadcrumbItem] = []
    folders: List[StorageFolderResponse] = []
    files: List[StorageFileResponse] = []
    usage: StorageUsageResponse


class StorageAIContextResponse(BaseModel):
    file_id: int
    original_name: str
    file_category: str
    mime_type: str
    has_extracted_text: bool
    extracted_text: Optional[str] = None
    ai_summary: Optional[str] = None
