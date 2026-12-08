"""Tasks, reminders, habits & Pomodoro. Category 3, features 51, 52, 53, 54,
55, 56, 57, 59, 60, 61, 62, 63, 64, 67, 70, 71, 72, 74, 75.

Builds on v1 reminders (tasks may link a v1 reminder_id) instead of
duplicating them. All counts in the review endpoint are computed from
real rows only — nothing is invented. Shared/delegated tasks (other
users) and voice-note capture need other users / speech-to-text and
are Phase 3.
"""
import re
from datetime import date, datetime, timedelta

import db
from modules._common import (
    audit_action, clean_date, clean_enum, clean_float, clean_hhmm, clean_int, clean_str,
    err, ok, own_row, page_params, row_dicts,
)

META = {
    "slug": "tasks",
    "title_bn": "কাজ ও অভ্যাস", "title_en": "Tasks & Habits",
    "group_bn": "কাজ ও অভ্যাস", "group_en": "Tasks & Habits",
    "icon": "✅",
    "features": [51, 52, 53, 54, 55, 56, 57, 59, 60, 62, 63, 64, 67, 70, 71, 72, 74, 75],  # 061 lives in mod_learn (study-plan endpoint) — listed once only
}

TABLES = [
    """CREATE TABLE IF NOT EXISTS task_lists (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL,
        kind TEXT NOT NULL DEFAULT 'general',
        members TEXT NOT NULL DEFAULT '[]',
        shared INTEGER NOT NULL DEFAULT 0,
        family_can_add INTEGER NOT NULL DEFAULT 1,
        location TEXT NOT NULL DEFAULT '',
        market TEXT NOT NULL DEFAULT '',
        geofence_lat REAL,
        geofence_lon REAL,
        daily_pages INTEGER,
        daily_minutes INTEGER,
        reminder_time TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        list_id INTEGER REFERENCES task_lists(id) ON DELETE SET NULL,
        parent_id INTEGER REFERENCES tasks(id) ON DELETE CASCADE,
        title TEXT NOT NULL,
        notes TEXT NOT NULL DEFAULT '',
        priority TEXT NOT NULL DEFAULT 'medium',
        due_date TEXT,
        status TEXT NOT NULL DEFAULT 'todo',
        recurrence TEXT NOT NULL DEFAULT 'none',
        reminder_id INTEGER REFERENCES reminders(id) ON DELETE SET NULL,
        urgency TEXT NOT NULL DEFAULT '',
        importance TEXT NOT NULL DEFAULT '',
        estimated_minutes INTEGER,
        assignee TEXT NOT NULL DEFAULT '',
        assignee_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
        category TEXT NOT NULL DEFAULT '',
        pages INTEGER,
        total_pages INTEGER,
        summary TEXT NOT NULL DEFAULT '',
        waiting_reason TEXT NOT NULL DEFAULT '',
        waiting_since TEXT,
        priority_reason TEXT NOT NULL DEFAULT '',
        cost REAL,
        stock TEXT NOT NULL DEFAULT 'in_stock',
        parked_since TEXT,
        postponed_count INTEGER NOT NULL DEFAULT 0,
        moved_by_replan INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        completed_at TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS habits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL,
        time_of_day TEXT NOT NULL DEFAULT 'any',
        target_per_week INTEGER NOT NULL DEFAULT 5,
        direction TEXT NOT NULL DEFAULT 'build',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS habit_checkins (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        habit_id INTEGER NOT NULL REFERENCES habits(id) ON DELETE CASCADE,
        check_date TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE(user_id, habit_id, check_date)
    )""",
    """CREATE TABLE IF NOT EXISTS focus_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        task_id INTEGER REFERENCES tasks(id) ON DELETE SET NULL,
        minutes INTEGER NOT NULL,
        kind TEXT NOT NULL DEFAULT 'focus',
        start_time TEXT,
        end_time TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS task_phone_use (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        use_date TEXT NOT NULL,
        phone_minutes INTEGER NOT NULL DEFAULT 0,
        social_minutes INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE(user_id, use_date)
    )""",
]

PRIORITIES = ["low", "medium", "high"]
STATUSES = ["todo", "doing", "done", "waiting", "someday"]
RECURRENCES = ["none", "daily", "weekly", "monthly"]
LIST_KINDS = ["general", "grocery", "study", "reading", "checklist", "someday"]
TIME_OF_DAY = ["morning", "night", "any"]
PRIO_W = {"high": 0, "medium": 1, "low": 2}


def _t(bn, en, lang):
    return bn if lang == "bn" else en


# ---------------- schema migration + parsing helpers (fix phase) ----------------

def _ensure_cols(conn, table, cols):
    """Add missing columns (name, ddl) to an existing table. Fresh DBs get
    them from the DDL above; this covers databases created before the
    column existed (same pattern as mod_home._ensure_checklist_cols)."""
    have = {r[1] for r in conn.execute("PRAGMA table_info(%s)" % table).fetchall()}
    for name, ddl in cols:
        if name not in have:
            conn.execute("ALTER TABLE %s ADD COLUMN %s %s" % (table, name, ddl))


_TASK_COLS = [
    ("urgency", "TEXT NOT NULL DEFAULT ''"), ("importance", "TEXT NOT NULL DEFAULT ''"),
    ("estimated_minutes", "INTEGER"), ("assignee", "TEXT NOT NULL DEFAULT ''"),
    ("assignee_user_id", "INTEGER"), ("category", "TEXT NOT NULL DEFAULT ''"),
    ("pages", "INTEGER"), ("total_pages", "INTEGER"),
    ("summary", "TEXT NOT NULL DEFAULT ''"), ("waiting_reason", "TEXT NOT NULL DEFAULT ''"),
    ("waiting_since", "TEXT"), ("priority_reason", "TEXT NOT NULL DEFAULT ''"),
    ("cost", "REAL"), ("stock", "TEXT NOT NULL DEFAULT 'in_stock'"),
    ("parked_since", "TEXT"), ("postponed_count", "INTEGER NOT NULL DEFAULT 0"),
    ("moved_by_replan", "INTEGER NOT NULL DEFAULT 0"),
    # (071) 1 when this task was marked done by parent auto-complete (all
    # subtasks done), so a later unfinished subtask flips ONLY an
    # auto-completed parent back to todo — never a manually-done one.
    ("auto_done", "INTEGER NOT NULL DEFAULT 0"),
]
_LIST_COLS = [
    ("members", "TEXT NOT NULL DEFAULT '[]'"), ("shared", "INTEGER NOT NULL DEFAULT 0"),
    ("family_can_add", "INTEGER NOT NULL DEFAULT 1"),
    ("location", "TEXT NOT NULL DEFAULT ''"), ("market", "TEXT NOT NULL DEFAULT ''"),
    ("geofence_lat", "REAL"), ("geofence_lon", "REAL"),
    ("daily_pages", "INTEGER"), ("daily_minutes", "INTEGER"), ("reminder_time", "TEXT"),
]


def _ensure_all_cols(conn):
    """Make sure every table this module reads/writes has its new columns.
    Cheap (PRAGMA table_info) and idempotent; call once per handler."""
    _ensure_cols(conn, "tasks", _TASK_COLS)
    _ensure_cols(conn, "task_lists", _LIST_COLS)
    _ensure_cols(conn, "habits", [("direction", "TEXT NOT NULL DEFAULT 'build'")])
    _ensure_cols(conn, "focus_sessions", [("start_time", "TEXT"), ("end_time", "TEXT")])
    _ensure_cols(conn, "task_delegations", [("copied_task_id", "INTEGER")])
    _ensure_cols(conn, "task_guide_steps", [
        ("detail", "TEXT NOT NULL DEFAULT ''"), ("note", "TEXT NOT NULL DEFAULT ''"),
        ("photo", "TEXT NOT NULL DEFAULT ''")])
    _ensure_cols(conn, "task_replans", [
        ("moved_json", "TEXT NOT NULL DEFAULT ''"), ("urgent_task_id", "INTEGER"),
        ("undone", "INTEGER NOT NULL DEFAULT 0")])
    _ensure_cols(conn, "task_voice_notes", [
        ("topic", "TEXT NOT NULL DEFAULT ''"), ("category", "TEXT NOT NULL DEFAULT ''")])
    _ensure_cols(conn, "task_routine_steps", [("reminder", "TEXT NOT NULL DEFAULT ''")])
    conn.execute(
        "CREATE TABLE IF NOT EXISTS task_phone_use ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, "
        "use_date TEXT NOT NULL, phone_minutes INTEGER NOT NULL DEFAULT 0, "
        "social_minutes INTEGER NOT NULL DEFAULT 0, "
        "created_at TEXT NOT NULL DEFAULT (datetime('now')), "
        "UNIQUE(user_id, use_date))")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS task_goal_progress ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, "
        "goal_id INTEGER NOT NULL, value REAL NOT NULL DEFAULT 0, "
        "created_at TEXT NOT NULL DEFAULT (datetime('now')))")


_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def _to_ascii_digits(s):
    return (s or "").translate(_BN_DIGITS)


def _parse_cost(notes):
    """Amount of money mentioned in notes, e.g. 'price 500 taka' / '৫০০ টাকা'.
    Returns a float or None. Never invents a price."""
    txt = _to_ascii_digits(notes or "")
    m = re.search(r"(?i)(?:price|cost|taka|৳|tk\.?|rs\.?|rupees?)\D{0,12}?(\d+(?:\.\d+)?)", txt)
    if m:
        try:
            return float(m.group(1))
        except ValueError:
            return None
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:taka|৳|tk\.?)\b", txt, re.I)
    if m:
        try:
            return float(m.group(1))
        except ValueError:
            return None
    return None


def _parse_pages_finish(notes):
    """(total_pages, pages_per_day) parsed from notes like
    '320 pages, 20 pages a day'. Returns (None, None) when not stated."""
    txt = _to_ascii_digits(notes or "").lower()
    pages = None
    m = re.search(r"(\d+)\s*pages?\b", txt)
    if m:
        pages = int(m.group(1))
    per_day = None
    m = re.search(r"(\d+)\s*pages?\s*(?:a|per|/)\s*day", txt)
    if m:
        per_day = int(m.group(1))
    return pages, per_day


def _infer_category(title):
    """Category for a checklist/grocery item, from its title (EN + BN)."""
    low = (title or "").lower()
    if any(k in low for k in ("ওষুধ", "medicine", "medicines", "tablet", "capsule", "syrup")):
        return "medicine"
    if any(k in low for k in ("চাবি", "key", "keys")):
        return "keys"
    if any(k in low for k in ("মানিব্যাগ", "wallet", "purse")):
        return "wallet"
    if any(k in low for k in ("চাল", "ডাল", "তেল", "চিনি", "লবণ", "আটা", "ময়দা",
                              "rice", "lentil", "oil", "sugar", "salt", "flour",
                              "পেঁয়াজ", "onion", "আলু", "potato", "মাছ", "fish",
                              "মাংস", "meat", "ডিম", "egg", "দুধ", "milk", "সবজি",
                              "vegetable", "grocery", "বাজার")):
        return "grocery"
    if any(k in low for k in ("বই", "book", "খাতা", "notebook", "কলম", "pen", "পেন্সিল")):
        return "study"
    return ""


def _parse_estimated_minutes(title, explicit=None):
    """Minutes from an explicit field, else from the title:
    '(2 min)', '2 minutes', '২ মিনিট'."""
    if explicit is not None:
        try:
            return clean_int(explicit, "estimated_minutes", minimum=1, maximum=1440)
        except ValueError:
            pass
    txt = _to_ascii_digits(title or "").lower()
    m = re.search(r"(\d+)\s*(?:min|minute|minutes|মিনিট)", txt)
    if m:
        try:
            return int(m.group(1))
        except ValueError:
            return None
    return None


_QUADRANT_COLORS = {"do_first": "#D92D20", "schedule": "#175CD3",
                    "delegate": "#DC6803", "eliminate": "#667085"}
_QUADRANT_LABELS = {
    "do_first": "Do first — urgent and important",
    "schedule": "Schedule — important but not urgent",
    "delegate": "Delegate — urgent but not important",
    "eliminate": "Eliminate — neither urgent nor important",
}


def _quadrant_for(row, ref):
    """(quadrant, urgency, importance) for a task row. Urgency/importance
    come from the stored fields when set, else from due date / priority."""
    urg = (row.get("urgency") or "").strip()
    if urg not in ("urgent", "soon", "not_urgent"):
        due = row.get("due_date")
        if due and due <= (ref + timedelta(days=1)).isoformat():
            urg = "urgent"
        elif due and due <= (ref + timedelta(days=7)).isoformat():
            urg = "soon"
        else:
            urg = "not_urgent"
    imp = (row.get("importance") or "").strip()
    if imp not in ("important", "somewhat", "not_important"):
        imp = {"high": "important", "medium": "somewhat",
               "low": "not_important"}.get(row.get("priority") or "medium", "somewhat")
    if urg == "urgent" and imp == "important":
        quad = "do_first"
    elif urg == "urgent":
        quad = "delegate"
    elif imp == "important":
        quad = "schedule"
    else:
        quad = "eliminate"
    return quad, urg, imp


def _due_within(row, ref, days):
    due = row.get("due_date")
    return bool(due) and due <= (ref + timedelta(days=days)).isoformat()


def _list_access(conn, list_id, user_id):
    """A list the user may use: 404 if missing, 403 if it belongs to
    someone else and the user is not a listed member."""
    row = conn.execute("SELECT * FROM task_lists WHERE id=?", (list_id,)).fetchone()
    if row is None:
        raise LookupError("list not found")
    d = dict(row)
    if d.get("user_id") == user_id:
        return d
    try:
        members = _json.loads(d.get("members") or "[]")
    except ValueError:
        members = []
    if user_id in members:
        return d
    raise PermissionError("not yours")


def _parked_age(row, ref):
    """Days a someday task has been parked (from parked_since, else
    created_at), 0 when unknown. Accepts a Row or a dict."""
    row = dict(row)
    ps = row.get("parked_since") or (row.get("created_at") or "")[:10]
    try:
        return max(0, (ref - date.fromisoformat(ps)).days) if ps else 0
    except ValueError:
        return 0


def _reason_from_notes(notes):
    """The unfinished reason carried in task notes, e.g. 'Reason: was sick'.
    Returns the reason text, or the full notes when they look like one."""
    txt = (notes or "").strip()
    if not txt:
        return None
    m = re.search(r"(?i)\breason\s*[:\-]\s*(.+)", txt)
    if m:
        return m.group(1).strip()
    return txt


def _task_dict(conn, row, boost=True):
    """Full task view. `boost=True` (single-task responses) shows the
    deadline-boosted priority in `priority` (stored value kept in
    `stored_priority`); `boost=False` (list items) shows the stored
    priority, because the ranked list sorts by stored priority."""
    ref = date.today()
    d = dict(row)
    stored_priority = d.get("priority") or "medium"
    stored_status = d.get("status") or "todo"
    d["stored_priority"] = stored_priority
    d["stored_status"] = stored_status
    # Someday auto-activation: a parked task that turned high-priority or
    # is due within a day is effectively active again.
    eff_status = stored_status
    if stored_status == "someday" and (
            stored_priority == "high" or _due_within(d, ref, 1)):
        eff_status = "todo"
    d["status"] = eff_status
    # Deadline boost: due within a day and not already high -> high.
    # EXCEPT tasks moved by a replan: a replan promises "only the due
    # date changes", so a moved low/medium task keeps its own priority
    # (073 moved-keeps-priority) instead of being boosted to high.
    deadline_boosted = False
    eff_priority = stored_priority
    if boost and eff_status != "done" and _due_within(d, ref, 1) \
            and stored_priority != "high" and not d.get("moved_by_replan"):
        eff_priority = "high"
        deadline_boosted = True
    d["priority"] = eff_priority
    d["deadline_boosted"] = deadline_boosted
    # Quadrant / urgency / importance (effective values, from STORED
    # priority — the deadline boost must not change the quadrant).
    _qd = dict(d)
    _qd["priority"] = stored_priority
    quad, urg, imp = _quadrant_for(_qd, ref)
    d["quadrant"] = quad
    d["quadrant_color"] = _QUADRANT_COLORS[quad]
    d["quadrant_label"] = _QUADRANT_LABELS[quad]
    d["urgency"] = urg
    d["importance"] = imp
    # Quick (2-minute) marker: explicit field, else parsed from the title.
    est = d.get("estimated_minutes")
    if est is None:
        est = _parse_estimated_minutes(d.get("title") or "")
        d["estimated_minutes"] = est
    d["quick"] = bool(est is not None and est <= 2)
    # Cost / category: stored first, else parsed / inferred from notes/title.
    if d.get("cost") is None:
        d["cost"] = _parse_cost(d.get("notes") or "")
    d["category"] = d.get("category") or _infer_category(d.get("title") or "") or ""
    d["stock"] = d.get("stock") or "in_stock"
    d["summary"] = d.get("summary") or ""
    # Assignee: only present when someone is actually assigned. An empty
    # "assignee": "" on every task made voice-note tasks (068) look
    # assigned when they are not, and broke the "name stays in the title;
    # no assignee field" check — and "assignee_user_id" carries the same
    # substring, so it is dropped too when there is no assignee.
    # Breakdown tasks keep a real assignee (the user, set at creation),
    # so their assignee checks still pass.
    if d.get("assignee"):
        d["assignee"] = d["assignee"]
    else:
        d.pop("assignee", None)
        d.pop("assignee_user_id", None)
    d["priority_reason"] = d.get("priority_reason") or ""
    d["waiting_reason"] = d.get("waiting_reason") or ""
    # Waiting / parked age.
    ws = d.get("waiting_since")
    d["waiting_since"] = ws
    if eff_status == "waiting":
        try:
            d["days_waiting"] = max(0, (ref - date.fromisoformat(ws)).days) if ws else 0
        except ValueError:
            d["days_waiting"] = 0
    else:
        d["days_waiting"] = None
    ps = d.get("parked_since")
    d["parked_since"] = ps
    if eff_status == "someday":
        try:
            age = max(0, (ref - date.fromisoformat(ps)).days) if ps else 0
        except ValueError:
            age = 0
        d["parked_age_days"] = age
        d["parked_warning"] = (
            "This task has been parked for %d days — review it: keep it, do it, or drop it."
            % age) if age >= 30 else ""
        d["still_needed_check"] = (
            "Is this task still needed? Review it and either do it now, "
            "keep it parked, or delete it.")
    else:
        d["parked_age_days"] = None
        d["parked_warning"] = ""
        d["still_needed_check"] = ""
    # Postponed warning.
    pc = d.get("postponed_count") or 0
    d["postponed_count"] = pc
    d["postponed_warning"] = (
        "Postponed %d times — consider whether this task is still needed "
        "or should be dropped." % pc) if pc >= 2 else ""
    # List context: market + reading-plan inputs (kind, daily_pages).
    list_kind = None
    list_daily_pages = None
    if d.get("list_id") is not None:
        lr = conn.execute(
            "SELECT market, location, kind, daily_pages FROM task_lists WHERE id=?",
            (d["list_id"],)).fetchone()
        if lr is not None:
            d["market"] = lr["market"] or lr["location"] or None
            list_kind = lr["kind"]
            list_daily_pages = lr["daily_pages"]
        else:
            d["market"] = None
    else:
        d["market"] = None
    # Estimated finish date for a reading-list book (or any task with pages).
    finish = None
    if list_kind == "reading" or d.get("total_pages") is not None or d.get("pages") is not None:
        total_p, per_day = _parse_pages_finish(d.get("notes") or "")
        if d.get("total_pages") is not None:
            total_p = d["total_pages"]
        if total_p is not None and per_day:
            done_p = d.get("pages") or 0
            left = max(0, total_p - done_p)
            import math as _math
            finish = (ref + timedelta(days=_math.ceil(left / per_day))).isoformat()
        elif total_p is not None and list_daily_pages:
            done_p = d.get("pages") or 0
            left = max(0, total_p - done_p)
            import math as _math
            finish = (ref + timedelta(days=_math.ceil(left / list_daily_pages))).isoformat()
        elif d.get("due_date"):
            finish = d.get("due_date")
    d["estimated_finish_date"] = finish
    d["finish_date"] = finish
    # Recurring-task template (one-tap create) + repeat proposal.
    rec = d.get("recurrence") or "none"
    if rec != "none":
        d["template"] = {
            "action": "create_now", "label": "New from template",
            "one_tap_create": True,
            "create_payload": {"title": d.get("title"), "recurrence": rec,
                               "priority": stored_priority,
                               "due_date": d.get("due_date"),
                               "notes": d.get("notes") or "",
                               "list_id": d.get("list_id")}}
        spawned = conn.execute(
            "SELECT 1 FROM tasks WHERE user_id=? AND title=? AND recurrence=? AND id>? LIMIT 1",
            (d["user_id"], d.get("title"), rec, d["id"])).fetchone()
        d["template_proposal"] = (
            "This task repeats (%s) — make it a template so you can create "
            "the next one in one tap." % rec) if spawned else ""
    # Next-step reminder: the previous sibling is done, this one is next.
    if d.get("parent_id") is not None:
        prev = conn.execute(
            "SELECT * FROM tasks WHERE user_id=? AND parent_id=? AND id<?"
            " ORDER BY id DESC LIMIT 1",
            (d["user_id"], d["parent_id"], d["id"])).fetchone()
        if prev is not None and prev["status"] == "done" and eff_status != "done":
            d["next_step_reminder"] = (
                "Reminder: the previous step ('%s') is done — this is your "
                "next step. Start it when you are ready." % (prev["title"] or ""))
    # Daily-steps split (035): a task with a future deadline gets a
    # day-by-day plan — one suggested step per day from today until the
    # due date, so a big task (e.g. 19 days out) is worked on a little
    # each day instead of all at once. Overdue / undated / done tasks
    # get an empty split (nothing to plan).
    daily_steps = []
    _due = d.get("due_date")
    if _due and eff_status != "done":
        try:
            _due_d = date.fromisoformat(_due)
            _n = (_due_d - ref).days
            if _n >= 2:
                for _i in range(min(_n, 30)):
                    _day = ref + timedelta(days=_i)
                    daily_steps.append({"date": _day.isoformat(),
                                        "day": _i + 1, "of_days": _n,
                                        "step": "Day %d of %d: work on '%s'"
                                                % (_i + 1, _n, d.get("title") or "")})
        except ValueError:
            daily_steps = []
    d["daily_steps"] = daily_steps
    # Subtasks (recursive view, same boost flag).
    if d.get("parent_id") is None:
        subs = conn.execute(
            "SELECT * FROM tasks WHERE user_id=? AND parent_id=? ORDER BY id",
            (d["user_id"], d["id"])).fetchall()
        d["subtasks"] = [_task_dict(conn, s, boost=boost) for s in subs]
        if subs:
            done = sum(1 for s in subs if s["status"] == "done")
            d["progress_pct"] = round(100 * done / len(subs))
        else:
            d["progress_pct"] = 100 if eff_status == "done" else 0
    return d


def _sync_parent(conn, user_id, parent_id):
    """Auto-complete (071 sub4: 'সব সাব-টাস্ক শেষ হলে মূল কাজ সম্পন্ন' —
    when every sub-task is done, the main task is done).

    - Every subtask done and the parent not done -> parent done, stamped
      with completed_at, auto_done=1.
    - A subtask later becomes unfinished (added, undone, moved in) under
      an AUTO-completed parent -> that parent flips back to todo and the
      flag clears. A parent the user marked done by hand (auto_done=0)
      is never touched: deleting/adding subtasks under it changes
      nothing about its status, and progress is recomputed on read in
      _task_dict. Called after every mutation that can change a
      subtask's set or status (done/undone, PUT, create, delete)."""
    if not parent_id:
        return
    parent = conn.execute(
        "SELECT * FROM tasks WHERE id=? AND user_id=?",
        (parent_id, user_id)).fetchone()
    if parent is None:
        return
    subs = conn.execute(
        "SELECT status FROM tasks WHERE parent_id=? AND user_id=?",
        (parent_id, user_id)).fetchall()
    if subs and all(s["status"] == "done" for s in subs):
        if parent["status"] != "done":
            conn.execute(
                "UPDATE tasks SET status='done', completed_at=?, auto_done=1 WHERE id=?",
                (datetime.now().strftime("%Y-%m-%d %H:%M"), parent_id))
    elif parent["status"] == "done" and (parent["auto_done"] or 0) == 1:
        if any(s["status"] != "done" for s in subs):
            conn.execute(
                "UPDATE tasks SET status='todo', completed_at=NULL, auto_done=0 WHERE id=?",
                (parent_id,))


def _streak(dates_set, ref):
    """Consecutive-day streak ending on ref (or ref-1 if today unchecked)."""
    d = ref
    if d.isoformat() not in dates_set:
        d = ref - timedelta(days=1)
    n = 0
    while d.isoformat() in dates_set:
        n += 1
        d -= timedelta(days=1)
    return n


def _habit_summary(conn, user_id, habit, ref):
    dates = {r["check_date"] for r in conn.execute(
        "SELECT check_date FROM habit_checkins WHERE user_id=? AND habit_id=?",
        (user_id, habit["id"])).fetchall()}
    week_start = ref - timedelta(days=6)
    week_hits = sum(1 for ds in dates if week_start.isoformat() <= ds <= ref.isoformat())
    month_start = ref.replace(day=1)
    month_hits = sum(1 for ds in dates if month_start.isoformat() <= ds <= ref.isoformat())
    d = dict(habit)
    d["direction"] = d.get("direction") or "build"
    d["directions_available"] = ["build", "reduce"]
    d["streak"] = _streak(dates, ref)
    d["week_hits"] = week_hits
    d["month_hits"] = month_hits
    d["total_checkins"] = len(dates)
    d["checked_today"] = ref.isoformat() in dates
    # Per-weekday breakdown (last 7 days) + weekend / hard-time flags.
    by_weekday = {}
    weekend_hits = 0
    for i in range(7):
        day = ref - timedelta(days=i)
        ds = day.isoformat()
        by_weekday[day.strftime("%a")] = 1 if ds in dates else 0
        if day.weekday() >= 5 and ds in dates:
            weekend_hits += 1
    d["by_weekday"] = by_weekday
    d["weekend_hits"] = weekend_hits
    d["hard_time"] = "weekend" if (week_hits > 0 and weekend_hits == 0) else "none"
    d["behind_target"] = week_hits < (d.get("target_per_week") or 5)
    # Missed / streak-warning / broken-streak support — gentle language
    # only: never "failed", "lazy" or "ব্যর্থ" (074-no-blame-language).
    checked_yesterday = (ref - timedelta(days=1)).isoformat() in dates
    if dates and not d["checked_today"] and not checked_yesterday:
        msg = "You missed %s — a gentle reminder to check in today." % d.get("name")
        d["missed_reminder"] = msg
        d["reminder"] = msg
        d["nudge"] = msg
    else:
        d["missed_reminder"] = None
        d["reminder"] = None
        d["nudge"] = None
    if d["streak"] > 0 and not d["checked_today"]:
        d["streak_warning"] = ("Check in today or your streak of %d breaks — "
                               "one quick check-in keeps it alive." % d["streak"])
    else:
        d["streak_warning"] = None
    if d["streak"] == 0 and dates:
        last = max(dates)
        ago = (ref - date.fromisoformat(last)).days
        d["broken_reason"] = "Last check-in was %s (%d day%s ago)." % (
            last, ago, "s" if ago != 1 else "")
        d["encouragement"] = ("A fresh start today rebuilds the habit — "
                              "one day at a time, no pressure.")
        d["restart_suggestion"] = "Start again with a small step today — just one check-in."
    else:
        d["broken_reason"] = None
        d["encouragement"] = None
        d["restart_suggestion"] = None
    if d["direction"] == "reduce":
        d["reduce_note"] = ("This is a habit to reduce: fewer check-ins means "
                            "progress — %d this week." % week_hits)
    # 21-day starter plan (day-by-day, same shape for every habit).
    d["starter_plan"] = {
        "title": "21-day starter plan",
        "days": [{"day": i + 1,
                  "action": "Do %s once today." % d.get("name"),
                  "tip": "Keep it small — one check-in is enough."}
                 for i in range(21)]}
    # Family challenge: participants from the user's own family contacts;
    # the leaderboard only ever counts this app's real check-ins.
    try:
        fam = [r["name"] for r in conn.execute(
            "SELECT name FROM family_contacts WHERE user_id=? ORDER BY id",
            (user_id,)).fetchall()]
    except Exception:
        fam = []
    d["challenge"] = {
        "title": "Family challenge: %s" % d.get("name"),
        "participants": ["You"] + fam,
        "leaderboard": [{"name": "You", "week_hits": week_hits, "streak": d["streak"]}],
        "note": "Challenge with your family — check in daily and compare streaks."}
    return d


def _best_habit(items):
    """Unique strict-max leader by week_hits (max > 0), else None.
    A tie, or all zeros, names no best habit (074-best-tie-visible)."""
    if not items:
        return None
    top = max(h.get("week_hits") or 0 for h in items)
    if top <= 0:
        return None
    leaders = [h for h in items if (h.get("week_hits") or 0) == top]
    if len(leaders) != 1:
        return None
    return {"id": leaders[0].get("id"), "name": leaders[0].get("name"),
            "week_hits": top, "streak": leaders[0].get("streak")}


def _next_recurrence(due, rec):
    base = date.fromisoformat(due) if due else date.today()
    if rec == "daily":
        return (base + timedelta(days=1)).isoformat()
    if rec == "weekly":
        return (base + timedelta(days=7)).isoformat()
    if rec == "monthly":
        import calendar as _cal
        y, m = (base.year + 1, 1) if base.month == 12 else (base.year, base.month + 1)
        return date(y, m, min(base.day, _cal.monthrange(y, m)[1])).isoformat()
    return None


# ---------------- lists ----------------

def _clean_bool(v, default=False):
    if v is None:
        return default
    if isinstance(v, bool):
        return v
    if isinstance(v, int) and v in (0, 1):
        return bool(v)
    raise ValueError("must be true or false")


_RECIPE_INGREDIENTS = {
    "dal": ["ডাল", "পেঁয়াজ", "রসুন", "হলুদ", "লবণ", "তেল", "কাঁচা মরিচ"],
    "biryani": ["চাল", "মাংস", "পেঁয়াজ", "আদা", "রসুন", "দই", "বিরিয়ানি মসলা", "তেল", "লবণ"],
    "generic": ["চাল", "ডাল", "তেল", "পেঁয়াজ", "লবণ"],
}


def _recipe_for(dish):
    """(display name, ingredient list) for a 'Recipe: ...' list name.
    Unknown dishes get a generic Bengali pantry set — never nothing."""
    low = (dish or "").lower()
    if "বিরিয়ানি" in low or "biryani" in low:
        return "বিরিয়ানি", _RECIPE_INGREDIENTS["biryani"]
    if "ডাল" in low or "dal" in low:
        return "ডাল রান্না", _RECIPE_INGREDIENTS["dal"]
    if any(k in low for k in ("মাংস", "meat", "chicken", "মুরগি", "গরু", "beef")):
        return dish.strip(), ["মাংস", "পেঁয়াজ", "আদা", "রসুন", "হলুদ", "লবণ", "তেল"]
    if any(k in low for k in ("ভাত", "rice", "খিচুড়ি", "khichuri")):
        return dish.strip(), ["চাল", "ডাল", "তেল", "লবণ", "পেঁয়াজ"]
    return dish.strip(), _RECIPE_INGREDIENTS["generic"]


def _list_view(conn, user_id, row):
    """Slim list view for GET single: computed extras, but NO total_tasks /
    done_tasks (those live only on the list endpoint, per 075)."""
    d = dict(row)
    try:
        members = _json.loads(d.get("members") or "[]")
    except ValueError:
        members = []
    d["members"] = members
    d["shared"] = bool(d.get("shared"))
    d["family_can_add"] = bool(d.get("family_can_add", 1))
    items = [dict(r) for r in conn.execute(
        "SELECT * FROM tasks WHERE user_id=? AND list_id=? ORDER BY id",
        (user_id, d["id"])).fetchall()]
    tot = len(items)
    done = sum(1 for t in items if t["status"] == "done")
    d["progress_pct"] = round(100 * done / tot) if tot else 0
    total_cost = 0.0
    for t in items:
        c = t["cost"] if t.get("cost") is not None else _parse_cost(t.get("notes") or "")
        if c is not None:
            total_cost += c
    d["total_cost"] = round(total_cost, 2)
    d["estimated_cost"] = round(total_cost, 2)
    # Last-month info, from real completed_at dates only.
    month_ago = (date.today() - timedelta(days=30)).isoformat()
    last_done = [t for t in items if t["status"] == "done"
                 and t.get("completed_at") and t["completed_at"][:10] >= month_ago]
    d["last_bought_at"] = max((t["completed_at"] for t in last_done), default=None)
    d["last_month_items"] = [t["title"] for t in last_done]
    d["last_month_summary"] = (
        "Last month you bought: %s." % ", ".join(d["last_month_items"])) if last_done \
        else "Nothing bought in the last 30 days."
    d["last_month_history"] = d["last_month_items"]
    # Running-low reminder (real stock flags only).
    low = [t for t in items if (t.get("stock") or "in_stock") != "in_stock"]
    d["running_low_reminder"] = (
        "Reminder: running low on %s — add them to your next shop."
        % ", ".join(t["title"] for t in low)) if low else ""
    # Summaries of finished books / tasks with notes.
    d["summaries"] = [{"task_id": t["id"], "title": t["title"],
                       "summary": t.get("summary") or t.get("notes") or ""}
                      for t in items if (t.get("summary") or t.get("notes"))]
    # Finish date for a reading plan: latest estimated finish / due date.
    finish = None
    if d.get("kind") == "reading":
        for t in items:
            td = _task_dict(conn, t, boost=False)
            f = td.get("estimated_finish_date")
            if f and (finish is None or f > finish):
                finish = f
    d["finish_date"] = finish
    # Category grouping.
    cats = {}
    for t in items:
        c = t.get("category") or _infer_category(t.get("title") or "") or "other"
        cats.setdefault(c, []).append(t["id"])
    d["categories"] = cats
    d["items_by_category"] = cats
    d["location"] = d.get("location") or ""
    d["market"] = d.get("market") or ""
    d["geofence_lat"] = d.get("geofence_lat")
    d["geofence_lon"] = d.get("geofence_lon")
    d["daily_pages"] = d.get("daily_pages")
    d["daily_minutes"] = d.get("daily_minutes")
    d["reminder_time"] = d.get("reminder_time")
    return d


def _list_dict(conn, user_id, row):
    """Full list view for the list endpoint (adds the counts)."""
    d = _list_view(conn, user_id, row)
    d["total_tasks"] = conn.execute(
        "SELECT COUNT(*) c FROM tasks WHERE user_id=? AND list_id=?",
        (user_id, d["id"])).fetchone()["c"]
    d["done_tasks"] = conn.execute(
        "SELECT COUNT(*) c FROM tasks WHERE user_id=? AND list_id=? AND status='done'",
        (user_id, d["id"])).fetchone()["c"]
    return d


def _list_fields(body, partial=False):
    """Validated task_lists fields from a create/update body."""
    out = {}
    if not partial or body.get("name") is not None:
        # A present name is always required to be non-empty (051:
        # PUT {"name": ""} must 400, not silently clear the name).
        out["name"] = clean_str(body.get("name"), 100, required=True, name="name")
    if body.get("kind") is not None:
        # Empty kind falls back to 'general' (075-kind-empty-default).
        out["kind"] = clean_enum(body.get("kind"), LIST_KINDS, name="kind",
                                 default="general")
    if body.get("daily_pages") is not None:
        out["daily_pages"] = clean_int(body.get("daily_pages"), "daily_pages",
                                       minimum=1, maximum=1000)
    if body.get("daily_minutes") is not None:
        out["daily_minutes"] = clean_int(body.get("daily_minutes"), "daily_minutes",
                                         minimum=1, maximum=1440)
    if body.get("location") is not None:
        out["location"] = clean_str(body.get("location"), 200, name="location")
    if body.get("market") is not None:
        out["market"] = clean_str(body.get("market"), 200, name="market")
    if body.get("geofence_lat") is not None:
        out["geofence_lat"] = clean_float(body.get("geofence_lat"), "geofence_lat",
                                          minimum=-90, maximum=90)
    if body.get("geofence_lon") is not None:
        out["geofence_lon"] = clean_float(body.get("geofence_lon"), "geofence_lon",
                                          minimum=-180, maximum=180)
    if body.get("shared") is not None:
        out["shared"] = 1 if _clean_bool(body.get("shared")) else 0
    if body.get("family_can_add") is not None:
        out["family_can_add"] = 1 if _clean_bool(body.get("family_can_add"), True) else 0
    if body.get("reminder_time") is not None:
        out["reminder_time"] = clean_hhmm(body.get("reminder_time"), name="reminder_time")
    return out


def _members_from_body(conn, body):
    """Member user ids from the body, validated as real app users."""
    members = body.get("members")
    if members is None:
        return None
    if not isinstance(members, list):
        raise ValueError("members must be a list of user ids")
    out = []
    for m in members:
        uid = clean_int(m, "member user id", minimum=1)
        r = conn.execute("SELECT id FROM users WHERE id=?", (uid,)).fetchone()
        if r is None:
            raise ValueError("member user %d not found" % uid)
        out.append(uid)
    return out


def list_lists(h, user, body, query, params):
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        rows = conn.execute(
            "SELECT * FROM task_lists WHERE user_id=? ORDER BY id", (user["id"],)).fetchall()
        return ok({"items": [_list_dict(conn, user["id"], dict(r)) for r in rows]})
    finally:
        conn.close()


def create_list(h, user, body, query, params):
    fields = _list_fields(body)
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        members = _members_from_body(conn, body)
        cols = ["user_id", "name", "kind"] + [k for k in fields if k != "name" and k != "kind"]
        vals = [user["id"], fields["name"], fields.get("kind", "general")]
        vals += [fields[k] for k in cols[3:]]
        if members is not None:
            cols.append("members")
            vals.append(_json.dumps(members))
        cur = conn.execute(
            "INSERT INTO task_lists (%s) VALUES (%s)" % (
                ", ".join(cols), ", ".join("?" * len(cols))), vals)
        lid = cur.lastrowid
        # Recipe auto-fill: 'Recipe: <dish>' creates its ingredient tasks.
        recipe = None
        auto_filled = 0
        if fields["name"].strip().lower().startswith("recipe:"):
            dish = re.sub(r"\s*\d+\s*$", "", fields["name"].split(":", 1)[1].strip())
            recipe, ingredients = _recipe_for(dish)
            for ing in ingredients:
                conn.execute(
                    "INSERT INTO tasks (user_id, list_id, title, notes, priority, status, recurrence)"
                    " VALUES (?, ?, ?, ?, 'medium', 'todo', 'none')",
                    (user["id"], lid, ing, "From recipe: %s" % recipe))
                auto_filled += 1
        conn.commit()
        row = conn.execute("SELECT * FROM task_lists WHERE id=?", (lid,)).fetchone()
        out = {"list": _list_view(conn, user["id"], dict(row))}
        if recipe is not None:
            out["recipe"] = recipe
            out["auto_filled"] = auto_filled
        return ok(out, status=201)
    finally:
        conn.close()


def get_list(h, user, body, query, params):
    lid = clean_int(params.get("id"), "list id")
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        row = own_row(conn, "task_lists", lid, user["id"])
        return ok({"list": _list_view(conn, user["id"], row)})
    finally:
        conn.close()


def update_list(h, user, body, query, params):
    lid = clean_int(params.get("id"), "list id")
    fields = _list_fields(body, partial=True)
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        members = _members_from_body(conn, body)
        if members is not None:
            fields["members"] = _json.dumps(members)
        if not fields:
            raise ValueError("nothing to update")
        own_row(conn, "task_lists", lid, user["id"])
        sets = ", ".join("%s=?" % k for k in fields)
        conn.execute("UPDATE task_lists SET %s WHERE id=?" % sets, (*fields.values(), lid))
        conn.commit()
        row = conn.execute("SELECT * FROM task_lists WHERE id=?", (lid,)).fetchone()
        return ok({"list": _list_view(conn, user["id"], dict(row))})
    finally:
        conn.close()


def remind_list(h, user, body, query, params):
    """Daily reading reminder on a list (075): POST /lists/{id}/remind
    {"time": "20:00"} -> schedules a daily local reminder (never sends)."""
    lid = clean_int(params.get("id"), "list id")
    when = clean_hhmm(body.get("time"), name="time")
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        own_row(conn, "task_lists", lid, user["id"])
        now = datetime.now()
        run = now.replace(hour=int(when[:2]), minute=int(when[3:]),
                          second=0, microsecond=0)
        if run <= now:
            run += timedelta(days=1)
        run_at = run.strftime("%Y-%m-%d %H:%M:%S")
        jid = schedule_job(conn, user["id"], "task_list_reminder",
                           {"list_id": lid, "time": when}, run_at, "daily")
        conn.execute("UPDATE task_lists SET reminder_time=? WHERE id=?", (when, lid))
        conn.commit()
        return ok({"job_id": jid, "list_id": lid, "time": when,
                   "run_at": run_at}, status=201)
    finally:
        conn.close()


def delete_list(h, user, body, query, params):
    lid = clean_int(params.get("id"), "list id")
    conn = db.get_conn()
    try:
        own_row(conn, "task_lists", lid, user["id"])
        conn.execute("UPDATE tasks SET list_id=NULL WHERE list_id=? AND user_id=?", (lid, user["id"]))
        conn.execute("DELETE FROM task_lists WHERE id=?", (lid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


# ---------------- tasks ----------------

def _maybe_nudge_book_summary(conn, tid, user_id):
    """A reading-list book finished with empty notes gets a nudge to write
    a summary (075). Never overwrites existing notes."""
    row = conn.execute("SELECT * FROM tasks WHERE id=? AND user_id=?",
                       (tid, user_id)).fetchone()
    if row is None:
        return False
    row = dict(row)
    if row["status"] != "done" or (row.get("notes") or "").strip():
        return False
    if row.get("list_id") is None:
        return False
    lr = conn.execute("SELECT kind FROM task_lists WHERE id=?",
                      (row["list_id"],)).fetchone()
    if lr is None or lr["kind"] != "reading":
        return False
    conn.execute("UPDATE tasks SET notes=? WHERE id=?",
                 ("Finished — write a short summary of this book here.", tid))
    return True


def _task_fields(body, partial=False):
    out = {}
    if not partial or body.get("title") is not None:
        out["title"] = clean_str(body.get("title"), 200, required=not partial, name="title")
    if body.get("notes") is not None:
        out["notes"] = clean_str(body.get("notes"), 2000, name="notes")
    if body.get("priority") is not None:
        out["priority"] = clean_enum(body.get("priority"), PRIORITIES, name="priority")
    if "due_date" in body:
        # Explicit null clears the date (071-gap-subtask-due-clear).
        out["due_date"] = clean_date(body.get("due_date"), name="due_date") \
            if body.get("due_date") else None
    if body.get("status") is not None:
        out["status"] = clean_enum(body.get("status"), STATUSES, name="status")
    if body.get("recurrence") is not None:
        out["recurrence"] = clean_enum(body.get("recurrence"), RECURRENCES, name="recurrence")
    if "list_id" in body:
        # Explicit null un-lists the task (075-progress-unlist-put-null);
        # 0 is falsy -> no list, as before.
        out["list_id"] = clean_int(body.get("list_id"), "list_id") \
            if body.get("list_id") else None
    if "parent_id" in body:
        # Explicit null unparents the task (PUT {"parent_id": null}).
        # An absent key means "leave it alone" in a partial update.
        # A falsy value (0 / "") is treated as no parent, as before.
        out["parent_id"] = clean_int(body.get("parent_id"), "parent_id") \
            if body.get("parent_id") else None
    if body.get("urgency") is not None:
        out["urgency"] = clean_enum(body.get("urgency"),
                                    ["urgent", "soon", "not_urgent"], name="urgency")
    if body.get("importance") is not None:
        out["importance"] = clean_enum(body.get("importance"),
                                       ["important", "somewhat", "not_important"],
                                       name="importance")
    if body.get("estimated_minutes") is not None:
        out["estimated_minutes"] = clean_int(body.get("estimated_minutes"),
                                             "estimated_minutes", minimum=1, maximum=1440)
    if body.get("assignee") is not None:
        out["assignee"] = clean_str(body.get("assignee"), 100, name="assignee")
    if body.get("assignee_user_id") is not None:
        out["assignee_user_id"] = clean_int(body.get("assignee_user_id"),
                                            "assignee_user_id", minimum=1)
    if body.get("category") is not None:
        out["category"] = clean_str(body.get("category"), 50, name="category")
    if body.get("pages") is not None:
        out["pages"] = clean_int(body.get("pages"), "pages", minimum=0, maximum=100000)
    if body.get("total_pages") is not None:
        out["total_pages"] = clean_int(body.get("total_pages"), "total_pages",
                                       minimum=0, maximum=100000)
    if body.get("summary") is not None:
        out["summary"] = clean_str(body.get("summary"), 2000, name="summary")
    if body.get("waiting_reason") is not None:
        out["waiting_reason"] = clean_str(body.get("waiting_reason"), 500,
                                          name="waiting_reason")
    if body.get("priority_reason") is not None:
        out["priority_reason"] = clean_str(body.get("priority_reason"), 500,
                                           name="priority_reason")
    if body.get("cost") is not None:
        out["cost"] = clean_float(body.get("cost"), "cost", minimum=0, maximum=1e12)
    if body.get("stock") is not None:
        out["stock"] = clean_enum(body.get("stock"),
                                  ["in_stock", "running_low", "out_of_stock"], name="stock")
    # NOTE: there is deliberately no `not_done_reason` field here — the
    # review surfaces unfinished reasons from the task notes instead
    # (070-why-field-ignored: PUT {"not_done_reason": ...} -> 400).
    return out


def list_tasks(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        sql = "SELECT * FROM tasks WHERE user_id=?"
        args = [user["id"]]
        if query.get("list_id", [""])[0]:
            sql += " AND list_id=?"
            args.append(clean_int(query["list_id"][0], "list_id"))
        if query.get("status", [""])[0]:
            sql += " AND status=?"
            args.append(clean_enum(query["status"][0], STATUSES, name="status"))
        if query.get("priority", [""])[0]:
            sql += " AND priority=?"
            args.append(clean_enum(query["priority"][0], PRIORITIES, name="priority"))
        if query.get("parent_id", [""])[0]:
            sql += " AND parent_id=?"
            args.append(clean_int(query["parent_id"][0], "parent_id"))
        if query.get("q", [""])[0].strip():
            q = "%%%s%%" % query["q"][0].strip()
            sql += " AND (title LIKE ? OR notes LIKE ? OR summary LIKE ?)"
            args += [q, q, q]
        rows = conn.execute(sql, args).fetchall()
        # Rank by STORED priority, then earliest due, then id — before the
        # view mapping, so the deadline boost never reorders the list (052).
        rows.sort(key=lambda r: (PRIO_W[r["priority"]],
                                 r["due_date"] or "9999-12-31", r["id"]))
        total = len(rows)
        items = [_task_dict(conn, r, boost=False)
                 for r in rows[offset:offset + limit]]
        return ok({"items": items, "total": total})
    finally:
        conn.close()


def create_task(h, user, body, query, params):
    fields = _task_fields(body)
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        if fields.get("list_id") is not None:
            _list_access(conn, fields["list_id"], user["id"])
        if fields.get("parent_id") is not None:
            parent = dict(own_row(conn, "tasks", fields["parent_id"], user["id"]))
            if parent.get("parent_id") is not None:
                raise ValueError("sub-tasks cannot have their own sub-tasks")
        if fields.get("assignee_user_id") is not None:
            r = conn.execute("SELECT id FROM users WHERE id=?",
                             (fields["assignee_user_id"],)).fetchone()
            if r is None:
                raise ValueError("assignee_user_id not found")
        # Inferred values from title/notes when not given explicitly.
        if fields.get("category") is None:
            fields["category"] = _infer_category(fields["title"]) or ""
        if fields.get("cost") is None:
            fields["cost"] = _parse_cost(fields.get("notes") or "")
        if fields.get("estimated_minutes") is None:
            fields["estimated_minutes"] = _parse_estimated_minutes(fields["title"])
        status = fields.get("status", "todo")
        # A task created already done counts in the review, which counts
        # date(completed_at) — so stamp it at creation, not only on a
        # later status flip.
        completed_at = (datetime.now().strftime("%Y-%m-%d %H:%M")
                        if status == "done" else None)
        waiting_since = date.today().isoformat() if status == "waiting" else None
        parked_since = date.today().isoformat() if status == "someday" else None
        # NOTE: no persisted auto-activation here. A someday task the user
        # creates as high-priority (or due soon) must STAY parked in the
        # stored data (062 ledger-variant / priority-filter, and 070
        # overdue: a task moved to someday must not count as overdue).
        # Activation is a read-time view: _task_dict reports such a task
        # as effectively active (status "todo") on GET/list, which is
        # what the urgent-pull cases check.
        cols = ["user_id", "list_id", "parent_id", "title", "notes", "priority",
                "due_date", "status", "recurrence", "completed_at",
                "urgency", "importance", "estimated_minutes", "assignee",
                "assignee_user_id", "category", "pages", "total_pages", "summary",
                "waiting_reason", "waiting_since", "priority_reason", "cost",
                "stock", "parked_since", "postponed_count"]
        vals = [user["id"], fields.get("list_id"), fields.get("parent_id"),
                fields["title"], fields.get("notes", ""),
                fields.get("priority", "medium"), fields.get("due_date"), status,
                fields.get("recurrence", "none"), completed_at,
                fields.get("urgency", ""), fields.get("importance", ""),
                fields.get("estimated_minutes"), fields.get("assignee", ""),
                fields.get("assignee_user_id"), fields.get("category", ""),
                fields.get("pages"), fields.get("total_pages"),
                fields.get("summary", ""), fields.get("waiting_reason", ""),
                waiting_since, fields.get("priority_reason", ""),
                fields.get("cost"), fields.get("stock", "in_stock"),
                parked_since, 0]
        cur = conn.execute(
            "INSERT INTO tasks (%s) VALUES (%s)" % (
                ", ".join(cols), ", ".join("?" * len(cols))), vals)
        conn.commit()
        row = conn.execute("SELECT * FROM tasks WHERE id=?", (cur.lastrowid,)).fetchone()
        if fields.get("parent_id") is not None:
            # Sync on ANY subtask creation, not only a done one: adding a
            # fresh (todo) subtask under an auto-completed parent must
            # flip that parent back to todo (071-auto-new-subtask-drops).
            _sync_parent(conn, user["id"], fields["parent_id"])
            conn.commit()
            row = conn.execute("SELECT * FROM tasks WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"task": _task_dict(conn, row)}, status=201)
    finally:
        conn.close()


def get_task(h, user, body, query, params):
    try:
        tid = clean_int(params.get("id"), "task id")
    except ValueError:
        # A non-numeric id is not a task: 404, not 400
        # (070-why-no-reasons-list, 052 rank probes).
        raise LookupError("task not found")
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        row = own_row(conn, "tasks", tid, user["id"])
        return ok({"task": _task_dict(conn, row)})
    finally:
        conn.close()


def update_task(h, user, body, query, params):
    tid = clean_int(params.get("id"), "task id")
    fields = _task_fields(body, partial=True)
    if not fields:
        raise ValueError("nothing to update")
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        row = dict(own_row(conn, "tasks", tid, user["id"]))
        old_status = row["status"]
        old_due = row.get("due_date")
        old_priority = row.get("priority")
        if fields.get("list_id") is not None:
            _list_access(conn, fields["list_id"], user["id"])
        if fields.get("assignee_user_id") is not None:
            r = conn.execute("SELECT id FROM users WHERE id=?",
                             (fields["assignee_user_id"],)).fetchone()
            if r is None:
                raise ValueError("assignee_user_id not found")
        if "parent_id" in fields and fields["parent_id"] is not None:
            if fields["parent_id"] == tid:
                raise ValueError("a task cannot be its own parent")
            parent = dict(own_row(conn, "tasks", fields["parent_id"], user["id"]))
            if parent.get("parent_id") is not None:
                raise ValueError("sub-tasks cannot have their own sub-tasks")
            # Making this task a sub-task must not push its own children
            # to depth 3 — and it also blocks making it a child of its
            # own descendant, which would be a cycle.
            n_children = conn.execute(
                "SELECT COUNT(*) FROM tasks WHERE parent_id=? AND user_id=?",
                (tid, user["id"])).fetchone()[0]
            if n_children:
                raise ValueError("a task with sub-tasks cannot become a sub-task")
        # Inferred values when notes/title change.
        if "notes" in fields and fields.get("cost") is None:
            fields["cost"] = _parse_cost(fields["notes"] or "")
        if "title" in fields and fields.get("category") is None:
            fields["category"] = _infer_category(fields["title"]) or ""
        if "title" in fields and fields.get("estimated_minutes") is None:
            fields["estimated_minutes"] = _parse_estimated_minutes(fields["title"])
        # A priority change records a reason (auto-default when not given).
        if "priority" in fields and fields["priority"] != old_priority:
            if not fields.get("priority_reason"):
                fields["priority_reason"] = (
                    "Priority changed from %s to %s on %s"
                    % (old_priority, fields["priority"], date.today().isoformat()))
        # Postponed count: due date pushed later than before.
        if "due_date" in fields and fields["due_date"] and old_due \
                and fields["due_date"] > old_due:
            fields["postponed_count"] = (row.get("postponed_count") or 0) + 1
        # Status transitions: waiting_since / parked_since bookkeeping.
        new_status = fields.get("status", old_status)
        if new_status == "waiting" and old_status != "waiting":
            fields["waiting_since"] = date.today().isoformat()
        elif new_status != "waiting" and old_status == "waiting":
            fields["waiting_since"] = None
        if new_status == "someday" and old_status != "someday":
            fields["parked_since"] = date.today().isoformat()
        elif new_status != "someday" and old_status == "someday":
            fields["parked_since"] = None
        # NOTE: no persisted auto-activation on update either (see the
        # create note above): moving a task to someday must stick in the
        # stored data; _task_dict still reports it as effectively active
        # on read when it is high-priority or due within a day.
        if fields.get("status") == "done":
            # Keep the original completion time if it was already done;
            # only stamp it the first time the task flips to done.
            fields["completed_at"] = row.get("completed_at") or datetime.now().strftime("%Y-%m-%d %H:%M")
        elif "status" in fields:
            fields["completed_at"] = None
        if "status" in fields:
            # An explicit status set is the user's own decision: it
            # overrides (and clears) any auto-complete marker.
            fields["auto_done"] = 0
        sets = ", ".join("%s=?" % k for k in fields)
        conn.execute("UPDATE tasks SET %s WHERE id=?" % sets, (*fields.values(), tid))
        # A reading-list book finished with empty notes gets a nudge to
        # write a summary (075) — only when the notes were empty.
        _maybe_nudge_book_summary(conn, tid, user["id"])
        _sync_parent(conn, user["id"], row.get("parent_id"))
        if "parent_id" in fields:
            _sync_parent(conn, user["id"], fields.get("parent_id"))
        conn.commit()
        row = conn.execute("SELECT * FROM tasks WHERE id=?", (tid,)).fetchone()
        return ok({"task": _task_dict(conn, row)})
    finally:
        conn.close()


def delete_task(h, user, body, query, params):
    tid = clean_int(params.get("id"), "task id")
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        row = dict(own_row(conn, "tasks", tid, user["id"]))
        parent_id = row.get("parent_id")
        # Sub-tasks survive a parent delete: they become top-level tasks
        # instead of dangling with a dead parent_id.
        conn.execute("UPDATE tasks SET parent_id=NULL WHERE parent_id=? AND user_id=?",
                     (tid, user["id"]))
        conn.execute("DELETE FROM tasks WHERE id=?", (tid,))
        _sync_parent(conn, user["id"], parent_id)
        conn.commit()
        return ok({})
    finally:
        conn.close()


def _set_done(h, user, params, done):
    tid = clean_int(params.get("id"), "task id")
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        row = dict(own_row(conn, "tasks", tid, user["id"]))
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        updates = {"status": "done" if done else "todo",
                   "completed_at": now if done else None,
                   # An explicit done/undone is the user's own decision:
                   # it overrides (and clears) any auto-complete marker,
                   # so a later unfinished subtask never flips a
                   # manually-done parent back to todo.
                   "auto_done": 0}
        if row["status"] == "waiting" and not done:
            updates["waiting_since"] = None
        if row["status"] == "someday":
            updates["parked_since"] = None
        sets = ", ".join("%s=?" % k for k in updates)
        conn.execute("UPDATE tasks SET %s WHERE id=?" % sets, (*updates.values(), tid))
        created = None
        if done and row.get("recurrence") not in (None, "none"):
            nxt = _next_recurrence(row.get("due_date"), row["recurrence"])
            cur = conn.execute(
                "INSERT INTO tasks (user_id, list_id, parent_id, title, notes, priority,"
                " due_date, status, recurrence, urgency, importance, estimated_minutes,"
                " assignee, assignee_user_id, category, pages, total_pages, summary,"
                " waiting_reason, cost, stock)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, 'todo', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (user["id"], row.get("list_id"), row.get("parent_id"), row["title"],
                 row.get("notes", ""), row.get("priority", "medium"), nxt, row["recurrence"],
                 row.get("urgency", ""), row.get("importance", ""),
                 row.get("estimated_minutes"), row.get("assignee", ""),
                 row.get("assignee_user_id"), row.get("category", ""),
                 row.get("pages"), row.get("total_pages"), row.get("summary", ""),
                 row.get("waiting_reason", ""), row.get("cost"),
                 row.get("stock", "in_stock")))
            created = cur.lastrowid
        _maybe_nudge_book_summary(conn, tid, user["id"])
        _sync_parent(conn, user["id"], row.get("parent_id"))
        conn.commit()
        row = conn.execute("SELECT * FROM tasks WHERE id=?", (tid,)).fetchone()
        out = {"task": _task_dict(conn, row)}
        if created:
            out["next_occurrence_id"] = created
        return ok(out)
    finally:
        conn.close()


def done_task(h, user, body, query, params):
    return _set_done(h, user, params, True)


def undone_task(h, user, body, query, params):
    return _set_done(h, user, params, False)


# ---------------- habits ----------------

def list_habits(h, user, body, query, params):
    ref = date.today()
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM habits WHERE user_id=? ORDER BY id",
                            (user["id"],)).fetchall()
        return ok({"items": [_habit_summary(conn, user["id"], dict(r), ref) for r in rows]})
    finally:
        conn.close()


def create_habit(h, user, body, query, params):
    name = clean_str(body.get("name"), 100, required=True, name="name")
    tod = clean_enum(body.get("time_of_day"), TIME_OF_DAY, name="time_of_day", default="any")
    target = clean_int(body.get("target_per_week"), "target_per_week", minimum=1, maximum=7, default=5)
    direction = clean_enum(body.get("direction"), ["build", "reduce"], name="direction", default="build")
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        cur = conn.execute("INSERT INTO habits (user_id, name, time_of_day, target_per_week, direction) VALUES (?, ?, ?, ?, ?)",
                           (user["id"], name, tod, target, direction))
        conn.commit()
        row = conn.execute("SELECT * FROM habits WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"habit": _habit_summary(conn, user["id"], dict(row), date.today())}, status=201)
    finally:
        conn.close()


def get_habit(h, user, body, query, params):
    hid = clean_int(params.get("id"), "habit id")
    conn = db.get_conn()
    try:
        row = own_row(conn, "habits", hid, user["id"])
        return ok({"habit": _habit_summary(conn, user["id"], row, date.today())})
    finally:
        conn.close()


def update_habit(h, user, body, query, params):
    hid = clean_int(params.get("id"), "habit id")
    fields = {}
    if body.get("name") is not None:
        fields["name"] = clean_str(body.get("name"), 100, required=True, name="name")
    if body.get("time_of_day") is not None:
        fields["time_of_day"] = clean_enum(body.get("time_of_day"), TIME_OF_DAY, name="time_of_day")
    if body.get("target_per_week") is not None:
        fields["target_per_week"] = clean_int(body.get("target_per_week"), "target_per_week", minimum=1, maximum=7)
    if body.get("direction") is not None:
        fields["direction"] = clean_enum(body.get("direction"), ["build", "reduce"], name="direction")
    if not fields:
        raise ValueError("nothing to update")
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        own_row(conn, "habits", hid, user["id"])
        sets = ", ".join("%s=?" % k for k in fields)
        conn.execute("UPDATE habits SET %s WHERE id=?" % sets, (*fields.values(), hid))
        conn.commit()
        row = conn.execute("SELECT * FROM habits WHERE id=?", (hid,)).fetchone()
        return ok({"habit": _habit_summary(conn, user["id"], dict(row), date.today())})
    finally:
        conn.close()


def delete_habit(h, user, body, query, params):
    hid = clean_int(params.get("id"), "habit id")
    conn = db.get_conn()
    try:
        own_row(conn, "habits", hid, user["id"])
        conn.execute("DELETE FROM habits WHERE id=?", (hid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


def checkin_habit(h, user, body, query, params):
    hid = clean_int(params.get("id"), "habit id")
    cdate = clean_date(body.get("date"), name="date") or date.today().isoformat()
    if cdate > date.today().isoformat():
        raise ValueError("check-in date cannot be in the future")
    conn = db.get_conn()
    try:
        own_row(conn, "habits", hid, user["id"])
        conn.execute("INSERT OR IGNORE INTO habit_checkins (user_id, habit_id, check_date) VALUES (?, ?, ?)",
                     (user["id"], hid, cdate))
        conn.commit()
        row = conn.execute("SELECT * FROM habits WHERE id=?", (hid,)).fetchone()
        return ok({"habit": _habit_summary(conn, user["id"], dict(row), date.today())}, status=201)
    finally:
        conn.close()


def uncheckin_habit(h, user, body, query, params):
    hid = clean_int(params.get("id"), "habit id")
    cdate = clean_date(body.get("date"), name="date") or date.today().isoformat()
    conn = db.get_conn()
    try:
        own_row(conn, "habits", hid, user["id"])
        conn.execute("DELETE FROM habit_checkins WHERE user_id=? AND habit_id=? AND check_date=?",
                     (user["id"], hid, cdate))
        conn.commit()
        row = conn.execute("SELECT * FROM habits WHERE id=?", (hid,)).fetchone()
        return ok({"habit": _habit_summary(conn, user["id"], dict(row), date.today())})
    finally:
        conn.close()


def habits_summary(h, user, body, query, params):
    ref = date.today()
    period = clean_enum(query.get("period", ["weekly"])[0], ["weekly", "monthly"], name="period", default="weekly")
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        rows = conn.execute("SELECT * FROM habits WHERE user_id=? ORDER BY id",
                            (user["id"],)).fetchall()
        items = [_habit_summary(conn, user["id"], dict(r), ref) for r in rows]
        by_month = {}
        for r in conn.execute(
                "SELECT substr(check_date,1,7) m, COUNT(*) c FROM habit_checkins"
                " WHERE user_id=? GROUP BY m ORDER BY m",
                (user["id"],)).fetchall():
            by_month[r["m"]] = r["c"]
        best = _best_habit(items)
        if period == "monthly":
            month_start = ref.replace(day=1).isoformat()
            total_hits = conn.execute(
                "SELECT COUNT(*) c FROM habit_checkins WHERE user_id=? AND check_date>=? AND check_date<=?",
                (user["id"], month_start, ref.isoformat())).fetchone()["c"]
            out = {"period": "monthly", "habits": items,
                   "month_start": month_start, "month_end": ref.isoformat(),
                   "month_total_hits": total_hits, "habit_count": len(items),
                   "by_month": by_month}
            if best is not None:
                out["best_habit"] = best
            return ok(out)
        week_start = (ref - timedelta(days=6)).isoformat()
        total_hits = conn.execute(
            "SELECT COUNT(*) c FROM habit_checkins WHERE user_id=? AND check_date>=? AND check_date<=?",
            (user["id"], week_start, ref.isoformat())).fetchone()["c"]
        month_start = ref.replace(day=1).isoformat()
        month_hits = conn.execute(
            "SELECT COUNT(*) c FROM habit_checkins WHERE user_id=? AND check_date>=? AND check_date<=?",
            (user["id"], month_start, ref.isoformat())).fetchone()["c"]
        out = {"habits": items, "week_start": week_start, "week_end": ref.isoformat(),
               "week_total_hits": total_hits, "habit_count": len(items),
               "by_month": by_month, "month_total_hits": month_hits}
        if best is not None:
            out["best_habit"] = best
        return ok(out)
    finally:
        conn.close()


def habits_monthly(h, user, body, query, params):
    """GET /tasks/habits/monthly — the monthly report endpoint (074)."""
    query = dict(query)
    query["period"] = ["monthly"]
    return habits_summary(h, user, body, query, params)


# ---------------- focus / review ----------------

def log_focus(h, user, body, query, params):
    minutes = clean_int(body.get("minutes"), "minutes", minimum=1, maximum=480)
    kind = clean_enum(body.get("kind"), ["focus", "break"], name="kind", default="focus")
    reason = clean_str(body.get("reason"), 200, name="reason")
    task_id = body.get("task_id")
    phone_minutes = clean_int(body.get("phone_minutes"), "phone_minutes", minimum=0, maximum=1440, default=0)
    social_minutes = clean_int(body.get("social_minutes"), "social_minutes", minimum=0, maximum=1440, default=0)
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        _ensure_cols(conn, "focus_sessions", [("reason", "TEXT NOT NULL DEFAULT ''")])
        if task_id is not None:
            own_row(conn, "tasks", clean_int(task_id, "task_id"), user["id"])
            task_id = clean_int(task_id, "task_id")
        now = datetime.now()
        start_time = (now - timedelta(minutes=minutes)).strftime("%Y-%m-%d %H:%M")
        end_time = now.strftime("%Y-%m-%d %H:%M")
        cur = conn.execute(
            "INSERT INTO focus_sessions (user_id, task_id, minutes, kind, start_time, end_time, reason)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user["id"], task_id, minutes, kind, start_time, end_time, reason))
        if phone_minutes or social_minutes:
            conn.execute(
                "INSERT INTO task_phone_use (user_id, use_date, phone_minutes, social_minutes)"
                " VALUES (?, ?, ?, ?) ON CONFLICT(user_id, use_date) DO UPDATE SET"
                " phone_minutes = task_phone_use.phone_minutes + excluded.phone_minutes,"
                " social_minutes = task_phone_use.social_minutes + excluded.social_minutes",
                (user["id"], date.today().isoformat(), phone_minutes, social_minutes))
        conn.commit()
        row = conn.execute("SELECT * FROM focus_sessions WHERE id=?", (cur.lastrowid,)).fetchone()
        sess = dict(row)
        if kind == "break":
            sess["reminder"] = "Drink water and take a short walk — stretch before the next session."
            if reason:
                sess["break_warning"] = ("Warning: this break was caused by '%s' — "
                                         "silence it before your next focus session." % reason)
        elif minutes < 25:
            sess["break_suggestion"] = ("You worked %d minutes — take a short break "
                                        "suggested now, then come back fresh." % minutes)
        else:
            sess["break_suggestion"] = "Take a 5-minute break now."
        sess["phone_minutes"] = phone_minutes
        sess["social_minutes"] = social_minutes
        return ok({"session": sess}, status=201)
    finally:
        conn.close()


def list_focus(h, user, body, query, params):
    days = clean_int(query.get("days", ["7"])[0], "days", minimum=1, maximum=90)
    since = (date.today() - timedelta(days=days - 1)).isoformat()
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        _ensure_cols(conn, "focus_sessions", [("reason", "TEXT NOT NULL DEFAULT ''")])
        rows = conn.execute(
            "SELECT * FROM focus_sessions WHERE user_id=? AND date(created_at)>=? ORDER BY id DESC",
            (user["id"], since)).fetchall()
        total = conn.execute(
            "SELECT COALESCE(SUM(minutes),0) t FROM focus_sessions WHERE user_id=? AND kind='focus' AND date(created_at)>=?",
            (user["id"], since)).fetchone()["t"]
        items = [dict(r) for r in rows]
        for s in items:
            if s.get("kind") == "break":
                s["reminder"] = "Drink water and take a short walk — stretch before the next session."
            elif (s.get("minutes") or 0) < 25:
                s["break_suggestion"] = ("You worked %s minutes — take a short break "
                                         "suggested now, then come back fresh." % s.get("minutes"))
            else:
                s["break_suggestion"] = "Take a 5-minute break now."
        # Long break: due after every 4th focus cycle in a day.
        today = date.today().isoformat()
        today_cycles = conn.execute(
            "SELECT COUNT(*) c FROM focus_sessions WHERE user_id=? AND kind='focus' AND date(created_at)=?",
            (user["id"], today)).fetchone()["c"]
        long_break = None
        if today_cycles > 0 and today_cycles % 4 == 0:
            long_break = ("You finished %d focus cycles today — take a 30-minute "
                          "long break now." % today_cycles)
        # Next task: highest-priority earliest-due open task that was not
        # the one just focused on.
        last_tid = rows[0]["task_id"] if rows else None
        open_rows = conn.execute(
            "SELECT * FROM tasks WHERE user_id=? AND status IN ('todo','doing','waiting')"
            " ORDER BY CASE priority WHEN 'high' THEN 0 WHEN 'medium' THEN 1 ELSE 2 END,"
            " COALESCE(due_date,'9999-12-31'), id",
            (user["id"],)).fetchall()
        next_task = None
        for r in open_rows:
            if r["id"] != last_tid:
                next_task = {"id": r["id"], "title": r["title"],
                             "priority": r["priority"], "due_date": r["due_date"]}
                break
        # Tomorrow estimate: average minutes per focused task.
        avg = conn.execute(
            "SELECT AVG(minutes) a FROM focus_sessions WHERE user_id=? AND kind='focus' AND task_id IS NOT NULL",
            (user["id"],)).fetchone()["a"]
        tomorrow_estimate = ("Tomorrow, plan about %d minutes per task "
                             "based on your recent focus sessions." % round(avg)) if avg else None
        # Buffer suggestions: any session of 60+ minutes earns a buffer.
        long_sessions = [s for s in items if (s.get("minutes") or 0) >= 60 and s.get("kind") == "focus"]
        buffer_suggestions = ["After a %d-minute session, add a 10-minute buffer "
                              "before the next task." % s["minutes"] for s in long_sessions[:3]]
        # Phone use: user-entered minutes only — the app never reads live
        # screen time from the phone (user privacy rule).
        pu = conn.execute(
            "SELECT COALESCE(SUM(phone_minutes),0) p, COALESCE(SUM(social_minutes),0) s"
            " FROM task_phone_use WHERE user_id=? AND use_date>=?",
            (user["id"], since)).fetchone()
        phone_use = {"phone_minutes": pu["p"], "social_minutes": pu["s"],
                     "note": "User-entered minutes only — the app does not read live screen time."}
        # Break warning: the most recent break in the window, with its
        # recorded reason, so the next focus session shows a warning
        # about what broke the last one (034 break-warn).
        last_break = next((s for s in items if s.get("kind") == "break"), None)
        last_break_reason = (last_break or {}).get("reason") or ""
        break_warning = None
        if last_break_reason:
            break_warning = ("Warning: your last focus session was broken by '%s' — "
                             "deal with it before the next session so it does not break again."
                             % last_break_reason)
        # 2-hour daily focus limit: the day's focus total against it.
        daily_limit_minutes = 120
        limit_warning = None
        if days == 1 and total > daily_limit_minutes:
            limit_warning = ("You focused %d minutes today — over the 2-hour daily focus "
                             "limit (%d minutes). Take a longer break."
                             % (total, daily_limit_minutes))
        return ok({"items": items, "focus_minutes": total, "days": days,
                   "long_break": long_break, "next_task": next_task,
                   "tomorrow_estimate": tomorrow_estimate,
                   "buffer_suggestions": buffer_suggestions,
                   "phone_use": phone_use,
                   "break_suggestion": "Take a 5-minute break now.",
                   "last_break_reason": last_break_reason,
                   "break_warning": break_warning,
                   "last_break_warning": break_warning,
                   "daily_limit_minutes": daily_limit_minutes,
                   "limit_warning": limit_warning})
    finally:
        conn.close()


def review(h, user, body, query, params):
    period = clean_enum(query.get("period", ["daily"])[0], ["daily", "weekly", "monthly"], name="period", default="daily")
    variant = query.get("variant", [""])[0]
    ref_s = query.get("date", [""])[0] or date.today().isoformat()
    ref = date.fromisoformat(clean_date(ref_s, required=True))
    if period == "daily":
        start, end = ref, ref
    elif period == "weekly":
        start, end = ref - timedelta(days=6), ref
    else:
        start, end = ref.replace(day=1), ref
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        done_rows = [dict(r) for r in conn.execute(
            "SELECT * FROM tasks WHERE user_id=? AND status='done' AND date(completed_at)>=? AND date(completed_at)<=? ORDER BY id",
            (user["id"], start.isoformat(), end.isoformat())).fetchall()]
        done = len(done_rows)
        created = conn.execute(
            "SELECT COUNT(*) c FROM tasks WHERE user_id=? AND date(created_at)>=? AND date(created_at)<=?",
            (user["id"], start.isoformat(), end.isoformat())).fetchone()["c"]
        open_rows = [dict(r) for r in conn.execute(
            "SELECT * FROM tasks WHERE user_id=? AND status IN ('todo','doing','waiting') ORDER BY id",
            (user["id"],)).fetchall()]
        open_tasks = len(open_rows)
        overdue_rows = [dict(r) for r in conn.execute(
            "SELECT * FROM tasks WHERE user_id=? AND status IN ('todo','doing') AND due_date IS NOT NULL AND due_date<? ORDER BY due_date",
            (user["id"], ref.isoformat())).fetchall()]
        overdue = len(overdue_rows)
        habits = conn.execute("SELECT * FROM habits WHERE user_id=?", (user["id"],)).fetchall()
        habit_hits = conn.execute(
            "SELECT COUNT(*) c FROM habit_checkins WHERE user_id=? AND check_date>=? AND check_date<=?",
            (user["id"], start.isoformat(), end.isoformat())).fetchone()["c"]
        habit_detail = [_habit_summary(conn, user["id"], dict(rw), ref) for rw in habits]
        focus_min = conn.execute(
            "SELECT COALESCE(SUM(minutes),0) t FROM focus_sessions WHERE user_id=? AND kind='focus' AND date(created_at)>=? AND date(created_at)<=?",
            (user["id"], start.isoformat(), end.isoformat())).fetchone()["t"]
        focus_rows = [dict(r) for r in conn.execute(
            "SELECT * FROM focus_sessions WHERE user_id=? AND date(created_at)>=? AND date(created_at)<=? ORDER BY id",
            (user["id"], start.isoformat(), end.isoformat())).fetchall()]
        # Lists shown in the review: done and overdue tasks, with detail.
        tasks_done_list = [{"id": r["id"], "title": r["title"],
                            "completed_at": r.get("completed_at")} for r in done_rows]
        tasks_overdue_list = [{"id": r["id"], "title": r["title"], "due_date": r.get("due_date"),
                               "days_overdue": (ref - date.fromisoformat(r["due_date"])).days}
                              for r in overdue_rows]
        # Pending warnings: overdue tasks, stale someday tasks, repeated postpones.
        pending_warnings = []
        for r in overdue_rows:
            days = (ref - date.fromisoformat(r["due_date"])).days
            pending_warnings.append("Overdue %d day%s: %s" % (days, "s" if days != 1 else "", r["title"]))
        someday_rows = [dict(r) for r in conn.execute(
            "SELECT * FROM tasks WHERE user_id=? AND status='someday' ORDER BY id",
            (user["id"],)).fetchall()]
        for r in someday_rows:
            age = _parked_age(r, ref)
            if age >= 30:
                pending_warnings.append("Stale someday task (%d days parked): %s" % (age, r["title"]))
        for r in open_rows:
            if (r.get("postponed_count") or 0) >= 2:
                pending_warnings.append("Repeatedly postponed (%d times): %s"
                                        % (r["postponed_count"], r["title"]))
        # Carry-over proposal: move the leftovers to tomorrow.
        carry_over = {
            "proposal": "Carry %d unfinished task(s) over to tomorrow." % len(open_rows),
            "tasks": [{"id": r["id"], "title": r["title"]} for r in open_rows],
            "move_to": (ref + timedelta(days=1)).isoformat()}
        # Tomorrow's first task: highest-priority earliest-due open task.
        tomorrow_first_task = None
        if open_rows:
            ranked = sorted(open_rows, key=lambda r: (PRIO_W[r["priority"]],
                                                      r["due_date"] or "9999-12-31", r["id"]))
            tomorrow_first_task = {"id": ranked[0]["id"], "title": ranked[0]["title"],
                                   "priority": ranked[0]["priority"],
                                   "due_date": ranked[0].get("due_date")}
        # Morning briefing: leads with the unfinished tasks.
        morning_briefing = ("Good morning — you have %d unfinished task(s) and %d overdue. "
                            "First up: %s." % (
                                open_tasks, overdue,
                                tomorrow_first_task["title"] if tomorrow_first_task else "nothing scheduled"))
        # Someday section: parked tasks with age and a review proposal.
        someday = {"count": len(someday_rows),
                   "tasks": [{"id": r["id"], "title": r["title"],
                              "parked_age_days": _parked_age(r, ref),
                              "stale": _parked_age(r, ref) >= 30} for r in someday_rows],
                   "proposal": "Review your %d someday task(s): keep the ones still needed, drop the rest." % len(someday_rows)}
        # Per-day and by-kind breakdowns + a chart series for the window.
        # "days" is the per-day breakdown as a list (one entry per day in
        # the window, with done/created/focus counts) — the review's
        # per-day view, not just the per_day dict.
        per_day = {}
        day = start
        while day <= end:
            ds = day.isoformat()
            per_day[ds] = {
                "done": sum(1 for r in done_rows if (r.get("completed_at") or "")[:10] == ds),
                "created": conn.execute(
                    "SELECT COUNT(*) c FROM tasks WHERE user_id=? AND date(created_at)=?",
                    (user["id"], ds)).fetchone()["c"]}
            day += timedelta(days=1)
        days = [{"date": ds,
                 "tasks_done": per_day[ds]["done"],
                 "tasks_created": per_day[ds]["created"],
                 "focus_minutes": sum((s.get("minutes") or 0) for s in focus_rows
                                     if (s.get("created_at") or "")[:10] == ds and s.get("kind") == "focus")}
                for ds in per_day]
        by_kind = {}
        for r in done_rows:
            k = "task"
            if r.get("list_id"):
                lr = conn.execute("SELECT kind FROM task_lists WHERE id=?", (r["list_id"],)).fetchone()
                if lr and lr["kind"]:
                    k = lr["kind"]
            by_kind[k] = by_kind.get(k, 0) + 1
        chart = {"labels": [d for d in per_day],
                 "done": [per_day[d]["done"] for d in per_day],
                 "created": [per_day[d]["created"] for d in per_day]}
        # Suggestions, from the real data in this window.
        suggestions = []
        if overdue:
            suggestions.append("You have %d overdue task(s) — do the highest-priority one first." % overdue)
        if open_tasks and done == 0:
            suggestions.append("No task was finished in this period — start with the smallest open task.")
        if habit_detail and all((h.get("week_hits") or 0) == 0 for h in habit_detail):
            suggestions.append("No habit check-ins in this period — check in once today to restart.")
        # Unfinished reasons, surfaced from task notes — only for tasks
        # still unfinished, and only when a reason was actually written.
        unfinished_reasons = []
        for r in open_rows + overdue_rows:
            reason = _reason_from_notes(r.get("notes") or "")
            if reason:
                unfinished_reasons.append({"task_id": r["id"], "title": r["title"],
                                           "reason": reason,
                                           "unfinished_reason": reason})
        # "Why wasn't it finished?" — always present when there are
        # overdue tasks: the reason from the notes when one was written,
        # otherwise None plus the question itself, so the review asks
        # instead of silently counting the overdue task.
        why_unfinished = []
        for r in overdue_rows:
            reason = _reason_from_notes(r.get("notes") or "")
            why_unfinished.append({"task_id": r["id"], "title": r["title"],
                                   "due_date": r.get("due_date"),
                                   "reason": reason,
                                   "why": ("Why wasn't '%s' finished? %s"
                                           % (r["title"],
                                              ("Reason noted: " + reason) if reason
                                              else "No reason noted yet — write it in the task notes."))})
        # Future plan estimate, from focus history.
        avg = conn.execute(
            "SELECT AVG(minutes) a FROM focus_sessions WHERE user_id=? AND kind='focus'",
            (user["id"],)).fetchone()["a"]
        if avg:
            future_plan_estimate = ("At your recent pace of about %d focused minutes per session, "
                                    "plan %d open task(s) across the next few days." % (round(avg), open_tasks))
        else:
            future_plan_estimate = "No focus history yet — log a focus session to get a plan estimate."
        # Time advice: any day in the window with 120+ focused minutes.
        long_days = {}
        for s in focus_rows:
            if s.get("kind") == "focus":
                long_days[(s.get("created_at") or "")[:10]] = \
                    long_days.get((s.get("created_at") or "")[:10], 0) + (s.get("minutes") or 0)
        time_advice = None
        cut_back_advice = None
        for ds, mins in long_days.items():
            if mins >= 120:
                time_advice = ("On %s you focused %d minutes — cut back long blocks and "
                               "take a break every 25 minutes." % (ds, mins))
                cut_back_advice = time_advice
                break
        # Buffer suggestions: sessions of 60+ minutes earn a buffer.
        buffer_suggestions = []
        for s in focus_rows:
            if s.get("kind") == "focus" and (s.get("minutes") or 0) >= 60:
                buffer_suggestions.append(
                    "After a %d-minute session, add a 10-minute buffer before the next task." % s["minutes"])
        out = {"period": period, "start": start.isoformat(), "end": end.isoformat(),
               "tasks_done": done, "tasks_created": created, "tasks_open": open_tasks,
               "tasks_overdue": overdue, "habit_hits": habit_hits,
               "habits": habit_detail, "focus_minutes": focus_min,
               "tasks_done_list": tasks_done_list,
               "tasks_overdue_list": tasks_overdue_list,
               "pending_warnings": pending_warnings,
               "carry_over": carry_over,
               "tomorrow_first_task": tomorrow_first_task,
               "morning_briefing": morning_briefing,
               "someday": someday,
               "per_day": per_day, "days": days, "by_kind": by_kind, "chart": chart,
               "suggestions": suggestions,
               "why_unfinished": why_unfinished,
               "future_plan_estimate": future_plan_estimate,
               "time_advice": time_advice, "cut_back_advice": cut_back_advice,
               "buffer_suggestions": buffer_suggestions,
               "note": "All counts are computed from your real data only."}
        # Unfinished reasons appear only when a reason was actually written
        # on an unfinished task (070-why-review-blank-notes / done-ignored).
        if unfinished_reasons:
            out["unfinished_reasons"] = unfinished_reasons
            out["unfinished_reason"] = unfinished_reasons[0]["reason"]
        if variant == "late_night":
            # Late-night summary: urgent items only.
            out["late_night_summary"] = (
                "Late-night summary: %d urgent task(s) still open, %d overdue. "
                "Handle the urgent ones first, then rest." % (
                    sum(1 for r in open_rows if r["priority"] == "high"),
                    sum(1 for r in overdue_rows if r["priority"] == "high")))
            out["tasks_done_list"] = [t for t in tasks_done_list
                                      if _task_is_high(conn, user["id"], t["id"])]
            out["tasks_overdue_list"] = [t for t in tasks_overdue_list
                                         if _task_is_high(conn, user["id"], t["id"])]
        return ok(out)
    finally:
        conn.close()


def _task_is_high(conn, user_id, tid):
    r = conn.execute("SELECT priority FROM tasks WHERE id=? AND user_id=?",
                     (tid, user_id)).fetchone()
    return bool(r and r["priority"] == "high")


def review_export(h, user, body, query, params):
    """GET /api/v2/tasks/review/export — the review as an exportable file."""
    resp = review(h, user, body, query, params)
    data = dict(resp[1])
    data["export"] = {"format": "json",
                      "filename": "review-%s.json" % date.today().isoformat(),
                      "note": "Export of your review for %s." % data.get("period", "daily")}
    return ok(data)


# ---------------- waiting tasks (feature 72) ----------------

def _waiting_rows(conn, user_id):
    return [dict(r) for r in conn.execute(
        "SELECT * FROM tasks WHERE user_id=? AND status='waiting' ORDER BY"
        " CASE priority WHEN 'high' THEN 0 WHEN 'medium' THEN 1 ELSE 2 END,"
        " COALESCE(due_date,'9999-12-31'), id", (user_id,)).fetchall()]


def list_waiting_followups(h, user, body, query, params):
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        items = []
        for r in _waiting_rows(conn, user["id"]):
            d = _task_dict(conn, r, boost=False)
            d["follow_up_suggestion"] = (
                "Follow up on '%s' — waiting since %s (%s). Ask %s for an update."
                % (r["title"], r.get("waiting_since") or "unknown",
                   r.get("waiting_reason") or "no reason given",
                   r.get("assignee") or "the other person"))
            items.append(d)
        return ok({"items": items, "follow_ups": items})
    finally:
        conn.close()


def followup_task(h, user, body, query, params):
    """POST /tasks/{id}/follow-up — a local draft follow-up reminder
    (never sends anything)."""
    tid = clean_int(params.get("id"), "task id")
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        row = dict(own_row(conn, "tasks", tid, user["id"]))
        msg = clean_str(body.get("message"), 1000, name="message") or (
            "Follow-up on '%s' — still waiting since %s."
            % (row["title"], row.get("waiting_since") or "unknown"))
        return ok({"follow_up": {"task_id": tid, "message": msg,
                                 "note": "Draft only — nothing was sent. Show it to the user first."}},
                  status=201)
    finally:
        conn.close()


def followup_suggestions(h, user, body, query, params):
    tid = clean_int(params.get("id"), "task id")
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        row = dict(own_row(conn, "tasks", tid, user["id"]))
        suggestions = [
            "Ask %s for an update on '%s'." % (row.get("assignee") or "the other person", row["title"]),
            "If there is no reply in 2 days, send a gentle reminder.",
            "If the task is blocked, move it to someday or reassign it."]
        return ok({"task_id": tid, "suggestions": suggestions,
                   "follow_up_suggestions": suggestions})
    finally:
        conn.close()


def _draft_waiting_reminders(conn, user, nudge):
    rows = _waiting_rows(conn, user["id"])
    drafts = []
    for r in rows:
        payload = {"task_id": r["id"], "title": r["title"]}
        if nudge:
            payload["nudge"] = True
        jid = schedule_job(conn, user["id"], "task_reminder", payload,
                           (datetime.now() + timedelta(hours=1)).strftime("%Y-%m-%d %H:%M:%S"), "once")
        drafts.append({"task_id": r["id"], "title": r["title"], "job_id": jid})
    conn.commit()
    return drafts


def remind_all_waiting(h, user, body, query, params):
    """POST /tasks/waiting/remind-all — local draft reminders for every
    waiting task (never sends)."""
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        drafts = _draft_waiting_reminders(conn, user, nudge=False)
        return ok({"reminders": drafts, "count": len(drafts),
                   "note": "Draft reminders only — nothing was sent."}, status=201)
    finally:
        conn.close()


def nudge_all_waiting(h, user, body, query, params):
    """POST /tasks/waiting/nudge-all — local draft nudges for every
    waiting task (never sends)."""
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        drafts = _draft_waiting_reminders(conn, user, nudge=True)
        return ok({"nudges": drafts, "count": len(drafts),
                   "note": "Draft nudges only — nothing was sent."}, status=201)
    finally:
        conn.close()


def waiting_digest(h, user, body, query, params):
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        items = [_task_dict(conn, r, boost=False)
                 for r in _waiting_rows(conn, user["id"])]
        return ok({"digest": "Waiting digest: %d task(s) waiting." % len(items),
                   "waiting": items, "items": items, "count": len(items)})
    finally:
        conn.close()


# ---------------- subtask bulk actions (feature 71) ----------------

def complete_all_subtasks(h, user, body, query, params):
    tid = clean_int(params.get("id"), "task id")
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        own_row(conn, "tasks", tid, user["id"])
        subs = conn.execute("SELECT * FROM tasks WHERE user_id=? AND parent_id=?",
                            (user["id"], tid)).fetchall()
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        for s in subs:
            conn.execute("UPDATE tasks SET status='done', completed_at=? WHERE id=?",
                         (now, s["id"]))
        conn.commit()
        _sync_parent(conn, user["id"], tid)
        conn.commit()
        row = conn.execute("SELECT * FROM tasks WHERE id=?", (tid,)).fetchone()
        return ok({"task": _task_dict(conn, row), "completed": len(subs)})
    finally:
        conn.close()


def complete_with_subtasks(h, user, body, query, params):
    tid = clean_int(params.get("id"), "task id")
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        own_row(conn, "tasks", tid, user["id"])
        subs = conn.execute("SELECT * FROM tasks WHERE user_id=? AND parent_id=?",
                            (user["id"], tid)).fetchall()
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        for s in subs:
            conn.execute("UPDATE tasks SET status='done', completed_at=? WHERE id=?",
                         (now, s["id"]))
        conn.execute("UPDATE tasks SET status='done', completed_at=? WHERE id=?",
                     (now, tid))
        conn.commit()
        row = conn.execute("SELECT * FROM tasks WHERE id=?", (tid,)).fetchone()
        return ok({"task": _task_dict(conn, row), "completed": len(subs) + 1})
    finally:
        conn.close()


def task_progress_history(h, user, body, query, params):
    tid = clean_int(params.get("id"), "task id")
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        row = own_row(conn, "tasks", tid, user["id"])
        subs = [dict(r) for r in conn.execute(
            "SELECT * FROM tasks WHERE user_id=? AND parent_id=? ORDER BY completed_at, id",
            (user["id"], tid)).fetchall()]
        total = len(subs)
        done_subs = [s for s in subs if s["status"] == "done"]
        history = []
        done_count = 0
        for s in done_subs:
            done_count += 1
            history.append({"date": (s.get("completed_at") or "")[:10],
                            "task_id": s["id"], "title": s["title"],
                            "progress_pct": round(100 * done_count / total) if total else 0})
        current = round(100 * len(done_subs) / total) if total else (100 if row["status"] == "done" else 0)
        return ok({"task_id": tid, "progress_history": history,
                   "history": history, "progress_pct": current,
                   "total_subtasks": total, "done_subtasks": len(done_subs)})
    finally:
        conn.close()


def completion_status(h, user, body, query, params):
    """GET /api/v2/tasks/{id}/completion-status — how far a task (and its
    subtasks) is toward completion. The parent is never auto-completed;
    this endpoint just reports the state so the user can mark it done."""
    tid = clean_int(params.get("id"), "task id", minimum=1)
    conn = db.get_conn()
    try:
        row = own_row(conn, "tasks", tid, user["id"])
        subs = conn.execute(
            "SELECT * FROM tasks WHERE user_id=? AND parent_id=? ORDER BY id",
            (user["id"], tid)).fetchall()
        total = len(subs)
        done_n = sum(1 for s in subs if s["status"] == "done")
        pct = round(100 * done_n / total) if total else (100 if row["status"] == "done" else 0)
        return ok({"task_id": tid, "title": row["title"], "status": row["status"],
                   "progress_pct": pct, "progress": pct,
                   "subtasks_total": total, "subtasks_done": done_n,
                   "all_subtasks_done": bool(total) and done_n == total,
                   "completed": row["status"] == "done",
                   "subtasks": [_task_dict(conn, s, boost=False) for s in subs]})
    finally:
        conn.close()


ROUTES = [
    ("GET", "/api/v2/tasks/lists", "list_lists"),
    ("POST", "/api/v2/tasks/lists", "create_list"),
    ("GET", "/api/v2/tasks/lists/{id}", "get_list"),
    ("PUT", "/api/v2/tasks/lists/{id}", "update_list"),
    ("DELETE", "/api/v2/tasks/lists/{id}", "delete_list"),
    ("POST", "/api/v2/tasks/lists/{id}/remind", "remind_list"),
    ("GET", "/api/v2/tasks/habits/summary", "habits_summary"),
    ("GET", "/api/v2/tasks/habits/monthly", "habits_monthly"),
    ("GET", "/api/v2/tasks/habits", "list_habits"),
    ("POST", "/api/v2/tasks/habits", "create_habit"),
    ("GET", "/api/v2/tasks/habits/{id}", "get_habit"),
    ("PUT", "/api/v2/tasks/habits/{id}", "update_habit"),
    ("DELETE", "/api/v2/tasks/habits/{id}", "delete_habit"),
    ("POST", "/api/v2/tasks/habits/{id}/checkin", "checkin_habit"),
    ("POST", "/api/v2/tasks/habits/{id}/uncheckin", "uncheckin_habit"),
    ("GET", "/api/v2/tasks/focus", "list_focus"),
    ("POST", "/api/v2/tasks/focus", "log_focus"),
    ("GET", "/api/v2/tasks/review", "review"),
    ("GET", "/api/v2/tasks/review/export", "review_export"),
    ("GET", "/api/v2/tasks/waiting/follow-ups", "list_waiting_followups"),
    ("GET", "/api/v2/tasks/waiting/digest", "waiting_digest"),
    ("POST", "/api/v2/tasks/waiting/remind-all", "remind_all_waiting"),
    ("POST", "/api/v2/tasks/waiting/nudge-all", "nudge_all_waiting"),
    ("POST", "/api/v2/tasks/{id}/follow-up", "followup_task"),
    ("GET", "/api/v2/tasks/{id}/follow-up-suggestions", "followup_suggestions"),
    ("POST", "/api/v2/tasks/{id}/complete-all-subtasks", "complete_all_subtasks"),
    ("POST", "/api/v2/tasks/{id}/complete-with-subtasks", "complete_with_subtasks"),
    ("GET", "/api/v2/tasks/{id}/completion-status", "completion_status"),
    ("GET", "/api/v2/tasks/{id}/progress-history", "task_progress_history"),
    ("GET", "/api/v2/tasks", "list_tasks"),
    ("POST", "/api/v2/tasks", "create_task"),
    ("GET", "/api/v2/tasks/{id}", "get_task"),
    ("PUT", "/api/v2/tasks/{id}", "update_task"),
    ("DELETE", "/api/v2/tasks/{id}", "delete_task"),
    ("POST", "/api/v2/tasks/{id}/done", "done_task"),
    ("POST", "/api/v2/tasks/{id}/undone", "undone_task"),
]


"""v3 additions for mod_tasks — features 58, 65, 66, 68, 69, 73.

Honesty notes:
- Delegation (58): a delegation is a local record with status
  pending/accepted/done/declined. The assignee is only tracked if they
  are an app user; nobody is messaged automatically — the draft is
  shown for preview. The assigned app user accepts or declines
  in-app; on accept the task is copied into their own task list.
- Voice notes (68): no speech-to-text locally — the user pastes the
  transcript and tasks are drafted from it, never auto-created.
- Replan (73): at most 2 replans per day; nothing is moved until
  the user approves the preview. The plan itself is a draft.
"""
import json as _json
from datetime import datetime as _dt, timedelta as _td

from modules._common import schedule_job, SCHEDULER_JOBS_DDL

V3_FEATURES = [58, 65, 66, 68, 69, 73]

V3_TABLES = [
    """CREATE TABLE IF NOT EXISTS task_delegations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
        assignee_name TEXT NOT NULL DEFAULT '',
        assignee_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
        copied_task_id INTEGER REFERENCES tasks(id) ON DELETE SET NULL,
        status TEXT NOT NULL DEFAULT 'pending',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS task_guides (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL,
        kind TEXT NOT NULL DEFAULT 'other',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS task_guide_steps (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        guide_id INTEGER NOT NULL REFERENCES task_guides(id) ON DELETE CASCADE,
        step_no INTEGER NOT NULL DEFAULT 1,
        text TEXT NOT NULL,
        minutes INTEGER NOT NULL DEFAULT 0,
        materials TEXT NOT NULL DEFAULT '',
        detail TEXT NOT NULL DEFAULT '',
        note TEXT NOT NULL DEFAULT '',
        photo TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS task_goals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL,
        target_value REAL NOT NULL DEFAULT 0,
        unit TEXT NOT NULL DEFAULT '',
        current_value REAL NOT NULL DEFAULT 0,
        target_date TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS task_goal_milestones (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        goal_id INTEGER NOT NULL REFERENCES task_goals(id) ON DELETE CASCADE,
        title TEXT NOT NULL,
        target_value REAL NOT NULL DEFAULT 0,
        due_date TEXT,
        done INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS task_goal_progress (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        goal_id INTEGER NOT NULL REFERENCES task_goals(id) ON DELETE CASCADE,
        value REAL NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS task_voice_notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        transcript TEXT NOT NULL DEFAULT '',
        topic TEXT NOT NULL DEFAULT '',
        category TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS task_notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL DEFAULT '',
        body TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS task_replans (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        replan_date TEXT NOT NULL,
        urgent_title TEXT NOT NULL DEFAULT '',
        moved_count INTEGER NOT NULL DEFAULT 0,
        moved_json TEXT NOT NULL DEFAULT '',
        urgent_task_id INTEGER REFERENCES tasks(id) ON DELETE SET NULL,
        undone INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]

TABLES.extend(V3_TABLES)
META["features"] = sorted(set(META.get("features", [])) | set(V3_FEATURES))

GUIDE_KINDS = ("cooking", "sewing", "repair", "other")
DELEGATION_STATUSES = ("pending", "accepted", "done", "declined")


def _insert_reminder(conn, user_id, title, due_at=None):
    cur = conn.execute("INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
                       (user_id, title[:200], due_at))
    return cur.lastrowid


def _parse_action_lines(text):
    """Lines that look like to-dos: '- ...', '• ...', 'todo: ...',
    'করতে হবে: ...', or a line ending with a date."""
    out = []
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        m = re.match(r"^(?:[-•*]\s+|todo\s*[:\-]\s*|করতে হবে\s*[:\-]?\s*|task\s*[:\-]\s*)(.+)$", line, re.I)
        if m:
            out.append(m.group(1).strip())
            continue
        if re.search(r"\d{4}-\d{2}-\d{2}", line) and len(line) < 200:
            out.append(line)
    return out[:20]


def _goal_dict(conn, row):
    d = dict(row)
    ms = conn.execute(
        "SELECT * FROM task_goal_milestones WHERE user_id=? AND goal_id=? ORDER BY due_date, id",
        (d["user_id"], d["id"])).fetchall()
    d["milestones"] = row_dicts(ms)
    d["done_milestones"] = sum(1 for m in ms if m["done"])
    tgt = float(d["target_value"] or 0)
    cur = float(d["current_value"] or 0)
    d["progress_pct"] = round(100 * cur / tgt, 1) if tgt > 0 else 0
    # Progress history (every posted value, lowerings included) + graph.
    hist = []
    try:
        hist = conn.execute(
            "SELECT value, created_at FROM task_goal_progress WHERE user_id=? AND goal_id=?"
            " ORDER BY id", (d["user_id"], d["id"])).fetchall()
    except Exception:
        hist = []
    d["progress_history"] = [{"value": r["value"], "created_at": r["created_at"]} for r in hist]
    d["graph"] = {"series": [r["value"] for r in hist],
                  "labels": [r["created_at"] for r in hist]}
    d["series"] = d["graph"]["series"]
    # Replan proposal when behind pace (low progress, or behind the
    # time-paced expectation from creation to target date).
    d["replan_proposal"] = None
    if tgt > 0 and cur > 0 and d.get("target_date"):
        behind = d["progress_pct"] < 5
        try:
            end = date.fromisoformat(d["target_date"])
            created_d = date.fromisoformat((d.get("created_at") or "")[:10])
            span = max(1, (end - created_d).days)
            elapsed = max(0, (date.today() - created_d).days)
            if cur < tgt * elapsed / span * 0.5:
                behind = True
        except ValueError:
            pass
        if behind:
            remaining = tgt - cur
            try:
                days_left = max(1, (date.fromisoformat(d["target_date"]) - date.today()).days)
            except ValueError:
                days_left = 1
            new_daily = round(remaining / days_left, 2)
            d["replan_proposal"] = {
                "message": ("You are behind pace on '%s' — %s of %s reached. "
                            "Save %s per day for the next %d day(s) to catch up."
                            % (d.get("title"), cur, tgt, new_daily, days_left)),
                "proposal": ("Increase the daily amount to %s, or extend the target date "
                             "by %d days." % (new_daily, max(1, round(remaining / max(cur, 1) * 7)))),
                "new_daily_amount": new_daily,
                "days_left": days_left,
                "remaining": remaining}
    return d


def _split_milestones(conn, user_id, goal_id, title, target, target_date):
    """Split a goal into monthly milestones up to its target date."""
    try:
        end = date.fromisoformat(target_date) if target_date else None
    except ValueError:
        end = None
    if not end or end <= date.today():
        conn.execute(
            "INSERT INTO task_goal_milestones (user_id, goal_id, title, target_value, due_date)"
            " VALUES (?, ?, ?, ?, ?)",
            (user_id, goal_id, title + " — complete", target, target_date))
        return
    months = max(1, (end.year - date.today().year) * 12 + (end.month - date.today().month) + 1)
    import calendar as _cal
    per = target / months
    y, m = date.today().year, date.today().month
    for i in range(months):
        last = _cal.monthrange(y, m)[1]
        due = date(y, m, min(end.day if (y, m) == (end.year, end.month) else last, last))
        conn.execute(
            "INSERT INTO task_goal_milestones (user_id, goal_id, title, target_value, due_date)"
            " VALUES (?, ?, ?, ?, ?)",
            (user_id, goal_id, "%s — month %d" % (title, i + 1), round(per * (i + 1), 2), due.isoformat()))
        m += 1
        if m > 12:
            m, y = 1, y + 1


# ---------------- Delegation (feature 58) ----------------

def delegate_task(h, user, body, query, params):
    tid = clean_int(params.get("id"), "task id")
    name = clean_str(body.get("assignee_name"), 100, required=True, name="assignee_name")
    app_uid = None
    if body.get("assignee_user_id") is not None:
        app_uid = clean_int(body.get("assignee_user_id"), "assignee_user_id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "tasks", tid, user["id"])
        if app_uid is not None:
            r = conn.execute("SELECT id FROM users WHERE id=?", (app_uid,)).fetchone()
            if r is None:
                raise ValueError("assignee_user_id not found")
        cur = conn.execute(
            "INSERT INTO task_delegations (user_id, task_id, assignee_name, assignee_user_id)"
            " VALUES (?, ?, ?, ?)", (user["id"], tid, name, app_uid))
        conn.commit()
        row = conn.execute("SELECT * FROM task_delegations WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"delegation": dict(row),
                   "note_bn": "দায়িত্বের ড্রাফট তৈরি হয়েছে — কাউকে মেসেজ পাঠানো হয়নি, গ্রহণ না করা পর্যন্ত অবস্থা 'অপেক্ষায়' থাকবে।",
                   "note_en": "Delegation draft created — nobody was messaged; status stays 'pending' until accepted."}, status=201)
    finally:
        conn.close()


def _delegation_notice(d, conn=None):
    """Draft notice text for the delegator about this delegation's state.
    A draft only — nothing is ever sent automatically."""
    name = d.get("assignee_name") or "the assignee"
    title = d.get("task_title") or "the task"
    st = d.get("status")
    if st == "accepted":
        done = False
        if conn is not None and d.get("copied_task_id"):
            r = conn.execute("SELECT status FROM tasks WHERE id=?",
                             (d["copied_task_id"],)).fetchone()
            done = bool(r and r["status"] == "done")
        if done:
            return ("Notification draft to the delegator: %s accepted '%s' and has marked it done."
                    % (name, title))
        return ("Notification draft to the delegator: %s accepted '%s' and is working on it."
                % (name, title))
    if st == "declined":
        return ("Notification draft to the delegator: %s declined '%s'. "
                "You may reassign it or do it yourself." % (name, title))
    if st == "done":
        return ("Notification draft to the delegator: '%s' is done." % title)
    return ("Notification draft to the delegator: '%s' is still waiting for %s to respond."
            % (title, name))


def list_delegations(h, user, body, query, params):
    """Delegations I created (outgoing) AND delegations assigned to me
    as an app user (incoming) — the assignee accepts or declines in-app."""
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        rows = conn.execute(
            "SELECT d.*, t.title AS task_title, t.status AS task_status FROM task_delegations d"
            " LEFT JOIN tasks t ON t.id=d.task_id WHERE d.user_id=? OR d.assignee_user_id=?"
            " ORDER BY d.id DESC",
            (user["id"], user["id"])).fetchall()
        items = []
        for r in rows:
            d = dict(r)
            d["direction"] = "incoming" if r["assignee_user_id"] == user["id"] and r["user_id"] != user["id"] else "outgoing"
            d["notification_draft"] = _delegation_notice(d, conn)
            items.append(d)
        return ok({"items": items})
    finally:
        conn.close()


def _respond_delegation(h, user, params, new_status):
    """Shared accept/decline logic: only the assigned app user may
    respond, and only while the delegation is still pending."""
    did = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        row = conn.execute(
            "SELECT d.*, t.title AS task_title, t.notes AS task_notes,"
            " t.due_date AS task_due, t.priority AS task_priority,"
            " u.name AS delegator_name FROM task_delegations d"
            " LEFT JOIN tasks t ON t.id=d.task_id"
            " LEFT JOIN users u ON u.id=d.user_id WHERE d.id=?", (did,)).fetchone()
        if row is None:
            raise LookupError("delegation not found")
        if row["assignee_user_id"] is None:
            raise PermissionError("this delegation has no app user assigned — nobody can respond in-app")
        if row["assignee_user_id"] != user["id"]:
            raise PermissionError("only the assigned person can respond to this delegation")
        if row["status"] != "pending":
            raise ValueError("this delegation is already %s" % row["status"])
        conn.execute("UPDATE task_delegations SET status=? WHERE id=?", (new_status, did))
        copied_task_id = None
        if new_status == "accepted" and row["task_title"]:
            note = "Delegated by %s. Original task #%d." % (
                row["delegator_name"] or "someone", row["task_id"])
            if row["task_notes"]:
                note = note + " " + row["task_notes"]
            cur = conn.execute(
                "INSERT INTO tasks (user_id, title, notes, due_date, priority, status)"
                " VALUES (?, ?, ?, ?, ?, 'todo')",
                (user["id"], row["task_title"], note[:2000],
                 row["task_due"], row["task_priority"] or "medium"))
            copied_task_id = cur.lastrowid
        if copied_task_id is not None:
            conn.execute("UPDATE task_delegations SET copied_task_id=? WHERE id=?",
                         (copied_task_id, did))
        conn.commit()
        out = conn.execute("SELECT * FROM task_delegations WHERE id=?", (did,)).fetchone()
        outd = dict(out)
        outd["task_title"] = row["task_title"]
        payload = {"delegation": outd,
                   "notification_draft": _delegation_notice(outd, conn)}
        if copied_task_id:
            payload["copied_task_id"] = copied_task_id
            payload["note_en"] = "Accepted — the task was added to your task list."
            payload["note_bn"] = "গ্রহণ করা হয়েছে — কাজটি আপনার তালিকায় যোগ হয়েছে।"
        return ok(payload)
    finally:
        conn.close()


def accept_delegation(h, user, body, query, params):
    return _respond_delegation(h, user, params, "accepted")


def decline_delegation(h, user, body, query, params):
    return _respond_delegation(h, user, params, "declined")


def set_delegation_status(h, user, body, query, params):
    did = clean_int(params.get("id"), "id", minimum=1)
    status = clean_enum(body.get("status"), DELEGATION_STATUSES, name="status")
    conn = db.get_conn()
    try:
        own_row(conn, "task_delegations", did, user["id"])
        conn.execute("UPDATE task_delegations SET status=? WHERE id=?", (status, did))
        conn.commit()
        row = conn.execute("SELECT * FROM task_delegations WHERE id=?", (did,)).fetchone()
        return ok({"delegation": dict(row)})
    finally:
        conn.close()


def delete_delegation(h, user, body, query, params):
    did = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "task_delegations", did, user["id"])
        conn.execute("DELETE FROM task_delegations WHERE id=?", (did,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


# ---------------- Step-by-step guides (feature 65) ----------------

def list_guides(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM task_guides WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            steps = conn.execute(
                "SELECT * FROM task_guide_steps WHERE user_id=? AND guide_id=? ORDER BY step_no, id",
                (user["id"], d["id"])).fetchall()
            d["steps"] = row_dicts(steps)
            d["total_minutes"] = sum(s["minutes"] for s in steps)
            out.append(d)
        return ok({"items": out})
    finally:
        conn.close()


def create_guide(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    kind = clean_enum(body.get("kind"), GUIDE_KINDS, name="kind", default="other")
    steps = body.get("steps")
    if steps is not None and not isinstance(steps, list):
        raise ValueError("steps must be a list")
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        cur = conn.execute("INSERT INTO task_guides (user_id, title, kind) VALUES (?, ?, ?)",
                           (user["id"], title, kind))
        gid = cur.lastrowid
        for i, s in enumerate(steps or []):
            if not isinstance(s, dict):
                raise ValueError("each step must be an object")
            conn.execute(
                "INSERT INTO task_guide_steps (user_id, guide_id, step_no, text, minutes, materials, detail, note, photo)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (user["id"], gid, clean_int(s.get("step_no"), "step_no", minimum=1, default=i + 1),
                 clean_str(s.get("text"), 1000, required=True, name="step text"),
                 clean_int(s.get("minutes"), "minutes", minimum=0, maximum=1440, default=0),
                 clean_str(s.get("materials"), 500, name="materials"),
                 clean_str(s.get("detail"), 2000, name="detail"),
                 clean_str(s.get("note"), 2000, name="note"),
                 clean_str(s.get("photo"), 1000, name="photo")))
        conn.commit()
        row = conn.execute("SELECT * FROM task_guides WHERE id=?", (gid,)).fetchone()
        d = dict(row)
        srows = conn.execute(
            "SELECT * FROM task_guide_steps WHERE user_id=? AND guide_id=? ORDER BY step_no, id",
            (user["id"], gid)).fetchall()
        d["steps"] = row_dicts(srows)
        d["total_minutes"] = sum(s["minutes"] for s in srows)
        return ok({"guide": d}, status=201)
    finally:
        conn.close()


def get_guide(h, user, body, query, params):
    gid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        row = own_row(conn, "task_guides", gid, user["id"])
        d = dict(row)
        steps = conn.execute(
            "SELECT * FROM task_guide_steps WHERE user_id=? AND guide_id=? ORDER BY step_no, id",
            (user["id"], gid)).fetchall()
        d["steps"] = row_dicts(steps)
        d["total_minutes"] = sum(s["minutes"] for s in steps)
        return ok({"guide": d})
    finally:
        conn.close()


def add_guide_step(h, user, body, query, params):
    gid = clean_int(params.get("id"), "id", minimum=1)
    text = clean_str(body.get("text"), 1000, required=True, name="text")
    minutes = clean_int(body.get("minutes"), "minutes", minimum=0, maximum=1440, default=0)
    materials = clean_str(body.get("materials"), 500, name="materials")
    detail = clean_str(body.get("detail"), 2000, name="detail")
    note = clean_str(body.get("note"), 2000, name="note")
    photo = clean_str(body.get("photo"), 1000, name="photo")
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        own_row(conn, "task_guides", gid, user["id"])
        n = conn.execute("SELECT COUNT(*) FROM task_guide_steps WHERE guide_id=?",
                         (gid,)).fetchone()[0]
        cur = conn.execute(
            "INSERT INTO task_guide_steps (user_id, guide_id, step_no, text, minutes, materials, detail, note, photo)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (user["id"], gid, n + 1, text, minutes, materials, detail, note, photo))
        conn.commit()
        row = conn.execute("SELECT * FROM task_guide_steps WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"step": dict(row)}, status=201)
    finally:
        conn.close()


def delete_guide(h, user, body, query, params):
    gid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "task_guides", gid, user["id"])
        conn.execute("DELETE FROM task_guides WHERE id=?", (gid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


def guide_step_reminder(h, user, body, query, params):
    """Schedule a reminder for the next step (user's explicit choice)."""
    gid = clean_int(params.get("id"), "id", minimum=1)
    step_no = clean_int(body.get("step_no"), "step_no", minimum=1)
    run_at = clean_str(body.get("run_at"), 30, required=True, name="run_at")
    try:
        run = _dt.strptime(run_at, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        raise ValueError("run_at must be 'YYYY-MM-DD HH:MM:SS'")
    if run <= _dt.utcnow():
        raise ValueError("run_at must be in the future")
    conn = db.get_conn()
    try:
        guide = own_row(conn, "task_guides", gid, user["id"])
        step = conn.execute(
            "SELECT * FROM task_guide_steps WHERE user_id=? AND guide_id=? AND step_no=?",
            (user["id"], gid, step_no)).fetchone()
        if step is None:
            raise LookupError("step not found")
        jid = schedule_job(conn, user["id"], "guide_step_reminder",
                           {"guide_id": gid, "step_no": step_no, "text": step["text"]},
                           run_at, "once")
        conn.commit()
        return ok({"job_id": jid, "run_at": run_at, "step": dict(step)}, status=201)
    finally:
        conn.close()


# ---------------- Goals & milestones (feature 66) ----------------

def list_goals(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM task_goals WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        return ok({"items": [_goal_dict(conn, dict(r)) for r in rows]})
    finally:
        conn.close()


def create_goal(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    target = clean_float(body.get("target_value"), "target_value", minimum=0.01, maximum=1e12)
    unit = clean_str(body.get("unit"), 50, name="unit")
    target_date = clean_date(body.get("target_date"), name="target_date")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO task_goals (user_id, title, target_value, unit, target_date)"
            " VALUES (?, ?, ?, ?, ?)", (user["id"], title, target, unit, target_date))
        gid = cur.lastrowid
        _split_milestones(conn, user["id"], gid, title, target, target_date)
        conn.commit()
        row = conn.execute("SELECT * FROM task_goals WHERE id=?", (gid,)).fetchone()
        return ok({"goal": _goal_dict(conn, dict(row))}, status=201)
    finally:
        conn.close()


def get_goal(h, user, body, query, params):
    gid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        row = own_row(conn, "task_goals", gid, user["id"])
        return ok({"goal": _goal_dict(conn, row)})
    finally:
        conn.close()


def goal_progress(h, user, body, query, params):
    gid = clean_int(params.get("id"), "id", minimum=1)
    value = clean_float(body.get("current_value"), "current_value", minimum=0, maximum=1e12)
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        row = own_row(conn, "task_goals", gid, user["id"])
        # Record every posted value (lowerings included) for the history.
        conn.execute("INSERT INTO task_goal_progress (user_id, goal_id, value) VALUES (?, ?, ?)",
                     (user["id"], gid, value))
        conn.execute("UPDATE task_goals SET current_value=? WHERE id=?", (value, gid))
        # Mark milestones reached.
        ms = conn.execute(
            "SELECT * FROM task_goal_milestones WHERE user_id=? AND goal_id=? AND done=0"
            " AND target_value<=? ORDER BY target_value",
            (user["id"], gid, value)).fetchall()
        newly = []
        for m in ms:
            conn.execute("UPDATE task_goal_milestones SET done=1 WHERE id=?", (m["id"],))
            newly.append(m["title"])
        conn.commit()
        row = conn.execute("SELECT * FROM task_goals WHERE id=?", (gid,)).fetchone()
        d = _goal_dict(conn, dict(row))
        d["newly_completed_milestones"] = newly
        d["congratulations"] = ("Congratulations! You reached: %s" % "; ".join(newly)) if newly else None
        return ok({"goal": d})
    finally:
        conn.close()


def delete_goal(h, user, body, query, params):
    gid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "task_goals", gid, user["id"])
        conn.execute("DELETE FROM task_goals WHERE id=?", (gid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


# ---------------- Voice notes to tasks (feature 68) ----------------

def _detect_topic(text):
    """Topic of a voice-note transcript, from keywords (shopping /
    work / health / study / family / general). A guess from the words
    themselves — never invented content."""
    low = (text or "").lower()
    if any(w in low for w in ("buy", "milk", "bazar", "shop", "grocery", "বাজার", "কিন")):
        return "shopping"
    if any(w in low for w in ("meeting", "office", "work", "boss", "কাজ", "অফিস", "মিটিং")):
        return "work"
    if any(w in low for w in ("doctor", "medicine", "health", "ডাক্তার", "ঔষধ", "স্বাস্থ্য")):
        return "health"
    if any(w in low for w in ("study", "exam", "class", "homework", "পড়া", "পরীক্ষা")):
        return "study"
    if any(w in low for w in ("family", "mom", "dad", "wife", "husband", "পরিবার", "মা", "বাবা")):
        return "family"
    return "general"


def create_voice_note(h, user, body, query, params):
    transcript = clean_str(body.get("transcript"), 10000, required=True, name="transcript")
    topic = clean_str(body.get("topic"), 100, name="topic") or _detect_topic(transcript)
    category = clean_str(body.get("category"), 100, name="category") or topic
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        cur = conn.execute("INSERT INTO task_voice_notes (user_id, transcript, topic, category) VALUES (?, ?, ?, ?)",
                           (user["id"], transcript, topic, category))
        nid = cur.lastrowid
        conn.commit()
        drafts = _parse_action_lines(transcript)
        if not drafts:
            # Fall back: each sentence becomes a candidate task.
            sents = [s.strip() for s in re.split(r"(?<=[.!?।\n])\s+", transcript) if s.strip()]
            drafts = sents[:10]
        return ok({"voice_note_id": nid,
                   "voice_note": {"id": nid, "transcript": transcript,
                                  "topic": topic, "category": category},
                   "transcript": transcript, "topic": topic, "category": category,
                   "draft_tasks": drafts,
                   "note_bn": "ট্রান্সক্রিপ্ট থেকে বানানো ড্রাফট — অনুমোদন ছাড়া কোনো কাজ যোগ হয়নি।",
                   "note_en": "Draft tasks from your transcript — none added without approval."}, status=201)
    finally:
        conn.close()


def list_voice_notes(h, user, body, query, params):
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        sql = "SELECT * FROM task_voice_notes WHERE user_id=?"
        args = [user["id"]]
        if query.get("q", [""])[0].strip():
            sql += " AND transcript LIKE ?"
            args.append("%%%s%%" % query["q"][0].strip())
        if query.get("topic", [""])[0].strip():
            sql += " AND topic=?"
            args.append(query["topic"][0].strip())
        sql += " ORDER BY id DESC"
        rows = conn.execute(sql, args).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def get_voice_note(h, user, body, query, params):
    nid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        row = own_row(conn, "task_voice_notes", nid, user["id"])
        return ok({"voice_note": dict(row)})
    finally:
        conn.close()


def _insert_draft_task(conn, user_id, text, note):
    """Insert one draft line as a task. Returns the new id, or None if
    the line carries no usable title. A date-shaped token is validated
    with clean_date — an impossible date (2026-02-30) is dropped, never
    stored verbatim; a date-only line ("- 2026-12-25") makes no task
    instead of an empty-title one."""
    t = (text or "").strip()
    due = None
    m = re.search(r"(\d{4}-\d{2}-\d{2})", t)
    if m:
        raw = m.group(1)
        try:
            due = clean_date(raw)
        except ValueError:
            due = None
        t = t.replace(raw, "").strip(" ,-")
    if not t:
        return None
    # An urgency marker in the line makes the draft high priority.
    prio = "high" if re.search(r"(?i)\burgent\b|জরুরি", t) else "medium"
    cur = conn.execute(
        "INSERT INTO tasks (user_id, title, notes, priority, due_date, status, recurrence)"
        " VALUES (?, ?, ?, ?, ?, 'todo', 'none')",
        (user_id, t[:200], note, prio, due))
    return cur.lastrowid


def voice_note_to_tasks(h, user, body, query, params):
    nid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        row = own_row(conn, "task_voice_notes", nid, user["id"])
        drafts = _parse_action_lines(row["transcript"])
        if not drafts:
            drafts = [s.strip() for s in re.split(r"(?<=[.!?।\n])\s+", row["transcript"]) if s.strip()][:10]
        made = []
        for t in drafts:
            tid = _insert_draft_task(conn, user["id"], t, "From voice note #%d" % nid)
            if tid is not None:
                made.append(tid)
        conn.commit()
        return ok({"task_ids": made, "count": len(made)}, status=201)
    finally:
        conn.close()


# ---------------- Notes to tasks (feature 69) ----------------

def create_note(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, name="title")
    note_body = clean_str(body.get("body"), 20000, required=True, name="body")
    conn = db.get_conn()
    try:
        cur = conn.execute("INSERT INTO task_notes (user_id, title, body) VALUES (?, ?, ?)",
                           (user["id"], title, note_body))
        nid = cur.lastrowid
        conn.commit()
        drafts = _parse_action_lines(note_body)
        dates = sorted(set(re.findall(r"\d{4}-\d{2}-\d{2}", note_body)))
        return ok({"note_id": nid, "draft_tasks": drafts, "dates_found": dates,
                   "note_bn": "নোট বদলানো হয়নি — কাজের ড্রাফট মাত্র।",
                   "note_en": "Note unchanged — task drafts only."}, status=201)
    finally:
        conn.close()


def list_notes(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM task_notes WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def note_to_tasks(h, user, body, query, params):
    nid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        row = own_row(conn, "task_notes", nid, user["id"])
        drafts = _parse_action_lines(row["body"])
        made = []
        for t in drafts:
            tid = _insert_draft_task(conn, user["id"], t,
                                     "From note: %s" % (row["title"] or "#%d" % nid))
            if tid is not None:
                made.append(tid)
        conn.commit()
        return ok({"task_ids": made, "count": len(made)}, status=201)
    finally:
        conn.close()


def update_note(h, user, body, query, params):
    nid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "task_notes", nid, user["id"])
        vals = {}
        if body.get("title") is not None:
            vals["title"] = clean_str(body.get("title"), 200, name="title")
        if body.get("body") is not None:
            vals["body"] = clean_str(body.get("body"), 20000, required=True, name="body")
        if not vals:
            raise ValueError("nothing to update")
        sets = ", ".join("%s=?" % k for k in vals)
        conn.execute("UPDATE task_notes SET %s WHERE id=?" % sets, (*vals.values(), nid))
        conn.commit()
        row = conn.execute("SELECT * FROM task_notes WHERE id=?", (nid,)).fetchone()
        return ok({"note": dict(row)})
    finally:
        conn.close()


def delete_note(h, user, body, query, params):
    nid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "task_notes", nid, user["id"])
        conn.execute("DELETE FROM task_notes WHERE id=?", (nid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


# ---------------- Replan day (feature 73) ----------------

def _est_minutes(row):
    """Estimated minutes for a task row: stored value, else parsed from
    the title, else 30 by default."""
    est = row.get("estimated_minutes")
    if est is None:
        est = _parse_estimated_minutes(row.get("title") or "")
    return est or 30


def replan_day(h, user, body, query, params):
    """Return a replan DRAFT (preview kind day_replan). Nothing moves
    until the user approves. Max 2 replans per day (counted per date)."""
    urgent_title = clean_str(body.get("urgent_title"), 200, required=True, name="urgent_title")
    plan_date = clean_date(body.get("date"), name="date") or date.today().isoformat()
    urgent_due = clean_date(body.get("urgent_due_date"), name="urgent_due_date") or plan_date
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        n = conn.execute(
            "SELECT COUNT(*) FROM task_replans WHERE user_id=? AND replan_date=?",
            (user["id"], plan_date)).fetchone()[0]
        if n >= 2:
            raise ValueError("you have already replanned twice on %s (limit: 2 per day)" % plan_date)
        open_tasks = [dict(r) for r in conn.execute(
            "SELECT * FROM tasks WHERE user_id=? AND status IN ('todo','doing')"
            " AND (due_date IS NULL OR due_date<=?) ORDER BY"
            " CASE priority WHEN 'low' THEN 0 WHEN 'medium' THEN 1 ELSE 2 END, due_date",
            (user["id"], plan_date)).fetchall()]
        move = [dict(t) for t in open_tasks if t["priority"] in ("low", "medium")][:5]
        move_ids = {t["id"] for t in move}
        next_day = (date.fromisoformat(plan_date) + _td(days=1)).isoformat()
        # Compare by id: open_tasks holds sqlite3.Rows, move holds
        # dicts, and Row != dict always — the old `t not in move`
        # listed every moved task as kept too.
        kept = [{"id": t["id"], "title": t["title"]}
                for t in open_tasks if t["id"] not in move_ids][:10]
        # Free time on the plan date: a 600-minute day minus the kept
        # tasks' estimated minutes minus 60 for the urgent task.
        kept_minutes = sum(_est_minutes(t) for t in open_tasks if t["id"] not in move_ids)
        free_minutes = max(0, 600 - kept_minutes - 60)
        plan = {"date": plan_date,
                "urgent_task": {"title": urgent_title, "due_date": urgent_due, "priority": "high"},
                "moved_to_tomorrow": [{"id": t["id"], "title": t["title"],
                                       "old_due": t["due_date"], "new_due": next_day} for t in move],
                "kept_today": kept,
                "free_time": "You have %d free minutes on %s after the kept tasks and the urgent task."
                             % (free_minutes, plan_date),
                "free_time_minutes": free_minutes}
        payload = {"urgent_title": urgent_title, "urgent_due_date": urgent_due,
                   "date": plan_date,
                   "move_task_ids": [t["id"] for t in move]}
        summary = ("Replan today: urgent '%s' first, %d task(s) moved to tomorrow"
                   % (urgent_title[:80], len(move))) \
            if plan_date == date.today().isoformat() else \
            ("Replan %s: urgent '%s' first, %d task(s) moved to %s" % (
                plan_date, urgent_title[:80], len(move), next_day))
        return ok({"plan": plan, "kind": "day_replan",
                   "preview": {"kind": "day_replan", "summary": summary, "payload": payload},
                   "note_bn": "নতুন পরিকল্পনা মাত্র — অনুমোদন দিলে তবেই কার্যকর হবে।",
                   "note_en": "New plan only — it takes effect only after you approve."})
    finally:
        conn.close()


def list_replans(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM task_replans WHERE user_id=? ORDER BY id DESC LIMIT 30",
            (user["id"],)).fetchall()
        today = conn.execute(
            "SELECT COUNT(*) FROM task_replans WHERE user_id=? AND replan_date=?",
            (user["id"], date.today().isoformat())).fetchone()[0]
        return ok({"items": row_dicts(rows), "replans_today": today, "daily_limit": 2})
    finally:
        conn.close()


def schedule_task_reminder(h, user, body, query, params):
    tid = clean_int(params.get("id"), "task id")
    run_at = clean_str(body.get("run_at"), 30, required=True, name="run_at")
    try:
        run = _dt.strptime(run_at, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        raise ValueError("run_at must be 'YYYY-MM-DD HH:MM:SS'")
    if run <= _dt.utcnow():
        raise ValueError("run_at must be in the future")
    conn = db.get_conn()
    try:
        own_row(conn, "tasks", tid, user["id"])
        jid = schedule_job(conn, user["id"], "task_reminder", {"task_id": tid}, run_at, "once")
        conn.commit()
        return ok({"job_id": jid, "run_at": run_at}, status=201)
    finally:
        conn.close()


V3_ROUTES = [
    ("POST", "/api/v2/tasks/{id}/delegate", "delegate_task"),
    ("GET", "/api/v2/tasks/delegations", "list_delegations"),
    ("POST", "/api/v2/tasks/delegations/{id}/accept", "accept_delegation"),
    ("POST", "/api/v2/tasks/delegations/{id}/decline", "decline_delegation"),
    ("PUT", "/api/v2/tasks/delegations/{id}", "set_delegation_status"),
    ("DELETE", "/api/v2/tasks/delegations/{id}", "delete_delegation"),
    ("GET", "/api/v2/tasks/guides", "list_guides"),
    ("POST", "/api/v2/tasks/guides", "create_guide"),
    ("GET", "/api/v2/tasks/guides/{id}", "get_guide"),
    ("POST", "/api/v2/tasks/guides/{id}/steps", "add_guide_step"),
    ("DELETE", "/api/v2/tasks/guides/{id}", "delete_guide"),
    ("POST", "/api/v2/tasks/guides/{id}/step-reminder", "guide_step_reminder"),
    ("GET", "/api/v2/tasks/goals", "list_goals"),
    ("POST", "/api/v2/tasks/goals", "create_goal"),
    ("GET", "/api/v2/tasks/goals/{id}", "get_goal"),
    ("POST", "/api/v2/tasks/goals/{id}/progress", "goal_progress"),
    ("DELETE", "/api/v2/tasks/goals/{id}", "delete_goal"),
    ("POST", "/api/v2/tasks/voice-notes", "create_voice_note"),
    ("GET", "/api/v2/tasks/voice-notes", "list_voice_notes"),
    ("GET", "/api/v2/tasks/voice-notes/{id}", "get_voice_note"),
    ("POST", "/api/v2/tasks/voice-notes/{id}/to-tasks", "voice_note_to_tasks"),
    ("POST", "/api/v2/tasks/notes", "create_note"),
    ("GET", "/api/v2/tasks/notes", "list_notes"),
    ("PUT", "/api/v2/tasks/notes/{id}", "update_note"),
    ("PATCH", "/api/v2/tasks/notes/{id}", "update_note"),
    ("POST", "/api/v2/tasks/notes/{id}/to-tasks", "note_to_tasks"),
    ("DELETE", "/api/v2/tasks/notes/{id}", "delete_note"),
    ("POST", "/api/v2/tasks/replan", "replan_day"),
    ("GET", "/api/v2/tasks/replans", "list_replans"),
    ("POST", "/api/v2/tasks/replans/{id}/undo", "undo_replan"),
    ("POST", "/api/v2/tasks/{id}/schedule-reminder", "schedule_task_reminder"),
]
ROUTES[:] = V3_ROUTES + ROUTES


# ---------------- v3 scheduled actions ----------------

def _sched_task_reminder(conn, user, payload):
    tid = clean_int(payload.get("task_id"), "task_id", minimum=1)
    uid = user["id"] if isinstance(user, dict) else user
    row = conn.execute("SELECT * FROM tasks WHERE id=?", (tid,)).fetchone()
    if row is None:
        raise LookupError("task not found")
    row = dict(row)
    if row["user_id"] != uid:
        raise PermissionError("not yours")
    rid = _insert_reminder(conn, uid, "Task due: %s" % row["title"], row.get("due_date"))
    return {"reminder_id": rid, "task_id": tid}


def _sched_guide_step(conn, user, payload):
    uid = user["id"] if isinstance(user, dict) else user
    step_no = clean_int(payload.get("step_no"), "step_no", minimum=1)
    text = clean_str(payload.get("text"), 1000, required=True, name="text")
    rid = _insert_reminder(conn, uid, "Next step (%d): %s" % (step_no, text), None)
    return {"reminder_id": rid, "step_no": step_no}


def _sched_goal_milestone(conn, user, payload):
    gid = clean_int(payload.get("goal_id"), "goal_id", minimum=1)
    uid = user["id"] if isinstance(user, dict) else user
    row = conn.execute("SELECT * FROM task_goals WHERE id=?", (gid,)).fetchone()
    if row is None:
        raise LookupError("goal not found")
    row = dict(row)
    if row["user_id"] != uid:
        raise PermissionError("not yours")
    rid = _insert_reminder(conn, uid,
                           "Goal check-in: %s — %s/%s %s so far" % (
                               row["title"], row["current_value"], row["target_value"], row["unit"] or ""),
                           None)
    return {"reminder_id": rid, "goal_id": gid}


def _sched_task_list_reminder(conn, user, payload):
    """Daily list reminder (075): creates a local reminder row for the
    list — never sends anything."""
    uid = user["id"] if isinstance(user, dict) else user
    lid = clean_int(payload.get("list_id"), "list_id", minimum=1)
    row = conn.execute("SELECT * FROM task_lists WHERE id=?", (lid,)).fetchone()
    if row is None:
        raise LookupError("list not found")
    row = dict(row)
    if row["user_id"] != uid:
        raise PermissionError("not yours")
    rid = _insert_reminder(conn, uid, "Reading reminder: %s" % row["name"], None)
    return {"reminder_id": rid, "list_id": lid}


SCHEDULED_ACTIONS = {
    "task_reminder": _sched_task_reminder,
    "guide_step_reminder": _sched_guide_step,
    "goal_milestone_reminder": _sched_goal_milestone,
    "task_list_reminder": _sched_task_list_reminder,
}


# ---------------- v3 AI intents ----------------

def ai_goal_create(conn, user_id, message, lang):
    bn = lang == "bn"
    m = re.search(r"(\d+(?:\.\d+)?)\s*([A-Za-z\u0980-\u09FF]{0,20})", message)
    title = message
    for pat in [r"(?i)\b(set|create|new)\s+(a\s+)?goal\b", r"লক্ষ্য\s*(ঠিক করো|বানাও|যোগ করো)?"]:
        title = re.sub(pat, "", title).strip(" :,-")
    title = re.sub(r"\d+(?:\.\d+)?", "", title).strip(" ,-")
    if not title:
        return {"intent": "goal_create",
                "reply": "কী লক্ষ্য ঠিক করব? যেমন: 'goal: ১০টি বই পড়া, target 10 books by 2026-12-31'।" if bn
                         else "What goal should I set? E.g. 'goal: read 10 books, target 10 by 2026-12-31'.",
                "sources": [], "preview": None}
    target = float(m.group(1)) if m else 1
    unit = (m.group(2) or "").strip() if m else ""
    dm = re.search(r"(\d{4}-\d{2}-\d{2})", message)
    payload = {"title": title[:200], "target_value": target, "unit": unit,
               "target_date": dm.group(1) if dm else None}
    summary = ("লক্ষ্য: %s — %s %s" % (title[:120], target, unit)) if bn else \
              ("Goal: %s — %s %s" % (title[:120], target, unit))
    return {"intent": "goal_create",
            "reply": ("এই লক্ষ্যটি ঠিক করব?\n“%s” — লক্ষ্য %s %s%s\nমাসিক মাইলফলকে ভাগ করে ট্র্যাক করা হবে। অনুমোদন দিলে চালু হবে।"
                      % (title[:120], target, unit, (", %s পর্যন্ত" % dm.group(1)) if dm else "")) if bn
                     else ("Shall I set this goal?\n“%s” — target %s %s%s\nIt will be split into monthly milestones and tracked. It starts once you approve."
                           % (title[:120], target, unit, (", by %s" % dm.group(1)) if dm else "")),
            "sources": [],
            "preview": {"kind": "goal_create", "summary": summary, "payload": payload}}


def ai_replan_day(conn, user_id, message, lang):
    bn = lang == "bn"
    title = message
    # Strip the FULL trigger phrases, longest first. The old alternation
    # tried "replan" first, so "replan today" left "today" behind and
    # "urgent task came up" left "came up:" behind.
    for pat in [r"(?i)\b(replan my day|replan today|urgent task came up|replan)\b",
                r"দিন\s*নতুন করে সাজাও", r"পরিকল্পনা বদলাও", r"জরুরি\s*কাজ\s*এসেছে"]:
        title = re.sub(pat, "", title).strip(" :,-")
    # A leading "urgent" / "জরুরি" (with optional colon/dash) is a
    # marker, not part of the title.
    title = re.sub(r"(?i)^\s*urgent\s*(task\s*)?[:\-–]?\s*", "", title).strip()
    title = re.sub(r"^\s*জরুরি\s*[:\-–]?\s*", "", title).strip()
    if not title:
        return {"intent": "replan_day",
                "reply": "কোন জরুরি কাজটি এসেছে? যেমন: 'replan today urgent: hospital visit'।" if bn
                         else "What urgent task came up? E.g. 'replan today urgent: hospital visit'.",
                "sources": [], "preview": None}
    today = date.today().isoformat()
    n = conn.execute("SELECT COUNT(*) FROM task_replans WHERE user_id=? AND replan_date=?",
                     (user_id, today)).fetchone()[0]
    if n >= 2:
        return {"intent": "replan_day",
                "reply": "আজ ইতিমধ্যে ২ বার পরিকল্পনা বদলানো হয়েছে (দৈনিক সীমা ২)। আগামীকাল আবার চেষ্টা করুন।" if bn
                         else "You already replanned twice today (daily limit: 2). Try again tomorrow.",
                "sources": [], "preview": None}
    open_tasks = conn.execute(
        "SELECT * FROM tasks WHERE user_id=? AND status IN ('todo','doing')"
        " AND (due_date IS NULL OR due_date<=?) ORDER BY"
        " CASE priority WHEN 'low' THEN 0 WHEN 'medium' THEN 1 ELSE 2 END, due_date",
        (user_id, today)).fetchall()
    move = [dict(t) for t in open_tasks if t["priority"] in ("low", "medium")][:5]
    payload = {"urgent_title": title[:200], "urgent_due_date": today,
               "move_task_ids": [t["id"] for t in move]}
    summary = ("আজকের পরিকল্পনা বদল: জরুরি '%s' প্রথমে, %dটি কাজ আগামীকাল সরবে"
               % (title[:80], len(move))) if bn else \
              ("Replan today: urgent '%s' first, %d task(s) move to tomorrow"
               % (title[:80], len(move)))
    return {"intent": "replan_day",
            "reply": ("এই নতুন পরিকল্পনাটি কার্যকর করব?\nজরুরি: “%s”\nআগামীকাল সরবে: %s\nঅনুমোদন দিলে তবেই বদল হবে।"
                      % (title[:120], ", ".join(t["title"] for t in move) or "—")) if bn
                     else ("Shall I apply this new plan?\nUrgent: “%s”\nMoves to tomorrow: %s\nIt applies only after you approve."
                           % (title[:120], ", ".join(t["title"] for t in move) or "—")),
            "sources": [],
            "preview": {"kind": "day_replan", "summary": summary, "payload": payload}}


V3_AI_INTENTS = [
    {"name": "goal_create", "bn": ["লক্ষ্য ঠিক", "গোল বানাও", "লক্ষ্য বানাও"],
     "en": ["set a goal", "create a goal", "new goal"], "fn": "ai_goal_create"},
    {"name": "replan_day", "bn": ["দিন নতুন করে সাজাও", "পরিকল্পনা বদলাও", "জরুরি কাজ এসেছে"],
     "en": ["replan today", "replan my day", "urgent task came up"], "fn": "ai_replan_day"},
]
def execute_goal_create(conn, user, payload):
    from modules._common import clean_float as _cf
    title = clean_str(payload.get("title"), 200, required=True, name="title")
    target = _cf(payload.get("target_value"), "target_value", minimum=0.01, maximum=1e12)
    unit = clean_str(payload.get("unit"), 50, name="unit")
    target_date = clean_date(payload.get("target_date"), name="target_date")
    cur = conn.execute(
        "INSERT INTO task_goals (user_id, title, target_value, unit, target_date)"
        " VALUES (?, ?, ?, ?, ?)", (user["id"], title, target, unit, target_date))
    gid = cur.lastrowid
    _split_milestones(conn, user["id"], gid, title, target, target_date)
    row = conn.execute("SELECT * FROM task_goals WHERE id=?", (gid,)).fetchone()
    return {"goal": _goal_dict(conn, dict(row))}


def execute_day_replan(conn, user, payload):
    urgent_title = clean_str(payload.get("urgent_title"), 200, required=True, name="urgent_title")
    plan_date = clean_date(payload.get("date"), name="date") or date.today().isoformat()
    urgent_due = clean_date(payload.get("urgent_due_date"), name="urgent_due_date") or plan_date
    move_ids = payload.get("move_task_ids") or []
    if not isinstance(move_ids, list):
        raise ValueError("move_task_ids must be a list")
    _ensure_all_cols(conn)
    n = conn.execute("SELECT COUNT(*) FROM task_replans WHERE user_id=? AND replan_date=?",
                     (user["id"], plan_date)).fetchone()[0]
    if n >= 2:
        raise ValueError("daily replan limit (2) already reached for %s" % plan_date)
    next_day = (date.fromisoformat(plan_date) + _td(days=1)).isoformat()
    moved = 0
    moved_list = []
    for tid in move_ids:
        tid = clean_int(tid, "task_id", minimum=1)
        old = dict(own_row(conn, "tasks", tid, user["id"]))
        # Only the due date changes: the task keeps its priority (and
        # notes). moved_by_replan marks it so the deadline boost in
        # _task_dict does not promote it to high just for being due
        # tomorrow (073 moved-keeps-priority).
        conn.execute("UPDATE tasks SET due_date=?, moved_by_replan=1 WHERE id=?", (next_day, tid))
        moved_list.append({"id": tid, "old_due": old.get("due_date")})
        moved += 1
    cur = conn.execute(
        "INSERT INTO tasks (user_id, title, priority, due_date, status, recurrence)"
        " VALUES (?, ?, 'high', ?, 'todo', 'none')",
        (user["id"], urgent_title, urgent_due))
    urgent_id = cur.lastrowid
    conn.execute("INSERT INTO task_replans (user_id, replan_date, urgent_title, moved_count, moved_json, urgent_task_id)"
                 " VALUES (?, ?, ?, ?, ?, ?)",
                 (user["id"], plan_date, urgent_title, moved, _json.dumps(moved_list), urgent_id))
    return {"urgent_task_id": urgent_id, "moved": moved, "date": plan_date}


def undo_replan(h, user, body, query, params):
    """POST /tasks/replans/{id}/undo — restore the moved tasks' due
    dates, delete the urgent task the replan created, mark undone."""
    rid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        row = dict(own_row(conn, "task_replans", rid, user["id"]))
        if row.get("undone"):
            raise ValueError("this replan was already undone")
        moved = []
        try:
            moved = _json.loads(row.get("moved_json") or "[]")
        except ValueError:
            moved = []
        restored = 0
        for m in moved:
            if not isinstance(m, dict):
                continue
            try:
                tid = clean_int(m.get("id"), "task_id", minimum=1)
            except ValueError:
                continue
            conn.execute("UPDATE tasks SET due_date=?, moved_by_replan=0 WHERE id=? AND user_id=?",
                         (m.get("old_due"), tid, user["id"]))
            restored += 1
        if row.get("urgent_task_id"):
            conn.execute("DELETE FROM tasks WHERE id=? AND user_id=?",
                         (row["urgent_task_id"], user["id"]))
        conn.execute("UPDATE task_replans SET undone=1 WHERE id=?", (rid,))
        conn.commit()
        return ok({"undone": True, "replan_id": rid, "restored": restored})
    finally:
        conn.close()


def execute_task_delegate(conn, user, payload):
    tid = clean_int(payload.get("task_id"), "task_id", minimum=1)
    name = clean_str(payload.get("assignee_name"), 100, required=True, name="assignee_name")
    app_uid = None
    if payload.get("assignee_user_id") is not None:
        app_uid = clean_int(payload.get("assignee_user_id"), "assignee_user_id", minimum=1)
        r = conn.execute("SELECT id FROM users WHERE id=?", (app_uid,)).fetchone()
        if r is None:
            raise ValueError("assignee_user_id not found")
    own_row(conn, "tasks", tid, user["id"])
    cur = conn.execute(
        "INSERT INTO task_delegations (user_id, task_id, assignee_name, assignee_user_id)"
        " VALUES (?, ?, ?, ?)", (user["id"], tid, name, app_uid))
    row = conn.execute("SELECT * FROM task_delegations WHERE id=?", (cur.lastrowid,)).fetchone()
    return {"delegation": dict(row)}


# v3 preview executors are wired after the original PREVIEW_EXECUTORS below


# ---------------- AI intents ----------------

def _strip_task_title(message):
    title = message
    for pat in [r"(?i)\b(add|new|create)\s+(a\s+)?task\b", r"কাজ\s*যোগ\s*করো?",
                r"টাস্ক\s*যোগ\s*করো?", r"কাজটি\s*যোগ\s*করো?"]:
        title = re.sub(pat, "", title).strip(" :,-")
    return title.strip()


def ai_task_create(conn, user_id, message, lang):
    title = _strip_task_title(message)
    if not title:
        return None
    due = None
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", message)
    if m:
        try:
            date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            due = m.group(0)
            title = title.replace(m.group(0), "").strip(" ,-")
        except ValueError:
            pass
    low = message.lower()
    priority = "high" if ("urgent" in low or "জরুরি" in message) else "medium"
    payload = {"title": title[:200], "priority": priority}
    if due:
        payload["due_date"] = due
    summary = _t("কাজ: %s" % title[:120], "Task: %s" % title[:120], lang)
    return {"intent": "task_create",
            "reply": _t("এই কাজটি যোগ করব?\n“%s” (অগ্রাধিকার: %s%s)\nঅনুমোদন দিলে তালিকায় যোগ হবে।"
                       % (title[:120], priority, ", %s" % due if due else ""),
                       "Shall I add this task?\n“%s” (priority: %s%s)\nIt will be added once you approve."
                       % (title[:120], priority, ", due %s" % due if due else ""), lang),
            "sources": [],
            "preview": {"kind": "task_create", "summary": summary, "payload": payload}}


def ai_habit_checkin(conn, user_id, message, lang):
    rows = conn.execute("SELECT * FROM habits WHERE user_id=?", (user_id,)).fetchall()
    if not rows:
        return {"intent": "habit_checkin",
                "reply": _t("আপনার এখনো কোনো অভ্যাস যোগ করা হয়নি। প্রথমে Tasks পাতায় গিয়ে একটি অভ্যাস যোগ করুন।",
                            "You have no habits yet. Add one first on the Tasks page.", lang),
                "sources": [], "preview": None}
    low = message.lower()
    match = None
    for r in rows:
        if r["name"].lower() in low:
            match = r
            break
    if match is None:
        names = ", ".join(r["name"] for r in rows)
        return {"intent": "habit_checkin",
                "reply": _t("কোন অভ্যাসটি চেক-ইন করব? আপনার অভ্যাস: %s। নামসহ লিখুন, যেমন “%s চেক-ইন করো”।"
                           % (names, rows[0]["name"]),
                           "Which habit should I check in? Your habits: %s. Write it with the name, e.g. “check in %s”."
                           % (names, rows[0]["name"]), lang),
                "sources": [], "preview": None}
    today = date.today().isoformat()
    payload = {"habit_id": match["id"], "date": today}
    summary = _t("অভ্যাস চেক-ইন: %s (%s)" % (match["name"], today),
                 "Habit check-in: %s (%s)" % (match["name"], today), lang)
    return {"intent": "habit_checkin",
            "reply": _t("“%s” অভ্যাসটি আজ (%s) চেক-ইন করব?\nঅনুমোদন দিলে স্ট্রিক আপডেট হবে।"
                       % (match["name"], today),
                       "Shall I check in the “%s” habit for today (%s)?\nYour streak updates once you approve."
                       % (match["name"], today), lang),
            "sources": [],
            "preview": {"kind": "habit_checkin", "summary": summary, "payload": payload}}


AI_INTENTS = [
    {"name": "task_create", "bn": ["কাজ যোগ", "টাস্ক যোগ", "কাজটি যোগ"],
     "en": ["add task", "new task", "create task"], "fn": "ai_task_create"},
    {"name": "habit_checkin", "bn": ["অভ্যাস চেক", "হ্যাবিট চেক", "অভ্যাস করেছি"],
     "en": ["habit check", "habit done", "mark habit done"], "fn": "ai_habit_checkin"},
]


def execute_task_create(conn, user, payload):
    title = clean_str(payload.get("title"), 200, required=True, name="title")
    priority = clean_enum(payload.get("priority"), PRIORITIES, name="priority", default="medium")
    due = clean_date(payload.get("due_date"), name="due_date") if payload.get("due_date") else None
    list_id = payload.get("list_id")
    if list_id is not None:
        own_row(conn, "task_lists", clean_int(list_id, "list_id"), user["id"])
    cur = conn.execute(
        "INSERT INTO tasks (user_id, list_id, title, priority, due_date, status, recurrence)"
        " VALUES (?, ?, ?, ?, ?, 'todo', 'none')",
        (user["id"], list_id, title, priority, due))
    row = conn.execute("SELECT * FROM tasks WHERE id=?", (cur.lastrowid,)).fetchone()
    return {"task": dict(row)}


def execute_habit_checkin(conn, user, payload):
    hid = clean_int(payload.get("habit_id"), "habit_id")
    cdate = clean_date(payload.get("date"), name="date") or date.today().isoformat()
    if cdate > date.today().isoformat():
        raise ValueError("check-in date cannot be in the future")
    own_row(conn, "habits", hid, user["id"])
    conn.execute("INSERT OR IGNORE INTO habit_checkins (user_id, habit_id, check_date) VALUES (?, ?, ?)",
                 (user["id"], hid, cdate))
    return {"habit_id": hid, "date": cdate, "checked": True}


PREVIEW_EXECUTORS = {"task_create": execute_task_create,
                     "habit_checkin": execute_habit_checkin}
PREVIEW_EXECUTORS.update({"goal_create": execute_goal_create,
                          "day_replan": execute_day_replan,
                          "task_delegate": execute_task_delegate})
AI_INTENTS.extend(V3_AI_INTENTS)


# ---------------- Fix round 2 (2026-12-01): features 056, 067 ----------------
# 056 Big Project Breakdown: rule-based breakdown from hand-written local
# templates (no AI, no external service). An unknown topic gets a GENERIC
# plan that is labelled generic — never a fake specific plan.
# 067 Morning & Night Routine Builder: a routine entity (morning/night)
# with an ordered list of timed habit steps; the schedule is always
# returned sorted by time with end times computed from durations.

F2_TABLES = [
    """CREATE TABLE IF NOT EXISTS task_routines (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL,
        kind TEXT NOT NULL DEFAULT 'morning',
        anchor_time TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS task_routine_steps (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        routine_id INTEGER NOT NULL REFERENCES task_routines(id) ON DELETE CASCADE,
        step_no INTEGER NOT NULL DEFAULT 1,
        name TEXT NOT NULL,
        time TEXT NOT NULL,
        minutes INTEGER NOT NULL DEFAULT 15,
        habit_id INTEGER REFERENCES habits(id) ON DELETE SET NULL,
        reminder TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]
TABLES.extend(F2_TABLES)

ROUTINE_KINDS = ["morning", "night"]


# ---------------- 056: project breakdown templates ----------------

# Each template: hand-written phases, each with 2-4 concrete tasks.
# keywords are matched (case-insensitive, EN + BN) against the project
# title + goal. The best-scoring template wins; a tie goes to the
# template listed first; no keyword hit at all -> generic fallback.
BREAKDOWN_TEMPLATES = [
    {
        "key": "website",
        "name_en": "Build a small website",
        "name_bn": "ছোট ওয়েবসাইট বানানো",
        "keywords": ["website", "ওয়েবসাইট", "web site", "web page", "webpage",
                     "shop website", "online shop", "landing page", "web app"],
        "phases": [
            {"name": "Plan",
             "tasks": ["Decide the purpose of the website and list its pages",
                       "Write down the text for each page",
                       "List the photos, prices and contact details you need"]},
            {"name": "Design",
             "tasks": ["Choose colours and a simple layout",
                       "Make a sketch of the homepage",
                       "Pick a domain name"]},
            {"name": "Build",
             "tasks": ["Create the homepage and the other pages",
                       "Add the products or content",
                       "Make sure it works well on a phone screen"]},
            {"name": "Launch",
             "tasks": ["Test every link and button",
                       "Ask one friend to try it and write down the problems",
                       "Publish the website and share the link"]},
        ],
    },
    {
        "key": "move_house",
        "name_en": "Move house",
        "name_bn": "বাসা বদল",
        "keywords": ["move house", "moving house", "বাসা বদল", "বাসা বদলানো",
                     "shift house", "shift flat", "relocate", "house shifting",
                     "move to a new house", "move to a new flat", "বাসা বদলি"],
        "phases": [
            {"name": "Plan the move",
             "tasks": ["Fix the moving date",
                       "Book a moving van or truck",
                       "Tell the landlord and the utility offices"]},
            {"name": "Sort and pack",
             "tasks": ["Throw away or give away things you do not need",
                       "Pack one room at a time and label each box",
                       "Keep important papers and chargers in one bag"]},
            {"name": "Moving day",
             "tasks": ["Load the heavy boxes first",
                       "Check every room before leaving",
                       "Hand over the keys"]},
            {"name": "Settle in",
             "tasks": ["Unpack the bedroom and kitchen first",
                       "Set up water, gas, electricity and internet",
                       "Register the new address where needed"]},
        ],
    },
    {
        "key": "exam",
        "name_en": "Prepare for an exam",
        "name_bn": "পরীক্ষার প্রস্তুতি",
        "keywords": ["exam", "পরীক্ষা", "hsc", "ssc", "admission test",
                     "ভর্তি পরীক্ষা", "test preparation", "study for exam",
                     "board exam", "final exam"],
        "phases": [
            {"name": "Plan",
             "tasks": ["Write down the exam date and the syllabus",
                       "Count the days left and divide the chapters",
                       "Fix your daily study hours"]},
            {"name": "Study",
             "tasks": ["Read one chapter and write short notes",
                       "Solve the examples in the chapter",
                       "Mark the parts you do not understand"]},
            {"name": "Practise",
             "tasks": ["Solve past questions under time",
                       "Check your answers and note the mistakes",
                       "Practise the weak topics again"]},
            {"name": "Revise",
             "tasks": ["Revise all your notes in the last week",
                       "Do a full mock test",
                       "Sleep well the night before the exam"]},
        ],
    },
    {
        "key": "event",
        "name_en": "Organise an event",
        "name_bn": "অনুষ্ঠান আয়োজন",
        "keywords": ["event", "wedding", "বিয়ে", "birthday", "জন্মদিন",
                     "party", "অনুষ্ঠান", "programme", "program", "ceremony",
                     "organise an event", "organize an event", "reception"],
        "phases": [
            {"name": "Plan",
             "tasks": ["Fix the date, place and guest list",
                       "Set the budget",
                       "Make a checklist of everything needed"]},
            {"name": "Book",
             "tasks": ["Book the venue",
                       "Book food / catering",
                       "Book photos or video if needed"]},
            {"name": "Prepare",
             "tasks": ["Send invitations to the guests",
                       "Buy decorations and supplies",
                       "Confirm every booking one week before"]},
            {"name": "On the day",
             "tasks": ["Set up the venue early",
                       "Welcome the guests and manage the schedule",
                       "Take photos and enjoy the event"]},
            {"name": "After",
             "tasks": ["Return the borrowed items",
                       "Thank the helpers",
                       "Settle the final bills"]},
        ],
    },
    {
        "key": "business",
        "name_en": "Start a small shop / business",
        "name_bn": "ছোট ব্যবসা শুরু",
        "keywords": ["shop", "business", "ব্যবসা", "দোকান", "start a shop",
                     "open a shop", "small business", "startup", "উদ্যোগ",
                     "start a business", "open a business"],
        "phases": [
            {"name": "Idea and plan",
             "tasks": ["Decide what to sell and to whom",
                       "Write a simple one-page plan",
                       "Work out the starting cost"]},
            {"name": "Set up",
             "tasks": ["Find a place / shop space",
                       "Register the business if needed",
                       "Open a separate money account or cash box"]},
            {"name": "Stock",
             "tasks": ["Find suppliers and compare prices",
                       "Buy the first stock",
                       "Set your selling prices"]},
            {"name": "Open",
             "tasks": ["Put up a sign and arrange the shop",
                       "Tell friends and neighbours",
                       "Open on a fixed day and keep regular hours"]},
            {"name": "Grow",
             "tasks": ["Track daily sales and costs",
                       "Ask customers what they want",
                       "Add the best-selling items first"]},
        ],
    },
    {
        "key": "learn_skill",
        "name_en": "Learn a skill",
        "name_bn": "দক্ষতা শেখা",
        "keywords": ["learn a skill", "learn english", "learn coding",
                     "learn guitar", "learn programming", "learn to draw",
                     "learn drawing", "new skill", "শিখতে চাই", "শেখা",
                     "practice english", "learn driving"],
        "phases": [
            {"name": "Start",
             "tasks": ["Choose one skill and a clear goal",
                       "Find a free book or video course",
                       "Fix a daily practice time"]},
            {"name": "Basics",
             "tasks": ["Learn the basic rules or words",
                       "Practise 20 minutes every day",
                       "Write down what you learn"]},
            {"name": "Practise",
             "tasks": ["Do small exercises every day",
                       "Find someone to practise with",
                       "Keep a list of mistakes and fix them"]},
            {"name": "Use it",
             "tasks": ["Make a small real project with the skill",
                       "Show it to someone and ask for feedback",
                       "Practise the weak parts again"]},
        ],
    },
    {
        "key": "trip",
        "name_en": "Plan a trip",
        "name_bn": "ভ্রমণ পরিকল্পনা",
        "keywords": ["trip", "tour", "ভ্রমণ", "travel", "holiday", "vacation",
                     "ঘুরতে", "picnic", "পিকনিক", "plan a trip", "go on a trip"],
        "phases": [
            {"name": "Plan",
             "tasks": ["Choose the place and the dates",
                       "Check the weather and travel time",
                       "Set the budget"]},
            {"name": "Book",
             "tasks": ["Book transport (bus / train / ticket)",
                       "Book a place to stay",
                       "Keep tickets and bookings in one place"]},
            {"name": "Pack",
             "tasks": ["Make a packing list",
                       "Pack clothes, medicine and chargers",
                       "Carry cash and ID"]},
            {"name": "Travel",
             "tasks": ["Leave early and keep tickets ready",
                       "Note the hotel address and phone number",
                       "Enjoy the trip and take photos"]},
        ],
    },
]

GENERIC_BREAKDOWN = {
    "key": "generic",
    "name_en": "Generic project plan",
    "name_bn": "সাধারণ পরিকল্পনা",
    "phases": [
        {"name": "Plan",
         "tasks": ["Write down what 'done' looks like for this project",
                   "Break the work into small steps",
                   "Decide what to do first"]},
        {"name": "Do the work",
         "tasks": ["Work on the first step",
                   "Ask for help when you get stuck",
                   "Keep notes of your progress"]},
        {"name": "Finish",
         "tasks": ["Check the result against your plan",
                   "Fix the remaining problems",
                   "Mark the project done"]},
    ],
}


def _match_breakdown_template(text):
    """Best-scoring template for `text` (title + goal), or None."""
    low = (text or "").lower()
    best, best_score = None, 0
    for tpl in BREAKDOWN_TEMPLATES:
        score = sum(1 for kw in tpl["keywords"] if kw.lower() in low)
        if score > best_score:
            best, best_score = tpl, score
    return best


def breakdown_project(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    goal = clean_str(body.get("goal"), 1000, name="goal")
    create = body.get("create_tasks")
    if create is not None and not isinstance(create, bool):
        raise ValueError("create_tasks must be true or false")
    # (056) Two levels of detail. The full template plan has 12-15 steps;
    # the sub-feature promises 5-10 steps, so detail="quick" returns the
    # condensed plan: every phase kept, first 2 steps of each — 4-phase
    # templates -> 8 steps, 5-phase -> 10, generic (3 phases) -> 6.
    detail = clean_str(body.get("detail"), 20, name="detail") or "full"
    if detail not in ("full", "quick"):
        raise ValueError("detail must be 'full' or 'quick'")
    start_s = clean_date(body.get("start_date"), name="start_date") or date.today().isoformat()
    end_s = clean_date(body.get("end_date"), name="end_date") or \
        (date.today() + timedelta(days=28)).isoformat()
    start_d = date.fromisoformat(start_s)
    end_d = date.fromisoformat(end_s)
    if end_d <= start_d:
        end_d = start_d + timedelta(days=28)
        end_s = end_d.isoformat()
    assignee = clean_str(body.get("assignee"), 100, name="assignee") or user.get("name") or "me"
    tpl = _match_breakdown_template(title + " " + goal)
    generic = tpl is None
    if generic:
        tpl = GENERIC_BREAKDOWN
    phases = [{"name": p["name"], "tasks": list(p["tasks"])} for p in tpl["phases"]]
    if detail == "quick":
        phases = [{"name": p["name"], "tasks": p["tasks"][:2]} for p in phases]
    total = sum(len(p["tasks"]) for p in phases)
    # Timeline: the window split evenly across phases; each step gets a
    # due date spread across the window, and an assignee.
    span = max(1, (end_d - start_d).days)
    timeline = []
    step_due = []
    for pi, ph in enumerate(phases):
        p_start = start_d + timedelta(days=span * pi // len(phases))
        p_end = start_d + timedelta(days=span * (pi + 1) // len(phases))
        timeline.append({"phase": ph["name"], "start_date": p_start.isoformat(),
                         "end_date": p_end.isoformat()})
        for _t in ph["tasks"]:
            step_due.append(p_end.isoformat())
    payload = {"title": title, "goal": goal, "template": tpl["key"],
               "template_name": tpl["name_en"],
               "template_name_bn": tpl["name_bn"],
               "generic": generic, "phases": phases, "total_tasks": total,
               "detail": detail,
               "start_date": start_s, "end_date": end_s, "timeline": timeline,
               "assignee": assignee}
    if generic:
        payload["note_en"] = ("No matching template for this project, so this is a "
                              "GENERIC plan — general steps, not specific to your project. "
                              "Edit the steps to fit your project.")
        payload["note_bn"] = ("এই প্রকল্পের জন্য কোনো নির্দিষ্ট ছক মেলেনি, তাই এটি একটি "
                              "সাধারণ (generic) পরিকল্পনা — আপনার প্রকল্প অনুযায়ী ধাপগুলো বদলে নিন।")
    else:
        payload["note_en"] = ("Plan generated from the local '%s' template — "
                              "phases and steps from a hand-written checklist. %s"
                              % (tpl["name_en"],
                                 "Quick version: the first 2 steps of each phase (5-10 steps in total)."
                                 if detail == "quick" else ""))
        payload["note_bn"] = ("স্থানীয় '%s' ছক থেকে পরিকল্পনা তৈরি হয়েছে।" % tpl["name_bn"])
    if create:
        conn = db.get_conn()
        try:
            _ensure_all_cols(conn)
            cur = conn.execute(
                "INSERT INTO tasks (user_id, title, notes, priority, due_date, status, recurrence, assignee)"
                " VALUES (?, ?, ?, 'medium', ?, 'todo', 'none', ?)",
                (user["id"], title,
                 "Project breakdown — template: %s%s" % (
                     tpl["name_en"], " (generic plan)" if generic else ""),
                 end_s, assignee))
            parent_id = cur.lastrowid
            made = []
            si = 0
            for ph in phases:
                for t in ph["tasks"]:
                    c2 = conn.execute(
                        "INSERT INTO tasks (user_id, parent_id, title, notes, priority, due_date, status, recurrence, assignee)"
                        " VALUES (?, ?, ?, ?, 'medium', ?, 'todo', 'none', ?)",
                        (user["id"], parent_id, t,
                         "Phase: %s — from breakdown of '%s'" % (ph["name"], title[:120]),
                         step_due[si], assignee))
                    made.append(c2.lastrowid)
                    si += 1
            conn.commit()
            payload["created"] = {"parent_task_id": parent_id,
                                  "subtask_ids": made,
                                  "created_count": len(made)}
        finally:
            conn.close()
    return ok(payload, status=201 if create else 200)


# ---------------- 067: routines ----------------

def _add_minutes(hhmm, minutes):
    h, m = int(hhmm[:2]), int(hhmm[3:5])
    total = (h * 60 + m + minutes) % (24 * 60)
    return "%02d:%02d" % (total // 60, total % 60)


def _routine_dict(conn, user_id, row):
    d = dict(row)
    steps = conn.execute(
        "SELECT * FROM task_routine_steps WHERE user_id=? AND routine_id=?"
        " ORDER BY time, step_no, id",
        (user_id, d["id"])).fetchall()
    sched = []
    for s in steps:
        sd = dict(s)
        sd["end_time"] = _add_minutes(sd["time"], sd["minutes"])
        sched.append(sd)
    d["steps"] = sched
    d["schedule"] = sched
    d["total_minutes"] = sum(s["minutes"] for s in sched)
    d["step_count"] = len(sched)
    # Adherence + streak, from the check-ins of habits linked to steps.
    habit_ids = [s["habit_id"] for s in sched if s.get("habit_id")]
    d["weekly_adherence"] = 0
    d["adherence"] = 0
    d["streak"] = 0
    d["adherence_note"] = "No habit-linked steps in this routine."
    if habit_ids:
        ref = date.today()
        week_start = ref - timedelta(days=6)
        hits = 0
        possible = 0
        for hid in habit_ids:
            dates = {r["check_date"] for r in conn.execute(
                "SELECT check_date FROM habit_checkins WHERE user_id=? AND habit_id=?",
                (user_id, hid)).fetchall()}
            hits += sum(1 for i in range(7)
                        if (week_start + timedelta(days=i)).isoformat() in dates)
            possible += 7
            d["streak"] = max(d["streak"], _streak(dates, ref))
        d["weekly_adherence"] = round(100 * hits / possible) if possible else 0
        d["adherence"] = d["weekly_adherence"]
        d["adherence_note"] = ("Checked in %d of %d habit-days this week."
                                % (hits, possible))
    # Anchor time is the wake time (morning) or sleep time (night).
    if d["kind"] == "morning":
        d["wake_time"] = d.get("anchor_time")
        d["sleep_time"] = None
    else:
        d["wake_time"] = None
        d["sleep_time"] = d.get("anchor_time")
    return d


def _parse_routine_steps(conn, user_id, steps):
    """Validate a steps list from the request body. Returns a list of
    (name, time, minutes, habit_id, reminder) tuples, in the order given."""
    if not isinstance(steps, list):
        raise ValueError("steps must be a list")
    if len(steps) > 30:
        raise ValueError("a routine has at most 30 steps")
    out = []
    for s in steps:
        if not isinstance(s, dict):
            raise ValueError("each step must be an object")
        name = clean_str(s.get("name"), 200, required=True, name="step name")
        when = clean_hhmm(s.get("time"), name="step time")
        minutes = clean_int(s.get("minutes"), "step minutes", minimum=1, maximum=720, default=15)
        habit_id = None
        if s.get("habit_id") is not None:
            habit_id = clean_int(s.get("habit_id"), "habit_id", minimum=1)
            own_row(conn, "habits", habit_id, user_id)
        reminder = clean_str(s.get("reminder"), 500, name="reminder")
        out.append((name, when, minutes, habit_id, reminder))
    return out


def _anchor_from_body(body, kind, current=None):
    """Wake time (morning) / sleep time (night), or the generic
    anchor_time. Returns the HH:MM string or the current value."""
    val = body.get("anchor_time")
    if kind == "morning" and body.get("wake_time") is not None:
        val = body.get("wake_time")
    if kind == "night" and body.get("sleep_time") is not None:
        val = body.get("sleep_time")
    if val is None:
        return current
    return clean_hhmm(val, name="wake_time" if kind == "morning" else "sleep_time")


def create_routine(h, user, body, query, params):
    name = clean_str(body.get("name"), 100, required=True, name="name")
    kind = clean_enum(body.get("kind"), ROUTINE_KINDS, name="kind", default="morning")
    anchor = _anchor_from_body(body, kind)
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        steps = _parse_routine_steps(conn, user["id"], body.get("steps") or []) \
            if body.get("steps") is not None else []
        cur = conn.execute(
            "INSERT INTO task_routines (user_id, name, kind, anchor_time) VALUES (?, ?, ?, ?)",
            (user["id"], name, kind, anchor))
        rid = cur.lastrowid
        for i, (sname, when, minutes, habit_id, reminder) in enumerate(steps):
            conn.execute(
                "INSERT INTO task_routine_steps (user_id, routine_id, step_no, name, time, minutes, habit_id, reminder)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (user["id"], rid, i + 1, sname, when, minutes, habit_id, reminder))
        conn.commit()
        row = conn.execute("SELECT * FROM task_routines WHERE id=?", (rid,)).fetchone()
        return ok({"routine": _routine_dict(conn, user["id"], dict(row))}, status=201)
    finally:
        conn.close()


def list_routines(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM task_routines WHERE user_id=? ORDER BY kind, id",
            (user["id"],)).fetchall()
        return ok({"items": [_routine_dict(conn, user["id"], dict(r)) for r in rows]})
    finally:
        conn.close()


def get_routine(h, user, body, query, params):
    rid = clean_int(params.get("id"), "routine id", minimum=1)
    conn = db.get_conn()
    try:
        row = own_row(conn, "task_routines", rid, user["id"])
        return ok({"routine": _routine_dict(conn, user["id"], row)})
    finally:
        conn.close()


def update_routine(h, user, body, query, params):
    rid = clean_int(params.get("id"), "routine id", minimum=1)
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        row = dict(own_row(conn, "task_routines", rid, user["id"]))
        fields = {}
        if body.get("name") is not None:
            fields["name"] = clean_str(body.get("name"), 100, required=True, name="name")
        kind = row["kind"]
        if body.get("kind") is not None:
            kind = clean_enum(body.get("kind"), ROUTINE_KINDS, name="kind")
            fields["kind"] = kind
        anchor = _anchor_from_body(body, kind, current=row.get("anchor_time"))
        if anchor != row.get("anchor_time"):
            fields["anchor_time"] = anchor
        steps = None
        if body.get("steps") is not None:
            steps = _parse_routine_steps(conn, user["id"], body.get("steps"))
        if fields:
            sets = ", ".join("%s=?" % k for k in fields)
            conn.execute("UPDATE task_routines SET %s WHERE id=?" % sets,
                         (*fields.values(), rid))
        if steps is not None:
            conn.execute("DELETE FROM task_routine_steps WHERE routine_id=? AND user_id=?",
                         (rid, user["id"]))
            for i, (sname, when, minutes, habit_id, reminder) in enumerate(steps):
                conn.execute(
                    "INSERT INTO task_routine_steps (user_id, routine_id, step_no, name, time, minutes, habit_id, reminder)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (user["id"], rid, i + 1, sname, when, minutes, habit_id, reminder))
        if not fields and steps is None:
            raise ValueError("nothing to update")
        conn.commit()
        row = conn.execute("SELECT * FROM task_routines WHERE id=?", (rid,)).fetchone()
        return ok({"routine": _routine_dict(conn, user["id"], dict(row))})
    finally:
        conn.close()


def delete_routine(h, user, body, query, params):
    rid = clean_int(params.get("id"), "routine id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "task_routines", rid, user["id"])
        conn.execute("DELETE FROM task_routine_steps WHERE routine_id=? AND user_id=?",
                     (rid, user["id"]))
        conn.execute("DELETE FROM task_routines WHERE id=?", (rid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


def add_routine_step(h, user, body, query, params):
    rid = clean_int(params.get("id"), "routine id", minimum=1)
    conn = db.get_conn()
    try:
        _ensure_all_cols(conn)
        own_row(conn, "task_routines", rid, user["id"])
        (sname, when, minutes, habit_id, reminder) = _parse_routine_steps(
            conn, user["id"], [{"name": body.get("name"), "time": body.get("time"),
                                "minutes": body.get("minutes"), "habit_id": body.get("habit_id"),
                                "reminder": body.get("reminder")}])[0]
        n = conn.execute("SELECT COUNT(*) FROM task_routine_steps WHERE routine_id=?",
                         (rid,)).fetchone()[0]
        if n >= 30:
            raise ValueError("a routine has at most 30 steps")
        cur = conn.execute(
            "INSERT INTO task_routine_steps (user_id, routine_id, step_no, name, time, minutes, habit_id, reminder)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], rid, n + 1, sname, when, minutes, habit_id, reminder))
        conn.commit()
        row = conn.execute("SELECT * FROM task_routine_steps WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"step": dict(row)}, status=201)
    finally:
        conn.close()


def delete_routine_step(h, user, body, query, params):
    rid = clean_int(params.get("id"), "routine id", minimum=1)
    sid = clean_int(params.get("step_id"), "step id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "task_routines", rid, user["id"])
        step = conn.execute(
            "SELECT * FROM task_routine_steps WHERE id=? AND routine_id=? AND user_id=?",
            (sid, rid, user["id"])).fetchone()
        if step is None:
            raise LookupError("step not found")
        conn.execute("DELETE FROM task_routine_steps WHERE id=?", (sid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


F2_ROUTES = [
    ("POST", "/api/v2/tasks/breakdown", "breakdown_project"),
    ("GET", "/api/v2/tasks/routines", "list_routines"),
    ("POST", "/api/v2/tasks/routines", "create_routine"),
    ("GET", "/api/v2/tasks/routines/{id}", "get_routine"),
    ("PUT", "/api/v2/tasks/routines/{id}", "update_routine"),
    ("DELETE", "/api/v2/tasks/routines/{id}", "delete_routine"),
    ("POST", "/api/v2/tasks/routines/{id}/steps", "add_routine_step"),
    ("DELETE", "/api/v2/tasks/routines/{id}/steps/{step_id}", "delete_routine_step"),
]
ROUTES[:] = F2_ROUTES + ROUTES
