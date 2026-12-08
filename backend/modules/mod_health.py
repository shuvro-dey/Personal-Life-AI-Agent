"""Health logs, BMI, medicines, workouts, period tracker, goals. Category 5, features 101,103,105,106,107,108,109,114,118,120,123,125.

General information only — never a diagnosis. Every health value is
user-entered and labelled as such. Period predictions are estimates.
Health data is never shared with other users and never included in
exports unless the user asks (v1 export does not include v2 tables).
"""
import json
import re
from datetime import date, datetime, timedelta

import db
from modules._common import (
    ok, err, clean_str, clean_int, clean_float, clean_date, clean_enum, clean_hhmm,
    page_params, own_row, audit_action, row_dicts,
)

META = {
    "slug": "health",
    "title_bn": "স্বাস্থ্য", "title_en": "Health",
    "group_bn": "স্বাস্থ্য ও সুস্থতা", "group_en": "Health & Wellness",
    "icon": "♥",
    "features": [101, 103, 105, 106, 107, 108, 109, 114, 118, 120, 123, 125],
}

NOT_MEDICAL_BN = "এটি সাধারণ তথ্য, চিকিৎসা পরামর্শ নয়। অসুস্থ বোধ করলে ডাক্তার দেখান।"
NOT_MEDICAL_EN = "General information only, not medical advice. See a doctor if you feel unwell."

TABLES = [
    """CREATE TABLE IF NOT EXISTS health_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        kind TEXT NOT NULL,
        value REAL NOT NULL,
        value2 REAL,
        log_date TEXT NOT NULL,
        note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS health_steps_goals (
        user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
        daily_goal INTEGER NOT NULL,
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS health_profile (
        user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
        height_cm REAL,
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS health_medicines (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL,
        dose TEXT NOT NULL DEFAULT '',
        times_per_day INTEGER NOT NULL DEFAULT 1,
        times TEXT NOT NULL DEFAULT '',
        reminder_ids TEXT NOT NULL DEFAULT '[]',
        active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS health_workouts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        activity TEXT NOT NULL,
        minutes INTEGER NOT NULL,
        log_date TEXT NOT NULL,
        note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS health_periods (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        start_date TEXT NOT NULL,
        cycle_length INTEGER NOT NULL DEFAULT 28,
        note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS health_allergies (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL,
        severity TEXT NOT NULL DEFAULT '',
        note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS health_emergency (
        user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
        blood_group TEXT NOT NULL DEFAULT '',
        doctor_name TEXT NOT NULL DEFAULT '',
        doctor_phone TEXT NOT NULL DEFAULT '',
        contact_name TEXT NOT NULL DEFAULT '',
        contact_phone TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS health_goals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL,
        target_date TEXT,
        target_value TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS health_milestones (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        goal_id INTEGER NOT NULL REFERENCES health_goals(id) ON DELETE CASCADE,
        title TEXT NOT NULL,
        done INTEGER NOT NULL DEFAULT 0
    )""",
]

ROUTES = [
    ("GET", "/api/v2/health/summary", "summary"),
    ("GET", "/api/v2/health/logs", "list_logs"),
    ("POST", "/api/v2/health/logs", "create_log"),
    ("DELETE", "/api/v2/health/logs/{id}", "delete_log"),
    ("GET", "/api/v2/health/profile", "get_profile"),
    ("PUT", "/api/v2/health/profile", "update_profile"),
    ("GET", "/api/v2/health/bmi", "get_bmi"),
    ("GET", "/api/v2/health/medicines", "list_medicines"),
    ("POST", "/api/v2/health/medicines", "create_medicine"),
    ("DELETE", "/api/v2/health/medicines/{id}", "delete_medicine"),
    ("GET", "/api/v2/health/workouts", "list_workouts"),
    ("POST", "/api/v2/health/workouts", "create_workout"),
    ("DELETE", "/api/v2/health/workouts/{id}", "delete_workout"),
    ("GET", "/api/v2/health/periods", "list_periods"),
    ("POST", "/api/v2/health/periods", "create_period"),
    ("DELETE", "/api/v2/health/periods/{id}", "delete_period"),
    ("GET", "/api/v2/health/period/next", "next_period"),
    ("GET", "/api/v2/health/allergies", "list_allergies"),
    ("POST", "/api/v2/health/allergies", "create_allergy"),
    ("DELETE", "/api/v2/health/allergies/{id}", "delete_allergy"),
    ("GET", "/api/v2/health/emergency", "get_emergency"),
    ("PUT", "/api/v2/health/emergency", "update_emergency"),
    ("GET", "/api/v2/health/goals", "list_goals"),
    ("POST", "/api/v2/health/goals", "create_goal"),
    # (125) No goals dashboard endpoint exists — an honest 404, not
    # the generic bare-route fallback's 400 ("dashboard" is not an id).
    # This must sit BEFORE the {id} route or it never matches.
    ("GET", "/api/v2/health/goals/dashboard", "no_goals_dashboard"),
    ("GET", "/api/v2/health/goals/{id}", "get_goal"),
    ("DELETE", "/api/v2/health/goals/{id}", "delete_goal"),
    ("POST", "/api/v2/health/goals/{id}/milestones", "add_milestone"),
    ("POST", "/api/v2/health/milestones/{id}/toggle", "toggle_milestone"),
]

KINDS = ("weight", "bp", "sugar", "sleep", "water", "steps")
KIND_RANGES = {
    "weight": (1, 500), "bp": (50, 300), "sugar": (20, 1000),
    "sleep": (0, 24), "water": (0, 50), "steps": (0, 200000),
}
BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def _today():
    return date.today().isoformat()


def _num(text):
    """First number in text (Bengali digits supported) or None."""
    if not text:
        return None
    m = re.search(r"(\d+(?:\.\d+)?)", str(text).translate(BN_DIGITS))
    return float(m.group(1)) if m else None


def _validate_log(kind, value, value2):
    lo, hi = KIND_RANGES[kind]
    if not (lo <= value <= hi):
        raise ValueError("value out of range for %s" % kind)
    if kind == "bp":
        if value2 is None:
            raise ValueError("diastolic value is required for blood pressure")
        if not (30 <= value2 <= 200):
            raise ValueError("diastolic value out of range")
    return value2


def _insert_log(conn, user_id, kind, value, value2, log_date, note=""):
    cur = conn.execute(
        "INSERT INTO health_logs (user_id, kind, value, value2, log_date, note)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (user_id, kind, value, value2, log_date, note))
    return cur.lastrowid


def _latest(conn, user_id, kind):
    return conn.execute(
        "SELECT * FROM health_logs WHERE user_id=? AND kind=? "
        "ORDER BY log_date DESC, id DESC LIMIT 1", (user_id, kind)).fetchone()


def _avg(conn, user_id, kind, days):
    since = (date.today() - timedelta(days=days - 1)).isoformat()
    row = conn.execute(
        "SELECT AVG(value) AS a, COUNT(*) AS n FROM health_logs "
        "WHERE user_id=? AND kind=? AND log_date>=?", (user_id, kind, since)).fetchone()
    return (round(row["a"], 1) if row["a"] is not None else None, row["n"])


def _goals_with_milestones(conn, user_id):
    goals = conn.execute(
        "SELECT * FROM health_goals WHERE user_id=? ORDER BY id DESC",
        (user_id,)).fetchall()
    out = []
    for g in goals:
        d = dict(g)
        ms = conn.execute(
            "SELECT * FROM health_milestones WHERE goal_id=? ORDER BY id",
            (g["id"],)).fetchall()
        d["milestones"] = row_dicts(ms)
        total = len(ms)
        done = sum(1 for m in ms if m["done"])
        d["pct"] = round(100 * done / total) if total else 0
        out.append(d)
    return out


def _bmi_value(height_cm, weight_kg):
    if not height_cm or not weight_kg:
        return None, None
    bmi = weight_kg / ((height_cm / 100.0) ** 2)
    bmi = round(bmi, 1)
    if bmi < 18.5:
        cat = "underweight / কম ওজন"
    elif bmi < 25:
        cat = "healthy range / স্বাভাবিক"
    elif bmi < 30:
        cat = "overweight / বেশি ওজন"
    else:
        cat = "obese range / স্থূলতা"
    return bmi, cat


# ---------------------------------------------------------------- summary
def summary(h, user, body, query, params):
    conn = db.get_conn()
    try:
        uid = user["id"]
        latest = {}
        for k in KINDS:
            row = _latest(conn, uid, k)
            latest[k] = dict(row) if row else None
        avgs = {k: {"avg_7d": _avg(conn, uid, k, 7)[0],
                    "count_7d": _avg(conn, uid, k, 7)[1]}
                for k in ("sleep", "water", "steps")}
        prof = conn.execute(
            "SELECT * FROM health_profile WHERE user_id=?", (uid,)).fetchone()
        height = prof["height_cm"] if prof else None
        weight = latest["weight"]["value"] if latest.get("weight") else None
        bmi, cat = _bmi_value(height, weight)
        wk = conn.execute(
            "SELECT COALESCE(SUM(minutes),0) AS m FROM health_workouts "
            "WHERE user_id=? AND log_date>=?",
            (uid, (date.today() - timedelta(days=6)).isoformat())).fetchone()
        meds = conn.execute(
            "SELECT COUNT(*) AS n FROM health_medicines WHERE user_id=? AND active=1",
            (uid,)).fetchone()["n"]
        nxt = _predict_next(conn, uid)
        return ok({
            "latest": latest, "averages_7d": avgs,
            "height_cm": height, "bmi": bmi, "bmi_category": cat,
            "workout_minutes_7d": wk["m"],
            "active_medicines": meds,
            "next_period_estimate": nxt,
            "disclaimer_bn": NOT_MEDICAL_BN, "disclaimer_en": NOT_MEDICAL_EN,
        })
    finally:
        conn.close()


def _predict_next(conn, user_id):
    row = conn.execute(
        "SELECT * FROM health_periods WHERE user_id=? ORDER BY start_date DESC, id DESC LIMIT 1",
        (user_id,)).fetchone()
    if not row:
        return None
    try:
        nxt = date.fromisoformat(row["start_date"]) + timedelta(days=int(row["cycle_length"]))
    except ValueError:
        return None
    return {"date": nxt.isoformat(), "based_on": row["start_date"],
            "cycle_length": row["cycle_length"],
            "label_bn": "আনুমানিক তারিখ — চিকিৎসা পরামর্শ নয়",
            "label_en": "Estimate only — not medical advice"}


# ---------------------------------------------------------------- logs
def list_logs(h, user, body, query, params):
    kind = (query.get("kind") or [""])[0]
    if kind and kind not in KINDS:
        raise ValueError("unknown kind")
    frm = clean_date((query.get("from") or [""])[0] or None)
    to = clean_date((query.get("to") or [""])[0] or None)
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        sql = "SELECT * FROM health_logs WHERE user_id=?"
        args = [user["id"]]
        if kind:
            sql += " AND kind=?"; args.append(kind)
        if frm:
            sql += " AND log_date>=?"; args.append(frm)
        if to:
            sql += " AND log_date<=?"; args.append(to)
        sql += " ORDER BY log_date DESC, id DESC LIMIT ? OFFSET ?"
        args += [limit, offset]
        return ok({"items": row_dicts(conn.execute(sql, args).fetchall())})
    finally:
        conn.close()


def create_log(h, user, body, query, params):
    kind = clean_enum(body.get("kind"), KINDS, name="kind")
    value = clean_float(body.get("value"), name="value")
    value2 = None
    if body.get("value2") is not None:
        value2 = clean_float(body.get("value2"), name="value2")
    _validate_log(kind, value, value2)
    log_date = clean_date(body.get("log_date"), name="log_date") or _today()
    note = clean_str(body.get("note"), 500, name="note")
    conn = db.get_conn()
    try:
        lid = _insert_log(conn, user["id"], kind, value, value2, log_date, note)
        audit_action(conn, user["id"], "health_log_add", "%s=%s" % (kind, value))
        conn.commit()
        row = conn.execute("SELECT * FROM health_logs WHERE id=?", (lid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def delete_log(h, user, body, query, params):
    rid = clean_int(params.get("id"), name="id")
    conn = db.get_conn()
    try:
        own_row(conn, "health_logs", rid, user["id"])
        conn.execute("DELETE FROM health_logs WHERE id=?", (rid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


# ---------------------------------------------------------------- profile / BMI
def get_profile(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = conn.execute(
            "SELECT * FROM health_profile WHERE user_id=?", (user["id"],)).fetchone()
        return ok({"profile": dict(row) if row else {"user_id": user["id"], "height_cm": None}})
    finally:
        conn.close()


def update_profile(h, user, body, query, params):
    height = clean_float(body.get("height_cm"), name="height_cm", minimum=50, maximum=250)
    conn = db.get_conn()
    try:
        conn.execute(
            "INSERT INTO health_profile (user_id, height_cm) VALUES (?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET height_cm=excluded.height_cm, "
            "updated_at=datetime('now')", (user["id"], height))
        conn.commit()
        return ok({"height_cm": height})
    finally:
        conn.close()


def get_bmi(h, user, body, query, params):
    conn = db.get_conn()
    try:
        prof = conn.execute(
            "SELECT * FROM health_profile WHERE user_id=?", (user["id"],)).fetchone()
        height = prof["height_cm"] if prof else None
        if (query.get("height_cm") or [""])[0]:
            height = clean_float((query.get("height_cm") or [""])[0], name="height_cm",
                                 minimum=50, maximum=250)
        wrow = _latest(conn, user["id"], "weight")
        weight = wrow["value"] if wrow else None
        if (query.get("weight") or [""])[0]:
            weight = clean_float((query.get("weight") or [""])[0], name="weight",
                                 minimum=1, maximum=500)
        if not height or not weight:
            return ok({"bmi": None, "weight": weight, "height_cm": height,
                       "message_bn": "BMI বের করতে উচ্চতা ও ওজন দুটোই লাগবে।",
                       "message_en": "Height and weight are both needed for BMI.",
                       "disclaimer_bn": NOT_MEDICAL_BN, "disclaimer_en": NOT_MEDICAL_EN})
        bmi, cat = _bmi_value(height, weight)
        return ok({"bmi": bmi, "category": cat, "weight": weight, "height_cm": height,
                   "formula_bn": "BMI = ওজন (কেজি) ÷ উচ্চতা (মিটার)²",
                   "formula_en": "BMI = weight (kg) / height (m)^2",
                   "disclaimer_bn": NOT_MEDICAL_BN, "disclaimer_en": NOT_MEDICAL_EN})
    finally:
        conn.close()


# ---------------------------------------------------------------- medicines
def list_medicines(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM health_medicines WHERE user_id=? ORDER BY id DESC",
            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def _valid_times(times):
    if not times:
        return []
    parts = [p.strip() for p in str(times).split(",") if p.strip()]
    for p in parts:
        if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", p):
            raise ValueError("times must be HH:MM, e.g. 08:00,20:00")
    return parts


def create_medicine(h, user, body, query, params):
    name = clean_str(body.get("name"), 100, required=True, name="name")
    dose = clean_str(body.get("dose"), 100, name="dose")
    tpd = clean_int(body.get("times_per_day"), name="times_per_day", minimum=1, maximum=6, default=1)
    times = _valid_times(body.get("times"))
    if times and len(times) != tpd:
        raise ValueError("times count must match times_per_day")
    conn = db.get_conn()
    try:
        # Link to the v1 reminders table: one reminder per dose time.
        reminder_ids = []
        for t in (times or [""]):
            cur = conn.execute(
                "INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
                (user["id"], "💊 %s %s" % (name, dose), None))
            reminder_ids.append(cur.lastrowid)
        cur = conn.execute(
            "INSERT INTO health_medicines (user_id, name, dose, times_per_day, times, reminder_ids)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], name, dose, tpd, ",".join(times), json.dumps(reminder_ids)))
        conn.commit()
        row = conn.execute("SELECT * FROM health_medicines WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row), "reminder_ids": reminder_ids}, 201)
    finally:
        conn.close()


def delete_medicine(h, user, body, query, params):
    rid = clean_int(params.get("id"), name="id")
    conn = db.get_conn()
    try:
        row = own_row(conn, "health_medicines", rid, user["id"])
        try:
            ids = json.loads(row.get("reminder_ids") or "[]")
        except ValueError:
            ids = []
        for rid2 in ids:
            conn.execute("DELETE FROM reminders WHERE id=? AND user_id=?", (rid2, user["id"]))
        conn.execute("DELETE FROM health_medicines WHERE id=?", (rid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


# ---------------------------------------------------------------- workouts
def list_workouts(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM health_workouts WHERE user_id=? ORDER BY log_date DESC, id DESC "
            "LIMIT ? OFFSET ?", (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_workout(h, user, body, query, params):
    activity = clean_str(body.get("activity"), 100, required=True, name="activity")
    minutes = clean_int(body.get("minutes"), name="minutes", minimum=1, maximum=1440)
    log_date = clean_date(body.get("log_date"), name="log_date") or _today()
    note = clean_str(body.get("note"), 500, name="note")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO health_workouts (user_id, activity, minutes, log_date, note)"
            " VALUES (?, ?, ?, ?, ?)", (user["id"], activity, minutes, log_date, note))
        conn.commit()
        row = conn.execute("SELECT * FROM health_workouts WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def delete_workout(h, user, body, query, params):
    rid = clean_int(params.get("id"), name="id")
    conn = db.get_conn()
    try:
        own_row(conn, "health_workouts", rid, user["id"])
        conn.execute("DELETE FROM health_workouts WHERE id=?", (rid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


# ---------------------------------------------------------------- periods
def list_periods(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM health_periods WHERE user_id=? ORDER BY start_date DESC, id DESC "
            "LIMIT ? OFFSET ?", (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_period(h, user, body, query, params):
    start = clean_date(body.get("start_date"), name="start_date", required=True)
    cycle = clean_int(body.get("cycle_length"), name="cycle_length", minimum=15, maximum=45, default=28)
    note = clean_str(body.get("note"), 500, name="note")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO health_periods (user_id, start_date, cycle_length, note)"
            " VALUES (?, ?, ?, ?)", (user["id"], start, cycle, note))
        conn.commit()
        row = conn.execute("SELECT * FROM health_periods WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def delete_period(h, user, body, query, params):
    rid = clean_int(params.get("id"), name="id")
    conn = db.get_conn()
    try:
        own_row(conn, "health_periods", rid, user["id"])
        conn.execute("DELETE FROM health_periods WHERE id=?", (rid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


def next_period(h, user, body, query, params):
    conn = db.get_conn()
    try:
        nxt = _predict_next(conn, user["id"])
        return ok({"next": nxt})
    finally:
        conn.close()


# ---------------------------------------------------------------- allergies
def list_allergies(h, user, body, query, params):
    conn = db.get_conn()
    try:
        # (120) The list ignored limit= entirely.
        limit, offset = page_params(query)
        rows = conn.execute(
            "SELECT * FROM health_allergies WHERE user_id=? ORDER BY id DESC "
            "LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_allergy(h, user, body, query, params):
    name = clean_str(body.get("name"), 100, required=True, name="name")
    severity = clean_enum(body.get("severity"), ("", "mild", "moderate", "severe"),
                          name="severity", default="")
    note = clean_str(body.get("note"), 500, name="note")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO health_allergies (user_id, name, severity, note) VALUES (?, ?, ?, ?)",
            (user["id"], name, severity, note))
        conn.commit()
        row = conn.execute("SELECT * FROM health_allergies WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def delete_allergy(h, user, body, query, params):
    rid = clean_int(params.get("id"), name="id")
    conn = db.get_conn()
    try:
        own_row(conn, "health_allergies", rid, user["id"])
        conn.execute("DELETE FROM health_allergies WHERE id=?", (rid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


# ---------------------------------------------------------------- emergency card
def get_emergency(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = conn.execute(
            "SELECT * FROM health_emergency WHERE user_id=?", (user["id"],)).fetchone()
        return ok({"card": dict(row) if row else {"user_id": user["id"]},
                   "note_bn": "এই তথ্য শুধু আপনার ফোনে থাকে; অন্য কাউকে দেখানো হয় না। ফোন নম্বরগুলো আপনার নিজের লেখা।",
                   "note_en": "This stays on your account only and is never shown to others. Phone numbers are your own entries."})
    finally:
        conn.close()


def update_emergency(h, user, body, query, params):
    fields = {}
    for f in ("blood_group", "doctor_name", "doctor_phone", "contact_name", "contact_phone", "notes"):
        if f in body:
            fields[f] = clean_str(body.get(f), 200, name=f)
    if not fields:
        raise ValueError("nothing to update")
    conn = db.get_conn()
    try:
        conn.execute(
            "INSERT INTO health_emergency (user_id) VALUES (?) ON CONFLICT(user_id) DO NOTHING",
            (user["id"],))
        sets = ", ".join("%s=?" % k for k in fields)
        conn.execute("UPDATE health_emergency SET %s, updated_at=datetime('now') WHERE user_id=?"
                     % sets, list(fields.values()) + [user["id"]])
        conn.commit()
        row = conn.execute("SELECT * FROM health_emergency WHERE user_id=?", (user["id"],)).fetchone()
        return ok({"card": dict(row)})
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
    tval = clean_str(body.get("target_value"), 200, name="target_value")
    milestones = body.get("milestones") or []
    if not isinstance(milestones, list):
        raise ValueError("milestones must be a list")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO health_goals (user_id, title, target_date, target_value)"
            " VALUES (?, ?, ?, ?)", (user["id"], title, target, tval))
        gid = cur.lastrowid
        for m in milestones[:20]:
            m = clean_str(m, 200, name="milestone")
            if m:
                conn.execute("INSERT INTO health_milestones (goal_id, title) VALUES (?, ?)",
                             (gid, m))
        conn.commit()
        goals = _goals_with_milestones(conn, user["id"])
        return ok({"item": [g for g in goals if g["id"] == gid][0]}, 201)
    finally:
        conn.close()


def no_goals_dashboard(h, user, body, query, params):
    # (125) There is no goals dashboard endpoint.
    raise LookupError("no goals dashboard")


def get_goal(h, user, body, query, params):
    """GET one goal with its milestones and live pct (125-cov: after
    toggling every milestone done, pct must read 100 — computed here
    from the milestone rows, never a stored value)."""
    gid = clean_int(params.get("id"), name="id")
    conn = db.get_conn()
    try:
        own_row(conn, "health_goals", gid, user["id"])
        goals = _goals_with_milestones(conn, user["id"])
        g = [x for x in goals if x["id"] == gid]
        if not g:
            raise LookupError("not found")
        return ok({"item": g[0]})
    finally:
        conn.close()


def delete_goal(h, user, body, query, params):
    rid = clean_int(params.get("id"), name="id")
    conn = db.get_conn()
    try:
        own_row(conn, "health_goals", rid, user["id"])
        conn.execute("DELETE FROM health_milestones WHERE goal_id=?", (rid,))
        conn.execute("DELETE FROM health_goals WHERE id=?", (rid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


def add_milestone(h, user, body, query, params):
    gid = clean_int(params.get("id"), name="id")
    title = clean_str(body.get("title"), 200, required=True, name="title")
    conn = db.get_conn()
    try:
        own_row(conn, "health_goals", gid, user["id"])
        cur = conn.execute("INSERT INTO health_milestones (goal_id, title) VALUES (?, ?)",
                           (gid, title))
        conn.commit()
        row = conn.execute("SELECT * FROM health_milestones WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def toggle_milestone(h, user, body, query, params):
    mid = clean_int(params.get("id"), name="id")
    conn = db.get_conn()
    try:
        row = conn.execute(
            "SELECT m.*, g.user_id FROM health_milestones m "
            "JOIN health_goals g ON g.id=m.goal_id WHERE m.id=?", (mid,)).fetchone()
        if row is None:
            raise LookupError("not found")
        if row["user_id"] != user["id"]:
            raise PermissionError("not yours")
        conn.execute("UPDATE health_milestones SET done=1-done WHERE id=?", (mid,))
        conn.commit()
        row = conn.execute("SELECT * FROM health_milestones WHERE id=?", (mid,)).fetchone()
        return ok({"item": dict(row)})
    finally:
        conn.close()


# ---------------------------------------------------------------- AI intents
def _t(bn, en, lang):
    return bn if lang == "bn" else en


def _preview_log(kind, value, value2, lang):
    label = {"weight": "ওজন / weight", "bp": "প্রেসার / BP", "sugar": "সুগার / sugar",
             "sleep": "ঘুম / sleep", "water": "পানি / water", "steps": "হাঁটা / steps"}[kind]
    return {"intent": "health_log_add",
            "reply": _t("এটা লিখে রাখব? %s: %s" % (label, value),
                        "Shall I log this? %s: %s" % (label, value), lang),
            "sources": [],
            "preview": {"kind": "health_log_create",
                        "summary": "Health log: %s = %s" % (kind, value),
                        "payload": {"kind": kind, "value": value, "value2": value2,
                                    "log_date": _today()}}}


def ai_weight(conn, user_id, message, lang):
    v = _num(message)
    if v is None or not (1 <= v <= 500):
        return None
    return _preview_log("weight", v, None, lang)


def ai_bp(conn, user_id, message, lang):
    m = re.search(r"(\d+)\s*/\s*(\d+)", str(message).translate(BN_DIGITS))
    if not m:
        return None
    s, d = int(m.group(1)), int(m.group(2))
    if not (50 <= s <= 300 and 30 <= d <= 200):
        return None
    return _preview_log("bp", float(s), float(d), lang)


def ai_sugar(conn, user_id, message, lang):
    v = _num(message)
    if v is None or not (20 <= v <= 1000):
        return None
    return _preview_log("sugar", v, None, lang)


def ai_sleep(conn, user_id, message, lang):
    v = _num(message)
    if v is None or not (0 < v <= 24):
        return None
    return _preview_log("sleep", v, None, lang)


def ai_steps(conn, user_id, message, lang):
    # A morning walk with minutes ("walked this morning 20 min") is
    # a WALK (122), not a step count — let the health_walk_add intent
    # (later in the list) take it instead of logging 20 steps.
    low = str(message).lower()
    if any(w in low for w in ("walked this morning", "morning walk",
                              "সকালে হেঁটেছি", "হাঁটলাম")):
        return None
    v = _num(message)
    if v is None or not (0 < v <= 200000):
        return None
    return _preview_log("steps", v, None, lang)


def ai_water(conn, user_id, message, lang):
    v = _num(message)
    if v is None or not (0 < v <= 50):
        return None
    return _preview_log("water", v, None, lang)


def ai_bmi(conn, user_id, message, lang):
    prof = conn.execute("SELECT * FROM health_profile WHERE user_id=?", (user_id,)).fetchone()
    height = prof["height_cm"] if prof else None
    wrow = _latest(conn, user_id, "weight")
    weight = wrow["value"] if wrow else None
    if not height or not weight:
        return {"intent": "health_bmi",
                "reply": _t("BMI বের করতে প্রথমে উচ্চতা ও ওজন লিখুন (স্বাস্থ্য পাতায়)।",
                            "Log your height and weight first (on the Health page) to get your BMI.", lang),
                "sources": [], "preview": None}
    bmi, cat = _bmi_value(height, weight)
    return {"intent": "health_bmi",
            "reply": _t("আপনার BMI %.1f (%s)। সূত্র: ওজন ÷ উচ্চতা²। %s" % (bmi, cat, NOT_MEDICAL_BN),
                        "Your BMI is %.1f (%s). Formula: weight / height^2. %s" % (bmi, cat, NOT_MEDICAL_EN), lang),
            "sources": [], "preview": None}


def ai_medicine(conn, user_id, message, lang):
    low = str(message).translate(BN_DIGITS).lower()
    name = re.sub(r"(?i)\b(medicine|my medicine|ওষুধ|আমার ওষুধ)\b", "", message).strip(" :,-")
    name = re.sub(r"(?i)\b\d+\s?mg\b", "", name).strip(" ,")
    name = re.sub(r"(?i)\b(once|twice|three times|\d+ times|একবার|দুবার|তিনবার|দিনে)\b.*$", "", name).strip(" ,")
    if len(name) < 2 or len(name) > 100:
        return None
    dose_m = re.search(r"(\d+\s?mg)", low, re.I)
    dose = dose_m.group(1) if dose_m else ""
    tpd = 1
    if "twice" in low or "দুবার" in low or re.search(r"\b2 times\b", low):
        tpd = 2
    elif "three times" in low or "তিনবার" in low or re.search(r"\b3 times\b", low):
        tpd = 3
    elif re.search(r"(\d+)\s*times", low):
        tpd = max(1, min(6, int(re.search(r"(\d+)\s*times", low).group(1))))
    return {"intent": "health_medicine_add",
            "reply": _t("ওষুধের রিমাইন্ডার বানাব? %s %s, দিনে %d বার। অনুমোদন দিলে চালু হবে।"
                        % (name, dose, tpd),
                        "Create a medicine reminder for %s %s, %d time(s) a day? I'll start it once you approve."
                        % (name, dose, tpd), lang),
            "sources": [],
            "preview": {"kind": "health_medicine_create",
                        "summary": "Medicine: %s %s, %dx/day" % (name, dose, tpd),
                        "payload": {"name": name, "dose": dose, "times_per_day": tpd}}}


def ai_period(conn, user_id, message, lang):
    return {"intent": "health_period_add",
            "reply": _t("আজকের তারিখে পিরিয়ড শুরু লিখে রাখব? পরের তারিখটি শুধু আনুমানিক হবে।",
                        "Log today as a period start date? The next date will only be an estimate.", lang),
            "sources": [],
            "preview": {"kind": "health_period_create",
                        "summary": "Period start: %s" % _today(),
                        "payload": {"start_date": _today(), "cycle_length": 28}}}


def ai_workout(conn, user_id, message, lang):
    mins = _num(re.search(r"(\d+)\s*(min|মিনিট)", str(message).translate(BN_DIGITS), re.I).group(0)) \
        if re.search(r"(\d+)\s*(min|মিনিট)", str(message).translate(BN_DIGITS), re.I) else None
    if mins is None:
        return None
    act = re.sub(r"(?i)\b(workout|exercised|exercise|ব্যায়াম করেছি|ব্যায়াম)\b", "", message).strip(" ,")
    act = re.sub(r"\d+\s*(min|মিনিট)s?", "", act, flags=re.I).strip(" ,") or "workout"
    return {"intent": "health_workout_add",
            "reply": _t("ব্যায়াম লিখে রাখব? %s, %d মিনিট।" % (act, int(mins)),
                        "Log this workout? %s, %d minutes." % (act, int(mins)), lang),
            "sources": [],
            "preview": {"kind": "health_workout_create",
                        "summary": "Workout: %s %d min" % (act, int(mins)),
                        "payload": {"activity": act[:100], "minutes": int(mins), "log_date": _today()}}}


AI_INTENTS = [
    {"name": "health_weight", "bn": ["ওজন লিখে", "আমার ওজন", "ওজন লগ"], "en": ["log my weight", "my weight is", "log weight"], "fn": "ai_weight"},
    {"name": "health_bp", "bn": ["প্রেসার", "রক্তচাপ"], "en": ["blood pressure"], "fn": "ai_bp"},
    {"name": "health_sugar", "bn": ["সুগার"], "en": ["blood sugar", "blood glucose"], "fn": "ai_sugar"},
    {"name": "health_sleep", "bn": ["ঘুমিয়েছি"], "en": ["i slept", "slept for"], "fn": "ai_sleep"},
    {"name": "health_steps", "bn": ["আজ হেঁটেছি"], "en": ["steps today", "walked"], "fn": "ai_steps"},
    {"name": "health_water", "bn": ["গ্লাস পানি"], "en": ["glasses of water"], "fn": "ai_water"},
    {"name": "health_bmi", "bn": ["বিএমআই", "আমার বিএমআই"], "en": ["bmi", "my bmi"], "fn": "ai_bmi"},
    {"name": "health_medicine", "bn": ["ওষুধ", "আমার ওষুধ"], "en": ["medicine", "my medicine"], "fn": "ai_medicine"},
    {"name": "health_period", "bn": ["পিরিয়ড শুরু"], "en": ["period started"], "fn": "ai_period"},
    {"name": "health_workout", "bn": ["ব্যায়াম করেছি"], "en": ["workout", "exercised"], "fn": "ai_workout"},
]


def execute_log_create(conn, user, payload):
    kind = clean_enum(payload.get("kind"), KINDS, name="kind")
    value = clean_float(payload.get("value"), name="value")
    value2 = None
    if payload.get("value2") is not None:
        value2 = clean_float(payload.get("value2"), name="value2")
    _validate_log(kind, value, value2)
    log_date = clean_date(payload.get("log_date"), name="log_date") or _today()
    lid = _insert_log(conn, user["id"], kind, value, value2, log_date)
    audit_action(conn, user["id"], "health_log_add_ai", "%s=%s" % (kind, value))
    return {"id": lid, "kind": kind, "value": value}


def execute_medicine_create(conn, user, payload):
    name = clean_str(payload.get("name"), 100, required=True, name="name")
    dose = clean_str(payload.get("dose"), 100, name="dose")
    tpd = clean_int(payload.get("times_per_day"), name="times_per_day", minimum=1, maximum=6, default=1)
    cur = conn.execute(
        "INSERT INTO health_medicines (user_id, name, dose, times_per_day) VALUES (?, ?, ?, ?)",
        (user["id"], name, dose, tpd))
    conn.execute(
        "INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
        (user["id"], "💊 %s %s" % (name, dose), None))
    return {"id": cur.lastrowid, "name": name}


def execute_period_create(conn, user, payload):
    start = clean_date(payload.get("start_date"), name="start_date", required=True)
    cycle = clean_int(payload.get("cycle_length"), name="cycle_length", minimum=15, maximum=45, default=28)
    cur = conn.execute(
        "INSERT INTO health_periods (user_id, start_date, cycle_length) VALUES (?, ?, ?)",
        (user["id"], start, cycle))
    return {"id": cur.lastrowid, "start_date": start}


def execute_workout_create(conn, user, payload):
    activity = clean_str(payload.get("activity"), 100, required=True, name="activity")
    minutes = clean_int(payload.get("minutes"), name="minutes", minimum=1, maximum=1440)
    log_date = clean_date(payload.get("log_date"), name="log_date") or _today()
    cur = conn.execute(
        "INSERT INTO health_workouts (user_id, activity, minutes, log_date) VALUES (?, ?, ?, ?)",
        (user["id"], activity, minutes, log_date))
    return {"id": cur.lastrowid, "activity": activity}


PREVIEW_EXECUTORS = {
    "health_log_create": execute_log_create,
    "health_medicine_create": execute_medicine_create,
    "health_period_create": execute_period_create,
    "health_workout_create": execute_workout_create,
}

# ============================================================ v3 additions
# Generic CRUD factory (same pattern as mod_finance v3): plain user-owned
# tables, validated fields. Health values are USER-ENTERED only and labelled
# as such; nothing here diagnoses, prescribes, or gives medical advice.
# No nutrition/calorie numbers are invented anywhere.
import json as _json
from datetime import datetime as _dt, timedelta as _td

from modules._common import schedule_job

_HEALTH_BASE = "/api/v2/health"


def _max_bound(f):
    """Upper bound for int/num specs: specs use "max" or "maxv".
    The validator used to read only "maxv", so "max" bounds were
    silently ignored (e.g. guests/times_ordered caps)."""
    return f.get("maxv") if f.get("maxv") is not None else f.get("max")


def _clean_v3_field(f, v, partial, created):
    t = f["type"]
    name = f["name"]
    if v is None:
        if f.get("default_from"):
            src = created.get(f["default_from"])
            if src is not None:
                return src
        if "default" in f:
            return f["default"]
        if f.get("required") and not partial:
            raise ValueError("%s is required" % name)
        if t == "str":
            return ""
        if t == "jsonlist":
            return "[]"
        return None
    if t == "str":
        return clean_str(v, f.get("max", 200), required=bool(f.get("required")), name=name)
    if t == "money":
        return clean_float(v, name=name, minimum=0.01, maximum=1e9)
    if t == "money0":
        return clean_float(v, name=name, minimum=0, maximum=1e9)
    if t == "num":
        return clean_float(v, name=name, minimum=f.get("min"), maximum=_max_bound(f))
    if t == "int":
        return clean_int(v, name=name, minimum=f.get("min"), maximum=_max_bound(f),
                         default=f.get("default"))
    if t == "date":
        return clean_date(v, name=name, required=bool(f.get("required")))
    if t == "enum":
        return clean_enum(v, f["allowed"], name=name, default=f.get("default"))
    if t == "bool":
        return 1 if v in (1, True, "1", "true", "yes") else 0
    if t == "jsonlist":
        if isinstance(v, str):
            v = [s.strip() for s in v.split(",") if s.strip()]
        if not isinstance(v, list):
            raise ValueError("%s must be a list" % name)
        out = [clean_str(s, 200, name=name) for s in v if str(s).strip()]
        if f.get("required") and not out:
            raise ValueError("%s is required" % name)
        if len(out) > 50:
            raise ValueError("%s is too long" % name)
        return _json.dumps(out, ensure_ascii=False)
    raise ValueError("bad field type %s" % t)


_CRUD = {}


def _decode_row(table, row):
    d = dict(row)
    for f in _CRUD[table]["fields"]:
        if f["type"] == "jsonlist" and isinstance(d.get(f["name"]), str):
            try:
                d[f["name"]] = _json.loads(d[f["name"]] or "[]")
            except ValueError:
                d[f["name"]] = []
    return d


def _register_crud(slug, table, fields, order="id DESC", parent=None):
    _CRUD[table] = {"slug": slug, "fields": fields, "order": order, "parent": parent}

    def _parent_row(conn, user_id, params):
        if not parent:
            return None
        pid = clean_int(params.get(parent[2]), name=parent[2])
        return own_row(conn, parent[0], pid, user_id)

    def list_fn(h, user, body, query, params):
        limit, offset = page_params(query)
        conn = db.get_conn()
        try:
            prow = _parent_row(conn, user["id"], params)
            sql = "SELECT * FROM %s WHERE user_id=?" % table
            args = [user["id"]]
            if prow is not None:
                sql += " AND %s=?" % parent[1]
                args.append(prow["id"])
            for f in fields:
                qv = (query.get(f["name"]) or [""])[0]
                if qv and f["type"] in ("enum", "str"):
                    sql += " AND %s=?" % f["name"]
                    args.append(qv)
            sql += " ORDER BY %s LIMIT ? OFFSET ?" % order
            args += [limit, offset]
            rows = conn.execute(sql, args).fetchall()
            return ok({"items": [_decode_row(table, r) for r in rows]})
        finally:
            conn.close()

    def create_fn(h, user, body, query, params):
        conn = db.get_conn()
        try:
            prow = _parent_row(conn, user["id"], params)
            created = {}
            for f in fields:
                created[f["name"]] = _clean_v3_field(f, body.get(f["name"]), False, created)
            cols = ["user_id"] + [f["name"] for f in fields]
            vals = [user["id"]] + [created[f["name"]] for f in fields]
            if prow is not None:
                cols.append(parent[1])
                vals.append(prow["id"])
            cur = conn.execute(
                "INSERT INTO %s (%s) VALUES (%s)" % (
                    table, ", ".join(cols), ", ".join("?" * len(cols))), vals)
            conn.commit()
            row = conn.execute("SELECT * FROM %s WHERE id=?" % table, (cur.lastrowid,)).fetchone()
            return ok({"item": _decode_row(table, row)}, 201)
        finally:
            conn.close()

    def get_fn(h, user, body, query, params):
        conn = db.get_conn()
        try:
            row = own_row(conn, table, clean_int(params.get("id"), name="id"), user["id"])
            return ok({"item": _decode_row(table, row)})
        finally:
            conn.close()

    def update_fn(h, user, body, query, params):
        conn = db.get_conn()
        try:
            row = own_row(conn, table, clean_int(params.get("id"), name="id"), user["id"])
            sets, args = [], []
            for f in fields:
                if f["name"] in body:
                    v = _clean_v3_field(f, body.get(f["name"]), True, dict(row))
                    sets.append("%s=?" % f["name"])
                    args.append(v)
            if not sets:
                raise ValueError("nothing to update")
            conn.execute("UPDATE %s SET %s WHERE id=?" % (table, ", ".join(sets)),
                         args + [row["id"]])
            conn.commit()
            r = conn.execute("SELECT * FROM %s WHERE id=?" % table, (row["id"],)).fetchone()
            return ok({"item": _decode_row(table, r)})
        finally:
            conn.close()

    def delete_fn(h, user, body, query, params):
        conn = db.get_conn()
        try:
            row = own_row(conn, table, clean_int(params.get("id"), name="id"), user["id"])
            conn.execute("DELETE FROM %s WHERE id=?" % table, (row["id"],))
            conn.commit()
            return ok({"deleted": True})
        finally:
            conn.close()

    prefix = slug.replace("-", "_")
    globals()["list_" + prefix] = list_fn
    globals()["create_" + prefix] = create_fn
    globals()["get_" + prefix] = get_fn
    globals()["update_" + prefix] = update_fn
    globals()["delete_" + prefix] = delete_fn
    base = _HEALTH_BASE + "/" + slug
    ROUTES.extend([
        ("GET", base, "list_" + prefix),
        ("POST", base, "create_" + prefix),
        ("GET", base + "/{id}", "get_" + prefix),
        ("PUT", base + "/{id}", "update_" + prefix),
        ("DELETE", base + "/{id}", "delete_" + prefix),
    ])


def _register_child(slug, parent_slug, parent_table, parent_col, table, fields, order="id DESC"):
    _CRUD[table] = {"slug": slug, "fields": fields, "order": order,
                    "parent": (parent_table, parent_col, "pid")}
    prefix = slug.replace("-", "_")
    base = "%s/%s/{pid}/%s" % (_HEALTH_BASE, parent_slug, slug)

    def list_fn(h, user, body, query, params):
        limit, offset = page_params(query)
        conn = db.get_conn()
        try:
            prow = own_row(conn, parent_table, clean_int(params.get("pid"), name="pid"), user["id"])
            rows = conn.execute(
                "SELECT * FROM %s WHERE user_id=? AND %s=? ORDER BY %s LIMIT ? OFFSET ?"
                % (table, parent_col, order),
                (user["id"], prow["id"], limit, offset)).fetchall()
            return ok({"items": [_decode_row(table, r) for r in rows]})
        finally:
            conn.close()

    def create_fn(h, user, body, query, params):
        conn = db.get_conn()
        try:
            prow = own_row(conn, parent_table, clean_int(params.get("pid"), name="pid"), user["id"])
            created = {}
            for f in fields:
                created[f["name"]] = _clean_v3_field(f, body.get(f["name"]), False, created)
            cols = ["user_id", parent_col] + [f["name"] for f in fields]
            vals = [user["id"], prow["id"]] + [created[f["name"]] for f in fields]
            cur = conn.execute(
                "INSERT INTO %s (%s) VALUES (%s)" % (
                    table, ", ".join(cols), ", ".join("?" * len(cols))), vals)
            conn.commit()
            row = conn.execute("SELECT * FROM %s WHERE id=?" % table, (cur.lastrowid,)).fetchone()
            return ok({"item": _decode_row(table, row)}, 201)
        finally:
            conn.close()

    def get_fn(h, user, body, query, params):
        conn = db.get_conn()
        try:
            row = own_row(conn, table, clean_int(params.get("id"), name="id"), user["id"])
            return ok({"item": _decode_row(table, row)})
        finally:
            conn.close()

    def delete_fn(h, user, body, query, params):
        conn = db.get_conn()
        try:
            row = own_row(conn, table, clean_int(params.get("id"), name="id"), user["id"])
            conn.execute("DELETE FROM %s WHERE id=?" % table, (row["id"],))
            conn.commit()
            return ok({"deleted": True})
        finally:
            conn.close()

    globals()["list_" + prefix] = list_fn
    globals()["create_" + prefix] = create_fn
    globals()["get_" + prefix] = get_fn
    globals()["delete_" + prefix] = delete_fn
    ROUTES.extend([
        ("GET", base, "list_" + prefix),
        ("POST", base, "create_" + prefix),
        ("GET", base + "/{id}", "get_" + prefix),
        ("DELETE", base + "/{id}", "delete_" + prefix),
    ])


def _table_sql(table, fields, extra=""):
    cols = ["id INTEGER PRIMARY KEY AUTOINCREMENT",
            "user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE"]
    for f in fields:
        sqlt = {"str": "TEXT", "money": "REAL", "money0": "REAL", "num": "REAL",
                "int": "INTEGER", "date": "TEXT", "enum": "TEXT",
                "bool": "INTEGER", "jsonlist": "TEXT"}[f["type"]]
        dflt = ""
        if "default" in f and isinstance(f["default"], (int, float)):
            dflt = " DEFAULT %s" % f["default"]
        elif f["type"] == "bool":
            dflt = " DEFAULT 0"
        elif f["type"] == "jsonlist":
            dflt = " DEFAULT '[]'"
        elif f["type"] == "str":
            dflt = " DEFAULT ''"
        cols.append("%s %s%s" % (f["name"], sqlt, dflt))
    if extra:
        cols.append(extra)
    cols.append("created_at TEXT NOT NULL DEFAULT (datetime('now'))")
    return "CREATE TABLE IF NOT EXISTS %s (%s)" % (table, ", ".join(cols))


def _schedule(conn, user_id, kind, payload, run_at, repeat="once"):
    try:
        dt = _dt.strptime(run_at, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None
    if dt <= _dt.utcnow() + _td(minutes=1):
        return None
    return schedule_job(conn, user_id, kind, payload, run_at, repeat)


def _due_run_at(date_str, days_before, hour=8):
    if not date_str:
        return None
    try:
        d = _dt.strptime(date_str, "%Y-%m-%d") - _td(days=int(days_before))
    except ValueError:
        return None
    return d.replace(hour=hour, minute=0, second=0).strftime("%Y-%m-%d %H:%M:%S")

# ---------- v3 resource specs ----------
HEALTH_V3 = [
    # 102 Lab Report Storage & Comparison (values user-entered; no diagnosis)
    ("lab-reports", "health_lab_reports", [
        {"name": "test_name", "type": "str", "max": 200, "required": True},
        {"name": "result_value", "type": "num", "required": True},
        {"name": "unit", "type": "str", "max": 50},
        {"name": "ref_low", "type": "num"},
        {"name": "ref_high", "type": "num"},
        {"name": "report_date", "type": "date", "required": True},
        {"name": "note", "type": "str", "max": 500},
    ], "report_date DESC, id DESC"),
    # 104 Food & Nutrition Diary (NO calories invented; only what you type)
    ("food-diary", "health_food_diary", [
        {"name": "meal", "type": "enum", "allowed": ["breakfast", "lunch", "dinner", "snack"], "required": True},
        {"name": "dish", "type": "str", "max": 200, "required": True},
        {"name": "log_date", "type": "date", "required": True},
        {"name": "note", "type": "str", "max": 500},
    ], "log_date DESC, id DESC"),
    # 110 Vaccination Schedule Tracker
    ("vaccinations", "health_vaccinations", [
        {"name": "person", "type": "str", "max": 200, "required": True},
        {"name": "vaccine", "type": "str", "max": 200, "required": True},
        {"name": "due_date", "type": "date"},
        {"name": "given_date", "type": "date"},
        {"name": "note", "type": "str", "max": 500},
    ], "due_date IS NULL, due_date, id DESC"),
    # 111 Mental Wellness Diary (general wellbeing notes only; not therapy)
    ("mood", "health_mood", [
        {"name": "mood", "type": "enum", "allowed": ["good", "ok", "bad"], "required": True},
        {"name": "log_date", "type": "date", "required": True},
        {"name": "activity", "type": "str", "max": 200},
        {"name": "note", "type": "str", "max": 500},
    ], "log_date DESC, id DESC"),
    # 112 Meditation & Breathing Practice
    ("meditation", "health_meditation", [
        {"name": "type", "type": "enum", "allowed": ["breathing", "meditation"], "default": "breathing"},
        {"name": "minutes", "type": "int", "min": 1, "max": 180, "required": True},
        {"name": "log_date", "type": "date", "required": True},
        {"name": "note", "type": "str", "max": 500},
    ], "log_date DESC, id DESC"),
    # 113 Sick-Day Care Plan (general care checklist; never a diagnosis)
    ("sick-plans", "health_sick_plans", [
        {"name": "symptoms", "type": "str", "max": 500, "required": True},
        {"name": "start_date", "type": "date", "required": True},
        {"name": "status", "type": "enum", "allowed": ["active", "recovered"], "default": "active"},
        {"name": "note", "type": "str", "max": 500},
    ], "start_date DESC, id DESC"),
    # 115 Eye Care & Checkup Reminder
    ("eye", "health_eye", [
        {"name": "checkup_date", "type": "date", "required": True},
        {"name": "glasses_power", "type": "str", "max": 100},
        {"name": "next_checkup", "type": "date"},
        {"name": "note", "type": "str", "max": 500},
    ], "checkup_date DESC, id DESC"),
    # 116 Dental Care Reminder
    ("dental", "health_dental", [
        {"name": "visit_date", "type": "date", "required": True},
        {"name": "treatment", "type": "str", "max": 200},
        {"name": "dentist", "type": "str", "max": 200},
        {"name": "fee", "type": "money0"},
        {"name": "next_checkup", "type": "date"},
        {"name": "note", "type": "str", "max": 500},
    ], "visit_date DESC, id DESC"),
    # 117 Screen Time & Digital Breaks (self-reported minutes only)
    ("screen", "health_screen", [
        {"name": "log_date", "type": "date", "required": True},
        {"name": "minutes", "type": "int", "min": 0, "max": 1440, "required": True},
        {"name": "app_name", "type": "str", "max": 200},
        {"name": "note", "type": "str", "max": 500},
    ], "log_date DESC, id DESC"),
    # 118 Mother & Child Care — COMPLETES the v2 partial:
    # v2 had only the period tracker; the missing sub-parts (pregnancy
    # checkup dates, child weight/growth, child vaccination schedule link,
    # mother's rest/food list, doctor advice notes) are all added here.
    ("mothers", "health_mothers", [
        {"name": "name", "type": "str", "max": 200, "required": True},
        {"name": "due_date", "type": "date"},
        {"name": "checkup_date", "type": "date"},
        {"name": "rest_food", "type": "str", "max": 1000},
        {"name": "doctor_advice", "type": "str", "max": 1000},
        {"name": "note", "type": "str", "max": 500},
    ], "due_date IS NULL, due_date, id DESC"),
    ("children", "health_children", [
        {"name": "name", "type": "str", "max": 200, "required": True},
        {"name": "birth_date", "type": "date", "required": True},
        {"name": "note", "type": "str", "max": 500},
    ], "birth_date DESC, id DESC"),
    # 119 Elderly Parents Health Care
    ("elderly", "health_elderly", [
        {"name": "name", "type": "str", "max": 200, "required": True},
        {"name": "relation", "type": "str", "max": 100},
        {"name": "medicines", "type": "str", "max": 1000},
        {"name": "checkup_date", "type": "date"},
        {"name": "note", "type": "str", "max": 500},
    ], "checkup_date IS NULL, checkup_date, id DESC"),
    # 121 Healthy Weekly Meal Plan (general healthy-eating plan; no calories)
    ("meal-plans", "health_meal_plans", [
        {"name": "week_start", "type": "date", "required": True},
        {"name": "day", "type": "enum", "allowed": ["sat", "sun", "mon", "tue", "wed", "thu", "fri"], "required": True},
        {"name": "meal", "type": "enum", "allowed": ["breakfast", "lunch", "snack", "dinner"], "required": True},
        {"name": "dish", "type": "str", "max": 200, "required": True},
        {"name": "goal", "type": "enum", "allowed": ["weight_loss", "sugar_control", "general"], "default": "general"},
    ], "week_start DESC, id"),
    # 122 Morning Walk Planner
    ("walks", "health_walks", [
        {"name": "walk_date", "type": "date", "required": True},
        {"name": "minutes", "type": "int", "min": 1, "max": 600, "required": True},
        {"name": "route", "type": "str", "max": 200},
        {"name": "companions", "type": "str", "max": 200},
        {"name": "steps_goal", "type": "int", "min": 0, "max": 200000},
        {"name": "note", "type": "str", "max": 500},
    ], "walk_date DESC, id DESC"),
    # 124 Emergency Health Assistance Draft (draft only — never calls/messages)
    ("emergency-drafts", "health_emergency_drafts", [
        {"name": "situation", "type": "str", "max": 500, "required": True},
        {"name": "hospital", "type": "str", "max": 200},
        {"name": "draft_text", "type": "str", "max": 2000},
        {"name": "note", "type": "str", "max": 500},
    ], "id DESC"),
]

HEALTH_V3_CHILD = [
    # fever readings (113) — child of sick plans
    ("fever", "sick-plans", "health_sick_plans", "plan_id", "health_fever", [
        {"name": "temp", "type": "num", "min": 90, "maxv": 115, "required": True},
        {"name": "measured_at", "type": "str", "max": 50, "required": True},
        {"name": "note", "type": "str", "max": 200},
    ], "id DESC"),
    # child growth (118) — child of children
    ("growth", "children", "health_children", "child_id", "health_child_growth", [
        {"name": "weight", "type": "num", "min": 0.5, "maxv": 200},
        {"name": "height", "type": "num", "min": 20, "maxv": 250},
        {"name": "measured_date", "type": "date", "required": True},
        {"name": "note", "type": "str", "max": 200},
    ], "measured_date DESC, id DESC"),
    # child checkups (118) — child of children
    ("checkups", "children", "health_children", "child_id", "health_child_checkups", [
        {"name": "type", "type": "str", "max": 200, "required": True},
        {"name": "checkup_date", "type": "date", "required": True},
        {"name": "note", "type": "str", "max": 500},
    ], "checkup_date DESC, id DESC"),
    # elderly readings (119) — child of elderly persons
    ("readings", "elderly", "health_elderly", "person_id", "health_elderly_readings", [
        {"name": "kind", "type": "enum", "allowed": ["bp", "sugar"], "required": True},
        {"name": "value", "type": "num", "required": True},
        {"name": "value2", "type": "num"},
        {"name": "log_date", "type": "date", "required": True},
        {"name": "note", "type": "str", "max": 200},
    ], "log_date DESC, id DESC"),
]

for _slug, _table, _fields, _order in HEALTH_V3:
    TABLES.append(_table_sql(_table, _fields))
    _register_crud(_slug, _table, _fields, _order)
for _slug, _pslug, _ptable, _pcol, _table, _fields, _order in HEALTH_V3_CHILD:
    TABLES.append(_table_sql(_table, _fields, "%s INTEGER NOT NULL" % _pcol))
    _register_child(_slug, _pslug, _ptable, _pcol, _table, _fields, _order)

META["features"] = sorted(set(META["features"]) |
                          {102, 104, 110, 111, 112, 113, 115, 116, 117, 118, 119, 121, 122, 124})

# ---------- v3 custom actions ----------
def lab_compare(h, user, body, query, params):
    test = clean_str((query.get("test") or [""])[0], 200, required=True, name="test")
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM health_lab_reports WHERE user_id=? AND lower(test_name)=lower(?) "
            "ORDER BY report_date DESC, id DESC LIMIT 2",
            (user["id"], test)).fetchall()
        if not rows:
            return ok({"test": test, "items": [], "message_bn": "এই পরীক্ষার কোনো রিপোর্ট নেই।",
                       "message_en": "No reports for this test yet."})
        items = row_dicts(rows)
        out = {"test": test, "items": items, "latest": items[0]}
        if len(items) == 2:
            out["previous"] = items[1]
            out["change"] = round(items[0]["result_value"] - items[1]["result_value"], 2)
        latest = items[0]
        if latest.get("ref_low") is not None and latest["result_value"] < latest["ref_low"]:
            out["flag"] = "below_reference"
        elif latest.get("ref_high") is not None and latest["result_value"] > latest["ref_high"]:
            out["flag"] = "above_reference"
        else:
            out["flag"] = "in_reference"
        out["note_bn"] = "সীমা আপনার নিজের লেখা; রিপোর্টের অর্থ ডাক্তারই বলবেন — এটি রোগ নির্ণয় নয়।"
        out["note_en"] = "Reference limits are your own entries; only a doctor interprets a report — this is not a diagnosis."
        return ok(out)
    finally:
        conn.close()


def _week_bounds(days=7):
    end = date.today()
    start = end - _td(days=days - 1)
    return start.isoformat(), end.isoformat()


def food_diary_weekly(h, user, body, query, params):
    start, end = _week_bounds(7)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT meal, COUNT(*) AS n FROM health_food_diary "
            "WHERE user_id=? AND log_date>=? AND log_date<=? GROUP BY meal",
            (user["id"], start, end)).fetchall()
        water = _avg(conn, user["id"], "water", 7)
        return ok({"week_start": start, "week_end": end,
                   "by_meal": [{"meal": r["meal"], "count": r["n"]} for r in rows],
                   "water_avg_7d": water[0],
                   "note_bn": "খাবারের তালিকা মাত্র — ক্যালোরি বা পুষ্টির সংখ্যা দেখানো হয় না।",
                   "note_en": "A food list only — no calorie or nutrition numbers are shown."})
    finally:
        conn.close()


BREATHING_STEPS_BN = ["আরাম করে বসুন, কাঁধ ঢিলে করুন।", "নাক দিয়ে ৪ সেকেন্ড শ্বাস নিন।",
                      "৪ সেকেন্ড শ্বাস ধরে রাখুন।", "মুখ দিয়ে ৬ সেকেন্ড ধীরে শ্বাস ছাড়ুন।",
                      "এভাবে ৫ বার করুন।"]
BREATHING_STEPS_EN = ["Sit comfortably, relax your shoulders.", "Breathe in through your nose for 4 seconds.",
                      "Hold for 4 seconds.", "Breathe out slowly through your mouth for 6 seconds.",
                      "Repeat 5 times."]


def mood_weekly(h, user, body, query, params):
    start, end = _week_bounds(7)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT mood, COUNT(*) AS n FROM health_mood "
            "WHERE user_id=? AND log_date>=? AND log_date<=? GROUP BY mood",
            (user["id"], start, end)).fetchall()
        return ok({"week_start": start, "week_end": end,
                   "by_mood": [{"mood": r["mood"], "count": r["n"]} for r in rows],
                   "breathing_bn": BREATHING_STEPS_BN, "breathing_en": BREATHING_STEPS_EN,
                   "note_bn": "সাধারণ সুস্থতার নোট — মন খারাপ দীর্ঘদিন থাকলে ডাক্তার/কাউন্সেলরের সাথে কথা বলুন।",
                   "note_en": "General wellbeing notes only — if low mood lasts, talk to a doctor or counsellor."})
    finally:
        conn.close()


def meditation_streak(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT DISTINCT log_date FROM health_meditation WHERE user_id=? ORDER BY log_date DESC",
            (user["id"],)).fetchall()
        days = {r["log_date"] for r in rows}
        streak = 0
        d = date.today()
        while d.isoformat() in days:
            streak += 1
            d -= _td(days=1)
        start, end = _week_bounds(7)
        total = conn.execute(
            "SELECT COALESCE(SUM(minutes),0) AS m, COUNT(*) AS n FROM health_meditation "
            "WHERE user_id=? AND log_date>=? AND log_date<=?",
            (user["id"], start, end)).fetchone()
        return ok({"streak_days": streak, "minutes_7d": total["m"], "sessions_7d": total["n"],
                   "breathing_bn": BREATHING_STEPS_BN, "breathing_en": BREATHING_STEPS_EN})
    finally:
        conn.close()


# ---------- Daily steps (103) + screen break plan (117) ----------
# Steps come from the user: logged here, or pasted from the phone's
# health-app export (Apple Health / Google Health Connect export).
# The app never reads the phone's sensors. Goal changes are previewed
# first and start only after approval. Break reminders use the existing
# eye-break scheduler job; they never close any app.

_STEPS_IMPORT_RE = re.compile(
    r"(\d{4}-\d{2}-\d{2})\D+?(\d{1,6})\s*(?:steps|step|ধাপ)?", re.IGNORECASE)


def _steps_goal(conn, user_id):
    row = conn.execute("SELECT daily_goal FROM health_steps_goals WHERE user_id=?",
                       (user_id,)).fetchone()
    return row["daily_goal"] if row else None


def _steps_by_day(conn, user_id, since):
    rows = conn.execute(
        "SELECT log_date, SUM(value) AS steps FROM health_logs WHERE user_id=?"
        " AND kind='steps' AND log_date>=? GROUP BY log_date",
        (user_id, since)).fetchall()
    return {r["log_date"]: int(r["steps"]) for r in rows}


def _steps_streak(by_day, goal, ref):
    """Consecutive days ending today (or yesterday) with steps >= goal."""
    if not goal:
        return None
    cur = ref
    if by_day.get(cur.isoformat(), 0) < goal:
        cur = cur - timedelta(days=1)
    n = 0
    while by_day.get(cur.isoformat(), 0) >= goal:
        n += 1
        cur = cur - timedelta(days=1)
    return n


def steps_dashboard(h, user, body, query, params):
    """Feature 103: today's steps, goal, remaining steps, 7-day average
    and goal streak — from the user's own logs / pasted phone export."""
    conn = db.get_conn()
    try:
        today = date.today()
        since = (today - timedelta(days=6)).isoformat()
        by_day = _steps_by_day(conn, user["id"], since)
        goal = _steps_goal(conn, user["id"])
        today_steps = by_day.get(today.isoformat(), 0)
        days = [by_day.get((today - timedelta(days=i)).isoformat(), 0) for i in range(7)]
        avg = round(sum(days) / 7, 1)
        return ok({"today": today.isoformat(), "today_steps": today_steps,
                   "goal": goal,
                   "remaining": max(0, goal - today_steps) if goal else None,
                   "goal_met_today": bool(goal) and today_steps >= goal,
                   "avg_7d": avg, "days_7d": days,
                   "streak_days": _steps_streak(by_day, goal, today),
                   "note_bn": "ধাপের সংখ্যা আপনার নিজের লেখা বা ফোনের হেলথ-অ্যাপ এক্সপোর্ট থেকে আনা — অ্যাপ নিজে হাঁটা মাপে না।",
                   "note_en": "Step counts are logged by you or pasted from your phone's health-app export — the app does not measure walking itself."})
    finally:
        conn.close()


def steps_goal_draft(h, user, body, query, params):
    """Feature 103 (preview): show what a new daily goal would mean —
    today's remaining steps and how it compares with the 7-day average.
    Nothing is saved yet."""
    goal = clean_int(body.get("goal"), "goal", minimum=100, maximum=200000)
    conn = db.get_conn()
    try:
        today = date.today()
        since = (today - timedelta(days=6)).isoformat()
        by_day = _steps_by_day(conn, user["id"], since)
        today_steps = by_day.get(today.isoformat(), 0)
        # Average over the days actually logged (3 logged days average
        # 8000, not 24000/7) — otherwise a goal equal to the real
        # average is misread as "ambitious" (103-draft-8000).
        avg = round(sum(by_day.values()) / len(by_day), 1) if by_day else 0
        return ok({"goal": goal, "today_steps": today_steps,
                   "remaining_today": max(0, goal - today_steps),
                   "avg_7d": avg,
                   "verdict": ("above your 7-day average — ambitious" if goal > avg * 1.2
                               else "close to your 7-day average" if goal >= avg
                               else "below your 7-day average — an easy start"),
                   "preview": True,
                   "note": "Draft only — approve it to start tracking this goal."})
    finally:
        conn.close()


def steps_goal_set(h, user, body, query, params):
    """Feature 103 (approval): start tracking the daily steps goal."""
    goal = clean_int(body.get("goal"), "goal", minimum=100, maximum=200000)
    conn = db.get_conn()
    try:
        conn.execute(
            "INSERT INTO health_steps_goals (user_id, daily_goal) VALUES (?, ?)"
            " ON CONFLICT(user_id) DO UPDATE SET daily_goal=excluded.daily_goal,"
            " updated_at=datetime('now')", (user["id"], goal))
        audit_action(conn, user["id"], "health_steps_goal", "goal=%d" % goal)
        conn.commit()
        return ok({"goal": goal,
                   "note_bn": "দৈনিক লক্ষ্য চালু হয়েছে — এখন থেকে প্রতিদিনের হাঁটা এই লক্ষ্যের সাথে মিলিয়ে দেখা হবে।",
                   "note_en": "Daily goal started — your walking will now be counted against it."},
                  status=201)
    finally:
        conn.close()


def steps_import(h, user, body, query, params):
    """Feature 103 (phone export): paste the phone health app's step
    export — one 'YYYY-MM-DD, steps' per line, or a JSON list of
    {date, steps}. Dates already logged are skipped, never duplicated;
    unreadable lines are reported, never guessed."""
    text = clean_str(body.get("text"), 200000, required=True, name="text")
    parsed = []
    invalid = 0
    stripped = text.strip()
    if stripped.startswith("["):
        try:
            data = json.loads(stripped)
            if not isinstance(data, list):
                raise ValueError("JSON must be a list")
            for item in data:
                if not isinstance(item, dict):
                    invalid += 1
                    continue
                # One bad item counts as invalid — it must not abort
                # the whole import (103-import-json: "bad" date, -5
                # steps are invalid, the good row still imports).
                try:
                    d0 = clean_date(item.get("date") or item.get("log_date"), name="date")
                except ValueError:
                    invalid += 1
                    continue
                steps = item.get("steps")
                if d0 is None or not isinstance(steps, (int, float)) or isinstance(steps, bool) \
                        or steps < 0 or steps > 200000:
                    invalid += 1
                    continue
                parsed.append((d0, int(steps)))
        except (ValueError, json.JSONDecodeError):
            raise ValueError("invalid JSON export — paste 'YYYY-MM-DD, steps' lines or a JSON list of {date, steps}")
    else:
        for line in stripped.splitlines():
            line = line.strip()
            if not line:
                continue
            m = _STEPS_IMPORT_RE.search(line)
            if not m:
                invalid += 1
                continue
            try:
                datetime.strptime(m.group(1), "%Y-%m-%d")
            except ValueError:
                invalid += 1
                continue
            parsed.append((m.group(1), int(m.group(2))))
    if not parsed and invalid:
        raise ValueError("no readable step lines found — use 'YYYY-MM-DD, steps' per line")
    conn = db.get_conn()
    try:
        since = min(d for d, _ in parsed)
        existing = {r["log_date"] for r in conn.execute(
            "SELECT log_date FROM health_logs WHERE user_id=? AND kind='steps' AND log_date>=?",
            (user["id"], since)).fetchall()}
        imported, skipped = 0, 0
        for d0, steps in parsed:
            if d0 in existing:
                skipped += 1
                continue
            _insert_log(conn, user["id"], "steps", steps, None, d0,
                        note="imported from phone health export")
            existing.add(d0)
            imported += 1
        audit_action(conn, user["id"], "health_steps_import", "imported=%d skipped=%d" % (imported, skipped))
        conn.commit()
        return ok({"imported": imported, "skipped_existing": skipped,
                   "skipped_invalid": invalid,
                   "note": "Only dates you did not already log were added."}, status=201)
    finally:
        conn.close()


def screen_plan(h, user, body, query, params):
    """Feature 117 (preview): the week's screen-time report plus a
    break-plan draft — suggested eye-break times from the logged total.
    Nothing is scheduled until the plan is approved."""
    start, end = _week_bounds(7)
    conn = db.get_conn()
    try:
        total = conn.execute(
            "SELECT COALESCE(SUM(minutes),0) AS m FROM health_screen "
            "WHERE user_id=? AND log_date>=? AND log_date<=?",
            (user["id"], start, end)).fetchone()["m"]
        by_app = conn.execute(
            "SELECT COALESCE(app_name,'') AS app, COALESCE(SUM(minutes),0) AS m "
            "FROM health_screen WHERE user_id=? AND log_date>=? AND log_date<=? GROUP BY app "
            "ORDER BY m DESC", (user["id"], start, end)).fetchall()
        avg_day = total / 7.0
        if avg_day >= 300:
            times = ["11:00", "15:00", "18:00", "20:30"]
        elif avg_day >= 120:
            times = ["13:00", "17:00", "20:30"]
        else:
            times = ["17:00"]
        active = conn.execute(
            "SELECT COUNT(*) AS n FROM scheduler_jobs WHERE user_id=? AND kind='health_eye_break'"
            " AND status='pending'", (user["id"],)).fetchone()["n"]
        return ok({"week_start": start, "week_end": end, "total_minutes": total,
                   "avg_per_day": round(avg_day, 1),
                   "by_app": [{"app": r["app"], "minutes": r["m"]} for r in by_app],
                   "break_plan_draft": {"times": times, "duration": "20 seconds, look 20 feet away (20-20-20)",
                                        "note": "Suggested from your logged average of %.0f minutes/day." % avg_day},
                   "reminders_active": active,
                   "note_bn": "সময় আপনার নিজের লেখা — অ্যাপ কোনো অ্যাপ বন্ধ করে না, শুধু বিরতির রিমাইন্ডার দেয়।",
                   "note_en": "Minutes are self-reported — the app never closes any app, it only reminds you to take a break."})
    finally:
        conn.close()


def _next_run_at(hhmm, ref=None):
    """Next 'YYYY-MM-DD HH:MM:SS' for a daily HH:MM (today if still
    ahead, else tomorrow). Wall-clock, like the other health reminders."""
    ref = ref or datetime.now()
    h, m = int(hhmm[:2]), int(hhmm[3:5])
    dt = ref.replace(hour=h, minute=m, second=0, microsecond=0)
    if dt <= ref + timedelta(minutes=1):
        dt = dt + timedelta(days=1)
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def screen_break_plan(h, user, body, query, params):
    """Feature 117 (approval): start the break reminders — one daily
    eye-break job per chosen time (max 5). Replaces any previous
    break plan. Apps are never closed or blocked."""
    times = body.get("times")
    if not isinstance(times, list) or not times:
        raise ValueError("times must be a non-empty list of HH:MM values")
    if len(times) > 5:
        raise ValueError("at most 5 break times")
    times = [clean_hhmm(t, name="times[]") for t in times]
    times = sorted(set(times))
    conn = db.get_conn()
    try:
        conn.execute("DELETE FROM scheduler_jobs WHERE user_id=? AND kind='health_eye_break'",
                     (user["id"],))
        job_ids = []
        for t in times:
            jid = _schedule(conn, user["id"], "health_eye_break", {}, _next_run_at(t), repeat="daily")
            if jid:
                job_ids.append(jid)
        audit_action(conn, user["id"], "health_break_plan", ",".join(times))
        conn.commit()
        return ok({"times": times, "job_ids": job_ids,
                   "note_bn": "বিরতির রিমাইন্ডার চালু হয়েছে — অ্যাপ কিছু বন্ধ করে না।",
                   "note_en": "Break reminders started — no app is closed or blocked."}, status=201)
    finally:
        conn.close()


def screen_weekly(h, user, body, query, params):
    start, end = _week_bounds(7)
    conn = db.get_conn()
    try:
        total = conn.execute(
            "SELECT COALESCE(SUM(minutes),0) AS m, COUNT(*) AS n FROM health_screen "
            "WHERE user_id=? AND log_date>=? AND log_date<=?",
            (user["id"], start, end)).fetchone()
        by_app = conn.execute(
            "SELECT COALESCE(app_name,'') AS app, COALESCE(SUM(minutes),0) AS m "
            "FROM health_screen WHERE user_id=? AND log_date>=? AND log_date<=? GROUP BY app "
            "ORDER BY m DESC", (user["id"], start, end)).fetchall()
        return ok({"week_start": start, "week_end": end, "total_minutes": total["m"],
                   "avg_per_day": round(total["m"] / 7, 1), "entries": total["n"],
                   "by_app": [{"app": r["app"], "minutes": r["m"]} for r in by_app],
                   "note_bn": "সময় আপনার নিজের লেখা — অ্যাপ নিজে স্ক্রিন-সময় মাপে না।",
                   "note_en": "Minutes are self-reported — the app does not measure screen time itself."})
    finally:
        conn.close()


def walks_weekly(h, user, body, query, params):
    start, end = _week_bounds(7)
    conn = db.get_conn()
    try:
        total = conn.execute(
            "SELECT COALESCE(SUM(minutes),0) AS m, COUNT(*) AS n FROM health_walks "
            "WHERE user_id=? AND walk_date>=? AND walk_date<=?",
            (user["id"], start, end)).fetchone()
        steps = _avg(conn, user["id"], "steps", 7)
        return ok({"week_start": start, "week_end": end, "minutes_7d": total["m"],
                   "walks_7d": total["n"], "steps_avg_7d": steps[0]})
    finally:
        conn.close()


def meal_plan_to_grocery(h, user, body, query, params):
    """Copy a week's healthy-plan dishes into the grocery list (food module
    table — same DB). Dishes only; no quantities are invented."""
    week = clean_date(body.get("week_start"), name="week_start", required=True)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT DISTINCT dish FROM health_meal_plans WHERE user_id=? AND week_start=?",
            (user["id"], week)).fetchall()
        added = []
        for r in rows:
            cur = conn.execute(
                "INSERT INTO food_grocery (user_id, item, quantity) VALUES (?, ?, '')",
                (user["id"], r["dish"]))
            added.append({"id": cur.lastrowid, "item": r["dish"]})
        conn.commit()
        return ok({"added": added, "count": len(added)})
    finally:
        conn.close()


def generate_emergency_draft(h, user, body, query, params):
    """Build a family-notification DRAFT from the user's own emergency card
    + allergies. It is saved as a draft only — nothing is ever sent or called."""
    situation = clean_str(body.get("situation"), 500, required=True, name="situation")
    hospital = clean_str(body.get("hospital"), 200, name="hospital")
    conn = db.get_conn()
    try:
        card = conn.execute(
            "SELECT * FROM health_emergency WHERE user_id=?", (user["id"],)).fetchone()
        allergies = conn.execute(
            "SELECT name FROM health_allergies WHERE user_id=?", (user["id"],)).fetchall()
        bg = card["blood_group"] if card else ""
        contact = card["contact_name"] if card else ""
        cphone = card["contact_phone"] if card else ""
        al = ", ".join(a["name"] for a in allergies) or "none recorded"
        draft_en = ("EMERGENCY: %s. " % situation)
        if hospital:
            draft_en += "At/near %s. " % hospital
        draft_en += ("Blood group: %s. Allergies: %s. Emergency contact: %s (%s). "
                     "Please call 999 if urgent." % (bg or "not recorded", al, contact or "—", cphone or "—"))
        draft_bn = ("জরুরি: %s। " % situation)
        if hospital:
            draft_bn += "%s-এ/কাছে। " % hospital
        draft_bn += ("রক্তের গ্রুপ: %s। অ্যালার্জি: %s। জরুরি যোগাযোগ: %s (%s)। "
                     "জরুরি হলে ৯৯৯-এ কল করুন।" % (bg or "লেখা নেই", al, contact or "—", cphone or "—"))
        cur = conn.execute(
            "INSERT INTO health_emergency_drafts (user_id, situation, hospital, draft_text) "
            "VALUES (?, ?, ?, ?)", (user["id"], situation, hospital, draft_en))
        conn.commit()
        row = conn.execute("SELECT * FROM health_emergency_drafts WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row), "draft_en": draft_en, "draft_bn": draft_bn,
                   "note_bn": "এটি শুধু খসড়া — অ্যাপ নিজে কাউকে কল বা মেসেজ পাঠায় না।",
                   "note_en": "Draft only — the app never calls or messages anyone by itself."}, 201)
    finally:
        conn.close()


# ---------- scheduler ----------
HEALTH_SCHEDULED_KINDS = {
    "health_medicine_reminder", "health_vaccine_due", "health_walk_reminder",
    "health_dental_brush", "health_eye_break",
}


def schedule_v3(h, user, body, query, params):
    kind = clean_str(body.get("kind"), 100, required=True, name="kind")
    if kind not in HEALTH_SCHEDULED_KINDS:
        raise ValueError("unknown scheduled kind for health: %s" % kind)
    run_at = clean_str(body.get("run_at"), 19, required=True, name="run_at")
    try:
        _dt.strptime(run_at, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        raise ValueError("run_at must be YYYY-MM-DD HH:MM:SS")
    repeat = clean_enum(body.get("repeat"), ["once", "daily", "weekly"], name="repeat", default="once")
    payload = body.get("payload") or {}
    if not isinstance(payload, dict):
        raise ValueError("payload must be an object")
    conn = db.get_conn()
    try:
        jid = schedule_job(conn, user["id"], kind, payload, run_at, repeat)
        conn.commit()
        return ok({"job_id": jid, "kind": kind, "run_at": run_at, "repeat": repeat}, 201)
    finally:
        conn.close()


def list_scheduled_v3(h, user, body, query, params):
    conn = db.get_conn()
    try:
        conn.execute("CREATE TABLE IF NOT EXISTS scheduler_jobs (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, kind TEXT, payload TEXT, run_at TEXT, repeat TEXT, status TEXT, last_run TEXT, last_result TEXT, created_at TEXT)")
        rows = conn.execute(
            "SELECT * FROM scheduler_jobs WHERE user_id=? AND kind IN (%s) ORDER BY run_at"
            % ", ".join("?" * len(HEALTH_SCHEDULED_KINDS)),
            [user["id"]] + sorted(HEALTH_SCHEDULED_KINDS)).fetchall()
        return ok({"items": row_dicts(rows),
                   "note_bn": "রিমাইন্ডার শুধু সার্ভার চালু থাকলে কাজ করে।",
                   "note_en": "Reminders only fire while the server is running."})
    finally:
        conn.close()


def _remind(conn, user, title):
    conn.execute("INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
                 (user["id"], title, date.today().isoformat()))
    return {"notified": True, "title": title}


def _sched_medicine(conn, user, payload):
    row = conn.execute("SELECT * FROM health_medicines WHERE id=? AND user_id=? AND active=1",
                       (payload.get("medicine_id"), user["id"])).fetchone()
    if row is None:
        return {"notified": False, "reason": "medicine gone or inactive"}
    return _remind(conn, user, "💊 ওষুধের সময় / Medicine time: %s %s" % (row["name"], row["dose"] or ""))


def _sched_vaccine(conn, user, payload):
    row = conn.execute("SELECT * FROM health_vaccinations WHERE id=? AND user_id=?",
                       (payload.get("vaccination_id"), user["id"])).fetchone()
    if row is None or row["given_date"]:
        return {"notified": False, "reason": "vaccine gone or already given"}
    return _remind(conn, user, "💉 টিকার সময় আসছে / Vaccine due soon: %s — %s (due %s)" % (
        row["person"], row["vaccine"], row["due_date"] or "—"))


def _sched_walk(conn, user, payload):
    return _remind(conn, user, "🚶 সকালের হাঁটার সময় / Morning walk time%s" % (
        (" — %s" % payload.get("route")) if payload.get("route") else ""))


def _sched_brush(conn, user, payload):
    return _remind(conn, user, "🪥 দাঁত ব্রাশের সময় / Time to brush your teeth")


def _sched_eye(conn, user, payload):
    return _remind(conn, user, "👀 চোখের বিরতি / Eye break — look away from the screen for 20 seconds (20-20-20)")


SCHEDULED_ACTIONS = {
    "health_medicine_reminder": _sched_medicine,
    "health_vaccine_due": _sched_vaccine,
    "health_walk_reminder": _sched_walk,
    "health_dental_brush": _sched_brush,
    "health_eye_break": _sched_eye,
}

# Auto-schedule: vaccination due-date reminder (7 days before) and daily
# medicine reminders at the times the user entered when creating the record.
_orig_create_vaccinations = globals()["create_vaccinations"]


def create_vaccinations(h, user, body, query, params):
    status, payload = _orig_create_vaccinations(h, user, body, query, params)
    if status == 201:
        run_at = _due_run_at(payload["item"].get("due_date"), 7)
        if run_at:
            conn = db.get_conn()
            try:
                _schedule(conn, user["id"], "health_vaccine_due",
                          {"vaccination_id": payload["item"]["id"]}, run_at)
                conn.commit()
            finally:
                conn.close()
    return status, payload


_orig_create_medicine = globals()["create_medicine"]


def create_medicine(h, user, body, query, params):
    status, payload = _orig_create_medicine(h, user, body, query, params)
    if status == 201 and payload.get("item", {}).get("times"):
        times = [t.strip() for t in payload["item"]["times"].split(",") if t.strip()]
        # Schedule the NEXT dose time still in the future today; if all of
        # today's doses have passed, start tomorrow at the first dose time.
        # (Before: only the first time today was tried, so a medicine created
        # after that time got no daily job at all and reminders never fired.)
        run_at = None
        today = date.today()
        for t in times:
            cand = "%s %s:00" % (today.isoformat(), t)
            try:
                if _dt.strptime(cand, "%Y-%m-%d %H:%M:%S") > _dt.utcnow() + _td(minutes=1):
                    run_at = cand
                    break
            except ValueError:
                continue
        if run_at is None and times:
            run_at = "%s %s:00" % ((today + _td(days=1)).isoformat(), times[0])
        if run_at:
            conn = db.get_conn()
            try:
                _schedule(conn, user["id"], "health_medicine_reminder",
                          {"medicine_id": payload["item"]["id"]}, run_at, repeat="daily")
                conn.commit()
            finally:
                conn.close()
    return status, payload

ROUTES.extend([
    ("GET", "/api/v2/health/lab-reports/compare", "lab_compare"),
    ("GET", "/api/v2/health/food-diary/weekly", "food_diary_weekly"),
    ("GET", "/api/v2/health/mood/weekly", "mood_weekly"),
    ("GET", "/api/v2/health/meditation/streak", "meditation_streak"),
    ("GET", "/api/v2/health/screen/weekly", "screen_weekly"),
    ("GET", "/api/v2/health/steps", "steps_dashboard"),
    ("POST", "/api/v2/health/steps/goal-draft", "steps_goal_draft"),
    ("POST", "/api/v2/health/steps/goal", "steps_goal_set"),
    ("POST", "/api/v2/health/steps/import", "steps_import"),
    ("GET", "/api/v2/health/screen/plan", "screen_plan"),
    ("POST", "/api/v2/health/screen/break-plan", "screen_break_plan"),
    ("GET", "/api/v2/health/walks/weekly", "walks_weekly"),
    ("POST", "/api/v2/health/meal-plans/to-grocery", "meal_plan_to_grocery"),
    ("POST", "/api/v2/health/emergency-drafts/generate", "generate_emergency_draft"),
    ("POST", "/api/v2/health/schedule", "schedule_v3"),
    ("GET", "/api/v2/health/scheduled", "list_scheduled_v3"),
])

# ---------- v3 AI intents ----------
def ai_mood_add(conn, user_id, message, lang):
    low = str(message).lower()
    mood = None
    if any(w in low for w in ["ভালো লাগছে", "ভালো আছি", "মন ভালো", "happy", "feeling good", "feeling great"]):
        mood = "good"
    elif any(w in low for w in ["মন খারাপ", "খারাপ লাগছে", "sad", "feeling bad", "feeling low", "stressed"]):
        mood = "bad"
    elif any(w in low for w in ["মোটামুটি", "okay", "feeling ok", "feeling okay"]):
        mood = "ok"
    if mood is None:
        return None
    return {"intent": "health_mood_add",
            "reply": _t("মনের অবস্থা লিখে রাখব? (%s) — সাথে গভীর শ্বাসের ব্যায়ামও আছে। অনুমোদন দিলে সংরক্ষণ হবে।" % mood,
                        "Shall I log your mood? (%s) — there's a breathing exercise too. I'll save it once you approve." % mood, lang),
            "sources": [],
            "preview": {"kind": "health_mood_add",
                        "summary": "Mood: %s" % mood,
                        "payload": {"mood": mood, "log_date": _today()}}}


def ai_vaccine_list(conn, user_id, message, lang):
    rows = conn.execute(
        "SELECT * FROM health_vaccinations WHERE user_id=? AND given_date IS NULL "
        "ORDER BY due_date", (user_id,)).fetchall()
    if not rows:
        return {"intent": "health_vaccine_list",
                "reply": _t("বাকি কোনো টিকা লেখা নেই।", "No pending vaccinations recorded.", lang),
                "sources": [], "preview": None}
    lines = ["%s — %s (due %s)" % (r["person"], r["vaccine"], r["due_date"] or "—") for r in rows]
    return {"intent": "health_vaccine_list",
            "reply": _t("বাকি টিকা:\n" + "\n".join(lines),
                        "Pending vaccinations:\n" + "\n".join(lines), lang),
            "sources": [], "preview": None}


def ai_walk_add(conn, user_id, message, lang):
    mins = _num(re.search(r"(\d+)\s*(min|মিনিট)", str(message).translate(BN_DIGITS), re.I).group(0)) \
        if re.search(r"(\d+)\s*(min|মিনিট)", str(message).translate(BN_DIGITS), re.I) else None
    if mins is None:
        return None
    return {"intent": "health_walk_add",
            "reply": _t("সকালের হাঁটা লিখে রাখব? %d মিনিট।" % int(mins),
                        "Log this morning walk? %d minutes." % int(mins), lang),
            "sources": [],
            "preview": {"kind": "health_walk_add",
                        "summary": "Walk: %d min" % int(mins),
                        "payload": {"walk_date": _today(), "minutes": int(mins)}}}


def execute_mood_add(conn, user, payload):
    mood = clean_enum(payload.get("mood"), ["good", "ok", "bad"], name="mood")
    log_date = clean_date(payload.get("log_date"), name="log_date") or _today()
    cur = conn.execute(
        "INSERT INTO health_mood (user_id, mood, log_date) VALUES (?, ?, ?)",
        (user["id"], mood, log_date))
    return {"id": cur.lastrowid, "mood": mood}


def execute_walk_add(conn, user, payload):
    walk_date = clean_date(payload.get("walk_date"), name="walk_date") or _today()
    minutes = clean_int(payload.get("minutes"), name="minutes", minimum=1, maximum=600)
    cur = conn.execute(
        "INSERT INTO health_walks (user_id, walk_date, minutes) VALUES (?, ?, ?)",
        (user["id"], walk_date, minutes))
    return {"id": cur.lastrowid, "minutes": minutes}


def execute_vaccine_add(conn, user, payload):
    person = clean_str(payload.get("person"), 200, required=True, name="person")
    vaccine = clean_str(payload.get("vaccine"), 200, required=True, name="vaccine")
    due = clean_date(payload.get("due_date"), name="due_date")
    cur = conn.execute(
        "INSERT INTO health_vaccinations (user_id, person, vaccine, due_date) VALUES (?, ?, ?, ?)",
        (user["id"], person, vaccine, due))
    return {"id": cur.lastrowid, "vaccine": vaccine}


AI_INTENTS.extend([
    {"name": "health_mood_add", "bn": ["মন ভালো", "মন খারাপ", "মন ভালো লাগছে"],
     "en": ["feeling good", "feeling bad", "feeling low", "feeling ok", "feeling great", "stressed"], "fn": "ai_mood_add"},
    {"name": "health_vaccine_list", "bn": ["বাকি টিকা", "টিকার তালিকা"],
     "en": ["pending vaccines", "vaccine list", "vaccination due"], "fn": "ai_vaccine_list"},
    {"name": "health_walk_add", "bn": ["সকালে হেঁটেছি", "হাঁটলাম"],
     "en": ["morning walk", "walked this morning"], "fn": "ai_walk_add"},
])
PREVIEW_EXECUTORS.update({
    "health_mood_add": execute_mood_add,
    "health_walk_add": execute_walk_add,
    "health_vaccine_add": execute_vaccine_add,
})

# Literal routes (e.g. /lab-reports/compare) must win over /{id} routes
# at the same depth: sort ROUTES so fewer parameters come first (stable).
ROUTES.sort(key=lambda r: r[1].count("{"))
