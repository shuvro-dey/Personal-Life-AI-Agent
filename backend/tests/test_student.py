#!/usr/bin/env python3
"""Standalone test for the student v2 module. Stdlib only.
Copies app/ to /tmp, fresh DB, starts server on PORT=18112, exercises every
student route + negatives + AI intents through /api/ai/chat. Prints PASS n/n.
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

SRC = os.path.expanduser("~/workspace/goals/personal-life-ai-assistant-social-media-app/app")
DST = "/tmp/v2test_student"
PORT = 18112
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
        s, d = req(anon, "GET", "/api/v2/student/summary")
        check("unauth summary -> 401", s == 401, (s, d))

        c1 = make_client()
        csrf1 = register_login(c1, "Student One", "stu1@test.local")
        c2 = make_client()
        csrf2 = register_login(c2, "Student Two", "stu2@test.local")

        s, d = req(c1, "GET", "/api/v2")
        check("manifest lists student", s == 200 and any(m["slug"] == "student" for m in d.get("modules", [])), d)
        s, d = req(c1, "GET", "/api/v2/student/summary")
        check("summary ok", s == 200 and d.get("syllabus_total") == 0, (s, d))

        # ---- syllabus ----
        s, d = req(c1, "POST", "/api/v2/student/syllabus",
                   {"subject": "Physics", "chapter": "Mechanics", "exam_date": "2026-12-20"}, csrf1)
        check("create syllabus", s == 201, (s, d))
        sy1 = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/student/syllabus",
                   {"subject": "Physics", "chapter": "Optics"}, csrf1)
        check("create syllabus 2", s == 201, (s, d))
        sy2 = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/student/syllabus", {"subject": "Physics"}, csrf1)
        check("syllabus missing chapter -> 400", s == 400, (s, d))
        s, d = req(c1, "GET", "/api/v2/student/syllabus")
        check("list syllabus", s == 200 and len(d["items"]) == 2, (s, d))
        s, d = req(c1, "PUT", "/api/v2/student/syllabus/%d" % sy1, {"status": "done"}, csrf1)
        check("update syllabus status", s == 200 and d["item"]["status"] == "done", (s, d))
        s, d = req(c2, "PUT", "/api/v2/student/syllabus/%d" % sy1, {"status": "done"}, csrf2)
        check("other user syllabus update -> 403", s == 403, (s, d))
        s, d = req(c1, "GET", "/api/v2/student/revision-plan?exam_date=2026-12-20&subject=Physics")
        check("revision plan 1/3/7/14d", s == 200 and len(d["plan"]) >= 1
              and any(p["round_no"] == 3 for p in d["plan"]), (s, d))

        # ---- exams + plan ----
        s, d = req(c1, "POST", "/api/v2/student/exams",
                   {"title": "Physics Final", "subject": "Physics", "exam_date": "2026-12-20"}, csrf1)
        check("create exam (user date)", s == 201 and d["exam"]["days_left"] > 0, (s, d))
        ex_id = d["exam"]["id"]
        s, d = req(c1, "POST", "/api/v2/student/exams", {"title": "No date"}, csrf1)
        check("exam missing date -> 400", s == 400, (s, d))
        s, d = req(c1, "GET", "/api/v2/student/exams")
        check("list exams", s == 200 and len(d["items"]) == 1, (s, d))
        s, d = req(c1, "GET", "/api/v2/student/exams/%d/plan" % ex_id)
        check("exam plan from chapters", s == 200 and d["remaining_chapters"] == 1 and len(d["plan"]) >= 1, (s, d))
        s, d = req(c2, "GET", "/api/v2/student/exams/%d/plan" % ex_id)
        check("other user exam plan -> 403", s == 403, (s, d))

        # ---- revisions ----
        s, d = req(c1, "POST", "/api/v2/student/revisions",
                   {"subject": "Physics", "chapter": "Optics", "review_date": "2026-12-05"}, csrf1)
        check("create revision", s == 201, (s, d))
        rv_id = d["item"]["id"]
        s, d = req(c1, "GET", "/api/v2/student/revisions")
        check("list revisions", s == 200 and len(d["items"]) == 1, (s, d))
        s, d = req(c1, "POST", "/api/v2/student/revisions/%d/done" % rv_id, {}, csrf1)
        check("mark revision done", s == 200 and d["item"]["done"] == 1, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/student/revisions/%d" % rv_id, {}, csrf1)
        check("delete revision", s == 200, (s, d))

        # ---- drafts ----
        s, d = req(c1, "POST", "/api/v2/student/drafts",
                   {"kind": "assignment_outline", "topic": "Photosynthesis in plants"}, csrf1)
        check("assignment outline draft", s == 201 and "DRAFT" in d["draft"]["body"]
              and "Photosynthesis" in d["draft"]["body"], (s, d))
        dr1 = d["draft"]["id"]
        s, d = req(c1, "POST", "/api/v2/student/drafts",
                   {"kind": "lab_report", "topic": "Pendulum experiment", "experiment": "Simple pendulum",
                    "apparatus": "string, bob, stopwatch", "data": "length 1m, period 2s"}, csrf1)
        check("lab report draft", s == 201 and "Simple pendulum" in d["draft"]["body"], (s, d))
        s, d = req(c1, "POST", "/api/v2/student/drafts",
                   {"kind": "thesis_proposal", "topic": "Solar power in rural Bangladesh"}, csrf1)
        check("thesis proposal draft", s == 201, (s, d))
        s, d = req(c1, "POST", "/api/v2/student/drafts", {"kind": "essay", "topic": "x"}, csrf1)
        check("draft bad kind -> 400", s == 400, (s, d))
        s, d = req(c1, "GET", "/api/v2/student/drafts/%d" % dr1)
        check("get draft", s == 200 and d["draft"]["id"] == dr1, (s, d))
        s, d = req(c2, "GET", "/api/v2/student/drafts/%d" % dr1)
        check("other user draft -> 403", s == 403, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/student/drafts/%d" % dr1, {}, csrf1)
        check("delete draft", s == 200, (s, d))

        # ---- citations ----
        s, d = req(c1, "POST", "/api/v2/student/citations",
                   {"style": "apa", "author": "Kahneman, Daniel", "title": "Thinking, Fast and Slow",
                    "year": 2011, "publisher": "Farrar, Straus and Giroux"}, csrf1)
        check("APA citation formatted", s == 201 and d["citation"]["formatted"].startswith("Kahneman, D. (2011)"), (s, d))
        ci1 = d["citation"]["id"]
        s, d = req(c1, "POST", "/api/v2/student/citations",
                   {"style": "mla", "author": "Daniel Kahneman", "title": "Thinking, Fast and Slow",
                    "year": 2011, "publisher": "Farrar, Straus and Giroux"}, csrf1)
        check("MLA citation formatted", s == 201 and d["citation"]["formatted"].startswith("Kahneman, Daniel."), (s, d))
        s, d = req(c1, "POST", "/api/v2/student/citations",
                   {"style": "apa", "author": "X", "title": "T", "year": 999}, csrf1)
        check("citation bad year -> 400", s == 400, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/student/citations/%d" % ci1, {}, csrf1)
        check("delete citation", s == 200, (s, d))

        # ---- scholarships ----
        s, d = req(c1, "POST", "/api/v2/student/scholarships",
                   {"name": "Prime Minister's Scholarship", "deadline": "2026-12-31",
                    "documents": "NID, transcript, photo"}, csrf1)
        check("create scholarship", s == 201, (s, d))
        sc_id = d["item"]["id"]
        s, d = req(c1, "PUT", "/api/v2/student/scholarships/%d" % sc_id, {"status": "applied"}, csrf1)
        check("update scholarship status", s == 200 and d["item"]["status"] == "applied", (s, d))
        s, d = req(c1, "PUT", "/api/v2/student/scholarships/%d" % sc_id, {"status": "bogus"}, csrf1)
        check("scholarship bad status -> 400", s == 400, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/student/scholarships/%d" % sc_id, {}, csrf1)
        check("delete scholarship", s == 200, (s, d))

        # ---- admissions ----
        s, d = req(c1, "POST", "/api/v2/student/admissions",
                   {"institution": "University of Dhaka", "unit": "A", "exam_date": "2027-01-15"}, csrf1)
        check("create admission DU", s == 201, (s, d))
        ad_id = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/student/admissions",
                   {"institution": "BUET", "unit": "", "exam_date": "2027-02-01"}, csrf1)
        check("create admission BUET", s == 201, (s, d))
        s, d = req(c1, "PUT", "/api/v2/student/admissions/%d" % ad_id, {"status": "applied"}, csrf1)
        check("update admission status", s == 200 and d["item"]["status"] == "applied", (s, d))
        s, d = req(c1, "DELETE", "/api/v2/student/admissions/%d" % ad_id, {}, csrf1)
        check("delete admission", s == 200, (s, d))

        # ---- mess ----
        s, d = req(c1, "POST", "/api/v2/student/mess",
                   {"month": "2026-12", "member_name": "Rahim", "amount": 3000, "note": "bazar"}, csrf1)
        check("mess cost 1", s == 201, (s, d))
        me1 = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/student/mess",
                   {"month": "2026-12", "member_name": "Karim", "amount": 3000}, csrf1)
        check("mess cost 2", s == 201, (s, d))
        s, d = req(c1, "GET", "/api/v2/student/mess/summary?month=2026-12")
        check("mess split 3000 each", s == 200 and d["total"] == 6000 and d["per_person_share"] == 3000.0
              and len(d["breakdown"]) == 2, (s, d))
        s, d = req(c1, "POST", "/api/v2/student/mess",
                   {"month": "Dec", "member_name": "X", "amount": 100}, csrf1)
        check("mess bad month -> 400", s == 400, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/student/mess/%d" % me1, {}, csrf1)
        check("delete mess cost", s == 200, (s, d))

        # ---- tuition ----
        s, d = req(c1, "POST", "/api/v2/student/tuition",
                   {"student_name": "Tanvir", "amount": 5000, "month": "2026-12", "paid": 1}, csrf1)
        check("create tuition paid", s == 201, (s, d))
        tu1 = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/student/tuition",
                   {"student_name": "Nusrat", "amount": 4000, "month": "2026-12", "paid": 0}, csrf1)
        check("create tuition unpaid", s == 201, (s, d))
        s, d = req(c1, "GET", "/api/v2/student/tuition/total?month=2026-12")
        check("tuition total 9000/5000", s == 200 and d["total"] == 9000 and d["received"] == 5000
              and d["pending"] == 4000, (s, d))
        s, d = req(c1, "PUT", "/api/v2/student/tuition/%d" % tu1, {"paid": 0}, csrf1)
        check("update tuition paid flag", s == 200 and d["item"]["paid"] == 0, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/student/tuition/%d" % tu1, {}, csrf1)
        check("delete tuition", s == 200, (s, d))

        # ---- attendance / results / weak ----
        s, d = req(c1, "POST", "/api/v2/student/attendance",
                   {"subject": "Physics", "total_classes": 24, "attended": 20}, csrf1)
        check("create attendance 83.3%", s == 201 and abs(d["item"]["pct"] - 83.3) < 0.1, (s, d))
        at_id = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/student/attendance",
                   {"subject": "Math", "total_classes": 10, "attended": 11}, csrf1)
        check("attendance > total -> 400", s == 400, (s, d))
        s, d = req(c1, "PUT", "/api/v2/student/attendance/%d" % at_id, {"attended": 22}, csrf1)
        check("update attendance", s == 200 and d["item"]["attended"] == 22, (s, d))
        s, d = req(c1, "POST", "/api/v2/student/results",
                   {"subject": "Math", "score": 30, "total": 100}, csrf1)
        check("create result 30%", s == 201, (s, d))
        re_id = d["item"]["id"]
        s, d = req(c1, "GET", "/api/v2/student/weak/computed")
        check("weak computed flags Math", s == 200 and any(w["subject"] == "Math" for w in d["weak"]), (s, d))
        s, d = req(c1, "POST", "/api/v2/student/weak",
                   {"subject": "Math", "reason": "weak in algebra", "plan": "2 extra hours daily"}, csrf1)
        check("create weak recovery", s == 201, (s, d))
        wk_id = d["item"]["id"]
        s, d = req(c1, "GET", "/api/v2/student/weak")
        check("list weak", s == 200 and len(d["items"]) == 1, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/student/results/%d" % re_id, {}, csrf1)
        check("delete result", s == 200, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/student/weak/%d" % wk_id, {}, csrf1)
        check("delete weak", s == 200, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/student/attendance/%d" % at_id, {}, csrf1)
        check("delete attendance", s == 200, (s, d))

        # ---- goals + parent report ----
        s, d = req(c1, "POST", "/api/v2/student/goals",
                   {"title": "Graduate 2028", "target_date": "2028-06-01"}, csrf1)
        check("create goal", s == 201, (s, d))
        go_id = d["item"]["id"]
        s, d = req(c1, "GET", "/api/v2/student/parent-report")
        check("parent report real data", s == 200 and d["syllabus_total"] == 2
              and "only data you entered" in d["note"], (s, d))
        s, d = req(c1, "DELETE", "/api/v2/student/goals/%d" % go_id, {}, csrf1)
        check("delete goal", s == 200, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/student/syllabus/%d" % sy2, {}, csrf1)
        check("delete syllabus", s == 200, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/student/exams/%d" % ex_id, {}, csrf1)
        check("delete exam", s == 200, (s, d))

        # ---- v3 generic CRUD (one pass per new resource) ----
        IDS = {}

        def v3_crud(base, payload, upd=None):
            s, d = req(c1, "POST", "/api/v2/student/" + base, payload, csrf1)
            check("v3 create " + base, s == 201 and "item" in d, (s, d))
            if s != 201:
                return None
            rid = d["item"]["id"]
            IDS[base] = rid
            s, d = req(c1, "GET", "/api/v2/student/" + base)
            check("v3 list " + base, s == 200 and any(i["id"] == rid for i in d["items"]), (s, d))
            s, d = req(c1, "GET", "/api/v2/student/" + base + "/%d" % rid)
            check("v3 get " + base, s == 200 and d["item"]["id"] == rid, (s, d))
            if upd:
                s, d = req(c1, "PUT", "/api/v2/student/" + base + "/%d" % rid, upd, csrf1)
                check("v3 update " + base, s == 200, (s, d))
            s, d = req(c2, "GET", "/api/v2/student/" + base + "/%d" % rid)
            check("v3 other-user " + base + " -> 403", s == 403, (s, d))
            return d

        def v3_del(base):
            rid = IDS.get(base)
            if not rid:
                return
            s, d = req(c1, "DELETE", "/api/v2/student/" + base + "/%d" % rid, {}, csrf1)
            check("v3 delete " + base, s == 200, (s, d))

        s, d = req(anon, "GET", "/api/v2/student/notes")
        check("unauth v3 notes -> 401", s == 401, (s, d))
        s, d = req(c1, "POST", "/api/v2/student/notes", {"subject": "Biology"}, csrf1)
        check("v3 notes missing title/body -> 400", s == 400, (s, d))

        v3_crud("notes", {"subject": "Biology", "chapter": "Photosynthesis",
                          "title": "Bio notes",
                          "body": "Photosynthesis is the process by which plants make food. "
                                  "Chlorophyll is the green pigment in leaves. "
                                  "Oxygen is released during photosynthesis. "
                                  "Sunlight is needed for photosynthesis.",
                          "source": "own"}, {"title": "Bio notes v2"})
        v3_crud("board", {"board": "Dhaka", "year": 2024, "subject": "Biology",
                          "chapter": "Photosynthesis", "qtype": "creative", "marks": 10,
                          "question": "Explain photosynthesis.", "times_asked": 3})
        v3_crud("time-plans", {"title": "Bio final", "total_minutes": 180,
                               "total_marks": 100, "reserve_minutes": 15, "plan": []})
        v3_crud("checklists", {"kind": "pre_exam_night", "title": "Night before Bio",
                               "items": [{"text": "Admit card", "done": False}]})
        v3_crud("viva", {"subject": "Biology", "chapter": "Photosynthesis",
                         "question": "Explain: Photosynthesis",
                         "hint": "plants make food",
                         "answer": "Photosynthesis is the process by which plants make food.",
                         "difficulty": "easy"})
        v3_crud("formulas", {"subject": "Math", "chapter": "Algebra",
                             "formula": "(a+b)^2 = a^2+2ab+b^2", "meaning": "square of sum"})
        v3_crud("mistakes", {"subject": "Math", "chapter": "Algebra",
                             "problem": "sign error in (a-b)^2", "cause": "sign",
                             "fix": "remember the minus", "repeat_count": 2})
        v3_crud("diagrams", {"subject": "Biology", "chapter": "Photosynthesis",
                             "title": "Leaf cross-section",
                             "labels": ["cuticle", "palisade"],
                             "steps": "draw outline first"})
        v3_crud("writing", {"kind": "english_freehand", "title": "My school",
                            "topic": "My school",
                            "body": "My school is big. It has many classrooms. "
                                    "I like my school very much."})
        v3_crud("memo", {"subject": "Biology", "title": "Photosynthesis steps",
                         "text": "Light reaction. Dark reaction.",
                         "chunks": ["Light reaction", "Dark reaction"]})
        v3_crud("missed", {"subject": "Math", "topic": "Algebra",
                           "missed_date": "2026-11-20", "homework": "Ex 5.1"})
        v3_crud("circulars", {"institution": "University of Dhaka", "programme": "BSc",
                              "deadline": "2027-01-10", "fee": 1000, "status": "watching"})
        v3_crud("stipends", {"name": "Merit stipend", "amount": 5000,
                             "installment_no": 1, "result_date": "2027-02-01",
                             "status": "applied"})
        v3_crud("study-groups", {"group_name": "Bio group A", "subject": "Biology",
                                 "purpose": "study_group", "members": ["Rahim", "Karim"],
                                 "schedule": "Sat 16:00"})
        v3_crud("travel", {"centre_address": "Dhaka College", "depart_time": "07:00",
                           "arrive_time": "08:00", "transport": "bus", "fare": 50})
        v3_crud("lab-tables", {"experiment": "Pendulum", "subject": "Physics",
                               "columns": ["length", "period"],
                               "rows": [{"length": 1, "period": 2},
                                        {"length": 2, "period": 2.8}]})
        s, d = req(c1, "GET", "/api/v2/student/lab-tables/%d" % IDS["lab-tables"])
        check("lab stats mean length 1.5", s == 200 and abs(d["item"]["stats"]["length"]["mean"] - 1.5) < 0.01, (s, d))
        v3_crud("lit", {"theme": "Solar energy", "paper_title": "Solar in rural BD",
                        "author": "A. Rahman", "year": 2023,
                        "summary": "Solar works well.", "findings": "Cost is the barrier."})
        v3_crud("surveys", {"title": "Study habits",
                            "questions": [{"q": "Hours per day?", "options": ["1", "2", "3"]}],
                            "purpose": "research"})
        v3_crud("survey-responses", {"survey_id": IDS["surveys"], "answers": ["2"]})
        v3_crud("meetings", {"supervisor": "Dr. Alam", "meeting_date": "2026-12-05",
                             "questions": ["Is my topic ok?"], "decisions": "Proceed",
                             "next_steps": "Write chapter 1"})
        v3_crud("projects", {"title": "Group science project", "kind": "group_project",
                             "members": [{"name": "Rahim", "role": "research"}],
                             "milestones": [{"title": "Draft", "due": "2026-12-10",
                                             "status": "todo"}]})
        v3_crud("submissions", {"assignment_title": "Bio assignment 1",
                                "submitted_date": "2026-11-28", "place": "Dept office",
                                "confirmation_no": "RCPT-1"})
        v3_crud("improvement", {"subject": "Math", "prev_score": 40, "prev_total": 100,
                                "target_score": 70, "apply_date": "2027-01-05", "fee": 500})
        v3_crud("library", {"book_title": "Physics for Class 10", "author": "A. Karim",
                            "borrowed_date": "2026-11-20", "due_date": "2026-12-20",
                            "library_name": "College library"})
        v3_crud("hostels", {"name": "Green Mess", "area": "Dhanmondi", "rent": 4000,
                            "food_included": 0, "food_cost": 2500})
        v3_crud("budgets", {"month": "2026-12", "income": 8000,
                            "categories": {"mess": 3000, "transport": 500}})
        s, d = req(c1, "POST", "/api/v2/student/budgets",
                   {"month": "Dec-2026", "income": 8000}, csrf1)
        check("v3 budget bad month -> 400", s == 400, (s, d))
        v3_crud("funds", {"purpose": "Exam fee", "goal_amount": 2000,
                          "saved_amount": 500, "month": "2026-12"})
        v3_crud("tutoring", {"student_name": "Tanvir", "subject": "Math",
                             "class_level": "Class 9", "area": "Dhanmondi",
                             "day": "Sat", "time": "16:00", "fee": 3000})
        v3_crud("transport", {"route": "Dhanmondi to DU", "mode": "bus",
                              "fare": 30, "monthly_cost": 780})
        v3_crud("discounts", {"category": "books", "offer": "10% off at Nilkhet",
                              "provider": "Book House", "valid_until": "2027-06-30"})
        v3_crud("books", {"title": "Physics Guide", "author": "X", "subject": "Physics",
                          "semester": "SSC", "condition": "good", "price": 200,
                          "new_price": 500, "listing_type": "sell"})
        v3_crud("stress", {"plan_date": "2026-12-10", "mood": "okay", "breathing_done": 1})
        v3_crud("weekly", {"week_start": "2026-12-07",
                           "slots": [{"day": "Sat", "time": "16:00", "kind": "study"}]})
        v3_crud("health", {"kind": "sleep", "detail": "Slept 8 hours",
                           "log_date": "2026-12-01", "done": 1})
        v3_crud("wellness", {"kind": "homesick", "entry": "Missed home today.",
                             "mood": 3, "log_date": "2026-12-01"})
        v3_crud("routine", {"group_name": "Bio group A", "day": "Sat",
                            "subject": "Biology", "time": "10:00", "room": "101",
                            "teacher": "Mr. Alam"})
        v3_crud("routine-changes", {"group_name": "Bio group A", "day": "Sat",
                                    "old_subject": "Biology", "new_subject": "Chemistry",
                                    "old_time": "10:00", "new_time": "11:00",
                                    "teacher": "Ms. Begum",
                                    "notice_text": "Class shifted by teacher"})
        v3_crud("internships", {"field": "IT", "institution": "Local NGO",
                                "deadline": "2027-01-15", "status": "watching"})
        s, d = req(c1, "GET", "/api/v2/student/notes/99999")
        check("v3 get missing -> 404", s == 404, (s, d))
        s, d = req(c1, "POST", "/api/v2/student/mcq",
                   {"subject": "Biology", "question": "Q?", "options": ["a"],
                    "answer_idx": 5}, csrf1)
        check("v3 mcq bad answer_idx -> 400", s == 400, (s, d))

        # ---- v3 computed endpoints ----
        s, d = req(c1, "GET", "/api/v2/student/mcq/generate?subject=Biology&count=3")
        check("mcq generate from own notes", s == 200 and len(d["items"]) >= 1
              and len(d["items"][0]["options"]) == 4, (s, d))
        mcq_id = d["items"][0]["id"]
        ans = d["items"][0]["answer_idx"]
        s, d = req(c1, "POST", "/api/v2/student/mcq/%d/attempt" % mcq_id,
                   {"chosen_idx": ans}, csrf1)
        check("mcq attempt correct", s == 200 and d["correct"] is True, (s, d))
        s, d = req(c1, "POST", "/api/v2/student/mcq/%d/attempt" % mcq_id,
                   {"chosen_idx": (ans + 1) % 4}, csrf1)
        check("mcq attempt wrong", s == 200 and d["correct"] is False, (s, d))
        s, d = req(c1, "GET", "/api/v2/student/mcq/scores")
        check("mcq chapter scores", s == 200 and any(x["subject"] == "Biology" for x in d["scores"]), (s, d))
        s, d = req(c1, "GET", "/api/v2/student/mcq/generate?subject=Astronomy&count=3")
        check("mcq generate no notes -> 400", s == 400, (s, d))
        s, d = req(c1, "POST", "/api/v2/student/mcq-attempts",
                   {"mcq_id": mcq_id, "chosen_idx": ans}, csrf1)
        check("mcq attempt via generic create scored", s == 201 and d["item"]["correct"] == 1, (s, d))
        att_id = d["item"]["id"]

        s, d = req(c1, "GET", "/api/v2/student/board-analysis?board=Dhaka")
        check("board analysis by chapter", s == 200 and any(c["chapter"] == "Photosynthesis" for c in d["by_chapter"])
              and len(d["repeated"]) == 1 and "only data you entered" not in str(d), (s, d))
        s, d = req(c1, "POST", "/api/v2/student/time-plans/compute",
                   {"title": "Bio final plan", "total_minutes": 180, "total_marks": 100,
                    "reserve_minutes": 15,
                    "questions": [{"label": "Q1", "marks": 50}, {"label": "Q2", "marks": 50}]}, csrf1)
        check("time plan 165 study minutes", s == 201 and sum(p["minutes"] for p in d["item"]["plan"]) == 165, (s, d))
        s, d = req(c1, "GET", "/api/v2/student/checklists/templates/pre_exam_night")
        check("checklist template pre-exam", s == 200 and any(i["text"] == "Admit card" for i in d["items"]), (s, d))
        s, d = req(c1, "GET", "/api/v2/student/checklists/templates/bogus")
        check("checklist template bad kind -> 400", s == 400, (s, d))
        s, d = req(c1, "POST", "/api/v2/student/viva/generate",
                   {"subject": "Biology", "chapter": "Photosynthesis", "count": 2}, csrf1)
        check("viva generate from notes", s == 201 and len(d["items"]) >= 1, (s, d))
        s, d = req(c1, "GET", "/api/v2/student/notes/gap-finder?subject=Physics")
        check("gap finder flags Mechanics", s == 200 and any(g["chapter"] == "Mechanics" for g in d["gaps"]), (s, d))
        s, d = req(c1, "POST", "/api/v2/student/plagiarism-check",
                   {"text": "Photosynthesis is the process by which plants make food."}, csrf1)
        check("plagiarism check finds own note", s == 201 and d["overlap_pct"] > 0 and len(d["matches"]) >= 1
              and "NOT a real plagiarism service" in d["note"], (s, d))
        s, d = req(c1, "POST", "/api/v2/student/results",
                   {"subject": "Math", "score": 30, "total": 100}, csrf1)
        check("v3 result for analysis", s == 201, (s, d))
        s, d = req(c1, "GET", "/api/v2/student/results/analysis")
        check("results analysis Math 30%", s == 200 and d["overall_avg_pct"] == 30.0
              and d["subjects"][0]["subject"] == "Math", (s, d))
        s, d = req(c1, "GET", "/api/v2/student/lit/gaps")
        check("lit gaps flags Solar energy", s == 200 and any(t["theme"] == "Solar energy" and t["needs_more"] for t in d["themes"]), (s, d))
        s, d = req(c1, "GET", "/api/v2/student/surveys/%d/analysis" % IDS["surveys"])
        check("survey analysis 100% option 2", s == 200 and d["analysis"][0]["options_pct"].get("2") == 100.0, (s, d))
        s, d = req(c1, "GET", "/api/v2/student/budgets/summary?month=2026-12")
        check("budget summary 8000-3500", s == 200 and d["income"] == 8000 and d["spent_planned"] == 3500
              and d["remaining"] == 4500, (s, d))
        s, d = req(c1, "GET", "/api/v2/student/hostels/compare")
        check("hostel compare monthly 6500", s == 200 and d["hostels"][0]["monthly_total"] == 6500, (s, d))
        s, d = req(c1, "GET", "/api/v2/student/transport/compare")
        check("transport compare cheapest bus", s == 200 and d["cheapest_mode"].get("Dhanmondi to DU") == "bus", (s, d))
        s, d = req(c1, "GET", "/api/v2/student/books/compare")
        check("books compare saves 300", s == 200 and d["avg_saved"] == 300.0, (s, d))

        s, d = req(c1, "POST", "/api/v2/student/exams",
                   {"title": "Biology Final", "subject": "Biology", "exam_date": "2026-12-20"}, csrf1)
        check("v3 exam for stress plan", s == 201, (s, d))
        ex3 = d["exam"]["id"]
        s, d = req(c1, "POST", "/api/v2/student/stress/plan", {"exam_id": ex3}, csrf1)
        check("stress 7-day plan", s == 201 and len(d["plan"]) == 7, (s, d))
        s, d = req(c1, "GET", "/api/v2/student/weekly/conflicts?week_start=2026-12-07")
        check("weekly conflict tuition vs study", s == 200 and any("Tuition" in c["clash"] for c in d["conflicts"]), (s, d))
        s, d = req(c1, "GET", "/api/v2/student/tutoring/conflicts?day=Sat&time=16:00")
        check("tutoring conflict Sat 16:00", s == 200 and d["free"] is False and len(d["conflicts"]) == 1, (s, d))
        s, d = req(c1, "GET", "/api/v2/student/tutoring/conflicts?day=Sun&time=16:00")
        check("tutoring free Sun 16:00", s == 200 and d["free"] is True, (s, d))
        s, d = req(c1, "POST", "/api/v2/student/routine-changes/%d/accept" % IDS["routine-changes"], {}, csrf1)
        check("routine change accepted", s == 200 and "Chemistry" in d["summary"], (s, d))
        s, d = req(c1, "GET", "/api/v2/student/routine")
        check("routine now has Chemistry 11:00", s == 200 and any(i["subject"] == "Chemistry" and i["time"] == "11:00" for i in d["items"]), (s, d))
        s, d = req(c1, "POST", "/api/v2/student/routine-changes/%d/accept" % IDS["routine-changes"], {}, csrf1)
        check("routine accept twice -> 400", s == 400, (s, d))
        s, d = req(c1, "GET", "/api/v2/student/answer-guide?marks=10")
        check("answer guide creative parts", s == 200 and len(d["creative_parts"]) == 4, (s, d))
        s, d = req(c1, "POST", "/api/v2/student/writing/%d/check" % IDS["writing"], {}, csrf1)
        check("writing check counts words", s == 200 and d["feedback"]["words"] > 0, (s, d))

        # ---- 502 routine change from a pasted teacher message (named group only) ----
        s, d = req(c1, "POST", "/api/v2/student/routine-changes/from-message",
                   {"group_name": "No such group", "message": "Chemistry instead of Physics on Saturday."}, csrf1)
        check("502 unnamed group rejected", s == 400, (s, d))
        s, d = req(c1, "POST", "/api/v2/student/routine-changes/from-message",
                   {"group_name": "Bio group A",
                    "message": "Chemistry instead of Physics on Saturday. New time 12:00, room 202."}, csrf1)
        check("502 message parsed to pending change", s == 201
              and d["change"]["new_subject"] == "Chemistry"
              and d["change"]["old_subject"] == "Physics"
              and d["change"]["new_time"] == "12:00"
              and d["change"]["old_time"] == "11:00"
              and d["diff"]["day"] == "Sat", (s, d))
        _rc = d["change"]["id"]
        s, d = req(c1, "POST", "/api/v2/student/routine-changes/%d/accept" % _rc, {}, csrf1)
        check("502 accept applies routine + calendar event", s == 200
              and "Chemistry" in d["summary"] and d.get("calendar_event_id"), (s, d))

        # ---- 511 answer-script coach (text only, no handwriting) ----
        ans = ("Introduction: photosynthesis is how plants make food.\n\n"
               "First, chlorophyll in the leaves captures sunlight and the plant makes glucose.\n\n"
               "Second, the diagram of the leaf shows the stomata where gas exchange happens.\n\n"
               "In conclusion, plants make their own food using sunlight.")
        s, d = req(c1, "POST", "/api/v2/student/answer-coach",
                   {"text": ans, "total_marks": 10}, csrf1)
        check("511 answer coach structure", s == 200 and d["paragraphs"] == 4
              and "diagram" in d["diagrams_mentioned"]
              and "NOT assessed" in d.get("note_en", ""), (s, d))
        s, d = req(c1, "GET", "/api/v2/student/answer-guide?marks=4")
        check("511 answer guide still works", s == 200 and len(d["creative_parts"]) == 4, (s, d))

        # ---- 514 English writing coach (shared checker + explanations) ----
        s, d = req(c1, "POST", "/api/v2/student/writing-coach",
                   {"text": "This is is a test. hello world, i like my school very much.", "lang": "en"}, csrf1)
        check("514 coach finds issues + fixed text", s == 200
              and any(i["kind"] == "grammar" for i in d["issues"])
              and d.get("fixed_text") and d["fixed_text"].startswith("This is a test."), (s, d))
        s, d = req(c1, "POST", "/api/v2/student/writing-coach",
                   {"text": "My school is big. It is very nice.", "lang": "en", "save": True,
                    "title": "Coach draft"}, csrf1)
        check("514 coach save stores corrected draft", s == 200 and d.get("saved_id"), (s, d))
        _wc = d.get("saved_id")
        s, d = req(c1, "DELETE", "/api/v2/student/writing/%d" % _wc, {}, csrf1)
        check("514 coach draft delete", s == 200, (s, d))

        # ---- 515 Bangla essay outline (structure, not memorised text) ----
        s, d = req(c1, "POST", "/api/v2/student/essay-outline",
                   {"topic": "বাংলাদেশের নদী", "points": "গুরুত্ব, সমস্যা, সমাধান"}, csrf1)
        check("515 essay outline BN structure", s == 201
              and "ভূমিকা" in d["draft"]["body"] and "উপসংহার" in d["draft"]["body"]
              and "গুরুত্ব" in d["draft"]["body"], (s, d))
        _eo = d["draft"]["id"]
        s, d = req(c1, "DELETE", "/api/v2/student/drafts/%d" % _eo, {}, csrf1)
        check("515 essay draft delete", s == 200, (s, d))

        # ---- 523 study-group coordinator (named group only) ----
        s, d = req(c1, "POST", "/api/v2/student/study-groups/%d/coordinate" % IDS["study-groups"],
                   {"availability": [{"member": "Rahim", "days": ["Sat", "Sun"], "times": ["16:00"]},
                                     {"member": "Karim", "days": ["Sat"], "times": ["16:00", "17:00"]}],
                    "chapters": ["Algebra", "Geometry", "Trigonometry"]}, csrf1)
        check("523 best slot Sat 16:00 + chapter split", s == 200
              and d["best_slots"] == [{"day": "Sat", "time": "16:00"}]
              and d["chapter_split"][0] == {"chapter": "Algebra", "assigned_to": "Rahim"}
              and d["chapter_split"][2]["assigned_to"] == "Rahim", (s, d))

        # ---- 587 peer finder inside the named group ----
        s, d = req(c1, "POST", "/api/v2/student/study-groups/%d/peers" % IDS["study-groups"],
                   {"name": "Tanvir", "subject": "Physics", "availability": "Sat 16:00"}, csrf1)
        check("587 peer add in named group", s == 201, (s, d))
        s, d = req(c1, "GET", "/api/v2/student/study-groups/%d/peers" % IDS["study-groups"])
        check("587 peers board scoped to group", s == 200
              and any(p["name"] == "Tanvir" for p in d["peers"])
              and "Rahim" in d["members"], (s, d))

        # ---- 593 class-notes sharing (named class group only) ----
        s, d = req(c1, "POST", "/api/v2/student/notes",
                   {"subject": "Biology", "title": "Photosynthesis notes",
                    "body": "Plants make food using sunlight, water and carbon dioxide."}, csrf1)
        check("593 note create", s == 201, (s, d))
        _nt = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/student/study-groups/%d/share-note" % IDS["study-groups"],
                   {"note_id": _nt, "shared_by": "Rahim"}, csrf1)
        check("593 share to study group rejected", s == 400, (s, d))
        s, d = req(c1, "POST", "/api/v2/student/study-groups",
                   {"group_name": "Class 10-A", "subject": "Biology", "purpose": "class_group",
                    "members": ["Rahim", "Karim"]}, csrf1)
        check("593 class group create", s == 201, (s, d))
        _cg = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/student/study-groups/%d/share-note" % _cg,
                   {"note_id": _nt, "shared_by": "Rahim"}, csrf1)
        check("593 share draft preview", s == 201 and d["share"]["status"] == "draft"
              and d["preview"]["group"] == "Class 10-A"
              and d["preview"]["note"] == "Photosynthesis notes", (s, d))
        _sh = d["share"]["id"]
        s, d = req(c1, "POST", "/api/v2/student/study-groups/%d/share-note/%d/approve" % (_cg, _sh), {}, csrf1)
        check("593 share approve", s == 200 and d["share"]["status"] == "approved", (s, d))
        s, d = req(c1, "DELETE", "/api/v2/student/study-groups/%d" % _cg, {}, csrf1)
        check("593 class group delete", s == 200, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/student/notes/%d" % _nt, {}, csrf1)
        check("593 note delete", s == 200, (s, d))

        # ---- 576 roommate board (user-entered listings) ----
        s, d = req(c1, "POST", "/api/v2/student/roommates",
                   {"name": "Rahim", "area": "Dhanmondi", "budget": 4000, "campus": "DU",
                    "looking_for": "quiet, non-smoker"}, csrf1)
        check("576 roommate add", s == 201, (s, d))
        _rm = d["item"]["id"]
        s, d = req(c1, "GET", "/api/v2/student/roommates/match?area=dhanmondi&max_budget=5000")
        check("576 roommate match in budget", s == 200
              and any(r["name"] == "Rahim" for r in d["items"]), (s, d))
        s, d = req(c1, "GET", "/api/v2/student/roommates/match?max_budget=3000")
        check("576 roommate match over budget excluded", s == 200
              and not any(r["name"] == "Rahim" for r in d["items"]), (s, d))
        s, d = req(c1, "DELETE", "/api/v2/student/roommates/%d" % _rm, {}, csrf1)
        check("576 roommate delete", s == 200, (s, d))

        # ---- 582 metro fare (verified DTCA chart) ----
        s, d = req(c1, "GET", "/api/v2/student/transport/metro-fare?from=" + urllib.parse.quote("Uttara North") + "&to=Motijheel")
        check("582 metro full line 100, monthly 5200", s == 200 and d["fare"] == 100
              and d["monthly_estimate"] == 5200.0, (s, d))
        s, d = req(c1, "GET", "/api/v2/student/transport/metro-fare?from=" + urllib.parse.quote("Uttara North") + "&to=Motijheel&pass=1")
        check("582 metro pass fare 90, monthly 4680", s == 200 and d["pass_fare"] == 90.0
              and d["monthly_estimate"] == 4680.0, (s, d))
        s, d = req(c1, "GET", "/api/v2/student/transport/metro-fare?from=Farmgate&to=Motijheel")
        check("582 metro Farmgate-Motijheel 30", s == 200 and d["fare"] == 30, (s, d))
        s, d = req(c1, "GET", "/api/v2/student/transport/metro-fare?from=Kamalapur&to=Motijheel")
        check("582 metro Kamalapur warning", s == 200 and d["fare"] == 20
              and d.get("kamalapur_warning"), (s, d))
        s, d = req(c1, "GET", "/api/v2/student/transport/metro-fare?from=Nowhere&to=Motijheel")
        check("582 metro bad station 400", s == 400, (s, d))

        # ---- 583 student discounts (expiry + category match) ----
        s, d = req(c1, "POST", "/api/v2/student/discounts",
                   {"category": "food", "offer": "20% off lunch", "provider": "Canteen",
                    "valid_until": "2026-12-03"}, csrf1)
        check("583 discount add", s == 201, (s, d))
        _dc = d["item"]["id"]
        s, d = req(c1, "GET", "/api/v2/student/discounts/expiring?days=7")
        check("583 expiring within 7 days", s == 200
              and any(i["id"] == _dc for i in d["items"]), (s, d))
        s, d = req(c1, "POST", "/api/v2/student/discounts/match", {"categories": ["food"]}, csrf1)
        check("583 match by category", s == 200
              and any(i["id"] == _dc for i in d["items"]), (s, d))
        s, d = req(c1, "POST", "/api/v2/student/discounts/match", {"categories": ["software"]}, csrf1)
        check("583 no match other category", s == 200
              and not any(i["id"] == _dc for i in d["items"]), (s, d))
        s, d = req(c1, "DELETE", "/api/v2/student/discounts/%d" % _dc, {}, csrf1)
        check("583 discount delete", s == 200, (s, d))

        # ---- v3 new draft kinds (DRAFTS, never auto-submitted) ----
        s, d = req(c1, "POST", "/api/v2/student/drafts",
                   {"kind": "research_section", "topic": "Solar power", "section": "Abstract"}, csrf1)
        check("research section draft", s == 201 and "Research paper" in d["draft"]["body"], (s, d))
        s, d = req(c1, "POST", "/api/v2/student/drafts",
                   {"kind": "teacher_message", "topic": "Leave", "recipient": "Mr. Alam",
                    "purpose": "Sick leave for 2 days"}, csrf1)
        check("teacher message draft", s == 201 and "Sick leave" in d["draft"]["body"], (s, d))
        s, d = req(c1, "POST", "/api/v2/student/drafts",
                   {"kind": "landlord_message", "topic": "Repair",
                    "purpose": "Water problem in bathroom"}, csrf1)
        check("landlord message draft", s == 201 and "Water problem" in d["draft"]["body"], (s, d))
        s, d = req(c1, "POST", "/api/v2/student/drafts",
                   {"kind": "fyp_proposal", "topic": "Smart attendance"}, csrf1)
        check("fyp proposal draft", s == 201 and "Final year project proposal" in d["draft"]["body"], (s, d))

        # ---- v3 scheduler (HTTP) ----
        import datetime as _dt
        future = (_dt.datetime.utcnow() + _dt.timedelta(hours=2)).strftime("%Y-%m-%d %H:%M:%S")
        s, d = req(c1, "POST", "/api/v2/student/revisions",
                   {"subject": "Biology", "chapter": "Genetics", "review_date": "2026-12-05"}, csrf1)
        check("v3 revision for reminder", s == 201, (s, d))
        rv3 = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/student/reminders/schedule",
                   {"kind": "student_revision_reminder", "ref_id": rv3,
                    "run_at": future, "repeat": "once"}, csrf1)
        check("schedule revision reminder", s == 201 and d.get("job_id"), (s, d))
        job1 = d["job_id"]
        s, d = req(c1, "POST", "/api/v2/student/reminders/schedule",
                   {"kind": "student_assignment_deadline", "title": "Bio assignment",
                    "due_date": "2026-12-15", "run_at": future}, csrf1)
        check("schedule assignment deadline", s == 201 and d.get("job_id"), (s, d))
        job2 = d["job_id"]
        s, d = req(c1, "POST", "/api/v2/student/reminders/schedule",
                   {"kind": "student_exam_countdown", "ref_id": ex3, "run_at": future}, csrf1)
        check("schedule exam countdown", s == 201 and d.get("job_id"), (s, d))
        job3 = d["job_id"]
        s, d = req(c1, "POST", "/api/v2/student/reminders/schedule",
                   {"kind": "student_library_return", "ref_id": IDS["library"],
                    "run_at": future}, csrf1)
        check("schedule library return", s == 201 and d.get("job_id"), (s, d))
        job4 = d["job_id"]
        s, d = req(c2, "POST", "/api/v2/student/reminders/schedule",
                   {"kind": "student_revision_reminder", "ref_id": rv3,
                    "run_at": future}, csrf2)
        check("schedule other-user ref -> 403", s == 403, (s, d))
        s, d = req(c1, "POST", "/api/v2/student/reminders/schedule",
                   {"kind": "bogus_kind", "run_at": future}, csrf1)
        check("schedule bad kind -> 400", s == 400, (s, d))
        s, d = req(c1, "POST", "/api/v2/student/reminders/schedule",
                   {"kind": "student_exam_countdown", "ref_id": ex3,
                    "run_at": "2020-01-01 00:00:00"}, csrf1)
        check("schedule past run_at -> 400", s == 400, (s, d))
        s, d = req(c1, "GET", "/api/scheduler/jobs")
        check("scheduler jobs list has 4", s == 200 and len([j for j in d["jobs"] if j["id"] in (job1, job2, job3, job4)]) == 4, (s, d))
        for jid in (job1, job2, job3, job4):
            s, d = req(c1, "DELETE", "/api/scheduler/jobs/%d" % jid, {}, csrf1)
            check("delete scheduler job %d" % jid, s == 200, (s, d))

        # ---- v3 AI intents + approve ----
        s, d = req(c1, "POST", "/api/v2/student/syllabus",
                   {"subject": "Biology", "chapter": "Genetics"}, csrf1)
        check("v3 syllabus Genetics for revision AI", s == 201, (s, d))
        s, d = req(c1, "POST", "/api/ai/chat",
                   {"message": "make mcq from my notes on Biology"}, csrf1)
        check("AI mcq preview", s == 200 and d.get("preview", {}).get("kind") == "student_mcq_generate", (s, d))
        token = d["preview"]["token"]
        s, d = req(c1, "POST", "/api/ai/approve", {"token": token}, csrf1)
        check("approve mcq generates rows", s == 200 and d.get("executed") and d["result"].get("count", 0) >= 1, (s, d))
        s, d = req(c1, "POST", "/api/ai/chat",
                   {"message": "schedule revision 2026-12-20"}, csrf1)
        check("AI revision preview", s == 200 and d.get("preview", {}).get("kind") == "student_revision_create", (s, d))
        token = d["preview"]["token"]
        s, d = req(c1, "POST", "/api/ai/approve", {"token": token}, csrf1)
        check("approve revision creates 1/3/7/14 plan", s == 200 and d.get("executed") and d["result"].get("count", 0) >= 4, (s, d))
        s, d = req(c1, "POST", "/api/ai/chat", {"message": "viva question Biology"}, csrf1)
        check("AI viva question reply", s == 200 and "Viva question" in d.get("reply", ""), (s, d))

        # ---- v3 cleanup ----
        for base in ("notes", "board", "time-plans", "checklists", "viva", "formulas",
                     "mistakes", "diagrams", "writing", "memo", "missed", "circulars",
                     "stipends", "study-groups", "travel", "lab-tables", "lit", "surveys",
                     "survey-responses", "meetings", "projects", "submissions",
                     "improvement", "library", "hostels", "budgets", "funds", "tutoring",
                     "transport", "discounts", "books", "stress", "weekly", "health",
                     "wellness", "routine", "routine-changes", "internships"):
            v3_del(base)
        s, d = req(c1, "DELETE", "/api/v2/student/mcq-attempts/%d" % att_id, {}, csrf1)
        check("v3 delete mcq attempt", s == 200, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/student/mcq/%d" % mcq_id, {}, csrf1)
        check("v3 delete mcq", s == 200, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/student/exams/%d" % ex3, {}, csrf1)
        check("v3 delete exam", s == 200, (s, d))

        # ---- scheduler smoke test (executor in-process) ----
        past = (_dt.datetime.utcnow() - _dt.timedelta(minutes=1)).strftime("%Y-%m-%d %H:%M:%S")
        _code = (
            "import sys\n"
            "sys.path.insert(0, '.')\n"
            "import db\n"
            "from modules._common import schedule_job\n"
            "import scheduler\n"
            "conn = db.get_conn()\n"
            "uid = conn.execute(\"SELECT id FROM users WHERE email='stu1@test.local'\").fetchone()[0]\n"
            "ex = conn.execute(\"SELECT id FROM stu_exams WHERE user_id=? ORDER BY id DESC LIMIT 1\", (uid,)).fetchone()\n"
            "if ex is None:\n"
            "    cur = conn.execute(\"INSERT INTO stu_exams (user_id, title, subject, exam_date) VALUES (?, 'Smoke Exam', 'Math', '2026-12-25')\", (uid,))\n"
            "    conn.commit()\n"
            "    ex = (cur.lastrowid,)\n"
            "jid = schedule_job(conn, uid, 'student_exam_countdown', {'exam_id': ex[0]}, '%s', 'once')\n"
            "conn.commit()\n"
            "ran, failed = scheduler.run_due_once()\n"
            "n = conn.execute(\"SELECT COUNT(*) FROM reminders WHERE user_id=? AND title LIKE 'Exam in%%'\", (uid,)).fetchone()[0]\n"
            "print('SCHED', ran, failed, n)\n"
            "sys.exit(0 if (failed == 0 and n >= 1) else 1)\n" % past
        )
        _r = subprocess.run([sys.executable, "-c", _code], cwd=DST,
                            capture_output=True, text=True, timeout=90)
        check("scheduler executor in-process (exam countdown -> reminder)",
              _r.returncode == 0, _r.stdout + _r.stderr[-500:])


        # ---- AI intents via /api/ai/chat + approve ----
        s, d = req(c1, "POST", "/api/ai/chat",
                   {"message": "my exam is on 2026-12-25 Chemistry"}, csrf1)
        check("AI exam preview", s == 200 and d.get("preview", {}).get("kind") == "student_exam_create", (s, d))
        token = d["preview"]["token"]
        s, d = req(c1, "POST", "/api/ai/approve", {"token": token}, csrf1)
        check("approve exam creates exam", s == 200 and d.get("executed") and d["result"].get("exam_id"), (s, d))
        s, d = req(c1, "POST", "/api/ai/chat",
                   {"message": 'cite "Thinking, Fast and Slow" by Daniel Kahneman (2011)'}, csrf1)
        check("AI citation preview", s == 200 and d.get("preview", {}).get("kind") == "student_citation_create", (s, d))
        token = d["preview"]["token"]
        s, d = req(c1, "POST", "/api/ai/approve", {"token": token}, csrf1)
        check("approve citation formats APA", s == 200 and d.get("executed")
              and d["result"].get("formatted", "").startswith("Kahneman, D. (2011)"), (s, d))
        s, d = req(c1, "POST", "/api/ai/chat", {"message": "attendance Chemistry 18/20"}, csrf1)
        check("AI attendance preview", s == 200 and d.get("preview", {}).get("kind") == "student_attendance_add", (s, d))
        token = d["preview"]["token"]
        s, d = req(c1, "POST", "/api/ai/approve", {"token": token}, csrf1)
        check("approve attendance adds row", s == 200 and d.get("executed") and d["result"].get("attendance_id"), (s, d))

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
