"""Scheduler stress test (v3.1 runtime-fix sweep).

Reproduces the fresh-install run-1 silent server death, which happened
in the scheduler-fire window: creates MANY due jobs at once (mixed
kinds, incl. scheduled post, reminder, digest, bill reminder), lets
the 30s poll fire them repeatedly over several minutes, and runs
concurrent API traffic at the same time.

Pass criteria:
  - the server stays alive (home 200 throughout, no process exit)
  - every due job fires exactly once (no duplicates, no stuck pending)
  - the server log shows no Traceback
  - concurrent API traffic keeps succeeding (no 5xx storm)

Usage: python3 tests/stress_scheduler.py [minutes=4]
Stdlib only. Prints a summary, exits non-zero on any failure.
"""
import http.cookiejar
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

APP = os.path.expanduser("~/workspace/goals/personal-life-ai-assistant-social-media-app/app")
TMP = "/tmp/v2test_scheduler_stress"
PORT = 18798
BASE = "http://127.0.0.1:%d" % PORT
MINUTES = float(sys.argv[1]) if len(sys.argv) > 1 else 4.0

FAILURES = []


def note(ok, msg):
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        FAILURES.append(msg)


class Client:
    def __init__(self):
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.jar))
        self.csrf = None

    def req(self, method, path, body=None, headers=None):
        url = BASE + path
        data = None
        hdrs = dict(headers or {})
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            hdrs["Content-Type"] = "application/json"
        if method in ("POST", "PUT", "DELETE") and self.csrf:
            hdrs["X-CSRF-Token"] = self.csrf
        r = urllib.request.Request(url, data=data, headers=hdrs, method=method)
        try:
            with self.opener.open(r, timeout=15) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8") or "{}")
        except urllib.error.HTTPError as e:
            try:
                return e.code, json.loads(e.read().decode("utf-8") or "{}")
            except Exception:
                return e.code, {}

    def login(self, email, pw="password123"):
        s, d = self.req("POST", "/api/auth/login", {"email": email, "password": pw})
        if s == 200:
            self.csrf = d.get("csrf_token")
            if not self.csrf:
                s2, d2 = self.req("GET", "/api/csrf")
                self.csrf = d2.get("csrf_token")
        return s, d


def find_id(d):
    if not isinstance(d, dict):
        return None
    if isinstance(d.get("id"), int):
        return d["id"]
    for v in d.values():
        if isinstance(v, dict) and isinstance(v.get("id"), int):
            return v["id"]
    return None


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
        # wait for the server (startup is slow: module table creation)
        up = False
        for _ in range(120):
            try:
                with urllib.request.urlopen(BASE + "/", timeout=3) as r:
                    if r.status == 200:
                        up = True
                        break
            except Exception:
                time.sleep(1)
        note(up, "server started")
        if not up:
            return 1
        c = Client()
        s, d = c.req("POST", "/api/auth/register",
                     {"name": "Stress", "email": "stress@test.local", "password": "password123"})
        note(s == 201 and d.get("csrf_token"), "register (logs in) -> %s" % s)
        c.csrf = d.get("csrf_token")
        uid = (d.get("user") or {}).get("id")

        # ---- prerequisites for row-backed scheduled kinds ----
        def create(path, body):
            s, d = c.req("POST", path, body)
            assert s == 201, (path, s, d)
            return find_id(d)

        bill_id = create("/api/v2/finance/bills",
                         {"title": "Electricity bill", "amount": 1500,
                          "due_date": "2030-01-01", "method": "bkash"})
        loan_id = create("/api/v2/finance/loans",
                         {"title": "Bike loan", "lender": "Bank", "total_amount": 120000,
                          "monthly_emi": 10000, "next_due": "2030-06-15"})
        sub_id = create("/api/v2/finance/subscriptions",
                        {"name": "Mobile data", "cost": 500, "cycle": "monthly",
                         "renewal_date": "2030-01-05"})
        med_id = create("/api/v2/health/medicines",
                        {"name": "Napa", "dose": "500mg", "times_per_day": 1})
        rule_id = create("/api/v2/automation",
                         {"name": "Morning", "trigger": "daily", "time_of_day": "07:00",
                          "action": "tasks_summary"})
        abill_id = create("/api/v2/automation/bills",
                          {"name": "Internet", "amount": 800, "due_day": 1, "method": "bkash"})
        doc_id = create("/api/v2/mail/docs",
                        {"doc_type": "passport", "doc_name": "My Passport",
                         "expiry_date": "2027-06-01"})
        exam_id = create("/api/v2/student/exams",
                         {"title": "Physics Final", "subject": "Physics",
                          "exam_date": "2026-12-20"})
        sched_post_id = create("/api/v2/content/scheduled",
                               {"body": "Stress scheduled hello", "audience": "public",
                                "scheduled_for": (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d 09:00")})
        print("prerequisites: bill=%s loan=%s sub=%s med=%s rule=%s abill=%s doc=%s exam=%s post=%s"
              % (bill_id, loan_id, sub_id, med_id, rule_id, abill_id, doc_id, exam_id, sched_post_id))

        # ---- 24 due jobs, mixed kinds, all due ~5s ago ----
        run_at = (datetime.now(timezone.utc) - timedelta(seconds=5)).strftime("%Y-%m-%d %H:%M:%S")
        jobs = [
            ("student_assignment_deadline", {"title": "Math assignment", "due_date": "2026-12-20"}),
            ("student_assignment_deadline", {"title": "Physics assignment", "due_date": "2026-12-21"}),
            ("student_exam_countdown", {"exam_id": exam_id}),
            ("daily_digest", {"text": "Stress digest"}),
            ("birthday_alert", {"friend_name": "Rahim", "occasion": "birthday", "occ_date": "2026-12-01"}),
            ("birthday_alert", {"friend_name": "Karim", "occasion": "birthday", "occ_date": "2026-12-01"}),
            ("family_event_reminder", {"title": "Family dinner", "event_date": "2026-12-05"}),
            ("career_job_deadline", {"role": "Developer", "company": "ABC", "deadline": "2026-12-10"}),
            ("career_meeting_reminder", {"title": "Interview", "meeting_date": "2026-12-02", "start_time": "10:00"}),
            ("docs_meeting_reminder", {"title": "Docs sync", "meeting_date": "2026-12-02", "start_time": "11:00"}),
            ("admission_deadline_alert", {"label": "DU application", "due_date": "2026-12-15"}),
            ("post_publish", {"scheduled_post_id": sched_post_id}),
            ("finance_bill_due", {"bill_id": bill_id}),
            ("finance_loan_due", {"loan_id": loan_id}),
            ("finance_subscription_renewal", {"subscription_id": sub_id}),
            ("health_medicine_reminder", {"medicine_id": med_id}),
            ("automation_rule_run", {"rule_id": rule_id}),
            ("automation_bill_reminder", {"bill_id": abill_id}),
            ("doc_expiry_reminder", {"doc_id": doc_id, "days_before": 30}),
            ("student_assignment_deadline", {"title": "English essay", "due_date": "2026-12-22"}),
            ("daily_digest", {}),
            ("family_event_reminder", {"title": "Eid gathering", "event_date": "2026-12-06"}),
            ("career_job_deadline", {"role": "Designer", "company": "XYZ", "deadline": "2026-12-11"}),
            ("admission_deadline_alert", {"label": "BUET form", "due_date": "2026-12-18"}),
        ]
        job_ids = []
        for kind, payload in jobs:
            s, d = c.req("POST", "/api/scheduler/jobs",
                         {"kind": kind, "run_at": run_at, "repeat": "once", "payload": payload})
            assert s == 201, (kind, s, d)
            job_ids.append((d["job"]["id"], kind))
        print("created %d due jobs" % len(job_ids))

        # ---- concurrent traffic while the scheduler fires ----
        stop = threading.Event()
        stats = {"home_ok": 0, "home_fail": 0, "api_ok": 0, "api_fail": 0, "errors": []}

        def hammer():
            cc = Client()
            cc.login("stress@test.local")
            n = 0
            while not stop.is_set():
                n += 1
                try:
                    with urllib.request.urlopen(BASE + "/", timeout=10) as r:
                        if r.status == 200:
                            stats["home_ok"] += 1
                        else:
                            stats["home_fail"] += 1
                except Exception as e:
                    stats["home_fail"] += 1
                    stats["errors"].append("home: %r" % e)
                s, _d = cc.req("GET", "/api/feed")
                if s == 200:
                    stats["api_ok"] += 1
                else:
                    stats["api_fail"] += 1
                    stats["errors"].append("feed: %s" % s)
                if n % 3 == 0:
                    s, _d = cc.req("POST", "/api/posts", {"body": "stress post %d" % n})
                    if s in (200, 201):
                        stats["api_ok"] += 1
                    else:
                        stats["api_fail"] += 1
                        stats["errors"].append("post: %s" % s)
                time.sleep(0.5)

        threads = [threading.Thread(target=hammer, daemon=True) for _ in range(3)]
        for t in threads:
            t.start()

        # ---- observe for MINUTES: poll jobs + liveness ----
        deadline = time.time() + MINUTES * 60
        last_statuses = {}
        while time.time() < deadline:
            if proc.poll() is not None:
                note(False, "server process EXITED during stress (rc=%s)" % proc.returncode)
                break
            s, d = c.req("GET", "/api/scheduler/jobs")
            if s == 200:
                for j in d.get("jobs", []):
                    last_statuses[j["id"]] = j["status"]
            time.sleep(5)
        stop.set()
        for t in threads:
            t.join(timeout=10)

        alive = proc.poll() is None
        note(alive, "server still alive after %.1f min of firing + traffic" % MINUTES)
        print("traffic: home ok=%d fail=%d | api ok=%d fail=%d | errors=%s"
              % (stats["home_ok"], stats["home_fail"], stats["api_ok"],
                 stats["api_fail"], stats["errors"][:5]))
        note(stats["home_fail"] == 0, "home 200 throughout (0 failures)")
        note(stats["api_fail"] == 0, "concurrent API traffic: 0 failures")

        s, d = c.req("GET", "/api/scheduler/jobs")
        rows = {j["id"]: j for j in d.get("jobs", [])} if s == 200 else {}
        done = [jid for jid, _k in job_ids if rows.get(jid, {}).get("status") == "done"]
        failed = [(jid, k, rows.get(jid, {}).get("last_result"))
                  for jid, k in job_ids if rows.get(jid, {}).get("status") == "failed"]
        pending = [(jid, k) for jid, k in job_ids
                   if rows.get(jid, {}).get("status") in ("pending", "running")]
        print("jobs: %d created, %d done, %d failed, %d stuck pending/running"
              % (len(job_ids), len(done), len(failed), len(pending)))
        for jid, k, res in failed:
            print("  FAILED job %s %s: %s" % (jid, k, res))
        note(len(done) == len(job_ids) and not pending,
             "all %d due jobs fired exactly once (done, none stuck)" % len(job_ids))

        # Exactly-once: each job must have exactly one scheduler_run audit row.
        # Read the DB directly: GET /api/audit is capped at 100 rows and
        # the per-job handler audits could push scheduler_run rows out.
        import sqlite3
        con = sqlite3.connect(os.path.join(TMP, "data", "app.db"), timeout=10)
        con.row_factory = sqlite3.Row
        runs = con.execute(
            "SELECT detail FROM audit_log WHERE action='scheduler_run'"
            " ORDER BY id").fetchall()
        con.close()
        from collections import Counter
        kinds = Counter()
        for a in runs:
            detail = a["detail"] or ""
            kinds[detail.split(" -> ")[0].replace("scheduled ", "")] += 1
        # NOTE: repeated kinds are expected (3x assignment_deadline etc.);
        # exactly-once is judged per job id via the jobs table above, and
        # by the reminder counts below. Audit rows per kind are informational.
        print("scheduler_run audit rows: %d (per kind: %s)" % (len(runs), dict(kinds)))
        note(len(runs) == len(job_ids), "audit has exactly one scheduler_run row per fired job")

        # Reminder-creating jobs must not duplicate reminders.
        s, d = c.req("GET", "/api/reminders")
        rems = d.get("reminders", []) if s == 200 else []
        titles = Counter(r["title"] for r in rems)
        dup_titles = {t: n for t, n in titles.items() if n > 1}
        print("reminders created: %d, duplicate titles: %s" % (len(rems), dup_titles))
        note(not dup_titles, "no duplicate reminders from double-firing")

        errf.flush()
        time.sleep(0.3)
        log = open(os.path.join(TMP, "server.err")).read()
        note("Traceback" not in log, "server log has no Traceback")
        if "Traceback" in log:
            print(log[-2000:])
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except Exception:
                proc.kill()
        errf.close()
    print("FAILURES: %d" % len(FAILURES))
    for f in FAILURES:
        print(" - " + f)
    return 0 if not FAILURES else 1


if __name__ == "__main__":
    sys.exit(main())
