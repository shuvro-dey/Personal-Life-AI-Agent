"""Standalone tests for the mail v2 module (Category 1).

Copies app/ to /tmp/v2test_mail, fresh DB, starts the server on
PORT=18701, registers two users, exercises every mail route plus
negative tests (401/403/400) and the AI intents through /api/ai/chat.
Stdlib only. Prints PASS n/n, exits non-zero on any failure.
"""
import base64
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

APP = os.path.expanduser("~/workspace/goals/personal-life-ai-assistant-social-media-app/app")
TMP = "/tmp/v2test_mail"
PORT = 18701
BASE = "http://127.0.0.1:%d" % PORT

PASSED = 0
TOTAL = 0


def check(name, cond, extra=""):
    global PASSED, TOTAL
    TOTAL += 1
    if cond:
        PASSED += 1
        print("PASS %s" % name)
    else:
        print("FAIL %s %s" % (name, extra))


class Client:
    def __init__(self):
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.jar))
        self.csrf = None

    def req(self, method, path, body=None, csrf=True, headers=None):
        url = BASE + path
        data = None
        hdrs = dict(headers or {})
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            hdrs["Content-Type"] = "application/json"
        if csrf and method in ("POST", "PUT", "DELETE") and self.csrf:
            hdrs["X-CSRF-Token"] = self.csrf
        r = urllib.request.Request(url, data=data, headers=hdrs, method=method)
        try:
            with self.opener.open(r, timeout=10) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8") or "{}")
        except urllib.error.HTTPError as e:
            try:
                return e.code, json.loads(e.read().decode("utf-8") or "{}")
            except Exception:
                return e.code, {}

    def get_csrf(self):
        s, d = self.req("GET", "/api/csrf", csrf=False)
        self.csrf = d.get("csrf_token")
        return s == 200 and self.csrf

    def register(self, name, email, pw="password123"):
        return self.req("POST", "/api/auth/register", {
            "name": name, "email": email, "password": pw}, csrf=False)

    def login(self, email, pw="password123"):
        s, d = self.req("POST", "/api/auth/login", {"email": email, "password": pw},
                        csrf=False)
        if s == 200:
            self.get_csrf()
        return s, d


def wait_up(proc, timeout=20):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with urllib.request.urlopen(BASE + "/", timeout=3) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(0.5)
    return False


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
        if not wait_up(proc):
            print("FAIL server did not start")
            return 1
        alice = Client()
        bob = Client()
        anon = Client()

        # --- auth / manifest ---
        s, d = alice.register("Alice", "alice@example.com")
        check("register alice 201", s == 201, str(s))
        s, d = bob.register("Bob", "bob@example.com")
        check("register bob 201", s == 201, str(s))
        s, d = alice.login("alice@example.com")
        check("login alice 200 + csrf", s == 200 and bool(alice.csrf), str(s))
        s, d = bob.login("bob@example.com")
        check("login bob 200 + csrf", s == 200 and bool(bob.csrf), str(s))
        s, d = alice.req("GET", "/api/v2")
        check("manifest lists mail", s == 200 and any(
            m.get("slug") == "mail" for m in d.get("modules", [])), str(d)[:200])
        s, d = anon.req("GET", "/api/v2/mail", csrf=False)
        check("unauthenticated list -> 401", s == 401, str(s))

        # --- send / inbox ---
        s, d = alice.req("POST", "/api/v2/mail", {
            "to_email": "bob@example.com", "subject": "Meeting 2026-12-15",
            "body": "Hi Bob. Please join the meeting on 2026-12-15. The bill is ৳500. Thanks!"})
        check("alice sends mail 201", s == 201 and d.get("item", {}).get("folder") == "sent", str(d)[:300])
        sent_id = d.get("item", {}).get("id")
        s, d = bob.req("GET", "/api/v2/mail?folder=inbox")
        check("bob inbox has 1 mail", s == 200 and len(d.get("items", [])) == 1, str(d)[:200])
        inbox_id = d["items"][0]["id"]
        check("inbox mail label is bill (auto-triage)", d["items"][0].get("label") == "bill",
              str(d["items"][0].get("label")))
        s, d = bob.req("GET", "/api/v2/mail/counts")
        check("counts inbox_unread=1", s == 200 and d.get("counts", {}).get("inbox_unread") == 1, str(d)[:200])
        s, d = alice.req("GET", "/api/v2/mail/%d" % inbox_id)
        check("other-user mail -> 403", s == 403, str(s))
        s, d = bob.req("GET", "/api/v2/mail/%d" % inbox_id)
        check("bob reads own mail", s == 200 and d["item"]["subject"].startswith("Meeting"), str(d)[:200])

        # --- AI helpers on a mail ---
        s, d = bob.req("POST", "/api/v2/mail/%d/summarise" % inbox_id, {"sentences": 2})
        check("summarise returns extractive summary + date + amount",
              s == 200 and d.get("summary") and "2026-12-15" in d.get("dates_found", [])
              and d.get("amounts_found"), str(d)[:300])
        s, d = bob.req("POST", "/api/v2/mail/%d/smart-reply" % inbox_id, {"tone": "formal"})
        check("smart-reply returns draft only", s == 200 and d.get("draft") and "Dear" in d["draft"], str(d)[:200])
        s, d = bob.req("GET", "/api/v2/mail?folder=sent")
        check("smart-reply did NOT send (bob sent=0)", s == 200 and len(d.get("items", [])) == 0, str(d)[:200])
        s, d = bob.req("POST", "/api/v2/mail/%d/translate" % inbox_id, {})
        check("translate returns draft", s == 200 and "draft" in d, str(d)[:200])
        s, d = bob.req("POST", "/api/v2/mail/%d/tone" % inbox_id, {})
        check("tone fix returns draft", s == 200 and "draft" in d, str(d)[:200])
        s, d = bob.req("POST", "/api/v2/mail/%d/calendar-draft" % inbox_id, {})
        check("calendar draft extracts 2026-12-15",
              s == 200 and d.get("draft", {}).get("due_at") == "2026-12-15", str(d)[:300])
        s, d = bob.req("POST", "/api/v2/mail/check-scam",
                       {"text": "Your bKash account will be blocked! Send your OTP now to verify."})
        check("scam check flags OTP/bKash", s == 200 and d.get("check", {}).get("risk") in ("medium", "high")
              and d["check"]["warnings"], str(d)[:300])

        # --- spam / read / search / digest / followups ---
        s, d = bob.req("POST", "/api/v2/mail/%d/spam" % inbox_id, {})
        check("mark spam", s == 200 and d["item"]["folder"] == "spam", str(d)[:200])
        s, d = bob.req("POST", "/api/v2/mail/%d/unspam" % inbox_id, {})
        check("unmark spam -> inbox", s == 200 and d["item"]["folder"] == "inbox", str(d)[:200])
        s, d = bob.req("POST", "/api/v2/mail/%d/read" % inbox_id, {})
        check("mark read", s == 200 and d["item"]["is_read"] is True, str(d)[:200])
        s, d = bob.req("GET", "/api/v2/mail?q=Meeting")
        check("search finds mail", s == 200 and len(d.get("items", [])) == 1, str(d)[:200])
        s, d = bob.req("GET", "/api/v2/mail/digest")
        check("digest returns label counts", s == 200 and "label_counts" in d, str(d)[:200])
        s, d = alice.req("GET", "/api/v2/mail/followups")
        check("followups lists unanswered sent mail", s == 200 and len(d.get("items", [])) >= 1, str(d)[:200])

        # --- priority senders ---
        s, d = alice.req("POST", "/api/v2/mail/priority", {"sender_name": "Bob", "sender_email": "bob@example.com"})
        check("add priority sender 201", s == 201, str(d)[:200])
        pid = d.get("item", {}).get("id")
        s, d = alice.req("GET", "/api/v2/mail/priority")
        check("list priority senders", s == 200 and len(d.get("items", [])) == 1, str(d)[:200])
        s, d = alice.req("DELETE", "/api/v2/mail/priority/%d" % pid)
        check("delete priority sender", s == 200, str(d)[:200])

        # --- drafts: save, edit, send ---
        s, d = alice.req("POST", "/api/v2/mail", {
            "to_email": "bob@example.com", "subject": "Draft one", "body": "draft body",
            "save_draft": True, "scheduled_at": "2026-12-02"})
        check("save draft 201", s == 201 and d.get("draft") is True, str(d)[:200])
        draft_id = d["item"]["id"]
        s, d = alice.req("PUT", "/api/v2/mail/%d" % draft_id, {"subject": "Draft one edited"})
        check("edit draft", s == 200 and d["item"]["subject"] == "Draft one edited", str(d)[:200])
        s, d = alice.req("POST", "/api/v2/mail/%d/attachment" % draft_id, {
            "filename": "note.png",
            "data_b64": base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"\x00" * 20).decode()})
        check("attach PNG to draft", s == 200 and d["item"].get("attachment_url", "").startswith("/uploads/"), str(d)[:300])
        s, d = alice.req("GET", "/api/v2/mail/%d/attachment" % draft_id)
        check("get attachment url", s == 200 and d.get("url", "").startswith("/uploads/"), str(d)[:200])
        s, d = alice.req("POST", "/api/v2/mail/%d/attachment" % draft_id, {
            "filename": "evil.exe", "data_b64": base64.b64encode(b"MZ" + b"\x00" * 10).decode()})
        check("bad attachment type -> 400", s == 400, str(s))
        s, d = alice.req("POST", "/api/v2/mail/%d/send" % draft_id, {})
        check("send draft", s == 200 and d["item"]["folder"] == "sent", str(d)[:200])
        s, d = bob.req("GET", "/api/v2/mail?folder=inbox")
        check("bob inbox now 2 mails", s == 200 and len(d.get("items", [])) == 2, str(d)[:200])

        # --- negative input tests ---
        s, d = alice.req("POST", "/api/v2/mail", {"to_email": "nobody@example.com", "subject": "x", "body": "y"})
        check("send to unknown user -> 400", s == 400, str(s))
        s, d = alice.req("POST", "/api/v2/mail", {"to_email": "bob@example.com", "subject": "x", "body": ""})
        check("empty body -> 400", s == 400, str(s))
        s, d = alice.req("POST", "/api/v2/mail", {"to_email": "alice@example.com", "subject": "x", "body": "y"})
        check("mail to self -> 400", s == 400, str(s))
        s, d = alice.req("GET", "/api/v2/mail/999999")
        check("missing mail -> 404", s == 404, str(s))
        s, d = alice.req("POST", "/api/v2/mail", {"to_email": "bob@example.com", "subject": "x", "body": "y"}, csrf=False)
        check("missing CSRF -> 403", s == 403, str(s))
        # restore csrf after the no-csrf call (client still has it)
        s, d = alice.req("POST", "/api/v2/mail/%d/read" % sent_id, {})
        check("csrf still works after 403 test", s == 200, str(s))

        # --- AI intents through /api/ai/chat ---
        s, d = alice.req("POST", "/api/ai/chat", {
            "message": "write an email to bob@example.com subject Hello AI body This is an AI mail draft."})
        check("AI mail_write returns mail_send preview",
              s == 200 and (d.get("preview") or {}).get("kind") == "mail_send", str(d)[:300])
        token = (d.get("preview") or {}).get("token")
        if token:
            s, d = alice.req("POST", "/api/ai/approve", {"token": token})
            check("approve mail_send executes", s == 200 and d.get("executed") is True, str(d)[:300])
            s, d = bob.req("GET", "/api/v2/mail?folder=inbox&q=Hello%20AI")
            check("approved AI mail in bob inbox", s == 200 and len(d.get("items", [])) == 1, str(d)[:200])
        else:
            check("approve mail_send executes (no token)", False, "no preview token")
        s, d = bob.req("POST", "/api/ai/chat", {"message": "unread mail"})
        check("AI unread mail reply", s == 200 and "reply" in d, str(d)[:300])

        # --- delete (trash then permanent) ---
        s, d = bob.req("DELETE", "/api/v2/mail/%d" % inbox_id)
        check("delete -> trash", s == 200 and d.get("trashed") is True, str(d)[:200])
        s, d = bob.req("DELETE", "/api/v2/mail/%d" % inbox_id)
        check("delete from trash -> gone", s == 200 and d.get("deleted") is True, str(d)[:200])
        s, d = bob.req("GET", "/api/v2/mail/%d" % inbox_id)
        check("deleted mail -> 404", s == 404, str(s))

        # ================= v3 additions =================
        import sqlite3 as _sq
        from datetime import datetime as _dt, timedelta as _td, timezone as _tz
        _dbp = os.path.join(TMP, "data", "app.db")
        _con = _sq.connect(_dbp)
        _con.row_factory = _sq.Row
        _bob_id = _con.execute("SELECT id FROM users WHERE email='bob@example.com'").fetchone()["id"]
        _alice_id = _con.execute("SELECT id FROM users WHERE email='alice@example.com'").fetchone()["id"]
        _con.close()

        # --- WhatsApp whitelist + summary (feature 4) ---
        s, d = anon.req("GET", "/api/v2/mail/whatsapp", csrf=False)
        check("v3 unauthenticated whatsapp -> 401", s == 401, str(s))
        s, d = alice.req("POST", "/api/v2/mail/whatsapp", {"name": "University Group", "kind": "group"})
        check("v3 add whatsapp chat 201", s == 201 and d.get("item", {}).get("name") == "University Group", str(d)[:200])
        wa_id = d["item"]["id"]
        s, d = alice.req("POST", "/api/v2/mail/whatsapp", {"name": "NoName"})
        check("v3 whatsapp bad kind defaults group (no error)", s == 201, str(s))
        s, d = alice.req("POST", "/api/v2/mail/whatsapp/%d/messages" % wa_id, {"messages": [
            {"sender": "Rahim", "body": "Alice, assignment due tomorrow?"},
            {"sender": "Sara", "body": "Urgent: exam fee money deadline is tomorrow, please pay."},
            {"sender": "Rahim", "body": "Class at 10am in room 5."}]})
        check("v3 import whatsapp messages 201", s == 201 and d.get("imported") == 3, str(d)[:200])
        s, d = alice.req("POST", "/api/v2/mail/whatsapp/%d/messages" % wa_id, {"messages": []})
        check("v3 empty message import -> 400", s == 400, str(s))
        s, d = alice.req("GET", "/api/v2/mail/whatsapp/summary")
        ch = [c for c in d.get("chats", []) if c["name"] == "University Group"]
        check("v3 whatsapp summary has tagged + urgent",
              s == 200 and ch and len(ch[0].get("tagged", [])) == 1 and len(ch[0].get("urgent", [])) == 1, str(d)[:400])
        s, d = alice.req("POST", "/api/v2/mail/whatsapp/%d/draft-reply" % wa_id, {})
        check("v3 whatsapp draft reply (not sent)", s == 200 and "draft" in d and "University Group" in d["draft"], str(d)[:200])
        s, d = bob.req("DELETE", "/api/v2/mail/whatsapp/%d" % wa_id)
        check("v3 other-user whatsapp delete -> 403", s == 403, str(s))

        # --- DM inbox (feature 23): WhatsApp needs a whitelisted chat ---
        s, d = alice.req("POST", "/api/v2/mail/dm", {"platform": "whatsapp", "sender": "Rahim", "body": "hi"})
        check("v3 whatsapp DM without whitelist name -> 400", s == 400, str(s))
        s, d = alice.req("POST", "/api/v2/mail/dm", {"platform": "whatsapp", "whitelist_name": "University Group", "sender": "Rahim", "body": "Assignment link?"})
        check("v3 whatsapp DM import 201", s == 201, str(d)[:200])
        dm_id = d["item"]["id"]
        s, d = alice.req("POST", "/api/v2/mail/dm", {"platform": "instagram", "sender": "Shop", "body": "Your order shipped!", "is_business": True})
        check("v3 instagram DM import 201", s == 201, str(d)[:200])
        s, d = alice.req("GET", "/api/v2/mail/dm/summary")
        check("v3 dm summary counts unread", s == 200 and d.get("unread_total") == 2, str(d)[:200])
        s, d = alice.req("POST", "/api/v2/mail/dm/%d/draft-reply" % dm_id, {})
        check("v3 dm draft reply", s == 200 and "draft" in d, str(d)[:200])
        s, d = alice.req("POST", "/api/v2/mail/dm/%d/read" % dm_id, {})
        check("v3 dm mark read", s == 200, str(d)[:200])

        # --- OOO (feature 9) ---
        s, d = alice.req("POST", "/api/v2/calendar", {"title": "Annual leave", "event_date": "2026-12-24", "start_time": "09:00", "category": "other"})
        check("v3 leave event for ooo draft", s == 201, str(d)[:200])
        s, d = alice.req("POST", "/api/v2/mail/ooo/draft", {})
        check("v3 ooo draft finds leave event", s == 200 and d.get("start_date") == "2026-12-24", str(d)[:300])
        s, d = alice.req("PUT", "/api/v2/mail/ooo", {"enabled": True, "start_date": "2026-12-24", "end_date": "2026-12-26", "alt_contact": "Bob", "msg_internal": "On leave.", "msg_external": "Out of office."})
        check("v3 set ooo enabled", s == 200 and d["item"]["enabled"] == 1, str(d)[:200])
        s, d = alice.req("PUT", "/api/v2/mail/ooo", {"enabled": True, "start_date": "2026-12-26", "end_date": "2026-12-24"})
        check("v3 ooo end before start -> 400", s == 400, str(s))
        s, d = alice.req("GET", "/api/v2/mail/ooo")
        check("v3 get ooo", s == 200 and d["item"]["enabled"] == 1, str(d)[:200])

        # --- Voice note to mail draft (feature 11) ---
        s, d = alice.req("POST", "/api/v2/mail/voice-draft", {"transcript": "Hi Bob. Urgent. Please send the report tomorrow morning. Thanks.", "to_email": "bob@example.com", "tone": "friendly"})
        check("v3 voice draft 201 + urgent subject", s == 201 and d["draft"]["subject"].startswith("জরুরি"), str(d)[:300])
        vn_id = d["item"]["id"]
        s, d = alice.req("POST", "/api/v2/mail/voice-drafts/%d/save" % vn_id, {})
        check("v3 voice draft saved as mail draft", s == 200 and d.get("mail_draft_id"), str(d)[:200])
        s, d = alice.req("POST", "/api/v2/mail/voice-draft", {"transcript": "Hello there.", "tone": "formal"})
        check("v3 voice draft without recipient 201", s == 201, str(d)[:200])
        vn2 = d["item"]["id"]
        s, d = alice.req("POST", "/api/v2/mail/voice-drafts/%d/save" % vn2, {})
        check("v3 save voice draft without recipient -> 400", s == 400, str(s))

        # --- Contacts (feature 12) ---
        s, d = alice.req("POST", "/api/v2/mail", {"to_email": "bob@example.com", "subject": "New number", "body": "Hi Bob. My new number is 01712345678. I am now Manager at the office. My birthday is 1990-05-01."})
        check("v3 mail with phone/title/birthday sent", s == 201, str(d)[:200])
        s, d = bob.req("POST", "/api/v2/mail/scan-contacts", {})
        check("v3 scan contacts creates suggestions", s == 200 and d.get("created", 0) >= 2, str(d)[:200])
        s, d = bob.req("GET", "/api/v2/mail/contact-suggestions")
        check("v3 suggestions listed", s == 200 and len(d.get("items", [])) >= 2, str(d)[:200])
        ph = [x for x in d["items"] if x["field"] == "phone"]
        check("v3 phone suggestion present", bool(ph), str(d)[:200])
        s, d = bob.req("POST", "/api/v2/mail/contact-suggestions/%d/approve" % ph[0]["id"], {})
        check("v3 approve suggestion", s == 200 and d["item"]["status"] == "approved", str(d)[:200])
        s, d = bob.req("GET", "/api/v2/mail/contacts")
        check("v3 contact created from suggestion with phone", s == 200 and any(c.get("phone") == "01712345678" for c in d.get("items", [])), str(d)[:300])
        s, d = bob.req("POST", "/api/v2/mail/contact-suggestions/%d/approve" % ph[0]["id"], {})
        check("v3 re-approve suggestion -> 400", s == 400, str(s))
        s, d = alice.req("GET", "/api/v2/mail/contact-suggestions")
        check("v3 other-user suggestions are separate (0 for alice)", s == 200 and len(d.get("items", [])) == 0, str(d)[:200])

        # --- Bulk unsubscribe (feature 14) ---
        s, d = alice.req("POST", "/api/v2/mail", {"to_email": "bob@example.com", "subject": "Weekly Newsletter offers", "body": "Great offers this week. Unsubscribe: https://example.com/unsubscribe?id=1"})
        check("v3 newsletter mail sent", s == 201, str(d)[:200])
        s, d = bob.req("GET", "/api/v2/mail/unsubscribe")
        check("v3 unsubscribe overview lists newsletter sender", s == 200 and any(x["sender_email"] == "alice@example.com" and x["never_opened"] for x in d.get("senders", [])), str(d)[:300])
        s, d = bob.req("POST", "/api/v2/mail/unsubscribe", {"senders": [{"sender_email": "alice@example.com", "sender_name": "Alice"}]})
        check("v3 unsubscribe request returns link", s == 201 and d["items"] and "unsubscribe" in (d["items"][0].get("unsubscribe_link") or ""), str(d)[:300])
        unsub_id = d["items"][0]["id"]
        s, d = alice.req("POST", "/api/v2/mail", {"to_email": "bob@example.com", "subject": "Electricity bill", "body": "Your electricity bill is ৳500."})
        check("v3 bill mail sent", s == 201, str(d)[:200])
        s, d = bob.req("POST", "/api/v2/mail/unsubscribe", {"senders": [{"sender_email": "alice@example.com", "sender_name": "Alice"}]})
        check("v3 bill sender protected from bulk unsubscribe", s == 201 and len(d.get("items", [])) == 0, str(d)[:200])
        s, d = bob.req("DELETE", "/api/v2/mail/unsubscribe/%d" % unsub_id)
        check("v3 undo unsubscribe", s == 200, str(d)[:200])

        # --- Travel parser (feature 16) ---
        s, d = alice.req("POST", "/api/v2/mail", {"to_email": "bob@example.com", "subject": "Flight booking", "body": "Your flight BG 123 is confirmed. PNR ABC123, seat 12A. Travel on 2026-12-20 at 10:30. Hotel Dhaka Inn."})
        check("v3 booking mail sent", s == 201, str(d)[:200])
        s, d = bob.req("GET", "/api/v2/mail?folder=inbox&q=Flight%20booking")
        travel_mail_id = d["items"][0]["id"]
        s, d = bob.req("POST", "/api/v2/mail/%d/parse-travel" % travel_mail_id, {})
        check("v3 parse travel: flight+PNR+seat", s == 200 and d["parsed"]["flight"] == "BG123" and d["parsed"]["pnr"] == "ABC123" and d["parsed"]["seat"] == "12A", str(d)[:400])
        check("v3 parse travel: date+time", d["parsed"]["dates"] == ["2026-12-20"] and d["parsed"]["times"] == ["10:30"], str(d)[:300])
        s, d = bob.req("POST", "/api/v2/mail/%d/travel-to-calendar" % travel_mail_id, {"title": "Flight BG123", "event_date": "2026-12-20", "start_time": "10:30", "location": "Dhaka Inn", "notes": "PNR ABC123"})
        check("v3 travel added to calendar", s == 201 and d.get("event", {}).get("title") == "Flight BG123", str(d)[:300])
        s, d = alice.req("POST", "/api/v2/mail/%d/parse-travel" % travel_mail_id, {})
        check("v3 other-user parse travel -> 403", s == 403, str(s))

        # --- Job tracker (feature 17) ---
        s, d = alice.req("POST", "/api/v2/mail", {"to_email": "bob@example.com", "subject": "Interview invitation", "body": "We would like to invite you for an interview on 2026-12-18 for the Software Engineer role."})
        check("v3 interview mail sent", s == 201, str(d)[:200])
        s, d = bob.req("POST", "/api/v2/mail/scan-jobs", {})
        check("v3 scan jobs finds interview", s == 200 and any(x["status"] == "interview" for x in d.get("found", [])), str(d)[:300])
        s, d = bob.req("POST", "/api/v2/mail/jobs", {"company": "Acme Ltd", "role": "Engineer", "status": "interview", "interview_date": "2026-12-18"})
        check("v3 create job 201", s == 201, str(d)[:200])
        job_id = d["item"]["id"]
        s, d = bob.req("GET", "/api/v2/mail/jobs/report")
        check("v3 jobs report counts interview=1", s == 200 and d["counts"]["interview"] == 1, str(d)[:200])
        s, d = bob.req("PUT", "/api/v2/mail/jobs/%d" % job_id, {"status": "offer"})
        check("v3 update job to offer", s == 200 and d["item"]["status"] == "offer", str(d)[:200])
        s, d = bob.req("PUT", "/api/v2/mail/jobs/%d" % job_id, {"status": "hired"})
        check("v3 invalid job status -> 400", s == 400, str(s))
        s, d = alice.req("GET", "/api/v2/mail/jobs")
        check("v3 other-user jobs are separate", s == 200 and len(d.get("items", [])) == 0, str(d)[:200])

        # --- Document expiry (feature 22) ---
        s, d = alice.req("POST", "/api/v2/mail", {"to_email": "bob@example.com", "subject": "Passport renewal", "body": "Your passport expires on 2027-06-01. Please renew."})
        check("v3 passport mail sent", s == 201, str(d)[:200])
        s, d = bob.req("POST", "/api/v2/mail/scan-docs", {})
        check("v3 scan docs finds passport", s == 200 and any(x["doc_type"] == "passport" for x in d.get("found", [])), str(d)[:300])
        s, d = bob.req("POST", "/api/v2/mail/docs", {"doc_type": "passport", "doc_name": "My Passport", "expiry_date": "2027-06-01"})
        check("v3 create doc 201", s == 201, str(d)[:200])
        doc_id = d["item"]["id"]
        s, d = bob.req("GET", "/api/v2/mail/docs/upcoming")
        check("v3 docs upcoming flags watch", s == 200 and any(x["doc_name"] == "My Passport" for x in d.get("items", [])), str(d)[:200])
        s, d = bob.req("POST", "/api/v2/mail/docs/%d/reminders" % doc_id, {})
        check("v3 doc reminders scheduled (90/30/7)", s == 201 and len(d.get("jobs", [])) == 3, str(d)[:300])
        s, d = bob.req("POST", "/api/v2/mail/docs", {"doc_type": "rocket", "doc_name": "X"})
        check("v3 invalid doc type -> 400", s == 400, str(s))

        # --- Missed calls (feature 24) ---
        s, d = alice.req("POST", "/api/v2/mail/calls", {"caller_name": "Rahim", "phone": "01711111111", "kind": "missed", "reason": "Hospital visit tomorrow, urgent"})
        check("v3 log missed call (urgent flagged)", s == 201 and d["item"]["is_urgent"] == 1, str(d)[:200])
        call_id = d["item"]["id"]
        s, d = alice.req("POST", "/api/v2/mail/calls/%d/callback-draft" % call_id, {"callback_time": "tomorrow morning"})
        check("v3 callback draft (no call made)", s == 200 and "Rahim" in d["draft"], str(d)[:200])
        s, d = bob.req("POST", "/api/v2/mail/calls/%d/callback-draft" % call_id, {})
        check("v3 other-user call draft -> 403", s == 403, str(s))

        # --- Audit completion: WhatsApp export import + action items + unread (feature 4) ---
        _wa_export = ("[02/12/26, 09:00 AM] Sir: Tomorrow assignment submit korte hobe\n"
                      "[02/12/26, 09:01 AM] Rahim: ok sir, exam 15 Dec\n"
                      "[02/12/26, 09:02 AM] Sara: Alice, class routine change? please reply")
        s, d = alice.req("POST", "/api/v2/mail/whatsapp/%d/export" % wa_id, {"export_text": _wa_export})
        check("audit4 whatsapp export import 201", s == 201 and d.get("imported") == 3, str(d)[:300])
        s, d = alice.req("POST", "/api/v2/mail/whatsapp/%d/export" % wa_id, {"export_text": "hello world, no timestamps here"})
        check("audit4 unparsable export -> 400", s == 400, str(s))
        s, d = bob.req("POST", "/api/v2/mail/whatsapp/%d/export" % wa_id, {"export_text": _wa_export})
        check("audit4 other-user export import -> 403", s == 403, str(s))
        s, d = alice.req("GET", "/api/v2/mail/whatsapp/summary")
        ch = [c for c in d.get("chats", []) if c["name"] == "University Group"][0]
        check("audit4 summary has unread + action items + needs_reply",
              ch.get("unread_count") == 6 and len(ch.get("action_items", [])) >= 2
              and len(ch.get("needs_reply", [])) >= 1, str(ch)[:500])
        s, d = alice.req("POST", "/api/v2/mail/whatsapp/%d/read" % wa_id, {})
        check("audit4 mark whatsapp read", s == 200, str(d)[:200])
        s, d = alice.req("GET", "/api/v2/mail/whatsapp/summary")
        ch = [c for c in d.get("chats", []) if c["name"] == "University Group"][0]
        check("audit4 unread is 0 after mark read", ch.get("unread_count") == 0, str(ch)[:200])

        # --- Audit completion: DM export import (feature 23) ---
        _fb_export = {"messages": [
            {"sender_name": "Ayesha", "timestamp_ms": 1730000000000, "content": "Hi, exam kobe?"},
            {"sender_name": "Me", "timestamp_ms": 1730000060000, "content": "15 Dec, assignment due tomorrow"}]}
        s, d = alice.req("POST", "/api/v2/mail/dm/import-export", {"platform": "facebook", "export_json": _fb_export})
        check("audit23 facebook export import 201", s == 201 and d.get("imported") == 2, str(d)[:300])
        s, d = alice.req("POST", "/api/v2/mail/dm/import-export", {"platform": "facebook", "export_json": {"messages": []}})
        check("audit23 empty facebook export -> 400", s == 400, str(s))
        s, d = alice.req("POST", "/api/v2/mail/dm/import-export", {"platform": "whatsapp", "export_text": _wa_export})
        check("audit23 whatsapp export without whitelist -> 400", s == 400, str(s))
        s, d = alice.req("POST", "/api/v2/mail/dm/import-export", {"platform": "whatsapp", "whitelist_name": "University Group", "export_text": _wa_export})
        check("audit23 whatsapp export import 201", s == 201 and d.get("imported") == 3, str(d)[:300])
        s, d = alice.req("GET", "/api/v2/mail/dm/summary")
        check("audit23 dm summary has needs_reply + action_items + by_platform",
              s == 200 and len(d.get("needs_reply", [])) >= 1 and len(d.get("action_items", [])) >= 1
              and d.get("by_platform", {}).get("facebook", 0) >= 2, str(d)[:400])

        # --- Audit completion: voicemail summarise + callback queue (feature 24) ---
        s, d = alice.req("POST", "/api/v2/mail/calls", {"caller_name": "Dr Karim", "phone": "01933333333", "kind": "voicemail",
                                                         "transcript": "Hello, this is Dr Karim. Your test report is ready. Please collect it tomorrow before 12pm. Bring your prescription."})
        check("audit24 log voicemail with transcript", s == 201, str(d)[:200])
        vm_id = d["item"]["id"]
        s, d = alice.req("POST", "/api/v2/mail/calls/%d/summarise" % vm_id, {})
        check("audit24 voicemail summarise has points + actions + verdict",
              s == 200 and len(d.get("summary_points", [])) >= 1 and d.get("verdict") in
              ("call_back_today", "verify_first", "call_back_tomorrow"), str(d)[:400])
        s, d = alice.req("GET", "/api/v2/mail/calls/summary")
        check("audit24 callback queue lists unreturned calls",
              s == 200 and d.get("awaiting_callback", 0) >= 2, str(d)[:300])
        s, d = alice.req("POST", "/api/v2/mail/calls/%d/returned" % vm_id, {})
        check("audit24 mark call returned", s == 200 and d.get("returned") is True, str(d)[:200])
        s, d = alice.req("GET", "/api/v2/mail/calls/summary")
        check("audit24 queue shrinks after returned",
              s == 200 and all(c["id"] != vm_id for c in d.get("calls", [])), str(d)[:300])
        s, d = bob.req("POST", "/api/v2/mail/calls/%d/summarise" % vm_id, {})
        check("audit24 other-user summarise -> 403", s == 403, str(s))
        s, d = alice.req("POST", "/api/v2/mail/calls", {"caller_name": "X", "phone": "01000000000", "kind": "missed"})
        _nocall = d["item"]["id"]
        s, d = alice.req("POST", "/api/v2/mail/calls/%d/summarise" % _nocall, {})
        check("audit24 summarise with no transcript -> 400", s == 400, str(s))

        # --- Emergency contacts + notify (feature 25) ---
        s, d = alice.req("POST", "/api/v2/mail/emergency-contacts", {"name": "Bob", "phone": "01822222222", "relation": "brother", "priority": 1, "app_user_id": _bob_id})
        check("v3 add emergency contact (app user)", s == 201, str(d)[:200])
        s, d = alice.req("POST", "/api/v2/mail/emergency-draft", {"context": "I am at the hospital after an accident.", "hospital": "Dhaka Medical"})
        check("v3 emergency draft lists contact", s == 200 and "Dhaka Medical" in d["draft"] and len(d.get("contacts", [])) == 1, str(d)[:300])
        s, d = alice.req("POST", "/api/ai/chat", {"message": "alert my family now please"})
        check("v3 AI emergency_notify preview", s == 200 and (d.get("preview") or {}).get("kind") == "emergency_notify", str(d)[:300])
        token = (d.get("preview") or {}).get("token")
        if token:
            s, d = alice.req("POST", "/api/ai/approve", {"token": token})
            check("v3 approve emergency_notify executes", s == 200 and d.get("executed") is True, str(d)[:300])
            s, d = bob.req("GET", "/api/v2/mail?folder=inbox&q=Emergency")
            check("v3 emergency mail reached bob", s == 200 and len(d.get("items", [])) == 1, str(d)[:200])
        else:
            check("v3 approve emergency_notify executes (no token)", False, "no preview token")
            check("v3 emergency mail reached bob (no token)", False, "no preview token")

        # --- AI intents (v3) ---
        s, d = alice.req("POST", "/api/ai/chat", {"message": "whatsapp summary"})
        check("v3 AI whatsapp summary reply", s == 200 and "University Group" in (d.get("reply") or ""), str(d)[:300])
        s, d = alice.req("POST", "/api/ai/chat", {"message": "out of office 2026-12-24 to 2026-12-26"})
        check("v3 AI ooo_draft preview", s == 200 and (d.get("preview") or {}).get("kind") == "ooo_activate", str(d)[:300])
        token = (d.get("preview") or {}).get("token")
        if token:
            s, d = alice.req("POST", "/api/ai/approve", {"token": token})
            check("v3 approve ooo_activate executes", s == 200 and d.get("executed") is True, str(d)[:300])
        else:
            check("v3 approve ooo_activate executes (no token)", False, "no preview token")

        # --- Scheduled draft send (v3 scheduler routes) ---
        s, d = alice.req("POST", "/api/v2/mail", {"to_email": "bob@example.com", "subject": "Sched draft", "body": "scheduled body", "save_draft": True})
        check("v3 draft for scheduling", s == 201 and d.get("draft") is True, str(d)[:200])
        sched_draft_id = d["item"]["id"]
        run_at = (_dt.now(_tz.utc) + _td(minutes=60)).strftime("%Y-%m-%d %H:%M:%S")
        s, d = alice.req("POST", "/api/v2/mail/%d/schedule" % sched_draft_id, {"run_at": run_at, "repeat": "once"})
        check("v3 schedule draft send 201", s == 201 and d.get("job_id"), str(d)[:200])
        job_id = d.get("job_id")
        s, d = alice.req("POST", "/api/v2/mail/%d/schedule" % sched_draft_id, {"run_at": "not-a-date"})
        check("v3 bad run_at -> 400", s == 400, str(s))
        s, d = bob.req("POST", "/api/v2/mail/%d/schedule" % sched_draft_id, {"run_at": run_at})
        check("v3 other-user schedule -> 403", s == 403, str(s))
        s, d = alice.req("GET", "/api/v2/mail/scheduled")
        check("v3 list scheduled jobs", s == 200 and any(j["id"] == job_id for j in d.get("items", [])), str(d)[:200])
        s, d = alice.req("DELETE", "/api/v2/mail/scheduled/%d" % job_id)
        check("v3 cancel scheduled job", s == 200, str(d)[:200])

        # --- Scheduler smoke test (in-process) ---
        sys.path.insert(0, TMP)
        import db as _v3db
        _conn = _v3db.get_conn()
        from modules._common import schedule_job as _v3sj
        import modules as _v3mods
        _run = (_dt.now(_tz.utc) + _td(seconds=2)).strftime("%Y-%m-%d %H:%M:%S")
        _jid = _v3sj(_conn, _alice_id, "mail_scheduled_send", {"mail_id": sched_draft_id}, _run, "once")
        _conn.commit()
        time.sleep(2.5)
        _res = _v3mods.execute_scheduled(_conn, {"id": _alice_id, "name": "Alice", "email": "alice@example.com"}, "mail_scheduled_send", {"mail_id": sched_draft_id})
        _conn.commit()
        check("v3 scheduler smoke: mail_scheduled_send runs", bool(_res) and _res.get("sent") is True, str(_res))
        _conn.close()
        s, d = bob.req("GET", "/api/v2/mail?folder=inbox&q=Sched%20draft")
        check("v3 scheduled mail arrived in bob inbox", s == 200 and len(d.get("items", [])) == 1, str(d)[:200])


        print("PASS %d/%d" % (PASSED, TOTAL))
        return 0 if PASSED == TOTAL else 1
    finally:
        proc.send_signal(signal.SIGTERM)
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    sys.exit(main())
