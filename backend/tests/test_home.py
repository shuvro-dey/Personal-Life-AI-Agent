#!/usr/bin/env python3
"""Tests for mod_home (Category 9). Stdlib only.
Copies app/ to /tmp, fresh DB, starts server on PORT 18103, exercises
every home route + negatives + AI intents via /api/ai/chat.
Usage: python3 app/tests/test_home.py  (from repo root)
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
from datetime import date, timedelta

PORT = 18103
BASE = "http://127.0.0.1:%d" % PORT
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DST = "/tmp/v2test_home"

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
        s, _ = anon.req("GET", "/api/v2/home/inventory", csrf=False)
        check("401 unauth inventory", s == 401, "got %s" % s)

        s, d = c1.req("POST", "/api/auth/register", {"name": "Home One", "email": "h1@example.com", "password": "password123"}, csrf=False)
        check("register u1", s in (200, 201), "got %s %s" % (s, d))
        s, d = c1.req("POST", "/api/auth/login", {"email": "h1@example.com", "password": "password123"}, csrf=False)
        check("login u1", s == 200, "got %s" % s)
        check("csrf u1", c1.get_csrf())
        month = date.today().strftime("%Y-%m")

        # inventory CRUD
        s, d = c1.req("POST", "/api/v2/home/inventory", {"item": "Ceiling fan", "room": "Bedroom", "quantity": 2, "category": "appliance", "purchase_date": "2025-01-10", "warranty_until": "2027-01-10"})
        check("inventory create", s == 201, "got %s %s" % (s, d))
        inv = d["item"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/home/inventory", {"item": "Bad", "quantity": -1})
        check("inventory negative qty 400", s == 400, "got %s" % s)
        s, d = c1.req("GET", "/api/v2/home/inventory?room=Bedroom", csrf=False)
        check("inventory list room filter", s == 200 and len(d["items"]) == 1 and d["items"][0]["warranty_days_left"] is not None, "got %s" % d)
        s, d = c1.req("GET", "/api/v2/home/inventory/%d" % inv, csrf=False)
        check("inventory get", s == 200, "got %s" % s)
        s, d = c1.req("PUT", "/api/v2/home/inventory/%d" % inv, {"quantity": 3})
        check("inventory update", s == 200 and d["item"]["quantity"] == 3, "got %s" % d)

        # maintenance CRUD + remind
        s, d = c1.req("POST", "/api/v2/home/maintenance", {"task": "AC servicing", "appliance": "AC", "kind": "maintenance", "last_done": "2026-06-01", "next_due": "2020-01-01", "frequency_days": 180})
        check("maintenance create overdue", s == 201 and d["task"]["overdue"] is True, "got %s %s" % (s, d))
        mid = d["task"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/home/maintenance", {"task": "Bad kind", "kind": "rocket"})
        check("maintenance bad kind 400", s == 400, "got %s" % s)
        s, d = c1.req("GET", "/api/v2/home/maintenance", csrf=False)
        check("maintenance list", s == 200 and len(d["items"]) == 1, "got %s" % d)
        s, d = c1.req("PUT", "/api/v2/home/maintenance/%d" % mid, {"next_due": "2027-06-01"})
        check("maintenance update", s == 200 and d["task"]["overdue"] is False, "got %s" % d)
        s, d = c1.req("POST", "/api/v2/home/maintenance/%d/remind" % mid, {})
        check("maintenance remind creates v1 reminder", s == 201 and "reminder" in d, "got %s %s" % (s, d))
        s, d = c1.req("GET", "/api/v2/home/maintenance/%d" % mid, csrf=False)
        check("maintenance get", s == 200, "got %s" % s)

        # meters: usage + bill estimate
        s, d = c1.req("POST", "/api/v2/home/meters", {"utility": "electricity", "reading": 100, "reading_date": "2026-11-01", "rate_per_unit": 10})
        check("meter create 1", s == 201, "got %s %s" % (s, d))
        m1 = d["meter"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/home/meters", {"utility": "electricity", "reading": 150, "reading_date": "2026-12-01", "rate_per_unit": 10})
        check("meter create 2", s == 201, "got %s" % s)
        m2 = d["meter"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/home/meters", {"utility": "rocket", "reading": 1})
        check("meter bad utility 400", s == 400, "got %s" % s)
        s, d = c1.req("GET", "/api/v2/home/meters?utility=electricity", csrf=False)
        check("meter usage+estimate", s == 200 and len(d["items"]) == 2 and d["items"][1]["usage"] == 50 and d["items"][1]["bill_estimate"] == 500, "got %s" % d)

        # 201 electricity bill drafts (typed figures + from-meter estimate; never paid)
        s, d = c1.req("POST", "/api/v2/home/bill-drafts", {"provider": "desco", "account_no": "AC-123", "bill_month": "2026-11", "amount": 1250, "due_date": "2026-12-15"})
        check("bill draft create", s == 201 and d["draft"]["status"] == "draft" and d["draft"]["total_due"] == 1250, "got %s %s" % (s, d))
        # v3.1.3 (sweep, 202): WASA / Titas are recordable bill providers now.
        s, d = c1.req("POST", "/api/v2/home/bill-drafts", {"provider": "wasa", "account_no": "W-1", "bill_month": "2026-11", "amount": 800, "due_date": "2026-12-15"})
        check("bill draft wasa (202)", s == 201, "got %s %s" % (s, d))
        s, d = c1.req("POST", "/api/v2/home/bill-drafts", {"provider": "titas", "account_no": "T-1", "bill_month": "2026-11", "amount": 950, "due_date": "2026-12-15"})
        check("bill draft titas (202)", s == 201, "got %s %s" % (s, d))
        _bd = d["draft"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/home/bill-drafts", {"provider": "unknown", "amount": 100})
        check("bill draft bad provider 400", s == 400, "got %s" % s)
        s, d = c1.req("POST", "/api/v2/home/bill-drafts/%d/approve" % _bd, {})
        check("bill draft approve not paid", s == 200 and d["draft"]["status"] == "approved" and "NOT paid" in d.get("note_en", ""), "got %s %s" % (s, d))
        s, d = c1.req("POST", "/api/v2/home/bill-drafts/from-meter/%d" % m2, {"provider": "dpdc", "account_no": "AC-9", "bill_month": "2026-11", "due_date": "2026-12-20"})
        check("bill draft from meter estimate 500", s == 201 and d["draft"]["amount"] == 500 and "estimate" in d.get("amount_source", ""), "got %s %s" % (s, d))
        _bd2 = d["draft"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/home/bill-drafts/%d/schedule-reminder" % _bd2, {"run_at": "2026-12-19 09:00:00", "repeat": "once"})
        check("bill draft reminder scheduled", s == 201 and d["job"]["kind"] == "home_bill_reminder", "got %s %s" % (s, d))
        s, d = c1.req("POST", "/api/v2/home/bill-drafts/%d/mark-paid" % _bd, {})
        check("bill draft mark paid", s == 200 and d["draft"]["status"] == "paid", "got %s %s" % (s, d))
        s, d = c1.req("GET", "/api/v2/home/bill-drafts", csrf=False)
        check("bill drafts listed 4", s == 200 and len(d["items"]) == 4, "got %s" % str(d)[:300])

        # chores
        s, d = c1.req("POST", "/api/v2/home/chores", {"chore": "Wash dishes", "assigned_to": "Shuvro", "day_of_week": "all"})
        check("chore create", s == 201, "got %s %s" % (s, d))
        ch = d["chore"]["id"] if s == 201 else 0
        s, d = c1.req("PUT", "/api/v2/home/chores/%d" % ch, {"done": True})
        check("chore toggle done", s == 200 and d["chore"]["done"] == 1, "got %s" % d)
        s, d = c1.req("GET", "/api/v2/home/chores", csrf=False)
        check("chore list", s == 200 and len(d["items"]) == 1, "got %s" % d)

        # members
        s, d = c1.req("POST", "/api/v2/home/members", {"name": "Abbu", "role": "Father", "age_group": "elderly"})
        check("member create", s == 201, "got %s %s" % (s, d))
        mem = d["member"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/home/members", {"name": "X", "age_group": "alien"})
        check("member bad age_group 400", s == 400, "got %s" % s)
        s, d = c1.req("PUT", "/api/v2/home/members/%d" % mem, {"role": "Head of family"})
        check("member update", s == 200 and d["member"]["role"] == "Head of family", "got %s" % d)
        s, d = c1.req("GET", "/api/v2/home/members", csrf=False)
        check("member list", s == 200 and len(d["items"]) == 1, "got %s" % d)

        # schedules
        s, d = c1.req("POST", "/api/v2/home/schedules", {"title": "Load-shedding", "kind": "load_shedding", "days": "Mon, Tue", "time_from": "18:00", "time_to": "19:00"})
        check("schedule create", s == 201, "got %s %s" % (s, d))
        sch = d["schedule"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/home/schedules", {"title": "Bad", "time_from": "6pm"})
        check("schedule bad time 400", s == 400, "got %s" % s)
        s, d = c1.req("PUT", "/api/v2/home/schedules/%d" % sch, {"time_to": "19:30"})
        check("schedule update", s == 200 and d["schedule"]["time_to"] == "19:30", "got %s" % d)

        # issues
        s, d = c1.req("POST", "/api/v2/home/issues", {"title": "Loud music at night", "detail": "Neighbour plays music after 11pm"})
        check("issue create", s == 201, "got %s %s" % (s, d))
        iss = d["issue"]["id"] if s == 201 else 0
        s, d = c1.req("PUT", "/api/v2/home/issues/%d" % iss, {"status": "resolved"})
        check("issue resolve", s == 200 and d["issue"]["status"] == "resolved", "got %s" % d)
        s, d = c1.req("GET", "/api/v2/home/issues", csrf=False)
        check("issue list", s == 200 and len(d["items"]) == 1, "got %s" % d)

        # rent
        s, d = c1.req("POST", "/api/v2/home/rent", {"landlord": "Mr Rahman", "amount": 12000, "due_day": 5})
        check("rent create", s == 201, "got %s %s" % (s, d))
        rent = d["rent"]["id"] if s == 201 else 0
        s, d = c1.req("PUT", "/api/v2/home/rent/%d" % rent, {"amount": 12500})
        check("rent update", s == 200 and d["rent"]["amount"] == 12500, "got %s" % d)
        s, d = c1.req("GET", "/api/v2/home/rent", csrf=False)
        check("rent list", s == 200 and len(d["items"]) == 1, "got %s" % d)
        # v3.1.3 (sweep, 203): rent create/update must leave exactly one
        # pending reminder 3 days before the next due date (due_day 5);
        # its title is the payment-draft preview (amount + due date).
        s, d = c1.req("GET", "/api/reminders", csrf=False)
        _rems = [r for r in (d.get("reminders") or []) if r.get("title", "").startswith("ভাড়া #%d:" % rent)]
        check("rent reminder created", s == 200 and len(_rems) == 1, "got %s" % d)
        _today = date.today()
        if _today.day <= 5:
            _due = date(_today.year, _today.month, 5)
        elif _today.month == 12:
            _due = date(_today.year + 1, 1, 5)
        else:
            _due = date(_today.year, _today.month + 1, 5)
        _rem = _due - timedelta(days=3)
        if _rem < _today:
            _due = date(_due.year + 1, 1, 5) if _due.month == 12 else date(_due.year, _due.month + 1, 5)
            _rem = _due - timedelta(days=3)
        check("rent reminder 3 days before due + preview", bool(_rems) and _rems[0].get("due_at") == _rem.strftime("%Y-%m-%d 09:00:00") and "12500" in _rems[0].get("title", "") and _due.strftime("%Y-%m-%d") in _rems[0].get("title", ""), "got %s expected %s" % (_rems, _rem))

        # checklists
        s, d = c1.req("POST", "/api/v2/home/checklists", {"kind": "moving", "title": "Pack kitchen boxes"})
        check("checklist create", s == 201, "got %s %s" % (s, d))
        ck = d["item"]["id"] if s == 201 else 0
        s, d = c1.req("PUT", "/api/v2/home/checklists/%d" % ck, {"done": True})
        check("checklist toggle", s == 200 and d["item"]["done"] == 1, "got %s" % d)
        s, d = c1.req("GET", "/api/v2/home/checklists?kind=moving", csrf=False)
        check("checklist kind filter", s == 200 and len(d["items"]) == 1, "got %s" % d)
        # v3.1.3 (sweep, 221): "safety" is a checklist kind now.
        s, d = c1.req("POST", "/api/v2/home/checklists", {"kind": "safety", "title": "Cover open sockets"})
        check("checklist safety kind (221)", s == 201, "got %s %s" % (s, d))
        s, d = c1.req("GET", "/api/v2/home/checklists?kind=safety", csrf=False)
        check("checklist safety filter", s == 200 and len(d["items"]) == 1, "got %s" % d)

        # monthly report from real expenses
        s, d = c1.req("POST", "/api/expenses", {"title": "House rent", "amount": 12000, "category": "rent"})
        check("v1 expense for report", s in (200, 201), "got %s" % s)
        s, d = c1.req("GET", "/api/v2/home/monthly-report?month=%s" % month, csrf=False)
        check("monthly report", s == 200 and d.get("total", 0) >= 12000, "got %s" % d)
        s, d = c1.req("GET", "/api/v2/home/monthly-report?month=bad", csrf=False)
        check("monthly report bad month 400", s == 400, "got %s" % s)

        # other-user access -> 403
        c2 = Client()
        s, d = c2.req("POST", "/api/auth/register", {"name": "Home Two", "email": "h2@example.com", "password": "password123"}, csrf=False)
        s, d = c2.req("POST", "/api/auth/login", {"email": "h2@example.com", "password": "password123"}, csrf=False)
        check("login u2", s == 200, "got %s" % s)
        c2.get_csrf()
        s, d = c2.req("GET", "/api/v2/home/inventory/%d" % inv, csrf=False)
        check("other-user inventory 403", s == 403, "got %s" % s)
        s, d = c2.req("DELETE", "/api/v2/home/meters/%d" % m1, {})
        check("other-user meter delete 403", s == 403, "got %s" % s)
        s, d = c2.req("GET", "/api/v2/home/members", csrf=False)
        check("u2 sees no members", s == 200 and len(d["items"]) == 0, "got %s" % d)

        # AI intents via chat + approve
        s, d = c1.req("POST", "/api/ai/chat", {"message": "electricity meter reading 1234"})
        pv = d.get("preview") or {}
        check("ai meter preview", s == 200 and pv.get("kind") == "home_meter_add", "got %s %s" % (s, d))
        if pv.get("token"):
            s, d = c1.req("POST", "/api/ai/approve", {"token": pv["token"]})
            check("ai meter approve", s == 200 and d.get("executed") is True, "got %s %s" % (s, d))
            s, d = c1.req("GET", "/api/v2/home/meters?utility=electricity", csrf=False)
            check("ai meter saved", s == 200 and any(m.get("reading") == 1234 for m in d["items"]), "got %s" % d)
        else:
            check("ai meter approve", False, "no preview token")
            check("ai meter saved", False, "no preview token")
        s, d = c1.req("POST", "/api/ai/chat", {"message": "add a chore sweep the floor"})
        pv = d.get("preview") or {}
        check("ai chore preview", s == 200 and pv.get("kind") == "home_chore_add", "got %s %s" % (s, d))
        if pv.get("token"):
            s, d = c1.req("POST", "/api/ai/approve", {"token": pv["token"]})
            check("ai chore approve", s == 200 and d.get("executed") is True, "got %s %s" % (s, d))
        else:
            check("ai chore approve", False, "no preview token")

        # ---- v3 additions (features 206,207,208,210,211,216) ----
        crud_flow(c1, "/api/v2/home/lights",
                  {"room": "Living room", "device_name": "Ceiling light", "action": "on", "trigger_time": "18:30", "trigger": "evening", "brightness": 80},
                  {"brightness": 60}, "v3 light", "light")

        # 206 light draft plan (preview -> approve -> save; never switches a light)
        s, d = c1.req("POST", "/api/v2/home/lights/draft-plan", {"evening_time": "18:00", "bedtime": "22:30", "wake_time": "06:00", "rooms": ["Living room"]})
        check("light draft plan 4 actions", s == 200 and len(d.get("plan", [])) == 4 and d["plan"][0]["trigger_time"] == "18:00" and d["plan"][2]["trigger_time"] == "23:00", "got %s" % str(d)[:400])
        s, d = c1.req("POST", "/api/v2/home/lights/draft-plan/apply", {"evening_time": "18:00", "bedtime": "22:30", "wake_time": "06:00", "rooms": ["Living room"]})
        check("light draft plan apply 4", s == 201 and d.get("created") == 4, "got %s %s" % (s, d))
        s, d = c1.req("GET", "/api/v2/home/lights/plan", csrf=False)
        check("light plan lists schedules", s == 200 and len(d.get("plan", [])) >= 4, "got %s" % str(d)[:300])
        s, d = c1.req("POST", "/api/v2/home/lights/draft-plan", {"bedtime": "25:00"})
        check("light draft bad time 400", s == 400, "got %s" % s)
        crud_flow(c1, "/api/v2/home/cameras",
                  {"camera_name": "Gate cam", "location": "Main gate"},
                  {"location": "Front gate"}, "v3 camera", "camera")
        s, d = c1.req("POST", "/api/v2/home/cameras", {"camera_name": "Yard cam", "location": "Yard"})
        check("v3 camera 2 create", s == 201, "got %s %s" % (s, d))
        cam = d["camera"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/home/cameras/%d/events" % cam, {"event_type": "delivery", "event_time": "2026-12-01 14:30", "note": "Parcel arrived"})
        check("v3 camera event create", s == 201, "got %s %s" % (s, d))
        ce = d["camera_event"]["id"] if s == 201 else 0
        s, d = c1.req("GET", "/api/v2/home/cameras/%d/events" % cam, csrf=False)
        check("v3 camera event list", s == 200 and len(d["items"]) == 1, "got %s" % d)
        s, d = c1.req("GET", "/api/v2/home/camera-summary?date=2026-12-01", csrf=False)
        check("v3 camera summary", s == 200 and len(d["events"]) == 1, "got %s" % d)
        s, d = c1.req("PUT", "/api/v2/home/camera-events/%d" % ce, {"note": "Parcel signed"})
        check("v3 camera event update", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/home/camera-events/%d" % ce, {})
        check("v3 camera event delete", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/home/cameras/%d" % cam, {})
        check("v3 camera 2 delete", s == 200, "got %s" % s)

        crud_flow(c1, "/api/v2/home/guest-access",
                  {"guest_name": "Rahim", "purpose": "guest", "valid_from": "2026-12-05", "valid_to": "2026-12-06", "status": "active"},
                  {"status": "revoked"}, "v3 guest access", "guest_access")
        s, d = c1.req("POST", "/api/v2/home/guest-access", {"guest_name": "Delivery man", "purpose": "delivery", "status": "active"})
        check("v3 guest access 2 create", s == 201, "got %s %s" % (s, d))
        ga = d["guest_access"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/home/guest-access/%d/code" % ga, {})
        check("v3 guest code generated", s == 200 and d["access"]["code"], "got %s %s" % (s, d))
        s, d = c1.req("POST", "/api/v2/home/guest-access/%d/logs" % ga, {"event": "entered", "event_time": "2026-12-05 10:00"})
        check("v3 access log create", s == 201, "got %s %s" % (s, d))
        al = d["access_log"]["id"] if s == 201 else 0
        s, d = c1.req("GET", "/api/v2/home/guest-access/%d/logs" % ga, csrf=False)
        check("v3 access log list", s == 200 and len(d["items"]) == 1, "got %s" % d)
        s, d = c1.req("DELETE", "/api/v2/home/access-logs/%d" % al, {})
        check("v3 access log delete", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/home/guest-access/%d" % ga, {})
        check("v3 guest access 2 delete", s == 200, "got %s" % s)

        crud_flow(c1, "/api/v2/home/pump-logs",
                  {"tank_level": 40, "event": "pump_on", "event_time": "2026-12-01 07:00", "duration_min": 30},
                  {"tank_level": 90}, "v3 pump log", "pump_log")
        crud_flow(c1, "/api/v2/home/pump-schedules",
                  {"title": "Morning pump", "time_from": "06:00", "time_to": "07:00", "days": "Mon-Fri"},
                  {"time_from": "05:30"}, "v3 pump schedule", "pump_schedule")
        s, d = c1.req("POST", "/api/v2/home/pump-schedules", {"title": "Evening pump", "time_from": "17:00", "time_to": "18:00"})
        check("v3 pump schedule 2 create", s == 201, "got %s %s" % (s, d))
        ps = d["pump_schedule"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/home/pump-schedules/%d/schedule-reminder" % ps, {"run_at": "2026-12-02 17:00:00", "repeat": "daily"})
        check("v3 pump schedule reminder", s == 201 and d["job"]["kind"] == "home_pump_reminder", "got %s %s" % (s, d))
        s, d = c1.req("DELETE", "/api/v2/home/pump-schedules/%d" % ps, {})
        check("v3 pump schedule 2 delete", s == 200, "got %s" % s)

        # 210 pump summary + draft schedule from logs
        s, d = c1.req("POST", "/api/v2/home/pump-logs", {"tank_level": 40, "event": "pump_on", "event_time": "2026-11-29 07:00", "duration_min": 30})
        check("pump log 29th", s == 201, "got %s %s" % (s, d))
        s, d = c1.req("POST", "/api/v2/home/pump-logs", {"tank_level": 55, "event": "pump_on", "event_time": "2026-11-30 07:00", "duration_min": 75})
        check("pump log 30th long", s == 201, "got %s %s" % (s, d))
        s, d = c1.req("GET", "/api/v2/home/pump-logs/summary?days=7", csrf=False)
        check("pump summary 105min warning", s == 200 and d.get("total_runtime_min") == 105 and d.get("longest_run_min") == 75 and d.get("long_run_warning") is True, "got %s" % str(d)[:400])
        s, d = c1.req("POST", "/api/v2/home/pump-schedules/draft", {})
        check("pump draft 07:00", s == 200 and d["proposal"]["time_from"] == "07:00" and d["proposal"]["time_to"] == "08:00", "got %s" % str(d)[:300])
        s, d = c1.req("POST", "/api/v2/home/pump-schedules/draft/apply", {})
        check("pump draft apply", s == 201 and d["schedule"]["time_from"] == "07:00", "got %s %s" % (s, d))

        crud_flow(c1, "/api/v2/home/wifi-logs",
                  {"isp": "Link3", "download_mbps": 25, "upload_mbps": 10, "issue": "slow", "log_date": "2026-12-01"},
                  {"download_mbps": 40}, "v3 wifi log", "wifi_log")
        s, d = c1.req("POST", "/api/v2/home/wifi-logs", {"isp": "Link3", "download_mbps": 5, "issue": "disconnects", "log_date": "2026-12-01"})
        check("v3 wifi log 2 create", s == 201, "got %s %s" % (s, d))
        wl = d["wifi_log"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/home/wifi-logs/%d/steps" % wl, {"step": "Restart the router", "done": 0})
        check("v3 wifi step create", s == 201, "got %s %s" % (s, d))
        ws = d["wifi_step"]["id"] if s == 201 else 0
        s, d = c1.req("PUT", "/api/v2/home/wifi-steps/%d" % ws, {"done": 1})
        check("v3 wifi step done", s == 200 and d["wifi_step"]["done"] == 1, "got %s" % d)
        s, d = c1.req("DELETE", "/api/v2/home/wifi-steps/%d" % ws, {})
        check("v3 wifi step delete", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/home/wifi-logs/%d" % wl, {})
        check("v3 wifi log 2 delete", s == 200, "got %s" % s)
        crud_flow(c1, "/api/v2/home/wifi-complaints",
                  {"isp": "Link3", "issue": "Internet is very slow since yesterday", "status": "draft"},
                  {"status": "sent_manually"}, "v3 wifi complaint", "wifi_complaint")

        crud_flow(c1, "/api/v2/home/layouts",
                  {"room": "Living room", "length_cm": 400, "width_cm": 300, "style": "modern"},
                  {"style": "minimal"}, "v3 layout", "layout")
        s, d = c1.req("POST", "/api/v2/home/layouts", {"room": "Bedroom", "length_cm": 350, "width_cm": 300})
        check("v3 layout 2 create", s == 201, "got %s %s" % (s, d))
        lay = d["layout"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/home/layouts/%d/items" % lay, {"item": "Bed", "length_cm": 200, "width_cm": 180, "pos_x_cm": 10, "pos_y_cm": 10})
        check("v3 layout item fits", s == 201 and d["layout_item"]["fits_in_room"] is True and d["layout_item"]["inside_room"] is True, "got %s %s" % (s, d))
        li = d["layout_item"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/home/layouts/%d/items" % lay, {"item": "Huge wardrobe", "length_cm": 400, "width_cm": 200, "pos_x_cm": 0, "pos_y_cm": 0})
        check("v3 layout item too big", s == 201 and d["layout_item"]["fits_in_room"] is False, "got %s %s" % (s, d))
        li2 = d["layout_item"]["id"] if s == 201 else 0
        s, d = c1.req("DELETE", "/api/v2/home/layout-items/%d" % li, {})
        check("v3 layout item delete", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/home/layout-items/%d" % li2, {})
        check("v3 layout item 2 delete", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/home/layouts/%d" % lay, {})
        check("v3 layout 2 delete", s == 200, "got %s" % s)

        # v3 negatives
        s, d = c1.req("POST", "/api/v2/home/lights", {"room": "X", "action": "blink"})
        check("v3 light bad action 400", s == 400, "got %s" % s)
        s, d = c1.req("POST", "/api/v2/home/wifi-complaints", {"isp": "X"})
        check("v3 wifi complaint missing issue 400", s == 400, "got %s" % s)
        s, d = c2.req("GET", "/api/v2/home/guest-access/1", csrf=False)
        check("v3 other-user guest 403-or-404", s in (403, 404), "got %s" % s)
        s, d = c1.req("GET", "/api/v2/home/scheduled-jobs", csrf=False)
        check("v3 scheduled jobs list", s == 200 and any(j["kind"] == "home_pump_reminder" for j in d["items"]), "got %s" % d)

        # v3 scheduler executor smoke (in-process, temp DB)
        s, d = c1.req("POST", "/api/v2/home/maintenance", {"task": "AC service", "appliance": "AC", "next_due": "2026-12-15"})
        check("v3 maint create for sched", s == 201, "got %s %s" % (s, d))
        mt = d["task"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/home/maintenance/%d/schedule-reminder" % mt, {"run_at": "2026-12-14 09:00:00", "repeat": "once"})
        check("v3 maintenance schedule", s == 201 and d["job"]["kind"] == "home_maintenance_reminder", "got %s %s" % (s, d))
        import sqlite3 as _sq
        sys.path.insert(0, DST)
        from modules import mod_home as _mh
        _conn = _sq.connect(os.path.join(DST, "data", "app.db"))
        _conn.row_factory = _sq.Row
        _res = _mh.SCHEDULED_ACTIONS["home_maintenance_reminder"](_conn, {"id": 1}, {"maintenance_id": mt, "title": "Home maintenance test"})
        check("v3 scheduler maint exec", _res.get("reminder_created") is True, "got %s" % _res)
        _n = _conn.execute("SELECT COUNT(*) FROM reminders WHERE user_id=1 AND title='Home maintenance test'").fetchone()[0]
        check("v3 scheduler maint reminder row", _n >= 1, "got %s" % _n)
        _conn.close()
        s, d = c1.req("DELETE", "/api/v2/home/maintenance/%d" % mt, {})
        check("v3 maint delete", s == 200, "got %s" % s)

        # v3 AI intent via chat + approve
        s, d = c1.req("POST", "/api/ai/chat", {"message": "guest access code for Rahim"})
        pv = d.get("preview") or {}
        check("v3 ai guest preview", s == 200 and pv.get("kind") == "home_guest_access_create", "got %s %s" % (s, d))
        if pv.get("token"):
            s, d = c1.req("POST", "/api/ai/approve", {"token": pv["token"]})
            check("v3 ai guest approve", s == 200 and d.get("executed") is True, "got %s %s" % (s, d))

        # --- 205: energy tips from own inventory + meters + maintenance ---
        # Suite state at this point: fan in inventory; electricity meters
        # 100 (2026-11-01) -> 150 (2026-12-01) -> 1234 (no date, v3 step);
        # the AC maintenance was moved to 2027-06-01 earlier, so create a
        # fresh overdue one here for the overdue-tip check.
        s, d = c1.req("POST", "/api/v2/home/maintenance",
                      {"task": "AC deep clean", "appliance": "AC", "kind": "maintenance",
                       "next_due": "2026-11-01"})
        _odm = d.get("task", {}).get("id") if s == 201 else 0
        check("205 seed overdue AC maintenance", s == 201, "got %s" % s)
        s, d = c1.req("GET", "/api/v2/home/energy-tips")
        _tips = d.get("tips", [])
        _keys = [t["key"] for t in _tips]
        check("205 energy tips ok", s == 200 and len(_tips) >= 3, "got %s" % d)
        check("205 overdue AC service tip", "ac_service_overdue" in _keys, "got %s" % _keys)
        check("205 usage rising tip (50 -> 1084 units)", "usage_rising" in _keys, "got %s" % _keys)
        check("205 bill estimate tip (1084 units x 10 = 10840)", "bill_check" in _keys
              and "10840" in next(t["text_en"] for t in _tips if t["key"] == "bill_check"),
              "got %s" % _keys)
        check("205 inputs echo real meter usages",
              [u["units"] for u in d.get("inputs", {}).get("electricity_usages", [])] == [50.0, 1084.0],
              "got %s" % d.get("inputs"))
        if _odm:
            s, d = c1.req("DELETE", "/api/v2/home/maintenance/%d" % _odm, {})
            check("205 cleanup overdue maintenance", s == 200, "got %s" % s)

        # --- 224: guest checklist with due_date -> calendar event ---
        s, d = c1.req("POST", "/api/v2/home/checklists",
                      {"kind": "guest", "title": "Prepare guest room", "due_date": "2026-12-20"})
        _gck = d.get("item", {})
        check("224 guest checklist stores due_date", s == 201 and _gck.get("due_date") == "2026-12-20",
              "got %s" % d)
        _gev = _gck.get("calendar_event_id")
        check("224 guest checklist linked a calendar event", bool(_gev), "got %s" % _gck)
        if _gev:
            s, d = c1.req("GET", "/api/v2/calendar/%d" % _gev)
            check("224 linked event is on the due date", s == 200
                  and d.get("event", {}).get("event_date") == "2026-12-20", "got %s" % d)
            s, d = c1.req("DELETE", "/api/v2/home/checklists/%d" % _gck["id"], {})
            check("224 guest checklist delete", s == 200, "got %s" % s)
            s, d = c1.req("GET", "/api/v2/calendar/%d" % _gev)
            check("224 linked event deleted with checklist", s == 404, "got %s" % s)

        # deletes (owner)
        s, d = c1.req("DELETE", "/api/v2/home/meters/%d" % m1, {})
        check("meter delete 1", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/home/meters/%d" % m2, {})
        check("meter delete 2", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/home/maintenance/%d" % mid, {})
        check("maintenance delete", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/home/chores/%d" % ch, {})
        check("chore delete", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/home/members/%d" % mem, {})
        check("member delete", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/home/schedules/%d" % sch, {})
        check("schedule delete", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/home/issues/%d" % iss, {})
        check("issue delete", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/home/rent/%d" % rent, {})
        check("rent delete", s == 200, "got %s" % s)
        s, d = c1.req("GET", "/api/reminders", csrf=False)
        _rems = [r for r in (d.get("reminders") or []) if r.get("title", "").startswith("ভাড়া #%d:" % rent)]
        check("rent reminder removed with rent (203)", s == 200 and len(_rems) == 0, "got %s" % d)
        s, d = c1.req("DELETE", "/api/v2/home/checklists/%d" % ck, {})
        check("checklist delete", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/home/inventory/%d" % inv, {})
        check("inventory delete", s == 200, "got %s" % s)
        s, d = c1.req("GET", "/api/v2/home/inventory/%d" % inv, csrf=False)
        check("inventory gone 404", s == 404, "got %s" % s)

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
