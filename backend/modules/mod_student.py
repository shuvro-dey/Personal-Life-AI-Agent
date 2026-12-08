"""Student hub — syllabus, exams, revision, drafts, citations, scholarships,
admissions, mess, tuition, attendance, weak subjects, parent report, goals.
Category 21, features 501, 503, 504(link), 507, 526, 527, 528, 531, 533,
550, 551-554(link), 557, 577, 580, 589, 590, 591, 592, 600.
Stdlib only. NEVER invents dates/facts: every exam date, scholarship
deadline and admission date is user-entered; drafts are labelled DRAFT and
built only from the user's own topic/data; MCQ lives in the learn module
(this page links there). All AI actions go through a preview.
"""
import json
import re
from datetime import date, datetime, timedelta

import db
from modules._common import (
    audit_action, check_text, clean_date, clean_enum, clean_float, clean_int,
    clean_str, err, ok, own_row, page_params, row_dicts, schedule_job,
)

META = {
    "slug": "student",
    "title_bn": "শিক্ষার্থী", "title_en": "Student",
    "group_bn": "শিক্ষা", "group_en": "Education",
    "icon": "🎓",
    "features": [501, 503, 507, 526, 527, 528, 531, 533, 550, 557, 577, 580,
                 589, 590, 591, 592, 600],
}

TABLES = [
    """CREATE TABLE IF NOT EXISTS stu_syllabus (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        subject TEXT NOT NULL, chapter TEXT NOT NULL,
        exam_date TEXT, status TEXT NOT NULL DEFAULT 'not_started',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS stu_revisions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        subject TEXT NOT NULL, chapter TEXT NOT NULL,
        review_date TEXT NOT NULL, round_no INTEGER NOT NULL DEFAULT 1,
        done INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS stu_exams (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL, subject TEXT NOT NULL DEFAULT '',
        exam_date TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS stu_drafts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        kind TEXT NOT NULL, topic TEXT NOT NULL, body TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS stu_citations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        style TEXT NOT NULL, author TEXT NOT NULL, title TEXT NOT NULL,
        year INTEGER NOT NULL, publisher TEXT NOT NULL DEFAULT '',
        formatted TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS stu_scholarships (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL, deadline TEXT, status TEXT NOT NULL DEFAULT 'to_apply',
        documents TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS stu_admissions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        institution TEXT NOT NULL, unit TEXT NOT NULL DEFAULT '',
        exam_date TEXT, status TEXT NOT NULL DEFAULT 'planning',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS stu_mess (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        month TEXT NOT NULL, member_name TEXT NOT NULL,
        amount REAL NOT NULL, note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS stu_tuition (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        student_name TEXT NOT NULL, amount REAL NOT NULL,
        month TEXT NOT NULL, paid INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS stu_attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        subject TEXT NOT NULL, total_classes INTEGER NOT NULL,
        attended INTEGER NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS stu_results (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        subject TEXT NOT NULL, score REAL NOT NULL, total REAL NOT NULL,
        exam TEXT NOT NULL DEFAULT '', date TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS stu_weak (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        subject TEXT NOT NULL, reason TEXT NOT NULL DEFAULT '',
        plan TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS stu_goals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL, target_date TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS stu_roommates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL, area TEXT NOT NULL DEFAULT '',
        budget REAL NOT NULL DEFAULT 0, campus TEXT NOT NULL DEFAULT '',
        looking_for TEXT NOT NULL DEFAULT '', contact TEXT NOT NULL DEFAULT '',
        note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS stu_group_peers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        group_id INTEGER NOT NULL, name TEXT NOT NULL,
        subject TEXT NOT NULL DEFAULT '', availability TEXT NOT NULL DEFAULT '',
        note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS stu_note_shares (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        group_id INTEGER NOT NULL, note_title TEXT NOT NULL,
        note_body TEXT NOT NULL DEFAULT '', shared_by TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'draft',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]

DRAFT_KINDS = ("assignment_outline", "lab_report", "thesis_proposal",
               "research_section", "fieldwork_report", "ethics_letter",
               "conference_abstract", "internship_application", "fyp_proposal",
               "certificate_application", "teacher_message", "landlord_message",
               "presentation_draft", "supervisor_minutes", "bangla_essay")
SYL_STATUS = ("not_started", "in_progress", "done", "revision")
SCHOL_STATUS = ("to_apply", "applied", "result_waiting", "got_it", "rejected")
ADM_STATUS = ("planning", "applied", "admit_card", "exam_done", "selected", "rejected")
MONTH_RE = re.compile(r"^\d{4}-\d{2}$")


def _conn():
    return db.get_conn()


def _pct(a, b):
    return round(100.0 * a / b, 1) if b else 0.0


def _with_pct(rows):
    out = row_dicts(rows)
    for r in out:
        if "attended" in r and "total_classes" in r:
            r["pct"] = _pct(r["attended"], r["total_classes"])
        if "score" in r and "total" in r:
            r["pct"] = _pct(r["score"], r["total"])
    return out


# ---------------------------------------------------------------- summary / parent report

def summary(h, user, body, query, params):
    conn = _conn()
    try:
        exams = conn.execute(
            "SELECT * FROM stu_exams WHERE user_id=? AND exam_date>=date('now') ORDER BY exam_date LIMIT 5",
            (user["id"],)).fetchall()
        syl = conn.execute(
            "SELECT COUNT(*) t, SUM(CASE WHEN status='done' THEN 1 ELSE 0 END) d FROM stu_syllabus WHERE user_id=?",
            (user["id"],)).fetchone()
        att = conn.execute(
            "SELECT COALESCE(SUM(attended),0) a, COALESCE(SUM(total_classes),0) t FROM stu_attendance WHERE user_id=?",
            (user["id"],)).fetchone()
        mess_total = conn.execute(
            "SELECT COALESCE(SUM(amount),0) s FROM stu_mess WHERE user_id=? AND month=strftime('%Y-%m','now')",
            (user["id"],)).fetchone()["s"]
        tut = conn.execute(
            "SELECT COALESCE(SUM(amount),0) s FROM stu_tuition WHERE user_id=? AND month=strftime('%Y-%m','now')",
            (user["id"],)).fetchone()["s"]
        return ok({
            "upcoming_exams": _with_pct(exams),
            "syllabus_total": syl["t"] or 0, "syllabus_done": syl["d"] or 0,
            "syllabus_pct": _pct(syl["d"] or 0, syl["t"] or 0),
            "attendance_pct": _pct(att["a"], att["t"]),
            "mess_total_this_month": mess_total, "tuition_this_month": tut,
            "weak_count": conn.execute("SELECT COUNT(*) c FROM stu_weak WHERE user_id=?", (user["id"],)).fetchone()["c"],
        })
    finally:
        conn.close()


def parent_report(h, user, body, query, params):
    """Summary page from the user's REAL data only — nothing invented."""
    conn = _conn()
    try:
        att_rows = conn.execute(
            "SELECT subject, SUM(attended) a, SUM(total_classes) t FROM stu_attendance "
            "WHERE user_id=? GROUP BY subject", (user["id"],)).fetchall()
        attendance = [{"subject": r["subject"], "attended": r["a"], "total": r["t"],
                       "pct": _pct(r["a"], r["t"])} for r in att_rows]
        res_rows = conn.execute(
            "SELECT subject, AVG(score*100.0/total) avg_pct FROM stu_results "
            "WHERE user_id=? AND total>0 GROUP BY subject", (user["id"],)).fetchall()
        results = [{"subject": r["subject"], "avg_pct": round(r["avg_pct"], 1)} for r in res_rows]
        weak = row_dicts(conn.execute(
            "SELECT * FROM stu_weak WHERE user_id=? ORDER BY id DESC", (user["id"],)).fetchall())
        mess = conn.execute(
            "SELECT COALESCE(SUM(amount),0) s FROM stu_mess WHERE user_id=? AND month=strftime('%Y-%m','now')",
            (user["id"],)).fetchone()["s"]
        tut = conn.execute(
            "SELECT COALESCE(SUM(amount),0) s FROM stu_tuition WHERE user_id=? AND month=strftime('%Y-%m','now')",
            (user["id"],)).fetchone()["s"]
        syl = conn.execute(
            "SELECT COUNT(*) t, SUM(CASE WHEN status='done' THEN 1 ELSE 0 END) d FROM stu_syllabus WHERE user_id=?",
            (user["id"],)).fetchone()
        exams = row_dicts(conn.execute(
            "SELECT * FROM stu_exams WHERE user_id=? AND exam_date>=date('now') ORDER BY exam_date LIMIT 5",
            (user["id"],)).fetchall())
        return ok({"generated_at": date.today().isoformat(),
                   "attendance": attendance, "results": results, "weak_subjects": weak,
                   "mess_total_this_month": mess, "tuition_this_month": tut,
                   "syllabus_done": syl["d"] or 0, "syllabus_total": syl["t"] or 0,
                   "upcoming_exams": exams,
                   "note": "This report uses only data you entered. / এই রিপোর্টে শুধু আপনার দেওয়া তথ্যই আছে।"})
    finally:
        conn.close()


# ---------------------------------------------------------------- syllabus

def list_syllabus(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM stu_syllabus WHERE user_id=? ORDER BY subject, id",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_syllabus(h, user, body, query, params):
    subject = clean_str(body.get("subject"), 100, required=True, name="subject")
    chapter = clean_str(body.get("chapter"), 200, required=True, name="chapter")
    exam_date = clean_date(body.get("exam_date"), "exam_date")
    status = clean_enum(body.get("status"), SYL_STATUS, name="status", default="not_started")
    conn = _conn()
    try:
        cur = conn.execute(
            "INSERT INTO stu_syllabus (user_id, subject, chapter, exam_date, status) VALUES (?, ?, ?, ?, ?)",
            (user["id"], subject, chapter, exam_date, status))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM stu_syllabus WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def update_syllabus(h, user, body, query, params):
    conn = _conn()
    try:
        item = own_row(conn, "stu_syllabus", clean_int(params["id"], "id"), user["id"])
        status = clean_enum(body.get("status"), SYL_STATUS, name="status", default=item["status"])
        exam_date = clean_date(body.get("exam_date"), "exam_date")
        if exam_date is None:
            exam_date = item["exam_date"]
        conn.execute("UPDATE stu_syllabus SET status=?, exam_date=? WHERE id=?",
                     (status, exam_date, item["id"]))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM stu_syllabus WHERE id=?", (item["id"],)).fetchone())})
    finally:
        conn.close()


def delete_syllabus(h, user, body, query, params):
    conn = _conn()
    try:
        own_row(conn, "stu_syllabus", clean_int(params["id"], "id"), user["id"])
        conn.execute("DELETE FROM stu_syllabus WHERE id=?", (params["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- revision planner

def list_revisions(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute(
            "SELECT * FROM stu_revisions WHERE user_id=? ORDER BY review_date, id",
            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_revision(h, user, body, query, params):
    subject = clean_str(body.get("subject"), 100, required=True, name="subject")
    chapter = clean_str(body.get("chapter"), 200, required=True, name="chapter")
    review_date = clean_date(body.get("review_date"), "review_date", required=True)
    rnd = clean_int(body.get("round_no"), "round_no", minimum=1, maximum=10, default=1)
    conn = _conn()
    try:
        cur = conn.execute(
            "INSERT INTO stu_revisions (user_id, subject, chapter, review_date, round_no) VALUES (?, ?, ?, ?, ?)",
            (user["id"], subject, chapter, review_date, rnd))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM stu_revisions WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def done_revision(h, user, body, query, params):
    conn = _conn()
    try:
        item = own_row(conn, "stu_revisions", clean_int(params["id"], "id"), user["id"])
        conn.execute("UPDATE stu_revisions SET done=1 WHERE id=?", (item["id"],))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM stu_revisions WHERE id=?", (item["id"],)).fetchone())})
    finally:
        conn.close()


def delete_revision(h, user, body, query, params):
    conn = _conn()
    try:
        own_row(conn, "stu_revisions", clean_int(params["id"], "id"), user["id"])
        conn.execute("DELETE FROM stu_revisions WHERE id=?", (params["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def revision_plan(h, user, body, query, params):
    """Spaced plan (1, 3, 7, 14 days) for the user's unfinished chapters,
    capped at the user's exam date. A plan only — nothing is scheduled."""
    exam_date = clean_date((query.get("exam_date", [""])[0]), "exam_date")
    subject = (query.get("subject", [""])[0] or "").strip()
    exam = None
    if exam_date:
        exam = datetime.strptime(exam_date, "%Y-%m-%d").date()
    conn = _conn()
    try:
        if subject:
            rows = conn.execute(
                "SELECT * FROM stu_syllabus WHERE user_id=? AND subject=? AND status!='done' ORDER BY id",
                (user["id"], subject)).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM stu_syllabus WHERE user_id=? AND status!='done' ORDER BY subject, id",
                (user["id"],)).fetchall()
        plan = []
        for ch in rows:
            for rnd, gap in enumerate((1, 3, 7, 14), start=1):
                d = date.today() + timedelta(days=gap)
                if exam and d > exam:
                    break
                plan.append({"subject": ch["subject"], "chapter": ch["chapter"],
                             "round_no": rnd, "review_date": d.isoformat()})
        plan.sort(key=lambda p: (p["review_date"], p["subject"]))
        return ok({"plan": plan, "exam_date": exam_date,
                   "note": "Spaced plan (1/3/7/14 days) from YOUR chapters and YOUR exam date only. "
                           "Save the dates you want as revision entries. / "
                           "আপনার অধ্যায় ও পরীক্ষার তারিখ থেকে তৈরি পরিকল্পনা।"})
    finally:
        conn.close()


# ---------------------------------------------------------------- exams + countdown

def list_exams(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM stu_exams WHERE user_id=? ORDER BY exam_date",
                            (user["id"],)).fetchall()
        items = row_dicts(rows)
        for it in items:
            it["days_left"] = (datetime.strptime(it["exam_date"], "%Y-%m-%d").date() - date.today()).days
        return ok({"items": items})
    finally:
        conn.close()


def create_exam(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    subject = clean_str(body.get("subject"), 100, name="subject")
    exam_date = clean_date(body.get("exam_date"), "exam_date", required=True)
    conn = _conn()
    try:
        cur = conn.execute(
            "INSERT INTO stu_exams (user_id, title, subject, exam_date) VALUES (?, ?, ?, ?)",
            (user["id"], title, subject, exam_date))
        audit_action(conn, user["id"], "student_exam_create", "%s %s" % (title[:80], exam_date))
        conn.commit()
        row = dict(conn.execute("SELECT * FROM stu_exams WHERE id=?", (cur.lastrowid,)).fetchone())
        row["days_left"] = (datetime.strptime(exam_date, "%Y-%m-%d").date() - date.today()).days
        return ok({"exam": row}, 201)
    finally:
        conn.close()


def delete_exam(h, user, body, query, params):
    conn = _conn()
    try:
        own_row(conn, "stu_exams", clean_int(params["id"], "id"), user["id"])
        conn.execute("DELETE FROM stu_exams WHERE id=?", (params["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def exam_plan(h, user, body, query, params):
    conn = _conn()
    try:
        exam = own_row(conn, "stu_exams", clean_int(params["id"], "id"), user["id"])
        exam_d = datetime.strptime(exam["exam_date"], "%Y-%m-%d").date()
        days_left = (exam_d - date.today()).days
        rows = conn.execute(
            "SELECT * FROM stu_syllabus WHERE user_id=? AND status!='done' ORDER BY subject, id",
            (user["id"],)).fetchall()
        chapters = row_dicts(rows)
        plan = []
        if chapters and days_left > 0:
            study_days = max(1, days_left - (2 if days_left >= 7 else 0))
            per_day = max(1, -(-len(chapters) // study_days))
            for i in range(0, len(chapters), per_day):
                chunk = chapters[i:i + per_day]
                plan.append({"date": (date.today() + timedelta(days=len(plan))).isoformat(),
                             "chapters": ["%s — %s" % (c["subject"], c["chapter"]) for c in chunk]})
        return ok({"exam": exam, "days_left": days_left,
                   "remaining_chapters": len(chapters), "plan": plan,
                   "note": "Plan from YOUR exam date and YOUR unfinished chapters. / "
                           "আপনার পরীক্ষার তারিখ ও বাকি অধ্যায় থেকে তৈরি পরিকল্পনা।"})
    finally:
        conn.close()


# ---------------------------------------------------------------- drafts

def _build_draft(kind, topic, extra):
    topic = topic.strip()
    head = "DRAFT — খসড়া (preview only, never submitted automatically). Write it in your own words.\n\n"
    if kind == "assignment_outline":
        words = [w for w in re.split(r"\s+", topic) if len(w) > 2][:5]
        body = head + "Assignment outline: %s\n\n" % topic
        body += "1. Introduction — what is %s and why it matters\n" % topic
        body += "2. Objectives — 2-3 things this assignment will show\n"
        body += "3. Main points — %s\n" % (", ".join(words) if words else "[add your main points]")
        body += "4. Examples / evidence — from your own class notes and sources\n"
        body += "5. Conclusion — what you found, in your own words\n"
        body += "6. References — list the books/notes you actually used\n"
        return body
    if kind == "bangla_essay":
        pts = [p.strip() for p in (extra.get("points") or "").split(",") if p.strip()]
        body = head + "রচনা: %s\n\n" % topic
        body += "ভূমিকা — %s কী এবং কেন গুরুত্বপূর্ণ, নিজের ভাষায় ৩-৪ লাইন লেখো।\n\n" % topic
        body += "মূল অংশ — নিচের প্রতিটি পয়েন্ট নিয়ে এক অনুচ্ছেদ করে লেখো:\n"
        for i, p in enumerate(pts[:6] or ["[তোমার প্রথম পয়েন্ট]", "[তোমার দ্বিতীয় পয়েন্ট]", "[তোমার তৃতীয় পয়েন্ট]"], 1):
            body += "%d. %s — [এই পয়েন্টে কী বলবে, নিজের উদাহরণ দাও]\n" % (i, p)
        body += "\nউপসংহার — %s নিয়ে তোমার নিজের মতামত, ২-৩ লাইনে।\n" % topic
        body += "\nএটি মুখস্থ করার লেখা নয় — কাঠামো ও পয়েন্টের তালিকা মাত্র। নিজের ভাষায় লেখো।\n"
        return body
    if kind == "lab_report":
        exp = extra.get("experiment") or topic
        body = head + "Lab report: %s\n\n" % exp
        body += "Aim: [write the aim in your own words]\n"
        body += "Apparatus / materials: %s\n" % (extra.get("apparatus") or "[list what you used]")
        body += "Procedure:\n  1. [step 1]\n  2. [step 2]\n  3. [step 3]\n"
        body += "Observations / data: %s\n" % (extra.get("data") or "[paste your measured data table here]")
        body += "Result: [what the data shows]\nConclusion: [your conclusion, in your own words]\n"
        return body
    if kind == "research_section":
        sec = extra["section"] if "section" in extra else "Abstract"
        body = head + "Research paper — %s: %s\n\n" % (sec, topic)
        body += ("Section: %s\nWrite 150-200 words in your own words.\n"
                 "1. What this section must show\n2. Your data / evidence\n"
                 "3. What it means\nCheck every claim against your own data.\n" % sec)
        return body
    if kind == "fieldwork_report":
        body = head + "Fieldwork / internship report: %s\n\n" % topic
        body += ("1. Where and when (your own diary dates)\n"
                 "2. Daily work — what you actually did\n3. Skills you learned\n"
                 "4. Problems and how you solved them\n5. Supervisor comments\n"
                 "6. Evidence / photos list: [add your own]\n")
        return body
    if kind == "ethics_letter":
        body = head + "Research ethics permission letter — DRAFT\n\n"
        body += ("To: %s\nSubject: Permission for research on '%s'\n\n" % (
            extra.get("recipient") or "[ethics committee / institution]", topic))
        body += ("Purpose: [one paragraph, your own words]\n"
                 "Confidentiality: participants' information will be kept private and "
                 "names will not be published.\nConsent: a consent form is attached "
                 "for every participant.\nIf permission is not given, the alternative "
                 "plan is: [write your own].\n")
        return body
    if kind == "conference_abstract":
        body = head + "Conference abstract: %s\n\n" % topic
        body += ("Title: %s\nKeywords: [add 3-5]\n\n" % topic)
        body += ("Draft (keep within the conference word limit — check it yourself):\n"
                 "Research question: [one line]\nMain finding: [one line]\n"
                 "Why it matters: [one line]\nWrite it in your own words; never "
                 "copy another abstract.\n")
        return body
    if kind == "internship_application":
        body = head + "Internship application — DRAFT\n\n"
        body += ("To: %s\nSubject: Internship application — %s\n\n" % (
            extra.get("institution") or "[institution name]", topic))
        body += ("Dear Sir/Madam,\nI am applying for an internship in %s. "
                 "[Add: your institution, year, skills, and why this place — "
                 "in your own words.]\nI have attached my CV.\nThank you.\n" % topic)
        return body
    if kind == "fyp_proposal":
        body = head + "Final year project proposal: %s\n\n" % topic
        body += ("1. Problem — what is wrong today\n2. Solution — what you will build\n"
                 "3. Method — steps you will follow\n4. Milestones — [add your own dates]\n"
                 "5. Files / code versions — [list your own]\n")
        return body
    if kind == "certificate_application":
        body = head + "Certificate / transcript application — DRAFT\n\n"
        body += ("To: %s\nSubject: Application for %s\n\n" % (
            extra.get("institution") or "[registrar / exam office]", topic))
        body += ("Respected Sir/Madam,\nI request my %s. My details: "
                 "[name, roll, session — your own].\nDocuments attached: [list what "
                 "you actually attach]. Fee: [verify with the office — do not guess].\n" % topic)
        return body
    if kind == "teacher_message":
        body = head + "Message to teacher — DRAFT (preview only, never sent by itself)\n\n"
        body += "Topic: %s\n" % topic
        body += ("Respected %s,\nAssalamu Alaikum. %s\n" % (
            extra.get("recipient") or "[teacher's name]",
            extra.get("purpose") or "[write your reason: leave / re-exam / recommendation / late submission]"))
        body += ("[Add the details in your own words.]\nThank you.\n— [your name]\n")
        return body
    if kind == "landlord_message":
        body = head + "Message to mess landlord — DRAFT (preview only, never sent by itself)\n\n"
        body += "Topic: %s\n" % topic
        body += ("Assalamu Alaikum. %s\n" % (
            extra.get("purpose") or "[rent / water / electricity / repair / leaving notice / deposit return]"))
        body += ("[Add the details, dates and amounts in your own words.]\nThank you.\n")
        return body
    if kind == "presentation_draft":
        body = head + "Class presentation: %s\n\n" % topic
        body += ("Slide order:\n1. Title + why this topic matters\n"
                 "2. Main point 1 (with one example)\n3. Main point 2 (with one example)\n"
                 "4. Main point 3 (with one example)\n5. Conclusion + questions\n"
                 "Time: [add minutes per slide yourself]\nPractice: say it aloud twice.\n")
        return body
    if kind == "supervisor_minutes":
        body = head + "Supervisor meeting minutes — DRAFT\n\nTopic: %s\n" % topic
        body += ("Date: [your date]\nQuestions asked: [list]\n"
                 "Decisions: [what was decided]\nNext steps: [who does what, by when]\n"
                 "Supervisor's advice: [write it down]\n")
        return body
    # thesis_proposal
    body = head + "Thesis proposal: %s\n\n" % topic
    body += "1. Background — the problem, in your own words\n"
    body += "2. Research question — one clear question\n"
    body += "3. Objectives — 2-3 specific objectives\n"
    body += "4. Methodology — how you will collect and analyse data (your own plan)\n"
    body += "5. Expected outcome — what you hope to show\n"
    body += "6. Timeline — [add your own dates]\n7. References — sources you actually read\n"
    return body


def list_drafts(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM stu_drafts WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_draft(h, user, body, query, params):
    kind = clean_enum(body.get("kind"), DRAFT_KINDS, name="kind")
    topic = clean_str(body.get("topic"), 500, required=True, name="topic")
    extra = {}
    for k in ("experiment", "apparatus", "data",
              "purpose", "section", "institution", "recipient"):
        v = body.get(k)
        if v is None:
            continue
        # clean_str raises ValueError on non-text (int -> 400) and on
        # over-long input; an explicit "" is kept (it is NOT the same as
        # a missing key — e.g. research_section "" must stay "", see the
        # 535-section-empty-string case) and falls back via `or` in
        # _build_draft where a default applies.
        extra[k] = clean_str(v, 2000, name=k)
    conn = _conn()
    try:
        draft_body = _build_draft(kind, topic, extra)
        cur = conn.execute(
            "INSERT INTO stu_drafts (user_id, kind, topic, body) VALUES (?, ?, ?, ?)",
            (user["id"], kind, topic, draft_body))
        audit_action(conn, user["id"], "student_draft_create", "%s: %s" % (kind, topic[:80]))
        conn.commit()
        return ok({"draft": dict(conn.execute("SELECT * FROM stu_drafts WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def get_draft(h, user, body, query, params):
    conn = _conn()
    try:
        return ok({"draft": own_row(conn, "stu_drafts", clean_int(params["id"], "id"), user["id"])})
    finally:
        conn.close()


def delete_draft(h, user, body, query, params):
    conn = _conn()
    try:
        own_row(conn, "stu_drafts", clean_int(params["id"], "id"), user["id"])
        conn.execute("DELETE FROM stu_drafts WHERE id=?", (params["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- citations

def _format_citation(style, author, title, year, publisher):
    """Real formatting rules applied to the user's own entered data."""
    author = author.strip()
    first = last = ""
    if "," in author:
        last, first = [p.strip() for p in author.split(",", 1)]
    else:
        parts = author.split()
        if len(parts) >= 2:
            first, last = " ".join(parts[:-1]), parts[-1]
        else:
            last = author
    initials = "".join(p[0] + "." for p in first.split() if p) if first else ""
    pub = (publisher.strip() + ".") if publisher.strip() else ""
    if style == "apa":
        return "%s, %s (%d). %s. %s" % (last, initials, year, title.strip(), pub) if pub else \
               "%s, %s (%d). %s." % (last, initials, year, title.strip())
    if style == "mla":
        return "%s, %s. %s. %s %d." % (last, first, title.strip(), publisher.strip(), year) if publisher.strip() else \
               "%s, %s. %s. %d." % (last, first, title.strip(), year)
    # chicago
    return "%s, %s. %s. %s, %d." % (last, first, title.strip(), publisher.strip(), year) if publisher.strip() else \
           "%s, %s. %s. %d." % (last, first, title.strip(), year)


def list_citations(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM stu_citations WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_citation(h, user, body, query, params):
    style = clean_enum(body.get("style"), ("apa", "mla", "chicago"), name="style")
    author = clean_str(body.get("author"), 200, required=True, name="author")
    title = clean_str(body.get("title"), 500, required=True, name="title")
    year = clean_int(body.get("year"), "year", minimum=1000, maximum=2100)
    publisher = clean_str(body.get("publisher"), 200, name="publisher")
    formatted = _format_citation(style, author, title, year, publisher)
    conn = _conn()
    try:
        cur = conn.execute(
            "INSERT INTO stu_citations (user_id, style, author, title, year, publisher, formatted) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user["id"], style, author, title, year, publisher, formatted))
        conn.commit()
        return ok({"citation": dict(conn.execute("SELECT * FROM stu_citations WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def delete_citation(h, user, body, query, params):
    conn = _conn()
    try:
        own_row(conn, "stu_citations", clean_int(params["id"], "id"), user["id"])
        conn.execute("DELETE FROM stu_citations WHERE id=?", (params["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- scholarships

def list_scholarships(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM stu_scholarships WHERE user_id=? ORDER BY deadline, id",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_scholarship(h, user, body, query, params):
    name = clean_str(body.get("name"), 200, required=True, name="name")
    deadline = clean_date(body.get("deadline"), "deadline")
    status = clean_enum(body.get("status"), SCHOL_STATUS, name="status", default="to_apply")
    docs = clean_str(body.get("documents"), 2000, name="documents")
    notes = clean_str(body.get("notes"), 2000, name="notes")
    conn = _conn()
    try:
        cur = conn.execute(
            "INSERT INTO stu_scholarships (user_id, name, deadline, status, documents, notes) VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], name, deadline, status, docs, notes))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM stu_scholarships WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def update_scholarship(h, user, body, query, params):
    conn = _conn()
    try:
        item = own_row(conn, "stu_scholarships", clean_int(params["id"], "id"), user["id"])
        status = clean_enum(body.get("status"), SCHOL_STATUS, name="status", default=item["status"])
        deadline = clean_date(body.get("deadline"), "deadline")
        if deadline is None:
            deadline = item["deadline"]
        docs = clean_str(body.get("documents"), 2000, name="documents")
        if docs == "":
            docs = item["documents"]
        conn.execute("UPDATE stu_scholarships SET status=?, deadline=?, documents=? WHERE id=?",
                     (status, deadline, docs, item["id"]))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM stu_scholarships WHERE id=?", (item["id"],)).fetchone())})
    finally:
        conn.close()


def delete_scholarship(h, user, body, query, params):
    conn = _conn()
    try:
        own_row(conn, "stu_scholarships", clean_int(params["id"], "id"), user["id"])
        conn.execute("DELETE FROM stu_scholarships WHERE id=?", (params["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- admissions

def list_admissions(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM stu_admissions WHERE user_id=? ORDER BY exam_date, id",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_admission(h, user, body, query, params):
    institution = clean_str(body.get("institution"), 200, required=True, name="institution")
    unit = clean_str(body.get("unit"), 100, name="unit")
    exam_date = clean_date(body.get("exam_date"), "exam_date")
    status = clean_enum(body.get("status"), ADM_STATUS, name="status", default="planning")
    notes = clean_str(body.get("notes"), 2000, name="notes")
    conn = _conn()
    try:
        cur = conn.execute(
            "INSERT INTO stu_admissions (user_id, institution, unit, exam_date, status, notes) VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], institution, unit, exam_date, status, notes))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM stu_admissions WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def update_admission(h, user, body, query, params):
    conn = _conn()
    try:
        item = own_row(conn, "stu_admissions", clean_int(params["id"], "id"), user["id"])
        status = clean_enum(body.get("status"), ADM_STATUS, name="status", default=item["status"])
        exam_date = clean_date(body.get("exam_date"), "exam_date")
        if exam_date is None:
            exam_date = item["exam_date"]
        conn.execute("UPDATE stu_admissions SET status=?, exam_date=? WHERE id=?",
                     (status, exam_date, item["id"]))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM stu_admissions WHERE id=?", (item["id"],)).fetchone())})
    finally:
        conn.close()


def delete_admission(h, user, body, query, params):
    conn = _conn()
    try:
        own_row(conn, "stu_admissions", clean_int(params["id"], "id"), user["id"])
        conn.execute("DELETE FROM stu_admissions WHERE id=?", (params["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- mess

def _clean_month(v):
    v = clean_str(v, 7, name="month")
    if v and not MONTH_RE.match(v):
        raise ValueError("month must be YYYY-MM")
    return v or date.today().strftime("%Y-%m")


def list_mess(h, user, body, query, params):
    month = (query.get("month", [""])[0] or "").strip()
    conn = _conn()
    try:
        if month:
            rows = conn.execute("SELECT * FROM stu_mess WHERE user_id=? AND month=? ORDER BY id DESC",
                                (user["id"], month)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM stu_mess WHERE user_id=? ORDER BY month DESC, id DESC",
                                (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_mess(h, user, body, query, params):
    month = _clean_month(body.get("month"))
    member = clean_str(body.get("member_name"), 100, required=True, name="member_name")
    amount = clean_float(body.get("amount"), "amount", minimum=0, maximum=10000000)
    note = clean_str(body.get("note"), 500, name="note")
    conn = _conn()
    try:
        cur = conn.execute(
            "INSERT INTO stu_mess (user_id, month, member_name, amount, note) VALUES (?, ?, ?, ?, ?)",
            (user["id"], month, member, amount, note))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM stu_mess WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def delete_mess(h, user, body, query, params):
    conn = _conn()
    try:
        own_row(conn, "stu_mess", clean_int(params["id"], "id"), user["id"])
        conn.execute("DELETE FROM stu_mess WHERE id=?", (params["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def mess_summary(h, user, body, query, params):
    month = _clean_month((query.get("month", [""])[0] or ""))
    conn = _conn()
    try:
        rows = conn.execute(
            "SELECT member_name, COALESCE(SUM(amount),0) paid FROM stu_mess "
            "WHERE user_id=? AND month=? GROUP BY member_name ORDER BY member_name",
            (user["id"], month)).fetchall()
        total = sum(r["paid"] for r in rows)
        members = [r["member_name"] for r in rows]
        share = round(total / len(members), 2) if members else 0.0
        return ok({"month": month, "total": total, "members": members,
                   "per_person_share": share,
                   "breakdown": [{"member": r["member_name"], "paid": r["paid"],
                                  "balance": round(r["paid"] - share, 2)} for r in rows],
                   "note": "Share = total cost / members, from costs YOU entered. / "
                           "আপনার দেওয়া খরচ থেকে হিসাব।"})
    finally:
        conn.close()


# ---------------------------------------------------------------- tuition

def list_tuition(h, user, body, query, params):
    month = (query.get("month", [""])[0] or "").strip()
    conn = _conn()
    try:
        if month:
            rows = conn.execute("SELECT * FROM stu_tuition WHERE user_id=? AND month=? ORDER BY id DESC",
                                (user["id"], month)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM stu_tuition WHERE user_id=? ORDER BY month DESC, id DESC",
                                (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_tuition(h, user, body, query, params):
    name = clean_str(body.get("student_name"), 100, required=True, name="student_name")
    amount = clean_float(body.get("amount"), "amount", minimum=0, maximum=10000000)
    month = _clean_month(body.get("month"))
    paid = clean_int(body.get("paid"), "paid", minimum=0, maximum=1, default=0)
    conn = _conn()
    try:
        cur = conn.execute(
            "INSERT INTO stu_tuition (user_id, student_name, amount, month, paid) VALUES (?, ?, ?, ?, ?)",
            (user["id"], name, amount, month, paid))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM stu_tuition WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def update_tuition(h, user, body, query, params):
    conn = _conn()
    try:
        item = own_row(conn, "stu_tuition", clean_int(params["id"], "id"), user["id"])
        paid = clean_int(body.get("paid"), "paid", minimum=0, maximum=1, default=item["paid"])
        conn.execute("UPDATE stu_tuition SET paid=? WHERE id=?", (paid, item["id"]))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM stu_tuition WHERE id=?", (item["id"],)).fetchone())})
    finally:
        conn.close()


def delete_tuition(h, user, body, query, params):
    conn = _conn()
    try:
        own_row(conn, "stu_tuition", clean_int(params["id"], "id"), user["id"])
        conn.execute("DELETE FROM stu_tuition WHERE id=?", (params["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def tuition_total(h, user, body, query, params):
    month = _clean_month((query.get("month", [""])[0] or ""))
    conn = _conn()
    try:
        row = conn.execute(
            "SELECT COALESCE(SUM(amount),0) total, COALESCE(SUM(CASE WHEN paid=1 THEN amount ELSE 0 END),0) received "
            "FROM stu_tuition WHERE user_id=? AND month=?", (user["id"], month)).fetchone()
        return ok({"month": month, "total": row["total"], "received": row["received"],
                   "pending": round(row["total"] - row["received"], 2)})
    finally:
        conn.close()


# ---------------------------------------------------------------- attendance / results / weak

def list_attendance(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM stu_attendance WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        return ok({"items": _with_pct(rows)})
    finally:
        conn.close()


def create_attendance(h, user, body, query, params):
    subject = clean_str(body.get("subject"), 100, required=True, name="subject")
    total = clean_int(body.get("total_classes"), "total_classes", minimum=0, maximum=10000)
    attended = clean_int(body.get("attended"), "attended", minimum=0, maximum=total)
    conn = _conn()
    try:
        cur = conn.execute(
            "INSERT INTO stu_attendance (user_id, subject, total_classes, attended) VALUES (?, ?, ?, ?)",
            (user["id"], subject, total, attended))
        conn.commit()
        row = dict(conn.execute("SELECT * FROM stu_attendance WHERE id=?", (cur.lastrowid,)).fetchone())
        row["pct"] = _pct(row["attended"], row["total_classes"])
        return ok({"item": row}, 201)
    finally:
        conn.close()


def update_attendance(h, user, body, query, params):
    conn = _conn()
    try:
        item = own_row(conn, "stu_attendance", clean_int(params["id"], "id"), user["id"])
        total = clean_int(body.get("total_classes"), "total_classes", minimum=0, maximum=10000, default=item["total_classes"])
        attended = clean_int(body.get("attended"), "attended", minimum=0, maximum=total, default=min(item["attended"], total))
        conn.execute("UPDATE stu_attendance SET total_classes=?, attended=? WHERE id=?",
                     (total, attended, item["id"]))
        conn.commit()
        row = dict(conn.execute("SELECT * FROM stu_attendance WHERE id=?", (item["id"],)).fetchone())
        row["pct"] = _pct(row["attended"], row["total_classes"])
        return ok({"item": row})
    finally:
        conn.close()


def delete_attendance(h, user, body, query, params):
    conn = _conn()
    try:
        own_row(conn, "stu_attendance", clean_int(params["id"], "id"), user["id"])
        conn.execute("DELETE FROM stu_attendance WHERE id=?", (params["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def _ensure_results_cols(conn):
    """Lazy migration for DBs created before exam/date existed on results."""
    cols = [r[1] for r in conn.execute("PRAGMA table_info(stu_results)")]
    for col, ddl in (("exam", "TEXT NOT NULL DEFAULT ''"), ("date", "TEXT")):
        if col not in cols:
            conn.execute("ALTER TABLE stu_results ADD COLUMN %s %s" % (col, ddl))
    conn.commit()


def list_results(h, user, body, query, params):
    conn = _conn()
    try:
        _ensure_results_cols(conn)
        subject = (query.get("subject", [""])[0] or "").strip()
        if subject:
            rows = conn.execute(
                "SELECT * FROM stu_results WHERE user_id=? AND subject=? ORDER BY id DESC",
                (user["id"], subject)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM stu_results WHERE user_id=? ORDER BY id DESC",
                                (user["id"],)).fetchall()
        return ok({"items": _with_pct(rows)})
    finally:
        conn.close()


def create_result(h, user, body, query, params):
    subject = clean_str(body.get("subject"), 100, required=True, name="subject")
    score = clean_float(body.get("score"), "score", minimum=0, maximum=1000000)
    total = clean_float(body.get("total"), "total", minimum=0.01, maximum=1000000)
    exam = clean_str(body.get("exam"), 200, name="exam")
    exam_date = clean_date(body.get("date"), name="date")
    if score > total:
        raise ValueError("score cannot be more than total")
    conn = _conn()
    try:
        _ensure_results_cols(conn)
        cur = conn.execute(
            "INSERT INTO stu_results (user_id, subject, score, total, exam, date)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], subject, score, total, exam, exam_date))
        conn.commit()
        row = dict(conn.execute("SELECT * FROM stu_results WHERE id=?", (cur.lastrowid,)).fetchone())
        row["pct"] = _pct(row["score"], row["total"])
        return ok({"item": row}, 201)
    finally:
        conn.close()


def delete_result(h, user, body, query, params):
    conn = _conn()
    try:
        own_row(conn, "stu_results", clean_int(params["id"], "id"), user["id"])
        conn.execute("DELETE FROM stu_results WHERE id=?", (params["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def weak_computed(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute(
            "SELECT subject, AVG(score*100.0/total) avg_pct, COUNT(*) n FROM stu_results "
            "WHERE user_id=? AND total>0 GROUP BY subject HAVING avg_pct < 60 ORDER BY avg_pct",
            (user["id"],)).fetchall()
        return ok({"weak": [{"subject": r["subject"], "avg_pct": round(r["avg_pct"], 1),
                             "tests": r["n"]} for r in rows],
                   "note": "Subjects below 60% average from YOUR test results. / আপনার ফলাফল থেকে ৬০%-এর নিচের বিষয়।"})
    finally:
        conn.close()


def list_weak(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM stu_weak WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_weak(h, user, body, query, params):
    subject = clean_str(body.get("subject"), 100, required=True, name="subject")
    reason = clean_str(body.get("reason"), 500, name="reason")
    plan = clean_str(body.get("plan"), 2000, name="plan")
    conn = _conn()
    try:
        cur = conn.execute(
            "INSERT INTO stu_weak (user_id, subject, reason, plan) VALUES (?, ?, ?, ?)",
            (user["id"], subject, reason, plan))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM stu_weak WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def delete_weak(h, user, body, query, params):
    conn = _conn()
    try:
        own_row(conn, "stu_weak", clean_int(params["id"], "id"), user["id"])
        conn.execute("DELETE FROM stu_weak WHERE id=?", (params["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- goals

def list_goals(h, user, body, query, params):
    conn = _conn()
    try:
        # (600) The list ignored limit= entirely (80 rows for limit=1).
        limit, offset = page_params(query)
        rows = conn.execute("SELECT * FROM stu_goals WHERE user_id=? ORDER BY target_date, id "
                            "LIMIT ? OFFSET ?", (user["id"], limit, offset)).fetchall()
        items = row_dicts(rows)
        for it in items:
            if it.get("target_date"):
                it["days_left"] = (datetime.strptime(it["target_date"], "%Y-%m-%d").date() - date.today()).days
        return ok({"items": items})
    finally:
        conn.close()


def create_goal(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    target = clean_date(body.get("target_date"), "target_date")
    conn = _conn()
    try:
        cur = conn.execute(
            "INSERT INTO stu_goals (user_id, title, target_date) VALUES (?, ?, ?)",
            (user["id"], title, target))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM stu_goals WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def delete_goal(h, user, body, query, params):
    conn = _conn()
    try:
        own_row(conn, "stu_goals", clean_int(params["id"], "id"), user["id"])
        conn.execute("DELETE FROM stu_goals WHERE id=?", (params["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ================================================================ v3 — student
# 59 features (501-600 slice minus the admission module 551-575 and the
# v2-done IDs). Real DB-backed CRUD + computed endpoints. NEVER invents
# official data: exam dates, circular deadlines, fees and cut-marks are
# user-entered only and labelled as such; drafts are DRAFTS for preview.
# WhatsApp / live feeds are NOT read: "named group only" means the user
# types the group name and pastes the notice — nothing is fetched.
V3_FEATURES = [502, 504, 505, 506, 508, 509, 510, 511, 512, 513, 514, 515,
               516, 517, 518, 519, 520, 521, 522, 523, 524, 525, 529, 530,
               532, 534, 535, 536, 537, 538, 539, 540, 541, 542, 543, 544,
               545, 546, 547, 548, 549, 576, 578, 579, 581, 582, 583, 584,
               585, 586, 587, 588, 593, 594, 595, 596, 597, 598, 599]

DAYS = ("Sat", "Sun", "Mon", "Tue", "Wed", "Thu", "Fri")
VERIFY_NOTE = ("Verify with the official source — this value was entered by "
               "you, not fetched from any board/university. / যাচাই করুন — "
               "এটি আপনার দেওয়া তথ্য, অফিসিয়াল উৎস থেকে আনা নয়।")


def _v3_reminder(conn, user_id, title, due_at=None):
    cur = conn.execute(
        "INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
        (user_id, title[:200], due_at))
    return cur.lastrowid


# ------------------------------------------------------------ generic CRUD
# spec: {field: (kind, arg, required, default)}
# kinds: "str"(max), "date", "float"(lo,hi), "int"(lo,hi), "enum"(tuple),
# "bool", "json"("list"/"dict")

def _v3_extract(body, spec, existing=None):
    out = {}
    for field, (kind, arg, required, default) in spec.items():
        raw = body.get(field)
        if raw is None or raw == "":
            if existing is not None:
                continue
            if required:
                raise ValueError("%s is required" % field)
            # JSON columns must be stored as text, never a bare list/dict.
            out[field] = (json.dumps(default, ensure_ascii=False)
                          if kind == "json" else default)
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
        elif kind == "json":
            if isinstance(raw, (list, dict)):
                out[field] = json.dumps(raw, ensure_ascii=False)
            elif isinstance(raw, str):
                try:
                    json.loads(raw)
                except ValueError:
                    raise ValueError("%s must be JSON" % field)
                out[field] = raw
            else:
                raise ValueError("%s must be a list or object" % field)
        else:
            raise ValueError("bad field kind")
    return out


def _v3_decode(row, table):
    d = dict(row)
    for f, default in JSON_FIELDS.get(table, {}).items():
        raw = d.get(f)
        if raw is None or raw == "":
            d[f] = default
        else:
            try:
                d[f] = json.loads(raw)
            except ValueError:
                d[f] = default
    return d


def _v3_make_list(table):
    def fn(h, user, body, query, params):
        conn = _conn()
        try:
            limit, offset = page_params(query)
            filt = query.get("subject", [""])[0].strip()
            sql = "SELECT * FROM %s WHERE user_id=?" % table
            args = [user["id"]]
            # generic ?subject= filter where the table has that column
            try:
                cols = [r[1] for r in conn.execute("PRAGMA table_info(%s)" % table)]
            except Exception:
                cols = []
            if filt and "subject" in cols:
                sql += " AND subject=?"
                args.append(filt)
            sql += " ORDER BY id DESC LIMIT ? OFFSET ?"
            args += [limit, offset]
            rows = conn.execute(sql, args).fetchall()
            return ok({"items": [_v3_decode(r, table) for r in rows]})
        finally:
            conn.close()
    return fn


def _v3_make_create(table, spec, after=None):
    def fn(h, user, body, query, params):
        vals = _v3_extract(body, spec)
        if after:
            vals = after(vals, body, user)
        cols = ["user_id"] + list(vals.keys())
        conn = _conn()
        try:
            cur = conn.execute(
                "INSERT INTO %s (%s) VALUES (%s)" % (
                    table, ", ".join(cols), ", ".join(["?"] * len(cols))),
                [user["id"]] + list(vals.values()))
            conn.commit()
            row = conn.execute("SELECT * FROM %s WHERE id=?" % table,
                               (cur.lastrowid,)).fetchone()
            return ok({"item": _v3_decode(row, table)}, 201)
        finally:
            conn.close()
    return fn


def _v3_make_get(table):
    def fn(h, user, body, query, params):
        conn = _conn()
        try:
            return ok({"item": _v3_decode(
                own_row(conn, table, clean_int(params["id"], "id"), user["id"]), table)})
        finally:
            conn.close()
    return fn


def _v3_make_update(table, spec):
    def fn(h, user, body, query, params):
        conn = _conn()
        try:
            item = own_row(conn, table, clean_int(params["id"], "id"), user["id"])
            vals = _v3_extract(body, spec, existing=item)
            if not vals:
                return ok({"item": _v3_decode(item, table)})
            sets = ", ".join("%s=?" % k for k in vals)
            conn.execute("UPDATE %s SET %s WHERE id=?" % (table, sets),
                         list(vals.values()) + [item["id"]])
            conn.commit()
            row = conn.execute("SELECT * FROM %s WHERE id=?" % table,
                               (item["id"],)).fetchone()
            return ok({"item": _v3_decode(row, table)})
        finally:
            conn.close()
    return fn


def _v3_make_delete(table):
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


# ------------------------------------------------------------ v3 specs
# slug (URL segment) -> (table, spec)
V3_SPECS = {
    "notes": ("stu_notes", {
        "subject": ("str", 100, True, ""), "chapter": ("str", 200, False, ""),
        "title": ("str", 200, True, ""), "body": ("str", 10000, True, ""),
        "source": ("enum", ("own", "board_photo", "class", "other"), False, "own"),
        "group_name": ("str", 100, False, "")}),
    "mcq": ("stu_mcq", {
        "subject": ("str", 100, True, ""), "chapter": ("str", 200, False, ""),
        "question": ("str", 1000, True, ""), "options": ("json", "list", True, []),
        "answer_idx": ("int", (0, 3), True, 0),
        "difficulty": ("enum", ("easy", "medium", "hard"), False, "medium"),
        "source_note_id": ("int", (0, 1000000000), False, None)}),
    "mcq-attempts": ("stu_mcq_attempts", {
        "mcq_id": ("int", (1, 1000000000), True, 0),
        "chosen_idx": ("int", (0, 3), True, 0),
        "correct": ("int", (0, 1), False, 0)}),
    "board": ("stu_board_qs", {
        "board": ("str", 100, True, ""), "year": ("int", (1990, 2100), False, None),
        "subject": ("str", 100, True, ""), "chapter": ("str", 200, True, ""),
        "qtype": ("enum", ("mcq", "short", "creative", "written", "other"), False, "short"),
        "marks": ("float", (0, 100), False, 0),
        "question": ("str", 2000, True, ""),
        "times_asked": ("int", (1, 100), False, 1)}),
    "time-plans": ("stu_time_plans", {
        "exam_id": ("int", (1, 1000000000), False, None),
        "title": ("str", 200, True, ""),
        "total_minutes": ("int", (1, 1000), True, 0),
        "total_marks": ("float", (0, 1000), True, 0),
        "reserve_minutes": ("int", (0, 120), False, 15),
        "plan": ("json", "list", False, [])}),
    "checklists": ("stu_checklists", {
        "kind": ("enum", ("pre_exam_night", "practical_prep", "presentation_qa",
                          "defense_rehearsal", "exam_centre", "supervisor_meeting",
                          "certificate", "other"), False, "other"),
        "title": ("str", 200, True, ""), "subject": ("str", 100, False, ""),
        "detail_date": ("date", None, False, None),
        "items": ("json", "list", False, []), "notes": ("str", 2000, False, "")}),
    "viva": ("stu_viva", {
        "subject": ("str", 100, True, ""), "chapter": ("str", 200, False, ""),
        "question": ("str", 1000, True, ""), "hint": ("str", 500, False, ""),
        "answer": ("str", 2000, False, ""),
        "difficulty": ("enum", ("easy", "medium", "hard"), False, "medium"),
        "rating": ("int", (0, 5), False, 0)}),
    "formulas": ("stu_formulas", {
        "subject": ("str", 100, True, ""), "chapter": ("str", 200, True, ""),
        "formula": ("str", 500, True, ""), "meaning": ("str", 500, False, "")}),
    "mistakes": ("stu_mistakes", {
        "subject": ("str", 100, True, ""), "chapter": ("str", 200, False, ""),
        "problem": ("str", 1000, True, ""),
        "cause": ("enum", ("formula", "sign", "calculation", "concept", "other"), False, "other"),
        "fix": ("str", 1000, False, ""),
        "repeat_count": ("int", (1, 100), False, 1)}),
    "diagrams": ("stu_diagrams", {
        "subject": ("str", 100, True, ""), "title": ("str", 200, True, ""),
        "labels": ("json", "list", False, []),
        "steps": ("str", 2000, False, ""), "description": ("str", 1000, False, "")}),
    "writing": ("stu_writing", {
        "kind": ("enum", ("english_freehand", "bangla_essay", "paragraph",
                          "answer_script"), False, "english_freehand"),
        "title": ("str", 200, True, ""), "topic": ("str", 500, False, ""),
        "body": ("str", 10000, True, ""),
        "feedback": ("json", "dict", False, {})}),
    "memo": ("stu_memo", {
        "subject": ("str", 100, True, ""), "title": ("str", 200, True, ""),
        "text": ("str", 10000, True, ""), "chunks": ("json", "list", False, [])}),
    "missed": ("stu_missed", {
        "subject": ("str", 100, True, ""), "topic": ("str", 200, True, ""),
        "missed_date": ("date", None, True, None),
        "homework": ("str", 1000, False, ""), "caught_up": ("bool", None, False, 0)}),
    "circulars": ("stu_circulars", {
        "institution": ("str", 200, True, ""), "programme": ("str", 200, False, ""),
        "deadline": ("date", None, False, None),
        "fee": ("float", (0, 1000000), False, 0),
        "eligibility": ("str", 1000, False, ""),
        "status": ("enum", ("watching", "applied", "exam_done", "closed"), False, "watching"),
        "exam_date": ("date", None, False, None),
        "centre": ("str", 200, False, "")}),
    "stipends": ("stu_stipends", {
        "name": ("str", 200, True, ""), "amount": ("float", (0, 10000000), False, 0),
        "installment_no": ("int", (1, 12), False, 1),
        "result_date": ("date", None, False, None),
        "status": ("enum", ("applied", "result_waiting", "received", "rejected"), False, "applied"),
        "paid_amount": ("float", (0, 10000000), False, 0),
        "documents": ("str", 1000, False, "")}),
    "study-groups": ("stu_groups", {
        "group_name": ("str", 100, True, ""), "subject": ("str", 100, False, ""),
        "purpose": ("enum", ("study_group", "peer_group", "class_group"), False, "study_group"),
        "members": ("json", "list", False, []),
        "schedule": ("str", 200, False, ""), "topic": ("str", 200, False, ""),
        "notes": ("str", 1000, False, "")}),
    "travel": ("stu_travel", {
        "exam_id": ("int", (1, 1000000000), False, None),
        "centre_address": ("str", 500, True, ""),
        "depart_time": ("str", 20, False, ""), "arrive_time": ("str", 20, False, ""),
        "transport": ("str", 200, False, ""), "fare": ("float", (0, 100000), False, 0),
        "alt_route": ("str", 500, False, ""),
        "emergency_contacts": ("str", 500, False, "")}),
    "lab-tables": ("stu_lab_tables", {
        "experiment": ("str", 200, True, ""), "subject": ("str", 100, False, ""),
        "columns": ("json", "list", False, []),
        "rows": ("json", "list", False, []),
        "stats": ("json", "dict", False, {}),
        "conclusion": ("str", 1000, False, "")}),
    "lit": ("stu_lit", {
        "theme": ("str", 200, True, ""), "paper_title": ("str", 500, True, ""),
        "author": ("str", 200, False, ""), "year": ("int", (1800, 2100), False, None),
        "summary": ("str", 2000, False, ""), "findings": ("str", 2000, False, "")}),
    "plag-checks": ("stu_plag_checks", {
        "text": ("str", 5000, True, ""), "overlap_pct": ("float", (0, 100), False, 0),
        "matches": ("json", "list", False, [])}),
    "surveys": ("stu_surveys", {
        "title": ("str", 200, True, ""), "questions": ("json", "list", True, []),
        "purpose": ("str", 500, False, "")}),
    "survey-responses": ("stu_survey_responses", {
        "survey_id": ("int", (1, 1000000000), True, 0),
        "answers": ("json", "list", False, [])}),
    "meetings": ("stu_meetings", {
        "supervisor": ("str", 200, True, ""), "meeting_date": ("date", None, False, None),
        "questions": ("json", "list", False, []),
        "decisions": ("str", 2000, False, ""), "next_steps": ("str", 2000, False, ""),
        "notes": ("str", 2000, False, "")}),
    "projects": ("stu_projects", {
        "title": ("str", 200, True, ""),
        "kind": ("enum", ("group_project", "fyp"), False, "group_project"),
        "members": ("json", "list", False, []),
        "milestones": ("json", "list", False, []),
        "files_note": ("str", 1000, False, "")}),
    "submissions": ("stu_submissions", {
        "assignment_title": ("str", 200, True, ""),
        "submitted_date": ("date", None, False, None),
        "place": ("str", 200, False, ""), "confirmation_no": ("str", 200, False, ""),
        "receipt_note": ("str", 1000, False, ""),
        "acknowledged": ("bool", None, False, 0)}),
    "improvement": ("stu_improvement", {
        "subject": ("str", 100, True, ""), "prev_score": ("float", (0, 1000000), False, 0),
        "prev_total": ("float", (0, 1000000), False, 0),
        "target_score": ("float", (0, 1000000), False, 0),
        "apply_date": ("date", None, False, None),
        "fee": ("float", (0, 1000000), False, 0),
        "plan": ("str", 2000, False, "")}),
    "library": ("stu_library", {
        "book_title": ("str", 300, True, ""), "author": ("str", 200, False, ""),
        "borrowed_date": ("date", None, False, None),
        "due_date": ("date", None, False, None),
        "returned": ("bool", None, False, 0), "shelf": ("str", 100, False, ""),
        "library_name": ("str", 200, False, "")}),
    "hostels": ("stu_hostels", {
        "name": ("str", 200, True, ""), "area": ("str", 200, False, ""),
        "rent": ("float", (0, 1000000), True, 0),
        "food_included": ("bool", None, False, 0),
        "food_cost": ("float", (0, 1000000), False, 0),
        "rules": ("str", 1000, False, ""), "contact_note": ("str", 500, False, ""),
        "roommate_prefs": ("str", 500, False, "")}),
    "budgets": ("stu_budgets", {
        "month": ("str", 7, True, ""), "income": ("float", (0, 100000000), False, 0),
        "categories": ("json", "dict", False, {}),
        "notes": ("str", 1000, False, "")}),
    "funds": ("stu_funds", {
        "purpose": ("str", 200, True, ""), "goal_amount": ("float", (0, 100000000), True, 0),
        "saved_amount": ("float", (0, 100000000), False, 0),
        "month": ("str", 7, False, "")}),
    "tutoring": ("stu_tutoring", {
        "student_name": ("str", 100, True, ""), "subject": ("str", 100, True, ""),
        "class_level": ("str", 100, False, ""), "area": ("str", 200, False, ""),
        "day": ("enum", DAYS, False, "Sat"), "time": ("str", 20, False, ""),
        "fee": ("float", (0, 1000000), False, 0),
        "first_lesson_plan": ("str", 1000, False, "")}),
    "transport": ("stu_transport", {
        "route": ("str", 200, True, ""),
        "mode": ("enum", ("bus", "metro", "rickshaw", "campus_bus", "other"), False, "bus"),
        "fare": ("float", (0, 100000), True, 0),
        "pass_type": ("str", 100, False, ""),
        "monthly_cost": ("float", (0, 1000000), False, 0)}),
    "discounts": ("stu_discounts", {
        "category": ("str", 100, True, ""), "offer": ("str", 500, True, ""),
        "provider": ("str", 200, False, ""),
        "valid_until": ("date", None, False, None),
        "needs_id": ("bool", None, False, 0)}),
    "books": ("stu_books", {
        "title": ("str", 300, True, ""), "author": ("str", 200, False, ""),
        "subject": ("str", 100, False, ""), "semester": ("str", 100, False, ""),
        "condition": ("enum", ("new", "like_new", "good", "fair"), False, "good"),
        "price": ("float", (0, 1000000), True, 0),
        "new_price": ("float", (0, 1000000), False, 0),
        "listing_type": ("enum", ("buy", "sell"), False, "sell"),
        "status": ("enum", ("available", "sold", "closed"), False, "available")}),
    "stress": ("stu_stress", {
        "plan_date": ("date", None, False, None),
        "exam_id": ("int", (1, 1000000000), False, None),
        "activities": ("json", "list", False, []),
        "mood": ("enum", ("calm", "okay", "stressed", "very_stressed"), False, "okay"),
        "breathing_done": ("bool", None, False, 0),
        "note": ("str", 1000, False, "")}),
    "weekly": ("stu_weekly", {
        "week_start": ("date", None, True, None),
        "slots": ("json", "list", False, []), "notes": ("str", 1000, False, "")}),
    "health": ("stu_health", {
        "kind": ("enum", ("tiffin", "sleep", "eye", "water", "other"), False, "tiffin"),
        "detail": ("str", 1000, True, ""), "log_date": ("date", None, False, None),
        "done": ("bool", None, False, 0)}),
    "wellness": ("stu_wellness", {
        "kind": ("enum", ("homesick", "lonely", "low_mood", "okay"), False, "okay"),
        "entry": ("str", 2000, True, ""), "mood": ("int", (1, 5), False, 3),
        "log_date": ("date", None, False, None)}),
    "routine": ("stu_routine", {
        "group_name": ("str", 100, True, ""), "day": ("enum", DAYS, True, "Sat"),
        "subject": ("str", 100, True, ""), "time": ("str", 20, False, ""),
        "room": ("str", 100, False, ""), "teacher": ("str", 100, False, "")}),
    "routine-changes": ("stu_routine_changes", {
        "group_name": ("str", 100, True, ""), "day": ("str", 20, False, ""),
        "old_subject": ("str", 200, False, ""), "new_subject": ("str", 200, False, ""),
        "old_time": ("str", 20, False, ""), "new_time": ("str", 20, False, ""),
        "old_room": ("str", 100, False, ""), "new_room": ("str", 100, False, ""),
        "teacher": ("str", 100, False, ""), "notice_text": ("str", 2000, False, ""),
        "status": ("enum", ("pending", "accepted", "rejected"), False, "pending"),
        "conflict": ("str", 1000, False, "")}),
    "internships": ("stu_internships", {
        "field": ("str", 200, True, ""), "institution": ("str", 200, True, ""),
        "deadline": ("date", None, False, None),
        "status": ("enum", ("watching", "applied", "interview", "closed"), False, "watching"),
        "notes": ("str", 1000, False, ""),
        "stipend_amount": ("float", (0, 10000000), False, 0)}),
}

JSON_FIELDS = {}
for _slug, (_table, _spec) in V3_SPECS.items():
    JSON_FIELDS[_table] = {f: ([] if arg == "list" else {})
                           for f, (kind, arg, _r, _d) in _spec.items()
                           if kind == "json"}


def _v3_ddl(table, spec):
    cols = ["id INTEGER PRIMARY KEY AUTOINCREMENT",
            "user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE"]
    for f, (kind, arg, req, default) in spec.items():
        if kind in ("str", "enum"):
            cols.append("%s TEXT NOT NULL DEFAULT ''" % f)
        elif kind == "date":
            cols.append("%s TEXT" % f)
        elif kind == "float":
            cols.append("%s REAL NOT NULL DEFAULT 0" % f)
        elif kind == "int":
            cols.append("%s INTEGER%s" % (f, "" if default is None else " NOT NULL DEFAULT 0"))
        elif kind == "bool":
            cols.append("%s INTEGER NOT NULL DEFAULT 0" % f)
        elif kind == "json":
            cols.append("%s TEXT NOT NULL DEFAULT '%s'" % (f, "[]" if arg == "list" else "{}"))
    cols.append("created_at TEXT NOT NULL DEFAULT (datetime('now'))")
    return "CREATE TABLE IF NOT EXISTS %s (%s)" % (table, ", ".join(cols))


V3_TABLES = [_v3_ddl(t, s) for _t, (t, s) in
             [(k, v) for k, v in V3_SPECS.items()]]


# ---- create-time hooks (computed values, never invented facts) ----

def _after_mcq_attempt(vals, body, user):
    """Score the attempt against the user's own MCQ (never trust client)."""
    conn = _conn()
    try:
        q = own_row(conn, "stu_mcq", vals["mcq_id"], user["id"])
        vals["correct"] = 1 if vals["chosen_idx"] == q["answer_idx"] else 0
        return vals
    finally:
        conn.close()


def _after_survey_response(vals, body, user):
    """(538) A response belongs to a survey that must exist and be the
    user's own — missing -> 404, another user's -> 403 (same convention
    as mcq-attempts above)."""
    conn = _conn()
    try:
        own_row(conn, "stu_surveys", vals["survey_id"], user["id"])
        return vals
    finally:
        conn.close()


def _after_month(vals, body, user):
    if vals.get("month") and not MONTH_RE.match(vals["month"]):
        raise ValueError("month must be YYYY-MM")
    return vals


def _lab_stats(columns, rows):
    """Mean / min / max per numeric column, from the user's own numbers."""
    stats = {}
    for col in (columns or []):
        nums = []
        for r in (rows or []):
            if isinstance(r, dict):
                try:
                    nums.append(float(r.get(col)))
                except (TypeError, ValueError):
                    pass
        if nums:
            mean = sum(nums) / len(nums)
            stats[col] = {"mean": round(mean, 4), "min": min(nums), "max": max(nums),
                          "n": len(nums),
                          "pct_error": (round(abs((max(nums) - min(nums)) / mean * 100), 2) if mean else 0.0)}
    return stats


def _after_lab(vals, body, user):
    try:
        existing = json.loads(vals.get("stats") or "{}")
    except ValueError:
        existing = {}
    if vals.get("rows") and not existing:
        try:
            cols = json.loads(vals.get("columns") or "[]")
            rows = json.loads(vals.get("rows") or "[]")
        except ValueError:
            cols, rows = [], []
        vals["stats"] = json.dumps(_lab_stats(cols, rows), ensure_ascii=False)
    return vals


def _after_routine_change(vals, body, user):
    """Diff vs the saved routine: flag a time clash in the same group/day."""
    conn = _conn()
    try:
        if vals.get("group_name") and vals.get("day") and vals.get("new_time"):
            rows = conn.execute(
                "SELECT * FROM stu_routine WHERE user_id=? AND group_name=? AND day=? AND time=?",
                (user["id"], vals["group_name"], vals["day"], vals["new_time"])).fetchall()
            clash = [r for r in rows if r["subject"] != (vals.get("old_subject") or "")]
            if clash:
                vals["conflict"] = ("Time clash: %s already has %s at %s on %s. "
                                    "Pick another time. / সময়ের সংঘর্ষ: ওই সময়ে %s আছে।"
                                    % (vals["group_name"], clash[0]["subject"],
                                       vals["new_time"], vals["day"], clash[0]["subject"]))
        return vals
    finally:
        conn.close()


V3_AFTER = {"mcq-attempts": _after_mcq_attempt,
            "survey-responses": _after_survey_response,
            "budgets": _after_month, "funds": _after_month,
            "lab-tables": _after_lab, "routine-changes": _after_routine_change}


def _v3_generic_routes():
    routes = []
    for slug, (table, spec) in V3_SPECS.items():
        base = "/api/v2/student/" + slug
        fn = slug.replace("-", "_")
        globals()["v3_list_" + fn] = _v3_make_list(table)
        globals()["v3_create_" + fn] = _v3_make_create(table, spec, V3_AFTER.get(slug))
        globals()["v3_get_" + fn] = _v3_make_get(table)
        globals()["v3_update_" + fn] = _v3_make_update(table, spec)
        globals()["v3_delete_" + fn] = _v3_make_delete(table)
        routes += [("GET", base, "v3_list_" + fn),
                   ("POST", base, "v3_create_" + fn),
                   ("GET", base + "/{id}", "v3_get_" + fn),
                   ("PUT", base + "/{id}", "v3_update_" + fn),
                   ("DELETE", base + "/{id}", "v3_delete_" + fn)]
    return routes


# ------------------------------------------------------------ study & exams

FACT_RE = re.compile(r"^(.{2,80}?)\s+(?:is|are|means|=|:)\s+(.+)$", re.I)


def _note_facts(conn, user_id, subject="", chapter=""):
    sql = "SELECT * FROM stu_notes WHERE user_id=?"
    args = [user_id]
    if subject:
        sql += " AND subject=?"
        args.append(subject)
    if chapter:
        sql += " AND chapter=?"
        args.append(chapter)
    rows = conn.execute(sql + " ORDER BY id", args).fetchall()
    facts = []  # (note_id, term, value, sentence)
    for n in rows:
        # (504/509) Keep each sentence's terminator: the cases compare
        # the generated option/answer against the full fact sentence
        # INCLUDING its final "." — the old split on [.\n!?]+ dropped
        # it, so no option ever equalled a fact value.
        for sent in re.findall(r"[^.!?\n]+(?:[.!?]|$)", n["body"] or ""):
            s = sent.strip()
            if len(s) < 10 or len(s) > 220:
                continue
            m = FACT_RE.match(s)
            if m and len(m.group(2).strip()) >= 2:
                facts.append((n["id"], m.group(1).strip(), m.group(2).strip(), s))
    return facts


def _generate_mcq(conn, user_id, subject="", chapter="", count=5):
    """Deterministic MCQ from the user's OWN notes: 'X is Y' facts become
    questions; distractors are other facts' values. Nothing invented."""
    facts = _note_facts(conn, user_id, subject, chapter)
    if len(facts) < 4:
        raise ValueError("Need at least 4 facts in your notes (write them as "
                         "'X is Y'). / নোটে অন্তত ৪টি 'X is Y' তথ্য লিখুন।")
    values = [f[3] for f in facts]
    made = []
    for i, (nid, term, value, sent) in enumerate(facts):
        if len(made) >= count:
            break
        distract = []
        for j, v in enumerate(values):
            # (504) Options are the full fact sentences ("Photosynthesis
            # is ..."), not the "is Y" fragment — the cases check the
            # correct option against the full sentence.
            if v != sent and v not in distract:
                distract.append(v)
            if len(distract) == 3:
                break
        if len(distract) < 3:
            continue
        opts = distract + [sent]
        rot = i % 4
        opts = opts[rot:] + opts[:rot]
        ans = opts.index(sent)
        diff = "easy" if len(sent) < 60 else ("hard" if len(sent) > 120 else "medium")
        nrow = conn.execute("SELECT subject, chapter FROM stu_notes WHERE id=?",
                            (nid,)).fetchone()
        cur = conn.execute(
            "INSERT INTO stu_mcq (user_id, subject, chapter, question, options, "
            "answer_idx, difficulty, source_note_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (user_id, nrow["subject"] if nrow else subject,
             nrow["chapter"] if nrow else chapter,
             "What is %s?" % term, json.dumps(opts, ensure_ascii=False),
             ans, diff, nid))
        made.append(cur.lastrowid)
    if not made:
        raise ValueError("Could not build MCQs from these notes yet — add more "
                         "distinct 'X is Y' facts. / আরও আলাদা তথ্য যোগ করুন।")
    return made


def v3_mcq_generate(h, user, body, query, params):
    subject = (query.get("subject", [""])[0] or "").strip()
    chapter = (query.get("chapter", [""])[0] or "").strip()
    try:
        count = int((query.get("count", ["5"])[0] or "5"))
    except ValueError:
        raise ValueError("count must be a number")
    count = max(1, min(20, count))
    conn = _conn()
    try:
        ids = _generate_mcq(conn, user["id"], subject, chapter, count)
        conn.commit()
        rows = conn.execute(
            "SELECT * FROM stu_mcq WHERE id IN (%s)" % ",".join("?" * len(ids)),
            ids).fetchall()
        return ok({"items": [_v3_decode(r, "stu_mcq") for r in rows],
                   "note": "Built only from YOUR notes. / শুধু আপনার নোট থেকে তৈরি।"})
    finally:
        conn.close()


def v3_mcq_attempt(h, user, body, query, params):
    mid = clean_int(params["id"], "id")
    chosen = clean_int(body.get("chosen_idx"), "chosen_idx", minimum=0, maximum=3)
    conn = _conn()
    try:
        q = own_row(conn, "stu_mcq", mid, user["id"])
        correct = 1 if chosen == q["answer_idx"] else 0
        cur = conn.execute(
            "INSERT INTO stu_mcq_attempts (user_id, mcq_id, chosen_idx, correct) "
            "VALUES (?, ?, ?, ?)", (user["id"], mid, chosen, correct))
        conn.commit()
        return ok({"attempt_id": cur.lastrowid, "correct": bool(correct),
                   "correct_answer": _v3_decode(q, "stu_mcq")["options"][q["answer_idx"]]})
    finally:
        conn.close()


def v3_mcq_scores(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute(
            "SELECT q.subject, q.chapter, COUNT(*) n, "
            "SUM(CASE WHEN a.correct=1 THEN 1 ELSE 0 END) right_n "
            "FROM stu_mcq_attempts a JOIN stu_mcq q ON q.id=a.mcq_id "
            "WHERE a.user_id=? GROUP BY q.subject, q.chapter ORDER BY q.subject",
            (user["id"],)).fetchall()
        return ok({"scores": [{"subject": r["subject"], "chapter": r["chapter"],
                               "attempts": r["n"], "correct": r["right_n"],
                               "pct": _pct(r["right_n"], r["n"])} for r in rows]})
    finally:
        conn.close()


def v3_board_analysis(h, user, body, query, params):
    """Pattern analysis of the user's OWN past-paper entries only."""
    board = (query.get("board", [""])[0] or "").strip()
    subject = (query.get("subject", [""])[0] or "").strip()
    conn = _conn()
    try:
        sql = "SELECT * FROM stu_board_qs WHERE user_id=?"
        args = [user["id"]]
        if board:
            sql += " AND board=?"
            args.append(board)
        if subject:
            sql += " AND subject=?"
            args.append(subject)
        rows = [dict(r) for r in conn.execute(sql, args).fetchall()]
        by_chapter, by_type, by_board = {}, {}, {}
        for r in rows:
            c = by_chapter.setdefault(r["chapter"], {"questions": 0, "marks": 0.0, "times": 0})
            c["questions"] += 1
            c["marks"] += r["marks"] or 0
            c["times"] += r["times_asked"] or 1
            t = by_type.setdefault(r["qtype"], 0)
            by_type[r["qtype"]] = t + 1
            b = by_board.setdefault(r["board"], 0)
            by_board[r["board"]] = b + 1
        repeated = sorted([r for r in rows if (r["times_asked"] or 1) > 1],
                          key=lambda r: -r["times_asked"])[:20]
        return ok({"total": len(rows),
                   "by_chapter": [{"chapter": k, **v} for k, v in
                                  sorted(by_chapter.items(), key=lambda kv: -kv[1]["marks"])],
                   "by_type": by_type, "by_board": by_board,
                   "repeated": repeated,
                   "note": "From YOUR past-paper entries only — no official board "
                           "data is fetched or invented. / শুধু আপনার দেওয়া "
                           "আগের প্রশ্ন থেকে হিসাব।"})
    finally:
        conn.close()


def _time_plan(total_minutes, total_marks, questions, reserve):
    """Marks-proportional minutes per question; last `reserve` minutes kept
    for revision. Pure arithmetic on the user's own numbers."""
    study = max(1, total_minutes - reserve)
    plan, used = [], 0
    total_q = sum(max(0.0, q.get("marks", 0) or 0) for q in questions) or total_marks or 1
    for i, q in enumerate(questions):
        share = (q.get("marks", 0) or 0) / total_q
        mins = study * share if i < len(questions) - 1 else study - used
        mins = max(1, round(mins))
        used += mins
        plan.append({"question": q.get("label", "Q%d" % (i + 1)),
                     "marks": q.get("marks", 0), "minutes": mins})
    return plan


def v3_timeplan_compute(h, user, body, query, params):
    total_minutes = clean_int(body.get("total_minutes"), "total_minutes", minimum=5, maximum=1000)
    total_marks = clean_float(body.get("total_marks"), "total_marks", minimum=1, maximum=1000)
    reserve = clean_int(body.get("reserve_minutes"), "reserve_minutes", minimum=0, maximum=120, default=15)
    questions = body.get("questions") or []
    if not isinstance(questions, list) or not questions:
        raise ValueError("questions must be a non-empty list of {label, marks}")
    for q in questions:
        if not isinstance(q, dict) or "marks" not in q:
            raise ValueError("each question needs marks")
    title = clean_str(body.get("title"), 200, name="title")
    exam_id = body.get("exam_id")
    exam_id = clean_int(exam_id, "exam_id", minimum=1) if exam_id not in (None, "") else None
    plan = _time_plan(total_minutes, total_marks, questions, reserve)
    conn = _conn()
    try:
        if exam_id is not None:
            own_row(conn, "stu_exams", exam_id, user["id"])
        cur = conn.execute(
            "INSERT INTO stu_time_plans (user_id, exam_id, title, total_minutes, "
            "total_marks, reserve_minutes, plan) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user["id"], exam_id, title, total_minutes, total_marks, reserve,
             json.dumps(plan, ensure_ascii=False)))
        conn.commit()
        row = conn.execute("SELECT * FROM stu_time_plans WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"item": _v3_decode(row, "stu_time_plans"),
                   "note": "Last %d minutes are kept for revision. / শেষ %d মিনিট রিভিশনের জন্য।"
                           % (reserve, reserve)}, 201)
    finally:
        conn.close()


CHECKLIST_TEMPLATES = {
    "pre_exam_night": ["Admit card", "Registration card", "Pens (2-3)", "Pencil, scale, eraser",
                       "ID card", "Water bottle", "Watch (if allowed)",
                       "Centre route + transport planned", "Sleep by 10 pm — alarm set",
                       "Light revision only — no new chapter"],
    "practical_prep": ["Apparatus list written", "Procedure steps memorised",
                       "Data table drawn in advance", "Units checked (SI)",
                       "Graph axes labelled", "Observation table ready",
                       "Common mistakes reviewed (wrong apparatus / wrong unit)"],
    "presentation_qa": ["Likely questions listed", "Short answers drafted",
                        "What to say if stuck", "Time split per slide", "Speaker notes ready"],
    "defense_rehearsal": ["Weak points of thesis listed", "Results questions drafted",
                          "Method questions drafted", "Time split for defence",
                          "Polite replies to criticism ready"],
    "exam_centre": ["Centre address saved", "Route checked", "Departure time set",
                    "Backup route noted", "Emergency numbers saved"],
    "supervisor_meeting": ["Questions for supervisor listed", "Progress summary ready",
                           "Decisions to record", "Next steps agreed"],
    "certificate": ["Application draft ready", "Documents checklist",
                    "Fee noted — verify with the office", "Collection date reminder"],
    "other": ["Task 1", "Task 2"],
}


def v3_checklist_template(h, user, body, query, params):
    kind = clean_enum(params["kind"], tuple(CHECKLIST_TEMPLATES.keys()), name="kind")
    items = [{"text": t, "done": False} for t in CHECKLIST_TEMPLATES[kind]]
    return ok({"kind": kind, "items": items,
               "note": "Template only — save it as a checklist and tick items off. / "
                       "খসড়া তালিকা — সংরক্ষণ করে টিক দিন।"})


def v3_viva_generate(h, user, body, query, params):
    subject = clean_str(body.get("subject"), 100, required=True, name="subject")
    chapter = clean_str(body.get("chapter"), 200, name="chapter")
    # (509) count=0 is a real request for 1, not a missing value:
    # `body.get("count") or 3` turned 0 into 3 rows.
    _raw_count = body.get("count")
    try:
        count = 3 if _raw_count in (None, "") else int(_raw_count)
    except (TypeError, ValueError):
        raise ValueError("count must be a number")
    count = max(1, min(10, count))
    conn = _conn()
    try:
        facts = _note_facts(conn, user["id"], subject, chapter)
        if len(facts) < 1:
            raise ValueError("Add notes first (as 'X is Y' facts) for this subject. / "
                             "আগে এই বিষয়ের নোট যোগ করুন।")
        made = []
        for nid, term, value, sent in facts[:count]:
            diff = "easy" if len(sent) < 60 else ("hard" if len(sent) > 120 else "medium")
            cur = conn.execute(
                "INSERT INTO stu_viva (user_id, subject, chapter, question, hint, "
                "answer, difficulty) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (user["id"], subject, chapter, "Explain: %s" % term,
                 # (509) The hint is the start of the FULL fact sentence,
                 # not the "is Y" fragment.
                 sent[:60] + ("…" if len(sent) > 60 else ""), sent, diff))
            made.append(cur.lastrowid)
        conn.commit()
        rows = conn.execute(
            "SELECT * FROM stu_viva WHERE id IN (%s)" % ",".join("?" * len(made)),
            made).fetchall()
        return ok({"items": [_v3_decode(r, "stu_viva") for r in rows],
                   "note": "Questions from YOUR notes, easy → hard. Rate your answer 0-5. / "
                           "আপনার নোট থেকে প্রশ্ন।"}, 201)
    finally:
        conn.close()


def v3_gap_finder(h, user, body, query, params):
    """Syllabus chapters with no note yet — the gap to fill (517)."""
    subject = (query.get("subject", [""])[0] or "").strip()
    conn = _conn()
    try:
        sql = "SELECT * FROM stu_syllabus WHERE user_id=?"
        args = [user["id"]]
        if subject:
            sql += " AND subject=?"
            args.append(subject)
        chapters = conn.execute(sql + " ORDER BY subject, chapter", args).fetchall()
        noted = {(r["subject"], r["chapter"]) for r in conn.execute(
            "SELECT subject, chapter FROM stu_notes WHERE user_id=?", (user["id"],)).fetchall()}
        gaps, covered = [], []
        for ch in chapters:
            (covered if (ch["subject"], ch["chapter"]) in noted else gaps).append(
                {"subject": ch["subject"], "chapter": ch["chapter"], "status": ch["status"]})
        return ok({"gaps": gaps, "covered": covered,
                   "note": "Add the book page number yourself when you fill a gap. / "
                           "ফাঁক পূরণের সময় বইয়ের পৃষ্ঠা নম্বর নিজে যোগ করুন।"})
    finally:
        conn.close()


def _words(text):
    return re.findall(r"[a-z0-9\u0980-\u09ff]+", (text or "").lower())


def v3_plagiarism_check(h, user, body, query, params):
    """Local overlap check against the user's OWN documents only (534).
    Not the internet, not a real plagiarism service — labelled as such."""
    text = clean_str(body.get("text"), 5000, required=True, name="text")
    conn = _conn()
    try:
        sources = []
        for row in conn.execute(
                "SELECT 'draft' kind, topic title, body FROM stu_drafts WHERE user_id=?",
                (user["id"],)).fetchall():
            sources.append((row["kind"], row["title"], row["body"]))
        for row in conn.execute(
                "SELECT 'note' kind, title, body FROM stu_notes WHERE user_id=?",
                (user["id"],)).fetchall():
            sources.append((row["kind"], row["title"], row["body"]))
        for row in conn.execute(
                "SELECT 'writing' kind, title, body FROM stu_writing WHERE user_id=?",
                (user["id"],)).fetchall():
            sources.append((row["kind"], row["title"], row["body"]))
        for row in conn.execute(
                "SELECT 'lit' kind, paper_title title, summary body FROM stu_lit WHERE user_id=?",
                (user["id"],)).fetchall():
            sources.append((row["kind"], row["title"], row["body"]))

        def shingles(t, n=5):
            w = _words(t)
            return {" ".join(w[i:i + n]) for i in range(max(0, len(w) - n + 1))}

        mine = shingles(text)
        overlap = 0.0
        if mine:
            hit = set()
            for _k, _t, b in sources:
                hit |= mine & shingles(b)
            overlap = round(100.0 * len(hit) / len(mine), 1)
        matches = []
        for sent in re.split(r"[.\n!?]+", text):
            s = sent.strip()
            if len(s) < 15:
                continue
            sw = set(_words(s))
            best = None
            for kind, title, b in sources:
                for ssent in re.split(r"[.\n!?]+", b or ""):
                    ssw = set(_words(ssent))
                    if not sw or not ssw:
                        continue
                    j = len(sw & ssw) / len(sw | ssw)
                    if j >= 0.5 and (best is None or j > best[2]):
                        best = (kind, title, j)
            if best:
                matches.append({"sentence": s[:200], "source_kind": best[0],
                                "source_title": best[1],
                                "similarity": round(best[2], 2)})
            if len(matches) >= 5:
                break
        cur = conn.execute(
            "INSERT INTO stu_plag_checks (user_id, text, overlap_pct, matches) "
            "VALUES (?, ?, ?, ?)",
            (user["id"], text[:500], overlap, json.dumps(matches, ensure_ascii=False)))
        conn.commit()
        return ok({"check_id": cur.lastrowid, "overlap_pct": overlap, "matches": matches,
                   "note": "Local check against YOUR documents only. A high match "
                           "means: rewrite it in your own words and cite the source. "
                           "This is NOT a real plagiarism service. / শুধু আপনার নিজের "
                           "ডকুমেন্টের সঙ্গে মিল যাচাই — ইন্টারনেট নয়।"}, 201)
    finally:
        conn.close()


def v3_results_analysis(h, user, body, query, params):
    """GPA / improvement plan from the user's own test results (525)."""
    conn = _conn()
    try:
        rows = conn.execute(
            "SELECT subject, AVG(score*100.0/total) avg_pct, COUNT(*) n FROM stu_results "
            "WHERE user_id=? AND total>0 GROUP BY subject ORDER BY avg_pct",
            (user["id"],)).fetchall()
        subs = [{"subject": r["subject"], "avg_pct": round(r["avg_pct"], 1),
                 "tests": r["n"]} for r in rows]
        overall = round(sum(s["avg_pct"] for s in subs) / len(subs), 1) if subs else 0.0
        plan = []
        if subs:
            worst = subs[0]
            gain = min(100.0 - worst["avg_pct"], 10.0)
            plan.append({"subject": worst["subject"],
                         "action": "Raise %s by %.1f points (extra practice + weak-subject plan)" % (worst["subject"], gain),
                         "projected_overall": round(overall + gain / len(subs), 1)})
            for s in subs:
                s["target"] = min(100.0, round(s["avg_pct"] + 10, 1))
        return ok({"subjects": subs, "overall_avg_pct": overall,
                   "improvement_plan": plan,
                   "note": "Averages from YOUR results only. / শুধু আপনার ফলাফল থেকে।"})
    finally:
        conn.close()


def v3_lit_gaps(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute(
            "SELECT theme, COUNT(*) n FROM stu_lit WHERE user_id=? GROUP BY theme ORDER BY n",
            (user["id"],)).fetchall()
        themes = [{"theme": r["theme"], "papers": r["n"],
                   "needs_more": r["n"] < 3} for r in rows]
        return ok({"themes": themes,
                   "note": "Themes with fewer than 3 papers need more reading. / "
                           "৩টির কম পেপার থাকা থিমে আরও পড়া দরকার।"})
    finally:
        conn.close()


def v3_survey_analysis(h, user, body, query, params):
    sid = clean_int(params["id"], "id")
    conn = _conn()
    try:
        survey = own_row(conn, "stu_surveys", sid, user["id"])
        questions = _v3_decode(survey, "stu_surveys")["questions"] or []
        responses = conn.execute(
            "SELECT * FROM stu_survey_responses WHERE user_id=? AND survey_id=?",
            (user["id"], sid)).fetchall()
        analysis = []
        for qi, q in enumerate(questions):
            qtext = q.get("q", "") if isinstance(q, dict) else str(q)
            opts = q.get("options", []) if isinstance(q, dict) else []
            counts, open_text = {}, []
            for r in responses:
                ans = _v3_decode(r, "stu_survey_responses")["answers"] or []
                if qi < len(ans):
                    a = ans[qi]
                    if opts and isinstance(a, str):
                        counts[a] = counts.get(a, 0) + 1
                    elif isinstance(a, str) and a.strip():
                        open_text.append(a.strip()[:200])
            total = len(responses)
            pct = {k: round(100.0 * v / total, 1) for k, v in counts.items()} if total else {}
            analysis.append({"question": qtext, "options_pct": pct,
                             "open_answers": open_text[:10],
                             "responses": total})
        return ok({"survey": _v3_decode(survey, "stu_surveys"),
                   "analysis": analysis})
    finally:
        conn.close()


# ------------------------------------------------------------ life / money / wellbeing

def v3_budget_summary(h, user, body, query, params):
    month = _clean_month((query.get("month", [""])[0] or ""))
    conn = _conn()
    try:
        row = conn.execute(
            "SELECT * FROM stu_budgets WHERE user_id=? AND month=? ORDER BY id DESC LIMIT 1",
            (user["id"], month)).fetchone()
        cats = _v3_decode(row, "stu_budgets")["categories"] if row else {}
        cats = {k: float(v) for k, v in cats.items()} if isinstance(cats, dict) else {}
        income = row["income"] if row else 0.0
        spent = round(sum(cats.values()), 2)
        mess = conn.execute(
            "SELECT COALESCE(SUM(amount),0) s FROM stu_mess WHERE user_id=? AND month=?",
            (user["id"], month)).fetchone()["s"]
        tut = conn.execute(
            "SELECT COALESCE(SUM(amount),0) s FROM stu_tuition WHERE user_id=? AND month=?",
            (user["id"], month)).fetchone()["s"]
        remaining = round(income - spent, 2)
        return ok({"month": month, "income": income, "categories": cats,
                   "spent_planned": spent, "remaining": remaining,
                   "mess_actual": mess, "tuition_income": tut,
                   "warning": ("Planned spending is more than income — cut something. / "
                               "পরিকল্পিত খরচ আয়ের চেয়ে বেশি।") if spent > income else "",
                   "note": "From YOUR budget, mess and tuition rows. / আপনার তথ্য থেকে।"})
    finally:
        conn.close()


def v3_hostel_compare(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM stu_hostels WHERE user_id=? ORDER BY id",
                            (user["id"],)).fetchall()
        out = []
        for r in row_dicts(rows):
            total = (r["rent"] or 0) + (0 if r["food_included"] else (r["food_cost"] or 0))
            out.append({**r, "monthly_total": round(total, 2)})
        out.sort(key=lambda x: x["monthly_total"])
        return ok({"hostels": out,
                   "note": "Rents you entered — verify with the landlord before paying. / "
                           "ভাড়া আপনার দেওয়া — মালিকের সঙ্গে যাচাই করুন।"})
    finally:
        conn.close()


def v3_transport_compare(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM stu_transport WHERE user_id=? ORDER BY route, fare",
                            (user["id"],)).fetchall()
        by_route = {}
        for r in row_dicts(rows):
            monthly = r["monthly_cost"] or round((r["fare"] or 0) * 26, 2)
            by_route.setdefault(r["route"], []).append(
                {**r, "monthly_estimate": monthly})
        cheapest = {rt: min(v, key=lambda x: x["monthly_estimate"])["mode"]
                    for rt, v in by_route.items()}
        return ok({"by_route": by_route, "cheapest_mode": cheapest,
                   "note": "Fares you entered; monthly = fare x 26 days (estimate) unless "
                           "you entered a pass cost. Student pass / discount — ask the "
                           "counter, it is not assumed here. / ভাড়া আপনার দেওয়া।"})
    finally:
        conn.close()


def v3_books_compare(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute(
            "SELECT * FROM stu_books WHERE user_id=? AND listing_type='sell' "
            "AND new_price>0 AND price>0 ORDER BY id", (user["id"],)).fetchall()
        items, savings = [], []
        for r in row_dicts(rows):
            save = round(r["new_price"] - r["price"], 2)
            pct = round(100.0 * save / r["new_price"], 1) if r["new_price"] else 0.0
            savings.append(save)
            items.append({**r, "saved_vs_new": save, "saved_pct": pct})
        return ok({"items": items,
                   "avg_saved": round(sum(savings) / len(savings), 2) if savings else 0.0,
                   "note": "New-book prices are the ones YOU entered. / নতুন বইয়ের দাম আপনার দেওয়া।"})
    finally:
        conn.close()


STRESS_DAYS = [
    ["Light revision of weak chapters only", "5-minute breathing (inhale 4, hold 4, exhale 6)",
     "Sleep 8 hours — no late-night study"],
    ["Revise formulas + mistake log", "10-minute walk", "Sleep 8 hours"],
    ["One timed practice set", "5-minute breathing", "Prepare exam bag (admit card, pens)"],
    ["Revise diagrams + labels", "Talk to a friend / family for 10 minutes",
     "Sleep 8 hours"],
    ["Short notes only — no new topics", "5-minute breathing", "Early dinner, early sleep"],
    ["Pre-exam night checklist (see checklists)", "Pack bag, set 2 alarms",
     "Sleep by 10 pm"],
    ["Exam day: reach 30 min early", "Water + light food", "Breathe — you prepared"],
]


def v3_stress_plan(h, user, body, query, params):
    """7-day exam-stress plan (586) from the user's own exam date."""
    exam_id = clean_int(body.get("exam_id"), "exam_id", minimum=1)
    conn = _conn()
    try:
        exam = own_row(conn, "stu_exams", exam_id, user["id"])
        exam_d = datetime.strptime(exam["exam_date"], "%Y-%m-%d").date()
        plan = []
        for i in range(7, 0, -1):
            d = exam_d - timedelta(days=i)
            if d < date.today():
                continue
            acts = STRESS_DAYS[7 - i]
            cur = conn.execute(
                "INSERT INTO stu_stress (user_id, plan_date, exam_id, activities, mood) "
                "VALUES (?, ?, ?, ?, 'okay')",
                (user["id"], d.isoformat(), exam_id,
                 json.dumps(acts, ensure_ascii=False)))
            plan.append({"id": cur.lastrowid, "date": d.isoformat(),
                         "days_before_exam": i, "activities": acts})
        conn.commit()
        return ok({"exam": exam, "plan": plan,
                   "note": "Study + sleep + breathing balance. If anxiety feels "
                           "unmanageable, talk to a doctor/counsellor — this plan is "
                           "not medical advice. / চাপ বেশি মনে হলে ডাক্তারের সঙ্গে কথা বলুন।"}, 201)
    finally:
        conn.close()


def v3_weekly_conflicts(h, user, body, query, params):
    week = clean_date((query.get("week_start", [""])[0] or ""), "week_start", required=True)
    conn = _conn()
    try:
        row = conn.execute(
            "SELECT * FROM stu_weekly WHERE user_id=? AND week_start=? ORDER BY id DESC LIMIT 1",
            (user["id"], week)).fetchone()
        slots = _v3_decode(row, "stu_weekly")["slots"] if row else []
        seen, conflicts = {}, []
        for s in slots:
            if not isinstance(s, dict):
                continue
            key = (s.get("day"), s.get("time"))
            if key in seen:
                conflicts.append({"day": key[0], "time": key[1],
                                  "clash": "%s vs %s" % (seen[key], s.get("kind") or s.get("label") or "")})
            else:
                seen[key] = s.get("kind") or s.get("label") or ""
        for t in conn.execute(
                "SELECT * FROM stu_tutoring WHERE user_id=?", (user["id"],)).fetchall():
            key = (t["day"], t["time"])
            if key in seen:
                conflicts.append({"day": key[0], "time": key[1],
                                  "clash": "Tuition (%s) vs %s" % (t["student_name"], seen[key])})
        return ok({"week_start": week, "slots": slots, "conflicts": conflicts})
    finally:
        conn.close()


def v3_tutoring_conflicts(h, user, body, query, params):
    day = clean_enum((query.get("day", [""])[0] or ""), DAYS, name="day")
    time_s = clean_str((query.get("time", [""])[0] or ""), 20, required=True, name="time")
    conn = _conn()
    try:
        rows = conn.execute(
            "SELECT * FROM stu_tutoring WHERE user_id=? AND day=? AND time=?",
            (user["id"], day, time_s)).fetchall()
        return ok({"conflicts": row_dicts(rows),
                   "free": len(rows) == 0,
                   "note": "Same day + time as another tuition student = clash. / "
                           "একই দিন ও সময়ে আরেকজন থাকলে সংঘর্ষ।"})
    finally:
        conn.close()


def no_live_fetch(h, user, body, query, params):
    # (520/521) There is no live fetch/discovery endpoint for
    # circulars or stipends — the trackers are user-entered rows only.
    raise LookupError("no live fetch — user-entered rows only")


def v3_routine_accept(h, user, body, query, params):
    """Accept a routine change (502): previewed diff -> saved routine."""
    cid = clean_int(params["id"], "id")
    conn = _conn()
    try:
        ch = own_row(conn, "stu_routine_changes", cid, user["id"])
        if ch["status"] != "pending":
            raise ValueError("change is already %s" % ch["status"])
        existing = conn.execute(
            "SELECT * FROM stu_routine WHERE user_id=? AND group_name=? AND day=? "
            "AND subject=?", (user["id"], ch["group_name"], ch["day"],
                              ch["old_subject"] or ch["new_subject"])).fetchone()
        if existing:
            conn.execute(
                "UPDATE stu_routine SET subject=?, time=?, room=?, teacher=? WHERE id=?",
                (ch["new_subject"] or ch["old_subject"], ch["new_time"] or ch["old_time"],
                 # (502) A change that carries no room must not wipe the
                 # saved room: keep the existing room when both sides
                 # of the change are blank.
                 ch["new_room"] or ch["old_room"] or existing["room"],
                 ch["teacher"] or existing["teacher"],
                 existing["id"]))
            rid = existing["id"]
        else:
            cur = conn.execute(
                "INSERT INTO stu_routine (user_id, group_name, day, subject, time, room, teacher) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (user["id"], ch["group_name"], ch["day"] or "Sat",
                 ch["new_subject"] or ch["old_subject"], ch["new_time"] or "",
                 ch["new_room"] or "", ch["teacher"] or ""))
            rid = cur.lastrowid
        conn.execute("UPDATE stu_routine_changes SET status='accepted' WHERE id=?", (cid,))
        # Calendar update after approval (502): the new class goes on the
        # calendar at its next occurrence of that weekday, at the new time.
        cal = None
        _wd = {"Sat": 5, "Sun": 6, "Mon": 0, "Tue": 1, "Wed": 2, "Thu": 3, "Fri": 4}
        _day = ch["day"] or ""
        _time = (ch["new_time"] or ch["old_time"] or "").strip()
        if _day in _wd and re.match(r"^\d{2}:\d{2}$", _time):
            _d = date.today()
            _delta = (_wd[_day] - _d.weekday()) % 7 or 7
            _ev_date = (_d + timedelta(days=_delta)).isoformat()
            _hh, _mm = int(_time[:2]), int(_time[3:5])
            _end = "%02d:%02d" % ((_hh + 1) % 24, _mm)
            cur = conn.execute(
                "INSERT INTO calendar_events (user_id, title, event_date, start_time, end_time, location, notes, category)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, 'class')",
                (user["id"], "Class: %s (%s)" % (ch["new_subject"] or ch["old_subject"], ch["group_name"]),
                 _ev_date, _time, _end, ch["new_room"] or "",
                 "Routine change accepted: %s -> %s" % (ch["old_subject"] or "", ch["new_subject"] or "")))
            cal = cur.lastrowid
        audit_action(conn, user["id"], "student_routine_accept",
                     "%s %s: %s -> %s" % (ch["group_name"], ch["day"] or "",
                                          ch["old_subject"] or "", ch["new_subject"] or ""))
        conn.commit()
        return ok({"routine_id": rid, "change_id": cid, "calendar_event_id": cal,
                   "summary": "%s: %s %s -> %s at %s" % (
                       ch["group_name"], ch["day"] or "", ch["old_subject"] or "",
                       ch["new_subject"] or "", ch["new_time"] or "")})
    finally:
        conn.close()


SCHED_KINDS = ("student_revision_reminder", "student_exam_countdown",
               "student_assignment_deadline", "student_library_return")


def v3_schedule_reminder(h, user, body, query, params):
    kind = clean_enum(body.get("kind"), SCHED_KINDS, name="kind")
    run_at = clean_str(body.get("run_at"), 30, required=True, name="run_at")
    try:
        run = datetime.strptime(run_at, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        raise ValueError("run_at must be 'YYYY-MM-DD HH:MM:SS'")
    if run <= datetime.utcnow():
        raise ValueError("run_at must be in the future")
    repeat = clean_enum(body.get("repeat"), ("once", "daily", "weekly"),
                        name="repeat", default="once")
    payload = {}
    conn = _conn()
    try:
        if kind == "student_revision_reminder":
            rid = clean_int(body.get("ref_id"), "ref_id", minimum=1)
            own_row(conn, "stu_revisions", rid, user["id"])
            payload = {"revision_id": rid}
        elif kind == "student_exam_countdown":
            eid = clean_int(body.get("ref_id"), "ref_id", minimum=1)
            own_row(conn, "stu_exams", eid, user["id"])
            payload = {"exam_id": eid}
        elif kind == "student_library_return":
            lid = clean_int(body.get("ref_id"), "ref_id", minimum=1)
            own_row(conn, "stu_library", lid, user["id"])
            payload = {"library_id": lid}
        else:  # assignment deadline — user-entered title + date
            payload = {"title": clean_str(body.get("title"), 200, required=True, name="title"),
                       "due_date": clean_date(body.get("due_date"), "due_date", required=True)}
        jid = schedule_job(conn, user["id"], kind, payload, run_at, repeat)
        conn.commit()
        return ok({"job_id": jid, "kind": kind, "run_at": run_at, "repeat": repeat,
                   "note": "Reminder only — nothing is submitted or sent automatically. / "
                           "শুধু রিমাইন্ডার — কিছুই নিজে জমা/পাঠানো হয় না।"}, 201)
    finally:
        conn.close()


def v3_answer_guide(h, user, body, query, params):
    """Answer-script structure (511) — suggested lengths, not official rules."""
    try:
        marks = int((query.get("marks", ["10"])[0] or "10"))
    except ValueError:
        raise ValueError("marks must be a number")
    if marks < 1 or marks > 100:
        raise ValueError("marks must be between 1 and 100")
    return ok({"marks": marks,
               "creative_parts": [
                   {"part": "ক (1 mark)", "suggested": "2-3 lines — direct answer, one fact"},
                   {"part": "খ (2 marks)", "suggested": "4-6 lines — definition + one reason"},
                   {"part": "গ (3 marks)", "suggested": "About half a page — 3 points with examples"},
                   {"part": "ঘ (4 marks)", "suggested": "About one page — analysis, both sides, conclusion"}],
               "structure": ["Start: one-line intro of the answer",
                             "Middle: points in order, one point per paragraph",
                             "Diagram / table / formula in the middle where it fits",
                             "End: one-line conclusion in your own words"],
               "note": "Suggested lengths only — follow your teacher/board's "
                       "instructions. / শুধু পরামর্শ — শিক্ষকের নির্দেশ মানুন।"})


# ---------------------------------------------------------------- 502 from-message
_DAY_WORDS = {"saturday": "Sat", "sat": "Sat", "sunday": "Sun", "sun": "Sun",
              "monday": "Mon", "mon": "Mon", "tuesday": "Tue", "tue": "Tue",
              "wednesday": "Wed", "wed": "Wed", "thursday": "Thu", "thu": "Thu",
              "friday": "Fri", "fri": "Fri"}
_TIME_RE = re.compile(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)?", re.I)


def _parse_hhmm(m):
    h, mi, ap = int(m.group(1)), int(m.group(2) or 0), (m.group(3) or "").lower()
    if ap == "pm" and h < 12:
        h += 12
    if ap == "am" and h == 12:
        h = 0
    if h > 23 or mi > 59:
        return None
    return "%02d:%02d" % (h, mi)


def routine_change_from_message(h, user, body, query, params):
    """502 — paste the teacher's routine-change message from the class
    group YOU named in advance. The group must already exist in your saved
    routine (or as a class group) — otherwise the message is rejected: this
    endpoint never reads any other group. The message is parsed into a
    pending change (old vs new side by side); accept it to apply."""
    group = clean_str(body.get("group_name"), 100, required=True, name="group_name")
    message = clean_str(body.get("message"), 2000, required=True, name="message")
    conn = _conn()
    try:
        named = conn.execute(
            "SELECT 1 FROM stu_routine WHERE user_id=? AND group_name=? LIMIT 1",
            (user["id"], group)).fetchone()
        if not named:
            named = conn.execute(
                "SELECT 1 FROM stu_groups WHERE user_id=? AND group_name=? AND purpose='class_group' LIMIT 1",
                (user["id"], group)).fetchone()
        if not named:
            raise ValueError("group '%s' is not a group you named — save the routine or name the class group first" % group)
        low = message.lower()
        day = None
        for w, code in _DAY_WORDS.items():
            if re.search(r"\b%s\b" % w, low):
                day = code
                break
        # Only real clock times count: HH:MM or a bare hour with am/pm.
        # The bare-number regex also matches "room 202" — never treat that
        # as a time.
        times = [_parse_hhmm(m) for m in _TIME_RE.finditer(message)
                 if ":" in m.group(0) or m.group(3)]
        times = [t for t in times if t]
        new_time, old_time = "", ""
        m_new = re.search(r"(?:new time|changed to|starts? at|at)\s+(\d{1,2}(?::\d{2})?\s*(?:am|pm)?)", low)
        if m_new:
            new_time = _parse_hhmm(re.match(_TIME_RE, m_new.group(1))) or ""
        m_old = re.search(r"(?:instead of|was|old time)\s+(\d{1,2}(?::\d{2})?\s*(?:am|pm)?)", low)
        if m_old:
            old_time = _parse_hhmm(re.match(_TIME_RE, m_old.group(1))) or ""
        if not new_time and times:
            new_time = times[-1]
        if not old_time and len(times) >= 2:
            old_time = times[0]
        new_subject, old_subject = "", ""
        m = re.search(r"(.+?)\s+instead of\s+(.+?)(?:[.,\n]|$)", message, re.I)
        if m:
            new_subject, old_subject = m.group(1).strip()[-80:], m.group(2).strip()[:80]
            # Strip day/time phrases from a subject — the day and time
            # are stored separately. (502) Two bugs lived here: the
            # leading day-strip matched "Mon" inside "Monday" (the
            # trailing parts were all optional, so "Monday: Biology"
            # became "day: Biology"), and a trailing "on Saturday at
            # 12:00" was only stripped at end-of-string, so the old
            # subject kept the day/time.
            _day_words = (r"saturday|sunday|monday|tuesday|wednesday|thursday|friday"
                          r"|sat|sun|mon|tue|wed|thu|fri")
            def _clean_subj(s):
                s = re.split(r"(?i)\s+on\s+(?:%s)\b" % _day_words, s or "")[0]
                s = re.split(r"(?i)\s+at\s+\d", s)[0]
                s = re.sub(r"^(?:%s)(?=\s*[:\-]|\s+)\s*[:\-]?\s*" % _day_words,
                           "", s, flags=re.I)
                return s.strip(" :,-")
            new_subject = _clean_subj(new_subject)
            old_subject = _clean_subj(old_subject)
        else:
            m = re.search(r"(?:changed to|new (?:subject|class))\s*:?\s*([A-Za-z][\w ]{1,60})", message, re.I)
            if m:
                new_subject = m.group(1).strip()
        saved = None
        if day:
            saved = conn.execute(
                "SELECT * FROM stu_routine WHERE user_id=? AND group_name=? AND day=? ORDER BY id LIMIT 1",
                (user["id"], group, day)).fetchone()
        if saved:
            if not old_subject:
                old_subject = saved["subject"] or ""
            if not old_time:
                old_time = saved["time"] or ""
        parsed = bool(day and new_time and new_subject)
        cur = conn.execute(
            "INSERT INTO stu_routine_changes (user_id, group_name, day, old_subject, new_subject,"
            " old_time, new_time, teacher, notice_text, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending')",
            (user["id"], group, day or "", old_subject, new_subject, old_time, new_time,
             clean_str(body.get("teacher"), 100, name="teacher"), message))
        conn.commit()
        row = conn.execute("SELECT * FROM stu_routine_changes WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"change": dict(row),
                   "diff": {"old": {"subject": old_subject, "time": old_time},
                            "new": {"subject": new_subject, "time": new_time},
                            "day": day or ""},
                   "parsed": parsed,
                   "note_bn": "বার্তাটি আপনার লিখে দেওয়া গ্রুপেরই — অন্য কোনো গ্রুপ পড়া হয়নি। যা বোঝা যায়নি তা ফাঁকা আছে, নিজে ভরে নিন।",
                   "note_en": "This message is from the group you named — no other group was read. Anything the parser could not find is left blank for you to fill."}, 201)
    finally:
        conn.close()


# ---------------------------------------------------------------- 511 answer coach
def answer_coach(h, user, body, query, params):
    """511 — text-based answer-script coach. Analyses YOUR typed answer:
    paragraphs, headings, diagram/table mentions, length balance and
    words-per-mark. Handwriting is NOT assessed (no vision here) — that
    is stated, not faked."""
    text = clean_str(body.get("text"), 10000, required=True, name="text")
    total_marks = body.get("total_marks")
    total_marks = None if total_marks in (None, "") else clean_int(total_marks, "total_marks", minimum=1, maximum=100)
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    if len(paras) == 1:
        paras = [p.strip() for p in text.split("\n") if p.strip()]
    words = len(re.findall(r"\S+", text))
    para_words = [len(re.findall(r"\S+", p)) for p in paras]
    headings = [p for p in paras if len(p) <= 60 and (p.isupper() or re.match(r"^\d+[.)]\s", p) or p.startswith("#"))]
    low = text.lower()
    diagrams = [w for w in ("diagram", "figure", "chart", "table", "formula", "চিত্র", "ছক")
                if w in low]
    suggestions = []
    if len(paras) < 3:
        suggestions.append("Only %d paragraph(s) — split the answer into intro, points and conclusion." % len(paras))
    if not headings:
        suggestions.append("No heading found — add a short heading per point so the examiner can follow.")
    if para_words and max(para_words) > 150:
        suggestions.append("One paragraph is %d words — split long paragraphs (aim under ~120 words each)." % max(para_words))
    if para_words and min(para_words) < 15 and len(paras) >= 3:
        suggestions.append("A paragraph is very short (%d words) — merge it or add one supporting line." % min(para_words))
    if not diagrams:
        suggestions.append("No diagram/table/formula mentioned — add one where it fits the question.")
    if total_marks:
        wpm = round(words / total_marks, 1)
        suggestions.append("%d words for %d marks (%s words/mark) — as a rough guide, 1-mark answers need 2-3 lines, 4-mark answers about a page." % (words, total_marks, wpm))
    return ok({"words": words, "paragraphs": len(paras), "para_words": para_words,
               "headings": headings[:5], "diagrams_mentioned": diagrams,
               "suggestions": suggestions,
               "note_bn": "হাতের লেখা যাচাই করা হয় না — শুধু লেখার গঠন দেখা হয়েছে।",
               "note_en": "Handwriting is NOT assessed — only the structure of your typed answer was checked."})


# ---------------------------------------------------------------- 514 writing coach
def writing_coach(h, user, body, query, params):
    """514 — English freehand writing coach on YOUR typed text: the shared
    local checker (wordlist spelling + transparent grammar rules) with a
    plain-language explanation for each issue, plus paragraph structure.
    Save the corrected version only if you ask (save=true)."""
    text = clean_str(body.get("text"), 10000, required=True, name="text")
    lang = clean_enum(body.get("lang"), ("en", "bn"), "lang", default="en")
    result = check_text(text, lang)
    explanations = []
    for m in result.get("misspellings", [])[:10]:
        explanations.append({"kind": "spelling", "word": m.get("word"),
                             "suggestion": (m.get("suggestions") or [None])[0],
                             "why": "‘%s’ is not in the local word list — it may be a typo. Suggested: %s."
                                    % (m.get("word"), (m.get("suggestions") or ["—"])[0])})
    for g in result.get("grammar", [])[:10]:
        explanations.append({"kind": "grammar", "rule": g.get("rule"),
                             "why": g.get("detail") or ""})
    paras = [p for p in text.split("\n") if p.strip()]
    structure = {"paragraphs": len(paras),
                 "intro_present": len(paras) >= 1 and len(paras[0].split()) <= 60,
                 "conclusion_present": bool(re.search(r"(conclusion|therefore|in short|উপসংহার|সুতরাং)", text, re.I)),
                 "balanced": bool(paras) and max(len(p.split()) for p in paras) - min(len(p.split()) for p in paras) <= 80}
    out = {"issues": explanations, "fixed_text": result.get("fixed"),
           "words_checked": result.get("words_checked"), "structure": structure,
           "note_bn": "স্থানীয় পরীক্ষা মাত্র — পূর্ণ ব্যাকরণ ইঞ্জিন নয়। শিক্ষকের মতামতই চূড়ান্ত।",
           "note_en": "Local check only — not a full grammar engine. Your teacher's feedback is final."}
    if body.get("save"):
        title = clean_str(body.get("title"), 200, name="title") or "Writing coach draft"
        conn = _conn()
        try:
            cur = conn.execute(
                "INSERT INTO stu_writing (user_id, kind, title, body, feedback) VALUES (?, 'english_freehand', ?, ?, ?)",
                (user["id"], title, result.get("fixed") or text,
                 json.dumps({"coach": explanations}, ensure_ascii=False)))
            conn.commit()
            out["saved_id"] = cur.lastrowid
        finally:
            conn.close()
    return ok(out)


# ---------------------------------------------------------------- 515 essay outline
def essay_outline(h, user, body, query, params):
    """515 — Bangla essay OUTLINE (structure + points), not memorised text.
    Saved as a stu_drafts bangla_essay draft for you to edit and write
    in your own words."""
    topic = clean_str(body.get("topic"), 500, required=True, name="topic")
    points = body.get("points")
    if isinstance(points, str):
        points = [p.strip() for p in points.split(",") if p.strip()]
    elif isinstance(points, list):
        points = [clean_str(p, 200, name="point") for p in points[:6]]
    else:
        points = []
    draft_body = _build_draft("bangla_essay", topic, {"points": ", ".join(points)})
    conn = _conn()
    try:
        cur = conn.execute("INSERT INTO stu_drafts (user_id, kind, topic, body) VALUES (?, 'bangla_essay', ?, ?)",
                           (user["id"], topic, draft_body))
        conn.commit()
        return ok({"draft": dict(conn.execute("SELECT * FROM stu_drafts WHERE id=?", (cur.lastrowid,)).fetchone()),
                   "note_bn": "রচনার কাঠামো ও পয়েন্টের তালিকা — মুখস্থ করার লেখা নয়, নিজের ভাষায় লেখো।",
                   "note_en": "Essay structure and points only — not text to memorise. Write it in your own words."}, 201)
    finally:
        conn.close()


# ---------------------------------------------------------------- 523 coordinate
def group_coordinate(h, user, body, query, params):
    """523 — coordinate a study group YOU named: paste each member's
    available days/times and the chapters; the best common slots and a
    chapter split are proposed. Nothing is sent to the group."""
    gid = clean_int(params.get("id"), "id", minimum=1)
    avail = body.get("availability")
    if not isinstance(avail, list) or not avail:
        raise ValueError("availability is required: [{member, days: [...], times: [...]}]")
    chapters = body.get("chapters")
    if isinstance(chapters, str):
        chapters = [c.strip() for c in chapters.split(",") if c.strip()]
    elif not isinstance(chapters, list):
        chapters = []
    chapters = [clean_str(c, 200, name="chapter") for c in chapters[:20]]
    conn = _conn()
    try:
        group = own_row(conn, "stu_groups", gid, user["id"])
        members = json.loads(group.get("members") or "[]")
        day_sets, time_sets, names = [], [], []
        for a in avail:
            name = clean_str(a.get("member"), 100, required=True, name="member")
            days = [clean_enum(d, DAYS, "day") for d in (a.get("days") or [])]
            times = [clean_str(t, 20, name="time") for t in (a.get("times") or [])]
            names.append(name)
            day_sets.append(set(days))
            time_sets.append(set(times))
        common_days = sorted(set.intersection(*day_sets), key=DAYS.index) if day_sets else []
        common_times = sorted(set.intersection(*time_sets)) if time_sets else []
        slots = [{"day": d, "time": t} for d in common_days for t in common_times][:10]
        split = []
        for i, ch in enumerate(chapters):
            split.append({"chapter": ch, "assigned_to": names[i % len(names)] if names else ""})
        unmatched = [n for n in names if n not in (members or [])]
        return ok({"group": group["group_name"], "common_days": common_days,
                   "common_times": common_times, "best_slots": slots,
                   "chapter_split": split,
                   "unmatched_names": unmatched,
                   "note_bn": "প্রস্তাব মাত্র — গ্রুপে কিছু পাঠানো হয়নি।",
                   "note_en": "Proposal only — nothing was sent to the group."})
    finally:
        conn.close()


# ---------------------------------------------------------------- 587 peers
def list_group_peers(h, user, body, query, params):
    gid = clean_int(params.get("id"), "id", minimum=1)
    conn = _conn()
    try:
        group = own_row(conn, "stu_groups", gid, user["id"])
        rows = conn.execute("SELECT * FROM stu_group_peers WHERE user_id=? AND group_id=? ORDER BY id",
                            (user["id"], gid)).fetchall()
        return ok({"group": group["group_name"],
                   "members": json.loads(group.get("members") or "[]"),
                   "peers": row_dicts(rows),
                   "note_bn": "শুধু এই গ্রুপের ভেতরের সহপাঠী — অন্য কোনো গ্রুপ দেখা হয় না।",
                   "note_en": "Only classmates inside this named group — no other group is touched."})
    finally:
        conn.close()


def add_group_peer(h, user, body, query, params):
    gid = clean_int(params.get("id"), "id", minimum=1)
    name = clean_str(body.get("name"), 100, required=True, name="name")
    subject = clean_str(body.get("subject"), 200, name="subject")
    availability = clean_str(body.get("availability"), 200, name="availability")
    note = clean_str(body.get("note"), 500, name="note")
    conn = _conn()
    try:
        own_row(conn, "stu_groups", gid, user["id"])
        cur = conn.execute("INSERT INTO stu_group_peers (user_id, group_id, name, subject, availability, note)"
                           " VALUES (?, ?, ?, ?, ?, ?)", (user["id"], gid, name, subject, availability, note))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM stu_group_peers WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


# ---------------------------------------------------------------- 593 share-note
def share_note(h, user, body, query, params):
    """593 — prepare a class-notes share DRAFT for the class group YOU
    named. The preview shows which note, whose note and what text — the
    draft is only created after you approve; you post it in the group
    yourself. Never shared to any other group."""
    gid = clean_int(params.get("id"), "id", minimum=1)
    conn = _conn()
    try:
        group = own_row(conn, "stu_groups", gid, user["id"])
        if group.get("purpose") != "class_group":
            raise ValueError("notes can only be shared to a class group — this group is '%s'" % group.get("purpose"))
        note_id = body.get("note_id")
        title, note_body = "", ""
        if note_id not in (None, ""):
            nid = clean_int(note_id, "note_id", minimum=1)
            found = None
            for tbl, tcol, bcol in (("stu_notes", "title", "body"), ("stu_drafts", "topic", "body")):
                r = conn.execute("SELECT * FROM %s WHERE id=? AND user_id=?" % tbl, (nid, user["id"])).fetchone()
                if r:
                    found = (r[tcol], r[bcol])
                    break
            if not found:
                raise ValueError("no note with that id")
            title, note_body = found
        else:
            title = clean_str(body.get("title"), 300, required=True, name="title")
            note_body = clean_str(body.get("body"), 10000, required=True, name="body")
        shared_by = clean_str(body.get("shared_by"), 100, name="shared_by") or "You"
        cur = conn.execute("INSERT INTO stu_note_shares (user_id, group_id, note_title, note_body, shared_by)"
                           " VALUES (?, ?, ?, ?, ?)", (user["id"], gid, title, note_body, shared_by))
        conn.commit()
        return ok({"share": dict(conn.execute("SELECT * FROM stu_note_shares WHERE id=?", (cur.lastrowid,)).fetchone()),
                   "preview": {"group": group["group_name"], "note": title, "by": shared_by,
                               "text_preview": note_body[:200]},
                   "note_bn": "শেয়ারের খসড়া মাত্র — আপনি নিজে গ্রুপে পোস্ট করবেন।",
                   "note_en": "Share draft only — you post it in the group yourself."}, 201)
    finally:
        conn.close()


def list_note_shares(h, user, body, query, params):
    gid = clean_int(params.get("id"), "id", minimum=1)
    conn = _conn()
    try:
        own_row(conn, "stu_groups", gid, user["id"])
        rows = conn.execute("SELECT * FROM stu_note_shares WHERE user_id=? AND group_id=? ORDER BY id DESC",
                            (user["id"], gid)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def approve_share_note(h, user, body, query, params):
    gid = clean_int(params.get("id"), "id", minimum=1)
    sid = clean_int(params.get("share_id"), "share_id", minimum=1)
    conn = _conn()
    try:
        own_row(conn, "stu_groups", gid, user["id"])
        row = own_row(conn, "stu_note_shares", sid, user["id"])
        if row["group_id"] != gid:
            raise PermissionError("this share belongs to another group")
        if row["status"] == "approved":
            raise ValueError("already approved")
        conn.execute("UPDATE stu_note_shares SET status='approved' WHERE id=?", (sid,))
        conn.commit()
        return ok({"share": dict(conn.execute("SELECT * FROM stu_note_shares WHERE id=?", (sid,)).fetchone()),
                   "note_bn": "অনুমোদিত — আপনি নিজে গ্রুপে পোস্ট করুন।",
                   "note_en": "Approved — post it in the group yourself."})
    finally:
        conn.close()


# ---------------------------------------------------------------- 582 metro fare
def metro_fare(h, user, body, query, params):
    """582 — Dhaka Metro Rail MRT-6 fare between two stations, from the
    DTCA-published fare table (verified 2026-12-01). Monthly estimate =
    return trip x 26 days; pass fare is 10% less. Kamalapur is not open
    yet — its fare is shown with that warning."""
    try:
        data = db.load_json_data("metro_fares.json")
    except Exception:
        raise ValueError("metro fare table is not available")
    stations = data["stations"]
    frm = clean_str((query.get("from") or [""])[0], 100, required=True, name="from")
    to = clean_str((query.get("to") or [""])[0], 100, required=True, name="to")
    days = clean_int((query.get("days") or ["26"])[0], "days", minimum=1, maximum=31, default=26)
    use_pass = (query.get("pass") or ["0"])[0] == "1"
    if frm not in stations or to not in stations:
        raise ValueError("station must be one of: %s" % ", ".join(stations))
    fare = data["fares"][frm][to]
    pass_fare = round(fare * (100 - data.get("pass_discount_pct", 10)) / 100.0, 1) if fare else 0
    unit = pass_fare if use_pass else fare
    return ok({"from": frm, "to": to, "fare": fare, "pass_fare": pass_fare,
               "monthly_estimate": round(unit * 2 * days, 1),
               "days": days, "pass": use_pass,
               "kamalapur_warning": ("Kamalapur station is not open yet — this is the fare "
                                     "that will be charged when it opens." if "Kamalapur" in (frm, to) else None),
               "source": data.get("source"),
               "note_bn": "মাসিক হিসাব: যাওয়া-আসা x %d দিন (আনুমানিক)।" % days,
               "note_en": "Monthly estimate: return trip x %d days (estimate)." % days})


# ---------------------------------------------------------------- 583 discounts
def discounts_expiring(h, user, body, query, params):
    days = clean_int((query.get("days") or ["7"])[0], "days", minimum=1, maximum=365, default=7)
    conn = _conn()
    try:
        rows = conn.execute(
            "SELECT * FROM stu_discounts WHERE user_id=? AND valid_until IS NOT NULL"
            " AND valid_until >= date('now') AND valid_until <= date('now', '+%d days')"
            " ORDER BY valid_until ASC" % days, (user["id"],)).fetchall()
        return ok({"expiring_within_days": days, "items": row_dicts(rows)})
    finally:
        conn.close()


def discounts_match(h, user, body, query, params):
    """583 — match YOUR saved offers to the categories you need right now
    (books/food/software/transport/...). Nothing is bought here."""
    cats = body.get("categories")
    if isinstance(cats, str):
        cats = [c.strip() for c in cats.split(",") if c.strip()]
    if not isinstance(cats, list) or not cats:
        raise ValueError("categories is required")
    cats = [clean_str(c, 100, name="category").lower() for c in cats]
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM stu_discounts WHERE user_id=? ORDER BY valid_until ASC",
                            (user["id"],)).fetchall()
        items = []
        for r in row_dicts(rows):
            cat = (r.get("category") or "").lower()
            if any(c in cat or cat in c for c in cats):
                items.append(r)
        return ok({"matched_categories": cats, "items": items,
                   "note_bn": "শুধু আপনার সংরক্ষিত অফার — কিছু কেনা হয়নি।",
                   "note_en": "Only your saved offers — nothing was bought."})
    finally:
        conn.close()


# ---------------------------------------------------------------- 576 roommates
def list_roommates(h, user, body, query, params):
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM stu_roommates WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows),
                   "note_bn": "রুমমেটের তথ্য ব্যবহারকারীদের নিজের দেওয়া — যাচাই করে যোগাযোগ করুন।",
                   "note_en": "Roommate details are user-entered — verify before contacting anyone."})
    finally:
        conn.close()


def create_roommate(h, user, body, query, params):
    name = clean_str(body.get("name"), 100, required=True, name="name")
    area = clean_str(body.get("area"), 200, name="area")
    budget = body.get("budget")
    budget = None if budget in (None, "") else clean_float(budget, "budget", minimum=0, maximum=1e9)
    campus = clean_str(body.get("campus"), 200, name="campus")
    looking_for = clean_str(body.get("looking_for"), 200, name="looking_for")
    contact = clean_str(body.get("contact"), 200, name="contact")
    note = clean_str(body.get("note"), 1000, name="note")
    conn = _conn()
    try:
        cur = conn.execute("INSERT INTO stu_roommates (user_id, name, area, budget, campus, looking_for, contact, note)"
                           " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                           (user["id"], name, area, budget or 0, campus, looking_for, contact, note))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM stu_roommates WHERE id=?", (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def match_roommates(h, user, body, query, params):
    area = (query.get("area") or [""])[0].strip().lower()
    budget = (query.get("max_budget") or [""])[0]
    budget = None if budget in ("", None) else clean_float(budget, "max_budget", minimum=0, maximum=1e9)
    conn = _conn()
    try:
        rows = conn.execute("SELECT * FROM stu_roommates WHERE user_id=? ORDER BY budget ASC",
                            (user["id"],)).fetchall()
        items = []
        for r in row_dicts(rows):
            if area and area not in (r.get("area") or "").lower():
                continue
            if budget is not None and (r.get("budget") or 0) > budget:
                continue
            items.append(r)
        return ok({"items": items,
                   "note_bn": "শুধু আপনার বোর্ডের তালিকা — লাইভ মেস/রুমমেট খোঁজা নয়।",
                   "note_en": "Only your board's listings — no live mess/roommate search."})
    finally:
        conn.close()


def delete_roommate(h, user, body, query, params):
    conn = _conn()
    try:
        row = own_row(conn, "stu_roommates", clean_int(params.get("id"), "id", minimum=1), user["id"])
        conn.execute("DELETE FROM stu_roommates WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def v3_writing_check(h, user, body, query, params):
    """Basic local checks on the user's own writing (514/515): counts and
    simple surface issues. NOT a grammar engine — labelled as such."""
    wid = clean_int(params["id"], "id")
    conn = _conn()
    try:
        item = own_row(conn, "stu_writing", wid, user["id"])
        text = item["body"] or ""
        words = _words(text)
        sents = [s.strip() for s in re.split(r"[.!?]+", text) if s.strip()]
        paras = [p for p in text.split("\n") if p.strip()]
        issues = []
        for s in sents:
            if s and s[0].islower():
                issues.append("Sentence starts with a small letter: '%s…'" % s[:40])
            if len(_words(s)) > 25:
                issues.append("Very long sentence (%d words): '%s…'" % (len(_words(s)), s[:40]))
        if "  " in text:
            issues.append("Double spaces found — clean them up.")
        seen = {}
        for w in words:
            seen[w] = seen.get(w, 0) + 1
        repeated = [w for w, n in seen.items() if n >= 6 and len(w) > 3]
        if repeated:
            issues.append("Word used very often: %s — vary it." % ", ".join(repeated[:3]))
        feedback = {"words": len(words), "sentences": len(sents),
                    "paragraphs": len(paras),
                    "avg_words_per_sentence": round(len(words) / len(sents), 1) if sents else 0,
                    "issues": issues[:8],
                    "note": "Basic local checks only — not a grammar engine. "
                            "Ask your teacher for real feedback. / সাধারণ যাচাই মাত্র।"}
        conn.execute("UPDATE stu_writing SET feedback=? WHERE id=?",
                     (json.dumps(feedback, ensure_ascii=False), wid))
        conn.commit()
        return ok({"item": _v3_decode(
            conn.execute("SELECT * FROM stu_writing WHERE id=?", (wid,)).fetchone(),
            "stu_writing"), "feedback": feedback})
    finally:
        conn.close()


# ------------------------------------------------------------ scheduler (v3)
# Each action only creates a reminder + audit entry — never auto-submits
# or auto-sends anything.

def _sched_revision_reminder(conn, user, payload):
    uid = user["id"] if isinstance(user, dict) else user
    rid = clean_int(payload.get("revision_id"), "revision_id", minimum=1)
    row = conn.execute("SELECT * FROM stu_revisions WHERE id=?", (rid,)).fetchone()
    if row is None:
        raise LookupError("revision not found")
    row = dict(row)
    if row["user_id"] != uid:
        raise PermissionError("not yours")
    rid2 = _v3_reminder(conn, uid, "Revision due: %s — %s (round %d)"
                        % (row["subject"], row["chapter"], row["round_no"]),
                        row.get("review_date"))
    return {"reminder_id": rid2, "revision_id": rid}


def _sched_exam_countdown(conn, user, payload):
    uid = user["id"] if isinstance(user, dict) else user
    eid = clean_int(payload.get("exam_id"), "exam_id", minimum=1)
    row = conn.execute("SELECT * FROM stu_exams WHERE id=?", (eid,)).fetchone()
    if row is None:
        raise LookupError("exam not found")
    row = dict(row)
    if row["user_id"] != uid:
        raise PermissionError("not yours")
    days = (datetime.strptime(row["exam_date"], "%Y-%m-%d").date() - date.today()).days
    rid = _v3_reminder(conn, uid, "Exam in %d day(s): %s on %s (your date — verify "
                       "with the official source)" % (days, row["title"], row["exam_date"]),
                       row.get("exam_date"))
    return {"reminder_id": rid, "exam_id": eid, "days_left": days}


def _sched_assignment_deadline(conn, user, payload):
    uid = user["id"] if isinstance(user, dict) else user
    title = clean_str(payload.get("title"), 200, required=True, name="title")
    due = clean_date(payload.get("due_date"), "due_date", required=True)
    rid = _v3_reminder(conn, uid, "Assignment due %s: %s — draft only, never "
                       "auto-submitted" % (due, title), due)
    return {"reminder_id": rid, "title": title, "due_date": due}


def _sched_library_return(conn, user, payload):
    uid = user["id"] if isinstance(user, dict) else user
    lid = clean_int(payload.get("library_id"), "library_id", minimum=1)
    row = conn.execute("SELECT * FROM stu_library WHERE id=?", (lid,)).fetchone()
    if row is None:
        raise LookupError("library book not found")
    row = dict(row)
    if row["user_id"] != uid:
        raise PermissionError("not yours")
    rid = _v3_reminder(conn, uid, "Return library book: %s by %s"
                       % (row["book_title"], row.get("due_date") or "—"),
                       row.get("due_date"))
    return {"reminder_id": rid, "library_id": lid}


SCHEDULED_ACTIONS = {
    "student_revision_reminder": _sched_revision_reminder,
    "student_exam_countdown": _sched_exam_countdown,
    "student_assignment_deadline": _sched_assignment_deadline,
    "student_library_return": _sched_library_return,
}


# ------------------------------------------------------------ AI intents (v3)

V3_AI_INTENTS = [
    {"name": "student_mcq_generate", "bn": ["এমসিকিউ বানাও", "এমসিকিউ"],
     "en": ["make mcq", "mcq from my notes", "practice mcq"], "fn": "ai_v3_mcq"},
    {"name": "student_revision_schedule", "bn": ["রিভিশন পরিকল্পনা", "রিভিশন সাজাও"],
     "en": ["schedule revision", "revision plan", "plan my revision"], "fn": "ai_v3_revision"},
    {"name": "student_viva_practice", "bn": ["ভাইভা প্রশ্ন", "ভাইভা"],
     "en": ["viva question", "ask me a viva", "viva practice"], "fn": "ai_v3_viva"},
]


def _v3_subject_from(message, triggers):
    rest = message
    for t in triggers:
        rest = re.sub(re.escape(t), " ", rest, flags=re.I)
    rest = re.sub(r"(?i)\b(my notes|my|the)\b", " ", rest)
    # (504/509) Subject names carry digits ("Bio504k", "Bio509h") — the
    # class below used to exclude digits, so "on Bio504k" parsed as
    # subject "Bio" and the notes were never found.
    ons = re.findall(r"(?i)\bon\s+([A-Za-z0-9\u0980-\u09ff ]+)", rest)
    if ons:
        return ons[-1].strip(" .,-")[:100]
    m = re.search(r"(?i)(?:from|for)\s+([A-Za-z0-9\u0980-\u09ff ]+)", rest)
    if m:
        return m.group(1).strip(" .,-")[:100]
    return rest.strip(" .,-")[:100]


def ai_v3_mcq(conn, user_id, message, lang):
    bn = lang == "bn"
    subject = _v3_subject_from(message, ["make mcq", "mcq from my notes",
                                         "practice mcq", "এমসিকিউ বানাও", "এমসিকিউ"])
    n = conn.execute("SELECT COUNT(*) c FROM stu_notes WHERE user_id=?",
                     (user_id,)).fetchone()["c"]
    if n == 0:
        return {"intent": "student_mcq_generate",
                "reply": ("আগে নোট যোগ করুন ('X is Y' আকারে), তারপর MCQ বানাব।" if bn else
                          "Add some notes first (written as 'X is Y' facts), then I can make MCQs."),
                "sources": [], "preview": None}
    return {"intent": "student_mcq_generate",
            "reply": ("আপনার নোট থেকে ৫টি MCQ বানাব? অনুমোদন দিলে তৈরি হবে।" if bn else
                      "Shall I make 5 MCQs from your notes? They will be created once you approve."),
            "sources": [],
            "preview": {"kind": "student_mcq_generate",
                        "summary": "MCQ from your notes%s" % ((" on " + subject) if subject else ""),
                        "payload": {"subject": subject, "chapter": "", "count": 5}}}


def ai_v3_revision(conn, user_id, message, lang):
    bn = lang == "bn"
    m = re.search(r"(\d{4}-\d{2}-\d{2})", message)
    subject = _v3_subject_from(message, ["schedule revision", "revision plan",
                                         "plan my revision", "রিভিশন পরিকল্পনা",
                                         "রিভিশন সাজাও"])
    if m:
        subject = subject.replace(m.group(1), "").strip(" .,-")
    if not m:
        return {"intent": "student_revision_schedule",
                "reply": ("পরীক্ষার তারিখ দিন (YYYY-MM-DD), যেমন: schedule revision Physics 2026-12-20" if bn else
                          "Give the exam date (YYYY-MM-DD), e.g. schedule revision Physics 2026-12-20"),
                "sources": [], "preview": None}
    return {"intent": "student_revision_schedule",
            "reply": ("১/৩/৭/১৪ দিনের রিভিশন পরিকল্পনা বানিয়ে সংরক্ষণ করব? অনুমোদন দিলে তৈরি হবে।" if bn else
                      "Shall I build and save a 1/3/7/14-day revision plan? It will be saved once you approve."),
            "sources": [],
            "preview": {"kind": "student_revision_create",
                        "summary": "Revision plan%s to %s" % ((" for " + subject) if subject else "", m.group(1)),
                        "payload": {"subject": subject, "exam_date": m.group(1)}}}


def ai_v3_viva(conn, user_id, message, lang):
    bn = lang == "bn"
    subject = _v3_subject_from(message, ["viva question", "ask me a viva",
                                         "viva practice", "ভাইভা প্রশ্ন", "ভাইভা"])
    rows = conn.execute(
        "SELECT * FROM stu_viva WHERE user_id=? ORDER BY id DESC LIMIT 1",
        (user_id,)).fetchall()
    if rows:
        q = dict(rows[0])
        return {"intent": "student_viva_practice",
                "reply": ("ভাইভা প্রশ্ন (%s):\n%s\nইঙ্গিত: %s\nউত্তর নিজে বলুন, তারপর রেটিং দিন (০-৫)।"
                          % (q["subject"], q["question"], q["hint"] or "—")) if bn else
                         ("Viva question (%s):\n%s\nHint: %s\nAnswer it yourself, then rate it (0-5)."
                          % (q["subject"], q["question"], q["hint"] or "—")),
                "sources": [], "preview": None}
    facts = _note_facts(conn, user_id, subject)
    if not facts:
        return {"intent": "student_viva_practice",
                "reply": ("আগে নোট যোগ করুন, তাহলে ভাইভা প্রশ্ন বানাতে পারব।" if bn else
                          "Add some notes first, then I can ask viva questions from them."),
                "sources": [], "preview": None}
    _n, term, value, _s = facts[0]
    return {"intent": "student_viva_practice",
            "reply": ("ভাইভা প্রশ্ন: Explain: %s\nইঙ্গিত: %s" % (term, value[:60])) if bn else
                     ("Viva question: Explain: %s\nHint: %s" % (term, value[:60])),
            "sources": [], "preview": None}


def _exec_mcq_generate(conn, user, payload):
    subject = clean_str(payload.get("subject"), 100, name="subject")
    chapter = clean_str(payload.get("chapter"), 200, name="chapter")
    count = clean_int(payload.get("count"), "count", minimum=1, maximum=20, default=5)
    ids = _generate_mcq(conn, user["id"], subject, chapter, count)
    return {"mcq_ids": ids, "count": len(ids)}


def _exec_revision_create(conn, user, payload):
    subject = clean_str(payload.get("subject"), 100, name="subject")
    exam_date = clean_date(payload.get("exam_date"), "exam_date", required=True)
    exam = datetime.strptime(exam_date, "%Y-%m-%d").date()
    if subject:
        rows = conn.execute(
            "SELECT * FROM stu_syllabus WHERE user_id=? AND subject=? AND status!='done' ORDER BY id",
            (user["id"], subject)).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM stu_syllabus WHERE user_id=? AND status!='done' ORDER BY id",
            (user["id"],)).fetchall()
    ids = []
    for ch in rows:
        for rnd, gap in enumerate((1, 3, 7, 14), start=1):
            d = date.today() + timedelta(days=gap)
            if d > exam:
                break
            cur = conn.execute(
                "INSERT INTO stu_revisions (user_id, subject, chapter, review_date, round_no) "
                "VALUES (?, ?, ?, ?, ?)",
                (user["id"], ch["subject"], ch["chapter"], d.isoformat(), rnd))
            ids.append(cur.lastrowid)
    if not ids:
        raise ValueError("No unfinished chapters to plan revision for. / "
                         "রিভিশনের জন্য বাকি অধ্যায় নেই।")
    return {"revision_ids": ids, "count": len(ids)}


V3_PREVIEW_EXECUTORS = {
    "student_mcq_generate": _exec_mcq_generate,
    "student_revision_create": _exec_revision_create,
}


# ------------------------------------------------------------ v3 routes
V3_CUSTOM_ROUTES = [
    ("GET", "/api/v2/student/mcq/generate", "v3_mcq_generate"),
    ("POST", "/api/v2/student/mcq/{id}/attempt", "v3_mcq_attempt"),
    ("GET", "/api/v2/student/mcq/scores", "v3_mcq_scores"),
    ("GET", "/api/v2/student/board-analysis", "v3_board_analysis"),
    ("POST", "/api/v2/student/time-plans/compute", "v3_timeplan_compute"),
    ("GET", "/api/v2/student/checklists/templates/{kind}", "v3_checklist_template"),
    ("POST", "/api/v2/student/viva/generate", "v3_viva_generate"),
    ("GET", "/api/v2/student/notes/gap-finder", "v3_gap_finder"),
    ("POST", "/api/v2/student/plagiarism-check", "v3_plagiarism_check"),
    ("GET", "/api/v2/student/results/analysis", "v3_results_analysis"),
    ("GET", "/api/v2/student/lit/gaps", "v3_lit_gaps"),
    ("GET", "/api/v2/student/surveys/{id}/analysis", "v3_survey_analysis"),
    ("GET", "/api/v2/student/budgets/summary", "v3_budget_summary"),
    ("GET", "/api/v2/student/hostels/compare", "v3_hostel_compare"),
    ("GET", "/api/v2/student/transport/compare", "v3_transport_compare"),
    ("GET", "/api/v2/student/books/compare", "v3_books_compare"),
    ("POST", "/api/v2/student/stress/plan", "v3_stress_plan"),
    ("GET", "/api/v2/student/weekly/conflicts", "v3_weekly_conflicts"),
    ("GET", "/api/v2/student/tutoring/conflicts", "v3_tutoring_conflicts"),
    ("POST", "/api/v2/student/routine-changes/{id}/accept", "v3_routine_accept"),
    ("POST", "/api/v2/student/routine-changes/from-message", "routine_change_from_message"),
    # (520/521) No live discovery exists for circulars or stipends —
    # the trackers hold only rows the user entered. These GETs must be
    # an honest 404, not the generic bare-route fallback's 400
    # ("id must be a whole number" — "fetch" is not an id).
    ("GET", "/api/v2/student/circulars/fetch", "no_live_fetch"),
    ("GET", "/api/v2/student/circulars/live", "no_live_fetch"),
    ("GET", "/api/v2/student/circulars/search", "no_live_fetch"),
    ("GET", "/api/v2/student/stipends/fetch", "no_live_fetch"),
    ("GET", "/api/v2/student/stipends/live", "no_live_fetch"),
    ("GET", "/api/v2/student/stipends/results", "no_live_fetch"),
    ("GET", "/api/v2/student/stipends/alerts", "no_live_fetch"),
    ("GET", "/api/v2/student/stipends/warnings", "no_live_fetch"),
    ("POST", "/api/v2/student/answer-coach", "answer_coach"),
    ("POST", "/api/v2/student/writing-coach", "writing_coach"),
    ("POST", "/api/v2/student/essay-outline", "essay_outline"),
    ("POST", "/api/v2/student/study-groups/{id}/coordinate", "group_coordinate"),
    ("GET", "/api/v2/student/study-groups/{id}/peers", "list_group_peers"),
    ("POST", "/api/v2/student/study-groups/{id}/peers", "add_group_peer"),
    ("GET", "/api/v2/student/study-groups/{id}/shares", "list_note_shares"),
    ("POST", "/api/v2/student/study-groups/{id}/share-note", "share_note"),
    ("POST", "/api/v2/student/study-groups/{id}/share-note/{share_id}/approve", "approve_share_note"),
    ("GET", "/api/v2/student/transport/metro-fare", "metro_fare"),
    ("GET", "/api/v2/student/discounts/expiring", "discounts_expiring"),
    ("POST", "/api/v2/student/discounts/match", "discounts_match"),
    ("GET", "/api/v2/student/roommates", "list_roommates"),
    ("POST", "/api/v2/student/roommates", "create_roommate"),
    ("GET", "/api/v2/student/roommates/match", "match_roommates"),
    ("DELETE", "/api/v2/student/roommates/{id}", "delete_roommate"),
    ("POST", "/api/v2/student/reminders/schedule", "v3_schedule_reminder"),
    ("GET", "/api/v2/student/answer-guide", "v3_answer_guide"),
    ("POST", "/api/v2/student/writing/{id}/check", "v3_writing_check"),
]

V3_ROUTES = V3_CUSTOM_ROUTES + _v3_generic_routes()

TABLES.extend(V3_TABLES)
META["features"] = sorted(set(META.get("features", [])) | set(V3_FEATURES))


ROUTES = [
    ("GET", "/api/v2/student/summary", "summary"),
    ("GET", "/api/v2/student/parent-report", "parent_report"),
    ("GET", "/api/v2/student/syllabus", "list_syllabus"),
    ("POST", "/api/v2/student/syllabus", "create_syllabus"),
    ("PUT", "/api/v2/student/syllabus/{id}", "update_syllabus"),
    ("DELETE", "/api/v2/student/syllabus/{id}", "delete_syllabus"),
    ("GET", "/api/v2/student/revisions", "list_revisions"),
    ("POST", "/api/v2/student/revisions", "create_revision"),
    ("POST", "/api/v2/student/revisions/{id}/done", "done_revision"),
    ("DELETE", "/api/v2/student/revisions/{id}", "delete_revision"),
    ("GET", "/api/v2/student/revision-plan", "revision_plan"),
    ("GET", "/api/v2/student/exams", "list_exams"),
    ("POST", "/api/v2/student/exams", "create_exam"),
    ("DELETE", "/api/v2/student/exams/{id}", "delete_exam"),
    ("GET", "/api/v2/student/exams/{id}/plan", "exam_plan"),
    ("GET", "/api/v2/student/drafts", "list_drafts"),
    ("POST", "/api/v2/student/drafts", "create_draft"),
    ("GET", "/api/v2/student/drafts/{id}", "get_draft"),
    ("DELETE", "/api/v2/student/drafts/{id}", "delete_draft"),
    ("GET", "/api/v2/student/citations", "list_citations"),
    ("POST", "/api/v2/student/citations", "create_citation"),
    ("DELETE", "/api/v2/student/citations/{id}", "delete_citation"),
    ("GET", "/api/v2/student/scholarships", "list_scholarships"),
    ("POST", "/api/v2/student/scholarships", "create_scholarship"),
    ("PUT", "/api/v2/student/scholarships/{id}", "update_scholarship"),
    ("DELETE", "/api/v2/student/scholarships/{id}", "delete_scholarship"),
    ("GET", "/api/v2/student/admissions", "list_admissions"),
    ("POST", "/api/v2/student/admissions", "create_admission"),
    ("PUT", "/api/v2/student/admissions/{id}", "update_admission"),
    ("DELETE", "/api/v2/student/admissions/{id}", "delete_admission"),
    ("GET", "/api/v2/student/mess", "list_mess"),
    ("POST", "/api/v2/student/mess", "create_mess"),
    ("DELETE", "/api/v2/student/mess/{id}", "delete_mess"),
    ("GET", "/api/v2/student/mess/summary", "mess_summary"),
    ("GET", "/api/v2/student/tuition", "list_tuition"),
    ("POST", "/api/v2/student/tuition", "create_tuition"),
    ("PUT", "/api/v2/student/tuition/{id}", "update_tuition"),
    ("DELETE", "/api/v2/student/tuition/{id}", "delete_tuition"),
    ("GET", "/api/v2/student/tuition/total", "tuition_total"),
    ("GET", "/api/v2/student/attendance", "list_attendance"),
    ("POST", "/api/v2/student/attendance", "create_attendance"),
    ("PUT", "/api/v2/student/attendance/{id}", "update_attendance"),
    ("DELETE", "/api/v2/student/attendance/{id}", "delete_attendance"),
    ("GET", "/api/v2/student/results", "list_results"),
    ("POST", "/api/v2/student/results", "create_result"),
    ("DELETE", "/api/v2/student/results/{id}", "delete_result"),
    ("GET", "/api/v2/student/weak/computed", "weak_computed"),
    ("GET", "/api/v2/student/weak", "list_weak"),
    ("POST", "/api/v2/student/weak", "create_weak"),
    ("DELETE", "/api/v2/student/weak/{id}", "delete_weak"),
    ("GET", "/api/v2/student/goals", "list_goals"),
    ("POST", "/api/v2/student/goals", "create_goal"),
    ("DELETE", "/api/v2/student/goals/{id}", "delete_goal"),
]

# ---------------------------------------------------------------- AI intents

AI_INTENTS = [
    {"name": "student_exam_add", "bn": ["আমার পরীক্ষা", "পরীক্ষা"],
     "en": ["my exam is on", "exam is on", "exam on"], "fn": "ai_exam_add"},
    {"name": "student_citation", "bn": ["সাইটেশন", "উদ্ধৃতি"],
     "en": ["cite this book", "cite", "citation"], "fn": "ai_citation"},
    {"name": "student_attendance", "bn": ["উপস্থিতি", "অ্যাটেনডেন্স"],
     "en": ["attendance", "add attendance"], "fn": "ai_attendance"},
]


def ai_exam_add(conn, user_id, message, lang):
    m = re.search(r"(\d{4}-\d{2}-\d{2})", message)
    if not m:
        return {"intent": "student_exam_add",
                "reply": "পরীক্ষার তারিখ দিন (YYYY-MM-DD), যেমন: my exam is on 2026-12-20 Physics\n"
                         "Give the exam date (YYYY-MM-DD), e.g. my exam is on 2026-12-20 Physics",
                "sources": [], "preview": None}
    exam_date = m.group(1)
    try:
        datetime.strptime(exam_date, "%Y-%m-%d")
    except ValueError:
        return None
    rest = re.sub(r"(?i)my exam is on|exam is on|exam on|আমার পরীক্ষা|পরীক্ষা", "", message)
    rest = rest.replace(exam_date, "").strip(" .,-")
    title = rest[:100] if rest else "Exam"
    return {"intent": "student_exam_add",
            "reply": "এই পরীক্ষাটি যোগ করব? অনুমোদন দিলে যোগ হবে।\nShall I add this exam? It will be added once you approve.",
            "sources": [],
            "preview": {"kind": "student_exam_create", "summary": "Exam: %s on %s" % (title, exam_date),
                        "payload": {"title": title, "subject": title, "exam_date": exam_date}}}


def ai_citation(conn, user_id, message, lang):
    m = re.search(r'"([^"]+)"\s+by\s+(.+?)(?:\s*\((\d{4})\))?\s*$', message, re.I)
    if not m:
        return {"intent": "student_citation",
                "reply": "এভাবে লিখুন: cite \"Book Title\" by Author Name (2020)\n"
                         "Write it like: cite \"Book Title\" by Author Name (2020)",
                "sources": [], "preview": None}
    title, author, year = m.group(1).strip(), m.group(2).strip(), m.group(3)
    if not year:
        return {"intent": "student_citation",
                "reply": "বইটির প্রকাশের বছরটাও দিন, যেমন: cite \"Book Title\" by Author (2020)\n"
                         "Please also give the publication year, e.g. cite \"Book Title\" by Author (2020)",
                "sources": [], "preview": None}
    return {"intent": "student_citation",
            "reply": "এই বইটির APA সাইটেশন বানাব? অনুমোদন দিলে তৈরি হবে।\nShall I format this book as an APA citation? It will be created once you approve.",
            "sources": [],
            "preview": {"kind": "student_citation_create",
                        "summary": "Citation (APA): %s by %s (%s)" % (title, author, year),
                        "payload": {"style": "apa", "author": author, "title": title,
                                    "year": int(year), "publisher": ""}}}


def ai_attendance(conn, user_id, message, lang):
    m = re.search(r"(\d+)\s*/\s*(\d+)", message)
    if not m:
        return {"intent": "student_attendance",
                "reply": "এভাবে লিখুন: attendance Physics 20/24\nWrite it like: attendance Physics 20/24",
                "sources": [], "preview": None}
    attended, total = int(m.group(1)), int(m.group(2))
    if total <= 0 or attended > total:
        return None
    rest = re.sub(r"(?i)attendance|add attendance|উপস্থিতি|অ্যাটেনডেন্স", "", message)
    rest = re.sub(r"\d+\s*/\s*\d+", "", rest).strip(" .,-")
    subject = rest[:100] if rest else "General"
    return {"intent": "student_attendance",
            "reply": "এই উপস্থিতি যোগ করব? অনুমোদন দিলে যোগ হবে।\nShall I add this attendance? It will be added once you approve.",
            "sources": [],
            "preview": {"kind": "student_attendance_add",
                        "summary": "Attendance: %s %d/%d" % (subject, attended, total),
                        "payload": {"subject": subject, "attended": attended, "total_classes": total}}}


def _exec_exam_create(conn, user, payload):
    title = clean_str(payload.get("title"), 200, required=True, name="title")
    subject = clean_str(payload.get("subject"), 100, name="subject")
    exam_date = clean_date(payload.get("exam_date"), "exam_date", required=True)
    cur = conn.execute(
        "INSERT INTO stu_exams (user_id, title, subject, exam_date) VALUES (?, ?, ?, ?)",
        (user["id"], title, subject, exam_date))
    return {"exam_id": cur.lastrowid}


def _exec_citation_create(conn, user, payload):
    style = clean_enum(payload.get("style"), ("apa", "mla", "chicago"), name="style")
    author = clean_str(payload.get("author"), 200, required=True, name="author")
    title = clean_str(payload.get("title"), 500, required=True, name="title")
    year = clean_int(payload.get("year"), "year", minimum=1000, maximum=2100)
    publisher = clean_str(payload.get("publisher"), 200, name="publisher")
    formatted = _format_citation(style, author, title, year, publisher)
    cur = conn.execute(
        "INSERT INTO stu_citations (user_id, style, author, title, year, publisher, formatted) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (user["id"], style, author, title, year, publisher, formatted))
    return {"citation_id": cur.lastrowid, "formatted": formatted}


def _exec_attendance_add(conn, user, payload):
    subject = clean_str(payload.get("subject"), 100, required=True, name="subject")
    total = clean_int(payload.get("total_classes"), "total_classes", minimum=0, maximum=10000)
    attended = clean_int(payload.get("attended"), "attended", minimum=0, maximum=total)
    cur = conn.execute(
        "INSERT INTO stu_attendance (user_id, subject, total_classes, attended) VALUES (?, ?, ?, ?)",
        (user["id"], subject, total, attended))
    return {"attendance_id": cur.lastrowid}


PREVIEW_EXECUTORS = {
    "student_exam_create": _exec_exam_create,
    "student_citation_create": _exec_citation_create,
    "student_attendance_add": _exec_attendance_add,
}

# ---- v3 wiring (routes first so literal paths win over {id} patterns) ----
ROUTES = V3_ROUTES + ROUTES
AI_INTENTS = AI_INTENTS + V3_AI_INTENTS
PREVIEW_EXECUTORS.update(V3_PREVIEW_EXECUTORS)
