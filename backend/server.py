"""Server — Personal Life AI Agent + social app (Phase 1 MVP).

Stdlib only: http.server.ThreadingHTTPServer + sqlite3.
Run:  python3 server.py        (PORT env, default 8000)

Security: parameterized SQL everywhere, pbkdf2 passwords, hashed session
tokens (HttpOnly cookie, 24h), per-session CSRF tokens, login rate
limiting, magic-byte upload checks, random upload filenames, per-user
data isolation on every query.
"""
import hashlib
import json
import mimetypes
import os
import re
import secrets
import sys
import time
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

import ai_engine
import captcha
import identity_validation
import db
import modules
import picture_password
import verification

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
PORT = int(os.environ.get("PORT", "8000"))

# v3.1: extensions served by the root-level static fallback in do_GET.
# Any request path ending in one of these is served from STATIC_DIR when
# the file exists there (defense in depth for index.html's absolute
# /static/* paths and for old/bookmarked root-level /styles.css, /app.js).
STATIC_EXTS = {".css", ".js", ".mjs", ".map", ".png", ".jpg", ".jpeg",
               ".gif", ".webp", ".svg", ".ico", ".avif", ".woff", ".woff2",
               ".ttf", ".eot", ".mp4", ".webm"}

MAX_IMAGE = 5 * 1024 * 1024
MAX_VIDEO = 100 * 1024 * 1024
IMAGE_EXTS = {"png", "jpg", "jpeg", "gif", "webp"}
VIDEO_EXTS = {"mp4", "webm", "mov"}
SESSION_TTL = timedelta(hours=24)
PREVIEW_TTL = timedelta(hours=1)

# login rate limiting is persistent (SQLite login_attempts) since v3.

ALLOWED_LANGS = {"bn", "en"}
ALLOWED_AUDIENCE = {"public", "friends", "only_me"}
ALLOWED_THEMES = {"light", "dark"}
# The six reactions (v3.1.2): Like, Love, Care, Haha stay (custom-drawn,
# not Facebook's yellow faces) + two unique ones, Salam (Respect) and
# Dhonnobad (Thanks). Same six on posts, videos and photos.
REACTIONS = ("like", "love", "care", "haha", "salam", "dhonnobad")
REACTION_ITEMS = ("post", "video", "photo")
REPORT_TYPES = {"spam", "harassment", "inappropriate", "fake", "other"}
REPORT_TARGETS = {"post", "user", "comment", "video", "group"}


# AI documents (2026-12-04, EN only): in-memory stores, never on disk.
# _AI_DOCUMENTS[doc_id] = {"user_id", "title", "lang", "blocks",
#   "trace"} — the trace is the internal multi-source record (which
#   sources were fetched, which sentences each contributed); it is
#   NEVER sent to a client and NEVER included in the downloaded
#   files (the docx/pdf builders only ever see title/lang/blocks).
# _AI_ATTACHMENTS[attachment_id] = {"user_id", "filename", "text"} —
# the extracted text of a file the user uploaded in the Assistant.
_AI_DOCUMENTS = {}
_AI_ATTACHMENTS = {}
_AI_UPLOAD_MAX = 10 * 1024 * 1024
_AI_UPLOAD_EXTS = {".pdf": "pdf", ".docx": "docx", ".txt": "text",
                   ".md": "text"}
_AI_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp",
                  ".svg", ".avif"}


# ---------------------------------------------------------------- helpers

def utcnow():
    return datetime.now(timezone.utc)


def iso(dt):
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def _parse_due_at(value):
    """Parse YYYY-MM-DD, YYYY-MM-DD HH:MM or YYYY-MM-DD HH:MM:SS
    (finding #10). Returns a datetime or None if invalid."""
    if not isinstance(value, str):
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(value.strip(), fmt)
        except ValueError:
            continue
    return None


def err(msg, status=400):
    return status, {"ok": False, "error": msg}


def ok(payload=None, status=200):
    body = {"ok": True}
    if payload:
        body.update(payload)
    return status, body


def clean_str(v, max_len, required=False, name="field"):
    if v is None:
        if required:
            raise ValueError("%s is required" % name)
        return None
    if not isinstance(v, str):
        raise ValueError("%s must be a string" % name)
    v = v.strip()
    if required and not v:
        raise ValueError("%s is required" % name)
    if len(v) > max_len:
        raise ValueError("%s is too long (max %d characters)" % (name, max_len))
    return v


def clean_int(v, name="field"):
    if isinstance(v, bool):
        raise ValueError("%s must be an integer" % name)
    if isinstance(v, int):
        return v
    if isinstance(v, str) and re.fullmatch(r"-?\d+", v.strip()):
        return int(v.strip())
    raise ValueError("%s must be an integer" % name)


def valid_email(email):
    return re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email or "") is not None


# AIVERSE auth (2026-12-08): registration / verification / picture
# password. Contract: hidden_files/demo-eve/auth-backend/CONTRACT.md.
AUTH_MODES = ("password", "picture", "both")  # both = either logs in
GENDERS = ("male", "female", "other")
AGE_MIN, AGE_MAX = 5, 120
# Public POST auth endpoints (no session, no CSRF): register, login,
# verification and picture login — the caller has no session yet.
PUBLIC_AUTH_POSTS = ("/api/auth/register", "/api/auth/login",
                     "/api/auth/verify", "/api/auth/verify/resend",
                     "/api/auth/login-picture")


def normalize_phone(value):
    """Normalise a phone number or return None if invalid.
    BD local 01XXXXXXXXX -> +8801XXXXXXXXX; 8801... -> +8801...;
    other international +<7-15 digits> kept as-is."""
    if not isinstance(value, str):
        return None
    s = re.sub(r"[\s\-()]+", "", value.strip())
    if re.fullmatch(r"01\d{9}", s):
        s = "+880" + s[1:]
    elif re.fullmatch(r"8801\d{9}", s):
        s = "+" + s
    elif re.fullmatch(r"\d{7,15}", s):
        s = "+" + s
    if re.fullmatch(r"\+[1-9]\d{6,14}", s):
        return s
    return None


def identifier_from_body(body):
    """Login/verify identifier: explicit identifier, else email,
    else phone. Returns (kind, normalised_value) or (None, None).
    kind is 'email' or 'phone'."""
    raw = body.get("identifier") or body.get("email") or body.get("phone")
    if not isinstance(raw, str) or not raw.strip():
        return None, None
    raw = raw.strip()
    if "@" in raw:
        return "email", raw.lower()
    phone = normalize_phone(raw)
    return ("phone", phone) if phone else (None, None)


# ------------------------------------------------------- file validation

def image_ext_for(data, filename):
    ext = (filename.rsplit(".", 1)[-1].lower() if "." in filename else "")
    if ext == "jpg":
        ext = "jpeg"
    if ext not in IMAGE_EXTS and ext != "jpeg":
        return None
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if data[:3] == b"\xff\xd8\xff":
        return "jpg"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def video_ext_for(data, filename):
    ext = (filename.rsplit(".", 1)[-1].lower() if "." in filename else "")
    if ext not in VIDEO_EXTS:
        return None
    if len(data) >= 12 and data[4:8] == b"ftyp":
        return ext  # mp4 / mov
    if data[:4] == b"\x1a\x45\xdf\xa3":
        return "webm" if ext == "webm" else None
    return None


def save_upload(data, ext):
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    name = secrets.token_hex(16) + "." + ext
    path = os.path.join(UPLOAD_DIR, name)
    with open(path, "wb") as f:
        f.write(data)
    return "/uploads/" + name, path


def delete_upload_file(url):
    try:
        if url and url.startswith("/uploads/"):
            name = os.path.basename(url)
            if name and ".." not in name and "/" not in name:
                p = os.path.join(UPLOAD_DIR, name)
                if os.path.isfile(p):
                    os.remove(p)
    except OSError:
        pass


# ------------------------------------------------------------- multipart

def parse_multipart(body, content_type):
    """Minimal multipart/form-data parser. Returns (fields, files)
    fields: {name: str}, files: {name: (filename, bytes)}"""
    m = re.search(r"boundary=(.+)", content_type or "")
    if not m:
        return {}, {}
    boundary = m.group(1).strip().strip('"').encode()
    fields, files = {}, {}
    parts = body.split(b"--" + boundary)
    for part in parts:
        if not part or part in (b"--", b"--\r\n", b"\r\n"):
            continue
        if b"\r\n\r\n" not in part:
            continue
        head, content = part.split(b"\r\n\r\n", 1)
        if content.endswith(b"\r\n"):
            content = content[:-2]
        if content.endswith(b"--"):
            content = content[:-2]
        disp = re.search(rb'Content-Disposition:\s*form-data;\s*name="([^"]+)"'
                         rb'(?:;\s*filename="([^"]*)")?', head)
        if not disp:
            continue
        name = disp.group(1).decode("utf-8", "replace")
        filename = disp.group(2).decode("utf-8", "replace") if disp.group(2) else None
        if filename is not None:
            files[name] = (filename, content)
        else:
            fields[name] = content.decode("utf-8", "replace")
    return fields, files


def _ai_docx_text(data):
    """Text of a .docx (stdlib zipfile + word/document.xml): the text
    runs of each paragraph, paragraphs separated by newlines."""
    import io
    import zipfile
    import xml.etree.ElementTree as ET
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except Exception:
        raise ValueError("not a Word (.docx) file")
    try:
        xml = zf.read("word/document.xml")
    except KeyError:
        raise ValueError("not a Word (.docx) file")
    _w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    root = ET.fromstring(xml)
    out = []
    for p in root.iter(_w + "p"):
        line = "".join(t.text or "" for t in p.iter(_w + "t")).strip()
        if line:
            out.append(line)
    return "\n".join(out)


# ------------------------------------------------------------- handler

class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    # ---- plumbing ----
    def log_message(self, fmt, *args):  # keep stdout quiet
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def _send_json(self, status, payload, head_only=False):
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        if not head_only:
            self.wfile.write(data)

    def _send_bytes(self, status, data, ctype, extra=None, head_only=False):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Connection", "close")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.close_connection = True
        if not head_only:
            self.wfile.write(data)

    def _read_body(self):
        """Reads (and caches) the request body. The dispatcher reads it
        once up-front so that even handlers returning early (e.g. 403)
        never leave unread body bytes behind on the keep-alive socket,
        which used to be re-parsed as a garbage request line."""
        if getattr(self, "_raw_body", None) is not None:
            return self._raw_body
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0:
            self._raw_body = b""
            return b""
        if n > MAX_VIDEO + 1024 * 1024:
            self._raw_body = b""
            return b""
        self._raw_body = self.rfile.read(n)
        return self._raw_body

    def _json_body(self):
        raw = self._read_body()
        if not raw:
            return {}
        try:
            data = json.loads(raw.decode("utf-8"))
        except Exception:
            raise ValueError("invalid JSON body")
        if not isinstance(data, dict):
            raise ValueError("JSON body must be an object")
        return data

    def _cookies(self):
        out = {}
        for part in (self.headers.get("Cookie") or "").split(";"):
            if "=" in part:
                k, v = part.strip().split("=", 1)
                out[k.strip()] = v.strip()
        return out

    def _client_ip(self):
        return self.client_address[0]

    # ---- auth ----
    def _current_user(self):
        """Returns (user_dict or None, session_row or None).
        Two-step lookup with explicit columns: NEVER 'SELECT s.*, u.*'
        (both tables have id/created_at, and sqlite3.Row returns the FIRST
        duplicate name — that once made the session id masquerade as the
        user id, breaking ownership checks and FK inserts)."""
        token = self._cookies().get("session")
        if not token:
            return None, None
        conn = db.get_conn()
        try:
            sess = conn.execute(
                "SELECT token_hash, user_id, csrf_token, expires_at, created_at "
                "FROM sessions WHERE token_hash=?", (db.hash_token(token),)).fetchone()
            if sess is None:
                return None, None
            if sess["expires_at"] < iso(utcnow()):
                conn.execute("DELETE FROM sessions WHERE token_hash=?",
                             (db.hash_token(token),))
                conn.commit()
                return None, None
            row = conn.execute(
                "SELECT id, name, first_name, middle_name, last_name, "
                "email, phone, age, gender, is_verified, auth_mode, "
                "bio, photo_url, cover_url, cover_urls, hometown, "
                "current_city, school, college, university, workplace, "
                "relationship_status, hobbies, lang, "
                "location_enabled, theme, created_at FROM users WHERE id=?",
                (sess["user_id"],)).fetchone()
            if row is None:
                return None, None
            return db.full_user(row), sess
        finally:
            conn.close()

    def _require_auth(self):
        user, _sess = self._current_user()
        if user is None:
            return None, err("unauthenticated", 401)
        return user, None

    def _require_csrf(self, session_row):
        """CSRF tokens are bound to the caller's session (finding #3):
        only the csrf_token stored on the session row is accepted. A
        token minted before login (or by another session) is useless."""
        token = self.headers.get("X-CSRF-Token") or ""
        if not token:
            return err("missing CSRF token", 403)
        if session_row is not None and secrets.compare_digest(token, session_row["csrf_token"]):
            return None
        return err("invalid CSRF token", 403)

    def _set_session_cookie(self, token):
        self._pending_cookie = (
            "session=%s; HttpOnly; Path=/; SameSite=Lax; Max-Age=86400" % token)

    # ---- dispatch ----
    def _dispatch(self, method):
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        self._pending_cookie = None
        self._raw_body = None
        if method in ("POST", "PUT", "PATCH", "DELETE"):
            # Consume the body up-front: handlers that return early must
            # never leave unread bytes on the socket.
            self._read_body()
        try:
            status, payload, extra_headers = self._route(method, path, query)
        except ValueError as e:
            status, payload, extra_headers = 400, {"ok": False, "error": str(e)}, None
        except Exception as e:  # never leak stack traces
            sys.stderr.write("ERROR %s %s: %r\n" % (method, path, e))
            status, payload, extra_headers = 500, {"ok": False, "error": "internal error"}, None
        if status == "__RAW__":
            return  # response (video file / export download) already sent
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Connection", "close")
        if self._pending_cookie:
            self.send_header("Set-Cookie", self._pending_cookie)
        for k, v in (extra_headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.close_connection = True
        if method != "HEAD":
            self.wfile.write(data)

    def do_GET(self):
        # static / uploads are served as files, not JSON
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/":
            return self._serve_static_file("index.html", fallback_json=True)
        if path.startswith("/static/"):
            return self._serve_static_file(path[len("/static/"):])
        if path.startswith("/uploads/"):
            return self._serve_upload(path[len("/uploads/"):])
        # v3.1 fallback: a real static file must never 404. Root-level
        # requests such as /styles.css or /app.js (old bookmarks, or a
        # page served from a different base) are served from STATIC_DIR
        # when the file exists there; anything else goes to the API router.
        if self._is_static_path(path):
            return self._serve_static_file(path.lstrip("/"))
        self._dispatch("GET")

    def do_HEAD(self):
        # v3.1: HEAD support for static files and "/" (was 501 before).
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/":
            return self._serve_static_file("index.html", fallback_json=True,
                                           head_only=True)
        if path.startswith("/static/"):
            return self._serve_static_file(path[len("/static/"):], head_only=True)
        if path.startswith("/uploads/"):
            return self._serve_upload(path[len("/uploads/"):], head_only=True)
        if self._is_static_path(path):
            return self._serve_static_file(path.lstrip("/"), head_only=True)
        self._dispatch("HEAD")

    def do_POST(self):
        self._dispatch("POST")

    def do_PUT(self):
        self._dispatch("PUT")

    def do_PATCH(self):
        self._dispatch("PATCH")

    def do_DELETE(self):
        self._dispatch("DELETE")

    # ---- static / uploads ----
    def _is_static_path(self, path):
        """True if the path ends in a known static-asset extension."""
        return os.path.splitext(path)[1].lower() in STATIC_EXTS

    def _serve_static_file(self, rel, fallback_json=False, head_only=False):
        base = os.path.abspath(STATIC_DIR)
        target = os.path.abspath(os.path.join(base, rel))
        # Privacy audit 2026-12-08: require a separator boundary so a
        # sibling dir sharing the "static" prefix can never be served
        # (../data/app.db and ../data/email.key already 404'd).
        if not (target == base or target.startswith(base + os.sep)) \
                or not os.path.isfile(target):
            if fallback_json:
                return self._send_json(200, {"ok": True, "app": "Personal Life AI Agent",
                                             "version": "1.0 MVP",
                                             "api": "/api/auth/me"},
                                       head_only=head_only)
            return self._send_json(404, {"ok": False, "error": "not found"},
                                   head_only=head_only)
        with open(target, "rb") as f:
            data = f.read()
        ctype, _ = mimetypes.guess_type(target)
        self._send_bytes(200, data, ctype or "application/octet-stream",
                         head_only=head_only)

    def _serve_upload(self, rel, head_only=False):
        name = os.path.basename(unquote(rel))
        if not name or ".." in name or "/" in name:
            return self._send_json(404, {"ok": False, "error": "not found"},
                                   head_only=head_only)
        target = os.path.join(UPLOAD_DIR, name)
        if not os.path.isfile(target):
            return self._send_json(404, {"ok": False, "error": "not found"},
                                   head_only=head_only)
        with open(target, "rb") as f:
            data = f.read()
        ctype, _ = mimetypes.guess_type(target)
        self._send_bytes(200, data, ctype or "application/octet-stream",
                         head_only=head_only)

    # ============================================================ routing
    def _route(self, method, path, query):
        seg = [unquote(s) for s in path.strip("/").split("/") if s != ""]
        # Wart fix (v3.1): a literal placeholder segment such as {}
        # or {id} — an unsubstituted template id from a client bug —
        # must get a clean 400 JSON, never a dropped connection or a
        # misleading 404/500 from a handler that tried to parse it as
        # an id. Checked here, before auth/routing, so every route
        # (v1, v2, scheduler, posts, ...) behaves the same. No real
        # id, slug or filename ever contains braces.
        if any("{" in s or "}" in s for s in seg):
            return (*err("invalid path: placeholder segment must be "
                         "replaced with a real id", 400), None)
        user, sess = (None, None)
        needs_auth = not (
            (method == "POST" and path in PUBLIC_AUTH_POSTS)
            or (method == "GET" and path == "/api/csrf")
        )
        if needs_auth or path.startswith("/api/"):
            user, sess = self._current_user()
        # mutating calls (except login/register) require auth + CSRF
        if method in ("POST", "PUT", "PATCH", "DELETE") and path.startswith("/api/") \
                and path not in PUBLIC_AUTH_POSTS:
            if user is None:
                return (*err("unauthenticated", 401), None)
            csrf_err = self._require_csrf(sess)
            if csrf_err:
                return (*csrf_err, None)
        elif path.startswith("/api/") and user is None and method in ("GET",):
            # GET endpoints below check auth individually; csrf endpoint is public
            if path != "/api/csrf":
                pass  # handled per-endpoint (401)

        if not path.startswith("/api/"):
            return (*err("not found", 404), None)

        # ---------------- auth ----------------
        if path == "/api/csrf" and method == "GET":
            # Session-bound CSRF (finding #3): an unauthenticated caller
            # gets NO token — a pre-login token must never be usable for
            # an authenticated request. Clients fetch (again) after login.
            if sess is not None:
                return (*ok({"csrf_token": sess["csrf_token"]}), None)
            return (*err("unauthenticated", 401), None)
        if path == "/api/auth/register" and method == "POST":
            return (*self._register(), None)
        if path == "/api/auth/captcha" and method == "GET":
            # Self-hosted signup CAPTCHA (captcha.py): public, no auth,
            # no CSRF (GET). type=image|math via ?type=.
            ctype = "math" if (query.get("type") or ["image"])[0] == "math" else "image"
            return (*ok(captcha.create_challenge(ctype)), None)
        if path == "/api/auth/login" and method == "POST":
            return (*self._login(), None)
        if path == "/api/auth/verify" and method == "POST":
            return (*self._verify_code(), None)
        if path == "/api/auth/verify/resend" and method == "POST":
            return (*self._resend_code(), None)
        if path == "/api/auth/login-picture" and method == "POST":
            return (*self._login_picture(), None)
        if path == "/api/auth/picture-password" and method in ("GET", "POST", "DELETE"):
            if user is None:
                return (*err("unauthenticated", 401), None)
            return (*self._picture_password(user, method), None)
        if path == "/api/auth/smtp-sender" and method in ("GET", "PUT", "DELETE"):
            if user is None:
                return (*err("unauthenticated", 401), None)
            return (*self._smtp_sender(user, method), None)
        if path == "/api/auth/smtp-sender/test" and method == "POST":
            if user is None:
                return (*err("unauthenticated", 401), None)
            return (*self._smtp_sender_test(user), None)
        if path == "/api/auth/logout" and method == "POST":
            return (*self._logout(user), None)
        if path == "/api/auth/me" and method == "GET":
            if user is None:
                return (*err("unauthenticated", 401), None)
            return (*ok({"user": user}), None)

        # all remaining API routes require auth
        if user is None:
            return (*err("unauthenticated", 401), None)

        # ---------------- profile / users ----------------
        if path == "/api/profile" and method == "GET":
            return (*ok({"user": user, **{k: user[k] for k in (
                "id", "name", "email", "bio", "photo_url", "cover_url", "cover_urls",
                "hometown", "current_city", "school", "college", "university",
                "workplace", "relationship_status", "hobbies",
                "lang", "location_enabled", "theme") if k in user}}), None)
        if path == "/api/profile" and method == "PUT":
            return (*self._update_profile(user), None)
        if path == "/api/profile/photo" and method == "POST":
            return (*self._upload_profile_media(user, "photo_url", "photo"), None)
        if path == "/api/profile/cover" and method == "POST":
            return (*self._upload_cover_slot(user), None)
        if len(seg) == 4 and seg[0] == "api" and seg[1] == "profile" and seg[2] == "cover" and method == "DELETE":
            return (*self._delete_cover_slot(user, seg[3]), None)
        if path == "/api/users/search" and method == "GET":
            return (*self._search_users(user, query), None)
        if len(seg) == 3 and seg[0] == "api" and seg[1] == "users" and method == "GET":
            return (*self._public_user(user, seg[2]), None)
        if path == "/api/users/block" and method == "POST":
            return (*self._block_user(user), None)
        if path == "/api/report" and method == "POST":
            return (*self._report(user), None)

        # ---------------- feed / posts ----------------
        if path == "/api/feed" and method == "GET":
            return (*self._feed(user, query), None)
        if path == "/api/posts" and method == "POST":
            return (*self._create_post(user), None)
        if path == "/api/saved" and method == "GET":
            return (*self._saved(user), None)
        if len(seg) == 3 and seg[0] == "api" and seg[1] == "posts" and method in ("PUT", "DELETE"):
            return (*self._edit_post(user, seg[2], method), None)
        if len(seg) == 4 and seg[0] == "api" and seg[1] == "posts" and seg[3] == "like":
            return (*self._like_post(user, seg[2], method), None)
        if path == "/api/reactions" and method in ("GET", "POST", "DELETE"):
            return (*self._reactions(user, method, query), None)
        if len(seg) == 4 and seg[0] == "api" and seg[1] == "posts" and seg[3] == "comments":
            return (*self._comments(user, seg[2], method), None)
        if len(seg) == 4 and seg[0] == "api" and seg[1] == "posts" and seg[3] == "save":
            return (*self._save_post(user, seg[2], method), None)

        # ---------------- friends ----------------
        if path == "/api/friends/request" and method == "POST":
            return (*self._friend_request(user, "request"), None)
        if path == "/api/friends/accept" and method == "POST":
            return (*self._friend_request(user, "accept"), None)
        if path == "/api/friends/reject" and method == "POST":
            return (*self._friend_request(user, "reject"), None)
        if path == "/api/friends" and method == "GET":
            return (*self._friends_list(user), None)
        if path == "/api/friends/requests" and method == "GET":
            return (*self._friend_requests(user), None)

        # ---------------- groups ----------------
        if path == "/api/groups" and method == "POST":
            return (*self._create_group(user), None)
        if path == "/api/groups" and method == "GET":
            return (*self._list_groups(user), None)
        if len(seg) == 4 and seg[0] == "api" and seg[1] == "groups" and seg[3] in ("join", "leave") and method == "POST":
            return (*self._group_join_leave(user, seg[2], seg[3]), None)
        if len(seg) == 4 and seg[0] == "api" and seg[1] == "groups" and seg[3] == "posts":
            return (*self._group_posts(user, seg[2], method), None)

        # ---------------- messages ----------------
        if path == "/api/conversations" and method == "GET":
            return (*self._conversations(user), None)
        if path == "/api/messages" and method == "GET":
            return (*self._get_messages(user, query), None)
        if path == "/api/messages" and method == "POST":
            return (*self._send_message(user), None)

        # ---------------- videos ----------------
        if path == "/api/videos" and method == "POST":
            return (*self._upload_video(user), None)
        if path == "/api/videos" and method == "GET":
            return (*self._list_videos(user), None)
        if len(seg) == 4 and seg[0] == "api" and seg[1] == "videos" and seg[3] == "file" and method == "GET":
            return self._video_file(user, seg[2])
        if len(seg) == 3 and seg[0] == "api" and seg[1] == "videos" and method == "DELETE":
            return (*self._delete_video(user, seg[2]), None)

        # ---------------- AI ----------------
        if path == "/api/ai/chat" and method == "POST":
            return (*self._ai_chat(user), None)
        if path == "/api/ai/upload" and method == "POST":
            return (*self._ai_upload(user), None)
        if len(seg) == 4 and seg[0] == "api" and seg[1] == "ai" \
                and seg[2] == "document" and method == "GET":
            return self._ai_document(user, seg[3], query)
        if path == "/api/ai/approve" and method == "POST":
            return (*self._ai_approve(user, approve=True), None)
        if path == "/api/ai/reject" and method == "POST":
            return (*self._ai_approve(user, approve=False), None)
        if path == "/api/ai/history" and method == "GET":
            return (*self._ai_history(user), None)
        if path == "/api/ai/history" and method == "DELETE":
            return (*self._ai_history_clear(user), None)
        if len(seg) == 4 and seg[0] == "api" and seg[1] == "ai" and seg[2] == "history" and method == "DELETE":
            return (*self._ai_history_delete(user, seg[3]), None)

        # ---------------- notifications (2026-12-06) ----------------
        # In-app feed for the bell badge + Notification section. The
        # teacher-assignment pipeline writes kind=assignment_ready
        # here when a draft is ready; the frontend deep-links via
        # ref_token to the Email approval-queue item.
        if path == "/api/notifications" and method == "GET":
            return (*self._notifications_list(user), None)
        if path == "/api/notifications/read" and method == "POST":
            return (*self._notifications_read(user), None)

        # ---------------- dashboard / settings / audit ----------------
        if path == "/api/dashboard" and method == "GET":
            return (*self._dashboard(user), None)
        if path == "/api/settings" and method == "PUT":
            return (*self._update_settings(user), None)
        if path == "/api/audit" and method == "GET":
            return (*self._audit_list(user), None)
        if path == "/api/export" and method == "GET":
            return self._export(user)
        if path == "/api/account" and method == "DELETE":
            return (*self._delete_account(user), None)

        # ---------------- reminders / expenses ----------------
        if path == "/api/reminders" and method == "GET":
            return (*self._list_reminders(user), None)
        if path == "/api/reminders" and method == "POST":
            return (*self._create_reminder(user), None)
        if len(seg) == 4 and seg[0] == "api" and seg[1] == "reminders" and seg[3] == "done" and method == "POST":
            return (*self._reminder_done(user, seg[2]), None)
        if len(seg) == 3 and seg[0] == "api" and seg[1] == "reminders" and method == "DELETE":
            return (*self._delete_reminder(user, seg[2]), None)
        if path == "/api/reminders/check-due" and method == "POST":
            return (*self._reminders_check_due(user), None)
        if path == "/api/deadlines/check-due" and method == "POST":
            return (*self._deadlines_check_due(user), None)
        if path == "/api/bills/check-due" and method == "POST":
            return (*self._bills_check_due(user), None)
        if path == "/api/expenses" and method == "GET":
            return (*self._list_expenses(user), None)
        if path == "/api/expenses" and method == "POST":
            return (*self._create_expense(user), None)
        if path == "/api/expenses/total" and method == "GET":
            return (*self._expense_total(user, query), None)

        # ---------------- scheduler (v3) ----------------
        # Background jobs run while the server runs (see scheduler.py).
        # Outward effects were approved by the user at scheduling time,
        # or only create a preview/notification for later approval.
        if path == "/api/scheduler/jobs" and method == "GET":
            return (*self._scheduler_jobs_list(user), None)
        if path == "/api/scheduler/jobs" and method == "POST":
            return (*self._scheduler_job_create(user), None)
        if len(seg) == 4 and seg[0] == "api" and seg[1] == "scheduler" \
                and seg[2] == "jobs" and method == "DELETE":
            return (*self._scheduler_job_delete(user, seg[3]), None)
        if path == "/api/auth/login-history" and method == "GET":
            return (*self._login_history(user), None)

        # ---------------- email connect + automation (v3.1.2) ----------------
        # Real mailboxes via IMAP/SMTP (see email_connect.py). Sending is
        # preview-gated: /api/email/create-send-preview makes an
        # ai_previews row (kind=email_send) and only /api/ai/approve sends.
        if path.startswith("/api/email/"):
            import email_connect
            return (*email_connect.dispatch(self, method, path, user, query), None)

        # ---------------- BLC connect (2026-12-08) ----------------
        # DIU Moodle (elearn.daffodilvarsity.edu.bd) via the user's own
        # username/password web login (see blc_connect.py). No token.
        # Polling never posts; the only outward action is an approved
        # blc_forum_reply preview executed in _execute_preview below.
        if path.startswith("/api/blc/"):
            import blc_connect
            return (*blc_connect.dispatch(self, method, path, user, query), None)

        # ---------------- v2 modules ----------------
        if path.startswith("/api/v2"):
            res = modules.dispatch(self, method, path, user, query)
            if res is not None:
                status, payload, extra = res
                return status, payload, extra

        return (*err("not found", 404), None)

    # ============================================================ auth
    # ---- AIVERSE auth helpers ----
    def _start_session(self, conn, uid):
        """Create a session, set the cookie, return the CSRF token.
        Caller commits."""
        token = secrets.token_urlsafe(32)
        csrf = secrets.token_urlsafe(32)
        conn.execute(
            "INSERT INTO sessions (token_hash, user_id, csrf_token, expires_at) "
            "VALUES (?, ?, ?, ?)",
            (db.hash_token(token), uid, csrf, iso(utcnow() + SESSION_TTL)))
        self._set_session_cookie(token)
        return csrf

    def _user_by_identifier(self, conn, body):
        kind, value = identifier_from_body(body)
        if kind is None:
            return None, None, None
        row = conn.execute(
            "SELECT * FROM users WHERE %s=?" % kind, (value,)).fetchone()
        if row is None and kind == "email":
            _norm = identity_validation.normalize_email(value)
            if _norm.endswith("@gmail.com"):
                for _r in conn.execute(
                        "SELECT * FROM users WHERE email IS NOT NULL"):
                    if identity_validation.normalize_email(
                            _r["email"]) == _norm:
                        row = _r
                        break
        return row, kind, value

    def _unverified_error(self, row, identifier):
        return 403, {"ok": False,
                     "error": "account not verified yet — enter the "
                              "verification code to activate it",
                     "needs_verification": True,
                     "identifier": identifier}

    def _login_rate_limited(self, conn, key):
        fails = conn.execute(
            "SELECT COUNT(*) AS n FROM login_attempts WHERE email=? AND success=0 "
            "AND created_at >= datetime('now', '-15 minutes')", (key,)).fetchone()["n"]
        return fails >= 5

    def _record_login(self, conn, key, row, success):
        conn.execute(
            "INSERT INTO login_attempts (email, ip, success) VALUES (?, ?, ?)",
            (key, self._client_ip(), 1 if success else 0))
        if row is not None:
            conn.execute(
                "INSERT INTO login_history (user_id, ip, user_agent, success) "
                "VALUES (?, ?, ?, ?)",
                (row["id"], self._client_ip(),
                 (self.headers.get("User-Agent") or "")[:300],
                 1 if success else 0))

    def _register(self):
        body = self._json_body()
        # Legacy test shape {name,email,password}: accepted ONLY in
        # CAPTCHA_TEST_MODE so the existing suites keep working
        # (same precedent as the captcha bypass). Production always
        # requires the full AIVERSE shape + verification.
        legacy = captcha.TEST_MODE and "first_name" not in body \
            and "last_name" not in body
        if legacy:
            name = clean_str(body.get("name"), 100, required=True, name="name")
            parts = name.split()
            first_name = parts[0]
            middle_name = ""
            last_name = " ".join(parts[1:]) or parts[0]
            email = clean_str(body.get("email"), 200, required=True,
                              name="email").lower()
            phone = None
            age = gender = None
        else:
            first_name = clean_str(body.get("first_name"), 60, required=True,
                                   name="first_name")
            middle_name = clean_str(body.get("middle_name"), 60,
                                    name="middle_name") or ""
            last_name = clean_str(body.get("last_name"), 60, required=True,
                                  name="last_name")
            name = " ".join(p for p in (first_name, middle_name, last_name) if p)
            email_raw = clean_str(body.get("email"), 200, name="email")
            email = email_raw.lower() if email_raw else None
            phone_raw = clean_str(body.get("phone"), 32, name="phone")
            phone = normalize_phone(phone_raw) if phone_raw else None
            if phone_raw and phone is None:
                raise ValueError("invalid phone number")
            if not email and not phone:
                raise ValueError("email or phone is required")
            _lang0 = body.get("lang") or "bn"
            _name_ok, _name_err = identity_validation.validate_real_name(
                first_name, middle_name, last_name, _lang0)
            if not _name_ok:
                raise ValueError(_name_err)
            if email:
                _em_ok, _em_err = \
                    identity_validation.validate_registration_email(
                        email, _lang0)
                if not _em_ok:
                    raise ValueError(_em_err)
            if body.get("age") is None:
                raise ValueError("age is required")
            age = clean_int(body.get("age"), name="age")
            if not (AGE_MIN <= age <= AGE_MAX):
                raise ValueError("age must be between %d and %d"
                                 % (AGE_MIN, AGE_MAX))
            gender = body.get("gender")
            if gender not in GENDERS:
                raise ValueError("gender must be male, female or other")
        lang = body.get("lang") or "bn"
        if lang not in ALLOWED_LANGS:
            raise ValueError("lang must be 'bn' or 'en'")
        if legacy and not valid_email(email):
            raise ValueError("invalid email")
        auth_mode = body.get("auth_mode") or "password"
        if auth_mode not in AUTH_MODES:
            raise ValueError("auth_mode must be password, picture or both")
        password = body.get("password")
        if auth_mode in ("password", "both"):
            if not isinstance(password, str) or len(password) < 8:
                raise ValueError("password must be at least 8 characters")
            if len(password) > 200:
                raise ValueError("password is too long")
        fingerprints = None
        if auth_mode in ("picture", "both"):
            fingerprints = picture_password.analyse_all(body.get("pictures"))
        # Self-hosted signup CAPTCHA (captcha.py): unchanged rules.
        cap_id = body.get("captcha_id")
        cap_ans = body.get("captcha_answer")
        if not (captcha.TEST_MODE and not cap_id and not cap_ans):
            cap_ok, cap_err = captcha.verify(cap_id, cap_ans)
            if not cap_ok:
                return err(cap_err, 400)
        conn = db.get_conn()
        try:
            if email:
                _norm = identity_validation.normalize_email(email)
                _dup = conn.execute(
                    "SELECT 1 FROM users WHERE email=?", (email,)).fetchone()
                if not _dup and _norm.endswith("@gmail.com"):
                    for _r in conn.execute(
                            "SELECT email FROM users WHERE email IS NOT NULL"):
                        if identity_validation.normalize_email(
                                _r["email"]) == _norm:
                            _dup = _r
                            break
                if _dup:
                    return err("email already registered", 409)
            if phone and conn.execute(
                    "SELECT 1 FROM users WHERE phone=?", (phone,)).fetchone():
                return err("phone already registered", 409)
            phash = salt = None
            if auth_mode in ("password", "both"):
                phash, salt = db.hash_password(password)
            cur = conn.execute(
                "INSERT INTO users (name, first_name, middle_name, last_name, "
                "email, phone, age, gender, is_verified, verified_at, "
                "auth_mode, password_hash, salt, lang) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (name, first_name, middle_name, last_name, email, phone,
                 age, gender, 1 if legacy else 0,
                 iso(utcnow()) if legacy else None,
                 auth_mode, phash, salt, lang))
            uid = cur.lastrowid
            if fingerprints:
                picture_password.store(conn, uid, fingerprints)
            db.audit(conn, uid, "register", "account created")
            row = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
            if legacy:
                # Test-mode legacy path: logged in immediately, as before.
                csrf = self._start_session(conn, uid)
                conn.commit()
                return ok({"user": db.full_user(row), "csrf_token": csrf}, 201)
            delivery = verification.issue(conn, uid, email)
            conn.commit()
            payload = {"user": db.full_user(row),
                       "needs_verification": True,
                       "identifier": email or phone}
            payload.update(delivery)
            return ok(payload, 201)
        finally:
            conn.close()

    def _verify_code(self):
        body = self._json_body()
        conn = db.get_conn()
        try:
            row, kind, value = self._user_by_identifier(conn, body)
            if row is None:
                return err("no account found for that email or phone", 404)
            if row["is_verified"]:
                return err("account is already verified", 409)
            status, attempts_left = verification.check(
                conn, row["id"], body.get("code"))
            if status == "ok":
                conn.execute(
                    "UPDATE users SET is_verified=1, verified_at=? WHERE id=?",
                    (iso(utcnow()), row["id"]))
                db.audit(conn, row["id"], "verify", "account verified")
                csrf = self._start_session(conn, row["id"])
                conn.commit()
                fresh = conn.execute("SELECT * FROM users WHERE id=?",
                                     (row["id"],)).fetchone()
                return ok({"user": db.full_user(fresh), "csrf_token": csrf})
            conn.commit()
            if status == "expired":
                return 410, {"ok": False,
                             "error": "verification code expired — "
                                      "request a new one",
                             "needs_verification": True, "identifier": value}
            if status == "too_many":
                return 429, {"ok": False,
                             "error": "too many wrong codes — request a "
                                      "new verification code",
                             "needs_verification": True, "identifier": value}
            if status == "none":
                return 410, {"ok": False,
                             "error": "no active verification code — "
                                      "request a new one",
                             "needs_verification": True, "identifier": value}
            return 400, {"ok": False, "error": "wrong verification code",
                         "attempts_left": attempts_left,
                         "needs_verification": True, "identifier": value}
        finally:
            conn.close()

    def _resend_code(self):
        body = self._json_body()
        conn = db.get_conn()
        try:
            row, kind, value = self._user_by_identifier(conn, body)
            if row is None:
                return err("no account found for that email or phone", 404)
            if row["is_verified"]:
                return err("account is already verified", 409)
            cooldown = verification.resend_cooldown_left(conn, row["id"])
            if cooldown > 0:
                return 429, {"ok": False,
                             "error": "please wait before requesting "
                                      "another code",
                             "retry_after": cooldown}
            delivery = verification.issue(conn, row["id"], row["email"])
            conn.commit()
            payload = {"needs_verification": True, "identifier": value}
            payload.update(delivery)
            return ok(payload)
        finally:
            conn.close()

    def _login(self):
        body = self._json_body()
        password = body.get("password") or ""
        if not isinstance(password, str):
            password = ""
        conn = db.get_conn()
        try:
            row, kind, value = self._user_by_identifier(conn, body)
            if kind is None:
                raise ValueError("email or phone is required")
            # v3: persistent (SQLite-backed) rate limiting.
            if self._login_rate_limited(conn, value):
                return err("too many failed login attempts, try again later", 429)
            if row is None or not db.verify_password(
                    password, row["password_hash"], row["salt"]):
                self._record_login(conn, value, row, False)
                conn.commit()
                if row is not None and row["auth_mode"] == "picture":
                    return 401, {"ok": False,
                                 "error": "this account uses a picture "
                                          "password — log in with your pictures",
                                 "auth_mode": "picture"}
                return err("invalid email/phone or password", 401)
            if not row["is_verified"]:
                return self._unverified_error(row, value)
            self._record_login(conn, value, row, True)
            csrf = self._start_session(conn, row["id"])
            db.audit(conn, row["id"], "login", "")
            conn.commit()
            return ok({"user": db.full_user(row), "csrf_token": csrf})
        finally:
            conn.close()

    def _login_picture(self):
        body = self._json_body()
        fingerprints = picture_password.analyse_all(body.get("pictures"))
        conn = db.get_conn()
        try:
            row, kind, value = self._user_by_identifier(conn, body)
            if kind is None:
                raise ValueError("email or phone is required")
            key = "pic:" + value
            ip_fails = conn.execute(
                "SELECT COUNT(*) AS n FROM login_attempts WHERE ip=? "
                "AND email LIKE 'pic:%' AND success=0 "
                "AND created_at >= datetime('now', '-15 minutes')",
                (self._client_ip(),)).fetchone()["n"]
            if self._login_rate_limited(conn, key) or ip_fails >= 20:
                return err("too many failed picture login attempts, "
                           "try again later", 429)
            stored = picture_password.load(conn, row["id"]) if row else []
            if row is None or not picture_password.matches(fingerprints, stored):
                self._record_login(conn, key, row, False)
                conn.commit()
                return err("pictures do not match this account", 401)
            if not row["is_verified"]:
                return self._unverified_error(row, value)
            self._record_login(conn, key, row, True)
            csrf = self._start_session(conn, row["id"])
            db.audit(conn, row["id"], "login_picture", "")
            conn.commit()
            return ok({"user": db.full_user(row), "csrf_token": csrf})
        finally:
            conn.close()

    def _picture_password(self, user, method):
        conn = db.get_conn()
        try:
            row = conn.execute(
                "SELECT auth_mode, password_hash FROM users WHERE id=?",
                (user["id"],)).fetchone()
            if method == "GET":
                return ok(picture_password.public_status(
                    conn, user["id"], row["auth_mode"]))
            if method == "DELETE":
                if not row["password_hash"]:
                    return err("picture-only account: set a password "
                               "before removing your pictures")
                conn.execute("DELETE FROM picture_passwords WHERE user_id=?",
                             (user["id"],))
                conn.execute(
                    "UPDATE users SET auth_mode='password' WHERE id=?",
                    (user["id"],))
                db.audit(conn, user["id"], "picture_password_remove", "")
                conn.commit()
                return ok({"auth_mode": "password", "picture_count": 0})
            body = self._json_body()
            fingerprints = picture_password.analyse_all(body.get("pictures"))
            picture_password.store(conn, user["id"], fingerprints)
            mode = "both" if row["password_hash"] else "picture"
            conn.execute("UPDATE users SET auth_mode=? WHERE id=?",
                         (mode, user["id"]))
            db.audit(conn, user["id"], "picture_password_set",
                     "%d picture(s)" % len(fingerprints))
            conn.commit()
            return ok({"auth_mode": mode,
                       "picture_count": len(fingerprints)})
        finally:
            conn.close()

    def _smtp_sender(self, user, method):
        """Operator SMTP sender for verification email. The password
        is stored encrypted and NEVER returned (write-only)."""
        conn = db.get_conn()
        try:
            if method == "GET":
                return ok(verification.public_sender_status(conn))
            if method == "DELETE":
                verification.clear_sender_config(conn)
                conn.commit()
                return ok(verification.public_sender_status(conn))
            body = self._json_body()
            host = clean_str(body.get("host"), 200, required=True, name="host")
            sender = clean_str(body.get("from"), 200, required=True, name="from")
            if not valid_email(sender):
                raise ValueError("from must be a valid email")
            smtp_user = clean_str(body.get("user"), 200, name="user") or ""
            port = clean_int(body.get("port") or 587, name="port")
            if not (1 <= port <= 65535):
                raise ValueError("port out of range")
            password = body.get("password")
            if password is not None and not isinstance(password, str):
                raise ValueError("password must be a string")
            tls = body.get("tls", True)
            if not isinstance(tls, bool):
                raise ValueError("tls must be true/false")
            verification.save_sender_config(
                conn, host, port, smtp_user, password or None, sender, tls)
            db.audit(conn, user["id"], "smtp_sender_config",
                     "host=%s from=%s" % (host, sender))
            conn.commit()
            return ok(verification.public_sender_status(conn))
        finally:
            conn.close()

    def _smtp_sender_test(self, user):
        body = self._json_body()
        to_addr = clean_str(body.get("to"), 200, required=True, name="to")
        if not valid_email(to_addr):
            raise ValueError("to must be a valid email")
        conn = db.get_conn()
        try:
            cfg = verification.sender_config(conn)
        finally:
            conn.close()
        if cfg is None:
            return err("no SMTP sender configured yet", 400)
        try:
            verification.send_email(
                cfg, to_addr, "AIVERSE test email",
                "This is a test email from AIVERSE. Your verification-code "
                "sender is working.\n")
        except Exception as e:
            return err("test email failed: %s" % type(e).__name__, 502)
        return ok({"sent": True, "to": to_addr})

    def _logout(self, user):
        token = self._cookies().get("session")
        conn = db.get_conn()
        try:
            if token:
                conn.execute("DELETE FROM sessions WHERE token_hash=?", (db.hash_token(token),))
                conn.commit()
        finally:
            conn.close()
        self._pending_cookie = "session=; HttpOnly; Path=/; SameSite=Lax; Max-Age=0"
        return ok({})

    # ============================================================ profile/users
    def _update_profile(self, user):
        body = self._json_body()
        updates, params = [], []
        if "name" in body:
            updates.append("name=?")
            params.append(clean_str(body["name"], 100, required=True, name="name"))
        if "bio" in body:
            updates.append("bio=?")
            params.append(clean_str(body["bio"], 500, name="bio") or "")
        # Facebook-style profile details (all optional free text).
        for _f, _n in (("hometown", 120), ("current_city", 120), ("school", 120),
                       ("college", 120), ("university", 120), ("workplace", 120),
                       ("relationship_status", 120), ("hobbies", 500)):
            if _f in body:
                updates.append("%s=?" % _f)
                params.append(clean_str(body[_f], _n, name=_f) or "")
        if "lang" in body:
            if body["lang"] not in ALLOWED_LANGS:
                raise ValueError("lang must be 'bn' or 'en'")
            updates.append("lang=?")
            params.append(body["lang"])
        if "location_enabled" in body:
            if not isinstance(body["location_enabled"], bool):
                raise ValueError("location_enabled must be true/false")
            updates.append("location_enabled=?")
            params.append(1 if body["location_enabled"] else 0)
        if "theme" in body:
            if body["theme"] not in ALLOWED_THEMES:
                raise ValueError("theme must be 'light' or 'dark'")
            updates.append("theme=?")
            params.append(body["theme"])
        if not updates:
            return err("nothing to update")
        params.append(user["id"])
        conn = db.get_conn()
        try:
            conn.execute("UPDATE users SET %s WHERE id=?" % ", ".join(updates), params)
            conn.commit()
            row = conn.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone()
            return ok({"user": db.full_user(row)})
        finally:
            conn.close()

    def _update_settings(self, user):
        return self._update_profile(user)

    def _upload_profile_media(self, user, column, kind):
        ctype = self.headers.get("Content-Type") or ""
        if "multipart/form-data" not in ctype:
            raise ValueError("multipart form-data required")
        fields, files = parse_multipart(self._read_body(), ctype)
        if "file" not in files:
            raise ValueError("file field is required")
        filename, data = files["file"]
        if len(data) > MAX_IMAGE:
            return err("image must be <= 5MB", 413)
        ext = image_ext_for(data, filename)
        if not ext:
            return err("invalid image (png/jpeg/gif/webp only)", 400)
        url, _p = save_upload(data, ext)
        conn = db.get_conn()
        try:
            old = conn.execute("SELECT %s FROM users WHERE id=?" % column, (user["id"],)).fetchone()
            conn.execute("UPDATE users SET %s=? WHERE id=?" % column, (url, user["id"]))
            conn.commit()
            if old and old[0]:
                delete_upload_file(old[0])
            return ok({("photo_url" if kind == "photo" else "cover_url"): url})
        finally:
            conn.close()

    def _upload_cover_slot(self, user):
        """Upload one cover photo into a slot (1..3) of the user's cover
        slideshow. `slot` comes as a multipart field; no slot = 1, so the
        legacy single-cover upload replaces slot 1 and keeps slots 2-3.
        A slot past the end appends at the next free slot (the actual slot
        is reported back). cover_url is always kept in sync with slot 1."""
        import json as _json
        ctype = self.headers.get("Content-Type") or ""
        if "multipart/form-data" not in ctype:
            raise ValueError("multipart form-data required")
        fields, files = parse_multipart(self._read_body(), ctype)
        if "file" not in files:
            raise ValueError("file field is required")
        try:
            slot = int(str(fields.get("slot") or "1").strip())
        except ValueError:
            raise ValueError("slot must be 1, 2 or 3")
        if slot < 1 or slot > db.MAX_COVERS:
            raise ValueError("slot must be 1, 2 or 3")
        filename, data = files["file"]
        if len(data) > MAX_IMAGE:
            return err("image must be <= 5MB", 413)
        ext = image_ext_for(data, filename)
        if not ext:
            return err("invalid image (png/jpeg/gif/webp only)", 400)
        url, _p = save_upload(data, ext)
        conn = db.get_conn()
        try:
            row = conn.execute(
                "SELECT cover_url, cover_urls FROM users WHERE id=?",
                (user["id"],)).fetchone()
            covers = db.cover_list(row)
            old_url = None
            if slot <= len(covers):
                old_url = covers[slot - 1]
                covers[slot - 1] = url
            else:
                # Append at the next free slot (fills a gap instead of
                # leaving an empty slot in the middle).
                slot = len(covers) + 1
                covers.append(url)
            conn.execute(
                "UPDATE users SET cover_urls=?, cover_url=? WHERE id=?",
                (_json.dumps(covers), covers[0], user["id"]))
            conn.commit()
            if old_url:
                delete_upload_file(old_url)
            return ok({"cover_urls": covers, "cover_url": covers[0],
                       "slot": slot})
        finally:
            conn.close()

    def _delete_cover_slot(self, user, slot_raw):
        """Remove one slot of the caller's cover slideshow. Only the
        caller's own rows are ever touched (the user comes from the
        session, never from the request)."""
        import json as _json
        try:
            slot = clean_int(slot_raw, "slot")
        except ValueError:
            return err("invalid slot", 404)
        if slot < 1 or slot > db.MAX_COVERS:
            return err("invalid slot", 404)
        conn = db.get_conn()
        try:
            row = conn.execute(
                "SELECT cover_url, cover_urls FROM users WHERE id=?",
                (user["id"],)).fetchone()
            covers = db.cover_list(row)
            if slot > len(covers):
                return err("cover slot not found", 404)
            old_url = covers.pop(slot - 1)
            conn.execute(
                "UPDATE users SET cover_urls=?, cover_url=? WHERE id=?",
                (_json.dumps(covers), covers[0] if covers else None,
                 user["id"]))
            conn.commit()
            if old_url:
                delete_upload_file(old_url)
            return ok({"cover_urls": covers,
                       "cover_url": covers[0] if covers else None})
        finally:
            conn.close()

    def _search_users(self, user, query):
        q = (query.get("q") or [""])[0].strip()
        if len(q) > 100:
            raise ValueError("search query too long")
        conn = db.get_conn()
        try:
            rows = conn.execute(
                "SELECT id, name, photo_url FROM users WHERE name LIKE ? "
                "AND id NOT IN (SELECT blocked_id FROM blocks WHERE blocker_id=?) "
                "AND id NOT IN (SELECT blocker_id FROM blocks WHERE blocked_id=?) "
                "ORDER BY name LIMIT 20",
                ("%" + q + "%", user["id"], user["id"])).fetchall()
            return ok({"users": db.rows_to_dicts(rows)})
        finally:
            conn.close()

    def _public_user(self, user, uid_raw):
        try:
            uid = clean_int(uid_raw, "user id")
        except ValueError:
            return err("invalid user id", 404)
        conn = db.get_conn()
        try:
            if db.is_blocked(conn, user["id"], uid):
                return err("user not found", 404)
            row = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
            if row is None:
                return err("user not found", 404)
            return ok({"user": db.public_user(row)})
        finally:
            conn.close()

    def _block_user(self, user):
        body = self._json_body()
        target = clean_int(body.get("user_id"), "user_id")
        if target == user["id"]:
            raise ValueError("cannot block yourself")
        conn = db.get_conn()
        try:
            if not conn.execute("SELECT 1 FROM users WHERE id=?", (target,)).fetchone():
                return err("user not found", 404)
            conn.execute("INSERT OR IGNORE INTO blocks (blocker_id, blocked_id) VALUES (?, ?)",
                         (user["id"], target))
            conn.execute("DELETE FROM friends WHERE (user_id=? AND friend_id=?) "
                         "OR (user_id=? AND friend_id=?)",
                         (user["id"], target, target, user["id"]))
            db.audit(conn, user["id"], "block_user", "blocked user %d" % target)
            conn.commit()
            return ok({})
        finally:
            conn.close()

    def _report(self, user):
        body = self._json_body()
        rtype = clean_str(body.get("type"), 30, required=True, name="type")
        target_type = clean_str(body.get("target_type"), 30, required=True, name="target_type")
        target_id = clean_int(body.get("target_id"), "target_id")
        reason = clean_str(body.get("reason"), 1000, name="reason") or ""
        if rtype not in REPORT_TYPES:
            raise ValueError("invalid report type")
        if target_type not in REPORT_TARGETS:
            raise ValueError("invalid target_type")
        conn = db.get_conn()
        try:
            conn.execute(
                "INSERT INTO reports (reporter_id, type, target_type, target_id, reason) "
                "VALUES (?, ?, ?, ?, ?)", (user["id"], rtype, target_type, target_id, reason))
            db.audit(conn, user["id"], "report", "%s %s %d" % (rtype, target_type, target_id))
            conn.commit()
            return ok({}, 201)
        finally:
            conn.close()

    # ============================================================ posts/feed
    def _friends_subquery(self):
        return ("SELECT CASE WHEN user_id=? THEN friend_id ELSE user_id END "
                "FROM friends WHERE status='accepted' AND (user_id=? OR friend_id=?)")

    # ============================================================ reactions
    # Six reactions (v3.1.2) on posts, videos and photos. Photos are
    # posts with an image_url — there is no separate photos table, so
    # item_type 'photo' is the same post row, addressed as a photo.
    # Only aggregate counts + the caller's own reaction are ever
    # returned; nobody else's individual choice is exposed.
    def _reaction_summary(self, conn, item_type, item_id, user_id):
        counts = {r: 0 for r in REACTIONS}
        for row in conn.execute(
                "SELECT reaction, COUNT(*) AS c FROM reactions "
                "WHERE item_type=? AND item_id=? GROUP BY reaction",
                (item_type, item_id)).fetchall():
            if row["reaction"] in counts:
                counts[row["reaction"]] = row["c"]
        mine = conn.execute(
            "SELECT reaction FROM reactions WHERE item_type=? AND item_id=? AND user_id=?",
            (item_type, item_id, user_id)).fetchone()
        return {"counts": counts, "total": sum(counts.values()),
                "my_reaction": mine["reaction"] if mine else None}

    def _item_visible(self, conn, item_type, item_id, user_id):
        """(visible, exists) for a reactable item. Invisible items are
        reported as not-existing so a private item's existence never leaks."""
        if item_type in ("post", "photo"):
            sql = "SELECT * FROM posts WHERE id=?"
            if item_type == "photo":
                sql += " AND image_url IS NOT NULL"
            row = conn.execute(sql, (item_id,)).fetchone()
            if row is None:
                return False, False
            return self._post_visible(conn, row, user_id), True
        if item_type == "video":
            row = conn.execute("SELECT * FROM videos WHERE id=?", (item_id,)).fetchone()
            if row is None:
                return False, False
            return (row["user_id"] == user_id
                    or db.are_friends(conn, user_id, row["user_id"])), True
        return False, False

    def _sync_like_row(self, conn, post_id, user_id, liked):
        """Keep the legacy `likes` table in step with the 'like'
        reaction so the old like count and the reaction count can never
        disagree (analytics in mod_content still reads `likes`)."""
        if liked:
            conn.execute("INSERT OR IGNORE INTO likes (post_id, user_id) VALUES (?, ?)",
                         (post_id, user_id))
        else:
            conn.execute("DELETE FROM likes WHERE post_id=? AND user_id=?",
                         (post_id, user_id))

    def _set_reaction(self, conn, item_type, item_id, user_id, reaction):
        """Set (replacing any previous) reaction; one per user per item."""
        conn.execute("DELETE FROM reactions WHERE item_type=? AND item_id=? AND user_id=?",
                     (item_type, item_id, user_id))
        conn.execute(
            "INSERT INTO reactions (item_type, item_id, user_id, reaction) VALUES (?, ?, ?, ?)",
            (item_type, item_id, user_id, reaction))
        if item_type in ("post", "photo"):
            self._sync_like_row(conn, item_id, user_id, reaction == "like")

    def _remove_reaction(self, conn, item_type, item_id, user_id):
        cur = conn.execute(
            "SELECT reaction FROM reactions WHERE item_type=? AND item_id=? AND user_id=?",
            (item_type, item_id, user_id)).fetchone()
        if cur is None:
            return
        conn.execute("DELETE FROM reactions WHERE item_type=? AND item_id=? AND user_id=?",
                     (item_type, item_id, user_id))
        if item_type in ("post", "photo") and cur["reaction"] == "like":
            self._sync_like_row(conn, item_id, user_id, False)

    def _reactions(self, user, method, query):
        if method == "GET":
            item_type = (query.get("item_type") or [""])[0]
            item_id_raw = (query.get("item_id") or [""])[0]
        else:
            body = self._json_body() if method == "POST" else {}
            if method == "DELETE":
                item_type = (query.get("item_type") or [""])[0]
                item_id_raw = (query.get("item_id") or [""])[0]
            else:
                item_type = body.get("item_type") or ""
                item_id_raw = body.get("item_id")
        if item_type not in REACTION_ITEMS:
            return err("item_type must be post, video or photo", 400)
        try:
            item_id = clean_int(item_id_raw, "item_id")
        except ValueError:
            return err("invalid item_id", 400)
        conn = db.get_conn()
        try:
            visible, exists = self._item_visible(conn, item_type, item_id, user["id"])
            if not exists or not visible:
                return err("item not found", 404)
            if method == "GET":
                return ok({"reactions": self._reaction_summary(
                    conn, item_type, item_id, user["id"])})
            if method == "DELETE":
                self._remove_reaction(conn, item_type, item_id, user["id"])
                conn.commit()
                return ok({"reactions": self._reaction_summary(
                    conn, item_type, item_id, user["id"])})
            reaction = body.get("reaction") or ""
            if reaction not in REACTIONS:
                return err("reaction must be one of: " + ", ".join(REACTIONS), 400)
            cur = conn.execute(
                "SELECT reaction FROM reactions WHERE item_type=? AND item_id=? AND user_id=?",
                (item_type, item_id, user["id"])).fetchone()
            if cur is not None and cur["reaction"] == reaction:
                self._remove_reaction(conn, item_type, item_id, user["id"])
            else:
                self._set_reaction(conn, item_type, item_id, user["id"], reaction)
            conn.commit()
            summary = self._reaction_summary(conn, item_type, item_id, user["id"])
            out = {"reactions": summary}
            if item_type in ("post", "photo"):
                out["likes"] = summary["counts"]["like"]
            return ok(out)
        finally:
            conn.close()

    def _post_visible(self, conn, post, user_id):
        if post["user_id"] == user_id:
            return True
        if post["group_id"] is not None:
            r = conn.execute("SELECT 1 FROM group_members WHERE group_id=? AND user_id=?",
                             (post["group_id"], user_id)).fetchone()
            return r is not None
        if post["audience"] == "public":
            return True
        if post["audience"] == "friends":
            return db.are_friends(conn, user_id, post["user_id"])
        return False  # only_me

    def _post_row(self, conn, post_id, user_id):
        row = conn.execute(
            "SELECT p.*, u.name AS author_name, u.photo_url AS author_photo, "
            "(SELECT COUNT(*) FROM likes WHERE post_id=p.id) AS likes, "
            "EXISTS(SELECT 1 FROM likes WHERE post_id=p.id AND user_id=?) AS liked_by_me, "
            "(SELECT COUNT(*) FROM comments WHERE post_id=p.id) AS comments_count, "
            "EXISTS(SELECT 1 FROM saves WHERE post_id=p.id AND user_id=?) AS saved_by_me "
            "FROM posts p JOIN users u ON u.id=p.user_id WHERE p.id=?",
            (user_id, user_id, post_id)).fetchone()
        d = db.row_to_dict(row) if row else None
        if d is not None:
            d["reactions"] = self._reaction_summary(conn, "post", post_id, user_id)
        return d

    def _feed(self, user, query):
        limit = 50
        try:
            limit = max(1, min(100, int((query.get("limit") or ["50"])[0])))
        except ValueError:
            pass
        conn = db.get_conn()
        try:
            fsub = self._friends_subquery()
            rows = conn.execute(
                "SELECT p.*, u.name AS author_name, u.photo_url AS author_photo, "
                "(SELECT COUNT(*) FROM likes WHERE post_id=p.id) AS likes, "
                "EXISTS(SELECT 1 FROM likes WHERE post_id=p.id AND user_id=?) AS liked_by_me, "
                "(SELECT COUNT(*) FROM comments WHERE post_id=p.id) AS comments_count "
                "FROM posts p JOIN users u ON u.id=p.user_id "
                "WHERE (p.user_id=? "
                " OR (p.group_id IS NULL AND p.audience='public' AND p.user_id IN (%s)) "
                " OR (p.group_id IS NULL AND p.audience='friends' AND p.user_id IN (%s)) "
                " OR (p.group_id IN (SELECT group_id FROM group_members WHERE user_id=?))) "
                "ORDER BY p.created_at DESC, p.id DESC LIMIT ?" % (fsub, fsub),
                (user["id"], user["id"],
                 user["id"], user["id"], user["id"],
                 user["id"], user["id"], user["id"], user["id"], limit)).fetchall()
            posts = []
            for r in rows:
                d = dict(r)
                d["liked_by_me"] = bool(d["liked_by_me"])
                d["reactions"] = self._reaction_summary(conn, "post", d["id"], user["id"])
                posts.append(d)
            return ok({"posts": posts})
        finally:
            conn.close()

    def _create_post(self, user):
        ctype = self.headers.get("Content-Type") or ""
        body, image_url = {}, None
        if "multipart/form-data" in ctype:
            fields, files = parse_multipart(self._read_body(), ctype)
            body = fields
            if "file" in files:
                filename, data = files["file"]
                if len(data) > MAX_IMAGE:
                    return err("image must be <= 5MB", 413)
                ext = image_ext_for(data, filename)
                if not ext:
                    return err("invalid image (png/jpeg/gif/webp only)", 400)
                image_url, _ = save_upload(data, ext)
        else:
            body = self._json_body()
        text = clean_str(body.get("body"), 5000, required=True, name="body")
        audience = body.get("audience") or "public"
        if audience not in ALLOWED_AUDIENCE:
            raise ValueError("audience must be public, friends or only_me")
        group_id = None
        if body.get("group_id") not in (None, "", 0):
            group_id = clean_int(body.get("group_id"), "group_id")
        conn = db.get_conn()
        try:
            if group_id is not None:
                if not conn.execute("SELECT 1 FROM groups WHERE id=?", (group_id,)).fetchone():
                    return err("group not found", 404)
                if not conn.execute("SELECT 1 FROM group_members WHERE group_id=? AND user_id=?",
                                    (group_id, user["id"])).fetchone():
                    return err("you are not a member of this group", 403)
            cur = conn.execute(
                "INSERT INTO posts (user_id, body, image_url, audience, group_id) "
                "VALUES (?, ?, ?, ?, ?)", (user["id"], text, image_url, audience, group_id))
            conn.commit()
            post = self._post_row(conn, cur.lastrowid, user["id"])
            return ok({"post": post}, 201)
        finally:
            conn.close()

    def _edit_post(self, user, pid_raw, method):
        try:
            pid = clean_int(pid_raw, "post id")
        except ValueError:
            return err("invalid post id", 404)
        conn = db.get_conn()
        try:
            post = conn.execute("SELECT * FROM posts WHERE id=?", (pid,)).fetchone()
            if post is None:
                return err("post not found", 404)
            if post["user_id"] != user["id"]:
                return err("not your post", 403)
            if method == "DELETE":
                if post["image_url"]:
                    delete_upload_file(post["image_url"])
                conn.execute("DELETE FROM reactions WHERE item_id=? AND item_type IN ('post', 'photo')", (pid,))
                conn.execute("DELETE FROM posts WHERE id=?", (pid,))
                conn.commit()
                return ok({})
            body = self._json_body()
            updates, params = [], []
            if "body" in body:
                updates.append("body=?")
                params.append(clean_str(body["body"], 5000, required=True, name="body"))
            if "audience" in body:
                if body["audience"] not in ALLOWED_AUDIENCE:
                    raise ValueError("audience must be public, friends or only_me")
                updates.append("audience=?")
                params.append(body["audience"])
            if not updates:
                return err("nothing to update")
            params.append(pid)
            conn.execute("UPDATE posts SET %s WHERE id=?" % ", ".join(updates), params)
            conn.commit()
            return ok({"post": self._post_row(conn, pid, user["id"])})
        finally:
            conn.close()

    def _like_post(self, user, pid_raw, method):
        """Legacy like endpoint — kept working (it is tested). It is a
        thin compatibility layer over the 'like' reaction: POST sets the
        user's reaction to 'like' (replacing any other reaction, one
        reaction per user), DELETE removes a 'like' reaction only, so a
        Love/Care/... reaction is never wiped by unliking."""
        try:
            pid = clean_int(pid_raw, "post id")
        except ValueError:
            return err("invalid post id", 404)
        conn = db.get_conn()
        try:
            post = conn.execute("SELECT * FROM posts WHERE id=?", (pid,)).fetchone()
            if post is None:
                return err("post not found", 404)
            if not self._post_visible(conn, post, user["id"]):
                return err("post not found", 404)
            if method == "POST":
                self._set_reaction(conn, "post", pid, user["id"], "like")
            else:
                cur = conn.execute(
                    "SELECT reaction FROM reactions WHERE item_type='post' "
                    "AND item_id=? AND user_id=?", (pid, user["id"])).fetchone()
                if cur is not None and cur["reaction"] == "like":
                    self._remove_reaction(conn, "post", pid, user["id"])
                else:
                    # No 'like' reaction (maybe an older likes row, or a
                    # different reaction): clear the legacy row only.
                    self._sync_like_row(conn, pid, user["id"], False)
            conn.commit()
            n = conn.execute("SELECT COUNT(*) AS c FROM likes WHERE post_id=?", (pid,)).fetchone()["c"]
            return ok({"likes": n})
        finally:
            conn.close()

    def _comments(self, user, pid_raw, method):
        try:
            pid = clean_int(pid_raw, "post id")
        except ValueError:
            return err("invalid post id", 404)
        conn = db.get_conn()
        try:
            post = conn.execute("SELECT * FROM posts WHERE id=?", (pid,)).fetchone()
            if post is None:
                return err("post not found", 404)
            if not self._post_visible(conn, post, user["id"]):
                return err("post not found", 404)
            if method == "GET":
                rows = conn.execute(
                    "SELECT c.*, u.name AS author_name FROM comments c "
                    "JOIN users u ON u.id=c.user_id WHERE c.post_id=? "
                    "ORDER BY c.created_at ASC, c.id ASC", (pid,)).fetchall()
                return ok({"comments": db.rows_to_dicts(rows)})
            body = self._json_body()
            text = clean_str(body.get("body"), 2000, required=True, name="body")
            cur = conn.execute("INSERT INTO comments (post_id, user_id, body) VALUES (?, ?, ?)",
                               (pid, user["id"], text))
            conn.commit()
            row = conn.execute(
                "SELECT c.*, u.name AS author_name FROM comments c "
                "JOIN users u ON u.id=c.user_id WHERE c.id=?", (cur.lastrowid,)).fetchone()
            return ok({"comment": dict(row)}, 201)
        finally:
            conn.close()

    def _save_post(self, user, pid_raw, method):
        try:
            pid = clean_int(pid_raw, "post id")
        except ValueError:
            return err("invalid post id", 404)
        conn = db.get_conn()
        try:
            post = conn.execute("SELECT * FROM posts WHERE id=?", (pid,)).fetchone()
            if post is None:
                return err("post not found", 404)
            if not self._post_visible(conn, post, user["id"]):
                return err("post not found", 404)
            if method == "POST":
                conn.execute("INSERT OR IGNORE INTO saves (post_id, user_id) VALUES (?, ?)",
                             (pid, user["id"]))
            else:
                conn.execute("DELETE FROM saves WHERE post_id=? AND user_id=?", (pid, user["id"]))
            conn.commit()
            return ok({})
        finally:
            conn.close()

    def _saved(self, user):
        conn = db.get_conn()
        try:
            rows = conn.execute(
                "SELECT p.*, u.name AS author_name, u.photo_url AS author_photo, "
                "(SELECT COUNT(*) FROM likes WHERE post_id=p.id) AS likes, "
                "EXISTS(SELECT 1 FROM likes WHERE post_id=p.id AND user_id=?) AS liked_by_me, "
                "(SELECT COUNT(*) FROM comments WHERE post_id=p.id) AS comments_count "
                "FROM saves s JOIN posts p ON p.id=s.post_id "
                "JOIN users u ON u.id=p.user_id WHERE s.user_id=? "
                "ORDER BY s.created_at DESC, s.id DESC",
                (user["id"], user["id"])).fetchall()
            posts = [dict(r, liked_by_me=bool(r["liked_by_me"])) for r in rows]
            for d in posts:
                d["reactions"] = self._reaction_summary(conn, "post", d["id"], user["id"])
            return ok({"posts": posts})
        finally:
            conn.close()

    # ============================================================ friends
    def _friend_request(self, user, action):
        body = self._json_body()
        target = clean_int(body.get("user_id"), "user_id")
        if target == user["id"]:
            raise ValueError("cannot friend yourself")
        conn = db.get_conn()
        try:
            if not conn.execute("SELECT 1 FROM users WHERE id=?", (target,)).fetchone():
                return err("user not found", 404)
            if db.is_blocked(conn, user["id"], target):
                return err("cannot send friend request", 403)
            if action == "request":
                row = conn.execute(
                    "SELECT * FROM friends WHERE (user_id=? AND friend_id=?) "
                    "OR (user_id=? AND friend_id=?)",
                    (user["id"], target, target, user["id"])).fetchone()
                if row:
                    if row["status"] == "accepted":
                        return err("already friends", 409)
                    if row["user_id"] == user["id"]:
                        return err("friend request already sent", 409)
                    # reverse pending exists -> accept it
                    conn.execute("UPDATE friends SET status='accepted' WHERE id=?", (row["id"],))
                    db.audit(conn, user["id"], "friend_accept", "accepted user %d" % target)
                    conn.commit()
                    return ok({"status": "accepted"})
                conn.execute("INSERT INTO friends (user_id, friend_id, status) VALUES (?, ?, 'pending')",
                             (user["id"], target))
                db.audit(conn, user["id"], "friend_request", "requested user %d" % target)
                conn.commit()
                return ok({"status": "pending"}, 201)
            if action == "accept":
                row = conn.execute(
                    "SELECT * FROM friends WHERE user_id=? AND friend_id=? AND status='pending'",
                    (target, user["id"])).fetchone()
                if not row:
                    return err("no pending friend request", 404)
                conn.execute("UPDATE friends SET status='accepted' WHERE id=?", (row["id"],))
                db.audit(conn, user["id"], "friend_accept", "accepted user %d" % target)
                conn.commit()
                return ok({"status": "accepted"})
            # reject
            row = conn.execute(
                "SELECT * FROM friends WHERE user_id=? AND friend_id=? AND status='pending'",
                (target, user["id"])).fetchone()
            if not row:
                return err("no pending friend request", 404)
            conn.execute("DELETE FROM friends WHERE id=?", (row["id"],))
            conn.commit()
            return ok({})
        finally:
            conn.close()

    def _friends_list(self, user):
        conn = db.get_conn()
        try:
            ids = db.friend_ids(conn, user["id"])
            if not ids:
                return ok({"friends": []})
            ph = ",".join("?" * len(ids))
            rows = conn.execute(
                "SELECT id, name, photo_url FROM users WHERE id IN (%s) ORDER BY name" % ph,
                ids).fetchall()
            return ok({"friends": db.rows_to_dicts(rows)})
        finally:
            conn.close()

    def _friend_requests(self, user):
        conn = db.get_conn()
        try:
            inc = conn.execute(
                "SELECT u.id, u.name, u.photo_url FROM friends f "
                "JOIN users u ON u.id=f.user_id "
                "WHERE f.friend_id=? AND f.status='pending' ORDER BY f.created_at DESC",
                (user["id"],)).fetchall()
            out = conn.execute(
                "SELECT u.id, u.name, u.photo_url FROM friends f "
                "JOIN users u ON u.id=f.friend_id "
                "WHERE f.user_id=? AND f.status='pending' ORDER BY f.created_at DESC",
                (user["id"],)).fetchall()
            return ok({"incoming": db.rows_to_dicts(inc), "outgoing": db.rows_to_dicts(out)})
        finally:
            conn.close()

    # ============================================================ groups
    def _create_group(self, user):
        body = self._json_body()
        name = clean_str(body.get("name"), 100, required=True, name="name")
        desc = clean_str(body.get("description"), 1000, name="description") or ""
        ai_allowed = body.get("ai_allowed")
        if ai_allowed is not None and not isinstance(ai_allowed, bool):
            raise ValueError("ai_allowed must be true/false")
        conn = db.get_conn()
        try:
            cur = conn.execute(
                "INSERT INTO groups (owner_id, name, description, ai_allowed) VALUES (?, ?, ?, ?)",
                (user["id"], name, desc, 1 if ai_allowed else 0))
            gid = cur.lastrowid
            conn.execute("INSERT INTO group_members (group_id, user_id) VALUES (?, ?)",
                         (gid, user["id"]))
            db.audit(conn, user["id"], "group_create", "group %d (%s)" % (gid, name))
            conn.commit()
            row = conn.execute("SELECT * FROM groups WHERE id=?", (gid,)).fetchone()
            d = dict(row)
            d["ai_allowed"] = bool(d["ai_allowed"])
            d["member_count"] = 1
            d["joined"] = True
            return ok(d, 201)
        finally:
            conn.close()

    def _list_groups(self, user):
        conn = db.get_conn()
        try:
            rows = conn.execute(
                "SELECT g.*, (SELECT COUNT(*) FROM group_members WHERE group_id=g.id) AS member_count, "
                "EXISTS(SELECT 1 FROM group_members WHERE group_id=g.id AND user_id=?) AS joined "
                "FROM groups g ORDER BY g.created_at DESC, g.id DESC",
                (user["id"],)).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["ai_allowed"] = bool(d["ai_allowed"])
                d["joined"] = bool(d["joined"])
                out.append(d)
            return ok({"groups": out})
        finally:
            conn.close()

    def _group_join_leave(self, user, gid_raw, action):
        try:
            gid = clean_int(gid_raw, "group id")
        except ValueError:
            return err("invalid group id", 404)
        conn = db.get_conn()
        try:
            if not conn.execute("SELECT 1 FROM groups WHERE id=?", (gid,)).fetchone():
                return err("group not found", 404)
            if action == "join":
                conn.execute("INSERT OR IGNORE INTO group_members (group_id, user_id) VALUES (?, ?)",
                             (gid, user["id"]))
            else:
                conn.execute("DELETE FROM group_members WHERE group_id=? AND user_id=?",
                             (gid, user["id"]))
            conn.commit()
            return ok({})
        finally:
            conn.close()

    def _group_posts(self, user, gid_raw, method):
        try:
            gid = clean_int(gid_raw, "group id")
        except ValueError:
            return err("invalid group id", 404)
        conn = db.get_conn()
        try:
            if not conn.execute("SELECT 1 FROM groups WHERE id=?", (gid,)).fetchone():
                return err("group not found", 404)
            member = conn.execute("SELECT 1 FROM group_members WHERE group_id=? AND user_id=?",
                                  (gid, user["id"])).fetchone()
            if not member:
                return err("you are not a member of this group", 403)
            if method == "GET":
                rows = conn.execute(
                    "SELECT p.*, u.name AS author_name, u.photo_url AS author_photo, "
                    "(SELECT COUNT(*) FROM likes WHERE post_id=p.id) AS likes, "
                    "EXISTS(SELECT 1 FROM likes WHERE post_id=p.id AND user_id=?) AS liked_by_me, "
                    "(SELECT COUNT(*) FROM comments WHERE post_id=p.id) AS comments_count "
                    "FROM posts p JOIN users u ON u.id=p.user_id WHERE p.group_id=? "
                    "ORDER BY p.created_at DESC, p.id DESC",
                    (user["id"], gid)).fetchall()
                posts = [dict(r, liked_by_me=bool(r["liked_by_me"])) for r in rows]
                for d in posts:
                    d["reactions"] = self._reaction_summary(conn, "post", d["id"], user["id"])
                return ok({"posts": posts})
            body = self._json_body()
            text = clean_str(body.get("body"), 5000, required=True, name="body")
            cur = conn.execute(
                "INSERT INTO posts (user_id, body, audience, group_id) VALUES (?, ?, 'public', ?)",
                (user["id"], text, gid))
            conn.commit()
            return ok({"post": self._post_row(conn, cur.lastrowid, user["id"])}, 201)
        finally:
            conn.close()

    # ============================================================ messages
    def _conversations(self, user):
        conn = db.get_conn()
        try:
            rows = conn.execute(
                "SELECT * FROM messages WHERE from_id=? OR to_id=? "
                "ORDER BY created_at DESC, id DESC LIMIT 500",
                (user["id"], user["id"])).fetchall()
            conv = {}
            for r in rows:
                other = r["to_id"] if r["from_id"] == user["id"] else r["from_id"]
                if other not in conv:
                    conv[other] = {"user_id": other, "last_message": r["body"],
                                   "last_at": r["created_at"]}
            if conv:
                ids = list(conv.keys())
                ph = ",".join("?" * len(ids))
                for u in conn.execute(
                        "SELECT id, name, photo_url FROM users WHERE id IN (%s)" % ph, ids):
                    conv[u["id"]]["name"] = u["name"]
                    conv[u["id"]]["photo_url"] = u["photo_url"]
            out = [c for c in conv.values() if "name" in c]
            out.sort(key=lambda c: c["last_at"], reverse=True)
            return ok({"conversations": out})
        finally:
            conn.close()

    def _get_messages(self, user, query):
        other_raw = (query.get("user_id") or [None])[0]
        if other_raw is None:
            raise ValueError("user_id query param is required")
        other = clean_int(other_raw, "user_id")
        conn = db.get_conn()
        try:
            if not conn.execute("SELECT 1 FROM users WHERE id=?", (other,)).fetchone():
                return err("user not found", 404)
            if db.is_blocked(conn, user["id"], other):
                return err("cannot view messages", 403)
            rows = conn.execute(
                "SELECT * FROM messages WHERE (from_id=? AND to_id=?) OR (from_id=? AND to_id=?) "
                "ORDER BY created_at ASC, id ASC",
                (user["id"], other, other, user["id"])).fetchall()
            return ok({"messages": db.rows_to_dicts(rows)})
        finally:
            conn.close()

    def _send_message(self, user):
        body = self._json_body()
        to_id = clean_int(body.get("to_user_id"), "to_user_id")
        text = clean_str(body.get("body"), 5000, required=True, name="body")
        conn = db.get_conn()
        try:
            # Self-messaging is allowed (notes-to-self, like WhatsApp's
            # "Message yourself"): to_id == user["id"] stores a message
            # from the user to themselves. Only the signed-in user can
            # write into their own self-thread — the row is always
            # (from_id=user, to_id=user), so nobody else's send can land
            # here, and _get_messages only returns rows where the caller
            # is from_id or to_id. Self-block is impossible: _block_user
            # rejects "cannot block yourself", so is_blocked(user, self)
            # is always False.
            if not conn.execute("SELECT 1 FROM users WHERE id=?", (to_id,)).fetchone():
                return err("user not found", 404)
            if db.is_blocked(conn, user["id"], to_id):
                return err("cannot message this user", 403)
            cur = conn.execute("INSERT INTO messages (from_id, to_id, body) VALUES (?, ?, ?)",
                               (user["id"], to_id, text))
            conn.commit()
            row = conn.execute("SELECT * FROM messages WHERE id=?", (cur.lastrowid,)).fetchone()
            return ok({"message": dict(row)}, 201)
        finally:
            conn.close()

    # ============================================================ videos
    def _upload_video(self, user):
        ctype = self.headers.get("Content-Type") or ""
        if "multipart/form-data" not in ctype:
            raise ValueError("multipart form-data required")
        fields, files = parse_multipart(self._read_body(), ctype)
        if "file" not in files:
            raise ValueError("file field is required")
        filename, data = files["file"]
        if len(data) > MAX_VIDEO:
            return err("video must be <= 100MB", 413)
        ext = video_ext_for(data, filename)
        if not ext:
            return err("invalid video (mp4/webm/mov only)", 400)
        title = clean_str(fields.get("title"), 200, name="title") or ""
        url, _p = save_upload(data, ext)
        conn = db.get_conn()
        try:
            cur = conn.execute(
                "INSERT INTO videos (user_id, title, filename, url) VALUES (?, ?, ?, ?)",
                (user["id"], title, os.path.basename(url), url))
            conn.commit()
            row = conn.execute(
                "SELECT v.*, u.name AS author_name FROM videos v "
                "JOIN users u ON u.id=v.user_id WHERE v.id=?", (cur.lastrowid,)).fetchone()
            return ok({"id": row["id"], "title": row["title"], "url": row["url"],
                       "video": dict(row)}, 201)
        finally:
            conn.close()

    def _list_videos(self, user):
        conn = db.get_conn()
        try:
            ids = db.friend_ids(conn, user["id"])
            params = [user["id"]]
            cond = "v.user_id=?"
            if ids:
                ph = ",".join("?" * len(ids))
                cond = "(v.user_id=? OR v.user_id IN (%s))" % ph
                params = [user["id"]] + ids
            rows = conn.execute(
                "SELECT v.*, u.name AS author_name FROM videos v "
                "JOIN users u ON u.id=v.user_id WHERE %s "
                "ORDER BY v.created_at DESC, v.id DESC" % cond, params).fetchall()
            videos = db.rows_to_dicts(rows)
            for v in videos:
                v["reactions"] = self._reaction_summary(conn, "video", v["id"], user["id"])
            return ok({"videos": videos})
        finally:
            conn.close()

    def _video_file(self, user, vid_raw):
        try:
            vid = clean_int(vid_raw, "video id")
        except ValueError:
            self._send_json(404, {"ok": False, "error": "video not found"})
            return ("__RAW__", {}, None)
        conn = db.get_conn()
        try:
            row = conn.execute("SELECT * FROM videos WHERE id=?", (vid,)).fetchone()
            if row is None:
                self._send_json(404, {"ok": False, "error": "video not found"})
                return ("__RAW__", {}, None)
            if row["user_id"] != user["id"] and not db.are_friends(conn, user["id"], row["user_id"]):
                self._send_json(403, {"ok": False, "error": "not allowed"})
                return ("__RAW__", {}, None)
            path = os.path.join(UPLOAD_DIR, os.path.basename(row["filename"]))
            if not os.path.isfile(path):
                self._send_json(404, {"ok": False, "error": "file missing"})
                return ("__RAW__", {}, None)
            with open(path, "rb") as f:
                data = f.read()
            ctype, _ = mimetypes.guess_type(path)
            # v3: HTTP Range support so video players can seek (206 Partial Content).
            # Finding #12: an out-of-range Range must be 416 (not 200) with
            # Content-Range: bytes */<size>. Suffix ranges (bytes=-N) are honoured.
            range_hdr = (self.headers.get("Range") or "").strip()
            if range_hdr.startswith("bytes="):
                spec = range_hdr[len("bytes="):].split("-", 1)
                try:
                    size = len(data)
                    if spec[0] == "" and spec[1] != "":
                        # suffix range: last N bytes
                        n = int(spec[1])
                        start, end = max(0, size - n), size - 1
                    else:
                        start = int(spec[0]) if spec[0] else 0
                        end = int(spec[1]) if spec[1] else size - 1
                    end = min(end, size - 1)
                    if start < 0 or start >= size or start > end:
                        self.send_response(416)
                        self.send_header("Content-Range", "bytes */%d" % size)
                        self.send_header("Accept-Ranges", "bytes")
                        self.send_header("Content-Length", "0")
                        self.send_header("Connection", "close")
                        self.end_headers()
                        self.close_connection = True
                        return ("__RAW__", {}, None)
                    chunk = data[start:end + 1]
                    self._send_bytes(
                        206, chunk, ctype or "video/mp4",
                        {"Accept-Ranges": "bytes",
                         "Content-Range": "bytes %d-%d/%d" % (start, end, size)})
                    return ("__RAW__", {}, None)
                except ValueError:
                    pass
            self._send_bytes(200, data, ctype or "video/mp4",
                             {"Accept-Ranges": "bytes"})
            return ("__RAW__", {}, None)
        finally:
            conn.close()

    def _delete_video(self, user, vid_raw):
        try:
            vid = clean_int(vid_raw, "video id")
        except ValueError:
            return err("invalid video id", 404)
        conn = db.get_conn()
        try:
            row = conn.execute("SELECT * FROM videos WHERE id=?", (vid,)).fetchone()
            if row is None:
                return err("video not found", 404)
            if row["user_id"] != user["id"]:
                return err("not your video", 403)
            conn.execute("DELETE FROM reactions WHERE item_type='video' AND item_id=?", (vid,))
            conn.execute("DELETE FROM videos WHERE id=?", (vid,))
            conn.commit()
            delete_upload_file(row["url"])
            return ok({})
        finally:
            conn.close()

    # ============================================================ AI
    def _ai_chat(self, user):
        body = self._json_body()
        message = clean_str(body.get("message"), 2000, required=True, name="message")
        # An attachment from POST /api/ai/upload (single use: it is
        # consumed by this answer, then dropped).
        attachment_text = None
        attachment_name = None
        att_id = body.get("attachment_id")
        if att_id:
            att = _AI_ATTACHMENTS.get(str(att_id))
            if att is None or att.get("user_id") != user["id"]:
                return err("attachment not found", 404)
            attachment_text = att.get("text") or ""
            attachment_name = att.get("filename")
        result = ai_engine.handle_chat(user["id"], message, user.get("lang") or "bn",
                                       attachment_text=attachment_text,
                                       attachment_name=attachment_name)
        if att_id:
            _AI_ATTACHMENTS.pop(str(att_id), None)
        conn = db.get_conn()
        try:
            cur = conn.execute(
                "INSERT INTO ai_history (user_id, message, reply, intent) VALUES (?, ?, ?, ?)",
                (user["id"], message, result["reply"], result["intent"]))
            history_id = cur.lastrowid
            db.audit(conn, user["id"], "ai_chat",
                     "intent=%s msg=%.100s" % (result["intent"], message))
            preview_out = None
            if result.get("preview"):
                pv = result["preview"]
                token = secrets.token_urlsafe(24)
                conn.execute(
                    "INSERT INTO ai_previews (token, user_id, kind, summary, payload, expires_at) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (token, user["id"], pv["kind"], pv["summary"],
                     json.dumps(pv["payload"], ensure_ascii=False),
                     iso(utcnow() + PREVIEW_TTL)))
                preview_out = {"kind": pv["kind"], "summary": pv["summary"], "token": token}
            conn.commit()
            out = {"reply": result["reply"], "intent": result["intent"],
                   "history_id": history_id, "preview": preview_out}
            if result.get("sources"):
                out["sources"] = result["sources"]
            # 2026-12-04 (documents, EN only): store the document
            # server-side under a short id so the Word/PDF buttons
            # download exactly what was shown. The multi-source trace
            # stays in the server-side record (and the server log) —
            # it is NEVER sent to the client and NEVER put in the
            # downloaded files.
            doc = result.get("document")
            if doc:
                doc_id = secrets.token_urlsafe(12)
                _AI_DOCUMENTS[doc_id] = {
                    "user_id": user["id"],
                    "title": doc.get("title") or "Document",
                    "lang": doc.get("lang") or "en",
                    "blocks": doc.get("blocks") or [],
                    "trace": result.get("_source_trace")}
                try:
                    sys.stderr.write(
                        "AI-DOC %s user=%s title=%r trace=%s\n" % (
                            doc_id, user["id"],
                            _AI_DOCUMENTS[doc_id]["title"],
                            json.dumps(_AI_DOCUMENTS[doc_id]["trace"] or {},
                                       ensure_ascii=False)[:1200]))
                except Exception:
                    pass
                out["document"] = {
                    "id": doc_id,
                    "title": _AI_DOCUMENTS[doc_id]["title"],
                    "lang": _AI_DOCUMENTS[doc_id]["lang"],
                    # 2026-12-04 (fix): the chat bubble renders
                    # doc.blocks via aiDocHtml() — without them it
                    # showed title + buttons only, no body.
                    "blocks": _AI_DOCUMENTS[doc_id]["blocks"],
                    "pdf_mode": "download"}
            return ok(out)
        finally:
            conn.close()

    def _ai_document(self, user, doc_id_raw, query):
        """GET /api/ai/document/<id>?format=docx|pdf — download the
        exact document the chat reply showed. Owner-only (the id is
        unguessable AND checked against the owner). EN only tonight:
        a Bengali doc raises ValueError("bengali-print") in the
        generator and gets an honest 400 here."""
        doc_id = clean_str(doc_id_raw, 64, name="document id")
        doc = _AI_DOCUMENTS.get(doc_id)
        if doc is None or doc.get("user_id") != user["id"]:
            self._send_json(404, {"ok": False, "error": "document not found"})
            return ("__RAW__", {}, None)
        fmt = (query.get("format") or ["docx"])[0].lower()
        if fmt not in ("docx", "pdf"):
            self._send_json(400, {"ok": False,
                                  "error": "format must be docx or pdf"})
            return ("__RAW__", {}, None)
        from modules import mod_docgen
        payload = {"title": doc["title"], "lang": doc["lang"],
                   "blocks": doc["blocks"]}
        try:
            if fmt == "docx":
                data = mod_docgen.docx_bytes(payload)
                ctype = ("application/vnd.openxmlformats-officedocument."
                         "wordprocessingml.document")
            else:
                data = mod_docgen.pdf_bytes(payload)
                ctype = "application/pdf"
        except ValueError as e:
            self._send_json(400, {"ok": False, "error": str(e)})
            return ("__RAW__", {}, None)
        safe = re.sub(r"[^A-Za-z0-9 _.\-]", "", doc["title"]).strip()
        safe = (safe.replace(" ", "_") or "document")[:80]
        self._send_bytes(200, data, ctype,
                         {"Content-Disposition":
                          'attachment; filename="%s.%s"' % (safe, fmt)})
        return ("__RAW__", {}, None)

    def _ai_upload(self, user):
        """POST /api/ai/upload — multipart file for the Assistant.
        PDF / Word (.docx) / text (.txt/.md) only. Images are refused
        plainly (no OCR on this device) — never faked. Returns
        {ok, attachment_id, filename, chars} or {ok: false, error,
        message}."""
        ctype = self.headers.get("Content-Type") or ""
        if "multipart/form-data" not in ctype:
            raise ValueError("multipart form-data required")
        _fields, files = parse_multipart(self._read_body(), ctype)
        if "file" not in files:
            raise ValueError("file field is required")
        filename, data = files["file"]
        if len(data) > _AI_UPLOAD_MAX:
            return err("file must be <= 10MB", 413)
        ext = os.path.splitext(filename or "")[1].lower()
        if ext in _AI_IMAGE_EXTS:
            return ok({"ok": False, "error": "images_not_supported",
                       "message": "I can't read images — there is no text recognition (OCR) on this device, so I can't read what's in a photo or screenshot. Please upload a PDF, Word (.docx) or text (.txt/.md) file instead."})
        if ext not in _AI_UPLOAD_EXTS:
            return ok({"ok": False, "error": "unsupported_file",
                       "message": "Only PDF, Word (.docx) and text (.txt/.md) files can be read. Images cannot be read on this device."})
        kind = _AI_UPLOAD_EXTS[ext]
        try:
            if kind == "pdf":
                from modules import mod_docs
                text = mod_docs._extract_pdf_text(data)
            elif kind == "docx":
                text = _ai_docx_text(data)
            else:
                text = data.decode("utf-8", "replace")
        except ValueError as e:
            return ok({"ok": False, "error": "unreadable_file",
                       "message": str(e)})
        except Exception:
            return ok({"ok": False, "error": "unreadable_file",
                       "message": "I could not read any text from this file."})
        text = re.sub(r"[ \t]+", " ", text or "").strip()
        text = re.sub(r"\n{3,}", "\n\n", text)
        if len(text) < 20:
            return ok({"ok": False, "error": "no_text_found",
                       "message": "I could not find any readable text in this file. A scanned or image-only PDF has no text to read."})
        att_id = secrets.token_urlsafe(12)
        _AI_ATTACHMENTS[att_id] = {"user_id": user["id"],
                                   "filename": filename, "text": text}
        return ok({"ok": True, "attachment_id": att_id,
                   "filename": filename, "chars": len(text)})

    def _execute_preview(self, conn, user, kind, payload):
        """Runs a previewed action. Returns result dict. Raises ValueError on bad payload."""
        if kind == "reminder_create":
            title = clean_str(payload.get("title"), 200, required=True, name="title")
            due = payload.get("due_at")
            if due is not None:
                due = clean_str(due, 30, name="due_at")
                if not _parse_due_at(due):
                    raise ValueError("due_at must be YYYY-MM-DD, YYYY-MM-DD HH:MM or YYYY-MM-DD HH:MM:SS")
            cur = conn.execute("INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
                               (user["id"], title, due))
            row = conn.execute("SELECT * FROM reminders WHERE id=?", (cur.lastrowid,)).fetchone()
            return {"reminder": dict(row), "reminder_id": row["id"]}
        if kind == "reminder_done":
            rid = clean_int(payload.get("reminder_id"), "reminder_id")
            row = conn.execute("SELECT * FROM reminders WHERE id=? AND user_id=?",
                               (rid, user["id"])).fetchone()
            if row is None:
                raise ValueError("reminder not found")
            conn.execute("UPDATE reminders SET done=1 WHERE id=?", (rid,))
            return {"reminder_id": rid, "done": True}
        if kind == "expense_add":
            title = clean_str(payload.get("title"), 200, required=True, name="title")
            amount = payload.get("amount")
            if not isinstance(amount, (int, float)) or isinstance(amount, bool) or amount <= 0 or amount > 1e9:
                raise ValueError("invalid amount")
            category = clean_str(payload.get("category"), 50, name="category") or "general"
            cur = conn.execute(
                "INSERT INTO expenses (user_id, title, amount, category) VALUES (?, ?, ?, ?)",
                (user["id"], title, float(amount), category))
            row = conn.execute("SELECT * FROM expenses WHERE id=?", (cur.lastrowid,)).fetchone()
            return {"expense": dict(row)}
        if kind == "post_create":
            text = clean_str(payload.get("body"), 5000, required=True, name="body")
            audience = payload.get("audience") or "public"
            if audience not in ALLOWED_AUDIENCE:
                audience = "public"
            cur = conn.execute(
                "INSERT INTO posts (user_id, body, audience) VALUES (?, ?, ?)",
                (user["id"], text, audience))
            row = conn.execute("SELECT * FROM posts WHERE id=?", (cur.lastrowid,)).fetchone()
            return {"post": dict(row)}
        if kind == "message_send":
            to_id = clean_int(payload.get("to_user_id"), "to_user_id")
            text = clean_str(payload.get("body"), 5000, required=True, name="body")
            if not conn.execute("SELECT 1 FROM users WHERE id=?", (to_id,)).fetchone():
                raise ValueError("recipient not found")
            if db.is_blocked(conn, user["id"], to_id):
                raise ValueError("cannot message this user")
            cur = conn.execute("INSERT INTO messages (from_id, to_id, body) VALUES (?, ?, ?)",
                               (user["id"], to_id, text))
            row = conn.execute("SELECT * FROM messages WHERE id=?", (cur.lastrowid,)).fetchone()
            return {"message": dict(row)}
        if kind == "email_send":
            # Approved reply/send from the Email page or an automation rule.
            # The exact draft was shown to the user before approval.
            import email_connect
            return email_connect.execute_send_preview(conn, user, payload)
        if kind == "blc_forum_reply":
            # Approved BLC forum reply: the exact draft was shown to the
            # user before approval. This is the ONLY place anything is
            # ever posted to BLC.
            import blc_connect
            return blc_connect.execute_forum_reply_preview(conn, user, payload)
        if kind in ("blc_assignment", "blc_presentation",
                    "blc_assessment", "blc_text_task"):
            # BLC document draft (assignment/presentation/assessment/
            # text task): files are built, nothing is sent or submitted
            # anywhere. The user downloads the files and uploads them
            # to BLC himself. Listed here (not only via blc_connect's
            # PREVIEW_EXECUTORS registration) so approval works after a
            # restart before any /api/blc/* route has been hit.
            return {"topic": payload.get("topic"),
                    "docx_url": payload.get("docx_url"),
                    "pdf_url": payload.get("pdf_url"),
                    "outline": payload.get("outline"),
                    "note": "Draft ready — download the files and upload them to BLC yourself."}
        if kind == "assignment":
            return {"topic": payload.get("topic"), "outline": payload.get("outline"),
                    "note": "DRAFT saved to your AI history; write it in your own words."}
        if kind == "translate":
            return {"text": payload.get("text"), "result": payload.get("result"),
                    "note": "Draft translation — please verify before using."}
        # ---- v2 module preview kinds ----
        res = modules.execute_preview(conn, user, kind, payload)
        if res is not None:
            return res
        raise ValueError("unknown preview kind: %s" % kind)

    def _ai_approve(self, user, approve):
        body = self._json_body()
        token = clean_str(body.get("token"), 100, required=True, name="token")
        # 2026-12-06 (teacher-assignment flow, two options): the Email
        # queue card offers "review" (read/edit/approve, the safe
        # default) or "auto_send" (send without reading the full
        # draft). This is a per-assignment choice, recorded in the
        # audit log — there is NO standing auto-send setting anywhere.
        # Either way the send itself is unchanged: one tap is an
        # approval, flowing through _execute_preview ->
        # execute_send_preview -> MIME send, exactly like a normal
        # approve. An unknown value falls back to "review".
        choice = body.get("choice") or "review"
        if choice not in ("review", "auto_send"):
            choice = "review"
        conn = db.get_conn()
        try:
            row = conn.execute(
                "SELECT * FROM ai_previews WHERE token=? AND user_id=? AND status='pending'",
                (token, user["id"])).fetchone()
            if row is None:
                return err("preview not found or already handled", 404)
            # (494) expires_at is stored in two formats (space vs "T") —
            # compare parsed datetimes, never the raw strings, or a
            # T-format expiry never looks expired (and vice versa).
            from modules._common import parse_iso_dt as _parse_iso_dt
            _exp = _parse_iso_dt(row["expires_at"])
            if _exp is not None and _exp < utcnow().replace(tzinfo=None):
                conn.execute("UPDATE ai_previews SET status='expired' WHERE id=?", (row["id"],))
                conn.commit()
                return err("preview expired", 410)
            if not approve:
                conn.execute("UPDATE ai_previews SET status='rejected', handled_at=? WHERE id=?",
                             (iso(utcnow()), row["id"]))
                db.audit(conn, user["id"], "ai_reject",
                         "kind=%s choice=%s token=%s" % (row["kind"], choice, token))
                conn.commit()
                return ok({"executed": False})
            payload = json.loads(row["payload"] or "{}")
            result = self._execute_preview(conn, user, row["kind"], payload)
            conn.execute("UPDATE ai_previews SET status='executed', handled_at=? WHERE id=?",
                         (iso(utcnow()), row["id"]))
            db.audit(conn, user["id"], "ai_approve",
                     "kind=%s choice=%s token=%s summary=%.200s"
                     % (row["kind"], choice, token, row["summary"]))
            conn.commit()
            return ok({"executed": True, "result": result})
        finally:
            conn.close()

    def _ai_history(self, user):
        conn = db.get_conn()
        try:
            rows = conn.execute(
                "SELECT id, message, reply, intent, created_at FROM ai_history "
                "WHERE user_id=? ORDER BY id DESC LIMIT 50", (user["id"],)).fetchall()
            return ok({"history": db.rows_to_dicts(rows)})
        finally:
            conn.close()

    def _ai_history_delete(self, user, hid_raw):
        """Delete one AI chat turn. Only the owner's own row can be deleted."""
        try:
            hid = clean_int(hid_raw, "history id")
        except ValueError:
            return err("invalid history id", 404)
        conn = db.get_conn()
        try:
            row = conn.execute("SELECT id FROM ai_history WHERE id=? AND user_id=?",
                               (hid, user["id"])).fetchone()
            if row is None:
                return err("history not found", 404)
            conn.execute("DELETE FROM ai_history WHERE id=?", (hid,))
            conn.commit()
            return ok({})
        finally:
            conn.close()

    def _ai_history_clear(self, user):
        """Delete ALL of the signed-in user's AI chat history."""
        conn = db.get_conn()
        try:
            cur = conn.execute("DELETE FROM ai_history WHERE user_id=?", (user["id"],))
            conn.commit()
            return ok({"deleted": cur.rowcount})
        finally:
            conn.close()

    # ============================================================ notifications
    def _create_notification(self, conn, user_id, kind, title, body, link,
                             ref_token=None, ref_message_id=None):
        """Shared notification-row writer (2026-12-06, reminder due-alerts).

        Plain INSERT — no dedup: callers that must fire once guard with
        their own flag (check-due uses reminders.notified_at). The
        teacher-assignment pipeline writes the same table through its
        own hook (modules/zt_common.py notify_user, which dedups); this
        helper does NOT touch that hook. Returns the new row id.
        Reused by the deadline watcher (auto feature 2 of 9, 2026-12-06
        integration): POST /api/deadlines/check-due calls it with
        kind="deadline_due" and link="#/v2/zerotouch"; exactly-once is
        guarded by the module's zt_deadline_notices table.
        """
        cur = conn.execute(
            "INSERT INTO notifications (user_id, kind, title, body, link, "
            "ref_token, ref_message_id, is_read) VALUES (?, ?, ?, ?, ?, ?, ?, 0)",
            (user_id, kind, title, body, link, ref_token or "", ref_message_id))
        return cur.lastrowid

    def _notifications_list(self, user):
        """GET /api/notifications — newest first, plus unread_count
        for the bell badge. Owner-only (every row is scoped to the
        signed-in user)."""
        conn = db.get_conn()
        try:
            # voice_text_bn/en + payload are added by the briefing
            # module (and db._migrate_notifications); select them
            # defensively so a DB where neither has run yet still
            # answers instead of erroring (DEMO-EVE integration).
            cols = {r[1] for r in conn.execute(
                "PRAGMA table_info(notifications)").fetchall()}
            extra = "".join(
                ", %s" % c if c in cols else ", NULL AS %s" % c
                for c in ("voice_text_bn", "voice_text_en", "payload",
                          "ref_message_id"))
            rows = conn.execute(
                "SELECT id, kind, title, body, link, ref_token, is_read, "
                "created_at" + extra +
                " FROM notifications WHERE user_id=? "
                "ORDER BY id DESC LIMIT 50",
                (user["id"],)).fetchall()
            unread = conn.execute(
                "SELECT COUNT(*) AS c FROM notifications "
                "WHERE user_id=? AND is_read=0", (user["id"],)).fetchone()["c"]
            items = []
            for r in rows:
                d = dict(r)
                d["is_read"] = bool(d["is_read"])
                if isinstance(d.get("payload"), str):
                    try:
                        d["payload"] = json.loads(d["payload"])
                    except ValueError:
                        pass  # keep raw text; never break the feed
                items.append(d)
            return ok({"notifications": items, "unread_count": unread})
        finally:
            conn.close()

    def _notifications_read(self, user):
        """POST /api/notifications/read — body {id} marks one item
        read, or {all: true} marks all of the user's items read.
        Owner-checked: an id belonging to another user is 404."""
        body = self._json_body()
        conn = db.get_conn()
        try:
            if body.get("all"):
                cur = conn.execute(
                    "UPDATE notifications SET is_read=1 "
                    "WHERE user_id=? AND is_read=0", (user["id"],))
            else:
                nid = clean_int(body.get("id"), "notification id")
                cur = conn.execute(
                    "UPDATE notifications SET is_read=1 WHERE id=? AND user_id=?",
                    (nid, user["id"]))
                if cur.rowcount == 0:
                    return err("notification not found", 404)
            conn.commit()
            return ok({"marked_read": cur.rowcount})
        finally:
            conn.close()

    # ============================================================ dashboard/settings/audit/export/account
    def _dashboard(self, user):
        conn = db.get_conn()
        try:
            today = utcnow().astimezone(timezone(timedelta(hours=6))).strftime("%Y-%m-%d")
            tasks = conn.execute(
                "SELECT * FROM reminders WHERE user_id=? AND done=0 AND due_at LIKE ? "
                "ORDER BY due_at LIMIT 20", (user["id"], today + "%")).fetchall()
            rems = conn.execute(
                "SELECT * FROM reminders WHERE user_id=? AND done=0 "
                "ORDER BY due_at IS NULL, due_at LIMIT 10", (user["id"],)).fetchall()
            total = conn.execute(
                "SELECT COALESCE(SUM(amount),0) AS t FROM expenses "
                "WHERE user_id=? AND created_at >= datetime('now', '-30 days')",
                (user["id"],)).fetchone()["t"]
            counts = {
                "friends": len(db.friend_ids(conn, user["id"])),
                "groups": conn.execute("SELECT COUNT(*) AS c FROM group_members WHERE user_id=?",
                                       (user["id"],)).fetchone()["c"],
                "posts": conn.execute("SELECT COUNT(*) AS c FROM posts WHERE user_id=?",
                                      (user["id"],)).fetchone()["c"],
                "videos": conn.execute("SELECT COUNT(*) AS c FROM videos WHERE user_id=?",
                                       (user["id"],)).fetchone()["c"],
            }
            return ok({"tasks_today": db.rows_to_dicts(tasks),
                       "reminders": db.rows_to_dicts(rems),
                       "expenses_total_30d": total, "counts": counts})
        finally:
            conn.close()

    def _audit_list(self, user):
        conn = db.get_conn()
        try:
            rows = conn.execute(
                "SELECT id, action, detail, created_at FROM audit_log WHERE user_id=? "
                "ORDER BY id DESC LIMIT 100", (user["id"],)).fetchall()
            return ok({"audit": db.rows_to_dicts(rows)})
        finally:
            conn.close()

    def _export(self, user):
        conn = db.get_conn()
        try:
            data = {"user": db.full_user(
                conn.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone()),
                    "exported_at": iso(utcnow())}
            for table, where in (
                    ("posts", "user_id=?"), ("comments", "user_id=?"),
                    ("messages", "from_id=? OR to_id=?"), ("videos", "user_id=?"),
                    ("reminders", "user_id=?"), ("expenses", "user_id=?"),
                    ("ai_history", "user_id=?"), ("audit_log", "user_id=?")):
                params = (user["id"],) if "OR" not in where else (user["id"], user["id"])
                rows = conn.execute("SELECT * FROM %s WHERE %s" % (table, where), params).fetchall()
                data[table] = db.rows_to_dicts(rows)
            data["friends"] = db.friend_ids(conn, user["id"])
            data["groups"] = db.rows_to_dicts(conn.execute(
                "SELECT g.* FROM groups g JOIN group_members m ON m.group_id=g.id "
                "WHERE m.user_id=?", (user["id"],)).fetchall())
            raw = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
            self._send_bytes(200, raw, "application/json",
                             {"Content-Disposition": 'attachment; filename="my-data.json"'})
            return ("__RAW__", {}, None)
        finally:
            conn.close()

    def _delete_account(self, user):
        body = self._json_body()
        password = body.get("password") or ""
        conn = db.get_conn()
        try:
            row = conn.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone()
            if not db.verify_password(password, row["password_hash"], row["salt"]):
                return err("wrong password", 401)
            for urlrow in conn.execute(
                    "SELECT photo_url AS u FROM users WHERE id=? UNION ALL "
                    "SELECT image_url FROM posts WHERE user_id=? UNION ALL "
                    "SELECT url FROM videos WHERE user_id=?",
                    (user["id"], user["id"], user["id"])).fetchall():
                delete_upload_file(urlrow["u"])
            conn.execute("DELETE FROM users WHERE id=?", (user["id"],))
            conn.commit()
        finally:
            conn.close()
        self._pending_cookie = "session=; HttpOnly; Path=/; SameSite=Lax; Max-Age=0"
        return ok({"deleted": True})

    # ============================================================ reminders/expenses
    def _list_reminders(self, user):
        conn = db.get_conn()
        try:
            rows = conn.execute(
                "SELECT * FROM reminders WHERE user_id=? ORDER BY done ASC, id DESC",
                (user["id"],)).fetchall()
            return ok({"reminders": db.rows_to_dicts(rows)})
        finally:
            conn.close()

    def _create_reminder(self, user):
        body = self._json_body()
        title = clean_str(body.get("title"), 200, required=True, name="title")
        due = body.get("due_at")
        if due is not None:
            due = clean_str(due, 30, name="due_at")
            # Finding #10: accept date-only, HH:MM and HH:MM:SS (the
            # scheduler requires seconds; the value is stored as given).
            if not _parse_due_at(due):
                raise ValueError("due_at must be YYYY-MM-DD, YYYY-MM-DD HH:MM or YYYY-MM-DD HH:MM:SS")
        conn = db.get_conn()
        try:
            cur = conn.execute("INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
                               (user["id"], title, due))
            conn.commit()
            row = conn.execute("SELECT * FROM reminders WHERE id=?", (cur.lastrowid,)).fetchone()
            return ok({"reminder": dict(row)}, 201)
        finally:
            conn.close()

    def _reminder_done(self, user, rid_raw):
        try:
            rid = clean_int(rid_raw, "reminder id")
        except ValueError:
            return err("invalid reminder id", 404)
        conn = db.get_conn()
        try:
            row = conn.execute("SELECT * FROM reminders WHERE id=? AND user_id=?",
                               (rid, user["id"])).fetchone()
            if row is None:
                return err("reminder not found", 404)
            conn.execute("UPDATE reminders SET done=1 WHERE id=?", (rid,))
            conn.commit()
            return ok({"reminder_id": rid, "done": True})
        finally:
            conn.close()

    def _delete_reminder(self, user, rid_raw):
        try:
            rid = clean_int(rid_raw, "reminder id")
        except ValueError:
            return err("invalid reminder id", 404)
        conn = db.get_conn()
        try:
            row = conn.execute("SELECT * FROM reminders WHERE id=? AND user_id=?",
                               (rid, user["id"])).fetchone()
            if row is None:
                return err("reminder not found", 404)
            conn.execute("DELETE FROM reminders WHERE id=?", (rid,))
            conn.commit()
            return ok({})
        finally:
            conn.close()

    def _reminders_check_due(self, user):
        """POST /api/reminders/check-due — the due-alert trigger (2026-12-06).

        Finds the signed-in user's reminders with due_at <= now (Dhaka
        time, matching the dashboard form's datetime-local input), not
        done, and never notified. For EACH, atomically (one transaction)
        inserts a kind="reminder_due" row in the shared notifications
        table via _create_notification and stamps notified_at, so a
        reminder fires exactly once. Past-due never-fired reminders are
        included — that is the catch-up for time the app was closed.
        Done (done=1), deleted, and undated (due_at NULL/empty) reminders
        never fire. Response: {ok, fired: [{id, title, due_at,
        notification_id}]}. The deadline watcher (auto feature 2 of 9)
        reuses this shape: its own check endpoint should return the
        same fired-item shape and write kind="deadline_due" rows with
        _create_notification.
        """
        # Dhaka "now": the dashboard reminder form sends datetime-local
        # (local wall time), stored as given, so compare against Dhaka
        # wall time — comparing against UTC would fire ~6h late.
        now = iso(utcnow().astimezone(timezone(timedelta(hours=6))))
        lang = (user.get("lang") or "bn")
        conn = db.get_conn()
        try:
            rows = conn.execute(
                "SELECT id, title, due_at FROM reminders "
                "WHERE user_id=? AND done=0 AND notified_at IS NULL "
                "AND due_at IS NOT NULL AND due_at != '' AND due_at <= ? "
                "ORDER BY due_at, id",
                (user["id"], now)).fetchall()
            fired = []
            for r in rows:
                due = r["due_at"]
                body = ("সময়: %s" % due) if lang == "bn" else ("Due: %s" % due)
                nid = self._create_notification(
                    conn, user["id"], "reminder_due", r["title"], body,
                    "#/dashboard", None, None)
                conn.execute("UPDATE reminders SET notified_at=? "
                             "WHERE id=? AND user_id=?",
                             (now, r["id"], user["id"]))
                fired.append({"id": r["id"], "title": r["title"],
                              "due_at": due, "notification_id": nid})
            conn.commit()
            return ok({"fired": fired})
        finally:
            conn.close()

    def _deadlines_check_due(self, user):
        """POST /api/deadlines/check-due — the deadline-warning trigger
        (2026-12-06 integration, Feature 2 of the zero-touch set).

        The deadline watcher's half of the shared due-checker
        mechanism (same shape as POST /api/reminders/check-due):
        calls modules.mod_zerotouch_daily.check_deadline_warnings
        with this handler's _create_notification as the writer, so
        each deadline due in exactly 3 days or exactly 1 day fires
        once per window as a kind="deadline_due" row in the shared
        notifications table (link "#/v2/zerotouch", title = the
        deadline's own title). Exactly-once is guarded by the
        module's zt_deadline_notices table, not here. Response:
        {ok, fired: [{id, title, due_at, notification_id, source}]}.
        The frontend polls this every 30s + on load (same poller as
        the reminders check) and queues fired items for voice via
        queueReminderVoice. Returns 500 only if the module check
        itself failed (bad ref date / DB error)."""
        from modules import mod_zerotouch_daily
        conn = db.get_conn()
        try:
            fired = mod_zerotouch_daily.check_deadline_warnings(
                conn, user, self._create_notification)
            if fired is None:
                return err("deadline check failed", 500)
            conn.commit()
            return ok({"fired": fired})
        finally:
            conn.close()

    def _bills_check_due(self, user):
        """POST /api/bills/check-due — the bill-warning trigger
        (2026-12-06 integration, Feature 4 of the zero-touch set).

        The bill tracker's half of the shared due-checker mechanism
        (same shape as POST /api/reminders/check-due): calls
        modules.mod_zerotouch_mail.check_bills_due with this
        handler's _create_notification as the writer, so each unpaid
        bill due in exactly 3 days or exactly 1 day fires once per
        window as a kind="bill_due" row in the shared notifications
        table (link "#/v2/zerotouch", title = the bill's own words, e.g.
        "DESCO bill" / "Titas gas bill"). Exactly-once is guarded by
        the module's zt_bill_notices table, not here. Response:
        {ok, fired: [{id, title, due_at, notification_id}]}. The
        frontend polls this every 30s + on load (same poller as the
        reminders check) and queues fired items for voice via
        queueReminderVoice. Returns 500 only if the module check
        itself failed (bad ref date / DB error)."""
        from modules import mod_zerotouch_mail
        conn = db.get_conn()
        try:
            fired = mod_zerotouch_mail.check_bills_due(
                conn, user, self._create_notification)
            if fired is None:
                return err("bill check failed", 500)
            conn.commit()
            return ok({"fired": fired})
        finally:
            conn.close()

    def _list_expenses(self, user):
        conn = db.get_conn()
        try:
            rows = conn.execute(
                "SELECT * FROM expenses WHERE user_id=? ORDER BY id DESC LIMIT 100",
                (user["id"],)).fetchall()
            return ok({"expenses": db.rows_to_dicts(rows)})
        finally:
            conn.close()

    def _create_expense(self, user):
        body = self._json_body()
        title = clean_str(body.get("title"), 200, required=True, name="title")
        amount = body.get("amount")
        if not isinstance(amount, (int, float)) or isinstance(amount, bool) or amount <= 0 or amount > 1e9:
            raise ValueError("amount must be a positive number")
        category = clean_str(body.get("category"), 50, name="category") or "general"
        conn = db.get_conn()
        try:
            cur = conn.execute(
                "INSERT INTO expenses (user_id, title, amount, category) VALUES (?, ?, ?, ?)",
                (user["id"], title, float(amount), category))
            conn.commit()
            row = conn.execute("SELECT * FROM expenses WHERE id=?", (cur.lastrowid,)).fetchone()
            return ok({"expense": dict(row)}, 201)
        finally:
            conn.close()

    # ============================================================ scheduler (v3)

    def _scheduler_jobs_list(self, user):
        from modules._common import SCHEDULER_JOBS_DDL
        conn = db.get_conn()
        try:
            conn.execute(SCHEDULER_JOBS_DDL)
            conn.commit()
            rows = conn.execute(
                "SELECT * FROM scheduler_jobs WHERE user_id=? "
                "ORDER BY run_at ASC LIMIT 200", (user["id"],)).fetchall()
            return ok({"jobs": db.rows_to_dicts(rows)})
        finally:
            conn.close()

    def _scheduler_job_create(self, user):
        from modules._common import schedule_job
        body = self._json_body()
        kind = clean_str(body.get("kind"), 100, required=True, name="kind")
        # Finding #11: validate the kind at create time against the
        # whitelist of known scheduled kinds (union of every module's
        # SCHEDULED_ACTIONS), like the per-module /schedule endpoints do.
        # Unknown kinds used to be accepted (201) and only fail later
        # when the scheduler tried to run them.
        if kind not in modules.scheduled_kinds():
            raise ValueError("unknown scheduled kind: %s" % kind)
        run_at_raw = clean_str(body.get("run_at"), 30, required=True, name="run_at")
        # Finding #10: accept date-only and HH:MM as well as HH:MM:SS;
        # normalise to HH:MM:SS, the format the scheduler stores/compares.
        run_dt = _parse_due_at(run_at_raw)
        if run_dt is None:
            raise ValueError("run_at must be YYYY-MM-DD, YYYY-MM-DD HH:MM or YYYY-MM-DD HH:MM:SS")
        run_at = run_dt.strftime("%Y-%m-%d %H:%M:%S")
        repeat = clean_str(body.get("repeat"), 20, name="repeat") or "once"
        if repeat not in ("once", "daily", "weekly"):
            raise ValueError("repeat must be once, daily or weekly")
        payload = body.get("payload") or {}
        if not isinstance(payload, dict):
            raise ValueError("payload must be an object")
        conn = db.get_conn()
        try:
            jid = schedule_job(conn, user["id"], kind, payload, run_at, repeat)
            conn.commit()
            row = conn.execute("SELECT * FROM scheduler_jobs WHERE id=?", (jid,)).fetchone()
            db.audit(conn, user["id"], "scheduler_job_create", kind)
            conn.commit()
            return ok({"job": dict(row)}, 201)
        finally:
            conn.close()

    def _scheduler_job_delete(self, user, jid_raw):
        conn = db.get_conn()
        try:
            jid = clean_int(jid_raw, "job id")
            row = conn.execute("SELECT * FROM scheduler_jobs WHERE id=?", (jid,)).fetchone()
            if row is None:
                return err("job not found", 404)
            if row["user_id"] != user["id"]:
                return err("not allowed", 403)
            conn.execute("DELETE FROM scheduler_jobs WHERE id=?", (jid,))
            conn.commit()
            return ok({})
        finally:
            conn.close()

    def _login_history(self, user):
        conn = db.get_conn()
        try:
            rows = conn.execute(
                "SELECT id, ip, user_agent, success, created_at FROM login_history "
                "WHERE user_id=? ORDER BY id DESC LIMIT 50", (user["id"],)).fetchall()
            return ok({"logins": db.rows_to_dicts(rows)})
        finally:
            conn.close()

    def _expense_total(self, user, query):
        days = 30
        try:
            days = max(1, min(365, int((query.get("days") or ["30"])[0])))
        except ValueError:
            pass
        conn = db.get_conn()
        try:
            row = conn.execute(
                "SELECT COALESCE(SUM(amount),0) AS total FROM expenses "
                "WHERE user_id=? AND created_at >= datetime('now', ?)",
                (user["id"], "-%d days" % days)).fetchone()
            return ok({"total": row["total"], "days": days})
        finally:
            conn.close()


def main():
    db.init_db()
    try:
        modules.init_tables()
    except Exception as e:
        sys.stderr.write("v2 modules init failed (v1 still runs): %r\n" % e)
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    os.makedirs(STATIC_DIR, exist_ok=True)
    # v3: background scheduler — runs while the server runs (see scheduler.py).
    _sched_thread = _sched_stop = None
    try:
        import scheduler as _scheduler
        _sched_thread, _sched_stop = _scheduler.start_scheduler()
        print("Background scheduler started (jobs run while the server runs)",
              flush=True)
    except Exception as e:
        sys.stderr.write("scheduler failed to start (jobs will not run): %r\n" % e)
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    server.daemon_threads = True
    # v3.1 startup self-check: without these files the page renders as
    # plain unstyled text, so fail loudly instead of silently.
    print("Serving static files from: %s" % STATIC_DIR, flush=True)
    _missing = [f for f in ("index.html", "styles.css", "app.js")
                if not os.path.isfile(os.path.join(STATIC_DIR, f))]
    if _missing:
        print("WARNING: missing static file(s): %s — the page will look "
              "plain/broken (no styling, no app). Re-unzip the FINAL ZIP "
              "and make sure app/static/ is complete."
              % ", ".join(_missing), flush=True)
    print("Personal Life AI Agent server on http://localhost:%d (stdlib only) — "
          "open http://localhost:%d in your browser" % (PORT, PORT),
          flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        if _sched_stop is not None:
            _sched_stop.set()


if __name__ == "__main__":
    main()
