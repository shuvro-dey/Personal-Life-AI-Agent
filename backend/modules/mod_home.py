"""Home & smart home (local-only parts). Category 9, features 201-205, 209,
212-215, 217-225.

Household inventory + warranties, maintenance reminders (linked to v1
reminders), utility meter readings with usage/bill estimates (labelled
"estimate — check your actual bill"), chore rota, family member roles,
rent record, load-shedding schedules (user-entered), issue log, checklists,
monthly home-expense report from the real v1 expenses table.
No smart-home hardware control: that needs real devices (Phase 3).
"""
import calendar as _cal
import re
from datetime import date, timedelta

import db
from modules._common import (
    ok, err, clean_str, clean_int, clean_float, clean_date, clean_enum,
    clean_hhmm, page_params, own_row, audit_action, row_dicts,
)

META = {
    "slug": "home",
    "title_bn": "বাড়ি", "title_en": "Home",
    "group_bn": "বাড়ি", "group_en": "Home",
    "icon": "🏠",
    "features": [201, 202, 203, 204, 205, 209, 212, 213, 214, 215, 217, 218, 219, 220, 221, 222, 223, 224, 225],
}

TABLES = [
    """CREATE TABLE IF NOT EXISTS home_inventory (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        item TEXT NOT NULL, room TEXT NOT NULL DEFAULT '',
        quantity INTEGER NOT NULL DEFAULT 1, purchase_date TEXT,
        warranty_until TEXT, category TEXT NOT NULL DEFAULT 'other',
        note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS home_maintenance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        task TEXT NOT NULL, appliance TEXT NOT NULL DEFAULT '',
        kind TEXT NOT NULL DEFAULT 'maintenance',
        last_done TEXT, next_due TEXT, frequency_days INTEGER,
        reminder_id INTEGER, note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS home_meters (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        utility TEXT NOT NULL, reading REAL NOT NULL, reading_date TEXT,
        rate_per_unit REAL, note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS home_chores (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        chore TEXT NOT NULL, assigned_to TEXT NOT NULL DEFAULT '',
        day_of_week TEXT NOT NULL DEFAULT 'all', done INTEGER NOT NULL DEFAULT 0,
        week_start TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS home_members (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL, role TEXT NOT NULL DEFAULT '',
        age_group TEXT NOT NULL DEFAULT 'adult', note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS home_schedules (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'load_shedding',
        days TEXT NOT NULL DEFAULT '', time_from TEXT NOT NULL DEFAULT '',
        time_to TEXT NOT NULL DEFAULT '', note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS home_issues (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL, detail TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'open',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS home_rent (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        landlord TEXT NOT NULL DEFAULT '', amount REAL NOT NULL DEFAULT 0,
        due_day INTEGER NOT NULL DEFAULT 1, note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS home_checklists (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        kind TEXT NOT NULL DEFAULT 'other', title TEXT NOT NULL,
        done INTEGER NOT NULL DEFAULT 0,
        due_date TEXT, calendar_event_id INTEGER,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]

ROUTES = [
    ("GET", "/api/v2/home/inventory", "list_inventory"),
    ("POST", "/api/v2/home/inventory", "create_inventory"),
    ("GET", "/api/v2/home/inventory/{id}", "get_inventory"),
    ("PUT", "/api/v2/home/inventory/{id}", "update_inventory"),
    ("DELETE", "/api/v2/home/inventory/{id}", "delete_inventory"),
    ("GET", "/api/v2/home/maintenance", "list_maintenance"),
    ("POST", "/api/v2/home/maintenance", "create_maintenance"),
    ("GET", "/api/v2/home/maintenance/{id}", "get_maintenance"),
    ("PUT", "/api/v2/home/maintenance/{id}", "update_maintenance"),
    ("DELETE", "/api/v2/home/maintenance/{id}", "delete_maintenance"),
    ("POST", "/api/v2/home/maintenance/{id}/remind", "maintenance_remind"),
    ("GET", "/api/v2/home/meters", "list_meters"),
    ("POST", "/api/v2/home/meters", "create_meter"),
    ("DELETE", "/api/v2/home/meters/{id}", "delete_meter"),
    ("GET", "/api/v2/home/chores", "list_chores"),
    ("POST", "/api/v2/home/chores", "create_chore"),
    ("PUT", "/api/v2/home/chores/{id}", "update_chore"),
    ("DELETE", "/api/v2/home/chores/{id}", "delete_chore"),
    ("GET", "/api/v2/home/members", "list_members"),
    ("POST", "/api/v2/home/members", "create_member"),
    ("PUT", "/api/v2/home/members/{id}", "update_member"),
    ("DELETE", "/api/v2/home/members/{id}", "delete_member"),
    ("GET", "/api/v2/home/schedules", "list_schedules"),
    ("POST", "/api/v2/home/schedules", "create_schedule"),
    ("PUT", "/api/v2/home/schedules/{id}", "update_schedule"),
    ("DELETE", "/api/v2/home/schedules/{id}", "delete_schedule"),
    ("GET", "/api/v2/home/issues", "list_issues"),
    ("POST", "/api/v2/home/issues", "create_issue"),
    ("GET", "/api/v2/home/issues/{id}", "get_issue"),
    ("PUT", "/api/v2/home/issues/{id}", "update_issue"),
    ("DELETE", "/api/v2/home/issues/{id}", "delete_issue"),
    ("GET", "/api/v2/home/rent", "list_rent"),
    ("POST", "/api/v2/home/rent", "create_rent"),
    ("PUT", "/api/v2/home/rent/{id}", "update_rent"),
    ("DELETE", "/api/v2/home/rent/{id}", "delete_rent"),
    ("GET", "/api/v2/home/checklists", "list_checklists"),
    ("POST", "/api/v2/home/checklists", "create_checklist"),
    ("PUT", "/api/v2/home/checklists/{id}", "update_checklist"),
    ("DELETE", "/api/v2/home/checklists/{id}", "delete_checklist"),
    ("GET", "/api/v2/home/energy-tips", "energy_tips"),
    ("GET", "/api/v2/home/monthly-report", "monthly_report"),
]

UTILITIES = ["electricity", "water", "gas"]
INV_CATS = ["appliance", "furniture", "gas", "electronics", "solar_ips", "other"]
MAINT_KINDS = ["maintenance", "pest", "garden", "repair", "cleaning", "other"]
DAYS = ["all", "mon", "tue", "wed", "thu", "fri", "sat", "sun"]
AGE_GROUPS = ["adult", "child", "elderly"]
CHECK_KINDS = ["moving", "guest", "declutter", "safety", "other"]
SCHED_KINDS = ["load_shedding", "other"]
MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
TIME_RE = re.compile(r"^\d{2}:\d{2}$")


def _upd(conn, table, row_id, user_id, d):
    sets = ", ".join("%s=?" % k for k in d)
    conn.execute("UPDATE %s SET %s WHERE id=? AND user_id=?" % (table, sets),
                 tuple(d.values()) + (row_id, user_id))
    conn.commit()
    return dict(conn.execute("SELECT * FROM %s WHERE id=?" % table, (row_id,)).fetchone())


def _week_monday():
    return (date.today() - timedelta(days=date.today().weekday())).isoformat()


# ---------- inventory ----------

def _inv_payload(body, partial=False):
    d = {}
    if not partial or body.get("item") is not None:
        d["item"] = clean_str(body.get("item"), 200, required=not partial, name="item")
    if body.get("room") is not None:
        d["room"] = clean_str(body.get("room"), 100, name="room")
    if body.get("quantity") is not None:
        d["quantity"] = clean_int(body.get("quantity"), "quantity", minimum=0, maximum=10000)
    if body.get("purchase_date") not in (None, ""):
        d["purchase_date"] = clean_date(body.get("purchase_date"), "purchase_date")
    if body.get("warranty_until") not in (None, ""):
        d["warranty_until"] = clean_date(body.get("warranty_until"), "warranty_until")
    if not partial or body.get("category") is not None:
        d["category"] = clean_enum(body.get("category"), INV_CATS, name="category", default="other")
    if body.get("note") is not None:
        d["note"] = clean_str(body.get("note"), 2000, name="note")
    return d


def _inv_view(row):
    """Inventory row + computed warranty_days_left (same in list/create/
    get/update — the list used to be the only place that computed it)."""
    d = dict(row)
    d["warranty_days_left"] = None
    if d.get("warranty_until"):
        try:
            d["warranty_days_left"] = (date.fromisoformat(d["warranty_until"]) - date.today()).days
        except ValueError:
            pass
    return d


def list_inventory(h, user, body, query, params):
    limit, offset = page_params(query)
    room = (query.get("room", [""])[0] or "").strip()
    category = (query.get("category", [""])[0] or "").strip()
    conn = db.get_conn()
    try:
        sql = "SELECT * FROM home_inventory WHERE user_id=? "
        args = [user["id"]]
        if room:
            sql += "AND room=? "
            args.append(room)
        if category:
            sql += "AND category=? "
            args.append(category)
        rows = conn.execute(sql + "ORDER BY room ASC, item ASC LIMIT ? OFFSET ?",
                            args + [limit, offset]).fetchall()
        return ok({"items": [_inv_view(r) for r in rows]})
    finally:
        conn.close()


def create_inventory(h, user, body, query, params):
    d = _inv_payload(body)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO home_inventory (user_id, item, room, quantity, purchase_date, warranty_until, category, note) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], d["item"], d.get("room", ""), d.get("quantity", 1),
             d.get("purchase_date"), d.get("warranty_until"), d.get("category", "other"), d.get("note", "")))
        conn.commit()
        row = conn.execute("SELECT * FROM home_inventory WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": _inv_view(row)}, status=201)
    finally:
        conn.close()


def get_inventory(h, user, body, query, params):
    iid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        return ok({"item": _inv_view(own_row(conn, "home_inventory", iid, user["id"]))})
    finally:
        conn.close()


def update_inventory(h, user, body, query, params):
    iid = clean_int(params["id"], "id", minimum=1)
    d = _inv_payload(body, partial=True)
    if not d:
        raise ValueError("nothing to update")
    conn = db.get_conn()
    try:
        own_row(conn, "home_inventory", iid, user["id"])
        return ok({"item": _inv_view(_upd(conn, "home_inventory", iid, user["id"], d))})
    finally:
        conn.close()


def delete_inventory(h, user, body, query, params):
    iid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "home_inventory", iid, user["id"])
        conn.execute("DELETE FROM home_inventory WHERE id=? AND user_id=?", (iid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------- maintenance ----------

def _maint_payload(body, partial=False):
    d = {}
    if not partial or body.get("task") is not None:
        d["task"] = clean_str(body.get("task"), 200, required=not partial, name="task")
    if body.get("appliance") is not None:
        d["appliance"] = clean_str(body.get("appliance"), 200, name="appliance")
    if not partial or body.get("kind") is not None:
        d["kind"] = clean_enum(body.get("kind"), MAINT_KINDS, name="kind", default="maintenance")
    if body.get("last_done") not in (None, ""):
        d["last_done"] = clean_date(body.get("last_done"), "last_done")
    if body.get("next_due") not in (None, ""):
        d["next_due"] = clean_date(body.get("next_due"), "next_due")
    if body.get("frequency_days") not in (None, ""):
        d["frequency_days"] = clean_int(body.get("frequency_days"), "frequency_days", minimum=1, maximum=3650)
    if body.get("note") is not None:
        d["note"] = clean_str(body.get("note"), 2000, name="note")
    return d


def _maint_view(row):
    d = dict(row)
    d["days_to_due"] = None
    if d.get("next_due"):
        try:
            d["days_to_due"] = (date.fromisoformat(d["next_due"]) - date.today()).days
        except ValueError:
            pass
    d["overdue"] = d["days_to_due"] is not None and d["days_to_due"] < 0
    return d


def list_maintenance(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM home_maintenance WHERE user_id=? ORDER BY next_due ASC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": [_maint_view(r) for r in rows]})
    finally:
        conn.close()


def create_maintenance(h, user, body, query, params):
    d = _maint_payload(body)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO home_maintenance (user_id, task, appliance, kind, last_done, next_due, frequency_days, note) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], d["task"], d.get("appliance", ""), d.get("kind", "maintenance"),
             d.get("last_done"), d.get("next_due"), d.get("frequency_days"), d.get("note", "")))
        conn.commit()
        row = conn.execute("SELECT * FROM home_maintenance WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"task": _maint_view(row)}, status=201)
    finally:
        conn.close()


def get_maintenance(h, user, body, query, params):
    mid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        return ok({"task": _maint_view(own_row(conn, "home_maintenance", mid, user["id"]))})
    finally:
        conn.close()


def update_maintenance(h, user, body, query, params):
    mid = clean_int(params["id"], "id", minimum=1)
    d = _maint_payload(body, partial=True)
    if not d:
        raise ValueError("nothing to update")
    conn = db.get_conn()
    try:
        own_row(conn, "home_maintenance", mid, user["id"])
        return ok({"task": _maint_view(_upd(conn, "home_maintenance", mid, user["id"], d))})
    finally:
        conn.close()


def delete_maintenance(h, user, body, query, params):
    mid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "home_maintenance", mid, user["id"])
        conn.execute("DELETE FROM home_maintenance WHERE id=? AND user_id=?", (mid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def maintenance_remind(h, user, body, query, params):
    """Link a maintenance task to a v1 reminder (ID 209)."""
    mid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        task = own_row(conn, "home_maintenance", mid, user["id"])
        due = task.get("next_due") or ""
        title = "Home: %s%s" % (task["task"], (" (%s)" % task["appliance"]) if task.get("appliance") else "")
        cur = conn.execute("INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
                           (user["id"], title, due or None))
        conn.execute("UPDATE home_maintenance SET reminder_id=? WHERE id=? AND user_id=?",
                     (cur.lastrowid, mid, user["id"]))
        audit_action(conn, user["id"], "home_maintenance_remind", title[:200])
        conn.commit()
        row = conn.execute("SELECT * FROM reminders WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"reminder": dict(row)}, status=201)
    finally:
        conn.close()


# ---------- meters ----------

def list_meters(h, user, body, query, params):
    utility = (query.get("utility", [""])[0] or "").strip()
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        sql = "SELECT * FROM home_meters WHERE user_id=? "
        args = [user["id"]]
        if utility:
            sql += "AND utility=? "
            args.append(clean_enum(utility, UTILITIES, name="utility"))
        rows = conn.execute(sql + "ORDER BY utility ASC, COALESCE(reading_date, date(created_at)) ASC, id ASC LIMIT ? OFFSET ?",
                            args + [limit, offset]).fetchall()
        items = [dict(r) for r in rows]
        # usage + bill estimate vs previous reading of same utility
        prev = {}
        for it in items:
            u = it["utility"]
            if u in prev:
                p = prev[u]
                it["usage"] = round(it["reading"] - p["reading"], 2)
                rate = it.get("rate_per_unit") or p.get("rate_per_unit")
                it["bill_estimate"] = round(it["usage"] * rate, 2) if rate and it["usage"] >= 0 else None
            else:
                it["usage"] = None
                it["bill_estimate"] = None
            prev[u] = it
        return ok({"items": items,
                   "note_en": "Usage = this reading minus the previous one. Bill figures are estimates — check your actual bill.",
                   "note_bn": "ব্যবহার = এই রিডিং − আগের রিডিং। বিলের অঙ্ক অনুমান — আসল বিল যাচাই করুন।"})
    finally:
        conn.close()


def create_meter(h, user, body, query, params):
    utility = clean_enum(body.get("utility"), UTILITIES, name="utility")
    reading = clean_float(body.get("reading"), "reading", minimum=0, maximum=100000000)
    reading_date = clean_date(body.get("reading_date"), "reading_date")
    rate = None
    if body.get("rate_per_unit") not in (None, ""):
        rate = clean_float(body.get("rate_per_unit"), "rate_per_unit", minimum=0, maximum=100000)
    note = clean_str(body.get("note"), 1000, name="note")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO home_meters (user_id, utility, reading, reading_date, rate_per_unit, note) VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], utility, reading, reading_date, rate, note))
        conn.commit()
        row = conn.execute("SELECT * FROM home_meters WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"meter": dict(row)}, status=201)
    finally:
        conn.close()


def delete_meter(h, user, body, query, params):
    mid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "home_meters", mid, user["id"])
        conn.execute("DELETE FROM home_meters WHERE id=? AND user_id=?", (mid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------- chores ----------

def _chore_view(row):
    d = dict(row)
    # new week -> done resets (weekly view)
    if d.get("week_start") != _week_monday():
        d["done"] = 0
    return d


def list_chores(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM home_chores WHERE user_id=? ORDER BY day_of_week ASC, id ASC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": [_chore_view(r) for r in rows], "week_start": _week_monday()})
    finally:
        conn.close()


def create_chore(h, user, body, query, params):
    chore = clean_str(body.get("chore"), 200, required=True, name="chore")
    assigned = clean_str(body.get("assigned_to"), 200, name="assigned_to")
    day = clean_enum(body.get("day_of_week"), DAYS, name="day_of_week", default="all")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO home_chores (user_id, chore, assigned_to, day_of_week, week_start) VALUES (?, ?, ?, ?, ?)",
            (user["id"], chore, assigned, day, _week_monday()))
        conn.commit()
        row = conn.execute("SELECT * FROM home_chores WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"chore": _chore_view(row)}, status=201)
    finally:
        conn.close()


def update_chore(h, user, body, query, params):
    cid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "home_chores", cid, user["id"])
        updates = {}
        if body.get("done") is not None:
            updates["done"] = 1 if body.get("done") in (1, True, "1", "true") else 0
            updates["week_start"] = _week_monday()
        if body.get("chore") is not None:
            updates["chore"] = clean_str(body.get("chore"), 200, required=True, name="chore")
        if body.get("assigned_to") is not None:
            updates["assigned_to"] = clean_str(body.get("assigned_to"), 200, name="assigned_to")
        if body.get("day_of_week") is not None:
            updates["day_of_week"] = clean_enum(body.get("day_of_week"), DAYS, name="day_of_week")
        if not updates:
            raise ValueError("nothing to update")
        return ok({"chore": _chore_view(_upd(conn, "home_chores", cid, user["id"], updates))})
    finally:
        conn.close()


def delete_chore(h, user, body, query, params):
    cid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "home_chores", cid, user["id"])
        conn.execute("DELETE FROM home_chores WHERE id=? AND user_id=?", (cid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------- members ----------

def _member_payload(body, partial=False):
    d = {}
    if not partial or body.get("name") is not None:
        d["name"] = clean_str(body.get("name"), 200, required=not partial, name="name")
    if body.get("role") is not None:
        d["role"] = clean_str(body.get("role"), 200, name="role")
    if not partial or body.get("age_group") is not None:
        d["age_group"] = clean_enum(body.get("age_group"), AGE_GROUPS, name="age_group", default="adult")
    if body.get("note") is not None:
        d["note"] = clean_str(body.get("note"), 2000, name="note")
    return d


def list_members(h, user, body, query, params):
    limit, offset = page_params(query)
    age_group = (query.get("age_group", [""])[0] or "").strip()
    conn = db.get_conn()
    try:
        sql = "SELECT * FROM home_members WHERE user_id=? "
        args = [user["id"]]
        if age_group in AGE_GROUPS:
            sql += "AND age_group=? "
            args.append(age_group)
        rows = conn.execute(
            sql + "ORDER BY id ASC LIMIT ? OFFSET ?",
            args + [limit, offset]).fetchall()
        return ok({"items": row_dicts(rows),
                   "note_en": "Stored for this user only — never shared.",
                   "note_bn": "শুধু আপনার জন্য সংরক্ষিত — কারো সঙ্গে শেয়ার হয় না।"})
    finally:
        conn.close()


def create_member(h, user, body, query, params):
    d = _member_payload(body)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO home_members (user_id, name, role, age_group, note) VALUES (?, ?, ?, ?, ?)",
            (user["id"], d["name"], d.get("role", ""), d.get("age_group", "adult"), d.get("note", "")))
        conn.commit()
        row = conn.execute("SELECT * FROM home_members WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"member": dict(row)}, status=201)
    finally:
        conn.close()


def update_member(h, user, body, query, params):
    mid = clean_int(params["id"], "id", minimum=1)
    d = _member_payload(body, partial=True)
    if not d:
        raise ValueError("nothing to update")
    conn = db.get_conn()
    try:
        own_row(conn, "home_members", mid, user["id"])
        return ok({"member": _upd(conn, "home_members", mid, user["id"], d)})
    finally:
        conn.close()


def delete_member(h, user, body, query, params):
    mid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "home_members", mid, user["id"])
        conn.execute("DELETE FROM home_members WHERE id=? AND user_id=?", (mid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------- schedules (load-shedding etc., user-entered) ----------

def _sched_payload(body, partial=False):
    d = {}
    if not partial or body.get("title") is not None:
        d["title"] = clean_str(body.get("title"), 200, required=not partial, name="title")
    if not partial or body.get("kind") is not None:
        d["kind"] = clean_enum(body.get("kind"), SCHED_KINDS, name="kind", default="load_shedding")
    if body.get("days") is not None:
        d["days"] = clean_str(body.get("days"), 100, name="days")
    for f in ("time_from", "time_to"):
        if body.get(f) not in (None, ""):
            d[f] = clean_hhmm(body.get(f), name=f)
    if body.get("note") is not None:
        d["note"] = clean_str(body.get("note"), 1000, name="note")
    return d


def list_schedules(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM home_schedules WHERE user_id=? ORDER BY id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows),
                   "note_en": "Schedules are entered by you — this app has no live load-shedding feed.",
                   "note_bn": "সময়সূচি আপনার দেওয়া — লাইভ লোডশেডিং তথ্য এখানে নেই।"})
    finally:
        conn.close()


def create_schedule(h, user, body, query, params):
    d = _sched_payload(body)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO home_schedules (user_id, title, kind, days, time_from, time_to, note) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user["id"], d["title"], d.get("kind", "load_shedding"), d.get("days", ""),
             d.get("time_from", ""), d.get("time_to", ""), d.get("note", "")))
        conn.commit()
        row = conn.execute("SELECT * FROM home_schedules WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"schedule": dict(row)}, status=201)
    finally:
        conn.close()


def update_schedule(h, user, body, query, params):
    sid = clean_int(params["id"], "id", minimum=1)
    d = _sched_payload(body, partial=True)
    if not d:
        raise ValueError("nothing to update")
    conn = db.get_conn()
    try:
        own_row(conn, "home_schedules", sid, user["id"])
        return ok({"schedule": _upd(conn, "home_schedules", sid, user["id"], d)})
    finally:
        conn.close()


def delete_schedule(h, user, body, query, params):
    sid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "home_schedules", sid, user["id"])
        conn.execute("DELETE FROM home_schedules WHERE id=? AND user_id=?", (sid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------- issues ----------

def _issue_payload(body, partial=False):
    d = {}
    if not partial or body.get("title") is not None:
        d["title"] = clean_str(body.get("title"), 200, required=not partial, name="title")
    if body.get("detail") is not None:
        d["detail"] = clean_str(body.get("detail"), 2000, name="detail")
    if not partial or body.get("status") is not None:
        d["status"] = clean_enum(body.get("status"), ["open", "resolved"], name="status", default="open")
    return d


def list_issues(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM home_issues WHERE user_id=? ORDER BY id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def get_issue(h, user, body, query, params):
    iid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        return ok({"issue": own_row(conn, "home_issues", iid, user["id"])})
    finally:
        conn.close()


def create_issue(h, user, body, query, params):
    d = _issue_payload(body)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO home_issues (user_id, title, detail, status) VALUES (?, ?, ?, ?)",
            (user["id"], d["title"], d.get("detail", ""), d.get("status", "open")))
        conn.commit()
        row = conn.execute("SELECT * FROM home_issues WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"issue": dict(row)}, status=201)
    finally:
        conn.close()


def update_issue(h, user, body, query, params):
    iid = clean_int(params["id"], "id", minimum=1)
    d = _issue_payload(body, partial=True)
    if not d:
        raise ValueError("nothing to update")
    conn = db.get_conn()
    try:
        own_row(conn, "home_issues", iid, user["id"])
        return ok({"issue": _upd(conn, "home_issues", iid, user["id"], d)})
    finally:
        conn.close()


def delete_issue(h, user, body, query, params):
    iid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "home_issues", iid, user["id"])
        conn.execute("DELETE FROM home_issues WHERE id=? AND user_id=?", (iid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------- rent ----------

def _rent_payload(body, partial=False):
    d = {}
    if body.get("landlord") is not None:
        d["landlord"] = clean_str(body.get("landlord"), 200, name="landlord")
    if body.get("amount") not in (None, ""):
        d["amount"] = clean_float(body.get("amount"), "amount", minimum=0, maximum=100000000)
    if body.get("due_day") is not None:
        d["due_day"] = clean_int(body.get("due_day"), "due_day", minimum=1, maximum=31)
    if body.get("note") is not None:
        d["note"] = clean_str(body.get("note"), 2000, name="note")
    return d


def _rent_reminder_dates(due_day, today=None):
    """(due date, reminder date) for the next rent cycle whose 3-days-before
    reminder is still in the future. Feature 203: remind 3 days before rent
    is due. due_day is clamped to the month's last day (31 -> 28 Feb)."""
    today = today or date.today()
    for offset in range(0, 4):
        y = today.year + (today.month - 1 + offset) // 12
        m = (today.month - 1 + offset) % 12 + 1
        last = _cal.monthrange(y, m)[1]
        due = date(y, m, min(due_day, last))
        rem = due - timedelta(days=3)
        if rem >= today:
            return due, rem
    return None, None


def _sync_rent_reminder(conn, user_id, rent):
    """Keep one pending reminders-table row per rent record (feature 203).
    The title carries the rent id so create/update/delete stay in sync;
    the amount + due date in the title ARE the payment-draft preview.
    Nothing is ever paid by the app. Done reminders are left as history."""
    rid = rent["id"]
    conn.execute(
        "DELETE FROM reminders WHERE user_id=? AND done=0 AND title LIKE ?",
        (user_id, "ভাড়া #%d: %%" % rid))
    due, rem = _rent_reminder_dates(rent.get("due_day") or 1)
    if rem is None:
        return
    title = "ভাড়া #%d: %s — ৳%s (পরিশোধের তারিখ %s)" % (
        rid, rent.get("landlord") or "", ("%g" % (rent.get("amount") or 0)),
        due.strftime("%Y-%m-%d"))
    conn.execute(
        "INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
        (user_id, title, rem.strftime("%Y-%m-%d 09:00:00")))


def list_rent(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM home_rent WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_rent(h, user, body, query, params):
    d = _rent_payload(body)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO home_rent (user_id, landlord, amount, due_day, note) VALUES (?, ?, ?, ?, ?)",
            (user["id"], d.get("landlord", ""), d.get("amount", 0), d.get("due_day", 1), d.get("note", "")))
        conn.commit()
        row = conn.execute("SELECT * FROM home_rent WHERE id=?", (cur.lastrowid,)).fetchone()
        _sync_rent_reminder(conn, user["id"], dict(row))
        conn.commit()
        return ok({"rent": dict(row)}, status=201)
    finally:
        conn.close()


def update_rent(h, user, body, query, params):
    rid = clean_int(params["id"], "id", minimum=1)
    d = _rent_payload(body, partial=True)
    if not d:
        raise ValueError("nothing to update")
    conn = db.get_conn()
    try:
        own_row(conn, "home_rent", rid, user["id"])
        row = _upd(conn, "home_rent", rid, user["id"], d)
        _sync_rent_reminder(conn, user["id"], row)
        conn.commit()
        return ok({"rent": row})
    finally:
        conn.close()


def delete_rent(h, user, body, query, params):
    rid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "home_rent", rid, user["id"])
        conn.execute("DELETE FROM home_rent WHERE id=? AND user_id=?", (rid, user["id"]))
        conn.execute("DELETE FROM reminders WHERE user_id=? AND done=0 AND title LIKE ?",
                     (user["id"], "ভাড়া #%d: %%" % rid))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------- checklists ----------

def _ensure_checklist_cols(conn):
    """ID 224 migration: add due_date + calendar_event_id to home_checklists
    on existing DBs (fresh DBs get them from the CREATE TABLE above).
    Safe to call repeatedly; ALTER only when the column is missing."""
    cols = [r[1] for r in conn.execute("PRAGMA table_info(home_checklists)").fetchall()]
    if "due_date" not in cols:
        conn.execute("ALTER TABLE home_checklists ADD COLUMN due_date TEXT")
    if "calendar_event_id" not in cols:
        conn.execute("ALTER TABLE home_checklists ADD COLUMN calendar_event_id INTEGER")
    conn.commit()


def _has_table(conn, table):
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                        (table,)).fetchone() is not None


def _create_guest_event(conn, user_id, checklist):
    """ID 224: a guest checklist with an arrival date gets a real calendar
    event (10:00-11:00, family). Returns the event id, or None when the
    calendar table is unavailable. Never invents a date — only uses the
    due_date the user entered."""
    if not _has_table(conn, "calendar_events"):
        return None
    cur = conn.execute(
        "INSERT INTO calendar_events (user_id, title, event_date, start_time, end_time, "
        "location, notes, category) VALUES (?, ?, ?, '10:00', '11:00', '', ?, 'family')",
        (user_id, "Guest room prep: %s" % checklist["title"][:150],
         checklist["due_date"],
         "Guest checklist #%d — prepare the guest room before the guest arrives."
         % checklist["id"]))
    return cur.lastrowid


def _sync_guest_event(conn, user_id, checklist):
    """Keep the linked calendar event in step with a guest checklist:
    create it when a due_date appears, move it when the date changes,
    remove it when the item stops being a guest checklist."""
    if not _has_table(conn, "calendar_events"):
        return checklist
    eid = checklist.get("calendar_event_id")
    if checklist.get("kind") == "guest" and checklist.get("due_date"):
        if eid:
            row = conn.execute(
                "SELECT id FROM calendar_events WHERE id=? AND user_id=?",
                (eid, user_id)).fetchone()
            if row:
                conn.execute(
                    "UPDATE calendar_events SET event_date=?, title=? WHERE id=? AND user_id=?",
                    (checklist["due_date"],
                     "Guest room prep: %s" % checklist["title"][:150], eid, user_id))
                return checklist
            eid = None
        new_eid = _create_guest_event(conn, user_id, checklist)
        if new_eid:
            conn.execute("UPDATE home_checklists SET calendar_event_id=? WHERE id=? AND user_id=?",
                         (new_eid, checklist["id"], user_id))
            checklist["calendar_event_id"] = new_eid
    elif eid:
        conn.execute("DELETE FROM calendar_events WHERE id=? AND user_id=?", (eid, user_id))
        conn.execute("UPDATE home_checklists SET calendar_event_id=NULL WHERE id=? AND user_id=?",
                     (checklist["id"], user_id))
        checklist["calendar_event_id"] = None
    return checklist


def list_checklists(h, user, body, query, params):
    limit, offset = page_params(query)
    kind = (query.get("kind", [""])[0] or "").strip()
    conn = db.get_conn()
    try:
        _ensure_checklist_cols(conn)
        sql = "SELECT * FROM home_checklists WHERE user_id=? "
        args = [user["id"]]
        if kind:
            sql += "AND kind=? "
            args.append(clean_enum(kind, CHECK_KINDS, name="kind"))
        rows = conn.execute(sql + "ORDER BY id ASC LIMIT ? OFFSET ?",
                            args + [limit, offset]).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_checklist(h, user, body, query, params):
    kind = clean_enum(body.get("kind"), CHECK_KINDS, name="kind", default="other")
    title = clean_str(body.get("title"), 200, required=True, name="title")
    due_date = clean_date(body.get("due_date"), "due_date") \
        if body.get("due_date") not in (None, "") else None
    conn = db.get_conn()
    try:
        _ensure_checklist_cols(conn)
        cur = conn.execute("INSERT INTO home_checklists (user_id, kind, title, due_date) VALUES (?, ?, ?, ?)",
                           (user["id"], kind, title, due_date))
        conn.commit()
        row = dict(conn.execute("SELECT * FROM home_checklists WHERE id=?", (cur.lastrowid,)).fetchone())
        if kind == "guest" and due_date:
            _sync_guest_event(conn, user["id"], row)
            conn.commit()
            row = dict(conn.execute("SELECT * FROM home_checklists WHERE id=?", (row["id"],)).fetchone())
        out = {"item": row}
        if row.get("calendar_event_id"):
            ev = conn.execute("SELECT * FROM calendar_events WHERE id=?",
                              (row["calendar_event_id"],)).fetchone()
            out["calendar_event"] = dict(ev) if ev else None
        return ok(out, status=201)
    finally:
        conn.close()


def update_checklist(h, user, body, query, params):
    cid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        _ensure_checklist_cols(conn)
        row = own_row(conn, "home_checklists", cid, user["id"])
        updates = {}
        if body.get("done") is not None:
            updates["done"] = 1 if body.get("done") in (1, True, "1", "true") else 0
        if body.get("title") is not None:
            updates["title"] = clean_str(body.get("title"), 200, required=True, name="title")
        if body.get("kind") is not None:
            updates["kind"] = clean_enum(body.get("kind"), CHECK_KINDS, name="kind")
        if body.get("due_date") is not None:
            updates["due_date"] = clean_date(body.get("due_date"), "due_date") \
                if body.get("due_date") not in ("",) else None
        if not updates:
            raise ValueError("nothing to update")
        item = _upd(conn, "home_checklists", cid, user["id"], updates)
        _sync_guest_event(conn, user["id"], dict(item))
        conn.commit()
        item = dict(conn.execute("SELECT * FROM home_checklists WHERE id=?", (cid,)).fetchone())
        return ok({"item": item})
    finally:
        conn.close()


def delete_checklist(h, user, body, query, params):
    cid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        _ensure_checklist_cols(conn)
        row = own_row(conn, "home_checklists", cid, user["id"])
        if row.get("calendar_event_id") and _has_table(conn, "calendar_events"):
            conn.execute("DELETE FROM calendar_events WHERE id=? AND user_id=?",
                         (row["calendar_event_id"], user["id"]))
        conn.execute("DELETE FROM home_checklists WHERE id=? AND user_id=?", (cid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------- energy-saving tips (ID 205) ----------

_APPLIANCE_KEYWORDS = {
    "ac": ["ac", "air conditioner", "air-conditioner", "এসি"],
    "fan": ["fan", "ceiling fan", "ফ্যান"],
    "fridge": ["fridge", "refrigerator", "freezer", "ফ্রিজ"],
    "light": ["light", "bulb", "led", "tube"],
    "tv": ["tv", "television", "টিভি"],
    "washer": ["washing machine", "washer"],
    "iron": ["iron", "আয়রন"],
    "pump": ["pump", "পাম্প"],
    "heater": ["geyser", "heater", "হিটার"],
    "oven": ["oven", "microwave"],
    "computer": ["computer", "laptop", "pc"],
}


def _tip(key, title_en, title_bn, text_en, text_bn, basis_en, basis_bn):
    return {"key": key, "title_en": title_en, "title_bn": title_bn,
            "text_en": text_en, "text_bn": text_bn,
            "basis_en": basis_en, "basis_bn": basis_bn}


def energy_tips(h, user, body, query, params):
    """ID 205: rule-based energy-saving tips computed from YOUR OWN data —
    the appliances in your inventory, your electricity meter readings and
    your maintenance records. No smart-plug control (needs real devices);
    tips are general guidance and savings are never measured or promised.
    Nothing here is invented: every tip cites the data it came from."""
    conn = db.get_conn()
    try:
        inv = [dict(r) for r in conn.execute(
            "SELECT * FROM home_inventory WHERE user_id=?", (user["id"],)).fetchall()]
        found = {}
        for r in inv:
            name = (r["item"] or "").lower()
            for kind, kws in _APPLIANCE_KEYWORDS.items():
                # Word-boundary match, not substring: the bare keyword
                # "ac" is inside "m**ac**hine", so "Washing Machine"
                # was wrongly reported as an air conditioner (205).
                # Bengali words match the same way (\\w covers them).
                if any(re.search(r"(?<!\w)" + re.escape(k) + r"(?!\w)", name)
                       for k in kws):
                    found.setdefault(kind, []).append(r["item"])
        meters = [dict(r) for r in conn.execute(
            "SELECT * FROM home_meters WHERE user_id=? AND utility='electricity' "
            "ORDER BY COALESCE(reading_date, date(created_at)) ASC, id ASC",
            (user["id"],)).fetchall()]
        usages = []
        for i in range(1, len(meters)):
            u = round(meters[i]["reading"] - meters[i - 1]["reading"], 2)
            rate = meters[i].get("rate_per_unit") or meters[i - 1].get("rate_per_unit")
            usages.append({"units": u, "date": meters[i].get("reading_date"),
                           "bill_estimate": round(u * rate, 2) if rate and u >= 0 else None,
                           "rate": rate})
        maint = [dict(r) for r in conn.execute(
            "SELECT * FROM home_maintenance WHERE user_id=?", (user["id"],)).fetchall()]
        overdue_ac = []
        for m in maint:
            ap = (m.get("appliance") or "") + " " + (m.get("task") or "")
            if not re.search(r"(?i)\bac\b|air conditioner", ap):
                continue
            days = None
            if m.get("next_due"):
                try:
                    days = (date.fromisoformat(m["next_due"]) - date.today()).days
                except ValueError:
                    days = None
            if days is not None and days < 0:
                overdue_ac.append((m, -days))

        tips = []
        for m, late in overdue_ac:
            tips.append(_tip(
                "ac_service_overdue",
                "AC service is overdue — a dirty filter wastes power",
                "এসি সার্ভিসের সময় পেরিয়ে গেছে — ময়লা ফিল্টারে বিদ্যুৎ বেশি খরচ হয়",
                "Service \"%s\" — it was due %d day(s) ago. A clogged filter and dusty coils make the AC run longer for the same cooling." % (m["task"], late),
                "“%s” — %d দিন আগে করার কথা ছিল। ময়লা ফিল্টার ও ধুলো জমা কয়েলে একই ঠান্ডার জন্য এসিকে বেশি সময় চলতে হয়।" % (m["task"], late),
                "Your maintenance record: \"%s\", next due %s (%d day(s) overdue)." % (m["task"], m.get("next_due"), late),
                "আপনার রক্ষণাবেক্ষণের রেকর্ড: “%s”, পরের তারিখ %s (%d দিন পেরিয়ে গেছে)।" % (m["task"], m.get("next_due"), late)))
        if len(usages) >= 2:
            last, prev = usages[-1], usages[-2]
            if last["units"] > prev["units"]:
                tips.append(_tip(
                    "usage_rising",
                    "Electricity usage went up — find what ran more",
                    "বিদ্যুৎ ব্যবহার বেড়েছে — কী বেশি চলেছে দেখুন",
                    "Usage rose from %.0f units to %.0f units. Check which appliance ran longer this period — AC hours and water-pump runs are the usual suspects." % (prev["units"], last["units"]),
                    "ব্যবহার %.0f ইউনিট থেকে বেড়ে %.0f ইউনিট হয়েছে। এই সময়ে কোন যন্ত্র বেশি চলেছে দেখুন — সাধারণত এসি ও পানির পাম্পই বেশি খরচ করে।" % (prev["units"], last["units"]),
                    "Your meter readings: %.0f units then %.0f units." % (prev["units"], last["units"]),
                    "আপনার মিটার রিডিং: আগে %.0f ইউনিট, পরে %.0f ইউনিট।" % (prev["units"], last["units"])))
            elif last["units"] < prev["units"]:
                tips.append(_tip(
                    "usage_falling",
                    "Electricity usage went down — keep doing what changed",
                    "বিদ্যুৎ ব্যবহার কমেছে — যা বদলেছেন তা চালিয়ে যান",
                    "Usage fell from %.0f units to %.0f units. Whatever changed this period is working — keep it up." % (prev["units"], last["units"]),
                    "ব্যবহার %.0f ইউনিট থেকে কমে %.0f ইউনিট হয়েছে। এই সময়ে যা বদলেছেন তা কাজ করছে — চালিয়ে যান।" % (prev["units"], last["units"]),
                    "Your meter readings: %.0f units then %.0f units." % (prev["units"], last["units"]),
                    "আপনার মিটার রিডিং: আগে %.0f ইউনিট, পরে %.0f ইউনিট।" % (prev["units"], last["units"])))
        if usages and usages[-1].get("bill_estimate") is not None:
            last = usages[-1]
            tips.append(_tip(
                "bill_check",
                "Compare your latest bill estimate with the real bill",
                "সর্বশেষ বিলের অনুমান আসল বিলের সঙ্গে মিলিয়ে দেখুন",
                "Latest period: %.0f units ≈ ৳%.0f at ৳%s/unit. If the real bill is much higher, a meter or wiring fault is worth checking." % (
                    last["units"], last["bill_estimate"], ("%g" % last["rate"])),
                "সর্বশেষ সময়: %.0f ইউনিট ≈ ৳%.0f (প্রতি ইউনিট ৳%s)। আসল বিল অনেক বেশি হলে মিটার বা তারে সমস্যা আছে কিনা দেখা উচিত।" % (
                    last["units"], last["bill_estimate"], ("%g" % last["rate"])),
                "Computed from your own meter readings (%.0f units × ৳%s/unit)." % (last["units"], ("%g" % last["rate"])),
                "আপনার নিজের মিটার রিডিং থেকে হিসাব (%.0f ইউনিট × ৳%s/ইউনিট)।" % (last["units"], ("%g" % last["rate"]))))
        if "ac" in found:
            n = len(found["ac"])
            tips.append(_tip(
                "ac_26",
                "Set the AC to 26°C instead of 22°C",
                "এসি ২২°-এর বদলে ২৬° সেলসিয়াসে চালান",
                "A higher setpoint still feels comfortable with a fan on, and the compressor cycles off sooner. Turn the AC off when you leave the room instead of leaving it running.",
                "ফ্যান চালিয়ে ২৬°-তেও আরাম লাগে, আর কম্প্রেসর তাড়াতাড়ি বন্ধ হয়। ঘর ছেড়ে যাওয়ার সময় এসি বন্ধ করে দিন, চালিয়ে রাখবেন না।",
                "Your inventory has %d air conditioner(s): %s." % (n, ", ".join(found["ac"][:3])),
                "আপনার তালিকায় %dটি এসি আছে: %s।" % (n, ", ".join(found["ac"][:3]))))
        if "ac" in found and "fan" in found:
            tips.append(_tip(
                "fan_with_ac",
                "Run the fan with the AC",
                "এসির সঙ্গে ফ্যান চালান",
                "A ceiling fan spreads the cool air, so the room feels cool at a higher AC setting.",
                "সিলিং ফ্যান ঠান্ডা বাতাস ছড়িয়ে দেয়, তাই বেশি তাপমাত্রায়ও ঘর ঠান্ডা লাগে।",
                "Your inventory has both an air conditioner and a fan.",
                "আপনার তালিকায় এসি ও ফ্যান দুটোই আছে।"))
        if "fridge" in found:
            tips.append(_tip(
                "fridge_door",
                "Open the fridge less, and keep space behind it",
                "ফ্রিজ কম খুলুন, পেছনে ফাঁকা জায়গা রাখুন",
                "Every opening lets warm air in. Leave a gap behind the fridge so heat can escape, and don't put hot food straight in.",
                "প্রতিবার খুললেই গরম বাতাস ঢোকে। ফ্রিজের পেছনে ফাঁকা রাখুন যাতে গরম বাতাস বেরোতে পারে, আর গরম খাবার সরাসরি ফ্রিজে রাখবেন না।",
                "Your inventory has: %s." % ", ".join(found["fridge"][:3]),
                "আপনার তালিকায় আছে: %s।" % ", ".join(found["fridge"][:3])))
        if "light" in found:
            tips.append(_tip(
                "led_lights",
                "Switch old bulbs to LED and turn off empty rooms",
                "পুরোনো বাল্ব LED করুন, খালি ঘরের আলো বন্ধ রাখুন",
                "LED bulbs use far less power than old filament bulbs for the same light. Switch off lights when you leave a room.",
                "LED বাল্ব পুরোনো ফিলামেন্ট বাল্বের চেয়ে অনেক কম বিদ্যুৎ খায়। ঘর ছেড়ে যাওয়ার সময় আলো বন্ধ করে দিন।",
                "Your inventory has: %s." % ", ".join(found["light"][:3]),
                "আপনার তালিকায় আছে: %s।" % ", ".join(found["light"][:3])))
        if "washer" in found:
            tips.append(_tip(
                "washer_full_load",
                "Wash full loads, and use cold water when you can",
                "ভর্তি লোডে ধুবেন, সম্ভব হলে ঠান্ডা পানি ব্যবহার করুন",
                "Two half loads cost more water and power than one full load. Cold washes are fine for most everyday clothes.",
                "দুটো আধা লোডের চেয়ে একটা ভর্তি লোডে পানি ও বিদ্যুৎ কম লাগে। দৈনন্দিন কাপড়ে ঠান্ডা পানিই যথেষ্ট।",
                "Your inventory has: %s." % ", ".join(found["washer"][:3]),
                "আপনার তালিকায় আছে: %s।" % ", ".join(found["washer"][:3])))
        if "pump" in found:
            tips.append(_tip(
                "pump_timer",
                "Don't let the water pump run longer than needed",
                "পানির পাম্প প্রয়োজনের বেশি চালাবেন না",
                "A pump left running after the tank is full wastes electricity and water. Watch the tank, or use a timer/overflow alarm if you have one.",
                "ট্যাংক ভরে যাওয়ার পরও পাম্প চললে বিদ্যুৎ ও পানি দুটোই নষ্ট হয়। ট্যাংক ভরা খেয়াল রাখুন।",
                "Your inventory has: %s." % ", ".join(found["pump"][:3]),
                "আপনার তালিকায় আছে: %s।" % ", ".join(found["pump"][:3])))
        if not tips:
            tips = [
                _tip("starter_meters",
                     "Add meter readings to get personal tips",
                     "ব্যক্তিগত পরামর্শ পেতে মিটার রিডিং যোগ করুন",
                     "Add your electricity meter readings (Home → Meters) and your appliances (Home → Inventory). Then this page will show tips based on your real usage instead of these general ones.",
                     "বিদ্যুতের মিটার রিডিং (বাড়ি → মিটার) ও যন্ত্রপাতি (বাড়ি → তালিকা) যোগ করুন। তাহলে এখানে আপনার আসল ব্যবহারের ভিত্তিতে পরামর্শ দেখাবে।",
                     "No appliances, meter readings or maintenance records found yet.",
                     "এখনো কোনো যন্ত্র, মিটার রিডিং বা রক্ষণাবেক্ষণের রেকর্ড পাওয়া যায়নি।"),
                _tip("starter_ac",
                     "If you use an AC, 26°C is the efficient setting",
                     "এসি ব্যবহার করলে ২৬° সেলসিয়াস কার্যকর সেটিং",
                     "Set the AC to 26°C, run a fan with it, and switch it off when you leave the room.",
                     "এসি ২৬°-তে চালান, সঙ্গে ফ্যান চালান, ঘর ছেড়ে যাওয়ার সময় বন্ধ করে দিন।",
                     "General guidance — add your AC to the inventory for a personalised tip.",
                     "সাধারণ পরামর্শ — ব্যক্তিগত পরামর্শের জন্য আপনার এসি তালিকায় যোগ করুন।"),
                _tip("starter_lights",
                     "LED bulbs and switching off empty rooms save power",
                     "LED বাল্ব ও খালি ঘরের আলো বন্ধ রাখলে বিদ্যুৎ বাঁচে",
                     "Replace old filament bulbs with LED, and switch lights off when nobody is in the room.",
                     "পুরোনো বাল্বের বদলে LED ব্যবহার করুন, ঘরে কেউ না থাকলে আলো বন্ধ রাখুন।",
                     "General guidance — add your lights to the inventory for a personalised tip.",
                     "সাধারণ পরামর্শ — ব্যক্তিগত পরামর্শের জন্য আপনার বাল্ব তালিকায় যোগ করুন।"),
            ]
        return ok({"tips": tips,
                   "inputs": {"appliances": {k: v for k, v in found.items()},
                              "electricity_usages": usages,
                              "ac_maintenance_overdue": len(overdue_ac)},
                   "note_en": "Rule-based tips from YOUR inventory, meter readings and maintenance records. No smart-plug control (needs real devices); savings are not measured or promised.",
                   "note_bn": "আপনার তালিকা, মিটার রিডিং ও রক্ষণাবেক্ষণের রেকর্ড থেকে নিয়ম-ভিত্তিক পরামর্শ। স্মার্ট-প্লাগ নিয়ন্ত্রণ নেই (আসল ডিভাইস লাগবে); সাশ্রয়ের পরিমাণ মাপা বা নিশ্চয়তা দেওয়া হয় না।"})
    finally:
        conn.close()


# ---------- monthly home-expense report (real v1 expenses) ----------

def monthly_report(h, user, body, query, params):
    month = (query.get("month", [""])[0] or "").strip() or date.today().strftime("%Y-%m")
    if not MONTH_RE.match(month):
        raise ValueError("month must be YYYY-MM")
    conn = db.get_conn()
    try:
        cats = ("rent", "home", "bills", "utilities", "electricity", "water", "gas",
                "grocery", "bazar", "repair", "maintenance", "furniture")
        ph = ",".join("?" * len(cats))
        rows = conn.execute(
            "SELECT category, COUNT(*) n, COALESCE(SUM(amount),0) total FROM expenses "
            "WHERE user_id=? AND strftime('%%Y-%%m', created_at)=? AND category IN (%s) GROUP BY category" % ph,
            (user["id"], month) + cats).fetchall()
        prev = conn.execute(
            "SELECT COALESCE(SUM(amount),0) FROM expenses WHERE user_id=? AND category IN (%s) "
            "AND strftime('%%Y-%%m', created_at)=strftime('%%Y-%%m', date(? || '-01','-1 month'))" % ph,
            (user["id"],) + cats + (month,)).fetchone()[0]
        total = sum(r["total"] for r in rows)
        return ok({"month": month, "by_category": row_dicts(rows), "total": total,
                   "prev_month_total": prev, "change": round(total - prev, 2),
                   "note_en": "From your own expense entries only (rent/home/bills/utilities/grocery/repair categories).",
                   "note_bn": "শুধু আপনার নিজের খরচের এন্ট্রি থেকে।"})
    finally:
        conn.close()


# ---------- AI intents ----------

AI_INTENTS = [
    {"name": "home_meter_add", "bn": ["মিটার রিডিং", "মিটারের রিডিং", "বিদ্যুৎ মিটার"],
     "en": ["meter reading", "electricity meter", "gas meter", "water meter"], "fn": "ai_meter_add"},
    {"name": "home_chore_add", "bn": ["ঘরের কাজ", "কাজের রুটিন"],
     "en": ["assign a chore", "add a chore", "household chore"], "fn": "ai_chore_add"},
]


def ai_meter_add(conn, user_id, message, lang):
    low = message.lower()
    util = None
    if "electricity" in low or "বিদ্যুৎ" in message:
        util = "electricity"
    elif "gas" in low or "গ্যাস" in message:
        util = "gas"
    elif "water" in low or "পানি" in message:
        util = "water"
    if not util:
        return None
    m = re.search(r"(\d+(?:\.\d+)?)", message)
    if not m:
        return None
    reading = float(m.group(1))
    bn = lang == "bn"
    summary = ("Save %s meter reading %s? Approve to save it. Usage and bill estimate are computed from your readings."
               % (util, reading) if not bn else
               "%s মিটারের রিডিং %s সংরক্ষণ করবো? অনুমোদন করলে সংরক্ষণ হবে।" % (util, reading))
    return {"intent": "home_meter_add", "reply": summary, "sources": [],
            "preview": {"kind": "home_meter_add", "summary": summary,
                        "payload": {"utility": util, "reading": reading}}}


def ai_chore_add(conn, user_id, message, lang):
    low = message.lower()
    if "chore" not in low and "ঘরের কাজ" not in message and "কাজের রুটিন" not in message:
        return None
    m = re.search(r"(?:chore|ঘরের কাজ|কাজের রুটিন)\s*[:\-]?\s*(.+)", message, re.IGNORECASE)
    chore = m.group(1).strip() if m else ""
    chore = re.sub(r"\s+(to|for|কে|জন্য)\s+.*$", "", chore).strip() if chore else ""
    if not chore:
        return None
    bn = lang == "bn"
    summary = ("Add chore '%s'? Approve to save it; assign it on the Home page."
               % chore if not bn else
               "'%s' কাজটি যোগ করবো? অনুমোদন করলে সংরক্ষণ হবে।" % chore)
    return {"intent": "home_chore_add", "reply": summary, "sources": [],
            "preview": {"kind": "home_chore_add", "summary": summary,
                        "payload": {"chore": chore, "assigned_to": ""}}}


def execute_meter_add(conn, user, payload):
    utility = clean_enum(payload.get("utility"), UTILITIES, name="utility")
    reading = clean_float(payload.get("reading"), "reading", minimum=0, maximum=100000000)
    cur = conn.execute("INSERT INTO home_meters (user_id, utility, reading) VALUES (?, ?, ?)",
                       (user["id"], utility, reading))
    row = conn.execute("SELECT * FROM home_meters WHERE id=?", (cur.lastrowid,)).fetchone()
    return {"meter": dict(row)}


def execute_chore_add(conn, user, payload):
    chore = clean_str(payload.get("chore"), 200, required=True, name="chore")
    assigned = clean_str(payload.get("assigned_to"), 200, name="assigned_to")
    cur = conn.execute(
        "INSERT INTO home_chores (user_id, chore, assigned_to, day_of_week, week_start) VALUES (?, ?, ?, 'all', ?)",
        (user["id"], chore, assigned, _week_monday()))
    row = conn.execute("SELECT * FROM home_chores WHERE id=?", (cur.lastrowid,)).fetchone()
    return {"chore": dict(row)}


PREVIEW_EXECUTORS = {
    "home_meter_add": execute_meter_add,
    "home_chore_add": execute_chore_add,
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
        if base.startswith("enum:") and not partial:
            # Missing optional enum -> documented default, not None.
            return base[5:].split("|")[0], True
        return None, False
    if raw == "":
        if req and not partial:
            raise ValueError("%s is required" % name)
        if base in ("str", "text"):
            # Explicitly sent "" echoes as "", not None.
            return "", True
        if base.startswith("enum:"):
            # Empty optional enum -> documented default.
            return base[5:].split("|")[0], True
        return None, False
    if base == "str":
        return clean_str(raw, 200, name=name, required=req), True
    if base == "text":
        return clean_str(raw, 5000, name=name, required=req), True
    if base == "int":
        return clean_int(raw, name, minimum=-100000000, maximum=100000000), True
    if base == "posint":
        return clean_int(raw, name, minimum=0, maximum=100000000), True
    if base == "posint1":
        return clean_int(raw, name, minimum=1, maximum=100000000), True
    if base == "float":
        return clean_float(raw, name, minimum=-100000000, maximum=100000000), True
    if base == "posfloat":
        return clean_float(raw, name, minimum=0, maximum=100000000), True
    if base == "posfloat1":
        return clean_float(raw, name, minimum=1, maximum=100000000), True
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
    """CREATE TABLE IF NOT EXISTS home_bill_drafts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        provider TEXT NOT NULL,
        account_no TEXT NOT NULL DEFAULT '',
        bill_month TEXT NOT NULL DEFAULT '',
        amount REAL NOT NULL,
        fine_amount REAL,
        due_date TEXT,
        meter_id INTEGER,
        status TEXT NOT NULL DEFAULT 'draft',
        note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS home_lights (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        room TEXT,
        device_name TEXT,
        action TEXT,
        trigger_time TEXT,
        trigger TEXT,
        brightness INTEGER,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS home_cameras (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        camera_name TEXT,
        location TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS home_camera_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        camera_id INTEGER,
        event_type TEXT,
        event_time TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS home_guest_access (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        guest_name TEXT,
        purpose TEXT,
        code TEXT,
        valid_from TEXT,
        valid_to TEXT,
        status TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS home_access_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        access_id INTEGER,
        event TEXT,
        event_time TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS home_pump_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        tank_level REAL,
        event TEXT,
        event_time TEXT,
        duration_min REAL,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS home_pump_schedules (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT,
        time_from TEXT,
        time_to TEXT,
        days TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS home_wifi_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        isp TEXT,
        download_mbps REAL,
        upload_mbps REAL,
        issue TEXT,
        log_date TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS home_wifi_steps (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        log_id INTEGER,
        step TEXT,
        done INTEGER,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS home_wifi_complaints (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        isp TEXT,
        issue TEXT,
        draft_text TEXT,
        status TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS home_layouts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        room TEXT,
        length_cm REAL,
        width_cm REAL,
        style TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS home_layout_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        layout_id INTEGER,
        item TEXT,
        length_cm REAL,
        width_cm REAL,
        pos_x_cm REAL,
        pos_y_cm REAL,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]


# ---------- v3 views ----------
def _guest_view(conn, uid, d):
    d = dict(d)
    d["expired"] = False
    if d.get("valid_to"):
        try:
            d["expired"] = _dt2.fromisoformat(d["valid_to"]) < _dt2.now()
        except ValueError:
            pass
    return d


def _layout_item_view(conn, uid, d):
    d = dict(d)
    d["fits_in_room"] = None; d["inside_room"] = None
    row = conn.execute("SELECT length_cm, width_cm FROM home_layouts WHERE id=? AND user_id=?",
                       (d.get("layout_id"), uid)).fetchone()
    if row and d.get("length_cm") and d.get("width_cm") and row["length_cm"] and row["width_cm"]:
        d["fits_in_room"] = d["length_cm"] <= row["length_cm"] and d["width_cm"] <= row["width_cm"]
        if d.get("pos_x_cm") is not None and d.get("pos_y_cm") is not None and row["length_cm"] and row["width_cm"]:
            d["inside_room"] = (d["pos_x_cm"] + d["length_cm"] <= row["length_cm"]
                                and d["pos_y_cm"] + d["width_cm"] <= row["width_cm"])
    return d


# ---------- camera daily summary (from events YOU logged) ----------
def camera_summary(h, user, body, query, params):
    day = (query.get("date", [""])[0] or "").strip() or _date2.today().isoformat()
    clean_date(day, "date", required=True)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT event_type, COUNT(*) n FROM home_camera_events WHERE user_id=? AND substr(event_time, 1, 10)=? GROUP BY event_type",
            (user["id"], day)).fetchall()
        items = conn.execute(
            "SELECT * FROM home_camera_events WHERE user_id=? AND substr(event_time, 1, 10)=? ORDER BY event_time",
            (user["id"], day)).fetchall()
        return ok({"date": day, "by_type": row_dicts(rows), "events": row_dicts(items),
                   "note_en": "Summary of events you logged — no camera footage is read by this app.",
                   "note_bn": "আপনার লগ করা ঘটনার সারাংশ — অ্যাপ ক্যামেরার ফুটেজ পড়ে না।"})
    finally:
        conn.close()


# ---------- guest access: generate a temporary code (local only) ----------
def guest_access_code(h, user, body, query, params):
    gid = clean_int(params["id"], "id", minimum=1)
    import secrets as _sec
    conn = db.get_conn()
    try:
        row = own_row(conn, "home_guest_access", gid, user["id"])
        if row["status"] != "active":
            raise ValueError("guest access is not active")
        code = _sec.token_hex(3)
        conn.execute("UPDATE home_guest_access SET code=? WHERE id=? AND user_id=?", (code, gid, user["id"]))
        conn.commit()
        row = conn.execute("SELECT * FROM home_guest_access WHERE id=?", (gid,)).fetchone()
        return ok({"access": _guest_view(conn, user["id"], dict(row)),
                   "note_en": "Code is stored only in this app — it is NOT sent to any lock. Send it to the guest yourself only after approving.",
                   "note_bn": "কোড শুধু এই অ্যাপে আছে — কোনো লকে পাঠানো হয় না।"})
    finally:
        conn.close()


# ---------- scheduler ----------
def maintenance_schedule(h, user, body, query, params):
    mid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        task = own_row(conn, "home_maintenance", mid, user["id"])
    finally:
        conn.close()
    payload = {"maintenance_id": mid, "title": "Home maintenance: %s%s" % (task["task"], (" (%s)" % task["appliance"]) if task.get("appliance") else "")}
    return _v3_schedule_for(h, user, body, "home_maintenance_reminder", payload)


def pump_schedule(h, user, body, query, params):
    sid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        sch = own_row(conn, "home_pump_schedules", sid, user["id"])
    finally:
        conn.close()
    payload = {"schedule_id": sid, "title": "Pump check: %s" % sch["title"]}
    return _v3_schedule_for(h, user, body, "home_pump_reminder", payload)


def light_schedule(h, user, body, query, params):
    lid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        light = own_row(conn, "home_lights", lid, user["id"])
    finally:
        conn.close()
    payload = {"light_id": lid, "title": "Light schedule: %s in %s (%s)" % (light["action"], light["room"], light["trigger"])}
    return _v3_schedule_for(h, user, body, "home_light_reminder", payload)


list_scheduled_jobs = _v3_list_jobs("home_")


def _exec_maint(conn, user, payload):
    return _v3_reminder(conn, user, payload, payload.get("title") or "Home maintenance reminder")


def _exec_pump(conn, user, payload):
    return _v3_reminder(conn, user, payload, payload.get("title") or "Pump reminder — check the tank yourself; the pump is never switched on by the app")


def _exec_light(conn, user, payload):
    return _v3_reminder(conn, user, payload, payload.get("title") or "Light schedule reminder — no light is switched by the app")


SCHEDULED_ACTIONS = {
    "home_maintenance_reminder": _exec_maint,
    "home_pump_reminder": _exec_pump,
    "home_light_reminder": _exec_light,
}

# ---------- v3 AI intents + previews ----------
AI_INTENTS += [
    {"name": "home_guest_access", "bn": ["অতিথির কোড", "ডোর লক", "অতিথির প্রবেশ"],
     "en": ["guest access code", "temporary door code", "guest code"], "fn": "ai_guest_access"},
    {"name": "home_wifi_complaint", "bn": ["ইন্টারনেটের অভিযোগ", "ওয়াইফাই সমস্যা"],
     "en": ["wifi complaint", "internet complaint", "wifi is slow"], "fn": "ai_wifi_complaint"},
]


def ai_guest_access(conn, user_id, message, lang):
    low = message.lower()
    if "guest access code" not in low and "temporary door code" not in low and "অতিথির কোড" not in message:
        return None
    m = _re2.search(r"(?:for|জন্য)\s+([A-Za-z\u0980-\u09FF ]+)", message)
    guest = m.group(1).strip() if m else ""
    bn = lang == "bn"
    summary = ("Guest-access draft%s — no code is sent anywhere. Approve to save the draft."
               % (" for %s" % guest if guest else "") if not bn else
               "অতিথির প্রবেশের খসড়া%s — কোথাও কোড পাঠানো হয় না। অনুমোদন করলে খসড়া সংরক্ষণ হবে।"
               % (" (%s)" % guest if guest else ""))
    return {"intent": "home_guest_access", "reply": summary, "sources": [],
            "preview": {"kind": "home_guest_access_create", "summary": summary,
                        "payload": {"guest_name": guest or "Guest", "purpose": "guest", "status": "active"}}}


def ai_wifi_complaint(conn, user_id, message, lang):
    low = message.lower()
    if "wifi complaint" not in low and "internet complaint" not in low and "ইন্টারনেটের অভিযোগ" not in message and "wifi is slow" not in low:
        return None
    bn = lang == "bn"
    summary = ("WiFi complaint DRAFT — nothing is sent to your ISP. Approve to save the draft text."
               if not bn else
               "ওয়াইফাই অভিযোগের খসড়া — আইএসপিকে কিছু পাঠানো হয় না। অনুমোদন করলে খসড়া সংরক্ষণ হবে।")
    return {"intent": "home_wifi_complaint", "reply": summary, "sources": [],
            "preview": {"kind": "home_wifi_complaint_create", "summary": summary,
                        "payload": {"isp": "", "issue": "Internet is slow / ইন্টারনেট ধীর", "status": "draft"}}}


def _exec_guest(conn, user, payload):
    guest = clean_str(payload.get("guest_name"), 200, required=True, name="guest_name")
    purpose = clean_enum(payload.get("purpose"), ["guest", "delivery", "worker", "other"], name="purpose", default="guest")
    cur = conn.execute("INSERT INTO home_guest_access (user_id, guest_name, purpose, status) VALUES (?, ?, ?, 'active')",
                       (user["id"], guest, purpose))
    row = conn.execute("SELECT * FROM home_guest_access WHERE id=?", (cur.lastrowid,)).fetchone()
    return {"guest_access": dict(row)}


def _exec_wifi_complaint(conn, user, payload):
    isp = clean_str(payload.get("isp"), 200, name="isp")
    issue = clean_str(payload.get("issue"), 2000, required=True, name="issue")
    draft = ("Complaint draft for %s: %s. (Draft only — send it yourself if you approve.)"
             % (isp or "my ISP", issue))
    cur = conn.execute("INSERT INTO home_wifi_complaints (user_id, isp, issue, draft_text, status) VALUES (?, ?, ?, ?, 'draft')",
                       (user["id"], isp, issue, draft))
    row = conn.execute("SELECT * FROM home_wifi_complaints WHERE id=?", (cur.lastrowid,)).fetchone()
    return {"wifi_complaint": dict(row)}


def _exec_layout(conn, user, payload):
    room = clean_str(payload.get("room"), 200, required=True, name="room")
    cur = conn.execute("INSERT INTO home_layouts (user_id, room) VALUES (?, ?)", (user["id"], room))
    row = conn.execute("SELECT * FROM home_layouts WHERE id=?", (cur.lastrowid,)).fetchone()
    return {"layout": dict(row)}


PREVIEW_EXECUTORS.update({
    "home_guest_access_create": _exec_guest,
    "home_wifi_complaint_create": _exec_wifi_complaint,
    "home_layout_create": _exec_layout,
})

list_light = _v3_list("home_lights", view=None)
create_light = _v3_create("home_lights", {'room': 'str*', 'device_name': 'str', 'action': 'enum:on|off|dim', 'trigger_time': 'str', 'trigger': 'enum:evening|bedtime|away|reading|other', 'brightness': 'posint', 'note': 'text'}, "light", view=None)
get_light = _v3_get("home_lights", "light", view=None)
update_light = _v3_update("home_lights", {'room': 'str*', 'device_name': 'str', 'action': 'enum:on|off|dim', 'trigger_time': 'str', 'trigger': 'enum:evening|bedtime|away|reading|other', 'brightness': 'posint', 'note': 'text'}, "light", view=None)
delete_light = _v3_delete("home_lights")

list_camera = _v3_list("home_cameras", view=None)
create_camera = _v3_create("home_cameras", {'camera_name': 'str*', 'location': 'str', 'note': 'text'}, "camera", view=None)
get_camera = _v3_get("home_cameras", "camera", view=None)
update_camera = _v3_update("home_cameras", {'camera_name': 'str*', 'location': 'str', 'note': 'text'}, "camera", view=None)
delete_camera = _v3_delete("home_cameras")

list_camera_event = _v3_list("home_camera_events", view=None, parent=('home_cameras', 'camera_id'))
create_camera_event = _v3_create("home_camera_events", {'event_type': 'enum:visitor|delivery|unknown_person|motion|other', 'event_time': 'str*', 'note': 'text'}, "camera_event", parent=('home_cameras', 'camera_id'), view=None)
get_camera_event = _v3_get("home_camera_events", "camera_event", view=None)
update_camera_event = _v3_update("home_camera_events", {'event_type': 'enum:visitor|delivery|unknown_person|motion|other', 'event_time': 'str*', 'note': 'text'}, "camera_event", view=None)
delete_camera_event = _v3_delete("home_camera_events")

list_guest_access = _v3_list("home_guest_access", view=_guest_view)
create_guest_access = _v3_create("home_guest_access", {'guest_name': 'str*', 'purpose': 'enum:guest|delivery|worker|other', 'code': 'str', 'valid_from': 'str', 'valid_to': 'str', 'status': 'enum:active|revoked|expired', 'note': 'text'}, "guest_access", view=_guest_view)
get_guest_access = _v3_get("home_guest_access", "guest_access", view=_guest_view)
update_guest_access = _v3_update("home_guest_access", {'guest_name': 'str*', 'purpose': 'enum:guest|delivery|worker|other', 'code': 'str', 'valid_from': 'str', 'valid_to': 'str', 'status': 'enum:active|revoked|expired', 'note': 'text'}, "guest_access", view=_guest_view)
delete_guest_access = _v3_delete("home_guest_access")

list_access_log = _v3_list("home_access_logs", view=None, parent=('home_guest_access', 'access_id'))
create_access_log = _v3_create("home_access_logs", {'event': 'enum:entered|left|denied', 'event_time': 'str*', 'note': 'text'}, "access_log", parent=('home_guest_access', 'access_id'), view=None)
get_access_log = _v3_get("home_access_logs", "access_log", view=None)
update_access_log = _v3_update("home_access_logs", {'event': 'enum:entered|left|denied', 'event_time': 'str*', 'note': 'text'}, "access_log", view=None)
delete_access_log = _v3_delete("home_access_logs")

list_pump_log = _v3_list("home_pump_logs", view=None)
create_pump_log = _v3_create("home_pump_logs", {'tank_level': 'float', 'event': 'enum:pump_on|pump_off|tank_empty|tank_full|fault', 'event_time': 'str*', 'duration_min': 'posfloat', 'note': 'text'}, "pump_log", view=None)
get_pump_log = _v3_get("home_pump_logs", "pump_log", view=None)
update_pump_log = _v3_update("home_pump_logs", {'tank_level': 'float', 'event': 'enum:pump_on|pump_off|tank_empty|tank_full|fault', 'event_time': 'str*', 'duration_min': 'posfloat', 'note': 'text'}, "pump_log", view=None)
delete_pump_log = _v3_delete("home_pump_logs")

list_pump_schedule = _v3_list("home_pump_schedules", view=None)
create_pump_schedule = _v3_create("home_pump_schedules", {'title': 'str*', 'time_from': 'str', 'time_to': 'str', 'days': 'str', 'note': 'text'}, "pump_schedule", view=None)
get_pump_schedule = _v3_get("home_pump_schedules", "pump_schedule", view=None)
update_pump_schedule = _v3_update("home_pump_schedules", {'title': 'str*', 'time_from': 'str', 'time_to': 'str', 'days': 'str', 'note': 'text'}, "pump_schedule", view=None)
delete_pump_schedule = _v3_delete("home_pump_schedules")

list_wifi_log = _v3_list("home_wifi_logs", view=None)
create_wifi_log = _v3_create("home_wifi_logs", {'isp': 'str', 'download_mbps': 'posfloat', 'upload_mbps': 'posfloat', 'issue': 'enum:slow|disconnects|no_internet|other', 'log_date': 'date', 'note': 'text'}, "wifi_log", view=None)
get_wifi_log = _v3_get("home_wifi_logs", "wifi_log", view=None)
update_wifi_log = _v3_update("home_wifi_logs", {'isp': 'str', 'download_mbps': 'posfloat', 'upload_mbps': 'posfloat', 'issue': 'enum:slow|disconnects|no_internet|other', 'log_date': 'date', 'note': 'text'}, "wifi_log", view=None)
delete_wifi_log = _v3_delete("home_wifi_logs")

list_wifi_step = _v3_list("home_wifi_steps", view=None, parent=('home_wifi_logs', 'log_id'))
create_wifi_step = _v3_create("home_wifi_steps", {'step': 'str*', 'done': 'bool', 'note': 'text'}, "wifi_step", parent=('home_wifi_logs', 'log_id'), view=None)
get_wifi_step = _v3_get("home_wifi_steps", "wifi_step", view=None)
update_wifi_step = _v3_update("home_wifi_steps", {'step': 'str*', 'done': 'bool', 'note': 'text'}, "wifi_step", view=None)
delete_wifi_step = _v3_delete("home_wifi_steps")

list_wifi_complaint = _v3_list("home_wifi_complaints", view=None)
create_wifi_complaint = _v3_create("home_wifi_complaints", {'isp': 'str*', 'issue': 'text*', 'draft_text': 'text', 'status': 'enum:draft|sent_manually'}, "wifi_complaint", view=None)
get_wifi_complaint = _v3_get("home_wifi_complaints", "wifi_complaint", view=None)
update_wifi_complaint = _v3_update("home_wifi_complaints", {'isp': 'str*', 'issue': 'text*', 'draft_text': 'text', 'status': 'enum:draft|sent_manually'}, "wifi_complaint", view=None)
delete_wifi_complaint = _v3_delete("home_wifi_complaints")

list_layout = _v3_list("home_layouts", view=None)
create_layout = _v3_create("home_layouts", {'room': 'str*', 'length_cm': 'posfloat', 'width_cm': 'posfloat1', 'style': 'str', 'note': 'text'}, "layout", view=None)
get_layout = _v3_get("home_layouts", "layout", view=None)
update_layout = _v3_update("home_layouts", {'room': 'str*', 'length_cm': 'posfloat', 'width_cm': 'posfloat1', 'style': 'str', 'note': 'text'}, "layout", view=None)
delete_layout = _v3_delete("home_layouts")

list_layout_item = _v3_list("home_layout_items", view=_layout_item_view, parent=('home_layouts', 'layout_id'))
create_layout_item = _v3_create("home_layout_items", {'item': 'str*', 'length_cm': 'posfloat', 'width_cm': 'posfloat', 'pos_x_cm': 'float', 'pos_y_cm': 'float', 'note': 'text'}, "layout_item", parent=('home_layouts', 'layout_id'), view=_layout_item_view)
get_layout_item = _v3_get("home_layout_items", "layout_item", view=_layout_item_view)
update_layout_item = _v3_update("home_layout_items", {'item': 'str*', 'length_cm': 'posfloat', 'width_cm': 'posfloat', 'pos_x_cm': 'float', 'pos_y_cm': 'float', 'note': 'text'}, "layout_item", view=_layout_item_view)
delete_layout_item = _v3_delete("home_layout_items")


# ---------- audit additions: 201 bill drafts, 206 light draft plan, 210 pump summary/draft ----------

BILL_PROVIDERS = ("desco", "dpdc", "nesco", "breb", "wasa", "titas", "other")


def _bill_view(d):
    d = dict(d)
    d["days_to_due"] = _v3_days_left(d.get("due_date"))
    d["overdue"] = d["days_to_due"] is not None and d["days_to_due"] < 0 and d["status"] in ("draft", "approved")
    d["total_due"] = round((d.get("amount") or 0) + (d.get("fine_amount") or 0), 2)
    return d


def _bill_payload(body, partial=False):
    d = {}
    if not partial or body.get("provider") is not None:
        d["provider"] = clean_enum(body.get("provider"), BILL_PROVIDERS, name="provider")
    if body.get("account_no") is not None:
        d["account_no"] = clean_str(body.get("account_no"), 100, name="account_no")
    if body.get("bill_month") is not None:
        d["bill_month"] = clean_str(body.get("bill_month"), 20, name="bill_month")
    if not partial or body.get("amount") is not None:
        d["amount"] = clean_float(body.get("amount"), "amount", minimum=0, maximum=100000000)
    if body.get("fine_amount") is not None:
        d["fine_amount"] = clean_float(body.get("fine_amount"), "fine_amount", minimum=0, maximum=100000000)
    if body.get("due_date") is not None:
        d["due_date"] = clean_date(body.get("due_date"), "due_date")
    if body.get("meter_id") is not None:
        d["meter_id"] = clean_int(body.get("meter_id"), "meter_id", minimum=1)
    if body.get("note") is not None:
        d["note"] = clean_str(body.get("note"), 500, name="note")
    return d


def create_bill_draft(h, user, body, query, params):
    """Feature 201 (draft): an electricity bill payment draft from the
    figures YOU typed (DESCO/DPDC/NESCO/BREB). Nothing is paid — the
    draft is a preview for your approval; you pay yourself."""
    d = _bill_payload(body)
    conn = db.get_conn()
    try:
        cols = ", ".join(["user_id"] + list(d.keys()))
        vals = [user["id"]] + list(d.values())
        cur = conn.execute("INSERT INTO home_bill_drafts (%s) VALUES (%s)"
                           % (cols, ", ".join(["?"] * len(vals))), vals)
        conn.commit()
        row = conn.execute("SELECT * FROM home_bill_drafts WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"draft": _bill_view(row),
                   "note_en": "Draft only — the app never pays a bill. Pay it yourself (bKash / bank / provider app) and then mark it paid here."}, status=201)
    finally:
        conn.close()


def list_bill_drafts(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM home_bill_drafts WHERE user_id=? ORDER BY due_date ASC, id DESC",
            (user["id"],)).fetchall()
        items = [_bill_view(r) for r in rows]
        due_soon = [i for i in items if i["days_to_due"] is not None and 0 <= i["days_to_due"] <= 3 and i["status"] in ("draft", "approved")]
        overdue = [i for i in items if i["overdue"]]
        return ok({"items": items, "due_soon": due_soon, "overdue": overdue})
    finally:
        conn.close()


def _bill_action(h, user, body, query, params, status, note):
    conn = db.get_conn()
    try:
        row = own_row(conn, "home_bill_drafts", clean_int(params.get("id"), name="id"), user["id"])
        conn.execute("UPDATE home_bill_drafts SET status=? WHERE id=?", (status, row["id"]))
        conn.commit()
        r = conn.execute("SELECT * FROM home_bill_drafts WHERE id=?", (row["id"],)).fetchone()
        return ok({"draft": _bill_view(r), "note_en": note})
    finally:
        conn.close()


def approve_bill_draft(h, user, body, query, params):
    return _bill_action(h, user, body, query, params, "approved",
                        "Approved but NOT paid — pay it yourself, then mark it paid here.")


def mark_bill_paid(h, user, body, query, params):
    return _bill_action(h, user, body, query, params, "paid",
                        "Marked paid — this only records that YOU paid it.")


def bill_draft_from_meter(h, user, body, query, params):
    """Feature 201: build a bill draft from one of your meter readings —
    the amount starts as that reading's bill ESTIMATE (labelled), and
    you confirm or correct it. No OCR, no provider connection."""
    mid = clean_int(params.get("id"), name="id")
    provider = clean_enum(body.get("provider"), BILL_PROVIDERS, name="provider")
    due_date = clean_date(body.get("due_date"), name="due_date")
    conn = db.get_conn()
    try:
        meters = conn.execute(
            "SELECT * FROM home_meters WHERE user_id=? AND utility='electricity'"
            " ORDER BY COALESCE(reading_date, date(created_at)) ASC, id ASC",
            (user["id"],)).fetchall()
        rows = [dict(r) for r in meters]
        target = None
        for i, it in enumerate(rows):
            if it["id"] == mid:
                target = it
                if i > 0:
                    prev = rows[i - 1]
                    usage = round(it["reading"] - prev["reading"], 2)
                    rate = it.get("rate_per_unit") or prev.get("rate_per_unit")
                    it["bill_estimate"] = round(usage * rate, 2) if rate and usage >= 0 else None
                else:
                    it["bill_estimate"] = None
                break
        if target is None:
            raise LookupError("meter reading not found")
        amount = body.get("amount")
        if amount in (None, ""):
            if target.get("bill_estimate") is None:
                raise ValueError("no bill estimate for this reading (need two readings + a rate) — enter the amount yourself")
            amount = target["bill_estimate"]
            source = "meter-reading estimate — check your actual bill"
        else:
            amount = clean_float(amount, "amount", minimum=0, maximum=100000000)
            source = "your entered amount"
        cur = conn.execute(
            "INSERT INTO home_bill_drafts (user_id, provider, account_no, bill_month, amount, due_date, meter_id, status, note)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, 'draft', ?)",
            (user["id"], provider, clean_str(body.get("account_no"), 100, name="account_no"),
             clean_str(body.get("bill_month"), 20, name="bill_month"), amount, due_date, mid, source))
        conn.commit()
        row = conn.execute("SELECT * FROM home_bill_drafts WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"draft": _bill_view(row), "amount_source": source,
                   "note_en": "Draft only — the app never pays a bill."}, status=201)
    finally:
        conn.close()


def bill_schedule_reminder(h, user, body, query, params):
    """Feature 201 (approval): schedule a reminder for one bill draft."""
    bid = clean_int(params.get("id"), name="id")
    conn = db.get_conn()
    try:
        draft = own_row(conn, "home_bill_drafts", bid, user["id"])
    finally:
        conn.close()
    payload = {"bill_id": bid,
               "title": "Electricity bill due %s: ৳%s (%s)" % (
                   draft.get("due_date") or "soon", draft.get("amount"), draft.get("provider")),
               "due_at": (draft.get("due_date") or "") + " 09:00:00" if draft.get("due_date") else None}
    return _v3_schedule_for(h, user, body, "home_bill_reminder", payload)


def _exec_bill(conn, user, payload):
    return _v3_reminder(conn, user, payload,
                        (payload.get("title") or "Electricity bill reminder")
                        + " — pay it yourself; the app never pays.")


SCHEDULED_ACTIONS["home_bill_reminder"] = _exec_bill


def lights_draft_plan(h, user, body, query, params):
    """Feature 206 (preview): a light schedule DRAFT from your evening /
    bedtime / wake times. Nothing is switched — approve to save it."""
    evening = clean_str(body.get("evening_time"), 10, name="evening_time") or "18:00"
    bedtime = clean_str(body.get("bedtime"), 10, name="bedtime") or "22:30"
    wake = clean_str(body.get("wake_time"), 10, name="wake_time") or "06:00"
    for label, t in (("evening_time", evening), ("bedtime", bedtime), ("wake_time", wake)):
        if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", t):
            raise ValueError("%s must be HH:MM" % label)
    rooms = body.get("rooms")
    if rooms is not None and (not isinstance(rooms, list) or not rooms):
        raise ValueError("rooms must be a non-empty list")
    rooms = rooms or ["Living room", "Bedroom"]
    # off = 30 minutes after bedtime (dim first, then off)
    _bh, _bm = int(bedtime[:2]), int(bedtime[3:5])
    _off = "%02d:%02d" % ((_bh + (_bm + 30) // 60) % 24, (_bm + 30) % 60)
    plan = []
    for room in rooms:
        room = clean_str(room, 100, required=True, name="rooms[]")
        plan.append({"room": room, "action": "on", "trigger": "evening",
                     "trigger_time": evening, "brightness": 100,
                     "note": "On at evening"})
        plan.append({"room": room, "action": "dim", "trigger": "bedtime",
                     "trigger_time": bedtime, "brightness": 30,
                     "note": "Dim at bedtime"})
        plan.append({"room": room, "action": "off", "trigger": "bedtime",
                     "trigger_time": _off, "brightness": 0,
                     "note": "Off 30 minutes after bedtime"})
        plan.append({"room": room, "action": "on", "trigger": "other",
                     "trigger_time": wake, "brightness": 80,
                     "note": "On at wake time"})
    return ok({"plan": plan, "evening_time": evening, "bedtime": bedtime,
               "wake_time": wake,
               "note_en": "Draft only — no light is switched by the app. Approve to save this schedule, then switch the lights yourself (or set reminders on each row)."})


def lights_draft_plan_apply(h, user, body, query, params):
    """Feature 206 (approval): save the draft plan as light schedules."""
    preview = lights_draft_plan(h, user, body, query, params)
    plan = preview[1]["plan"]
    conn = db.get_conn()
    try:
        ids = []
        for p in plan:
            cur = conn.execute(
                "INSERT INTO home_lights (user_id, room, device_name, action, trigger_time, trigger, brightness, note)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (user["id"], p["room"], p["room"] + " light", p["action"],
                 p["trigger_time"], p["trigger"], p["brightness"], p["note"]))
            ids.append(cur.lastrowid)
        audit_action(conn, user["id"], "home_light_plan_apply", "%d rows" % len(ids))
        conn.commit()
        return ok({"created": len(ids), "light_ids": ids,
                   "note_en": "Schedule saved. The app never switches a light — use each row's reminder, or switch them yourself."}, status=201)
    finally:
        conn.close()


def lights_plan(h, user, body, query, params):
    """Feature 206: today's compiled light plan from your saved schedules."""
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM home_lights WHERE user_id=? ORDER BY trigger_time ASC, id ASC",
            (user["id"],)).fetchall()
        return ok({"plan": row_dicts(rows),
                   "note_en": "Your saved light schedule — the app never switches a light."})
    finally:
        conn.close()


def pump_logs_summary(h, user, body, query, params):
    """Feature 210: pump runtime summary from YOUR logs — total minutes,
    runs, longest run, long-run warning, average tank level."""
    days = clean_int((query.get("days") or ["7"])[0], "days", minimum=1, maximum=90, default=7)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM home_pump_logs WHERE user_id=? AND date(COALESCE(event_time, created_at)) >= date('now', ?)"
            " ORDER BY COALESCE(event_time, created_at) ASC",
            (user["id"], "-%d days" % days)).fetchall()
        logs = [dict(r) for r in rows]
        total = round(sum(l.get("duration_min") or 0 for l in logs), 1)
        runs = len([l for l in logs if l.get("event") == "pump_on"])
        longest = max([l.get("duration_min") or 0 for l in logs], default=0)
        levels = [l["tank_level"] for l in logs if l.get("tank_level") is not None]
        avg_level = round(sum(levels) / len(levels), 1) if levels else None
        return ok({"days": days, "logs": logs, "total_runtime_min": total,
                   "pump_on_runs": runs, "longest_run_min": longest,
                   "long_run_warning": longest > 60,
                   "avg_tank_level": avg_level,
                   "last_event": logs[-1] if logs else None,
                   "note_en": "From your own pump logs only. A run over 60 minutes may mean the tank sensor or float switch needs checking — the app never controls the pump."})
    finally:
        conn.close()


def pump_schedule_draft(h, user, body, query, params):
    """Feature 210 (preview): propose pump windows from YOUR past
    pump-on logs — the most common pump-on hour, on the days it ran.
    Nothing is scheduled until you approve."""
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT event_time FROM home_pump_logs WHERE user_id=? AND event='pump_on'"
            " ORDER BY COALESCE(event_time, created_at) DESC LIMIT 60",
            (user["id"],)).fetchall()
    finally:
        conn.close()
    if not rows:
        raise ValueError("no pump-on logs yet — log a few pump runs first, then I'll propose a schedule")
    from collections import Counter as _C
    hours = _C()
    days = set()
    for r in rows:
        t = r["event_time"] or ""
        m = re.match(r"^\d{4}-\d{2}-\d{2}[ T](\d{2}):", t)
        if m:
            hours[int(m.group(1))] += 1
        d = t[:10]
        if re.match(r"^\d{4}-\d{2}-\d{2}$", d):
            try:
                days.add(date.fromisoformat(d).strftime("%a").lower()[:3])
            except ValueError:
                pass
    if not hours:
        raise ValueError("your pump logs have no usable times — use 'YYYY-MM-DD HH:MM' event times")
    top_hour, _n = hours.most_common(1)[0]
    return ok({"proposal": {"title": "Pump run (from your logs)",
                           "time_from": "%02d:00" % top_hour,
                           "time_to": "%02d:00" % ((top_hour + 1) % 24),
                           "days": sorted(days) or ["sat", "sun", "mon", "tue", "wed", "thu", "fri"],
                           "note": "Most common pump-on hour in your logs: %02d:00 (%d runs)" % (top_hour, _n)},
               "note_en": "Draft only — the pump is never switched by the app. Approve to save this schedule, then run the pump yourself (or set a reminder on it)."})


def pump_schedule_draft_apply(h, user, body, query, params):
    """Feature 210 (approval): save the proposed pump schedule."""
    preview = pump_schedule_draft(h, user, body, query, params)
    p = preview[1]["proposal"]
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO home_pump_schedules (user_id, title, time_from, time_to, days, note)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], p["title"], p["time_from"], p["time_to"],
             ",".join(p["days"]), p["note"]))
        conn.commit()
        row = conn.execute("SELECT * FROM home_pump_schedules WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"schedule": dict(row),
                   "note_en": "Schedule saved. The app never runs the pump — set a reminder on it, or run it yourself."}, status=201)
    finally:
        conn.close()


ROUTES += [
    ("POST", "/api/v2/home/bill-drafts", "create_bill_draft"),
    ("GET", "/api/v2/home/bill-drafts", "list_bill_drafts"),
    ("POST", "/api/v2/home/bill-drafts/{id}/approve", "approve_bill_draft"),
    ("POST", "/api/v2/home/bill-drafts/{id}/mark-paid", "mark_bill_paid"),
    ("POST", "/api/v2/home/bill-drafts/from-meter/{id}", "bill_draft_from_meter"),
    ("POST", "/api/v2/home/bill-drafts/{id}/schedule-reminder", "bill_schedule_reminder"),
    ("POST", "/api/v2/home/lights/draft-plan", "lights_draft_plan"),
    ("POST", "/api/v2/home/lights/draft-plan/apply", "lights_draft_plan_apply"),
    ("GET", "/api/v2/home/lights/plan", "lights_plan"),
    ("GET", "/api/v2/home/pump-logs/summary", "pump_logs_summary"),
    ("POST", "/api/v2/home/pump-schedules/draft", "pump_schedule_draft"),
    ("POST", "/api/v2/home/pump-schedules/draft/apply", "pump_schedule_draft_apply"),
    ("GET", "/api/v2/home/camera-summary", "camera_summary"),
    ("POST", "/api/v2/home/guest-access/{id}/code", "guest_access_code"),
    ("POST", "/api/v2/home/maintenance/{id}/schedule-reminder", "maintenance_schedule"),
    ("POST", "/api/v2/home/pump-schedules/{id}/schedule-reminder", "pump_schedule"),
    ("POST", "/api/v2/home/lights/{id}/schedule-reminder", "light_schedule"),
    ("GET", "/api/v2/home/scheduled-jobs", "list_scheduled_jobs"),
    ("GET", "/api/v2/home/lights", "list_light"),
    ("POST", "/api/v2/home/lights", "create_light"),
    ("GET", "/api/v2/home/lights/{id}", "get_light"),
    ("PUT", "/api/v2/home/lights/{id}", "update_light"),
    ("DELETE", "/api/v2/home/lights/{id}", "delete_light"),
    ("GET", "/api/v2/home/cameras", "list_camera"),
    ("POST", "/api/v2/home/cameras", "create_camera"),
    ("GET", "/api/v2/home/cameras/{id}", "get_camera"),
    ("PUT", "/api/v2/home/cameras/{id}", "update_camera"),
    ("DELETE", "/api/v2/home/cameras/{id}", "delete_camera"),
    ("GET", "/api/v2/home/cameras/{id}/events", "list_camera_event"),
    ("POST", "/api/v2/home/cameras/{id}/events", "create_camera_event"),
    ("GET", "/api/v2/home/camera-events/{id}", "get_camera_event"),
    ("PUT", "/api/v2/home/camera-events/{id}", "update_camera_event"),
    ("DELETE", "/api/v2/home/camera-events/{id}", "delete_camera_event"),
    ("GET", "/api/v2/home/guest-access", "list_guest_access"),
    ("POST", "/api/v2/home/guest-access", "create_guest_access"),
    ("GET", "/api/v2/home/guest-access/{id}", "get_guest_access"),
    ("PUT", "/api/v2/home/guest-access/{id}", "update_guest_access"),
    ("DELETE", "/api/v2/home/guest-access/{id}", "delete_guest_access"),
    ("GET", "/api/v2/home/guest-access/{id}/logs", "list_access_log"),
    ("POST", "/api/v2/home/guest-access/{id}/logs", "create_access_log"),
    ("GET", "/api/v2/home/access-logs/{id}", "get_access_log"),
    ("PUT", "/api/v2/home/access-logs/{id}", "update_access_log"),
    ("DELETE", "/api/v2/home/access-logs/{id}", "delete_access_log"),
    ("GET", "/api/v2/home/pump-logs", "list_pump_log"),
    ("POST", "/api/v2/home/pump-logs", "create_pump_log"),
    ("GET", "/api/v2/home/pump-logs/{id}", "get_pump_log"),
    ("PUT", "/api/v2/home/pump-logs/{id}", "update_pump_log"),
    ("DELETE", "/api/v2/home/pump-logs/{id}", "delete_pump_log"),
    ("GET", "/api/v2/home/pump-schedules", "list_pump_schedule"),
    ("POST", "/api/v2/home/pump-schedules", "create_pump_schedule"),
    ("GET", "/api/v2/home/pump-schedules/{id}", "get_pump_schedule"),
    ("PUT", "/api/v2/home/pump-schedules/{id}", "update_pump_schedule"),
    ("DELETE", "/api/v2/home/pump-schedules/{id}", "delete_pump_schedule"),
    ("GET", "/api/v2/home/wifi-logs", "list_wifi_log"),
    ("POST", "/api/v2/home/wifi-logs", "create_wifi_log"),
    ("GET", "/api/v2/home/wifi-logs/{id}", "get_wifi_log"),
    ("PUT", "/api/v2/home/wifi-logs/{id}", "update_wifi_log"),
    ("DELETE", "/api/v2/home/wifi-logs/{id}", "delete_wifi_log"),
    ("GET", "/api/v2/home/wifi-logs/{id}/steps", "list_wifi_step"),
    ("POST", "/api/v2/home/wifi-logs/{id}/steps", "create_wifi_step"),
    ("GET", "/api/v2/home/wifi-steps/{id}", "get_wifi_step"),
    ("PUT", "/api/v2/home/wifi-steps/{id}", "update_wifi_step"),
    ("DELETE", "/api/v2/home/wifi-steps/{id}", "delete_wifi_step"),
    ("GET", "/api/v2/home/wifi-complaints", "list_wifi_complaint"),
    ("POST", "/api/v2/home/wifi-complaints", "create_wifi_complaint"),
    ("GET", "/api/v2/home/wifi-complaints/{id}", "get_wifi_complaint"),
    ("PUT", "/api/v2/home/wifi-complaints/{id}", "update_wifi_complaint"),
    ("DELETE", "/api/v2/home/wifi-complaints/{id}", "delete_wifi_complaint"),
    ("GET", "/api/v2/home/layouts", "list_layout"),
    ("POST", "/api/v2/home/layouts", "create_layout"),
    ("GET", "/api/v2/home/layouts/{id}", "get_layout"),
    ("PUT", "/api/v2/home/layouts/{id}", "update_layout"),
    ("DELETE", "/api/v2/home/layouts/{id}", "delete_layout"),
    ("GET", "/api/v2/home/layouts/{id}/items", "list_layout_item"),
    ("POST", "/api/v2/home/layouts/{id}/items", "create_layout_item"),
    ("GET", "/api/v2/home/layout-items/{id}", "get_layout_item"),
    ("PUT", "/api/v2/home/layout-items/{id}", "update_layout_item"),
    ("DELETE", "/api/v2/home/layout-items/{id}", "delete_layout_item"),
]

META["features"] = sorted(set(META.get("features", [])) | set([206, 207, 208, 210, 211, 216]))
