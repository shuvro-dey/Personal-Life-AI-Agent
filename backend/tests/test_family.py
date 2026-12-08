"""Tests for mod_family (Category 13, features 301, 302, 303, 304, 307, 308,
313, 314, 316, 319, 321, 325).
Stdlib only. Copies app/ to /tmp, fresh DB, starts server on PORT=18012.
Usage: python3 app/tests/test_family.py   (from the repo root)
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
from datetime import date, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
APP = os.path.join(ROOT, "app")
TMP = "/tmp/v2test_family"
PORT = 18012
BASE = "http://127.0.0.1:%d" % PORT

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
        self.cj = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.cj))
        self.csrf = None

    def req(self, path, method="GET", body=None):
        data = None
        h = {"Content-Type": "application/json"}
        if self.csrf and method != "GET":
            h["X-CSRF-Token"] = self.csrf
        if body is not None:
            data = json.dumps(body).encode("utf-8")
        r = urllib.request.Request(BASE + path, data=data, method=method, headers=h)
        try:
            with self.opener.open(r, timeout=10) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8") or "{}")
        except urllib.error.HTTPError as e:
            try:
                return e.code, json.loads(e.read().decode("utf-8") or "{}")
            except Exception:
                return e.code, {}

    def login(self, email, password):
        s, d = self.req("/api/auth/login", "POST", {"email": email, "password": password})
        assert s == 200, d
        s, d = self.req("/api/csrf")
        self.csrf = d.get("csrf_token")
        assert self.csrf


def main():
    if os.path.exists(TMP):
        shutil.rmtree(TMP)
    shutil.copytree(APP, TMP, ignore=shutil.ignore_patterns("__pycache__"))
    dbpath = os.path.join(TMP, "data", "app.db")
    if os.path.exists(dbpath):
        os.remove(dbpath)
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
        else:
            print("FAIL server did not start")
            return 1

        anon = Client()
        s, d = anon.req("/api/v2/family/contacts")
        check("unauthenticated contacts -> 401", s == 401, str(s))

        u1 = Client()
        s, d = u1.req("/api/auth/register", "POST",
                      {"name": "Test One", "email": "one@test.local",
                       "password": "password123", "lang": "en"})
        check("register user1", s == 201, str(d))
        u1.login("one@test.local", "password123")

        u2 = Client()
        s, d = u2.req("/api/auth/register", "POST",
                      {"name": "Test Two", "email": "two@test.local",
                       "password": "password123", "lang": "en"})
        check("register user2", s == 201, str(d))
        u2.login("two@test.local", "password123")

        # ---- contacts (birthday 5 days out, anniversary 10 days out)
        bday = (date.today() + timedelta(days=5)).isoformat()
        anni = (date.today() + timedelta(days=10)).isoformat()
        s, d = u1.req("/api/v2/family/contacts", "POST",
                      {"name": "Rahim Uddin", "relation": "father",
                       "phone": "+8801712345678", "birthday": bday,
                       "anniversary": anni, "emergency": True})
        check("create contact", s == 201 and d["item"]["name"] == "Rahim Uddin", str(d))
        cid = d["item"]["id"]
        check("birthday reminder linked", d["item"]["birthday_reminder_id"] is not None, str(d))
        check("anniversary reminder linked", d["item"]["anniversary_reminder_id"] is not None, str(d))
        s, d = u1.req("/api/reminders")
        check("v1 reminders contain birthday",
              any("Rahim" in r["title"] and "birthday" in r["title"].lower()
                  for r in d.get("reminders", d if isinstance(d, list) else [])), str(d)[:300])
        s, d = u1.req("/api/v2/family/contacts")
        check("list contacts", s == 200 and len(d["items"]) == 1, str(d))
        s, d = u1.req("/api/v2/family/contacts/%d" % cid)
        check("get contact", s == 200 and d["item"]["id"] == cid, str(d))
        s, d = u2.req("/api/v2/family/contacts/%d" % cid)
        check("other user get contact -> 403", s == 403, str(s))
        s, d = u1.req("/api/v2/family/contacts", "POST", {"name": "", "relation": "father"})
        check("contact empty name -> 400", s == 400, str(s))
        s, d = u1.req("/api/v2/family/contacts", "POST",
                      {"name": "Bad", "relation": "father", "phone": "abc"})
        check("contact bad phone -> 400", s == 400, str(s))
        s, d = u1.req("/api/v2/family/contacts", "POST",
                      {"name": "Bad", "relation": "alien"})
        check("contact bad relation -> 400", s == 400, str(s))
        s, d = u1.req("/api/v2/family/contacts", "POST",
                      {"name": "Bad", "relation": "friend", "birthday": "2026-13-40"})
        check("contact bad birthday -> 400", s == 400, str(s))
        s, d = u1.req("/api/v2/family/contacts/%d" % cid, "PUT",
                      {"name": "Rahim Uddin", "relation": "father",
                       "phone": "+8801712345678", "birthday": bday,
                       "anniversary": None, "notes": "Call weekly", "emergency": True})
        check("update contact clears anniversary reminder",
              s == 200 and d["item"]["notes"] == "Call weekly"
              and d["item"]["anniversary_reminder_id"] is None, str(d))
        s, d = u1.req("/api/v2/family/upcoming")
        check("upcoming has birthday in 5 days", s == 200
              and any(i["name"] == "Rahim Uddin" and i["kind"] == "birthday"
                      and i["days_left"] == 5 for i in d["items"]), str(d))
        s, d = u1.req("/api/v2/family/contacts/99999")
        check("get missing contact -> 404", s == 404, str(s))

        # ---- gifts
        s, d = u1.req("/api/v2/family/gifts", "POST",
                      {"contact_id": cid, "occasion": "birthday",
                       "idea": "A good book", "budget": 500})
        check("create gift", s == 201 and d["item"]["idea"] == "A good book", str(d))
        gid = d["item"]["id"]
        s, d = u1.req("/api/v2/family/gifts")
        check("list gifts", s == 200 and len(d["items"]) == 1
              and d["items"][0]["contact_name"] == "Rahim Uddin", str(d))
        s, d = u1.req("/api/v2/family/gifts", "POST",
                      {"contact_id": 99999, "occasion": "birthday", "idea": "x"})
        check("gift for missing contact -> 404", s == 404, str(s))
        s, d = u1.req("/api/v2/family/gifts", "POST",
                      {"occasion": "birthday", "idea": ""})
        check("gift empty idea -> 400", s == 400, str(s))
        s, d = u1.req("/api/v2/family/gifts/%d" % gid, "PUT",
                      {"contact_id": cid, "occasion": "birthday",
                       "idea": "A good book", "budget": 500, "status": "bought"})
        check("update gift status", s == 200 and d["item"]["status"] == "bought", str(d))
        s, d = u2.req("/api/v2/family/gifts/%d" % gid, "DELETE")
        check("other user delete gift -> 403", s == 403, str(s))
        s, d = u1.req("/api/v2/family/gifts/%d" % gid, "DELETE")
        check("delete gift", s == 200, str(d))

        # ---- events
        evdate = (date.today() + timedelta(days=7)).isoformat()
        s, d = u1.req("/api/v2/family/events", "POST",
                      {"title": "Family dinner", "event_date": evdate,
                       "event_time": "19:00"})
        check("create event", s == 201, str(d))
        eid = d["item"]["id"]
        s, d = u1.req("/api/v2/family/events")
        check("list events", s == 200 and len(d["items"]) == 1, str(d))
        s, d = u1.req("/api/v2/family/events", "POST",
                      {"title": "x", "event_date": "bad"})
        check("event bad date -> 400", s == 400, str(s))
        s, d = u1.req("/api/v2/family/events/%d" % eid, "PUT",
                      {"title": "Family dinner", "event_date": evdate,
                       "event_time": "20:00"})
        check("update event", s == 200 and d["item"]["event_time"] == "20:00", str(d))
        s, d = u2.req("/api/v2/family/events/%d" % eid, "DELETE")
        check("other user delete event -> 403", s == 403, str(s))
        s, d = u1.req("/api/v2/family/events/%d" % eid, "DELETE")
        check("delete event", s == 200, str(d))

        # ---- greeting cards (drafts only)
        s, d = u1.req("/api/v2/family/cards", "POST",
                      {"contact_id": cid, "kind": "birthday"})
        check("create card from template", s == 201
              and "Rahim" in d["item"]["message"], str(d))
        kid = d["item"]["id"]
        s, d = u1.req("/api/v2/family/cards")
        check("list cards labelled draft-only", s == 200 and len(d["items"]) == 1
              and "draft" in d.get("note_en", "").lower(), str(d))
        s, d = u1.req("/api/v2/family/cards", "POST",
                      {"kind": "eid", "message": "Custom Eid wish"})
        check("create custom card", s == 201
              and d["item"]["message"] == "Custom Eid wish", str(d))
        kid2 = d["item"]["id"]
        s, d = u1.req("/api/v2/family/cards", "POST", {"kind": "wrongkind"})
        check("card bad kind -> 400", s == 400, str(s))
        s, d = u2.req("/api/v2/family/cards/%d" % kid, "DELETE")
        check("other user delete card -> 403", s == 403, str(s))
        s, d = u1.req("/api/v2/family/cards/%d" % kid, "DELETE")
        check("delete card", s == 200, str(d))
        u1.req("/api/v2/family/cards/%d" % kid2, "DELETE")

        # ---- shared lists
        s, d = u1.req("/api/groups", "POST", {"name": "Family group"})
        check("v1 group create", s == 201, str(d))
        gid_group = d.get("id") or d.get("group", {}).get("id")
        s, d = u1.req("/api/v2/family/lists", "POST", {"title": "Eid shopping"})
        check("create list", s == 201, str(d))
        lid = d["item"]["id"]
        s, d = u1.req("/api/v2/family/lists/%d/items" % lid, "POST", {"text": "Rice"})
        check("add list item", s == 201, str(d))
        item_id = d["item"]["id"]
        s, d = u1.req("/api/v2/family/lists/%d/items" % lid, "POST", {"text": "Oil"})
        check("add second item", s == 201, str(d))
        s, d = u1.req("/api/v2/family/lists/%d" % lid)
        check("get list with items", s == 200 and len(d["item"]["items"]) == 2, str(d))
        s, d = u1.req("/api/v2/family/lists/%d/items/%d" % (lid, item_id),
                      "PUT", {"done": True})
        check("check off item", s == 200 and d["item"]["done"] == 1, str(d))
        s, d = u1.req("/api/v2/family/lists/%d/share" % lid, "POST",
                      {"group_id": gid_group})
        check("share list with own group", s == 200 and d["shared"] is True, str(d))
        s, d = u1.req("/api/v2/family/lists/%d" % lid)
        check("list shows share", s == 200 and len(d["item"]["shares"]) == 1, str(d))
        s, d = u2.req("/api/v2/family/lists/%d/share" % lid, "POST",
                      {"group_id": gid_group})
        check("other user share list -> 403", s == 403, str(s))
        s, d = u1.req("/api/v2/family/lists/%d/share/%d" % (lid, gid_group), "DELETE")
        check("unshare list", s == 200, str(d))
        s, d = u1.req("/api/v2/family/lists/%d/items/%d" % (lid, item_id), "DELETE")
        check("delete list item", s == 200, str(d))
        s, d = u2.req("/api/v2/family/lists/%d" % lid, "DELETE")
        check("other user delete list -> 403", s == 403, str(s))
        s, d = u1.req("/api/v2/family/lists/%d" % lid, "DELETE")
        check("delete list", s == 200, str(d))

        # ---- AI intents through /api/ai/chat
        s, d = u1.req("/api/ai/chat", "POST",
                      {"message": "When is Rahim Uddin's birthday?"})
        check("AI birthday lookup", s == 200 and d["intent"] == "birthday_lookup"
              and "Rahim" in d["reply"], str(d))
        s, d = u1.req("/api/ai/chat", "POST",
                      {"message": "gift idea for Rahim Uddin for birthday"})
        check("AI gift idea preview", s == 200 and d["preview"] is not None
              and d["preview"]["kind"] == "family_gift_create", str(d))
        token = d["preview"]["token"]
        s, d = u1.req("/api/ai/approve", "POST", {"token": token})
        check("AI approve gift", s == 200 and d["executed"] is True
              and d["result"]["gift"]["contact_id"] == cid, str(d))
        s, d = u1.req("/api/ai/chat", "POST",
                      {"message": "greeting card for Rahim Uddin birthday"})
        check("AI card draft preview", s == 200 and d["preview"] is not None
              and d["preview"]["kind"] == "family_card_create", str(d))
        token = d["preview"]["token"]
        s, d = u1.req("/api/ai/approve", "POST", {"token": token})
        check("AI approve card (draft only, nothing sent)",
              s == 200 and d["executed"] is True
              and "Rahim" in d["result"]["card"]["message"], str(d))

        # contact delete removes its v1 reminders
        s, d = u1.req("/api/v2/family/contacts/%d" % cid, "DELETE")
        check("delete contact", s == 200, str(d))
        s, d = u1.req("/api/reminders")
        rem = d.get("reminders", d if isinstance(d, list) else [])
        check("contact reminders removed",
              not any("Rahim" in r["title"] for r in rem), str(rem)[:200])

        # ================= v3: family (305, 306, 309-312, 315, 317, 318, 320, 322-324) =================
        s, d = anon.req("/api/v2/family/conflicts")
        check("v3 unauth conflicts -> 401", s == 401, str(s))

        # ---- 305 conflicts + 322 advice
        s, d = u1.req("/api/v2/family/conflicts", "POST",
                      {"person": "Rahim", "situation": "We disagreed about money for the trip."})
        check("v3 conflict create with calm draft", s == 201 and "Rahim" in d["item"]["draft"], str(d))
        cfid = d["item"]["id"]
        s, d = u1.req("/api/v2/family/advice", "POST",
                      {"situation": "Two brothers disagree about dividing the family shop."})
        check("v3 neutral advice", s == 201 and d["item"]["kind"] == "advice" and "root cause" in d["advice"].lower() or "মূল কারণ" in d["advice"], str(d))
        advid = d["item"]["id"]
        s, d = u1.req("/api/v2/family/conflicts/%d" % cfid, "PUT", {"status": "resolved"})
        check("v3 conflict resolve", s == 200 and d["item"]["status"] == "resolved", str(d))
        s, d = u1.req("/api/v2/family/conflicts", "POST", {"person": "", "situation": "x"})
        check("v3 conflict empty person -> 400", s == 400, str(s))
        s, d = u2.req("/api/v2/family/conflicts/%d" % cfid, "DELETE")
        check("v3 other user delete conflict -> 403", s == 403, str(s))
        s, d = u1.req("/api/v2/family/conflicts/%d" % cfid, "DELETE")
        check("v3 delete conflict", s == 200, str(d))
        s, d = u1.req("/api/v2/family/conflicts/%d" % advid, "DELETE")
        check("v3 delete advice", s == 200, str(d))

        # ---- 306 wedding
        s, d = u1.req("/api/v2/family/weddings", "POST",
                      {"title": "Rahim's wedding", "wed_date": "2027-01-15", "venue": "Dhaka Club", "budget": 500000})
        check("v3 wedding create + tasks", s == 201 and d["tasks_created"] == 8, str(d))
        wid = d["item"]["id"]
        s, d = u1.req("/api/v2/family/weddings/%d/guests" % wid, "POST", {"name": "Asha", "rsvp": "yes", "seats": 2})
        check("v3 wedding guest add", s == 201, str(d))
        wgid = d["item"]["id"]
        s, d = u1.req("/api/v2/family/weddings/%d/guests/%d" % (wid, wgid), "PUT", {"rsvp": "maybe"})
        check("v3 wedding guest rsvp", s == 200 and d["item"]["rsvp"] == "maybe", str(d))
        s, d = u1.req("/api/v2/family/weddings/%d/tasks" % wid)
        check("v3 wedding tasks list", s == 200 and len(d["items"]) == 8, str(d))
        tid = d["items"][0]["id"]
        s, d = u1.req("/api/v2/family/weddings/%d/tasks/%d/toggle" % (wid, tid), "POST", {})
        check("v3 wedding task toggle", s == 200 and d["item"]["done"] == 1, str(d))
        s, d = u1.req("/api/v2/family/weddings/%d/summary" % wid)
        check("v3 wedding summary", s == 200 and d["tasks_done"] == 1 and d["tasks_total"] == 8, str(d))
        s, d = u1.req("/api/v2/family/weddings/%d" % wid, "DELETE")
        check("v3 wedding delete", s == 200, str(d))

        # ---- 309 networking
        s, d = u1.req("/api/v2/family/network", "POST",
                      {"name": "Dr. Karim", "met_at": "Tech meetup", "context": "AI researcher"})
        check("v3 network create", s == 201, str(d))
        nwid = d["item"]["id"]
        s, d = u1.req("/api/v2/family/network/%d/followup" % nwid, "POST", {})
        check("v3 network followup draft", s == 200 and "Dr. Karim" in d["draft"], str(d))
        s, d = u1.req("/api/v2/family/network/%d" % nwid, "DELETE")
        check("v3 network delete", s == 200, str(d))

        # ---- 310 decisions
        s, d = u1.req("/api/v2/family/decisions", "POST",
                      {"title": "Buy a fridge", "options": ["Samsung", "LG", "Walton"], "budget": 60000,
                       "pros": "Saves food", "cons": "Costs money"})
        check("v3 decision create", s == 201 and len(d["item"]["options"]) == 3, str(d))
        dcid = d["item"]["id"]
        s, d = u1.req("/api/v2/family/decisions/%d/decide" % dcid, "POST", {"decision": "LG"})
        check("v3 decision decide", s == 200 and d["item"]["decision"] == "LG" and d["item"]["status"] == "decided", str(d))
        s, d = u1.req("/api/v2/family/decisions/%d/decide" % dcid, "POST", {"decision": "NotListed"})
        check("v3 decision invalid choice -> 400", s == 400, str(s))
        s, d = u1.req("/api/v2/family/decisions", "POST", {"title": "x", "options": []})
        check("v3 decision empty options -> 400", s == 400, str(s))
        s, d = u1.req("/api/v2/family/decisions/%d" % dcid, "DELETE")
        check("v3 decision delete", s == 200, str(d))

        # ---- 311 school
        s, d = u1.req("/api/v2/family/school", "POST",
                      {"child_name": "Rafi", "teacher": "Mrs. Akter", "message": "Rafi missed homework this week."})
        check("v3 school create with draft", s == 201 and "Mrs. Akter" in d["item"]["draft_reply"], str(d))
        scid = d["item"]["id"]
        s, d = u1.req("/api/v2/family/school-events", "POST",
                      {"child_name": "Rafi", "title": "Parent meeting", "event_date": "2026-12-12"})
        check("v3 school event create + reminder job", s == 201 and d["reminder_job_id"], str(d))
        seid = d["item"]["id"]
        s, d = u1.req("/api/v2/family/school/%d" % scid, "DELETE")
        check("v3 school delete", s == 200, str(d))
        s, d = u1.req("/api/v2/family/school-events/%d" % seid, "DELETE")
        check("v3 school event delete", s == 200, str(d))

        # ---- 311 upgraded: extractive summary + actions + date + reply kinds ----
        msg = ("Dear parent, the parent-teacher meeting will be held on 5 Dec 2026 at 10am. "
               "Please bring Rafi's report card. The meeting will discuss Rafi's progress in maths. "
               "Parents must confirm attendance by 3 Dec.")
        s, d = u1.req("/api/v2/family/school", "POST",
                      {"child_name": "Rafi", "teacher": "Mrs. Akter", "message": msg,
                       "reply_kind": "meeting_request"})
        check("311 summary is extractive", s == 201 and "parent-teacher meeting" in d["item"]["summary"].lower()
              and "talk with you" in d["item"]["draft_reply"].lower(), str(d)[:300])
        check("311 meeting date detected", d.get("meeting_date") == "2026-12-05", str(d)[:300])
        check("311 action items extracted", isinstance(d.get("action_items"), list)
              and len(d["action_items"]) >= 1, str(d)[:300])
        _sc2 = d["item"]["id"]
        s, d = u1.req("/api/v2/family/school/%d/reply" % _sc2, "POST", {"reply_kind": "thanks"})
        check("311 reply approve marks replied", s == 200 and d["item"]["status"] == "replied"
              and "thank you" in d["item"]["draft_reply"].lower(), str(d)[:300])
        s, d = u1.req("/api/v2/family/school", "POST",
                      {"child_name": "Rafi", "teacher": "Mrs. Akter", "message": "x",
                       "reply_kind": "not_a_kind"})
        check("311 bad reply kind 400", s == 400, str(s))
        s, d = u1.req("/api/v2/family/school/%d" % _sc2, "DELETE")
        check("311 second school delete", s == 200, str(d))

        # ---- 312 neighbours + 323 moves
        s, d = u1.req("/api/v2/family/neighbours", "POST", {"name": "Mr. Hossain", "note": "Lives next door"})
        check("v3 neighbour create", s == 201, str(d))
        nbid = d["item"]["id"]
        s, d = u1.req("/api/v2/family/neighbours/%d/draft" % nbid, "POST", {})
        check("v3 neighbour draft", s == 200 and "Mr. Hossain" in d["draft"], str(d))
        s, d = u1.req("/api/v2/family/moves", "POST", {"new_area": "Uttara", "old_area": "Mirpur", "move_date": "2026-12-20"})
        check("v3 move create", s == 201, str(d))
        mvid = d["item"]["id"]
        s, d = u1.req("/api/v2/family/moves/%d/guide" % mvid)
        check("v3 move guide checklist", s == 200 and len(d["checklist"]) >= 5 and "not invented" in d["note_en"].lower() or len(d.get("checklist", [])) >= 5, str(d))
        s, d = u1.req("/api/v2/family/neighbours/%d" % nbid, "DELETE")
        check("v3 neighbour delete", s == 200, str(d))
        s, d = u1.req("/api/v2/family/moves/%d" % mvid, "DELETE")
        check("v3 move delete", s == 200, str(d))

        # ---- 315 trips
        s, d = u1.req("/api/v2/family/trips", "POST",
                      {"title": "Cox's Bazar trip", "destination": "Cox's Bazar", "budget": 30000})
        check("v3 trip create", s == 201, str(d))
        trid = d["item"]["id"]
        s, d = u1.req("/api/v2/family/trips/%d/members" % trid, "POST", {"name": "Asha", "paid": 10000})
        check("v3 trip member add", s == 201, str(d))
        s, d = u1.req("/api/v2/family/trips/%d/members" % trid, "POST", {"name": "Karim", "paid": 5000})
        check("v3 trip member add 2", s == 201, str(d))
        s, d = u1.req("/api/v2/family/trips/%d/split" % trid)
        check("v3 trip split equal shares", s == 200 and d["per_person_share"] == 15000
              and d["members"][0]["balance"] == 5000, str(d))
        s, d = u2.req("/api/v2/family/trips/%d/split" % trid)
        check("v3 other user trip split -> 403", s == 403, str(s))
        s, d = u1.req("/api/v2/family/trips/%d" % trid, "DELETE")
        check("v3 trip delete", s == 200, str(d))

        # ---- 317 social guides
        s, d = u1.req("/api/v2/family/social-guides", "POST",
                      {"event_title": "Office party", "attendees": "Manager, team", "topics": "projects, cricket"})
        check("v3 social guide create", s == 201 and "Office party" in d["item"]["intro_script"], str(d))
        sgid = d["item"]["id"]
        s, d = u1.req("/api/v2/family/social-guides/%d" % sgid, "DELETE")
        check("v3 social guide delete", s == 200, str(d))

        # ---- 318 child friends
        s, d = u1.req("/api/v2/family/child-friends", "POST",
                      {"child_name": "Rafi", "friend_name": "Tanvir", "birthday": "2018-05-10"})
        check("v3 child friend create", s == 201, str(d))
        chid = d["item"]["id"]
        s, d = u1.req("/api/v2/family/child-friends/%d" % chid, "DELETE")
        check("v3 child friend delete", s == 200, str(d))

        # ---- 320 albums
        s, d = u1.req("/api/v2/family/albums", "POST", {"title": "Eid 2026", "description": "Family Eid photos"})
        check("v3 album create", s == 201, str(d))
        alid = d["item"]["id"]
        s, d = u1.req("/api/v2/family/albums/%d/items" % alid, "POST",
                      {"image_url": "/uploads/eid1.jpg", "caption": "Eid morning", "people": "Rafi, Asha", "taken_date": "2026-03-20"})
        check("v3 album item add", s == 201, str(d))
        s, d = u1.req("/api/v2/family/albums/%d" % alid)
        check("v3 album get with items", s == 200 and len(d["item"]["items"]) == 1, str(d))
        s, d = u1.req("/api/v2/family/albums/%d" % alid, "DELETE")
        check("v3 album delete", s == 200, str(d))

        # ---- 324 talents
        s, d = u1.req("/api/v2/family/talents", "POST",
                      {"child_name": "Rafi", "talent": "drawing", "interest_note": "Loves sketching animals"})
        check("v3 talent create with plan", s == 201 and "drawing" in d["item"]["plan"], str(d))
        tlid = d["item"]["id"]
        s, d = u1.req("/api/v2/family/talents/%d" % tlid, "PUT", {"progress": "Practised 3 times this week."})
        check("v3 talent progress", s == 200 and "Practised" in d["item"]["progress"], str(d))
        s, d = u2.req("/api/v2/family/talents/%d" % tlid, "DELETE")
        check("v3 other user delete talent -> 403", s == 403, str(s))
        s, d = u1.req("/api/v2/family/talents/%d" % tlid, "DELETE")
        check("v3 talent delete", s == 200, str(d))

        # ---- v3 AI intents + approve
        s, d = u1.req("/api/ai/chat", "POST", {"message": "fight with Rahim over money"})
        check("v3 AI conflict preview", s == 200 and d["preview"] is not None
              and d["preview"]["kind"] == "family_conflict_create", str(d))
        tok = d["preview"]["token"]
        s, d = u1.req("/api/ai/approve", "POST", {"token": tok})
        check("v3 AI approve conflict", s == 200 and d["executed"] is True, str(d))

        # ---- v3 scheduler smoke (in-process): family_event_reminder -> v1 reminder
        sys.path.insert(0, TMP)
        import sqlite3 as _sq3
        _c = _sq3.connect(os.path.join(TMP, "data", "app.db"))
        _c.row_factory = _sq3.Row
        _uid = _c.execute("SELECT id FROM users WHERE email='one@test.local'").fetchone()["id"]
        _c.close()
        import db as _v3db
        from modules._common import schedule_job as _sj
        from datetime import datetime as _dt, timedelta as _td
        _conn = _v3db.get_conn()
        _past = (_dt.utcnow() - _td(seconds=5)).strftime("%Y-%m-%d %H:%M:%S")
        _jid = _sj(_conn, _uid, "family_event_reminder",
                   {"title": "Rafi: Parent meeting", "event_date": "2026-12-12"}, _past, "once")
        _conn.commit()
        _conn.close()
        import scheduler as _v3sched
        _ran, _f = _v3sched.run_due_once()
        check("v3 scheduler ran family reminder", _ran >= 1 and _f == 0, "ran=%s failed=%s" % (_ran, _f))
        _conn = _v3db.get_conn()
        _row = _conn.execute("SELECT * FROM reminders WHERE user_id=? AND title LIKE '%Parent meeting%'",
                             (_uid,)).fetchone()
        check("v3 scheduler reminder exists", _row is not None, str(_row))
        _conn.close()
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
