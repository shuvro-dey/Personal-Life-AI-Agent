"""Database layer — Personal Life AI Agent (Phase 1 MVP).

Stdlib only: sqlite3 + hashlib + secrets.
All SQL in this module is parameterized; callers never build SQL strings
with user input.
"""
import hashlib
import json
import os
import secrets
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "app.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    -- AIVERSE auth (2026-12-08): email OR phone (at least one, each
    -- unique); password nullable for picture-only accounts.
    email TEXT UNIQUE,
    phone TEXT,
    first_name TEXT NOT NULL DEFAULT '',
    middle_name TEXT NOT NULL DEFAULT '',
    last_name TEXT NOT NULL DEFAULT '',
    age INTEGER,
    gender TEXT,
    is_verified INTEGER NOT NULL DEFAULT 0,
    verified_at TEXT,
    auth_mode TEXT NOT NULL DEFAULT 'password',
    password_hash TEXT,
    salt TEXT,
    lang TEXT NOT NULL DEFAULT 'bn',
    bio TEXT NOT NULL DEFAULT '',
    photo_url TEXT,
    cover_url TEXT,
    cover_urls TEXT,
    hometown TEXT NOT NULL DEFAULT '',
    current_city TEXT NOT NULL DEFAULT '',
    school TEXT NOT NULL DEFAULT '',
    college TEXT NOT NULL DEFAULT '',
    university TEXT NOT NULL DEFAULT '',
    workplace TEXT NOT NULL DEFAULT '',
    relationship_status TEXT NOT NULL DEFAULT '',
    hobbies TEXT NOT NULL DEFAULT '',
    location_enabled INTEGER NOT NULL DEFAULT 0,
    theme TEXT NOT NULL DEFAULT 'light',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    token_hash TEXT NOT NULL UNIQUE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    csrf_token TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    body TEXT NOT NULL,
    image_url TEXT,
    audience TEXT NOT NULL DEFAULT 'public',
    group_id INTEGER REFERENCES groups(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS comments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    body TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS likes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(post_id, user_id)
);
-- Reactions (v3.1.2): the six reactions — like, love, care, haha, salam,
-- dhonnobad — on posts, videos and photos (photos are posts with an
-- image_url; there is no separate photos table). One reaction per user
-- per item. The legacy `likes` table is kept in sync by server.py so
-- old like counts / analytics never diverge from the 'like' reactions.
CREATE TABLE IF NOT EXISTS reactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_type TEXT NOT NULL,
    item_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    reaction TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(item_type, item_id, user_id)
);
CREATE INDEX IF NOT EXISTS idx_reactions_item ON reactions(item_type, item_id);
CREATE TABLE IF NOT EXISTS saves (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(post_id, user_id)
);
CREATE TABLE IF NOT EXISTS friends (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    friend_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(user_id, friend_id)
);
CREATE TABLE IF NOT EXISTS groups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    ai_allowed INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS group_members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    group_id INTEGER NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(group_id, user_id)
);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    from_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    to_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    body TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS videos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title TEXT NOT NULL DEFAULT '',
    filename TEXT NOT NULL,
    url TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS reminders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    due_at TEXT,
    done INTEGER NOT NULL DEFAULT 0,
    notified_at TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    amount REAL NOT NULL,
    category TEXT NOT NULL DEFAULT 'general',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    action TEXT NOT NULL,
    detail TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS blocks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    blocker_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    blocked_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(blocker_id, blocked_id)
);
CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reporter_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    type TEXT NOT NULL,
    target_type TEXT NOT NULL,
    target_id INTEGER NOT NULL,
    reason TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS ai_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    message TEXT NOT NULL,
    reply TEXT NOT NULL,
    intent TEXT NOT NULL DEFAULT 'unknown',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS ai_previews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    token TEXT NOT NULL UNIQUE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,
    summary TEXT NOT NULL,
    payload TEXT NOT NULL DEFAULT '{}',
    status TEXT NOT NULL DEFAULT 'pending',
    expires_at TEXT NOT NULL,
    handled_at TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
-- Notifications (2026-12-06, teacher-assignment flow): in-app feed
-- for the bell badge + Notification section. ref_token links to the
-- ai_previews token the item is about (e.g. the assignment queue
-- item); ref_message_id links to the email_messages row, when known.
CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,
    title TEXT NOT NULL,
    body TEXT NOT NULL DEFAULT '',
    link TEXT NOT NULL DEFAULT '',
    ref_token TEXT NOT NULL DEFAULT '',
    ref_message_id INTEGER,
    is_read INTEGER NOT NULL DEFAULT 0,
    voice_text_bn TEXT,
    voice_text_en TEXT,
    payload TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS login_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL,
    ip TEXT NOT NULL DEFAULT '',
    success INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS login_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    ip TEXT NOT NULL DEFAULT '',
    user_agent TEXT NOT NULL DEFAULT '',
    success INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
-- AIVERSE auth (2026-12-08): verification codes (HASH only, never the
-- code itself) and picture-password fingerprints (hashes/metadata
-- only — the raw picture is never stored anywhere).
CREATE TABLE IF NOT EXISTS verification_codes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    code_hash TEXT NOT NULL,
    salt TEXT NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    expires_at TEXT NOT NULL,
    consumed_at TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_verification_user
    ON verification_codes(user_id, id);
CREATE TABLE IF NOT EXISTS picture_passwords (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    slot INTEGER NOT NULL,
    sha256 TEXT NOT NULL,
    ahash TEXT,
    format TEXT NOT NULL,
    width INTEGER,
    height INTEGER,
    size_bytes INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(user_id, slot)
);
-- Operator settings (2026-12-08): e.g. the SMTP sender used for
-- verification-code email. Secrets stored encrypted, never returned.
CREATE TABLE IF NOT EXISTS app_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_login_attempts_email ON login_attempts(email, created_at);
CREATE INDEX IF NOT EXISTS idx_posts_user ON posts(user_id);
CREATE INDEX IF NOT EXISTS idx_posts_group ON posts(group_id);
CREATE INDEX IF NOT EXISTS idx_messages_pair ON messages(from_id, to_id);
CREATE INDEX IF NOT EXISTS idx_sessions_token ON sessions(token_hash);
"""


def get_conn():
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_conn()
    try:
        conn.executescript(SCHEMA)
        conn.commit()
        # Profile-details migration: new columns on existing DBs
        # (fresh DBs get them from the CREATE TABLE above).
        _migrate_users_profile_details(conn)
        _migrate_cover_slideshow(conn)
        _migrate_reactions(conn)
        _migrate_ai_previews_handled_at(conn)
        _migrate_notifications(conn)
        _migrate_reminders_notified_at(conn)
        _migrate_aiverse_auth(conn)
    finally:
        conn.close()


_PROFILE_DETAIL_COLS = (
    "hometown", "current_city", "school", "college",
    "university", "workplace", "relationship_status", "hobbies",
)


def _migrate_users_profile_details(conn):
    """Add the Facebook-style profile-detail columns if missing. Safe to call repeatedly."""
    cols = [r[1] for r in conn.execute("PRAGMA table_info(users)").fetchall()]
    for col in _PROFILE_DETAIL_COLS:
        if col not in cols:
            conn.execute("ALTER TABLE users ADD COLUMN %s TEXT NOT NULL DEFAULT ''" % col)
    conn.commit()


def _migrate_cover_slideshow(conn):
    """Add the cover-slideshow column if missing; backfill it from the
    legacy single cover_url so an existing cover becomes slot 1.
    Safe to call repeatedly."""
    cols = [r[1] for r in conn.execute("PRAGMA table_info(users)").fetchall()]
    if "cover_urls" not in cols:
        conn.execute("ALTER TABLE users ADD COLUMN cover_urls TEXT")
    for row in conn.execute(
            "SELECT id, cover_url, cover_urls FROM users").fetchall():
        if (not row["cover_urls"]) and row["cover_url"]:
            conn.execute("UPDATE users SET cover_urls=? WHERE id=?",
                         (json.dumps([row["cover_url"]]), row["id"]))
    conn.commit()


MAX_COVERS = 3


def cover_list(row):
    """Up to 3 cover photo URLs for a user row.

    Reads the cover_urls JSON array; falls back to the legacy single
    cover_url (slot 1) when the array is missing/empty. Always returns
    a list of at most MAX_COVERS URL strings, never None.
    """
    if row is None:
        return []
    d = dict(row)
    raw = d.get("cover_urls")
    if raw:
        try:
            parsed = json.loads(raw)
        except (ValueError, TypeError):
            parsed = None
        if isinstance(parsed, list):
            urls = [u for u in parsed if isinstance(u, str) and u][:MAX_COVERS]
            if urls:
                return urls
    if d.get("cover_url"):
        return [d["cover_url"]]
    return []


REACTIONS = ("like", "love", "care", "haha", "salam", "dhonnobad")


def _migrate_reactions(conn):
    """Reactions table for DBs created before it existed (CREATE TABLE
    IF NOT EXISTS is in SCHEMA, so this is belt-and-braces), plus a
    one-way backfill: every legacy like becomes a 'like' reaction, so
    old like counts and the new reaction counts agree from day one.
    Safe to call repeatedly (INSERT OR IGNORE)."""
    conn.execute(
        "CREATE TABLE IF NOT EXISTS reactions ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "item_type TEXT NOT NULL, item_id INTEGER NOT NULL, "
        "user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, "
        "reaction TEXT NOT NULL, "
        "created_at TEXT NOT NULL DEFAULT (datetime('now')), "
        "UNIQUE(item_type, item_id, user_id))")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_reactions_item "
                 "ON reactions(item_type, item_id)")
    conn.execute(
        "INSERT OR IGNORE INTO reactions (item_type, item_id, user_id, reaction) "
        "SELECT 'post', post_id, user_id, 'like' FROM likes")
    conn.commit()


def _migrate_ai_previews_handled_at(conn):
    """handled_at (2026-12-06, teacher-assignment flow): UTC time a
    preview was executed or rejected, so the Email queue can show a
    'sent' state with time. Safe to call repeatedly."""
    cols = [r[1] for r in conn.execute("PRAGMA table_info(ai_previews)").fetchall()]
    if "handled_at" not in cols:
        conn.execute("ALTER TABLE ai_previews ADD COLUMN handled_at TEXT")
    conn.commit()


_NOTIFICATION_COLS = (
    ("user_id", "INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE"),
    ("kind", "TEXT NOT NULL"),
    ("title", "TEXT NOT NULL"),
    ("body", "TEXT NOT NULL DEFAULT ''"),
    ("link", "TEXT NOT NULL DEFAULT ''"),
    ("ref_token", "TEXT NOT NULL DEFAULT ''"),
    ("ref_message_id", "INTEGER"),
    ("is_read", "INTEGER NOT NULL DEFAULT 0"),
    # DEMO-EVE briefing voice fields: created here at init_db so they
    # exist on a fresh DB before any module runs (the briefing module
    # also adds them additively; both are idempotent).
    ("voice_text_bn", "TEXT"),
    ("voice_text_en", "TEXT"),
    ("payload", "TEXT"),
)


def _migrate_notifications(conn):
    """Notifications table for DBs created before it existed (CREATE
    TABLE IF NOT EXISTS is in SCHEMA, so this is belt-and-braces),
    plus per-column backfill for a partial table. Safe to call
    repeatedly."""
    conn.execute(
        "CREATE TABLE IF NOT EXISTS notifications ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, "
        "kind TEXT NOT NULL, title TEXT NOT NULL, "
        "body TEXT NOT NULL DEFAULT '', link TEXT NOT NULL DEFAULT '', "
        "ref_token TEXT NOT NULL DEFAULT '', ref_message_id INTEGER, "
        "is_read INTEGER NOT NULL DEFAULT 0, "
        "created_at TEXT NOT NULL DEFAULT (datetime('now')))")
    cols = [r[1] for r in conn.execute("PRAGMA table_info(notifications)").fetchall()]
    for col, ddl in _NOTIFICATION_COLS:
        if col not in cols:
            conn.execute("ALTER TABLE notifications ADD COLUMN %s %s" % (col, ddl))
    conn.execute("CREATE INDEX IF NOT EXISTS idx_notifications_user "
                 "ON notifications(user_id, is_read, id)")
    conn.commit()


def _migrate_reminders_notified_at(conn):
    """notified_at (2026-12-06, reminder due-alerts): UTC/Dhaka time a
    reminder's due notification was fired, so each reminder notifies
    exactly once. Safe to call repeatedly."""
    cols = [r[1] for r in conn.execute("PRAGMA table_info(reminders)").fetchall()]
    if "notified_at" not in cols:
        conn.execute("ALTER TABLE reminders ADD COLUMN notified_at TEXT")
    conn.commit()


_AIVERSE_AUTH_COLS = (
    ("phone", "TEXT"),
    ("first_name", "TEXT NOT NULL DEFAULT ''"),
    ("middle_name", "TEXT NOT NULL DEFAULT ''"),
    ("last_name", "TEXT NOT NULL DEFAULT ''"),
    ("age", "INTEGER"),
    ("gender", "TEXT"),
    # Grandfathering: on a pre-AIVERSE DB every existing account is
    # verified (DEFAULT 1 applies to the rows already there). Fresh
    # DBs get is_verified DEFAULT 0 from the CREATE TABLE and new
    # registrations always insert it explicitly.
    ("is_verified", "INTEGER NOT NULL DEFAULT 1"),
    ("verified_at", "TEXT"),
    ("auth_mode", "TEXT NOT NULL DEFAULT 'password'"),
)


def _migrate_aiverse_auth(conn):
    """AIVERSE auth columns + phone-only / picture-only support
    (2026-12-08). Additive and idempotent; safe on a copied old
    app.db: existing accounts keep working and are grandfathered
    verified. email/password_hash/salt become nullable (phone-only
    and picture-only accounts) via a one-time table rebuild that
    preserves every column, row and index."""
    info = conn.execute("PRAGMA table_info(users)").fetchall()
    cols = [r[1] for r in info]
    added = False
    for col, ddl in _AIVERSE_AUTH_COLS:
        if col not in cols:
            conn.execute("ALTER TABLE users ADD COLUMN %s %s" % (col, ddl))
            added = True
    if added:
        # Backfill name parts + verified_at for pre-existing accounts.
        for row in conn.execute(
                "SELECT id, name, first_name, verified_at, created_at "
                "FROM users").fetchall():
            first, last = row["first_name"], None
            if not first:
                parts = (row["name"] or "").split()
                first = parts[0] if parts else ""
                last = " ".join(parts[1:])
            conn.execute(
                "UPDATE users SET first_name=?, "
                "last_name=CASE WHEN last_name='' THEN ? ELSE last_name END, "
                "verified_at=COALESCE(verified_at, ?) WHERE id=?",
                (first, last or "", row["created_at"], row["id"]))
    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_users_phone_unique "
        "ON users(phone) WHERE phone IS NOT NULL")
    conn.commit()
    # One-time rebuild if email/password are still NOT NULL (old DB).
    info = conn.execute("PRAGMA table_info(users)").fetchall()
    notnull = {r[1]: r[3] for r in info}
    if not any(notnull.get(c) for c in ("email", "password_hash", "salt")):
        return
    index_sql = [r[0] for r in conn.execute(
        "SELECT sql FROM sqlite_master WHERE type='index' "
        "AND tbl_name='users' AND sql IS NOT NULL").fetchall()]
    defs = []
    for _cid, cname, ctype, cnn, cdflt, cpk in info:
        d = "%s %s" % (cname, ctype or "TEXT")
        if cpk:
            d += " PRIMARY KEY AUTOINCREMENT"
        elif cnn and cname not in ("email", "password_hash", "salt"):
            d += " NOT NULL"
        if cname == "email":
            d += " UNIQUE"
        if cdflt is not None and not cpk:
            # PRAGMA reports e.g. datetime('now') bare; expression
            # defaults must be parenthesised in CREATE TABLE.
            if "(" in str(cdflt) and not str(cdflt).strip().startswith("("):
                d += " DEFAULT (%s)" % cdflt
            else:
                d += " DEFAULT %s" % cdflt
        defs.append(d)
    colnames = ", ".join(r[1] for r in info)
    conn.commit()
    conn.execute("PRAGMA foreign_keys = OFF")
    conn.execute("PRAGMA legacy_alter_table = ON")
    try:
        conn.execute("BEGIN")
        conn.execute("CREATE TABLE users_aiverse_new (%s)"
                     % ", ".join(defs))
        conn.execute("INSERT INTO users_aiverse_new (%s) SELECT %s "
                     "FROM users" % (colnames, colnames))
        conn.execute("DROP TABLE users")
        conn.execute("ALTER TABLE users_aiverse_new RENAME TO users")
        for sql in index_sql:
            conn.execute(sql.replace("CREATE INDEX", "CREATE INDEX IF NOT EXISTS")
                         .replace("CREATE UNIQUE INDEX",
                                  "CREATE UNIQUE INDEX IF NOT EXISTS"))
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    finally:
        conn.execute("PRAGMA legacy_alter_table = OFF")
        conn.execute("PRAGMA foreign_keys = ON")
    conn.commit()


# ---------- passwords / tokens ----------

def hash_password(password: str, salt: bytes = None):
    """pbkdf2_hmac sha256, 200k iterations, 16-byte salt. Returns (hash_hex, salt_hex)."""
    if salt is None:
        salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000)
    return dk.hex(), salt.hex()


def verify_password(password: str, stored_hash: str, stored_salt_hex: str) -> bool:
    if not stored_hash or not stored_salt_hex:
        return False  # picture-only account: no password set
    salt = bytes.fromhex(stored_salt_hex)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000)
    return secrets.compare_digest(dk.hex(), stored_hash)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


# ---------- generic helpers ----------

def row_to_dict(row):
    return dict(row) if row is not None else None


def rows_to_dicts(rows):
    return [dict(r) for r in rows]


def public_user(row):
    """Public profile shape (no email / secrets)."""
    if row is None:
        return None
    d = dict(row)
    return {
        "id": d["id"],
        "name": d["name"],
        "bio": d.get("bio", ""),
        "photo_url": d.get("photo_url"),
        "cover_url": d.get("cover_url"),
        "cover_urls": cover_list(d),
        "hometown": d.get("hometown", ""),
        "current_city": d.get("current_city", ""),
        "school": d.get("school", ""),
        "college": d.get("college", ""),
        "university": d.get("university", ""),
        "workplace": d.get("workplace", ""),
        "relationship_status": d.get("relationship_status", ""),
        "hobbies": d.get("hobbies", ""),
    }


def full_user(row):
    if row is None:
        return None
    d = dict(row)
    return {
        "id": d["id"],
        "name": d["name"],
        "first_name": d.get("first_name", ""),
        "middle_name": d.get("middle_name", ""),
        "last_name": d.get("last_name", ""),
        "email": d.get("email"),
        "phone": d.get("phone"),
        "age": d.get("age"),
        "gender": d.get("gender"),
        "is_verified": bool(d.get("is_verified", 1)),
        "auth_mode": d.get("auth_mode", "password"),
        "bio": d.get("bio", ""),
        "photo_url": d.get("photo_url"),
        "cover_url": d.get("cover_url"),
        "cover_urls": cover_list(d),
        "hometown": d.get("hometown", ""),
        "current_city": d.get("current_city", ""),
        "school": d.get("school", ""),
        "college": d.get("college", ""),
        "university": d.get("university", ""),
        "workplace": d.get("workplace", ""),
        "relationship_status": d.get("relationship_status", ""),
        "hobbies": d.get("hobbies", ""),
        "lang": d.get("lang", "bn"),
        "location_enabled": bool(d.get("location_enabled", 0)),
        "theme": d.get("theme", "light"),
        "created_at": d.get("created_at"),
    }


import re as _re

_AUDIT_SECRET_RE = _re.compile(
    r"(?i)\b(password|app_password|enc_password|passwd|pin|secret|"
    r"token|ref_token|csrf_token|session)\b\"?(\s*[:=]\s*)"
    r"(\"[^\"]*\"|'[^']*'|[^\s,;}\]]+)")


def _redact_audit_detail(detail):
    """Privacy audit 2026-12-08: audit detail is returned to the client
    (/api/audit, /api/export), so a credential or capability token must
    never be stored in it — e.g. server.py once logged the full
    ai_previews token, scheduler.py dumps result JSON. Redact the value
    of any secret-shaped key, in both key=value and JSON key: value
    form, whatever the caller passed."""
    return _AUDIT_SECRET_RE.sub(r"\1\2<redacted>", str(detail or ""))


def audit(conn, user_id, action, detail=""):
    conn.execute(
        "INSERT INTO audit_log (user_id, action, detail) VALUES (?, ?, ?)",
        (user_id, action, _redact_audit_detail(detail)[:1000]),
    )


def is_blocked(conn, a, b):
    """True if either user blocked the other."""
    r = conn.execute(
        "SELECT 1 FROM blocks WHERE (blocker_id=? AND blocked_id=?) "
        "OR (blocker_id=? AND blocked_id=?) LIMIT 1",
        (a, b, b, a),
    ).fetchone()
    return r is not None


def are_friends(conn, a, b):
    r = conn.execute(
        "SELECT 1 FROM friends WHERE status='accepted' AND "
        "((user_id=? AND friend_id=?) OR (user_id=? AND friend_id=?)) LIMIT 1",
        (a, b, b, a),
    ).fetchone()
    return r is not None


def friend_ids(conn, user_id):
    rows = conn.execute(
        "SELECT CASE WHEN user_id=? THEN friend_id ELSE user_id END AS fid "
        "FROM friends WHERE status='accepted' AND (user_id=? OR friend_id=?)",
        (user_id, user_id, user_id),
    ).fetchall()
    return [r["fid"] for r in rows]


def load_json_data(filename):
    path = os.path.join(DATA_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)
