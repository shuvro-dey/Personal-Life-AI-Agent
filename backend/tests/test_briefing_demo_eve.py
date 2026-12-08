"""DEMO-EVE Daily Briefing verification (2026-12-08).

100 varied seeded scenarios (BLC x email x deadline x weather x news
x BN/EN x name/offset variants, incl. absent BLC/email tables) +
route-level E2E refresh -> exactly one notification + deadline/exam
warning voice checks. Run: python3 tests/test_briefing_demo_eve.py
Uses only temp/in-memory DBs; never touches data/app.db.
"""
import json
import os
import re
import sqlite3
import sys
import tempfile
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import db  # noqa: E402
from modules import mod_zerotouch_daily as m  # noqa: E402

DAY = date(2026, 12, 8)
BN_RE = re.compile(r"[ঀ-৿]")

BASE_DDL = """
CREATE TABLE users(id INTEGER PRIMARY KEY,name TEXT,lang TEXT);
CREATE TABLE reminders(id INTEGER PRIMARY KEY,user_id INT,title TEXT,
  due_at TEXT,done INT DEFAULT 0);
CREATE TABLE stu_exams(id INTEGER PRIMARY KEY,user_id INT,title TEXT,
  exam_date TEXT);
CREATE TABLE notifications(id INTEGER PRIMARY KEY,user_id INT,kind TEXT,
  title TEXT,body TEXT,link TEXT,ref_token TEXT,ref_message_id INT,
  is_read INT DEFAULT 0,created_at TEXT DEFAULT (datetime('now')));
"""
BLC_DDL = """
CREATE TABLE blc_accounts(id INTEGER PRIMARY KEY,user_id INT,username TEXT);
CREATE TABLE blc_courses(id INTEGER PRIMARY KEY,user_id INT,account_id INT,
  course_id INT,fullname TEXT);
CREATE TABLE blc_deadlines(id INTEGER PRIMARY KEY,user_id INT,account_id INT,
  course_id INT,title TEXT,due_at TEXT,cmid INT,url TEXT,source TEXT);
CREATE TABLE blc_notices(id INTEGER PRIMARY KEY,user_id INT,account_id INT,
  course_id INT,title TEXT,body TEXT,posted_at TEXT,url TEXT);
CREATE TABLE blc_forums(id INTEGER PRIMARY KEY,user_id INT,account_id INT,
  course_id INT,cmid INT,name TEXT,url TEXT);
CREATE TABLE blc_forum_posts(id INTEGER PRIMARY KEY,user_id INT,
  account_id INT,discussion_id INT,forum_id INT,course_id INT,author TEXT,
  subject TEXT,message TEXT,posted_at TEXT,is_mine INT DEFAULT 0);
"""
EMAIL_DDL = """
CREATE TABLE email_accounts(id INTEGER PRIMARY KEY,user_id INT,email TEXT);
CREATE TABLE email_messages(id INTEGER PRIMARY KEY,user_id INT,
  account_id INT,sender TEXT,subject TEXT,snippet TEXT,body TEXT,
  received_at TEXT,triage TEXT,triage_reason TEXT,is_read INT DEFAULT 0);
CREATE TABLE ai_previews(id INTEGER PRIMARY KEY,token TEXT,user_id INT,
  kind TEXT,summary TEXT,payload TEXT,status TEXT,expires_at TEXT,
  created_at TEXT);
"""


def fresh(blc_tables=True, email_tables=True):
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(BASE_DDL)
    if blc_tables:
        conn.executescript(BLC_DDL)
    if email_tables:
        conn.executescript(EMAIL_DDL)
    return conn


def scenario(i):
    flags = {"blc": bool(i & 1), "email": bool(i & 2),
             "deadline": bool(i & 4), "weather": bool(i & 8),
             "news": bool(i & 16)}
    lang = "bn" if (i // 32) % 2 else "en"
    variant = i // 64  # 0: named user, due today; 1: {name}, offsets
    # absent-table flavour: when source off, drop its tables entirely
    conn = fresh(blc_tables=flags["blc"] or i % 3 == 0,
                 email_tables=flags["email"] or i % 3 == 1)
    name = "Shuvro Dey" if variant == 0 else ""
    user = {"id": 1, "name": name, "lang": lang}
    conn.execute("INSERT INTO users VALUES(1,?,?)", (name, lang))
    off = 0 if variant == 0 else 2
    if flags["blc"]:
        conn.execute("INSERT INTO blc_accounts VALUES(1,1,'shuvro')")
        conn.execute("INSERT INTO blc_courses VALUES(1,1,1,10,'AI Course')")
        conn.execute(
            "INSERT INTO blc_deadlines VALUES(1,1,1,10,?,?,5,'u','assign')",
            ("BLCAssign%d" % i, (DAY + timedelta(days=off)).isoformat()))
        conn.execute(
            "INSERT INTO blc_deadlines VALUES(2,1,1,10,?,?,6,'u','quiz')",
            ("BLCQuiz%d" % i, (DAY + timedelta(days=off + 1)).isoformat()))
        conn.execute(
            "INSERT INTO blc_notices VALUES(1,1,1,10,?,'b','2026-12-08','u')",
            ("BLCNotice%d" % i,))
        conn.execute("INSERT INTO blc_forums VALUES(1,1,1,10,7,'Ann','u')")
        conn.execute(
            "INSERT INTO blc_forum_posts VALUES(1,1,1,9,7,10,'Teacher',?,"
            "'msg','2026-12-08',0)", ("ForumPost%d" % i,))
    if flags["email"]:
        conn.execute("INSERT INTO email_accounts VALUES(1,1,'a@b.c')")
        conn.execute(
            "INSERT INTO email_messages VALUES(1,1,1,'t@x',?,'s',"
            "'submit soon','2026-12-08','assignment','r',0)",
            ("TeacherMail%d" % i,))
        conn.execute(
            "INSERT INTO ai_previews VALUES(1,'tok',1,'email_send',"
            "'Send it',?,'pending','2026-12-09','2026-12-08')",
            (json.dumps({"topic": "ApprovalTopic%d" % i,
                         "message_id": 1}),))
    if flags["deadline"]:
        conn.execute(
            "INSERT INTO reminders VALUES(1,1,?,?,0)",
            ("ReminderTask%d" % i, (DAY + timedelta(days=off)).isoformat()))
        conn.execute(
            "INSERT INTO stu_exams VALUES(1,1,?,?)",
            ("FinalExam%d" % i, (DAY + timedelta(days=off + 3)).isoformat()))
    conn.commit()
    weather_fn = (lambda: {"temp": 24, "code": 61}) if flags["weather"] \
        else (lambda: None)
    news_fn = (lambda url: [{"title": "Headline%d" % i,
                             "link": "http://h", "published": ""}]
               if "prothomalo" in url else []) if flags["news"] \
        else (lambda url: [])
    b = m.compose_briefing(conn, user, DAY.isoformat(),
                           weather_fn=weather_fn, news_fn=news_fn)
    # ---- assertions ----
    sec, summ = b["sections"], b["summary"]
    assert sec["blc"]["empty"] == (not flags["blc"]), i
    assert sec["email"]["empty"] == (not flags["email"]), i
    # deadline section also sees BLC deadlines via list_deadlines
    assert sec["deadlines"]["empty"] == (not (flags["deadline"]
                                              or flags["blc"])), i
    assert sec["weather"]["empty"] == (not flags["weather"]), i
    assert sec["news"]["empty"] == (not flags["news"]), i
    for k, v in sec.items():
        if v["empty"]:
            assert v["empty_text_en"] and v["empty_text_bn"], (i, k)
            assert k in b["empty_sections"], (i, k)
    assert summ["blc_upcoming"] == (2 if flags["blc"] else 0), i
    assert summ["blc_exams"] == (1 if flags["blc"] else 0), i
    assert summ["urgent_mails"] == (1 if flags["email"] else 0), i
    assert summ["pending_approvals"] == (1 if flags["email"] else 0), i
    assert summ["teacher_tasks"] == (1 if flags["email"] else 0), i
    assert summ["news"] == (1 if flags["news"] else 0), i
    assert summ["weather_available"] == flags["weather"], i
    who = "Shuvro" if variant == 0 else "{name}"
    assert who in b["voice_text_en"] and who in b["voice_text_bn"], i
    assert BN_RE.search(b["voice_text_bn"]), i
    assert not BN_RE.search(b["voice_text_en"]), i
    assert BN_RE.search(b["body_bn"]) and b["body_en"], i
    for title, on in (("BLCAssign%d" % i, flags["blc"]),
                      ("BLCNotice%d" % i, flags["blc"]),
                      ("TeacherMail%d" % i, flags["email"]),
                      ("ApprovalTopic%d" % i, flags["email"]),
                      ("Headline%d" % i, flags["news"])):
        assert (title in b["body_en"]) == on, (i, title)
        assert (title in b["body_bn"]) == on, (i, title)
    if flags["blc"]:
        assert sec["blc"]["exams"][0]["title"] == "BLCQuiz%d" % i
        assert sec["blc"]["forum_posts"][0]["subject"] == \
            "ForumPost%d" % i
        assert "BLCQuiz%d" % i in b["voice_text_en"] or \
            "BLCAssign%d" % i in b["voice_text_en"], i
    if flags["deadline"] and variant == 0:
        assert "ReminderTask%d" % i in b["body_en"], i
        # voice names the first due-today title (sorted by due,title)
        first_today = b["sections"]["deadlines"]["today"][0]["title"]
        assert first_today in b["voice_text_en"], i
    n = b["notification"]
    assert n["kind"] == "zt_briefing" and n["link"] == "#/v2/zerotouch"
    assert n["ref_token"] == "briefing:2026-12-08"
    assert n["voice_text_bn"] == b["voice_text_bn"]
    assert n["payload"]["summary"] == summ
    # legacy keys intact
    for k in ("date", "deadlines_today", "deadlines_soon",
              "urgent_mails", "weather", "news"):
        assert k in b, (i, k)
    conn.close()
    return flags, lang


def test_100_scenarios():
    combos = set()
    for i in range(100):
        flags, lang = scenario(i)
        combos.add((tuple(sorted(flags.items())), lang))
    print("scenarios: 100/100 PASS (%d distinct flag/lang combos)"
          % len(combos))


def creator(conn, uid, kind, title, body, link, ref_token=None,
            ref_message_id=None):
    cur = conn.execute(
        "INSERT INTO notifications(user_id,kind,title,body,link,"
        "ref_token,ref_message_id) VALUES(?,?,?,?,?,?,?)",
        (uid, kind, title, body, link, ref_token, ref_message_id))
    conn.commit()
    return cur.lastrowid


def test_deadline_warnings():
    conn = fresh()
    user = {"id": 1, "name": "Shuvro Dey", "lang": "en"}
    conn.execute("INSERT INTO users VALUES(1,'Shuvro Dey','en')")
    conn.execute("INSERT INTO blc_accounts VALUES(1,1,'s')")
    conn.execute("INSERT INTO blc_deadlines VALUES(1,1,1,10,"
                 "'Capstone Report','2026-12-08 22:00',5,'u','assign')")
    conn.execute("INSERT INTO stu_exams VALUES(1,1,'AI Final','2026-12-08')")
    conn.execute("INSERT INTO stu_exams VALUES(2,1,'SE Final','2026-12-11')")
    conn.execute("INSERT INTO reminders VALUES(1,1,'Call home',"
                 "'2026-12-08',0)")
    conn.execute("INSERT INTO reminders VALUES(2,1,'Submit form',"
                 "'2026-12-09',0)")
    conn.commit()
    fired = m.check_deadline_warnings(conn, user, creator,
                                      ref_date="2026-12-08")
    by_title = {f["title"]: f for f in fired}
    assert set(by_title) == {"Capstone Report", "AI Final", "SE Final",
                             "Submit form"}, by_title.keys()
    assert by_title["Capstone Report"]["window"] == "today"
    assert "assignment Capstone Report is due today" in \
        by_title["Capstone Report"]["voice_text_en"]
    assert "exam AI Final is today" in by_title["AI Final"]["voice_text_en"]
    assert BN_RE.search(by_title["AI Final"]["voice_text_bn"])
    assert by_title["SE Final"]["window"] == "3d"
    for f in fired:
        row = dict(conn.execute("SELECT * FROM notifications WHERE id=?",
                                (f["notification_id"],)).fetchone())
        assert row["voice_text_en"] == f["voice_text_en"]
        assert json.loads(row["payload"])["window"] == f["window"]
        assert row["link"] == "#/v2/zerotouch"
    assert m.check_deadline_warnings(conn, user, creator,
                                     ref_date="2026-12-08") == []
    print("deadline/exam warnings: %d fired, voice on row+fired, "
          "dedup PASS" % len(fired))


def test_refresh_e2e():
    """Route-level E2E on a temp DB file: refresh x3 (incl. after
    read) -> exactly one notification; delete -> still no second;
    scheduled run same day -> deduped."""
    tmp = tempfile.mkdtemp(prefix="briefing-e2e-")
    old_path, old_w, old_n = db.DB_PATH, m._get_weather, m._get_news
    db.DB_PATH = os.path.join(tmp, "app.db")
    try:
        conn = db.get_conn()
        conn.executescript(BASE_DDL + BLC_DDL + EMAIL_DDL)
        today = m.zt_common.dhaka_today_str()
        conn.execute("INSERT INTO users VALUES(1,'Shuvro Dey','bn')")
        conn.execute("INSERT INTO blc_accounts VALUES(1,1,'s')")
        conn.execute("INSERT INTO blc_deadlines VALUES(1,1,1,10,"
                     "'Demo Assignment',?,5,'u','assign')", (today,))
        conn.commit()
        conn.close()
        m._get_weather = lambda lang, weather_fn=None: {
            "temp": 25, "condition": "x", "code": 0}
        m._get_news = lambda news_fn=None: [
            {"title": "Demo Headline", "link": "http://h",
             "source": "Prothom Alo", "published": ""}]
        user = {"id": 1, "name": "Shuvro Dey", "lang": "bn"}
        s1, r1 = m.refresh_briefing(None, user, {}, {}, {})
        assert s1 == 200 and r1["notification_created"] is True, r1
        assert "Demo Assignment" in r1["notification"]["voice_text_bn"]
        assert r1["briefing"]["sections"]["blc"]["deadlines_upcoming"]
        s2, r2 = m.refresh_briefing(None, user, {}, {}, {})
        assert r2["notification_created"] is False
        assert r2["notification"]["id"] == r1["notification"]["id"]
        conn = db.get_conn()
        conn.execute("UPDATE notifications SET is_read=1")
        conn.commit()
        rows = conn.execute("SELECT * FROM notifications").fetchall()
        assert len(rows) == 1, len(rows)
        row = dict(rows[0])
        assert row["kind"] == "zt_briefing"
        assert row["link"] == "#/v2/zerotouch"
        assert "Demo Assignment" in row["body"]
        assert "Shuvro" in row["voice_text_bn"]
        assert json.loads(row["payload"])["type"] == "daily_briefing"
        conn.close()
        s3, r3 = m.refresh_briefing(None, user, {}, {}, {})
        assert r3["notification_created"] is False  # even after read
        conn = db.get_conn()
        assert conn.execute("SELECT COUNT(*) c FROM notifications"
                            ).fetchone()["c"] == 1
        sched = m.run_morning_briefing(conn, user, {})
        assert sched["notification_created"] is False, sched
        assert conn.execute("SELECT COUNT(*) c FROM notifications"
                            ).fetchone()["c"] == 1
        conn.execute("DELETE FROM notifications")
        conn.commit()
        conn.close()
        s4, r4 = m.refresh_briefing(None, user, {}, {}, {})
        assert r4["notification_created"] is False  # guard survives
        conn = db.get_conn()
        assert conn.execute("SELECT COUNT(*) c FROM notifications"
                            ).fetchone()["c"] == 0
        conn.close()
        s5, r5 = m.get_briefing(None, user, {}, {}, {})
        assert s5 == 200 and "sections" in r5["briefing"]
        print("refresh E2E: created once, deduped x3 + scheduled, "
              "guard survives read/delete PASS")
    finally:
        db.DB_PATH, m._get_weather, m._get_news = old_path, old_w, old_n


if __name__ == "__main__":
    test_100_scenarios()
    test_deadline_warnings()
    test_refresh_e2e()
    print("ALL BRIEFING DEMO-EVE TESTS PASS")
