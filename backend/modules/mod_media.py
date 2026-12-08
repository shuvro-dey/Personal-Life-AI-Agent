"""Entertainment, media & hobbies — personal media library (own photos and
videos), reading list, watchlist, hobby logs, built-in quotes & jokes, and
a monthly leisure summary computed from the user's OWN data.
Category 15, features 351, 353, 356, 364, 365, 368, 371, 375.

Titles are user-entered — there is no external catalogue, so nothing is
looked up or invented. Quotes & jokes are a small built-in list, clearly
labelled as such. Uploads reuse the v1 limits and checks (images <= 5 MB,
video <= 100 MB, magic-byte check, random filename under uploads/), but
the file travels as base64 inside a JSON body — the v2 loader parses every
POST body as JSON before routing, so multipart cannot reach a v2 handler.
"""
import json
import os
import re
import secrets
import urllib.request
from datetime import datetime, timedelta

import db
from modules._common import (
    ok, err, clean_str, clean_int, clean_float, clean_date, clean_enum,
    page_params, own_row, audit_action, row_dicts, schedule_job,
)

META = {
    "slug": "media",
    "title_bn": "বিনোদন ও শখ",
    "title_en": "Entertainment & Hobbies",
    "group_bn": "বিনোদন",
    "group_en": "Entertainment",
    "icon": "🎬",
    "features": [351, 353, 356, 364, 365, 368, 371, 375],
}

TABLES = [
    """CREATE TABLE IF NOT EXISTS media_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        kind TEXT NOT NULL,
        title TEXT NOT NULL DEFAULT '',
        url TEXT NOT NULL,
        filename TEXT NOT NULL,
        size INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_books (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL,
        author TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'reading',
        progress INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_watch (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL,
        kind TEXT NOT NULL DEFAULT 'film',
        status TEXT NOT NULL DEFAULT 'want',
        rating INTEGER,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_hobbies (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_hobby_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        hobby_id INTEGER NOT NULL REFERENCES media_hobbies(id) ON DELETE CASCADE,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        log_date TEXT NOT NULL,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]

MAX_IMAGE = 5 * 1024 * 1024
MAX_VIDEO = 100 * 1024 * 1024
BOOK_STATUSES = ("reading", "finished", "want")
WATCH_KINDS = ("film", "series")
WATCH_STATUSES = ("want", "watching", "watched")
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(db.__file__)), "uploads")

# Built-in quotes & jokes — a fixed local list, labelled "built-in" in the UI.
QUOTES = [
    ("পড়া হলো মনের খাবার।", "Reading is food for the mind."),
    ("ছোট ছোট অভ্যাসই বড় পরিবর্তন আনে।", "Small habits bring big change."),
    ("আজকের এক পাতা, আগামীকালের জ্ঞান।", "One page today, knowledge tomorrow."),
    ("হাসি হলো সবচেয়ে সস্তা ওষুধ।", "Laughter is the cheapest medicine."),
    ("শখ মানে নিজের জন্য সময়।", "A hobby means time for yourself."),
    ("যে হাঁটে, সে পৌঁছায়।", "Whoever walks, arrives."),
]
JOKES = [
    ("শিক্ষক: পড়া করেছ? ছাত্র: স্যার, বইটা ঘুমিয়ে গেছে, তাই আমিও ঘুমিয়ে গেছি!",
     "Teacher: Did you study? Student: Sir, the book fell asleep, so I did too!"),
    ("বন্ধু: তোর ফোনে চার্জ কত? আমি: ১%… ঠিক আমার ধৈর্যের মতো।",
     "Friend: How much charge is left? Me: 1%… just like my patience."),
    ("আমি ব্যায়াম করি — প্রতিদিন মোবাইল চার্জার খুঁজে হাঁটি!",
     "I exercise every day — by walking around looking for my phone charger!"),
    ("বই পড়া ভালো, তবে বইয়ের নিচে মোবাইল লুকিয়ে পড়া আরও ভালো!",
     "Reading books is good, but reading with a phone hidden under the book is better!"),
]


def _t(bn, en, lang):
    return bn if lang == "bn" else en


# ------------------------------------------------------- upload
# NOTE on uploads: the v2 contract suggests multipart via h.parse_multipart,
# but neither works through the v2 loader as shipped — the loader calls
# handler._json_body() for every POST/PUT/DELETE before routing, and that
# raises "invalid JSON body" on a multipart body (server.py _dispatch turns
# it into a 400). server.py is off-limits to edit, so this module accepts
# the file as base64 inside a JSON body instead: {"title", "filename",
# "data"}. Magic-byte and size checks are identical to v1's.
import base64 as _b64


def _decode_upload(body):
    filename = clean_str(body.get("filename"), 200, required=True, name="filename")
    raw = body.get("data")
    if not isinstance(raw, str) or not raw:
        raise ValueError("data (base64 file) is required")
    if "," in raw:  # tolerate a data: URL prefix from FileReader
        raw = raw.split(",", 1)[1]
    try:
        data = _b64.b64decode(raw, validate=True)
    except Exception:
        raise ValueError("data is not valid base64")
    return filename, data


def _media_ext_for(data, filename):
    """(kind, ext) by magic bytes, mirroring v1's image_ext_for/video_ext_for."""
    ext = (filename.rsplit(".", 1)[-1].lower() if "." in filename else "")
    if ext == "jpg":
        ext = "jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "photo", "png"
    if data[:3] == b"\xff\xd8\xff":
        return "photo", "jpg"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "photo", "gif"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "photo", "webp"
    if ext in ("mp4", "mov") and len(data) >= 12 and data[4:8] == b"ftyp":
        return "video", ext
    if data[:4] == b"\x1a\x45\xdf\xa3" and ext == "webm":
        return "video", "webm"
    return None, None


def _save_upload(data, ext):
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    name = secrets.token_hex(16) + "." + ext
    with open(os.path.join(UPLOAD_DIR, name), "wb") as f:
        f.write(data)
    return "/uploads/" + name, name


def _delete_upload_file(url):
    try:
        if url and url.startswith("/uploads/"):
            name = os.path.basename(url)
            if name and ".." not in name and "/" not in name:
                p = os.path.join(UPLOAD_DIR, name)
                if os.path.isfile(p):
                    os.remove(p)
    except OSError:
        pass


ROUTES = [
    ("POST", "/api/v2/media/upload", "upload_media"),
    ("GET", "/api/v2/media/library", "list_library"),
    ("DELETE", "/api/v2/media/library/{id}", "delete_media"),
    ("GET", "/api/v2/media/books", "list_books"),
    ("POST", "/api/v2/media/books", "create_book"),
    ("PUT", "/api/v2/media/books/{id}", "update_book"),
    ("DELETE", "/api/v2/media/books/{id}", "delete_book"),
    ("GET", "/api/v2/media/watchlist", "list_watch"),
    ("POST", "/api/v2/media/watchlist", "create_watch"),
    ("PUT", "/api/v2/media/watchlist/{id}", "update_watch"),
    ("DELETE", "/api/v2/media/watchlist/{id}", "delete_watch"),
    ("GET", "/api/v2/media/hobbies", "list_hobbies"),
    ("POST", "/api/v2/media/hobbies", "create_hobby"),
    ("DELETE", "/api/v2/media/hobbies/{id}", "delete_hobby"),
    ("GET", "/api/v2/media/hobbies/{id}/logs", "list_logs"),
    ("POST", "/api/v2/media/hobbies/{id}/logs", "add_log"),
    ("DELETE", "/api/v2/media/logs/{id}", "delete_log"),
    ("GET", "/api/v2/media/quotes", "list_quotes"),
    ("GET", "/api/v2/media/quotes/random", "random_quote"),
    ("GET", "/api/v2/media/summary", "monthly_summary"),
]


# ---------------------------------------------------------------- library
def upload_media(h, user, body, query, params):
    """JSON body: {"title", "filename", "data": base64}. See note above."""
    filename, data = _decode_upload(body)
    kind, ext = _media_ext_for(data, filename)
    if kind is None:
        raise ValueError("unsupported file type (photo: png/jpg/gif/webp, video: mp4/webm/mov)")
    limit = MAX_IMAGE if kind == "photo" else MAX_VIDEO
    if len(data) > limit:
        raise ValueError("file too large (photo <= 5 MB, video <= 100 MB)")
    title = clean_str(body.get("title"), 200, name="title")
    url, saved_name = _save_upload(data, ext)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO media_items (user_id, kind, title, url, filename, size)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], kind, title, url, saved_name, len(data)))
        audit_action(conn, user["id"], "media_upload", "%s %s" % (kind, saved_name))
        conn.commit()
        row = conn.execute("SELECT * FROM media_items WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def list_library(h, user, body, query, params):
    limit, offset = page_params(query)
    kind = query.get("kind", [""])[0]
    conn = db.get_conn()
    try:
        if kind in ("photo", "video"):
            rows = conn.execute(
                "SELECT * FROM media_items WHERE user_id=? AND kind=? "
                "ORDER BY id DESC LIMIT ? OFFSET ?",
                (user["id"], kind, limit, offset)).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM media_items WHERE user_id=? "
                "ORDER BY id DESC LIMIT ? OFFSET ?",
                (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def delete_media(h, user, body, query, params):
    conn = db.get_conn()
    try:
        try:
            mid = int(params.get("id"))
        except (TypeError, ValueError):
            raise ValueError("invalid id")
        row = own_row(conn, "media_items", mid, user["id"])
        _delete_upload_file(row["url"])
        conn.execute("DELETE FROM media_items WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- books
def list_books(h, user, body, query, params):
    limit, offset = page_params(query)
    status = query.get("status", [""])[0]
    conn = db.get_conn()
    try:
        if status in BOOK_STATUSES:
            rows = conn.execute(
                "SELECT * FROM media_books WHERE user_id=? AND status=? "
                "ORDER BY id DESC LIMIT ? OFFSET ?",
                (user["id"], status, limit, offset)).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM media_books WHERE user_id=? "
                "ORDER BY id DESC LIMIT ? OFFSET ?",
                (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def _read_book_fields(body):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    author = clean_str(body.get("author"), 100, name="author")
    status = clean_enum(body.get("status"), BOOK_STATUSES, name="status", default="reading")
    progress = clean_int(body.get("progress"), "progress", minimum=0, maximum=100, default=0)
    if status == "finished":
        progress = 100
    return title, author, status, progress


def create_book(h, user, body, query, params):
    title, author, status, progress = _read_book_fields(body)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO media_books (user_id, title, author, status, progress)"
            " VALUES (?, ?, ?, ?, ?)", (user["id"], title, author, status, progress))
        conn.commit()
        row = conn.execute("SELECT * FROM media_books WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def update_book(h, user, body, query, params):
    conn = db.get_conn()
    try:
        try:
            bid = int(params.get("id"))
        except (TypeError, ValueError):
            raise ValueError("invalid id")
        row = own_row(conn, "media_books", bid, user["id"])
        title, author, status, progress = _read_book_fields(body)
        conn.execute(
            "UPDATE media_books SET title=?, author=?, status=?, progress=? WHERE id=?",
            (title, author, status, progress, row["id"]))
        conn.commit()
        row = conn.execute("SELECT * FROM media_books WHERE id=?", (row["id"],)).fetchone()
        return ok({"item": dict(row)})
    finally:
        conn.close()


def delete_book(h, user, body, query, params):
    conn = db.get_conn()
    try:
        try:
            bid = int(params.get("id"))
        except (TypeError, ValueError):
            raise ValueError("invalid id")
        row = own_row(conn, "media_books", bid, user["id"])
        conn.execute("DELETE FROM media_books WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- watchlist
def list_watch(h, user, body, query, params):
    limit, offset = page_params(query)
    status = query.get("status", [""])[0]
    conn = db.get_conn()
    try:
        if status in WATCH_STATUSES:
            rows = conn.execute(
                "SELECT * FROM media_watch WHERE user_id=? AND status=? "
                "ORDER BY id DESC LIMIT ? OFFSET ?",
                (user["id"], status, limit, offset)).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM media_watch WHERE user_id=? "
                "ORDER BY id DESC LIMIT ? OFFSET ?",
                (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows),
                   "note_bn": "নামগুলো আপনি নিজে লিখেছেন — বাইরের কোনো তালিকা থেকে নেওয়া নয়।",
                   "note_en": "Titles are entered by you — not taken from any outside catalogue."})
    finally:
        conn.close()


def _read_watch_fields(body):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    kind = clean_enum(body.get("kind"), WATCH_KINDS, name="kind", default="film")
    status = clean_enum(body.get("status"), WATCH_STATUSES, name="status", default="want")
    rating = body.get("rating")
    if rating is not None and rating != "":
        rating = clean_int(rating, "rating", minimum=1, maximum=5)
    else:
        rating = None
    return title, kind, status, rating


def create_watch(h, user, body, query, params):
    title, kind, status, rating = _read_watch_fields(body)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO media_watch (user_id, title, kind, status, rating)"
            " VALUES (?, ?, ?, ?, ?)", (user["id"], title, kind, status, rating))
        conn.commit()
        row = conn.execute("SELECT * FROM media_watch WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def update_watch(h, user, body, query, params):
    conn = db.get_conn()
    try:
        try:
            wid = int(params.get("id"))
        except (TypeError, ValueError):
            raise ValueError("invalid id")
        row = own_row(conn, "media_watch", wid, user["id"])
        title, kind, status, rating = _read_watch_fields(body)
        conn.execute(
            "UPDATE media_watch SET title=?, kind=?, status=?, rating=? WHERE id=?",
            (title, kind, status, rating, row["id"]))
        conn.commit()
        row = conn.execute("SELECT * FROM media_watch WHERE id=?", (row["id"],)).fetchone()
        return ok({"item": dict(row)})
    finally:
        conn.close()


def delete_watch(h, user, body, query, params):
    conn = db.get_conn()
    try:
        try:
            wid = int(params.get("id"))
        except (TypeError, ValueError):
            raise ValueError("invalid id")
        row = own_row(conn, "media_watch", wid, user["id"])
        conn.execute("DELETE FROM media_watch WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- hobbies
def list_hobbies(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT hb.*, (SELECT COUNT(*) FROM media_hobby_logs WHERE hobby_id=hb.id) AS log_count"
            " FROM media_hobbies hb WHERE hb.user_id=? ORDER BY hb.id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_hobby(h, user, body, query, params):
    name = clean_str(body.get("name"), 100, required=True, name="name")
    conn = db.get_conn()
    try:
        cur = conn.execute("INSERT INTO media_hobbies (user_id, name) VALUES (?, ?)",
                           (user["id"], name))
        conn.commit()
        row = conn.execute("SELECT * FROM media_hobbies WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def delete_hobby(h, user, body, query, params):
    conn = db.get_conn()
    try:
        try:
            hid = int(params.get("id"))
        except (TypeError, ValueError):
            raise ValueError("invalid id")
        row = own_row(conn, "media_hobbies", hid, user["id"])
        conn.execute("DELETE FROM media_hobbies WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def _hobby_or_404(conn, user_id, hid):
    try:
        hid = int(hid)
    except (TypeError, ValueError):
        raise ValueError("invalid id")
    return own_row(conn, "media_hobbies", hid, user_id)


def list_logs(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        hobby = _hobby_or_404(conn, user["id"], params.get("id"))
        rows = conn.execute(
            "SELECT * FROM media_hobby_logs WHERE hobby_id=? AND user_id=? "
            "ORDER BY log_date DESC, id DESC LIMIT ? OFFSET ?",
            (hobby["id"], user["id"], limit, offset)).fetchall()
        return ok({"hobby": hobby, "items": row_dicts(rows)})
    finally:
        conn.close()


def add_log(h, user, body, query, params):
    conn = db.get_conn()
    try:
        hobby = _hobby_or_404(conn, user["id"], params.get("id"))
        log_date = clean_date(body.get("log_date"), name="log_date", required=True)
        notes = clean_str(body.get("notes"), 2000, required=True, name="notes")
        cur = conn.execute(
            "INSERT INTO media_hobby_logs (hobby_id, user_id, log_date, notes)"
            " VALUES (?, ?, ?, ?)", (hobby["id"], user["id"], log_date, notes))
        conn.commit()
        row = conn.execute("SELECT * FROM media_hobby_logs WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def delete_log(h, user, body, query, params):
    conn = db.get_conn()
    try:
        try:
            lid = int(params.get("id"))
        except (TypeError, ValueError):
            raise ValueError("invalid id")
        row = own_row(conn, "media_hobby_logs", lid, user["id"])
        conn.execute("DELETE FROM media_hobby_logs WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- quotes & summary
def list_quotes(h, user, body, query, params):
    lang = user.get("lang") or "en"
    items = [{"bn": bn, "en": en, "type": "quote"} for bn, en in QUOTES]
    items += [{"bn": bn, "en": en, "type": "joke"} for bn, en in JOKES]
    return ok({"items": items,
               "label_bn": "অন্তর্নির্মিত তালিকা — ইন্টারনেট থেকে নেওয়া নয়।",
               "label_en": "Built-in list — not fetched from the internet."})


def random_quote(h, user, body, query, params):
    import random
    lang = user.get("lang") or "en"
    kind = query.get("type", [""])[0]
    pool = QUOTES if kind == "quote" else JOKES if kind == "joke" else QUOTES + JOKES
    bn, en = random.choice(pool)
    return ok({"bn": bn, "en": en,
               "text": bn if lang == "bn" else en,
               "label_bn": "অন্তর্নির্মিত তালিকা থেকে",
               "label_en": "From the built-in list"})


def monthly_summary(h, user, body, query, params):
    month = query.get("month", [""])[0]
    if not month:
        month = datetime.now().strftime("%Y-%m")
    if not re.fullmatch(r"\d{4}-\d{2}", month):
        raise ValueError("month must be YYYY-MM")
    conn = db.get_conn()
    try:
        def count(sql, args):
            return conn.execute(sql, args).fetchone()[0]
        books_finished = count(
            "SELECT COUNT(*) FROM media_books WHERE user_id=? AND status='finished'"
            " AND strftime('%Y-%m', created_at)=?", (user["id"], month))
        books_reading = count(
            "SELECT COUNT(*) FROM media_books WHERE user_id=? AND status='reading'",
            (user["id"],))
        watched = count(
            "SELECT COUNT(*) FROM media_watch WHERE user_id=? AND status='watched'"
            " AND strftime('%Y-%m', created_at)=?", (user["id"], month))
        want = count(
            "SELECT COUNT(*) FROM media_watch WHERE user_id=? AND status='want'",
            (user["id"],))
        logs = count(
            "SELECT COUNT(*) FROM media_hobby_logs WHERE user_id=?"
            " AND strftime('%Y-%m', log_date)=?", (user["id"], month))
        media = count(
            "SELECT COUNT(*) FROM media_items WHERE user_id=?"
            " AND strftime('%Y-%m', created_at)=?", (user["id"], month))
        top_hobbies = conn.execute(
            "SELECT hb.name, COUNT(l.id) AS entries FROM media_hobbies hb "
            "LEFT JOIN media_hobby_logs l ON l.hobby_id=hb.id "
            "AND strftime('%Y-%m', l.log_date)=? "
            "WHERE hb.user_id=? GROUP BY hb.id ORDER BY entries DESC LIMIT 5",
            (month, user["id"])).fetchall()
        return ok({"month": month,
                   "books_finished_this_month": books_finished,
                   "books_reading": books_reading,
                   "watched_this_month": watched,
                   "watchlist_want": want,
                   "hobby_entries_this_month": logs,
                   "media_uploaded_this_month": media,
                   "top_hobbies": row_dicts(top_hobbies),
                   "note_bn": "এই সারাংশ শুধু আপনার নিজের তথ্য থেকে বানানো।",
                   "note_en": "This summary is computed only from your own data."})
    finally:
        conn.close()


# ---------------------------------------------------------------- AI intents
AI_INTENTS = [
    {"name": "watchlist_add", "bn": ["ওয়াচলিস্ট", "দেখার তালিকা"],
     "en": ["add to watchlist", "watchlist"], "fn": "ai_watchlist_add"},
    {"name": "book_add", "bn": ["বই যোগ", "পড়ার তালিকা"], "en": ["add book", "reading list", "study list"],
     "fn": "ai_book_add"},
    {"name": "new_quote", "bn": ["উক্তি", "কৌতুক", "জোকস"], "en": ["new quote", "quote", "joke"],
     "fn": "ai_new_quote"},
]


def _strip_words(message, words):
    out = message
    for w in words:
        out = re.sub(r"(?i)\b%s\b" % re.escape(w), "", out)
    return out.strip(" :।!?\"'“”")


def ai_watchlist_add(conn, user_id, message, lang):
    title = _strip_words(message, ["add to watchlist", "watchlist", "ওয়াচলিস্ট",
                                   "দেখার তালিকা", "add", "যোগ", "করো"])
    if not title:
        return {"intent": "watchlist_add",
                "reply": _t("কোন সিনেমা/সিরিজ যোগ করব? যেমন: “add to watchlist: হাওয়া”।",
                            "Which film or series? E.g. “add to watchlist: Hawa”.", lang),
                "sources": [], "preview": None}
    kind = "series" if any(w in message.lower() for w in ("series", "সিরিজ", "season")) else "film"
    # (351) The kind word is not part of the title: "Breaking Bad
    # series" is the series "Breaking Bad" — strip a trailing kind
    # word so the saved row is titled "Breaking Bad", kind "series".
    for _kw in ("series", "সিরিজ", "season", "সিজন", "film", "movie", "সিনেমা", "ছবি"):
        if title.lower().endswith(" " + _kw):
            title = title[: -len(_kw)].strip(" :—-")
            break
    if not title:
        return {"intent": "watchlist_add",
                "reply": _t("কোন সিনেমা/সিরিজ যোগ করব? যেমন: “add to watchlist: হাওয়া”।",
                            "Which film or series? E.g. “add to watchlist: Hawa”.", lang),
                "sources": [], "preview": None}
    summary = _t("ওয়াচলিস্টে যোগ: “%s” (%s)" % (title, kind),
                 "Add to watchlist: “%s” (%s)" % (title, kind), lang)
    return {"intent": "watchlist_add",
            "reply": _t("“%s” ওয়াচলিস্টে যোগ করব? অনুমোদন দিলে তবেই যোগ হবে।" % title,
                        "Shall I add “%s” to your watchlist? It is only added after you approve." % title, lang),
            "sources": [],
            "preview": {"kind": "media_watch_add", "summary": summary,
                        "payload": {"title": title, "kind": kind, "status": "want"}}}


def _book_list_target(message):
    """The list a chat message names for a book, if any.

    Returns (kind, name) where kind is 'reading'/'study' when the
    message names that kind of list, else (None, <list name>); None
    when the message names no list at all ("add book: X" — the
    preview flow). Bengali পড়ার তালিকা = reading list.
    """
    low = (message or "").lower()
    m = re.search(r"(?i)(?:to|in|into)\s+my\s+([a-z][a-z ]*?)\s+list\b", message or "")
    if m:
        name = m.group(1).strip()
        if "study" in name:
            return ("study", name)
        if "reading" in name:
            return ("reading", name)
        return (None, name)
    if "study list" in low or "study" in low and "list" in low:
        return ("study", "study")
    if "reading list" in low or "পড়ার তালিকা" in low or "পড়ার তালিকায়" in low:
        return ("reading", "reading")
    m2 = re.search(r"আমার\s*(.+?)\s*তালিকা", message or "")
    if m2:
        name = m2.group(1).strip()
        if "পড়া" in name:
            return ("reading", name)
        return (None, name)
    return None


def ai_book_add(conn, user_id, message, lang):
    # A quoted title wins: 'Atomic Habits' / "Atomic Habits" / ‘...’.
    m = re.search(r"['\"‘“]([^'\"’”]+)['\"’”]", message)
    if m:
        title = m.group(1).strip()
    else:
        title = _strip_words(message, ["add book", "book", "reading list", "বই যোগ",
                                       "পড়ার তালিকা", "বই", "add", "যোগ", "করো", "please"])
        # Drop a trailing "to/in my ..." tail ("to my reading list",
        # or a bare "to my" at the end after "reading list" was stripped).
        title = re.sub(r"(?i)\s+(to|in|into|on)\s+my\b.*$", "", title).strip()
        title = re.sub(r"(?i)\s+আমার\s+.*$", "", title).strip()
    if not title:
        return {"intent": "book_add",
                "reply": _t("কোন বই যোগ করব? যেমন: “add book: পথের পাঁচালী”।",
                            "Which book? E.g. “add book: Pather Panchali”.", lang),
                "sources": [], "preview": None}
    low = message.lower()
    list_kind = "study" if "study" in low else "reading"
    # --- named-list messages (075): the chat adds the book DIRECTLY
    # to the named list (creating it when the user has no lists at
    # all), because the user said where it goes. A named list that
    # does not exist while other lists do is NOT silently replaced by
    # another list — the chat asks instead (075 wrong-list-name).
    target = _book_list_target(message)
    if target is not None:
        kind, name = target
        lists = [dict(r) for r in conn.execute(
            "SELECT * FROM task_lists WHERE user_id=? ORDER BY id", (user_id,)).fetchall()]
        match = None
        for li in lists:
            lname = (li.get("name") or "").lower()
            if kind and (li.get("kind") == kind or kind in lname):
                match = li
                break
            if not kind and name and name.lower() in lname:
                match = li
                break
        if match is not None:
            res = execute_book_add(conn, {"id": user_id},
                                   {"title": title, "author": "", "status": "want",
                                    "progress": 0, "list_id": match["id"]})
            conn.commit()
            added = "again" if res.get("duplicate") else ""
            return {"intent": "book_add",
                    "reply": _t("“%s” %s আপনার “%s” তালিকায় যোগ করা হয়েছে।" % (title, "আবার" if added else "", match["name"]),
                                "Added “%s” to your “%s” list." % (title, match["name"]), lang),
                    "sources": [], "preview": None}
        if not lists:
            res = execute_book_add(conn, {"id": user_id},
                                   {"title": title, "author": "", "status": "want",
                                    "progress": 0,
                                    "list_kind": kind or "reading"})
            conn.commit()
            return {"intent": "book_add",
                    "reply": _t("“%s” পড়ার তালিকায় যোগ করা হয়েছে।" % title,
                                "Added “%s” to your reading list." % title, lang),
                    "sources": [], "preview": None}
        return {"intent": "book_add",
                "reply": _t("“%s” নামে কোনো তালিকা নেই। কোন তালিকায় যোগ করব?" % name,
                            "There is no list called “%s”. Which list should I add it to?" % name, lang),
                "sources": [], "preview": None}
    summary = _t("পড়ার তালিকায় যোগ: “%s”" % title,
                 "Add to reading list: “%s”" % title, lang)
    return {"intent": "book_add",
            "reply": _t("“%s” পড়ার তালিকায় যোগ করব? অনুমোদন দিলে তবেই যোগ হবে।" % title,
                        "Shall I add “%s” to your reading list? It is only added after you approve." % title, lang),
            "sources": [],
            "preview": {"kind": "media_book_add", "summary": summary,
                        "payload": {"title": title, "author": "", "status": "want",
                                    "progress": 0, "list_kind": list_kind}}}


def ai_new_quote(conn, user_id, message, lang):
    import random
    if any(w in message.lower() for w in ("joke", "জোকস", "কৌতুক")):
        bn, en = random.choice(JOKES)
        kind = "joke"
    else:
        bn, en = random.choice(QUOTES)
        kind = "quote"
    text = bn if lang == "bn" else en
    return {"intent": "new_quote",
            "reply": _t("অন্তর্নির্মিত তালিকা থেকে %s:\n“%s”" % ("কৌতুক" if kind == "joke" else "উক্তি", text),
                        "From the built-in list (%s):\n“%s”" % (kind, text), lang),
            "sources": [], "preview": None}


def execute_watch_add(conn, user, payload):
    title = clean_str(payload.get("title"), 200, required=True, name="title")
    kind = clean_enum(payload.get("kind"), WATCH_KINDS, name="kind", default="film")
    status = clean_enum(payload.get("status"), WATCH_STATUSES, name="status", default="want")
    cur = conn.execute(
        "INSERT INTO media_watch (user_id, title, kind, status) VALUES (?, ?, ?, ?)",
        (user["id"], title, kind, status))
    row = conn.execute("SELECT * FROM media_watch WHERE id=?",
                       (cur.lastrowid,)).fetchone()
    return {"watch": dict(row)}


def _shelf_book(conn, user_id, title, author, status, progress):
    """Mirror a chat-added book onto the media shelf (353): the
    reading-list UI and the book-club stats read media_books, so a
    book the AI adds must appear there as well as in the reading
    task list (075). Insert-if-absent by title — the task side
    already dedupes, and the shelf must not gain a second row on
    re-add. 2026-12-03: r3/r4 FAIL 353-chat-add-2 — the chat said
    'added' and the approve returned executed:true, but GET
    /api/v2/media/books showed nothing, because the executor only
    wrote the task list."""
    row = conn.execute(
        "SELECT id FROM media_books WHERE user_id=? AND title=?",
        (user_id, title)).fetchone()
    if row is None:
        conn.execute(
            "INSERT INTO media_books (user_id, title, author, status, progress)"
            " VALUES (?, ?, ?, ?, ?)",
            (user_id, title, author, status, progress))


def execute_book_add(conn, user, payload):
    """Add a book to the user's READING task list (kind='reading',
    find-or-create) — not to the media_books shelf. The reading list
    is where books are tracked, finished and summarised (075); the
    media shelf keeps only the media catalogue. Asking twice adds the
    book once (dedupe by title within the list). The shelf is ALSO
    written (_shelf_book): 353's reading list reads media_books, so
    a chat-added book must show up there too."""
    title = clean_str(payload.get("title"), 200, required=True, name="title")
    author = clean_str(payload.get("author"), 100, name="author")
    status = clean_enum(payload.get("status"), BOOK_STATUSES, name="status", default="want")
    progress = clean_int(payload.get("progress"), "progress", minimum=0, maximum=100, default=0)
    list_kind = clean_enum(payload.get("list_kind"), ["reading", "study", "general"],
                           name="list_kind", default="reading")
    row = None
    if payload.get("list_id") is not None:
        lid = clean_int(payload.get("list_id"), "list_id", minimum=1)
        row = conn.execute("SELECT * FROM task_lists WHERE id=? AND user_id=?",
                           (lid, user["id"])).fetchone()
        if row is None:
            raise LookupError("list not found")
    else:
        row = conn.execute("SELECT * FROM task_lists WHERE user_id=? AND kind=? ORDER BY id DESC LIMIT 1",
                           (user["id"], list_kind)).fetchone()
        if row is None:
            name = "Reading List" if list_kind == "reading" else (
                "Study List" if list_kind == "study" else "List")
            cur = conn.execute("INSERT INTO task_lists (user_id, name, kind) VALUES (?, ?, ?)",
                               (user["id"], name, list_kind))
            row = conn.execute("SELECT * FROM task_lists WHERE id=?", (cur.lastrowid,)).fetchone()
    lid = row["id"]
    existing = conn.execute("SELECT * FROM tasks WHERE user_id=? AND list_id=? AND title=?",
                            (user["id"], lid, title)).fetchone()
    if existing is not None:
        book = dict(existing)
        book["author"] = author
        book["book_status"] = status
        book["progress"] = progress
        _shelf_book(conn, user["id"], title, author, status, progress)
        return {"book": book, "task": book, "list_id": lid,
                "task_id": existing["id"], "duplicate": True}
    task_status = "done" if status == "finished" else "todo"
    notes = author
    if progress:
        notes = (notes + " — progress %d%%" % progress) if notes else ("Progress %d%%" % progress)
    cur = conn.execute(
        "INSERT INTO tasks (user_id, list_id, title, notes, priority, status, recurrence)"
        " VALUES (?, ?, ?, ?, 'medium', ?, 'none')",
        (user["id"], lid, title, notes, task_status))
    tid = cur.lastrowid
    task = conn.execute("SELECT * FROM tasks WHERE id=?", (tid,)).fetchone()
    book = dict(task)
    book["author"] = author
    book["book_status"] = status
    book["progress"] = progress
    _shelf_book(conn, user["id"], title, author, status, progress)
    return {"book": book, "task": book, "list_id": lid, "task_id": tid}


PREVIEW_EXECUTORS = {
    "media_watch_add": execute_watch_add,
    "media_book_add": execute_book_add,
}

# ================= v3 additions =================
# Generic CRUD factory (same pattern as v2, compact): every new table is
# user-scoped, parameterised, ownership-checked via own_row. All prices /
# rates / times are user-entered unless a view says "estimate" / "computed".
from modules._common import schedule_job as _v3_schedule_job
from modules._common import SCHEDULER_JOBS_DDL as _V3_JOBS_DDL
import re as _re2
from datetime import datetime as _dt2, date as _date2, timedelta as _td2


def _v3_field(body, name, spec, partial=False):
    raw = body.get(name)
    req = spec.endswith("*")
    base = spec[:-1] if req else spec
    if raw is None:
        if req and not partial:
            raise ValueError("%s is required" % name)
        return None, False
    if raw == "":
        if req and not partial:
            raise ValueError("%s is required" % name)
        return None, False
    if base == "str":
        return clean_str(raw, 200, name=name), True
    if base == "text":
        return clean_str(raw, 5000, name=name), True
    if base == "int":
        return clean_int(raw, name, minimum=-100000000, maximum=100000000), True
    if base == "posint":
        return clean_int(raw, name, minimum=0, maximum=100000000), True
    if base == "float":
        return clean_float(raw, name, minimum=-100000000, maximum=100000000), True
    if base == "posfloat":
        return clean_float(raw, name, minimum=0, maximum=100000000), True
    if base == "date":
        return clean_date(raw, name), True
    if base == "bool":
        return (1 if raw in (1, True, "1", "true") else 0), True
    if base.startswith("enum:"):
        opts = base[5:].split("|")
        return clean_enum(raw, opts, name=name, default=opts[0]), True
    raise ValueError("bad spec %s" % spec)


def _v3_payload(body, spec, partial=False):
    d = {}
    for name, sp in spec.items():
        v, present = _v3_field(body, name, sp, partial=partial)
        if present:
            d[name] = v
    return d


def _v3_list(table, view=None, parent=None, order="id DESC"):
    def fn(h, user, body, query, params):
        limit, offset = page_params(query)
        conn = db.get_conn()
        try:
            args = [user["id"]]
            sql = "SELECT * FROM %s WHERE user_id=?" % table
            if parent:
                ptable, pcol = parent
                prow = own_row(conn, ptable, clean_int(params["id"], "id", minimum=1), user["id"])
                sql += " AND %s=?" % pcol
                args.append(prow["id"])
            rows = conn.execute(sql + " ORDER BY %s LIMIT ? OFFSET ?" % order,
                                args + [limit, offset]).fetchall()
            items = [dict(r) for r in rows]
            if view:
                items = [view(conn, user["id"], it) for it in items]
            return ok({"items": items})
        finally:
            conn.close()
    return fn


def _v3_create(table, spec, key, parent=None, view=None):
    def fn(h, user, body, query, params):
        d = _v3_payload(body, spec)
        conn = db.get_conn()
        try:
            if parent:
                ptable, pcol = parent
                prow = own_row(conn, ptable, clean_int(params["id"], "id", minimum=1), user["id"])
                d[pcol] = prow["id"]
            cols = list(d.keys())
            cur = conn.execute(
                "INSERT INTO %s (user_id%s) VALUES (?%s)" % (
                    table, "".join(", " + c for c in cols),
                    "".join(", ?" for _ in cols)),
                (user["id"],) + tuple(d[c] for c in cols))
            conn.commit()
            row = conn.execute("SELECT * FROM %s WHERE id=?" % table, (cur.lastrowid,)).fetchone()
            out = dict(row)
            if view:
                out = view(conn, user["id"], out)
            return ok({key: out}, status=201)
        finally:
            conn.close()
    return fn


def _v3_get(table, key, view=None):
    def fn(h, user, body, query, params):
        rid = clean_int(params["id"], "id", minimum=1)
        conn = db.get_conn()
        try:
            row = own_row(conn, table, rid, user["id"])
            if view:
                row = view(conn, user["id"], row)
            return ok({key: row})
        finally:
            conn.close()
    return fn


def _v3_update(table, spec, key, view=None):
    def fn(h, user, body, query, params):
        rid = clean_int(params["id"], "id", minimum=1)
        d = _v3_payload(body, spec, partial=True)
        if not d:
            raise ValueError("nothing to update")
        conn = db.get_conn()
        try:
            own_row(conn, table, rid, user["id"])
            sets = ", ".join("%s=?" % k for k in d)
            conn.execute("UPDATE %s SET %s WHERE id=? AND user_id=?" % (table, sets),
                         tuple(d.values()) + (rid, user["id"]))
            conn.commit()
            row = conn.execute("SELECT * FROM %s WHERE id=?" % table, (rid,)).fetchone()
            if view:
                row = view(conn, user["id"], dict(row))
            return ok({key: dict(row)})
        finally:
            conn.close()
    return fn


def _v3_delete(table):
    def fn(h, user, body, query, params):
        rid = clean_int(params["id"], "id", minimum=1)
        conn = db.get_conn()
        try:
            own_row(conn, table, rid, user["id"])
            conn.execute("DELETE FROM %s WHERE id=? AND user_id=?" % table, (rid, user["id"]))
            conn.commit()
            return ok({"deleted": True})
        finally:
            conn.close()
    return fn


def _v3_days_left(dstr):
    if not dstr:
        return None
    try:
        return (_date2.fromisoformat(dstr) - _date2.today()).days
    except ValueError:
        return None


_RUNAT_RE = _re2.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$")


def _v3_clean_run_at(body):
    s = clean_str(body.get("run_at"), 19, required=True, name="run_at")
    if not _RUNAT_RE.match(s):
        raise ValueError("run_at must be YYYY-MM-DD HH:MM:SS")
    _dt2.strptime(s, "%Y-%m-%d %H:%M:%S")
    return s


def _v3_schedule_for(h, user, body, kind, payload):
    run_at = _v3_clean_run_at(body)
    repeat = clean_enum(body.get("repeat"), ["once", "daily", "weekly"], name="repeat", default="once")
    conn = db.get_conn()
    try:
        jid = _v3_schedule_job(conn, user["id"], kind, payload, run_at, repeat)
        audit_action(conn, user["id"], "schedule_" + kind, str(jid))
        conn.commit()
        row = conn.execute("SELECT * FROM scheduler_jobs WHERE id=?", (jid,)).fetchone()
        return ok({"job": dict(row)}, status=201)
    finally:
        conn.close()


def _v3_list_jobs(prefix):
    def fn(h, user, body, query, params):
        conn = db.get_conn()
        try:
            conn.execute(_V3_JOBS_DDL)
            rows = conn.execute(
                "SELECT * FROM scheduler_jobs WHERE user_id=? AND kind LIKE ? ORDER BY run_at ASC",
                (user["id"], prefix + "%")).fetchall()
            return ok({"items": row_dicts(rows)})
        finally:
            conn.close()
    return fn


def _v3_reminder(conn, user, payload, title):
    uid = user["id"] if isinstance(user, dict) else user
    conn.execute("INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
                 (uid, title, payload.get("due_at") or payload.get("run_at")))
    conn.commit()
    return {"reminder_created": True, "title": title}


TABLES += [
    """CREATE TABLE IF NOT EXISTS media_privacy_searches (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        query_text TEXT NOT NULL, results_count INTEGER NOT NULL DEFAULT 0,
        checked_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_quarantine (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        filename TEXT NOT NULL, url TEXT NOT NULL DEFAULT '',
        verdict TEXT NOT NULL DEFAULT 'low', score INTEGER NOT NULL DEFAULT 0,
        reasons TEXT NOT NULL DEFAULT '[]', status TEXT NOT NULL DEFAULT 'quarantined',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_watch_tags (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        watch_id INTEGER NOT NULL, genre TEXT NOT NULL DEFAULT '',
        mood TEXT NOT NULL DEFAULT '', family_friendly INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE(user_id, watch_id)
    )""",
    """CREATE TABLE IF NOT EXISTS media_audiobook_marks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        audiobook_id INTEGER NOT NULL, at_min INTEGER NOT NULL DEFAULT 0,
        label TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_audiobook_files (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        audiobook_id INTEGER NOT NULL, filename TEXT NOT NULL,
        stored_url TEXT NOT NULL DEFAULT '', size_bytes INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_sports_favs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        team TEXT NOT NULL,
        league TEXT NOT NULL,
        season INTEGER NOT NULL DEFAULT 2026,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_sports_results (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        sport TEXT NOT NULL,
        team1 TEXT NOT NULL,
        team2 TEXT NOT NULL,
        score1 INTEGER,
        score2 INTEGER,
        match_date TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_playlists (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT,
        mood TEXT,
        activity TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_playlist_tracks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        playlist_id INTEGER,
        title TEXT,
        artist TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_teams (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        team TEXT,
        sport TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_matches (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        team_id INTEGER,
        opponent TEXT,
        match_date TEXT,
        venue TEXT,
        score TEXT,
        highlights TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_recipes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT,
        ingredients TEXT,
        steps TEXT,
        servings INTEGER,
        health_tags TEXT,
        prep_min INTEGER,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_menus (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        week_start TEXT,
        day TEXT,
        meal TEXT,
        recipe_id INTEGER,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_craft_lessons (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        skill TEXT,
        level TEXT,
        steps TEXT,
        materials TEXT,
        progress INTEGER,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_games (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT,
        genre TEXT,
        weekly_limit_min INTEGER,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_game_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        game_id INTEGER,
        session_date TEXT,
        minutes INTEGER,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_plants (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT,
        water_interval_days INTEGER,
        last_watered TEXT,
        last_fertilised TEXT,
        health_note TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_photo_lessons (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        topic TEXT,
        level TEXT,
        tips TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_albums (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_album_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        album_id INTEGER,
        media_item_id INTEGER,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_instruments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        instrument TEXT,
        level TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_practice (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        instrument_id INTEGER,
        practice_date TEXT,
        minutes INTEGER,
        piece TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_sports (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        sport TEXT,
        partners TEXT,
        equipment TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_sport_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        sport_id INTEGER,
        session_date TEXT,
        minutes INTEGER,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_weekly_plans (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        week_start TEXT,
        day TEXT,
        activity_type TEXT,
        title TEXT,
        cost_estimate REAL,
        mood TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_audiobooks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT,
        author TEXT,
        duration_min INTEGER,
        progress_min INTEGER,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_festivals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        festival TEXT,
        festival_date TEXT,
        budget REAL,
        activities TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT,
        place TEXT,
        event_date TEXT,
        category TEXT,
        ticket_price REAL,
        attended INTEGER,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_puzzle_attempts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        puzzle_key TEXT,
        solved INTEGER,
        seconds INTEGER,
        attempt_date TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_pets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT,
        pet_type TEXT,
        food TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_pet_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        pet_id INTEGER,
        kind TEXT,
        record_date TEXT,
        detail TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_shows (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        artist TEXT,
        title TEXT,
        show_date TEXT,
        link TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_show_moments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        show_id INTEGER,
        moment TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS media_journal (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        entry_date TEXT,
        text TEXT,
        mood TEXT,
        favourite INTEGER,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]


# ---------- built-in puzzles (local list, like quotes) ----------
PUZZLES = [
    ("p1", "আমি সব সময় আসি, কিন্তু কখনো পৌঁছাই না। আমি কে? / I always come but never arrive. What am I?",
     "আগামীকাল / Tomorrow"),
    ("p2", "কী জিনিস যত বেশি শুকায়, তত বেশি ভিজে যায়? / What gets wetter the more it dries?",
     "তোয়ালে / A towel"),
    ("p3", "৩ + ৩ × ৩ − ৩ = ? / What is 3 + 3 × 3 − 3?",
     "৯ / 9 (গুণ আগে / multiplication first)"),
    ("p4", "কোন মাসে ২৮ দিন থাকে? / Which month has 28 days?",
     "সব মাসেই / Every month"),
    ("p5", "আমি কথা বলি না, তবু সবাই আমার কথা শোনে। আমি কে? / I never speak, yet everyone listens to me. What am I?",
     "বই / A book"),
    ("p6", "১, ১, ২, ৩, ৫, ৮, … পরের সংখ্যা কত? / 1, 1, 2, 3, 5, 8, … what comes next?",
     "১৩ / 13 (ফিবোনাচ্চি / Fibonacci)"),
    ("p7", "কী ভাঙলে শব্দ হয় না, কিন্তু সবাই শুনতে পায়? / What breaks silently but everyone hears it?",
     "নীরবতা / Silence"),
    ("p8", "একটি ঘরে ১০টি মোমবাতি জ্বলছে, ৩টি নিভে গেল। কটি বাকি? / 10 candles burn, 3 go out. How many remain?",
     "১০টি — নেভা মোমবাতিও ঘরেই আছে / 10 — the blown-out ones are still in the room"),
]


def _game_view(conn, uid, d):
    d = dict(d)
    week_ago = (_date2.today() - _td2(days=7)).isoformat()
    mins = conn.execute("SELECT COALESCE(SUM(minutes),0) FROM media_game_sessions WHERE user_id=? AND game_id=? AND session_date>=?",
                        (uid, d["id"], week_ago)).fetchone()[0]
    d["minutes_last_7d"] = mins
    d["over_weekly_limit"] = d.get("weekly_limit_min") is not None and mins > d["weekly_limit_min"]
    return d


def _plant_view(conn, uid, d):
    d = dict(d)
    d["next_watering"] = None; d["needs_water"] = False
    if d.get("last_watered") and d.get("water_interval_days"):
        try:
            nxt = _date2.fromisoformat(d["last_watered"]) + _td2(days=d["water_interval_days"])
            d["next_watering"] = nxt.isoformat()
            d["needs_water"] = nxt <= _date2.today()
        except ValueError:
            pass
    return d


def _audiobook_view(conn, uid, d):
    d = dict(d)
    if d.get("duration_min"):
        d["progress_pct"] = round(100 * (d.get("progress_min") or 0) / d["duration_min"], 1)
        d["remaining_min"] = d["duration_min"] - (d.get("progress_min") or 0)
    else:
        d["progress_pct"] = None; d["remaining_min"] = None
    return d


# ---------- daily puzzle (deterministic by date, built-in only) ----------
def daily_puzzle(h, user, body, query, params):
    day = (query.get("date", [""])[0] or "").strip() or _date2.today().isoformat()
    clean_date(day, "date", required=True)
    idx = _date2.fromisoformat(day).toordinal() % len(PUZZLES)
    key, q, _a = PUZZLES[idx]
    show = (query.get("answer", [""])[0] or "") == "1"
    return ok({"date": day, "key": key, "question": q,
               "answer": _a if show else None,
               "label_en": "Built-in puzzle — answer only shown when you ask for it.",
               "label_bn": "অন্তর্নির্মিত ধাঁধা — উত্তর শুধু চাইলে দেখানো হয়।"})


def list_puzzles(h, user, body, query, params):
    return ok({"items": [{"key": k, "question": q} for k, q, _a in PUZZLES],
               "label_en": "Built-in puzzles, no internet needed.",
               "label_bn": "অন্তর্নির্মিত ধাঁধা, ইন্টারনেট লাগে না।"})


# ---------- journal mood summary ----------
def journal_mood_summary(h, user, body, query, params):
    month = (query.get("month", [""])[0] or "").strip() or _date2.today().strftime("%Y-%m")
    if not _re2.match(r"^\d{4}-(0[1-9]|1[0-2])$", month):
        raise ValueError("month must be YYYY-MM")
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT mood, COUNT(*) n FROM media_journal WHERE user_id=? AND strftime('%Y-%m', entry_date)=? GROUP BY mood ORDER BY n DESC",
            (user["id"], month)).fetchall()
        favs = conn.execute(
            "SELECT * FROM media_journal WHERE user_id=? AND favourite=1 ORDER BY entry_date DESC LIMIT 10",
            (user["id"],)).fetchall()
        return ok({"month": month, "by_mood": row_dicts(rows), "favourites": row_dicts(favs),
                   "note_en": "From your own journal entries only.",
                   "note_bn": "শুধু আপনার নিজের ডায়েরি থেকে।"})
    finally:
        conn.close()


# ---------- audiobook listening plan ----------
def audiobook_plan(h, user, body, query, params):
    aid = clean_int(params["id"], "id", minimum=1)
    daily = clean_int(query.get("daily_min", ["30"])[0] if query.get("daily_min") else "30", "daily_min", minimum=1, maximum=1440)
    conn = db.get_conn()
    try:
        row = own_row(conn, "media_audiobooks", aid, user["id"])
        d = _audiobook_view(conn, user["id"], dict(row))
        remaining = d.get("remaining_min") or 0
        days = -(-remaining // daily) if remaining else 0
        return ok({"audiobook": d, "daily_min": daily, "days_to_finish": days,
                   "finish_date": (_date2.today() + _td2(days=days)).isoformat() if days else _date2.today().isoformat(),
                   "note_en": "Plan from your own progress and daily minutes — no catalogue is used.",
                   "note_bn": "আপনার নিজের অগ্রগতি ও দৈনিক মিনিট থেকে পরিকল্পনা।"})
    finally:
        conn.close()


# ---------- scheduler ----------
def plant_schedule_water(h, user, body, query, params):
    pid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        plant = own_row(conn, "media_plants", pid, user["id"])
    finally:
        conn.close()
    payload = {"plant_id": pid, "title": "Water the plant: %s" % plant["name"]}
    return _v3_schedule_for(h, user, body, "media_plant_water_reminder", payload)


def pet_schedule_care(h, user, body, query, params):
    pid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        pet = own_row(conn, "media_pets", pid, user["id"])
    finally:
        conn.close()
    kind = clean_str(body.get("kind"), 100, name="kind") or "care"
    payload = {"pet_id": pid, "title": "Pet care (%s): %s" % (kind, pet["name"])}
    return _v3_schedule_for(h, user, body, "media_pet_care_reminder", payload)


def instrument_schedule_practice(h, user, body, query, params):
    iid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        inst = own_row(conn, "media_instruments", iid, user["id"])
    finally:
        conn.close()
    payload = {"instrument_id": iid, "title": "Practice: %s" % inst["instrument"]}
    return _v3_schedule_for(h, user, body, "media_practice_reminder", payload)


list_scheduled_jobs = _v3_list_jobs("media_")


def _exec_plant(conn, user, payload):
    return _v3_reminder(conn, user, payload, payload.get("title") or "Water the plant")


def _exec_pet(conn, user, payload):
    return _v3_reminder(conn, user, payload, payload.get("title") or "Pet care reminder")


def _exec_practice(conn, user, payload):
    return _v3_reminder(conn, user, payload, payload.get("title") or "Practice reminder")


SCHEDULED_ACTIONS = {
    "media_plant_water_reminder": _exec_plant,
    "media_pet_care_reminder": _exec_pet,
    "media_practice_reminder": _exec_practice,
}

# ---------- v3 AI intents + previews ----------
AI_INTENTS += [
    {"name": "media_playlist_create", "bn": ["প্লেলিস্ট বানাও", "গানের তালিকা"],
     "en": ["make a playlist", "create a playlist", "playlist for"], "fn": "ai_playlist_create"},
    {"name": "media_journal_add", "bn": ["ডায়েরিতে লেখো", "আজকের ডায়েরি"],
     "en": ["add to my diary", "journal entry", "write in my diary"], "fn": "ai_journal_add"},
    {"name": "media_recipe_add", "bn": ["রেসিপি যোগ", "রান্নার রেসিপি"],
     "en": ["add a recipe", "save this recipe"], "fn": "ai_recipe_add"},
]


def ai_playlist_create(conn, user_id, message, lang):
    low = message.lower()
    if "make a playlist" not in low and "create a playlist" not in low and "প্লেলিস্ট বানাও" not in message:
        return None
    mood = "calm"
    for m in ("happy", "calm", "sad", "energetic", "focus", "sleep"):
        if m in low:
            mood = m
    bn = lang == "bn"
    summary = ("Playlist draft (%s mood) — your own song titles only; nothing plays or streams from here. Approve to save it."
               % mood if not bn else
               "প্লেলিস্টের খসড়া (%s) — শুধু আপনার নিজের গানের নাম; এখান থেকে কিছু বাজে না। অনুমোদন করলে সংরক্ষণ হবে।" % mood)
    return {"intent": "media_playlist_create", "reply": summary, "sources": [],
            "preview": {"kind": "media_playlist_create", "summary": summary,
                        "payload": {"name": "%s playlist" % mood.title(), "mood": mood}}}


def ai_journal_add(conn, user_id, message, lang):
    low = message.lower()
    if "add to my diary" not in low and "journal entry" not in low and "ডায়েরিতে লেখো" not in message:
        return None
    m = _re2.search(r"(?:diary|journal|ডায়েরিতে)\s*[:\-]?\s*(.+)", message, _re2.IGNORECASE)
    text = m.group(1).strip() if m else ""
    if not text:
        return None
    bn = lang == "bn"
    summary = ("Diary draft — saved only after you approve. / ডায়েরির খসড়া — অনুমোদন করলে তবেই সংরক্ষণ হবে।")
    return {"intent": "media_journal_add", "reply": summary, "sources": [],
            "preview": {"kind": "media_journal_add", "summary": summary,
                        "payload": {"text": text, "mood": "calm"}}}


def ai_recipe_add(conn, user_id, message, lang):
    low = message.lower()
    if "add a recipe" not in low and "রেসিপি যোগ" not in message:
        return None
    m = _re2.search(r"(?:add a recipe|রেসিপি যোগ)\s*[:\-]?\s*(.+)", message, _re2.IGNORECASE)
    title = m.group(1).strip() if m else ""
    if not title:
        return None
    bn = lang == "bn"
    summary = ("Recipe draft '%s' — add ingredients and steps on the Entertainment page after approving."
               % title if not bn else
               "'%s' রেসিপির খসড়া — অনুমোদনের পর উপকরণ ও ধাপ যোগ করুন।" % title)
    return {"intent": "media_recipe_add", "reply": summary, "sources": [],
            "preview": {"kind": "media_recipe_add", "summary": summary,
                        "payload": {"title": title, "ingredients": "", "steps": ""}}}


def _exec_playlist(conn, user, payload):
    name = clean_str(payload.get("name"), 200, required=True, name="name")
    mood = clean_enum(payload.get("mood"), ["happy", "calm", "sad", "energetic", "focus", "sleep", "other"], name="mood", default="calm")
    cur = conn.execute("INSERT INTO media_playlists (user_id, name, mood) VALUES (?, ?, ?)", (user["id"], name, mood))
    row = conn.execute("SELECT * FROM media_playlists WHERE id=?", (cur.lastrowid,)).fetchone()
    return {"playlist": dict(row)}


def _exec_journal(conn, user, payload):
    text = clean_str(payload.get("text"), 5000, required=True, name="text")
    mood = clean_enum(payload.get("mood"), ["happy", "calm", "sad", "tired", "excited", "other"], name="mood", default="calm")
    cur = conn.execute("INSERT INTO media_journal (user_id, entry_date, text, mood) VALUES (?, date('now'), ?, ?)",
                       (user["id"], text, mood))
    row = conn.execute("SELECT * FROM media_journal WHERE id=?", (cur.lastrowid,)).fetchone()
    return {"journal": dict(row)}


def _exec_recipe(conn, user, payload):
    title = clean_str(payload.get("title"), 200, required=True, name="title")
    cur = conn.execute("INSERT INTO media_recipes (user_id, title, ingredients, steps) VALUES (?, ?, ?, ?)",
                       (user["id"], title, clean_str(payload.get("ingredients"), 5000, name="ingredients"),
                        clean_str(payload.get("steps"), 5000, name="steps")))
    row = conn.execute("SELECT * FROM media_recipes WHERE id=?", (cur.lastrowid,)).fetchone()
    return {"recipe": dict(row)}


PREVIEW_EXECUTORS.update({
    "media_playlist_create": _exec_playlist,
    "media_journal_add": _exec_journal,
    "media_recipe_add": _exec_recipe,
})

list_playlist = _v3_list("media_playlists", view=None)
create_playlist = _v3_create("media_playlists", {'name': 'str*', 'mood': 'enum:happy|calm|sad|energetic|focus|sleep|other', 'activity': 'enum:reading|exercise|sleep|work|travel|other', 'note': 'text'}, "playlist", view=None)
get_playlist = _v3_get("media_playlists", "playlist", view=None)
update_playlist = _v3_update("media_playlists", {'name': 'str*', 'mood': 'enum:happy|calm|sad|energetic|focus|sleep|other', 'activity': 'enum:reading|exercise|sleep|work|travel|other', 'note': 'text'}, "playlist", view=None)
delete_playlist = _v3_delete("media_playlists")

list_playlist_track = _v3_list("media_playlist_tracks", view=None, parent=('media_playlists', 'playlist_id'))
create_playlist_track = _v3_create("media_playlist_tracks", {'title': 'str*', 'artist': 'str', 'note': 'text'}, "playlist_track", parent=('media_playlists', 'playlist_id'), view=None)
get_playlist_track = _v3_get("media_playlist_tracks", "playlist_track", view=None)
update_playlist_track = _v3_update("media_playlist_tracks", {'title': 'str*', 'artist': 'str', 'note': 'text'}, "playlist_track", view=None)
delete_playlist_track = _v3_delete("media_playlist_tracks")

list_team = _v3_list("media_teams", view=None)
create_team = _v3_create("media_teams", {'team': 'str*', 'sport': 'enum:cricket|football|other', 'note': 'text'}, "team", view=None)
get_team = _v3_get("media_teams", "team", view=None)
update_team = _v3_update("media_teams", {'team': 'str*', 'sport': 'enum:cricket|football|other', 'note': 'text'}, "team", view=None)
delete_team = _v3_delete("media_teams")

list_match = _v3_list("media_matches", view=None, parent=('media_teams', 'team_id'))
create_match = _v3_create("media_matches", {'opponent': 'str*', 'match_date': 'str', 'venue': 'str', 'score': 'str', 'highlights': 'text', 'note': 'text'}, "match", parent=('media_teams', 'team_id'), view=None)
get_match = _v3_get("media_matches", "match", view=None)
update_match = _v3_update("media_matches", {'opponent': 'str*', 'match_date': 'str', 'venue': 'str', 'score': 'str', 'highlights': 'text', 'note': 'text'}, "match", view=None)
delete_match = _v3_delete("media_matches")

list_recipe = _v3_list("media_recipes", view=None)
create_recipe = _v3_create("media_recipes", {'title': 'str*', 'ingredients': 'text*', 'steps': 'text*', 'servings': 'posint', 'health_tags': 'text', 'prep_min': 'posint', 'note': 'text'}, "recipe", view=None)
get_recipe = _v3_get("media_recipes", "recipe", view=None)
update_recipe = _v3_update("media_recipes", {'title': 'str*', 'ingredients': 'text*', 'steps': 'text*', 'servings': 'posint', 'health_tags': 'text', 'prep_min': 'posint', 'note': 'text'}, "recipe", view=None)
delete_recipe = _v3_delete("media_recipes")

list_menu = _v3_list("media_menus", view=None)
create_menu = _v3_create("media_menus", {'week_start': 'date', 'day': 'enum:mon|tue|wed|thu|fri|sat|sun', 'meal': 'enum:breakfast|lunch|dinner|snack', 'recipe_id': 'posint', 'note': 'text'}, "menu", view=None)
get_menu = _v3_get("media_menus", "menu", view=None)
update_menu = _v3_update("media_menus", {'week_start': 'date', 'day': 'enum:mon|tue|wed|thu|fri|sat|sun', 'meal': 'enum:breakfast|lunch|dinner|snack', 'recipe_id': 'posint', 'note': 'text'}, "menu", view=None)
delete_menu = _v3_delete("media_menus")

list_craft_lesson = _v3_list("media_craft_lessons", view=None)
create_craft_lesson = _v3_create("media_craft_lessons", {'skill': 'str*', 'level': 'enum:beginner|intermediate|advanced', 'steps': 'text', 'materials': 'text', 'progress': 'posint', 'note': 'text'}, "craft_lesson", view=None)
get_craft_lesson = _v3_get("media_craft_lessons", "craft_lesson", view=None)
update_craft_lesson = _v3_update("media_craft_lessons", {'skill': 'str*', 'level': 'enum:beginner|intermediate|advanced', 'steps': 'text', 'materials': 'text', 'progress': 'posint', 'note': 'text'}, "craft_lesson", view=None)
delete_craft_lesson = _v3_delete("media_craft_lessons")

list_game = _v3_list("media_games", view=_game_view)
create_game = _v3_create("media_games", {'name': 'str*', 'genre': 'str', 'weekly_limit_min': 'posint', 'note': 'text'}, "game", view=_game_view)
get_game = _v3_get("media_games", "game", view=_game_view)
update_game = _v3_update("media_games", {'name': 'str*', 'genre': 'str', 'weekly_limit_min': 'posint', 'note': 'text'}, "game", view=_game_view)
delete_game = _v3_delete("media_games")

list_game_session = _v3_list("media_game_sessions", view=None, parent=('media_games', 'game_id'))
create_game_session = _v3_create("media_game_sessions", {'session_date': 'date*', 'minutes': 'posint*', 'note': 'text'}, "game_session", parent=('media_games', 'game_id'), view=None)
get_game_session = _v3_get("media_game_sessions", "game_session", view=None)
update_game_session = _v3_update("media_game_sessions", {'session_date': 'date*', 'minutes': 'posint*', 'note': 'text'}, "game_session", view=None)
delete_game_session = _v3_delete("media_game_sessions")

list_plant = _v3_list("media_plants", view=_plant_view)
create_plant = _v3_create("media_plants", {'name': 'str*', 'water_interval_days': 'posint', 'last_watered': 'date', 'last_fertilised': 'date', 'health_note': 'text', 'note': 'text'}, "plant", view=_plant_view)
get_plant = _v3_get("media_plants", "plant", view=_plant_view)
update_plant = _v3_update("media_plants", {'name': 'str*', 'water_interval_days': 'posint', 'last_watered': 'date', 'last_fertilised': 'date', 'health_note': 'text', 'note': 'text'}, "plant", view=_plant_view)
delete_plant = _v3_delete("media_plants")

list_photo_lesson = _v3_list("media_photo_lessons", view=None)
create_photo_lesson = _v3_create("media_photo_lessons", {'topic': 'str*', 'level': 'enum:beginner|intermediate|advanced', 'tips': 'text', 'note': 'text'}, "photo_lesson", view=None)
get_photo_lesson = _v3_get("media_photo_lessons", "photo_lesson", view=None)
update_photo_lesson = _v3_update("media_photo_lessons", {'topic': 'str*', 'level': 'enum:beginner|intermediate|advanced', 'tips': 'text', 'note': 'text'}, "photo_lesson", view=None)
delete_photo_lesson = _v3_delete("media_photo_lessons")

list_album = _v3_list("media_albums", view=None)
create_album = _v3_create("media_albums", {'name': 'str*', 'note': 'text'}, "album", view=None)
get_album = _v3_get("media_albums", "album", view=None)
update_album = _v3_update("media_albums", {'name': 'str*', 'note': 'text'}, "album", view=None)
delete_album = _v3_delete("media_albums")

list_album_item = _v3_list("media_album_items", view=None, parent=('media_albums', 'album_id'))
create_album_item = _v3_create("media_album_items", {'media_item_id': 'posint', 'note': 'text'}, "album_item", parent=('media_albums', 'album_id'), view=None)
get_album_item = _v3_get("media_album_items", "album_item", view=None)
update_album_item = _v3_update("media_album_items", {'media_item_id': 'posint', 'note': 'text'}, "album_item", view=None)
delete_album_item = _v3_delete("media_album_items")

list_instrument = _v3_list("media_instruments", view=None)
create_instrument = _v3_create("media_instruments", {'instrument': 'str*', 'level': 'enum:beginner|intermediate|advanced', 'note': 'text'}, "instrument", view=None)
get_instrument = _v3_get("media_instruments", "instrument", view=None)
update_instrument = _v3_update("media_instruments", {'instrument': 'str*', 'level': 'enum:beginner|intermediate|advanced', 'note': 'text'}, "instrument", view=None)
delete_instrument = _v3_delete("media_instruments")

list_practice = _v3_list("media_practice", view=None, parent=('media_instruments', 'instrument_id'))
create_practice = _v3_create("media_practice", {'practice_date': 'date*', 'minutes': 'posint*', 'piece': 'str', 'note': 'text'}, "practice", parent=('media_instruments', 'instrument_id'), view=None)
get_practice = _v3_get("media_practice", "practice", view=None)
update_practice = _v3_update("media_practice", {'practice_date': 'date*', 'minutes': 'posint*', 'piece': 'str', 'note': 'text'}, "practice", view=None)
delete_practice = _v3_delete("media_practice")

list_sport = _v3_list("media_sports", view=None)
create_sport = _v3_create("media_sports", {'sport': 'str*', 'partners': 'text', 'equipment': 'text', 'note': 'text'}, "sport", view=None)
get_sport = _v3_get("media_sports", "sport", view=None)
update_sport = _v3_update("media_sports", {'sport': 'str*', 'partners': 'text', 'equipment': 'text', 'note': 'text'}, "sport", view=None)
delete_sport = _v3_delete("media_sports")

list_sport_session = _v3_list("media_sport_sessions", view=None, parent=('media_sports', 'sport_id'))
create_sport_session = _v3_create("media_sport_sessions", {'session_date': 'date*', 'minutes': 'posint*', 'note': 'text'}, "sport_session", parent=('media_sports', 'sport_id'), view=None)
get_sport_session = _v3_get("media_sport_sessions", "sport_session", view=None)
update_sport_session = _v3_update("media_sport_sessions", {'session_date': 'date*', 'minutes': 'posint*', 'note': 'text'}, "sport_session", view=None)
delete_sport_session = _v3_delete("media_sport_sessions")

list_weekly_plan = _v3_list("media_weekly_plans", view=None)
create_weekly_plan = _v3_create("media_weekly_plans", {'week_start': 'date', 'day': 'enum:mon|tue|wed|thu|fri|sat|sun', 'activity_type': 'enum:film|music|book|family|outing|game|other', 'title': 'str*', 'cost_estimate': 'posfloat', 'mood': 'str', 'note': 'text'}, "weekly_plan", view=None)
get_weekly_plan = _v3_get("media_weekly_plans", "weekly_plan", view=None)
update_weekly_plan = _v3_update("media_weekly_plans", {'week_start': 'date', 'day': 'enum:mon|tue|wed|thu|fri|sat|sun', 'activity_type': 'enum:film|music|book|family|outing|game|other', 'title': 'str*', 'cost_estimate': 'posfloat', 'mood': 'str', 'note': 'text'}, "weekly_plan", view=None)
delete_weekly_plan = _v3_delete("media_weekly_plans")

list_audiobook = _v3_list("media_audiobooks", view=_audiobook_view)
create_audiobook = _v3_create("media_audiobooks", {'title': 'str*', 'author': 'str', 'duration_min': 'posint', 'progress_min': 'posint', 'note': 'text'}, "audiobook", view=_audiobook_view)
get_audiobook = _v3_get("media_audiobooks", "audiobook", view=_audiobook_view)
update_audiobook = _v3_update("media_audiobooks", {'title': 'str*', 'author': 'str', 'duration_min': 'posint', 'progress_min': 'posint', 'note': 'text'}, "audiobook", view=_audiobook_view)
delete_audiobook = _v3_delete("media_audiobooks")

list_festival = _v3_list("media_festivals", view=None)
create_festival = _v3_create("media_festivals", {'festival': 'str*', 'festival_date': 'date', 'budget': 'posfloat', 'activities': 'text', 'note': 'text'}, "festival", view=None)
get_festival = _v3_get("media_festivals", "festival", view=None)
update_festival = _v3_update("media_festivals", {'festival': 'str*', 'festival_date': 'date', 'budget': 'posfloat', 'activities': 'text', 'note': 'text'}, "festival", view=None)
delete_festival = _v3_delete("media_festivals")

list_event = _v3_list("media_events", view=None)
create_event = _v3_create("media_events", {'name': 'str*', 'place': 'str', 'event_date': 'str', 'category': 'str', 'ticket_price': 'posfloat', 'attended': 'bool', 'note': 'text'}, "event", view=None)
get_event = _v3_get("media_events", "event", view=None)
update_event = _v3_update("media_events", {'name': 'str*', 'place': 'str', 'event_date': 'str', 'category': 'str', 'ticket_price': 'posfloat', 'attended': 'bool', 'note': 'text'}, "event", view=None)
delete_event = _v3_delete("media_events")

list_puzzle_attempt = _v3_list("media_puzzle_attempts", view=None)
create_puzzle_attempt = _v3_create("media_puzzle_attempts", {'puzzle_key': 'str*', 'solved': 'bool', 'seconds': 'posint', 'attempt_date': 'date', 'note': 'text'}, "puzzle_attempt", view=None)
get_puzzle_attempt = _v3_get("media_puzzle_attempts", "puzzle_attempt", view=None)
update_puzzle_attempt = _v3_update("media_puzzle_attempts", {'puzzle_key': 'str*', 'solved': 'bool', 'seconds': 'posint', 'attempt_date': 'date', 'note': 'text'}, "puzzle_attempt", view=None)
delete_puzzle_attempt = _v3_delete("media_puzzle_attempts")

list_pet = _v3_list("media_pets", view=None)
create_pet = _v3_create("media_pets", {'name': 'str*', 'pet_type': 'enum:cat|dog|bird|fish|other', 'food': 'text', 'note': 'text'}, "pet", view=None)
get_pet = _v3_get("media_pets", "pet", view=None)
update_pet = _v3_update("media_pets", {'name': 'str*', 'pet_type': 'enum:cat|dog|bird|fish|other', 'food': 'text', 'note': 'text'}, "pet", view=None)
delete_pet = _v3_delete("media_pets")

list_pet_record = _v3_list("media_pet_records", view=None, parent=('media_pets', 'pet_id'))
create_pet_record = _v3_create("media_pet_records", {'kind': 'enum:feeding|vaccination|vet|play|other', 'record_date': 'date*', 'detail': 'text*', 'note': 'text'}, "pet_record", parent=('media_pets', 'pet_id'), view=None)
get_pet_record = _v3_get("media_pet_records", "pet_record", view=None)
update_pet_record = _v3_update("media_pet_records", {'kind': 'enum:feeding|vaccination|vet|play|other', 'record_date': 'date*', 'detail': 'text*', 'note': 'text'}, "pet_record", view=None)
delete_pet_record = _v3_delete("media_pet_records")

list_show = _v3_list("media_shows", view=None)
create_show = _v3_create("media_shows", {'artist': 'str', 'title': 'str*', 'show_date': 'str', 'link': 'str', 'note': 'text'}, "show", view=None)
get_show = _v3_get("media_shows", "show", view=None)
update_show = _v3_update("media_shows", {'artist': 'str', 'title': 'str*', 'show_date': 'str', 'link': 'str', 'note': 'text'}, "show", view=None)
delete_show = _v3_delete("media_shows")

list_show_moment = _v3_list("media_show_moments", view=None, parent=('media_shows', 'show_id'))
create_show_moment = _v3_create("media_show_moments", {'moment': 'text*', 'note': 'text'}, "show_moment", parent=('media_shows', 'show_id'), view=None)
get_show_moment = _v3_get("media_show_moments", "show_moment", view=None)
update_show_moment = _v3_update("media_show_moments", {'moment': 'text*', 'note': 'text'}, "show_moment", view=None)
delete_show_moment = _v3_delete("media_show_moments")

list_journal = _v3_list("media_journal", view=None)
create_journal = _v3_create("media_journal", {'entry_date': 'date*', 'text': 'text*', 'mood': 'enum:happy|calm|sad|tired|excited|other', 'favourite': 'bool', 'note': 'text'}, "journal", view=None)
get_journal = _v3_get("media_journal", "journal", view=None)
update_journal = _v3_update("media_journal", {'entry_date': 'date*', 'text': 'text*', 'mood': 'enum:happy|calm|sad|tired|excited|other', 'favourite': 'bool', 'note': 'text'}, "journal", view=None)
delete_journal = _v3_delete("media_journal")


# ---------- audit addition: 354 live sports scores (OpenLigaDB, free, no key) ----------
# Football only — OpenLigaDB covers Bundesliga, Champions League, Premier
# League, La Liga and the World Cup. Other sports are manual results the
# user types in (no live feed exists for them locally).

SPORTS_LEAGUES = {
    "bl1": "Bundesliga (Germany)",
    "bl2": "2. Bundesliga (Germany)",
    "bl3": "3. Liga (Germany)",
    "dfb": "DFB Pokal (Germany)",
    "ucl": "UEFA Champions League",
    "epl": "Premier League (England)",
    "esp": "La Liga (Spain)",
    "wm2026": "FIFA World Cup 2026",
}
SPORTS_UA = {"User-Agent": "PersonalLifeAIAgent/1.0"}


def _openliga_matches(league, season):
    url = "https://api.openligadb.de/getmatchdata/%s/%s" % (league, season)
    req = urllib.request.Request(url, headers=SPORTS_UA)
    with urllib.request.urlopen(req, timeout=8) as resp:
        return json.loads(resp.read().decode("utf-8", "replace"))


def _match_view(m):
    final = half = None
    for r in m.get("matchResults") or []:
        if r.get("resultTypeID") == 2:
            final = (r.get("pointsTeam1"), r.get("pointsTeam2"))
        elif r.get("resultTypeID") == 1:
            half = (r.get("pointsTeam1"), r.get("pointsTeam2"))
    goals = []
    for g in m.get("goals") or []:
        goals.append({"minute": g.get("matchMinute"),
                      "scorer": g.get("goalGetterName") or "",
                      "score_after": "%s-%s" % (g.get("scoreTeam1"), g.get("scoreTeam2"))
                      if g.get("scoreTeam1") is not None else None,
                      "penalty": bool(g.get("isPenalty")),
                      "own_goal": bool(g.get("isOwnGoal"))})
    kickoff = None
    try:
        kickoff = datetime.strptime(m.get("matchDateTimeUTC") or "", "%Y-%m-%dT%H:%M:%SZ")
    except (TypeError, ValueError):
        kickoff = None
    now = datetime.utcnow()
    if final is not None:
        status = "finished"
    elif kickoff and kickoff <= now <= kickoff + timedelta(hours=2):
        status = "live"
    elif kickoff and now > kickoff:
        status = "finished"
    else:
        status = "scheduled"
    return {"match_id": m.get("matchID"),
            "league": m.get("leagueName"), "group": (m.get("group") or {}).get("groupName"),
            "kickoff_utc": m.get("matchDateTimeUTC"),
            "team1": (m.get("team1") or {}).get("teamName"),
            "team2": (m.get("team2") or {}).get("teamName"),
            "status": status,
            "score": "%s-%s" % final if final else None,
            "half_time": "%s-%s" % half if half else None,
            "goals": goals}


def list_sports_leagues(h, user, body, query, params):
    """Feature 354: the football leagues with live data (OpenLigaDB)."""
    return ok({"leagues": [{"shortcut": k, "name": v} for k, v in SPORTS_LEAGUES.items()],
               "note_en": "Football only — other sports have no free live feed, so their results are typed in by you."})


def sports_scores(h, user, body, query, params):
    """Feature 354: live/scheduled/finished matches for one league,
    optionally filtered to one team, with goal moments."""
    league = clean_str((query.get("league") or ["bl1"])[0], 20, required=True, name="league").lower()
    if league not in SPORTS_LEAGUES:
        raise ValueError("unknown league — see /api/v2/media/sports/leagues (football only)")
    season = clean_int((query.get("season") or ["2026"])[0], "season", minimum=2007, maximum=2030, default=2026)
    team = clean_str((query.get("team") or [""])[0], 100, name="team")
    try:
        matches = _openliga_matches(league, season)
    except Exception:
        return err("OpenLigaDB is unreachable right now — live scores need internet.", 503)
    out = []
    for m in matches:
        v = _match_view(m)
        if team and team.lower() not in (v["team1"] or "").lower() and team.lower() not in (v["team2"] or "").lower():
            continue
        out.append(v)
    return ok({"league": SPORTS_LEAGUES[league], "season": season, "matches": out,
               "source": "OpenLigaDB (free, no key)",
               "note_en": "Times are UTC. 'live' means the match is inside its 2-hour window."})


def list_sports_favs(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM media_sports_favs WHERE user_id=? ORDER BY id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_sports_fav(h, user, body, query, params):
    team = clean_str(body.get("team"), 100, required=True, name="team")
    league = clean_str(body.get("league"), 20, required=True, name="league").lower()
    if league not in SPORTS_LEAGUES:
        raise ValueError("unknown league — see /api/v2/media/sports/leagues (football only)")
    season = clean_int(body.get("season"), "season", minimum=2007, maximum=2030, default=2026)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO media_sports_favs (user_id, team, league, season) VALUES (?, ?, ?, ?)",
            (user["id"], team, league, season))
        conn.commit()
        row = conn.execute("SELECT * FROM media_sports_favs WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, status=201)
    finally:
        conn.close()


def delete_sports_fav(h, user, body, query, params):
    conn = db.get_conn()
    try:
        own_row(conn, "media_sports_favs", clean_int(params.get("id"), name="id"), user["id"])
        conn.execute("DELETE FROM media_sports_favs WHERE id=? AND user_id=?",
                     (params["id"], user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def sports_digest(h, user, body, query, params):
    """Feature 354: per favourite team — latest result + next fixture
    (within 7 days either side), from live OpenLigaDB data."""
    conn = db.get_conn()
    try:
        favs = conn.execute(
            "SELECT * FROM media_sports_favs WHERE user_id=? ORDER BY id LIMIT 10",
            (user["id"],)).fetchall()
    finally:
        conn.close()
    if not favs:
        return ok({"digest": [], "note_en": "Add a favourite team first."})
    cache = {}
    now = datetime.utcnow()
    out = []
    for f in favs:
        key = (f["league"], f["season"])
        if key not in cache:
            try:
                cache[key] = _openliga_matches(f["league"], f["season"])
            except Exception:
                cache[key] = None
        entry = {"team": f["team"], "league": SPORTS_LEAGUES.get(f["league"], f["league"]),
                 "latest_result": None, "next_fixture": None, "live": False}
        if cache[key] is None:
            entry["error"] = "OpenLigaDB unreachable right now"
            out.append(entry)
            continue
        views = [_match_view(m) for m in cache[key]]
        team_low = f["team"].lower()
        mine = [v for v in views
                if team_low in (v["team1"] or "").lower() or team_low in (v["team2"] or "").lower()]
        finished = [v for v in mine if v["status"] == "finished" and v["kickoff_utc"]]
        upcoming = [v for v in mine if v["status"] == "scheduled" and v["kickoff_utc"]]
        finished.sort(key=lambda v: v["kickoff_utc"], reverse=True)
        upcoming.sort(key=lambda v: v["kickoff_utc"])
        if finished:
            entry["latest_result"] = finished[0]
        if upcoming:
            entry["next_fixture"] = upcoming[0]
        entry["live"] = any(v["status"] == "live" for v in mine)
        out.append(entry)
    return ok({"digest": out, "source": "OpenLigaDB (free, no key)"})


def list_sports_results(h, user, body, query, params):
    """Feature 354: results you typed in yourself (any sport)."""
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM media_sports_results WHERE user_id=? ORDER BY id DESC LIMIT 100",
            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_sports_result(h, user, body, query, params):
    sport = clean_str(body.get("sport"), 100, required=True, name="sport")
    team1 = clean_str(body.get("team1"), 100, required=True, name="team1")
    team2 = clean_str(body.get("team2"), 100, required=True, name="team2")
    score1 = clean_int(body.get("score1"), "score1", minimum=0) if body.get("score1") is not None else None
    score2 = clean_int(body.get("score2"), "score2", minimum=0) if body.get("score2") is not None else None
    match_date = clean_date(body.get("match_date"), name="match_date") if body.get("match_date") else None
    note = clean_str(body.get("note"), 500, name="note")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO media_sports_results (user_id, sport, team1, team2, score1, score2, match_date, note)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], sport, team1, team2, score1, score2, match_date, note))
        conn.commit()
        row = conn.execute("SELECT * FROM media_sports_results WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, status=201)
    finally:
        conn.close()


def sports_notify(h, user, body, query, params):
    """Feature 354 (approval): turn on a daily score digest for one
    favourite team. The preview is the digest itself; this only
    schedules the reminder — nothing is sent without it."""
    fav_id = clean_int(body.get("favourite_id"), "favourite_id", minimum=1)
    conn = db.get_conn()
    try:
        fav = own_row(conn, "media_sports_favs", fav_id, user["id"])
    finally:
        conn.close()
    payload = {"team": fav["team"], "league": fav["league"], "season": fav["season"]}
    return _v3_schedule_for(h, user, body, "sports_digest", payload)


def _exec_sports_digest(conn, user, payload):
    team = clean_str(payload.get("team"), 100, required=True, name="team")
    league = clean_str(payload.get("league"), 20, name="league") or "bl1"
    season = clean_int(payload.get("season"), "season", minimum=2007, maximum=2030, default=2026)
    try:
        views = [_match_view(m) for m in _openliga_matches(league, season)]
    except Exception:
        return _v3_reminder(conn, user, payload, "Sports: %s — live scores unreachable right now" % team)
    team_low = team.lower()
    mine = [v for v in views
            if team_low in (v["team1"] or "").lower() or team_low in (v["team2"] or "").lower()]
    live = [v for v in mine if v["status"] == "live"]
    finished = sorted([v for v in mine if v["status"] == "finished"], key=lambda v: v["kickoff_utc"] or "", reverse=True)
    upcoming = sorted([v for v in mine if v["status"] == "scheduled"], key=lambda v: v["kickoff_utc"] or "")
    if live:
        v = live[0]
        title = "LIVE: %s %s %s" % (v["team1"], v["score"] or "v", v["team2"])
    elif finished:
        v = finished[0]
        title = "Result: %s %s %s" % (v["team1"], v["score"] or "v", v["team2"])
    elif upcoming:
        v = upcoming[0]
        title = "Next: %s vs %s, %s UTC" % (v["team1"], v["team2"], v["kickoff_utc"])
    else:
        title = "Sports: no %s match found this season" % team
    return _v3_reminder(conn, user, payload, title)


SCHEDULED_ACTIONS["sports_digest"] = _exec_sports_digest


def _exec_media_event_reminder(conn, user, payload):
    title = "Event: %s%s" % (payload.get("name") or "event",
                             (" at " + payload["place"]) if payload.get("place") else "")
    return _v3_reminder(conn, user, payload, title)


SCHEDULED_ACTIONS["media_event_reminder"] = _exec_media_event_reminder


# ---------------------------------------------------------------- 328 privacy
TAKEDOWN_STEPS = [
    "Ask the site owner to remove it (contact link on the page, or the site's removal/opt-out page).",
    "Google personal-info removal request: https://support.google.com/websearch/troubleshooter/3111061",
    "If it is your photo on a social site, use that site's own report / remove flow.",
    "If a directory lists your phone number, use that directory's opt-out page — never pay a removal service.",
]


def privacy_self_search(h, user, body, query, params):
    """328 — search the public web for YOUR OWN name/phone/photo, with your
    explicit consent. Uses DuckDuckGo Lite (free, no API key). Only the
    query you type is searched; nothing is auto-removed — the takedown
    steps are a draft for you to follow."""
    q = clean_str(body.get("query"), 200, required=True, name="query")
    if body.get("consent") is not True:
        raise ValueError("consent is required — this searches for your own personal data; pass consent: true")
    import html as _html
    import urllib.parse as _uparse
    url = "https://lite.duckduckgo.com/lite/?q=" + _uparse.quote_plus(q)
    results = []
    live = False
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "PersonalLifeAIAgent/1.0"})
        with urllib.request.urlopen(req, timeout=6) as resp:
            page = resp.read().decode("utf-8", "replace")
        live = True
        for href, title in re.findall(r"class='result-link' href='([^']+)'>(.*?)</a>", page)[:10]:
            title = re.sub(r"<[^>]+>", "", _html.unescape(title)).strip()
            if title:
                results.append({"title": title, "url": _html.unescape(href)})
    except Exception:
        live = False
    conn = db.get_conn()
    try:
        conn.execute("INSERT INTO media_privacy_searches (user_id, query_text, results_count)"
                     " VALUES (?, ?, ?)", (user["id"], q, len(results)))
        conn.commit()
    finally:
        conn.close()
    return ok({"query": q, "live_available": live, "results": results,
               "results_count": len(results), "takedown_steps": TAKEDOWN_STEPS,
               "note_bn": "শুধু আপনি যা লিখলেন তা-ই খোঁজা হয়েছে। পাওয়া তথ্য সরাতে উপরের ধাপগুলো আপনি নিজে করবেন।",
               "note_en": "Only the query you typed was searched. Follow the takedown steps yourself to remove anything found."})


def list_privacy_searches(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM media_privacy_searches WHERE user_id=? ORDER BY id DESC LIMIT 50",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


# ---------------------------------------------------------------- 343 file check
_BAD_EXTS = {"exe", "scr", "bat", "cmd", "com", "msi", "apk", "js", "vbs",
            "ps1", "jar", "dmg", "app", "gadget"}
_DOC_EXTS = {"pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "jpg", "jpeg",
            "png", "mp4", "mp3", "zip"}
_SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "cutt.ly",
               "shorte.st", "ow.ly", "buff.ly"}


def _magic_kind(data):
    if data[:4] == b"%PDF":
        return "pdf"
    if data[:4] == b"PK\x03\x04":
        return "zip"
    if data[:3] == b"\xff\xd8\xff":
        return "jpg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if data[:4] == b"GIF8":
        return "gif"
    if data[:3] == b"ID3" or data[:2] == b"\xff\xfb":
        return "mp3"
    if len(data) >= 12 and data[4:8] == b"ftyp":
        return "mp4"
    return None


def file_check(h, user, body, query, params):
    """343 — HEURISTIC risk score for a file/link before you open it.
    Magic bytes, double extensions, bad extensions and suspicious URL
    patterns. This is NOT antivirus — it cannot see inside a file, and a
    'low' score does not mean safe. Medium/high verdicts are quarantined
    (listed here, never opened) until you release or delete them."""
    filename = clean_str(body.get("filename"), 200, required=True, name="filename")
    url = clean_str(body.get("url"), 1000, name="url")
    size = body.get("size_bytes")
    size = None if size in (None, "") else clean_int(size, "size_bytes", minimum=0, maximum=10 ** 12)
    hexbytes = clean_str(body.get("first_bytes_hex"), 200, name="first_bytes_hex")
    score = 0
    reasons = []
    parts = filename.lower().rsplit(".", 2)
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if len(parts) == 3 and parts[1] in _DOC_EXTS and parts[2] in _BAD_EXTS:
        score += 40
        reasons.append("Double extension (%s.%s) — a document name hiding an executable." % (parts[1], parts[2]))
    if ext in _BAD_EXTS:
        score += 50
        reasons.append("Executable file type (.%s)." % ext)
    if size == 0:
        score += 10
        reasons.append("Empty file (0 bytes).")
    if hexbytes:
        try:
            data = bytes.fromhex(hexbytes)
        except Exception:
            raise ValueError("first_bytes_hex must be hex")
        kind = _magic_kind(data)
        if kind is None:
            score += 10
            reasons.append("Unknown file type from magic bytes.")
        elif ext in ("jpg", "jpeg") and kind != "jpg":
            score += 40
            reasons.append("Magic bytes say %s but the name says .%s." % (kind, ext))
        elif ext and ext != kind and not (ext == "jpeg" and kind == "jpg"):
            score += 40
            reasons.append("Magic bytes say %s but the name says .%s." % (kind, ext))
    if url:
        host = re.sub(r"^https?://", "", url).split("/")[0].lower()
        if host in _SHORTENERS:
            score += 25
            reasons.append("URL shortener — the real destination is hidden.")
        if re.match(r"^\d{1,3}(\.\d{1,3}){3}(:\d+)?$", host):
            score += 30
            reasons.append("Link goes to a raw IP address, not a named site.")
        if "@" in url:
            score += 20
            reasons.append("'@' in the link — the real host may not be what it looks like.")
        if "xn--" in host:
            score += 25
            reasons.append("Punycode domain (xn--) — look-alike characters possible.")
    verdict = "high" if score >= 70 else ("medium" if score >= 40 else "low")
    conn = db.get_conn()
    try:
        qid = None
        if verdict in ("medium", "high"):
            cur = conn.execute(
                "INSERT INTO media_quarantine (user_id, filename, url, verdict, score, reasons)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (user["id"], filename, url, verdict, score, json.dumps(reasons, ensure_ascii=False)))
            qid = cur.lastrowid
            conn.commit()
        return ok({"filename": filename, "score": score, "verdict": verdict,
                   "reasons": reasons, "quarantined": qid is not None,
                   "quarantine_id": qid,
                   "note_bn": "এটি শুধু হিউরিস্টিক পরীক্ষা — অ্যান্টিভাইরাস নয়। 'low' মানেও নিরাপদ নয়।",
                   "note_en": "Heuristic check only — not antivirus. A 'low' score does not mean safe."})
    finally:
        conn.close()


def list_quarantine(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM media_quarantine WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["reasons"] = json.loads(d.get("reasons") or "[]")
            out.append(d)
        return ok({"items": out})
    finally:
        conn.close()


def _quarantine_set(h, user, params, status):
    conn = db.get_conn()
    try:
        row = own_row(conn, "media_quarantine", clean_int(params.get("id"), "id", minimum=1), user["id"])
        if row["status"] != "quarantined":
            raise ValueError("this item is already %s" % row["status"])
        conn.execute("UPDATE media_quarantine SET status=? WHERE id=?", (status, row["id"]))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM media_quarantine WHERE id=?",
                                             (row["id"],)).fetchone())})
    finally:
        conn.close()


def quarantine_release(h, user, body, query, params):
    return _quarantine_set(h, user, params, "released")


def quarantine_delete(h, user, body, query, params):
    return _quarantine_set(h, user, params, "deleted")


# ---------------------------------------------------------------- 351 watchlist pick
def watchlist_tags(h, user, body, query, params):
    """351 — tag one of YOUR watchlist titles with genre/mood/family flag,
    so the picker can choose from your own list."""
    wid = clean_int(params.get("id"), "id", minimum=1)
    genre = clean_str(body.get("genre"), 100, name="genre")
    mood = clean_str(body.get("mood"), 100, name="mood")
    fam = 1 if body.get("family_friendly") else 0
    conn = db.get_conn()
    try:
        own_row(conn, "media_watch", wid, user["id"])
        conn.execute("DELETE FROM media_watch_tags WHERE user_id=? AND watch_id=?",
                     (user["id"], wid))
        conn.execute("INSERT INTO media_watch_tags (user_id, watch_id, genre, mood, family_friendly)"
                     " VALUES (?, ?, ?, ?, ?)", (user["id"], wid, genre, mood, fam))
        conn.commit()
        return ok({"watch_id": wid, "genre": genre, "mood": mood, "family_friendly": fam})
    finally:
        conn.close()


def watchlist_pick(h, user, body, query, params):
    """351 — pick from YOUR OWN watchlist by genre/mood/family flag.
    No outside catalogue — only titles you added."""
    genre = (query.get("genre") or [""])[0].strip().lower()
    mood = (query.get("mood") or [""])[0].strip().lower()
    fam = (query.get("family") or [""])[0].strip() == "1"
    status = (query.get("status") or ["want"])[0].strip()
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT w.*, t.genre, t.mood, t.family_friendly FROM media_watch w"
            " LEFT JOIN media_watch_tags t ON t.watch_id=w.id AND t.user_id=w.user_id"
            " WHERE w.user_id=? AND w.status=? ORDER BY w.id ASC",
            (user["id"], status)).fetchall()
        items = []
        for r in rows:
            d = dict(r)
            if genre and genre not in (d.get("genre") or "").lower():
                continue
            if mood and mood not in (d.get("mood") or "").lower():
                continue
            if fam and not d.get("family_friendly"):
                continue
            items.append(d)
        return ok({"pick": items[0] if items else None,
                   "alternatives": items[1:5],
                   "note_bn": "শুধু আপনার নিজের দেখার তালিকা থেকে বাছাই — বাইরের কোনো ক্যাটালগ নয়।",
                   "note_en": "Picked only from your own watchlist — no outside catalogue."})
    finally:
        conn.close()


# ---------------------------------------------------------------- 366 audiobook marks + upload
_AUDIO_MAGICS = ((b"ID3", "mp3"), (b"\xff\xfb", "mp3"), (b"RIFF", "wav"),
                 (b"OggS", "ogg"), (b"fLaC", "flac"))


def _audio_ext(data, filename):
    if len(data) >= 12 and data[4:8] == b"ftyp":
        return "m4a"
    for magic, ext in _AUDIO_MAGICS:
        if data[:len(magic)] == magic:
            return ext
    return None


def list_audiobook_marks(h, user, body, query, params):
    aid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "media_audiobooks", aid, user["id"])
        rows = conn.execute("SELECT * FROM media_audiobook_marks WHERE user_id=? AND audiobook_id=?"
                            " ORDER BY at_min ASC", (user["id"], aid)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_audiobook_mark(h, user, body, query, params):
    aid = clean_int(params.get("id"), "id", minimum=1)
    at_min = clean_int(body.get("at_min"), "at_min", minimum=0, maximum=100000)
    label = clean_str(body.get("label"), 200, name="label")
    conn = db.get_conn()
    try:
        own_row(conn, "media_audiobooks", aid, user["id"])
        cur = conn.execute("INSERT INTO media_audiobook_marks (user_id, audiobook_id, at_min, label)"
                           " VALUES (?, ?, ?, ?)", (user["id"], aid, at_min, label))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM media_audiobook_marks WHERE id=?",
                                             (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def delete_audiobook_mark(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = own_row(conn, "media_audiobook_marks",
                      clean_int(params.get("mark_id"), "mark_id", minimum=1), user["id"])
        conn.execute("DELETE FROM media_audiobook_marks WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def upload_audiobook_file(h, user, body, query, params):
    """366 — upload the audiobook's audio file (base64 in JSON, like other
    uploads here; mp3/m4a/wav/ogg/flac, magic-byte checked, <= 100 MB).
    The file is stored under /uploads/ for the in-app player."""
    aid = clean_int(params.get("id"), "id", minimum=1)
    filename, data = _decode_upload(body)
    if len(data) > 100 * 1024 * 1024:
        raise ValueError("audio file must be 100 MB or smaller")
    ext = _audio_ext(data, filename)
    if not ext:
        raise ValueError("not a recognised audio file (mp3/m4a/wav/ogg/flac)")
    url, _name = _save_upload(data, ext)
    conn = db.get_conn()
    try:
        own_row(conn, "media_audiobooks", aid, user["id"])
        cur = conn.execute("INSERT INTO media_audiobook_files (user_id, audiobook_id, filename, stored_url, size_bytes)"
                           " VALUES (?, ?, ?, ?, ?)", (user["id"], aid, filename, url, len(data)))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM media_audiobook_files WHERE id=?",
                                             (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def list_audiobook_files(h, user, body, query, params):
    aid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "media_audiobooks", aid, user["id"])
        rows = conn.execute("SELECT * FROM media_audiobook_files WHERE user_id=? AND audiobook_id=?"
                            " ORDER BY id DESC", (user["id"], aid)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


# ---------------------------------------------------------------- 369 events board
def events_board(h, user, body, query, params):
    """369 — community events board: YOUR saved events plus a fixed list of
    Bangladesh's annual public events (fixed dates only where fixed;
    lunar/religious festivals say 'date varies' — never invented)."""
    try:
        annual = db.load_json_data("events.json").get("events", [])
    except Exception:
        annual = []
    annual = sorted(annual, key=lambda e: (e.get("month") or 13, e.get("name") or ""))
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM media_events WHERE user_id=? ORDER BY event_date ASC",
                            (user["id"],)).fetchall()
        return ok({"your_events": row_dicts(rows), "annual_events": annual,
                   "note_bn": "আপনার নিজের ইভেন্ট + বাংলাদেশের বার্ষিক সরকারি অনুষ্ঠান। চাঁদের উৎসবের তারিখ দেওয়া নেই — ওই বছরের ঘোষণা দেখুন।",
                   "note_en": "Your own events plus Bangladesh's annual public events. Lunar festivals carry no date — check the announcement for the year."})
    finally:
        conn.close()


def event_plan(h, user, body, query, params):
    """369 — add one of your events to your plan: a reminder is scheduled
    for the morning of the event (in-app reminder only)."""
    conn = db.get_conn()
    try:
        row = own_row(conn, "media_events", clean_int(params.get("id"), "id", minimum=1), user["id"])
        ev_date = row.get("event_date") or ""
        if not ev_date or ev_date < datetime.now().strftime("%Y-%m-%d"):
            raise ValueError("this event date has already passed")
        job = schedule_job(conn, user["id"], "media_event_reminder",
                           {"name": row.get("name"), "place": row.get("place"),
                            "due_at": ev_date + " 09:00:00"},
                           ev_date + " 09:00:00", "once")
        conn.commit()
        return ok({"job_id": job, "run_at": ev_date + " 09:00:00",
                   "note_en": "Reminder scheduled for the morning of the event — in-app only."})
    finally:
        conn.close()


ROUTES += [
    # --- 328 / 343 / 351 / 366 / 369 (literal routes first: they must
    # precede the generic {id} routes below) ---
    ("POST", "/api/v2/media/privacy/self-search", "privacy_self_search"),
    ("GET", "/api/v2/media/privacy/searches", "list_privacy_searches"),
    ("POST", "/api/v2/media/files/check", "file_check"),
    ("GET", "/api/v2/media/quarantine", "list_quarantine"),
    ("POST", "/api/v2/media/quarantine/{id}/release", "quarantine_release"),
    ("POST", "/api/v2/media/quarantine/{id}/delete", "quarantine_delete"),
    ("GET", "/api/v2/media/watchlist/pick", "watchlist_pick"),
    ("POST", "/api/v2/media/watchlist/{id}/tags", "watchlist_tags"),
    ("GET", "/api/v2/media/audiobooks/{id}/marks", "list_audiobook_marks"),
    ("POST", "/api/v2/media/audiobooks/{id}/marks", "create_audiobook_mark"),
    ("DELETE", "/api/v2/media/audiobooks/{id}/marks/{mark_id}", "delete_audiobook_mark"),
    ("POST", "/api/v2/media/audiobooks/{id}/upload", "upload_audiobook_file"),
    ("GET", "/api/v2/media/audiobooks/{id}/files", "list_audiobook_files"),
    ("GET", "/api/v2/media/events/board", "events_board"),
    ("POST", "/api/v2/media/events/{id}/plan", "event_plan"),
    ("GET", "/api/v2/media/sports/leagues", "list_sports_leagues"),
    ("GET", "/api/v2/media/sports/scores", "sports_scores"),
    ("GET", "/api/v2/media/sports/favourites", "list_sports_favs"),
    ("POST", "/api/v2/media/sports/favourites", "create_sports_fav"),
    ("DELETE", "/api/v2/media/sports/favourites/{id}", "delete_sports_fav"),
    ("GET", "/api/v2/media/sports/digest", "sports_digest"),
    ("GET", "/api/v2/media/sports/results", "list_sports_results"),
    ("POST", "/api/v2/media/sports/results", "create_sports_result"),
    ("POST", "/api/v2/media/sports/notify", "sports_notify"),
    ("GET", "/api/v2/media/puzzles", "list_puzzles"),
    ("GET", "/api/v2/media/puzzles/daily", "daily_puzzle"),
    ("GET", "/api/v2/media/journal/mood-summary", "journal_mood_summary"),
    ("GET", "/api/v2/media/audiobooks/{id}/plan", "audiobook_plan"),
    ("POST", "/api/v2/media/plants/{id}/schedule-water", "plant_schedule_water"),
    ("POST", "/api/v2/media/pets/{id}/schedule-care", "pet_schedule_care"),
    ("POST", "/api/v2/media/instruments/{id}/schedule-practice", "instrument_schedule_practice"),
    ("GET", "/api/v2/media/scheduled-jobs", "list_scheduled_jobs"),
    ("GET", "/api/v2/media/playlists", "list_playlist"),
    ("POST", "/api/v2/media/playlists", "create_playlist"),
    ("GET", "/api/v2/media/playlists/{id}", "get_playlist"),
    ("PUT", "/api/v2/media/playlists/{id}", "update_playlist"),
    ("DELETE", "/api/v2/media/playlists/{id}", "delete_playlist"),
    ("GET", "/api/v2/media/playlists/{id}/tracks", "list_playlist_track"),
    ("POST", "/api/v2/media/playlists/{id}/tracks", "create_playlist_track"),
    ("GET", "/api/v2/media/playlist-tracks/{id}", "get_playlist_track"),
    ("PUT", "/api/v2/media/playlist-tracks/{id}", "update_playlist_track"),
    ("DELETE", "/api/v2/media/playlist-tracks/{id}", "delete_playlist_track"),
    ("GET", "/api/v2/media/teams", "list_team"),
    ("POST", "/api/v2/media/teams", "create_team"),
    ("GET", "/api/v2/media/teams/{id}", "get_team"),
    ("PUT", "/api/v2/media/teams/{id}", "update_team"),
    ("DELETE", "/api/v2/media/teams/{id}", "delete_team"),
    ("GET", "/api/v2/media/teams/{id}/matches", "list_match"),
    ("POST", "/api/v2/media/teams/{id}/matches", "create_match"),
    ("GET", "/api/v2/media/matches/{id}", "get_match"),
    ("PUT", "/api/v2/media/matches/{id}", "update_match"),
    ("DELETE", "/api/v2/media/matches/{id}", "delete_match"),
    ("GET", "/api/v2/media/recipes", "list_recipe"),
    ("POST", "/api/v2/media/recipes", "create_recipe"),
    ("GET", "/api/v2/media/recipes/{id}", "get_recipe"),
    ("PUT", "/api/v2/media/recipes/{id}", "update_recipe"),
    ("DELETE", "/api/v2/media/recipes/{id}", "delete_recipe"),
    ("GET", "/api/v2/media/menus", "list_menu"),
    ("POST", "/api/v2/media/menus", "create_menu"),
    ("GET", "/api/v2/media/menus/{id}", "get_menu"),
    ("PUT", "/api/v2/media/menus/{id}", "update_menu"),
    ("DELETE", "/api/v2/media/menus/{id}", "delete_menu"),
    ("GET", "/api/v2/media/craft-lessons", "list_craft_lesson"),
    ("POST", "/api/v2/media/craft-lessons", "create_craft_lesson"),
    ("GET", "/api/v2/media/craft-lessons/{id}", "get_craft_lesson"),
    ("PUT", "/api/v2/media/craft-lessons/{id}", "update_craft_lesson"),
    ("DELETE", "/api/v2/media/craft-lessons/{id}", "delete_craft_lesson"),
    ("GET", "/api/v2/media/games", "list_game"),
    ("POST", "/api/v2/media/games", "create_game"),
    ("GET", "/api/v2/media/games/{id}", "get_game"),
    ("PUT", "/api/v2/media/games/{id}", "update_game"),
    ("DELETE", "/api/v2/media/games/{id}", "delete_game"),
    ("GET", "/api/v2/media/games/{id}/sessions", "list_game_session"),
    ("POST", "/api/v2/media/games/{id}/sessions", "create_game_session"),
    ("GET", "/api/v2/media/game-sessions/{id}", "get_game_session"),
    ("PUT", "/api/v2/media/game-sessions/{id}", "update_game_session"),
    ("DELETE", "/api/v2/media/game-sessions/{id}", "delete_game_session"),
    ("GET", "/api/v2/media/plants", "list_plant"),
    ("POST", "/api/v2/media/plants", "create_plant"),
    ("GET", "/api/v2/media/plants/{id}", "get_plant"),
    ("PUT", "/api/v2/media/plants/{id}", "update_plant"),
    ("DELETE", "/api/v2/media/plants/{id}", "delete_plant"),
    ("GET", "/api/v2/media/photo-lessons", "list_photo_lesson"),
    ("POST", "/api/v2/media/photo-lessons", "create_photo_lesson"),
    ("GET", "/api/v2/media/photo-lessons/{id}", "get_photo_lesson"),
    ("PUT", "/api/v2/media/photo-lessons/{id}", "update_photo_lesson"),
    ("DELETE", "/api/v2/media/photo-lessons/{id}", "delete_photo_lesson"),
    ("GET", "/api/v2/media/albums", "list_album"),
    ("POST", "/api/v2/media/albums", "create_album"),
    ("GET", "/api/v2/media/albums/{id}", "get_album"),
    ("PUT", "/api/v2/media/albums/{id}", "update_album"),
    ("DELETE", "/api/v2/media/albums/{id}", "delete_album"),
    ("GET", "/api/v2/media/albums/{id}/items", "list_album_item"),
    ("POST", "/api/v2/media/albums/{id}/items", "create_album_item"),
    ("GET", "/api/v2/media/album-items/{id}", "get_album_item"),
    ("PUT", "/api/v2/media/album-items/{id}", "update_album_item"),
    ("DELETE", "/api/v2/media/album-items/{id}", "delete_album_item"),
    ("GET", "/api/v2/media/instruments", "list_instrument"),
    ("POST", "/api/v2/media/instruments", "create_instrument"),
    ("GET", "/api/v2/media/instruments/{id}", "get_instrument"),
    ("PUT", "/api/v2/media/instruments/{id}", "update_instrument"),
    ("DELETE", "/api/v2/media/instruments/{id}", "delete_instrument"),
    ("GET", "/api/v2/media/instruments/{id}/practice", "list_practice"),
    ("POST", "/api/v2/media/instruments/{id}/practice", "create_practice"),
    ("GET", "/api/v2/media/practice/{id}", "get_practice"),
    ("PUT", "/api/v2/media/practice/{id}", "update_practice"),
    ("DELETE", "/api/v2/media/practice/{id}", "delete_practice"),
    ("GET", "/api/v2/media/sports", "list_sport"),
    ("POST", "/api/v2/media/sports", "create_sport"),
    ("GET", "/api/v2/media/sports/{id}", "get_sport"),
    ("PUT", "/api/v2/media/sports/{id}", "update_sport"),
    ("DELETE", "/api/v2/media/sports/{id}", "delete_sport"),
    ("GET", "/api/v2/media/sports/{id}/sessions", "list_sport_session"),
    ("POST", "/api/v2/media/sports/{id}/sessions", "create_sport_session"),
    ("GET", "/api/v2/media/sport-sessions/{id}", "get_sport_session"),
    ("PUT", "/api/v2/media/sport-sessions/{id}", "update_sport_session"),
    ("DELETE", "/api/v2/media/sport-sessions/{id}", "delete_sport_session"),
    ("GET", "/api/v2/media/weekly-plans", "list_weekly_plan"),
    ("POST", "/api/v2/media/weekly-plans", "create_weekly_plan"),
    ("GET", "/api/v2/media/weekly-plans/{id}", "get_weekly_plan"),
    ("PUT", "/api/v2/media/weekly-plans/{id}", "update_weekly_plan"),
    ("DELETE", "/api/v2/media/weekly-plans/{id}", "delete_weekly_plan"),
    ("GET", "/api/v2/media/audiobooks", "list_audiobook"),
    ("POST", "/api/v2/media/audiobooks", "create_audiobook"),
    ("GET", "/api/v2/media/audiobooks/{id}", "get_audiobook"),
    ("PUT", "/api/v2/media/audiobooks/{id}", "update_audiobook"),
    ("DELETE", "/api/v2/media/audiobooks/{id}", "delete_audiobook"),
    ("GET", "/api/v2/media/festivals", "list_festival"),
    ("POST", "/api/v2/media/festivals", "create_festival"),
    ("GET", "/api/v2/media/festivals/{id}", "get_festival"),
    ("PUT", "/api/v2/media/festivals/{id}", "update_festival"),
    ("DELETE", "/api/v2/media/festivals/{id}", "delete_festival"),
    ("GET", "/api/v2/media/events", "list_event"),
    ("POST", "/api/v2/media/events", "create_event"),
    ("GET", "/api/v2/media/events/{id}", "get_event"),
    ("PUT", "/api/v2/media/events/{id}", "update_event"),
    ("DELETE", "/api/v2/media/events/{id}", "delete_event"),
    ("GET", "/api/v2/media/puzzle-attempts", "list_puzzle_attempt"),
    ("POST", "/api/v2/media/puzzle-attempts", "create_puzzle_attempt"),
    ("GET", "/api/v2/media/puzzle-attempts/{id}", "get_puzzle_attempt"),
    ("PUT", "/api/v2/media/puzzle-attempts/{id}", "update_puzzle_attempt"),
    ("DELETE", "/api/v2/media/puzzle-attempts/{id}", "delete_puzzle_attempt"),
    ("GET", "/api/v2/media/pets", "list_pet"),
    ("POST", "/api/v2/media/pets", "create_pet"),
    ("GET", "/api/v2/media/pets/{id}", "get_pet"),
    ("PUT", "/api/v2/media/pets/{id}", "update_pet"),
    ("DELETE", "/api/v2/media/pets/{id}", "delete_pet"),
    ("GET", "/api/v2/media/pets/{id}/records", "list_pet_record"),
    ("POST", "/api/v2/media/pets/{id}/records", "create_pet_record"),
    ("GET", "/api/v2/media/pet-records/{id}", "get_pet_record"),
    ("PUT", "/api/v2/media/pet-records/{id}", "update_pet_record"),
    ("DELETE", "/api/v2/media/pet-records/{id}", "delete_pet_record"),
    ("GET", "/api/v2/media/shows", "list_show"),
    ("POST", "/api/v2/media/shows", "create_show"),
    ("GET", "/api/v2/media/shows/{id}", "get_show"),
    ("PUT", "/api/v2/media/shows/{id}", "update_show"),
    ("DELETE", "/api/v2/media/shows/{id}", "delete_show"),
    ("GET", "/api/v2/media/shows/{id}/moments", "list_show_moment"),
    ("POST", "/api/v2/media/shows/{id}/moments", "create_show_moment"),
    ("GET", "/api/v2/media/show-moments/{id}", "get_show_moment"),
    ("PUT", "/api/v2/media/show-moments/{id}", "update_show_moment"),
    ("DELETE", "/api/v2/media/show-moments/{id}", "delete_show_moment"),
    ("GET", "/api/v2/media/journal", "list_journal"),
    ("POST", "/api/v2/media/journal", "create_journal"),
    ("GET", "/api/v2/media/journal/{id}", "get_journal"),
    ("PUT", "/api/v2/media/journal/{id}", "update_journal"),
    ("DELETE", "/api/v2/media/journal/{id}", "delete_journal"),
]

META["features"] = sorted(set(META.get("features", [])) | set([352, 354, 355, 357, 358, 359, 360, 361, 362, 363, 366, 367, 369, 370, 372, 373, 374]))
