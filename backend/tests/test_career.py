#!/usr/bin/env python3
"""Standalone test for the career v2 module (Category 17).
Copies app/ to /tmp, starts a fresh server, exercises every route + AI intent.
Stdlib only. Prints PASS n/n, exits non-zero on failure.
"""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import urllib.error
from datetime import datetime

PORT = 18082
BASE = "http://127.0.0.1:%d" % PORT
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DST = "/tmp/v2test_career"
MONTH = time.strftime("%Y-%m")
TODAY = time.strftime("%Y-%m-%d")

passed = 0
failed = 0


def check(name, cond, extra=""):
    global passed, failed
    if cond:
        passed += 1
        print("PASS %s" % name)
    else:
        failed += 1
        print("FAIL %s %s" % (name, extra))


class Client:
    def __init__(self):
        self.cookies = ""
        self.csrf = None

    def req(self, path, method="GET", body=None):
        data = json.dumps(body).encode() if body is not None else None
        r = urllib.request.Request(BASE + path, data=data, method=method)
        r.add_header("Content-Type", "application/json")
        if self.cookies:
            r.add_header("Cookie", self.cookies)
        if self.csrf and method != "GET":
            r.add_header("X-CSRF-Token", self.csrf)
        try:
            with urllib.request.urlopen(r, timeout=10) as resp:
                if resp.headers.get("Set-Cookie"):
                    self.cookies = resp.headers.get("Set-Cookie").split(";")[0]
                return resp.status, json.loads(resp.read() or b"{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def register_login(self, name, email):
        s, d = self.req("/api/auth/register", "POST",
                        {"name": name, "email": email, "password": "password123", "lang": "en"})
        assert s == 201, (s, d)
        s, d = self.req("/api/auth/login", "POST", {"email": email, "password": "password123"})
        assert s == 200, (s, d)
        s, d = self.req("/api/csrf")
        assert s == 200 and d.get("csrf_token"), (s, d)
        self.csrf = d["csrf_token"]
        return d


def main():
    if os.path.exists(DST):
        shutil.rmtree(DST)
    shutil.copytree(SRC, DST, ignore=shutil.ignore_patterns("__pycache__"))
    dbpath = os.path.join(DST, "data", "app.db")
    if os.path.exists(dbpath):
        os.remove(dbpath)
    env = dict(os.environ, PORT=str(PORT), CAPTCHA_TEST_MODE="1")
    errlog = open("/tmp/v2test_career_server.log", "wb")
    proc = subprocess.Popen([sys.executable, "server.py"], cwd=DST, env=env,
                            stdout=subprocess.DEVNULL, stderr=errlog)
    try:
        for _ in range(50):
            try:
                with urllib.request.urlopen(BASE + "/", timeout=2) as r:
                    if r.status == 200:
                        break
            except Exception:
                time.sleep(0.2)
        else:
            print("FAIL server did not start")
            return 1

        anon = Client()
        s, d = anon.req("/api/v2/career/cv")
        check("unauth cv 401", s == 401, str(s))

        u = Client()
        u.register_login("Career Tester", "car@test.example")
        s, d = u.req("/api/v2")
        check("manifest lists career", s == 200 and any(m["slug"] == "career" for m in d.get("modules", [])), str(d)[:200])
        check("manifest career features", any(m["slug"] == "career" and 402 in m.get("features", []) and 420 in m.get("features", []) for m in d.get("modules", [])), "")

        # CV (402 + 403 cover letter)
        s, d = u.req("/api/v2/career/cv")
        check("cv empty initially", s == 200 and d.get("item") is None, str(d)[:200])
        cv_body = {"full_name": "Test User", "title": "Junior Developer", "email": "car@test.example",
                   "phone": "01000000000", "address": "Dhaka", "summary": "Hard-working graduate.",
                   "education": ["BSc CSE, 2024"], "experience": ["Intern, ABC Ltd"],
                   "skills": ["Python", "JavaScript"],
                   "cover_letter": "Dear Hiring Manager, I am applying for this role."}
        s, d = u.req("/api/v2/career/cv", "PUT", cv_body)
        check("cv save", s == 200 and d["item"]["full_name"] == "Test User" and d["item"]["skills"] == ["Python", "JavaScript"], str(d)[:300])
        s, d = u.req("/api/v2/career/cv")
        check("cv get with cover letter", s == 200 and d["item"]["cover_letter"].startswith("Dear Hiring"), str(d)[:200])
        s, d = u.req("/api/v2/career/cv", "PUT", dict(cv_body, email="not-an-email"))
        check("cv bad email 400", s == 400, str(s))

        # job applications (420)
        s, d = u.req("/api/v2/career/applications", "POST", {"company": "ABC Company", "role": "Junior Developer", "applied_date": TODAY, "status": "applied", "notes": "via referral"})
        check("application create", s == 201 and d["item"]["company"] == "ABC Company", str(d)[:200])
        app_id = d["item"]["id"]
        s, d = u.req("/api/v2/career/applications/" + str(app_id))
        check("application get", s == 200 and d["item"]["role"] == "Junior Developer", str(d)[:200])
        s, d = u.req("/api/v2/career/applications")
        check("application list counts", s == 200 and d.get("counts", {}).get("applied") == 1, str(d)[:200])
        s, d = u.req("/api/v2/career/applications/" + str(app_id), "PUT", {"status": "interview"})
        check("application update status", s == 200 and d["item"]["status"] == "interview", str(d)[:200])
        s, d = u.req("/api/v2/career/applications", "POST", {"company": "X", "role": "Y", "status": "hired"})
        check("application bad status 400", s == 400, str(s))
        s, d = u.req("/api/v2/career/applications", "POST", {"company": "X"})
        check("application missing role 400", s == 400, str(s))

        # interview Q&A (404)
        s, d = u.req("/api/v2/career/qa")
        check("qa curated list present", s == 200 and len(d.get("curated", [])) >= 10 and d.get("items") == [], str(d)[:300])
        s, d = u.req("/api/v2/career/qa", "POST", {"question": "Why should we hire you?", "answer": "Because I learn fast.", "category": "hr"})
        check("qa create", s == 201, str(d)[:200])
        qa_id = d["item"]["id"]
        s, d = u.req("/api/v2/career/qa/" + str(qa_id), "PUT", {"answer": "Because I learn fast and work hard."})
        check("qa update answer", s == 200 and "hard" in d["item"]["answer"], str(d)[:200])
        s, d = u.req("/api/v2/career/qa", "POST", {"question": "", "answer": "x"})
        check("qa empty question 400", s == 400, str(s))

        # business records (410, 418 gig income) + report (422)
        s, d = u.req("/api/v2/career/business/records", "POST", {"kind": "income", "title": "Logo design gig", "amount": 5000, "source": "gig", "record_date": TODAY})
        check("biz gig income create", s == 201, str(d)[:200])
        rec_id = d["item"]["id"]
        s, d = u.req("/api/v2/career/business/records", "POST", {"kind": "expense", "title": "Internet bill", "amount": 1000, "source": "shop", "record_date": TODAY})
        check("biz expense create", s == 201, str(d)[:200])
        rec2_id = d["item"]["id"]
        s, d = u.req("/api/v2/career/business/records?kind=income")
        check("biz records filter income", s == 200 and len(d.get("items", [])) == 1, str(d)[:200])
        s, d = u.req("/api/v2/career/business/report?month=" + MONTH)
        check("biz report profit 4000", s == 200 and d.get("income_total") == 5000 and d.get("expense_total") == 1000 and d.get("profit") == 4000, str(d)[:300])
        s, d = u.req("/api/v2/career/business/records", "POST", {"kind": "income", "title": "x", "amount": -1, "record_date": TODAY})
        check("biz negative amount 400", s == 400, str(s))
        s, d = u.req("/api/v2/career/business/report?month=bad")
        check("biz report bad month 400", s == 400, str(s))

        # inventory (411)
        s, d = u.req("/api/v2/career/business/inventory", "POST", {"item": "Notebook", "stock": 3, "buy_price": 50, "sell_price": 80})
        check("inventory create", s == 201 and d["item"]["stock_value_sell"] == 240, str(d)[:200])
        inv_id = d["item"]["id"]
        s, d = u.req("/api/v2/career/business/inventory")
        check("inventory list", s == 200 and len(d.get("items", [])) == 1, str(d)[:200])
        s, d = u.req("/api/v2/career/business/report?month=" + MONTH)
        check("biz report flags low stock", s == 200 and len(d.get("low_stock", [])) == 1, str(d)[:200])
        s, d = u.req("/api/v2/career/business/inventory/" + str(inv_id), "PUT", {"stock": 10})
        check("inventory update stock", s == 200 and d["item"]["stock"] == 10, str(d)[:200])
        s, d = u.req("/api/v2/career/business/inventory", "POST", {"item": "x", "stock": -1, "buy_price": 1, "sell_price": 2})
        check("inventory negative stock 400", s == 400, str(s))

        # AI intent via /api/ai/chat
        s, d = u.req("/api/ai/chat", "POST", {"message": "I applied for Designer at XYZ Studio"})
        pv = d.get("preview") or {}
        check("ai application preview", s == 200 and pv.get("kind") == "career_application_add" and pv.get("token"), str(d)[:300])
        if pv.get("token"):
            s, d = u.req("/api/ai/approve", "POST", {"token": pv["token"]})
            check("ai application approve executes", s == 200 and d.get("executed") is True, str(d)[:300])
            s, d = u.req("/api/v2/career/applications")
            check("ai application present after approve", s == 200 and any(a["company"] == "XYZ Studio" for a in d.get("items", [])), str(d)[:300])
        s, d = u.req("/api/ai/chat", "POST", {"message": "add a job application"})
        check("ai application without details asks", s == 200 and not d.get("preview"), str(d)[:200])

        # other-user access + not found
        u2 = Client()
        u2.register_login("Other User", "car2@test.example")
        s, d = u2.req("/api/v2/career/applications/" + str(app_id))
        check("other user application 403/404", s in (403, 404), str(s))
        s, d = u2.req("/api/v2/career/applications/" + str(app_id), "DELETE")
        check("other user application delete 403/404", s in (403, 404), str(s))
        s, d = u.req("/api/v2/career/applications/999999")
        check("missing application 404", s == 404, str(s))
        s, d = u2.req("/api/v2/career/cv")
        check("other user has own empty cv", s == 200 and d.get("item") is None, str(d)[:200])

        # ---- v3: saved jobs (401) ----
        s, d = anon.req("/api/v2/career/saved-jobs")
        check("v3 unauth saved-jobs -> 401", s == 401, str(s))
        s, d = u.req("/api/v2/career/saved-jobs", "POST",
                     {"source": "bdjobs", "company": "Example Bank", "role": "Python Developer",
                      "deadline": "2027-01-20", "url": "https://example.local/job1",
                      "skills_required": ["Python", "Django"], "notes": "Good fit"})
        check("v3 save job 201 (tracker only, no live job search)", s == 201, str(d)[:200])
        sj_id = d["item"]["id"]
        s, d = u.req("/api/v2/career/saved-jobs", "POST", {"company": "X"})
        check("v3 saved job without role -> 400", s == 400, str(s))
        s, d = u.req("/api/v2/career/saved-jobs/%d/remind" % sj_id, "POST", {})
        check("v3 job deadline reminder scheduled",
              s == 200 and d.get("job_id") and d["run_at"] == "2027-01-18 09:00:00", str(d)[:200])
        sys.path.insert(0, DST)
        import scheduler as _sched
        ran, failed = _sched.run_due_once(now=datetime(2027, 1, 18, 10, 0, 0))
        check("v3 scheduler ran career_job_deadline", ran >= 1 and failed == 0, "%s/%s" % (ran, failed))
        s, d = u.req("/api/reminders")
        check("v3 scheduler created job deadline reminder",
              s == 200 and any("Job deadline" in (r.get("title") or "") for r in d.get("reminders", [])), str(d)[:300])
        s, d = u2.req("/api/v2/career/saved-jobs/%d" % sj_id, "PUT", {"role": "Hijack"})
        check("v3 other user saved job update -> 403", s == 403, str(s))
        s, d = u.req("/api/v2/career/saved-jobs/%d" % sj_id, "DELETE")
        check("v3 delete saved job", s == 200, str(s))

        # ---- v3: salary (405) ----
        s, d = u.req("/api/v2/career/salary", "POST",
                     {"company": "Example Bank", "role": "Python Developer",
                      "current_pay": 100000, "min_expected": 120000, "ideal": 150000,
                      "currency": "BDT"})
        check("v3 create salary record", s == 201, str(d)[:200])
        sal_id = d["item"]["id"]
        s, d = u.req("/api/v2/career/salary/%d/script" % sal_id)
        check("v3 negotiation script uses own figures, never a market rate",
              s == 200 and "150,000" in d["script"] and "no market rate" in d["script"].lower(), str(d)[:300])
        s, d = u.req("/api/v2/career/salary/%d/clauses/1/toggle" % sal_id, "POST", {})
        check("v3 toggle offer clause", s == 200 and d["item"]["checked"] == 1, str(d)[:200])
        s, d = u.req("/api/v2/career/salary/%d" % sal_id, "DELETE")
        check("v3 delete salary record", s == 200, str(s))

        # ---- v3: proposals (406) + invoices (407) ----
        s, d = u.req("/api/v2/career/proposals", "POST",
                     {"platform": "upwork", "client": "Karim", "job_title": "Website build",
                      "rate": 25000, "duration_days": 14})
        check("v3 create proposal with auto template draft", s == 201 and d["item"]["proposal_text"], str(d)[:200])
        pr_id = d["item"]["id"]
        s, d = u.req("/api/v2/career/proposals/%d" % pr_id, "DELETE")
        check("v3 delete proposal", s == 200, str(s))
        s, d = u.req("/api/v2/career/invoices", "POST",
                     {"client": "Karim", "items": [{"desc": "Design", "amount": 10000}, {"desc": "Dev", "amount": 15000}],
                      "due_date": "2027-01-15", "payment_method": "bkash"})
        check("v3 create invoice total 25000", s == 201 and d["item"]["total"] == 25000, str(d)[:200])
        inv_id = d["item"]["id"]
        s, d = u.req("/api/v2/career/invoices/summary")
        check("v3 invoice summary unpaid", s == 200 and d["unpaid_total"] == 25000, str(d)[:200])
        s, d = u.req("/api/v2/career/invoices/%d/followup" % inv_id)
        check("v3 invoice followup is a draft, not sent",
              s == 200 and "Karim" in d["draft"] and "not sent" in d["note_en"], str(d)[:200])
        s, d = u.req("/api/v2/career/invoices", "POST", {"client": "X", "items": []})
        check("v3 invoice without items -> 400", s == 400, str(s))
        s, d = u.req("/api/v2/career/invoices/%d" % inv_id, "DELETE")
        check("v3 delete invoice", s == 200, str(s))

        # ---- v3: business registration (408) + licences (409) ----
        s, d = u.req("/api/v2/career/biz-reg", "POST",
                     {"business_name": "Karim Shop", "reg_type": "proprietorship"})
        check("v3 create biz reg with steps", s == 201 and len(d["item"]["steps"]) >= 3, str(d)[:200])
        br_id = d["item"]["id"]
        s, d = u.req("/api/v2/career/biz-reg/%d/steps/0/toggle" % br_id, "POST", {})
        check("v3 toggle biz reg step", s == 200 and d["item"]["steps"][0]["done"] is True, str(d)[:200])
        s, d = u.req("/api/v2/career/biz-reg/%d" % br_id, "DELETE")
        check("v3 delete biz reg", s == 200, str(s))
        s, d = u.req("/api/v2/career/licences", "POST",
                     {"business_name": "Karim Shop", "licence_type": "Trade licence",
                      "expiry_date": "2027-02-01", "authority": "city"})
        check("v3 create licence", s == 201, str(d)[:200])
        lic_id = d["item"]["id"]
        s, d = u.req("/api/v2/career/licences/%d/remind" % lic_id, "POST", {})
        check("v3 licence reminder schedules 3 jobs",
              s == 200 and len(d.get("job_ids", [])) == 3, str(d)[:200])
        s, d = u.req("/api/v2/career/licences/%d" % lic_id, "DELETE")
        check("v3 delete licence", s == 200, str(s))

        # ---- v3: VAT/tax (412) ----
        s, d = u.req("/api/v2/career/vat", "POST",
                     {"month": "2026-12", "sales": 100000, "vat_collected": 15000})
        check("v3 log VAT month", s == 201 and d["item"]["vat_collected"] == 15000, str(d)[:200])
        vat_id = d["item"]["id"]
        s, d = u.req("/api/v2/career/vat?year=2026")
        check("v3 VAT summary sums only (no rate assumed)",
              s == 200 and d["total_vat_collected"] == 15000, str(d)[:200])
        s, d = u.req("/api/v2/career/tax", "POST",
                     {"year": 2025, "tin": "123456789", "income": 600000,
                      "deductions": ["Zakat 20000"], "return_deadline": "2027-09-30"})
        check("v3 create tax record (no tax computed)", s == 201, str(d)[:200])
        tax_id = d["item"]["id"]
        s, d = u.req("/api/v2/career/tax/%d" % tax_id, "DELETE")
        check("v3 delete tax record", s == 200, str(s))

        # ---- v3: attendance (413) + payroll (414) ----
        s, d = u.req("/api/v2/career/employees", "POST",
                     {"name": "Rahim", "role": "Cashier", "join_date": "2025-01-01",
                      "salary": 20000, "phone": "01700000000"})
        check("v3 create employee", s == 201, str(d)[:200])
        emp_id = d["item"]["id"]
        s, d = u.req("/api/v2/career/attendance", "POST",
                     {"employee_id": emp_id, "att_date": "2027-01-04", "status": "present"})
        check("v3 mark attendance", s == 201 and d["item"]["status"] == "present", str(d)[:200])
        s, d = u.req("/api/v2/career/attendance/summary?month=2027-01")
        check("v3 attendance summary counts present",
              s == 200 and any(r["present"] == 1 for r in d["summary"]), str(d)[:200])
        s, d = u.req("/api/v2/career/payroll", "POST",
                     {"employee_id": emp_id, "month": "2027-01", "basic": 20000,
                      "allowances": 2000, "overtime": 1000, "deductions": 500})
        check("v3 create payroll", s == 201 and d["item"]["net"] == 22500, str(d)[:200])
        pay_id = d["item"]["id"]
        s, d = u.req("/api/v2/career/payroll/%d/payslip" % pay_id)
        check("v3 payslip net arithmetic", s == 200 and d["net"] == 22500, str(d)[:200])
        s, d = u.req("/api/v2/career/payroll/report?month=2027-01")
        check("v3 payroll report total cost", s == 200 and d["total_net"] == 22500, str(d)[:200])
        s, d = u.req("/api/v2/career/payroll/%d" % pay_id, "DELETE")
        check("v3 delete payroll", s == 200, str(s))
        s, d = u.req("/api/v2/career/employees/%d" % emp_id, "DELETE")
        check("v3 delete employee", s == 200, str(s))

        # ---- v3: meetings (415) + emails (416) ----
        s, d = u.req("/api/v2/career/meetings", "POST",
                     {"title": "Project kickoff", "meeting_date": "2027-01-15",
                      "start_time": "10:00", "end_time": "11:00", "attendees": "Karim",
                      "agenda": "Plan", "notes": "", "decisions": "Start Monday", "actions": "Karim: draft"})
        check("v3 create work meeting", s == 201, str(d)[:200])
        cm_id = d["item"]["id"]
        s, d = u.req("/api/v2/career/meetings/%d/remind" % cm_id, "POST", {})
        check("v3 work meeting reminder scheduled",
              s == 200 and d.get("job_id") and d["run_at"] == "2027-01-14 09:00:00", str(d)[:200])
        s, d = u.req("/api/v2/career/meetings/%d" % cm_id, "DELETE")
        check("v3 delete work meeting", s == 200, str(s))
        s, d = u.req("/api/v2/career/emails/generate", "POST",
                     {"audience": "client", "subject": "Follow up on proposal",
                      "points": ["Sent the proposal last week", "Please let me know your feedback"],
                      "lang": "en"})
        check("v3 generate email draft (never sent)",
              s == 200 and "Follow up on proposal" in d["draft"] and "not sent" in d["note_en"], str(d)[:200])
        s, d = u.req("/api/v2/career/emails", "POST",
                     {"audience": "client", "subject": "Follow up on proposal",
                      "body": "Hello, following up on the proposal I sent last week.", "status": "draft"})
        check("v3 save email draft", s == 201 and d["item"]["status"] == "draft", str(d)[:200])
        em_id = d["item"]["id"]
        s, d = u.req("/api/v2/career/emails/%d" % em_id, "DELETE")
        check("v3 delete email draft", s == 200, str(s))

        # ---- v3: portfolio (417) + posts (419) ----
        s, d = u.req("/api/v2/career/portfolio", "POST",
                     {"title": "E-commerce site", "description": "Built with Python",
                      "skill": "Python", "url": "https://example.local/shop"})
        check("v3 add portfolio item", s == 201, str(d)[:200])
        pf_id = d["item"]["id"]
        s, d = u.req("/api/v2/career/portfolio?skill=Python")
        check("v3 portfolio filter by skill",
              s == 200 and any(p["id"] == pf_id for p in d["items"]), str(d)[:200])
        s, d = u.req("/api/v2/career/portfolio/%d" % pf_id, "DELETE")
        check("v3 delete portfolio item", s == 200, str(s))
        s, d = u.req("/api/v2/career/posts", "POST",
                     {"topic": "learning", "draft_text": "Python is fun. I built my first project this week."})
        check("v3 save LinkedIn post draft (never posted)", s == 201 and d["item"]["status"] == "draft", str(d)[:200])
        po_id = d["item"]["id"]
        s, d = u.req("/api/v2/career/posts/plan")
        check("v3 weekly post plan (5 weekdays)", s == 200 and len(d["plan"]) == 5, str(d)[:200])
        s, d = u.req("/api/v2/career/posts/%d" % po_id, "DELETE")
        check("v3 delete post draft", s == 200, str(s))

        # ---- 419 LinkedIn branding studio ----
        s, d = u.req("/api/v2/career/linkedin/generate", "POST",
                     {"field": "tech", "headline": "Python developer in Dhaka",
                      "experience": "3 years building web apps with Django",
                      "skills": ["Python", "Django", "PostgreSQL"],
                      "achievements": "Shipped an e-commerce site used by 500 customers"})
        check("419 linkedin summary from own words", s == 201
              and "Python developer in Dhaka" in d["summary"]
              and "Django" in d["skills"] and len(d["post_ideas"]) == 5
              and d.get("saved_post_id"), str(d)[:300])
        _li = d["saved_post_id"]
        s, d = u.req("/api/v2/career/linkedin/trending?field=tech")
        check("419 trending tech curated", s == 200 and len(d["topics"]) == 5
              and "not live" in d.get("note_en", ""), str(d)[:200])
        s, d = u.req("/api/v2/career/linkedin/trending?field=nope")
        check("419 trending bad field 400", s == 400, str(s))
        s, d = u.req("/api/v2/career/posts/%d" % _li, "DELETE")
        check("419 linkedin draft delete", s == 200, str(s))

        # ---- v3: CRM (421) + tenders (423) + roadmaps (424) ----
        s, d = u.req("/api/v2/career/clients", "POST",
                     {"name": "Karim", "company": "Karim Traders", "email": "karim@example.local",
                      "phone": "01700000001", "status": "lead", "value": 50000})
        check("v3 create CRM client", s == 201, str(d)[:200])
        cc_id = d["item"]["id"]
        s, d = u.req("/api/v2/career/clients/%d/interactions" % cc_id, "POST",
                     {"kind": "call", "note": "Discussed pricing", "contact_date": "2027-01-05"})
        check("v3 log client interaction", s == 201, str(d)[:200])
        s, d = u.req("/api/v2/career/clients/%d/followup" % cc_id, "POST", {"days": 7})
        check("v3 schedule client followup reminder (nothing sent to client)",
              s == 200 and d.get("job_id"), str(d)[:200])
        s, d = u.req("/api/v2/career/clients/%d" % cc_id, "DELETE")
        check("v3 delete CRM client", s == 200, str(s))
        s, d = u.req("/api/v2/career/tenders", "POST",
                     {"title": "School supply tender", "authority": "Education Board",
                      "deadline": "2027-01-25", "value": 100000, "documents": ["Trade licence", "TIN"]})
        check("v3 create tender (tracker only, no live tender search)", s == 201, str(d)[:200])
        te_id = d["item"]["id"]
        s, d = u.req("/api/v2/career/tenders/%d/remind" % te_id, "POST", {})
        check("v3 tender deadline reminder scheduled",
              s == 200 and d.get("job_id") and d["run_at"] == "2027-01-22 09:00:00", str(d)[:200])
        s, d = u.req("/api/v2/career/tenders/%d" % te_id, "DELETE")
        check("v3 delete tender", s == 200, str(s))
        s, d = u.req("/api/v2/career/roadmaps", "POST",
                     {"title": "Become a Data Analyst", "target_role": "Data Analyst",
                      "deadline": "2027-12-01"})
        check("v3 create career roadmap", s == 201, str(d)[:200])
        cr_id = d["item"]["id"]
        s, d = u.req("/api/v2/career/roadmaps/%d/steps" % cr_id, "POST",
                     {"skill": "SQL", "resource": "sqlcourse", "certificate": "SQL certificate"})
        check("v3 add roadmap step", s == 201, str(d)[:200])
        cs_id = d["item"]["id"]
        s, d = u.req("/api/v2/career/roadmaps/%d/steps/%d/toggle" % (cr_id, cs_id), "POST", {})
        check("v3 toggle roadmap step", s == 200 and d["item"]["done"] == 1, str(d)[:200])
        s, d = u.req("/api/v2/career/roadmaps/%d" % cr_id, "DELETE")
        check("v3 delete career roadmap", s == 200, str(s))

        # ---- v3: leave (425) + office docs (425) ----
        s, d = u.req("/api/v2/career/leave/allowance", "POST",
                     {"year": 2027, "leave_type": "annual", "total_days": 10})
        check("v3 set leave allowance", s == 201 and d["item"]["total_days"] == 10, str(d)[:200])
        s, d = u.req("/api/v2/career/leave", "POST",
                     {"leave_type": "annual", "start_date": "2027-01-10", "end_date": "2027-01-11",
                      "reason": "Family event"})
        check("v3 create leave request (2 days auto-computed)", s == 201 and d["item"]["days"] == 2, str(d)[:200])
        lr_id = d["item"]["id"]
        s, d = u.req("/api/v2/career/leave/%d" % lr_id, "PUT", {"status": "approved"})
        check("v3 approve leave request", s == 200 and d["item"]["status"] == "approved", str(d)[:200])
        s, d = u.req("/api/v2/career/leave/balance?year=2027")
        check("v3 leave balance total minus approved",
              s == 200 and any(b["leave_type"] == "annual" and b["remaining"] == 8 for b in d["balance"]), str(d)[:200])
        s, d = u.req("/api/v2/career/leave/%d" % lr_id, "DELETE")
        check("v3 delete leave request", s == 200, str(s))
        s, d = u.req("/api/v2/career/office-docs", "POST",
                     {"doc_type": "leave_application", "title": "Leave application Jan",
                      "fields": {"name": "Karim", "dates": "Jan 10-11", "reason": "Family event"}})
        check("v3 create office doc draft", s == 201 and d["item"]["body"], str(d)[:200])
        od_id = d["item"]["id"]
        s, d = u.req("/api/v2/career/office-docs/%d" % od_id)
        check("v3 office doc rendered from own fields (draft, never auto-submitted)",
              s == 200 and "Karim" in d["item"]["body"], str(d)[:200])
        s, d = u.req("/api/v2/career/office-docs", "POST", {"doc_type": "wrong_type", "title": "X"})
        check("v3 bad office doc type -> 400", s == 400, str(s))
        s, d = u.req("/api/v2/career/office-docs/%d" % od_id, "DELETE")
        check("v3 delete office doc", s == 200, str(s))

        # ---- v3: AI intents ----
        s, d = u.req("/api/ai/chat", "POST",
                     {"message": "save job Python Developer at Example Bank deadline 2027-01-20"})
        check("v3 AI job save preview", s == 200 and d.get("preview", {}).get("kind") == "career_job_save", str(d)[:300])
        token = d["preview"]["token"]
        s, d = u.req("/api/ai/approve", "POST", {"token": token})
        check("v3 approve job save creates it", s == 200 and d.get("executed") and d["result"].get("job_id"), (s, d))
        s, d = u.req("/api/ai/chat", "POST",
                     {"message": "create an invoice for Karim 25000"})
        check("v3 AI invoice preview", s == 200 and d.get("preview", {}).get("kind") == "career_invoice_create", str(d)[:300])

        # cleanup deletes
        s, d = u.req("/api/v2/career/qa/" + str(qa_id), "DELETE")
        check("qa delete", s == 200, str(d)[:100])
        s, d = u.req("/api/v2/career/business/records/" + str(rec_id), "DELETE")
        check("biz record delete", s == 200, str(d)[:100])
        s, d = u.req("/api/v2/career/business/records/" + str(rec2_id), "DELETE")
        check("biz record 2 delete", s == 200, str(d)[:100])
        s, d = u.req("/api/v2/career/business/inventory/" + str(inv_id), "DELETE")
        check("inventory delete", s == 200, str(d)[:100])
        s, d = u.req("/api/v2/career/applications/" + str(app_id), "DELETE")
        check("application delete", s == 200, str(d)[:100])

        print("PASS %d/%d" % (passed, passed + failed))
        return 0 if failed == 0 else 1
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    sys.exit(main())
