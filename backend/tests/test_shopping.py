#!/usr/bin/env python3
"""Tests for mod_shopping (Category 8). Stdlib only.
Copies app/ to /tmp, fresh DB, starts server on PORT 18102, exercises
every shopping route + negatives + AI intents via /api/ai/chat.
Usage: python3 app/tests/test_shopping.py  (from repo root)
"""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import urllib.error
import http.cookiejar
from datetime import date

PORT = 18102
BASE = "http://127.0.0.1:%d" % PORT
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DST = "/tmp/v2test_shopping"

PASSED = []
FAILED = []


def check(name, cond, detail=""):
    if cond:
        PASSED.append(name)
        print("PASS %s" % name)
    else:
        FAILED.append(name)
        print("FAIL %s %s" % (name, detail))


class Client:
    def __init__(self):
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
        self.csrf = None

    def req(self, method, path, body=None, csrf=True):
        data = json.dumps(body).encode() if body is not None else None
        r = urllib.request.Request(BASE + path, data=data, method=method)
        r.add_header("Content-Type", "application/json")
        if csrf and self.csrf and method in ("POST", "PUT", "DELETE"):
            r.add_header("X-CSRF-Token", self.csrf)
        try:
            with self.opener.open(r, timeout=15) as resp:
                return resp.status, json.loads(resp.read().decode() or "{}")
        except urllib.error.HTTPError as e:
            try:
                return e.code, json.loads(e.read().decode() or "{}")
            except Exception:
                return e.code, {}
        except Exception as e:
            return 0, {"error": str(e)}

    def get_csrf(self):
        s, d = self.req("GET", "/api/csrf", csrf=False)
        self.csrf = d.get("csrf_token")
        return s == 200 and bool(self.csrf)



def crud_flow(c, base, payload, upd, label, key=None, single=None):
    """create -> list -> get -> update -> delete -> 404 for one resource.
    For sub-resources, base is the parent URL and single the item URL."""
    s, d = c.req("POST", base, payload)
    check(label + " create", s == 201, "got %s %s" % (s, d))
    rid = 0
    if s == 201:
        obj = d.get(key) if key else None
        if obj is None:
            for v in d.values():
                if isinstance(v, dict) and "id" in v:
                    obj = v
                    break
        rid = obj["id"] if obj else 0
    s, d = c.req("GET", base, csrf=False)
    check(label + " list", s == 200 and isinstance(d.get("items"), list), "got %s" % s)
    if rid:
        sb = single or (base + "/%d" % rid)
        s, d = c.req("GET", sb, csrf=False)
        check(label + " get", s == 200, "got %s %s" % (s, d))
        if upd is not None:
            s, d = c.req("PUT", sb, upd)
            check(label + " update", s == 200, "got %s %s" % (s, d))
        s, d = c.req("DELETE", sb, {})
        check(label + " delete", s == 200, "got %s" % s)
        s, _d = c.req("GET", sb, csrf=False)
        check(label + " gone 404", s == 404, "got %s" % s)
    return rid

def main():
    if os.path.exists(DST):
        shutil.rmtree(DST)
    shutil.copytree(SRC, DST, ignore=shutil.ignore_patterns("__pycache__", "app.db"))
    dbpath = os.path.join(DST, "data", "app.db")
    if os.path.exists(dbpath):
        os.remove(dbpath)
    env = dict(os.environ, PORT=str(PORT), CAPTCHA_TEST_MODE="1")
    proc = subprocess.Popen([sys.executable, "server.py"], cwd=DST, env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        c1 = Client()
        ok = False
        for _ in range(40):
            # v3.1: unauthenticated GET /api/csrf is 401 by design (no
            # token is minted without a session) — but a 401 JSON reply
            # still proves the server is up ("/" returns HTML, which
            # this client's req() cannot parse).
            s, _ = c1.req("GET", "/api/csrf", csrf=False)
            if s in (200, 401):
                ok = True
                break
            time.sleep(0.5)
        check("server up", ok)
        if not ok:
            return 1

        anon = Client()
        s, _ = anon.req("GET", "/api/v2/shopping/wishlist", csrf=False)
        check("401 unauth wishlist", s == 401, "got %s" % s)

        s, d = c1.req("POST", "/api/auth/register", {"name": "Shop One", "email": "s1@example.com", "password": "password123"}, csrf=False)
        check("register u1", s in (200, 201), "got %s %s" % (s, d))
        s, d = c1.req("POST", "/api/auth/login", {"email": "s1@example.com", "password": "password123"}, csrf=False)
        check("login u1", s == 200, "got %s" % s)
        check("csrf u1", c1.get_csrf())
        month = date.today().strftime("%Y-%m")

        # wishlist CRUD + repair-vs-replace
        s, d = c1.req("POST", "/api/v2/shopping/wishlist", {"item": "Ceiling fan", "desired_price": 3000, "priority": "high", "shop": "Daraz", "repair_cost": 500, "replacement_cost": 3000})
        check("wishlist create", s == 201 and d["item"]["repair_vs_replace"] == "repair", "got %s %s" % (s, d))
        wid = d["item"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/shopping/wishlist", {"item": "Bad link", "link": "not-a-url"})
        check("wishlist bad link 400", s == 400, "got %s" % s)
        s, d = c1.req("POST", "/api/v2/shopping/wishlist", {"item": "Neg", "desired_price": -5})
        check("wishlist negative price 400", s == 400, "got %s" % s)
        s, d = c1.req("GET", "/api/v2/shopping/wishlist/%d" % wid, csrf=False)
        check("wishlist get", s == 200 and d["item"]["item"] == "Ceiling fan", "got %s" % d)
        s, d = c1.req("PUT", "/api/v2/shopping/wishlist/%d" % wid, {"gift_for": "Abbu"})
        check("wishlist update", s == 200 and d["item"]["gift_for"] == "Abbu", "got %s" % d)

        # price tracker + deal alert
        s, d = c1.req("POST", "/api/v2/shopping/prices", {"wishlist_id": wid, "item": "Ceiling fan", "shop": "Daraz", "price": 2900, "recorded_on": "2026-12-01"})
        check("price create", s == 201, "got %s %s" % (s, d))
        pid = d["price"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/shopping/prices", {"wishlist_id": 999999, "item": "X", "price": 10})
        check("price bad wishlist 404", s == 404, "got %s" % s)
        s, d = c1.req("GET", "/api/v2/shopping/prices?wishlist_id=%d" % wid, csrf=False)
        check("price list filtered", s == 200 and len(d["items"]) == 1, "got %s" % d)
        s, d = c1.req("GET", "/api/v2/shopping/wishlist", csrf=False)
        check("deal alert fires", s == 200 and d["items"][0].get("deal_alert") is True, "got %s" % d)

        # 176/177 price history + fake-discount check
        s, d = c1.req("POST", "/api/v2/shopping/prices", {"wishlist_id": wid, "item": "Ceiling fan", "shop": "Daraz", "price": 2800, "recorded_on": "2026-12-02"})
        check("price history 2nd entry", s == 201, "got %s %s" % (s, d))
        s, d = c1.req("POST", "/api/v2/shopping/prices", {"wishlist_id": wid, "item": "Ceiling fan", "shop": "Daraz", "price": 3200, "recorded_on": "2026-12-03"})
        check("price history 3rd entry", s == 201, "got %s %s" % (s, d))
        s, d = c1.req("GET", "/api/v2/shopping/wishlist/%d/price-history" % wid, csrf=False)
        check("price history highest 3200 lowest 2800", s == 200 and d.get("highest") == 3200 and d.get("lowest") == 2800 and d.get("latest") == 3200 and len(d.get("history", [])) == 3, "got %s" % str(d)[:400])
        check("price history verdict price_up", s == 200 and d.get("verdict") == "price_up", "got %s" % str(d)[:300])
        s, d = c1.req("GET", "/api/v2/shopping/wishlist/%d/price-history?claimed_was=4000" % wid, csrf=False)
        check("price history inflated was-price", s == 200 and d.get("verdict") == "inflated_was_price", "got %s" % str(d)[:300])
        s, d = c1.req("GET", "/api/v2/shopping/wishlist/999999/price-history", csrf=False)
        check("price history bad wishlist 404", s == 404, "got %s" % s)

        # shopping lists
        s, d = c1.req("POST", "/api/v2/shopping/lists", {"name": "Weekly bazaar"})
        check("list create", s == 201, "got %s %s" % (s, d))
        lid = d["list"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/shopping/lists/%d/items" % lid, {"item": "Rice", "quantity": 5})
        check("list item add", s == 201, "got %s %s" % (s, d))
        li = d["item"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/shopping/lists/999999/items", {"item": "X"})
        check("list item bad list 404", s == 404, "got %s" % s)
        s, d = c1.req("PUT", "/api/v2/shopping/list-items/%d" % li, {"done": True})
        check("list item toggle", s == 200 and d["item"]["done"] == 1, "got %s" % d)
        s, d = c1.req("GET", "/api/v2/shopping/lists/%d" % lid, csrf=False)
        check("list get with items", s == 200 and len(d["list"]["items"]) == 1, "got %s" % d)
        s, d = c1.req("DELETE", "/api/v2/shopping/list-items/%d" % li, {})
        check("list item delete", s == 200, "got %s" % s)

        # orders
        s, d = c1.req("POST", "/api/v2/shopping/orders", {"order_id": "DZ-12345", "shop": "Daraz", "amount": 1450, "status": "shipped", "delivery_date": "2026-12-05"})
        check("order create", s == 201 and d["order"]["order_id"] == "DZ-12345", "got %s %s" % (s, d))
        oid = d["order"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/shopping/orders", {"order_id": "X", "status": "flying"})
        check("order bad status 400", s == 400, "got %s" % s)
        s, d = c1.req("GET", "/api/v2/shopping/orders/%d" % oid, csrf=False)
        check("order get", s == 200, "got %s" % s)
        s, d = c1.req("PUT", "/api/v2/shopping/orders/%d" % oid, {"status": "delivered"})
        check("order update", s == 200 and d["order"]["status"] == "delivered", "got %s" % d)

        # compare + EMI maths
        s, d = c1.req("POST", "/api/v2/shopping/compare", {"item": "Phone", "shop": "Daraz", "price": 24000, "months": 12})
        check("compare create EMI", s == 201 and d["entry"]["monthly"] == 2000.0, "got %s %s" % (s, d))
        cmp1 = d["entry"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/shopping/compare", {"item": "Phone", "shop": "Local shop", "price": 22000})
        check("compare create 2nd shop", s == 201, "got %s" % s)
        cmp2 = d["entry"]["id"] if s == 201 else 0
        s, d = c1.req("GET", "/api/v2/shopping/compare?item=Phone", csrf=False)
        check("compare cheapest", s == 200 and d["cheapest_by_item"].get("Phone") == "Local shop", "got %s" % d)

        # coupons
        s, d = c1.req("POST", "/api/v2/shopping/coupons", {"code": "EID10", "shop": "Daraz", "discount": "10%", "expiry_date": "2026-12-31"})
        check("coupon create", s == 201, "got %s %s" % (s, d))
        cid = d["coupon"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/shopping/coupons", {"code": "BAD", "expiry_date": "31-12-2026"})
        check("coupon bad date 400", s == 400, "got %s" % s)
        s, d = c1.req("PUT", "/api/v2/shopping/coupons/%d" % cid, {"used": True})
        check("coupon mark used", s == 200 and d["coupon"]["used"] == 1, "got %s" % d)

        # 187 coupon best-saving (own coupons only; used/expired excluded)
        s, d = c1.req("POST", "/api/v2/shopping/coupons", {"code": "BKASH10", "shop": "", "discount": "10%", "expiry_date": "2027-01-01"})
        check("coupon bkash10 create", s == 201, "got %s %s" % (s, d))
        s, d = c1.req("POST", "/api/v2/shopping/coupons", {"code": "DARAZ200", "shop": "Daraz", "discount": "200", "expiry_date": "2026-12-05"})
        check("coupon daraz200 create", s == 201, "got %s %s" % (s, d))
        s, d = c1.req("POST", "/api/v2/shopping/coupons", {"code": "OLD50", "shop": "", "discount": "50%", "expiry_date": "2026-01-01"})
        check("coupon expired create", s == 201, "got %s %s" % (s, d))
        s, d = c1.req("GET", "/api/v2/shopping/coupons/best?amount=1000", csrf=False)
        check("coupon best daraz200", s == 200 and d.get("best", {}).get("code") == "DARAZ200" and d["best"]["saving"] == 200 and d["best"]["you_pay"] == 800 and len(d.get("options", [])) == 2, "got %s" % str(d)[:400])
        s, d = c1.req("GET", "/api/v2/shopping/coupons/best?amount=1000&shop=Daraz", csrf=False)
        check("coupon best shop filter", s == 200 and len(d.get("options", [])) == 2 and d.get("best", {}).get("code") == "DARAZ200" and d["options"][0]["expiring_soon"] is True, "got %s" % str(d)[:300])
        s, d = c1.req("GET", "/api/v2/shopping/coupons", csrf=False)
        _cids = [x["id"] for x in d.get("items", []) if x.get("code") in ("BKASH10", "DARAZ200", "OLD50")]
        for _cid in _cids:
            c1.req("DELETE", "/api/v2/shopping/coupons/%d" % _cid, {})

        # 199 bazar check from own recorded prices
        s, d = c1.req("POST", "/api/v2/shopping/compare", {"item": "Rice", "shop": "Local bazar", "price": 300})
        check("bazar rice local", s == 201, "got %s %s" % (s, d))
        s, d = c1.req("POST", "/api/v2/shopping/compare", {"item": "Rice", "shop": "Chaldal", "price": 320})
        check("bazar rice chaldal", s == 201, "got %s %s" % (s, d))
        s, d = c1.req("POST", "/api/v2/shopping/compare", {"item": "Oil", "shop": "Local bazar", "price": 180})
        check("bazar oil local", s == 201, "got %s %s" % (s, d))
        s, d = c1.req("GET", "/api/v2/shopping/bazar?items=Rice,Oil", csrf=False)
        check("bazar cheapest total 480", s == 200 and d.get("total_cheapest") == 480 and d["items"][0].get("cheapest", {}).get("shop") == "Local bazar", "got %s" % str(d)[:400])
        s, d = c1.req("GET", "/api/v2/shopping/bazar?items=Salt", csrf=False)
        check("bazar unknown item noted", s == 200 and d["items"][0].get("cheapest") is None, "got %s" % str(d)[:300])

        # 186 second-hand check (depreciation estimate + checklist + draft)
        s, d = c1.req("POST", "/api/v2/shopping/used/check", {"category": "phone", "item": "iPhone 12", "new_price": 80000, "asking_price": 30000, "age_months": 24, "condition": "good"})
        check("used check fair 34000", s == 200 and d.get("fair_estimate") == 34000.0 and d.get("verdict") == "fair" and len(d.get("checklist", [])) == 5 and "iPhone 12" in d.get("contact_draft", ""), "got %s" % str(d)[:400])
        s, d = c1.req("POST", "/api/v2/shopping/used/check", {"category": "phone", "item": "iPhone 12", "new_price": 80000, "asking_price": 50000, "age_months": 24, "condition": "good"})
        check("used check overpriced", s == 200 and d.get("verdict") == "overpriced", "got %s" % str(d)[:300])
        s, d = c1.req("POST", "/api/v2/shopping/used/check", {"category": "phone", "item": "iPhone 12", "new_price": 80000, "asking_price": 30000})
        check("used check no age 400", s == 400, "got %s" % s)
        s, d = c1.req("GET", "/api/v2/shopping/coupons", csrf=False)
        check("coupon list", s == 200 and len(d["items"]) == 1, "got %s" % d)

        # budgets + alerts from real expenses
        s, d = c1.req("POST", "/api/v2/shopping/budgets", {"category": "shopping", "limit_amount": 1000, "month": month})
        check("budget create", s == 201, "got %s %s" % (s, d))
        bid = d["budget"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/shopping/budgets", {"category": "x", "limit_amount": 1, "month": "2026-13"})
        check("budget bad month 400", s == 400, "got %s" % s)
        s, d = c1.req("POST", "/api/expenses", {"title": "Bazaar", "amount": 1200, "category": "shopping"})
        check("v1 expense for alert", s in (200, 201), "got %s" % s)
        s, d = c1.req("GET", "/api/v2/shopping/budget-alerts?month=%s" % month, csrf=False)
        check("budget alert over", s == 200 and len(d["alerts"]) == 1 and d["alerts"][0]["over"] is True and d["alerts"][0]["spent"] >= 1200, "got %s" % d)
        s, d = c1.req("GET", "/api/v2/shopping/budget-alerts?month=bad", csrf=False)
        check("budget alerts bad month 400", s == 400, "got %s" % s)

        # other-user access -> 403
        c2 = Client()
        s, d = c2.req("POST", "/api/auth/register", {"name": "Shop Two", "email": "s2@example.com", "password": "password123"}, csrf=False)
        s, d = c2.req("POST", "/api/auth/login", {"email": "s2@example.com", "password": "password123"}, csrf=False)
        check("login u2", s == 200, "got %s" % s)
        c2.get_csrf()
        s, d = c2.req("GET", "/api/v2/shopping/wishlist/%d" % wid, csrf=False)
        check("other-user wishlist 403", s == 403, "got %s" % s)
        s, d = c2.req("DELETE", "/api/v2/shopping/orders/%d" % oid, {})
        check("other-user order delete 403", s == 403, "got %s" % s)
        s, d = c2.req("GET", "/api/v2/shopping/wishlist", csrf=False)
        check("u2 sees no wishlist", s == 200 and len(d["items"]) == 0, "got %s" % d)

        # AI intents via chat + approve.
        # NOTE: the English word "wishlist" contains the family module's
        # "wish" trigger, and mod_family loads first, so the English
        # phrasing is shadowed (see report). The Bengali phrasing reaches
        # this module directly and exercises the same intent end-to-end.
        s, d = c1.req("POST", "/api/ai/chat", {"message": "উইশলিস্টে হেডফোন যোগ করো 5000 টাকা"})
        pv = d.get("preview") or {}
        check("ai wishlist preview", s == 200 and pv.get("kind") == "shop_wishlist_add", "got %s %s" % (s, d))
        if pv.get("kind") == "shop_wishlist_add" and pv.get("token"):
            s, d = c1.req("POST", "/api/ai/approve", {"token": pv["token"]})
            check("ai wishlist approve", s == 200 and d.get("executed") is True, "got %s %s" % (s, d))
            s, d = c1.req("GET", "/api/v2/shopping/wishlist", csrf=False)
            check("ai wishlist saved", s == 200 and any("হেডফোন" in (w.get("item") or "") for w in d["items"]), "got %s" % d)
        else:
            check("ai wishlist approve", False, "no preview token")
            check("ai wishlist saved", False, "no preview token")
        s, d = c1.req("POST", "/api/ai/chat", {"message": "make a shopping list Eid bazaar"})
        pv = d.get("preview") or {}
        check("ai list preview", s == 200 and pv.get("kind") == "shop_list_create", "got %s %s" % (s, d))
        if pv.get("kind") == "shop_list_create" and pv.get("token"):
            s, d = c1.req("POST", "/api/ai/approve", {"token": pv["token"]})
            check("ai list approve", s == 200 and d.get("executed") is True, "got %s %s" % (s, d))
        else:
            check("ai list approve", False, "no preview token")

        # ---- v3 additions (features 178,182-185,190,191,193-196,198) ----
        crud_flow(c1, "/api/v2/shopping/size-profiles",
                  {"person": "Me", "height_cm": 170, "weight_kg": 65, "fit": "regular", "foot_cm": 26, "chest_cm": 96},
                  {"fit": "slim"}, "v3 size profile", "size_profile")
        crud_flow(c1, "/api/v2/shopping/size-charts",
                  {"brand": "Aarong", "item_type": "shoe", "size_label": "42", "measurement_cm": 26.5},
                  {"size_label": "43"}, "v3 size chart", "size_chart")
        s, d = c1.req("POST", "/api/v2/shopping/size-charts", {"brand": "Aarong", "item_type": "shoe", "size_label": "41", "measurement_cm": 25.5})
        check("v3 size chart 2 create", s == 201, "got %s %s" % (s, d))
        sc2 = d["size_chart"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/shopping/size-charts", {"brand": "Aarong", "item_type": "shoe", "size_label": "42", "measurement_cm": 26.5})
        check("v3 size chart 42 create", s == 201, "got %s %s" % (s, d))
        _sc42 = d["size_chart"]["id"] if s == 201 else 0
        s, d = c1.req("GET", "/api/v2/shopping/size-recommend?brand=Aarong&item_type=shoe&measurement_cm=26.4", csrf=False)
        check("v3 size recommend", s == 200 and d["recommendation"]["size_label"] == "42", "got %s" % d)
        s, d = c1.req("DELETE", "/api/v2/shopping/size-charts/%d" % _sc42, {})
        check("v3 size chart 42 delete", s == 200, "got %s" % s)
        s, d = c1.req("GET", "/api/v2/shopping/size-recommend?brand=Nobody&item_type=shoe&measurement_cm=26", csrf=False)
        check("v3 size recommend no chart 404", s == 404, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/shopping/size-charts/%d" % sc2, {})
        check("v3 size chart 2 delete", s == 200, "got %s" % s)

        crud_flow(c1, "/api/v2/shopping/baby-profiles",
                  {"child_name": "Ayaan", "age_months": 6},
                  {"age_months": 7}, "v3 baby profile", "baby_profile")
        s, d = c1.req("POST", "/api/v2/shopping/baby-profiles", {"child_name": "Mia", "age_months": 12})
        check("v3 baby profile 2 create", s == 201, "got %s %s" % (s, d))
        bp = d["baby_profile"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/shopping/baby-profiles/%d/subs" % bp, {"product": "Diapers", "usage_per_day": 4, "stock_qty": 20, "price": 900, "delivery_interval_days": 14})
        check("v3 baby sub create days_left", s == 201 and d["baby_sub"]["days_left"] == 5, "got %s %s" % (s, d))
        bs = d["baby_sub"]["id"] if s == 201 else 0
        s, d = c1.req("GET", "/api/v2/shopping/baby-profiles/%d/subs" % bp, csrf=False)
        check("v3 baby sub list", s == 200 and len(d["items"]) == 1, "got %s" % d)
        s, d = c1.req("PUT", "/api/v2/shopping/baby-subs/%d" % bs, {"stock_qty": 8})
        check("v3 baby sub update low", s == 200 and d["baby_sub"]["running_low"] is True, "got %s" % d)
        s, d = c1.req("POST", "/api/v2/shopping/baby-subs/%d/schedule-refill" % bs, {"run_at": "2026-12-05 09:00:00", "repeat": "weekly"})
        check("v3 baby refill schedule", s == 201 and d["job"]["kind"] == "shop_baby_refill_reminder", "got %s %s" % (s, d))
        s, d = c1.req("DELETE", "/api/v2/shopping/baby-subs/%d" % bs, {})
        check("v3 baby sub delete", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/shopping/baby-profiles/%d" % bp, {})
        check("v3 baby profile 2 delete", s == 200, "got %s" % s)

        crud_flow(c1, "/api/v2/shopping/medicines",
                  {"name": "Napa", "dose": "500mg", "qty": 20, "pharmacy": "Lazz Pharma", "price": 60, "expiry_date": "2027-01-01", "refill_date": "2026-12-10"},
                  {"qty": 10}, "v3 medicine", "medicine")
        s, d = c1.req("POST", "/api/v2/shopping/medicines", {"name": "Napa", "dose": "500mg", "qty": 20})
        check("v3 medicine 500mg create", s == 201, "got %s %s" % (s, d))
        med1 = d["medicine"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/shopping/medicines", {"name": "Napa", "dose": "250mg", "qty": 10})
        check("v3 medicine dose conflict", s == 201 and d["medicine"]["dose_conflict"] is True, "got %s %s" % (s, d))
        med2 = d["medicine"]["id"] if s == 201 else 0
        s, d = c1.req("DELETE", "/api/v2/shopping/medicines/%d" % med2, {})
        check("v3 medicine 2 delete", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/shopping/medicines/%d" % med1, {})
        check("v3 medicine 1 delete", s == 200, "got %s" % s)

        # 183 medicine order draft (typed + from saved) + refill reminder
        s, d = c1.req("POST", "/api/v2/shopping/medicines", {"name": "Napa", "dose": "500mg", "qty": 20, "pharmacy": "Lazz Pharma", "price": 60, "refill_date": "2026-12-10"})
        check("v3 medicine draft source create", s == 201, "got %s %s" % (s, d))
        _med = d["medicine"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/shopping/medicines/order-draft", {"medicine_ids": [_med]})
        check("v3 medicine order draft saved", s == 201 and d.get("total") == 60 and d["draft"]["status"] == "draft" and d["items"][0]["name"] == "Napa", "got %s %s" % (s, d))
        _mod = d["draft"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/shopping/medicines/order-draft", {"items": [{"name": "Paracetamol", "dose": "500mg", "qty": 2, "price": 30}]})
        check("v3 medicine order draft typed", s == 201 and d.get("total") == 30, "got %s %s" % (s, d))
        s, d = c1.req("POST", "/api/v2/shopping/medicines/order-drafts/%d/approve" % _mod, {})
        check("v3 medicine draft approve not sent", s == 200 and d["draft"]["status"] == "approved" and "NOT sent" in d.get("note_en", ""), "got %s %s" % (s, d))
        s, d = c1.req("GET", "/api/v2/shopping/medicines/order-drafts", csrf=False)
        check("v3 medicine drafts listed", s == 200 and len(d.get("items", [])) == 2, "got %s" % str(d)[:300])
        s, d = c1.req("POST", "/api/v2/shopping/medicines/%d/schedule-refill" % _med, {"run_at": "2026-12-05 09:00:00", "repeat": "once"})
        check("v3 medicine refill scheduled", s == 201 and d.get("job", {}).get("kind") == "shop_medicine_refill_reminder", "got %s %s" % (s, d))

        crud_flow(c1, "/api/v2/shopping/beauty-profiles",
                  {"skin_type": "oily", "concerns": "acne"},
                  {"concerns": "acne and dullness"}, "v3 beauty profile", "beauty_profile")
        s, d = c1.req("POST", "/api/v2/shopping/beauty-profiles", {"skin_type": "dry", "concerns": "dryness"})
        check("v3 beauty profile 2 create", s == 201, "got %s %s" % (s, d))
        bpr = d["beauty_profile"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/shopping/beauty-profiles/%d/products" % bpr, {"product": "Face wash", "ingredients": "salicylic acid", "routine": "morning", "outcome": "worked", "rating": 4, "price": 350})
        check("v3 beauty product create", s == 201, "got %s %s" % (s, d))
        bpd = d["beauty_product"]["id"] if s == 201 else 0
        s, d = c1.req("GET", "/api/v2/shopping/beauty-profiles/%d/products" % bpr, csrf=False)
        check("v3 beauty product list", s == 200 and len(d["items"]) == 1, "got %s" % d)
        s, d = c1.req("DELETE", "/api/v2/shopping/beauty-products/%d" % bpd, {})
        check("v3 beauty product delete", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/shopping/beauty-profiles/%d" % bpr, {})
        check("v3 beauty profile 2 delete", s == 200, "got %s" % s)

        crud_flow(c1, "/api/v2/shopping/furniture",
                  {"room": "Living room", "item": "Sofa", "length_cm": 200, "width_cm": 90, "room_length_cm": 400, "room_width_cm": 300, "material": "wood", "price": 25000, "delivery_cost": 1000},
                  {"price": 24000}, "v3 furniture", "furniture")
        s, d = c1.req("POST", "/api/v2/shopping/furniture", {"room": "Bedroom", "item": "King bed", "length_cm": 300, "width_cm": 250, "room_length_cm": 280, "room_width_cm": 250, "price": 40000})
        check("v3 furniture too big", s == 201 and d["furniture"]["fits"] is False, "got %s %s" % (s, d))
        furn2 = d["furniture"]["id"] if s == 201 else 0
        s, d = c1.req("DELETE", "/api/v2/shopping/furniture/%d" % furn2, {})
        check("v3 furniture 2 delete", s == 200, "got %s" % s)

        s, d = c1.req("POST", "/api/v2/shopping/review-checks", {"product": "Phone X", "shop": "Daraz", "claimed_rating": 4.9, "total_reviews": 100, "five_star_count": 95, "reviews_text": "Best phone ever!\nBest phone ever!\nBest phone ever!\nGreat product\nNice"})
        check("v3 review check suspicion", s == 201 and d["review_check"]["suspicion_score"] >= 50, "got %s %s" % (s, d))
        rc = d["review_check"]["id"] if s == 201 else 0
        s, d = c1.req("GET", "/api/v2/shopping/review-checks", csrf=False)
        check("v3 review check list", s == 200 and len(d["items"]) == 1, "got %s" % d)
        s, d = c1.req("PUT", "/api/v2/shopping/review-checks/%d" % rc, {"note": "checked"})
        check("v3 review check update", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/shopping/review-checks/%d" % rc, {})
        check("v3 review check delete", s == 200, "got %s" % s)

        crud_flow(c1, "/api/v2/shopping/outfits",
                  {"occasion": "eid", "season": "summer", "total_budget": 10000},
                  {"total_budget": 12000}, "v3 outfit", "outfit")
        s, d = c1.req("POST", "/api/v2/shopping/outfits", {"occasion": "wedding", "season": "winter", "total_budget": 20000})
        check("v3 outfit 2 create", s == 201, "got %s %s" % (s, d))
        of = d["outfit"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/shopping/outfits/%d/items" % of, {"item": "Panjabi", "price": 3500, "shop": "Aarong"})
        check("v3 outfit item create", s == 201, "got %s %s" % (s, d))
        oi = d["outfit_item"]["id"] if s == 201 else 0
        s, d = c1.req("GET", "/api/v2/shopping/outfits/%d" % of, csrf=False)
        check("v3 outfit total", s == 200 and d["outfit"]["items_total"] == 3500.0 and d["outfit"]["within_budget"] is True, "got %s" % d)
        s, d = c1.req("DELETE", "/api/v2/shopping/outfit-items/%d" % oi, {})
        check("v3 outfit item delete", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/shopping/outfits/%d" % of, {})
        check("v3 outfit 2 delete", s == 200, "got %s" % s)

        crud_flow(c1, "/api/v2/shopping/sales",
                  {"name": "Daraz 11.11", "sale_date": "2026-11-11", "shop": "Daraz"},
                  {"note": "big sale"}, "v3 sale", "sale")
        s, d = c1.req("POST", "/api/v2/shopping/sales", {"name": "Eid Sale", "sale_date": "2027-03-20", "shop": "Aarong"})
        check("v3 sale 2 create", s == 201, "got %s %s" % (s, d))
        sl = d["sale"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/shopping/sales/%d/items" % sl, {"item": "Panjabi", "expected_price": 3000})
        check("v3 sale item create", s == 201, "got %s %s" % (s, d))
        si = d["sale_item"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/shopping/sales/%d/schedule-reminder" % sl, {"run_at": "2027-03-13 09:00:00", "repeat": "once"})
        check("v3 sale schedule", s == 201 and d["job"]["kind"] == "shop_sale_reminder", "got %s %s" % (s, d))
        s, d = c1.req("DELETE", "/api/v2/shopping/sale-items/%d" % si, {})
        check("v3 sale item delete", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/shopping/sales/%d" % sl, {})
        check("v3 sale 2 delete", s == 200, "got %s" % s)

        crud_flow(c1, "/api/v2/shopping/auth-checks",
                  {"product": "Watch", "brand": "Casio", "seller": "Unknown shop", "price": 1000, "official_price": 5000},
                  {"verdict_note": "suspicious"}, "v3 auth check", "auth_check")
        s, d = c1.req("POST", "/api/v2/shopping/auth-checks", {"product": "Perfume", "brand": "Dior", "seller": "Mall shop", "price": 4500, "official_price": 5000, "serial": "ABC123"})
        check("v3 auth check low risk", s == 201 and d["auth_check"]["risk"] == "low", "got %s %s" % (s, d))
        ac2 = d["auth_check"]["id"] if s == 201 else 0
        s, d = c1.req("DELETE", "/api/v2/shopping/auth-checks/%d" % ac2, {})
        check("v3 auth check 2 delete", s == 200, "got %s" % s)

        crud_flow(c1, "/api/v2/shopping/custom-orders",
                  {"order_type": "cake", "custom_text": "Happy Birthday Ayaan", "details": "Chocolate, 2kg", "due_date": "2026-12-25", "price": 2500, "status": "draft"},
                  {"status": "approved"}, "v3 custom order", "custom_order")
        crud_flow(c1, "/api/v2/shopping/sub-boxes",
                  {"box_type": "books", "provider": "BookBox", "price_per_box": 1200, "next_delivery": "2026-12-15", "status": "active"},
                  {"status": "paused"}, "v3 sub box", "sub_box")
        crud_flow(c1, "/api/v2/shopping/intl-orders",
                  {"item": "Headphones", "shop": "Amazon", "country": "USA", "price_usd": 100, "fx_rate": 120, "shipping_bdt": 500, "duty_percent": 10, "delivery_days": 14},
                  {"delivery_days": 21}, "v3 intl order", "intl_order")
        s, d = c1.req("POST", "/api/v2/shopping/intl-orders", {"item": "Watch", "shop": "AliExpress", "country": "China", "price_usd": 50, "fx_rate": 120, "shipping_bdt": 200, "duty_percent": 5})
        check("v3 intl total maths", s == 201 and d["intl_order"]["total_bdt_estimate"] == 6500.0, "got %s %s" % (s, d))
        io2 = d["intl_order"]["id"] if s == 201 else 0
        s, d = c1.req("DELETE", "/api/v2/shopping/intl-orders/%d" % io2, {})
        check("v3 intl order 2 delete", s == 200, "got %s" % s)

        # v3 negatives
        s, d = c1.req("POST", "/api/v2/shopping/size-charts", {"brand": "X", "item_type": "hat", "size_label": "M", "measurement_cm": 10})
        check("v3 size chart bad type 400", s == 400, "got %s" % s)
        s, d = c1.req("POST", "/api/v2/shopping/medicines", {"name": "X", "expiry_date": "bad"})
        check("v3 medicine bad date 400", s == 400, "got %s" % s)
        s, d = c2.req("GET", "/api/v2/shopping/medicines/1", csrf=False)
        check("v3 other-user medicine 403-or-404", s in (403, 404), "got %s" % s)
        s, d = c1.req("GET", "/api/v2/shopping/scheduled-jobs", csrf=False)
        check("v3 scheduled jobs list", s == 200 and any(j["kind"] == "shop_baby_refill_reminder" for j in d["items"]), "got %s" % d)

        # v3 scheduler executor smoke (in-process, temp DB)
        import sqlite3 as _sq
        sys.path.insert(0, DST)
        from modules import mod_shopping as _ms
        _conn = _sq.connect(os.path.join(DST, "data", "app.db"))
        _conn.row_factory = _sq.Row
        _res = _ms.SCHEDULED_ACTIONS["shop_baby_refill_reminder"](_conn, {"id": 1}, {"sub_id": 999999, "title": "Baby refill test"})
        check("v3 scheduler baby exec", _res.get("reminder_created") is True, "got %s" % _res)
        _n = _conn.execute("SELECT COUNT(*) FROM reminders WHERE user_id=1 AND title='Baby refill test'").fetchone()[0]
        check("v3 scheduler baby reminder row", _n >= 1, "got %s" % _n)
        _conn.close()

        # v3 AI intent via chat + approve
        s, d = c1.req("POST", "/api/ai/chat", {"message": "pharmacy order: Napa 500mg"})
        pv = d.get("preview") or {}
        check("v3 ai medicine preview", s == 200 and pv.get("kind") == "shop_medicine_order_create", "got %s %s" % (s, d))
        if pv.get("token"):
            s, d = c1.req("POST", "/api/ai/approve", {"token": pv["token"]})
            check("v3 ai medicine approve", s == 200 and d.get("executed") is True, "got %s %s" % (s, d))

        # deletes (owner)
        s, d = c1.req("DELETE", "/api/v2/shopping/prices/%d" % pid, {})
        check("price delete", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/shopping/compare/%d" % cmp1, {})
        check("compare delete 1", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/shopping/compare/%d" % cmp2, {})
        check("compare delete 2", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/shopping/coupons/%d" % cid, {})
        check("coupon delete", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/shopping/budgets/%d" % bid, {})
        check("budget delete", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/shopping/orders/%d" % oid, {})
        check("order delete", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/shopping/lists/%d" % lid, {})
        check("list delete", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/shopping/wishlist/%d" % wid, {})
        check("wishlist delete", s == 200, "got %s" % s)
        s, d = c1.req("GET", "/api/v2/shopping/wishlist/%d" % wid, csrf=False)
        check("wishlist gone 404", s == 404, "got %s" % s)

        print("PASS %d/%d" % (len(PASSED), len(PASSED) + len(FAILED)))
        return 0 if not FAILED else 1
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    sys.exit(main())
