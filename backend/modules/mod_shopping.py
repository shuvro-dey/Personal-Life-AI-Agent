"""Shopping & e-commerce. Category 8, features 176,177,179-181,186-189,192,197,199,200.

Wishlist + manual price tracking (with deal alert when the latest price
drops to/below the desired price), shopping lists, order records, price
comparison (user-entered prices, incl. EMI maths), coupons, shopping
budget alerts computed from the real v1 expenses table.
NEVER invents prices, shop data, sales or coupons.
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
    "slug": "shopping",
    "title_bn": "কেনাকাটা", "title_en": "Shopping",
    "group_bn": "কেনাকাটা", "group_en": "Shopping",
    "icon": "🛒",
    "features": [176, 177, 179, 180, 181, 186, 187, 188, 189, 192, 197, 199, 200],
}

TABLES = [
    """CREATE TABLE IF NOT EXISTS shop_wishlist (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        item TEXT NOT NULL, desired_price REAL, link TEXT NOT NULL DEFAULT '',
        priority TEXT NOT NULL DEFAULT 'medium', shop TEXT NOT NULL DEFAULT '',
        gift_for TEXT NOT NULL DEFAULT '', repair_cost REAL, replacement_cost REAL,
        note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS shop_prices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        wishlist_id INTEGER REFERENCES shop_wishlist(id) ON DELETE CASCADE,
        item TEXT NOT NULL, shop TEXT NOT NULL DEFAULT '',
        price REAL NOT NULL, recorded_on TEXT,
        note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS shop_lists (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS shop_list_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        list_id INTEGER NOT NULL REFERENCES shop_lists(id) ON DELETE CASCADE,
        item TEXT NOT NULL, quantity INTEGER NOT NULL DEFAULT 1,
        done INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS shop_orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        order_id TEXT NOT NULL, shop TEXT NOT NULL DEFAULT '',
        amount REAL NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'ordered', delivery_date TEXT,
        note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS shop_coupons (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        code TEXT NOT NULL, shop TEXT NOT NULL DEFAULT '',
        discount TEXT NOT NULL DEFAULT '', expiry_date TEXT, used INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS shop_compare (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        item TEXT NOT NULL, shop TEXT NOT NULL DEFAULT '',
        price REAL NOT NULL, months INTEGER,
        note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS shop_budgets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        category TEXT NOT NULL, limit_amount REAL NOT NULL,
        month TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]

ROUTES = [
    ("GET", "/api/v2/shopping/wishlist", "list_wishlist"),
    ("POST", "/api/v2/shopping/wishlist", "create_wishlist"),
    ("GET", "/api/v2/shopping/wishlist/{id}", "get_wishlist"),
    ("PUT", "/api/v2/shopping/wishlist/{id}", "update_wishlist"),
    ("DELETE", "/api/v2/shopping/wishlist/{id}", "delete_wishlist"),
    ("GET", "/api/v2/shopping/prices", "list_prices"),
    ("POST", "/api/v2/shopping/prices", "create_price"),
    ("DELETE", "/api/v2/shopping/prices/{id}", "delete_price"),
    ("GET", "/api/v2/shopping/lists", "list_lists"),
    ("POST", "/api/v2/shopping/lists", "create_list"),
    ("GET", "/api/v2/shopping/lists/{id}", "get_list"),
    ("DELETE", "/api/v2/shopping/lists/{id}", "delete_list"),
    ("POST", "/api/v2/shopping/lists/{id}/items", "add_list_item"),
    ("PUT", "/api/v2/shopping/list-items/{id}", "update_list_item"),
    ("DELETE", "/api/v2/shopping/list-items/{id}", "delete_list_item"),
    ("GET", "/api/v2/shopping/orders", "list_orders"),
    ("POST", "/api/v2/shopping/orders", "create_order"),
    ("GET", "/api/v2/shopping/orders/{id}", "get_order"),
    ("PUT", "/api/v2/shopping/orders/{id}", "update_order"),
    ("DELETE", "/api/v2/shopping/orders/{id}", "delete_order"),
    ("GET", "/api/v2/shopping/coupons", "list_coupons"),
    ("POST", "/api/v2/shopping/coupons", "create_coupon"),
    ("PUT", "/api/v2/shopping/coupons/{id}", "update_coupon"),
    ("DELETE", "/api/v2/shopping/coupons/{id}", "delete_coupon"),
    ("GET", "/api/v2/shopping/compare", "list_compare"),
    ("POST", "/api/v2/shopping/compare", "create_compare"),
    ("DELETE", "/api/v2/shopping/compare/{id}", "delete_compare"),
    ("GET", "/api/v2/shopping/budgets", "list_budgets"),
    ("POST", "/api/v2/shopping/budgets", "create_budget"),
    ("DELETE", "/api/v2/shopping/budgets/{id}", "delete_budget"),
    ("GET", "/api/v2/shopping/budget-alerts", "budget_alerts"),
]

PRIORITIES = ["low", "medium", "high"]
ORDER_STATUS = ["ordered", "shipped", "delivered", "cancelled", "returned", "refunded"]
MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def _latest_price(conn, user_id, wishlist_id, item):
    row = conn.execute(
        "SELECT * FROM shop_prices WHERE user_id=? AND (wishlist_id=? OR item=?) "
        "ORDER BY COALESCE(recorded_on, date(created_at)) DESC, id DESC LIMIT 1",
        (user_id, wishlist_id, item)).fetchone()
    return dict(row) if row else None


def _wishlist_view(conn, user_id, row):
    d = dict(row)
    latest = _latest_price(conn, user_id, d["id"], d["item"])
    d["latest_price"] = latest
    d["deal_alert"] = bool(
        latest and d.get("desired_price") is not None
        and latest["price"] <= d["desired_price"])
    if d.get("repair_cost") is not None and d.get("replacement_cost") is not None:
        d["repair_vs_replace"] = ("repair" if d["repair_cost"] < d["replacement_cost"]
                                  else "replace" if d["replacement_cost"] < d["repair_cost"]
                                  else "equal")
    else:
        d["repair_vs_replace"] = None
    return d


# ---------- wishlist ----------

def _wish_payload(body, partial=False):
    d = {}
    if not partial or body.get("item") is not None:
        d["item"] = clean_str(body.get("item"), 200, required=not partial, name="item")
    if body.get("desired_price") not in (None, ""):
        d["desired_price"] = clean_float(body.get("desired_price"), "desired_price", minimum=0, maximum=100000000)
    if body.get("link") is not None:
        link = clean_str(body.get("link"), 1000, name="link")
        if link and not (link.startswith("http://") or link.startswith("https://")):
            raise ValueError("link must start with http:// or https://")
        d["link"] = link
    if not partial or body.get("priority") is not None:
        d["priority"] = clean_enum(body.get("priority"), PRIORITIES, name="priority", default="medium")
    if body.get("shop") is not None:
        d["shop"] = clean_str(body.get("shop"), 200, name="shop")
    if body.get("gift_for") is not None:
        d["gift_for"] = clean_str(body.get("gift_for"), 200, name="gift_for")
    if body.get("repair_cost") not in (None, ""):
        d["repair_cost"] = clean_float(body.get("repair_cost"), "repair_cost", minimum=0, maximum=100000000)
    if body.get("replacement_cost") not in (None, ""):
        d["replacement_cost"] = clean_float(body.get("replacement_cost"), "replacement_cost", minimum=0, maximum=100000000)
    if body.get("note") is not None:
        d["note"] = clean_str(body.get("note"), 2000, name="note")
    return d


def list_wishlist(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM shop_wishlist WHERE user_id=? ORDER BY id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": [_wishlist_view(conn, user["id"], r) for r in rows],
                   "note_en": "Prices are only the ones you entered — no shop data is fetched or invented.",
                   "note_bn": "দাম শুধু আপনার দেওয়া — দোকানের তথ্য আনা বা বানানো হয় না।"})
    finally:
        conn.close()


def create_wishlist(h, user, body, query, params):
    d = _wish_payload(body)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO shop_wishlist (user_id, item, desired_price, link, priority, shop, gift_for, repair_cost, replacement_cost, note) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], d["item"], d.get("desired_price"), d.get("link", ""), d.get("priority", "medium"),
             d.get("shop", ""), d.get("gift_for", ""), d.get("repair_cost"), d.get("replacement_cost"),
             d.get("note", "")))
        conn.commit()
        row = conn.execute("SELECT * FROM shop_wishlist WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": _wishlist_view(conn, user["id"], row)}, status=201)
    finally:
        conn.close()


def get_wishlist(h, user, body, query, params):
    wid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        row = own_row(conn, "shop_wishlist", wid, user["id"])
        return ok({"item": _wishlist_view(conn, user["id"], row)})
    finally:
        conn.close()


def update_wishlist(h, user, body, query, params):
    wid = clean_int(params["id"], "id", minimum=1)
    d = _wish_payload(body, partial=True)
    if not d:
        raise ValueError("nothing to update")
    conn = db.get_conn()
    try:
        own_row(conn, "shop_wishlist", wid, user["id"])
        sets = ", ".join("%s=?" % k for k in d)
        conn.execute("UPDATE shop_wishlist SET %s WHERE id=? AND user_id=?" % sets,
                     tuple(d.values()) + (wid, user["id"]))
        conn.commit()
        row = conn.execute("SELECT * FROM shop_wishlist WHERE id=?", (wid,)).fetchone()
        return ok({"item": _wishlist_view(conn, user["id"], row)})
    finally:
        conn.close()


def delete_wishlist(h, user, body, query, params):
    wid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "shop_wishlist", wid, user["id"])
        conn.execute("DELETE FROM shop_prices WHERE wishlist_id=? AND user_id=?", (wid, user["id"]))
        conn.execute("DELETE FROM shop_wishlist WHERE id=? AND user_id=?", (wid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------- price tracker ----------

def list_prices(h, user, body, query, params):
    limit, offset = page_params(query)
    wid = (query.get("wishlist_id", [""])[0] or "").strip()
    item = (query.get("item", [""])[0] or "").strip()
    conn = db.get_conn()
    try:
        sql = "SELECT * FROM shop_prices WHERE user_id=? "
        args = [user["id"]]
        if wid:
            sql += "AND wishlist_id=? "
            args.append(clean_int(wid, "wishlist_id", minimum=1))
        if item:
            sql += "AND item=? "
            args.append(item)
        rows = conn.execute(sql + "ORDER BY COALESCE(recorded_on, date(created_at)) ASC, id ASC LIMIT ? OFFSET ?",
                            args + [limit, offset]).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_price(h, user, body, query, params):
    price = clean_float(body.get("price"), "price", minimum=0, maximum=100000000)
    item = clean_str(body.get("item"), 200, required=True, name="item")
    shop = clean_str(body.get("shop"), 200, name="shop")
    note = clean_str(body.get("note"), 1000, name="note")
    recorded = clean_date(body.get("recorded_on"), "recorded_on")
    wid = None
    if body.get("wishlist_id") not in (None, ""):
        wid = clean_int(body.get("wishlist_id"), "wishlist_id", minimum=1)
    conn = db.get_conn()
    try:
        if wid is not None:
            own_row(conn, "shop_wishlist", wid, user["id"])
        cur = conn.execute(
            "INSERT INTO shop_prices (user_id, wishlist_id, item, shop, price, recorded_on, note) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user["id"], wid, item, shop, price, recorded, note))
        conn.commit()
        row = conn.execute("SELECT * FROM shop_prices WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"price": dict(row)}, status=201)
    finally:
        conn.close()


def delete_price(h, user, body, query, params):
    pid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "shop_prices", pid, user["id"])
        conn.execute("DELETE FROM shop_prices WHERE id=? AND user_id=?", (pid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------- shopping lists ----------

def list_lists(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM shop_lists WHERE user_id=? ORDER BY id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["items"] = row_dicts(conn.execute(
                "SELECT * FROM shop_list_items WHERE user_id=? AND list_id=? ORDER BY id ASC",
                (user["id"], r["id"])).fetchall())
            d["done_count"] = sum(1 for i in d["items"] if i["done"])
            out.append(d)
        return ok({"items": out})
    finally:
        conn.close()


def create_list(h, user, body, query, params):
    name = clean_str(body.get("name"), 200, required=True, name="name")
    conn = db.get_conn()
    try:
        cur = conn.execute("INSERT INTO shop_lists (user_id, name) VALUES (?, ?)", (user["id"], name))
        conn.commit()
        row = conn.execute("SELECT * FROM shop_lists WHERE id=?", (cur.lastrowid,)).fetchone()
        d = dict(row); d["items"] = []; d["done_count"] = 0
        return ok({"list": d}, status=201)
    finally:
        conn.close()


def get_list(h, user, body, query, params):
    lid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        row = own_row(conn, "shop_lists", lid, user["id"])
        d = dict(row)
        d["items"] = row_dicts(conn.execute(
            "SELECT * FROM shop_list_items WHERE user_id=? AND list_id=? ORDER BY id ASC",
            (user["id"], lid)).fetchall())
        return ok({"list": d})
    finally:
        conn.close()


def delete_list(h, user, body, query, params):
    lid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "shop_lists", lid, user["id"])
        conn.execute("DELETE FROM shop_list_items WHERE list_id=? AND user_id=?", (lid, user["id"]))
        conn.execute("DELETE FROM shop_lists WHERE id=? AND user_id=?", (lid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def add_list_item(h, user, body, query, params):
    lid = clean_int(params["id"], "id", minimum=1)
    item = clean_str(body.get("item"), 200, required=True, name="item")
    # "" means "not given" for this optional field (same as the _v3
    # handlers: _v3_field maps "" to missing, so the default applies).
    # clean_int raises on "" directly, so normalise it to None first.
    raw_qty = body.get("quantity")
    qty = clean_int(None if raw_qty == "" else raw_qty, "quantity",
                    minimum=1, maximum=10000, default=1)
    conn = db.get_conn()
    try:
        own_row(conn, "shop_lists", lid, user["id"])
        cur = conn.execute("INSERT INTO shop_list_items (user_id, list_id, item, quantity) VALUES (?, ?, ?, ?)",
                           (user["id"], lid, item, qty))
        conn.commit()
        row = conn.execute("SELECT * FROM shop_list_items WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, status=201)
    finally:
        conn.close()


def update_list_item(h, user, body, query, params):
    iid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "shop_list_items", iid, user["id"])
        updates = {}
        if body.get("done") is not None:
            updates["done"] = 1 if body.get("done") in (1, True, "1", "true") else 0
        if body.get("item") is not None:
            updates["item"] = clean_str(body.get("item"), 200, required=True, name="item")
        if body.get("quantity") is not None:
            updates["quantity"] = clean_int(body.get("quantity"), "quantity", minimum=1, maximum=10000)
        if not updates:
            raise ValueError("nothing to update")
        sets = ", ".join("%s=?" % k for k in updates)
        conn.execute("UPDATE shop_list_items SET %s WHERE id=? AND user_id=?" % sets,
                     tuple(updates.values()) + (iid, user["id"]))
        conn.commit()
        row = conn.execute("SELECT * FROM shop_list_items WHERE id=?", (iid,)).fetchone()
        return ok({"item": dict(row)})
    finally:
        conn.close()


def delete_list_item(h, user, body, query, params):
    iid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "shop_list_items", iid, user["id"])
        conn.execute("DELETE FROM shop_list_items WHERE id=? AND user_id=?", (iid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------- orders ----------

def _order_payload(body, partial=False):
    d = {}
    if not partial or body.get("order_id") is not None:
        d["order_id"] = clean_str(body.get("order_id"), 200, required=not partial, name="order_id")
    if body.get("shop") is not None:
        d["shop"] = clean_str(body.get("shop"), 200, name="shop")
    if body.get("amount") not in (None, ""):
        d["amount"] = clean_float(body.get("amount"), "amount", minimum=0, maximum=100000000)
    if not partial or body.get("status") is not None:
        d["status"] = clean_enum(body.get("status"), ORDER_STATUS, name="status", default="ordered")
    if body.get("delivery_date") not in (None, ""):
        d["delivery_date"] = clean_date(body.get("delivery_date"), "delivery_date")
    if body.get("note") is not None:
        d["note"] = clean_str(body.get("note"), 2000, name="note")
    return d


def list_orders(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM shop_orders WHERE user_id=? ORDER BY id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows),
                   "track_official": [
                       {"name_en": "Daraz — track in your Daraz account / order page", "name_bn": "দারাজ — আপনার দারাজ অ্যাকাউন্ট / অর্ডার পেজে ট্র্যাক করুন",
                        "url": "https://www.daraz.com.bd/"},
                       {"name_en": "Other shops — track on the shop's own site/app or the courier's site with your tracking number", "name_bn": "অন্য দোকান — দোকানের নিজের সাইট/অ্যাপ বা কুরিয়ারের সাইটে ট্র্যাকিং নম্বর দিয়ে দেখুন",
                        "url": ""},
                   ],
                   "note_en": "Order IDs, shops and amounts are exactly what you entered — nothing is fetched from any shop. Live parcel location needs the shop's or courier's own tracking.",
                   "note_bn": "অর্ডার আইডি, দোকান ও টাকা হুবহু আপনার দেওয়া। লাইভ পার্সেলের অবস্থান দেখতে দোকান বা কুরিয়ারের নিজের ট্র্যাকিং ব্যবহার করুন।"})
    finally:
        conn.close()


def create_order(h, user, body, query, params):
    d = _order_payload(body)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO shop_orders (user_id, order_id, shop, amount, status, delivery_date, note) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user["id"], d["order_id"], d.get("shop", ""), d.get("amount", 0),
             d.get("status", "ordered"), d.get("delivery_date"), d.get("note", "")))
        conn.commit()
        row = conn.execute("SELECT * FROM shop_orders WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"order": dict(row)}, status=201)
    finally:
        conn.close()


def get_order(h, user, body, query, params):
    oid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        return ok({"order": own_row(conn, "shop_orders", oid, user["id"])})
    finally:
        conn.close()


def update_order(h, user, body, query, params):
    oid = clean_int(params["id"], "id", minimum=1)
    d = _order_payload(body, partial=True)
    if not d:
        raise ValueError("nothing to update")
    conn = db.get_conn()
    try:
        own_row(conn, "shop_orders", oid, user["id"])
        sets = ", ".join("%s=?" % k for k in d)
        conn.execute("UPDATE shop_orders SET %s WHERE id=? AND user_id=?" % sets,
                     tuple(d.values()) + (oid, user["id"]))
        conn.commit()
        row = conn.execute("SELECT * FROM shop_orders WHERE id=?", (oid,)).fetchone()
        return ok({"order": dict(row)})
    finally:
        conn.close()


def delete_order(h, user, body, query, params):
    oid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "shop_orders", oid, user["id"])
        conn.execute("DELETE FROM shop_orders WHERE id=? AND user_id=?", (oid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------- coupons ----------

def _coupon_payload(body, partial=False):
    d = {}
    if not partial or body.get("code") is not None:
        d["code"] = clean_str(body.get("code"), 200, required=not partial, name="code")
    if body.get("shop") is not None:
        d["shop"] = clean_str(body.get("shop"), 200, name="shop")
    if body.get("discount") is not None:
        d["discount"] = clean_str(body.get("discount"), 200, name="discount")
    if body.get("expiry_date") not in (None, ""):
        d["expiry_date"] = clean_date(body.get("expiry_date"), "expiry_date")
    if body.get("used") is not None:
        d["used"] = 1 if body.get("used") in (1, True, "1", "true") else 0
    return d


def list_coupons(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM shop_coupons WHERE user_id=? ORDER BY id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_coupon(h, user, body, query, params):
    d = _coupon_payload(body)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO shop_coupons (user_id, code, shop, discount, expiry_date, used) VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], d["code"], d.get("shop", ""), d.get("discount", ""), d.get("expiry_date"), d.get("used", 0)))
        conn.commit()
        row = conn.execute("SELECT * FROM shop_coupons WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"coupon": dict(row)}, status=201)
    finally:
        conn.close()


def update_coupon(h, user, body, query, params):
    cid = clean_int(params["id"], "id", minimum=1)
    d = _coupon_payload(body, partial=True)
    if not d:
        raise ValueError("nothing to update")
    conn = db.get_conn()
    try:
        own_row(conn, "shop_coupons", cid, user["id"])
        sets = ", ".join("%s=?" % k for k in d)
        conn.execute("UPDATE shop_coupons SET %s WHERE id=? AND user_id=?" % sets,
                     tuple(d.values()) + (cid, user["id"]))
        conn.commit()
        row = conn.execute("SELECT * FROM shop_coupons WHERE id=?", (cid,)).fetchone()
        return ok({"coupon": dict(row)})
    finally:
        conn.close()


def delete_coupon(h, user, body, query, params):
    cid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "shop_coupons", cid, user["id"])
        conn.execute("DELETE FROM shop_coupons WHERE id=? AND user_id=?", (cid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------- compare (incl. EMI maths from user-entered price/months) ----------

def _compare_view(row):
    d = dict(row)
    d["monthly"] = round(d["price"] / d["months"], 2) if d.get("months") else None
    return d


def list_compare(h, user, body, query, params):
    limit, offset = page_params(query)
    item = (query.get("item", [""])[0] or "").strip()
    conn = db.get_conn()
    try:
        sql = "SELECT * FROM shop_compare WHERE user_id=? "
        args = [user["id"]]
        if item:
            sql += "AND item=? "
            args.append(item)
        rows = conn.execute(sql + "ORDER BY item ASC, price ASC LIMIT ? OFFSET ?",
                            args + [limit, offset]).fetchall()
        items = [_compare_view(r) for r in rows]
        best = {}
        for it in items:
            if it["item"] not in best:
                best[it["item"]] = it["shop"]
        return ok({"items": items, "cheapest_by_item": best,
                   "note_en": "All prices were entered by you. Monthly EMI is price ÷ months — no interest or bank charge is added.",
                   "note_bn": "সব দাম আপনার দেওয়া। মাসিক কিস্তি = দাম ÷ মাস — সুদ যোগ করা হয় না।"})
    finally:
        conn.close()


def create_compare(h, user, body, query, params):
    item = clean_str(body.get("item"), 200, required=True, name="item")
    shop = clean_str(body.get("shop"), 200, name="shop")
    price = clean_float(body.get("price"), "price", minimum=0, maximum=100000000)
    months = None
    if body.get("months") not in (None, ""):
        months = clean_int(body.get("months"), "months", minimum=1, maximum=120)
    note = clean_str(body.get("note"), 1000, name="note")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO shop_compare (user_id, item, shop, price, months, note) VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], item, shop, price, months, note))
        conn.commit()
        row = conn.execute("SELECT * FROM shop_compare WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"entry": _compare_view(row)}, status=201)
    finally:
        conn.close()


def delete_compare(h, user, body, query, params):
    cid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "shop_compare", cid, user["id"])
        conn.execute("DELETE FROM shop_compare WHERE id=? AND user_id=?", (cid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------- budgets & alerts (real expenses table) ----------

def list_budgets(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM shop_budgets WHERE user_id=? ORDER BY month DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_budget(h, user, body, query, params):
    category = clean_str(body.get("category"), 100, required=True, name="category")
    limit_amount = clean_float(body.get("limit_amount"), "limit_amount", minimum=0, maximum=100000000)
    month = clean_str(body.get("month"), 7, required=True, name="month")
    if not MONTH_RE.match(month):
        raise ValueError("month must be YYYY-MM")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO shop_budgets (user_id, category, limit_amount, month) VALUES (?, ?, ?, ?)",
            (user["id"], category, limit_amount, month))
        conn.commit()
        row = conn.execute("SELECT * FROM shop_budgets WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"budget": dict(row)}, status=201)
    finally:
        conn.close()


def delete_budget(h, user, body, query, params):
    bid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "shop_budgets", bid, user["id"])
        conn.execute("DELETE FROM shop_budgets WHERE id=? AND user_id=?", (bid, user["id"]))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def budget_alerts(h, user, body, query, params):
    month = (query.get("month", [""])[0] or "").strip() or date.today().strftime("%Y-%m")
    if not MONTH_RE.match(month):
        raise ValueError("month must be YYYY-MM")
    conn = db.get_conn()
    try:
        budgets = conn.execute(
            "SELECT * FROM shop_budgets WHERE user_id=? AND month=? ORDER BY category",
            (user["id"], month)).fetchall()
        out = []
        for b in budgets:
            spent = conn.execute(
                "SELECT COALESCE(SUM(amount),0) FROM expenses WHERE user_id=? AND category=? "
                "AND strftime('%Y-%m', created_at)=?",
                (user["id"], b["category"], month)).fetchone()[0]
            d = dict(b)
            d["spent"] = spent
            d["remaining"] = round(b["limit_amount"] - spent, 2)
            d["over"] = spent > b["limit_amount"]
            d["percent"] = round(100 * spent / b["limit_amount"], 1) if b["limit_amount"] else 0
            out.append(d)
        return ok({"month": month, "alerts": out,
                   "note_en": "Spent is summed from your real expense entries in that category and month.",
                   "note_bn": "খরচ আপনার আসল খরচের এন্ট্রি থেকে যোগ করা হয়েছে।"})
    finally:
        conn.close()


# ---------- AI intents ----------

AI_INTENTS = [
    {"name": "shop_wishlist_add", "bn": ["উইশলিস্টে যোগ", "উইশলিস্ট"],
     "en": ["add to wishlist", "add to my wishlist", "wishlist"], "fn": "ai_wishlist_add"},
    {"name": "shop_list_create", "bn": ["কেনার তালিকা", "বাজারের তালিকা", "শপিং লিস্ট"],
     "en": ["shopping list", "make a shopping list", "buying list"], "fn": "ai_list_create"},
]


def ai_wishlist_add(conn, user_id, message, lang):
    low = message.lower()
    if "wishlist" not in low and "উইশলিস্ট" not in message:
        return None
    price = None
    pm = re.search(r"(\d+(?:\.\d+)?)\s*(?:৳|taka|tk|টাকা)", message, re.IGNORECASE)
    if pm:
        price = float(pm.group(1))
    item = None
    m = re.search(r"add\s+(.+?)\s+to\s+(?:my\s+)?wishlist", message, re.IGNORECASE)
    if m:
        item = m.group(1).strip()
    if not item:
        m = re.search(r"(?:wishlist|উইশলিস্টে|উইশলিস্ট)\s*[:\-]?\s*(.+)", message, re.IGNORECASE)
        if m:
            item = m.group(1).strip()
    if item:
        item = re.sub(r"\s*(for|জন্য)\s+.*$", "", item).strip()
        item = re.sub(r"\s*\d+(?:\.\d+)?\s*(?:৳|taka|tk|টাকা)\s*$", "", item).strip()
        item = re.sub(r"(যোগ করো|যোগ করুন|add|please|দয়া করে)\s*$", "", item).strip()
        item = item.strip("ে: -")
    if not item:
        return None
    bn = lang == "bn"
    summary = ("Add '%s' to your wishlist%s? Approve to save it."
               % (item, (" (desired price ৳%s)" % price) if price else "") if not bn else
               "'%s' উইশলিস্টে যোগ করবো%s? অনুমোদন করলে সংরক্ষণ হবে।"
               % (item, (" (পছন্দের দাম ৳%s)" % price) if price else ""))
    return {"intent": "shop_wishlist_add", "reply": summary, "sources": [],
            "preview": {"kind": "shop_wishlist_add", "summary": summary,
                        "payload": {"item": item, "desired_price": price}}}


def ai_list_create(conn, user_id, message, lang):
    low = message.lower()
    if "shopping list" not in low and "কেনার তালিকা" not in message and "বাজারের তালিকা" not in message and "শপিং লিস্ট" not in message:
        return None
    m = re.search(r"(?:shopping list|কেনার তালিকা|বাজারের তালিকা|শপিং লিস্ট)\s*[:\-]?\s*(.+)", message, re.IGNORECASE)
    name = m.group(1).strip() if m else ""
    name = name or ("Weekly bazaar" if lang != "bn" else "সাপ্তাহিক বাজার")
    bn = lang == "bn"
    summary = ("Create shopping list '%s'? Approve to save it."
               % name if not bn else
               "'%s' কেনার তালিকা বানাবো? অনুমোদন করলে সংরক্ষণ হবে।" % name)
    return {"intent": "shop_list_create", "reply": summary, "sources": [],
            "preview": {"kind": "shop_list_create", "summary": summary,
                        "payload": {"name": name}}}


def execute_wishlist_add(conn, user, payload):
    item = clean_str(payload.get("item"), 200, required=True, name="item")
    price = payload.get("desired_price")
    if price not in (None, ""):
        price = clean_float(price, "desired_price", minimum=0, maximum=100000000)
    cur = conn.execute("INSERT INTO shop_wishlist (user_id, item, desired_price) VALUES (?, ?, ?)",
                       (user["id"], item, price))
    row = conn.execute("SELECT * FROM shop_wishlist WHERE id=?", (cur.lastrowid,)).fetchone()
    return {"item": dict(row)}


def execute_list_create(conn, user, payload):
    name = clean_str(payload.get("name"), 200, required=True, name="name")
    cur = conn.execute("INSERT INTO shop_lists (user_id, name) VALUES (?, ?)", (user["id"], name))
    row = conn.execute("SELECT * FROM shop_lists WHERE id=?", (cur.lastrowid,)).fetchone()
    return {"list": dict(row)}


PREVIEW_EXECUTORS = {
    "shop_wishlist_add": execute_wishlist_add,
    "shop_list_create": execute_list_create,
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
    if base == "float":
        return clean_float(raw, name, minimum=-100000000, maximum=100000000), True
    if base == "posfloat":
        return clean_float(raw, name, minimum=0, maximum=100000000), True
    if base == "rating5":
        return clean_int(raw, name, minimum=0, maximum=5), True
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
    """CREATE TABLE IF NOT EXISTS shop_size_profiles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        person TEXT,
        height_cm REAL,
        weight_kg REAL,
        fit TEXT,
        chest_cm REAL,
        waist_cm REAL,
        hip_cm REAL,
        foot_cm REAL,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS shop_size_charts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        brand TEXT,
        item_type TEXT,
        size_label TEXT,
        measurement_cm REAL,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS shop_baby_profiles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        child_name TEXT,
        age_months INTEGER,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS shop_baby_subs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        baby_id INTEGER,
        product TEXT,
        usage_per_day REAL,
        stock_qty REAL,
        price REAL,
        delivery_interval_days INTEGER,
        last_delivery TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS shop_medicine_orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        items TEXT NOT NULL,
        pharmacy TEXT NOT NULL DEFAULT '',
        total REAL,
        status TEXT NOT NULL DEFAULT 'draft',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS shop_medicines (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT,
        dose TEXT,
        qty INTEGER,
        pharmacy TEXT,
        price REAL,
        expiry_date TEXT,
        refill_date TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS shop_beauty_profiles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        skin_type TEXT,
        concerns TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS shop_beauty_products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        profile_id INTEGER,
        product TEXT,
        ingredients TEXT,
        routine TEXT,
        outcome TEXT,
        rating INTEGER,
        price REAL,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS shop_furniture (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        room TEXT,
        item TEXT,
        length_cm REAL,
        width_cm REAL,
        height_cm REAL,
        room_length_cm REAL,
        room_width_cm REAL,
        material TEXT,
        price REAL,
        delivery_cost REAL,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS shop_review_checks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        product TEXT,
        shop TEXT,
        claimed_rating REAL,
        total_reviews INTEGER,
        five_star_count INTEGER,
        reviews_text TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS shop_outfits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        occasion TEXT,
        season TEXT,
        total_budget REAL,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS shop_outfit_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        outfit_id INTEGER,
        item TEXT,
        price REAL,
        shop TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS shop_sales (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT,
        sale_date TEXT,
        shop TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS shop_sale_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        sale_id INTEGER,
        wishlist_id INTEGER,
        item TEXT,
        expected_price REAL,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS shop_auth_checks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        product TEXT,
        brand TEXT,
        seller TEXT,
        price REAL,
        official_price REAL,
        serial TEXT,
        packaging_note TEXT,
        verdict_note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS shop_custom_orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        order_type TEXT,
        custom_text TEXT,
        details TEXT,
        due_date TEXT,
        price REAL,
        status TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS shop_sub_boxes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        box_type TEXT,
        provider TEXT,
        price_per_box REAL,
        next_delivery TEXT,
        status TEXT,
        contents TEXT,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS shop_intl_orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        item TEXT,
        shop TEXT,
        country TEXT,
        price_usd REAL,
        fx_rate REAL,
        shipping_bdt REAL,
        duty_percent REAL,
        delivery_days INTEGER,
        restricted INTEGER,
        note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]


# ---------- v3 computed views ----------
def _baby_sub_view(conn, uid, d):
    d = dict(d)
    d["days_left"] = None; d["next_order_date"] = None
    if d.get("usage_per_day") and d.get("stock_qty") is not None:
        d["days_left"] = int(d["stock_qty"] // d["usage_per_day"]) if d["usage_per_day"] else None
        if d["days_left"] is not None:
            d["next_order_date"] = (_date2.today() + _td2(days=max(0, d["days_left"] - 3))).isoformat()
    d["running_low"] = d["days_left"] is not None and d["days_left"] <= 3
    return d


def _medicine_view(conn, uid, d):
    d = dict(d)
    d["days_to_expiry"] = _v3_days_left(d.get("expiry_date"))
    d["days_to_refill"] = _v3_days_left(d.get("refill_date"))
    d["refill_soon"] = d["days_to_refill"] is not None and d["days_to_refill"] <= 3
    conflict = False
    if d.get("name") and d.get("dose"):
        rows = conn.execute("SELECT dose FROM shop_medicines WHERE user_id=? AND name=? AND id!=?",
                            (uid, d["name"], d["id"])).fetchall()
        conflict = any(r["dose"] and r["dose"] != d["dose"] for r in rows)
    d["dose_conflict"] = conflict
    if conflict:
        d["dose_warning"] = "Different dose saved before for this medicine — ask your doctor before changing a dose. / এই ওষুধের ভিন্ন ডোজ আগে সংরক্ষিত আছে — ডোজ বদলানোর আগে ডাক্তারকে জিজ্ঞেস করুন।"
    return d


def _furniture_view(conn, uid, d):
    d = dict(d)
    d["fits"] = None
    if d.get("length_cm") and d.get("room_length_cm") and d.get("width_cm") and d.get("room_width_cm"):
        d["fits"] = d["length_cm"] <= d["room_length_cm"] and d["width_cm"] <= d["room_width_cm"]
    d["total_cost"] = round((d.get("price") or 0) + (d.get("delivery_cost") or 0), 2)
    return d


def _review_view(conn, uid, d):
    d = dict(d)
    text = d.get("reviews_text") or ""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    d["review_count_pasted"] = len(lines)
    dup = 0
    if lines:
        from collections import Counter as _C
        counts = _C(lines)
        dup = sum(c - 1 for c in counts.values() if c > 1)
        d["duplicate_lines"] = dup
        d["duplicate_pct"] = round(100 * dup / len(lines), 1)
        d["avg_length_chars"] = round(sum(len(x) for x in lines) / len(lines), 1)
    else:
        d["duplicate_lines"] = 0; d["duplicate_pct"] = 0; d["avg_length_chars"] = 0
    five_pct = round(100 * (d.get("five_star_count") or 0) / d["total_reviews"], 1) if d.get("total_reviews") else None
    d["five_star_pct"] = five_pct
    score = 0; reasons = []
    if d["duplicate_pct"] and d["duplicate_pct"] >= 20:
        score += 40; reasons.append("Many pasted reviews repeat the same wording / অনেক রিভিউ একই ভাষায় লেখা।")
    if five_pct is not None and five_pct >= 90 and (d.get("total_reviews") or 0) >= 10:
        score += 30; reasons.append("Over 90% are 5-star — unusually one-sided / ৯০%+ রিভিউ ৫-তারকা — অস্বাভাবিক।")
    if d["avg_length_chars"] and d["avg_length_chars"] < 20 and len(lines) >= 5:
        score += 15; reasons.append("Reviews are very short on average / রিভিউগুলো গড়ে খুব ছোট।")
    d["suspicion_score"] = min(100, score)
    d["verdict"] = "high suspicion — check real buyers before ordering" if score >= 50 else ("some suspicion — read photo reviews first" if score >= 25 else "no clear red flags in the pasted reviews")
    d["suspicion_reasons"] = reasons
    d["note_en"] = "Heuristic only, from reviews YOU pasted. No shop data is fetched."
    d["note_bn"] = "শুধু আপনার দেওয়া রিভিউ থেকে অনুমান — দোকানের তথ্য আনা হয় না।"
    return d


def _outfit_view(conn, uid, d):
    d = dict(d)
    total = conn.execute("SELECT COALESCE(SUM(price),0) FROM shop_outfit_items WHERE user_id=? AND outfit_id=?",
                         (uid, d["id"])).fetchone()[0]
    d["items_total"] = round(total, 2)
    d["within_budget"] = d["total_budget"] is None or total <= d["total_budget"]
    return d


def _auth_view(conn, uid, d):
    d = dict(d)
    score = 0; reasons = []
    if d.get("price") is not None and d.get("official_price"):
        ratio = d["price"] / d["official_price"]
        d["price_vs_official_pct"] = round(100 * ratio, 1)
        if ratio < 0.5:
            score += 50; reasons.append("Price is under half the official price you entered — a common fake signal / দাম অফিসিয়াল দামের অর্ধেকের কম।")
        elif ratio < 0.7:
            score += 20; reasons.append("Price is well below the official price you entered / দাম অফিসিয়াল দামের চেয়ে অনেক কম।")
    if not d.get("serial"):
        score += 10; reasons.append("No serial/batch number recorded / সিরিয়াল বা ব্যাচ নম্বর দেওয়া হয়নি।")
    d["risk_score"] = min(100, score)
    d["risk"] = "high" if score >= 50 else ("medium" if score >= 20 else "low")
    d["risk_reasons"] = reasons
    d["note_en"] = "Risk is computed only from the price, seller and packaging notes YOU entered — not a verification."
    d["note_bn"] = "ঝুঁকি শুধু আপনার দেওয়া তথ্য থেকে হিসাব করা — এটি যাচাই নয়।"
    return d


def _intl_view(conn, uid, d):
    d = dict(d)
    if d.get("price_usd") is not None and d.get("fx_rate") is not None:
        base = d["price_usd"] * d["fx_rate"]
        duty = round(base * (d.get("duty_percent") or 0) / 100, 2)
        d["product_bdt"] = round(base, 2)
        d["duty_bdt"] = duty
        d["total_bdt_estimate"] = round(base + duty + (d.get("shipping_bdt") or 0), 2)
    else:
        d["product_bdt"] = None; d["duty_bdt"] = None; d["total_bdt_estimate"] = None
    d["note_en"] = "Duty % and FX rate are entered by you — official customs duty is NOT looked up. Estimate only."
    d["note_bn"] = "শুল্কের হার ও ডলারের রেট আপনার দেওয়া — অফিসিয়াল শুল্ক দেখা হয় না। শুধু অনুমান।"
    return d


# ---------- size recommendation (from YOUR chart entries) ----------
def size_recommend(h, user, body, query, params):
    brand = clean_str(query.get("brand", [""])[0] if query.get("brand") else "", 200, required=True, name="brand")
    item_type = clean_enum(query.get("item_type", ["shirt"])[0] if query.get("item_type") else "shirt",
                           ["shirt", "panjabi", "shari", "shoe", "other"], name="item_type", default="shirt")
    meas = clean_float(query.get("measurement_cm", [""])[0] if query.get("measurement_cm") else "", "measurement_cm", minimum=0)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM shop_size_charts WHERE user_id=? AND brand=? AND item_type=? ORDER BY measurement_cm ASC",
            (user["id"], brand, item_type)).fetchall()
        if not rows:
            return err("No size chart saved for %s / %s yet — add the shop's chart yourself first. "
                       "Sizes are never guessed. / এই ব্র্যান্ডের সাইজ চার্ট এখনো সংরক্ষিত নেই।" % (brand, item_type), 404)
        # Floor semantics (matrix spec): the largest chart size whose
        # measurement is <= the foot — never a size smaller than the foot
        # is recommended by nearest-match. Below the smallest chart entry,
        # the smallest size is the only honest answer.
        best_idx = 0
        for i, r in enumerate(rows):
            if r["measurement_cm"] <= meas:
                best_idx = i
            else:
                break
        best = dict(rows[best_idx])
        best["your_measurement_cm"] = meas
        best["difference_cm"] = round(abs(best["measurement_cm"] - meas), 2)
        alts = []
        if best_idx + 1 < len(rows):
            alts.append(dict(rows[best_idx + 1]))
        if best_idx - 1 >= 0:
            alts.append(dict(rows[best_idx - 1]))
        return ok({"recommendation": best, "alternatives": alts,
                   "note_en": "Matched against the chart YOU entered for this brand.",
                   "note_bn": "আপনার দেওয়া চার্টের সঙ্গে মিলিয়ে সুপারিশ।"})
    finally:
        conn.close()


# ---------- scheduler ----------
def baby_schedule_refill(h, user, body, query, params):
    sid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        sub = own_row(conn, "shop_baby_subs", sid, user["id"])
    finally:
        conn.close()
    payload = {"sub_id": sid, "title": "Baby product refill check: %s" % sub["product"]}
    return _v3_schedule_for(h, user, body, "shop_baby_refill_reminder", payload)


def sale_schedule(h, user, body, query, params):
    sid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        sale = own_row(conn, "shop_sales", sid, user["id"])
    finally:
        conn.close()
    payload = {"sale_id": sid, "title": "Sale coming up: %s (%s)" % (sale["name"], sale.get("sale_date") or "")}
    return _v3_schedule_for(h, user, body, "shop_sale_reminder", payload)


list_scheduled_jobs = _v3_list_jobs("shop_")


def _exec_baby(conn, user, payload):
    sub = conn.execute("SELECT * FROM shop_baby_subs WHERE id=? AND user_id=?",
                       (payload.get("sub_id"), user["id"] if isinstance(user, dict) else user)).fetchone()
    title = payload.get("title") or "Baby product refill check"
    if sub:
        d = dict(sub)
        if d.get("usage_per_day") and d.get("stock_qty") is not None:
            days = int(d["stock_qty"] // d["usage_per_day"])
            title = "%s — about %d day(s) of stock left (from your entries)" % (title, days)
    return _v3_reminder(conn, user, payload, title)


def _exec_sale(conn, user, payload):
    return _v3_reminder(conn, user, payload, payload.get("title") or "Sale reminder")


def _exec_price_check(conn, user, payload):
    return _v3_reminder(conn, user, payload, payload.get("title") or "Price-check reminder (enter the new price yourself)")


SCHEDULED_ACTIONS = {
    "shop_baby_refill_reminder": _exec_baby,
    "shop_sale_reminder": _exec_sale,
    "shop_price_check_reminder": _exec_price_check,
}

# ---------- v3 AI intents + previews ----------
AI_INTENTS += [
    {"name": "shop_medicine_order", "bn": ["ফার্মেসি থেকে অর্ডার", "ফার্মেসিতে অর্ডার"],
     "en": ["order from pharmacy", "pharmacy order", "buy from pharmacy"], "fn": "ai_medicine_order"},
    {"name": "shop_custom_order", "bn": ["কাস্টম অর্ডার", "কাস্টম কেক", "নাম লেখা উপহার"],
     "en": ["custom order", "personalised order", "custom cake"], "fn": "ai_custom_order"},
    {"name": "shop_baby_sub", "bn": ["শিশুর পণ্যের সাবস্ক্রিপশন", "ডায়াপার শেষ"],
     "en": ["baby subscription", "diaper subscription"], "fn": "ai_baby_sub"},
]


def ai_medicine_order(conn, user_id, message, lang):
    # NOTE: the health module owns the bare word "medicine" (its trigger
    # matches first), so this intent uses the distinct "pharmacy order"
    # phrasing instead — see report.
    low = message.lower()
    if "pharmacy order" not in low and "order from pharmacy" not in low and "ফার্মেসি থেকে অর্ডার" not in message:
        return None
    m = _re2.search(r"(?:pharmacy order|order from pharmacy|ফার্মেসি থেকে অর্ডার)\s*[:\-]?\s*(.+)", message, _re2.IGNORECASE)
    name = m.group(1).strip() if m else ""
    if not name:
        return None
    bn = lang == "bn"
    summary = ("Medicine order draft for '%s' — no order is placed. Approve to save the draft; check the dose with your doctor."
               % name if not bn else
               "'%s' ওষুধের অর্ডারের খসড়া — অর্ডার দেওয়া হয় না। অনুমোদন করলে খসড়া সংরক্ষণ হবে; ডোজ ডাক্তারের সঙ্গে যাচাই করুন।" % name)
    return {"intent": "shop_medicine_order", "reply": summary, "sources": [],
            "preview": {"kind": "shop_medicine_order_create", "summary": summary,
                        "payload": {"name": name}}}


def ai_custom_order(conn, user_id, message, lang):
    low = message.lower()
    if "custom order" not in low and "কাস্টম অর্ডার" not in message and "custom cake" not in low:
        return None
    bn = lang == "bn"
    summary = ("Custom-order draft — nothing is sent to any shop. Approve to save it; add the design details on the Shopping page."
               if not bn else
               "কাস্টম অর্ডারের খসড়া — কোনো দোকানে পাঠানো হয় না। অনুমোদন করলে সংরক্ষণ হবে।")
    return {"intent": "shop_custom_order", "reply": summary, "sources": [],
            "preview": {"kind": "shop_custom_order_create", "summary": summary,
                        "payload": {"order_type": "gift", "custom_text": ""}}}


def ai_baby_sub(conn, user_id, message, lang):
    low = message.lower()
    if "baby subscription" not in low and "ডায়াপার শেষ" not in message:
        return None
    bn = lang == "bn"
    summary = ("Baby-product subscription draft — no order is placed. Approve to save it; set the product and daily use on the Shopping page."
               if not bn else
               "শিশুর পণ্যের সাবস্ক্রিপশনের খসড়া — অর্ডার দেওয়া হয় না। অনুমোদন করলে সংরক্ষণ হবে।")
    return {"intent": "shop_baby_sub", "reply": summary, "sources": [],
            "preview": {"kind": "shop_baby_subscription_create", "summary": summary,
                        "payload": {"product": "Diapers", "usage_per_day": 4, "stock_qty": 20}}}


def _exec_medicine(conn, user, payload):
    name = clean_str(payload.get("name"), 200, required=True, name="name")
    cur = conn.execute("INSERT INTO shop_medicines (user_id, name, dose) VALUES (?, ?, ?)",
                       (user["id"], name, clean_str(payload.get("dose"), 100, name="dose")))
    row = conn.execute("SELECT * FROM shop_medicines WHERE id=?", (cur.lastrowid,)).fetchone()
    return {"medicine": dict(row)}


def _exec_custom(conn, user, payload):
    otype = clean_enum(payload.get("order_type"), ["gift", "mug", "panjabi", "cake", "other"], name="order_type", default="gift")
    cur = conn.execute("INSERT INTO shop_custom_orders (user_id, order_type, custom_text, status) VALUES (?, ?, ?, 'draft')",
                       (user["id"], otype, clean_str(payload.get("custom_text"), 500, name="custom_text")))
    row = conn.execute("SELECT * FROM shop_custom_orders WHERE id=?", (cur.lastrowid,)).fetchone()
    return {"custom_order": dict(row)}


def _exec_baby_sub(conn, user, payload):
    product = clean_str(payload.get("product"), 200, required=True, name="product")
    usage = clean_float(payload.get("usage_per_day"), "usage_per_day", minimum=0, maximum=100000)
    stock = clean_float(payload.get("stock_qty"), "stock_qty", minimum=0, maximum=100000000)
    baby_id = payload.get("baby_id")
    if baby_id not in (None, ""):
        baby_id = clean_int(baby_id, "baby_id", minimum=1)
    cur = conn.execute("INSERT INTO shop_baby_subs (user_id, baby_id, product, usage_per_day, stock_qty) VALUES (?, ?, ?, ?, ?)",
                       (user["id"], baby_id, product, usage, stock))
    row = conn.execute("SELECT * FROM shop_baby_subs WHERE id=?", (cur.lastrowid,)).fetchone()
    return {"baby_sub": dict(row)}


PREVIEW_EXECUTORS.update({
    "shop_medicine_order_create": _exec_medicine,
    "shop_custom_order_create": _exec_custom,
    "shop_baby_subscription_create": _exec_baby_sub,
})

list_size_profile = _v3_list("shop_size_profiles", view=None)
create_size_profile = _v3_create("shop_size_profiles", {'person': 'str*', 'height_cm': 'posfloat', 'weight_kg': 'posfloat', 'fit': 'enum:slim|regular|loose', 'chest_cm': 'posfloat', 'waist_cm': 'posfloat', 'hip_cm': 'posfloat', 'foot_cm': 'posfloat', 'note': 'text'}, "size_profile", view=None)
get_size_profile = _v3_get("shop_size_profiles", "size_profile", view=None)
update_size_profile = _v3_update("shop_size_profiles", {'person': 'str*', 'height_cm': 'posfloat', 'weight_kg': 'posfloat', 'fit': 'enum:slim|regular|loose', 'chest_cm': 'posfloat', 'waist_cm': 'posfloat', 'hip_cm': 'posfloat', 'foot_cm': 'posfloat', 'note': 'text'}, "size_profile", view=None)
delete_size_profile = _v3_delete("shop_size_profiles")

list_size_chart = _v3_list("shop_size_charts", view=None)
create_size_chart = _v3_create("shop_size_charts", {'brand': 'str*', 'item_type': 'enum:shirt|panjabi|shari|shoe|other', 'size_label': 'str*', 'measurement_cm': 'posfloat*', 'note': 'text'}, "size_chart", view=None)
get_size_chart = _v3_get("shop_size_charts", "size_chart", view=None)
update_size_chart = _v3_update("shop_size_charts", {'brand': 'str*', 'item_type': 'enum:shirt|panjabi|shari|shoe|other', 'size_label': 'str*', 'measurement_cm': 'posfloat*', 'note': 'text'}, "size_chart", view=None)
delete_size_chart = _v3_delete("shop_size_charts")

list_baby_profile = _v3_list("shop_baby_profiles", view=None)
create_baby_profile = _v3_create("shop_baby_profiles", {'child_name': 'str*', 'age_months': 'posint', 'note': 'text'}, "baby_profile", view=None)
get_baby_profile = _v3_get("shop_baby_profiles", "baby_profile", view=None)
update_baby_profile = _v3_update("shop_baby_profiles", {'child_name': 'str*', 'age_months': 'posint', 'note': 'text'}, "baby_profile", view=None)
delete_baby_profile = _v3_delete("shop_baby_profiles")

list_baby_sub = _v3_list("shop_baby_subs", view=_baby_sub_view, parent=('shop_baby_profiles', 'baby_id'))
create_baby_sub = _v3_create("shop_baby_subs", {'product': 'str*', 'usage_per_day': 'posfloat*', 'stock_qty': 'posfloat*', 'price': 'posfloat', 'delivery_interval_days': 'posint', 'last_delivery': 'date', 'note': 'text'}, "baby_sub", parent=('shop_baby_profiles', 'baby_id'), view=_baby_sub_view)
get_baby_sub = _v3_get("shop_baby_subs", "baby_sub", view=_baby_sub_view)
update_baby_sub = _v3_update("shop_baby_subs", {'product': 'str*', 'usage_per_day': 'posfloat*', 'stock_qty': 'posfloat*', 'price': 'posfloat', 'delivery_interval_days': 'posint', 'last_delivery': 'date', 'note': 'text'}, "baby_sub", view=_baby_sub_view)
delete_baby_sub = _v3_delete("shop_baby_subs")

list_medicine = _v3_list("shop_medicines", view=_medicine_view)
create_medicine = _v3_create("shop_medicines", {'name': 'str*', 'dose': 'str', 'qty': 'posint', 'pharmacy': 'str', 'price': 'posfloat', 'expiry_date': 'date', 'refill_date': 'date', 'note': 'text'}, "medicine", view=_medicine_view)
get_medicine = _v3_get("shop_medicines", "medicine", view=_medicine_view)
update_medicine = _v3_update("shop_medicines", {'name': 'str*', 'dose': 'str', 'qty': 'posint', 'pharmacy': 'str', 'price': 'posfloat', 'expiry_date': 'date', 'refill_date': 'date', 'note': 'text'}, "medicine", view=_medicine_view)
delete_medicine = _v3_delete("shop_medicines")

list_beauty_profile = _v3_list("shop_beauty_profiles", view=None)
create_beauty_profile = _v3_create("shop_beauty_profiles", {'skin_type': 'enum:oily|dry|sensitive|combination|normal', 'concerns': 'text', 'note': 'text'}, "beauty_profile", view=None)
get_beauty_profile = _v3_get("shop_beauty_profiles", "beauty_profile", view=None)
update_beauty_profile = _v3_update("shop_beauty_profiles", {'skin_type': 'enum:oily|dry|sensitive|combination|normal', 'concerns': 'text', 'note': 'text'}, "beauty_profile", view=None)
delete_beauty_profile = _v3_delete("shop_beauty_profiles")

list_beauty_product = _v3_list("shop_beauty_products", view=None, parent=('shop_beauty_profiles', 'profile_id'))
create_beauty_product = _v3_create("shop_beauty_products", {'product': 'str*', 'ingredients': 'text', 'routine': 'enum:morning|night|both', 'outcome': 'enum:worked|did_not_work|unsure|not_tried', 'rating': 'rating5', 'price': 'posfloat', 'note': 'text'}, "beauty_product", parent=('shop_beauty_profiles', 'profile_id'), view=None)
get_beauty_product = _v3_get("shop_beauty_products", "beauty_product", view=None)
update_beauty_product = _v3_update("shop_beauty_products", {'product': 'str*', 'ingredients': 'text', 'routine': 'enum:morning|night|both', 'outcome': 'enum:worked|did_not_work|unsure|not_tried', 'rating': 'rating5', 'price': 'posfloat', 'note': 'text'}, "beauty_product", view=None)
delete_beauty_product = _v3_delete("shop_beauty_products")

list_furniture = _v3_list("shop_furniture", view=_furniture_view)
create_furniture = _v3_create("shop_furniture", {'room': 'str', 'item': 'str*', 'length_cm': 'posfloat', 'width_cm': 'posfloat', 'height_cm': 'posfloat', 'room_length_cm': 'posfloat', 'room_width_cm': 'posfloat', 'material': 'enum:wood|board|metal|other', 'price': 'posfloat', 'delivery_cost': 'posfloat', 'note': 'text'}, "furniture", view=_furniture_view)
get_furniture = _v3_get("shop_furniture", "furniture", view=_furniture_view)
update_furniture = _v3_update("shop_furniture", {'room': 'str', 'item': 'str*', 'length_cm': 'posfloat', 'width_cm': 'posfloat', 'height_cm': 'posfloat', 'room_length_cm': 'posfloat', 'room_width_cm': 'posfloat', 'material': 'enum:wood|board|metal|other', 'price': 'posfloat', 'delivery_cost': 'posfloat', 'note': 'text'}, "furniture", view=_furniture_view)
delete_furniture = _v3_delete("shop_furniture")

list_review_check = _v3_list("shop_review_checks", view=_review_view)
create_review_check = _v3_create("shop_review_checks", {'product': 'str*', 'shop': 'str', 'claimed_rating': 'float', 'total_reviews': 'posint', 'five_star_count': 'posint', 'reviews_text': 'text', 'note': 'text'}, "review_check", view=_review_view)
get_review_check = _v3_get("shop_review_checks", "review_check", view=_review_view)
update_review_check = _v3_update("shop_review_checks", {'product': 'str*', 'shop': 'str', 'claimed_rating': 'float', 'total_reviews': 'posint', 'five_star_count': 'posint', 'reviews_text': 'text', 'note': 'text'}, "review_check", view=_review_view)
delete_review_check = _v3_delete("shop_review_checks")

list_outfit = _v3_list("shop_outfits", view=_outfit_view)
create_outfit = _v3_create("shop_outfits", {'occasion': 'enum:wedding|office|eid|travel|daily|other', 'season': 'enum:summer|winter|monsoon|other', 'total_budget': 'posfloat', 'note': 'text'}, "outfit", view=_outfit_view)
get_outfit = _v3_get("shop_outfits", "outfit", view=_outfit_view)
update_outfit = _v3_update("shop_outfits", {'occasion': 'enum:wedding|office|eid|travel|daily|other', 'season': 'enum:summer|winter|monsoon|other', 'total_budget': 'posfloat', 'note': 'text'}, "outfit", view=_outfit_view)
delete_outfit = _v3_delete("shop_outfits")

list_outfit_item = _v3_list("shop_outfit_items", view=None, parent=('shop_outfits', 'outfit_id'))
create_outfit_item = _v3_create("shop_outfit_items", {'item': 'str*', 'price': 'posfloat', 'shop': 'str', 'note': 'text'}, "outfit_item", parent=('shop_outfits', 'outfit_id'), view=None)
get_outfit_item = _v3_get("shop_outfit_items", "outfit_item", view=None)
update_outfit_item = _v3_update("shop_outfit_items", {'item': 'str*', 'price': 'posfloat', 'shop': 'str', 'note': 'text'}, "outfit_item", view=None)
delete_outfit_item = _v3_delete("shop_outfit_items")

list_sale = _v3_list("shop_sales", view=None)
create_sale = _v3_create("shop_sales", {'name': 'str*', 'sale_date': 'date', 'shop': 'str', 'note': 'text'}, "sale", view=None)
get_sale = _v3_get("shop_sales", "sale", view=None)
update_sale = _v3_update("shop_sales", {'name': 'str*', 'sale_date': 'date', 'shop': 'str', 'note': 'text'}, "sale", view=None)
delete_sale = _v3_delete("shop_sales")

list_sale_item = _v3_list("shop_sale_items", view=None, parent=('shop_sales', 'sale_id'))
create_sale_item = _v3_create("shop_sale_items", {'wishlist_id': 'posint', 'item': 'str*', 'expected_price': 'posfloat', 'note': 'text'}, "sale_item", parent=('shop_sales', 'sale_id'), view=None)
get_sale_item = _v3_get("shop_sale_items", "sale_item", view=None)
update_sale_item = _v3_update("shop_sale_items", {'wishlist_id': 'posint', 'item': 'str*', 'expected_price': 'posfloat', 'note': 'text'}, "sale_item", view=None)
delete_sale_item = _v3_delete("shop_sale_items")

list_auth_check = _v3_list("shop_auth_checks", view=_auth_view)
create_auth_check = _v3_create("shop_auth_checks", {'product': 'str*', 'brand': 'str', 'seller': 'str', 'price': 'posfloat', 'official_price': 'posfloat', 'serial': 'str', 'packaging_note': 'text', 'verdict_note': 'text'}, "auth_check", view=_auth_view)
get_auth_check = _v3_get("shop_auth_checks", "auth_check", view=_auth_view)
update_auth_check = _v3_update("shop_auth_checks", {'product': 'str*', 'brand': 'str', 'seller': 'str', 'price': 'posfloat', 'official_price': 'posfloat', 'serial': 'str', 'packaging_note': 'text', 'verdict_note': 'text'}, "auth_check", view=_auth_view)
delete_auth_check = _v3_delete("shop_auth_checks")

list_custom_order = _v3_list("shop_custom_orders", view=None)
create_custom_order = _v3_create("shop_custom_orders", {'order_type': 'enum:gift|mug|panjabi|cake|other', 'custom_text': 'str', 'details': 'text', 'due_date': 'date', 'price': 'posfloat', 'status': 'enum:draft|approved|ordered|delivered', 'note': 'text'}, "custom_order", view=None)
get_custom_order = _v3_get("shop_custom_orders", "custom_order", view=None)
update_custom_order = _v3_update("shop_custom_orders", {'order_type': 'enum:gift|mug|panjabi|cake|other', 'custom_text': 'str', 'details': 'text', 'due_date': 'date', 'price': 'posfloat', 'status': 'enum:draft|approved|ordered|delivered', 'note': 'text'}, "custom_order", view=None)
delete_custom_order = _v3_delete("shop_custom_orders")

list_sub_box = _v3_list("shop_sub_boxes", view=None)
create_sub_box = _v3_create("shop_sub_boxes", {'box_type': 'enum:snacks|books|beauty|toys|other', 'provider': 'str', 'price_per_box': 'posfloat', 'next_delivery': 'date', 'status': 'enum:active|paused|cancelled', 'contents': 'text', 'note': 'text'}, "sub_box", view=None)
get_sub_box = _v3_get("shop_sub_boxes", "sub_box", view=None)
update_sub_box = _v3_update("shop_sub_boxes", {'box_type': 'enum:snacks|books|beauty|toys|other', 'provider': 'str', 'price_per_box': 'posfloat', 'next_delivery': 'date', 'status': 'enum:active|paused|cancelled', 'contents': 'text', 'note': 'text'}, "sub_box", view=None)
delete_sub_box = _v3_delete("shop_sub_boxes")

list_intl_order = _v3_list("shop_intl_orders", view=_intl_view)
create_intl_order = _v3_create("shop_intl_orders", {'item': 'str*', 'shop': 'str', 'country': 'str', 'price_usd': 'posfloat*', 'fx_rate': 'posfloat*', 'shipping_bdt': 'posfloat', 'duty_percent': 'posfloat', 'delivery_days': 'posint', 'restricted': 'bool', 'note': 'text'}, "intl_order", view=_intl_view)
get_intl_order = _v3_get("shop_intl_orders", "intl_order", view=_intl_view)
update_intl_order = _v3_update("shop_intl_orders", {'item': 'str*', 'shop': 'str', 'country': 'str', 'price_usd': 'posfloat*', 'fx_rate': 'posfloat*', 'shipping_bdt': 'posfloat', 'duty_percent': 'posfloat', 'delivery_days': 'posint', 'restricted': 'bool', 'note': 'text'}, "intl_order", view=_intl_view)
delete_intl_order = _v3_delete("shop_intl_orders")


# ---------- audit additions: 176/177 price history, 183 medicine draft+refill,
# 186 used-item check, 187 coupon best, 199 bazar ----------

def wishlist_price_history(h, user, body, query, params):
    """Features 176/177: full price history for one wishlist item, with
    the drop from the highest recorded price and a fake-discount check
    against the shop's claimed 'was' price. Prices are only the ones
    the user entered — the app never fetches Daraz/live prices."""
    wid = clean_int(params["id"], "id", minimum=1)
    _cw = (query.get("claimed_was") or [""])[0]
    claimed_was = clean_float(_cw, "claimed_was", minimum=0) if _cw else None
    conn = db.get_conn()
    try:
        wish = own_row(conn, "shop_wishlist", wid, user["id"])
        rows = conn.execute(
            "SELECT * FROM shop_prices WHERE user_id=? AND (wishlist_id=? OR lower(item)=lower(?))"
            " ORDER BY COALESCE(recorded_on, date(created_at)), id",
            (user["id"], wid, wish["item"])).fetchall()
        history = row_dicts(rows)
        prices = [r["price"] for r in rows if r["price"] is not None]
        highest = max(prices) if prices else None
        lowest = min(prices) if prices else None
        latest = prices[-1] if prices else None
        drop_pct = round(100 * (highest - latest) / highest, 1) if highest and latest else None
        if not prices:
            verdict = "no_history"
        elif claimed_was is not None and highest is not None and claimed_was > highest * 1.05:
            verdict = "inflated_was_price"
        elif len(prices) > 1 and latest < min(prices[:-1]):
            verdict = "new_low"
        elif len(prices) > 1 and latest > prices[-2]:
            verdict = "price_up"
        else:
            verdict = "no_change"
        deal_alert = bool(latest is not None and wish.get("desired_price") is not None
                          and latest <= wish["desired_price"])
        return ok({"item": _wishlist_view(conn, user["id"], dict(wish)),
                   "history": history, "highest": highest, "lowest": lowest,
                   "latest": latest, "drop_from_highest_pct": drop_pct,
                   "claimed_was": claimed_was, "verdict": verdict,
                   "deal_alert": deal_alert,
                   "verdict_note": {
                       "inflated_was_price": "The shop's claimed 'was' price is higher than any price you ever recorded — the discount may be inflated.",
                       "new_low": "This is the lowest price you have recorded for this item.",
                       "price_up": "The price went UP since your last entry.",
                       "no_change": "No drop since your last entry.",
                       "no_history": "No prices recorded yet — add the price you see and I'll track it.",
                   }[verdict],
                   "note_en": "Prices are only your own entries — never a live Daraz price."})
    finally:
        conn.close()


def _coupon_saving(discount, amount):
    """Parse a coupon's discount text ('10%', '200', '10% up to 100').
    Returns (saving, kind). Capped at the purchase amount."""
    s = str(discount or "").strip().replace(",", "").replace("৳", "").replace("Tk", "")
    m = re.search(r"(\d+(?:\.\d+)?)\s*%", s)
    if m:
        saving = amount * float(m.group(1)) / 100.0
        cap = re.search(r"up to\s*(\d+(?:\.\d+)?)", s, re.IGNORECASE)
        if cap:
            saving = min(saving, float(cap.group(1)))
        return round(min(saving, amount), 2), "percent"
    m = re.search(r"(\d+(?:\.\d+)?)", s)
    if m:
        return round(min(float(m.group(1)), amount), 2), "flat"
    return 0.0, "unknown"


def coupons_best(h, user, body, query, params):
    """Feature 187: among YOUR saved coupons (unused, unexpired), which
    saves the most on this purchase? Shop filter is optional."""
    amount = clean_float((query.get("amount") or ["0"])[0], "amount", minimum=0, default=0)
    shop = clean_str((query.get("shop") or [""])[0], 200, name="shop")
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM shop_coupons WHERE user_id=? AND used=0 ORDER BY id DESC",
            (user["id"],)).fetchall()
        today = date.today().isoformat()
        options = []
        for r in rows:
            d = dict(r)
            if d.get("expiry_date") and d["expiry_date"] < today:
                continue
            if shop and d.get("shop") and d["shop"].lower() != shop.lower():
                continue
            saving, kind = _coupon_saving(d.get("discount"), amount)
            days_left = None
            if d.get("expiry_date"):
                try:
                    days_left = (date.fromisoformat(d["expiry_date"]) - date.today()).days
                except ValueError:
                    days_left = None
            options.append({"code": d["code"], "shop": d.get("shop") or "",
                            "discount": d.get("discount") or "", "kind": kind,
                            "saving": saving, "you_pay": round(amount - saving, 2),
                            "expiry_date": d.get("expiry_date"),
                            "expiring_soon": days_left is not None and 0 <= days_left <= 7})
        options.sort(key=lambda o: o["saving"], reverse=True)
        return ok({"amount": amount, "shop": shop, "options": options,
                   "best": options[0] if options else None,
                   "note_en": "Only your own saved coupons — the app never fetches coupons from any store."})
    finally:
        conn.close()


def bazar_check(h, user, body, query, params):
    """Feature 199: today's bazar check from YOUR recorded prices —
    per item, the latest price at each shop, the cheapest shop, and the
    total if you buy everything at its cheapest shop. Prices are only
    your own entries (shop_compare table)."""
    items_q = (query.get("items") or [""])[0] or ""
    items = [clean_str(x, 200, name="items") for x in items_q.split(",") if x.strip()]
    conn = db.get_conn()
    try:
        if not items:
            rows = conn.execute(
                "SELECT DISTINCT item FROM shop_compare WHERE user_id=? ORDER BY item",
                (user["id"],)).fetchall()
            items = [r["item"] for r in rows]
        out = []
        total_cheapest = 0.0
        for item in items:
            rows = conn.execute(
                "SELECT * FROM shop_compare WHERE user_id=? AND lower(item)=lower(?)"
                " ORDER BY created_at DESC, id DESC", (user["id"], item)).fetchall()
            if not rows:
                out.append({"item": item, "prices": [], "cheapest": None,
                            "note": "No price recorded for this item yet."})
                continue
            per_shop = {}
            for r in rows:
                d = dict(r)
                per_shop.setdefault(d["shop"] or "unknown", d)
            prices = [{"shop": s, "price": r["price"], "id": r["id"],
                       "recorded": (r.get("created_at") or "")[:10]}
                      for s, r in per_shop.items()]
            cheapest = min(prices, key=lambda p: (p["price"], p["id"]))
            total_cheapest += cheapest["price"]
            out.append({"item": item, "prices": prices, "cheapest": cheapest,
                        "history_count": len(rows)})
        return ok({"items": out, "total_cheapest": round(total_cheapest, 2),
                   "note_en": "Prices are only the ones you entered — check at your bazar before buying; the app buys nothing."})
    finally:
        conn.close()


_USED_LIFE_YEARS = {"phone": 4, "laptop": 5, "bike": 10, "car": 12,
                    "furniture": 15, "appliance": 8, "other": 5}
_USED_CONDITION = {"like_new": 0.95, "good": 0.85, "fair": 0.70, "poor": 0.50}
_USED_CHECKS = {
    "phone": ["Battery health — below 80% means a new battery is due soon",
              "Screen: burn-in, dead pixels, touch dead zones",
              "Check the IMEI is not blacklisted / reported stolen",
              "Charging port, speakers, both cameras working",
              "Ask for the original box and bill"],
    "laptop": ["Battery cycle count and backup time",
               "Keyboard keys, trackpad, all ports working",
               "Screen: dead pixels, hinge wobble",
               "Fan noise and overheating under load",
               "Check the serial number is not locked (BIOS / iCloud)"],
    "bike": ["Engine sound, smoke colour, oil leaks",
             "Registration papers + tax token up to date",
             "Tyres, brakes, chain/sprocket wear",
             "Check for accident damage / repainted parts",
             "Odometer reading vs condition — very low km on an old bike is a red flag"],
    "car": ["Engine, gearbox, AC and suspension on a test drive",
            "Registration, fitness, tax token papers",
            "Check for flood / accident history",
            "Tyres, brakes, battery age",
            "Get a mechanic's inspection before paying"],
    "furniture": ["Termites / woodworm holes",
                  "Joints, drawers and hinges solid",
                  "Stains, smells, pet damage",
                  "Measure it — will it fit your room and door?"],
    "appliance": ["Run it for 10 minutes before paying",
                  "Check the warranty card / service history",
                  "Power cable and plug condition",
                  "Rust, dents, strange noises"],
    "other": ["Test every function before paying",
              "Check for missing parts / accessories",
              "Ask why the seller is selling it"],
}


def used_check(h, user, body, query, params):
    """Feature 186: evaluate a second-hand ad the user pasted in —
    straight-line depreciation estimate from the NEW price they typed,
    fair range, verdict and a category checklist plus a contact draft.
    No ad is fetched; everything is computed from the user's entries."""
    category = clean_enum(body.get("category"),
                          list(_USED_LIFE_YEARS), name="category", default="other")
    item = clean_str(body.get("item"), 200, required=True, name="item")
    new_price = clean_float(body.get("new_price"), "new_price", minimum=0, maximum=100000000)
    asking = clean_float(body.get("asking_price"), "asking_price", minimum=0, maximum=100000000)
    age_months = clean_int(body.get("age_months"), "age_months", minimum=0, maximum=1200) \
        if body.get("age_months") is not None else None
    age_years = clean_float(body.get("age_years"), "age_years", minimum=0, maximum=100) \
        if body.get("age_years") is not None else None
    if age_months is None and age_years is None:
        raise ValueError("age_months or age_years is required")
    age_y = (age_months / 12.0) if age_months is not None else age_years
    condition = clean_enum(body.get("condition"), list(_USED_CONDITION),
                           name="condition", default="good")
    life = _USED_LIFE_YEARS[category]
    remaining = max(0.05, 1.0 - age_y / life)
    fair = round(new_price * remaining * _USED_CONDITION[condition], 2)
    low, high = round(fair * 0.85, 2), round(fair * 1.15, 2)
    if asking <= low:
        verdict = "good_deal"
    elif asking <= high:
        verdict = "fair"
    else:
        verdict = "overpriced"
    contact = ("Assalamu alaikum, I saw your ad for %s (asking ৳%s). "
               "Is the price negotiable? Could I check it in person before deciding?"
               % (item, asking))
    return ok({"item": item, "category": category, "age_years": round(age_y, 1),
               "condition": condition, "new_price": new_price, "asking_price": asking,
               "fair_estimate": fair, "fair_range": [low, high], "verdict": verdict,
               "formula": "fair = new price x (1 - age/%s years) x condition factor %.2f, then +/-15%%"
                          % (life, _USED_CONDITION[condition]),
               "checklist": _USED_CHECKS[category],
               "contact_draft": contact,
               "note_en": "Estimate only — from the new price and age YOU entered, straight-line depreciation. Always inspect before paying; the app never contacts the seller."})


def create_medicine_order_draft(h, user, body, query, params):
    """Feature 183 (draft): build a pharmacy order draft from saved
    medicines (by id) or typed items — name, dose, qty, price from your
    records, pharmacy. Draft only — nothing is ordered or paid."""
    ids = body.get("medicine_ids")
    typed = body.get("items")
    items = []
    conn = db.get_conn()
    try:
        if ids:
            if not isinstance(ids, list) or not ids:
                raise ValueError("medicine_ids must be a non-empty list")
            for mid in ids:
                row = own_row(conn, "shop_medicines", clean_int(mid, "medicine_ids[]"), user["id"])
                items.append({"name": row["name"], "dose": row.get("dose") or "",
                              "qty": row.get("qty") or 1,
                              "price": row.get("price"),
                              "pharmacy": row.get("pharmacy") or ""})
        elif typed:
            if not isinstance(typed, list) or not typed:
                raise ValueError("items must be a non-empty list")
            for it in typed:
                if not isinstance(it, dict):
                    raise ValueError("each item must be an object")
                items.append({
                    "name": clean_str(it.get("name"), 200, required=True, name="items[].name"),
                    "dose": clean_str(it.get("dose"), 100, name="items[].dose"),
                    "qty": clean_int(it.get("qty"), "items[].qty", minimum=1, default=1),
                    "price": clean_float(it.get("price"), "items[].price", minimum=0)
                             if it.get("price") is not None else None,
                    "pharmacy": clean_str(it.get("pharmacy"), 200, name="items[].pharmacy")})
        else:
            raise ValueError("medicine_ids or items is required")
        total = 0.0
        missing_price = []
        for it in items:
            if it.get("price") is not None:
                # the recorded price is the line total for that medicine entry
                total += it["price"]
            else:
                missing_price.append(it["name"])
        pharmacy = clean_str(body.get("pharmacy"), 200, name="pharmacy") or \
            (items[0].get("pharmacy") or "")
        cur = conn.execute(
            "INSERT INTO shop_medicine_orders (user_id, items, pharmacy, total, status)"
            " VALUES (?, ?, ?, ?, 'draft')",
            (user["id"], json.dumps(items, ensure_ascii=False),
             pharmacy, round(total, 2) if total else None))
        conn.commit()
        row = conn.execute("SELECT * FROM shop_medicine_orders WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"draft": dict(row), "items": items, "total": round(total, 2) if total else None,
                   "missing_price": missing_price,
                   "note_en": "Draft only — check the dose with your doctor, then order yourself at the pharmacy. Nothing is sent or paid here.",
                   "note_bn": "খসড়া মাত্র — ডোজ ডাক্তারের সঙ্গে যাচাই করে নিজে ফার্মেসিতে অর্ডার করুন।"}, status=201)
    finally:
        conn.close()


def list_medicine_order_drafts(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM shop_medicine_orders WHERE user_id=? ORDER BY id DESC LIMIT 100",
            (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            try:
                d["items"] = json.loads(d["items"] or "[]")
            except ValueError:
                d["items"] = []
            out.append(d)
        return ok({"items": out})
    finally:
        conn.close()


def approve_medicine_order_draft(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = own_row(conn, "shop_medicine_orders", clean_int(params.get("id"), name="id"), user["id"])
        conn.execute("UPDATE shop_medicine_orders SET status='approved' WHERE id=?", (row["id"],))
        conn.commit()
        r = conn.execute("SELECT * FROM shop_medicine_orders WHERE id=?", (row["id"],)).fetchone()
        return ok({"draft": dict(r),
                   "note_en": "Approved but NOT sent — place the order yourself at the pharmacy."})
    finally:
        conn.close()


def medicine_schedule_refill(h, user, body, query, params):
    """Feature 183 (approval): schedule a refill reminder for one medicine."""
    mid = clean_int(params["id"], "id", minimum=1)
    conn = db.get_conn()
    try:
        med = own_row(conn, "shop_medicines", mid, user["id"])
    finally:
        conn.close()
    payload = {"medicine_id": mid,
               "title": "Refill medicine: %s (%s)" % (med["name"], med.get("dose") or "")}
    return _v3_schedule_for(h, user, body, "shop_medicine_refill_reminder", payload)


def _exec_medicine(conn, user, payload):
    med = conn.execute("SELECT * FROM shop_medicines WHERE id=? AND user_id=?",
                       (payload.get("medicine_id"),
                        user["id"] if isinstance(user, dict) else user)).fetchone()
    title = payload.get("title") or "Medicine refill check"
    if med:
        d = dict(med)
        if d.get("refill_date"):
            title = "%s — refill date %s" % (title, d["refill_date"])
    return _v3_reminder(conn, user, payload, title)


SCHEDULED_ACTIONS["shop_medicine_refill_reminder"] = _exec_medicine


ROUTES += [
    ("GET", "/api/v2/shopping/wishlist/{id}/price-history", "wishlist_price_history"),
    ("GET", "/api/v2/shopping/coupons/best", "coupons_best"),
    ("GET", "/api/v2/shopping/bazar", "bazar_check"),
    ("POST", "/api/v2/shopping/used/check", "used_check"),
    ("POST", "/api/v2/shopping/medicines/order-draft", "create_medicine_order_draft"),
    ("GET", "/api/v2/shopping/medicines/order-drafts", "list_medicine_order_drafts"),
    ("POST", "/api/v2/shopping/medicines/order-drafts/{id}/approve", "approve_medicine_order_draft"),
    ("POST", "/api/v2/shopping/medicines/{id}/schedule-refill", "medicine_schedule_refill"),
    ("GET", "/api/v2/shopping/size-recommend", "size_recommend"),
    ("POST", "/api/v2/shopping/baby-subs/{id}/schedule-refill", "baby_schedule_refill"),
    ("POST", "/api/v2/shopping/sales/{id}/schedule-reminder", "sale_schedule"),
    ("GET", "/api/v2/shopping/scheduled-jobs", "list_scheduled_jobs"),
    ("GET", "/api/v2/shopping/size-profiles", "list_size_profile"),
    ("POST", "/api/v2/shopping/size-profiles", "create_size_profile"),
    ("GET", "/api/v2/shopping/size-profiles/{id}", "get_size_profile"),
    ("PUT", "/api/v2/shopping/size-profiles/{id}", "update_size_profile"),
    ("DELETE", "/api/v2/shopping/size-profiles/{id}", "delete_size_profile"),
    ("GET", "/api/v2/shopping/size-charts", "list_size_chart"),
    ("POST", "/api/v2/shopping/size-charts", "create_size_chart"),
    ("GET", "/api/v2/shopping/size-charts/{id}", "get_size_chart"),
    ("PUT", "/api/v2/shopping/size-charts/{id}", "update_size_chart"),
    ("DELETE", "/api/v2/shopping/size-charts/{id}", "delete_size_chart"),
    ("GET", "/api/v2/shopping/baby-profiles", "list_baby_profile"),
    ("POST", "/api/v2/shopping/baby-profiles", "create_baby_profile"),
    ("GET", "/api/v2/shopping/baby-profiles/{id}", "get_baby_profile"),
    ("PUT", "/api/v2/shopping/baby-profiles/{id}", "update_baby_profile"),
    ("DELETE", "/api/v2/shopping/baby-profiles/{id}", "delete_baby_profile"),
    ("GET", "/api/v2/shopping/baby-profiles/{id}/subs", "list_baby_sub"),
    ("POST", "/api/v2/shopping/baby-profiles/{id}/subs", "create_baby_sub"),
    ("GET", "/api/v2/shopping/baby-subs/{id}", "get_baby_sub"),
    ("PUT", "/api/v2/shopping/baby-subs/{id}", "update_baby_sub"),
    ("DELETE", "/api/v2/shopping/baby-subs/{id}", "delete_baby_sub"),
    ("GET", "/api/v2/shopping/medicines", "list_medicine"),
    ("POST", "/api/v2/shopping/medicines", "create_medicine"),
    ("GET", "/api/v2/shopping/medicines/{id}", "get_medicine"),
    ("PUT", "/api/v2/shopping/medicines/{id}", "update_medicine"),
    ("DELETE", "/api/v2/shopping/medicines/{id}", "delete_medicine"),
    ("GET", "/api/v2/shopping/beauty-profiles", "list_beauty_profile"),
    ("POST", "/api/v2/shopping/beauty-profiles", "create_beauty_profile"),
    ("GET", "/api/v2/shopping/beauty-profiles/{id}", "get_beauty_profile"),
    ("PUT", "/api/v2/shopping/beauty-profiles/{id}", "update_beauty_profile"),
    ("DELETE", "/api/v2/shopping/beauty-profiles/{id}", "delete_beauty_profile"),
    ("GET", "/api/v2/shopping/beauty-profiles/{id}/products", "list_beauty_product"),
    ("POST", "/api/v2/shopping/beauty-profiles/{id}/products", "create_beauty_product"),
    ("GET", "/api/v2/shopping/beauty-products/{id}", "get_beauty_product"),
    ("PUT", "/api/v2/shopping/beauty-products/{id}", "update_beauty_product"),
    ("DELETE", "/api/v2/shopping/beauty-products/{id}", "delete_beauty_product"),
    ("GET", "/api/v2/shopping/furniture", "list_furniture"),
    ("POST", "/api/v2/shopping/furniture", "create_furniture"),
    ("GET", "/api/v2/shopping/furniture/{id}", "get_furniture"),
    ("PUT", "/api/v2/shopping/furniture/{id}", "update_furniture"),
    ("DELETE", "/api/v2/shopping/furniture/{id}", "delete_furniture"),
    ("GET", "/api/v2/shopping/review-checks", "list_review_check"),
    ("POST", "/api/v2/shopping/review-checks", "create_review_check"),
    ("GET", "/api/v2/shopping/review-checks/{id}", "get_review_check"),
    ("PUT", "/api/v2/shopping/review-checks/{id}", "update_review_check"),
    ("DELETE", "/api/v2/shopping/review-checks/{id}", "delete_review_check"),
    ("GET", "/api/v2/shopping/outfits", "list_outfit"),
    ("POST", "/api/v2/shopping/outfits", "create_outfit"),
    ("GET", "/api/v2/shopping/outfits/{id}", "get_outfit"),
    ("PUT", "/api/v2/shopping/outfits/{id}", "update_outfit"),
    ("DELETE", "/api/v2/shopping/outfits/{id}", "delete_outfit"),
    ("GET", "/api/v2/shopping/outfits/{id}/items", "list_outfit_item"),
    ("POST", "/api/v2/shopping/outfits/{id}/items", "create_outfit_item"),
    ("GET", "/api/v2/shopping/outfit-items/{id}", "get_outfit_item"),
    ("PUT", "/api/v2/shopping/outfit-items/{id}", "update_outfit_item"),
    ("DELETE", "/api/v2/shopping/outfit-items/{id}", "delete_outfit_item"),
    ("GET", "/api/v2/shopping/sales", "list_sale"),
    ("POST", "/api/v2/shopping/sales", "create_sale"),
    ("GET", "/api/v2/shopping/sales/{id}", "get_sale"),
    ("PUT", "/api/v2/shopping/sales/{id}", "update_sale"),
    ("DELETE", "/api/v2/shopping/sales/{id}", "delete_sale"),
    ("GET", "/api/v2/shopping/sales/{id}/items", "list_sale_item"),
    ("POST", "/api/v2/shopping/sales/{id}/items", "create_sale_item"),
    ("GET", "/api/v2/shopping/sale-items/{id}", "get_sale_item"),
    ("PUT", "/api/v2/shopping/sale-items/{id}", "update_sale_item"),
    ("DELETE", "/api/v2/shopping/sale-items/{id}", "delete_sale_item"),
    ("GET", "/api/v2/shopping/auth-checks", "list_auth_check"),
    ("POST", "/api/v2/shopping/auth-checks", "create_auth_check"),
    ("GET", "/api/v2/shopping/auth-checks/{id}", "get_auth_check"),
    ("PUT", "/api/v2/shopping/auth-checks/{id}", "update_auth_check"),
    ("DELETE", "/api/v2/shopping/auth-checks/{id}", "delete_auth_check"),
    ("GET", "/api/v2/shopping/custom-orders", "list_custom_order"),
    ("POST", "/api/v2/shopping/custom-orders", "create_custom_order"),
    ("GET", "/api/v2/shopping/custom-orders/{id}", "get_custom_order"),
    ("PUT", "/api/v2/shopping/custom-orders/{id}", "update_custom_order"),
    ("DELETE", "/api/v2/shopping/custom-orders/{id}", "delete_custom_order"),
    ("GET", "/api/v2/shopping/sub-boxes", "list_sub_box"),
    ("POST", "/api/v2/shopping/sub-boxes", "create_sub_box"),
    ("GET", "/api/v2/shopping/sub-boxes/{id}", "get_sub_box"),
    ("PUT", "/api/v2/shopping/sub-boxes/{id}", "update_sub_box"),
    ("DELETE", "/api/v2/shopping/sub-boxes/{id}", "delete_sub_box"),
    ("GET", "/api/v2/shopping/intl-orders", "list_intl_order"),
    ("POST", "/api/v2/shopping/intl-orders", "create_intl_order"),
    ("GET", "/api/v2/shopping/intl-orders/{id}", "get_intl_order"),
    ("PUT", "/api/v2/shopping/intl-orders/{id}", "update_intl_order"),
    ("DELETE", "/api/v2/shopping/intl-orders/{id}", "delete_intl_order"),
]

META["features"] = sorted(set(META.get("features", [])) | set([178, 182, 183, 184, 185, 190, 191, 193, 194, 195, 196, 198]))
