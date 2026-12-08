"""Teacher-assignment pipeline — ANALYSE first, ask, then complete.
Never auto-send.

Agentic flow (changed 2026-12-08, supersedes 2026-12-06 auto-prepare):
a teacher mail arriving via sync/poll is deep-analysed
(analyse_teacher_mail) and a pending ``teacher_task_approval`` preview
asks "আমি কি অ্যাসাইনমেন্টটি করবো?" — NO Word/PDF exists before the
user approves via POST /api/email/approve-task. Approve runs the
completion core below (attachment or mail-body text -> composed
assignment -> Word + PDF -> ``email_send`` draft preview, still
preview-before-send). Reject creates nothing. The manual
POST /api/email/make-assignment click remains a direct completion —
that click IS the user's explicit approval for that one mail.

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
           "create_blc_assignment_ready_notification",
           "analyse_teacher_mail", "create_teacher_task_approval",
           "approve_teacher_task"]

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
    topic = ai_engine._clean_topic_phrase(title) or title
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
               "docx_name": docx_name, "pdf_name": pdf_name,
               "draft_text": "\n\n".join(
                   b.get("text", "") for b in doc.get("blocks", []))[:12000]}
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
    # Analyse-first build (2026-12-08): a TEXT task (the brief is in
    # the mail body, no attachment) is a real teacher task too — the
    # body is then the source text. An unreadable/image attachment
    # with a thin body stays an honest failure (no OCR locally).
    atts = _attachments_of(msg)
    picked = _pick_attachment(atts)
    body_text = _normalise_text(msg.get("body") or "")
    # REV8 honesty: an attachment that cannot be read (scanned /
    # image-only PDF, photo) plus a body that only POINTS at the
    # attachment ("the assignment is in the attached scanned file")
    # is an honest failure — never fabricate an assignment from the
    # subject line. A body carrying its own task ("write a report
    # on Gravity...") still proceeds as a text task.
    if atts:
        _att_texts = _attachment_texts(msg)
        _readable = [t for _a, _k, t, _n in _att_texts if t]
        if not _readable:
            _body_topic = _extract_topic("", body_text, "")
            _body_is_task = bool(_body_topic) and bool(re.search(
                r"(?i)\b(write|explain|describe|discuss|prepare|"
                r"complete|answer|solve)\b[^.]{0,80}\b(on|about)\b",
                body_text))
            if not _body_is_task:
                names = ", ".join(
                    str(a.get("name") or "attachment") for a in atts[:3])
                detail = ("The attached file(s) (%s) could not be read: "
                          "they contain no readable text (a scanned or "
                          "image-only file has no text to read locally, "
                          "and there is no OCR), and the mail body does "
                          "not state the task or its topic either. No "
                          "assignment was made up from the subject line. "
                          "Please ask the teacher for a readable copy, "
                          "or upload a clear text version." % names)
                return _fail(conn, user_id, account_id, message_id,
                             teacher_addr, subject, None,
                             "no_readable_attachment", detail, lang)
    if picked is None:
        if len(body_text) >= MIN_TEXT_CHARS:
            att, att_path, kind = None, None, "text"
            source_name = "email text"
            text = body_text
        else:
            if atts:
                names = ", ".join(
                    str(a.get("name") or "attachment") for a in atts[:3])
                detail = ("The attached file(s) (%s) could not be read: "
                          "only PDF, Word (.docx) or text files can be "
                          "read locally — a photo/image attachment has "
                          "no readable text (no OCR), and the mail body "
                          "does not contain the task either." % names)
            else:
                detail = ("No readable attachment was found on this "
                          "mail, and the mail body does not contain a "
                          "task to work from.")
            return _fail(conn, user_id, account_id, message_id,
                         teacher_addr, subject, None,
                         "no_readable_attachment", detail, lang)
    else:
        att, att_path, kind = picked
        source_name = att.get("name") or os.path.basename(att_path)

        # (b) Extract text. Under ~50 chars: nothing to work from —
        # unless the mail body itself carries the task.
        try:
            with open(att_path, "rb") as f:
                raw = f.read()
            text = _normalise_text(_extract_attachment_text(raw, kind))
        except Exception as e:
            if len(body_text) >= MIN_TEXT_CHARS:
                text = body_text
                source_name = "email text"
            else:
                return _fail(conn, user_id, account_id, message_id,
                             teacher_addr, subject, None, "empty_text",
                             "The attachment %r could not be read (%s)."
                             % (source_name, e), lang)
        if len(text) < MIN_TEXT_CHARS:
            if len(body_text) >= MIN_TEXT_CHARS:
                text = body_text
                source_name = "email text"
            else:
                detail = ("The attachment %r contains no readable text "
                          "(%d characters extracted)."
                          % (source_name, len(text)))
                if kind == "pdf":
                    detail += (" It may be a scanned or image-only PDF, "
                               "which has no text to read.")
                return _fail(conn, user_id, account_id, message_id,
                             teacher_addr, subject, None, "empty_text",
                             detail, lang)
        elif len(body_text) >= MIN_TEXT_CHARS and body_text not in text:
            # Brief in the attachment, extra instructions in the body:
            # give the composer both (attachment first — topic source).
            text = text + "\n\n" + body_text

    # (c) Topic: the analysis topic extraction first (Topic: line,
    # "report on Gravity", ...), cleaned of instruction tails; then
    # the file/subject derivation. Never invented, never a greeting.
    topic = _extract_topic(subject, body_text, text)
    from_subject = False
    if not topic or topic.lower().startswith(("dear ", "hello", "hi ")):
        topic, from_subject = _derive_topic(subject, text)
    if topic:
        topic = ai_engine._clean_topic_phrase(topic)
    if not topic:
        return _fail(conn, user_id, account_id, message_id,
                     teacher_addr, subject, None,
                     "generation_failed",
                     "No intelligible topic could be found in the "
                     "subject or the attachment, so no assignment "
                     "was composed.", lang)

    # (d) Compose via the engine (same composition as the Assistant).
    # Hand the composer the cleaned topic + the brief's own asks and
    # requirements (incl. word count) so the draft addresses the
    # actual topic at the requested length, not the brief itself.
    _reqs = _extract_requirements(body_text, text, None)
    engine_text = "Topic: %s\n\n%s" % (topic, text)
    if _reqs:
        engine_text += "\n\nRequirements:\n" + "\n".join(
            "- " + r for r in _reqs)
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
            "draft_text": "\n\n".join(
                b.get("text", "") for b in doc.get("blocks", []))[:12000],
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


# ---------------------------------------------------------------- analyse-first
# DEMO-EVE (2026-12-08): a teacher mail arriving via sync/poll is
# ANALYSED first and the user is ASKED before anything is completed.
# analyse_teacher_mail() is pure reading (subject/body/attachment text)
# — it builds no document. create_teacher_task_approval() queues a
# pending preview kind "teacher_task_approval" carrying the analysis +
# question_bn, and notifies. Only approve_teacher_task(decision=
# "approve") runs the existing _core pipeline (Word+PDF -> email_send
# draft preview, still preview-before-send). Reject creates nothing.
# Stdlib heuristics over the mail's own words only — never invented:
# a field that is not in the mail comes back empty/None.

APPROVAL_TTL_HOURS = 7 * 24
APPROVAL_KIND = "teacher_task_approval"
ANALYSED_NOTIFICATION_KIND = "teacher_task_analysed"

_QUESTION_BN = {
    "assignment": "আমি কি অ্যাসাইনমেন্টটি করবো?",
    "assessment": "আমি কি অ্যাসেসমেন্টটি করবো?",
    "lab_report": "আমি কি ল্যাব রিপোর্টটি করবো?",
    "homework": "আমি কি হোমওয়ার্কটি করবো?",
    "project": "আমি কি প্রজেক্টটি করবো?",
    "presentation": "আমি কি প্রেজেন্টেশনটি তৈরি করবো?",
    "text_task": "আমি কি কাজটি করবো?",
}
_QUESTION_EN = {
    "assignment": "Shall I do the assignment?",
    "assessment": "Shall I do the assessment?",
    "lab_report": "Shall I do the lab report?",
    "homework": "Shall I do the homework?",
    "project": "Shall I do the project?",
    "presentation": "Shall I prepare the presentation?",
    "text_task": "Shall I do this task?",
}
_TYPE_LABEL_BN = {
    "assignment": "অ্যাসাইনমেন্ট", "assessment": "অ্যাসেসমেন্ট",
    "lab_report": "ল্যাব রিপোর্ট", "homework": "হোমওয়ার্ক",
    "project": "প্রজেক্ট", "presentation": "প্রেজেন্টেশন",
    "text_task": "কাজ",
}
_TYPE_LABEL_EN = {
    "assignment": "assignment", "assessment": "assessment",
    "lab_report": "lab report", "homework": "homework",
    "project": "project", "presentation": "presentation",
    "text_task": "task",
}

# (type, [keywords]) — first match in subject wins, else strongest in body.
_TYPE_RULES = [
    ("lab_report", ["lab report", "laboratory report", "ল্যাব রিপোর্ট",
                    "ল্যাবরেটরি রিপোর্ট"]),
    ("assessment", ["assessment", "class test", "অ্যাসেসমেন্ট", "ক্লাস টেস্ট"]),
    ("homework", ["homework", "home work", "হোমওয়ার্ক", "বাড়ির কাজ"]),
    ("presentation", ["presentation", "slides", "প্রেজেন্টেশন", "স্লাইড"]),
    ("project", ["project report", "project work", "প্রজেক্ট রিপোর্ট",
                 "প্রকল্প"]),
    ("assignment", ["assignment", "coursework", "অ্যাসাইনমেন্ট", "এসাইনমেন্ট"]),
]
_TASK_WORDS = ["assignment", "homework", "coursework", "lab report",
               "assessment", "অ্যাসাইনমেন্ট", "এসাইনমেন্ট", "হোমওয়ার্ক",
               "ল্যাব রিপোর্ট", "অ্যাসেসমেন্ট", "বাড়ির কাজ"]
_ASK_WORDS = ["submit", "write", "prepare", "complete", "solve", "answer",
              "জমা দি", "জমা দিতে", "জমা দাও", "লিখুন", "লিখতে হবে",
              "লেখো", "তৈরি করুন", "তৈরি করতে", "সমাধান করুন",
              "you are required", "you must", "please do", "করতে হবে"]
_TEACHER_WORDS = ["professor", "prof.", "dr.", "teacher", "lecturer",
                  "course teacher", "department of", "faculty",
                  "শিক্ষক", "স্যার", "ম্যাডাম", "অধ্যাপক", "বিভাগ"]
# Mails that are never a teacher task, however task-like a word looks
# (e.g. an "assignment writing service" promo). A strong negative with
# no teacher signal kills the match.
_NEGATIVE_WORDS = ["unsubscribe", "discount", "% off", "cashback", "promo",
                   "offer ends", "sale ends", "otp", "verification code",
                   "password reset", "invoice", "payment due", "bill is",
                   "your bill", "bank statement", "delivery update",
                   "order confirmed", "job interview", "newsletter",
                   "ছাড়", "অফার শেষ", "বিদ্যুৎ বিল", "ওটিপি"]
_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_MONTHS = {m: i + 1 for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july",
     "august", "september", "october", "november", "december"])}
_MONTHS.update({m[:3]: n for m, n in list(_MONTHS.items())})
_BN_MONTHS = {"জানুয়ারি": 1, "ফেব্রুয়ারি": 2, "মার্চ": 3, "এপ্রিল": 4,
              "মে": 5, "জুন": 6, "জুলাই": 7, "আগস্ট": 8, "সেপ্টেম্বর": 9,
              "অক্টোবর": 10, "নভেম্বর": 11, "ডিসেম্বর": 12}
_DEADLINE_WORDS = ["deadline", "due", "submit by", "submit before",
                   "last date", "submission date", "by ",
                   "ডেডলাইন", "জমা দেওয়ার শেষ", "শেষ তারিখ",
                   "জমা দিতে হবে", "জমা দিন", "জমা দাও"]


def _bn_to_en_digits(text):
    return (text or "").translate(_BN_DIGITS)


def _attachment_texts(message):
    """[(att, kind, text_or_None, note)] for every attachment. text is
    the extracted text of a readable stored file (capped), else None
    with an honest note (image/unreadable/unsupported)."""
    out = []
    for att in _attachments_of(message):
        kind = _attachment_kind(att)
        name = att.get("name") or "attachment"
        path = _resolve_stored(att.get("stored")) if kind in _PICK_RANK \
            else None
        if path is None:
            ext = os.path.splitext(name)[1].lower().lstrip(".")
            if ext in ("jpg", "jpeg", "png", "gif", "webp", "bmp", "heic"):
                note = "image — cannot be read locally (no OCR)"
            elif att.get("error") == "too_large":
                note = "too large to store/read (over 10 MB)"
            elif kind in _PICK_RANK:
                note = "stored copy could not be opened"
            else:
                note = "unsupported type — only PDF, Word (.docx) or text can be read"
            out.append((att, kind, None, note))
            continue
        try:
            with open(path, "rb") as f:
                raw = f.read()
            text = _normalise_text(_extract_attachment_text(raw, kind))
        except Exception:
            out.append((att, kind, None, "could not be read"))
            continue
        if len(text) < 20:
            note = ("no readable text inside (scanned/image-only?)"
                    if kind == "pdf" else "no readable text inside")
            out.append((att, kind, None, note))
        else:
            out.append((att, kind, text[:20000], None))
    return out


def _attachment_summary(att_texts):
    if not att_texts:
        return "No attachment — the task is in the email text."
    parts = []
    for att, kind, text, note in att_texts:
        name = att.get("name") or "attachment"
        label = {"pdf": "PDF", "docx": "Word", "txt": "text",
                 "md": "text"}.get(kind, "file")
        if text:
            parts.append("%s (%s, readable, %d characters extracted)"
                         % (name, label, len(text)))
        else:
            parts.append("%s (%s) — %s" % (name, label, note))
    return "%d attachment(s): %s." % (len(att_texts), "; ".join(parts))


def _find_dates(text):
    """All (start, 'YYYY-MM-DD') dates in text (EN + BN digits/months)."""
    t = _bn_to_en_digits(text or "")
    found = []
    for m in re.finditer(r"\b(20\d{2})-(\d{1,2})-(\d{1,2})\b", t):
        found.append((m.start(), "%s-%02d-%02d"
                      % (m.group(1), int(m.group(2)), int(m.group(3)))))
    for m in re.finditer(r"\b(\d{1,2})[/-](\d{1,2})[/-](20\d{2})\b", t):
        d, mo = int(m.group(1)), int(m.group(2))
        if d > 12 and mo <= 12:
            pass
        elif mo > 12 and d <= 12:
            d, mo = mo, d
        if 1 <= d <= 31 and 1 <= mo <= 12:
            found.append((m.start(), "%s-%02d-%02d" % (m.group(3), mo, d)))
    low = t.lower()
    for m in re.finditer(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+"
                         r"(january|february|march|april|may|june|july|"
                         r"august|september|october|november|december|"
                         r"jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec)"
                         r"\.?\s*,?\s*(20\d{2})\b", low):
        mon = _MONTHS.get(m.group(2)[:3])
        if mon:
            found.append((m.start(), "%s-%02d-%02d"
                          % (m.group(3), mon, int(m.group(1)))))
    for m in re.finditer(r"\b(january|february|march|april|may|june|july|"
                         r"august|september|october|november|december|"
                         r"jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec)"
                         r"\.?\s+(\d{1,2})(?:st|nd|rd|th)?\s*,?\s*(20\d{2})\b",
                         low):
        mon = _MONTHS.get(m.group(1)[:3])
        if mon:
            found.append((m.start(), "%s-%02d-%02d"
                          % (m.group(3), mon, int(m.group(2)))))
    for name, mon in _BN_MONTHS.items():
        for m in re.finditer(r"(\d{1,2})\s+" + re.escape(name) +
                             r"\s*,?\s*(20\d{2})", t):
            found.append((m.start(), "%s-%02d-%02d"
                          % (m.group(2), mon, int(m.group(1)))))
    # Validate real calendar dates, keep order, dedupe by position.
    valid = []
    for pos, iso in sorted(found):
        try:
            datetime.strptime(iso, "%Y-%m-%d")
        except ValueError:
            continue
        valid.append((pos, iso))
    return valid


def _extract_deadline(text, received_at=None):
    """Deadline from the mail's own words: the date nearest a deadline
    phrase (before/after within ~120 chars), else None. A time next to
    it ('11:59 PM', '23:59') is appended. 'tomorrow/আগামীকাল' counts
    only when the mail's received date is known."""
    t = _bn_to_en_digits(text or "")
    low = t.lower()
    dates = _find_dates(t)
    best = None
    for pos, iso in dates:
        window = low[max(0, pos - 120):pos + 40]
        near = any(w in window for w in _DEADLINE_WORDS)
        score = (0 if near else 1, pos)
        if best is None or score < best[0]:
            best = (score, pos, iso, near)
    if best is not None and best[3]:
        pos, iso = best[1], best[2]
        tail = t[pos:pos + 60]
        tm = re.search(r"\b(\d{1,2}):(\d{2})\s*([AaPp][Mm])?\b", tail)
        if tm:
            hh, mm = int(tm.group(1)), int(tm.group(2))
            ap = (tm.group(3) or "").upper()
            if ap == "PM" and hh < 12:
                hh += 12
            elif ap == "AM" and hh == 12:
                hh = 0
            if hh <= 23 and mm <= 59:
                return "%s %02d:%02d" % (iso, hh, mm)
        return iso
    if received_at and re.search(r"\btomorrow\b|আগামীকাল", low):
        try:
            base = datetime.strptime(str(received_at)[:10], "%Y-%m-%d")
            from datetime import timedelta as _td
            return (base + _td(days=1)).strftime("%Y-%m-%d")
        except ValueError:
            return None
    return None


def _detect_type(subject, text_low):
    subj = (subject or "").lower()
    for typ, kws in _TYPE_RULES:
        if any(k in subj for k in kws):
            return typ
    for typ, kws in _TYPE_RULES:
        if any(k in text_low for k in kws):
            return typ
    return "text_task"


def _extract_topic(subject, body, att_text):
    for text in (att_text, body):
        if not text:
            continue
        # "Topic:" anywhere (PDF extraction often flattens lines);
        # a bare "Title:" only at a line start, so prose like
        # "the title: ..." does not hijack the topic.
        m = re.search(r"(?i)\btopic\s*[:\-]\s*([^.\n]{3,100})", text) \
            or re.search(r"(?:বিষয়|শিরোনাম)\s*[:\-]\s*([^।.\n]{3,100})", text) \
            or re.search(r"(?im)^\s*title\s*[:\-]\s*(.+)$", text)
        if m and 3 <= len(m.group(1).strip()) <= 140:
            return ai_engine._clean_topic_phrase(
                m.group(1).strip().strip('"“”'))
    for text in (body, att_text):
        if not text:
            continue
        m = re.search(r"(?i)\b(?:assignment|homework|assessment|lab report|"
                      r"project|presentation|report|essay|paragraph)\s+on\s+"
                      r"[\"“]?([^\"”\n.]{3,100})", text)
        if m:
            return ai_engine._clean_topic_phrase(
                m.group(1).strip().strip('"“”'))
        m = re.search(r"(?i)\bon\s+the\s+topic\s+[\"“]?([^\"”\n.]{3,100})",
                      text)
        if m:
            return ai_engine._clean_topic_phrase(
                m.group(1).strip().strip('"“”'))
    topic, _from_subj = _derive_topic(subject, att_text or body or "")
    if topic:
        # Strip a leading "Assignment:" style prefix from a subject topic.
        topic = re.sub(r"(?i)^\s*(assignment|homework|assessment|lab report|"
                       r"project|presentation)\s*[:\-]\s*", "", topic).strip()
        if topic.lower() not in ("assignment", "homework", "assessment",
                                 "lab report", "project", "presentation"):
            return ai_engine._clean_topic_phrase(topic)[:140]
    return None


def _sentences(text):
    flat = re.sub(r"\s+", " ", text or "").strip()
    return [s.strip() for s in re.split(r"(?<=[.!?।])\s+", flat)
            if len(s.strip()) >= 12]


def _extract_asks(body, att_text, typ, topic):
    for text in (body, att_text):
        for s in _sentences(text):
            low = s.lower()
            if any(w in low for w in _ASK_WORDS) and len(s) <= 320:
                return s
    if topic:
        return "Complete the %s on %s." % (_TYPE_LABEL_EN[typ], topic)
    return "Complete the %s described in this mail." % _TYPE_LABEL_EN[typ]


def _extract_requirements(body, att_text, deadline):
    reqs = []
    seen = set()

    def add(r):
        r = re.sub(r"\s+", " ", (r or "")).strip(" -*•\t")
        if 8 <= len(r) <= 240 and r.lower() not in seen:
            seen.add(r.lower())
            reqs.append(r)

    text = "\n".join(x for x in (body, att_text) if x)
    for line in text.splitlines():
        s = line.strip()
        if re.match(r"^([-*•]|\d+[.)])\s+", s):
            add(re.sub(r"^([-*•]|\d+[.)])\s+", "", s))
    markers = ["must", "should", "include", "at least", "maximum",
               "word", "words", "page", "pages", "pdf", "docx", "font",
               "reference", "group", "individual", "handwritten",
               "শব্দ", "পৃষ্ঠা", "অবশ্যই", "থাকতে হবে", "দলগত", "একক"]
    for s in _sentences(text):
        if len(reqs) >= 8:
            break
        low = s.lower()
        if any(m in low for m in markers) and not any(
                w in low for w in ("unsubscribe", "discount")):
            add(s)
    if deadline:
        add("Deadline: %s" % deadline)
    return reqs[:8]


def analyse_teacher_mail(message, lang="bn", force=False):
    """Deep-analyse one mail. Returns the analysis dict
    {type, topic, asks, requirements, deadline, attachment_summary,
    confidence} when it is a teacher task, else None. force=True (a
    user-configured make_assignment rule matched) always returns an
    analysis, with the honest low confidence it scored."""
    msg = dict(message or {})
    subject = msg.get("subject") or ""
    body = _normalise_text(msg.get("body") or "")
    att_texts = _attachment_texts(msg)
    att_text = "\n\n".join(t for _a, _k, t, _n in att_texts if t)
    sender = msg.get("sender") or ""
    text = "\n".join(x for x in (subject, body, att_text) if x)
    low = text.lower()
    sender_low = sender.lower()

    score = 0.0
    if any(w in low for w in _TASK_WORDS):
        score += 0.45
    if any(w in subject.lower() for w in _TASK_WORDS):
        score += 0.15
    if any(w in low for w in _ASK_WORDS):
        score += 0.20
    teacher = any(w in low or w in sender_low for w in _TEACHER_WORDS) \
        or bool(re.search(r"@[^>\s]*\.(edu|ac\.[a-z]{2})\b", sender_low)) \
        or bool(re.search(r"\b[A-Z]{2,4}[\s-]?\d{3}\b", subject + " " + body))
    if teacher:
        score += 0.20
    deadline = _extract_deadline(text, msg.get("received_at"))
    if deadline:
        score += 0.10
    if att_text and any(w in att_text.lower() for w in _TASK_WORDS + _ASK_WORDS):
        score += 0.10
    negatives = [w for w in _NEGATIVE_WORDS if w in low]
    if negatives and not teacher:
        score -= 0.55
    elif negatives:
        score -= 0.20
    confidence = round(max(0.0, min(0.98, score)), 2)

    is_task = confidence >= 0.55 and any(w in low for w in _TASK_WORDS)
    # A plain text task from a teacher (no "assignment" word, but a
    # clear ask + teacher + deadline) still counts.
    if not is_task and teacher and deadline \
            and any(w in low for w in _ASK_WORDS) and confidence >= 0.50:
        is_task = True
    if not is_task and not force:
        return None

    typ = _detect_type(subject, low)
    topic = _extract_topic(subject, body, att_text)
    return {
        "type": typ,
        "topic": topic,
        "asks": _extract_asks(body, att_text, typ, topic),
        "requirements": _extract_requirements(body, att_text, deadline),
        "deadline": deadline,
        "attachment_summary": _attachment_summary(att_texts),
        "confidence": confidence,
    }


def _find_approval_preview(conn, user_id, message_id):
    """Existing teacher_task_approval for a message in ANY handled
    state (pending/executed/rejected) — a rejected task is never
    re-asked. Returns (token, status) or None."""
    if message_id is None:
        return None
    rows = conn.execute(
        "SELECT token, status, payload FROM ai_previews WHERE user_id=? "
        "AND kind=? ORDER BY id DESC", (user_id, APPROVAL_KIND)).fetchall()
    for row in rows:
        try:
            payload = json.loads(row["payload"] or "{}")
        except ValueError:
            continue
        if payload.get("message_id") == message_id:
            return row["token"], row["status"]
    return None


def _mark_handled(conn, token, status):
    cols = [r[1] for r in conn.execute(
        "PRAGMA table_info(ai_previews)").fetchall()]
    if "handled_at" in cols:
        conn.execute("UPDATE ai_previews SET status=?, handled_at=? "
                     "WHERE token=?", (status, _utc_now_str(), token))
    else:
        conn.execute("UPDATE ai_previews SET status=? WHERE token=?",
                     (status, token))


def create_teacher_task_approval(conn, user, account, message, lang="bn",
                                 force=False):
    """Analyse one newly arrived mail; if it is a teacher task, queue
    the approval preview + notification. Builds NO document.
    Returns (token, analysis, created) or None (not a teacher task, or
    already completed/failed for this message)."""
    user_id = user["id"]
    account_id = account["id"]
    msg = dict(message)
    message_id = _message_id(conn, account_id, msg)
    existing = _find_approval_preview(conn, user_id, message_id)
    analysis = analyse_teacher_mail(msg, lang, force=force)
    if analysis is None:
        return None
    if existing is not None:
        return existing[0], analysis, False
    done = _find_existing_preview(conn, user_id, message_id)
    if done is not None:
        # Already completed (email_send) or honestly failed for this
        # message — asking again would duplicate work.
        return None
    _tname, teacher_addr = parseaddr(msg.get("sender") or "")
    teacher_label = _tname or (teacher_addr.split("@")[0]
                               if teacher_addr else "your teacher")
    typ = analysis["type"]
    topic = analysis["topic"] or (msg.get("subject") or "").strip() \
        or _TYPE_LABEL_EN[typ]
    question_bn = _QUESTION_BN[typ]
    question_en = _QUESTION_EN[typ]
    if lang == "bn":
        summary = ("নতুন %s এসেছে: %s — %s"
                   % (_TYPE_LABEL_BN[typ], topic, question_bn))
    else:
        summary = ("New %s from %s: %s — %s"
                   % (_TYPE_LABEL_EN[typ], teacher_label, topic, question_en))
    payload = {
        "account_id": account_id,
        "message_id": message_id,
        "to": teacher_addr,
        "subject": msg.get("subject") or "",
        "from": msg.get("sender") or "",
        "analysis": analysis,
        "question_bn": question_bn,
        "question_en": question_en,
    }
    token = email_connect._create_preview(
        conn, user_id, APPROVAL_KIND, summary, payload,
        ttl_hours=APPROVAL_TTL_HOURS)
    conn.commit()
    # Notification with detail + a short voice-friendly body. A failure
    # here must not kill the approval preview.
    try:
        if lang == "bn":
            title = "নতুন %s এসেছে — %s" % (_TYPE_LABEL_BN[typ], topic)
            body = ("%s একটি %s পাঠিয়েছেন। বিষয়: %s।" %
                    (teacher_label, _TYPE_LABEL_BN[typ], topic))
            if analysis["deadline"]:
                body += " ডেডলাইন: %s।" % analysis["deadline"]
            body += " " + question_bn
        else:
            title = "New %s — %s" % (_TYPE_LABEL_EN[typ], topic)
            body = ("%s sent a %s. Topic: %s."
                    % (teacher_label, _TYPE_LABEL_EN[typ], topic))
            if analysis["deadline"]:
                body += " Deadline: %s." % analysis["deadline"]
            body += " " + question_en
        ref_mid = message_id if isinstance(message_id, int) else None
        conn.execute(
            "INSERT INTO notifications (user_id, kind, title, body, link, "
            "ref_token, ref_message_id, is_read) VALUES (?, ?, ?, ?, ?, ?, ?, 0)",
            (user_id, ANALYSED_NOTIFICATION_KIND, title, body, "#/email",
             token, ref_mid))
        conn.commit()
    except Exception as e:
        try:
            db.audit(conn, user_id, "notification_failed",
                     "kind=%s token=%s error=%.200s"
                     % (ANALYSED_NOTIFICATION_KIND, token, e))
            conn.commit()
        except Exception:
            pass
    return token, analysis, True


def approve_teacher_task(conn, user, token, decision, lang="bn"):
    """POST /api/email/approve-task core. decision approve|reject.
    Approve -> existing pipeline -> Word+PDF email_send draft preview
    (still preview-before-send; nothing is sent here). Reject -> the
    approval is marked handled and NOTHING is created.
    Raises ValueError with a plain message; LookupError when the token
    is unknown/already handled; TimeoutError when expired."""
    if decision not in ("approve", "reject"):
        raise ValueError("decision must be approve or reject")
    if not token or not isinstance(token, str):
        raise ValueError("token is required")
    row = conn.execute(
        "SELECT * FROM ai_previews WHERE token=? AND user_id=? AND kind=? "
        "AND status='pending'", (token, user["id"], APPROVAL_KIND)).fetchone()
    if row is None:
        raise LookupError("approval not found or already handled")
    try:
        expires = datetime.strptime(row["expires_at"], "%Y-%m-%d %H:%M:%S")
    except (ValueError, TypeError):
        expires = None
    if expires is not None and expires < datetime.now(timezone.utc) \
            .replace(tzinfo=None):
        _mark_handled(conn, token, "expired")
        conn.commit()
        raise TimeoutError("approval expired")
    payload = json.loads(row["payload"] or "{}")
    analysis = payload.get("analysis")
    if decision == "reject":
        _mark_handled(conn, token, "rejected")
        db.audit(conn, user["id"], "teacher_task_rejected",
                 "message_id=%s" % payload.get("message_id"))
        conn.commit()
        return {"decision": "reject", "created": False,
                "analysis": analysis}
    # Claim first (executed) so a double-tap cannot build twice; on a
    # hard pipeline error the claim is rolled back to pending.
    _mark_handled(conn, token, "executed")
    conn.commit()
    try:
        msg_row = conn.execute(
            "SELECT * FROM email_messages WHERE id=? AND user_id=?",
            (payload.get("message_id"), user["id"])).fetchone()
        if msg_row is None:
            raise ValueError("the original mail is no longer available")
        account_row = conn.execute(
            "SELECT * FROM email_accounts WHERE id=? AND user_id=?",
            (payload.get("account_id"), user["id"])).fetchone()
        if account_row is None:
            raise ValueError("email account not found — reconnect it first")
        result = _core(conn, user, dict(account_row), dict(msg_row), lang)
    except Exception:
        conn.execute("UPDATE ai_previews SET status='pending' WHERE token=?",
                     (token,))
        conn.commit()
        raise
    db.audit(conn, user["id"], "teacher_task_approved",
             "message_id=%s" % payload.get("message_id"))
    conn.commit()
    if result is None:
        failed = email_connect._find_assignment_failed_preview(
            conn, user["id"], payload.get("message_id"))
        return {"decision": "approve", "created": False,
                "kind": "assignment_failed",
                "preview_token": failed[0] if failed else None,
                "error": failed[1] if failed else
                "the task could not be completed",
                "analysis": analysis}
    # _core returns a token; tell a fresh draft from a failed preview
    # it returned on retry.
    kind_row = conn.execute(
        "SELECT kind FROM ai_previews WHERE token=?", (result,)).fetchone()
    kind = kind_row["kind"] if kind_row else "email_send"
    return {"decision": "approve", "created": kind == "email_send",
            "kind": kind, "preview_token": result, "analysis": analysis}
