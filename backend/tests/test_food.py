#!/usr/bin/env python3
"""Standalone tests for the food v2 module. Stdlib only.
Run: python3 app/tests/test_food.py  (from the repo root)
"""
import http.cookiejar
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import date, timedelta

APP_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
TMP = "/tmp/v2test_food"
PORT = 18102
BASE = "http://127.0.0.1:%d" % PORT

PASSED = 0
FAILED = 0


def check(name, cond, extra=""):
    global PASSED, FAILED
    if cond:
        PASSED += 1
        print("PASS %s" % name)
    else:
        FAILED += 1
        print("FAIL %s %s" % (name, extra))


def make_opener():
    cj = http.cookiejar.CookieJar()
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))


def req(opener, method, path, body=None, csrf=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(BASE + path, data=data, method=method)
    r.add_header("Content-Type", "application/json")
    if csrf:
        r.add_header("X-CSRF-Token", csrf)
    try:
        with opener.open(r, timeout=10) as resp:
            raw = resp.read() or b"{}"
            try:
                return resp.status, json.loads(raw)
            except Exception:
                return resp.status, {"_raw": raw[:200].decode("utf-8", "replace")}
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except Exception:
            return e.code, {}


def main():
    global PASSED, FAILED
    if os.path.exists(TMP):
        shutil.rmtree(TMP)
    shutil.copytree(APP_SRC, TMP)
    dbpath = os.path.join(TMP, "data", "app.db")
    if os.path.exists(dbpath):
        os.remove(dbpath)
    env = dict(os.environ, PORT=str(PORT), CAPTCHA_TEST_MODE="1")
    proc = subprocess.Popen([sys.executable, "server.py"], cwd=TMP, env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        up = False
        for _ in range(40):
            try:
                s, _ = req(make_opener(), "GET", "/")
                if s == 200:
                    up = True
                    break
            except Exception:
                pass
            time.sleep(0.5)
        check("server up", up)
        if not up:
            print("PASS %d/%d" % (PASSED, PASSED + FAILED))
            return 1

        a = make_opener()
        s, r = req(a, "POST", "/api/auth/register",
                   {"name": "Food A", "email": "fa@test.local", "password": "password123", "lang": "en"})
        check("register A", s == 201, str(r))
        s, r = req(a, "POST", "/api/auth/login",
                   {"email": "fa@test.local", "password": "password123"})
        check("login A", s == 200 and r.get("csrf_token"), str(r))
        csrf_a = r.get("csrf_token")

        b = make_opener()
        req(b, "POST", "/api/auth/register",
            {"name": "Food B", "email": "fb@test.local", "password": "password123", "lang": "en"})
        s, r = req(b, "POST", "/api/auth/login",
                   {"email": "fb@test.local", "password": "password123"})
        csrf_b = r.get("csrf_token")

        anon = make_opener()
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        monday = (date.today() - timedelta(days=date.today().weekday())).isoformat()

        s, r = req(a, "GET", "/api/v2")
        check("manifest lists food", s == 200 and any(m.get("slug") == "food" for m in r.get("modules", [])), str(r))
        s, r = req(anon, "GET", "/api/v2/food/summary")
        check("unauth summary 401", s == 401, str(s))
        s, r = req(anon, "POST", "/api/v2/food/grocery", {"item": "rice"}, None)
        check("unauth create 401", s == 401, str(s))

        # grocery
        s, r = req(a, "POST", "/api/v2/food/grocery", {"item": "Onion", "quantity": "2 kg", "price": 120}, csrf_a)
        check("create grocery", s == 201 and r.get("item", {}).get("price") == 120, str(r))
        g_id = r.get("item", {}).get("id")
        s, r = req(a, "POST", "/api/v2/food/grocery", {"item": ""}, csrf_a)
        check("grocery empty item 400", s == 400, str(s))
        s, r = req(a, "POST", "/api/v2/food/grocery", {"item": "Salt", "price": -5}, csrf_a)
        check("grocery negative price 400", s == 400, str(s))
        s, r = req(a, "PUT", "/api/v2/food/grocery/%s" % g_id, {"checked": True}, csrf_a)
        check("check grocery item", s == 200 and r.get("item", {}).get("checked") == 1, str(r))
        s, r = req(a, "PUT", "/api/v2/food/grocery/999999", {"checked": True}, csrf_a)
        check("update missing grocery 404", s == 404, str(s))
        s, r = req(a, "GET", "/api/v2/food/grocery")
        check("list grocery", s == 200 and len(r.get("items", [])) == 1, str(r))

        # pantry + expiry
        s, r = req(a, "POST", "/api/v2/food/pantry",
                   {"item": "Rice", "quantity": "5", "unit": "kg", "expiry_date": tomorrow}, csrf_a)
        check("create pantry rice", s == 201 and r.get("item", {}).get("status") == "soon", str(r))
        p_id = r.get("item", {}).get("id")
        s, r = req(a, "POST", "/api/v2/food/pantry", {"item": "Milk", "expiry_date": "2026-02-30"}, csrf_a)
        check("pantry bad date 400", s == 400, str(s))
        s, r = req(a, "GET", "/api/v2/food/expiring")
        check("expiring lists rice", s == 200 and any(x.get("item") == "Rice" for x in r.get("items", [])), str(r))
        check("use-it-up suggests recipe", s == 200 and len(r.get("use_it_up", [])) >= 1, str(r))
        s, r = req(a, "PUT", "/api/v2/food/pantry/%s" % p_id, {"quantity": "4"}, csrf_a)
        check("update pantry", s == 200 and r.get("item", {}).get("quantity") == "4", str(r))

        # recipes (built-in + user)
        s, r = req(a, "GET", "/api/v2/food/recipes")
        check("builtin recipes listed", s == 200 and len(r.get("items", [])) >= 6, str(r))
        builtin = [x for x in r.get("items", []) if x.get("source") == "builtin"]
        check("no calories in recipes", s == 200 and "calorie" not in json.dumps(r).lower(), str(r)[:200])
        rid = builtin[0].get("id")
        s, r = req(a, "GET", "/api/v2/food/recipes/%s" % rid)
        check("get builtin recipe", s == 200 and r.get("item", {}).get("title") == "Dal Bhat", str(r))
        s, r = req(a, "GET", "/api/v2/food/recipes/%s?servings=8" % rid)
        ing = r.get("item", {}).get("ingredients", [])
        rice = [i for i in ing if i.get("name", "").startswith("Rice")]
        check("recipe scaling doubles qty", s == 200 and rice and rice[0].get("qty") == 4, str(r))
        s, r = req(a, "POST", "/api/v2/food/recipes",
                   {"title": "My Soup", "servings": 2, "ingredients": ["Water", "Salt"],
                    "steps": ["Boil water.", "Add salt."]}, csrf_a)
        check("create user recipe", s == 201 and r.get("item", {}).get("source") == "user", str(r))
        my_id = r.get("item", {}).get("id")
        s, r = req(a, "DELETE", "/api/v2/food/recipes/%s" % rid, None, csrf_a)
        check("delete builtin recipe 400", s == 400, str(s))
        s, r = req(a, "DELETE", "/api/v2/food/recipes/%s" % my_id, None, csrf_a)
        check("delete user recipe", s == 200, str(r))

        # recipe -> grocery (rice already in pantry, so it must be skipped)
        s, r = req(a, "POST", "/api/v2/food/recipes/%s/to-grocery" % rid, {}, csrf_a)
        added = [x.get("item", "") for x in r.get("added", [])]
        check("recipe to grocery adds missing", s == 200 and r.get("count", 0) >= 3
              and not any(x.startswith("Rice") for x in added), str(r))
        s, r = req(a, "GET", "/api/v2/food/grocery")
        check("grocery grew from recipe", s == 200 and len(r.get("items", [])) >= 4, str(r))

        # meal planner
        s, r = req(a, "POST", "/api/v2/food/planner",
                   {"week_start": monday, "day": "mon", "meal": "lunch", "dish": "Dal Bhat"}, csrf_a)
        check("create meal plan", s == 201, str(r))
        plan_id = r.get("item", {}).get("id")
        s, r = req(a, "POST", "/api/v2/food/planner",
                   {"week_start": monday, "day": "funday", "meal": "lunch", "dish": "X"}, csrf_a)
        check("planner bad day 400", s == 400, str(s))
        s, r = req(a, "GET", "/api/v2/food/planner?week_start=%s" % monday)
        check("list meal plan", s == 200 and len(r.get("items", [])) == 1, str(r))
        s, r = req(a, "DELETE", "/api/v2/food/planner/%s" % plan_id, None, csrf_a)
        check("delete meal plan", s == 200, str(r))

        # seasonal + budget + summary
        s, r = req(a, "GET", "/api/v2/food/seasonal")
        check("seasonal guide", s == 200 and len(r.get("seasons", {})) == 4, str(r))
        s, r = req(a, "GET", "/api/v2/food/budget")
        check("budget totals own prices", s == 200 and r.get("total") == 120, str(r))
        s, r = req(a, "GET", "/api/v2/food/budget?month=2026-13")
        check("budget bad month 400", s == 400, str(s))
        s, r = req(a, "GET", "/api/v2/food/summary")
        check("summary counts", s == 200 and r.get("pantry_total") == 1
              and r.get("grocery_total", 0) >= 4, str(r))

        # ownership
        s, r = req(b, "DELETE", "/api/v2/food/grocery/%s" % g_id, None, csrf_b)
        check("other user delete grocery 403", s == 403, str(s))
        s, r = req(a, "POST", "/api/v2/food/recipes",
                   {"title": "My Soup 2", "servings": 2, "ingredients": ["Water"],
                    "steps": ["Boil water."]}, csrf_a)
        my2 = r.get("item", {}).get("id")
        s, r = req(b, "GET", "/api/v2/food/recipes/%s" % my2, None, csrf_b)
        check("other user get my recipe 403", s == 403, str(s))
        s, r = req(a, "DELETE", "/api/v2/food/recipes/%s" % my2, None, csrf_a)
        check("delete second user recipe", s == 200, str(r))
        s, r = req(a, "DELETE", "/api/v2/food/grocery/%s" % g_id, None, csrf_a)
        check("delete grocery", s == 200, str(r))
        s, r = req(a, "DELETE", "/api/v2/food/pantry/%s" % p_id, None, csrf_a)
        check("delete pantry", s == 200, str(r))

        # AI intents via chat + approve
        s, r = req(a, "POST", "/api/ai/chat", {"message": "add to grocery list onions 2 kg"}, csrf_a)
        pv = r.get("preview") or {}
        check("ai grocery preview", s == 200 and pv.get("kind") == "food_grocery_add"
              and "onion" in pv.get("summary", "").lower(), str(r))
        s, r = req(a, "POST", "/api/ai/approve", {"token": pv.get("token")}, csrf_a)
        check("ai grocery approve", s == 200 and r.get("executed") is True, str(r))
        s, r = req(a, "GET", "/api/v2/food/grocery")
        check("ai grocery item stored", s == 200 and any("onion" in x.get("item", "").lower() for x in r.get("items", [])), str(r))
        s, r = req(a, "POST", "/api/ai/chat", {"message": "recipe for khichuri"}, csrf_a)
        check("ai recipe reply", s == 200 and "Khichuri" in str(r.get("reply", "")), str(r))
        s, r = req(a, "POST", "/api/ai/chat", {"message": "expiring soon"}, csrf_a)
        check("ai expiring reply", s == 200 and r.get("preview") is None, str(r))

        s, r = req(a, "GET", "/static/v2/food.js")
        check("food.js served", s == 200, str(s))


        # ---------------- v3: food ----------------
        TODAY_F = date.today().isoformat()
        TOMORROW_F = (date.today() + timedelta(days=1)).isoformat()
        NEXT_WEEK_F = (date.today() + timedelta(days=19)).isoformat()
        s, r = req(a, "GET", "/api/v2")
        check("manifest food v3 features", s == 200 and any(
            m.get("slug") == "food" and all(x in m.get("features", []) for x in (130, 131, 132, 134, 136, 138, 140, 142, 144, 146, 147, 148, 149))
            for m in r.get("modules", [])), str(r)[:200])

        # 130 order draft (draft only) + approve (still not sent)
        s, r = req(a, "POST", "/api/v2/food/order-drafts", {"store": "chaldal", "items": ["Rice 5kg", "Oil 2L"], "delivery_time": "Evening", "address": "Home"}, csrf_a)
        check("order draft create", s == 201 and r["item"]["status"] == "draft", str(r)[:200])
        od_id = r.get("item", {}).get("id")
        s, r = req(a, "POST", "/api/v2/food/order-drafts/%s/approve" % od_id, {}, csrf_a)
        check("order draft approve not sent", s == 200 and r["item"]["status"] == "approved" and "NOT sent" in r.get("note_en", ""), str(r)[:300])

        # 131 price comparison (user-entered prices only)
        s, r = req(a, "POST", "/api/v2/food/prices", {"item": "Rice", "store": "Chaldal", "price": 320, "recorded_date": TODAY_F}, csrf_a)
        check("price chaldal create", s == 201, str(r)[:200])
        s, r = req(a, "POST", "/api/v2/food/prices", {"item": "Rice", "store": "Local bazar", "price": 300, "recorded_date": TODAY_F}, csrf_a)
        check("price bazar create", s == 201, str(r)[:200])
        s, r = req(a, "GET", "/api/v2/food/prices/compare?item=Rice")
        check("price compare cheapest bazar", s == 200 and r.get("cheapest", {}).get("store") == "Local bazar", str(r)[:300])

        # 132 favourite order + repeat -> draft
        s, r = req(a, "POST", "/api/v2/food/fav-orders", {"restaurant": "Kacchi Bhai", "dish": "Kacchi Biryani", "price": 280}, csrf_a)
        check("fav order create", s == 201, str(r)[:200])
        fav_id = r.get("item", {}).get("id")
        s, r = req(a, "POST", "/api/v2/food/fav-orders/%s/repeat" % fav_id, {}, csrf_a)
        check("fav repeat creates draft", s == 201 and r["item"]["status"] == "draft", str(r)[:200])

        # 130 auto-build: grocery list + pantry skip + own prices
        s, r = req(a, "POST", "/api/v2/food/grocery", {"item": "Lentils", "quantity": "1 kg"}, csrf_a)
        check("build grocery lentils", s == 201, str(r)[:200])
        s, r = req(a, "POST", "/api/v2/food/grocery", {"item": "Sugar", "quantity": "1 kg"}, csrf_a)
        check("build grocery sugar", s == 201, str(r)[:200])
        s, r = req(a, "POST", "/api/v2/food/pantry", {"item": "Sugar", "quantity": "1 kg"}, csrf_a)
        check("build pantry sugar", s == 201, str(r)[:200])
        s, r = req(a, "POST", "/api/v2/food/prices", {"item": "Lentils", "store": "Chaldal", "price": 140, "recorded_date": TODAY_F}, csrf_a)
        check("build price lentils", s == 201, str(r)[:200])
        s, r = req(a, "POST", "/api/v2/food/order-drafts/build", {"store": "chaldal"}, csrf_a)
        check("build order draft 201", s == 201 and r["item"]["status"] == "draft", str(r)[:400])
        check("build skips pantry sugar", s == 201 and any("sugar" in x.lower() for x in r.get("skipped_in_pantry", [])), str(r)[:400])
        check("build prices lentils 140", s == 201 and any(x.get("item") == "Lentils" and x.get("price") == 140 for x in r.get("built_items", [])), str(r)[:400])
        check("build total at least 140", s == 201 and r.get("estimated_total", 0) >= 140, str(r)[:400])

        # 133 restaurants (user-entered listings only)
        s, r = req(a, "POST", "/api/v2/food/restaurants", {"name": "Star Kabab", "cuisine": "Biryani", "area": "Dhanmondi", "price_range": "200-400", "rating": 4.5, "halal": 1, "family_friendly": 1}, csrf_a)
        check("restaurant create", s == 201, str(r)[:200])
        rest_id = r.get("item", {}).get("id")
        s, r = req(a, "GET", "/api/v2/food/restaurants?cuisine=Biryani")
        check("restaurant search cuisine", s == 200 and len(r.get("items", [])) == 1, str(r)[:200])
        # 133 discovery: saved listings + Overpass (offline fallback is honest)
        s, r = req(a, "GET", "/api/v2/food/restaurants/discover?lat=23.81&lon=90.41")
        check("discover 200 local star kabab", s == 200 and any(x.get("name") == "Star Kabab" for x in r.get("local", [])) and isinstance(r.get("live"), list), str(r)[:300])
        s, r = req(a, "GET", "/api/v2/food/restaurants/discover")
        check("discover no coords 400", s == 400, str(s))
        s, r = req(a, "POST", "/api/v2/food/restaurants/%s/rate" % rest_id, {"rating": 5}, csrf_a)
        check("rate restaurant 5", s == 200 and r["item"].get("rating") == 5, str(r)[:200])
        s, r = req(a, "POST", "/api/v2/food/restaurants/%s/rate" % rest_id, {"rating": 9}, csrf_a)
        check("rate restaurant bad 400", s == 400, str(s))

        # 134 diet log — no calories invented
        s, r = req(a, "POST", "/api/v2/food/diet-log", {"meal": "lunch", "dish": "Dal Bhat", "log_date": TODAY_F, "portion": "1 plate"}, csrf_a)
        check("diet log create no calories", s == 201 and r["item"].get("calories_user") is None, str(r)[:200])
        s, r = req(a, "GET", "/api/v2/food/diet-log/daily?date=" + TODAY_F)
        check("diet daily no calorie total", s == 200 and r.get("calories_total_user_entered") is None, str(r)[:200])

        # 135 diet profiles + flags + advice
        s, r = req(a, "POST", "/api/v2/food/diet-profiles", {"person": "Abba", "condition": "diabetes", "doctor_rules": "No sugar, less rice"}, csrf_a)
        check("diet profile create", s == 201, str(r)[:200])
        s, r = req(a, "POST", "/api/v2/food/diet-flags", {"dish": "Mishti", "flag": "avoid", "condition": "diabetes"}, csrf_a)
        check("diet flag create", s == 201, str(r)[:200])
        s, r = req(a, "GET", "/api/v2/food/diet-profiles/advice?condition=diabetes")
        check("diet advice general info", s == 200 and r.get("advice_en") and "not medical advice" in r.get("disclaimer_en", ""), str(r)[:200])

        # 136 ramadan generate (times are user-entered)
        s, r = req(a, "POST", "/api/v2/food/ramadan/generate", {"start_date": TODAY_F, "days": 3, "people": 4, "sehri_time": "04:30", "iftar_time": "18:30"}, csrf_a)
        check("ramadan generate 3 days", s == 201 and r.get("count") == 3, str(r)[:200])
        s, r = req(a, "GET", "/api/v2/food/ramadan")
        check("ramadan list", s == 200 and len(r.get("items", [])) == 3, str(r)[:200])

        # 137 guest plan + quantities + to grocery
        s, r = req(a, "POST", "/api/v2/food/guest-plans", {"event_date": NEXT_WEEK_F, "guests": 10, "meal_type": "lunch", "menu": ["Polao", "Chicken korma"], "budget": 8000}, csrf_a)
        check("guest plan create", s == 201, str(r)[:200])
        gp_id = r.get("item", {}).get("id")
        s, r = req(a, "POST", "/api/v2/food/guest-plans/%s/quantities" % gp_id, {"rice_per_guest_kg": 0.3, "meat_per_guest_g": 200}, csrf_a)
        check("guest quantities 3kg rice 2kg meat", s == 200 and r.get("rice_total_kg") == 3.0 and r.get("meat_total_kg") == 2.0, str(r)[:200])
        s, r = req(a, "POST", "/api/v2/food/guest-plans/%s/to-grocery" % gp_id, {}, csrf_a)
        check("guest plan to grocery", s == 200 and r.get("count") == 2, str(r)[:200])

        # 138 leftovers — completes the v2 partial
        s, r = req(a, "POST", "/api/v2/food/leftovers", {"dish": "Rice", "quantity": "2 plates", "saved_date": TODAY_F}, csrf_a)
        check("leftover create", s == 201, str(r)[:200])
        s, r = req(a, "GET", "/api/v2/food/leftovers/ideas?dish=rice")
        check("leftover ideas fried rice", s == 200 and any("Fried rice" in x for x in r.get("ideas", [])), str(r)[:200])

        # 140 cook session + timers — completes the v2 partial
        s, r = req(a, "GET", "/api/v2/food/recipes?q=Dal%20Bhat")
        dal = [x for x in r.get("items", []) if x.get("title") == "Dal Bhat"]
        check("builtin dal bhat found", s == 200 and dal, str(r)[:200])
        dal_id = dal[0]["id"] if dal else 0
        s, r = req(a, "POST", "/api/v2/food/cook-sessions", {"recipe_id": dal_id}, csrf_a)
        check("cook session create", s == 201 and r["item"].get("dish") == "Dal Bhat", str(r)[:200])
        cs_id = r.get("item", {}).get("id")
        s, r = req(a, "GET", "/api/v2/food/cook-sessions/%s" % cs_id)
        check("cook session steps", s == 200 and r["item"].get("total_steps") == 4 and r["item"].get("current_step_text"), str(r)[:300])
        s, r = req(a, "POST", "/api/v2/food/cook-sessions/%s/timers" % cs_id, {"label": "Simmer dal", "minutes": 15}, csrf_a)
        check("cook timer create", s == 201, str(r)[:200])
        tm_id = r.get("item", {}).get("id")
        s, r = req(a, "POST", "/api/v2/food/timers/%s/done" % tm_id, {}, csrf_a)
        check("cook timer done", s == 200 and r["item"]["done"] == 1, str(r)[:200])
        s, r = req(a, "POST", "/api/v2/food/cook-sessions/%s/next" % cs_id, {}, csrf_a)
        check("cook next step", s == 200 and r.get("current_step") == 1, str(r)[:200])
        s, r = req(a, "POST", "/api/v2/food/cook-sessions", {"recipe_id": 999999, "dish": "x"}, csrf_a)
        check("cook session bad recipe 404", s == 404, str(s))

        # 142 tiffin
        s, r = req(a, "POST", "/api/v2/food/tiffin", {"week_start": TODAY_F, "day": "sun", "dish": "Paratha + egg", "child_name": "Ayaan"}, csrf_a)
        check("tiffin create", s == 201, str(r)[:200])

        # 143 group lunch + members + totals
        s, r = req(a, "POST", "/api/v2/food/group-lunch", {"lunch_date": TODAY_F, "restaurant": "Kacchi Bhai"}, csrf_a)
        check("group lunch create", s == 201, str(r)[:200])
        gl_id = r.get("item", {}).get("id")
        s, r = req(a, "POST", "/api/v2/food/group-lunch/%s/lunch-members" % gl_id, {"name": "Rana", "dish": "Kacchi", "price": 280}, csrf_a)
        check("group lunch member", s == 201, str(r)[:200])
        s, r = req(a, "POST", "/api/v2/food/group-lunch/%s/lunch-members" % gl_id, {"name": "Mim", "dish": "Kacchi", "price": 280, "paid": 1}, csrf_a)
        check("group lunch member 2", s == 201, str(r)[:200])
        s, r = req(a, "GET", "/api/v2/food/group-lunch/%s/totals" % gl_id)
        check("group lunch totals 560/280", s == 200 and r.get("total") == 560 and r.get("paid_total") == 280 and r.get("unpaid_total") == 280, str(r)[:300])

        # 144 allergy profiles + recipe flagging — completes the v2 partial
        s, r = req(a, "POST", "/api/v2/food/allergy-profiles", {"person": "Ayaan", "allergen": "dal", "severity": "moderate"}, csrf_a)
        check("allergy profile create", s == 201, str(r)[:200])
        s, r = req(a, "GET", "/api/v2/food/allergy-profiles/check?recipe_id=%s" % dal_id)
        check("allergy check flags dal", s == 200 and r.get("safe") is False and len(r.get("flagged", [])) == 1, str(r)[:300])
        s, r = req(a, "GET", "/api/v2/food/tiffin/allergy-check?week_start=" + TODAY_F)
        check("tiffin allergy check", s == 200 and isinstance(r.get("items"), list), str(r)[:200])

        # 145 fish/meat order draft
        s, r = req(a, "POST", "/api/v2/food/fish-orders", {"item": "Rui", "cut": "piece", "weight_kg": 1.5, "price": 600, "order_date": TODAY_F}, csrf_a)
        check("fish order create", s == 201, str(r)[:200])
        # 145 cut options + price-lookup draft
        s, r = req(a, "GET", "/api/v2/food/fish-orders/cuts")
        check("fish cuts 3 options", s == 200 and len(r.get("cuts", [])) == 3 and any(c["cut"] == "fillet" for c in r.get("cuts", [])), str(r)[:200])
        s, r = req(a, "POST", "/api/v2/food/prices", {"item": "Rui", "store": "Local bazar", "price": 650, "recorded_date": TODAY_F}, csrf_a)
        check("fish price rui 650", s == 201, str(r)[:200])
        s, r = req(a, "POST", "/api/v2/food/fish-orders/draft", {"item": "Rui", "cut": "fillet", "weight_kg": 2}, csrf_a)
        check("fish draft uses own price 650", s == 201 and r.get("estimated_price") == 650 and r["item"]["status"] == "draft", str(r)[:300])
        s, r = req(a, "POST", "/api/v2/food/fish-orders/draft", {"item": "Hilsa", "cut": "whole"}, csrf_a)
        check("fish draft no price none", s == 201 and r.get("estimated_price") is None, str(r)[:300])

        # 150 seasonal with own prices + add to menu
        s, r = req(a, "POST", "/api/v2/food/prices", {"item": "Mango", "store": "Local bazar", "price": 120, "recorded_date": TODAY_F}, csrf_a)
        check("seasonal price mango", s == 201, str(r)[:200])
        s, r = req(a, "GET", "/api/v2/food/seasonal")
        check("seasonal mango price 120", s == 200 and any(x.get("name", "").startswith("Mango") and x.get("your_price") == 120 for x in r.get("seasons", {}).get("summer", {}).get("items", [])), str(r)[:300])
        s, r = req(a, "POST", "/api/v2/food/seasonal/add-to-menu", {"season": "summer", "items": ["Mango / আম"], "week_start": monday, "day": "sat", "meal": "lunch"}, csrf_a)
        check("seasonal add to menu", s == 201 and r.get("added") == 1, str(r)[:300])
        s, r = req(a, "GET", "/api/v2/food/planner?week_start=%s" % monday)
        check("seasonal mango in planner", s == 200 and any("Mango" in x.get("dish", "") for x in r.get("items", [])), str(r)[:300])
        s, r = req(a, "POST", "/api/v2/food/seasonal/add-to-menu", {"season": "summer", "items": ["Cauliflower / ফুলকপি"], "week_start": monday}, csrf_a)
        check("seasonal wrong season 400", s == 400, str(s))

        # 146 kitchen budget — completes the v2 partial
        _month = TODAY_F[:7]
        s, r = req(a, "POST", "/api/v2/food/kitchen-budgets", {"month": _month, "category": "rice_dal", "limit_amount": 5000}, csrf_a)
        check("kitchen budget create", s == 201, str(r)[:200])
        s, r = req(a, "POST", "/api/v2/food/kitchen-budgets", {"month": _month, "category": "fish_meat", "limit_amount": 8000}, csrf_a)
        check("kitchen budget create 2", s == 201, str(r)[:200])
        s, r = req(a, "GET", "/api/v2/food/kitchen-budgets/report?month=" + _month)
        check("kitchen budget report", s == 200 and r.get("limit_total") == 13000 and r.get("over_budget") is False, str(r)[:300])

        # 147 video recipe + to grocery (ingredients typed by user)
        s, r = req(a, "POST", "/api/v2/food/video-recipes", {"video_url": "https://youtube.example/watch?v=abc", "video_title": "Biryani recipe", "ingredients": ["Rice 1kg", "Chicken 1kg", "Onion"], "steps_summary": "Fry onion, add chicken, layer rice."}, csrf_a)
        check("video recipe create", s == 201, str(r)[:200])
        vr_id = r.get("item", {}).get("id")
        s, r = req(a, "POST", "/api/v2/food/video-recipes/%s/to-grocery" % vr_id, {}, csrf_a)
        check("video recipe to grocery", s == 200 and r.get("count") == 3, str(r)[:200])

        # 148 festival + template + to grocery
        s, r = req(a, "GET", "/api/v2/food/festivals/template?festival=eid_fitr")
        check("festival template", s == 200 and "Semai" in str(r.get("menu", [])), str(r)[:200])
        s, r = req(a, "POST", "/api/v2/food/festivals", {"festival": "eid_fitr", "event_date": NEXT_WEEK_F, "guests": 15, "menu": ["Semai", "Polao"]}, csrf_a)
        check("festival create", s == 201, str(r)[:200])
        fest_id = r.get("item", {}).get("id")
        s, r = req(a, "POST", "/api/v2/food/festivals/%s/to-grocery" % fest_id, {}, csrf_a)
        check("festival to grocery", s == 200 and r.get("count") == 2, str(r)[:200])

        # 149 waste log — completes the v2 partial
        s, r = req(a, "POST", "/api/v2/food/waste", {"item": "Rice", "quantity": "1 plate", "reason": "overcooked", "log_date": TODAY_F}, csrf_a)
        check("waste log create", s == 201, str(r)[:200])
        s, r = req(a, "GET", "/api/v2/food/waste/weekly")
        check("waste weekly", s == 200 and r.get("total_items") == 1 and r.get("tips_en"), str(r)[:200])

        # schedule endpoint + validation
        s, r = req(a, "POST", "/api/v2/food/schedule", {"kind": "nope", "payload": {}, "run_at": "2030-01-01 08:00:00"}, csrf_a)
        check("food schedule bad kind 400", s == 400, str(s))
        s, r = req(a, "POST", "/api/v2/food/schedule", {"kind": "food_expiry_check", "payload": {}, "run_at": "2020-01-01 08:00:00", "repeat": "daily"}, csrf_a)
        check("food schedule expiry daily 201", s == 201 and r.get("job_id"), str(r)[:200])

        # scheduler smoke test: pantry item expiring tomorrow -> reminder
        s, r = req(a, "POST", "/api/v2/food/pantry", {"item": "Milk", "quantity": "1", "unit": "litre", "expiry_date": TOMORROW_F}, csrf_a)
        check("pantry milk expiring create", s == 201, str(r)[:200])
        sys.path.insert(0, TMP)
        import scheduler as _sched
        _ran, _failed = _sched.run_due_once()
        check("scheduler ran expiry job", _ran >= 1 and _failed == 0, "ran=%s failed=%s" % (_ran, _failed))
        s, r = req(a, "GET", "/api/reminders")
        _rems = r.get("reminders", r if isinstance(r, list) else [])
        check("scheduler created expiry reminder", s == 200 and any("Milk" in (x.get("title") or "") for x in _rems), str(r)[:300])

        # v3 AI intents
        s, r = req(a, "POST", "/api/ai/chat", {"message": "price of rice"}, csrf_a)
        check("ai price compare", s == 200 and "Local bazar" in str(r.get("reply", "")), str(r)[:300])
        s, r = req(a, "POST", "/api/ai/chat", {"message": "leftover rice ideas"}, csrf_a)
        check("ai leftover ideas", s == 200 and "Fried rice" in str(r.get("reply", "")), str(r)[:300])
        s, r = req(a, "POST", "/api/ai/chat", {"message": "draft an order"}, csrf_a)
        pv = r.get("preview") or {}
        check("ai order draft preview", s == 200 and pv.get("kind") == "food_order_draft_create" and pv.get("token"), str(r)[:300])
        if pv.get("token"):
            s, r = req(a, "POST", "/api/ai/approve", {"token": pv.get("token")}, csrf_a)
            check("ai order draft approve", s == 200 and r.get("executed") is True, str(r)[:200])
            s, r = req(a, "GET", "/api/v2/food/order-drafts")
            check("ai order draft stored", s == 200 and len(r.get("items", [])) >= 2, str(r)[:200])


        total = PASSED + FAILED
        print("PASS %d/%d" % (PASSED, total))
        return 0 if FAILED == 0 else 1
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    sys.exit(main())
