"""Automation, integrations & control centre. Category 20, features
476-500 (v3).

v2: user rules (in-app run only), dashboard widgets, unified search,
backup/restore. No background daemon then.
v3: rules now execute through the v3 scheduler (schedule_job) -- a rule
with a daily / time-of-day trigger gets a scheduler job at creation, and
the scheduler only runs while the server is running; a rule whose action
would send/post creates an approval preview instead of sending. New:
Gmail auto-drafts from the user's own local mail (477 -- no Gmail API,
no external account), calendar conflict check + smart scheduling against
the local calendar (478), bKash/bank-style transaction classification +
anomaly flags on the user's own expenses (479 -- no bank API, no money
ever moves), social unified inbox (480), smart-home device registry
(481 -- local registry only, no real hardware), device sync log (482),
permissions manager (484), audit-log viewer (485), undo/rollback for
rules (486), approval queue with one-tap approve/reject (487, 494),
family shared access with roles (488), security alerts + anomaly scan
(490), own-app connections & webhooks (491 -- user-supplied URL only,
test delivery on tap), home-screen widget data + shortcuts (492),
scheduled reports (493), emergency mode (495 -- drafts the alert, never
sends by itself), bill payment drafts (497 -- never pays without
approval), location-based rules with haversine check-in (498), voice
command control centre lives in mod_voice (499), integration marketplace
catalogue (500 -- built-ins work, external ones need the user's own
account and are never faked as connected).
NOT built (Phase 3, honest): real Gmail/Google Calendar OAuth sync,
real bKash/bank auto-pay, real smart-home hardware control, real
WhatsApp/Facebook posting, native push notifications.
"""
import json
import math
import re
import secrets
import urllib.request
from datetime import datetime, timedelta

import db
from modules._common import (
    ok, err, clean_str, clean_int, clean_float, clean_enum, clean_date,
    page_params, own_row, audit_action, row_dicts, schedule_job,
    parse_sms_transaction, extract_due_date, suggest_expense_category,
    parse_iso_dt,
)

META = {
    "slug": "automation",
    "title_bn": "অটোমেশন ও কন্ট্রোল সেন্টার", "title_en": "Automation & Control Centre",
    "group_bn": "অটোমেশন", "group_en": "Automation",
    "icon": "⚙",
    "features": [476, 477, 478, 479, 480, 481, 482, 483, 484, 485, 486, 487,
                 488, 489, 490, 491, 492, 493, 494, 495, 496, 497, 498, 500],
}

TRIGGERS = ["time-of-day", "on-login", "daily", "location", "bill-due"]
ACTIONS = ["tasks_summary", "bills_due", "weather_note", "evening_briefing",
           "expense_summary", "followups_due", "draft_post", "security_scan"]
WIDGETS = ["tasks", "expenses", "reminders", "rules", "briefing", "safety", "govt"]
HOME_KINDS = ["light", "fan", "ac", "tv", "door", "other"]
FAMILY_ROLES = ["viewer", "editor", "child", "admin"]
BILL_METHODS = ["bkash", "nagad", "bank", "card", "cash", "other"]
REPORT_TYPES = ["expenses", "tasks", "health", "weekly"]
SHORTCUT_ACTIONS = ["briefing", "reminder", "search", "note", "rule"]
MARKETPLACE = [
    {"key": "mail", "name_bn": "মেইল (ভেতরের)", "name_en": "Mail (built-in)",
     "status": "built-in", "desc_bn": "অ্যাপের ভেতরের মেইল — কাজ করে।", "desc_en": "In-app mail — works."},
    {"key": "calendar", "name_bn": "ক্যালেন্ডার (ভেতরের)", "name_en": "Calendar (built-in)",
     "status": "built-in", "desc_bn": "অ্যাপের ভেতরের ক্যালেন্ডার — কাজ করে।", "desc_en": "In-app calendar — works."},
    {"key": "finance", "name_bn": "হিসাব (ভেতরের)", "name_en": "Finance (built-in)",
     "status": "built-in", "desc_bn": "অ্যাপের ভেতরের খরচ/বিল — কাজ করে।", "desc_en": "In-app expenses/bills — work."},
    {"key": "tasks", "name_bn": "কাজ (ভেতরের)", "name_en": "Tasks (built-in)",
     "status": "built-in", "desc_bn": "অ্যাপের ভেতরের টাস্ক — কাজ করে।", "desc_en": "In-app tasks — work."},
    {"key": "gmail", "name_bn": "Gmail", "name_en": "Gmail",
     "status": "needs-your-account", "desc_bn": "আসল Gmail সংযোগ হয়নি — আপনার নিজের অ্যাকাউন্ট লাগবে, এখনো তৈরি হয়নি।",
     "desc_en": "Real Gmail is not connected — needs your own account; not built yet."},
    {"key": "google-calendar", "name_bn": "Google Calendar", "name_en": "Google Calendar",
     "status": "needs-your-account", "desc_bn": "আসল Google Calendar সিঙ্ক হয়নি — এখনো তৈরি হয়নি।",
     "desc_en": "Real Google Calendar sync is not built yet."},
    {"key": "bkash", "name_bn": "bKash", "name_en": "bKash",
     "status": "needs-your-account", "desc_bn": "আসল bKash সংযোগ হয়নি — কোনো টাকা পাঠানো হয় না।",
     "desc_en": "Real bKash is not connected — no money is ever sent."},
    {"key": "facebook", "name_bn": "Facebook", "name_en": "Facebook",
     "status": "needs-your-account", "desc_bn": "আসল Facebook পোস্ট হয় না — খসড়া শুধু এই অ্যাপে থাকে।",
     "desc_en": "Real Facebook posting is not connected — drafts stay in this app."},
    {"key": "whatsapp", "name_bn": "WhatsApp", "name_en": "WhatsApp",
     "status": "needs-your-account", "desc_bn": "শুধু আপনার নাম দেওয়া গ্রুপে — সংযোগ এখনো হয়নি।",
     "desc_en": "Only your named groups — connection not built yet."},
    {"key": "smart-home", "name_bn": "স্মার্ট হোম", "name_en": "Smart home",
     "status": "needs-your-account", "desc_bn": "আসল ডিভাইস নিয়ন্ত্রণ হয় না — শুধু রেজিস্ট্রি।",
     "desc_en": "Real devices are not controlled — registry only."},
]

TABLES = [
    """CREATE TABLE IF NOT EXISTS automation_rules (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL, trigger_type TEXT NOT NULL DEFAULT 'daily',
        time_of_day TEXT NOT NULL DEFAULT '07:00',
        action TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS automation_widgets (
        user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
        widgets TEXT NOT NULL DEFAULT '[]',
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS automation_runs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        rule_id INTEGER, output TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS automation_drafts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        kind TEXT NOT NULL DEFAULT 'mail',
        subject TEXT NOT NULL DEFAULT '', body TEXT NOT NULL DEFAULT '',
        to_name TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'draft',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS automation_bills (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL, amount REAL NOT NULL DEFAULT 0,
        due_day INTEGER NOT NULL DEFAULT 1, method TEXT NOT NULL DEFAULT 'other',
        paid INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS automation_home_devices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'light',
        room TEXT NOT NULL DEFAULT '', state TEXT NOT NULL DEFAULT 'off',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS automation_permissions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        scope TEXT NOT NULL, level TEXT NOT NULL DEFAULT 'read',
        granted INTEGER NOT NULL DEFAULT 0, expires_at TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS automation_undo (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        kind TEXT NOT NULL DEFAULT 'rule', ref_id INTEGER,
        snapshot TEXT NOT NULL DEFAULT '{}',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS automation_family (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        member_name TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'viewer',
        active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS automation_home_routines (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL, trigger TEXT NOT NULL DEFAULT 'arrive',
        remind_time TEXT NOT NULL DEFAULT '18:00',
        devices TEXT NOT NULL DEFAULT '[]', note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS automation_alerts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        kind TEXT NOT NULL, detail TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'open',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS automation_connections (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL, url TEXT NOT NULL DEFAULT '',
        events TEXT NOT NULL DEFAULT '[]', token TEXT NOT NULL DEFAULT '',
        enabled INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS automation_webhook_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        connection_id INTEGER, status TEXT NOT NULL DEFAULT '',
        detail TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS automation_shortcuts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        label TEXT NOT NULL, action TEXT NOT NULL, target TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS automation_reports (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        type TEXT NOT NULL DEFAULT 'weekly', repeat TEXT NOT NULL DEFAULT 'weekly',
        next_run TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS automation_generated_reports (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        report_id INTEGER, text TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS automation_places (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL, lat REAL NOT NULL, lon REAL NOT NULL,
        radius_m INTEGER NOT NULL DEFAULT 200, action_text TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS automation_sync_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        device TEXT NOT NULL, items TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS automation_emergency (
        user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
        active INTEGER NOT NULL DEFAULT 0,
        trusted_names TEXT NOT NULL DEFAULT '',
        location_note TEXT NOT NULL DEFAULT '', health_note TEXT NOT NULL DEFAULT '',
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS automation_emergency_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        detail TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS automation_integrations (
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        key TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (user_id, key)
    )""",
]

ROUTES = [
    ("GET", "/api/v2/automation/rules", "list_rules"),
    ("POST", "/api/v2/automation/rules", "create_rule"),
    ("GET", "/api/v2/automation/rules/{id}", "get_rule"),
    ("PUT", "/api/v2/automation/rules/{id}", "update_rule"),
    ("DELETE", "/api/v2/automation/rules/{id}", "delete_rule"),
    ("POST", "/api/v2/automation/rules/{id}/run", "run_rule"),
    ("POST", "/api/v2/automation/rules/{id}/schedule", "schedule_rule"),
    ("POST", "/api/v2/automation/run-morning", "run_morning"),
    ("GET", "/api/v2/automation/runs", "list_runs"),
    ("GET", "/api/v2/automation/widgets", "get_widgets"),
    ("PUT", "/api/v2/automation/widgets", "save_widgets"),
    ("GET", "/api/v2/automation/search", "unified_search"),
    ("GET", "/api/v2/automation/backup", "backup"),
    ("POST", "/api/v2/automation/restore", "restore"),
    ("GET", "/api/v2/automation/jobs", "list_jobs"),
    ("POST", "/api/v2/automation/jobs", "create_job"),
    ("DELETE", "/api/v2/automation/jobs/{id}", "delete_job"),
    ("GET", "/api/v2/automation/drafts", "list_drafts"),
    ("POST", "/api/v2/automation/gmail-draft", "gmail_draft"),
    ("POST", "/api/v2/automation/calendar-check", "calendar_check"),
    ("POST", "/api/v2/automation/transactions/classify", "classify_transactions"),
    ("POST", "/api/v2/automation/sms/parse", "sms_parse"),
    ("POST", "/api/v2/automation/sms/apply", "sms_apply"),
    ("GET", "/api/v2/automation/social-inbox", "social_inbox"),
    ("GET", "/api/v2/automation/home-devices", "list_home_devices"),
    ("POST", "/api/v2/automation/home-devices", "add_home_device"),
    ("PUT", "/api/v2/automation/home-devices/{id}", "update_home_device"),
    ("DELETE", "/api/v2/automation/home-devices/{id}", "delete_home_device"),
    ("POST", "/api/v2/automation/home-devices/{id}/set", "set_home_device"),
    ("GET", "/api/v2/automation/sync-log", "list_sync_log"),
    ("POST", "/api/v2/automation/sync-log", "add_sync_log"),
    ("GET", "/api/v2/automation/permissions", "list_permissions"),
    ("POST", "/api/v2/automation/permissions", "add_permission"),
    ("PUT", "/api/v2/automation/permissions/{id}", "update_permission"),
    ("DELETE", "/api/v2/automation/permissions/{id}", "delete_permission"),
    ("GET", "/api/v2/automation/audit", "list_audit"),
    ("GET", "/api/v2/automation/undo", "list_undo"),
    ("POST", "/api/v2/automation/undo/{id}", "apply_undo"),
    ("GET", "/api/v2/automation/approvals", "list_approvals"),
    ("POST", "/api/v2/automation/approvals/{id}/approve", "approve_one"),
    ("POST", "/api/v2/automation/approvals/{id}/reject", "reject_one"),
    ("GET", "/api/v2/automation/family", "list_family"),
    ("POST", "/api/v2/automation/family", "add_family"),
    ("PUT", "/api/v2/automation/family/{id}", "update_family"),
    ("DELETE", "/api/v2/automation/family/{id}", "delete_family"),
    ("GET", "/api/v2/automation/alerts", "list_alerts"),
    ("POST", "/api/v2/automation/security-scan", "security_scan"),
    ("POST", "/api/v2/automation/alerts/{id}/ack", "ack_alert"),
    ("GET", "/api/v2/automation/connections", "list_connections"),
    ("POST", "/api/v2/automation/connections", "add_connection"),
    ("DELETE", "/api/v2/automation/connections/{id}", "delete_connection"),
    ("POST", "/api/v2/automation/connections/{id}/test", "test_connection"),
    ("GET", "/api/v2/automation/shortcuts", "list_shortcuts"),
    ("POST", "/api/v2/automation/shortcuts", "add_shortcut"),
    ("DELETE", "/api/v2/automation/shortcuts/{id}", "delete_shortcut"),
    ("GET", "/api/v2/automation/widget-data", "widget_data"),
    ("GET", "/api/v2/automation/reports", "list_reports"),
    ("POST", "/api/v2/automation/reports", "add_report"),
    ("DELETE", "/api/v2/automation/reports/{id}", "delete_report"),
    ("POST", "/api/v2/automation/reports/{id}/generate", "generate_report"),
    ("GET", "/api/v2/automation/generated-reports", "list_generated_reports"),
    ("GET", "/api/v2/automation/emergency", "get_emergency"),
    ("PUT", "/api/v2/automation/emergency", "save_emergency"),
    ("POST", "/api/v2/automation/emergency/activate", "activate_emergency"),
    ("GET", "/api/v2/automation/bills", "list_bills"),
    ("POST", "/api/v2/automation/bills", "add_bill"),
    ("PUT", "/api/v2/automation/bills/{id}", "update_bill"),
    ("DELETE", "/api/v2/automation/bills/{id}", "delete_bill"),
    ("GET", "/api/v2/automation/bills/due", "bills_due_list"),
    ("POST", "/api/v2/automation/bills/{id}/schedule-reminder", "schedule_bill_reminder"),
    # --- 481 home routines (plans only, no device control) ---
    ("GET", "/api/v2/automation/home-routines", "list_home_routines"),
    ("POST", "/api/v2/automation/home-routines", "create_home_routine"),
    ("GET", "/api/v2/automation/home-routines/{id}", "get_home_routine"),
    ("PUT", "/api/v2/automation/home-routines/{id}", "update_home_routine"),
    ("DELETE", "/api/v2/automation/home-routines/{id}", "delete_home_routine"),
    ("POST", "/api/v2/automation/home-routines/{id}/plan", "plan_home_routine"),
    ("POST", "/api/v2/automation/home-routines/{id}/schedule-reminder", "schedule_home_routine"),
    # --- 466 / 482 sync centre ---
    ("GET", "/api/v2/automation/sync/status", "sync_status"),
    ("GET", "/api/v2/automation/sync/preview", "sync_preview"),
    ("POST", "/api/v2/automation/sync/refresh", "sync_refresh"),
    ("GET", "/api/v2/automation/notifications", "notifications_inbox"),
    ("GET", "/api/v2/automation/places", "list_places"),
    ("POST", "/api/v2/automation/places", "add_place"),
    ("DELETE", "/api/v2/automation/places/{id}", "delete_place"),
    ("POST", "/api/v2/automation/location-check", "location_check"),
    ("GET", "/api/v2/automation/marketplace", "marketplace"),
    ("POST", "/api/v2/automation/marketplace/{key}/toggle", "toggle_integration"),
]

TIME_RE_OK = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
SCHEDULER_KINDS = ["automation_rule_run", "automation_scheduled_report",
                   "automation_bill_reminder", "automation_security_scan",
                   "voice_evening_briefing", "voice_morning_briefing"]


def _has_table(conn, table):
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                        (table,)).fetchone() is not None


def _lang(user):
    return (user.get("lang") or "bn") if isinstance(user, dict) else "bn"


def _create_preview(conn, user_id, kind, summary, payload):
    token = secrets.token_hex(16)
    exp = (datetime.utcnow() + timedelta(hours=24)).strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        "INSERT INTO ai_previews (token, user_id, kind, summary, payload, expires_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (token, user_id, kind, summary[:500],
         json.dumps(payload or {}, ensure_ascii=False), exp))
    return {"kind": kind, "summary": summary, "payload": payload or {}, "token": token}


def _next_run_at(time_of_day):
    """Next occurrence of HH:MM (UTC) as 'YYYY-MM-DD HH:MM:SS'."""
    now = datetime.utcnow()
    h, m = int(time_of_day[:2]), int(time_of_day[3:5])
    nxt = now.replace(hour=h, minute=m, second=0, microsecond=0)
    if nxt <= now:
        nxt += timedelta(days=1)
    return nxt.strftime("%Y-%m-%d %H:%M:%S")


def _cancel_rule_jobs(conn, user_id, rule_id):
    conn.execute(
        "DELETE FROM scheduler_jobs WHERE user_id=? AND kind='automation_rule_run' "
        "AND payload LIKE ?", (user_id, '%"rule_id": ' + str(rule_id) + '%'))
    conn.execute(
        "DELETE FROM scheduler_jobs WHERE user_id=? AND kind='automation_rule_run' "
        "AND payload LIKE ?", (user_id, '%"rule_id":' + str(rule_id) + '%'))


def _schedule_rule(conn, user_id, rule_id, time_of_day):
    try:
        return schedule_job(conn, user_id, "automation_rule_run",
                            {"rule_id": rule_id}, _next_run_at(time_of_day), "daily")
    except Exception:
        return None


def _haversine_m(lat1, lon1, lat2, lon2):
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))

# ---------------- rules (v2 kept, v3: scheduler wiring + new actions) ----------------

def _run_action(conn, user_id, action, lang):
    """Compute one rule's output from real local data. No fake weather.
    draft_post / security_scan have side effects that are previews/alerts
    only -- they never post or pay anything."""
    if action == "tasks_summary":
        rows = conn.execute(
            "SELECT title, due_at FROM reminders WHERE user_id=? AND done=0 "
            "ORDER BY due_at IS NULL, due_at LIMIT 10", (user_id,)).fetchall()
        if not rows:
            return "আজ কোনো বাকি কাজ নেই।" if lang == "bn" else "No pending tasks today."
        return ("আজকের কাজ (%d): " % len(rows) if lang == "bn" else "Today's tasks (%d): " % len(rows)) \
            + "; ".join("%s%s" % (r["title"], (" (" + r["due_at"] + ")") if r["due_at"] else "")
                        for r in rows)
    if action == "bills_due":
        rows = conn.execute(
            "SELECT title, amount FROM expenses WHERE user_id=? AND category='bill' "
            "ORDER BY id DESC LIMIT 10", (user_id,)).fetchall()
        total = conn.execute(
            "SELECT COALESCE(SUM(amount),0) t FROM expenses WHERE user_id=? AND category='bill'",
            (user_id,)).fetchone()["t"]
        if not rows:
            return ("কোনো বিলের খরচ এখনো যোগ করা হয়নি। 'bill' ক্যাটাগরিতে খরচ যোগ করুন।"
                    if lang == "bn" else
                    "No bill expenses added yet. Add expenses with category 'bill'.")
        return ("বিল মোট: %.0f টাকা; শেষ বিল: %s" % (total, rows[0]["title"]) if lang == "bn"
                else "Bills total: %.0f; latest bill: %s" % (total, rows[0]["title"]))
    if action == "evening_briefing":
        from modules.mod_voice import _evening_briefing
        user = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        return _evening_briefing(conn, dict(user) if user else {"id": user_id, "lang": lang})
    if action == "expense_summary":
        total = conn.execute(
            "SELECT COALESCE(SUM(amount),0) t FROM expenses "
            "WHERE user_id=? AND created_at >= datetime('now', '-30 days')",
            (user_id,)).fetchone()["t"]
        top = conn.execute(
            "SELECT category, COALESCE(SUM(amount),0) t FROM expenses WHERE user_id=? "
            "AND created_at >= datetime('now', '-30 days') GROUP BY category ORDER BY t DESC LIMIT 1",
            (user_id,)).fetchone()
        if lang == "bn":
            return "গত ৩০ দিনের খরচ: %.0f টাকা%s" % (total, ("; সবচেয়ে বেশি: " + top["category"]) if top else "")
        return "Expenses (30 days): %.0f%s" % (total, ("; biggest: " + top["category"]) if top else "")
    if action == "followups_due":
        rows = conn.execute(
            "SELECT who, promise FROM voice_followups WHERE user_id=? AND status='pending' "
            "ORDER BY due_date IS NULL, due_date LIMIT 5", (user_id,)).fetchall()
        if not rows:
            return "কোনো বাকি ফলো-আপ নেই।" if lang == "bn" else "No pending follow-ups."
        return ("ফলো-আপ (%d): " % len(rows) if lang == "bn" else "Follow-ups (%d): " % len(rows)) \
            + "; ".join("%s — %s" % (r["who"], r["promise"]) for r in rows)
    if action == "draft_post":
        # Never posts: create an approval preview the user must approve.
        text = _run_action(conn, user_id, "tasks_summary", lang)
        summary = ("পোস্টের খসড়া: %s" % text if lang == "bn"
                   else "Post draft: %s" % text)
        _create_preview(conn, user_id, "post_create", summary,
                        {"body": text, "audience": "friends"})
        return summary + (" — অনুমোদনের অপেক্ষায় (পোস্ট হয়নি)।"
                          if lang == "bn" else " — waiting for approval (not posted).")
    if action == "security_scan":
        found = _run_security_scan(conn, user_id)
        return ("নিরাপত্তা স্ক্যান: %dটি নতুন সতর্কতা।" % found if lang == "bn"
                else "Security scan: %d new alerts." % found)
    # weather_note -- honest: no fake forecast; point at the AI weather lookup.
    return ("আবহাওয়া এখানে দেখানো যায় না — AI চ্যাটে 'ঢাকার আবহাওয়া' লিখুন (Open-Meteo, ইন্টারনেট লাগবে)।"
            if lang == "bn" else
            "Weather is not shown here — ask the AI chat 'weather in Dhaka' (Open-Meteo, needs internet).")


def _rule_dict(row):
    d = dict(row)
    d["enabled"] = bool(d["enabled"])
    return d


def _last_runs(conn, user_id):
    rows = conn.execute(
        "SELECT rule_id, MAX(created_at) last_run FROM automation_runs "
        "WHERE user_id=? GROUP BY rule_id", (user_id,)).fetchall()
    return {r["rule_id"]: r["last_run"] for r in rows}


def list_rules(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM automation_rules WHERE user_id=? ORDER BY id",
                            (user["id"],)).fetchall()
        last = _last_runs(conn, user["id"])
        rules = []
        for r in rows:
            d = _rule_dict(r)
            d["last_run"] = last.get(r["id"])
            rules.append(d)
        return ok({"rules": rules,
                   "note_bn": "daily / time-of-day রুল শিডিউলারে চলে (সার্ভার চললে তবেই)। পোস্ট/পাঠানোর কাজ শুধু প্রিভিউ বানায়।",
                   "note_en": "Daily / time-of-day rules run via the scheduler (only while the server runs). Send/post actions only create a preview."})
    finally:
        conn.close()


def create_rule(h, user, body, query, params):
    name = clean_str(body.get("name"), 100, required=True, name="name")
    trig = clean_enum(body.get("trigger"), TRIGGERS, name="trigger", default="daily")
    tod = clean_str(body.get("time_of_day"), 5, name="time_of_day") or "07:00"
    if not TIME_RE_OK.match(tod):
        raise ValueError("time_of_day must be HH:MM")
    action = clean_enum(body.get("action"), ACTIONS, name="action")
    enabled = 1 if body.get("enabled", True) not in (False, 0, "false", "0") else 0
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO automation_rules (user_id, name, trigger_type, time_of_day, action, enabled) "
            "VALUES (?, ?, ?, ?, ?, ?)", (user["id"], name, trig, tod, action, enabled))
        rid = cur.lastrowid
        job_id = None
        if enabled and trig in ("daily", "time-of-day"):
            job_id = _schedule_rule(conn, user["id"], rid, tod)
        audit_action(conn, user["id"], "automation_rule_create", name)
        conn.commit()
        row = conn.execute("SELECT * FROM automation_rules WHERE id=?", (rid,)).fetchone()
        d = _rule_dict(row)
        d["scheduled_job_id"] = job_id
        return ok({"rule": d}, 201)
    finally:
        conn.close()


def get_rule(h, user, body, query, params):
    rid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        return ok({"rule": _rule_dict(own_row(conn, "automation_rules", rid, user["id"]))})
    finally:
        conn.close()


def update_rule(h, user, body, query, params):
    rid = clean_int(params.get("id"), "id")
    name = clean_str(body.get("name"), 100, required=True, name="name")
    trig = clean_enum(body.get("trigger"), TRIGGERS, name="trigger")
    tod = clean_str(body.get("time_of_day"), 5, name="time_of_day") or "07:00"
    if not TIME_RE_OK.match(tod):
        raise ValueError("time_of_day must be HH:MM")
    action = clean_enum(body.get("action"), ACTIONS, name="action")
    enabled = 1 if body.get("enabled", True) not in (False, 0, "false", "0") else 0
    conn = db.get_conn()
    try:
        old = own_row(conn, "automation_rules", rid, user["id"])
        conn.execute("INSERT INTO automation_undo (user_id, kind, ref_id, snapshot) VALUES (?, 'rule', ?, ?)",
                     (user["id"], rid, json.dumps(old, ensure_ascii=False)))
        conn.execute("UPDATE automation_rules SET name=?, trigger_type=?, time_of_day=?, "
                     "action=?, enabled=? WHERE id=?", (name, trig, tod, action, enabled, rid))
        _cancel_rule_jobs(conn, user["id"], rid)
        job_id = _schedule_rule(conn, user["id"], rid, tod) if enabled and trig in ("daily", "time-of-day") else None
        conn.commit()
        row = conn.execute("SELECT * FROM automation_rules WHERE id=?", (rid,)).fetchone()
        d = _rule_dict(row)
        d["scheduled_job_id"] = job_id
        return ok({"rule": d})
    finally:
        conn.close()


def delete_rule(h, user, body, query, params):
    rid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        old = own_row(conn, "automation_rules", rid, user["id"])
        conn.execute("INSERT INTO automation_undo (user_id, kind, ref_id, snapshot) VALUES (?, 'rule', ?, ?)",
                     (user["id"], rid, json.dumps(old, ensure_ascii=False)))
        _cancel_rule_jobs(conn, user["id"], rid)
        conn.execute("DELETE FROM automation_rules WHERE id=?", (rid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


def _execute_rule(conn, user, rule):
    lang = _lang(user)
    out = _run_action(conn, user["id"], rule["action"], lang)
    conn.execute("INSERT INTO automation_runs (user_id, rule_id, output) VALUES (?, ?, ?)",
                 (user["id"], rule["id"], out))
    audit_action(conn, user["id"], "automation_rule_run", rule["name"])
    return out


def run_rule(h, user, body, query, params):
    rid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        rule = own_row(conn, "automation_rules", rid, user["id"])
        out = _execute_rule(conn, user, rule)
        conn.commit()
        return ok({"rule_id": rid, "output": out})
    finally:
        conn.close()


def schedule_rule(h, user, body, query, params):
    """Schedule a rule to run via the v3 scheduler (once, at run_at)."""
    rid = clean_int(params.get("id"), "id")
    run_at = clean_str(body.get("run_at"), 19, name="run_at")
    try:
        datetime.strptime(run_at, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        raise ValueError("run_at must be YYYY-MM-DD HH:MM:SS")
    repeat = clean_enum(body.get("repeat"), ["once", "daily", "weekly"],
                        name="repeat", default="once")
    conn = db.get_conn()
    try:
        own_row(conn, "automation_rules", rid, user["id"])
        job_id = schedule_job(conn, user["id"], "automation_rule_run",
                              {"rule_id": rid}, run_at, repeat)
        conn.commit()
        return ok({"job_id": job_id, "rule_id": rid, "run_at": run_at, "repeat": repeat}, 201)
    finally:
        conn.close()


def run_morning(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rules = conn.execute(
            "SELECT * FROM automation_rules WHERE user_id=? AND enabled=1 AND "
            "trigger_type IN ('time-of-day','daily') ORDER BY time_of_day, id",
            (user["id"],)).fetchall()
        outputs = []
        for r in rules:
            outputs.append({"rule_id": r["id"], "name": r["name"],
                            "output": _execute_rule(conn, user, dict(r))})
        conn.commit()
        return ok({"outputs": outputs, "ran": len(outputs),
                   "note_bn": "এই রুলগুলো এখনই চালানো হয়েছে — নিজে থেকে নয়।",
                   "note_en": "These rules were run now, on your tap — not by themselves."})
    finally:
        conn.close()


def list_runs(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT r.*, a.name AS rule_name FROM automation_runs r LEFT JOIN automation_rules a "
            "ON a.id=r.rule_id WHERE r.user_id=? ORDER BY r.id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"runs": row_dicts(rows)})
    finally:
        conn.close()


def get_widgets(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = conn.execute("SELECT widgets FROM automation_widgets WHERE user_id=?",
                           (user["id"],)).fetchone()
        widgets = json.loads(row["widgets"]) if row else []
        return ok({"widgets": widgets, "available": WIDGETS})
    finally:
        conn.close()


def save_widgets(h, user, body, query, params):
    widgets = body.get("widgets")
    if not isinstance(widgets, list):
        raise ValueError("widgets must be a list")
    for w in widgets:
        if w not in WIDGETS:
            raise ValueError("unknown widget: %s" % w)
    conn = db.get_conn()
    try:
        conn.execute(
            "INSERT INTO automation_widgets (user_id, widgets) VALUES (?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET widgets=excluded.widgets, "
            "updated_at=datetime('now')",
            (user["id"], json.dumps(widgets, ensure_ascii=False)))
        conn.commit()
        return ok({"widgets": widgets})
    finally:
        conn.close()


def unified_search(h, user, body, query, params):
    q = clean_str(query.get("q", [""])[0], 200, name="q")
    if not q:
        raise ValueError("q is required / খুঁজতে কী লিখবেন তা দিন")
    like = "%" + q + "%"
    conn = db.get_conn()
    try:
        out = {"posts": [], "reminders": [], "expenses": [], "rules": [],
               "contacts": [], "docs": []}
        out["posts"] = row_dicts(conn.execute(
            "SELECT id, body, created_at FROM posts WHERE user_id=? AND body LIKE ? "
            "ORDER BY id DESC LIMIT 10", (user["id"], like)).fetchall())
        out["reminders"] = row_dicts(conn.execute(
            "SELECT id, title, due_at, done FROM reminders WHERE user_id=? AND title LIKE ? "
            "ORDER BY id DESC LIMIT 10", (user["id"], like)).fetchall())
        out["expenses"] = row_dicts(conn.execute(
            "SELECT id, title, amount, category FROM expenses WHERE user_id=? AND title LIKE ? "
            "ORDER BY id DESC LIMIT 10", (user["id"], like)).fetchall())
        out["rules"] = row_dicts(conn.execute(
            "SELECT id, name, action FROM automation_rules WHERE user_id=? AND name LIKE ? "
            "ORDER BY id DESC LIMIT 10", (user["id"], like)).fetchall())
        try:
            out["contacts"] = row_dicts(conn.execute(
                "SELECT id, name, phone, relation FROM safety_contacts WHERE user_id=? "
                "AND (name LIKE ? OR relation LIKE ?) ORDER BY name LIMIT 10",
                (user["id"], like, like)).fetchall())
        except Exception:
            pass
        try:
            out["docs"] = row_dicts(conn.execute(
                "SELECT id, doc_type, status FROM govt_docs WHERE user_id=? AND doc_type LIKE ? "
                "ORDER BY doc_type LIMIT 10", (user["id"], like)).fetchall())
        except Exception:
            pass
        out["note_en"] = ("Searched only your own data (posts, reminders, expenses, rules, "
                          "contacts, documents). There is no calendar table in v1, so no "
                          "calendar events were searched.")
        return ok({"query": q, "results": out})
    finally:
        conn.close()


def _dump_table(conn, table, user_id):
    try:
        return row_dicts(conn.execute("SELECT * FROM %s WHERE user_id=?" % table,
                                      (user_id,)).fetchall())
    except Exception:
        return []


def backup(h, user, body, query, params):
    conn = db.get_conn()
    try:
        data = {
            "app": "Personal Life AI Agent", "version": 2, "user_id": user["id"],
            "automation_rules": _dump_table(conn, "automation_rules", user["id"]),
            "automation_widgets": _dump_table(conn, "automation_widgets", user["id"]),
            "safety_contacts": _dump_table(conn, "safety_contacts", user["id"]),
            "safety_logins": _dump_table(conn, "safety_logins", user["id"]),
            "govt_docs": _dump_table(conn, "govt_docs", user["id"]),
            "govt_profile": _dump_table(conn, "govt_profile", user["id"]),
            "govt_drafts": _dump_table(conn, "govt_drafts", user["id"]),
            "voice_settings": _dump_table(conn, "voice_settings", user["id"]),
            "automation_bills": _dump_table(conn, "automation_bills", user["id"]),
            "automation_places": _dump_table(conn, "automation_places", user["id"]),
            "automation_permissions": _dump_table(conn, "automation_permissions", user["id"]),
            "automation_family": _dump_table(conn, "automation_family", user["id"]),
        }
        audit_action(conn, user["id"], "automation_backup", "v2 backup exported")
        conn.commit()
        return ok({"backup": data})
    finally:
        conn.close()


def restore(h, user, body, query, params):
    data = body.get("backup")
    if not isinstance(data, dict) or data.get("app") != "Personal Life AI Agent":
        raise ValueError("not a valid backup file / বৈধ ব্যাকআপ ফাইল নয়")
    conn = db.get_conn()
    try:
        restored = {}
        for r in (data.get("automation_rules") or [])[:500]:
            if not isinstance(r, dict):
                continue
            name = clean_str(r.get("name"), 100, name="name")
            trig = r.get("trigger_type") if r.get("trigger_type") in TRIGGERS else "daily"
            tod = r.get("time_of_day") or "07:00"
            if not TIME_RE_OK.match(str(tod)):
                tod = "07:00"
            action = r.get("action") if r.get("action") in ACTIONS else "tasks_summary"
            conn.execute(
                "INSERT INTO automation_rules (user_id, name, trigger_type, time_of_day, action, enabled) "
                "SELECT ?, ?, ?, ?, ?, 1 WHERE NOT EXISTS "
                "(SELECT 1 FROM automation_rules WHERE user_id=? AND name=? AND action=?)",
                (user["id"], name, trig, tod, action, user["id"], name, action))
            restored["rules"] = restored.get("rules", 0) + 1
        for c in (data.get("safety_contacts") or [])[:200]:
            if not isinstance(c, dict):
                continue
            name = clean_str(c.get("name"), 100, name="name")
            phone = clean_str(c.get("phone"), 20, name="phone")
            rel = clean_str(c.get("relation"), 50, name="relation")
            conn.execute(
                "INSERT INTO safety_contacts (user_id, name, phone, relation) "
                "SELECT ?, ?, ?, ? WHERE NOT EXISTS (SELECT 1 FROM safety_contacts "
                "WHERE user_id=? AND name=? AND phone=?)",
                (user["id"], name, phone, rel, user["id"], name, phone))
            restored["contacts"] = restored.get("contacts", 0) + 1
        for d in (data.get("govt_docs") or [])[:100]:
            if not isinstance(d, dict):
                continue
            from modules.mod_govt import DOC_TYPES, STATUSES
            if d.get("doc_type") not in DOC_TYPES:
                continue
            status = d.get("status") if d.get("status") in STATUSES else "not-started"
            conn.execute(
                "INSERT INTO govt_docs (user_id, doc_type, status, expiry_date, ref_number, notes) "
                "VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT(user_id, doc_type) DO UPDATE SET "
                "status=excluded.status",
                (user["id"], d["doc_type"], status,
                 clean_str(d.get("expiry_date"), 10, name="expiry_date") or None,
                 clean_str(d.get("ref_number"), 100, name="ref_number"),
                 clean_str(d.get("notes"), 500, name="notes")))
            restored["docs"] = restored.get("docs", 0) + 1
        for b in (data.get("automation_bills") or [])[:200]:
            if not isinstance(b, dict):
                continue
            conn.execute(
                "INSERT INTO automation_bills (user_id, name, amount, due_day, method, paid) "
                "SELECT ?, ?, ?, ?, ?, ? WHERE NOT EXISTS (SELECT 1 FROM automation_bills "
                "WHERE user_id=? AND name=?)",
                (user["id"], clean_str(b.get("name"), 100, name="name"),
                 clean_float(b.get("amount"), "amount", minimum=0, default=0),
                 clean_int(b.get("due_day"), "due_day", minimum=1, maximum=31, default=1),
                 b.get("method") if b.get("method") in BILL_METHODS else "other",
                 1 if b.get("paid") else 0, user["id"], clean_str(b.get("name"), 100, name="name")))
            restored["bills"] = restored.get("bills", 0) + 1
        widgets = data.get("automation_widgets")
        if isinstance(widgets, list) and widgets:
            w = widgets[0]
            ws = w.get("widgets") if isinstance(w, dict) else None
            if isinstance(ws, str):
                try:
                    ws = json.loads(ws)
                except Exception:
                    ws = None
            if isinstance(ws, list):
                ws = [x for x in ws if x in WIDGETS]
                conn.execute(
                    "INSERT INTO automation_widgets (user_id, widgets) VALUES (?, ?) "
                    "ON CONFLICT(user_id) DO UPDATE SET widgets=excluded.widgets",
                    (user["id"], json.dumps(ws, ensure_ascii=False)))
                restored["widgets"] = 1
        audit_action(conn, user["id"], "automation_restore", "v2 backup restored")
        conn.commit()
        return ok({"restored": restored})
    finally:
        conn.close()

# ---------------- scheduler jobs (v3; the coordinator's /api/scheduler/jobs
#    is the canonical route -- this module-local mirror works right now) ----------------

def list_jobs(h, user, body, query, params):
    conn = db.get_conn()
    try:
        from modules._common import SCHEDULER_JOBS_DDL
        conn.execute(SCHEDULER_JOBS_DDL)
        rows = conn.execute(
            "SELECT * FROM scheduler_jobs WHERE user_id=? ORDER BY run_at LIMIT 100",
            (user["id"],)).fetchall()
        return ok({"jobs": row_dicts(rows),
                   "note_bn": "জব শুধু সার্ভার চললে চলে। সার্ভার বন্ধ থাকলে কিছুই চলবে না।",
                   "note_en": "Jobs only run while the server is running. Nothing fires while it is off."})
    finally:
        conn.close()


def create_job(h, user, body, query, params):
    kind = clean_enum(body.get("kind"), SCHEDULER_KINDS, name="kind")
    payload = body.get("payload") or {}
    if not isinstance(payload, dict):
        raise ValueError("payload must be an object")
    run_at = clean_str(body.get("run_at"), 19, required=True, name="run_at")
    try:
        datetime.strptime(run_at, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        raise ValueError("run_at must be YYYY-MM-DD HH:MM:SS")
    repeat = clean_enum(body.get("repeat"), ["once", "daily", "weekly"],
                        name="repeat", default="once")
    if kind == "automation_rule_run":
        rid = clean_int(payload.get("rule_id"), "rule_id")
        conn = db.get_conn()
        try:
            own_row(conn, "automation_rules", rid, user["id"])
        finally:
            conn.close()
    conn = db.get_conn()
    try:
        job_id = schedule_job(conn, user["id"], kind, payload, run_at, repeat)
        conn.commit()
        row = conn.execute("SELECT * FROM scheduler_jobs WHERE id=?", (job_id,)).fetchone()
        return ok({"job": dict(row)}, 201)
    finally:
        conn.close()


def delete_job(h, user, body, query, params):
    jid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        from modules._common import SCHEDULER_JOBS_DDL
        conn.execute(SCHEDULER_JOBS_DDL)
        own_row(conn, "scheduler_jobs", jid, user["id"])
        conn.execute("DELETE FROM scheduler_jobs WHERE id=?", (jid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


# ---------------- drafts / Gmail auto-draft (477) ----------------

def list_drafts(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM automation_drafts WHERE user_id=? ORDER BY id DESC "
                            "LIMIT ? OFFSET ?", (user["id"], limit, offset)).fetchall()
        return ok({"drafts": row_dicts(rows)})
    finally:
        conn.close()


def gmail_draft(h, user, body, query, params):
    """477 (local half): draft a reply to one of the user's own local mails,
    or to pasted email text. No Gmail API -- nothing is sent, the draft
    waits for approval as a preview."""
    from modules.mod_voice import _extractive_summary
    mail_id = body.get("mail_id")
    text = clean_str(body.get("text"), 10000, name="text")
    to_name = clean_str(body.get("to_name"), 200, name="to_name")
    lang = clean_enum(body.get("lang"), ["bn", "en"], name="lang", default=_lang(user))
    conn = db.get_conn()
    try:
        if mail_id is not None:
            mid = clean_int(mail_id, "mail_id")
            mail = own_row(conn, "mail_messages", mid, user["id"])
            text = (mail["subject"] or "") + "\n" + (mail["body"] or "")
            to_name = to_name or mail["sender_name"]
        if not text:
            raise ValueError("mail_id or text is required")
        summary, _ = _extractive_summary(text, 2)
        if lang == "bn":
            draft = ("প্রিয় %s,\n\nআপনার বার্তা পেয়েছি — %s\nবিষয়টি দেখে শীঘ্রই জানাচ্ছি।\n\nধন্যবাদ।"
                     % (to_name or "মহোদয়/মহোদয়া", summary))
        else:
            draft = ("Dear %s,\n\nI received your message — %s\nI will look into it and reply shortly.\n\nThank you."
                     % (to_name or "Sir/Madam", summary))
        preview = _create_preview(
            conn, user["id"], "automation_mail_draft",
            ("মেইল খসড়া → %s: %s" % (to_name or "?", draft[:120]) if lang == "bn"
             else "Mail draft → %s: %s" % (to_name or "?", draft[:120])),
            {"subject": "Re: " + (text.splitlines()[0] if text else ""),
             "body": draft, "to_name": to_name or ""})
        conn.commit()
        return ok({"draft": draft, "summary": summary, "preview": preview,
                   "note_bn": "খসড়া মাত্র — অনুমোদন ছাড়া কিছু পাঠানো হয় না। আসল Gmail সংযোগ হয়নি।",
                   "note_en": "Draft only — nothing is sent without approval. Real Gmail is not connected."})
    finally:
        conn.close()


# ---------------- calendar check / smart scheduling (478) ----------------

def calendar_check(h, user, body, query, params):
    """478 (local half): check a proposed time against the user's own local
    calendar and suggest the next free slot that day. No Google sync."""
    date = clean_date(body.get("event_date"), name="event_date", required=True)
    start = clean_str(body.get("start_time"), 5, required=True, name="start_time")
    end = clean_str(body.get("end_time"), 5, name="end_time") or start
    if not TIME_RE_OK.match(start) or not TIME_RE_OK.match(end):
        raise ValueError("times must be HH:MM")
    conn = db.get_conn()
    try:
        events = []
        if _has_table(conn, "calendar_events"):
            events = row_dicts(conn.execute(
                "SELECT id, title, start_time, end_time FROM calendar_events "
                "WHERE user_id=? AND event_date=? ORDER BY start_time",
                (user["id"], date)).fetchall())
        clash = [e for e in events if e["start_time"] <= start <= (e["end_time"] or e["start_time"])
                 or e["start_time"] <= end <= (e["end_time"] or e["start_time"])]
        suggestion = None
        if clash:
            for hh in range(8, 20):
                cand = "%02d:00" % hh
                if not any(e["start_time"] <= cand <= (e["end_time"] or e["start_time"]) for e in events):
                    suggestion = cand
                    break
        return ok({"date": date, "start_time": start, "end_time": end,
                   "conflict": bool(clash), "clashing": clash,
                   "suggested_start": suggestion, "events": events,
                   "note_bn": "শুধু আপনার অ্যাপের ক্যালেন্ডার দেখা হয়েছে — Google Calendar সিঙ্ক হয়নি।",
                   "note_en": "Only your in-app calendar was checked — Google Calendar is not synced."})
    finally:
        conn.close()


# ---------------- bKash / bank transaction classification (479) ----------------

_CLASSIFY_RULES = [
    ("bill", ["bill", "বিল", "electric", "বিদ্যুৎ", "water", "পানি", "gas", "গ্যাস", "internet", "ইন্টারনেট", "mobile", "মোবাইল"]),
    ("food", ["food", "খাবার", "rice", "চাল", "milk", "দুধ", "bazar", "বাজার", "grocery", "restaurant", "রেস্টুরেন্ট"]),
    ("transport", ["bus", "বাস", "rickshaw", "রিকশা", "taxi", "ট্যাক্সি", "fuel", "তেল", "train", "ট্রেন"]),
    ("health", ["medicine", "ঔষধ", "doctor", "ডাক্তার", "hospital", "হাসপাতাল", "pharmacy"]),
    ("education", ["book", "বই", "school", "স্কুল", "tuition", "টিউশন", "exam", "পরীক্ষা"]),
]


def classify_transactions(h, user, body, query, params):
    """479 (local half): classify the user's own expenses by keyword and
    flag unusually large ones. No bank/bKash API -- no money ever moves.
    For pasted SMS, use POST /api/v2/automation/sms/parse + /apply
    (classifies the message, matches open bills, checks budget limits,
    and saves a draft only after approval)."""
    apply_it = bool(body.get("apply"))
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT id, title, amount, category FROM expenses WHERE user_id=? "
                            "ORDER BY id DESC LIMIT 200", (user["id"],)).fetchall()
        if not rows:
            return ok({"classified": [], "anomalies": [], "note": "no expenses yet"})
        amounts = sorted(r["amount"] for r in rows)
        mean = sum(amounts) / len(amounts)
        out, anomalies = [], []
        for r in rows:
            low = (r["title"] or "").lower()
            cat = r["category"]
            for c, keys in _CLASSIFY_RULES:
                if any(k in low for k in keys):
                    cat = c
                    break
            item = {"id": r["id"], "title": r["title"], "amount": r["amount"],
                    "old_category": r["category"], "suggested_category": cat}
            out.append(item)
            if mean > 0 and r["amount"] > 3 * mean:
                anomalies.append(dict(item, reason="amount is %.1fx the average (%.0f)" % (r["amount"] / mean, mean)))
            if apply_it and cat != r["category"]:
                conn.execute("UPDATE expenses SET category=? WHERE id=?", (cat, r["id"]))
        if apply_it:
            audit_action(conn, user["id"], "automation_classify_apply", "n=%d" % len(out))
            conn.commit()
        return ok({"classified": out, "anomalies": anomalies,
                   "note_bn": "শুধু আপনার খরচের তালিকা শ্রেণিবিন্যাস করা হয়েছে — ব্যাংক/bKash থেকে কিছু পড়া বা পাঠানো হয়নি।",
                   "note_en": "Only your own expense list was classified — nothing was read from or sent to any bank/bKash."})
    finally:
        conn.close()


# ---------------- bKash / bank SMS automation (479) ----------------
# The user pastes their own SMS text — the app never reads SMS, never
# talks to any bank/bKash, and never sends or pays money. Parse returns
# a full preview (recipient, amount, medium, classification, matching
# open bills, budget-limit check); apply saves a RECORD (bill draft /
# expense / income) only after the user's approval.

def _sms_classify(conn, user_id, text, parsed):
    from datetime import date as _date
    low = text.lower()
    due = extract_due_date(text)
    category = suggest_expense_category(text)
    billish = due is not None or any(
        w in low for w in ("bill", "বিল", "minimum due", "total due", "statement"))
    if parsed["direction"] == "received":
        action = "income"
    elif billish:
        action = "bill"
    else:
        action = "expense"
    today = _date.today().isoformat()
    month = today[:7]
    matching = []
    if action == "bill":
        rows = conn.execute(
            "SELECT * FROM fin_bills WHERE user_id=? AND paid=0 ORDER BY due_date",
            (user_id,)).fetchall()
        for r in rows:
            if abs(r["amount"] - parsed["amount"]) < 0.01 or (
                    r["due_date"] and due and abs(
                        (_date.fromisoformat(r["due_date"]) - _date.fromisoformat(due)).days) <= 7):
                matching.append(dict(r))
    budget = conn.execute(
        "SELECT limit_amount FROM fin_budgets WHERE user_id=? AND category=? AND month=?",
        (user_id, category, month)).fetchone()
    month_spent = conn.execute(
        "SELECT COALESCE(SUM(amount),0) AS t FROM expenses WHERE user_id=?"
        " AND category=? AND strftime('%Y-%m', created_at)=?",
        (user_id, category, month)).fetchone()["t"]
    over = False
    remaining_after = None
    if budget:
        remaining_after = round(budget["limit_amount"] - month_spent - parsed["amount"], 2)
        over = remaining_after < 0
    return {"action": action, "category": category, "due_date": due,
            "matching_bills": matching,
            "limit_alert": {"over_limit": over,
                            "month_budget": budget["limit_amount"] if budget else None,
                            "month_spent": round(month_spent, 2),
                            "remaining_after_this": remaining_after}}


def sms_parse(h, user, body, query, params):
    """Feature 479 (preview): recognise + classify a pasted bKash/bank
    SMS — recipient, amount, medium, suggested action, matching open
    bills, budget-limit check. Nothing is saved or paid."""
    text = clean_str(body.get("text"), 2000, required=True, name="text")
    parsed = parse_sms_transaction(text)
    if parsed is None:
        raise ValueError("no amount found in this message — paste the full SMS text")
    conn = db.get_conn()
    try:
        info = _sms_classify(conn, user["id"], text, parsed)
    finally:
        conn.close()
    return ok({"parsed": parsed, "suggested_action": info["action"],
               "suggested_category": info["category"], "due_date": info["due_date"],
               "matching_bills": info["matching_bills"],
               "limit_alert": info["limit_alert"],
               "note_bn": "প্রিভিউ — অনুমোদন দিলে তবেই ড্রাফট সংরক্ষিত হবে; কোনো টাকা পাঠানো, বিল দেওয়া বা অটো-পে চালু হয়নি।",
               "note_en": "Preview — the draft is saved only after you approve it; no money was sent, no bill paid, no auto-pay started."})


def sms_apply(h, user, body, query, params):
    """Feature 479 (apply): save the classified SMS as a bill draft
    (with reminder), an expense, or an income — after approval. A bill
    draft is NOT a payment: it only reminds you."""
    from datetime import date as _date
    text = clean_str(body.get("text"), 2000, required=True, name="text")
    parsed = parse_sms_transaction(text)
    if parsed is None:
        raise ValueError("no amount found in this message — paste the full SMS text")
    action = clean_enum(body.get("action"), ("auto", "bill", "expense", "income"),
                        name="action", default="auto")
    conn = db.get_conn()
    try:
        info = _sms_classify(conn, user["id"], text, parsed)
        if action == "auto":
            action = info["action"]
        category = clean_str(body.get("category"), 50, name="category") or info["category"]
        title = clean_str(body.get("title"), 200, name="title")
        if action == "bill":
            title = title or "SMS bill — %s ৳%.2f" % (
                parsed["counterparty"] or parsed["channel"], parsed["amount"])
            reminder_id = None
            if info["due_date"]:
                cur = conn.execute(
                    "INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
                    (user["id"],
                     "বিল: %s — ৳%.2f / Bill: %s — ৳%.2f" % (title, parsed["amount"], title, parsed["amount"]),
                     info["due_date"]))
                reminder_id = cur.lastrowid
            cur = conn.execute(
                "INSERT INTO fin_bills (user_id, title, amount, due_date, method, note, reminder_id)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                (user["id"], title, parsed["amount"], info["due_date"],
                 parsed["channel"], "from SMS (pasted by user) — draft, not paid", reminder_id))
            audit_action(conn, user["id"], "automation_sms_bill", title)
            conn.commit()
            row = conn.execute("SELECT * FROM fin_bills WHERE id=?", (cur.lastrowid,)).fetchone()
            return ok({"action": "bill", "item": dict(row), "limit_alert": info["limit_alert"],
                       "reminder_set": bool(reminder_id)}, status=201)
        if action == "income":
            title = title or "SMS income — %s ৳%.2f" % (
                parsed["counterparty"] or parsed["channel"], parsed["amount"])
            cur = conn.execute(
                "INSERT INTO fin_incomes (user_id, title, amount, source, received_date)"
                " VALUES (?, ?, ?, ?, ?)",
                (user["id"], title, parsed["amount"],
                 parsed["channel"] if parsed["channel"] in ("bkash", "nagad", "rocket", "bank", "cash", "other") else "other",
                 _date.today().isoformat()))
            audit_action(conn, user["id"], "automation_sms_income", title)
            conn.commit()
            row = conn.execute("SELECT * FROM fin_incomes WHERE id=?", (cur.lastrowid,)).fetchone()
            return ok({"action": "income", "item": dict(row), "limit_alert": info["limit_alert"]}, status=201)
        title = title or "SMS: %s ৳%.2f" % (
            parsed["counterparty"] or parsed["channel"], parsed["amount"])
        cur = conn.execute(
            "INSERT INTO expenses (user_id, title, amount, category) VALUES (?, ?, ?, ?)",
            (user["id"], title, parsed["amount"], category))
        audit_action(conn, user["id"], "automation_sms_expense", title)
        conn.commit()
        row = conn.execute("SELECT * FROM expenses WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"action": "expense", "item": dict(row), "limit_alert": info["limit_alert"]}, status=201)
    finally:
        conn.close()


# ---------------- social unified inbox (480) ----------------

def social_inbox(h, user, body, query, params):
    """480 (local half): one inbox from the user's own in-app posts, mail
    and messages. No Facebook/WhatsApp/Instagram connection is faked."""
    conn = db.get_conn()
    try:
        posts = row_dicts(conn.execute(
            "SELECT id, body, created_at FROM posts WHERE user_id=? ORDER BY id DESC LIMIT 5",
            (user["id"],)).fetchall())
        mails = []
        unread_mail = 0
        if _has_table(conn, "mail_messages"):
            mails = row_dicts(conn.execute(
                "SELECT id, sender_name, subject, is_read FROM mail_messages WHERE user_id=? "
                "AND folder='inbox' ORDER BY id DESC LIMIT 5", (user["id"],)).fetchall())
            unread_mail = conn.execute(
                "SELECT COUNT(*) c FROM mail_messages WHERE user_id=? AND folder='inbox' AND is_read=0",
                (user["id"],)).fetchone()["c"]
        msgs = row_dicts(conn.execute(
            "SELECT id, body, created_at FROM messages WHERE from_id=? OR to_id=? "
            "ORDER BY id DESC LIMIT 5", (user["id"], user["id"])).fetchall())
        reqs = conn.execute(
            "SELECT COUNT(*) c FROM friends WHERE friend_id=? AND status='pending'",
            (user["id"],)).fetchone()["c"]
        return ok({"posts": posts, "mails": mails, "unread_mail": unread_mail,
                   "messages": msgs, "pending_friend_requests": reqs,
                   "note_bn": "শুধু এই অ্যাপের তথ্য — Facebook/WhatsApp/Instagram সংযুক্ত নয়।",
                   "note_en": "Only this app's data — Facebook/WhatsApp/Instagram are not connected."})
    finally:
        conn.close()


# ---------------- smart home registry (481) ----------------

def list_home_devices(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM automation_home_devices WHERE user_id=? ORDER BY room, name",
                            (user["id"],)).fetchall()
        return ok({"devices": row_dicts(rows),
                   "note_bn": "রেজিস্ট্রি মাত্র — আসল ডিভাইস এই অ্যাপ চালাতে পারে না।",
                   "note_en": "Registry only — this app cannot switch real devices."})
    finally:
        conn.close()


def add_home_device(h, user, body, query, params):
    name = clean_str(body.get("name"), 100, required=True, name="name")
    kind = clean_enum(body.get("kind"), HOME_KINDS, name="kind", default="light")
    room = clean_str(body.get("room"), 100, name="room")
    state = clean_enum(body.get("state"), ["on", "off"], name="state", default="off")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO automation_home_devices (user_id, name, kind, room, state) "
            "VALUES (?, ?, ?, ?, ?)", (user["id"], name, kind, room, state))
        conn.commit()
        row = conn.execute("SELECT * FROM automation_home_devices WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"device": dict(row)}, 201)
    finally:
        conn.close()


def update_home_device(h, user, body, query, params):
    did = clean_int(params.get("id"), "id")
    name = clean_str(body.get("name"), 100, required=True, name="name")
    kind = clean_enum(body.get("kind"), HOME_KINDS, name="kind")
    room = clean_str(body.get("room"), 100, name="room")
    conn = db.get_conn()
    try:
        own_row(conn, "automation_home_devices", did, user["id"])
        conn.execute("UPDATE automation_home_devices SET name=?, kind=?, room=? WHERE id=?",
                     (name, kind, room, did))
        conn.commit()
        row = conn.execute("SELECT * FROM automation_home_devices WHERE id=?", (did,)).fetchone()
        return ok({"device": dict(row)})
    finally:
        conn.close()


def delete_home_device(h, user, body, query, params):
    did = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        own_row(conn, "automation_home_devices", did, user["id"])
        conn.execute("DELETE FROM automation_home_devices WHERE id=?", (did,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


def set_home_device(h, user, body, query, params):
    """481: changing a device goes through a preview (big change) and the
    executor only flips the registry state -- no real hardware."""
    did = clean_int(params.get("id"), "id")
    state = clean_enum(body.get("state"), ["on", "off"], name="state")
    conn = db.get_conn()
    try:
        dev = own_row(conn, "automation_home_devices", did, user["id"])
        lang = _lang(user)
        summary = ("%s (%s) → %s" % (dev["name"], dev["room"] or "?", state))
        preview = _create_preview(conn, user["id"], "automation_home_set", summary,
                                  {"device_id": did, "state": state})
        conn.commit()
        return ok({"device": dev, "preview": preview,
                   "note_bn": "অনুমোদন দিলে শুধু রেজিস্ট্রির অবস্থা বদলাবে — আসল ডিভাইস নয়।",
                   "note_en": "Approving only flips the registry state — not a real device."})
    finally:
        conn.close()


# ---------------- device sync log (482) ----------------

def list_sync_log(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM automation_sync_log WHERE user_id=? ORDER BY id DESC "
                            "LIMIT ? OFFSET ?", (user["id"], limit, offset)).fetchall()
        return ok({"sync_log": row_dicts(rows)})
    finally:
        conn.close()


def add_sync_log(h, user, body, query, params):
    device = clean_str(body.get("device"), 100, required=True, name="device")
    items = clean_str(body.get("items"), 500, name="items")
    conn = db.get_conn()
    try:
        cur = conn.execute("INSERT INTO automation_sync_log (user_id, device, items) VALUES (?, ?, ?)",
                           (user["id"], device, items))
        conn.commit()
        row = conn.execute("SELECT * FROM automation_sync_log WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"entry": dict(row)}, 201)
    finally:
        conn.close()


# ---------------- permissions manager (484) ----------------

def list_permissions(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM automation_permissions WHERE user_id=? ORDER BY scope",
                            (user["id"],)).fetchall()
        return ok({"permissions": row_dicts(rows)})
    finally:
        conn.close()


def add_permission(h, user, body, query, params):
    scope = clean_str(body.get("scope"), 100, required=True, name="scope")
    level = clean_enum(body.get("level"), ["read", "write"], name="level", default="read")
    granted = 1 if _bool(body.get("granted"), False) else 0
    exp = clean_date(body.get("expires_at"), name="expires_at")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO automation_permissions (user_id, scope, level, granted, expires_at) "
            "VALUES (?, ?, ?, ?, ?)", (user["id"], scope, level, granted, exp))
        audit_action(conn, user["id"], "permission_set", "%s %s granted=%d" % (scope, level, granted))
        conn.commit()
        row = conn.execute("SELECT * FROM automation_permissions WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"permission": dict(row)}, 201)
    finally:
        conn.close()


def update_permission(h, user, body, query, params):
    pid = clean_int(params.get("id"), "id")
    level = clean_enum(body.get("level"), ["read", "write"], name="level", default="read")
    granted = 1 if _bool(body.get("granted"), False) else 0
    exp = clean_date(body.get("expires_at"), name="expires_at")
    conn = db.get_conn()
    try:
        own_row(conn, "automation_permissions", pid, user["id"])
        conn.execute("UPDATE automation_permissions SET level=?, granted=?, expires_at=? WHERE id=?",
                     (level, granted, exp, pid))
        audit_action(conn, user["id"], "permission_update", "id=%d granted=%d" % (pid, granted))
        conn.commit()
        row = conn.execute("SELECT * FROM automation_permissions WHERE id=?", (pid,)).fetchone()
        return ok({"permission": dict(row)})
    finally:
        conn.close()


def delete_permission(h, user, body, query, params):
    pid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        own_row(conn, "automation_permissions", pid, user["id"])
        conn.execute("DELETE FROM automation_permissions WHERE id=?", (pid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


def _bool(v, default=True):
    return default if v is None else v not in (False, 0, "false", "0", "")


# ---------------- audit log viewer (485) ----------------

def list_audit(h, user, body, query, params):
    limit, offset = page_params(query)
    action = clean_str(query.get("action", [""])[0], 100, name="action")
    conn = db.get_conn()
    try:
        sql = "SELECT id, action, detail, created_at FROM audit_log WHERE user_id=?"
        args = [user["id"]]
        if action:
            sql += " AND action LIKE ?"
            args.append("%" + action + "%")
        sql += " ORDER BY id DESC LIMIT ? OFFSET ?"
        args += [limit, offset]
        return ok({"audit": row_dicts(conn.execute(sql, args).fetchall())})
    finally:
        conn.close()


# ---------------- undo / rollback (486) ----------------

def list_undo(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT id, kind, ref_id, snapshot, created_at FROM automation_undo "
                            "WHERE user_id=? ORDER BY id DESC LIMIT ? OFFSET ?",
                            (user["id"], limit, offset)).fetchall()
        return ok({"undo": row_dicts(rows)})
    finally:
        conn.close()


def apply_undo(h, user, body, query, params):
    uid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        row = own_row(conn, "automation_undo", uid, user["id"])
        snap = json.loads(row["snapshot"] or "{}")
        if row["kind"] != "rule" or not snap.get("id"):
            raise ValueError("this undo entry cannot be applied")
        rid = snap["id"]
        existing = conn.execute("SELECT id FROM automation_rules WHERE id=? AND user_id=?",
                                (rid, user["id"])).fetchone()
        if existing:
            conn.execute("UPDATE automation_rules SET name=?, trigger_type=?, time_of_day=?, "
                         "action=?, enabled=? WHERE id=?",
                         (snap["name"], snap["trigger_type"], snap["time_of_day"],
                          snap["action"], snap["enabled"], rid))
        else:
            conn.execute(
                "INSERT INTO automation_rules (id, user_id, name, trigger_type, time_of_day, action, enabled) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (rid, user["id"], snap["name"], snap["trigger_type"], snap["time_of_day"],
                 snap["action"], snap["enabled"]))
        conn.execute("DELETE FROM automation_undo WHERE id=?", (uid,))
        conn.commit()
        return ok({"restored_rule_id": rid})
    finally:
        conn.close()


# ---------------- approval queue + one-tap approval (487, 494) ----------------

def list_approvals(h, user, body, query, params):
    status = clean_str(query.get("status", ["pending"])[0], 20, name="status")
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT id, token, kind, summary, payload, status, expires_at, created_at "
            "FROM ai_previews WHERE user_id=? AND status=? ORDER BY id DESC LIMIT 100",
            (user["id"], status)).fetchall()
        return ok({"approvals": row_dicts(rows)})
    finally:
        conn.close()


def _approval_row(conn, user_id, aid):
    row = conn.execute("SELECT * FROM ai_previews WHERE id=?", (aid,)).fetchone()
    if row is None:
        raise LookupError("not found")
    if row["user_id"] != user_id:
        raise PermissionError("not yours")
    if row["status"] != "pending":
        raise ValueError("already handled")
    # (494) expires_at is stored in two formats (space vs "T") — compare
    # parsed datetimes, never the raw strings.
    _exp = parse_iso_dt(row["expires_at"])
    if _exp is not None and _exp < datetime.utcnow():
        conn.execute("UPDATE ai_previews SET status='expired' WHERE id=?", (aid,))
        conn.commit()
        raise ValueError("preview expired")
    return row


def _exec_v1_kind(conn, user, kind, payload):
    """The v1 preview kinds (implemented in server.py) -- executed inline
    here so one-tap approval works for them too."""
    if kind == "reminder_create":
        title = clean_str(payload.get("title"), 200, required=True, name="title")
        cur = conn.execute("INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
                           (user["id"], title, payload.get("due_at") or None))
        return {"reminder_id": cur.lastrowid}
    if kind == "expense_add":
        title = clean_str(payload.get("title"), 200, required=True, name="title")
        amount = clean_float(payload.get("amount"), "amount", minimum=0)
        cur = conn.execute("INSERT INTO expenses (user_id, title, amount, category) VALUES (?, ?, ?, ?)",
                           (user["id"], title, amount, payload.get("category") or "general"))
        return {"expense_id": cur.lastrowid}
    if kind == "post_create":
        body_txt = clean_str(payload.get("body"), 5000, required=True, name="body")
        cur = conn.execute("INSERT INTO posts (user_id, body, audience) VALUES (?, ?, ?)",
                           (user["id"], body_txt, payload.get("audience") or "friends"))
        return {"post_id": cur.lastrowid}
    if kind == "message_send":
        to_id = clean_int(payload.get("to_user_id"), "to_user_id")
        body_txt = clean_str(payload.get("body"), 5000, required=True, name="body")
        cur = conn.execute("INSERT INTO messages (from_id, to_id, body) VALUES (?, ?, ?)",
                           (user["id"], to_id, body_txt))
        return {"message_id": cur.lastrowid}
    return None


def approve_one(h, user, body, query, params):
    """494: one tap, no extra confirm -- executes the already-previewed action."""
    aid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        row = _approval_row(conn, user["id"], aid)
        payload = json.loads(row["payload"] or "{}")
        result = _exec_v1_kind(conn, user, row["kind"], payload)
        if result is None:
            import modules as _mods
            result = _mods.execute_preview(conn, user, row["kind"], payload)
        if result is None:
            raise ValueError("unknown preview kind: %s" % row["kind"])
        conn.execute("UPDATE ai_previews SET status='executed' WHERE id=?", (aid,))
        audit_action(conn, user["id"], "ai_approve", "kind=%s one-tap" % row["kind"])
        conn.commit()
        return ok({"executed": True, "result": result})
    finally:
        conn.close()


def reject_one(h, user, body, query, params):
    aid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        row = _approval_row(conn, user["id"], aid)
        conn.execute("UPDATE ai_previews SET status='rejected' WHERE id=?", (aid,))
        audit_action(conn, user["id"], "ai_reject", "kind=%s one-tap" % row["kind"])
        conn.commit()
        return ok({"executed": False})
    finally:
        conn.close()

# ---------------- family shared access (488) ----------------

def list_family(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM automation_family WHERE user_id=? ORDER BY member_name",
                            (user["id"],)).fetchall()
        return ok({"family": row_dicts(rows),
                   "roles": FAMILY_ROLES,
                   "note_bn": "ভূমিকা শুধু এই অ্যাপের ভেতরে প্রযোজ্য — সদস্যের আলাদা অ্যাকাউন্ট লাগে, টাকা/সেটিংস বদলাতে অনুমোদন লাগে।",
                   "note_en": "Roles apply inside this app only — members need their own account, and money/settings changes still need approval."})
    finally:
        conn.close()


def add_family(h, user, body, query, params):
    name = clean_str(body.get("member_name"), 100, required=True, name="member_name")
    role = clean_enum(body.get("role"), FAMILY_ROLES, name="role", default="viewer")
    conn = db.get_conn()
    try:
        cur = conn.execute("INSERT INTO automation_family (user_id, member_name, role) VALUES (?, ?, ?)",
                           (user["id"], name, role))
        conn.commit()
        row = conn.execute("SELECT * FROM automation_family WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"member": dict(row)}, 201)
    finally:
        conn.close()


def update_family(h, user, body, query, params):
    fid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        # (488) Existence first (missing id -> 404, not 400), then a
        # partial update: PUT {role: "editor"} must not demand
        # member_name, and absent fields keep the row's values.
        row = own_row(conn, "automation_family", fid, user["id"])
        name = row["member_name"]
        if body.get("member_name") is not None:
            name = clean_str(body.get("member_name"), 100, required=True, name="member_name")
        role = row["role"]
        if body.get("role") is not None:
            role = clean_enum(body.get("role"), FAMILY_ROLES, name="role")
        active = row["active"]
        if body.get("active") is not None:
            active = 1 if _bool(body.get("active"), True) else 0
        conn.execute("UPDATE automation_family SET member_name=?, role=?, active=? WHERE id=?",
                     (name, role, active, fid))
        conn.commit()
        row = conn.execute("SELECT * FROM automation_family WHERE id=?", (fid,)).fetchone()
        return ok({"member": dict(row)})
    finally:
        conn.close()


def delete_family(h, user, body, query, params):
    fid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        own_row(conn, "automation_family", fid, user["id"])
        conn.execute("DELETE FROM automation_family WHERE id=?", (fid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


# ---------------- security alerts + anomaly scan (490) ----------------

def _add_alert(conn, user_id, kind, detail):
    """Dedupe: don't re-create the same open alert within 7 days."""
    dup = conn.execute(
        "SELECT id FROM automation_alerts WHERE user_id=? AND kind=? AND detail=? "
        "AND status='open' AND created_at >= datetime('now', '-7 days')",
        (user_id, kind, detail)).fetchone()
    if dup:
        return False
    conn.execute("INSERT INTO automation_alerts (user_id, kind, detail) VALUES (?, ?, ?)",
                 (user_id, kind, detail))
    return True


def _run_security_scan(conn, user_id):
    """Detectors on the user's own data only: new login IPs, expense
    spikes, recently granted sensitive permissions."""
    found = 0
    if _has_table(conn, "safety_logins"):
        ips = conn.execute(
            "SELECT ip, MIN(created_at) first_seen, COUNT(*) c FROM safety_logins "
            "WHERE user_id=? GROUP BY ip", (user_id,)).fetchall()
        recent = [r for r in ips if r["first_seen"] >=
                  (datetime.utcnow() - timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S")]
        if len(ips) > 1 and recent:
            for r in recent:
                if _add_alert(conn, user_id, "new_login_ip",
                              "New login IP in the last 7 days: %s (%d logins)" % (r["ip"], r["c"])):
                    found += 1
    rows = conn.execute("SELECT id, title, amount FROM expenses WHERE user_id=? "
                        "AND created_at >= datetime('now', '-30 days')", (user_id,)).fetchall()
    if len(rows) >= 3:
        mean = sum(r["amount"] for r in rows) / len(rows)
        for r in rows:
            if mean > 0 and r["amount"] > 3 * mean:
                if _add_alert(conn, user_id, "expense_spike",
                              "Unusual expense: %s — %.0f (average %.0f)" % (r["title"], r["amount"], mean)):
                    found += 1
    for r in conn.execute(
            "SELECT scope, level FROM automation_permissions WHERE user_id=? AND granted=1 "
            "AND created_at >= datetime('now', '-7 days')", (user_id,)).fetchall():
        if _add_alert(conn, user_id, "permission_granted",
                      "Permission granted in the last 7 days: %s (%s)" % (r["scope"], r["level"])):
            found += 1
    audit_action(conn, user_id, "security_scan", "new_alerts=%d" % found)
    return found


def list_alerts(h, user, body, query, params):
    status = clean_str(query.get("status", [""])[0], 20, name="status")
    conn = db.get_conn()
    try:
        sql = "SELECT * FROM automation_alerts WHERE user_id=?"
        args = [user["id"]]
        if status:
            if status not in ("open", "acked"):
                raise ValueError("unknown status")
            sql += " AND status=?"
            args.append(status)
        sql += " ORDER BY id DESC LIMIT 100"
        return ok({"alerts": row_dicts(conn.execute(sql, args).fetchall())})
    finally:
        conn.close()


def security_scan(h, user, body, query, params):
    conn = db.get_conn()
    try:
        found = _run_security_scan(conn, user["id"])
        conn.commit()
        return ok({"new_alerts": found})
    finally:
        conn.close()


def ack_alert(h, user, body, query, params):
    aid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        own_row(conn, "automation_alerts", aid, user["id"])
        conn.execute("UPDATE automation_alerts SET status='acked' WHERE id=?", (aid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


# ---------------- own-app connections & webhooks (491) ----------------

def list_connections(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT id, name, url, events, enabled, created_at "
                            "FROM automation_connections WHERE user_id=? ORDER BY name",
                            (user["id"],)).fetchall()
        logs = row_dicts(conn.execute(
            "SELECT * FROM automation_webhook_logs WHERE user_id=? ORDER BY id DESC LIMIT 20",
            (user["id"],)).fetchall())
        return ok({"connections": row_dicts(rows), "recent_deliveries": logs,
                   "note_bn": "কোনো পেইড থার্ড-পার্টি AI সেবা ব্যবহার হয় না — শুধু আপনার দেওয়া URL-এ বার্তা যায়।",
                   "note_en": "No paid third-party AI service is used — only your own URL receives events."})
    finally:
        conn.close()


def add_connection(h, user, body, query, params):
    name = clean_str(body.get("name"), 100, required=True, name="name")
    url = clean_str(body.get("url"), 500, required=True, name="url")
    if not (url.startswith("http://") or url.startswith("https://")):
        raise ValueError("url must start with http:// or https://")
    events = body.get("events") or []
    if not isinstance(events, list) or not all(isinstance(e, str) for e in events):
        raise ValueError("events must be a list of strings")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO automation_connections (user_id, name, url, events, token) "
            "VALUES (?, ?, ?, ?, ?)",
            (user["id"], name, url, json.dumps(events, ensure_ascii=False), secrets.token_hex(16)))
        conn.commit()
        row = conn.execute("SELECT id, name, url, events, token, enabled, created_at "
                           "FROM automation_connections WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"connection": dict(row)}, 201)
    finally:
        conn.close()


def delete_connection(h, user, body, query, params):
    cid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        own_row(conn, "automation_connections", cid, user["id"])
        conn.execute("DELETE FROM automation_connections WHERE id=?", (cid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


def test_connection(h, user, body, query, params):
    """Send one test event to the user's own URL (only on their tap) and
    log the result. No secret is ever sent in the test payload."""
    cid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        row = own_row(conn, "automation_connections", cid, user["id"])
        req = urllib.request.Request(
            row["url"], data=json.dumps({"event": "test", "app": "Personal Life AI Agent"}).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                status, detail = "ok", "HTTP %d" % resp.status
        except Exception as e:
            status, detail = "failed", str(e)[:300]
        conn.execute("INSERT INTO automation_webhook_logs (user_id, connection_id, status, detail) "
                     "VALUES (?, ?, ?, ?)", (user["id"], cid, status, detail))
        conn.commit()
        return ok({"status": status, "detail": detail})
    finally:
        conn.close()


# ---------------- shortcuts + widget data (492) ----------------

def list_shortcuts(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM automation_shortcuts WHERE user_id=? ORDER BY label",
                            (user["id"],)).fetchall()
        return ok({"shortcuts": row_dicts(rows)})
    finally:
        conn.close()


def add_shortcut(h, user, body, query, params):
    label = clean_str(body.get("label"), 100, required=True, name="label")
    action = clean_enum(body.get("action"), SHORTCUT_ACTIONS, name="action")
    target = clean_str(body.get("target"), 200, name="target")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO automation_shortcuts (user_id, label, action, target) VALUES (?, ?, ?, ?)",
            (user["id"], label, action, target))
        conn.commit()
        row = conn.execute("SELECT * FROM automation_shortcuts WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"shortcut": dict(row)}, 201)
    finally:
        conn.close()


def delete_shortcut(h, user, body, query, params):
    sid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        own_row(conn, "automation_shortcuts", sid, user["id"])
        conn.execute("DELETE FROM automation_shortcuts WHERE id=?", (sid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


def widget_data(h, user, body, query, params):
    """492: the data a home-screen widget would show -- no native widget
    exists in a web app, so this is the same data as JSON + shortcuts."""
    conn = db.get_conn()
    try:
        today = conn.execute("SELECT date('now', '+6 hours') d").fetchone()["d"]
        tasks = row_dicts(conn.execute(
            "SELECT id, title, due_at FROM reminders WHERE user_id=? AND done=0 "
            "AND (due_at LIKE ? OR due_at IS NULL) ORDER BY due_at LIMIT 5",
            (user["id"], today + "%")).fetchall())
        pending = conn.execute(
            "SELECT COUNT(*) c FROM ai_previews WHERE user_id=? AND status='pending'",
            (user["id"],)).fetchone()["c"]
        nxt = None
        if _has_table(conn, "calendar_events"):
            r = conn.execute(
                "SELECT title, event_date, start_time FROM calendar_events WHERE user_id=? "
                "AND event_date>=? ORDER BY event_date, start_time LIMIT 1",
                (user["id"], today)).fetchone()
            nxt = dict(r) if r else None
        shortcuts = row_dicts(conn.execute(
            "SELECT * FROM automation_shortcuts WHERE user_id=? ORDER BY label",
            (user["id"],)).fetchall())
        return ok({"today_tasks": tasks, "pending_approvals": pending,
                   "next_event": nxt, "shortcuts": shortcuts})
    finally:
        conn.close()


# ---------------- scheduled reports (493) ----------------

def _build_report(conn, user_id, rtype, lang):
    if rtype == "expenses":
        total = conn.execute(
            "SELECT COALESCE(SUM(amount),0) t FROM expenses WHERE user_id=? "
            "AND created_at >= datetime('now', '-7 days')", (user_id,)).fetchone()["t"]
        rows = conn.execute(
            "SELECT category, COALESCE(SUM(amount),0) t FROM expenses WHERE user_id=? "
            "AND created_at >= datetime('now', '-7 days') GROUP BY category ORDER BY t DESC",
            (user_id,)).fetchall()
        lines = ["Weekly expenses: %.0f" % total] + \
            ["- %s: %.0f" % (r["category"], r["t"]) for r in rows]
        return "\n".join(lines) or "Weekly expenses: 0"
    if rtype == "tasks":
        done = conn.execute(
            "SELECT COUNT(*) c FROM reminders WHERE user_id=? AND done=1 "
            "AND created_at >= datetime('now', '-7 days')", (user_id,)).fetchone()["c"]
        pending = conn.execute(
            "SELECT COUNT(*) c FROM reminders WHERE user_id=? AND done=0", (user_id,)).fetchone()["c"]
        return "Weekly tasks: %d done, %d still pending." % (done, pending)
    if rtype == "health":
        n = 0
        if _has_table(conn, "health_logs"):
            n = conn.execute("SELECT COUNT(*) c FROM health_logs WHERE user_id=? "
                             "AND created_at >= datetime('now', '-7 days')", (user_id,)).fetchone()["c"]
        return "Weekly health: %d log entries in the last 7 days." % n
    return _build_report(conn, user_id, "expenses", lang) + "\n" + \
        _build_report(conn, user_id, "tasks", lang)


def list_reports(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM automation_reports WHERE user_id=? ORDER BY id",
                            (user["id"],)).fetchall()
        return ok({"reports": row_dicts(rows), "types": REPORT_TYPES})
    finally:
        conn.close()


def add_report(h, user, body, query, params):
    rtype = clean_enum(body.get("type"), REPORT_TYPES, name="type", default="weekly")
    repeat = clean_enum(body.get("repeat"), ["once", "daily", "weekly"],
                        name="repeat", default="weekly")
    nxt = clean_str(body.get("next_run"), 19, name="next_run")
    if nxt:
        try:
            datetime.strptime(nxt, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            raise ValueError("next_run must be YYYY-MM-DD HH:MM:SS")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO automation_reports (user_id, type, repeat, next_run) VALUES (?, ?, ?, ?)",
            (user["id"], rtype, repeat, nxt or None))
        rid = cur.lastrowid
        if nxt:
            schedule_job(conn, user["id"], "automation_scheduled_report",
                         {"report_id": rid}, nxt, repeat)
        conn.commit()
        row = conn.execute("SELECT * FROM automation_reports WHERE id=?", (rid,)).fetchone()
        return ok({"report": dict(row)}, 201)
    finally:
        conn.close()


def delete_report(h, user, body, query, params):
    rid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        own_row(conn, "automation_reports", rid, user["id"])
        conn.execute("DELETE FROM automation_reports WHERE id=?", (rid,))
        conn.execute("DELETE FROM scheduler_jobs WHERE user_id=? AND kind='automation_scheduled_report' "
                     "AND payload LIKE ?", (user["id"], '%"report_id": ' + str(rid) + '%'))
        conn.execute("DELETE FROM scheduler_jobs WHERE user_id=? AND kind='automation_scheduled_report' "
                     "AND payload LIKE ?", (user["id"], '%"report_id":' + str(rid) + '%'))
        conn.commit()
        return ok({})
    finally:
        conn.close()


def generate_report(h, user, body, query, params):
    rid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        rep = own_row(conn, "automation_reports", rid, user["id"])
        text = _build_report(conn, user["id"], rep["type"], _lang(user))
        cur = conn.execute(
            "INSERT INTO automation_generated_reports (user_id, report_id, text) VALUES (?, ?, ?)",
            (user["id"], rid, text))
        conn.commit()
        return ok({"generated_id": cur.lastrowid, "text": text,
                   "note_bn": "রিপোর্ট সংরক্ষিত হয়েছে — শেয়ার করতে অনুমোদন লাগবে।",
                   "note_en": "Report saved — sharing it needs your approval."})
    finally:
        conn.close()


def list_generated_reports(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM automation_generated_reports WHERE user_id=? ORDER BY id DESC "
            "LIMIT ? OFFSET ?", (user["id"], limit, offset)).fetchall()
        return ok({"reports": row_dicts(rows)})
    finally:
        conn.close()


# ---------------- emergency mode (495) ----------------

def get_emergency(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = conn.execute("SELECT * FROM automation_emergency WHERE user_id=?",
                           (user["id"],)).fetchone()
        d = dict(row) if row else {"active": 0, "trusted_names": "",
                                   "location_note": "", "health_note": ""}
        d["active"] = bool(d["active"])
        return ok({"emergency": d,
                   "note_bn": "জরুরি মোড চালু করলেও বার্তা নিজে থেকে যায় না — প্রিভিউ দেখে অনুমোদন দিতে হয়।",
                   "note_en": "Even in emergency mode nothing is sent by itself — approve the preview first."})
    finally:
        conn.close()


def save_emergency(h, user, body, query, params):
    active = 1 if _bool(body.get("active"), False) else 0
    trusted = clean_str(body.get("trusted_names"), 500, name="trusted_names")
    loc = clean_str(body.get("location_note"), 500, name="location_note")
    health = clean_str(body.get("health_note"), 500, name="health_note")
    conn = db.get_conn()
    try:
        conn.execute(
            "INSERT INTO automation_emergency (user_id, active, trusted_names, location_note, health_note) "
            "VALUES (?, ?, ?, ?, ?) ON CONFLICT(user_id) DO UPDATE SET active=excluded.active, "
            "trusted_names=excluded.trusted_names, location_note=excluded.location_note, "
            "health_note=excluded.health_note, updated_at=datetime('now')",
            (user["id"], active, trusted, loc, health))
        audit_action(conn, user["id"], "emergency_save", "active=%d" % active)
        conn.commit()
        return ok({"emergency": {"active": bool(active), "trusted_names": trusted,
                                 "location_note": loc, "health_note": health}})
    finally:
        conn.close()


def activate_emergency(h, user, body, query, params):
    """495: build the alert draft (who, what info) as a preview. The
    executor only logs the approved alert -- the app cannot SMS/call."""
    conn = db.get_conn()
    try:
        row = conn.execute("SELECT * FROM automation_emergency WHERE user_id=?",
                           (user["id"],)).fetchone()
        trusted = (row["trusted_names"] if row else "") or ""
        loc = (row["location_note"] if row else "") or ""
        health = (row["health_note"] if row else "") or ""
        lang = _lang(user)
        msg = ("জরুরি সাহায্য দরকার! অবস্থান: %s। স্বাস্থ্য তথ্য: %s। বিশ্বস্ত ব্যক্তি: %s।"
               if lang == "bn" else
               "I need emergency help! Location: %s. Health info: %s. Trusted people: %s.") % (
                   loc or "—", health or "—", trusted or "—")
        summary = ("জরুরি সতর্কতা: %s" % msg if lang == "bn"
                   else "Emergency alert: %s" % msg)
        preview = _create_preview(conn, user["id"], "automation_emergency_alert", summary,
                                  {"message": msg, "contacts": trusted})
        conn.commit()
        return ok({"message": msg, "preview": preview,
                   "note_bn": "অনুমোদন দিলে শুধু লগে লেখা হবে — ফোন/SMS এই অ্যাপ পাঠাতে পারে না, ৯৯৯-এ কল করুন।",
                   "note_en": "Approving only logs the alert — this app cannot call/SMS; call 999."})
    finally:
        conn.close()


# ---------------- bills (497) ----------------

def list_bills(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM automation_bills WHERE user_id=? ORDER BY due_day, name",
                            (user["id"],)).fetchall()
        return ok({"bills": row_dicts(rows)})
    finally:
        conn.close()


def add_bill(h, user, body, query, params):
    name = clean_str(body.get("name"), 100, required=True, name="name")
    amount = clean_float(body.get("amount"), "amount", minimum=0)
    due_day = clean_int(body.get("due_day"), "due_day", minimum=1, maximum=31, default=1)
    method = clean_enum(body.get("method"), BILL_METHODS, name="method", default="other")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO automation_bills (user_id, name, amount, due_day, method) VALUES (?, ?, ?, ?, ?)",
            (user["id"], name, amount, due_day, method))
        conn.commit()
        row = conn.execute("SELECT * FROM automation_bills WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"bill": dict(row)}, 201)
    finally:
        conn.close()


def update_bill(h, user, body, query, params):
    bid = clean_int(params.get("id"), "id")
    name = clean_str(body.get("name"), 100, required=True, name="name")
    amount = clean_float(body.get("amount"), "amount", minimum=0)
    due_day = clean_int(body.get("due_day"), "due_day", minimum=1, maximum=31, default=1)
    method = clean_enum(body.get("method"), BILL_METHODS, name="method", default="other")
    paid = 1 if _bool(body.get("paid"), False) else 0
    conn = db.get_conn()
    try:
        own_row(conn, "automation_bills", bid, user["id"])
        conn.execute("UPDATE automation_bills SET name=?, amount=?, due_day=?, method=?, paid=? WHERE id=?",
                     (name, amount, due_day, method, paid, bid))
        conn.commit()
        row = conn.execute("SELECT * FROM automation_bills WHERE id=?", (bid,)).fetchone()
        return ok({"bill": dict(row)})
    finally:
        conn.close()


def delete_bill(h, user, body, query, params):
    bid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        own_row(conn, "automation_bills", bid, user["id"])
        conn.execute("DELETE FROM automation_bills WHERE id=?", (bid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


def bills_due_list(h, user, body, query, params):
    """497: bills due in the next 7 days (by day-of-month) + a payment
    DRAFT preview for each -- never an auto-payment."""
    conn = db.get_conn()
    try:
        today = datetime.utcnow().day
        rows = conn.execute("SELECT * FROM automation_bills WHERE user_id=? AND paid=0 "
                            "ORDER BY due_day", (user["id"],)).fetchall()
        due = []
        for r in rows:
            days_left = (r["due_day"] - today) % 31
            if days_left <= 7:
                d = dict(r)
                d["days_left"] = days_left
                due.append(d)
        previews = []
        lang = _lang(user)
        for d in due:
            summary = ("বিলের খসড়া: %s — %.0f টাকা (%s)" % (d["name"], d["amount"], d["method"])
                       if lang == "bn" else
                       "Bill draft: %s — %.0f (%s)" % (d["name"], d["amount"], d["method"]))
            previews.append(_create_preview(
                conn, user["id"], "automation_bill_draft", summary,
                {"bill_id": d["id"], "name": d["name"], "amount": d["amount"],
                 "method": d["method"]}))
        conn.commit()
        return ok({"due": due, "previews": previews,
                   "note_bn": "এগুলো শুধু খসড়া — অনুমোদন ছাড়া কোনো টাকা কাটা হয় না।",
                   "note_en": "Drafts only — no money moves without your approval."})
    finally:
        conn.close()


def schedule_bill_reminder(h, user, body, query, params):
    """497 — schedule a reminder for a bill: a payment-DRAFT preview is
    created the day before its due day (monthly). Nothing is ever paid."""
    conn = db.get_conn()
    try:
        row = own_row(conn, "automation_bills", clean_int(params.get("id"), "id", minimum=1), user["id"])
        if row["paid"]:
            raise ValueError("this bill is already marked paid")
        today = datetime.now()
        due_day = int(row["due_day"] or 1)
        run = today.replace(day=min(due_day, 28), hour=9, minute=0, second=0, microsecond=0)
        if run <= today:
            nxt = (today.replace(day=1) + timedelta(days=32)).replace(day=1)
            run = nxt.replace(day=min(due_day, 28), hour=9, minute=0, second=0, microsecond=0)
        run_at = run.strftime("%Y-%m-%d %H:%M:%S")
        # The scheduler has no monthly repeat, so this is a one-off job and
        # _sched_bill_reminder re-schedules itself for the next month.
        job = schedule_job(conn, user["id"], "automation_bill_reminder",
                           {"bill_id": row["id"]}, run_at, "once")
        conn.commit()
        return ok({"job_id": job, "run_at": run_at, "bill": dict(row),
                   "note_bn": "নির্ধারিত সময়ে শুধু বিলের খসড়ার প্রিভিউ আসবে — টাকা কাটা হবে না।",
                   "note_en": "At that time only a bill-draft preview arrives — no money moves."})
    finally:
        conn.close()


# ---------------------------------------------------------------- 481 home routines
ROUTINE_TRIGGERS = ("arrive", "bedtime", "leaving")


def _routine_view(row):
    d = dict(row)
    try:
        d["devices"] = json.loads(d.get("devices") or "[]")
    except Exception:
        d["devices"] = []
    return d


def list_home_routines(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM automation_home_routines WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        return ok({"items": [_routine_view(r) for r in rows],
                   "note_bn": "রুটিন শুধু পরিকল্পনা — কোনো ডিভাইস চালানো হয় না।",
                   "note_en": "Routines are plans only — no device is switched."})
    finally:
        conn.close()


def create_home_routine(h, user, body, query, params):
    """481 — a home routine plan: when you arrive / go to bed / leave,
    which registered device should be in which state. A plan only — the
    devices themselves never move from here."""
    name = clean_str(body.get("name"), 100, required=True, name="name")
    trigger = clean_enum(body.get("trigger"), ROUTINE_TRIGGERS, "trigger", default="arrive")
    remind = clean_str(body.get("remind_time"), 5, name="remind_time") or "18:00"
    if not re.match(r"^\d{2}:\d{2}$", remind):
        raise ValueError("remind_time must be HH:MM")
    note = clean_str(body.get("note"), 500, name="note")
    devices = body.get("devices")
    if not isinstance(devices, list):
        raise ValueError("devices is required: [{device_id, state}]")
    conn = db.get_conn()
    try:
        wanted = []
        for d in devices:
            did = clean_int(d.get("device_id"), "device_id", minimum=1)
            state = clean_enum(d.get("state"), ("on", "off"), "state")
            dev = own_row(conn, "automation_home_devices", did, user["id"])
            wanted.append({"device_id": did, "name": dev["name"], "room": dev.get("room") or "",
                           "state": state, "current_state": dev.get("state") or "off"})
        cur = conn.execute(
            "INSERT INTO automation_home_routines (user_id, name, trigger, remind_time, devices, note)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], name, trigger, remind, json.dumps(wanted, ensure_ascii=False), note))
        conn.commit()
        return ok({"item": _routine_view(conn.execute("SELECT * FROM automation_home_routines WHERE id=?",
                                                      (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def get_home_routine(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"item": _routine_view(own_row(conn, "automation_home_routines",
                                                  clean_int(params.get("id"), "id", minimum=1), user["id"]))})
    finally:
        conn.close()


def update_home_routine(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = own_row(conn, "automation_home_routines", clean_int(params.get("id"), "id", minimum=1), user["id"])
        sets, args = [], []
        if body.get("name") is not None:
            sets.append("name=?"); args.append(clean_str(body.get("name"), 100, required=True, name="name"))
        if body.get("trigger") is not None:
            sets.append("trigger=?"); args.append(clean_enum(body.get("trigger"), ROUTINE_TRIGGERS, "trigger"))
        if body.get("remind_time") is not None:
            rt = clean_str(body.get("remind_time"), 5, name="remind_time")
            if not re.match(r"^\d{2}:\d{2}$", rt or ""):
                raise ValueError("remind_time must be HH:MM")
            sets.append("remind_time=?"); args.append(rt)
        if not sets:
            raise ValueError("nothing to update")
        conn.execute("UPDATE automation_home_routines SET %s WHERE id=?" % ", ".join(sets), args + [row["id"]])
        conn.commit()
        return ok({"item": _routine_view(conn.execute("SELECT * FROM automation_home_routines WHERE id=?",
                                                      (row["id"],)).fetchone())})
    finally:
        conn.close()


def delete_home_routine(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = own_row(conn, "automation_home_routines", clean_int(params.get("id"), "id", minimum=1), user["id"])
        conn.execute("DELETE FROM automation_home_routines WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def plan_home_routine(h, user, body, query, params):
    """481 — preview what a routine WOULD do: per device, current state
    vs desired state. Changing a device still goes through the normal
    preview-approve flow per device."""
    conn = db.get_conn()
    try:
        row = _routine_view(own_row(conn, "automation_home_routines",
                                     clean_int(params.get("id"), "id", minimum=1), user["id"]))
        plan = []
        for d in row["devices"]:
            dev = conn.execute("SELECT * FROM automation_home_devices WHERE id=? AND user_id=?",
                               (d["device_id"], user["id"])).fetchone()
            cur = (dict(dev).get("state") or "off") if dev else "unknown"
            plan.append({"device_id": d["device_id"], "name": d.get("name"),
                         "room": d.get("room"), "current": cur, "desired": d["state"],
                         "would_change": cur != d["state"]})
        return ok({"routine": row["name"], "trigger": row["trigger"], "plan": plan,
                   "note_bn": "প্রিভিউ মাত্র — কোনো ডিভাইসের অবস্থা বদলায়নি।",
                   "note_en": "Preview only — no device state changed."})
    finally:
        conn.close()


def _exec_home_routine_reminder(conn, user, payload):
    rid = clean_int(payload.get("routine_id"), "routine_id")
    row = conn.execute("SELECT * FROM automation_home_routines WHERE id=? AND user_id=?",
                       (rid, user["id"])).fetchone()
    if row is None:
        return {"skipped": True, "reason": "routine gone"}
    title = "Home routine: %s (%s) — check the plan" % (row["name"], row["trigger"])
    conn.execute("INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
                 (user["id"], title, payload.get("run_at")))
    conn.commit()
    return {"reminder_created": True, "title": title}


def schedule_home_routine(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = own_row(conn, "automation_home_routines", clean_int(params.get("id"), "id", minimum=1), user["id"])
        run_at = clean_str(body.get("run_at"), 20, name="run_at")
        if not run_at:
            run_at = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d ") + (row["remind_time"] or "18:00") + ":00"
        repeat = clean_enum(body.get("repeat"), ("once", "daily"), "repeat", default="daily")
        job = schedule_job(conn, user["id"], "home_routine_reminder",
                           {"routine_id": row["id"], "run_at": run_at}, run_at, repeat)
        conn.commit()
        return ok({"job_id": job, "run_at": run_at,
                   "note_en": "A reminder will fire at that time — it only reminds you to check the plan."})
    finally:
        conn.close()


# ---------------------------------------------------------------- 466 / 482 sync centre
def sync_status(h, user, body, query, params):
    """466/482 — sync status across your devices: this server holds ONE
    copy of your data, so every device that signs in sees the same data.
    The view lists your registered devices, the latest sync entries and
    how fresh each device is. Browser-tab state is not synced (and not
    claimed)."""
    conn = db.get_conn()
    try:
        devices = conn.execute("SELECT id, name, kind, last_seen FROM voice_devices"
                               " WHERE user_id=? ORDER BY last_seen DESC", (user["id"],)).fetchall()
        logs = conn.execute("SELECT * FROM automation_sync_log WHERE user_id=? ORDER BY id DESC LIMIT 10",
                            (user["id"],)).fetchall()
        total = conn.execute("SELECT COUNT(*) FROM reminders WHERE user_id=? AND done=0",
                             (user["id"],)).fetchone()[0]
        return ok({"devices": row_dicts(devices), "recent_sync_log": row_dicts(logs),
                   "pending_reminders": total,
                   "note_bn": "একই অ্যাকাউন্টে সব ডিভাইসে একই তথ্য — ডেটা সার্ভারেই থাকে। ব্রাউজারের ট্যাবের অবস্থা সিঙ্ক হয় না।",
                   "note_en": "One account, same data on every device — the data lives on the server. Browser-tab state is not synced."})
    finally:
        conn.close()


def sync_preview(h, user, body, query, params):
    """482 — change preview: what has changed in your account since a
    time you give (audit log). Approve a sync only after seeing this."""
    since = clean_str((query.get("since") or [""])[0], 30, name="since")
    conn = db.get_conn()
    try:
        if since:
            rows = conn.execute("SELECT action, detail, created_at FROM audit_log WHERE user_id=? AND created_at >= ?"
                                " ORDER BY created_at DESC LIMIT 100", (user["id"], since)).fetchall()
        else:
            rows = conn.execute("SELECT action, detail, created_at FROM audit_log WHERE user_id=?"
                                " ORDER BY created_at DESC LIMIT 50", (user["id"],)).fetchall()
        return ok({"since": since or None, "changes": row_dicts(rows),
                   "note_bn": "এই পরিবর্তনগুলোই সিঙ্ক হবে — অনুমোদনের আগে দেখে নিন।",
                   "note_en": "These are the changes that would sync — review before approving."})
    finally:
        conn.close()


def sync_refresh(h, user, body, query, params):
    """482 — manual refresh: records a sync entry for this device and
    returns the fresh counts. No data is invented — it just re-reads."""
    device = clean_str(body.get("device"), 100, required=True, name="device")
    conn = db.get_conn()
    try:
        cur = conn.execute("INSERT INTO automation_sync_log (user_id, device, items) VALUES (?, ?, ?)",
                           (user["id"], device, "manual refresh"))
        existing = conn.execute("SELECT id FROM voice_devices WHERE user_id=? AND name=?",
                                (user["id"], device)).fetchone()
        if existing:
            conn.execute("UPDATE voice_devices SET last_seen=datetime('now') WHERE id=?", (existing["id"],))
        else:
            conn.execute("INSERT INTO voice_devices (user_id, name, kind) VALUES (?, ?, 'manual')",
                         (user["id"], device))
        conn.commit()
        counts = {}
        for tbl in ("reminders", "tasks"):
            try:
                counts[tbl] = conn.execute("SELECT COUNT(*) FROM %s WHERE user_id=?" % tbl,
                                           (user["id"],)).fetchone()[0]
            except Exception:
                counts[tbl] = None
        return ok({"sync_entry_id": cur.lastrowid, "device": device, "counts": counts,
                   "note_en": "Refreshed — your data is re-read from the server, nothing invented."})
    finally:
        conn.close()


def notifications_inbox(h, user, body, query, params):
    """466 — in-app notification inbox: undone reminders + open automation
    alerts + scheduled jobs due today. Nothing is pushed to a phone."""
    conn = db.get_conn()
    try:
        rems = conn.execute("SELECT id, title, due_at FROM reminders WHERE user_id=? AND done=0"
                            " ORDER BY due_at ASC LIMIT 20", (user["id"],)).fetchall()
        alerts = conn.execute("SELECT id, kind, detail, created_at FROM automation_alerts"
                              " WHERE user_id=? AND status='open' ORDER BY id DESC LIMIT 20",
                              (user["id"],)).fetchall()
        return ok({"reminders": row_dicts(rems), "alerts": row_dicts(alerts),
                   "note_bn": "অ্যাপের ভেতরের নোটিফিকেশন — ফোনে কিছু পাঠানো হয় না।",
                   "note_en": "In-app notifications only — nothing is pushed to your phone."})
    finally:
        conn.close()

# ---------------- location-based automation (498) ----------------

def list_places(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM automation_places WHERE user_id=? ORDER BY name",
                            (user["id"],)).fetchall()
        return ok({"places": row_dicts(rows)})
    finally:
        conn.close()


def add_place(h, user, body, query, params):
    name = clean_str(body.get("name"), 100, required=True, name="name")
    lat = clean_float(body.get("lat"), "lat", minimum=-90, maximum=90)
    lon = clean_float(body.get("lon"), "lon", minimum=-180, maximum=180)
    radius = clean_int(body.get("radius_m"), "radius_m", minimum=10, maximum=100000, default=200)
    action_text = clean_str(body.get("action_text"), 500, required=True, name="action_text")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO automation_places (user_id, name, lat, lon, radius_m, action_text) "
            "VALUES (?, ?, ?, ?, ?, ?)", (user["id"], name, lat, lon, radius, action_text))
        conn.commit()
        row = conn.execute("SELECT * FROM automation_places WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"place": dict(row)}, 201)
    finally:
        conn.close()


def delete_place(h, user, body, query, params):
    pid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        own_row(conn, "automation_places", pid, user["id"])
        conn.execute("DELETE FROM automation_places WHERE id=?", (pid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


def location_check(h, user, body, query, params):
    """498: given the user's current lat/lon (they share it on tap),
    find places within radius and create reminder PREVIEWS for matches."""
    lat = clean_float(body.get("lat"), "lat", minimum=-90, maximum=90)
    lon = clean_float(body.get("lon"), "lon", minimum=-180, maximum=180)
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM automation_places WHERE user_id=?",
                            (user["id"],)).fetchall()
        matches, previews = [], []
        lang = _lang(user)
        for r in rows:
            dist = _haversine_m(lat, lon, r["lat"], r["lon"])
            if dist <= r["radius_m"]:
                d = dict(r)
                d["distance_m"] = round(dist)
                matches.append(d)
                summary = ("%s: %s" % (r["name"], r["action_text"]) if lang == "bn"
                           else "%s: %s" % (r["name"], r["action_text"]))
                previews.append(_create_preview(
                    conn, user["id"], "reminder_create", summary,
                    {"title": r["action_text"], "due_at": None}))
        conn.commit()
        return ok({"matches": matches, "previews": previews,
                   "note_bn": "অবস্থান আপনি নিজে শেয়ার করলে তবেই দেখা হয় — ট্র্যাক করা হয় না।",
                   "note_en": "Location is only checked when you share it on tap — never tracked."})
    finally:
        conn.close()


# ---------------- integration marketplace (500) ----------------

def marketplace(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT key, enabled FROM automation_integrations WHERE user_id=?",
                            (user["id"],)).fetchall()
        enabled = {r["key"]: bool(r["enabled"]) for r in rows}
        items = [dict(m, enabled=enabled.get(m["key"], m["status"] == "built-in"))
                 for m in MARKETPLACE]
        return ok({"integrations": items})
    finally:
        conn.close()


def toggle_integration(h, user, body, query, params):
    key = clean_str(params.get("key"), 50, name="key")
    item = next((m for m in MARKETPLACE if m["key"] == key), None)
    if item is None:
        raise ValueError("unknown integration")
    enabled = 1 if _bool(body.get("enabled"), True) else 0
    conn = db.get_conn()
    try:
        conn.execute(
            "INSERT INTO automation_integrations (user_id, key, enabled) VALUES (?, ?, ?) "
            "ON CONFLICT(user_id, key) DO UPDATE SET enabled=excluded.enabled",
            (user["id"], key, enabled))
        conn.commit()
        return ok({"key": key, "enabled": bool(enabled), "status": item["status"],
                   "note_bn": "বাইরের সংযোগ এখনো তৈরি হয়নি — চালু করলেও আসল অ্যাকাউন্ট যুক্ত হবে না।" if item["status"] != "built-in" else "",
                   "note_en": "External connections are not built yet — toggling does not link a real account." if item["status"] != "built-in" else ""})
    finally:
        conn.close()


# ---------------- AI intents ----------------
AI_INTENTS = [
    {"name": "automation_morning", "bn": ["সকালের রুটিন", "সকালের রুল চালাও", "মর্নিং রুটিন"],
     "en": ["run my morning routine", "run my morning rules", "morning routine"],
     "fn": "ai_morning"},
    {"name": "automation_bill", "bn": ["বিল দিতে হবে", "বিলের খসড়া", "বিল পেমেন্ট"],
     "en": ["pay my bills", "bill payment draft", "bills due"],
     "fn": "ai_bill"},
    {"name": "automation_security", "bn": ["নিরাপত্তা পরীক্ষা", "সিকিউরিটি স্ক্যান"],
     "en": ["security scan", "check security", "any alerts"],
     "fn": "ai_security"},
]


def ai_morning(conn, user_id, message, lang):
    rules = conn.execute(
        "SELECT id, name, action FROM automation_rules WHERE user_id=? AND enabled=1 "
        "AND trigger_type IN ('time-of-day','daily')", (user_id,)).fetchall()
    if not rules:
        return {"intent": "automation_morning",
                "reply": ("সকালের কোনো রুল এখনো বানানো হয়নি — অটোমেশন পাতায় গিয়ে বানান।"
                          if lang == "bn" else
                          "You have no morning rules yet — create one on the Automation page."),
                "sources": [], "preview": None}
    names = ", ".join(r["name"] for r in rules)
    summary = ("সকালের রুল চালাব (%dটি): %s। অনুমতি দিলে চলবে।"
               if lang == "bn" else
               "Run your morning rules (%d): %s. Only after you approve.") % (len(rules), names)
    return {"intent": "automation_morning", "reply": summary, "sources": [],
            "preview": {"kind": "automation_run_morning", "summary": summary, "payload": {}}}


def ai_bill(conn, user_id, message, lang):
    rows = conn.execute("SELECT name, amount, due_day, method FROM automation_bills "
                        "WHERE user_id=? AND paid=0 ORDER BY due_day", (user_id,)).fetchall()
    if not rows:
        return {"intent": "automation_bill",
                "reply": ("কোনো বাকি বিল যোগ করা হয়নি — অটোমেশন পাতায় বিল যোগ করুন।"
                          if lang == "bn" else
                          "No unpaid bills added yet — add bills on the Automation page."),
                "sources": [], "preview": None}
    first = rows[0]
    summary = ("বিলের খসড়া: %s — %.0f টাকা (%s), মাসের %d তারিখ। অনুমতি দিলে খসড়া সংরক্ষণ হবে, টাকা কাটবে না।"
               if lang == "bn" else
               "Bill draft: %s — %.0f (%s), day %d of the month. Approving saves the draft; no money moves.") % (
                   first["name"], first["amount"], first["method"], first["due_day"])
    return {"intent": "automation_bill", "reply": summary, "sources": [],
            "preview": {"kind": "automation_bill_draft", "summary": summary,
                        "payload": {"name": first["name"], "amount": first["amount"],
                                    "method": first["method"], "due_day": first["due_day"]}}}


def ai_security(conn, user_id, message, lang):
    found = _run_security_scan(conn, user_id)
    conn.commit()
    reply = ("নিরাপত্তা স্ক্যান শেষ: %dটি নতুন সতর্কতা। অটোমেশন পাতায় দেখুন।"
             if lang == "bn" else
             "Security scan done: %d new alerts. See them on the Automation page.") % found
    return {"intent": "automation_security", "reply": reply, "sources": [], "preview": None}


def _exec_run_morning(conn, user, payload):
    rules = conn.execute(
        "SELECT * FROM automation_rules WHERE user_id=? AND enabled=1 AND "
        "trigger_type IN ('time-of-day','daily') ORDER BY time_of_day, id",
        (user["id"],)).fetchall()
    outputs = []
    for r in rules:
        outputs.append({"rule_id": r["id"], "name": r["name"],
                        "output": _run_action(conn, user["id"], r["action"],
                                              _lang(user))})
        conn.execute("INSERT INTO automation_runs (user_id, rule_id, output) VALUES (?, ?, ?)",
                     (user["id"], r["id"], outputs[-1]["output"]))
    return {"ran": len(outputs), "outputs": outputs}


def _exec_mail_draft(conn, user, payload):
    subject = clean_str(payload.get("subject"), 500, name="subject")
    body_txt = clean_str(payload.get("body"), 10000, required=True, name="body")
    to_name = clean_str(payload.get("to_name"), 200, name="to_name")
    cur = conn.execute(
        "INSERT INTO mail_messages (user_id, direction, sender_name, subject, body, folder, label) "
        "VALUES (?, 'out', ?, ?, ?, 'drafts', 'normal')",
        (user["id"], user.get("name") or "", subject, body_txt))
    conn.execute("INSERT INTO automation_drafts (user_id, kind, subject, body, to_name, status) "
                 "VALUES (?, 'mail', ?, ?, ?, 'approved')",
                 (user["id"], subject, body_txt, to_name))
    return {"draft_mail_id": cur.lastrowid}


def _exec_bill_draft(conn, user, payload):
    name = clean_str(payload.get("name"), 100, required=True, name="name")
    amount = clean_float(payload.get("amount"), "amount", minimum=0)
    method = payload.get("method") if payload.get("method") in BILL_METHODS else "other"
    due_day = clean_int(payload.get("due_day"), "due_day", minimum=1, maximum=31, default=1)
    cur = conn.execute(
        "INSERT INTO automation_bills (user_id, name, amount, due_day, method, paid) "
        "VALUES (?, ?, ?, ?, ?, 0)", (user["id"], name, amount, due_day, method))
    return {"bill_id": cur.lastrowid, "paid": False}


def _exec_home_set(conn, user, payload):
    did = clean_int(payload.get("device_id"), "device_id")
    state = clean_enum(payload.get("state"), ["on", "off"], name="state")
    row = own_row(conn, "automation_home_devices", did, user["id"])
    conn.execute("UPDATE automation_home_devices SET state=? WHERE id=?", (state, did))
    return {"device_id": did, "name": row["name"], "state": state}


def _exec_emergency_alert(conn, user, payload):
    msg = clean_str(payload.get("message"), 1000, required=True, name="message")
    cur = conn.execute("INSERT INTO automation_emergency_log (user_id, detail) VALUES (?, ?)",
                       (user["id"], "ALERT APPROVED: " + msg))
    return {"log_id": cur.lastrowid}


PREVIEW_EXECUTORS = {
    "automation_run_morning": _exec_run_morning,
    "automation_mail_draft": _exec_mail_draft,
    "automation_bill_draft": _exec_bill_draft,
    "automation_home_set": _exec_home_set,
    "automation_emergency_alert": _exec_emergency_alert,
}


# ---------------- scheduled actions (v3 scheduler) ----------------

def _sched_rule_run(conn, user, payload):
    rid = clean_int(payload.get("rule_id"), "rule_id")
    row = conn.execute("SELECT * FROM automation_rules WHERE id=? AND user_id=?",
                       (rid, user["id"])).fetchone()
    if row is None:
        return {"skipped": True, "reason": "rule gone"}
    if not row["enabled"]:
        return {"skipped": True, "reason": "rule disabled"}
    out = _execute_rule(conn, user, dict(row))
    conn.commit()
    return {"rule_id": rid, "output": out}


def _sched_report(conn, user, payload):
    rid = clean_int(payload.get("report_id"), "report_id")
    row = conn.execute("SELECT * FROM automation_reports WHERE id=? AND user_id=?",
                       (rid, user["id"])).fetchone()
    if row is None:
        return {"skipped": True, "reason": "report gone"}
    text = _build_report(conn, user["id"], row["type"], _lang(user))
    cur = conn.execute(
        "INSERT INTO automation_generated_reports (user_id, report_id, text) VALUES (?, ?, ?)",
        (user["id"], rid, text))
    conn.commit()
    return {"report_id": rid, "generated_id": cur.lastrowid}


def _sched_bill_reminder(conn, user, payload):
    bid = clean_int(payload.get("bill_id"), "bill_id")
    row = conn.execute("SELECT * FROM automation_bills WHERE id=? AND user_id=?",
                       (bid, user["id"])).fetchone()
    if row is None or row["paid"]:
        return {"skipped": True, "reason": "bill gone or paid"}
    lang = _lang(user)
    summary = ("বিলের খসড়া: %s — %.0f টাকা (%s)" % (row["name"], row["amount"], row["method"])
               if lang == "bn" else
               "Bill draft: %s — %.0f (%s)" % (row["name"], row["amount"], row["method"]))
    preview = _create_preview(conn, user["id"], "automation_bill_draft", summary,
                              {"bill_id": bid, "name": row["name"], "amount": row["amount"],
                               "method": row["method"], "due_day": row["due_day"]})
    # Self-perpetuating monthly cadence: the scheduler has no monthly repeat,
    # so re-schedule next month's reminder (same due day, 09:00).
    due_day = int(row["due_day"] or 1)
    nxt = (datetime.now().replace(day=1) + timedelta(days=32)).replace(day=1)
    nxt_run = nxt.replace(day=min(due_day, 28), hour=9, minute=0, second=0, microsecond=0)
    nxt_job = schedule_job(conn, user["id"], "automation_bill_reminder",
                           {"bill_id": bid}, nxt_run.strftime("%Y-%m-%d %H:%M:%S"), "once")
    conn.commit()
    return {"bill_id": bid, "preview_token": preview["token"],
            "next_run_at": nxt_run.strftime("%Y-%m-%d %H:%M:%S"), "next_job_id": nxt_job}


def _sched_security_scan(conn, user, payload):
    found = _run_security_scan(conn, user["id"])
    conn.commit()
    return {"new_alerts": found}


SCHEDULED_ACTIONS = {
    "automation_rule_run": _sched_rule_run,
    "automation_scheduled_report": _sched_report,
    "automation_bill_reminder": _sched_bill_reminder,
    "automation_security_scan": _sched_security_scan,
}

SCHEDULED_ACTIONS["home_routine_reminder"] = _exec_home_routine_reminder
