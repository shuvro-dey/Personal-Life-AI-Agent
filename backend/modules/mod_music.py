"""Music — save your favourite songs and play them offline (feature 631,
beyond the original 630). Users upload their OWN audio files; the files
live on the user's own machine under uploads/music/ and are served by the
local server, so saved songs play with NO internet. No streaming service,
no external API, no ready-made song library (copyright + the zero-API
rule) — the library starts empty and the user fills it.

Upload is multipart/form-data (apiForm on the frontend); the v2 dispatcher
passes multipart bodies through unparsed, so this module parses them with
modules._common.parse_multipart. Streaming is a dedicated raw route
(GET /api/v2/music/stream/{id}) with HTTP Range support (206/416) so the
player can seek — the handler sends the bytes itself and returns
("__RAW__", {}) exactly like the v1 video-file route. Ownership is checked
on every track/playlist access; filenames are random hex, never user input.
"""
import io
import mimetypes
import os
import secrets
import wave

import db
from modules._common import (
    ok, clean_str, clean_int, clean_enum, page_params, own_row,
    audit_action, row_dicts, parse_multipart,
)

META = {
    "slug": "music",
    "title_bn": "মিউজিক",
    "title_en": "Music",
    "group_bn": "বিনোদন",
    "group_en": "Entertainment",
    "icon": "🎵",
    "features": [631],
}

TABLES = [
    """CREATE TABLE IF NOT EXISTS music_tracks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL DEFAULT '',
        artist TEXT NOT NULL DEFAULT '',
        album TEXT NOT NULL DEFAULT '',
        duration REAL,
        file_path TEXT NOT NULL,
        filename TEXT NOT NULL,
        size INTEGER NOT NULL DEFAULT 0,
        play_count INTEGER NOT NULL DEFAULT 0,
        favorite INTEGER NOT NULL DEFAULT 0,
        last_played TEXT,
        uploaded_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS music_playlists (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL,
        description TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS music_playlist_tracks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        playlist_id INTEGER NOT NULL REFERENCES music_playlists(id) ON DELETE CASCADE,
        track_id INTEGER NOT NULL REFERENCES music_tracks(id) ON DELETE CASCADE,
        position INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE(playlist_id, track_id)
    )""",
]

MAX_AUDIO = 50 * 1024 * 1024
AUDIO_EXTS = ("mp3", "wav", "ogg", "m4a")
MUSIC_DIR = os.path.join(os.path.dirname(os.path.abspath(db.__file__)),
                         "uploads", "music")

ROUTES = [
    ("POST", "/api/v2/music/upload", "upload_track"),
    ("GET", "/api/v2/music/tracks", "list_tracks"),
    ("GET", "/api/v2/music/tracks/{id}", "get_track"),
    ("POST", "/api/v2/music/tracks/{id}/meta", "update_meta"),
    ("POST", "/api/v2/music/tracks/{id}/favorite", "toggle_favorite"),
    ("POST", "/api/v2/music/tracks/{id}/played", "mark_played"),
    ("DELETE", "/api/v2/music/tracks/{id}", "delete_track"),
    ("GET", "/api/v2/music/stream/{id}", "stream_track"),
    ("GET", "/api/v2/music/playlists", "list_playlists"),
    ("POST", "/api/v2/music/playlists", "create_playlist"),
    ("GET", "/api/v2/music/playlists/{id}", "get_playlist"),
    ("PUT", "/api/v2/music/playlists/{id}", "update_playlist"),
    ("DELETE", "/api/v2/music/playlists/{id}", "delete_playlist"),
    ("POST", "/api/v2/music/playlists/{id}/tracks", "add_playlist_track"),
    ("DELETE", "/api/v2/music/playlists/{id}/tracks/{tid}", "remove_playlist_track"),
]


def _audio_ext_for(data, filename):
    """(ext) by magic bytes + extension; None when not a supported audio file."""
    ext = (filename.rsplit(".", 1)[-1].lower() if "." in filename else "")
    if ext == "mp3" and (data[:3] == b"ID3" or
                         (len(data) >= 2 and data[0] == 0xFF and (data[1] & 0xE0) == 0xE0)):
        return "mp3"
    if ext == "wav" and len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return "wav"
    if ext == "ogg" and data[:4] == b"OggS":
        return "ogg"
    if ext == "m4a" and len(data) >= 12 and data[4:8] == b"ftyp":
        return "m4a"
    return None


def _wav_duration(data):
    """Exact duration in seconds for WAV files (stdlib wave); None otherwise."""
    try:
        with wave.open(io.BytesIO(data), "rb") as w:
            frames = w.getnframes()
            rate = w.getframerate()
            if rate > 0:
                return round(frames / float(rate), 2)
    except Exception:
        pass
    return None


def _save_audio(data, ext):
    os.makedirs(MUSIC_DIR, exist_ok=True)
    name = secrets.token_hex(16) + "." + ext
    path = os.path.join(MUSIC_DIR, name)
    with open(path, "wb") as f:
        f.write(data)
    return "uploads/music/" + name, name


def _delete_audio_file(file_path):
    try:
        if file_path and file_path.startswith("uploads/music/"):
            name = os.path.basename(file_path)
            if name and ".." not in name and "/" not in name:
                p = os.path.join(MUSIC_DIR, name)
                if os.path.isfile(p):
                    os.remove(p)
    except OSError:
        pass


def _track_view(row):
    d = dict(row)
    d["stream_url"] = "/api/v2/music/stream/%d" % d["id"]
    return d


def _get_track_row(conn, user_id, raw_id):
    try:
        tid = int(raw_id)
    except (TypeError, ValueError):
        raise ValueError("invalid id")
    return own_row(conn, "music_tracks", tid, user_id)


# ---------------------------------------------------------------- upload
def upload_track(h, user, body, query, params):
    """Multipart: file=<audio>, title/artist/album optional text fields.
    Title defaults to the uploaded filename (without extension)."""
    ctype = h.headers.get("Content-Type") or ""
    fields, files = parse_multipart(h._read_body(), ctype)
    if "file" not in files:
        raise ValueError("audio file is required (field 'file')")
    filename, data = files["file"]
    if not filename:
        raise ValueError("audio file needs a filename")
    ext = _audio_ext_for(data, filename)
    if ext is None:
        raise ValueError("unsupported audio (mp3/wav/ogg/m4a only — checked by file contents, not just the name)")
    if len(data) > MAX_AUDIO:
        raise ValueError("file too large (max 50 MB per song)")
    title = (fields.get("title") or "").strip()
    if not title:
        title = os.path.splitext(os.path.basename(filename))[0]
    title = clean_str(title, 200, name="title")
    artist = clean_str(fields.get("artist"), 200, name="artist")
    album = clean_str(fields.get("album"), 200, name="album")
    duration = _wav_duration(data) if ext == "wav" else None
    file_path, saved_name = _save_audio(data, ext)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO music_tracks (user_id, title, artist, album, duration,"
            " file_path, filename, size) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], title, artist, album, duration, file_path, saved_name, len(data)))
        audit_action(conn, user["id"], "music_upload", "%s %s" % (ext, saved_name))
        conn.commit()
        row = conn.execute("SELECT * FROM music_tracks WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"track": _track_view(row)}, 201)
    finally:
        conn.close()


# ---------------------------------------------------------------- tracks
def list_tracks(h, user, body, query, params):
    limit, offset = page_params(query)
    q = (query.get("q", [""])[0] or "").strip()
    fav = query.get("fav", [""])[0] == "1"
    sort = clean_enum(query.get("sort", ["recent"])[0],
                      ["recent", "plays", "title", "oldest"], name="sort", default="recent")
    order = {"recent": "uploaded_at DESC, id DESC",
             "oldest": "uploaded_at ASC, id ASC",
             "plays": "play_count DESC, last_played DESC, id DESC",
             "title": "title COLLATE NOCASE ASC, id ASC"}[sort]
    conn = db.get_conn()
    try:
        sql = "SELECT * FROM music_tracks WHERE user_id=?"
        args = [user["id"]]
        if q:
            sql += " AND (title LIKE ? OR artist LIKE ? OR album LIKE ?)"
            args += ["%%%s%%" % q] * 3
        if fav:
            sql += " AND favorite=1"
        rows = conn.execute(sql + " ORDER BY %s LIMIT ? OFFSET ?" % order,
                            args + [limit, offset]).fetchall()
        total = conn.execute(
            "SELECT COUNT(*) FROM music_tracks WHERE user_id=?", (user["id"],)).fetchone()[0]
        return ok({"items": [_track_view(r) for r in rows], "total": total})
    finally:
        conn.close()


def get_track(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _get_track_row(conn, user["id"], params.get("id"))
        return ok({"track": _track_view(row)})
    finally:
        conn.close()


def update_meta(h, user, body, query, params):
    """Frontend reports the real duration once the audio element has
    loaded metadata (MP3/OGG/M4A duration is not readable server-side
    with stdlib alone)."""
    duration = body.get("duration")
    if duration is None:
        raise ValueError("duration is required")
    try:
        duration = float(duration)
    except (TypeError, ValueError):
        raise ValueError("duration must be a number")
    if duration <= 0 or duration > 24 * 3600:
        raise ValueError("duration out of range")
    conn = db.get_conn()
    try:
        row = _get_track_row(conn, user["id"], params.get("id"))
        if row["duration"] is None:
            conn.execute("UPDATE music_tracks SET duration=? WHERE id=?",
                         (round(duration, 2), row["id"]))
            conn.commit()
            row = conn.execute("SELECT * FROM music_tracks WHERE id=?",
                               (row["id"],)).fetchone()
        return ok({"track": _track_view(row)})
    finally:
        conn.close()


def toggle_favorite(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _get_track_row(conn, user["id"], params.get("id"))
        new = 0 if row["favorite"] else 1
        conn.execute("UPDATE music_tracks SET favorite=? WHERE id=?", (new, row["id"]))
        conn.commit()
        row = conn.execute("SELECT * FROM music_tracks WHERE id=?", (row["id"],)).fetchone()
        return ok({"track": _track_view(row)})
    finally:
        conn.close()


def mark_played(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _get_track_row(conn, user["id"], params.get("id"))
        conn.execute(
            "UPDATE music_tracks SET play_count=play_count+1,"
            " last_played=datetime('now') WHERE id=?", (row["id"],))
        conn.commit()
        row = conn.execute("SELECT * FROM music_tracks WHERE id=?", (row["id"],)).fetchone()
        return ok({"track": _track_view(row)})
    finally:
        conn.close()


def delete_track(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _get_track_row(conn, user["id"], params.get("id"))
        _delete_audio_file(row["file_path"])
        conn.execute("DELETE FROM music_tracks WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- stream
def stream_track(h, user, body, query, params):
    """Raw audio bytes with HTTP Range (206/416) so the player can seek.
    Ownership-checked; the file is sent directly and ("__RAW__", {}) tells
    the dispatcher the response is already written (same pattern as the
    v1 video-file route)."""
    conn = db.get_conn()
    try:
        row = _get_track_row(conn, user["id"], params.get("id"))
        path = os.path.join(MUSIC_DIR, os.path.basename(row["file_path"]))
        if not os.path.isfile(path):
            raise LookupError("file missing")
        with open(path, "rb") as f:
            data = f.read()
    finally:
        conn.close()
    ctype, _ = mimetypes.guess_type(path)
    ctype = ctype or "application/octet-stream"
    range_hdr = (h.headers.get("Range") or "").strip()
    if range_hdr.startswith("bytes="):
        spec = range_hdr[len("bytes="):].split("-", 1)
        try:
            size = len(data)
            if spec[0] == "" and spec[1] != "":
                n = int(spec[1])
                start, end = max(0, size - n), size - 1
            else:
                start = int(spec[0]) if spec[0] else 0
                end = int(spec[1]) if spec[1] else size - 1
            end = min(end, size - 1)
            if start < 0 or start >= size or start > end:
                h.send_response(416)
                h.send_header("Content-Range", "bytes */%d" % size)
                h.send_header("Accept-Ranges", "bytes")
                h.send_header("Content-Length", "0")
                h.send_header("Connection", "close")
                h.end_headers()
                h.close_connection = True
                return "__RAW__", {}
            chunk = data[start:end + 1]
            h._send_bytes(206, chunk, ctype,
                          {"Accept-Ranges": "bytes",
                           "Content-Range": "bytes %d-%d/%d" % (start, end, size)})
            return "__RAW__", {}
        except ValueError:
            pass
    h._send_bytes(200, data, ctype, {"Accept-Ranges": "bytes"})
    return "__RAW__", {}


# ---------------------------------------------------------------- playlists
def list_playlists(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT p.*, (SELECT COUNT(*) FROM music_playlist_tracks"
            " WHERE playlist_id=p.id) AS track_count FROM music_playlists p"
            " WHERE p.user_id=? ORDER BY p.id DESC", (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_playlist(h, user, body, query, params):
    name = clean_str(body.get("name"), 100, required=True, name="name")
    desc = clean_str(body.get("description"), 500, name="description")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO music_playlists (user_id, name, description) VALUES (?, ?, ?)",
            (user["id"], name, desc))
        conn.commit()
        row = conn.execute("SELECT * FROM music_playlists WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"playlist": dict(row)}, 201)
    finally:
        conn.close()


def _get_playlist_row(conn, user_id, raw_id):
    try:
        pid = int(raw_id)
    except (TypeError, ValueError):
        raise ValueError("invalid id")
    return own_row(conn, "music_playlists", pid, user_id)


def get_playlist(h, user, body, query, params):
    conn = db.get_conn()
    try:
        pl = _get_playlist_row(conn, user["id"], params.get("id"))
        rows = conn.execute(
            "SELECT t.* FROM music_tracks t JOIN music_playlist_tracks pt"
            " ON pt.track_id=t.id WHERE pt.playlist_id=? AND pt.user_id=?"
            " ORDER BY pt.position ASC, pt.id ASC",
            (pl["id"], user["id"])).fetchall()
        out = dict(pl)
        out["tracks"] = [_track_view(r) for r in rows]
        return ok({"playlist": out})
    finally:
        conn.close()


def update_playlist(h, user, body, query, params):
    conn = db.get_conn()
    try:
        pl = _get_playlist_row(conn, user["id"], params.get("id"))
        name = clean_str(body.get("name"), 100, name="name")
        desc = clean_str(body.get("description"), 500, name="description")
        if name:
            conn.execute("UPDATE music_playlists SET name=? WHERE id=?", (name, pl["id"]))
        if body.get("description") is not None:
            conn.execute("UPDATE music_playlists SET description=? WHERE id=?",
                         (desc, pl["id"]))
        conn.commit()
        row = conn.execute("SELECT * FROM music_playlists WHERE id=?", (pl["id"],)).fetchone()
        return ok({"playlist": dict(row)})
    finally:
        conn.close()


def delete_playlist(h, user, body, query, params):
    conn = db.get_conn()
    try:
        pl = _get_playlist_row(conn, user["id"], params.get("id"))
        conn.execute("DELETE FROM music_playlists WHERE id=?", (pl["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def add_playlist_track(h, user, body, query, params):
    track_id = clean_int(body.get("track_id"), "track_id", minimum=1)
    conn = db.get_conn()
    try:
        pl = _get_playlist_row(conn, user["id"], params.get("id"))
        _get_track_row(conn, user["id"], track_id)
        pos = conn.execute(
            "SELECT COALESCE(MAX(position), -1)+1 FROM music_playlist_tracks"
            " WHERE playlist_id=?", (pl["id"],)).fetchone()[0]
        try:
            cur = conn.execute(
                "INSERT INTO music_playlist_tracks (user_id, playlist_id, track_id, position)"
                " VALUES (?, ?, ?, ?)", (user["id"], pl["id"], track_id, pos))
        except Exception:
            raise ValueError("track is already in this playlist")
        conn.commit()
        row = conn.execute("SELECT * FROM music_playlist_tracks WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def remove_playlist_track(h, user, body, query, params):
    conn = db.get_conn()
    try:
        pl = _get_playlist_row(conn, user["id"], params.get("id"))
        try:
            tid = int(params.get("tid"))
        except (TypeError, ValueError):
            raise ValueError("invalid id")
        row = conn.execute(
            "SELECT * FROM music_playlist_tracks WHERE playlist_id=? AND track_id=?"
            " AND user_id=?", (pl["id"], tid, user["id"])).fetchone()
        if row is None:
            raise LookupError("not in playlist")
        conn.execute("DELETE FROM music_playlist_tracks WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()
