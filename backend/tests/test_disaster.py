"""Tests for mod_disaster (Category 22, feature 630).
Stdlib only. Copies app/ to /tmp, starts a fresh server, exercises
every route + AI intents through /api/ai/chat + approve.
Usage: python3 app/tests/test_disaster.py   (run from repo root)
Prints PASS n/n, exits non-zero on any failure.
"""
import http.cookiejar
import json
import os
import shutil
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request

PORT = 18072
BASE = "http://127.0.0.1:%d" % PORT
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
APP = os.path.join(ROOT, "app")
TMP = "/tmp/v2test_disaster"

PASSED = [0]
FAILED = []


def check(name, cond, extra=""):
    if cond:
        PASSED[0] += 1
        print("PASS %s" % name)
    else:
        FAILED.append(name)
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
            return resp.status, json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except Exception:
            return e.code, {}


def main():
    shutil.rmtree(TMP, ignore_errors=True)
    shutil.copytree(APP, TMP)
    dbpath = os.path.join(TMP, "data", "app.db")
    if os.path.exists(dbpath):
        os.remove(dbpath)
    env = dict(os.environ, PORT=str(PORT), CAPTCHA_TEST_MODE="1")
    proc = subprocess.Popen([sys.executable, "server.py"], cwd=TMP, env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        op = make_opener()
        # wait for server (GET / returns HTML, so use raw urlopen)
        for _ in range(50):
            try:
                with urllib.request.urlopen(BASE + "/", timeout=5) as resp:
                    if resp.status == 200:
                        break
            except Exception:
                time.sleep(0.2)
        else:
            print("FAIL server did not start")
            return 1

        # 1. unauthenticated -> 401
        anon = make_opener()
        s, _ = req(anon, "GET", "/api/v2/disaster/summary")
        check("unauth summary 401", s == 401, str(s))
        s, _ = req(anon, "GET", "/api/v2/disaster/numbers")
        check("unauth numbers 401", s == 401, str(s))

        # 2. register user A
        s, d = req(op, "POST", "/api/auth/register",
                   {"name": "Asha", "email": "asha@test.local",
                    "password": "password123", "lang": "en"})
        check("register A 201", s == 201, str(d))
        # register does not log in — log in explicitly
        s, d = req(op, "POST", "/api/auth/login",
                   {"email": "asha@test.local", "password": "password123"})
        check("login A 200", s == 200, str(d))
        s, d = req(op, "GET", "/api/csrf")
        csrf = d.get("csrf_token")
        check("csrf fetched", bool(csrf))

        # 3. summary seeds the 14-item default checklist
        s, d = req(op, "GET", "/api/v2/disaster/summary")
        check("summary 200", s == 200 and d.get("checklist_total") == 14
              and d.get("checklist_done") == 0, str(d)[:300])
        check("summary verified numbers", d.get("verified_numbers") >= 5)
        check("summary offline note", "without internet" in
              (d.get("offline_note_en") or "").lower())

        # 4. numbers — ONLY verified short codes, nothing invented
        s, d = req(op, "GET", "/api/v2/disaster/numbers")
        nums = {i["number"] for i in d.get("items", [])}
        check("numbers only verified set", s == 200
              and nums <= {"999", "333", "16263", "109", "1098"}
              and {"999", "333", "16263", "109", "1098"} <= nums,
              str(d)[:400])
        check("numbers no blank", s == 200 and all(
            i.get("number") for i in d.get("items", [])))

        # 5. checklist: list / toggle / add custom / delete custom /
        #    default item cannot be deleted
        s, d = req(op, "GET", "/api/v2/disaster/checklist")
        check("checklist seeded 14", s == 200 and d.get("total") == 14
              and d.get("done") == 0, str(d)[:200])
        first = d["items"][0]
        check("checklist default not custom", first["custom"] == 0)
        s, d = req(op, "POST",
                   "/api/v2/disaster/checklist/%d/toggle" % first["id"],
                   {}, csrf=csrf)
        check("toggle checklist on", s == 200 and d["item"]["done"] == 1,
              str(d)[:200])
        s, d = req(op, "GET", "/api/v2/disaster/checklist")
        check("checklist progress 1/14", d.get("done") == 1)
        s, d = req(op, "PUT", "/api/v2/disaster/checklist/%d" % first["id"],
                   {"done": 0}, csrf=csrf)
        check("set checklist off", s == 200 and d["item"]["done"] == 0)
        s, _ = req(op, "DELETE",
                   "/api/v2/disaster/checklist/%d" % first["id"], csrf=csrf)
        check("default item delete blocked 400", s == 400, str(s))
        s, d = req(op, "POST", "/api/v2/disaster/checklist",
                   {"label_bn": "আমার ওষুধ", "label_en": "my medicine",
                    "category": "bag"}, csrf=csrf)
        check("add custom item 201", s == 201 and d["item"]["custom"] == 1,
              str(d)[:200])
        custom_id = d["item"]["id"]
        s, _ = req(op, "POST", "/api/v2/disaster/checklist",
                   {"label_bn": "", "label_en": ""}, csrf=csrf)
        check("empty checklist label 400", s == 400, str(s))
        s, d = req(op, "DELETE",
                   "/api/v2/disaster/checklist/%d" % custom_id, csrf=csrf)
        check("delete custom item", s == 200 and d.get("deleted") is True)
        s, _ = req(op, "POST",
                   "/api/v2/disaster/checklist/99999/toggle", {}, csrf=csrf)
        check("toggle missing item 404", s == 404, str(s))

        # 6. other-user access -> 403
        op2 = make_opener()
        s, _ = req(op2, "POST", "/api/auth/register",
                   {"name": "Bina", "email": "bina@test.local",
                    "password": "password123", "lang": "en"})
        s, d = req(op2, "POST", "/api/auth/login",
                   {"email": "bina@test.local", "password": "password123"})
        check("login B 200", s == 200, str(d))
        s, d = req(op2, "GET", "/api/csrf")
        csrf2 = d.get("csrf_token")
        s, _ = req(op2, "PUT",
                   "/api/v2/disaster/checklist/%d" % first["id"],
                   {"done": 1}, csrf=csrf2)
        check("other user checklist 403", s == 403, str(s))
        s, _ = req(op2, "DELETE",
                   "/api/v2/disaster/checklist/%d" % first["id"],
                   csrf=csrf2)
        check("other user checklist delete 403", s == 403, str(s))

        # 7. emergency contacts (user-entered)
        s, d = req(op, "POST", "/api/v2/disaster/contacts",
                   {"name": "Rahim", "relation": "brother",
                    "phone": "01712345678"}, csrf=csrf)
        check("create contact 201", s == 201, str(d)[:160])
        con_id = d["item"]["id"]
        s, d = req(op, "GET", "/api/v2/disaster/contacts")
        check("list contacts", s == 200 and len(d["items"]) == 1)
        s, _ = req(op, "POST", "/api/v2/disaster/contacts",
                   {"name": "x", "phone": "abc"}, csrf=csrf)
        check("bad phone 400", s == 400, str(s))
        s, _ = req(op2, "DELETE", "/api/v2/disaster/contacts/%d" % con_id,
                   csrf=csrf2)
        check("other user contact delete 403", s == 403, str(s))
        s, d = req(op, "DELETE", "/api/v2/disaster/contacts/%d" % con_id,
                   csrf=csrf)
        check("delete contact", s == 200 and d.get("deleted") is True)

        # 8. shelters (user-entered, never invented)
        s, d = req(op, "POST", "/api/v2/disaster/shelters",
                   {"name": "School shelter", "location_notes": "near bazar",
                    "capacity": "200 people"}, csrf=csrf)
        check("create shelter 201", s == 201, str(d)[:160])
        sh_id = d["item"]["id"]
        s, d = req(op, "GET", "/api/v2/disaster/shelters")
        check("list shelters", s == 200 and len(d["items"]) == 1)
        s, _ = req(op, "POST", "/api/v2/disaster/shelters",
                   {"name": ""}, csrf=csrf)
        check("shelter no name 400", s == 400, str(s))
        s, d = req(op, "DELETE", "/api/v2/disaster/shelters/%d" % sh_id,
                   csrf=csrf)
        check("delete shelter", s == 200 and d.get("deleted") is True)

        # 9. diary CRUD
        s, d = req(op, "POST", "/api/v2/disaster/diary",
                   {"title": "Flood day 1", "body": "water rising",
                    "diary_date": "2026-12-01"}, csrf=csrf)
        check("create diary 201", s == 201, str(d)[:160])
        di_id = d["item"]["id"]
        s, d = req(op, "GET", "/api/v2/disaster/diary")
        check("list diary", s == 200 and len(d["items"]) == 1)
        s, d = req(op, "GET", "/api/v2/disaster/diary/%d" % di_id)
        check("get diary", s == 200 and d["item"]["title"] == "Flood day 1")
        s, d = req(op, "PUT", "/api/v2/disaster/diary/%d" % di_id,
                   {"title": "Flood day 1 updated"}, csrf=csrf)
        check("update diary", s == 200
              and d["item"]["title"] == "Flood day 1 updated", str(d)[:160])
        s, _ = req(op2, "GET", "/api/v2/disaster/diary/%d" % di_id)
        check("other user diary get 403", s == 403, str(s))
        s, d = req(op, "DELETE", "/api/v2/disaster/diary/%d" % di_id,
                   csrf=csrf)
        check("delete diary", s == 200 and d.get("deleted") is True)
        s, _ = req(op, "GET", "/api/v2/disaster/diary/%d" % di_id)
        check("deleted diary 404", s == 404, str(s))

        # 10. AI intents through /api/ai/chat
        s, d = req(op, "POST", "/api/ai/chat",
                   {"message": "is there a flood warning today?"}, csrf=csrf)
        check("AI disaster info reply", s == 200 and "999" in d.get("reply", "")
              and d.get("preview") is None, str(d)[:300])
        s, d = req(op, "POST", "/api/ai/chat",
                   {"message": "disaster diary: water entered the house"},
                   csrf=csrf)
        pv = d.get("preview") or {}
        check("AI diary preview", s == 200
              and pv.get("kind") == "disaster_diary_create", str(d)[:300])
        if pv.get("token"):
            s, d = req(op, "POST", "/api/ai/approve",
                       {"token": pv["token"]}, csrf=csrf)
            check("AI approve diary executes", s == 200
                  and d.get("executed") is True, str(d)[:300])
            s, d = req(op, "GET", "/api/v2/disaster/diary")
            check("approved diary exists", s == 200
                  and any("water entered the house" in i["title"]
                          for i in d["items"]))

        # 10b. 628 hawker rain alert (live Open-Meteo forecast)
        s, d = req(op, "GET", "/api/v2/disaster/rain-alert?place=Dhaka")
        if s == 200:
            check("628 rain-alert hours cited",
                  isinstance(d.get("hours"), list) and len(d["hours"]) >= 20,
                  str(d)[:200])
            check("628 rain-alert bool + messages",
                  isinstance(d.get("rain_expected_next_24h"), bool)
                  and d.get("message_bn") and d.get("message_en"), str(d)[:200])
        else:
            check("628 rain-alert honest 503 when down",
                  s == 503 and "not responding" in str(d.get("error", "")),
                  str(d)[:200])
        s, d = req(op, "GET", "/api/v2/disaster/rain-alert?place=NowhereXYZ123")
        check("628 rain-alert unknown 404 (or honest 503 if lookup down)",
              s == 404 or (s == 503 and "not responding" in str(d.get("error", ""))),
              str(s))

        # 11. missing CSRF -> 403
        s, _ = req(op, "POST", "/api/v2/disaster/contacts",
                   {"name": "x", "phone": "01700000000"})
        check("missing csrf 403", s == 403, str(s))

        total = PASSED[0] + len(FAILED)
        print("PASS %d/%d" % (PASSED[0], total))
        return 0 if not FAILED else 1
    finally:
        proc.send_signal(signal.SIGTERM)
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        shutil.rmtree(TMP, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
