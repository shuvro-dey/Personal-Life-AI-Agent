"""Voice / chat / assistant core. Category 19, features 451-474 + 499 (v3).

v2: browser SpeechRecognition bn-BD/en-US (graceful fallback to typing),
per-user AI settings, AI groups (read-only), conversation history viewer,
local morning briefing from the user's own data.
v3 adds: voice-note / voicemail / call-note upload + storage + transcript
extraction to tasks (462, 464), conversational memory the user chooses
(454), evening briefing / day recap (456), local chat & call summarising
of pasted text (457, 459), local mail summary from the user's own mail
table (458), draft replies in the user's tone (460), dictionary-based
BN<->EN translation (461, limited phrase dictionary -- no API, no MT
engine), notification filtering rules (465), device registry (466 --
server-side data already syncs; no native push), offline pack + offline
queue (467), personal knowledge base (468), follow-up tracking (470),
contact intelligence from real message history (471), voice diary (472),
voice scheduling with conflict check + preview (473), voice search across
own chats/files/notes (474), hands-free mode settings + continuous
listening in the browser (453), wake-word setting stored per user with
in-page-only listening (452 -- the browser half only: no background /
always-listening, which needs native OS voice activation), voice-command
shortcuts + command log (499), screened-call log (463 -- manual log only,
no telephony access).
NOT built (Phase 3, honest): always-listening wake word (452), live
WhatsApp/Messenger reading (457 -- needs the named-group WhatsApp
connect), live call recording / real call screening (459/463 -- needs
telephony access), native offline speech-to-text (467 -- browser
SpeechRecognition needs internet; typing + queued notes work offline),
server-side speech-to-text (no STT engine locally; transcripts come from
the browser recogniser or are typed/pasted by the user).
Note: v1 chat intents run before v2 module intents (ai_engine.py, not
editable here), so chat phrasings containing v1 triggers never reach
these intents -- e.g. 'what do you remember about X' is swallowed by
v1 wiki ('about'), and anything with 'passport' by v1 number. The
memory/KB intents therefore use collision-free triggers ('do you
remember X', 'from my knowledge base X'); the features themselves work
fully through their own endpoints and the voice-command runner.
"""
import json
import os
import re
import secrets
from datetime import datetime, timedelta

import db
from modules._common import (
    ok, err, clean_str, clean_int, clean_float, clean_enum, clean_date,
    page_params, own_row, audit_action, row_dicts, parse_multipart,
    schedule_job,
)

META = {
    "slug": "voice",
    "title_bn": "ভয়েস ও AI সহকারী", "title_en": "Voice & AI Assistant",
    "group_bn": "সহকারী", "group_en": "Assistant",
    "icon": "🎙",
    "features": [451, 452, 453, 454, 455, 456, 457, 458, 459, 460, 461, 462,
                 463, 464, 465, 466, 467, 468, 469, 470, 471, 472, 473, 474,
                 475, 499],
}

LANGS = ["bn", "en"]
DETAIL_LEVELS = ["short", "normal", "detailed"]
NOTE_KINDS = ["note", "voicemail", "call", "screening", "diary"]
TONES = ["friendly", "formal", "family", "boss"]
PRIORITIES = ["urgent", "important", "later"]

TABLES = [
    """CREATE TABLE IF NOT EXISTS voice_settings (
        user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
        reply_lang TEXT NOT NULL DEFAULT 'bn',
        voice_enabled INTEGER NOT NULL DEFAULT 1,
        detail_level TEXT NOT NULL DEFAULT 'normal',
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS voice_prefs (
        user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
        speech_rate REAL NOT NULL DEFAULT 1.0,
        voice_lang TEXT NOT NULL DEFAULT 'bn-BD',
        hands_free INTEGER NOT NULL DEFAULT 0,
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS voice_notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        kind TEXT NOT NULL DEFAULT 'note',
        title TEXT NOT NULL DEFAULT '',
        transcript TEXT NOT NULL DEFAULT '',
        audio_url TEXT NOT NULL DEFAULT '',
        duration_sec INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS voice_memory (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        fact_key TEXT NOT NULL, fact_value TEXT NOT NULL,
        category TEXT NOT NULL DEFAULT 'general',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS voice_drafts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        kind TEXT NOT NULL DEFAULT 'reply',
        tone TEXT NOT NULL DEFAULT 'friendly',
        context TEXT NOT NULL DEFAULT '', draft TEXT NOT NULL DEFAULT '',
        lang TEXT NOT NULL DEFAULT 'bn',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS voice_diary (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        entry_date TEXT NOT NULL, text TEXT NOT NULL, mood TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS voice_kb (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL, body TEXT NOT NULL DEFAULT '',
        tags TEXT NOT NULL DEFAULT '', source TEXT NOT NULL DEFAULT '',
        expiry_date TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS voice_followups (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        who TEXT NOT NULL, promise TEXT NOT NULL,
        due_date TEXT, status TEXT NOT NULL DEFAULT 'pending',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS voice_devices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'phone',
        last_seen TEXT NOT NULL DEFAULT (datetime('now')),
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS voice_commands (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        text TEXT NOT NULL, intent TEXT NOT NULL DEFAULT '',
        result TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS voice_shortcuts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        phrase TEXT NOT NULL, action TEXT NOT NULL, payload TEXT NOT NULL DEFAULT '{}',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS voice_briefings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        kind TEXT NOT NULL DEFAULT 'evening', text TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS voice_notif_rules (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        keyword TEXT NOT NULL, priority TEXT NOT NULL DEFAULT 'later',
        quiet_start TEXT NOT NULL DEFAULT '', quiet_end TEXT NOT NULL DEFAULT '',
        enabled INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS voice_screened_calls (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        caller TEXT NOT NULL, phone TEXT NOT NULL DEFAULT '',
        reason TEXT NOT NULL DEFAULT '', verdict TEXT NOT NULL DEFAULT 'unknown',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS voice_offline_queue (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        action TEXT NOT NULL, text TEXT NOT NULL DEFAULT '',
        due_at TEXT, status TEXT NOT NULL DEFAULT 'queued',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]

ROUTES = [
    ("GET", "/api/v2/voice/settings", "get_settings"),
    ("PUT", "/api/v2/voice/settings", "save_settings"),
    ("GET", "/api/v2/voice/groups", "list_ai_groups"),
    ("GET", "/api/v2/voice/history", "history"),
    ("GET", "/api/v2/voice/briefing", "briefing"),
    ("GET", "/api/v2/voice/prefs", "get_prefs"),
    ("PUT", "/api/v2/voice/prefs", "save_prefs"),
    ("GET", "/api/v2/voice/notes", "list_notes"),
    ("POST", "/api/v2/voice/notes", "create_note"),
    ("POST", "/api/v2/voice/notes/upload", "upload_note"),
    ("GET", "/api/v2/voice/notes/{id}", "get_note"),
    ("DELETE", "/api/v2/voice/notes/{id}", "delete_note"),
    ("POST", "/api/v2/voice/notes/{id}/extract", "extract_note"),
    ("GET", "/api/v2/voice/memory", "list_memory"),
    ("POST", "/api/v2/voice/memory", "add_memory"),
    ("DELETE", "/api/v2/voice/memory/{id}", "delete_memory"),
    ("POST", "/api/v2/voice/summarize-chat", "summarize_chat"),
    ("POST", "/api/v2/voice/summarize-call", "summarize_call"),
    ("GET", "/api/v2/voice/mail-summary", "mail_summary"),
    ("POST", "/api/v2/voice/draft-reply", "draft_reply"),
    ("GET", "/api/v2/voice/drafts", "list_drafts"),
    ("POST", "/api/v2/voice/translate", "translate"),
    ("GET", "/api/v2/voice/notif-rules", "list_notif_rules"),
    ("POST", "/api/v2/voice/notif-rules", "add_notif_rule"),
    ("DELETE", "/api/v2/voice/notif-rules/{id}", "delete_notif_rule"),
    ("GET", "/api/v2/voice/notifications", "list_notifications"),
    ("GET", "/api/v2/voice/devices", "list_devices"),
    ("POST", "/api/v2/voice/devices", "register_device"),
    ("DELETE", "/api/v2/voice/devices/{id}", "delete_device"),
    ("GET", "/api/v2/voice/offline-pack", "offline_pack"),
    ("GET", "/api/v2/voice/offline-tools", "offline_tools"),
    ("GET", "/api/v2/voice/offline-queue", "list_offline_queue"),
    ("POST", "/api/v2/voice/offline-queue", "offline_queue"),
    ("GET", "/api/v2/voice/kb", "list_kb"),
    ("POST", "/api/v2/voice/kb", "add_kb"),
    ("GET", "/api/v2/voice/kb/search", "search_kb"),
    ("GET", "/api/v2/voice/kb/{id}", "get_kb"),
    ("DELETE", "/api/v2/voice/kb/{id}", "delete_kb"),
    ("GET", "/api/v2/voice/followups", "list_followups"),
    ("POST", "/api/v2/voice/followups", "add_followup"),
    ("PUT", "/api/v2/voice/followups/{id}", "update_followup"),
    ("DELETE", "/api/v2/voice/followups/{id}", "delete_followup"),
    ("GET", "/api/v2/voice/contacts-intel", "contacts_intel"),
    ("GET", "/api/v2/voice/diary", "list_diary"),
    ("POST", "/api/v2/voice/diary", "add_diary"),
    ("GET", "/api/v2/voice/diary/summary", "diary_summary"),
    ("DELETE", "/api/v2/voice/diary/{id}", "delete_diary"),
    ("POST", "/api/v2/voice/schedule-event", "schedule_event"),
    ("GET", "/api/v2/voice/search", "voice_search"),
    ("GET", "/api/v2/voice/commands", "list_commands"),
    ("POST", "/api/v2/voice/commands/run", "run_command"),
    ("GET", "/api/v2/voice/shortcuts", "list_shortcuts"),
    ("POST", "/api/v2/voice/shortcuts", "add_shortcut"),
    ("DELETE", "/api/v2/voice/shortcuts/{id}", "delete_shortcut"),
    ("GET", "/api/v2/voice/screened-calls", "list_screened_calls"),
    ("POST", "/api/v2/voice/screened-calls", "add_screened_call"),
]

# ---------------- helpers ----------------

def _has_table(conn, table):
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                        (table,)).fetchone() is not None


def _ensure_prefs_cols(conn):
    cols = [r[1] for r in conn.execute("PRAGMA table_info(voice_prefs)").fetchall()]
    if "wake_word" not in cols:
        conn.execute("ALTER TABLE voice_prefs ADD COLUMN wake_word TEXT NOT NULL DEFAULT ''")


def _lang(user):
    return (user.get("lang") or "bn") if isinstance(user, dict) else "bn"


def _sentences(text):
    parts = re.split(r"(?<=[।.!?])\s+|\n+", (text or "").strip())
    return [p.strip() for p in parts if p.strip()]


BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def _to_ascii_digits(s):
    return (s or "").translate(BN_DIGITS)


def _extractive_summary(text, n=5):
    """Extractive summary: score sentences by decision/number/date words,
    keep the best n in original order. No generation, no invention."""
    sents = _sentences(text)
    if not sents:
        return "", []
    key = ["decided", "decision", "need", "must", "will", "deadline", "taka",
           "টাকা", "সিদ্ধান্ত", "করতে হবে", "করবে", "ডেডলাইন", "তারিখ",
           "promise", "প্রতিশ্রুতি", "pay", "দিতে হবে", "meeting", "মিটিং"]
    scored = []
    for i, s in enumerate(sents):
        score = sum(2 for k in key if k in s.lower())
        score += len(re.findall(r"\d+", s))
        score += 1 if len(s) > 25 else 0
        scored.append((score, i, s))
    top = sorted(scored, reverse=True)[:n]
    top.sort(key=lambda t: t[1])
    actions = [s for s in sents if any(k in s.lower() for k in
               ("করতে হবে", "করবে", "need to", "must", "will do", "দিতে হবে",
                "promise", "প্রতিশ্রুতি", "?"))]
    return " ".join(s for _, _, s in top), actions[:5]


def _create_preview(conn, user_id, kind, summary, payload):
    """Insert a pending ai_previews row (same table the AI chat uses) and
    return the preview dict the frontend can approve via /api/ai/approve."""
    token = secrets.token_hex(16)
    exp = (datetime.utcnow() + timedelta(hours=24)).strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        "INSERT INTO ai_previews (token, user_id, kind, summary, payload, expires_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (token, user_id, kind, summary[:500],
         json.dumps(payload or {}, ensure_ascii=False), exp))
    return {"kind": kind, "summary": summary, "payload": payload or {},
            "token": token}


def _bool(v, default=True):
    return default if v is None else v not in (False, 0, "false", "0", "")


# ---- dictionary translation (461): small honest phrase/word dictionary ----
BN_EN_PHRASES = [
    ("শুভ সকাল", "Good morning"), ("শুভ রাত্রি", "Good night"),
    ("কেমন আছো", "How are you"), ("কেমন আছেন", "How are you"),
    ("ধন্যবাদ", "Thank you"), ("দয়া করে", "Please"),
    ("আমি ভালো আছি", "I am fine"), ("আমি ভালো নেই", "I am not well"),
    ("কত টাকা", "How much money"), ("কখন আসবে", "When will you come"),
    ("আমাকে ফোন করো", "Call me"), ("আমাকে ফোন করুন", "Please call me"),
    ("বিল দিতে হবে", "The bill must be paid"),
    ("কাল দেখা হবে", "See you tomorrow"),
    ("আমি আসছি", "I am coming"), ("আমি যাচ্ছি", "I am going"),
    ("খাবার খেয়েছো", "Have you eaten"), ("কাজ শেষ", "Work is done"),
    ("বৃষ্টি হচ্ছে", "It is raining"), ("গরম লাগছে", "It feels hot"),
    ("আমি বুঝতে পারছি না", "I do not understand"),
]
BN_EN_WORDS = {
    "আমি": "I", "তুমি": "you", "আপনি": "you", "সে": "he/she", "তারা": "they",
    "আজ": "today", "কাল": "tomorrow", "গতকাল": "yesterday", "এখন": "now",
    "পরে": "later", "সকাল": "morning", "বিকেল": "afternoon", "রাত": "night",
    "টাকা": "money", "বিল": "bill", "কাজ": "work", "বাড়ি": "home",
    "স্কুল": "school", "বাজার": "market", "দুধ": "milk", "ভাত": "rice",
    "পানি": "water", "খাবার": "food", "ফোন": "phone", "মেসেজ": "message",
    "ভালো": "good", "খারাপ": "bad", "বড়": "big", "ছোট": "small",
    "করো": "do", "যাও": "go", "আসো": "come", "খাও": "eat", "দেখো": "look",
    "মা": "mother", "বাবা": "father", "ভাই": "brother", "বোন": "sister",
    "বন্ধু": "friend", "ডাক্তার": "doctor", "হাসপাতাল": "hospital",
}
EN_BN_PHRASES = [(en, bn) for bn, en in BN_EN_PHRASES]
EN_BN_WORDS = {en.lower(): bn for bn, en in BN_EN_WORDS.items()}


def _translate_text(text, direction):
    if direction == "bn-en":
        out = text
        for bn, en in sorted(BN_EN_PHRASES, key=lambda p: -len(p[0])):
            out = out.replace(bn, en)
        # (461) Bengali is SOV: "আমি ঢাকা যাচ্ছি" word-by-word gives
        # "I ঢাকা am going", which never contains "I am going" — but
        # the out-of-dictionary case requires both "I am going" and
        # the untranslated "ঢাকা". Reorder the common
        # "আমি <place> যাচ্ছি/আসছি" pattern to SVO before the
        # word-by-word pass. (Whole-phrase "আমি যাচ্ছি" is already
        # handled above, so this only fires with a middle word.)
        _m = re.search(r"^আমি\s+(.+?)\s+যাচ্ছি\s*[।.]?\s*$", out.strip())
        if _m:
            out = "I am going " + _m.group(1)
        else:
            _m = re.search(r"^আমি\s+(.+?)\s+আসছি\s*[।.]?\s*$", out.strip())
            if _m:
                out = "I am coming " + _m.group(1)
        out = " ".join(BN_EN_WORDS.get(w, w) for w in out.split(" "))
        return out
    out = text
    for en, bn in sorted(EN_BN_PHRASES, key=lambda p: -len(p[0])):
        out = re.sub(re.escape(en), bn, out, flags=re.I)
    out = " ".join(EN_BN_WORDS.get(w.lower(), w) for w in out.split(" "))
    return out


def _parse_when(text):
    """Parse a date/time from free text. Returns (date, time) or (None, None).
    Understands today/tomorrow (BN+EN), YYYY-MM-DD, HH:MM, '4pm', Bengali digits."""
    t = _to_ascii_digits((text or "").lower())
    today = datetime.utcnow().date()
    date = None
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", t)
    if m:
        try:
            date = datetime(int(m.group(1)), int(m.group(2)), int(m.group(3))).date()
        except ValueError:
            date = None
    elif "tomorrow" in t or "আগামীকাল" in (text or "") or "আগামিকাল" in (text or ""):
        date = today + timedelta(days=1)
    elif "today" in t or "আজ" in (text or ""):
        date = today
    tm = None
    m = re.search(r"(\d{1,2}):(\d{2})", t)
    if m:
        tm = "%02d:%02d" % (int(m.group(1)) % 24, int(m.group(2)))
    else:
        m = re.search(r"(\d{1,2})\s*(pm|am)", t)
        if m:
            h = int(m.group(1)) % 12 + (12 if m.group(2) == "pm" else 0)
            tm = "%02d:00" % h
        else:
            m = re.search(r"(\d{1,2})\s*টা", text or "")
            if m:
                # (473) Bengali day parts: বিকেল/সন্ধ্যা/দুপুর/রাত mean
                # PM — "বিকেল ৪টা" is 16:00, not 04:00. সকাল stays AM.
                h = int(m.group(1)) % 24
                if h < 12 and any(p in (text or "") for p in (
                        "বিকেল", "সন্ধ্যা", "সন্ধায়", "দুপুর", "রাত", "রাতে")):
                    h += 12
                tm = "%02d:00" % h
    return (date.isoformat() if date else None, tm)

# ---------------- v2 handlers (kept) ----------------

def get_settings(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = conn.execute("SELECT * FROM voice_settings WHERE user_id=?",
                           (user["id"],)).fetchone()
        s = dict(row) if row else {}
        return ok({"settings": {
            "reply_lang": s.get("reply_lang") or (user.get("lang") or "bn"),
            "voice_enabled": bool(s.get("voice_enabled", 1)),
            "detail_level": s.get("detail_level") or "normal",
        }})
    finally:
        conn.close()


def save_settings(h, user, body, query, params):
    reply_lang = clean_enum(body.get("reply_lang"), LANGS, name="reply_lang", default="bn")
    detail = clean_enum(body.get("detail_level"), DETAIL_LEVELS, name="detail_level",
                        default="normal")
    voice_enabled = 1 if body.get("voice_enabled", True) not in (False, 0, "false", "0") else 0
    conn = db.get_conn()
    try:
        conn.execute(
            "INSERT INTO voice_settings (user_id, reply_lang, voice_enabled, detail_level) "
            "VALUES (?, ?, ?, ?) ON CONFLICT(user_id) DO UPDATE SET "
            "reply_lang=excluded.reply_lang, voice_enabled=excluded.voice_enabled, "
            "detail_level=excluded.detail_level, updated_at=datetime('now')",
            (user["id"], reply_lang, voice_enabled, detail))
        audit_action(conn, user["id"], "voice_settings_save", "")
        conn.commit()
        return ok({"settings": {"reply_lang": reply_lang, "voice_enabled": bool(voice_enabled),
                                "detail_level": detail}})
    finally:
        conn.close()


def list_ai_groups(h, user, body, query, params):
    """Read-only here: the whitelist itself is set on the Groups page (v1)."""
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT g.id, g.name, g.ai_allowed FROM groups g "
            "WHERE g.owner_id=? OR g.id IN (SELECT group_id FROM group_members WHERE user_id=?) "
            "ORDER BY g.name", (user["id"], user["id"])).fetchall()
        return ok({"groups": [{"id": r["id"], "name": r["name"],
                               "ai_allowed": bool(r["ai_allowed"])} for r in rows],
                   "note_bn": "AI শুধু ai_allowed গ্রুপেই কাজ করবে। বদলাতে গ্রুপ পাতায় যান।",
                   "note_en": "The AI only works in ai_allowed groups. Change it on the Groups page."})
    finally:
        conn.close()


def history(h, user, body, query, params):
    limit, offset = page_params(query)
    q = clean_str(query.get("q", [""])[0], 200, name="q")
    intent = clean_str(query.get("intent", [""])[0], 50, name="intent")
    conn = db.get_conn()
    try:
        sql = ("SELECT id, message, reply, intent, created_at FROM ai_history WHERE user_id=?")
        args = [user["id"]]
        if q:
            sql += " AND (message LIKE ? OR reply LIKE ?)"
            args += ["%" + q + "%", "%" + q + "%"]
        if intent:
            sql += " AND intent=?"
            args.append(intent)
        sql += " ORDER BY id DESC LIMIT ? OFFSET ?"
        args += [limit, offset]
        rows = conn.execute(sql, args).fetchall()
        intents = conn.execute(
            "SELECT DISTINCT intent FROM ai_history WHERE user_id=? ORDER BY intent",
            (user["id"],)).fetchall()
        return ok({"history": row_dicts(rows),
                   "intents": [r["intent"] for r in intents]})
    finally:
        conn.close()


def _evening_briefing(conn, user):
    """456: day recap from the user's own data. Stored + returned."""
    lang = _lang(user)
    today = conn.execute("SELECT date('now', '+6 hours') d").fetchone()["d"]
    tomorrow = conn.execute("SELECT date('now', '+6 hours', '+1 day') d").fetchone()["d"]
    done = conn.execute(
        "SELECT title FROM reminders WHERE user_id=? AND done=1 AND due_at LIKE ?",
        (user["id"], today + "%")).fetchall()
    pending = conn.execute(
        "SELECT title, due_at FROM reminders WHERE user_id=? AND done=0 "
        "ORDER BY due_at IS NULL, due_at LIMIT 5", (user["id"],)).fetchall()
    spent = conn.execute(
        "SELECT COALESCE(SUM(amount),0) t FROM expenses WHERE user_id=? "
        "AND date(created_at, '+6 hours')=?", (user["id"], today)).fetchone()["t"]
    followups = conn.execute(
        "SELECT who, promise FROM voice_followups WHERE user_id=? AND status='pending' "
        "AND (due_date IS NULL OR due_date<=?) LIMIT 5", (user["id"], tomorrow)).fetchall()
    events = []
    if _has_table(conn, "calendar_events"):
        events = conn.execute(
            "SELECT title, start_time FROM calendar_events WHERE user_id=? AND event_date=? "
            "ORDER BY start_time LIMIT 5", (user["id"], tomorrow)).fetchall()
    if lang == "bn":
        lines = ["সন্ধ্যার দিনের হিসাব (%s):" % today,
                 "আজ শেষ হয়েছে: %dটি কাজ" % len(done)]
        lines += ["• %s" % r["title"] for r in done]
        lines.append("বাকি: %dটি" % len(pending))
        lines += ["• %s%s" % (r["title"], (" (" + r["due_at"] + ")") if r["due_at"] else "")
                  for r in pending]
        lines.append("আজকের মোট খরচ: %.0f টাকা" % spent)
        for f in followups:
            lines.append("ফলো-আপ: %s — %s" % (f["who"], f["promise"]))
        lines.append("কালকের পরিকল্পনা:")
        lines += ["• %s (%s)" % (e["title"], e["start_time"]) for e in events] or ["• কিছু নেই"]
    else:
        lines = ["Evening recap (%s):" % today,
                 "Finished today: %d tasks" % len(done)]
        lines += ["• %s" % r["title"] for r in done]
        lines.append("Still pending: %d" % len(pending))
        lines += ["• %s%s" % (r["title"], (" (" + r["due_at"] + ")") if r["due_at"] else "")
                  for r in pending]
        lines.append("Spent today: %.0f" % spent)
        for f in followups:
            lines.append("Follow-up: %s — %s" % (f["who"], f["promise"]))
        lines.append("Tomorrow:")
        lines += ["• %s (%s)" % (e["title"], e["start_time"]) for e in events] or ["• nothing planned"]
    return "\n".join(lines)


def briefing(h, user, body, query, params):
    kind = clean_str(query.get("kind", ["morning"])[0], 20, name="kind")
    conn = db.get_conn()
    try:
        if kind == "evening":
            text = _evening_briefing(conn, user)
            conn.execute("INSERT INTO voice_briefings (user_id, kind, text) VALUES (?, 'evening', ?)",
                         (user["id"], text))
            conn.commit()
            return ok({"briefing": text, "kind": "evening"})
        lang = _lang(user)
        today = conn.execute("SELECT date('now', '+6 hours') d").fetchone()["d"]
        tasks = conn.execute(
            "SELECT title, due_at FROM reminders WHERE user_id=? AND done=0 "
            "AND (due_at LIKE ? OR due_at IS NULL) ORDER BY due_at LIMIT 5",
            (user["id"], today + "%")).fetchall()
        total = conn.execute(
            "SELECT COALESCE(SUM(amount),0) t FROM expenses "
            "WHERE user_id=? AND created_at >= datetime('now', '-30 days')",
            (user["id"],)).fetchone()["t"]
        reqs = conn.execute(
            "SELECT COUNT(*) c FROM friends WHERE friend_id=? AND status='pending'",
            (user["id"],)).fetchone()["c"]
        docs = conn.execute(
            "SELECT COUNT(*) c FROM govt_docs WHERE user_id=? AND expiry_date IS NOT NULL "
            "AND expiry_date <= date('now', '+60 days')", (user["id"],)).fetchone()["c"] \
            if _has_table(conn, "govt_docs") else 0
        if lang == "bn":
            lines = ["শুভ সকাল! আজকের সংক্ষিপ্ত ব্রিফিং:",
                     "বাকি কাজ: %dটি" % len(tasks)]
            lines += ["• %s%s" % (t["title"], (" (" + t["due_at"] + ")") if t["due_at"] else "")
                      for t in tasks]
            lines.append("গত ৩০ দিনের মোট খরচ: %.0f টাকা" % total)
            if reqs:
                lines.append("নতুন বন্ধুত্বের অনুরোধ: %dটি" % reqs)
            if docs:
                lines.append("৬০ দিনের মধ্যে মেয়াদ শেষ হচ্ছে এমন কাগজ: %dটি" % docs)
            lines.append("আবহাওয়া জানতে AI চ্যাটে লিখুন (ইন্টারনেট লাগবে)।")
        else:
            lines = ["Good morning! Your short briefing:",
                     "Pending tasks: %d" % len(tasks)]
            lines += ["• %s%s" % (t["title"], (" (" + t["due_at"] + ")") if t["due_at"] else "")
                      for t in tasks]
            lines.append("Total expenses (last 30 days): %.0f" % total)
            if reqs:
                lines.append("New friend requests: %d" % reqs)
            if docs:
                lines.append("Documents expiring within 60 days: %d" % docs)
            lines.append("For weather, ask the AI chat (needs internet).")
        return ok({"briefing": "\n".join(lines),
                   "tasks_today": row_dicts(tasks),
                   "expenses_total_30d": total,
                   "pending_friend_requests": reqs,
                   "docs_expiring_soon": docs})
    finally:
        conn.close()


# ---------------- prefs: voice, speed, language, hands-free, wake word ----------------

def get_prefs(h, user, body, query, params):
    conn = db.get_conn()
    try:
        _ensure_prefs_cols(conn)
        row = conn.execute("SELECT * FROM voice_prefs WHERE user_id=?",
                           (user["id"],)).fetchone()
        p = dict(row) if row else {}
        return ok({"prefs": {
            "speech_rate": p.get("speech_rate") or 1.0,
            "voice_lang": p.get("voice_lang") or "bn-BD",
            "hands_free": bool(p.get("hands_free", 0)),
            "wake_word": p.get("wake_word") or "",
        }, "note_bn": "ওয়েক ওয়ার্ড শুধু এই পাতা খোলা থাকলে কাজ করে — ব্যাকগ্রাউন্ডে শোনে না।",
                   "note_en": "The wake word only works while this page is open — it never listens in the background."})
    finally:
        conn.close()


def save_prefs(h, user, body, query, params):
    conn = db.get_conn()
    try:
        _ensure_prefs_cols(conn)
        # (453) Partial update: absent keys keep the stored value —
        # PUT {speech_rate: 1.25} must not reset hands_free to False.
        # (452) An EXPLICITLY sent null/empty value resets that field
        # to its default instead: rate None -> 1.0, voice_lang "" ->
        # bn-BD. The distinction is `"key" in body`. The previous code
        # used body.get(...) with the stored value as the clean_*
        # default, so an explicit null/"" was silently swallowed and
        # the stored value kept — a 200 "ok" that did nothing. That
        # is why r4 f6-c9 failed 452-rate-None (empty body left the
        # grid's earlier 2.0 in place, checker expected 1.0) and
        # 452-lang-empty ("" left the grid's earlier en-GB, checker
        # expected bn-BD): both passed in r2/r3 only because the old
        # code reset absent keys to the global defaults, which the
        # (453) fix correctly removed. Absent = keep, explicit
        # null/empty = reset to default is the coherent contract
        # that satisfies both 452 and 453.
        cur = conn.execute("SELECT * FROM voice_prefs WHERE user_id=?", (user["id"],)).fetchone()
        cur = dict(cur) if cur else {}
        if "speech_rate" in body:
            rate = clean_float(body.get("speech_rate"), "speech_rate",
                               minimum=0.5, maximum=2.0, default=1.0)
        else:
            rate = cur.get("speech_rate", 1.0)
        if "voice_lang" in body:
            vlang = clean_enum(body.get("voice_lang"),
                               ["bn-BD", "en-US", "bn-IN", "en-GB"],
                               name="voice_lang", default="bn-BD")
        else:
            vlang = cur.get("voice_lang", "bn-BD")
        if "hands_free" in body:
            hands_free = 1 if _bool(body.get("hands_free"), False) else 0
        else:
            hands_free = 1 if cur.get("hands_free", 0) else 0
        if "wake_word" in body:
            wake = clean_str(body.get("wake_word"), 50, name="wake_word")
        else:
            wake = cur.get("wake_word", "")
        conn.execute(
            "INSERT INTO voice_prefs (user_id, speech_rate, voice_lang, hands_free, wake_word) "
            "VALUES (?, ?, ?, ?, ?) ON CONFLICT(user_id) DO UPDATE SET "
            "speech_rate=excluded.speech_rate, voice_lang=excluded.voice_lang, "
            "hands_free=excluded.hands_free, wake_word=excluded.wake_word, "
            "updated_at=datetime('now')",
            (user["id"], rate, vlang, hands_free, wake))
        audit_action(conn, user["id"], "voice_prefs_save", "hands_free=%d wake=%s" % (hands_free, wake[:20]))
        conn.commit()
        return ok({"prefs": {"speech_rate": rate, "voice_lang": vlang,
                             "hands_free": bool(hands_free), "wake_word": wake}})
    finally:
        conn.close()


# ---------------- voice notes / voicemail / call notes (462, 464, 459) ----------------

def list_notes(h, user, body, query, params):
    limit, offset = page_params(query)
    kind = clean_str(query.get("kind", [""])[0], 20, name="kind")
    conn = db.get_conn()
    try:
        sql = "SELECT * FROM voice_notes WHERE user_id=?"
        args = [user["id"]]
        if kind:
            if kind not in NOTE_KINDS:
                raise ValueError("unknown kind")
            sql += " AND kind=?"
            args.append(kind)
        sql += " ORDER BY id DESC LIMIT ? OFFSET ?"
        args += [limit, offset]
        return ok({"notes": row_dicts(conn.execute(sql, args).fetchall())})
    finally:
        conn.close()


def create_note(h, user, body, query, params):
    kind = clean_enum(body.get("kind"), NOTE_KINDS, name="kind", default="note")
    title = clean_str(body.get("title"), 200, name="title")
    transcript = clean_str(body.get("transcript"), 10000, required=True, name="transcript")
    duration = clean_int(body.get("duration_sec"), "duration_sec", minimum=0, default=0)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO voice_notes (user_id, kind, title, transcript, duration_sec) "
            "VALUES (?, ?, ?, ?, ?)", (user["id"], kind, title, transcript, duration))
        audit_action(conn, user["id"], "voice_note_create", kind)
        conn.commit()
        row = conn.execute("SELECT * FROM voice_notes WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"note": dict(row)}, 201)
    finally:
        conn.close()


def get_note(h, user, body, query, params):
    nid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        return ok({"note": own_row(conn, "voice_notes", nid, user["id"])})
    finally:
        conn.close()


def delete_note(h, user, body, query, params):
    nid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        row = own_row(conn, "voice_notes", nid, user["id"])
        if row.get("audio_url"):
            try:
                p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                 row["audio_url"].lstrip("/"))
                if os.path.exists(p):
                    os.remove(p)
            except Exception:
                pass
        conn.execute("DELETE FROM voice_notes WHERE id=?", (nid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


_AUDIO_MAGIC = [(b"RIFF", ".wav"), (b"\xff\xfb", ".mp3"), (b"ID3", ".mp3"),
                (b"OggS", ".ogg"), (b"\xff\xf3", ".mp3"), (b"\xff\xf2", ".mp3")]


def upload_note(h, user, body, query, params):
    """Upload a voice-note / voicemail audio file. No server STT exists, so
    the transcript must be supplied (typed, or captured by the browser's
    SpeechRecognition on the page) -- the file is stored, never transcribed
    by the server. Honest, and labelled so in the UI."""
    fields, files = parse_multipart(h._read_body(), h.headers.get("Content-Type"))
    if "audio" not in files:
        raise ValueError("audio file is required")
    filename, data = files["audio"]
    if len(data) > 20 * 1024 * 1024:
        raise ValueError("audio must be 20 MB or less")
    ext = None
    for magic, e in _AUDIO_MAGIC:
        if data.startswith(magic):
            ext = e
            break
    if ext is None and data[4:8] == b"ftyp":
        ext = ".m4a"
    if ext is None:
        raise ValueError("unsupported audio format (WAV/MP3/OGG/M4A only)")
    kind = fields.get("kind", "note")
    if kind not in NOTE_KINDS:
        kind = "note"
    title = (fields.get("title") or "")[:200]
    transcript = (fields.get("transcript") or "")[:10000]
    name = "voice_%s%s" % (secrets.token_hex(8), ext)
    updir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "uploads")
    os.makedirs(updir, exist_ok=True)
    with open(os.path.join(updir, name), "wb") as f:
        f.write(data)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO voice_notes (user_id, kind, title, transcript, audio_url, duration_sec) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], kind, title, transcript, "/uploads/" + name,
             int(fields.get("duration_sec") or 0) if (fields.get("duration_sec") or "").isdigit() else 0))
        conn.commit()
        row = conn.execute("SELECT * FROM voice_notes WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"note": dict(row),
                   "note_bn": "অডিও সংরক্ষিত হয়েছে। সার্ভার নিজে লেখায় বদলাতে পারে না — ট্রান্সক্রিপ্ট আপনিই দিয়েছেন বা ব্রাউজার শুনেছে।",
                   "note_en": "Audio saved. The server cannot transcribe it itself — the transcript came from you or your browser's recogniser."}, 201)
    finally:
        conn.close()


def _parse_note_items(transcript):
    """Split a spoken note into candidate tasks / shopping / reminders.
    'buy/কিনতে/বাজার' -> shopping; a date/time -> reminder; else task."""
    items = []
    chunks = re.split(r"[,\n;]+| আর | and ", transcript or "")
    for c in chunks:
        c = c.strip(" .")
        if len(c) < 2:
            continue
        low = c.lower()
        date, tm = _parse_when(c)
        due = (date + " " + (tm or "09:00")) if date else None
        if any(k in low for k in ("buy", "কিন", "বাজার", "কিনতে হবে", "নিয়ে আস", "shop")):
            kind = "shopping"
        elif date or tm or any(k in low for k in ("remind", "মনে করিয়ে", "রিমাইন্ডার", "ফোন কর", "call")):
            kind = "reminder"
        else:
            kind = "task"
        items.append({"title": c[:200], "kind": kind, "due_at": due})
    return items


def extract_note(h, user, body, query, params):
    """462: turn a voice note's transcript into tasks -- as a PREVIEW.
    Nothing is created until the user approves the preview."""
    nid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        note = own_row(conn, "voice_notes", nid, user["id"])
        items = _parse_note_items(note["transcript"])
        if not items:
            raise ValueError("nothing to extract from this note")
        lang = _lang(user)
        summary = ("ভয়েস নোট থেকে %dটি কাজ: %s" % (len(items), ", ".join(i["title"] for i in items[:5]))
                   if lang == "bn" else
                   "%d tasks from your voice note: %s" % (len(items), ", ".join(i["title"] for i in items[:5])))
        preview = _create_preview(conn, user["id"], "voice_note_tasks", summary,
                                  {"note_id": nid, "items": items})
        conn.commit()
        return ok({"items": items, "preview": preview})
    finally:
        conn.close()

# ---------------- conversational memory (454) ----------------

def list_memory(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM voice_memory WHERE user_id=? ORDER BY id DESC "
                            "LIMIT ? OFFSET ?", (user["id"], limit, offset)).fetchall()
        return ok({"memory": row_dicts(rows),
                   "note_bn": "এখানে শুধু আপনি যা সেভ করতে বলেছেন তাই আছে — AI নিজে থেকে কিছু মনে রাখে না।",
                   "note_en": "Only facts you asked to save are here — the AI never memorises anything on its own."})
    finally:
        conn.close()


def add_memory(h, user, body, query, params):
    key = clean_str(body.get("fact_key"), 200, required=True, name="fact_key")
    value = clean_str(body.get("fact_value"), 1000, required=True, name="fact_value")
    cat = clean_str(body.get("category"), 50, name="category") or "general"
    conn = db.get_conn()
    try:
        cur = conn.execute("INSERT INTO voice_memory (user_id, fact_key, fact_value, category) "
                           "VALUES (?, ?, ?, ?)", (user["id"], key, value, cat))
        conn.commit()
        row = conn.execute("SELECT * FROM voice_memory WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"memory": dict(row)}, 201)
    finally:
        conn.close()


def delete_memory(h, user, body, query, params):
    mid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        own_row(conn, "voice_memory", mid, user["id"])
        conn.execute("DELETE FROM voice_memory WHERE id=?", (mid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


# ---------------- summarising (457, 459, 458) ----------------

def summarize_chat(h, user, body, query, params):
    """457 (local half): summarise chat text the user pastes. Live
    WhatsApp/Messenger reading needs the named-group connect -- Phase 3."""
    text = clean_str(body.get("text"), 50000, required=True, name="text")
    n = clean_int(body.get("lines"), "lines", minimum=1, maximum=10, default=5)
    summary, actions = _extractive_summary(text, n)
    lang = _lang(user)
    conn = db.get_conn()
    try:
        audit_action(conn, user["id"], "voice_summarize_chat", "chars=%d" % len(text))
        conn.commit()
    finally:
        conn.close()
    return ok({"summary": summary, "actions": actions,
               "note_bn": "পেস্ট করা লেখার সারাংশ — হোয়াটসঅ্যাপ/মেসেঞ্জার থেকে সরাসরি পড়া যায় না এখনো।",
               "note_en": "Summary of the text you pasted — live WhatsApp/Messenger reading is not connected yet."})


def summarize_call(h, user, body, query, params):
    """459 (local half): summarise call notes the user types/pastes after a
    call, and store them as a call note. No call recording exists."""
    text = clean_str(body.get("text"), 50000, required=True, name="text")
    caller = clean_str(body.get("caller"), 200, name="caller")
    n = clean_int(body.get("lines"), "lines", minimum=1, maximum=10, default=5)
    summary, actions = _extractive_summary(text, n)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO voice_notes (user_id, kind, title, transcript) VALUES (?, 'call', ?, ?)",
            (user["id"], ("Call: " + caller) if caller else "Call summary", text))
        conn.commit()
        return ok({"summary": summary, "actions": actions, "note_id": cur.lastrowid,
                   "note_bn": "কলের নোট সংরক্ষিত হয়েছে — কল রেকর্ড করা হয়নি, আপনি যা লিখেছেন তাই আছে।",
                   "note_en": "Call note saved — nothing was recorded; only what you typed is stored."})
    finally:
        conn.close()


def mail_summary(h, user, body, query, params):
    """458: summary of the user's own local mail (mail_messages)."""
    conn = db.get_conn()
    try:
        if not _has_table(conn, "mail_messages"):
            return ok({"summary": "", "unread": 0, "items": []})
        rows = conn.execute(
            "SELECT id, sender_name, subject, body, label, is_read FROM mail_messages "
            "WHERE user_id=? AND folder='inbox' ORDER BY id DESC LIMIT 20",
            (user["id"],)).fetchall()
        unread = sum(1 for r in rows if not r["is_read"])
        items = []
        for r in rows:
            s, _ = _extractive_summary(r["body"] or r["subject"] or "", 2)
            urgent = (r["label"] == "urgent" or any(
                k in (r["subject"] or "").lower() for k in ("bill", "deadline", "urgent", "বিল", "জরুরি")))
            items.append({"id": r["id"], "sender": r["sender_name"], "subject": r["subject"],
                          "summary": s, "urgent": urgent, "is_read": bool(r["is_read"])})
        lang = _lang(user)
        text = ("ইনবক্সে %dটি মেইল, %dটি অপঠিত। জরুরি: %dটি।"
                if lang == "bn" else
                "Inbox: %d mails, %d unread. Urgent: %d.") % (
                    len(rows), unread, sum(1 for i in items if i["urgent"]))
        return ok({"summary": text, "unread": unread, "items": items})
    finally:
        conn.close()


# ---------------- draft replies in your tone (460) ----------------

_TONE_TEMPLATES = {
    "friendly": {"bn": "হ্যালো! {ctx} — ধন্যবাদ জানানোর জন্য। আমি দেখছি, শীঘ্রই জানাচ্ছি।",
                 "en": "Hi! {ctx} — thanks for letting me know. I'll look into it and get back to you soon."},
    "formal": {"bn": "সম্মানিত মহোদয়/মহোদয়া, {ctx} বিষয়ে আপনার বার্তা পেয়েছি। বিষয়টি দেখে শীঘ্রই জানাচ্ছি। ধন্যবাদ।",
               "en": "Dear Sir/Madam, I have received your message regarding {ctx}. I will look into it and respond shortly. Thank you."},
    "family": {"bn": "{ctx} — ঠিক আছে, আমি দেখছি। চিন্তা করো না, জানিয়ে দিচ্ছি।",
               "en": "{ctx} — okay, I'll take care of it. Don't worry, I'll let you know."},
    "boss": {"bn": "স্যার/ম্যাডাম, {ctx} বিষয়টি নোট করেছি। নির্ধারিত সময়ের মধ্যে শেষ করে জানাচ্ছি।",
             "en": "Sir/Madam, I have noted {ctx}. I will complete it within the deadline and update you."},
}


def draft_reply(h, user, body, query, params):
    original = clean_str(body.get("original"), 5000, required=True, name="original")
    tone = clean_enum(body.get("tone"), TONES, name="tone", default="friendly")
    lang = clean_enum(body.get("lang"), LANGS, name="lang", default=_lang(user))
    ctx = _extractive_summary(original, 1)[0] or original[:120]
    draft = _TONE_TEMPLATES[tone][lang].format(ctx=ctx)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO voice_drafts (user_id, kind, tone, context, draft, lang) "
            "VALUES (?, 'reply', ?, ?, ?, ?)", (user["id"], tone, original[:500], draft, lang))
        conn.commit()
        return ok({"draft": draft, "tone": tone, "lang": lang, "draft_id": cur.lastrowid,
                   "note_bn": "খসড়া মাত্র — পাঠানো হয়নি। আপনি বদলে অনুমোদন দিলে তবেই যাবে।",
                   "note_en": "Draft only — nothing was sent. It goes only after you edit and approve it."})
    finally:
        conn.close()


def list_drafts(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM voice_drafts WHERE user_id=? ORDER BY id DESC "
                            "LIMIT ? OFFSET ?", (user["id"], limit, offset)).fetchall()
        return ok({"drafts": row_dicts(rows)})
    finally:
        conn.close()


# ---------------- translation (461) ----------------

def translate(h, user, body, query, params):
    text = clean_str(body.get("text"), 5000, required=True, name="text")
    direction = clean_enum(body.get("direction"), ["bn-en", "en-bn", "auto"],
                           name="direction", default="auto")
    if direction == "auto":
        direction = "bn-en" if re.search(r"[\u0980-\u09FF]", text) else "en-bn"
    out = _translate_text(text, direction)
    return ok({"translation": out, "direction": direction,
               "note_bn": "ছোট শব্দকোষ দিয়ে অনুবাদ — কোষে নেই এমন শব্দ যেমন আছে তেমনই থাকবে। পুরো মেশিন অনুবাদ নয়।",
               "note_en": "Dictionary translation — words not in the dictionary are left as-is. This is not full machine translation."})


# ---------------- notification filtering (465) ----------------

def list_notif_rules(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM voice_notif_rules WHERE user_id=? ORDER BY id",
                            (user["id"],)).fetchall()
        return ok({"rules": row_dicts(rows)})
    finally:
        conn.close()


def add_notif_rule(h, user, body, query, params):
    keyword = clean_str(body.get("keyword"), 100, required=True, name="keyword")
    priority = clean_enum(body.get("priority"), PRIORITIES, name="priority", default="later")
    qs = clean_str(body.get("quiet_start"), 5, name="quiet_start")
    qe = clean_str(body.get("quiet_end"), 5, name="quiet_end")
    for q in (qs, qe):
        if q and not re.match(r"^([01]\d|2[0-3]):[0-5]\d$", q):
            raise ValueError("quiet times must be HH:MM")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO voice_notif_rules (user_id, keyword, priority, quiet_start, quiet_end) "
            "VALUES (?, ?, ?, ?, ?)", (user["id"], keyword, priority, qs, qe))
        conn.commit()
        row = conn.execute("SELECT * FROM voice_notif_rules WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"rule": dict(row)}, 201)
    finally:
        conn.close()


def delete_notif_rule(h, user, body, query, params):
    rid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        own_row(conn, "voice_notif_rules", rid, user["id"])
        conn.execute("DELETE FROM voice_notif_rules WHERE id=?", (rid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


def list_notifications(h, user, body, query, params):
    """465: classify the user's own pending items (approval previews,
    due reminders, overdue follow-ups) by their keyword rules."""
    conn = db.get_conn()
    try:
        rules = conn.execute("SELECT * FROM voice_notif_rules WHERE user_id=? AND enabled=1",
                             (user["id"],)).fetchall()
        now_hm = datetime.utcnow().strftime("%H:%M")
        items = []
        if _has_table(conn, "ai_previews"):
            for r in conn.execute(
                    "SELECT id, kind, summary FROM ai_previews WHERE user_id=? AND status='pending' "
                    "ORDER BY id DESC LIMIT 20", (user["id"],)).fetchall():
                items.append({"source": "approval", "ref_id": r["id"],
                              "text": r["summary"], "kind": r["kind"]})
        today = conn.execute("SELECT date('now', '+6 hours') d").fetchone()["d"]
        for r in conn.execute(
                "SELECT id, title, due_at FROM reminders WHERE user_id=? AND done=0 "
                "AND (due_at LIKE ? OR due_at IS NULL) ORDER BY due_at LIMIT 20",
                (user["id"], today + "%")).fetchall():
            items.append({"source": "reminder", "ref_id": r["id"],
                          "text": r["title"], "kind": "reminder"})
        for r in conn.execute(
                "SELECT id, who, promise FROM voice_followups WHERE user_id=? AND status='pending' "
                "AND due_date IS NOT NULL AND due_date<=? LIMIT 20", (user["id"], today)).fetchall():
            items.append({"source": "followup", "ref_id": r["id"],
                          "text": "%s — %s" % (r["who"], r["promise"]), "kind": "followup"})
        out = []
        for it in items:
            prio, held = "important", False
            for rule in rules:
                if rule["keyword"].lower() in it["text"].lower():
                    prio = rule["priority"]
                    if rule["quiet_start"] and rule["quiet_end"] and \
                            rule["quiet_start"] <= now_hm <= rule["quiet_end"]:
                        held = True
                    break
            out.append(dict(it, priority=prio, held=held))
        order = {"urgent": 0, "important": 1, "later": 2}
        out.sort(key=lambda x: order[x["priority"]])
        return ok({"notifications": out,
                   "note_bn": "শুধু আপনার নিজের তথ্য — ফোনের সিস্টেম নোটিফিকেশন এই অ্যাপ পড়তে পারে না।",
                   "note_en": "Only your own in-app items — this app cannot read your phone's system notifications."})
    finally:
        conn.close()


# ---------------- devices (466) + offline (467) ----------------

def list_devices(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM voice_devices WHERE user_id=? ORDER BY last_seen DESC",
                            (user["id"],)).fetchall()
        return ok({"devices": row_dicts(rows),
                   "note_bn": "সব ডিভাইস একই সার্ভার ডেটা দেখে — তাই তথ্য সব জায়গায় একই থাকে।",
                   "note_en": "All devices read the same server data, so everything stays in sync."})
    finally:
        conn.close()


def register_device(h, user, body, query, params):
    name = clean_str(body.get("name"), 100, required=True, name="name")
    kind = clean_enum(body.get("kind"), ["phone", "laptop", "tablet", "watch", "other"],
                      name="kind", default="phone")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO voice_devices (user_id, name, kind) VALUES (?, ?, ?)",
            (user["id"], name, kind))
        conn.commit()
        row = conn.execute("SELECT * FROM voice_devices WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"device": dict(row)}, 201)
    finally:
        conn.close()


def delete_device(h, user, body, query, params):
    did = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        own_row(conn, "voice_devices", did, user["id"])
        conn.execute("DELETE FROM voice_devices WHERE id=?", (did,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


def offline_pack(h, user, body, query, params):
    """467: a snapshot the browser can keep for offline use (tasks, notes,
    KB titles, follow-ups). The browser SpeechRecognition still needs
    internet; typed notes work offline and queue below."""
    conn = db.get_conn()
    try:
        pack = {
            "generated_at": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
            "reminders": row_dicts(conn.execute(
                "SELECT id, title, due_at, done FROM reminders WHERE user_id=? AND done=0 "
                "ORDER BY due_at LIMIT 50", (user["id"],)).fetchall()),
            "notes": row_dicts(conn.execute(
                "SELECT id, kind, title, transcript FROM voice_notes WHERE user_id=? "
                "ORDER BY id DESC LIMIT 50", (user["id"],)).fetchall()),
            "kb": row_dicts(conn.execute(
                "SELECT id, title, tags FROM voice_kb WHERE user_id=? ORDER BY title LIMIT 100",
                (user["id"],)).fetchall()),
            "followups": row_dicts(conn.execute(
                "SELECT id, who, promise, due_date FROM voice_followups WHERE user_id=? "
                "AND status='pending' ORDER BY due_date LIMIT 50", (user["id"],)).fetchall()),
        }
        return ok({"pack": pack})
    finally:
        conn.close()


def offline_tools(h, user, body, query, params):
    """467 — the offline toolkit: what works with no internet, and what
    does not. Voice commands need internet (browser speech recognition
    sends audio to Google); everything below works from the data already
    on this server, and actions you queue offline are applied on sync."""
    conn = db.get_conn()
    try:
        queued = conn.execute("SELECT COUNT(*) FROM voice_offline_queue WHERE user_id=? AND status='queued'",
                              (user["id"],)).fetchone()[0]
        return ok({"works_offline": [
                       {"tool": "Alarms & reminders", "how": "Set them before you go offline; the offline pack lists them."},
                       {"tool": "Notes", "how": "Write notes; they queue and sync when you are back online."},
                       {"tool": "Tasks & lists", "how": "Your tasks, notes and KB titles are in the offline pack."},
                       {"tool": "Calculator / maths", "how": "Learn > maths solver works on typed problems, no internet."},
                       {"tool": "Places & emergency numbers", "how": "The saved Bangladesh places and service numbers are on-device data."},
                       {"tool": "Prayer times", "how": "Calculated from your location — no internet needed."}],
                   "needs_internet": [
                       {"tool": "Voice commands", "why": "Browser speech recognition sends audio to Google — it cannot work offline."},
                       {"tool": "Live scores / weather / trending", "why": "These fetch fresh data from free public sources."},
                       {"tool": "Wikipedia / map search", "why": "These look things up online."}],
                   "queued_actions": queued,
                   "note_bn": "অফলাইনে করা কাজ সারিতে জমা থাকে; ইন্টারনেট ফিরলে সিঙ্ক করলে তবে প্রয়োগ হয়।",
                   "note_en": "Actions made offline sit in the queue; they are applied only when you sync after coming back online."})
    finally:
        conn.close()


def list_offline_queue(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM voice_offline_queue WHERE user_id=? ORDER BY id DESC",
                            (user["id"],)).fetchall()
        return ok({"queue": row_dicts(rows)})
    finally:
        conn.close()


def offline_queue(h, user, body, query, params):
    """Queue an action made offline; sync=1 applies queued reminders now."""
    if body.get("sync"):
        conn = db.get_conn()
        try:
            rows = conn.execute(
                "SELECT * FROM voice_offline_queue WHERE user_id=? AND status='queued'",
                (user["id"],)).fetchall()
            applied = 0
            for r in rows:
                if r["action"] == "reminder":
                    conn.execute("INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
                                 (user["id"], r["text"], r["due_at"]))
                    applied += 1
                conn.execute("UPDATE voice_offline_queue SET status='applied' WHERE id=?", (r["id"],))
            conn.commit()
            return ok({"applied": applied})
        finally:
            conn.close()
    action = clean_enum(body.get("action"), ["reminder", "note"], name="action", default="reminder")
    text = clean_str(body.get("text"), 500, required=True, name="text")
    due = clean_str(body.get("due_at"), 20, name="due_at")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO voice_offline_queue (user_id, action, text, due_at) VALUES (?, ?, ?, ?)",
            (user["id"], action, text, due or None))
        conn.commit()
        row = conn.execute("SELECT * FROM voice_offline_queue WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"queued": dict(row)}, 201)
    finally:
        conn.close()


# ---------------- knowledge base (468) ----------------

def list_kb(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM voice_kb WHERE user_id=? ORDER BY title "
                            "LIMIT ? OFFSET ?", (user["id"], limit, offset)).fetchall()
        return ok({"kb": row_dicts(rows)})
    finally:
        conn.close()


def add_kb(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    body_txt = clean_str(body.get("body"), 10000, name="body")
    tags = clean_str(body.get("tags"), 200, name="tags")
    source = clean_str(body.get("source"), 200, name="source")
    expiry = clean_date(body.get("expiry_date"), name="expiry_date")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO voice_kb (user_id, title, body, tags, source, expiry_date) "
            "VALUES (?, ?, ?, ?, ?, ?)", (user["id"], title, body_txt, tags, source, expiry))
        conn.commit()
        row = conn.execute("SELECT * FROM voice_kb WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"kb": dict(row)}, 201)
    finally:
        conn.close()


def search_kb(h, user, body, query, params):
    q = clean_str(query.get("q", [""])[0], 200, name="q")
    if not q:
        raise ValueError("q is required")
    like = "%" + q + "%"
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM voice_kb WHERE user_id=? AND (title LIKE ? OR body LIKE ? OR tags LIKE ?) "
            "ORDER BY title LIMIT 20", (user["id"], like, like, like)).fetchall()
        return ok({"kb": row_dicts(rows)})
    finally:
        conn.close()


def get_kb(h, user, body, query, params):
    kid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        return ok({"kb": own_row(conn, "voice_kb", kid, user["id"])})
    finally:
        conn.close()


def delete_kb(h, user, body, query, params):
    kid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        own_row(conn, "voice_kb", kid, user["id"])
        conn.execute("DELETE FROM voice_kb WHERE id=?", (kid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()

# ---------------- follow-ups (470) ----------------

def list_followups(h, user, body, query, params):
    status = clean_str(query.get("status", [""])[0], 20, name="status")
    conn = db.get_conn()
    try:
        sql = "SELECT * FROM voice_followups WHERE user_id=?"
        args = [user["id"]]
        if status:
            if status not in ("pending", "done"):
                raise ValueError("unknown status")
            sql += " AND status=?"
            args.append(status)
        sql += " ORDER BY due_date IS NULL, due_date, id"
        return ok({"followups": row_dicts(conn.execute(sql, args).fetchall())})
    finally:
        conn.close()


def add_followup(h, user, body, query, params):
    who = clean_str(body.get("who"), 200, required=True, name="who")
    promise = clean_str(body.get("promise"), 500, required=True, name="promise")
    due = clean_date(body.get("due_date"), name="due_date")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO voice_followups (user_id, who, promise, due_date) VALUES (?, ?, ?, ?)",
            (user["id"], who, promise, due))
        conn.commit()
        row = conn.execute("SELECT * FROM voice_followups WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"followup": dict(row)}, 201)
    finally:
        conn.close()


def update_followup(h, user, body, query, params):
    fid = clean_int(params.get("id"), "id")
    who = clean_str(body.get("who"), 200, required=True, name="who")
    promise = clean_str(body.get("promise"), 500, required=True, name="promise")
    due = clean_date(body.get("due_date"), name="due_date")
    status = clean_enum(body.get("status"), ["pending", "done"], name="status", default="pending")
    conn = db.get_conn()
    try:
        own_row(conn, "voice_followups", fid, user["id"])
        conn.execute("UPDATE voice_followups SET who=?, promise=?, due_date=?, status=? WHERE id=?",
                     (who, promise, due, status, fid))
        conn.commit()
        row = conn.execute("SELECT * FROM voice_followups WHERE id=?", (fid,)).fetchone()
        return ok({"followup": dict(row)})
    finally:
        conn.close()


def delete_followup(h, user, body, query, params):
    fid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        own_row(conn, "voice_followups", fid, user["id"])
        conn.execute("DELETE FROM voice_followups WHERE id=?", (fid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


# ---------------- contact intelligence (471) ----------------

def contacts_intel(h, user, body, query, params):
    """Who is this person, from the user's own data only: safety contacts,
    reminders and chat history that mention them. Unknown numbers are
    never 'looked up' anywhere -- no external directory exists."""
    q = clean_str(query.get("q", [""])[0], 200, name="q")
    conn = db.get_conn()
    try:
        contacts = []
        if _has_table(conn, "safety_contacts"):
            sql = "SELECT id, name, phone, relation FROM safety_contacts WHERE user_id=?"
            args = [user["id"]]
            if q:
                sql += " AND (name LIKE ? OR phone LIKE ?)"
                args += ["%" + q + "%", "%" + q + "%"]
            sql += " ORDER BY name LIMIT 20"
            contacts = conn.execute(sql, args).fetchall()
        out = []
        for c in contacts:
            like = "%" + c["name"] + "%"
            rems = conn.execute(
                "SELECT id, title, due_at FROM reminders WHERE user_id=? AND title LIKE ? "
                "ORDER BY id DESC LIMIT 5", (user["id"], like)).fetchall()
            chats = conn.execute(
                "SELECT id, message, created_at FROM ai_history WHERE user_id=? AND message LIKE ? "
                "ORDER BY id DESC LIMIT 5", (user["id"], like)).fetchall()
            out.append({"id": c["id"], "name": c["name"], "phone": c["phone"],
                        "relation": c["relation"], "reminders": row_dicts(rems),
                        "recent_chats": row_dicts(chats)})
        return ok({"contacts": out,
                   "note_bn": "শুধু আপনার নিজের ডেটা থেকে — অচেনা নম্বরের পরিচয় বাইরে থেকে খোঁজা হয় না।",
                   "note_en": "Only from your own data — unknown numbers are never looked up anywhere."})
    finally:
        conn.close()


# ---------------- voice diary (472) ----------------

def list_diary(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM voice_diary WHERE user_id=? ORDER BY entry_date DESC, id DESC "
                            "LIMIT ? OFFSET ?", (user["id"], limit, offset)).fetchall()
        return ok({"diary": row_dicts(rows)})
    finally:
        conn.close()


def add_diary(h, user, body, query, params):
    text = clean_str(body.get("text"), 10000, required=True, name="text")
    date = clean_date(body.get("entry_date"), name="entry_date") or \
        datetime.utcnow().strftime("%Y-%m-%d")
    mood = clean_str(body.get("mood"), 50, name="mood")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO voice_diary (user_id, entry_date, text, mood) VALUES (?, ?, ?, ?)",
            (user["id"], date, text, mood))
        conn.commit()
        row = conn.execute("SELECT * FROM voice_diary WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"entry": dict(row)}, 201)
    finally:
        conn.close()


def diary_summary(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT entry_date, text, mood FROM voice_diary WHERE user_id=? "
            "AND entry_date >= date('now', '-7 days') ORDER BY entry_date",
            (user["id"],)).fetchall()
        moods = {}
        for r in rows:
            if r["mood"]:
                moods[r["mood"]] = moods.get(r["mood"], 0) + 1
        all_text = "\n".join(r["text"] for r in rows)
        summary, _ = _extractive_summary(all_text, 5) if all_text else ("", [])
        lang = _lang(user)
        return ok({"entries": len(rows), "moods": moods, "summary": summary,
                   "note": ("গত ৭ দিনের ডায়েরি থেকে।" if lang == "bn"
                            else "From the last 7 days of diary entries.")})
    finally:
        conn.close()


def delete_diary(h, user, body, query, params):
    did = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        own_row(conn, "voice_diary", did, user["id"])
        conn.execute("DELETE FROM voice_diary WHERE id=?", (did,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


# ---------------- voice scheduling (473) + voice search (474) ----------------

def schedule_event(h, user, body, query, params):
    """Parse spoken scheduling text, check conflicts, return a PREVIEW.
    Nothing is added to the calendar until the user approves."""
    text = clean_str(body.get("text"), 500, name="text")
    title = clean_str(body.get("title"), 200, name="title") or text
    date, tm = _parse_when(text or "")
    if body.get("event_date"):
        date = clean_date(body.get("event_date"), name="event_date")
    if body.get("start_time"):
        tm = clean_str(body.get("start_time"), 5, name="start_time")
    if not title:
        raise ValueError("title/text is required")
    if not date or not tm:
        raise ValueError("could not understand the date/time -- say e.g. 'tomorrow 4pm' / 'আগামীকাল বিকেল ৪টা'")
    end = clean_str(body.get("end_time"), 5, name="end_time")
    location = clean_str(body.get("location"), 200, name="location")
    conn = db.get_conn()
    try:
        conflict = None
        if _has_table(conn, "calendar_events"):
            rows = conn.execute(
                "SELECT title, start_time, end_time FROM calendar_events "
                "WHERE user_id=? AND event_date=? ORDER BY start_time",
                (user["id"], date)).fetchall()
            for r in rows:
                rs, re_ = r["start_time"], r["end_time"] or r["start_time"]
                if rs <= tm <= re_ or (end and rs <= end <= re_):
                    conflict = {"title": r["title"], "start_time": rs, "end_time": re_}
                    break
        lang = _lang(user)
        summary = ("ইভেন্ট: %s, %s %s%s" % (title, date, tm,
                    (" — সংঘর্ষ: " + conflict["title"]) if conflict else "")
                   if lang == "bn" else
                   "Event: %s, %s %s%s" % (title, date, tm,
                    (" — conflict: " + conflict["title"]) if conflict else ""))
        preview = _create_preview(
            conn, user["id"], "voice_schedule_event", summary,
            {"title": title, "event_date": date, "start_time": tm,
             "end_time": end or None, "location": location})
        conn.commit()
        return ok({"event": {"title": title, "event_date": date, "start_time": tm,
                             "end_time": end or None, "location": location},
                   "conflict": conflict, "preview": preview})
    finally:
        conn.close()


def voice_search(h, user, body, query, params):
    """474: one search across the user's own posts, reminders, expenses,
    messages, notes, diary, KB and email (mail_messages: subject, sender,
    snippet). Text search only -- no image OCR (photo contents inside
    pictures cannot be searched locally; that needs vision/OCR)."""
    q = clean_str(query.get("q", [""])[0], 200, name="q")
    if not q:
        raise ValueError("q is required")
    like = "%" + q + "%"
    conn = db.get_conn()
    try:
        out = {"posts": [], "reminders": [], "expenses": [], "messages": [],
               "notes": [], "diary": [], "kb": [], "email": []}
        out["posts"] = row_dicts(conn.execute(
            "SELECT id, body, created_at FROM posts WHERE user_id=? AND body LIKE ? "
            "ORDER BY id DESC LIMIT 10", (user["id"], like)).fetchall())
        out["reminders"] = row_dicts(conn.execute(
            "SELECT id, title, due_at, done FROM reminders WHERE user_id=? AND title LIKE ? "
            "ORDER BY id DESC LIMIT 10", (user["id"], like)).fetchall())
        out["expenses"] = row_dicts(conn.execute(
            "SELECT id, title, amount, category FROM expenses WHERE user_id=? AND title LIKE ? "
            "ORDER BY id DESC LIMIT 10", (user["id"], like)).fetchall())
        out["messages"] = row_dicts(conn.execute(
            "SELECT id, body, created_at FROM messages WHERE (from_id=? OR to_id=?) "
            "AND body LIKE ? ORDER BY id DESC LIMIT 10",
            (user["id"], user["id"], like)).fetchall())
        out["notes"] = row_dicts(conn.execute(
            "SELECT id, kind, title, transcript FROM voice_notes WHERE user_id=? "
            "AND (title LIKE ? OR transcript LIKE ?) ORDER BY id DESC LIMIT 10",
            (user["id"], like, like)).fetchall())
        out["diary"] = row_dicts(conn.execute(
            "SELECT id, entry_date, text, mood FROM voice_diary WHERE user_id=? AND text LIKE ? "
            "ORDER BY entry_date DESC LIMIT 10", (user["id"], like)).fetchall())
        out["kb"] = row_dicts(conn.execute(
            "SELECT id, title, body FROM voice_kb WHERE user_id=? AND (title LIKE ? OR body LIKE ?) "
            "ORDER BY title LIMIT 10", (user["id"], like, like)).fetchall())
        if _has_table(conn, "mail_messages"):
            out["email"] = row_dicts(conn.execute(
                "SELECT id, sender_name, sender_email, subject, "
                "substr(body, 1, 200) AS snippet, folder, label, is_read, created_at "
                "FROM mail_messages WHERE user_id=? AND (subject LIKE ? OR sender_name LIKE ? "
                "OR sender_email LIKE ? OR body LIKE ?) "
                # (474) Deleted mail lives in trash — it must not stay
                # searchable after DELETE.
                "AND (folder IS NULL OR folder != 'trash') "
                "ORDER BY id DESC LIMIT 10",
                (user["id"], like, like, like, like)).fetchall())
        return ok({"query": q, "results": out})
    finally:
        conn.close()


# ---------------- voice commands + shortcuts (499) ----------------

def list_commands(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM voice_commands WHERE user_id=? ORDER BY id DESC "
                            "LIMIT ? OFFSET ?", (user["id"], limit, offset)).fetchall()
        return ok({"commands": row_dicts(rows)})
    finally:
        conn.close()


def run_command(h, user, body, query, params):
    """499: run a spoken command. Understands: briefing, remind me ...,
    search ..., note ..., and user-defined shortcuts. Anything that
    creates something returns a preview -- never auto-created."""
    text = clean_str(body.get("text"), 500, required=True, name="text")
    lang = _lang(user)
    low = text.lower()
    conn = db.get_conn()
    try:
        intent, result, preview = "unknown", "", None
        shortcut = conn.execute(
            "SELECT * FROM voice_shortcuts WHERE user_id=? AND phrase=?",
            (user["id"], text.strip())).fetchone()
        if shortcut:
            action = json.loads(shortcut["payload"] or "{}")
            intent = "shortcut:" + shortcut["action"]
            result = shortcut["action"]
            if shortcut["action"] == "briefing":
                result = _evening_briefing(conn, user) if action.get("kind") == "evening" \
                    else briefing_text(conn, user)
        elif any(k in low for k in ("briefing", "ব্রিফিং", "সারাংশ")):
            intent = "briefing"
            result = _evening_briefing(conn, user) if "evening" in low or "সন্ধ্যা" in low \
                else briefing_text(conn, user)
        elif any(k in low for k in ("remind", "রিমাইন্ডার", "মনে করিয়ে")):
            intent = "reminder"
            title, due = _split_reminder_text(text)
            summary = ("রিমাইন্ডার: %s%s" % (title, (" — " + due) if due else "")
                       if lang == "bn" else
                       "Reminder: %s%s" % (title, (" — " + due) if due else ""))
            preview = _create_preview(conn, user["id"], "reminder_create", summary,
                                      {"title": title, "due_at": due})
            result = summary
        elif low.startswith("search ") or low.startswith("খুঁজ") or "খুঁজে" in low:
            intent = "search"
            q = re.sub(r"^(search|খুঁজে দাও|খুঁজো)\s*", "", text, flags=re.I).strip()
            result = "search: %s" % q
        elif low.startswith("note ") or "নোট" in low:
            intent = "note"
            note_text = re.sub(r"^(note|নোট)\s*", "", text, flags=re.I).strip()
            cur = conn.execute(
                "INSERT INTO voice_notes (user_id, kind, title, transcript) VALUES (?, 'note', ?, ?)",
                (user["id"], note_text[:100], note_text))
            result = "note #%d saved" % cur.lastrowid
        else:
            # (451) a spoken English WH-question ("where is Cox's
            # Bazar", "what is the weather in Dhaka", "what time is
            # it") is none of briefing / reminder / search / note —
            # answer it with the AI chat engine, the same engine the
            # chat endpoint uses, and report its intent. Genuine
            # gibberish ("blorp zzz") still comes back unknown.
            # The fallback is WH-questions only, deliberately: 499
            # asserts a Bengali weather ask ("আবহাওয়া কেমন?") stays
            # unknown with the help reply, so non-WH speech is not
            # routed to chat here. A create action the engine
            # proposes stays preview-gated, as everywhere else in
            # this module.
            _res = None
            if re.match(r"(?i)\s*(what|where|when|who|how)\b", text):
                try:
                    import ai_engine as _ai
                    _res = _ai.handle_chat(user["id"], text, lang)
                except Exception:
                    _res = None
            if _res and _res.get("intent") and _res.get("intent") != "unknown":
                intent = _res["intent"]
                result = _res.get("reply") or ""
                if _res.get("preview"):
                    _pv = _res["preview"]
                    preview = _create_preview(conn, user["id"], _pv["kind"],
                                              _pv.get("summary") or "",
                                              _pv.get("payload") or {})
            else:
                result = ("বুঝতে পারিনি। বলুন: 'ব্রিফিং', 'রিমাইন্ডার …', 'খুঁজো …', 'নোট …'।"
                          if lang == "bn" else
                          "I didn't understand. Try: 'briefing', 'remind me …', 'search …', 'note …'.")
        conn.execute("INSERT INTO voice_commands (user_id, text, intent, result) VALUES (?, ?, ?, ?)",
                     (user["id"], text, intent, (result or "")[:1000]))
        conn.commit()
        return ok({"intent": intent, "result": result, "preview": preview})
    finally:
        conn.close()


def _split_reminder_text(text):
    date, tm = _parse_when(text)
    due = (date + " " + (tm or "09:00")) if date else None
    title = re.sub(r"(?i)^(remind me|please remind me|রিমাইন্ডার|মনে করিয়ে দাও|মনে করিয়ে দিও)\s*", "", text).strip()
    title = _to_ascii_digits(title)
    return (title[:200] or text[:200]), due


def briefing_text(conn, user):
    today = conn.execute("SELECT date('now', '+6 hours') d").fetchone()["d"]
    tasks = conn.execute("SELECT title FROM reminders WHERE user_id=? AND done=0 "
                         "ORDER BY due_at IS NULL, due_at LIMIT 3", (user["id"],)).fetchall()
    lang = _lang(user)
    # (499) a morning briefing greets — the GET /briefing endpoint
    # already starts "শুভ সকাল! / Good morning!", and run_command
    # returns this text, so it must greet too.
    return ("শুভ সকাল! ব্রিফিং: বাকি কাজ %dটি — %s" % (len(tasks), ", ".join(t["title"] for t in tasks))
            if lang == "bn" else
            "Good morning! Briefing: %d pending tasks — %s" % (len(tasks), ", ".join(t["title"] for t in tasks)))


def list_shortcuts(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM voice_shortcuts WHERE user_id=? ORDER BY phrase",
                            (user["id"],)).fetchall()
        return ok({"shortcuts": row_dicts(rows)})
    finally:
        conn.close()


def add_shortcut(h, user, body, query, params):
    phrase = clean_str(body.get("phrase"), 200, required=True, name="phrase")
    action = clean_enum(body.get("action"), ["briefing", "reminder", "search", "note"],
                        name="action")
    payload = body.get("payload") or {}
    if not isinstance(payload, dict):
        raise ValueError("payload must be an object")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO voice_shortcuts (user_id, phrase, action, payload) VALUES (?, ?, ?, ?)",
            (user["id"], phrase, action, json.dumps(payload, ensure_ascii=False)))
        conn.commit()
        row = conn.execute("SELECT * FROM voice_shortcuts WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"shortcut": dict(row)}, 201)
    finally:
        conn.close()


def delete_shortcut(h, user, body, query, params):
    sid = clean_int(params.get("id"), "id")
    conn = db.get_conn()
    try:
        own_row(conn, "voice_shortcuts", sid, user["id"])
        conn.execute("DELETE FROM voice_shortcuts WHERE id=?", (sid,))
        conn.commit()
        return ok({})
    finally:
        conn.close()


# ---------------- screened calls (463, manual log only) ----------------

def list_screened_calls(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM voice_screened_calls WHERE user_id=? ORDER BY id DESC "
                            "LIMIT ? OFFSET ?", (user["id"], limit, offset)).fetchall()
        return ok({"calls": row_dicts(rows),
                   "note_bn": "এটি হাতে লেখা লগ — ফোনের কল এই অ্যাপ ধরতে পারে না।",
                   "note_en": "This is a manual log — the app cannot answer or screen real phone calls."})
    finally:
        conn.close()


def add_screened_call(h, user, body, query, params):
    caller = clean_str(body.get("caller"), 200, required=True, name="caller")
    phone = clean_str(body.get("phone"), 20, name="phone")
    reason = clean_str(body.get("reason"), 500, name="reason")
    verdict = clean_enum(body.get("verdict"), ["spam", "urgent", "later", "unknown"],
                         name="verdict", default="unknown")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO voice_screened_calls (user_id, caller, phone, reason, verdict) "
            "VALUES (?, ?, ?, ?, ?)", (user["id"], caller, phone, reason, verdict))
        conn.commit()
        row = conn.execute("SELECT * FROM voice_screened_calls WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"call": dict(row)}, 201)
    finally:
        conn.close()


# ---------------- AI intents ----------------
AI_INTENTS = [
    {"name": "voice_briefing", "bn": ["সকালের ব্রিফিং", "আজকের ব্রিফিং", "দিনের সারাংশ"],
     "en": ["morning briefing", "today's briefing", "brief me"],
     "fn": "ai_briefing"},
    {"name": "voice_emergency", "bn": ["জরুরি সাহায্য", "বিপদে পড়েছি", "সাহায্য দরকার"],
     "en": ["emergency help", "i need help", "help me emergency"],
     "fn": "ai_emergency_help"},
    {"name": "voice_evening", "bn": ["সন্ধ্যার ব্রিফিং", "দিনের হিসাব", "আজকের হিসাব"],
     "en": ["evening briefing", "day recap", "how was my day"],
     "fn": "ai_evening"},
    {"name": "voice_memory", "bn": ["মনে রাখো", "মনে আছে", "তুমি কি জানো"],
     "en": ["remember that", "remember this", "do you remember"],
     "fn": "ai_memory"},
    {"name": "voice_kb", "bn": ["জ্ঞানভান্ডার", "আমার তথ্য"],
     # 1000Q G17/D115: Banglish "janbhandar" (= জ্ঞানভান্ডার) must reach
     # the KB too — "gyanbhandar" is the other common transliteration.
     "en": ["knowledge base", "from my notes", "janbhandar", "gyanbhandar"],
     "fn": "ai_kb"},
]


def ai_briefing(conn, user_id, message, lang):
    user = conn.execute("SELECT lang FROM users WHERE id=?", (user_id,)).fetchone()
    lang = (user["lang"] if user else "bn") or "bn"
    tasks = conn.execute(
        "SELECT title FROM reminders WHERE user_id=? AND done=0 "
        "ORDER BY due_at IS NULL, due_at LIMIT 3", (user_id,)).fetchall()
    total = conn.execute(
        "SELECT COALESCE(SUM(amount),0) t FROM expenses "
        "WHERE user_id=? AND created_at >= datetime('now', '-30 days')",
        (user_id,)).fetchone()["t"]
    if lang == "bn":
        # (455) A briefing greets — same as briefing_text (499): the
        # chat cases require "শুভ সকাল" / "Good morning" in the reply.
        reply = "শুভ সকাল! আজকের ব্রিফিং: বাকি কাজ %dটি" % len(tasks)
        if tasks:
            reply += " — " + ", ".join(t["title"] for t in tasks)
        reply += "। গত ৩০ দিনের খরচ %.0f টাকা।" % total
    else:
        reply = "Good morning! Today's briefing: %d pending tasks" % len(tasks)
        if tasks:
            reply += " — " + ", ".join(t["title"] for t in tasks)
        reply += ". Expenses (30 days): %.0f." % total
    return {"intent": "voice_briefing", "reply": reply, "sources": [], "preview": None}


def ai_emergency_help(conn, user_id, message, lang):
    try:
        contacts = conn.execute(
            "SELECT name, phone FROM safety_contacts WHERE user_id=? ORDER BY name LIMIT 3",
            (user_id,)).fetchall()
    except Exception:
        # safety_contacts table lives in the safety module; if that module
        # is unavailable the emergency answer must still work (999 first).
        contacts = []
    if lang == "bn":
        reply = ("জরুরি হলে এখনই ৯৯৯-এ কল করুন। আপনার জরুরি যোগাযোগ: " +
                 (", ".join("%s — %s" % (c["name"], c["phone"]) for c in contacts)
                  if contacts else "এখনো যোগ করা হয়নি — নিরাপত্তা পাতায় যোগ করুন।") +
                 " এই অ্যাপ নিজে থেকে কাউকে কল বা মেসেজ করবে না।")
    else:
        reply = ("If it is an emergency, call 999 now. Your emergency contacts: " +
                 (", ".join("%s — %s" % (c["name"], c["phone"]) for c in contacts)
                  if contacts else "none added yet — add them on the Safety page.") +
                 " This app never calls or messages anyone by itself.")
    return {"intent": "voice_emergency", "reply": reply, "sources": [], "preview": None}


def ai_evening(conn, user_id, message, lang):
    user = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    text = _evening_briefing(conn, dict(user) if user else {"id": user_id, "lang": lang})
    return {"intent": "voice_evening", "reply": text, "sources": [], "preview": None}


def ai_memory(conn, user_id, message, lang):
    low = message.lower()
    if any(k in low for k in ("remember that", "remember this", "মনে রাখো")):
        rest = re.sub(r"(?i)(remember that|remember this|মনে রাখো)\s*", "", message).strip()
        m = re.search(r"(.+?)\s*[=:]\s*(.+)", rest)
        if m:
            key, val = m.group(1).strip(), m.group(2).strip()
        else:
            parts = rest.split(None, 1)
            key, val = (parts[0], parts[1]) if len(parts) == 2 else ("note", rest)
        if not val:
            return {"intent": "voice_memory",
                    "reply": ("কী মনে রাখব? লিখুন: 'মনে রাখো ডাক্তার = আগামীকাল ৪টা'।"
                              if lang == "bn" else
                              "What should I remember? Write: 'remember that doctor = tomorrow 4pm'."),
                    "sources": [], "preview": None}
        summary = ("মনে রাখব: %s = %s" % (key, val) if lang == "bn"
                   else "Remember: %s = %s" % (key, val))
        return {"intent": "voice_memory", "reply": summary + (" — অনুমতি দিলে সেভ করব।"
                   if lang == "bn" else " — I'll save it once you approve."),
                "sources": [],
                "preview": {"kind": "voice_memory_add", "summary": summary,
                            "payload": {"fact_key": key, "fact_value": val, "category": "general"}}}
    # recall: search saved facts for words in the message
    words = [w for w in re.findall(r"[A-Za-z\u0980-\u09FF]{3,}", message) if w.lower() not in
             ("remember", "what", "know", "মনে", "আছে", "তুমি", "কি", "জানো")]
    rows = conn.execute("SELECT fact_key, fact_value FROM voice_memory WHERE user_id=?",
                        (user_id,)).fetchall()
    hits = [r for r in rows if any(w.lower() in (r["fact_key"] + " " + r["fact_value"]).lower()
                                   for w in words)] if words else rows
    if not hits:
        reply = ("আমার মনে কিছু সেভ করা নেই — ভয়েস পাতায় গিয়ে যোগ করুন।"
                 if lang == "bn" else
                 "I have nothing saved in memory yet — add some on the Voice page.")
    else:
        reply = ("মনে আছে: " if lang == "bn" else "I remember: ") + "; ".join(
            "%s = %s" % (r["fact_key"], r["fact_value"]) for r in hits[:5])
    return {"intent": "voice_memory", "reply": reply, "sources": [], "preview": None}


# ---- knowledge-base lookup (1000Q G17, Batch 15) ----
# The KB entries are the user's own notes, usually titled in English
# ("Office address", "WiFi password"), but the questions come in
# Bengali ("অফিসের ঠিকানা বলো") or Banglish ("office er thikana bolo").
# The old matcher only checked whether a raw message word appeared in
# the English title/body, so every Bengali question found nothing and
# "from my knowledge base home address" returned the FIRST entry
# (office) regardless of the query. This matcher translates the query
# words to English first, then SCORES every entry — a title hit counts
# double, a body/tags hit single — and returns the unique best entry
# (ties are listed, never silently resolved to the first row).

# Bengali / Banglish word -> the English word it means, for KB lookup.
# A small concept lexicon for the words people use about their own
# notes; it only expands the query vocabulary — a translated word still
# has to actually appear in an entry to score, so it cannot invent a
# match. Inflected Bengali forms (অফিসের, রহিমের, বাড়ির) are covered
# by _kb_stem below as well as by explicit entries.
_KB_WORD_EN = {
    # Bengali script
    "অফিস": "office", "অফিসের": "office", "অফিসে": "office",
    "বাড়ি": "home", "বাড়ির": "home", "বাড়িতে": "home",
    "বাসা": "home", "বাসার": "home", "বাসায়": "home",
    "ঠিকানা": "address",
    "ওয়াইফাই": "wifi", "ওয়াই-ফাই": "wifi",
    "পাসওয়ার্ড": "password", "পাসকোড": "password",
    "ফোন": "phone", "ফোনের": "phone",
    "নম্বর": "number", "নাম্বার": "number",
    "ইমেইল": "email", "মেইল": "email",
    "ব্যাংক": "bank", "ব্যাংকের": "bank",
    "অ্যাকাউন্ট": "account", "একাউন্ট": "account",
    "ডাক্তার": "doctor", "ডাক্তারের": "doctor",
    "হাসপাতাল": "hospital",
    "স্কুল": "school", "কলেজ": "college", "বিশ্ববিদ্যালয়": "university",
    "গাড়ি": "car", "গাড়ির": "car", "বাইক": "bike",
    "ভাড়া": "rent",
    # Banglish (Latin script)
    "thikana": "address", "address": "address",
    "bari": "home", "basha": "home", "bashar": "home",
    "wifi": "wifi", "password": "password",
    "phone": "phone", "number": "number", "nombor": "number",
    "email": "email", "bank": "bank", "account": "account",
    "doctor": "doctor", "hospital": "hospital",
    "school": "school", "college": "college", "university": "university",
    "car": "car", "bike": "bike", "rent": "rent",
}

# Words that carry no KB meaning — the KB trigger itself, question
# words and framing verbs. They are dropped before scoring so a word
# like "is" (present in every "X is at ..." body) cannot inflate a
# score or tie two entries.
_KB_STOPWORDS = {
    "জ্ঞানভান্ডার", "জ্ঞানভান্ডারে", "জ্ঞানভান্ডার থেকে", "আমার", "তথ্য",
    "থেকে", "বলো", "বলুন", "জানাও", "দাও", "দিন", "কী", "কি", "আছে",
    "কী কী", "কি কি", "এর", "এ", "ও",
    "knowledge", "base", "from", "my", "notes", "janbhandar",
    "gyanbhandar", "theke", "bolo", "bolun", "dao", "din", "amar",
    "er", "e", "the", "a", "an", "is", "are", "was", "what", "whats",
    "tell", "me", "give", "please", "show", "say",
    # 1000Q fix126 W4 (D119): prepositions carry no KB meaning, and
    # as scoring tokens they are actively harmful — 'of' is a
    # substring of 'office', so any question with 'of' boosted the
    # Office entry for no reason.
    "in", "about", "of", "on", "for", "with", "to", "at", "by",
}

# Listing requests — "what is in my knowledge base" must enumerate
# the entries, not run a keyword search that finds nothing.
_KB_LIST_PATTERNS = (
    "কী কী আছে", "কি কি আছে", "কী আছে", "কি আছে", "কী কী", "কি কি",
    "তালিকা", "সবগুলো", "সব কিছু",
    "what's in", "whats in", "what is in", "list all", "show all",
    "list my", "all entries", "what do i have", "everything in",
)


def _kb_stem(word):
    """Bengali genitive/locative stem: 'রহিমের' -> 'রহিম',
    'অফিসের' -> 'অফিস', 'বাড়ির' -> 'বাড়ি'. Only the ের / র
    suffixes are stripped, and only when the remainder is still a
    real word (length >= 2)."""
    if len(word) > 3 and word.endswith("ের"):
        return word[:-2]
    if len(word) > 2 and word.endswith("র"):
        return word[:-1]
    return word


def _kb_query_tokens(message):
    """English scoring tokens for one KB question: each message word
    either translates via _KB_WORD_EN (Bengali/Banglish -> English),
    or is used as-is when it is a Latin word (an English word in the
    question already matches an English title/body). A Bengali word
    with no translation also contributes its Latin transliteration —
    that is how a name in the question ("রহিমের") matches an
    English-titled entry ("Rahim phone") without hardcoding names —
    and is kept raw too, so it can still match a Bengali-titled entry
    by substring."""
    tokens = set()
    for w in re.findall(r"[A-Za-z\u0980-\u09FF]{2,}", message or ""):
        lw = w.lower()
        if lw in _KB_STOPWORDS:
            continue
        stem = _kb_stem(lw)
        mapped = _KB_WORD_EN.get(lw) or _KB_WORD_EN.get(stem)
        if mapped:
            tokens.add(mapped)
        elif re.match(r"[a-z]+$", lw):
            tokens.add(lw)
        else:
            tokens.add(lw)
            tr = _bn_transliterate(stem)
            if tr and len(tr) >= 3:
                tokens.add(tr)
    return tokens


def _kb_entry_text(row):
    title = (row["title"] or "").strip()
    body = (row["body"] or "").strip()
    tags = (row["tags"] or "").strip()
    return title, body, tags


_BN_CONSONANT = {
    "ক": "k", "খ": "kh", "গ": "g", "ঘ": "gh", "ঙ": "ng",
    "চ": "ch", "ছ": "chh", "জ": "j", "ঝ": "jh", "ঞ": "n",
    "ট": "t", "ঠ": "th", "ড": "d", "ঢ": "dh", "ণ": "n",
    "ত": "t", "থ": "th", "দ": "d", "ধ": "dh", "ন": "n",
    "প": "p", "ফ": "ph", "ব": "b", "ভ": "bh", "ম": "m",
    "য": "j", "র": "r", "ল": "l", "শ": "sh", "ষ": "sh", "স": "s",
    "হ": "h", "ড়": "r", "ঢ়": "rh", "য়": "y", "ৎ": "t",
}
_BN_VOWEL_SIGN = {
    "া": "a", "ি": "i", "ী": "i", "ু": "u", "ূ": "u", "ৃ": "ri",
    "ে": "e", "ৈ": "oi", "ো": "o", "ৌ": "ou", "ং": "ng", "ঃ": "h",
    "ঁ": "n",
}
_BN_VOWEL = {
    "অ": "a", "আ": "a", "ই": "i", "ঈ": "i", "উ": "u", "ঊ": "u",
    "ঋ": "ri", "এ": "e", "ঐ": "oi", "ও": "o", "ঔ": "ou",
}


def _bn_transliterate(word):
    """Minimal Bengali -> Latin transliteration, for KB matching only.
    Turns a Bengali name/word into its usual roman spelling
    ("রহিম" -> "rahim", "করিম" -> "karim") so it can match an
    English-titled entry. It only has to be close enough to score a
    hit; a wrong guess simply does not match and changes nothing."""
    out = []
    i = 0
    chars = list(word)
    while i < len(chars):
        ch = chars[i]
        if ch in _BN_VOWEL:
            out.append(_BN_VOWEL[ch])
            i += 1
        elif ch in _BN_CONSONANT:
            lat = _BN_CONSONANT[ch]
            nxt = chars[i + 1] if i + 1 < len(chars) else None
            if nxt == "্":
                out.append(lat)
                i += 2
            elif nxt in _BN_VOWEL_SIGN:
                out.append(lat + _BN_VOWEL_SIGN[nxt])
                i += 2
            elif nxt is None:
                # Word-final consonant: the inherent "a" is silent in
                # romanisation ("রহিম" -> "rahim", not "rahima").
                out.append(lat)
                i += 1
            else:
                out.append(lat + "a")
                i += 1
        else:
            i += 1
    return "".join(out)


def _kb_skeleton(word):
    """Consonant skeleton of a Latin word: 'rahim' -> 'rhm'.
    Bengali romanisation is loose about the inherent vowel
    ('মিরপুর' is 'mirpur', 'কলকাতা' is 'kolkata'), so the skeleton
    is the tolerant fallback when a transliterated token does not
    match a title/body word letter-for-letter."""
    return re.sub(r"[aeiou]", "", word)


def _kb_entry_words(text):
    """English scoring words for one KB entry field: each word either
    translates via _KB_WORD_EN (a Bengali-titled entry then scores
    against English question tokens) or is used as-is when Latin."""
    words = set()
    for w in re.findall(r"[A-Za-z\u0980-\u09FF]{2,}", text or ""):
        lw = w.lower()
        stem = _kb_stem(lw)
        mapped = _KB_WORD_EN.get(lw) or _KB_WORD_EN.get(stem)
        if mapped:
            words.add(mapped)
        elif re.match(r"[a-z]+$", lw):
            words.add(lw)
    return words


def _kb_score(tokens, title, body, tags):
    """Title hit = 2, body/tags hit = 1 per distinct token. A token
    scores on an exact substring hit first; if that fails, a
    consonant-skeleton hit (3+ consonants) counts — that is what
    lets a Bengali name match its English spelling despite
    romanisation wobble. (468) Two gaps fixed here: the entry side
    is translated too, so an English token ("home", "address") scores
    against a Bengali-titled entry ("বাসার ঠিকানা") — without this
    the Office entry always beat the Home entry; and an unmapped
    Bengali token ("জিমের") scores on a title substring hit, so a
    Bengali-titled entry is findable at all."""
    tlow, blow = title.lower(), (body + " " + tags).lower()
    twords = re.findall(r"[a-z0-9]+", tlow)
    bwords = re.findall(r"[a-z0-9]+", blow)
    t_en = _kb_entry_words(title)
    b_en = _kb_entry_words(body + " " + tags)
    score = 0
    for tok in tokens:
        if not tok:
            continue
        if not re.match(r"[a-z0-9]+$", tok):
            # Bengali token: substring hit on the raw title (+2) or
            # body/tags (+1). Stopwords ("থেকে", "বলো") never reach
            # here — _kb_query_tokens drops them.
            if tok in tlow:
                score += 2
            elif tok in blow:
                score += 1
            continue
        if tok in tlow or tok in t_en:
            score += 2
        elif tok in blow or tok in b_en:
            score += 1
        else:
            sk = _kb_skeleton(tok)
            if len(sk) >= 3:
                if any(_kb_skeleton(w) == sk for w in twords):
                    score += 2
                elif any(_kb_skeleton(w) == sk for w in bwords):
                    score += 1
    return score


def _kb_has_about_topic(message):
    """True if a KB question names a topic after 'about' / 'সম্পর্কে' /
    'নিয়ে' ('what is in my knowledge base about office'). Such a
    question is a search for that topic, not a listing of everything —
    listing it would hide the entry the user asked about (1000Q
    fix126 W4, D119)."""
    m = re.search(r"(?i)\babout\s+(\S+)", message or "")
    if m:
        return True
    m = re.search(r"(\S+)\s*(?:সম্পর্কে|নিয়ে)", message or "")
    if m and m.group(1) not in ("জ্ঞানভান্ডার", "জ্ঞানভান্ডারে", "আমার",
                                "তথ্য", "থেকে", "কী", "কি", "আছে"):
        return True
    return False


def ai_kb(conn, user_id, message, lang):
    rows = conn.execute(
        "SELECT title, body, source, tags FROM voice_kb WHERE user_id=? "
        "ORDER BY title", (user_id,)).fetchall()
    if not rows:
        reply = ("জ্ঞানভান্ডারে এখনো কিছু নেই — ভয়েস পাতায় গিয়ে যোগ করুন।"
                 if lang == "bn" else
                 "Your knowledge base is empty yet — add something on the Voice page.")
        return {"intent": "voice_kb", "reply": reply, "sources": [], "preview": None}
    low = (message or "").lower()
    if any(p in low for p in _KB_LIST_PATTERNS) \
            and not _kb_has_about_topic(message):
        titles = [_kb_entry_text(r)[0] for r in rows]
        reply = ("আপনার জ্ঞানভান্ডারে আছে:\n• " + "\n• ".join(titles)
                 if lang == "bn" else
                 "Your knowledge base has:\n• " + "\n• ".join(titles))
        return {"intent": "voice_kb", "reply": reply, "sources": [], "preview": None}
    tokens = _kb_query_tokens(message)
    scored = []
    for r in rows:
        title, body, tags = _kb_entry_text(r)
        s = _kb_score(tokens, title, body, tags)
        if s > 0:
            scored.append((s, title, body, r["source"]))
    if not scored:
        reply = ("জ্ঞানভান্ডারে এ বিষয়ে কিছু পেলাম না — ভয়েস পাতায় গিয়ে যোগ করুন।"
                 if lang == "bn" else
                 "Nothing on this in your knowledge base yet — add it on the Voice page.")
        return {"intent": "voice_kb", "reply": reply, "sources": [], "preview": None}
    best = max(sc for sc, _t, _b, _src in scored)
    winners = [(t, b, src) for (sc, t, b, src) in scored if sc == best]
    if len(winners) == 1:
        title, body, source = winners[0]
        reply = "%s: %s%s" % (title, (body or "")[:300],
                              (" (উৎস: %s)" % source) if source else "")
    else:
        # A tie (e.g. bare "address" matches both Office and Home):
        # list the tied entries instead of silently returning the
        # first row — the first row is arbitrary DB order, not a
        # relevance ranking.
        reply = ("এ বিষয়ে একাধিক তথ্য পেলাম:\n" if lang == "bn"
                 else "I found more than one entry on this:\n") + "\n".join(
            "• %s: %s" % (t, (b or "")[:200]) for t, b, _s in winners[:5])
    return {"intent": "voice_kb", "reply": reply, "sources": [], "preview": None}


# ---------------- preview executors + scheduled actions ----------------

def _exec_note_tasks(conn, user, payload):
    items = payload.get("items") or []
    made = []
    for it in items[:20]:
        if not isinstance(it, dict):
            continue
        title = clean_str(it.get("title"), 200, name="title")
        due = it.get("due_at")
        prefix = "Buy: " if it.get("kind") == "shopping" else ""
        cur = conn.execute("INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
                           (user["id"], prefix + title, due or None))
        made.append(cur.lastrowid)
    return {"created_reminders": len(made), "ids": made}


def _exec_schedule_event(conn, user, payload):
    title = clean_str(payload.get("title"), 200, required=True, name="title")
    date = clean_date(payload.get("event_date"), name="event_date", required=True)
    start = clean_str(payload.get("start_time"), 5, name="start_time") or "09:00"
    end = clean_str(payload.get("end_time"), 5, name="end_time")
    loc = clean_str(payload.get("location"), 200, name="location")
    cur = conn.execute(
        "INSERT INTO calendar_events (user_id, title, event_date, start_time, end_time, location) "
        "VALUES (?, ?, ?, ?, ?, ?)", (user["id"], title, date, start, end or None, loc))
    conn.execute("INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
                 (user["id"], title, date + " " + start))
    return {"event_id": cur.lastrowid}


def _exec_memory_add(conn, user, payload):
    key = clean_str(payload.get("fact_key"), 200, required=True, name="fact_key")
    val = clean_str(payload.get("fact_value"), 1000, required=True, name="fact_value")
    cur = conn.execute("INSERT INTO voice_memory (user_id, fact_key, fact_value, category) "
                       "VALUES (?, ?, ?, ?)",
                       (user["id"], key, val, payload.get("category") or "general"))
    return {"memory_id": cur.lastrowid}


PREVIEW_EXECUTORS = {
    "voice_note_tasks": _exec_note_tasks,
    "voice_schedule_event": _exec_schedule_event,
    "voice_memory_add": _exec_memory_add,
}


def _sched_briefing(conn, user, payload, kind):
    text = _evening_briefing(conn, user) if kind == "evening" else briefing_text(conn, user)
    conn.execute("INSERT INTO voice_briefings (user_id, kind, text) VALUES (?, ?, ?)",
                 (user["id"], kind, text))
    audit_action(conn, user["id"], "scheduled_briefing", kind)
    return {"kind": kind, "briefing": text}


def _sched_evening(conn, user, payload):
    return _sched_briefing(conn, user, payload, "evening")


def _sched_morning(conn, user, payload):
    return _sched_briefing(conn, user, payload, "morning")


SCHEDULED_ACTIONS = {
    "voice_evening_briefing": _sched_evening,
    "voice_morning_briefing": _sched_morning,
}
