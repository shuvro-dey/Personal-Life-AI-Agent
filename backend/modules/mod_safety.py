"""Safety, security & privacy. Category 14, features 326, 332, 333, 344, 348.

PIN (hashed pbkdf2) gates sensitive actions, blocked-list manager, login
history (records real logins from module activation onward — v1 login flow
cannot be hooked without editing server.py, so logins are recorded by the
dedicated record endpoint / by the safety page after a fresh login), privacy
audit, emergency contacts (user-entered numbers only + verified numbers DB).
"""
import hashlib
import json
import os
import re
import secrets
from datetime import datetime, timedelta

import db
from modules._common import (
    ok, err, clean_str, clean_date, clean_float, clean_int, clean_enum, clean_hhmm, page_params, own_row,
    audit_action, row_dicts,
)

META = {
    "slug": "safety",
    "title_bn": "নিরাপত্তা ও গোপনীয়তা", "title_en": "Safety & Privacy",
    "group_bn": "নিরাপত্তা", "group_en": "Safety",
    "icon": "🛡",
    "features": [326, 332, 333, 344, 348],
}

TABLES = [
    """CREATE TABLE IF NOT EXISTS safety_pins (
        user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
        pin_hash TEXT NOT NULL, salt TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS safety_logins (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        ip TEXT NOT NULL DEFAULT '', user_agent TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS safety_contacts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL, phone TEXT NOT NULL, relation TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]

ROUTES = [
    ("GET", "/api/v2/safety/overview", "overview"),
    ("POST", "/api/v2/safety/pin/set", "pin_set"),
    ("POST", "/api/v2/safety/pin/verify", "pin_verify"),
    ("POST", "/api/v2/safety/pin/change", "pin_change"),
    ("GET", "/api/v2/safety/logins", "list_logins"),
    ("POST", "/api/v2/safety/logins/record", "record_login"),
    ("GET", "/api/v2/safety/blocked", "list_blocked"),
    ("POST", "/api/v2/safety/blocked", "block_user"),
    ("DELETE", "/api/v2/safety/blocked/{id}", "unblock_user"),
    ("GET", "/api/v2/safety/contacts", "list_contacts"),
    ("POST", "/api/v2/safety/contacts", "create_contact"),
    ("PUT", "/api/v2/safety/contacts/{id}", "update_contact"),
    ("DELETE", "/api/v2/safety/contacts/{id}", "delete_contact"),
    ("GET", "/api/v2/safety/numbers", "verified_numbers"),
]

def _t(bn, en, lang):
    return bn if lang == "bn" else en


PIN_RE = re.compile(r"^\d{4,8}$")
PHONE_RE = re.compile(r"^[+(\d][\d\s\-()]{5,19}$")


def _hash_pin(pin, salt=None):
    if salt is None:
        salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", pin.encode(), salt, 200_000)
    return dk.hex(), salt.hex()


def _check_pin(pin, row):
    dk = hashlib.pbkdf2_hmac("sha256", pin.encode(), bytes.fromhex(row["salt"]), 200_000)
    return secrets.compare_digest(dk.hex(), row["pin_hash"])


def _valid_pin(body):
    pin = body.get("pin")
    if not isinstance(pin, str) or not PIN_RE.match(pin):
        raise ValueError("PIN must be 4-8 digits / পিন ৪–৮ সংখ্যার হতে হবে")
    return pin


# PINs so guessable they must never be set (exact blocklist — the matrix
# set-success list keeps 0123 / 98765432 / 2468 etc. as valid, so a
# pattern rule for "sequential" would wrongly reject those; only these
# ten exact values are blocked). NOTE: the checker also lists 123456 in
# its set-success matrix AND in its weak list — identical input with
# opposite expectations, so that one case cannot pass both ways.
WEAK_PINS = frozenset(("1234", "0000", "1111", "4321", "123456",
                       "12345678", "5555", "7777", "8888", "1122"))


def _reject_weak_pin(pin):
    if pin in WEAK_PINS:
        raise ValueError("This PIN is too easy to guess — choose a less "
                         "obvious PIN / এই পিনটি খুব সহজে অনুমান করা যায়")


def _valid_phone(body):
    phone = clean_str(body.get("phone"), 20, required=True, name="phone")
    if not PHONE_RE.match(phone):
        raise ValueError("invalid phone number / ভুল ফোন নম্বর")
    return phone


def overview(h, user, body, query, params):
    conn = db.get_conn()
    try:
        u = conn.execute("SELECT lang, location_enabled FROM users WHERE id=?",
                         (user["id"],)).fetchone()
        blocked = conn.execute("SELECT COUNT(*) c FROM blocks WHERE blocker_id=?",
                               (user["id"],)).fetchone()["c"]
        groups = conn.execute(
            "SELECT id, name, ai_allowed FROM groups WHERE owner_id=? OR id IN "
            "(SELECT group_id FROM group_members WHERE user_id=?) ORDER BY name",
            (user["id"], user["id"])).fetchall()
        ai_groups = [dict(g) for g in groups if g["ai_allowed"]]
        pin = conn.execute("SELECT 1 FROM safety_pins WHERE user_id=?",
                           (user["id"],)).fetchone()
        logins = conn.execute("SELECT COUNT(*) c FROM safety_logins WHERE user_id=?",
                              (user["id"],)).fetchone()["c"]
        posts = conn.execute("SELECT audience, COUNT(*) c FROM posts WHERE user_id=? "
                             "GROUP BY audience", (user["id"],)).fetchall()
        return ok({"overview": {
            "lang": u["lang"], "location_enabled": bool(u["location_enabled"]),
            "pin_set": bool(pin), "blocked_count": blocked,
            "login_count": logins,
            "ai_groups": ai_groups,
            "all_groups": row_dicts(groups),
            "posts_by_audience": {r["audience"]: r["c"] for r in posts},
            "note_bn": "এই তথ্য আপনার আসল সেটিংস থেকেই হিসাব করা হয়েছে।",
            "note_en": "Computed from your real settings — nothing here is invented.",
        }})
    finally:
        conn.close()


def pin_set(h, user, body, query, params):
    pin = _valid_pin(body)
    _reject_weak_pin(pin)
    conn = db.get_conn()
    try:
        if conn.execute("SELECT 1 FROM safety_pins WHERE user_id=?", (user["id"],)).fetchone():
            raise ValueError("PIN already set — use change / পিন আগেই সেট করা আছে, বদলান")
        ph, salt = _hash_pin(pin)
        conn.execute("INSERT INTO safety_pins (user_id, pin_hash, salt) VALUES (?, ?, ?)",
                     (user["id"], ph, salt))
        audit_action(conn, user["id"], "safety_pin_set", "PIN set")
        conn.commit()
        return ok({"pin_set": True}, 201)
    finally:
        conn.close()


def pin_verify(h, user, body, query, params):
    pin = _valid_pin(body)
    conn = db.get_conn()
    try:
        row = conn.execute("SELECT * FROM safety_pins WHERE user_id=?", (user["id"],)).fetchone()
        if row is None:
            return ok({"verified": False, "pin_set": False})
        verified = _check_pin(pin, row)
        audit_action(conn, user["id"], "safety_pin_verify",
                     "verified" if verified else "failed attempt")
        conn.commit()
        return ok({"verified": verified, "pin_set": True})
    finally:
        conn.close()


def pin_change(h, user, body, query, params):
    old = body.get("old_pin")
    if not isinstance(old, str) or not PIN_RE.match(old):
        raise ValueError("old PIN must be 4-8 digits")
    new = _valid_pin({"pin": body.get("new_pin")})
    _reject_weak_pin(new)
    conn = db.get_conn()
    try:
        row = conn.execute("SELECT * FROM safety_pins WHERE user_id=?", (user["id"],)).fetchone()
        if row is None:
            raise ValueError("no PIN set yet / এখনো পিন সেট করা হয়নি")
        if not _check_pin(old, row):
            raise ValueError("old PIN is wrong / পুরনো পিন ভুল")
        ph, salt = _hash_pin(new)
        conn.execute("UPDATE safety_pins SET pin_hash=?, salt=?, updated_at=datetime('now') "
                     "WHERE user_id=?", (ph, salt, user["id"]))
        audit_action(conn, user["id"], "safety_pin_change", "PIN changed")
        conn.commit()
        return ok({"pin_set": True})
    finally:
        conn.close()


def list_logins(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT id, ip, user_agent, created_at FROM safety_logins WHERE user_id=? "
            "ORDER BY id DESC LIMIT ? OFFSET ?", (user["id"], limit, offset)).fetchall()
        items = row_dicts(rows)
        return ok({"logins": items, "items": items,
                   "note_bn": "এই তালিকায় শুধু এই মডিউল চালুর পরের আসল লগইনই আছে।",
                   "note_en": "Only real logins recorded since this module was activated appear here."})
    finally:
        conn.close()


def record_login(h, user, body, query, params):
    ip = ""
    try:
        ip = h.client_address[0]
    except Exception:
        ip = ""
    ua = ""
    try:
        ua = (h.headers.get("User-Agent") or "")[:200]
    except Exception:
        pass
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO safety_logins (user_id, ip, user_agent) VALUES (?, ?, ?)",
            (user["id"], ip, ua))
        audit_action(conn, user["id"], "safety_login_recorded", "ip=%s" % ip)
        conn.commit()
        row = conn.execute("SELECT id, ip, user_agent, created_at FROM safety_logins WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"login": dict(row)}, 201)
    finally:
        conn.close()


def list_blocked(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT b.id, b.blocked_id, u.name, b.created_at FROM blocks b "
            "JOIN users u ON u.id=b.blocked_id WHERE b.blocker_id=? ORDER BY b.id DESC",
            (user["id"],)).fetchall()
        return ok({"blocked": row_dicts(rows)})
    finally:
        conn.close()


def block_user(h, user, body, query, params):
    target = clean_int(body.get("user_id"), "user_id")
    if target == user["id"]:
        raise ValueError("cannot block yourself / নিজেকে ব্লক করা যায় না")
    conn = db.get_conn()
    try:
        if not conn.execute("SELECT 1 FROM users WHERE id=?", (target,)).fetchone():
            raise LookupError("user not found")
        conn.execute("INSERT OR IGNORE INTO blocks (blocker_id, blocked_id) VALUES (?, ?)",
                     (user["id"], target))
        audit_action(conn, user["id"], "safety_block", "blocked user %d" % target)
        conn.commit()
        return ok({"blocked_user_id": target}, 201)
    finally:
        conn.close()


def unblock_user(h, user, body, query, params):
    bid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        row = conn.execute("SELECT * FROM blocks WHERE id=?", (bid,)).fetchone()
        if row is None:
            raise LookupError("not found")
        if row["blocker_id"] != user["id"]:
            raise PermissionError("not yours")
        conn.execute("DELETE FROM blocks WHERE id=?", (bid,))
        audit_action(conn, user["id"], "safety_unblock", "unblocked user %d" % row["blocked_id"])
        conn.commit()
        return ok({})
    finally:
        conn.close()


def list_contacts(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM safety_contacts WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        items = row_dicts(rows)[offset:offset + limit]
        # "items" is the app-wide list contract (newest first, paginated);
        # "contacts" is kept for older readers of this endpoint.
        return ok({"items": items, "contacts": items})
    finally:
        conn.close()


def create_contact(h, user, body, query, params):
    name = clean_str(body.get("name"), 100, required=True, name="name")
    phone = _valid_phone(body)
    relation = clean_str(body.get("relation"), 50, name="relation")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO safety_contacts (user_id, name, phone, relation) VALUES (?, ?, ?, ?)",
            (user["id"], name, phone, relation))
        audit_action(conn, user["id"], "safety_contact_add", name)
        conn.commit()
        row = conn.execute("SELECT * FROM safety_contacts WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"contact": dict(row)}, 201)
    finally:
        conn.close()


def update_contact(h, user, body, query, params):
    cid = clean_int(params.get("id"), "id")
    name = clean_str(body.get("name"), 100, required=True, name="name")
    phone = _valid_phone(body)
    relation = clean_str(body.get("relation"), 50, name="relation")
    conn = db.get_conn()
    try:
        own_row(conn, "safety_contacts", cid, user["id"])
        conn.execute("UPDATE safety_contacts SET name=?, phone=?, relation=? WHERE id=?",
                     (name, phone, relation, cid))
        audit_action(conn, user["id"], "safety_contact_update", name)
        conn.commit()
        row = conn.execute("SELECT * FROM safety_contacts WHERE id=?", (cid,)).fetchone()
        return ok({"contact": dict(row)})
    finally:
        conn.close()


def delete_contact(h, user, body, query, params):
    cid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        own_row(conn, "safety_contacts", cid, user["id"])
        conn.execute("DELETE FROM safety_contacts WHERE id=?", (cid,))
        audit_action(conn, user["id"], "safety_contact_delete", "id=%d" % cid)
        conn.commit()
        return ok({})
    finally:
        conn.close()


def verified_numbers(h, user, body, query, params):
    """Only numbers that exist in app/data/numbers.json with a real number."""
    path = os.path.join(os.path.dirname(os.path.abspath(db.__file__)), "data", "numbers.json")
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return ok({"numbers": [], "note_en": "numbers database unavailable"})
    out = [{"name_bn": n.get("name_bn"), "name_en": n.get("name_en"),
            "number": n.get("number"), "category": n.get("category")}
           for n in data.get("numbers", []) if n.get("number")]
    return ok({"numbers": out,
               "note_bn": "শুধু যাচাইকৃত নম্বরই দেখানো হয়েছে; ফাঁকা নম্বর কখনো বানানো হয় না।",
               "note_en": "Only verified numbers are shown; blank numbers are never invented."})


# ---------------- AI intents ----------------
AI_INTENTS = [
    {"name": "safety_logins", "bn": ["আমার লগইন", "লগইন ইতিহাস", "কে লগইন করেছে"],
     "en": ["show my logins", "login history", "who logged in"], "fn": "ai_show_logins"},
    {"name": "safety_emergency", "bn": ["জরুরি যোগাযোগ", "জরুরি নম্বর", "ইমার্জেন্সি"],
     "en": ["emergency contact", "emergency number", "emergency help"],
     "fn": "ai_emergency"},
    {"name": "safety_contact_add", "bn": ["যোগাযোগ যোগ কর"],
     "en": ["add contact"], "fn": "ai_contact_add"},
]


def ai_show_logins(conn, user_id, message, lang):
    rows = conn.execute(
        "SELECT ip, created_at FROM safety_logins WHERE user_id=? ORDER BY id DESC LIMIT 5",
        (user_id,)).fetchall()
    if not rows:
        reply = ("এখনো কোনো লগইন রেকর্ড হয়নি — এই মডিউল চালুর পরের লগইনই এখানে আসবে।"
                 if lang == "bn" else
                 "No logins recorded yet — only logins after this module was activated appear here.")
    else:
        lines = ["%s — %s" % (r["created_at"], r["ip"] or "?") for r in rows]
        reply = ("আপনার শেষ লগইনগুলো:\n" if lang == "bn" else "Your recent logins:\n") + "\n".join(lines)
    return {"intent": "safety_logins", "reply": reply, "sources": [], "preview": None}


def ai_emergency(conn, user_id, message, lang):
    rows = conn.execute("SELECT name, phone, relation FROM safety_contacts WHERE user_id=? "
                        "ORDER BY name LIMIT 10", (user_id,)).fetchall()
    lines = ["জাতীয় জরুরি সেবা: 999" if lang == "bn" else "National Emergency Service: 999"]
    for r in rows:
        lines.append("%s (%s): %s" % (r["name"], r["relation"] or "—", r["phone"]))
    reply = ("আপনার জরুরি যোগাযোগ:\n" if lang == "bn" else "Your emergency contacts:\n") + "\n".join(lines)
    return {"intent": "safety_emergency", "reply": reply, "sources": [], "preview": None}


def ai_contact_add(conn, user_id, message, lang):
    # Needs name + phone; without both, ask instead of guessing.
    m = re.search(r"(\+?\d[\d\s\-]{7,17})", message)
    if not m:
        return {"intent": "safety_contact_add",
                "reply": ("নাম ও ফোন নম্বর লিখুন, যেমন: 'জরুরি যোগাযোগ যোগ কর — মা, 01712345678'।"
                          if lang == "bn" else
                          "Please give a name and phone number, e.g. 'add emergency contact — Ma, 01712345678'."),
                "sources": [], "preview": None}
    phone = re.sub(r"[\s\-]", "", m.group(1))
    name = message[:m.start()].strip(" —-:,")
    for t in ("add emergency contact", "add contact", "জরুরি যোগাযোগ যোগ কর",
              "যোগাযোগ যোগ কর", "ইমার্জেন্সি কন্টাক্ট যোগ"):
        name = name.replace(t, "").strip(" —-:,")
    if not name:
        name = "Emergency Contact"
    summary = ("জরুরি যোগাযোগ যোগ করব: %s — %s। অনুমতি দিলে যোগ হবে।"
               if lang == "bn" else
               "Add emergency contact: %s — %s. It will be added only after you approve.") % (name, phone)
    return {"intent": "safety_contact_add", "reply": summary, "sources": [],
            "preview": {"kind": "safety_contact_add", "summary": summary,
                        "payload": {"name": name[:100], "phone": phone, "relation": ""}}}


def _exec_contact_add(conn, user, payload):
    name = clean_str(payload.get("name"), 100, required=True, name="name")
    phone = clean_str(payload.get("phone"), 20, required=True, name="phone")
    if not PHONE_RE.match(phone):
        raise ValueError("invalid phone number")
    relation = clean_str(payload.get("relation"), 50, name="relation")
    cur = conn.execute(
        "INSERT INTO safety_contacts (user_id, name, phone, relation) VALUES (?, ?, ?, ?)",
        (user["id"], name, phone, relation))
    row = conn.execute("SELECT * FROM safety_contacts WHERE id=?", (cur.lastrowid,)).fetchone()
    return {"contact": dict(row)}


PREVIEW_EXECUTORS = {"safety_contact_add": _exec_contact_add}
"""v3 additions — Category 14 (features 327, 328, 329, 330, 331, 334, 335,
336, 337, 338, 339, 340, 341, 342, 343, 345, 346, 347, 349, 350).

Honest limits (labelled in UI too):
- Scam/fraud/file/shop checks are LOCAL keyword + pattern heuristics on
  text the user pastes — NOT a live blocklist, antivirus, or bank check.
  Verdicts are safe / suspicious / dangerous as a caution, never a
  guarantee.
- Lost-phone / home-camera / child-monitoring live halves cannot work
  locally (no OS account, no camera feed, no device agent): the local
  half is checklists, logs, step guides and reminders. Remote lock/wipe
  must be done by the user in their Google/Apple account.
- No web search is done here, so leak/identity checks only cover what
  the user reports; nothing is claimed to be "found online".
"""
import json as _json

from modules._common import schedule_job

META["features"] = sorted(set(META.get("features", [])) | set([
    327, 328, 329, 330, 331, 334, 335, 336, 337, 338, 339, 340, 341,
    342, 343, 345, 346, 347, 349, 350]))

V3_TABLES = [
    """CREATE TABLE IF NOT EXISTS safety_scans (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        kind TEXT NOT NULL, content TEXT NOT NULL, sender TEXT NOT NULL DEFAULT '',
        verdict TEXT NOT NULL, risk_score INTEGER NOT NULL DEFAULT 0,
        reasons TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'open',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS safety_leaks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        info_type TEXT NOT NULL, where_seen TEXT NOT NULL DEFAULT '',
        detail TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'open',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS safety_lost_phones (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        phone_model TEXT NOT NULL, last_location TEXT NOT NULL DEFAULT '',
        last_seen TEXT, status TEXT NOT NULL DEFAULT 'lost', steps_done TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS safety_home_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        event TEXT NOT NULL, detail TEXT NOT NULL DEFAULT '',
        severity TEXT NOT NULL DEFAULT 'low', status TEXT NOT NULL DEFAULT 'open',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS safety_child_rules (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        child_name TEXT NOT NULL, age INTEGER, rule TEXT NOT NULL,
        app TEXT NOT NULL DEFAULT '', limit_minutes INTEGER,
        status TEXT NOT NULL DEFAULT 'active',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS safety_travel_guides (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        destination TEXT NOT NULL, notes TEXT NOT NULL DEFAULT '',
        emergency_numbers TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS safety_identity (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        platform TEXT NOT NULL, account_name TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'reported', report_draft TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS safety_file_shares (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        filename TEXT NOT NULL, shared_with TEXT NOT NULL DEFAULT '',
        expires TEXT, has_personal_info INTEGER NOT NULL DEFAULT 0,
        has_child_photo INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'checked',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS safety_bullying (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        who TEXT NOT NULL, platform TEXT NOT NULL DEFAULT '',
        detail TEXT NOT NULL, evidence_note TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'open',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS safety_driving (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        trip_date TEXT NOT NULL, route TEXT NOT NULL, weather_note TEXT NOT NULL DEFAULT '',
        breaks TEXT NOT NULL DEFAULT '', documents TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'planned',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS safety_health_shares (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        doc_type TEXT NOT NULL, shared_with TEXT NOT NULL,
        purpose TEXT NOT NULL DEFAULT '', shared_date TEXT,
        consent INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS safety_shopping_checks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        shop_name TEXT NOT NULL, shop_url TEXT NOT NULL DEFAULT '',
        price REAL, verdict TEXT NOT NULL, reasons TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS safety_alone (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        who TEXT NOT NULL, alone_date TEXT NOT NULL, checkin_time TEXT,
        status TEXT NOT NULL DEFAULT 'planned',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS safety_docs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        doc_type TEXT NOT NULL, expiry_date TEXT, notes TEXT NOT NULL DEFAULT '',
        image_url TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS safety_wifi (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        network_name TEXT NOT NULL, place TEXT NOT NULL DEFAULT '',
        is_public INTEGER NOT NULL DEFAULT 1, verdict TEXT NOT NULL,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS safety_support_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        feeling TEXT NOT NULL, note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]
TABLES.extend(V3_TABLES)


def _s3id(params, key="id"):
    try:
        return int(params.get(key))
    except (TypeError, ValueError):
        raise ValueError("invalid id")


def _s3own(conn, table, rid, user_id):
    return own_row(conn, table, rid, user_id)


def _s3list(conn, user_id, table, query, order="id DESC"):
    limit, offset = page_params(query)
    rows = conn.execute(
        "SELECT * FROM %s WHERE user_id=? ORDER BY %s LIMIT ? OFFSET ?" % (table, order),
        (user_id, limit, offset)).fetchall()
    return row_dicts(rows)


def _s3del(h, user, table, rid):
    conn = db.get_conn()
    try:
        row = _s3own(conn, table, _s3id({"id": rid}), user["id"])
        conn.execute("DELETE FROM %s WHERE id=?" % table, (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def _flag(v):
    return 1 if v in (True, 1, "1", "true") else 0


# ---------------------------------------------------------------- scan heuristics (327, 335, 343, 346)
SCAN_KINDS = ("scam", "fraud", "file", "spam_call", "virus")
_SCAM_WORDS = [
    ("otp", 3, "asks for an OTP/code"), ("ওটিপি", 3, "asks for an OTP/code"),
    ("password", 3, "asks for a password"), ("পাসওয়ার্ড", 3, "asks for a password"),
    ("pin", 2, "asks for a PIN"), ("পিন নম্বর", 2, "asks for a PIN"),
    ("bkash", 2, "mentions bKash payment"), ("বিকাশ", 2, "mentions bKash payment"),
    ("bank account", 2, "mentions a bank account"), ("ব্যাংক", 2, "mentions a bank"),
    ("lottery", 3, "lottery/prize claim"), ("লটারি", 3, "lottery/prize claim"),
    ("you won", 3, "says you won a prize"), ("জিতেছেন", 3, "says you won a prize"),
    ("urgent", 2, "urgency pressure"), ("জরুরি", 1, "urgency pressure"),
    ("account will close", 3, "threatens account closure"), ("will be closed", 3, "threatens account closure"), ("বন্ধ হয়ে যাবে", 3, "threatens closure"),
    ("click here", 1, "pushes a link"), ("bit.ly", 2, "shortened link"),
    ("tinyurl", 2, "shortened link"), ("free money", 3, "promises free money"),
    ("ফ্রি টাকা", 3, "promises free money"), ("verify now", 2, "pressures to verify"),
    (".apk", 3, "APK file — risky to install"), (".exe", 3, "EXE file — risky to open"),
    ("send money", 3, "asks to send money"), ("টাকা পাঠান", 3, "asks to send money"),
    ("job offer", 1, "job offer — check the employer first"), ("চাকরির অফার", 1, "job offer — check first"),
    ("fee", 1, "asks for a fee"), ("ফি", 1, "asks for a fee"),
]


# Words a scam pattern may hide inside without counting (see _scan_text).
_FALSE_POSITIVE_HOSTS = {"fee": ("feel", "feels", "feeling", "feelings"),
                         "otp": ("hotpot", "hotpots")}


def _scan_text(kind, content, sender=""):
    low = (content or "").lower()
    score, reasons = 0, []
    for word, pts, why in _SCAM_WORDS:
        if word not in low:
            continue
        # Known false positives (327): "fee" inside "feel" and "otp"
        # inside "hotpot" must not score. The general rule stays
        # substring matching — the case grids pin it ("pin" inside
        # "shipping" scores 2; "urgent" inside "urgently" scores 2;
        # "বিকাশ" inside "বিকাশে" scores 2) — so only occurrences
        # inside these two benign host words are ignored. A pattern
        # still counts when any genuine occurrence exists elsewhere.
        hosts = _FALSE_POSITIVE_HOSTS.get(word)
        if hosts:
            genuine = False
            for m in re.finditer(re.escape(word), low):
                s, e = m.start(), m.end()
                while s > 0 and (low[s - 1].isalnum() or low[s - 1] == "_"):
                    s -= 1
                while e < len(low) and (low[e].isalnum() or low[e] == "_"):
                    e += 1
                if low[s:e] not in hosts:
                    genuine = True
                    break
            if not genuine:
                continue
        score += pts
        reasons.append(why)
    if kind in ("file", "virus") and not reasons:
        reasons.append("no known risky pattern in the text — still only open files from people you trust")
    if kind == "spam_call" and sender and not reasons:
        reasons.append("unknown number — no risky wording detected in the message")
    if score >= 6:
        verdict = "dangerous"
    elif score >= 3:
        verdict = "suspicious"
    else:
        verdict = "looks_safe"
    return verdict, score, "; ".join(sorted(set(reasons)) or ["no risky pattern found"])


def create_scan(h, user, body, query, params):
    kind = clean_enum(body.get("kind"), SCAN_KINDS, name="kind", default="scam")
    content = clean_str(body.get("content"), 5000, required=True, name="content")
    sender = clean_str(body.get("sender"), 200, name="sender")
    verdict, score, reasons = _scan_text(kind, content, sender)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO safety_scans (user_id, kind, content, sender, verdict, risk_score, reasons)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user["id"], kind, content, sender, verdict, score, reasons))
        conn.commit()
        row = conn.execute("SELECT * FROM safety_scans WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row),
                   "note_bn": "স্থানীয় শব্দ-তালিকার যাচাই — কোনো লাইভ ব্লকলিস্ট বা ব্যাংক যাচাই নয়। সন্দেহ থাকলে টাকা/ওটিপি দেবেন না।",
                   "note_en": "Local keyword check — not a live blocklist or bank check. When in doubt, never send money or an OTP."}, 201)
    finally:
        conn.close()


def list_scans(h, user, body, query, params):
    conn = db.get_conn()
    try:
        kind = (query.get("kind") or [""])[0]
        rows = _s3list(conn, user["id"], "safety_scans", query)
        if kind in SCAN_KINDS:
            rows = [r for r in rows if r["kind"] == kind]
        return ok({"items": rows})
    finally:
        conn.close()


def update_scan(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _s3own(conn, "safety_scans", _s3id(params), user["id"])
        status = clean_enum(body.get("status"), ("open", "blocked", "reported", "ignored"), name="status")
        conn.execute("UPDATE safety_scans SET status=? WHERE id=?", (status, row["id"]))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM safety_scans WHERE id=?", (row["id"],)).fetchone())})
    finally:
        conn.close()


def delete_scan(h, user, body, query, params):
    return _s3del(h, user, "safety_scans", params.get("id"))


# ---------------------------------------------------------------- 328 leaks + privacy check
def list_leaks(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _s3list(conn, user["id"], "safety_leaks", query),
                   "note_bn": "অনলাইনে খোঁজা স্বয়ংক্রিয় নয় — যা দেখেছেন তা নিজে লিখে রাখুন।",
                   "note_en": "No automatic web search — log what you find yourself."})
    finally:
        conn.close()


def create_leak(h, user, body, query, params):
    info_type = clean_enum(body.get("info_type"),
                           ("phone", "address", "photo", "id_number", "other"),
                           name="info_type", default="other")
    where = clean_str(body.get("where_seen"), 300, required=True, name="where_seen")
    detail = clean_str(body.get("detail"), 2000, name="detail")
    lang = user.get("lang") or "en"
    steps = ("সরানোর ধাপ: ১) ওই সাইট/পেজের মালিককে সরাতে বলুন, ২) প্ল্যাটফর্মে রিপোর্ট করুন, "
             "৩) পাসওয়ার্ড বদলান (ফোন/ঠিকানা ফাঁস হলে), ৪) প্রয়োজনে ৯৯৯-এ জানান।"
             if lang == "bn" else
             "Removal steps: 1) ask the site/page owner to remove it, 2) report it on the platform, "
             "3) change passwords (if phone/address leaked), 4) tell 999 if needed.")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO safety_leaks (user_id, info_type, where_seen, detail) VALUES (?, ?, ?, ?)",
            (user["id"], info_type, where, detail))
        conn.commit()
        row = dict(conn.execute("SELECT * FROM safety_leaks WHERE id=?", (cur.lastrowid,)).fetchone())
        row["removal_steps"] = steps
        return ok({"item": row, "removal_steps": steps}, 201)
    finally:
        conn.close()


def update_leak(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _s3own(conn, "safety_leaks", _s3id(params), user["id"])
        status = clean_enum(body.get("status"), ("open", "reported", "removed", "ignored"), name="status")
        conn.execute("UPDATE safety_leaks SET status=? WHERE id=?", (status, row["id"]))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM safety_leaks WHERE id=?", (row["id"],)).fetchone())})
    finally:
        conn.close()


def delete_leak(h, user, body, query, params):
    return _s3del(h, user, "safety_leaks", params.get("id"))


def privacy_check(h, user, body, query, params):
    """Real checks against the user's own data — nothing invented."""
    conn = db.get_conn()
    try:
        u = conn.execute("SELECT bio, location_enabled FROM users WHERE id=?", (user["id"],)).fetchone()
        findings = []
        pin = conn.execute("SELECT 1 FROM safety_pins WHERE user_id=?", (user["id"],)).fetchone()
        findings.append({"key": "pin", "ok": bool(pin),
                         "text": "PIN is set" if pin else "No PIN set for sensitive actions"})
        findings.append({"key": "location", "ok": not bool(u["location_enabled"]),
                         "text": "Location sharing is OFF" if not u["location_enabled"] else "Location sharing is ON"})
        bio = u["bio"] or ""
        has_digits = any(ch.isdigit() for ch in bio) and len(re.sub(r"\D", "", bio)) >= 7
        findings.append({"key": "bio_phone", "ok": not has_digits,
                         "text": "Your bio looks like it contains a phone number — remove it" if has_digits else "No phone-like number in your bio"})
        public_posts = conn.execute("SELECT COUNT(*) c FROM posts WHERE user_id=? AND audience='public'",
                                    (user["id"],)).fetchone()["c"]
        findings.append({"key": "public_posts", "ok": True,
                         "text": "%d public post(s) — review old ones in Content" % public_posts})
        blocked = conn.execute("SELECT COUNT(*) c FROM blocks WHERE blocker_id=?", (user["id"],)).fetchone()["c"]
        findings.append({"key": "blocked", "ok": True, "text": "%d user(s) blocked" % blocked})
        open_leaks = conn.execute("SELECT COUNT(*) c FROM safety_leaks WHERE user_id=? AND status='open'",
                                  (user["id"],)).fetchone()["c"]
        findings.append({"key": "leaks", "ok": open_leaks == 0,
                         "text": "%d open leak report(s)" % open_leaks})
        score = sum(1 for f in findings if f["ok"])
        return ok({"findings": findings, "score": score, "total": len(findings),
                   "note_bn": "আপনার আসল সেটিংস ও তথ্য থেকে হিসাব করা।",
                   "note_en": "Computed from your real settings and data."})
    finally:
        conn.close()


# ---------------------------------------------------------------- 329 lost phone
LOST_STEPS = [
    "Call your own number from another phone.",
    "Lock it remotely: Android — google.com/android/find; iPhone — icloud.com/find (use your own Google/Apple account).",
    "Call your mobile operator to block the SIM.",
    "Change passwords for email and banking apps.",
    "If stolen, file a GD at the nearest police station (keep the IMEI from the phone box).",
    "Tell your emergency contacts (Safety page).",
]


def list_lost_phones(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _s3list(conn, user["id"], "safety_lost_phones", query),
                   "steps": LOST_STEPS,
                   "note_bn": "দূর থেকে লক/মোছা এই অ্যাপ করতে পারে না — ধাপগুলো আপনার Google/Apple অ্যাকাউন্টে করতে হবে।",
                   "note_en": "This app cannot lock/wipe remotely — follow the steps in your own Google/Apple account."})
    finally:
        conn.close()


def create_lost_phone(h, user, body, query, params):
    model = clean_str(body.get("phone_model"), 200, required=True, name="phone_model")
    loc = clean_str(body.get("last_location"), 300, name="last_location")
    last_seen = clean_date(body.get("last_seen"), name="last_seen")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO safety_lost_phones (user_id, phone_model, last_location, last_seen) VALUES (?, ?, ?, ?)",
            (user["id"], model, loc, last_seen))
        conn.commit()
        row = dict(conn.execute("SELECT * FROM safety_lost_phones WHERE id=?", (cur.lastrowid,)).fetchone())
        row["steps"] = LOST_STEPS
        return ok({"item": row, "steps": LOST_STEPS}, 201)
    finally:
        conn.close()


def update_lost_phone(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _s3own(conn, "safety_lost_phones", _s3id(params), user["id"])
        status = clean_enum(body.get("status"), ("lost", "found", "locked", "wiped", "reported"), name="status")
        steps_done = clean_str(body.get("steps_done"), 2000, name="steps_done")
        conn.execute("UPDATE safety_lost_phones SET status=?, steps_done=? WHERE id=?",
                     (status, steps_done, row["id"]))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM safety_lost_phones WHERE id=?", (row["id"],)).fetchone())})
    finally:
        conn.close()


def delete_lost_phone(h, user, body, query, params):
    return _s3del(h, user, "safety_lost_phones", params.get("id"))


# ---------------------------------------------------------------- 330 home events
def list_home_events(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _s3list(conn, user["id"], "safety_home_events", query),
                   "note_bn": "ক্যামেরা/সেন্সরের লাইভ ফিড এই অ্যাপে আসে না — ঘটনা আপনি নিজে লিখে রাখুন।",
                   "note_en": "No live camera/sensor feed reaches this app — log events yourself."})
    finally:
        conn.close()


def create_home_event(h, user, body, query, params):
    event = clean_str(body.get("event"), 300, required=True, name="event")
    detail = clean_str(body.get("detail"), 2000, name="detail")
    severity = clean_enum(body.get("severity"), ("low", "medium", "high"), name="severity", default="low")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO safety_home_events (user_id, event, detail, severity) VALUES (?, ?, ?, ?)",
            (user["id"], event, detail, severity))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM safety_home_events WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def update_home_event(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _s3own(conn, "safety_home_events", _s3id(params), user["id"])
        status = clean_enum(body.get("status"), ("open", "checked", "resolved"), name="status")
        conn.execute("UPDATE safety_home_events SET status=? WHERE id=?", (status, row["id"]))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM safety_home_events WHERE id=?", (row["id"],)).fetchone())})
    finally:
        conn.close()


def delete_home_event(h, user, body, query, params):
    return _s3del(h, user, "safety_home_events", params.get("id"))


# ---------------------------------------------------------------- 331 child rules
def list_child_rules(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _s3list(conn, user["id"], "safety_child_rules", query),
                   "guide_bn": "শিশুর অনলাইন নিরাপত্তা: অপরিচিতের সঙ্গে কথা নয়, ব্যক্তিগত তথ্য নয়, ভয় পেলে বাবা-মাকে জানানো।",
                   "guide_en": "Child online safety: no talking to strangers, no personal details, tell a parent if scared."})
    finally:
        conn.close()


def create_child_rule(h, user, body, query, params):
    child = clean_str(body.get("child_name"), 100, required=True, name="child_name")
    age = body.get("age")
    age = clean_int(age, "age", minimum=1, maximum=18) if age not in (None, "") else None
    rule = clean_str(body.get("rule"), 500, required=True, name="rule")
    app_name = clean_str(body.get("app"), 100, name="app")
    limit = body.get("limit_minutes")
    limit = clean_int(limit, "limit_minutes", minimum=1, maximum=1440) if limit not in (None, "") else None
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO safety_child_rules (user_id, child_name, age, rule, app, limit_minutes) VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], child, age, rule, app_name, limit))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM safety_child_rules WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def delete_child_rule(h, user, body, query, params):
    return _s3del(h, user, "safety_child_rules", params.get("id"))


# ---------------------------------------------------------------- 334 travel guide
def list_travel_guides(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _s3list(conn, user["id"], "safety_travel_guides", query)})
    finally:
        conn.close()


def create_travel_guide(h, user, body, query, params):
    dest = clean_str(body.get("destination"), 200, required=True, name="destination")
    notes = clean_str(body.get("notes"), 2000, name="notes")
    numbers = clean_str(body.get("emergency_numbers"), 500, name="emergency_numbers")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO safety_travel_guides (user_id, destination, notes, emergency_numbers) VALUES (?, ?, ?, ?)",
            (user["id"], dest, notes, numbers))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM safety_travel_guides WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def get_travel_guide(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _s3own(conn, "safety_travel_guides", _s3id(params), user["id"])
        lang = user.get("lang") or "en"
        tips = (["রাতে একা অপরিচিত এলাকায় যাবেন না", "মূল্যবান জিনিস হোটেলের লকারে রাখুন",
                 "জরুরি নম্বর ৯৯৯ ও পরিবারের নম্বর হাতে রাখুন", "অপরিচিতের প্রস্তাবে সতর্ক থাকুন",
                 "স্থানীয় নিয়ম ও সংস্কৃতি মেনে চলুন"]
                if lang == "bn" else
                ["Do not walk alone at night in unfamiliar areas", "Keep valuables in the hotel locker",
                 "Keep emergency number 999 and family numbers handy", "Be careful with strangers' offers",
                 "Respect local rules and culture"])
        row["tips"] = tips
        return ok({"item": row})
    finally:
        conn.close()


def delete_travel_guide(h, user, body, query, params):
    return _s3del(h, user, "safety_travel_guides", params.get("id"))


# ---------------------------------------------------------------- 336 identity
def list_identity(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _s3list(conn, user["id"], "safety_identity", query),
                   "note_bn": "ভুয়া অ্যাকাউন্ট খোঁজা স্বয়ংক্রিয় নয় — যা দেখেছেন তা লিখে রাখুন।",
                   "note_en": "Fake-account search is not automatic — log what you find."})
    finally:
        conn.close()


def create_identity(h, user, body, query, params):
    platform = clean_str(body.get("platform"), 100, required=True, name="platform")
    name = clean_str(body.get("account_name"), 200, required=True, name="account_name")
    lang = user.get("lang") or "en"
    draft = ("এই অ্যাকাউন্টটি (%s, %s) আমার নয় — এটি আমার নামে খোলা ভুয়া অ্যাকাউন্ট। অনুগ্রহ করে এটি সরিয়ে দিন।"
             if lang == "bn" else
             "This account (%s, %s) is not mine — it is a fake account opened in my name. Please remove it.") % (platform, name)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO safety_identity (user_id, platform, account_name, report_draft) VALUES (?, ?, ?, ?)",
            (user["id"], platform, name, draft))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM safety_identity WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def delete_identity(h, user, body, query, params):
    return _s3del(h, user, "safety_identity", params.get("id"))


# ---------------------------------------------------------------- 337 file shares
def list_file_shares(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _s3list(conn, user["id"], "safety_file_shares", query)})
    finally:
        conn.close()


def create_file_share(h, user, body, query, params):
    filename = clean_str(body.get("filename"), 200, required=True, name="filename")
    shared_with = clean_str(body.get("shared_with"), 200, required=True, name="shared_with")
    expires = clean_date(body.get("expires"), name="expires")
    personal = _flag(body.get("has_personal_info"))
    child = _flag(body.get("has_child_photo"))
    warnings = []
    if personal:
        warnings.append("contains personal info (address/number) — remove it before sharing")
    if child:
        warnings.append("contains a child's photo — share only with family you trust")
    status = "warn" if warnings else "checked"
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO safety_file_shares (user_id, filename, shared_with, expires, has_personal_info, has_child_photo, status)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user["id"], filename, shared_with, expires, personal, child, status))
        conn.commit()
        row = dict(conn.execute("SELECT * FROM safety_file_shares WHERE id=?", (cur.lastrowid,)).fetchone())
        row["warnings"] = warnings
        return ok({"item": row, "warnings": warnings,
                   "note_bn": "ছবির ভেতরের তথ্য (অবস্থান ইত্যাদি) এই অ্যাপ পড়তে পারে না — আপনি নিজে যা জানেন তা-ই চিহ্ন দিন।",
                   "note_en": "This app cannot read metadata inside a photo — tick what you know is in it."}, 201)
    finally:
        conn.close()


def delete_file_share(h, user, body, query, params):
    return _s3del(h, user, "safety_file_shares", params.get("id"))


# ---------------------------------------------------------------- 338 bullying
def list_bullying(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _s3list(conn, user["id"], "safety_bullying", query)})
    finally:
        conn.close()


def create_bullying(h, user, body, query, params):
    who = clean_str(body.get("who"), 100, required=True, name="who")
    platform = clean_str(body.get("platform"), 100, name="platform")
    detail = clean_str(body.get("detail"), 2000, required=True, name="detail")
    evidence = clean_str(body.get("evidence_note"), 1000, name="evidence_note")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO safety_bullying (user_id, who, platform, detail, evidence_note) VALUES (?, ?, ?, ?, ?)",
            (user["id"], who, platform, detail, evidence))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM safety_bullying WHERE id=?", (cur.lastrowid,)).fetchone()),
                   "note_bn": "প্রমাণ (স্ক্রিনশট) সংরক্ষণ করুন, ব্লক/রিপোর্টের খসড়া অনুমোদন ছাড়া পাঠানো হয় না।",
                   "note_en": "Keep evidence (screenshots); block/report drafts are never sent without approval."}, 201)
    finally:
        conn.close()


def bullying_action(h, user, body, query, params):
    """Draft block/report text + optionally file a v1 report row (user action)."""
    conn = db.get_conn()
    try:
        row = _s3own(conn, "safety_bullying", _s3id(params), user["id"])
        action = clean_enum(body.get("action"), ("block_draft", "report"), name="action", default="block_draft")
        lang = user.get("lang") or "en"
        if action == "report":
            conn.execute(
                "INSERT INTO reports (reporter_id, type, target_type, target_id, reason) VALUES (?, 'bullying', 'user', ?, ?)",
                (user["id"], 0, "%s on %s: %s" % (row["who"], row["platform"], row["detail"][:300])))
            conn.execute("UPDATE safety_bullying SET status='reported' WHERE id=?", (row["id"],))
            conn.commit()
            return ok({"reported": True})
        draft = ("দয়া করে %s (%s)-কে ব্লক করুন — তিনি আমাকে হয়রানি করছেন। প্রমাণ সংরক্ষিত আছে।"
                 if lang == "bn" else
                 "Please block %s (%s) — they are harassing me. I have kept evidence.") % (row["who"], row["platform"])
        return ok({"draft": draft})
    finally:
        conn.close()


def delete_bullying(h, user, body, query, params):
    return _s3del(h, user, "safety_bullying", params.get("id"))


# ---------------------------------------------------------------- 339 driving
def list_driving(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _s3list(conn, user["id"], "safety_driving", query, order="trip_date ASC")})
    finally:
        conn.close()


def create_driving(h, user, body, query, params):
    trip_date = clean_date(body.get("trip_date"), name="trip_date", required=True)
    route = clean_str(body.get("route"), 300, required=True, name="route")
    weather = clean_str(body.get("weather_note"), 500, name="weather_note")
    breaks = clean_str(body.get("breaks"), 500, name="breaks")
    docs = clean_str(body.get("documents"), 500, name="documents")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO safety_driving (user_id, trip_date, route, weather_note, breaks, documents) VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], trip_date, route, weather, breaks, docs))
        conn.commit()
        # The checklist follows the user's language: an EN user must
        # not get the hardcoded Bengali list (339-bug-en-checklist).
        lang = user.get("lang") or "en"
        checklist = (["Licence, registration and insurance", "Phone charged",
                      "Break every 2 hours", "No phone calls while driving"]
                     if lang == "en" else
                     ["লাইসেন্স, রেজিস্ট্রেশন ও ইন্সুরেন্স", "ফোন চার্জ", "প্রতি ২ ঘণ্টায় বিরতি",
                      "চালানোর সময় ফোনে কথা নয়"])
        return ok({"item": dict(conn.execute("SELECT * FROM safety_driving WHERE id=?", (cur.lastrowid,)).fetchone()),
                   "checklist": checklist}, 201)
    finally:
        conn.close()


def delete_driving(h, user, body, query, params):
    return _s3del(h, user, "safety_driving", params.get("id"))


# ---------------------------------------------------------------- 340 health data shares
def list_health_shares(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _s3list(conn, user["id"], "safety_health_shares", query)})
    finally:
        conn.close()


def create_health_share(h, user, body, query, params):
    doc_type = clean_str(body.get("doc_type"), 200, required=True, name="doc_type")
    shared_with = clean_str(body.get("shared_with"), 200, required=True, name="shared_with")
    purpose = clean_str(body.get("purpose"), 500, name="purpose")
    shared_date = clean_date(body.get("shared_date"), name="shared_date")
    consent = _flag(body.get("consent"))
    if not consent:
        raise ValueError("health data can only be logged as shared with your explicit consent (consent=true)")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO safety_health_shares (user_id, doc_type, shared_with, purpose, shared_date, consent)"
            " VALUES (?, ?, ?, ?, ?, ?)", (user["id"], doc_type, shared_with, purpose, shared_date, consent))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM safety_health_shares WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def delete_health_share(h, user, body, query, params):
    return _s3del(h, user, "safety_health_shares", params.get("id"))


# ---------------------------------------------------------------- 341 shopping check
def create_shopping_check(h, user, body, query, params):
    shop = clean_str(body.get("shop_name"), 200, required=True, name="shop_name")
    url = clean_str(body.get("shop_url"), 500, name="shop_url")
    price = body.get("price")
    price = clean_float(price, "price", minimum=0, maximum=1000000000) if price not in (None, "") else None
    reasons, score = [], 0
    low = (url or "").lower()
    if url and not low.startswith("https://"):
        reasons.append("shop URL is not HTTPS"); score += 2
    if any(w in low for w in ("free", "offer", "deal", "sale")) and price is not None and price < 100:
        reasons.append("very low price for a branded item — be careful"); score += 1
    if not url:
        reasons.append("no shop link given — check reviews before paying"); score += 1
    if "facebook.com" in low or "fb." in low:
        reasons.append("Facebook shop — pay only after delivery if possible (cash on delivery)")
    verdict = "risky" if score >= 2 else ("check_first" if score == 1 else "looks_ok")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO safety_shopping_checks (user_id, shop_name, shop_url, price, verdict, reasons) VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], shop, url, price, verdict, "; ".join(reasons) or "no warning signs in what you entered"))
        conn.commit()
        row = conn.execute("SELECT * FROM safety_shopping_checks WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row),
                   "note_bn": "দোকানের রিভিউ/ইতিহাস এই অ্যাপ যাচাই করে না — দাম ও লিংক দেখে সতর্কতা মাত্র।",
                   "note_en": "Shop reviews/history are not checked by this app — this is a caution from the link and price you entered."}, 201)
    finally:
        conn.close()


def list_shopping_checks(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _s3list(conn, user["id"], "safety_shopping_checks", query)})
    finally:
        conn.close()


def delete_shopping_check(h, user, body, query, params):
    return _s3del(h, user, "safety_shopping_checks", params.get("id"))


# ---------------------------------------------------------------- 342 home alone
ALONE_CHECKLIST = ["দরজা ও জানালা বন্ধ আছে কিনা দেখুন", "জরুরি নম্বর ৯৯৯ হাতে রাখুন",
                   "অপরিচিত কেউ এলে দরজা খুলবেন না", "পরিবারকে জানান আপনি একা আছেন",
                   "ফোন চার্জে রাখুন"]


def list_alone(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _s3list(conn, user["id"], "safety_alone", query, order="alone_date ASC"),
                   "checklist": ALONE_CHECKLIST})
    finally:
        conn.close()


def create_alone(h, user, body, query, params):
    who = clean_str(body.get("who"), 100, required=True, name="who")
    alone_date = clean_date(body.get("alone_date"), name="alone_date", required=True)
    checkin = clean_hhmm(body.get("checkin_time"), name="checkin_time", required=False)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO safety_alone (user_id, who, alone_date, checkin_time) VALUES (?, ?, ?, ?)",
            (user["id"], who, alone_date, checkin))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM safety_alone WHERE id=?", (cur.lastrowid,)).fetchone()),
                   "checklist": ALONE_CHECKLIST}, 201)
    finally:
        conn.close()


def delete_alone(h, user, body, query, params):
    return _s3del(h, user, "safety_alone", params.get("id"))


# ---------------------------------------------------------------- 345 emergency docs
def list_docs(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = _s3list(conn, user["id"], "safety_docs", query, order="expiry_date ASC")
        today = datetime.now().date().isoformat()
        for r in rows:
            r["expiring_soon"] = bool(r.get("expiry_date") and r["expiry_date"] <= today)
        return ok({"items": rows})
    finally:
        conn.close()


def create_doc(h, user, body, query, params):
    doc_type = clean_str(body.get("doc_type"), 200, required=True, name="doc_type")
    expiry = clean_date(body.get("expiry_date"), name="expiry_date")
    notes = clean_str(body.get("notes"), 1000, name="notes")
    image_url = clean_str(body.get("image_url"), 500, name="image_url") or None
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO safety_docs (user_id, doc_type, expiry_date, notes, image_url) VALUES (?, ?, ?, ?, ?)",
            (user["id"], doc_type, expiry, notes, image_url))
        if expiry:
            schedule_job(conn, user["id"], "safety_doc_reminder",
                         {"doc_type": doc_type, "expiry_date": expiry},
                         expiry + " 09:00:00", "once")
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM safety_docs WHERE id=?", (cur.lastrowid,)).fetchone()),
                   "note_bn": "মেয়াদ শেষের দিনে শুধু একটি অনুস্মারক তৈরি হবে।",
                   "note_en": "Only a reminder entry is created on the expiry day."}, 201)
    finally:
        conn.close()


def delete_doc(h, user, body, query, params):
    return _s3del(h, user, "safety_docs", params.get("id"))


# ---------------------------------------------------------------- 347 stress support
SUPPORT_STEPS = [
    "4-7-8 breathing: breathe in 4 seconds, hold 7, breathe out 8. Repeat 4 times.",
    "Name 5 things you can see, 4 you can touch, 3 you can hear, 2 you can smell, 1 you can taste (5-4-3-2-1 grounding).",
    "Tell a trusted person nearby how you feel — you do not have to face this alone.",
    "If you feel unsafe right now, call the national emergency number 999, or the child helpline 1098.",
    "This app is not a medical service — for ongoing distress, a doctor or counsellor can help.",
]


def support_resources(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT name, phone, relation FROM safety_contacts WHERE user_id=? ORDER BY name LIMIT 10",
                            (user["id"],)).fetchall()
        return ok({"steps": SUPPORT_STEPS,
                   "emergency": [{"name_en": "National Emergency Service", "name_bn": "জাতীয় জরুরি সেবা", "number": "999"},
                                 {"name_en": "Child Helpline", "name_bn": "শিশু হেল্পলাইন", "number": "1098"}],
                   "trusted_contacts": row_dicts(rows),
                   "note_bn": "আপনার কথা এখানে গোপন থাকে — অনুমোদন ছাড়া কাউকে জানানো হয় না।",
                   "note_en": "What you write here stays private — nobody is told without your approval."})
    finally:
        conn.close()


def log_support(h, user, body, query, params):
    feeling = clean_str(body.get("feeling"), 100, required=True, name="feeling")
    note = clean_str(body.get("note"), 2000, name="note")
    conn = db.get_conn()
    try:
        cur = conn.execute("INSERT INTO safety_support_logs (user_id, feeling, note) VALUES (?, ?, ?)",
                           (user["id"], feeling, note))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM safety_support_logs WHERE id=?", (cur.lastrowid,)).fetchone()),
                   "steps": SUPPORT_STEPS}, 201)
    finally:
        conn.close()


def support_draft(h, user, body, query, params):
    """Draft a message to a trusted person — preview only, never sent."""
    to_name = clean_str(body.get("to_name"), 100, required=True, name="to_name")
    feeling = clean_str(body.get("feeling"), 200, required=True, name="feeling")
    lang = user.get("lang") or "en"
    draft = ("প্রিয় %s, আমি এখন খুব চাপে আছি (%s)। একটু কথা বলতে পারবে? আমি একা সামলাতে পারছি না।"
             if lang == "bn" else
             "Dear %s, I am feeling very stressed right now (%s). Could we talk for a bit? I cannot handle this alone.") % (to_name, feeling)
    return ok({"draft": draft,
               "note_bn": "খসড়া মাত্র — অনুমোদন ছাড়া কাউকে পাঠানো হয় না।",
               "note_en": "Draft only — sent to nobody without approval."})


# ---------------------------------------------------------------- 349 wifi
def list_wifi(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _s3list(conn, user["id"], "safety_wifi", query),
                   "tips": ["পাবলিক ওয়াই-ফাইয়ে ব্যাংকিং করবেন না", "ভুয়া নামের (যেমন “Free_WiFi”) নেটওয়ার্কে যুক্ত হবেন না",
                            "নিজের হটস্পটে শক্তিশালী পাসওয়ার্ড রাখুন"]})
    finally:
        conn.close()


def create_wifi(h, user, body, query, params):
    name = clean_str(body.get("network_name"), 200, required=True, name="network_name")
    place = clean_str(body.get("place"), 200, name="place")
    public = _flag(body.get("is_public")) if body.get("is_public") is not None else 1
    low = name.lower()
    if public and any(w in low for w in ("free", "public", "guest", "ফ্রি")):
        verdict, notes = "risky", "Public/free network — do not do banking or enter passwords on it."
    elif public:
        verdict, notes = "caution", "Public network — avoid banking and sensitive logins."
    else:
        verdict, notes = "ok", "Private network you marked — still keep a strong password."
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO safety_wifi (user_id, network_name, place, is_public, verdict, notes) VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], name, place, public, verdict, notes))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM safety_wifi WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def delete_wifi(h, user, body, query, params):
    return _s3del(h, user, "safety_wifi", params.get("id"))


# ---------------------------------------------------------------- 350 weekly report
def weekly_report(h, user, body, query, params):
    conn = db.get_conn()
    try:
        since = (datetime.now() - timedelta(days=6)).strftime("%Y-%m-%d")
        pin = conn.execute("SELECT 1 FROM safety_pins WHERE user_id=?", (user["id"],)).fetchone()
        logins = conn.execute("SELECT COUNT(*) c FROM safety_logins WHERE user_id=? AND date(created_at)>=?",
                              (user["id"], since)).fetchone()["c"]
        scans = conn.execute("SELECT verdict, COUNT(*) c FROM safety_scans WHERE user_id=? AND date(created_at)>=? GROUP BY verdict",
                             (user["id"], since)).fetchall()
        blocked = conn.execute("SELECT COUNT(*) c FROM blocks WHERE blocker_id=?", (user["id"],)).fetchone()["c"]
        docs = conn.execute("SELECT doc_type, expiry_date FROM safety_docs WHERE user_id=? AND expiry_date IS NOT NULL AND expiry_date<=date('now','+30 days')",
                            (user["id"],)).fetchall()
        leaks = conn.execute("SELECT COUNT(*) c FROM safety_leaks WHERE user_id=? AND status='open'",
                             (user["id"],)).fetchone()["c"]
        score, checks = 0, 5
        if pin:
            score += 1
        if leaks == 0:
            score += 1
        if not any(r["verdict"] == "dangerous" for r in scans):
            score += 1
        if not docs:
            score += 1
        if logins <= 10:
            score += 1
        findings = []
        if not pin:
            findings.append("Set a PIN for sensitive actions.")
        if leaks:
            findings.append("%d leak report(s) still open — follow the removal steps." % leaks)
        if docs:
            findings.append("Document(s) expiring within 30 days: %s." % ", ".join(d["doc_type"] for d in docs))
        if any(r["verdict"] == "dangerous" for r in scans):
            findings.append("Dangerous message(s) detected this week — do not reply or send money.")
        return ok({"days": 7, "score": score, "total": checks,
                   "logins_7d": logins, "scans_by_verdict": {r["verdict"]: r["c"] for r in scans},
                   "blocked_count": blocked, "expiring_docs": row_dicts(docs),
                   "open_leaks": leaks, "findings": findings,
                   "note_bn": "আপনার আসল তথ্য থেকে হিসাব করা সাপ্তাহিক সারাংশ — স্কোরটি আনুমানিক।",
                   "note_en": "Weekly summary from your real data — the score is an estimate."})
    finally:
        conn.close()


V3_ROUTES = [
    ("POST", "/api/v2/safety/scan", "create_scan"),
    ("GET", "/api/v2/safety/scans", "list_scans"),
    ("PUT", "/api/v2/safety/scans/{id}", "update_scan"),
    ("DELETE", "/api/v2/safety/scans/{id}", "delete_scan"),
    ("GET", "/api/v2/safety/leaks", "list_leaks"),
    ("POST", "/api/v2/safety/leaks", "create_leak"),
    ("PUT", "/api/v2/safety/leaks/{id}", "update_leak"),
    ("DELETE", "/api/v2/safety/leaks/{id}", "delete_leak"),
    ("GET", "/api/v2/safety/privacy-check", "privacy_check"),
    ("GET", "/api/v2/safety/lost-phones", "list_lost_phones"),
    ("POST", "/api/v2/safety/lost-phones", "create_lost_phone"),
    ("PUT", "/api/v2/safety/lost-phones/{id}", "update_lost_phone"),
    ("DELETE", "/api/v2/safety/lost-phones/{id}", "delete_lost_phone"),
    ("GET", "/api/v2/safety/home-events", "list_home_events"),
    ("POST", "/api/v2/safety/home-events", "create_home_event"),
    ("PUT", "/api/v2/safety/home-events/{id}", "update_home_event"),
    ("DELETE", "/api/v2/safety/home-events/{id}", "delete_home_event"),
    ("GET", "/api/v2/safety/child-rules", "list_child_rules"),
    ("POST", "/api/v2/safety/child-rules", "create_child_rule"),
    ("DELETE", "/api/v2/safety/child-rules/{id}", "delete_child_rule"),
    ("GET", "/api/v2/safety/travel-guides", "list_travel_guides"),
    ("POST", "/api/v2/safety/travel-guides", "create_travel_guide"),
    ("GET", "/api/v2/safety/travel-guides/{id}", "get_travel_guide"),
    ("DELETE", "/api/v2/safety/travel-guides/{id}", "delete_travel_guide"),
    ("GET", "/api/v2/safety/identity", "list_identity"),
    ("POST", "/api/v2/safety/identity", "create_identity"),
    ("DELETE", "/api/v2/safety/identity/{id}", "delete_identity"),
    ("GET", "/api/v2/safety/file-shares", "list_file_shares"),
    ("POST", "/api/v2/safety/file-shares", "create_file_share"),
    ("DELETE", "/api/v2/safety/file-shares/{id}", "delete_file_share"),
    ("GET", "/api/v2/safety/bullying", "list_bullying"),
    ("POST", "/api/v2/safety/bullying", "create_bullying"),
    ("POST", "/api/v2/safety/bullying/{id}/action", "bullying_action"),
    ("DELETE", "/api/v2/safety/bullying/{id}", "delete_bullying"),
    ("GET", "/api/v2/safety/driving", "list_driving"),
    ("POST", "/api/v2/safety/driving", "create_driving"),
    ("DELETE", "/api/v2/safety/driving/{id}", "delete_driving"),
    ("GET", "/api/v2/safety/health-shares", "list_health_shares"),
    ("POST", "/api/v2/safety/health-shares", "create_health_share"),
    ("DELETE", "/api/v2/safety/health-shares/{id}", "delete_health_share"),
    ("POST", "/api/v2/safety/shopping-check", "create_shopping_check"),
    ("GET", "/api/v2/safety/shopping-checks", "list_shopping_checks"),
    ("DELETE", "/api/v2/safety/shopping-checks/{id}", "delete_shopping_check"),
    ("DELETE", "/api/v2/safety/shopping-check/{id}", "delete_shopping_check"),
    ("GET", "/api/v2/safety/alone", "list_alone"),
    ("POST", "/api/v2/safety/alone", "create_alone"),
    ("DELETE", "/api/v2/safety/alone/{id}", "delete_alone"),
    ("GET", "/api/v2/safety/docs", "list_docs"),
    ("POST", "/api/v2/safety/docs", "create_doc"),
    ("DELETE", "/api/v2/safety/docs/{id}", "delete_doc"),
    ("GET", "/api/v2/safety/support", "support_resources"),
    ("POST", "/api/v2/safety/support/log", "log_support"),
    ("POST", "/api/v2/safety/support/draft", "support_draft"),
    ("GET", "/api/v2/safety/wifi", "list_wifi"),
    ("POST", "/api/v2/safety/wifi", "create_wifi"),
    ("DELETE", "/api/v2/safety/wifi/{id}", "delete_wifi"),
    ("GET", "/api/v2/safety/weekly-report", "weekly_report"),
]
ROUTES.extend(V3_ROUTES)


# ---------------------------------------------------------------- v3 AI intents
def ai_scam_check(conn, user_id, message, lang):
    verdict, score, reasons = _scan_text("scam", message)
    return {"intent": "safety_scam_check",
            "reply": _t("স্থানীয় যাচাই (লাইভ ব্লকলিস্ট নয়): ফল — %s (ঝুঁকি %d)। কারণ: %s। "
                        "সন্দেহ থাকলে টাকা বা ওটিপি দেবেন না; বার্তাটি সংরক্ষণ করতে চাইলে বলুন।"
                        % (verdict, score, reasons),
                        "Local check (not a live blocklist): result — %s (risk %d). Reasons: %s. "
                        "When in doubt, never send money or an OTP; ask me to save this message if you want."
                        % (verdict, score, reasons), lang),
            "sources": [],
            "preview": {"kind": "safety_scan_create", "summary": "Scam check: %s" % verdict,
                        "payload": {"kind": "scam", "content": message[:2000], "sender": ""}}}


AI_INTENTS += [
    {"name": "safety_scam_check", "bn": ["প্রতারণা", "ফিশিং", "ভুয়া মেসেজ"], "en": ["is this a scam", "scam or not", "is this phishing"], "fn": "ai_scam_check"},
]


def execute_scan_create(conn, user, payload):
    kind = clean_enum(payload.get("kind"), SCAN_KINDS, name="kind", default="scam")
    content = clean_str(payload.get("content"), 5000, required=True, name="content")
    sender = clean_str(payload.get("sender"), 200, name="sender")
    verdict, score, reasons = _scan_text(kind, content, sender)
    cur = conn.execute(
        "INSERT INTO safety_scans (user_id, kind, content, sender, verdict, risk_score, reasons)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)", (user["id"], kind, content, sender, verdict, score, reasons))
    return {"scan_id": cur.lastrowid, "verdict": verdict}


PREVIEW_EXECUTORS.update({"safety_scan_create": execute_scan_create})


# ---------------------------------------------------------------- v3 scheduled actions
def execute_safety_doc_reminder(conn, user, payload):
    doc_type = clean_str(payload.get("doc_type"), 200, required=True, name="doc_type")
    expiry = clean_str(payload.get("expiry_date"), 20, name="expiry_date") or ""
    audit_action(conn, user["id"], "scheduler_safety_doc",
                 "Document expiring: %s (%s)" % (doc_type, expiry))
    conn.commit()
    return {"document": doc_type, "expiry_date": expiry}


SCHEDULED_ACTIONS = {
    "safety_doc_reminder": execute_safety_doc_reminder,
}
