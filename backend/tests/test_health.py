#!/usr/bin/env python3
"""Standalone tests for the health v2 module. Stdlib only.
Run: python3 app/tests/test_health.py  (from the repo root)
Copies app/ to /tmp, starts a fresh server, exercises every route.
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
TMP = "/tmp/v2test_health"
PORT = 18101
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


def ai_chat(opener, csrf, message):
    return req(opener, "POST", "/api/ai/chat", {"message": message}, csrf)


def approve(opener, csrf, token):
    return req(opener, "POST", "/api/ai/approve", {"token": token}, csrf)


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
        # wait for server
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
                   {"name": "Health A", "email": "ha@test.local", "password": "password123", "lang": "en"})
        check("register A", s == 201, str(r))
        uid_a = r.get("user", {}).get("id")
        s, r = req(a, "POST", "/api/auth/login",
                   {"email": "ha@test.local", "password": "password123"})
        check("login A", s == 200 and r.get("csrf_token"), str(r))
        csrf_a = r.get("csrf_token")

        b = make_opener()
        req(b, "POST", "/api/auth/register",
            {"name": "Health B", "email": "hb@test.local", "password": "password123", "lang": "en"})
        s, r = req(b, "POST", "/api/auth/login",
                   {"email": "hb@test.local", "password": "password123"})
        csrf_b = r.get("csrf_token")

        anon = make_opener()

        # manifest
        s, r = req(a, "GET", "/api/v2")
        check("manifest lists health", s == 200 and any(m.get("slug") == "health" for m in r.get("modules", [])), str(r))

        # unauthenticated
        s, r = req(anon, "GET", "/api/v2/health/summary")
        check("unauth summary 401", s == 401, str(s))
        s, r = req(anon, "POST", "/api/v2/health/logs", {"kind": "weight", "value": 70}, None)
        check("unauth create 401", s == 401, str(s))

        # logs: weight, bp, sugar, sleep, water, steps
        s, r = req(a, "POST", "/api/v2/health/logs", {"kind": "weight", "value": 72, "log_date": "2026-12-01"}, csrf_a)
        check("create weight log", s == 201 and r.get("item", {}).get("value") == 72, str(r))
        w_id = r.get("item", {}).get("id")
        s, r = req(a, "POST", "/api/v2/health/logs", {"kind": "bp", "value": 120, "value2": 80, "log_date": "2026-12-01"}, csrf_a)
        check("create bp log", s == 201 and r.get("item", {}).get("value2") == 80, str(r))
        for kind, val, logd in (("sugar", 95, "2026-12-01"), ("sleep", 7.5, "2026-12-01"),
                             ("water", 8, "2026-12-01"), ("steps", 8000, "2026-11-20")):
            # NOTE: the steps log uses 2026-11-20 (outside the 7-day window)
            # so it does not add to today's steps in the section-103 checks
            # below, which log 6000 steps for today and expect today == 6000.
            # (Hardcoded 2026-12-01 collided with today on 2026-12-01 and
            # summed to 14000, failing 4 dashboard checks.)
            s, r = req(a, "POST", "/api/v2/health/logs", {"kind": kind, "value": val, "log_date": logd}, csrf_a)
            check("create %s log" % kind, s == 201, str(r))
        s, r = req(a, "GET", "/api/v2/health/logs?kind=weight")
        check("list weight logs", s == 200 and len(r.get("items", [])) == 1, str(r))
        s, r = req(a, "GET", "/api/v2/health/logs?kind=nope")
        check("list invalid kind 400", s == 400, str(s))
        s, r = req(a, "POST", "/api/v2/health/logs", {"kind": "nope", "value": 1}, csrf_a)
        check("create invalid kind 400", s == 400, str(s))
        s, r = req(a, "POST", "/api/v2/health/logs", {"kind": "weight", "value": 9999}, csrf_a)
        check("create weight out of range 400", s == 400, str(s))
        s, r = req(a, "POST", "/api/v2/health/logs", {"kind": "bp", "value": 120}, csrf_a)
        check("create bp without diastolic 400", s == 400, str(s))
        s, r = req(a, "POST", "/api/v2/health/logs", {"kind": "weight", "value": 70, "log_date": "2026-13-01"}, csrf_a)
        check("create bad date 400", s == 400, str(s))

        # profile + BMI
        s, r = req(a, "PUT", "/api/v2/health/profile", {"height_cm": 170}, csrf_a)
        check("set height", s == 200 and r.get("height_cm") == 170, str(r))
        s, r = req(a, "GET", "/api/v2/health/bmi")
        check("bmi computed", s == 200 and r.get("bmi") == 24.9 and "formula" in str(r), str(r))
        s, r = req(b, "GET", "/api/v2/health/bmi")
        check("bmi missing data -> null", s == 200 and r.get("bmi") is None, str(r))
        s, r = req(a, "PUT", "/api/v2/health/profile", {"height_cm": 999}, csrf_a)
        check("height out of range 400", s == 400, str(s))

        # medicines (linked to v1 reminders)
        s, r = req(a, "POST", "/api/v2/health/medicines",
                   {"name": "Napa", "dose": "500mg", "times_per_day": 2, "times": "08:00,20:00"}, csrf_a)
        check("create medicine", s == 201 and len(r.get("reminder_ids", [])) == 2, str(r))
        med_id = r.get("item", {}).get("id")
        s, r = req(a, "GET", "/api/reminders")
        check("medicine created v1 reminders", s == 200 and any("Napa" in x.get("title", "") for x in r.get("reminders", r if isinstance(r, list) else [])), str(r)[:300])
        s, r = req(a, "POST", "/api/v2/health/medicines",
                   {"name": "X", "dose": "", "times_per_day": 2, "times": "25:00"}, csrf_a)
        check("medicine bad time 400", s == 400, str(s))
        s, r = req(a, "DELETE", "/api/v2/health/medicines/%s" % med_id, None, csrf_a)
        check("delete medicine", s == 200, str(r))
        s, r = req(a, "GET", "/api/reminders")
        rem = r.get("reminders", r if isinstance(r, list) else [])
        check("medicine delete removed reminders", not any("Napa" in x.get("title", "") for x in rem), str(r)[:200])

        # workouts
        s, r = req(a, "POST", "/api/v2/health/workouts",
                   {"activity": "walking", "minutes": 30, "log_date": "2026-12-01"}, csrf_a)
        check("create workout", s == 201, str(r))
        wk_id = r.get("item", {}).get("id")
        s, r = req(a, "POST", "/api/v2/health/workouts", {"activity": "x", "minutes": 0}, csrf_a)
        check("workout 0 min 400", s == 400, str(s))
        s, r = req(a, "GET", "/api/v2/health/workouts")
        check("list workouts", s == 200 and len(r.get("items", [])) == 1, str(r))
        s, r = req(a, "DELETE", "/api/v2/health/workouts/%s" % wk_id, None, csrf_a)
        check("delete workout", s == 200, str(r))

        # periods
        s, r = req(a, "POST", "/api/v2/health/periods",
                   {"start_date": "2026-12-01", "cycle_length": 28}, csrf_a)
        check("create period", s == 201, str(r))
        per_id = r.get("item", {}).get("id")
        s, r = req(a, "GET", "/api/v2/health/period/next")
        check("next period estimate", s == 200 and r.get("next", {}).get("date") == "2026-12-29"
              and "Estimate" in str(r.get("next", {})), str(r))
        s, r = req(a, "POST", "/api/v2/health/periods", {"start_date": "2026-12-01", "cycle_length": 5}, csrf_a)
        check("period bad cycle 400", s == 400, str(s))
        s, r = req(a, "DELETE", "/api/v2/health/periods/%s" % per_id, None, csrf_a)
        check("delete period", s == 200, str(r))

        # allergies + emergency card
        s, r = req(a, "POST", "/api/v2/health/allergies", {"name": "peanut", "severity": "severe"}, csrf_a)
        check("create allergy", s == 201, str(r))
        al_id = r.get("item", {}).get("id")
        s, r = req(a, "PUT", "/api/v2/health/emergency",
                   {"blood_group": "O+", "doctor_name": "Dr A", "doctor_phone": "01000000000"}, csrf_a)
        check("update emergency card", s == 200 and r.get("card", {}).get("blood_group") == "O+", str(r))
        s, r = req(a, "GET", "/api/v2/health/emergency")
        check("get emergency card", s == 200 and r.get("card", {}).get("doctor_name") == "Dr A", str(r))
        s, r = req(a, "DELETE", "/api/v2/health/allergies/%s" % al_id, None, csrf_a)
        check("delete allergy", s == 200, str(r))

        # goals + milestones
        s, r = req(a, "POST", "/api/v2/health/goals",
                   {"title": "Walk daily", "target_date": "2026-12-31",
                    "milestones": ["Walk 5k steps", "Walk 8k steps"]}, csrf_a)
        check("create health goal", s == 201 and r.get("item", {}).get("pct") == 0, str(r))
        goal = r.get("item", {})
        ms_id = goal.get("milestones", [{}])[0].get("id")
        s, r = req(a, "POST", "/api/v2/health/milestones/%s/toggle" % ms_id, {}, csrf_a)
        check("toggle milestone", s == 200 and r.get("item", {}).get("done") == 1, str(r))
        s, r = req(a, "POST", "/api/v2/health/goals/%s/milestones" % goal["id"], {"title": "Walk 10k"}, csrf_a)
        check("add milestone", s == 201, str(r))
        s, r = req(a, "GET", "/api/v2/health/goals")
        check("goal pct 33 after toggle", s == 200 and r.get("items", [{}])[0].get("pct") == 33, str(r))
        s, r = req(a, "DELETE", "/api/v2/health/goals/%s" % goal["id"], None, csrf_a)
        check("delete goal", s == 200, str(r))

        # summary
        s, r = req(a, "GET", "/api/v2/health/summary")
        check("summary latest weight", s == 200 and r.get("latest", {}).get("weight", {}).get("value") == 72
              and r.get("bmi") == 24.9 and "disclaimer" in str(r), str(r))

        # ownership: user B cannot touch A's log
        s, r = req(b, "DELETE", "/api/v2/health/logs/%s" % w_id, None, csrf_b)
        check("other user delete log 403", s == 403, str(s))
        s, r = req(a, "DELETE", "/api/v2/health/logs/%s" % w_id, None, csrf_a)
        check("delete weight log", s == 200, str(r))
        s, r = req(a, "DELETE", "/api/v2/health/logs/%s" % w_id, None, csrf_a)
        check("delete missing log 404", s == 404, str(s))

        # AI intents via chat + approve
        s, r = ai_chat(a, csrf_a, "log my weight 75")
        pv = r.get("preview") or {}
        check("ai weight preview", s == 200 and pv.get("kind") == "health_log_create", str(r))
        s, r = approve(a, csrf_a, pv.get("token"))
        check("ai weight approve executed", s == 200 and r.get("executed") is True, str(r))
        s, r = req(a, "GET", "/api/v2/health/logs?kind=weight")
        check("ai weight log stored", s == 200 and r.get("items", [{}])[0].get("value") == 75, str(r))
        s, r = ai_chat(a, csrf_a, "my bmi")
        check("ai bmi reply", s == 200 and "BMI" in str(r.get("reply", "")) and r.get("preview") is None, str(r))
        s, r = ai_chat(a, csrf_a, "medicine Paracetamol 500mg twice a day")
        pv = r.get("preview") or {}
        check("ai medicine preview", s == 200 and pv.get("kind") == "health_medicine_create", str(r))
        s, r = approve(a, csrf_a, pv.get("token"))
        check("ai medicine approve", s == 200 and r.get("executed") is True, str(r))
        s, r = req(a, "GET", "/api/v2/health/medicines")
        check("ai medicine stored", s == 200 and any("Paracetamol" in x.get("name", "") for x in r.get("items", [])), str(r))
        s, r = ai_chat(a, csrf_a, "period started")
        pv = r.get("preview") or {}
        check("ai period preview", s == 200 and pv.get("kind") == "health_period_create", str(r))
        s, r = ai_chat(a, csrf_a, "workout running 30 min")
        pv = r.get("preview") or {}
        check("ai workout preview", s == 200 and pv.get("kind") == "health_workout_create"
              and "30 min" in pv.get("summary", ""), str(r))

        # frontend file served
        s, r = req(a, "GET", "/static/v2/health.js")
        check("health.js served", s == 200, str(s))


        # ---------------- v3: health ----------------
        from datetime import date as _date, timedelta as _td
        TODAY_H = _date.today().isoformat()
        NEXT_WEEK = (_date.today() + _td(days=19)).isoformat()
        s, r = req(a, "GET", "/api/v2")
        check("manifest health v3 features", s == 200 and any(
            m.get("slug") == "health" and all(x in m.get("features", []) for x in (102, 104, 110, 111, 113, 115, 118, 119, 121, 122, 124))
            for m in r.get("modules", [])), str(r)[:200])

        # 102 lab reports + comparison (no diagnosis)
        s, r = req(a, "POST", "/api/v2/health/lab-reports", {"test_name": "HbA1c", "result_value": 5.8, "unit": "%", "ref_low": 4, "ref_high": 5.7, "report_date": "2026-11-01"}, csrf_a)
        check("lab report create", s == 201, str(r)[:200])
        lab1 = r.get("item", {}).get("id")
        s, r = req(a, "POST", "/api/v2/health/lab-reports", {"test_name": "HbA1c", "result_value": 5.4, "unit": "%", "ref_low": 4, "ref_high": 5.7, "report_date": TODAY_H}, csrf_a)
        check("lab report second create", s == 201, str(r)[:200])
        s, r = req(a, "GET", "/api/v2/health/lab-reports/compare?test=HbA1c")
        check("lab compare delta -0.4 in ref", s == 200 and r.get("change") == -0.4 and r.get("flag") == "in_reference", str(r)[:300])
        s, r = req(a, "POST", "/api/v2/health/lab-reports", {"test_name": "x"}, csrf_a)
        check("lab report missing value 400", s == 400, str(s))
        s, r = req(b, "GET", "/api/v2/health/lab-reports/%s" % lab1, None, csrf_b)
        check("other user lab report 403/404", s in (403, 404), str(s))

        # 104 food diary + weekly (no calories anywhere)
        s, r = req(a, "POST", "/api/v2/health/food-diary", {"meal": "lunch", "dish": "Dal Bhat", "log_date": TODAY_H}, csrf_a)
        check("food diary create", s == 201, str(r)[:200])
        s, r = req(a, "GET", "/api/v2/health/food-diary/weekly")
        check("food diary weekly", s == 200 and any(x.get("meal") == "lunch" for x in r.get("by_meal", [])), str(r)[:200])

        # 110 vaccinations (7-day reminder auto-scheduled)
        s, r = req(a, "POST", "/api/v2/health/vaccinations", {"person": "Ayaan", "vaccine": "MMR", "due_date": NEXT_WEEK}, csrf_a)
        check("vaccination create", s == 201, str(r)[:200])
        vac_id = r.get("item", {}).get("id")
        s, r = req(a, "GET", "/api/v2/health/scheduled")
        check("vaccine reminder scheduled", s == 200 and any(j.get("kind") == "health_vaccine_due" for j in r.get("items", [])), str(r)[:300])

        # 111 mood + weekly + breathing steps
        s, r = req(a, "POST", "/api/v2/health/mood", {"mood": "good", "log_date": TODAY_H, "activity": "Walk"}, csrf_a)
        check("mood create", s == 201, str(r)[:200])
        s, r = req(a, "GET", "/api/v2/health/mood/weekly")
        check("mood weekly breathing", s == 200 and r.get("breathing_en") and len(r.get("by_mood", [])) == 1, str(r)[:200])

        # 112 meditation + streak
        s, r = req(a, "POST", "/api/v2/health/meditation", {"type": "breathing", "minutes": 10, "log_date": TODAY_H}, csrf_a)
        check("meditation create", s == 201, str(r)[:200])
        s, r = req(a, "GET", "/api/v2/health/meditation/streak")
        check("meditation streak 1", s == 200 and r.get("streak_days") == 1 and r.get("minutes_7d") == 10, str(r)[:200])

        # 113 sick plan + fever readings
        s, r = req(a, "POST", "/api/v2/health/sick-plans", {"symptoms": "Fever and cough", "start_date": TODAY_H}, csrf_a)
        check("sick plan create", s == 201, str(r)[:200])
        sick_id = r.get("item", {}).get("id")
        s, r = req(a, "POST", "/api/v2/health/sick-plans/%s/fever" % sick_id, {"temp": 101.5, "measured_at": "08:00"}, csrf_a)
        check("fever reading create", s == 201, str(r)[:200])
        s, r = req(a, "GET", "/api/v2/health/sick-plans/%s/fever" % sick_id)
        check("fever list", s == 200 and len(r.get("items", [])) == 1, str(r)[:200])

        # 115 eye + 116 dental
        s, r = req(a, "POST", "/api/v2/health/eye", {"checkup_date": TODAY_H, "glasses_power": "-1.5", "next_checkup": NEXT_WEEK}, csrf_a)
        check("eye checkup create", s == 201, str(r)[:200])
        s, r = req(a, "POST", "/api/v2/health/dental", {"visit_date": TODAY_H, "treatment": "Cleaning", "dentist": "Dr. Karim", "fee": 1500, "next_checkup": NEXT_WEEK}, csrf_a)
        check("dental visit create", s == 201, str(r)[:200])

        # 117 screen time + weekly
        s, r = req(a, "POST", "/api/v2/health/screen", {"log_date": TODAY_H, "minutes": 180, "app_name": "YouTube"}, csrf_a)
        check("screen log create", s == 201, str(r)[:200])
        s, r = req(a, "GET", "/api/v2/health/screen/weekly")
        check("screen weekly total 180", s == 200 and r.get("total_minutes") == 180, str(r)[:200])

        # 103 daily steps: dashboard + goal draft/approve + phone-export import
        s, r = req(a, "POST", "/api/v2/health/logs", {"kind": "steps", "value": 6000, "log_date": TODAY_H}, csrf_a)
        check("steps log today 6000", s == 201, str(r)[:200])
        s, r = req(a, "GET", "/api/v2/health/steps")
        check("steps dashboard today", s == 200 and r.get("today_steps") == 6000 and r.get("goal") is None, str(r)[:300])
        s, r = req(a, "POST", "/api/v2/health/steps/goal-draft", {"goal": 10000}, csrf_a)
        check("steps goal draft preview", s == 200 and r.get("goal") == 10000 and r.get("remaining_today") == 4000 and r.get("preview") is True, str(r)[:300])
        s, r = req(a, "GET", "/api/v2/health/steps")
        check("goal draft did NOT save", s == 200 and r.get("goal") is None, str(r)[:200])
        s, r = req(a, "POST", "/api/v2/health/steps/goal", {"goal": 10000}, csrf_a)
        check("steps goal set on approval", s == 201 and r.get("goal") == 10000, str(r)[:200])
        s, r = req(a, "GET", "/api/v2/health/steps")
        check("steps dashboard goal + remaining", s == 200 and r.get("goal") == 10000 and r.get("remaining") == 4000 and r.get("streak_days") == 0, str(r)[:300])
        y1 = (_date.today() + _td(days=-1)).isoformat()
        y2 = (_date.today() + _td(days=-2)).isoformat()
        y3 = (_date.today() + _td(days=-3)).isoformat()
        s, r = req(a, "POST", "/api/v2/health/steps/import", {"text": "%s, 12000 steps\n%s: 11000\nnot a line" % (y1, y2)}, csrf_a)
        check("steps import phone export", s == 201 and r.get("imported") == 2 and r.get("skipped_invalid") == 1, str(r)[:300])
        s, r = req(a, "POST", "/api/v2/health/steps/import", {"text": "%s, 12000 steps\n%s: 11000" % (y1, y2)}, csrf_a)
        check("steps import skips duplicates", s == 201 and r.get("imported") == 0 and r.get("skipped_existing") == 2, str(r)[:300])
        s, r = req(a, "POST", "/api/v2/health/steps/import", {"text": '[{"date": "%s", "steps": 9000}]' % y3}, csrf_a)
        check("steps import JSON list", s == 201 and r.get("imported") == 1, str(r)[:200])
        s, r = req(a, "GET", "/api/v2/health/steps")
        check("steps streak 2 days over goal", s == 200 and r.get("streak_days") == 2 and r.get("avg_7d") == 5428.6, str(r)[:300])
        s, r = req(a, "POST", "/api/v2/health/steps/import", {"text": "hello world"}, csrf_a)
        check("steps import no lines -> 400", s == 400, str(s))
        s, r = req(a, "POST", "/api/v2/health/steps/goal", {"goal": 5}, csrf_a)
        check("steps goal too small -> 400", s == 400, str(s))

        # 117 screen break plan: preview + approve -> reminders start
        s, r = req(a, "GET", "/api/v2/health/screen/plan")
        check("screen plan preview", s == 200 and r.get("total_minutes") == 180 and r.get("break_plan_draft", {}).get("times") == ["17:00"] and r.get("reminders_active") == 0, str(r)[:300])
        s, r = req(a, "POST", "/api/v2/health/screen/break-plan", {"times": ["11:00", "18:00"]}, csrf_a)
        check("screen break plan starts reminders", s == 201 and len(r.get("job_ids", [])) == 2, str(r)[:300])
        s, r = req(a, "GET", "/api/v2/health/screen/plan")
        check("screen plan shows active reminders", s == 200 and r.get("reminders_active") == 2, str(r)[:200])
        s, r = req(a, "GET", "/api/v2/health/scheduled")
        check("break jobs listed in scheduled", s == 200 and sum(1 for j in r.get("items", []) if j.get("kind") == "health_eye_break") == 2, str(r)[:300])
        s, r = req(a, "POST", "/api/v2/health/screen/break-plan", {"times": ["25:00"]}, csrf_a)
        check("screen break plan bad time -> 400", s == 400, str(s))
        s, r = req(a, "POST", "/api/v2/health/screen/break-plan", {"times": ["08:00", "09:00", "10:00", "11:00", "12:00", "13:00"]}, csrf_a)
        check("screen break plan too many -> 400", s == 400, str(s))

        # 118 mother & child — completes the v2 partial (pregnancy checkups,
        # child growth, child checkups, mother's rest/food + doctor advice)
        s, r = req(a, "POST", "/api/v2/health/mothers", {"name": "Mim", "due_date": "2027-03-01", "checkup_date": TODAY_H, "rest_food": "Rest + milk, egg, vegetables", "doctor_advice": "Iron tablet daily"}, csrf_a)
        check("mother record create", s == 201 and r["item"].get("doctor_advice") == "Iron tablet daily", str(r)[:200])
        s, r = req(a, "POST", "/api/v2/health/children", {"name": "Ayaan", "birth_date": "2025-06-01"}, csrf_a)
        check("child create", s == 201, str(r)[:200])
        child_id = r.get("item", {}).get("id")
        s, r = req(a, "POST", "/api/v2/health/children/%s/growth" % child_id, {"weight": 9.5, "height": 75, "measured_date": TODAY_H}, csrf_a)
        check("child growth create", s == 201, str(r)[:200])
        s, r = req(a, "POST", "/api/v2/health/children/%s/checkups" % child_id, {"type": "6-month checkup", "checkup_date": TODAY_H}, csrf_a)
        check("child checkup create", s == 201, str(r)[:200])
        s, r = req(a, "GET", "/api/v2/health/children/%s/growth" % child_id)
        check("child growth list", s == 200 and len(r.get("items", [])) == 1, str(r)[:200])
        s, r = req(b, "GET", "/api/v2/health/children/%s/growth" % child_id, None, csrf_b)
        check("other user child growth 403/404", s in (403, 404), str(s))

        # 119 elderly + readings
        s, r = req(a, "POST", "/api/v2/health/elderly", {"name": "Abba", "relation": "father", "medicines": "Pressure tablet morning", "checkup_date": NEXT_WEEK}, csrf_a)
        check("elderly create", s == 201, str(r)[:200])
        eld_id = r.get("item", {}).get("id")
        s, r = req(a, "POST", "/api/v2/health/elderly/%s/readings" % eld_id, {"kind": "bp", "value": 130, "value2": 85, "log_date": TODAY_H}, csrf_a)
        check("elderly bp reading", s == 201, str(r)[:200])

        # 121 healthy meal plan + to grocery
        s, r = req(a, "POST", "/api/v2/health/meal-plans", {"week_start": TODAY_H, "day": "sat", "meal": "lunch", "dish": "Brown rice + vegetables", "goal": "sugar_control"}, csrf_a)
        check("healthy meal plan create", s == 201, str(r)[:200])
        s, r = req(a, "POST", "/api/v2/health/meal-plans/to-grocery", {"week_start": TODAY_H}, csrf_a)
        check("meal plan to grocery", s == 200 and r.get("count") == 1, str(r)[:200])

        # 122 morning walk + weekly
        s, r = req(a, "POST", "/api/v2/health/walks", {"walk_date": TODAY_H, "minutes": 30, "route": "Park loop", "steps_goal": 8000}, csrf_a)
        check("walk create", s == 201, str(r)[:200])
        s, r = req(a, "GET", "/api/v2/health/walks/weekly")
        check("walks weekly 30 min", s == 200 and r.get("minutes_7d") == 30, str(r)[:200])

        # 124 emergency draft (draft only — never sent)
        s, r = req(a, "POST", "/api/v2/health/emergency-drafts/generate", {"situation": "Father fell at home", "hospital": "Dhaka Medical College"}, csrf_a)
        check("emergency draft generate", s == 201 and "999" in r.get("draft_en", "") and "Dhaka Medical College" in r.get("draft_en", ""), str(r)[:300])
        check("emergency draft note", "never calls" in r.get("note_en", ""), str(r)[:200])

        # schedule endpoint + validation
        s, r = req(a, "POST", "/api/v2/health/schedule", {"kind": "nope", "payload": {}, "run_at": "2030-01-01 08:00:00"}, csrf_a)
        check("health schedule bad kind 400", s == 400, str(s))
        s, r = req(a, "POST", "/api/v2/health/schedule", {"kind": "health_walk_reminder", "payload": {"route": "Park loop"}, "run_at": "2020-01-01 07:00:00", "repeat": "daily"}, csrf_a)
        check("health schedule walk daily 201", s == 201 and r.get("job_id"), str(r)[:200])

        # scheduler smoke test: vaccine-due job with past run_at -> reminder
        s, r = req(a, "POST", "/api/v2/health/schedule", {"kind": "health_vaccine_due", "payload": {"vaccination_id": vac_id}, "run_at": "2020-01-01 08:00:00"}, csrf_a)
        check("health schedule vaccine past 201", s == 201, str(r)[:200])
        sys.path.insert(0, TMP)
        import scheduler as _sched
        _ran, _failed = _sched.run_due_once()
        check("scheduler ran vaccine job", _ran >= 1 and _failed == 0, "ran=%s failed=%s" % (_ran, _failed))
        s, r = req(a, "GET", "/api/reminders")
        _rems = r.get("reminders", r if isinstance(r, list) else [])
        check("scheduler created vaccine reminder", s == 200 and any("MMR" in (x.get("title") or "") for x in _rems), str(r)[:300])

        # v3 AI intents
        s, r = ai_chat(a, csrf_a, "feeling good today")
        pv = r.get("preview") or {}
        check("ai mood preview", s == 200 and pv.get("kind") == "health_mood_add" and pv.get("token"), str(r)[:300])
        if pv.get("token"):
            s, r = approve(a, csrf_a, pv.get("token"))
            check("ai mood approve", s == 200 and r.get("executed") is True, str(r)[:200])
        s, r = ai_chat(a, csrf_a, "pending vaccines")
        check("ai vaccine list", s == 200 and "MMR" in str(r.get("reply", "")), str(r)[:300])
        s, r = ai_chat(a, csrf_a, "morning walk 20 min")
        pv = r.get("preview") or {}
        check("ai walk preview", s == 200 and pv.get("kind") == "health_walk_add", str(r)[:300])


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
