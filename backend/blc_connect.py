"""BLC (Daffodil International University Moodle) connect — Personal Life AI Agent.

User request 2026-12-08: connect his BLC account inside the app
(deadlines watcher, assignment-brief reader, forum draft replies).

Design (keeps every standing rule of the project):
- ZERO COST, NO ONE'S API. BLC is Moodle; the app logs in with the
  user's own BLC username/password exactly like a browser does
  (GET /login/index.php for a fresh logintoken, POST the form) and
  reads the pages with stdlib urllib + http.cookiejar + html.parser.
  NO Moodle web-services / API token anywhere — there is no token
  field, no token stored, no token sent.
- The password is stored ENCRYPTED with email_connect's own
  encrypt/decrypt (same per-install key file data/email.key) — no
  second key file, no second cipher.
- PREVIEW BEFORE SUBMIT, always: polling NEVER posts anything. The
  only outward action is a forum reply, and it happens ONLY after
  the user approves the exact draft preview (kind
  "blc_forum_reply") in the app. Assignment files are built as a
  preview (kind "blc_assignment") for the user to download and
  upload to BLC himself — the app never submits an assignment.
- Polling is gentle: default every 15 minutes, clamped 5-120, only
  while the server runs (scheduler.py calls poll_due_accounts).
- AUTO-DETECT (2026-12-08 demo-eve): sync also detects NEW teacher
  items (assignment / presentation / assessment / text task / forum
  post), notifies in detail, analyses the brief and queues a draft
  for approval — exactly once per item (blc_seen_items). See the
  auto-detect section below for baseline/cap rules.
- NEVER invents: courses, deadlines, notices and forum posts come
  from the real BLC pages; a date that cannot be parsed is stored
  as None and skipped by the deadline list, never guessed. If BLC
  cannot be reached the UI says so instead of showing fake data.
- Base URL is fixed to https://elearn.daffodilvarsity.edu.bd and is
  overridable ONLY via the env var BLC_BASE_URL (for the local
  mock-Moodle test server). It is never exposed as a UI field.
"""

import html as html_lib
import http.cookiejar
import json
import os
import re
import secrets
import sqlite3
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from html.parser import HTMLParser

import db
import email_connect

BASE_URL = os.environ.get(
    "BLC_BASE_URL", "https://elearn.daffodilvarsity.edu.bd").rstrip("/")

_USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
               "AppleWebKit/537.36 (KHTML, like Gecko) "
               "Chrome/120.0 Safari/537.36")
_TIMEOUT = 20

# ---------------------------------------------------------------- tables

BLC_DDL = """
CREATE TABLE IF NOT EXISTS blc_accounts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  username TEXT NOT NULL,
  enc_password TEXT NOT NULL,
  poll_minutes INTEGER NOT NULL DEFAULT 15,
  last_sync_at TEXT,
  last_error TEXT,
  created_at TEXT NOT NULL,
  UNIQUE(user_id, username)
);
CREATE TABLE IF NOT EXISTS blc_courses (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL, account_id INTEGER NOT NULL,
  course_id INTEGER NOT NULL,
  fullname TEXT, shortname TEXT, category TEXT, url TEXT,
  updated_at TEXT,
  UNIQUE(user_id, account_id, course_id)
);
CREATE TABLE IF NOT EXISTS blc_deadlines (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL, account_id INTEGER NOT NULL,
  course_id INTEGER,
  title TEXT, due_at TEXT, cmid INTEGER, url TEXT, source TEXT,
  UNIQUE(user_id, account_id, source, cmid, due_at)
);
CREATE TABLE IF NOT EXISTS blc_notices (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL, account_id INTEGER NOT NULL,
  course_id INTEGER,
  title TEXT, body TEXT, posted_at TEXT, url TEXT,
  UNIQUE(user_id, account_id, title, posted_at)
);
CREATE TABLE IF NOT EXISTS blc_forum_posts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL, account_id INTEGER NOT NULL,
  discussion_id INTEGER NOT NULL, forum_id INTEGER, course_id INTEGER,
  author TEXT, subject TEXT, message TEXT, posted_at TEXT,
  is_mine INTEGER NOT NULL DEFAULT 0,
  UNIQUE(user_id, account_id, discussion_id, author, posted_at)
);
CREATE TABLE IF NOT EXISTS blc_seen_items (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL, account_id INTEGER NOT NULL,
  item_key TEXT NOT NULL,
  type TEXT, module TEXT, course_id INTEGER, course_name TEXT,
  title TEXT, cmid INTEGER, discussion_id INTEGER, url TEXT,
  due_at TEXT, status TEXT, preview_token TEXT, preview_kind TEXT,
  notification_id INTEGER, analysis_json TEXT, error TEXT,
  replies INTEGER, last_post TEXT,
  first_seen_at TEXT, last_seen_at TEXT,
  UNIQUE(user_id, account_id, item_key)
);
CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL, kind TEXT NOT NULL, title TEXT NOT NULL,
    body TEXT NOT NULL DEFAULT '', link TEXT NOT NULL DEFAULT '',
    ref_token TEXT NOT NULL DEFAULT '', ref_message_id INTEGER,
    is_read INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS ai_previews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    token TEXT NOT NULL UNIQUE, user_id INTEGER NOT NULL,
    kind TEXT NOT NULL, summary TEXT NOT NULL,
    payload TEXT NOT NULL DEFAULT '{}',
    status TEXT NOT NULL DEFAULT 'pending',
    expires_at TEXT NOT NULL, handled_at TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS blc_forums (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL, account_id INTEGER NOT NULL,
  course_id INTEGER NOT NULL, cmid INTEGER NOT NULL,
  name TEXT, url TEXT,
  UNIQUE(user_id, account_id, course_id, cmid)
);
"""


def ensure_tables(conn=None):
    """Create the BLC tables if missing (safe on an existing DB)."""
    own = conn is None
    if own:
        conn = db.get_conn()
    try:
        conn.executescript(BLC_DDL)
        conn.commit()
    finally:
        if own:
            conn.close()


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


def _get_int(body, name, default=None):
    v = body.get(name)
    if isinstance(v, (list, tuple)):
        v = v[0] if v else None
    if v is None:
        return default
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def _abs_url(href):
    if not href:
        return ""
    return urllib.parse.urljoin(BASE_URL + "/", href)


# ---------------------------------------------------------------- Moodle dates

_MONTHS = {m.lower(): i + 1 for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June", "July",
     "August", "September", "October", "November", "December"])}

# "Monday, 8 December 2026, 12:00 AM" / "8 December 2026, 12:00 AM" /
# "8 December 2026". Weekday and time are both optional.
_MOODLE_DATE_RE = re.compile(
    r"(?:(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),\s*)?"
    r"(\d{1,2})\s+(January|February|March|April|May|June|July|August|"
    r"September|October|November|December)\s+(\d{4})"
    r"(?:,\s*(\d{1,2}):(\d{2})\s*(AM|PM))?",
    re.I)


def _parse_moodle_date(text):
    """Moodle English date -> "YYYY-MM-DD HH:MM", or None when the
    text holds no parseable date. A missing time means midnight.
    NEVER guesses: no match, no date."""
    if not text:
        return None
    m = _MOODLE_DATE_RE.search(text)
    if not m:
        return None
    day, month_name, year = int(m.group(1)), m.group(2), int(m.group(3))
    hour, minute = 0, 0
    if m.group(4) is not None:
        hour = int(m.group(4))
        minute = int(m.group(5))
        ampm = (m.group(6) or "").upper()
        if ampm == "PM" and hour != 12:
            hour += 12
        elif ampm == "AM" and hour == 12:
            hour = 0
    try:
        dt = datetime(year, _MONTHS[month_name.lower()], day, hour, minute)
    except ValueError:
        return None
    return dt.strftime("%Y-%m-%d %H:%M")


def _find_date_near(html, pos, window=400):
    """Parseable Moodle date in the `window` chars before `pos` in
    `html`, or None. Used for the calendar upcoming page, where a
    date heading stands above its events. The NEAREST date wins:
    the window can span two headings (the previous event's block
    sits between them), and re.search would return the leftmost —
    the previous heading's date — instead of the one above this
    event."""
    start = max(0, pos - window)
    found = None
    for m in _MOODLE_DATE_RE.finditer(html[start:pos]):
        found = m.group(0)
    return _parse_moodle_date(found) if found else None


# ---------------------------------------------------------------- tiny HTML tree

_VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input",
              "link", "meta", "param", "source", "track", "wbr"}


class _Node(object):
    __slots__ = ("tag", "attrs", "children", "text")

    def __init__(self, tag, attrs):
        self.tag = tag
        self.attrs = dict(attrs)
        self.children = []
        self.text = ""


class _TreeBuilder(HTMLParser):
    """Minimal HTML -> tree parser (stdlib only). Script/style text is
    dropped so it never leaks into extracted descriptions."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = _Node("root", {})
        self.stack = [self.root]
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip += 1
            return
        node = _Node(tag, attrs)
        self.stack[-1].children.append(node)
        if tag not in _VOID_TAGS:
            self.stack.append(node)

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._skip = max(0, self._skip - 1)
            return
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        if self._skip:
            return
        # Text is a child node in document order (not accumulated on
        # the parent): "<span>Nested</span> Title" must extract as
        # "Nested Title", and "Do <b>this</b> now." as "Do this
        # now." — parent-accumulated text scrambled both.
        if data:
            node = _Node("#text", {})
            node.text = data
            self.stack[-1].children.append(node)


def _parse_html(text):
    builder = _TreeBuilder()
    try:
        builder.feed(text or "")
        builder.close()
    except Exception:
        pass
    return builder.root


_BLOCK_TAGS = {"p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6",
               "tr", "ul", "ol", "table", "section", "article",
               "blockquote", "pre", "header", "footer"}


def _raw_text(node):
    """Text under a node in document order, spacing untouched.
    Inline children join with no added separator (the source
    spacing is in the text nodes); block children are
    space-separated so neighbouring paragraphs do not fuse."""
    if node.tag == "#text":
        return node.text
    parts = []
    for child in node.children:
        if child.tag in _BLOCK_TAGS or child.tag == "br":
            parts.append(" ")
            parts.append(_raw_text(child))
            parts.append(" ")
        else:
            parts.append(_raw_text(child))
    return "".join(parts)


def _node_text(node):
    """All text under a node, in document order, whitespace-
    collapsed."""
    return re.sub(r"\s+", " ",
                  html_lib.unescape(_raw_text(node))).strip()


def _node_text_block(node):
    """Text under a node keeping paragraph breaks (for descriptions).
    Inline elements (b, a, span, ...) stay inside their paragraph in
    document order; only block elements break paragraphs."""
    parts = []
    inline = []

    def flush():
        t = re.sub(r"\s+", " ",
                   html_lib.unescape("".join(inline))).strip()
        del inline[:]
        if t:
            parts.append(t)

    for child in node.children:
        if child.tag == "#text":
            inline.append(child.text)
        elif child.tag == "br":
            flush()
        elif child.tag in _BLOCK_TAGS:
            flush()
            t = _node_text_block(child)
            if t:
                parts.append(t)
        else:
            # Inline element: its text (itself in document order,
            # spacing untouched) belongs to the current paragraph.
            inline.append(_raw_text(child))
    flush()
    return "\n\n".join(parts)


def _find_all(node, tag=None, cls=None):
    out = []
    if (tag is None or node.tag == tag) and (
            cls is None or cls in (node.attrs.get("class") or "").split()):
        out.append(node)
    for child in node.children:
        out.extend(_find_all(child, tag, cls))
    return out


def _find_first(node, tag=None, cls=None):
    found = _find_all(node, tag, cls)
    return found[0] if found else None


def _class_contains(node, fragment):
    return fragment in (node.attrs.get("class") or "")


def _anchors(node):
    """All <a> nodes under `node`, in document order."""
    return _find_all(node, "a")


def _strip_tags(text):
    text = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", html_lib.unescape(text)).strip()


# ---------------------------------------------------------------- Moodle client

class _LoginError(ValueError):
    pass


def _opener():
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(jar))
    opener.addheaders = [("User-Agent", _USER_AGENT),
                         ("Accept-Language", "en-US,en;q=0.9")]
    return opener, jar


def _fetch(opener, url, data=None, headers=None):
    """GET (data=None) or POST (data=dict) one URL. Returns
    (final_url, body_text). Network failure -> ValueError with an
    honest message, never a traceback."""
    req_data = None
    hdrs = {}
    if data is not None:
        req_data = urllib.parse.urlencode(data).encode("utf-8")
        hdrs["Content-Type"] = "application/x-www-form-urlencoded"
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=req_data, headers=hdrs,
                                 method="POST" if data is not None else "GET")
    try:
        with opener.open(req, timeout=_TIMEOUT) as resp:
            raw = resp.read()
            final_url = resp.geturl()
    except urllib.error.HTTPError as e:
        # An HTTP error page is still a page: return it so the caller
        # can decide (e.g. a 404 assignment page is "not found", not
        # "BLC is down"). Only a transport failure is "unreachable".
        try:
            raw = e.read()
        except Exception:
            raw = b""
        final_url = e.geturl() if hasattr(e, "geturl") else url
        return final_url, raw.decode("utf-8", "replace")
    except (urllib.error.URLError, OSError, TimeoutError) as e:
        raise ValueError(
            "BLC could not be reached. Check your internet connection "
            "and try again. (%s)" % str(e)[:120])
    return final_url, raw.decode("utf-8", "replace")


_LOGINTOKEN_RE = re.compile(
    r'name=["\']logintoken["\']\s+value=["\']([^"\']+)["\']', re.I)
_LOGINTOKEN_RE2 = re.compile(
    r'value=["\']([^"\']+)["\']\s+name=["\']logintoken["\']', re.I)


def login(username, password, lang="bn"):
    """Log in to BLC like a browser. Returns (opener, jar) on success.

    Wrong credentials -> ValueError (Bengali/English by lang).
    BLC unreachable -> ValueError saying so. Success is a
    MoodleSession cookie AND leaving the login page — never just
    "no error was raised"."""
    opener, jar = _opener()
    login_url = BASE_URL + "/login/index.php"
    _final, login_html = _fetch(opener, login_url)
    m = _LOGINTOKEN_RE.search(login_html) or _LOGINTOKEN_RE2.search(login_html)
    token = m.group(1) if m else ""
    final_url, body = _fetch(opener, login_url, data={
        "username": username, "password": password,
        "logintoken": token, "anchor": ""})
    has_session = any(c.name == "MoodleSession" for c in jar)
    on_login_page = "/login/index.php" in final_url
    invalid = "invalid login" in body.lower()
    if invalid or on_login_page or not has_session:
        if lang == "bn":
            raise ValueError(
                "ভুল ইউজারনেম বা পাসওয়ার্ড। আপনার BLC ইউজারনেম ও "
                "পাসওয়ার্ড ঠিক করে আবার চেষ্টা করুন।")
        raise ValueError(
            "Wrong username or password. Check your BLC username and "
            "password and try again.")
    return opener, jar


def _open_session(account, password, lang="bn"):
    """(opener, jar) for a stored account row."""
    return login(account["username"], password, lang)


def _session_user_id(opener, html):
    """The logged-in user's id from a page, if present (used to tell
    'my' forum posts apart). Moodle pages carry it in various places;
    None when it cannot be found — never guessed."""
    m = re.search(r"/user/view\.php\?id=(\d+)", html or "")
    return int(m.group(1)) if m else None


# ---------------------------------------------------------------- parsers

_COURSE_LINK_RE = re.compile(r"/course/view\.php\?id=(\d+)")


def parse_courses(html):
    """Courses from the dashboard (/my/): links to
    /course/view.php?id=N. Returns [{course_id, fullname, url}]."""
    root = _parse_html(html)
    out, seen = [], set()
    for a in _anchors(root):
        href = a.attrs.get("href") or ""
        m = _COURSE_LINK_RE.search(href)
        if not m:
            continue
        cid = int(m.group(1))
        if cid in seen:
            continue
        name = _node_text(a)
        if not name:
            continue
        seen.add(cid)
        out.append({"course_id": cid, "fullname": name[:300],
                    "url": _abs_url(href)})
    return out


_MODULE_LINK_RE = re.compile(
    r"/mod/(assign|quiz|choice|workshop|lesson|forum|data|glossary|"
    r"scorm|book|page|url|resource|feedback|survey|wiki|chat|"
    r"h5pactivity|lti)/view\.php\?id=(\d+)")


def parse_upcoming(html):
    """Upcoming deadlines from /calendar/view.php?view=upcoming.
    Each event is a link to a module page under a date heading.
    Returns [{cmid, module, title, due_at, url}]; due_at is None
    when no parseable date stands above the event — the caller
    stores it and the deadline list skips it, never guessed."""
    root = _parse_html(html)
    out = []
    for a in _anchors(root):
        href = a.attrs.get("href") or ""
        m = _MODULE_LINK_RE.search(href)
        if not m:
            continue
        module, cmid = m.group(1), int(m.group(2))
        title = _node_text(a)
        if not title:
            continue
        out.append({"cmid": cmid, "module": module,
                    "title": title[:300], "due_at": None,
                    "url": _abs_url(href)})
    # Dates live in the raw HTML as headings above the events: pair
    # each event with the nearest date string before its link.
    # Search forward from the previous event's link, in document
    # order: the same cmid can be listed under two date headings,
    # and each occurrence keeps its own heading's date (a plain
    # html.find would give both the first heading's date).
    search_from = 0
    for item in out:
        needle = "view.php?id=%d" % item["cmid"]
        idx = html.find(needle, search_from)
        if idx >= 0:
            item["due_at"] = _find_date_near(html, idx)
            search_from = idx + len(needle)
    return out


def parse_notices(html):
    """Notices from the dashboard: announcement discussion links
    (site/course announcements forums). Returns
    [{title, posted_at, url}]; posted_at is None when unparseable."""
    root = _parse_html(html)
    out, seen = [], set()
    for a in _anchors(root):
        href = a.attrs.get("href") or ""
        if "/mod/forum/discuss.php?d=" not in href:
            continue
        title = _node_text(a)
        if not title or title in seen:
            continue
        seen.add(title)
        idx = html.find(href)
        posted = _find_date_near(html, idx, window=600) if idx >= 0 else None
        out.append({"title": title[:300], "posted_at": posted,
                    "url": _abs_url(href)})
    return out


def parse_assignment(html, cmid):
    """Assignment brief from /mod/assign/view.php?id=CMID. Returns
    {cmid, title, due_at, description, attachments:[{name, url}]}.
    Anything missing stays empty/None — never invented."""
    root = _parse_html(html)
    title = ""
    h2 = _find_first(root, "h2")
    if h2 is not None:
        title = _node_text(h2)
    if not title:
        t = _find_first(root, "title")
        if t is not None:
            title = re.sub(r"\s*\|.*$", "", _node_text(t)).strip()
    due_at = None
    m = re.search(r"Due date", html, re.I)
    if m:
        # Only the due-date row/label's own segment may give the
        # due date — never any other date on the page. An "Opened:"
        # date alone (no due row) must yield None, not a guessed
        # due date; a later row's label ends the segment so its
        # date is never picked up either.
        segment = html[m.start():m.start() + 4000]
        nxt = re.search(
            r"\b(Opened|Cut-off date|Time remaining|Last modified|"
            r"Submission status|Grading status)\b",
            segment[len("Due date"):], re.I)
        if nxt:
            segment = segment[:len("Due date") + nxt.start()]
        due_at = _parse_moodle_date(segment)
    description = ""
    intro = None
    for node in _find_all(root, "div"):
        if node.attrs.get("id") == "intro" or \
                _class_contains(node, "activity-description"):
            intro = node
            break
    if intro is not None:
        description = _node_text_block(intro)
    description = re.sub(r"\n{3,}", "\n\n", (description or "").strip())[:8000]
    attachments = []
    seen_urls = set()
    for a in _anchors(root):
        href = a.attrs.get("href") or ""
        if "/pluginfile.php/" not in href:
            continue
        name = _node_text(a)
        if not name:
            continue
        url = _abs_url(href)
        if url in seen_urls:
            continue
        seen_urls.add(url)
        attachments.append({"name": name[:200], "url": url})
    return {"cmid": cmid, "title": title[:300], "due_at": due_at,
            "description": description, "attachments": attachments}


def parse_forums(html, course_id):
    """Forums on a course page (/course/view.php?id=N): links to
    /mod/forum/view.php?id=CMID. Returns
    [{cmid, name, url}]. Never invents a cmid — only links actually
    on the page are returned, so a course with no forum link yields
    an empty list, not a guessed id."""
    root = _parse_html(html)
    out, seen = [], set()
    for a in _anchors(root):
        href = a.attrs.get("href") or ""
        m = re.search(r"/mod/forum/view\.php\?id=(\d+)", href)
        if not m:
            continue
        cmid = int(m.group(1))
        if cmid in seen:
            continue
        name = _node_text(a)
        if not name:
            continue
        seen.add(cmid)
        out.append({"cmid": cmid, "name": name[:300],
                    "url": _abs_url(href)})
    return out


def parse_forum(html, cmid):
    """Forum discussions from /mod/forum/view.php?id=CMID. Returns
    {cmid, name, discussions:[{id, subject, author, replies,
    last_post, url}]}."""
    root = _parse_html(html)
    name = ""
    h2 = _find_first(root, "h2")
    if h2 is not None:
        name = _node_text(h2)
    discussions, seen = [], set()
    for row in _find_all(root, "tr"):
        link = None
        for a in _anchors(row):
            href = a.attrs.get("href") or ""
            if "/mod/forum/discuss.php?d=" in href:
                link = a
                break
        if link is None:
            continue
        href = link.attrs.get("href") or ""
        dm = re.search(r"[?&]d=(\d+)", href)
        if not dm:
            continue
        did = int(dm.group(1))
        if did in seen:
            continue
        seen.add(did)
        subject = _node_text(link)
        row_text = _node_text(row)
        author = ""
        for a in _anchors(row):
            ah = a.attrs.get("href") or ""
            if "/user/view.php" in ah or "/user/profile.php" in ah:
                author = _node_text(a)
                break
        replies = 0
        rm = re.search(r"(\d+)\s*(?:replies|reply)", row_text, re.I)
        if rm:
            replies = int(rm.group(1))
        last_post = _parse_moodle_date(row_text)
        discussions.append({"id": did, "subject": subject[:300],
                            "author": author[:120], "replies": replies,
                            "last_post": last_post,
                            "url": _abs_url(href)})
    return {"cmid": cmid, "name": name[:300], "discussions": discussions}


def parse_discussion(html, discussion_id):
    """Posts from /mod/forum/discuss.php?d=D. Returns
    {id, subject, sesskey, posts:[{id, author, subject, message,
    posted_at, is_mine}]}. is_mine is False here — the caller marks
    the user's own posts by author name when it knows it."""
    root = _parse_html(html)
    sesskey = ""
    for inp in _find_all(root, "input"):
        if (inp.attrs.get("name") or "") == "sesskey":
            sesskey = inp.attrs.get("value") or ""
            break
    if not sesskey:
        m = re.search(r'sesskey["\']?\s*[:=]\s*["\']([A-Za-z0-9]+)["\']',
                      html)
        if m:
            sesskey = m.group(1)
    posts = []
    containers = [n for n in _find_all(root, "div")
                  if _class_contains(n, "forumpost")]
    if not containers:
        containers = [n for n in _find_all(root, "article")
                      if _class_contains(n, "post")]
    for node in containers:
        author = ""
        for a in _anchors(node):
            ah = a.attrs.get("href") or ""
            if "/user/view.php" in ah or "/user/profile.php" in ah:
                author = _node_text(a)
                break
        if not author:
            auth_node = _find_first(node, "div", "author")
            if auth_node is not None:
                author = _node_text(auth_node)
        subject = ""
        subj_node = None
        for cand in _find_all(node, "div"):
            if _class_contains(cand, "subject"):
                subj_node = cand
                break
        if subj_node is not None:
            subject = _node_text(subj_node)
        message = ""
        for cand in _find_all(node, "div"):
            if _class_contains(cand, "posting") or \
                    _class_contains(cand, "post-content") or \
                    _class_contains(cand, "content"):
                message = _node_text_block(cand)
                break
        if not message:
            message = _node_text(node)
        posted_at = None
        for cand in _find_all(node, "div"):
            if _class_contains(cand, "posted") or \
                    _class_contains(cand, "post-meta") or \
                    _class_contains(cand, "author-info"):
                posted_at = _parse_moodle_date(_node_text(cand))
                if posted_at:
                    break
        if posted_at is None:
            posted_at = _parse_moodle_date(_node_text(node))
        post_id = None
        for a in _anchors(node):
            ah = a.attrs.get("href") or ""
            rm = re.search(r"[?&]reply=(\d+)", ah)
            if rm:
                post_id = int(rm.group(1))
                break
        if post_id is None:
            pid = node.attrs.get("id") or ""
            pm = re.search(r"p(\d+)", pid)
            if pm:
                post_id = int(pm.group(1))
        posts.append({"id": post_id, "author": author[:120],
                      "subject": subject[:300],
                      "message": (message or "").strip()[:8000],
                      "posted_at": posted_at, "is_mine": False})
    subject = posts[0]["subject"] if posts else ""
    return {"id": discussion_id, "subject": subject,
            "sesskey": sesskey, "posts": posts}


# ---------------------------------------------------------------- accounts

def _account_public(row):
    return {"id": row["id"], "username": row["username"],
            "poll_minutes": row["poll_minutes"],
            "last_sync_at": row["last_sync_at"],
            "last_error": row["last_error"],
            "created_at": row["created_at"]}


def _get_account(conn, user_id, account_id):
    return conn.execute(
        "SELECT * FROM blc_accounts WHERE id=? AND user_id=?",
        (account_id, user_id)).fetchone()


def connect_account(conn, user, body):
    """Validate + TEST the login first, then save. A wrong username
    or password is reported immediately, never saved silently."""
    ensure_tables(conn)
    lang = user.get("lang") or "bn"
    username = _clean(body.get("username"), 100, required=True,
                      name="username")
    if len(username) < 3:
        raise ValueError("username is too short" if lang != "bn"
                         else "ইউজারনেম খুব ছোট")
    password = body.get("password")
    if not isinstance(password, str) or not password.strip():
        raise ValueError("password is required" if lang != "bn"
                         else "পাসওয়ার্ড দিতে হবে")
    password = password.strip()
    if len(password) > 200:
        raise ValueError("password is too long")
    try:
        poll_minutes = int(body.get("poll_minutes") or 15)
    except (TypeError, ValueError):
        poll_minutes = 15
    poll_minutes = min(120, max(5, poll_minutes))
    # TEST first: no row is written until the login really works.
    login(username, password, lang)
    enc = email_connect.encrypt_password(password)
    cur = conn.execute(
        "INSERT INTO blc_accounts (user_id, username, enc_password, "
        "poll_minutes, created_at) VALUES (?, ?, ?, ?, ?) "
        "ON CONFLICT(user_id, username) DO UPDATE SET "
        "enc_password=excluded.enc_password, "
        "poll_minutes=excluded.poll_minutes, last_error=NULL",
        (user["id"], username, enc, poll_minutes, _now()))
    conn.commit()
    row = conn.execute("SELECT * FROM blc_accounts WHERE id=?",
                       (cur.lastrowid or conn.execute(
                           "SELECT id FROM blc_accounts WHERE user_id=? "
                           "AND username=?",
                           (user["id"], username)).fetchone()["id"],)).fetchone()
    db.audit(conn, user["id"], "blc_connect", "username=%s" % username)
    conn.commit()
    return _account_public(row)


def list_accounts(conn, user):
    ensure_tables(conn)
    rows = conn.execute(
        "SELECT * FROM blc_accounts WHERE user_id=? ORDER BY id",
        (user["id"],)).fetchall()
    return [_account_public(r) for r in rows]


def disconnect_account(conn, user, account_id):
    row = _get_account(conn, user["id"], account_id)
    if row is None:
        raise ValueError("account not found")
    for table in ("blc_seen_items", "blc_forums", "blc_forum_posts",
                  "blc_notices",
                  "blc_deadlines", "blc_courses"):
        conn.execute("DELETE FROM %s WHERE account_id=?" % table,
                     (account_id,))
    conn.execute("DELETE FROM blc_accounts WHERE id=?", (account_id,))
    db.audit(conn, user["id"], "blc_disconnect",
             "username=%s" % row["username"])
    conn.commit()
    return {"disconnected": True, "username": row["username"]}


# ---------------------------------------------------------------- sync

def _decrypt_account_password(conn, account_id):
    row = conn.execute(
        "SELECT enc_password FROM blc_accounts WHERE id=?",
        (account_id,)).fetchone()
    if row is None:
        raise ValueError("account not found")
    try:
        return email_connect.decrypt_password(row["enc_password"])
    except ValueError:
        conn.execute("UPDATE blc_accounts SET last_error=? WHERE id=?",
                     ("Stored credential could not be read. Reconnect the account.",
                      account_id))
        conn.commit()
        raise ValueError(
            "Stored credential could not be read. Please reconnect the account.")


def poll_account(conn, user, account_id, detect_existing=False,
                 max_drafts=None):
    """Fetch one BLC account now: courses + upcoming deadlines +
    notices + forums, and auto-detect NEW teacher-posted items
    (see _poll_account_impl). READ-ONLY towards BLC — nothing is
    ever posted or submitted. detect_existing=True also processes
    pre-existing unseen items on a first sync (capped per sync)."""
    return _poll_account_impl(conn, user, account_id,
                              detect_existing=detect_existing,
                              max_drafts=max_drafts)


def poll_due_accounts():
    """Scheduler hook: poll every account whose last sync is older
    than its poll interval. Runs only while the server runs. Never
    posts anything. Returns (accounts_polled, new_deadlines)."""
    ensure_tables()
    conn = db.get_conn()
    try:
        rows = conn.execute("SELECT * FROM blc_accounts").fetchall()
    except Exception:
        conn.close()
        return 0, 0
    polled, new_deadlines = 0, 0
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
        user_row = conn.execute("SELECT * FROM users WHERE id=?",
                                (r["user_id"],)).fetchone()
        if user_row is None:
            continue
        user = db.full_user(user_row)
        try:
            res = poll_account(conn, user, r["id"])
            polled += 1
            new_deadlines += res.get("new_deadlines", 0)
        except Exception:
            continue
    conn.close()
    return polled, new_deadlines


# ---------------------------------------------------------------- live reads

def _live_brief(conn, user, account_id, cmid, lang):
    """Assignment brief straight from BLC (login + one page read).
    Returns the parse_assignment dict with course_name added."""
    row = _get_account(conn, user["id"], account_id)
    if row is None:
        raise ValueError("account not found")
    password = _decrypt_account_password(conn, account_id)
    opener, _jar = _open_session(dict(row), password, lang)
    _final, html = _fetch(
        opener, BASE_URL + "/mod/assign/view.php?id=%d" % cmid)
    brief = parse_assignment(html, cmid)
    if not brief["title"] and not brief["description"]:
        raise ValueError(
            "Assignment not found on BLC (cmid=%d). It may have been "
            "removed, or the link is wrong." % cmid)
    brief["course_name"] = ""
    return brief


def _live_forum(conn, user, account_id, cmid, lang):
    row = _get_account(conn, user["id"], account_id)
    if row is None:
        raise ValueError("account not found")
    password = _decrypt_account_password(conn, account_id)
    opener, _jar = _open_session(dict(row), password, lang)
    _final, html = _fetch(
        opener, BASE_URL + "/mod/forum/view.php?id=%d" % cmid)
    return parse_forum(html, cmid)


def _live_forums(conn, user, account_id, course_id, lang):
    """Forum list for one course, straight from its BLC course page.
    Returns {course_id, forums:[{cmid, name, url}]}."""
    row = _get_account(conn, user["id"], account_id)
    if row is None:
        raise ValueError("account not found")
    password = _decrypt_account_password(conn, account_id)
    opener, _jar = _open_session(dict(row), password, lang)
    _final, html = _fetch(
        opener, BASE_URL + "/course/view.php?id=%d" % course_id)
    return {"course_id": course_id,
            "forums": parse_forums(html, course_id)}


def _live_discussion(conn, user, account_id, discussion_id, lang):
    row = _get_account(conn, user["id"], account_id)
    if row is None:
        raise ValueError("account not found")
    password = _decrypt_account_password(conn, account_id)
    opener, _jar = _open_session(dict(row), password, lang)
    _final, html = _fetch(
        opener, BASE_URL + "/mod/forum/discuss.php?d=%d" % discussion_id)
    disc = parse_discussion(html, discussion_id)
    if not disc["posts"]:
        raise ValueError(
            "Discussion not found on BLC (d=%d). It may have been "
            "removed, or the link is wrong." % discussion_id)
    # Cache the posts (read-only) so the forum view works offline.
    mine = (user.get("name") or "").strip().lower()
    for p in disc["posts"]:
        is_mine = 1 if (mine and p["author"].strip().lower() == mine) else 0
        conn.execute(
            "INSERT OR IGNORE INTO blc_forum_posts (user_id, account_id, "
            "discussion_id, forum_id, course_id, author, subject, message, "
            "posted_at, is_mine) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], account_id, discussion_id, None, None,
             p["author"], p["subject"], p["message"], p["posted_at"],
             is_mine))
    conn.commit()
    for p in disc["posts"]:
        p["is_mine"] = bool(
            mine and p["author"].strip().lower() == mine)
    return disc


def _create_preview(conn, user_id, kind, summary, payload, ttl_hours=24):
    token = secrets.token_urlsafe(24)
    expires = (datetime.utcnow() + timedelta(hours=ttl_hours)).strftime(
        "%Y-%m-%d %H:%M:%S")
    conn.execute(
        "INSERT INTO ai_previews (token, user_id, kind, summary, payload, "
        "expires_at) VALUES (?, ?, ?, ?, ?, ?)",
        (token, user_id, kind, summary,
         json.dumps(payload, ensure_ascii=False), expires))
    return token


def _draft_forum_reply_text(discussion, post, lang):
    """A short, polite starting draft in the user's language. The
    user edits it before approving — the draft never posts itself."""
    subject = discussion.get("subject") or ""
    if lang == "bn":
        body = ("আসসালামু আলাইকুম,\n\n\"%s\" বিষয়ে আপনার পোস্টটি "
                "পড়েছি — বিষয়টি পরিষ্কারভাবে বুঝিয়ে দেওয়ার জন্য "
                "ধন্যবাদ। মূল বিষয়টির সঙ্গে আমি একমত, এবং এটি আমার "
                "কোর্সের কাজে সাহায্য করবে।\n\nধন্যবাদ।"
                % subject)
    else:
        body = ("Hello,\n\nI have read your post on \"%s\" — thank you "
                "for explaining it so clearly. I agree with the main "
                "point, and it will help me with my work on this "
                "course.\n\nThank you." % subject)
    return {"subject": "Re: %s" % subject if subject else "Re: discussion",
            "body": body}



# ---------------------------------------------------------------- auto-detect
# DEMO-EVE 2026-12-08: polling / manual Sync now detects NEW
# teacher-posted BLC items (assignment, presentation, assessment,
# text file/task, forum post), and on FIRST detection only:
#   1. writes a detailed notification (kind blc_new_<type>),
#   2. analyses the brief {type, course, topic, asks, requirements,
#      deadline},
#   3. prepares a solution/answer draft in the approval queue
#      (ai_previews kinds blc_assignment / blc_presentation /
#      blc_assessment / blc_text_task / blc_forum_reply).
# Nothing is posted or submitted without the user's approval; the
# only outward action remains an approved forum reply.
#
# Exactly-once: every candidate item gets a stable item_key in
# blc_seen_items (UNIQUE per user+account) BEFORE its draft is built,
# so re-syncs, polling + manual sync racing, or a crash mid-draft can
# never notify/draft the same item twice. Forum discussions key on
# discussion+reply-count+last-post so a NEW reply in an old discussion
# is a new item, while an unchanged discussion is not.
#
# Baseline: the first sync for an account (no seen items yet) marks
# pre-existing course activities / forum discussions / notices as
# "baseline" silently — otherwise connecting a real account with
# 27 courses would flood the queue with hundreds of old items.
# Calendar items due today or later ARE processed on first sync
# (they are actionable now), and a manual sync may pass
# detect_existing=true to process pre-existing items too (capped per
# sync; the rest stay unseen and are picked up by later syncs).

import hashlib as _hashlib
from datetime import timezone as _timezone

PREVIEW_KIND_BY_TYPE = {
    "assignment": "blc_assignment",
    "presentation": "blc_presentation",
    "assessment": "blc_assessment",
    "text_task": "blc_text_task",
    "forum_post": "blc_forum_reply",
}
_TYPE_LABEL = {
    "assignment": "assignment",
    "presentation": "presentation",
    "assessment": "assessment",
    "text_task": "text task",
    "forum_post": "forum post",
    "notice": "notice",
    "material": "course material",
}
MAX_NEW_DRAFTS_PER_SYNC = 10
MAX_FORUMS_PER_SYNC = 40
MAX_DISCUSSIONS_PER_FORUM = 10
DRAFT_TTL_HOURS = 72
_APP_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.environ.get("BLC_UPLOAD_DIR") or os.path.join(
    _APP_DIR, "uploads")

_ACTIVITY_LINK_RE = re.compile(
    r"/mod/(assign|quiz|choice|workshop|lesson|forum|data|glossary|"
    r"scorm|book|page|url|resource|feedback|survey|wiki|chat|"
    r"h5pactivity|lti)/view\.php\?id=(\d+)")
_MODULE_LABELS = {
    "assign": "Assignment", "quiz": "Quiz", "resource": "File",
    "page": "Page", "url": "URL", "book": "Book", "forum": "Forum",
    "workshop": "Workshop", "lesson": "Lesson", "choice": "Choice",
    "data": "Database", "glossary": "Glossary", "scorm": "SCORM package",
    "feedback": "Feedback", "survey": "Survey", "wiki": "Wiki",
    "chat": "Chat", "h5pactivity": "Interactive Content", "lti": "External tool",
}


def _clean_activity_name(name, module):
    """Moodle activity links carry an access-hide module label
    ("Graph Colouring Assignment"); strip that trailing label when
    it duplicates the module type, keep the teacher's own title."""
    name = re.sub(r"\s+", " ", name or "").strip()
    label = _MODULE_LABELS.get(module or "", "")
    if label and name.lower().endswith(" " + label.lower()) \
            and len(name) > len(label) + 2:
        name = name[:-(len(label) + 1)].strip()
    return name[:300]


def parse_course_activities(html, course_id):
    """Activities on a course page: links to /mod/<module>/view.php.
    Returns [{cmid, module, title, url, course_id}]. Forum activities
    are excluded here (their DISCUSSIONS are the items, handled via
    parse_forums + parse_forum). Only links actually on the page —
    never invented."""
    root = _parse_html(html)
    out, seen = [], set()
    for a in _anchors(root):
        href = a.attrs.get("href") or ""
        m = _ACTIVITY_LINK_RE.search(href)
        if not m:
            continue
        module, cmid = m.group(1), int(m.group(2))
        if module == "forum" or cmid in seen:
            continue
        name = _clean_activity_name(_node_text(a), module)
        if not name:
            continue
        seen.add(cmid)
        out.append({"cmid": cmid, "module": module, "title": name,
                    "url": _abs_url(href), "course_id": course_id})
    return out


# ---- classification -------------------------------------------------
# Order matters and is deliberate:
#   forum > quiz-as-assessment > presentation > assessment >
#   text task > material (resource/page/book/url with no task words)
#   > assignment (the default for assign/workshop/lesson/...).
# Word boundaries everywhere: "Software Testing" is an assignment,
# "Final Project Report" is not an exam, "Textbook" is not a text task.

# Bengali alternatives sit OUTSIDE the \b group: Bengali vowel signs
# are not word characters, so \b around them never matches reliably.
_PRESENTATION_RE = re.compile(
    r"\b(presentation|presentations|slides?|slide deck|powerpoint|pptx?|"
    r"present (your|the|on))\b|(উপস্থাপনা|প্রেজেন্টেশন)", re.I)
_ASSESSMENT_RE = re.compile(
    r"\b(assessment|assessments|quiz|quizzes|exam|exams|examination|"
    r"midterm|mid-term|final exam|lab test|class test|test \d|"
    r"viva|mcq|multiple choice)\b|(পরীক্ষা|মূল্যায়ন|কুইজ)", re.I)
_TEXT_TASK_RE = re.compile(
    r"\b(text file|text task|\.txt|worksheet|exercise|exercises|"
    r"lab task|practice task|reading task)\b|(টেক্সট ফাইল|অনুশীলনী)",
    re.I)
# Weak signal: only for file/page modules ("Task 4" as a resource);
# an assign-module "Task 1" is an assignment until its brief says more.
_TEXT_TASK_WEAK_RE = re.compile(r"\btask \d+\b", re.I)
_TASK_VERB_RE = re.compile(
    r"\b(complete|submit|answer|solve|write|prepare|upload)\b", re.I)
_MATERIAL_RE = re.compile(
    r"\b(lecture notes?|slides? \(pdf\)|reading material|textbook|"
    r"reference|handout|recorded lecture|video lecture)\b", re.I)


def classify_item(module, title, description=""):
    """Item type from Moodle module + title (+ brief text when known).
    One of assignment|presentation|assessment|text_task|forum_post|
    material. Pure function — the 100-input matrix tests this."""
    module = (module or "").lower()
    title = title or ""
    desc = description or ""
    if module in ("forum", "forum_discussion", "discussion"):
        return "forum_post"
    if module == "quiz":
        return "assessment"
    # Presentation/assessment words in the TITLE decide first; the
    # brief only decides when the title is neutral, so an assignment
    # whose brief merely mentions "the final exam" stays assignment.
    if _PRESENTATION_RE.search(title):
        return "presentation"
    if _ASSESSMENT_RE.search(title):
        return "assessment"
    if module in ("resource", "page", "book", "url"):
        if _TEXT_TASK_RE.search(title) or _TEXT_TASK_RE.search(desc) \
                or _TEXT_TASK_WEAK_RE.search(title):
            return "text_task"
        if _MATERIAL_RE.search(title):
            return "material"
        if _TASK_VERB_RE.search(desc) and len(desc) >= 40:
            return "text_task"
        # A bare file/page with no task language is course material,
        # not a task we should invent a solution for.
        return "material"
    if desc and re.search(
            r"\b(prepare|give|make|deliver|submit)\b[^.]{0,60}"
            r"\b(presentation|slides?)\b", desc, re.I):
        return "presentation"
    if _TEXT_TASK_RE.search(title):
        return "text_task"
    if desc:
        # Neutral title ("Task 1", "Activity 3"): let a clear brief
        # decide, but only on strong phrasing.
        if re.search(r"\b(prepare|give|make|deliver|submit)\b[^.]{0,60}"
                     r"\b(presentation|slides?)\b", desc, re.I):
            return "presentation"
        if re.search(r"\b(this (is|will be) (an? )?(assessment|exam|test|quiz)|"
                     r"assessment (task|brief))\b", desc, re.I):
            return "assessment"
        if _TEXT_TASK_RE.search(desc):
            return "text_task"
    if module in ("choice", "feedback", "survey"):
        return "assessment"
    return "assignment"


def _topic_from_title(title, item_type):
    """Topic = the teacher's title minus its type prefix
    ("Assignment 1: Graph Colouring" -> "Graph Colouring",
    "Presentation on Sorting" -> "Sorting"). Falls back to the full
    title; never invented."""
    t = re.sub(r"\s+", " ", title or "").strip()
    t = re.sub(r"(?i)^(assignment|presentation|assessment|quiz|exam|"
               r"lab task|text task|task|activity|homework)\s*"
               r"(\d+|one|two|three)?\s*[:\-–—]\s*", "", t).strip()
    t = re.sub(r"(?i)^(midterm|final|class|lab)?\s*"
               r"(assessment|exam|examination|quiz|test)\s*[:\-–—]\s*",
               "", t).strip()
    t = re.sub(r"(?i)^(presentation|slides?)\s+on\s+", "", t).strip()
    t = re.sub(r"(?i)\s*\((assignment|presentation|assessment|quiz)\)\s*$",
               "", t).strip()
    if t.lower() in ("text file", "task", "assignment", "presentation",
                     "assessment", "quiz", "exam", "activity"):
        return (title or "").strip()
    return t or (title or "").strip()


_ASK_VERB_RE = re.compile(
    r"\b(write|explain|describe|discuss|prepare|present|submit|answer|"
    r"create|implement|design|compare|analyse|analyze|evaluate|"
    r"calculate|solve|draw|list|identify|demonstrate|develop|build|"
    r"complete|upload|read|watch|attempt|choose|select)\b", re.I)
_REQ_WORD_RE = re.compile(
    r"\b(must|should|required|requirement|maximum|minimum|at least|"
    r"at most|no more than|word limit|deadline|submit|format|marks?|"
    r"group|individual|font|spacing|reference|citation|plagiarism)\b",
    re.I)


def _sentences(text):
    text = re.sub(r"\s+", " ", (text or "")).strip()
    if not text:
        return []
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'])", text)
    return [p.strip() for p in parts if len(p.strip()) >= 12]


def analyse_brief(item_type, course_name, title, description, due_at):
    """Structured brief analysis. Every field comes from the brief
    itself; missing deadline stays None, missing asks/requirements
    stay empty lists — nothing is invented."""
    desc = (description or "").strip()
    lines = [ln.strip(" \t-•*") for ln in desc.splitlines()]
    lines = [ln for ln in lines if len(ln) >= 8]
    sents = _sentences(desc)
    asks = []
    pool = sents + lines
    for cand in pool:
        c = re.sub(r"^(q|question)\s*\d+\s*[:.)]\s*", "", cand, flags=re.I)
        if (c.endswith("?") or _ASK_VERB_RE.search(c)) \
                and len(c) <= 300 and not any(
                    c in a or a in c for a in asks):
            asks.append(c)
        if len(asks) >= 6:
            break
    if not asks and sents:
        asks = sents[:2]
    requirements = []
    # Concrete measurable requirements first (exact numbers from brief).
    for pat, fmt in (
            (r"(\d[\d,]*)\s*(?:-|–|to)?\s*(\d[\d,]*)?\s*words?\b",
             lambda m: "Length: %s words" % (
                 ("%s-%s" % (m.group(1), m.group(2))) if m.group(2)
                 else m.group(1))),
            (r"(\d+)\s*(?:-|–|to)?\s*(\d+)?\s*pages?\b",
             lambda m: "Length: %s pages" % (
                 ("%s-%s" % (m.group(1), m.group(2))) if m.group(2)
                 else m.group(1))),
            (r"(\d+)\s*(?:-|–|to)?\s*(\d+)?\s*slides?\b",
             lambda m: "Slides: %s" % (
                 ("%s-%s" % (m.group(1), m.group(2))) if m.group(2)
                 else m.group(1))),
            (r"(\d+)\s*(?:-|–|to)?\s*(\d+)?\s*minutes?\b",
             lambda m: "Time: %s minutes" % (
                 ("%s-%s" % (m.group(1), m.group(2))) if m.group(2)
                 else m.group(1))),
            (r"(\d+)\s*marks?\b", lambda m: "Marks: %s" % m.group(1)),
            (r"\b(pdf|docx?|pptx?|txt|xlsx?|zip)\b",
             lambda m: "File format: %s" % m.group(1).upper()),
            (r"groups? of (\d+)", lambda m: "Group size: %s" % m.group(1)),
            (r"font size\s*(\d+)", lambda m: "Font size: %s" % m.group(1))):
        m = re.search(pat, desc, re.I)
        if m:
            val = fmt(m)
            if val not in requirements:
                requirements.append(val)
    for cand in pool:
        if _REQ_WORD_RE.search(cand) and cand not in requirements \
                and cand not in asks and len(cand) <= 300:
            requirements.append(cand)
        if len(requirements) >= 8:
            break
    # Forum reply-count instruction (REV8): "Reply twice. First
    # reply: ... Second reply: respond to a classmate..." must be
    # captured whole — count + each instruction — so two distinct
    # drafts can be prepared.
    reply_count = 1
    reply_instructions = []
    _hay = (title or "") + "\n" + desc
    _num = {"one": 1, "two": 2, "three": 3, "twice": 2}
    m = re.search(r"(?i)\breply\s+(twice|two\s+times|three\s+times|"
                  r"2\s+times|3\s+times)\b", _hay) or re.search(
        r"(?i)\b(two|three|2|3)\s+repl(?:y|ies)\b", _hay)
    if m:
        w = m.group(1).lower()
        reply_count = 2 if w.startswith(("twice", "two", "2")) else 3
    for lab in ("first", "second", "third"):
        mm = re.search(r"(?i)\b%s\s+reply\s*[:\-]\s*([^.]+\.)" % lab,
                       desc)
        if mm:
            reply_instructions.append(
                "%s reply: %s" % (lab.capitalize(), mm.group(1).strip()))
    if reply_instructions:
        reply_count = max(reply_count, len(reply_instructions))
        for ins in reply_instructions:
            if ins not in asks:
                asks.append(ins)
    return {"type": item_type,
            "course": course_name or "",
            "topic": _topic_from_title(title, item_type),
            "title": title or "",
            "asks": asks,
            "requirements": requirements,
            "deadline": due_at,
            "reply_count": reply_count,
            "reply_instructions": reply_instructions}


def _item_key(candidate):
    """Stable exactly-once key for a candidate item."""
    if candidate.get("discussion_id"):
        return "forum_discussion:%d:%s:%s" % (
            candidate["discussion_id"],
            candidate.get("replies", 0),
            candidate.get("last_post") or candidate.get("posted_at") or "")
    if candidate.get("cmid"):
        return "%s:%d" % (candidate.get("module") or "activity",
                          candidate["cmid"])
    digest = _hashlib.sha1(
        ((candidate.get("url") or "") + "|" +
         (candidate.get("title") or "")).encode("utf-8")).hexdigest()[:16]
    return "notice:%s" % digest


# ---- brief fetching ---------------------------------------------------

_DUE_LABEL_RE = re.compile(
    r"(Due date|Close date|Closes|will close|Submission deadline|"
    r"Deadline|Last date)", re.I)


def parse_activity_page(html, cmid, module):
    """Generic module page (assign/quiz/resource/page/...): title,
    due date, description, attachments. Extends parse_assignment
    with quiz close-date phrasing; missing stays None/empty."""
    brief = parse_assignment(html, cmid)
    if not brief["due_at"]:
        m = _DUE_LABEL_RE.search(html or "")
        if m:
            segment = html[m.start():m.start() + 600]
            brief["due_at"] = _parse_moodle_date(segment)
    if not brief["description"]:
        root = _parse_html(html)
        main = None
        for node in _find_all(root, "div"):
            if node.attrs.get("id") in ("region-main", "maincontent") \
                    or _class_contains(node, "course-content"):
                main = node
                break
        if main is not None:
            text = _node_text_block(main)
            if brief["title"] and text.startswith(brief["title"]):
                text = text[len(brief["title"]):].strip()
            brief["description"] = text[:8000]
    brief["module"] = module
    return brief


def _fetch_text_capped(opener, url, cap=200000):
    """GET a text attachment, capped. Returns text or ''."""
    req = urllib.request.Request(url, headers={})
    try:
        with opener.open(req, timeout=_TIMEOUT) as resp:
            raw = resp.read(cap + 1)
    except Exception:
        return ""
    if len(raw) > cap:
        raw = raw[:cap]
    return raw.decode("utf-8", "replace").strip()


def _fetch_brief(opener, candidate):
    """Brief for one candidate. Returns dict with title/description/
    due_at/attachments (+discussion/posts for forum). Raises
    ValueError with an honest message when the page cannot be read;
    the caller still notifies and drafts from the title."""
    module = candidate.get("module") or "assign"
    if candidate.get("discussion_id"):
        _f, html = _fetch(opener, BASE_URL + "/mod/forum/discuss.php?d=%d"
                          % candidate["discussion_id"])
        disc = parse_discussion(html, candidate["discussion_id"])
        if not disc["posts"]:
            raise ValueError("forum discussion could not be read on BLC")
        first = disc["posts"][0]
        latest = disc["posts"][-1]
        _desc = first["message"] or ""
        if latest is not first and latest["message"] and \
                latest["message"] not in _desc:
            _desc = (_desc + "\n\nLatest post by %s: %s"
                     % (latest["author"] or "a classmate",
                        latest["message"])).strip()
        return {"title": candidate.get("title") or disc["subject"],
                "description": _desc,
                "due_at": candidate.get("due_at"),
                "attachments": [], "discussion": disc,
                "reply_to_post_id": latest["id"],
                "author": latest["author"] or candidate.get("author") or ""}
    cmid = candidate.get("cmid")
    url = BASE_URL + "/mod/%s/view.php?id=%d" % (module, cmid)
    final_url, html = _fetch(opener, url)
    brief = parse_activity_page(html, cmid, module)
    if "/pluginfile.php/" in final_url:
        # Resource redirected straight to the file (e.g. a .txt task):
        # the body IS the brief text.
        text = _strip_tags(html)[:8000]
        if text:
            brief["description"] = text
        brief["attachments"] = [{"name": candidate.get("title") or "file",
                                 "url": final_url}]
    if not brief["title"]:
        brief["title"] = candidate.get("title") or ""
    if len(brief["description"] or "") < 40:
        # Brief may live in an attached text file — read it (txt/md
        # only, capped). Other formats are listed, never guessed.
        for att in brief["attachments"]:
            if re.search(r"\.(txt|md)(\?|$)", att["url"], re.I) or \
                    re.search(r"\.(txt|md)$", att["name"], re.I):
                text = _fetch_text_capped(opener, att["url"])
                if text:
                    brief["description"] = (
                        (brief["description"] + "\n\n" + text).strip()
                    )[:8000]
                    break
    return brief


# ---- draft documents ----------------------------------------------------

def _save_draft_file(data, ext):
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    name = secrets.token_hex(16) + "." + ext
    with open(os.path.join(UPLOAD_DIR, name), "wb") as f:
        f.write(data)
    return "/uploads/" + name


def _safe_doc_name(topic, ext):
    base = re.sub(r"[^A-Za-z0-9]+", "-", topic or "blc-draft").strip("-")
    return (base[:60] or "blc-draft") + "." + ext


def _brief_sentences(description, limit=6):
    return [s for s in _sentences(description) if len(s) >= 30][:limit]



def _composed_sentences(topic, target_words, question=""):
    """Real composed sentences about the topic from sources (the AI
    engine's multi-source composer), or [] when no source covers it.
    Used so BLC drafts carry actual content, not placeholders."""
    try:
        import ai_engine
        fast = ai_engine._fast_topic_sentences(topic, target_words)
        if fast and sum(len(x.split()) for x in fast) >= min(
                120, target_words * 0.5):
            return fast
        comp = ai_engine._compose_length_text(
            ai_engine._search_topic_for(topic), "en", target_words,
            "words", question or topic, weave_multi=False)
    except Exception:
        comp = None
    if not comp or not comp.get("reply"):
        return []
    try:
        import ai_engine
        body = ai_engine._strip_citation_artefacts(
            ai_engine._doc_body_text(comp["reply"]))
        body = re.sub(r"\n\nNote: [^\n]*", "", body)
        return [x.strip() for x in ai_engine._split_sentences(body)
                if len(x.strip()) >= 25]
    except Exception:
        return []


def _forum_topic_question(title, description):
    t = re.sub(r"(?i)^discussion\s*[:\-]\s*", "", title or "").strip()
    t = re.sub(r"(?i)\breply\s+(twice|two times|three times)\b.*$",
               "", t).strip(" .")
    m = re.search(r"(?i)opinion on (?:whether\s+)?([^.,]+)", description or "")
    if m and len(m.group(1).strip()) >= 12:
        return m.group(1).strip(), t
    return t, t


def _forum_draft_texts(candidate, brief, analysis, lang):
    """Distinct forum reply drafts. One reply -> one draft. A
    two-reply instruction -> TWO genuinely different drafts: (1) own
    opinion on the topic with composed, topic-specific content;
    (2) a response to a classmate's opinion (quoting their post
    when one exists), agreeing/disagreeing with reasons. Each is
    approved and posted separately, exactly once."""
    disc = brief.get("discussion") or {}
    posts = disc.get("posts") or []
    title = candidate.get("title") or disc.get("subject") or ""
    desc = brief.get("description") or ""
    count = int(analysis.get("reply_count") or 1)
    subject = "Re: %s" % title if title else "Re: discussion"
    topic_q, topic_title = _forum_topic_question(title, desc)
    # draft language follows the teacher's instruction language
    draft_lang = "en" if re.search(r"[A-Za-z]{4,}", desc) else lang
    min_words = 0
    m = re.search(r"(?i)at least\s+(\d+)\s+words", desc)
    if m:
        min_words = int(m.group(1))
    sents = _composed_sentences(topic_q, max(220, min_words * count + 60),
                                question=topic_q)
    half = max(2, len(sents) // 2)
    first_sents, second_sents = sents[:half], sents[half:]
    # classmate post: latest post that is not the teacher's first post
    classmate = None
    if len(posts) > 1:
        for p in reversed(posts[1:]):
            if (p.get("author") or "") != (posts[0].get("author") or ""):
                classmate = p
                break
    drafts = []
    if draft_lang == "bn" and not sents:
        d = _draft_forum_reply_text({"subject": title}, posts[-1] if posts else {}, "bn")
        return [{"label": "", "subject": d["subject"], "body": d["body"],
                 "reply_to_post_id": brief.get("reply_to_post_id")}]
    # --- draft 1: own opinion
    body1 = ["Assalamu alaikum,"]
    if count >= 2:
        body1.append("In my opinion, whether %s is an important "
                     "question, and my view is that it should be "
                     "answered with care for the people affected by it."
                     % topic_q.rstrip("?"))
    else:
        body1.append("Thank you for opening this discussion on %s."
                     % topic_title.rstrip("?"))
    if first_sents:
        body1.append(" ".join(first_sents))
    else:
        body1.append("The main point I want to make is that %s affects "
                     "real users, so the reasons behind a decision "
                     "matter as much as the decision itself. For "
                     "example, when a system makes a choice about a "
                     "person, that person deserves a clear explanation "
                     "they can understand and question."
                     % topic_q.rstrip("?"))
    body1.append("That is my own opinion on this topic. Thank you.")
    drafts.append({"label": "Reply 1 of %d — your own opinion" % count
                   if count >= 2 else "",
                   "subject": subject, "body": "\n\n".join(body1),
                   "reply_to_post_id": (posts[0].get("id") if posts
                                        else brief.get("reply_to_post_id"))})
    if count >= 2:
        body2 = ["Assalamu alaikum,"]
        if classmate:
            quote = re.sub(r"\s+", " ", classmate.get("message") or "").strip()
            body2.append("I read %s's opinion on this topic: \"%s\""
                         % (classmate.get("author") or "my classmate",
                            quote[:240]))
            body2.append("I agree with the main direction of that "
                         "opinion, because it puts the user's "
                         "understanding first.")
        else:
            body2.append("I read my classmate's opinion on whether %s with "
                         "interest. I agree with the main direction of "
                         "that opinion, because it puts the user's "
                         "understanding first." % topic_q.rstrip("?"))
        if second_sents:
            body2.append(" ".join(second_sents))
        else:
            body2.append("Where I would add one point is this: an "
                         "explanation is only useful if it is honest "
                         "about limits as well as reasons, so users are "
                         "not misled by a simple story. That balance is "
                         "what makes an opinion on %s convincing to me."
                         % topic_q.rstrip("?"))
        body2.append("Thank you for sharing your view — it helped me "
                     "think about the topic from another side.")
        drafts.append({"label": "Reply 2 of %d — respond to a classmate"
                       % count,
                       "subject": subject, "body": "\n\n".join(body2),
                       "reply_to_post_id": (classmate.get("id")
                                            if classmate else
                                            brief.get("reply_to_post_id"))})
    return drafts[:count]


def _draft_document(item_type, analysis, description):
    """Solution/answer draft with REAL composed content addressing
    the brief: the topic is composed from sources (multi-source
    engine), the brief's asks structure the sections, and composed
    sentences fill them — no bracket placeholders. When no source
    covers the topic, the brief's own sentences are the material
    and the draft says to check course material. Returns
    (doc_dict, outline_or_None)."""
    topic = analysis["topic"] or analysis["title"]
    asks = analysis["asks"] or ["Complete the task as described in the brief."]
    reqs = analysis["requirements"]
    brief_sents = _brief_sentences(description)
    try:
        import ai_engine
        target = ai_engine._target_words_from_text(
            (description or "") + " " + " ".join(reqs), default=400)
    except Exception:
        target = 400
    sents = _composed_sentences(topic, target,
                                question=" ".join(asks[:2]) or topic)
    if not sents:
        sents = [x for x in brief_sents
                 if not re.match(r"(?i)^(prepare|write|submit|complete|"
                                 r"present|please)\b", x)]
    def chunk(i, n):
        if not sents:
            return ""
        per = max(1, len(sents) // max(1, n))
        part = sents[i * per:(i + 1) * per] if i < n - 1 else sents[i * per:]
        return " ".join(part)
    blocks = []
    if analysis["course"]:
        blocks.append({"kind": "p", "text": "Course: %s" % analysis["course"]})
    if analysis["deadline"]:
        blocks.append({"kind": "p",
                       "text": "Deadline: %s" % analysis["deadline"]})
    blocks.append({"kind": "h", "text": "What the teacher asked"})
    for a in asks:
        blocks.append({"kind": "p", "text": "- " + a})
    if reqs:
        blocks.append({"kind": "h", "text": "Requirements from the brief"})
        for r in reqs:
            blocks.append({"kind": "p", "text": "- " + r})
    outline = None
    if item_type == "presentation":
        slides = [{"slide": 1, "title": topic,
                   "points": ["Course: %s" % (analysis["course"] or "-"),
                              "Presented by: your name and ID"],
                   "speaker_note": "Introduce yourself and the topic."},
                  {"slide": 2, "title": "Agenda",
                   "points": [a.rstrip(".") for a in asks[:5]],
                   "speaker_note": "Tell the audience what you will cover."}]
        n = 3
        for i, ask in enumerate(asks):
            points = []
            body = chunk(i, len(asks))
            for sent in re.split(r"(?<=[.!?])\s+", body):
                if len(sent.strip()) >= 25 and len(points) < 4:
                    points.append(sent.strip())
            if not points:
                points.append("Key point to explain: %s" % ask.rstrip("."))
            slides.append({"slide": n, "title": ask.rstrip(".")[:90],
                           "points": points,
                           "speaker_note": "Explain this point in your "
                                           "own words; do not read the slide."})
            n += 1
        slides.append({"slide": n, "title": "Conclusion",
                       "points": ["Summary of %s" % topic,
                                  "The main takeaway is how the points "
                                  "above work together in practice."],
                       "speaker_note": "End with the one idea the "
                                       "audience should remember."})
        slides.append({"slide": n + 1, "title": "Thank You",
                       "points": ["Questions are welcome."],
                       "speaker_note": "Invite questions."})
        outline = slides
        blocks.append({"kind": "h", "text": "Slide-by-slide outline"})
        for sl in slides:
            blocks.append({"kind": "h",
                           "text": "Slide %d: %s" % (sl["slide"], sl["title"])})
            for p in sl["points"]:
                blocks.append({"kind": "p", "text": "- " + p})
            blocks.append({"kind": "p",
                           "text": "Speaker note: " + sl["speaker_note"]})
    elif item_type == "assessment":
        blocks.append({"kind": "h", "text": "Draft answers"})
        blocks.append({"kind": "p", "text":
                       "Prepared from the assessment brief and sources "
                       "on the topic. Check every answer against your "
                       "course material before submitting."})
        for i, ask in enumerate(asks):
            blocks.append({"kind": "h",
                           "text": "Question %d: %s" % (i + 1, ask.rstrip("."))})
            body = chunk(i, len(asks))
            blocks.append({"kind": "p", "text": body or
                           "Answer this from your course material on %s, "
                           "starting with the definition, then the main "
                           "steps, one example, and a short conclusion."
                           % topic})
    elif item_type == "text_task":
        blocks.append({"kind": "h", "text": "Draft response"})
        if sents:
            # flowing response in paragraphs, addressing the asks
            per = 4
            for i in range(0, len(sents), per):
                blocks.append({"kind": "p",
                               "text": " ".join(sents[i:i + per])})
        else:
            for sent in brief_sents[:3]:
                blocks.append({"kind": "p", "text": sent})
            blocks.append({"kind": "p", "text":
                           "Complete this response from your course "
                           "material on %s, following the requirements "
                           "above." % topic})
    else:  # assignment fallback
        blocks.append({"kind": "h", "text": "Introduction"})
        blocks.append({"kind": "p", "text":
                       chunk(0, len(asks) + 1) or
                       "This assignment is about %s." % topic})
        for i, ask in enumerate(asks):
            blocks.append({"kind": "h", "text": ask.rstrip(".")[:120]})
            blocks.append({"kind": "p", "text":
                           chunk(i + 1, len(asks) + 1) or
                           "Cover this point from your course material "
                           "with an example."})
        blocks.append({"kind": "h", "text": "Conclusion"})
        blocks.append({"kind": "p", "text":
                       "In conclusion, the sections above cover the "
                       "main points of %s." % topic})
    label = {"presentation": "Presentation Draft",
             "assessment": "Assessment Draft Answers",
             "text_task": "Text Task Draft",
             "assignment": "Assignment Draft"}.get(item_type, "BLC Draft")
    doc_title = "%s: %s" % (label, topic)
    return {"title": doc_title, "lang": "en", "blocks": blocks}, outline


def _build_draft_files(item_type, analysis, description):
    """Word + PDF for a draft. PDF failure (e.g. Bengali title) is
    reported honestly in pdf_error; Word still stands."""
    from modules import mod_docgen
    doc, outline = _draft_document(item_type, analysis, description)
    out = {"outline": outline, "draft_title": doc["title"],
           "draft_text": "\n\n".join(
               b["text"] for b in doc["blocks"])[:12000]}
    docx_data = mod_docgen.docx_bytes(doc)
    out["docx_url"] = _save_draft_file(docx_data, "docx")
    out["docx_name"] = _safe_doc_name(analysis["topic"], "docx")
    try:
        pdf_data = mod_docgen.pdf_bytes(doc)
        out["pdf_url"] = _save_draft_file(pdf_data, "pdf")
        out["pdf_name"] = _safe_doc_name(analysis["topic"], "pdf")
    except Exception as e:
        out["pdf_url"] = None
        out["pdf_name"] = None
        out["pdf_error"] = str(e)[:160]
    return out


def execute_blc_draft_preview(conn, user, payload):
    """Approved blc_presentation / blc_assessment / blc_text_task
    preview: the draft files are already built; approving only
    confirms the user reviewed them. NOTHING is submitted to BLC —
    the user downloads and uploads himself. Registered into
    mod_teacher_assignment.PREVIEW_EXECUTORS by
    _register_preview_executors (server.py routes unknown kinds
    there); blc_assignment/blc_forum_reply keep their server paths."""
    return {"topic": payload.get("topic"),
            "type": payload.get("type"),
            "docx_url": payload.get("docx_url"),
            "pdf_url": payload.get("pdf_url"),
            "note": "Draft ready — download the files and submit them "
                    "on BLC yourself. Nothing was submitted."}


def _register_preview_executors():
    try:
        from modules import mod_teacher_assignment as _mta
        executors = getattr(_mta, "PREVIEW_EXECUTORS", None)
        if executors is None:
            executors = {}
            _mta.PREVIEW_EXECUTORS = executors
        for kind in ("blc_presentation", "blc_assessment", "blc_text_task"):
            executors.setdefault(kind, execute_blc_draft_preview)
    except Exception:
        pass


def _notify_new_item(conn, user_id, item_type, candidate, analysis,
                     token, draft_error=None):
    """Detailed exactly-once notification for a newly detected item.
    Returns notification id. Caller catches failure (draft stands)."""
    label = _TYPE_LABEL.get(item_type, item_type)
    course = analysis.get("course") or candidate.get("course_name") or ""
    title = "New %s on BLC%s: %s" % (
        label, (" in " + course) if course else "",
        candidate.get("title") or analysis.get("topic") or "")
    lines = []
    if candidate.get("author"):
        lines.append("Posted by %s." % candidate["author"])
    if analysis.get("deadline"):
        lines.append("Deadline: %s." % analysis["deadline"])
    if analysis.get("asks"):
        lines.append("Teacher asked: " + "; ".join(analysis["asks"][:3]))
    if analysis.get("requirements"):
        lines.append("Requirements: " +
                     "; ".join(analysis["requirements"][:4]))
    if token:
        lines.append("A draft is ready in your approval queue — review "
                     "it before anything is submitted or posted.")
    elif draft_error:
        lines.append("A draft could not be prepared automatically: %s"
                     % draft_error)
    cur = conn.execute(
        "INSERT INTO notifications (user_id, kind, title, body, link, "
        "ref_token, ref_message_id, is_read) VALUES (?, ?, ?, ?, ?, ?, ?, 0)",
        (user_id, "blc_new_" + item_type, title[:300],
         " ".join(lines)[:1500], "#/blc", token or "", None))
    return cur.lastrowid


def _process_new_item(conn, user, account_id, opener, candidate, lang):
    """First-detection pipeline for one candidate: mark seen FIRST
    (exactly-once), fetch+analyse brief, build draft preview,
    notify in detail. Returns result dict; never raises for a
    single item (errors land in result["error"])."""
    user_id = user["id"]
    key = candidate["item_key"]
    item_type = classify_item(candidate.get("module"),
                              candidate.get("title"))
    now = _now()
    conn.execute(
        "INSERT INTO blc_seen_items (user_id, account_id, item_key, "
        "type, module, course_id, course_name, title, cmid, "
        "discussion_id, url, due_at, status, first_seen_at, "
        "last_seen_at, replies, last_post) VALUES (?, ?, ?, ?, ?, ?, "
        "?, ?, ?, ?, ?, ?, 'detected', ?, ?, ?, ?)",
        (user_id, account_id, key, item_type, candidate.get("module"),
         candidate.get("course_id"), candidate.get("course_name") or "",
         candidate.get("title") or "", candidate.get("cmid"),
         candidate.get("discussion_id"), candidate.get("url") or "",
         candidate.get("due_at"), now, now,
         candidate.get("replies"), candidate.get("last_post")))
    conn.commit()
    result = {"item_key": key, "type": item_type,
              "title": candidate.get("title") or "",
              "course": candidate.get("course_name") or "",
              "course_id": candidate.get("course_id"),
              "cmid": candidate.get("cmid"),
              "discussion_id": candidate.get("discussion_id"),
              "url": candidate.get("url") or "",
              "deadline": candidate.get("due_at"),
              "analysis": None, "preview_kind": None,
              "preview_token": None, "notification_id": None,
              "draft": None, "error": None}
    brief = {}
    brief_error = None
    try:
        brief = _fetch_brief(opener, candidate)
    except Exception as e:
        brief_error = str(e)[:200]
        brief = {"title": candidate.get("title") or "",
                 "description": "", "due_at": candidate.get("due_at"),
                 "attachments": []}
    description = brief.get("description") or ""
    due_at = brief.get("due_at") or candidate.get("due_at")
    # Re-classify with the brief when the title was neutral (a
    # "Task 1" whose brief says "prepare a presentation").
    refined = classify_item(candidate.get("module"),
                            candidate.get("title"), description)
    if refined != item_type and item_type != "forum_post":
        item_type = refined
        result["type"] = item_type
    analysis = analyse_brief(item_type,
                             candidate.get("course_name") or "",
                             candidate.get("title") or brief.get("title"),
                             description, due_at)
    if brief_error:
        analysis["brief_error"] = brief_error
    result["analysis"] = analysis
    result["deadline"] = due_at
    # Own forum post (my reply changed the discussion state): record
    # silently, never draft a reply to myself.
    mine = (user.get("name") or "").strip().lower()
    if item_type == "forum_post" and mine and \
            (brief.get("author") or "").strip().lower() == mine:
        conn.execute(
            "UPDATE blc_seen_items SET status='own_post', type=?, "
            "analysis_json=? WHERE user_id=? AND account_id=? AND item_key=?",
            (item_type, json.dumps(analysis, ensure_ascii=False),
             user_id, account_id, key))
        conn.commit()
        result["status"] = "own_post"
        return result
    token = None
    draft_info = None
    draft_error = None
    preview_kind = PREVIEW_KIND_BY_TYPE.get(item_type)
    try:
        if item_type == "assignment":
            token, draft_info = _draft_assignment(
                conn, user, account_id, candidate, brief, analysis, lang)
        elif item_type == "forum_post":
            token, draft_info = _draft_forum(
                conn, user, account_id, candidate, brief, analysis, lang)
        elif preview_kind:
            token, draft_info = _draft_document_preview(
                conn, user, account_id, candidate, brief, analysis,
                preview_kind)
        # material / notice: notification only, no draft invented.
    except Exception as e:
        draft_error = str(e)[:200]
        result["error"] = draft_error
    result["preview_kind"] = preview_kind if token else None
    result["preview_token"] = token
    result["draft"] = draft_info
    notification_id = None
    try:
        notification_id = _notify_new_item(
            conn, user_id, item_type, candidate, analysis, token,
            draft_error)
    except Exception as e:
        try:
            db.audit(conn, user_id, "notification_failed",
                     "kind=blc_new_%s error=%s" % (item_type, str(e)[:120]))
        except Exception:
            pass
    result["notification_id"] = notification_id
    status = ("draft_ready" if token else
              "draft_failed" if preview_kind else "notified")
    result["status"] = status
    conn.execute(
        "UPDATE blc_seen_items SET status=?, type=?, due_at=?, "
        "preview_token=?, preview_kind=?, notification_id=?, "
        "analysis_json=?, error=? WHERE user_id=? AND account_id=? "
        "AND item_key=?",
        (status, item_type, due_at, token,
         preview_kind if token else None, notification_id,
         json.dumps(analysis, ensure_ascii=False), draft_error,
         user_id, account_id, key))
    conn.commit()
    return result


def _base_payload(account_id, candidate, brief, analysis):
    return {"account_id": account_id,
            "item_key": candidate["item_key"],
            "type": analysis["type"],
            "cmid": candidate.get("cmid"),
            "discussion_id": candidate.get("discussion_id"),
            "course_id": candidate.get("course_id"),
            "course_name": candidate.get("course_name") or "",
            "title": candidate.get("title") or "",
            "topic": analysis["topic"],
            "url": candidate.get("url") or "",
            "deadline": analysis["deadline"],
            "due_at": analysis["deadline"],
            "analysis": analysis,
            "brief_excerpt": (brief.get("description") or "")[:1500],
            "attachments": brief.get("attachments") or [],
            "note": "Draft only — nothing has been submitted or "
                    "posted to BLC. Review, then submit it yourself "
                    "(forum replies post only after you approve)."}


def _draft_assignment(conn, user, account_id, candidate, brief,
                      analysis, lang):
    """Assignment Word+PDF via the existing teacher-assignment
    builder; on any failure, our own structured draft files so the
    queue still holds a usable starting draft (honestly labelled)."""
    brief_for_builder = {
        "cmid": candidate.get("cmid"),
        "course_name": candidate.get("course_name") or "",
        "title": candidate.get("title") or brief.get("title") or "",
        "due_at": analysis["deadline"],
        "description": brief.get("description") or ""}
    try:
        from modules import mod_teacher_assignment
        _pre_existing = conn.execute(
            "SELECT COUNT(*) AS c FROM ai_previews WHERE user_id=? "
            "AND kind='blc_assignment' AND status='pending'",
            (user["id"],)).fetchone()["c"]
        res = mod_teacher_assignment.make_assignment_from_blc(
            conn, user, account_id, brief_for_builder, lang)
        token = res.get("token")
        if not token:
            raise ValueError("assignment builder returned no draft")
        # Merge analysis/item info into the builder's payload so the
        # approval card carries the full contract.
        row = conn.execute(
            "SELECT payload FROM ai_previews WHERE token=?",
            (token,)).fetchone()
        payload = {}
        if row is not None:
            try:
                payload = json.loads(row["payload"] or "{}")
            except ValueError:
                payload = {}
        merged = _base_payload(account_id, candidate, brief, analysis)
        merged.update(payload)
        merged["analysis"] = analysis
        merged["item_key"] = candidate["item_key"]
        merged["type"] = "assignment"
        conn.execute("UPDATE ai_previews SET payload=? WHERE token=?",
                     (json.dumps(merged, ensure_ascii=False), token))
        # The builder also wrote an "assignment_ready" notification;
        # our detailed blc_new_assignment notification replaces it,
        # so remove the duplicate when this call created the draft
        # (a pre-existing manual draft keeps its notification).
        _now_count = conn.execute(
            "SELECT COUNT(*) AS c FROM ai_previews WHERE user_id=? "
            "AND kind='blc_assignment' AND status='pending'",
            (user["id"],)).fetchone()["c"]
        if _now_count > _pre_existing:
            conn.execute(
                "DELETE FROM notifications WHERE user_id=? AND "
                "kind='assignment_ready' AND ref_token=?",
                (user["id"], token))
        conn.commit()
        return token, {"docx_url": merged.get("docx_url"),
                       "pdf_url": merged.get("pdf_url"),
                       "docx_name": merged.get("docx_name"),
                       "pdf_name": merged.get("pdf_name"),
                       "builder": "teacher_assignment"}
    except Exception as builder_error:
        files = _build_draft_files("assignment", analysis,
                                   brief.get("description") or "")
        payload = _base_payload(account_id, candidate, brief, analysis)
        payload.update(files)
        payload["builder"] = "blc_fallback"
        payload["builder_error"] = str(builder_error)[:200]
        summary = ("Assignment draft ready (BLC): %s — review it, "
                   "download Word/PDF and upload to BLC yourself."
                   % analysis["topic"])
        token = _create_preview(conn, user["id"], "blc_assignment",
                                summary, payload,
                                ttl_hours=DRAFT_TTL_HOURS)
        conn.commit()
        return token, {"docx_url": files.get("docx_url"),
                       "pdf_url": files.get("pdf_url"),
                       "docx_name": files.get("docx_name"),
                       "pdf_name": files.get("pdf_name"),
                       "builder": "blc_fallback"}


def _draft_forum(conn, user, account_id, candidate, brief, analysis, lang):
    drafts = _forum_draft_texts(candidate, brief, analysis, lang)
    tokens = []
    for d in drafts:
        payload = _base_payload(account_id, candidate, brief, analysis)
        payload.update({"reply_to_post_id": d.get("reply_to_post_id"),
                        "subject": d["subject"],
                        "message": d["body"],
                        "draft_text": d["body"],
                        "reply_label": d.get("label") or "",
                        "reply_count": len(drafts),
                        "author": brief.get("author") or ""})
        if not payload["reply_to_post_id"]:
            raise ValueError("no post in this discussion can be replied to")
        summary = ("Forum reply draft (BLC)%s: %s — approve to post it, "
                   "or edit first."
                   % ((" — " + d["label"]) if d.get("label") else "",
                      d["subject"][:100]))
        tokens.append(_create_preview(conn, user["id"], "blc_forum_reply",
                                      summary, payload,
                                      ttl_hours=DRAFT_TTL_HOURS))
    conn.commit()
    return tokens[0], {"subject": drafts[0]["subject"],
                       "draft_text": drafts[0]["body"],
                       "drafts": [{"label": d.get("label") or "",
                                   "draft_text": d["body"]}
                                  for d in drafts],
                       "preview_tokens": tokens,
                       "reply_count": len(drafts)}


def _draft_document_preview(conn, user, account_id, candidate, brief,
                            analysis, preview_kind):
    files = _build_draft_files(analysis["type"], analysis,
                               brief.get("description") or "")
    payload = _base_payload(account_id, candidate, brief, analysis)
    payload.update(files)
    label = _TYPE_LABEL.get(analysis["type"], analysis["type"])
    summary = ("%s draft ready (BLC): %s — review it, download "
               "Word/PDF and submit on BLC yourself."
               % (label.capitalize(), analysis["topic"]))
    token = _create_preview(conn, user["id"], preview_kind, summary,
                            payload, ttl_hours=DRAFT_TTL_HOURS)
    conn.commit()
    return token, {"docx_url": files.get("docx_url"),
                   "pdf_url": files.get("pdf_url"),
                   "docx_name": files.get("docx_name"),
                   "pdf_name": files.get("pdf_name"),
                   "outline": files.get("outline")}


def _dhaka_today():
    return (datetime.now(_timezone.utc) + timedelta(hours=6)).date()


def _is_future_due(due_at):
    if not due_at:
        return False
    try:
        return datetime.strptime(due_at[:10], "%Y-%m-%d").date() \
            >= _dhaka_today()
    except ValueError:
        return False


def _poll_account_impl(conn, user, account_id, detect_existing=False,
                       max_drafts=None):
    """Fetch one BLC account now + auto-detect new teacher items.

    READ-ONLY towards BLC — nothing is ever posted/submitted here.
    Returns the legacy sync counts plus new_items / analyses /
    drafts (lists) and counts {new_items, analyses, drafts,
    notifications, baseline, deferred, by_type}."""
    ensure_tables(conn)
    _register_preview_executors()
    row = _get_account(conn, user["id"], account_id)
    if row is None:
        raise ValueError("account not found")
    account = dict(row)
    lang = user.get("lang") or "bn"
    if max_drafts is None:
        max_drafts = MAX_NEW_DRAFTS_PER_SYNC
    max_drafts = min(25, max(1, int(max_drafts)))
    password = _decrypt_account_password(conn, account_id)
    try:
        opener, _jar = _open_session(account, password, lang)
        _final, my_html = _fetch(opener, BASE_URL + "/my/")
        courses = parse_courses(my_html)
        _final, up_html = _fetch(
            opener, BASE_URL + "/calendar/view.php?view=upcoming")
        upcoming = parse_upcoming(up_html)
        notices = parse_notices(my_html)
    except ValueError:
        raise
    except Exception as e:
        err_text = "BLC could not be reached. (%s)" % str(e)[:120]
        conn.execute("UPDATE blc_accounts SET last_error=? WHERE id=?",
                     (err_text, account_id))
        conn.commit()
        raise ValueError(err_text)
    user_id = user["id"]
    now = _now()
    errors = []
    for c in courses:
        conn.execute(
            "INSERT INTO blc_courses (user_id, account_id, course_id, "
            "fullname, url, updated_at) VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(user_id, account_id, course_id) DO UPDATE SET "
            "fullname=excluded.fullname, url=excluded.url, "
            "updated_at=excluded.updated_at",
            (user_id, account_id, c["course_id"], c["fullname"],
             c["url"], now))
    conn.commit()
    course_names = {c["course_id"]: c["fullname"] for c in courses}
    # Course pages: forums + activities in ONE read per course.
    forums_found = []          # {course_id, cmid, name, url}
    candidates = {}            # item_key -> candidate (merged sources)

    def add_candidate(cand):
        cand["item_key"] = _item_key(cand)
        if cand.get("discussion_id"):
            # Same discussion via dashboard notice AND forum list:
            # one candidate, forum state (replies/last_post) wins.
            for old_key, old in list(candidates.items()):
                if old.get("discussion_id") == cand["discussion_id"]:
                    for field in ("course_id", "course_name", "author",
                                  "title", "url", "posted_at"):
                        if not cand.get(field) and old.get(field):
                            cand[field] = old[field]
                    if old.get("replies") is not None and (
                            cand.get("replies") is None or
                            old["replies"] > cand["replies"]):
                        cand["replies"] = old["replies"]
                        cand["last_post"] = old.get("last_post")
                    del candidates[old_key]
                    cand["item_key"] = _item_key(cand)
                    break
        existing = candidates.get(cand["item_key"])
        if existing is None:
            candidates[cand["item_key"]] = cand
            return cand
        for field in ("course_id", "course_name", "due_at", "author",
                      "title", "url", "posted_at", "last_post"):
            if not existing.get(field) and cand.get(field):
                existing[field] = cand[field]
        return existing

    for c in courses:
        try:
            _f, course_html = _fetch(
                opener, BASE_URL + "/course/view.php?id=%d"
                % c["course_id"])
        except Exception as e:
            errors.append("course %s could not be read (%s)"
                          % (c["course_id"], str(e)[:80]))
            continue
        for f in parse_forums(course_html, c["course_id"]):
            conn.execute(
                "INSERT INTO blc_forums (user_id, account_id, course_id, "
                "cmid, name, url) VALUES (?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(user_id, account_id, course_id, cmid) "
                "DO UPDATE SET name=excluded.name, url=excluded.url",
                (user_id, account_id, c["course_id"], f["cmid"],
                 f["name"], f["url"]))
            forums_found.append({"course_id": c["course_id"],
                                 "cmid": f["cmid"], "name": f["name"],
                                 "url": f["url"]})
        for act in parse_course_activities(course_html, c["course_id"]):
            add_candidate({"module": act["module"], "cmid": act["cmid"],
                           "title": act["title"], "url": act["url"],
                           "course_id": c["course_id"],
                           "course_name": c["fullname"],
                           "due_at": None, "source": "course"})
    conn.commit()
    # Calendar deadlines (also candidates; merged by module:cmid).
    new_deadlines = 0
    for ev in upcoming:
        cur = conn.execute(
            "INSERT OR IGNORE INTO blc_deadlines (user_id, account_id, "
            "course_id, title, due_at, cmid, url, source) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (user_id, account_id, None, ev["title"], ev["due_at"],
             ev["cmid"], ev["url"], ev["module"]))
        if cur.rowcount == 1 and ev["due_at"]:
            new_deadlines += 1
        add_candidate({"module": ev["module"], "cmid": ev["cmid"],
                       "title": _clean_activity_name(ev["title"],
                                                     ev["module"]),
                       "url": ev["url"], "course_id": None,
                       "course_name": "", "due_at": ev["due_at"],
                       "source": "calendar"})
    # Notices: discussion links merge with forum candidates by
    # discussion id; plain notices are their own (notify-only) items.
    for n in notices:
        conn.execute(
            "INSERT OR IGNORE INTO blc_notices (user_id, account_id, "
            "course_id, title, body, posted_at, url) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user_id, account_id, None, n["title"], "", n["posted_at"],
             n["url"]))
        dm = re.search(r"/mod/forum/discuss\.php\?d=(\d+)", n["url"])
        if dm:
            add_candidate({"module": "forum_discussion",
                           "discussion_id": int(dm.group(1)),
                           "title": n["title"], "url": n["url"],
                           "course_id": None, "course_name": "",
                           "due_at": None, "author": "",
                           "posted_at": n["posted_at"],
                           "replies": None, "last_post": n["posted_at"],
                           "source": "notice"})
        else:
            add_candidate({"module": "notice", "title": n["title"],
                           "url": n["url"], "course_id": None,
                           "course_name": "", "due_at": None,
                           "posted_at": n["posted_at"],
                           "source": "notice"})
    conn.commit()
    # Forum discussions (new posts / new replies).
    forums_checked = 0
    forums_skipped = 0
    for f in forums_found:
        if forums_checked >= MAX_FORUMS_PER_SYNC:
            forums_skipped += 1
            continue
        forums_checked += 1
        try:
            _ff, forum_html = _fetch(
                opener, BASE_URL + "/mod/forum/view.php?id=%d" % f["cmid"])
            forum = parse_forum(forum_html, f["cmid"])
        except Exception as e:
            errors.append("forum %s could not be read (%s)"
                          % (f["cmid"], str(e)[:80]))
            continue
        discussions = sorted(
            forum["discussions"],
            key=lambda d: d.get("last_post") or "", reverse=True)
        for d in discussions[:MAX_DISCUSSIONS_PER_FORUM]:
            add_candidate({
                "module": "forum_discussion", "discussion_id": d["id"],
                "forum_cmid": f["cmid"], "title": d["subject"],
                "url": d["url"], "course_id": f["course_id"],
                "course_name": course_names.get(f["course_id"], ""),
                "due_at": None, "author": d["author"],
                "replies": d["replies"], "last_post": d["last_post"],
                "posted_at": d["last_post"], "source": "forum"})
    # Backfill deadline course_id from merged candidates.
    for cand in candidates.values():
        if cand.get("cmid") and cand.get("course_id"):
            conn.execute(
                "UPDATE blc_deadlines SET course_id=? WHERE user_id=? "
                "AND account_id=? AND cmid=? AND course_id IS NULL",
                (cand["course_id"], user_id, account_id, cand["cmid"]))
    conn.commit()
    # ---- exactly-once detection ------------------------------------
    seen_rows = conn.execute(
        "SELECT item_key, discussion_id, replies, last_post, status FROM "
        "blc_seen_items WHERE user_id=? AND account_id=?",
        (user_id, account_id)).fetchall()
    seen_keys = set(r["item_key"] for r in seen_rows)
    seen_status = {r["item_key"]: r["status"] for r in seen_rows}
    seen_disc = {}
    for r in seen_rows:
        if r["discussion_id"]:
            cur = seen_disc.get(r["discussion_id"])
            if cur is None or (r["replies"] is not None and
                               (cur[0] is None or r["replies"] > cur[0])):
                seen_disc[r["discussion_id"]] = (r["replies"],
                                                r["last_post"])
    baseline_sync = (len(seen_keys) == 0 and not detect_existing)
    # Priority: soonest future deadline first, then forum posts,
    # then the rest — so the per-sync cap drafts what matters most.
    def priority(cand):
        due = cand.get("due_at") or ""
        return (0 if due else 1, due,
                0 if cand.get("discussion_id") else 1,
                cand.get("title") or "")
    ordered = sorted(candidates.values(), key=priority)
    new_items, analyses, drafts = [], [], []
    baseline_count = deferred = notifications = 0
    by_type = {}
    processed = 0
    for cand in ordered:
        key = cand["item_key"]
        if key in seen_keys and detect_existing and \
                seen_status.get(key) == "baseline":
            # Explicit "detect existing": a baselined item becomes a
            # first-detection now (its seen row is replaced by the
            # processing pipeline, still exactly once from here).
            conn.execute(
                "DELETE FROM blc_seen_items WHERE user_id=? AND "
                "account_id=? AND item_key=?",
                (user_id, account_id, key))
            conn.commit()
            seen_keys.discard(key)
            if cand.get("discussion_id"):
                seen_disc.pop(cand["discussion_id"], None)
        elif key in seen_keys:
            conn.execute(
                "UPDATE blc_seen_items SET last_seen_at=?, "
                "due_at=COALESCE(?, due_at) WHERE user_id=? AND "
                "account_id=? AND item_key=?",
                (now, cand.get("due_at"), user_id, account_id, key))
            continue
        if cand.get("discussion_id") and \
                cand["discussion_id"] in seen_disc:
            seen_replies, _seen_last = seen_disc[cand["discussion_id"]]
            cand_replies = cand.get("replies")
            # A genuinely new reply: reply count grew past a KNOWN
            # state (0 is known — a discussion first seen with no
            # replies). Notice-first sightings store replies=NULL
            # (unknown), so the first forum-state sighting only
            # updates the stored state — never a duplicate draft.
            if not (seen_replies is not None
                    and cand_replies is not None
                    and cand_replies > seen_replies):
                conn.execute(
                    "UPDATE blc_seen_items SET last_seen_at=?, "
                    "replies=MAX(COALESCE(replies,0), ?), "
                    "last_post=COALESCE(?, last_post) WHERE user_id=? "
                    "AND account_id=? AND discussion_id=?",
                    (now, cand_replies or 0, cand.get("last_post"),
                     user_id, account_id, cand["discussion_id"]))
                continue
        item_type = classify_item(cand.get("module"), cand.get("title"))
        actionable = _is_future_due(cand.get("due_at"))
        if baseline_sync and not actionable:
            conn.execute(
                "INSERT OR IGNORE INTO blc_seen_items (user_id, "
                "account_id, item_key, type, module, course_id, "
                "course_name, title, cmid, discussion_id, url, due_at, "
                "status, first_seen_at, last_seen_at) VALUES (?, ?, ?, "
                "?, ?, ?, ?, ?, ?, ?, ?, ?, 'baseline', ?, ?)",
                (user_id, account_id, key,
                 "notice" if cand.get("module") == "notice" else item_type,
                 cand.get("module"), cand.get("course_id"),
                 cand.get("course_name") or "", cand.get("title") or "",
                 cand.get("cmid"), cand.get("discussion_id"),
                 cand.get("url") or "", cand.get("due_at"), now, now))
            baseline_count += 1
            continue
        if processed >= max_drafts:
            # Leave unseen: a later sync picks it up (still exactly
            # once, just not all in one flood).
            deferred += 1
            continue
        processed += 1
        if cand.get("module") == "notice":
            cand_type = "notice"
            analysis = analyse_brief("notice", cand.get("course_name"),
                                     cand.get("title"), "", None)
            conn.execute(
                "INSERT INTO blc_seen_items (user_id, account_id, "
                "item_key, type, module, course_id, course_name, title, "
                "cmid, discussion_id, url, due_at, status, "
                "first_seen_at, last_seen_at, analysis_json) VALUES "
                "(?, ?, ?, 'notice', ?, ?, ?, ?, NULL, NULL, ?, NULL, "
                "'detected', ?, ?, ?)",
                (user_id, account_id, key, cand.get("module"),
                 cand.get("course_id"), cand.get("course_name") or "",
                 cand.get("title") or "", cand.get("url") or "", now,
                 now, json.dumps(analysis, ensure_ascii=False)))
            conn.commit()
            nid = None
            try:
                nid = _notify_new_item(conn, user_id, "notice", cand,
                                       analysis, None)
                notifications += 1
            except Exception:
                pass
            conn.execute(
                "UPDATE blc_seen_items SET status='notified', "
                "notification_id=? WHERE user_id=? AND account_id=? "
                "AND item_key=?", (nid, user_id, account_id, key))
            conn.commit()
            item = {"item_key": key, "type": "notice",
                    "title": cand.get("title") or "",
                    "course": cand.get("course_name") or "",
                    "url": cand.get("url") or "", "deadline": None,
                    "analysis": analysis, "preview_kind": None,
                    "preview_token": None, "notification_id": nid,
                    "draft": None, "error": None, "status": "notified"}
        else:
            try:
                item = _process_new_item(conn, user, account_id, opener,
                                         cand, lang)
            except sqlite3.IntegrityError:
                # Polling + manual sync raced: the other run claimed
                # this item first (exactly-once holds) — skip it.
                conn.rollback()
                continue
            if item.get("notification_id"):
                notifications += 1
        if item.get("status") == "own_post":
            continue
        new_items.append(item)
        if item.get("analysis"):
            analyses.append(item["analysis"])
        if item.get("preview_token"):
            drafts.append({"type": item["type"],
                           "preview_kind": item["preview_kind"],
                           "token": item["preview_token"],
                           "title": item["title"],
                           "deadline": item["deadline"],
                           "draft": item.get("draft")})
        by_type[item["type"]] = by_type.get(item["type"], 0) + 1
    conn.commit()
    conn.execute("UPDATE blc_accounts SET last_sync_at=?, last_error=NULL "
                 "WHERE id=?", (now, account_id))
    db.audit(conn, user_id, "blc_sync",
             "account=%s courses=%d deadlines=%d notices=%d forums=%d "
             "new_deadlines=%d new_items=%d drafts=%d baseline=%d "
             "deferred=%d"
             % (account["username"], len(courses), len(upcoming),
                len(notices), len(forums_found), new_deadlines,
                len(new_items), len(drafts), baseline_count, deferred))
    conn.commit()
    return {"synced": len(courses) + len(upcoming) + len(notices),
            "courses": len(courses), "deadlines": len(upcoming),
            "notices": len(notices), "forums": len(forums_found),
            "forums_checked": forums_checked,
            "forums_skipped": forums_skipped,
            "new_deadlines": new_deadlines,
            "course_names": course_names,
            "baseline_sync": baseline_sync,
            "new_items": new_items,
            "analyses": analyses,
            "drafts": drafts,
            "counts": {"new_items": len(new_items),
                       "analyses": len(analyses),
                       "drafts": len(drafts),
                       "notifications": notifications,
                       "baseline": baseline_count,
                       "deferred": deferred,
                       "by_type": by_type},
            "errors": errors}


# ---- upcoming aggregation + draft queue --------------------------------

def _days_left(due_at):
    if not due_at:
        return None
    try:
        return (datetime.strptime(due_at[:10], "%Y-%m-%d").date()
                - _dhaka_today()).days
    except ValueError:
        return None


def upcoming_summary(conn, user, account_id=None, days=30):
    """GET /api/blc/upcoming: deadlines, exams, presentations,
    assignments, text tasks, notices and forum activity in detail,
    plus a plain-text briefing. Reads only the local cache (sync
    first for fresh data); never invents a date or course."""
    ensure_tables(conn)
    days = min(180, max(1, int(days or 30)))
    accounts = list_accounts(conn, user)
    if account_id:
        accounts = [a for a in accounts if a["id"] == account_id]
        if not accounts:
            raise ValueError("account not found")
    account_ids = [a["id"] for a in accounts]
    if not account_ids:
        return {"generated_at": _now(), "accounts": [],
                "summary": {"deadlines": 0, "exams": 0, "notices": 0,
                            "forums": 0, "pending_drafts": 0},
                "deadlines": [], "exams": [], "assignments": [],
                "presentations": [], "text_tasks": [], "notices": [],
                "forums": [], "recent_items": [],
                "briefing_text": "No BLC account is connected yet. "
                                 "Connect BLC to see deadlines here."}
    marks = ",".join("?" * len(account_ids))
    seen = {}
    for r in conn.execute(
            "SELECT * FROM blc_seen_items WHERE user_id=? AND "
            "account_id IN (%s)" % marks,
            [user["id"]] + account_ids).fetchall():
        d = dict(r)
        try:
            d["analysis"] = json.loads(d.pop("analysis_json") or "null")
        except ValueError:
            d["analysis"] = None
        seen[d["item_key"]] = d
        if d.get("cmid"):
            seen.setdefault("%s:%d" % (d.get("module") or "", d["cmid"]), d)
    deadlines = []
    for r in conn.execute(
            "SELECT d.*, c.fullname AS course_name FROM blc_deadlines d "
            "LEFT JOIN blc_courses c ON c.account_id=d.account_id AND "
            "c.course_id=d.course_id WHERE d.user_id=? AND "
            "d.account_id IN (%s) ORDER BY d.due_at IS NULL, d.due_at"
            % marks, [user["id"]] + account_ids).fetchall():
        d = dict(r)
        item = seen.get("%s:%d" % (d.get("source") or "", d.get("cmid") or 0))
        item_type = (item or {}).get("type") or classify_item(
            d.get("source"), d.get("title"))
        dl = _days_left(d.get("due_at"))
        if dl is not None and (dl > days or dl < -7):
            continue
        deadlines.append({
            "type": item_type, "title": d.get("title"),
            "course": (item or {}).get("course_name")
                      or d.get("course_name") or "",
            "course_id": d.get("course_id"), "cmid": d.get("cmid"),
            "module": d.get("source"), "due_at": d.get("due_at"),
            "days_left": dl, "overdue": bool(dl is not None and dl < 0),
            "url": d.get("url"),
            "analysis": (item or {}).get("analysis"),
            "preview_kind": (item or {}).get("preview_kind"),
            "preview_token": (item or {}).get("preview_token"),
            "status": (item or {}).get("status")})
    # Seen items with a deadline that never reached the calendar
    # (e.g. text task found on the course page) join the list too.
    known_cmids = set((d["module"], d["cmid"]) for d in deadlines)
    for item in seen.values():
        if not item.get("due_at") or item.get("type") in (
                "forum_post", "notice", "material"):
            continue
        if (item.get("module"), item.get("cmid")) in known_cmids:
            continue
        dl = _days_left(item["due_at"])
        if dl is not None and (dl > days or dl < -7):
            continue
        deadlines.append({
            "type": item["type"], "title": item.get("title"),
            "course": item.get("course_name") or "",
            "course_id": item.get("course_id"),
            "cmid": item.get("cmid"), "module": item.get("module"),
            "due_at": item["due_at"], "days_left": dl,
            "overdue": bool(dl is not None and dl < 0),
            "url": item.get("url"), "analysis": item.get("analysis"),
            "preview_kind": item.get("preview_kind"),
            "preview_token": item.get("preview_token"),
            "status": item.get("status")})
    deadlines.sort(key=lambda d: (d["due_at"] is None, d["due_at"] or ""))
    notices = [dict(r) for r in conn.execute(
        "SELECT n.title, n.body, n.posted_at, n.url, "
        "c.fullname AS course_name FROM blc_notices n LEFT JOIN "
        "blc_courses c ON c.account_id=n.account_id AND "
        "c.course_id=n.course_id WHERE n.user_id=? AND "
        "n.account_id IN (%s) ORDER BY n.posted_at DESC, n.id DESC "
        "LIMIT 20" % marks, [user["id"]] + account_ids).fetchall()]
    forums = []
    for r in conn.execute(
            "SELECT f.cmid, f.name, f.url, f.course_id, "
            "c.fullname AS course_name FROM blc_forums f LEFT JOIN "
            "blc_courses c ON c.account_id=f.account_id AND "
            "c.course_id=f.course_id WHERE f.user_id=? AND "
            "f.account_id IN (%s) ORDER BY c.fullname, f.name" % marks,
            [user["id"]] + account_ids).fetchall():
        forums.append(dict(r))
    recent_items = []
    for item in sorted(seen.values(),
                       key=lambda i: i.get("first_seen_at") or "",
                       reverse=True)[:30]:
        recent_items.append({
            "item_key": item["item_key"], "type": item.get("type"),
            "title": item.get("title"),
            "course": item.get("course_name") or "",
            "deadline": item.get("due_at"), "url": item.get("url"),
            "status": item.get("status"),
            "first_seen_at": item.get("first_seen_at"),
            "preview_kind": item.get("preview_kind"),
            "preview_token": item.get("preview_token"),
            "analysis": item.get("analysis")})
    pending = conn.execute(
        "SELECT COUNT(*) AS c FROM ai_previews WHERE user_id=? AND "
        "kind LIKE 'blc_%' AND status='pending'",
        (user["id"],)).fetchone()["c"]
    exams = [d for d in deadlines if d["type"] == "assessment"]

    def by_type(t):
        out = [d for d in deadlines if d["type"] == t]
        known = set((d["module"], d["cmid"]) for d in out)
        for item in seen.values():
            if item.get("type") != t or item.get("due_at"):
                continue
            if (item.get("module"), item.get("cmid")) in known:
                continue
            out.append({
                "type": t, "title": item.get("title"),
                "course": item.get("course_name") or "",
                "course_id": item.get("course_id"),
                "cmid": item.get("cmid"), "module": item.get("module"),
                "due_at": None, "days_left": None, "overdue": False,
                "url": item.get("url"), "analysis": item.get("analysis"),
                "preview_kind": item.get("preview_kind"),
                "preview_token": item.get("preview_token"),
                "status": item.get("status")})
        return out
    lines = ["BLC briefing (%s)" % _now()]
    if deadlines:
        lines.append("Upcoming deadlines:")
        for d in deadlines[:15]:
            when = d["due_at"] or "date not given on BLC"
            left = ""
            if d["days_left"] is not None:
                left = (" (overdue by %d day(s))" % -d["days_left"]
                        if d["days_left"] < 0 else
                        " (%d day(s) left)" % d["days_left"])
            lines.append("- [%s] %s%s — due %s%s" % (
                d["type"], d["title"],
                (" (" + d["course"] + ")") if d["course"] else "",
                when, left))
            analysis = d.get("analysis") or {}
            if analysis.get("asks"):
                lines.append("  Asked: " + "; ".join(analysis["asks"][:2]))
    else:
        lines.append("No upcoming deadlines in the next %d days." % days)
    if notices:
        lines.append("Latest notices:")
        for n in notices[:5]:
            lines.append("- %s%s" % (
                n["title"],
                (" (" + n["posted_at"] + ")") if n.get("posted_at") else ""))
    forum_items = [i for i in recent_items if i["type"] == "forum_post"]
    if forum_items:
        lines.append("Recent forum posts:")
        for i in forum_items[:5]:
            lines.append("- %s%s" % (
                i["title"],
                (" (" + i["course"] + ")") if i["course"] else ""))
    if pending:
        lines.append("%d BLC draft(s) are waiting in your approval queue."
                     % pending)
    return {"generated_at": _now(), "accounts": accounts,
            "days": days,
            "summary": {"deadlines": len(deadlines),
                        "exams": len(exams),
                        "assignments": len(by_type("assignment")),
                        "presentations": len(by_type("presentation")),
                        "text_tasks": len(by_type("text_task")),
                        "notices": len(notices),
                        "forums": len(forums),
                        "pending_drafts": pending},
            "deadlines": deadlines, "exams": exams,
            "assignments": by_type("assignment"),
            "presentations": by_type("presentation"),
            "text_tasks": by_type("text_task"),
            "notices": notices, "forums": forums,
            "recent_items": recent_items,
            "briefing_text": "\n".join(lines)}


def list_blc_drafts(conn, user):
    """Pending BLC approval-queue drafts with parsed payloads."""
    ensure_tables(conn)
    rows = conn.execute(
        "SELECT token, kind, summary, payload, status, expires_at, "
        "created_at FROM ai_previews WHERE user_id=? AND kind LIKE "
        "'blc_%' AND status='pending' ORDER BY id DESC LIMIT 50",
        (user["id"],)).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        try:
            d["payload"] = json.loads(d["payload"] or "{}")
        except ValueError:
            d["payload"] = {}
        out.append(d)
    return out


# ---------------------------------------------------------------- approved reply

def execute_forum_reply_preview(conn, user, payload):
    """Run an approved blc_forum_reply preview. Called ONLY from
    server._execute_preview after the user approved the exact draft.
    Re-logs in with the stored credentials and POSTs the reply to
    BLC. Returns {posted: True, discussion_id}. Raises ValueError on
    any failure — success is never claimed without the post going
    through (the reply is verified by re-reading the discussion)."""
    account_id = payload.get("account_id")
    discussion_id = payload.get("discussion_id")
    reply_to = payload.get("reply_to_post_id")
    subject = (payload.get("subject") or "").strip()
    message = (payload.get("message") or "").strip()
    if not account_id or not discussion_id:
        raise ValueError("forum reply preview is missing its account or discussion")
    if not reply_to:
        raise ValueError("forum reply preview is missing the post to reply to")
    if not subject or not message:
        raise ValueError("forum reply subject and message are required")
    if len(subject) > 500 or len(message) > 8000:
        raise ValueError("forum reply is too long")
    row = _get_account(conn, user["id"], account_id)
    if row is None:
        raise ValueError("BLC account not found — reconnect it first")
    lang = user.get("lang") or "bn"
    password = _decrypt_account_password(conn, account_id)
    opener, _jar = _open_session(dict(row), password, lang)
    _final, html = _fetch(
        opener, BASE_URL + "/mod/forum/discuss.php?d=%d" % discussion_id)
    disc = parse_discussion(html, discussion_id)
    if not disc["sesskey"]:
        raise ValueError("BLC did not give a session key — the reply could not be posted")
    if not any(p["id"] == reply_to for p in disc["posts"]):
        raise ValueError("the post to reply to is no longer on BLC")
    post_data = {
        "sesskey": disc["sesskey"],
        "reply": str(reply_to),
        "subject": subject,
        "message[text]": message,
        "message[format]": "1",
        "message": message,
        "messageformat": "1",
        "submitbutton": "Post to forum",
    }
    final_url, _body = _fetch(
        opener, BASE_URL + "/mod/forum/post.php", data=post_data)
    # Verify: re-read the discussion and look for our message text.
    _final2, html2 = _fetch(
        opener, BASE_URL + "/mod/forum/discuss.php?d=%d" % discussion_id)
    disc2 = parse_discussion(html2, discussion_id)
    needle = re.sub(r"\s+", " ", message)[:60]
    posted = any(needle in re.sub(r"\s+", " ", p["message"])
                 for p in disc2["posts"])
    if not posted and "discuss.php" not in final_url:
        raise ValueError("BLC did not accept the reply — it was not posted")
    if not posted:
        # The redirect landed on the discussion but our text is not
        # there yet: treat as not posted rather than claiming success.
        raise ValueError("BLC did not accept the reply — it was not posted")
    db.audit(conn, user["id"], "blc_forum_reply",
             "discussion=%s reply_to=%s" % (discussion_id, reply_to))
    return {"posted": True, "discussion_id": discussion_id}


# ---------------------------------------------------------------- HTTP dispatch

def dispatch(handler, method, path, user, query):
    """Route /api/blc/* — called from server._route with the request
    handler (for _json_body). Returns (status, payload) like ok()/err()."""
    conn = db.get_conn()
    try:
        ensure_tables(conn)
        _register_preview_executors()
        body = {}
        if method in ("POST", "PUT", "DELETE"):
            try:
                body = handler._json_body() or {}
            except Exception as e:
                return _err(str(e)[:200], 400)
        lang = user.get("lang") or "bn"

        if path == "/api/blc/connect" and method == "POST":
            try:
                account = connect_account(conn, user, body)
            except ValueError as e:
                return _err(str(e), 400)
            return _ok({"account": account})

        if path == "/api/blc/accounts" and method == "GET":
            return _ok({"accounts": list_accounts(conn, user),
                        "base_url": BASE_URL})

        if path == "/api/blc/disconnect" and method == "POST":
            try:
                return _ok(disconnect_account(
                    conn, user, _get_int(body, "account_id")))
            except ValueError as e:
                return _err(str(e), 404)

        if path == "/api/blc/sync" and method == "POST":
            try:
                return _ok(poll_account(
                    conn, user, _get_int(body, "account_id"),
                    detect_existing=bool(body.get("detect_existing")),
                    max_drafts=_get_int(body, "max_drafts")))
            except ValueError as e:
                return _err(str(e), 400)

        if path == "/api/blc/upcoming" and method == "GET":
            try:
                return _ok(upcoming_summary(
                    conn, user, _get_int(query, "account_id"),
                    _get_int(query, "days", 30)))
            except ValueError as e:
                return _err(str(e), 404)

        if path == "/api/blc/drafts" and method == "GET":
            return _ok({"drafts": list_blc_drafts(conn, user)})

        if path == "/api/blc/courses" and method == "GET":
            account_id = _get_int(query, "account_id")
            if not account_id:
                return _err("account_id is required", 400)
            row = _get_account(conn, user["id"], account_id)
            if row is None:
                return _err("account not found", 404)
            if not row["last_sync_at"]:
                try:
                    poll_account(conn, user, account_id)
                    row = _get_account(conn, user["id"], account_id)
                except ValueError as e:
                    return _err(str(e), 400)
            rows = conn.execute(
                "SELECT id, course_id, fullname, shortname, category, url "
                "FROM blc_courses WHERE user_id=? AND account_id=? "
                "ORDER BY fullname",
                (user["id"], account_id)).fetchall()
            courses_out = []
            for r in rows:
                d = dict(r)
                # Forum cmid(s) for this course, from the blc_forums
                # cache filled at sync time (never invented; a course
                # with no forum link on its page gets []). The
                # frontend's blcCourseForums() reads this array.
                frows = conn.execute(
                    "SELECT cmid, name, url FROM blc_forums "
                    "WHERE user_id=? AND account_id=? AND course_id=? "
                    "ORDER BY id",
                    (user["id"], account_id, d["course_id"])).fetchall()
                d["forums"] = [dict(f) for f in frows]
                courses_out.append(d)
            return _ok({"account": _account_public(row),
                        "courses": courses_out})

        if path == "/api/blc/deadlines" and method == "GET":
            account_id = _get_int(query, "account_id")
            if not account_id:
                return _err("account_id is required", 400)
            if _get_account(conn, user["id"], account_id) is None:
                return _err("account not found", 404)
            rows = conn.execute(
                "SELECT d.id, d.course_id, c.fullname AS course_name, "
                "d.title, d.due_at, d.cmid, d.url, d.source "
                "FROM blc_deadlines d LEFT JOIN blc_courses c "
                "ON c.account_id=d.account_id AND c.course_id=d.course_id "
                "WHERE d.user_id=? AND d.account_id=? "
                "ORDER BY d.due_at IS NULL, d.due_at, d.title",
                (user["id"], account_id)).fetchall()
            return _ok({"deadlines": [dict(r) for r in rows]})

        if path == "/api/blc/notices" and method == "GET":
            account_id = _get_int(query, "account_id")
            if not account_id:
                return _err("account_id is required", 400)
            if _get_account(conn, user["id"], account_id) is None:
                return _err("account not found", 404)
            rows = conn.execute(
                "SELECT n.id, n.title, n.body, n.posted_at, n.url, "
                "c.fullname AS course_name "
                "FROM blc_notices n LEFT JOIN blc_courses c "
                "ON c.account_id=n.account_id AND c.course_id=n.course_id "
                "WHERE n.user_id=? AND n.account_id=? "
                "ORDER BY n.posted_at DESC, n.id DESC LIMIT 50",
                (user["id"], account_id)).fetchall()
            return _ok({"notices": [dict(r) for r in rows]})

        if path == "/api/blc/assignment" and method == "GET":
            account_id = _get_int(query, "account_id")
            cmid = _get_int(query, "cmid")
            if not account_id or not cmid:
                return _err("account_id and cmid are required", 400)
            try:
                brief = _live_brief(conn, user, account_id, cmid, lang)
            except ValueError as e:
                return _err(str(e), 400)
            return _ok({"assignment": brief})

        if path == "/api/blc/make-assignment" and method == "POST":
            account_id = _get_int(body, "account_id")
            cmid = _get_int(body, "cmid")
            if not account_id or not cmid:
                return _err("account_id and cmid are required", 400)
            try:
                brief = _live_brief(conn, user, account_id, cmid, lang)
            except ValueError as e:
                return _err(str(e), 400)
            try:
                from modules import mod_teacher_assignment
                result = mod_teacher_assignment.make_assignment_from_blc(
                    conn, user, account_id, brief, lang)
            except ImportError:
                return _err("assignment builder is not available yet", 503)
            except ValueError as e:
                return _err(str(e)[:200], 400)
            except Exception:
                return _err("could not prepare the assignment", 500)
            conn.commit()
            return _ok({"ok": True, "token": result.get("token"),
                        "topic": result.get("topic")})

        if path == "/api/blc/forum" and method == "GET":
            account_id = _get_int(query, "account_id")
            cmid = _get_int(query, "cmid")
            if not account_id or not cmid:
                return _err("account_id and cmid are required", 400)
            try:
                forum = _live_forum(conn, user, account_id, cmid, lang)
            except ValueError as e:
                return _err(str(e), 400)
            return _ok({"forum": forum})

        if path == "/api/blc/forums" and method == "GET":
            # Forum list for one course (2026-12-08, frontend gap):
            # the courses payload carries no forum cmid, so the UI
            # asks here — course page -> real forum links only, never
            # invented ids. A course with no forum link returns an
            # empty list.
            account_id = _get_int(query, "account_id")
            course_id = _get_int(query, "course_id")
            if not account_id or not course_id:
                return _err("account_id and course_id are required", 400)
            try:
                forums = _live_forums(conn, user, account_id, course_id,
                                      lang)
            except ValueError as e:
                return _err(str(e), 400)
            return _ok(forums)

        if path == "/api/blc/discussion" and method == "GET":
            account_id = _get_int(query, "account_id")
            did = _get_int(query, "d")
            if not account_id or not did:
                return _err("account_id and d are required", 400)
            try:
                disc = _live_discussion(conn, user, account_id, did, lang)
            except ValueError as e:
                return _err(str(e), 400)
            disc.pop("sesskey", None)
            return _ok({"discussion": disc})

        if path == "/api/blc/draft-forum-reply" and method == "POST":
            account_id = _get_int(body, "account_id")
            discussion_id = _get_int(body, "discussion_id")
            reply_to = _get_int(body, "reply_to_post_id")
            if not account_id or not discussion_id:
                return _err("account_id and discussion_id are required", 400)
            try:
                disc = _live_discussion(conn, user, account_id,
                                        discussion_id, lang)
            except ValueError as e:
                return _err(str(e), 400)
            target = None
            if reply_to:
                target = next((p for p in disc["posts"]
                               if p["id"] == reply_to), None)
                if target is None:
                    return _err("post to reply to was not found", 404)
            if target is None:
                # Default: reply to the latest post in the discussion.
                target = disc["posts"][-1] if disc["posts"] else None
            if target is None or target["id"] is None:
                return _err("no post in this discussion can be replied to",
                            400)
            draft = _draft_forum_reply_text(disc, target, lang)
            payload = {"account_id": account_id,
                       "discussion_id": discussion_id,
                       "reply_to_post_id": target["id"],
                       "subject": draft["subject"],
                       "message": draft["body"],
                       "draft_text": draft["body"],
                       "type": "forum_post",
                       "analysis": analyse_brief(
                           "forum_post", "",
                           disc.get("subject") or "",
                           target.get("message") or "", None)}
            summary = ("ফোরামে উত্তর দেওয়া হবে: %s"
                       % draft["subject"][:100]) if lang == "bn" else \
                ("Reply to forum: %s" % draft["subject"][:100])
            token = _create_preview(conn, user["id"], "blc_forum_reply",
                                    summary, payload, ttl_hours=24)
            conn.commit()
            return _ok({"ok": True, "token": token, "draft": payload})

        return _err("not found", 404)
    except ValueError as e:
        return _err(str(e), 400)
    except sqlite3.Error as e:
        return _err("database error: %s" % e, 500)
    finally:
        conn.close()
