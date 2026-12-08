"""Government / legal / official documents. Category 16, features
376, 377, 378, 379, 380, 381, 382, 383.

Checklist tracker + printable DRAFT forms (preview only, never submitted).
Required-document lists are general public knowledge; every page carries a
"verify with the official office/website" note. NO official fees, dates or
processing times are stated anywhere — none are invented.
"""
import db
import re
from modules._common import (
    ok, err, clean_str, clean_int, clean_date, clean_enum, page_params,
    own_row, audit_action, row_dicts,
)

META = {
    "slug": "govt",
    "title_bn": "সরকারি সেবা ও কাগজপত্র", "title_en": "Government & Documents",
    "group_bn": "সরকারি সেবা", "group_en": "Government",
    "icon": "🏛",
    "features": [376, 377, 378, 379, 380, 381, 382, 383,
                 384, 385, 386, 387, 388, 389, 390, 391, 392, 393, 394, 395,
                 396, 397, 398, 399, 400],
}

VERIFY_BN = "অফিসিয়াল অফিস/ওয়েবসাইটে যাচাই করে নিন — ফি, সময় ও নিয়ম বদলাতে পারে।"
VERIFY_EN = "Verify with the official office/website — fees, times and rules can change."

DOC_TYPES = {
    "nid": {"bn": "জাতীয় পরিচয়পত্র (NID)", "en": "National ID (NID)",
            "req_bn": ["জন্ম নিবন্ধন সনদ", "শিক্ষাগত সনদ (যদি থাকে)", "পিতা/মাতার NID (যদি থাকে)"],
            "req_en": ["Birth registration certificate", "Education certificate (if any)",
                       "Parents' NID (if available)"]},
    "passport": {"bn": "পাসপোর্ট", "en": "Passport",
                 "req_bn": ["NID / জন্ম নিবন্ধন সনদ", "পুরনো পাসপোর্ট (নবায়নের ক্ষেত্রে)", "পাসপোর্ট সাইজ ছবি"],
                 "req_en": ["NID / birth certificate", "Old passport (for renewal)",
                            "Passport-size photo"]},
    "birth_cert": {"bn": "জন্ম নিবন্ধন সনদ", "en": "Birth Certificate",
                   "req_bn": ["হাসপাতালের জন্ম সনদ / টিকা কার্ড", "পিতা/মাতার NID"],
                   "req_en": ["Hospital birth record / vaccination card", "Parents' NID"]},
    "tin": {"bn": "টিআইএন ও আয়কর", "en": "TIN & Income Tax",
            "req_bn": ["NID", "আয়ের প্রমাণ (বেতন স্লিপ/ব্যাংক স্টেটমেন্ট)"],
            "req_en": ["NID", "Proof of income (salary slip / bank statement)"]},
    "khatian": {"bn": "খতিয়ান (CS/RS/BS)", "en": "Khatian (CS/RS/BS)",
                "req_bn": ["দাগ ও খতিয়ান নম্বর", "মৌজার নাম", "দলিলের কপি (যদি থাকে)"],
                "req_en": ["Plot & khatian number", "Mouza name", "Deed copy (if any)"]},
    "namjari": {"bn": "নামজারি / মিউটেশন", "en": "Mutation / Namjari",
                "req_bn": ["দলিল", "খতিয়ান", "খাজনার রসিদ", "NID"],
                "req_en": ["Deed", "Khatian", "Land tax receipt", "NID"]},
    "driving_licence": {"bn": "ড্রাইভিং লাইসেন্স", "en": "Driving Licence",
                        "req_bn": ["NID", "শিক্ষাগত সনদ", "মেডিকেল সার্টিফিকেট (প্রযোজ্য হলে)"],
                        "req_en": ["NID", "Education certificate",
                                   "Medical certificate (if applicable)"]},
    "trade_licence": {"bn": "ট্রেড লাইসেন্স", "en": "Trade Licence",
                      "req_bn": ["NID", "দোকান/অফিসের ভাড়ার চুক্তি", "ব্যবসার ঠিকানা"],
                      "req_en": ["NID", "Shop/office rent agreement", "Business address"]},
    # --- v3 additions (384-400). Required-document lists are general
    # public knowledge; NO fees, dates or processing times are stated.
    "visa": {"bn": "ভিসা আবেদন", "en": "Visa Application",
             "req_bn": ["পাসপোর্ট", "ছবি", "ব্যাংক স্টেটমেন্ট (প্রযোজ্য হলে)", "আমন্ত্রণপত্র/ভর্তির চিঠি (প্রযোজ্য হলে)"],
             "req_en": ["Passport", "Photo", "Bank statement (if applicable)",
                        "Invitation/admission letter (if applicable)"]},
    "police_clearance": {"bn": "পুলিশ ক্লিয়ারেন্স", "en": "Police Clearance Certificate",
                         "req_bn": ["পাসপোর্ট", "NID", "পাসপোর্ট সাইজ ছবি"],
                         "req_en": ["Passport", "NID", "Passport-size photo"]},
    "court_case": {"bn": "আদালতের মামলা", "en": "Court Case",
                   "req_bn": ["মামলার নম্বর", "আইনজীবীর নাম", "আগের আদেশের কপি (যদি থাকে)"],
                   "req_en": ["Case number", "Lawyer's name", "Copy of earlier orders (if any)"]},
    "pension": {"bn": "পেনশন ও অবসর সুবিধা", "en": "Pension & Retirement Benefits",
                "req_bn": ["NID", "চাকরির শেষ বেতনের সনদ", "ব্যাংক হিসাবের তথ্য", "পিপিও (যদি থাকে)"],
                "req_en": ["NID", "Last salary certificate", "Bank account details",
                           "PPO (if any)"]},
    "allowance": {"bn": "সরকারি ভাতা", "en": "Government Allowance",
                  "req_bn": ["NID", "বয়স/অবস্থার প্রমাণ", "ব্যাংক/মোবাইল ব্যাংকিং হিসাব"],
                  "req_en": ["NID", "Proof of age/status", "Bank/mobile-banking account"]},
    "mygov_complaint": {"bn": "মাইগভ / ৩৩৩ অভিযোগ", "en": "MyGov / 333 Complaint",
                        "req_bn": ["NID (প্রযোজ্য হলে)", "অভিযোগের বিবরণ", "প্রমাণের কপি (যদি থাকে)"],
                        "req_en": ["NID (if applicable)", "Complaint details",
                                   "Evidence copies (if any)"]},
    "khajna": {"bn": "খাজনা (ভূমি উন্নয়ন কর)", "en": "Land Development Tax (Khajna)",
               "req_bn": ["খতিয়ান", "দাগ নম্বর", "মৌজার নাম", "আগের খাজনার রসিদ (যদি থাকে)"],
               "req_en": ["Khatian", "Plot number", "Mouza name",
                          "Previous tax receipt (if any)"]},
    "holding_tax": {"bn": "হোল্ডিং ট্যাক্স", "en": "Holding Tax",
                    "req_bn": ["হোল্ডিং নম্বর", "বাড়ির ঠিকানা", "আগের রসিদ (যদি থাকে)"],
                    "req_en": ["Holding number", "House address",
                               "Previous receipt (if any)"]},
    "marriage": {"bn": "বিবাহ নিবন্ধন ও কাবিননামা", "en": "Marriage Registration & Kabin Nama",
                 "req_bn": ["বর ও কনের NID", "সাক্ষীদের NID", "দেনমোহরের পরিমাণ (নিজের লেখা)"],
                 "req_en": ["Bride & groom's NID", "Witnesses' NID",
                            "Denmohor amount (your own entry)"]},
    "death_cert": {"bn": "মৃত্যু সনদ ও ওয়ারিশ সনদ", "en": "Death & Inheritance Certificate",
                   "req_bn": ["মৃত ব্যক্তির NID", "হাসপাতাল/ডাক্তারের সনদ (যদি থাকে)", "ওয়ারিশদের NID"],
                   "req_en": ["Deceased person's NID", "Hospital/doctor certificate (if any)",
                              "Heirs' NID"]},
    "citizenship": {"bn": "নাগরিকত্ব ও চারিত্রিক সনদ", "en": "Citizenship & Character Certificate",
                    "req_bn": ["NID", "জন্ম নিবন্ধন সনদ", "পাসপোর্ট সাইজ ছবি"],
                    "req_en": ["NID", "Birth certificate", "Passport-size photo"]},
    "cert_correction": {"bn": "শিক্ষা সনদ সংশোধন ও সত্যায়ন", "en": "Certificate Correction & Attestation",
                        "req_bn": ["মূল সনদ", "জন্ম নিবন্ধন সনদ", "NID", "সংশোধনের প্রমাণপত্র"],
                        "req_en": ["Original certificate", "Birth certificate", "NID",
                                   "Proof for the correction"]},
    "govt_job": {"bn": "সরকারি চাকরির আবেদন", "en": "Government Job Application",
                 "req_bn": ["শিক্ষাগত সনদ", "NID", "ছবি", "বিজ্ঞপ্তির কপি (নিজের সংরক্ষণ)"],
                 "req_en": ["Education certificates", "NID", "Photo",
                            "Notice copy (your own saved copy)"]},
    "mouza": {"bn": "মৌজা ম্যাপ ও দাগের তথ্য", "en": "Mouza Map & Plot Information",
              "req_bn": ["মৌজার নাম", "দাগ নম্বর", "খতিয়ান নম্বর"],
              "req_en": ["Mouza name", "Plot number", "Khatian number"]},
    "legal_aid": {"bn": "আইনি সহায়তা ও ভোক্তা অভিযোগ", "en": "Legal Aid & Consumer Complaint",
                  "req_bn": ["অভিযোগের বিবরণ", "প্রমাণের কপি", "NID (প্রযোজ্য হলে)"],
                  "req_en": ["Complaint details", "Evidence copies", "NID (if applicable)"]},
    "vehicle": {"bn": "গাড়ির রেজিস্ট্রেশন ও ফিটনেস (BRTA)", "en": "Vehicle Registration & Fitness (BRTA)",
                "req_bn": ["NID", "গাড়ির কাগজপত্র", "ফিটনেস সার্টিফিকেট", "ট্যাক্স টোকেন"],
                "req_en": ["NID", "Vehicle papers", "Fitness certificate", "Tax token"]},
    "expatriate": {"bn": "প্রবাসী সেবা (BMET)", "en": "Expatriate Services (BMET)",
                   "req_bn": ["পাসপোর্ট", "NID", "ভিসার কপি", "মেডিকেল সার্টিফিকেট (প্রযোজ্য হলে)"],
                   "req_en": ["Passport", "NID", "Visa copy",
                              "Medical certificate (if applicable)"]},
}

STATUSES = ["not-started", "applied", "received"]

TABLES = [
    """CREATE TABLE IF NOT EXISTS govt_docs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        doc_type TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'not-started',
        expiry_date TEXT, ref_number TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE(user_id, doc_type)
    )""",
    """CREATE TABLE IF NOT EXISTS govt_profile (
        user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
        full_name TEXT NOT NULL DEFAULT '', father_name TEXT NOT NULL DEFAULT '',
        mother_name TEXT NOT NULL DEFAULT '', dob TEXT, address TEXT NOT NULL DEFAULT '',
        phone TEXT NOT NULL DEFAULT '', updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS govt_drafts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        doc_type TEXT NOT NULL, title TEXT NOT NULL, content TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    # --- v3 additions (384-400) ---
    """CREATE TABLE IF NOT EXISTS govt_cases (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        case_number TEXT NOT NULL DEFAULT '',
        court TEXT NOT NULL DEFAULT '',
        next_hearing TEXT,
        lawyer TEXT NOT NULL DEFAULT '',
        fees_paid REAL,
        status TEXT NOT NULL DEFAULT 'ongoing',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS govt_land (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        kind TEXT NOT NULL DEFAULT 'khajna',
        plot_no TEXT NOT NULL DEFAULT '',
        mouza TEXT NOT NULL DEFAULT '',
        holding_no TEXT NOT NULL DEFAULT '',
        tax_year TEXT NOT NULL DEFAULT '',
        amount_paid REAL,
        due_date TEXT,
        status TEXT NOT NULL DEFAULT 'unpaid',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS govt_apps (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        service_type TEXT NOT NULL DEFAULT 'visa',
        ref_number TEXT NOT NULL DEFAULT '',
        applied_date TEXT,
        status TEXT NOT NULL DEFAULT 'submitted',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS govt_complaints (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        channel TEXT NOT NULL DEFAULT '333',
        subject TEXT NOT NULL DEFAULT '',
        tracking_no TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'filed',
        draft TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS govt_vehicles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        reg_no TEXT NOT NULL DEFAULT '',
        vehicle_type TEXT NOT NULL DEFAULT '',
        fitness_expiry TEXT,
        tax_token_expiry TEXT,
        owner_name TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS govt_family_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        record_type TEXT NOT NULL DEFAULT 'marriage',
        person_name TEXT NOT NULL DEFAULT '',
        record_date TEXT,
        ref_number TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS govt_expat (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        country TEXT NOT NULL DEFAULT '',
        bmet_reg_no TEXT NOT NULL DEFAULT '',
        steps TEXT NOT NULL DEFAULT '[]',
        status TEXT NOT NULL DEFAULT 'preparing',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS govt_pension (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        person_name TEXT NOT NULL DEFAULT '',
        service_years REAL,
        last_basic_pay REAL,
        monthly_received REAL,
        life_verification_date TEXT,
        status TEXT NOT NULL DEFAULT 'active',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS govt_pension_checks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pension_id INTEGER NOT NULL REFERENCES govt_pension(id) ON DELETE CASCADE,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        month TEXT NOT NULL,
        received INTEGER NOT NULL DEFAULT 0,
        amount REAL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]

ROUTES = [
    # --- v3 additions (specific routes first) ---
    ("GET", "/api/v2/govt/visa/kit", "visa_kit"),
    ("POST", "/api/v2/govt/visa/kit/start", "visa_kit_start"),
    ("POST", "/api/v2/govt/land/{id}/payment-draft", "land_payment_draft"),
    ("POST", "/api/v2/govt/land/{id}/remind", "land_remind"),
    ("GET", "/api/v2/govt/expiring", "expiring_all"),
    ("GET", "/api/v2/govt/cases", "list_cases"),
    ("POST", "/api/v2/govt/cases", "create_case"),
    ("GET", "/api/v2/govt/cases/{id}", "get_case"),
    ("PUT", "/api/v2/govt/cases/{id}", "update_case"),
    ("DELETE", "/api/v2/govt/cases/{id}", "delete_case"),
    ("POST", "/api/v2/govt/cases/{id}/remind", "remind_case"),
    ("GET", "/api/v2/govt/land", "list_land"),
    ("POST", "/api/v2/govt/land", "create_land"),
    ("PUT", "/api/v2/govt/land/{id}", "update_land"),
    ("DELETE", "/api/v2/govt/land/{id}", "delete_land"),
    ("GET", "/api/v2/govt/applications", "list_apps"),
    ("POST", "/api/v2/govt/applications", "create_app"),
    ("PUT", "/api/v2/govt/applications/{id}", "update_app"),
    ("DELETE", "/api/v2/govt/applications/{id}", "delete_app"),
    ("GET", "/api/v2/govt/complaints", "list_complaints"),
    ("POST", "/api/v2/govt/complaints", "create_complaint"),
    ("PUT", "/api/v2/govt/complaints/{id}", "update_complaint"),
    ("DELETE", "/api/v2/govt/complaints/{id}", "delete_complaint"),
    ("GET", "/api/v2/govt/vehicles/expiring", "vehicles_expiring"),
    ("GET", "/api/v2/govt/vehicles", "list_vehicles"),
    ("POST", "/api/v2/govt/vehicles", "create_vehicle"),
    ("PUT", "/api/v2/govt/vehicles/{id}", "update_vehicle"),
    ("DELETE", "/api/v2/govt/vehicles/{id}", "delete_vehicle"),
    ("POST", "/api/v2/govt/vehicles/{id}/remind", "remind_vehicle"),
    ("GET", "/api/v2/govt/family-records", "list_family_records"),
    ("POST", "/api/v2/govt/family-records", "create_family_record"),
    ("DELETE", "/api/v2/govt/family-records/{id}", "delete_family_record"),
    ("GET", "/api/v2/govt/expat", "list_expat"),
    ("POST", "/api/v2/govt/expat", "create_expat"),
    ("PUT", "/api/v2/govt/expat/{id}", "update_expat"),
    ("DELETE", "/api/v2/govt/expat/{id}", "delete_expat"),
    ("GET", "/api/v2/govt/pension", "list_pension"),
    ("POST", "/api/v2/govt/pension", "create_pension"),
    ("DELETE", "/api/v2/govt/pension/{id}", "delete_pension"),
    ("POST", "/api/v2/govt/pension/{id}/checks", "add_pension_check"),
    ("GET", "/api/v2/govt/pension/{id}/checks", "list_pension_checks"),
    ("GET", "/api/v2/govt/checklist", "checklist"),
    ("GET", "/api/v2/govt/docs", "list_docs"),
    ("POST", "/api/v2/govt/docs", "create_doc"),
    ("GET", "/api/v2/govt/docs/{id}", "get_doc"),
    ("PUT", "/api/v2/govt/docs/{id}", "update_doc"),
    ("DELETE", "/api/v2/govt/docs/{id}", "delete_doc"),
    ("GET", "/api/v2/govt/profile", "get_profile"),
    ("PUT", "/api/v2/govt/profile", "save_profile"),
    ("GET", "/api/v2/govt/drafts", "list_drafts"),
    ("POST", "/api/v2/govt/drafts", "create_draft"),
    ("GET", "/api/v2/govt/drafts/{id}", "get_draft"),
    ("DELETE", "/api/v2/govt/drafts/{id}", "delete_draft"),
]


def _doc_info(doc_type, lang):
    d = DOC_TYPES[doc_type]
    key = "req_bn" if lang == "bn" else "req_en"
    return {"type": doc_type, "name": d["bn"] if lang == "bn" else d["en"],
            "required_docs": d[key]}


def checklist(h, user, body, query, params):
    lang = (user.get("lang") or "bn")
    conn = db.get_conn()
    try:
        rows = {r["doc_type"]: dict(r) for r in conn.execute(
            "SELECT * FROM govt_docs WHERE user_id=?", (user["id"],)).fetchall()}
        out = []
        for t in DOC_TYPES:
            info = _doc_info(t, lang)
            r = rows.get(t)
            out.append({**info,
                        "status": r["status"] if r else "not-started",
                        "expiry_date": r["expiry_date"] if r else None,
                        "ref_number": r["ref_number"] if r else "",
                        "id": r["id"] if r else None,
                        "expiring_soon": bool(r and r["expiry_date"] and
                                              r["expiry_date"] <= _soon_date(conn))})
        return ok({"checklist": out, "verify_bn": VERIFY_BN, "verify_en": VERIFY_EN})
    finally:
        conn.close()


def _soon_date(conn):
    # expiry within 60 days, computed in SQL by the caller via date()
    r = conn.execute("SELECT date('now', '+60 days') d").fetchone()
    return r["d"]


def list_docs(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM govt_docs WHERE user_id=? ORDER BY doc_type",
                            (user["id"],)).fetchall()
        return ok({"docs": row_dicts(rows), "verify_bn": VERIFY_BN, "verify_en": VERIFY_EN})
    finally:
        conn.close()


def create_doc(h, user, body, query, params):
    doc_type = clean_enum(body.get("doc_type"), list(DOC_TYPES), name="doc_type")
    status = clean_enum(body.get("status"), STATUSES, name="status", default="not-started")
    expiry = clean_date(body.get("expiry_date"), name="expiry_date")
    ref = clean_str(body.get("ref_number"), 100, name="ref_number")
    notes = clean_str(body.get("notes"), 500, name="notes")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO govt_docs (user_id, doc_type, status, expiry_date, ref_number, notes) "
            "VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT(user_id, doc_type) DO UPDATE SET "
            "status=excluded.status, expiry_date=excluded.expiry_date, "
            "ref_number=excluded.ref_number, notes=excluded.notes, updated_at=datetime('now')",
            (user["id"], doc_type, status, expiry, ref, notes))
        audit_action(conn, user["id"], "govt_doc_save", doc_type)
        conn.commit()
        row = conn.execute("SELECT * FROM govt_docs WHERE user_id=? AND doc_type=?",
                           (user["id"], doc_type)).fetchone()
        return ok({"doc": dict(row)}, 201)
    finally:
        conn.close()


def get_doc(h, user, body, query, params):
    did = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        return ok({"doc": own_row(conn, "govt_docs", did, user["id"])})
    finally:
        conn.close()


def update_doc(h, user, body, query, params):
    did = clean_int(params.get("id"), "id")
    status = clean_enum(body.get("status"), STATUSES, name="status")
    expiry = clean_date(body.get("expiry_date"), name="expiry_date")
    ref = clean_str(body.get("ref_number"), 100, name="ref_number")
    notes = clean_str(body.get("notes"), 500, name="notes")
    conn = db.get_conn()
    try:
        own_row(conn, "govt_docs", did, user["id"])
        conn.execute("UPDATE govt_docs SET status=?, expiry_date=?, ref_number=?, notes=?, "
                     "updated_at=datetime('now') WHERE id=?",
                     (status, expiry, ref, notes, did))
        audit_action(conn, user["id"], "govt_doc_update", "id=%d" % did)
        conn.commit()
        row = conn.execute("SELECT * FROM govt_docs WHERE id=?", (did,)).fetchone()
        return ok({"doc": dict(row)})
    finally:
        conn.close()


def delete_doc(h, user, body, query, params):
    did = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        own_row(conn, "govt_docs", did, user["id"])
        conn.execute("DELETE FROM govt_docs WHERE id=?", (did,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


def get_profile(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = conn.execute("SELECT * FROM govt_profile WHERE user_id=?", (user["id"],)).fetchone()
        return ok({"profile": dict(row) if row else {}})
    finally:
        conn.close()


def save_profile(h, user, body, query, params):
    full_name = clean_str(body.get("full_name"), 200, name="full_name")
    father = clean_str(body.get("father_name"), 200, name="father_name")
    mother = clean_str(body.get("mother_name"), 200, name="mother_name")
    dob = clean_date(body.get("dob"), name="dob")
    address = clean_str(body.get("address"), 500, name="address")
    phone = clean_str(body.get("phone"), 20, name="phone")
    conn = db.get_conn()
    try:
        conn.execute(
            "INSERT INTO govt_profile (user_id, full_name, father_name, mother_name, dob, "
            "address, phone) VALUES (?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET full_name=excluded.full_name, "
            "father_name=excluded.father_name, mother_name=excluded.mother_name, "
            "dob=excluded.dob, address=excluded.address, phone=excluded.phone, "
            "updated_at=datetime('now')",
            (user["id"], full_name, father, mother, dob, address, phone))
        audit_action(conn, user["id"], "govt_profile_save", "")
        conn.commit()
        row = conn.execute("SELECT * FROM govt_profile WHERE user_id=?", (user["id"],)).fetchone()
        return ok({"profile": dict(row)})
    finally:
        conn.close()


def _draft_text(profile, doc_type, lang):
    d = DOC_TYPES[doc_type]
    name = d["bn"] if lang == "bn" else d["en"]
    blank = "________ (পূরণ করুন)" if lang == "bn" else "________ (fill in)"
    def v(x):
        return x or blank
    if lang == "bn":
        lines = ["[খসড়া — জমা দেওয়ার জন্য নয় / DRAFT — NOT FOR SUBMISSION]",
                 "আবেদনপত্রের খসড়া: " + name,
                 "নাম: " + v(profile.get("full_name")),
                 "পিতার নাম: " + v(profile.get("father_name")),
                 "মাতার নাম: " + v(profile.get("mother_name")),
                 "জন্ম তারিখ: " + v(profile.get("dob")),
                 "ঠিকানা: " + v(profile.get("address")),
                 "ফোন: " + v(profile.get("phone")),
                 "",
                 "প্রয়োজনীয় কাগজপত্র: " + "; ".join(d["req_bn"]),
                 VERIFY_BN]
    else:
        lines = ["[DRAFT — NOT FOR SUBMISSION]",
                 "Application draft: " + name,
                 "Name: " + v(profile.get("full_name")),
                 "Father's name: " + v(profile.get("father_name")),
                 "Mother's name: " + v(profile.get("mother_name")),
                 "Date of birth: " + v(profile.get("dob")),
                 "Address: " + v(profile.get("address")),
                 "Phone: " + v(profile.get("phone")),
                 "",
                 "Documents usually needed: " + "; ".join(d["req_en"]),
                 VERIFY_EN]
    return "\n".join(lines)


def list_drafts(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM govt_drafts WHERE user_id=? ORDER BY id DESC "
                            "LIMIT ? OFFSET ?", (user["id"], limit, offset)).fetchall()
        return ok({"drafts": row_dicts(rows)})
    finally:
        conn.close()


def create_draft(h, user, body, query, params):
    doc_type = clean_enum(body.get("doc_type"), list(DOC_TYPES), name="doc_type")
    lang = user.get("lang") or "bn"
    conn = db.get_conn()
    try:
        prof = conn.execute("SELECT * FROM govt_profile WHERE user_id=?", (user["id"],)).fetchone()
        profile = dict(prof) if prof else {}
        content = _draft_text(profile, doc_type, lang)
        title = ("খসড়া: " if lang == "bn" else "Draft: ") + DOC_TYPES[doc_type]["bn" if lang == "bn" else "en"]
        cur = conn.execute("INSERT INTO govt_drafts (user_id, doc_type, title, content) "
                           "VALUES (?, ?, ?, ?)", (user["id"], doc_type, title, content))
        audit_action(conn, user["id"], "govt_draft_create", doc_type)
        conn.commit()
        row = conn.execute("SELECT * FROM govt_drafts WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"draft": dict(row)}, 201)
    finally:
        conn.close()


def get_draft(h, user, body, query, params):
    did = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        return ok({"draft": own_row(conn, "govt_drafts", did, user["id"])})
    finally:
        conn.close()


def delete_draft(h, user, body, query, params):
    did = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        own_row(conn, "govt_drafts", did, user["id"])
        conn.execute("DELETE FROM govt_drafts WHERE id=?", (did,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


# ---------------- AI intents ----------------
AI_INTENTS = [
    {"name": "govt_checklist", "bn": ["কাগজপত্র", "ডকুমেন্ট চেকলিস্ট", "এনআইডি", "পাসপোর্ট"],
     "en": ["document checklist", "my documents", "nid", "passport"],
     "fn": "ai_checklist"},
    {"name": "govt_doc_status", "bn": ["কাগজের অবস্থা বদলাও", "ডকুমেন্ট আপডেট", "পেয়েছি"],
     "en": ["update my document status", "received my", "i received", "i got my"],
     "fn": "ai_doc_status"},
    {"name": "govt_case_add", "bn": ["মামলা যোগ", "নতুন মামলা"],
     "en": ["add a case", "add case", "new case", "court case"], "fn": "ai_case_add"},
    {"name": "govt_expiring", "bn": ["সরকারি কাগজের মেয়াদ", "কাগজের মেয়াদ"],
     "en": ["government documents expiring", "govt documents expiring", "documents expiring", "my documents expiry"], "fn": "ai_expiring"},
]


def ai_checklist(conn, user_id, message, lang):
    # An expiry STATEMENT ("my passport expires 2030-01-15") is not
    # a checklist question — it belongs to the travel document intent
    # (155), which saves the passport with that expiry date. Yield
    # (return None) so the dispatcher reaches it. Bare "passport" /
    # "I received my passport" still get the checklist (f5b pins that
    # shadowing), since they carry no expiry date.
    low = str(message).lower()
    if re.search(r"\d{4}-\d{2}-\d{2}", message) and any(
            w in low for w in ("expir", "মেয়াদ")):
        return None
    rows = conn.execute("SELECT doc_type, status, expiry_date FROM govt_docs WHERE user_id=?",
                        (user_id,)).fetchall()
    by_type = {r["doc_type"]: r for r in rows}
    lines = []
    for t, d in DOC_TYPES.items():
        r = by_type.get(t)
        st = r["status"] if r else "not-started"
        exp = (" — মেয়াদ: %s" % r["expiry_date"]) if (r and r["expiry_date"]) else ""
        lines.append("%s: %s%s" % (d["bn"] if lang == "bn" else d["en"], st, exp))
    reply = ("আপনার কাগজপত্রের অবস্থা:\n" if lang == "bn" else "Your document checklist:\n") \
        + "\n".join(lines) + "\n" + (VERIFY_BN if lang == "bn" else VERIFY_EN)
    return {"intent": "govt_checklist", "reply": reply, "sources": [], "preview": None}


def ai_doc_status(conn, user_id, message, lang):
    low = message.lower()
    dtype = None
    for t, d in DOC_TYPES.items():
        if t.replace("_", " ") in low or d["en"].lower() in low or d["bn"] in message:
            dtype = t
            break
    status = "received" if ("পেয়েছি" in message or "received" in low or "got it" in low
                           or "got my" in low or "i got" in low) \
        else "applied" if ("আবেদন" in message or "applied" in low) else None
    if not dtype or not status:
        return {"intent": "govt_doc_status",
                "reply": ("কোন কাগজ, আর অবস্থা কী — যেমন: 'পাসপোর্ট পেয়েছি'।"
                          if lang == "bn" else
                          "Which document, and what status — e.g. 'I received my passport'."),
                "sources": [], "preview": None}
    summary = ("অবস্থা বদলাব: %s → %s। অনুমতি দিলে হবে।"
               if lang == "bn" else
               "Update status: %s → %s. Only after you approve.") % (dtype, status)
    return {"intent": "govt_doc_status", "reply": summary, "sources": [],
            "preview": {"kind": "govt_doc_status", "summary": summary,
                        "payload": {"doc_type": dtype, "status": status}}}


def _exec_doc_status(conn, user, payload):
    doc_type = clean_enum(payload.get("doc_type"), list(DOC_TYPES), name="doc_type")
    status = clean_enum(payload.get("status"), STATUSES, name="status")
    conn.execute(
        "INSERT INTO govt_docs (user_id, doc_type, status) VALUES (?, ?, ?) "
        "ON CONFLICT(user_id, doc_type) DO UPDATE SET status=excluded.status, "
        "updated_at=datetime('now')", (user["id"], doc_type, status))
    row = conn.execute("SELECT * FROM govt_docs WHERE user_id=? AND doc_type=?",
                       (user["id"], doc_type)).fetchone()
    return {"doc": dict(row)}


PREVIEW_EXECUTORS = {"govt_doc_status": _exec_doc_status}


# ================= v3 additions: features 384-400 =================
# Full local half: trackers, checklists, drafts from the user's own
# profile/data, user-entered records. The live half (portal status
# checks, online filing, appointment slots, fee lookups) needs the
# official portal and is NOT faked — every page says so, and every
# official value (fee, date, rule) is user-entered only.
import json as _json
from datetime import date as _date, datetime as _dt, timedelta as _td

from modules._common import clean_float as _clean_float
from modules._common import schedule_job as _schedule_job

CASE_STATUSES = ("ongoing", "hearing_done", "judgement", "closed")
LAND_KINDS = ("khajna", "holding_tax", "mouza")
LAND_STATUSES = ("unpaid", "paid", "partial")
APP_SERVICES = ("visa", "police_clearance", "pension", "allowance",
                "govt_job", "cert_correction", "mygov_complaint", "expatriate", "other")
APP_STATUSES = ("submitted", "processing", "approved", "rejected", "need_info")
COMPLAINT_CHANNELS = ("333", "consumer", "legal_aid", "gd", "other")
COMPLAINT_STATUSES = ("filed", "in_progress", "resolved", "closed")
FAMILY_TYPES = ("marriage", "death", "citizenship", "character")
EXPAT_STATUSES = ("preparing", "registered", "abroad", "returned")
PENSION_STATUSES = ("active", "paused", "ended")


def _jl2(s):
    try:
        v = _json.loads(s or "")
        return v if isinstance(v, list) else []
    except (ValueError, TypeError):
        return []


def _jd2(v):
    return _json.dumps(v, ensure_ascii=False)


def _own_g(conn, table, user_id, params):
    return own_row(conn, table, clean_int(params.get("id"), "id", minimum=1), user_id)


def _ins(conn, table, data):
    cols = ", ".join(data.keys())
    cur = conn.execute("INSERT INTO %s (%s) VALUES (%s)" % (table, cols, ", ".join("?" * len(data))),
                       tuple(data.values()))
    return cur.lastrowid


def _get(conn, table, rid):
    return dict(conn.execute("SELECT * FROM %s WHERE id=?" % table, (rid,)).fetchone())


def _upd(conn, table, rid, fields):
    sets = ", ".join("%s=?" % k for k in fields)
    conn.execute("UPDATE %s SET %s WHERE id=?" % (table, sets), (*fields.values(), rid))


def _remind_g(conn, user_id, title, due_at):
    conn.execute("INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
                 (user_id, title, due_at))
    audit_action(conn, user_id, "govt_scheduled_reminder", title[:200])


def _opt_float(body, key):
    v = body.get(key)
    if v in (None, ""):
        return None
    return _clean_float(v, key, minimum=0, maximum=1e12)


# ---------------- 386 court cases ----------------

def list_cases(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM govt_cases WHERE user_id=? ORDER BY next_hearing IS NULL, next_hearing",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows),
                   "note_bn": "শুনানির তারিখ আপনার নিজের লেখা — আদালতের পোর্টাল থেকে আনা হয় না।",
                   "note_en": "Hearing dates are your own entries — never fetched from any court portal."})
    finally:
        conn.close()


def create_case(h, user, body, query, params):
    case_no = clean_str(body.get("case_number"), 100, required=True, name="case_number")
    court = clean_str(body.get("court"), 200, name="court")
    hearing = clean_date(body.get("next_hearing"), "next_hearing")
    lawyer = clean_str(body.get("lawyer"), 200, name="lawyer")
    fees = _opt_float(body, "fees_paid")
    status = clean_enum(body.get("status"), CASE_STATUSES, "status", default="ongoing")
    notes = clean_str(body.get("notes"), 1000, name="notes")
    conn = db.get_conn()
    try:
        rid = _ins(conn, "govt_cases",
                   {"user_id": user["id"], "case_number": case_no, "court": court,
                    "next_hearing": hearing, "lawyer": lawyer, "fees_paid": fees,
                    "status": status, "notes": notes})
        conn.commit()
        return ok({"item": _get(conn, "govt_cases", rid)}, 201)
    finally:
        conn.close()


def get_case(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"item": _own_g(conn, "govt_cases", user["id"], params)})
    finally:
        conn.close()


def update_case(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_g(conn, "govt_cases", user["id"], params)
        fields = {}
        if body.get("case_number") is not None:
            fields["case_number"] = clean_str(body.get("case_number"), 100, name="case_number") or row["case_number"]
        if body.get("court") is not None:
            fields["court"] = clean_str(body.get("court"), 200, name="court")
        if body.get("next_hearing") is not None:
            fields["next_hearing"] = clean_date(body.get("next_hearing"), "next_hearing")
        if body.get("lawyer") is not None:
            fields["lawyer"] = clean_str(body.get("lawyer"), 200, name="lawyer")
        if body.get("fees_paid") is not None:
            fields["fees_paid"] = _opt_float(body, "fees_paid")
        if body.get("status") is not None:
            fields["status"] = clean_enum(body.get("status"), CASE_STATUSES, "status")
        if body.get("notes") is not None:
            fields["notes"] = clean_str(body.get("notes"), 1000, name="notes")
        if fields:
            _upd(conn, "govt_cases", row["id"], fields)
            conn.commit()
        return ok({"item": _get(conn, "govt_cases", row["id"])})
    finally:
        conn.close()


def delete_case(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_g(conn, "govt_cases", user["id"], params)
        conn.execute("DELETE FROM govt_cases WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def remind_case(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_g(conn, "govt_cases", user["id"], params)
        if not row["next_hearing"]:
            raise ValueError("set the next hearing date first")
        run_date = _dt.strptime(row["next_hearing"], "%Y-%m-%d").date() - _td(days=1)
        if run_date < _date.today():
            raise ValueError("hearing date is too soon — cannot schedule a reminder")
        job_id = _schedule_job(conn, user["id"], "govt_hearing_reminder",
                               {"case_id": row["id"], "case_number": row["case_number"],
                                "court": row["court"], "next_hearing": row["next_hearing"]},
                               run_date.isoformat() + " 09:00:00", "once")
        conn.commit()
        return ok({"job_id": job_id, "run_at": run_date.isoformat() + " 09:00:00",
                   "note_bn": "শুনানির আগের দিন রিমাইন্ডার আসবে — শুধু আপনার রিমাইন্ডার তালিকায়।",
                   "note_en": "Reminder fires the day before the hearing — in your reminders list only."})
    finally:
        conn.close()


# ---------------- 390/391/397 land ----------------

def list_land(h, user, body, query, params):
    kind = (query.get("kind") or [""])[0]
    conn = db.get_conn()
    try:
        if kind in LAND_KINDS:
            rows = conn.execute("SELECT * FROM govt_land WHERE user_id=? AND kind=? ORDER BY id DESC",
                                (user["id"], kind)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM govt_land WHERE user_id=? ORDER BY id DESC",
                                (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows),
                   "note_bn": "খাজনা/হোল্ডিং ট্যাক্সের পরিমাণ অ্যাপ জানে না — আপনার রসিদের অঙ্ক লিখুন।",
                   "note_en": "The app does not know any tax amount — enter the figure from your receipt."})
    finally:
        conn.close()


def create_land(h, user, body, query, params):
    kind = clean_enum(body.get("kind"), LAND_KINDS, "kind", default="khajna")
    plot = clean_str(body.get("plot_no"), 100, name="plot_no")
    mouza = clean_str(body.get("mouza"), 100, name="mouza")
    holding = clean_str(body.get("holding_no"), 100, name="holding_no")
    tax_year = clean_str(body.get("tax_year"), 20, name="tax_year")
    amount = _opt_float(body, "amount_paid")
    due = clean_date(body.get("due_date"), "due_date")
    status = clean_enum(body.get("status"), LAND_STATUSES, "status", default="unpaid")
    notes = clean_str(body.get("notes"), 500, name="notes")
    conn = db.get_conn()
    try:
        rid = _ins(conn, "govt_land",
                   {"user_id": user["id"], "kind": kind, "plot_no": plot, "mouza": mouza,
                    "holding_no": holding, "tax_year": tax_year, "amount_paid": amount,
                    "due_date": due, "status": status, "notes": notes})
        conn.commit()
        return ok({"item": _get(conn, "govt_land", rid)}, 201)
    finally:
        conn.close()


def update_land(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_g(conn, "govt_land", user["id"], params)
        fields = {}
        if body.get("status") is not None:
            fields["status"] = clean_enum(body.get("status"), LAND_STATUSES, "status")
        if body.get("amount_paid") is not None:
            fields["amount_paid"] = _opt_float(body, "amount_paid")
        if body.get("due_date") is not None:
            fields["due_date"] = clean_date(body.get("due_date"), "due_date")
        if body.get("notes") is not None:
            fields["notes"] = clean_str(body.get("notes"), 500, name="notes")
        if fields:
            _upd(conn, "govt_land", row["id"], fields)
            conn.commit()
        return ok({"item": _get(conn, "govt_land", row["id"])})
    finally:
        conn.close()


def delete_land(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_g(conn, "govt_land", user["id"], params)
        conn.execute("DELETE FROM govt_land WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------- 384/385/387/388/396/400 applications tracker ----------------

def list_apps(h, user, body, query, params):
    stype = (query.get("service_type") or [""])[0]
    conn = db.get_conn()
    try:
        if stype in APP_SERVICES:
            rows = conn.execute("SELECT * FROM govt_apps WHERE user_id=? AND service_type=? ORDER BY id DESC",
                                (user["id"], stype)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM govt_apps WHERE user_id=? ORDER BY id DESC",
                                (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows),
                   "note_bn": "স্ট্যাটাস আপনার নিজের আপডেট — অফিসিয়াল পোর্টাল থেকে যাচাই করা হয় না।",
                   "note_en": "Status is updated by you — never checked against any official portal."})
    finally:
        conn.close()


def create_app(h, user, body, query, params):
    stype = clean_enum(body.get("service_type"), APP_SERVICES, "service_type")
    ref = clean_str(body.get("ref_number"), 100, name="ref_number")
    applied = clean_date(body.get("applied_date"), "applied_date")
    status = clean_enum(body.get("status"), APP_STATUSES, "status", default="submitted")
    notes = clean_str(body.get("notes"), 1000, name="notes")
    conn = db.get_conn()
    try:
        rid = _ins(conn, "govt_apps",
                   {"user_id": user["id"], "service_type": stype, "ref_number": ref,
                    "applied_date": applied, "status": status, "notes": notes})
        conn.commit()
        return ok({"item": _get(conn, "govt_apps", rid)}, 201)
    finally:
        conn.close()


def update_app(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_g(conn, "govt_apps", user["id"], params)
        fields = {}
        if body.get("status") is not None:
            fields["status"] = clean_enum(body.get("status"), APP_STATUSES, "status")
        if body.get("ref_number") is not None:
            fields["ref_number"] = clean_str(body.get("ref_number"), 100, name="ref_number")
        if body.get("notes") is not None:
            fields["notes"] = clean_str(body.get("notes"), 1000, name="notes")
        if fields:
            _upd(conn, "govt_apps", row["id"], fields)
            conn.commit()
        return ok({"item": _get(conn, "govt_apps", row["id"])})
    finally:
        conn.close()


def delete_app(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_g(conn, "govt_apps", user["id"], params)
        conn.execute("DELETE FROM govt_apps WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------- 389/398 complaints ----------------

def list_complaints(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM govt_complaints WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows),
                   "note_bn": "অভিযোগের খসড়া মাত্র — কোথাও জমা দেওয়া হয় না। ৩৩৩-এ ফোন করতে হলে নিজে কল করুন।",
                   "note_en": "Complaint drafts only — never submitted anywhere. To call 333, call it yourself."})
    finally:
        conn.close()


def create_complaint(h, user, body, query, params):
    channel = clean_enum(body.get("channel"), COMPLAINT_CHANNELS, "channel", default="333")
    subject = clean_str(body.get("subject"), 200, required=True, name="subject")
    tracking = clean_str(body.get("tracking_no"), 100, name="tracking_no")
    status = clean_enum(body.get("status"), COMPLAINT_STATUSES, "status", default="filed")
    draft = clean_str(body.get("draft"), 5000, name="draft")
    notes = clean_str(body.get("notes"), 500, name="notes")
    conn = db.get_conn()
    try:
        rid = _ins(conn, "govt_complaints",
                   {"user_id": user["id"], "channel": channel, "subject": subject,
                    "tracking_no": tracking, "status": status, "draft": draft, "notes": notes})
        conn.commit()
        return ok({"item": _get(conn, "govt_complaints", rid),
                   "note_bn": "খসড়া তৈরি হয়েছে — জমা দেওয়া হয়নি।",
                   "note_en": "Draft created — not submitted."}, 201)
    finally:
        conn.close()


def update_complaint(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_g(conn, "govt_complaints", user["id"], params)
        fields = {}
        if body.get("status") is not None:
            fields["status"] = clean_enum(body.get("status"), COMPLAINT_STATUSES, "status")
        if body.get("tracking_no") is not None:
            fields["tracking_no"] = clean_str(body.get("tracking_no"), 100, name="tracking_no")
        if body.get("draft") is not None:
            fields["draft"] = clean_str(body.get("draft"), 5000, name="draft")
        if fields:
            _upd(conn, "govt_complaints", row["id"], fields)
            conn.commit()
        return ok({"item": _get(conn, "govt_complaints", row["id"])})
    finally:
        conn.close()


def delete_complaint(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_g(conn, "govt_complaints", user["id"], params)
        conn.execute("DELETE FROM govt_complaints WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------- 399 vehicles ----------------

def list_vehicles(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM govt_vehicles WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_vehicle(h, user, body, query, params):
    reg = clean_str(body.get("reg_no"), 50, required=True, name="reg_no")
    vtype = clean_str(body.get("vehicle_type"), 100, name="vehicle_type")
    fit = clean_date(body.get("fitness_expiry"), "fitness_expiry")
    tax = clean_date(body.get("tax_token_expiry"), "tax_token_expiry")
    owner = clean_str(body.get("owner_name"), 200, name="owner_name")
    notes = clean_str(body.get("notes"), 500, name="notes")
    conn = db.get_conn()
    try:
        rid = _ins(conn, "govt_vehicles",
                   {"user_id": user["id"], "reg_no": reg, "vehicle_type": vtype,
                    "fitness_expiry": fit, "tax_token_expiry": tax,
                    "owner_name": owner, "notes": notes})
        conn.commit()
        return ok({"item": _get(conn, "govt_vehicles", rid)}, 201)
    finally:
        conn.close()


def update_vehicle(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_g(conn, "govt_vehicles", user["id"], params)
        fields = {}
        if body.get("fitness_expiry") is not None:
            fields["fitness_expiry"] = clean_date(body.get("fitness_expiry"), "fitness_expiry")
        if body.get("tax_token_expiry") is not None:
            fields["tax_token_expiry"] = clean_date(body.get("tax_token_expiry"), "tax_token_expiry")
        if body.get("notes") is not None:
            fields["notes"] = clean_str(body.get("notes"), 500, name="notes")
        if fields:
            _upd(conn, "govt_vehicles", row["id"], fields)
            conn.commit()
        return ok({"item": _get(conn, "govt_vehicles", row["id"])})
    finally:
        conn.close()


def delete_vehicle(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_g(conn, "govt_vehicles", user["id"], params)
        conn.execute("DELETE FROM govt_vehicles WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def vehicles_expiring(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM govt_vehicles WHERE user_id=? AND"
            " ((fitness_expiry IS NOT NULL AND fitness_expiry <= date('now', '+60 days'))"
            " OR (tax_token_expiry IS NOT NULL AND tax_token_expiry <= date('now', '+60 days')))"
            " ORDER BY fitness_expiry", (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows),
                   "note_bn": "মেয়াদ আপনার লেখা তারিখ থেকে হিসাব করা।",
                   "note_en": "Expiry is computed from the dates you entered."})
    finally:
        conn.close()


def remind_vehicle(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_g(conn, "govt_vehicles", user["id"], params)
        dates = [d for d in (row.get("fitness_expiry"), row.get("tax_token_expiry")) if d]
        if not dates:
            raise ValueError("set a fitness or tax-token expiry date first")
        run_date = _dt.strptime(min(dates), "%Y-%m-%d").date() - _td(days=7)
        if run_date < _date.today():
            raise ValueError("expiry is too soon — cannot schedule a reminder")
        job_id = _schedule_job(conn, user["id"], "govt_vehicle_expiry",
                               {"vehicle_id": row["id"], "reg_no": row["reg_no"],
                                "fitness_expiry": row["fitness_expiry"],
                                "tax_token_expiry": row["tax_token_expiry"]},
                               run_date.isoformat() + " 09:00:00", "once")
        conn.commit()
        return ok({"job_id": job_id, "run_at": run_date.isoformat() + " 09:00:00"})
    finally:
        conn.close()


# ---------------- 392/393/394 family records ----------------

def list_family_records(h, user, body, query, params):
    rtype = (query.get("record_type") or [""])[0]
    conn = db.get_conn()
    try:
        if rtype in FAMILY_TYPES:
            rows = conn.execute("SELECT * FROM govt_family_records WHERE user_id=? AND record_type=? ORDER BY id DESC",
                                (user["id"], rtype)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM govt_family_records WHERE user_id=? ORDER BY id DESC",
                                (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows),
                   "note_bn": "সনদের তথ্য আপনার নিজের লেখা — অফিসিয়াল রেকর্ড থেকে আনা হয় না।",
                   "note_en": "Certificate details are your own entries — never fetched from official records."})
    finally:
        conn.close()


def create_family_record(h, user, body, query, params):
    rtype = clean_enum(body.get("record_type"), FAMILY_TYPES, "record_type")
    person = clean_str(body.get("person_name"), 200, required=True, name="person_name")
    rdate = clean_date(body.get("record_date"), "record_date")
    ref = clean_str(body.get("ref_number"), 100, name="ref_number")
    notes = clean_str(body.get("notes"), 500, name="notes")
    conn = db.get_conn()
    try:
        rid = _ins(conn, "govt_family_records",
                   {"user_id": user["id"], "record_type": rtype, "person_name": person,
                    "record_date": rdate, "ref_number": ref, "notes": notes})
        conn.commit()
        return ok({"item": _get(conn, "govt_family_records", rid)}, 201)
    finally:
        conn.close()


def delete_family_record(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_g(conn, "govt_family_records", user["id"], params)
        conn.execute("DELETE FROM govt_family_records WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------- 400 expatriate ----------------

def list_expat(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM govt_expat WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["steps"] = _jl2(d["steps"])
            out.append(d)
        return ok({"items": out,
                   "note_bn": "বিদেশ যাওয়ার তথ্য আপনার নিজের লেখা — দূতাবাসের কোনো তথ্য এখানে নেই।",
                   "note_en": "Your own entries — no embassy information here."})
    finally:
        conn.close()


def create_expat(h, user, body, query, params):
    country = clean_str(body.get("country"), 100, required=True, name="country")
    bmet = clean_str(body.get("bmet_reg_no"), 100, name="bmet_reg_no")
    steps = body.get("steps")
    if steps is None:
        steps = [{"title": t, "done": False} for t in
                 ("BMET registration", "Training", "Medical check",
                  "Visa copy saved", "Embassy contact saved")]
    elif isinstance(steps, list):
        steps = [{"title": clean_str(s, 200, name="step"), "done": False}
                 if isinstance(s, str) else
                 {"title": clean_str(s.get("title"), 200, name="step"),
                  "done": bool(s.get("done"))} for s in steps[:20]]
    else:
        raise ValueError("steps must be a list")
    status = clean_enum(body.get("status"), EXPAT_STATUSES, "status", default="preparing")
    notes = clean_str(body.get("notes"), 500, name="notes")
    conn = db.get_conn()
    try:
        rid = _ins(conn, "govt_expat",
                   {"user_id": user["id"], "country": country, "bmet_reg_no": bmet,
                    "steps": _jd2(steps), "status": status, "notes": notes})
        conn.commit()
        d = _get(conn, "govt_expat", rid)
        d["steps"] = _jl2(d["steps"])
        return ok({"item": d}, 201)
    finally:
        conn.close()


def update_expat(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_g(conn, "govt_expat", user["id"], params)
        fields = {}
        if body.get("status") is not None:
            fields["status"] = clean_enum(body.get("status"), EXPAT_STATUSES, "status")
        if body.get("bmet_reg_no") is not None:
            fields["bmet_reg_no"] = clean_str(body.get("bmet_reg_no"), 100, name="bmet_reg_no")
        if fields:
            _upd(conn, "govt_expat", row["id"], fields)
            conn.commit()
        d = _get(conn, "govt_expat", row["id"])
        d["steps"] = _jl2(d["steps"])
        return ok({"item": d})
    finally:
        conn.close()


def delete_expat(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_g(conn, "govt_expat", user["id"], params)
        conn.execute("DELETE FROM govt_expat WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------- 387 pension ----------------

def list_pension(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM govt_pension WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows),
                   "note_bn": "পেনশনের হিসাব এখানে করা হয় না — অঙ্কগুলো আপনার নিজের লেখা, অফিসিয়াল নিয়ম যাচাই করে নিন।",
                   "note_en": "No pension is calculated here — figures are your own entries; check the official rules."})
    finally:
        conn.close()


def create_pension(h, user, body, query, params):
    person = clean_str(body.get("person_name"), 200, required=True, name="person_name")
    years = _opt_float(body, "service_years")
    basic = _opt_float(body, "last_basic_pay")
    monthly = _opt_float(body, "monthly_received")
    lv = clean_date(body.get("life_verification_date"), "life_verification_date")
    status = clean_enum(body.get("status"), PENSION_STATUSES, "status", default="active")
    notes = clean_str(body.get("notes"), 500, name="notes")
    conn = db.get_conn()
    try:
        rid = _ins(conn, "govt_pension",
                   {"user_id": user["id"], "person_name": person, "service_years": years,
                    "last_basic_pay": basic, "monthly_received": monthly,
                    "life_verification_date": lv, "status": status, "notes": notes})
        conn.commit()
        return ok({"item": _get(conn, "govt_pension", rid)}, 201)
    finally:
        conn.close()


def delete_pension(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_g(conn, "govt_pension", user["id"], params)
        conn.execute("DELETE FROM govt_pension_checks WHERE pension_id=?", (row["id"],))
        conn.execute("DELETE FROM govt_pension WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def add_pension_check(h, user, body, query, params):
    month = clean_str(body.get("month"), 7, required=True, name="month")
    import re as _re
    if not _re.match(r"^\d{4}-(0[1-9]|1[0-2])$", month):
        raise ValueError("month must be YYYY-MM")
    received = 1 if body.get("received") else 0
    amount = _opt_float(body, "amount")
    conn = db.get_conn()
    try:
        row = _own_g(conn, "govt_pension", user["id"], params)
        rid = _ins(conn, "govt_pension_checks",
                   {"pension_id": row["id"], "user_id": user["id"], "month": month,
                    "received": received, "amount": amount})
        conn.commit()
        return ok({"item": _get(conn, "govt_pension_checks", rid)}, 201)
    finally:
        conn.close()


def list_pension_checks(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_g(conn, "govt_pension", user["id"], params)
        rows = conn.execute("SELECT * FROM govt_pension_checks WHERE pension_id=? ORDER BY month DESC",
                            (row["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


# ---------------- expiring summary ----------------

def expiring_all(h, user, body, query, params):
    conn = db.get_conn()
    try:
        docs = conn.execute(
            "SELECT doc_type, expiry_date FROM govt_docs WHERE user_id=? AND expiry_date IS NOT NULL"
            " AND expiry_date <= date('now', '+60 days') ORDER BY expiry_date",
            (user["id"],)).fetchall()
        veh = conn.execute(
            "SELECT reg_no, fitness_expiry, tax_token_expiry FROM govt_vehicles WHERE user_id=?"
            " AND ((fitness_expiry IS NOT NULL AND fitness_expiry <= date('now', '+60 days'))"
            " OR (tax_token_expiry IS NOT NULL AND tax_token_expiry <= date('now', '+60 days')))",
            (user["id"],)).fetchall()
        return ok({"documents": [{"type": r["doc_type"], "expiry_date": r["expiry_date"]} for r in docs],
                   "vehicles": row_dicts(veh),
                   "verify_bn": VERIFY_BN, "verify_en": VERIFY_EN})
    finally:
        conn.close()


# ---------------- v3 AI intents + preview executors + scheduled actions ----------------

def _exec_case_create(conn, user, payload):
    case_no = clean_str(payload.get("case_number"), 100, required=True, name="case_number")
    court = clean_str(payload.get("court"), 200, name="court")
    hearing = clean_date(payload.get("next_hearing"), "next_hearing")
    cur = conn.execute(
        "INSERT INTO govt_cases (user_id, case_number, court, next_hearing) VALUES (?, ?, ?, ?)",
        (user["id"], case_no, court, hearing))
    audit_action(conn, user["id"], "govt_case_create", case_no[:100])
    return {"case_id": cur.lastrowid, "case_number": case_no}


def ai_case_add(conn, user_id, message, lang):
    import re as _re
    m = _re.search(r"(\d{4}-\d{2}-\d{2})", message)
    cm = _re.search(r"(?:case|মামলা)\s*(?:no\.?|নং|নম্বর)?\s*[:\-]?\s*([A-Za-z0-9\-/ ]{2,60})", message, _re.I)
    case_no = cm.group(1).strip(" -:।") if cm else None
    if case_no:
        # The capture class allows spaces, so "hearing 2026-12-20"
        # (or a bare date) gets swallowed into the number — cut it off
        # (386: "GR-123/2026 hearing 2026-12-20" must stay "GR-123/2026").
        case_no = _re.split(r"(?i)\s*(?:hearing|শুনানি)\b|\s+\d{4}-\d{2}-\d{2}\b",
                            case_no)[0].strip(" -:।") or None
    if not case_no:
        return {"intent": "govt_case_add",
                "reply": ("মামলার নম্বর দিন, যেমন: add case 123/2026 hearing 2026-12-20।"
                          if lang == "bn" else
                          "Give the case number, e.g. add case 123/2026 hearing 2026-12-20."),
                "sources": [], "preview": None}
    return {"intent": "govt_case_add",
            "reply": ("এই মামলাটি ট্র্যাকারে যোগ করব? অনুমতি দিলে যোগ হবে।"
                      if lang == "bn" else
                      "Shall I add this case to your tracker? It will be added once you approve."),
            "sources": [],
            "preview": {"kind": "govt_case_create", "summary": case_no,
                        "payload": {"case_number": case_no[:100], "court": "",
                                    "next_hearing": m.group(1) if m else None}}}


def ai_expiring(conn, user_id, message, lang):
    docs = conn.execute(
        "SELECT doc_type, expiry_date FROM govt_docs WHERE user_id=? AND expiry_date IS NOT NULL"
        " AND expiry_date <= date('now', '+60 days') ORDER BY expiry_date", (user_id,)).fetchall()
    veh = conn.execute(
        "SELECT reg_no, fitness_expiry FROM govt_vehicles WHERE user_id=? AND"
        " fitness_expiry IS NOT NULL AND fitness_expiry <= date('now', '+60 days')",
        (user_id,)).fetchall()
    if not docs and not veh:
        reply = ("আগামী ৬০ দিনে মেয়াদ শেষ হচ্ছে এমন কিছু নেই।"
                 if lang == "bn" else "Nothing expires in the next 60 days.")
    else:
        lines = ["%s — %s" % (r["doc_type"], r["expiry_date"]) for r in docs]
        lines += ["vehicle %s — fitness %s" % (r["reg_no"], r["fitness_expiry"]) for r in veh]
        reply = ("মেয়াদ শেষ হচ্ছে:\n" if lang == "bn" else "Expiring soon:\n") + "\n".join(lines)
    return {"intent": "govt_expiring", "reply": reply, "sources": [], "preview": None}


def _sched_doc_expiry(conn, user, payload):
    rows = conn.execute(
        "SELECT doc_type, expiry_date FROM govt_docs WHERE user_id=? AND expiry_date IS NOT NULL"
        " AND expiry_date <= date('now', '+30 days') AND expiry_date >= date('now')",
        (user["id"],)).fetchall()
    for r in rows:
        _remind_g(conn, user["id"],
                  "কাগজের মেয়াদ শেষ হচ্ছে: %s (%s) / Document expiring: %s (%s)" % (
                      r["doc_type"], r["expiry_date"], r["doc_type"], r["expiry_date"]),
                  r["expiry_date"])
    return {"reminded": len(rows)}


def _sched_hearing_reminder(conn, user, payload):
    _remind_g(conn, user["id"],
              "মামলার শুনানি আগামীকাল: %s, %s (%s) / Court hearing tomorrow: %s, %s (%s)" % (
                  payload.get("case_number", ""), payload.get("court", ""),
                  payload.get("next_hearing", ""), payload.get("case_number", ""),
                  payload.get("court", ""), payload.get("next_hearing", "")),
              payload.get("next_hearing"))
    return {"reminded": True, "case_id": payload.get("case_id")}


def _sched_vehicle_expiry(conn, user, payload):
    _remind_g(conn, user["id"],
              "গাড়ির ফিটনেস/ট্যাক্সের মেয়াদ ৭ দিন পর: %s / Vehicle fitness/tax expires in 7 days: %s" % (
                  payload.get("reg_no", ""), payload.get("reg_no", "")),
              payload.get("fitness_expiry") or payload.get("tax_token_expiry"))
    return {"reminded": True, "vehicle_id": payload.get("vehicle_id")}


SCHEDULED_ACTIONS = {
    "govt_doc_expiry": _sched_doc_expiry,
    "govt_hearing_reminder": _sched_hearing_reminder,
    "govt_vehicle_expiry": _sched_vehicle_expiry,
}

# ---------- audit additions: 384 visa kit, 390 khajna payment draft ----------

VISA_TYPES = {
    "tourist": {"bn": "পর্যটক", "en": "Tourist",
                "extra_bn": ["হোটেল বুকিং / থাকার ঠিকানা", "ফেরার টিকিট", "ভ্রমণসূচি"],
                "extra_en": ["Hotel booking / place of stay", "Return ticket", "Travel itinerary"]},
    "student": {"bn": "শিক্ষার্থী", "en": "Student",
                "extra_bn": ["ভর্তির চিঠি (offer letter)", "শিক্ষাগত সনদ", "টিউশন ফি'র প্রমাণ"],
                "extra_en": ["Admission offer letter", "Education certificates", "Tuition fee proof"]},
    "work": {"bn": "কাজ", "en": "Work",
             "extra_bn": ["চাকরির অফার লেটার", "নিয়োগকর্তার চিঠি", "কাজের চুক্তি"],
             "extra_en": ["Job offer letter", "Employer's letter", "Employment contract"]},
    "business": {"bn": "ব্যবসা", "en": "Business",
                 "extra_bn": ["ব্যবসায়িক আমন্ত্রণপত্র", "কোম্পানির কাগজপত্র", "বাণিজ্য লাইসেন্স (যদি থাকে)"],
                 "extra_en": ["Business invitation letter", "Company papers", "Trade licence (if any)"]},
    "family": {"bn": "পরিবার", "en": "Family visit",
               "extra_bn": ["আমন্ত্রণপত্র", "আত্মীয়তার প্রমাণ", "আমন্ত্রণকারীর ঠিকানা"],
               "extra_en": ["Invitation letter", "Proof of relationship", "Inviter's address"]},
}
# Official portals, verified by web search 2026-12-01. Fees change —
# always confirm on the portal itself before paying anything.
VISA_PORTALS = {
    "india": {"name": "India", "portal": "https://indianvisaonline.gov.in", "note": "e-Visa — the only official site"},
    "thailand": {"name": "Thailand", "portal": "https://www.thaievisa.go.th/", "note": "e-Visa"},
    "malaysia": {"name": "Malaysia", "portal": "https://malaysiavisa.imi.gov.my", "note": "eVisa"},
    "vietnam": {"name": "Vietnam", "portal": "https://evisa.gov.vn", "note": "e-Visa"},
    "turkey": {"name": "Türkiye", "portal": "https://evisa.gov.tr", "note": "e-Visa"},
    "uk": {"name": "United Kingdom", "portal": "https://www.gov.uk/check-uk-visa", "note": "Check if you need a visa, then apply"},
    "usa": {"name": "United States", "portal": "https://travel.state.gov/content/travel/en/us-visas.html", "note": "Visitor visas; DS-160 form at ceac.state.gov"},
    "france": {"name": "France (Schengen)", "portal": "https://france-visas.gouv.fr", "note": "Schengen visa via France"},
    "germany": {"name": "Germany (Schengen)", "portal": "https://videx.diplo.de", "note": "Schengen visa via Germany"},
    "schengen": {"name": "Schengen area", "portal": "https://home-affairs.ec.europa.eu/policies/schengen-borders-and-visa_en", "note": "EU Schengen visa policy"},
    "singapore": {"name": "Singapore", "portal": "https://eservices.ica.gov.sg", "note": "SG Arrival Card"},
    "indonesia": {"name": "Indonesia", "portal": "https://evisa.imigrasi.go.id", "note": "e-VOA (visa on arrival, online)"},
    "cambodia": {"name": "Cambodia", "portal": "https://evisa.gov.kh", "note": "e-Visa"},
}


def visa_kit(h, user, body, query, params):
    """Feature 384: a visa kit — type guide, document checklist,
    official portal links (verified 2026-12-01). No fee, date or
    processing time is stated — the user verifies those on the portal."""
    country = clean_str((query.get("country") or [""])[0], 100, name="country").lower()
    purpose = clean_enum((query.get("purpose") or ["tourist"])[0], list(VISA_TYPES),
                         name="purpose", default="tourist")
    base = DOC_TYPES["visa"]
    t = VISA_TYPES[purpose]
    return ok({"country": country, "purpose": purpose,
               "type": {"bn": t["bn"], "en": t["en"]},
               "checklist_bn": base["req_bn"] + t["extra_bn"],
               "checklist_en": base["req_en"] + t["extra_en"],
               "official_portal": VISA_PORTALS.get(country),
               "all_portals": [{"key": k, "name": v["name"], "portal": v["portal"], "note": v["note"]}
                               for k, v in VISA_PORTALS.items()],
               "fee_note_bn": "ভিসা ফি এই অ্যাপ জানে না — অফিসিয়াল পোর্টালে দেখে নিজে লিখুন। ফি বদলাতে পারে।",
               "fee_note_en": "The app does not know any visa fee — check the official portal and enter it yourself. Fees change.",
               "verify_bn": VERIFY_BN, "verify_en": VERIFY_EN})


def visa_kit_start(h, user, body, query, params):
    """Feature 384 (approval): start a visa application — creates the
    form draft (from your profile) and a tracker row. Nothing is
    submitted; you apply yourself on the official portal."""
    country = clean_str(body.get("country"), 100, required=True, name="country")
    purpose = clean_enum(body.get("purpose"), list(VISA_TYPES), name="purpose", default="tourist")
    fee = _opt_float(body, "fee")
    conn = db.get_conn()
    try:
        prof = conn.execute("SELECT * FROM govt_profile WHERE user_id=?", (user["id"],)).fetchone()
        profile = dict(prof) if prof else {}
        lang = user.get("lang") or "bn"
        content = _draft_text(profile, "visa", lang)
        content += "\n\nDestination: %s\nPurpose: %s\n" % (country, purpose)
        if fee is not None:
            content += "Fee (your entry, from the official portal): %s\n" % fee
        cur = conn.execute(
            "INSERT INTO govt_drafts (user_id, doc_type, title, content) VALUES (?, 'visa', ?, ?)",
            (user["id"], "Visa draft: %s (%s)" % (country, purpose), content))
        draft_id = cur.lastrowid
        app_id = _ins(conn, "govt_apps", {
            "user_id": user["id"], "service_type": "visa",
            "ref_number": clean_str(body.get("ref_number"), 100, name="ref_number"),
            "applied_date": None, "status": "need_info",
            "notes": "Visa kit started for %s (%s) — draft only, NOT submitted. Fee (your entry): %s"
                     % (country, purpose, fee if fee is not None else "not entered")})
        audit_action(conn, user["id"], "govt_visa_kit_start", country)
        conn.commit()
        return ok({"draft": _get(conn, "govt_drafts", draft_id),
                   "application": _get(conn, "govt_apps", app_id),
                   "note_en": "Draft + tracker created. Nothing is submitted — apply yourself on the official portal."}, status=201)
    finally:
        conn.close()


def land_payment_draft(h, user, body, query, params):
    """Feature 390 (preview): a khajna payment draft from YOUR figures —
    land details, due years, total. The app does not know any khajna
    amount and never pays — you pay at the land office / online."""
    conn = db.get_conn()
    try:
        row = _own_g(conn, "govt_land", user["id"], params)
        amount_due = _opt_float(body, "amount_due") if body.get("amount_due") is not None else row.get("amount_paid")
        if amount_due is None:
            raise ValueError("enter amount_due — the app does not know the khajna amount (use your receipt)")
        years = clean_int(body.get("years_due"), "years_due", minimum=1, maximum=50) \
            if body.get("years_due") is not None else None
        total = round(amount_due * years, 2) if years else round(amount_due, 2)
        days_left = None
        if row.get("due_date"):
            try:
                days_left = (_date.fromisoformat(row["due_date"]) - _date.today()).days
            except ValueError:
                days_left = None
        return ok({"draft": {"land_id": row["id"], "kind": row["kind"],
                             "plot_no": row["plot_no"], "mouza": row["mouza"],
                             "holding_no": row["holding_no"], "tax_year": row["tax_year"],
                             "amount_due": amount_due, "years_due": years,
                             "total": total, "due_date": row.get("due_date"),
                             "days_to_due": days_left, "status": row["status"]},
                   "note_en": "Draft only — pay at the land office or online yourself, then mark it paid here. Keep the receipt.",
                   "note_bn": "খসড়া মাত্র — ভূমি অফিসে বা অনলাইনে নিজে পরিশোধ করুন, তারপর এখানে 'paid' করুন। রসিদ সংরক্ষণ করুন।"})
    finally:
        conn.close()


def land_remind(h, user, body, query, params):
    """Feature 390 (approval): remind the day before the khajna due date."""
    conn = db.get_conn()
    try:
        row = _own_g(conn, "govt_land", user["id"], params)
        if not row.get("due_date"):
            raise ValueError("set the due date first")
        run_date = _dt.strptime(row["due_date"], "%Y-%m-%d").date() - _td(days=1)
        if run_date < _date.today():
            raise ValueError("due date is too soon — cannot schedule a reminder")
        job_id = _schedule_job(conn, user["id"], "govt_khajna_reminder",
                               {"land_id": row["id"], "plot_no": row["plot_no"],
                                "mouza": row["mouza"], "due_date": row["due_date"]},
                               run_date.isoformat() + " 09:00:00", "once")
        conn.commit()
        return ok({"job_id": job_id, "run_at": run_date.isoformat() + " 09:00:00",
                   "note_en": "Reminder fires the day before the due date — in your reminders list only."})
    finally:
        conn.close()


def _sched_khajna_reminder(conn, user, payload):
    _remind_g(conn, user["id"] if isinstance(user, dict) else user,
              "খাজনা আগামীকাল: দাগ %s, মৌজা %s (%s) / Khajna due tomorrow: plot %s, mouza %s (%s)" % (
                  payload.get("plot_no", ""), payload.get("mouza", ""),
                  payload.get("due_date", ""), payload.get("plot_no", ""),
                  payload.get("mouza", ""), payload.get("due_date", "")),
              payload.get("due_date"))
    return {"reminded": True, "land_id": payload.get("land_id")}


SCHEDULED_ACTIONS["govt_khajna_reminder"] = _sched_khajna_reminder


# v3 preview executor (defined here, at the end, so the function above exists).
PREVIEW_EXECUTORS["govt_case_create"] = _exec_case_create
