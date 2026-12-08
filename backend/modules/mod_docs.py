"""Notes, document drafts, file vault, summariser & translation drafts.

Category 10 Work/Productivity/Documents, features 226, 228, 230, 231,
233, 234, 236, 237, 238, 239, 240, 241, 242, 243, 244, 245, 246, 247,
248, 249, 250.

Honesty rules built in:
- Summaries are EXTRACTIVE (sentences copied from your own text).
- Translations are word-list DRAFTS, labelled as drafts, never
  auto-submitted or treated as accurate.
- Document drafts (CV, letter, invoice, ...) are formatted from
  fields YOU type; nothing is invented for you — empty fields stay
  as [fill in] placeholders.
- The accounts organiser stores service + username + hint ONLY.
  It NEVER stores a password.
- PDF summarising reads only text-based PDFs; scanned/image PDFs
  are reported honestly as unreadable, never guessed.

Upload note: the v2 dispatcher calls handler._json_body() for every
POST before routing, so multipart is rejected with 400 before it
reaches this module. Uploads are therefore sent as JSON base64
({filename, data_b64}); the handler also accepts real multipart if
the loader is ever fixed.
"""
import base64
import io
import json
import os
import re
import secrets
import zipfile
import zlib

import db
from modules._common import (
    ok, err, clean_str, clean_int, clean_enum, page_params, own_row,
    audit_action, row_dicts,
)

META = {
    "slug": "docs",
    "title_bn": "ডকুমেন্ট",
    "title_en": "Documents",
    "group_bn": "কাজ",
    "group_en": "Work",
    "icon": "📄",
    "features": [226, 228, 230, 231, 233, 234, 236, 237, 238, 239, 240,
                 241, 242, 243, 244, 245, 246, 247, 248, 249, 250,
                 227, 229, 232, 235],
}

TABLES = [
    """CREATE TABLE IF NOT EXISTS docs_notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL DEFAULT '',
        body TEXT NOT NULL DEFAULT '',
        tags TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS docs_documents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        doc_type TEXT NOT NULL DEFAULT 'letter',
        title TEXT NOT NULL DEFAULT '',
        fields TEXT NOT NULL DEFAULT '{}',
        body TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'draft',
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS docs_signatures (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL, doc_id INTEGER,
        signer_name TEXT NOT NULL, signer_role TEXT NOT NULL DEFAULT '',
        signer_email TEXT NOT NULL DEFAULT '',
        page_no INTEGER NOT NULL DEFAULT 1, position TEXT NOT NULL DEFAULT 'bottom right',
        status TEXT NOT NULL DEFAULT 'draft',
        signature_data TEXT NOT NULL DEFAULT '',
        signed_at TEXT, note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS docs_vault (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        filename TEXT NOT NULL DEFAULT '',
        stored_url TEXT NOT NULL DEFAULT '',
        size INTEGER NOT NULL DEFAULT 0,
        mime_kind TEXT NOT NULL DEFAULT '',
        folder TEXT NOT NULL DEFAULT 'general',
        tags TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS docs_goals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL DEFAULT '',
        target_value REAL NOT NULL DEFAULT 0,
        unit TEXT NOT NULL DEFAULT '',
        progress_value REAL NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS docs_habits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS docs_habit_checks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        habit_id INTEGER NOT NULL REFERENCES docs_habits(id) ON DELETE CASCADE,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        check_date TEXT NOT NULL DEFAULT (date('now')),
        UNIQUE(habit_id, check_date)
    )""",
    """CREATE TABLE IF NOT EXISTS docs_accounts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        service TEXT NOT NULL DEFAULT '',
        username TEXT NOT NULL DEFAULT '',
        hint TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS docs_leave (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        leave_type TEXT NOT NULL DEFAULT 'casual',
        days REAL NOT NULL DEFAULT 0,
        start_date TEXT,
        end_date TEXT,
        reason TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'planned',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS docs_focus (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        task TEXT NOT NULL DEFAULT '',
        minutes INTEGER NOT NULL DEFAULT 0,
        kind TEXT NOT NULL DEFAULT 'focus',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    # --- v3 additions (features 227, 229, 232, 235) ---
    """CREATE TABLE IF NOT EXISTS docs_meetings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL DEFAULT '',
        meeting_date TEXT NOT NULL,
        start_time TEXT NOT NULL DEFAULT '10:00',
        end_time TEXT NOT NULL DEFAULT '10:30',
        guests TEXT NOT NULL DEFAULT '',
        agenda TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'draft',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS docs_priorities (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL DEFAULT '',
        category TEXT NOT NULL DEFAULT 'work',
        importance INTEGER NOT NULL DEFAULT 3,
        urgency INTEGER NOT NULL DEFAULT 3,
        due_date TEXT,
        status TEXT NOT NULL DEFAULT 'todo',
        subtasks TEXT NOT NULL DEFAULT '[]',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS docs_sheets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL DEFAULT '',
        kind TEXT NOT NULL DEFAULT 'expense',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS docs_sheet_rows (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sheet_id INTEGER NOT NULL REFERENCES docs_sheets(id) ON DELETE CASCADE,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        row_date TEXT,
        category TEXT NOT NULL DEFAULT '',
        label TEXT NOT NULL DEFAULT '',
        amount REAL,
        source TEXT NOT NULL DEFAULT '',
        note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS docs_clients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL DEFAULT '',
        platform TEXT NOT NULL DEFAULT 'direct',
        project TEXT NOT NULL DEFAULT '',
        budget REAL,
        deadline TEXT,
        status TEXT NOT NULL DEFAULT 'active',
        contact TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS docs_client_tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        client_id INTEGER NOT NULL REFERENCES docs_clients(id) ON DELETE CASCADE,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL DEFAULT '',
        done INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]

MAX_FILE = 5 * 1024 * 1024
DOC_TYPES = ("letter", "cv", "cover_letter", "application", "invoice",
             "presentation", "leave_application", "tax_checklist",
             "interview_prep", "email_draft")
LEAVE_TYPES = ("casual", "sick", "annual", "other")

_STOP = set(
    "the a an and or of to in on for with is are was were be been it its this that "
    "আমি তুমি আপনি সে আমরা তারা এই ওই কি কী যে যারা এবং অথবা কিন্তু থেকে করে ".split()
)

# ---------------- shared helpers ----------------

def _sentences(text):
    parts = re.split(r"(?<=[.!?।\n])\s+", (text or "").strip())
    return [p.strip() for p in parts if p.strip()]


def _extractive_summary(text, n=3):
    sents = _sentences(text)
    if not sents:
        return {"summary": "", "sentences": []}
    freq = {}
    for s in sents:
        for w in re.findall(r"[\w\u0980-\u09FF]+", s.lower()):
            if w not in _STOP:
                freq[w] = freq.get(w, 0) + 1
    scored = []
    for i, s in enumerate(sents):
        score = sum(freq.get(w, 0) for w in re.findall(r"[\w\u0980-\u09FF]+", s.lower()))
        scored.append((score, i, s))
    scored.sort(key=lambda x: (-x[0], x[1]))
    picked = sorted(scored[: max(1, min(n, len(sents)))], key=lambda x: x[1])
    top = [s for _, _, s in picked]
    return {"summary": " ".join(top), "sentences": top}


def _file_kind(data, filename):
    ext = (filename.rsplit(".", 1)[-1].lower() if "." in filename else "")
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if data[:3] == b"\xff\xd8\xff":
        return "jpg"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    if data[:5] == b"%PDF-":
        return "pdf"
    if data[:4] == b"PK\x03\x04" and ext in ("docx", "xlsx", "pptx"):
        return ext
    if ext in ("txt", "md", "csv"):
        try:
            data.decode("utf-8")
            return ext
        except UnicodeDecodeError:
            return None
    return None


def _save_upload(data, ext):
    up = os.path.join(db.BASE_DIR, "uploads")
    os.makedirs(up, exist_ok=True)
    name = secrets.token_hex(8) + "." + ext
    with open(os.path.join(up, name), "wb") as f:
        f.write(data)
    return "/uploads/" + name


def _delete_upload(url):
    try:
        if url and url.startswith("/uploads/"):
            name = os.path.basename(url)
            if name and ".." not in name and "/" not in name:
                p = os.path.join(db.BASE_DIR, "uploads", name)
                if os.path.isfile(p):
                    os.remove(p)
    except OSError:
        pass


def _parse_multipart(body, content_type):
    m = re.search(r"boundary=(.+)", content_type or "")
    if not m:
        return {}, {}
    boundary = m.group(1).strip().strip('"').encode()
    fields, files = {}, {}
    for part in body.split(b"--" + boundary):
        if not part or b"\r\n\r\n" not in part:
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
            files[name] = (filename, content)
        else:
            fields[name] = content.decode("utf-8", "replace")
    return fields, files


def _file_from_body(h, body):
    if body.get("data_b64") and body.get("filename"):
        try:
            data = base64.b64decode(body["data_b64"], validate=True)
        except Exception:
            raise ValueError("file is not valid base64")
        return body["filename"], data
    ctype = (h.headers.get("Content-Type") or "") if h is not None else ""
    if "multipart/form-data" in ctype and h is not None:
        fields, files = _parse_multipart(h._read_body(), ctype)
        if "file" in files:
            return files["file"]
        if fields.get("filename") and fields.get("data_b64"):
            try:
                return fields["filename"], base64.b64decode(fields["data_b64"])
            except Exception:
                raise ValueError("file is not valid base64")
    return None, None


def _clean_fields(raw):
    """fields may be a dict or a JSON string; every value is a short string
    or a list of short strings (invoice items / slide points)."""
    if raw is None:
        return {}
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except Exception:
            raise ValueError("fields must be a JSON object")
    if not isinstance(raw, dict):
        raise ValueError("fields must be a JSON object")
    out = {}
    for k, v in raw.items():
        key = clean_str(str(k), 60, name="field name")
        if isinstance(v, list):
            cleaned = []
            for x in v[:50]:
                if isinstance(x, dict):
                    item = {}
                    for ik, iv in x.items():
                        ikey = clean_str(str(ik), 60, name="field name")
                        if ikey == "amount":
                            try:
                                item[ikey] = float(iv)
                            except (TypeError, ValueError):
                                item[ikey] = 0.0
                        else:
                            item[ikey] = clean_str("" if iv is None else str(iv), 500, name="field value")
                    cleaned.append(item)
                else:
                    cleaned.append(clean_str(str(x), 500, name="field value"))
            out[key] = cleaned
        else:
            out[key] = clean_str("" if v is None else str(v), 2000, name="field value")
    return out


def _f(fields, key, default="[fill in]"):
    v = fields.get(key)
    if v is None or (isinstance(v, str) and not v.strip()):
        return default
    if isinstance(v, list):
        return "\n".join("• " + x for x in v) if v else default
    return str(v)


def _money(n):
    try:
        return "৳{:,.0f}".format(float(n))
    except (TypeError, ValueError):
        return str(n)


# ---------------- document templates ----------------

def render_document(doc_type, fields):
    """Renders a draft from user-supplied fields only. Missing fields
    stay as [fill in] — nothing is invented."""
    if doc_type == "cv":
        return ("CURRICULUM VITAE\n\n%(name)s — %(title)s\n"
                "Email: %(email)s | Phone: %(phone)s\n\n"
                "EDUCATION\n%(education)s\n\nEXPERIENCE\n%(experience)s\n\n"
                "SKILLS\n%(skills)s\n" % {
                    "name": _f(fields, "name"), "title": _f(fields, "title"),
                    "email": _f(fields, "email"), "phone": _f(fields, "phone"),
                    "education": _f(fields, "education"),
                    "experience": _f(fields, "experience"),
                    "skills": _f(fields, "skills")})
    if doc_type == "cover_letter":
        return ("Dear Hiring Manager at %(company)s,\n\n"
                "I am applying for the position of %(position)s. %(intro)s\n\n"
                "%(body)s\n\nThank you for your consideration.\n\n"
                "Sincerely,\n%(name)s\n%(email)s | %(phone)s\n" % {
                    "company": _f(fields, "company"), "position": _f(fields, "position"),
                    "intro": _f(fields, "intro", ""), "body": _f(fields, "body"),
                    "name": _f(fields, "name"), "email": _f(fields, "email"),
                    "phone": _f(fields, "phone")})
    if doc_type == "application":
        return ("APPLICATION LETTER\n\nTo: %(to)s\nSubject: %(subject)s\n\n"
                "Dear %(to)s,\n\n%(body)s\n\nSincerely,\n%(name)s\n"
                "Date: %(date)s\n" % {
                    "to": _f(fields, "to"), "subject": _f(fields, "subject"),
                    "body": _f(fields, "body"), "name": _f(fields, "name"),
                    "date": _f(fields, "date")})
    if doc_type == "letter":
        return ("%(subject)s\n\nDear %(to)s,\n\n%(body)s\n\n"
                "Regards,\n%(name)s\n%(date)s\n" % {
                    "subject": _f(fields, "subject", ""), "to": _f(fields, "to"),
                    "body": _f(fields, "body"), "name": _f(fields, "name"),
                    "date": _f(fields, "date")})
    if doc_type == "email_draft":
        # ID 226: the 'tone' field actually changes the draft. The user's own
        # body text is kept verbatim in every tone — only the greeting,
        # framing and sign-off change. Unknown/missing tone -> friendly.
        tone = str(fields.get("tone") or "friendly").strip().lower()
        if tone not in ("formal", "friendly", "short"):
            tone = "friendly"
        if tone == "formal":
            return ("To: %(to)s\nSubject: %(subject)s\n\nDear %(to)s,\n\n"
                    "I am writing regarding \"%(subject)s\".\n\n"
                    "%(body)s\n\nThank you for your attention to this matter. "
                    "I look forward to your reply.\n\nRespectfully,\n%(name)s\n" % {
                        "to": _f(fields, "to"), "subject": _f(fields, "subject"),
                        "body": _f(fields, "body"), "name": _f(fields, "name")})
        if tone == "short":
            return ("To: %(to)s\nSubject: %(subject)s\n\nHi %(to)s — %(body)s\n\n"
                    "Thanks,\n%(name)s\n" % {
                        "to": _f(fields, "to"), "subject": _f(fields, "subject"),
                        "body": _f(fields, "body"), "name": _f(fields, "name")})
        return ("To: %(to)s\nSubject: %(subject)s\n\nDear %(to)s,\n\n"
                "%(body)s\n\nBest regards,\n%(name)s\n" % {
                    "to": _f(fields, "to"), "subject": _f(fields, "subject"),
                    "body": _f(fields, "body"), "name": _f(fields, "name")})
    if doc_type == "invoice":
        items = fields.get("items")
        lines, total = [], 0.0
        if isinstance(items, list):
            for it in items:
                if isinstance(it, dict):
                    desc = str(it.get("desc", ""))[:200]
                    try:
                        amt = float(it.get("amount", 0))
                    except (TypeError, ValueError):
                        amt = 0.0
                    total += amt
                    lines.append("%s — %s" % (desc, _money(amt)))
                else:
                    lines.append(str(it)[:200])
        elif isinstance(items, str) and items.strip():
            lines.append(items)
        return ("INVOICE (DRAFT)\n\nBill to: %(client)s\nDate: %(date)s\n\n"
                "%(lines)s\n\nTOTAL: %(total)s\nPayment: %(payment)s\n"
                "Due date: %(due)s\n\nNote: draft only — check amounts before sending.\n" % {
                    "client": _f(fields, "client"), "date": _f(fields, "date"),
                    "lines": "\n".join(lines) if lines else "[fill in]",
                    "total": _money(total), "payment": _f(fields, "payment"),
                    "due": _f(fields, "due")})
    if doc_type == "presentation":
        points = fields.get("points")
        if isinstance(points, list):
            slides = "\n".join("Slide %d: %s" % (i + 1, p) for i, p in enumerate(points))
        elif isinstance(points, str):
            slides = points
        else:
            slides = "[fill in]"
        return ("PRESENTATION OUTLINE (DRAFT)\n\nTopic: %(topic)s\n"
                "Audience: %(audience)s\n\n%(slides)s\n\n"
                "Closing: %(closing)s\n" % {
                    "topic": _f(fields, "topic"), "audience": _f(fields, "audience"),
                    "slides": slides, "closing": _f(fields, "closing", "")})
    if doc_type == "leave_application":
        return ("LEAVE APPLICATION\n\nTo: %(manager)s\nSubject: %(leave_type)s leave "
                "from %(start)s to %(end)s (%(days)s days)\n\nDear %(manager)s,\n\n"
                "I would like to request %(leave_type)s leave from %(start)s to "
                "%(end)s. Reason: %(reason)s.\n\nThank you.\n\n%(name)s\nDate: %(date)s\n" % {
                    "manager": _f(fields, "manager"), "leave_type": _f(fields, "leave_type"),
                    "start": _f(fields, "start"), "end": _f(fields, "end"),
                    "days": _f(fields, "days"), "reason": _f(fields, "reason"),
                    "name": _f(fields, "name"), "date": _f(fields, "date")})
    if doc_type == "tax_checklist":
        items = ["TIN certificate", "Salary certificate from employer",
                 "Bank statements for the year", "Investment / DPS certificates",
                 "Rent receipts (if claiming)", "Previous year's return copy",
                 "NID copy", "Passport-size photo"]
        return ("TAX / TIN FILING CHECKLIST (DRAFT) — %(year)s\n\nName: %(name)s\n\n"
                "%(items)s\n\nNote: checklist only — this is not tax advice. "
                "Check the NBR website or a tax professional for the current rules.\n" % {
                    "year": _f(fields, "year"), "name": _f(fields, "name"),
                    "items": "\n".join("[ ] " + i for i in items)})
    if doc_type == "interview_prep":
        qs = ["Tell me about yourself.",
              "Why do you want this job at %s?" % _f(fields, "company", "this company"),
              "What are your strengths and weaknesses?",
              "Describe a difficult problem you solved.",
              "Where do you see yourself in 3 years?",
              "Do you have any questions for us?"]
        return ("INTERVIEW PREPARATION (DRAFT)\n\nPosition: %(position)s\n"
                "Company: %(company)s\n\nQUESTIONS TO PREPARE\n%(qs)s\n\n"
                "Your notes: %(notes)s\n" % {
                    "position": _f(fields, "position"), "company": _f(fields, "company"),
                    "qs": "\n".join("%d. %s" % (i + 1, q) for i, q in enumerate(qs)),
                    "notes": _f(fields, "notes", "")})
    raise ValueError("unknown document type")


def _pdf_lzw_decode(data):
    """PDF LZWDecode (EarlyChange=1, ClearTable=256, EOD=257)."""
    out = bytearray()
    table = [bytes([i]) for i in range(256)] + [b"", b""]
    bitpos = 0
    total_bits = len(data) * 8
    code_len = 9
    prev = None
    while bitpos + code_len <= total_bits:
        code = 0
        for _ in range(code_len):
            byte = data[bitpos // 8]
            code = (code << 1) | ((byte >> (7 - bitpos % 8)) & 1)
            bitpos += 1
        if code == 256:
            table = [bytes([i]) for i in range(256)] + [b"", b""]
            code_len = 9
            prev = None
            continue
        if code == 257:
            break
        if code < len(table) and table[code]:
            entry = table[code]
        elif prev is not None and code == len(table):
            entry = prev + prev[:1]
        else:
            return None
        out += entry
        if prev is not None:
            table.append(prev + entry[:1])
            if len(table) + 1 >= (1 << code_len) and code_len < 12:
                code_len += 1
        prev = entry
    return bytes(out)


def _pdf_runlength_decode(data):
    out = bytearray()
    i = 0
    while i < len(data):
        n = data[i]
        i += 1
        if n == 128:
            break
        if n < 128:
            out += data[i:i + n + 1]
            i += n + 1
        else:
            if i >= len(data):
                break
            out += bytes([data[i]]) * (257 - n)
            i += 1
    return bytes(out)


def _pdf_decode_stream(raw, filters):
    """Decode one stream's bytes through its /Filter chain (in order).
    Returns bytes, or None when the stream cannot be decoded as text
    (e.g. an image stream — DCTDecode/JPXDecode)."""
    data = raw
    for f in filters:
        if f in ("FlateDecode", "Fl"):
            try:
                data = zlib.decompressobj().decompress(data)
            except Exception:
                return None
        elif f in ("ASCIIHexDecode", "AHx"):
            hexpart = re.sub(rb"[^0-9A-Fa-f]", b"", data.split(b">")[0])
            if len(hexpart) % 2:
                hexpart += b"0"
            try:
                data = bytes.fromhex(hexpart.decode("ascii"))
            except Exception:
                return None
        elif f in ("ASCII85Decode", "A85"):
            cleaned = re.sub(rb"\s", b"", data)
            if cleaned.endswith(b"~>"):
                cleaned = cleaned[:-2]
            try:
                data = base64.a85decode(cleaned, adobe=False)
            except Exception:
                try:
                    data = base64.a85decode(b"<~" + cleaned + b"~>", adobe=True)
                except Exception:
                    return None
        elif f in ("LZWDecode", "LZW"):
            data = _pdf_lzw_decode(data)
            if data is None:
                return None
        elif f in ("RunLengthDecode", "RL"):
            data = _pdf_runlength_decode(data)
        elif f in ("DCTDecode", "DCT", "JPXDecode", "CCITTFaxDecode",
                   "JBIG2Decode", "Crypt"):
            return None
        else:
            return None
    return data


def _pdf_unescape(raw):
    """Unescape a PDF literal-string body (without the outer parens)."""
    out = bytearray()
    i = 0
    while i < len(raw):
        c = raw[i]
        if c == 0x5C and i + 1 < len(raw):
            n = raw[i + 1]
            if n in b"nrtbf":
                out += {ord("n"): b"\n", ord("r"): b"\r", ord("t"): b"\t",
                        ord("b"): b"\b", ord("f"): b"\f"}[n]
                i += 2
            elif 48 <= n <= 55:
                j = i + 1
                oct_digits = b""
                while j < len(raw) and len(oct_digits) < 3 and 48 <= raw[j] <= 55:
                    oct_digits += bytes([raw[j]])
                    j += 1
                out.append(int(oct_digits.decode("ascii"), 8) & 0xFF)
                i = j
            elif n in (0x0A, 0x0D):
                i += 2
                if n == 0x0D and i < len(raw) and raw[i] == 0x0A:
                    i += 1
            else:
                out.append(n)
                i += 2
        else:
            out.append(c)
            i += 1
    return bytes(out)


def _pdf_text_bytes(b):
    """Decode extracted PDF text bytes: UTF-16BE with BOM, else UTF-8."""
    if b[:2] in (b"\xfe\xff", b"\xff\xfe"):
        try:
            return b.decode("utf-16")
        except Exception:
            pass
    try:
        return b.decode("utf-8")
    except Exception:
        return b.decode("latin-1", "replace")


def _pdf_balanced_dict(body):
    """Bytes inside the first balanced << ... >> in body, or None.
    Literal strings are skipped so a '>>' inside one cannot close the
    dict early."""
    start = body.find(b"<<")
    if start < 0:
        return None
    i = start + 2
    depth = 1
    n = len(body)
    while i < n:
        if body[i] == 0x28:  # '(' — skip literal string (nested, escaped)
            d = 1
            i += 1
            while i < n and d:
                cc = body[i]
                if cc == 0x5C:
                    i += 2
                    continue
                if cc == 0x28:
                    d += 1
                elif cc == 0x29:
                    d -= 1
                i += 1
            continue
        if body[i:i + 2] == b"<<":
            depth += 1
            i += 2
            continue
        if body[i:i + 2] == b">>":
            depth -= 1
            i += 2
            if depth == 0:
                return body[start + 2:i - 2]
            continue
        i += 1
    return None


def _pdf_stream_filters(dict_bytes):
    """Filter names from a stream dict's /Filter entry (name or array)."""
    if not dict_bytes:
        return []
    fm = re.search(rb"/Filter\s*\[([^\]]*)\]", dict_bytes)
    if fm:
        return [f.decode("ascii") for f in
                re.findall(rb"/([A-Za-z0-9]+)", fm.group(1))]
    fm = re.search(rb"/(?:Filter|F)\s*/([A-Za-z0-9]+)", dict_bytes)
    if fm:
        return [fm.group(1).decode("ascii")]
    return []


def _pdf_objects(data):
    """All indirect objects: {number: (dict_bytes or None, stream or None)}.
    Malformed objects are skipped, never fatal."""
    objs = {}
    for m in re.finditer(rb"(\d+)\s+\d+\s+obj\b", data):
        try:
            num = int(m.group(1))
        except Exception:
            continue
        if num in objs:
            continue
        end = data.find(b"endobj", m.end())
        body = data[m.end():end if end >= 0 else len(data)]
        d = _pdf_balanced_dict(body)
        stream = None
        sm = re.search(rb"stream(\r\n|\n|\r)", body)
        if sm:
            send = body.find(b"endstream", sm.end())
            if send > sm.end():
                stream = body[sm.end():send]
        objs[num] = (d, stream)
    return objs


def _pdf_cmap_value(hexstr):
    """One ToUnicode CMap value (hex) -> str. Values are UTF-16BE; a
    single byte is a latin-1 codepoint (non-standard, tolerated)."""
    try:
        raw = bytes.fromhex(hexstr)
    except Exception:
        return None
    if not raw:
        return ""
    if len(raw) == 1:
        return chr(raw[0])
    if len(raw) % 2:
        return None
    try:
        return raw.decode("utf-16-be")
    except Exception:
        return None


def _pdf_parse_cmap(cmap_bytes):
    """Parse a /ToUnicode CMap stream -> ({code_bytes: str}, {code_len}).
    Handles beginbfchar/endbfchar and beginbfrange/endbfrange (both the
    sequential and the array form), plus multi-byte glyph codes.
    Malformed entries are skipped; a malformed CMap yields
    ({}, set()) and never raises."""
    mapping = {}
    code_lens = set()
    try:
        text = cmap_bytes.decode("latin-1")
    except Exception:
        return mapping, code_lens
    try:
        for sec in re.findall(r"begincodespacerange(.*?)endcodespacerange",
                              text, re.S):
            for lo, _hi in re.findall(
                    r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", sec):
                if lo and len(lo) % 2 == 0:
                    code_lens.add(len(lo) // 2)
        for sec in re.findall(r"beginbfchar(.*?)endbfchar", text, re.S):
            for src, dst in re.findall(
                    r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", sec):
                try:
                    key = bytes.fromhex(src)
                except Exception:
                    continue
                val = _pdf_cmap_value(dst)
                if val is not None:
                    mapping[key] = val
        for sec in re.findall(r"beginbfrange(.*?)endbfrange", text, re.S):
            for lo, hi, dst, arr in re.findall(
                    r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*"
                    r"(?:<([0-9A-Fa-f]+)>|\[([^\]]*)\])", sec):
                try:
                    lo_b = bytes.fromhex(lo)
                    hi_b = bytes.fromhex(hi)
                except Exception:
                    continue
                if len(lo_b) != len(hi_b) or not lo_b:
                    continue
                lo_i = int.from_bytes(lo_b, "big")
                hi_i = int.from_bytes(hi_b, "big")
                if hi_i < lo_i or hi_i - lo_i > 65535:
                    continue
                nbytes = len(lo_b)
                if arr:
                    dsts = re.findall(r"<([0-9A-Fa-f]+)>", arr)
                    for k, d in enumerate(dsts):
                        if lo_i + k > hi_i:
                            break
                        val = _pdf_cmap_value(d)
                        if val is not None:
                            mapping[(lo_i + k).to_bytes(nbytes, "big")] = val
                else:
                    val0 = _pdf_cmap_value(dst)
                    if val0 is None:
                        continue
                    for code in range(lo_i, hi_i + 1):
                        try:
                            if len(val0) == 1:
                                val = chr(ord(val0) + (code - lo_i))
                            else:
                                val = (val0[:-1]
                                       + chr(ord(val0[-1]) + (code - lo_i)))
                        except Exception:
                            continue
                        mapping[code.to_bytes(nbytes, "big")] = val
    except Exception:
        return mapping, code_lens
    if not code_lens:
        code_lens = {len(k) for k in mapping}
    return mapping, code_lens


def _pdf_cmap_decode(raw, mapping, code_lens):
    """Decode glyph-code bytes through a ToUnicode map (longest code
    first). Unmapped bytes fall back to latin-1, as before."""
    if not mapping:
        return _pdf_text_bytes(raw)
    out = []
    lens = sorted(code_lens, reverse=True) if code_lens else [1]
    i = 0
    n = len(raw)
    while i < n:
        hit = None
        for ln in lens:
            if i + ln <= n:
                key = raw[i:i + ln]
                if key in mapping:
                    hit = mapping[key]
                    i += ln
                    break
        if hit is not None:
            out.append(hit)
        else:
            out.append(chr(raw[i]))
            i += 1
    return "".join(out)


def _pdf_font_cmaps(data):
    """{resource font name: (cmap mapping, code lengths)} for every font
    in the PDF that carries a /ToUnicode CMap. Fonts without one are
    absent — their text keeps the existing decoding. Never raises."""
    name_to_cmap = {}
    try:
        objs = _pdf_objects(data)
    except Exception:
        return name_to_cmap
    cmap_by_obj = {}
    for num, (d, stream) in objs.items():
        if not d or b"/ToUnicode" not in d:
            continue
        tm = re.search(rb"/ToUnicode\s+(\d+)\s+\d+\s+R", d)
        if not tm:
            continue
        try:
            tnum = int(tm.group(1))
        except Exception:
            continue
        tdict, tstream = objs.get(tnum, (None, None))
        if tstream is None:
            continue
        dec = _pdf_decode_stream(tstream, _pdf_stream_filters(tdict))
        if dec is None:
            continue
        mapping, code_lens = _pdf_parse_cmap(dec)
        if mapping:
            cmap_by_obj[num] = (mapping, code_lens)
    if not cmap_by_obj:
        return name_to_cmap
    name_to_obj = {}
    for _num, (d, _s) in objs.items():
        if not d or b"/Font" not in d:
            continue
        font_dict = None
        fm = re.search(rb"/Font\s+(\d+)\s+\d+\s+R", d)
        if fm:
            try:
                font_dict, _fs = objs.get(int(fm.group(1)), (None, None))
            except Exception:
                font_dict = None
        if font_dict is None and re.search(rb"/Font\s*<<", d):
            fpos = d.find(b"/Font")
            font_dict = _pdf_balanced_dict(d[fpos + 5:])
        if not font_dict:
            continue
        for nm, on in re.findall(rb"/([A-Za-z0-9_]+)\s+(\d+)\s+\d+\s+R",
                                 font_dict):
            name = nm.decode("latin-1")
            if name not in name_to_obj:
                try:
                    name_to_obj[name] = int(on)
                except Exception:
                    pass
    for name, onum in name_to_obj.items():
        if onum in cmap_by_obj:
            name_to_cmap[name] = cmap_by_obj[onum]
    return name_to_cmap


def _extract_pdf_text(data):
    """Best-effort text extraction from a text-based PDF (stdlib only).
    Handles FlateDecode, ASCIIHex/ASCII85, LZW and RunLength streams as
    well as uncompressed content streams, and literal + hex Tj/TJ text.
    Fonts that carry a /ToUnicode CMap (Word / LibreOffice / Google Docs
    PDFs subset their fonts and remap glyph codes) are decoded through
    that CMap — without it those PDFs come back as control-byte garbage.
    Fonts without a CMap keep the previous decoding; scanned/image PDFs
    have no extractable text — reported, not guessed."""
    if data[:5] != b"%PDF-":
        raise ValueError("not a PDF file")
    try:
        font_cmaps = _pdf_font_cmaps(data)
    except Exception:
        font_cmaps = {}
    chunks = []
    for m in re.finditer(rb"stream\r?\n(.*?)endstream", data, re.S):
        raw = m.group(1)
        # The stream dict just before "stream" may name /Filter(s).
        filters = []
        head = data[max(0, m.start() - 400):m.start()]
        hm = re.search(rb"<<(.*)>>\s*$", head, re.S)
        if hm:
            fdict = hm.group(1)
            fm = re.search(rb"/Filter\s*\[([^\]]*)\]", fdict)
            if fm:
                filters = re.findall(rb"/([A-Za-z0-9]+)", fm.group(1))
                filters = [f.decode("ascii") for f in filters]
            else:
                fm = re.search(rb"/(?:Filter|F)\s*/([A-Za-z0-9]+)", fdict)
                if fm:
                    filters = [fm.group(1).decode("ascii")]
        dec = _pdf_decode_stream(raw, filters)
        if dec is None:
            # Filtered stream we could not decode — try the raw bytes too;
            # a Flate stream's raw bytes contain no readable text anyway.
            dec = raw
        # Font in force at each offset in this stream (Tf operators, in
        # order) — a text chunk is decoded through that font's CMap.
        tf_events = []
        if font_cmaps:
            for tm in re.finditer(
                    rb"/([^\s/\(\)<>\[\]{}%]+)\s+[-+0-9.]+\s+Tf\b", dec):
                try:
                    tf_events.append((tm.start(),
                                      tm.group(1).decode("latin-1")))
                except Exception:
                    pass

        def _cmap_at(pos):
            name = None
            for p, n in tf_events:
                if p <= pos:
                    name = n
                else:
                    break
            return font_cmaps.get(name) if name else None

        def _decode(raw_bytes, pos):
            cm = _cmap_at(pos)
            if cm is not None:
                return _pdf_cmap_decode(raw_bytes, cm[0], cm[1])
            return _pdf_text_bytes(raw_bytes)

        for tm in re.finditer(
                rb"\((?:[^()\\]|\\.)*\)\s*(?:Tj|TJ|'|\")", dec):
            body = tm.group(0)
            body = body[:body.rfind(b")")]
            chunks.append(_decode(_pdf_unescape(body[1:]), tm.start()))
        for tm in re.finditer(
                rb"\[(?:[^\[\]]|\((?:[^()\\]|\\.)*\))*\]\s*TJ", dec):
            for s in re.findall(rb"\((?:[^()\\]|\\.)*\)", tm.group(0)):
                chunks.append(_decode(_pdf_unescape(s[1:-1]), tm.start()))
        for tm in re.finditer(rb"<([0-9A-Fa-f\s]+)>\s*Tj", dec):
            hexpart = re.sub(rb"\s", b"", tm.group(1))
            if len(hexpart) % 2:
                hexpart += b"0"
            try:
                chunks.append(_decode(bytes.fromhex(hexpart.decode("ascii")),
                                      tm.start()))
            except Exception:
                pass
    text = " ".join(c for c in chunks if c.strip())
    text = re.sub(r"\s+", " ", text).strip()
    return text


# ---------------- routes ----------------

ROUTES = [
    # --- v3 additions (specific routes first: they must precede {id} routes) ---
    ("GET", "/api/v2/docs/signatures", "list_signatures"),
    ("POST", "/api/v2/docs/signatures", "create_signature"),
    ("GET", "/api/v2/docs/signatures/{id}", "get_signature"),
    ("PUT", "/api/v2/docs/signatures/{id}", "update_signature"),
    ("DELETE", "/api/v2/docs/signatures/{id}", "delete_signature"),
    ("POST", "/api/v2/docs/signatures/{id}/sign", "capture_signature"),
    ("GET", "/api/v2/docs/meetings/free-slots", "free_slots"),
    ("GET", "/api/v2/docs/meetings", "list_meetings"),
    ("POST", "/api/v2/docs/meetings", "create_meeting"),
    ("GET", "/api/v2/docs/meetings/{id}", "get_meeting"),
    ("PUT", "/api/v2/docs/meetings/{id}", "update_meeting"),
    ("DELETE", "/api/v2/docs/meetings/{id}", "delete_meeting"),
    ("POST", "/api/v2/docs/meetings/{id}/remind", "remind_meeting"),
    ("POST", "/api/v2/docs/priorities/plan", "priority_plan"),
    ("GET", "/api/v2/docs/priorities", "list_priorities"),
    ("POST", "/api/v2/docs/priorities", "create_priority"),
    ("PUT", "/api/v2/docs/priorities/{id}", "update_priority"),
    ("DELETE", "/api/v2/docs/priorities/{id}", "delete_priority"),
    ("POST", "/api/v2/docs/priorities/{id}/rollover", "rollover_priority"),
    ("GET", "/api/v2/docs/sheets", "list_sheets"),
    ("POST", "/api/v2/docs/sheets", "create_sheet"),
    ("GET", "/api/v2/docs/sheets/{id}/summary", "sheet_summary"),
    ("GET", "/api/v2/docs/sheets/{id}/export", "sheet_export"),
    ("POST", "/api/v2/docs/sheets/{id}/rows", "add_sheet_row"),
    ("DELETE", "/api/v2/docs/sheets/{id}", "delete_sheet"),
    ("GET", "/api/v2/docs/clients/summary", "clients_summary"),
    ("GET", "/api/v2/docs/clients", "list_clients"),
    ("POST", "/api/v2/docs/clients", "create_client"),
    ("PUT", "/api/v2/docs/clients/{id}", "update_client"),
    ("DELETE", "/api/v2/docs/clients/{id}", "delete_client"),
    ("POST", "/api/v2/docs/clients/{id}/tasks", "add_client_task"),
    ("POST", "/api/v2/docs/clients/{id}/tasks/{task_id}/toggle", "toggle_client_task"),
    ("POST", "/api/v2/docs/clients/{id}/remind", "remind_client"),
    ("GET", "/api/v2/docs/notes", "list_notes"),
    ("POST", "/api/v2/docs/notes", "create_note"),
    ("GET", "/api/v2/docs/notes/{id}", "get_note"),
    ("PUT", "/api/v2/docs/notes/{id}", "update_note"),
    ("DELETE", "/api/v2/docs/notes/{id}", "delete_note"),
    ("POST", "/api/v2/docs/notes/{id}/summarise", "summarise_note"),
    ("POST", "/api/v2/docs/notes/{id}/actions", "note_actions"),
    ("GET", "/api/v2/docs/search", "search_docs"),
    ("POST", "/api/v2/docs/summarise", "summarise_text"),
    ("POST", "/api/v2/docs/contract-review", "contract_review"),
    ("POST", "/api/v2/docs/translate", "translate_text"),
    ("GET", "/api/v2/docs/documents", "list_documents"),
    ("POST", "/api/v2/docs/documents", "create_document"),
    ("GET", "/api/v2/docs/documents/{id}", "get_document"),
    ("PUT", "/api/v2/docs/documents/{id}", "update_document"),
    ("DELETE", "/api/v2/docs/documents/{id}", "delete_document"),
    ("GET", "/api/v2/docs/documents/{id}/download", "download_document"),
    ("POST", "/api/v2/docs/vault/upload", "vault_upload"),
    ("GET", "/api/v2/docs/vault", "list_vault"),
    ("GET", "/api/v2/docs/vault/{id}/download", "vault_download"),
    ("DELETE", "/api/v2/docs/vault/{id}", "delete_vault"),
    ("POST", "/api/v2/docs/vault/export", "vault_export"),
    ("POST", "/api/v2/docs/pdf/summarise", "pdf_summarise"),
    ("GET", "/api/v2/docs/goals", "list_goals"),
    ("POST", "/api/v2/docs/goals", "create_goal"),
    ("POST", "/api/v2/docs/goals/{id}/progress", "goal_progress"),
    ("DELETE", "/api/v2/docs/goals/{id}", "delete_goal"),
    ("GET", "/api/v2/docs/habits", "list_habits"),
    ("POST", "/api/v2/docs/habits", "create_habit"),
    ("POST", "/api/v2/docs/habits/{id}/checkin", "habit_checkin"),
    ("DELETE", "/api/v2/docs/habits/{id}", "delete_habit"),
    ("GET", "/api/v2/docs/accounts", "list_accounts"),
    ("POST", "/api/v2/docs/accounts", "create_account"),
    ("DELETE", "/api/v2/docs/accounts/{id}", "delete_account"),
    ("GET", "/api/v2/docs/leave", "list_leave"),
    ("POST", "/api/v2/docs/leave", "create_leave"),
    ("DELETE", "/api/v2/docs/leave/{id}", "delete_leave"),
    ("POST", "/api/v2/docs/focus", "log_focus"),
    ("GET", "/api/v2/docs/briefing", "briefing"),
]


def _row(r):
    return dict(r)


# ---- notes ----

def list_notes(h, user, body, query, params):
    limit, offset = page_params(query)
    q = (query.get("q") or [""])[0].strip()
    tag = (query.get("tag") or [""])[0].strip()
    sql = "SELECT * FROM docs_notes WHERE user_id=?"
    args = [user["id"]]
    if q:
        sql += " AND (title LIKE ? OR body LIKE ? OR tags LIKE ?)"
        like = "%" + q + "%"
        args.extend([like, like, like])
    if tag:
        sql += " AND tags LIKE ?"
        args.append("%" + tag + "%")
    sql += " ORDER BY updated_at DESC, id DESC LIMIT ? OFFSET ?"
    args.extend([limit, offset])
    conn = db.get_conn()
    try:
        return ok({"items": row_dicts(conn.execute(sql, args).fetchall())})
    finally:
        conn.close()


def create_note(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    text = clean_str(body.get("body"), 50000, name="body")
    tags = clean_str(body.get("tags"), 300, name="tags")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO docs_notes (user_id, title, body, tags) VALUES (?, ?, ?, ?)",
            (user["id"], title, text, tags))
        conn.commit()
        row = conn.execute("SELECT * FROM docs_notes WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": _row(row)}, status=201)
    finally:
        conn.close()


def _own_note(conn, user_id, params):
    nid = clean_int(params.get("id"), "id", minimum=1)
    return own_row(conn, "docs_notes", nid, user_id)


def get_note(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"item": _row(_own_note(conn, user["id"], params))})
    finally:
        conn.close()


def update_note(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_note(conn, user["id"], params)
        title = clean_str(body.get("title"), 200, name="title") or row["title"]
        text = body.get("body")
        text = clean_str(text, 50000, name="body") if text is not None else row["body"]
        tags = clean_str(body.get("tags"), 300, name="tags") if body.get("tags") is not None else row["tags"]
        conn.execute(
            "UPDATE docs_notes SET title=?, body=?, tags=?, updated_at=datetime('now') WHERE id=?",
            (title, text, tags, row["id"]))
        conn.commit()
        return ok({"item": _row(conn.execute(
            "SELECT * FROM docs_notes WHERE id=?", (row["id"],)).fetchone())})
    finally:
        conn.close()


def delete_note(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_note(conn, user["id"], params)
        conn.execute("DELETE FROM docs_notes WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def summarise_note(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_note(conn, user["id"], params)
        n = clean_int(body.get("sentences"), "sentences", minimum=1, maximum=10, default=3)
        s = _extractive_summary(row["body"], n)
        return ok({"summary": s["summary"], "sentences": s["sentences"],
                   "kind": "extractive",
                   "note_bn": "মূল নোট থেকে নেওয়া বাক্যের সারাংশ — নতুন করে লেখা নয়।",
                   "note_en": "Extractive summary — sentences copied from your note, not newly written."})
    finally:
        conn.close()


def note_actions(h, user, body, query, params):
    """Meeting-notes action items (feature 228): lines that look like
    tasks — bullets, TODO, 'action:', names with dates."""
    conn = db.get_conn()
    try:
        row = _own_note(conn, user["id"], params)
        items = []
        # Match task markers anywhere in the text (not only at line starts):
        # "TODO: ...", "Action: ...", "- ...", "• ...", "করণীয়: ..."
        # The word markers REQUIRE the colon: a bare "action" in prose
        # ("No action items here") is not a marker (228-actions-3).
        for m in re.finditer(
                r"(?:TODO\s*:\s*|Action\s*:\s*|করণীয়\s*:\s*|[-*•]\s+)"
                r"([^.!?।\n]{3,300})", row["body"], re.I):
            # A bullet can precede a marker ("- Action: ...") — strip the
            # leaked marker so the item is just the task text.
            items.append(re.sub(r"^(?:TODO|Action|করণীয়)\s*:?\s*", "",
                                m.group(1).strip(), flags=re.I))
        return ok({"action_items": items,
                   "note_bn": "নিয়ম-ভিত্তিক শনাক্তকরণ — যাচাই করে নিন।",
                   "note_en": "Rule-based detection — please verify."})
    finally:
        conn.close()


def search_docs(h, user, body, query, params):
    """Research assistant over YOUR OWN notes, documents and vault
    (feature 242)."""
    q = clean_str((query.get("q") or [""])[0], 200, required=True, name="q")
    like = "%" + q + "%"
    conn = db.get_conn()
    try:
        notes = conn.execute(
            "SELECT id, title, body FROM docs_notes WHERE user_id=? AND"
            " (title LIKE ? OR body LIKE ?) ORDER BY id DESC LIMIT 10",
            (user["id"], like, like)).fetchall()
        docs = conn.execute(
            "SELECT id, doc_type, title, body FROM docs_documents WHERE user_id=? AND"
            " (title LIKE ? OR body LIKE ?) ORDER BY id DESC LIMIT 10",
            (user["id"], like, like)).fetchall()
        vault = conn.execute(
            "SELECT id, filename, folder, tags FROM docs_vault WHERE user_id=? AND"
            " (filename LIKE ? OR folder LIKE ? OR tags LIKE ?) ORDER BY id DESC LIMIT 10",
            (user["id"], like, like, like)).fetchall()

        def snippet(text):
            i = text.lower().find(q.lower())
            if i < 0:
                return text[:160]
            return text[max(0, i - 60): i + 100]

        out = {"notes": [{"id": r["id"], "title": r["title"],
                          "snippet": snippet(r["body"])} for r in notes],
               "documents": [{"id": r["id"], "doc_type": r["doc_type"], "title": r["title"],
                              "snippet": snippet(r["body"])} for r in docs],
               "vault": [{"id": r["id"], "filename": r["filename"],
                          "folder": r["folder"]} for r in vault]}
        return ok(out)
    finally:
        conn.close()


def summarise_text(h, user, body, query, params):
    text = clean_str(body.get("text"), 100000, required=True, name="text")
    n = clean_int(body.get("sentences"), "sentences", minimum=1, maximum=10, default=3)
    s = _extractive_summary(text, n)
    return ok({"summary": s["summary"], "sentences": s["sentences"], "kind": "extractive",
               "note_bn": "মূল লেখা থেকে নেওয়া বাক্যের সারাংশ।",
               "note_en": "Extractive summary — sentences copied from the original text."})


# ---- contract review highlights (feature 241) ----
# Specific clause kinds first so a sentence is filed under its most
# specific clause ("penalty of 500 taka" is a penalty, not just money).
_CONTRACT_KINDS = (
    ("penalty", ("penalty", "late", "fine", "জরিমানা", "বিলম্ব")),
    ("cancellation", ("cancel", "terminate", "notice", "বাতিল", "নোটিশ")),
    ("confidentiality", ("confidential", "personal information", "গোপনীয়")),
    ("money", ("taka", "৳", "tk", "payment", "fee", "salary", "rent", "amount",
               "price", "টাকা", "বেতন", "ভাড়া", "ফি")),
    ("term", ("month", "year", "duration", "term", "until",
              "মেয়াদ", "মাস", "বছর")),
    ("payment", ("paid", "pay", "due", "monthly", "payment", "পরিশোধ", "মাসিক")),
)
# Vague / one-sided phrasing worth a warning (matched case-insensitively).
_CONTRACT_WARNINGS = (
    ("without notice", "Can be changed or ended without telling you first — check what notice you actually get."),
    ("at any time", "Can happen at any time — ask for a fixed date or notice period."),
    ("sole discretion", "One side decides alone — ask what limits apply."),
    ("may change", "Terms may change later — ask which terms and how you will be told."),
    ("reasonable", "'Reasonable' is vague — ask for the exact number or days."),
    ("as decided", "Decided by one side only — ask for the rule in writing."),
    ("as we see fit", "Decided however one side sees fit — ask for the exact rule in writing."),
    ("non-refundable", "Money is not returned — check exactly when this applies."),
    ("not responsible", "One side avoids responsibility — check what happens if they fail."),
    ("no liability", "No liability accepted — check what protection you have."),
    ("without giving any reason", "Can be ended for no stated reason — ask for the grounds."),
)


def contract_review(h, user, body, query, params):
    """Contract review highlights (feature 241): paste a contract, get
    the money / term / payment / penalty / cancellation / confidentiality
    sentences pulled out, plain-language warnings for vague or one-sided
    phrasing, and a short extractive summary — a one-page review draft.
    Rule-based; not legal advice."""
    text = clean_str(body.get("text"), 100000, required=True, name="text")
    sents = _sentences(text)
    highlights = []
    seen = set()
    for kind, keywords in _CONTRACT_KINDS:
        for s in sents:
            low = s.lower()
            if any(k in low for k in keywords) and s not in seen:
                seen.add(s)
                highlights.append({"kind": kind, "sentence": s})
    warnings = []
    for phrase, plain in _CONTRACT_WARNINGS:
        for s in sents:
            if phrase in s.lower():
                warnings.append({"phrase": phrase, "sentence": s,
                                 "plain_en": plain,
                                 "plain_bn": "এই ধারাটি অস্পষ্ট বা একপাক্ষিক হতে পারে — লিখিতভাবে স্পষ্ট করে নিন।"})
    s = _extractive_summary(text, 4)
    return ok({"highlights": highlights, "warnings": warnings,
               "summary": s["summary"], "sentences": s["sentences"],
               "kind": "rule-based",
               "note_bn": "নিয়ম-ভিত্তিক শনাক্তকরণ — আইনি পরামর্শ নয়। সন্দেহ হলে আইনজীবীর সঙ্গে যাচাই করুন।",
               "note_en": "Rule-based highlights — not legal advice. Check with a lawyer if in doubt."})


def translate_text(h, user, body, query, params):
    import ai_engine
    text = clean_str(body.get("text"), 10000, required=True, name="text")
    translated, from_lang = ai_engine.draft_translate(text, "bn")
    return ok({"original": text, "draft": translated, "from_lang": from_lang,
               "note_bn": "শব্দ-তালিকা দিয়ে করা খসড়া অনুবাদ — ব্যবহারের আগে যাচাই করুন, কখনো স্বয়ংক্রিয়ভাবে জমা দেওয়া হয় না।",
               "note_en": "Word-list draft translation — verify before using; never auto-submitted."})


# ---- documents ----

def list_documents(h, user, body, query, params):
    limit, offset = page_params(query)
    dtype = (query.get("doc_type") or [""])[0]
    sql = "SELECT * FROM docs_documents WHERE user_id=?"
    args = [user["id"]]
    if dtype:
        if dtype not in DOC_TYPES:
            raise ValueError("doc_type is not allowed")
        sql += " AND doc_type=?"
        args.append(dtype)
    sql += " ORDER BY updated_at DESC, id DESC LIMIT ? OFFSET ?"
    args.extend([limit, offset])
    conn = db.get_conn()
    try:
        rows = conn.execute(sql, args).fetchall()
        out = []
        for r in rows:
            d = _row(r)
            d["fields"] = json.loads(d["fields"] or "{}")
            out.append(d)
        return ok({"items": out})
    finally:
        conn.close()


def create_document(h, user, body, query, params):
    doc_type = clean_enum(body.get("doc_type"), DOC_TYPES, "doc_type")
    title = clean_str(body.get("title"), 200, required=True, name="title")
    fields = _clean_fields(body.get("fields"))
    status = clean_enum(body.get("status"), ("draft", "ready"), "status",
                        default="draft")
    rendered = render_document(doc_type, fields)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO docs_documents (user_id, doc_type, title, fields, body, status)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], doc_type, title, json.dumps(fields, ensure_ascii=False), rendered, status))
        conn.commit()
        row = conn.execute("SELECT * FROM docs_documents WHERE id=?", (cur.lastrowid,)).fetchone()
        d = _row(row)
        d["fields"] = fields
        return ok({"item": d,
                   "note_bn": "খসড়া তৈরি হয়েছে — জমা দেওয়া হয়নি।",
                   "note_en": "Draft created — not submitted anywhere."}, status=201)
    finally:
        conn.close()


def _own_doc(conn, user_id, params):
    did = clean_int(params.get("id"), "id", minimum=1)
    return own_row(conn, "docs_documents", did, user_id)


def get_document(h, user, body, query, params):
    conn = db.get_conn()
    try:
        d = _row(_own_doc(conn, user["id"], params))
        d["fields"] = json.loads(d["fields"] or "{}")
        return ok({"item": d})
    finally:
        conn.close()


def update_document(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_doc(conn, user["id"], params)
        fields = _clean_fields(body.get("fields")) if body.get("fields") is not None \
            else json.loads(row["fields"] or "{}")
        title = clean_str(body.get("title"), 200, name="title") or row["title"]
        status = clean_enum(body.get("status"), ("draft", "ready"), "status",
                            default=row["status"]) if body.get("status") is not None else row["status"]
        rendered = render_document(row["doc_type"], fields)
        conn.execute(
            "UPDATE docs_documents SET title=?, fields=?, body=?, status=?,"
            " updated_at=datetime('now') WHERE id=?",
            (title, json.dumps(fields, ensure_ascii=False), rendered, status, row["id"]))
        conn.commit()
        d = _row(conn.execute("SELECT * FROM docs_documents WHERE id=?", (row["id"],)).fetchone())
        d["fields"] = fields
        return ok({"item": d})
    finally:
        conn.close()


def delete_document(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_doc(conn, user["id"], params)
        conn.execute("DELETE FROM docs_documents WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------- 245 e-signature draft ----------------
# A DRAFT studio only: it marks where each person signs (page + position),
# captures a drawn signature (base64 image YOU supply), and tracks the
# request status. Nothing is ever sent to a signer from here — the user
# shows/sends the draft themselves after preview.

SIGN_STATUSES = ("draft", "awaiting", "signed", "declined")
SIGN_POSITIONS = ("bottom right", "bottom left", "bottom centre", "top right",
                  "top left", "middle")


def _own_sig(conn, user_id, params):
    sid = clean_int(params.get("id"), "id", minimum=1)
    return own_row(conn, "docs_signatures", sid, user_id)


def _sig_view(row):
    d = dict(row)
    d["has_signature"] = bool(d.get("signature_data"))
    d["signature_data"] = d["signature_data"] if d.get("signature_data") else None
    return d


def list_signatures(h, user, body, query, params):
    status = (query.get("status") or [""])[0]
    conn = db.get_conn()
    try:
        if status in SIGN_STATUSES:
            rows = conn.execute("SELECT * FROM docs_signatures WHERE user_id=? AND status=? ORDER BY id DESC",
                                (user["id"], status)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM docs_signatures WHERE user_id=? ORDER BY id DESC",
                                (user["id"],)).fetchall()
        return ok({"items": [_sig_view(r) for r in rows],
                   "note_bn": "খসড়া মাত্র — স্বাক্ষরের অনুরোধ এখান থেকে কাউকে পাঠানো হয় না।",
                   "note_en": "Drafts only — no signature request is ever sent to anyone from here."})
    finally:
        conn.close()


def create_signature(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    signer = clean_str(body.get("signer_name"), 100, required=True, name="signer_name")
    role = clean_str(body.get("signer_role"), 100, name="signer_role")
    email = clean_str(body.get("signer_email"), 200, name="signer_email")
    page_no = clean_int(body.get("page_no"), "page_no", minimum=1, maximum=10000, default=1)
    position = clean_enum(body.get("position"), SIGN_POSITIONS, "position", default="bottom right")
    note = clean_str(body.get("note"), 1000, name="note")
    doc_id = body.get("doc_id")
    doc_id = None if doc_id in (None, "") else clean_int(doc_id, "doc_id", minimum=1)
    conn = db.get_conn()
    try:
        if doc_id is not None:
            own_row(conn, "docs_documents", doc_id, user["id"])
        cur = conn.execute(
            "INSERT INTO docs_signatures (user_id, title, doc_id, signer_name, signer_role,"
            " signer_email, page_no, position, note) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], title, doc_id, signer, role, email, page_no, position, note))
        conn.commit()
        row = conn.execute("SELECT * FROM docs_signatures WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": _sig_view(row)}, status=201)
    finally:
        conn.close()


def get_signature(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"item": _sig_view(_own_sig(conn, user["id"], params))})
    finally:
        conn.close()


def update_signature(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_sig(conn, user["id"], params)
        sets, args = [], []
        if body.get("signer_name") is not None:
            sets.append("signer_name=?")
            args.append(clean_str(body.get("signer_name"), 100, required=True, name="signer_name"))
        if body.get("signer_role") is not None:
            sets.append("signer_role=?"); args.append(clean_str(body.get("signer_role"), 100, name="signer_role"))
        if body.get("signer_email") is not None:
            sets.append("signer_email=?"); args.append(clean_str(body.get("signer_email"), 200, name="signer_email"))
        if body.get("page_no") is not None:
            sets.append("page_no=?")
            args.append(clean_int(body.get("page_no"), "page_no", minimum=1, maximum=10000))
        if body.get("position") is not None:
            sets.append("position=?")
            args.append(clean_enum(body.get("position"), SIGN_POSITIONS, "position"))
        if body.get("note") is not None:
            sets.append("note=?"); args.append(clean_str(body.get("note"), 1000, name="note"))
        if body.get("status") is not None:
            st = clean_enum(body.get("status"), SIGN_STATUSES, "status")
            if st == "signed" and not row.get("signature_data") and not body.get("signature_data"):
                raise ValueError("cannot mark signed without a captured signature — use /sign first")
            sets.append("status=?"); args.append(st)
        if body.get("signature_data") is not None:
            data = clean_str(body.get("signature_data"), 200000, name="signature_data")
            if data and not data.startswith("data:image/"):
                raise ValueError("signature_data must be a data:image/... URL (drawn signature)")
            sets.append("signature_data=?"); args.append(data)
        if not sets:
            raise ValueError("nothing to update")
        conn.execute("UPDATE docs_signatures SET %s WHERE id=?" % ", ".join(sets), args + [row["id"]])
        conn.commit()
        return ok({"item": _sig_view(conn.execute("SELECT * FROM docs_signatures WHERE id=?",
                                                  (row["id"],)).fetchone())})
    finally:
        conn.close()


def capture_signature(h, user, body, query, params):
    """Attach a drawn signature (base64 data:image) and mark signed."""
    # Ownership/existence first: a missing signature is 404 and another
    # user's is 403 even when the payload is also invalid — validating
    # the body first made all three negative cases 400 (245-sign-negative).
    conn = db.get_conn()
    try:
        row = _own_sig(conn, user["id"], params)
        data = clean_str(body.get("signature_data"), 200000, required=True, name="signature_data")
        if not data.startswith("data:image/"):
            raise ValueError("signature_data must be a data:image/... URL (drawn signature)")
        if row["status"] == "signed":
            raise ValueError("already signed")
        conn.execute("UPDATE docs_signatures SET signature_data=?, status='signed',"
                     " signed_at=datetime('now') WHERE id=?", (data, row["id"]))
        conn.commit()
        return ok({"item": _sig_view(conn.execute("SELECT * FROM docs_signatures WHERE id=?",
                                                  (row["id"],)).fetchone())})
    finally:
        conn.close()


def delete_signature(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_sig(conn, user["id"], params)
        conn.execute("DELETE FROM docs_signatures WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def download_document(h, user, body, query, params):
    fmt = clean_enum((query.get("format") or ["text"])[0], ("text", "html"), "format", default="text")
    conn = db.get_conn()
    try:
        row = _own_doc(conn, user["id"], params)
        if fmt == "html":
            import html as _html
            content = ("<!DOCTYPE html><html><head><meta charset='utf-8'>"
                       "<title>%s</title></head><body><pre>%s</pre></body></html>"
                       % (_html.escape(row["title"]), _html.escape(row["body"])))
            return ok({"content": content, "filename": "doc-%d.html" % row["id"],
                       "mime": "text/html"})
        return ok({"content": row["body"], "filename": "doc-%d.txt" % row["id"],
                   "mime": "text/plain"})
    finally:
        conn.close()


# ---- vault ----

def vault_upload(h, user, body, query, params):
    filename, data = _file_from_body(h, body)
    if data is None:
        raise ValueError("no file attached (send filename + data_b64)")
    if len(data) > MAX_FILE:
        raise ValueError("file is too large (max 5 MB)")
    if len(data) == 0:
        raise ValueError("empty file")
    kind = _file_kind(data, filename or "")
    if kind is None:
        raise ValueError("file type not allowed (images, PDF, docx/xlsx, txt/md/csv only)")
    folder = clean_str(body.get("folder"), 100, name="folder") or "general"
    tags = clean_str(body.get("tags"), 300, name="tags")
    url = _save_upload(data, kind)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO docs_vault (user_id, filename, stored_url, size, mime_kind, folder, tags)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user["id"], (filename or "file")[:200], url, len(data), kind, folder, tags))
        conn.commit()
        row = conn.execute("SELECT * FROM docs_vault WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": _row(row)}, status=201)
    finally:
        conn.close()


def list_vault(h, user, body, query, params):
    limit, offset = page_params(query)
    q = (query.get("q") or [""])[0].strip()
    folder = (query.get("folder") or [""])[0].strip()
    sql = "SELECT * FROM docs_vault WHERE user_id=?"
    args = [user["id"]]
    if q:
        sql += " AND (filename LIKE ? OR tags LIKE ?)"
        like = "%" + q + "%"
        args.extend([like, like])
    if folder:
        sql += " AND folder=?"
        args.append(folder)
    sql += " ORDER BY id DESC LIMIT ? OFFSET ?"
    args.extend([limit, offset])
    conn = db.get_conn()
    try:
        return ok({"items": row_dicts(conn.execute(sql, args).fetchall())})
    finally:
        conn.close()


def vault_download(h, user, body, query, params):
    vid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        row = own_row(conn, "docs_vault", vid, user["id"])
        return ok({"url": row["stored_url"], "name": row["filename"], "size": row["size"]})
    finally:
        conn.close()


def delete_vault(h, user, body, query, params):
    vid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        row = own_row(conn, "docs_vault", vid, user["id"])
        _delete_upload(row.get("stored_url"))
        conn.execute("DELETE FROM docs_vault WHERE id=?", (vid,))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def vault_export(h, user, body, query, params):
    """Local backup (feature 244): all your vault files as one ZIP
    download. No cloud involved."""
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM docs_vault WHERE user_id=? ORDER BY id", (user["id"],)).fetchall()
    finally:
        conn.close()
    buf = io.BytesIO()
    count = 0
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for r in rows:
            name = os.path.basename(r["stored_url"] or "")
            p = os.path.join(db.BASE_DIR, "uploads", name)
            if name and os.path.isfile(p):
                zf.write(p, arcname=r["filename"] or name)
                count += 1
    data = buf.getvalue()
    if count == 0:
        raise ValueError("vault is empty — nothing to back up")
    # ZIP is not a magic-byte type: save directly with a safe name.
    up = os.path.join(db.BASE_DIR, "uploads")
    os.makedirs(up, exist_ok=True)
    zname = "backup-" + secrets.token_hex(8) + ".zip"
    with open(os.path.join(up, zname), "wb") as f:
        f.write(data)
    return ok({"url": "/uploads/" + zname, "count": count, "size": len(data),
               "note_bn": "লোকাল ব্যাকআপ — কোনো ক্লাউডে পাঠানো হয়নি।",
               "note_en": "Local backup — nothing was sent to any cloud."})


def pdf_summarise(h, user, body, query, params):
    """PDF summarisation (feature 231): extract text, then extractive
    summary. Scanned PDFs are reported honestly."""
    filename, data = _file_from_body(h, body)
    if data is None:
        raise ValueError("no PDF attached (send filename + data_b64)")
    if len(data) > MAX_FILE:
        raise ValueError("file is too large (max 5 MB)")
    text = _extract_pdf_text(data)
    if len(text) < 50:
        raise ValueError("could not extract readable text from this PDF —"
                         " it may be a scanned / image-only PDF")
    n = clean_int(body.get("sentences"), "sentences", minimum=1, maximum=10, default=5)
    s = _extractive_summary(text, n)
    return ok({"filename": filename, "chars_extracted": len(text),
               "summary": s["summary"], "sentences": s["sentences"],
               "kind": "extractive",
               "note_bn": "PDF-এর লেখা থেকে নেওয়া বাক্যের সারাংশ।",
               "note_en": "Extractive summary — sentences copied from the PDF text."})


# ---- goals & habits ----

def list_goals(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        return ok({"items": row_dicts(conn.execute(
            "SELECT * FROM docs_goals WHERE user_id=? ORDER BY id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall())})
    finally:
        conn.close()


def create_goal(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    target = clean_int(body.get("target_value"), "target_value", minimum=0, default=0)
    unit = clean_str(body.get("unit"), 30, name="unit")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO docs_goals (user_id, title, target_value, unit) VALUES (?, ?, ?, ?)",
            (user["id"], title, target, unit))
        conn.commit()
        row = conn.execute("SELECT * FROM docs_goals WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": _row(row)}, status=201)
    finally:
        conn.close()


def goal_progress(h, user, body, query, params):
    gid = clean_int(params.get("id"), "id", minimum=1)
    value = clean_int(body.get("progress_value"), "progress_value", minimum=0)
    conn = db.get_conn()
    try:
        row = own_row(conn, "docs_goals", gid, user["id"])
        if row["target_value"] and value > row["target_value"]:
            raise ValueError("progress cannot exceed the target")
        conn.execute("UPDATE docs_goals SET progress_value=? WHERE id=?", (value, gid))
        conn.commit()
        return ok({"item": _row(conn.execute(
            "SELECT * FROM docs_goals WHERE id=?", (gid,)).fetchone())})
    finally:
        conn.close()


def delete_goal(h, user, body, query, params):
    gid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "docs_goals", gid, user["id"])
        conn.execute("DELETE FROM docs_goals WHERE id=?", (gid,))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def list_habits(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM docs_habits WHERE user_id=? ORDER BY id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        out = []
        for r in rows:
            d = _row(r)
            d["checks_7d"] = conn.execute(
                "SELECT COUNT(*) FROM docs_habit_checks WHERE habit_id=? AND"
                " check_date >= date('now', '-6 days')", (r["id"],)).fetchone()[0]
            d["checked_today"] = conn.execute(
                "SELECT COUNT(*) FROM docs_habit_checks WHERE habit_id=? AND"
                " check_date = date('now')", (r["id"],)).fetchone()[0] > 0
            out.append(d)
        return ok({"items": out})
    finally:
        conn.close()


def create_habit(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO docs_habits (user_id, title) VALUES (?, ?)", (user["id"], title))
        conn.commit()
        row = conn.execute("SELECT * FROM docs_habits WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": _row(row)}, status=201)
    finally:
        conn.close()


def habit_checkin(h, user, body, query, params):
    hid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "docs_habits", hid, user["id"])
        conn.execute(
            "INSERT OR IGNORE INTO docs_habit_checks (habit_id, user_id) VALUES (?, ?)",
            (hid, user["id"]))
        conn.commit()
        return ok({"checked": True})
    finally:
        conn.close()


def delete_habit(h, user, body, query, params):
    hid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "docs_habits", hid, user["id"])
        conn.execute("DELETE FROM docs_habits WHERE id=?", (hid,))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---- accounts (no passwords, ever) ----

def list_accounts(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": row_dicts(conn.execute(
            "SELECT * FROM docs_accounts WHERE user_id=? ORDER BY id DESC",
            (user["id"],)).fetchall()),
            "note_bn": "এখানে কখনো পাসওয়ার্ড রাখা হয় না — শুধু সার্ভিস, ইউজারনেম ও হিন্ট।",
            "note_en": "No password is ever stored here — service, username and hint only."})
    finally:
        conn.close()


def create_account(h, user, body, query, params):
    if body.get("password") is not None:
        raise ValueError("passwords are never stored here — use a password manager")
    service = clean_str(body.get("service"), 100, required=True, name="service")
    username = clean_str(body.get("username"), 200, name="username")
    hint = clean_str(body.get("hint"), 200, name="hint")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO docs_accounts (user_id, service, username, hint) VALUES (?, ?, ?, ?)",
            (user["id"], service, username, hint))
        conn.commit()
        row = conn.execute("SELECT * FROM docs_accounts WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": _row(row)}, status=201)
    finally:
        conn.close()


def delete_account(h, user, body, query, params):
    aid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "docs_accounts", aid, user["id"])
        conn.execute("DELETE FROM docs_accounts WHERE id=?", (aid,))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---- leave ----

def list_leave(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": row_dicts(conn.execute(
            "SELECT * FROM docs_leave WHERE user_id=? ORDER BY id DESC",
            (user["id"],)).fetchall())})
    finally:
        conn.close()


def create_leave(h, user, body, query, params):
    from modules._common import clean_date
    ltype = clean_enum(body.get("leave_type"), LEAVE_TYPES, "leave_type", default="casual")
    days = clean_int(body.get("days"), "days", minimum=0, maximum=365)
    start = clean_date(body.get("start_date"), "start_date")
    end = clean_date(body.get("end_date"), "end_date")
    reason = clean_str(body.get("reason"), 500, name="reason")
    status = clean_enum(body.get("status"), ("planned", "approved", "taken"), "status",
                        default="planned") if body.get("status") is not None else "planned"
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO docs_leave (user_id, leave_type, days, start_date, end_date, reason, status)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user["id"], ltype, days, start, end, reason, status))
        conn.commit()
        row = conn.execute("SELECT * FROM docs_leave WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": _row(row)}, status=201)
    finally:
        conn.close()


def delete_leave(h, user, body, query, params):
    lid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "docs_leave", lid, user["id"])
        conn.execute("DELETE FROM docs_leave WHERE id=?", (lid,))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---- focus timer log + briefing ----

def log_focus(h, user, body, query, params):
    task = clean_str(body.get("task"), 200, name="task")
    minutes = clean_int(body.get("minutes"), "minutes", minimum=1, maximum=600)
    kind = clean_enum(body.get("kind"), ("focus", "break"), "kind", default="focus")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO docs_focus (user_id, task, minutes, kind) VALUES (?, ?, ?, ?)",
            (user["id"], task, minutes, kind))
        conn.commit()
        row = conn.execute("SELECT * FROM docs_focus WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": _row(row)}, status=201)
    finally:
        conn.close()


def briefing(h, user, body, query, params):
    """Daily briefing (feature 250) from YOUR OWN local data only."""
    conn = db.get_conn()
    try:
        notes_today = conn.execute(
            "SELECT COUNT(*) FROM docs_notes WHERE user_id=? AND date(created_at)=date('now')",
            (user["id"],)).fetchone()[0]
        notes_total = conn.execute(
            "SELECT COUNT(*) FROM docs_notes WHERE user_id=?", (user["id"],)).fetchone()[0]
        vault_total = conn.execute(
            "SELECT COUNT(*) FROM docs_vault WHERE user_id=?", (user["id"],)).fetchone()[0]
        docs_total = conn.execute(
            "SELECT COUNT(*) FROM docs_documents WHERE user_id=?", (user["id"],)).fetchone()[0]
        try:
            unread_mail = conn.execute(
                "SELECT COUNT(*) FROM mail_messages WHERE user_id=? AND folder='inbox'"
                " AND is_read=0", (user["id"],)).fetchone()[0]
        except Exception:
            unread_mail = 0
        focus_min = conn.execute(
            "SELECT COALESCE(SUM(minutes),0) FROM docs_focus WHERE user_id=? AND"
            " kind='focus' AND date(created_at)=date('now')", (user["id"],)).fetchone()[0]
        goals = conn.execute(
            "SELECT * FROM docs_goals WHERE user_id=?", (user["id"],)).fetchall()
        meetings_today = conn.execute(
            "SELECT id, title, start_time, end_time FROM docs_meetings WHERE user_id=?"
            " AND meeting_date=date('now') AND status!='cancelled'"
            " ORDER BY start_time", (user["id"],)).fetchall()
        priorities = conn.execute(
            "SELECT id, title, due_date, importance, urgency FROM docs_priorities"
            " WHERE user_id=? AND due_date IN (date('now'), date('now', '+1 day'))"
            " ORDER BY due_date, importance DESC, urgency DESC",
            (user["id"],)).fetchall()
        habits = conn.execute(
            "SELECT h.id, h.title FROM docs_habits h WHERE h.user_id=? AND NOT EXISTS"
            " (SELECT 1 FROM docs_habit_checks c WHERE c.habit_id=h.id"
            " AND c.check_date=date('now'))", (user["id"],)).fetchall()
        leave_days = conn.execute(
            "SELECT COALESCE(SUM(days),0) FROM docs_leave WHERE user_id=? AND status!='taken'",
            (user["id"],)).fetchone()[0]
        return ok({
            "notes_today": notes_today, "notes_total": notes_total,
            "vault_total": vault_total, "documents_total": docs_total,
            "unread_mail": unread_mail, "focus_minutes_today": focus_min,
            "goals": [{"id": g["id"], "title": g["title"],
                       "progress": g["progress_value"], "target": g["target_value"],
                       "progress_value": g["progress_value"],
                       "target_value": g["target_value"],
                       "unit": g["unit"]} for g in goals],
            "meetings_today": [dict(m) for m in meetings_today],
            "priorities": [dict(p) for p in priorities],
            "habits_pending_today": [{"id": x["id"], "title": x["title"]} for x in habits],
            "leave_days_planned": leave_days,
            "note_bn": "শুধু আপনার নিজের ডেটা থেকে বানানো ব্রিফিং।",
            "note_en": "Briefing built only from your own data."})
    finally:
        conn.close()


# ---------------- AI intents ----------------

AI_INTENTS = [
    {"name": "doc_cv", "bn": ["সিভি বানাও", "cv বানাও", "সিভি তৈরি করো"],
     "en": ["make a cv", "make my cv", "create a cv", "build a cv"],
     "fn": "ai_doc_create"},
    {"name": "doc_leave", "bn": ["ছুটির আবেদন", "ছুটির দরখাস্ত"],
     "en": ["leave application", "write a leave application", "leave letter"],
     "fn": "ai_doc_create"},
    {"name": "doc_invoice", "bn": ["ইনভয়েস বানাও", "বিল বানাও", "ইনভয়েস তৈরি করো"],
     "en": ["make an invoice", "create an invoice", "make a bill"],
     "fn": "ai_doc_create"},
    {"name": "doc_letter", "bn": ["চিঠি লিখো", "আবেদনপত্র লিখো", "দরখাস্ত লিখো"],
     "en": ["write a letter", "write an application letter"],
     "fn": "ai_doc_create"},
    {"name": "docs_meeting", "bn": ["মিটিং", "মিটিং বসাও", "মিটিং রাখো"],
     "en": ["schedule a meeting", "book a meeting", "set up a meeting"],
     "fn": "ai_meeting_create"},
    {"name": "docs_priority", "bn": ["আজকের কাজ সাজাও", "কাজের অগ্রাধিকার", "কী করব আজ"],
     "en": ["prioritise my tasks", "plan my day", "what should I do today"],
     "fn": "ai_priority_plan"},
]

def ai_doc_create(conn, user_id, message, lang):
    bn = lang == "bn"
    low = message.lower()
    # Determine type from the message text itself (robust to trigger order).
    if any(k in low for k in ("সিভি", "cv")):
        dtype, title = "cv", "My CV (draft)"
    elif any(k in low for k in ("ছুটি", "leave")):
        dtype, title = "leave_application", "Leave application (draft)"
    elif any(k in low for k in ("ইনভয়েস", "invoice", "বিল")):
        dtype, title = "invoice", "Invoice (draft)"
    else:
        dtype, title = "letter", "Letter (draft)"
    summary = ("খসড়া বানানো হবে: %s — আপনার তথ্য দিয়ে পূরণ করুন, জমা দেওয়া হবে না।"
               % title) if bn else \
              ("Draft will be created: %s — fill in your details; it will not be submitted." % title)
    return {"intent": "doc_create",
            "reply": ("এই খসড়াটা বানাব?\n%s\nঅনুমতি দিলে ডকুমেন্ট পাতায় খসড়া তৈরি হবে — "
                      "খালি ঘরগুলো আপনি পূরণ করবেন।" % title) if bn else
                     ("Shall I create this draft?\n%s\nOnce you approve it will appear as a "
                      "draft on the Documents page — you fill in the blank fields." % title),
            "sources": [],
            "preview": {"kind": "docs_document_create", "summary": summary,
                        "payload": {"doc_type": dtype, "title": title, "fields": {}}}}


# ---------------- approved-preview executors ----------------

def execute_docs_document_create(conn, user, payload):
    doc_type = clean_enum(payload.get("doc_type"), DOC_TYPES, "doc_type")
    title = clean_str(payload.get("title"), 200, required=True, name="title")
    fields = _clean_fields(payload.get("fields"))
    rendered = render_document(doc_type, fields)
    cur = conn.execute(
        "INSERT INTO docs_documents (user_id, doc_type, title, fields, body)"
        " VALUES (?, ?, ?, ?, ?)",
        (user["id"], doc_type, title, json.dumps(fields, ensure_ascii=False), rendered))
    audit_action(conn, user["id"], "docs_document_create",
                 "approved draft %s title=%.80s" % (doc_type, title))
    return {"document_id": cur.lastrowid, "doc_type": doc_type, "title": title}


PREVIEW_EXECUTORS = {"docs_document_create": execute_docs_document_create}


# ================= v3 additions: features 227, 229, 232, 235 =================
# 227 meeting scheduling (drafts only — no invites are ever sent);
# 229 task prioritisation; 232 spreadsheet auto-fill from YOUR records;
# 235 freelance client management. Nothing is invented: budgets, fees and
# dates are all user-entered and labelled as such.
from datetime import date as _date, datetime as _datetime, timedelta as _timedelta

from modules._common import clean_date as _clean_date, clean_float as _clean_float
from modules._common import schedule_job as _schedule_job

MEETING_STATUSES = ("draft", "confirmed", "done", "cancelled")
PRIORITY_CATEGORIES = ("work", "study", "personal", "other")
PRIORITY_STATUSES = ("todo", "doing", "done")
SHEET_KINDS = ("expense", "income", "sales", "attendance", "other")
CLIENT_PLATFORMS = ("fiverr", "upwork", "direct", "other")
CLIENT_STATUSES = ("active", "waiting_payment", "delivered", "paused", "done")


def _time_ok(t):
    try:
        _datetime.strptime(t, "%H:%M")
        return True
    except (TypeError, ValueError):
        return False


def _clean_time(v, name):
    if not isinstance(v, str) or not _time_ok(v.strip()):
        raise ValueError("%s must be HH:MM" % name)
    return v.strip()


def _own_meeting(conn, user_id, params):
    return own_row(conn, "docs_meetings", clean_int(params.get("id"), "id", minimum=1), user_id)


def _meeting_conflicts(conn, user_id, mdate, start, end, exclude_id=None):
    """Overlaps with the user's own meetings AND calendar events that day.
    Returns a list of {title, start, end, source}."""
    out = []
    rows = conn.execute(
        "SELECT id, title, start_time, end_time FROM docs_meetings WHERE user_id=? "
        "AND meeting_date=? AND status!='cancelled'", (user_id, mdate)).fetchall()
    for r in rows:
        if exclude_id and r["id"] == exclude_id:
            continue
        if start < r["end_time"] and end > r["start_time"]:
            out.append({"title": r["title"], "start": r["start_time"],
                        "end": r["end_time"], "source": "meeting"})
    try:
        evs = conn.execute(
            "SELECT title, start_time, end_time FROM calendar_events WHERE user_id=? "
            "AND event_date=?", (user_id, mdate)).fetchall()
        for r in evs:
            st, en = (r["start_time"] or ""), (r["end_time"] or "")
            if st and en and start < en and end > st:
                out.append({"title": r["title"], "start": st, "end": en,
                            "source": "calendar"})
    except Exception:
        pass
    return out


def list_meetings(h, user, body, query, params):
    limit, offset = page_params(query)
    mdate = (query.get("date") or [""])[0]
    sql = "SELECT * FROM docs_meetings WHERE user_id=?"
    args = [user["id"]]
    if mdate:
        _clean_date(mdate, "date")
        sql += " AND meeting_date=?"
        args.append(mdate)
    sql += " ORDER BY meeting_date DESC, start_time DESC LIMIT ? OFFSET ?"
    args.extend([limit, offset])
    conn = db.get_conn()
    try:
        return ok({"items": row_dicts(conn.execute(sql, args).fetchall()),
                   "note_bn": "মিটিংয়ের খসড়া মাত্র — কাউকে আমন্ত্রণ পাঠানো হয় না।",
                   "note_en": "Meeting drafts only — no invitation is ever sent."})
    finally:
        conn.close()


def create_meeting(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    mdate = _clean_date(body.get("meeting_date"), "meeting_date", required=True)
    start = _clean_time(body.get("start_time") or "10:00", "start_time")
    # A missing end_time defaults to one hour after the start — the old
    # fixed "10:30" default 400'd every meeting starting after 10:30
    # (227-create-omit-end_time).
    if body.get("end_time"):
        end = _clean_time(body.get("end_time"), "end_time")
    else:
        _sh, _sm = (int(x) for x in start.split(":"))
        _em = _sh * 60 + _sm + 60
        end = "%02d:%02d" % (_em // 60 % 24, _em % 60)
    if end <= start:
        raise ValueError("end_time must be after start_time")
    guests = clean_str(body.get("guests"), 500, name="guests")
    agenda = clean_str(body.get("agenda"), 2000, name="agenda")
    status = clean_enum(body.get("status"), MEETING_STATUSES, "status", default="draft")
    notes = clean_str(body.get("notes"), 1000, name="notes")
    conn = db.get_conn()
    try:
        conflicts = _meeting_conflicts(conn, user["id"], mdate, start, end)
        cur = conn.execute(
            "INSERT INTO docs_meetings (user_id, title, meeting_date, start_time, end_time,"
            " guests, agenda, status, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], title, mdate, start, end, guests, agenda, status, notes))
        conn.commit()
        row = conn.execute("SELECT * FROM docs_meetings WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": _row(row), "conflicts": conflicts,
                   "note_bn": "খসড়া তৈরি হয়েছে — কাউকে আমন্ত্রণ পাঠানো হয়নি।",
                   "note_en": "Draft created — no invitation was sent."}, status=201)
    finally:
        conn.close()


def get_meeting(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"item": _row(_own_meeting(conn, user["id"], params))})
    finally:
        conn.close()


def update_meeting(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_meeting(conn, user["id"], params)
        title = clean_str(body.get("title"), 200, name="title") or row["title"]
        mdate = _clean_date(body.get("meeting_date"), "meeting_date") or row["meeting_date"]
        start = _clean_time(body.get("start_time"), "start_time") if body.get("start_time") else row["start_time"]
        end = _clean_time(body.get("end_time"), "end_time") if body.get("end_time") else row["end_time"]
        if end <= start:
            raise ValueError("end_time must be after start_time")
        guests = clean_str(body.get("guests"), 500, name="guests") if body.get("guests") is not None else row["guests"]
        agenda = clean_str(body.get("agenda"), 2000, name="agenda") if body.get("agenda") is not None else row["agenda"]
        status = clean_enum(body.get("status"), MEETING_STATUSES, "status", default=row["status"])
        notes = clean_str(body.get("notes"), 1000, name="notes") if body.get("notes") is not None else row["notes"]
        conflicts = _meeting_conflicts(conn, user["id"], mdate, start, end, exclude_id=row["id"])
        conn.execute(
            "UPDATE docs_meetings SET title=?, meeting_date=?, start_time=?, end_time=?,"
            " guests=?, agenda=?, status=?, notes=? WHERE id=?",
            (title, mdate, start, end, guests, agenda, status, notes, row["id"]))
        conn.commit()
        return ok({"item": _row(conn.execute(
            "SELECT * FROM docs_meetings WHERE id=?", (row["id"],)).fetchone()),
            "conflicts": conflicts})
    finally:
        conn.close()


def delete_meeting(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_meeting(conn, user["id"], params)
        conn.execute("DELETE FROM docs_meetings WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def free_slots(h, user, body, query, params):
    """Free 30-minute slots 09:00–17:00 on a date, from the user's OWN
    meetings + calendar events only. Bangladesh office hours assumed,
    labelled as such."""
    mdate = _clean_date((query.get("date") or [""])[0], "date", required=True)
    minutes = clean_int((query.get("minutes") or ["30"])[0], "minutes",
                        minimum=15, maximum=480, default=30)
    conn = db.get_conn()
    try:
        busy = []
        for r in conn.execute(
                "SELECT start_time, end_time FROM docs_meetings WHERE user_id=? AND"
                " meeting_date=? AND status!='cancelled'", (user["id"], mdate)).fetchall():
            busy.append((r["start_time"], r["end_time"]))
        try:
            for r in conn.execute(
                    "SELECT start_time, end_time FROM calendar_events WHERE user_id=? AND"
                    " event_date=?", (user["id"], mdate)).fetchall():
                if r["start_time"] and r["end_time"]:
                    busy.append((r["start_time"], r["end_time"]))
        except Exception:
            pass
        slots = []
        cur = _datetime(2000, 1, 1, 9, 0)
        end_day = _datetime(2000, 1, 1, 17, 0)
        # Step by the slot length itself, not a fixed 30 min: with
        # minutes=15 the old fixed step left the last slot ending 16:45
        # instead of 17:00 (227-free-slots-15).
        while cur + _timedelta(minutes=minutes) <= end_day:
            s = cur.strftime("%H:%M")
            e = (cur + _timedelta(minutes=minutes)).strftime("%H:%M")
            if not any(s < be and e > bs for bs, be in busy):
                slots.append({"start": s, "end": e})
            cur += _timedelta(minutes=minutes)
        return ok({"date": mdate, "minutes": minutes, "free_slots": slots,
                   "note_bn": "শুধু আপনার নিজের মিটিং ও ক্যালেন্ডার দেখে — অফিস সময় ৯টা–৫টা ধরা হয়েছে।",
                   "note_en": "From your own meetings and calendar only — office hours assumed 09:00–17:00."})
    finally:
        conn.close()


def remind_meeting(h, user, body, query, params):
    """User explicitly schedules a reminder (approved at scheduling time).
    Fires the day before at 09:00 UTC as a reminders-table entry."""
    conn = db.get_conn()
    try:
        row = _own_meeting(conn, user["id"], params)
        run_date = _datetime.strptime(row["meeting_date"], "%Y-%m-%d").date() - _timedelta(days=1)
        if run_date < _date.today():
            raise ValueError("meeting is in the past — cannot schedule a reminder")
        job_id = _schedule_job(conn, user["id"], "docs_meeting_reminder",
                               {"meeting_id": row["id"], "title": row["title"],
                                "meeting_date": row["meeting_date"],
                                "start_time": row["start_time"]},
                               run_date.isoformat() + " 09:00:00", "once")
        conn.commit()
        return ok({"job_id": job_id, "run_at": run_date.isoformat() + " 09:00:00",
                   "note_bn": "রিমাইন্ডার সেট হয়েছে — এটি শুধু আপনার রিমাইন্ডার তালিকায় আসবে, কাউকে কিছু পাঠানো হবে না।",
                   "note_en": "Reminder set — it will only appear in your reminders list; nothing is sent to anyone."})
    finally:
        conn.close()


# ---- 229 priorities ----

def _priority_score(p):
    score = p["importance"] * 2 + p["urgency"] * 2
    if p.get("due_date"):
        try:
            days = (_datetime.strptime(p["due_date"], "%Y-%m-%d").date() - _date.today()).days
        except ValueError:
            days = 99
        if days < 0:
            score += 10
        elif days <= 2:
            score += 7
        elif days <= 7:
            score += 4
        elif days <= 30:
            score += 1
    return score


def _priority_dict(r):
    d = _row(r)
    try:
        d["subtasks"] = json.loads(d.get("subtasks") or "[]")
    except ValueError:
        d["subtasks"] = []
    d["score"] = _priority_score(d)
    return d


def list_priorities(h, user, body, query, params):
    limit, offset = page_params(query)
    cat = (query.get("category") or [""])[0]
    status = (query.get("status") or [""])[0]
    sql = "SELECT * FROM docs_priorities WHERE user_id=?"
    args = [user["id"]]
    if cat in PRIORITY_CATEGORIES:
        sql += " AND category=?"
        args.append(cat)
    if status in PRIORITY_STATUSES:
        sql += " AND status=?"
        args.append(status)
    sql += " ORDER BY id DESC LIMIT ? OFFSET ?"
    args.extend([limit, offset])
    conn = db.get_conn()
    try:
        rows = conn.execute(sql, args).fetchall()
        return ok({"items": [_priority_dict(r) for r in rows]})
    finally:
        conn.close()


def create_priority(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    category = clean_enum(body.get("category"), PRIORITY_CATEGORIES, "category", default="work")
    importance = clean_int(body.get("importance"), "importance", minimum=1, maximum=5, default=3)
    urgency = clean_int(body.get("urgency"), "urgency", minimum=1, maximum=5, default=3)
    due = _clean_date(body.get("due_date"), "due_date")
    status = clean_enum(body.get("status"), PRIORITY_STATUSES, "status", default="todo")
    subtasks = body.get("subtasks")
    if subtasks is None:
        subtasks_json = "[]"
    elif isinstance(subtasks, list):
        subtasks_json = json.dumps(
            [{"title": clean_str(s, 200, name="subtask"), "done": False} if isinstance(s, str)
             else {"title": clean_str(s.get("title"), 200, name="subtask"),
                   "done": bool(s.get("done"))} for s in subtasks[:20]], ensure_ascii=False)
    else:
        raise ValueError("subtasks must be a list")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO docs_priorities (user_id, title, category, importance, urgency,"
            " due_date, status, subtasks) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], title, category, importance, urgency, due, status, subtasks_json))
        conn.commit()
        row = conn.execute("SELECT * FROM docs_priorities WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": _priority_dict(row)}, status=201)
    finally:
        conn.close()


def update_priority(h, user, body, query, params):
    pid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        row = own_row(conn, "docs_priorities", pid, user["id"])
        title = clean_str(body.get("title"), 200, name="title") or row["title"]
        category = clean_enum(body.get("category"), PRIORITY_CATEGORIES, "category", default=row["category"])
        importance = clean_int(body.get("importance"), "importance", minimum=1, maximum=5, default=row["importance"])
        urgency = clean_int(body.get("urgency"), "urgency", minimum=1, maximum=5, default=row["urgency"])
        due = _clean_date(body.get("due_date"), "due_date") if body.get("due_date") is not None else row["due_date"]
        status = clean_enum(body.get("status"), PRIORITY_STATUSES, "status", default=row["status"])
        subtasks_json = row["subtasks"]
        if body.get("subtasks") is not None:
            if not isinstance(body["subtasks"], list):
                raise ValueError("subtasks must be a list")
            subtasks_json = json.dumps(
                [{"title": clean_str(s, 200, name="subtask"), "done": False} if isinstance(s, str)
                 else {"title": clean_str(s.get("title"), 200, name="subtask"),
                       "done": bool(s.get("done"))} for s in body["subtasks"][:20]], ensure_ascii=False)
        conn.execute(
            "UPDATE docs_priorities SET title=?, category=?, importance=?, urgency=?,"
            " due_date=?, status=?, subtasks=? WHERE id=?",
            (title, category, importance, urgency, due, status, subtasks_json, pid))
        conn.commit()
        return ok({"item": _priority_dict(conn.execute(
            "SELECT * FROM docs_priorities WHERE id=?", (pid,)).fetchone())})
    finally:
        conn.close()


def delete_priority(h, user, body, query, params):
    pid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        own_row(conn, "docs_priorities", pid, user["id"])
        conn.execute("DELETE FROM docs_priorities WHERE id=?", (pid,))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def priority_plan(h, user, body, query, params):
    """Today's ordered plan from YOUR tasks: score = importance + urgency
    + due-date pressure. Unfinished overdue tasks are listed for rollover."""
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM docs_priorities WHERE user_id=? AND status!='done'",
            (user["id"],)).fetchall()
        items = sorted((_priority_dict(r) for r in rows),
                       key=lambda x: (-x["score"], x.get("due_date") or "9999"))
        overdue = [x for x in items if x.get("due_date") and x["due_date"] < _date.today().isoformat()]
        return ok({"plan": items, "today_top3": items[:3], "overdue": overdue,
                   "note_bn": "আপনার দেওয়া গুরুত্ব, জরুরি ভাব ও শেষ তারিখ থেকে সাজানো — স্কোর শুধু সাজানোর জন্য।",
                   "note_en": "Ordered from the importance, urgency and due dates you entered — the score is only for ordering."})
    finally:
        conn.close()


def rollover_priority(h, user, body, query, params):
    """Move an unfinished overdue task to tomorrow (feature 229 sub)."""
    pid = clean_int(params.get("id"), "id", minimum=1)
    conn = db.get_conn()
    try:
        row = own_row(conn, "docs_priorities", pid, user["id"])
        if row["status"] == "done":
            raise ValueError("task is already done")
        new_due = (_date.today() + _timedelta(days=1)).isoformat()
        conn.execute("UPDATE docs_priorities SET due_date=?, status='todo' WHERE id=?",
                     (new_due, pid))
        conn.commit()
        return ok({"item": _priority_dict(conn.execute(
            "SELECT * FROM docs_priorities WHERE id=?", (pid,)).fetchone())})
    finally:
        conn.close()


# ---- 232 spreadsheets ----

def list_sheets(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT s.*, (SELECT COUNT(*) FROM docs_sheet_rows r WHERE r.sheet_id=s.id) AS row_count,"
            " (SELECT COALESCE(SUM(amount),0) FROM docs_sheet_rows r WHERE r.sheet_id=s.id) AS total"
            " FROM docs_sheets s WHERE s.user_id=? ORDER BY s.id DESC", (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_sheet(h, user, body, query, params):
    name = clean_str(body.get("name"), 200, required=True, name="name")
    kind = clean_enum(body.get("kind"), SHEET_KINDS, "kind", default="expense")
    conn = db.get_conn()
    try:
        cur = conn.execute("INSERT INTO docs_sheets (user_id, name, kind) VALUES (?, ?, ?)",
                           (user["id"], name, kind))
        conn.commit()
        row = conn.execute("SELECT * FROM docs_sheets WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": _row(row)}, status=201)
    finally:
        conn.close()


def _own_sheet(conn, user_id, params):
    return own_row(conn, "docs_sheets", clean_int(params.get("id"), "id", minimum=1), user_id)


def add_sheet_row(h, user, body, query, params):
    conn = db.get_conn()
    try:
        sheet = _own_sheet(conn, user["id"], params)
        row_date = _clean_date(body.get("row_date"), "row_date") or _date.today().isoformat()
        category = clean_str(body.get("category"), 100, name="category")
        label = clean_str(body.get("label"), 200, required=True, name="label")
        amount = body.get("amount")
        if amount is None or amount == "":
            amount = None
        else:
            amount = _clean_float(amount, "amount", minimum=-1e9, maximum=1e9)
        source = clean_str(body.get("source"), 100, name="source")
        note = clean_str(body.get("note"), 300, name="note")
        cur = conn.execute(
            "INSERT INTO docs_sheet_rows (sheet_id, user_id, row_date, category, label, amount, source, note)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (sheet["id"], user["id"], row_date, category, label, amount, source, note))
        conn.commit()
        row = conn.execute("SELECT * FROM docs_sheet_rows WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": _row(row)}, status=201)
    finally:
        conn.close()


def sheet_summary(h, user, body, query, params):
    conn = db.get_conn()
    try:
        sheet = _own_sheet(conn, user["id"], params)
        rows = conn.execute(
            "SELECT * FROM docs_sheet_rows WHERE sheet_id=? ORDER BY row_date, id",
            (sheet["id"],)).fetchall()
        items = row_dicts(rows)
        by_cat, by_src, total, empty = {}, {}, 0.0, []
        amounts = []
        for r in items:
            if r["amount"] is None:
                empty.append(r["id"])
                continue
            total += r["amount"]
            amounts.append(r["amount"])
            by_cat[r["category"] or "—"] = by_cat.get(r["category"] or "—", 0.0) + r["amount"]
            by_src[r["source"] or "—"] = by_src.get(r["source"] or "—", 0.0) + r["amount"]
        amounts.sort()
        median = amounts[len(amounts) // 2] if amounts else 0
        outliers = [r["id"] for r in items
                    if r["amount"] is not None and median and abs(r["amount"]) > 3 * abs(median)]
        return ok({"sheet": _row(sheet), "rows": items, "total": round(total, 2),
                   "by_category": by_cat, "by_source": by_src,
                   "empty_amount_rows": empty, "outlier_rows": outliers,
                   "note_bn": "হিসাব শুধু আপনার লেখা সংখ্যা থেকে — খালি ঘর ও অস্বাভাবিক সংখ্যা চিহ্নিত করা হয়েছে।",
                   "note_en": "Totals come only from numbers you entered — empty cells and unusual values are flagged."})
    finally:
        conn.close()


def sheet_export(h, user, body, query, params):
    conn = db.get_conn()
    try:
        sheet = _own_sheet(conn, user["id"], params)
        rows = conn.execute(
            "SELECT row_date, category, label, amount, source, note FROM docs_sheet_rows"
            " WHERE sheet_id=? ORDER BY row_date, id", (sheet["id"],)).fetchall()

        def q(v):
            s = "" if v is None else str(v)
            return '"' + s.replace('"', '""') + '"'
        lines = ["date,category,label,amount,source,note"]
        for r in rows:
            lines.append(",".join(q(r[k]) for k in
                                 ("row_date", "category", "label", "amount", "source", "note")))
        return ok({"content": "\n".join(lines), "filename": "sheet-%d.csv" % sheet["id"],
                   "mime": "text/csv", "rows": len(rows)})
    finally:
        conn.close()


def delete_sheet(h, user, body, query, params):
    conn = db.get_conn()
    try:
        sheet = _own_sheet(conn, user["id"], params)
        conn.execute("DELETE FROM docs_sheet_rows WHERE sheet_id=?", (sheet["id"],))
        conn.execute("DELETE FROM docs_sheets WHERE id=?", (sheet["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---- 235 freelance clients ----

def list_clients(h, user, body, query, params):
    limit, offset = page_params(query)
    platform = (query.get("platform") or [""])[0]
    status = (query.get("status") or [""])[0]
    sql = ("SELECT c.*, (SELECT COUNT(*) FROM docs_client_tasks t WHERE t.client_id=c.id) AS task_count,"
           " (SELECT COUNT(*) FROM docs_client_tasks t WHERE t.client_id=c.id AND t.done=1) AS task_done"
           " FROM docs_clients c WHERE c.user_id=?")
    args = [user["id"]]
    if platform in CLIENT_PLATFORMS:
        sql += " AND c.platform=?"
        args.append(platform)
    if status in CLIENT_STATUSES:
        sql += " AND c.status=?"
        args.append(status)
    sql += " ORDER BY c.id DESC LIMIT ? OFFSET ?"
    args.extend([limit, offset])
    conn = db.get_conn()
    try:
        return ok({"items": row_dicts(conn.execute(sql, args).fetchall())})
    finally:
        conn.close()


def create_client(h, user, body, query, params):
    name = clean_str(body.get("name"), 200, required=True, name="name")
    platform = clean_enum(body.get("platform"), CLIENT_PLATFORMS, "platform", default="direct")
    project = clean_str(body.get("project"), 300, required=True, name="project")
    budget = body.get("budget")
    budget = None if budget in (None, "") else _clean_float(budget, "budget", minimum=0, maximum=1e9)
    deadline = _clean_date(body.get("deadline"), "deadline")
    status = clean_enum(body.get("status"), CLIENT_STATUSES, "status", default="active")
    contact = clean_str(body.get("contact"), 200, name="contact")
    notes = clean_str(body.get("notes"), 1000, name="notes")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO docs_clients (user_id, name, platform, project, budget, deadline, status, contact, notes)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], name, platform, project, budget, deadline, status, contact, notes))
        conn.commit()
        row = conn.execute("SELECT * FROM docs_clients WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": _row(row)}, status=201)
    finally:
        conn.close()


def _own_client(conn, user_id, params):
    return own_row(conn, "docs_clients", clean_int(params.get("id"), "id", minimum=1), user_id)


def update_client(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_client(conn, user["id"], params)
        name = clean_str(body.get("name"), 200, name="name") or row["name"]
        platform = clean_enum(body.get("platform"), CLIENT_PLATFORMS, "platform", default=row["platform"])
        project = clean_str(body.get("project"), 300, name="project") or row["project"]
        budget = row["budget"]
        if body.get("budget") is not None:
            budget = None if body.get("budget") == "" else _clean_float(body.get("budget"), "budget", minimum=0, maximum=1e9)
        deadline = _clean_date(body.get("deadline"), "deadline") if body.get("deadline") is not None else row["deadline"]
        status = clean_enum(body.get("status"), CLIENT_STATUSES, "status", default=row["status"])
        contact = clean_str(body.get("contact"), 200, name="contact") if body.get("contact") is not None else row["contact"]
        notes = clean_str(body.get("notes"), 1000, name="notes") if body.get("notes") is not None else row["notes"]
        conn.execute(
            "UPDATE docs_clients SET name=?, platform=?, project=?, budget=?, deadline=?,"
            " status=?, contact=?, notes=? WHERE id=?",
            (name, platform, project, budget, deadline, status, contact, notes, row["id"]))
        conn.commit()
        return ok({"item": _row(conn.execute(
            "SELECT * FROM docs_clients WHERE id=?", (row["id"],)).fetchone())})
    finally:
        conn.close()


def delete_client(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_client(conn, user["id"], params)
        conn.execute("DELETE FROM docs_client_tasks WHERE client_id=?", (row["id"],))
        conn.execute("DELETE FROM docs_clients WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def clients_summary(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM docs_clients WHERE user_id=?", (user["id"],)).fetchall()
        total_budget = sum(r["budget"] or 0 for r in rows)
        waiting = sum(r["budget"] or 0 for r in rows if r["status"] == "waiting_payment")
        by_platform = {}
        for r in rows:
            by_platform[r["platform"]] = by_platform.get(r["platform"], 0) + 1
        today = _date.today().isoformat()
        overdue = [dict(r) for r in rows
                   if r["deadline"] and r["deadline"] < today and r["status"] not in ("done", "delivered")]
        return ok({"clients": len(rows), "total_budget_user_entered": round(total_budget, 2),
                   "waiting_payment_user_entered": round(waiting, 2),
                   "by_platform": by_platform, "overdue": overdue,
                   "note_bn": "বাজেটের অঙ্ক আপনার নিজের লেখা — অ্যাপ কিছু বানায়নি।",
                   "note_en": "Budget figures are your own entries — the app invents none."})
    finally:
        conn.close()


def add_client_task(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    conn = db.get_conn()
    try:
        client = _own_client(conn, user["id"], params)
        cur = conn.execute(
            "INSERT INTO docs_client_tasks (client_id, user_id, title) VALUES (?, ?, ?)",
            (client["id"], user["id"], title))
        conn.commit()
        row = conn.execute("SELECT * FROM docs_client_tasks WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": _row(row)}, status=201)
    finally:
        conn.close()


def toggle_client_task(h, user, body, query, params):
    tid = clean_int(params.get("task_id"), "task_id", minimum=1)
    conn = db.get_conn()
    try:
        client = _own_client(conn, user["id"], params)
        row = own_row(conn, "docs_client_tasks", tid, user["id"])
        if row["client_id"] != client["id"]:
            raise PermissionError("not yours")
        conn.execute("UPDATE docs_client_tasks SET done=1-done WHERE id=?", (tid,))
        conn.commit()
        return ok({"item": _row(conn.execute(
            "SELECT * FROM docs_client_tasks WHERE id=?", (tid,)).fetchone())})
    finally:
        conn.close()


def remind_client(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _own_client(conn, user["id"], params)
        if not row["deadline"]:
            raise ValueError("set a deadline first")
        run_date = _datetime.strptime(row["deadline"], "%Y-%m-%d").date() - _timedelta(days=2)
        if run_date < _date.today():
            raise ValueError("deadline is too soon — cannot schedule a reminder")
        job_id = _schedule_job(conn, user["id"], "docs_client_deadline",
                               {"client_id": row["id"], "client": row["name"],
                                "project": row["project"], "deadline": row["deadline"]},
                               run_date.isoformat() + " 09:00:00", "once")
        conn.commit()
        return ok({"job_id": job_id, "run_at": run_date.isoformat() + " 09:00:00"})
    finally:
        conn.close()


# ---- v3 AI intents + preview executors + scheduled actions ----

def _exec_meeting_create(conn, user, payload):
    title = clean_str(payload.get("title"), 200, required=True, name="title")
    mdate = _clean_date(payload.get("meeting_date"), "meeting_date", required=True)
    start = _clean_time(payload.get("start_time") or "10:00", "start_time")
    if payload.get("end_time"):
        end = _clean_time(payload.get("end_time"), "end_time")
    else:
        _sh, _sm = (int(x) for x in start.split(":"))
        _em = _sh * 60 + _sm + 60
        end = "%02d:%02d" % (_em // 60 % 24, _em % 60)
    if end <= start:
        raise ValueError("end_time must be after start_time")
    cur = conn.execute(
        "INSERT INTO docs_meetings (user_id, title, meeting_date, start_time, end_time, guests, agenda)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)",
        (user["id"], title, mdate, start, end,
         clean_str(payload.get("guests"), 500, name="guests"),
         clean_str(payload.get("agenda"), 2000, name="agenda")))
    audit_action(conn, user["id"], "docs_meeting_create", title[:100])
    return {"meeting_id": cur.lastrowid, "title": title}


def _remind_row(conn, user_id, title, due_at):
    conn.execute("INSERT INTO reminders (user_id, title, due_at) VALUES (?, ?, ?)",
                 (user_id, title, due_at))
    audit_action(conn, user_id, "docs_scheduled_reminder", title[:200])


def _sched_meeting_reminder(conn, user, payload):
    title = "মিটিং আগামীকাল: %s (%s %s) / Meeting tomorrow: %s (%s %s)" % (
        payload.get("title", ""), payload.get("meeting_date", ""),
        payload.get("start_time", ""), payload.get("title", ""),
        payload.get("meeting_date", ""), payload.get("start_time", ""))
    _remind_row(conn, user["id"], title, payload.get("meeting_date"))
    return {"reminded": True, "meeting_id": payload.get("meeting_id")}


def _sched_client_deadline(conn, user, payload):
    title = "ক্লায়েন্টের ডেডলাইন ২ দিন পর: %s — %s (%s) / Client deadline in 2 days: %s — %s (%s)" % (
        payload.get("client", ""), payload.get("project", ""), payload.get("deadline", ""),
        payload.get("client", ""), payload.get("project", ""), payload.get("deadline", ""))
    _remind_row(conn, user["id"], title, payload.get("deadline"))
    return {"reminded": True, "client_id": payload.get("client_id")}


SCHEDULED_ACTIONS = {
    "docs_meeting_reminder": _sched_meeting_reminder,
    "docs_client_deadline": _sched_client_deadline,
}


def ai_meeting_create(conn, user_id, message, lang):
    import re as _re
    m = _re.search(r"(\d{4}-\d{2}-\d{2})", message)
    tm = _re.search(r"(\d{1,2}:\d{2})", message)
    title_m = _re.search(r"(?:meeting|মিটিং)\s*(?:with|সাথে)?\s*([^0-9\n]{2,80})", message, _re.I)
    if not m:
        return {"intent": "docs_meeting",
                "reply": ("মিটিংয়ের তারিখ দিন (YYYY-MM-DD), যেমন: schedule a meeting with Karim on 2026-12-10 at 10:00।"
                          if lang == "bn" else
                          "Give the meeting date (YYYY-MM-DD), e.g. schedule a meeting with Karim on 2026-12-10 at 10:00."),
                "sources": [], "preview": None}
    title = (title_m.group(1).strip(" -:।") if title_m else "Meeting")
    start = tm.group(1) if tm else "10:00"
    hh, mm = int(start.split(":")[0]), int(start.split(":")[1])
    end = "%02d:%02d" % ((hh + (mm + 30) // 60) % 24, (mm + 30) % 60)
    summary = "মিটিং খসড়া: %s — %s %s–%s" % (title, m.group(1), start, end) if lang == "bn" \
        else "Meeting draft: %s — %s %s–%s" % (title, m.group(1), start, end)
    return {"intent": "docs_meeting",
            "reply": ("এই মিটিংয়ের খসড়া বানাব? কাউকে আমন্ত্রণ পাঠানো হবে না — শুধু খসড়া।"
                      if lang == "bn" else
                      "Shall I create this meeting draft? No invitation will be sent — draft only."),
            "sources": [],
            "preview": {"kind": "docs_meeting_create", "summary": summary,
                        "payload": {"title": title[:200], "meeting_date": m.group(1),
                                    "start_time": start, "end_time": end,
                                    "guests": "", "agenda": ""}}}


def ai_priority_plan(conn, user_id, message, lang):
    rows = conn.execute(
        "SELECT * FROM docs_priorities WHERE user_id=? AND status!='done'",
        (user_id,)).fetchall()
    items = sorted((_priority_dict(r) for r in rows), key=lambda x: -x["score"])
    if not items:
        return {"intent": "docs_priority",
                "reply": ("আজকের কাজের তালিকা খালি — প্রথমে একটি কাজ যোগ করুন।"
                          if lang == "bn" else
                          "Your task list is empty — add a task first."),
                "sources": [], "preview": None}
    top = items[:3]
    lines = ["%d. %s (score %d)" % (i + 1, t["title"], t["score"]) for i, t in enumerate(top)]
    reply = ("আজকের সেরা ৩টি কাজ (আপনার গুরুত্ব ও শেষ তারিখ থেকে):\n" if lang == "bn"
             else "Your top 3 tasks today (from your importance and due dates):\n") + "\n".join(lines)
    return {"intent": "docs_priority", "reply": reply, "sources": [], "preview": None}

# v3 preview executors (defined here, at the end, so the functions above exist).
PREVIEW_EXECUTORS["docs_meeting_create"] = _exec_meeting_create
