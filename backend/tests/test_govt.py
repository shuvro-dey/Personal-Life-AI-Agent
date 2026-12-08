"""Test mod_govt. Standalone: python3 app/tests/test_govt.py (repo root)."""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import urllib.error
from datetime import date, datetime

PORT = 18132
BASE = "http://127.0.0.1:%d" % PORT
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = "/tmp/v2test_govt"
PASS = [0]
TOTAL = [0]


def check(name, cond, extra=""):
    TOTAL[0] += 1
    if cond:
        PASS[0] += 1
        print("PASS %s" % name)
    else:
        print("FAIL %s %s" % (name, extra))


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
        s, d = anon.req("GET", "/api/v2/govt/checklist")
        check("unauthenticated checklist -> 401", s == 401)
        anon.req("POST", "/api/auth/register",
                 {"name": "Asha", "email": "asha@test.local", "password": "password123", "lang": "en"})
        anon.req("POST", "/api/auth/register",
                 {"name": "Babu", "email": "babu@test.local", "password": "password123", "lang": "bn"})
        a = Client()
        a.login("asha@test.local", "password123")
        b = Client()
        b.login("babu@test.local", "password123")

        s, d = a.req("GET", "/api/v2/govt/checklist")
        check("checklist has 25 doc types with required docs + verify note",
              s == 200 and len(d["checklist"]) == 25
              and all(x["required_docs"] for x in d["checklist"])
              and "verify" in d["verify_en"].lower())
        s, d = a.req("POST", "/api/v2/govt/docs", {"doc_type": "passport", "status": "bogus"})
        check("bad status -> 400", s == 400)
        s, d = a.req("POST", "/api/v2/govt/docs", {"doc_type": "fake", "status": "applied"})
        check("bad doc type -> 400", s == 400)
        s, d = a.req("POST", "/api/v2/govt/docs",
                     {"doc_type": "passport", "status": "applied", "expiry_date": "2030-01-15",
                      "ref_number": "AB123", "notes": "test"})
        check("doc create", s == 201 and d["doc"]["status"] == "applied")
        did = d["doc"]["id"]
        s, d = a.req("POST", "/api/v2/govt/docs",
                     {"doc_type": "passport", "status": "received", "expiry_date": "2030-01-15",
                      "ref_number": "AB123", "notes": "test"})
        check("doc upsert same type", s == 201 and d["doc"]["id"] == did and d["doc"]["status"] == "received")
        s, d = a.req("GET", "/api/v2/govt/docs/%d" % did)
        check("doc get", s == 200 and d["doc"]["ref_number"] == "AB123")
        s, d = b.req("GET", "/api/v2/govt/docs/%d" % did)
        check("other user get doc -> 403", s == 403)
        s, d = a.req("PUT", "/api/v2/govt/docs/%d" % did,
                     {"status": "applied", "expiry_date": "2026-01-01", "ref_number": "", "notes": ""})
        check("doc update (expiry in past, expiring-soon flag via checklist)",
              s == 200 and d["doc"]["status"] == "applied")
        s, d = a.req("GET", "/api/v2/govt/checklist")
        pp = [x for x in d["checklist"] if x["type"] == "passport"][0]
        check("checklist reflects update + expiring soon",
              pp["status"] == "applied" and pp["expiring_soon"] is True)
        s, d = b.req("PUT", "/api/v2/govt/docs/%d" % did,
                     {"status": "applied", "expiry_date": None, "ref_number": "", "notes": ""})
        check("other user update doc -> 403", s == 403)
        s, d = a.req("PUT", "/api/v2/govt/docs/%d" % did,
                     {"status": "applied", "expiry_date": "15-01-2030", "ref_number": "", "notes": ""})
        check("bad date format -> 400", s == 400)
        s, d = a.req("DELETE", "/api/v2/govt/docs/%d" % did)
        check("doc delete", s == 200)
        s, d = a.req("DELETE", "/api/v2/govt/docs/%d" % did)
        check("doc delete missing -> 404", s == 404)

        # profile + draft (preview only, labelled DRAFT, no submission)
        s, d = a.req("GET", "/api/v2/govt/profile")
        check("profile empty initially", s == 200 and d["profile"] == {})
        s, d = a.req("PUT", "/api/v2/govt/profile",
                     {"full_name": "Asha Khatun", "father_name": "Rahim Uddin",
                      "mother_name": "Fatema Begum", "dob": "1998-05-10",
                      "address": "Dhaka", "phone": "+8801712345678"})
        check("profile save", s == 200 and d["profile"]["full_name"] == "Asha Khatun")
        s, d = b.req("GET", "/api/v2/govt/profile")
        check("other user profile is separate", s == 200 and d["profile"] == {})
        s, d = a.req("POST", "/api/v2/govt/drafts", {"doc_type": "nid"})
        check("draft created from profile data, labelled DRAFT",
              s == 201 and "DRAFT" in d["draft"]["content"]
              and "Asha Khatun" in d["draft"]["content"])
        drid = d["draft"]["id"]
        s, d = a.req("GET", "/api/v2/govt/drafts")
        check("draft list", s == 200 and len(d["drafts"]) == 1)
        s, d = b.req("GET", "/api/v2/govt/drafts/%d" % drid)
        check("other user get draft -> 403", s == 403)
        s, d = a.req("DELETE", "/api/v2/govt/drafts/%d" % drid)
        check("draft delete", s == 200)

        # AI intents
        s, d = a.req("POST", "/api/ai/chat", {"message": "document checklist"})
        check("AI checklist intent", s == 200 and d["intent"] == "govt_checklist"
              and "passport" in d["reply"].lower())
        # NOTE: "passport" is claimed by v1's number intent, which runs before
        # v2 intents, so the chat test uses driving licence (no v1 trigger).
        s, d = a.req("POST", "/api/ai/chat", {"message": "I received my driving licence"})
        check("AI doc status returns preview, not executed",
              s == 200 and d.get("preview") and d["preview"]["kind"] == "govt_doc_status")
        tok = d["preview"]["token"]
        s, d = a.req("POST", "/api/ai/approve", {"token": tok})
        check("approve preview sets doc status", s == 200 and d["executed"] is True
              and d["result"]["doc"]["status"] == "received")
        s, d = a.req("GET", "/api/v2/govt/checklist")
        pp = [x for x in d["checklist"] if x["type"] == "driving_licence"][0]
        check("approved status visible in checklist", pp["status"] == "received")

        # ---- v3: court cases (386) ----
        s, d = a.req("POST", "/api/v2/govt/cases",
                     {"case_number": "GR-123/2026", "court": "Dhaka District Court",
                      "case_type": "Civil", "next_hearing": "2027-02-10",
                      "parties": "Karim vs Rahim", "lawyer": "Adv. Sultana"})
        check("v3 create case 201", s == 201, str(d)[:200])
        case_id = d["item"]["id"]
        s, d = a.req("POST", "/api/v2/govt/cases", {"court": "Dhaka District Court"})
        check("v3 case without case_number -> 400", s == 400, str(s))
        s, d = b.req("GET", "/api/v2/govt/cases/%d" % case_id)
        check("v3 other user case -> 403", s == 403, str(s))
        s, d = a.req("POST", "/api/v2/govt/cases/%d/remind" % case_id, {})
        check("v3 hearing reminder scheduled",
              s == 200 and d.get("job_id") and d["run_at"] == "2027-02-09 09:00:00", str(d)[:200])
        sys.path.insert(0, TMP)
        import scheduler as _sched
        ran, failed = _sched.run_due_once(now=datetime(2027, 2, 9, 10, 0, 0))
        check("v3 scheduler ran govt_hearing_reminder", ran >= 1 and failed == 0, "%s/%s" % (ran, failed))
        s, d = a.req("GET", "/api/reminders")
        check("v3 scheduler created hearing reminder",
              s == 200 and any("Court hearing" in (r.get("title") or "") for r in d.get("reminders", [])), str(d)[:300])
        s, d = a.req("DELETE", "/api/v2/govt/cases/%d" % case_id, {})
        check("v3 delete case", s == 200, str(s))

        # ---- v3: land (390/391/397) ----
        s, d = a.req("POST", "/api/v2/govt/land",
                     {"kind": "khajna", "mouza": "Dhanmondi", "plot": "PL-45",
                      "holding_number": "H-12", "tax_year": "2026-27", "amount_paid": 1500,
                      "due_date": "2027-06-30", "status": "paid"})
        check("v3 create land record", s == 201 and d["item"]["amount_paid"] == 1500, str(d)[:200])
        land_id = d["item"]["id"]
        s, d = a.req("POST", "/api/v2/govt/land", {"kind": "invalid_kind"})
        check("v3 bad land kind -> 400", s == 400, str(s))
        s, d = b.req("PUT", "/api/v2/govt/land/%d" % land_id, {"status": "unpaid"})
        check("v3 other user land update -> 403", s == 403, str(s))
        s, d = a.req("DELETE", "/api/v2/govt/land/%d" % land_id, {})
        check("v3 delete land record", s == 200, str(s))

        # 390 khajna payment draft + reminder (from your figures; never paid)
        s, d = a.req("POST", "/api/v2/govt/land",
                     {"kind": "khajna", "plot_no": "45", "mouza": "Dhanmondi",
                      "holding_no": "H-12", "tax_year": "2026-27", "amount_paid": 1500,
                      "due_date": "2026-12-10", "status": "unpaid"})
        check("v3 khajna land create", s == 201, str(d)[:200])
        _land = d["item"]["id"] if s == 201 else 0
        s, d = a.req("POST", "/api/v2/govt/land/%d/payment-draft" % _land, {"amount_due": 1500, "years_due": 2})
        # days_to_due is date-dependent (due 2026-12-10): compute from today, not hardcoded.
        _exp_days = (date(2026, 12, 10) - date.today()).days
        check("v3 khajna draft total 3000", s == 200 and d["draft"]["total"] == 3000 and d["draft"]["days_to_due"] == _exp_days, str(d)[:300])
        s, d = a.req("POST", "/api/v2/govt/land/%d/payment-draft" % _land, {})
        check("v3 khajna draft from record 1500", s == 200 and d["draft"]["total"] == 1500, str(d)[:300])
        s, d = a.req("POST", "/api/v2/govt/land/%d/remind" % _land, {})
        check("v3 khajna remind scheduled", s == 200 and d.get("job_id") and d.get("run_at") == "2026-12-09 09:00:00", str(d)[:300])

        # ---- v3: applications tracker (384/385/387/388/396/400) ----
        s, d = a.req("POST", "/api/v2/govt/applications",
                     {"service_type": "visa", "title": "Work visa application",
                      "applicant": "Karim", "submission_date": "2027-01-05",
                      "status": "submitted", "reference_no": "V-7788"})
        check("v3 create govt application", s == 201, str(d)[:200])
        app_id = d["item"]["id"]
        s, d = a.req("POST", "/api/v2/govt/applications", {"service_type": "passport", "title": "X"})
        check("v3 bad service_type -> 400", s == 400, str(s))
        s, d = a.req("PUT", "/api/v2/govt/applications/%d" % app_id, {"status": "processing"})
        check("v3 update application status (user-updated only, never portal-checked)",
              s == 200 and d["item"]["status"] == "processing", str(d)[:200])
        s, d = a.req("DELETE", "/api/v2/govt/applications/%d" % app_id, {})
        check("v3 delete application", s == 200, str(s))

        # 384 visa kit (type guide + checklist + verified official portals)
        s, d = a.req("GET", "/api/v2/govt/visa/kit?country=india&purpose=tourist")
        check("v3 visa kit india portal", s == 200 and d.get("official_portal", {}).get("portal") == "https://indianvisaonline.gov.in" and "Passport" in d.get("checklist_en", []) and "Hotel booking / place of stay" in d.get("checklist_en", []), str(d)[:300])
        s, d = a.req("GET", "/api/v2/govt/visa/kit?country=uk&purpose=student")
        check("v3 visa kit uk student", s == 200 and "gov.uk" in d.get("official_portal", {}).get("portal", "") and "Admission offer letter" in d.get("checklist_en", []), str(d)[:300])
        s, d = a.req("GET", "/api/v2/govt/visa/kit?country=nowhere&purpose=tourist")
        check("v3 visa kit unknown country", s == 200 and d.get("official_portal") is None and len(d.get("all_portals", [])) == 13, str(d)[:300])
        s, d = a.req("POST", "/api/v2/govt/visa/kit/start", {"country": "India", "purpose": "tourist", "fee": 2500})
        check("v3 visa kit start draft+tracker", s == 201 and d.get("draft", {}).get("doc_type") == "visa" and d.get("application", {}).get("status") == "need_info" and "NOT submitted" in d.get("application", {}).get("notes", ""), str(d)[:400])

        # ---- v3: complaints (389/398) ----
        s, d = a.req("POST", "/api/v2/govt/complaints",
                     {"channel": "333", "subject": "Road repair request",
                      "draft": "The road in front of our house is broken. Please repair it.",
                      "authority": "City Corporation"})
        check("v3 create complaint draft (never auto-submitted)", s == 201, str(d)[:200])
        comp_id = d["item"]["id"]
        s, d = b.req("PUT", "/api/v2/govt/complaints/%d" % comp_id, {"subject": "Hijack"})
        check("v3 other user complaint update -> 403", s == 403, str(s))
        s, d = a.req("DELETE", "/api/v2/govt/complaints/%d" % comp_id, {})
        check("v3 delete complaint", s == 200, str(s))

        # ---- v3: vehicles (399) ----
        s, d = a.req("POST", "/api/v2/govt/vehicles",
                     {"vehicle_type": "car", "reg_no": "DHAKA-M-11-2222",
                      "fitness_expiry": "2027-01-20", "tax_token_expiry": "2027-06-30"})
        check("v3 create vehicle", s == 201, str(d)[:200])
        veh_id = d["item"]["id"]
        s, d = a.req("GET", "/api/v2/govt/vehicles/expiring")
        check("v3 vehicles expiring within 60 days",
              s == 200 and any(v["id"] == veh_id for v in d["items"]), str(d)[:200])
        s, d = a.req("POST", "/api/v2/govt/vehicles/%d/remind" % veh_id, {})
        check("v3 vehicle expiry reminder scheduled", s == 200 and d.get("job_id"), str(d)[:200])
        s, d = a.req("DELETE", "/api/v2/govt/vehicles/%d" % veh_id, {})
        check("v3 delete vehicle", s == 200, str(s))

        # ---- v3: family records (392/393/394) + expat (400) ----
        s, d = a.req("POST", "/api/v2/govt/family-records",
                     {"record_type": "marriage", "person_name": "Karim & Sultana",
                      "record_date": "2024-05-01", "ref_number": "M-1234"})
        check("v3 create family record", s == 201, str(d)[:200])
        fr_id = d["item"]["id"]
        s, d = a.req("POST", "/api/v2/govt/family-records", {"record_type": "birth", "person_name": "X"})
        check("v3 bad record_type -> 400", s == 400, str(s))
        s, d = a.req("DELETE", "/api/v2/govt/family-records/%d" % fr_id, {})
        check("v3 delete family record", s == 200, str(s))
        s, d = a.req("POST", "/api/v2/govt/expat",
                     {"country": "Saudi Arabia", "bmet_reg_no": "BMET-123",
                      "status": "preparing"})
        check("v3 create expat record with default checklist",
              s == 201 and any(st["title"] == "BMET registration" for st in d["item"]["steps"]), str(d)[:200])
        ex_id = d["item"]["id"]
        s, d = a.req("PUT", "/api/v2/govt/expat/%d" % ex_id, {"status": "abroad"})
        check("v3 update expat status", s == 200 and d["item"]["status"] == "abroad", str(d)[:200])
        s, d = a.req("DELETE", "/api/v2/govt/expat/%d" % ex_id, {})
        check("v3 delete expat record", s == 200, str(s))

        # ---- v3: pension (387) ----
        s, d = a.req("POST", "/api/v2/govt/pension",
                     {"person_name": "Karim", "service_years": 25, "last_basic_pay": 40000,
                      "monthly_received": 20000, "status": "active"})
        check("v3 create pension record (no formula, figures user-entered)", s == 201, str(d)[:200])
        pen_id = d["item"]["id"]
        s, d = a.req("POST", "/api/v2/govt/pension/%d/checks" % pen_id,
                     {"month": "2027-01", "amount_received": 20000, "status": "received"})
        check("v3 add pension monthly check", s == 201, str(d)[:200])
        s, d = a.req("GET", "/api/v2/govt/pension/%d/checks" % pen_id)
        check("v3 list pension checks", s == 200 and len(d["items"]) == 1, str(d)[:200])
        s, d = a.req("DELETE", "/api/v2/govt/pension/%d" % pen_id, {})
        check("v3 delete pension record", s == 200, str(s))

        # ---- v3: expiring summary + AI intents ----
        s, d = a.req("POST", "/api/v2/govt/docs",
                     {"doc_type": "nid", "status": "received", "expiry_date": "2027-01-15",
                      "ref_number": "NID-99", "notes": "v3 expiring test"})
        check("v3 create soon-expiring doc", s == 201 and d["doc"]["doc_type"] == "nid", str(d)[:200])
        s, d = a.req("GET", "/api/v2/govt/expiring")
        check("v3 expiring summary lists soon-expiring NID",
              s == 200 and "nid" in [i["type"] for i in d["documents"]], str(d)[:200])
        s, d = a.req("GET", "/api/v2/govt/checklist?doc_type=visa")
        check("v3 checklist has 25 types, visa entry has required docs + verify note",
              s == 200 and len(d["checklist"]) == 25
              and any(c["type"] == "visa" and len(c["required_docs"]) >= 1 for c in d["checklist"])
              and d["verify_en"], str(d)[:200])
        s, d = a.req("POST", "/api/ai/chat",
                     {"message": "add a court case GR-999/2026 at Dhaka Court hearing on 2027-03-01"})
        check("v3 AI case preview", s == 200 and d.get("preview", {}).get("kind") == "govt_case_create", str(d)[:300])
        token = d["preview"]["token"]
        s, d = a.req("POST", "/api/ai/approve", {"token": token})
        check("v3 approve case creates it", s == 200 and d.get("executed") and d["result"].get("case_id"), (s, d))
        s, d = a.req("POST", "/api/ai/chat", {"message": "list my government documents expiring"})
        check("v3 AI expiring reply lists soon-expiring NID",
              s == 200 and "nid" in (d.get("reply") or "").lower(), str(d)[:300])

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
