"""Admission, Scholarship & Career for students. Category 21, features
551-556, 558-575 (24 IDs; 557 lives in the student module and is NOT
duplicated here). Stdlib only.

NEVER invents official data: every exam date, apply deadline, cut-mark,
scholarship deadline, fee, interest rate and eligibility threshold is
entered by the user and labelled user-entered, with a "verify with the
official source" note. SOP/CV/LinkedIn outputs are DRAFTS for preview
only — never submitted anywhere. Deadline alerts only create a reminder
+ audit entry; they never apply or pay anything.

Overlap notes (admission-specific part only, never a copy):
- stu_admissions / stu_scholarships (student module) are basic trackers;
  this module adds per-track prep (DU units, BUET, medical, GST),
  syllabus checklists, mock-test scores, document checklists, loan
  repayment maths, SOP/CV builders and deadline alerts.
- career module has a general job CV; adm_cv is the no-experience
  FIRST CV for students (education / projects / clubs only).
- 571 internships here are the admission/career-prep side
  (applications, deadlines, interview prep).
"""
import json
import re
from datetime import date, datetime, timedelta

import db
from modules._common import (
    SCHEDULER_JOBS_DDL, audit_action, clean_date, clean_enum, clean_float,
    clean_int, clean_str, err, ok, own_row, page_params, row_dicts,
    schedule_job,
)

META = {
    "slug": "admission",
    "title_bn": "ভর্তি ও স্কলারশিপ", "title_en": "Admission & Scholarships",
    "group_bn": "শিক্ষা", "group_en": "Education",
    "icon": "🎓",
    "features": [551, 552, 553, 554, 555, 556, 558, 559, 560, 561, 562, 563,
                 564, 565, 566, 567, 568, 569, 570, 571, 572, 573, 574, 575],
}

VERIFY = ("All dates, fees, cut-marks and deadlines here are values YOU "
          "entered. Verify them with the official source before acting. / "
          "এখানকার সব তারিখ, ফি, কাট-মার্কস ও শেষ তারিখ আপনার দেওয়া — "
          "কাজ করার আগে অফিসিয়াল সূত্র থেকে যাচাই করুন।")

TABLES = [
    """CREATE TABLE IF NOT EXISTS adm_targets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        institution TEXT NOT NULL, track TEXT NOT NULL, unit TEXT NOT NULL DEFAULT '',
        exam_date TEXT, apply_deadline TEXT, fee REAL NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'planning', target_score REAL,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS adm_syllabus (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        target_id INTEGER NOT NULL REFERENCES adm_targets(id) ON DELETE CASCADE,
        subject TEXT NOT NULL, topic TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'not_started',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS adm_mocks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        target_id INTEGER NOT NULL REFERENCES adm_targets(id) ON DELETE CASCADE,
        test_name TEXT NOT NULL, score REAL NOT NULL, total REAL NOT NULL,
        test_date TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS adm_scholarships (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'govt',
        programme TEXT NOT NULL DEFAULT '', deadline TEXT,
        status TEXT NOT NULL DEFAULT 'to_apply',
        documents TEXT NOT NULL DEFAULT '', amount REAL,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS adm_loans (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        bank TEXT NOT NULL, purpose TEXT NOT NULL DEFAULT '',
        amount REAL NOT NULL, interest_rate REAL NOT NULL DEFAULT 0,
        tenure_months INTEGER NOT NULL DEFAULT 12,
        status TEXT NOT NULL DEFAULT 'planning',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS adm_coaching (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL, mode TEXT NOT NULL DEFAULT 'offline',
        fee REAL NOT NULL DEFAULT 0, classes_count INTEGER NOT NULL DEFAULT 0,
        mock_tests INTEGER NOT NULL DEFAULT 0, notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS adm_examday (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        target_id INTEGER NOT NULL REFERENCES adm_targets(id) ON DELETE CASCADE,
        centre TEXT NOT NULL DEFAULT '', admit_downloaded INTEGER NOT NULL DEFAULT 0,
        admit_deadline TEXT, departure_time TEXT NOT NULL DEFAULT '',
        items TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS adm_subjects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        subject TEXT NOT NULL, interest INTEGER NOT NULL DEFAULT 3,
        hsc_marks REAL, job_outlook TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS adm_eligibility (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        institution TEXT NOT NULL, ssc_gpa REAL NOT NULL, hsc_gpa REAL NOT NULL,
        min_ssc REAL NOT NULL, min_hsc REAL NOT NULL,
        eligible INTEGER NOT NULL DEFAULT 0, notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS adm_quota (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        quota_type TEXT NOT NULL, certificate_status TEXT NOT NULL DEFAULT 'not_started',
        authority TEXT NOT NULL DEFAULT '', deadline TEXT,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS adm_abroad (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        country TEXT NOT NULL, tuition_fee REAL NOT NULL DEFAULT 0,
        living_cost REAL NOT NULL DEFAULT 0,
        visa_notes TEXT NOT NULL DEFAULT '', part_time_notes TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS adm_abroad_apps (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        university TEXT NOT NULL, country TEXT NOT NULL DEFAULT '',
        deadline TEXT, status TEXT NOT NULL DEFAULT 'to_apply',
        fee REAL NOT NULL DEFAULT 0, documents TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS adm_sops (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        university TEXT NOT NULL, programme TEXT NOT NULL DEFAULT '',
        country TEXT NOT NULL DEFAULT '', story TEXT NOT NULL DEFAULT '',
        why_this TEXT NOT NULL DEFAULT '', goals TEXT NOT NULL DEFAULT '',
        word_limit INTEGER NOT NULL DEFAULT 1000,
        body TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS adm_internships (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        company TEXT NOT NULL, role TEXT NOT NULL DEFAULT '',
        field TEXT NOT NULL DEFAULT '', mode TEXT NOT NULL DEFAULT 'onsite',
        paid INTEGER NOT NULL DEFAULT 0, stipend REAL NOT NULL DEFAULT 0,
        deadline TEXT, status TEXT NOT NULL DEFAULT 'to_apply',
        interview_prep TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS adm_jobs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL, employer TEXT NOT NULL DEFAULT '',
        hours_per_week INTEGER NOT NULL DEFAULT 0, pay REAL NOT NULL DEFAULT 0,
        location TEXT NOT NULL DEFAULT '', deadline TEXT,
        status TEXT NOT NULL DEFAULT 'to_apply', notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS adm_clubs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        organisation TEXT NOT NULL, role TEXT NOT NULL DEFAULT '',
        kind TEXT NOT NULL DEFAULT 'club', hours_per_week INTEGER NOT NULL DEFAULT 0,
        benefits TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'to_apply',
        cv_points TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS adm_linkedin (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
        headline TEXT NOT NULL DEFAULT '', about TEXT NOT NULL DEFAULT '',
        education TEXT NOT NULL DEFAULT '', skills TEXT NOT NULL DEFAULT '',
        projects TEXT NOT NULL DEFAULT '', volunteering TEXT NOT NULL DEFAULT '',
        photo_ready INTEGER NOT NULL DEFAULT 0,
        connections_plan TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS adm_cv (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        full_name TEXT NOT NULL, email TEXT NOT NULL DEFAULT '',
        phone TEXT NOT NULL DEFAULT '', objective TEXT NOT NULL DEFAULT '',
        education TEXT NOT NULL DEFAULT '', projects TEXT NOT NULL DEFAULT '',
        clubs TEXT NOT NULL DEFAULT '', skills TEXT NOT NULL DEFAULT '',
        languages TEXT NOT NULL DEFAULT '',
        body TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]

TRACKS = ("du_a", "du_b", "du_c", "buet", "medical", "dental", "gst", "ju",
          "ru", "cu", "private", "nu", "seven_college", "diploma", "nursing",
          "other")
TARGET_STATUS = ("planning", "applied", "admit_card", "exam_done",
                 "selected", "rejected")
SYL_STATUS = ("not_started", "in_progress", "done")
SCHOL_KINDS = ("govt", "foreign", "private_ngo")
SCHOL_STATUS = ("to_apply", "applied", "interview", "result_waiting",
                "got_it", "rejected")
LOAN_STATUS = ("planning", "applied", "approved", "disbursed", "repaying",
               "closed", "rejected")
COACH_MODES = ("online", "offline", "hybrid")
CERT_STATUS = ("not_started", "collecting", "ready", "submitted")
QUOTA_TYPES = ("freedom_fighter", "tribal", "disabled", "dependent", "other")
APP_STATUS = ("to_apply", "applied", "interview", "offer", "rejected")
CLUB_KINDS = ("club", "ambassador")


def _conn():
    return db.get_conn()


def _pct(a, b):
    return round(100.0 * a / b, 1) if b else 0.0


# ------------------------------------------------------------ generic CRUD
# spec: {field: (kind, max_len_or_None, required, default)}
# kinds: "str", "date", "float", "int", "enum", "bool"

def _extract(body, spec, existing=None):
    out = {}
    for field, (kind, arg, required, default) in spec.items():
        raw = body.get(field)
        if raw is None or raw == "":
            if existing is not None:
                continue  # update: keep old value
            if required:
                raise ValueError("%s is required" % field)
            out[field] = default
            continue
        if kind == "str":
            out[field] = clean_str(raw, arg, required=required, name=field)
        elif kind == "date":
            out[field] = clean_date(raw, field, required=required)
        elif kind == "float":
            lo, hi = arg
            out[field] = clean_float(raw, field, minimum=lo, maximum=hi)
        elif kind == "int":
            lo, hi = arg
            out[field] = clean_int(raw, field, minimum=lo, maximum=hi)
        elif kind == "enum":
            out[field] = clean_enum(raw, arg, name=field, default=default)
        elif kind == "bool":
            if isinstance(raw, bool):
                out[field] = 1 if raw else 0
            else:
                out[field] = clean_int(raw, field, minimum=0, maximum=1, default=0)
        else:
            raise ValueError("bad field kind")
    return out


def _make_list(table, order="id DESC", extra_where=None):
    def fn(h, user, body, query, params):
        conn = _conn()
        try:
            limit, offset = page_params(query)
            sql = "SELECT * FROM %s WHERE user_id=?" % table
            args = [user["id"]]
            if extra_where:
                sql, args = extra_where(sql, args, query, user, params, conn)
            sql += " ORDER BY %s LIMIT ? OFFSET ?" % order
            args += [limit, offset]
            rows = conn.execute(sql, args).fetchall()
            return ok({"items": row_dicts(rows)})
        finally:
            conn.close()
    return fn


def _make_create(table, spec, after=None):
    def fn(h, user, body, query, params):
        vals = _extract(body, spec)
        if after:
            vals = after(vals, body, user)
        cols = ["user_id"] + list(vals.keys())
        ph = ", ".join(["?"] * len(cols))
        conn = _conn()
        try:
            cur = conn.execute(
                "INSERT INTO %s (%s) VALUES (%s)" % (table, ", ".join(cols), ph),
                [user["id"]] + list(vals.values()))
            conn.commit()
            row = dict(conn.execute("SELECT * FROM %s WHERE id=?" % table,
                                    (cur.lastrowid,)).fetchone())
            return ok({"item": row}, 201)
        finally:
            conn.close()
    return fn


def _make_get(table):
    def fn(h, user, body, query, params):
        conn = _conn()
        try:
            return ok({"item": own_row(conn, table, clean_int(params["id"], "id"), user["id"])})
        finally:
            conn.close()
    return fn


def _make_update(table, spec):
    def fn(h, user, body, query, params):
        conn = _conn()
        try:
            item = own_row(conn, table, clean_int(params["id"], "id"), user["id"])
            vals = _extract(body, spec, existing=item)
            if not vals:
                return ok({"item": item})
            sets = ", ".join("%s=?" % k for k in vals)
            conn.execute("UPDATE %s SET %s WHERE id=?" % (table, sets),
                         list(vals.values()) + [item["id"]])
            conn.commit()
            row = dict(conn.execute("SELECT * FROM %s WHERE id=?" % table,
                                    (item["id"],)).fetchone())
            return ok({"item": row})
        finally:
            conn.close()
    return fn


def _make_delete(table):
    def fn(h, user, body, query, params):
        conn = _conn()
        try:
            own_row(conn, table, clean_int(params["id"], "id"), user["id"])
            conn.execute("DELETE FROM %s WHERE id=?" % table, (params["id"],))
            conn.commit()
            return ok({"deleted": True})
        finally:
            conn.close()
    return fn


def _owned_fk(conn, table, row_id, user_id, name):
    """Validate a user-owned parent row (e.g. target_id) or raise."""
    if row_id is None:
        raise ValueError("%s is required" % name)
    return own_row(conn, table, clean_int(row_id, name), user_id)


# ------------------------------------------------------------ field specs

TARGET_SPEC = {
    "institution": ("str", 200, True, ""),
    "track": ("enum", TRACKS, True, "other"),
    "unit": ("str", 100, False, ""),
    "exam_date": ("date", None, False, None),
    "apply_deadline": ("date", None, False, None),
    "fee": ("float", (0, 100000000), False, 0),
    "status": ("enum", TARGET_STATUS, False, "planning"),
    "target_score": ("float", (0, 1000000), False, None),
    "notes": ("str", 2000, False, ""),
}
SYL_SPEC = {
    "subject": ("str", 100, True, ""),
    "topic": ("str", 200, True, ""),
    "status": ("enum", SYL_STATUS, False, "not_started"),
}
MOCK_SPEC = {
    "test_name": ("str", 200, True, ""),
    "score": ("float", (0, 1000000), True, None),
    "total": ("float", (0.01, 1000000), True, None),
    "test_date": ("date", None, False, None),
}
SCHOL_SPEC = {
    "name": ("str", 200, True, ""),
    "kind": ("enum", SCHOL_KINDS, False, "govt"),
    "programme": ("str", 200, False, ""),
    "deadline": ("date", None, False, None),
    "status": ("enum", SCHOL_STATUS, False, "to_apply"),
    "documents": ("str", 2000, False, ""),
    "amount": ("float", (0, 1000000000), False, None),
    "notes": ("str", 2000, False, ""),
}
LOAN_SPEC = {
    "bank": ("str", 200, True, ""),
    "purpose": ("str", 200, False, ""),
    "amount": ("float", (0.01, 1000000000), True, None),
    "interest_rate": ("float", (0, 100), False, 0),
    "tenure_months": ("int", (1, 600), False, 12),
    "status": ("enum", LOAN_STATUS, False, "planning"),
    "notes": ("str", 2000, False, ""),
}
COACH_SPEC = {
    "name": ("str", 200, True, ""),
    "mode": ("enum", COACH_MODES, False, "offline"),
    "fee": ("float", (0, 100000000), False, 0),
    "classes_count": ("int", (0, 10000), False, 0),
    "mock_tests": ("int", (0, 10000), False, 0),
    "notes": ("str", 2000, False, ""),
}
EXAMDAY_SPEC = {
    "centre": ("str", 300, False, ""),
    "admit_downloaded": ("bool", None, False, 0),
    "admit_deadline": ("date", None, False, None),
    "departure_time": ("str", 50, False, ""),
    "items": ("str", 2000, False, ""),
    "notes": ("str", 2000, False, ""),
}
SUBJECT_SPEC = {
    "subject": ("str", 100, True, ""),
    "interest": ("int", (1, 5), False, 3),
    "hsc_marks": ("float", (0, 100), False, None),
    "job_outlook": ("str", 500, False, ""),
    "notes": ("str", 2000, False, ""),
}
ELIG_SPEC = {
    "institution": ("str", 200, True, ""),
    "ssc_gpa": ("float", (0, 5), True, None),
    "hsc_gpa": ("float", (0, 5), True, None),
    "min_ssc": ("float", (0, 5), True, None),
    "min_hsc": ("float", (0, 5), True, None),
    "notes": ("str", 2000, False, ""),
}
QUOTA_SPEC = {
    "quota_type": ("enum", QUOTA_TYPES, True, "other"),
    "certificate_status": ("enum", CERT_STATUS, False, "not_started"),
    "authority": ("str", 200, False, ""),
    "deadline": ("date", None, False, None),
    "notes": ("str", 2000, False, ""),
}
ABROAD_SPEC = {
    "country": ("str", 100, True, ""),
    "tuition_fee": ("float", (0, 1000000000), False, 0),
    "living_cost": ("float", (0, 100000000), False, 0),
    "visa_notes": ("str", 2000, False, ""),
    "part_time_notes": ("str", 2000, False, ""),
    "notes": ("str", 2000, False, ""),
}
ABROAD_APP_SPEC = {
    "university": ("str", 200, True, ""),
    "country": ("str", 100, False, ""),
    "deadline": ("date", None, False, None),
    "status": ("enum", APP_STATUS, False, "to_apply"),
    "fee": ("float", (0, 100000000), False, 0),
    "documents": ("str", 2000, False, ""),
    "notes": ("str", 2000, False, ""),
}
INTERN_SPEC = {
    "company": ("str", 200, True, ""),
    "role": ("str", 200, False, ""),
    "field": ("str", 100, False, ""),
    "mode": ("enum", ("onsite", "remote", "hybrid"), False, "onsite"),
    "paid": ("bool", None, False, 0),
    "stipend": ("float", (0, 100000000), False, 0),
    "deadline": ("date", None, False, None),
    "status": ("enum", APP_STATUS, False, "to_apply"),
    "interview_prep": ("str", 2000, False, ""),
    "notes": ("str", 2000, False, ""),
}
JOB_SPEC = {
    "title": ("str", 200, True, ""),
    "employer": ("str", 200, False, ""),
    "hours_per_week": ("int", (0, 168), False, 0),
    "pay": ("float", (0, 100000000), False, 0),
    "location": ("str", 200, False, ""),
    "deadline": ("date", None, False, None),
    "status": ("enum", APP_STATUS, False, "to_apply"),
    "notes": ("str", 2000, False, ""),
}
CLUB_SPEC = {
    "organisation": ("str", 200, True, ""),
    "role": ("str", 200, False, ""),
    "kind": ("enum", CLUB_KINDS, False, "club"),
    "hours_per_week": ("int", (0, 168), False, 0),
    "benefits": ("str", 1000, False, ""),
    "status": ("enum", APP_STATUS, False, "to_apply"),
    "cv_points": ("str", 2000, False, ""),
    "notes": ("str", 2000, False, ""),
}
LINKEDIN_SPEC = {
    "headline": ("str", 300, False, ""),
    "about": ("str", 3000, False, ""),
    "education": ("str", 2000, False, ""),
    "skills": ("str", 2000, False, ""),
    "projects": ("str", 3000, False, ""),
    "volunteering": ("str", 2000, False, ""),
    "photo_ready": ("bool", None, False, 0),
    "connections_plan": ("str", 2000, False, ""),
}

# child-table listers filtered by parent id
def _child_list(table, parent_col, parent_table, order="id DESC"):
    def fn(h, user, body, query, params):
        conn = _conn()
        try:
            pid = clean_int(params["id"], "id")
            _owned_fk(conn, parent_table, pid, user["id"], parent_col)
            rows = conn.execute(
                "SELECT * FROM %s WHERE user_id=? AND %s=? ORDER BY %s"
                % (table, parent_col, order), (user["id"], pid)).fetchall()
            return ok({"items": row_dicts(rows)})
        finally:
            conn.close()
    return fn


def _child_create(table, spec, parent_col, parent_table, extra=None):
    def fn(h, user, body, query, params):
        conn = _conn()
        try:
            pid = clean_int(params["id"], "id")
            _owned_fk(conn, parent_table, pid, user["id"], parent_col)
            vals = _extract(body, spec)
            if extra:
                vals = extra(vals, body)
            cols = ["user_id", parent_col] + list(vals.keys())
            cur = conn.execute(
                "INSERT INTO %s (%s) VALUES (%s)"
                % (table, ", ".join(cols), ", ".join(["?"] * len(cols))),
                [user["id"], pid] + list(vals.values()))
            conn.commit()
            row = dict(conn.execute("SELECT * FROM %s WHERE id=?" % table,
                                    (cur.lastrowid,)).fetchone())
            return ok({"item": row}, 201)
        finally:
            conn.close()
    return fn


list_targets = _make_list("adm_targets", "exam_date, id")
create_target = _make_create("adm_targets", TARGET_SPEC)
get_target = _make_get("adm_targets")
update_target = _make_update("adm_targets", TARGET_SPEC)
delete_target = _make_delete("adm_targets")

list_syllabus = _child_list("adm_syllabus", "target_id", "adm_targets")
create_syllabus = _child_create("adm_syllabus", SYL_SPEC, "target_id", "adm_targets")
update_syllabus = _make_update("adm_syllabus", SYL_SPEC)
delete_syllabus = _make_delete("adm_syllabus")

list_mocks = _child_list("adm_mocks", "target_id", "adm_targets", "test_date DESC, id DESC")
create_mock = _child_create("adm_mocks", MOCK_SPEC, "target_id", "adm_targets",
                            extra=lambda v, b: _check_mock(v))
def update_mock(h, user, body, query, params):
    """Mock update — same score<=total check as create, merged with the
    stored row so a score-only PUT is still validated."""
    conn = _conn()
    try:
        item = own_row(conn, "adm_mocks", clean_int(params["id"], "id"), user["id"])
        vals = _extract(body, MOCK_SPEC, existing=item)
        if not vals:
            return ok({"item": item})
        merged = dict(item)
        merged.update(vals)
        _check_mock(merged)
        sets = ", ".join("%s=?" % k for k in vals)
        conn.execute("UPDATE adm_mocks SET %s WHERE id=?" % sets,
                     list(vals.values()) + [item["id"]])
        conn.commit()
        row = dict(conn.execute("SELECT * FROM adm_mocks WHERE id=?",
                                (item["id"],)).fetchone())
        return ok({"item": row})
    finally:
        conn.close()
delete_mock = _make_delete("adm_mocks")


def _check_mock(vals):
    if vals["score"] > vals["total"]:
        raise ValueError("score cannot be more than total")
    return vals


list_scholarships = _make_list("adm_scholarships", "deadline, id")
create_scholarship = _make_create("adm_scholarships", SCHOL_SPEC)
get_scholarship = _make_get("adm_scholarships")
update_scholarship = _make_update("adm_scholarships", SCHOL_SPEC)
delete_scholarship = _make_delete("adm_scholarships")

list_loans = _make_list("adm_loans")
create_loan = _make_create("adm_loans", LOAN_SPEC)
get_loan = _make_get("adm_loans")
update_loan = _make_update("adm_loans", LOAN_SPEC)
delete_loan = _make_delete("adm_loans")

list_coaching = _make_list("adm_coaching", "fee, id")
create_coaching = _make_create("adm_coaching", COACH_SPEC)
delete_coaching = _make_delete("adm_coaching")

list_examday = _child_list("adm_examday", "target_id", "adm_targets")
create_examday = _child_create("adm_examday", EXAMDAY_SPEC, "target_id", "adm_targets")
update_examday = _make_update("adm_examday", EXAMDAY_SPEC)
delete_examday = _make_delete("adm_examday")

list_subjects = _make_list("adm_subjects", "id DESC")
create_subject = _make_create("adm_subjects", SUBJECT_SPEC)
delete_subject = _make_delete("adm_subjects")

list_eligibility = _make_list("adm_eligibility", "id DESC")
delete_eligibility = _make_delete("adm_eligibility")

list_quota = _make_list("adm_quota", "deadline, id")
create_quota = _make_create("adm_quota", QUOTA_SPEC)
update_quota = _make_update("adm_quota", QUOTA_SPEC)
delete_quota = _make_delete("adm_quota")

list_abroad = _make_list("adm_abroad", "tuition_fee, id")
create_abroad = _make_create("adm_abroad", ABROAD_SPEC)
delete_abroad = _make_delete("adm_abroad")

list_abroad_apps = _make_list("adm_abroad_apps", "deadline, id")
create_abroad_app = _make_create("adm_abroad_apps", ABROAD_APP_SPEC)
update_abroad_app = _make_update("adm_abroad_apps", ABROAD_APP_SPEC)
delete_abroad_app = _make_delete("adm_abroad_apps")

list_sops = _make_list("adm_sops")
delete_sop = _make_delete("adm_sops")
get_sop = _make_get("adm_sops")

list_internships = _make_list("adm_internships", "deadline, id")
create_internship = _make_create("adm_internships", INTERN_SPEC)
update_internship = _make_update("adm_internships", INTERN_SPEC)
delete_internship = _make_delete("adm_internships")

list_jobs = _make_list("adm_jobs", "deadline, id")
create_job = _make_create("adm_jobs", JOB_SPEC)
update_job = _make_update("adm_jobs", JOB_SPEC)
delete_job = _make_delete("adm_jobs")

list_clubs = _make_list("adm_clubs", "id DESC")
create_club = _make_create("adm_clubs", CLUB_SPEC)
update_club = _make_update("adm_clubs", CLUB_SPEC)
delete_club = _make_delete("adm_clubs")

list_cvs = _make_list("adm_cv")
delete_cv = _make_delete("adm_cv")
get_cv = _make_get("adm_cv")


# ------------------------------------------------------------ summary

def summary(h, user, body, query, params):
    conn = _conn()
    try:
        today = date.today().isoformat()
        soon = (date.today() + timedelta(days=30)).isoformat()
        targets = row_dicts(conn.execute(
            "SELECT * FROM adm_targets WHERE user_id=? ORDER BY exam_date, id",
            (user["id"],)).fetchall())
        for t in targets:
            if t.get("exam_date"):
                t["days_left"] = (datetime.strptime(t["exam_date"], "%Y-%m-%d").date()
                                  - date.today()).days
        schols = row_dicts(conn.execute(
            "SELECT * FROM adm_scholarships WHERE user_id=? AND deadline IS NOT NULL "
            "AND deadline>=? AND deadline<=? AND status IN ('to_apply','applied','interview','result_waiting') "
            "ORDER BY deadline", (user["id"], today, soon)).fetchall())
        apps = row_dicts(conn.execute(
            "SELECT * FROM adm_abroad_apps WHERE user_id=? AND deadline IS NOT NULL "
            "AND deadline>=? AND deadline<=? ORDER BY deadline",
            (user["id"], today, soon)).fetchall())
        syl = conn.execute(
            "SELECT COUNT(*) t, SUM(CASE WHEN status='done' THEN 1 ELSE 0 END) d "
            "FROM adm_syllabus WHERE user_id=?", (user["id"],)).fetchone()
        mocks = conn.execute(
            "SELECT COUNT(*) n, AVG(score*100.0/total) a FROM adm_mocks "
            "WHERE user_id=? AND total>0", (user["id"],)).fetchone()
        return ok({
            "targets": targets, "targets_count": len(targets),
            "scholarships_due_30d": schols, "abroad_apps_due_30d": apps,
            "syllabus_total": syl["t"] or 0, "syllabus_done": syl["d"] or 0,
            "syllabus_pct": _pct(syl["d"] or 0, syl["t"] or 0),
            "mock_count": mocks["n"] or 0,
            "mock_avg_pct": round(mocks["a"], 1) if mocks["a"] is not None else None,
            "note": VERIFY})
    finally:
        conn.close()


def upcoming(h, user, body, query, params):
    """Every deadline the user entered, in one place (targets, scholarships,
    abroad apps, internships, jobs, loans' notes excluded)."""
    conn = _conn()
    try:
        today = date.today().isoformat()
        out = []
        for table, label, datecol, namecol in (
                ("adm_targets", "target_apply", "apply_deadline", "institution"),
                ("adm_targets", "target_exam", "exam_date", "institution"),
                ("adm_scholarships", "scholarship", "deadline", "name"),
                ("adm_abroad_apps", "abroad_app", "deadline", "university"),
                ("adm_internships", "internship", "deadline", "company"),
                ("adm_jobs", "part_time_job", "deadline", "title")):
            rows = conn.execute(
                "SELECT id, %s AS name, %s AS due FROM %s WHERE user_id=? "
                "AND %s IS NOT NULL AND %s>=? ORDER BY %s"
                % (namecol, datecol, table, datecol, datecol, datecol),
                (user["id"], today)).fetchall()
            for r in rows:
                out.append({"kind": label, "ref_id": r["id"], "name": r["name"],
                            "due_date": r["due"],
                            "days_left": (datetime.strptime(r["due"], "%Y-%m-%d").date()
                                          - date.today()).days})
        out.sort(key=lambda x: x["due_date"])
        return ok({"items": out, "note": VERIFY})
    finally:
        conn.close()


def private_compare(h, user, body, query, params):
    """Private-university targets ordered by the fee the user entered (551/555)."""
    conn = _conn()
    try:
        rows = conn.execute(
            "SELECT * FROM adm_targets WHERE user_id=? AND track='private' "
            "ORDER BY fee, id", (user["id"],)).fetchall()
        items = row_dicts(rows)
        total4y = None
        return ok({"items": items, "note": "Fees are the values YOU entered for "
                   "one semester/year as you recorded them — compare like with "
                   "like, and verify with the university. / ফি আপনার দেওয়া — "
                   "বিশ্ববিদ্যালয় থেকে যাচাই করুন।"})
    finally:
        conn.close()


# ------------------------------------------------------------ study plan + GPA (551-553)

def target_plan(h, user, body, query, params):
    """Study plan from the target's OWN unfinished syllabus topics and its
    OWN exam date: spread topics over the days left, last 2 days revision."""
    conn = _conn()
    try:
        target = own_row(conn, "adm_targets", clean_int(params["id"], "id"), user["id"])
        rows = conn.execute(
            "SELECT * FROM adm_syllabus WHERE user_id=? AND target_id=? AND status!='done' ORDER BY subject, id",
            (user["id"], target["id"])).fetchall()
        topics = row_dicts(rows)
        plan, days_left = [], None
        if target.get("exam_date"):
            exam_d = datetime.strptime(target["exam_date"], "%Y-%m-%d").date()
            days_left = (exam_d - date.today()).days
        if topics and days_left and days_left > 0:
            study_days = max(1, days_left - (2 if days_left >= 7 else 0))
            per_day = max(1, -(-len(topics) // study_days))
            for i in range(0, len(topics), per_day):
                chunk = topics[i:i + per_day]
                plan.append({"date": (date.today() + timedelta(days=len(plan))).isoformat(),
                             "topics": ["%s — %s" % (c["subject"], c["topic"]) for c in chunk]})
            if days_left >= 7:
                plan.append({"date": (exam_d - timedelta(days=1)).isoformat(),
                             "topics": ["Revision — all topics (your own notes)"]})
        return ok({"target": target, "days_left": days_left,
                   "remaining_topics": len(topics), "plan": plan,
                   "note": "Plan from YOUR exam date and YOUR unfinished topics only. / "
                           "আপনার পরীক্ষার তারিখ ও বাকি টপিক থেকে তৈরি।"})
    finally:
        conn.close()


def gpa_score(h, user, body, query, params):
    """Medical admission GPA marks (553): SSC GPA x 15 + HSC GPA x 25 = 200.
    The formula is the standard one named in the feature; the user enters
    their own GPAs and must verify the current circular."""
    ssc = clean_float(query.get("ssc_gpa", [""])[0] or None, "ssc_gpa",
                      minimum=0, maximum=5)
    hsc = clean_float(query.get("hsc_gpa", [""])[0] or None, "hsc_gpa",
                      minimum=0, maximum=5)
    score = round(ssc * 15 + hsc * 25, 2)
    return ok({"ssc_gpa": ssc, "hsc_gpa": hsc, "gpa_marks": score, "out_of": 200,
               "formula": "SSC GPA x 15 + HSC GPA x 25 (standard MBBS formula)",
               "note": "Your GPAs, standard formula — verify with the current "
                       "official medical admission circular. / আপনার GPA, "
                       "প্রচলিত সূত্র — বর্তমান অফিসিয়াল বিজ্ঞপ্তি থেকে যাচাই করুন।"})


def mock_compare(h, user, body, query, params):
    """Mock-test average vs the target score the user entered (551/552)."""
    conn = _conn()
    try:
        target = own_row(conn, "adm_targets", clean_int(params["id"], "id"), user["id"])
        rows = conn.execute(
            "SELECT * FROM adm_mocks WHERE user_id=? AND target_id=? AND total>0 ORDER BY test_date DESC, id DESC",
            (user["id"], target["id"])).fetchall()
        items = row_dicts(rows)
        for it in items:
            it["pct"] = _pct(it["score"], it["total"])
        avg = round(sum(i["pct"] for i in items) / len(items), 1) if items else None
        gap = None
        if avg is not None and target.get("target_score") is not None:
            gap = round(target["target_score"] - avg, 1)
        return ok({"target": target, "mocks": items, "mock_avg_pct": avg,
                   "target_score": target.get("target_score"), "gap_to_target": gap,
                   "note": "Target score is YOUR number. / টার্গেট নম্বর আপনার দেওয়া।"})
    finally:
        conn.close()


# ------------------------------------------------------------ loans (560/561)

def _emi(principal, annual_rate, months):
    if months <= 0:
        raise ValueError("tenure_months must be > 0")
    r = annual_rate / 100.0 / 12.0
    if r == 0:
        return round(principal / months, 2)
    return round(principal * r * (1 + r) ** months / ((1 + r) ** months - 1), 2)


def loan_draft(h, user, body, query, params):
    """Application DRAFT text built only from the user's own loan record —
    preview only, never sent to any bank (560)."""
    conn = _conn()
    try:
        loan = own_row(conn, "adm_loans", clean_int(params["id"], "id"), user["id"])
        emi = _emi(loan["amount"], loan["interest_rate"], loan["tenure_months"])
        text = ("DRAFT — খসড়া (preview only, never sent to the bank).\n\n"
                "Education Loan Application Draft\n"
                "Bank: %s\nPurpose: %s\nLoan amount (you entered): %s\n"
                "Interest rate (you entered): %g%% per year\n"
                "Tenure (you entered): %d months\n"
                "Estimated monthly instalment (EMI, standard formula): %s\n\n"
                "Documents to attach (add only what you actually have): "
                "admission letter, fee receipt, academic certificates, "
                "guardian's income proof, guarantor details.\n\n"
                "Verify the bank's current rate and terms before applying."
                % (loan["bank"], loan["purpose"] or "-",
                   loan["amount"], loan["interest_rate"], loan["tenure_months"], emi))
        return ok({"loan": loan, "emi_estimate": emi, "draft": text,
                   "note": "Draft from YOUR loan record. Rates are yours — "
                           "verify with the bank. / আপনার তথ্য থেকে খসড়া।"})
    finally:
        conn.close()


def loan_repayment(h, user, body, query, params):
    """Repayment plan (561): EMI, total interest and months, from the user's
    own loan figures + the monthly income they enter. Estimates only."""
    conn = _conn()
    try:
        loan = own_row(conn, "adm_loans", clean_int(params["id"], "id"), user["id"])
        income = clean_float(query.get("monthly_income", [""])[0] or None,
                             "monthly_income", minimum=0, maximum=100000000)
        extra = clean_float(query.get("extra_per_month", ["0"])[0] or 0,
                            "extra_per_month", minimum=0, maximum=100000000)
        emi = _emi(loan["amount"], loan["interest_rate"], loan["tenure_months"])
        pay = emi + extra
        months = loan["tenure_months"]
        if pay > emi and loan["interest_rate"] > 0:
            # simulate extra payments month by month
            bal, r, n = loan["amount"], loan["interest_rate"] / 100.0 / 12.0, 0
            while bal > 0 and n < 1200:
                bal = bal * (1 + r) - pay
                n += 1
            months = n
        total_paid = round(pay * months, 2)
        return ok({"loan": loan, "emi": emi, "monthly_payment": round(pay, 2),
                   "months_to_repay": months,
                   "total_interest_estimate": round(total_paid - loan["amount"], 2),
                   "total_paid_estimate": total_paid,
                   "income_share_pct": round(100.0 * pay / income, 1) if income else None,
                   "note": "ESTIMATE from YOUR figures (standard EMI formula). "
                           "Not bank advice — confirm with the bank. / "
                           "আপনার তথ্য থেকে আনুমানিক হিসাব।"})
    finally:
        conn.close()


# ------------------------------------------------------------ subject choice + eligibility (564/565)

def subject_ranked(h, user, body, query, params):
    """Rank the user's subjects by their OWN interest (1-5) and HSC marks.
    A personal ranking, not an official recommendation."""
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM adm_subjects WHERE user_id=? ORDER BY id ASC",
                            (user["id"],)).fetchall()
        items = row_dicts(rows)
        for it in items:
            marks = it.get("hsc_marks") or 0
            it["rank_score"] = round(it["interest"] * 10 + min(marks, 100) * 0.5, 1)
        items.sort(key=lambda x: -x["rank_score"])
        return ok({"items": items,
                   "note": "Ranking = YOUR interest (1-5) + YOUR HSC marks. "
                           "Not a job-market prediction — decide yourself. / "
                           "আপনার আগ্রহ ও নম্বর থেকে সাজানো।"})
    finally:
        conn.close()


def create_eligibility(h, user, body, query, params):
    """Eligibility check (565): the user enters BOTH their GPA and the
    minimum GPA they read in the official circular; the app only compares."""
    vals = _extract(body, ELIG_SPEC)
    eligible = 1 if (vals["ssc_gpa"] >= vals["min_ssc"]
                     and vals["hsc_gpa"] >= vals["min_hsc"]) else 0
    vals["eligible"] = eligible
    conn = _conn()
    try:
        cols = ["user_id"] + list(vals.keys())
        cur = conn.execute(
            "INSERT INTO adm_eligibility (%s) VALUES (%s)"
            % (", ".join(cols), ", ".join(["?"] * len(cols))),
            [user["id"]] + list(vals.values()))
        conn.commit()
        row = dict(conn.execute("SELECT * FROM adm_eligibility WHERE id=?",
                                (cur.lastrowid,)).fetchone())
        return ok({"item": row,
                   "note": "Minimums are the values YOU read in the official "
                           "circular — verify them there. / ন্যূনতম GPA আপনি "
                           "অফিসিয়াল বিজ্ঞপ্তি থেকে দিয়েছেন।"}, 201)
    finally:
        conn.close()


# ------------------------------------------------------------ SOP (569) + CV (575) + LinkedIn (574)

def _build_sop(university, programme, country, story, why_this, goals, word_limit):
    head = "DRAFT — খসড়া SOP (preview only, never submitted). Rewrite in your own words.\n\n"
    body = head
    body += "Statement of Purpose — %s, %s\n\n" % (programme or "Programme",
                                                    university)
    body += "Dear Admissions Committee,\n\n"
    body += "My story: %s\n\n" % (story or "[write your own story here]")
    body += "Why %s in %s: %s\n\n" % (university, country or "this country",
                                      why_this or "[write why this university and country, in your own words]")
    body += "My goals after study: %s\n\n" % (goals or "[write what you plan to do after your degree]")
    body += ("Thank you for considering my application. I have written this "
             "in my own words from my own experience.\n\n"
             "Sincerely,\n[Your name]\n")
    words = len(body.split())
    if words > word_limit:
        body += "\n[Note: this draft is %d words; your limit is %d — shorten it before use.]" % (words, word_limit)
    return body


def create_sop(h, user, body, query, params):
    university = clean_str(body.get("university"), 200, required=True, name="university")
    programme = clean_str(body.get("programme"), 200, name="programme")
    country = clean_str(body.get("country"), 100, name="country")
    story = clean_str(body.get("story"), 10000, name="story")
    why_this = clean_str(body.get("why_this"), 10000, name="why_this")
    goals = clean_str(body.get("goals"), 10000, name="goals")
    word_limit = clean_int(body.get("word_limit"), "word_limit",
                           minimum=100, maximum=10000, default=1000)
    sop_body = _build_sop(university, programme, country, story, why_this, goals, word_limit)
    conn = _conn()
    try:
        cur = conn.execute(
            "INSERT INTO adm_sops (user_id, university, programme, country, story, why_this, goals, word_limit, body) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], university, programme, country, story, why_this, goals, word_limit, sop_body))
        audit_action(conn, user["id"], "admission_sop_create", "%s %s" % (university[:60], programme[:40]))
        conn.commit()
        row = dict(conn.execute("SELECT * FROM adm_sops WHERE id=?", (cur.lastrowid,)).fetchone())
        row["word_count"] = len(sop_body.split())
        return ok({"item": row}, 201)
    finally:
        conn.close()


def _build_cv(full_name, email, phone, objective, education, projects, clubs, skills, languages):
    lines = ["FIRST CV — DRAFT (preview only, never sent anywhere).",
             "Edit in your own words before using.",
             "",
             full_name.upper(),
             "Email: %s | Phone: %s" % (email or "-", phone or "-"),
             "",
             "OBJECTIVE",
             objective or "[Write one line: what kind of internship/part-time work you want, in your own words]",
             "",
             "EDUCATION",
             education or "[Your school/college, HSC/SSC results — only what is true]",
             "",
             "PROJECTS",
             projects or "[School/college projects you actually did]",
             "",
             "CLUBS & LEADERSHIP",
             clubs or "[Clubs, ambassador roles, volunteering — only real ones]",
             "",
             "SKILLS",
             skills or "[Skills you actually have]",
             "",
             "LANGUAGES",
             languages or "[Languages you speak]",
             "",
             "Note: one page, no experience section — this CV is built from "
             "education, projects and clubs because you have no job experience yet."]
    return "\n".join(lines)


def create_cv(h, user, body, query, params):
    full_name = clean_str(body.get("full_name"), 200, required=True, name="full_name")
    email = clean_str(body.get("email"), 200, name="email")
    phone = clean_str(body.get("phone"), 50, name="phone")
    objective = clean_str(body.get("objective"), 1000, name="objective")
    education = clean_str(body.get("education"), 3000, name="education")
    projects = clean_str(body.get("projects"), 3000, name="projects")
    clubs = clean_str(body.get("clubs"), 3000, name="clubs")
    skills = clean_str(body.get("skills"), 2000, name="skills")
    languages = clean_str(body.get("languages"), 1000, name="languages")
    cv_body = _build_cv(full_name, email, phone, objective, education, projects, clubs, skills, languages)
    conn = _conn()
    try:
        cur = conn.execute(
            "INSERT INTO adm_cv (user_id, full_name, email, phone, objective, education, projects, clubs, skills, languages, body) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], full_name, email, phone, objective, education, projects, clubs, skills, languages, cv_body))
        audit_action(conn, user["id"], "admission_cv_create", full_name[:80])
        conn.commit()
        row = dict(conn.execute("SELECT * FROM adm_cv WHERE id=?", (cur.lastrowid,)).fetchone())
        return ok({"item": row}, 201)
    finally:
        conn.close()


def update_cv(h, user, body, query, params):
    conn = _conn()
    try:
        item = own_row(conn, "adm_cv", clean_int(params["id"], "id"), user["id"])
        vals = _extract(body, {
            "full_name": ("str", 200, False, ""), "email": ("str", 200, False, ""),
            "phone": ("str", 50, False, ""), "objective": ("str", 1000, False, ""),
            "education": ("str", 3000, False, ""), "projects": ("str", 3000, False, ""),
            "clubs": ("str", 3000, False, ""), "skills": ("str", 2000, False, ""),
            "languages": ("str", 1000, False, "")}, existing=item)
        merged = dict(item)
        merged.update(vals)
        merged["body"] = _build_cv(merged["full_name"], merged["email"], merged["phone"],
                                   merged["objective"], merged["education"], merged["projects"],
                                   merged["clubs"], merged["skills"], merged["languages"])
        conn.execute("UPDATE adm_cv SET full_name=?, email=?, phone=?, objective=?, "
                     "education=?, projects=?, clubs=?, skills=?, languages=?, body=? WHERE id=?",
                     (merged["full_name"], merged["email"], merged["phone"], merged["objective"],
                      merged["education"], merged["projects"], merged["clubs"], merged["skills"],
                      merged["languages"], merged["body"], item["id"]))
        conn.commit()
        row = dict(conn.execute("SELECT * FROM adm_cv WHERE id=?", (item["id"],)).fetchone())
        return ok({"item": row})
    finally:
        conn.close()


def download_cv(h, user, body, query, params):
    conn = _conn()
    try:
        row = own_row(conn, "adm_cv", clean_int(params["id"], "id"), user["id"])
        return ok({"filename": "first-cv-%s.txt" % re.sub(r"[^a-z0-9]+", "-",
                   (row["full_name"] or "student").lower().strip("-")),
                   "text": row["body"], "note": "DRAFT — edit in your own words before sending. This draft is never sent anywhere by this app."})
    finally:
        conn.close()


def get_linkedin(h, user, body, query, params):
    conn = _conn()
    try:
        row = conn.execute("SELECT * FROM adm_linkedin WHERE user_id=?",
                           (user["id"],)).fetchone()
        item = dict(row) if row else None
        checklist = []
        if item:
            checklist = [
                {"key": "headline", "label_bn": "হেডলাইন লেখা", "label_en": "Headline written",
                 "done": bool(item["headline"].strip())},
                {"key": "about", "label_bn": "About লেখা", "label_en": "About section written",
                 "done": bool(item["about"].strip())},
                {"key": "education", "label_bn": "শিক্ষা যোগ করা", "label_en": "Education added",
                 "done": bool(item["education"].strip())},
                {"key": "skills", "label_bn": "দক্ষতা যোগ করা", "label_en": "Skills added",
                 "done": bool(item["skills"].strip())},
                {"key": "projects", "label_bn": "প্রজেক্ট যোগ করা", "label_en": "Projects added",
                 "done": bool(item["projects"].strip())},
                {"key": "photo", "label_bn": "প্রোফাইল ছবি তৈরি", "label_en": "Profile photo ready",
                 "done": bool(item["photo_ready"])},
                {"key": "volunteering", "label_bn": "স্বেচ্ছাসেবা যোগ করা", "label_en": "Volunteering added",
                 "done": bool(item["volunteering"].strip())},
                {"key": "connections_plan", "label_bn": "সংযোগের খসড়া লেখা", "label_en": "Connections plan written",
                 "done": bool(item["connections_plan"].strip())},
            ]
        return ok({"item": item, "checklist": checklist,
                   "done_count": sum(1 for c in checklist if c["done"]),
                   "total_count": len(checklist),
                   "note": "DRAFT profile — LinkedIn is never opened or posted to "
                           "from here. Copy the draft into LinkedIn yourself. / "
                           "খসড়া প্রোফাইল — এখান থেকে LinkedIn খোলা বা পোস্ট করা হয় না।"})
    finally:
        conn.close()


def save_linkedin(h, user, body, query, params):
    vals = _extract(body, LINKEDIN_SPEC)
    conn = _conn()
    try:
        row = conn.execute("SELECT id FROM adm_linkedin WHERE user_id=?",
                           (user["id"],)).fetchone()
        if row:
            sets = ", ".join("%s=?" % k for k in vals)
            conn.execute("UPDATE adm_linkedin SET %s WHERE user_id=?" % sets,
                         list(vals.values()) + [user["id"]])
        else:
            cols = ["user_id"] + list(vals.keys())
            conn.execute(
                "INSERT INTO adm_linkedin (%s) VALUES (%s)"
                % (", ".join(cols), ", ".join(["?"] * len(cols))),
                [user["id"]] + list(vals.values()))
        conn.commit()
        item = dict(conn.execute("SELECT * FROM adm_linkedin WHERE user_id=?",
                                 (user["id"],)).fetchone())
        return ok({"item": item})
    finally:
        conn.close()


# ------------------------------------------------------------ deadline alerts (scheduler)

def _due_info(conn, user_id, ref_type, ref_id):
    table = {"target": ("adm_targets", "institution", "apply_deadline"),
             "target_exam": ("adm_targets", "institution", "exam_date"),
             "scholarship": ("adm_scholarships", "name", "deadline"),
             "abroad_app": ("adm_abroad_apps", "university", "deadline"),
             "internship": ("adm_internships", "company", "deadline")}.get(ref_type)
    if not table:
        raise ValueError("ref_type must be target, target_exam, scholarship, abroad_app or internship")
    t, namecol, datecol = table
    row = own_row(conn, t, clean_int(ref_id, "ref_id"), user_id)
    due = row.get(datecol)
    if not due:
        raise ValueError("that item has no date entered — add a date first")
    return row, row[namecol], due


def create_alert(h, user, body, query, params):
    """Schedule a deadline alert. run_at = due date minus days_before, 08:00.
    The alert only creates a reminder + audit entry — never applies/pays."""
    ref_type = clean_enum(body.get("ref_type"),
                          ("target", "target_exam", "scholarship", "abroad_app", "internship"),
                          name="ref_type")
    ref_id = clean_int(body.get("ref_id"), "ref_id")
    days_before = clean_int(body.get("days_before"), "days_before",
                            minimum=0, maximum=365, default=3)
    repeat = clean_enum(body.get("repeat"), ("once", "daily", "weekly"),
                        name="repeat", default="once")
    conn = _conn()
    try:
        row, label, due = _due_info(conn, user["id"], ref_type, ref_id)
        due_d = datetime.strptime(due, "%Y-%m-%d").date()
        run_d = due_d - timedelta(days=days_before)
        run_at = run_d.isoformat() + " 08:00:00"
        kind = ("admission_exam_alert" if ref_type == "target_exam"
                else "admission_deadline_alert")
        payload = {"ref_type": ref_type, "ref_id": ref_id, "label": label,
                   "due_date": due}
        job_id = schedule_job(conn, user["id"], kind, payload, run_at, repeat)
        audit_action(conn, user["id"], "admission_alert_schedule",
                     "%s %s due %s run %s" % (kind, label[:60], due, run_at))
        conn.commit()
        return ok({"job_id": job_id, "kind": kind, "run_at": run_at,
                   "label": label, "due_date": due,
                   "note": "Alert only creates a reminder when it fires — "
                           "nothing is applied or paid. / শুধু রিমাইন্ডার আসবে।"}, 201)
    finally:
        conn.close()


def list_alerts(h, user, body, query, params):
    conn = _conn()
    try:
        conn.execute(SCHEDULER_JOBS_DDL)
        conn.commit()
        rows = conn.execute(
            "SELECT * FROM scheduler_jobs WHERE user_id=? AND kind LIKE 'admission%' "
            "ORDER BY run_at DESC LIMIT 100", (user["id"],)).fetchall()
        items = row_dicts(rows)
        for it in items:
            try:
                it["payload"] = json.loads(it.get("payload") or "{}")
            except Exception:
                it["payload"] = {}
        return ok({"items": items})
    finally:
        conn.close()


def _alert_reminder(conn, user_id, title):
    """Create the reminder once (no duplicates for the same title)."""
    row = conn.execute(
        "SELECT id FROM reminders WHERE user_id=? AND title=? AND done=0",
        (user_id, title)).fetchone()
    if row:
        return False
    conn.execute("INSERT INTO reminders (user_id, title) VALUES (?, ?)",
                 (user_id, title))
    return True


def execute_deadline_alert(conn, user, payload):
    """SCHEDULED kind: admission_deadline_alert.
    Payload: {ref_type, ref_id, label, due_date}.
    Creates a reminder + audit entry only. Never applies or pays."""
    label = clean_str(payload.get("label"), 200, name="label")
    due = clean_date(payload.get("due_date"), "due_date", required=True)
    title = "⏰ Deadline: %s — %s. Verify with the official source." % (label, due)
    created = _alert_reminder(conn, user["id"], title)
    audit_action(conn, user["id"], "admission_deadline_alert",
                 "%s due %s (reminder=%s)" % (label[:80], due, created))
    conn.commit()
    return {"alert": "deadline", "label": label, "due_date": due,
            "reminder_created": created}


def execute_exam_alert(conn, user, payload):
    """SCHEDULED kind: admission_exam_alert.
    Payload: {ref_type: 'target_exam', ref_id, label, due_date}.
    Creates a reminder + audit entry only."""
    label = clean_str(payload.get("label"), 200, name="label")
    due = clean_date(payload.get("due_date"), "due_date", required=True)
    title = "📝 Exam: %s — %s. Check your admit card & centre." % (label, due)
    created = _alert_reminder(conn, user["id"], title)
    audit_action(conn, user["id"], "admission_exam_alert",
                 "%s exam %s (reminder=%s)" % (label[:80], due, created))
    conn.commit()
    return {"alert": "exam", "label": label, "due_date": due,
            "reminder_created": created}


SCHEDULED_ACTIONS = {
    "admission_deadline_alert": execute_deadline_alert,
    "admission_exam_alert": execute_exam_alert,
}


ROUTES = [
    ("GET", "/api/v2/admission/summary", "summary"),
    ("GET", "/api/v2/admission/upcoming", "upcoming"),
    ("GET", "/api/v2/admission/private-compare", "private_compare"),
    ("GET", "/api/v2/admission/gpa-score", "gpa_score"),
    ("GET", "/api/v2/admission/targets", "list_targets"),
    ("POST", "/api/v2/admission/targets", "create_target"),
    ("GET", "/api/v2/admission/targets/{id}", "get_target"),
    ("PUT", "/api/v2/admission/targets/{id}", "update_target"),
    ("DELETE", "/api/v2/admission/targets/{id}", "delete_target"),
    ("GET", "/api/v2/admission/targets/{id}/plan", "target_plan"),
    ("GET", "/api/v2/admission/targets/{id}/mocks/compare", "mock_compare"),
    ("GET", "/api/v2/admission/targets/{id}/syllabus", "list_syllabus"),
    ("POST", "/api/v2/admission/targets/{id}/syllabus", "create_syllabus"),
    ("PUT", "/api/v2/admission/syllabus/{id}", "update_syllabus"),
    ("DELETE", "/api/v2/admission/syllabus/{id}", "delete_syllabus"),
    ("GET", "/api/v2/admission/targets/{id}/mocks", "list_mocks"),
    ("POST", "/api/v2/admission/targets/{id}/mocks", "create_mock"),
    ("PUT", "/api/v2/admission/mocks/{id}", "update_mock"),
    ("DELETE", "/api/v2/admission/mocks/{id}", "delete_mock"),
    ("GET", "/api/v2/admission/targets/{id}/examday", "list_examday"),
    ("POST", "/api/v2/admission/targets/{id}/examday", "create_examday"),
    ("PUT", "/api/v2/admission/examday/{id}", "update_examday"),
    ("DELETE", "/api/v2/admission/examday/{id}", "delete_examday"),
    ("GET", "/api/v2/admission/scholarships", "list_scholarships"),
    ("POST", "/api/v2/admission/scholarships", "create_scholarship"),
    ("GET", "/api/v2/admission/scholarships/{id}", "get_scholarship"),
    ("PUT", "/api/v2/admission/scholarships/{id}", "update_scholarship"),
    ("DELETE", "/api/v2/admission/scholarships/{id}", "delete_scholarship"),
    ("GET", "/api/v2/admission/loans", "list_loans"),
    ("POST", "/api/v2/admission/loans", "create_loan"),
    ("GET", "/api/v2/admission/loans/{id}", "get_loan"),
    ("PUT", "/api/v2/admission/loans/{id}", "update_loan"),
    ("DELETE", "/api/v2/admission/loans/{id}", "delete_loan"),
    ("GET", "/api/v2/admission/loans/{id}/draft", "loan_draft"),
    ("GET", "/api/v2/admission/loans/{id}/repayment-plan", "loan_repayment"),
    ("GET", "/api/v2/admission/coaching", "list_coaching"),
    ("POST", "/api/v2/admission/coaching", "create_coaching"),
    ("DELETE", "/api/v2/admission/coaching/{id}", "delete_coaching"),
    ("GET", "/api/v2/admission/subjects", "list_subjects"),
    ("POST", "/api/v2/admission/subjects", "create_subject"),
    ("DELETE", "/api/v2/admission/subjects/{id}", "delete_subject"),
    ("GET", "/api/v2/admission/subjects/ranked", "subject_ranked"),
    ("GET", "/api/v2/admission/eligibility", "list_eligibility"),
    ("POST", "/api/v2/admission/eligibility", "create_eligibility"),
    ("DELETE", "/api/v2/admission/eligibility/{id}", "delete_eligibility"),
    ("GET", "/api/v2/admission/quota", "list_quota"),
    ("POST", "/api/v2/admission/quota", "create_quota"),
    ("PUT", "/api/v2/admission/quota/{id}", "update_quota"),
    ("DELETE", "/api/v2/admission/quota/{id}", "delete_quota"),
    ("GET", "/api/v2/admission/abroad", "list_abroad"),
    ("POST", "/api/v2/admission/abroad", "create_abroad"),
    ("DELETE", "/api/v2/admission/abroad/{id}", "delete_abroad"),
    ("GET", "/api/v2/admission/abroad-apps", "list_abroad_apps"),
    ("POST", "/api/v2/admission/abroad-apps", "create_abroad_app"),
    ("PUT", "/api/v2/admission/abroad-apps/{id}", "update_abroad_app"),
    ("DELETE", "/api/v2/admission/abroad-apps/{id}", "delete_abroad_app"),
    ("GET", "/api/v2/admission/sops", "list_sops"),
    ("POST", "/api/v2/admission/sops", "create_sop"),
    ("GET", "/api/v2/admission/sops/{id}", "get_sop"),
    ("DELETE", "/api/v2/admission/sops/{id}", "delete_sop"),
    ("GET", "/api/v2/admission/internships", "list_internships"),
    ("POST", "/api/v2/admission/internships", "create_internship"),
    ("PUT", "/api/v2/admission/internships/{id}", "update_internship"),
    ("DELETE", "/api/v2/admission/internships/{id}", "delete_internship"),
    ("GET", "/api/v2/admission/jobs", "list_jobs"),
    ("POST", "/api/v2/admission/jobs", "create_job"),
    ("PUT", "/api/v2/admission/jobs/{id}", "update_job"),
    ("DELETE", "/api/v2/admission/jobs/{id}", "delete_job"),
    ("GET", "/api/v2/admission/clubs", "list_clubs"),
    ("POST", "/api/v2/admission/clubs", "create_club"),
    ("PUT", "/api/v2/admission/clubs/{id}", "update_club"),
    ("DELETE", "/api/v2/admission/clubs/{id}", "delete_club"),
    ("GET", "/api/v2/admission/linkedin", "get_linkedin"),
    ("POST", "/api/v2/admission/linkedin", "save_linkedin"),
    ("GET", "/api/v2/admission/cv", "list_cvs"),
    ("POST", "/api/v2/admission/cv", "create_cv"),
    ("GET", "/api/v2/admission/cv/{id}", "get_cv"),
    ("PUT", "/api/v2/admission/cv/{id}", "update_cv"),
    ("DELETE", "/api/v2/admission/cv/{id}", "delete_cv"),
    ("GET", "/api/v2/admission/cv/{id}/download", "download_cv"),
    ("GET", "/api/v2/admission/alerts", "list_alerts"),
    ("POST", "/api/v2/admission/alerts", "create_alert"),
]

# ------------------------------------------------------------ AI intents

AI_INTENTS = [
    {"name": "admission_target_add", "bn": ["ভর্তি", "ভর্তি পরীক্ষা"],
     "en": ["admission target", "add admission", "apply to university",
            "university admission"], "fn": "ai_target_add"},
    {"name": "admission_scholarship_add", "bn": ["স্কলারশিপ", "বৃত্তি"],
     "en": ["scholarship", "add scholarship"], "fn": "ai_scholarship_add"},
    {"name": "admission_sop_draft", "bn": ["এসওপি", "মোটিভেশন লেটার"],
     "en": ["sop", "motivation letter", "statement of purpose"],
     "fn": "ai_sop_draft"},
]


def ai_target_add(conn, user_id, message, lang):
    m = re.search(r"(\d{4}-\d{2}-\d{2})", message)
    if not m:
        return {"intent": "admission_target_add",
                "reply": "কোন বিশ্ববিদ্যালয় ও পরীক্ষার তারিখ দিন (YYYY-MM-DD), যেমন: add admission Dhaka University unit A on 2027-01-15\n"
                         "Give the university and exam date (YYYY-MM-DD), e.g. add admission Dhaka University unit A on 2027-01-15",
                "sources": [], "preview": None}
    exam_date = m.group(1)
    try:
        datetime.strptime(exam_date, "%Y-%m-%d")
    except ValueError:
        return None
    rest = re.sub(r"(?i)add admission|admission target|apply to university|university admission|ভর্তি পরীক্ষা|ভর্তি",
                  "", message).replace(exam_date, "").strip(" .,-")
    unit_m = re.search(r"(?i)unit\s*([abc])\b", rest)
    unit = unit_m.group(1).upper() if unit_m else ""
    if unit_m:
        rest = (rest[:unit_m.start()] + " " + rest[unit_m.end():]).strip(" .,-")
        # A leftover preposition ("on") from "... unit A on <date>" must go,
        # and the two halves must be joined with a space ("Universityon" bug).
        rest = re.sub(r"(?i)\s+on\s*$", "", rest).strip()
        rest = re.sub(r"\s+", " ", rest)
    institution = rest[:200] if rest else "University"
    return {"intent": "admission_target_add",
            "reply": "এই ভর্তি লক্ষ্যটি যোগ করব? অনুমোদন দিলে যোগ হবে। তারিখ আপনার দেওয়া।\n"
                     "Shall I add this admission target? It will be added once you approve.",
            "sources": [],
            "preview": {"kind": "admission_target_create",
                        "summary": "Admission target: %s unit %s, exam %s" % (institution, unit or "-", exam_date),
                        "payload": {"institution": institution, "track": "other",
                                    "unit": unit, "exam_date": exam_date}}}


def ai_scholarship_add(conn, user_id, message, lang):
    m = re.search(r"(\d{4}-\d{2}-\d{2})", message)
    rest = re.sub(r"(?i)add scholarship|scholarship|স্কলারশিপ|বৃত্তি", "", message)
    if m:
        rest = rest.replace(m.group(1), "")
    name = rest.strip(" .,-")[:200]
    if not name:
        return {"intent": "admission_scholarship_add",
                "reply": "স্কলারশিপের নাম ও শেষ তারিখ দিন, যেমন: add scholarship MEXT 2027-05-20\n"
                         "Give the scholarship name and deadline, e.g. add scholarship MEXT 2027-05-20",
                "sources": [], "preview": None}
    payload = {"name": name, "kind": "foreign" if name.upper() in
               ("MEXT", "CHEVENING", "ERASMUS", "DAAD") else "govt"}
    if m:
        payload["deadline"] = m.group(1)
    return {"intent": "admission_scholarship_add",
            "reply": "এই স্কলারশিপটি ট্র্যাক করব? অনুমোদন দিলে যোগ হবে।\n"
                     "Shall I track this scholarship? It will be added once you approve.",
            "sources": [],
            "preview": {"kind": "admission_scholarship_create",
                        "summary": "Scholarship: %s%s" % (name, (" deadline " + m.group(1)) if m else ""),
                        "payload": payload}}


def ai_sop_draft(conn, user_id, message, lang):
    m = re.search(r"(?i)(?:sop|motivation letter|statement of purpose|এসওপি|মোটিভেশন লেটার)\s+(?:for|to|at)?\s*(.+?)\s*$", message)
    uni = m.group(1).strip(" .,-")[:200] if m and m.group(1) else ""
    if not uni:
        return {"intent": "admission_sop_draft",
                "reply": "কোন বিশ্ববিদ্যালয়ের SOP চান? যেমন: SOP for University of Tokyo\n"
                         "Which university is the SOP for? e.g. SOP for University of Tokyo",
                "sources": [], "preview": None}
    return {"intent": "admission_sop_draft",
            "reply": "এই বিশ্ববিদ্যালয়ের SOP-র খসড়া বানাব? শুধু খসড়া — কোথাও পাঠানো হবে না।\n"
                     "Shall I draft an SOP for this university? Draft only — never sent anywhere.",
            "sources": [],
            "preview": {"kind": "admission_sop_create",
                        "summary": "SOP draft for %s" % uni,
                        "payload": {"university": uni, "programme": "", "country": "",
                                    "story": "", "why_this": "", "goals": "",
                                    "word_limit": 1000}}}


def execute_target_create(conn, user, payload):
    vals = _extract(payload, TARGET_SPEC)
    cols = ["user_id"] + list(vals.keys())
    cur = conn.execute(
        "INSERT INTO adm_targets (%s) VALUES (%s)"
        % (", ".join(cols), ", ".join(["?"] * len(cols))),
        [user["id"]] + list(vals.values()))
    conn.commit()
    return {"target_id": cur.lastrowid}


def execute_scholarship_create(conn, user, payload):
    vals = _extract(payload, SCHOL_SPEC)
    cols = ["user_id"] + list(vals.keys())
    cur = conn.execute(
        "INSERT INTO adm_scholarships (%s) VALUES (%s)"
        % (", ".join(cols), ", ".join(["?"] * len(cols))),
        [user["id"]] + list(vals.values()))
    conn.commit()
    return {"scholarship_id": cur.lastrowid}


def execute_sop_create(conn, user, payload):
    university = clean_str(payload.get("university"), 200, required=True, name="university")
    programme = clean_str(payload.get("programme"), 200, name="programme")
    country = clean_str(payload.get("country"), 100, name="country")
    story = clean_str(payload.get("story"), 10000, name="story")
    why_this = clean_str(payload.get("why_this"), 10000, name="why_this")
    goals = clean_str(payload.get("goals"), 10000, name="goals")
    word_limit = clean_int(payload.get("word_limit"), "word_limit",
                           minimum=100, maximum=10000, default=1000)
    sop_body = _build_sop(university, programme, country, story, why_this, goals, word_limit)
    cur = conn.execute(
        "INSERT INTO adm_sops (user_id, university, programme, country, story, why_this, goals, word_limit, body) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (user["id"], university, programme, country, story, why_this, goals, word_limit, sop_body))
    conn.commit()
    return {"sop_id": cur.lastrowid, "word_count": len(sop_body.split())}


PREVIEW_EXECUTORS = {
    "admission_target_create": execute_target_create,
    "admission_scholarship_create": execute_scholarship_create,
    "admission_sop_create": execute_sop_create,
}
