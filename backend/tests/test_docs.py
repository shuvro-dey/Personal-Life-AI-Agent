"""Standalone tests for the docs v2 module (Category 10).

Copies app/ to /tmp/v2test_docs, fresh DB, starts the server on
PORT=18702, registers two users, exercises every docs route plus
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
import zlib
from datetime import datetime

APP = os.path.expanduser("~/workspace/goals/personal-life-ai-assistant-social-media-app/app")
TMP = "/tmp/v2test_docs"
PORT = 18702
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


def make_text_pdf():
    """Minimal text PDF with one FlateDecode stream."""
    text = ("Hello world. This is a test document about Dhaka city. "
            "Dhaka is the capital of Bangladesh. The city has many people. "
            "This document is used to test PDF summarisation. "
            "Bangladesh has a rich history and culture. "
            "The test checks that text extraction works correctly.")
    stream = b"BT /F1 12 Tf 50 700 Td (" + text.encode() + b") Tj ET"
    comp = zlib.compress(stream)
    objs = []
    objs.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
    objs.append(b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n")
    objs.append(b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 600 800] "
                b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n")
    objs.append(b"4 0 obj\n<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(comp)
                + comp + b"\nendstream\nendobj\n")
    objs.append(b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n")
    out = b"%PDF-1.4\n"
    offsets = []
    for o in objs:
        offsets.append(len(out))
        out += o
    xref = len(out)
    out += b"xref\n0 6\n0000000000 65535 f \n"
    for off in offsets:
        out += b"%010d 00000 n \n" % off
    out += b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF" % xref
    return out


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

        s, d = alice.register("Alice", "alice@example.com")
        check("register alice 201", s == 201, str(s))
        s, d = bob.register("Bob", "bob@example.com")
        check("register bob 201", s == 201, str(s))
        s, d = alice.login("alice@example.com")
        check("login alice 200 + csrf", s == 200 and bool(alice.csrf), str(s))
        s, d = bob.login("bob@example.com")
        check("login bob 200 + csrf", s == 200 and bool(bob.csrf), str(s))
        s, d = alice.req("GET", "/api/v2")
        check("manifest lists docs", s == 200 and any(
            m.get("slug") == "docs" for m in d.get("modules", [])), str(d)[:200])
        s, d = anon.req("GET", "/api/v2/docs/notes", csrf=False)
        check("unauthenticated notes -> 401", s == 401, str(s))

        # --- notes ---
        note_body = ("Meeting notes. We decided to launch the project in December. "
                     "TODO: prepare the budget sheet by Friday. "
                     "- Action: Rahim will send the design files. "
                     "The budget is important for the launch.")
        s, d = alice.req("POST", "/api/v2/docs/notes", {
            "title": "Meeting notes", "body": note_body, "tags": "work, meeting"})
        check("create note 201", s == 201 and d["item"]["title"] == "Meeting notes", str(d)[:200])
        nid = d["item"]["id"]
        s, d = alice.req("GET", "/api/v2/docs/notes/%d" % nid)
        check("get note", s == 200, str(d)[:200])
        s, d = bob.req("GET", "/api/v2/docs/notes/%d" % nid)
        check("other-user note -> 403", s == 403, str(s))
        s, d = alice.req("PUT", "/api/v2/docs/notes/%d" % nid, {"title": "Meeting notes v2"})
        check("update note", s == 200 and d["item"]["title"] == "Meeting notes v2", str(d)[:200])
        s, d = alice.req("POST", "/api/v2/docs/notes/%d/summarise" % nid, {"sentences": 2})
        check("summarise note (extractive)", s == 200 and d.get("summary")
              and "December" in d["summary"], str(d)[:300])
        s, d = alice.req("POST", "/api/v2/docs/notes/%d/actions" % nid, {})
        check("action items extracted", s == 200 and len(d.get("action_items", [])) >= 2,
              str(d)[:300])
        # --- 228 regression: Bengali danda must terminate action items ---
        s, d = alice.req("POST", "/api/v2/docs/notes", {
            "title": "বাংলা মিটিং", "body": "TODO: রহিম শুক্রবারের মধ্যে বাজেট শিট পাঠাবে। "
            "- Action: নুসরাত ডিজাইনের ফাইল পাঠাবে। করণীয়: করিম সোমবার রিপোর্ট দেবে।"})
        bn_nid = d["item"]["id"] if s == 201 else 0
        s, d = alice.req("POST", "/api/v2/docs/notes/%d/actions" % bn_nid, {})
        check("228 Bengali actions split at danda (3 items, no run-on)",
              s == 200 and len(d.get("action_items", [])) == 3
              and all("করণীয়" not in a and "Action" not in a for a in d["action_items"]),
              str(d)[:400])
        s, d = alice.req("DELETE", "/api/v2/docs/notes/%d" % bn_nid)
        check("delete Bengali note", s == 200, str(s))
        s, d = alice.req("GET", "/api/v2/docs/search?q=budget")
        check("search finds note", s == 200 and len(d.get("notes", [])) == 1, str(d)[:300])
        s, d = alice.req("POST", "/api/v2/docs/notes", {"title": "", "body": "x"})
        check("empty note title -> 400", s == 400, str(s))
        s, d = alice.req("GET", "/api/v2/docs/notes/999999")
        check("missing note -> 404", s == 404, str(s))

        # --- generic summarise / translate ---
        s, d = alice.req("POST", "/api/v2/docs/summarise", {
            "text": "Cats are small animals. Cats sleep a lot. Dogs are loyal animals. "
                    "Dogs bark at strangers. Cats and dogs are popular pets.", "sentences": 2})
        check("summarise text", s == 200 and d.get("summary"), str(d)[:300])
        s, d = alice.req("POST", "/api/v2/docs/translate", {"text": "আমি ভালো আছি"})
        check("translate draft BN->EN", s == 200 and "draft" in d and d.get("from_lang") == "bn",
              str(d)[:300])
        s, d = alice.req("POST", "/api/v2/docs/translate", {"text": ""})
        check("empty translate -> 400", s == 400, str(s))

        # --- 241 contract review highlights ---
        contract = ("This tuition agreement is between Shuvro and Karim Uddin. "
                    "The monthly payment is 5000 taka and must be paid by the 5th of each month. "
                    "The agreement lasts for six months from 1 January 2027 to 30 June 2027. "
                    "If payment is late by more than seven days, a penalty of 500 taka applies. "
                    "Either party may cancel the agreement with fifteen days written notice. "
                    "Both parties agree to keep the student's personal information confidential. "
                    "The fee may change at any time at the sole discretion of the tutor without notice.")
        s, d = alice.req("POST", "/api/v2/docs/contract-review", {"text": contract})
        kinds = {h["kind"] for h in d.get("highlights", [])} if s == 200 else set()
        warns = [w["phrase"] for w in d.get("warnings", [])] if s == 200 else []
        check("241 contract highlights all clause kinds",
              s == 200 and {"money", "term", "penalty", "cancellation", "confidentiality"} <= kinds,
              str(d)[:400])
        check("241 contract warnings flag vague one-sided phrasing",
              s == 200 and "sole discretion" in warns and "without notice" in warns
              and d.get("summary") and "not legal advice" in d.get("note_en", ""), str(d)[:400])
        s, d = alice.req("POST", "/api/v2/docs/contract-review", {"text": ""})
        check("241 contract empty text -> 400", s == 400, str(s))

        # --- documents ---
        s, d = alice.req("POST", "/api/v2/docs/documents", {
            "doc_type": "cv", "title": "My CV",
            "fields": {"name": "Alice Example", "title": "Teacher",
                       "email": "alice@example.com", "education": "BSc, Dhaka University",
                       "experience": "3 years teaching", "skills": "English, Maths"}})
        check("create CV draft 201", s == 201 and "Alice Example" in d["item"]["body"]
              and "BSc" in d["item"]["body"], str(d)[:400])
        did = d["item"]["id"]
        s, d = alice.req("POST", "/api/v2/docs/documents", {
            "doc_type": "invoice", "title": "Invoice 1",
            "fields": {"client": "Acme Ltd", "date": "2026-12-01", "payment": "bKash 01XXXXXXXXX",
                       "items": [{"desc": "Tuition", "amount": 5000}, {"desc": "Notes", "amount": 500}]}})
        check("create invoice draft with total", s == 201 and "5,500" in d["item"]["body"],
              str(d)[:400])
        inv_id = d["item"]["id"]
        s, d = alice.req("GET", "/api/v2/docs/documents/%d" % did)
        check("get document", s == 200, str(d)[:200])
        s, d = bob.req("GET", "/api/v2/docs/documents/%d" % did)
        check("other-user document -> 403", s == 403, str(s))
        s, d = alice.req("PUT", "/api/v2/docs/documents/%d" % did,
                         {"fields": {"name": "Alice Renamed", "title": "Teacher"}})
        check("update document re-renders", s == 200 and "Alice Renamed" in d["item"]["body"],
              str(d)[:300])
        s, d = alice.req("GET", "/api/v2/docs/documents/%d/download?format=text" % did)
        check("download document as text", s == 200 and "Alice Renamed" in d.get("content", ""),
              str(d)[:300])
        s, d = alice.req("GET", "/api/v2/docs/documents/%d/download?format=html" % did)
        check("download document as html", s == 200 and "<html" in d.get("content", ""),
              str(d)[:200])
        s, d = alice.req("POST", "/api/v2/docs/documents", {
            "doc_type": "spreadsheet", "title": "x", "fields": {}})
        check("bad doc_type -> 400", s == 400, str(s))
        s, d = alice.req("DELETE", "/api/v2/docs/documents/%d" % inv_id)
        check("delete document", s == 200 and d.get("deleted") is True, str(d)[:200])

        # --- 226: email draft tone variants (same fields, different tone) ---
        _fields = {"to": "Rahim", "subject": "Leave request",
                   "body": "I need leave on Monday.", "name": "Alice Example"}
        _bodies = {}
        for _tone in ("formal", "friendly", "short"):
            _f = dict(_fields); _f["tone"] = _tone
            s, d = alice.req("POST", "/api/v2/docs/documents", {
                "doc_type": "email_draft", "title": "Draft " + _tone, "fields": _f})
            check("226 email draft %s created" % _tone, s == 201, str(d)[:200])
            _bodies[_tone] = d.get("item", {}).get("body", "")
        check("226 three tones give three different bodies",
              len({_bodies["formal"], _bodies["friendly"], _bodies["short"]}) == 3,
              str(_bodies))
        check("226 formal markers", "I am writing regarding" in _bodies["formal"]
              and "Respectfully" in _bodies["formal"], _bodies["formal"])
        check("226 body kept verbatim in every tone",
              all("I need leave on Monday." in b for b in _bodies.values()), str(_bodies))
        s, d = alice.req("POST", "/api/v2/docs/documents", {
            "doc_type": "email_draft", "title": "Draft default", "fields": _fields})
        check("226 no tone defaults to friendly", s == 201
              and "Best regards" in d.get("item", {}).get("body", ""), str(d)[:200])

        # --- 245 e-signature draft ---
        s, d = alice.req("POST", "/api/v2/docs/signatures", {
            "title": "Tuition agreement", "doc_id": did, "signer_name": "Mr Karim",
            "signer_role": "Parent", "page_no": 2, "position": "bottom right"})
        check("245 signature draft create", s == 201 and d["item"]["status"] == "draft"
              and d["item"]["page_no"] == 2, str(d)[:300])
        _sig = d["item"]["id"] if s == 201 else 0
        s, d = alice.req("POST", "/api/v2/docs/signatures", {"title": "No signer"})
        check("245 signature missing signer 400", s == 400, str(s))
        s, d = alice.req("POST", "/api/v2/docs/signatures", {
            "title": "Bad doc", "signer_name": "X", "doc_id": 99999})
        check("245 signature unknown doc 404", s == 404, str(s))
        s, d = alice.req("PUT", "/api/v2/docs/signatures/%d" % _sig, {"status": "signed"})
        check("245 cannot sign without signature", s == 400, str(s))
        s, d = alice.req("POST", "/api/v2/docs/signatures/%d/sign" % _sig, {
            "signature_data": "data:image/png;base64,iVBORw0KGgo="})
        check("245 capture signature marks signed", s == 200
              and d["item"]["status"] == "signed" and d["item"]["has_signature"] is True
              and d["item"]["signed_at"], str(d)[:300])
        s, d = bob.req("GET", "/api/v2/docs/signatures/%d" % _sig)
        check("245 other user signature 403", s == 403, str(s))
        s, d = alice.req("GET", "/api/v2/docs/signatures?status=signed")
        check("245 signature list filtered", s == 200 and len(d["items"]) == 1, str(d)[:200])
        s, d = alice.req("DELETE", "/api/v2/docs/signatures/%d" % _sig)
        check("245 signature delete", s == 200 and d.get("deleted") is True, str(d)[:200])

        # --- vault ---
        txt_b64 = base64.b64encode(b"Hello vault file.\nSecond line.\n").decode()
        s, d = alice.req("POST", "/api/v2/docs/vault/upload", {
            "filename": "hello.txt", "data_b64": txt_b64, "folder": "notes", "tags": "test"})
        check("vault upload txt 201", s == 201 and d["item"]["stored_url"].startswith("/uploads/"),
              str(d)[:300])
        vid = d["item"]["id"]
        s, d = alice.req("GET", "/api/v2/docs/vault")
        check("vault list", s == 200 and len(d.get("items", [])) == 1, str(d)[:200])
        s, d = alice.req("GET", "/api/v2/docs/vault?q=hello")
        check("vault search", s == 200 and len(d.get("items", [])) == 1, str(d)[:200])
        s, d = alice.req("GET", "/api/v2/docs/vault/%d/download" % vid)
        check("vault download url", s == 200 and d.get("url", "").startswith("/uploads/"), str(d)[:200])
        s, d = bob.req("DELETE", "/api/v2/docs/vault/%d" % vid)
        check("other-user vault delete -> 403", s == 403, str(s))
        s, d = alice.req("POST", "/api/v2/docs/vault/upload", {
            "filename": "evil.exe", "data_b64": base64.b64encode(b"MZ" + b"\x00" * 10).decode()})
        check("vault bad file type -> 400", s == 400, str(s))
        s, d = alice.req("POST", "/api/v2/docs/vault/export", {})
        check("vault export zip", s == 200 and d.get("url", "").endswith(".zip") and d.get("count") == 1,
              str(d)[:300])
        s, d = alice.req("DELETE", "/api/v2/docs/vault/%d" % vid)
        check("vault delete", s == 200 and d.get("deleted") is True, str(d)[:200])
        s, d = alice.req("POST", "/api/v2/docs/vault/export", {})
        check("vault export empty -> 400", s == 400, str(s))

        # --- PDF summarise ---
        pdf = make_text_pdf()
        s, d = alice.req("POST", "/api/v2/docs/pdf/summarise", {
            "filename": "test.pdf", "data_b64": base64.b64encode(pdf).decode(), "sentences": 2})
        check("pdf summarise extracts text", s == 200 and d.get("summary")
              and "Dhaka" in d.get("summary", ""), str(d)[:400])
        s, d = alice.req("POST", "/api/v2/docs/pdf/summarise", {
            "filename": "not.pdf", "data_b64": base64.b64encode(b"not a pdf at all").decode()})
        check("non-PDF -> 400", s == 400, str(s))

        # --- goals / habits ---
        s, d = alice.req("POST", "/api/v2/docs/goals", {
            "title": "Read books", "target_value": 12, "unit": "books"})
        check("create goal 201", s == 201, str(d)[:200])
        gid = d["item"]["id"]
        s, d = alice.req("POST", "/api/v2/docs/goals/%d/progress" % gid, {"progress_value": 3})
        check("goal progress", s == 200 and d["item"]["progress_value"] == 3, str(d)[:200])
        s, d = alice.req("POST", "/api/v2/docs/goals/%d/progress" % gid, {"progress_value": 99})
        check("progress over target -> 400", s == 400, str(s))
        s, d = alice.req("POST", "/api/v2/docs/habits", {"title": "Morning walk"})
        check("create habit 201", s == 201, str(d)[:200])
        hid = d["item"]["id"]
        s, d = alice.req("POST", "/api/v2/docs/habits/%d/checkin" % hid, {})
        check("habit checkin", s == 200, str(d)[:200])
        s, d = alice.req("GET", "/api/v2/docs/habits")
        check("habit checked_today", s == 200 and d["items"][0].get("checked_today") is True,
              str(d)[:300])

        # --- accounts (no passwords) ---
        s, d = alice.req("POST", "/api/v2/docs/accounts", {
            "service": "Gmail", "username": "alice@example.com", "hint": "personal mail"})
        check("create account entry 201", s == 201, str(d)[:200])
        aid = d["item"]["id"]
        check("account entry stores no password field", "password" not in d["item"],
              str(d["item"]))
        s, d = alice.req("POST", "/api/v2/docs/accounts", {
            "service": "X", "username": "u", "password": "secret123"})
        check("password in account entry -> 400", s == 400, str(s))
        s, d = alice.req("DELETE", "/api/v2/docs/accounts/%d" % aid)
        check("delete account entry", s == 200, str(d)[:200])

        # --- leave / focus / briefing ---
        s, d = alice.req("POST", "/api/v2/docs/leave", {
            "leave_type": "casual", "days": 2, "start_date": "2026-12-10",
            "end_date": "2026-12-11", "reason": "family event"})
        check("create leave 201", s == 201, str(d)[:200])
        lid = d["item"]["id"]
        s, d = alice.req("POST", "/api/v2/docs/leave", {
            "leave_type": "casual", "days": 1, "start_date": "2026-13-40"})
        check("bad leave date -> 400", s == 400, str(s))
        s, d = alice.req("POST", "/api/v2/docs/focus", {"task": "Study", "minutes": 25, "kind": "focus"})
        check("log focus session 201", s == 201, str(d)[:200])
        s, d = alice.req("GET", "/api/v2/docs/briefing")
        check("briefing has own-data counts",
              s == 200 and d.get("notes_total") == 1 and d.get("focus_minutes_today") == 25,
              str(d)[:300])
        s, d = alice.req("DELETE", "/api/v2/docs/leave/%d" % lid)
        check("delete leave", s == 200, str(d)[:200])

        # --- CSRF + AI intents ---
        s, d = alice.req("POST", "/api/v2/docs/notes", {"title": "x", "body": "y"}, csrf=False)
        check("missing CSRF -> 403", s == 403, str(s))
        s, d = alice.req("POST", "/api/ai/chat", {"message": "make a CV draft"})
        check("AI doc_create returns docs_document_create preview",
              s == 200 and (d.get("preview") or {}).get("kind") == "docs_document_create",
              str(d)[:300])
        token = (d.get("preview") or {}).get("token")
        if token:
            s, d = alice.req("POST", "/api/ai/approve", {"token": token})
            check("approve docs_document_create executes",
                  s == 200 and d.get("executed") is True, str(d)[:300])
            s, d = alice.req("GET", "/api/v2/docs/documents?doc_type=cv")
            check("approved CV draft exists", s == 200 and len(d.get("items", [])) >= 2,
                  str(d)[:300])
        else:
            check("approve docs_document_create executes (no token)", False, "no preview token")

        # --- v3: meetings (227) ---
        anon = Client()
        s, d = anon.req("GET", "/api/v2/docs/meetings")
        check("v3 unauth meetings -> 401", s == 401, str(s))
        s, d = alice.req("POST", "/api/v2/docs/meetings", {
            "title": "Team sync", "meeting_date": "2027-01-10",
            "start_time": "10:00", "end_time": "10:30", "guests": "Karim",
            "agenda": "Weekly plan"})
        check("v3 create meeting 201 (draft, no invite sent)", s == 201 and d["item"]["status"] == "draft", str(d)[:200])
        mid = d["item"]["id"]
        s, d = alice.req("POST", "/api/v2/docs/meetings", {
            "title": "Overlap", "meeting_date": "2027-01-10",
            "start_time": "10:15", "end_time": "11:00"})
        check("v3 overlapping meeting reports conflict", s == 201 and len(d.get("conflicts", [])) >= 1, str(d)[:200])
        mid2 = d["item"]["id"]
        s, d = alice.req("POST", "/api/v2/docs/meetings", {
            "title": "Bad", "meeting_date": "2027-01-10",
            "start_time": "11:00", "end_time": "10:00"})
        check("v3 end before start -> 400", s == 400, str(s))
        s, d = alice.req("GET", "/api/v2/docs/meetings/free-slots?date=2027-01-10&minutes=30")
        check("v3 free slots exclude busy 10:00/10:30, include 11:00",
              s == 200 and all(x["start"] not in ("10:00", "10:30") for x in d["free_slots"])
              and any(x["start"] == "11:00" for x in d["free_slots"]), str(d)[:200])
        s, d = alice.req("GET", "/api/v2/docs/meetings/%d" % mid)
        check("v3 get meeting", s == 200 and d["item"]["title"] == "Team sync", str(d)[:200])
        s, d = bob.req("GET", "/api/v2/docs/meetings/%d" % mid)
        check("v3 other user get meeting -> 403", s == 403, str(s))
        s, d = alice.req("PUT", "/api/v2/docs/meetings/%d" % mid, {"status": "confirmed"})
        check("v3 update meeting", s == 200 and d["item"]["status"] == "confirmed", str(d)[:200])
        s, d = alice.req("DELETE", "/api/v2/docs/meetings/%d" % mid2)
        check("v3 delete overlapping meeting", s == 200, str(s))

        # --- v3: priorities (229) ---
        s, d = alice.req("POST", "/api/v2/docs/priorities", {
            "title": "Urgent report", "category": "work", "importance": 5,
            "urgency": 5, "due_date": "2027-01-05",
            "subtasks": ["Draft", "Review"]})
        check("v3 create priority 201", s == 201 and d["item"]["score"] >= 20, str(d)[:200])
        pid = d["item"]["id"]
        s, d = alice.req("POST", "/api/v2/docs/priorities", {
            "title": "Low", "importance": 1, "urgency": 1, "due_date": "2027-02-01"})
        check("v3 create low priority", s == 201, str(d)[:200])
        pid2 = d["item"]["id"]
        s, d = alice.req("POST", "/api/v2/docs/priorities", {"title": "Bad", "importance": 9})
        check("v3 importance 9 -> 400", s == 400, str(s))
        s, d = alice.req("POST", "/api/v2/docs/priorities/plan", {})
        check("v3 plan orders urgent first",
              s == 200 and d["plan"][0]["title"] == "Urgent report" and len(d["today_top3"]) >= 1, str(d)[:200])
        from datetime import timedelta as _td
        _tomorrow = (datetime.now() + _td(days=1)).strftime("%Y-%m-%d")
        s, d = alice.req("POST", "/api/v2/docs/priorities/%d/rollover" % pid2, {})
        check("v3 rollover moves task to tomorrow", s == 200 and d["item"]["due_date"] == _tomorrow, str(d)[:200])
        s, d = bob.req("PUT", "/api/v2/docs/priorities/%d" % pid, {"title": "Hijack"})
        check("v3 other user update priority -> 403", s == 403, str(s))
        s, d = alice.req("DELETE", "/api/v2/docs/priorities/%d" % pid)
        check("v3 delete priority", s == 200, str(s))
        s, d = alice.req("DELETE", "/api/v2/docs/priorities/%d" % pid2)
        check("v3 delete priority 2", s == 200, str(s))

        # --- v3: spreadsheets (232) ---
        s, d = alice.req("POST", "/api/v2/docs/sheets", {"name": "January expenses", "kind": "expense"})
        check("v3 create sheet 201", s == 201, str(d)[:200])
        shid = d["item"]["id"]
        for amt in (100, 100, 10000):
            s, d = alice.req("POST", "/api/v2/docs/sheets/%d/rows" % shid,
                             {"label": "item", "amount": amt, "category": "food", "source": "bkash"})
            check("v3 add sheet row %s" % amt, s == 201, str(d)[:200])
        s, d = alice.req("POST", "/api/v2/docs/sheets/%d/rows" % shid, {"amount": 5})
        check("v3 row without label -> 400", s == 400, str(s))
        s, d = alice.req("GET", "/api/v2/docs/sheets/%d/summary" % shid)
        check("v3 sheet summary totals + outlier flagged",
              s == 200 and d["total"] == 10200 and len(d["outlier_rows"]) == 1
              and d["by_category"].get("food") == 10200, str(d)[:300])
        s, d = alice.req("GET", "/api/v2/docs/sheets/%d/export" % shid)
        check("v3 sheet CSV export", s == 200 and "date,category,label" in d["content"]
              and "10000" in d["content"], str(d)[:200])
        s, d = bob.req("GET", "/api/v2/docs/sheets/%d/summary" % shid)
        check("v3 other user sheet summary -> 403", s == 403, str(s))
        s, d = alice.req("DELETE", "/api/v2/docs/sheets/%d" % shid)
        check("v3 delete sheet", s == 200, str(s))

        # --- v3: freelance clients (235) ---
        s, d = alice.req("POST", "/api/v2/docs/clients", {
            "name": "Karim", "platform": "fiverr", "project": "Logo design",
            "budget": 5000, "deadline": "2027-01-20", "status": "waiting_payment"})
        check("v3 create client 201", s == 201, str(d)[:200])
        cid = d["item"]["id"]
        s, d = alice.req("POST", "/api/v2/docs/clients/%d/tasks" % cid, {"title": "Send draft"})
        check("v3 add client task", s == 201, str(d)[:200])
        tid = d["item"]["id"]
        s, d = alice.req("POST", "/api/v2/docs/clients/%d/tasks/%d/toggle" % (cid, tid), {})
        check("v3 toggle client task done", s == 200 and d["item"]["done"] == 1, str(d)[:200])
        s, d = alice.req("GET", "/api/v2/docs/clients/summary")
        check("v3 clients summary waiting payment",
              s == 200 and d["waiting_payment_user_entered"] == 5000, str(d)[:200])
        s, d = alice.req("POST", "/api/v2/docs/clients/%d/remind" % cid, {})
        check("v3 client deadline reminder scheduled",
              s == 200 and d.get("job_id") and d["run_at"] == "2027-01-18 09:00:00", str(d)[:200])
        s, d = bob.req("PUT", "/api/v2/docs/clients/%d" % cid, {"name": "Hijack"})
        check("v3 other user update client -> 403", s == 403, str(s))
        s, d = alice.req("DELETE", "/api/v2/docs/clients/%d" % cid)
        check("v3 delete client", s == 200, str(s))

        # --- v3: AI meeting intent + scheduler smoke test ---
        s, d = alice.req("POST", "/api/ai/chat",
                         {"message": "schedule a meeting with Karim on 2027-01-15 at 10:00"})
        check("v3 AI meeting preview",
              s == 200 and (d.get("preview") or {}).get("kind") == "docs_meeting_create", str(d)[:300])
        token = (d.get("preview") or {}).get("token")
        if token:
            s, d = alice.req("POST", "/api/ai/approve", {"token": token})
            check("v3 approve meeting preview executes",
                  s == 200 and d.get("executed") is True, str(d)[:300])
        else:
            check("v3 approve meeting preview executes (no token)", False, "no preview token")
        s, d = alice.req("GET", "/api/v2/docs/meetings?date=2027-01-15")
        check("v3 approved meeting exists", s == 200 and len(d.get("items", [])) == 1, str(d)[:200])
        smid = d["items"][0]["id"]
        s, d = alice.req("POST", "/api/v2/docs/meetings/%d/remind" % smid, {})
        check("v3 meeting reminder scheduled", s == 200 and d.get("job_id"), str(d)[:200])
        sys.path.insert(0, TMP)
        import scheduler as _sched
        ran, failed = _sched.run_due_once(now=datetime(2027, 1, 14, 10, 0, 0))
        check("v3 scheduler ran docs_meeting_reminder", ran >= 1 and failed == 0, "%s/%s" % (ran, failed))
        s, d = alice.req("GET", "/api/reminders")
        check("v3 scheduler created a reminder (no outward send)",
              s == 200 and any("Meeting tomorrow" in (r.get("title") or "") for r in d.get("reminders", [])), str(d)[:300])
        s, d = alice.req("DELETE", "/api/v2/docs/meetings/%d" % smid)
        check("v3 delete scheduled meeting", s == 200, str(s))
        s, d = alice.req("DELETE", "/api/v2/docs/meetings/%d" % mid)
        check("v3 delete meeting", s == 200, str(s))

        # --- cleanup note/goal/habit ---
        s, d = alice.req("DELETE", "/api/v2/docs/notes/%d" % nid)
        check("delete note", s == 200 and d.get("deleted") is True, str(d)[:200])
        s, d = alice.req("DELETE", "/api/v2/docs/goals/%d" % gid)
        check("delete goal", s == 200, str(d)[:200])
        s, d = alice.req("DELETE", "/api/v2/docs/habits/%d" % hid)
        check("delete habit", s == 200, str(d)[:200])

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
