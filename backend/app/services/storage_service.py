import hashlib
import mimetypes
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.storage import StorageFile, StorageFolder, StorageShare
from app.models.user import User
from app.schemas.storage import (
    BreadcrumbItem,
    StorageFileDetailResponse,
    StorageFileResponse,
    StorageFolderResponse,
    StorageShareResponse,
    StorageUsageResponse,
)
from app.services.document_service import extract_text_from_file

settings = get_settings()

EXTENSION_CATEGORY_MAP: Dict[str, str] = {
    # Documents
    ".pdf": "document",
    ".doc": "document",
    ".docx": "document",
    ".txt": "document",
    ".md": "document",
    ".csv": "document",
    ".json": "document",
    ".rtf": "document",
    ".odt": "document",
    ".xls": "document",
    ".xlsx": "document",
    ".ppt": "document",
    ".pptx": "document",
    # Images
    ".jpg": "image",
    ".jpeg": "image",
    ".png": "image",
    ".gif": "image",
    ".webp": "image",
    ".svg": "image",
    ".bmp": "image",
    # Audio
    ".mp3": "audio",
    ".wav": "audio",
    ".ogg": "audio",
    ".m4a": "audio",
    ".aac": "audio",
    ".flac": "audio",
    # Video
    ".mp4": "video",
    ".webm": "video",
    ".mov": "video",
    ".mkv": "video",
    ".avi": "video",
    # Archives
    ".zip": "archive",
    ".rar": "archive",
    ".7z": "archive",
    ".tar": "archive",
    ".gz": "archive",
}

TEXT_EXTRACTABLE_EXTENSIONS = {".pdf", ".txt", ".md", ".csv", ".json"}
MAX_EXTRACTED_TEXT_CHARS = 100000
MAX_AI_EXTRACT_BYTES = 10 * 1024 * 1024


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def get_storage_root() -> Path:
    """Resolve the base upload root directory safely."""
    root = Path(settings.STORAGE_UPLOAD_DIR).resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


def get_user_storage_dir(user_id: int) -> Path:
    """Resolve and ensure a dedicated directory for a specific user."""
    root = get_storage_root()
    user_dir = (root / str(user_id)).resolve()
    if not user_dir.is_relative_to(root):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid storage path")
    user_dir.mkdir(parents=True, exist_ok=True)
    return user_dir


def resolve_safe_file_path(file_record: StorageFile) -> Path:
    """Resolve the physical file path on disk while preventing path traversal."""
    root = get_storage_root()
    user_dir = get_user_storage_dir(file_record.user_id)
    candidate = (root / file_record.relative_storage_key).resolve()
    if not candidate.is_relative_to(user_dir):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid file storage path")
    return candidate


def sanitize_filename(raw_name: str) -> str:
    """Strip directory parts and unsafe characters from user-supplied filenames."""
    clean = Path(raw_name or "").name.replace("\x00", "").strip()
    if not clean or clean in {".", ".."}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid file name")
    return clean[:255]


def validate_upload_metadata(filename: str, content_type: Optional[str], size_bytes: int) -> Tuple[str, str, str, str]:
    """Validate extension, size, and derive safe filename, extension, category, and MIME type."""
    clean_name = sanitize_filename(filename)
    ext = Path(clean_name).suffix.lower()

    if ext not in EXTENSION_CATEGORY_MAP:
        supported = ", ".join(sorted(EXTENSION_CATEGORY_MAP.keys()))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext or 'unknown'}'. Supported formats: {supported}",
        )

    if size_bytes > settings.STORAGE_MAX_FILE_BYTES:
        max_mb = round(settings.STORAGE_MAX_FILE_BYTES / (1024 * 1024))
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the {max_mb} MB per-file upload limit.",
        )

    guessed_mime, _ = mimetypes.guess_type(clean_name)
    mime = (content_type or "").split(";")[0].strip().lower()
    if not mime or mime == "application/octet-stream":
        mime = guessed_mime or "application/octet-stream"

    return clean_name, ext, EXTENSION_CATEGORY_MAP[ext], mime


def calculate_user_usage(db: Session, user_id: int) -> StorageUsageResponse:
    """Dynamically calculate storage capacity, active usage, trash usage, and counts."""
    active_used = (
        db.query(func.coalesce(func.sum(StorageFile.size_bytes), 0))
        .filter(StorageFile.user_id == user_id, StorageFile.is_trashed == False)
        .scalar()
        or 0
    )
    trash_used = (
        db.query(func.coalesce(func.sum(StorageFile.size_bytes), 0))
        .filter(StorageFile.user_id == user_id, StorageFile.is_trashed == True)
        .scalar()
        or 0
    )
    used_bytes = int(active_used) + int(trash_used)
    quota_bytes = int(settings.STORAGE_QUOTA_BYTES)
    available_bytes = max(0, quota_bytes - used_bytes)
    used_percentage = round((used_bytes / quota_bytes) * 100, 2) if quota_bytes > 0 else 0.0

    total_files = (
        db.query(func.count(StorageFile.id))
        .filter(StorageFile.user_id == user_id, StorageFile.is_trashed == False)
        .scalar()
        or 0
    )
    total_folders = (
        db.query(func.count(StorageFolder.id))
        .filter(StorageFolder.user_id == user_id, StorageFolder.is_trashed == False)
        .scalar()
        or 0
    )
    trashed_files = (
        db.query(func.count(StorageFile.id))
        .filter(StorageFile.user_id == user_id, StorageFile.is_trashed == True)
        .scalar()
        or 0
    )
    trashed_folders = (
        db.query(func.count(StorageFolder.id))
        .filter(StorageFolder.user_id == user_id, StorageFolder.is_trashed == True)
        .scalar()
        or 0
    )

    return StorageUsageResponse(
        quota_bytes=quota_bytes,
        used_bytes=used_bytes,
        active_used_bytes=int(active_used),
        trash_used_bytes=int(trash_used),
        available_bytes=available_bytes,
        used_percentage=used_percentage,
        total_files=int(total_files),
        total_folders=int(total_folders),
        trashed_items=int(trashed_files) + int(trashed_folders),
    )


def extract_ai_ready_text(content_bytes: bytes, clean_name: str, ext: str) -> Optional[str]:
    """Extract searchable/summarizable text for supported document formats without failing uploads."""
    if ext not in TEXT_EXTRACTABLE_EXTENSIONS or len(content_bytes) > MAX_AI_EXTRACT_BYTES:
        return None
    try:
        if ext == ".pdf":
            text, _ = extract_text_from_file(content_bytes, clean_name)
        else:
            text = content_bytes.decode("utf-8", errors="replace")
        cleaned = text.strip()
        return cleaned[:MAX_EXTRACTED_TEXT_CHARS] if cleaned else None
    except Exception:
        return None


def save_uploaded_file_bytes(user_id: int, ext: str, content_bytes: bytes) -> Tuple[str, str, str]:
    """Persist bytes under a UUID filename inside the user's storage directory."""
    user_dir = get_user_storage_dir(user_id)
    stored_filename = f"{uuid.uuid4().hex}{ext}"
    file_path = (user_dir / stored_filename).resolve()
    if not file_path.is_relative_to(user_dir):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid upload path")

    file_path.write_bytes(content_bytes)
    rel_key = f"{user_id}/{stored_filename}"
    sha256_hash = hashlib.sha256(content_bytes).hexdigest()
    return stored_filename, rel_key, sha256_hash


def delete_physical_file(file_record: StorageFile) -> None:
    """Safely remove the physical file from disk if it exists."""
    try:
        path = resolve_safe_file_path(file_record)
        if path.exists() and path.is_file():
            path.unlink()
    except HTTPException:
        pass


def get_owned_folder(db: Session, user_id: int, folder_id: int, allow_trashed: bool = False) -> StorageFolder:
    """Fetch a folder owned by user_id or raise 404."""
    query = db.query(StorageFolder).filter(
        StorageFolder.id == folder_id,
        StorageFolder.user_id == user_id,
    )
    if not allow_trashed:
        query = query.filter(StorageFolder.is_trashed == False)
    folder = query.first()
    if not folder:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Folder not found")
    return folder


def get_owned_file(db: Session, user_id: int, file_id: int, allow_trashed: bool = True) -> StorageFile:
    """Fetch a file owned by user_id or raise 404."""
    query = db.query(StorageFile).filter(
        StorageFile.id == file_id,
        StorageFile.user_id == user_id,
    )
    if not allow_trashed:
        query = query.filter(StorageFile.is_trashed == False)
    file_record = query.first()
    if not file_record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
    return file_record


def get_accessible_file(db: Session, current_user: User, file_id: int) -> Tuple[StorageFile, Optional[StorageShare]]:
    """Fetch a file if current_user is the owner OR has a valid share grant."""
    file_record = db.query(StorageFile).filter(StorageFile.id == file_id).first()
    if not file_record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")

    if file_record.user_id == current_user.id:
        return file_record, None

    if file_record.is_trashed:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")

    share = (
        db.query(StorageShare)
        .filter(
            StorageShare.file_id == file_id,
            StorageShare.shared_with_user_id == current_user.id,
        )
        .first()
    )
    if not share:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")

    return file_record, share


def collect_descendant_folder_ids(db: Session, user_id: int, root_folder_id: int) -> List[int]:
    """Collect root_folder_id and all nested subfolder IDs owned by user_id."""
    all_folders = (
        db.query(StorageFolder.id, StorageFolder.parent_id)
        .filter(StorageFolder.user_id == user_id)
        .all()
    )
    children_map: Dict[Optional[int], List[int]] = {}
    for fid, pid in all_folders:
        children_map.setdefault(pid, []).append(fid)

    collected: List[int] = []
    stack = [root_folder_id]
    while stack:
        current = stack.pop()
        collected.append(current)
        stack.extend(children_map.get(current, []))
    return collected


def build_breadcrumbs(db: Session, user_id: int, folder: Optional[StorageFolder]) -> List[BreadcrumbItem]:
    """Build ordered breadcrumbs from My Drive root down to the current folder."""
    crumbs: List[BreadcrumbItem] = [BreadcrumbItem(id=None, name="My Drive")]
    if not folder:
        return crumbs

    chain: List[BreadcrumbItem] = []
    current = folder
    visited = set()
    while current and current.id not in visited:
        visited.add(current.id)
        chain.append(BreadcrumbItem(id=current.id, name=current.name))
        if current.parent_id is None:
            break
        current = (
            db.query(StorageFolder)
            .filter(StorageFolder.id == current.parent_id, StorageFolder.user_id == user_id)
            .first()
        )

    chain.reverse()
    crumbs.extend(chain)
    return crumbs


def serialize_folder(db: Session, folder: StorageFolder) -> StorageFolderResponse:
    """Serialize a StorageFolder with its active item count."""
    subfolder_count = (
        db.query(func.count(StorageFolder.id))
        .filter(StorageFolder.parent_id == folder.id, StorageFolder.is_trashed == folder.is_trashed)
        .scalar()
        or 0
    )
    file_count = (
        db.query(func.count(StorageFile.id))
        .filter(StorageFile.folder_id == folder.id, StorageFile.is_trashed == folder.is_trashed)
        .scalar()
        or 0
    )
    return StorageFolderResponse(
        id=folder.id,
        user_id=folder.user_id,
        parent_id=folder.parent_id,
        name=folder.name,
        is_trashed=folder.is_trashed,
        trashed_at=folder.trashed_at,
        item_count=int(subfolder_count) + int(file_count),
        created_at=folder.created_at,
        updated_at=folder.updated_at,
    )


def serialize_file(
    file_record: StorageFile,
    share: Optional[StorageShare] = None,
    include_details: bool = False,
) -> StorageFileResponse:
    """Serialize a StorageFile safely without ever exposing disk paths."""
    is_shared = share is not None
    owner = file_record.user if is_shared else None

    base_kwargs = dict(
        id=file_record.id,
        user_id=file_record.user_id,
        folder_id=None if is_shared else file_record.folder_id,
        folder_name=file_record.folder.name if (not is_shared and file_record.folder) else None,
        original_name=file_record.original_name,
        mime_type=file_record.mime_type,
        file_extension=file_record.file_extension,
        file_category=file_record.file_category,
        size_bytes=file_record.size_bytes,
        is_starred=False if is_shared else file_record.is_starred,
        is_trashed=file_record.is_trashed,
        trashed_at=file_record.trashed_at,
        last_accessed_at=file_record.last_accessed_at,
        created_at=file_record.created_at,
        updated_at=file_record.updated_at,
        has_extracted_text=bool(file_record.extracted_text),
        has_ai_summary=bool(file_record.ai_summary),
        is_shared_with_me=is_shared,
        shared_permission=share.permission if share else None,
        owner_name=owner.name if owner else None,
        owner_email=owner.email if owner else None,
        share_count=0 if is_shared else len(file_record.shares),
    )

    if not include_details:
        return StorageFileResponse(**base_kwargs)

    shares_list: List[StorageShareResponse] = []
    if not is_shared:
        for s in file_record.shares:
            shares_list.append(
                StorageShareResponse(
                    id=s.id,
                    file_id=s.file_id,
                    owner_id=s.owner_id,
                    shared_with_user_id=s.shared_with_user_id,
                    shared_with_name=s.shared_with_user.name if s.shared_with_user else "User",
                    shared_with_email=s.shared_with_user.email if s.shared_with_user else "",
                    permission=s.permission,
                    created_at=s.created_at,
                )
            )

    text_preview = None
    if file_record.extracted_text:
        text_preview = file_record.extracted_text[:600]

    return StorageFileDetailResponse(
        **base_kwargs,
        sha256_hash=file_record.sha256_hash,
        ai_summary=file_record.ai_summary,
        extracted_text_preview=text_preview,
        shares=shares_list,
    )
