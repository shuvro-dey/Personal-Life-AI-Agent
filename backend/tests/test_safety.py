"""Test mod_safety. Standalone: python3 app/tests/test_safety.py (repo root).

Copies app/ to /tmp, fresh DB, starts server, registers+logs in two users,
exercises every safety route incl. 401/403/400 negatives. Login history:
v1 login cannot be hooked without editing server.py, so a login AFTER the
module is active is recorded by calling POST /api/v2/safety/logins/record
right after login — that is what this test verifies (recorded login appears
in the list with the real client IP 127.0.0.1).
"""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import urllib.error

PORT = 18131
BASE = "http://127.0.0.1:%d" % PORT
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = "/tmp/v2test_safety"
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

    def req(self, method, path, body=None, headers=None):
        data = json.dumps(body).encode() if body is not None else None
        r = urllib.request.Request(BASE + path, data=data, method=method)
        r.add_header("Content-Type", "application/json")
        if self.cookies:
            r.add_header("Cookie", self.cookies)
        if self.csrf:
            r.add_header("X-CSRF-Token", self.csrf)
        for k, v in (headers or {}).items():
            r.add_header(k, v)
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
        return True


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
        s, d = anon.req("GET", "/api/v2/safety/overview")
        check("unauthenticated overview -> 401", s == 401)
        s, d = anon.req("POST", "/api/auth/register",
                        {"name": "Asha", "email": "asha@test.local", "password": "password123", "lang": "en"})
        check("register user A", s == 201)
        s, d = anon.req("POST", "/api/auth/register",
                        {"name": "Babu", "email": "babu@test.local", "password": "password123", "lang": "bn"})
        check("register user B", s == 201)
        # v3.1: register logs the user in, so this client now holds Babu's
        # session — recreate it for the later "unauthenticated" checks.
        anon = Client()
        a = Client()
        a.login("asha@test.local", "password123")
        b = Client()
        b.login("babu@test.local", "password123")

        # overview (privacy audit from real data)
        s, d = a.req("GET", "/api/v2/safety/overview")
        check("overview ok, pin not set", s == 200 and d["overview"]["pin_set"] is False
              and d["overview"]["blocked_count"] == 0)

        # PIN: invalid, set, verify wrong/right, change, duplicate set
        s, d = a.req("POST", "/api/v2/safety/pin/set", {"pin": "12"})
        check("pin too short -> 400", s == 400)
        s, d = a.req("POST", "/api/v2/safety/pin/set", {"pin": "1234"})
        check("pin set", s == 201)
        s, d = a.req("POST", "/api/v2/safety/pin/set", {"pin": "5678"})
        check("pin duplicate set -> 400", s == 400)
        s, d = a.req("POST", "/api/v2/safety/pin/verify", {"pin": "0000"})
        check("pin verify wrong", s == 200 and d["verified"] is False)
        s, d = a.req("POST", "/api/v2/safety/pin/verify", {"pin": "1234"})
        check("pin verify right", s == 200 and d["verified"] is True)
        s, d = a.req("POST", "/api/v2/safety/pin/change", {"old_pin": "0000", "new_pin": "5678"})
        check("pin change wrong old -> 400", s == 400)
        s, d = a.req("POST", "/api/v2/safety/pin/change", {"old_pin": "1234", "new_pin": "5678"})
        check("pin change ok", s == 200)
        s, d = a.req("POST", "/api/v2/safety/pin/verify", {"pin": "5678"})
        check("pin verify new", s == 200 and d["verified"] is True)
        s, d = b.req("POST", "/api/v2/safety/pin/verify", {"pin": "5678"})
        check("other user pin not set", s == 200 and d["verified"] is False and d["pin_set"] is False)

        # login history: record the login that just happened, then list
        s, d = a.req("POST", "/api/v2/safety/logins/record", {})
        check("record login", s == 201 and d["login"]["ip"] == "127.0.0.1")
        s, d = a.req("GET", "/api/v2/safety/logins")
        check("login history lists recorded login",
              s == 200 and len(d["logins"]) >= 1 and d["logins"][0]["ip"] == "127.0.0.1")
        s, d = b.req("GET", "/api/v2/safety/logins")
        check("other user sees no logins", s == 200 and len(d["logins"]) == 0)

        # blocked list: block B (id 2), list, unblock, other-user 403
        s, d = a.req("POST", "/api/v2/safety/blocked", {"user_id": 2})
        check("block user", s == 201)
        s, d = a.req("GET", "/api/v2/safety/blocked")
        check("blocked list has B", s == 200 and len(d["blocked"]) == 1 and d["blocked"][0]["blocked_id"] == 2)
        bid = d["blocked"][0]["id"]
        s, d = b.req("DELETE", "/api/v2/safety/blocked/%d" % bid)
        check("other user unblock -> 403", s == 403)
        s, d = a.req("DELETE", "/api/v2/safety/blocked/%d" % bid)
        check("unblock ok", s == 200)
        s, d = a.req("POST", "/api/v2/safety/blocked", {"user_id": 1})
        check("block self -> 400", s == 400)
        s, d = a.req("POST", "/api/v2/safety/blocked", {"user_id": 9999})
        check("block missing user -> 404", s == 404)

        # emergency contacts CRUD + ownership + validation
        s, d = a.req("POST", "/api/v2/safety/contacts", {"name": "Ma", "phone": "bad"})
        check("contact bad phone -> 400", s == 400)
        s, d = a.req("POST", "/api/v2/safety/contacts",
                     {"name": "Ma", "phone": "+8801712345678", "relation": "Mother"})
        check("contact create", s == 201 and d["contact"]["name"] == "Ma")
        cid = d["contact"]["id"]
        s, d = a.req("GET", "/api/v2/safety/contacts")
        check("contact list", s == 200 and len(d["contacts"]) == 1)
        s, d = b.req("PUT", "/api/v2/safety/contacts/%d" % cid,
                     {"name": "X", "phone": "+8801711111111", "relation": ""})
        check("other user update contact -> 403", s == 403)
        s, d = a.req("PUT", "/api/v2/safety/contacts/%d" % cid,
                     {"name": "Ma", "phone": "+8801712345678", "relation": "Mother"})
        check("contact update", s == 200)
        s, d = a.req("DELETE", "/api/v2/safety/contacts/%d" % cid)
        check("contact delete", s == 200)
        s, d = a.req("DELETE", "/api/v2/safety/contacts/%d" % cid)
        check("contact delete missing -> 404", s == 404)

        # verified numbers: only real numbers from numbers.json
        s, d = a.req("GET", "/api/v2/safety/numbers")
        nums = [n["number"] for n in d["numbers"]]
        check("verified numbers include 999, no blanks",
              s == 200 and "999" in nums and all(nums))

        # AI intents through /api/ai/chat
        s, d = a.req("POST", "/api/ai/chat", {"message": "show my logins"})
        check("AI show my logins", s == 200 and d["intent"] == "safety_logins"
              and "127.0.0.1" in d["reply"])
        s, d = a.req("POST", "/api/ai/chat", {"message": "emergency contact"})
        check("AI emergency contacts lists 999", s == 200 and "999" in d["reply"])
        s, d = a.req("POST", "/api/ai/chat",
                     {"message": "add contact — Baba, 01712345678"})
        check("AI contact add returns preview (not executed)",
              s == 200 and d.get("preview") and d["preview"]["kind"] == "safety_contact_add")
        tok = d["preview"]["token"]
        s, d = a.req("POST", "/api/ai/approve", {"token": tok})
        check("approve preview creates contact", s == 200 and d["executed"] is True)
        s, d = a.req("GET", "/api/v2/safety/contacts")
        check("approved contact present", len(d["contacts"]) == 1
              and d["contacts"][0]["phone"] == "01712345678")

        # ================= v3: safety (327-331, 334-343, 345-347, 349, 350) =================
        s, d = anon.req("GET", "/api/v2/safety/scans")
        check("v3 unauth scans 401", s == 401)

        # ---- 327/335/343/346 scans
        s, d = a.req("POST", "/api/v2/safety/scan",
                     {"kind": "scam", "content": "You won the lottery! Send your OTP now to claim free taka", "sender": "01999999999"})
        check("v3 scam scan dangerous", s == 201 and d["item"]["verdict"] == "dangerous" and d["item"]["risk_score"] >= 6)
        scid = d["item"]["id"]
        s, d = a.req("POST", "/api/v2/safety/scan",
                     {"kind": "fraud", "content": "Hello, this is your bank. Your account will close - verify now and send your OTP", "sender": "Bank"})
        check("v3 fraud scan dangerous", s == 201 and d["item"]["verdict"] == "dangerous" and d["item"]["risk_score"] == 8)
        s, d = a.req("POST", "/api/v2/safety/scan",
                     {"kind": "file", "content": "Please open this file: app.apk", "sender": "unknown"})
        check("v3 file scan APK risky", s == 201 and d["item"]["verdict"] in ("suspicious", "dangerous"))
        s, d = a.req("POST", "/api/v2/safety/scan",
                     {"kind": "spam_call", "content": "Hello, you have a parcel", "sender": "01700000000"})
        check("v3 spam call scan", s == 201 and d["item"]["verdict"] == "looks_safe")
        s, d = a.req("GET", "/api/v2/safety/scans?kind=scam")
        check("v3 scans filter by kind", s == 200 and len(d["items"]) == 1)
        s, d = a.req("PUT", "/api/v2/safety/scans/%d" % scid, {"status": "blocked"})
        check("v3 scan mark blocked", s == 200 and d["item"]["status"] == "blocked")
        s, d = a.req("POST", "/api/v2/safety/scan", {"kind": "scam", "content": ""})
        check("v3 scan empty 400", s == 400)
        s, d = b.req("DELETE", "/api/v2/safety/scans/%d" % scid)
        check("v3 other user delete scan 403", s == 403)
        s, d = a.req("DELETE", "/api/v2/safety/scans/%d" % scid)
        check("v3 scan delete", s == 200)

        # ---- 328 leaks + privacy check
        s, d = a.req("POST", "/api/v2/safety/leaks",
                     {"info_type": "phone", "where_seen": "A public Facebook post", "detail": "My number was shared"})
        check("v3 leak create with removal steps", s == 201 and d["removal_steps"])
        lkid = d["item"]["id"]
        s, d = a.req("PUT", "/api/v2/safety/leaks/%d" % lkid, {"status": "reported"})
        check("v3 leak update", s == 200 and d["item"]["status"] == "reported")
        s, d = a.req("GET", "/api/v2/safety/privacy-check")
        check("v3 privacy check real data", s == 200 and d["score"] >= 0 and any(f["key"] == "pin" for f in d["findings"]))
        s, d = a.req("DELETE", "/api/v2/safety/leaks/%d" % lkid)
        check("v3 leak delete", s == 200)

        # ---- 329 lost phone
        s, d = a.req("POST", "/api/v2/safety/lost-phones",
                     {"phone_model": "Samsung A54", "last_location": "Dhanmondi"})
        check("v3 lost phone create with steps", s == 201 and len(d["steps"]) >= 5)
        lpid = d["item"]["id"]
        s, d = a.req("PUT", "/api/v2/safety/lost-phones/%d" % lpid, {"status": "locked", "steps_done": "Called operator"})
        check("v3 lost phone update", s == 200 and d["item"]["status"] == "locked")
        s, d = a.req("DELETE", "/api/v2/safety/lost-phones/%d" % lpid)
        check("v3 lost phone delete", s == 200)

        # ---- 330 home events
        s, d = a.req("POST", "/api/v2/safety/home-events",
                     {"event": "Door left open at night", "detail": "Back door was open", "severity": "medium"})
        check("v3 home event create", s == 201)
        hmid = d["item"]["id"]
        s, d = a.req("PUT", "/api/v2/safety/home-events/%d" % hmid, {"status": "checked"})
        check("v3 home event update", s == 200 and d["item"]["status"] == "checked")
        s, d = a.req("DELETE", "/api/v2/safety/home-events/%d" % hmid)
        check("v3 home event delete", s == 200)

        # ---- 331 child rules
        s, d = a.req("POST", "/api/v2/safety/child-rules",
                     {"child_name": "Rafi", "age": 10, "rule": "No talking to strangers online", "app": "YouTube", "limit_minutes": 60})
        check("v3 child rule create", s == 201)
        crid = d["item"]["id"]
        s, d = a.req("GET", "/api/v2/safety/child-rules")
        check("v3 child rules guide", s == 200 and "guide" in str(d).lower())
        s, d = a.req("DELETE", "/api/v2/safety/child-rules/%d" % crid)
        check("v3 child rule delete", s == 200)

        # ---- 334 travel guide
        s, d = a.req("POST", "/api/v2/safety/travel-guides",
                     {"destination": "Cox's Bazar", "notes": "Stay near hotel area", "emergency_numbers": "999"})
        check("v3 travel guide create", s == 201)
        tgid = d["item"]["id"]
        s, d = a.req("GET", "/api/v2/safety/travel-guides/%d" % tgid)
        check("v3 travel guide tips", s == 200 and len(d["item"]["tips"]) >= 4)
        s, d = a.req("DELETE", "/api/v2/safety/travel-guides/%d" % tgid)
        check("v3 travel guide delete", s == 200)

        # ---- 336 identity
        s, d = a.req("POST", "/api/v2/safety/identity",
                     {"platform": "Facebook", "account_name": "Asha Fake"})
        check("v3 identity create with report draft", s == 201 and "not mine" in d["item"]["report_draft"])
        idid = d["item"]["id"]
        s, d = a.req("DELETE", "/api/v2/safety/identity/%d" % idid)
        check("v3 identity delete", s == 200)

        # ---- 337 file shares
        s, d = a.req("POST", "/api/v2/safety/file-shares",
                     {"filename": "family.jpg", "shared_with": "Asha", "has_personal_info": True, "has_child_photo": True})
        check("v3 file share warns", s == 201 and d["item"]["status"] == "warn" and len(d["warnings"]) == 2)
        flid = d["item"]["id"]
        s, d = a.req("DELETE", "/api/v2/safety/file-shares/%d" % flid)
        check("v3 file share delete", s == 200)

        # ---- 338 bullying
        s, d = a.req("POST", "/api/v2/safety/bullying",
                     {"who": "Unknown user", "platform": "Facebook", "detail": "Mean messages every day", "evidence_note": "Screenshots saved"})
        check("v3 bullying create", s == 201)
        buid = d["item"]["id"]
        s, d = a.req("POST", "/api/v2/safety/bullying/%d/action" % buid, {"action": "block_draft"})
        check("v3 bullying block draft", s == 200 and d["draft"])
        s, d = a.req("POST", "/api/v2/safety/bullying/%d/action" % buid, {"action": "report"})
        check("v3 bullying report filed", s == 200 and d["reported"] is True)
        s, d = a.req("DELETE", "/api/v2/safety/bullying/%d" % buid)
        check("v3 bullying delete", s == 200)

        # ---- 339 driving
        s, d = a.req("POST", "/api/v2/safety/driving",
                     {"trip_date": "2026-12-10", "route": "Dhaka to Chattogram", "weather_note": "Rain expected"})
        check("v3 driving create with checklist", s == 201 and len(d["checklist"]) >= 3)
        drid = d["item"]["id"]
        s, d = a.req("DELETE", "/api/v2/safety/driving/%d" % drid)
        check("v3 driving delete", s == 200)

        # ---- 340 health shares (consent required)
        s, d = a.req("POST", "/api/v2/safety/health-shares",
                     {"doc_type": "Blood test", "shared_with": "Dr. Karim", "purpose": "Checkup"})
        check("v3 health share without consent 400", s == 400)
        s, d = a.req("POST", "/api/v2/safety/health-shares",
                     {"doc_type": "Blood test", "shared_with": "Dr. Karim", "purpose": "Checkup", "consent": True})
        check("v3 health share with consent", s == 201)
        hsid = d["item"]["id"]
        s, d = a.req("DELETE", "/api/v2/safety/health-shares/%d" % hsid)
        check("v3 health share delete", s == 200)

        # ---- 341 shopping check
        s, d = a.req("POST", "/api/v2/safety/shopping-check",
                     {"shop_name": "CheapPhones", "shop_url": "http://cheap-phones.example", "price": 50})
        check("v3 shopping check risky http", s == 201 and d["item"]["verdict"] == "risky")
        shid = d["item"]["id"]
        s, d = a.req("DELETE", "/api/v2/safety/shopping-checks/%d" % shid)
        check("v3 shopping check delete", s == 200)

        # ---- 342 home alone
        s, d = a.req("POST", "/api/v2/safety/alone",
                     {"who": "Rafi", "alone_date": "2026-12-06", "checkin_time": "18:00"})
        check("v3 alone create with checklist", s == 201 and len(d["checklist"]) >= 4)
        alid = d["item"]["id"]
        s, d = a.req("DELETE", "/api/v2/safety/alone/%d" % alid)
        check("v3 alone delete", s == 200)

        # ---- 345 docs
        s, d = a.req("POST", "/api/v2/safety/docs",
                     {"doc_type": "Passport", "expiry_date": "2027-01-01", "notes": "Keep copy safe"})
        check("v3 doc create", s == 201)
        dcid = d["item"]["id"]
        s, d = a.req("DELETE", "/api/v2/safety/docs/%d" % dcid)
        check("v3 doc delete", s == 200)

        # ---- 347 support
        s, d = a.req("GET", "/api/v2/safety/support")
        check("v3 support resources 999/1098", s == 200 and any(n["number"] == "999" for n in d["emergency"]))
        s, d = a.req("POST", "/api/v2/safety/support/log", {"feeling": "stressed", "note": "Work pressure"})
        check("v3 support log private", s == 201 and len(d["steps"]) >= 4)
        s, d = a.req("POST", "/api/v2/safety/support/draft", {"to_name": "Asha", "feeling": "very stressed"})
        check("v3 support draft never sent", s == 200 and "Asha" in d["draft"] and "without approval" in d["note_en"])

        # ---- 349 wifi
        s, d = a.req("POST", "/api/v2/safety/wifi",
                     {"network_name": "Free_WiFi", "place": "Cafe", "is_public": True})
        check("v3 wifi public risky", s == 201 and d["item"]["verdict"] == "risky")
        wfid = d["item"]["id"]
        s, d = a.req("DELETE", "/api/v2/safety/wifi/%d" % wfid)
        check("v3 wifi delete", s == 200)

        # ---- 350 weekly report
        s, d = a.req("GET", "/api/v2/safety/weekly-report")
        check("v3 weekly report score", s == 200 and d["score"] >= 0 and d["total"] == 5)

        # ---- v3 AI intent + approve
        s, d = a.req("POST", "/api/ai/chat",
                     {"message": "is this a scam: you won the lottery, send your OTP now"})
        check("v3 AI scam check preview", s == 200 and d["preview"] is not None
              and d["preview"]["kind"] == "safety_scan_create")
        tok = d["preview"]["token"]
        s, d = a.req("POST", "/api/ai/approve", {"token": tok})
        check("v3 AI approve scan", s == 200 and d["executed"] is True)
        s, d = a.req("GET", "/api/v2/safety/scans")
        check("v3 approved scan saved", s == 200 and len(d["items"]) >= 1)

        # ---- v3 scheduler smoke (in-process): safety_doc_reminder -> audit entry
        sys.path.insert(0, TMP)
        import sqlite3 as _sq3
        _c = _sq3.connect(os.path.join(TMP, "data", "app.db"))
        _c.row_factory = _sq3.Row
        _uid = _c.execute("SELECT id FROM users WHERE email='asha@test.local'").fetchone()["id"]
        _c.close()
        import db as _v3db
        from modules._common import schedule_job as _sj
        from datetime import datetime as _dt, timedelta as _td
        _conn = _v3db.get_conn()
        _past = (_dt.utcnow() - _td(seconds=5)).strftime("%Y-%m-%d %H:%M:%S")
        _jid = _sj(_conn, _uid, "safety_doc_reminder",
                   {"doc_type": "Passport", "expiry_date": "2027-01-01"}, _past, "once")
        _conn.commit()
        _conn.close()
        import scheduler as _v3sched
        _ran, _f = _v3sched.run_due_once()
        check("v3 scheduler ran doc reminder", _ran >= 1 and _f == 0)
        _conn = _v3db.get_conn()
        _row = _conn.execute("SELECT * FROM audit_log WHERE user_id=? AND action='scheduler_safety_doc'",
                             (_uid,)).fetchone()
        check("v3 doc reminder audit exists", _row is not None)
        _conn.close()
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
