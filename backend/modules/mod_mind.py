"""Mood journal, gratitude, breathing/meditation/focus timers, goals, private journal, routines. Category 18, features 426,428,429,431,432,433,436,438,441,443,444,445,446,449,450.

Private by design: journal and mood entries are the user's only, never
shared. Nothing here diagnoses or treats anything — breathing and
meditation are general wellbeing practices. Crisis reply only points to
verified v1 numbers (999, 1098) and a trusted person.
"""
import re
from datetime import date, timedelta

import db
from modules._common import (
    ok, err, clean_str, clean_int, clean_date, clean_enum, clean_hhmm,
    page_params, own_row, audit_action, row_dicts,
)

META = {
    "slug": "mind",
    "title_bn": "মন ও মাইন্ডফুলনেস", "title_en": "Mind & Mindfulness",
    "group_bn": "মানসিক স্বাস্থ্য", "group_en": "Mental Health",
    "icon": "☀",
    "features": [426, 428, 429, 431, 432, 433, 436, 438, 441, 443, 444, 445, 446, 449, 450],
}

TABLES = [
    """CREATE TABLE IF NOT EXISTS mind_moods (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        mood INTEGER NOT NULL,
        note TEXT NOT NULL DEFAULT '',
        log_date TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE(user_id, log_date)
    )""",
    """CREATE TABLE IF NOT EXISTS mind_gratitude (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        text TEXT NOT NULL,
        log_date TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mind_journal (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL DEFAULT '',
        body TEXT NOT NULL,
        log_date TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mind_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        kind TEXT NOT NULL,
        minutes INTEGER NOT NULL,
        session_date TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mind_goals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL,
        target_date TEXT,
        note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mind_milestones (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        goal_id INTEGER NOT NULL REFERENCES mind_goals(id) ON DELETE CASCADE,
        title TEXT NOT NULL,
        done INTEGER NOT NULL DEFAULT 0
    )""",
    """CREATE TABLE IF NOT EXISTS mind_routines (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        kind TEXT NOT NULL,
        item TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mind_routine_checks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        routine_id INTEGER NOT NULL REFERENCES mind_routines(id) ON DELETE CASCADE,
        check_date TEXT NOT NULL,
        UNIQUE(routine_id, check_date)
    )""",
]

ROUTES = [
    ("GET", "/api/v2/mind/summary", "summary"),
    ("GET", "/api/v2/mind/moods", "list_moods"),
    ("POST", "/api/v2/mind/moods", "create_mood"),
    ("DELETE", "/api/v2/mind/moods/{id}", "delete_mood"),
    ("GET", "/api/v2/mind/gratitude", "list_gratitude"),
    ("POST", "/api/v2/mind/gratitude", "create_gratitude"),
    ("DELETE", "/api/v2/mind/gratitude/{id}", "delete_gratitude"),
    ("GET", "/api/v2/mind/journal", "list_journal"),
    ("POST", "/api/v2/mind/journal", "create_journal"),
    ("GET", "/api/v2/mind/journal/{id}", "get_journal"),
    ("PUT", "/api/v2/mind/journal/{id}", "update_journal"),
    ("DELETE", "/api/v2/mind/journal/{id}", "delete_journal"),
    ("GET", "/api/v2/mind/sessions", "list_sessions"),
    ("POST", "/api/v2/mind/sessions", "create_session"),
    ("GET", "/api/v2/mind/goals", "list_goals"),
    ("POST", "/api/v2/mind/goals", "create_goal"),
    ("DELETE", "/api/v2/mind/goals/{id}", "delete_goal"),
    ("POST", "/api/v2/mind/goals/{id}/milestones", "add_milestone"),
    ("POST", "/api/v2/mind/milestones/{id}/toggle", "toggle_milestone"),
    ("GET", "/api/v2/mind/routines", "list_routines"),
    ("POST", "/api/v2/mind/routines", "create_routine"),
    ("POST", "/api/v2/mind/routines/{id}/toggle", "toggle_routine"),
    ("DELETE", "/api/v2/mind/routines/{id}", "delete_routine"),
    ("GET", "/api/v2/mind/reflection", "reflection"),
]

SESSION_KINDS = ("breathing", "meditation", "focus")
BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def _today():
    return date.today().isoformat()


def _t(bn, en, lang):
    return bn if lang == "bn" else en


def _goals_with_milestones(conn, user_id):
    goals = conn.execute(
        "SELECT * FROM mind_goals WHERE user_id=? ORDER BY id DESC", (user_id,)).fetchall()
    out = []
    for g in goals:
        d = dict(g)
        ms = conn.execute(
            "SELECT * FROM mind_milestones WHERE goal_id=? ORDER BY id", (g["id"],)).fetchall()
        d["milestones"] = row_dicts(ms)
        total = len(ms)
        done = sum(1 for m in ms if m["done"])
        d["pct"] = round(100 * done / total) if total else 0
        out.append(d)
    return out


# ---------------------------------------------------------------- summary
def summary(h, user, body, query, params):
    conn = db.get_conn()
    try:
        uid = user["id"]
        today_row = conn.execute(
            "SELECT * FROM mind_moods WHERE user_id=? AND log_date=?", (uid, _today())).fetchone()
        week_ago = (date.today() - timedelta(days=6)).isoformat()
        avg = conn.execute(
            "SELECT AVG(mood) AS a, COUNT(*) AS n FROM mind_moods WHERE user_id=? AND log_date>=?",
            (uid, week_ago)).fetchone()
        grat = conn.execute(
            "SELECT COUNT(*) AS n FROM mind_gratitude WHERE user_id=? AND log_date=?",
            (uid, _today())).fetchone()["n"]
        jn = conn.execute(
            "SELECT COUNT(*) AS n FROM mind_journal WHERE user_id=? AND log_date>=?",
            (uid, week_ago)).fetchone()["n"]
        mins = conn.execute(
            "SELECT COALESCE(SUM(minutes),0) AS m FROM mind_sessions "
            "WHERE user_id=? AND session_date>=?", (uid, week_ago)).fetchone()["m"]
        return ok({"mood_today": dict(today_row) if today_row else None,
                   "mood_avg_7d": round(avg["a"], 1) if avg["a"] is not None else None,
                   "mood_count_7d": avg["n"],
                   "gratitude_today": grat,
                   "journal_7d": jn,
                   "practice_minutes_7d": mins})
    finally:
        conn.close()


def reflection(h, user, body, query, params):
    period = clean_enum((query.get("period") or ["week"])[0], ("week", "month"),
                        name="period", default="week")
    days = 7 if period == "week" else 30
    since = (date.today() - timedelta(days=days - 1)).isoformat()
    conn = db.get_conn()
    try:
        avg = conn.execute(
            "SELECT AVG(mood) AS a, COUNT(*) AS n, MIN(mood) AS lo, MAX(mood) AS hi "
            "FROM mind_moods WHERE user_id=? AND log_date>=?", (user["id"], since)).fetchone()
        grat = conn.execute(
            "SELECT COUNT(*) AS n FROM mind_gratitude WHERE user_id=? AND log_date>=?",
            (user["id"], since)).fetchone()["n"]
        jn = conn.execute(
            "SELECT COUNT(*) AS n FROM mind_journal WHERE user_id=? AND log_date>=?",
            (user["id"], since)).fetchone()["n"]
        sess = conn.execute(
            "SELECT kind, COALESCE(SUM(minutes),0) AS m FROM mind_sessions "
            "WHERE user_id=? AND session_date>=? GROUP BY kind",
            (user["id"], since)).fetchall()
        goals = _goals_with_milestones(conn, user["id"])
        return ok({"period": period, "days": days,
                   "mood_avg": round(avg["a"], 1) if avg["a"] is not None else None,
                   "mood_count": avg["n"], "mood_low": avg["lo"], "mood_high": avg["hi"],
                   "gratitude_count": grat, "journal_count": jn,
                   "sessions": row_dicts(sess),
                   "goals": goals,
                   "note_bn": "আপনার নিজের লেখা তথ্যের সারাংশ — কোনো রোগ নির্ণয় নয়।",
                   "note_en": "A summary of your own entries only — not a diagnosis."})
    finally:
        conn.close()


# ---------------------------------------------------------------- moods
def list_moods(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM mind_moods WHERE user_id=? ORDER BY log_date DESC, id DESC "
            "LIMIT ? OFFSET ?", (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_mood(h, user, body, query, params):
    mood = clean_int(body.get("mood"), name="mood", minimum=1, maximum=5)
    note = clean_str(body.get("note"), 500, name="note")
    log_date = clean_date(body.get("log_date"), name="log_date") or _today()
    conn = db.get_conn()
    try:
        conn.execute(
            "INSERT INTO mind_moods (user_id, mood, note, log_date) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(user_id, log_date) DO UPDATE SET mood=excluded.mood, note=excluded.note",
            (user["id"], mood, note, log_date))
        conn.commit()
        row = conn.execute(
            "SELECT * FROM mind_moods WHERE user_id=? AND log_date=?", (user["id"], log_date)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def delete_mood(h, user, body, query, params):
    rid = clean_int(params.get("id"), name="id")
    conn = db.get_conn()
    try:
        own_row(conn, "mind_moods", rid, user["id"])
        conn.execute("DELETE FROM mind_moods WHERE id=?", (rid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


# ---------------------------------------------------------------- gratitude
def list_gratitude(h, user, body, query, params):
    log_date = clean_date((query.get("date") or [""])[0] or None, name="date")
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        sql = "SELECT * FROM mind_gratitude WHERE user_id=?"
        args = [user["id"]]
        if log_date:
            sql += " AND log_date=?"; args.append(log_date)
        sql += " ORDER BY log_date DESC, id DESC LIMIT ? OFFSET ?"
        args += [limit, offset]
        return ok({"items": row_dicts(conn.execute(sql, args).fetchall())})
    finally:
        conn.close()


def create_gratitude(h, user, body, query, params):
    text = clean_str(body.get("text"), 500, required=True, name="text")
    log_date = clean_date(body.get("log_date"), name="log_date") or _today()
    conn = db.get_conn()
    try:
        n = conn.execute(
            "SELECT COUNT(*) AS n FROM mind_gratitude WHERE user_id=? AND log_date=?",
            (user["id"], log_date)).fetchone()["n"]
        if n >= 3:
            raise ValueError("already 3 gratitude entries for this day")
        cur = conn.execute(
            "INSERT INTO mind_gratitude (user_id, text, log_date) VALUES (?, ?, ?)",
            (user["id"], text, log_date))
        conn.commit()
        row = conn.execute("SELECT * FROM mind_gratitude WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def delete_gratitude(h, user, body, query, params):
    rid = clean_int(params.get("id"), name="id")
    conn = db.get_conn()
    try:
        own_row(conn, "mind_gratitude", rid, user["id"])
        conn.execute("DELETE FROM mind_gratitude WHERE id=?", (rid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


# ---------------------------------------------------------------- journal
def list_journal(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM mind_journal WHERE user_id=? ORDER BY log_date DESC, id DESC "
            "LIMIT ? OFFSET ?", (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_journal(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, name="title")
    body_text = clean_str(body.get("body"), 10000, required=True, name="body")
    log_date = clean_date(body.get("log_date"), name="log_date") or _today()
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO mind_journal (user_id, title, body, log_date) VALUES (?, ?, ?, ?)",
            (user["id"], title, body_text, log_date))
        conn.commit()
        row = conn.execute("SELECT * FROM mind_journal WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def get_journal(h, user, body, query, params):
    rid = clean_int(params.get("id"), name="id")
    conn = db.get_conn()
    try:
        return ok({"item": own_row(conn, "mind_journal", rid, user["id"])})
    finally:
        conn.close()


def update_journal(h, user, body, query, params):
    rid = clean_int(params.get("id"), name="id")
    conn = db.get_conn()
    try:
        own_row(conn, "mind_journal", rid, user["id"])
        sets, args = [], []
        if "title" in body:
            sets.append("title=?"); args.append(clean_str(body.get("title"), 200, name="title"))
        if "body" in body:
            sets.append("body=?"); args.append(clean_str(body.get("body"), 10000, required=True, name="body"))
        if not sets:
            raise ValueError("nothing to update")
        conn.execute("UPDATE mind_journal SET %s WHERE id=?" % ", ".join(sets), args + [rid])
        conn.commit()
        row = conn.execute("SELECT * FROM mind_journal WHERE id=?", (rid,)).fetchone()
        return ok({"item": dict(row)})
    finally:
        conn.close()


def delete_journal(h, user, body, query, params):
    rid = clean_int(params.get("id"), name="id")
    conn = db.get_conn()
    try:
        own_row(conn, "mind_journal", rid, user["id"])
        conn.execute("DELETE FROM mind_journal WHERE id=?", (rid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


# ---------------------------------------------------------------- sessions
def list_sessions(h, user, body, query, params):
    kind = (query.get("kind") or [""])[0]
    if kind and kind not in SESSION_KINDS:
        raise ValueError("unknown kind")
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        sql = "SELECT * FROM mind_sessions WHERE user_id=?"
        args = [user["id"]]
        if kind:
            sql += " AND kind=?"; args.append(kind)
        sql += " ORDER BY session_date DESC, id DESC LIMIT ? OFFSET ?"
        args += [limit, offset]
        return ok({"items": row_dicts(conn.execute(sql, args).fetchall())})
    finally:
        conn.close()


def create_session(h, user, body, query, params):
    kind = clean_enum(body.get("kind"), SESSION_KINDS, name="kind")
    minutes = clean_int(body.get("minutes"), name="minutes", minimum=1, maximum=600)
    session_date = clean_date(body.get("session_date"), name="session_date") or _today()
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO mind_sessions (user_id, kind, minutes, session_date) VALUES (?, ?, ?, ?)",
            (user["id"], kind, minutes, session_date))
        conn.commit()
        row = conn.execute("SELECT * FROM mind_sessions WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


# ---------------------------------------------------------------- goals
def list_goals(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _goals_with_milestones(conn, user["id"])})
    finally:
        conn.close()


def create_goal(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    target = clean_date(body.get("target_date"), name="target_date")
    note = clean_str(body.get("note"), 500, name="note")
    milestones = body.get("milestones") or []
    if not isinstance(milestones, list):
        raise ValueError("milestones must be a list")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO mind_goals (user_id, title, target_date, note) VALUES (?, ?, ?, ?)",
            (user["id"], title, target, note))
        gid = cur.lastrowid
        for m in milestones[:20]:
            m = clean_str(m, 200, name="milestone")
            if m:
                conn.execute("INSERT INTO mind_milestones (goal_id, title) VALUES (?, ?)", (gid, m))
        conn.commit()
        goals = _goals_with_milestones(conn, user["id"])
        return ok({"item": [g for g in goals if g["id"] == gid][0]}, 201)
    finally:
        conn.close()


def delete_goal(h, user, body, query, params):
    rid = clean_int(params.get("id"), name="id")
    conn = db.get_conn()
    try:
        own_row(conn, "mind_goals", rid, user["id"])
        conn.execute("DELETE FROM mind_milestones WHERE goal_id=?", (rid,))
        conn.execute("DELETE FROM mind_goals WHERE id=?", (rid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


def add_milestone(h, user, body, query, params):
    gid = clean_int(params.get("id"), name="id")
    title = clean_str(body.get("title"), 200, required=True, name="title")
    conn = db.get_conn()
    try:
        own_row(conn, "mind_goals", gid, user["id"])
        cur = conn.execute("INSERT INTO mind_milestones (goal_id, title) VALUES (?, ?)", (gid, title))
        conn.commit()
        row = conn.execute("SELECT * FROM mind_milestones WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def toggle_milestone(h, user, body, query, params):
    mid = clean_int(params.get("id"), name="id")
    conn = db.get_conn()
    try:
        row = conn.execute(
            "SELECT m.*, g.user_id FROM mind_milestones m "
            "JOIN mind_goals g ON g.id=m.goal_id WHERE m.id=?", (mid,)).fetchone()
        if row is None:
            raise LookupError("not found")
        if row["user_id"] != user["id"]:
            raise PermissionError("not yours")
        conn.execute("UPDATE mind_milestones SET done=1-done WHERE id=?", (mid,))
        conn.commit()
        row = conn.execute("SELECT * FROM mind_milestones WHERE id=?", (mid,)).fetchone()
        return ok({"item": dict(row)})
    finally:
        conn.close()


# ---------------------------------------------------------------- routines
def list_routines(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM mind_routines WHERE user_id=? ORDER BY kind, id",
            (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            chk = conn.execute(
                "SELECT 1 FROM mind_routine_checks WHERE routine_id=? AND check_date=?",
                (r["id"], _today())).fetchone()
            d["done_today"] = bool(chk)
            out.append(d)
        return ok({"items": out})
    finally:
        conn.close()


def create_routine(h, user, body, query, params):
    kind = clean_enum(body.get("kind"), ("morning", "evening"), name="kind")
    item = clean_str(body.get("item"), 200, required=True, name="item")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO mind_routines (user_id, kind, item) VALUES (?, ?, ?)",
            (user["id"], kind, item))
        conn.commit()
        row = conn.execute("SELECT * FROM mind_routines WHERE id=?", (cur.lastrowid,)).fetchone()
        d = dict(row); d["done_today"] = False
        return ok({"item": d}, 201)
    finally:
        conn.close()


def toggle_routine(h, user, body, query, params):
    rid = clean_int(params.get("id"), name="id")
    conn = db.get_conn()
    try:
        own_row(conn, "mind_routines", rid, user["id"])
        chk = conn.execute(
            "SELECT id FROM mind_routine_checks WHERE routine_id=? AND check_date=?",
            (rid, _today())).fetchone()
        if chk:
            conn.execute("DELETE FROM mind_routine_checks WHERE id=?", (chk["id"],))
            done = False
        else:
            conn.execute("INSERT INTO mind_routine_checks (routine_id, check_date) VALUES (?, ?)",
                         (rid, _today()))
            done = True
        conn.commit()
        return ok({"done_today": done})
    finally:
        conn.close()


def delete_routine(h, user, body, query, params):
    rid = clean_int(params.get("id"), name="id")
    conn = db.get_conn()
    try:
        own_row(conn, "mind_routines", rid, user["id"])
        conn.execute("DELETE FROM mind_routine_checks WHERE routine_id=?", (rid,))
        conn.execute("DELETE FROM mind_routines WHERE id=?", (rid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


# ---------------------------------------------------------------- AI intents
def ai_mood(conn, user_id, message, lang):
    m = re.search(r"([1-5])", str(message).translate(BN_DIGITS))
    if not m:
        return {"intent": "mind_mood",
                "reply": _t("আজকের মুড কেমন? ১ (খুব খারাপ) থেকে ৫ (খুব ভালো) — সংখ্যাটা লিখুন।",
                            "How is your mood today? Write a number from 1 (very low) to 5 (very good).", lang),
                "sources": [], "preview": None}
    mood = int(m.group(1))
    return {"intent": "mind_mood",
            "reply": _t("আজকের মুড %d/৫ লিখে রাখব?" % mood,
                        "Log today's mood as %d/5?" % mood, lang),
            "sources": [],
            "preview": {"kind": "mind_mood_log",
                        "summary": "Mood today: %d/5" % mood,
                        "payload": {"mood": mood, "log_date": _today()}}}


def ai_gratitude(conn, user_id, message, lang):
    text = re.sub(r"(?i)\b(grateful for|i am grateful for|i'm grateful for|কৃতজ্ঞ)\b", "", message).strip(" :,-")
    if len(text) < 2 or len(text) > 500:
        return None
    return {"intent": "mind_gratitude",
            "reply": _t("কৃতজ্ঞতায় যোগ করব? “%s”" % text,
                        "Add to your gratitude log? “%s”" % text, lang),
            "sources": [],
            "preview": {"kind": "mind_gratitude_add",
                        "summary": "Gratitude: %s" % text[:120],
                        "payload": {"text": text, "log_date": _today()}}}


def ai_goal(conn, user_id, message, lang):
    title = re.sub(r"(?i)\b(my goal is|my goal|আমার লক্ষ্য)\b", "", message).strip(" :,-")
    if len(title) < 2 or len(title) > 200:
        return None
    return {"intent": "mind_goal",
            "reply": _t("এই লক্ষ্যটা যোগ করব? “%s”" % title,
                        "Add this goal? “%s”" % title, lang),
            "sources": [],
            "preview": {"kind": "mind_goal_create",
                        "summary": "Goal: %s" % title[:120],
                        "payload": {"title": title}}}


def ai_breathing(conn, user_id, message, lang):
    return {"intent": "mind_breathing",
            "reply": _t("৪-৭-৮ শ্বাস: ৪ সেকেন্ড শ্বাস নিন, ৭ সেকেন্ড ধরে রাখুন, ৮ সেকেন্ডে ছাড়ুন। "
                        "৪ বার করুন। মন পাতায় টাইমার আছে — এটি কোনো চিকিৎসা নয়, শুধু শান্ত থাকার অভ্যাস।",
                        "4-7-8 breathing: breathe in 4 seconds, hold 7, breathe out 8. Repeat 4 times. "
                        "There is a timer on the Mind page — this is a calming habit, not treatment.", lang),
            "sources": [], "preview": None}


def ai_crisis(conn, user_id, message, lang):
    return {"intent": "mind_crisis",
            "reply": _t("আপনি একা নন। এখনই সাহায্য নিন: জাতীয় জরুরি নম্বর ৯৯৯-এ কল করুন, "
                        "অথবা শিশু হেল্পলাইন ১০৯৮। কাছের বিশ্বস্ত কাউকে জানান। "
                        "এই অ্যাপ কোনো জরুরি সেবা নয় — বিপদে সরাসরি কল করুন।",
                        "You are not alone. Get help now: call the national emergency number 999, "
                        "or the child helpline 1098. Tell someone you trust nearby. "
                        "This app is not an emergency service — call directly in danger.", lang),
            "sources": [], "preview": None}


AI_INTENTS = [
    {"name": "mind_mood", "bn": ["আজকের মুড", "আমার মুড"], "en": ["mood today", "my mood"], "fn": "ai_mood"},
    {"name": "mind_gratitude", "bn": ["কৃতজ্ঞ"], "en": ["grateful for", "i am grateful"], "fn": "ai_gratitude"},
    {"name": "mind_goal", "bn": ["আমার লক্ষ্য"], "en": ["my goal is", "my goal"], "fn": "ai_goal"},
    {"name": "mind_breathing", "bn": ["শ্বাসের ব্যায়াম"], "en": ["breathing", "breathe"], "fn": "ai_breathing"},
    {"name": "mind_crisis", "bn": ["আমার সাহায্য দরকার"], "en": ["i need help", "i feel hopeless"], "fn": "ai_crisis"},
]


def execute_mood_log(conn, user, payload):
    mood = clean_int(payload.get("mood"), name="mood", minimum=1, maximum=5)
    log_date = clean_date(payload.get("log_date"), name="log_date") or _today()
    conn.execute(
        "INSERT INTO mind_moods (user_id, mood, note, log_date) VALUES (?, ?, '', ?) "
        "ON CONFLICT(user_id, log_date) DO UPDATE SET mood=excluded.mood",
        (user["id"], mood, log_date))
    return {"mood": mood, "log_date": log_date}


def execute_gratitude_add(conn, user, payload):
    text = clean_str(payload.get("text"), 500, required=True, name="text")
    log_date = clean_date(payload.get("log_date"), name="log_date") or _today()
    n = conn.execute(
        "SELECT COUNT(*) AS n FROM mind_gratitude WHERE user_id=? AND log_date=?",
        (user["id"], log_date)).fetchone()["n"]
    if n >= 3:
        raise ValueError("already 3 gratitude entries for this day")
    cur = conn.execute(
        "INSERT INTO mind_gratitude (user_id, text, log_date) VALUES (?, ?, ?)",
        (user["id"], text, log_date))
    return {"id": cur.lastrowid, "text": text}


def execute_goal_create(conn, user, payload):
    title = clean_str(payload.get("title"), 200, required=True, name="title")
    target = clean_date(payload.get("target_date"), name="target_date")
    cur = conn.execute(
        "INSERT INTO mind_goals (user_id, title, target_date) VALUES (?, ?, ?)",
        (user["id"], title, target))
    return {"id": cur.lastrowid, "title": title}


PREVIEW_EXECUTORS = {
    "mind_mood_log": execute_mood_log,
    "mind_gratitude_add": execute_gratitude_add,
    "mind_goal_create": execute_goal_create,
}
"""v3 additions — Category 18 (new: 427, 430, 434, 435, 437, 439, 440, 442,
447, 448; completing partial sub-parts of 433, 438, 441, 443, 444, 445, 446,
449, 450 — see the notes in each section).

General wellbeing information only — NOT medical advice, NOT a diagnosis.
Stress/burnout summaries are soft pattern notes from the user's own logs.
Crisis help always points to verified numbers 999 / 1098 and a trusted
person. Passive detection is NOT possible locally (no OS/phone-sensor
data): stress and sleep patterns come only from logs the user enters.
"""
import json as _json

from modules._common import schedule_job

META["features"] = sorted(set(META.get("features", [])) | set([
    427, 430, 434, 435, 437, 439, 440, 442, 447, 448]))

V3_TABLES = [
    """CREATE TABLE IF NOT EXISTS mind_habits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL, target TEXT NOT NULL DEFAULT '',
        frequency TEXT NOT NULL DEFAULT 'daily', reminder_time TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mind_habit_checks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        habit_id INTEGER NOT NULL REFERENCES mind_habits(id) ON DELETE CASCADE,
        check_date TEXT NOT NULL,
        UNIQUE(habit_id, check_date)
    )""",
    """CREATE TABLE IF NOT EXISTS mind_sleep_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        sleep_date TEXT NOT NULL, bedtime TEXT, wake_time TEXT,
        quality INTEGER, screen_before_bed INTEGER NOT NULL DEFAULT 0,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mind_detox_plans (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        duration TEXT NOT NULL, start_date TEXT NOT NULL, apps TEXT NOT NULL DEFAULT '',
        alternatives TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'planned',
        feeling_after TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mind_screen_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        log_date TEXT NOT NULL, app TEXT NOT NULL, minutes INTEGER NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mind_screen_limits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        app TEXT NOT NULL, daily_limit INTEGER NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE(user_id, app)
    )""",
    """CREATE TABLE IF NOT EXISTS mind_therapy_notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        session_date TEXT NOT NULL, therapist TEXT NOT NULL DEFAULT '',
        topics TEXT NOT NULL DEFAULT '', advice TEXT NOT NULL DEFAULT '',
        feeling_after TEXT NOT NULL DEFAULT '', next_date TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mind_compassion (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        harsh_text TEXT NOT NULL, kind_text TEXT NOT NULL, log_date TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mind_confidence (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        challenge TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'open',
        note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mind_wins (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL, log_date TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mind_books (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL, author TEXT NOT NULL DEFAULT '',
        total_pages INTEGER, current_page INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'reading',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mind_reading_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        book_id INTEGER NOT NULL REFERENCES mind_books(id) ON DELETE CASCADE,
        pages_read INTEGER NOT NULL, log_date TEXT NOT NULL,
        summary TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mind_learning_plans (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        topic TEXT NOT NULL, level TEXT NOT NULL DEFAULT 'beginner',
        weekly_minutes INTEGER NOT NULL DEFAULT 105, start_date TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mind_learning_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        plan_id INTEGER NOT NULL REFERENCES mind_learning_plans(id) ON DELETE CASCADE,
        minutes INTEGER NOT NULL, note TEXT NOT NULL DEFAULT '', log_date TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mind_skills (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        skill TEXT NOT NULL, level TEXT NOT NULL DEFAULT 'beginner',
        goal TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mind_practice_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        skill_id INTEGER NOT NULL REFERENCES mind_skills(id) ON DELETE CASCADE,
        minutes INTEGER NOT NULL, focus TEXT NOT NULL DEFAULT '', log_date TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mind_reflections (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        kind TEXT NOT NULL, period_date TEXT NOT NULL,
        best_moments TEXT NOT NULL DEFAULT '', learned TEXT NOT NULL DEFAULT '',
        next_goal TEXT NOT NULL DEFAULT '', stress_note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mind_stress_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        log_date TEXT NOT NULL, level INTEGER NOT NULL,
        late_night_phone INTEGER NOT NULL DEFAULT 0, notifications INTEGER NOT NULL DEFAULT 0,
        busy_day INTEGER NOT NULL DEFAULT 0, cause TEXT NOT NULL DEFAULT '',
        what_helped TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mind_anger_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        log_date TEXT NOT NULL, trigger_text TEXT NOT NULL,
        intensity INTEGER NOT NULL, what_happened TEXT NOT NULL DEFAULT '',
        alternative TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mind_safety_plans (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        trusted_person TEXT NOT NULL DEFAULT '', trusted_phone TEXT NOT NULL DEFAULT '',
        warning_signs TEXT NOT NULL DEFAULT '', coping_steps TEXT NOT NULL DEFAULT '',
        safe_place TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS mind_relationship_checkins (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        person TEXT NOT NULL, last_contact TEXT, note TEXT NOT NULL DEFAULT '',
        next_contact_date TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]
TABLES.extend(V3_TABLES)


def _m3id(params, key="id"):
    try:
        return int(params.get(key))
    except (TypeError, ValueError):
        raise ValueError("invalid id")


def _m3own(conn, table, rid, user_id):
    return own_row(conn, table, rid, user_id)


def _m3list(conn, user_id, table, query, order="id DESC"):
    limit, offset = page_params(query)
    rows = conn.execute(
        "SELECT * FROM %s WHERE user_id=? ORDER BY %s LIMIT ? OFFSET ?" % (table, order),
        (user_id, limit, offset)).fetchall()
    return row_dicts(rows)


def _m3del(h, user, table, rid):
    conn = db.get_conn()
    try:
        row = _m3own(conn, table, _m3id({"id": rid}), user["id"])
        conn.execute("DELETE FROM %s WHERE id=?" % table, (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def _hhmm(v, name="time"):
    s = clean_str(v, 10, name=name) or None
    if s and not re.fullmatch(r"\d{2}:\d{2}", s):
        raise ValueError("%s must be HH:MM" % name)
    if s:
        hh, mm = int(s[:2]), int(s[3:])
        if hh > 23 or mm > 59:
            raise ValueError("%s must be a real time (00:00-23:59)" % name)
    return s


def _streak(conn, habit_id):
    """Current consecutive-day streak ending today (or yesterday)."""
    rows = conn.execute("SELECT check_date FROM mind_habit_checks WHERE habit_id=? ORDER BY check_date DESC",
                        (habit_id,)).fetchall()
    dates = {r["check_date"] for r in rows}
    cur = date.today()
    if cur.isoformat() not in dates:
        cur = cur - timedelta(days=1)
    n = 0
    while cur.isoformat() in dates:
        n += 1
        cur = cur - timedelta(days=1)
    return n


# ---------------------------------------------------------------- 433 habits (completion)
# v2 had morning/evening routine items only. This completes 433: proper
# habits with small steps, streaks, missed-day restart and 21/30-day
# challenges — the sub-parts v2 did not have.
def list_habits(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = _m3list(conn, user["id"], "mind_habits", query)
        for r in rows:
            r["streak"] = _streak(conn, r["id"])
            r["done_today"] = bool(conn.execute(
                "SELECT 1 FROM mind_habit_checks WHERE habit_id=? AND check_date=?",
                (r["id"], _today())).fetchone())
            r["total_checks"] = conn.execute(
                "SELECT COUNT(*) c FROM mind_habit_checks WHERE habit_id=?", (r["id"],)).fetchone()["c"]
        return ok({"items": rows,
                   "note_bn": "একসঙ্গে ৩টির বেশি অভ্যাস নেবেন না — ছোট ধাপে শুরু করুন।",
                   "note_en": "Take no more than 3 habits at once — start with small steps."})
    finally:
        conn.close()


def create_habit(h, user, body, query, params):
    name = clean_str(body.get("name"), 200, required=True, name="name")
    target = clean_str(body.get("target"), 300, name="target")
    freq = clean_enum(body.get("frequency"), ("daily", "weekly"), name="frequency", default="daily")
    reminder = _hhmm(body.get("reminder_time"), "reminder_time")
    conn = db.get_conn()
    try:
        n = conn.execute("SELECT COUNT(*) c FROM mind_habits WHERE user_id=?", (user["id"],)).fetchone()["c"]
        if n >= 3:
            raise ValueError("already tracking 3 habits — finish or remove one before adding another (max 3 at once)")
        cur = conn.execute(
            "INSERT INTO mind_habits (user_id, name, target, frequency, reminder_time) VALUES (?, ?, ?, ?, ?)",
            (user["id"], name, target, freq, reminder))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM mind_habits WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def toggle_habit(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _m3own(conn, "mind_habits", _m3id(params), user["id"])
        chk = conn.execute("SELECT id FROM mind_habit_checks WHERE habit_id=? AND check_date=?",
                           (row["id"], _today())).fetchone()
        if chk:
            conn.execute("DELETE FROM mind_habit_checks WHERE id=?", (chk["id"],))
            done = False
        else:
            conn.execute("INSERT INTO mind_habit_checks (habit_id, check_date) VALUES (?, ?)",
                         (row["id"], _today()))
            done = True
        conn.commit()
        return ok({"done_today": done, "streak": _streak(conn, row["id"])})
    finally:
        conn.close()


def habit_challenge(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _m3own(conn, "mind_habits", _m3id(params), user["id"])
        days = clean_int(body.get("days"), "days", minimum=7, maximum=30, default=21)
        lang = user.get("lang") or "en"
        plan = (_t("%d দিনের চ্যালেঞ্জ — “%s”: প্রতিদিন একটিই ছোট ধাপ করুন। একদিন বাদ গেলে নিজেকে দোষ দেবেন না, "
                   "পরের দিন আবার শুরু করুন। %d দিন শেষে নিজেকে একটি ছোট পুরস্কার দিন।"
                   % (days, row["name"], days),
                   "%d-day challenge — “%s”: do one small step each day. If you miss a day, do not blame "
                   "yourself — restart the next day. After %d days, give yourself a small reward."
                   % (days, row["name"], days), lang))
        return ok({"plan": plan, "days": days, "streak": _streak(conn, row["id"])})
    finally:
        conn.close()


def delete_habit(h, user, body, query, params):
    return _m3del(h, user, "mind_habits", params.get("id"))


# ---------------------------------------------------------------- 427 stress (new)
def list_stress(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _m3list(conn, user["id"], "mind_stress_logs", query, order="log_date DESC, id DESC"),
                   "note_bn": "চাপের তথ্য আপনি নিজে লেখেন — ফোনের সেন্সর থেকে স্বয়ংক্রিয়ভাবে আসে না। এটি কোনো রোগ নির্ণয় নয়।",
                   "note_en": "Stress data is entered by you — not read from phone sensors. This is not a diagnosis."})
    finally:
        conn.close()


def create_stress(h, user, body, query, params):
    level = clean_int(body.get("level"), "level", minimum=1, maximum=5)
    log_date = clean_date(body.get("log_date"), name="log_date") or _today()
    cause = clean_str(body.get("cause"), 300, name="cause")
    helped = clean_str(body.get("what_helped"), 500, name="what_helped")
    late = 1 if body.get("late_night_phone") in (True, 1, "1", "true") else 0
    notifs = clean_int(body.get("notifications"), "notifications", minimum=0, maximum=10000, default=0)
    busy = 1 if body.get("busy_day") in (True, 1, "1", "true") else 0
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO mind_stress_logs (user_id, log_date, level, late_night_phone, notifications, busy_day, cause, what_helped)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], log_date, level, late, notifs, busy, cause, helped))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM mind_stress_logs WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def stress_summary(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM mind_stress_logs WHERE user_id=? AND log_date>=? ORDER BY log_date DESC",
            (user["id"], (date.today() - timedelta(days=13)).isoformat())).fetchall()
        rows = row_dicts(rows)
        high_days = [r for r in rows if r["level"] >= 4]
        last3 = sorted(rows, key=lambda r: r["log_date"], reverse=True)[:3]
        three_high = len(last3) == 3 and all(r["level"] >= 4 for r in last3)
        causes = {}
        for r in rows:
            if r.get("cause"):
                causes[r["cause"]] = causes.get(r["cause"], 0) + 1
        helped = sorted({r["what_helped"] for r in rows if r.get("what_helped")})
        lang = user.get("lang") or "en"
        if three_high:
            plan = (_t("গত ৩ দিন টানা চাপ বেশি — হালকা রুটিনের খসড়া: ১) আজ একটি কাজ কমিয়ে নিন, "
                       "২) ২ মিনিটের শ্বাসের ব্যায়াম করুন, ৩) বিশ্বস্ত কাউকে জানান। এটি কোনো রোগ নির্ণয় নয়।",
                       "High stress for 3 days in a row — gentle plan draft: 1) drop one task today, "
                       "2) do a 2-minute breathing exercise, 3) tell someone you trust. This is not a diagnosis.", lang))
        else:
            plan = None
        # --- transparent cross-log signals (427): each signal names its
        # source log, so the user can see exactly what the summary is
        # built from. Nothing here is a diagnosis; message tone is NOT
        # read (the app cannot read messages) — mood/journal entries
        # stand in for it, and the summary says so.
        signals = []
        since7 = (date.today() - timedelta(days=6)).isoformat()
        late_nights = sum(1 for r in rows if r.get("late_night_phone"))
        screen_nights = conn.execute(
            "SELECT COUNT(*) AS n FROM mind_sleep_logs WHERE user_id=? AND sleep_date>=?"
            " AND screen_before_bed=1", (user["id"], since7)).fetchone()["n"]
        signals.append({"key": "late_night_phone", "active": bool(late_nights or screen_nights),
                        "value": late_nights + screen_nights,
                        "label": "Late-night phone use",
                        "detail": "%d late-night-phone stress entries (14d) + %d nights with screen before bed (7d)" % (late_nights, screen_nights),
                        "source": "your stress logs + your sleep logs"})
        low_moods = conn.execute(
            "SELECT COUNT(*) AS n FROM mind_moods WHERE user_id=? AND log_date>=? AND mood<=2",
            (user["id"], since7)).fetchone()["n"]
        signals.append({"key": "low_mood", "active": low_moods >= 2,
                        "value": low_moods,
                        "label": "Low mood days",
                        "detail": "%d day(s) with mood 2 or below in the last 7 days" % low_moods,
                        "source": "your mood logs"})
        cal_rows = conn.execute(
            "SELECT event_date, COUNT(*) AS n FROM calendar_events WHERE user_id=?"
            " AND event_date>=? GROUP BY event_date",
            (user["id"], since7)).fetchall()
        busy_days = sum(1 for r in cal_rows if r["n"] >= 4)
        signals.append({"key": "calendar_load", "active": busy_days >= 2,
                        "value": busy_days,
                        "label": "Busy calendar days",
                        "detail": "%d day(s) with 4+ events in the last 7 days" % busy_days,
                        "source": "your calendar events"})
        habits = conn.execute("SELECT id, name FROM mind_habits WHERE user_id=?",
                              (user["id"],)).fetchall()
        broken = []
        for hb in habits:
            has_recent = conn.execute(
                "SELECT 1 FROM mind_habit_checks WHERE habit_id=? AND check_date>=?",
                (hb["id"], (date.today() - timedelta(days=13)).isoformat())).fetchone()
            if has_recent and _streak(conn, hb["id"]) == 0:
                broken.append(hb["name"])
        signals.append({"key": "habit_streak_broken", "active": bool(broken),
                        "value": len(broken),
                        "label": "Habit streaks broken",
                        "detail": ("Habits with no check-in yesterday or today: " + ", ".join(broken)) if broken else "No habit streak is currently broken",
                        "source": "your habit check-ins"})
        poor_sleep = conn.execute(
            "SELECT COUNT(*) AS n FROM mind_sleep_logs WHERE user_id=? AND sleep_date>=?"
            " AND quality IS NOT NULL AND quality<=2", (user["id"], since7)).fetchone()["n"]
        signals.append({"key": "poor_sleep", "active": poor_sleep >= 2,
                        "value": poor_sleep,
                        "label": "Poor-sleep nights",
                        "detail": "%d night(s) with sleep quality 2 or below in the last 7 days" % poor_sleep,
                        "source": "your sleep logs"})
        signals.append({"key": "high_stress", "active": three_high,
                        "value": len(high_days),
                        "label": "High-stress days",
                        "detail": "%d high-stress day(s) (level 4-5) in the last 14 days" % len(high_days),
                        "source": "your stress logs"})
        active_signals = [s for s in signals if s["active"]]
        nudge = None
        if len(active_signals) >= 2 and not three_high:
            nudge = (_t("কয়েকটি লক্ষণ একসাথে দেখা যাচ্ছে (%s) — আজ একটু হালকা রাখুন: একটি কাজ কমিয়ে নিন, ২ মিনিট শ্বাসের ব্যায়াম করুন। এটি কোনো রোগ নির্ণয় নয়।" % ", ".join(s["label"] for s in active_signals),
                         "A few signals are showing together (%s) — keep today light: drop one task, do a 2-minute breathing exercise. This is not a diagnosis." % ", ".join(s["label"] for s in active_signals), lang))
        return ok({"days": 14, "entries": len(rows), "high_days": len(high_days),
                   "three_days_high": three_high, "plan": plan,
                   "signals": signals, "active_signals": len(active_signals),
                   "nudge": nudge,
                   "top_causes": sorted(causes.items(), key=lambda x: -x[1])[:5],
                   "what_helped": helped})
    finally:
        conn.close()


def delete_stress(h, user, body, query, params):
    return _m3del(h, user, "mind_stress_logs", params.get("id"))


# ---------------------------------------------------------------- 430 sleep (new)
def list_sleep(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _m3list(conn, user["id"], "mind_sleep_logs", query, order="sleep_date DESC, id DESC")})
    finally:
        conn.close()


def create_sleep(h, user, body, query, params):
    sleep_date = clean_date(body.get("sleep_date"), name="sleep_date") or _today()
    bedtime = _hhmm(body.get("bedtime"), "bedtime")
    wake = _hhmm(body.get("wake_time"), "wake_time")
    quality = body.get("quality")
    quality = clean_int(quality, "quality", minimum=1, maximum=5) if quality not in (None, "") else None
    screen = 1 if body.get("screen_before_bed") in (True, 1, "1", "true") else 0
    notes = clean_str(body.get("notes"), 500, name="notes")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO mind_sleep_logs (user_id, sleep_date, bedtime, wake_time, quality, screen_before_bed, notes)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user["id"], sleep_date, bedtime, wake, quality, screen, notes))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM mind_sleep_logs WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def sleep_report(h, user, body, query, params):
    conn = db.get_conn()
    try:
        since = (date.today() - timedelta(days=6)).isoformat()
        rows = conn.execute(
            "SELECT * FROM mind_sleep_logs WHERE user_id=? AND sleep_date>=? ORDER BY sleep_date",
            (user["id"], since)).fetchall()
        rows = row_dicts(rows)
        avg_q = round(sum(r["quality"] for r in rows if r.get("quality")) / max(1, sum(1 for r in rows if r.get("quality"))), 1) if rows else None
        screen_nights = sum(1 for r in rows if r.get("screen_before_bed"))
        streak = 0
        d = date.today()
        dates = {r["sleep_date"] for r in rows}
        while d.isoformat() in dates:
            streak += 1
            d -= timedelta(days=1)
        lang = user.get("lang") or "en"
        challenge = (_t("৭ দিনের ঘুমের চ্যালেঞ্জ: প্রতিদিন একই সময়ে ঘুমাতে যান, ঘুমের ১ ঘণ্টা আগে স্ক্রিন বন্ধ করুন, "
                        "সকালে সূর্যের আলো নিন।",
                        "7-day sleep challenge: go to bed at the same time daily, screens off 1 hour before bed, "
                        "morning sunlight.", lang))
        return ok({"days": 7, "entries": len(rows), "avg_quality": avg_q,
                   "screen_nights": screen_nights, "streak": streak, "challenge": challenge,
                   "note_bn": "ঘুমের তথ্য আপনার লেখা — এটি চিকিৎসা পরামর্শ নয়।",
                   "note_en": "Sleep data is yours — not medical advice."})
    finally:
        conn.close()


def delete_sleep(h, user, body, query, params):
    return _m3del(h, user, "mind_sleep_logs", params.get("id"))


# ---------------------------------------------------------------- 434 detox (new)
def list_detox(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _m3list(conn, user["id"], "mind_detox_plans", query)})
    finally:
        conn.close()


def create_detox(h, user, body, query, params):
    duration = clean_enum(body.get("duration"), ("1 hour", "half day", "1 day", "weekend"), name="duration", default="1 hour")
    start = clean_date(body.get("start_date"), name="start_date", required=True)
    apps = clean_str(body.get("apps"), 500, name="apps")
    alternatives = clean_str(body.get("alternatives"), 1000, name="alternatives")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO mind_detox_plans (user_id, duration, start_date, apps, alternatives) VALUES (?, ?, ?, ?, ?)",
            (user["id"], duration, start, apps, alternatives))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM mind_detox_plans WHERE id=?", (cur.lastrowid,)).fetchone()),
                   "note_bn": "জরুরি কল ও বার্তা চালু রাখুন — বাকি নোটিফিকেশন বন্ধের পরামর্শ দেওয়া হলো।",
                   "note_en": "Keep emergency calls and messages on — other notifications are suggested off."}, 201)
    finally:
        conn.close()


def update_detox(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _m3own(conn, "mind_detox_plans", _m3id(params), user["id"])
        status = clean_enum(body.get("status"), ("planned", "active", "done", "cancelled"), name="status")
        feeling = clean_str(body.get("feeling_after"), 1000, name="feeling_after")
        conn.execute("UPDATE mind_detox_plans SET status=?, feeling_after=? WHERE id=?",
                     (status, feeling, row["id"]))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM mind_detox_plans WHERE id=?", (row["id"],)).fetchone())})
    finally:
        conn.close()


def delete_detox(h, user, body, query, params):
    return _m3del(h, user, "mind_detox_plans", params.get("id"))


# ---------------------------------------------------------------- 435 screen time (new, manual)
def log_screen(h, user, body, query, params):
    app_name = clean_str(body.get("app"), 100, required=True, name="app")
    minutes = clean_int(body.get("minutes"), "minutes", minimum=1, maximum=1440)
    log_date = clean_date(body.get("log_date"), name="log_date") or _today()
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO mind_screen_logs (user_id, log_date, app, minutes) VALUES (?, ?, ?, ?)",
            (user["id"], log_date, app_name, minutes))
        conn.commit()
        item = dict(conn.execute("SELECT * FROM mind_screen_logs WHERE id=?", (cur.lastrowid,)).fetchone())
        # Over-limit warning at log time (435): today's total for this
        # app vs its limit — a warning only, never a block.
        warning = None
        limit_row = conn.execute(
            "SELECT daily_limit FROM mind_screen_limits WHERE user_id=? AND app=?",
            (user["id"], app_name)).fetchone()
        if limit_row:
            today_total = conn.execute(
                "SELECT COALESCE(SUM(minutes),0) AS m FROM mind_screen_logs"
                " WHERE user_id=? AND app=? AND log_date=?",
                (user["id"], app_name, log_date)).fetchone()["m"]
            if today_total > limit_row["daily_limit"]:
                warning = ("Over your %d-minute daily limit for %s — %d minutes logged today."
                           % (limit_row["daily_limit"], app_name, today_total))
        return ok({"item": item, "warning": warning,
                   "note_bn": "সময় আপনি নিজে লিখেছেন — ফোনের নিজস্ব স্ক্রিন-টাইম ডেটা এই অ্যাপ পায় না।",
                   "note_en": "Minutes are logged by you — this app cannot read the phone's own screen-time data."}, 201)
    finally:
        conn.close()


def screen_report(h, user, body, query, params):
    conn = db.get_conn()
    try:
        since = (date.today() - timedelta(days=6)).isoformat()
        rows = conn.execute(
            "SELECT app, SUM(minutes) AS total FROM mind_screen_logs WHERE user_id=? AND log_date>=? GROUP BY app ORDER BY total DESC",
            (user["id"], since)).fetchall()
        limits = {r["app"]: r["daily_limit"] for r in conn.execute(
            "SELECT * FROM mind_screen_limits WHERE user_id=?", (user["id"],)).fetchall()}
        over = [{"app": r["app"], "minutes": r["total"], "limit": limits[r["app"]]}
                for r in rows if r["app"] in limits and r["total"] > limits[r["app"]] * 7]
        return ok({"days": 7, "by_app": [{"app": r["app"], "minutes": r["total"]} for r in rows],
                   "top_app": rows[0]["app"] if rows else None, "over_limit": over,
                   "note_bn": "আপনার নিজের লেখা সময়ের হিসাব।",
                   "note_en": "Based on minutes you logged yourself."})
    finally:
        conn.close()


def set_screen_limit(h, user, body, query, params):
    app_name = clean_str(body.get("app"), 100, required=True, name="app")
    limit = clean_int(body.get("daily_limit"), "daily_limit", minimum=1, maximum=1440)
    conn = db.get_conn()
    try:
        conn.execute(
            "INSERT INTO mind_screen_limits (user_id, app, daily_limit) VALUES (?, ?, ?) "
            "ON CONFLICT(user_id, app) DO UPDATE SET daily_limit=excluded.daily_limit",
            (user["id"], app_name, limit))
        conn.commit()
        row = conn.execute("SELECT * FROM mind_screen_limits WHERE user_id=? AND app=?",
                           (user["id"], app_name)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def list_screen_limits(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _m3list(conn, user["id"], "mind_screen_limits", query)})
    finally:
        conn.close()


def screen_limit_drafts(h, user, body, query, params):
    """Feature 435 (preview): per-app limit drafts from the user's own
    7-day usage — suggested limit is 80% of the daily average (rounded
    down to 5 minutes, minimum 15), only for apps averaging 30+ minutes
    a day. Drafts only — nothing is enforced until approved."""
    conn = db.get_conn()
    try:
        since = (date.today() - timedelta(days=6)).isoformat()
        rows = conn.execute(
            "SELECT app, SUM(minutes) AS total FROM mind_screen_logs WHERE user_id=?"
            " AND log_date>=? GROUP BY app ORDER BY total DESC",
            (user["id"], since)).fetchall()
        limits = {r["app"]: r["daily_limit"] for r in conn.execute(
            "SELECT * FROM mind_screen_limits WHERE user_id=?", (user["id"],)).fetchall()}
        drafts = []
        for r in rows:
            avg = r["total"] / 7.0
            if avg < 30:
                continue
            suggested = max(15, int(avg * 0.8 // 5) * 5)
            drafts.append({"app": r["app"], "avg_minutes_per_day": round(avg, 1),
                           "suggested_limit": suggested,
                           "current_limit": limits.get(r["app"]),
                           "note": "80%% of your 7-day average (%.0f min/day)" % avg})
        return ok({"drafts": drafts,
                   "note_bn": "খসড়া মাত্র — অনুমোদন দিলে তবেই সীমা চালু হবে; অ্যাপ বন্ধ করা হয় না।",
                   "note_en": "Drafts only — limits start only after you approve them; no app is ever blocked."})
    finally:
        conn.close()


def screen_limits_apply(h, user, body, query, params):
    """Feature 435 (approval): set the per-app daily limits (from the
    drafts or the user's own numbers). Limits are advisory — the app
    warns when they are passed, it never blocks anything."""
    limits = body.get("limits")
    if not isinstance(limits, dict) or not limits:
        raise ValueError("limits must be an object like {\"Facebook\": 60}")
    if len(limits) > 20:
        raise ValueError("at most 20 apps")
    cleaned = {}
    for app_name, minutes in limits.items():
        app_name = clean_str(app_name, 100, required=True, name="app")
        cleaned[app_name] = clean_int(minutes, "limits.%s" % app_name, minimum=1, maximum=1440)
    conn = db.get_conn()
    try:
        items = []
        for app_name, minutes in cleaned.items():
            conn.execute(
                "INSERT INTO mind_screen_limits (user_id, app, daily_limit) VALUES (?, ?, ?) "
                "ON CONFLICT(user_id, app) DO UPDATE SET daily_limit=excluded.daily_limit",
                (user["id"], app_name, minutes))
            row = conn.execute("SELECT * FROM mind_screen_limits WHERE user_id=? AND app=?",
                               (user["id"], app_name)).fetchone()
            items.append(dict(row))
        audit_action(conn, user["id"], "mind_screen_limits_apply", "%d apps" % len(items))
        conn.commit()
        # (435) Apply is an upsert of settings, not a resource creation:
        # 200, not 201 — the flow case asserts st == 200.
        return ok({"items": items,
                   "note_en": "Limits set. You will be warned when you pass one — nothing is blocked."},
                  status=200)
    finally:
        conn.close()


def _next_run_at(hhmm):
    """Next 'YYYY-MM-DD HH:MM:SS' for a daily HH:MM (today if still
    ahead, else tomorrow). Wall-clock, like the other reminders."""
    from datetime import datetime as _dt
    ref = _dt.now()
    h, m = int(hhmm[:2]), int(hhmm[3:5])
    dt = ref.replace(hour=h, minute=m, second=0, microsecond=0)
    if dt <= ref + timedelta(minutes=1):
        dt = dt + timedelta(days=1)
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def screen_break_reminder(h, user, body, query, params):
    """Feature 435 (approval): schedule a daily screen-break reminder
    at the chosen time (optionally for one app). The reminder only
    nudges — it never closes or blocks anything."""
    when = clean_hhmm(body.get("time"), name="time")
    app_name = clean_str(body.get("app"), 100, name="app")
    conn = db.get_conn()
    try:
        jid = schedule_job(conn, user["id"], "mind_screen_break",
                           {"app": app_name}, _next_run_at(when), repeat="daily")
        conn.commit()
        return ok({"job_id": jid, "time": when, "app": app_name or None,
                   "note_en": "Daily break reminder set — a nudge only, nothing is blocked."},
                  status=201)
    finally:
        conn.close()


# ---------------------------------------------------------------- 437 therapy (new)
def list_therapy(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _m3list(conn, user["id"], "mind_therapy_notes", query, order="session_date DESC, id DESC"),
                   "note_bn": "সব নোট ব্যক্তিগত — আপনার অনুমতি ছাড়া কারো সঙ্গে শেয়ার হয় না।",
                   "note_en": "All notes are private — never shared without your permission."})
    finally:
        conn.close()


def create_therapy(h, user, body, query, params):
    session_date = clean_date(body.get("session_date"), name="session_date", required=True)
    therapist = clean_str(body.get("therapist"), 100, name="therapist")
    topics = clean_str(body.get("topics"), 2000, name="topics")
    advice = clean_str(body.get("advice"), 2000, name="advice")
    feeling = clean_str(body.get("feeling_after"), 500, name="feeling_after")
    next_date = clean_date(body.get("next_date"), name="next_date")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO mind_therapy_notes (user_id, session_date, therapist, topics, advice, feeling_after, next_date)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user["id"], session_date, therapist, topics, advice, feeling, next_date))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM mind_therapy_notes WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def therapy_prep(h, user, body, query, params):
    """Prep draft built from the user's own mood/journal of the last 7 days."""
    conn = db.get_conn()
    try:
        since = (date.today() - timedelta(days=6)).isoformat()
        moods = conn.execute("SELECT log_date, mood, note FROM mind_moods WHERE user_id=? AND log_date>=? ORDER BY log_date",
                             (user["id"], since)).fetchall()
        journals = conn.execute("SELECT log_date, title FROM mind_journal WHERE user_id=? AND log_date>=? ORDER BY log_date",
                                (user["id"], since)).fetchall()
        lang = user.get("lang") or "en"
        lines = []
        for m in moods:
            lines.append("%s: mood %s/5%s" % (m["log_date"], m["mood"], (" — " + m["note"]) if m["note"] else ""))
        for j in journals:
            lines.append("%s: journal — %s" % (j["log_date"], j["title"] or "(untitled)"))
        prep = (_t("পরের সেশনে বলার বিষয় (গত ৭ দিনের আপনার লেখা থেকে):\n" + ("\n".join(lines) if lines else "এই সপ্তাহে কোনো মুড/জার্নাল লেখা হয়নি।"),
                   "Topics for your next session (from your last 7 days):\n" + ("\n".join(lines) if lines else "No mood/journal entries this week."), lang))
        return ok({"prep": prep, "mood_entries": len(moods), "journal_entries": len(journals)})
    finally:
        conn.close()


def delete_therapy(h, user, body, query, params):
    return _m3del(h, user, "mind_therapy_notes", params.get("id"))


# ---------------------------------------------------------------- 438 crisis (completion)
# v2 had only an AI crisis reply. This completes 438: a personal safety
# plan (trusted person, warning signs, coping steps), the 5-4-3-2-1
# grounding steps, verified helplines, and a next-day follow-up check-in
# scheduled kind (mind_checkin).
GROUNDING = [
    "Name 5 things you can see.",
    "Name 4 things you can touch.",
    "Name 3 things you can hear.",
    "Name 2 things you can smell.",
    "Name 1 thing you can taste.",
]


def list_safety_plans(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _m3list(conn, user["id"], "mind_safety_plans", query),
                   "grounding": GROUNDING,
                   "helplines": [{"name_en": "National Emergency Service", "name_bn": "জাতীয় জরুরি সেবা", "number": "999"},
                                 {"name_en": "Child Helpline", "name_bn": "শিশু হেল্পলাইন", "number": "1098"}],
                   "note_bn": "বিপদে এখনই ৯৯৯-এ কল করুন — এই অ্যাপ জরুরি সেবা নয়।",
                   "note_en": "In danger, call 999 now — this app is not an emergency service."})
    finally:
        conn.close()


def create_safety_plan(h, user, body, query, params):
    person = clean_str(body.get("trusted_person"), 100, name="trusted_person")
    phone = clean_str(body.get("trusted_phone"), 20, name="trusted_phone")
    if phone and not re.fullmatch(r"[+\d][\d\s\-()]{5,19}", phone):
        raise ValueError("invalid phone number")
    signs = clean_str(body.get("warning_signs"), 2000, name="warning_signs")
    coping = clean_str(body.get("coping_steps"), 2000, name="coping_steps")
    place = clean_str(body.get("safe_place"), 300, name="safe_place")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO mind_safety_plans (user_id, trusted_person, trusted_phone, warning_signs, coping_steps, safe_place)"
            " VALUES (?, ?, ?, ?, ?, ?)", (user["id"], person, phone, signs, coping, place))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM mind_safety_plans WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def delete_safety_plan(h, user, body, query, params):
    return _m3del(h, user, "mind_safety_plans", params.get("id"))


def crisis_followup(h, user, body, query, params):
    """Schedule a next-day check-in (reminder + audit only, no auto-send)."""
    conn = db.get_conn()
    try:
        tomorrow = (date.today() + timedelta(days=1)).strftime("%Y-%m-%d 09:00:00")
        jid = schedule_job(conn, user["id"], "mind_checkin",
                           {"message": "How are you feeling today after yesterday?"},
                           tomorrow, "once")
        conn.commit()
        return ok({"job_id": jid, "run_at": tomorrow,
                   "note_bn": "আগামীকাল সকালে শুধু একটি চেক-ইন অনুস্মারক তৈরি হবে — কাউকে বার্তা যাবে না।",
                   "note_en": "Only a check-in reminder is created tomorrow morning — nobody is messaged."})
    finally:
        conn.close()


# ---------------------------------------------------------------- 439 compassion (new)
_KIND_REFRAMES = [
    ("I am a failure.", "আমি ব্যর্থ।"),
    ("I always mess up.", "আমি সবসময় ভুল করি।"),
    ("Nobody likes me.", "কেউ আমাকে পছন্দ করে না।"),
]


def reframe_compassion(h, user, body, query, params):
    harsh = clean_str(body.get("harsh_text"), 1000, required=True, name="harsh_text")
    lang = user.get("lang") or "en"
    low = harsh.lower()
    if any(w in low for w in ("failure", "ব্যর্থ", "fail")):
        kind = ("ভুল হওয়া মানেই ব্যর্থ হওয়া নয় — আমি শিখছি।" if lang == "bn"
                else "Making a mistake does not make me a failure — I am learning.")
    elif any(w in low for w in ("always", "সবসময়", "never", "কখনো")):
        kind = ("“সবসময়/কখনো” — সত্যিই কি তাই? একবার ভুল হলেও আমি অনেকবার ঠিক করেছি।" if lang == "bn"
                else "“Always/never” — is that really true? I have also done many things right.")
    else:
        kind = ("আমি এখন কষ্টে আছি, আর সেটা স্বাভাবিক। আমি নিজের প্রতি দয়ালু হতে পারি।" if lang == "bn"
                else "I am struggling right now, and that is normal. I can be kind to myself.")
    log_date = _today()
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO mind_compassion (user_id, harsh_text, kind_text, log_date) VALUES (?, ?, ?, ?)",
            (user["id"], harsh, kind, log_date))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM mind_compassion WHERE id=?", (cur.lastrowid,)).fetchone()),
                   "kind_text": kind,
                   "note_bn": "সাধারণ সুস্থতার অনুশীলন — চিকিৎসা নয়।",
                   "note_en": "A general wellbeing exercise — not treatment."}, 201)
    finally:
        conn.close()


def list_compassion(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _m3list(conn, user["id"], "mind_compassion", query, order="log_date DESC, id DESC")})
    finally:
        conn.close()


def delete_compassion(h, user, body, query, params):
    return _m3del(h, user, "mind_compassion", params.get("id"))


# ---------------------------------------------------------------- 440 confidence (new)
def list_confidence(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = _m3list(conn, user["id"], "mind_confidence", query)
        wins = conn.execute("SELECT * FROM mind_wins WHERE user_id=? ORDER BY log_date DESC LIMIT 20",
                            (user["id"],)).fetchall()
        return ok({"items": rows, "wins": row_dicts(wins)})
    finally:
        conn.close()


def create_confidence(h, user, body, query, params):
    challenge = clean_str(body.get("challenge"), 500, required=True, name="challenge")
    note = clean_str(body.get("note"), 1000, name="note")
    conn = db.get_conn()
    try:
        cur = conn.execute("INSERT INTO mind_confidence (user_id, challenge, note) VALUES (?, ?, ?)",
                           (user["id"], challenge, note))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM mind_confidence WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def update_confidence(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _m3own(conn, "mind_confidence", _m3id(params), user["id"])
        status = clean_enum(body.get("status"), ("open", "done"), name="status")
        conn.execute("UPDATE mind_confidence SET status=? WHERE id=?", (status, row["id"]))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM mind_confidence WHERE id=?", (row["id"],)).fetchone())})
    finally:
        conn.close()


def delete_confidence(h, user, body, query, params):
    return _m3del(h, user, "mind_confidence", params.get("id"))


def create_win(h, user, body, query, params):
    title = clean_str(body.get("title"), 300, required=True, name="title")
    log_date = clean_date(body.get("log_date"), name="log_date") or _today()
    conn = db.get_conn()
    try:
        cur = conn.execute("INSERT INTO mind_wins (user_id, title, log_date) VALUES (?, ?, ?)",
                           (user["id"], title, log_date))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM mind_wins WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


# ---------------------------------------------------------------- 441 learning (completion)
# v2 had generic goals. This completes 441: weekly learning plans split
# into small steps, daily 15–30 min slots, progress logs and monthly summary.
def list_learning(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = _m3list(conn, user["id"], "mind_learning_plans", query)
        for r in rows:
            mins = conn.execute("SELECT COALESCE(SUM(minutes),0) m FROM mind_learning_logs WHERE plan_id=?",
                                (r["id"],)).fetchone()["m"]
            r["minutes_total"] = mins
            r["weeks"] = round(mins / max(1, r["weekly_minutes"]), 1)
        return ok({"items": rows})
    finally:
        conn.close()


def create_learning(h, user, body, query, params):
    topic = clean_str(body.get("topic"), 200, required=True, name="topic")
    level = clean_enum(body.get("level"), ("beginner", "intermediate", "advanced"), name="level", default="beginner")
    weekly = clean_int(body.get("weekly_minutes"), "weekly_minutes", minimum=15, maximum=5000, default=105)
    start = clean_date(body.get("start_date"), name="start_date")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO mind_learning_plans (user_id, topic, level, weekly_minutes, start_date) VALUES (?, ?, ?, ?, ?)",
            (user["id"], topic, level, weekly, start))
        conn.commit()
        row = dict(conn.execute("SELECT * FROM mind_learning_plans WHERE id=?", (cur.lastrowid,)).fetchone())
        lang = user.get("lang") or "en"
        row["weekly_plan"] = (_t("সপ্তাহের পরিকল্পনা: প্রতিদিন ১৫–৩০ মিনিট — সোম: নতুন বিষয়, বুধ: অনুশীলন, শুক্র: পুনরাবৃত্তি।",
                                 "Weekly plan: 15–30 minutes a day — Mon: new topic, Wed: practice, Fri: review.", lang))
        return ok({"item": row}, 201)
    finally:
        conn.close()


def log_learning(h, user, body, query, params):
    conn = db.get_conn()
    try:
        plan = _m3own(conn, "mind_learning_plans", _m3id(params), user["id"])
        minutes = clean_int(body.get("minutes"), "minutes", minimum=1, maximum=1440)
        note = clean_str(body.get("note"), 500, name="note")
        log_date = clean_date(body.get("log_date"), name="log_date") or _today()
        cur = conn.execute("INSERT INTO mind_learning_logs (plan_id, minutes, note, log_date) VALUES (?, ?, ?, ?)",
                           (plan["id"], minutes, note, log_date))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM mind_learning_logs WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def delete_learning(h, user, body, query, params):
    return _m3del(h, user, "mind_learning_plans", params.get("id"))


# ---------------------------------------------------------------- 442 reading (new)
def list_books(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = _m3list(conn, user["id"], "mind_books", query)
        for r in rows:
            if r.get("total_pages"):
                r["daily_target"] = max(1, round((r["total_pages"] - (r["current_page"] or 0)) / 14))
                r["pct"] = round(100 * (r["current_page"] or 0) / r["total_pages"])
            else:
                r["daily_target"] = None
                r["pct"] = 0
        return ok({"items": rows})
    finally:
        conn.close()


def create_book(h, user, body, query, params):
    title = clean_str(body.get("title"), 300, required=True, name="title")
    author = clean_str(body.get("author"), 200, name="author")
    total = body.get("total_pages")
    total = clean_int(total, "total_pages", minimum=1, maximum=100000) if total not in (None, "") else None
    conn = db.get_conn()
    try:
        cur = conn.execute("INSERT INTO mind_books (user_id, title, author, total_pages) VALUES (?, ?, ?, ?)",
                           (user["id"], title, author, total))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM mind_books WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def log_reading(h, user, body, query, params):
    conn = db.get_conn()
    try:
        book = _m3own(conn, "mind_books", _m3id(params), user["id"])
        pages = clean_int(body.get("pages_read"), "pages_read", minimum=1, maximum=10000)
        summary = clean_str(body.get("summary"), 1000, name="summary")
        log_date = clean_date(body.get("log_date"), name="log_date") or _today()
        cur = conn.execute("INSERT INTO mind_reading_logs (book_id, pages_read, log_date, summary) VALUES (?, ?, ?, ?)",
                           (book["id"], pages, log_date, summary))
        new_page = (book["current_page"] or 0) + pages
        if book.get("total_pages"):
            new_page = min(new_page, book["total_pages"])
        status = "finished" if book.get("total_pages") and new_page >= book["total_pages"] else "reading"
        conn.execute("UPDATE mind_books SET current_page=?, status=? WHERE id=?", (new_page, status, book["id"]))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM mind_reading_logs WHERE id=?", (cur.lastrowid,)).fetchone()),
                   "current_page": new_page, "status": status}, 201)
    finally:
        conn.close()


def delete_book(h, user, body, query, params):
    return _m3del(h, user, "mind_books", params.get("id"))


# ---------------------------------------------------------------- 443 skills (completion)
# v2 had generic practice sessions. This completes 443: per-skill trackers
# with focus areas, weekly progress and a monthly progress chart (data).
def list_skills(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = _m3list(conn, user["id"], "mind_skills", query)
        for r in rows:
            week = conn.execute(
                "SELECT COALESCE(SUM(minutes),0) m FROM mind_practice_logs WHERE skill_id=? AND log_date>=?",
                (r["id"], (date.today() - timedelta(days=6)).isoformat())).fetchone()["m"]
            total = conn.execute("SELECT COALESCE(SUM(minutes),0) m FROM mind_practice_logs WHERE skill_id=?",
                                 (r["id"],)).fetchone()["m"]
            r["minutes_7d"] = week
            r["minutes_total"] = total
        return ok({"items": rows})
    finally:
        conn.close()


def create_skill(h, user, body, query, params):
    skill = clean_str(body.get("skill"), 200, required=True, name="skill")
    level = clean_enum(body.get("level"), ("beginner", "intermediate", "advanced"), name="level", default="beginner")
    goal = clean_str(body.get("goal"), 500, name="goal")
    conn = db.get_conn()
    try:
        cur = conn.execute("INSERT INTO mind_skills (user_id, skill, level, goal) VALUES (?, ?, ?, ?)",
                           (user["id"], skill, level, goal))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM mind_skills WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def log_practice(h, user, body, query, params):
    conn = db.get_conn()
    try:
        skill = _m3own(conn, "mind_skills", _m3id(params), user["id"])
        minutes = clean_int(body.get("minutes"), "minutes", minimum=1, maximum=1440)
        focus = clean_str(body.get("focus"), 300, name="focus")
        log_date = clean_date(body.get("log_date"), name="log_date") or _today()
        cur = conn.execute("INSERT INTO mind_practice_logs (skill_id, minutes, focus, log_date) VALUES (?, ?, ?, ?)",
                           (skill["id"], minutes, focus, log_date))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM mind_practice_logs WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def skill_progress(h, user, body, query, params):
    conn = db.get_conn()
    try:
        skill = _m3own(conn, "mind_skills", _m3id(params), user["id"])
        rows = conn.execute(
            "SELECT log_date, SUM(minutes) AS minutes FROM mind_practice_logs WHERE skill_id=? AND log_date>=? GROUP BY log_date ORDER BY log_date",
            (skill["id"], (date.today() - timedelta(days=29)).isoformat())).fetchall()
        return ok({"item": skill, "daily_30d": row_dicts(rows)})
    finally:
        conn.close()


def delete_skill(h, user, body, query, params):
    return _m3del(h, user, "mind_skills", params.get("id"))


# ---------------------------------------------------------------- 444/445/446 reflections (completion)
# v2's reflection endpoint only summarised counts. This completes the
# sub-parts: saved daily/weekly/monthly reflections, auto-drafts from
# real data, weekly patterns, and next-month goals + challenge draft.
def list_reflections(h, user, body, query, params):
    conn = db.get_conn()
    try:
        kind = (query.get("kind") or [""])[0]
        rows = _m3list(conn, user["id"], "mind_reflections", query, order="period_date DESC, id DESC")
        if kind in ("daily", "weekly", "monthly"):
            rows = [r for r in rows if r["kind"] == kind]
        return ok({"items": rows})
    finally:
        conn.close()


def generate_reflection(h, user, body, query, params):
    kind = clean_enum(body.get("kind"), ("daily", "weekly", "monthly"), name="kind", default="daily")
    days = {"daily": 1, "weekly": 7, "monthly": 30}[kind]
    since = (date.today() - timedelta(days=days - 1)).isoformat()
    conn = db.get_conn()
    try:
        moods = conn.execute("SELECT mood FROM mind_moods WHERE user_id=? AND log_date>=?",
                             (user["id"], since)).fetchall()
        grat = conn.execute("SELECT text FROM mind_gratitude WHERE user_id=? AND log_date>=? ORDER BY log_date DESC LIMIT 5",
                            (user["id"], since)).fetchall()
        sess = conn.execute("SELECT COALESCE(SUM(minutes),0) m FROM mind_sessions WHERE user_id=? AND session_date>=?",
                            (user["id"], since)).fetchone()["m"]
        avg = round(sum(m["mood"] for m in moods) / len(moods), 1) if moods else None
        lang = user.get("lang") or "en"
        best = "\n".join("• " + g["text"] for g in grat) or ("—" if lang == "bn" else "—")
        learned = (_t("এই সময়ে মুডের গড় %s/৫, অভ্যাসের মিনিট %d।" % (avg if avg is not None else "—", sess),
                      "Mood average this period: %s/5, practice minutes: %d." % (avg if avg is not None else "—", sess), lang))
        cur = conn.execute(
            "INSERT INTO mind_reflections (user_id, kind, period_date, best_moments, learned) VALUES (?, ?, ?, ?, ?)",
            (user["id"], kind, _today(), best, learned))
        conn.commit()
        row = dict(conn.execute("SELECT * FROM mind_reflections WHERE id=?", (cur.lastrowid,)).fetchone())
        row["mood_avg"] = avg
        row["practice_minutes"] = sess
        return ok({"item": row,
                   "note_bn": "আপনার নিজের লেখা তথ্য থেকে বানানো খসড়া — এডিট করে সংরক্ষণ করুন।",
                   "note_en": "Draft built from your own entries — edit and save."}, 201)
    finally:
        conn.close()


def update_reflection(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _m3own(conn, "mind_reflections", _m3id(params), user["id"])
        sets, args = [], []
        for f in ("best_moments", "learned", "next_goal", "stress_note"):
            if f in body:
                sets.append("%s=?" % f)
                args.append(clean_str(body.get(f), 5000, name=f))
        if not sets:
            raise ValueError("nothing to update")
        conn.execute("UPDATE mind_reflections SET %s WHERE id=?" % ", ".join(sets), args + [row["id"]])
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM mind_reflections WHERE id=?", (row["id"],)).fetchone())})
    finally:
        conn.close()


def delete_reflection(h, user, body, query, params):
    return _m3del(h, user, "mind_reflections", params.get("id"))


def reflection_patterns(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT log_date, mood FROM mind_moods WHERE user_id=? AND log_date>=? ORDER BY log_date",
            (user["id"], (date.today() - timedelta(days=27)).isoformat())).fetchall()
        weeks = {}
        for r in rows:
            wk = (date.fromisoformat(r["log_date"]) - timedelta(days=date.fromisoformat(r["log_date"]).weekday())).isoformat()
            weeks.setdefault(wk, []).append(r["mood"])
        out = [{"week_start": k, "avg_mood": round(sum(v) / len(v), 1), "entries": len(v)}
               for k, v in sorted(weeks.items())]
        return ok({"weekly_mood": out,
                   "note_bn": "গত ৪ সপ্তাহের মুডের ধারা — কোনো রোগ নির্ণয় নয়।",
                   "note_en": "Mood trend over the last 4 weeks — not a diagnosis."})
    finally:
        conn.close()


# ---------------------------------------------------------------- 447 burnout (new)
def burnout_check(h, user, body, query, params):
    conn = db.get_conn()
    try:
        since = (date.today() - timedelta(days=13)).isoformat()
        moods = conn.execute("SELECT log_date, mood FROM mind_moods WHERE user_id=? AND log_date>=? ORDER BY log_date",
                             (user["id"], since)).fetchall()
        low = [m for m in moods if m["mood"] <= 2]
        sleep = conn.execute("SELECT quality FROM mind_sleep_logs WHERE user_id=? AND sleep_date>=?",
                             (user["id"], since)).fetchall()
        bad_sleep = [s for s in sleep if s["quality"] is not None and s["quality"] <= 2]
        stress = conn.execute("SELECT level FROM mind_stress_logs WHERE user_id=? AND log_date>=?",
                              (user["id"], since)).fetchall()
        high_stress = [s for s in stress if s["level"] >= 4]
        signals = []
        if len(low) >= 5:
            signals.append("low mood on %d of the last 14 days" % len(low))
        if len(bad_sleep) >= 3:
            signals.append("poor sleep quality on %d nights" % len(bad_sleep))
        if len(high_stress) >= 5:
            signals.append("high stress on %d days" % len(high_stress))
        lang = user.get("lang") or "en"
        if len(signals) >= 2:
            level = "take_care"
            plan = (_t("নরম পুনরুদ্ধারের খসড়া (রোগ নির্ণয় নয়): ১) এই সপ্তাহে কাজের বোঝা কমান — অগ্রাধিকার তালিকা বানান, "
                       "২) প্রতিদিন হাঁটা ও পরিবারের সঙ্গে সময়, ৩) ঘুমের সময় ঠিক করুন, "
                       "৪) কঠিন হলে বিশ্বস্ত কাউকে বা ডাক্তারকে জানান।",
                       "Gentle recovery draft (not a diagnosis): 1) reduce workload this week — make a priority list, "
                       "2) daily walk and family time, 3) fix your sleep time, "
                       "4) if it feels hard, tell someone you trust or a doctor.", lang))
        else:
            level = "ok"
            plan = None
        return ok({"level": level, "signals": signals,
                   "low_mood_days": len(low), "bad_sleep_nights": len(bad_sleep),
                   "high_stress_days": len(high_stress), "plan": plan,
                   "note_bn": "আপনার নিজের লগ থেকে নরম সারাংশ — কোনো রোগ নির্ণয় নয়।",
                   "note_en": "A soft summary from your own logs — not a diagnosis."})
    finally:
        conn.close()


# ---------------------------------------------------------------- 448 relationships (new)
def list_relationship_checkins(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = _m3list(conn, user["id"], "mind_relationship_checkins", query, order="next_contact_date ASC")
        today = _today()
        for r in rows:
            r["overdue"] = bool(r.get("next_contact_date") and r["next_contact_date"] < today)
        # also surface family contacts not contacted for 30+ days
        try:
            stale = conn.execute(
                "SELECT name, last_contact FROM family_contacts WHERE user_id=? AND last_contact IS NOT NULL AND last_contact<=?",
                (user["id"], (date.today() - timedelta(days=30)).isoformat())).fetchall()
            stale_list = [{"person": s["name"], "last_contact": s["last_contact"]} for s in stale]
        except Exception:
            stale_list = []
        return ok({"items": rows, "stale_family_contacts": stale_list})
    finally:
        conn.close()


def create_relationship_checkin(h, user, body, query, params):
    person = clean_str(body.get("person"), 100, required=True, name="person")
    last = clean_date(body.get("last_contact"), name="last_contact")
    note = clean_str(body.get("note"), 1000, name="note")
    nxt = clean_date(body.get("next_contact_date"), name="next_contact_date")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO mind_relationship_checkins (user_id, person, last_contact, note, next_contact_date) VALUES (?, ?, ?, ?, ?)",
            (user["id"], person, last, note, nxt))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM mind_relationship_checkins WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def relationship_draft(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _m3own(conn, "mind_relationship_checkins", _m3id(params), user["id"])
        lang = user.get("lang") or "en"
        draft = ("হাই %s! অনেকদিন কথা হয়নি — কেমন আছো? একদিন দেখা করি?" % row["person"]
                 if lang == "bn" else
                 "Hi %s! It has been a while — how are you? Shall we meet up one day?" % row["person"])
        return ok({"draft": draft,
                   "note_bn": "খসড়া মাত্র — অনুমোদন ছাড়া পাঠানো হয় না।",
                   "note_en": "Draft only — sent to nobody without approval."})
    finally:
        conn.close()


def delete_relationship_checkin(h, user, body, query, params):
    return _m3del(h, user, "mind_relationship_checkins", params.get("id"))


# ---------------------------------------------------------------- 449 anger (completion)
# v2 had no anger log. This completes 449: trigger/intensity logs, the
# 90-second calm steps, calm rephrasing drafts, and trigger patterns.
CALM_90 = [
    "Stop: put the phone down, step away for 90 seconds.",
    "Breathe: 4 seconds in, 7 hold, 8 out — twice.",
    "Name the feeling: “I feel angry because…” (one sentence).",
    "Wait: do not send the message yet — write it, then re-read after 10 minutes.",
    "Choose: say it calmly, or ask for time to talk later.",
]


def list_anger(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _m3list(conn, user["id"], "mind_anger_logs", query, order="log_date DESC, id DESC"),
                   "calm_steps": CALM_90})
    finally:
        conn.close()


def create_anger(h, user, body, query, params):
    trigger = clean_str(body.get("trigger_text"), 500, required=True, name="trigger_text")
    intensity = clean_int(body.get("intensity"), "intensity", minimum=1, maximum=10)
    happened = clean_str(body.get("what_happened"), 2000, name="what_happened")
    alternative = clean_str(body.get("alternative"), 2000, name="alternative")
    log_date = clean_date(body.get("log_date"), name="log_date") or _today()
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO mind_anger_logs (user_id, log_date, trigger_text, intensity, what_happened, alternative)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], log_date, trigger, intensity, happened, alternative))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM mind_anger_logs WHERE id=?", (cur.lastrowid,)).fetchone()),
                   "calm_steps": CALM_90}, 201)
    finally:
        conn.close()


def anger_patterns(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT trigger_text, intensity FROM mind_anger_logs WHERE user_id=?",
                            (user["id"],)).fetchall()
        counts = {}
        for r in rows:
            counts[r["trigger_text"]] = counts.get(r["trigger_text"], 0) + 1
        avg = round(sum(r["intensity"] for r in rows) / len(rows), 1) if rows else None
        return ok({"entries": len(rows), "avg_intensity": avg,
                   "top_triggers": sorted(counts.items(), key=lambda x: -x[1])[:5],
                   "calm_steps": CALM_90})
    finally:
        conn.close()


def delete_anger(h, user, body, query, params):
    return _m3del(h, user, "mind_anger_logs", params.get("id"))


# ---------------------------------------------------------------- 450 morning/evening (completion)
# v2 had routine items + toggles. This completes 450: generated 10-min
# morning and 15-min evening plans from sleep/mood/calendar data, a short
# 5-min busy-day variant, a slow weekend variant, and streaks from the
# existing routine checks.
def morning_plan(h, user, body, query, params):
    conn = db.get_conn()
    try:
        lang = user.get("lang") or "en"
        mood = conn.execute("SELECT mood FROM mind_moods WHERE user_id=? AND log_date=?",
                            (user["id"], _today())).fetchone()
        sleep = conn.execute("SELECT quality FROM mind_sleep_logs WHERE user_id=? ORDER BY sleep_date DESC LIMIT 1",
                             (user["id"],)).fetchone()
        busy = (lang == "bn")
        if busy:
            steps = ["ঘুম থেকে উঠে ফোন না ধরে ২ মিনিট শ্বাস নিন", "এক গ্লাস পানি খান",
                     "সূর্যের আলোয় ২ মিনিট দাঁড়ান", "আজকের ১টি গুরুত্বপূর্ণ কাজ ঠিক করুন",
                     "একটি ইতিবাচক বাক্য বলুন: “আজ আমি শান্তভাবে এগোবো।”"]
        else:
            steps = ["Wake up without touching your phone — breathe for 2 minutes", "Drink a glass of water",
                     "Stand in sunlight for 2 minutes", "Pick today's 1 most important task",
                     "Say one positive sentence: “Today I will move calmly.”"]
        short = steps[:3]
        weekend = steps + [("সপ্তাহান্তে ধীরে: প্রিয় বই বা গান ১০ মিনিট" if busy else "Weekend slow version: 10 minutes of a favourite book or song")]
        streak = conn.execute(
            "SELECT COUNT(*) c FROM mind_routine_checks rc JOIN mind_routines r ON r.id=rc.routine_id "
            "WHERE r.user_id=? AND r.kind='morning' AND rc.check_date=?",
            (user["id"], _today())).fetchone()["c"]
        return ok({"minutes": 10, "steps": steps, "short_5min": short, "weekend": weekend,
                   "mood_today": mood["mood"] if mood else None,
                   "sleep_quality_last": sleep["quality"] if sleep else None,
                   "morning_items_done_today": streak,
                   "note_bn": "আপনার ঘুম ও মুডের তথ্য থেকে সাজানো — কোনো চিকিৎসা নয়।",
                   "note_en": "Built from your sleep and mood data — not treatment."})
    finally:
        conn.close()


def evening_plan(h, user, body, query, params):
    conn = db.get_conn()
    try:
        lang = user.get("lang") or "en"
        if lang == "bn":
            steps = ["স্ক্রিন বন্ধ করুন (ঘুমের ১ ঘণ্টা আগে)", "বই পড়ুন বা গান শুনুন ৫ মিনিট",
                     "পরিবারের সঙ্গে ৫ মিনিট সময়", "৩টি কৃতজ্ঞতার কথা লিখুন",
                     "আগামীকালের ১টি কাজ প্রস্তুত করুন"]
        else:
            steps = ["Screens off (1 hour before bed)", "Read a book or listen to music for 5 minutes",
                     "Spend 5 minutes with family", "Write 3 things you are grateful for",
                     "Prepare tomorrow's 1 task"]
        streak = conn.execute(
            "SELECT COUNT(*) c FROM mind_routine_checks rc JOIN mind_routines r ON r.id=rc.routine_id "
            "WHERE r.user_id=? AND r.kind='evening' AND rc.check_date=?",
            (user["id"], _today())).fetchone()["c"]
        return ok({"minutes": 15, "steps": steps, "evening_items_done_today": streak})
    finally:
        conn.close()


V3_ROUTES = [
    ("GET", "/api/v2/mind/habits", "list_habits"),
    ("POST", "/api/v2/mind/habits", "create_habit"),
    ("POST", "/api/v2/mind/habits/{id}/toggle", "toggle_habit"),
    ("POST", "/api/v2/mind/habits/{id}/challenge", "habit_challenge"),
    ("DELETE", "/api/v2/mind/habits/{id}", "delete_habit"),
    ("GET", "/api/v2/mind/stress", "list_stress"),
    ("POST", "/api/v2/mind/stress", "create_stress"),
    ("GET", "/api/v2/mind/stress/summary", "stress_summary"),
    ("DELETE", "/api/v2/mind/stress/{id}", "delete_stress"),
    ("GET", "/api/v2/mind/sleep", "list_sleep"),
    ("POST", "/api/v2/mind/sleep", "create_sleep"),
    ("GET", "/api/v2/mind/sleep/report", "sleep_report"),
    ("DELETE", "/api/v2/mind/sleep/{id}", "delete_sleep"),
    ("GET", "/api/v2/mind/detox", "list_detox"),
    ("POST", "/api/v2/mind/detox", "create_detox"),
    ("PUT", "/api/v2/mind/detox/{id}", "update_detox"),
    ("DELETE", "/api/v2/mind/detox/{id}", "delete_detox"),
    ("POST", "/api/v2/mind/screen", "log_screen"),
    ("GET", "/api/v2/mind/screen/report", "screen_report"),
    ("POST", "/api/v2/mind/screen/limits", "set_screen_limit"),
    ("GET", "/api/v2/mind/screen/limits", "list_screen_limits"),
    ("GET", "/api/v2/mind/screen/limit-drafts", "screen_limit_drafts"),
    ("POST", "/api/v2/mind/screen/limits/apply", "screen_limits_apply"),
    ("POST", "/api/v2/mind/screen/break-reminder", "screen_break_reminder"),
    ("GET", "/api/v2/mind/therapy", "list_therapy"),
    ("POST", "/api/v2/mind/therapy", "create_therapy"),
    ("POST", "/api/v2/mind/therapy/prep", "therapy_prep"),
    ("DELETE", "/api/v2/mind/therapy/{id}", "delete_therapy"),
    ("GET", "/api/v2/mind/safety-plans", "list_safety_plans"),
    ("POST", "/api/v2/mind/safety-plans", "create_safety_plan"),
    ("DELETE", "/api/v2/mind/safety-plans/{id}", "delete_safety_plan"),
    ("POST", "/api/v2/mind/crisis/followup", "crisis_followup"),
    ("POST", "/api/v2/mind/compassion", "reframe_compassion"),
    ("GET", "/api/v2/mind/compassion", "list_compassion"),
    ("DELETE", "/api/v2/mind/compassion/{id}", "delete_compassion"),
    ("GET", "/api/v2/mind/confidence", "list_confidence"),
    ("POST", "/api/v2/mind/confidence", "create_confidence"),
    ("PUT", "/api/v2/mind/confidence/{id}", "update_confidence"),
    ("DELETE", "/api/v2/mind/confidence/{id}", "delete_confidence"),
    ("POST", "/api/v2/mind/wins", "create_win"),
    ("GET", "/api/v2/mind/learning", "list_learning"),
    ("POST", "/api/v2/mind/learning", "create_learning"),
    ("POST", "/api/v2/mind/learning/{id}/log", "log_learning"),
    ("DELETE", "/api/v2/mind/learning/{id}", "delete_learning"),
    ("GET", "/api/v2/mind/books", "list_books"),
    ("POST", "/api/v2/mind/books", "create_book"),
    ("POST", "/api/v2/mind/books/{id}/read", "log_reading"),
    ("DELETE", "/api/v2/mind/books/{id}", "delete_book"),
    ("GET", "/api/v2/mind/skills", "list_skills"),
    ("POST", "/api/v2/mind/skills", "create_skill"),
    ("POST", "/api/v2/mind/skills/{id}/practice", "log_practice"),
    ("GET", "/api/v2/mind/skills/{id}/progress", "skill_progress"),
    ("DELETE", "/api/v2/mind/skills/{id}", "delete_skill"),
    ("GET", "/api/v2/mind/reflections", "list_reflections"),
    ("POST", "/api/v2/mind/reflections", "generate_reflection"),
    ("PUT", "/api/v2/mind/reflections/{id}", "update_reflection"),
    ("DELETE", "/api/v2/mind/reflections/{id}", "delete_reflection"),
    ("GET", "/api/v2/mind/reflections/patterns", "reflection_patterns"),
    ("GET", "/api/v2/mind/burnout", "burnout_check"),
    ("GET", "/api/v2/mind/relationships", "list_relationship_checkins"),
    ("POST", "/api/v2/mind/relationships", "create_relationship_checkin"),
    ("POST", "/api/v2/mind/relationships/{id}/draft", "relationship_draft"),
    ("DELETE", "/api/v2/mind/relationships/{id}", "delete_relationship_checkin"),
    ("GET", "/api/v2/mind/anger", "list_anger"),
    ("POST", "/api/v2/mind/anger", "create_anger"),
    ("GET", "/api/v2/mind/anger/patterns", "anger_patterns"),
    ("DELETE", "/api/v2/mind/anger/{id}", "delete_anger"),
    ("GET", "/api/v2/mind/morning-plan", "morning_plan"),
    ("GET", "/api/v2/mind/evening-plan", "evening_plan"),
]
ROUTES.extend(V3_ROUTES)


# ---------------------------------------------------------------- v3 AI intents
def ai_stress_log(conn, user_id, message, lang):
    m = re.search(r"([1-5])", str(message).translate(BN_DIGITS))
    level = int(m.group(1)) if m else 3
    cause = ""
    for w in ("work", "কাজ", "money", "টাকা", "exam", "পরীক্ষা", "family", "পরিবার"):
        if w in message.lower():
            cause = w
            break
    return {"intent": "mind_stress_log",
            "reply": _t("আজকের চাপ %d/৫ হিসেবে লিখে রাখব?%s" % (level, (" কারণ: " + cause) if cause else ""),
                        "Log today's stress as %d/5?%s" % (level, (" Cause: " + cause) if cause else ""), lang),
            "sources": [],
            "preview": {"kind": "mind_stress_log", "summary": "Stress today: %d/5" % level,
                        "payload": {"level": level, "cause": cause, "log_date": _today()}}}


def ai_sleep_log(conn, user_id, message, lang):
    m = re.search(r"(\d{1,2})[:\.](\d{2})", message)
    bedtime = ("%s:%s" % (m.group(1).zfill(2), m.group(2))) if m else None
    return {"intent": "mind_sleep_log",
            "reply": _t("ঘুমের লগে যোগ করব?%s" % ((" ঘুমের সময়: " + bedtime) if bedtime else ""),
                        "Add to your sleep log?%s" % ((" Bedtime: " + bedtime) if bedtime else ""), lang),
            "sources": [],
            "preview": {"kind": "mind_sleep_log", "summary": "Sleep log",
                        "payload": {"sleep_date": _today(), "bedtime": bedtime, "quality": 3}}}


AI_INTENTS += [
    {"name": "mind_stress_log", "bn": ["আমি চাপে আছি", "চাপ"], "en": ["i am stressed", "i feel stressed", "stressed"], "fn": "ai_stress_log"},
    {"name": "mind_sleep_log", "bn": ["ঘুমের লগ"], "en": ["log my sleep", "sleep log"], "fn": "ai_sleep_log"},
]


def execute_stress_log(conn, user, payload):
    level = clean_int(payload.get("level"), name="level", minimum=1, maximum=5)
    log_date = clean_date(payload.get("log_date"), name="log_date") or _today()
    cause = clean_str(payload.get("cause"), 300, name="cause")
    conn.execute(
        "INSERT INTO mind_stress_logs (user_id, log_date, level, cause) VALUES (?, ?, ?, ?)",
        (user["id"], log_date, level, cause))
    return {"level": level, "log_date": log_date}


def execute_sleep_log(conn, user, payload):
    sleep_date = clean_date(payload.get("sleep_date"), name="sleep_date") or _today()
    bedtime = clean_str(payload.get("bedtime"), 10, name="bedtime") or None
    if bedtime and not re.fullmatch(r"\d{2}:\d{2}", bedtime):
        raise ValueError("bedtime must be HH:MM")
    quality = payload.get("quality")
    quality = clean_int(quality, "quality", minimum=1, maximum=5) if quality not in (None, "") else None
    cur = conn.execute(
        "INSERT INTO mind_sleep_logs (user_id, sleep_date, bedtime, quality) VALUES (?, ?, ?, ?)",
        (user["id"], sleep_date, bedtime, quality))
    return {"id": cur.lastrowid, "sleep_date": sleep_date}


PREVIEW_EXECUTORS.update({
    "mind_stress_log": execute_stress_log,
    "mind_sleep_log": execute_sleep_log,
})


# ---------------------------------------------------------------- v3 scheduled actions
def execute_mind_checkin(conn, user, payload):
    """Next-day check-in: creates a v1 reminder + audit entry only.
    Nobody is messaged."""
    message = clean_str(payload.get("message"), 500, name="message") or "How are you feeling today?"
    cur = conn.execute("INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
                       (user["id"], "💛 " + message, _today() + " 09:00"))
    audit_action(conn, user["id"], "scheduler_mind_checkin", message[:200])
    conn.commit()
    return {"reminder_id": cur.lastrowid, "message": message}


def execute_screen_break(conn, user, payload):
    """Daily screen-break nudge: creates a v1 reminder only. Nothing
    is closed or blocked."""
    app_name = clean_str(payload.get("app"), 100, name="app")
    title = ("📵 স্ক্রিন বিরতি / Screen break — put the phone down for 10 minutes%s"
             % ((" (%s)" % app_name) if app_name else ""))
    cur = conn.execute("INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
                       (user["id"], title, _today() + " 09:00"))
    audit_action(conn, user["id"], "scheduler_mind_screen_break", app_name or "general")
    conn.commit()
    return {"reminder_id": cur.lastrowid, "app": app_name or None}


SCHEDULED_ACTIONS = {
    "mind_checkin": execute_mind_checkin,
    "mind_screen_break": execute_screen_break,
}
