"""Storage — a Google-Drive-like personal drive inside the app (feature
632, beyond the original 630). Users store their important files,
photos, music and anything else; folders, search, preview, friends-only
sharing, trash, and a usage meter.

Files live on the user's OWN machine under uploads/files/ and are served
by the local server — local, free, private, no cloud, no external API.
The real limit is the machine's disk: the 5 GB quota is a soft display
quota only. Saved files are reachable without internet because they are
on this machine.

Security: per-user isolation on EVERY query; filenames are random hex,
never user input; all names are sanitised; path traversal is impossible
(the stored path is rebuilt from the DB basename only); uploaded files
are NEVER executed or rendered as pages — HTML/SVG uploads are served
as downloads, never inline; inline preview is an allowlist (images
except SVG, plain text, audio, video, PDF) and always carries
X-Content-Type-Options: nosniff. Sharing is friends-only (the app's
friends system) and the frontend asks for an explicit confirm first
(preview-before-share).

The Music app stores audio in uploads/music/ — the "All files" view
lists those tracks READ-ONLY (no move/rename/delete from Storage).
"""
import mimetypes
import os
import re
import secrets
import urllib.parse

import db
from modules._common import (
    ok, clean_str, clean_int, clean_enum, page_params, own_row,
    audit_action, row_dicts, parse_multipart,
)

META = {
    "slug": "storage",
    "title_bn": "স্টোরেজ",
    "title_en": "Storage",
    "group_bn": "কাজ ও অভ্যাস",
    "group_en": "Work & Productivity",
    "icon": "▩",
    "features": [632],
}

TABLES = [
    """CREATE TABLE IF NOT EXISTS storage_folders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL,
        parent_id INTEGER REFERENCES storage_folders(id) ON DELETE CASCADE,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS storage_files (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL,
        folder_id INTEGER REFERENCES storage_folders(id) ON DELETE SET NULL,
        mime TEXT NOT NULL DEFAULT 'application/octet-stream',
        size INTEGER NOT NULL DEFAULT 0,
        stored_name TEXT NOT NULL,
        starred INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        deleted_at TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS storage_shares (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        file_id INTEGER NOT NULL REFERENCES storage_files(id) ON DELETE CASCADE,
        owner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        shared_with_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE(file_id, shared_with_user_id)
    )""",
]

MAX_FILE = 100 * 1024 * 1024
QUOTA_BYTES = 5 * 1024 * 1024 * 1024
# Executables are never stored (checked by extension, case-insensitive).
BLOCKED_EXTS = {"exe", "com", "scr", "bat", "cmd", "sh", "ps1", "vbs",
                "msi", "apk", "jar", "dmg"}
# Types that may be previewed inline. HTML and SVG are deliberately NOT
# here: an uploaded page/image-with-script must download, never render.
PREVIEWABLE_MIMES = {
    "image/png", "image/jpeg", "image/gif", "image/webp", "image/bmp",
    "text/plain", "text/csv", "application/pdf",
}
FILES_DIR = os.path.join(os.path.dirname(os.path.abspath(db.__file__)),
                         "uploads", "files")
MUSIC_DIR = os.path.join(os.path.dirname(os.path.abspath(db.__file__)),
                         "uploads", "music")

ROUTES = [
    ("POST", "/api/v2/storage/upload", "upload_file"),
    ("GET", "/api/v2/storage/files", "list_files"),
    ("GET", "/api/v2/storage/files/{id}", "get_file"),
    ("PUT", "/api/v2/storage/files/{id}", "rename_file"),
    ("POST", "/api/v2/storage/files/{id}/move", "move_file"),
    ("POST", "/api/v2/storage/files/{id}/star", "toggle_star"),
    ("POST", "/api/v2/storage/files/{id}/trash", "trash_file"),
    ("POST", "/api/v2/storage/files/{id}/restore", "restore_file"),
    ("DELETE", "/api/v2/storage/files/{id}", "delete_file"),
    ("GET", "/api/v2/storage/files/{id}/download", "download_file"),
    ("GET", "/api/v2/storage/files/{id}/preview", "preview_file"),
    ("POST", "/api/v2/storage/files/{id}/share", "share_file"),
    ("DELETE", "/api/v2/storage/files/{id}/share/{uid}", "unshare_file"),
    ("GET", "/api/v2/storage/folders", "list_folders"),
    ("POST", "/api/v2/storage/folders", "create_folder"),
    ("PUT", "/api/v2/storage/folders/{id}", "rename_folder"),
    ("POST", "/api/v2/storage/folders/{id}/move", "move_folder"),
    ("DELETE", "/api/v2/storage/folders/{id}", "delete_folder"),
    ("GET", "/api/v2/storage/shared", "list_shared"),
    ("GET", "/api/v2/storage/usage", "usage"),
    ("GET", "/api/v2/storage/all-files", "all_files"),
]

_NAME_BAD = re.compile(r"[/\\\x00-\x1f]")


def _clean_name(v, name="name"):
    """A display name for a file/folder: no slashes, no control chars,
    never '.' or '..', max 200 chars. Raises ValueError otherwise."""
    v = clean_str(v, 200, required=True, name=name)
    if _NAME_BAD.search(v) or v in (".", "..") or v.strip(".") == "":
        raise ValueError("%s is not a valid name" % name)
    return v


def _ext_of(filename):
    if "." not in filename:
        return ""
    ext = filename.rsplit(".", 1)[-1].lower()
    ext = re.sub(r"[^a-z0-9]", "", ext)[:10]
    return ext


def _save_bytes(data, ext):
    os.makedirs(FILES_DIR, exist_ok=True)
    stored = secrets.token_hex(16) + ("." + ext if ext else "")
    path = os.path.join(FILES_DIR, stored)
    with open(path, "wb") as f:
        f.write(data)
    return stored


def _disk_path(stored_name):
    """Rebuild the on-disk path from the DB value only — the client can
    never supply a path, so traversal is impossible."""
    base = os.path.basename(stored_name or "")
    if not base or base in (".", "..") or "/" in base or "\\" in base:
        raise LookupError("file missing")
    return os.path.join(FILES_DIR, base)


def _file_view(row, owner_name=None, shared_with=None):
    d = dict(row)
    d["download_url"] = "/api/v2/storage/files/%d/download" % d["id"]
    d["preview_url"] = "/api/v2/storage/files/%d/preview" % d["id"]
    d["kind"] = _kind_of(d.get("mime") or "", d.get("name") or "")
    if owner_name is not None:
        d["owner_name"] = owner_name
    if shared_with is not None:
        d["shared_with"] = shared_with
    return d


def _kind_of(mime, name):
    if mime.startswith("image/"):
        return "image"
    if mime.startswith("audio/"):
        return "audio"
    if mime.startswith("video/"):
        return "video"
    if mime in ("text/plain", "text/csv") or name.lower().endswith((".txt", ".md", ".csv")):
        return "text"
    if mime == "application/pdf":
        return "pdf"
    if name.lower().endswith((".zip", ".rar", ".7z", ".tar", ".gz")):
        return "archive"
    if name.lower().endswith((".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".odt")):
        return "document"
    return "file"


def _get_folder_row(conn, user_id, raw_id):
    try:
        fid = int(raw_id)
    except (TypeError, ValueError):
        raise ValueError("invalid id")
    return own_row(conn, "storage_folders", fid, user_id)


def _check_folder_access(conn, user_id, folder_id):
    """folder_id None = root (always allowed). Otherwise the folder must
    exist and belong to the caller; returns the folder row or None."""
    if folder_id is None:
        return None
    row = conn.execute("SELECT * FROM storage_folders WHERE id=?",
                       (folder_id,)).fetchone()
    if row is None:
        raise LookupError("folder not found")
    if dict(row)["user_id"] != user_id:
        raise PermissionError("not yours")
    return row


def _shared_with(conn, file_id):
    rows = conn.execute(
        "SELECT u.id, u.name FROM storage_shares s JOIN users u"
        " ON u.id=s.shared_with_user_id WHERE s.file_id=? ORDER BY u.name",
        (file_id,)).fetchall()
    return row_dicts(rows)


def _get_file_row(conn, user_id, raw_id, allow_shared=False):
    """The file the caller owns (or, when allow_shared, a file shared
    with them). Returns (row dict, shared_bool). 404 when missing,
    403 when it belongs to someone else and is not shared with them."""
    try:
        fid = int(raw_id)
    except (TypeError, ValueError):
        raise ValueError("invalid id")
    row = conn.execute("SELECT * FROM storage_files WHERE id=?", (fid,)).fetchone()
    if row is None:
        raise LookupError("not found")
    d = dict(row)
    if d["user_id"] == user_id:
        return d, False
    if allow_shared:
        share = conn.execute(
            "SELECT 1 FROM storage_shares WHERE file_id=? AND shared_with_user_id=?",
            (fid, user_id)).fetchone()
        if share is not None:
            return d, True
    raise PermissionError("not yours")


def _serve_file_bytes(h, path, mime, download_name=None):
    """Send a file with HTTP Range support (206/416) so audio/video
    previews can seek. download_name set => Content-Disposition:
    attachment (download); None => inline preview. Always nosniff so a
    mislabelled file is never executed by the browser."""
    with open(path, "rb") as f:
        data = f.read()
    size = len(data)
    extra = {"Accept-Ranges": "bytes",
             "X-Content-Type-Options": "nosniff"}
    if download_name is not None:
        safe = download_name.replace('"', "").replace("\\", "")
        quoted = urllib.parse.quote(safe)
        # (906) The plain filename= must be ASCII — a raw Bengali name
        # here breaks latin-1 header encoding and the download 500s.
        # filename*=UTF-8'' already carries the real name.
        ascii_name = safe.encode("ascii", "ignore").decode("ascii") or "download"
        extra["Content-Disposition"] = (
            "attachment; filename=\"%s\"; filename*=UTF-8''%s" % (ascii_name, quoted))
    else:
        extra["Content-Disposition"] = "inline"
    range_hdr = (h.headers.get("Range") or "").strip()
    if range_hdr.startswith("bytes="):
        spec = range_hdr[len("bytes="):].split("-", 1)
        try:
            if spec[0] == "" and spec[1] != "":
                n = int(spec[1])
                start, end = max(0, size - n), size - 1
            else:
                start = int(spec[0]) if spec[0] else 0
                end = int(spec[1]) if spec[1] else size - 1
            end = min(end, size - 1)
            if size == 0 or start < 0 or start >= size or start > end:
                h.send_response(416)
                h.send_header("Content-Range", "bytes */%d" % size)
                h.send_header("Accept-Ranges", "bytes")
                h.send_header("Content-Length", "0")
                h.send_header("Connection", "close")
                h.end_headers()
                h.close_connection = True
                return "__RAW__", {}
            chunk = data[start:end + 1]
            h._send_bytes(206, chunk, mime, dict(
                extra, **{"Content-Range": "bytes %d-%d/%d" % (start, end, size)}))
            return "__RAW__", {}
        except ValueError:
            pass
    h._send_bytes(200, data, mime, extra)
    return "__RAW__", {}


# ---------------------------------------------------------------- upload
def upload_file(h, user, body, query, params):
    """Multipart: file=<any file>, folder_id optional. Executables are
    rejected by extension; files over 100 MB are rejected."""
    ctype = h.headers.get("Content-Type") or ""
    fields, files = parse_multipart(h._read_body(), ctype)
    if "file" not in files:
        raise ValueError("a file is required (field 'file')")
    filename, data = files["file"]
    if not filename:
        raise ValueError("the file needs a filename")
    if len(data) > MAX_FILE:
        raise ValueError("file too large (max 100 MB per file)")
    if not data:
        raise ValueError("empty files cannot be stored")
    ext = _ext_of(filename)
    if ext in BLOCKED_EXTS:
        raise ValueError("executable files (.%s) cannot be stored — they are a security risk" % ext)
    name = _clean_name(filename)
    folder_id = None
    raw_folder = (fields.get("folder_id") or "").strip()
    if raw_folder not in ("", "null", "0"):
        try:
            folder_id = int(raw_folder)
        except ValueError:
            raise ValueError("folder_id must be a number")
    mime, _ = mimetypes.guess_type(filename)
    mime = mime or "application/octet-stream"
    stored = _save_bytes(data, ext)
    conn = db.get_conn()
    try:
        _check_folder_access(conn, user["id"], folder_id)
        cur = conn.execute(
            "INSERT INTO storage_files (user_id, name, folder_id, mime, size, stored_name)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], name, folder_id, mime, len(data), stored))
        audit_action(conn, user["id"], "storage_upload", "%s %d bytes" % (stored, len(data)))
        conn.commit()
        row = conn.execute("SELECT * FROM storage_files WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"file": _file_view(row)}, 201)
    except Exception:
        try:
            os.remove(os.path.join(FILES_DIR, stored))
        except OSError:
            pass
        raise
    finally:
        conn.close()


# ---------------------------------------------------------------- files
def list_files(h, user, body, query, params):
    """Own files. ?folder_id=N (default root), ?q= search across all
    folders, ?view=starred|recent|trash, ?sort=name|size|date."""
    limit, offset = page_params(query)
    q = (query.get("q", [""])[0] or "").strip()
    view = clean_enum(query.get("view", ["drive"])[0],
                      ["drive", "starred", "recent", "trash"],
                      name="view", default="drive")
    sort = clean_enum(query.get("sort", ["date"])[0],
                      ["name", "size", "date"], name="sort", default="date")
    order = {"name": "name COLLATE NOCASE ASC, id ASC",
             "size": "size DESC, id DESC",
             "date": "created_at DESC, id DESC"}[sort]
    folder_id = None
    raw_folder = (query.get("folder_id", [""])[0] or "").strip()
    if raw_folder not in ("", "null"):
        try:
            folder_id = int(raw_folder)
        except ValueError:
            raise ValueError("folder_id must be a number")
    conn = db.get_conn()
    try:
        if folder_id is not None:
            _check_folder_access(conn, user["id"], folder_id)
        sql = "SELECT * FROM storage_files WHERE user_id=?"
        args = [user["id"]]
        if view == "trash":
            sql += " AND deleted_at IS NOT NULL"
        else:
            sql += " AND deleted_at IS NULL"
            if view == "starred":
                sql += " AND starred=1"
            if view == "recent":
                sql += " AND created_at >= datetime('now', '-30 days')"
        if q:
            sql += " AND name LIKE ?"
            args.append("%%%s%%" % q)
        elif view == "drive" and folder_id is None:
            sql += " AND folder_id IS NULL"
        elif view == "drive":
            sql += " AND folder_id=?"
            args.append(folder_id)
        rows = conn.execute(sql + " ORDER BY %s LIMIT ? OFFSET ?" % order,
                            args + [limit, offset]).fetchall()
        total = conn.execute(
            "SELECT COUNT(*) FROM storage_files WHERE user_id=? AND deleted_at IS NULL",
            (user["id"],)).fetchone()[0]
        return ok({"items": [_file_view(r) for r in rows], "total": total})
    finally:
        conn.close()


def get_file(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row, shared = _get_file_row(conn, user["id"], params.get("id"),
                                    allow_shared=True)
        out = _file_view(row)
        out["shared"] = shared
        if not shared:
            out["shared_with"] = _shared_with(conn, row["id"])
        return ok({"file": out})
    finally:
        conn.close()


def rename_file(h, user, body, query, params):
    name = _clean_name(body.get("name"))
    conn = db.get_conn()
    try:
        row, _ = _get_file_row(conn, user["id"], params.get("id"))
        conn.execute("UPDATE storage_files SET name=? WHERE id=?", (name, row["id"]))
        conn.commit()
        row = conn.execute("SELECT * FROM storage_files WHERE id=?",
                           (row["id"],)).fetchone()
        return ok({"file": _file_view(row)})
    finally:
        conn.close()


def move_file(h, user, body, query, params):
    folder_id = body.get("folder_id")
    if folder_id is not None:
        try:
            folder_id = int(folder_id)
        except (TypeError, ValueError):
            raise ValueError("folder_id must be a number")
    conn = db.get_conn()
    try:
        row, _ = _get_file_row(conn, user["id"], params.get("id"))
        if row["deleted_at"]:
            raise ValueError("restore the file from trash before moving it")
        _check_folder_access(conn, user["id"], folder_id)
        conn.execute("UPDATE storage_files SET folder_id=? WHERE id=?",
                     (folder_id, row["id"]))
        conn.commit()
        row = conn.execute("SELECT * FROM storage_files WHERE id=?",
                           (row["id"],)).fetchone()
        return ok({"file": _file_view(row)})
    finally:
        conn.close()


def toggle_star(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row, _ = _get_file_row(conn, user["id"], params.get("id"))
        new = 0 if row["starred"] else 1
        conn.execute("UPDATE storage_files SET starred=? WHERE id=?", (new, row["id"]))
        conn.commit()
        row = conn.execute("SELECT * FROM storage_files WHERE id=?",
                           (row["id"],)).fetchone()
        return ok({"file": _file_view(row)})
    finally:
        conn.close()


def trash_file(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row, _ = _get_file_row(conn, user["id"], params.get("id"))
        if row["deleted_at"]:
            raise ValueError("already in trash")
        conn.execute("UPDATE storage_files SET deleted_at=datetime('now') WHERE id=?",
                     (row["id"],))
        conn.commit()
        row = conn.execute("SELECT * FROM storage_files WHERE id=?",
                           (row["id"],)).fetchone()
        return ok({"file": _file_view(row)})
    finally:
        conn.close()


def restore_file(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row, _ = _get_file_row(conn, user["id"], params.get("id"))
        if not row["deleted_at"]:
            raise ValueError("not in trash")
        conn.execute("UPDATE storage_files SET deleted_at=NULL WHERE id=?", (row["id"],))
        conn.commit()
        row = conn.execute("SELECT * FROM storage_files WHERE id=?",
                           (row["id"],)).fetchone()
        return ok({"file": _file_view(row)})
    finally:
        conn.close()


def delete_file(h, user, body, query, params):
    """Permanent delete — only from trash (Drive rule). Removes the DB
    row, its shares and the file from disk."""
    conn = db.get_conn()
    try:
        row, _ = _get_file_row(conn, user["id"], params.get("id"))
        if not row["deleted_at"]:
            raise ValueError("move the file to trash first — permanent delete only works from trash")
        try:
            os.remove(_disk_path(row["stored_name"]))
        except OSError:
            pass
        conn.execute("DELETE FROM storage_shares WHERE file_id=?", (row["id"],))
        conn.execute("DELETE FROM storage_files WHERE id=?", (row["id"],))
        audit_action(conn, user["id"], "storage_delete", "file %d" % row["id"])
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def download_file(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row, _shared = _get_file_row(conn, user["id"], params.get("id"),
                                     allow_shared=True)
        if row["deleted_at"]:
            raise ValueError("this file is in trash — restore it first")
        path = _disk_path(row["stored_name"])
        if not os.path.isfile(path):
            raise LookupError("file missing")
    finally:
        conn.close()
    return _serve_file_bytes(h, path, row["mime"] or "application/octet-stream",
                             download_name=row["name"])


def preview_file(h, user, body, query, params):
    """Inline preview for the allowlist only. HTML/SVG and everything
    else: a clear 400 telling the user to download instead — the file
    is never rendered as a page."""
    conn = db.get_conn()
    try:
        row, _shared = _get_file_row(conn, user["id"], params.get("id"),
                                     allow_shared=True)
        if row["deleted_at"]:
            raise ValueError("this file is in trash — restore it first")
        mime = row["mime"] or "application/octet-stream"
        if mime not in PREVIEWABLE_MIMES:
            raise ValueError("preview is not available for this file type — download it instead")
        path = _disk_path(row["stored_name"])
        if not os.path.isfile(path):
            raise LookupError("file missing")
    finally:
        conn.close()
    return _serve_file_bytes(h, path, mime)


# ---------------------------------------------------------------- share
def share_file(h, user, body, query, params):
    """Share with a FRIEND only. The frontend shows a preview first
    (file + friend) and only calls this after the user confirms."""
    target = body.get("user_id")
    if target is None:
        raise ValueError("user_id is required")
    try:
        target = int(target)
    except (TypeError, ValueError):
        raise ValueError("user_id must be a number")
    if target == user["id"]:
        raise ValueError("you cannot share a file with yourself")
    conn = db.get_conn()
    try:
        row, _ = _get_file_row(conn, user["id"], params.get("id"))
        if row["deleted_at"]:
            raise ValueError("restore the file from trash before sharing it")
        who = conn.execute("SELECT id, name FROM users WHERE id=?", (target,)).fetchone()
        if who is None:
            raise LookupError("user not found")
        if not db.are_friends(conn, user["id"], target):
            raise PermissionError("you can only share with your friends")
        try:
            conn.execute(
                "INSERT INTO storage_shares (file_id, owner_id, shared_with_user_id)"
                " VALUES (?, ?, ?)", (row["id"], user["id"], target))
        except Exception:
            raise ValueError("already shared with this friend")
        audit_action(conn, user["id"], "storage_share",
                     "file %d shared with user %d" % (row["id"], target))
        conn.commit()
        return ok({"shared_with": _shared_with(conn, row["id"])}, 201)
    finally:
        conn.close()


def unshare_file(h, user, body, query, params):
    try:
        target = int(params.get("uid"))
    except (TypeError, ValueError):
        raise ValueError("invalid id")
    conn = db.get_conn()
    try:
        row, _ = _get_file_row(conn, user["id"], params.get("id"))
        cur = conn.execute(
            "DELETE FROM storage_shares WHERE file_id=? AND shared_with_user_id=?",
            (row["id"], target))
        if cur.rowcount == 0:
            raise LookupError("not shared with this user")
        conn.commit()
        return ok({"shared_with": _shared_with(conn, row["id"])})
    finally:
        conn.close()


def list_shared(h, user, body, query, params):
    """Files other people shared with me (owner's trashed files hidden)."""
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT f.*, u.name AS owner_name FROM storage_files f"
            " JOIN storage_shares s ON s.file_id=f.id"
            " JOIN users u ON u.id=f.user_id"
            " WHERE s.shared_with_user_id=? AND f.deleted_at IS NULL"
            " ORDER BY s.created_at DESC, f.id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": [_file_view(r, owner_name=r["owner_name"]) for r in rows]})
    finally:
        conn.close()


# ---------------------------------------------------------------- folders
def list_folders(h, user, body, query, params):
    q = (query.get("q", [""])[0] or "").strip()
    parent_id = None
    raw = (query.get("parent_id", [""])[0] or "").strip()
    if raw not in ("", "null"):
        try:
            parent_id = int(raw)
        except ValueError:
            raise ValueError("parent_id must be a number")
    conn = db.get_conn()
    try:
        _check_folder_access(conn, user["id"], parent_id)
        sql = "SELECT * FROM storage_folders WHERE user_id=?"
        args = [user["id"]]
        if q:
            sql += " AND name LIKE ?"
            args.append("%%%s%%" % q)
        elif parent_id is None:
            sql += " AND parent_id IS NULL"
        else:
            sql += " AND parent_id=?"
            args.append(parent_id)
        rows = conn.execute(sql + " ORDER BY name COLLATE NOCASE ASC, id ASC",
                            args).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["file_count"] = conn.execute(
                "SELECT COUNT(*) FROM storage_files WHERE folder_id=? AND deleted_at IS NULL",
                (r["id"],)).fetchone()[0]
            out.append(d)
        return ok({"items": out})
    finally:
        conn.close()


def create_folder(h, user, body, query, params):
    name = _clean_name(body.get("name"))
    parent_id = body.get("parent_id")
    if parent_id is not None:
        try:
            parent_id = int(parent_id)
        except (TypeError, ValueError):
            raise ValueError("parent_id must be a number")
    conn = db.get_conn()
    try:
        _check_folder_access(conn, user["id"], parent_id)
        cur = conn.execute(
            "INSERT INTO storage_folders (user_id, name, parent_id) VALUES (?, ?, ?)",
            (user["id"], name, parent_id))
        conn.commit()
        row = conn.execute("SELECT * FROM storage_folders WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"folder": dict(row)}, 201)
    finally:
        conn.close()


def rename_folder(h, user, body, query, params):
    name = _clean_name(body.get("name"))
    conn = db.get_conn()
    try:
        row = _get_folder_row(conn, user["id"], params.get("id"))
        conn.execute("UPDATE storage_folders SET name=? WHERE id=?", (name, row["id"]))
        conn.commit()
        row = conn.execute("SELECT * FROM storage_folders WHERE id=?",
                           (row["id"],)).fetchone()
        return ok({"folder": dict(row)})
    finally:
        conn.close()


def move_folder(h, user, body, query, params):
    parent_id = body.get("parent_id")
    if parent_id is not None:
        try:
            parent_id = int(parent_id)
        except (TypeError, ValueError):
            raise ValueError("parent_id must be a number")
    conn = db.get_conn()
    try:
        row = _get_folder_row(conn, user["id"], params.get("id"))
        if parent_id is not None:
            if parent_id == row["id"]:
                raise ValueError("a folder cannot be moved into itself")
            # walk up from the target: it must never be a descendant
            cur = parent_id
            seen = set()
            while cur is not None:
                if cur == row["id"]:
                    raise ValueError("a folder cannot be moved into its own subfolder")
                if cur in seen:
                    break
                seen.add(cur)
                r = conn.execute("SELECT parent_id FROM storage_folders WHERE id=?",
                                 (cur,)).fetchone()
                if r is None:
                    raise LookupError("folder not found")
                if dict(r)["parent_id"] is None:
                    break
                cur = dict(r)["parent_id"]
            _check_folder_access(conn, user["id"], parent_id)
        conn.execute("UPDATE storage_folders SET parent_id=? WHERE id=?",
                     (parent_id, row["id"]))
        conn.commit()
        row = conn.execute("SELECT * FROM storage_folders WHERE id=?",
                           (row["id"],)).fetchone()
        return ok({"folder": dict(row)})
    finally:
        conn.close()


def delete_folder(h, user, body, query, params):
    """Only an empty folder can be deleted (no files, no subfolders)."""
    conn = db.get_conn()
    try:
        row = _get_folder_row(conn, user["id"], params.get("id"))
        n_files = conn.execute(
            "SELECT COUNT(*) FROM storage_files WHERE folder_id=? AND deleted_at IS NULL",
            (row["id"],)).fetchone()[0]
        n_sub = conn.execute(
            "SELECT COUNT(*) FROM storage_folders WHERE parent_id=?", (row["id"],)).fetchone()[0]
        if n_files or n_sub:
            raise ValueError("folder is not empty — move or delete its contents first")
        conn.execute("DELETE FROM storage_folders WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- usage / all files
def usage(h, user, body, query, params):
    """Storage usage. The 5 GB quota is a SOFT display quota — the real
    limit is this machine's disk, and the UI says so."""
    conn = db.get_conn()
    try:
        used, count = conn.execute(
            "SELECT COALESCE(SUM(size), 0), COUNT(*) FROM storage_files"
            " WHERE user_id=? AND deleted_at IS NULL", (user["id"],)).fetchone()
        music = 0
        try:
            music = conn.execute(
                "SELECT COALESCE(SUM(size), 0) FROM music_tracks WHERE user_id=?",
                (user["id"],)).fetchone()[0] or 0
        except Exception:
            music = 0
        return ok({"used_bytes": used, "file_count": count,
                   "quota_bytes": QUOTA_BYTES,
                   "quota_note": "Soft limit for display — the real limit is this device's free disk space.",
                   "music_bytes": music})
    finally:
        conn.close()


def all_files(h, user, body, query, params):
    """Everything the user owns, in one place: their Storage files plus
    their Music tracks (READ-ONLY here — the Music app owns them).
    A missing music table/dir is an empty list, never an error."""
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM storage_files WHERE user_id=? AND deleted_at IS NULL"
            " ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        items = []
        for r in rows:
            d = _file_view(r)
            d["source"] = "storage"
            d["read_only"] = False
            items.append(d)
        try:
            mrows = conn.execute(
                "SELECT * FROM music_tracks WHERE user_id=? ORDER BY uploaded_at DESC, id DESC",
                (user["id"],)).fetchall()
            for r in mrows:
                d = dict(r)
                items.append({
                    "id": d["id"], "name": (d.get("title") or "Untitled") +
                        ((" — " + d["artist"]) if d.get("artist") else ""),
                    "mime": "audio/mpeg", "size": d.get("size") or 0,
                    "created_at": d.get("uploaded_at"), "starred": d.get("favorite") or 0,
                    "source": "music", "read_only": True,
                    "download_url": "/api/v2/music/stream/%d" % d["id"],
                    "preview_url": "/api/v2/music/stream/%d" % d["id"],
                    "kind": "audio",
                })
        except Exception:
            pass
        return ok({"items": items})
    finally:
        conn.close()
