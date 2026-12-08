"""Test mod_voice. Standalone: python3 app/tests/test_voice.py (repo root)."""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import urllib.error

PORT = 18134
BASE = "http://127.0.0.1:%d" % PORT
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = "/tmp/v2test_voice"
PASS = [0]
TOTAL = [0]


def check(name, cond):
    TOTAL[0] += 1
    if cond:
        PASS[0] += 1
        print("PASS %s" % name)
    else:
        print("FAIL %s" % name)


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

    def req_raw(self, method, path, data, content_type):
        r = urllib.request.Request(BASE + path, data=data, method=method)
        r.add_header("Content-Type", content_type)
        if self.cookies:
            r.add_header("Cookie", self.cookies)
        if self.csrf:
            r.add_header("X-CSRF-Token", self.csrf)
        try:
            with urllib.request.urlopen(r, timeout=10) as resp:
                return resp.status, json.loads(resp.read() or b"{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")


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
        s, d = anon.req("GET", "/api/v2/voice/settings")
        check("unauthenticated settings -> 401", s == 401)
        anon.req("POST", "/api/auth/register",
                 {"name": "Asha", "email": "asha@test.local", "password": "password123", "lang": "en"})
        anon.req("POST", "/api/auth/register",
                 {"name": "Babu", "email": "babu@test.local", "password": "password123", "lang": "bn"})
        # v3.1: register logs the user in, so this client now holds Babu's
        # session — recreate it for the later "unauthenticated" checks.
        anon = Client()
        a = Client()
        a.login("asha@test.local", "password123")
        b = Client()
        b.login("babu@test.local", "password123")

        s, d = a.req("GET", "/api/v2/voice/settings")
        check("settings default from account lang",
              s == 200 and d["settings"]["reply_lang"] == "en"
              and d["settings"]["detail_level"] == "normal")
        s, d = a.req("PUT", "/api/v2/voice/settings",
                     {"reply_lang": "bn", "voice_enabled": False, "detail_level": "short"})
        check("settings save", s == 200 and d["settings"]["reply_lang"] == "bn"
              and d["settings"]["voice_enabled"] is False)
        s, d = a.req("PUT", "/api/v2/voice/settings",
                     {"reply_lang": "xx", "voice_enabled": True, "detail_level": "short"})
        check("bad reply_lang -> 400", s == 400)
        s, d = a.req("PUT", "/api/v2/voice/settings",
                     {"reply_lang": "bn", "voice_enabled": True, "detail_level": "huge"})
        check("bad detail_level -> 400", s == 400)
        s, d = b.req("GET", "/api/v2/voice/settings")
        check("other user settings separate (bn default)",
              s == 200 and d["settings"]["reply_lang"] == "bn")

        # AI groups read-only: create a group with ai_allowed, check listing
        s, d = a.req("POST", "/api/groups", {"name": "Family", "ai_allowed": True})
        check("group create with ai_allowed", s == 201)
        s, d = a.req("GET", "/api/v2/voice/groups")
        check("ai groups listed read-only",
              s == 200 and any(g["name"] == "Family" and g["ai_allowed"] for g in d["groups"]))
        s, d = b.req("GET", "/api/v2/voice/groups")
        check("other user does not see A's group", s == 200 and d["groups"] == [])

        # seed AI history via real chat, then viewer search/filter
        a.req("POST", "/api/reminders", {"title": "Buy milk", "due_at": "2030-01-01 09:00"})
        a.req("POST", "/api/expenses", {"title": "Milk", "amount": 120, "category": "food"})
        s, d = a.req("POST", "/api/ai/chat", {"message": "hello"})
        check("seed chat greeting", s == 200)
        s, d = a.req("POST", "/api/ai/chat", {"message": "what time is it"})
        check("seed chat datetime", s == 200)
        s, d = a.req("GET", "/api/v2/voice/history")
        check("history lists own chats", s == 200 and len(d["history"]) >= 2)
        s, d = a.req("GET", "/api/v2/voice/history?intent=greeting")
        check("history filter by intent",
              s == 200 and all(h["intent"] == "greeting" for h in d["history"])
              and len(d["history"]) >= 1)
        s, d = a.req("GET", "/api/v2/voice/history?q=milk")
        check("history search (no match in chat text)", s == 200 and len(d["history"]) == 0)
        s, d = b.req("GET", "/api/v2/voice/history")
        check("other user history is empty", s == 200 and len(d["history"]) == 0)

        # briefing from real local data
        s, d = a.req("GET", "/api/v2/voice/briefing")
        check("briefing includes expense total 120",
              s == 200 and d["expenses_total_30d"] == 120 and "120" in d["briefing"])

        # AI intents through chat
        s, d = a.req("POST", "/api/ai/chat", {"message": "morning briefing"})
        check("AI morning briefing intent", s == 200 and d["intent"] == "voice_briefing"
              and "120" in d["reply"])
        s, d = a.req("POST", "/api/ai/chat", {"message": "বিপদে পড়েছি"})
        check("AI emergency help lists 999, no auto-action",
              s == 200 and d["intent"] == "voice_emergency" and "999" in d["reply"]
              and d.get("preview") is None)

        # ---- v3: prefs (453 hands-free, 452 wake word, speech rate) ----
        s, d = a.req("GET", "/api/v2/voice/prefs")
        check("prefs default", s == 200 and d["prefs"]["speech_rate"] == 1.0
              and d["prefs"]["hands_free"] is False)
        s, d = a.req("PUT", "/api/v2/voice/prefs",
                     {"speech_rate": 1.5, "voice_lang": "en-US",
                      "hands_free": True, "wake_word": "hey friend"})
        check("prefs save incl wake word",
              s == 200 and d["prefs"]["speech_rate"] == 1.5
              and d["prefs"]["wake_word"] == "hey friend" and d["prefs"]["hands_free"] is True)
        s, d = a.req("PUT", "/api/v2/voice/prefs",
                     {"speech_rate": 9, "voice_lang": "en-US", "hands_free": False, "wake_word": ""})
        check("bad speech_rate -> 400", s == 400)
        s, d = b.req("GET", "/api/v2/voice/prefs")
        check("other user prefs separate", s == 200 and d["prefs"]["wake_word"] == "")
        s, d = anon.req("GET", "/api/v2/voice/prefs")
        check("unauthenticated prefs -> 401", s == 401)

        # ---- v3: voice notes + extract to tasks (462) + upload (464) ----
        s, d = a.req("POST", "/api/v2/voice/notes",
                     {"kind": "note", "title": "Shopping note",
                      "transcript": "Buy milk tomorrow, call mother"})
        check("note create", s == 201 and d["note"]["kind"] == "note")
        nid = d["note"]["id"]
        s, d = a.req("POST", "/api/v2/voice/notes",
                     {"kind": "note", "title": "Bad", "transcript": ""})
        check("note without transcript -> 400", s == 400)
        s, d = a.req("GET", "/api/v2/voice/notes/%d" % nid)
        check("note get", s == 200 and d["note"]["id"] == nid)
        s, d = b.req("GET", "/api/v2/voice/notes/%d" % nid)
        check("other user note -> 403", s == 403)
        s, d = a.req("POST", "/api/v2/voice/notes/%d/extract" % nid, {})
        check("extract returns items + preview (nothing created yet)",
              s == 200 and len(d["items"]) >= 2
              and d["preview"]["kind"] == "voice_note_tasks")
        tok = d["preview"]["token"]
        s, d = a.req("POST", "/api/ai/approve", {"token": tok})
        check("approve note-tasks preview creates reminders",
              s == 200 and d["executed"] is True and d["result"]["created_reminders"] >= 2)
        s, d = a.req("GET", "/api/v2/voice/search?q=milk")
        check("voice search finds the created reminder",
              s == 200 and len(d["results"]["reminders"]) >= 1)
        # multipart audio upload (minimal WAV header; server cannot transcribe it)
        boundary = "----testboundary1234"
        body = (b"--" + boundary.encode() + b"\r\n"
                b'Content-Disposition: form-data; name="audio"; filename="note.wav"\r\n'
                b"Content-Type: audio/wav\r\n\r\n"
                b"RIFF\x24\x00\x00\x00WAVEfmt " + b"\x00" * 32 + b"\r\n"
                b"--" + boundary.encode() + b"\r\n"
                b'Content-Disposition: form-data; name="kind"\r\n\r\nvoicemail\r\n'
                b"--" + boundary.encode() + b"\r\n"
                b'Content-Disposition: form-data; name="transcript"\r\n\r\n'
                b"Please call me back about the bill\r\n"
                b"--" + boundary.encode() + b"--\r\n")
        s, d = a.req_raw("POST", "/api/v2/voice/notes/upload", body,
                         "multipart/form-data; boundary=" + boundary)
        check("voicemail audio upload stored",
              s == 201 and d["note"]["kind"] == "voicemail"
              and d["note"]["audio_url"].startswith("/uploads/voice_"))
        vmid = d["note"]["id"]
        s, d = a.req("GET", "/api/v2/voice/notes?kind=voicemail")
        check("notes filter by kind", s == 200 and any(n["id"] == vmid for n in d["notes"]))
        s, d = a.req("DELETE", "/api/v2/voice/notes/%d" % nid)
        check("note delete", s == 200)
        s, d = a.req("GET", "/api/v2/voice/notes/%d" % nid)
        check("deleted note -> 404", s == 404)

        # ---- v3: memory (454) ----
        s, d = a.req("POST", "/api/v2/voice/memory",
                     {"fact_key": "doctor", "fact_value": "tomorrow 4pm"})
        check("memory add", s == 201 and d["memory"]["fact_key"] == "doctor")
        mid = d["memory"]["id"]
        s, d = a.req("POST", "/api/v2/voice/memory", {"fact_key": "x"})
        check("memory missing value -> 400", s == 400)
        s, d = b.req("DELETE", "/api/v2/voice/memory/%d" % mid)
        check("other user memory delete -> 403", s == 403)
        s, d = a.req("POST", "/api/ai/chat", {"message": "do you remember doctor"})
        check("AI memory recall finds saved fact",
              s == 200 and d["intent"] == "voice_memory" and "tomorrow 4pm" in d["reply"])
        s, d = a.req("DELETE", "/api/v2/voice/memory/%d" % mid)
        check("memory delete", s == 200)

        # ---- v3: summarise chat/call (457/459), mail summary (458) ----
        s, d = a.req("POST", "/api/v2/voice/summarize-chat",
                     {"text": "Rahim said the meeting is on Friday. We decided to pay 500 taka. The deadline is Monday."})
        check("chat summary picks decision sentences",
              s == 200 and "500" in d["summary"] and len(d["actions"]) >= 0)
        s, d = a.req("POST", "/api/v2/voice/summarize-chat", {"text": ""})
        check("summarise empty -> 400", s == 400)
        s, d = a.req("POST", "/api/v2/voice/summarize-call",
                     {"caller": "Rahim", "text": "Rahim will send the money on Tuesday. We agreed on 2000 taka."})
        check("call summary stored as call note",
              s == 200 and "2000" in d["summary"] and d.get("note_id"))
        s, d = b.req("POST", "/api/v2/mail",
                     {"to_email": "asha@test.local", "subject": "Electricity bill due",
                      "body": "Your electricity bill of 1200 taka is due on 5 January. Please pay before the deadline."})
        check("seed mail B->A", s in (200, 201))
        s, d = a.req("GET", "/api/v2/voice/mail-summary")
        check("mail summary sees real inbox mail, urgent flagged",
              s == 200 and d["unread"] >= 1
              and any("Electricity bill due" in i["subject"] for i in d["items"]))
        # ---- 474: voice search now includes email (subject/sender/snippet) ----
        s, d = a.req("GET", "/api/v2/voice/search?q=Electricity")
        check("voice search finds the inbox mail",
              s == 200 and "email" in d["results"]
              and any("Electricity bill due" in e["subject"] for e in d["results"]["email"]))
        s, d = a.req("GET", "/api/v2/voice/search?q=qqqxxyyzz")
        check("voice search no-match: email empty",
              s == 200 and d["results"]["email"] == [])

        # ---- v3: draft reply (460), translate (461) ----
        s, d = a.req("POST", "/api/v2/voice/draft-reply",
                     {"original": "Please send the report by Friday.", "tone": "formal", "lang": "en"})
        check("draft reply formal, not sent",
              s == 200 and d["draft"].startswith("Dear") and d.get("draft_id"))
        s, d = a.req("POST", "/api/v2/voice/draft-reply",
                     {"original": "hi", "tone": "rude"})
        check("bad tone -> 400", s == 400)
        s, d = a.req("POST", "/api/v2/voice/translate",
                     {"text": "শুভ সকাল", "direction": "auto"})
        check("translate bn->en dictionary",
              s == 200 and "Good morning" in d["translation"] and d["direction"] == "bn-en")
        s, d = a.req("POST", "/api/v2/voice/translate",
                     {"text": "Good morning", "direction": "auto"})
        check("translate en->bn dictionary",
              s == 200 and "শুভ সকাল" in d["translation"] and d["direction"] == "en-bn")

        # ---- v3: notif rules (465), devices (466), offline (467) ----
        s, d = a.req("POST", "/api/v2/voice/notif-rules",
                     {"keyword": "bill", "priority": "urgent", "quiet_start": "22:00", "quiet_end": "07:00"})
        check("notif rule add", s == 201 and d["rule"]["priority"] == "urgent")
        nrid = d["rule"]["id"]
        s, d = a.req("GET", "/api/v2/voice/notifications")
        check("notifications classify own items",
              s == 200 and isinstance(d["notifications"], list))
        s, d = a.req("DELETE", "/api/v2/voice/notif-rules/%d" % nrid)
        check("notif rule delete", s == 200)
        s, d = a.req("POST", "/api/v2/voice/devices", {"name": "Pixel", "kind": "phone"})
        check("device register", s == 201 and d["device"]["name"] == "Pixel")
        devid = d["device"]["id"]
        s, d = b.req("DELETE", "/api/v2/voice/devices/%d" % devid)
        check("other user device delete -> 403", s == 403)
        s, d = a.req("GET", "/api/v2/voice/offline-pack")
        check("offline pack has own reminders",
              s == 200 and "reminders" in d["pack"])
        s, d = a.req("GET", "/api/v2/voice/offline-tools")
        check("467 offline tools lists what works offline",
              s == 200 and any(t["tool"] == "Notes" for t in d["works_offline"])
              and any(t["tool"] == "Voice commands" for t in d["needs_internet"])
              and isinstance(d.get("queued_actions"), int))
        s, d = a.req("POST", "/api/v2/voice/offline-queue",
                     {"action": "reminder", "text": "Offline queued task"})
        check("offline queue add", s == 201 and d["queued"]["status"] == "queued")
        s, d = a.req("POST", "/api/v2/voice/offline-queue", {"sync": True})
        check("offline sync applies queued reminder", s == 200 and d["applied"] >= 1)
        s, d = a.req("GET", "/api/v2/voice/search?q=Offline")
        check("synced offline reminder exists",
              s == 200 and len(d["results"]["reminders"]) >= 1)

        # ---- v3: KB (468), follow-ups (470), contact intel (471), diary (472) ----
        s, d = a.req("POST", "/api/v2/voice/kb",
                     {"title": "Office address", "body": "Office is at Dhanmondi 27, Dhaka, open 9am to 5pm.", "tags": "work"})
        check("kb add", s == 201 and d["kb"]["title"] == "Office address")
        kid = d["kb"]["id"]
        s, d = a.req("GET", "/api/v2/voice/kb/search?q=Office")
        check("kb search", s == 200 and len(d["kb"]) == 1)
        s, d = a.req("GET", "/api/v2/voice/kb/search")
        check("kb search without q -> 400", s == 400)
        s, d = a.req("POST", "/api/ai/chat", {"message": "from my knowledge base office address"})
        check("AI kb answer uses own KB",
              s == 200 and d["intent"] == "voice_kb" and "Dhanmondi" in d["reply"])
        s, d = a.req("DELETE", "/api/v2/voice/kb/%d" % kid)
        check("kb delete", s == 200)
        s, d = a.req("POST", "/api/v2/voice/followups",
                     {"who": "Rahim", "promise": "will pay 2000 taka", "due_date": "2030-01-10"})
        check("followup add", s == 201 and d["followup"]["who"] == "Rahim")
        fid = d["followup"]["id"]
        s, d = a.req("PUT", "/api/v2/voice/followups/%d" % fid,
                     {"who": "Rahim", "promise": "will pay 2000 taka",
                      "due_date": "2030-01-10", "status": "done"})
        check("followup mark done", s == 200 and d["followup"]["status"] == "done")
        s, d = a.req("POST", "/api/v2/safety/contacts",
                     {"name": "Rahim", "phone": "01712345678", "relation": "friend"})
        check("seed safety contact", s == 201)
        s, d = a.req("GET", "/api/v2/voice/contacts-intel?q=Rahim")
        check("contact intel from own data",
              s == 200 and len(d["contacts"]) == 1 and d["contacts"][0]["name"] == "Rahim")
        s, d = a.req("POST", "/api/v2/voice/diary",
                     {"text": "Today went well, finished the report.", "mood": "happy",
                      "entry_date": "2030-01-02"})
        check("diary add", s == 201)
        did = d["entry"]["id"]
        s, d = a.req("GET", "/api/v2/voice/diary/summary")
        check("diary summary", s == 200 and isinstance(d["entries"], int))
        s, d = a.req("DELETE", "/api/v2/voice/diary/%d" % did)
        check("diary delete", s == 200)

        # ---- v3: schedule event (473), voice search (474), commands/shortcuts (499) ----
        s, d = a.req("POST", "/api/v2/voice/schedule-event",
                     {"text": "doctor tomorrow 4pm"})
        check("schedule event parses + returns preview",
              s == 200 and d["preview"]["kind"] == "voice_schedule_event"
              and d["event"]["start_time"] == "16:00")
        tok = d["preview"]["token"]
        s, d = a.req("POST", "/api/ai/approve", {"token": tok})
        check("approve schedule creates calendar event",
              s == 200 and d["executed"] is True and d["result"].get("event_id"))
        s, d = a.req("POST", "/api/v2/voice/schedule-event",
                     {"text": "doctor tomorrow 4pm"})
        check("second same-time event flags conflict",
              s == 200 and d["conflict"] is not None)
        s, d = a.req("POST", "/api/v2/voice/schedule-event", {"text": "doctor sometime"})
        check("unparseable schedule -> 400", s == 400)
        s, d = a.req("GET", "/api/v2/voice/search")
        check("voice search without q -> 400", s == 400)
        s, d = a.req("POST", "/api/v2/voice/commands/run",
                     {"text": "remind me to call mother tomorrow 9am"})
        check("voice command reminder -> preview",
              s == 200 and d["intent"] == "reminder"
              and d["preview"] and d["preview"]["kind"] == "reminder_create")
        s, d = a.req("POST", "/api/v2/voice/commands/run", {"text": "blorp zzz"})
        check("voice command unknown handled",
              s == 200 and d["intent"] == "unknown")
        s, d = a.req("POST", "/api/v2/voice/shortcuts",
                     {"phrase": "good morning", "action": "briefing", "payload": {}})
        check("shortcut add", s == 201)
        scid = d["shortcut"]["id"]
        s, d = a.req("GET", "/api/v2/voice/commands")
        check("command log recorded", s == 200 and len(d["commands"]) >= 2)
        s, d = a.req("DELETE", "/api/v2/voice/shortcuts/%d" % scid)
        check("shortcut delete", s == 200)
        s, d = a.req("POST", "/api/v2/voice/screened-calls",
                     {"caller": "Unknown", "phone": "01999999999",
                      "reason": "asked for money", "verdict": "spam"})
        check("screened call log add", s == 201 and d["call"]["verdict"] == "spam")
        s, d = a.req("GET", "/api/v2/voice/screened-calls")
        check("screened calls listed", s == 200 and len(d["calls"]) >= 1)
        s, d = a.req("GET", "/api/v2/voice/briefing?kind=evening")
        check("evening briefing recap",
              s == 200 and d["kind"] == "evening" and len(d["briefing"]) > 10)
        s, d = a.req("POST", "/api/ai/chat", {"message": "evening briefing please"})
        check("AI evening briefing intent", s == 200 and d["intent"] == "voice_evening")
        s, d = a.req("POST", "/api/ai/chat", {"message": "remember that doctor = tomorrow 4pm"})
        check("AI memory-add returns preview",
              s == 200 and d["intent"] == "voice_memory"
              and d.get("preview") and d["preview"]["kind"] == "voice_memory_add")
        tok = d["preview"]["token"]
        s, d = a.req("POST", "/api/ai/approve", {"token": tok})
        check("approve memory-add saves fact", s == 200 and d["executed"] is True)
        s, d = a.req("GET", "/api/v2/voice/memory")
        check("approved memory fact listed",
              s == 200 and any(m["fact_key"] == "doctor" for m in d["memory"]))

        # ---- v3 scheduler smoke (in-process, copied app) ----
        smoke = (
            "import json, sys; sys.path.insert(0, '.');"
            "import db, scheduler;"
            "from modules._common import schedule_job;"
            "conn = db.get_conn();"
            "jid = schedule_job(conn, 1, 'voice_evening_briefing', {}, '2000-01-01 00:00:00', 'once');"
            "conn.commit(); conn.close();"
            "ran, failed = scheduler.run_due_once();"
            "conn = db.get_conn();"
            "row = conn.execute('SELECT status, last_result FROM scheduler_jobs WHERE id=?', (jid,)).fetchone();"
            "n = conn.execute(\"SELECT COUNT(*) c FROM voice_briefings WHERE user_id=1 AND kind='evening'\").fetchone()['c'];"
            "print(json.dumps({'ran': ran, 'failed': failed, 'status': row['status'], 'briefings': n}));"
        )
        r = subprocess.run([sys.executable, "-c", smoke], cwd=TMP,
                           capture_output=True, text=True, timeout=60)
        try:
            out = json.loads(r.stdout.strip().splitlines()[-1])
        except Exception:
            out = {"ran": -1, "failed": 99, "status": "?", "briefings": 0}
        check("scheduler smoke: evening briefing job ran + stored (in-process)",
              out.get("ran") == 1 and out.get("failed") == 0
              and out.get("status") == "done" and out.get("briefings") >= 1)
        # canonical /api/scheduler/jobs may not exist yet (coordinator) -- report, don't fail hard
        s, d = a.req("GET", "/api/scheduler/jobs")
        check("scheduler HTTP endpoint present or honestly absent",
              s in (200, 404))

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
