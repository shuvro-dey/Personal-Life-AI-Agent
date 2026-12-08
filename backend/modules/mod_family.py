"""Family, relationships & social life — contacts with birthdays and
anniversaries (linked to v1 reminders), gift ideas, family calendar,
greeting-card drafts (never sent automatically), and lists shared with
groups the user owns.
Category 13, features 301, 302, 303, 304, 307, 308, 313, 314, 316, 319,
321, 325.

Family members are contacts inside the user's own account — NOT separate
accounts. Phone numbers are only what the user enters. Greeting cards are
drafts for preview; nothing is ever sent from here.
"""
import re
from datetime import date, datetime, timedelta

import db
from modules._common import (
    ok, err, clean_str, clean_int, clean_float, clean_date, clean_enum, clean_hhmm,
    page_params, own_row, audit_action, row_dicts, schedule_job,
    extractive_summary_common, extract_action_items, extract_due_date,
)

META = {
    "slug": "family",
    "title_bn": "পরিবার ও সম্পর্ক",
    "title_en": "Family & Relationships",
    "group_bn": "পরিবার",
    "group_en": "Family",
    "icon": "👨‍👩‍👧",
    "features": [301, 302, 303, 304, 307, 308, 313, 314, 316, 319, 321, 325],
}

TABLES = [
    """CREATE TABLE IF NOT EXISTS family_contacts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL,
        relation TEXT NOT NULL DEFAULT '',
        phone TEXT NOT NULL DEFAULT '',
        birthday TEXT,
        anniversary TEXT,
        notes TEXT NOT NULL DEFAULT '',
        emergency INTEGER NOT NULL DEFAULT 0,
        last_contact TEXT,
        birthday_reminder_id INTEGER REFERENCES reminders(id) ON DELETE SET NULL,
        anniversary_reminder_id INTEGER REFERENCES reminders(id) ON DELETE SET NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS family_gifts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        contact_id INTEGER REFERENCES family_contacts(id) ON DELETE SET NULL,
        occasion TEXT NOT NULL,
        idea TEXT NOT NULL,
        budget REAL,
        status TEXT NOT NULL DEFAULT 'idea',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS family_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL,
        event_date TEXT NOT NULL,
        event_time TEXT,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS family_cards (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        contact_id INTEGER REFERENCES family_contacts(id) ON DELETE SET NULL,
        kind TEXT NOT NULL,
        message TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS family_lists (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS family_list_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        list_id INTEGER NOT NULL REFERENCES family_lists(id) ON DELETE CASCADE,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        text TEXT NOT NULL,
        done INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS family_list_shares (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        list_id INTEGER NOT NULL REFERENCES family_lists(id) ON DELETE CASCADE,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        group_id INTEGER NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE(list_id, group_id)
    )""",
]

RELATIONS = ("mother", "father", "spouse", "partner", "son", "daughter",
             "brother", "sister", "grandparent", "grandchild", "uncle",
             "aunt", "cousin", "friend", "teacher", "neighbour", "other")
CARD_KINDS = ("birthday", "anniversary", "eid", "love", "thankyou", "apology")
GIFT_STATUSES = ("idea", "bought", "given")
PHONE_RE = re.compile(r"^[\d+\-() ]{7,20}$")

CARD_TEMPLATES = {
    "birthday": (
        "শুভ জন্মদিন, {name}! 🎂 আপনার জীবন আনন্দ, সুস্থতা ও ভালোবাসায় ভরে উঠুক।",
        "Happy birthday, {name}! 🎂 May your life be full of joy, health and love."),
    "anniversary": (
        "শুভ বিবাহবার্ষিকী, {name}! 💐 আপনাদের ভালোবাসা এভাবেই অটুট থাকুক।",
        "Happy anniversary, {name}! 💐 May your love stay strong forever."),
    "eid": (
        "ঈদ মোবারক, {name}! 🌙 আপনার ও পরিবারের সবার জন্য শান্তি ও আনন্দ কামনা করছি।",
        "Eid Mubarak, {name}! 🌙 Wishing you and your family peace and joy."),
    "love": (
        "{name}, তুমি আমার জীবনের সবচেয়ে সুন্দর অংশ। তোমাকে ভালোবাসি। ❤️",
        "{name}, you are the most beautiful part of my life. I love you. ❤️"),
    "thankyou": (
        "{name}, আপনার সাহায্য ও ভালোবাসার জন্য অনেক ধন্যবাদ। 🙏",
        "{name}, thank you so much for your help and love. 🙏"),
    "apology": (
        "{name}, আমি দুঃখিত। আমার ভুলের জন্য ক্ষমা চাইছি — কথা বলে ঠিক করে নিই।",
        "{name}, I am sorry. Please forgive my mistake — let's talk and make it right."),
}

GIFT_IDEAS = {
    "birthday": ["একটি সুন্দর বই", "ফুলের তোড়া ও কেক", "হাতে লেখা কার্ডসহ উপহার বাক্স",
                 "পছন্দের খাবারের ট্রিট", "ছবির অ্যালবাম"],
    "anniversary": ["ফুল ও মোমবাতির ডিনার", "একসাথে তোলা ছবির ফ্রেম", "ছোট ভ্রমণের পরিকল্পনা",
                    "হাতে লেখা চিঠি", "পছন্দের মিষ্টি"],
    "eid": ["নতুন পোশাক", "মিষ্টির বাক্স", "ঈদি (নগদ উপহার)", "আতরের বোতল", "ফলের ঝুড়ি"],
    "graduation": ["একটি ভালো বই", "ল্যাপটপ ব্যাগ", "ঘড়ি", "সার্টিফিকেট ফ্রেম", "অভিনন্দন কার্ড"],
    "general": ["ফুলের তোড়া", "মিষ্টির বাক্স", "একটি ভালো বই", "হাতে লেখা কার্ড", "পছন্দের খাবার"],
}
OCCASION_KEYS = {
    "birthday": ("birthday", "জন্মদিন"),
    "anniversary": ("anniversary", "বিবাহবার্ষিকী"),
    "eid": ("eid", "ঈদ"),
    "graduation": ("graduation", "গ্র্যাজুয়েশন", "পরীক্ষা"),
}


def detect_occasion(text):
    low = (text or "").lower()
    for key, words in OCCASION_KEYS.items():
        if any(w in low for w in words):
            return key
    return "general"


def _t(bn, en, lang):
    return bn if lang == "bn" else en


def _next_occurrence(mm_dd):
    """Next YYYY-MM-DD occurrence of a MM-DD date (birthday/anniversary).
    A Feb 29 birthday falls back to Feb 28 in non-leap years (302:
    the old code returned None, so a leap-day birthday never got a
    reminder); other impossible dates still return None."""
    today = date.today()
    try:
        month, day = int(mm_dd[5:7]), int(mm_dd[8:10])
    except (ValueError, IndexError):
        return None
    def _occ(year):
        if month == 2 and day == 29:
            try:
                return date(year, 2, 29)
            except ValueError:
                return date(year, 2, 28)
        try:
            return date(year, month, day)
        except ValueError:
            return None
    this_year = _occ(today.year)
    if this_year is None:
        return None
    if this_year < today:
        return _occ(today.year + 1)
    return this_year


def _sync_reminder(conn, user_id, old_reminder_id, title, mm_dd):
    """Create/replace the v1 reminder for a birthday/anniversary.
    Returns the reminder id (or None when no date)."""
    if old_reminder_id:
        conn.execute("DELETE FROM reminders WHERE id=? AND user_id=?",
                     (old_reminder_id, user_id))
    if not mm_dd:
        return None
    nxt = _next_occurrence(mm_dd)
    if not nxt:
        return None
    cur = conn.execute(
        "INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
        (user_id, title, nxt.strftime("%Y-%m-%d 09:00")))
    return cur.lastrowid


def _contact_or_404(conn, user_id, cid):
    try:
        cid = int(cid)
    except (TypeError, ValueError):
        raise ValueError("invalid id")
    return own_row(conn, "family_contacts", cid, user_id)


def _list_or_404(conn, user_id, lid):
    try:
        lid = int(lid)
    except (TypeError, ValueError):
        raise ValueError("invalid id")
    return own_row(conn, "family_lists", lid, user_id)


ROUTES = [
    ("GET", "/api/v2/family/contacts", "list_contacts"),
    ("POST", "/api/v2/family/contacts", "create_contact"),
    ("GET", "/api/v2/family/contacts/{id}", "get_contact"),
    ("PUT", "/api/v2/family/contacts/{id}", "update_contact"),
    ("DELETE", "/api/v2/family/contacts/{id}", "delete_contact"),
    ("GET", "/api/v2/family/upcoming", "upcoming"),
    # (308/325) These endpoints deliberately do not exist: the family
    # model keeps a flat relation list, and there is no drawn-tree view
    # or emergency-plan record. Explicit routes return an honest 404
    # instead of the generic bare-route fallback's 400 "invalid id"
    # (which the 281 probe pins for /api/v2/content/whatsapp).
    ("GET", "/api/v2/family/tree", "no_tree"),
    ("GET", "/api/v2/family/emergency-plan", "no_emergency_plan"),
    ("GET", "/api/v2/family/gifts", "list_gifts"),
    ("POST", "/api/v2/family/gifts", "create_gift"),
    ("PUT", "/api/v2/family/gifts/{id}", "update_gift"),
    ("DELETE", "/api/v2/family/gifts/{id}", "delete_gift"),
    ("GET", "/api/v2/family/events", "list_events"),
    ("POST", "/api/v2/family/events", "create_event"),
    ("PUT", "/api/v2/family/events/{id}", "update_event"),
    ("DELETE", "/api/v2/family/events/{id}", "delete_event"),
    ("GET", "/api/v2/family/cards", "list_cards"),
    ("POST", "/api/v2/family/cards", "create_card"),
    ("DELETE", "/api/v2/family/cards/{id}", "delete_card"),
    ("GET", "/api/v2/family/lists", "list_lists"),
    ("POST", "/api/v2/family/lists", "create_list"),
    ("GET", "/api/v2/family/lists/{id}", "get_list"),
    ("DELETE", "/api/v2/family/lists/{id}", "delete_list"),
    ("POST", "/api/v2/family/lists/{id}/items", "add_list_item"),
    ("PUT", "/api/v2/family/lists/{id}/items/{item_id}", "update_list_item"),
    ("DELETE", "/api/v2/family/lists/{id}/items/{item_id}", "delete_list_item"),
    ("POST", "/api/v2/family/lists/{id}/share", "share_list"),
    ("DELETE", "/api/v2/family/lists/{id}/share/{group_id}", "unshare_list"),
]


# ---------------------------------------------------------------- contacts
def list_contacts(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM family_contacts WHERE user_id=? "
            "ORDER BY name ASC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def _read_contact_fields(body):
    name = clean_str(body.get("name"), 100, required=True, name="name")
    relation = clean_enum(body.get("relation"), RELATIONS, name="relation",
                          default="other")
    phone = clean_str(body.get("phone"), 20, name="phone")
    if phone and not PHONE_RE.match(phone):
        raise ValueError("phone looks invalid")
    birthday = clean_date(body.get("birthday"), name="birthday")
    anniversary = clean_date(body.get("anniversary"), name="anniversary")
    notes = clean_str(body.get("notes"), 1000, name="notes")
    emergency = 1 if body.get("emergency") in (True, 1, "1", "true") else 0
    last_contact = clean_date(body.get("last_contact"), name="last_contact")
    return name, relation, phone, birthday, anniversary, notes, emergency, last_contact


def create_contact(h, user, body, query, params):
    f = _read_contact_fields(body)
    name, relation, phone, birthday, anniversary, notes, emergency, last_contact = f
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO family_contacts (user_id, name, relation, phone, birthday,"
            " anniversary, notes, emergency, last_contact) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], name, relation, phone, birthday, anniversary, notes,
             emergency, last_contact))
        cid = cur.lastrowid
        brid = _sync_reminder(conn, user["id"], None,
                              _t("🎂 %s-এর জন্মদিন" % name,
                                 "🎂 %s's birthday" % name, user.get("lang") or "en"),
                              birthday)
        arid = _sync_reminder(conn, user["id"], None,
                              _t("💐 %s-এর বিবাহবার্ষিকী" % name,
                                 "💐 %s's anniversary" % name, user.get("lang") or "en"),
                              anniversary)
        conn.execute(
            "UPDATE family_contacts SET birthday_reminder_id=?, anniversary_reminder_id=? WHERE id=?",
            (brid, arid, cid))
        audit_action(conn, user["id"], "family_contact_add", "name=%s" % name)
        conn.commit()
        row = conn.execute("SELECT * FROM family_contacts WHERE id=?", (cid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def get_contact(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"item": _contact_or_404(conn, user["id"], params.get("id"))})
    finally:
        conn.close()


def update_contact(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _contact_or_404(conn, user["id"], params.get("id"))
        f = _read_contact_fields(body)
        name, relation, phone, birthday, anniversary, notes, emergency, last_contact = f
        brid = _sync_reminder(conn, user["id"], row.get("birthday_reminder_id"),
                              _t("🎂 %s-এর জন্মদিন" % name,
                                 "🎂 %s's birthday" % name, user.get("lang") or "en"),
                              birthday)
        arid = _sync_reminder(conn, user["id"], row.get("anniversary_reminder_id"),
                              _t("💐 %s-এর বিবাহবার্ষিকী" % name,
                                 "💐 %s's anniversary" % name, user.get("lang") or "en"),
                              anniversary)
        conn.execute(
            "UPDATE family_contacts SET name=?, relation=?, phone=?, birthday=?,"
            " anniversary=?, notes=?, emergency=?, last_contact=?,"
            " birthday_reminder_id=?, anniversary_reminder_id=? WHERE id=?",
            (name, relation, phone, birthday, anniversary, notes, emergency,
             last_contact, brid, arid, row["id"]))
        conn.commit()
        row = conn.execute("SELECT * FROM family_contacts WHERE id=?",
                           (row["id"],)).fetchone()
        return ok({"item": dict(row)})
    finally:
        conn.close()


def delete_contact(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _contact_or_404(conn, user["id"], params.get("id"))
        for rid in (row.get("birthday_reminder_id"), row.get("anniversary_reminder_id")):
            if rid:
                conn.execute("DELETE FROM reminders WHERE id=? AND user_id=?",
                             (rid, user["id"]))
        conn.execute("DELETE FROM family_contacts WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def no_tree(h, user, body, query, params):
    # (308) There is no drawn-tree view — contacts are a flat list.
    raise LookupError("no drawn family tree")


def no_emergency_plan(h, user, body, query, params):
    # (325) There is no emergency-plan record.
    raise LookupError("no emergency plan")


def upcoming(h, user, body, query, params):
    """Birthdays/anniversaries in the next N days (default 30)."""
    days = clean_int(query.get("days", ["30"])[0], "days", minimum=1, maximum=365,
                     default=30)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM family_contacts WHERE user_id=? "
            "AND (birthday IS NOT NULL OR anniversary IS NOT NULL)",
            (user["id"],)).fetchall()
        today = date.today()
        out = []
        for r in rows:
            d = dict(r)
            for field, kind in (("birthday", "birthday"), ("anniversary", "anniversary")):
                val = d.get(field)
                if not val:
                    continue
                nxt = _next_occurrence(val)
                if not nxt:
                    continue
                delta = (nxt - today).days
                if 0 <= delta <= days:
                    out.append({"contact_id": d["id"], "name": d["name"],
                                "relation": d["relation"], "kind": kind,
                                "date": val, "next_date": nxt.isoformat(),
                                "days_left": delta})
        out.sort(key=lambda x: x["days_left"])
        return ok({"items": out, "days": days})
    finally:
        conn.close()


# ---------------------------------------------------------------- gifts
def list_gifts(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT g.*, c.name AS contact_name FROM family_gifts g "
            "LEFT JOIN family_contacts c ON c.id=g.contact_id "
            "WHERE g.user_id=? ORDER BY g.id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def _read_gift_fields(conn, user_id, body):
    contact_id = body.get("contact_id")
    if contact_id is not None:
        _contact_or_404(conn, user_id, contact_id)
        contact_id = int(contact_id)
    occasion = clean_str(body.get("occasion"), 100, required=True, name="occasion")
    idea = clean_str(body.get("idea"), 500, required=True, name="idea")
    budget = body.get("budget")
    if budget is not None and budget != "":
        budget = clean_float(budget, "budget", minimum=0, maximum=100000000)
    else:
        budget = None
    status = clean_enum(body.get("status"), GIFT_STATUSES, name="status", default="idea")
    return contact_id, occasion, idea, budget, status


def create_gift(h, user, body, query, params):
    conn = db.get_conn()
    try:
        contact_id, occasion, idea, budget, status = _read_gift_fields(conn, user["id"], body)
        cur = conn.execute(
            "INSERT INTO family_gifts (user_id, contact_id, occasion, idea, budget, status)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], contact_id, occasion, idea, budget, status))
        conn.commit()
        row = conn.execute("SELECT * FROM family_gifts WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def update_gift(h, user, body, query, params):
    conn = db.get_conn()
    try:
        try:
            gid = int(params.get("id"))
        except (TypeError, ValueError):
            raise ValueError("invalid id")
        row = own_row(conn, "family_gifts", gid, user["id"])
        contact_id, occasion, idea, budget, status = _read_gift_fields(conn, user["id"], body)
        conn.execute(
            "UPDATE family_gifts SET contact_id=?, occasion=?, idea=?, budget=?, status=? WHERE id=?",
            (contact_id, occasion, idea, budget, status, row["id"]))
        conn.commit()
        row = conn.execute("SELECT * FROM family_gifts WHERE id=?", (row["id"],)).fetchone()
        return ok({"item": dict(row)})
    finally:
        conn.close()


def delete_gift(h, user, body, query, params):
    conn = db.get_conn()
    try:
        try:
            gid = int(params.get("id"))
        except (TypeError, ValueError):
            raise ValueError("invalid id")
        row = own_row(conn, "family_gifts", gid, user["id"])
        conn.execute("DELETE FROM family_gifts WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- events
def list_events(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM family_events WHERE user_id=? "
            "ORDER BY event_date ASC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def _read_event_fields(body):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    event_date = clean_date(body.get("event_date"), name="event_date", required=True)
    event_time = clean_hhmm(body.get("event_time"), name="event_time", required=False)
    notes = clean_str(body.get("notes"), 1000, name="notes")
    return title, event_date, event_time, notes


def create_event(h, user, body, query, params):
    title, event_date, event_time, notes = _read_event_fields(body)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO family_events (user_id, title, event_date, event_time, notes)"
            " VALUES (?, ?, ?, ?, ?)",
            (user["id"], title, event_date, event_time, notes))
        conn.commit()
        row = conn.execute("SELECT * FROM family_events WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def update_event(h, user, body, query, params):
    conn = db.get_conn()
    try:
        try:
            eid = int(params.get("id"))
        except (TypeError, ValueError):
            raise ValueError("invalid id")
        row = own_row(conn, "family_events", eid, user["id"])
        title, event_date, event_time, notes = _read_event_fields(body)
        conn.execute(
            "UPDATE family_events SET title=?, event_date=?, event_time=?, notes=? WHERE id=?",
            (title, event_date, event_time, notes, row["id"]))
        conn.commit()
        row = conn.execute("SELECT * FROM family_events WHERE id=?", (row["id"],)).fetchone()
        return ok({"item": dict(row)})
    finally:
        conn.close()


def delete_event(h, user, body, query, params):
    conn = db.get_conn()
    try:
        try:
            eid = int(params.get("id"))
        except (TypeError, ValueError):
            raise ValueError("invalid id")
        row = own_row(conn, "family_events", eid, user["id"])
        conn.execute("DELETE FROM family_events WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- cards
def list_cards(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT c.*, fc.name AS contact_name FROM family_cards c "
            "LEFT JOIN family_contacts fc ON fc.id=c.contact_id "
            "WHERE c.user_id=? ORDER BY c.id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows),
                   "note_bn": "কার্ডগুলো শুধু খসড়া — এখান থেকে কাউকে কিছু পাঠানো হয় না।",
                   "note_en": "Cards are drafts only — nothing is sent to anyone from here."})
    finally:
        conn.close()


def create_card(h, user, body, query, params):
    kind = clean_enum(body.get("kind"), CARD_KINDS, name="kind", default="birthday")
    contact_id = body.get("contact_id")
    name = None
    conn = db.get_conn()
    try:
        if contact_id is not None:
            contact = _contact_or_404(conn, user["id"], contact_id)
            contact_id = int(contact_id)
            name = contact["name"]
        message = clean_str(body.get("message"), 1000, name="message")
        if not message:
            bn, en = CARD_TEMPLATES[kind]
            lang = user.get("lang") or "en"
            who = name or (_t("প্রিয়জন", "dear one", lang))
            message = (bn if lang == "bn" else en).format(name=who)
        cur = conn.execute(
            "INSERT INTO family_cards (user_id, contact_id, kind, message) VALUES (?, ?, ?, ?)",
            (user["id"], contact_id, kind, message))
        conn.commit()
        row = conn.execute("SELECT * FROM family_cards WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def delete_card(h, user, body, query, params):
    conn = db.get_conn()
    try:
        try:
            cid = int(params.get("id"))
        except (TypeError, ValueError):
            raise ValueError("invalid id")
        row = own_row(conn, "family_cards", cid, user["id"])
        conn.execute("DELETE FROM family_cards WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- shared lists
def list_lists(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT l.*, (SELECT COUNT(*) FROM family_list_items WHERE list_id=l.id) AS item_count,"
            " (SELECT COUNT(*) FROM family_list_shares WHERE list_id=l.id) AS share_count"
            " FROM family_lists l WHERE l.user_id=? ORDER BY l.id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_list(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    conn = db.get_conn()
    try:
        cur = conn.execute("INSERT INTO family_lists (user_id, title) VALUES (?, ?)",
                           (user["id"], title))
        conn.commit()
        row = conn.execute("SELECT * FROM family_lists WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def get_list(h, user, body, query, params):
    conn = db.get_conn()
    try:
        lst = _list_or_404(conn, user["id"], params.get("id"))
        items = conn.execute(
            "SELECT * FROM family_list_items WHERE list_id=? ORDER BY id ASC",
            (lst["id"],)).fetchall()
        shares = conn.execute(
            "SELECT s.*, g.name AS group_name FROM family_list_shares s "
            "JOIN groups g ON g.id=s.group_id WHERE s.list_id=?",
            (lst["id"],)).fetchall()
        lst["items"] = row_dicts(items)
        lst["shares"] = row_dicts(shares)
        return ok({"item": lst})
    finally:
        conn.close()


def delete_list(h, user, body, query, params):
    conn = db.get_conn()
    try:
        lst = _list_or_404(conn, user["id"], params.get("id"))
        conn.execute("DELETE FROM family_lists WHERE id=?", (lst["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def add_list_item(h, user, body, query, params):
    conn = db.get_conn()
    try:
        lst = _list_or_404(conn, user["id"], params.get("id"))
        text = clean_str(body.get("text"), 500, required=True, name="text")
        cur = conn.execute(
            "INSERT INTO family_list_items (list_id, user_id, text) VALUES (?, ?, ?)",
            (lst["id"], user["id"], text))
        conn.commit()
        row = conn.execute("SELECT * FROM family_list_items WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def update_list_item(h, user, body, query, params):
    conn = db.get_conn()
    try:
        lst = _list_or_404(conn, user["id"], params.get("id"))
        try:
            iid = int(params.get("item_id"))
        except (TypeError, ValueError):
            raise ValueError("invalid id")
        row = conn.execute("SELECT * FROM family_list_items WHERE id=?",
                           (iid,)).fetchone()
        if row is None:
            raise LookupError("not found")
        d = dict(row)
        if d["list_id"] != lst["id"] or d["user_id"] != user["id"]:
            raise PermissionError("not yours")
        text = clean_str(body.get("text"), 500, name="text")
        done = body.get("done")
        if text:
            conn.execute("UPDATE family_list_items SET text=? WHERE id=?", (text, iid))
        if done is not None:
            conn.execute("UPDATE family_list_items SET done=? WHERE id=?",
                         (1 if done in (True, 1, "1", "true") else 0, iid))
        conn.commit()
        row = conn.execute("SELECT * FROM family_list_items WHERE id=?", (iid,)).fetchone()
        return ok({"item": dict(row)})
    finally:
        conn.close()


def delete_list_item(h, user, body, query, params):
    conn = db.get_conn()
    try:
        lst = _list_or_404(conn, user["id"], params.get("id"))
        try:
            iid = int(params.get("item_id"))
        except (TypeError, ValueError):
            raise ValueError("invalid id")
        row = conn.execute("SELECT * FROM family_list_items WHERE id=?",
                           (iid,)).fetchone()
        if row is None:
            raise LookupError("not found")
        d = dict(row)
        if d["list_id"] != lst["id"] or d["user_id"] != user["id"]:
            raise PermissionError("not yours")
        conn.execute("DELETE FROM family_list_items WHERE id=?", (iid,))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def share_list(h, user, body, query, params):
    conn = db.get_conn()
    try:
        lst = _list_or_404(conn, user["id"], params.get("id"))
        group_id = clean_int(body.get("group_id"), "group_id")
        grp = conn.execute("SELECT * FROM groups WHERE id=?", (group_id,)).fetchone()
        if grp is None:
            raise LookupError("group not found")
        if dict(grp)["owner_id"] != user["id"]:
            raise PermissionError("only a group you own can be shared with")
        conn.execute(
            "INSERT OR IGNORE INTO family_list_shares (list_id, user_id, group_id)"
            " VALUES (?, ?, ?)", (lst["id"], user["id"], group_id))
        conn.commit()
        return ok({"shared": True, "group_id": group_id})
    finally:
        conn.close()


def unshare_list(h, user, body, query, params):
    conn = db.get_conn()
    try:
        lst = _list_or_404(conn, user["id"], params.get("id"))
        try:
            gid = int(params.get("group_id"))
        except (TypeError, ValueError):
            raise ValueError("invalid id")
        conn.execute(
            "DELETE FROM family_list_shares WHERE list_id=? AND group_id=? AND user_id=?",
            (lst["id"], gid, user["id"]))
        conn.commit()
        return ok({"unshared": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- AI intents
AI_INTENTS = [
    {"name": "birthday_lookup", "bn": ["জন্মদিন"], "en": ["birthday of", "birthday"],
     "fn": "ai_birthday_lookup"},
    {"name": "gift_idea", "bn": ["উপহার"], "en": ["gift idea", "gift"],
     "fn": "ai_gift_idea"},
    {"name": "card_draft", "bn": ["শুভেচ্ছা কার্ড", "শুভেচ্ছা"], "en": ["greeting card", "birthday wish", "wish happy birthday", "anniversary wish"],
     "fn": "ai_card_draft"},
]


def _find_contact(conn, user_id, message):
    rows = conn.execute(
        "SELECT * FROM family_contacts WHERE user_id=?", (user_id,)).fetchall()
    low = message.lower()
    for r in rows:
        name = (r["name"] or "").strip()
        if name and name.lower() in low:
            return dict(r)
    return None


def ai_birthday_lookup(conn, user_id, message, lang):
    # A gift/card question that merely mentions a birthday belongs to the
    # more specific intent — let it run instead. Same for a custom
    # order ("custom cake Happy Birthday Ayaan" is an order, 195).
    low = message.lower()
    if any(w in low for w in ("gift", "উপহার", "card", "কার্ড", "birthday wish", "শুভেচ্ছা",
                              "greeting", "custom cake", "custom order", "কাস্টম")):
        return None
    contact = _find_contact(conn, user_id, message)
    if contact:
        nxt = _next_occurrence(contact["birthday"]) if contact.get("birthday") else None
        if nxt:
            days = (nxt - date.today()).days
            reply = _t("%s-এর জন্মদিন %s। পরের জন্মদিন %s (%d দিন বাকি)।"
                       % (contact["name"], contact["birthday"], nxt.isoformat(), days),
                       "%s's birthday is %s. Next birthday %s (%d days left)."
                       % (contact["name"], contact["birthday"], nxt.isoformat(), days), lang)
        else:
            reply = _t("%s-এর জন্মদিন সংরক্ষিত নেই।" % contact["name"],
                       "No birthday saved for %s." % contact["name"], lang)
        return {"intent": "birthday_lookup", "reply": reply, "sources": [], "preview": None}
    # No name matched: list upcoming birthdays in 30 days.
    rows = conn.execute(
        "SELECT * FROM family_contacts WHERE user_id=? AND birthday IS NOT NULL",
        (user_id,)).fetchall()
    today = date.today()
    soon = []
    for r in rows:
        nxt = _next_occurrence(r["birthday"])
        if nxt and 0 <= (nxt - today).days <= 30:
            soon.append("%s — %s (%d দিন)" % (r["name"], nxt.isoformat(), (nxt - today).days)
                        if lang == "bn" else
                        "%s — %s (%d days)" % (r["name"], nxt.isoformat(), (nxt - today).days))
    if soon:
        reply = _t("আগামী ৩০ দিনে জন্মদিন:\n• " + "\n• ".join(soon),
                   "Birthdays in the next 30 days:\n• " + "\n• ".join(soon), lang)
    else:
        reply = _t("আগামী ৩০ দিনে কারো জন্মদিন নেই। নামসহ লিখুন — যেমন “রহিমের জন্মদিন কবে?”",
                   "No birthdays in the next 30 days. Ask with a name — e.g. “When is Rahim's birthday?”",
                   lang)
    return {"intent": "birthday_lookup", "reply": reply, "sources": [], "preview": None}


def ai_gift_idea(conn, user_id, message, lang):
    occasion = detect_occasion(message)
    contact = _find_contact(conn, user_id, message)
    # Never re-offer a gift this contact already got for this occasion
    # (321-bug-repeat-*): filter the contact's recorded gifts out of
    # the suggestion list, and offer the first remaining idea for save.
    given = set()
    if contact:
        given = {r["idea"] for r in conn.execute(
            "SELECT idea FROM family_gifts WHERE user_id=? AND contact_id=?"
            " AND occasion=?", (user_id, contact["id"], occasion)).fetchall()}
    ideas = [i for i in GIFT_IDEAS[occasion] if i not in given]
    if not ideas:
        ideas = list(GIFT_IDEAS[occasion])
    who = contact["name"] if contact else None
    idea_lines = "\n• ".join(ideas)
    if contact:
        summary = _t("উপহারের ধারণা সংরক্ষণ: %s-এর জন্য (%s) — %s"
                     % (who, occasion, ideas[0]),
                     "Save gift idea: for %s (%s) — %s" % (who, occasion, ideas[0]), lang)
        return {"intent": "gift_idea",
                "reply": _t("%s-এর জন্য %s উপলক্ষে কিছু ধারণা:\n• %s\nপ্রথম ধারণাটি সংরক্ষণ করব? অনুমোদন দিলে তবেই সংরক্ষণ হবে।"
                            % (who, occasion, idea_lines),
                            "Some %s gift ideas for %s:\n• %s\nShall I save the first idea? It is only saved after you approve."
                            % (occasion, who, idea_lines), lang),
                "sources": [],
                "preview": {"kind": "family_gift_create", "summary": summary,
                            "payload": {"contact_id": contact["id"], "occasion": occasion,
                                        "idea": ideas[0], "budget": None, "status": "idea"}}}
    return {"intent": "gift_idea",
            "reply": _t("%s উপলক্ষে কিছু উপহারের ধারণা:\n• %s\nকার জন্য জানালে নামসহ সংরক্ষণ করে দেব।"
                        % (occasion, idea_lines),
                        "Some %s gift ideas:\n• %s\nTell me for whom and I can save one with their name."
                        % (occasion, idea_lines), lang),
            "sources": [], "preview": None}


def ai_card_draft(conn, user_id, message, lang):
    kind = "birthday"
    if any(w in message.lower() for w in ("anniversary", "বিবাহবার্ষিকী")):
        kind = "anniversary"
    elif any(w in message.lower() for w in ("eid", "ঈদ")):
        kind = "eid"
    elif any(w in message.lower() for w in ("love", "ভালোবাস")):
        kind = "love"
    elif any(w in message.lower() for w in ("thank", "ধন্যবাদ")):
        kind = "thankyou"
    elif any(w in message.lower() for w in ("sorry", "দুঃখিত", "ক্ষমা")):
        kind = "apology"
    contact = _find_contact(conn, user_id, message)
    bn, en = CARD_TEMPLATES[kind]
    who = contact["name"] if contact else _t("প্রিয়জন", "dear one", lang)
    text = (bn if lang == "bn" else en).format(name=who)
    summary = _t("শুভেচ্ছা কার্ডের খসড়া (%s): “%s”" % (kind, text[:100]),
                 "Greeting card draft (%s): “%s”" % (kind, text[:100]), lang)
    return {"intent": "card_draft",
            "reply": _t("এই কার্ডের খসড়াটি দেখুন:\n“%s”\nঅনুমোদন দিলে খসড়া হিসেবে সংরক্ষণ হবে — কাউকে পাঠানো হবে না।"
                        % text,
                        "Here is the card draft:\n“%s”\nApproving saves it as a draft only — nothing is sent to anyone."
                        % text, lang),
            "sources": [],
            "preview": {"kind": "family_card_create", "summary": summary,
                        "payload": {"contact_id": contact["id"] if contact else None,
                                    "kind": kind, "message": text}}}


def execute_gift_create(conn, user, payload):
    contact_id = payload.get("contact_id")
    if contact_id is not None:
        _contact_or_404(conn, user["id"], contact_id)
        contact_id = int(contact_id)
    occasion = clean_str(payload.get("occasion"), 100, required=True, name="occasion")
    idea = clean_str(payload.get("idea"), 500, required=True, name="idea")
    budget = payload.get("budget")
    if budget is not None and budget != "":
        budget = clean_float(budget, "budget", minimum=0, maximum=100000000)
    else:
        budget = None
    status = clean_enum(payload.get("status"), GIFT_STATUSES, name="status", default="idea")
    cur = conn.execute(
        "INSERT INTO family_gifts (user_id, contact_id, occasion, idea, budget, status)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (user["id"], contact_id, occasion, idea, budget, status))
    row = conn.execute("SELECT * FROM family_gifts WHERE id=?",
                       (cur.lastrowid,)).fetchone()
    return {"gift": dict(row)}


def execute_card_create(conn, user, payload):
    kind = clean_enum(payload.get("kind"), CARD_KINDS, name="kind", default="birthday")
    contact_id = payload.get("contact_id")
    if contact_id is not None:
        _contact_or_404(conn, user["id"], contact_id)
        contact_id = int(contact_id)
    message = clean_str(payload.get("message"), 1000, required=True, name="message")
    cur = conn.execute(
        "INSERT INTO family_cards (user_id, contact_id, kind, message) VALUES (?, ?, ?, ?)",
        (user["id"], contact_id, kind, message))
    row = conn.execute("SELECT * FROM family_cards WHERE id=?",
                       (cur.lastrowid,)).fetchone()
    return {"card": dict(row)}


PREVIEW_EXECUTORS = {
    "family_gift_create": execute_gift_create,
    "family_card_create": execute_card_create,
}
"""v3 additions — Category 13 (features 305, 306, 309, 310, 311, 312, 315,
317, 318, 320, 322, 323, 324).

Honest limits: no message is ever sent from here — every draft is a
preview the user copies/sends themselves. WhatsApp groups are never read:
the school/WhatsApp notes in the spec are honoured by only ever using
groups the user named (in-app groups they own). No data is invented:
venues, prices and dates are only what the user enters.
"""
import json as _json

from modules._common import schedule_job

META["features"] = sorted(set(META.get("features", [])) | set([
    305, 306, 309, 310, 311, 312, 315, 317, 318, 320, 322, 323, 324]))

V3_TABLES = [
    """CREATE TABLE IF NOT EXISTS family_conflicts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        kind TEXT NOT NULL DEFAULT 'conflict', person TEXT NOT NULL,
        situation TEXT NOT NULL, draft TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'open',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS family_weddings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL, wed_date TEXT NOT NULL, venue TEXT NOT NULL DEFAULT '',
        budget REAL, notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS family_wedding_guests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        wedding_id INTEGER NOT NULL REFERENCES family_weddings(id) ON DELETE CASCADE,
        name TEXT NOT NULL, rsvp TEXT NOT NULL DEFAULT 'invited', seats INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS family_wedding_tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        wedding_id INTEGER NOT NULL REFERENCES family_weddings(id) ON DELETE CASCADE,
        task TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0, due_date TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS family_network (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL, met_at TEXT NOT NULL DEFAULT '', context TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '', followup_date TEXT, status TEXT NOT NULL DEFAULT 'new',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS family_decisions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL, options TEXT NOT NULL DEFAULT '[]',
        budget REAL, pros TEXT NOT NULL DEFAULT '', cons TEXT NOT NULL DEFAULT '',
        decision TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'open',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS family_school (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        child_name TEXT NOT NULL, teacher TEXT NOT NULL DEFAULT '',
        message TEXT NOT NULL, summary TEXT NOT NULL DEFAULT '',
        draft_reply TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'new',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS family_school_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        child_name TEXT NOT NULL, title TEXT NOT NULL, event_date TEXT NOT NULL,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS family_neighbours (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'neighbour',
        note TEXT NOT NULL DEFAULT '', special_date TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS family_trips (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL, destination TEXT NOT NULL DEFAULT '',
        start_date TEXT, end_date TEXT, budget REAL,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS family_trip_members (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        trip_id INTEGER NOT NULL REFERENCES family_trips(id) ON DELETE CASCADE,
        name TEXT NOT NULL, paid REAL NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS family_social_guides (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        event_title TEXT NOT NULL, event_date TEXT, attendees TEXT NOT NULL DEFAULT '',
        topics TEXT NOT NULL DEFAULT '', tricky_answers TEXT NOT NULL DEFAULT '',
        intro_script TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'draft',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS family_child_friends (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        child_name TEXT NOT NULL, friend_name TEXT NOT NULL, birthday TEXT,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS family_albums (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL, description TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS family_album_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        album_id INTEGER NOT NULL REFERENCES family_albums(id) ON DELETE CASCADE,
        image_url TEXT NOT NULL, caption TEXT NOT NULL DEFAULT '',
        people TEXT NOT NULL DEFAULT '', taken_date TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS family_talents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        child_name TEXT NOT NULL, talent TEXT NOT NULL, interest_note TEXT NOT NULL DEFAULT '',
        plan TEXT NOT NULL DEFAULT '', progress TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS family_moves (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        move_date TEXT, old_area TEXT NOT NULL DEFAULT '', new_area TEXT NOT NULL,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]
TABLES.extend(V3_TABLES)


def _f3id(params, key="id"):
    try:
        return int(params.get(key))
    except (TypeError, ValueError):
        raise ValueError("invalid id")


def _f3own(conn, table, rid, user_id):
    return own_row(conn, table, rid, user_id)


def _f3list(conn, user_id, table, query, order="id DESC"):
    limit, offset = page_params(query)
    rows = conn.execute(
        "SELECT * FROM %s WHERE user_id=? ORDER BY %s LIMIT ? OFFSET ?" % (table, order),
        (user_id, limit, offset)).fetchall()
    return row_dicts(rows)


def _f3del(h, user, table, rid):
    conn = db.get_conn()
    try:
        row = _f3own(conn, table, _f3id({"id": rid}), user["id"])
        conn.execute("DELETE FROM %s WHERE id=?" % table, (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- 305 + 322 conflicts / neutral advice
def _calm_draft(person, situation, lang):
    if lang == "bn":
        return ("প্রিয় %s, আমি তোমার সঙ্গে একটা বিষয় নিয়ে শান্তভাবে কথা বলতে চাই। "
                "পরিস্থিতি: %s। আমি কাউকে দোষ দিচ্ছি না — একসঙ্গে সমাধান খুঁজতে চাই। "
                "তোমার মতামত শুনতে চাই।" % (person, situation))
    return ("Dear %s, I would like to talk calmly about something. "
            "The situation: %s. I am not blaming anyone — I want us to find a solution together. "
            "I would like to hear your view." % (person, situation))


def list_conflicts(h, user, body, query, params):
    conn = db.get_conn()
    try:
        kind = (query.get("kind") or [""])[0]
        rows = _f3list(conn, user["id"], "family_conflicts", query)
        if kind in ("conflict", "advice"):
            rows = [r for r in rows if r["kind"] == kind]
        return ok({"items": rows})
    finally:
        conn.close()


def create_conflict(h, user, body, query, params):
    person = clean_str(body.get("person"), 100, required=True, name="person")
    situation = clean_str(body.get("situation"), 2000, required=True, name="situation")
    kind = clean_enum(body.get("kind"), ("conflict", "advice"), name="kind", default="conflict")
    lang = user.get("lang") or "en"
    draft = _calm_draft(person, situation, lang)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO family_conflicts (user_id, kind, person, situation, draft) VALUES (?, ?, ?, ?, ?)",
            (user["id"], kind, person, situation, draft))
        conn.commit()
        row = conn.execute("SELECT * FROM family_conflicts WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row),
                   "note_bn": "বার্তার খসড়া মাত্র — অনুমোদন ছাড়া কাউকে পাঠানো হয় না।",
                   "note_en": "Message draft only — sent to nobody without your approval."}, 201)
    finally:
        conn.close()


def advice_for_issue(h, user, body, query, params):
    """Neutral advice: both sides, root cause, calm steps — stored as a
    kind='advice' row so the user can review it later."""
    situation = clean_str(body.get("situation"), 2000, required=True, name="situation")
    lang = user.get("lang") or "en"
    if lang == "bn":
        steps = ("১) দুই পক্ষের কথা আলাদা করে শুনুন — কে কী চায় লিখুন।\n"
                 "২) মূল কারণ খুঁজুন: টাকা, সময়, সম্মান, নাকি ভুল বোঝাবুঝি?\n"
                 "৩) দোষ না দিয়ে “আমার মনে হয়…” ভাষায় কথা বলুন।\n"
                 "৪) দুই পক্ষের জন্য ন্যায্য একটি ছোট সমাধান ঠিক করুন।\n"
                 "৫) শিশুদের সামনে ঝগড়া এড়ান; প্রয়োজনে বড়দের সাহায্য নিন।")
    else:
        steps = ("1) Hear each side separately — write down what each person wants.\n"
                 "2) Find the root cause: money, time, respect, or a misunderstanding?\n"
                 "3) Use “I feel…” language instead of blame.\n"
                 "4) Agree one small fair solution for both sides.\n"
                 "5) Avoid arguing in front of children; ask an elder for help if needed.")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO family_conflicts (user_id, kind, person, situation, draft) VALUES (?, 'advice', '', ?, ?)",
            (user["id"], situation, steps))
        conn.commit()
        row = conn.execute("SELECT * FROM family_conflicts WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row), "advice": steps,
                   "note_bn": "নিরপেক্ষ পরামর্শ — কোনো পক্ষের পক্ষে নয়, আইনি পরামর্শও নয়।",
                   "note_en": "Neutral advice — not taking sides, and not legal advice."}, 201)
    finally:
        conn.close()


def update_conflict(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _f3own(conn, "family_conflicts", _f3id(params), user["id"])
        status = clean_enum(body.get("status"), ("open", "resolved", "waiting"), name="status")
        conn.execute("UPDATE family_conflicts SET status=? WHERE id=?", (status, row["id"]))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM family_conflicts WHERE id=?", (row["id"],)).fetchone())})
    finally:
        conn.close()


def delete_conflict(h, user, body, query, params):
    return _f3del(h, user, "family_conflicts", params.get("id"))


# ---------------------------------------------------------------- 306 wedding
WEDDING_TASKS = ["ভেন্যু ঠিক করা", "অতিথির তালিকা", "খাবারের মেনু", "আমন্ত্রণপত্র",
                 "সাজসজ্জা", "ছবি/ভিডিও", "বাজেট চূড়ান্ত করা", "ধন্যবাদ বার্তা"]


def list_weddings(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _f3list(conn, user["id"], "family_weddings", query, order="wed_date ASC")})
    finally:
        conn.close()


def create_wedding(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    wed_date = clean_date(body.get("wed_date"), name="wed_date", required=True)
    venue = clean_str(body.get("venue"), 200, name="venue")
    budget = body.get("budget")
    budget = clean_float(budget, "budget", minimum=0, maximum=1000000000) if budget not in (None, "") else None
    notes = clean_str(body.get("notes"), 1000, name="notes")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO family_weddings (user_id, title, wed_date, venue, budget, notes) VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], title, wed_date, venue, budget, notes))
        wid = cur.lastrowid
        for t in WEDDING_TASKS:
            conn.execute("INSERT INTO family_wedding_tasks (wedding_id, task) VALUES (?, ?)", (wid, t))
        conn.commit()
        row = conn.execute("SELECT * FROM family_weddings WHERE id=?", (wid,)).fetchone()
        return ok({"item": dict(row), "tasks_created": len(WEDDING_TASKS)}, 201)
    finally:
        conn.close()


def wedding_summary(h, user, body, query, params):
    conn = db.get_conn()
    try:
        w = _f3own(conn, "family_weddings", _f3id(params), user["id"])
        guests = conn.execute("SELECT rsvp, COUNT(*) c FROM family_wedding_guests WHERE wedding_id=? GROUP BY rsvp",
                              (w["id"],)).fetchall()
        tasks = conn.execute("SELECT COUNT(*) c FROM family_wedding_tasks WHERE wedding_id=?",
                             (w["id"],)).fetchone()["c"]
        done = conn.execute("SELECT COUNT(*) c FROM family_wedding_tasks WHERE wedding_id=? AND done=1",
                            (w["id"],)).fetchone()["c"]
        seats = conn.execute("SELECT COALESCE(SUM(seats),0) s FROM family_wedding_guests WHERE wedding_id=? AND rsvp='yes'",
                             (w["id"],)).fetchone()["s"]
        return ok({"item": w, "guests_by_rsvp": {r["rsvp"]: r["c"] for r in guests},
                   "tasks_done": done, "tasks_total": tasks, "seats_for_yes": seats})
    finally:
        conn.close()


def delete_wedding(h, user, body, query, params):
    return _f3del(h, user, "family_weddings", params.get("id"))


def add_wedding_guest(h, user, body, query, params):
    conn = db.get_conn()
    try:
        w = _f3own(conn, "family_weddings", _f3id(params), user["id"])
        name = clean_str(body.get("name"), 100, required=True, name="name")
        rsvp = clean_enum(body.get("rsvp"), ("invited", "yes", "no", "maybe"), name="rsvp", default="invited")
        seats = clean_int(body.get("seats"), "seats", minimum=1, maximum=50, default=1)
        cur = conn.execute("INSERT INTO family_wedding_guests (wedding_id, name, rsvp, seats) VALUES (?, ?, ?, ?)",
                           (w["id"], name, rsvp, seats))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM family_wedding_guests WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def update_wedding_guest(h, user, body, query, params):
    conn = db.get_conn()
    try:
        w = _f3own(conn, "family_weddings", _f3id(params), user["id"])
        gid = _f3id(params, "guest_id")
        grow = conn.execute("SELECT * FROM family_wedding_guests WHERE id=?", (gid,)).fetchone()
        if grow is None or grow["wedding_id"] != w["id"]:
            raise LookupError("guest not found")
        rsvp = clean_enum(body.get("rsvp"), ("invited", "yes", "no", "maybe"), name="rsvp")
        conn.execute("UPDATE family_wedding_guests SET rsvp=? WHERE id=?", (rsvp, gid))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM family_wedding_guests WHERE id=?", (gid,)).fetchone())})
    finally:
        conn.close()


def list_wedding_tasks(h, user, body, query, params):
    conn = db.get_conn()
    try:
        w = _f3own(conn, "family_weddings", _f3id(params), user["id"])
        rows = conn.execute("SELECT * FROM family_wedding_tasks WHERE wedding_id=? ORDER BY id", (w["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def toggle_wedding_task(h, user, body, query, params):
    conn = db.get_conn()
    try:
        w = _f3own(conn, "family_weddings", _f3id(params), user["id"])
        tid = _f3id(params, "task_id")
        trow = conn.execute("SELECT * FROM family_wedding_tasks WHERE id=?", (tid,)).fetchone()
        if trow is None or trow["wedding_id"] != w["id"]:
            raise LookupError("task not found")
        conn.execute("UPDATE family_wedding_tasks SET done=1-done WHERE id=?", (tid,))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM family_wedding_tasks WHERE id=?", (tid,)).fetchone())})
    finally:
        conn.close()


# ---------------------------------------------------------------- 309 networking
def list_network(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _f3list(conn, user["id"], "family_network", query)})
    finally:
        conn.close()


def create_network(h, user, body, query, params):
    name = clean_str(body.get("name"), 100, required=True, name="name")
    met_at = clean_str(body.get("met_at"), 200, name="met_at")
    context = clean_str(body.get("context"), 500, name="context")
    notes = clean_str(body.get("notes"), 1000, name="notes")
    followup = clean_date(body.get("followup_date"), name="followup_date")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO family_network (user_id, name, met_at, context, notes, followup_date) VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], name, met_at, context, notes, followup))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM family_network WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def network_followup(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _f3own(conn, "family_network", _f3id(params), user["id"])
        lang = user.get("lang") or "en"
        draft = ("হাই %s, %s-এ দেখা হওয়ার পর থেকে আপনার কথা মনে আছে। আবার কথা বলতে পারলে ভালো লাগবে।"
                 if lang == "bn" else
                 "Hi %s, I have been thinking of you since we met at %s. It would be great to catch up again.") % (
                     row["name"], row["met_at"] or ("অনুষ্ঠান" if lang == "bn" else "the event"))
        return ok({"draft": draft,
                   "note_bn": "খসড়া মাত্র — অনুমোদন ছাড়া পাঠানো হয় না।",
                   "note_en": "Draft only — sent to nobody without approval."})
    finally:
        conn.close()


def delete_network(h, user, body, query, params):
    return _f3del(h, user, "family_network", params.get("id"))


# ---------------------------------------------------------------- 310 decisions
def list_decisions(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = _f3list(conn, user["id"], "family_decisions", query)
        for r in rows:
            try:
                r["options"] = _json.loads(r["options"] or "[]")
            except ValueError:
                r["options"] = []
        return ok({"items": rows})
    finally:
        conn.close()


def create_decision(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    options = body.get("options") or []
    if not isinstance(options, list) or not options:
        raise ValueError("options must be a non-empty list")
    options = [clean_str(o, 300, name="option") for o in options[:10] if str(o).strip()]
    if not options:
        raise ValueError("options must be a non-empty list")
    budget = body.get("budget")
    budget = clean_float(budget, "budget", minimum=0, maximum=1000000000) if budget not in (None, "") else None
    pros = clean_str(body.get("pros"), 2000, name="pros")
    cons = clean_str(body.get("cons"), 2000, name="cons")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO family_decisions (user_id, title, options, budget, pros, cons) VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], title, _json.dumps(options, ensure_ascii=False), budget, pros, cons))
        conn.commit()
        row = dict(conn.execute("SELECT * FROM family_decisions WHERE id=?", (cur.lastrowid,)).fetchone())
        row["options"] = options
        return ok({"item": row}, 201)
    finally:
        conn.close()


def decide(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _f3own(conn, "family_decisions", _f3id(params), user["id"])
        choice = clean_str(body.get("decision"), 300, required=True, name="decision")
        try:
            opts = _json.loads(row["options"] or "[]")
        except ValueError:
            opts = []
        if opts and choice not in opts:
            raise ValueError("decision must be one of the listed options")
        conn.execute("UPDATE family_decisions SET decision=?, status='decided' WHERE id=?",
                     (choice, row["id"]))
        conn.commit()
        row = dict(conn.execute("SELECT * FROM family_decisions WHERE id=?", (row["id"],)).fetchone())
        row["options"] = opts
        return ok({"item": row})
    finally:
        conn.close()


def delete_decision(h, user, body, query, params):
    return _f3del(h, user, "family_decisions", params.get("id"))


# ---------------------------------------------------------------- 311 school
def list_school(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _f3list(conn, user["id"], "family_school", query),
                   "note_bn": "স্কুলের হোয়াটসঅ্যাপ গ্রুপ থেকে বার্তা নেওয়া হয় না — শুধু আপনি যা লিখে দেন তা-ই এখানে থাকে।",
                   "note_en": "Nothing is taken from a school WhatsApp group — only what you type here is stored."})
    finally:
        conn.close()


SCHOOL_REPLY_TEMPLATES = {
    "thanks": ("শ্রদ্ধেয় {teacher}, আপনার বার্তার জন্য ধন্যবাদ। {child}-এর বিষয়ে জানতে পেরে ভালো লাগলো। কোনো সাহায্য লাগলে জানাবেন।",
               "Dear {teacher}, thank you for your message. Good to hear about {child}. Please let me know if I can help."),
    "leave_request": ("শ্রদ্ধেয় {teacher}, {child} আগামীকাল অসুস্থতার কারণে স্কুলে আসতে পারবে না। দয়া করে ছুটি মঞ্জুর করবেন। ধন্যবাদ।",
                      "Dear {teacher}, {child} will not be able to come to school tomorrow due to illness. Kindly grant leave. Thank you."),
    "absence": ("শ্রদ্ধেয় {teacher}, {child} আজ পারিবারিক কারণে অনুপস্থিত থাকবে। ধন্যবাদ।",
                "Dear {teacher}, {child} will be absent today for a family reason. Thank you."),
    "meeting_request": ("শ্রদ্ধেয় {teacher}, {child}-এর পড়াশোনা নিয়ে আপনার সঙ্গে একটু কথা বলতে চাই। সুবিধামতো সময় জানালে কৃতজ্ঞ থাকব।",
                        "Dear {teacher}, I would like to talk with you about {child}'s studies. Please let me know a convenient time."),
    "fees_query": ("শ্রদ্ধেয় {teacher}, {child}-এর ফি সংক্রান্ত বিষয়ে একটু জানতে চাই — কত টাকা বাকি আছে ও শেষ তারিখ কবে, জানালে উপকৃত হব।",
                   "Dear {teacher}, I would like to ask about {child}'s fees — how much is due and what is the last date? Thank you."),
}


def create_school(h, user, body, query, params):
    """311 — paste a school message: extractive summary (your own words),
    action items, and a detected meeting/due date. A polite draft reply
    is prepared from a template you pick — nothing is ever sent from here."""
    child = clean_str(body.get("child_name"), 100, required=True, name="child_name")
    teacher = clean_str(body.get("teacher"), 100, name="teacher")
    message = clean_str(body.get("message"), 2000, required=True, name="message")
    lang = user.get("lang") or "en"
    kind = clean_enum(body.get("reply_kind"), tuple(SCHOOL_REPLY_TEMPLATES), "reply_kind",
                      default="thanks") if body.get("reply_kind") is not None else "thanks"
    summary = extractive_summary_common(message, 2)
    summary = " ".join(summary.get("sentences", [])) if isinstance(summary, dict) else str(summary)
    if not summary:
        words = message.split()
        summary = " ".join(words[:25]) + ("…" if len(words) > 25 else "")
    actions = extract_action_items(message)
    meeting = extract_due_date(message)
    bn, en = SCHOOL_REPLY_TEMPLATES[kind]
    draft = (bn if lang == "bn" else en).format(
        teacher=teacher or ("শিক্ষক" if lang == "bn" else "Teacher"), child=child)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO family_school (user_id, child_name, teacher, message, summary, draft_reply) VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], child, teacher, message, summary, draft))
        conn.commit()
        item = dict(conn.execute("SELECT * FROM family_school WHERE id=?", (cur.lastrowid,)).fetchone())
        return ok({"item": item, "action_items": actions,
                   "meeting_date": meeting,
                   "note_bn": "বার্তাটি আপনি নিজে লিখে দিয়েছেন — স্কুলের গ্রুপ থেকে কিছু নেওয়া হয় না। উত্তর আপনি নিজে পাঠাবেন।",
                   "note_en": "You pasted this message yourself — nothing is taken from a school group. You send the reply yourself."}, 201)
    finally:
        conn.close()


def reply_school(h, user, body, query, params):
    """311 — approve a reply draft for a school message (marks it replied;
    you send the text yourself — the app never messages the teacher)."""
    kind = clean_enum(body.get("reply_kind"), tuple(SCHOOL_REPLY_TEMPLATES), "reply_kind",
                      default=None) if body.get("reply_kind") is not None else None
    conn = db.get_conn()
    try:
        row = own_row(conn, "family_school", clean_int(params.get("id"), "id", minimum=1), user["id"])
        draft = row["draft_reply"]
        if kind:
            lang = user.get("lang") or "en"
            bn, en = SCHOOL_REPLY_TEMPLATES[kind]
            draft = (bn if lang == "bn" else en).format(
                teacher=row["teacher"] or ("শিক্ষক" if lang == "bn" else "Teacher"),
                child=row["child_name"])
        conn.execute("UPDATE family_school SET draft_reply=?, status='replied' WHERE id=?",
                     (draft, row["id"]))
        conn.commit()
        item = dict(conn.execute("SELECT * FROM family_school WHERE id=?", (row["id"],)).fetchone())
        return ok({"item": item,
                   "note_bn": "উত্তরটি অনুমোদিত — আপনি নিজে শিক্ষককে পাঠাবেন। অ্যাপ কাউকে বার্তা পাঠায় না।",
                   "note_en": "Reply approved — send it to the teacher yourself. The app never messages anyone."})
    finally:
        conn.close()


def delete_school(h, user, body, query, params):
    return _f3del(h, user, "family_school", params.get("id"))


def list_school_events(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _f3list(conn, user["id"], "family_school_events", query, order="event_date ASC")})
    finally:
        conn.close()


def create_school_event(h, user, body, query, params):
    child = clean_str(body.get("child_name"), 100, required=True, name="child_name")
    title = clean_str(body.get("title"), 200, required=True, name="title")
    event_date = clean_date(body.get("event_date"), name="event_date", required=True)
    notes = clean_str(body.get("notes"), 1000, name="notes")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO family_school_events (user_id, child_name, title, event_date, notes) VALUES (?, ?, ?, ?, ?)",
            (user["id"], child, title, event_date, notes))
        rid = schedule_job(conn, user["id"], "family_event_reminder",
                           {"title": "%s: %s" % (child, title), "event_date": event_date},
                           event_date + " 09:00:00", "once")
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM family_school_events WHERE id=?", (cur.lastrowid,)).fetchone()),
                   "reminder_job_id": rid,
                   "note_bn": "অনুষ্ঠানের সকালে শুধু একটি অনুস্মারক (নোটিফিকেশন/অডিট) তৈরি হবে — কাউকে বার্তা পাঠানো হবে না।",
                   "note_en": "Only a reminder entry is created on the morning — nobody is messaged."}, 201)
    finally:
        conn.close()


def delete_school_event(h, user, body, query, params):
    return _f3del(h, user, "family_school_events", params.get("id"))


# ---------------------------------------------------------------- 312 + 323 neighbours / new home
def list_neighbours(h, user, body, query, params):
    conn = db.get_conn()
    try:
        kind = (query.get("kind") or [""])[0]
        rows = _f3list(conn, user["id"], "family_neighbours", query)
        if kind in ("neighbour", "new"):
            rows = [r for r in rows if r["kind"] == kind]
        return ok({"items": rows})
    finally:
        conn.close()


def create_neighbour(h, user, body, query, params):
    name = clean_str(body.get("name"), 100, required=True, name="name")
    kind = clean_enum(body.get("kind"), ("neighbour", "new"), name="kind", default="neighbour")
    note = clean_str(body.get("note"), 1000, name="note")
    special = clean_date(body.get("special_date"), name="special_date")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO family_neighbours (user_id, name, kind, note, special_date) VALUES (?, ?, ?, ?, ?)",
            (user["id"], name, kind, note, special))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM family_neighbours WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def neighbour_draft(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _f3own(conn, "family_neighbours", _f3id(params), user["id"])
        lang = user.get("lang") or "en"
        draft = ("আসসালামু আলাইকুম, %s! আমি আপনার নতুন প্রতিবেশী। পরিচিত হতে পেরে ভালো লাগলো — প্রয়োজনে জানাবেন।"
                 if lang == "bn" else
                 "Hello %s! I am your new neighbour. Lovely to meet you — please let me know if you need anything.") % row["name"]
        return ok({"draft": draft})
    finally:
        conn.close()


def delete_neighbour(h, user, body, query, params):
    return _f3del(h, user, "family_neighbours", params.get("id"))


def list_moves(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _f3list(conn, user["id"], "family_moves", query, order="move_date ASC")})
    finally:
        conn.close()


def create_move(h, user, body, query, params):
    new_area = clean_str(body.get("new_area"), 200, required=True, name="new_area")
    old_area = clean_str(body.get("old_area"), 200, name="old_area")
    move_date = clean_date(body.get("move_date"), name="move_date")
    notes = clean_str(body.get("notes"), 1000, name="notes")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO family_moves (user_id, move_date, old_area, new_area, notes) VALUES (?, ?, ?, ?, ?)",
            (user["id"], move_date, old_area, new_area, notes))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM family_moves WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def move_guide(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _f3own(conn, "family_moves", _f3id(params), user["id"])
        lang = user.get("lang") or "en"
        checklist = (["নতুন এলাকার কাছের বাজার ও দোকান খুঁজুন", "কাছের স্কুল ও হাসপাতালের নাম-ঠিকানা লিখুন",
                      "প্রতিবেশীদের সঙ্গে পরিচিত হোন", "বাসা গোছানোর তালিকা বানান",
                      "জরুরি নম্বর (৯৯৯) ও কাছের থানার তথ্য রাখুন", "যাতায়াতের পথ একবার ঘুরে দেখুন"]
                     if lang == "bn" else
                     ["Find the nearest market and shops", "Note the nearest school and hospital",
                      "Introduce yourself to neighbours", "Make an unpacking checklist",
                      "Keep emergency number (999) and the nearest police station info",
                      "Walk the commute route once"])
        return ok({"item": row, "checklist": checklist,
                   "note_bn": "দোকান/স্কুল/হাসপাতালের নাম এখানে বানানো হয়নি — আপনি নিজে যাচাই করে লিখুন।",
                   "note_en": "Shop/school/hospital names are not invented here — verify and enter them yourself."})
    finally:
        conn.close()


def delete_move(h, user, body, query, params):
    return _f3del(h, user, "family_moves", params.get("id"))


# ---------------------------------------------------------------- 315 friends trip
def list_trips(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _f3list(conn, user["id"], "family_trips", query, order="start_date ASC")})
    finally:
        conn.close()


def create_trip(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    dest = clean_str(body.get("destination"), 200, name="destination")
    start = clean_date(body.get("start_date"), name="start_date")
    end = clean_date(body.get("end_date"), name="end_date")
    budget = body.get("budget")
    budget = clean_float(budget, "budget", minimum=0, maximum=1000000000) if budget not in (None, "") else None
    notes = clean_str(body.get("notes"), 1000, name="notes")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO family_trips (user_id, title, destination, start_date, end_date, budget, notes)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)", (user["id"], title, dest, start, end, budget, notes))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM family_trips WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def trip_split(h, user, body, query, params):
    conn = db.get_conn()
    try:
        trip = _f3own(conn, "family_trips", _f3id(params), user["id"])
        members = conn.execute("SELECT * FROM family_trip_members WHERE trip_id=? ORDER BY id",
                               (trip["id"],)).fetchall()
        members = row_dicts(members)
        budget = trip.get("budget") or 0
        n = len(members)
        share = round(budget / n, 2) if n and budget else 0
        for m in members:
            m["share"] = share
            m["balance"] = round(share - (m.get("paid") or 0), 2)
        return ok({"item": trip, "members": members, "per_person_share": share,
                   "note_bn": "বাজেট আপনার লেখা — খরচ ভাগ সমানভাবে হিসাব করা হয়েছে।",
                   "note_en": "Budget is yours — the split is equal shares."})
    finally:
        conn.close()


def add_trip_member(h, user, body, query, params):
    conn = db.get_conn()
    try:
        trip = _f3own(conn, "family_trips", _f3id(params), user["id"])
        name = clean_str(body.get("name"), 100, required=True, name="name")
        paid = clean_float(body.get("paid"), "paid", minimum=0, maximum=1000000000, default=0)
        cur = conn.execute("INSERT INTO family_trip_members (trip_id, name, paid) VALUES (?, ?, ?)",
                           (trip["id"], name, paid))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM family_trip_members WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def delete_trip(h, user, body, query, params):
    return _f3del(h, user, "family_trips", params.get("id"))


# ---------------------------------------------------------------- 317 social guides
def list_social_guides(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _f3list(conn, user["id"], "family_social_guides", query, order="event_date ASC")})
    finally:
        conn.close()


def create_social_guide(h, user, body, query, params):
    title = clean_str(body.get("event_title"), 200, required=True, name="event_title")
    event_date = clean_date(body.get("event_date"), name="event_date")
    attendees = clean_str(body.get("attendees"), 2000, name="attendees")
    topics = clean_str(body.get("topics"), 2000, name="topics")
    tricky = clean_str(body.get("tricky_answers"), 2000, name="tricky_answers")
    lang = user.get("lang") or "en"
    intro = ("আসসালামু আলাইকুম, আমি %s। %s-এ আসতে পেরে ভালো লাগছে।"
             if lang == "bn" else
             "Hello, I am %s. Lovely to be here at %s.") % ((user.get("name") or ""), title)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO family_social_guides (user_id, event_title, event_date, attendees, topics, tricky_answers, intro_script)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user["id"], title, event_date, attendees, topics, tricky, intro))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM family_social_guides WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def delete_social_guide(h, user, body, query, params):
    return _f3del(h, user, "family_social_guides", params.get("id"))


# ---------------------------------------------------------------- 318 child friends
def list_child_friends(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _f3list(conn, user["id"], "family_child_friends", query)})
    finally:
        conn.close()


def create_child_friend(h, user, body, query, params):
    child = clean_str(body.get("child_name"), 100, required=True, name="child_name")
    friend = clean_str(body.get("friend_name"), 100, required=True, name="friend_name")
    birthday = clean_date(body.get("birthday"), name="birthday")
    notes = clean_str(body.get("notes"), 1000, name="notes")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO family_child_friends (user_id, child_name, friend_name, birthday, notes) VALUES (?, ?, ?, ?, ?)",
            (user["id"], child, friend, birthday, notes))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM family_child_friends WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def delete_child_friend(h, user, body, query, params):
    return _f3del(h, user, "family_child_friends", params.get("id"))


# ---------------------------------------------------------------- 320 albums
def list_albums(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = _f3list(conn, user["id"], "family_albums", query)
        for r in rows:
            r["items"] = conn.execute("SELECT COUNT(*) c FROM family_album_items WHERE album_id=?",
                                      (r["id"],)).fetchone()["c"]
        return ok({"items": rows,
                   "note_bn": "ছবি সাজানো হয় আপনার লেখা তারিখ/মানুষ অনুযায়ী — মুখ চেনা (ফেস রিকগনিশন) হয় না।",
                   "note_en": "Photos are organised by the date/people you type — no face recognition."})
    finally:
        conn.close()


def create_album(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    desc = clean_str(body.get("description"), 1000, name="description")
    conn = db.get_conn()
    try:
        cur = conn.execute("INSERT INTO family_albums (user_id, title, description) VALUES (?, ?, ?)",
                           (user["id"], title, desc))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM family_albums WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def get_album(h, user, body, query, params):
    conn = db.get_conn()
    try:
        album = _f3own(conn, "family_albums", _f3id(params), user["id"])
        items = conn.execute("SELECT * FROM family_album_items WHERE album_id=? ORDER BY taken_date DESC, id DESC",
                             (album["id"],)).fetchall()
        album["items"] = row_dicts(items)
        return ok({"item": album})
    finally:
        conn.close()


def add_album_item(h, user, body, query, params):
    conn = db.get_conn()
    try:
        album = _f3own(conn, "family_albums", _f3id(params), user["id"])
        image_url = clean_str(body.get("image_url"), 500, required=True, name="image_url")
        caption = clean_str(body.get("caption"), 500, name="caption")
        people = clean_str(body.get("people"), 500, name="people")
        taken = clean_date(body.get("taken_date"), name="taken_date")
        cur = conn.execute(
            "INSERT INTO family_album_items (album_id, image_url, caption, people, taken_date) VALUES (?, ?, ?, ?, ?)",
            (album["id"], image_url, caption, people, taken))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM family_album_items WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def delete_album(h, user, body, query, params):
    return _f3del(h, user, "family_albums", params.get("id"))


# ---------------------------------------------------------------- 324 talents
def list_talents(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _f3list(conn, user["id"], "family_talents", query)})
    finally:
        conn.close()


def create_talent(h, user, body, query, params):
    child = clean_str(body.get("child_name"), 100, required=True, name="child_name")
    talent = clean_str(body.get("talent"), 200, required=True, name="talent")
    note = clean_str(body.get("interest_note"), 1000, name="interest_note")
    lang = user.get("lang") or "en"
    plan = (_t("প্রতিভা: %s — সপ্তাহে ৩ দিন, প্রতিদিন ২০ মিনিট অনুশীলন। ছোট লক্ষ্য দিয়ে শুরু করুন, "
               "প্রতি সপ্তাহে অগ্রগতি লিখুন, ভালো করলে প্রশংসা করুন।" % talent,
               "Talent: %s — practise 3 days a week, 20 minutes a day. Start with a small goal, "
               "note progress weekly, and praise effort." % talent, lang))
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO family_talents (user_id, child_name, talent, interest_note, plan) VALUES (?, ?, ?, ?, ?)",
            (user["id"], child, talent, note, plan))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM family_talents WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def update_talent(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _f3own(conn, "family_talents", _f3id(params), user["id"])
        progress = clean_str(body.get("progress"), 2000, required=True, name="progress")
        conn.execute("UPDATE family_talents SET progress=? WHERE id=?", (progress, row["id"]))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM family_talents WHERE id=?", (row["id"],)).fetchone())})
    finally:
        conn.close()


def delete_talent(h, user, body, query, params):
    return _f3del(h, user, "family_talents", params.get("id"))


V3_ROUTES = [
    ("GET", "/api/v2/family/conflicts", "list_conflicts"),
    ("POST", "/api/v2/family/conflicts", "create_conflict"),
    ("POST", "/api/v2/family/advice", "advice_for_issue"),
    ("PUT", "/api/v2/family/conflicts/{id}", "update_conflict"),
    ("DELETE", "/api/v2/family/conflicts/{id}", "delete_conflict"),
    ("GET", "/api/v2/family/weddings", "list_weddings"),
    ("POST", "/api/v2/family/weddings", "create_wedding"),
    ("GET", "/api/v2/family/weddings/{id}/summary", "wedding_summary"),
    ("DELETE", "/api/v2/family/weddings/{id}", "delete_wedding"),
    ("POST", "/api/v2/family/weddings/{id}/guests", "add_wedding_guest"),
    ("PUT", "/api/v2/family/weddings/{id}/guests/{guest_id}", "update_wedding_guest"),
    ("GET", "/api/v2/family/weddings/{id}/tasks", "list_wedding_tasks"),
    ("POST", "/api/v2/family/weddings/{id}/tasks/{task_id}/toggle", "toggle_wedding_task"),
    ("GET", "/api/v2/family/network", "list_network"),
    ("POST", "/api/v2/family/network", "create_network"),
    ("POST", "/api/v2/family/network/{id}/followup", "network_followup"),
    ("DELETE", "/api/v2/family/network/{id}", "delete_network"),
    ("GET", "/api/v2/family/decisions", "list_decisions"),
    ("POST", "/api/v2/family/decisions", "create_decision"),
    ("POST", "/api/v2/family/decisions/{id}/decide", "decide"),
    ("DELETE", "/api/v2/family/decisions/{id}", "delete_decision"),
    ("GET", "/api/v2/family/school", "list_school"),
    ("POST", "/api/v2/family/school", "create_school"),
    ("POST", "/api/v2/family/school/{id}/reply", "reply_school"),
    ("DELETE", "/api/v2/family/school/{id}", "delete_school"),
    ("GET", "/api/v2/family/school-events", "list_school_events"),
    ("POST", "/api/v2/family/school-events", "create_school_event"),
    ("DELETE", "/api/v2/family/school-events/{id}", "delete_school_event"),
    ("GET", "/api/v2/family/neighbours", "list_neighbours"),
    ("POST", "/api/v2/family/neighbours", "create_neighbour"),
    ("POST", "/api/v2/family/neighbours/{id}/draft", "neighbour_draft"),
    ("DELETE", "/api/v2/family/neighbours/{id}", "delete_neighbour"),
    ("GET", "/api/v2/family/moves", "list_moves"),
    ("POST", "/api/v2/family/moves", "create_move"),
    ("GET", "/api/v2/family/moves/{id}/guide", "move_guide"),
    ("DELETE", "/api/v2/family/moves/{id}", "delete_move"),
    ("GET", "/api/v2/family/trips", "list_trips"),
    ("POST", "/api/v2/family/trips", "create_trip"),
    ("GET", "/api/v2/family/trips/{id}/split", "trip_split"),
    ("POST", "/api/v2/family/trips/{id}/members", "add_trip_member"),
    ("DELETE", "/api/v2/family/trips/{id}", "delete_trip"),
    ("GET", "/api/v2/family/social-guides", "list_social_guides"),
    ("POST", "/api/v2/family/social-guides", "create_social_guide"),
    ("DELETE", "/api/v2/family/social-guides/{id}", "delete_social_guide"),
    ("GET", "/api/v2/family/child-friends", "list_child_friends"),
    ("POST", "/api/v2/family/child-friends", "create_child_friend"),
    ("DELETE", "/api/v2/family/child-friends/{id}", "delete_child_friend"),
    ("GET", "/api/v2/family/albums", "list_albums"),
    ("POST", "/api/v2/family/albums", "create_album"),
    ("GET", "/api/v2/family/albums/{id}", "get_album"),
    ("POST", "/api/v2/family/albums/{id}/items", "add_album_item"),
    ("DELETE", "/api/v2/family/albums/{id}", "delete_album"),
    ("GET", "/api/v2/family/talents", "list_talents"),
    ("POST", "/api/v2/family/talents", "create_talent"),
    ("PUT", "/api/v2/family/talents/{id}", "update_talent"),
    ("DELETE", "/api/v2/family/talents/{id}", "delete_talent"),
]
ROUTES.extend(V3_ROUTES)


# ---------------------------------------------------------------- v3 AI intents
def ai_conflict_draft(conn, user_id, message, lang):
    low = message.lower()
    if "ঝগড়া" not in low and "fight" not in low and "argument" not in low and "conflict" not in low:
        return None
    person = re.sub(r"(?i)\b(fight with|argument with|conflict with|ঝগড়া|with)\b", "", message).strip(" :,-")
    if len(person) < 2:
        person = _t("প্রিয়জন", "dear one", lang)
    draft = _calm_draft(person, message[:200], lang)
    return {"intent": "family_conflict_draft",
            "reply": _t("শান্ত বার্তার খসড়া:\n“%s”\nঅনুমোদন দিলে খসড়া হিসেবে সংরক্ষণ হবে — কাউকে পাঠানো হবে না।" % draft,
                        "Calm message draft:\n“%s”\nApproving saves it as a draft — sent to nobody." % draft, lang),
            "sources": [],
            "preview": {"kind": "family_conflict_create", "summary": "Conflict message draft",
                        "payload": {"person": person, "situation": message[:500], "kind": "conflict"}}}


def ai_school_draft(conn, user_id, message, lang):
    low = message.lower()
    if "teacher" not in low and "শিক্ষক" not in low:
        return None
    draft = _t("শ্রদ্ধেয় শিক্ষক, আপনার বার্তার জন্য ধন্যবাদ। সন্তানের বিষয়ে জানতে চাই — সুবিধামতো সময়ে কথা বলতে পারি কি?",
               "Dear Teacher, thank you for your message. I would like to discuss my child — could we talk at a convenient time?", lang)
    return {"intent": "family_school_draft",
            "reply": _t("শিক্ষকের জন্য বার্তার খসড়া:\n“%s”\nঅনুমোদন দিলে সংরক্ষণ হবে।" % draft,
                        "Draft for the teacher:\n“%s”\nApproving saves it." % draft, lang),
            "sources": [],
            "preview": {"kind": "family_school_create", "summary": "Teacher message draft",
                        "payload": {"child_name": "", "teacher": "", "message": message[:500]}}}


AI_INTENTS += [
    {"name": "family_conflict_draft", "bn": ["ঝগড়া"], "en": ["fight with", "argument with", "conflict with"], "fn": "ai_conflict_draft"},
    {"name": "family_school_draft", "bn": ["শিক্ষক"], "en": ["teacher"], "fn": "ai_school_draft"},
]


def execute_conflict_create(conn, user, payload):
    person = clean_str(payload.get("person"), 100, required=True, name="person")
    situation = clean_str(payload.get("situation"), 2000, required=True, name="situation")
    kind = clean_enum(payload.get("kind"), ("conflict", "advice"), name="kind", default="conflict")
    lang = user.get("lang") or "en"
    cur = conn.execute(
        "INSERT INTO family_conflicts (user_id, kind, person, situation, draft) VALUES (?, ?, ?, ?, ?)",
        (user["id"], kind, person, situation, _calm_draft(person, situation, lang)))
    return {"conflict_id": cur.lastrowid}


def execute_school_create(conn, user, payload):
    child = clean_str(payload.get("child_name"), 100, name="child_name") or "child"
    teacher = clean_str(payload.get("teacher"), 100, name="teacher")
    message = clean_str(payload.get("message"), 2000, required=True, name="message")
    lang = user.get("lang") or "en"
    words = message.split()
    summary = " ".join(words[:25]) + ("…" if len(words) > 25 else "")
    draft = _t("শ্রদ্ধেয় %s, আপনার বার্তার জন্য ধন্যবাদ। %s-এর বিষয়ে জানতে চাই।"
               % (teacher or "শিক্ষক", child),
               "Dear %s, thank you for your message. I would like to discuss %s."
               % (teacher or "Teacher", child), lang)
    cur = conn.execute(
        "INSERT INTO family_school (user_id, child_name, teacher, message, summary, draft_reply) VALUES (?, ?, ?, ?, ?, ?)",
        (user["id"], child, teacher, message, summary, draft))
    return {"school_id": cur.lastrowid, "draft": draft}


PREVIEW_EXECUTORS.update({
    "family_conflict_create": execute_conflict_create,
    "family_school_create": execute_school_create,
})


# ---------------------------------------------------------------- v3 scheduled actions
def execute_family_event_reminder(conn, user, payload):
    """Creates a v1 reminder + audit entry only. Nobody is messaged."""
    title = clean_str(payload.get("title"), 300, required=True, name="title")
    event_date = clean_str(payload.get("event_date"), 20, name="event_date") or ""
    due = (event_date + " 09:00") if event_date else None
    cur = conn.execute("INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
                       (user["id"], "📅 " + title, due))
    audit_action(conn, user["id"], "scheduler_family_reminder", title)
    conn.commit()
    return {"reminder_id": cur.lastrowid, "title": title}


SCHEDULED_ACTIONS = {
    "family_event_reminder": execute_family_event_reminder,
}
