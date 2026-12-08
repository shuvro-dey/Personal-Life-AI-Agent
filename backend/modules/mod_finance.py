"""Finance, Bills & Budgeting. Category 4, features 76, 77, 78, 79, 84, 89, 100.

Extends the v1 expenses table (never duplicates it): budgets are computed
against real expenses, the monthly report totals real income/expense rows.
bKash/Nagad-style payments are MANUAL RECORDS ONLY — no real money moves.
All money is BDT (৳). Bilingual BN+EN.
"""
import re
from datetime import date

import db
from modules._common import (
    ok, err, clean_str, clean_int, clean_float, clean_date, clean_enum,
    page_params, own_row, audit_action, row_dicts, parse_sms_transaction,
    extract_due_date, suggest_expense_category,
)

META = {
    "slug": "finance",
    "title_bn": "অর্থ ও বাজেট", "title_en": "Finance & Budget",
    "group_bn": "অর্থ", "group_en": "Money",
    "icon": "💰",
    "features": [76, 77, 78, 79, 84, 89, 100],
}

TABLES = [
    """CREATE TABLE IF NOT EXISTS fin_budgets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        category TEXT NOT NULL,
        month TEXT NOT NULL,
        limit_amount REAL NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE(user_id, category, month)
    )""",
    """CREATE TABLE IF NOT EXISTS fin_bills (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL,
        amount REAL NOT NULL,
        due_date TEXT,
        paid INTEGER NOT NULL DEFAULT 0,
        method TEXT NOT NULL DEFAULT 'other',
        note TEXT NOT NULL DEFAULT '',
        reminder_id INTEGER,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS fin_incomes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL,
        amount REAL NOT NULL,
        source TEXT NOT NULL DEFAULT 'other',
        received_date TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS fin_payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL,
        amount REAL NOT NULL,
        method TEXT NOT NULL DEFAULT 'cash',
        reference TEXT NOT NULL DEFAULT '',
        paid_date TEXT NOT NULL,
        note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS fin_savings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL,
        target_amount REAL NOT NULL,
        saved_amount REAL NOT NULL DEFAULT 0,
        deadline TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS fin_splits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL,
        total_amount REAL NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS fin_split_members (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        split_id INTEGER NOT NULL REFERENCES fin_splits(id) ON DELETE CASCADE,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL,
        share_amount REAL NOT NULL,
        paid INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]

ROUTES = [
    ("GET", "/api/v2/finance/summary", "summary"),
    ("GET", "/api/v2/finance/report", "report"),
    ("GET", "/api/v2/finance/budgets", "list_budgets"),
    ("POST", "/api/v2/finance/budgets", "create_budget"),
    ("PUT", "/api/v2/finance/budgets/{id}", "update_budget"),
    ("DELETE", "/api/v2/finance/budgets/{id}", "delete_budget"),
    ("GET", "/api/v2/finance/bills", "list_bills"),
    ("POST", "/api/v2/finance/bills", "create_bill"),
    ("PUT", "/api/v2/finance/bills/{id}", "update_bill"),
    ("DELETE", "/api/v2/finance/bills/{id}", "delete_bill"),
    ("POST", "/api/v2/finance/bills/{id}/paid", "mark_bill_paid"),
    ("GET", "/api/v2/finance/incomes", "list_incomes"),
    ("POST", "/api/v2/finance/incomes", "create_income"),
    ("DELETE", "/api/v2/finance/incomes/{id}", "delete_income"),
    ("GET", "/api/v2/finance/payments", "list_payments"),
    ("POST", "/api/v2/finance/payments", "create_payment"),
    ("DELETE", "/api/v2/finance/payments/{id}", "delete_payment"),
    ("GET", "/api/v2/finance/savings", "list_savings"),
    ("POST", "/api/v2/finance/savings", "create_savings"),
    ("PUT", "/api/v2/finance/savings/{id}", "update_savings"),
    ("DELETE", "/api/v2/finance/savings/{id}", "delete_savings"),
    ("POST", "/api/v2/finance/savings/{id}/add", "add_savings"),
    ("GET", "/api/v2/finance/splits", "list_splits"),
    ("POST", "/api/v2/finance/splits", "create_split"),
    ("GET", "/api/v2/finance/splits/{id}", "get_split"),
    ("DELETE", "/api/v2/finance/splits/{id}", "delete_split"),
    ("POST", "/api/v2/finance/splits/{id}/members", "add_split_member"),
    ("POST", "/api/v2/finance/splits/{id}/members/{mid}/paid", "mark_member_paid"),
    ("DELETE", "/api/v2/finance/splits/{id}/members/{mid}", "delete_split_member"),
]

MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
CATEGORIES = ["food", "transport", "bills", "shopping", "health", "education",
              "entertainment", "family", "general", "other"]
METHODS = ["bkash", "nagad", "rocket", "bank", "cash", "other"]
SOURCES = ["salary", "business", "freelance", "remittance", "other"]


def _month(query):
    m = (query.get("month") or [""])[0] or date.today().strftime("%Y-%m")
    if not MONTH_RE.match(m):
        raise ValueError("month must be YYYY-MM")
    return m


def _money(v, name="amount"):
    return clean_float(v, name=name, minimum=0.01, maximum=1e9)


def _row_id(params, key="id"):
    try:
        return int(params[key])
    except (KeyError, TypeError, ValueError):
        raise ValueError("invalid id")


def _spent_by_category(conn, user_id, month):
    rows = conn.execute(
        "SELECT category, COALESCE(SUM(amount),0) AS total FROM expenses "
        "WHERE user_id=? AND strftime('%Y-%m', created_at)=? "
        "GROUP BY category ORDER BY total DESC",
        (user_id, month)).fetchall()
    return [{"category": r["category"], "total": r["total"]} for r in rows]


def _budget_status(conn, user_id, month):
    budgets = conn.execute(
        "SELECT * FROM fin_budgets WHERE user_id=? AND month=? ORDER BY category",
        (user_id, month)).fetchall()
    spent = {r["category"]: r["total"] for r in _spent_by_category(conn, user_id, month)}
    out = []
    for b in budgets:
        d = dict(b)
        s = spent.get(b["category"], 0.0)
        d["spent"] = round(s, 2)
        d["remaining"] = round(b["limit_amount"] - s, 2)
        d["over"] = s > b["limit_amount"]
        # 80% alert (077): the budget row carries the alert fields
        # the spec promises — spent/limit as a fraction, and a warning
        # once 80% is spent.
        pct = (s / b["limit_amount"]) if b["limit_amount"] else 0.0
        d["spent_pct"] = round(pct, 4)
        d["alert_80"] = pct >= 0.8
        d["near_limit"] = pct >= 0.8
        if pct >= 0.8:
            # (077) "80%" must be escaped as "80%%" in a %-formatted
            # string — "80% or..." was read as the %o (octal) conversion
            # and the whole budget list 500'd whenever any budget hit 80%.
            d["alert"] = ("You have spent 80%% or more of your %s budget (%s of %s)."
                          % (b["category"], round(s, 2), b["limit_amount"]))
            d["warning"] = d["alert"]
        out.append(d)
    return out


# ---------- summary & report ----------

def summary(h, user, body, query, params):
    month = _month(query)
    conn = db.get_conn()
    try:
        by_cat = _spent_by_category(conn, user["id"], month)
        exp_total = round(sum(r["total"] for r in by_cat), 2)
        inc = conn.execute(
            "SELECT COALESCE(SUM(amount),0) AS t FROM fin_incomes "
            "WHERE user_id=? AND strftime('%Y-%m', received_date)=?",
            (user["id"], month)).fetchone()["t"]
        bills = conn.execute(
            "SELECT * FROM fin_bills WHERE user_id=? AND paid=0 "
            "ORDER BY due_date IS NULL, due_date LIMIT 10",
            (user["id"],)).fetchall()
        savings = conn.execute(
            "SELECT * FROM fin_savings WHERE user_id=? ORDER BY id DESC",
            (user["id"],)).fetchall()
        return ok({"month": month, "budgets": _budget_status(conn, user["id"], month),
                   "by_category": by_cat, "expense_total": exp_total,
                   "income_total": round(inc, 2),
                   "balance": round(inc - exp_total, 2),
                   "upcoming_bills": row_dicts(bills),
                   "savings": row_dicts(savings)})
    finally:
        conn.close()


def report(h, user, body, query, params):
    month = _month(query)
    conn = db.get_conn()
    try:
        by_cat = _spent_by_category(conn, user["id"], month)
        exp_total = round(sum(r["total"] for r in by_cat), 2)
        inc_rows = conn.execute(
            "SELECT source, COALESCE(SUM(amount),0) AS total FROM fin_incomes "
            "WHERE user_id=? AND strftime('%Y-%m', received_date)=? GROUP BY source",
            (user["id"], month)).fetchall()
        inc_total = round(sum(r["total"] for r in inc_rows), 2)
        bills = conn.execute(
            "SELECT paid, COALESCE(SUM(amount),0) AS total, COUNT(*) AS n FROM fin_bills "
            "WHERE user_id=? GROUP BY paid", (user["id"],)).fetchall()
        return ok({"month": month,
                   "income_total": inc_total,
                   "income_by_source": [{"source": r["source"], "total": r["total"]} for r in inc_rows],
                   "expense_total": exp_total,
                   "expense_by_category": by_cat,
                   "balance": round(inc_total - exp_total, 2),
                   "budgets": _budget_status(conn, user["id"], month),
                   "bills": [{"paid": bool(r["paid"]), "total": r["total"], "count": r["n"]} for r in bills]})
    finally:
        conn.close()


# ---------- budgets ----------

def list_budgets(h, user, body, query, params):
    month = _month(query)
    conn = db.get_conn()
    try:
        return ok({"month": month, "items": _budget_status(conn, user["id"], month)})
    finally:
        conn.close()


def create_budget(h, user, body, query, params):
    category = clean_enum(body.get("category"), CATEGORIES, name="category")
    month = clean_str(body.get("month"), 7, required=True, name="month")
    if not MONTH_RE.match(month):
        raise ValueError("month must be YYYY-MM")
    limit_amount = _money(body.get("limit_amount"), "limit_amount")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO fin_budgets (user_id, category, month, limit_amount) "
            "VALUES (?, ?, ?, ?) ON CONFLICT(user_id, category, month) "
            "DO UPDATE SET limit_amount=excluded.limit_amount",
            (user["id"], category, month, limit_amount))
        conn.commit()
        audit_action(conn, user["id"], "finance_budget_set",
                     "%s %s ৳%.2f" % (category, month, limit_amount))
        conn.commit()
        row = conn.execute("SELECT * FROM fin_budgets WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        # ON CONFLICT update: lastrowid may be the new row; fetch by key to be safe
        if row is None:
            row = conn.execute(
                "SELECT * FROM fin_budgets WHERE user_id=? AND category=? AND month=?",
                (user["id"], category, month)).fetchone()
        return ok({"item": dict(row)}, status=201)
    finally:
        conn.close()


def update_budget(h, user, body, query, params):
    row = _own_budget(h, user, params)
    limit_amount = _money(body.get("limit_amount"), "limit_amount")
    conn = db.get_conn()
    try:
        conn.execute("UPDATE fin_budgets SET limit_amount=? WHERE id=?",
                     (limit_amount, row["id"]))
        conn.commit()
        r = conn.execute("SELECT * FROM fin_budgets WHERE id=?", (row["id"],)).fetchone()
        return ok({"item": dict(r)})
    finally:
        conn.close()


def delete_budget(h, user, body, query, params):
    row = _own_budget(h, user, params)
    conn = db.get_conn()
    try:
        conn.execute("DELETE FROM fin_budgets WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def _own_budget(h, user, params):
    conn = db.get_conn()
    try:
        return own_row(conn, "fin_budgets", _row_id(params), user["id"])
    finally:
        conn.close()


# ---------- bills (linked to v1 reminders) ----------

def _insert_bill(conn, user_id, title, amount, due_date, method, note):
    reminder_id = None
    if due_date:
        cur = conn.execute(
            "INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
            (user_id, "বিল: %s — ৳%.2f / Bill: %s — ৳%.2f" % (title, amount, title, amount),
             due_date))
        reminder_id = cur.lastrowid
    cur = conn.execute(
        "INSERT INTO fin_bills (user_id, title, amount, due_date, method, note, reminder_id) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (user_id, title, amount, due_date, method, note, reminder_id))
    return cur.lastrowid


def list_bills(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM fin_bills WHERE user_id=? ORDER BY paid ASC, "
            "due_date IS NULL, due_date LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_bill(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    amount = _money(body.get("amount"))
    due_date = clean_date(body.get("due_date"), name="due_date")
    method = clean_enum(body.get("method"), METHODS, name="method", default="other")
    note = clean_str(body.get("note"), 500, name="note")
    conn = db.get_conn()
    try:
        bid = _insert_bill(conn, user["id"], title, amount, due_date, method, note)
        audit_action(conn, user["id"], "finance_bill_add", title)
        conn.commit()
        row = conn.execute("SELECT * FROM fin_bills WHERE id=?", (bid,)).fetchone()
        return ok({"item": dict(row)}, status=201)
    finally:
        conn.close()


def update_bill(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = own_row(conn, "fin_bills", _row_id(params), user["id"])
        title = clean_str(body.get("title"), 200, name="title") or row["title"]
        amount = _money(body.get("amount")) if body.get("amount") is not None else row["amount"]
        due_date = clean_date(body.get("due_date"), name="due_date") if "due_date" in body else row["due_date"]
        method = clean_enum(body.get("method"), METHODS, name="method", default=row["method"])
        note = clean_str(body.get("note"), 500, name="note") if "note" in body else row["note"]
        conn.execute(
            "UPDATE fin_bills SET title=?, amount=?, due_date=?, method=?, note=? WHERE id=?",
            (title, amount, due_date, method, note, row["id"]))
        conn.commit()
        r = conn.execute("SELECT * FROM fin_bills WHERE id=?", (row["id"],)).fetchone()
        return ok({"item": dict(r)})
    finally:
        conn.close()


def delete_bill(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = own_row(conn, "fin_bills", _row_id(params), user["id"])
        if row.get("reminder_id"):
            conn.execute("DELETE FROM reminders WHERE id=? AND user_id=?",
                         (row["reminder_id"], user["id"]))
        conn.execute("DELETE FROM fin_bills WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def mark_bill_paid(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = own_row(conn, "fin_bills", _row_id(params), user["id"])
        conn.execute("UPDATE fin_bills SET paid=1 WHERE id=?", (row["id"],))
        if row.get("reminder_id"):
            conn.execute("UPDATE reminders SET done=1 WHERE id=? AND user_id=?",
                         (row["reminder_id"], user["id"]))
        audit_action(conn, user["id"], "finance_bill_paid", row["title"])
        conn.commit()
        r = conn.execute("SELECT * FROM fin_bills WHERE id=?", (row["id"],)).fetchone()
        return ok({"item": dict(r)})
    finally:
        conn.close()


# ---------- incomes (feature 84: salary / income records) ----------

def list_incomes(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM fin_incomes WHERE user_id=? ORDER BY received_date DESC, id DESC "
            "LIMIT ? OFFSET ?", (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_income(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    amount = _money(body.get("amount"))
    source = clean_enum(body.get("source"), SOURCES, name="source", default="other")
    received = clean_date(body.get("received_date"), name="received_date", required=True)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO fin_incomes (user_id, title, amount, source, received_date) "
            "VALUES (?, ?, ?, ?, ?)", (user["id"], title, amount, source, received))
        conn.commit()
        row = conn.execute("SELECT * FROM fin_incomes WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, status=201)
    finally:
        conn.close()


def delete_income(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = own_row(conn, "fin_incomes", _row_id(params), user["id"])
        conn.execute("DELETE FROM fin_incomes WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------- payment records (manual only — no real money moves) ----------

def list_payments(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM fin_payments WHERE user_id=? ORDER BY paid_date DESC, id DESC "
            "LIMIT ? OFFSET ?", (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_payment(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    amount = _money(body.get("amount"))
    method = clean_enum(body.get("method"), METHODS, name="method", default="cash")
    reference = clean_str(body.get("reference"), 100, name="reference")
    paid_date = clean_date(body.get("paid_date"), name="paid_date", required=True)
    note = clean_str(body.get("note"), 500, name="note")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO fin_payments (user_id, title, amount, method, reference, paid_date, note) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user["id"], title, amount, method, reference, paid_date, note))
        audit_action(conn, user["id"], "finance_payment_record", title)
        conn.commit()
        row = conn.execute("SELECT * FROM fin_payments WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, status=201)
    finally:
        conn.close()


def delete_payment(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = own_row(conn, "fin_payments", _row_id(params), user["id"])
        conn.execute("DELETE FROM fin_payments WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------- savings goals ----------

def list_savings(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM fin_savings WHERE user_id=? ORDER BY id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["progress"] = round(min(1.0, r["saved_amount"] / r["target_amount"]), 4) if r["target_amount"] else 0
            out.append(d)
        return ok({"items": out})
    finally:
        conn.close()


def create_savings(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    target = _money(body.get("target_amount"), "target_amount")
    saved = clean_float(body.get("saved_amount"), name="saved_amount", minimum=0, maximum=1e9, default=0)
    deadline = clean_date(body.get("deadline"), name="deadline")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO fin_savings (user_id, title, target_amount, saved_amount, deadline) "
            "VALUES (?, ?, ?, ?, ?)", (user["id"], title, target, saved, deadline))
        conn.commit()
        row = conn.execute("SELECT * FROM fin_savings WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, status=201)
    finally:
        conn.close()


def update_savings(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = own_row(conn, "fin_savings", _row_id(params), user["id"])
        title = clean_str(body.get("title"), 200, name="title") or row["title"]
        target = _money(body.get("target_amount"), "target_amount") if body.get("target_amount") is not None else row["target_amount"]
        deadline = clean_date(body.get("deadline"), name="deadline") if "deadline" in body else row["deadline"]
        conn.execute("UPDATE fin_savings SET title=?, target_amount=?, deadline=? WHERE id=?",
                     (title, target, deadline, row["id"]))
        conn.commit()
        r = conn.execute("SELECT * FROM fin_savings WHERE id=?", (row["id"],)).fetchone()
        return ok({"item": dict(r)})
    finally:
        conn.close()


def delete_savings(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = own_row(conn, "fin_savings", _row_id(params), user["id"])
        conn.execute("DELETE FROM fin_savings WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def add_savings(h, user, body, query, params):
    amount = _money(body.get("amount"))
    conn = db.get_conn()
    try:
        row = own_row(conn, "fin_savings", _row_id(params), user["id"])
        new_saved = round(row["saved_amount"] + amount, 2)
        if new_saved > 1e9:
            raise ValueError("saved amount is too large")
        conn.execute("UPDATE fin_savings SET saved_amount=? WHERE id=?", (new_saved, row["id"]))
        audit_action(conn, user["id"], "finance_savings_add", row["title"])
        conn.commit()
        r = conn.execute("SELECT * FROM fin_savings WHERE id=?", (row["id"],)).fetchone()
        return ok({"item": dict(r)})
    finally:
        conn.close()


# ---------- split bills ----------

def list_splits(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM fin_splits WHERE user_id=? ORDER BY id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["members"] = row_dicts(conn.execute(
                "SELECT * FROM fin_split_members WHERE split_id=? ORDER BY id",
                (r["id"],)).fetchall())
            out.append(d)
        return ok({"items": out})
    finally:
        conn.close()


def create_split(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    total = _money(body.get("total_amount"), "total_amount")
    names = body.get("people")
    if not isinstance(names, list) or not names:
        raise ValueError("people is required (list of names)")
    clean_names = []
    for n in names:
        clean_names.append(clean_str(n, 100, required=True, name="person name"))
    if len(clean_names) > 50:
        raise ValueError("too many people")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO fin_splits (user_id, title, total_amount) VALUES (?, ?, ?)",
            (user["id"], title, total))
        sid = cur.lastrowid
        share = round(total / len(clean_names), 2)
        for i, nm in enumerate(clean_names):
            # last person takes the rounding remainder so shares sum exactly
            s = round(total - share * (len(clean_names) - 1), 2) if i == len(clean_names) - 1 else share
            conn.execute(
                "INSERT INTO fin_split_members (split_id, user_id, name, share_amount) "
                "VALUES (?, ?, ?, ?)", (sid, user["id"], nm, s))
        conn.commit()
        return ok({"item": _get_split(conn, user["id"], sid)}, status=201)
    finally:
        conn.close()


def _get_split(conn, user_id, sid):
    row = own_row(conn, "fin_splits", sid, user_id)
    d = dict(row)
    d["members"] = row_dicts(conn.execute(
        "SELECT * FROM fin_split_members WHERE split_id=? ORDER BY id", (sid,)).fetchall())
    d["people"] = [m["name"] for m in d["members"]]
    return d


def get_split(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"item": _get_split(conn, user["id"], _row_id(params))})
    finally:
        conn.close()


def delete_split(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = own_row(conn, "fin_splits", _row_id(params), user["id"])
        conn.execute("DELETE FROM fin_split_members WHERE split_id=?", (row["id"],))
        conn.execute("DELETE FROM fin_splits WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def add_split_member(h, user, body, query, params):
    name = clean_str(body.get("name"), 100, required=True, name="name")
    conn = db.get_conn()
    try:
        split = own_row(conn, "fin_splits", _row_id(params), user["id"])
        members = conn.execute(
            "SELECT * FROM fin_split_members WHERE split_id=? ORDER BY id",
            (split["id"],)).fetchall()
        names = [m["name"] for m in members] + [name]
        share = round(split["total_amount"] / len(names), 2)
        for m in members:
            conn.execute("UPDATE fin_split_members SET share_amount=? WHERE id=?", (share, m["id"]))
        last_share = round(split["total_amount"] - share * (len(names) - 1), 2)
        cur = conn.execute(
            "INSERT INTO fin_split_members (split_id, user_id, name, share_amount) "
            "VALUES (?, ?, ?, ?)", (split["id"], user["id"], name, last_share))
        conn.commit()
        return ok({"item": _get_split(conn, user["id"], split["id"])})
    finally:
        conn.close()


def mark_member_paid(h, user, body, query, params):
    conn = db.get_conn()
    try:
        split = own_row(conn, "fin_splits", _row_id(params), user["id"])
        mid = _row_id(params, "mid")
        m = conn.execute(
            "SELECT * FROM fin_split_members WHERE id=? AND split_id=?",
            (mid, split["id"])).fetchone()
        if m is None:
            raise LookupError("member not found")
        conn.execute("UPDATE fin_split_members SET paid=1 WHERE id=?", (mid,))
        conn.commit()
        return ok({"item": _get_split(conn, user["id"], split["id"])})
    finally:
        conn.close()


def delete_split_member(h, user, body, query, params):
    conn = db.get_conn()
    try:
        split = own_row(conn, "fin_splits", _row_id(params), user["id"])
        mid = _row_id(params, "mid")
        m = conn.execute(
            "SELECT * FROM fin_split_members WHERE id=? AND split_id=?",
            (mid, split["id"])).fetchone()
        if m is None:
            raise LookupError("member not found")
        conn.execute("DELETE FROM fin_split_members WHERE id=?", (mid,))
        # re-split the total evenly among the remaining members
        members = conn.execute(
            "SELECT * FROM fin_split_members WHERE split_id=? ORDER BY id",
            (split["id"],)).fetchall()
        if members:
            share = round(split["total_amount"] / len(members), 2)
            for i, mm in enumerate(members):
                s = round(split["total_amount"] - share * (len(members) - 1), 2) if i == len(members) - 1 else share
                conn.execute("UPDATE fin_split_members SET share_amount=? WHERE id=?", (s, mm["id"]))
        conn.commit()
        return ok({"item": _get_split(conn, user["id"], split["id"])})
    finally:
        conn.close()


# ---------- AI intents ----------

AI_INTENTS = [
    {"name": "finance_budget_status", "bn": ["বাজেট", "বাজেট কত বাকি"],
     "en": ["budget status", "budget left", "how much budget", "budget"],
     "fn": "ai_budget_status"},
    {"name": "finance_bill_add", "bn": ["বিল যোগ", "বিল যোগ করো"],
     "en": ["add a bill", "add bill", "bill"],
     "fn": "ai_bill_add"},
]


def _t(bn, en, lang):
    return bn if lang == "bn" else en


def ai_budget_status(conn, user_id, message, lang):
    month = date.today().strftime("%Y-%m")
    budgets = _budget_status(conn, user_id, month)
    if not budgets:
        return {"intent": "finance_budget_status",
                "reply": _t("এই মাসের কোনো বাজেট এখনো সেট করা হয়নি। Finance পাতায় গিয়ে বিভাগ অনুযায়ী বাজেট যোগ করুন।",
                            "No budget is set for this month yet. Add one per category on the Finance page.",
                            lang),
                "sources": [], "preview": None}
    lines = []
    for b in budgets:
        lines.append("%s: ৳%.2f / ৳%.2f — %s ৳%.2f" % (
            b["category"], b["spent"], b["limit_amount"],
            _t("বাকি", "left", lang), b["remaining"]))
    return {"intent": "finance_budget_status",
            "reply": _t("এই মাসের বাজেট (%s):\n%s" % (month, "\n".join(lines)),
                        "Budget this month (%s):\n%s" % (month, "\n".join(lines)), lang),
            "sources": [], "preview": None}


def ai_bill_add(conn, user_id, message, lang):
    m = re.search(r"(\d+(?:\.\d{1,2})?)", message.replace(",", ""))
    if not m:
        return {"intent": "finance_bill_add",
                "reply": _t("বিলের পরিমাণ (টাকা) কত? যেমন: 'বিদ্যুৎ বিল ১২০০ টাকা যোগ করো'।",
                            "How much is the bill (in taka)? For example: 'Add electricity bill 1200 taka'.",
                            lang),
                "sources": [], "preview": None}
    amount = float(m.group(1))
    if amount <= 0 or amount > 1e9:
        return None
    title = message
    for pat in [r"(?i)\b(add a bill|add bill|bill)\b", "বিল যোগ করো", "বিল যোগ", "বিল"]:
        title = re.sub(pat, " ", title)
    title = re.sub(r"\d+(?:\.\d{1,2})?", " ", title)
    title = re.sub(r"(টাকা|taka|tk)\b", " ", title, flags=re.I)
    title = re.sub(r"\s+", " ", title).strip(" -:।")
    title = re.sub(r"(?i)^add\s+", "", title).strip()
    if not title:
        title = _t("বিল", "Bill", lang)
    due = None
    dm = re.search(r"(\d{4}-\d{2}-\d{2})", message)
    if dm:
        due = dm.group(1)
    summary = _t("বিল যোগ: %s — ৳%.2f" % (title, amount),
                 "Add bill: %s — ৳%.2f" % (title, amount), lang)
    return {"intent": "finance_bill_add",
            "reply": _t("এই বিলটা যোগ করব?\n🧾 %s — ৳%.2f%s\nঅনুমতি দিলে যোগ করব।" % (
                title, amount, (" — " + due) if due else ""),
                        "Shall I add this bill?\n🧾 %s — ৳%.2f%s\nI'll add it once you approve." % (
                title, amount, (" — " + due) if due else ""), lang),
            "sources": [],
            "preview": {"kind": "finance_bill_add", "summary": summary,
                        "payload": {"title": title, "amount": amount,
                                    "due_date": due, "method": "other", "note": ""}}}


def execute_finance_bill_add(conn, user, payload):
    title = clean_str(payload.get("title"), 200, required=True, name="title")
    amount = _money(payload.get("amount"))
    due_date = clean_date(payload.get("due_date"), name="due_date")
    method = clean_enum(payload.get("method"), METHODS, name="method", default="other")
    note = clean_str(payload.get("note"), 500, name="note")
    bid = _insert_bill(conn, user["id"], title, amount, due_date, method, note)
    audit_action(conn, user["id"], "finance_bill_add", title)
    conn.commit()
    row = conn.execute("SELECT * FROM fin_bills WHERE id=?", (bid,)).fetchone()
    return {"bill": dict(row)}


PREVIEW_EXECUTORS = {"finance_bill_add": execute_finance_bill_add}

# ============================================================ v3 additions
# Generic CRUD factory: every v3 resource below is a plain user-owned
# table with validated fields. Spec field dict keys:
#   name, type (str/money/num/int/date/enum/bool/jsonlist), max, required,
#   allowed (enum), default, default_from (copy another field at create),
#   min, maxv. All money is BDT, manual records only — no real money moves.
# Live halves that cannot work locally (bank/bKash feeds, live FX rates,
# live card transactions, receipt OCR, live store prices) are NOT faked:
# the local record/tracking half is built and the live half is labelled
# in the UI + report. No prices/rates/nutrition/medical values invented.
import json as _json
from datetime import datetime as _dt, timedelta as _td

from modules._common import schedule_job


def _max_bound(f):
    """Upper bound for int/num specs: specs use "max" (tax_year 2100,
    guests 100000); older specs use "maxv" (rating 5). The validator
    used to read only "maxv", so every "max" bound was silently
    ignored (085 tax_year 2101, 098 guests 100001 accepted)."""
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
    """parent: (parent_table, parent_id_col, url_param) for child tables."""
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
            row = own_row(conn, table, _row_id(params), user["id"])
            if parent:
                own_row(conn, parent[0], row[parent[1]], user["id"])
            return ok({"item": _decode_row(table, row)})
        finally:
            conn.close()

    def update_fn(h, user, body, query, params):
        conn = db.get_conn()
        try:
            row = own_row(conn, table, _row_id(params), user["id"])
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
            row = own_row(conn, table, _row_id(params), user["id"])
            conn.execute("DELETE FROM %s WHERE id=?" % table, (row["id"],))
            conn.commit()
            return ok({"deleted": True})
        finally:
            conn.close()

    base = "/api/v2/finance/" + slug
    if parent:
        base = "/api/v2/finance/%s/{%s}/%s" % (parent[0].replace("fin_", "").replace("_", "-"),
                                                parent[2], slug)
        # parent URL segment uses the parent resource slug, fixed below by caller
    prefix = slug.replace("-", "_")
    globals()["list_" + prefix] = list_fn
    globals()["create_" + prefix] = create_fn
    globals()["get_" + prefix] = get_fn
    globals()["update_" + prefix] = update_fn
    globals()["delete_" + prefix] = delete_fn
    ROUTES.extend([
        ("GET", base, "list_" + prefix),
        ("POST", base, "create_" + prefix),
        ("GET", base + "/{id}", "get_" + prefix),
        ("PUT", base + "/{id}", "update_" + prefix),
        ("DELETE", base + "/{id}", "delete_" + prefix),
    ])


_CRUD = {}
# child-table route bases are registered explicitly (parent slug in URL)
_CHILD_BASE = {}


def _register_child(slug, parent_slug, parent_table, parent_col, table, fields, order="id DESC"):
    _CRUD[table] = {"slug": slug, "fields": fields, "order": order,
                    "parent": (parent_table, parent_col, "pid")}
    prefix = slug.replace("-", "_")
    base = "/api/v2/finance/%s/{pid}/%s" % (parent_slug, slug)
    # reuse the generic handlers by building them with the parent spec
    _register_crud(slug, table, fields, order,
                   parent=(parent_table, parent_col, "pid"))
    # _register_crud already added routes with a wrong base; drop those 5
    # and re-add with the correct parent-slug base.
    del ROUTES[-5:]
    ROUTES.extend([
        ("GET", base, "list_" + prefix),
        ("POST", base, "create_" + prefix),
        ("GET", base + "/{id}", "get_" + prefix),
        ("PUT", base + "/{id}", "update_" + prefix),
        ("DELETE", base + "/{id}", "delete_" + prefix),
    ])


def _table_sql(table, fields, extra=""):
    cols = ["id INTEGER PRIMARY KEY AUTOINCREMENT",
            "user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE"]
    for f in fields:
        t = f["type"]
        sqlt = {"str": "TEXT", "money": "REAL", "money0": "REAL", "num": "REAL",
                "int": "INTEGER", "date": "TEXT", "enum": "TEXT",
                "bool": "INTEGER", "jsonlist": "TEXT"}[t]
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
    """run_at: 'YYYY-MM-DD HH:MM:SS'. Only schedules future times."""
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

# ---------- v3 resource specs (feature id in comment) ----------
FIN_V3 = [
    # 80 Loan & EMI Tracker (live bank feed NOT available: manual records only)
    ("loans", "fin_loans", [
        {"name": "title", "type": "str", "max": 200, "required": True},
        {"name": "lender", "type": "str", "max": 200},
        {"name": "total_amount", "type": "money", "required": True},
        {"name": "remaining_amount", "type": "money0", "default_from": "total_amount"},
        {"name": "monthly_emi", "type": "money0"},
        {"name": "next_due", "type": "date"},
        {"name": "status", "type": "enum", "allowed": ["active", "paid", "late"], "default": "active"},
        {"name": "note", "type": "str", "max": 500},
    ], "next_due IS NULL, next_due, id DESC"),
    # 81 Card Bill & Transaction Monitor (SMS parse + reminder on approval;
    # live card feed NOT available: txns come from pasted SMS or manual entry)
    ("cards", "fin_cards", [
        {"name": "name", "type": "str", "max": 200, "required": True},
        {"name": "last4", "type": "str", "max": 4},
        {"name": "credit_limit", "type": "money0"},
        {"name": "bill_amount", "type": "money0"},
        {"name": "due_date", "type": "date"},
        {"name": "alert_threshold", "type": "money0"},
        {"name": "note", "type": "str", "max": 500},
    ], "due_date IS NULL, due_date, id DESC"),
    # 82 Shopping Expense & Order Tracking (live Daraz/Chaldal tracking NOT available)
    ("orders", "fin_orders", [
        {"name": "store", "type": "str", "max": 200, "required": True},
        {"name": "item", "type": "str", "max": 200, "required": True},
        {"name": "amount", "type": "money", "required": True},
        {"name": "status", "type": "enum", "allowed": ["ordered", "shipped", "delivered", "cancelled"], "default": "ordered"},
        {"name": "order_date", "type": "date"},
        {"name": "note", "type": "str", "max": 500},
    ], "order_date IS NULL, order_date DESC, id DESC"),
    # 83 Lend & Borrow Tracker (no messages are ever sent automatically)
    ("lend", "fin_lend", [
        {"name": "person", "type": "str", "max": 200, "required": True},
        {"name": "direction", "type": "enum", "allowed": ["lent", "borrowed"], "required": True},
        {"name": "amount", "type": "money", "required": True},
        {"name": "outstanding", "type": "money0", "default_from": "amount"},
        {"name": "due_date", "type": "date"},
        {"name": "settled", "type": "bool", "default": 0},
        {"name": "note", "type": "str", "max": 500},
    ], "settled, due_date IS NULL, due_date, id DESC"),
    # 85 Tax Reminder & Document Checklist (no filing; estimate is a draft only)
    ("tax", "fin_tax", [
        {"name": "title", "type": "str", "max": 200, "required": True},
        {"name": "tax_year", "type": "int", "min": 2000, "max": 2100},
        {"name": "due_date", "type": "date"},
        {"name": "done", "type": "bool", "default": 0},
        {"name": "note", "type": "str", "max": 500},
    ], "done, due_date IS NULL, due_date, id DESC"),
    # 86 Investment Tracker DPS/Sanchayapatra/FDR (no live rates; profit user-entered estimate)
    ("investments", "fin_investments", [
        {"name": "name", "type": "str", "max": 200, "required": True},
        {"name": "kind", "type": "enum", "allowed": ["dps", "sanchayapatra", "fdr", "share", "other"], "default": "dps"},
        {"name": "monthly_amount", "type": "money0"},
        {"name": "maturity_date", "type": "date"},
        {"name": "expected_profit", "type": "money0"},
        {"name": "note", "type": "str", "max": 500},
    ], "maturity_date IS NULL, maturity_date, id DESC"),
    # 87 Remittance Tracker (no money is withdrawn; records + allocation plan only)
    ("remittance", "fin_remittance", [
        {"name": "sender", "type": "str", "max": 200, "required": True},
        {"name": "channel", "type": "enum", "allowed": ["bank", "mobile", "other"], "default": "bank"},
        {"name": "amount", "type": "money", "required": True},
        {"name": "received_date", "type": "date", "required": True},
        {"name": "alloc_bills", "type": "money0"},
        {"name": "alloc_savings", "type": "money0"},
        {"name": "alloc_market", "type": "money0"},
        {"name": "note", "type": "str", "max": 500},
    ], "received_date DESC, id DESC"),
    # 88 Travel Budget & Currency Calculator (rate is USER-ENTERED, never live/fetched;
    # daily-limit plan + start-tracking create the travel budget on approval)
    ("trips", "fin_trips", [
        {"name": "name", "type": "str", "max": 200, "required": True},
        {"name": "currency", "type": "str", "max": 3, "required": True},
        {"name": "rate", "type": "num", "min": 0},
        {"name": "budget", "type": "money", "required": True},
        {"name": "start_date", "type": "date"},
        {"name": "end_date", "type": "date"},
        {"name": "note", "type": "str", "max": 500},
    ], "start_date IS NULL, start_date DESC, id DESC"),
    # 90 Market Expense Log
    ("market", "fin_market", [
        {"name": "item", "type": "str", "max": 200, "required": True},
        {"name": "price", "type": "money", "required": True},
        {"name": "log_date", "type": "date", "required": True},
        {"name": "shop", "type": "str", "max": 200},
        {"name": "note", "type": "str", "max": 500},
    ], "log_date DESC, id DESC"),
    # 91 Insurance Policy Tracker
    ("insurance", "fin_insurance", [
        {"name": "provider", "type": "str", "max": 200, "required": True},
        {"name": "policy_type", "type": "enum", "allowed": ["health", "life", "vehicle", "other"], "default": "health"},
        {"name": "holder", "type": "str", "max": 200},
        {"name": "premium", "type": "money0"},
        {"name": "premium_due", "type": "date"},
        {"name": "coverage", "type": "str", "max": 1000},
        {"name": "maturity_date", "type": "date"},
        {"name": "note", "type": "str", "max": 500},
    ], "premium_due IS NULL, premium_due, id DESC"),
    # 92 Subscription Manager (never cancels anything itself)
    ("subscriptions", "fin_subscriptions", [
        {"name": "name", "type": "str", "max": 200, "required": True},
        {"name": "cost", "type": "money", "required": True},
        {"name": "cycle", "type": "enum", "allowed": ["monthly", "yearly"], "default": "monthly"},
        {"name": "renewal_date", "type": "date"},
        {"name": "last_used_date", "type": "date"},
        {"name": "note", "type": "str", "max": 500},
    ], "renewal_date IS NULL, renewal_date, id DESC"),
    # 93 Emergency Fund Planner (plan draft only; no money moves)
    ("emergency-plans", "fin_emergency_plans", [
        {"name": "title", "type": "str", "max": 200, "required": True},
        {"name": "amount_needed", "type": "money", "required": True},
        {"name": "saved_amount", "type": "money0"},
        {"name": "deadline", "type": "date"},
        {"name": "note", "type": "str", "max": 500},
    ], "deadline IS NULL, deadline, id DESC"),
    # 94 Offer & Discount Comparator (prices are user-entered, never fetched)
    ("offers", "fin_offers", [
        {"name": "store", "type": "str", "max": 200, "required": True},
        {"name": "item", "type": "str", "max": 200, "required": True},
        {"name": "old_price", "type": "money0"},
        {"name": "offer_price", "type": "money", "required": True},
        {"name": "expiry", "type": "date"},
        {"name": "coupon", "type": "str", "max": 100},
        {"name": "note", "type": "str", "max": 500},
    ], "expiry IS NULL, expiry, id DESC"),
    # 95 Receipt Scan & Storage (OCR NOT available: user types the details; photo optional)
    ("receipts", "fin_receipts", [
        {"name": "store", "type": "str", "max": 200, "required": True},
        {"name": "total", "type": "money", "required": True},
        {"name": "receipt_date", "type": "date", "required": True},
        {"name": "category", "type": "enum", "allowed": CATEGORIES, "default": "general"},
        {"name": "warranty", "type": "bool", "default": 0},
        {"name": "image_url", "type": "str", "max": 300},
        {"name": "note", "type": "str", "max": 500},
    ], "receipt_date DESC, id DESC"),
    # 96 Family Monthly Budget
    ("family-budgets", "fin_family_budgets", [
        {"name": "month", "type": "str", "max": 7, "required": True},
        {"name": "category", "type": "enum", "allowed": CATEGORIES, "required": True},
        {"name": "limit_amount", "type": "money", "required": True},
        {"name": "note", "type": "str", "max": 500},
    ], "month DESC, category"),
    # 97 Suspicious Transaction Alert (rule-based on YOUR OWN manual records only)
    ("alerts", "fin_alerts", [
        {"name": "description", "type": "str", "max": 500, "required": True},
        {"name": "amount", "type": "money0"},
        {"name": "status", "type": "enum", "allowed": ["new", "checked", "false_alarm"], "default": "new"},
        {"name": "note", "type": "str", "max": 500},
    ], "id DESC"),
    # 98 Event Budget Planner
    ("events", "fin_events", [
        {"name": "name", "type": "str", "max": 200, "required": True},
        {"name": "event_date", "type": "date"},
        {"name": "guests", "type": "int", "min": 0, "max": 100000},
        {"name": "note", "type": "str", "max": 500},
    ], "event_date IS NULL, event_date, id DESC"),
    # 99 Education Expense Tracker
    ("education", "fin_education", [
        {"name": "student", "type": "str", "max": 200, "required": True},
        {"name": "category", "type": "enum", "allowed": ["fee", "books", "coaching", "exam", "other"], "default": "fee"},
        {"name": "amount", "type": "money", "required": True},
        {"name": "due_date", "type": "date"},
        {"name": "paid", "type": "bool", "default": 0},
        {"name": "note", "type": "str", "max": 500},
    ], "due_date IS NULL, due_date, id DESC"),
]

FIN_V3_CHILD = [
    # card transactions (81) — child of cards
    ("card-transactions", "cards", "fin_cards", "card_id", "fin_card_txns", [
        {"name": "merchant", "type": "str", "max": 200, "required": True},
        {"name": "amount", "type": "money", "required": True},
        {"name": "txn_date", "type": "date", "required": True},
        {"name": "flagged", "type": "bool", "default": 0},
        {"name": "note", "type": "str", "max": 500},
    ], "txn_date DESC, id DESC"),
    # trip expenses (88) — child of trips
    ("trip-expenses", "trips", "fin_trips", "trip_id", "fin_trip_expenses", [
        {"name": "title", "type": "str", "max": 200, "required": True},
        {"name": "amount", "type": "money", "required": True},
        {"name": "expense_date", "type": "date", "required": True},
        {"name": "note", "type": "str", "max": 500},
    ], "expense_date DESC, id DESC"),
    # family members (96) — child of family budgets
    ("family-members", "family-budgets", "fin_family_budgets", "budget_id", "fin_family_members", [
        {"name": "name", "type": "str", "max": 200, "required": True},
        {"name": "share_amount", "type": "money", "required": True},
        {"name": "note", "type": "str", "max": 500},
    ], "id"),
    # event budget lines (98) — child of events
    ("event-items", "events", "fin_events", "event_id", "fin_event_items", [
        {"name": "category", "type": "str", "max": 200, "required": True},
        {"name": "budgeted", "type": "money", "required": True},
        {"name": "spent", "type": "money0"},
        {"name": "note", "type": "str", "max": 500},
    ], "id"),
]

for _slug, _table, _fields, _order in FIN_V3:
    TABLES.append(_table_sql(_table, _fields))
    _register_crud(_slug, _table, _fields, _order)
for _slug, _pslug, _ptable, _pcol, _table, _fields, _order in FIN_V3_CHILD:
    TABLES.append(_table_sql(_table, _fields, "%s INTEGER NOT NULL" % _pcol))
    _register_child(_slug, _pslug, _ptable, _pcol, _table, _fields, _order)

META["features"] = sorted(set(META["features"]) |
                          {80, 81, 82, 83, 85, 86, 87, 88, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99})

# ---------- v3 custom actions ----------
def pay_loan(h, user, body, query, params):
    amount = _money(body.get("amount"))
    conn = db.get_conn()
    try:
        row = own_row(conn, "fin_loans", _row_id(params), user["id"])
        remaining = round(max(0.0, row["remaining_amount"] - amount), 2)
        status = "paid" if remaining <= 0 else row["status"]
        conn.execute("UPDATE fin_loans SET remaining_amount=?, status=? WHERE id=?",
                     (remaining, status, row["id"]))
        audit_action(conn, user["id"], "finance_loan_pay", row["title"])
        conn.commit()
        r = conn.execute("SELECT * FROM fin_loans WHERE id=?", (row["id"],)).fetchone()
        return ok({"item": dict(r)})
    finally:
        conn.close()


def settle_lend(h, user, body, query, params):
    amount = None
    if body.get("amount") is not None:
        amount = _money(body.get("amount"))
    conn = db.get_conn()
    try:
        row = own_row(conn, "fin_lend", _row_id(params), user["id"])
        outstanding = round(max(0.0, row["outstanding"] - (amount if amount is not None else row["outstanding"])), 2)
        settled = 1 if outstanding <= 0 else 0
        conn.execute("UPDATE fin_lend SET outstanding=?, settled=? WHERE id=?",
                     (outstanding, settled, row["id"]))
        conn.commit()
        r = conn.execute("SELECT * FROM fin_lend WHERE id=?", (row["id"],)).fetchone()
        return ok({"item": dict(r)})
    finally:
        conn.close()


def draft_lend_followup(h, user, body, query, params):
    """Draft (only a draft — never sent) for a polite follow-up message."""
    conn = db.get_conn()
    try:
        row = own_row(conn, "fin_lend", _row_id(params), user["id"])
        if row["direction"] == "lent":
            text = ("Hi %s, hope you're doing well. Just a gentle reminder about the "
                    "৳%.2f I lent you — no rush at all, whenever you can. Thanks!"
                    % (row["person"], row["outstanding"]))
            text_bn = ("আসসালামু আলাইকুম %s, আশা করি ভালো আছেন। ৳%.2f ধারের বিষয়টি "
                       "মনে করিয়ে দিলাম — তাড়া নেই, সুবিধামতো দিলেই হবে। ধন্যবাদ।"
                       % (row["person"], row["outstanding"]))
        else:
            text = ("Hi %s, I wanted to let you know I plan to return the ৳%.2f I "
                    "borrowed from you soon. Thank you for helping me out."
                    % (row["person"], row["outstanding"]))
            text_bn = ("আসসালামু আলাইকুম %s, আপনার কাছ থেকে নেওয়া ৳%.2f শীঘ্রই "
                       "ফেরত দেব বলে জানাচ্ছি। সাহায্যের জন্য ধন্যবাদ।"
                       % (row["person"], row["outstanding"]))
        return ok({"draft_en": text, "draft_bn": text_bn,
                   "note_bn": "এটি শুধু খসড়া — অ্যাপ নিজে কাউকে মেসেজ পাঠায় না।",
                   "note_en": "Draft only — the app never sends a message by itself."})
    finally:
        conn.close()


def alerts_scan(h, user, body, query, params):
    """Rule-based scan over YOUR OWN manual card transactions only.
    Flags a transaction when it is at/above the card's own alert threshold
    (which you set) — no live bank feed exists, so nothing here is live."""
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT t.*, c.name AS card_name, c.alert_threshold FROM fin_card_txns t "
            "JOIN fin_cards c ON c.id=t.card_id WHERE t.user_id=? ORDER BY t.txn_date DESC",
            (user["id"],)).fetchall()
        flagged = []
        for r in rows:
            d = dict(r)
            th = d.get("alert_threshold") or 0
            if d.get("flagged") or (th and d["amount"] >= th):
                d["reason"] = "at or above your alert threshold" if th else "flagged by you"
                flagged.append(d)
        manual = conn.execute(
            "SELECT * FROM fin_alerts WHERE user_id=? AND status='new' ORDER BY id DESC",
            (user["id"],)).fetchall()
        return ok({"flagged_transactions": flagged, "manual_alerts": row_dicts(manual),
                   "note_bn": "সতর্কতা শুধু আপনার নিজের লেখা লেনদেন থেকে — লাইভ ব্যাংক ফিড নেই।",
                   "note_en": "Alerts come only from transactions you entered yourself — there is no live bank feed."})
    finally:
        conn.close()


def subscription_total(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = [dict(x) for x in conn.execute(
            "SELECT * FROM fin_subscriptions WHERE user_id=?", (user["id"],)).fetchall()]
        total = 0.0
        unused = []
        today = date.today()
        for r in rows:
            total += r["cost"] if r["cycle"] == "monthly" else r["cost"] / 12.0
            if r.get("last_used_date"):
                try:
                    if (today - date.fromisoformat(r["last_used_date"])).days > 60:
                        unused.append(r)
                except ValueError:
                    pass
            # no last_used_date recorded -> unknown, not "unused"
        return ok({"monthly_total": round(total, 2), "count": len(rows),
                   "unused": unused,
                   "note_bn": "বছরের সাবস্ক্রিপশনকে ১২ দিয়ে ভাগ করে মাসিক হিসাব করা হয়েছে।",
                   "note_en": "Yearly subscriptions are divided by 12 for the monthly total."})
    finally:
        conn.close()


def orders_summary(h, user, body, query, params):
    month = _month(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT status, COUNT(*) AS n, COALESCE(SUM(amount),0) AS t FROM fin_orders "
            "WHERE user_id=? AND strftime('%Y-%m', order_date)=? GROUP BY status",
            (user["id"], month)).fetchall()
        total = conn.execute(
            "SELECT COALESCE(SUM(amount),0) AS t FROM fin_orders "
            "WHERE user_id=? AND strftime('%Y-%m', order_date)=?",
            (user["id"], month)).fetchone()["t"]
        return ok({"month": month, "total": round(total, 2),
                   "by_status": [{"status": r["status"], "count": r["n"], "total": r["t"]} for r in rows],
                   "note_bn": "শুধু আপনার লেখা অর্ডারের হিসাব — দারাজ/চালডালের লাইভ ট্র্যাকিং নেই।",
                   "note_en": "Only orders you entered — no live Daraz/Chaldal tracking."})
    finally:
        conn.close()


def market_weekly(h, user, body, query, params):
    from datetime import datetime as _dtm
    week = (query.get("week_start") or [""])[0] or date.today().isoformat()
    try:
        start = _dtm.strptime(week, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError("week_start must be YYYY-MM-DD")
    end = start + _td(days=6)
    prev_start = start - _td(days=7)
    prev_end = start - _td(days=1)
    conn = db.get_conn()
    try:
        def _sum(a, b):
            return conn.execute(
                "SELECT COALESCE(SUM(price),0) AS t, COUNT(*) AS n FROM fin_market "
                "WHERE user_id=? AND log_date>=? AND log_date<=?",
                (user["id"], a.isoformat(), b.isoformat())).fetchone()
        cur, prev = _sum(start, end), _sum(prev_start, prev_end)
        items = conn.execute(
            "SELECT * FROM fin_market WHERE user_id=? AND log_date>=? AND log_date<=? "
            "ORDER BY log_date", (user["id"], start.isoformat(), end.isoformat())).fetchall()
        return ok({"week_start": start.isoformat(), "week_end": end.isoformat(),
                   "total": round(cur["t"], 2), "items": cur["n"],
                   "prev_week_total": round(prev["t"], 2),
                   "change": round(cur["t"] - prev["t"], 2),
                   "details": row_dicts(items)})
    finally:
        conn.close()


def family_budget_report(h, user, body, query, params):
    month = _month(query)
    conn = db.get_conn()
    try:
        budgets = conn.execute(
            "SELECT * FROM fin_family_budgets WHERE user_id=? AND month=? ORDER BY category",
            (user["id"], month)).fetchall()
        out = []
        for b in budgets:
            d = dict(b)
            spent = conn.execute(
                "SELECT COALESCE(SUM(amount),0) AS t FROM expenses "
                "WHERE user_id=? AND category=? AND strftime('%Y-%m', created_at)=?",
                (user["id"], b["category"], month)).fetchone()["t"]
            d["spent"] = round(spent, 2)
            d["remaining"] = round(b["limit_amount"] - spent, 2)
            d["over"] = spent > b["limit_amount"]
            d["members"] = row_dicts(conn.execute(
                "SELECT * FROM fin_family_members WHERE budget_id=? ORDER BY id",
                (b["id"],)).fetchall())
            out.append(d)
        return ok({"month": month, "budgets": out})
    finally:
        conn.close()


def trip_report(h, user, body, query, params):
    conn = db.get_conn()
    try:
        trip = own_row(conn, "fin_trips", _row_id(params), user["id"])
        exps = conn.execute(
            "SELECT * FROM fin_trip_expenses WHERE trip_id=? ORDER BY expense_date",
            (trip["id"],)).fetchall()
        spent = round(sum(e["amount"] for e in exps), 2)
        pct = round(100 * spent / trip["budget"], 1) if trip["budget"] else 0
        spent_bdt = round(spent * (trip["rate"] or 0), 2) if trip.get("rate") else None
        return ok({"trip": dict(trip), "expenses": row_dicts(exps),
                   "spent": spent, "remaining": round(trip["budget"] - spent, 2),
                   "pct_used": pct, "over_80": pct >= 80,
                   "spent_bdt_estimate": spent_bdt,
                   "note_bn": "মুদ্রার হার আপনার নিজের লেখা — লাইভ রেট নয়; টাকার হিসাবটি আনুমানিক।",
                   "note_en": "The exchange rate is one you entered — not a live rate; the BDT figure is an estimate."})
    finally:
        conn.close()


def event_report(h, user, body, query, params):
    conn = db.get_conn()
    try:
        ev = own_row(conn, "fin_events", _row_id(params), user["id"])
        items = conn.execute(
            "SELECT * FROM fin_event_items WHERE event_id=? ORDER BY id",
            (ev["id"],)).fetchall()
        budgeted = round(sum(i["budgeted"] for i in items), 2)
        spent = round(sum(i["spent"] or 0 for i in items), 2)
        out = []
        for i in items:
            d = dict(i)
            d["over"] = (i["spent"] or 0) > i["budgeted"]
            out.append(d)
        return ok({"event": dict(ev), "items": out, "budgeted_total": budgeted,
                   "spent_total": spent, "remaining": round(budgeted - spent, 2),
                   "over_budget": spent > budgeted})
    finally:
        conn.close()


def tax_estimate(h, user, body, query, params):
    """Draft only: taxable income = income − deductions you entered.
    No tax rate is applied and no return is filed — rates change, so the
    result is labelled an estimate and you must check with NBR/your adviser."""
    income = clean_float(body.get("income"), name="income", minimum=0, maximum=1e12)
    deductions = clean_float(body.get("deductions"), name="deductions", minimum=0, maximum=1e12, default=0)
    taxable = round(max(0.0, income - deductions), 2)
    return ok({"income": income, "deductions": deductions, "taxable_income_draft": taxable,
               "label_bn": "এটি শুধু করযোগ্য আয়ের খসড়া হিসাব — করের হার ধরা হয়নি, রিটার্ন জমা দেওয়া হয় না।",
               "label_en": "Draft taxable-income figure only — no tax rate applied, nothing is filed."})


def emergency_plan_draft(h, user, body, query, params):
    amount = _money(body.get("amount_needed"), "amount_needed")
    months = clean_int(body.get("months"), name="months", minimum=1, maximum=120, default=6)
    saved = clean_float(body.get("already_saved"), name="already_saved", minimum=0, maximum=1e9, default=0)
    per_month = round(max(0.0, amount - saved) / months, 2)
    return ok({"amount_needed": amount, "already_saved": saved, "months": months,
               "save_per_month": per_month,
               "options_bn": ["খরচ কমিয়ে মাসে ৳%.2f জমান" % per_month,
                              "লক্ষ্য পূরণে %d মাস সময় নিন" % months,
                              "জরুরি খরচের রসিদ সংরক্ষণ করুন"],
               "options_en": ["Cut spending and save ৳%.2f per month" % per_month,
                              "Take %d months to reach the goal" % months,
                              "Keep receipts of the emergency expense"],
               "label_bn": "পরিকল্পনার খসড়া — কোনো টাকা সরানো হয় না।",
               "label_en": "Planning draft only — no money is moved."})


def upload_receipt(h, user, body, query, params):
    """Multipart receipt photo (PNG/JPEG ≤ 5 MB) + JSON-ish fields.
    OCR is NOT available: the user types store/total/date themselves."""
    from modules._common import parse_multipart
    import secrets, os
    fields, files = parse_multipart(h._read_body(), h.headers.get("Content-Type"))
    if "photo" not in files:
        raise ValueError("receipt photo is required (field 'photo')")
    fname, data = files["photo"]
    if len(data) > 5 * 1024 * 1024:
        raise ValueError("photo is too large (max 5 MB)")
    if data[:4] == b"\x89PNG":
        ext = "png"
    elif data[:3] == b"\xff\xd8\xff":
        ext = "jpg"
    else:
        raise ValueError("photo must be PNG or JPEG")
    store = clean_str(fields.get("store"), 200, required=True, name="store")
    total = clean_float(fields.get("total"), name="total", minimum=0.01, maximum=1e9)
    receipt_date = clean_date(fields.get("receipt_date"), name="receipt_date", required=True)
    category = clean_enum(fields.get("category"), CATEGORIES, name="category", default="general")
    warranty = 1 if fields.get("warranty") in ("1", "true") else 0
    note = clean_str(fields.get("note"), 500, name="note")
    updir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "uploads", "receipts")
    os.makedirs(updir, exist_ok=True)
    rel = "uploads/receipts/%s.%s" % (secrets.token_hex(8), ext)
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), rel), "wb") as f:
        f.write(data)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO fin_receipts (user_id, store, total, receipt_date, category, warranty, image_url, note) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], store, total, receipt_date, category, warranty, "/" + rel, note))
        conn.commit()
        row = conn.execute("SELECT * FROM fin_receipts WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


# ---------- scheduler: generic schedule/list + executors ----------
FIN_SCHEDULED_KINDS = {
    "finance_bill_due", "finance_loan_due", "finance_investment_maturing",
    "finance_subscription_renewal", "finance_insurance_premium_due",
}


def schedule_v3(h, user, body, query, params):
    kind = clean_str(body.get("kind"), 100, required=True, name="kind")
    if kind not in FIN_SCHEDULED_KINDS:
        raise ValueError("unknown scheduled kind for finance: %s" % kind)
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
            % ", ".join("?" * len(FIN_SCHEDULED_KINDS)),
            [user["id"]] + sorted(FIN_SCHEDULED_KINDS)).fetchall()
        return ok({"items": row_dicts(rows),
                   "note_bn": "রিমাইন্ডার শুধু সার্ভার চালু থাকলে কাজ করে; কিছুই নিজে থেকে পাঠানো হয় না।",
                   "note_en": "Reminders only fire while the server is running; nothing is ever sent automatically."})
    finally:
        conn.close()


def _remind(conn, user, title):
    conn.execute("INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
                 (user["id"], title, date.today().isoformat()))
    return {"notified": True, "title": title}


def _sched_bill_due(conn, user, payload):
    row = conn.execute("SELECT * FROM fin_bills WHERE id=? AND user_id=?",
                       (payload.get("bill_id"), user["id"])).fetchone()
    if row is None or row["paid"]:
        return {"notified": False, "reason": "bill gone or paid"}
    return _remind(conn, user, "💰 বিল বাকি / Bill due: %s — ৳%.2f (due %s)" % (
        row["title"], row["amount"], row["due_date"] or "—"))


def _sched_loan_due(conn, user, payload):
    row = conn.execute("SELECT * FROM fin_loans WHERE id=? AND user_id=?",
                       (payload.get("loan_id"), user["id"])).fetchone()
    if row is None or row["status"] == "paid":
        return {"notified": False, "reason": "loan gone or paid"}
    return _remind(conn, user, "🏦 কিস্তি আসছে / EMI due soon: %s — ৳%.2f (remaining ৳%.2f)" % (
        row["title"], row["monthly_emi"] or 0, row["remaining_amount"]))


def _sched_investment(conn, user, payload):
    row = conn.execute("SELECT * FROM fin_investments WHERE id=? AND user_id=?",
                       (payload.get("investment_id"), user["id"])).fetchone()
    if row is None:
        return {"notified": False, "reason": "investment gone"}
    return _remind(conn, user, "📈 বিনিয়োগের মেয়াদ আসছে / Investment maturing: %s (maturity %s)" % (
        row["name"], row["maturity_date"] or "—"))


def _sched_subscription(conn, user, payload):
    row = conn.execute("SELECT * FROM fin_subscriptions WHERE id=? AND user_id=?",
                       (payload.get("subscription_id"), user["id"])).fetchone()
    if row is None:
        return {"notified": False, "reason": "subscription gone"}
    return _remind(conn, user, "🔁 সাবস্ক্রিপশন নবায়ন আসছে / Subscription renews soon: %s — ৳%.2f" % (
        row["name"], row["cost"]))


def _sched_insurance(conn, user, payload):
    row = conn.execute("SELECT * FROM fin_insurance WHERE id=? AND user_id=?",
                       (payload.get("insurance_id"), user["id"])).fetchone()
    if row is None:
        return {"notified": False, "reason": "policy gone"}
    return _remind(conn, user, "🛡️ বীমার প্রিমিয়াম আসছে / Insurance premium due: %s — ৳%.2f" % (
        row["provider"], row["premium"] or 0))


SCHEDULED_ACTIONS = {
    "finance_bill_due": _sched_bill_due,
    "finance_loan_due": _sched_loan_due,
    "finance_investment_maturing": _sched_investment,
    "finance_subscription_renewal": _sched_subscription,
    "finance_insurance_premium_due": _sched_insurance,
}

# Auto-schedule reminders when the user creates a dated record (the user
# asked for the reminder by creating the record; the job only creates a
# reminder row — it never sends or pays anything).
_orig_create_loans = globals()["create_loans"]


def create_loans(h, user, body, query, params):
    status, payload = _orig_create_loans(h, user, body, query, params)
    if status == 201:
        run_at = _due_run_at(payload["item"].get("next_due"), 3)
        if run_at:
            conn = db.get_conn()
            try:
                _schedule(conn, user["id"], "finance_loan_due",
                          {"loan_id": payload["item"]["id"]}, run_at)
                conn.commit()
            finally:
                conn.close()
    return status, payload


_orig_create_investments = globals()["create_investments"]


def create_investments(h, user, body, query, params):
    status, payload = _orig_create_investments(h, user, body, query, params)
    if status == 201:
        run_at = _due_run_at(payload["item"].get("maturity_date"), 30)
        if run_at:
            conn = db.get_conn()
            try:
                _schedule(conn, user["id"], "finance_investment_maturing",
                          {"investment_id": payload["item"]["id"]}, run_at)
                conn.commit()
            finally:
                conn.close()
    return status, payload


_orig_create_subscriptions = globals()["create_subscriptions"]


def create_subscriptions(h, user, body, query, params):
    status, payload = _orig_create_subscriptions(h, user, body, query, params)
    if status == 201:
        run_at = _due_run_at(payload["item"].get("renewal_date"), 3)
        if run_at:
            conn = db.get_conn()
            try:
                _schedule(conn, user["id"], "finance_subscription_renewal",
                          {"subscription_id": payload["item"]["id"]}, run_at)
                conn.commit()
            finally:
                conn.close()
    return status, payload


_orig_create_insurance = globals()["create_insurance"]


def create_insurance(h, user, body, query, params):
    status, payload = _orig_create_insurance(h, user, body, query, params)
    if status == 201:
        run_at = _due_run_at(payload["item"].get("premium_due"), 7)
        if run_at:
            conn = db.get_conn()
            try:
                _schedule(conn, user["id"], "finance_insurance_premium_due",
                          {"insurance_id": payload["item"]["id"]}, run_at)
                conn.commit()
            finally:
                conn.close()
    return status, payload

    # ---------- SMS expense / card / currency (features 76, 81, 88) ----------
# The user pastes their own SMS text — the app never reads SMS or mail
# itself, and no money is ever sent, paid or moved. Parse returns a
# preview; apply saves the record only after the user approves it.


def _sms_preview(conn, user_id, parsed, category):
    """Today's spend + this month's remaining budget for the category."""
    today = date.today().isoformat()
    month = today[:7]
    today_spent = conn.execute(
        "SELECT COALESCE(SUM(amount),0) AS t FROM expenses WHERE user_id=?"
        " AND date(created_at)=?", (user_id, today)).fetchone()["t"]
    budget = conn.execute(
        "SELECT limit_amount FROM fin_budgets WHERE user_id=? AND category=? AND month=?",
        (user_id, category, month)).fetchone()
    month_spent = conn.execute(
        "SELECT COALESCE(SUM(amount),0) AS t FROM expenses WHERE user_id=?"
        " AND category=? AND strftime('%Y-%m', created_at)=?",
        (user_id, category, month)).fetchone()["t"]
    return {"today_spent": round(today_spent, 2),
            "month_spent_in_category": round(month_spent, 2),
            "month_budget": budget["limit_amount"] if budget else None,
            "month_remaining": round(budget["limit_amount"] - month_spent, 2) if budget else None}


def _sms_title(parsed):
    if parsed.get("counterparty"):
        return "SMS: %s ৳%.2f" % (parsed["counterparty"], parsed["amount"])
    return "SMS: %s ৳%.2f" % (parsed["channel"] or "payment", parsed["amount"])


def sms_parse(h, user, body, query, params):
    """Feature 76 (preview): parse a pasted bank/bKash/Nagad SMS into an
    expense preview — today's spend, suggested category, remaining
    budget. Nothing is saved yet."""
    text = clean_str(body.get("text"), 2000, required=True, name="text")
    parsed = parse_sms_transaction(text)
    if parsed is None:
        raise ValueError("no amount found in this message — paste the full SMS text")
    category = suggest_expense_category(text)
    conn = db.get_conn()
    try:
        preview = _sms_preview(conn, user["id"], parsed, category)
    finally:
        conn.close()
    return ok({"parsed": parsed, "suggested_category": category,
               "suggested_title": _sms_title(parsed),
               "kind": "income" if parsed["direction"] == "received" else "expense",
               "preview": preview,
               "note_bn": "এটি শুধু প্রিভিউ — অনুমোদন দিলে তবেই হিসাব সংরক্ষিত হবে; কোনো টাকা পাঠানো বা কাটা হয়নি।",
               "note_en": "Preview only — the record is saved only after you approve it; no money was sent or deducted."})


def sms_apply(h, user, body, query, params):
    """Feature 76 (apply): save the parsed SMS as an expense (money
    sent/paid) or income (money received), after the user's approval."""
    text = clean_str(body.get("text"), 2000, required=True, name="text")
    parsed = parse_sms_transaction(text)
    if parsed is None:
        raise ValueError("no amount found in this message — paste the full SMS text")
    category = clean_str(body.get("category"), 50, name="category") or suggest_expense_category(text)
    if category not in CATEGORIES:
        category = "general"
    title = clean_str(body.get("title"), 200, name="title") or _sms_title(parsed)
    conn = db.get_conn()
    try:
        if parsed["direction"] == "received":
            cur = conn.execute(
                "INSERT INTO fin_incomes (user_id, title, amount, source, received_date)"
                " VALUES (?, ?, ?, ?, ?)",
                (user["id"], title, parsed["amount"],
                 parsed["channel"] if parsed["channel"] in SOURCES else "other",
                 date.today().isoformat()))
            audit_action(conn, user["id"], "finance_sms_income", title)
            conn.commit()
            row = conn.execute("SELECT * FROM fin_incomes WHERE id=?", (cur.lastrowid,)).fetchone()
            return ok({"kind": "income", "item": dict(row),
                       "preview": _sms_preview(conn, user["id"], parsed, category)}, status=201)
        cur = conn.execute(
            "INSERT INTO expenses (user_id, title, amount, category) VALUES (?, ?, ?, ?)",
            (user["id"], title, parsed["amount"], category))
        audit_action(conn, user["id"], "finance_sms_expense", title)
        conn.commit()
        row = conn.execute("SELECT * FROM expenses WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"kind": "expense", "item": dict(row),
                   "preview": _sms_preview(conn, user["id"], parsed, category)}, status=201)
    finally:
        conn.close()


_CARD_BRAND_RE = re.compile(r"\b(visa|mastercard|master card|amex|american express|unionpay)\b",
                            re.IGNORECASE)
_CARD_LAST4_RE = re.compile(r"(?:ending|ends|x{4}|\*{4}|•{4})\s*(\d{4})", re.IGNORECASE)


def _parse_card_sms(text):
    """Parse a pasted card SMS: brand, last-4, amount, due date, kind.
    kind is 'bill' when the message talks about a bill/due date,
    otherwise 'transaction'. Returns None when no amount is found."""
    parsed = parse_sms_transaction(text)
    if parsed is None:
        return None
    low = text.lower()
    brand = _CARD_BRAND_RE.search(text)
    last4 = _CARD_LAST4_RE.search(text)
    due = extract_due_date(text)
    is_bill = any(w in low for w in ("bill", "due", "minimum due", "total due",
                                     "statement", "বিল"))
    return {"amount": parsed["amount"], "direction": parsed["direction"],
            "channel": parsed["channel"], "counterparty": parsed["counterparty"],
            "trx_id": parsed["trx_id"], "raw": parsed["raw"],
            "brand": brand.group(1).title() if brand else "",
            "last4": last4.group(1) if last4 else "",
            "due_date": due, "kind": "bill" if is_bill else "transaction"}


def card_sms_parse(h, user, body, query, params):
    """Feature 81 (preview): parse a pasted card SMS — bill amount,
    due date, card match — before anything is saved."""
    text = clean_str(body.get("text"), 2000, required=True, name="text")
    card = _parse_card_sms(text)
    if card is None:
        raise ValueError("no amount found in this message — paste the full card SMS text")
    conn = db.get_conn()
    try:
        match = None
        if card["last4"]:
            row = conn.execute(
                "SELECT * FROM fin_cards WHERE user_id=? AND last4=?",
                (user["id"], card["last4"])).fetchone()
            match = dict(row) if row else None
        return ok({"parsed": card, "matched_card": match,
                   "note_bn": "প্রিভিউ — অনুমোদন দিলে তবেই বিল/লেনদেন সংরক্ষিত হবে ও রিমাইন্ডার চালু হবে; কার্ড দিয়ে কিছু কেনা হয়নি।",
                   "note_en": "Preview — the bill/transaction is saved and the reminder started only after you approve it; nothing was bought with the card."})
    finally:
        conn.close()


def card_sms_apply(h, user, body, query, params):
    """Feature 81 (apply): save the parsed card SMS. A bill updates the
    card's bill + due date AND creates a bill record with a reminder.
    A transaction is logged against the card (matched by card_id or
    last-4; a new card row is created from the SMS hint if needed)."""
    text = clean_str(body.get("text"), 2000, required=True, name="text")
    card = _parse_card_sms(text)
    if card is None:
        raise ValueError("no amount found in this message — paste the full card SMS text")
    card_id = body.get("card_id")
    card_id = clean_int(card_id, "card_id", minimum=1) if card_id is not None else None
    conn = db.get_conn()
    try:
        row = None
        if card_id is not None:
            row = own_row(conn, "fin_cards", card_id, user["id"])
        elif card["last4"]:
            r = conn.execute("SELECT * FROM fin_cards WHERE user_id=? AND last4=?",
                             (user["id"], card["last4"])).fetchone()
            row = r
        if card["kind"] == "bill":
            name = clean_str(body.get("card_name"), 200, name="card_name")
            if row is None:
                name = name or ("%s card ••••%s" % (card["brand"] or "Card", card["last4"] or "????"))
                cur = conn.execute(
                    "INSERT INTO fin_cards (user_id, name, last4, bill_amount, due_date)"
                    " VALUES (?, ?, ?, ?, ?)",
                    (user["id"], name, card["last4"], card["amount"], card["due_date"]))
                row = conn.execute("SELECT * FROM fin_cards WHERE id=?", (cur.lastrowid,)).fetchone()
            else:
                conn.execute(
                    "UPDATE fin_cards SET bill_amount=?, due_date=? WHERE id=?",
                    (card["amount"], card["due_date"], row["id"]))
                row = conn.execute("SELECT * FROM fin_cards WHERE id=?", (row["id"],)).fetchone()
            # A bill record (with its reminder row) is the reminder that
            # starts only after this approval.
            bill_title = "Card bill — %s" % row["name"]
            bill_id = _insert_bill(conn, user["id"], bill_title, card["amount"],
                                   card["due_date"], "card",
                                   "from card SMS (pasted by user)")
            audit_action(conn, user["id"], "finance_card_bill", bill_title)
            conn.commit()
            return ok({"kind": "bill", "card": dict(row), "bill_id": bill_id,
                       "reminder": "bill reminder set for the due date" if card["due_date"] else "no due date in the SMS — add one to the bill to get a reminder"},
                      status=201)
        # transaction
        if row is None:
            raise ValueError("no matching card — pass card_id, or create the card first")
        cur = conn.execute(
            "INSERT INTO fin_card_txns (user_id, card_id, amount, txn_date, merchant, note)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], row["id"], card["amount"], date.today().isoformat(),
             card["counterparty"] or "card purchase", "from card SMS (pasted by user)"))
        audit_action(conn, user["id"], "finance_card_txn", row["name"])
        conn.commit()
        txn = conn.execute("SELECT * FROM fin_card_txns WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"kind": "transaction", "card": dict(row), "transaction": dict(txn)}, status=201)
    finally:
        conn.close()


def currency_convert(h, user, body, query, params):
    """Feature 88 (calculator): convert between BDT and another currency
    using a rate the user supplies (or a trip's stored rate). Rates are
    NEVER fetched live and never invented — without a rate there is no
    conversion."""
    amount = clean_float((query.get("amount") or [""])[0], "amount", minimum=0)
    src = clean_str((query.get("from") or [""])[0], 3, required=True, name="from").upper()
    dst = clean_str((query.get("to") or [""])[0], 3, required=True, name="to").upper()
    if src == dst:
        return ok({"amount": amount, "from": src, "to": dst, "converted": amount,
                   "rate": 1.0, "rate_source": "same currency"})
    rate = None
    rate_source = ""
    trip_id = (query.get("trip_id") or [""])[0]
    if trip_id:
        conn = db.get_conn()
        try:
            trip = own_row(conn, "fin_trips", clean_int(trip_id, "trip_id", minimum=1), user["id"])
            if trip.get("rate"):
                rate = float(trip["rate"])
                rate_source = "your saved rate for trip '%s' (1 %s = %.4g BDT)" % (
                    trip["name"], trip["currency"], rate)
        finally:
            conn.close()
    if rate is None:
        rate_s = (query.get("rate") or [""])[0]
        if rate_s:
            rate = clean_float(rate_s, "rate", minimum=0)
            rate_source = "rate you supplied in this request (1 %s = %.4g BDT)" % (src if src != "BDT" else dst, rate)
    if rate is None or rate <= 0:
        raise ValueError("no exchange rate — pass ?rate= (your own rate, e.g. from your bank) or ?trip_id=")
    if src == "BDT":
        converted = round(amount / rate, 2)
    elif dst == "BDT":
        converted = round(amount * rate, 2)
    else:
        raise ValueError("convert via BDT only — pass from=BDT or to=BDT (no cross rates are stored)")
    return ok({"amount": amount, "from": src, "to": dst, "converted": converted,
               "rate": rate, "rate_source": rate_source,
               "note": "The rate is user-entered, never live — check your bank before exchanging money."})


def trip_plan(h, user, body, query, params):
    """Feature 88 (preview): daily spend limit for a trip — budget /
    days, in the trip currency and in BDT at the trip's user-entered
    rate. Nothing is tracked until start-tracking is approved."""
    conn = db.get_conn()
    try:
        trip = own_row(conn, "fin_trips", _row_id(params), user["id"])
        days_s = (query.get("days") or [""])[0]
        if days_s:
            days = clean_int(days_s, "days", minimum=1, maximum=365)
        elif trip.get("start_date") and trip.get("end_date"):
            d0 = date.fromisoformat(trip["start_date"])
            d1 = date.fromisoformat(trip["end_date"])
            days = max(1, (d1 - d0).days + 1)
        else:
            raise ValueError("no trip dates — pass ?days= to plan the daily limit")
        rate = float(trip["rate"]) if trip.get("rate") else None
        daily = round(trip["budget"] / days, 2)
        conn2 = conn
        tracking = conn2.execute(
            "SELECT * FROM fin_budgets WHERE user_id=? AND category='travel' AND month=?",
            (user["id"], (trip["start_date"] or date.today().isoformat())[:7])).fetchone()
        return ok({"trip": dict(trip), "days": days, "daily_limit": daily,
                   "daily_limit_bdt": round(daily * rate, 2) if rate else None,
                   "budget_bdt": round(trip["budget"] * rate, 2) if rate else None,
                   "rate": rate,
                   "tracking_started": bool(tracking),
                   "tracking_budget_id": tracking["id"] if tracking else None,
                   "note": "Daily limit = budget ÷ days. BDT figures use your own entered rate — an estimate, not a live rate."})
    finally:
        conn.close()


def trip_start_tracking(h, user, body, query, params):
    """Feature 88 (approval): start tracking a trip — creates the
    monthly 'travel' budget from the trip's budget (converted to BDT at
    the trip's own rate). Idempotent: a second call returns the same
    budget. Nothing is tracked before this approval."""
    conn = db.get_conn()
    try:
        trip = own_row(conn, "fin_trips", _row_id(params), user["id"])
        month = (trip["start_date"] or date.today().isoformat())[:7]
        limit = trip["budget"]
        if trip.get("rate"):
            limit = round(trip["budget"] * float(trip["rate"]), 2)
        conn.execute(
            "INSERT OR IGNORE INTO fin_budgets (user_id, category, month, limit_amount)"
            " VALUES (?, 'travel', ?, ?)", (user["id"], month, limit))
        conn.commit()
        row = conn.execute(
            "SELECT * FROM fin_budgets WHERE user_id=? AND category='travel' AND month=?",
            (user["id"], month)).fetchone()
        audit_action(conn, user["id"], "finance_trip_tracking", trip["name"])
        conn.commit()
        return ok({"trip": dict(trip), "budget": dict(row), "month": month,
                   "note_bn": "ট্র্যাকিং চালু হয়েছে — এই মাসের ভ্রমণ খরচ এখন বাজেটের সাথে মিলিয়ে দেখা হবে।",
                   "note_en": "Tracking started — this month's travel spending will now be counted against the budget."},
                  status=201)
    finally:
        conn.close()




ROUTES.extend([
    ("POST", "/api/v2/finance/loans/{id}/pay", "pay_loan"),
    ("POST", "/api/v2/finance/lend/{id}/settle", "settle_lend"),
    ("POST", "/api/v2/finance/lend/{id}/draft", "draft_lend_followup"),
    ("GET", "/api/v2/finance/alerts-scan", "alerts_scan"),
    ("GET", "/api/v2/finance/subscription-total", "subscription_total"),
    ("GET", "/api/v2/finance/orders-summary", "orders_summary"),
    ("GET", "/api/v2/finance/market-weekly", "market_weekly"),
    ("GET", "/api/v2/finance/family-budget-report", "family_budget_report"),
    ("GET", "/api/v2/finance/trips/{id}/report", "trip_report"),
    ("GET", "/api/v2/finance/events/{id}/report", "event_report"),
    ("POST", "/api/v2/finance/tax-estimate", "tax_estimate"),
    ("POST", "/api/v2/finance/emergency-plan-draft", "emergency_plan_draft"),
    ("POST", "/api/v2/finance/receipts-upload", "upload_receipt"),
    ("POST", "/api/v2/finance/schedule", "schedule_v3"),
    ("GET", "/api/v2/finance/scheduled", "list_scheduled_v3"),
    ("POST", "/api/v2/finance/sms/parse", "sms_parse"),
    ("POST", "/api/v2/finance/sms/apply", "sms_apply"),
    ("POST", "/api/v2/finance/cards/sms-parse", "card_sms_parse"),
    ("POST", "/api/v2/finance/cards/sms-apply", "card_sms_apply"),
    ("GET", "/api/v2/finance/currency/convert", "currency_convert"),
    ("GET", "/api/v2/finance/trips/{id}/plan", "trip_plan"),
    ("POST", "/api/v2/finance/trips/{id}/start-tracking", "trip_start_tracking"),
])

# ---------- v3 AI intents ----------
def ai_loan_status(conn, user_id, message, lang):
    rows = conn.execute(
        "SELECT * FROM fin_loans WHERE user_id=? AND status='active' ORDER BY next_due",
        (user_id,)).fetchall()
    if not rows:
        return {"intent": "finance_loan_status",
                "reply": _t("কোনো সক্রিয় ঋণ/কিস্তি লেখা নেই।",
                            "No active loan or EMI is recorded.", lang),
                "sources": [], "preview": None}
    lines = ["%s: বাকি ৳%.2f / remaining ৳%.2f, next due %s" % (
        r["title"], r["remaining_amount"], r["remaining_amount"],
        r["next_due"] or "—") for r in rows]
    return {"intent": "finance_loan_status",
            "reply": _t("সক্রিয় ঋণ:\n" + "\n".join(lines),
                        "Active loans:\n" + "\n".join(lines), lang),
            "sources": [], "preview": None}


def ai_subscription_total(conn, user_id, message, lang):
    rows = conn.execute("SELECT * FROM fin_subscriptions WHERE user_id=?", (user_id,)).fetchall()
    total = sum(r["cost"] if r["cycle"] == "monthly" else r["cost"] / 12.0 for r in rows)
    return {"intent": "finance_subscription_total",
            "reply": _t("সাবস্ক্রিপশনে মাসে মোট (আনুমানিক): ৳%.2f — %dটি সাবস্ক্রিপশন। বছরের হিসাব ১২ দিয়ে ভাগ করা।"
                        % (total, len(rows)),
                        "Subscriptions cost about ৳%.2f per month in total — %d subscriptions. Yearly ones are divided by 12."
                        % (total, len(rows)), lang),
            "sources": [], "preview": None}


def ai_lend_list(conn, user_id, message, lang):
    rows = conn.execute(
        "SELECT * FROM fin_lend WHERE user_id=? AND settled=0 ORDER BY due_date",
        (user_id,)).fetchall()
    if not rows:
        return {"intent": "finance_lend_list",
                "reply": _t("কোনো বাকি ধার-পাওনা নেই।", "No outstanding lend/borrow records.", lang),
                "sources": [], "preview": None}
    lines = ["%s %s ৳%.2f (%s)" % (
        r["person"], "ধার দিয়েছেন / lent" if r["direction"] == "lent" else "ধার নিয়েছেন / borrowed",
        r["outstanding"], r["due_date"] or "—") for r in rows]
    return {"intent": "finance_lend_list",
            "reply": _t("বাকি ধার-পাওনা:\n" + "\n".join(lines),
                        "Outstanding lend/borrow:\n" + "\n".join(lines), lang),
            "sources": [], "preview": None}


def ai_lend_add(conn, user_id, message, lang):
    m = re.search(r"(\d+(?:\.\d{1,2})?)", message.replace(",", ""))
    if not m:
        return None
    amount = float(m.group(1))
    if amount <= 0 or amount > 1e9:
        return None
    person = re.sub(r"(?i)\b(i|lent|borrowed|gave|to|ধার দিয়েছি|ধার নিয়েছি|টাকা|taka|tk)\b", "", message)
    person = re.sub(r"\d+(?:\.\d{1,2})?", " ", person)
    person = re.sub(r"\s+", " ", person).strip(" -:।,")
    if len(person) < 2:
        person = _t("একজন", "someone", lang)
    direction = "borrowed" if re.search(r"(borrow|ধার নিয়েছি|ধার নিয়েছি)", message, re.I) else "lent"
    return {"intent": "finance_lend_add",
            "reply": _t("এটা লিখে রাখব? %s — ৳%.2f (%s)। অনুমোদন দিলে সংরক্ষণ হবে।"
                        % (person, amount, "ধার দেওয়া" if direction == "lent" else "ধার নেওয়া"),
                        "Shall I record this? %s — ৳%.2f (%s). I'll save it once you approve."
                        % (person, amount, direction), lang),
            "sources": [],
            "preview": {"kind": "finance_lend_add",
                        "summary": "Lend/borrow: %s ৳%.2f (%s)" % (person, amount, direction),
                        "payload": {"person": person[:200], "direction": direction,
                                    "amount": amount, "due_date": None}}}


def execute_finance_lend_add(conn, user, payload):
    person = clean_str(payload.get("person"), 200, required=True, name="person")
    direction = clean_enum(payload.get("direction"), ["lent", "borrowed"], name="direction")
    amount = _money(payload.get("amount"))
    due = clean_date(payload.get("due_date"), name="due_date")
    cur = conn.execute(
        "INSERT INTO fin_lend (user_id, person, direction, amount, outstanding, due_date) "
        "VALUES (?, ?, ?, ?, ?, ?)", (user["id"], person, direction, amount, amount, due))
    return {"id": cur.lastrowid, "person": person}


AI_INTENTS.extend([
    {"name": "finance_loan_status", "bn": ["ঋণের অবস্থা", "কিস্তির অবস্থা", "আমার ঋণ"],
     "en": ["loan status", "emi status", "my loans"], "fn": "ai_loan_status"},
    {"name": "finance_subscription_total", "bn": ["সাবস্ক্রিপশনে কত", "সাবস্ক্রিপশন খরচ"],
     "en": ["subscription total", "subscription cost", "how much subscriptions"], "fn": "ai_subscription_total"},
    {"name": "finance_lend_list", "bn": ["ধার-পাওনা", "কে কত ধার"],
     "en": ["lend list", "who owes me", "borrow list"], "fn": "ai_lend_list"},
    {"name": "finance_lend_add", "bn": ["ধার দিয়েছি", "ধার নিয়েছি"],
     "en": ["i lent", "i borrowed"], "fn": "ai_lend_add"},
])
PREVIEW_EXECUTORS["finance_lend_add"] = execute_finance_lend_add

# Literal routes must win over /{id} routes at the same depth.
ROUTES.sort(key=lambda r: r[1].count("{"))
