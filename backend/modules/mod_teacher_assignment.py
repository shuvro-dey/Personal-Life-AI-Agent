"""Teacher-assignment pipeline — auto-PREPARE, never auto-send.

Agentic flow (Shuvro, 2026-12-06): a teacher's assignment mail arrives
-> the attachment is read -> an assignment is composed from its topic
-> Word + PDF files are built -> an ``email_send`` preview waits in the
Email approval queue with the two per-assignment choices (review /
auto-send). The user never chats or asks to trigger it; sending still
needs the user's explicit choice on that queue card.

Entry points (called by email_connect.py — the POST
/api/email/make-assignment route and the "make assignment" automation
rule — both share one core, so both paths notify identically):

- ``process_assignment_mail(conn, user, account, message, lang)`` —
  ``message`` is a freshly parsed mail dict (parse_message shape, with
  ``uid`` and, after storing, ``id``).
- ``make_assignment_for_message(conn, user, account, message_row, lang)``
  — ``message_row`` is a row/dict from the ``email_messages`` table.

Attachment contract (implemented by email_connect.py): each attachment
is ``{"name", "size", "stored": "/uploads/<hex>.<ext>" | null,
"kind": "pdf"|"docx"|"txt"|"md"|"other", "error": ...}``. Only a stored
file on the allow-list can be read; anything else is an honest failure,
never faked content.

Composition reuses the AI Assistant's own file-upload path:
``ai_engine.handle_chat(user_id, ..., lang="en", attachment_text=...,
attachment_name=...)`` — the same ``_build_assignment_from_file``
composition the Assistant produces — with a direct
``_build_assignment_from_file`` retry if the public entry returns no
document. Documents are ENGLISH ONLY, no sources shown in them.

On success the pipeline also creates a ``notifications`` row
(kind ``assignment_ready``) in the SAME success path as the preview.
If the notification insert itself fails, the preview still stands:
the failure is caught, written to the audit log, and the token is
still returned.

Reason codes for the ``assignment_failed`` preview:
``no_readable_attachment`` / ``empty_text`` / ``generation_failed``.
"""
import io
import json
import os
import re
import secrets
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parseaddr

import ai_engine
import db
import email_connect
from modules import mod_docgen, mod_docs

META = {
    "slug": "teacher_assignment",
    "title_bn": "শিক্ষকের অ্যাসাইনমেন্ট",
    "title_en": "Teacher Assignment",
    "group_bn": "কাজ",
    "group_en": "Work",
    "icon": "📝",
    "features": [],
}

TABLES = []
ROUTES = []

__all__ = ["process_assignment_mail", "make_assignment_for_message",
           "make_assignment_from_blc",
           "create_assignment_ready_notification",
           "create_blc_assignment_ready_notification"]

# Preview lives a day, not an hour: the user may only open Email hours
# after the mail arrived, and a 1h expiry would silently kill the draft.
PREVIEW_TTL_HOURS = 24
MIN_TEXT_CHARS = 50

# Allow-listed attachment kinds, in pick order: Word/PDF first.
_PICK_RANK = {"docx": 0, "pdf": 1, "txt": 2, "md": 3}

_APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPLOAD_DIR = os.path.join(_APP_DIR, "uploads")


# ---------------------------------------------------------------- helpers

def _utc_now_str():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _save_upload_file(data, ext):
    """Mirror of server.save_upload: random hex name under app/uploads/.
    Returns (url, path). server.py is never imported (it is the HTTP
    layer); the naming rule is duplicated here on purpose."""
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    name = secrets.token_hex(16) + "." + ext
    path = os.path.join(UPLOAD_DIR, name)
    with open(path, "wb") as f:
        f.write(data)
    return "/uploads/" + name, path


def _docx_text(data):
    """Text of a .docx (stdlib zipfile + word/document.xml): the text
    runs of each paragraph, paragraphs separated by newlines. Same
    extraction server._ai_docx_text uses for Assistant uploads."""
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except Exception:
        raise ValueError("not a Word (.docx) file")
    try:
        xml = zf.read("word/document.xml")
    except KeyError:
        raise ValueError("not a Word (.docx) file")
    _w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    root = ET.fromstring(xml)
    out = []
    for p in root.iter(_w + "p"):
        line = "".join(t.text or "" for t in p.iter(_w + "t")).strip()
        if line:
            out.append(line)
    return "\n".join(out)


def _extract_attachment_text(data, kind):
    if kind == "pdf":
        return mod_docs._extract_pdf_text(data)
    if kind == "docx":
        return _docx_text(data)
    return data.decode("utf-8", "replace")


def _normalise_text(text):
    text = re.sub(r"[ \t]+", " ", text or "").strip()
    return re.sub(r"\n{3,}", "\n\n", text)


def _safe_filename(topic, ext):
    safe = re.sub(r"[^A-Za-z0-9 _.\-]", "", topic or "").strip()
    safe = (safe.replace(" ", "_") or "Assignment")[:60]
    return "Assignment_%s.%s" % (safe, ext)


def _attachments_of(message):
    """Attachment list from a parse_message dict or an email_messages
    row (where attachments is a JSON string). Never raises."""
    atts = message.get("attachments") if isinstance(message, dict) else None
    if isinstance(atts, str):
        try:
            atts = json.loads(atts or "[]")
        except ValueError:
            atts = []
    if not isinstance(atts, list):
        return []
    return [a for a in atts if isinstance(a, dict)]


def _attachment_kind(att):
    kind = (att.get("kind") or "").lower()
    if kind in _PICK_RANK:
        return kind
    ext = os.path.splitext(att.get("name") or "")[1].lower().lstrip(".")
    return ext if ext in _PICK_RANK else "other"


def _resolve_stored(stored):
    """'/uploads/<hex>.<ext>' -> absolute path under app/uploads/, or
    None. The basename guard stops a crafted stored value escaping
    the uploads dir; a missing file is not readable."""
    if not isinstance(stored, str) or not stored:
        return None
    name = os.path.basename(stored)
    if not name or ".." in name or "/" in name or "\\" in name:
        return None
    path = os.path.join(UPLOAD_DIR, name)
    return path if os.path.isfile(path) else None


def _pick_attachment(atts):
    """First READABLE allow-listed stored file, Word/PDF preferred.
    Returns (att, path, kind) or None."""
    cands = []
    for idx, att in enumerate(atts):
        kind = _attachment_kind(att)
        if kind not in _PICK_RANK:
            continue
        path = _resolve_stored(att.get("stored"))
        if path is None:
            continue
        cands.append((_PICK_RANK[kind], idx, att, path, kind))
    if not cands:
        return None
    cands.sort(key=lambda c: (c[0], c[1]))
    _r, _i, att, path, kind = cands[0]
    return att, path, kind


def _message_id(conn, account_id, message):
    """Stable id for dedupe: the stored email_messages id when known,
    else a lookup by (account_id, uid), else the uid itself."""
    mid = message.get("id")
    if isinstance(mid, int):
        return mid
    uid = message.get("uid")
    if account_id and uid:
        try:
            row = conn.execute(
                "SELECT id FROM email_messages WHERE account_id=? AND uid=?",
                (account_id, str(uid))).fetchone()
            if row is not None:
                return row["id"]
        except Exception:
            pass
    return uid


def _find_existing_preview(conn, user_id, message_id):
    """Pending OR executed preview already made for this message.
    Returns (kind, token) — kind is "email_send" (success) or
    "assignment_failed" (honest failure) — or None. An email_send
    preview wins over a failed one if both exist (should not happen
    once a failed preview expires on retry success). Payloads are
    parsed in Python — message_id lives inside JSON text, not a
    column."""
    if message_id is None:
        return None
    rows = conn.execute(
        "SELECT token, kind, payload FROM ai_previews "
        "WHERE user_id=? AND kind IN ('email_send', 'assignment_failed') "
        "AND status IN ('pending', 'executed')",
        (user_id,)).fetchall()
    failed = None
    for row in rows:
        try:
            payload = json.loads(row["payload"] or "{}")
        except ValueError:
            continue
        if payload.get("message_id") == message_id:
            if row["kind"] == "email_send":
                return ("email_send", row["token"])
            if failed is None:
                failed = ("assignment_failed", row["token"])
    return failed


def _failed_preview(conn, user_id, account_id, message_id, to_addr,
                    subject, topic, reason, detail, lang):
    """Honest failure: a queue item that says what went wrong, in the
    user's language. No assignment is ever faked. Returns the token."""
    if lang == "bn":
        if reason == "no_readable_attachment":
            summary = ("অ্যাসাইনমেন্ট তৈরি হয়নি: %s — পড়ার মতো কোনো "
                       "ফাইল পাওয়া যায়নি।" % (subject or ""))
        elif reason == "empty_text":
            summary = ("অ্যাসাইনমেন্ট তৈরি হয়নি: %s — ফাইলে পড়ার মতো "
                       "কোনো লেখা নেই।" % (subject or ""))
        else:
            summary = ("অ্যাসাইনমেন্ট তৈরি হয়নি: %s — বিষয় বা লেখা "
                       "থেকে অ্যাসাইনমেন্ট সাজানো যায়নি।" % (subject or ""))
    else:
        if reason == "no_readable_attachment":
            summary = ("Assignment not made: %s — no readable file "
                       "was attached." % (subject or ""))
        elif reason == "empty_text":
            summary = ("Assignment not made: %s — the file has no "
                       "readable text in it." % (subject or ""))
        else:
            summary = ("Assignment not made: %s — the assignment "
                       "could not be composed from the file." % (subject or ""))
    payload = {"account_id": account_id, "message_id": message_id,
               "to": to_addr, "subject": subject, "topic": topic,
               "reason": reason, "detail": detail}
    token = email_connect._create_preview(
        conn, user_id, "assignment_failed", summary, payload,
        ttl_hours=PREVIEW_TTL_HOURS)
    conn.commit()
    return token


def create_assignment_ready_notification(conn, user_id, topic,
                                         teacher_label, token,
                                         message_id):
    """Insert the 'assignment is ready' notification. Returns the new
    row id. Raises on failure — the caller catches it so a notification
    failure never kills the preview."""
    title = "Your assignment is ready — %s" % topic
    body = ("Your assignment on %s from %s is ready in Email — "
            "review it there, or send it to your teacher automatically."
            % (topic, teacher_label or "your teacher"))
    ref_mid = message_id if isinstance(message_id, int) else None
    cur = conn.execute(
        "INSERT INTO notifications (user_id, kind, title, body, link, "
        "ref_token, ref_message_id, is_read) VALUES (?, ?, ?, ?, ?, ?, ?, 0)",
        (user_id, "assignment_ready", title, body, "#/email", token,
         ref_mid))
    return cur.lastrowid


def create_blc_assignment_ready_notification(conn, user_id, topic,
                                             course_name, token):
    """Same title/body shape as create_assignment_ready_notification,
    but for a BLC assignment: the link points at the BLC page
    ("#/blc") and the source is the course, not a teacher's mail.
    Returns the new row id."""
    title = "Your assignment is ready — %s" % topic
    body = ("Your assignment on %s from %s is ready in BLC — "
            "review it there and upload the files to BLC yourself."
            % (topic, course_name or "your course"))
    cur = conn.execute(
        "INSERT INTO notifications (user_id, kind, title, body, link, "
        "ref_token, ref_message_id, is_read) VALUES (?, ?, ?, ?, ?, ?, ?, 0)",
        (user_id, "assignment_ready", title, body, "#/blc", token,
         None))
    return cur.lastrowid


def _find_existing_blc_preview(conn, user_id, cmid):
    """Pending blc_assignment preview already made for this cmid, or
    None. Payloads are parsed in Python — cmid lives inside JSON
    text, not a column."""
    if cmid is None:
        return None
    rows = conn.execute(
        "SELECT token, payload FROM ai_previews "
        "WHERE user_id=? AND kind='blc_assignment' AND status='pending'",
        (user_id,)).fetchall()
    for row in rows:
        try:
            payload = json.loads(row["payload"] or "{}")
        except ValueError:
            continue
        if payload.get("cmid") == cmid:
            return row["token"]
    return None


def make_assignment_from_blc(conn, user, account_id, brief, lang):
    """BLC path (2026-12-08): build an assignment from a BLC
    assignment brief. brief = {cmid, course_name, title, due_at,
    description} as returned by blc_connect._live_brief.

    Reuses _compose_assignment + mod_docgen Word/PDF + _save_upload_file
    (the same (d)/(e) core steps as _core), then creates an
    ai_previews row kind "blc_assignment" (TTL 24h; a pending preview
    with the same cmid blocks duplicates) and a notifications row
    kind "assignment_ready" linking to "#/blc". NEVER sends email and
    NEVER submits anything to BLC — the user downloads the files and
    uploads them himself.

    Returns {"ok": True, "token": token, "topic": topic}. Raises
    ValueError on any failure (no brief text, no topic, composition
    or file build failed) — never a faked assignment."""
    user_id = user["id"]
    lang = lang or "bn"
    cmid = brief.get("cmid")
    course_name = (brief.get("course_name") or "").strip()
    title = (brief.get("title") or "").strip()
    description = (brief.get("description") or "").strip()
    due_at = brief.get("due_at")

    # DEDUPE: a pending blc_assignment preview for this cmid blocks
    # duplicates — return its token instead of building twice.
    existing = _find_existing_blc_preview(conn, user_id, cmid)
    if existing is not None:
        return {"ok": True, "token": existing, "topic": title}

    if not title:
        raise ValueError("the BLC assignment has no title to build from")
    topic = title
    text = _normalise_text(description)
    if len(text) < MIN_TEXT_CHARS:
        # The brief is short: give the engine the topic + course +
        # due date + whatever description exists, so it still has
        # something real to work from. If even that is too thin,
        # say so honestly instead of composing from nothing.
        text = _normalise_text(
            "Topic: %s\nCourse: %s\nDue: %s\n\n%s"
            % (topic, course_name, due_at or "", description))
    else:
        # Always give the composer the brief's own title as the
        # topic: a realistic prose brief ("Write a short report
        # explaining...") has no Topic:/question/short first line
        # for the engine to derive one from, and composing failed
        # without it. The title is the brief's own — never invented.
        text = _normalise_text("Topic: %s\n\n%s" % (topic, description))
    if len(text) < MIN_TEXT_CHARS:
        raise ValueError(
            "the BLC assignment brief has no readable description to "
            "build an assignment from")

    # (d) Compose via the engine (same composition as the Assistant).
    doc = _compose_assignment(user_id, topic, text, title)
    if doc is None:
        raise ValueError(
            "the assignment on %r could not be composed from the BLC "
            "brief" % topic)

    # (e) Build Word + PDF, save under app/uploads/ (random hex names).
    try:
        docx_data = mod_docgen.docx_bytes(doc)
        pdf_data = mod_docgen.pdf_bytes(doc)
        docx_url, _dp = _save_upload_file(docx_data, "docx")
        pdf_url, _pp = _save_upload_file(pdf_data, "pdf")
    except Exception as e:
        raise ValueError(
            "the Word/PDF files for %r could not be built (%s)."
            % (topic, e))
    docx_name = _safe_filename(topic, "docx")
    pdf_name = _safe_filename(topic, "pdf")

    # (f) blc_assignment preview — download only, no send, no submit.
    if lang == "bn":
        summary = ("অ্যাসাইনমেন্ট তৈরি (BLC): %s — BLC-তে দেখে ফাইল "
                   "দুটি ডাউনলোড করে নিজে আপলোড করুন।" % topic)
    else:
        summary = ("Assignment ready (BLC): %s — review it in BLC, "
                   "download the two files and upload them yourself."
                   % topic)
    payload = {"account_id": account_id, "cmid": cmid,
               "course_name": course_name, "topic": topic,
               "docx_url": docx_url, "pdf_url": pdf_url,
               "docx_name": docx_name, "pdf_name": pdf_name}
    token = email_connect._create_preview(
        conn, user_id, "blc_assignment", summary, payload,
        ttl_hours=PREVIEW_TTL_HOURS)
    conn.commit()

    # Notification, same success path as the preview. A failure here
    # must NOT fail the preview: audit it and continue.
    try:
        create_blc_assignment_ready_notification(
            conn, user_id, topic, course_name, token)
        conn.commit()
    except Exception as e:
        try:
            db.audit(conn, user_id, "notification_failed",
                     "kind=assignment_ready token=%s error=%.200s"
                     % (token, e))
            conn.commit()
        except Exception:
            pass
    return {"ok": True, "token": token, "topic": topic}


def _derive_topic(subject, text):
    """Topic from the file's own words first (the engine's parser:
    Topic:/Title: line, else first question, else first short line),
    falling back to the mail subject. Never invented: None when
    nothing intelligible exists."""
    try:
        topic, _q = ai_engine._parse_file_questions(text)
    except Exception:
        topic = None
    if topic:
        return topic, False
    subj = re.sub(r"(?i)^\s*(re|fwd|fw)\s*:\s*", "", subject or "").strip()
    subj = re.sub(r"\s+", " ", subj).strip()
    if subj and subj != "(no subject)" and 3 <= len(subj) <= 80 \
            and re.search(r"[A-Za-z]", subj):
        return subj, True
    return None, False


def _compose_assignment(user_id, topic, text, attachment_name):
    """Compose the assignment through the AI engine, headless, exactly
    as the Assistant's file-upload path does: the public
    ``handle_chat`` entry (lang=en, attachment attached), which routes
    to ``_build_assignment_from_file``. If that returns no document
    (topic unparseable there), retry the builder directly once.
    Returns the document dict {"title","lang","blocks"} or None."""
    prompt = ("Please make an assignment on %s from this attached file."
              % topic)
    try:
        res = ai_engine.handle_chat(
            user_id, prompt, lang="en",
            attachment_text=text, attachment_name=attachment_name)
    except Exception:
        res = None
    if isinstance(res, dict):
        doc = res.get("document")
        if doc and doc.get("blocks"):
            return {"title": doc.get("title") or "Assignment: " + topic,
                    "lang": "en", "blocks": doc["blocks"]}
    try:
        fb = ai_engine._build_assignment_from_file(text, prompt, "en")
    except Exception:
        fb = None
    if isinstance(fb, dict):
        doc = fb.get("document")
        if doc and doc.get("blocks"):
            return {"title": doc.get("title") or "Assignment: " + topic,
                    "lang": "en", "blocks": doc["blocks"]}
    return None


# ---------------------------------------------------------------- core

def _core(conn, user, account, message, lang):
    """Shared core for both entry points. Returns the created (or
    already-existing) preview token, or None after an honest failure
    preview has been queued. Never sends anything."""
    user_id = user["id"]
    account_id = account["id"]  # dict or sqlite Row both support ["id"]
    msg = dict(message)
    sender = msg.get("sender") or ""
    subject = msg.get("subject") or "(no subject)"
    _tname, teacher_addr = parseaddr(sender)
    teacher_label = _tname or (teacher_addr.split("@")[0] if teacher_addr
                               else "your teacher")
    message_id = _message_id(conn, account_id, msg)

    # DEDUPE: a pending/executed email_send preview blocks duplicates
    # (unchanged). An assignment_failed preview does NOT block a retry:
    # a first attempt can fail only because the attachment was not
    # stored yet, and the manual "make assignment" retry must get a
    # fresh attempt.
    existing = _find_existing_preview(conn, user_id, message_id)
    failed_token = None
    if existing is not None:
        if existing[0] == "email_send":
            return existing[1]
        failed_token = existing[1]

    def _fail(*args):
        """Honest-failure path. On a retry (a failed preview already
        exists) return its token and create NO duplicate failed row.
        On a first attempt create the failed preview and return None,
        as before."""
        if failed_token:
            return failed_token
        _failed_preview(*args)
        return None

    # (a) Pick a readable stored attachment, Word/PDF preferred.
    picked = _pick_attachment(_attachments_of(msg))
    if picked is None:
        return _fail(conn, user_id, account_id, message_id,
                     teacher_addr, subject, None,
                     "no_readable_attachment",
                     "No readable attachment was found on this mail: "
                     "either nothing was attached, or the attached "
                     "file is not a PDF, Word (.docx) or text file, "
                     "or its stored copy could not be opened.",
                     lang)
    att, att_path, kind = picked
    source_name = att.get("name") or os.path.basename(att_path)

    # (b) Extract text. Under ~50 chars: nothing to work from.
    try:
        with open(att_path, "rb") as f:
            raw = f.read()
        text = _normalise_text(_extract_attachment_text(raw, kind))
    except Exception as e:
        return _fail(conn, user_id, account_id, message_id,
                     teacher_addr, subject, None, "empty_text",
                     "The attachment %r could not be read (%s)."
                     % (source_name, e), lang)
    if len(text) < MIN_TEXT_CHARS:
        detail = ("The attachment %r contains no readable text "
                  "(%d characters extracted)."
                  % (source_name, len(text)))
        if kind == "pdf":
            detail += (" It may be a scanned or image-only PDF, which "
                       "has no text to read.")
        return _fail(conn, user_id, account_id, message_id,
                     teacher_addr, subject, None, "empty_text",
                     detail, lang)

    # (c) Topic from file, else subject; never invented.
    topic, from_subject = _derive_topic(subject, text)
    if not topic:
        return _fail(conn, user_id, account_id, message_id,
                     teacher_addr, subject, None,
                     "generation_failed",
                     "No intelligible topic could be found in the "
                     "subject or the attachment, so no assignment "
                     "was composed.", lang)

    # (d) Compose via the engine (same composition as the Assistant).
    engine_text = text
    if from_subject:
        # The engine re-derives the topic from the file text; hand it
        # the subject topic explicitly so it does not return None.
        engine_text = "Topic: %s\n\n%s" % (topic, text)
    doc = _compose_assignment(user_id, topic, engine_text, source_name)
    if doc is None:
        return _fail(conn, user_id, account_id, message_id,
                     teacher_addr, subject, topic,
                     "generation_failed",
                     "The assignment on %r could not be composed "
                     "from the attachment." % topic, lang)

    # (e) Build Word + PDF, save under app/uploads/ (random hex names).
    try:
        docx_data = mod_docgen.docx_bytes(doc)
        pdf_data = mod_docgen.pdf_bytes(doc)
        docx_url, _dp = _save_upload_file(docx_data, "docx")
        pdf_url, _pp = _save_upload_file(pdf_data, "pdf")
    except Exception as e:
        return _fail(conn, user_id, account_id, message_id,
                     teacher_addr, subject, topic,
                     "generation_failed",
                     "The Word/PDF files for %r could not be built "
                     "(%s)." % (topic, e), lang)
    docx_name = _safe_filename(topic, "docx")
    pdf_name = _safe_filename(topic, "pdf")

    # (f) email_send preview: draft reply + attached assignment.
    # The draft comes from email_connect.draft_reply; the attachment
    # mention is appended in the same language as the draft.
    draft = email_connect.draft_reply(dict(msg, triage="assignment"),
                                      lang)
    body = draft.get("body") or ""
    if lang == "bn":
        mention = ("\n\n%s বিষয়ে সম্পূর্ণ অ্যাসাইনমেন্টটি Word ও PDF "
                   "ফাইল হিসেবে সংযুক্ত করেছি — দুটি ফাইলই দেখতে পাবেন।"
                   % topic)
    else:
        mention = ("\n\nI have attached the completed assignment on %s "
                   "as a Word document and a PDF — please find both "
                   "files attached." % topic)
    body = (body + mention).strip()
    to_addr = draft.get("to") or teacher_addr
    payload = {
        "account_id": account_id,
        "to": to_addr,
        "subject": draft.get("subject") or ("Re: %s" % subject),
        "body": body,
        "message_id": message_id,
        "auto": True,
        "assignment": {
            "topic": topic,
            "docx_url": docx_url,
            "pdf_url": pdf_url,
            "docx_name": docx_name,
            "pdf_name": pdf_name,
            "source_name": source_name,
        },
        "attachments": [
            {"name": docx_name, "url": docx_url},
            {"name": pdf_name, "url": pdf_url},
        ],
    }
    if lang == "bn":
        summary = ("অ্যাসাইনমেন্ট তৈরি: %s — ইমেইলে দেখে নিন অথবা "
                   "%s-এর কাছে পাঠান।" % (topic, teacher_label))
    else:
        summary = ("Assignment ready: %s — review it in Email, or "
                   "send it to %s." % (topic, teacher_label))
    token = email_connect._create_preview(
        conn, user_id, "email_send", summary, payload,
        ttl_hours=PREVIEW_TTL_HOURS)
    # RETRY SUCCESS: the old failed preview is superseded — expire it
    # in the SAME commit as the new preview, so the queue shows only
    # the new draft.
    if failed_token:
        conn.execute(
            "UPDATE ai_previews SET status='expired' WHERE token=? "
            "AND kind='assignment_failed'", (failed_token,))
    conn.commit()

    # (A) Notification, same success path as the preview. A failure
    # here must NOT fail the preview: audit it and continue.
    try:
        create_assignment_ready_notification(
            conn, user_id, topic, teacher_label, token, message_id)
        conn.commit()
    except Exception as e:
        try:
            db.audit(conn, user_id, "notification_failed",
                     "kind=assignment_ready token=%s error=%.200s"
                     % (token, e))
            conn.commit()
        except Exception:
            pass
    return token


# ---------------------------------------------------------------- entries

def process_assignment_mail(conn, user, account, message, lang):
    """Automatic path: a teacher's assignment mail just arrived.
    ``message`` is a parsed mail dict (parse_message shape)."""
    return _core(conn, user, account, message, lang or "bn")


def make_assignment_for_message(conn, user, account, message_row, lang):
    """Manual path: POST /api/email/make-assignment for one stored
    message. ``message_row`` is an email_messages row (sqlite Row or
    dict)."""
    return _core(conn, user, account, dict(message_row), lang or "bn")
