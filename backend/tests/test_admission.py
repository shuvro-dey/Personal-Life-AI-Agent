#!/usr/bin/env python3
"""Standalone test for the admission v2 module (Category 21, IDs 551-556,
558-575). Stdlib only. Copies app/ to /tmp, fresh DB, starts server on
PORT=18113, exercises every admission route + negatives + AI intents
through /api/ai/chat + approve + a scheduler smoke test (in-process
execute_scheduled on the copied app). Prints PASS n/n.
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

SRC = os.path.expanduser("~/workspace/goals/personal-life-ai-assistant-social-media-app/app")
DST = "/tmp/v2test_admission"
PORT = 18113
BASE = "http://127.0.0.1:%d" % PORT

PASSED = []
FAILED = []


def check(name, cond, extra=""):
    (PASSED if cond else FAILED).append(name)
    print(("PASS " if cond else "FAIL ") + name + ((" :: " + str(extra)) if (extra and not cond) else ""))


def make_client():
    cj = http.cookiejar.CookieJar()
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))


def req(client, method, path, body=None, csrf=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(BASE + path, data=data, method=method)
    r.add_header("Content-Type", "application/json")
    if csrf:
        r.add_header("X-CSRF-Token", csrf)
    try:
        with client.open(r, timeout=10) as resp:
            raw = resp.read() or b"{}"
            try:
                return resp.status, json.loads(raw)
            except Exception:
                return resp.status, {"_raw": raw.decode(errors="replace")}
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except Exception:
            return e.code, {}


def register_login(client, name, email):
    s, d = req(client, "POST", "/api/auth/register",
               {"name": name, "email": email, "password": "password123", "lang": "en"})
    assert s in (200, 201), (s, d)
    s, d = req(client, "POST", "/api/auth/login", {"email": email, "password": "password123"})
    assert s == 200, (s, d)
    s, d = req(client, "GET", "/api/csrf")
    assert s == 200 and d.get("csrf_token"), (s, d)
    return d["csrf_token"]


def main():
    if os.path.exists(DST):
        shutil.rmtree(DST)
    shutil.copytree(SRC, DST)
    dbpath = os.path.join(DST, "data", "app.db")
    if os.path.exists(dbpath):
        os.remove(dbpath)
    env = dict(os.environ, PORT=str(PORT), CAPTCHA_TEST_MODE="1")
    proc = subprocess.Popen([sys.executable, "server.py"], cwd=DST, env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        for _ in range(120):
            try:
                s, _ = req(make_client(), "GET", "/")
                if s == 200:
                    break
            except Exception:
                time.sleep(0.5)
        else:
            print("FAIL server did not start")
            proc.send_signal(signal.SIGTERM)
            try:
                out, _ = proc.communicate(timeout=5)
                print(out.decode(errors="replace")[-2000:])
            except Exception:
                proc.kill()
            return 1

        anon = make_client()
        s, d = req(anon, "GET", "/api/v2/admission/summary")
        check("unauth summary -> 401", s == 401, (s, d))

        c1 = make_client()
        csrf1 = register_login(c1, "Adm One", "adm1@test.local")
        c2 = make_client()
        csrf2 = register_login(c2, "Adm Two", "adm2@test.local")

        s, d = req(c1, "GET", "/api/v2")
        check("manifest lists admission", s == 200 and any(
            m["slug"] == "admission" and m["features"] == [551, 552, 553, 554, 555, 556, 558, 559, 560, 561, 562, 563, 564, 565, 566, 567, 568, 569, 570, 571, 572, 573, 574, 575]
            for m in d.get("modules", [])), d)
        s, d = req(c1, "GET", "/api/v2/admission/summary")
        check("summary ok empty", s == 200 and d.get("targets_count") == 0
              and "official source" in d.get("note", ""), (s, d))

        # ---- targets (551-556, 567) ----
        s, d = req(c1, "POST", "/api/v2/admission/targets",
                   {"institution": "University of Dhaka", "track": "du_a", "unit": "A",
                    "exam_date": "2027-01-15", "apply_deadline": "2026-12-20", "fee": 1000,
                    "target_score": 80}, csrf1)
        check("create target DU A", s == 201, (s, d))
        tg1 = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/admission/targets",
                   {"institution": "BUET", "track": "buet", "exam_date": "2027-02-01"}, csrf1)
        check("create target BUET", s == 201, (s, d))
        tg2 = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/admission/targets",
                   {"institution": "Private Univ", "track": "private", "fee": 150000}, csrf1)
        check("create target private", s == 201, (s, d))
        tg3 = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/admission/targets",
                   {"institution": "X", "track": "bogus"}, csrf1)
        check("target bad track -> 400", s == 400, (s, d))
        s, d = req(c1, "POST", "/api/v2/admission/targets", {"track": "du_a"}, csrf1)
        check("target missing institution -> 400", s == 400, (s, d))
        s, d = req(c1, "GET", "/api/v2/admission/targets")
        check("list targets", s == 200 and len(d["items"]) == 3, (s, d))
        s, d = req(c1, "GET", "/api/v2/admission/targets/%d" % tg1)
        check("get target", s == 200 and d["item"]["institution"] == "University of Dhaka", (s, d))
        s, d = req(c2, "GET", "/api/v2/admission/targets/%d" % tg1)
        check("other user target -> 403", s == 403, (s, d))
        s, d = req(c1, "PUT", "/api/v2/admission/targets/%d" % tg1, {"status": "applied"}, csrf1)
        check("update target status", s == 200 and d["item"]["status"] == "applied", (s, d))
        s, d = req(c1, "GET", "/api/v2/admission/private-compare")
        check("private compare lists fee", s == 200 and len(d["items"]) == 1
              and d["items"][0]["fee"] == 150000, (s, d))
        s, d = req(c1, "GET", "/api/v2/admission/targets/%d/plan" % tg1)
        check("target plan empty topics", s == 200 and d["remaining_topics"] == 0, (s, d))

        # ---- syllabus + plan (551) ----
        s, d = req(c1, "POST", "/api/v2/admission/targets/%d/syllabus" % tg1,
                   {"subject": "Physics", "topic": "Mechanics"}, csrf1)
        check("create syllabus topic", s == 201, (s, d))
        sy1 = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/admission/targets/%d/syllabus" % tg1,
                   {"subject": "Chemistry", "topic": "Organic"}, csrf1)
        check("create syllabus topic 2", s == 201, (s, d))
        sy2 = d["item"]["id"]
        s, d = req(c1, "GET", "/api/v2/admission/targets/%d/syllabus" % tg1)
        check("list syllabus", s == 200 and len(d["items"]) == 2, (s, d))
        s, d = req(c1, "PUT", "/api/v2/admission/syllabus/%d" % sy1, {"status": "done"}, csrf1)
        check("update syllabus done", s == 200 and d["item"]["status"] == "done", (s, d))
        s, d = req(c2, "PUT", "/api/v2/admission/syllabus/%d" % sy2, {"status": "done"}, csrf2)
        check("other user syllabus -> 403", s == 403, (s, d))
        s, d = req(c1, "GET", "/api/v2/admission/targets/%d/plan" % tg1)
        check("plan spreads 1 topic", s == 200 and d["remaining_topics"] == 1
              and len(d["plan"]) >= 1, (s, d))

        # ---- mocks + compare (551/552) ----
        s, d = req(c1, "POST", "/api/v2/admission/targets/%d/mocks" % tg1,
                   {"test_name": "Mock 1", "score": 70, "total": 100, "test_date": "2026-12-01"}, csrf1)
        check("create mock 70/100", s == 201, (s, d))
        mk1 = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/admission/targets/%d/mocks" % tg1,
                   {"test_name": "Bad", "score": 120, "total": 100}, csrf1)
        check("mock score>total -> 400", s == 400, (s, d))
        s, d = req(c1, "GET", "/api/v2/admission/targets/%d/mocks/compare" % tg1)
        check("mock compare avg 70 gap 10", s == 200 and d["mock_avg_pct"] == 70.0
              and d["gap_to_target"] == 10.0, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/admission/mocks/%d" % mk1, {}, csrf1)
        check("delete mock", s == 200, (s, d))

        # ---- exam-day checklist (563) ----
        s, d = req(c1, "POST", "/api/v2/admission/targets/%d/examday" % tg1,
                   {"centre": "DU Arts Building", "admit_deadline": "2027-01-10",
                    "departure_time": "07:00", "items": "admit card, pen, NID"}, csrf1)
        check("create examday checklist", s == 201, (s, d))
        ed1 = d["item"]["id"]
        s, d = req(c1, "PUT", "/api/v2/admission/examday/%d" % ed1,
                   {"admit_downloaded": 1}, csrf1)
        check("update examday admit downloaded", s == 200 and d["item"]["admit_downloaded"] == 1, (s, d))
        s, d = req(c2, "DELETE", "/api/v2/admission/examday/%d" % ed1, {}, csrf2)
        check("other user examday delete -> 403", s == 403, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/admission/examday/%d" % ed1, {}, csrf1)
        check("delete examday", s == 200, (s, d))

        # ---- GPA score (553) ----
        s, d = req(c1, "GET", "/api/v2/admission/gpa-score?ssc_gpa=5&hsc_gpa=5")
        check("gpa score 5+5 = 200", s == 200 and d["gpa_marks"] == 200.0, (s, d))
        s, d = req(c1, "GET", "/api/v2/admission/gpa-score?ssc_gpa=4.5&hsc_gpa=4.8")
        check("gpa score 4.5/4.8 = 187.5", s == 200 and d["gpa_marks"] == 187.5, (s, d))
        s, d = req(c1, "GET", "/api/v2/admission/gpa-score?ssc_gpa=6&hsc_gpa=5")
        check("gpa >5 -> 400", s == 400, (s, d))

        # ---- scholarships (558/559; 557 NOT duplicated) ----
        s, d = req(c1, "POST", "/api/v2/admission/scholarships",
                   {"name": "MEXT", "kind": "foreign", "programme": "MEXT",
                    "deadline": "2027-05-20", "documents": "transcript, recommendation, IELTS"}, csrf1)
        check("create scholarship MEXT", s == 201, (s, d))
        sc1 = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/admission/scholarships",
                   {"name": "BRAC Scholarship", "kind": "private_ngo", "deadline": "2027-03-01"}, csrf1)
        check("create scholarship NGO", s == 201, (s, d))
        sc2 = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/admission/scholarships",
                   {"name": "X", "kind": "bogus"}, csrf1)
        check("scholarship bad kind -> 400", s == 400, (s, d))
        s, d = req(c1, "GET", "/api/v2/admission/scholarships")
        check("list scholarships", s == 200 and len(d["items"]) == 2, (s, d))
        s, d = req(c1, "PUT", "/api/v2/admission/scholarships/%d" % sc1, {"status": "applied"}, csrf1)
        check("update scholarship applied", s == 200 and d["item"]["status"] == "applied", (s, d))
        s, d = req(c2, "GET", "/api/v2/admission/scholarships/%d" % sc1)
        check("other user scholarship -> 403", s == 403, (s, d))

        # ---- loans + draft + repayment (560/561) ----
        s, d = req(c1, "POST", "/api/v2/admission/loans",
                   {"bank": "Sonali Bank", "purpose": "BSc tuition", "amount": 500000,
                    "interest_rate": 9, "tenure_months": 60}, csrf1)
        check("create loan", s == 201, (s, d))
        ln1 = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/admission/loans",
                   {"bank": "X", "amount": -5}, csrf1)
        check("loan negative amount -> 400", s == 400, (s, d))
        s, d = req(c1, "GET", "/api/v2/admission/loans/%d/draft" % ln1)
        check("loan draft preview only", s == 200 and "DRAFT" in d["draft"]
              and "Sonali Bank" in d["draft"] and d["emi_estimate"] > 0, (s, d))
        s, d = req(c1, "GET", "/api/v2/admission/loans/%d/repayment-plan?monthly_income=40000" % ln1)
        check("repayment plan EMI math", s == 200 and d["emi"] > 0
              and d["months_to_repay"] == 60 and d["total_interest_estimate"] > 0
              and d["income_share_pct"] is not None, (s, d))
        s, d = req(c2, "GET", "/api/v2/admission/loans/%d/draft" % ln1)
        check("other user loan draft -> 403", s == 403, (s, d))
        s, d = req(c1, "PUT", "/api/v2/admission/loans/%d" % ln1, {"status": "applied"}, csrf1)
        check("update loan status", s == 200 and d["item"]["status"] == "applied", (s, d))

        # ---- coaching (562) ----
        s, d = req(c1, "POST", "/api/v2/admission/coaching",
                   {"name": "Udvash", "mode": "offline", "fee": 12000,
                    "classes_count": 40, "mock_tests": 10}, csrf1)
        check("create coaching", s == 201, (s, d))
        co1 = d["item"]["id"]
        s, d = req(c1, "GET", "/api/v2/admission/coaching")
        check("list coaching", s == 200 and len(d["items"]) == 1, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/admission/coaching/%d" % co1, {}, csrf1)
        check("delete coaching", s == 200, (s, d))

        # ---- subject choice (564) ----
        s, d = req(c1, "POST", "/api/v2/admission/subjects",
                   {"subject": "CSE", "interest": 5, "hsc_marks": 92,
                    "job_outlook": "software jobs"}, csrf1)
        check("create subject CSE", s == 201, (s, d))
        sb1 = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/admission/subjects",
                   {"subject": "Botany", "interest": 2, "hsc_marks": 70}, csrf1)
        check("create subject Botany", s == 201, (s, d))
        s, d = req(c1, "GET", "/api/v2/admission/subjects/ranked")
        check("ranked CSE first", s == 200 and d["items"][0]["subject"] == "CSE"
              and d["items"][0]["rank_score"] == 96.0, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/admission/subjects/%d" % sb1, {}, csrf1)
        check("delete subject", s == 200, (s, d))

        # ---- eligibility (565) ----
        s, d = req(c1, "POST", "/api/v2/admission/eligibility",
                   {"institution": "BUET", "ssc_gpa": 5, "hsc_gpa": 5,
                    "min_ssc": 4, "min_hsc": 4}, csrf1)
        check("eligibility eligible=1", s == 201 and d["item"]["eligible"] == 1, (s, d))
        el1 = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/admission/eligibility",
                   {"institution": "DU", "ssc_gpa": 3.5, "hsc_gpa": 4,
                    "min_ssc": 4, "min_hsc": 4}, csrf1)
        check("eligibility not eligible=0", s == 201 and d["item"]["eligible"] == 0, (s, d))
        s, d = req(c1, "POST", "/api/v2/admission/eligibility",
                   {"institution": "X", "ssc_gpa": 6, "hsc_gpa": 5, "min_ssc": 4, "min_hsc": 4}, csrf1)
        check("eligibility GPA>5 -> 400", s == 400, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/admission/eligibility/%d" % el1, {}, csrf1)
        check("delete eligibility", s == 200, (s, d))

        # ---- quota (566) ----
        s, d = req(c1, "POST", "/api/v2/admission/quota",
                   {"quota_type": "freedom_fighter", "authority": "DC office",
                    "deadline": "2026-12-31"}, csrf1)
        check("create quota", s == 201, (s, d))
        qu1 = d["item"]["id"]
        s, d = req(c1, "PUT", "/api/v2/admission/quota/%d" % qu1,
                   {"certificate_status": "collecting"}, csrf1)
        check("update quota cert status", s == 200 and d["item"]["certificate_status"] == "collecting", (s, d))
        s, d = req(c1, "POST", "/api/v2/admission/quota", {"quota_type": "bogus"}, csrf1)
        check("quota bad type -> 400", s == 400, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/admission/quota/%d" % qu1, {}, csrf1)
        check("delete quota", s == 200, (s, d))

        # ---- abroad comparison (568) + abroad apps (570) ----
        s, d = req(c1, "POST", "/api/v2/admission/abroad",
                   {"country": "Germany", "tuition_fee": 0, "living_cost": 900,
                    "visa_notes": "blocked account", "part_time_notes": "120 full days"}, csrf1)
        check("create abroad Germany", s == 201, (s, d))
        ab1 = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/admission/abroad",
                   {"country": "Japan", "tuition_fee": 500000, "living_cost": 1200}, csrf1)
        check("create abroad Japan", s == 201, (s, d))
        s, d = req(c1, "GET", "/api/v2/admission/abroad")
        check("list abroad sorted by fee", s == 200 and d["items"][0]["country"] == "Germany", (s, d))
        s, d = req(c1, "DELETE", "/api/v2/admission/abroad/%d" % ab1, {}, csrf1)
        check("delete abroad", s == 200, (s, d))
        s, d = req(c1, "POST", "/api/v2/admission/abroad-apps",
                   {"university": "University of Tokyo", "country": "Japan",
                    "deadline": "2027-04-01", "fee": 5000, "documents": "transcript, SOP"}, csrf1)
        check("create abroad app", s == 201, (s, d))
        aa1 = d["item"]["id"]
        s, d = req(c1, "PUT", "/api/v2/admission/abroad-apps/%d" % aa1, {"status": "applied"}, csrf1)
        check("update abroad app applied", s == 200 and d["item"]["status"] == "applied", (s, d))
        s, d = req(c2, "DELETE", "/api/v2/admission/abroad-apps/%d" % aa1, {}, csrf2)
        check("other user abroad app -> 403", s == 403, (s, d))

        # ---- SOP (569) ----
        s, d = req(c1, "POST", "/api/v2/admission/sops",
                   {"university": "University of Tokyo", "programme": "MSc CS",
                    "country": "Japan", "story": "I built a school app in college.",
                    "why_this": "Strong robotics lab.", "goals": "Return and teach.",
                    "word_limit": 1000}, csrf1)
        check("create SOP draft", s == 201 and "DRAFT" in d["item"]["body"]
              and "University of Tokyo" in d["item"]["body"]
              and "I built a school app" in d["item"]["body"], (s, d))
        so1 = d["item"]["id"]
        s, d = req(c1, "GET", "/api/v2/admission/sops/%d" % so1)
        check("get SOP", s == 200 and d["item"]["id"] == so1, (s, d))
        s, d = req(c1, "POST", "/api/v2/admission/sops", {"programme": "x"}, csrf1)
        check("SOP missing university -> 400", s == 400, (s, d))
        s, d = req(c2, "GET", "/api/v2/admission/sops/%d" % so1)
        check("other user SOP -> 403", s == 403, (s, d))

        # ---- internships (571) + jobs (572) + clubs (573) ----
        s, d = req(c1, "POST", "/api/v2/admission/internships",
                   {"company": "Grameenphone", "role": "Marketing Intern", "field": "Telecom",
                    "mode": "onsite", "paid": 1, "stipend": 10000, "deadline": "2027-01-31",
                    "interview_prep": "revise marketing basics"}, csrf1)
        check("create internship", s == 201, (s, d))
        it1 = d["item"]["id"]
        s, d = req(c1, "PUT", "/api/v2/admission/internships/%d" % it1, {"status": "interview"}, csrf1)
        check("update internship interview", s == 200 and d["item"]["status"] == "interview", (s, d))
        s, d = req(c1, "POST", "/api/v2/admission/jobs",
                   {"title": "Library Assistant", "employer": "DU Library",
                    "hours_per_week": 10, "pay": 8000, "location": "Dhaka"}, csrf1)
        check("create part-time job", s == 201, (s, d))
        jb1 = d["item"]["id"]
        s, d = req(c1, "PUT", "/api/v2/admission/jobs/%d" % jb1, {"status": "applied"}, csrf1)
        check("update job applied", s == 200 and d["item"]["status"] == "applied", (s, d))
        s, d = req(c1, "POST", "/api/v2/admission/clubs",
                   {"organisation": "DU Debating Club", "role": "Member", "kind": "club",
                    "hours_per_week": 4, "benefits": "public speaking",
                    "cv_points": "Debate competitions 2026"}, csrf1)
        check("create club", s == 201, (s, d))
        cl1 = d["item"]["id"]
        s, d = req(c1, "PUT", "/api/v2/admission/clubs/%d" % cl1, {"status": "applied"}, csrf1)
        check("update club applied", s == 200 and d["item"]["status"] == "applied", (s, d))
        s, d = req(c2, "DELETE", "/api/v2/admission/clubs/%d" % cl1, {}, csrf2)
        check("other user club delete -> 403", s == 403, (s, d))

        # ---- LinkedIn (574) ----
        s, d = req(c1, "GET", "/api/v2/admission/linkedin")
        check("linkedin empty draft", s == 200 and d["item"] is None and d["total_count"] == 0, (s, d))
        s, d = req(c1, "POST", "/api/v2/admission/linkedin",
                   {"headline": "CSE Student | Aspiring Developer",
                    "about": "I study CSE and build small apps.",
                    "education": "BSc CSE, University of Dhaka",
                    "skills": "Python, HTML, CSS", "projects": "School app",
                    "volunteering": "Blood donation club", "photo_ready": 1}, csrf1)
        check("save linkedin draft", s == 200 and d["item"]["headline"].startswith("CSE Student"), (s, d))
        s, d = req(c1, "GET", "/api/v2/admission/linkedin")
        check("linkedin checklist 6/6", s == 200 and d["done_count"] == 6 and d["total_count"] == 6, (s, d))
        s, d = req(c2, "GET", "/api/v2/admission/linkedin")
        check("other user linkedin is own empty", s == 200 and d["item"] is None, (s, d))

        # ---- first CV (575) ----
        s, d = req(c1, "POST", "/api/v2/admission/cv",
                   {"full_name": "Rahim Uddin", "email": "rahim@example.com",
                    "objective": "Seeking an internship in software.",
                    "education": "BSc CSE (running), University of Dhaka",
                    "projects": "School app (Python)", "clubs": "Debating Club",
                    "skills": "Python, HTML", "languages": "Bengali, English"}, csrf1)
        check("create first CV", s == 201 and "DRAFT" in d["item"]["body"]
              and "RAHIM UDDIN" in d["item"]["body"], (s, d))
        cv1 = d["item"]["id"]
        s, d = req(c1, "GET", "/api/v2/admission/cv/%d/download" % cv1)
        check("download CV text", s == 200 and "RAHIM UDDIN" in d["text"]
              and d["filename"].startswith("first-cv-"), (s, d))
        s, d = req(c1, "PUT", "/api/v2/admission/cv/%d" % cv1,
                   {"objective": "Seeking a part-time data entry role."}, csrf1)
        check("update CV rebuilds body", s == 200 and "data entry" in d["item"]["body"], (s, d))
        s, d = req(c1, "POST", "/api/v2/admission/cv", {"email": "x@y.z"}, csrf1)
        check("CV missing name -> 400", s == 400, (s, d))
        s, d = req(c2, "GET", "/api/v2/admission/cv/%d" % cv1)
        check("other user CV -> 403", s == 403, (s, d))

        # ---- upcoming + alerts (scheduler) ----
        s, d = req(c1, "GET", "/api/v2/admission/upcoming")
        check("upcoming lists deadlines", s == 200 and any(
            i["kind"] == "scholarship" and i["name"] == "MEXT" for i in d["items"]), (s, d))
        s, d = req(c1, "POST", "/api/v2/admission/alerts",
                   {"ref_type": "scholarship", "ref_id": sc1, "days_before": 3}, csrf1)
        check("schedule scholarship alert", s == 201 and d["kind"] == "admission_deadline_alert"
              and d["run_at"] == "2027-05-17 08:00:00", (s, d))
        s, d = req(c1, "POST", "/api/v2/admission/alerts",
                   {"ref_type": "target_exam", "ref_id": tg1, "days_before": 1}, csrf1)
        check("schedule exam alert", s == 201 and d["kind"] == "admission_exam_alert"
              and d["run_at"] == "2027-01-14 08:00:00", (s, d))
        s, d = req(c1, "POST", "/api/v2/admission/alerts",
                   {"ref_type": "bogus", "ref_id": sc1}, csrf1)
        check("alert bad ref_type -> 400", s == 400, (s, d))
        s, d = req(c2, "POST", "/api/v2/admission/alerts",
                   {"ref_type": "scholarship", "ref_id": sc1, "days_before": 3}, csrf2)
        check("other user alert -> 403", s == 403, (s, d))
        s, d = req(c1, "GET", "/api/v2/admission/alerts")
        check("list alerts 2 jobs", s == 200 and len(d["items"]) == 2, (s, d))

        # ---- AI intents via /api/ai/chat + approve ----
        s, d = req(c1, "POST", "/api/ai/chat",
                   {"message": "add admission Dhaka University unit A on 2027-01-15"}, csrf1)
        check("AI target preview", s == 200 and d.get("preview", {}).get("kind") == "admission_target_create", (s, d))
        token = d["preview"]["token"]
        s, d = req(c1, "POST", "/api/ai/approve", {"token": token}, csrf1)
        check("approve target creates target", s == 200 and d.get("executed")
              and d["result"].get("target_id"), (s, d))
        s, d = req(c1, "POST", "/api/ai/chat",
                   {"message": "add scholarship Chevening 2027-11-01"}, csrf1)
        check("AI scholarship preview", s == 200 and d.get("preview", {}).get("kind") == "admission_scholarship_create", (s, d))
        token = d["preview"]["token"]
        s, d = req(c1, "POST", "/api/ai/approve", {"token": token}, csrf1)
        check("approve scholarship creates row", s == 200 and d.get("executed")
              and d["result"].get("scholarship_id"), (s, d))
        s, d = req(c1, "POST", "/api/ai/chat",
                   {"message": "SOP for University of Oxford"}, csrf1)
        check("AI SOP preview", s == 200 and d.get("preview", {}).get("kind") == "admission_sop_create", (s, d))
        token = d["preview"]["token"]
        s, d = req(c1, "POST", "/api/ai/approve", {"token": token}, csrf1)
        check("approve SOP creates draft", s == 200 and d.get("executed")
              and d["result"].get("sop_id"), (s, d))

        # ---- cleanup deletes ----
        for path in ("/api/v2/admission/targets/%d" % tg2, "/api/v2/admission/targets/%d" % tg3,
                     "/api/v2/admission/syllabus/%d" % sy2,
                     "/api/v2/admission/scholarships/%d" % sc2,
                     "/api/v2/admission/loans/%d" % ln1,
                     "/api/v2/admission/abroad-apps/%d" % aa1,
                     "/api/v2/admission/sops/%d" % so1,
                     "/api/v2/admission/internships/%d" % it1,
                     "/api/v2/admission/jobs/%d" % jb1,
                     "/api/v2/admission/clubs/%d" % cl1,
                     "/api/v2/admission/cv/%d" % cv1):
            s, d = req(c1, "DELETE", path, {}, csrf1)
            check("delete " + path.split("/")[-2] + "/" + path.split("/")[-1], s == 200, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/admission/targets/%d" % tg1, {}, csrf1)
        check("delete target DU", s == 200, (s, d))

        # ---- scheduler smoke test (in-process, on the copied app) ----
        code = (
            "import sys; sys.path.insert(0, '.'); import db\n"
            "from modules import execute_scheduled\n"
            "conn = db.get_conn(); user = {'id': 1}\n"
            "r1 = execute_scheduled(conn, user, 'admission_deadline_alert', "
            "{'ref_type': 'scholarship', 'ref_id': 1, 'label': 'MEXT', 'due_date': '2027-05-20'})\n"
            "r2 = execute_scheduled(conn, user, 'admission_exam_alert', "
            "{'ref_type': 'target_exam', 'ref_id': 1, 'label': 'University of Dhaka', 'due_date': '2027-01-15'})\n"
            "r3 = execute_scheduled(conn, user, 'admission_deadline_alert', "
            "{'ref_type': 'scholarship', 'ref_id': 1, 'label': 'MEXT', 'due_date': '2027-05-20'})\n"
            "n = conn.execute(\"SELECT COUNT(*) c FROM reminders WHERE user_id=1 AND title LIKE '%%MEXT%%'\").fetchone()['c']\n"
            "print('SCHED', r1, r2, r3, 'dup_reminder_count=', n)\n"
            "assert r1['reminder_created'] is True and r2['reminder_created'] is True\n"
            "assert r3['reminder_created'] is False, 'duplicate alert must not re-create reminder'\n"
            "assert n == 1\n"
            "print('SCHED-OK')\n")
        p = subprocess.run([sys.executable, "-c", code], cwd=DST,
                           capture_output=True, text=True, timeout=60)
        check("scheduler executors create reminders, dedupe",
              p.returncode == 0 and "SCHED-OK" in p.stdout, p.stdout[-500:] + p.stderr[-500:])

        total = len(PASSED) + len(FAILED)
        print("PASS %d/%d" % (len(PASSED), total))
        if FAILED:
            print("FAILED:", FAILED)
            return 1
        return 0
    finally:
        try:
            proc.send_signal(signal.SIGTERM)
        except Exception:
            pass
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
        shutil.rmtree(DST, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
