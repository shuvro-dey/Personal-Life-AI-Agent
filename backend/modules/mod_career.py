"""Career, Jobs & Small Business. Category 17, features 402, 403, 404, 410, 411, 418, 420, 422.

No job listings are fetched from the internet and no salary/price is ever
invented: the tracker is for jobs the user finds themselves, and the business
records/inventory are entirely user-entered and labelled as such.
All money is BDT (৳). Bilingual BN+EN.
"""
import json
import re
from datetime import date

import db
from modules._common import (
    ok, err, clean_str, clean_int, clean_float, clean_date, clean_enum,
    page_params, own_row, audit_action, row_dicts,
)

META = {
    "slug": "career",
    "title_bn": "ক্যারিয়ার ও ব্যবসা", "title_en": "Career & Business",
    "group_bn": "ক্যারিয়ার", "group_en": "Career",
    "icon": "💼",
    "features": [402, 403, 404, 410, 411, 418, 420, 422,
                 401, 405, 406, 407, 408, 409, 412, 413, 414, 415, 416, 417,
                 419, 421, 423, 424, 425],
}

TABLES = [
    """CREATE TABLE IF NOT EXISTS career_cv (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
        full_name TEXT NOT NULL DEFAULT '',
        title TEXT NOT NULL DEFAULT '',
        email TEXT NOT NULL DEFAULT '',
        phone TEXT NOT NULL DEFAULT '',
        address TEXT NOT NULL DEFAULT '',
        summary TEXT NOT NULL DEFAULT '',
        education TEXT NOT NULL DEFAULT '[]',
        experience TEXT NOT NULL DEFAULT '[]',
        skills TEXT NOT NULL DEFAULT '[]',
        cover_letter TEXT NOT NULL DEFAULT '',
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS career_apps (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        company TEXT NOT NULL,
        role TEXT NOT NULL,
        applied_date TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'applied',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS career_qa (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        question TEXT NOT NULL,
        answer TEXT NOT NULL DEFAULT '',
        category TEXT NOT NULL DEFAULT 'general',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS biz_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        kind TEXT NOT NULL,
        title TEXT NOT NULL,
        amount REAL NOT NULL,
        source TEXT NOT NULL DEFAULT 'other',
        record_date TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS biz_inventory (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        item TEXT NOT NULL,
        stock INTEGER NOT NULL DEFAULT 0,
        buy_price REAL NOT NULL,
        sell_price REAL NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    # --- v3 additions (401, 405-409, 412-417, 419, 421, 423-425) ---
    """CREATE TABLE IF NOT EXISTS career_saved_jobs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        source TEXT NOT NULL DEFAULT 'bdjobs',
        company TEXT NOT NULL, role TEXT NOT NULL,
        deadline TEXT, url TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'saved', notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS career_salary (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        role TEXT NOT NULL, city TEXT NOT NULL DEFAULT '',
        current_pay REAL, min_expected REAL, ideal REAL,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS career_offer_clauses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        salary_id INTEGER NOT NULL REFERENCES career_salary(id) ON DELETE CASCADE,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        clause TEXT NOT NULL, checked INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS career_proposals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        platform TEXT NOT NULL DEFAULT 'upwork',
        client TEXT NOT NULL DEFAULT '', job_title TEXT NOT NULL,
        rate REAL, duration_days INTEGER,
        proposal_text TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'draft',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS career_invoices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        client TEXT NOT NULL, items TEXT NOT NULL DEFAULT '[]',
        total REAL NOT NULL DEFAULT 0,
        due_date TEXT, payment_method TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'unpaid', notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS career_biz_reg (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        business_type TEXT NOT NULL DEFAULT 'proprietorship',
        business_name TEXT NOT NULL, steps TEXT NOT NULL DEFAULT '[]',
        status TEXT NOT NULL DEFAULT 'in_progress', notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS career_licences (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        business_name TEXT NOT NULL, licence_no TEXT NOT NULL DEFAULT '',
        authority TEXT NOT NULL DEFAULT 'city',
        expiry_date TEXT, fee REAL,
        status TEXT NOT NULL DEFAULT 'active', notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS career_vat (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        month TEXT NOT NULL, sales REAL NOT NULL DEFAULT 0,
        vat_collected REAL NOT NULL DEFAULT 0, notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS career_tax (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        year INTEGER NOT NULL, tin TEXT NOT NULL DEFAULT '',
        income REAL, deductions TEXT NOT NULL DEFAULT '[]',
        return_deadline TEXT, status TEXT NOT NULL DEFAULT 'not_filed',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS career_employees (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL, role TEXT NOT NULL DEFAULT '',
        phone TEXT NOT NULL DEFAULT '', joining_date TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS career_attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        employee_id INTEGER NOT NULL REFERENCES career_employees(id) ON DELETE CASCADE,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        att_date TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'present',
        notes TEXT NOT NULL DEFAULT '',
        UNIQUE(employee_id, att_date)
    )""",
    """CREATE TABLE IF NOT EXISTS career_payroll (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        employee_id INTEGER NOT NULL REFERENCES career_employees(id) ON DELETE CASCADE,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        month TEXT NOT NULL, basic REAL NOT NULL DEFAULT 0,
        allowances REAL NOT NULL DEFAULT 0, deductions REAL NOT NULL DEFAULT 0,
        overtime REAL NOT NULL DEFAULT 0, bonus REAL NOT NULL DEFAULT 0,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS career_meetings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL, meeting_date TEXT NOT NULL,
        start_time TEXT NOT NULL DEFAULT '10:00', end_time TEXT NOT NULL DEFAULT '10:30',
        attendees TEXT NOT NULL DEFAULT '', agenda TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '', decisions TEXT NOT NULL DEFAULT '',
        actions TEXT NOT NULL DEFAULT '[]',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS career_emails (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        audience TEXT NOT NULL DEFAULT 'client', lang TEXT NOT NULL DEFAULT 'en',
        subject TEXT NOT NULL DEFAULT '', body TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'draft',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS career_portfolio (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL, skill TEXT NOT NULL DEFAULT '',
        description TEXT NOT NULL DEFAULT '', feedback TEXT NOT NULL DEFAULT '',
        url TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS career_posts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        topic TEXT NOT NULL, draft_text TEXT NOT NULL DEFAULT '',
        post_date TEXT, status TEXT NOT NULL DEFAULT 'draft',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS career_clients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL, phone TEXT NOT NULL DEFAULT '',
        email TEXT NOT NULL DEFAULT '', company TEXT NOT NULL DEFAULT '',
        preferences TEXT NOT NULL DEFAULT '', last_contact TEXT,
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS career_client_interactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        client_id INTEGER NOT NULL REFERENCES career_clients(id) ON DELETE CASCADE,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        kind TEXT NOT NULL DEFAULT 'call', note TEXT NOT NULL DEFAULT '',
        contact_date TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS career_tenders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL, organisation TEXT NOT NULL DEFAULT '',
        deadline TEXT, documents TEXT NOT NULL DEFAULT '[]',
        status TEXT NOT NULL DEFAULT 'tracking', result TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS career_roadmaps (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        target_role TEXT NOT NULL, current_level TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS career_roadmap_steps (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        roadmap_id INTEGER NOT NULL REFERENCES career_roadmaps(id) ON DELETE CASCADE,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        skill TEXT NOT NULL, resource TEXT NOT NULL DEFAULT '',
        done INTEGER NOT NULL DEFAULT 0, certificate TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS career_leave_allowance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        year INTEGER NOT NULL, leave_type TEXT NOT NULL DEFAULT 'annual',
        total_days REAL NOT NULL DEFAULT 0,
        UNIQUE(user_id, year, leave_type)
    )""",
    """CREATE TABLE IF NOT EXISTS career_leave_requests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        leave_type TEXT NOT NULL DEFAULT 'annual',
        start_date TEXT NOT NULL, end_date TEXT NOT NULL,
        days REAL NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'pending',
        reason TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS career_office_docs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        doc_type TEXT NOT NULL DEFAULT 'leave_application',
        title TEXT NOT NULL, fields TEXT NOT NULL DEFAULT '{}',
        body TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'draft',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]

ROUTES = [
    # --- v3 additions (specific routes first) ---
    ("GET", "/api/v2/career/saved-jobs", "list_saved_jobs"),
    ("POST", "/api/v2/career/saved-jobs", "create_saved_job"),
    ("PUT", "/api/v2/career/saved-jobs/{id}", "update_saved_job"),
    ("DELETE", "/api/v2/career/saved-jobs/{id}", "delete_saved_job"),
    ("POST", "/api/v2/career/saved-jobs/{id}/remind", "remind_saved_job"),
    ("GET", "/api/v2/career/salary", "list_salary"),
    ("POST", "/api/v2/career/salary", "create_salary"),
    ("GET", "/api/v2/career/salary/{id}/script", "salary_script"),
    ("POST", "/api/v2/career/salary/{id}/clauses", "add_offer_clause"),
    ("POST", "/api/v2/career/salary/{id}/clauses/{clause_id}/toggle", "toggle_offer_clause"),
    ("DELETE", "/api/v2/career/salary/{id}", "delete_salary"),
    ("GET", "/api/v2/career/proposals", "list_proposals"),
    ("POST", "/api/v2/career/proposals", "create_proposal"),
    ("PUT", "/api/v2/career/proposals/{id}", "update_proposal"),
    ("DELETE", "/api/v2/career/proposals/{id}", "delete_proposal"),
    ("GET", "/api/v2/career/invoices/summary", "invoices_summary"),
    ("GET", "/api/v2/career/invoices", "list_invoices"),
    ("POST", "/api/v2/career/invoices", "create_invoice"),
    ("PUT", "/api/v2/career/invoices/{id}", "update_invoice"),
    ("DELETE", "/api/v2/career/invoices/{id}", "delete_invoice"),
    ("GET", "/api/v2/career/invoices/{id}/followup", "invoice_followup"),
    ("GET", "/api/v2/career/biz-reg", "list_biz_reg"),
    ("POST", "/api/v2/career/biz-reg", "create_biz_reg"),
    ("POST", "/api/v2/career/biz-reg/{id}/steps/{step_idx}/toggle", "toggle_biz_reg_step"),
    ("DELETE", "/api/v2/career/biz-reg/{id}", "delete_biz_reg"),
    ("GET", "/api/v2/career/licences", "list_licences"),
    ("POST", "/api/v2/career/licences", "create_licence"),
    ("PUT", "/api/v2/career/licences/{id}", "update_licence"),
    ("DELETE", "/api/v2/career/licences/{id}", "delete_licence"),
    ("POST", "/api/v2/career/licences/{id}/remind", "remind_licence"),
    ("GET", "/api/v2/career/vat", "list_vat"),
    ("POST", "/api/v2/career/vat", "create_vat"),
    ("GET", "/api/v2/career/tax", "list_tax"),
    ("POST", "/api/v2/career/tax", "create_tax"),
    ("PUT", "/api/v2/career/tax/{id}", "update_tax"),
    ("DELETE", "/api/v2/career/tax/{id}", "delete_tax"),
    ("GET", "/api/v2/career/employees", "list_employees"),
    ("POST", "/api/v2/career/employees", "create_employee"),
    ("DELETE", "/api/v2/career/employees/{id}", "delete_employee"),
    ("GET", "/api/v2/career/attendance/summary", "attendance_summary"),
    ("POST", "/api/v2/career/attendance", "mark_attendance"),
    ("GET", "/api/v2/career/attendance", "list_attendance"),
    ("GET", "/api/v2/career/payroll/report", "payroll_report"),
    ("GET", "/api/v2/career/payroll", "list_payroll"),
    ("POST", "/api/v2/career/payroll", "create_payroll"),
    ("GET", "/api/v2/career/payroll/{id}/payslip", "payslip"),
    ("DELETE", "/api/v2/career/payroll/{id}", "delete_payroll"),
    ("GET", "/api/v2/career/meetings", "list_career_meetings"),
    ("POST", "/api/v2/career/meetings", "create_career_meeting"),
    ("PUT", "/api/v2/career/meetings/{id}", "update_career_meeting"),
    ("DELETE", "/api/v2/career/meetings/{id}", "delete_career_meeting"),
    ("POST", "/api/v2/career/meetings/{id}/remind", "remind_career_meeting"),
    ("POST", "/api/v2/career/emails/generate", "generate_email"),
    ("GET", "/api/v2/career/emails", "list_emails"),
    ("POST", "/api/v2/career/emails", "create_email"),
    ("DELETE", "/api/v2/career/emails/{id}", "delete_email"),
    ("GET", "/api/v2/career/portfolio", "list_portfolio"),
    ("POST", "/api/v2/career/portfolio", "create_portfolio"),
    ("DELETE", "/api/v2/career/portfolio/{id}", "delete_portfolio"),
    ("GET", "/api/v2/career/posts/plan", "posts_plan"),
    ("POST", "/api/v2/career/linkedin/generate", "linkedin_generate"),
    ("GET", "/api/v2/career/linkedin/trending", "linkedin_trending"),
    ("GET", "/api/v2/career/posts", "list_posts"),
    ("POST", "/api/v2/career/posts", "create_post"),
    ("PUT", "/api/v2/career/posts/{id}", "update_post"),
    ("DELETE", "/api/v2/career/posts/{id}", "delete_post"),
    ("GET", "/api/v2/career/clients", "list_career_clients"),
    ("POST", "/api/v2/career/clients", "create_career_client"),
    ("PUT", "/api/v2/career/clients/{id}", "update_career_client"),
    ("DELETE", "/api/v2/career/clients/{id}", "delete_career_client"),
    ("POST", "/api/v2/career/clients/{id}/interactions", "add_interaction"),
    ("GET", "/api/v2/career/clients/{id}/interactions", "list_interactions"),
    ("POST", "/api/v2/career/clients/{id}/followup", "followup_client"),
    ("GET", "/api/v2/career/tenders", "list_tenders"),
    ("POST", "/api/v2/career/tenders", "create_tender"),
    ("PUT", "/api/v2/career/tenders/{id}", "update_tender"),
    ("DELETE", "/api/v2/career/tenders/{id}", "delete_tender"),
    ("POST", "/api/v2/career/tenders/{id}/remind", "remind_tender"),
    ("GET", "/api/v2/career/roadmaps", "list_career_roadmaps"),
    ("POST", "/api/v2/career/roadmaps", "create_career_roadmap"),
    ("DELETE", "/api/v2/career/roadmaps/{id}", "delete_career_roadmap"),
    ("POST", "/api/v2/career/roadmaps/{id}/steps", "add_career_roadmap_step"),
    ("POST", "/api/v2/career/roadmaps/{id}/steps/{step_id}/toggle", "toggle_career_roadmap_step"),
    ("GET", "/api/v2/career/leave/balance", "leave_balance"),
    ("GET", "/api/v2/career/leave", "list_leave_requests"),
    ("POST", "/api/v2/career/leave", "create_leave_request"),
    ("PUT", "/api/v2/career/leave/{id}", "update_leave_request"),
    ("DELETE", "/api/v2/career/leave/{id}", "delete_leave_request"),
    ("POST", "/api/v2/career/leave/allowance", "set_leave_allowance"),
    ("GET", "/api/v2/career/office-docs", "list_office_docs"),
    ("POST", "/api/v2/career/office-docs", "create_office_doc"),
    ("GET", "/api/v2/career/office-docs/{id}", "get_office_doc"),
    ("DELETE", "/api/v2/career/office-docs/{id}", "delete_office_doc"),
    ("GET", "/api/v2/career/cv", "get_cv"),
    ("PUT", "/api/v2/career/cv", "save_cv"),
    ("GET", "/api/v2/career/applications", "list_apps"),
    ("POST", "/api/v2/career/applications", "create_app"),
    ("GET", "/api/v2/career/applications/{id}", "get_app"),
    ("PUT", "/api/v2/career/applications/{id}", "update_app"),
    ("DELETE", "/api/v2/career/applications/{id}", "delete_app"),
    ("GET", "/api/v2/career/qa", "list_qa"),
    ("POST", "/api/v2/career/qa", "create_qa"),
    ("PUT", "/api/v2/career/qa/{id}", "update_qa"),
    ("DELETE", "/api/v2/career/qa/{id}", "delete_qa"),
    ("GET", "/api/v2/career/business/records", "list_biz_records"),
    ("POST", "/api/v2/career/business/records", "create_biz_record"),
    ("DELETE", "/api/v2/career/business/records/{id}", "delete_biz_record"),
    ("GET", "/api/v2/career/business/inventory", "list_inventory"),
    ("POST", "/api/v2/career/business/inventory", "create_inventory"),
    ("PUT", "/api/v2/career/business/inventory/{id}", "update_inventory"),
    ("DELETE", "/api/v2/career/business/inventory/{id}", "delete_inventory"),
    ("GET", "/api/v2/career/business/report", "biz_report"),
]

APP_STATUSES = ["applied", "interview", "offer", "rejected"]
QA_CATEGORIES = ["general", "technical", "hr", "salary", "other"]
BIZ_KINDS = ["income", "expense"]
BIZ_SOURCES = ["shop", "gig", "online", "service", "other"]
MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")

# Local curated general interview questions (no external source, no invented
# job-specific content). Shown as "curated" — the user's own Q&A are separate.
CURATED_QA = [
    {"q_bn": "নিজের সম্পর্কে বলুন।", "q_en": "Tell me about yourself.",
     "tip_bn": "শিক্ষা, অভিজ্ঞতা ও এই পদের সঙ্গে মিল — সংক্ষেপে, ১–২ মিনিটে।",
     "tip_en": "Education, experience and fit for this role — briefly, in 1–2 minutes."},
    {"q_bn": "আপনার সবচেয়ে বড় শক্তি কী?", "q_en": "What is your greatest strength?",
     "tip_bn": "একটি শক্তি + তার বাস্তব উদাহরণ দিন।",
     "tip_en": "One strength plus a real example of it."},
    {"q_bn": "আপনার দুর্বলতা কী?", "q_en": "What is your weakness?",
     "tip_bn": "সত্যিকারের দুর্বলতা বলুন, আর কীভাবে উন্নতি করছেন তাও বলুন।",
     "tip_en": "Name a real weakness and how you are improving it."},
    {"q_bn": "কেন এই কোম্পানিতে কাজ করতে চান?", "q_en": "Why do you want to work here?",
     "tip_bn": "কোম্পানির কাজ সম্পর্কে আপনি যা জানেন, তার সঙ্গে নিজের আগ্রহ মেলান।",
     "tip_en": "Match what you know about the company with your own interest."},
    {"q_bn": "৫ বছর পর নিজেকে কোথায় দেখতে চান?", "q_en": "Where do you see yourself in 5 years?",
     "tip_bn": "এই পদ থেকে শিখে বড় দায়িত্ব নেওয়ার পরিকল্পনা বলুন।",
     "tip_en": "Describe growing from this role into bigger responsibility."},
    {"q_bn": "চাপের মধ্যে কীভাবে কাজ করেন?", "q_en": "How do you handle pressure?",
     "tip_bn": "চাপের সময়ের একটি বাস্তব ঘটনা ও তার ফলাফল বলুন।",
     "tip_en": "Give a real example from a pressured time and its outcome."},
    {"q_bn": "দলের সঙ্গে মতবিরোধ হলে কী করেন?", "q_en": "How do you handle disagreement in a team?",
     "tip_bn": "শোনা, আলোচনা ও সমঝোতার উদাহরণ দিন।",
     "tip_en": "Give an example of listening, discussing and reaching agreement."},
    {"q_bn": "আপনার বেতন প্রত্যাশা কত?", "q_en": "What are your salary expectations?",
     "tip_bn": "বাজারের ধারণা থাকলে রেঞ্জ বলুন; নিজের অভিজ্ঞতার ভিত্তিতে যুক্তি দিন।",
     "tip_en": "Give a range if you know the market, with reasons from your experience."},
    {"q_bn": "কেন এই চাকরি ছাড়তে চান / ছেড়েছেন?", "q_en": "Why are you leaving / did you leave your last job?",
     "tip_bn": "আগের প্রতিষ্ঠান সম্পর্কে খারাপ কিছু না বলে শেখা ও নতুন সুযোগের কথা বলুন।",
     "tip_en": "Avoid badmouthing the last employer; talk about learning and new opportunity."},
    {"q_bn": "আমাদের কাছে আপনার কোনো প্রশ্ন আছে?", "q_en": "Do you have any questions for us?",
     "tip_bn": "কাজ, দল ও শেখার সুযোগ নিয়ে ২–৩টি প্রশ্ন আগে থেকে তৈরি রাখুন।",
     "tip_en": "Prepare 2–3 questions in advance about the work, team and learning."},
]


def _t(bn, en, lang):
    return bn if lang == "bn" else en


def _money(v, name="amount"):
    return clean_float(v, name=name, minimum=0.01, maximum=1e9)


def _row_id(params, key="id"):
    try:
        return int(params[key])
    except (KeyError, TypeError, ValueError):
        raise ValueError("invalid id")


def _list_field(body, key, max_items=50, max_len=500):
    """JSON list of strings, or newline-separated text. Returns JSON string."""
    v = body.get(key)
    if v is None:
        return None
    if isinstance(v, str):
        items = [s.strip() for s in v.splitlines() if s.strip()]
    elif isinstance(v, list):
        items = [clean_str(s, max_len, name=key) for s in v]
    else:
        raise ValueError("%s must be text or a list" % key)
    if len(items) > max_items:
        raise ValueError("%s has too many entries" % key)
    for s in items:
        if len(s) > max_len:
            raise ValueError("%s entry is too long" % key)
    return json.dumps(items, ensure_ascii=False)


def _cv_dict(row):
    d = dict(row)
    for k in ("education", "experience", "skills"):
        try:
            d[k] = json.loads(d.get(k) or "[]")
        except ValueError:
            d[k] = []
    return d


# ---------- CV builder (402) + cover letter (403) ----------

def get_cv(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = conn.execute("SELECT * FROM career_cv WHERE user_id=?", (user["id"],)).fetchone()
        if row is None:
            return ok({"item": None})
        return ok({"item": _cv_dict(row)})
    finally:
        conn.close()


_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _valid_email(email):
    # One @, a non-empty local part, and a dotted domain — the old
    # check ("@" in email) accepted "a@b@c" and "a@b@c.com@" (402/403/421).
    return bool(_EMAIL_RE.match(email))


def save_cv(h, user, body, query, params):
    full_name = clean_str(body.get("full_name"), 200, name="full_name")
    title = clean_str(body.get("title"), 200, name="title")
    email = clean_str(body.get("email"), 200, name="email")
    if email and not _valid_email(email):
        raise ValueError("email is not valid")
    phone = clean_str(body.get("phone"), 50, name="phone")
    address = clean_str(body.get("address"), 500, name="address")
    summary = clean_str(body.get("summary"), 3000, name="summary")
    cover_letter = clean_str(body.get("cover_letter"), 5000, name="cover_letter")
    education = _list_field(body, "education")
    experience = _list_field(body, "experience")
    skills = _list_field(body, "skills")
    conn = db.get_conn()
    try:
        row = conn.execute("SELECT * FROM career_cv WHERE user_id=?", (user["id"],)).fetchone()
        if row is None:
            cur = conn.execute(
                "INSERT INTO career_cv (user_id, full_name, title, email, phone, address, "
                "summary, education, experience, skills, cover_letter) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (user["id"], full_name, title, email, phone, address, summary,
                 education or "[]", experience or "[]", skills or "[]", cover_letter))
            rid = cur.lastrowid
        else:
            rid = row["id"]
            conn.execute(
                "UPDATE career_cv SET full_name=?, title=?, email=?, phone=?, address=?, "
                "summary=?, education=?, experience=?, skills=?, cover_letter=?, "
                "updated_at=datetime('now') WHERE id=?",
                (full_name, title, email, phone, address, summary,
                 education if education is not None else row["education"],
                 experience if experience is not None else row["experience"],
                 skills if skills is not None else row["skills"],
                 cover_letter, rid))
        audit_action(conn, user["id"], "career_cv_save", full_name or "CV")
        conn.commit()
        r = conn.execute("SELECT * FROM career_cv WHERE id=?", (rid,)).fetchone()
        return ok({"item": _cv_dict(r)})
    finally:
        conn.close()


# ---------- job application tracker (420) ----------

def list_apps(h, user, body, query, params):
    limit, offset = page_params(query)
    status = (query.get("status") or [""])[0]
    conn = db.get_conn()
    try:
        if status in APP_STATUSES:
            rows = conn.execute(
                "SELECT * FROM career_apps WHERE user_id=? AND status=? "
                "ORDER BY applied_date DESC, id DESC LIMIT ? OFFSET ?",
                (user["id"], status, limit, offset)).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM career_apps WHERE user_id=? "
                "ORDER BY applied_date DESC, id DESC LIMIT ? OFFSET ?",
                (user["id"], limit, offset)).fetchall()
        counts = conn.execute(
            "SELECT status, COUNT(*) AS n FROM career_apps WHERE user_id=? GROUP BY status",
            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows),
                   "counts": {r["status"]: r["n"] for r in counts}})
    finally:
        conn.close()


def create_app(h, user, body, query, params):
    company = clean_str(body.get("company"), 200, required=True, name="company")
    role = clean_str(body.get("role"), 200, required=True, name="role")
    applied = clean_date(body.get("applied_date"), name="applied_date") or date.today().isoformat()
    status = clean_enum(body.get("status"), APP_STATUSES, name="status", default="applied")
    notes = clean_str(body.get("notes"), 2000, name="notes")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO career_apps (user_id, company, role, applied_date, status, notes) "
            "VALUES (?, ?, ?, ?, ?, ?)", (user["id"], company, role, applied, status, notes))
        conn.commit()
        row = conn.execute("SELECT * FROM career_apps WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, status=201)
    finally:
        conn.close()


def get_app(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"item": own_row(conn, "career_apps", _row_id(params), user["id"])})
    finally:
        conn.close()


def update_app(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = own_row(conn, "career_apps", _row_id(params), user["id"])
        company = clean_str(body.get("company"), 200, name="company") or row["company"]
        role = clean_str(body.get("role"), 200, name="role") or row["role"]
        applied = clean_date(body.get("applied_date"), name="applied_date") if "applied_date" in body else row["applied_date"]
        status = clean_enum(body.get("status"), APP_STATUSES, name="status", default=row["status"])
        notes = clean_str(body.get("notes"), 2000, name="notes") if "notes" in body else row["notes"]
        conn.execute(
            "UPDATE career_apps SET company=?, role=?, applied_date=?, status=?, notes=? WHERE id=?",
            (company, role, applied, status, notes, row["id"]))
        conn.commit()
        r = conn.execute("SELECT * FROM career_apps WHERE id=?", (row["id"],)).fetchone()
        return ok({"item": dict(r)})
    finally:
        conn.close()


def delete_app(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = own_row(conn, "career_apps", _row_id(params), user["id"])
        conn.execute("DELETE FROM career_apps WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------- interview prep Q&A bank (404) ----------

def list_qa(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM career_qa WHERE user_id=? ORDER BY id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        items = row_dicts(rows)
        for it in items:
            it["curated"] = False
        return ok({"items": items, "curated": CURATED_QA})
    finally:
        conn.close()


def create_qa(h, user, body, query, params):
    question = clean_str(body.get("question"), 1000, required=True, name="question")
    answer = clean_str(body.get("answer"), 5000, name="answer")
    category = clean_enum(body.get("category"), QA_CATEGORIES, name="category", default="general")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO career_qa (user_id, question, answer, category) VALUES (?, ?, ?, ?)",
            (user["id"], question, answer, category))
        conn.commit()
        row = conn.execute("SELECT * FROM career_qa WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, status=201)
    finally:
        conn.close()


def update_qa(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = own_row(conn, "career_qa", _row_id(params), user["id"])
        question = clean_str(body.get("question"), 1000, name="question") or row["question"]
        answer = clean_str(body.get("answer"), 5000, name="answer") if "answer" in body else row["answer"]
        category = clean_enum(body.get("category"), QA_CATEGORIES, name="category", default=row["category"])
        conn.execute("UPDATE career_qa SET question=?, answer=?, category=? WHERE id=?",
                     (question, answer, category, row["id"]))
        conn.commit()
        r = conn.execute("SELECT * FROM career_qa WHERE id=?", (row["id"],)).fetchone()
        return ok({"item": dict(r)})
    finally:
        conn.close()


def delete_qa(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = own_row(conn, "career_qa", _row_id(params), user["id"])
        conn.execute("DELETE FROM career_qa WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------- small business: daily accounting (410, 418) + report (422) ----------

def list_biz_records(h, user, body, query, params):
    limit, offset = page_params(query)
    kind = (query.get("kind") or [""])[0]
    # (418) The source filter was ignored — ?kind=income&source=gig
    # returned shop income too. Filter by source when it is a known one.
    source = (query.get("source") or [""])[0]
    conn = db.get_conn()
    try:
        wh = ["user_id=?"]
        args = [user["id"]]
        if kind in BIZ_KINDS:
            wh.append("kind=?")
            args.append(kind)
        if source in BIZ_SOURCES:
            wh.append("source=?")
            args.append(source)
        rows = conn.execute(
            "SELECT * FROM biz_records WHERE " + " AND ".join(wh) +
            " ORDER BY record_date DESC, id DESC LIMIT ? OFFSET ?",
            tuple(args) + (limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_biz_record(h, user, body, query, params):
    kind = clean_enum(body.get("kind"), BIZ_KINDS, name="kind")
    title = clean_str(body.get("title"), 200, required=True, name="title")
    amount = _money(body.get("amount"))
    source = clean_enum(body.get("source"), BIZ_SOURCES, name="source", default="other")
    record_date = clean_date(body.get("record_date"), name="record_date") or date.today().isoformat()
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO biz_records (user_id, kind, title, amount, source, record_date) "
            "VALUES (?, ?, ?, ?, ?, ?)", (user["id"], kind, title, amount, source, record_date))
        conn.commit()
        row = conn.execute("SELECT * FROM biz_records WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, status=201)
    finally:
        conn.close()


def delete_biz_record(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = own_row(conn, "biz_records", _row_id(params), user["id"])
        conn.execute("DELETE FROM biz_records WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def biz_report(h, user, body, query, params):
    month = (query.get("month") or [""])[0] or date.today().strftime("%Y-%m")
    if not MONTH_RE.match(month):
        raise ValueError("month must be YYYY-MM")
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT kind, source, COALESCE(SUM(amount),0) AS total FROM biz_records "
            "WHERE user_id=? AND strftime('%Y-%m', record_date)=? GROUP BY kind, source",
            (user["id"], month)).fetchall()
        income = sum(r["total"] for r in rows if r["kind"] == "income")
        expense = sum(r["total"] for r in rows if r["kind"] == "expense")
        low = conn.execute(
            "SELECT * FROM biz_inventory WHERE user_id=? AND stock<=5 ORDER BY stock ASC",
            (user["id"],)).fetchall()
        return ok({"month": month, "income_total": round(income, 2),
                   "expense_total": round(expense, 2),
                   "profit": round(income - expense, 2),
                   "by_kind_source": [{"kind": r["kind"], "source": r["source"], "total": r["total"]} for r in rows],
                   "low_stock": row_dicts(low)})
    finally:
        conn.close()


# ---------- inventory (411) ----------

def _inv_dict(row):
    d = dict(row)
    d["stock_value_buy"] = round(d["stock"] * d["buy_price"], 2)
    d["stock_value_sell"] = round(d["stock"] * d["sell_price"], 2)
    return d


def list_inventory(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM biz_inventory WHERE user_id=? ORDER BY item LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": [_inv_dict(r) for r in rows]})
    finally:
        conn.close()


def create_inventory(h, user, body, query, params):
    item = clean_str(body.get("item"), 200, required=True, name="item")
    stock = clean_int(body.get("stock"), name="stock", minimum=0, maximum=100000000)
    buy = _money(body.get("buy_price"), "buy_price")
    sell = _money(body.get("sell_price"), "sell_price")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO biz_inventory (user_id, item, stock, buy_price, sell_price) "
            "VALUES (?, ?, ?, ?, ?)", (user["id"], item, stock, buy, sell))
        conn.commit()
        row = conn.execute("SELECT * FROM biz_inventory WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": _inv_dict(row)}, status=201)
    finally:
        conn.close()


def update_inventory(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = own_row(conn, "biz_inventory", _row_id(params), user["id"])
        item = clean_str(body.get("item"), 200, name="item") or row["item"]
        stock = clean_int(body.get("stock"), name="stock", minimum=0, maximum=100000000) if body.get("stock") is not None else row["stock"]
        buy = _money(body.get("buy_price"), "buy_price") if body.get("buy_price") is not None else row["buy_price"]
        sell = _money(body.get("sell_price"), "sell_price") if body.get("sell_price") is not None else row["sell_price"]
        conn.execute(
            "UPDATE biz_inventory SET item=?, stock=?, buy_price=?, sell_price=? WHERE id=?",
            (item, stock, buy, sell, row["id"]))
        conn.commit()
        r = conn.execute("SELECT * FROM biz_inventory WHERE id=?", (row["id"],)).fetchone()
        return ok({"item": _inv_dict(r)})
    finally:
        conn.close()


def delete_inventory(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = own_row(conn, "biz_inventory", _row_id(params), user["id"])
        conn.execute("DELETE FROM biz_inventory WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------- AI intents ----------

AI_INTENTS = [
    {"name": "career_application_add", "bn": ["চাকরির আবেদন", "আবেদন যোগ"],
     "en": ["add a job application", "job application", "applied for a job", "applied for"],
     "fn": "ai_application_add"},
    {"name": "career_job_save", "bn": ["চাকরি সংরক্ষণ", "চাকরি সেভ"],
     "en": ["save a job", "save job"], "fn": "ai_job_save"},
    {"name": "career_invoice_add", "bn": ["ইনভয়েস বানাও", "ইনভয়েস তৈরি"],
     "en": ["make an invoice", "create an invoice", "invoice for"], "fn": "ai_invoice_add"},
]


def ai_application_add(conn, user_id, message, lang):
    # (396) A status update ("I received my government job
    # application") is not a new application — yield so the dispatcher
    # reaches govt_doc_status instead of asking "which role/company?".
    low = (message or "").lower()
    if any(p in low for p in ("received my", "i received", "i got my", "got my")) \
            or "পেয়েছি" in (message or ""):
        return None
    # "applied for <role> at <company>" / "<role> at <company>"
    msg = message.strip()
    msg = re.sub(r"(?i)^(i\s+)?applied\s+for\s+", "", msg)
    msg = re.sub(r"(?i)^(add\s+a\s+job\s+application|job\s+application)\s*[:\-]?\s*", "", msg)
    m = re.search(r"(.+?)\s+(?:at|@)\s+(.+)", msg, flags=re.I)
    role = company = None
    if m:
        role = re.sub(r"\s+", " ", m.group(1)).strip(" -:।")
        company = re.sub(r"\s+", " ", m.group(2)).strip(" -:।")
        company = re.sub(r"(?i)\b(today|yesterday)\b.*$", "", company).strip()
    if not role or not company:
        return {"intent": "career_application_add",
                "reply": _t("কোন পদে, কোন কোম্পানিতে আবেদন করেছেন? যেমন: 'Junior Developer পদে ABC Company-তে আবেদন করেছি'।",
                            "Which role, at which company? For example: 'Applied for Junior Developer at ABC Company'.",
                            lang),
                "sources": [], "preview": None}
    today = date.today().isoformat()
    summary = _t("চাকরির আবেদন যোগ: %s — %s (%s)" % (role, company, today),
                 "Add job application: %s — %s (%s)" % (role, company, today), lang)
    return {"intent": "career_application_add",
            "reply": _t("এই আবেদনটা ট্র্যাকারে যোগ করব?\n💼 %s — %s\nঅনুমতি দিলে যোগ করব।" % (role, company),
                        "Shall I add this application to your tracker?\n💼 %s — %s\nI'll add it once you approve." % (role, company), lang),
            "sources": [],
            "preview": {"kind": "career_application_add", "summary": summary,
                        "payload": {"company": company[:200], "role": role[:200],
                                    "applied_date": today, "status": "applied", "notes": ""}}}


def execute_career_application_add(conn, user, payload):
    company = clean_str(payload.get("company"), 200, required=True, name="company")
    role = clean_str(payload.get("role"), 200, required=True, name="role")
    applied = clean_date(payload.get("applied_date"), name="applied_date") or date.today().isoformat()
    status = clean_enum(payload.get("status"), APP_STATUSES, name="status", default="applied")
    notes = clean_str(payload.get("notes"), 2000, name="notes")
    cur = conn.execute(
        "INSERT INTO career_apps (user_id, company, role, applied_date, status, notes) "
        "VALUES (?, ?, ?, ?, ?, ?)", (user["id"], company, role, applied, status, notes))
    audit_action(conn, user["id"], "career_application_add", "%s — %s" % (company, role))
    conn.commit()
    row = conn.execute("SELECT * FROM career_apps WHERE id=?", (cur.lastrowid,)).fetchone()
    return {"application": dict(row)}


PREVIEW_EXECUTORS = {"career_application_add": execute_career_application_add}


# ================= v3 additions =================
# Features 401, 405-409, 412-417, 419, 421, 423-425. Honesty rules:
# - NO live job board, tender portal or LinkedIn access: the tracker
#   is for jobs/tenders the user finds themselves; live search is
#   labelled Phase 3 in the UI/report, never faked.
# - NO salary market rates, tax rates, fees or deadlines are invented:
#   every money figure and date is user-entered and labelled so.
#   Payroll/VAT/tax totals are plain arithmetic on the user's figures.
from datetime import date as _date, datetime as _dt, timedelta as _td

from modules._common import schedule_job as _schedule_job

JOB_SOURCES = ("bdjobs", "linkedin", "other")
JOB_STATUSES = ("saved", "applied", "interview", "rejected")
PROPOSAL_PLATFORMS = ("upwork", "fiverr", "direct", "other")
PROPOSAL_STATUSES = ("draft", "sent", "accepted", "rejected")
INVOICE_STATUSES = ("unpaid", "partial", "paid", "overdue")
INVOICE_METHODS = ("bkash", "nagad", "bank", "paypal", "cash", "other")
BIZ_TYPES = ("proprietorship", "partnership", "company", "other")
BIZ_REG_STATUSES = ("in_progress", "submitted", "registered")
LICENCE_AUTHORITIES = ("city", "union", "other")
TAX_STATUSES = ("not_filed", "filed", "paid")
ATT_STATUSES = ("present", "absent", "late", "leave")
EMAIL_AUDIENCES = ("client", "boss", "colleague", "other")
POST_STATUSES = ("draft", "scheduled", "posted")
TENDER_STATUSES = ("tracking", "applied", "won", "lost")
LEAVE_TYPES_C = ("annual", "sick", "emergency", "other")
LEAVE_REQ_STATUSES = ("pending", "approved", "rejected", "taken")
OFFICE_DOC_TYPES = ("leave_application", "experience_certificate", "noc",
                    "resignation", "joining_letter")


def _jl3(s, default=None):
    try:
        v = json.loads(s or "")
        return v if v is not None else (default if default is not None else [])
    except (ValueError, TypeError):
        return default if default is not None else []


def _jd3(v):
    return json.dumps(v, ensure_ascii=False)


def _own_c(conn, table, user_id, params, key="id"):
    return own_row(conn, table, _row_id(params, key), user_id)


def _ins_c(conn, table, data):
    cols = ", ".join(data.keys())
    cur = conn.execute("INSERT INTO %s (%s) VALUES (%s)" % (table, cols, ", ".join("?" * len(data))),
                       tuple(data.values()))
    return cur.lastrowid


def _get_c(conn, table, rid):
    return dict(conn.execute("SELECT * FROM %s WHERE id=?" % table, (rid,)).fetchone())


def _upd_c(conn, table, rid, fields):
    sets = ", ".join("%s=?" % k for k in fields)
    conn.execute("UPDATE %s SET %s WHERE id=?" % (table, sets), (*fields.values(), rid))


def _opt_money(body, key):
    v = body.get(key)
    if v in (None, ""):
        return None
    return clean_float(v, key, minimum=0, maximum=1e12)


def _remind_c(conn, user_id, title, due_at):
    conn.execute("INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
                 (user_id, title, due_at))
    audit_action(conn, user_id, "career_scheduled_reminder", title[:200])


def _str_list_c(body, key, max_n=20, max_len=200):
    v = body.get(key)
    if v is None:
        return []
    if isinstance(v, str):
        return [s.strip() for s in v.splitlines() if s.strip()][:max_n]
    if isinstance(v, list):
        return [clean_str(s, max_len, name=key) for s in v[:max_n]]
    raise ValueError("%s must be text or a list" % key)


# ---------------- 401 saved jobs (user-found jobs only) ----------------

def list_saved_jobs(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM career_saved_jobs WHERE user_id=? ORDER BY deadline IS NULL, deadline, id DESC",
                            (user["id"],)).fetchall()
        # match score: overlap between the job's role text and the skills
        # on the user's own CV (local, no job board involved).
        cv = conn.execute("SELECT skills FROM career_cv WHERE user_id=?", (user["id"],)).fetchone()
        skills = []
        if cv:
            try:
                skills = [s.lower() for s in json.loads(cv["skills"] or "[]")]
            except ValueError:
                skills = []
        out = []
        for r in rows:
            d = dict(r)
            text = (r["role"] + " " + r["company"]).lower()
            matched = [s for s in skills if s and s in text]
            d["match_skills"] = matched
            d["match_score"] = len(matched)
            out.append(d)
        return ok({"items": out,
                   "note_bn": "চাকরির বিজ্ঞাপন এখানে খোঁজা হয় না — আপনি নিজে খুঁজে পাওয়া চাকরি সংরক্ষণ করুন।",
                   "note_en": "No job listings are searched here — save jobs you find yourself."})
    finally:
        conn.close()


def create_saved_job(h, user, body, query, params):
    source = clean_enum(body.get("source"), JOB_SOURCES, "source", default="bdjobs")
    company = clean_str(body.get("company"), 200, required=True, name="company")
    role = clean_str(body.get("role"), 200, required=True, name="role")
    deadline = clean_date(body.get("deadline"), "deadline")
    url = clean_str(body.get("url"), 500, name="url")
    status = clean_enum(body.get("status"), JOB_STATUSES, "status", default="saved")
    notes = clean_str(body.get("notes"), 1000, name="notes")
    conn = db.get_conn()
    try:
        rid = _ins_c(conn, "career_saved_jobs",
                     {"user_id": user["id"], "source": source, "company": company,
                      "role": role, "deadline": deadline, "url": url,
                      "status": status, "notes": notes})
        conn.commit()
        return ok({"item": _get_c(conn, "career_saved_jobs", rid)}, 201)
    finally:
        conn.close()


def update_saved_job(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_saved_jobs", user["id"], params)
        fields = {}
        if body.get("status") is not None:
            fields["status"] = clean_enum(body.get("status"), JOB_STATUSES, "status")
        if body.get("deadline") is not None:
            fields["deadline"] = clean_date(body.get("deadline"), "deadline")
        if body.get("notes") is not None:
            fields["notes"] = clean_str(body.get("notes"), 1000, name="notes")
        if fields:
            _upd_c(conn, "career_saved_jobs", row["id"], fields)
            conn.commit()
        return ok({"item": _get_c(conn, "career_saved_jobs", row["id"])})
    finally:
        conn.close()


def delete_saved_job(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_saved_jobs", user["id"], params)
        conn.execute("DELETE FROM career_saved_jobs WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def remind_saved_job(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_saved_jobs", user["id"], params)
        if not row["deadline"]:
            raise ValueError("set an application deadline first")
        run_date = _dt.strptime(row["deadline"], "%Y-%m-%d").date() - _td(days=2)
        if run_date < _date.today():
            raise ValueError("deadline is too soon — cannot schedule a reminder")
        job_id = _schedule_job(conn, user["id"], "career_job_deadline",
                               {"job_id": row["id"], "role": row["role"],
                                "company": row["company"], "deadline": row["deadline"]},
                               run_date.isoformat() + " 09:00:00", "once")
        conn.commit()
        return ok({"job_id": job_id, "run_at": run_date.isoformat() + " 09:00:00"})
    finally:
        conn.close()


# ---------------- 405 salary negotiation ----------------

def list_salary(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM career_salary WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["clauses"] = row_dicts(conn.execute(
                "SELECT * FROM career_offer_clauses WHERE salary_id=? ORDER BY id",
                (r["id"],)).fetchall())
            out.append(d)
        return ok({"items": out,
                   "note_bn": "বাজারের বেতন অ্যাপ জানে না — অঙ্কগুলো আপনার নিজের লেখা।",
                   "note_en": "The app knows no market salary — figures are your own entries."})
    finally:
        conn.close()


def create_salary(h, user, body, query, params):
    role = clean_str(body.get("role"), 200, required=True, name="role")
    city = clean_str(body.get("city"), 100, name="city")
    current = _opt_money(body, "current_pay")
    minimum = _opt_money(body, "min_expected")
    ideal = _opt_money(body, "ideal")
    notes = clean_str(body.get("notes"), 1000, name="notes")
    conn = db.get_conn()
    try:
        rid = _ins_c(conn, "career_salary",
                     {"user_id": user["id"], "role": role, "city": city,
                      "current_pay": current, "min_expected": minimum,
                      "ideal": ideal, "notes": notes})
        for clause in ("Basic salary amount", "Bonuses", "Leave days",
                       "Working hours", "Notice period", "Probation terms"):
            _ins_c(conn, "career_offer_clauses",
                   {"salary_id": rid, "user_id": user["id"], "clause": clause})
        conn.commit()
        d = _get_c(conn, "career_salary", rid)
        d["clauses"] = row_dicts(conn.execute(
            "SELECT * FROM career_offer_clauses WHERE salary_id=? ORDER BY id", (rid,)).fetchall())
        return ok({"item": d}, 201)
    finally:
        conn.close()


def delete_salary(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_salary", user["id"], params)
        conn.execute("DELETE FROM career_offer_clauses WHERE salary_id=?", (row["id"],))
        conn.execute("DELETE FROM career_salary WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def salary_script(h, user, body, query, params):
    """Negotiation talking points built ONLY from the user's own figures.
    No market rate is quoted anywhere."""
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_salary", user["id"], params)
        lang = user.get("lang") or "bn"
        cur = row["current_pay"]
        mn = row["min_expected"]
        ideal = row["ideal"]
        if lang == "bn":
            lines = ["পদের নাম: %s" % row["role"]]
            if cur:
                lines.append("আমার বর্তমান বেতন ৳%s।" % ("{:,.0f}".format(cur)))
            if mn:
                lines.append("আমার ন্যূনতম প্রত্যাশা ৳%s।" % ("{:,.0f}".format(mn)))
            if ideal:
                lines.append("আমার আদর্শ প্রত্যাশা ৳%s।" % ("{:,.0f}".format(ideal)))
            lines += ["আমার অভিজ্ঞতা ও দক্ষতার ভিত্তিতে এই অঙ্কটি যুক্তিসঙ্গত বলে মনে করি।",
                      "বেতনের পাশাপাশি বোনাস, ছুটি ও কাজের সময় নিয়েও কথা বলতে চাই।",
                      "নোট: বাজারের কোনো হার এখানে দেওয়া হয়নি — আপনার নিজের অঙ্ক থেকে লেখা।"]
            script = "\n".join(lines)
        else:
            lines = ["Role: %s" % row["role"]]
            if cur:
                lines.append("My current pay is ৳%s." % ("{:,.0f}".format(cur)))
            if mn:
                lines.append("My minimum expectation is ৳%s." % ("{:,.0f}".format(mn)))
            if ideal:
                lines.append("My ideal expectation is ৳%s." % ("{:,.0f}".format(ideal)))
            lines += ["I believe this figure is reasonable given my experience and skills.",
                      "Besides salary, I would also like to discuss bonus, leave and working hours.",
                      "Note: No market rate is quoted here — written only from your own figures."]
            script = "\n".join(lines)
        return ok({"script": script, "role": row["role"],
                   "note_bn": "বাজারের বেতন এখানে নেই — শুধু আপনার অঙ্ক থেকে সাজানো বাক্য।",
                   "note_en": "No market rate here — sentences built only from your figures."})
    finally:
        conn.close()


def add_offer_clause(h, user, body, query, params):
    clause = clean_str(body.get("clause"), 200, required=True, name="clause")
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_salary", user["id"], params)
        rid = _ins_c(conn, "career_offer_clauses",
                     {"salary_id": row["id"], "user_id": user["id"], "clause": clause})
        conn.commit()
        return ok({"item": _get_c(conn, "career_offer_clauses", rid)}, 201)
    finally:
        conn.close()


def toggle_offer_clause(h, user, body, query, params):
    cid = clean_int(params.get("clause_id"), "clause_id", minimum=1)
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_salary", user["id"], params)
        clause = own_row(conn, "career_offer_clauses", cid, user["id"])
        if clause["salary_id"] != row["id"]:
            raise PermissionError("not yours")
        conn.execute("UPDATE career_offer_clauses SET checked=1-checked WHERE id=?", (cid,))
        conn.commit()
        return ok({"item": _get_c(conn, "career_offer_clauses", cid)})
    finally:
        conn.close()


# ---------------- 406 proposals ----------------

def list_proposals(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM career_proposals WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_proposal(h, user, body, query, params):
    platform = clean_enum(body.get("platform"), PROPOSAL_PLATFORMS, "platform", default="upwork")
    client = clean_str(body.get("client"), 200, name="client")
    job_title = clean_str(body.get("job_title"), 200, required=True, name="job_title")
    rate = _opt_money(body, "rate")
    dur = clean_int(body.get("duration_days"), "duration_days", minimum=0, maximum=3650, default=None) if body.get("duration_days") not in (None, "") else None
    text = clean_str(body.get("proposal_text"), 5000, name="proposal_text")
    status = clean_enum(body.get("status"), PROPOSAL_STATUSES, "status", default="draft")
    if not text:
        # template draft from the user's own fields — labelled as a draft
        name = ""
        cv = conn_get_cv_name(user["id"])
        if cv:
            name = cv
        text = ("Hello %s,\n\nI am interested in your job: %s.\n"
                "My rate is %s and I can deliver in %s days.\n\n"
                "Thank you,\n%s" % (
                    client or "there", job_title,
                    ("৳{:,.0f}".format(rate) if rate else "[your rate]"),
                    dur if dur is not None else "[days]",
                    name or "[your name]"))
    conn = db.get_conn()
    try:
        rid = _ins_c(conn, "career_proposals",
                     {"user_id": user["id"], "platform": platform, "client": client,
                      "job_title": job_title, "rate": rate, "duration_days": dur,
                      "proposal_text": text, "status": status})
        conn.commit()
        return ok({"item": _get_c(conn, "career_proposals", rid),
                   "note_bn": "প্রপোজালের খসড়া — পাঠানো হয়নি।",
                   "note_en": "Proposal draft — not sent."}, 201)
    finally:
        conn.close()


def conn_get_cv_name(user_id):
    conn = db.get_conn()
    try:
        row = conn.execute("SELECT full_name FROM career_cv WHERE user_id=?", (user_id,)).fetchone()
        return row["full_name"] if row else ""
    finally:
        conn.close()


def update_proposal(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_proposals", user["id"], params)
        fields = {}
        if body.get("status") is not None:
            fields["status"] = clean_enum(body.get("status"), PROPOSAL_STATUSES, "status")
        if body.get("proposal_text") is not None:
            fields["proposal_text"] = clean_str(body.get("proposal_text"), 5000, name="proposal_text")
        if body.get("rate") is not None:
            fields["rate"] = _opt_money(body, "rate")
        if fields:
            _upd_c(conn, "career_proposals", row["id"], fields)
            conn.commit()
        return ok({"item": _get_c(conn, "career_proposals", row["id"])})
    finally:
        conn.close()


def delete_proposal(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_proposals", user["id"], params)
        conn.execute("DELETE FROM career_proposals WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------- 407 freelance invoices ----------------

def _invoice_items(body):
    items = body.get("items")
    if items is None:
        raise ValueError("items is required")
    if isinstance(items, str):
        try:
            items = json.loads(items)
        except ValueError:
            raise ValueError("items must be a list")
    if not isinstance(items, list) or not items:
        raise ValueError("items must be a non-empty list")
    out, total = [], 0.0
    for it in items[:50]:
        if not isinstance(it, dict):
            raise ValueError("each item must be an object")
        desc = clean_str(it.get("desc"), 200, required=True, name="item desc")
        amt = clean_float(it.get("amount"), "item amount", minimum=0, maximum=1e12)
        out.append({"desc": desc, "amount": amt})
        total += amt
    return out, total


def _invoice_dict(conn, row):
    d = dict(row)
    d["items"] = _jl3(d["items"])
    return d


def list_invoices(h, user, body, query, params):
    status = (query.get("status") or [""])[0]
    conn = db.get_conn()
    try:
        if status in INVOICE_STATUSES:
            rows = conn.execute("SELECT * FROM career_invoices WHERE user_id=? AND status=? ORDER BY id DESC",
                                (user["id"], status)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM career_invoices WHERE user_id=? ORDER BY id DESC",
                                (user["id"],)).fetchall()
        return ok({"items": [_invoice_dict(conn, r) for r in rows]})
    finally:
        conn.close()


def create_invoice(h, user, body, query, params):
    client = clean_str(body.get("client"), 200, required=True, name="client")
    items, total = _invoice_items(body)
    due = clean_date(body.get("due_date"), "due_date")
    method = clean_enum(body.get("payment_method"), INVOICE_METHODS, "payment_method", default="other") if body.get("payment_method") else ""
    status = clean_enum(body.get("status"), INVOICE_STATUSES, "status", default="unpaid")
    notes = clean_str(body.get("notes"), 500, name="notes")
    conn = db.get_conn()
    try:
        rid = _ins_c(conn, "career_invoices",
                     {"user_id": user["id"], "client": client, "items": _jd3(items),
                      "total": round(total, 2), "due_date": due,
                      "payment_method": method, "status": status, "notes": notes})
        conn.commit()
        return ok({"item": _invoice_dict(conn, _get_c(conn, "career_invoices", rid))}, 201)
    finally:
        conn.close()


def update_invoice(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_invoices", user["id"], params)
        fields = {}
        if body.get("status") is not None:
            fields["status"] = clean_enum(body.get("status"), INVOICE_STATUSES, "status")
        if body.get("due_date") is not None:
            fields["due_date"] = clean_date(body.get("due_date"), "due_date")
        if fields:
            _upd_c(conn, "career_invoices", row["id"], fields)
            conn.commit()
        return ok({"item": _invoice_dict(conn, _get_c(conn, "career_invoices", row["id"]))})
    finally:
        conn.close()


def delete_invoice(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_invoices", user["id"], params)
        conn.execute("DELETE FROM career_invoices WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def invoices_summary(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM career_invoices WHERE user_id=?", (user["id"],)).fetchall()
        today = _date.today().isoformat()
        unpaid = sum(r["total"] for r in rows if r["status"] in ("unpaid", "partial"))
        paid = sum(r["total"] for r in rows if r["status"] == "paid")
        overdue = [dict(r) for r in rows
                   if r["due_date"] and r["due_date"] < today and r["status"] in ("unpaid", "partial")]
        return ok({"invoices": len(rows), "unpaid_total": round(unpaid, 2),
                   "paid_total": round(paid, 2), "overdue": overdue,
                   "note_bn": "অঙ্কগুলো আপনার নিজের লেখা ইনভয়েস থেকে।",
                   "note_en": "Totals come from invoices you entered."})
    finally:
        conn.close()


def invoice_followup(h, user, body, query, params):
    """Polite follow-up draft for an overdue invoice — draft only."""
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_invoices", user["id"], params)
        lang = user.get("lang") or "bn"
        if lang == "bn":
            text = ("আসসালামু আলাইকুম %s,\n\nআশা করি ভালো আছেন। ইনভয়েস নং %d (৳%s) এর পেমেন্ট এখনো বাকি আছে, "
                    "জমার তারিখ ছিল %s। অনুগ্রহ করে জানাবেন কবে পেমেন্ট করতে পারবেন।\n\nধন্যবাদ।" % (
                        row["client"], row["id"], "{:,.0f}".format(row["total"]),
                        row["due_date"] or "—"))
        else:
            text = ("Hello %s,\n\nI hope you are well. Invoice #%d (৳%s) is still unpaid; "
                    "its due date was %s. Could you please let me know when you can pay?\n\nThank you." % (
                        row["client"], row["id"], "{:,.0f}".format(row["total"]),
                        row["due_date"] or "—"))
        return ok({"draft": text,
                   "note_bn": "ফলো-আপের খসড়া — পাঠানো হয়নি।",
                   "note_en": "Follow-up draft — not sent."})
    finally:
        conn.close()


# ---------------- 408 business registration ----------------

BIZ_REG_STEPS = {
    "proprietorship": ["Choose a business name", "Trade licence application",
                       "TIN registration", "Bank account opening"],
    "partnership": ["Partnership deed", "Trade licence application",
                    "TIN registration", "RJSC registration (if needed)"],
    "company": ["Name clearance", "Memorandum & Articles", "RJSC registration",
                "TIN registration", "Trade licence application"],
    "other": ["Choose a business name", "Trade licence application",
              "TIN registration"],
}


def list_biz_reg(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM career_biz_reg WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["steps"] = _jl3(d["steps"])
            out.append(d)
        return ok({"items": out,
                   "note_bn": "রেজিস্ট্রেশনের ধাপগুলো সাধারণ তালিকা — ফি ও অফিসের নিয়ম অফিসিয়াল উৎসে যাচাই করুন।",
                   "note_en": "Steps are a general list — verify fees and office rules with the official source."})
    finally:
        conn.close()


def create_biz_reg(h, user, body, query, params):
    btype = clean_enum(body.get("business_type"), BIZ_TYPES, "business_type", default="proprietorship")
    name = clean_str(body.get("business_name"), 200, required=True, name="business_name")
    status = clean_enum(body.get("status"), BIZ_REG_STATUSES, "status", default="in_progress")
    notes = clean_str(body.get("notes"), 500, name="notes")
    steps = [{"title": t, "done": False} for t in BIZ_REG_STEPS[btype]]
    conn = db.get_conn()
    try:
        rid = _ins_c(conn, "career_biz_reg",
                     {"user_id": user["id"], "business_type": btype, "business_name": name,
                      "steps": _jd3(steps), "status": status, "notes": notes})
        conn.commit()
        d = _get_c(conn, "career_biz_reg", rid)
        d["steps"] = _jl3(d["steps"])
        return ok({"item": d}, 201)
    finally:
        conn.close()


def toggle_biz_reg_step(h, user, body, query, params):
    idx = clean_int(params.get("step_idx"), "step_idx", minimum=0)
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_biz_reg", user["id"], params)
        steps = _jl3(row["steps"])
        if idx >= len(steps):
            raise ValueError("step not found")
        steps[idx]["done"] = not steps[idx].get("done")
        _upd_c(conn, "career_biz_reg", row["id"], {"steps": _jd3(steps)})
        conn.commit()
        d = _get_c(conn, "career_biz_reg", row["id"])
        d["steps"] = _jl3(d["steps"])
        return ok({"item": d})
    finally:
        conn.close()


def delete_biz_reg(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_biz_reg", user["id"], params)
        conn.execute("DELETE FROM career_biz_reg WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------- 409 trade licence renewal ----------------

def list_licences(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM career_licences WHERE user_id=? ORDER BY expiry_date IS NULL, expiry_date",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows),
                   "note_bn": "নবায়ন ফি অ্যাপ জানে না — আপনার রসিদের অঙ্ক লিখুন।",
                   "note_en": "The app does not know any renewal fee — enter the figure from your receipt."})
    finally:
        conn.close()


def create_licence(h, user, body, query, params):
    business = clean_str(body.get("business_name"), 200, required=True, name="business_name")
    lic_no = clean_str(body.get("licence_no"), 100, name="licence_no")
    authority = clean_enum(body.get("authority"), LICENCE_AUTHORITIES, "authority", default="city")
    expiry = clean_date(body.get("expiry_date"), "expiry_date")
    fee = _opt_money(body, "fee")
    status = clean_enum(body.get("status"), ("active", "expired", "renewing"), "status", default="active")
    notes = clean_str(body.get("notes"), 500, name="notes")
    conn = db.get_conn()
    try:
        rid = _ins_c(conn, "career_licences",
                     {"user_id": user["id"], "business_name": business, "licence_no": lic_no,
                      "authority": authority, "expiry_date": expiry, "fee": fee,
                      "status": status, "notes": notes})
        conn.commit()
        return ok({"item": _get_c(conn, "career_licences", rid)}, 201)
    finally:
        conn.close()


def update_licence(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_licences", user["id"], params)
        fields = {}
        if body.get("expiry_date") is not None:
            fields["expiry_date"] = clean_date(body.get("expiry_date"), "expiry_date")
        if body.get("fee") is not None:
            fields["fee"] = _opt_money(body, "fee")
        if body.get("status") is not None:
            fields["status"] = clean_enum(body.get("status"), ("active", "expired", "renewing"), "status")
        if fields:
            _upd_c(conn, "career_licences", row["id"], fields)
            conn.commit()
        return ok({"item": _get_c(conn, "career_licences", row["id"])})
    finally:
        conn.close()


def delete_licence(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_licences", user["id"], params)
        conn.execute("DELETE FROM career_licences WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def remind_licence(h, user, body, query, params):
    """Reminders at 30 / 15 / 7 days before expiry (user-scheduled)."""
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_licences", user["id"], params)
        if not row["expiry_date"]:
            raise ValueError("set an expiry date first")
        expiry = _dt.strptime(row["expiry_date"], "%Y-%m-%d").date()
        job_ids = []
        for days in (30, 15, 7):
            run_date = expiry - _td(days=days)
            if run_date >= _date.today():
                job_ids.append(_schedule_job(
                    conn, user["id"], "career_licence_reminder",
                    {"licence_id": row["id"], "business_name": row["business_name"],
                     "expiry_date": row["expiry_date"], "days_left": days},
                    run_date.isoformat() + " 09:00:00", "once"))
        if not job_ids:
            raise ValueError("expiry is too soon — cannot schedule reminders")
        conn.commit()
        return ok({"job_ids": job_ids,
                   "note_bn": "মেয়াদের ৩০, ১৫ ও ৭ দিন আগে রিমাইন্ডার আসবে।",
                   "note_en": "Reminders fire 30, 15 and 7 days before expiry."})
    finally:
        conn.close()


# ---------------- 412 VAT & income tax ----------------

def list_vat(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM career_vat WHERE user_id=? ORDER BY month DESC",
                            (user["id"],)).fetchall()
        total_sales = sum(r["sales"] for r in rows)
        total_vat = sum(r["vat_collected"] for r in rows)
        return ok({"items": row_dicts(rows), "total_sales": round(total_sales, 2),
                   "total_vat_collected": round(total_vat, 2),
                   "note_bn": "ভ্যাটের হার এখানে ধরা হয় না — আপনার লেখা বিক্রি ও ভ্যাটের অঙ্কের যোগফল মাত্র।",
                   "note_en": "No VAT rate is assumed — just sums of the sales and VAT figures you entered."})
    finally:
        conn.close()


def create_vat(h, user, body, query, params):
    month = clean_str(body.get("month"), 7, required=True, name="month")
    if not MONTH_RE.match(month):
        raise ValueError("month must be YYYY-MM")
    sales = clean_float(body.get("sales"), "sales", minimum=0, maximum=1e12)
    vat = clean_float(body.get("vat_collected"), "vat_collected", minimum=0, maximum=1e12)
    notes = clean_str(body.get("notes"), 300, name="notes")
    conn = db.get_conn()
    try:
        rid = _ins_c(conn, "career_vat",
                     {"user_id": user["id"], "month": month, "sales": sales,
                      "vat_collected": vat, "notes": notes})
        conn.commit()
        return ok({"item": _get_c(conn, "career_vat", rid)}, 201)
    finally:
        conn.close()


def list_tax(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM career_tax WHERE user_id=? ORDER BY year DESC",
                            (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["deductions"] = _jl3(d["deductions"])
            out.append(d)
        return ok({"items": out,
                   "note_bn": "কর হিসাব এখানে করা হয় না — আয় ও ছাড়ের অঙ্ক আপনার নিজের লেখা, অফিসিয়াল নিয়ম যাচাই করুন।",
                   "note_en": "No tax is calculated here — income and deduction figures are your own; check the official rules."})
    finally:
        conn.close()


def create_tax(h, user, body, query, params):
    year = clean_int(body.get("year"), "year", minimum=2000, maximum=2100)
    tin = clean_str(body.get("tin"), 50, name="tin")
    income = _opt_money(body, "income")
    deductions = _str_list_c(body, "deductions")
    deadline = clean_date(body.get("return_deadline"), "return_deadline")
    status = clean_enum(body.get("status"), TAX_STATUSES, "status", default="not_filed")
    notes = clean_str(body.get("notes"), 500, name="notes")
    conn = db.get_conn()
    try:
        rid = _ins_c(conn, "career_tax",
                     {"user_id": user["id"], "year": year, "tin": tin, "income": income,
                      "deductions": _jd3(deductions), "return_deadline": deadline,
                      "status": status, "notes": notes})
        conn.commit()
        d = _get_c(conn, "career_tax", rid)
        d["deductions"] = _jl3(d["deductions"])
        return ok({"item": d}, 201)
    finally:
        conn.close()


def update_tax(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_tax", user["id"], params)
        fields = {}
        if body.get("status") is not None:
            fields["status"] = clean_enum(body.get("status"), TAX_STATUSES, "status")
        if body.get("return_deadline") is not None:
            fields["return_deadline"] = clean_date(body.get("return_deadline"), "return_deadline")
        if fields:
            _upd_c(conn, "career_tax", row["id"], fields)
            conn.commit()
        d = _get_c(conn, "career_tax", row["id"])
        d["deductions"] = _jl3(d["deductions"])
        return ok({"item": d})
    finally:
        conn.close()


def delete_tax(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_tax", user["id"], params)
        conn.execute("DELETE FROM career_tax WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------- 413 attendance ----------------

def list_employees(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM career_employees WHERE user_id=? ORDER BY name",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_employee(h, user, body, query, params):
    name = clean_str(body.get("name"), 200, required=True, name="name")
    role = clean_str(body.get("role"), 100, name="role")
    phone = clean_str(body.get("phone"), 50, name="phone")
    joining = clean_date(body.get("joining_date"), "joining_date")
    conn = db.get_conn()
    try:
        rid = _ins_c(conn, "career_employees",
                     {"user_id": user["id"], "name": name, "role": role,
                      "phone": phone, "joining_date": joining})
        conn.commit()
        return ok({"item": _get_c(conn, "career_employees", rid)}, 201)
    finally:
        conn.close()


def delete_employee(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_employees", user["id"], params)
        conn.execute("DELETE FROM career_attendance WHERE employee_id=?", (row["id"],))
        conn.execute("DELETE FROM career_payroll WHERE employee_id=?", (row["id"],))
        conn.execute("DELETE FROM career_employees WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def mark_attendance(h, user, body, query, params):
    emp_id = clean_int(body.get("employee_id"), "employee_id", minimum=1)
    att_date = clean_date(body.get("att_date"), "att_date") or _date.today().isoformat()
    status = clean_enum(body.get("status"), ATT_STATUSES, "status", default="present")
    notes = clean_str(body.get("notes"), 300, name="notes")
    conn = db.get_conn()
    try:
        own_row(conn, "career_employees", emp_id, user["id"])
        cur = conn.execute(
            "INSERT INTO career_attendance (employee_id, user_id, att_date, status, notes)"
            " VALUES (?, ?, ?, ?, ?) ON CONFLICT(employee_id, att_date) DO UPDATE SET"
            " status=excluded.status, notes=excluded.notes",
            (emp_id, user["id"], att_date, status, notes))
        conn.commit()
        row = conn.execute("SELECT * FROM career_attendance WHERE employee_id=? AND att_date=?",
                           (emp_id, att_date)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def list_attendance(h, user, body, query, params):
    emp_id = (query.get("employee_id") or [""])[0]
    month = (query.get("month") or [""])[0]
    conn = db.get_conn()
    try:
        sql = "SELECT * FROM career_attendance WHERE user_id=?"
        args = [user["id"]]
        if emp_id:
            sql += " AND employee_id=?"
            args.append(clean_int(emp_id, "employee_id", minimum=1))
        if month:
            if not MONTH_RE.match(month):
                raise ValueError("month must be YYYY-MM")
            sql += " AND strftime('%Y-%m', att_date)=?"
            args.append(month)
        sql += " ORDER BY att_date DESC"
        return ok({"items": row_dicts(conn.execute(sql, args).fetchall())})
    finally:
        conn.close()


def attendance_summary(h, user, body, query, params):
    month = (query.get("month") or [""])[0] or _date.today().strftime("%Y-%m")
    if not MONTH_RE.match(month):
        raise ValueError("month must be YYYY-MM")
    conn = db.get_conn()
    try:
        emps = conn.execute("SELECT * FROM career_employees WHERE user_id=?",
                            (user["id"],)).fetchall()
        out = []
        for e in emps:
            rows = conn.execute(
                "SELECT status, COUNT(*) n FROM career_attendance WHERE employee_id=?"
                " AND strftime('%Y-%m', att_date)=? GROUP BY status",
                (e["id"], month)).fetchall()
            counts = {r["status"]: r["n"] for r in rows}
            out.append({"employee": e["name"], "employee_id": e["id"],
                        "present": counts.get("present", 0),
                        "absent": counts.get("absent", 0),
                        "late": counts.get("late", 0),
                        "leave": counts.get("leave", 0)})
        return ok({"month": month, "summary": out})
    finally:
        conn.close()


# ---------------- 414 payroll ----------------

def list_payroll(h, user, body, query, params):
    month = (query.get("month") or [""])[0]
    conn = db.get_conn()
    try:
        if month:
            if not MONTH_RE.match(month):
                raise ValueError("month must be YYYY-MM")
            rows = conn.execute("SELECT * FROM career_payroll WHERE user_id=? AND month=? ORDER BY id DESC",
                                (user["id"], month)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM career_payroll WHERE user_id=? ORDER BY month DESC, id DESC",
                                (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["net"] = round(r["basic"] + r["allowances"] + r["overtime"] + r["bonus"] - r["deductions"], 2)
            emp = conn.execute("SELECT name FROM career_employees WHERE id=?", (r["employee_id"],)).fetchone()
            d["employee_name"] = emp["name"] if emp else ""
            out.append(d)
        return ok({"items": out,
                   "note_bn": "নেট বেতন = মূল + ভাতা + ওভারটাইম + বোনাস − কাটছাঁট — সব অঙ্ক আপনার নিজের লেখা।",
                   "note_en": "Net = basic + allowances + overtime + bonus − deductions — all figures are your own."})
    finally:
        conn.close()


def create_payroll(h, user, body, query, params):
    emp_id = clean_int(body.get("employee_id"), "employee_id", minimum=1)
    month = clean_str(body.get("month"), 7, required=True, name="month")
    if not MONTH_RE.match(month):
        raise ValueError("month must be YYYY-MM")
    vals = {}
    for k in ("basic", "allowances", "deductions", "overtime", "bonus"):
        vals[k] = clean_float(body.get(k), k, minimum=0, maximum=1e12, default=0)
    notes = clean_str(body.get("notes"), 300, name="notes")
    conn = db.get_conn()
    try:
        own_row(conn, "career_employees", emp_id, user["id"])
        rid = _ins_c(conn, "career_payroll",
                     {"employee_id": emp_id, "user_id": user["id"], "month": month,
                      "notes": notes, **vals})
        conn.commit()
        d = _get_c(conn, "career_payroll", rid)
        d["net"] = round(d["basic"] + d["allowances"] + d["overtime"] + d["bonus"] - d["deductions"], 2)
        return ok({"item": d}, 201)
    finally:
        conn.close()


def payslip(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_payroll", user["id"], params)
        emp = conn.execute("SELECT name, role FROM career_employees WHERE id=?",
                           (row["employee_id"],)).fetchone()
        net = round(row["basic"] + row["allowances"] + row["overtime"] + row["bonus"] - row["deductions"], 2)
        return ok({"employee": emp["name"] if emp else "", "role": emp["role"] if emp else "",
                   "month": row["month"], "basic": row["basic"],
                   "allowances": row["allowances"], "overtime": row["overtime"],
                   "bonus": row["bonus"], "deductions": row["deductions"],
                   "net": net,
                   "note_bn": "পে-স্লিপের খসড়া — অঙ্কগুলো আপনার নিজের লেখা।",
                   "note_en": "Payslip draft — figures are your own entries."})
    finally:
        conn.close()


def delete_payroll(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_payroll", user["id"], params)
        conn.execute("DELETE FROM career_payroll WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def payroll_report(h, user, body, query, params):
    month = (query.get("month") or [""])[0] or _date.today().strftime("%Y-%m")
    if not MONTH_RE.match(month):
        raise ValueError("month must be YYYY-MM")
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM career_payroll WHERE user_id=? AND month=?",
                            (user["id"], month)).fetchall()
        total = sum(r["basic"] + r["allowances"] + r["overtime"] + r["bonus"] - r["deductions"]
                    for r in rows)
        return ok({"month": month, "employees_paid": len(rows),
                   "total_net": round(total, 2),
                   "note_bn": "মোট খরচ আপনার নিজের লেখা বেতনের রেকর্ড থেকে।",
                   "note_en": "Total cost from your own payroll records."})
    finally:
        conn.close()


# ---------------- 415 meetings ----------------

def list_career_meetings(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM career_meetings WHERE user_id=? ORDER BY meeting_date DESC, start_time DESC",
                            (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["actions"] = _jl3(d["actions"])
            out.append(d)
        return ok({"items": out})
    finally:
        conn.close()


def create_career_meeting(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    mdate = clean_date(body.get("meeting_date"), "meeting_date", required=True)
    start = clean_str(body.get("start_time"), 5, name="start_time") or "10:00"
    end = clean_str(body.get("end_time"), 5, name="end_time") or "10:30"
    for t in (start, end):
        try:
            _dt.strptime(t, "%H:%M")
        except ValueError:
            raise ValueError("time must be HH:MM")
    if end <= start:
        raise ValueError("end_time must be after start_time")
    attendees = clean_str(body.get("attendees"), 500, name="attendees")
    agenda = clean_str(body.get("agenda"), 2000, name="agenda")
    notes = clean_str(body.get("notes"), 2000, name="notes")
    decisions = clean_str(body.get("decisions"), 2000, name="decisions")
    actions = _str_list_c(body, "actions")
    conn = db.get_conn()
    try:
        rid = _ins_c(conn, "career_meetings",
                     {"user_id": user["id"], "title": title, "meeting_date": mdate,
                      "start_time": start, "end_time": end, "attendees": attendees,
                      "agenda": agenda, "notes": notes, "decisions": decisions,
                      "actions": _jd3([{"title": a, "done": False} for a in actions])})
        conn.commit()
        d = _get_c(conn, "career_meetings", rid)
        d["actions"] = _jl3(d["actions"])
        return ok({"item": d}, 201)
    finally:
        conn.close()


def update_career_meeting(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_meetings", user["id"], params)
        fields = {}
        # (415) The update used to accept only notes/decisions/actions,
        # so PUT {title: ...} silently did nothing. Accept the same
        # fields as create, validated the same way.
        if body.get("title") is not None:
            fields["title"] = clean_str(body.get("title"), 200, required=True, name="title")
        if body.get("meeting_date") is not None:
            fields["meeting_date"] = clean_date(body.get("meeting_date"), "meeting_date", required=True)
        if body.get("start_time") is not None:
            start = clean_str(body.get("start_time"), 5, name="start_time")
            try:
                _dt.strptime(start, "%H:%M")
            except ValueError:
                raise ValueError("time must be HH:MM")
            fields["start_time"] = start
        if body.get("end_time") is not None:
            end = clean_str(body.get("end_time"), 5, name="end_time")
            try:
                _dt.strptime(end, "%H:%M")
            except ValueError:
                raise ValueError("time must be HH:MM")
            fields["end_time"] = end
        if fields.get("end_time", row["end_time"]) <= fields.get("start_time", row["start_time"]):
            raise ValueError("end_time must be after start_time")
        if body.get("attendees") is not None:
            fields["attendees"] = clean_str(body.get("attendees"), 500, name="attendees")
        if body.get("agenda") is not None:
            fields["agenda"] = clean_str(body.get("agenda"), 2000, name="agenda")
        if body.get("notes") is not None:
            fields["notes"] = clean_str(body.get("notes"), 2000, name="notes")
        if body.get("decisions") is not None:
            fields["decisions"] = clean_str(body.get("decisions"), 2000, name="decisions")
        if body.get("actions") is not None:
            acts = _str_list_c(body, "actions")
            fields["actions"] = _jd3([{"title": a, "done": False} for a in acts])
        if fields:
            _upd_c(conn, "career_meetings", row["id"], fields)
            conn.commit()
        d = _get_c(conn, "career_meetings", row["id"])
        d["actions"] = _jl3(d["actions"])
        return ok({"item": d})
    finally:
        conn.close()


def delete_career_meeting(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_meetings", user["id"], params)
        conn.execute("DELETE FROM career_meetings WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def remind_career_meeting(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_meetings", user["id"], params)
        run_date = _dt.strptime(row["meeting_date"], "%Y-%m-%d").date() - _td(days=1)
        if run_date < _date.today():
            raise ValueError("meeting is in the past — cannot schedule a reminder")
        job_id = _schedule_job(conn, user["id"], "career_meeting_reminder",
                               {"meeting_id": row["id"], "title": row["title"],
                                "meeting_date": row["meeting_date"],
                                "start_time": row["start_time"]},
                               run_date.isoformat() + " 09:00:00", "once")
        conn.commit()
        return ok({"job_id": job_id, "run_at": run_date.isoformat() + " 09:00:00"})
    finally:
        conn.close()


# ---------------- 416 professional email drafting ----------------

_EMAIL_TEMPLATES = {
    "client": ("Subject: %s\n\nDear %s,\n\n%s\n\nThank you.\n\nBest regards,\n%s"),
    "boss": ("Subject: %s\n\nDear Sir/Madam,\n\n%s\n\nThank you for your guidance.\n\nRespectfully,\n%s"),
    "colleague": ("Subject: %s\n\nHi %s,\n\n%s\n\nThanks!\n%s"),
    "other": ("Subject: %s\n\nHello %s,\n\n%s\n\nRegards,\n%s"),
}


def generate_email(h, user, body, query, params):
    """Template email draft from fields YOU type. Never sent — draft only."""
    audience = clean_enum(body.get("audience"), EMAIL_AUDIENCES, "audience", default="client")
    lang = clean_enum(body.get("lang"), ("en", "bn"), "lang", default="en")
    to_name = clean_str(body.get("to_name"), 100, name="to_name") or "there"
    subject = clean_str(body.get("subject"), 200, required=True, name="subject")
    points = _str_list_c(body, "points", max_n=10, max_len=500)
    body_text = clean_str(body.get("body_text"), 3000, name="body_text")
    from_name = clean_str(body.get("from_name"), 100, name="from_name") or "[your name]"
    main = body_text or ("\n".join("• " + p for p in points) if points else "[write your message]")
    if lang == "bn":
        text = "বিষয়: %s\n\nপ্রিয় %s,\n\n%s\n\nধন্যবাদ।\n\n%s" % (subject, to_name, main, from_name)
    elif audience == "boss":
        # The boss template says "Dear Sir/Madam" — it has no %s for
        # to_name (3 placeholders, not 4); formatting it with 4 args
        # raised TypeError -> 500 (416-generate-boss-en-1).
        text = _EMAIL_TEMPLATES["boss"] % (subject, main, from_name)
    else:
        text = _EMAIL_TEMPLATES[audience] % (subject, to_name, main, from_name)
    return ok({"draft": text, "subject": subject, "audience": audience, "lang": lang,
               "note_bn": "ইমেইলের খসড়া — পাঠানো হয়নি।",
               "note_en": "Email draft — not sent."})


def list_emails(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM career_emails WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_email(h, user, body, query, params):
    audience = clean_enum(body.get("audience"), EMAIL_AUDIENCES, "audience", default="client")
    lang = clean_enum(body.get("lang"), ("en", "bn"), "lang", default="en")
    subject = clean_str(body.get("subject"), 200, required=True, name="subject")
    text = clean_str(body.get("body"), 5000, required=True, name="body")
    status = clean_enum(body.get("status"), ("draft", "ready"), "status", default="draft")
    conn = db.get_conn()
    try:
        rid = _ins_c(conn, "career_emails",
                     {"user_id": user["id"], "audience": audience, "lang": lang,
                      "subject": subject, "body": text, "status": status})
        conn.commit()
        return ok({"item": _get_c(conn, "career_emails", rid),
                   "note_bn": "খসড়া সংরক্ষিত — পাঠানো হয়নি।",
                   "note_en": "Draft saved — not sent."}, 201)
    finally:
        conn.close()


def delete_email(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_emails", user["id"], params)
        conn.execute("DELETE FROM career_emails WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------- 417 portfolio ----------------

def list_portfolio(h, user, body, query, params):
    skill = (query.get("skill") or [""])[0]
    conn = db.get_conn()
    try:
        if skill:
            rows = conn.execute("SELECT * FROM career_portfolio WHERE user_id=? AND skill=? ORDER BY id DESC",
                                (user["id"], skill)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM career_portfolio WHERE user_id=? ORDER BY id DESC",
                                (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_portfolio(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    skill = clean_str(body.get("skill"), 100, name="skill")
    desc = clean_str(body.get("description"), 2000, name="description")
    feedback = clean_str(body.get("feedback"), 1000, name="feedback")
    url = clean_str(body.get("url"), 500, name="url")
    conn = db.get_conn()
    try:
        rid = _ins_c(conn, "career_portfolio",
                     {"user_id": user["id"], "title": title, "skill": skill,
                      "description": desc, "feedback": feedback, "url": url})
        conn.commit()
        return ok({"item": _get_c(conn, "career_portfolio", rid)}, 201)
    finally:
        conn.close()


def delete_portfolio(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_portfolio", user["id"], params)
        conn.execute("DELETE FROM career_portfolio WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------- 419 LinkedIn branding (drafts only) ----------------

POST_TOPICS = ["Achievement", "Lesson learned", "Work tip", "Project update",
               "Career question", "Industry thought"]


def list_posts(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM career_posts WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows),
                   "note_bn": "পোস্টের খসড়া মাত্র — লিংকডইনে পোস্ট করা হয় না।",
                   "note_en": "Post drafts only — nothing is posted to LinkedIn."})
    finally:
        conn.close()


def create_post(h, user, body, query, params):
    topic = clean_str(body.get("topic"), 200, required=True, name="topic")
    text = clean_str(body.get("draft_text"), 3000, required=True, name="draft_text")
    pdate = clean_date(body.get("post_date"), "post_date")
    status = clean_enum(body.get("status"), POST_STATUSES, "status", default="draft")
    conn = db.get_conn()
    try:
        rid = _ins_c(conn, "career_posts",
                     {"user_id": user["id"], "topic": topic, "draft_text": text,
                      "post_date": pdate, "status": status})
        conn.commit()
        return ok({"item": _get_c(conn, "career_posts", rid)}, 201)
    finally:
        conn.close()


def update_post(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_posts", user["id"], params)
        fields = {}
        if body.get("status") is not None:
            fields["status"] = clean_enum(body.get("status"), POST_STATUSES, "status")
        if body.get("draft_text") is not None:
            fields["draft_text"] = clean_str(body.get("draft_text"), 3000, name="draft_text")
        if fields:
            _upd_c(conn, "career_posts", row["id"], fields)
            conn.commit()
        return ok({"item": _get_c(conn, "career_posts", row["id"])})
    finally:
        conn.close()


def delete_post(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_posts", user["id"], params)
        conn.execute("DELETE FROM career_posts WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def posts_plan(h, user, body, query, params):
    """Weekly post plan: one topic per weekday from a fixed topic list,
    using the user's own saved drafts where they exist."""
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM career_posts WHERE user_id=? AND status='draft'",
                            (user["id"],)).fetchall()
        drafts = {r["topic"]: r for r in rows}
        today = _date.today()
        plan = []
        for i, topic in enumerate(POST_TOPICS[:5]):
            day = today + _td(days=i)
            plan.append({"date": day.isoformat(), "weekday": day.strftime("%A"),
                         "topic": topic,
                         "has_draft": topic in drafts,
                         "draft_id": drafts[topic]["id"] if topic in drafts else None})
        return ok({"plan": plan,
                   "note_bn": "সাপ্তাহিক পরিকল্পনা মাত্র — পোস্ট করা হয় না।",
                   "note_en": "Weekly plan only — nothing is posted."})
    finally:
        conn.close()


# ---------------- 421 CRM ----------------

LINKEDIN_FIELDS = {
    "tech": ["AI tools I actually use at work", "What I learned shipping my last project",
             "A bug that taught me something", "Junior devs: what I wish I knew",
             "My setup for focused coding"],
    "business": ["A lesson from my last client project", "How I plan my week as a freelancer",
                 "Pricing: what I learned the hard way", "A small win this month",
                 "What good customer service looks like"],
    "education": ["One thing my students taught me", "How I explain a hard topic simply",
                  "A study habit that actually works", "What I learned from my last class",
                  "Books I recommend to my students"],
    "healthcare": ["A day in my work, honestly", "What patients really need from us",
                   "One habit that keeps me healthy at work", "What I learned this week",
                   "Teamwork in a busy ward"],
    "freelancing": ["How I found my first client", "A proposal that worked (and why)",
                    "Tools I use every day", "What I charge and why",
                    "A mistake I will not repeat"],
    "general": ["A lesson from this week", "What I am working on right now",
                "A small win worth sharing", "A question for my network",
                "Something I learned from a colleague"],
}


def linkedin_generate(h, user, body, query, params):
    """419 — LinkedIn branding drafts from YOUR words: a profile summary,
    a skills list and post ideas for your field. Drafts only — nothing is
    posted to LinkedIn. The summary is saved as a career post draft."""
    field = clean_enum(body.get("field"), tuple(LINKEDIN_FIELDS), "field", default="general")
    headline = clean_str(body.get("headline"), 200, name="headline")
    experience = clean_str(body.get("experience"), 2000, required=True, name="experience")
    skills = body.get("skills")
    if isinstance(skills, str):
        skills = [s.strip() for s in skills.split(",") if s.strip()]
    elif not isinstance(skills, list):
        skills = []
    skills = [clean_str(s, 100, name="skill") for s in skills[:20]]
    achievements = clean_str(body.get("achievements"), 2000, name="achievements")
    lines = []
    if headline:
        lines.append(headline)
    lines.append("Experience: %s" % experience)
    if achievements:
        lines.append("Achievements: %s" % achievements)
    summary = "\n".join(lines)
    if skills:
        summary += "\n\nSkills: %s" % ", ".join(skills)
    conn = db.get_conn()
    try:
        rid = _ins_c(conn, "career_posts",
                     {"user_id": user["id"], "topic": "LinkedIn profile summary",
                      "draft_text": summary, "post_date": None, "status": "draft"})
        conn.commit()
        return ok({"summary": summary, "skills": skills,
                   "post_ideas": LINKEDIN_FIELDS[field],
                   "saved_post_id": rid, "field": field,
                   "note_bn": "খসড়া মাত্র — আপনার নিজের লেখা থেকে সাজানো। লিংকডইনে কিছু পোস্ট করা হয়নি।",
                   "note_en": "Drafts only, built from your own words — nothing was posted to LinkedIn."}, 201)
    finally:
        conn.close()


def linkedin_trending(h, user, body, query, params):
    """419 — popular topics in your field, from a small curated list.
    Not live LinkedIn data — labelled as such."""
    field = clean_enum((query.get("field") or ["general"])[0], tuple(LINKEDIN_FIELDS), "field", default="general")
    return ok({"field": field, "topics": LINKEDIN_FIELDS[field],
               "note_bn": "সাজানো বিষয়ের তালিকা — লাইভ লিংকডইন ট্রেন্ড নয়।",
               "note_en": "Curated topic list — not live LinkedIn trends."})


def list_career_clients(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM career_clients WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            last = conn.execute(
                "SELECT contact_date FROM career_client_interactions WHERE client_id=?"
                " ORDER BY contact_date DESC LIMIT 1", (r["id"],)).fetchone()
            d["last_interaction"] = last["contact_date"] if last else r["last_contact"]
            out.append(d)
        return ok({"items": out})
    finally:
        conn.close()


def create_career_client(h, user, body, query, params):
    name = clean_str(body.get("name"), 200, required=True, name="name")
    phone = clean_str(body.get("phone"), 50, name="phone")
    email = clean_str(body.get("email"), 200, name="email")
    if email and not _valid_email(email):
        raise ValueError("email is not valid")
    company = clean_str(body.get("company"), 200, name="company")
    prefs = clean_str(body.get("preferences"), 1000, name="preferences")
    notes = clean_str(body.get("notes"), 1000, name="notes")
    conn = db.get_conn()
    try:
        rid = _ins_c(conn, "career_clients",
                     {"user_id": user["id"], "name": name, "phone": phone, "email": email,
                      "company": company, "preferences": prefs, "notes": notes})
        conn.commit()
        return ok({"item": _get_c(conn, "career_clients", rid)}, 201)
    finally:
        conn.close()


def update_career_client(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_clients", user["id"], params)
        fields = {}
        if body.get("preferences") is not None:
            fields["preferences"] = clean_str(body.get("preferences"), 1000, name="preferences")
        if body.get("notes") is not None:
            fields["notes"] = clean_str(body.get("notes"), 1000, name="notes")
        if body.get("last_contact") is not None:
            fields["last_contact"] = clean_date(body.get("last_contact"), "last_contact")
        if fields:
            _upd_c(conn, "career_clients", row["id"], fields)
            conn.commit()
        return ok({"item": _get_c(conn, "career_clients", row["id"])})
    finally:
        conn.close()


def delete_career_client(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_clients", user["id"], params)
        conn.execute("DELETE FROM career_client_interactions WHERE client_id=?", (row["id"],))
        conn.execute("DELETE FROM career_clients WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def add_interaction(h, user, body, query, params):
    kind = clean_enum(body.get("kind"), ("call", "message", "meeting", "email", "other"),
                      "kind", default="call")
    note = clean_str(body.get("note"), 1000, required=True, name="note")
    cdate = clean_date(body.get("contact_date"), "contact_date") or _date.today().isoformat()
    conn = db.get_conn()
    try:
        client = _own_c(conn, "career_clients", user["id"], params)
        rid = _ins_c(conn, "career_client_interactions",
                     {"client_id": client["id"], "user_id": user["id"], "kind": kind,
                      "note": note, "contact_date": cdate})
        conn.execute("UPDATE career_clients SET last_contact=? WHERE id=?", (cdate, client["id"]))
        conn.commit()
        return ok({"item": _get_c(conn, "career_client_interactions", rid)}, 201)
    finally:
        conn.close()


def list_interactions(h, user, body, query, params):
    conn = db.get_conn()
    try:
        client = _own_c(conn, "career_clients", user["id"], params)
        rows = conn.execute("SELECT * FROM career_client_interactions WHERE client_id=? ORDER BY contact_date DESC",
                            (client["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def followup_client(h, user, body, query, params):
    """Schedule a follow-up reminder (user-approved at scheduling time)."""
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_clients", user["id"], params)
        days = clean_int(body.get("days"), "days", minimum=1, maximum=90, default=7)
        run = _date.today() + _td(days=days)
        job_id = _schedule_job(conn, user["id"], "career_client_followup",
                               {"client_id": row["id"], "name": row["name"],
                                "company": row["company"]},
                               run.isoformat() + " 09:00:00", "once")
        conn.commit()
        return ok({"job_id": job_id, "run_at": run.isoformat() + " 09:00:00",
                   "note_bn": "ফলো-আপ রিমাইন্ডার শুধু আপনার তালিকায় আসবে — ক্লায়েন্টকে কিছু পাঠানো হবে না।",
                   "note_en": "Follow-up reminder appears in your list only — nothing is sent to the client."})
    finally:
        conn.close()


# ---------------- 423 tenders ----------------

def list_tenders(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM career_tenders WHERE user_id=? ORDER BY deadline IS NULL, deadline",
                            (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["documents"] = _jl3(d["documents"])
            out.append(d)
        return ok({"items": out,
                   "note_bn": "টেন্ডার এখানে খোঁজা হয় না — আপনি নিজে পাওয়া টেন্ডার ট্র্যাক করুন।",
                   "note_en": "No tenders are searched here — track tenders you find yourself."})
    finally:
        conn.close()


def create_tender(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    org = clean_str(body.get("organisation"), 200, name="organisation")
    deadline = clean_date(body.get("deadline"), "deadline")
    docs = _str_list_c(body, "documents")
    status = clean_enum(body.get("status"), TENDER_STATUSES, "status", default="tracking")
    result = clean_str(body.get("result"), 200, name="result")
    notes = clean_str(body.get("notes"), 1000, name="notes")
    conn = db.get_conn()
    try:
        rid = _ins_c(conn, "career_tenders",
                     {"user_id": user["id"], "title": title, "organisation": org,
                      "deadline": deadline,
                      "documents": _jd3([{"title": d, "done": False} for d in docs]),
                      "status": status, "result": result, "notes": notes})
        conn.commit()
        d = _get_c(conn, "career_tenders", rid)
        d["documents"] = _jl3(d["documents"])
        return ok({"item": d}, 201)
    finally:
        conn.close()


def update_tender(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_tenders", user["id"], params)
        fields = {}
        if body.get("status") is not None:
            fields["status"] = clean_enum(body.get("status"), TENDER_STATUSES, "status")
        if body.get("result") is not None:
            fields["result"] = clean_str(body.get("result"), 200, name="result")
        if body.get("deadline") is not None:
            fields["deadline"] = clean_date(body.get("deadline"), "deadline")
        if fields:
            _upd_c(conn, "career_tenders", row["id"], fields)
            conn.commit()
        d = _get_c(conn, "career_tenders", row["id"])
        d["documents"] = _jl3(d["documents"])
        return ok({"item": d})
    finally:
        conn.close()


def delete_tender(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_tenders", user["id"], params)
        conn.execute("DELETE FROM career_tenders WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def remind_tender(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_tenders", user["id"], params)
        if not row["deadline"]:
            raise ValueError("set a submission deadline first")
        run_date = _dt.strptime(row["deadline"], "%Y-%m-%d").date() - _td(days=3)
        if run_date < _date.today():
            raise ValueError("deadline is too soon — cannot schedule a reminder")
        job_id = _schedule_job(conn, user["id"], "career_tender_deadline",
                               {"tender_id": row["id"], "title": row["title"],
                                "deadline": row["deadline"]},
                               run_date.isoformat() + " 09:00:00", "once")
        conn.commit()
        return ok({"job_id": job_id, "run_at": run_date.isoformat() + " 09:00:00"})
    finally:
        conn.close()


# ---------------- 424 career roadmaps ----------------

def list_career_roadmaps(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM career_roadmaps WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            steps = conn.execute("SELECT * FROM career_roadmap_steps WHERE roadmap_id=? ORDER BY id",
                                 (r["id"],)).fetchall()
            d["steps"] = row_dicts(steps)
            d["done_steps"] = sum(1 for s in steps if s["done"])
            d["total_steps"] = len(steps)
            out.append(d)
        return ok({"items": out})
    finally:
        conn.close()


def create_career_roadmap(h, user, body, query, params):
    target = clean_str(body.get("target_role"), 200, required=True, name="target_role")
    level = clean_str(body.get("current_level"), 100, name="current_level")
    conn = db.get_conn()
    try:
        rid = _ins_c(conn, "career_roadmaps",
                     {"user_id": user["id"], "target_role": target, "current_level": level})
        conn.commit()
        return ok({"item": _get_c(conn, "career_roadmaps", rid)}, 201)
    finally:
        conn.close()


def delete_career_roadmap(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_roadmaps", user["id"], params)
        conn.execute("DELETE FROM career_roadmap_steps WHERE roadmap_id=?", (row["id"],))
        conn.execute("DELETE FROM career_roadmaps WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def add_career_roadmap_step(h, user, body, query, params):
    skill = clean_str(body.get("skill"), 200, required=True, name="skill")
    resource = clean_str(body.get("resource"), 500, name="resource")
    cert = clean_str(body.get("certificate"), 200, name="certificate")
    conn = db.get_conn()
    try:
        rm = _own_c(conn, "career_roadmaps", user["id"], params)
        rid = _ins_c(conn, "career_roadmap_steps",
                     {"roadmap_id": rm["id"], "user_id": user["id"], "skill": skill,
                      "resource": resource, "certificate": cert})
        conn.commit()
        return ok({"item": _get_c(conn, "career_roadmap_steps", rid)}, 201)
    finally:
        conn.close()


def toggle_career_roadmap_step(h, user, body, query, params):
    sid = clean_int(params.get("step_id"), "step_id", minimum=1)
    conn = db.get_conn()
    try:
        rm = _own_c(conn, "career_roadmaps", user["id"], params)
        row = own_row(conn, "career_roadmap_steps", sid, user["id"])
        if row["roadmap_id"] != rm["id"]:
            raise PermissionError("not yours")
        conn.execute("UPDATE career_roadmap_steps SET done=1-done WHERE id=?", (sid,))
        conn.commit()
        return ok({"item": _get_c(conn, "career_roadmap_steps", sid)})
    finally:
        conn.close()


# ---------------- 425 leave & office documents ----------------

def set_leave_allowance(h, user, body, query, params):
    year = clean_int(body.get("year"), "year", minimum=2000, maximum=2100)
    ltype = clean_enum(body.get("leave_type"), LEAVE_TYPES_C, "leave_type", default="annual")
    total = clean_float(body.get("total_days"), "total_days", minimum=0, maximum=365)
    conn = db.get_conn()
    try:
        conn.execute(
            "INSERT INTO career_leave_allowance (user_id, year, leave_type, total_days)"
            " VALUES (?, ?, ?, ?) ON CONFLICT(user_id, year, leave_type) DO UPDATE SET"
            " total_days=excluded.total_days",
            (user["id"], year, ltype, total))
        conn.commit()
        row = conn.execute("SELECT * FROM career_leave_allowance WHERE user_id=? AND year=? AND leave_type=?",
                           (user["id"], year, ltype)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def leave_balance(h, user, body, query, params):
    year = clean_int((query.get("year") or [str(_date.today().year)])[0], "year",
                     minimum=2000, maximum=2100, default=_date.today().year)
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM career_leave_allowance WHERE user_id=? AND year=?",
                            (user["id"], year)).fetchall()
        out = []
        for r in rows:
            used = conn.execute(
                "SELECT COALESCE(SUM(days),0) FROM career_leave_requests WHERE user_id=?"
                " AND leave_type=? AND status IN ('approved','taken')"
                " AND strftime('%Y', start_date)=?",
                (user["id"], r["leave_type"], str(year))).fetchone()[0]
            out.append({"leave_type": r["leave_type"], "total_days": r["total_days"],
                        "used_days": used, "remaining": round(r["total_days"] - used, 1)})
        return ok({"year": year, "balance": out,
                   "note_bn": "ছুটির মোট দিন আপনার নিজের লেখা — অফিসের নিয়ম অনুযায়ী লিখুন।",
                   "note_en": "Total leave days are your own entries — write them per your office rules."})
    finally:
        conn.close()


def list_leave_requests(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM career_leave_requests WHERE user_id=? ORDER BY start_date DESC",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_leave_request(h, user, body, query, params):
    ltype = clean_enum(body.get("leave_type"), LEAVE_TYPES_C, "leave_type", default="annual")
    start = clean_date(body.get("start_date"), "start_date", required=True)
    end = clean_date(body.get("end_date"), "end_date", required=True)
    if end < start:
        raise ValueError("end_date must be on or after start_date")
    days = (_dt.strptime(end, "%Y-%m-%d").date() - _dt.strptime(start, "%Y-%m-%d").date()).days + 1
    status = clean_enum(body.get("status"), LEAVE_REQ_STATUSES, "status", default="pending")
    reason = clean_str(body.get("reason"), 500, name="reason")
    conn = db.get_conn()
    try:
        rid = _ins_c(conn, "career_leave_requests",
                     {"user_id": user["id"], "leave_type": ltype, "start_date": start,
                      "end_date": end, "days": days, "status": status, "reason": reason})
        conn.commit()
        return ok({"item": _get_c(conn, "career_leave_requests", rid)}, 201)
    finally:
        conn.close()


def update_leave_request(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_leave_requests", user["id"], params)
        fields = {}
        if body.get("status") is not None:
            fields["status"] = clean_enum(body.get("status"), LEAVE_REQ_STATUSES, "status")
        if fields:
            _upd_c(conn, "career_leave_requests", row["id"], fields)
            conn.commit()
        return ok({"item": _get_c(conn, "career_leave_requests", row["id"])})
    finally:
        conn.close()


def delete_leave_request(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_leave_requests", user["id"], params)
        conn.execute("DELETE FROM career_leave_requests WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def _office_doc_text(doc_type, fields):
    f = lambda k: fields.get(k) or "[fill in]"
    if doc_type == "leave_application":
        return ("LEAVE APPLICATION\n\nTo: %s\nSubject: %s leave from %s to %s (%s days)\n\n"
                "Dear %s,\n\nI would like to request %s leave from %s to %s. Reason: %s.\n\n"
                "Thank you.\n\n%s\nDate: %s\n" % (
                    f("manager"), f("leave_type"), f("start"), f("end"), f("days"),
                    f("manager"), f("leave_type"), f("start"), f("end"), f("reason"),
                    f("name"), f("date")))
    if doc_type == "experience_certificate":
        return ("EXPERIENCE CERTIFICATE (DRAFT)\n\nThis is to certify that %s worked at %s "
                "as %s from %s to %s.\n\n%s\n%s, %s\n" % (
                    f("name"), f("company"), f("role"), f("from"), f("to"),
                    "Duties: " + f("duties"), f("issuer"), f("date")))
    if doc_type == "noc":
        # (425) This template had 6 %s placeholders but only 5 args
        # (the closing "%s\n%s, %s" needed a 6th) -> TypeError -> 500.
        # The issuer signs and dates it, as in the other templates.
        return ("NO OBJECTION CERTIFICATE (DRAFT)\n\nTo whom it may concern,\n\n"
                "%s has no objection to %s %s.\n\n%s\nDate: %s\n" % (
                    f("company"), f("name"), f("purpose"), f("issuer"), f("date")))
    if doc_type == "resignation":
        return ("RESIGNATION LETTER (DRAFT)\n\nTo: %s\nDate: %s\n\nDear %s,\n\n"
                "I am resigning from my position as %s, effective %s. Reason: %s.\n\n"
                "Thank you for the opportunity.\n\n%s\n" % (
                    f("manager"), f("date"), f("manager"), f("role"), f("last_day"),
                    f("reason"), f("name")))
    if doc_type == "joining_letter":
        return ("JOINING LETTER (DRAFT)\n\nTo: %s\nDate: %s\n\nDear %s,\n\n"
                "I am pleased to accept the position of %s at %s, joining on %s.\n\n"
                "Sincerely,\n%s\n" % (
                    f("manager"), f("date"), f("manager"), f("role"), f("company"),
                    f("joining_date"), f("name")))
    raise ValueError("unknown office document type")


def list_office_docs(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM career_office_docs WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["fields"] = _jl3(d["fields"], {})
            out.append(d)
        return ok({"items": out})
    finally:
        conn.close()


def create_office_doc(h, user, body, query, params):
    doc_type = clean_enum(body.get("doc_type"), OFFICE_DOC_TYPES, "doc_type")
    title = clean_str(body.get("title"), 200, required=True, name="title")
    fields = body.get("fields") or {}
    if isinstance(fields, str):
        try:
            fields = json.loads(fields)
        except ValueError:
            raise ValueError("fields must be a JSON object")
    if not isinstance(fields, dict):
        raise ValueError("fields must be a JSON object")
    clean_fields = {clean_str(str(k), 60, name="field"): clean_str(str(v), 1000, name="field value")
                    for k, v in fields.items()}
    text = _office_doc_text(doc_type, clean_fields)
    status = clean_enum(body.get("status"), ("draft", "ready"), "status", default="draft")
    conn = db.get_conn()
    try:
        rid = _ins_c(conn, "career_office_docs",
                     {"user_id": user["id"], "doc_type": doc_type, "title": title,
                      "fields": _jd3(clean_fields), "body": text, "status": status})
        conn.commit()
        d = _get_c(conn, "career_office_docs", rid)
        d["fields"] = _jl3(d["fields"], {})
        return ok({"item": d,
                   "note_bn": "খসড়া তৈরি হয়েছে — জমা দেওয়া হয়নি।",
                   "note_en": "Draft created — not submitted."}, 201)
    finally:
        conn.close()


def get_office_doc(h, user, body, query, params):
    conn = db.get_conn()
    try:
        d = _own_c(conn, "career_office_docs", user["id"], params)
        d["fields"] = _jl3(d["fields"], {})
        return ok({"item": d})
    finally:
        conn.close()


def delete_office_doc(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_c(conn, "career_office_docs", user["id"], params)
        conn.execute("DELETE FROM career_office_docs WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------- v3 AI intents + preview executors + scheduled actions ----------------

def _exec_job_save(conn, user, payload):
    source = clean_enum(payload.get("source"), JOB_SOURCES, "source", default="bdjobs")
    company = clean_str(payload.get("company"), 200, required=True, name="company")
    role = clean_str(payload.get("role"), 200, required=True, name="role")
    deadline = clean_date(payload.get("deadline"), "deadline")
    cur = conn.execute(
        "INSERT INTO career_saved_jobs (user_id, source, company, role, deadline, url)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (user["id"], source, company, role, deadline,
         clean_str(payload.get("url"), 500, name="url")))
    audit_action(conn, user["id"], "career_job_save", "%s — %s" % (company, role))
    return {"job_id": cur.lastrowid, "company": company, "role": role}


def _exec_invoice_create(conn, user, payload):
    client = clean_str(payload.get("client"), 200, required=True, name="client")
    items = payload.get("items") or []
    if not isinstance(items, list) or not items:
        raise ValueError("items must be a non-empty list")
    out, total = [], 0.0
    for it in items[:50]:
        desc = clean_str(it.get("desc"), 200, required=True, name="item desc")
        amt = clean_float(it.get("amount"), "item amount", minimum=0, maximum=1e12)
        out.append({"desc": desc, "amount": amt})
        total += amt
    due = clean_date(payload.get("due_date"), "due_date")
    cur = conn.execute(
        "INSERT INTO career_invoices (user_id, client, items, total, due_date, payment_method)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (user["id"], client, _jd3(out), round(total, 2), due,
         clean_str(payload.get("payment_method"), 50, name="payment_method")))
    return {"invoice_id": cur.lastrowid, "client": client, "total": round(total, 2)}


def ai_job_save(conn, user_id, message, lang):
    import re as _re
    m = _re.search(r"(\d{4}-\d{2}-\d{2})", message)
    jm = _re.search(r"(.+?)\s+(?:at|@)\s+(.+)", message, _re.I)
    role = company = None
    if jm:
        role = _re.sub(r"(?i)^(save\s+job|save|job)\s*[:\-]?\s*", "", jm.group(1)).strip(" -:।")
        company = _re.sub(r"(?i)\b(deadline|due)\b.*$", "", jm.group(2)).strip(" -:।")
    if not role or not company:
        return {"intent": "career_job_save",
                "reply": ("কোন পদ, কোন কোম্পানি? যেমন: save job Junior Developer at ABC Company deadline 2026-12-20।"
                          if lang == "bn" else
                          "Which role, at which company? E.g. save job Junior Developer at ABC Company deadline 2026-12-20."),
                "sources": [], "preview": None}
    return {"intent": "career_job_save",
            "reply": ("এই চাকরিটি সংরক্ষণ করব? অনুমতি দিলে যোগ হবে।"
                      if lang == "bn" else
                      "Shall I save this job? It will be saved once you approve."),
            "sources": [],
            "preview": {"kind": "career_job_save", "summary": "%s — %s" % (role, company),
                        "payload": {"source": "other", "company": company[:200],
                                    "role": role[:200],
                                    "deadline": m.group(1) if m else None, "url": ""}}}


def ai_invoice_add(conn, user_id, message, lang):
    import re as _re
    m = _re.search(r"invoice\s+(?:for\s+)?(.+?)\s+(\d+(?:\.\d+)?)\s*(?:taka|৳|tk)?\s*$", message, _re.I)
    if not m:
        return {"intent": "career_invoice_add",
                "reply": ("ক্লায়েন্টের নাম ও টাকার অঙ্ক দিন, যেমন: invoice for Karim 5000।"
                          if lang == "bn" else
                          "Give the client name and amount, e.g. invoice for Karim 5000."),
                "sources": [], "preview": None}
    return {"intent": "career_invoice_add",
            "reply": ("এই ইনভয়েসটি বানাব? অনুমতি দিলে তৈরি হবে — পাঠানো হবে না।"
                      if lang == "bn" else
                      "Shall I create this invoice? It will be created once you approve — not sent."),
            "sources": [],
            "preview": {"kind": "career_invoice_create",
                        "summary": "%s — ৳%s" % (m.group(1), m.group(2)),
                        "payload": {"client": m.group(1).strip()[:200],
                                    "items": [{"desc": "Work", "amount": float(m.group(2))}],
                                    "due_date": None, "payment_method": ""}}}


def _sched_job_deadline(conn, user, payload):
    _remind_c(conn, user["id"],
              "চাকরির আবেদনের ডেডলাইন ২ দিন পর: %s — %s (%s) / Job deadline in 2 days: %s — %s (%s)" % (
                  payload.get("role", ""), payload.get("company", ""), payload.get("deadline", ""),
                  payload.get("role", ""), payload.get("company", ""), payload.get("deadline", "")),
              payload.get("deadline"))
    return {"reminded": True, "job_id": payload.get("job_id")}


def _sched_licence_reminder(conn, user, payload):
    _remind_c(conn, user["id"],
              "ট্রেড লাইসেন্সের মেয়াদ %s দিন পর: %s (%s) / Trade licence expires in %s days: %s (%s)" % (
                  payload.get("days_left", ""), payload.get("business_name", ""),
                  payload.get("expiry_date", ""), payload.get("days_left", ""),
                  payload.get("business_name", ""), payload.get("expiry_date", "")),
              payload.get("expiry_date"))
    return {"reminded": True, "licence_id": payload.get("licence_id")}


def _sched_tender_deadline(conn, user, payload):
    _remind_c(conn, user["id"],
              "টেন্ডার জমার ডেডলাইন ৩ দিন পর: %s (%s) / Tender deadline in 3 days: %s (%s)" % (
                  payload.get("title", ""), payload.get("deadline", ""),
                  payload.get("title", ""), payload.get("deadline", "")),
              payload.get("deadline"))
    return {"reminded": True, "tender_id": payload.get("tender_id")}


def _sched_client_followup(conn, user, payload):
    _remind_c(conn, user["id"],
              "ক্লায়েন্ট ফলো-আপ: %s (%s) / Client follow-up: %s (%s)" % (
                  payload.get("name", ""), payload.get("company", ""),
                  payload.get("name", ""), payload.get("company", "")),
              None)
    return {"reminded": True, "client_id": payload.get("client_id")}


def _sched_meeting_reminder_career(conn, user, payload):
    _remind_c(conn, user["id"],
              "মিটিং আগামীকাল: %s (%s %s) / Meeting tomorrow: %s (%s %s)" % (
                  payload.get("title", ""), payload.get("meeting_date", ""),
                  payload.get("start_time", ""), payload.get("title", ""),
                  payload.get("meeting_date", ""), payload.get("start_time", "")),
              payload.get("meeting_date"))
    return {"reminded": True, "meeting_id": payload.get("meeting_id")}


SCHEDULED_ACTIONS = {
    "career_job_deadline": _sched_job_deadline,
    "career_licence_reminder": _sched_licence_reminder,
    "career_tender_deadline": _sched_tender_deadline,
    "career_client_followup": _sched_client_followup,
    "career_meeting_reminder": _sched_meeting_reminder_career,
}

# v3 preview executors (defined here, at the end, so the functions above exist).
PREVIEW_EXECUTORS["career_job_save"] = _exec_job_save
PREVIEW_EXECUTORS["career_invoice_create"] = _exec_invoice_create
