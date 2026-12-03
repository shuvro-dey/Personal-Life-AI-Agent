import json
from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import asc, desc, func
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database import get_db
from app.models.audit import AuditLog
from app.models.storage import StorageFile, StorageFolder, StorageShare
from app.models.user import User
from app.schemas.storage import (
    StorageAIContextResponse,
    StorageBrowseResponse,
    StorageFileDetailResponse,
    StorageFileResponse,
    StorageFileUpdate,
    StorageFolderCreate,
    StorageFolderResponse,
    StorageFolderUpdate,
    StorageShareCreate,
    StorageShareResponse,
    StorageUsageResponse,
)
from app.services.storage_service import (
    build_breadcrumbs,
    calculate_user_usage,
    collect_descendant_folder_ids,
    delete_physical_file,
    extract_ai_ready_text,
    get_accessible_file,
    get_owned_file,
    get_owned_folder,
    resolve_safe_file_path,
    sanitize_filename,
    save_uploaded_file_bytes,
    serialize_file,
    serialize_folder,
    utc_now,
    validate_upload_metadata,
)

router = APIRouter(prefix="/storage", tags=["Personal Cloud Storage"])

VALID_SECTIONS = {"my_drive", "shared", "recent", "starred", "trash", "all"}


def _record_audit(db: Session, user_id: int, action: str, details: dict) -> None:
    audit = AuditLog(
        user_id=user_id,
        action=action,
        details_json=json.dumps(details),
        status="success",
    )
    db.add(audit)
    db.commit()


def _apply_file_filters_and_sort(query, search: Optional[str], category: Optional[str], sort_by: str, sort_order: str):
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        query = query.filter(StorageFile.original_name.ilike(pattern))

    if category and category != "all":
        query = query.filter(StorageFile.file_category == category)

    order_fn = asc if sort_order == "asc" else desc
    if sort_by == "name":
        return query.order_by(order_fn(func.lower(StorageFile.original_name)))
    if sort_by == "size":
        return query.order_by(order_fn(StorageFile.size_bytes), desc(StorageFile.created_at))
    return query.order_by(order_fn(StorageFile.created_at))


@router.get("/usage", response_model=StorageUsageResponse)
def get_storage_usage(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return dynamic storage capacity, used space, and item counts for the current user."""
    return calculate_user_usage(db, current_user.id)


@router.get("/items", response_model=StorageBrowseResponse)
def browse_storage_items(
    section: str = Query("my_drive"),
    folder_id: Optional[int] = Query(None),
    search: Optional[str] = Query(None),
    category: Optional[str] = Query("all"),
    sort_by: str = Query("date"),
    sort_order: str = Query("desc"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Browse files and folders across Storage sections with search, filter, and sorting."""
    if section not in VALID_SECTIONS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid storage section")

    usage = calculate_user_usage(db, current_user.id)
    current_folder_obj: Optional[StorageFolder] = None
    breadcrumbs = []
    folders_out: List[StorageFolderResponse] = []
    files_out: List[StorageFileResponse] = []

    if section == "my_drive":
        if folder_id is not None:
            current_folder_obj = get_owned_folder(db, current_user.id, folder_id, allow_trashed=False)
        breadcrumbs = build_breadcrumbs(db, current_user.id, current_folder_obj)

        folder_query = db.query(StorageFolder).filter(
            StorageFolder.user_id == current_user.id,
            StorageFolder.is_trashed == False,
            StorageFolder.parent_id == (current_folder_obj.id if current_folder_obj else None),
        )
        if search and search.strip():
            folder_query = folder_query.filter(StorageFolder.name.ilike(f"%{search.strip()}%"))
        folder_order = asc if sort_order == "asc" else desc
        if sort_by == "name":
            folder_query = folder_query.order_by(folder_order(func.lower(StorageFolder.name)))
        else:
            folder_query = folder_query.order_by(folder_order(StorageFolder.created_at))
        folders_out = [serialize_folder(db, f) for f in folder_query.all()]

        file_query = db.query(StorageFile).filter(
            StorageFile.user_id == current_user.id,
            StorageFile.is_trashed == False,
            StorageFile.folder_id == (current_folder_obj.id if current_folder_obj else None),
        )
        file_query = _apply_file_filters_and_sort(file_query, search, category, sort_by, sort_order)
        files_out = [serialize_file(f) for f in file_query.all()]

    elif section == "shared":
        share_rows = (
            db.query(StorageShare, StorageFile)
            .join(StorageFile, StorageShare.file_id == StorageFile.id)
            .filter(
                StorageShare.shared_with_user_id == current_user.id,
                StorageFile.is_trashed == False,
            )
        )
        if search and search.strip():
            share_rows = share_rows.filter(StorageFile.original_name.ilike(f"%{search.strip()}%"))
        if category and category != "all":
            share_rows = share_rows.filter(StorageFile.file_category == category)

        order_fn = asc if sort_order == "asc" else desc
        if sort_by == "name":
            share_rows = share_rows.order_by(order_fn(func.lower(StorageFile.original_name)))
        elif sort_by == "size":
            share_rows = share_rows.order_by(order_fn(StorageFile.size_bytes))
        else:
            share_rows = share_rows.order_by(order_fn(StorageShare.created_at))

        files_out = [serialize_file(file_rec, share=share_rec) for share_rec, file_rec in share_rows.all()]

    elif section == "recent":
        file_query = db.query(StorageFile).filter(
            StorageFile.user_id == current_user.id,
            StorageFile.is_trashed == False,
        )
        if search and search.strip():
            file_query = file_query.filter(StorageFile.original_name.ilike(f"%{search.strip()}%"))
        if category and category != "all":
            file_query = file_query.filter(StorageFile.file_category == category)

        if sort_by == "name" or sort_by == "size":
            file_query = _apply_file_filters_and_sort(file_query, None, None, sort_by, sort_order)
        else:
            recency_col = func.coalesce(StorageFile.last_accessed_at, StorageFile.updated_at, StorageFile.created_at)
            file_query = file_query.order_by(asc(recency_col) if sort_order == "asc" else desc(recency_col))

        files_out = [serialize_file(f) for f in file_query.limit(50).all()]

    elif section == "starred":
        file_query = db.query(StorageFile).filter(
            StorageFile.user_id == current_user.id,
            StorageFile.is_trashed == False,
            StorageFile.is_starred == True,
        )
        file_query = _apply_file_filters_and_sort(file_query, search, category, sort_by, sort_order)
        files_out = [serialize_file(f) for f in file_query.all()]

    elif section == "trash":
        # Show trashed folders whose parent is either root or not trashed
        trashed_folders = (
            db.query(StorageFolder)
            .filter(StorageFolder.user_id == current_user.id, StorageFolder.is_trashed == True)
            .order_by(desc(StorageFolder.trashed_at))
            .all()
        )
        trashed_folder_ids = {f.id for f in trashed_folders}
        visible_trashed_folders = [
            f for f in trashed_folders
            if f.parent_id is None or f.parent_id not in trashed_folder_ids
        ]
        if search and search.strip():
            needle = search.strip().lower()
            visible_trashed_folders = [f for f in visible_trashed_folders if needle in f.name.lower()]
        folders_out = [serialize_folder(db, f) for f in visible_trashed_folders]

        file_query = db.query(StorageFile).filter(
            StorageFile.user_id == current_user.id,
            StorageFile.is_trashed == True,
        )
        file_query = _apply_file_filters_and_sort(file_query, search, category, sort_by, sort_order)
        visible_trashed_files = [
            f for f in file_query.all()
            if f.folder_id is None or f.folder_id not in trashed_folder_ids
        ]
        files_out = [serialize_file(f) for f in visible_trashed_files]

    elif section == "all":
        file_query = db.query(StorageFile).filter(
            StorageFile.user_id == current_user.id,
            StorageFile.is_trashed == False,
        )
        file_query = _apply_file_filters_and_sort(file_query, search, category, sort_by, sort_order)
        files_out = [serialize_file(f) for f in file_query.all()]

    return StorageBrowseResponse(
        section=section,
        current_folder=serialize_folder(db, current_folder_obj) if current_folder_obj else None,
        breadcrumbs=breadcrumbs,
        folders=folders_out,
        files=files_out,
        usage=usage,
    )


@router.get("/folders", response_model=List[StorageFolderResponse])
def list_all_folders(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return all active folders belonging to the current user (for move-to-folder selection)."""
    folders = (
        db.query(StorageFolder)
        .filter(StorageFolder.user_id == current_user.id, StorageFolder.is_trashed == False)
        .order_by(asc(func.lower(StorageFolder.name)))
        .all()
    )
    return [serialize_folder(db, f) for f in folders]


@router.post("/folders", response_model=StorageFolderResponse, status_code=status.HTTP_201_CREATED)
def create_folder(
    payload: StorageFolderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new folder in My Drive or inside an existing parent folder."""
    clean_name = sanitize_filename(payload.name)
    parent_id = payload.parent_id
    if parent_id is not None:
        get_owned_folder(db, current_user.id, parent_id, allow_trashed=False)

    duplicate = (
        db.query(StorageFolder)
        .filter(
            StorageFolder.user_id == current_user.id,
            StorageFolder.parent_id == parent_id,
            StorageFolder.is_trashed == False,
            func.lower(StorageFolder.name) == clean_name.lower(),
        )
        .first()
    )
    if duplicate:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"A folder named '{clean_name}' already exists here.",
        )

    folder = StorageFolder(
        user_id=current_user.id,
        parent_id=parent_id,
        name=clean_name,
    )
    db.add(folder)
    db.commit()
    db.refresh(folder)

    _record_audit(db, current_user.id, "storage_folder_created", {"folder_id": folder.id, "name": folder.name})
    return serialize_folder(db, folder)


@router.patch("/folders/{folder_id}", response_model=StorageFolderResponse)
def update_folder(
    folder_id: int,
    payload: StorageFolderUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Rename or move an existing active folder."""
    folder = get_owned_folder(db, current_user.id, folder_id, allow_trashed=False)

    if payload.name is not None:
        clean_name = sanitize_filename(payload.name)
        duplicate = (
            db.query(StorageFolder)
            .filter(
                StorageFolder.user_id == current_user.id,
                StorageFolder.parent_id == folder.parent_id,
                StorageFolder.is_trashed == False,
                StorageFolder.id != folder.id,
                func.lower(StorageFolder.name) == clean_name.lower(),
            )
            .first()
        )
        if duplicate:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"A folder named '{clean_name}' already exists here.",
            )
        folder.name = clean_name

    if payload.move_to_root:
        folder.parent_id = None
    elif payload.parent_id is not None:
        if payload.parent_id == folder.id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot move a folder into itself.")
        target_parent = get_owned_folder(db, current_user.id, payload.parent_id, allow_trashed=False)
        descendants = set(collect_descendant_folder_ids(db, current_user.id, folder.id))
        if target_parent.id in descendants:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot move a folder into its subfolder.")
        folder.parent_id = target_parent.id

    db.commit()
    db.refresh(folder)
    return serialize_folder(db, folder)


@router.post("/folders/{folder_id}/trash", response_model=StorageFolderResponse)
def trash_folder(
    folder_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Soft-delete a folder and its nested subfolders/files into Trash."""
    folder = get_owned_folder(db, current_user.id, folder_id, allow_trashed=False)
    now = utc_now()
    folder_ids = collect_descendant_folder_ids(db, current_user.id, folder.id)

    db.query(StorageFolder).filter(
        StorageFolder.user_id == current_user.id,
        StorageFolder.id.in_(folder_ids),
        StorageFolder.is_trashed == False,
    ).update({"is_trashed": True, "trashed_at": now}, synchronize_session=False)

    db.query(StorageFile).filter(
        StorageFile.user_id == current_user.id,
        StorageFile.folder_id.in_(folder_ids),
        StorageFile.is_trashed == False,
    ).update({"is_trashed": True, "trashed_at": now}, synchronize_session=False)

    db.commit()
    db.refresh(folder)
    _record_audit(db, current_user.id, "storage_folder_trashed", {"folder_id": folder.id, "name": folder.name})
    return serialize_folder(db, folder)


@router.post("/folders/{folder_id}/restore", response_model=StorageFolderResponse)
def restore_folder(
    folder_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Restore a folder and its contents from Trash."""
    folder = get_owned_folder(db, current_user.id, folder_id, allow_trashed=True)
    if not folder.is_trashed:
        return serialize_folder(db, folder)

    if folder.parent_id is not None:
        parent = (
            db.query(StorageFolder)
            .filter(
                StorageFolder.id == folder.parent_id,
                StorageFolder.user_id == current_user.id,
                StorageFolder.is_trashed == False,
            )
            .first()
        )
        if not parent:
            folder.parent_id = None

    folder_ids = collect_descendant_folder_ids(db, current_user.id, folder.id)
    db.query(StorageFolder).filter(
        StorageFolder.user_id == current_user.id,
        StorageFolder.id.in_(folder_ids),
    ).update({"is_trashed": False, "trashed_at": None}, synchronize_session=False)

    db.query(StorageFile).filter(
        StorageFile.user_id == current_user.id,
        StorageFile.folder_id.in_(folder_ids),
    ).update({"is_trashed": False, "trashed_at": None}, synchronize_session=False)

    db.commit()
    db.refresh(folder)
    return serialize_folder(db, folder)


@router.delete("/folders/{folder_id}")
def delete_folder_permanently(
    folder_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Permanently delete a folder, all nested subfolders, and all contained files."""
    folder = get_owned_folder(db, current_user.id, folder_id, allow_trashed=True)
    folder_ids = collect_descendant_folder_ids(db, current_user.id, folder.id)

    files_to_remove = (
        db.query(StorageFile)
        .filter(StorageFile.user_id == current_user.id, StorageFile.folder_id.in_(folder_ids))
        .all()
    )
    for f in files_to_remove:
        delete_physical_file(f)
        db.delete(f)

    db.flush()
    db.delete(folder)
    db.commit()
    return {"message": "Folder permanently deleted", "id": folder_id}


@router.post("/files/upload", response_model=List[StorageFileResponse], status_code=status.HTTP_201_CREATED)
async def upload_files(
    files: List[UploadFile] = File(...),
    folder_id: Optional[int] = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Upload one or more files into My Drive or a specific folder."""
    if not files:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No files provided for upload.")

    if folder_id is not None:
        get_owned_folder(db, current_user.id, folder_id, allow_trashed=False)

    usage = calculate_user_usage(db, current_user.id)
    running_used = usage.used_bytes
    uploaded_records: List[StorageFile] = []

    for upload in files:
        if not upload.filename:
            continue
        content_bytes = await upload.read()
        size_bytes = len(content_bytes)
        clean_name, ext, category, mime = validate_upload_metadata(upload.filename, upload.content_type, size_bytes)

        if running_used + size_bytes > usage.quota_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="Storage quota exceeded. Please delete unused files before uploading more.",
            )

        stored_filename, rel_key, sha256_hash = save_uploaded_file_bytes(current_user.id, ext, content_bytes)
        extracted_text = extract_ai_ready_text(content_bytes, clean_name, ext)

        record = StorageFile(
            user_id=current_user.id,
            folder_id=folder_id,
            original_name=clean_name,
            stored_filename=stored_filename,
            relative_storage_key=rel_key,
            mime_type=mime,
            file_extension=ext,
            file_category=category,
            size_bytes=size_bytes,
            sha256_hash=sha256_hash,
            extracted_text=extracted_text,
        )
        db.add(record)
        running_used += size_bytes
        uploaded_records.append(record)

    if not uploaded_records:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No valid files uploaded.")

    db.commit()
    for rec in uploaded_records:
        db.refresh(rec)

    _record_audit(
        db,
        current_user.id,
        "storage_file_uploaded",
        {"count": len(uploaded_records), "names": [r.original_name for r in uploaded_records[:5]]},
    )
    return [serialize_file(r) for r in uploaded_records]


@router.get("/files/{file_id}", response_model=StorageFileDetailResponse)
def get_file_details(
    file_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve metadata and sharing details for an accessible file."""
    file_record, share = get_accessible_file(db, current_user, file_id)
    return serialize_file(file_record, share=share, include_details=True)


@router.get("/files/{file_id}/content")
def download_or_preview_file(
    file_id: int,
    download: bool = Query(False),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Stream file bytes securely to the owner or an authorized share recipient."""
    file_record, share = get_accessible_file(db, current_user, file_id)
    if share and download and share.permission == "view":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This shared file is view-only and cannot be downloaded.",
        )

    file_path = resolve_safe_file_path(file_record)
    if not file_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored file data is missing.")

    if file_record.user_id == current_user.id:
        file_record.last_accessed_at = utc_now()
        db.commit()

    disposition = "attachment" if download else "inline"
    # Prevent inline script execution for SVG uploads when opened in browser
    if not download and file_record.file_extension == ".svg":
        disposition = "attachment"

    headers = {
        "Content-Disposition": f'{disposition}; filename="{file_record.original_name}"',
        "X-Content-Type-Options": "nosniff",
    }
    return FileResponse(
        path=str(file_path),
        media_type=file_record.mime_type or "application/octet-stream",
        headers=headers,
    )


@router.patch("/files/{file_id}", response_model=StorageFileResponse)
def update_file(
    file_id: int,
    payload: StorageFileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Rename, move between folders, or toggle starred state for a user's file."""
    file_record = get_owned_file(db, current_user.id, file_id, allow_trashed=False)

    if payload.original_name is not None:
        clean_name = sanitize_filename(payload.original_name)
        file_record.original_name = clean_name

    if payload.move_to_root:
        file_record.folder_id = None
    elif payload.folder_id is not None:
        get_owned_folder(db, current_user.id, payload.folder_id, allow_trashed=False)
        file_record.folder_id = payload.folder_id

    if payload.is_starred is not None:
        file_record.is_starred = payload.is_starred

    db.commit()
    db.refresh(file_record)
    return serialize_file(file_record)


@router.post("/files/{file_id}/trash", response_model=StorageFileResponse)
def trash_file(
    file_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Move a file to Trash (soft delete)."""
    file_record = get_owned_file(db, current_user.id, file_id, allow_trashed=False)
    file_record.is_trashed = True
    file_record.trashed_at = utc_now()
    db.commit()
    db.refresh(file_record)
    _record_audit(db, current_user.id, "storage_file_trashed", {"file_id": file_record.id, "name": file_record.original_name})
    return serialize_file(file_record)


@router.post("/files/{file_id}/restore", response_model=StorageFileResponse)
def restore_file(
    file_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Restore a file from Trash back to My Drive (or root if its folder is no longer active)."""
    file_record = get_owned_file(db, current_user.id, file_id, allow_trashed=True)
    if file_record.folder_id is not None:
        folder = (
            db.query(StorageFolder)
            .filter(
                StorageFolder.id == file_record.folder_id,
                StorageFolder.user_id == current_user.id,
                StorageFolder.is_trashed == False,
            )
            .first()
        )
        if not folder:
            file_record.folder_id = None

    file_record.is_trashed = False
    file_record.trashed_at = None
    db.commit()
    db.refresh(file_record)
    return serialize_file(file_record)


@router.delete("/files/{file_id}")
def delete_file_permanently(
    file_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Permanently delete a file from disk and database."""
    file_record = get_owned_file(db, current_user.id, file_id, allow_trashed=True)
    file_name = file_record.original_name
    delete_physical_file(file_record)
    db.delete(file_record)
    db.commit()
    _record_audit(db, current_user.id, "storage_file_deleted", {"file_id": file_id, "name": file_name})
    return {"message": "File permanently deleted", "id": file_id}


@router.delete("/trash")
def empty_trash(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Permanently delete all trashed files and folders for the current user."""
    trashed_files = (
        db.query(StorageFile)
        .filter(StorageFile.user_id == current_user.id, StorageFile.is_trashed == True)
        .all()
    )
    for f in trashed_files:
        delete_physical_file(f)
        db.delete(f)

    trashed_folders = (
        db.query(StorageFolder)
        .filter(StorageFolder.user_id == current_user.id, StorageFolder.is_trashed == True)
        .all()
    )
    for folder in trashed_folders:
        db.delete(folder)

    db.commit()
    return {"message": "Trash emptied", "deleted_files": len(trashed_files), "deleted_folders": len(trashed_folders)}


@router.post("/files/{file_id}/share", response_model=StorageShareResponse, status_code=status.HTTP_201_CREATED)
def share_file(
    file_id: int,
    payload: StorageShareCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Share an active file with another registered user by email."""
    file_record = get_owned_file(db, current_user.id, file_id, allow_trashed=False)
    target_email = payload.email.strip().lower()

    recipient = db.query(User).filter(func.lower(User.email) == target_email).first()
    if not recipient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No registered user found with that email address.",
        )

    if recipient.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You already own this file.",
        )

    existing = (
        db.query(StorageShare)
        .filter(StorageShare.file_id == file_record.id, StorageShare.shared_with_user_id == recipient.id)
        .first()
    )
    if existing:
        existing.permission = payload.permission
        db.commit()
        db.refresh(existing)
        share_rec = existing
    else:
        share_rec = StorageShare(
            file_id=file_record.id,
            owner_id=current_user.id,
            shared_with_user_id=recipient.id,
            permission=payload.permission,
        )
        db.add(share_rec)
        db.commit()
        db.refresh(share_rec)

    return StorageShareResponse(
        id=share_rec.id,
        file_id=share_rec.file_id,
        owner_id=share_rec.owner_id,
        shared_with_user_id=share_rec.shared_with_user_id,
        shared_with_name=recipient.name,
        shared_with_email=recipient.email,
        permission=share_rec.permission,
        created_at=share_rec.created_at,
    )


@router.delete("/files/{file_id}/share/{share_id}")
def revoke_file_share(
    file_id: int,
    share_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Revoke a user's access to a shared file."""
    file_record = get_owned_file(db, current_user.id, file_id, allow_trashed=True)
    share_rec = (
        db.query(StorageShare)
        .filter(
            StorageShare.id == share_id,
            StorageShare.file_id == file_record.id,
            StorageShare.owner_id == current_user.id,
        )
        .first()
    )
    if not share_rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Share entry not found")

    db.delete(share_rec)
    db.commit()
    return {"message": "Share access revoked", "id": share_id}


@router.get("/files/{file_id}/ai-context", response_model=StorageAIContextResponse)
def get_file_ai_context(
    file_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Future AI-integration hook returning extracted document text and summary metadata."""
    file_record, _ = get_accessible_file(db, current_user, file_id)
    return StorageAIContextResponse(
        file_id=file_record.id,
        original_name=file_record.original_name,
        file_category=file_record.file_category,
        mime_type=file_record.mime_type,
        has_extracted_text=bool(file_record.extracted_text),
        extracted_text=file_record.extracted_text,
        ai_summary=file_record.ai_summary,
    )
