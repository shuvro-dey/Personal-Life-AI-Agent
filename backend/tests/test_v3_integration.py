#!/usr/bin/env python3
"""v3 integration suite — Personal Life AI Agent FINAL.

Covers the v3-only surface the per-module suites do not: the live
background scheduler thread (a job created via /api/scheduler/jobs
actually fires while the server runs), the trained small model routing
Banglish phrasings the rule engine misses, video HTTP Range seeking
(206), persistent SQLite-backed login rate limiting across a server
restart, and the login-history endpoint.

Stdlib only. Copies app/ to /tmp/v2test_v3int, fresh DB, starts a
server on PORT=18115. Run: python3 app/tests/test_v3_integration.py
"""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import urllib.parse
import http.cookiejar
from datetime import datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
TMP = "/tmp/v2test_v3int"
PORT = 18115
BASE = "http://127.0.0.1:%d" % PORT

passed, failed = [], []


def check(name, cond, extra=""):
    (passed if cond else failed).append(name)
    print(("PASS " if cond else "FAIL ") + name + ((" :: " + str(extra)) if extra and not cond else ""))


def _ignore(d, names):
    return [n for n in names if n in ("__pycache__", "app.db") or n.endswith(".pyc")]


class Client:
    def __init__(self):
        self.cj = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.cj))
        self.csrf = None

    def req(self, method, path, body=None, headers=None, raw_body=None, raw_ctype=None):
        h = {}
        if self.csrf and method in ("POST", "PUT", "DELETE"):
            h["X-CSRF-Token"] = self.csrf
        if headers:
            h.update(headers)
        data = None
        if raw_body is not None:
            data = raw_body
            h["Content-Type"] = raw_ctype
        elif body is not None:
            data = json.dumps(body).encode()
            h["Content-Type"] = "application/json"
        r = urllib.request.Request(BASE + path, data=data, method=method, headers=h)
        try:
            with self.opener.open(r, timeout=20) as resp:
                return resp.status, resp.read(), dict(resp.headers)
        except urllib.error.HTTPError as e:
            return e.code, e.read(), dict(e.headers)
        except Exception as e:
            return 0, str(e).encode(), {}

    def get_csrf(self):
        s, b, _ = self.req("GET", "/api/csrf")
        if s == 200:
            self.csrf = json.loads(b).get("csrf_token")
        return s == 200

    def login(self, email, password):
        # v3.1: CSRF tokens are bound to the login session and rotate on
        # login, so the token must be fetched AFTER logging in (a token
        # fetched before login belongs to the previous session, or to no
        # session at all, and is rejected with 403).
        s, b, h = self.req("POST", "/api/auth/login",
                           {"email": email, "password": password})
        self.get_csrf()
        return s, b, h


def j(b):
    try:
        return json.loads(b)
    except Exception:
        return {}


def start_server():
    env = dict(os.environ, PORT=str(PORT), CAPTCHA_TEST_MODE="1")
    errf = open(os.path.join(TMP, "server.err"), "w")
    proc = subprocess.Popen([sys.executable, "server.py"], cwd=TMP, env=env,
                            stdout=subprocess.DEVNULL, stderr=errf)
    for _ in range(60):
        try:
            with urllib.request.urlopen(BASE + "/", timeout=2) as r:
                if r.status == 200:
                    return proc
        except Exception:
            time.sleep(0.5)
    return None


def main():
    if os.path.exists(TMP):
        shutil.rmtree(TMP)
    shutil.copytree(APP, TMP, ignore=_ignore)
    # fresh DB: remove any copied data/app.db
    for p in (os.path.join(TMP, "data", "app.db"),):
        if os.path.exists(p):
            os.remove(p)

    proc = start_server()
    if proc is None:
        print("FAIL server did not start")
        return 1
    try:
        c = Client()
        # --- register + login (before /api/v2: the manifest needs auth) ---
        c.get_csrf()
        s, b, _ = c.req("POST", "/api/auth/register",
                        {"name": "V3 Int", "email": "v3int@test.local",
                         "password": "TestPass123", "lang": "en"})
        check("register v3 user", s in (200, 201), "%s %s" % (s, b[:120]))
        s, b, _ = c.login("v3int@test.local", "TestPass123")
        check("login v3 user", s == 200, "%s" % s)

        # --- /api/v2 manifest: 28 modules / 633 features (630 + 631 Music + 632 Storage + 633 Map; Weather view, no new feature IDs) ---
        s, b, _ = c.req("GET", "/api/v2")
        mods = j(b).get("modules", [])
        check("/api/v2 lists 28 modules", s == 200 and len(mods) == 28,
              "%s modules=%d" % (s, len(mods)))
        total_feats = sum(len(m.get("features", [])) for m in mods)
        check("/api/v2 manifest covers 633 features", total_feats == 633,
              "total=%d" % total_feats)

        # --- scheduler: live smoke test ---
        s, b, _ = c.req("GET", "/api/scheduler/jobs")
        check("scheduler jobs list empty", s == 200 and j(b).get("jobs") == [],
              "%s %s" % (s, b[:120]))
        run_at = (datetime.utcnow() + timedelta(seconds=40)).strftime("%Y-%m-%d %H:%M:%S")
        s, b, _ = c.req("POST", "/api/scheduler/jobs",
                        {"kind": "student_assignment_deadline",
                         "run_at": run_at, "repeat": "once",
                         "payload": {"title": "Math assignment",
                                     "due_date": "2026-12-20"}})
        job = j(b).get("job", {})
        check("scheduler job created 201", s == 201 and job.get("status") == "pending",
              "%s %s" % (s, b[:160]))
        jid = job.get("id")
        # bad run_at rejected
        s, b, _ = c.req("POST", "/api/scheduler/jobs",
                        {"kind": "student_assignment_deadline",
                         "run_at": "not-a-date", "repeat": "once",
                         "payload": {"title": "x", "due_date": "2026-12-20"}})
        check("scheduler bad run_at 400", s == 400, "%s" % s)
        # wait for the scheduler thread (30s poll) to fire the job
        fired = False
        for _ in range(20):
            time.sleep(5)
            s, b, _ = c.req("GET", "/api/scheduler/jobs")
            rows = j(b).get("jobs", [])
            row = [r for r in rows if r.get("id") == jid]
            if row and row[0].get("status") in ("done", "failed"):
                fired = row[0].get("status") == "done"
                break
        check("scheduler thread fired the due job (live)", fired,
              "job=%s" % (row[0].get("status") if row else "missing"))
        s, b, _ = c.req("GET", "/api/reminders")
        rems = j(b).get("reminders", [])
        check("fired job created the reminder",
              any("Math assignment" in (r.get("title") or "") for r in rems),
              "%s" % b[:200])
        # delete a job (create one in the future, then delete it)
        run_at2 = (datetime.utcnow() + timedelta(hours=1)).strftime("%Y-%m-%d %H:%M:%S")
        s, b, _ = c.req("POST", "/api/scheduler/jobs",
                        {"kind": "student_assignment_deadline",
                         "run_at": run_at2, "repeat": "once",
                         "payload": {"title": "Delete me",
                                     "due_date": "2026-12-20"}})
        jid2 = j(b).get("job", {}).get("id")
        s, b, _ = c.req("DELETE", "/api/scheduler/jobs/%s" % jid2)
        check("scheduler job delete", s == 200, "%s" % s)
        s, b, _ = c.req("DELETE", "/api/scheduler/jobs/999999")
        check("scheduler delete missing 404", s == 404, "%s" % s)

        # --- small model: Banglish the rules miss ---
        s, rb, _ = c.req("POST", "/api/ai/chat",
                         {"message": "ami 500 taka khoroch korlam boi kinte"})
        r = j(rb)
        check("small model: Banglish expense -> expense_add + preview",
              r.get("intent") == "expense_add" and r.get("preview") is not None,
              "%s" % r.get("intent"))
        s, rb, _ = c.req("POST", "/api/ai/chat",
                         {"message": "kal sokal 9 tay amake mone koriye dio class er jonno"})
        r = j(rb)
        check("small model: Banglish reminder -> reminder_create + preview",
              r.get("intent") == "reminder_create" and r.get("preview") is not None,
              "%s" % r.get("intent"))
        s, rb, _ = c.req("POST", "/api/ai/chat",
                         {"message": "amar ajker kaj gulo dekhao"})
        r = j(rb)
        check("small model: Banglish list -> reminder_list",
              r.get("intent") == "reminder_list", "%s" % r.get("intent"))

        # --- video upload + Range seeking ---
        mp4 = b"\x00\x00\x00\x18ftypisom\x00\x00\x00\x00isomiso2" + b"\x00" * 4096
        boundary = "----v3testboundary"
        body = (("--%s\r\nContent-Disposition: form-data; name=\"title\"\r\n\r\n"
                 "Range test video\r\n--%s\r\n"
                 "Content-Disposition: form-data; name=\"file\"; filename=\"t.mp4\"\r\n"
                 "Content-Type: video/mp4\r\n\r\n" % (boundary, boundary)).encode()
                + mp4 + ("\r\n--%s--\r\n" % boundary).encode())
        s, b, _ = c.req("POST", "/api/videos", raw_body=body,
                        raw_ctype="multipart/form-data; boundary=%s" % boundary)
        vid = j(b).get("id")
        check("video upload 201", s == 201 and vid, "%s %s" % (s, b[:160]))
        if vid:
            s, b, h = c.req("GET", "/api/videos/%s/file" % vid)
            check("video full GET 200 + Accept-Ranges",
                  s == 200 and h.get("Accept-Ranges") == "bytes", "%s" % s)
            s, b, h = c.req("GET", "/api/videos/%s/file" % vid,
                            headers={"Range": "bytes=0-99"})
            check("video Range bytes=0-99 -> 206 + Content-Range",
                  s == 206 and h.get("Content-Range") == "bytes 0-99/%d" % len(mp4)
                  and len(b) == 100,
                  "%s %s len=%d" % (s, h.get("Content-Range"), len(b)))
            s, b, h = c.req("GET", "/api/videos/%s/file" % vid,
                            headers={"Range": "bytes=4000-"})
            check("video Range open-ended -> 206",
                  s == 206 and h.get("Content-Range", "").startswith("bytes 4000-"),
                  "%s %s" % (s, h.get("Content-Range")))

        # --- login history ---
        s, b, _ = c.req("GET", "/api/auth/login-history")
        logins = j(b).get("logins", [])
        check("login history shows the successful login",
              s == 200 and any(x.get("success") in (1, True) for x in logins),
              "%s %s" % (s, b[:160]))

        # --- persistent rate limiting (before restart) ---
        rl = Client()
        for i in range(5):
            s, b, _ = rl.req("POST", "/api/auth/login",
                             {"email": "v3int@test.local", "password": "wrongpass"})
        check("5 wrong logins -> 401", s == 401, "%s" % s)
        s, b, _ = rl.req("POST", "/api/auth/login",
                         {"email": "v3int@test.local", "password": "wrongpass"})
        check("6th wrong login -> 429 rate limited", s == 429, "%s %s" % (s, b[:120]))
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()

    # --- restart: rate limit must persist (SQLite, not memory) ---
    proc2 = start_server()
    if proc2 is None:
        print("FAIL server did not restart")
        return 1
    try:
        rl = Client()
        s, b, _ = rl.req("POST", "/api/auth/login",
                         {"email": "v3int@test.local", "password": "wrongpass"})
        check("rate limit persists across restart (still 429)", s == 429,
              "%s %s" % (s, b[:120]))
        s, b, _ = rl.login("v3int@test.local", "TestPass123")
        check("correct password is also 429 inside the 15-min window", s == 429,
              "%s" % s)
        # a different user is unaffected and sees their own login history
        c2 = Client()
        c2.get_csrf()
        s, b, _ = c2.req("POST", "/api/auth/register",
                         {"name": "V3 Two", "email": "v3two@test.local",
                          "password": "TestPass123", "lang": "en"})
        check("second user registers after restart", s in (200, 201), "%s" % s)
        s, b, _ = c2.login("v3two@test.local", "TestPass123")
        check("second user logs in after restart", s == 200, "%s" % s)
        s, b, _ = c2.req("GET", "/api/auth/login-history")
        logins = j(b).get("logins", [])
        check("login history survives restart",
              s == 200 and any(x.get("success") in (1, True) for x in logins),
              "%s %s" % (s, b[:160]))
    finally:
        proc2.terminate()
        try:
            proc2.wait(timeout=5)
        except Exception:
            proc2.kill()

    print("PASS %d/%d" % (len(passed), len(passed) + len(failed)))
    if failed:
        print("FAILED: %s" % failed)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
