"""Real email connect + automation — Personal Life AI Agent v3.1.2.

User request 2026-12-01: "how do I connect email, and how do I make
automation work with it — you haven't given any of that."

Design (keeps every standing rule of the project):
- ZERO COST, NO ONE'S PAID API. Email is read/sent with the open
  standards IMAP + SMTP (stdlib `imaplib` / `smtplib` only) — the same
  protocols Thunderbird and every mail app use. No Gmail API, no
  Google Cloud project, no OAuth consent screen, no API key.
- HOW THE USER CONNECTS: in the app they pick a provider (Gmail /
  Outlook / Yahoo / custom), type their email address and a 16-character
  APP PASSWORD (Google: turn on 2-Step Verification, then create an App
  Password — it is NOT their normal password, and it can be revoked any
  time from their Google account). The app tests the connection
  immediately and says plainly if the password or server is wrong.
- The app password is stored ENCRYPTED on the user's own computer
  only: a per-install random key (data/email.key, mode 0600) + a
  per-value random salt feed a SHA-256 keystream (a stream cipher —
  each value gets a fresh keystream, never reused). The key never
  leaves the machine and is never sent anywhere. Honest limit: anyone
  who copies BOTH the database and the key file could read it — the
  same as any self-hosted app. Revoking the app password in the Google
  account instantly cuts access.
- PREVIEW BEFORE SUBMIT, always: the AI never sends, replies or
  deletes mail on its own. Automation rules only create PREVIEWS
  (reminder / reply draft) or mark a message starred (non-destructive).
  Sending happens only after the user approves the exact draft in the
  app — via the same /api/ai/approve flow as every other action.
- The scheduler polls the inbox (default every 15 minutes, only while
  the server runs) and applies the user's rules to NEW mail only.
- NEVER invents: senders, subjects and bodies come from the real
  mailbox; if the mail server cannot be reached the UI says so
  instead of showing fake mail.
"""

import base64
import email as email_lib
import email.policy
import hashlib
import html as html_lib
import imaplib
import json
import os
import re
import secrets
import smtplib
import socket
import sqlite3
from datetime import datetime, timedelta
from email.header import decode_header
from email.utils import parseaddr, parsedate_to_datetime

import db

# ---------------------------------------------------------------- tables

EMAIL_DDL = """
CREATE TABLE IF NOT EXISTS email_accounts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  provider TEXT NOT NULL,
  email TEXT NOT NULL,
  imap_host TEXT NOT NULL, imap_port INTEGER NOT NULL,
  smtp_host TEXT NOT NULL, smtp_port INTEGER NOT NULL,
  enc_password TEXT NOT NULL,
  poll_minutes INTEGER NOT NULL DEFAULT 15,
  last_sync_at TEXT,
  last_error TEXT,
  created_at TEXT NOT NULL,
  UNIQUE(user_id, email)
);
CREATE TABLE IF NOT EXISTS email_messages (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL, account_id INTEGER NOT NULL,
  uid TEXT NOT NULL,
  sender TEXT, subject TEXT, snippet TEXT, body TEXT,
  received_at TEXT, triage TEXT, triage_reason TEXT,
  attachments TEXT,
  is_read INTEGER NOT NULL DEFAULT 0,
  starred INTEGER NOT NULL DEFAULT 0,
  UNIQUE(account_id, uid)
);
CREATE TABLE IF NOT EXISTS email_rules (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL, name TEXT NOT NULL,
  match_sender TEXT, match_subject TEXT, match_body TEXT,
  action TEXT NOT NULL,
  action_data TEXT,
  enabled INTEGER NOT NULL DEFAULT 1,
  created_at TEXT NOT NULL
);
"""


def ensure_tables(conn=None):
    """Create the email tables if missing (safe on an existing v1/v2/v3 DB)."""
    own = conn is None
    if own:
        conn = db.get_conn()
    try:
        conn.executescript(EMAIL_DDL)
        conn.commit()
    finally:
        if own:
            conn.close()


# ---------------------------------------------------------------- providers

PROVIDERS = {
    "gmail": {"label": "Gmail", "imap_host": "imap.gmail.com", "imap_port": 993,
              "smtp_host": "smtp.gmail.com", "smtp_port": 587,
              "help": "Gmail needs an App Password: Google Account → Security → "
                      "2-Step Verification ON → App passwords → create one for "
                      "'Mail', copy the 16 letters. It is NOT your normal password."},
    "outlook": {"label": "Outlook / Hotmail", "imap_host": "outlook.office365.com",
                "imap_port": 993, "smtp_host": "smtp.office365.com", "smtp_port": 587,
                "help": "Outlook needs an App Password: Microsoft account → Security → "
                        "Advanced security → App passwords."},
    "yahoo": {"label": "Yahoo Mail", "imap_host": "imap.mail.yahoo.com", "imap_port": 993,
              "smtp_host": "smtp.mail.yahoo.com", "smtp_port": 587,
              "help": "Yahoo needs an App Password: Account Security → Generate app password."},
    "custom": {"label": "Other (IMAP/SMTP)", "imap_host": "", "imap_port": 993,
               "smtp_host": "", "smtp_port": 587,
               "help": "Enter your provider's IMAP and SMTP servers (from its help pages)."},
}

# ---------------------------------------------------------------- encryption

_KEY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "email.key")


def _get_key():
    """Per-install random key, created once, readable only by this user."""
    d = os.path.dirname(_KEY_FILE)
    os.makedirs(d, exist_ok=True)
    if os.path.exists(_KEY_FILE):
        with open(_KEY_FILE, "rb") as f:
            key = f.read()
        if len(key) == 32:
            return key
    key = secrets.token_bytes(32)
    with open(_KEY_FILE, "wb") as f:
        f.write(key)
    try:
        os.chmod(_KEY_FILE, 0o600)
    except OSError:
        pass
    return key


def _keystream(key, salt, n):
    out = b""
    counter = 0
    while len(out) < n:
        out += hashlib.sha256(key + salt + counter.to_bytes(4, "big")).digest()
        counter += 1
    return out[:n]


def encrypt_password(plain):
    """Encrypt one value. Fresh random salt per value => fresh keystream."""
    if not isinstance(plain, str) or not plain:
        raise ValueError("password is required")
    salt = secrets.token_bytes(16)
    raw = plain.encode("utf-8")
    ks = _keystream(_get_key(), salt, len(raw))
    cipher = bytes(a ^ b for a, b in zip(raw, ks))
    return base64.b64encode(salt).decode() + ":" + base64.b64encode(cipher).decode()


def decrypt_password(enc):
    """Decrypt a value produced by encrypt_password."""
    try:
        salt_b64, cipher_b64 = enc.split(":", 1)
        salt = base64.b64decode(salt_b64)
        cipher = base64.b64decode(cipher_b64)
    except (ValueError, TypeError):
        raise ValueError("stored credential is unreadable")
    ks = _keystream(_get_key(), salt, len(cipher))
    return bytes(a ^ b for a, b in zip(cipher, ks)).decode("utf-8")


# ---------------------------------------------------------------- small helpers

def _ok(payload=None, status=200):
    body = {"ok": True}
    if payload:
        body.update(payload)
    return status, body


def _err(msg, status=400):
    return status, {"ok": False, "error": msg}


def _now():
    return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")


def _clean(v, max_len, required=False, name="field"):
    if v is None:
        if required:
            raise ValueError("%s is required" % name)
        return None
    if not isinstance(v, str):
        raise ValueError("%s must be a string" % name)
    v = v.strip()
    if required and not v:
        raise ValueError("%s is required" % name)
    if len(v) > max_len:
        raise ValueError("%s is too long" % name)
    return v


_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _valid_email(v):
    return bool(v) and bool(_EMAIL_RE.match(v))


def _friendly_imap_error(e):
    """Translate a raw IMAP/SMTP error into plain words (never raw trace)."""
    s = str(e)
    low = s.lower()
    if "turned off" in low and "smtp" in low:
        # Runtime sandbox on THIS machine (Muse settings → Permissions →
        # Direct network protocols → email_smtp). The app itself is fine;
        # on the user's own computer sending works normally.
        return ("Outgoing email (SMTP) is turned off on this machine. To allow it, "
                "open Muse settings → Permissions → Direct network protocols and "
                "switch email_smtp from Deny to Ask. On your own computer, where "
                "the app normally runs, sending works without this step.")
    if "invalid credentials" in low or "authenticationfailed" in low \
            or "not accepted" in low or "535" in low \
            or "username and password" in low \
            or ("auth" in low and ("fail" in low or "bad" in low)) \
            or ("login" in low and "fail" in low):
        return ("Wrong email or app password. For Gmail: use the 16-letter App "
                "Password from Google Account → Security → App passwords — "
                "not your normal password.")
    if "timed out" in low or "connection" in low or "network" in low \
            or "temporary failure" in low:
        return "Could not reach the mail server. Check your internet connection and try again."
    if "no such" in low or "unknown" in low:
        return "Mail server address not found. Check the IMAP/SMTP host."
    return "Mail server said: %s" % s[:200]

# ---------------------------------------------------------------- attachments
# Teacher-assignment build (2026-12-06, LINK 1): inbound mail attachments
# are stored on disk under app/uploads/ so the assignment pipeline can
# read them later. Flat random names mirror server.save_upload (never the
# sender-supplied name — no traversal, no overwrite). Stdlib only.
# EXACT CAPS: 10 MiB per file inbound and per file on send; 25 MiB total
# across all files on one sent mail.
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
ATTACH_MAX_BYTES = 10 * 1024 * 1024
SEND_ATTACH_MAX_BYTES = 10 * 1024 * 1024
SEND_ATTACH_TOTAL_MAX_BYTES = 25 * 1024 * 1024
_ATTACH_EXTS = ("pdf", "docx", "txt", "md")


def _attachment_kind(filename):
    """pdf/docx/txt/md by extension (lowercased), else 'other'."""
    ext = (filename or "").rsplit(".", 1)[-1].lower() if "." in (filename or "") else ""
    return ext if ext in _ATTACH_EXTS else "other"


def _validate_attachment_bytes(filename, data):
    """(kind, error) for raw attachment bytes. error is None when the
    bytes may be stored, else 'unsupported_type' / 'too_large' /
    'unreadable'. Magic-byte checks: PDF must start %PDF, DOCX must be
    a PK\\x03\\x04 zip, TXT/MD must decode as UTF-8."""
    kind = _attachment_kind(filename)
    if kind == "other":
        return kind, "unsupported_type"
    if len(data) > ATTACH_MAX_BYTES:
        return kind, "too_large"
    if kind == "pdf":
        if not data.startswith(b"%PDF"):
            return kind, "unreadable"
    elif kind == "docx":
        if not data.startswith(b"PK\x03\x04"):
            return kind, "unreadable"
    else:  # txt / md
        try:
            data.decode("utf-8")
        except UnicodeDecodeError:
            return kind, "unreadable"
    return kind, None


def save_attachment(filename, data):
    """Validate + store one attachment. Returns the contract record:
    {"name","size","stored","kind","error"} with stored
    "/uploads/<32-hex>.<ext>" on success, None + an error code on
    rejection. The stored name never uses the sender-supplied name."""
    name = os.path.basename((filename or "attachment").strip() or "attachment")[:200]
    size = len(data) if data is not None else 0
    kind, error = _validate_attachment_bytes(name, data or b"")
    if error:
        return {"name": name, "size": size, "stored": None, "kind": kind, "error": error}
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    stored_name = secrets.token_hex(16) + "." + kind
    with open(os.path.join(UPLOAD_DIR, stored_name), "wb") as f:
        f.write(data)
    return {"name": name, "size": size, "stored": "/uploads/" + stored_name,
            "kind": kind, "error": None}


def _normalize_attachment_record(rec):
    """Coerce any attachment dict into the contract shape
    {"name","size","stored","kind","error"}. Legacy {"name","size"}
    records (no saver ran, so no bytes exist to store) become
    stored=None + error 'unreadable' — never a fake stored path."""
    if not isinstance(rec, dict):
        return {"name": "", "size": 0, "stored": None, "kind": "other",
                "error": "unreadable"}
    name = str(rec.get("name") or "")[:200]
    try:
        size = int(rec.get("size") or 0)
    except (TypeError, ValueError):
        size = 0
    if "stored" in rec and "kind" in rec and "error" in rec:
        return {"name": name, "size": size, "stored": rec.get("stored"),
                "kind": rec.get("kind") or "other", "error": rec.get("error")}
    return {"name": name, "size": size, "stored": None,
            "kind": _attachment_kind(name), "error": "unreadable"}


def _parse_multipart_form(body_bytes, content_type):
    """Minimal multipart/form-data parser. Mirrors server.parse_multipart
    but keeps EVERY file under a repeated field name (e.g. "files"):
    returns (fields, files) with fields {name: str} and
    files {name: [(filename, bytes), ...]}. Lives here (not imported
    from server.py) to avoid a circular import."""
    m = re.search(r"boundary=(.+)", content_type or "")
    if not m:
        return {}, {}
    boundary = m.group(1).strip().strip('"').encode()
    fields, files = {}, {}
    for part in body_bytes.split(b"--" + boundary):
        if not part or part in (b"--", b"--\r\n", b"\r\n"):
            continue
        if b"\r\n\r\n" not in part:
            continue
        head, content = part.split(b"\r\n\r\n", 1)
        if content.endswith(b"\r\n"):
            content = content[:-2]
        if content.endswith(b"--"):
            content = content[:-2]
        disp = re.search(rb'Content-Disposition:\s*form-data;\s*name="([^"]+)"'
                         rb'(?:;\s*filename="([^"]*)")?', head)
        if not disp:
            continue
        name = disp.group(1).decode("utf-8", "replace")
        filename = disp.group(2).decode("utf-8", "replace") if disp.group(2) else None
        if filename is not None:
            files.setdefault(name, []).append((filename, content))
        else:
            fields[name] = content.decode("utf-8", "replace")
    return fields, files


def _validate_upload_url(url):
    """A send-attachment url must be exactly /uploads/<basename> — no
    directories, no traversal. Returns the basename or raises."""
    if not isinstance(url, str) or not url.startswith("/uploads/"):
        raise ValueError("attachment url must be under /uploads/")
    base = url[len("/uploads/"):]
    if not base or "/" in base or "\\" in base or ".." in base:
        raise ValueError("attachment url must be a plain file name under /uploads/")
    return base


_ASSIGNMENT_KEYS = {"topic", "docx_url", "pdf_url",
                    "docx_name", "pdf_name", "source_name"}


def _validate_assignment_block(raw):
    """Validate an optional assignment block carried into a
    create-send-preview payload (edited assignment draft). Returns a
    cleaned dict, or None when raw is None. Rejects anything else:
    a non-object, an empty object, unknown keys, non-string values,
    an empty topic, or docx/pdf urls that are not /uploads/<basename>
    files that exist on disk (same rule as send attachments)."""
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise ValueError("assignment must be an object")
    if not raw:
        raise ValueError("assignment must not be empty")
    unknown = set(raw) - _ASSIGNMENT_KEYS
    if unknown:
        raise ValueError("assignment has unknown fields: %s"
                         % ", ".join(sorted(unknown)))
    out = {}
    for key in ("topic", "docx_name", "pdf_name", "source_name"):
        if key in raw:
            v = _clean(raw.get(key), 500 if key == "topic" else 200,
                       name=key)
            if v:
                out[key] = v
    if "topic" in raw and not out.get("topic"):
        raise ValueError("assignment topic is empty")
    for key in ("docx_url", "pdf_url"):
        if key in raw:
            base = _validate_upload_url(raw.get(key))
            if not os.path.isfile(os.path.join(UPLOAD_DIR, base)):
                raise ValueError("assignment file not found: %s" % base)
            out[key] = raw[key]
    return out


def _attachment_mime(name):
    ext = (name or "").rsplit(".", 1)[-1].lower() if "." in (name or "") else ""
    return {"pdf": ("application", "pdf"),
            "docx": ("application",
                     "vnd.openxmlformats-officedocument.wordprocessingml.document"),
            "txt": ("text", "plain"),
            "md": ("text", "markdown")}.get(ext, ("application", "octet-stream"))


def _build_send_message(account, to_addr, subject, body, attachments=None):
    """Build the MIME message for send_mail (no network — testable).
    attachments: [{"name","url"}]; each url must be /uploads/<basename>,
    the file must exist, per-file cap 10 MiB, total cap 25 MiB.
    Never attaches a path outside uploads/."""
    if not _valid_email(to_addr):
        raise ValueError("recipient address is not valid")
    subj = (subject or "").strip()[:500]
    text = (body or "").strip()
    if not text:
        raise ValueError("message body is empty")
    from email.message import EmailMessage
    msg = EmailMessage()
    msg["From"] = account["email"]
    msg["To"] = to_addr
    msg["Subject"] = subj or "(no subject)"
    msg.set_content(text)
    total = 0
    for att in (attachments or []):
        if not isinstance(att, dict):
            raise ValueError("attachment must be an object with name and url")
        name = (att.get("name") or "").strip()
        if not name:
            raise ValueError("attachment name is required")
        base = _validate_upload_url(att.get("url"))
        path = os.path.join(UPLOAD_DIR, base)
        if not os.path.isfile(path):
            raise ValueError("attachment file not found: %s" % name)
        size = os.path.getsize(path)
        if size > SEND_ATTACH_MAX_BYTES:
            raise ValueError("attachment too large: %s (max 10 MB)" % name)
        total += size
        if total > SEND_ATTACH_TOTAL_MAX_BYTES:
            raise ValueError("attachments total over 25 MB")
        with open(path, "rb") as f:
            data = f.read()
        maintype, subtype = _attachment_mime(name)
        msg.add_attachment(data, maintype=maintype, subtype=subtype, filename=name)
    return msg


def _preview_token_of(result):
    """Honest-created check for the assignment pipeline's return value:
    a preview-token string, a dict carrying one, True, or a (token,
    kind) tuple. None / False / {"ok": False} means nothing was
    created. (The live pipeline returns a token string on success —
    including the deduped existing token — or None after queueing an
    assignment_failed preview; the other shapes are accepted
    defensively.)"""
    if isinstance(result, str):
        return result or None
    if result is True:
        return True
    if isinstance(result, dict):
        if result.get("ok") is False:
            return None
        return result.get("preview_token") or result.get("token") or None
    if isinstance(result, (tuple, list)) and result:
        return _preview_token_of(result[0])
    return None


# ---------------------------------------------------------------- parsing

def _decode_header_value(raw):
    if not raw:
        return ""
    parts = []
    try:
        for chunk, enc in decode_header(raw):
            if isinstance(chunk, bytes):
                parts.append(chunk.decode(enc or "utf-8", errors="replace"))
            else:
                parts.append(chunk)
    except Exception:
        return str(raw)
    return "".join(parts)


def _strip_html(text):
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", text, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html_lib.unescape(text)
    return re.sub(r"[ \t]+", " ", re.sub(r"\n\s*\n+", "\n\n", text)).strip()


def parse_message(raw_bytes, saver=None):
    """Parse one RFC822 message into a dict. Pure stdlib; never invents
    fields — everything comes from the message itself.

    saver (optional): save_attachment(filename, payload_bytes) -> record.
    When given, each attachment is stored on disk and its record is the
    full contract {"name","size","stored","kind","error"}; when None the
    old {"name","size"} shape is kept (today's behaviour)."""
    try:
        msg = email_lib.message_from_bytes(raw_bytes, policy=email.policy.default)
    except Exception:
        return None
    sender_raw = _decode_header_value(str(msg.get("From", "")))
    # policy.default quotes display names ("Prof. Rahim" <...>); keep a
    # clean "Name <addr>" form for the inbox UI and draft replies.
    _sname, _saddr = parseaddr(sender_raw)
    sender = ("%s <%s>" % (_sname, _saddr)) if _sname and _saddr else (sender_raw or _saddr)
    subject = _decode_header_value(str(msg.get("Subject", ""))) or "(no subject)"
    try:
        dt = parsedate_to_datetime(str(msg.get("Date", "")))
        received = dt.strftime("%Y-%m-%d %H:%M") if dt else ""
    except Exception:
        received = ""
    body = ""
    attachments = []
    if msg.is_multipart():
        for part in msg.walk():
            ctype = part.get_content_type()
            disp = (part.get("Content-Disposition") or "").lower()
            fname = part.get_filename()
            if fname and "attachment" in disp:
                try:
                    payload = part.get_payload(decode=True) or b""
                except Exception:
                    payload = None
                if payload is None:
                    # Payload could not be decoded at all.
                    if saver is None:
                        attachments.append({"name": _decode_header_value(fname),
                                            "size": 0})
                    else:
                        attachments.append({"name": _decode_header_value(fname),
                                            "size": 0, "stored": None,
                                            "kind": _attachment_kind(fname),
                                            "error": "unreadable"})
                    continue
                if saver is None:
                    attachments.append({"name": _decode_header_value(fname),
                                        "size": len(payload)})
                else:
                    attachments.append(save_attachment(
                        _decode_header_value(fname), payload))
                continue
            if ctype == "text/plain" and not body:
                try:
                    body = part.get_content()
                except Exception:
                    pass
        if not body:
            for part in msg.walk():
                if part.get_content_type() == "text/html":
                    try:
                        body = _strip_html(part.get_content())
                    except Exception:
                        pass
                    break
    else:
        try:
            content = msg.get_content()
        except Exception:
            content = ""
        body = content if msg.get_content_type() == "text/plain" else _strip_html(content or "")
    body = (body or "").strip()
    snippet = re.sub(r"\s+", " ", body)[:180]
    return {"sender": sender, "subject": subject, "received_at": received,
            "body": body, "snippet": snippet, "attachments": attachments}


# ---------------------------------------------------------------- AI triage

# (kind, reason_bn, reason_en, [keywords in subject+body, lowercased])
_TRIAGE_RULES = [
    ("assignment",
     "অ্যাসাইনমেন্ট/হোমওয়ার্ক মনে হচ্ছে — ডেডলাইন থাকতে পারে",
     "Looks like an assignment/homework — may have a deadline",
     ["assignment", "homework", "অ্যাসাইনমেন্ট", "হোমওয়ার্ক", "submission",
      "submit by", "জমা দিতে", "জমা দেওয়ার", "coursework", "lab report"]),
    ("bill",
     "বিল/পেমেন্ট মনে হচ্ছে — টাকা দেওয়ার তারিখ থাকতে পারে",
     "Looks like a bill/payment — may have a due date",
     ["bill", "invoice", "payment due", "বিল", "ইনভয়েস", "pay your bill",
      "amount due", "বিদ্যুৎ বিল", "due date", "payment reminder"]),
    ("otp",
     "যাচাইকরণ কোড (OTP) — কাউকে শেয়ার করবেন না",
     "Verification code (OTP) — never share it with anyone",
     ["otp", "verification code", "ওটিপি", "যাচাইকরণ কোড", "one-time password",
      "your code is", "login code"]),
    ("interview",
     "চাকরি/ইন্টারভিউ সংক্রান্ত মনে হচ্ছে",
     "Looks related to a job/interview",
     ["interview", "ইন্টারভিউ", "job offer", "চাকরি", "offer letter",
      "shortlisted", "hiring", "recruitment"]),
    ("offer",
     "অফার/প্রোমোশনাল মেইল মনে হচ্ছে",
     "Looks like an offer/promotional mail",
     ["discount", "ছাড়", "offer", "অফার", "sale", "promo", "unsubscribe",
      "limited time", "cashback"]),
    ("deadline",
     "ডেডলাইনের কথা আছে — তারিখটা দেখে নিন",
     "Mentions a deadline — check the date",
     ["deadline", "ডেডলাইন", "last date", "শেষ তারিখ", "expires on", "due on"]),
]


def classify_email(subject, body, lang="bn"):
    """Triage one mail by its own words. Returns (kind, reason).
    Never guesses beyond keywords — anything else is 'general'."""
    text = ((subject or "") + " " + (body or "")).lower()
    # REV8: a newsletter mentioning "assignment tips" is not an
    # assignment. Newsletter/unsubscribe mail with no submission
    # instruction is general mail.
    if ("newsletter" in text or "unsubscribe" in text) and not any(
            w in text for w in ("submit by", "submit it", "submission "
                                "deadline", "please submit")):
        return "general", ("নিউজলেটার / সাধারণ মেইল" if lang == "bn"
                           else "Newsletter / general mail")
    for kind, reason_bn, reason_en, kws in _TRIAGE_RULES:
        if any(k in text for k in kws):
            return kind, (reason_bn if lang == "bn" else reason_en)
    return "general", ("সাধারণ মেইল" if lang == "bn" else "General mail")


def draft_reply(message, lang="bn"):
    """Draft a polite reply to a cached message. It is a DRAFT only —
    the user edits it and approves it before anything is sent."""
    sender = message.get("sender") or ""
    name = parseaddr(sender)[0] or parseaddr(sender)[1].split("@")[0] or "there"
    subject = message.get("subject") or ""
    kind = message.get("triage") or "general"
    if lang == "bn":
        greet = "আসসালামু আলাইকুম %s," % name
        if kind == "assignment":
            core = ("আপনার মেইলটি পেয়েছি। অ্যাসাইনমেন্টটি নিয়ে কাজ করছি — "
                    "ডেডলাইনের আগেই জমা দেব। কিছু জানার থাকলে জানাবেন।")
        elif kind == "bill":
            core = "আপনার মেইলটি পেয়েছি। বিলটি দেখে পেমেন্টের ব্যবস্থা করছি।"
        elif kind == "interview":
            core = ("আপনার মেইলটি পেয়েছি। ইন্টারভিউয়ের বিষয়টি নিশ্চিত করছি — "
                    "সময় ও স্থান জানালে উপস্থিত থাকব।")
        else:
            core = "আপনার মেইলটি পেয়েছি। ধন্যবাদ — শীঘ্রই বিস্তারিত জানাচ্ছি।"
        body = "%s\n\n%s\n\nধন্যবাদ।" % (greet, core)
        return {"to": parseaddr(sender)[1], "subject": "Re: %s" % subject, "body": body}
    greet = "Hello %s," % name
    if kind == "assignment":
        core = ("Thank you for your mail. I am working on the assignment and will "
                "submit it before the deadline. I will let you know if I have questions.")
    elif kind == "bill":
        core = "Thank you for your mail. I have seen the bill and am arranging the payment."
    elif kind == "interview":
        core = ("Thank you for your mail. I confirm the interview — please share "
                "the time and venue and I will be there.")
    else:
        core = "Thank you for your mail. I will get back to you with details soon."
    body = "%s\n\n%s\n\nThank you." % (greet, core)
    return {"to": parseaddr(sender)[1], "subject": "Re: %s" % subject, "body": body}


# ---------------------------------------------------------------- IMAP / SMTP

def _imap_connect(account, password):
    imap = imaplib.IMAP4_SSL(account["imap_host"], int(account["imap_port"]),
                             timeout=20)
    imap.login(account["email"], password)
    return imap


def test_connection(account, password):
    """Log in to IMAP and SMTP. Returns (ok, error_text_or_None)."""
    try:
        imap = _imap_connect(account, password)
        try:
            imap.select("INBOX", readonly=True)
        finally:
            try:
                imap.logout()
            except Exception:
                pass
    except Exception as e:
        return False, _friendly_imap_error(e)
    try:
        smtp = smtplib.SMTP(account["smtp_host"], int(account["smtp_port"]),
                            timeout=20)
        try:
            smtp.starttls()
            smtp.login(account["email"], password)
        finally:
            try:
                smtp.quit()
            except Exception:
                pass
    except Exception as e:
        return False, _friendly_imap_error(e)
    return True, None


def fetch_inbox(account, password, limit=25, saver=None):
    """Fetch the newest `limit` messages. Returns (messages, error).
    messages are parse_message dicts with a 'uid' key. saver (optional)
    is passed to parse_message so attachments are stored on disk as
    they are parsed — the bytes only exist here."""
    try:
        imap = _imap_connect(account, password)
    except Exception as e:
        return [], _friendly_imap_error(e)
    try:
        typ, _ = imap.select("INBOX", readonly=True)
        if typ != "OK":
            return [], "Could not open the inbox."
        typ, data = imap.search(None, "ALL")
        if typ != "OK" or not data or not data[0]:
            return [], None
        uids = data[0].split()
        out = []
        for uid in uids[-limit:]:
            try:
                typ, mdata = imap.fetch(uid, "(RFC822)")
                if typ != "OK" or not mdata or not mdata[0]:
                    continue
                raw = mdata[0][1] if isinstance(mdata[0], tuple) else None
                if not raw:
                    continue
                parsed = parse_message(raw, saver=saver)
                if parsed:
                    parsed["uid"] = uid.decode() if isinstance(uid, bytes) else str(uid)
                    out.append(parsed)
            except Exception:
                continue
        return list(reversed(out)), None
    except Exception as e:
        return [], _friendly_imap_error(e)
    finally:
        try:
            imap.logout()
        except Exception:
            pass


def send_mail(account, password, to_addr, subject, body, attachments=None):
    """Send one mail via SMTP. Called ONLY from an approved preview.
    attachments (optional): [{"name","url"}] — each url must be
    /uploads/<basename>; per-file cap 10 MiB, total cap 25 MiB; a path
    outside uploads/ is never attached (see _build_send_message)."""
    subj = (subject or "").strip()[:500]
    msg = _build_send_message(account, to_addr, subject, body, attachments)
    smtp = smtplib.SMTP(account["smtp_host"], int(account["smtp_port"]), timeout=20)
    try:
        smtp.starttls()
        smtp.login(account["email"], password)
        smtp.send_message(msg)
    finally:
        try:
            smtp.quit()
        except Exception:
            pass
    return {"sent": True, "to": to_addr, "subject": subj,
            "attachments": len(attachments or [])}

# ---------------------------------------------------------------- previews

def _create_preview(conn, user_id, kind, summary, payload, ttl_hours=1):
    """Insert an ai_previews row (same shape server.py uses for AI chat).
    Returns the token the user approves/rejects in the UI."""
    token = secrets.token_urlsafe(24)
    expires = (datetime.utcnow() + timedelta(hours=ttl_hours)).strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        "INSERT INTO ai_previews (token, user_id, kind, summary, payload, expires_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (token, user_id, kind, summary, json.dumps(payload, ensure_ascii=False), expires))
    return token


# ---------------------------------------------------------------- accounts

def _account_public(row):
    return {"id": row["id"], "provider": row["provider"], "email": row["email"],
            "poll_minutes": row["poll_minutes"], "last_sync_at": row["last_sync_at"],
            "last_error": row["last_error"], "created_at": row["created_at"]}


def _get_account(conn, user_id, account_id):
    row = conn.execute(
        "SELECT * FROM email_accounts WHERE id=? AND user_id=?",
        (account_id, user_id)).fetchone()
    return row


def connect_account(conn, user, body):
    """Validate + test + save a mailbox. The connection is TESTED first:
    a wrong app password is reported immediately, never saved silently."""
    ensure_tables(conn)
    provider = _clean(body.get("provider"), 20) or "gmail"
    if provider not in PROVIDERS:
        raise ValueError("unknown provider")
    preset = PROVIDERS[provider]
    email_addr = _clean(body.get("email"), 200, required=True, name="email").lower()
    if not _valid_email(email_addr):
        raise ValueError("invalid email address")
    app_pw = body.get("app_password")
    if not isinstance(app_pw, str) or not app_pw.strip():
        raise ValueError("app password is required")
    app_pw = app_pw.strip().replace(" ", "")
    if len(app_pw) < 8:
        raise ValueError("app password looks too short — Gmail app passwords are 16 letters")
    if provider == "custom":
        imap_host = _clean(body.get("imap_host"), 200, required=True, name="imap_host")
        smtp_host = _clean(body.get("smtp_host"), 200, required=True, name="smtp_host")
        imap_port = int(body.get("imap_port") or 993)
        smtp_port = int(body.get("smtp_port") or 587)
    else:
        imap_host, imap_port = preset["imap_host"], preset["imap_port"]
        smtp_host, smtp_port = preset["smtp_host"], preset["smtp_port"]
    account = {"email": email_addr, "imap_host": imap_host, "imap_port": imap_port,
               "smtp_host": smtp_host, "smtp_port": smtp_port}
    ok_conn, err_text = test_connection(account, app_pw)
    if not ok_conn:
        raise ValueError(err_text or "could not connect to the mail server")
    poll_minutes = body.get("poll_minutes")
    try:
        poll_minutes = int(poll_minutes) if poll_minutes is not None else 15
    except (TypeError, ValueError):
        poll_minutes = 15
    poll_minutes = min(120, max(5, poll_minutes))
    enc = encrypt_password(app_pw)
    cur = conn.execute(
        "INSERT INTO email_accounts (user_id, provider, email, imap_host, imap_port, "
        "smtp_host, smtp_port, enc_password, poll_minutes, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?) "
        "ON CONFLICT(user_id, email) DO UPDATE SET provider=excluded.provider, "
        "imap_host=excluded.imap_host, imap_port=excluded.imap_port, "
        "smtp_host=excluded.smtp_host, smtp_port=excluded.smtp_port, "
        "enc_password=excluded.enc_password, poll_minutes=excluded.poll_minutes, "
        "last_error=NULL",
        (user["id"], provider, email_addr, imap_host, imap_port, smtp_host, smtp_port,
         enc, poll_minutes, _now()))
    conn.commit()
    row = conn.execute("SELECT * FROM email_accounts WHERE id=?",
                       (cur.lastrowid or conn.execute(
                           "SELECT id FROM email_accounts WHERE user_id=? AND email=?",
                           (user["id"], email_addr)).fetchone()["id"],)).fetchone()
    db.audit(conn, user["id"], "email_connect",
             "provider=%s email=%s" % (provider, email_addr))
    conn.commit()
    return _account_public(row)


def list_accounts(conn, user):
    ensure_tables(conn)
    rows = conn.execute(
        "SELECT * FROM email_accounts WHERE user_id=? ORDER BY id",
        (user["id"],)).fetchall()
    return [_account_public(r) for r in rows]


def disconnect_account(conn, user, account_id):
    row = _get_account(conn, user["id"], account_id)
    if row is None:
        raise ValueError("account not found")
    conn.execute("DELETE FROM email_messages WHERE account_id=?", (account_id,))
    conn.execute("DELETE FROM email_accounts WHERE id=?", (account_id,))
    db.audit(conn, user["id"], "email_disconnect", "email=%s" % row["email"])
    conn.commit()
    return {"disconnected": True, "email": row["email"]}


# ---------------------------------------------------------------- sync + rules

def _store_messages(conn, user, account, messages, lang, saver=None):
    """Upsert fetched messages; returns the NEW ones (never seen before).

    Attachments are stored at parse time (fetch_inbox -> parse_message
    with the saver — the payload bytes only exist there), so by the time
    messages reach here their records are already enriched; this
    function persists those enriched records verbatim in
    email_messages.attachments JSON and echoes them in the returned
    new-message dicts, so the rules pipeline sees the stored paths.
    saver is accepted (same saver the sync passes to fetch_inbox) for
    the call chain; a legacy {"name","size"} record arriving here has
    no bytes left to store and is normalised to stored=None +
    error 'unreadable' rather than a fake stored path.

    Insert oldest-first: fetch_inbox returns newest-first, but the DB id
    must grow with arrival order (uid / received_at), so `ORDER BY id
    DESC` lists newest first AND id 1 is the oldest mail. Storing in
    fetch order silently inverted id order vs uid order — asking for
    message id=1 then returned the NEWEST mail's triage, not the first
    mail's (the Dec 1 mock-test failure: shop-offer triage for the
    assignment mail)."""
    new = []
    for m in reversed(messages):
        kind, reason = classify_email(m["subject"], m["body"], lang)
        atts = [_normalize_attachment_record(a)
                for a in (m.get("attachments") or [])]
        cur = conn.execute(
            "INSERT OR IGNORE INTO email_messages "
            "(user_id, account_id, uid, sender, subject, snippet, body, received_at, "
            "triage, triage_reason, attachments) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], account["id"], m["uid"], m["sender"][:300], m["subject"][:500],
             m["snippet"], m["body"][:20000], m["received_at"], kind, reason,
             json.dumps(atts, ensure_ascii=False)))
        if cur.rowcount == 1:
            row = dict(m)
            row["id"] = cur.lastrowid
            row["triage"] = kind
            row["triage_reason"] = reason
            row["attachments"] = atts
            new.append(row)
    conn.commit()
    # Keep the caller's order (newest first) for rules/previews.
    new.reverse()
    return new


def apply_rules(conn, user, account, messages, lang="bn"):
    """Apply the user's automation rules to NEW messages. A rule NEVER
    sends mail or deletes anything: it creates a PREVIEW (reminder /
    reply draft) for the user to approve, or stars the message
    (non-destructive). Returns how many previews were created."""
    rules = conn.execute(
        "SELECT * FROM email_rules WHERE user_id=? AND enabled=1 ORDER BY id",
        (user["id"],)).fetchall()
    if not rules:
        return 0
    created = 0
    for m in messages:
        sender = (m.get("sender") or "").lower()
        subject = (m.get("subject") or "").lower()
        body = (m.get("body") or "").lower()
        for r in rules:
            ms = (r["match_sender"] or "").lower()
            mj = (r["match_subject"] or "").lower()
            mb = (r["match_body"] or "").lower()
            if ms and ms not in sender:
                continue
            if mj and mj not in subject:
                continue
            if mb and mb not in body:
                continue
            try:
                data = json.loads(r["action_data"] or "{}")
            except ValueError:
                data = {}
            if r["action"] == "star":
                conn.execute("UPDATE email_messages SET starred=1 WHERE id=?", (m["id"],))
                conn.commit()
            elif r["action"] == "reminder":
                title = (data.get("title") or m["subject"] or "Email task")[:200]
                summary = ("রিমাইন্ডার (ইমেইল থেকে): %s" % title) if lang == "bn" \
                    else ("Reminder (from email): %s" % title)
                _create_preview(conn, user["id"], "reminder_create", summary,
                                {"title": title, "due_at": data.get("due_at")})
                created += 1
            elif r["action"] == "draft_reply":
                d = draft_reply(m, lang)
                if data.get("body"):
                    d["body"] = data["body"]
                summary = ("উত্তরের খসড়া (ইমেইল থেকে): %s" % m["subject"][:120]) \
                    if lang == "bn" else ("Reply draft (from email): %s" % m["subject"][:120])
                _create_preview(conn, user["id"], "email_send", summary,
                                {"account_id": account["id"], "to": d["to"],
                                 "subject": d["subject"], "body": d["body"]})
                created += 1
            elif r["action"] == "make_assignment":
                # Analyse-first (2026-12-08, supersedes the 2026-12-06
                # auto-prepare): even a user-configured make_assignment
                # rule only ANALYSES the mail and queues a
                # teacher_task_approval preview asking
                # "আমি কি অ্যাসাইনমেন্টটি করবো?" — NO Word/PDF is built
                # before the user approves via
                # POST /api/email/approve-task. force=True because the
                # user's own rule matched this mail. Lazy import: a
                # top-level import would be circular. A failure must
                # never crash the sync — skip to the next rule. Only a
                # genuinely new approval preview is counted (dedupe).
                try:
                    from modules import mod_teacher_assignment
                except ImportError:
                    continue
                try:
                    result = mod_teacher_assignment \
                        .create_teacher_task_approval(
                            conn, user, account, m, lang, force=True)
                except Exception:
                    continue
                if result is not None and result[2]:
                    created += 1
    conn.commit()
    return created


def analyse_new_messages(conn, user, account, messages, lang="bn"):
    """Analyse-first hook (2026-12-08): every NEW mail from a real
    sync/poll is deep-analysed; a teacher task queues a
    teacher_task_approval preview (analysis + question_bn) and a
    notification — NO document is built before approval. Runs whether
    or not the user configured a rule. Returns how many approval
    previews were created. Never crashes the sync."""
    if not messages:
        return 0
    try:
        from modules import mod_teacher_assignment
    except ImportError:
        return 0
    created = 0
    for m in messages:
        try:
            result = mod_teacher_assignment.create_teacher_task_approval(
                conn, user, account, m, lang)
        except Exception:
            continue
        if result is not None and result[2]:
            created += 1
    return created


def poll_account(conn, user, account_id):
    """Fetch one mailbox now, store new mail, triage it, analyse
    teacher tasks (approval preview, no document yet), run the rules.
    Returns {synced, new_messages, previews_created, analyses_created}.
    Manual sync and the scheduler poll share this exact path."""
    ensure_tables(conn)
    row = _get_account(conn, user["id"], account_id)
    if row is None:
        raise ValueError("account not found")
    account = dict(row)
    try:
        password = decrypt_password(row["enc_password"])
    except ValueError:
        conn.execute("UPDATE email_accounts SET last_error=? WHERE id=?",
                     ("Stored credential could not be read. Reconnect the account.",
                      account_id))
        conn.commit()
        raise ValueError("Stored credential could not be read. Please reconnect the account.")
    lang = user.get("lang") or "bn"
    messages, err_text = fetch_inbox(account, password, limit=25,
                                     saver=save_attachment)
    if err_text:
        conn.execute("UPDATE email_accounts SET last_error=? WHERE id=?",
                     (err_text, account_id))
        conn.commit()
        raise ValueError(err_text)
    new = _store_messages(conn, user, account, messages, lang,
                          saver=save_attachment)
    analyses = analyse_new_messages(conn, user, account, new, lang)
    previews = apply_rules(conn, user, account, new, lang)
    conn.execute("UPDATE email_accounts SET last_sync_at=?, last_error=NULL WHERE id=?",
                 (_now(), account_id))
    db.audit(conn, user["id"], "email_sync",
             "account=%s new=%d previews=%d analyses=%d"
             % (account["email"], len(new), previews + analyses, analyses))
    conn.commit()
    return {"synced": len(messages), "new_messages": len(new),
            "previews_created": previews + analyses,
            "analyses_created": analyses}


def poll_due_accounts():
    """Scheduler hook: poll every account whose last sync is older than
    its poll interval. Runs only while the server runs. Never sends mail
    — rules only create previews. Returns (accounts_polled, previews)."""
    ensure_tables()
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM email_accounts").fetchall()
    except Exception:
        conn.close()
        return 0, 0
    polled, previews = 0, 0
    now = datetime.utcnow()
    for r in rows:
        try:
            interval = int(r["poll_minutes"] or 15)
        except (TypeError, ValueError):
            interval = 15
        last = None
        if r["last_sync_at"]:
            try:
                last = datetime.strptime(r["last_sync_at"], "%Y-%m-%d %H:%M:%S")
            except ValueError:
                last = None
        if last and (now - last) < timedelta(minutes=interval):
            continue
        user_row = conn.execute("SELECT * FROM users WHERE id=?", (r["user_id"],)).fetchone()
        if user_row is None:
            continue
        user = db.full_user(user_row)
        try:
            res = poll_account(conn, user, r["id"])
            polled += 1
            previews += res.get("previews_created", 0)
        except Exception:
            continue
    conn.close()
    return polled, previews


# ---------------------------------------------------------------- send preview

def execute_send_preview(conn, user, payload):
    """Run an approved email_send preview. Called only from
    server._execute_preview after the user approved the exact draft."""
    account_id = payload.get("account_id")
    to_addr = (payload.get("to") or "").strip()
    subject = (payload.get("subject") or "").strip()
    body = (payload.get("body") or "").strip()
    if not account_id or not _valid_email(to_addr):
        raise ValueError("recipient address is not valid")
    if not body:
        raise ValueError("message body is empty")
    if len(subject) > 500 or len(body) > 20000:
        raise ValueError("message is too long")
    row = _get_account(conn, user["id"], account_id)
    if row is None:
        raise ValueError("email account not found — reconnect it first")
    account = dict(row)
    password = decrypt_password(row["enc_password"])
    attachments = payload.get("attachments")
    if attachments is not None and not isinstance(attachments, list):
        raise ValueError("attachments must be a list")
    try:
        result = send_mail(account, password, to_addr, subject, body,
                           attachments=attachments)
    except ValueError:
        # Our own validation (bad attachment url, missing file, over a
        # size cap) — report it plainly, not as a mail-server error.
        raise
    except Exception as e:
        # Surface the mail server's own words (or the sandbox SMTP block)
        # as a clean 400 instead of a generic "internal error".
        raise ValueError(_friendly_imap_error(e))
    db.audit(conn, user["id"], "email_send",
             "to=%s subject=%.80s attachments=%d"
             % (to_addr, subject, len(attachments or [])))
    return result

def _assignment_preview_exists(conn, user_id, message_id):
    """True when a preview (email_send success or assignment_failed
    honest failure) already exists for one message id — mirrors the
    pipeline's dedupe, so apply_rules only counts genuinely new
    previews. message_id is the email_messages id (int); anything else
    cannot be matched, so False (count the token if one comes back)."""
    if not isinstance(message_id, int):
        return False
    rows = conn.execute(
        "SELECT payload FROM ai_previews WHERE user_id=? "
        "AND kind IN ('email_send', 'assignment_failed') "
        "AND status IN ('pending', 'executed')",
        (user_id,)).fetchall()
    for r in rows:
        try:
            payload = json.loads(r["payload"] or "{}")
        except ValueError:
            continue
        if payload.get("message_id") == message_id:
            return True
    return False


def _find_assignment_failed_preview(conn, user_id, message_id):
    """Latest assignment_failed preview queued for one message id.
    The pipeline queues it and returns None, so the manual endpoint
    uses this to return the failed preview's token. Returns
    (token, summary) or None."""
    if not isinstance(message_id, int):
        return None
    rows = conn.execute(
        "SELECT token, summary, payload FROM ai_previews "
        "WHERE user_id=? AND kind='assignment_failed' AND status='pending' "
        "ORDER BY id DESC LIMIT 20",
        (user_id,)).fetchall()
    for r in rows:
        try:
            payload = json.loads(r["payload"] or "{}")
        except ValueError:
            continue
        if payload.get("message_id") == message_id:
            return r["token"], r["summary"]
    return None


def _parse_preview_payload(raw):
    """Parse an ai_previews.payload value into a dict. A malformed
    payload must never crash the endpoint — fall back to {}."""
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
    except (ValueError, TypeError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _recent_sent_email_previews(conn, user_id):
    """Executed email_send previews from the last 7 days — the approval
    queue's 'sent' state (after auto-send / approval the queue item
    shows when it was sent). Handled BLC previews (blc_forum_reply,
    blc_assignment — 2026-12-08) are included too, so an executed
    forum reply or assignment draft shows in the same 'sent' list
    instead of vanishing from the queue with nowhere to be seen.
    handled_at is added by a parallel db.py migration: PRAGMA-check
    the column first and fall back to "" so this works with or
    without that migration. Each item:
    {token, kind, summary, status, created_at, handled_at, payload}."""
    cols = [r[1] for r in conn.execute("PRAGMA table_info(ai_previews)").fetchall()]
    has_handled = "handled_at" in cols
    cutoff = (datetime.utcnow() - timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S")
    if has_handled:
        rows = conn.execute(
            "SELECT token, kind, summary, status, created_at, handled_at, payload "
            "FROM ai_previews WHERE user_id=? AND kind IN "
            "('email_send', 'blc_forum_reply', 'blc_assignment') "
            "AND status='executed' AND created_at>=? "
            "ORDER BY handled_at DESC, id DESC LIMIT 20",
            (user_id, cutoff)).fetchall()
    else:
        rows = conn.execute(
            "SELECT token, kind, summary, status, created_at, payload "
            "FROM ai_previews WHERE user_id=? AND kind IN "
            "('email_send', 'blc_forum_reply', 'blc_assignment') "
            "AND status='executed' AND created_at>=? "
            "ORDER BY id DESC LIMIT 20",
            (user_id, cutoff)).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["payload"] = _parse_preview_payload(d.pop("payload", None))
        if d.get("handled_at") is None:
            d["handled_at"] = ""
        out.append(d)
    return out


# ---------------------------------------------------------------- HTTP dispatch

def _get_int(body, name, default=None):
    # server.py passes parse_qs dicts for GET (values are lists) and
    # plain JSON dicts for POST — unwrap a one-element list first.
    v = body.get(name)
    if isinstance(v, (list, tuple)):
        v = v[0] if v else None
    if v is None:
        return default
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def dispatch(handler, method, path, user, query):
    """Route /api/email/* — called from server._route with the request
    handler (for _json_body). Returns (status, payload) like ok()/err()."""
    conn = db.get_conn()
    try:
        ensure_tables(conn)
        body = {}
        _is_multipart = False
        _content_type = ""
        if method in ("POST", "PUT", "DELETE"):
            _headers = getattr(handler, "headers", None) or {}
            try:
                _content_type = _headers.get("Content-Type") or ""
            except Exception:
                _content_type = ""
            if "multipart/form-data" in _content_type:
                # Multipart bodies are NOT JSON: _json_body would raise
                # "invalid JSON body". Leave body empty; the
                # create-send-preview branch parses the raw body itself.
                _is_multipart = True
            else:
                try:
                    body = handler._json_body() or {}
                except Exception as e:
                    return _err(str(e)[:200], 400)
        lang = user.get("lang") or "bn"

        if path == "/api/email/connect" and method == "POST":
            try:
                account = connect_account(conn, user, body)
            except ValueError as e:
                return _err(str(e), 400)
            return _ok({"account": account})

        if path == "/api/email/accounts" and method == "GET":
            return _ok({"accounts": list_accounts(conn, user),
                        "providers": {k: {"label": v["label"], "help": v["help"]}
                                      for k, v in PROVIDERS.items()}})

        if path == "/api/email/disconnect" and method == "POST":
            try:
                return _ok(disconnect_account(conn, user, _get_int(body, "account_id")))
            except ValueError as e:
                return _err(str(e), 404)

        if path == "/api/email/sync" and method == "POST":
            try:
                return _ok(poll_account(conn, user, _get_int(body, "account_id")))
            except ValueError as e:
                return _err(str(e), 400)

        if path == "/api/email/inbox" and method == "GET":
            account_id = _get_int(query, "account_id")
            if not account_id:
                return _err("account_id is required", 400)
            row = _get_account(conn, user["id"], account_id)
            if row is None:
                return _err("account not found", 404)
            if not row["last_sync_at"]:
                # First open: fetch now so the inbox is not empty.
                try:
                    poll_account(conn, user, account_id)
                    row = _get_account(conn, user["id"], account_id)
                except ValueError as e:
                    return _err(str(e), 400)
            rows = conn.execute(
                "SELECT id, sender, subject, snippet, received_at, triage, "
                "triage_reason, is_read, starred, attachments FROM email_messages "
                "WHERE user_id=? AND account_id=? "
                "ORDER BY received_at DESC, id DESC LIMIT 25",
                (user["id"], account_id)).fetchall()
            messages = []
            for r in rows:
                d = dict(r)
                try:
                    d["attachments"] = json.loads(d.get("attachments") or "[]")
                except ValueError:
                    d["attachments"] = []
                messages.append(d)
            return _ok({"account": _account_public(row),
                        "messages": messages})

        if path == "/api/email/message" and method == "GET":
            mid = _get_int(query, "id")
            row = conn.execute(
                "SELECT * FROM email_messages WHERE id=? AND user_id=?",
                (mid, user["id"])).fetchone()
            if row is None:
                return _err("message not found", 404)
            conn.execute("UPDATE email_messages SET is_read=1 WHERE id=?", (mid,))
            conn.commit()
            d = dict(row)
            try:
                d["attachments"] = json.loads(d.get("attachments") or "[]")
            except ValueError:
                d["attachments"] = []
            return _ok({"message": d})

        if path == "/api/email/draft-reply" and method == "POST":
            mid = _get_int(body, "message_id")
            row = conn.execute(
                "SELECT * FROM email_messages WHERE id=? AND user_id=?",
                (mid, user["id"])).fetchone()
            if row is None:
                return _err("message not found", 404)
            return _ok({"draft": draft_reply(dict(row), lang)})

        if path == "/api/email/create-send-preview" and method == "POST":
            # Compose attachments: multipart/form-data (fields to/subject/
            # body + 0..n files under field name "files") AND the existing
            # JSON path (optional "attachments": [{"name","url"}]).
            # Files are stored with the same saver as inbound mail; the
            # preview payload carries {"name","url"} so the UI can show
            # file names before approval, and execute_send_preview sends
            # exactly those attachments after approval.
            attachments = []
            if _is_multipart:
                fields, files = _parse_multipart_form(
                    handler._read_body(), _content_type)
                mbody = fields
                for fname, data in files.get("files", []):
                    if not fname:
                        continue
                    rec = save_attachment(fname, data)
                    if rec["error"] == "too_large":
                        raise ValueError("attachment too large: %s (max 10 MB)"
                                         % rec["name"])
                    if rec["error"] == "unsupported_type":
                        raise ValueError("unsupported attachment type: %s "
                                         "(pdf, docx, txt or md only)" % rec["name"])
                    if rec["error"]:
                        raise ValueError("attachment unreadable: %s" % rec["name"])
                    attachments.append({"name": rec["name"], "url": rec["stored"]})
            else:
                mbody = body
                raw_atts = body.get("attachments")
                if raw_atts is not None:
                    if not isinstance(raw_atts, list):
                        raise ValueError("attachments must be a list")
                    for att in raw_atts:
                        if not isinstance(att, dict) or not att.get("name") \
                                or not att.get("url"):
                            raise ValueError("each attachment needs a name and url")
                        _validate_upload_url(att.get("url"))
                        attachments.append({"name": str(att["name"])[:200],
                                            "url": att["url"]})
            account_id = _get_int(mbody, "account_id")
            to_addr = _clean(mbody.get("to"), 200, required=True, name="to")
            subject = _clean(mbody.get("subject"), 500) or ""
            text = _clean(mbody.get("body"), 20000, required=True, name="body")
            if not _valid_email(to_addr):
                raise ValueError("recipient address is not valid")
            if _get_account(conn, user["id"], account_id) is None:
                return _err("email account not found", 404)
            # JSON-only: an edited assignment draft may carry the
            # original assignment block + message link + auto flag so
            # the replacement preview (and the sent record after
            # approval) keeps the topic and download links. Strictly
            # validated — anything else is rejected, never stored.
            assignment = None
            message_id = None
            auto = None
            if not _is_multipart:
                assignment = _validate_assignment_block(mbody.get("assignment"))
                if "message_id" in mbody:
                    message_id = _get_int(mbody, "message_id")
                    if message_id is None:
                        raise ValueError("message_id must be an integer")
                if "auto" in mbody:
                    if not isinstance(mbody.get("auto"), bool):
                        raise ValueError("auto must be true or false")
                    auto = mbody["auto"]
            summary = ("ইমেইল পাঠানো হবে: %s — %s" % (to_addr, subject[:100])) \
                if lang == "bn" else ("Send email to: %s — %s" % (to_addr, subject[:100]))
            payload = {"account_id": account_id, "to": to_addr,
                       "subject": subject, "body": text}
            if attachments:
                payload["attachments"] = attachments
            if assignment is not None:
                payload["assignment"] = assignment
            if message_id is not None:
                payload["message_id"] = message_id
            if auto is not None:
                payload["auto"] = auto
            token = _create_preview(conn, user["id"], "email_send", summary, payload)
            conn.commit()
            preview = {"kind": "email_send", "summary": summary, "token": token}
            if attachments:
                preview["attachments"] = attachments
            return _ok({"preview": preview})

        if path == "/api/email/make-assignment" and method == "POST":
            # Manual trigger: prepare the assignment for one cached
            # message. Owner-checked (user_id must match, else 404).
            mid = _get_int(body, "message_id")
            row = conn.execute(
                "SELECT * FROM email_messages WHERE id=? AND user_id=?",
                (mid, user["id"])).fetchone()
            if row is None:
                return _err("message not found", 404)
            try:
                from modules import mod_teacher_assignment
            except ImportError:
                return _err("assignment builder is not available yet", 503)
            account_row = _get_account(conn, user["id"], row["account_id"])
            if account_row is None:
                return _err("email account not found", 404)
            try:
                result = mod_teacher_assignment.make_assignment_for_message(
                    conn, user, dict(account_row), dict(row), lang)
            except ValueError as e:
                return _err(str(e)[:200], 400)
            except Exception:
                return _err("could not prepare the assignment", 500)
            conn.commit()
            token = _preview_token_of(result)
            # Success previews from the pipeline are kind "email_send"
            # (draft reply + attached assignment); a dict result may
            # carry its own kind.
            kind = "email_send"
            if isinstance(result, dict):
                kind = result.get("kind") or kind
                if token is None and result.get("ok") is False:
                    return _err(result.get("error")
                                or "could not prepare the assignment", 400)
            elif isinstance(result, (tuple, list)) and len(result) >= 2:
                kind = result[1] or kind
            if token is None:
                # The pipeline queues an assignment_failed preview and
                # returns None: return THAT preview's token (and its
                # honest reason) with the 400, so the UI can show the
                # failure queue item instead of a bare error.
                failed = _find_assignment_failed_preview(conn, user["id"], mid)
                if failed is not None:
                    ftoken, fsummary = failed
                    return 400, {"ok": False,
                                 "error": fsummary or
                                 "no readable assignment attachment in this message",
                                 "preview_token": ftoken,
                                 "kind": "assignment_failed"}
                return _err("no readable assignment attachment in this message", 400)
            return _ok({"preview_token": token, "kind": kind})

        if path == "/api/email/approve-task" and method == "POST":
            # Analyse-first gate (2026-12-08): {token, decision:
            # "approve"|"reject"} for a teacher_task_approval preview.
            # Approve builds Word+PDF and queues the email_send draft
            # preview (still preview-before-send — nothing is sent).
            # Reject marks it handled and creates nothing. This kind
            # must NOT go through /api/ai/approve (server.py does not
            # know it); this endpoint is its only approval path.
            try:
                from modules import mod_teacher_assignment
            except ImportError:
                return _err("assignment builder is not available yet", 503)
            token = body.get("token")
            decision = body.get("decision")
            if not isinstance(token, str) or not token.strip():
                return _err("token is required", 400)
            if decision not in ("approve", "reject"):
                return _err("decision must be approve or reject", 400)
            try:
                result = mod_teacher_assignment.approve_teacher_task(
                    conn, user, token.strip(), decision, lang)
            except LookupError as e:
                return _err(str(e), 404)
            except TimeoutError as e:
                return _err(str(e), 410)
            except ValueError as e:
                return _err(str(e)[:200], 400)
            return _ok(result)

        if path == "/api/email/previews" and method == "GET":
            rows = conn.execute(
                "SELECT token, kind, summary, created_at, payload FROM ai_previews "
                "WHERE user_id=? AND status='pending' AND expires_at>? "
                "ORDER BY id DESC LIMIT 20",
                (user["id"], _now())).fetchall()
            previews = []
            for r in rows:
                d = dict(r)
                d["payload"] = _parse_preview_payload(d.pop("payload", None))
                # Analyse-first: lift analysis + the approval question
                # to the item level too (payload keeps them as well),
                # so the frontend can render the card without digging.
                if isinstance(d["payload"].get("analysis"), dict):
                    d["analysis"] = d["payload"]["analysis"]
                if d["payload"].get("question_bn"):
                    d["question_bn"] = d["payload"]["question_bn"]
                if d["payload"].get("question_en"):
                    d["question_en"] = d["payload"]["question_en"]
                previews.append(d)
            return _ok({"previews": previews,
                        "sent": _recent_sent_email_previews(conn, user["id"])})

        if path == "/api/email/rules" and method == "GET":
            rows = conn.execute(
                "SELECT * FROM email_rules WHERE user_id=? ORDER BY id",
                (user["id"],)).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                try:
                    d["action_data"] = json.loads(d.get("action_data") or "{}")
                except ValueError:
                    d["action_data"] = {}
                out.append(d)
            return _ok({"rules": out})

        if path == "/api/email/rules" and method == "POST":
            name = _clean(body.get("name"), 100, required=True, name="name")
            action = _clean(body.get("action"), 20, required=True, name="action")
            if action not in ("reminder", "draft_reply", "star", "make_assignment"):
                raise ValueError("action must be reminder, draft_reply, star or make_assignment")
            ms = _clean(body.get("match_sender"), 200) or ""
            mj = _clean(body.get("match_subject"), 200) or ""
            mb = _clean(body.get("match_body"), 200) or ""
            if not (ms or mj or mb):
                raise ValueError("give at least one match condition (sender, subject or text)")
            data = body.get("action_data") or {}
            if not isinstance(data, dict):
                raise ValueError("action_data must be an object")
            cur = conn.execute(
                "INSERT INTO email_rules (user_id, name, match_sender, match_subject, "
                "match_body, action, action_data, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (user["id"], name, ms, mj, mb, action,
                 json.dumps(data, ensure_ascii=False), _now()))
            conn.commit()
            return _ok({"rule_id": cur.lastrowid})

        if path == "/api/email/rules/delete" and method == "POST":
            rid = _get_int(body, "rule_id")
            cur = conn.execute("DELETE FROM email_rules WHERE id=? AND user_id=?",
                               (rid, user["id"]))
            conn.commit()
            if cur.rowcount != 1:
                return _err("rule not found", 404)
            return _ok({"deleted": True})

        if path == "/api/email/star" and method == "POST":
            mid = _get_int(body, "message_id")
            starred = 1 if body.get("starred") else 0
            cur = conn.execute(
                "UPDATE email_messages SET starred=? WHERE id=? AND user_id=?",
                (starred, mid, user["id"]))
            conn.commit()
            if cur.rowcount != 1:
                return _err("message not found", 404)
            return _ok({"starred": bool(starred)})

        return _err("not found", 404)
    except ValueError as e:
        return _err(str(e), 400)
    except sqlite3.Error as e:
        return _err("database error: %s" % e, 500)
    finally:
        conn.close()
