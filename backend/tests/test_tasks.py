"""Tests for the tasks v2 module. Stdlib only.

Copies app/ to /tmp/v2test_tasks/, starts a fresh server on
PORT=18232, registers two users, exercises every tasks route
(incl. 401/403/400 negatives) and the AI intents via /api/ai/chat.
Prints PASS n/n and exits non-zero on any failure.
"""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import date, timedelta
from http.cookiejar import CookieJar

APP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
TMP = "/tmp/v2test_tasks"
PORT = 18232
BASE = "http://127.0.0.1:%d" % PORT
TODAY = date.today().isoformat()
YESTERDAY = (date.today() - timedelta(days=1)).isoformat()

passed = [0]
total = [0]


def check(name, cond, extra=""):
    total[0] += 1
    if cond:
        passed[0] += 1
        print("PASS %s" % name)
    else:
        print("FAIL %s %s" % (name, extra))


class Client:
    def __init__(self):
        self.jar = CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
        self.csrf = None

    def req(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        r = urllib.request.Request(BASE + path, data=data, method=method)
        r.add_header("Content-Type", "application/json")
        if self.csrf:
            r.add_header("X-CSRF-Token", self.csrf)
        try:
            with self.opener.open(r, timeout=10) as resp:
                return resp.status, json.loads(resp.read() or b"{}")
        except urllib.error.HTTPError as e:
            try:
                return e.code, json.loads(e.read() or b"{}")
            except Exception:
                return e.code, {}

    def login(self, email, password):
        s, d = self.req("POST", "/api/auth/login", {"email": email, "password": password})
        assert s == 200, (s, d)
        s, d = self.req("GET", "/api/csrf")
        assert s == 200, (s, d)
        self.csrf = d.get("csrf_token")


def _ignore(dirpath, names):
    out = []
    for n in names:
        if n == "__pycache__" or n == "app.db":
            out.append(n)
        elif n == "uploads" and os.path.abspath(dirpath) == os.path.abspath(APP):
            out.append(n)
    return out


def main():
    if os.path.exists(TMP):
        shutil.rmtree(TMP)
    shutil.copytree(APP, TMP, ignore=_ignore)
    env = dict(os.environ, PORT=str(PORT), CAPTCHA_TEST_MODE="1")
    errf = open(os.path.join(TMP, "server.err"), "w")
    proc = subprocess.Popen([sys.executable, "server.py"], cwd=TMP, env=env,
                            stdout=subprocess.DEVNULL, stderr=errf)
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

        u1 = Client()
        s, d = u1.req("POST", "/api/auth/register",
                      {"name": "Task One", "email": "task1@example.com", "password": "password123", "lang": "en"})
        check("register user1", s == 201, str(d))
        u1.login("task1@example.com", "password123")

        u2 = Client()
        s, d = u2.req("POST", "/api/auth/register",
                      {"name": "Task Two", "email": "task2@example.com", "password": "password123", "lang": "en"})
        check("register user2", s == 201, str(d))
        u2_id = d.get("user", {}).get("id")
        check("register user2 returns id", isinstance(u2_id, int), str(d)[:200])
        u2.login("task2@example.com", "password123")

        anon = Client()
        s, d = anon.req("GET", "/api/v2/tasks")
        check("unauthenticated 401", s == 401, str(s))

        # ---- lists ----
        s, d = u1.req("POST", "/api/v2/tasks/lists", {"name": "বাজার", "kind": "grocery"})
        check("create list", s == 201 and d.get("list", {}).get("id"), str(d))
        list_id = d["list"]["id"]
        s, d = u1.req("POST", "/api/v2/tasks/lists", {"name": "Study", "kind": "study"})
        check("create second list", s == 201, str(d))
        list2_id = d["list"]["id"]
        s, d = u1.req("POST", "/api/v2/tasks/lists", {"name": "Bad", "kind": "nope"})
        check("invalid list kind 400", s == 400, str(s))
        s, d = u1.req("GET", "/api/v2/tasks/lists")
        check("list lists", s == 200 and len(d.get("items", [])) == 2, str(d))
        s, d = u2.req("GET", "/api/v2/tasks/lists/%d" % list_id)
        check("other user list 403", s == 403, str(s))
        s, d = u1.req("PUT", "/api/v2/tasks/lists/%d" % list_id, {"name": "বাজার (সাপ্তাহিক)"})
        check("update list", s == 200 and d["list"]["name"].startswith("বাজার"), str(d))

        # ---- tasks ----
        s, d = u1.req("POST", "/api/v2/tasks",
                      {"title": "Buy rice", "list_id": list_id, "priority": "high",
                       "due_date": TODAY, "notes": "5 kg"})
        check("create task", s == 201 and d.get("task", {}).get("id"), str(d))
        task_id = d["task"]["id"]
        s, d = u1.req("POST", "/api/v2/tasks",
                      {"title": "Read chapter", "list_id": list2_id, "priority": "low",
                       "due_date": TODAY, "recurrence": "daily"})
        check("create recurring task", s == 201, str(d))
        rec_id = d["task"]["id"]
        s, d = u1.req("POST", "/api/v2/tasks", {"title": ""})
        check("empty title 400", s == 400, str(s))
        s, d = u1.req("POST", "/api/v2/tasks", {"title": "X", "priority": "urgent"})
        check("invalid priority 400", s == 400, str(s))
        s, d = u1.req("POST", "/api/v2/tasks", {"title": "X", "list_id": 999999})
        check("unknown list 404", s == 404, str(s))
        s, d = u1.req("GET", "/api/v2/tasks")
        items = d.get("items", [])
        check("tasks sorted high priority first", s == 200 and items and items[0]["priority"] == "high", str(d))
        s, d = u1.req("GET", "/api/v2/tasks/%d" % task_id)
        check("get task", s == 200 and d["task"]["title"] == "Buy rice", str(d))
        s, d = u2.req("GET", "/api/v2/tasks/%d" % task_id)
        check("other user task 403", s == 403, str(s))
        s, d = u1.req("GET", "/api/v2/tasks/999999")
        check("missing task 404", s == 404, str(s))
        s, d = u1.req("PUT", "/api/v2/tasks/%d" % task_id, {"status": "doing"})
        check("update task status", s == 200 and d["task"]["status"] == "doing", str(d))
        s, d = u2.req("PUT", "/api/v2/tasks/%d" % task_id, {"title": "Hacked"})
        check("other user update 403", s == 403, str(s))

        # subtasks + progress
        s, d = u1.req("POST", "/api/v2/tasks", {"title": "Buy oil", "parent_id": task_id})
        check("create subtask", s == 201, str(d))
        sub_id = d["task"]["id"]
        s, d = u1.req("GET", "/api/v2/tasks/%d" % task_id)
        check("parent progress 0% with undone subtask", s == 200 and d["task"]["progress_pct"] == 0, str(d))
        s, d = u1.req("POST", "/api/v2/tasks/%d/done" % sub_id, {})
        check("done subtask", s == 200, str(d))
        s, d = u1.req("GET", "/api/v2/tasks/%d" % task_id)
        check("parent progress 100% after subtask done", s == 200 and d["task"]["progress_pct"] == 100, str(d))
        s, d = u1.req("POST", "/api/v2/tasks/%d/done" % rec_id, {})
        check("done recurring task spawns next occurrence", s == 200 and d.get("next_occurrence_id"), str(d))
        s, d = u1.req("GET", "/api/v2/tasks/%d" % d.get("next_occurrence_id", 0))
        check("next occurrence due tomorrow", s == 200 and d["task"]["due_date"] == (date.today() + timedelta(days=1)).isoformat(), str(d))
        s, d = u1.req("POST", "/api/v2/tasks/%d/undone" % sub_id, {})
        check("undone subtask", s == 200 and d["task"]["status"] == "todo", str(d))

        # ---- habits ----
        s, d = u1.req("POST", "/api/v2/tasks/habits",
                      {"name": "Morning walk", "time_of_day": "morning", "target_per_week": 5})
        check("create habit", s == 201 and d.get("habit", {}).get("id"), str(d))
        habit_id = d["habit"]["id"]
        s, d = u1.req("POST", "/api/v2/tasks/habits", {"name": "Bad", "time_of_day": "noon"})
        check("invalid time_of_day 400", s == 400, str(s))
        s, d = u1.req("POST", "/api/v2/tasks/habits/%d/checkin" % habit_id, {"date": YESTERDAY})
        check("checkin yesterday", s == 201 and d["habit"]["streak"] == 1, str(d))
        s, d = u1.req("POST", "/api/v2/tasks/habits/%d/checkin" % habit_id, {})
        check("checkin today streak 2", s == 201 and d["habit"]["streak"] == 2, str(d))
        s, d = u1.req("POST", "/api/v2/tasks/habits/%d/checkin" % habit_id, {})
        check("duplicate checkin idempotent", s == 201 and d["habit"]["streak"] == 2, str(d))
        s, d = u2.req("POST", "/api/v2/tasks/habits/%d/checkin" % habit_id, {})
        check("other user checkin 403", s == 403, str(s))
        s, d = u1.req("POST", "/api/v2/tasks/habits/%d/checkin" % habit_id, {"date": "2999-01-01"})
        check("future checkin 400", s == 400, str(s))
        s, d = u1.req("GET", "/api/v2/tasks/habits")
        check("list habits with streak", s == 200 and d["items"][0]["streak"] == 2, str(d))
        s, d = u1.req("GET", "/api/v2/tasks/habits/summary")
        check("habits weekly summary", s == 200 and d["week_total_hits"] == 2, str(d))
        s, d = u1.req("POST", "/api/v2/tasks/habits/%d/uncheckin" % habit_id, {"date": YESTERDAY})
        check("uncheckin yesterday", s == 200 and d["habit"]["streak"] == 1, str(d))
        s, d = u1.req("GET", "/api/v2/tasks/habits/%d" % habit_id)
        check("get habit", s == 200 and d["habit"]["name"] == "Morning walk", str(d))
        s, d = u1.req("PUT", "/api/v2/tasks/habits/%d" % habit_id, {"target_per_week": 6})
        check("update habit", s == 200 and d["habit"]["target_per_week"] == 6, str(d))

        # ---- focus ----
        s, d = u1.req("POST", "/api/v2/tasks/focus", {"minutes": 25, "kind": "focus", "task_id": task_id})
        check("log focus session", s == 201 and d.get("session", {}).get("minutes") == 25, str(d))
        s, d = u1.req("POST", "/api/v2/tasks/focus", {"minutes": 0, "kind": "focus"})
        check("invalid focus minutes 400", s == 400, str(s))
        s, d = u1.req("POST", "/api/v2/tasks/focus", {"minutes": 25, "task_id": 999999})
        check("focus on unknown task 404", s == 404, str(s))
        s, d = u1.req("GET", "/api/v2/tasks/focus?days=7")
        check("focus list totals 25 min", s == 200 and d.get("focus_minutes") == 25, str(d))

        # ---- review ----
        s, d = u1.req("GET", "/api/v2/tasks/review?period=daily")
        check("daily review counts done tasks", s == 200 and d.get("tasks_done") == 1 and d.get("focus_minutes") == 25, str(d))
        s, d = u1.req("GET", "/api/v2/tasks/review?period=weekly")
        check("weekly review counts habit hits", s == 200 and d.get("habit_hits") == 1, str(d))
        s, d = u1.req("GET", "/api/v2/tasks/review?period=monthly")
        check("invalid period 400", s == 400, str(s))

        # ---- deletes ----
        s, d = u2.req("DELETE", "/api/v2/tasks/%d" % task_id)
        check("other user delete 403", s == 403, str(s))
        s, d = u1.req("DELETE", "/api/v2/tasks/%d" % task_id)
        check("delete task (subtask survives)", s == 200, str(d))
        s, d = u1.req("GET", "/api/v2/tasks/%d" % sub_id)
        check("subtask reparented to top-level after parent delete",
              s == 200 and d.get("task", {}).get("parent_id") is None, str(d)[:300])
        s, d = u1.req("DELETE", "/api/v2/tasks/lists/%d" % list2_id)
        check("delete list", s == 200, str(d))
        s, d = u1.req("DELETE", "/api/v2/tasks/habits/%d" % habit_id)
        check("delete habit", s == 200, str(d))
        s, d = u1.req("GET", "/api/v2/tasks/habits/%d" % habit_id)
        check("deleted habit 404", s == 404, str(s))

        # ---- AI intents via chat ----
        s, d = u1.req("POST", "/api/ai/chat", {"message": "add task Buy milk tomorrow"})
        pv = d.get("preview") or {}
        check("AI task_create returns preview", s == 200 and pv.get("kind") == "task_create", str(d))
        if pv.get("token"):
            s, d = u1.req("POST", "/api/ai/approve", {"token": pv["token"]})
            check("approve task_create executes", s == 200 and d.get("executed") is True, str(d))
            s, d = u1.req("GET", "/api/v2/tasks")
            check("approved task exists", s == 200 and any(i["title"] == "Buy milk tomorrow" for i in d.get("items", [])), str(d))
        else:
            check("approve task_create executes", False, "no preview token")
            check("approved task exists", False, "no preview token")
        s, d = u1.req("POST", "/api/v2/tasks/habits", {"name": "Reading", "time_of_day": "night"})
        hid2 = d["habit"]["id"]
        s, d = u1.req("POST", "/api/ai/chat", {"message": "habit check Reading"})
        pv = d.get("preview") or {}
        check("AI habit_checkin returns preview", s == 200 and pv.get("kind") == "habit_checkin", str(d))
        if pv.get("token"):
            s, d = u1.req("POST", "/api/ai/approve", {"token": pv["token"]})
            check("approve habit_checkin executes", s == 200 and d.get("executed") is True, str(d))
            s, d = u1.req("GET", "/api/v2/tasks/habits/%d" % hid2)
            check("habit checked in today", s == 200 and d["habit"]["checked_today"] is True, str(d))
        else:
            check("approve habit_checkin executes", False, "no preview token")
            check("habit checked in today", False, "no preview token")

        s, d = u1.req("GET", "/api/v2")
        check("manifest includes tasks", s == 200 and any(m["slug"] == "tasks" for m in d.get("modules", [])), str(d))

        # ================= v3 additions =================
        from datetime import datetime as _dt, timedelta as _td, timezone as _tz

        # --- Delegation (feature 58) ---
        s, d = anon.req("GET", "/api/v2/tasks/delegations")
        check("v3 unauthenticated delegations -> 401", s == 401, str(s))
        s, d = u1.req("POST", "/api/v2/tasks", {"title": "Buy groceries for dinner", "priority": "medium", "due_date": TODAY})
        check("v3 task to delegate", s == 201, str(d)[:200])
        del_task_id = d["task"]["id"]
        s, d = u1.req("POST", "/api/v2/tasks/%d/delegate" % del_task_id, {"assignee_name": "Task Two"})
        check("v3 delegate task (draft, nobody messaged)", s == 201 and d["delegation"]["status"] == "pending", str(d)[:200])
        del_id = d["delegation"]["id"]
        s, d = u1.req("POST", "/api/v2/tasks/%d/delegate" % del_task_id, {"assignee_name": "Ghost", "assignee_user_id": 999999})
        check("v3 delegate to unknown app user -> 400", s == 400, str(s))
        s, d = u2.req("GET", "/api/v2/tasks/delegations")
        check("v3 other-user delegations are separate", s == 200 and len(d.get("items", [])) == 0, str(d)[:200])
        s, d = u1.req("GET", "/api/v2/tasks/delegations")
        check("v3 list delegations", s == 200 and len(d.get("items", [])) == 1, str(d)[:200])
        s, d = u1.req("PUT", "/api/v2/tasks/delegations/%d" % del_id, {"status": "accepted"})
        check("v3 delegation status accepted", s == 200 and d["delegation"]["status"] == "accepted", str(d)[:200])
        s, d = u1.req("PUT", "/api/v2/tasks/delegations/%d" % del_id, {"status": "fired"})
        check("v3 invalid delegation status -> 400", s == 400, str(s))
        s, d = u2.req("PUT", "/api/v2/tasks/delegations/%d" % del_id, {"status": "done"})
        check("v3 other-user delegation update -> 403", s == 403, str(s))

        # --- Delegation accept/decline by the assigned app user (feature 58) ---
        s, d = u1.req("POST", "/api/v2/tasks/%d/delegate" % del_task_id, {"assignee_name": "Task Two", "assignee_user_id": u2_id})
        check("v3 delegate to app user 201 pending", s == 201 and d["delegation"]["status"] == "pending", str(d)[:200])
        del2_id = d["delegation"]["id"]
        s, d = u2.req("GET", "/api/v2/tasks/delegations")
        check("v3 assignee sees incoming delegation", s == 200 and any(i["id"] == del2_id and i["direction"] == "incoming" for i in d.get("items", [])), str(d)[:300])
        s, d = u1.req("POST", "/api/v2/tasks/delegations/%d/accept" % del2_id)
        check("v3 delegator cannot accept -> 403", s == 403, str(s))
        s, d = u2.req("POST", "/api/v2/tasks/delegations/%d/accept" % del2_id)
        check("v3 assignee accepts delegation", s == 200 and d["delegation"]["status"] == "accepted" and d.get("copied_task_id"), str(d)[:300])
        copied_id = d.get("copied_task_id")
        s, d = u2.req("GET", "/api/v2/tasks?status=todo")
        check("v3 accepted task copied to assignee list", s == 200 and any(t["id"] == copied_id and t["title"] == "Buy groceries for dinner" for t in d.get("items", [])), str(d)[:300])
        s, d = u2.req("POST", "/api/v2/tasks/delegations/%d/accept" % del2_id)
        check("v3 accept twice -> 400", s == 400, str(s))
        s, d = u1.req("POST", "/api/v2/tasks/%d/delegate" % del_task_id, {"assignee_name": "Task Two", "assignee_user_id": u2_id})
        del3_id = d["delegation"]["id"]
        s, d = u2.req("POST", "/api/v2/tasks/delegations/%d/decline" % del3_id)
        check("v3 assignee declines delegation", s == 200 and d["delegation"]["status"] == "declined", str(d)[:200])
        s, d = u2.req("GET", "/api/v2/tasks?status=todo")
        check("v3 declined task NOT copied (only 1 copy)", s == 200 and len([t for t in d.get("items", []) if t["title"] == "Buy groceries for dinner"]) == 1, str(d)[:300])

        # --- Step-by-step guides (feature 65) ---
        s, d = u1.req("POST", "/api/v2/tasks/guides", {"title": "Chicken curry", "kind": "cooking", "steps": [
            {"text": "Heat oil in pan", "minutes": 5, "materials": "oil, pan"},
            {"text": "Add onions and fry", "minutes": 10, "materials": "onions"}]})
        check("v3 create guide with steps", s == 201, str(d)[:200])
        guide_id = d["guide"]["id"]
        s, d = u1.req("GET", "/api/v2/tasks/guides/%d" % guide_id)
        check("v3 guide totals 15 min, 2 steps", s == 200 and d["guide"]["total_minutes"] == 15 and len(d["guide"]["steps"]) == 2, str(d)[:300])
        s, d = u1.req("POST", "/api/v2/tasks/guides/%d/steps" % guide_id, {"text": "Add spices and simmer", "minutes": 20, "materials": "spices"})
        check("v3 add guide step", s == 201 and d["step"]["step_no"] == 3, str(d)[:200])
        _run = (_dt.now(_tz.utc) + _td(minutes=30)).strftime("%Y-%m-%d %H:%M:%S")
        s, d = u1.req("POST", "/api/v2/tasks/guides/%d/step-reminder" % guide_id, {"step_no": 1, "run_at": _run})
        check("v3 guide step reminder scheduled", s == 201 and d.get("job_id"), str(d)[:200])
        s, d = u1.req("POST", "/api/v2/tasks/guides/%d/step-reminder" % guide_id, {"step_no": 99, "run_at": _run})
        check("v3 step reminder for missing step -> 404", s == 404, str(s))
        s, d = u1.req("POST", "/api/v2/tasks/guides", {"title": "Bad", "kind": "magic"})
        check("v3 invalid guide kind -> 400", s == 400, str(s))

        # --- Goals & milestones (feature 66) ---
        s, d = u1.req("POST", "/api/v2/tasks/goals", {"title": "Read books", "target_value": 10, "unit": "books", "target_date": "2026-12-31"})
        check("v3 create goal 201", s == 201 and d["goal"]["progress_pct"] == 0, str(d)[:300])
        goal_id = d["goal"]["id"]
        check("v3 goal split into monthly milestones", len(d["goal"].get("milestones", [])) >= 1, str(d)[:300])
        s, d = u1.req("POST", "/api/v2/tasks/goals/%d/progress" % goal_id, {"current_value": 10})
        check("v3 goal progress 100% + congratulations", s == 200 and d["goal"]["progress_pct"] == 100 and d["goal"].get("congratulations"), str(d)[:400])
        s, d = u1.req("GET", "/api/v2/tasks/goals/%d" % goal_id)
        check("v3 goal milestones all done", s == 200 and d["goal"]["done_milestones"] == len(d["goal"]["milestones"]), str(d)[:200])
        s, d = u2.req("GET", "/api/v2/tasks/goals/%d" % goal_id)
        check("v3 other-user goal -> 403", s == 403, str(s))

        # --- Voice notes to tasks (feature 68) ---
        s, d = u1.req("POST", "/api/v2/tasks/voice-notes", {"transcript": "- Buy milk 2026-12-05\n- Call Rahim\nRemember to water the plants"})
        check("v3 voice note parses 2 draft tasks", s == 201 and len(d.get("draft_tasks", [])) == 2, str(d)[:300])
        vn_id = d["voice_note_id"]
        s, d = u1.req("POST", "/api/v2/tasks/voice-notes/%d/to-tasks" % vn_id, {})
        check("v3 voice note tasks created", s == 201 and d.get("count") == 2, str(d)[:200])
        s, d = u1.req("GET", "/api/v2/tasks?limit=200")
        check("v3 voice task with due date exists", s == 200 and any(t["title"] == "Buy milk" and t["due_date"] == "2026-12-05" for t in d.get("items", [])), str(d)[:300])

        # --- Notes to tasks (feature 69) ---
        s, d = u1.req("POST", "/api/v2/tasks/notes", {"title": "Weekend plan", "body": "Shopping list:\n- Buy rice\n- Fix the fan 2026-12-06\nJust a thought about the trip."})
        check("v3 note parses drafts + dates", s == 201 and len(d.get("draft_tasks", [])) == 2 and "2026-12-06" in d.get("dates_found", []), str(d)[:300])
        note_id = d["note_id"]
        s, d = u1.req("POST", "/api/v2/tasks/notes/%d/to-tasks" % note_id, {})
        check("v3 note tasks created", s == 201 and d.get("count") == 2, str(d)[:200])
        s, d = u1.req("GET", "/api/v2/tasks/notes")
        check("v3 notes listed (note unchanged)", s == 200 and len(d.get("items", [])) == 1 and "Shopping list" in d["items"][0]["body"], str(d)[:200])
        s, d = u2.req("POST", "/api/v2/tasks/notes/%d/to-tasks" % note_id, {})
        check("v3 other-user note to-tasks -> 403", s == 403, str(s))

        # --- Replan day (feature 73) ---
        s, d = u1.req("POST", "/api/v2/tasks", {"title": "Wash clothes", "priority": "low", "due_date": TODAY})
        check("v3 low task for replan", s == 201, str(d)[:200])
        low_id = d["task"]["id"]
        s, d = u1.req("POST", "/api/v2/tasks/replan", {"urgent_title": "Hospital visit", "urgent_due_date": TODAY})
        check("v3 replan draft moves low task", s == 200 and (d.get("preview") or {}).get("kind") == "day_replan" and any(m["id"] == low_id for m in d["plan"]["moved_to_tomorrow"]), str(d)[:400])
        s, d = u1.req("GET", "/api/v2/tasks/%d" % low_id)
        check("v3 replan draft did NOT move task yet", s == 200 and d["task"]["due_date"] == TODAY, str(d)[:200])
        s, d = u1.req("POST", "/api/ai/chat", {"message": "replan today urgent: hospital visit"})
        pv = d.get("preview") or {}
        check("v3 AI replan preview", s == 200 and pv.get("kind") == "day_replan", str(d)[:300])
        if pv.get("token"):
            s, d = u1.req("POST", "/api/ai/approve", {"token": pv["token"]})
            check("v3 approve day_replan executes", s == 200 and d.get("executed") is True, str(d)[:300])
            s, d = u1.req("GET", "/api/v2/tasks/%d" % low_id)
            check("v3 low task moved to tomorrow after approval", s == 200 and d["task"]["due_date"] == (date.today() + timedelta(days=1)).isoformat(), str(d)[:200])
            s, d = u1.req("GET", "/api/v2/tasks?limit=200")
            check("v3 urgent task created", s == 200 and any("hospital visit" in t["title"] and t["priority"] == "high" for t in d.get("items", [])), str(d)[:300])
        else:
            check("v3 approve day_replan executes", False, "no preview token")
            check("v3 low task moved to tomorrow after approval", False, "no preview token")
            check("v3 urgent task created", False, "no preview token")
        s, d = u1.req("POST", "/api/ai/chat", {"message": "replan today urgent: dentist visit"})
        pv2 = d.get("preview") or {}
        if pv2.get("token"):
            s, d = u1.req("POST", "/api/ai/approve", {"token": pv2["token"]})
            check("v3 second replan of the day allowed", s == 200 and d.get("executed") is True, str(d)[:300])
        else:
            check("v3 second replan of the day allowed", False, "no preview token")
        s, d = u1.req("POST", "/api/v2/tasks/replan", {"urgent_title": "Third emergency"})
        check("v3 third replan today -> 400 (limit 2/day)", s == 400, str(s))
        s, d = u1.req("GET", "/api/v2/tasks/replans")
        check("v3 replan history shows 2 today", s == 200 and d.get("replans_today") == 2, str(d)[:200])

        # --- AI goal create ---
        s, d = u1.req("POST", "/api/ai/chat", {"message": "set a goal save 5000 taka by 2026-12-31"})
        pv = d.get("preview") or {}
        check("v3 AI goal_create preview", s == 200 and pv.get("kind") == "goal_create", str(d)[:300])
        if pv.get("token"):
            s, d = u1.req("POST", "/api/ai/approve", {"token": pv["token"]})
            check("v3 approve goal_create executes", s == 200 and d.get("executed") is True, str(d)[:300])
            s, d = u1.req("GET", "/api/v2/tasks/goals")
            check("v3 approved goal exists", s == 200 and any("save" in g["title"].lower() for g in d.get("items", [])), str(d)[:300])
        else:
            check("v3 approve goal_create executes", False, "no preview token")
            check("v3 approved goal exists", False, "no preview token")

        # --- Task reminder scheduling (route) ---
        _run = (_dt.now(_tz.utc) + _td(minutes=30)).strftime("%Y-%m-%d %H:%M:%S")
        s, d = u1.req("POST", "/api/v2/tasks/%d/schedule-reminder" % del_task_id, {"run_at": _run})
        check("v3 schedule task reminder 201", s == 201 and d.get("job_id"), str(d)[:200])
        s, d = u1.req("POST", "/api/v2/tasks/%d/schedule-reminder" % del_task_id, {"run_at": "yesterday"})
        check("v3 bad reminder run_at -> 400", s == 400, str(s))

        # --- Scheduler smoke test (in-process) ---
        import sqlite3 as _sq
        sys.path.insert(0, TMP)
        import db as _v3db
        _conn = _v3db.get_conn()
        _uid = _conn.execute("SELECT id FROM users WHERE email='task1@example.com'").fetchone()["id"]
        from modules._common import schedule_job as _v3sj
        import modules as _v3mods
        _run = (_dt.now(_tz.utc) + _td(seconds=2)).strftime("%Y-%m-%d %H:%M:%S")
        _jid = _v3sj(_conn, _uid, "task_reminder", {"task_id": del_task_id}, _run, "once")
        _conn.commit()
        time.sleep(2.5)
        _res = _v3mods.execute_scheduled(_conn, {"id": _uid, "name": "Task One", "email": "task1@example.com"}, "task_reminder", {"task_id": del_task_id})
        _conn.commit()
        check("v3 scheduler smoke: task_reminder runs", bool(_res) and _res.get("reminder_id"), str(_res))
        _conn.close()
        s, d = u1.req("GET", "/api/reminders")
        check("v3 task reminder visible in v1 reminders", s == 200 and any("Buy groceries for dinner" in (r.get("title") or "") for r in d.get("reminders", [])), str(d)[:300])


        # --- Fix round 2: 056 breakdown + 067 routines ---
        s, d = u1.req("POST", "/api/v2/tasks/breakdown",
                      {"title": "Build a small shop website", "goal": "sell handmade soaps online"})
        check("f2 056 website template + >=8 tasks",
              s == 200 and d.get("template") == "website" and d.get("generic") is False
              and (d.get("total_tasks") or 0) >= 8, str(d)[:300])
        s, d = u1.req("POST", "/api/v2/tasks/breakdown",
                      {"title": "Quantum entanglement research symposium"})
        check("f2 056 unknown topic -> generic fallback labelled",
              s == 200 and d.get("generic") is True and d.get("template") == "generic", str(d)[:300])
        s, d = u1.req("POST", "/api/v2/tasks/breakdown",
                      {"title": "বাসা বদল", "create_tasks": True})
        check("f2 056 create_tasks makes parent + subtasks",
              s == 201 and (d.get("created") or {}).get("created_count") == d.get("total_tasks"),
              str(d)[:300])

        s, d = u1.req("POST", "/api/v2/tasks/routines",
                      {"name": "Morning routine", "kind": "morning", "wake_time": "06:00",
                       "steps": [{"name": "Breakfast", "time": "07:00", "minutes": 30},
                                 {"name": "Prayer", "time": "06:00", "minutes": 20},
                                 {"name": "Exercise", "time": "06:30", "minutes": 30}]})
        _f2rt = d.get("routine") or {}
        check("f2 067 create morning routine, steps in time order",
              s == 201 and [x["name"] for x in _f2rt.get("schedule", [])]
              == ["Prayer", "Exercise", "Breakfast"] and _f2rt.get("wake_time") == "06:00",
              str(d)[:300])
        _f2rid = _f2rt.get("id")
        s, d = u1.req("POST", "/api/v2/tasks/routines",
                      {"name": "Night routine", "kind": "night", "sleep_time": "22:30",
                       "steps": [{"name": "Read a book", "time": "21:00", "minutes": 45},
                                 {"name": "Dinner", "time": "20:00", "minutes": 30}]})
        _f2nt = d.get("routine") or {}
        check("f2 067 night routine ordered + sleep_time",
              s == 201 and [x["name"] for x in _f2nt.get("schedule", [])] == ["Dinner", "Read a book"]
              and _f2nt.get("sleep_time") == "22:30", str(d)[:300])
        _f2nid = _f2nt.get("id")
        s, d = u2.req("GET", "/api/v2/tasks/routines/%d" % _f2rid)
        check("f2 067 other user routine -> 403", s == 403, str(s))
        s, d = u1.req("DELETE", "/api/v2/tasks/routines/%d" % _f2nid)
        check("f2 067 delete routine", s == 200, str(s))
        s, d = u1.req("POST", "/api/v2/tasks/routines", {"name": "Bad", "kind": "afternoon"})
        check("f2 067 bad kind -> 400", s == 400, str(s))

        print("PASS %d/%d" % (passed[0], total[0]))
        return 0 if passed[0] == total[0] else 1
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
        errf.close()
        if passed[0] != total[0]:
            try:
                print("--- server stderr ---")
                print(open(os.path.join(TMP, "server.err")).read()[-3000:])
            except Exception:
                pass


if __name__ == "__main__":
    sys.exit(main())
