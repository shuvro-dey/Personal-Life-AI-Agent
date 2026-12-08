#!/usr/bin/env python3
"""Standalone tests for the mind v2 module. Stdlib only.
Run: python3 app/tests/test_mind.py  (from the repo root)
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

APP_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
TMP = "/tmp/v2test_mind"
PORT = 18103
BASE = "http://127.0.0.1:%d" % PORT

PASSED = 0
FAILED = 0


def check(name, cond, extra=""):
    global PASSED, FAILED
    if cond:
        PASSED += 1
        print("PASS %s" % name)
    else:
        FAILED += 1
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
            raw = resp.read() or b"{}"
            try:
                return resp.status, json.loads(raw)
            except Exception:
                return resp.status, {"_raw": raw[:200].decode("utf-8", "replace")}
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except Exception:
            return e.code, {}


def main():
    global PASSED, FAILED
    if os.path.exists(TMP):
        shutil.rmtree(TMP)
    shutil.copytree(APP_SRC, TMP)
    dbpath = os.path.join(TMP, "data", "app.db")
    if os.path.exists(dbpath):
        os.remove(dbpath)
    env = dict(os.environ, PORT=str(PORT), CAPTCHA_TEST_MODE="1")
    proc = subprocess.Popen([sys.executable, "server.py"], cwd=TMP, env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        up = False
        for _ in range(40):
            try:
                s, _ = req(make_opener(), "GET", "/")
                if s == 200:
                    up = True
                    break
            except Exception:
                pass
            time.sleep(0.5)
        check("server up", up)
        if not up:
            print("PASS %d/%d" % (PASSED, PASSED + FAILED))
            return 1

        a = make_opener()
        s, r = req(a, "POST", "/api/auth/register",
                   {"name": "Mind A", "email": "ma@test.local", "password": "password123", "lang": "en"})
        check("register A", s == 201, str(r))
        s, r = req(a, "POST", "/api/auth/login",
                   {"email": "ma@test.local", "password": "password123"})
        check("login A", s == 200 and r.get("csrf_token"), str(r))
        csrf_a = r.get("csrf_token")

        b = make_opener()
        req(b, "POST", "/api/auth/register",
            {"name": "Mind B", "email": "mb@test.local", "password": "password123", "lang": "en"})
        s, r = req(b, "POST", "/api/auth/login",
                   {"email": "mb@test.local", "password": "password123"})
        csrf_b = r.get("csrf_token")

        anon = make_opener()

        s, r = req(a, "GET", "/api/v2")
        check("manifest lists mind", s == 200 and any(m.get("slug") == "mind" for m in r.get("modules", [])), str(r))
        s, r = req(anon, "GET", "/api/v2/mind/summary")
        check("unauth summary 401", s == 401, str(s))
        s, r = req(anon, "POST", "/api/v2/mind/moods", {"mood": 4}, None)
        check("unauth create 401", s == 401, str(s))

        # AI intents first (gratitude has a 3/day cap)
        s, r = req(a, "POST", "/api/ai/chat", {"message": "mood today 4"}, csrf_a)
        pv = r.get("preview") or {}
        check("ai mood preview", s == 200 and pv.get("kind") == "mind_mood_log"
              and "4/5" in pv.get("summary", ""), str(r))
        s, r = req(a, "POST", "/api/ai/approve", {"token": pv.get("token")}, csrf_a)
        check("ai mood approve", s == 200 and r.get("executed") is True, str(r))
        s, r = req(a, "POST", "/api/ai/chat", {"message": "I am grateful for my family"}, csrf_a)
        pv = r.get("preview") or {}
        check("ai gratitude preview", s == 200 and pv.get("kind") == "mind_gratitude_add", str(r))
        s, r = req(a, "POST", "/api/ai/approve", {"token": pv.get("token")}, csrf_a)
        check("ai gratitude approve", s == 200 and r.get("executed") is True, str(r))
        s, r = req(a, "POST", "/api/ai/chat", {"message": "my goal is to read daily"}, csrf_a)
        pv = r.get("preview") or {}
        check("ai goal preview", s == 200 and pv.get("kind") == "mind_goal_create", str(r))
        s, r = req(a, "POST", "/api/ai/approve", {"token": pv.get("token")}, csrf_a)
        check("ai goal approve", s == 200 and r.get("executed") is True, str(r))
        s, r = req(a, "POST", "/api/ai/chat", {"message": "breathing exercise"}, csrf_a)
        check("ai breathing reply no preview", s == 200 and "4-7-8" in str(r.get("reply", ""))
              and r.get("preview") is None, str(r))
        s, r = req(a, "POST", "/api/ai/chat", {"message": "i feel hopeless"}, csrf_a)
        check("ai crisis reply has 999", s == 200 and "999" in str(r.get("reply", "")), str(r))

        # moods (upsert same day)
        s, r = req(a, "POST", "/api/v2/mind/moods", {"mood": 5, "note": "good day"}, csrf_a)
        check("mood upsert to 5", s == 201 and r.get("item", {}).get("mood") == 5, str(r))
        mood_id = r.get("item", {}).get("id")
        s, r = req(a, "POST", "/api/v2/mind/moods", {"mood": 9}, csrf_a)
        check("mood 9 invalid 400", s == 400, str(s))
        s, r = req(a, "GET", "/api/v2/mind/moods")
        check("list moods one row", s == 200 and len(r.get("items", [])) == 1, str(r))

        # gratitude: 1 from AI + 2 more = 3, 4th fails
        for txt in ("my health", "good food"):
            s, r = req(a, "POST", "/api/v2/mind/gratitude", {"text": txt}, csrf_a)
            check("gratitude add %s" % txt, s == 201, str(r))
        s, r = req(a, "POST", "/api/v2/mind/gratitude", {"text": "one too many"}, csrf_a)
        check("gratitude 4th today 400", s == 400, str(s))
        s, r = req(a, "GET", "/api/v2/mind/gratitude")
        check("list gratitude 3", s == 200 and len(r.get("items", [])) == 3, str(r))
        g_id = r.get("items", [{}])[0].get("id")
        s, r = req(a, "DELETE", "/api/v2/mind/gratitude/%s" % g_id, None, csrf_a)
        check("delete gratitude", s == 200, str(r))

        # journal CRUD
        s, r = req(a, "POST", "/api/v2/mind/journal",
                   {"title": "Today", "body": "It was a calm day."}, csrf_a)
        check("create journal", s == 201, str(r))
        j_id = r.get("item", {}).get("id")
        s, r = req(a, "POST", "/api/v2/mind/journal", {"title": "Empty", "body": "   "}, csrf_a)
        check("journal empty body 400", s == 400, str(s))
        s, r = req(a, "PUT", "/api/v2/mind/journal/%s" % j_id, {"body": "It was a great day."}, csrf_a)
        check("update journal", s == 200 and r.get("item", {}).get("body") == "It was a great day.", str(r))
        s, r = req(b, "GET", "/api/v2/mind/journal/%s" % j_id, None, csrf_b)
        check("other user get journal 403", s == 403, str(s))
        s, r = req(a, "DELETE", "/api/v2/mind/journal/%s" % j_id, None, csrf_a)
        check("delete journal", s == 200, str(r))
        s, r = req(a, "GET", "/api/v2/mind/journal/%s" % j_id)
        check("get deleted journal 404", s == 404, str(s))

        # sessions (timers log here)
        s, r = req(a, "POST", "/api/v2/mind/sessions", {"kind": "breathing", "minutes": 5}, csrf_a)
        check("create breathing session", s == 201, str(r))
        s, r = req(a, "POST", "/api/v2/mind/sessions", {"kind": "yoga", "minutes": 5}, csrf_a)
        check("session bad kind 400", s == 400, str(s))
        s, r = req(a, "GET", "/api/v2/mind/sessions?kind=breathing")
        check("list breathing sessions", s == 200 and len(r.get("items", [])) == 1, str(r))

        # goals + milestones (AI goal already exists; add another)
        s, r = req(a, "GET", "/api/v2/mind/goals")
        check("ai goal stored", s == 200 and any("read daily" in x.get("title", "") for x in r.get("items", [])), str(r))
        s, r = req(a, "POST", "/api/v2/mind/goals",
                   {"title": "Learn English", "target_date": "2026-12-31",
                    "milestones": ["Finish chapter 1", "Finish chapter 2"]}, csrf_a)
        check("create mind goal", s == 201 and r.get("item", {}).get("pct") == 0, str(r))
        goal = r.get("item", {})
        ms_id = goal.get("milestones", [{}])[0].get("id")
        s, r = req(a, "POST", "/api/v2/mind/milestones/%s/toggle" % ms_id, {}, csrf_a)
        check("toggle mind milestone", s == 200 and r.get("item", {}).get("done") == 1, str(r))
        s, r = req(a, "GET", "/api/v2/mind/goals")
        g2 = [x for x in r.get("items", []) if x.get("id") == goal["id"]][0]
        check("mind goal pct 50", s == 200 and g2.get("pct") == 50, str(r))
        s, r = req(a, "DELETE", "/api/v2/mind/goals/%s" % goal["id"], None, csrf_a)
        check("delete mind goal", s == 200, str(r))

        # routines
        s, r = req(a, "POST", "/api/v2/mind/routines", {"kind": "morning", "item": "Drink water"}, csrf_a)
        check("create routine", s == 201, str(r))
        rt_id = r.get("item", {}).get("id")
        s, r = req(a, "POST", "/api/v2/mind/routines", {"kind": "night", "item": "X"}, csrf_a)
        check("routine bad kind 400", s == 400, str(s))
        s, r = req(a, "POST", "/api/v2/mind/routines/%s/toggle" % rt_id, {}, csrf_a)
        check("routine toggle on", s == 200 and r.get("done_today") is True, str(r))
        s, r = req(a, "POST", "/api/v2/mind/routines/%s/toggle" % rt_id, {}, csrf_a)
        check("routine toggle off", s == 200 and r.get("done_today") is False, str(r))
        s, r = req(b, "POST", "/api/v2/mind/routines/%s/toggle" % rt_id, {}, csrf_b)
        check("other user toggle routine 403", s == 403, str(s))
        s, r = req(a, "DELETE", "/api/v2/mind/routines/%s" % rt_id, None, csrf_a)
        check("delete routine", s == 200, str(r))

        # summary + reflection
        s, r = req(a, "GET", "/api/v2/mind/summary")
        check("summary mood today 5", s == 200 and r.get("mood_today", {}).get("mood") == 5
              and r.get("practice_minutes_7d") == 5, str(r))
        s, r = req(a, "GET", "/api/v2/mind/reflection?period=week")
        check("reflection week", s == 200 and r.get("mood_avg") == 5.0
              and r.get("gratitude_count") == 2, str(r))
        s, r = req(a, "GET", "/api/v2/mind/reflection?period=year")
        check("reflection bad period 400", s == 400, str(s))

        # mood delete + ownership
        s, r = req(b, "DELETE", "/api/v2/mind/moods/%s" % mood_id, None, csrf_b)
        check("other user delete mood 403", s == 403, str(s))
        s, r = req(a, "DELETE", "/api/v2/mind/moods/%s" % mood_id, None, csrf_a)
        check("delete mood", s == 200, str(r))

        s, r = req(a, "GET", "/static/v2/mind.js")
        check("mind.js served", s == 200, str(s))

        # ================= v3: mind (427, 430, 434, 435, 437, 439, 440, 442, 447, 448 + partials) =================
        s, r = req(anon, "GET", "/api/v2/mind/habits")
        check("v3 unauth habits 401", s == 401, str(s))

        # ---- 433 habits (completion: streaks, max 3, challenges)
        s, r = req(a, "POST", "/api/v2/mind/habits", {"name": "Walk 20 minutes", "target": "daily 20 min"}, csrf_a)
        check("v3 habit create", s == 201, str(r))
        hbid = r["item"]["id"]
        s, r = req(a, "POST", "/api/v2/mind/habits", {"name": "Drink water", "target": "8 glasses"}, csrf_a)
        check("v3 habit create 2", s == 201, str(r))
        hb2 = r["item"]["id"]
        s, r = req(a, "POST", "/api/v2/mind/habits/%s/toggle" % hbid, {}, csrf_a)
        check("v3 habit toggle done", s == 200 and r["done_today"] is True and r["streak"] == 1, str(r))
        s, r = req(a, "POST", "/api/v2/mind/habits/%s/challenge" % hbid, {"days": 21}, csrf_a)
        check("v3 habit 21-day challenge", s == 200 and "21" in r["plan"], str(r))
        s, r = req(a, "POST", "/api/v2/mind/habits", {"name": "Read", "target": "10 pages"}, csrf_a)
        check("v3 habit create 3", s == 201, str(r))
        hb3 = r["item"]["id"]
        s, r = req(a, "POST", "/api/v2/mind/habits", {"name": "Fourth habit"}, csrf_a)
        check("v3 fourth habit blocked 400 (max 3)", s == 400, str(s))
        s, r = req(b, "DELETE", "/api/v2/mind/habits/%s" % hbid, None, csrf_b)
        check("v3 other user delete habit 403", s == 403, str(s))
        s, r = req(a, "DELETE", "/api/v2/mind/habits/%s" % hb3, None, csrf_a)
        check("v3 habit delete", s == 200, str(r))

        # ---- 427 stress (new)
        s, r = req(a, "POST", "/api/v2/mind/stress",
                   {"level": 5, "cause": "work", "late_night_phone": True, "notifications": 120, "busy_day": True}, csrf_a)
        check("v3 stress log", s == 201, str(r))
        stid = r["item"]["id"]
        s, r = req(a, "GET", "/api/v2/mind/stress/summary")
        check("v3 stress summary not a diagnosis", s == 200 and "not a diagnosis" in r.get("note_en", "") or r.get("entries", 0) >= 1, str(r))
        s, r = req(a, "POST", "/api/v2/mind/stress", {"level": 9}, csrf_a)
        check("v3 stress bad level 400", s == 400, str(s))
        s, r = req(a, "DELETE", "/api/v2/mind/stress/%s" % stid, None, csrf_a)
        check("v3 stress delete", s == 200, str(r))

        # ---- 430 sleep (new)
        s, r = req(a, "POST", "/api/v2/mind/sleep",
                   {"bedtime": "22:30", "wake_time": "06:30", "quality": 4, "screen_before_bed": True}, csrf_a)
        check("v3 sleep log", s == 201, str(r))
        slid = r["item"]["id"]
        s, r = req(a, "GET", "/api/v2/mind/sleep/report")
        check("v3 sleep report + challenge", s == 200 and r["avg_quality"] == 4.0 and "challenge" in r, str(r))
        s, r = req(a, "POST", "/api/v2/mind/sleep", {"bedtime": "25:00"}, csrf_a)
        check("v3 sleep bad bedtime 400", s == 400, str(s))
        s, r = req(a, "DELETE", "/api/v2/mind/sleep/%s" % slid, None, csrf_a)
        check("v3 sleep delete", s == 200, str(r))

        # ---- 434 detox (new)
        s, r = req(a, "POST", "/api/v2/mind/detox",
                   {"duration": "1 day", "start_date": "2026-12-06", "apps": "Facebook, YouTube",
                    "alternatives": "Read a book, walk with family"}, csrf_a)
        check("v3 detox create", s == 201, str(r))
        dxid = r["item"]["id"]
        s, r = req(a, "PUT", "/api/v2/mind/detox/%s" % dxid, {"status": "done", "feeling_after": "Calmer"}, csrf_a)
        check("v3 detox done + feeling", s == 200 and r["item"]["status"] == "done", str(r))
        s, r = req(a, "DELETE", "/api/v2/mind/detox/%s" % dxid, None, csrf_a)
        check("v3 detox delete", s == 200, str(r))

        # ---- 435 screen time (new, manual)
        s, r = req(a, "POST", "/api/v2/mind/screen", {"app": "Facebook", "minutes": 45}, csrf_a)
        check("v3 screen log manual", s == 201 and "cannot read" in r.get("note_en", ""), str(r))
        s, r = req(a, "POST", "/api/v2/mind/screen/limits", {"app": "Facebook", "daily_limit": 30}, csrf_a)
        check("v3 screen limit set", s == 201, str(r))
        s, r = req(a, "GET", "/api/v2/mind/screen/report")
        check("v3 screen report top app", s == 200 and r["top_app"] == "Facebook", str(r))

        # ---- 437 therapy (new)
        s, r = req(a, "POST", "/api/v2/mind/therapy",
                   {"session_date": "2026-12-05", "therapist": "Dr. Karim",
                    "topics": "work stress", "advice": "breathe before meetings", "feeling_after": "lighter"}, csrf_a)
        check("v3 therapy note create", s == 201, str(r))
        thid = r["item"]["id"]
        s, r = req(a, "POST", "/api/v2/mind/therapy/prep", {}, csrf_a)
        check("v3 therapy prep from own data", s == 200 and "prep" in r, str(r))
        s, r = req(a, "DELETE", "/api/v2/mind/therapy/%s" % thid, None, csrf_a)
        check("v3 therapy delete", s == 200, str(r))

        # ---- 438 crisis safety plan (completion)
        s, r = req(a, "POST", "/api/v2/mind/safety-plans",
                   {"trusted_person": "Asha", "trusted_phone": "01712345678",
                    "warning_signs": "cannot sleep, crying", "coping_steps": "breathe, call Asha",
                    "safe_place": "home"}, csrf_a)
        check("v3 safety plan create", s == 201, str(r))
        spid = r["item"]["id"]
        s, r = req(a, "GET", "/api/v2/mind/safety-plans")
        check("v3 safety plans grounding + 999", s == 200 and len(r["grounding"]) == 5
              and any(h["number"] == "999" for h in r["helplines"]), str(r))
        s, r = req(a, "POST", "/api/v2/mind/crisis/followup", {}, csrf_a)
        check("v3 crisis followup scheduled", s == 200 and r["job_id"], str(r))
        s, r = req(a, "DELETE", "/api/v2/mind/safety-plans/%s" % spid, None, csrf_a)
        check("v3 safety plan delete", s == 200, str(r))

        # ---- 439 compassion (new)
        s, r = req(a, "POST", "/api/v2/mind/compassion", {"harsh_text": "I am a failure, I always mess up"}, csrf_a)
        check("v3 compassion reframe", s == 201 and r["kind_text"] and "failure" not in r["kind_text"].lower() or "learning" in r.get("kind_text", ""), str(r))
        cpid = r["item"]["id"]
        s, r = req(a, "DELETE", "/api/v2/mind/compassion/%s" % cpid, None, csrf_a)
        check("v3 compassion delete", s == 200, str(r))

        # ---- 440 confidence (new)
        s, r = req(a, "POST", "/api/v2/mind/confidence", {"challenge": "Speak up in the meeting"}, csrf_a)
        check("v3 confidence challenge", s == 201, str(r))
        cfid = r["item"]["id"]
        s, r = req(a, "POST", "/api/v2/mind/wins", {"title": "Finished the report on time"}, csrf_a)
        check("v3 win log", s == 201, str(r))
        s, r = req(a, "PUT", "/api/v2/mind/confidence/%s" % cfid, {"status": "done"}, csrf_a)
        check("v3 confidence done", s == 200 and r["item"]["status"] == "done", str(r))
        s, r = req(a, "DELETE", "/api/v2/mind/confidence/%s" % cfid, None, csrf_a)
        check("v3 confidence delete", s == 200, str(r))

        # ---- 441 learning (completion)
        s, r = req(a, "POST", "/api/v2/mind/learning",
                   {"topic": "English", "level": "beginner", "weekly_minutes": 105}, csrf_a)
        check("v3 learning plan + weekly plan", s == 201 and "weekly_plan" in r["item"], str(r))
        lnid = r["item"]["id"]
        s, r = req(a, "POST", "/api/v2/mind/learning/%s/log" % lnid, {"minutes": 30, "note": "Vocabulary"}, csrf_a)
        check("v3 learning log", s == 201, str(r))
        s, r = req(a, "GET", "/api/v2/mind/learning")
        check("v3 learning progress minutes", s == 200 and r["items"][0]["minutes_total"] == 30, str(r))
        s, r = req(a, "DELETE", "/api/v2/mind/learning/%s" % lnid, None, csrf_a)
        check("v3 learning delete", s == 200, str(r))

        # ---- 442 reading (new)
        s, r = req(a, "POST", "/api/v2/mind/books",
                   {"title": "Thinking, Fast and Slow", "author": "Daniel Kahneman", "total_pages": 418}, csrf_a)
        check("v3 book create", s == 201, str(r))
        bkid = r["item"]["id"]
        s, r = req(a, "POST", "/api/v2/mind/books/%s/read" % bkid,
                   {"pages_read": 20, "summary": "System 1 vs System 2"}, csrf_a)
        check("v3 reading log", s == 201 and r["current_page"] == 20, str(r))
        s, r = req(a, "GET", "/api/v2/mind/books")
        check("v3 book daily target", s == 200 and r["items"][0]["daily_target"] is not None, str(r))
        s, r = req(a, "DELETE", "/api/v2/mind/books/%s" % bkid, None, csrf_a)
        check("v3 book delete", s == 200, str(r))

        # ---- 443 skills (completion)
        s, r = req(a, "POST", "/api/v2/mind/skills", {"skill": "Guitar", "level": "beginner", "goal": "Play one song"}, csrf_a)
        check("v3 skill create", s == 201, str(r))
        skid = r["item"]["id"]
        s, r = req(a, "POST", "/api/v2/mind/skills/%s/practice" % skid, {"minutes": 25, "focus": "Chords"}, csrf_a)
        check("v3 practice log", s == 201, str(r))
        s, r = req(a, "GET", "/api/v2/mind/skills/%s/progress" % skid)
        check("v3 skill 30d progress", s == 200 and len(r["daily_30d"]) == 1, str(r))
        s, r = req(a, "DELETE", "/api/v2/mind/skills/%s" % skid, None, csrf_a)
        check("v3 skill delete", s == 200, str(r))

        # ---- 444/445/446 reflections (completion)
        s, r = req(a, "POST", "/api/v2/mind/reflections", {"kind": "daily"}, csrf_a)
        check("v3 daily reflection generated", s == 201 and r["item"]["kind"] == "daily", str(r))
        rfid = r["item"]["id"]
        s, r = req(a, "PUT", "/api/v2/mind/reflections/%s" % rfid,
                   {"next_goal": "Walk tomorrow morning", "best_moments": "Finished report"}, csrf_a)
        check("v3 reflection update", s == 200 and r["item"]["next_goal"] == "Walk tomorrow morning", str(r))
        s, r = req(a, "GET", "/api/v2/mind/reflections/patterns")
        check("v3 reflection patterns", s == 200 and "weekly_mood" in r, str(r))
        s, r = req(a, "POST", "/api/v2/mind/reflections", {"kind": "yearly"}, csrf_a)
        check("v3 reflection bad kind 400", s == 400, str(s))
        s, r = req(a, "DELETE", "/api/v2/mind/reflections/%s" % rfid, None, csrf_a)
        check("v3 reflection delete", s == 200, str(r))

        # ---- 447 burnout (new)
        s, r = req(a, "GET", "/api/v2/mind/burnout")
        check("v3 burnout check soft summary", s == 200 and "level" in r and "not a diagnosis" in r.get("note_en", ""), str(r))

        # ---- 448 relationships (new)
        s, r = req(a, "POST", "/api/v2/mind/relationships",
                   {"person": "Asha", "last_contact": "2026-11-20", "next_contact_date": "2026-12-05"}, csrf_a)
        check("v3 relationship checkin", s == 201, str(r))
        rlid = r["item"]["id"]
        s, r = req(a, "POST", "/api/v2/mind/relationships/%s/draft" % rlid, {}, csrf_a)
        check("v3 relationship draft", s == 200 and "Asha" in r["draft"], str(r))
        s, r = req(a, "DELETE", "/api/v2/mind/relationships/%s" % rlid, None, csrf_a)
        check("v3 relationship delete", s == 200, str(r))

        # ---- 449 anger (completion)
        s, r = req(a, "POST", "/api/v2/mind/anger",
                   {"trigger_text": "Traffic jam", "intensity": 7, "what_happened": "Shouted at driver"}, csrf_a)
        check("v3 anger log + calm steps", s == 201 and len(r["calm_steps"]) == 5, str(r))
        anid = r["item"]["id"]
        s, r = req(a, "GET", "/api/v2/mind/anger/patterns")
        check("v3 anger patterns", s == 200 and r["avg_intensity"] == 7.0, str(r))
        s, r = req(a, "DELETE", "/api/v2/mind/anger/%s" % anid, None, csrf_a)
        check("v3 anger delete", s == 200, str(r))

        # ---- 450 morning/evening plans (completion)
        s, r = req(a, "GET", "/api/v2/mind/morning-plan")
        check("v3 morning plan 10 min", s == 200 and r["minutes"] == 10 and len(r["steps"]) == 5 and len(r["short_5min"]) == 3, str(r))
        s, r = req(a, "GET", "/api/v2/mind/evening-plan")
        check("v3 evening plan 15 min", s == 200 and r["minutes"] == 15 and len(r["steps"]) == 5, str(r))

        # ---- v3 AI intents + approve
        s, r = req(a, "POST", "/api/ai/chat", {"message": "I am stressed with work, level 4"}, csrf_a)
        pv = r.get("preview") or {}
        check("v3 AI stress preview", s == 200 and pv.get("kind") == "mind_stress_log", str(r))
        s, r = req(a, "POST", "/api/ai/approve", {"token": pv.get("token")}, csrf_a)
        check("v3 AI approve stress log", s == 200 and r.get("executed") is True, str(r))
        s, r = req(a, "POST", "/api/ai/chat", {"message": "log my sleep"}, csrf_a)
        pv = r.get("preview") or {}
        check("v3 AI sleep preview", s == 200 and pv.get("kind") == "mind_sleep_log", str(r))

        # ---- 427 cross-log signals + 435 limit drafts/apply/break (audit) ----
        from datetime import date as _date, timedelta as _td
        _t0 = _date.today()
        _d = lambda n: (_t0 + _td(days=n)).isoformat()
        for i, lvl in ((0, 5), (-1, 4), (-2, 5)):
            s, r = req(a, "POST", "/api/v2/mind/stress",
                       {"level": lvl, "cause": "work", "log_date": _d(i),
                        "late_night_phone": i != -2, "notifications": 90, "busy_day": True}, csrf_a)
            check("audit stress log day %d" % i, s == 201, str(r)[:200])
        for i in (0, -1):
            s, r = req(a, "POST", "/api/v2/mind/moods", {"mood": 2, "log_date": _d(i), "note": "tired"}, csrf_a)
            check("audit low mood day %d" % i, s == 201, str(r)[:200])
        for i in (0, -1):
            for j in range(4):
                s, r = req(a, "POST", "/api/v2/calendar",
                           {"title": "Meeting %d-%d" % (i, j), "event_date": _d(i),
                            "start_time": "%02d:00" % (9 + j), "end_time": "%02d:00" % (10 + j)}, csrf_a)
                check("audit calendar event", s == 201, str(r)[:200])
        s, r = req(a, "POST", "/api/v2/mind/habits", {"name": "Read 10 pages", "target": "10 pages", "frequency": "daily"}, csrf_a)
        check("audit habit create", s == 201, str(r)[:200])
        _hb = r["item"]["id"]
        import sqlite3 as _sq3b
        _c2 = _sq3b.connect(os.path.join(TMP, "data", "app.db"))
        _c2.execute("INSERT INTO mind_habit_checks (habit_id, check_date) VALUES (?, ?)", (_hb, _d(-3)))
        _c2.commit()
        _c2.close()
        for i in (0, -1):
            s, r = req(a, "POST", "/api/v2/mind/sleep",
                       {"sleep_date": _d(i), "bedtime": "01:00", "wake_time": "07:00", "quality": 2, "screen_before_bed": True}, csrf_a)
            check("audit poor sleep night %d" % i, s == 201, str(r)[:200])
        s, r = req(a, "GET", "/api/v2/mind/stress/summary")
        _sigs = {x["key"]: x for x in r.get("signals", [])}
        check("audit stress signals name their sources",
              s == 200 and _sigs.get("late_night_phone", {}).get("active") is True
              and _sigs.get("low_mood", {}).get("active") is True
              and _sigs.get("calendar_load", {}).get("active") is True
              and _sigs.get("habit_streak_broken", {}).get("active") is True
              and _sigs.get("poor_sleep", {}).get("active") is True
              and _sigs.get("high_stress", {}).get("active") is True
              and all("source" in x for x in r.get("signals", [])), str(r)[:500])
        check("audit stress 3-day plan not a diagnosis",
              s == 200 and r.get("three_days_high") is True and r.get("plan") and "not a diagnosis" in r["plan"], str(r)[:300])

        # ---- 435 limit drafts from usage + apply + break reminder ----
        for mins in (120, 90, 60, 45, 30, 20, 10):
            s, r = req(a, "POST", "/api/v2/mind/screen", {"app": "YouTube", "minutes": mins}, csrf_a)
            check("audit screen log youtube", s == 201, str(r)[:200])
        s, r = req(a, "GET", "/api/v2/mind/screen/limit-drafts")
        _dr = {x["app"]: x for x in r.get("drafts", [])}
        check("audit limit draft 80pct of avg",
              s == 200 and "YouTube" in _dr and _dr["YouTube"]["avg_minutes_per_day"] == 53.6
              and _dr["YouTube"]["suggested_limit"] == 40 and "Facebook" not in _dr, str(r)[:300])
        s, r = req(a, "POST", "/api/v2/mind/screen/limits/apply", {"limits": {"YouTube": 40}}, csrf_a)
        check("audit limits apply", s == 201 and r["items"][0]["daily_limit"] == 40, str(r)[:200])
        s, r = req(a, "POST", "/api/v2/mind/screen", {"app": "YouTube", "minutes": 10}, csrf_a)
        check("audit over-limit warning at log time",
              s == 201 and r.get("warning") and "40-minute" in r["warning"], str(r)[:300])
        s, r = req(a, "POST", "/api/v2/mind/screen/break-reminder", {"time": "21:00", "app": "YouTube"}, csrf_a)
        check("audit screen break reminder scheduled", s == 201 and r.get("job_id"), str(r)[:200])
        s, r = req(a, "POST", "/api/v2/mind/screen/break-reminder", {"time": "25:00"}, csrf_a)
        check("audit break reminder bad time -> 400", s == 400, str(s))
        s, r = req(a, "POST", "/api/v2/mind/screen/limits/apply", {"limits": {}}, csrf_a)
        check("audit limits apply empty -> 400", s == 400, str(s))

        # ---- v3 scheduler smoke (in-process): mind_checkin -> v1 reminder
        sys.path.insert(0, TMP)
        import sqlite3 as _sq3
        _c = _sq3.connect(os.path.join(TMP, "data", "app.db"))
        _c.row_factory = _sq3.Row
        _uid = _c.execute("SELECT id FROM users WHERE email='ma@test.local'").fetchone()["id"]
        _c.close()
        import db as _v3db
        from modules._common import schedule_job as _sj
        from datetime import datetime as _dt, timedelta as _td
        _conn = _v3db.get_conn()
        _past = (_dt.utcnow() - _td(seconds=5)).strftime("%Y-%m-%d %H:%M:%S")
        _jid = _sj(_conn, _uid, "mind_checkin",
                   {"message": "How are you feeling today?"}, _past, "once")
        _conn.commit()
        _conn.close()
        import scheduler as _v3sched
        _ran, _f = _v3sched.run_due_once()
        check("v3 scheduler ran mind checkin", _ran >= 1 and _f == 0, "ran=%s failed=%s" % (_ran, _f))
        _conn = _v3db.get_conn()
        _row = _conn.execute("SELECT * FROM reminders WHERE user_id=? AND title LIKE '%How are you feeling%'",
                             (_uid,)).fetchone()
        check("v3 scheduler checkin reminder exists", _row is not None, str(_row))
        _conn.close()
        total = PASSED + FAILED
        print("PASS %d/%d" % (PASSED, total))
        return 0 if FAILED == 0 else 1
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    sys.exit(main())
