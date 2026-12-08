"""Tests for mod_people (Category 22, features 601-629).
Stdlib only. Copies app/ to /tmp, starts a fresh server, exercises
every route + AI intents through /api/ai/chat + approve.
Usage: python3 app/tests/test_people.py   (run from repo root)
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
import urllib.parse
import urllib.request

PORT = 18071
BASE = "http://127.0.0.1:%d" % PORT
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
APP = os.path.join(ROOT, "app")
TMP = "/tmp/v2test_people"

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
    logf = open("/tmp/v2test_people_server.log", "w")
    proc = subprocess.Popen([sys.executable, "server.py"], cwd=TMP, env=env,
                            stdout=logf, stderr=subprocess.STDOUT)
    try:
        # wait for server (GET / returns HTML, so use raw urlopen)
        # startup can take ~40s when many workers run in parallel
        for _ in range(300):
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
        op = make_opener()
        anon = make_opener()
        s, _ = req(anon, "GET", "/api/v2/people/summary")
        check("unauth summary 401", s == 401, str(s))
        s, _ = req(anon, "POST", "/api/v2/people/logs",
                   {"kind": "shopkeeper", "title": "x"})
        check("unauth create 401", s == 401, str(s))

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

        # 3. summary
        s, d = req(op, "GET", "/api/v2/people/summary")
        check("summary 200", s == 200 and d.get("counts") == {}, str(d)[:200])
        check("summary expenses 0", d.get("expenses_30d") == 0)

        # 4. generic log: one full CRUD cycle per tracker kind (29 kinds)
        kinds = ["farmer_crop", "farmer_price", "labourer", "driver",
                 "homemaker", "elderly", "accessibility", "expat",
                 "fisherman", "garment", "shopkeeper", "voice_only",
                 "jobseeker", "married", "pregnancy", "baby", "prayer",
                 "offline", "domestic", "vendor", "single_mother",
                 "retired", "livestock", "construction", "caregiver",
                 "disabled_child_parent", "newcomer", "hawker", "weaver"]
        first_id = None
        for k in kinds:
            s, d = req(op, "POST", "/api/v2/people/logs",
                       {"kind": k, "title": "test %s" % k, "amount": 100,
                        "log_date": "2026-12-01", "status": "done",
                        "notes": "n", "detail1": "d1", "detail2": "d2"},
                       csrf=csrf)
            if first_id is None and s == 201:
                first_id = d["item"]["id"]
            check("create log %s" % k, s == 201, str(d)[:160])
            s, d = req(op, "GET", "/api/v2/people/logs?kind=%s" % k)
            check("list log %s" % k, s == 200 and len(d["items"]) == 1
                  and d["items"][0]["kind"] == k, str(d)[:160])
        # get / update / delete on the first log
        s, d = req(op, "GET", "/api/v2/people/logs/%d" % first_id)
        check("get log", s == 200 and d["item"]["id"] == first_id)
        s, d = req(op, "PUT", "/api/v2/people/logs/%d" % first_id,
                   {"status": "paid", "title": "updated"}, csrf=csrf)
        check("update log", s == 200 and d["item"]["status"] == "paid"
              and d["item"]["title"] == "updated", str(d)[:160])
        s, d = req(op, "DELETE", "/api/v2/people/logs/%d" % first_id,
                   csrf=csrf)
        check("delete log", s == 200 and d.get("deleted") is True)
        s, _ = req(op, "GET", "/api/v2/people/logs/%d" % first_id)
        check("deleted log 404", s == 404, str(s))
        # invalid input
        s, d = req(op, "POST", "/api/v2/people/logs",
                   {"kind": "nope", "title": "x"}, csrf=csrf)
        check("bad kind 400", s == 400, str(s))
        s, d = req(op, "POST", "/api/v2/people/logs",
                   {"kind": "shopkeeper"}, csrf=csrf)
        check("missing title 400", s == 400, str(s))
        s, d = req(op, "POST", "/api/v2/people/logs",
                   {"kind": "shopkeeper", "title": "x", "amount": -5},
                   csrf=csrf)
        check("negative amount 400", s == 400, str(s))

        # 5. other-user access -> 403
        op2 = make_opener()
        s, _ = req(op2, "POST", "/api/auth/register",
                   {"name": "Bina", "email": "bina@test.local",
                    "password": "password123", "lang": "en"})
        s, d = req(op2, "POST", "/api/auth/login",
                   {"email": "bina@test.local", "password": "password123"})
        check("login B 200", s == 200, str(d))
        s, d = req(op2, "GET", "/api/csrf")
        csrf2 = d.get("csrf_token")
        s, d = req(op, "GET", "/api/v2/people/logs?kind=labourer")
        other_id = d["items"][0]["id"]
        s, _ = req(op2, "GET", "/api/v2/people/logs/%d" % other_id)
        check("other user get 403", s == 403, str(s))
        s, _ = req(op2, "DELETE", "/api/v2/people/logs/%d" % other_id,
                   csrf=csrf2)
        check("other user delete 403", s == 403, str(s))

        # 6. crops (601)
        s, d = req(op, "POST", "/api/v2/people/crops",
                   {"crop": "ধান", "field": "উত্তর ক্ষেত",
                    "sowing_date": "2026-11-01",
                    "harvest_date": "2027-03-01", "notes": "test"},
                   csrf=csrf)
        check("create crop 201", s == 201, str(d)[:160])
        crop_id = d["item"]["id"]
        s, d = req(op, "GET", "/api/v2/people/crops")
        check("list crops", s == 200 and len(d["items"]) == 1)
        s, _ = req(op, "POST", "/api/v2/people/crops",
                   {"crop": "x", "sowing_date": "2026-11-01",
                    "harvest_date": "2026-10-01"}, csrf=csrf)
        check("harvest before sowing 400", s == 400, str(s))
        s, _ = req(op2, "DELETE", "/api/v2/people/crops/%d" % crop_id,
                   csrf=csrf2)
        check("other user crop delete 403", s == 403, str(s))
        s, d = req(op, "DELETE", "/api/v2/people/crops/%d" % crop_id,
                   csrf=csrf)
        check("delete crop", s == 200 and d.get("deleted") is True)

        # 7. prices (602) — user-recorded, labelled
        s, d = req(op, "POST", "/api/v2/people/prices",
                   {"item": "ধান", "market": "সদর হাট", "price": 1250,
                    "unit": "মণ", "price_date": "2026-12-01"}, csrf=csrf)
        check("create price 201", s == 201, str(d)[:160])
        price_id = d["item"]["id"]
        s, d = req(op, "GET", "/api/v2/people/prices")
        check("list prices", s == 200 and d["items"][0]["price"] == 1250)
        s, _ = req(op, "POST", "/api/v2/people/prices",
                   {"item": "x", "price": -1}, csrf=csrf)
        check("negative price 400", s == 400, str(s))
        s, d = req(op, "DELETE", "/api/v2/people/prices/%d" % price_id,
                   csrf=csrf)
        check("delete price", s == 200 and d.get("deleted") is True)

        # 8. check-ins (606)
        s, d = req(op, "GET", "/api/v2/people/checkins/status")
        check("checkin status missed", s == 200 and d.get("missed_alert") is True)
        s, d = req(op, "POST", "/api/v2/people/checkins",
                   {"check_date": "2026-12-01", "status": "ok",
                    "note": "fine"}, csrf=csrf)
        check("create checkin 201", s == 201, str(d)[:160])
        chk_id = d["item"]["id"]
        s, _ = req(op, "POST", "/api/v2/people/checkins",
                   {"status": "maybe"}, csrf=csrf)
        check("bad checkin status 400", s == 400, str(s))
        s, d = req(op, "GET", "/api/v2/people/checkins")
        check("list checkins", s == 200 and len(d["items"]) == 1)
        s, d = req(op, "DELETE", "/api/v2/people/checkins/%d" % chk_id,
                   csrf=csrf)
        check("delete checkin", s == 200 and d.get("deleted") is True)

        # 9. settings (607/612)
        s, d = req(op, "GET", "/api/v2/people/settings")
        check("settings defaults", s == 200 and d["item"]["large_text"] == 0)
        s, d = req(op, "PUT", "/api/v2/people/settings",
                   {"large_text": 1, "high_contrast": 0, "voice_first": 1},
                   csrf=csrf)
        check("update settings", s == 200 and d["item"]["large_text"] == 1
              and d["item"]["voice_first"] == 1, str(d)[:160])
        s, _ = req(op, "PUT", "/api/v2/people/settings",
                   {"large_text": "yes"}, csrf=csrf)
        check("bad settings value 400", s == 400, str(s))

        # 10. pregnancy (615)
        s, _ = req(op, "POST", "/api/v2/people/pregnancy",
                   {"lmp_date": "2999-01-01"}, csrf=csrf)
        check("future lmp 400", s == 400, str(s))
        s, d = req(op, "POST", "/api/v2/people/pregnancy",
                   {"lmp_date": "2026-10-01", "notes": "test"}, csrf=csrf)
        check("save pregnancy", s == 201 and d["item"]["week"] >= 8,
              str(d)[:200])
        s, d = req(op, "GET", "/api/v2/people/pregnancy")
        check("get pregnancy week+due", s == 200 and d["item"]
              and d["item"].get("due_date") and d["item"].get("info"),
              str(d)[:200])
        s, d = req(op, "GET", "/api/v2/people/pregnancy/info?week=20")
        check("pregnancy info + disclaimer", s == 200
              and "not medical advice" in d.get("disclaimer_en", ""),
              str(d)[:200])
        s, _ = req(op, "GET", "/api/v2/people/pregnancy/info?week=99")
        check("pregnancy info bad week 400", s == 400, str(s))
        s, d = req(op, "DELETE", "/api/v2/people/pregnancy", csrf=csrf)
        check("delete pregnancy", s == 200 and d.get("deleted") is True)
        s, d = req(op, "GET", "/api/v2/people/pregnancy")
        check("pregnancy gone", s == 200 and d["item"] is None)

        # 11. places (627) — 192-place DB
        s, d = req(op, "GET", "/api/v2/people/places?q=cox&limit=5")
        check("places search", s == 200 and d.get("total_places") == 192
              and any("Cox" in (i.get("name_en") or "")
                      for i in d["items"]), str(d)[:300])
        s, d = req(op, "GET", "/api/v2/people/places?category=public_hospital&limit=3")
        check("places category filter", s == 200
              and all(i["category"] == "public_hospital" for i in d["items"])
              and len(d["items"]) > 0, str(d)[:200])

        # 12. AI intents through /api/ai/chat + approve
        s, d = req(op, "POST", "/api/ai/chat",
                   {"message": "record today's sale in my shop book"},
                   csrf=csrf)
        pv = d.get("preview") or {}
        check("AI sale preview", s == 200 and pv.get("kind") == "people_log_create",
              str(d)[:300])
        if pv.get("token"):
            s, d = req(op, "POST", "/api/ai/approve",
                       {"token": pv["token"]}, csrf=csrf)
            check("AI approve sale executes", s == 200
                  and d.get("executed") is True, str(d)[:300])
            s, d = req(op, "GET", "/api/v2/people/logs?kind=shopkeeper")
            check("approved sale log exists", s == 200
                  and any(i["title"] == "record today's sale in my shop book"
                          for i in d["items"]))
        s, d = req(op, "POST", "/api/ai/chat", {"message": "ভালো আছি"},
                   csrf=csrf)
        pv = d.get("preview") or {}
        check("AI checkin preview", s == 200
              and pv.get("kind") == "people_checkin_create", str(d)[:300])
        if pv.get("token"):
            s, d = req(op, "POST", "/api/ai/approve",
                       {"token": pv["token"]}, csrf=csrf)
            check("AI approve checkin executes", s == 200
                  and d.get("executed") is True, str(d)[:300])

        # 13. fix round 2 (2026-12-01): 601 crop advice, 603 work board,
        # 613 skill paths, 621 benefits, 626 disability help
        s, d = req(op, "GET", "/api/v2/people/crop-advice?symptoms=" +
                   urllib.parse.quote("yellowing leaves"))
        check("601 crop advice match",
              s == 200 and any(x["id"] == "yellow_leaves"
                               for x in d.get("matched", []))
              and "not a diagnosis" in d.get("note_en", ""), str(d)[:300])
        s, d = req(op, "GET", "/api/v2/people/crop-advice?symptoms=" +
                   urllib.parse.quote("purple zigzag stems"))
        check("601 crop advice unknown no-match",
              s == 200 and d.get("no_match") is True
              and d.get("matched") == [], str(d)[:300])
        s, d = req(op, "POST", "/api/v2/people/work-board",
                   {"title": "ধান কাটা", "work_type": "harvest",
                    "area": "সদর", "wage": "600/day",
                    "contact": "01700000000"}, csrf=csrf)
        check("603 work board post", s == 201, str(d)[:200])
        wb_id = d["item"]["id"]
        s, d = req(op2, "GET", "/api/v2/people/work-board")
        check("603 work board visible to other user",
              s == 200 and len(d["items"]) == 1
              and d["items"][0]["title"] == "ধান কাটা"
              and "in-app board only" in d.get("note_en", ""), str(d)[:300])
        s, _ = req(op2, "DELETE", "/api/v2/people/work-board/%d" % wb_id,
                   csrf=csrf2)
        check("603 work board other user delete 403", s == 403, str(s))
        s, d = req(op, "DELETE", "/api/v2/people/work-board/%d" % wb_id,
                   csrf=csrf)
        check("603 work board owner delete",
              s == 200 and d.get("deleted") is True)
        s, d = req(op, "GET", "/api/v2/people/skill-paths")
        check("613 skill paths >= 4",
              s == 200 and len(d.get("items", [])) >= 4, str(d)[:200])
        s, d = req(op, "GET", "/api/v2/people/skill-paths/excel_data_entry")
        check("613 skill path detail steps",
              s == 200 and len(d.get("item", {}).get("steps", [])) == 5,
              str(d)[:300])
        s, _ = req(op, "GET", "/api/v2/people/skill-paths/nope")
        check("613 skill path unknown 404", s == 404, str(s))
        s, d = req(op, "GET", "/api/v2/people/benefits")
        check("621 benefits programs + office pointer",
              s == 200 and len(d.get("items", [])) == 5
              and all("union parishad" in i["office_en"]
                      for i in d["items"]), str(d)[:300])
        s, d = req(op, "GET", "/api/v2/people/benefits?group=widow")
        check("621 benefits group filter",
              s == 200 and len(d.get("items", [])) == 1, str(d)[:200])
        s, d = req(op, "GET", "/api/v2/people/disability-help")
        check("626 disability help steps + CRP, no listings",
              s == 200 and len(d.get("steps", [])) == 4
              and "CRP" in d.get("institution_en", "")
              and "official channels" in d.get("institution_en", ""),
              str(d)[:300])

        # 14. missing CSRF -> 403
        s, _ = req(op, "POST", "/api/v2/people/logs",
                   {"kind": "shopkeeper", "title": "x"})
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
