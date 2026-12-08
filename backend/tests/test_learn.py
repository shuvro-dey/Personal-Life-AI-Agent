#!/usr/bin/env python3
"""Standalone test for the learn v2 module. Stdlib only.
Copies app/ to /tmp, fresh DB, starts server on PORT=18111, exercises every
learn route + negatives + AI intents through /api/ai/chat. Prints PASS n/n.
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
from datetime import datetime

SRC = os.path.expanduser("~/workspace/goals/personal-life-ai-assistant-social-media-app/app")
DST = "/tmp/v2test_learn"
PORT = 18111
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
        s, d = req(anon, "GET", "/api/v2/learn/summary")
        check("unauth summary -> 401", s == 401, (s, d))

        c1 = make_client()
        csrf1 = register_login(c1, "Learner One", "learn1@test.local")
        c2 = make_client()
        csrf2 = register_login(c2, "Learner Two", "learn2@test.local")

        s, d = req(c1, "GET", "/api/v2")
        check("manifest lists learn", s == 200 and any(m["slug"] == "learn" for m in d.get("modules", [])), d)
        s, d = req(c1, "GET", "/api/v2/learn/summary")
        check("summary ok", s == 200 and d.get("decks") == 0, (s, d))

        # ---- decks & cards ----
        s, d = req(c1, "POST", "/api/v2/learn/decks", {"title": "Biology", "subject": "Science"}, csrf1)
        check("create deck 201", s == 201 and d.get("deck", {}).get("title") == "Biology", (s, d))
        deck_id = d["deck"]["id"]
        s, d = req(c1, "POST", "/api/v2/learn/decks", {"title": ""}, csrf1)
        check("create deck empty title -> 400", s == 400, (s, d))
        s, d = req(c1, "GET", "/api/v2/learn/decks")
        check("list decks", s == 200 and len(d["items"]) == 1, (s, d))
        s, d = req(c2, "GET", "/api/v2/learn/decks/%d/cards" % deck_id)
        check("other user deck cards -> 403/404", s in (403, 404), (s, d))
        s, d = req(c1, "GET", "/api/v2/learn/decks/99999/cards")
        check("missing deck -> 404", s == 404, (s, d))
        s, d = req(c1, "POST", "/api/v2/learn/decks/%d/cards" % deck_id,
                   {"front": "Photosynthesis definition", "back": "Plants make food from sunlight"}, csrf1)
        check("create card 201", s == 201, (s, d))
        card_id = d["card"]["id"]
        s, d = req(c1, "GET", "/api/v2/learn/decks/%d/due" % deck_id)
        check("due cards", s == 200 and len(d["items"]) == 1, (s, d))
        s, d = req(c1, "POST", "/api/v2/learn/cards/%d/review" % card_id, {"rating": 2}, csrf1)
        check("review card SM-2", s == 200 and d["card"]["next_due"] and d["card"]["interval_days"] >= 1, (s, d))
        s, d = req(c1, "POST", "/api/v2/learn/cards/%d/review" % card_id, {"rating": 9}, csrf1)
        check("review bad rating -> 400", s == 400, (s, d))
        s, d = req(c2, "POST", "/api/v2/learn/cards/%d/review" % card_id, {"rating": 2}, csrf2)
        check("other user review -> 403", s == 403, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/learn/cards/%d" % card_id, {}, csrf1)
        check("delete card", s == 200 and d.get("deleted"), (s, d))

        # ---- notes ----
        note1 = ("Photosynthesis is the process by which green plants convert sunlight, water and carbon "
                 "dioxide into glucose and oxygen for growth and energy storage in leaves.")
        note2 = ("Cellular respiration releases energy from glucose inside mitochondria, producing carbon "
                 "dioxide and water while generating adenosine triphosphate for cellular activities.")
        s, d = req(c1, "POST", "/api/v2/learn/notes", {"title": "Photosynthesis", "subject": "Biology", "body": note1}, csrf1)
        check("create note 1", s == 201, (s, d))
        n1 = d["note"]["id"]
        s, d = req(c1, "POST", "/api/v2/learn/notes", {"title": "Respiration", "subject": "Biology", "body": note2}, csrf1)
        check("create note 2", s == 201, (s, d))
        n2 = d["note"]["id"]
        s, d = req(c1, "GET", "/api/v2/learn/notes?q=Photosynthesis")
        check("search notes", s == 200 and len(d["items"]) == 1, (s, d))
        s, d = req(c1, "GET", "/api/v2/learn/notes/%d" % n1)
        check("get note", s == 200 and d["note"]["id"] == n1, (s, d))
        s, d = req(c1, "PUT", "/api/v2/learn/notes/%d" % n1, {"title": "Photosynthesis updated", "subject": "Biology", "body": note1}, csrf1)
        check("update note", s == 200 and d["note"]["title"] == "Photosynthesis updated", (s, d))
        s, d = req(c2, "GET", "/api/v2/learn/notes/%d" % n1)
        check("other user note -> 403", s == 403, (s, d))

        # ---- mock tests (from own notes) ----
        s, d = req(c1, "POST", "/api/v2/learn/mock-tests", {"title": "Bio Mock"}, csrf1)
        check("create mock test from notes", s == 201 and len(d.get("questions", [])) >= 1
              and "answer_index" not in d["questions"][0]
              and "generated draft" in d.get("note", ""), (s, d))
        test_id = d["test_id"]
        s, d = req(c1, "GET", "/api/v2/learn/mock-tests")
        check("list mock tests", s == 200 and len(d["items"]) == 1, (s, d))
        s, d = req(c1, "GET", "/api/v2/learn/mock-tests/%d" % test_id)
        check("get mock test", s == 200 and len(d["questions"]) >= 1, (s, d))
        nq = len(d["questions"])
        s, d = req(c1, "POST", "/api/v2/learn/mock-tests/%d/submit" % test_id,
                   {"answers": [0] * nq}, csrf1)
        check("submit mock test scored", s == 200 and d["total"] == nq and "score" in d, (s, d))
        s, d = req(c1, "POST", "/api/v2/learn/mock-tests/%d/submit" % test_id, {"answers": "nope"}, csrf1)
        check("submit bad answers -> 400", s == 400, (s, d))
        s, d = req(c2, "POST", "/api/v2/learn/mock-tests", {"title": "Empty Mock"}, csrf2)
        check("mock with no notes -> 400", s == 400, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/learn/mock-tests/%d" % test_id, {}, csrf1)
        check("delete mock test", s == 200 and d.get("deleted"), (s, d))

        # ---- syllabus + plan ----
        s, d = req(c1, "POST", "/api/v2/learn/syllabus",
                   {"subject": "Biology", "chapter": "Photosynthesis", "total_parts": 4, "done_parts": 1,
                    "exam_date": "2026-12-20"}, csrf1)
        check("create syllabus", s == 201, (s, d))
        sy_id = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/learn/syllabus",
                   {"subject": "Biology", "chapter": "Respiration", "total_parts": 2}, csrf1)
        check("create syllabus 2", s == 201, (s, d))
        s, d = req(c1, "GET", "/api/v2/learn/syllabus")
        check("list syllabus with pct", s == 200 and len(d["items"]) == 2 and "pct" in d["items"][0], (s, d))
        s, d = req(c1, "PUT", "/api/v2/learn/syllabus/%d" % sy_id, {"done_parts": 3}, csrf1)
        check("update syllabus progress", s == 200 and d["item"]["done_parts"] == 3, (s, d))
        s, d = req(c1, "GET", "/api/v2/learn/plan?exam_date=2026-12-20&subject=Biology")
        check("study plan from own chapters", s == 200 and d["days_left"] > 0 and d["remaining_chapters"] >= 1
              and len(d["plan"]) >= 1, (s, d))
        s, d = req(c1, "GET", "/api/v2/learn/plan")
        check("plan missing date -> 400", s == 400, (s, d))
        s, d = req(c1, "GET", "/api/v2/learn/plan?exam_date=2020-01-01")
        check("plan past date -> 400", s == 400, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/learn/syllabus/%d" % sy_id, {}, csrf1)
        check("delete syllabus", s == 200, (s, d))

        # ---- sessions ----
        s, d = req(c1, "POST", "/api/v2/learn/sessions", {"subject": "Biology", "minutes": 25}, csrf1)
        check("create session", s == 201 and d["session"]["minutes"] == 25, (s, d))
        sess_id = d["session"]["id"]
        s, d = req(c1, "POST", "/api/v2/learn/sessions", {"subject": "Biology", "minutes": 0}, csrf1)
        check("session 0 min -> 400", s == 400, (s, d))
        s, d = req(c1, "GET", "/api/v2/learn/sessions")
        check("list sessions total", s == 200 and d["total_minutes"] == 25, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/learn/sessions/%d" % sess_id, {}, csrf1)
        check("delete session", s == 200, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/learn/decks/%d" % deck_id, {}, csrf1)
        check("delete deck", s == 200, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/learn/notes/%d" % n1, {}, csrf1)
        check("delete note", s == 200, (s, d))

        # ---- AI intents via /api/ai/chat + approve ----
        s, d = req(c1, "POST", "/api/ai/chat",
                   {"message": "make a flashcard front: Photosynthesis definition back: Plants make food from sunlight"}, csrf1)
        check("AI flashcard preview", s == 200 and d.get("preview", {}).get("kind") == "learn_flashcard_create", (s, d))
        token = d["preview"]["token"]
        s, d = req(c1, "POST", "/api/ai/approve", {"token": token}, csrf1)
        check("approve flashcard creates card", s == 200 and d.get("executed") and d["result"].get("card_id"), (s, d))
        s, d = req(c1, "GET", "/api/v2/learn/decks")
        check("approved flashcard deck exists", s == 200 and len(d["items"]) == 1, (s, d))
        s, d = req(c1, "POST", "/api/ai/chat", {"message": "make a mock test"}, csrf1)
        check("AI mock preview", s == 200 and d.get("preview", {}).get("kind") == "learn_mock_create", (s, d))
        token = d["preview"]["token"]
        s, d = req(c1, "POST", "/api/ai/approve", {"token": token}, csrf1)
        check("approve mock creates test", s == 200 and d.get("executed") and d["result"].get("test_id"), (s, d))
        s, d = req(c1, "POST", "/api/ai/chat", {"message": "study plan exam 2026-12-20"}, csrf1)
        check("AI study plan reply (no preview)", s == 200 and d.get("preview") is None and "2026-12-20" in d.get("reply", ""), (s, d))

        # ---- v3: assignments (252) ----
        s, d = req(anon, "GET", "/api/v2/learn/assignments")
        check("v3 unauth assignments -> 401", s == 401, (s, d))
        s, d = req(c1, "POST", "/api/v2/learn/assignments",
                   {"title": "Math homework", "subject": "Math", "due_date": "2027-01-20",
                    "steps": ["Read chapter", "Solve exercises"]}, csrf1)
        check("v3 create assignment 201", s == 201 and len(d["item"]["steps"]) == 2, (s, d))
        asg_id = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/learn/assignments", {"title": "Bad", "due_date": "20-01-2027"}, csrf1)
        check("v3 bad due date -> 400", s == 400, (s, d))
        s, d = req(c1, "POST", "/api/v2/learn/assignments/%d/steps/0/toggle" % asg_id, {}, csrf1)
        check("v3 toggle assignment step", s == 200 and d["item"]["steps"][0]["done"] is True, (s, d))
        s, d = req(c2, "GET", "/api/v2/learn/assignments/%d" % asg_id)
        check("v3 other user assignment -> 403", s == 403, (s, d))
        s, d = req(c1, "POST", "/api/v2/learn/assignments/%d/remind" % asg_id, {}, csrf1)
        check("v3 assignment reminder scheduled",
              s == 200 and d.get("job_id") and d["run_at"] == "2027-01-18 09:00:00", (s, d))
        sys.path.insert(0, DST)
        import scheduler as _sched
        ran, failed = _sched.run_due_once(now=datetime(2027, 1, 18, 10, 0, 0))
        check("v3 scheduler ran learn_assignment_reminder", ran >= 1 and failed == 0, "%s/%s" % (ran, failed))
        s, d = req(c1, "GET", "/api/reminders")
        check("v3 scheduler created assignment reminder",
              s == 200 and any("Assignment due" in (r.get("title") or "") for r in d.get("reminders", [])), (s, d))
        s, d = req(c1, "DELETE", "/api/v2/learn/assignments/%d" % asg_id, {}, csrf1)
        check("v3 delete assignment", s == 200, (s, d))

        # ---- v3: language (255) ----
        s, d = req(c1, "GET", "/api/v2/learn/lang/words")
        check("v3 lang starter words seeded", s == 200 and len(d["items"]) >= 20, (s, d))
        s, d = req(c1, "GET", "/api/v2/learn/lang/daily")
        check("v3 lang daily 10 words", s == 200 and len(d["words"]) == 10, (s, d))
        w0 = d["words"][0]
        s, d = req(c1, "POST", "/api/v2/learn/lang/attempt", {"word_id": w0["id"], "correct": True}, csrf1)
        check("v3 lang attempt recorded", s == 200 and d["correct"] is True, (s, d))
        s, d = req(c1, "POST", "/api/v2/learn/lang/attempt", {"word_id": w0["id"], "correct": "yes"}, csrf1)
        check("v3 lang attempt bad correct -> 400", s == 400, (s, d))
        s, d = req(c1, "GET", "/api/v2/learn/lang/weekly")
        check("v3 lang weekly progress", s == 200 and d["total_words"] >= 20, (s, d))
        s, d = req(c1, "POST", "/api/v2/learn/lang/words", {"word": "diligent", "meaning": "পরিশ্রমী", "example": "She is diligent."}, csrf1)
        check("v3 add own word", s == 201, (s, d))
        wid = d["item"]["id"]
        s, d = req(c1, "DELETE", "/api/v2/learn/lang/words/%d" % wid, {}, csrf1)
        check("v3 delete word", s == 200, (s, d))

        # ---- v3: books (256) ----
        s, d = req(c1, "POST", "/api/v2/learn/books", {"title": "Thinking Fast and Slow", "author": "Kahneman", "rating": 5}, csrf1)
        check("v3 create book 201", s == 201, (s, d))
        book_id = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/learn/books/%d/chapters" % book_id,
                   {"chapter": "Ch 1", "summary_5min": "Two systems.", "summary_detail": "System 1 fast, System 2 slow.",
                    "key_points": ["System 1", "System 2"], "application": "Pause before deciding."}, csrf1)
        check("v3 add book chapter", s == 201 and len(d["item"]["key_points"]) == 2, (s, d))
        s, d = req(c1, "POST", "/api/v2/learn/books/%d/summarise" % book_id,
                   {"text": "System 1 works fast and automatically without much effort or thought. "
                            "System 2 works slowly and deliberately when we need careful thinking. "
                            "People often trust System 1 too much and make avoidable mistakes. "
                            "Thinking carefully and checking our first impression improves decisions."}, csrf1)
        check("v3 extractive book summary", s == 200 and d["kind"] == "extractive" and d["summary_5min"], (s, d))
        s, d = req(c2, "PUT", "/api/v2/learn/books/%d" % book_id, {"title": "Hijack"}, csrf2)
        check("v3 other user update book -> 403", s == 403, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/learn/books/%d" % book_id, {}, csrf1)
        check("v3 delete book", s == 200, (s, d))

        # ---- v3: courses (257) ----
        s, d = req(c1, "POST", "/api/v2/learn/courses",
                   {"title": "Python Basics", "platform": "Coursera", "subject": "Python", "price": 5000, "duration_hours": 20, "has_certificate": True}, csrf1)
        check("v3 create course 1", s == 201, (s, d))
        co1 = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/learn/courses",
                   {"title": "Python Pro", "platform": "Udemy", "subject": "Python", "price": 2000, "duration_hours": 10}, csrf1)
        check("v3 create course 2", s == 201, (s, d))
        co2 = d["item"]["id"]
        s, d = req(c1, "GET", "/api/v2/learn/courses/compare?subject=Python")
        check("v3 compare sorts cheapest first",
              s == 200 and d["items"][0]["title"] == "Python Pro"
              and d["items"][0]["price_per_hour"] == 200.0, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/learn/courses/%d" % co1, {}, csrf1)
        check("v3 delete course 1", s == 200, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/learn/courses/%d" % co2, {}, csrf1)
        check("v3 delete course 2", s == 200, (s, d))

        # ---- 257 course directory + top-3 / 272 lecture directory ----
        s, d = req(c1, "GET", "/api/v2/learn/courses/directory?subject=python&cost=free")
        check("257 directory free python", s == 200 and len(d["items"]) >= 2
              and all(i.get("cost") == "free" for i in d["items"])
              and all("url" in i for i in d["items"]) and "price" not in str(d["items"]), (s, d))
        s, d = req(c1, "GET", "/api/v2/learn/courses/directory?subject=python&level=beginner")
        check("257 directory beginner python", s == 200 and len(d["items"]) >= 2, (s, d))
        s, d = req(c1, "POST", "/api/v2/learn/courses",
                   {"title": "Python Cheap", "platform": "Local", "subject": "python", "price": 100, "level": "beginner"}, csrf1)
        check("257 saved cheap course", s == 201, (s, d))
        _co3 = d["item"]["id"]
        s, d = req(c1, "GET", "/api/v2/learn/courses/top-3?subject=python&level=beginner&budget=500")
        check("257 top-3 free first + within budget",
              s == 200 and len(d["top3"]) == 3 and d["top3"][0].get("cost") == "free"
              and any(i.get("title") == "Python Cheap" for i in d["top3"]), (s, d))
        s, d = req(c1, "DELETE", "/api/v2/learn/courses/%d" % _co3, {}, csrf1)
        check("257 delete cheap course", s == 200, (s, d))
        s, d = req(c1, "GET", "/api/v2/learn/lectures/directory?subject=math")
        check("272 lecture directory easy first",
              s == 200 and len(d["items"]) >= 3 and d["items"][0]["level"] == "beginner"
              and all(i.get("url") for i in d["items"]), (s, d))
        s, d = req(c1, "POST", "/api/v2/learn/lectures/directory/0/save", {}, csrf1)
        check("272 save directory lecture", s == 201, (s, d))
        _lec2 = d["item"]["id"]
        s, d = req(c1, "DELETE", "/api/v2/learn/lectures/%d" % _lec2, {}, csrf1)
        check("272 delete saved lecture", s == 200, (s, d))

        # ---- v3: papers (258) ----
        s, d = req(c1, "POST", "/api/v2/learn/papers",
                   {"title": "Attention Study", "authors": "A. Khan", "year": 2023,
                    "question": "Does attention improve learning?", "findings": "Yes, strongly."}, csrf1)
        check("v3 create paper 201", s == 201, (s, d))
        paper_id = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/learn/papers/%d/explain" % paper_id,
                   {"text": "The experiment tested whether focused attention improves memory retention. "
                            "Participants studied word lists under different attention conditions. "
                            "Results showed a clear advantage for focused attention groups."}, csrf1)
        check("v3 explain paper extractive", s == 200 and len(d["key_sentences"]) >= 1, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/learn/papers/%d" % paper_id, {}, csrf1)
        check("v3 delete paper", s == 200, (s, d))

        # ---- v3: children (259) + roadmaps (260) ----
        s, d = req(c1, "POST", "/api/v2/learn/children",
                   {"name": "Rahim Jr", "grade": "Class 5", "subjects": ["Math", "English"]}, csrf1)
        check("v3 create child", s == 201, (s, d))
        ch_id = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/learn/children/%d/logs" % ch_id,
                   {"subject": "Math", "minutes": 30, "homework_done": True, "screen_minutes": 20}, csrf1)
        check("v3 add child log", s == 201, (s, d))
        s, d = req(c1, "GET", "/api/v2/learn/children/%d/report" % ch_id)
        check("v3 child weekly report", s == 200 and d["study_minutes_7d"] == 30 and d["homework_days"] == 1, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/learn/children/%d" % ch_id, {}, csrf1)
        check("v3 delete child", s == 200, (s, d))
        s, d = req(c1, "POST", "/api/v2/learn/roadmaps",
                   {"skill": "Python", "target_level": "Intermediate", "deadline": "2027-06-01"}, csrf1)
        check("v3 create roadmap", s == 201, (s, d))
        rm_id = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/learn/roadmaps/%d/steps" % rm_id,
                   {"title": "Learn variables", "resource": "python.org"}, csrf1)
        check("v3 add roadmap step", s == 201, (s, d))
        step_id = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/learn/roadmaps/%d/steps/%d/toggle" % (rm_id, step_id), {}, csrf1)
        check("v3 toggle roadmap step", s == 200 and d["item"]["done"] == 1, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/learn/roadmaps/%d" % rm_id, {}, csrf1)
        check("v3 delete roadmap", s == 200, (s, d))

        # ---- v3: lectures (261), check-text (263), math (264) ----
        s, d = req(c1, "POST", "/api/v2/learn/lectures", {"title": "Biology Lecture 1", "subject": "Biology"}, csrf1)
        check("v3 create lecture", s == 201, (s, d))
        lec_id = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/learn/lectures/%d/transcript" % lec_id,
                   {"transcript": "Photosynthesis is the process by which green plants convert sunlight into chemical energy. "
                                  "TODO: Revise the light reactions before Friday. "
                                  "Chlorophyll absorbs sunlight inside chloroplasts in the leaves of plants."}, csrf1)
        check("v3 lecture transcript extracts points + actions",
              s == 200 and len(d["key_points"]) >= 1 and len(d["action_items"]) >= 1, (s, d))
        # 261 regression: Bengali danda must terminate lecture action items
        s, d = req(c1, "POST", "/api/v2/learn/lectures/%d/transcript" % lec_id,
                   {"transcript": "সালোকসংশ্লেষণ হলো উদ্ভিদের খাদ্য তৈরির প্রক্রিয়া। "
                                  "TODO: শুক্রবারের আগে আলোক বিক্রিয়া পড়ে নেবে। "
                                  "ক্লোরোফিল সূর্যের আলো শোষণ করে।"}, csrf1)
        check("v3 lecture Bengali transcript actions split at danda",
              s == 200 and len(d["action_items"]) == 1
              and "ক্লোরোফিল" not in d["action_items"][0], (s, d))
        s, d = req(c1, "GET", "/api/v2/learn/lectures/%d/quiz" % lec_id)
        check("v3 lecture quiz from transcript", s == 200 and len(d["questions"]) >= 1, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/learn/lectures/%d" % lec_id, {}, csrf1)
        check("v3 delete lecture", s == 200, (s, d))
        s, d = req(c1, "POST", "/api/v2/learn/check-text",
                   {"text": "This is is a test. hello world, this sentence is fine."}, csrf1)
        check("v3 check-text finds repeated word + capitalisation",
              s == 200 and any(i["type"] == "repeated_word" for i in d["issues"])
              and any(i["type"] == "capitalisation" for i in d["issues"]), (s, d))
        s, d = req(c1, "POST", "/api/v2/learn/math/solve", {"problem": "2x+3=11"}, csrf1)
        check("v3 math linear equation with steps",
              s == 200 and d["answer"] == 4.0 and d["kind"] == "linear" and len(d["steps"]) >= 2, (s, d))
        s, d = req(c1, "POST", "/api/v2/learn/math/solve", {"problem": "20% of 150"}, csrf1)
        check("v3 math percentage", s == 200 and d["answer"] == 30.0, (s, d))
        s, d = req(c1, "POST", "/api/v2/learn/math/solve", {"problem": "drop table"}, csrf1)
        check("v3 math invalid input -> 400", s == 400, (s, d))
        s, d = req(c1, "GET", "/api/v2/learn/math/practice?n=3")
        check("v3 math practice generates problems", s == 200 and len(d["problems"]) == 3, (s, d))

        # ---- v3: exams (265), slides (266), thesis (267) ----
        s, d = req(c1, "POST", "/api/v2/learn/exams",
                   {"exam_name": "BCS Preliminary", "exam_type": "job", "syllabus": ["Bangla", "English", "Math"],
                    "exam_date": "2027-03-01", "application_deadline": "2027-01-15", "fee": 700}, csrf1)
        check("v3 create exam (fee is user-entered)", s == 201 and d["item"]["fee"] == 700, (s, d))
        ex_id = d["item"]["id"]
        s, d = req(c1, "GET", "/api/v2/learn/exams/%d/plan" % ex_id)
        check("v3 exam plan from own syllabus", s == 200 and len(d["plan"]) >= 1 and d["days_left"] > 0, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/learn/exams/%d" % ex_id, {}, csrf1)
        check("v3 delete exam", s == 200, (s, d))
        s, d = req(c1, "POST", "/api/v2/learn/slides", {"topic": "My Project", "audience": "Class", "minutes": 10}, csrf1)
        check("v3 create slides with starter outline", s == 201 and len(d["item"]["slides"]) >= 3, (s, d))
        sl_id = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/learn/slides/%d/items" % sl_id,
                   {"title": "Results", "bullets": ["First result", "Second result"], "speaker_notes": "Explain slowly."}, csrf1)
        check("v3 add slide item", s == 201, (s, d))
        s, d = req(c1, "GET", "/api/v2/learn/slides/%d/export" % sl_id)
        check("v3 export slides text", s == 200 and "PRESENTATION: My Project" in d["content"], (s, d))
        s, d = req(c1, "DELETE", "/api/v2/learn/slides/%d" % sl_id, {}, csrf1)
        check("v3 delete slides", s == 200, (s, d))
        s, d = req(c1, "POST", "/api/v2/learn/thesis", {"title": "AI in Education", "field": "Education"}, csrf1)
        check("v3 create thesis with default chapters", s == 201 and len(d["item"]["chapters"]) == 7, (s, d))
        th_id = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/learn/thesis/%d/references" % th_id,
                   {"author": "Kahneman, D.", "title": "Thinking, Fast and Slow", "year": 2011, "source": "Farrar, Straus and Giroux"}, csrf1)
        check("v3 add thesis reference", s == 201, (s, d))
        s, d = req(c1, "GET", "/api/v2/learn/thesis/%d/outline" % th_id)
        check("v3 thesis outline with formatted refs",
              s == 200 and "Kahneman" in d["item"]["references_formatted"][0], (s, d))
        s, d = req(c1, "DELETE", "/api/v2/learn/thesis/%d" % th_id, {}, csrf1)
        check("v3 delete thesis", s == 200, (s, d))

        # ---- v3: kids stories (268), classes (269), certificates (270) ----
        s, d = req(c1, "POST", "/api/v2/learn/kids-stories/generate",
                   {"hero": "Rafi", "place": "a green village", "companion": "a little bird",
                    "lesson": "helping others", "age": 6}, csrf1)
        check("v3 template kids story", s == 201 and "Rafi" in d["item"]["story"], (s, d))
        ks_id = d["item"]["id"]
        s, d = req(c1, "GET", "/api/v2/learn/kids-stories/%d/quiz" % ks_id)
        check("v3 kids story quiz", s == 200 and len(d["questions"]) == 3, (s, d))
        wd = datetime.now().weekday()
        s, d = req(c1, "POST", "/api/v2/learn/classes",
                   {"subject": "Math Live", "weekday": wd, "class_time": "18:00", "teacher": "Ms. A", "link": "https://example.local/class"}, csrf1)
        check("v3 create class", s == 201, (s, d))
        cl_id = d["item"]["id"]
        s, d = req(c1, "GET", "/api/v2/learn/classes/upcoming")
        check("v3 upcoming classes include today", s == 200 and any(c["class_id"] == cl_id for c in d["upcoming"]), (s, d))
        s, d = req(c1, "POST", "/api/v2/learn/classes/%d/remind" % cl_id, {}, csrf1)
        check("v3 class weekly reminder scheduled", s == 200 and d.get("job_id"), (s, d))
        s, d = req(c1, "DELETE", "/api/v2/learn/classes/%d" % cl_id, {}, csrf1)
        check("v3 delete class", s == 200, (s, d))
        s, d = req(c1, "POST", "/api/v2/learn/certificates",
                   {"title": "SSC Certificate", "issuer": "Dhaka Board", "year": 2020,
                    "category": "SSC", "expiry_date": "2027-01-15"}, csrf1)
        check("v3 create certificate", s == 201, (s, d))
        ce_id = d["item"]["id"]
        s, d = req(c1, "GET", "/api/v2/learn/certificates/expiring")
        check("v3 expiring certificates", s == 200 and any(c["id"] == ce_id for c in d["items"]), (s, d))
        s, d = req(c1, "POST", "/api/v2/learn/certificates/remind-all", {}, csrf1)
        check("v3 certificate expiry scan scheduled", s == 200 and d.get("job_id"), (s, d))
        s, d = req(c1, "DELETE", "/api/v2/learn/certificates/%d" % ce_id, {}, csrf1)
        check("v3 delete certificate", s == 200, (s, d))

        # ---- v3: videos (272), competitions (273), tech (274), scholarships (275) ----
        s, d = req(c1, "POST", "/api/v2/learn/videos",
                   {"title": "Algebra Basics", "subject": "Math", "teacher": "Mr. B",
                    "url": "https://example.local/v1", "difficulty": "easy"}, csrf1)
        check("v3 save video lecture", s == 201, (s, d))
        vid = d["item"]["id"]
        s, d = req(c1, "PUT", "/api/v2/learn/videos/%d" % vid, {"watched": True}, csrf1)
        check("v3 mark video watched", s == 200 and d["item"]["watched"] == 1, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/learn/videos/%d" % vid, {}, csrf1)
        check("v3 delete video", s == 200, (s, d))
        s, d = req(c1, "POST", "/api/v2/learn/competitions",
                   {"name": "Science Quiz", "comp_type": "quiz", "comp_date": "2027-02-01",
                    "topics": ["Biology"]}, csrf1)
        check("v3 create competition", s == 201, (s, d))
        cp_id = d["item"]["id"]
        s, d = req(c1, "GET", "/api/v2/learn/competitions/%d/daily-quiz" % cp_id)
        check("v3 competition daily quiz from own notes",
              s == 200 and len(d["questions"]) >= 1 and d["seconds_per_question"] == 60, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/learn/competitions/%d" % cp_id, {}, csrf1)
        check("v3 delete competition", s == 200, (s, d))
        s, d = req(c1, "POST", "/api/v2/learn/tech-notes",
                   {"topic": "AI tools", "summary": "AI tools help with study.", "source": "My own notes"}, csrf1)
        check("v3 create tech note", s == 201, (s, d))
        tn_id = d["item"]["id"]
        s, d = req(c1, "DELETE", "/api/v2/learn/tech-notes/%d" % tn_id, {}, csrf1)
        check("v3 delete tech note", s == 200, (s, d))
        s, d = req(c1, "POST", "/api/v2/learn/scholarships",
                   {"name": "Merit Scholarship", "provider": "Example Trust", "eligibility": "GPA 4.0",
                    "deadline": "2027-02-01", "amount": 50000, "documents": ["NID", "Transcript"]}, csrf1)
        check("v3 create scholarship (amount user-entered)", s == 201, (s, d))
        sc_id = d["item"]["id"]
        s, d = req(c1, "POST", "/api/v2/learn/edu-costs",
                   {"item": "Tuition", "amount": 20000, "category": "tuition", "term": "2026-27"}, csrf1)
        check("v3 add education cost", s == 201, (s, d))
        ec_id = d["item"]["id"]
        s, d = req(c1, "GET", "/api/v2/learn/scholarships/summary")
        check("v3 scholarship summary totals",
              s == 200 and d["total_education_cost_user_entered"] == 20000
              and len(d["upcoming_deadlines"]) >= 1, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/learn/scholarships/%d" % sc_id, {}, csrf1)
        check("v3 delete scholarship", s == 200, (s, d))
        s, d = req(c1, "DELETE", "/api/v2/learn/edu-costs/%d" % ec_id, {}, csrf1)
        check("v3 delete edu cost", s == 200, (s, d))

        # ---- v3: AI intents ----
        s, d = req(c1, "POST", "/api/ai/chat",
                   {"message": "add a school task: Math exercises, due 2027-02-01"}, csrf1)
        check("v3 AI assignment preview", s == 200 and d.get("preview", {}).get("kind") == "learn_assignment_create", (s, d))
        token = d["preview"]["token"]
        s, d = req(c1, "POST", "/api/ai/approve", {"token": token}, csrf1)
        check("v3 approve assignment creates it", s == 200 and d.get("executed") and d["result"].get("assignment_id"), (s, d))
        s, d = req(c1, "POST", "/api/ai/chat",
                   {"message": "add word: diligent meaning: পরিশ্রমী"}, csrf1)
        check("v3 AI word preview", s == 200 and d.get("preview", {}).get("kind") == "learn_lang_word_create", (s, d))

        # ---- fix round 2 (feature 061): study-plan generator ----
        from datetime import date as _f2date
        _f2today = _f2date.today()
        _f2exam = "2026-12-20"
        s, d = req(c1, "POST", "/api/v2/learn/study-plan",
                   {"subjects": ["Physics", "Chemistry", "Biology"],
                    "exam_date": _f2exam, "hours_per_day": 3}, csrf1)
        _f2plan = d.get("plan") or {}
        _f2days = _f2plan.get("days") or []
        _f2seen = set()
        for _f2day in _f2days:
            _f2seen.update(_f2day.get("subjects") or [])
        check("f2 061 study-plan covers days to exam",
              s == 200 and len(_f2days) == (_f2date(2026, 12, 20) - _f2today).days, (s, d))
        check("f2 061 every subject appears",
              _f2seen == {"Physics", "Chemistry", "Biology"}, _f2seen)
        check("f2 061 last day is revision before exam",
              _f2days and _f2days[-1]["kind"] == "revision"
              and _f2days[-1]["date"] == "2026-12-19", _f2days[-1:])
        _f2rev = [r for _f2e in (_f2plan.get("revision") or [])
                  for r in _f2e.get("revision_dates", [])]
        check("f2 061 revision dates present and before exam",
              len(_f2rev) >= 3 and all(r < _f2exam for r in _f2rev), _f2rev)
        s, d = req(c1, "POST", "/api/v2/learn/study-plan",
                   {"subjects": ["Math"], "exam_date": "2020-01-01", "hours_per_day": 2}, csrf1)
        check("f2 061 past exam date -> 400", s == 400, (s, d))
        s, d = req(c1, "POST", "/api/v2/learn/study-plan",
                   {"subjects": ["Math", "English"], "exam_date": "2026-12-25",
                    "hours_per_day": 2, "save_as_tasks": True}, csrf1)
        check("f2 061 save_as_tasks creates dated tasks",
              s == 201 and (d.get("saved") or {}).get("task_count", 0) > 0, (s, d))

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
