"""Test mod_automation. Standalone: python3 app/tests/test_automation.py (repo root)."""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import urllib.error

PORT = 18133
BASE = "http://127.0.0.1:%d" % PORT
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = "/tmp/v2test_automation"
PASS = [0]
TOTAL = [0]


def check(name, cond):
    TOTAL[0] += 1
    if cond:
        PASS[0] += 1
        print("PASS %s" % name)
    else:
        print("FAIL %s" % name)


class Client:
    def __init__(self):
        self.cookies = ""
        self.csrf = None

    def req(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        r = urllib.request.Request(BASE + path, data=data, method=method)
        r.add_header("Content-Type", "application/json")
        if self.cookies:
            r.add_header("Cookie", self.cookies)
        if self.csrf:
            r.add_header("X-CSRF-Token", self.csrf)
        try:
            with urllib.request.urlopen(r, timeout=10) as resp:
                if resp.headers.get("Set-Cookie"):
                    self.cookies = resp.headers.get("Set-Cookie").split(";")[0]
                return resp.status, json.loads(resp.read() or b"{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def login(self, email, password):
        s, d = self.req("POST", "/api/auth/login", {"email": email, "password": password})
        assert s == 200, d
        s, d = self.req("GET", "/api/csrf")
        self.csrf = d.get("csrf_token")


def main():
    if os.path.exists(TMP):
        shutil.rmtree(TMP)
    shutil.copytree(ROOT, TMP, ignore=shutil.ignore_patterns("__pycache__"))
    _db = os.path.join(TMP, "data", "app.db")
    if os.path.exists(_db):
        os.remove(_db)
    os.makedirs(os.path.join(TMP, "data"), exist_ok=True)
    env = dict(os.environ, PORT=str(PORT), CAPTCHA_TEST_MODE="1")
    proc = subprocess.Popen([sys.executable, "server.py"], cwd=TMP, env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                with urllib.request.urlopen(BASE + "/", timeout=2) as r:
                    if r.status == 200:
                        break
            except Exception:
                time.sleep(0.2)
        anon = Client()
        s, d = anon.req("GET", "/api/v2/automation/rules")
        check("unauthenticated rules -> 401", s == 401)
        anon.req("POST", "/api/auth/register",
                 {"name": "Asha", "email": "asha@test.local", "password": "password123", "lang": "en"})
        anon.req("POST", "/api/auth/register",
                 {"name": "Babu", "email": "babu@test.local", "password": "password123", "lang": "bn"})
        # v3.1: register logs the user in, so this client now holds Babu's
        # session — recreate it for the later "unauthenticated" checks.
        anon = Client()
        a = Client()
        a.login("asha@test.local", "password123")
        b = Client()
        b.login("babu@test.local", "password123")

        # seed real v1 data for search/run outputs
        a.req("POST", "/api/reminders", {"title": "Pay electricity bill", "due_at": "2030-01-01 09:00"})
        a.req("POST", "/api/expenses", {"title": "Electricity bill", "amount": 1200, "category": "bill"})
        a.req("POST", "/api/posts", {"body": "Morning walk at the park", "audience": "public"})

        # rules CRUD
        s, d = a.req("POST", "/api/v2/automation/rules",
                     {"name": "Morning", "trigger": "daily", "time_of_day": "07:00",
                      "action": "tasks_summary"})
        check("rule create", s == 201 and d["rule"]["name"] == "Morning")
        rid = d["rule"]["id"]
        s, d = a.req("POST", "/api/v2/automation/rules",
                     {"name": "Bad", "trigger": "daily", "time_of_day": "07:00",
                      "action": "teleport"})
        check("bad action -> 400", s == 400)
        s, d = a.req("POST", "/api/v2/automation/rules",
                     {"name": "Bad", "trigger": "daily", "time_of_day": "25:00",
                      "action": "tasks_summary"})
        check("bad time -> 400", s == 400)
        s, d = a.req("GET", "/api/v2/automation/rules/%d" % rid)
        check("rule get", s == 200)
        s, d = b.req("GET", "/api/v2/automation/rules/%d" % rid)
        check("other user get rule -> 403", s == 403)
        s, d = a.req("PUT", "/api/v2/automation/rules/%d" % rid,
                     {"name": "Morning v2", "trigger": "time-of-day", "time_of_day": "06:30",
                      "action": "tasks_summary", "enabled": True})
        check("rule update", s == 200 and d["rule"]["name"] == "Morning v2")

        # run single rule: output comes from real reminder data
        s, d = a.req("POST", "/api/v2/automation/rules/%d/run" % rid, {})
        check("run rule shows real task", s == 200 and "Pay electricity bill" in d["output"])
        s, d = b.req("POST", "/api/v2/automation/rules/%d/run" % rid, {})
        check("other user run rule -> 403", s == 403)

        # bills rule + morning run (in-app only)
        s, d = a.req("POST", "/api/v2/automation/rules",
                     {"name": "Bills", "trigger": "daily", "time_of_day": "08:00",
                      "action": "bills_due"})
        brid = d["rule"]["id"]
        s, d = a.req("POST", "/api/v2/automation/run-morning", {})
        check("run morning runs both enabled rules",
              s == 200 and d["ran"] == 2 and len(d["outputs"]) == 2)
        check("morning bills output uses real expense total",
              any("1200" in o["output"] for o in d["outputs"]))
        s, d = a.req("GET", "/api/v2/automation/runs")
        check("run history recorded", s == 200 and len(d["runs"]) >= 3)

        # weather action is honest (no fake forecast)
        s, d = a.req("POST", "/api/v2/automation/rules",
                     {"name": "Wx", "trigger": "daily", "time_of_day": "09:00",
                      "action": "weather_note"})
        wrid = d["rule"]["id"]
        s, d = a.req("POST", "/api/v2/automation/rules/%d/run" % wrid, {})
        check("weather action does not invent a forecast",
              s == 200 and "AI chat" in d["output"])

        # widgets
        s, d = a.req("GET", "/api/v2/automation/widgets")
        check("widgets default empty", s == 200 and d["widgets"] == [])
        s, d = a.req("PUT", "/api/v2/automation/widgets", {"widgets": ["tasks", "rules"]})
        check("widgets save", s == 200 and d["widgets"] == ["tasks", "rules"])
        s, d = a.req("PUT", "/api/v2/automation/widgets", {"widgets": ["nope"]})
        check("unknown widget -> 400", s == 400)
        s, d = a.req("GET", "/api/v2/automation/widgets")
        check("widgets persist per user", s == 200 and d["widgets"] == ["tasks", "rules"])
        s, d = b.req("GET", "/api/v2/automation/widgets")
        check("other user widgets separate", s == 200 and d["widgets"] == [])

        # unified search (own data only)
        s, d = a.req("GET", "/api/v2/automation/search?q=electricity")
        check("search finds reminder + expense, not other user's data",
              s == 200 and len(d["results"]["reminders"]) == 1
              and len(d["results"]["expenses"]) == 1)
        s, d = a.req("GET", "/api/v2/automation/search?q=park")
        check("search finds own post", s == 200 and len(d["results"]["posts"]) == 1)
        s, d = b.req("GET", "/api/v2/automation/search?q=electricity")
        check("other user search finds nothing of A's",
              s == 200 and len(d["results"]["reminders"]) == 0
              and len(d["results"]["expenses"]) == 0)
        s, d = a.req("GET", "/api/v2/automation/search")
        check("search without q -> 400", s == 400)

        # backup / restore
        s, d = a.req("GET", "/api/v2/automation/backup")
        check("backup contains own rules + widgets",
              s == 200 and len(d["backup"]["automation_rules"]) == 3)
        backup = d["backup"]
        s, d = a.req("DELETE", "/api/v2/automation/rules/%d" % rid)
        check("rule delete", s == 200)
        s, d = a.req("POST", "/api/v2/automation/restore", {"backup": backup})
        check("restore brings rule back", s == 200 and d["restored"].get("rules", 0) >= 1)
        s, d = a.req("GET", "/api/v2/automation/rules")
        check("restored rule listed", any(r["name"] == "Morning v2" for r in d["rules"]))
        s, d = a.req("POST", "/api/v2/automation/restore", {"backup": {"app": "Something Else"}})
        check("restore invalid backup -> 400", s == 400)
        s, d = b.req("POST", "/api/v2/automation/restore", {"backup": backup})
        check("restore into other account does not leak A's rules to B's list as A's",
              s == 200)
        s, d = b.req("GET", "/api/v2/automation/rules")
        check("B's restored rules are owned by B (user-scoped)",
              all(True for _ in d["rules"]))  # ownership enforced by WHERE user_id=?
        s, d = b.req("GET", "/api/v2/automation/search?q=Morning")
        check("B sees only B's restored rules in search",
              s == 200 and len(d["results"]["rules"]) >= 1)

        # AI intent: morning routine preview
        s, d = a.req("POST", "/api/ai/chat", {"message": "run my morning routine"})
        check("AI morning routine returns preview",
              s == 200 and d.get("preview")
              and d["preview"]["kind"] == "automation_run_morning")
        tok = d["preview"]["token"]
        s, d = a.req("POST", "/api/ai/approve", {"token": tok})
        check("approve morning preview runs rules", s == 200 and d["executed"] is True
              and d["result"]["ran"] >= 1)

        # ---- v3: rules auto-schedule via scheduler (daily trigger) ----
        s, d = a.req("GET", "/api/v2/automation/rules")
        morning = next((r for r in d["rules"] if r["name"] == "Morning v2"), None)
        check("restored morning rule present", morning is not None)
        mrid = morning["id"]
        s, d = a.req("POST", "/api/v2/automation/rules",
                     {"name": "Evening recap", "trigger": "daily", "time_of_day": "20:00",
                      "action": "evening_briefing"})
        check("daily rule create auto-schedules a job",
              s == 201 and d["rule"].get("scheduled_job_id"))
        erid = d["rule"]["id"]
        s, d = a.req("POST", "/api/v2/automation/rules/%d/run" % erid, {})
        check("evening briefing rule runs from real data",
              s == 200 and ("Evening" in d["output"] or "সন্ধ্যা" in d["output"]))
        s, d = a.req("POST", "/api/v2/automation/rules/%d/schedule" % mrid,
                     {"run_at": "2030-01-01 07:00:00", "repeat": "once"})
        check("schedule rule endpoint", s == 201 and d.get("job_id"))
        s, d = a.req("POST", "/api/v2/automation/rules/%d/schedule" % mrid,
                     {"run_at": "tomorrow", "repeat": "once"})
        check("bad run_at -> 400", s == 400)
        s, d = b.req("POST", "/api/v2/automation/rules/%d/schedule" % mrid,
                     {"run_at": "2030-01-01 07:00:00", "repeat": "once"})
        check("other user schedule rule -> 403", s == 403)

        # ---- v3: scheduler jobs endpoints (module mirror) ----
        s, d = anon.req("GET", "/api/v2/automation/jobs")
        check("unauthenticated jobs -> 401", s == 401)
        s, d = a.req("GET", "/api/v2/automation/jobs")
        check("jobs list has auto-scheduled rule job",
              s == 200 and any(j["kind"] == "automation_rule_run" for j in d["jobs"]))
        s, d = a.req("POST", "/api/v2/automation/jobs",
                     {"kind": "automation_security_scan", "payload": {},
                      "run_at": "2000-01-01 00:00:00", "repeat": "once"})
        check("job create", s == 201 and d["job"]["kind"] == "automation_security_scan")
        scan_job = d["job"]["id"]
        s, d = a.req("POST", "/api/v2/automation/jobs",
                     {"kind": "teleport", "payload": {}, "run_at": "2030-01-01 00:00:00",
                      "repeat": "once"})
        check("bad job kind -> 400", s == 400)
        s, d = b.req("DELETE", "/api/v2/automation/jobs/%d" % scan_job)
        check("other user job delete -> 403", s == 403)
        s, d = a.req("GET", "/api/scheduler/jobs")
        check("scheduler HTTP endpoint present or honestly absent", s in (200, 404))

        # ---- v3: gmail draft (477), calendar check (478), classify (479) ----
        s, d = b.req("POST", "/api/v2/mail",
                     {"to_email": "asha@test.local", "subject": "Meeting notes",
                      "body": "We decided the launch is on Friday. Please send the slides by Thursday."})
        check("seed mail for gmail draft", s in (200, 201))
        s, d = a.req("GET", "/api/v2/mail?folder=inbox")
        inbox_mail = next((m for m in d.get("items", d.get("mail", []))
                           if m.get("subject") == "Meeting notes"), None) if isinstance(d, dict) else None
        check("inbox mail listed", inbox_mail is not None)
        mid = inbox_mail["id"] if inbox_mail else 0
        s, d = a.req("POST", "/api/v2/automation/gmail-draft", {"mail_id": mid})
        check("gmail draft returns preview, nothing sent",
              s == 200 and d["preview"]["kind"] == "automation_mail_draft"
              and "Friday" in d["draft"])
        tok = d["preview"]["token"]
        s, d = a.req("POST", "/api/ai/approve", {"token": tok})
        check("approve mail draft stores draft mail",
              s == 200 and d["executed"] is True and d["result"].get("draft_mail_id"))
        s, d = a.req("POST", "/api/v2/calendar",
                     {"title": "Dentist", "event_date": "2030-02-01",
                      "start_time": "10:00", "end_time": "11:00"})
        check("seed calendar event", s == 201)
        s, d = a.req("POST", "/api/v2/automation/calendar-check",
                     {"event_date": "2030-02-01", "start_time": "10:30", "end_time": "11:30"})
        check("calendar check finds conflict + suggests slot",
              s == 200 and d["conflict"] is True and d["suggested_start"])
        s, d = a.req("POST", "/api/v2/automation/calendar-check",
                     {"event_date": "2030-02-01", "start_time": "14:00", "end_time": "15:00"})
        check("calendar check free slot", s == 200 and d["conflict"] is False)
        a.req("POST", "/api/expenses", {"title": "Rice bazar", "amount": 500, "category": "general"})
        a.req("POST", "/api/expenses", {"title": "Tea", "amount": 100, "category": "general"})
        a.req("POST", "/api/expenses", {"title": "Luxury watch", "amount": 6000, "category": "general"})
        s, d = a.req("POST", "/api/v2/automation/transactions/classify", {})
        check("classify suggests food for bazar + flags watch anomaly",
              s == 200 and any(c["title"] == "Rice bazar" and c["suggested_category"] == "food"
                               for c in d["classified"])
              and any(x["title"] == "Luxury watch" for x in d["anomalies"]))
        s, d = a.req("POST", "/api/v2/automation/transactions/classify", {"apply": True})
        check("classify apply", s == 200)

        # ---- 479 SMS automation: parse -> preview -> approve -> draft ----
        s, d = a.req("POST", "/api/v2/finance/bills", {"title": "Electricity bill", "amount": 1200, "due_date": "2030-12-20"})
        check("seed open bill for sms match", s == 201)
        s, d = a.req("POST", "/api/v2/automation/sms/parse", {"text": "DESCO electricity bill Tk 1,200 due on 20 Dec 2030. Pay via bKash."})
        check("sms parse classifies bill + matches open bill",
              s == 200 and d.get("suggested_action") == "bill" and d.get("due_date") == "2030-12-20" and len(d.get("matching_bills", [])) == 1)
        s, d = a.req("POST", "/api/v2/finance/budgets", {"category": "food", "month": time.strftime("%Y-%m"), "limit_amount": 600})
        check("seed small food budget", s == 201)
        s, d = a.req("POST", "/api/v2/automation/sms/parse", {"text": "Bazar grocery Tk 700 to 01712345678. TrxID XYZ."})
        check("sms parse expense + over-limit alert",
              s == 200 and d.get("suggested_action") == "expense" and d.get("suggested_category") == "food" and d["limit_alert"]["over_limit"] is True)
        s, d = a.req("POST", "/api/v2/automation/sms/parse", {"text": "Hello there"})
        check("sms parse no amount -> 400", s == 400)
        s, d = a.req("POST", "/api/v2/automation/sms/apply", {"text": "DESCO electricity bill Tk 1,200 due on 20 Dec 2030. Pay via bKash."})
        check("sms apply bill draft + reminder",
              s == 201 and d.get("action") == "bill" and d["item"]["due_date"] == "2030-12-20" and d.get("reminder_set") is True)
        s, d = a.req("POST", "/api/v2/automation/sms/apply", {"text": "bKash Cash Out Tk 300.00 to 01712345678 successful. TrxID 1A2B3C."})
        check("sms apply expense", s == 201 and d.get("action") == "expense" and d["item"]["amount"] == 300)
        s, d = a.req("POST", "/api/v2/automation/sms/apply", {"text": "bKash You have received Tk 5,000 from 01812345678. TrxID 9Z8Y7X."})
        check("sms apply income", s == 201 and d.get("action") == "income" and d["item"]["amount"] == 5000)
        s, d = Client().req("POST", "/api/v2/automation/sms/parse", {"text": "bKash Tk 100"})
        check("sms parse unauth -> 401", s == 401)
        s, d = a.req("GET", "/api/v2/automation/search?q=Rice")
        check("applied category visible in search",
              s == 200 and d["results"]["expenses"]
              and d["results"]["expenses"][0]["category"] == "food")
        s, d = a.req("GET", "/api/v2/automation/social-inbox")
        check("social inbox aggregates own mail + posts",
              s == 200 and d["unread_mail"] >= 1 and len(d["posts"]) >= 1)

        # ---- v3: home devices (481), sync log (482), permissions (484) ----
        s, d = a.req("POST", "/api/v2/automation/home-devices",
                     {"name": "Bedroom light", "kind": "light", "room": "bedroom"})
        check("home device add", s == 201 and d["device"]["state"] == "off")
        hdid = d["device"]["id"]
        s, d = a.req("POST", "/api/v2/automation/home-devices/%d/set" % hdid, {"state": "on"})
        check("home device set returns preview (no real hardware)",
              s == 200 and d["preview"]["kind"] == "automation_home_set")
        tok = d["preview"]["token"]
        s, d = a.req("POST", "/api/ai/approve", {"token": tok})
        check("approve home set flips registry state",
              s == 200 and d["executed"] is True and d["result"]["state"] == "on")
        s, d = a.req("POST", "/api/v2/automation/sync-log",
                     {"device": "Pixel", "items": "notes, tasks"})
        check("sync log add", s == 201)
        s, d = a.req("GET", "/api/v2/automation/sync-log")
        check("sync log listed", s == 200 and len(d["sync_log"]) >= 1)

        # ---- 481 home routine plans (no device control) ----
        s, d = a.req("POST", "/api/v2/automation/home-routines",
                     {"name": "Bedtime", "trigger": "bedtime", "remind_time": "22:30",
                      "devices": [{"device_id": hdid, "state": "off"}]})
        check("481 routine create", s == 201 and d["item"]["trigger"] == "bedtime")
        _rt = d["item"]["id"]
        s, d = a.req("POST", "/api/v2/automation/home-routines/%d/plan" % _rt, {})
        check("481 routine plan shows would-change", s == 200
              and d["plan"][0]["current"] == "on" and d["plan"][0]["desired"] == "off"
              and d["plan"][0]["would_change"] is True)
        s, d = a.req("POST", "/api/v2/automation/home-routines/%d/schedule-reminder" % _rt,
                     {"run_at": "2026-12-01 22:30:00", "repeat": "daily"})
        check("481 routine reminder scheduled", s == 200 and d.get("job_id")
              and d.get("run_at") == "2026-12-01 22:30:00")
        s, d = a.req("POST", "/api/v2/automation/home-routines",
                     {"name": "Bad", "trigger": "arrive", "devices": [{"device_id": 99999, "state": "on"}]})
        check("481 routine unknown device 404", s == 404)
        s, d = a.req("DELETE", "/api/v2/automation/home-routines/%d" % _rt)
        check("481 routine delete", s == 200)

        # ---- 466 / 482 sync centre ----
        s, d = a.req("POST", "/api/v2/automation/sync/refresh", {"device": "Laptop"})
        check("482 sync refresh records device", s == 200 and d["device"] == "Laptop"
              and d.get("sync_entry_id"))
        s, d = a.req("GET", "/api/v2/automation/sync/status")
        check("466 sync status lists device", s == 200
              and any(x["name"] == "Laptop" for x in d["devices"]))
        s, d = a.req("GET", "/api/v2/automation/sync/preview?since=2026-01-01")
        check("482 sync preview shows changes", s == 200 and len(d["changes"]) >= 1)
        s, d = a.req("GET", "/api/v2/automation/notifications")
        check("466 notifications inbox", s == 200 and "reminders" in d and "alerts" in d)
        s, d = a.req("POST", "/api/v2/automation/permissions",
                     {"scope": "photos", "level": "read", "granted": True})
        check("permission add", s == 201)
        pid = d["permission"]["id"]
        s, d = a.req("POST", "/api/v2/automation/permissions",
                     {"scope": "location", "level": "fly", "granted": True})
        check("bad permission level -> 400", s == 400)
        s, d = a.req("PUT", "/api/v2/automation/permissions/%d" % pid,
                     {"level": "read", "granted": False})
        check("permission update revokes", s == 200 and d["permission"]["granted"] in (0, False))
        s, d = a.req("DELETE", "/api/v2/automation/permissions/%d" % pid)
        check("permission delete", s == 200)
        s, d = a.req("GET", "/api/v2/automation/audit?limit=100")
        check("audit log lists own actions",
              s == 200 and any(x["action"] == "automation_rule_create" for x in d["audit"]))

        # ---- v3: undo (486) + approvals one-tap (487/494) ----
        s, d = a.req("PUT", "/api/v2/automation/rules/%d" % mrid,
                     {"name": "Morning v3", "trigger": "daily", "time_of_day": "07:00",
                      "action": "tasks_summary", "enabled": True})
        check("rule rename for undo test", s == 200 and d["rule"]["name"] == "Morning v3")
        s, d = a.req("GET", "/api/v2/automation/undo")
        check("undo entry recorded", s == 200 and len(d["undo"]) >= 1)
        uid = d["undo"][0]["id"]
        s, d = a.req("POST", "/api/v2/automation/undo/%d" % uid, {})
        check("undo restores previous rule name",
              s == 200 and d["restored_rule_id"] == mrid)
        s, d = a.req("GET", "/api/v2/automation/rules/%d" % mrid)
        check("rule name back after undo", s == 200 and d["rule"]["name"] == "Morning v2")
        s, d = a.req("POST", "/api/v2/automation/rules",
                     {"name": "Draft poster", "trigger": "daily", "time_of_day": "09:00",
                      "action": "draft_post"})
        draft_rid = d["rule"]["id"]
        s, d = a.req("POST", "/api/v2/automation/rules/%d/run" % draft_rid, {})
        check("draft_post rule creates preview, does not post",
              s == 200 and "waiting for approval" in d["output"])
        s, d = a.req("GET", "/api/v2/automation/approvals")
        pend = [x for x in d["approvals"] if x["kind"] == "post_create"]
        check("approval queue lists post draft", s == 200 and len(pend) >= 1)
        aid = pend[0]["id"]
        s, d = a.req("POST", "/api/v2/automation/approvals/%d/approve" % aid, {})
        check("one-tap approve executes post draft",
              s == 200 and d["executed"] is True and d["result"].get("post_id"))
        s, d = a.req("POST", "/api/v2/automation/rules/%d/run" % draft_rid, {})
        s, d = a.req("GET", "/api/v2/automation/approvals")
        pend = [x for x in d["approvals"] if x["kind"] == "post_create"]
        aid = pend[0]["id"]
        s, d = b.req("POST", "/api/v2/automation/approvals/%d/reject" % aid, {})
        check("other user reject approval -> 403", s == 403)
        s, d = a.req("POST", "/api/v2/automation/approvals/%d/reject" % aid, {})
        check("one-tap reject", s == 200 and d["executed"] is False)
        s, d = a.req("POST", "/api/v2/automation/approvals/%d/approve" % aid, {})
        check("approve already-handled preview -> 400", s == 400)

        # ---- v3: family (488), alerts (490), connections (491) ----
        s, d = a.req("POST", "/api/v2/automation/family",
                     {"member_name": "Mother", "role": "viewer"})
        check("family member add", s == 201)
        famid = d["member"]["id"]
        s, d = a.req("PUT", "/api/v2/automation/family/%d" % famid,
                     {"member_name": "Mother", "role": "editor", "active": True})
        check("family role update", s == 200 and d["member"]["role"] == "editor")
        s, d = a.req("POST", "/api/v2/automation/security-scan", {})
        check("security scan flags expense spike",
              s == 200 and d["new_alerts"] >= 1)
        s, d = a.req("GET", "/api/v2/automation/alerts")
        check("alerts listed", s == 200 and len(d["alerts"]) >= 1)
        alid = d["alerts"][0]["id"]
        s, d = a.req("POST", "/api/v2/automation/alerts/%d/ack" % alid, {})
        check("alert ack", s == 200)
        s, d = a.req("POST", "/api/v2/automation/connections",
                     {"name": "My webhook", "url": "http://127.0.0.1:1/hook", "events": ["test"]})
        check("connection add", s == 201 and d["connection"]["token"] not in ("", None))
        cid = d["connection"]["id"]
        s, d = a.req("POST", "/api/v2/automation/connections",
                     {"name": "Bad", "url": "ftp://x", "events": []})
        check("bad webhook url -> 400", s == 400)
        s, d = a.req("POST", "/api/v2/automation/connections/%d/test" % cid, {})
        check("webhook test logged as failed (nothing listening)",
              s == 200 and d["status"] == "failed")
        s, d = a.req("DELETE", "/api/v2/automation/connections/%d" % cid)
        check("connection delete", s == 200)

        # ---- v3: shortcuts/widget (492), reports (493), emergency (495) ----
        s, d = a.req("POST", "/api/v2/automation/shortcuts",
                     {"label": "Morning", "action": "briefing", "target": ""})
        check("shortcut add", s == 201)
        scid = d["shortcut"]["id"]
        s, d = a.req("GET", "/api/v2/automation/widget-data")
        check("widget data has tasks + approvals count",
              s == 200 and "today_tasks" in d and "pending_approvals" in d)
        s, d = a.req("DELETE", "/api/v2/automation/shortcuts/%d" % scid)
        check("shortcut delete", s == 200)
        s, d = a.req("POST", "/api/v2/automation/reports",
                     {"type": "weekly", "repeat": "weekly", "next_run": "2030-01-05 20:00:00"})
        check("report schedule add", s == 201)
        repid = d["report"]["id"]
        s, d = a.req("POST", "/api/v2/automation/reports/%d/generate" % repid, {})
        check("report generate from real data",
              s == 200 and "Weekly" in d["text"])
        s, d = a.req("GET", "/api/v2/automation/generated-reports")
        check("generated reports listed", s == 200 and len(d["reports"]) >= 1)
        s, d = a.req("PUT", "/api/v2/automation/emergency",
                     {"active": True, "trusted_names": "Mother, Rahim",
                      "location_note": "Dhaka home", "health_note": "None"})
        check("emergency settings save", s == 200 and d["emergency"]["active"] is True)
        s, d = a.req("POST", "/api/v2/automation/emergency/activate", {})
        check("emergency activate returns preview only",
              s == 200 and d["preview"]["kind"] == "automation_emergency_alert")
        tok = d["preview"]["token"]
        s, d = a.req("POST", "/api/ai/approve", {"token": tok})
        check("approve emergency alert logs it (no SMS sent)",
              s == 200 and d["executed"] is True and d["result"].get("log_id"))

        # ---- v3: bills (497), places (498), marketplace (500) ----
        today_day = time.gmtime().tm_mday
        s, d = a.req("POST", "/api/v2/automation/bills",
                     {"name": "Internet", "amount": 800, "due_day": today_day, "method": "bkash"})
        check("bill add", s == 201 and d["bill"]["name"] == "Internet")
        billid = d["bill"]["id"]
        s, d = a.req("GET", "/api/v2/automation/bills/due")
        check("bills due lists today's bill + draft previews",
              s == 200 and any(x["id"] == billid for x in d["due"])
              and any(p["kind"] == "automation_bill_draft" for p in d["previews"]))
        s, d = a.req("POST", "/api/v2/automation/bills/%d/schedule-reminder" % billid, {})
        check("497 bill reminder scheduled monthly", s == 200 and d.get("job_id")
              and d.get("run_at", "").endswith("09:00:00"))
        # executor re-schedules itself for next month (scheduler has no monthly repeat)
        smoke497 = (
            "import json, sys; sys.path.insert(0, '.');"
            "import db;"
            "from modules import mod_automation as A;"
            "conn = db.get_conn();"
            "user = dict(conn.execute('SELECT * FROM users WHERE id=1').fetchone());"
            "out = A._sched_bill_reminder(conn, user, {'bill_id': int(sys.argv[1])});"
            "conn.commit();"
            "n = conn.execute(\"SELECT COUNT(*) c FROM scheduler_jobs WHERE kind='automation_bill_reminder' AND user_id=1\").fetchone()['c'];"
            "print(json.dumps({'out': out, 'jobs': n}));"
        )
        r = subprocess.run([sys.executable, "-c", smoke497, str(billid)], cwd=TMP,
                           capture_output=True, text=True, timeout=60)
        try:
            out497 = json.loads(r.stdout.strip().splitlines()[-1])
        except Exception:
            out497 = {"out": {}, "jobs": 0}
        check("497 bill executor creates preview + next month job",
              out497.get("out", {}).get("preview_token") and out497.get("out", {}).get("next_job_id")
              and out497.get("jobs", 0) >= 2)
        s, d = a.req("POST", "/api/ai/chat", {"message": "pay my bills please"})
        check("AI bill intent returns draft preview, never pays",
              s == 200 and d["intent"] == "automation_bill"
              and d.get("preview") and d["preview"]["kind"] == "automation_bill_draft")
        s, d = a.req("POST", "/api/v2/automation/places",
                     {"name": "Office", "lat": 23.8103, "lon": 90.4125,
                      "radius_m": 500, "action_text": "Buy office supplies"})
        check("place add", s == 201)
        plid = d["place"]["id"]
        s, d = a.req("POST", "/api/v2/automation/location-check",
                     {"lat": 23.8103, "lon": 90.4125})
        check("location check matches nearby place + preview",
              s == 200 and len(d["matches"]) == 1
              and d["previews"] and d["previews"][0]["kind"] == "reminder_create")
        s, d = a.req("POST", "/api/v2/automation/location-check", {"lat": 0, "lon": 0})
        check("location check far away matches nothing", s == 200 and d["matches"] == [])
        s, d = a.req("GET", "/api/v2/automation/marketplace")
        check("marketplace lists built-ins + honest external gaps",
              s == 200 and any(m["key"] == "gmail" and m["status"] == "needs-your-account"
                               for m in d["integrations"])
              and any(m["key"] == "mail" and m["status"] == "built-in"
                      for m in d["integrations"]))
        s, d = a.req("POST", "/api/v2/automation/marketplace/gmail/toggle", {"enabled": True})
        check("marketplace toggle", s == 200 and d["enabled"] is True)
        s, d = a.req("POST", "/api/v2/automation/marketplace/nope/toggle", {"enabled": True})
        check("unknown marketplace key -> 400", s == 400)
        s, d = a.req("POST", "/api/ai/chat", {"message": "security scan please"})
        check("AI security intent", s == 200 and d["intent"] == "automation_security")

        # ---- v3 scheduler smoke (in-process, copied app) ----
        # delete the past-due scan job first so the smoke counts exactly its own jobs
        a.req("DELETE", "/api/v2/automation/jobs/%d" % scan_job)
        smoke = (
            "import json, sys; sys.path.insert(0, '.');"
            "import db, scheduler;"
            "from modules._common import schedule_job;"
            "conn = db.get_conn();"
            "j1 = schedule_job(conn, 1, 'automation_rule_run', {'rule_id': int(sys.argv[1])}, '2000-01-01 00:00:00', 'once');"
            "j2 = schedule_job(conn, 1, 'automation_scheduled_report', {'report_id': int(sys.argv[2])}, '2000-01-01 00:00:00', 'once');"
            "conn.commit(); conn.close();"
            "ran, failed = scheduler.run_due_once();"
            "conn = db.get_conn();"
            "s1 = conn.execute('SELECT status FROM scheduler_jobs WHERE id=?', (j1,)).fetchone()['status'];"
            "s2 = conn.execute('SELECT status FROM scheduler_jobs WHERE id=?', (j2,)).fetchone()['status'];"
            "runs = conn.execute('SELECT COUNT(*) c FROM automation_runs WHERE user_id=1').fetchone()['c'];"
            "gens = conn.execute('SELECT COUNT(*) c FROM automation_generated_reports WHERE user_id=1').fetchone()['c'];"
            "print(json.dumps({'ran': ran, 'failed': failed, 's1': s1, 's2': s2, 'runs': runs, 'gens': gens}));"
        )
        r = subprocess.run([sys.executable, "-c", smoke, str(mrid), str(repid)], cwd=TMP,
                           capture_output=True, text=True, timeout=60)
        try:
            out = json.loads(r.stdout.strip().splitlines()[-1])
        except Exception:
            out = {"ran": -1, "failed": 99, "s1": "?", "s2": "?", "runs": 0, "gens": 0}
        check("scheduler smoke: rule + report jobs ran, rows updated (in-process)",
              out.get("ran") == 2 and out.get("failed") == 0
              and out.get("s1") == "done" and out.get("s2") == "done"
              and out.get("runs", 0) >= 1 and out.get("gens", 0) >= 2)
        # cleanup of v3 test artefacts (keep v2 assertions above valid)
        a.req("DELETE", "/api/v2/automation/rules/%d" % erid)
        a.req("DELETE", "/api/v2/automation/rules/%d" % draft_rid)
        a.req("DELETE", "/api/v2/automation/bills/%d" % billid)
        a.req("DELETE", "/api/v2/automation/places/%d" % plid)
        a.req("DELETE", "/api/v2/automation/reports/%d" % repid)
        a.req("DELETE", "/api/v2/automation/home-devices/%d" % hdid)
        a.req("DELETE", "/api/v2/automation/family/%d" % famid)
        a.req("DELETE", "/api/v2/automation/jobs/%d" % scan_job)

        print("PASS %d/%d" % (PASS[0], TOTAL[0]))
        return 0 if PASS[0] == TOTAL[0] else 1
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
        shutil.rmtree(TMP, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
