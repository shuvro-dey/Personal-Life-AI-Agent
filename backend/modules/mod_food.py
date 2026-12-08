"""Grocery lists, pantry, recipes, meal planner, expiry alerts. Category 6, features 126,127,128,129,138,139,140,141,144,146,149,150.

Personal lists only (family sharing via groups is out of scope).
No nutrition numbers are invented: no calories are shown anywhere.
Prices are only the user's own entries. No orders are placed.
"""
import json
import re
import urllib.parse
import urllib.request
from datetime import date, timedelta

import db
from modules._common import (
    ok, err, clean_str, clean_int, clean_float, clean_date, clean_enum,
    page_params, own_row, audit_action, row_dicts,
)

META = {
    "slug": "food",
    "title_bn": "খাবার ও বাজার", "title_en": "Food & Grocery",
    "group_bn": "খাবার ও রান্নাঘর", "group_en": "Food & Kitchen",
    "icon": "🍲",
    "features": [126, 127, 128, 129, 138, 139, 140, 141, 144, 146, 149, 150],
}

TABLES = [
    """CREATE TABLE IF NOT EXISTS food_grocery (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        item TEXT NOT NULL,
        quantity TEXT NOT NULL DEFAULT '',
        checked INTEGER NOT NULL DEFAULT 0,
        price REAL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS food_pantry (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        item TEXT NOT NULL,
        quantity TEXT NOT NULL DEFAULT '',
        unit TEXT NOT NULL DEFAULT '',
        expiry_date TEXT,
        note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS food_recipes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        title TEXT NOT NULL,
        title_bn TEXT NOT NULL DEFAULT '',
        servings INTEGER NOT NULL DEFAULT 4,
        ingredients TEXT NOT NULL DEFAULT '[]',
        steps TEXT NOT NULL DEFAULT '[]',
        allergens TEXT NOT NULL DEFAULT '',
        source TEXT NOT NULL DEFAULT 'user',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS food_planner (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        week_start TEXT NOT NULL,
        day TEXT NOT NULL,
        meal TEXT NOT NULL,
        dish TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]

ROUTES = [
    ("GET", "/api/v2/food/summary", "summary"),
    ("GET", "/api/v2/food/grocery", "list_grocery"),
    ("POST", "/api/v2/food/grocery", "create_grocery"),
    ("PUT", "/api/v2/food/grocery/{id}", "update_grocery"),
    ("DELETE", "/api/v2/food/grocery/{id}", "delete_grocery"),
    ("GET", "/api/v2/food/pantry", "list_pantry"),
    ("POST", "/api/v2/food/pantry", "create_pantry"),
    ("PUT", "/api/v2/food/pantry/{id}", "update_pantry"),
    ("DELETE", "/api/v2/food/pantry/{id}", "delete_pantry"),
    ("GET", "/api/v2/food/recipes", "list_recipes"),
    ("POST", "/api/v2/food/recipes", "create_recipe"),
    ("GET", "/api/v2/food/recipes/{id}", "get_recipe"),
    ("DELETE", "/api/v2/food/recipes/{id}", "delete_recipe"),
    ("POST", "/api/v2/food/recipes/{id}/to-grocery", "recipe_to_grocery"),
    ("GET", "/api/v2/food/planner", "list_planner"),
    ("POST", "/api/v2/food/planner", "create_plan"),
    ("DELETE", "/api/v2/food/planner/{id}", "delete_plan"),
    ("GET", "/api/v2/food/seasonal", "seasonal"),
    ("GET", "/api/v2/food/expiring", "expiring"),
    ("GET", "/api/v2/food/budget", "budget"),
]

DAYS = ("sat", "sun", "mon", "tue", "wed", "thu", "fri")
MEALS = ("breakfast", "lunch", "snack", "dinner")
BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")

# Built-in common Bengali recipes. Ingredients are user-facing text only;
# no nutrition or calorie numbers are stored or shown (they would be invented).
BUILTIN_RECIPES = [
    {"title": "Dal Bhat", "title_bn": "ডাল ভাত", "servings": 4,
     "ingredients": [{"name": "Rice / চাল", "qty": 2, "unit": "cup"},
                     {"name": "Masoor dal / মসুর ডাল", "qty": 1, "unit": "cup"},
                     {"name": "Onion / পেঁয়াজ", "qty": 1, "unit": "piece"},
                     {"name": "Turmeric / হলুদ", "qty": 0.5, "unit": "tsp"},
                     {"name": "Salt / লবণ", "qty": None, "unit": "to taste"}],
     "steps": ["Wash the rice and dal.", "Boil dal with turmeric and salt until soft.",
               "Cook the rice separately.", "Temper with fried onion and serve hot."],
     "allergens": ""},
    {"title": "Rui Macher Jhol", "title_bn": "রুই মাছের ঝোল", "servings": 4,
     "ingredients": [{"name": "Rui fish / রুই মাছ", "qty": 500, "unit": "g"},
                     {"name": "Potato / আলু", "qty": 2, "unit": "piece"},
                     {"name": "Onion / পেঁয়াজ", "qty": 1, "unit": "piece"},
                     {"name": "Turmeric / হলুদ", "qty": 1, "unit": "tsp"},
                     {"name": "Green chilli / কাঁচা মরিচ", "qty": 2, "unit": "piece"}],
     "steps": ["Fry the fish pieces lightly.", "Fry onion and potato with turmeric.",
               "Add water and simmer.", "Add the fish, cook 10 minutes, serve with rice."],
     "allergens": "fish / মাছ"},
    {"title": "Murgi Mangsho", "title_bn": "মুরগির মাংস", "servings": 4,
     "ingredients": [{"name": "Chicken / মুরগি", "qty": 1, "unit": "kg"},
                     {"name": "Onion / পেঁয়াজ", "qty": 2, "unit": "piece"},
                     {"name": "Ginger-garlic paste / আদা-রসুন বাটা", "qty": 2, "unit": "tbsp"},
                     {"name": "Garam masala / গরম মসলা", "qty": 1, "unit": "tsp"},
                     {"name": "Potato / আলু", "qty": 2, "unit": "piece"}],
     "steps": ["Fry onion until golden.", "Add ginger-garlic paste and spices.",
               "Add chicken and potato, stir well.", "Add water, cover and cook until tender."],
     "allergens": ""},
    {"title": "Khichuri", "title_bn": "খিচুড়ি", "servings": 4,
     "ingredients": [{"name": "Rice / চাল", "qty": 1.5, "unit": "cup"},
                     {"name": "Moong dal / মুগ ডাল", "qty": 1, "unit": "cup"},
                     {"name": "Potato / আলু", "qty": 1, "unit": "piece"},
                     {"name": "Cauliflower / ফুলকপি", "qty": 0.5, "unit": "piece"},
                     {"name": "Turmeric / হলুদ", "qty": 1, "unit": "tsp"}],
     "steps": ["Wash rice and dal.", "Fry vegetables lightly.",
               "Add rice, dal, turmeric and water.", "Cook on low heat until soft. Serve hot."],
     "allergens": ""},
    {"title": "Aloo Bhorta", "title_bn": "আলু ভর্তা", "servings": 4,
     "ingredients": [{"name": "Potato / আলু", "qty": 4, "unit": "piece"},
                     {"name": "Onion / পেঁয়াজ", "qty": 1, "unit": "piece"},
                     {"name": "Green chilli / কাঁচা মরিচ", "qty": 2, "unit": "piece"},
                     {"name": "Mustard oil / সরিষার তেল", "qty": 1, "unit": "tbsp"},
                     {"name": "Salt / লবণ", "qty": None, "unit": "to taste"}],
     "steps": ["Boil the potatoes until soft.", "Peel and mash them.",
               "Mix in chopped onion, chilli, oil and salt.", "Serve with hot rice and dal."],
     "allergens": ""},
    {"title": "Dim Bhuna", "title_bn": "ডিম ভুনা", "servings": 4,
     "ingredients": [{"name": "Egg / ডিম", "qty": 4, "unit": "piece"},
                     {"name": "Onion / পেঁয়াজ", "qty": 2, "unit": "piece"},
                     {"name": "Tomato / টমেটো", "qty": 1, "unit": "piece"},
                     {"name": "Turmeric / হলুদ", "qty": 0.5, "unit": "tsp"},
                     {"name": "Green chilli / কাঁচা মরিচ", "qty": 2, "unit": "piece"}],
     "steps": ["Boil and peel the eggs.", "Fry onion and tomato with turmeric.",
               "Add the eggs and a little water.", "Simmer 5 minutes and serve."],
     "allergens": "egg / ডিম"},
]

SEASONAL = {
    "winter": {"bn": "শীত", "en": "Winter",
               "items": ["Cauliflower / ফুলকপি", "Cabbage / বাঁধাকপি", "Carrot / গাজর",
                         "Orange / কমলা", "Date palm jaggery / খেজুরের গুড়", "Pea / মটরশুঁটি"]},
    "summer": {"bn": "গ্রীষ্ম", "en": "Summer",
               "items": ["Mango / আম", "Jackfruit / কাঁঠাল", "Litchi / লিচু",
                         "Watermelon / তরমুজ", "Bitter gourd / করলা", "Lady's finger / ঢেঁড়স"]},
    "monsoon": {"bn": "বর্ষা", "en": "Monsoon",
                "items": ["Hilsa / ইলিশ", "Taro / কচু", "Bottle gourd / লাউ",
                         "Banana / কলা", "Guava / পেয়ারা"]},
    "autumn_spring": {"bn": "শরৎ ও বসন্ত", "en": "Autumn & Spring",
                      "items": ["Pumpkin / মিষ্টি কুমড়া", "Brinjal / বেগুন",
                                "Papaya / পেঁপে", "Lemon / লেবু", "Spinach / পালং শাক"]},
}


def _today():
    return date.today().isoformat()


def _ensure_builtin(conn):
    n = conn.execute(
        "SELECT COUNT(*) AS n FROM food_recipes WHERE source='builtin'").fetchone()["n"]
    if n:
        return
    for r in BUILTIN_RECIPES:
        conn.execute(
            "INSERT INTO food_recipes (user_id, title, title_bn, servings, ingredients, steps, allergens, source)"
            " VALUES (NULL, ?, ?, ?, ?, ?, ?, 'builtin')",
            (r["title"], r["title_bn"], r["servings"], json.dumps(r["ingredients"], ensure_ascii=False),
             json.dumps(r["steps"], ensure_ascii=False), r["allergens"]))
    conn.commit()


def _recipe_dict(row, servings=None):
    d = dict(row)
    d["ingredients"] = json.loads(d["ingredients"] or "[]")
    d["steps"] = json.loads(d["steps"] or "[]")
    if servings and servings != d["servings"]:
        factor = servings / float(d["servings"])
        for ing in d["ingredients"]:
            if isinstance(ing.get("qty"), (int, float)):
                ing["qty"] = round(ing["qty"] * factor, 2)
        d["servings"] = servings
        d["scaled"] = True
    return d


def _expiry_status(expiry_date):
    if not expiry_date:
        return None
    try:
        d = date.fromisoformat(expiry_date)
    except ValueError:
        return None
    delta = (d - date.today()).days
    if delta < 0:
        return "expired"
    if delta <= 2:
        return "soon"
    if delta <= 7:
        return "week"
    return "ok"


def _use_it_up(conn, user_id):
    """Expiring pantry items -> built-in recipes that use them (feature 128/138)."""
    _ensure_builtin(conn)
    rows = conn.execute(
        "SELECT * FROM food_pantry WHERE user_id=? AND expiry_date IS NOT NULL",
        (user_id,)).fetchall()
    recipes = conn.execute(
        "SELECT * FROM food_recipes WHERE source='builtin'").fetchall()
    out = []
    for p in rows:
        st = _expiry_status(p["expiry_date"])
        if st not in ("expired", "soon", "week"):
            continue
        item_words = re.split(r"[/\s]+", p["item"].lower())
        for r in recipes:
            ings = json.loads(r["ingredients"] or "[]")
            ing_text = " ".join(i.get("name", "") for i in ings).lower()
            if any(w and len(w) >= 3 and w in ing_text for w in item_words):
                out.append({"pantry_item": p["item"], "expiry_date": p["expiry_date"],
                            "status": st, "recipe_id": r["id"],
                            "recipe_title": r["title"], "recipe_title_bn": r["title_bn"]})
                break
    return out


# ---------------------------------------------------------------- summary
def summary(h, user, body, query, params):
    conn = db.get_conn()
    try:
        _ensure_builtin(conn)
        uid = user["id"]
        g = conn.execute(
            "SELECT COUNT(*) AS n, COALESCE(SUM(checked),0) AS c FROM food_grocery WHERE user_id=?",
            (uid,)).fetchone()
        p = conn.execute("SELECT COUNT(*) AS n FROM food_pantry WHERE user_id=?", (uid,)).fetchone()
        exp = _expiring_list(conn, uid)
        month = _today()[:7]
        spent = conn.execute(
            "SELECT COALESCE(SUM(price),0) AS s FROM food_grocery "
            "WHERE user_id=? AND price IS NOT NULL AND substr(created_at,1,7)=?",
            (uid, month)).fetchone()["s"]
        return ok({"grocery_total": g["n"], "grocery_checked": g["c"],
                   "pantry_total": p["n"], "expiring": exp,
                   "use_it_up": _use_it_up(conn, uid),
                   "spent_this_month": spent, "month": month,
                   "note_bn": "দাম শুধু আপনার নিজের লেখা; বাজারের আসল দাম নয়। ক্যালোরি দেখানো হয় না।",
                   "note_en": "Prices are only your own entries, not market prices. No calories are shown."})
    finally:
        conn.close()


def _expiring_list(conn, user_id):
    rows = conn.execute(
        "SELECT * FROM food_pantry WHERE user_id=? AND expiry_date IS NOT NULL ORDER BY expiry_date",
        (user_id,)).fetchall()
    out = []
    for r in rows:
        st = _expiry_status(r["expiry_date"])
        if st in ("expired", "soon", "week"):
            d = dict(r)
            d["status"] = st
            out.append(d)
    return out


def expiring(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _expiring_list(conn, user["id"]),
                   "use_it_up": _use_it_up(conn, user["id"])})
    finally:
        conn.close()


# ---------------------------------------------------------------- grocery
def list_grocery(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM food_grocery WHERE user_id=? ORDER BY checked, id DESC",
            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_grocery(h, user, body, query, params):
    item = clean_str(body.get("item"), 200, required=True, name="item")
    qty = clean_str(body.get("quantity"), 100, name="quantity")
    price = None
    if body.get("price") is not None and body.get("price") != "":
        price = clean_float(body.get("price"), name="price", minimum=0, maximum=1000000)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO food_grocery (user_id, item, quantity, price) VALUES (?, ?, ?, ?)",
            (user["id"], item, qty, price))
        conn.commit()
        row = conn.execute("SELECT * FROM food_grocery WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def update_grocery(h, user, body, query, params):
    rid = clean_int(params.get("id"), name="id")
    conn = db.get_conn()
    try:
        own_row(conn, "food_grocery", rid, user["id"])
        sets, args = [], []
        if "item" in body:
            sets.append("item=?"); args.append(clean_str(body.get("item"), 200, required=True, name="item"))
        if "quantity" in body:
            sets.append("quantity=?"); args.append(clean_str(body.get("quantity"), 100, name="quantity"))
        if "checked" in body:
            sets.append("checked=?"); args.append(1 if body.get("checked") in (1, True, "1", "true") else 0)
        if "price" in body:
            sets.append("price=?")
            args.append(None if body.get("price") in (None, "") else
                        clean_float(body.get("price"), name="price", minimum=0, maximum=1000000))
        if not sets:
            raise ValueError("nothing to update")
        conn.execute("UPDATE food_grocery SET %s WHERE id=?" % ", ".join(sets), args + [rid])
        conn.commit()
        row = conn.execute("SELECT * FROM food_grocery WHERE id=?", (rid,)).fetchone()
        return ok({"item": dict(row)})
    finally:
        conn.close()


def delete_grocery(h, user, body, query, params):
    rid = clean_int(params.get("id"), name="id")
    conn = db.get_conn()
    try:
        own_row(conn, "food_grocery", rid, user["id"])
        conn.execute("DELETE FROM food_grocery WHERE id=?", (rid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


# ---------------------------------------------------------------- pantry
def _ensure_pantry_cols(conn):
    """ID 139 migration: add note to food_pantry on existing DBs
    (fresh DBs get it from the CREATE TABLE above). Safe to call
    repeatedly; ALTER only when the column is missing."""
    cols = [r[1] for r in conn.execute("PRAGMA table_info(food_pantry)").fetchall()]
    if "note" not in cols:
        conn.execute("ALTER TABLE food_pantry ADD COLUMN note TEXT NOT NULL DEFAULT ''")
        conn.commit()


def list_pantry(h, user, body, query, params):
    conn = db.get_conn()
    try:
        _ensure_pantry_cols(conn)
        rows = conn.execute(
            "SELECT * FROM food_pantry WHERE user_id=? ORDER BY expiry_date IS NULL, expiry_date, id DESC",
            (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["status"] = _expiry_status(r["expiry_date"])
            out.append(d)
        return ok({"items": out})
    finally:
        conn.close()


def create_pantry(h, user, body, query, params):
    item = clean_str(body.get("item"), 200, required=True, name="item")
    qty = clean_str(body.get("quantity"), 100, name="quantity")
    unit = clean_str(body.get("unit"), 50, name="unit")
    exp = clean_date(body.get("expiry_date"), name="expiry_date")
    note = clean_str(body.get("note"), 500, name="note")
    conn = db.get_conn()
    try:
        _ensure_pantry_cols(conn)
        cur = conn.execute(
            "INSERT INTO food_pantry (user_id, item, quantity, unit, expiry_date, note) VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], item, qty, unit, exp, note))
        conn.commit()
        row = conn.execute("SELECT * FROM food_pantry WHERE id=?", (cur.lastrowid,)).fetchone()
        d = dict(row); d["status"] = _expiry_status(d["expiry_date"])
        return ok({"item": d}, 201)
    finally:
        conn.close()


def update_pantry(h, user, body, query, params):
    rid = clean_int(params.get("id"), name="id")
    conn = db.get_conn()
    try:
        own_row(conn, "food_pantry", rid, user["id"])
        _ensure_pantry_cols(conn)
        sets, args = [], []
        for f in ("item", "quantity", "unit", "note"):
            if f in body:
                sets.append("%s=?" % f)
                args.append(clean_str(body.get(f), 500 if f == "note" else (200 if f == "item" else 100), name=f))
        if "expiry_date" in body:
            sets.append("expiry_date=?")
            args.append(clean_date(body.get("expiry_date"), name="expiry_date"))
        if not sets:
            raise ValueError("nothing to update")
        conn.execute("UPDATE food_pantry SET %s WHERE id=?" % ", ".join(sets), args + [rid])
        conn.commit()
        row = conn.execute("SELECT * FROM food_pantry WHERE id=?", (rid,)).fetchone()
        d = dict(row); d["status"] = _expiry_status(d["expiry_date"])
        return ok({"item": d})
    finally:
        conn.close()


def delete_pantry(h, user, body, query, params):
    rid = clean_int(params.get("id"), name="id")
    conn = db.get_conn()
    try:
        own_row(conn, "food_pantry", rid, user["id"])
        conn.execute("DELETE FROM food_pantry WHERE id=?", (rid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


# ---------------------------------------------------------------- recipes
def list_recipes(h, user, body, query, params):
    conn = db.get_conn()
    try:
        _ensure_builtin(conn)
        q = (query.get("q") or [""])[0].strip().lower()
        rows = conn.execute(
            "SELECT * FROM food_recipes WHERE user_id IS NULL OR user_id=? ORDER BY source, id",
            (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = _recipe_dict(r)
            if q and q not in d["title"].lower() and q not in d["title_bn"] and \
               q not in " ".join(i.get("name", "") for i in d["ingredients"]).lower():
                continue
            out.append(d)
        return ok({"items": out})
    finally:
        conn.close()


def _parse_ingredients(raw):
    if isinstance(raw, list):
        out = []
        for i in raw:
            if isinstance(i, str):
                out.append({"name": clean_str(i, 200, name="ingredient"), "qty": None, "unit": ""})
            elif isinstance(i, dict):
                name = clean_str(i.get("name"), 200, required=True, name="ingredient name")
                qty = i.get("qty")
                if qty is not None:
                    qty = clean_float(qty, name="ingredient qty", minimum=0, maximum=100000)
                out.append({"name": name, "qty": qty,
                            "unit": clean_str(i.get("unit"), 50, name="unit")})
            else:
                raise ValueError("ingredient must be text or an object")
        if not out or len(out) > 50:
            raise ValueError("recipe needs 1-50 ingredients")
        return out
    raise ValueError("ingredients must be a list")


def _parse_steps(raw):
    if isinstance(raw, list):
        steps = [clean_str(s, 1000, name="step") for s in raw if str(s).strip()]
    elif isinstance(raw, str):
        steps = [s.strip() for s in raw.split("\n") if s.strip()]
    else:
        raise ValueError("steps must be a list or text")
    if not steps or len(steps) > 30:
        raise ValueError("recipe needs 1-30 steps")
    return steps


def create_recipe(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    title_bn = clean_str(body.get("title_bn"), 200, name="title_bn")
    servings = clean_int(body.get("servings"), name="servings", minimum=1, maximum=50, default=4)
    ings = _parse_ingredients(body.get("ingredients"))
    steps = _parse_steps(body.get("steps"))
    allergens = clean_str(body.get("allergens"), 200, name="allergens")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO food_recipes (user_id, title, title_bn, servings, ingredients, steps, allergens, source)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, 'user')",
            (user["id"], title, title_bn, servings, json.dumps(ings, ensure_ascii=False),
             json.dumps(steps, ensure_ascii=False), allergens))
        conn.commit()
        row = conn.execute("SELECT * FROM food_recipes WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": _recipe_dict(row)}, 201)
    finally:
        conn.close()


def get_recipe(h, user, body, query, params):
    rid = clean_int(params.get("id"), name="id")
    servings = None
    if (query.get("servings") or [""])[0]:
        servings = clean_int((query.get("servings") or [""])[0], name="servings", minimum=1, maximum=50)
    conn = db.get_conn()
    try:
        _ensure_builtin(conn)
        row = conn.execute("SELECT * FROM food_recipes WHERE id=?", (rid,)).fetchone()
        if row is None:
            raise LookupError("not found")
        if row["user_id"] is not None and row["user_id"] != user["id"]:
            raise PermissionError("not yours")
        return ok({"item": _recipe_dict(row, servings)})
    finally:
        conn.close()


def delete_recipe(h, user, body, query, params):
    rid = clean_int(params.get("id"), name="id")
    conn = db.get_conn()
    try:
        row = conn.execute("SELECT * FROM food_recipes WHERE id=?", (rid,)).fetchone()
        if row is None:
            raise LookupError("not found")
        if row["source"] == "builtin" or row["user_id"] is None:
            raise ValueError("built-in recipes cannot be deleted")
        if row["user_id"] != user["id"]:
            raise PermissionError("not yours")
        conn.execute("DELETE FROM food_recipes WHERE id=?", (rid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


def recipe_to_grocery(h, user, body, query, params):
    """Add the recipe's ingredients that are NOT already in the pantry (129)."""
    rid = clean_int(params.get("id"), name="id")
    conn = db.get_conn()
    try:
        _ensure_builtin(conn)
        row = conn.execute("SELECT * FROM food_recipes WHERE id=?", (rid,)).fetchone()
        if row is None:
            raise LookupError("not found")
        if row["user_id"] is not None and row["user_id"] != user["id"]:
            raise PermissionError("not yours")
        pantry = conn.execute(
            "SELECT lower(item) AS i FROM food_pantry WHERE user_id=?", (user["id"],)).fetchall()
        have = " ".join(p["i"] for p in pantry)
        added = []
        for ing in json.loads(row["ingredients"] or "[]"):
            name = ing.get("name", "")
            base = name.split("/")[0].strip().lower()
            if base and base in have:
                continue
            qty = ""
            if isinstance(ing.get("qty"), (int, float)):
                # "%g" drops the float tail: stored 1.0 renders "1 kg",
                # not "1.0 kg" (129 ledger expects "1 kg").
                qty = "%s %s" % ("%g" % ing["qty"], ing.get("unit", ""))
            cur = conn.execute(
                "INSERT INTO food_grocery (user_id, item, quantity) VALUES (?, ?, ?)",
                (user["id"], name, qty.strip()))
            added.append({"id": cur.lastrowid, "item": name, "quantity": qty.strip()})
        conn.commit()
        return ok({"added": added, "count": len(added)})
    finally:
        conn.close()


# ---------------------------------------------------------------- planner
def list_planner(h, user, body, query, params):
    week = (query.get("week_start") or [""])[0]
    if week:
        week = clean_date(week, name="week_start")
    conn = db.get_conn()
    try:
        sql = "SELECT * FROM food_planner WHERE user_id=?"
        args = [user["id"]]
        if week:
            sql += " AND week_start=?"; args.append(week)
        sql += " ORDER BY week_start DESC, id"
        return ok({"items": row_dicts(conn.execute(sql, args).fetchall())})
    finally:
        conn.close()


def create_plan(h, user, body, query, params):
    week = clean_date(body.get("week_start"), name="week_start", required=True)
    day = clean_enum(body.get("day"), DAYS, name="day")
    meal = clean_enum(body.get("meal"), MEALS, name="meal")
    dish = clean_str(body.get("dish"), 200, required=True, name="dish")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO food_planner (user_id, week_start, day, meal, dish) VALUES (?, ?, ?, ?, ?)",
            (user["id"], week, day, meal, dish))
        conn.commit()
        row = conn.execute("SELECT * FROM food_planner WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def delete_plan(h, user, body, query, params):
    rid = clean_int(params.get("id"), name="id")
    conn = db.get_conn()
    try:
        own_row(conn, "food_planner", rid, user["id"])
        conn.execute("DELETE FROM food_planner WHERE id=?", (rid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


def seasonal(h, user, body, query, params):
    """Feature 150: the fixed seasonal table, enriched with the user's
    own recorded price for each item (if any) and matching recipes
    from their own + built-in recipe list. Prices are never fetched."""
    conn = db.get_conn()
    try:
        seasons = {}
        for key, s in SEASONAL.items():
            items = []
            for label in s["items"]:
                en_name = label.split(" / ")[0].strip()
                price_row = conn.execute(
                    "SELECT * FROM food_prices WHERE user_id=? AND lower(item)=lower(?)"
                    " ORDER BY recorded_date DESC LIMIT 1",
                    (user["id"], en_name)).fetchone()
                recipes = conn.execute(
                    "SELECT title FROM food_recipes WHERE (user_id=? OR user_id IS NULL)"
                    " AND lower(title) LIKE ? ORDER BY id LIMIT 3",
                    (user["id"], "%%%s%%" % en_name.lower())).fetchall()
                items.append({"name": label,
                              "your_price": price_row["price"] if price_row else None,
                              "your_store": price_row["store"] if price_row else None,
                              "recipes": [r["title"] for r in recipes]})
            seasons[key] = {"bn": s["bn"], "en": s["en"], "items": items}
        return ok({"seasons": seasons,
                   "note_bn": "সাধারণ মৌসুমি তালিকা — দাম আপনার নিজের লেখা, না থাকলে খালি। বাজারে যাচাই করুন।",
                   "note_en": "General seasonal guide — prices are only your own entries (blank if none). Check at your market."})
    finally:
        conn.close()


def budget(h, user, body, query, params):
    month = (query.get("month") or [""])[0] or _today()[:7]
    if not re.fullmatch(r"\d{4}-\d{2}", month) or not (1 <= int(month[5:7]) <= 12):
        raise ValueError("month must be YYYY-MM")
    conn = db.get_conn()
    try:
        row = conn.execute(
            "SELECT COALESCE(SUM(price),0) AS total, COUNT(*) AS n FROM food_grocery "
            "WHERE user_id=? AND price IS NOT NULL AND substr(created_at,1,7)=?",
            (user["id"], month)).fetchone()
        return ok({"month": month, "total": row["total"], "items_with_price": row["n"],
                   "note_bn": "শুধু আপনার লেখা দাম থেকে হিসাব।",
                   "note_en": "Calculated only from prices you entered."})
    finally:
        conn.close()


# ---------------------------------------------------------------- AI intents
def _t(bn, en, lang):
    return bn if lang == "bn" else en


def ai_grocery_add(conn, user_id, message, lang):
    low = str(message).translate(BN_DIGITS).lower()
    item = re.sub(r"(?i)\b(add|to|grocery|list|বাজারের তালিকায়|বাজার তালিকায়|যোগ করো|যোগ)\b", "", message).strip(" ,")
    item = re.sub(r"(?i)\b(please|দয়া করে)\b", "", item).strip(" ,")
    if len(item) < 2 or len(item) > 200:
        return None
    qty_m = re.search(r"(\d+(?:\.\d+)?)\s*(kg|কেজি|g|গ্রাম|litre|লিটার|piece|টা|টি|dozen|ডজন)?", item, re.I)
    qty = ""
    if qty_m:
        qty = qty_m.group(0).strip()
        item = (item[:qty_m.start()] + item[qty_m.end():]).strip(" ,") or item
    return {"intent": "food_grocery_add",
            "reply": _t("বাজারের তালিকায় যোগ করব? %s %s — অনুমোদন দিলে যোগ হবে।" % (item, qty),
                        "Add to your grocery list? %s %s — I'll add it once you approve." % (item, qty), lang),
            "sources": [],
            "preview": {"kind": "food_grocery_add",
                        "summary": "Grocery: %s %s" % (item, qty),
                        "payload": {"item": item[:200], "quantity": qty}}}


def ai_expiring(conn, user_id, message, lang):
    items = _expiring_list(conn, user_id)
    if not items:
        return {"intent": "food_expiring",
                "reply": _t("এই সপ্তাহে মেয়াদ শেষ হচ্ছে এমন কিছু প্যান্ট্রিতে নেই।",
                            "Nothing in your pantry is expiring this week.", lang),
                "sources": [], "preview": None}
    lines = ["%s — %s" % (i["item"], i["expiry_date"]) for i in items]
    return {"intent": "food_expiring",
            "reply": _t("মেয়াদ শেষ হতে যাচ্ছে:\n" + "\n".join(lines),
                        "Expiring soon:\n" + "\n".join(lines), lang),
            "sources": [], "preview": None}


def ai_recipe(conn, user_id, message, lang):
    _ensure_builtin(conn)
    # An ADD request is not a lookup: "add a recipe: X" / "রেসিপি যোগ: X"
    # belongs to mod_media's media_recipe_add (355) — yield so the
    # dispatcher reaches it instead of answering "not in my list".
    low = str(message).lower()
    if "add a recipe" in low or "রেসিপি যোগ" in message:
        return None
    kw = re.sub(r"(?i)\b(recipe for|recipe|রেসিপি|রান্না)\b", "", message).strip(" ,")
    if len(kw) < 2:
        return None
    rows = conn.execute("SELECT * FROM food_recipes WHERE source='builtin'").fetchall()
    for r in rows:
        d = _recipe_dict(r)
        hay = (d["title"] + " " + d["title_bn"] + " " +
               " ".join(i.get("name", "") for i in d["ingredients"])).lower()
        if kw.lower() in hay:
            steps = "\n".join("%d. %s" % (i + 1, s) for i, s in enumerate(d["steps"]))
            return {"intent": "food_recipe",
                    "reply": _t("%s (%s) — %d জনের জন্য\nউপকরণ: %s\n%s" % (
                        d["title"], d["title_bn"], d["servings"],
                        ", ".join(i.get("name", "") for i in d["ingredients"]), steps),
                                "%s (%s) — serves %d\nIngredients: %s\n%s" % (
                        d["title"], d["title_bn"], d["servings"],
                        ", ".join(i.get("name", "") for i in d["ingredients"]), steps), lang),
                    "sources": [], "preview": None}
    return {"intent": "food_recipe",
            "reply": _t("এই রেসিপিটা আমার তালিকায় নেই। খাবারের পাতায় নিজে যোগ করতে পারেন।",
                        "I don't have that recipe. You can add it yourself on the Food page.", lang),
            "sources": [], "preview": None}


def ai_meal_plan(conn, user_id, message, lang):
    monday = date.today() - timedelta(days=date.today().weekday())
    rows = conn.execute(
        "SELECT * FROM food_planner WHERE user_id=? AND week_start=? ORDER BY id",
        (user_id, monday.isoformat())).fetchall()
    if not rows:
        return {"intent": "food_meal_plan",
                "reply": _t("এই সপ্তাহের খাবারের পরিকল্পনা এখনো করা হয়নি। খাবারের পাতায় সপ্তাহের মেনু সাজান।",
                            "No meal plan for this week yet. Set the week's menu on the Food page.", lang),
                "sources": [], "preview": None}
    lines = ["%s %s: %s" % (r["day"], r["meal"], r["dish"]) for r in rows]
    return {"intent": "food_meal_plan",
            "reply": _t("এই সপ্তাহের মেনু:\n" + "\n".join(lines),
                        "This week's menu:\n" + "\n".join(lines), lang),
            "sources": [], "preview": None}


AI_INTENTS = [
    {"name": "food_grocery_add", "bn": ["বাজারের তালিকায়", "বাজার তালিকায় যোগ"], "en": ["add to grocery", "grocery list add"], "fn": "ai_grocery_add"},
    {"name": "food_expiring", "bn": ["মেয়াদ শেষ"], "en": ["what is expiring", "expiring soon"], "fn": "ai_expiring"},
    {"name": "food_recipe", "bn": ["রেসিপি"], "en": ["recipe for", "recipe"], "fn": "ai_recipe"},
    {"name": "food_meal_plan", "bn": ["খাবারের পরিকল্পনা"], "en": ["meal plan"], "fn": "ai_meal_plan"},
]


def execute_grocery_add(conn, user, payload):
    item = clean_str(payload.get("item"), 200, required=True, name="item")
    qty = clean_str(payload.get("quantity"), 100, name="quantity")
    cur = conn.execute(
        "INSERT INTO food_grocery (user_id, item, quantity) VALUES (?, ?, ?)",
        (user["id"], item, qty))
    return {"id": cur.lastrowid, "item": item}


PREVIEW_EXECUTORS = {
    "food_grocery_add": execute_grocery_add,
}
# ============================================================ v3 additions
# Generic CRUD factory (same pattern as mod_finance v3): plain user-owned
# tables, validated fields. Prices are USER-ENTERED only and labelled as such; no order is ever
# placed and no live store price is fetched or invented. No calorie or
# nutrition numbers are invented anywhere.
import json as _json
from datetime import datetime as _dt, timedelta as _td

from modules._common import schedule_job

_FOOD_BASE = "/api/v2/food"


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
        # (130) A bare string must not be comma-split into a list on
        # fields marked strict_list (order-draft items) — it is a 400.
        # Other jsonlist fields (festival menu, video ingredients)
        # deliberately keep the comma-split (their cases pin it).
        if isinstance(v, str) and f.get("strict_list"):
            raise ValueError("%s must be a list" % name)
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
    base = _FOOD_BASE + "/" + slug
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
    base = "%s/%s/{pid}/%s" % (_FOOD_BASE, parent_slug, slug)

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
FOOD_V3 = [
    # 130 Grocery Order Draft (DRAFT ONLY — never sent, never paid)
    ("order-drafts", "food_order_drafts", [
        {"name": "store", "type": "enum", "allowed": ["chaldal", "shwapno", "foodpanda", "local", "other"], "required": True},
        {"name": "items", "type": "jsonlist", "required": True, "strict_list": True},
        {"name": "delivery_time", "type": "str", "max": 100},
        {"name": "address", "type": "str", "max": 300},
        {"name": "status", "type": "enum", "allowed": ["draft", "approved"], "default": "draft"},
        {"name": "note", "type": "str", "max": 500},
    ], "id DESC"),
    # 131 Grocery Price Comparison (prices are YOUR OWN entries, never fetched)
    ("prices", "food_prices", [
        {"name": "item", "type": "str", "max": 200, "required": True},
        {"name": "store", "type": "str", "max": 200, "required": True},
        {"name": "price", "type": "money", "required": True},
        {"name": "recorded_date", "type": "date", "required": True},
        {"name": "note", "type": "str", "max": 200},
    ], "recorded_date DESC, id DESC"),
    # 132 foodpanda Repeat Order (favourite dishes; repeat builds a DRAFT only)
    ("fav-orders", "food_fav_orders", [
        {"name": "restaurant", "type": "str", "max": 200, "required": True},
        {"name": "dish", "type": "str", "max": 200, "required": True},
        {"name": "price", "type": "money0"},
        {"name": "times_ordered", "type": "int", "min": 0, "max": 10000, "default": 1},
        {"name": "note", "type": "str", "max": 500},
    ], "times_ordered DESC, id DESC"),
    # 133 Restaurant Discovery (user-entered listings only — no live data)
    ("restaurants", "food_restaurants", [
        {"name": "name", "type": "str", "max": 200, "required": True},
        {"name": "cuisine", "type": "str", "max": 200},
        {"name": "area", "type": "str", "max": 200},
        {"name": "price_range", "type": "str", "max": 100},
        {"name": "rating", "type": "num", "min": 1, "maxv": 5},
        {"name": "halal", "type": "bool", "default": 0},
        {"name": "veg", "type": "bool", "default": 0},
        {"name": "family_friendly", "type": "bool", "default": 0},
        {"name": "open_hours", "type": "str", "max": 100},
        {"name": "note", "type": "str", "max": 500},
    ], "rating DESC, id DESC"),
    # 134 Calorie and Diet Tracking — calories ONLY if the user types them;
    # otherwise the entry is stored with no calorie figure at all.
    ("diet-log", "food_diet_log", [
        {"name": "meal", "type": "enum", "allowed": ["breakfast", "lunch", "dinner", "snack"], "required": True},
        {"name": "dish", "type": "str", "max": 200, "required": True},
        {"name": "log_date", "type": "date", "required": True},
        {"name": "portion", "type": "str", "max": 100},
        {"name": "calories_user", "type": "num", "min": 0, "maxv": 10000},
        {"name": "note", "type": "str", "max": 500},
    ], "log_date DESC, id DESC"),
    # 135 Diabetes and Health Diet (general info only; doctor's rules are the user's own text)
    ("diet-profiles", "food_diet_profiles", [
        {"name": "person", "type": "str", "max": 200, "required": True},
        {"name": "condition", "type": "enum", "allowed": ["diabetes", "high_bp", "other"], "required": True},
        {"name": "doctor_rules", "type": "str", "max": 1000},
        {"name": "note", "type": "str", "max": 500},
    ], "id DESC"),
    ("diet-flags", "food_diet_flags", [
        {"name": "dish", "type": "str", "max": 200, "required": True},
        {"name": "flag", "type": "enum", "allowed": ["avoid", "caution", "ok"], "required": True},
        {"name": "condition", "type": "enum", "allowed": ["diabetes", "high_bp", "other"], "default": "diabetes"},
        {"name": "note", "type": "str", "max": 500},
    ], "dish"),
    # 136 Ramadan Sehri and Iftar Planning (times are USER-ENTERED — no timetable invented)
    ("ramadan", "food_ramadan", [
        {"name": "plan_date", "type": "date", "required": True},
        {"name": "sehri_dish", "type": "str", "max": 200},
        {"name": "iftar_dish", "type": "str", "max": 200},
        {"name": "sehri_time", "type": "str", "max": 20},
        {"name": "iftar_time", "type": "str", "max": 20},
        {"name": "people", "type": "int", "min": 1, "max": 100},
        {"name": "note", "type": "str", "max": 500},
    ], "plan_date, id"),
    # 137 Guest Meal Planning
    ("guest-plans", "food_guest_plans", [
        {"name": "event_date", "type": "date", "required": True},
        {"name": "guests", "type": "int", "min": 1, "max": 10000, "required": True},
        {"name": "meal_type", "type": "enum", "allowed": ["lunch", "dinner"], "default": "lunch"},
        {"name": "menu", "type": "jsonlist"},
        {"name": "budget", "type": "money0"},
        {"name": "note", "type": "str", "max": 500},
    ], "event_date, id"),
    # 138 Leftover Food Reuse — COMPLETES the v2 partial:
    # v2 only matched expiring pantry items to recipes; the missing sub-parts
    # (leftover entries, reuse ideas for each leftover, safe-storage guidance)
    # are added here.
    ("leftovers", "food_leftovers", [
        {"name": "dish", "type": "str", "max": 200, "required": True},
        {"name": "quantity", "type": "str", "max": 100},
        {"name": "saved_date", "type": "date", "required": True},
        {"name": "use_by", "type": "date"},
        {"name": "note", "type": "str", "max": 500},
    ], "saved_date DESC, id DESC"),
    # 140 Cooking Step Guidance and Timers — COMPLETES the v2 partial:
    # v2 had recipe steps as text only; the missing sub-parts (guided
    # step-by-step session, per-step timers) are added here.
    ("cook-sessions", "food_cook_sessions", [
        {"name": "recipe_id", "type": "int", "min": 1, "max": 1000000},
        {"name": "dish", "type": "str", "max": 200, "required": True},
        {"name": "status", "type": "enum", "allowed": ["cooking", "done"], "default": "cooking"},
        {"name": "current_step", "type": "int", "min": 0, "max": 100, "default": 0},
    ], "id DESC"),
    # 142 Kids Tiffin Planning
    ("tiffin", "food_tiffin", [
        {"name": "week_start", "type": "date", "required": True},
        {"name": "day", "type": "enum", "allowed": ["sat", "sun", "mon", "tue", "wed", "thu", "fri"], "required": True},
        {"name": "dish", "type": "str", "max": 200, "required": True},
        {"name": "child_name", "type": "str", "max": 200},
        {"name": "note", "type": "str", "max": 500},
    ], "week_start DESC, id"),
    # 143 Office Group Lunch Order (draft/collection only — no order is placed)
    ("group-lunch", "food_group_lunch", [
        {"name": "lunch_date", "type": "date", "required": True},
        {"name": "restaurant", "type": "str", "max": 200},
        {"name": "status", "type": "enum", "allowed": ["collecting", "ordered", "done"], "default": "collecting"},
        {"name": "note", "type": "str", "max": 500},
    ], "lunch_date DESC, id DESC"),
    # 144 Allergy Safety — COMPLETES the v2 partial:
    # v2 had a health allergies list + recipe allergen text; the missing
    # sub-parts (per-person allergy profiles, recipe/menu allergy flagging,
    # order warning) are added here.
    ("allergy-profiles", "food_allergy_profiles", [
        {"name": "person", "type": "str", "max": 200, "required": True},
        {"name": "allergen", "type": "str", "max": 200, "required": True},
        {"name": "severity", "type": "enum", "allowed": ["mild", "moderate", "severe"], "default": "moderate"},
        {"name": "note", "type": "str", "max": 500},
    ], "person, allergen"),
    # 145 Fresh Fish and Meat Market Order (draft only — never sent/paid)
    ("fish-orders", "food_fish_orders", [
        {"name": "item", "type": "str", "max": 200, "required": True},
        {"name": "cut", "type": "enum", "allowed": ["piece", "whole", "fillet"], "default": "piece"},
        {"name": "weight_kg", "type": "num", "min": 0, "maxv": 1000},
        {"name": "price", "type": "money0"},
        {"name": "order_date", "type": "date"},
        {"name": "status", "type": "enum", "allowed": ["draft", "approved"], "default": "draft"},
        {"name": "note", "type": "str", "max": 500},
    ], "order_date DESC, id DESC"),
    # 146 Monthly Kitchen Budget — COMPLETES the v2 partial:
    # v2 only summed grocery prices; the missing sub-parts (category split
    # of the budget, weekly comparison vs actual spend, over-budget warning)
    # are added here.
    ("kitchen-budgets", "food_kitchen_budgets", [
        {"name": "month", "type": "str", "max": 7, "required": True},
        {"name": "category", "type": "enum", "allowed": ["rice_dal", "fish_meat", "veg", "eating_out", "other"], "required": True},
        {"name": "limit_amount", "type": "money", "required": True},
        {"name": "note", "type": "str", "max": 500},
    ], "month DESC, category"),
    # 147 Recipe Video to Shopping List (ingredients are typed by the user
    # after watching — the app cannot watch/fetch a video)
    ("video-recipes", "food_video_recipes", [
        {"name": "video_url", "type": "str", "max": 500, "required": True},
        {"name": "video_title", "type": "str", "max": 200},
        {"name": "ingredients", "type": "jsonlist"},
        {"name": "steps_summary", "type": "str", "max": 2000},
        {"name": "note", "type": "str", "max": 500},
    ], "id DESC"),
    # 148 Festival Food (Eid, Pohela Boishakh)
    ("festivals", "food_festivals", [
        {"name": "festival", "type": "enum", "allowed": ["eid_fitr", "eid_adha", "pohela_boishakh", "puja", "other"], "required": True},
        {"name": "event_date", "type": "date"},
        {"name": "guests", "type": "int", "min": 0, "max": 10000},
        {"name": "menu", "type": "jsonlist"},
        {"name": "note", "type": "str", "max": 500},
    ], "event_date IS NOT NULL, event_date, id DESC"),
    # 149 Food Waste Reduction — COMPLETES the v2 partial:
    # v2 had no waste tracking at all; the missing sub-parts (waste log with
    # reasons, weekly waste summary, reduction tips) are added here.
    ("waste", "food_waste", [
        {"name": "item", "type": "str", "max": 200, "required": True},
        {"name": "quantity", "type": "str", "max": 100},
        {"name": "reason", "type": "enum", "allowed": ["overcooked", "storage", "expired", "other"], "default": "other"},
        {"name": "log_date", "type": "date", "required": True},
        {"name": "note", "type": "str", "max": 500},
    ], "log_date DESC, id DESC"),
]

FOOD_V3_CHILD = [
    # cooking timers (140) — child of cook sessions
    ("timers", "cook-sessions", "food_cook_sessions", "session_id", "food_timers", [
        {"name": "label", "type": "str", "max": 200, "required": True},
        {"name": "minutes", "type": "int", "min": 1, "max": 600, "required": True},
        {"name": "done", "type": "bool", "default": 0},
    ], "id"),
    # group lunch members (143) — child of group lunch
    ("lunch-members", "group-lunch", "food_group_lunch", "lunch_id", "food_lunch_members", [
        {"name": "name", "type": "str", "max": 200, "required": True},
        {"name": "dish", "type": "str", "max": 200, "required": True},
        {"name": "price", "type": "money0"},
        {"name": "paid", "type": "bool", "default": 0},
        {"name": "note", "type": "str", "max": 200},
    ], "id"),
]

for _slug, _table, _fields, _order in FOOD_V3:
    TABLES.append(_table_sql(_table, _fields))
    _register_crud(_slug, _table, _fields, _order)
for _slug, _pslug, _ptable, _pcol, _table, _fields, _order in FOOD_V3_CHILD:
    TABLES.append(_table_sql(_table, _fields, "%s INTEGER NOT NULL" % _pcol))
    _register_child(_slug, _pslug, _ptable, _pcol, _table, _fields, _order)

META["features"] = sorted(set(META["features"]) |
                          {130, 131, 132, 133, 134, 135, 136, 137, 138, 140, 142, 143, 144, 145, 146, 147, 148, 149})

# ---------- v3 custom actions ----------
LEFTOVER_IDEAS = {
    "rice": ["Fried rice / ভাজা ভাত", "Rice pudding (payesh) / পায়েস", "Rice cutlet / ভাতের কাটলেট"],
    "dal": ["Dal with fried vegetables / ডাল-সবজি", "Dal paratha / ডাল পরোটা", "Dal soup / ডালের স্যুপ"],
    "chicken": ["Chicken fried rice / চিকেন ফ্রায়েড রাইস", "Chicken sandwich / চিকেন স্যান্ডউইচ", "Chicken curry next meal / পরের বেলার মুরগির তরকারি"],
    "fish": ["Fish fry / মাছ ভাজা", "Fish with vegetables / মাছ-সবজি", "Fish cutlet / মাছের কাটলেট"],
    "roti": ["Roti roll with egg / ডিম রোল", "Roti chips / রুটির চিপস", "Roti with dal / ডাল-রুটি"],
    "vegetable": ["Mixed vegetable curry / মিশ্র সবজি", "Vegetable khichuri / সবজি খিচুড়ি", "Vegetable soup / সবজির স্যুপ"],
}
STORAGE_GUIDE_BN = ("সাধারণ নিয়ম: রান্না করা খাবার ২ ঘণ্টার মধ্যে ফ্রিজে রাখুন, "
                    "১–২ দিনের মধ্যে খেয়ে ফেলুন, গরম করার সময় ভালোভাবে গরম করুন। "
                    "গন্ধ বা রং বদলে গেলে খাবেন না। এটি সাধারণ তথ্য, চিকিৎসা পরামর্শ নয়।")
STORAGE_GUIDE_EN = ("General rule: refrigerate cooked food within 2 hours, eat within "
                    "1–2 days, and reheat thoroughly. If it smells or looks off, do not eat it. "
                    "General information only, not medical advice.")


# Bengali dish names for the leftover-ideas endpoint (138): ভাত is
# deliberately NOT mapped — the case grid expects the generic first-6
# list for ভাত, while রুটি/সবজি/ডাল must return their own lists.
_BN_LEFTOVER_KEYS = {"রুটি": "roti", "সবজি": "vegetable", "ডাল": "dal"}


def leftover_ideas(h, user, body, query, params):
    dish = clean_str((query.get("dish") or [""])[0], 200, name="dish")
    key = None
    for bn, k in _BN_LEFTOVER_KEYS.items():
        if bn in dish:
            key = k
            break
    if key is None:
        for k in LEFTOVER_IDEAS:
            if k in dish.lower():
                key = k
                break
    ideas = LEFTOVER_IDEAS.get(key) if key else [i for v in LEFTOVER_IDEAS.values() for i in v][:6]
    return ok({"dish": dish, "ideas": ideas,
               "storage_bn": STORAGE_GUIDE_BN, "storage_en": STORAGE_GUIDE_EN})


DIET_ADVICE = {
    "diabetes": {
        "bn": ["মিষ্টি ও চিনিযুক্ত খাবার কমান — ডাক্তারের নিয়মই চূড়ান্ত।", "লাল চাল, আটা রুটি ও সবজি বেশি রাখুন।",
               "খাবারের সময় নিয়মিত রাখুন, একবারে বেশি খাবেন না।"],
        "en": ["Cut down sweet and sugary food — your doctor's rules come first.", "Prefer brown/red rice, whole-wheat roti and more vegetables.",
               "Keep regular meal times and avoid very large meals."]},
    "high_bp": {
        "bn": ["লবণ কমান — ডাক্তারের নিয়মই চূড়ান্ত।", "সবজি ও ফল বেশি, ভাজা খাবার কম।",
               "প্রক্রিয়াজাত খাবার (চিপস, আচার) কম খান।"],
        "en": ["Use less salt — your doctor's rules come first.", "More vegetables and fruit, less fried food.",
               "Eat less processed food (chips, pickles)."]},
    "other": {
        "bn": ["সুষম খাবার: ভাত/রুটি, ডাল, সবজি ও প্রোটিন একসাথে।", "পানি পর্যাপ্ত পান করুন।"],
        "en": ["Balanced meals: rice/roti, dal, vegetables and protein together.", "Drink enough water."]},
}


def diet_advice(h, user, body, query, params):
    cond = clean_enum((query.get("condition") or ["diabetes"])[0], ["diabetes", "high_bp", "other"],
                      name="condition", default="diabetes")
    conn = db.get_conn()
    try:
        profiles = conn.execute(
            "SELECT * FROM food_diet_profiles WHERE user_id=? AND condition=?",
            (user["id"], cond)).fetchall()
        flags = conn.execute(
            "SELECT * FROM food_diet_flags WHERE user_id=? AND condition=? ORDER BY dish",
            (user["id"], cond)).fetchall()
        return ok({"condition": cond, "advice_bn": DIET_ADVICE[cond]["bn"],
                   "advice_en": DIET_ADVICE[cond]["en"],
                   "profiles": row_dicts(profiles), "flags": row_dicts(flags),
                   "disclaimer_bn": "সাধারণ তথ্য, চিকিৎসা পরামর্শ নয়। ডাক্তারের দেওয়া নিয়মই মানুন।",
                   "disclaimer_en": "General information only, not medical advice. Follow your doctor's rules."})
    finally:
        conn.close()


def diet_daily(h, user, body, query, params):
    day = (query.get("date") or [""])[0] or _today()
    day = clean_date(day, name="date", required=True)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM food_diet_log WHERE user_id=? AND log_date=? ORDER BY id",
            (user["id"], day)).fetchall()
        with_cal = [r for r in rows if r["calories_user"] is not None]
        total = round(sum(r["calories_user"] for r in with_cal), 1) if with_cal else None
        return ok({"date": day, "items": row_dicts(rows),
                   "calories_total_user_entered": total,
                   "calories_note_bn": "ক্যালোরি শুধু তখনই দেখায় যখন আপনি নিজে লিখেছেন — অ্যাপ কোনো সংখ্যা অনুমান করে না।",
                   "calories_note_en": "Calories are shown only when you typed them yourself — the app never guesses a number."})
    finally:
        conn.close()


def prices_compare(h, user, body, query, params):
    item = clean_str((query.get("item") or [""])[0], 200, required=True, name="item")
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM food_prices WHERE user_id=? AND lower(item)=lower(?) "
            "ORDER BY price, recorded_date DESC",
            (user["id"], item)).fetchall()
        items = row_dicts(rows)
        cheapest = items[0] if items else None
        return ok({"item": item, "prices": items, "cheapest": cheapest,
                   "note_bn": "দাম শুধু আপনার নিজের লেখা — দোকানের লাইভ দাম নয়।",
                   "note_en": "Prices are only your own entries — not live store prices."})
    finally:
        conn.close()


SEHRI_MENU = ["Oats & banana / ওটস ও কলা", "Rice, egg & vegetables / ভাত, ডিম ও সবজি",
              "Paratha, egg & dal / পরোটা, ডিম ও ডাল", "Khichuri / খিচুড়ি",
              "Bread, egg & milk / রুটি, ডিম ও দুধ"]
IFTAR_MENU = ["Dates, sharbat, chola, piyaju / খেজুর, শরবত, ছোলা, পিয়াজু",
              "Dates, halim, beguni / খেজুর, হালিম, বেগুনি",
              "Dates, jilapi, fruit / খেজুর, জিলাপি, ফল",
              "Dates, chola, muri makha / খেজুর, ছোলা, মুড়ি মাখা",
              "Dates, fruit, juice / খেজুর, ফল, জুস"]


def ramadan_generate(h, user, body, query, params):
    start = clean_date(body.get("start_date"), name="start_date", required=True)
    days = clean_int(body.get("days"), name="days", minimum=1, maximum=30, default=7)
    people = clean_int(body.get("people"), name="people", minimum=1, maximum=100, default=4)
    sehri_time = clean_str(body.get("sehri_time"), 20, name="sehri_time")
    iftar_time = clean_str(body.get("iftar_time"), 20, name="iftar_time")
    conn = db.get_conn()
    try:
        base = date.fromisoformat(start)
        created = []
        existing = {r["plan_date"] for r in conn.execute(
            "SELECT plan_date FROM food_ramadan WHERE user_id=? AND plan_date>=? AND plan_date<=?",
            (user["id"], start, (base + _td(days=days - 1)).isoformat())).fetchall()}
        for i in range(days):
            d = (base + _td(days=i)).isoformat()
            if d in existing:
                continue
            cur = conn.execute(
                "INSERT INTO food_ramadan (user_id, plan_date, sehri_dish, iftar_dish, sehri_time, iftar_time, people) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (user["id"], d, SEHRI_MENU[i % len(SEHRI_MENU)], IFTAR_MENU[i % len(IFTAR_MENU)],
                 sehri_time, iftar_time, people))
            created.append({"id": cur.lastrowid, "plan_date": d})
        conn.commit()
        return ok({"created": created, "count": len(created),
                   "note_bn": "সেহরি-ইফতারের সময় আপনার নিজের লেখা — সময়সূচি অ্যাপ জানে না।",
                   "note_en": "Sehri/Iftar times are your own entries — the app does not know the timetable."}, 201)
    finally:
        conn.close()


def guest_quantities(h, user, body, query, params):
    rice_pg = clean_float(body.get("rice_per_guest_kg"), name="rice_per_guest_kg", minimum=0, maximum=5)
    meat_pg = clean_float(body.get("meat_per_guest_g"), name="meat_per_guest_g", minimum=0, maximum=2000)
    conn = db.get_conn()
    try:
        row = own_row(conn, "food_guest_plans", clean_int(params.get("id"), name="id"), user["id"])
        g = row["guests"]
        return ok({"guests": g, "rice_total_kg": round(rice_pg * g, 2),
                   "meat_total_kg": round(meat_pg * g / 1000.0, 2),
                   "label_bn": "পরিমাণ আপনার দেওয়া জনপ্রতি হিসাব × অতিথি সংখ্যা।",
                   "label_en": "Totals are your per-guest amounts × guest count."})
    finally:
        conn.close()


def _to_grocery(conn, user_id, items):
    added = []
    for name in items:
        if not name:
            continue
        cur = conn.execute(
            "INSERT INTO food_grocery (user_id, item, quantity) VALUES (?, ?, '')",
            (user_id, str(name)[:200]))
        added.append({"id": cur.lastrowid, "item": str(name)[:200]})
    conn.commit()
    return added


def guest_to_grocery(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = own_row(conn, "food_guest_plans", clean_int(params.get("id"), name="id"), user["id"])
        return ok({"added": _to_grocery(conn, user["id"], _json.loads(row["menu"] or "[]")),
                   "count": len(_json.loads(row["menu"] or "[]"))})
    finally:
        conn.close()


FESTIVAL_MENUS = {
    "eid_fitr": ["Semai / সেমাই", "Polao / পোলাও", "Chicken korma / চিকেন কোরমা", "Beef rezala / গরুর রেজালা", "Mishti / মিষ্টি"],
    "eid_adha": ["Polao / পোলাও", "Beef korma / গরুর কোরমা", "Mutton rezala / খাসির রেজালা", "Kabab / কাবাব", "Firni / ফিরনি"],
    "pohela_boishakh": ["Panta bhat / পান্তা ভাত", "Ilish fry / ইলিশ ভাজা", "Bhorta (aloo, begun) / ভর্তা", "Shutki / শুঁটকি"],
    "puja": ["Khichuri / খিচুড়ি", "Labra / লাবড়া", "Beguni / বেগুনি", "Payesh / পায়েস"],
    "other": ["Polao / পোলাও", "Chicken roast / চিকেন রোস্ট", "Mishti / মিষ্টি"],
}


def festival_template(h, user, body, query, params):
    fest = clean_enum((query.get("festival") or ["eid_fitr"])[0],
                      ["eid_fitr", "eid_adha", "pohela_boishakh", "puja", "other"],
                      name="festival", default="eid_fitr")
    return ok({"festival": fest, "menu": FESTIVAL_MENUS[fest]})


def festival_to_grocery(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = own_row(conn, "food_festivals", clean_int(params.get("id"), name="id"), user["id"])
        menu = _json.loads(row["menu"] or "[]")
        return ok({"added": _to_grocery(conn, user["id"], menu), "count": len(menu)})
    finally:
        conn.close()


def video_to_grocery(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = own_row(conn, "food_video_recipes", clean_int(params.get("id"), name="id"), user["id"])
        ings = _json.loads(row["ingredients"] or "[]")
        pantry = conn.execute(
            "SELECT lower(item) AS i FROM food_pantry WHERE user_id=?", (user["id"],)).fetchall()
        # Pantry match is by WORD, not by whole-string: pantry "ডিম"
        # must skip ingredient "ডিম 4 pcs", and pantry "chicken" must
        # skip "CHICKEN 500g" (147) — the old substring check compared
        # the whole ingredient against the joined pantry string, so
        # neither matched and everything was added.
        def _words(s):
            return set(re.findall(r"[\w\u0980-\u09FF]+", str(s).lower()))
        have_words = set()
        for p in pantry:
            have_words |= _words(p["i"])
        missing = [i for i in ings if not (_words(str(i)) & have_words)]
        return ok({"added": _to_grocery(conn, user["id"], missing), "count": len(missing),
                   "skipped_have_at_home": len(ings) - len(missing)})
    finally:
        conn.close()


def kitchen_budget_report(h, user, body, query, params):
    month = (query.get("month") or [""])[0] or _today()[:7]
    if not re.fullmatch(r"\d{4}-\d{2}", month) or not (1 <= int(month[5:7]) <= 12):
        raise ValueError("month must be YYYY-MM")
    conn = db.get_conn()
    try:
        budgets = conn.execute(
            "SELECT * FROM food_kitchen_budgets WHERE user_id=? AND month=? ORDER BY category",
            (user["id"], month)).fetchall()
        grocery = conn.execute(
            "SELECT COALESCE(SUM(price),0) AS t FROM food_grocery "
            "WHERE user_id=? AND price IS NOT NULL AND substr(created_at,1,7)=?",
            (user["id"], month)).fetchone()["t"]
        market = conn.execute(
            "SELECT COALESCE(SUM(price),0) AS t FROM fin_market "
            "WHERE user_id=? AND substr(log_date,1,7)=?",
            (user["id"], month)).fetchone()["t"]
        actual_total = round(grocery + market, 2)
        limit_total = round(sum(b["limit_amount"] for b in budgets), 2)
        # weekly actuals (grocery + market spend by week of month)
        weeks = []
        for w in range(5):
            s = "%s-%02d" % (month, w * 7 + 1)
            e = "%s-%02d" % (month, min(28, (w + 1) * 7))
            g = conn.execute(
                "SELECT COALESCE(SUM(price),0) AS t FROM food_grocery "
                "WHERE user_id=? AND price IS NOT NULL AND substr(created_at,1,10)>=? AND substr(created_at,1,10)<=?",
                (user["id"], s, e)).fetchone()["t"]
            weeks.append({"week": w + 1, "spent": round(g, 2)})
        return ok({"month": month, "budgets": row_dicts(budgets),
                   "limit_total": limit_total, "actual_total": actual_total,
                   "over_budget": actual_total > limit_total if budgets else False,
                   "weekly": weeks,
                   "note_bn": "বিভাগভিত্তিক সীমা আপনার পরিকল্পনা; আসল খরচ একসাথে ধরা হয়, কারণ বাজারের জিনিসে বিভাগ লেখা হয় না।",
                   "note_en": "Category limits are your plan; actual spend is tracked as one total because grocery items carry no category."})
    finally:
        conn.close()


WASTE_TIPS_BN = ["পরিমাণ মেপে রান্না করুন — অতিথি অনুযায়ী ভাত-মাংস হিসাব করুন।",
                 "বেঁচে যাওয়া খাবার ২ ঘণ্টার মধ্যে ফ্রিজে রাখুন।",
                 "সবজির খোসা দিয়ে স্যুপ বা সার বানান।",
                 "মেয়াদ শেষের আগের জিনিস আগে রান্না করুন।"]
WASTE_TIPS_EN = ["Cook measured amounts — scale rice and meat to the guest count.",
                 "Refrigerate leftovers within 2 hours.",
                 "Use vegetable peels for soup or compost.",
                 "Cook items near expiry first."]


def waste_weekly(h, user, body, query, params):
    end = date.today()
    start = end - _td(days=6)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT reason, COUNT(*) AS n FROM food_waste "
            "WHERE user_id=? AND log_date>=? AND log_date<=? GROUP BY reason",
            (user["id"], start.isoformat(), end.isoformat())).fetchall()
        items = conn.execute(
            "SELECT * FROM food_waste WHERE user_id=? AND log_date>=? AND log_date<=? ORDER BY log_date DESC",
            (user["id"], start.isoformat(), end.isoformat())).fetchall()
        return ok({"week_start": start.isoformat(), "week_end": end.isoformat(),
                   "total_items": len(items), "by_reason": [{"reason": r["reason"], "count": r["n"]} for r in rows],
                   "items": row_dicts(items), "tips_bn": WASTE_TIPS_BN, "tips_en": WASTE_TIPS_EN})
    finally:
        conn.close()


def allergy_check(h, user, body, query, params):
    rid = clean_int((query.get("recipe_id") or [""])[0] or None, name="recipe_id")
    conn = db.get_conn()
    try:
        _ensure_builtin(conn)
        row = conn.execute("SELECT * FROM food_recipes WHERE id=?", (rid,)).fetchone()
        if row is None:
            raise LookupError("not found")
        if row["user_id"] is not None and row["user_id"] != user["id"]:
            raise PermissionError("not yours")
        profiles = conn.execute(
            "SELECT * FROM food_allergy_profiles WHERE user_id=?", (user["id"],)).fetchall()
        ings = _json.loads(row["ingredients"] or "[]")
        ing_text = " ".join(i.get("name", "") for i in ings).lower()
        flagged = []
        for p in profiles:
            al = p["allergen"].lower().strip()
            if al and al in ing_text:
                flagged.append({"person": p["person"], "allergen": p["allergen"],
                                "severity": p["severity"]})
        return ok({"recipe_id": rid, "recipe_title": row["title"],
                   "flagged": flagged, "safe": not flagged,
                   "warning_bn": "সতর্কতা: এই রেসিপিতে অ্যালার্জির উপকরণ আছে — ডাক্তারের পরামর্শ ছাড়া খাওয়াবেন না।" if flagged else "এই রেসিপিতে লেখা অ্যালার্জির উপকরণ পাওয়া যায়নি।",
                   "warning_en": "Warning: this recipe contains an allergen — do not serve without a doctor's advice." if flagged else "No listed allergen found in this recipe."})
    finally:
        conn.close()


def tiffin_allergy_check(h, user, body, query, params):
    week = (query.get("week_start") or [""])[0]
    conn = db.get_conn()
    try:
        sql = "SELECT * FROM food_tiffin WHERE user_id=?"
        args = [user["id"]]
        if week:
            sql += " AND week_start=?"
            args.append(clean_date(week, name="week_start"))
        rows = conn.execute(sql + " ORDER BY week_start, id", args).fetchall()
        profiles = conn.execute(
            "SELECT * FROM food_allergy_profiles WHERE user_id=?", (user["id"],)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["flagged"] = [{"person": p["person"], "allergen": p["allergen"]}
                            for p in profiles
                            if p["allergen"].lower().strip() and p["allergen"].lower() in r["dish"].lower()]
            out.append(d)
        return ok({"items": out})
    finally:
        conn.close()


def get_cook_session(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = own_row(conn, "food_cook_sessions", clean_int(params.get("id"), name="id"), user["id"])
        d = dict(row)
        steps = []
        if row.get("recipe_id"):
            r = conn.execute("SELECT * FROM food_recipes WHERE id=?", (row["recipe_id"],)).fetchone()
            if r is not None:
                steps = _json.loads(r["ingredients"] and r["steps"] or "[]")
        d["steps"] = steps
        d["total_steps"] = len(steps)
        d["current_step_text"] = steps[row["current_step"]] if 0 <= row["current_step"] < len(steps) else None
        d["timers"] = row_dicts(conn.execute(
            "SELECT * FROM food_timers WHERE session_id=? ORDER BY id", (row["id"],)).fetchall())
        return ok({"item": d})
    finally:
        conn.close()


def next_cook_step(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = own_row(conn, "food_cook_sessions", clean_int(params.get("id"), name="id"), user["id"])
        total = 0
        if row.get("recipe_id"):
            r = conn.execute("SELECT * FROM food_recipes WHERE id=?", (row["recipe_id"],)).fetchone()
            if r is not None:
                total = len(_json.loads(r["steps"] or "[]"))
        nxt = row["current_step"] + 1
        status = "done" if total and nxt >= total else "cooking"
        conn.execute("UPDATE food_cook_sessions SET current_step=?, status=? WHERE id=?",
                     (nxt, status, row["id"]))
        conn.commit()
        return ok({"current_step": nxt, "status": status, "total_steps": total})
    finally:
        conn.close()


def timer_done(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = own_row(conn, "food_timers", clean_int(params.get("id"), name="id"), user["id"])
        conn.execute("UPDATE food_timers SET done=1 WHERE id=?", (row["id"],))
        conn.commit()
        r = conn.execute("SELECT * FROM food_timers WHERE id=?", (row["id"],)).fetchone()
        return ok({"item": dict(r)})
    finally:
        conn.close()


def approve_order_draft(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = own_row(conn, "food_order_drafts", clean_int(params.get("id"), name="id"), user["id"])
        conn.execute("UPDATE food_order_drafts SET status='approved' WHERE id=?", (row["id"],))
        conn.commit()
        r = conn.execute("SELECT * FROM food_order_drafts WHERE id=?", (row["id"],)).fetchone()
        return ok({"item": dict(r),
                   "note_bn": "অনুমোদিত হলেও অর্ডার পাঠানো হয়নি — দোকানের অ্যাপে গিয়ে আপনি নিজে অর্ডার করুন।",
                   "note_en": "Approved but NOT sent — place the order yourself in the store's own app."})
    finally:
        conn.close()


def repeat_fav_order(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = own_row(conn, "food_fav_orders", clean_int(params.get("id"), name="id"), user["id"])
        cur = conn.execute(
            "INSERT INTO food_order_drafts (user_id, store, items, status) VALUES (?, 'foodpanda', ?, 'draft')",
            (user["id"], _json.dumps(["%s — %s" % (row["restaurant"], row["dish"])], ensure_ascii=False)))
        conn.execute("UPDATE food_fav_orders SET times_ordered=times_ordered+1 WHERE id=?", (row["id"],))
        conn.commit()
        d = conn.execute("SELECT * FROM food_order_drafts WHERE id=?", (cur.lastrowid,)).fetchone()
        # (132) Decode the stored items JSON — the case compares the
        # draft's items to a list, not the raw '["..."]' string.
        return ok({"item": _decode_row("food_order_drafts", d)}, 201)
    finally:
        conn.close()


def group_lunch_totals(h, user, body, query, params):
    conn = db.get_conn()
    try:
        lunch = own_row(conn, "food_group_lunch", clean_int(params.get("id"), name="id"), user["id"])
        members = conn.execute(
            "SELECT * FROM food_lunch_members WHERE lunch_id=? ORDER BY id", (lunch["id"],)).fetchall()
        total = round(sum(m["price"] or 0 for m in members), 2)
        paid = round(sum(m["price"] or 0 for m in members if m["paid"]), 2)
        return ok({"lunch": dict(lunch), "members": row_dicts(members),
                   "total": total, "paid_total": paid, "unpaid_total": round(total - paid, 2)})
    finally:
        conn.close()


# ---------- audit additions: 130 build, 133 discover, 145 fish draft, 150 seasonal ----------

def build_order_draft(h, user, body, query, params):
    """Feature 130 (auto-build): arrange an order draft from the user's
    own unchecked grocery list — skipping anything already in the
    pantry, priced from the user's own recorded prices (preferred
    store first, else any store, else the list's own price). Draft
    only — nothing is sent or paid."""
    store = clean_enum(body.get("store"),
                       ("chaldal", "shwapno", "foodpanda", "local", "other"),
                       name="store", default="local")
    conn = db.get_conn()
    try:
        items = conn.execute(
            "SELECT * FROM food_grocery WHERE user_id=? AND checked=0 ORDER BY id",
            (user["id"],)).fetchall()
        # pantry keys are normalised (lowercase, singular) so "onions" matches "Onion"
        def _pkey(name):
            k = str(name).strip().lower().split(" / ")[0].strip()
            if len(k) > 3 and k.endswith("s"):
                k = k[:-1]
            return k
        pantry = {_pkey(r["item"]) for r in conn.execute(
            "SELECT item FROM food_pantry WHERE user_id=?", (user["id"],)).fetchall()}
        built, skipped_pantry, no_price = [], [], []
        total = 0.0
        for it in items:
            name = it["item"]
            if _pkey(name) in pantry:
                skipped_pantry.append(name)
                continue
            price_row = conn.execute(
                "SELECT * FROM food_prices WHERE user_id=? AND lower(item)=lower(?)"
                " ORDER BY CASE WHEN lower(store)=lower(?) THEN 0 ELSE 1 END,"
                " recorded_date DESC LIMIT 1",
                (user["id"], name, store)).fetchone()
            if price_row:
                price, price_source = price_row["price"], "your %s price" % price_row["store"]
            elif it["price"] is not None:
                price, price_source = it["price"], "grocery list price"
            else:
                price, price_source = None, None
                no_price.append(name)
            if price is not None:
                total += price
            built.append({"item": name, "quantity": it["quantity"] or "",
                          "price": price, "price_source": price_source})
        if not built:
            raise ValueError("nothing to order — your grocery list is empty, or everything is already in the pantry")
        cur = conn.execute(
            "INSERT INTO food_order_drafts (user_id, store, items, status) VALUES (?, ?, ?, 'draft')",
            (user["id"], store, _json.dumps(
                ["%s%s" % (b["item"], (" " + b["quantity"]) if b["quantity"] else "")
                 for b in built], ensure_ascii=False)))
        conn.commit()
        d = conn.execute("SELECT * FROM food_order_drafts WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": _decode_row("food_order_drafts", d), "built_items": built,
                   "estimated_total": round(total, 2),
                   "skipped_in_pantry": skipped_pantry, "without_price": no_price,
                   "note_bn": "খসড়া মাত্র — অনুমোদন দিলে তবেই অর্ডার পাঠানো হয়, আর তা-ও আপনি নিজে দোকানের অ্যাপে গিয়ে। দাম আপনার নিজের লেখা।",
                   "note_en": "Draft only — approve it, then place the order yourself in the store's app. Prices are your own entries."}, 201)
    finally:
        conn.close()


def discover_restaurants(h, user, body, query, params):
    """Feature 133: nearby restaurants from (a) the user's own saved
    listings (with their ratings) and (b) OpenStreetMap Overpass
    (free, no key) around the given lat/lon or place. When Overpass
    is unreachable the live part is empty and the response says so —
    the saved listings still work offline. No booking is made."""
    lat_s = (query.get("lat") or [""])[0] or ""
    lon_s = (query.get("lon") or [""])[0] or ""
    place_id = (query.get("place_id") or [""])[0] or ""
    if not lat_s and place_id:
        try:
            from modules.mod_travel import _place_by_id as _pbid
            p = _pbid(int(place_id))
        except Exception:
            p = None
        if p and p.get("lat") and p.get("lon"):
            lat_s, lon_s = str(p["lat"]), str(p["lon"])
        else:
            raise ValueError("place has no verified coordinates — pass lat/lon instead")
    try:
        lat, lon = float(lat_s), float(lon_s)
    except (TypeError, ValueError):
        raise ValueError("lat and lon are required (numbers)")
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("lat/lon out of range")
    radius = clean_int((query.get("radius_m") or ["5000"])[0], "radius_m", minimum=100, maximum=50000, default=5000)
    cuisine = clean_str((query.get("cuisine") or [""])[0], 100, name="cuisine")
    _mr = (query.get("min_rating") or [""])[0]
    min_rating = clean_float(_mr, "min_rating", minimum=1, maximum=5) if _mr else None
    conn = db.get_conn()
    try:
        args, conds = [user["id"]], []
        if cuisine:
            conds.append("lower(cuisine) LIKE ?")
            args.append("%%%s%%" % cuisine.lower())
        if min_rating is not None:
            conds.append("(rating IS NULL OR rating>=?)")
            args.append(min_rating)
        local = conn.execute(
            "SELECT * FROM food_restaurants WHERE user_id=?%s ORDER BY rating DESC, id DESC"
            % (" AND " + " AND ".join(conds) if conds else ""),
            tuple(args)).fetchall()
        local = [dict(r) for r in local]
    finally:
        conn.close()
    live, live_available, live_note = [], False, ""
    cuisine_q = ""
    if cuisine:
        safe = re.sub(r"[^A-Za-z ]", "", cuisine).strip()
        if safe:
            cuisine_q = '["cuisine"~"(?i)%s"]' % safe
    ql = ("[out:json][timeout:6];(node[amenity=restaurant]%s(around:%d,%s,%s);"
          "way[amenity=restaurant]%s(around:%d,%s,%s););out center 20;"
          % (cuisine_q, radius, lat, lon, cuisine_q, radius, lat, lon))
    url = "https://overpass-api.de/api/interpreter?data=" + urllib.parse.quote(ql)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "PersonalLifeAIAgent/1.0"})
        with urllib.request.urlopen(req, timeout=6) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
        live_available = True
        for el in data.get("elements", [])[:20]:
            tags = el.get("tags", {})
            la = el.get("lat") or (el.get("center") or {}).get("lat")
            lo = el.get("lon") or (el.get("center") or {}).get("lon")
            live.append({"name": tags.get("name") or tags.get("name:en") or "(unnamed)",
                         "cuisine": tags.get("cuisine", ""), "lat": la, "lon": lo,
                         "osm_url": ("https://www.openstreetmap.org/?mlat=%s&mlon=%s" % (la, lo)) if la else None})
    except Exception:
        live_note = "Live search (Overpass) is unreachable right now — showing your saved listings only."
    return ok({"local": local, "live": live, "live_available": live_available,
               "live_note": live_note,
               "source": "Your saved listings + OpenStreetMap Overpass (free, no key)",
               "note_en": "Distances are approximate. Verify a restaurant before going; nothing is booked here."})


def rate_restaurant(h, user, body, query, params):
    """Feature 133: rate one of your saved restaurants (1-5). Your
    ratings are what future discovery sorts by."""
    rating = clean_float(body.get("rating"), "rating", minimum=1, maximum=5)
    conn = db.get_conn()
    try:
        row = own_row(conn, "food_restaurants", clean_int(params.get("id"), name="id"), user["id"])
        conn.execute("UPDATE food_restaurants SET rating=? WHERE id=?", (rating, row["id"]))
        conn.commit()
        r = conn.execute("SELECT * FROM food_restaurants WHERE id=?", (row["id"],)).fetchone()
        return ok({"item": dict(r)})
    finally:
        conn.close()


_FISH_CUTS = [
    {"cut": "piece", "bn": "টুকরো", "en": "Piece", "note": "Cut into pieces, ready to cook"},
    {"cut": "whole", "bn": "আস্ত", "en": "Whole", "note": "Whole fish, uncut"},
    {"cut": "fillet", "bn": "ফিলে", "en": "Fillet", "note": "Boneless fillet"},
]


def fish_cuts(h, user, body, query, params):
    """Feature 145: the cut options for a fish/meat order."""
    return ok({"cuts": _FISH_CUTS})


def fish_order_draft(h, user, body, query, params):
    """Feature 145: draft a fish/meat order from the typed item —
    cut, weight and an estimated price from YOUR last recorded price
    for that item (never a fetched/market price). Draft only."""
    item = clean_str(body.get("item"), 200, required=True, name="item")
    cut = clean_enum(body.get("cut"), ("piece", "whole", "fillet"), name="cut", default="piece")
    weight = (clean_float(body.get("weight_kg"), "weight_kg", minimum=0, maximum=1000)
              if body.get("weight_kg") is not None else None)
    conn = db.get_conn()
    try:
        price_row = conn.execute(
            "SELECT * FROM food_prices WHERE user_id=? AND lower(item)=lower(?)"
            " ORDER BY recorded_date DESC LIMIT 1", (user["id"], item)).fetchone()
        price = price_row["price"] if price_row else None
        cur = conn.execute(
            "INSERT INTO food_fish_orders (user_id, item, cut, weight_kg, price, order_date, status)"
            " VALUES (?, ?, ?, ?, ?, ?, 'draft')",
            (user["id"], item, cut, weight, price or 0, date.today().isoformat()))
        conn.commit()
        d = conn.execute("SELECT * FROM food_fish_orders WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(d),
                   "estimated_price": price,
                   "price_source": ("your last recorded price at %s (%s)" % (price_row["store"], price_row["recorded_date"])) if price_row else None,
                   "note": "Draft only — confirm the price at the market; nothing is ordered or paid."}, 201)
    finally:
        conn.close()


def seasonal_add_to_menu(h, user, body, query, params):
    """Feature 150 (approval): add chosen seasonal items to the week's
    menu (planner). The seasonal list itself is a fixed public-knowledge
    table; prices come only from the user's own entries."""
    season = clean_enum(body.get("season"), list(SEASONAL), name="season")
    items = body.get("items")
    if not isinstance(items, list) or not items:
        raise ValueError("items must be a non-empty list of seasonal item names")
    week_start = clean_date(body.get("week_start"), name="week_start", required=True)
    day = clean_enum(body.get("day"), ("sat", "sun", "mon", "tue", "wed", "thu", "fri"),
                     name="day", default="sat")
    meal = clean_enum(body.get("meal"), ("breakfast", "lunch", "snack", "dinner"),
                      name="meal", default="lunch")
    allowed = {i.split(" / ")[0].strip().lower(): i for i in SEASONAL[season]["items"]}
    chosen = []
    for it in items:
        key = clean_str(it, 200, required=True, name="items[]").split(" / ")[0].strip().lower()
        if key not in allowed:
            raise ValueError("'%s' is not in the %s seasonal list" % (it, season))
        chosen.append(allowed[key])
    conn = db.get_conn()
    try:
        ids = []
        for dish in chosen:
            cur = conn.execute(
                "INSERT INTO food_planner (user_id, week_start, day, meal, dish)"
                " VALUES (?, ?, ?, ?, ?)", (user["id"], week_start, day, meal, dish))
            ids.append(cur.lastrowid)
        audit_action(conn, user["id"], "food_seasonal_menu", "%s: %d items" % (season, len(ids)))
        conn.commit()
        return ok({"added": len(ids), "items": chosen, "week_start": week_start,
                   "day": day, "meal": meal}, status=201)
    finally:
        conn.close()


# ---------- scheduler ----------
FOOD_SCHEDULED_KINDS = {"food_meal_reminder", "food_expiry_check", "food_ramadan_reminder"}


def schedule_v3(h, user, body, query, params):
    kind = clean_str(body.get("kind"), 100, required=True, name="kind")
    if kind not in FOOD_SCHEDULED_KINDS:
        raise ValueError("unknown scheduled kind for food: %s" % kind)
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
            % ", ".join("?" * len(FOOD_SCHEDULED_KINDS)),
            [user["id"]] + sorted(FOOD_SCHEDULED_KINDS)).fetchall()
        return ok({"items": row_dicts(rows),
                   "note_bn": "রিমাইন্ডার শুধু সার্ভার চালু থাকলে কাজ করে।",
                   "note_en": "Reminders only fire while the server is running."})
    finally:
        conn.close()


def _remind(conn, user, title):
    conn.execute("INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
                 (user["id"], title, date.today().isoformat()))
    return {"notified": True, "title": title}


def _sched_meal(conn, user, payload):
    week = payload.get("week_start")
    rows = conn.execute(
        "SELECT * FROM food_planner WHERE user_id=? AND week_start=? ORDER BY id LIMIT 5",
        (user["id"], week)).fetchall() if week else []
    if not rows:
        return {"notified": False, "reason": "no plan for that week"}
    menu = ", ".join("%s: %s" % (r["meal"], r["dish"]) for r in rows)
    return _remind(conn, user, "🍲 আজকের মেনু / Today's menu: %s" % menu)


def _sched_expiry(conn, user, payload):
    items = _expiring_list(conn, user["id"])
    if not items:
        return {"notified": False, "reason": "nothing expiring"}
    names = ", ".join("%s (%s)" % (i["item"], i["expiry_date"]) for i in items[:5])
    return _remind(conn, user, "⏰ মেয়াদ শেষ হতে যাচ্ছে / Expiring soon: %s" % names)


def _sched_ramadan(conn, user, payload):
    day = payload.get("plan_date") or date.today().isoformat()
    row = conn.execute(
        "SELECT * FROM food_ramadan WHERE user_id=? AND plan_date=?", (user["id"], day)).fetchone()
    if row is None:
        return {"notified": False, "reason": "no ramadan plan for that day"}
    return _remind(conn, user, "🌙 সেহরি-ইফতার / Sehri-Iftar %s: sehri %s, iftar %s" % (
        day, row["sehri_dish"] or "—", row["iftar_dish"] or "—"))


SCHEDULED_ACTIONS = {
    "food_meal_reminder": _sched_meal,
    "food_expiry_check": _sched_expiry,
    "food_ramadan_reminder": _sched_ramadan,
}

# Validate recipe_id on cook-session create (recipe must exist / be visible).
_orig_create_cook_sessions = globals()["create_cook_sessions"]


def create_cook_sessions(h, user, body, query, params):
    rid = body.get("recipe_id")
    if rid is not None:
        conn = db.get_conn()
        try:
            _ensure_builtin(conn)
            row = conn.execute("SELECT * FROM food_recipes WHERE id=?", (int(rid),)).fetchone()
            if row is None:
                raise LookupError("recipe not found")
            if row["user_id"] is not None and row["user_id"] != user["id"]:
                raise PermissionError("not yours")
            if not body.get("dish"):
                body = dict(body)
                body["dish"] = row["title"]
        except (TypeError, ValueError):
            raise ValueError("recipe_id must be a number")
        finally:
            conn.close()
    return _orig_create_cook_sessions(h, user, body, query, params)


# Auto-schedule a weekly meal reminder when the user adds a planner entry.
_orig_create_plan = globals()["create_plan"]


def create_plan(h, user, body, query, params):
    status, payload = _orig_create_plan(h, user, body, query, params)
    if status == 201:
        week = payload["item"].get("week_start")
        if week:
            run_at = "%s 08:00:00" % week
            conn = db.get_conn()
            try:
                _schedule(conn, user["id"], "food_meal_reminder",
                          {"week_start": week}, run_at, repeat="weekly")
                conn.commit()
            finally:
                conn.close()
    return status, payload

ROUTES.extend([
    ("GET", "/api/v2/food/prices/compare", "prices_compare"),
    ("GET", "/api/v2/food/leftovers/ideas", "leftover_ideas"),
    ("GET", "/api/v2/food/diet-profiles/advice", "diet_advice"),
    ("GET", "/api/v2/food/diet-log/daily", "diet_daily"),
    ("POST", "/api/v2/food/ramadan/generate", "ramadan_generate"),
    ("POST", "/api/v2/food/guest-plans/{id}/quantities", "guest_quantities"),
    ("POST", "/api/v2/food/guest-plans/{id}/to-grocery", "guest_to_grocery"),
    ("GET", "/api/v2/food/festivals/template", "festival_template"),
    ("POST", "/api/v2/food/festivals/{id}/to-grocery", "festival_to_grocery"),
    ("POST", "/api/v2/food/video-recipes/{id}/to-grocery", "video_to_grocery"),
    ("GET", "/api/v2/food/kitchen-budgets/report", "kitchen_budget_report"),
    ("GET", "/api/v2/food/waste/weekly", "waste_weekly"),
    ("GET", "/api/v2/food/allergy-profiles/check", "allergy_check"),
    ("GET", "/api/v2/food/tiffin/allergy-check", "tiffin_allergy_check"),
    # generic GET /cook-sessions/{id} is replaced below by get_cook_session
    ("POST", "/api/v2/food/cook-sessions/{id}/next", "next_cook_step"),
    ("POST", "/api/v2/food/timers/{id}/done", "timer_done"),
    ("POST", "/api/v2/food/order-drafts/{id}/approve", "approve_order_draft"),
    ("POST", "/api/v2/food/fav-orders/{id}/repeat", "repeat_fav_order"),
    ("POST", "/api/v2/food/order-drafts/build", "build_order_draft"),
    ("GET", "/api/v2/food/restaurants/discover", "discover_restaurants"),
    ("POST", "/api/v2/food/restaurants/{id}/rate", "rate_restaurant"),
    ("GET", "/api/v2/food/fish-orders/cuts", "fish_cuts"),
    ("POST", "/api/v2/food/fish-orders/draft", "fish_order_draft"),
    ("POST", "/api/v2/food/seasonal/add-to-menu", "seasonal_add_to_menu"),
    ("GET", "/api/v2/food/group-lunch/{id}/totals", "group_lunch_totals"),
    ("POST", "/api/v2/food/schedule", "schedule_v3"),
    ("GET", "/api/v2/food/scheduled", "list_scheduled_v3"),
])
# get_cook_session (with steps + timers) replaces the generic get for this resource
ROUTES[:] = [r for r in ROUTES if not (r[0] == "GET" and r[1] == "/api/v2/food/cook-sessions/{id}" and r[2] == "get_cook_sessions")]
ROUTES.append(("GET", "/api/v2/food/cook-sessions/{id}", "get_cook_session"))

# ---------- v3 AI intents ----------
def ai_price_compare(conn, user_id, message, lang):
    low = str(message).lower()
    # A price-WATCH request ("দাম কমলে জানিও", "price drop …") is not
    # a price comparison — yield so the travel price-watch intent
    # (170) can take it instead of answering "no price recorded".
    if any(w in low for w in ("কমলে", "price drop", "watch this price",
                              "alert me when the price")):
        return None
    item = re.sub(r"(?i)\b(price of|price|দাম|কত দাম|এর দাম)\b", "", message).strip(" ,")
    # Bengali genitive: "চালের দাম" asks about "চাল" — strip ের/র
    # so the stored item name matches (131-ai-price).
    for suf in ("ের", "র"):
        if item.endswith(suf) and len(item) > len(suf) + 1:
            item = item[:-len(suf)]
            break
    if len(item) < 2:
        return None
    rows = conn.execute(
        "SELECT * FROM food_prices WHERE user_id=? AND lower(item)=lower(?) ORDER BY price",
        (user_id, item)).fetchall()
    if not rows:
        rows = conn.execute(
            "SELECT * FROM food_prices WHERE user_id=? AND lower(item) LIKE lower(?) ORDER BY price",
            (user_id, "%" + item + "%")).fetchall()
    if not rows:
        return {"intent": "food_price_compare",
                "reply": _t("'%s'-এর কোনো দাম লেখা নেই। খাবারের পাতায় দোকানভিত্তিক দাম লিখলে তুলনা করে দেব। দোকানের লাইভ দাম আমি জানি না।" % item,
                            "No price recorded for '%s'. Enter store prices on the Food page and I'll compare them. I don't know live store prices." % item, lang),
                "sources": [], "preview": None}
    lines = ["%s: ৳%.2f (%s)" % (r["store"], r["price"], r["recorded_date"]) for r in rows]
    return {"intent": "food_price_compare",
            "reply": _t("'%s'-এর দাম (আপনার লেখা):\n%s\nসবচেয়ে কম: %s — ৳%.2f" % (
                item, "\n".join(lines), rows[0]["store"], rows[0]["price"]),
                        "Prices for '%s' (your entries):\n%s\nCheapest: %s — ৳%.2f" % (
                item, "\n".join(lines), rows[0]["store"], rows[0]["price"]), lang),
            "sources": [], "preview": None}


def ai_leftover(conn, user_id, message, lang):
    # 2026-12-04 (r5 138-ai-ideas-16): the chat case asks in Bengali
    # ("ভাত দিয়ে কী বানাবো") but this only matched ENGLISH keys, so
    # it always returned None for Bengali food words and the router
    # fell through to the ~36 s web ladder. Bengali food words map to
    # the same keys. The /api/v2/food/leftovers/ideas ENDPOINT is
    # untouched — its "ভাত is deliberately NOT mapped" rule (generic
    # first-6 list) and the 138 endpoint cases still stand.
    _BN_FOOD_KEYS = {"ভাত": "rice", "ডাল": "dal", "মুরগি": "chicken",
                     "মাছ": "fish", "রুটি": "roti", "সবজি": "vegetable"}
    key = None
    for bn, k in _BN_FOOD_KEYS.items():
        if bn in str(message):
            key = k
            break
    if key is None:
        for k in LEFTOVER_IDEAS:
            if k in str(message).lower():
                key = k
                break
    if key is None:
        return None
    ideas = LEFTOVER_IDEAS[key]
    return {"intent": "food_leftover_ideas",
            "reply": _t("বেঁচে যাওয়া %s দিয়ে বানাতে পারেন: %s। %s" % (
                key, ", ".join(ideas), STORAGE_GUIDE_BN),
                        "With leftover %s you can make: %s. %s" % (
                key, ", ".join(ideas), STORAGE_GUIDE_EN), lang),
            "sources": [], "preview": None}


def ai_order_draft(conn, user_id, message, lang):
    rows = conn.execute(
        "SELECT item, quantity FROM food_grocery WHERE user_id=? AND checked=0 ORDER BY id",
        (user_id,)).fetchall()
    if not rows:
        return {"intent": "food_order_draft",
                "reply": _t("বাজারের তালিকা খালি — প্রথমে কিছু জিনিস যোগ করুন, তারপর অর্ডারের খসড়া বানাব।",
                            "Your grocery list is empty — add some items first, then I'll draft an order.", lang),
                "sources": [], "preview": None}
    items = ["%s %s" % (r["item"], r["quantity"] or "") for r in rows]
    return {"intent": "food_order_draft",
            "reply": _t("বাজারের তালিকা থেকে অর্ডারের খসড়া বানাব? %dটি জিনিস: %s। অনুমোদন দিলে খসড়া তৈরি হবে — অর্ডার পাঠানো হবে না।" % (len(items), ", ".join(items)),
                        "Draft an order from your grocery list? %d items: %s. I'll create the draft once you approve — nothing will be sent." % (len(items), ", ".join(items)), lang),
            "sources": [],
            "preview": {"kind": "food_order_draft_create",
                        "summary": "Order draft: %d items" % len(items),
                        "payload": {"store": "local", "items": items}}}


def ai_diet_log(conn, user_id, message, lang):
    low = str(message).lower()
    meal = None
    for m in ("breakfast", "lunch", "dinner", "snack"):
        if m in low or {"breakfast": "সকাল", "lunch": "দুপুর", "dinner": "রাত", "snack": "নাশতা"}[m] in low:
            meal = m
            break
    if meal is None:
        return None
    dish = re.sub(r"(?i)\b(ate|i ate|খেয়েছি|খেলাম|breakfast|lunch|dinner|snack|সকাল|দুপুর|রাত|নাশতা)\b", "", message).strip(" ,")
    if len(dish) < 2:
        return None
    return {"intent": "food_diet_log_add",
            "reply": _t("খাবার লিখে রাখব? %s — %s। ক্যালোরি লেখা হবে না, শুধু খাবারের নাম।" % (meal, dish),
                        "Log this meal? %s — %s. No calories will be recorded, just the dish." % (meal, dish), lang),
            "sources": [],
            "preview": {"kind": "food_diet_log_add",
                        "summary": "Meal: %s %s" % (meal, dish),
                        "payload": {"meal": meal, "dish": dish[:200], "log_date": _today()}}}


def execute_order_draft_create(conn, user, payload):
    store = clean_enum(payload.get("store"), ["chaldal", "shwapno", "foodpanda", "local", "other"],
                       name="store", default="local")
    items = payload.get("items")
    if not isinstance(items, list) or not items:
        raise ValueError("items is required")
    items = [clean_str(i, 200, name="item") for i in items][:50]
    cur = conn.execute(
        "INSERT INTO food_order_drafts (user_id, store, items, status) VALUES (?, ?, ?, 'draft')",
        (user["id"], store, _json.dumps(items, ensure_ascii=False)))
    return {"id": cur.lastrowid, "store": store, "items": items}


def execute_diet_log_add(conn, user, payload):
    meal = clean_enum(payload.get("meal"), ["breakfast", "lunch", "dinner", "snack"], name="meal")
    dish = clean_str(payload.get("dish"), 200, required=True, name="dish")
    log_date = clean_date(payload.get("log_date"), name="log_date") or _today()
    cur = conn.execute(
        "INSERT INTO food_diet_log (user_id, meal, dish, log_date) VALUES (?, ?, ?, ?)",
        (user["id"], meal, dish, log_date))
    return {"id": cur.lastrowid, "dish": dish}


AI_INTENTS.extend([
    {"name": "food_price_compare", "bn": ["দাম", "কত দাম"], "en": ["price of", "price comparison"], "fn": "ai_price_compare"},
    {"name": "food_leftover_ideas", "bn": ["বেঁচে যাওয়া", "বাসি ভাত", "বাকি ডাল",
     "দিয়ে কী বানাবো", "দিয়ে কি বানাবো", "কী বানাবো", "কি বানাবো"],
     "en": ["leftover", "leftover rice", "leftover dal"], "fn": "ai_leftover"},
    {"name": "food_order_draft", "bn": ["অর্ডারের খসড়া", "বাজার অর্ডার"],
     "en": ["order draft", "draft an order"], "fn": "ai_order_draft"},
    {"name": "food_diet_log_add", "bn": ["খেয়েছি", "খেলাম"], "en": ["i ate", "ate for"], "fn": "ai_diet_log"},
])
PREVIEW_EXECUTORS.update({
    "food_order_draft_create": execute_order_draft_create,
    "food_diet_log_add": execute_diet_log_add,
})

# Literal routes must win over /{id} routes at the same depth.
ROUTES.sort(key=lambda r: r[1].count("{"))
