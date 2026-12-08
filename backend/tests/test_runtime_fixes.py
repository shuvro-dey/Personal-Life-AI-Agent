"""Regression tests for the v3.1 runtime-fix sweep (12 findings).

Runs against a live server on a throwaway copy of app/ (fresh DB).
Covers: #1 generic bare /api/v2/<slug> routes for all 24 modules,
#2 register logs the user in, #3 session-bound CSRF, #4 calc on
natural-language questions, #5 weather question-word stripping,
#6/#9 wiki fixes (verified, not re-implemented), #7 expense titles,
#8 reminder titles + hour-only times, #10 due_at/run_at formats,
#11 scheduler kind whitelist, #12 video Range 416.
Stdlib only. Prints PASS n/n, exits non-zero on any failure.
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
from datetime import date, datetime, timedelta

APP = os.path.expanduser("~/workspace/goals/personal-life-ai-assistant-social-media-app/app")
TMP = "/tmp/v2test_runtime_fixes"
PORT = 18799
BASE = "http://127.0.0.1:%d" % PORT

PASSED = 0
TOTAL = 0


def check(name, cond, extra=""):
    global PASSED, TOTAL
    TOTAL += 1
    if cond:
        PASSED += 1
        print("PASS %s" % name)
    else:
        print("FAIL %s %s" % (name, extra))


class Client:
    def __init__(self):
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.jar))
        self.csrf = None
        self.last_headers = {}

    def req(self, method, path, body=None, csrf=True, headers=None, raw_headers=None):
        url = BASE + path
        data = None
        hdrs = dict(headers or {})
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            hdrs["Content-Type"] = "application/json"
        if csrf and method in ("POST", "PUT", "DELETE") and self.csrf:
            hdrs["X-CSRF-Token"] = self.csrf
        if raw_headers:
            hdrs.update(raw_headers)
        r = urllib.request.Request(url, data=data, headers=hdrs, method=method)
        try:
            with self.opener.open(r, timeout=15) as resp:
                self.last_headers = dict(resp.headers)
                return resp.status, json.loads(resp.read().decode("utf-8") or "{}")
        except urllib.error.HTTPError as e:
            self.last_headers = dict(e.headers)
            try:
                return e.code, json.loads(e.read().decode("utf-8") or "{}")
            except Exception:
                return e.code, {}

    def get_csrf(self):
        s, d = self.req("GET", "/api/csrf", csrf=False)
        if s == 200:
            self.csrf = d.get("csrf_token")
        return s == 200 and bool(self.csrf)

    def register(self, name, email, pw="password123"):
        return self.req("POST", "/api/auth/register",
                        {"name": name, "email": email, "password": pw}, csrf=False)

    def login(self, email, pw="password123"):
        s, d = self.req("POST", "/api/auth/login", {"email": email, "password": pw},
                        csrf=False)
        if s == 200:
            self.csrf = d.get("csrf_token")
            if not self.csrf:
                self.get_csrf()
        return s, d


def wait_up(proc, timeout=25):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with urllib.request.urlopen(BASE + "/", timeout=3) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(0.5)
    return False


def find_id(d):
    """Find the created row's id in a module create response, whatever
    key the module uses (item/task/event/doc/...)."""
    if not isinstance(d, dict):
        return None
    if isinstance(d.get("id"), int):
        return d["id"]
    for v in d.values():
        if isinstance(v, dict) and isinstance(v.get("id"), int):
            return v["id"]
    return None


def any_list_len(d, minimum=1):
    if not isinstance(d, dict):
        return False
    return any(isinstance(v, list) and len(v) >= minimum for v in d.values())


def ai(client, msg):
    s, d = client.req("POST", "/api/ai/chat", {"message": msg})
    return s, d


TOMORROW = (date.today() + timedelta(days=1)).isoformat()
DAY_AFTER = (date.today() + timedelta(days=2)).isoformat()
FUTURE_DT = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d 09:00")

# (slug, create body, update body) for the generic bare routes (#1).
# Bodies are the minimal valid payloads taken from each module's own test.
SLUGS = [
    ("admission", {"institution": "University of Dhaka", "track": "du_a", "unit": "A",
                    "exam_date": "2027-01-15", "apply_deadline": "2026-12-20",
                    "fee": 1000, "target_score": 80},
     {"target_score": 85}),
    ("automation", {"name": "Morning", "trigger": "daily", "time_of_day": "07:00",
                     "action": "tasks_summary"},
     {"name": "Morning v2", "trigger": "daily", "time_of_day": "07:00",
      "action": "tasks_summary"}),
    ("calendar", {"title": "Office meeting", "event_date": TOMORROW,
                  "start_time": "10:00", "end_time": "11:00", "location": "Gulshan"},
     {"title": "Office meeting v2"}),
    ("career", {"company": "ABC Company", "role": "Junior Developer",
                "applied_date": TOMORROW, "status": "applied", "notes": "via referral"},
     {"status": "interview"}),
    ("content", {"body": "Scheduled hello", "audience": "public", "scheduled_for": FUTURE_DT},
     {"body": "Scheduled hello v2"}),
    ("disaster", {"label_bn": "আমার ওষুধ", "label_en": "my medicine", "category": "bag"},
     {"label_en": "my medicine v2", "done": False}),
    ("docs", {"title": "Meeting notes", "body": "Discussed the launch plan.",
              "tags": "work, meeting"},
     {"title": "Meeting notes v2"}),
    ("family", {"name": "Rahim Uddin", "relation": "father", "phone": "+8801712345678",
                "birthday": DAY_AFTER, "emergency": True},
     {"name": "Rahim Uddin v2"}),
    ("finance", {"month": "2026-12", "category": "food", "limit_amount": 15000},
     {"limit_amount": 16000}),
    ("food", {"item": "rice"}, {"item": "brown rice"}),
    ("govt", {"doc_type": "passport"}, {"status": "applied"}),
    ("health", {"test_name": "HbA1c", "result_value": 5.8, "unit": "%",
                "ref_low": 4, "ref_high": 5.7, "report_date": "2026-11-01"},
     {"result_value": 5.9}),
    ("home", {"item": "Ceiling fan", "room": "Bedroom", "quantity": 2,
              "category": "appliance", "purchase_date": "2025-01-10",
              "warranty_until": "2027-01-10"},
     {"quantity": 3}),
    ("learn", {"title": "Math homework", "subject": "Math", "due_date": "2027-01-20",
               "steps": ["Read chapter", "Solve exercises"]},
     {"title": "Math homework v2"}),
    ("media", {"title": "Panchatantra", "author": "Unknown", "duration_min": 300,
               "progress_min": 60},
     {"progress_min": 90}),
    ("mind", {"title": "Today", "body": "It was a calm day."}, {"title": "Today v2"}),
    ("people", {"kind": "shopkeeper", "title": "x"}, {"title": "y"}),
    ("safety", {"name": "Ma", "phone": "01712345678"},
     {"name": "Ma v2", "phone": "01712345678"}),
    ("shopping", {"item": "Ceiling fan", "desired_price": 3000, "priority": "high",
                  "shop": "Daraz", "repair_cost": 500, "replacement_cost": 3000},
     {"desired_price": 3200}),
    ("student", {"subject": "Biology", "question": "What is photosynthesis?",
                 "options": ["a", "b", "c", "d"], "answer_idx": 1},
     {"question": "What is 2+2?"}),
    ("tasks", {"title": "Buy oil"}, {"title": "Buy oil v2"}),
    ("travel", {"name": "Cox trip", "destination": "Cox's Bazar", "place_id": 1,
                "trip_type": "leisure", "start_date": "2026-12-20",
                "end_date": "2026-12-22", "budget_estimate": 15000, "travellers": 2},
     {"name": "Cox trip v2"}),
    ("voice", {"kind": "note", "title": "Shopping note",
               "transcript": "Buy milk tomorrow, call mother"},
     {"title": "Shopping note v2"}),
]


def main():
    if os.path.exists(TMP):
        shutil.rmtree(TMP)
    shutil.copytree(APP, TMP, ignore=shutil.ignore_patterns("__pycache__"))
    dbpath = os.path.join(TMP, "data", "app.db")
    if os.path.exists(dbpath):
        os.remove(dbpath)
    errf = open(os.path.join(TMP, "server.err"), "w")
    env = dict(os.environ, PORT=str(PORT), CAPTCHA_TEST_MODE="1")
    proc = subprocess.Popen([sys.executable, "server.py"], cwd=TMP, env=env,
                            stdout=subprocess.DEVNULL, stderr=errf)
    try:
        if not wait_up(proc):
            print("FAIL server did not start")
            return 1
        alice = Client()
        bob = Client()
        anon = Client()

        # ---------- #3: unauthenticated /api/csrf mints nothing ----------
        s, d = anon.req("GET", "/api/csrf", csrf=False)
        check("#3 unauthenticated /api/csrf -> 401 (no token minted)", s == 401, "%s %s" % (s, d))

        # ---------- #2: register logs the user in ----------
        s, d = alice.register("Runtime Fix", "runtime@test.local")
        check("#2 register -> 201", s == 201, "%s %s" % (s, d))
        set_cookie = alice.last_headers.get("Set-Cookie", "")
        check("#2 register sets a session cookie", "session=" in set_cookie, set_cookie)
        check("#2 register returns csrf_token", bool(d.get("csrf_token")), str(d)[:200])
        alice.csrf = d.get("csrf_token")
        s, d = alice.req("GET", "/api/auth/me", csrf=False)
        check("#2 /me works right after register (logged in)", s == 200, "%s" % s)
        s, d = bob.register("Bob Friend", "bob@test.local")
        check("#2 register B -> 201", s == 201, "%s" % s)
        bob.csrf = d.get("csrf_token")
        bob_id = (d.get("user") or {}).get("id")
        s, d = bob.req("GET", "/api/auth/me", csrf=False)
        check("#2 /me works for B right after register", s == 200 and d.get("user", {}).get("id") == bob_id, "%s" % s)

        # ---------- #3: session-bound CSRF ----------
        s, d = alice.req("GET", "/api/csrf", csrf=False)
        check("#3 authed /api/csrf -> 200 with session token",
              s == 200 and d.get("csrf_token") == alice.csrf, "%s %s" % (s, d))
        # A's token must NOT work with B's session cookie.
        s, d = bob.req("POST", "/api/posts", {"body": "cross-session csrf"},
                       raw_headers={"X-CSRF-Token": alice.csrf})
        check("#3 other-session CSRF token -> 403", s == 403, "%s %s" % (s, d))
        # Missing CSRF -> 403.
        saved = alice.csrf
        alice.csrf = None
        s, d = alice.req("POST", "/api/posts", {"body": "no csrf"})
        check("#3 missing CSRF -> 403", s == 403, "%s" % s)
        alice.csrf = saved
        # Correct session token works; full register->post->comment flow.
        s, d = alice.req("POST", "/api/posts", {"body": "Hello from runtime fix test"})
        pid = find_id(d)
        check("#3 correct session CSRF token -> post 201", s in (200, 201) and pid, "%s %s" % (s, d))
        s, d = alice.req("POST", "/api/posts/%d/comments" % pid, {"body": "Nice post!"})
        check("#3 comment with session CSRF -> 201", s in (200, 201), "%s %s" % (s, d))
        # Login refreshes the token: a fresh login's token works, the old one dies.
        old_csrf = alice.csrf
        s, d = alice.login("runtime@test.local")
        check("#3 login returns csrf_token", s == 200 and bool(d.get("csrf_token")), "%s" % s)
        check("#3 login rotates the CSRF token", alice.csrf and alice.csrf != old_csrf,
              "old=%s new=%s" % (old_csrf, alice.csrf))
        s, d = alice.req("POST", "/api/posts", {"body": "after relogin"},
                         raw_headers={"X-CSRF-Token": old_csrf})
        check("#3 pre-login CSRF token rejected after re-login", s == 403, "%s" % s)
        s, d = alice.req("POST", "/api/posts", {"body": "after relogin ok"})
        check("#3 new session CSRF token works", s in (200, 201), "%s" % s)

        # ---------- #1: generic bare routes for all 24 modules ----------
        s, d = anon.req("GET", "/api/v2/finance", csrf=False)
        check("#1 unauthenticated bare GET -> 401", s == 401, "%s" % s)
        for slug, create_body, update_body in SLUGS:
            s, d = alice.req("GET", "/api/v2/" + slug, csrf=False)
            check("#1 bare GET /api/v2/%s -> 200" % slug, s == 200, "%s %s" % (s, d))
            s, d = alice.req("POST", "/api/v2/" + slug, create_body)
            rid = find_id(d)
            check("#1 bare POST /api/v2/%s -> 201" % slug,
                  s == 201 and rid, "%s %s" % (s, d))
            if not rid:
                continue
            s, d = alice.req("GET", "/api/v2/%s" % slug, csrf=False)
            check("#1 bare GET /api/v2/%s lists the created item" % slug,
                  s == 200 and any_list_len(d), "%s %s" % (s, d))
            s, d = alice.req("GET", "/api/v2/%s/%d" % (slug, rid), csrf=False)
            check("#1 bare GET /api/v2/%s/%d -> 200" % (slug, rid),
                  s == 200, "%s %s" % (s, d))
            s, d = alice.req("PUT", "/api/v2/%s/%d" % (slug, rid), update_body)
            check("#1 bare PUT /api/v2/%s/%d -> 200" % (slug, rid),
                  s == 200, "%s %s" % (s, d))
            # Ownership: another user must not read/update the item.
            s, d = bob.req("GET", "/api/v2/%s/%d" % (slug, rid), csrf=False)
            check("#1 other user GET /api/v2/%s/%d -> 403/404" % (slug, rid),
                  s in (403, 404), "%s %s" % (s, d))
            s, d = alice.req("DELETE", "/api/v2/%s/%d" % (slug, rid))
            check("#1 bare DELETE /api/v2/%s/%d -> 200" % (slug, rid),
                  s == 200, "%s %s" % (s, d))
        # mail's bare POST is send_mail (needs a recipient) — exercised
        # separately because its create body needs Bob's user id.
        s, d = alice.req("GET", "/api/v2/mail", csrf=False)
        check("#1 bare GET /api/v2/mail -> 200", s == 200, "%s" % s)
        s, d = alice.req("POST", "/api/v2/mail",
                         {"to_user_id": bob_id, "subject": "Runtime fix",
                          "body": "hello from the runtime fix test"})
        mid = find_id(d)
        check("#1 bare POST /api/v2/mail (send) -> 201", s == 201 and mid, "%s %s" % (s, d))
        if mid:
            s, d = alice.req("GET", "/api/v2/mail/%d" % mid, csrf=False)
            check("#1 bare GET /api/v2/mail/<id> -> 200", s == 200, "%s %s" % (s, d))
            s, d = alice.req("PUT", "/api/v2/mail/%d" % mid, {"is_read": True})
            check("#1 bare PUT /api/v2/mail/<id> -> 200", s == 200, "%s %s" % (s, d))
            s, d = bob.req("GET", "/api/v2/mail/%d" % mid, csrf=False)
            check("#1 other user GET /api/v2/mail/<id> -> 403/404", s in (403, 404), "%s" % s)
            s, d = alice.req("DELETE", "/api/v2/mail/%d" % mid)
            check("#1 bare DELETE /api/v2/mail/<id> -> 200 (trash)", s == 200, "%s" % s)
        # Bad create body -> 400; unknown id -> 404; unknown slug -> 404.
        s, d = alice.req("POST", "/api/v2/finance", {"month": "2026-12"})
        check("#1 bare POST with invalid body -> 400", s == 400, "%s %s" % (s, d))
        s, d = alice.req("GET", "/api/v2/finance/999999", csrf=False)
        check("#1 bare GET unknown id -> 404", s == 404, "%s" % s)
        s, d = alice.req("GET", "/api/v2/nope", csrf=False)
        check("#1 bare GET unknown slug -> 404", s == 404, "%s" % s)

        # ---------- #4: calc on natural-language questions ----------
        for msg, expected in [
                ("What is 12 * 8 + 5?", "101"),
                ("Calculate 1250 + 340 please", "1590"),
                ("১২৫০ + ৩৪০ কত?", "1590"),
                ("What is 100 / 4?", "25"),
                ("2.5 * 4 = ?", "10"),
                ("What is 7 * 6?", "42"),
                ("12 * 8", "96")]:
            s, d = ai(alice, msg)
            check("#4 calc %r -> %s" % (msg, expected),
                  s == 200 and d.get("intent") == "calc" and expected in d.get("reply", ""),
                  "%s %s" % (s, d))
        # Fractions / case numbers embedded in other messages must NOT
        # be hijacked as calculations (calc regression found by the
        # module suites: '18/20' attendance and 'GR-999/2026' case no).
        s, d = ai(alice, "attendance Chemistry 18/20")
        check("#4 'attendance Chemistry 18/20' is NOT calc",
              d.get("intent") != "calc"
              and (d.get("preview") or {}).get("kind") == "student_attendance_add",
              "%s %s" % (s, d))
        s, d = ai(alice, "add a court case GR-999/2026 at Dhaka Court hearing on 2027-03-01")
        check("#4 'GR-999/2026' case is NOT calc",
              d.get("intent") != "calc"
              and (d.get("preview") or {}).get("kind") == "govt_case_create",
              "%s %s" % (s, d))
        s, d = ai(alice, "out of office 2026-12-24 to 2026-12-26")
        check("#4 'out of office 2026-12-24' is NOT calc (dates are not sums)",
              d.get("intent") != "calc", "%s %s" % (s, d))

        # ---------- #7: expense titles ----------
        # (The API returns a preview {kind, summary, token} — the payload
        # itself stays server-side — so assert on the reply/summary text.)
        s, d = ai(alice, "I spent 500 taka on books")
        check("#7 expense 'I spent 500 taka on books' -> title 'books'",
              d.get("intent") == "expense_add"
              and "books — 500.00" in d.get("reply", ""), "%s %s" % (s, d))
        s, d = ai(alice, "Spent 1200 taka for medicine")
        check("#7 expense 'Spent 1200 taka for medicine' -> title 'medicine'",
              "medicine — 1200.00" in d.get("reply", ""), "%s %s" % (s, d))
        s, d = ai(alice, "আজ ৫০০ টাকা খাবারে খরচ")
        check("#7 expense BN 'আজ ৫০০ টাকা খাবারে খরচ' -> title 'খাবারে'",
              "খাবারে — 500.00" in d.get("reply", ""), "%s %s" % (s, d))

        # ---------- #8: reminder titles + hour-only times ----------
        # "Today" is Asia/Dhaka time, as the AI engine computes it.
        from datetime import timezone as _tz
        _dhaka_today = datetime.now(_tz(timedelta(hours=6))).date()
        today = _dhaka_today.isoformat()
        tomorrow = (_dhaka_today + timedelta(days=1)).isoformat()
        for msg, title, due in [
                ("remind me to call mom at 6pm", "call mom", today + " 18:00"),
                ("remind me to call mom tomorrow at 9am", "call mom", tomorrow + " 09:00"),
                ("remind me to submit assignment tomorrow at 9:30am",
                 "submit assignment", tomorrow + " 09:30"),
                ("remind me at 5pm to drink water", "drink water", today + " 17:00"),
                ("আমাকে কাল সকাল ৯টায় মনে করিয়ে দাও বই কিনতে",
                 "বই কিনতে", tomorrow + " 09:00"),
                ("আমাকে বিকেল ৫টায় মনে করিয়ে দাও হাঁটতে যেতে",
                 "হাঁটতে যেতে", today + " 17:00")]:
            s, d = ai(alice, msg)
            pv = (d.get("preview") or {})
            check("#8 reminder %r -> title %r due %s" % (msg, title, due),
                  d.get("intent") == "reminder_create"
                  and title in d.get("reply", "")
                  and due in d.get("reply", ""), "%s %s" % (s, d))

        # ---------- #10: due_at / run_at formats ----------
        for due_at in ("2030-01-01", "2030-01-01 09:00", "2030-01-01 09:00:30"):
            s, d = alice.req("POST", "/api/reminders",
                             {"title": "fmt " + due_at, "due_at": due_at})
            check("#10 reminder due_at %r -> 201" % due_at, s == 201, "%s %s" % (s, d))
        s, d = alice.req("POST", "/api/reminders",
                         {"title": "bad", "due_at": "01/01/2030"})
        check("#10 reminder due_at bad format -> 400", s == 400, "%s" % s)
        job_ids = []
        for run_at, stored in (("2030-06-01", "2030-06-01 00:00:00"),
                               ("2030-06-01 09:00", "2030-06-01 09:00:00"),
                               ("2030-06-01 09:00:30", "2030-06-01 09:00:30")):
            s, d = alice.req("POST", "/api/scheduler/jobs",
                             {"kind": "student_assignment_deadline", "run_at": run_at,
                              "repeat": "once",
                              "payload": {"title": "fmt", "due_date": "2030-06-20"}})
            check("#10 scheduler run_at %r -> 201, stored as %r" % (run_at, stored),
                  s == 201 and (d.get("job") or {}).get("run_at") == stored,
                  "%s %s" % (s, d))
            if s == 201:
                job_ids.append((d.get("job") or {}).get("id"))

        # ---------- #11: scheduler kind whitelist ----------
        s, d = alice.req("POST", "/api/scheduler/jobs",
                         {"kind": "totally_made_up_kind", "run_at": "2030-06-01 09:00:00",
                          "repeat": "once", "payload": {}})
        check("#11 unknown scheduler kind -> 400", s == 400, "%s %s" % (s, d))
        s, d = alice.req("POST", "/api/scheduler/jobs",
                         {"kind": "student_assignment_deadline",
                          "run_at": "2030-06-01 09:00:00", "repeat": "once",
                          "payload": {"title": "ok", "due_date": "2030-06-20"}})
        check("#11 known scheduler kind -> 201", s == 201, "%s %s" % (s, d))
        if s == 201:
            job_ids.append((d.get("job") or {}).get("id"))
        for jid in job_ids:
            alice.req("DELETE", "/api/scheduler/jobs/%d" % jid)

        # ---------- #5: weather on natural-language English ----------
        # Deterministic proof first: mocked geocode + forecast, so the
        # test does not depend on Open-Meteo's rate limit (it 429'd once
        # during this sweep). The question-word stripping is the fix
        # under test: 'What is the weather in Dhaka?' must reach the
        # geocoder as 'Dhaka', not 'What is the ... Dhaka'.
        sys.path.insert(0, TMP)
        import ai_engine as _ae
        _seen_queries = []
        _real_nominatim = _ae.nominatim_search
        _real_http = _ae._http_json

        def _fake_nominatim(query, limit=1):
            _seen_queries.append(query)
            return [{"lat": 23.81, "lon": 90.41, "display_name": "Dhaka, Bangladesh"}]

        def _fake_http(url, timeout=6):
            return {"current": {"temperature_2m": 25.0, "relative_humidity_2m": 70,
                                "weather_code": 0, "wind_speed_10m": 5.0},
                    "daily": {"temperature_2m_max": [30.0], "temperature_2m_min": [20.0],
                              "precipitation_probability_max": [10]}}
        _ae.nominatim_search = _fake_nominatim
        _ae._http_json = _fake_http
        try:
            res = _ae.handle_weather("What is the weather in Dhaka?", "en")
            check("#5 mocked weather: geocoder asked for Dhaka (not 'What is the')",
                  _seen_queries and _seen_queries[0].startswith("Dhaka"),
                  str(_seen_queries))
            check("#5 mocked weather: reply has Dhaka + temperature",
                  res.get("intent") == "weather" and "Dhaka" in res.get("reply", "")
                  and "25.0" in res.get("reply", ""), str(res)[:200])
            res = _ae.handle_weather("ঢাকার আবহাওয়া কেমন?", "bn")
            check("#5 mocked weather BN 'ঢাকার আবহাওয়া কেমন?' -> Dhaka",
                  _seen_queries and "ঢাকা" in _seen_queries[-1]
                  and ("ঢাকা" in res.get("reply", "") or "Dhaka" in res.get("reply", "")),
                  str(_seen_queries[-1:]))
        finally:
            _ae.nominatim_search = _real_nominatim
            _ae._http_json = _real_http
        # Live smoke check (retried: Open-Meteo rate-limits this machine
        # with occasional 429s — one call succeeds, then several 429 —
        # which the engine reports as offline; space attempts out so a
        # later one lands outside the rate-limit window).
        live_ok, live_last = False, None
        for _attempt in range(5):
            s, d = ai(alice, "What is the weather in Dhaka?")
            live_last = (s, d)
            if (s == 200 and d.get("intent") == "weather"
                    and ("Dhaka" in d.get("reply", "") or "ঢাকা" in d.get("reply", ""))
                    and "couldn't find the place" not in d.get("reply", "")):
                live_ok = True
                break
            time.sleep(15)
        check("#5 live weather 'What is the weather in Dhaka?' -> weather intent, Dhaka found",
              live_ok, "%s %s" % live_last)

        # ---------- #6/#9: wiki fixes still work ----------
        s, d = ai(alice, "বঙ্গবন্ধু শেখ মুজিবুর রহমানের জীবনী দাও")
        check("#6 wiki Shuvro's question -> biography, NOT offline",
              s == 200 and d.get("intent") == "wiki"
              and "শেখ মুজিবুর রহমান" in d.get("reply", "")
              and "ইন্টারনেটে সংযোগ" not in d.get("reply", ""),
              "%s %s" % (s, d.get("reply", "")[:200]))
        s, d = ai(alice, "asdfqwerzxc সম্পর্কে বলো")
        # 1000Q fix126 post-pass: the multi-row keyboard-mash gate
        # (G19 extension) now catches 'asdfqwerzxc' (asdf+qwer+zxc)
        # BEFORE wiki — the old expectation (intent wiki + 'পেলাম না')
        # took 24.6 s through wiki + Wikidata + DuckDuckGo and tripped
        # this file's 15 s client timeout twice. The gate reply is the
        # same honest outcome, instantly: random keyboard characters,
        # never offline, nothing invented. The wiki not-found reply
        # itself is unchanged for non-mash topics (audit D151 pre-gate
        # verified it live: 'পেলাম না', sources listed).
        check("#6 wiki nonsense topic -> gate catches mash, NOT offline",
              s == 200 and d.get("intent") == "unknown"
              and "এলোমেলো অক্ষর" in d.get("reply", "")
              and "ইন্টারনেটে সংযোগ" not in d.get("reply", ""),
              "%s %s" % (s, d.get("reply", "")[:200]))
        sys.path.insert(0, TMP)
        import ai_engine
        cleaned = ai_engine._clean_extract(
            "আলবার্ট আইনস্টাইন ) জার্মানিতে জন্মগ্রহণ করেন।")
        check("#9 _clean_extract drops stray ')' residue",
              cleaned.startswith("আলবার্ট আইনস্টাইন"), repr(cleaned))
        check("#9 _clean_extract keeps balanced brackets",
              "(১৭ মার্চ ১৯২০" in ai_engine._clean_extract(
                  "জন্ম (১৭ মার্চ ১৯২০ – ১৫ আগস্ট ১৯৭৫) ঢাকায়।"),
              "balanced-paren case")

        # ---------- #12: video Range 416 ----------
        mp4 = b"\x00\x00\x00\x18ftypisom\x00\x00\x00\x00" + b"\x00" * 984
        assert len(mp4) == 1000
        boundary = "----runtimefix1234"
        body = (("--" + boundary + "\r\n"
                 'Content-Disposition: form-data; name="file"; filename="t.mp4"\r\n'
                 "Content-Type: video/mp4\r\n\r\n").encode()
                + mp4 + ("\r\n--" + boundary + "--\r\n").encode())
        req = urllib.request.Request(
            BASE + "/api/videos", data=body, method="POST",
            headers={"Content-Type": "multipart/form-data; boundary=" + boundary,
                     "X-CSRF-Token": alice.csrf})
        try:
            with alice.opener.open(req, timeout=15) as resp:
                vs, vd = resp.status, json.loads(resp.read().decode("utf-8") or "{}")
        except urllib.error.HTTPError as e:
            vs, vd = e.code, json.loads(e.read().decode("utf-8") or "{}")
        vid = find_id(vd)
        check("#12 video upload -> 201", vs == 201 and vid, "%s %s" % (vs, vd))

        def raw_get(path, headers=None):
            r = urllib.request.Request(BASE + path, headers=headers or {}, method="GET")
            try:
                with alice.opener.open(r, timeout=15) as resp:
                    return resp.status, dict(resp.headers), resp.read()
            except urllib.error.HTTPError as e:
                return e.code, dict(e.headers), e.read()

        if vid:
            s, h, b = raw_get("/api/videos/%d/file" % vid, {"Range": "bytes=999999-"})
            check("#12 out-of-range Range -> 416 + Content-Range bytes */1000",
                  s == 416 and h.get("Content-Range") == "bytes */1000",
                  "%s %s" % (s, h))
            s, h, b = raw_get("/api/videos/%d/file" % vid, {"Range": "bytes=1000-2000"})
            check("#12 Range starting at EOF -> 416", s == 416, "%s" % s)
            s, h, b = raw_get("/api/videos/%d/file" % vid, {"Range": "bytes=0-99"})
            check("#12 valid Range still -> 206, 100 bytes",
                  s == 206 and len(b) == 100
                  and h.get("Content-Range") == "bytes 0-99/1000",
                  "%s %s len=%d" % (s, h, len(b)))
            s, h, b = raw_get("/api/videos/%d/file" % vid, {"Range": "bytes=-100"})
            check("#12 suffix Range bytes=-100 -> 206, 100 bytes",
                  s == 206 and len(b) == 100
                  and h.get("Content-Range") == "bytes 900-999/1000",
                  "%s %s len=%d" % (s, h, len(b)))
            s, h, b = raw_get("/api/videos/%d/file" % vid)
            check("#12 no Range -> 200, full file", s == 200 and len(b) == 1000,
                  "%s len=%d" % (s, len(b)))

        # ---------- server log must be traceback-free ----------
        errf.flush()
        time.sleep(0.5)
        log = open(os.path.join(TMP, "server.err")).read()
        check("server log has no Traceback", "Traceback" not in log, log[-500:])
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()
        errf.close()
    print("PASS %d/%d" % (PASSED, TOTAL))
    return 0 if PASSED == TOTAL else 1


if __name__ == "__main__":
    sys.exit(main())
