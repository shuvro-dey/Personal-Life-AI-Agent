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
    r"scorm|book|page|url|resource)/view\.php\?id=(\d+)")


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
    for table in ("blc_forums", "blc_forum_posts", "blc_notices",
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


def poll_account(conn, user, account_id):
    """Fetch one BLC account now: courses + upcoming deadlines +
    notices. READ-ONLY — nothing is ever posted. Returns
    {synced, courses, deadlines, notices, new_deadlines}."""
    ensure_tables(conn)
    row = _get_account(conn, user["id"], account_id)
    if row is None:
        raise ValueError("account not found")
    account = dict(row)
    lang = user.get("lang") or "bn"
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
    for c in courses:
        conn.execute(
            "INSERT INTO blc_courses (user_id, account_id, course_id, "
            "fullname, url, updated_at) VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(user_id, account_id, course_id) DO UPDATE SET "
            "fullname=excluded.fullname, url=excluded.url, "
            "updated_at=excluded.updated_at",
            (user_id, account_id, c["course_id"], c["fullname"],
             c["url"], now))
    # Forums per course (2026-12-08): one course-page read each,
    # cached in blc_forums so GET /api/blc/courses can carry the
    # forum cmid(s) without a live fetch per list render. A single
    # course page failing must never break the whole sync.
    forums_count = 0
    for c in courses:
        try:
            _f, course_html = _fetch(
                opener, BASE_URL + "/course/view.php?id=%d"
                % c["course_id"])
            for f in parse_forums(course_html, c["course_id"]):
                conn.execute(
                    "INSERT OR IGNORE INTO blc_forums (user_id, "
                    "account_id, course_id, cmid, name, url) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (user_id, account_id, c["course_id"], f["cmid"],
                     f["name"], f["url"]))
                forums_count += 1
        except Exception:
            continue
    course_names = {c["course_id"]: c["fullname"] for c in courses}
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
    for n in notices:
        conn.execute(
            "INSERT OR IGNORE INTO blc_notices (user_id, account_id, "
            "course_id, title, body, posted_at, url) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user_id, account_id, None, n["title"], "", n["posted_at"],
             n["url"]))
    conn.execute("UPDATE blc_accounts SET last_sync_at=?, last_error=NULL "
                 "WHERE id=?", (now, account_id))
    db.audit(conn, user_id, "blc_sync",
             "account=%s courses=%d deadlines=%d notices=%d forums=%d "
             "new_deadlines=%d"
             % (account["username"], len(courses), len(upcoming),
                len(notices), forums_count, new_deadlines))
    conn.commit()
    return {"synced": len(courses) + len(upcoming) + len(notices),
            "courses": len(courses), "deadlines": len(upcoming),
            "notices": len(notices), "forums": forums_count,
            "new_deadlines": new_deadlines,
            "course_names": course_names}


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
                return _ok(poll_account(conn, user,
                                        _get_int(body, "account_id")))
            except ValueError as e:
                return _err(str(e), 400)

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
                       "message": draft["body"]}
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
