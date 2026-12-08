"""Tests for the calendar v2 module. Stdlib only.

Copies app/ to /tmp/v2test_calendar/, starts a fresh server on
PORT=18231, registers two users, exercises every calendar route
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
from http.cookiejar import CookieJar

APP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
TMP = "/tmp/v2test_calendar"
PORT = 18231
BASE = "http://127.0.0.1:%d" % PORT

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

    def req(self, method, path, body=None, headers=None):
        data = json.dumps(body).encode() if body is not None else None
        r = urllib.request.Request(BASE + path, data=data, method=method)
        r.add_header("Content-Type", "application/json")
        if self.csrf:
            r.add_header("X-CSRF-Token", self.csrf)
        for k, v in (headers or {}).items():
            r.add_header(k, v)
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
        # wait for /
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
                      {"name": "Cal One", "email": "cal1@example.com", "password": "password123", "lang": "en"})
        check("register user1", s == 201, str(d))
        u1.login("cal1@example.com", "password123")

        u2 = Client()
        s, d = u2.req("POST", "/api/auth/register",
                      {"name": "Cal Two", "email": "cal2@example.com", "password": "password123", "lang": "en"})
        check("register user2", s == 201, str(d))
        u2_id = d.get("user", {}).get("id")
        check("register user2 returns id", isinstance(u2_id, int), str(d)[:200])
        u2.login("cal2@example.com", "password123")

        anon = Client()
        s, d = anon.req("GET", "/api/v2/calendar")
        check("unauthenticated 401", s == 401, str(s))

        # create
        s, d = u1.req("POST", "/api/v2/calendar",
                      {"title": "Team meeting", "event_date": "2026-12-10",
                       "start_time": "10:00", "end_time": "11:00", "location": "Office",
                       "notes": "prep notes", "category": "work", "buffer_minutes": 30})
        check("create event", s == 201 and d.get("event", {}).get("id"), str(d))
        ev_id = d["event"]["id"]
        s, d = u1.req("POST", "/api/v2/calendar",
                      {"title": "Team meeting", "event_date": "2026-12-10",
                       "start_time": "10:30", "end_time": "11:30", "category": "work"})
        check("create overlapping event reports conflict", s == 201 and len(d.get("conflicts", [])) == 1, str(d))
        ev2_id = d["event"]["id"]
        s, d = u1.req("POST", "/api/v2/calendar",
                      {"title": "Bad", "event_date": "2026-13-40", "start_time": "10:00"})
        check("invalid date 400", s == 400, str(s))
        s, d = u1.req("POST", "/api/v2/calendar",
                      {"title": "Bad", "event_date": "2026-12-10", "start_time": "11:00", "end_time": "10:00"})
        check("end before start 400", s == 400, str(s))
        s, d = u1.req("POST", "/api/v2/calendar",
                      {"title": "Bad", "event_date": "2026-12-10", "start_time": "25:00"})
        check("invalid time 400", s == 400, str(s))

        # recurring event + expansion
        s, d = u1.req("POST", "/api/v2/calendar",
                      {"title": "Weekly class", "event_date": "2026-12-07",
                       "start_time": "09:00", "end_time": "10:00", "category": "class",
                       "recurrence": "weekly"})
        check("create recurring event", s == 201, str(d))
        rec_id = d["event"]["id"]

        # list with expansion
        s, d = u1.req("GET", "/api/v2/calendar?from=2026-12-07&to=2026-12-21")
        occ = [i for i in d.get("items", []) if i.get("title") == "Weekly class"]
        check("recurring expands (3 occurrences in 15d)", s == 200 and len(occ) == 3, str(d))
        s, d = u1.req("GET", "/api/v2/calendar?from=2026-12-10&to=2026-12-10")
        check("list filters by date", s == 200 and len(d.get("items", [])) == 2, str(d))

        # get / update / ownership
        s, d = u1.req("GET", "/api/v2/calendar/%d" % ev_id)
        check("get event", s == 200 and d["event"]["title"] == "Team meeting", str(d))
        s, d = u2.req("GET", "/api/v2/calendar/%d" % ev_id)
        check("other user get 403", s == 403, str(s))
        s, d = u1.req("GET", "/api/v2/calendar/999999")
        check("missing event 404", s == 404, str(s))
        s, d = u1.req("PUT", "/api/v2/calendar/%d" % ev_id, {"location": "Room 2", "notes": "updated prep"})
        check("update event", s == 200 and d["event"]["location"] == "Room 2", str(d))
        s, d = u2.req("PUT", "/api/v2/calendar/%d" % ev_id, {"location": "X"})
        check("other user update 403", s == 403, str(s))
        s, d = u1.req("PUT", "/api/v2/calendar/%d" % ev_id, {"category": "nope"})
        check("invalid category 400", s == 400, str(s))

        # month view
        s, d = u1.req("GET", "/api/v2/calendar/month?year=2026&month=12")
        check("month view groups by date", s == 200 and "2026-12-10" in d.get("days", {}), str(d))
        s, d = u1.req("GET", "/api/v2/calendar/month?year=2026&month=13")
        check("bad month 400", s == 400, str(s))

        # free slots
        s, d = u1.req("GET", "/api/v2/calendar/free?date=2026-12-10&duration=60")
        slots = d.get("slots", [])
        check("free slots avoid busy 10:00-11:30", s == 200 and all(
            not (sl["start"] < "11:30" and "10:00" < sl["end"]) for sl in slots), str(d))
        check("free slots cover morning", s == 200 and any(sl["start"] == "07:00" for sl in slots), str(d))

        # countdowns + briefing
        s, d = u1.req("GET", "/api/v2/calendar/countdowns")
        check("countdowns list", s == 200 and len(d.get("items", [])) >= 3, str(d))
        cd = [i for i in d.get("items", []) if i["id"] == ev_id]
        check("countdown has leave_by with buffer", bool(cd) and cd[0].get("leave_by") == "09:30", str(d))
        s, d = u1.req("GET", "/api/v2/calendar/briefing")
        check("briefing has today/tomorrow", s == 200 and "today" in d and "tomorrow" in d, str(d))

        # duplicates: two identical title+date+start events
        s, d = u1.req("POST", "/api/v2/calendar",
                      {"title": "Dentist", "event_date": "2026-12-12",
                       "start_time": "09:00", "end_time": "10:00", "category": "health"})
        check("create duplicate candidate 1", s == 201, str(d))
        s, d = u1.req("POST", "/api/v2/calendar",
                      {"title": "Dentist", "event_date": "2026-12-12",
                       "start_time": "09:00", "end_time": "10:00", "category": "health"})
        check("create duplicate candidate 2", s == 201, str(d))
        s, d = u1.req("GET", "/api/v2/calendar/duplicates")
        check("duplicates group found", s == 200 and len(d.get("groups", [])) == 1 and d["groups"][0]["count"] == 2, str(d))

        # event reminder linked to v1 reminders
        s, d = u1.req("POST", "/api/v2/calendar/%d/reminder" % ev_id, {"minutes_before": 60})
        check("event reminder creates v1 reminder", s == 201 and d.get("reminder", {}).get("due_at") == "2026-12-10 09:00", str(d))
        s, d = u1.req("GET", "/api/reminders")
        check("reminder visible in v1 list", s == 200 and any(r["title"] == "Team meeting" for r in d.get("reminders", [])), str(d))
        s, d = u2.req("POST", "/api/v2/calendar/%d/reminder" % ev_id, {"minutes_before": 60})
        check("other user reminder 403", s == 403, str(s))

        # delete
        s, d = u2.req("DELETE", "/api/v2/calendar/%d" % ev2_id)
        check("other user delete 403", s == 403, str(s))
        s, d = u1.req("DELETE", "/api/v2/calendar/%d" % ev2_id)
        check("delete event", s == 200, str(d))
        s, d = u1.req("DELETE", "/api/v2/calendar/%d" % rec_id)
        check("delete recurring event", s == 200, str(d))
        s, d = u1.req("GET", "/api/v2/calendar/%d" % ev2_id)
        check("deleted event 404", s == 404, str(s))

        # AI intents via chat
        s, d = u1.req("POST", "/api/ai/chat", {"message": "add event Dentist visit 2026-12-15 at 15:30"})
        pv = d.get("preview") or {}
        check("AI event_create returns preview", s == 200 and pv.get("kind") == "event_create", str(d))
        if pv.get("token"):
            s, d = u1.req("POST", "/api/ai/approve", {"token": pv["token"]})
            check("approve event_create executes", s == 200 and d.get("executed") is True, str(d))
            s, d = u1.req("GET", "/api/v2/calendar?from=2026-12-15&to=2026-12-15")
            check("approved event exists", s == 200 and any(i["title"] == "Dentist visit" for i in d.get("items", [])), str(d))
        else:
            check("approve event_create executes", False, "no preview token")
            check("approved event exists", False, "no preview token")
        s, d = u1.req("POST", "/api/ai/chat", {"message": "when am i free tomorrow"})
        check("AI free time answers (no preview)", s == 200 and d.get("intent") == "free_time" and not d.get("preview"), str(d))
        s, d = u1.req("POST", "/api/ai/chat", {"message": "add event"})
        check("AI event without date asks for date", s == 200 and not d.get("preview"), str(d))

        # v2 manifest lists the module
        s, d = u1.req("GET", "/api/v2")
        check("manifest includes calendar", s == 200 and any(m["slug"] == "calendar" for m in d.get("modules", [])), str(d))

        # ================= v3 additions =================
        from datetime import date, timedelta, datetime as _dt, timezone as _tz
        _td = timedelta
        _tomorrow = (date.today() + timedelta(days=1)).isoformat()
        _dayafter = (date.today() + timedelta(days=2)).isoformat()

        # --- Prayer times (feature 28) ---
        s, d = anon.req("GET", "/api/v2/calendar/prayer")
        check("v3 unauthenticated prayer -> 401", s == 401, str(s))
        s, d = u1.req("GET", "/api/v2/calendar/prayer?date=2026-12-01")
        check("v3 prayer calculated (Karachi 18/18, within 1 min of published Dhaka times)",
              s == 200 and d.get("source") == "calculated"
              and d["times"].get("fajr") == "05:05" and d["times"].get("sunrise") == "06:25"
              and d["times"].get("dhuhr") == "11:48" and d["times"].get("asr") == "14:51"
              and d["times"].get("asr_hanafi") == "15:35" and d["times"].get("maghrib") == "17:11"
              and d["times"].get("isha") == "18:31", str(d)[:400])
        s, d = u1.req("GET", "/api/v2/calendar/prayer?date=2026-12-31")
        check("v3 prayer 31 Dec matches published times",
              s == 200 and d["times"].get("fajr") == "05:20" and d["times"].get("maghrib") == "17:22"
              and d["times"].get("isha") == "18:43" and d["times"].get("asr_hanafi") == "15:46", str(d)[:300])
        s, d = u1.req("GET", "/api/v2/calendar/prayer?date=2026-12-01&lat=22.35&lon=91.78")
        check("v3 prayer Chittagong lat/lon differs from Dhaka",
              s == 200 and d["times"].get("fajr") == "04:58" and d["times"].get("maghrib") == "17:08", str(d)[:300])
        s, d = u1.req("GET", "/api/v2/calendar/prayer?date=2026-12-01&place_id=1")
        check("v3 prayer place_id (Cox's Bazar) uses verified coords",
              s == 200 and d["times"].get("fajr") == "04:56" and d["times"].get("maghrib") == "17:09", str(d)[:300])
        s, d = u1.req("GET", "/api/v2/calendar/prayer?date=2026-12-01&lat=99")
        check("v3 prayer bad lat -> 400", s == 400, str(s))
        s, d = u1.req("GET", "/api/v2/calendar/prayer?date=2026-12-01&place_id=999999")
        check("v3 prayer unknown place_id -> 400", s == 400, str(s))
        s, d = u1.req("GET", "/api/v2/calendar/prayer?date=2026-12-10")
        check("v3 prayer returns all times incl Hanafi Asr + sunrise",
              s == 200 and all(d["times"].get(k) for k in ("fajr", "dhuhr", "asr", "asr_hanafi", "maghrib", "isha", "sunrise")), str(d)[:300])
        s, d = u1.req("POST", "/api/v2/calendar/prayer", {"prayer_date": "2026-12-10", "fajr": "05:10", "dhuhr": "12:05", "asr": "15:45", "maghrib": "17:20", "isha": "18:45"})
        check("v3 set prayer override (user source)", s == 201 and d["item"]["source"] == "user", str(d)[:200])
        s, d = u1.req("GET", "/api/v2/calendar/prayer?date=2026-12-10")
        check("v3 prayer override is used", s == 200 and d["times"]["fajr"] == "05:10" and d["source"] == "user", str(d)[:200])
        s, d = u1.req("POST", "/api/v2/calendar/prayer", {"prayer_date": "2026-12-10", "fajr": "25:00", "dhuhr": "12:05", "asr": "15:45", "maghrib": "17:20", "isha": "18:45"})
        check("v3 bad prayer time -> 400", s == 400, str(s))
        s, d = u1.req("POST", "/api/v2/calendar/prayer/reminder", {"date": "2026-12-10", "prayer": "maghrib"})
        check("v3 prayer reminder scheduled", s == 201 and d.get("job_id"), str(d)[:200])

        # --- Holidays (feature 29) ---
        s, d = u1.req("GET", "/api/v2/calendar/holidays?year=2026")
        check("v3 holidays include Pohela Boishakh", s == 200 and any(h["holiday_date"] == "2026-04-14" for h in d.get("holidays", [])), str(d)[:300])
        check("v3 holidays do NOT invent Eid", s == 200 and not any("Eid" in h["name"] for h in d.get("holidays", [])), str(d)[:200])
        s, d = u1.req("POST", "/api/v2/calendar/holidays", {"name": "Eid-ul-Fitr", "holiday_date": "2026-03-20", "kind": "religious", "note": "user-added lunar date"})
        check("v3 add Eid holiday (user-entered)", s == 201, str(d)[:200])
        s, d = u1.req("POST", "/api/v2/calendar/holiday", {"name": "X"})
        check("v3 bad holiday route -> 404", s == 404, str(s))

        # --- Family shared calendar (feature 31) ---
        s, d = u1.req("POST", "/api/v2/calendar/family", {"name": "Rahim", "relation": "brother", "consent": True})
        check("v3 add family member 201", s == 201, str(d)[:200])
        fam_id = d["item"]["id"]
        s, d = u1.req("POST", "/api/v2/calendar/family", {"name": "Ghost", "app_user_id": 999999})
        check("v3 family unknown app user -> 400", s == 400, str(s))
        s, d = u1.req("GET", "/api/v2/calendar/family/free?date=2026-12-10")
        check("v3 family free/busy (no titles)", s == 200 and "free_slots" in d and "busy_blocks" in d and all("title" not in b for b in d["busy_blocks"]), str(d)[:300])
        s, d = u1.req("POST", "/api/v2/calendar/%d/share" % ev_id, {"shared_with": ["Rahim"]})
        check("v3 share event with family", s == 201, str(d)[:200])
        s, d = u1.req("POST", "/api/v2/calendar/%d/share" % ev_id, {"shared_with": ["Nobody"]})
        check("v3 share with non-family -> 400", s == 400, str(s))
        s, d = u2.req("DELETE", "/api/v2/calendar/family/%d" % fam_id)
        check("v3 other-user family delete -> 403", s == 403, str(s))

        # --- Mutual-consent family linking (feature 31) + group free time (42) ---
        s, d = u1.req("GET", "/api/v2/calendar/family/free?date=2026-12-12")
        check("v3 family free before link: no linked members", s == 200 and d.get("linked_members") == [], str(d)[:200])
        s, d = u1.req("POST", "/api/v2/calendar/family/links", {"app_user_id": u2_id, "relation": "brother"})
        check("v3 invite family link 201 pending", s == 201 and d["item"]["status"] == "pending", str(d)[:200])
        link_id = d["item"]["id"]
        s, d = u1.req("POST", "/api/v2/calendar/family/links", {"app_user_id": u2_id})
        check("v3 duplicate link invite -> 400", s == 400, str(s))
        s, d = u1.req("POST", "/api/v2/calendar/family/links", {"app_user_id": 999999})
        check("v3 invite unknown user -> 400", s == 400, str(s))
        s, d = u2.req("GET", "/api/v2/calendar/family/links")
        check("v3 invitee sees incoming link", s == 200 and any(i["id"] == link_id and i["direction"] == "incoming" for i in d.get("items", [])), str(d)[:200])
        s, d = u1.req("POST", "/api/v2/calendar/family/links/%d/accept" % link_id)
        check("v3 inviter cannot accept own invite -> 403", s == 403, str(s))
        s, d = u2.req("POST", "/api/v2/calendar", {"title": "Secret clinic visit", "event_date": "2026-12-12", "start_time": "10:00", "end_time": "11:00", "category": "health"})
        check("v3 u2 creates own event", s == 201, str(d)[:200])
        s, d = u1.req("GET", "/api/v2/calendar/family/free?date=2026-12-12")
        check("v3 family free before accept: u2 busy NOT visible", s == 200 and d.get("linked_members") == [], str(d)[:200])
        s, d = u2.req("POST", "/api/v2/calendar/family/links/%d/accept" % link_id)
        check("v3 invitee accepts link", s == 200 and d["item"]["status"] == "accepted", str(d)[:200])
        s, d = u1.req("GET", "/api/v2/calendar/family/free?date=2026-12-12")
        check("v3 family free after accept: u2 busy block, no titles",
              s == 200 and len(d.get("linked_members", [])) == 1
              and d["linked_members"][0]["busy_blocks"] == [{"start": "10:00", "end": "11:00"}]
              and "Secret clinic visit" not in json.dumps(d), str(d)[:400])
        check("v3 common free slots exclude u2 busy 10:00-11:00",
              s == 200 and all(not (sl["start"] <= "10:00" and sl["end"] >= "11:00") for sl in d.get("common_free_slots", [])), str(d)[:300])
        s, d = u1.req("POST", "/api/v2/calendar/group-free", {"member_user_ids": [u2_id], "dates": ["2026-12-12"],
                      "manual_busy": [{"date": "2026-12-12", "start": "14:00", "end": "15:00"}]})
        check("v3 group free: common slots exclude u2 busy + manual busy",
              s == 200 and len(d.get("consented_members", [])) == 1 and d.get("not_consented") == []
              and all(not (sl["start"] <= "10:00" and sl["end"] >= "11:00") for sl in d["dates"][0]["common_free_slots"])
              and all(not (sl["start"] <= "14:00" and sl["end"] >= "15:00") for sl in d["dates"][0]["common_free_slots"]), str(d)[:400])
        s, d = u1.req("POST", "/api/v2/calendar/group-free", {"member_user_ids": [999999], "dates": ["2026-12-12"]})
        check("v3 group free unknown member -> 400", s == 400, str(s))
        s, d = u1.req("POST", "/api/v2/calendar/group-free", {"member_user_ids": [], "dates": ["2026-12-12"]})
        check("v3 group free empty members -> 400", s == 400, str(s))
        s, d = u1.req("DELETE", "/api/v2/calendar/family/links/%d" % link_id)
        check("v3 revoke link", s == 200, str(d)[:200])
        s, d = u1.req("GET", "/api/v2/calendar/family/free?date=2026-12-12")
        check("v3 family free after revoke: no linked members", s == 200 and d.get("linked_members") == [], str(d)[:200])
        s, d = u1.req("POST", "/api/v2/calendar/group-free", {"member_user_ids": [u2_id], "dates": ["2026-12-12"]})
        check("v3 group free after revoke: u2 listed not-consented",
              s == 200 and len(d.get("not_consented", [])) == 1
              and d["not_consented"][0]["user_id"] == u2_id, str(d)[:300])

        # --- Doctor appointment draft (feature 37) ---
        s, d = u1.req("POST", "/api/v2/calendar/doctors", {"name": "Dr. Ayesha", "specialty": "Cardiology", "fee": 800, "address": "Dhaka Medical", "phone": "01700000000"})
        check("v3 add doctor 201", s == 201, str(d)[:200])
        doc_id = d["item"]["id"]
        s, d = u1.req("GET", "/api/v2/calendar?from=2026-12-20&to=2026-12-20")
        before = len(d.get("items", []))
        s, d = u1.req("POST", "/api/v2/calendar/doctors/%d/appointment-draft" % doc_id, {"date": "2026-12-20", "start_time": "10:00", "symptoms": "chest pain"})
        check("v3 doctor draft returns event_create payload", s == 200 and d.get("kind") == "event_create" and "checklist" in d, str(d)[:300])
        s, d = u1.req("GET", "/api/v2/calendar?from=2026-12-20&to=2026-12-20")
        check("v3 doctor draft did NOT book (no event created)", s == 200 and len(d.get("items", [])) == before, str(d)[:200])
        s, d = u2.req("DELETE", "/api/v2/calendar/doctors/%d" % doc_id)
        check("v3 other-user doctor delete -> 403", s == 403, str(s))

        # --- Meeting reschedule (feature 41) ---
        s, d = u1.req("POST", "/api/v2/calendar/%d/reschedule-draft" % ev_id, {"reason": "urgent family matter"})
        check("v3 reschedule draft has 3 alternatives + message", s == 200 and len(d.get("alternatives", [])) == 3 and "draft_message" in d, str(d)[:400])
        alt = d["alternatives"][0]
        s, d = u1.req("POST", "/api/v2/calendar/%d/reschedule-apply" % ev_id, {"new_date": alt["date"], "new_time": alt["start_time"]})
        check("v3 reschedule apply moves event", s == 200 and d["event"]["event_date"] == alt["date"], str(d)[:200])
        s, d = u1.req("GET", "/api/v2/calendar/reschedules")
        check("v3 reschedule history recorded", s == 200 and len(d.get("items", [])) == 1 and d["items"][0]["status"] == "applied", str(d)[:200])

        # --- Festival planner (feature 43) ---
        s, d = u1.req("GET", "/api/v2/calendar/festivals/templates")
        check("v3 festival templates listed", s == 200 and "ramadan" in d.get("templates", {}), str(d)[:200])
        s, d = u1.req("POST", "/api/v2/calendar/festivals", {"festival": "ramadan", "year": 2027, "budget_estimate": 20000})
        check("v3 create ramadan plan with template items", s == 201, str(d)[:200])
        fes_id = d["item"]["id"]
        s, d = u1.req("GET", "/api/v2/calendar/festivals")
        f = [x for x in d.get("items", []) if x["id"] == fes_id][0]
        check("v3 ramadan plan has template checklist", len(f.get("items", [])) >= 5, str(f)[:300])
        item_id = f["items"][0]["id"]
        s, d = u1.req("POST", "/api/v2/calendar/festivals/%d/items" % fes_id, {"item": "Buy dates"})
        check("v3 add festival item", s == 201, str(d)[:200])
        s, d = u1.req("POST", "/api/v2/calendar/festivals/%d/items/%d/toggle" % (fes_id, item_id), {})
        check("v3 toggle festival item done", s == 200 and d["item"]["done"] == 1, str(d)[:200])
        s, d = u1.req("POST", "/api/v2/calendar/festivals", {"festival": "diwali", "year": 2027})
        check("v3 invalid festival -> 400", s == 400, str(s))

        # --- Work-life balance (feature 44) ---
        s, d = u1.req("GET", "/api/v2/calendar/balance?from=2026-12-07&to=2026-12-13")
        check("v3 balance report has work hours", s == 200 and d["hours"]["work"] >= 1.0, str(d)[:300])
        s, d = u1.req("POST", "/api/v2/calendar/balance/rest-draft", {"date": "2026-12-13", "start_time": "18:00"})
        check("v3 rest block draft only", s == 200 and d.get("kind") == "event_create" and d["draft"]["title"] == "Rest block", str(d)[:200])
        s, d = u1.req("GET", "/api/v2/calendar/balance?from=2026-12-01&to=2027-06-01")
        check("v3 balance range too wide -> 400", s == 400, str(s))

        # --- Leave-now (feature 46) ---
        s, d = u1.req("POST", "/api/v2/calendar", {"title": "Office meeting", "event_date": _tomorrow, "start_time": "10:00", "end_time": "11:00", "location": "Gulshan", "buffer_minutes": 15})
        check("v3 leave-now event created", s == 201, str(d)[:200])
        lv_id = d["event"]["id"]
        s, d = u1.req("POST", "/api/v2/calendar/%d/leave-now" % lv_id, {"travel_minutes": 30, "rain_extra_minutes": 10})
        check("v3 leave-now = 10:00-15-30-10 = 09:05", s == 200 and d.get("leave_by") == "09:05", str(d)[:300])
        s, d = u1.req("POST", "/api/v2/calendar/%d/leave-reminder" % lv_id, {"travel_minutes": 30})
        check("v3 leave reminder scheduled", s == 201 and d.get("job_id"), str(d)[:200])

        # --- Weekly review (feature 47) ---
        s, d = u1.req("GET", "/api/v2/calendar/weekly-review")
        check("v3 weekly review has counts + priorities", s == 200 and "tasks_done" in d and "next_week_priorities" in d, str(d)[:300])

        # --- Sleep planner (feature 48) ---
        s, d = u1.req("POST", "/api/v2/calendar/sleep", {"wake_time": "06:00", "target_hours": 8})
        check("v3 sleep plan: bedtime 22:00, screen-off 21:00", s == 200 and d["item"]["bedtime"] == "22:00" and d["item"]["screen_off"] == "21:00", str(d)[:300])
        s, d = u1.req("POST", "/api/v2/calendar/sleep/reminder", {"date": _tomorrow})
        check("v3 sleep reminder scheduled", s == 201 and d.get("job_id"), str(d)[:200])
        s, d = u1.req("POST", "/api/v2/calendar/sleep", {"wake_time": "06:00", "target_hours": 20})
        check("v3 sleep target too high -> 400", s == 400, str(s))

        # --- Ticket to calendar (feature 49) ---
        s, d = u1.req("POST", "/api/v2/calendar/ticket-parse", {"text": "Concert Night\n2026-12-25 19:00\nSeat A12 Gate 3\nVenue: ICCB Dhaka"})
        check("v3 ticket parse finds date/time/seat/gate", s == 200 and d["parsed"]["event_date"] == "2026-12-25" and d["parsed"]["start_time"] == "19:00" and d["parsed"]["seat"] == "A12", str(d)[:400])
        s, d = u1.req("POST", "/api/v2/calendar/tickets", {"title": "Concert Night", "event_date": "2026-12-25", "start_time": "19:00", "venue": "ICCB Dhaka", "seat": "A12", "gate": "3", "raw_text": "Concert Night", "create_event": True})
        check("v3 ticket saved + event created", s == 201 and d.get("event", {}).get("title") == "Concert Night", str(d)[:300])
        s, d = u1.req("POST", "/api/v2/calendar/tickets", {"title": "NoDate", "create_event": True})
        check("v3 ticket event without date -> 400", s == 400, str(s))

        # --- Meeting summary (feature 50) ---
        s, d = u1.req("POST", "/api/v2/calendar/meeting-summary", {"title": "Sprint planning", "meeting_date": "2026-12-09", "notes": "We decided to launch on Friday. Agreed: Rahim will finish the API. Action: Sara will write the docs by 2026-12-12. The budget was approved."})
        check("v3 meeting summary + decisions + actions", s == 201 and d["meeting"]["summary"] and len(d["meeting"]["decisions"]) >= 1 and len(d["meeting"]["action_items"]) >= 1, str(d)[:400])
        mt_id = d["meeting"]["id"]
        s, d = u1.req("POST", "/api/v2/calendar/meetings/%d/to-tasks" % mt_id, {})
        check("v3 meeting actions become tasks", s == 201 and d.get("count", 0) >= 1, str(d)[:200])
        s, d = u2.req("POST", "/api/v2/calendar/meetings/%d/to-tasks" % mt_id, {})
        check("v3 other-user meeting to-tasks -> 403", s == 403, str(s))

        # --- AI intents (v3) ---
        s, d = u1.req("POST", "/api/ai/chat", {"message": "namaz"})
        check("v3 AI prayer times reply", s == 200 and "Fajr" in (d.get("reply") or ""), str(d)[:300])
        s, d = u1.req("POST", "/api/ai/chat", {"message": "is it a holiday 2026-04-14"})
        check("v3 AI holiday check (Pohela Boishakh)", s == 200 and "Pohela" in (d.get("reply") or ""), str(d)[:300])
        s, d = u1.req("POST", "/api/ai/chat", {"message": "doctor appointment Dr. Ayesha 2026-12-20 at 10:00"})
        pv = d.get("preview") or {}
        check("v3 AI doctor draft preview", s == 200 and pv.get("kind") == "event_create", str(d)[:300])
        if pv.get("token"):
            s, d = u1.req("POST", "/api/ai/approve", {"token": pv["token"]})
            check("v3 approve doctor event_create executes", s == 200 and d.get("executed") is True, str(d)[:300])
            s, d = u1.req("GET", "/api/v2/calendar?from=2026-12-20&to=2026-12-20")
            check("v3 approved doctor event exists", s == 200 and any("Ayesha" in i["title"] for i in d.get("items", [])), str(d)[:300])
        else:
            check("v3 approve doctor event_create executes", False, "no preview token")
            check("v3 approved doctor event exists", False, "no preview token")

        # --- Recurring event detection (feature 32, fix round 2) ---
        s, d = anon.req("GET", "/api/v2/calendar/detect-recurrence")
        check("fix2 unauthenticated detect-recurrence -> 401", s == 401, str(s))
        for day in ("2026-12-07", "2026-12-14", "2026-12-21"):
            s, d = u1.req("POST", "/api/v2/calendar",
                          {"title": "Physics Class", "event_date": day,
                           "start_time": "09:00", "end_time": "10:00", "category": "class"})
            check("fix2 seed weekly Physics Class %s" % day, s == 201, str(d))
        s, d = u1.req("POST", "/api/v2/calendar",
                      {"title": "One-off dentist checkup", "event_date": "2026-12-16",
                       "start_time": "09:00", "end_time": "10:00", "category": "health"})
        check("fix2 seed one-off event", s == 201, str(d))
        s, d = u1.req("GET", "/api/v2/calendar/detect-recurrence")
        pats = d.get("patterns", [])
        phys = [p for p in pats if p.get("normalised_title") == "physics class"]
        check("fix2 detector finds weekly Physics Class (7-day interval, 3 events)",
              s == 200 and len(phys) == 1 and phys[0]["interval_days"] == 7
              and phys[0]["recurrence"] == "weekly" and phys[0]["count"] == 3
              and len(phys[0]["events"]) == 3, str(d)[:500])
        check("fix2 detector does NOT flag the one-off event",
              s == 200 and not any("dentist" in p.get("normalised_title", "") for p in pats), str(d)[:300])
        # cross-user: u2's own repeats must not leak into u1's patterns
        for day in ("2026-12-07", "2026-12-14", "2026-12-21"):
            s, d = u2.req("POST", "/api/v2/calendar",
                          {"title": "Physics Class", "event_date": day,
                           "start_time": "09:00", "end_time": "10:00", "category": "class"})
            check("fix2 u2 seeds own Physics Class %s" % day, s == 201, str(d))
        s, d = u1.req("GET", "/api/v2/calendar/detect-recurrence")
        phys = [p for p in d.get("patterns", []) if p.get("normalised_title") == "physics class"]
        check("fix2 u1 pattern still count 3 (no leak from u2)", len(phys) == 1 and phys[0]["count"] == 3, str(d)[:300])
        s, d = u2.req("GET", "/api/v2/calendar/detect-recurrence")
        phys2 = [p for p in d.get("patterns", []) if p.get("normalised_title") == "physics class"]
        check("fix2 u2 sees own pattern (count 3)", len(phys2) == 1 and phys2[0]["count"] == 3, str(d)[:300])
        # apply: convert u1's three one-offs into a weekly series
        s, d = u1.req("POST", "/api/v2/calendar/detect-recurrence/apply",
                      {"title": "Physics Class", "start_time": "09:00", "recurrence": "weekly"})
        check("fix2 apply weekly series merges 2 later one-offs",
              s == 200 and d.get("recurrence") == "weekly" and len(d.get("merged_event_ids", [])) == 2
              and d.get("series_event", {}).get("recurrence") == "weekly", str(d)[:400])
        s, d = u1.req("GET", "/api/v2/calendar?from=2026-12-07&to=2026-12-28")
        occ = [i for i in d.get("items", []) if i.get("title") == "Physics Class"]
        check("fix2 applied series expands to 4 occurrences in Dec",
              s == 200 and len(occ) == 4, str(d)[:400])
        s, d = u1.req("POST", "/api/v2/calendar/detect-recurrence/apply",
                      {"title": "No Such Pattern", "start_time": "09:00", "recurrence": "weekly"})
        check("fix2 apply unknown title -> 400", s == 400, str(s))
        s, d = u2.req("POST", "/api/v2/calendar/detect-recurrence/apply",
                      {"title": "Physics Class", "start_time": "09:00", "recurrence": "weekly"})
        check("fix2 u2 applies own pattern", s == 200, str(d)[:200])

        # --- Meeting prep sheet (feature 33, fix round 2) ---
        s, d = u1.req("POST", "/api/v2/calendar",
                      {"title": "Product Launch Planning", "event_date": "2026-12-18",
                       "start_time": "10:00", "end_time": "11:00", "category": "work",
                       "notes": "Attendees: Rahim, Sara\nAgenda: Launch date; Budget review\nBring the mockups."})
        check("fix2 create meeting with attendees+agenda", s == 201 and d.get("event", {}).get("id"), str(d))
        mtg_id = d["event"]["id"]
        s, d = u1.req("POST", "/api/v2/tasks", {"title": "Prepare Product Launch slides", "due_date": "2026-12-17"})
        check("fix2 related task 1", s == 201, str(d))
        s, d = u1.req("POST", "/api/v2/tasks", {"title": "Product Launch budget sheet", "due_date": "2026-12-17"})
        check("fix2 related task 2", s == 201, str(d))
        s, d = u1.req("POST", "/api/v2/docs/notes", {"title": "Product Launch research", "body": "Competitor prices and launch checklist."})
        check("fix2 related note", s == 201, str(d))
        s, d = u1.req("POST", "/api/v2/calendar/meeting-summary",
                      {"title": "Product Launch Planning", "meeting_date": "2026-12-11",
                       "notes": "We decided to launch in January. Agreed: Rahim will finish the API. Action: Sara will write the docs by 2026-12-12."})
        check("fix2 prior meeting summary", s == 201, str(d))
        s, d = u1.req("GET", "/api/v2/calendar/%d/prep-sheet" % mtg_id)
        sh = d.get("prep_sheet", {})
        check("fix2 prep sheet has attendees Rahim+Sara",
              s == 200 and "Rahim" in sh.get("attendees", []) and "Sara" in sh.get("attendees", []), str(d)[:500])
        check("fix2 prep sheet has agenda items",
              s == 200 and "Launch date" in sh.get("agenda", []) and "Budget review" in sh.get("agenda", []), str(d)[:400])
        check("fix2 prep sheet has both related tasks",
              s == 200 and len(sh.get("related_tasks", [])) == 2
              and any("slides" in t["title"] for t in sh["related_tasks"])
              and any("budget" in t["title"] for t in sh["related_tasks"]), str(d)[:500])
        check("fix2 prep sheet has the related note",
              s == 200 and any("research" in n["title"] for n in sh.get("related_notes", [])), str(d)[:400])
        check("fix2 prep sheet has prior meeting with decision",
              s == 200 and any(m.get("title") == "Product Launch Planning"
                               and any("launch in January" in x for x in m.get("decisions", []))
                               for m in sh.get("prior_meetings", [])), str(d)[:500])
        check("fix2 prep sheet text contains everything",
              s == 200 and all(x in d.get("text", "") for x in
                               ("Rahim", "Sara", "Launch date", "Budget review",
                                "Prepare Product Launch slides", "Product Launch budget sheet",
                                "Product Launch research")), str(d)[:600])
        s, d = u2.req("GET", "/api/v2/calendar/%d/prep-sheet" % mtg_id)
        check("fix2 other user prep sheet -> 403", s == 403, str(s))
        s, d = u1.req("GET", "/api/v2/calendar/999999/prep-sheet")
        check("fix2 missing meeting prep sheet -> 404", s == 404, str(s))
        s, d = u1.req("POST", "/api/v2/calendar/%d/prep-sheet" % mtg_id, {})
        check("fix2 save prep sheet as note",
              s == 201 and d.get("note", {}).get("title", "").startswith("Prep: Product Launch Planning"), str(d)[:400])
        s, d = u1.req("GET", "/api/v2/docs/notes?q=Prep%3A%20Product%20Launch")
        check("fix2 saved prep note findable in docs",
              s == 200 and any("Prep: Product Launch Planning" in n["title"] for n in d.get("items", [])), str(d)[:300])
        # empty meeting: renders, never invents
        s, d = u1.req("POST", "/api/v2/calendar",
                      {"title": "Quiet sync", "event_date": "2026-12-19",
                       "start_time": "15:00", "end_time": "15:30", "category": "work"})
        check("fix2 create empty meeting", s == 201, str(d))
        empty_id = d["event"]["id"]
        s, d = u1.req("GET", "/api/v2/calendar/%d/prep-sheet" % empty_id)
        sh = d.get("prep_sheet", {})
        check("fix2 empty meeting renders with empty sections",
              s == 200 and sh.get("attendees") == [] and sh.get("agenda") == []
              and sh.get("related_tasks") == [] and sh.get("related_notes") == []
              and sh.get("prior_meetings") == [], str(d)[:400])
        check("fix2 empty meeting text says nothing invented",
              s == 200 and "Quiet sync" in d.get("text", "") and "Rahim" not in d.get("text", ""), str(d)[:300])

        # --- Scheduler smoke test (in-process) ---
        import sqlite3 as _sq
        sys.path.insert(0, TMP)
        import db as _v3db
        _conn = _v3db.get_conn()
        _uid = _conn.execute("SELECT id FROM users WHERE email='cal1@example.com'").fetchone()["id"]
        from modules._common import schedule_job as _v3sj
        import modules as _v3mods
        _run = (_dt.now(_tz.utc) + _td(seconds=2)).strftime("%Y-%m-%d %H:%M:%S")
        _jid = _v3sj(_conn, _uid, "leave_now_reminder", {"event_id": lv_id, "title": "Office meeting", "leave_by": "09:15"}, _run, "once")
        _conn.commit()
        time.sleep(2.5)
        _res = _v3mods.execute_scheduled(_conn, {"id": _uid, "name": "Cal One", "email": "cal1@example.com"}, "leave_now_reminder", {"event_id": lv_id, "title": "Office meeting", "leave_by": "09:15"})
        _conn.commit()
        check("v3 scheduler smoke: leave_now_reminder runs", bool(_res) and _res.get("reminder_id"), str(_res))
        _conn.close()
        s, d = u1.req("GET", "/api/reminders")
        check("v3 leave reminder visible in v1 reminders", s == 200 and any("Leave now" in (r.get("title") or "") for r in d.get("reminders", [])), str(d)[:300])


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
