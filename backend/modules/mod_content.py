"""Content & social media — post scheduler, story drafts, content ideas,
hashtag suggestions and analytics of the user's OWN posts.
Category 12, features 276, 277, 282, 283, 284, 290, 294, 295.

Local only: ideas/captions/hashtags are template-based from the user's own
topics. No trending data is fetched or invented. The scheduler NEVER posts
automatically — the user must press "Post now" (or approve an AI preview).
"""
import re
from datetime import datetime, timedelta

import db
from modules._common import (
    ok, err, clean_str, clean_int, clean_float, clean_date, clean_enum, page_params,
    own_row, audit_action, row_dicts,
)

META = {
    "slug": "content",
    "title_bn": "কনটেন্ট ও সোশ্যাল মিডিয়া",
    "title_en": "Content & Social Media",
    "group_bn": "সোশ্যাল মিডিয়া",
    "group_en": "Social Media",
    "icon": "✍",
    "features": [276, 277, 282, 283, 284, 290, 294, 295],
}

TABLES = [
    """CREATE TABLE IF NOT EXISTS content_scheduled_posts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        body TEXT NOT NULL,
        audience TEXT NOT NULL DEFAULT 'public',
        scheduled_for TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'scheduled',
        post_id INTEGER REFERENCES posts(id) ON DELETE SET NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS content_stories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        text TEXT NOT NULL,
        kind TEXT NOT NULL DEFAULT 'text',
        image_url TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS content_topics (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        topic TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS content_ideas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        topic TEXT NOT NULL,
        idea TEXT NOT NULL,
        kind TEXT NOT NULL DEFAULT 'post',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]

AUDIENCES = ("public", "friends", "only_me")
DT_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2}) (\d{2}):(\d{2})$")

# ---------------------------------------------------------------- curated
# Hashtags are a fixed, locally curated list per topic — NOT live trending
# data. The UI labels them "curated suggestions".
HASHTAGS = {
    "football": ["#Football", "#ফুটবল", "#Soccer", "#Goal", "#Messi", "#Ronaldo",
                 "#BangladeshFootball", "#FootballLover", "#MatchDay", "#FootballShorts"],
    "cricket": ["#Cricket", "#ক্রিকেট", "#BangladeshCricket", "#Tigers", "#CricketLover",
                "#BPL", "#MatchDay", "#CricketFans", "#Shakib", "#ক্রিকেটপ্রেমী"],
    "food": ["#Food", "#খাবার", "#BangladeshiFood", "#FoodLover", "#Recipe",
             "#Homemade", "#Foodie", "#রান্না", "#StreetFood", "#Yummy"],
    "travel": ["#Travel", "#ভ্রমণ", "#Bangladesh", "#Wanderlust", "#TravelDiaries",
               "#Nature", "#Adventure", "#Trip", "#Explore", "#ভ্রমণপ্রেমী"],
    "study": ["#Study", "#পড়াশোনা", "#StudentLife", "#ExamTips", "#Learning",
              "#Education", "#StudyMotivation", "#পরীক্ষা", "#Knowledge", "#StudyWithMe"],
    "family": ["#Family", "#পরিবার", "#FamilyLove", "#FamilyTime", "#Together",
               "#Love", "#পরিবারেরসাথে", "#HappyFamily", "#Memories", "#Home"],
    "music": ["#Music", "#গান", "#Song", "#MusicLover", "#Singer",
              "#BanglaSong", "#Melody", "#Playlist", "#Singing", "#গানেরআড্ডা"],
    "business": ["#Business", "#ব্যবসা", "#Entrepreneur", "#SmallBusiness", "#Startup",
                 "#OnlineBusiness", "#Shop", "#বাংলাদেশ", "#Marketing", "#Success"],
    "nature": ["#Nature", "#প্রকৃতি", "#Photography", "#Green", "#BeautifulBangladesh",
               "#Sunset", "#River", "#Village", "#NatureLover", "#Peace"],
    "general": ["#Bangladesh", "#বাংলা", "#DailyLife", "#Motivation", "#Life",
                "#GoodVibes", "#Happy", "#Inspiration", "#বাংলাদেশ", "#Today"],
}
TOPIC_KEYS = {
    "football": ("football", "ফুটবল", "soccer", "মেসি", "messi", "ronaldo"),
    "cricket": ("cricket", "ক্রিকেট", "bpl", "tiger"),
    "food": ("food", "খাবার", "recipe", "রান্না", "cooking"),
    "travel": ("travel", "ভ্রমণ", "tour", "trip"),
    "study": ("study", "পড়া", "exam", "পরীক্ষা", "student", "শিক্ষা"),
    "family": ("family", "পরিবার", "mother", "মা", "father", "বাবা"),
    "music": ("music", "গান", "song", "sing"),
    "business": ("business", "ব্যবসা", "shop", "দোকান", "sell"),
    "nature": ("nature", "প্রকৃতি", "photo", "ছবি", "village", "গ্রাম"),
}


def detect_topic(text):
    low = (text or "").lower()
    for key, words in TOPIC_KEYS.items():
        if any(w in low for w in words):
            return key
    return "general"


def _clean_dt(v, name="scheduled_for"):
    s = clean_str(v, 20, required=True, name=name)
    m = DT_RE.match(s)
    if not m:
        raise ValueError("scheduled_for must be YYYY-MM-DD HH:MM")
    try:
        dt = datetime.strptime(s, "%Y-%m-%d %H:%M")
    except ValueError:
        raise ValueError("scheduled_for is not a real date/time")
    if dt <= datetime.now():
        raise ValueError("scheduled_for must be in the future")
    return s


def _get_sched(conn, user_id, sid):
    try:
        sid = int(sid)
    except (TypeError, ValueError):
        raise ValueError("invalid id")
    return own_row(conn, "content_scheduled_posts", sid, user_id)


ROUTES = [
    ("GET", "/api/v2/content/analytics", "analytics"),
    ("GET", "/api/v2/content/scheduled", "list_scheduled"),
    ("POST", "/api/v2/content/scheduled", "create_scheduled"),
    ("GET", "/api/v2/content/scheduled/{id}", "get_scheduled"),
    ("POST", "/api/v2/content/scheduled/{id}/post-now", "post_now"),
    ("DELETE", "/api/v2/content/scheduled/{id}", "delete_scheduled"),
    ("GET", "/api/v2/content/stories", "list_stories"),
    ("POST", "/api/v2/content/stories", "create_story"),
    ("DELETE", "/api/v2/content/stories/{id}", "delete_story"),
    ("GET", "/api/v2/content/topics", "list_topics"),
    ("POST", "/api/v2/content/topics", "create_topic"),
    ("DELETE", "/api/v2/content/topics/{id}", "delete_topic"),
    ("GET", "/api/v2/content/ideas", "list_ideas"),
    ("POST", "/api/v2/content/ideas", "generate_ideas"),
    ("DELETE", "/api/v2/content/ideas/{id}", "delete_idea"),
    ("GET", "/api/v2/content/hashtags", "hashtag_suggestions"),
    ("POST", "/api/v2/content/caption", "caption_suggestions"),
]


# ---------------------------------------------------------------- analytics
def analytics(h, user, body, query, params):
    conn = db.get_conn()
    try:
        total_posts = conn.execute(
            "SELECT COUNT(*) FROM posts WHERE user_id=?", (user["id"],)).fetchone()[0]
        likes = conn.execute(
            "SELECT COUNT(*) FROM likes l JOIN posts p ON p.id=l.post_id "
            "WHERE p.user_id=?", (user["id"],)).fetchone()[0]
        comments = conn.execute(
            "SELECT COUNT(*) FROM comments c JOIN posts p ON p.id=c.post_id "
            "WHERE p.user_id=?", (user["id"],)).fetchone()[0]
        rows = conn.execute(
            "SELECT p.id, p.body, p.audience, p.created_at,"
            " (SELECT COUNT(*) FROM likes WHERE post_id=p.id) AS likes,"
            " (SELECT COUNT(*) FROM comments WHERE post_id=p.id) AS comments"
            " FROM posts p WHERE p.user_id=? ORDER BY p.created_at DESC LIMIT 50",
            (user["id"],)).fetchall()
        posts = row_dicts(rows)
        old = [p for p in posts
               if p["created_at"] < (datetime.now() - timedelta(days=90)).strftime("%Y-%m-%d")]
        return ok({
            "total_posts": total_posts,
            "likes_received": likes,
            "comments_received": comments,
            "avg_likes": round(likes / total_posts, 2) if total_posts else 0,
            "posts": posts,
            "old_posts": old,
            "note_bn": "এই হিসাব শুধু আপনার নিজের পোস্ট থেকে নেওয়া।",
            "note_en": "These counts come only from your own posts.",
        })
    finally:
        conn.close()


# ---------------------------------------------------------------- scheduler
def list_scheduled(h, user, body, query, params):
    limit, offset = page_params(query)
    status = clean_enum(query.get("status", [""])[0] or None,
                        ("scheduled", "posted", "cancelled"), name="status",
                        default=None) if query.get("status", [""])[0] else None
    conn = db.get_conn()
    try:
        if status:
            rows = conn.execute(
                "SELECT * FROM content_scheduled_posts WHERE user_id=? AND status=? "
                "ORDER BY scheduled_for ASC LIMIT ? OFFSET ?",
                (user["id"], status, limit, offset)).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM content_scheduled_posts WHERE user_id=? "
                "ORDER BY scheduled_for ASC LIMIT ? OFFSET ?",
                (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_scheduled(h, user, body, query, params):
    text = clean_str(body.get("body"), 5000, required=True, name="body")
    audience = clean_enum(body.get("audience"), AUDIENCES, name="audience",
                          default="public")
    when = _clean_dt(body.get("scheduled_for"))
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO content_scheduled_posts (user_id, body, audience, scheduled_for)"
            " VALUES (?, ?, ?, ?)", (user["id"], text, audience, when))
        # v3: register the scheduler job so this APPROVED post is published
        # at its time by the post_publish executor (server must be running).
        schedule_job(conn, user["id"], "post_publish",
                     {"scheduled_post_id": cur.lastrowid, "body": text, "audience": audience},
                     when + ":00", "once")
        audit_action(conn, user["id"], "content_schedule",
                     "scheduled post for %s" % when)
        conn.commit()
        row = conn.execute("SELECT * FROM content_scheduled_posts WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def get_scheduled(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"item": _get_sched(conn, user["id"], params.get("id"))})
    finally:
        conn.close()


def post_now(h, user, body, query, params):
    """Publish a scheduled draft through the existing posts table.
    Only runs because the user pressed Post — never automatic."""
    conn = db.get_conn()
    try:
        row = _get_sched(conn, user["id"], params.get("id"))
        if row["status"] != "scheduled":
            raise ValueError("this post is already %s" % row["status"])
        cur = conn.execute(
            "INSERT INTO posts (user_id, body, audience) VALUES (?, ?, ?)",
            (user["id"], row["body"], row["audience"]))
        conn.execute(
            "UPDATE content_scheduled_posts SET status='posted', post_id=? WHERE id=?",
            (cur.lastrowid, row["id"]))
        audit_action(conn, user["id"], "content_post_now",
                     "published scheduled post %s" % row["id"])
        conn.commit()
        post = conn.execute("SELECT * FROM posts WHERE id=?",
                            (cur.lastrowid,)).fetchone()
        return ok({"post": dict(post)})
    finally:
        conn.close()


def delete_scheduled(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _get_sched(conn, user["id"], params.get("id"))
        conn.execute("DELETE FROM content_scheduled_posts WHERE id=?", (row["id"],))
        audit_action(conn, user["id"], "content_schedule_delete", "id=%s" % row["id"])
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- stories
def list_stories(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM content_stories WHERE user_id=? "
            "ORDER BY id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows),
                   "note_bn": "স্টোরি শুধু খসড়া হিসেবে সংরক্ষিত — এখান থেকে সরাসরি পোস্ট হয় না।",
                   "note_en": "Stories are saved as drafts only — nothing is posted from here."})
    finally:
        conn.close()


def create_story(h, user, body, query, params):
    text = clean_str(body.get("text"), 1000, required=True, name="text")
    kind = clean_enum(body.get("kind"), ("text", "photo"), name="kind", default="text")
    image_url = clean_str(body.get("image_url"), 500, name="image_url") or None
    if kind == "photo" and not image_url:
        raise ValueError("photo story needs an image_url from your uploads")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO content_stories (user_id, text, kind, image_url) VALUES (?, ?, ?, ?)",
            (user["id"], text, kind, image_url))
        conn.commit()
        row = conn.execute("SELECT * FROM content_stories WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def delete_story(h, user, body, query, params):
    conn = db.get_conn()
    try:
        try:
            sid = int(params.get("id"))
        except (TypeError, ValueError):
            raise ValueError("invalid id")
        row = own_row(conn, "content_stories", sid, user["id"])
        conn.execute("DELETE FROM content_stories WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- topics
def list_topics(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM content_topics WHERE user_id=? ORDER BY id DESC",
            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_topic(h, user, body, query, params):
    topic = clean_str(body.get("topic"), 100, required=True, name="topic")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO content_topics (user_id, topic) VALUES (?, ?)",
            (user["id"], topic))
        conn.commit()
        row = conn.execute("SELECT * FROM content_topics WHERE id=?",
                           (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def delete_topic(h, user, body, query, params):
    conn = db.get_conn()
    try:
        try:
            tid = int(params.get("id"))
        except (TypeError, ValueError):
            raise ValueError("invalid id")
        row = own_row(conn, "content_topics", tid, user["id"])
        conn.execute("DELETE FROM content_topics WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- ideas
IDEA_TEMPLATES = [
    ("reel", "৩০ সেকেন্ডের রিল: “{t} নিয়ে আমার ৩টি ভুল ধারণা” — হুক দিয়ে শুরু করুন, শেষে প্রশ্ন রাখুন।",
     "30-second reel: “3 myths about {t}” — open with a hook, end with a question."),
    ("post", "পোস্ট: “{t} নিয়ে আজ যা শিখলাম” — নিজের অভিজ্ঞতা দিয়ে শুরু করুন, শেষে মতামত চান।",
     "Post: “What I learned about {t} today” — start with your own experience, ask for opinions at the end."),
    ("reel", "রিল: “{t} — আগে বনাম এখন” — পুরনো ও নতুনের তুলনা দেখান, ১৫ সেকেন্ড করে।",
     "Reel: “{t} — before vs now” — show the old vs new contrast, 15 seconds each."),
    ("story", "স্টোরি: “{t} নিয়ে আজকের প্রশ্ন” — ভোট/প্রশ্ন দিয়ে দর্শকদের জড়ান।",
     "Story: “Today's question about {t}” — involve viewers with a poll or question."),
    ("post", "পোস্ট: “{t} নিয়ে ৫টি সহজ টিপস” — সংখ্যা দিয়ে তালিকা, প্রতিটি ১ লাইনে।",
     "Post: “5 simple tips about {t}” — a numbered list, one line each."),
]


def _idea_text(tpl, topic, lang):
    return tpl[1] if lang == "bn" else tpl[2]


def generate_ideas(h, user, body, query, params):
    topic = clean_str(body.get("topic"), 100, required=True, name="topic")
    lang = (user.get("lang") or "en")
    conn = db.get_conn()
    try:
        made = []
        for kind, bn, en in IDEA_TEMPLATES:
            text = bn.format(t=topic) if lang == "bn" else en.format(t=topic)
            cur = conn.execute(
                "INSERT INTO content_ideas (user_id, topic, idea, kind) VALUES (?, ?, ?, ?)",
                (user["id"], topic, text, kind))
            made.append({"id": cur.lastrowid, "topic": topic, "idea": text, "kind": kind})
        conn.commit()
        return ok({"items": made,
                   "label_bn": "টেমপ্লেট থেকে বানানো ধারণা — ট্রেন্ডিং ডেটা নয়।",
                   "label_en": "Template-based ideas — not trending data."}, 201)
    finally:
        conn.close()


def list_ideas(h, user, body, query, params):
    limit, offset = page_params(query)
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM content_ideas WHERE user_id=? "
            "ORDER BY id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def delete_idea(h, user, body, query, params):
    conn = db.get_conn()
    try:
        try:
            iid = int(params.get("id"))
        except (TypeError, ValueError):
            raise ValueError("invalid id")
        row = own_row(conn, "content_ideas", iid, user["id"])
        conn.execute("DELETE FROM content_ideas WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- hashtags / captions
def hashtag_suggestions(h, user, body, query, params):
    topic = clean_str(query.get("topic", [""])[0], 100, name="topic")
    key = detect_topic(topic)
    return ok({
        "topic": topic or key,
        "matched_topic": key,
        "hashtags": HASHTAGS[key],
        "note_bn": "এগুলো আগে থেকে সাজানো পরামর্শ — লাইভ ট্রেন্ডিং ডেটা নয়।",
        "note_en": "These are curated suggestions — not live trending data.",
    })


CAPTION_TEMPLATES = [
    ("আজ {t} নিয়ে কিছু ভাবনা… আপনার মতামত জানান! 💬",
     "Some thoughts on {t} today… let me know what you think! 💬"),
    ("{t} — ছোট্ট একটি মুহূর্ত, বড় আনন্দ। ✨",
     "{t} — a small moment, a big joy. ✨"),
    ("{t} নিয়ে আমার আজকের অভিজ্ঞতা। আপনাদের কেমন লাগলো?",
     "My experience with {t} today. How did you like it?"),
]


def caption_suggestions(h, user, body, query, params):
    topic = clean_str(body.get("topic"), 100, name="topic") or "আপনার দিন"
    lang = (user.get("lang") or "en")
    caps = []
    for bn, en in CAPTION_TEMPLATES:
        caps.append(bn.format(t=topic) if lang == "bn" else en.format(t=topic))
    return ok({"captions": caps,
               "label_bn": "টেমপ্লেট ক্যাপশন — নিজের মতো সাজিয়ে নিন।",
               "label_en": "Template captions — edit them to make them yours."})


# ---------------------------------------------------------------- AI intents
AI_INTENTS = [
    {"name": "caption_suggest", "bn": ["ক্যাপশন"], "en": ["caption"],
     "fn": "ai_caption_suggest"},
    {"name": "hashtag_suggest", "bn": ["হ্যাশট্যাগ"], "en": ["hashtag"],
     "fn": "ai_hashtag_suggest"},
    {"name": "schedule_post", "bn": ["শিডিউল করো", "শিডিউল"],
     "en": ["schedule this", "schedule it"], "fn": "ai_schedule_post"},
]

DATE_TIME_RE = re.compile(r"(\d{4}-\d{2}-\d{2})(?:\s+(\d{2}:\d{2}))?")


def _t(bn, en, lang):
    return bn if lang == "bn" else en


def ai_caption_suggest(conn, user_id, message, lang):
    topic = message
    for w in ("caption", "ক্যাপশন", "suggest", "দাও", "লিখে"):
        topic = re.sub(r"(?i)\b%s\b" % re.escape(w), "", topic)
    topic = topic.strip(" :।!?") or ("আপনার দিন" if lang == "bn" else "your day")
    caps = []
    for bn, en in CAPTION_TEMPLATES:
        caps.append(bn.format(t=topic) if lang == "bn" else en.format(t=topic))
    reply = _t("আপনার জন্য ৩টি ক্যাপশনের ধারণা (টেমপ্লেট — নিজের মতো সাজিয়ে নিন):\n• ",
               "Here are 3 caption ideas (templates — edit to make them yours):\n• ",
               lang) + "\n• ".join(caps)
    return {"intent": "caption_suggest", "reply": reply, "sources": [], "preview": None}


def ai_hashtag_suggest(conn, user_id, message, lang):
    key = detect_topic(message)
    tags = " ".join(HASHTAGS[key])
    reply = _t("“%s” বিষয়ের জন্য সাজানো হ্যাশট্যাগ (আগে থেকে সাজানো তালিকা, লাইভ ট্রেন্ড নয়):\n%s" % (key, tags),
               "Curated hashtags for “%s” (a saved list, not live trends):\n%s" % (key, tags), lang)
    return {"intent": "hashtag_suggest", "reply": reply, "sources": [], "preview": None}


def ai_schedule_post(conn, user_id, message, lang):
    m = DATE_TIME_RE.search(message)
    if not m:
        return {"intent": "schedule_post",
                "reply": _t("কখন পোস্ট করবেন জানান — যেমন: “schedule this for 2026-12-05 09:00: শুভ সকাল!” "
                            "সময় YYYY-MM-DD HH:MM আকারে লিখুন। পোস্টটি আগে খসড়া হিসেবে সংরক্ষণ হবে; "
                            "আপনি অনুমোদন দিলে তবেই সময়সূচিতে যাবে, আর নিজে Post না চাপলে প্রকাশ হবে না।",
                            "Tell me when — e.g. “schedule this for 2026-12-05 09:00: Good morning!” "
                            "Use YYYY-MM-DD HH:MM. It will be saved as a scheduled draft first; "
                            "it only goes on the schedule after you approve, and it is never "
                            "published until you press Post.", lang),
                "sources": [], "preview": None}
    when = m.group(1) + " " + (m.group(2) or "09:00")
    try:
        dt = datetime.strptime(when, "%Y-%m-%d %H:%M")
    except ValueError:
        return None
    if dt <= datetime.now():
        return {"intent": "schedule_post",
                "reply": _t("সময়টি অতীতে — ভবিষ্যতের সময় দিন।", "That time is in the past — give a future time.", lang),
                "sources": [], "preview": None}
    text = DATE_TIME_RE.sub("", message)
    for w in ("schedule this", "schedule it", "শিডিউল করো", "শিডিউল", "for"):
        text = re.sub(r"(?i)\b%s\b" % re.escape(w), "", text)
    text = text.strip(" :।!?")
    if not text:
        text = _t("শিডিউল করা পোস্ট", "Scheduled post", lang)
    summary = _t("শিডিউল: %s — “%s”" % (when, text[:100]),
                 "Schedule: %s — “%s”" % (when, text[:100]), lang)
    return {"intent": "schedule_post",
            "reply": _t("এই পোস্টটি %s সময়ের জন্য শিডিউল করব?\n“%s”\nঅনুমোদন দিলে খসড়া হিসেবে সংরক্ষণ হবে — "
                        "নিজে Post না চাপলে প্রকাশ হবে না।" % (when, text),
                        "Shall I schedule this post for %s?\n“%s”\nApproving saves it as a scheduled draft — "
                        "it is never published until you press Post." % (when, text), lang),
            "sources": [],
            "preview": {"kind": "content_scheduled_post_create", "summary": summary,
                        "payload": {"body": text, "audience": "public",
                                    "scheduled_for": when}}}


def execute_scheduled_post_create(conn, user, payload):
    text = clean_str(payload.get("body"), 5000, required=True, name="body")
    audience = clean_enum(payload.get("audience"), AUDIENCES, name="audience",
                          default="public")
    when = _clean_dt(payload.get("scheduled_for"))
    cur = conn.execute(
        "INSERT INTO content_scheduled_posts (user_id, body, audience, scheduled_for)"
        " VALUES (?, ?, ?, ?)", (user["id"], text, audience, when))
    schedule_job(conn, user["id"], "post_publish",
                 {"scheduled_post_id": cur.lastrowid, "body": text, "audience": audience},
                 when + ":00", "once")
    row = conn.execute("SELECT * FROM content_scheduled_posts WHERE id=?",
                       (cur.lastrowid,)).fetchone()
    return {"scheduled_post": dict(row)}


PREVIEW_EXECUTORS = {"content_scheduled_post_create": execute_scheduled_post_create}
"""v3 additions — Category 12 (features 278, 279, 280, 281, 285, 286, 287,
288, 289, 291, 292, 293, 296, 297, 298, 299, 300).

Honest limits (labelled in UI too):
- Cross-platform posting (Facebook/Instagram/…) is NOT done here: drafts
  are created in-app and published only to this app's own feed, after the
  user approves. Nothing is posted to an external platform.
- Fake-news checking is a local checklist (source/date/category signals),
  NOT a live fact-check service — verdicts are 'check before sharing' /
  'looks consistent', never true/false.
- Subtitles: no local speech-to-text in stdlib — the user pastes/types the
  transcript and this builds a timed SRT file (+ BN/EN side-by-side).
- Screen-time / usage data is MANUAL (the user logs minutes per app):
  native OS screen-time data is not available to this app.
"""
import json as _json
import urllib.error as _urlerr
import urllib.request as _urlreq

from modules._common import schedule_job

META["features"] = sorted(set(META.get("features", [])) | set([
    278, 279, 280, 281, 285, 286, 287, 288, 289, 291, 292, 293,
    296, 297, 298, 299, 300]))

V3_TABLES = [
    """CREATE TABLE IF NOT EXISTS content_comments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        post_id INTEGER REFERENCES posts(id) ON DELETE SET NULL,
        commenter TEXT NOT NULL DEFAULT '', comment_text TEXT NOT NULL,
        kind TEXT NOT NULL DEFAULT 'other', flagged INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'new', reply_draft TEXT NOT NULL DEFAULT '',
        reply_sent TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS content_greetings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        friend_name TEXT NOT NULL, occasion TEXT NOT NULL DEFAULT 'birthday',
        occ_date TEXT NOT NULL, note TEXT NOT NULL DEFAULT '',
        draft TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'draft',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS content_group_rules (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        group_id INTEGER NOT NULL, rule_text TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS content_group_topics (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        group_id INTEGER NOT NULL, topic TEXT NOT NULL, week_date TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS content_group_flags (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        group_id INTEGER NOT NULL, post_ref TEXT NOT NULL DEFAULT '',
        reason TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'open',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS content_inbox (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        sender TEXT NOT NULL, body TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'personal',
        is_stranger INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'new',
        draft_reply TEXT NOT NULL DEFAULT '', summary TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS content_factchecks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        claim TEXT NOT NULL, source_name TEXT NOT NULL DEFAULT '',
        source_url TEXT NOT NULL DEFAULT '', claim_date TEXT,
        category TEXT NOT NULL DEFAULT 'other', verdict TEXT NOT NULL,
        reasons TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'checked',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS content_live_plans (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL, topic TEXT NOT NULL DEFAULT '',
        live_date TEXT NOT NULL, live_time TEXT, notes TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'planned',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS content_live_questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        plan_id INTEGER NOT NULL REFERENCES content_live_plans(id) ON DELETE CASCADE,
        question TEXT NOT NULL, asker TEXT NOT NULL DEFAULT '',
        answered INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS content_usage_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        log_date TEXT NOT NULL, app TEXT NOT NULL, minutes INTEGER NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS content_usage_limits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        app TEXT NOT NULL, daily_limit INTEGER NOT NULL,
        bedtime TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE(user_id, app)
    )""",
    """CREATE TABLE IF NOT EXISTS content_business (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        customer TEXT NOT NULL, channel TEXT NOT NULL DEFAULT 'page',
        message TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'question',
        draft_reply TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'new',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS content_memes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        topic TEXT NOT NULL, caption TEXT NOT NULL, style TEXT NOT NULL DEFAULT 'light',
        image_url TEXT, status TEXT NOT NULL DEFAULT 'draft',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS content_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL, event_date TEXT NOT NULL, event_time TEXT,
        venue TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'planned',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS content_event_guests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id INTEGER NOT NULL REFERENCES content_events(id) ON DELETE CASCADE,
        name TEXT NOT NULL, rsvp TEXT NOT NULL DEFAULT 'invited',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS content_copyright (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        item_name TEXT NOT NULL, item_kind TEXT NOT NULL DEFAULT 'image',
        source TEXT NOT NULL DEFAULT '', licence TEXT NOT NULL DEFAULT '',
        verdict TEXT NOT NULL, notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS content_subtitles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        video_title TEXT NOT NULL, lang_from TEXT NOT NULL DEFAULT 'bn',
        lang_to TEXT NOT NULL DEFAULT 'en', transcript TEXT NOT NULL,
        srt TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'draft',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS content_collabs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        partner TEXT NOT NULL, title TEXT NOT NULL, topic TEXT NOT NULL DEFAULT '',
        plan_date TEXT, plan_text TEXT NOT NULL DEFAULT '',
        split_note TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'planning',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS content_blogs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL, topic TEXT NOT NULL, body TEXT NOT NULL DEFAULT '',
        image_idea TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'draft',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS content_podcasts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL, topic TEXT NOT NULL, episode_no INTEGER NOT NULL DEFAULT 1,
        script TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'draft',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS content_reputation (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        platform TEXT NOT NULL, mention TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'other',
        status TEXT NOT NULL DEFAULT 'open', draft_reply TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS content_profiles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        platform TEXT NOT NULL, handle TEXT NOT NULL DEFAULT '', bio TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE(user_id, platform)
    )""",
    """CREATE TABLE IF NOT EXISTS content_earnings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        platform TEXT NOT NULL, month TEXT NOT NULL, amount REAL NOT NULL DEFAULT 0,
        expense REAL NOT NULL DEFAULT 0, topic TEXT NOT NULL DEFAULT '',
        sponsor TEXT NOT NULL DEFAULT '', note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS content_crosspost_drafts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        platform TEXT NOT NULL, body TEXT NOT NULL, hashtags TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'draft', source_text TEXT NOT NULL DEFAULT '',
        scheduled_for TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS content_follower_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        platform TEXT NOT NULL, followers INTEGER NOT NULL DEFAULT 0,
        logged_date TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
    """CREATE TABLE IF NOT EXISTS content_alerts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        kind TEXT NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )""",
]
TABLES.extend(V3_TABLES)


def _v3id(params, key="id"):
    try:
        return int(params.get(key))
    except (TypeError, ValueError):
        raise ValueError("invalid id")


def _v3own(conn, table, rid, user_id):
    return own_row(conn, table, rid, user_id)


def _v3list(conn, user_id, table, query, order="id DESC", where="", args=()):
    limit, offset = page_params(query)
    sql = "SELECT * FROM %s WHERE user_id=? %s ORDER BY %s LIMIT ? OFFSET ?" % (table, where, order)
    rows = conn.execute(sql, (user_id,) + tuple(args) + (limit, offset)).fetchall()
    return row_dicts(rows)


def _v3get(conn, user_id, table, rid):
    return _v3own(conn, table, _v3id({"id": rid}), user_id)


# ---------------------------------------------------------------- 278 comments
COMMENT_KINDS = ("question", "compliment", "negative", "spam", "other")
_NEG = ("বাজে", "খারাপ", "ফালতু", "hate", "stupid", "worst", "বোকা", "ঘৃণা")
_SPAM = ("http", "www.", "buy now", "কিনুন", "free money", "টাকা ইনকাম", "lottery", "লটারি")
_Q = ("?", "কি", "কী", "কবে", "কিভাবে", "কীভাবে", "how", "when", "why", "কেন")


def _classify_comment(text):
    low = (text or "").lower()
    if any(w in low for w in _SPAM):
        return "spam", 1
    if any(w in low for w in _NEG):
        return "negative", 0
    if any(w in low for w in _Q):
        return "question", 0
    if any(w in low for w in ("ভালো", "সুন্দর", "ধন্যবাদ", "love", "great", "nice", "অসাধারণ", "❤", "♥")):
        return "compliment", 0
    return "other", 0


def _comment_draft(kind, commenter, lang):
    who = commenter or ("বন্ধু" if lang == "bn" else "friend")
    if lang == "bn":
        return {
            "question": "ধন্যবাদ, %s! আপনার প্রশ্নের উত্তর: " % who,
            "compliment": "অনেক ধন্যবাদ, %s! আপনার ভালোবাসাই অনুপ্রেরণা। ❤️" % who,
            "negative": "%s, আপনার মতামতের জন্য ধন্যবাদ। শান্তভাবে বলছি — বিষয়টি দেখছি, আরও ভালো করার চেষ্টা করব।" % who,
            "spam": "",
            "other": "ধন্যবাদ, %s!" % who,
        }[kind]
    return {
        "question": "Thanks, %s! To answer your question: " % who,
        "compliment": "Thank you so much, %s! Your support means a lot. ❤️" % who,
        "negative": "%s, thanks for sharing your view. I hear you — I will look into it and do better." % who,
        "spam": "",
        "other": "Thanks, %s!" % who,
    }[kind]


def list_comments(h, user, body, query, params):
    conn = db.get_conn()
    try:
        kind = (query.get("kind") or [""])[0]
        flagged = (query.get("flagged") or [""])[0]
        where, args = "", []
        if kind in COMMENT_KINDS:
            where += " AND kind=?"; args.append(kind)
        if flagged == "1":
            where += " AND flagged=1"
        return ok({"items": _v3list(conn, user["id"], "content_comments", query,
                                    where=where, args=args)})
    finally:
        conn.close()


def comments_from_posts(h, user, body, query, params):
    """Real comments left on the user's own v1 posts, classified locally."""
    conn = db.get_conn()
    try:
        limit, offset = page_params(query)
        rows = conn.execute(
            "SELECT c.id, c.post_id, c.body, c.created_at, u.name AS commenter "
            "FROM comments c JOIN posts p ON p.id=c.post_id "
            "JOIN users u ON u.id=c.user_id WHERE p.user_id=? "
            "ORDER BY c.id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            kind, flagged = _classify_comment(d["body"])
            d["kind"], d["flagged"] = kind, flagged
            out.append(d)
        return ok({"items": out,
                   "note_bn": "আপনার পোস্টের আসল মন্তব্য — ধরনটি স্থানীয়ভাবে শনাক্ত করা।",
                   "note_en": "Real comments on your posts — the kind is classified locally."})
    finally:
        conn.close()


def create_comment(h, user, body, query, params):
    text = clean_str(body.get("comment_text"), 2000, required=True, name="comment_text")
    commenter = clean_str(body.get("commenter"), 100, name="commenter")
    post_id = body.get("post_id")
    if post_id is not None:
        post_id = clean_int(post_id, "post_id")
        row = conn_post = None
        conn = db.get_conn()
        try:
            prow = conn.execute("SELECT * FROM posts WHERE id=?", (post_id,)).fetchone()
            if prow is None:
                raise LookupError("post not found")
            if dict(prow)["user_id"] != user["id"]:
                raise PermissionError("not your post")
        finally:
            conn.close()
    kind, flagged = _classify_comment(text)
    lang = user.get("lang") or "en"
    draft = "" if kind == "spam" else _comment_draft(kind, commenter, lang)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO content_comments (user_id, post_id, commenter, comment_text, kind, flagged, reply_draft)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user["id"], post_id, commenter, text, kind, flagged, draft))
        conn.commit()
        row = conn.execute("SELECT * FROM content_comments WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def draft_comment_reply(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_comments", params.get("id"))
        lang = user.get("lang") or "en"
        draft = _comment_draft(row["kind"], row["commenter"], lang)
        conn.execute("UPDATE content_comments SET reply_draft=? WHERE id=?", (draft, row["id"]))
        conn.commit()
        row["reply_draft"] = draft
        return ok({"item": row, "draft": draft})
    finally:
        conn.close()


def reply_comment(h, user, body, query, params):
    """Approve a reply: saves it, and if the comment lives on the user's
    own v1 post, posts the reply as a real comment on that post."""
    reply = clean_str(body.get("reply"), 2000, required=True, name="reply")
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_comments", params.get("id"))
        if row["kind"] == "spam" or row["flagged"]:
            raise ValueError("flagged/spam comments are hidden, not replied to — delete or keep hidden instead")
        if row.get("post_id"):
            conn.execute("INSERT INTO comments (post_id, user_id, body) VALUES (?, ?, ?)",
                         (row["post_id"], user["id"], reply))
        conn.execute("UPDATE content_comments SET status='replied', reply_sent=?, reply_draft=? WHERE id=?",
                     (reply, reply, row["id"]))
        audit_action(conn, user["id"], "content_comment_reply", "comment %s" % row["id"])
        conn.commit()
        row = conn.execute("SELECT * FROM content_comments WHERE id=?", (row["id"],)).fetchone()
        return ok({"item": dict(row)})
    finally:
        conn.close()


def delete_comment(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_comments", params.get("id"))
        conn.execute("DELETE FROM content_comments WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- 279 greetings
GREET_OCCASIONS = ("birthday", "anniversary", "job", "wedding", "other")


def _greeting_text(name, occasion, lang):
    if lang == "bn":
        return {
            "birthday": "শুভ জন্মদিন, %s! 🎂 আপনার জীবন আনন্দ ও সুস্থতায় ভরে উঠুক।" % name,
            "anniversary": "শুভ বিবাহবার্ষিকী, %s! 💐 আপনাদের ভালোবাসা অটুট থাকুক।" % name,
            "job": "অভিনন্দন, %s! নতুন চাকরির জন্য শুভকামনা। 🎉" % name,
            "wedding": "অভিনন্দন, %s! আপনাদের নতুন জীবনের জন্য অনেক শুভকামনা। 💍" % name,
            "other": "শুভেচ্ছা, %s! আপনার জন্য অনেক ভালোবাসা। 🌸" % name,
        }[occasion]
    return {
        "birthday": "Happy birthday, %s! 🎂 May your life be full of joy and health." % name,
        "anniversary": "Happy anniversary, %s! 💐 May your love stay strong forever." % name,
        "job": "Congratulations, %s! Best wishes for your new job. 🎉" % name,
        "wedding": "Congratulations, %s! Best wishes for your new life together. 💍" % name,
        "other": "Best wishes, %s! Lots of love. 🌸" % name,
    }[occasion]


def list_greetings(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _v3list(conn, user["id"], "content_greetings", query, order="occ_date ASC")})
    finally:
        conn.close()


def upcoming_greetings(h, user, body, query, params):
    """Birthdays from family contacts + saved greeting occasions, next 30 days."""
    days = clean_int((query.get("days") or ["30"])[0], "days", minimum=1, maximum=365, default=30)
    conn = db.get_conn()
    try:
        out = []
        rows = conn.execute(
            "SELECT * FROM content_greetings WHERE user_id=? ORDER BY occ_date ASC",
            (user["id"],)).fetchall()
        today = datetime.now().date()
        for r in rows:
            d = dict(r)
            try:
                dt = datetime.strptime(d["occ_date"], "%Y-%m-%d").date()
            except (ValueError, TypeError):
                continue
            # yearly occasion: next occurrence
            try:
                nxt = dt.replace(year=today.year)
            except ValueError:
                continue
            if nxt < today:
                try:
                    nxt = nxt.replace(year=today.year + 1)
                except ValueError:
                    continue
            delta = (nxt - today).days
            if 0 <= delta <= days:
                d["next_date"] = nxt.isoformat()
                d["days_left"] = delta
                out.append(d)
        # family contacts' birthdays
        try:
            contacts = conn.execute(
                "SELECT name, birthday FROM family_contacts WHERE user_id=? AND birthday IS NOT NULL",
                (user["id"],)).fetchall()
            for c in contacts:
                try:
                    dt = datetime.strptime(c["birthday"], "%Y-%m-%d").date()
                    nxt = dt.replace(year=today.year)
                    if nxt < today:
                        nxt = nxt.replace(year=today.year + 1)
                except (ValueError, TypeError):
                    continue
                delta = (nxt - today).days
                if 0 <= delta <= days and not any(o.get("friend_name") == c["name"] and o.get("occasion") == "birthday" for o in out):
                    out.append({"friend_name": c["name"], "occasion": "birthday",
                                "occ_date": c["birthday"], "next_date": nxt.isoformat(),
                                "days_left": delta, "from": "family_contacts"})
        except Exception:
            pass
        out.sort(key=lambda x: x.get("days_left", 999))
        return ok({"items": out, "days": days})
    finally:
        conn.close()


def create_greeting(h, user, body, query, params):
    name = clean_str(body.get("friend_name"), 100, required=True, name="friend_name")
    occasion = clean_enum(body.get("occasion"), GREET_OCCASIONS, name="occasion", default="birthday")
    occ_date = clean_date(body.get("occ_date"), name="occ_date", required=True)
    note = clean_str(body.get("note"), 1000, name="note")
    lang = user.get("lang") or "en"
    draft = _greeting_text(name, occasion, lang)
    if note:
        draft += "\n" + note
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO content_greetings (user_id, friend_name, occasion, occ_date, note, draft)"
            " VALUES (?, ?, ?, ?, ?, ?)", (user["id"], name, occasion, occ_date, note, draft))
        conn.commit()
        row = conn.execute("SELECT * FROM content_greetings WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def delete_greeting(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_greetings", params.get("id"))
        conn.execute("DELETE FROM content_greetings WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def schedule_greeting(h, user, body, query, params):
    """Approve a greeting post: saves it as a scheduled post AND registers
    a scheduler job so it is published at that time (approved content only)."""
    when = _clean_dt(body.get("scheduled_for"))
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_greetings", params.get("id"))
        cur = conn.execute(
            "INSERT INTO content_scheduled_posts (user_id, body, audience, scheduled_for)"
            " VALUES (?, ?, 'public', ?)", (user["id"], row["draft"], when))
        sid = cur.lastrowid
        schedule_job(conn, user["id"], "post_publish",
                     {"scheduled_post_id": sid, "body": row["draft"], "audience": "public"},
                     when + ":00", "once")
        conn.execute("UPDATE content_greetings SET status='scheduled' WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"scheduled_post_id": sid, "scheduled_for": when,
                   "note_bn": "অনুমোদিত লেখাটিই নির্ধারিত সময়ে পোস্ট হবে।",
                   "note_en": "Exactly this approved text will be posted at the scheduled time."})
    finally:
        conn.close()


# ---------------------------------------------------------------- 280 groups
def _group_owned(conn, user_id, group_id):
    g = conn.execute("SELECT * FROM groups WHERE id=?", (group_id,)).fetchone()
    if g is None:
        raise LookupError("group not found")
    if dict(g)["owner_id"] != user_id:
        raise PermissionError("only a group you own")
    return dict(g)


def group_overview(h, user, body, query, params):
    conn = db.get_conn()
    try:
        groups = conn.execute(
            "SELECT g.*, (SELECT COUNT(*) FROM group_members WHERE group_id=g.id) AS members,"
            " (SELECT COUNT(*) FROM posts WHERE group_id=g.id) AS posts"
            " FROM groups g WHERE g.owner_id=? OR g.id IN "
            "(SELECT group_id FROM group_members WHERE user_id=?) ORDER BY g.name",
            (user["id"], user["id"])).fetchall()
        out = []
        for g in groups:
            d = dict(g)
            d["rules"] = conn.execute("SELECT COUNT(*) c FROM content_group_rules WHERE group_id=?",
                                      (g["id"],)).fetchone()["c"]
            d["open_flags"] = conn.execute("SELECT COUNT(*) c FROM content_group_flags WHERE group_id=? AND status='open'",
                                           (g["id"],)).fetchone()["c"]
            out.append(d)
        return ok({"items": out,
                   "note_bn": "এখানে শুধু আপনার নিজের অ্যাপের গ্রুপ — হোয়াটসঅ্যাপ গ্রুপ এখানে পড়া হয় না।",
                   "note_en": "Only your in-app groups here — WhatsApp groups are never read here."})
    finally:
        conn.close()


def list_group_rules(h, user, body, query, params):
    conn = db.get_conn()
    try:
        gid = _v3id(params)
        _group_owned(conn, user["id"], gid)
        rows = conn.execute("SELECT * FROM content_group_rules WHERE group_id=? ORDER BY id",
                            (gid,)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_group_rule(h, user, body, query, params):
    gid = _v3id(params)
    text = clean_str(body.get("rule_text"), 500, required=True, name="rule_text")
    conn = db.get_conn()
    try:
        _group_owned(conn, user["id"], gid)
        cur = conn.execute("INSERT INTO content_group_rules (user_id, group_id, rule_text) VALUES (?, ?, ?)",
                           (user["id"], gid, text))
        conn.commit()
        row = conn.execute("SELECT * FROM content_group_rules WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def delete_group_rule(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rid = _v3id(params, "rule_id")
        row = _v3get(conn, user["id"], "content_group_rules", rid)
        conn.execute("DELETE FROM content_group_rules WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def list_group_topics(h, user, body, query, params):
    conn = db.get_conn()
    try:
        gid = _v3id(params)
        _group_owned(conn, user["id"], gid)
        rows = conn.execute("SELECT * FROM content_group_topics WHERE group_id=? ORDER BY week_date DESC, id DESC",
                            (gid,)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_group_topic(h, user, body, query, params):
    gid = _v3id(params)
    topic = clean_str(body.get("topic"), 300, required=True, name="topic")
    week = clean_date(body.get("week_date"), name="week_date")
    conn = db.get_conn()
    try:
        _group_owned(conn, user["id"], gid)
        cur = conn.execute("INSERT INTO content_group_topics (user_id, group_id, topic, week_date) VALUES (?, ?, ?, ?)",
                           (user["id"], gid, topic, week))
        conn.commit()
        row = conn.execute("SELECT * FROM content_group_topics WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def list_group_flags(h, user, body, query, params):
    conn = db.get_conn()
    try:
        gid = _v3id(params)
        _group_owned(conn, user["id"], gid)
        rows = conn.execute("SELECT * FROM content_group_flags WHERE group_id=? ORDER BY id DESC",
                            (gid,)).fetchall()
        return ok({"items": row_dicts(rows)})
    finally:
        conn.close()


def create_group_flag(h, user, body, query, params):
    gid = _v3id(params)
    reason = clean_str(body.get("reason"), 500, required=True, name="reason")
    post_ref = clean_str(body.get("post_ref"), 200, name="post_ref")
    conn = db.get_conn()
    try:
        _group_owned(conn, user["id"], gid)
        cur = conn.execute("INSERT INTO content_group_flags (user_id, group_id, post_ref, reason) VALUES (?, ?, ?, ?)",
                           (user["id"], gid, post_ref, reason))
        conn.commit()
        row = conn.execute("SELECT * FROM content_group_flags WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def update_group_flag(h, user, body, query, params):
    conn = db.get_conn()
    try:
        fid = _v3id(params, "flag_id")
        row = _v3get(conn, user["id"], "content_group_flags", fid)
        status = clean_enum(body.get("status"), ("open", "warned", "resolved", "dismissed"), name="status")
        conn.execute("UPDATE content_group_flags SET status=? WHERE id=?", (status, row["id"]))
        conn.commit()
        row = conn.execute("SELECT * FROM content_group_flags WHERE id=?", (row["id"],)).fetchone()
        return ok({"item": dict(row)})
    finally:
        conn.close()


# ---------------------------------------------------------------- 281 inbox
INBOX_KINDS = ("personal", "business", "urgent", "other")


def _inbox_summary(text, lang):
    words = (text or "").split()
    s = " ".join(words[:20])
    return s + ("…" if len(words) > 20 else "")


def list_inbox(h, user, body, query, params):
    conn = db.get_conn()
    try:
        kind = (query.get("kind") or [""])[0]
        where, args = "", []
        if kind in INBOX_KINDS:
            where += " AND kind=?"; args.append(kind)
        if (query.get("urgent") or [""])[0] == "1":
            where += " AND kind='urgent'"
        return ok({"items": _v3list(conn, user["id"], "content_inbox", query, where=where, args=args)})
    finally:
        conn.close()


def create_inbox(h, user, body, query, params):
    sender = clean_str(body.get("sender"), 100, required=True, name="sender")
    text = clean_str(body.get("body"), 5000, required=True, name="body")
    kind = clean_enum(body.get("kind"), INBOX_KINDS, name="kind", default="personal")
    stranger = 1 if body.get("is_stranger") in (True, 1, "1", "true") else 0
    lang = user.get("lang") or "en"
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO content_inbox (user_id, sender, body, kind, is_stranger, summary)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (user["id"], sender, text, kind, stranger, _inbox_summary(text, lang)))
        conn.commit()
        row = conn.execute("SELECT * FROM content_inbox WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def inbox_draft(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_inbox", params.get("id"))
        lang = user.get("lang") or "en"
        who = row["sender"]
        if row["is_stranger"]:
            draft = ("অপরিচিত ব্যক্তি — ব্যক্তিগত তথ্য দেবেন না। আপনি কী জানতে চান জানালে সাহায্য করব।"
                     if lang == "bn" else
                     "I don't share personal details with strangers. Please tell me what you need and I will help if I can.")
        elif row["kind"] == "urgent":
            draft = ("দুঃখিত, দেরি হলো। %s, আপনার বার্তাটি দেখেছি — " % who
                     if lang == "bn" else "Sorry for the delay. %s, I saw your message — " % who)
        elif row["kind"] == "business":
            draft = (("ধন্যবাদ, %s! আপনার প্রশ্নটি পেয়েছি — শীঘ্রই বিস্তারিত জানাচ্ছি।" % who)
                     if lang == "bn" else "Thank you, %s! I got your question — I will share details shortly." % who)
        else:
            draft = ("হাই %s! বার্তার জন্য ধন্যবাদ। " % who
                     if lang == "bn" else "Hi %s! Thanks for your message. " % who)
        conn.execute("UPDATE content_inbox SET draft_reply=?, status='drafted' WHERE id=?",
                     (draft, row["id"]))
        conn.commit()
        row["draft_reply"] = draft
        row["status"] = "drafted"
        return ok({"item": row, "draft": draft,
                   "note_bn": "খসড়া মাত্র — অনুমোদন ছাড়া কিছু পাঠানো হয় না।",
                   "note_en": "Draft only — nothing is sent without your approval."})
    finally:
        conn.close()


def inbox_reply(h, user, body, query, params):
    reply = clean_str(body.get("reply"), 5000, required=True, name="reply")
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_inbox", params.get("id"))
        conn.execute("UPDATE content_inbox SET status='replied', draft_reply=? WHERE id=?",
                     (reply, row["id"]))
        audit_action(conn, user["id"], "content_inbox_reply", "msg %s" % row["id"])
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM content_inbox WHERE id=?", (row["id"],)).fetchone()),
                   "note_bn": "উত্তরটি সংরক্ষিত — বাইরের প্ল্যাটফর্মে (মেসেঞ্জার/হোয়াটসঅ্যাপ) এই অ্যাপ থেকে সরাসরি পাঠানো যায় না, সেখানে কপি করে পাঠান।",
                   "note_en": "Reply saved — this app cannot send directly to Messenger/WhatsApp; copy it there."})
    finally:
        conn.close()


def delete_inbox(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_inbox", params.get("id"))
        conn.execute("DELETE FROM content_inbox WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- 285 fact-check
TRUSTED = ("bbc", "prothom alo", "প্রথম আলো", "daily star", "reuters", "dw.com",
           "bbc.com", "bbc bangla", "bdnews24", "ittefaq", "jugantor", "al jazeera")
_SUSPICIOUS = ("শেয়ার করুন নয়তো", "share or", "100% sure", "গোপন তথ্য ফাঁস",
               "লটারি জিতেছেন", "you won", "free taka", "ফ্রি টাকা", "চমক", "ভাইরাল করুন")


def _factcheck(claim, source_name, source_url, claim_date, category):
    reasons, score = [], 0
    low = ((claim or "") + " " + (source_name or "")).lower()
    if not source_name and not source_url:
        reasons.append("no source given"); score += 3
    elif any(t in (source_name or "").lower() for t in TRUSTED):
        reasons.append("source is a known news outlet"); score -= 1
    else:
        reasons.append("source is not a known news outlet"); score += 1
    if not claim_date:
        reasons.append("no date given — old news is often shared as new"); score += 1
    if any(w in low for w in _SUSPICIOUS):
        reasons.append("uses viral/scare or prize language"); score += 2
    if category in ("health", "money"):
        reasons.append("health/money claims need extra care"); score += 1
    if len((claim or "").split()) < 5:
        reasons.append("claim is very short / lacks detail"); score += 1
    if score >= 4:
        verdict = "do_not_share_yet"
    elif score >= 2:
        verdict = "check_before_sharing"
    else:
        verdict = "looks_consistent"
    return verdict, "; ".join(reasons)


def create_factcheck(h, user, body, query, params):
    claim = clean_str(body.get("claim"), 2000, required=True, name="claim")
    source_name = clean_str(body.get("source_name"), 200, name="source_name")
    source_url = clean_str(body.get("source_url"), 500, name="source_url")
    claim_date = clean_date(body.get("claim_date"), name="claim_date")
    category = clean_enum(body.get("category"), ("health", "money", "politics", "other"),
                          name="category", default="other")
    verdict, reasons = _factcheck(claim, source_name, source_url, claim_date, category)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO content_factchecks (user_id, claim, source_name, source_url, claim_date, category, verdict, reasons)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], claim, source_name, source_url, claim_date, category, verdict, reasons))
        conn.commit()
        row = conn.execute("SELECT * FROM content_factchecks WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row),
                   "note_bn": "এটি স্থানীয় যাচাই-তালিকা, কোনো লাইভ ফ্যাক্ট-চেক সেবা নয় — ফলাফল সত্য/মিথ্যা নয়, সতর্কতা মাত্র।",
                   "note_en": "This is a local checklist, not a live fact-check service — the result is a caution, not true/false."}, 201)
    finally:
        conn.close()


def list_factchecks(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _v3list(conn, user["id"], "content_factchecks", query)})
    finally:
        conn.close()


def get_factcheck(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"item": _v3get(conn, user["id"], "content_factchecks", params.get("id"))})
    finally:
        conn.close()


def delete_factcheck(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_factchecks", params.get("id"))
        conn.execute("DELETE FROM content_factchecks WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- 286 live
def list_live_plans(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = _v3list(conn, user["id"], "content_live_plans", query, order="live_date ASC")
        for r in rows:
            r["questions"] = conn.execute("SELECT COUNT(*) c FROM content_live_questions WHERE plan_id=?",
                                          (r["id"],)).fetchone()["c"]
        return ok({"items": rows})
    finally:
        conn.close()


def create_live_plan(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    topic = clean_str(body.get("topic"), 300, name="topic")
    live_date = clean_date(body.get("live_date"), name="live_date", required=True)
    live_time = clean_str(body.get("live_time"), 10, name="live_time") or None
    if live_time and not re.fullmatch(r"\d{2}:\d{2}", live_time):
        raise ValueError("live_time must be HH:MM")
    notes = clean_str(body.get("notes"), 2000, name="notes")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO content_live_plans (user_id, title, topic, live_date, live_time, notes)"
            " VALUES (?, ?, ?, ?, ?, ?)", (user["id"], title, topic, live_date, live_time, notes))
        conn.commit()
        row = conn.execute("SELECT * FROM content_live_plans WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def update_live_plan(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_live_plans", params.get("id"))
        status = clean_enum(body.get("status"), ("planned", "announced", "done", "cancelled"), name="status")
        conn.execute("UPDATE content_live_plans SET status=? WHERE id=?", (status, row["id"]))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM content_live_plans WHERE id=?", (row["id"],)).fetchone())})
    finally:
        conn.close()


def delete_live_plan(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_live_plans", params.get("id"))
        conn.execute("DELETE FROM content_live_plans WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def add_live_question(h, user, body, query, params):
    conn = db.get_conn()
    try:
        plan = _v3get(conn, user["id"], "content_live_plans", params.get("id"))
        q = clean_str(body.get("question"), 500, required=True, name="question")
        asker = clean_str(body.get("asker"), 100, name="asker")
        cur = conn.execute("INSERT INTO content_live_questions (plan_id, question, asker) VALUES (?, ?, ?)",
                           (plan["id"], q, asker))
        conn.commit()
        row = conn.execute("SELECT * FROM content_live_questions WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def answer_live_question(h, user, body, query, params):
    conn = db.get_conn()
    try:
        qid = _v3id(params, "qid")
        row = conn.execute("SELECT * FROM content_live_questions WHERE id=?", (qid,)).fetchone()
        if row is None:
            raise LookupError("not found")
        plan = _v3get(conn, user["id"], "content_live_plans", row["plan_id"])
        conn.execute("UPDATE content_live_questions SET answered=1-answered WHERE id=?", (qid,))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM content_live_questions WHERE id=?", (qid,)).fetchone())})
    finally:
        conn.close()


def live_announce(h, user, body, query, params):
    """Draft announcement post (preview text) + scheduled post row.
    Publishing to this app's feed only happens via the scheduler job
    the user approves here (scheduled_for required)."""
    when = _clean_dt(body.get("scheduled_for"))
    conn = db.get_conn()
    try:
        plan = _v3get(conn, user["id"], "content_live_plans", params.get("id"))
        lang = user.get("lang") or "en"
        text = ("📺 লাইভ আসছি: %s — %s, %s %s। প্রশ্ন থাকলে কমেন্টে জানান!"
                if lang == "bn" else
                "📺 Going live: %s — %s, %s %s. Drop your questions in the comments!") % (
                    plan["title"], plan["live_date"], plan["live_time"] or "", plan["topic"])
        cur = conn.execute(
            "INSERT INTO content_scheduled_posts (user_id, body, audience, scheduled_for)"
            " VALUES (?, ?, 'public', ?)", (user["id"], text, when))
        sid = cur.lastrowid
        schedule_job(conn, user["id"], "post_publish",
                     {"scheduled_post_id": sid, "body": text, "audience": "public"}, when + ":00", "once")
        conn.execute("UPDATE content_live_plans SET status='announced' WHERE id=?", (plan["id"],))
        conn.commit()
        return ok({"announcement": text, "scheduled_post_id": sid, "scheduled_for": when})
    finally:
        conn.close()


def live_summary(h, user, body, query, params):
    conn = db.get_conn()
    try:
        plan = _v3get(conn, user["id"], "content_live_plans", params.get("id"))
        qs = conn.execute("SELECT * FROM content_live_questions WHERE plan_id=? ORDER BY id",
                          (plan["id"],)).fetchall()
        answered = [dict(q) for q in qs if q["answered"]]
        pending = [dict(q) for q in qs if not q["answered"]]
        lang = user.get("lang") or "en"
        summary = (_t("লাইভ “%s” — মোট প্রশ্ন %d, উত্তর দেওয়া %d, বাকি %d।"
                      % (plan["title"], len(qs), len(answered), len(pending)),
                      "Live “%s” — %d questions, %d answered, %d pending."
                      % (plan["title"], len(qs), len(answered), len(pending)), lang))
        return ok({"summary": summary, "answered": answered, "pending": pending,
                   "clip_ideas": [("সেরা প্রশ্নোত্তর: “%s”" % (q["question"][:60]))
                                  if lang == "bn" else ("Best Q&A clip: “%s”" % (q["question"][:60]))
                                  for q in answered[:5]]})
    finally:
        conn.close()


# ---------------------------------------------------------------- 287 usage (manual logs)
def log_usage(h, user, body, query, params):
    app_name = clean_str(body.get("app"), 100, required=True, name="app")
    minutes = clean_int(body.get("minutes"), "minutes", minimum=1, maximum=1440)
    log_date = clean_date(body.get("log_date"), name="log_date") or datetime.now().date().isoformat()
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO content_usage_logs (user_id, log_date, app, minutes) VALUES (?, ?, ?, ?)",
            (user["id"], log_date, app_name, minutes))
        conn.commit()
        row = conn.execute("SELECT * FROM content_usage_logs WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row),
                   "note_bn": "সময় আপনি নিজে লিখেছেন — ফোনের নিজস্ব স্ক্রিন-টাইম ডেটা এই অ্যাপ পায় না।",
                   "note_en": "Minutes are logged by you — this app cannot read the phone's own screen-time data."}, 201)
    finally:
        conn.close()


def list_usage(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _v3list(conn, user["id"], "content_usage_logs", query, order="log_date DESC, id DESC")})
    finally:
        conn.close()


def usage_report(h, user, body, query, params):
    conn = db.get_conn()
    try:
        since = (datetime.now() - timedelta(days=6)).date().isoformat()
        rows = conn.execute(
            "SELECT app, SUM(minutes) AS total FROM content_usage_logs WHERE user_id=? AND log_date>=? GROUP BY app ORDER BY total DESC",
            (user["id"], since)).fetchall()
        per_day = conn.execute(
            "SELECT log_date, SUM(minutes) AS total FROM content_usage_logs WHERE user_id=? AND log_date>=? GROUP BY log_date ORDER BY log_date",
            (user["id"], since)).fetchall()
        limits = {r["app"]: r for r in conn.execute(
            "SELECT * FROM content_usage_limits WHERE user_id=?", (user["id"],)).fetchall()}
        over = []
        for d in per_day:
            day_rows = conn.execute(
                "SELECT app, SUM(minutes) AS total FROM content_usage_logs WHERE user_id=? AND log_date=? GROUP BY app",
                (user["id"], d["log_date"])).fetchall()
            for r in day_rows:
                lim = limits.get(r["app"])
                if lim and r["total"] > lim["daily_limit"]:
                    over.append({"date": d["log_date"], "app": r["app"],
                                 "minutes": r["total"], "limit": lim["daily_limit"]})
        total = sum(r["total"] for r in rows)
        return ok({"days": 7, "total_minutes": total,
                   "by_app": [{"app": r["app"], "minutes": r["total"]} for r in rows],
                   "top_app": rows[0]["app"] if rows else None,
                   "over_limit": over,
                   "note_bn": "আপনার নিজের লেখা সময়ের হিসাব।",
                   "note_en": "Based on minutes you logged yourself."})
    finally:
        conn.close()


def set_usage_limit(h, user, body, query, params):
    app_name = clean_str(body.get("app"), 100, required=True, name="app")
    limit = clean_int(body.get("daily_limit"), "daily_limit", minimum=1, maximum=1440)
    bedtime = clean_str(body.get("bedtime"), 10, name="bedtime")
    if bedtime and not re.fullmatch(r"\d{2}:\d{2}", bedtime):
        raise ValueError("bedtime must be HH:MM")
    conn = db.get_conn()
    try:
        conn.execute(
            "INSERT INTO content_usage_limits (user_id, app, daily_limit, bedtime) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(user_id, app) DO UPDATE SET daily_limit=excluded.daily_limit, bedtime=excluded.bedtime",
            (user["id"], app_name, limit, bedtime))
        conn.commit()
        row = conn.execute("SELECT * FROM content_usage_limits WHERE user_id=? AND app=?",
                           (user["id"], app_name)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def list_usage_limits(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _v3list(conn, user["id"], "content_usage_limits", query)})
    finally:
        conn.close()


def delete_usage_limit(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_usage_limits", params.get("id"))
        conn.execute("DELETE FROM content_usage_limits WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- 288 business page
BIZ_KINDS = ("question", "review", "complaint", "order", "other")


def list_business(h, user, body, query, params):
    conn = db.get_conn()
    try:
        kind = (query.get("kind") or [""])[0]
        where, args = "", []
        if kind in BIZ_KINDS:
            where += " AND kind=?"; args.append(kind)
        return ok({"items": _v3list(conn, user["id"], "content_business", query, where=where, args=args)})
    finally:
        conn.close()


def create_business(h, user, body, query, params):
    customer = clean_str(body.get("customer"), 100, required=True, name="customer")
    message = clean_str(body.get("message"), 2000, required=True, name="message")
    kind = clean_enum(body.get("kind"), BIZ_KINDS, name="kind", default="question")
    channel = clean_str(body.get("channel"), 50, name="channel") or "page"
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO content_business (user_id, customer, channel, message, kind) VALUES (?, ?, ?, ?, ?)",
            (user["id"], customer, channel, message, kind))
        conn.commit()
        row = conn.execute("SELECT * FROM content_business WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def business_draft(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_business", params.get("id"))
        lang = user.get("lang") or "en"
        who = row["customer"]
        drafts = {
            "question": ("ধন্যবাদ, %s! আপনার প্রশ্নের উত্তর দিচ্ছি — " % who
                         if lang == "bn" else "Thanks, %s! Answering your question — " % who),
            "review": ("অনেক ধন্যবাদ, %s! আপনার ভালো রিভিউ আমাদের অনুপ্রেরণা। ❤️" % who
                       if lang == "bn" else "Thank you so much, %s! Your kind review means a lot. ❤️" % who),
            "complaint": ("দুঃখিত, %s। আপনার সমস্যাটি বুঝেছি — সমাধানের জন্য " % who
                          if lang == "bn" else "I am sorry, %s. I understand the problem — to fix it, " % who),
            "order": ("ধন্যবাদ, %s! আপনার অর্ডারটি দেখছি — অবস্থা শীঘ্রই জানাচ্ছি।" % who
                      if lang == "bn" else "Thanks, %s! Checking your order — I will update you shortly." % who),
            "other": ("ধন্যবাদ, %s!" % who if lang == "bn" else "Thanks, %s!" % who),
        }
        draft = drafts[row["kind"]]
        conn.execute("UPDATE content_business SET draft_reply=? WHERE id=?", (draft, row["id"]))
        conn.commit()
        return ok({"draft": draft})
    finally:
        conn.close()


def business_reply(h, user, body, query, params):
    reply = clean_str(body.get("reply"), 2000, required=True, name="reply")
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_business", params.get("id"))
        conn.execute("UPDATE content_business SET status='replied', draft_reply=? WHERE id=?",
                     (reply, row["id"]))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM content_business WHERE id=?", (row["id"],)).fetchone()),
                   "note_bn": "উত্তর সংরক্ষিত — পেজে পাঠাতে কপি করে ব্যবহার করুন (বাইরের পেজে সরাসরি পাঠানো যায় না)।",
                   "note_en": "Reply saved — copy it to your page (this app cannot post to an external page)."})
    finally:
        conn.close()


def business_report(h, user, body, query, params):
    conn = db.get_conn()
    try:
        since = (datetime.now() - timedelta(days=6)).date().isoformat()
        rows = conn.execute(
            "SELECT kind, COUNT(*) c FROM content_business WHERE user_id=? AND date(created_at)>=? GROUP BY kind",
            (user["id"], since)).fetchall()
        complaints = conn.execute(
            "SELECT COUNT(*) c FROM content_business WHERE user_id=? AND kind='complaint' AND status!='replied' AND date(created_at)>=?",
            (user["id"], since)).fetchone()["c"]
        return ok({"days": 7, "by_kind": {r["kind"]: r["c"] for r in rows},
                   "unreplied_complaints": complaints,
                   "alert_bn": "অভিযোগ বেশি হলে মালিককে জানানো হয়।" if complaints >= 3 else "",
                   "alert_en": "Many complaints — the owner should review them." if complaints >= 3 else ""})
    finally:
        conn.close()


def delete_business(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_business", params.get("id"))
        conn.execute("DELETE FROM content_business WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- 289 memes
MEME_BLOCK = ("ঘৃণা", "hate", "kill", "মেরে ফেল", "ধর্ষণ", "rape", "গালি")


def generate_meme(h, user, body, query, params):
    topic = clean_str(body.get("topic"), 200, required=True, name="topic")
    style = clean_enum(body.get("style"), ("light", "relatable", "motivational"), name="style", default="light")
    low = topic.lower()
    if any(w in low for w in MEME_BLOCK):
        raise ValueError("that topic could hurt someone — pick a kind, friendly topic")
    lang = user.get("lang") or "en"
    if lang == "bn":
        caps = {
            "light": "যখন %s নিয়ে ভাবি… আর সবাই বলে “আবার শুরু!” 😂" % topic,
            "relatable": "%s — আমি একা নই, তাই তো? 😅" % topic,
            "motivational": "%s নিয়ে ছোট শুরু, বড় স্বপ্ন! 💪" % topic,
        }
    else:
        caps = {
            "light": "When I think about %s… and everyone says “here we go again!” 😂" % topic,
            "relatable": "%s — I am not the only one, right? 😅" % topic,
            "motivational": "%s — small start, big dream! 💪" % topic,
        }
    caption = caps[style]
    image_url = clean_str(body.get("image_url"), 500, name="image_url") or None
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO content_memes (user_id, topic, caption, style, image_url) VALUES (?, ?, ?, ?, ?)",
            (user["id"], topic, caption, style, image_url))
        conn.commit()
        row = conn.execute("SELECT * FROM content_memes WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row),
                   "note_bn": "মিমের খসড়া মাত্র — আঘাতমূলক লেখা এড়ানো হয়েছে; অনুমোদন ছাড়া পোস্ট হবে না।",
                   "note_en": "Meme draft only — hurtful wording is avoided; nothing posts without approval."}, 201)
    finally:
        conn.close()


def list_memes(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _v3list(conn, user["id"], "content_memes", query)})
    finally:
        conn.close()


def delete_meme(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_memes", params.get("id"))
        conn.execute("DELETE FROM content_memes WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- 291 events
def list_content_events(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = _v3list(conn, user["id"], "content_events", query, order="event_date ASC")
        for r in rows:
            r["guests"] = conn.execute("SELECT COUNT(*) c FROM content_event_guests WHERE event_id=?",
                                       (r["id"],)).fetchone()["c"]
            r["yes"] = conn.execute("SELECT COUNT(*) c FROM content_event_guests WHERE event_id=? AND rsvp='yes'",
                                    (r["id"],)).fetchone()["c"]
        return ok({"items": rows})
    finally:
        conn.close()


def create_content_event(h, user, body, query, params):
    title = clean_str(body.get("title"), 200, required=True, name="title")
    event_date = clean_date(body.get("event_date"), name="event_date", required=True)
    event_time = clean_str(body.get("event_time"), 10, name="event_time") or None
    if event_time and not re.fullmatch(r"\d{2}:\d{2}", event_time):
        raise ValueError("event_time must be HH:MM")
    venue = clean_str(body.get("venue"), 200, name="venue")
    notes = clean_str(body.get("notes"), 1000, name="notes")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO content_events (user_id, title, event_date, event_time, venue, notes)"
            " VALUES (?, ?, ?, ?, ?, ?)", (user["id"], title, event_date, event_time, venue, notes))
        conn.commit()
        row = conn.execute("SELECT * FROM content_events WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def delete_content_event(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_events", params.get("id"))
        conn.execute("DELETE FROM content_events WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def add_event_guest(h, user, body, query, params):
    conn = db.get_conn()
    try:
        ev = _v3get(conn, user["id"], "content_events", params.get("id"))
        name = clean_str(body.get("name"), 100, required=True, name="name")
        rsvp = clean_enum(body.get("rsvp"), ("invited", "yes", "no", "maybe"), name="rsvp", default="invited")
        cur = conn.execute("INSERT INTO content_event_guests (event_id, name, rsvp) VALUES (?, ?, ?)",
                           (ev["id"], name, rsvp))
        conn.commit()
        row = conn.execute("SELECT * FROM content_event_guests WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def update_event_guest(h, user, body, query, params):
    conn = db.get_conn()
    try:
        ev = _v3get(conn, user["id"], "content_events", params.get("id"))
        gid = _v3id(params, "guest_id")
        grow = conn.execute("SELECT * FROM content_event_guests WHERE id=?", (gid,)).fetchone()
        if grow is None or grow["event_id"] != ev["id"]:
            raise LookupError("guest not found")
        rsvp = clean_enum(body.get("rsvp"), ("invited", "yes", "no", "maybe"), name="rsvp")
        conn.execute("UPDATE content_event_guests SET rsvp=? WHERE id=?", (rsvp, gid))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM content_event_guests WHERE id=?", (gid,)).fetchone())})
    finally:
        conn.close()


def event_invite_draft(h, user, body, query, params):
    conn = db.get_conn()
    try:
        ev = _v3get(conn, user["id"], "content_events", params.get("id"))
        lang = user.get("lang") or "en"
        text = ("🎉 আমন্ত্রণ: %s — %s %s, %s। আসবেন তো? জানাবেন!"
                if lang == "bn" else
                "🎉 You are invited: %s — %s %s, %s. Will you come? Let me know!") % (
                    ev["title"], ev["event_date"], ev["event_time"] or "", ev["venue"])
        return ok({"draft": text,
                   "note_bn": "আমন্ত্রণের খসড়া — অনুমোদন ছাড়া কাউকে পাঠানো হয় না।",
                   "note_en": "Invitation draft — sent to nobody without your approval."})
    finally:
        conn.close()


def event_thanks(h, user, body, query, params):
    conn = db.get_conn()
    try:
        ev = _v3get(conn, user["id"], "content_events", params.get("id"))
        lang = user.get("lang") or "en"
        guests = conn.execute("SELECT name FROM content_event_guests WHERE event_id=? AND rsvp='yes'",
                              (ev["id"],)).fetchall()
        names = ", ".join(g["name"] for g in guests[:10])
        text = ("“%s”-এ আসার জন্য সবাইকে ধন্যবাদ! %s" % (ev["title"], names)
                if lang == "bn" else
                "Thank you all for coming to “%s”! %s" % (ev["title"], names))
        return ok({"draft": text})
    finally:
        conn.close()


# ---------------------------------------------------------------- 292 copyright
FREE_LICENCES = ("own work", "public domain", "cc0", "cc-by", "cc-by-sa", "নিজের কাজ", "পাবলিক ডোমেইন")


def create_copyright_check(h, user, body, query, params):
    item = clean_str(body.get("item_name"), 200, required=True, name="item_name")
    kind = clean_enum(body.get("item_kind"), ("image", "music", "video", "text"), name="item_kind", default="image")
    source = clean_str(body.get("source"), 300, name="source")
    licence = clean_str(body.get("licence"), 200, name="licence")
    low = licence.lower()
    if not licence:
        verdict, notes = "unknown", "No licence stated — do not use commercially until the owner/licence is confirmed."
    elif any(f in low for f in FREE_LICENCES):
        verdict, notes = "likely_free", "Licence named as free to use — still credit the source as the licence requires."
    elif "all rights" in low or "copyrighted" in low:
        verdict, notes = "ask_permission", "Rights reserved — ask the owner for written permission before using."
    else:
        verdict, notes = "unknown", "Licence unclear — check the source page or ask the owner."
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO content_copyright (user_id, item_name, item_kind, source, licence, verdict, notes)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user["id"], item, kind, source, licence, verdict, notes))
        conn.commit()
        row = conn.execute("SELECT * FROM content_copyright WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row),
                   "note_bn": "এটি আইনি পরামর্শ নয় — সন্দেহ থাকলে মালিকের অনুমতি নিন।",
                   "note_en": "Not legal advice — when in doubt, get the owner's permission."}, 201)
    finally:
        conn.close()


def list_copyright(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _v3list(conn, user["id"], "content_copyright", query)})
    finally:
        conn.close()


def delete_copyright(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_copyright", params.get("id"))
        conn.execute("DELETE FROM content_copyright WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- 293 subtitles
def _make_srt(transcript):
    import re as _re
    lines = [s.strip() for s in _re.split(r"[।\n]+", transcript or "") if s.strip()]
    if not lines:
        # also split on '. '
        lines = [s.strip() for s in (transcript or "").split(". ") if s.strip()]
    out, t = [], 0
    for i, line in enumerate(lines[:200], 1):
        dur = max(2, min(8, len(line) // 8 + 2))
        out.append("%d\n%s --> %s\n%s\n" % (i, _srt_ts(t), _srt_ts(t + dur), line))
        t += dur + 1
    return "\n".join(out)


def _srt_ts(sec):
    return "%02d:%02d:%02d,%03d" % (sec // 3600, (sec % 3600) // 60, sec % 60, 0)


def create_subtitle(h, user, body, query, params):
    title = clean_str(body.get("video_title"), 200, required=True, name="video_title")
    transcript = clean_str(body.get("transcript"), 20000, required=True, name="transcript")
    lang_from = clean_enum(body.get("lang_from"), ("bn", "en"), name="lang_from", default="bn")
    lang_to = clean_enum(body.get("lang_to"), ("bn", "en"), name="lang_to", default="en")
    srt = _make_srt(transcript)
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO content_subtitles (user_id, video_title, lang_from, lang_to, transcript, srt)"
            " VALUES (?, ?, ?, ?, ?, ?)", (user["id"], title, lang_from, lang_to, transcript, srt))
        conn.commit()
        row = conn.execute("SELECT * FROM content_subtitles WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row),
                   "note_bn": "সাবটাইটেল আপনার লেখা ট্রান্সক্রিপ্ট থেকে বানানো — অডিও থেকে স্বয়ংক্রিয় লেখা এই অ্যাপে নেই।",
                   "note_en": "Subtitles are built from the transcript you typed — there is no automatic audio transcription in this app."}, 201)
    finally:
        conn.close()


def list_subtitles(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _v3list(conn, user["id"], "content_subtitles", query)})
    finally:
        conn.close()


def get_subtitle(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"item": _v3get(conn, user["id"], "content_subtitles", params.get("id"))})
    finally:
        conn.close()


def delete_subtitle(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_subtitles", params.get("id"))
        conn.execute("DELETE FROM content_subtitles WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- 296 collabs
def list_collabs(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _v3list(conn, user["id"], "content_collabs", query)})
    finally:
        conn.close()


def create_collab(h, user, body, query, params):
    partner = clean_str(body.get("partner"), 100, required=True, name="partner")
    title = clean_str(body.get("title"), 200, required=True, name="title")
    topic = clean_str(body.get("topic"), 300, name="topic")
    plan_date = clean_date(body.get("plan_date"), name="plan_date")
    lang = user.get("lang") or "en"
    plan = (_t("যৌথ পরিকল্পনা — “%s” (%s): ১) বিষয় ঠিক করুন, ২) দায়িত্ব ভাগ করুন — আপনি: চিত্রায়ণ, %s: সম্পাদনা, ৩) পোস্টের তারিখ %s, ৪) ক্যাপশন ও হ্যাশট্যাগ একসঙ্গে লিখুন।"
             % (title, topic, partner, plan_date or "—"),
             "Joint plan — “%s” (%s): 1) agree the topic, 2) split duties — you: filming, %s: editing, 3) post on %s, 4) write caption + hashtags together."
             % (title, topic, partner, plan_date or "—"), lang))
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO content_collabs (user_id, partner, title, topic, plan_date, plan_text)"
            " VALUES (?, ?, ?, ?, ?, ?)", (user["id"], partner, title, topic, plan_date, plan))
        conn.commit()
        row = conn.execute("SELECT * FROM content_collabs WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def update_collab(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_collabs", params.get("id"))
        status = clean_enum(body.get("status"), ("planning", "agreed", "done", "cancelled"), name="status")
        split_note = clean_str(body.get("split_note"), 1000, name="split_note")
        conn.execute("UPDATE content_collabs SET status=?, split_note=? WHERE id=?",
                     (status, split_note, row["id"]))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM content_collabs WHERE id=?", (row["id"],)).fetchone())})
    finally:
        conn.close()


def delete_collab(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_collabs", params.get("id"))
        conn.execute("DELETE FROM content_collabs WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- 297 blogs
def generate_blog(h, user, body, query, params):
    topic = clean_str(body.get("topic"), 200, required=True, name="topic")
    points = clean_str(body.get("points"), 2000, name="points")
    lang = user.get("lang") or "en"
    titles = [("%s নিয়ে ৫টি সহজ কথা" % topic) if lang == "bn" else ("5 simple thoughts on %s" % topic),
              ("%s — আমার অভিজ্ঞতা" % topic) if lang == "bn" else ("%s — my experience" % topic),
              ("কেন %s গুরুত্বপূর্ণ?" % topic) if lang == "bn" else ("Why %s matters" % topic)]
    pts = [p.strip() for p in (points or "").split(",") if p.strip()] or ([topic] if lang == "bn" else [topic])
    if lang == "bn":
        body_text = "ভূমিকা: %s নিয়ে আজকের লেখা।\n\n" % topic + "\n\n".join(
            "## %s\nএই বিষয়ে আমার ভাবনা লিখুন…" % p for p in pts[:5]) + "\n\nউপসংহার: আপনার মতামত কমেন্টে জানান।"
    else:
        body_text = "Intro: today's post about %s.\n\n" % topic + "\n\n".join(
            "## %s\nWrite your thoughts here…" % p for p in pts[:5]) + "\n\nConclusion: share your opinion in the comments."
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO content_blogs (user_id, title, topic, body, image_idea) VALUES (?, ?, ?, ?, ?)",
            (user["id"], titles[0], topic, body_text,
             ("“%s” বিষয়ের একটি ছবি" % topic) if lang == "bn" else ("A photo about “%s”" % topic)))
        conn.commit()
        row = conn.execute("SELECT * FROM content_blogs WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row), "title_options": titles,
                   "note_bn": "ব্লগের খসড়া — এডিট করে অনুমোদন দিলে তবেই প্রকাশের তালিকায় যাবে।",
                   "note_en": "Blog draft — edit and approve before it goes to publish."}, 201)
    finally:
        conn.close()


def list_blogs(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _v3list(conn, user["id"], "content_blogs", query)})
    finally:
        conn.close()


def update_blog(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_blogs", params.get("id"))
        sets, args = [], []
        if "title" in body:
            sets.append("title=?"); args.append(clean_str(body.get("title"), 200, required=True, name="title"))
        if "body" in body:
            sets.append("body=?"); args.append(clean_str(body.get("body"), 50000, name="body"))
        if "status" in body:
            sets.append("status=?"); args.append(clean_enum(body.get("status"), ("draft", "ready", "published"), name="status"))
        if not sets:
            raise ValueError("nothing to update")
        conn.execute("UPDATE content_blogs SET %s WHERE id=?" % ", ".join(sets), args + [row["id"]])
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM content_blogs WHERE id=?", (row["id"],)).fetchone())})
    finally:
        conn.close()


def delete_blog(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_blogs", params.get("id"))
        conn.execute("DELETE FROM content_blogs WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def delete_blog(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_blogs", params.get("id"))
        conn.execute("DELETE FROM content_blogs WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def publish_blog(h, user, body, query, params):
    """297 — publish a blog draft to your own in-app profile/feed.

    Only runs because you pressed Publish on a preview — never automatic.
    Publishing to Facebook/Instagram/Threads needs their own app and your
    tap there; this publishes inside this app only."""
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_blogs", params.get("id"))
        if row["status"] == "published":
            raise ValueError("this blog is already published")
        post_body = (row["title"] + "\n\n" + row["body"]).strip()
        cur = conn.execute("INSERT INTO posts (user_id, body, audience) VALUES (?, ?, ?)",
                           (user["id"], post_body, "public"))
        conn.execute("UPDATE content_blogs SET status='published' WHERE id=?", (row["id"],))
        audit_action(conn, user["id"], "content_blog_publish",
                     "published blog %s as post %s" % (row["id"], cur.lastrowid))
        conn.commit()
        post = conn.execute("SELECT * FROM posts WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"post": dict(post), "blog_id": row["id"],
                   "note_bn": "ব্লগটি আপনার নিজের প্রোফাইল/ফিডে প্রকাশ হয়েছে। অন্য প্ল্যাটফর্মে পোস্ট করতে সেখানে নিজে পোস্ট করুন।",
                   "note_en": "Blog published to your own profile/feed inside this app. To post it elsewhere, post it there yourself."})
    finally:
        conn.close()


# ---------------------------------------------------------------- 276 cross-post
CROSSPOST_PLATFORMS = ("facebook", "instagram", "threads", "tiktok", "youtube")


def _platform_variant(platform, text, hashtags):
    """Format one platform's variant. Truncation is honest: cut text is
    marked with '…' and the full text stays in the draft's source_text."""
    tags = (" " + hashtags) if hashtags else ""
    if platform == "facebook":
        return (text + tags)[:63206]
    if platform == "instagram":
        return (text[:2200] + ("\n\n" + hashtags if hashtags else ""))[:2200 + len(hashtags) + 2]
    if platform == "threads":
        body = text[:497] + ("…" if len(text) > 497 else "")
        return body + ((" " + hashtags) if len(body) + len(tags) <= 500 else "")
    if platform == "tiktok":
        hook = text[:150] + ("…" if len(text) > 150 else "")
        return (hook + tags)[:2200]
    if platform == "youtube":
        first = text.split("\n")[0].strip() or text[:100]
        title = first[:97] + ("…" if len(first) > 97 else "")
        return "TITLE: %s\n\n%s%s" % (title, text, tags)
    return text


def format_crosspost(h, user, body, query, params):
    """276 — one text -> one formatted draft per platform. Drafts only;
    nothing is posted. Approve a draft to queue it as a scheduled post,
    then Post Now publishes it inside this app."""
    text = clean_str(body.get("text"), 5000, required=True, name="text")
    hashtags = clean_str(body.get("hashtags"), 500, name="hashtags")
    plats = body.get("platforms")
    if plats is None:
        plats = list(CROSSPOST_PLATFORMS)
    if isinstance(plats, str):
        plats = [p.strip() for p in plats.split(",") if p.strip()]
    elif not isinstance(plats, list):
        # An int (or any non-list, non-text value) is not iterable —
        # without this it raised TypeError -> 500 (276-x-platforms-int).
        raise ValueError("platforms must be a list or comma-separated text")
    plats = [clean_enum(p, CROSSPOST_PLATFORMS, "platform") for p in plats]
    if not plats:
        raise ValueError("pick at least one platform")
    conn = db.get_conn()
    try:
        out = []
        for p in plats:
            variant = _platform_variant(p, text, hashtags)
            cur = conn.execute(
                "INSERT INTO content_crosspost_drafts (user_id, platform, body, hashtags,"
                " source_text) VALUES (?, ?, ?, ?, ?)",
                (user["id"], p, variant, hashtags, text))
            out.append(dict(conn.execute(
                "SELECT * FROM content_crosspost_drafts WHERE id=?",
                (cur.lastrowid,)).fetchone()))
        conn.commit()
        return ok({"drafts": out,
                   "note_bn": "প্রতিটি প্ল্যাটফর্মের খসড়া আলাদা — অনুমোদন দিলে শিডিউল হবে, পোস্ট হবে শুধু আপনার ট্যাপে। বাইরের প্ল্যাটফর্মে (ফেসবুক/ইনস্টাগ্রাম) এই অ্যাপ থেকে সরাসরি পোস্ট হয় না।",
                   "note_en": "One draft per platform — approving queues it as a scheduled post; it publishes only on your tap. This app cannot post directly to outside platforms (Facebook/Instagram)."}, 201)
    finally:
        conn.close()


def list_crosspost_drafts(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _v3list(conn, user["id"], "content_crosspost_drafts", query)})
    finally:
        conn.close()


def approve_crosspost_draft(h, user, body, query, params):
    """276 — approve a cross-post draft: it becomes a scheduled post
    (published inside this app by the existing post_publish executor at
    the time you choose, or by Post Now)."""
    when = _clean_dt(body.get("scheduled_for"))
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_crosspost_drafts", params.get("id"))
        if row["status"] == "approved":
            raise ValueError("already approved")
        cur = conn.execute(
            "INSERT INTO content_scheduled_posts (user_id, body, audience, scheduled_for)"
            " VALUES (?, ?, ?, ?)", (user["id"], row["body"], "public", when))
        schedule_job(conn, user["id"], "post_publish",
                     {"scheduled_post_id": cur.lastrowid, "body": row["body"],
                      "audience": "public"}, when + ":00", "once")
        conn.execute("UPDATE content_crosspost_drafts SET status='approved', scheduled_for=? WHERE id=?",
                     (when, row["id"]))
        audit_action(conn, user["id"], "content_crosspost_approve",
                     "approved %s cross-post draft %s" % (row["platform"], row["id"]))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM content_crosspost_drafts WHERE id=?",
                                             (row["id"],)).fetchone()),
                   "scheduled_post_id": cur.lastrowid})
    finally:
        conn.close()


def delete_crosspost_draft(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_crosspost_drafts", params.get("id"))
        conn.execute("DELETE FROM content_crosspost_drafts WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- 284 followers
FOLLOWER_PLATFORMS = ("facebook", "instagram", "tiktok", "youtube", "threads", "other")


def log_followers(h, user, body, query, params):
    """284 — log your follower count by hand (the app cannot read your
    accounts). One entry per platform per day; a repeat entry that day
    replaces the earlier one."""
    platform = clean_enum(body.get("platform"), FOLLOWER_PLATFORMS, "platform")
    count = clean_int(body.get("followers"), "followers", minimum=0, maximum=10 ** 9)
    day = clean_date(body.get("logged_date"), "logged_date") or datetime.now().strftime("%Y-%m-%d")
    conn = db.get_conn()
    try:
        conn.execute("DELETE FROM content_follower_log WHERE user_id=? AND platform=? AND logged_date=?",
                     (user["id"], platform, day))
        cur = conn.execute("INSERT INTO content_follower_log (user_id, platform, followers, logged_date)"
                           " VALUES (?, ?, ?, ?)", (user["id"], platform, count, day))
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM content_follower_log WHERE id=?",
                                             (cur.lastrowid,)).fetchone())}, 201)
    finally:
        conn.close()


def followers_report(h, user, body, query, params):
    """284 — weekly report from your own posts + your hand-logged follower
    counts: growth per platform, best post, most engaging hour, tips."""
    conn = db.get_conn()
    try:
        per_platform = {}
        for platform in FOLLOWER_PLATFORMS:
            rows = conn.execute("SELECT followers, logged_date FROM content_follower_log"
                                " WHERE user_id=? AND platform=? ORDER BY logged_date ASC",
                                (user["id"], platform)).fetchall()
            if rows:
                first, last = rows[0]["followers"], rows[-1]["followers"]
                per_platform[platform] = {
                    "first": first, "latest": last, "growth": last - first,
                    "growth_pct": round(100.0 * (last - first) / first, 1) if first else None,
                    "entries": len(rows), "first_date": rows[0]["logged_date"],
                    "latest_date": rows[-1]["logged_date"]}
        posts = conn.execute(
            "SELECT p.id, p.body, p.created_at,"
            " (SELECT COUNT(*) FROM likes WHERE post_id=p.id) AS likes,"
            " (SELECT COUNT(*) FROM comments WHERE post_id=p.id) AS comments"
            " FROM posts p WHERE p.user_id=? ORDER BY p.created_at DESC LIMIT 50",
            (user["id"],)).fetchall()
        posts = row_dicts(posts)
        for p in posts:
            p["engagement"] = (p.get("likes") or 0) + (p.get("comments") or 0)
        best = max(posts, key=lambda p: p["engagement"]) if posts else None
        by_hour = {}
        for p in posts:
            hr = (p.get("created_at") or "")[11:13]
            if hr:
                by_hour.setdefault(hr, 0)
                by_hour[hr] += p["engagement"]
        best_hour = max(by_hour, key=by_hour.get) if by_hour else None
        tips = []
        if best and best["engagement"]:
            tips.append("Your best post got %d reactions — make more like it: “%s”"
                        % (best["engagement"], (best["body"] or "")[:60]))
        if best_hour is not None:
            tips.append("Your most engaging hour is %s:00 — try posting then." % best_hour)
        if not per_platform:
            tips.append("Log your follower count once a week to see growth here.")
        return ok({"per_platform": per_platform, "best_post": best,
                   "best_hour": best_hour, "tips": tips,
                   "note_bn": "ফলোয়ার সংখ্যা আপনার নিজের হাতে লেখা — অ্যাপ আপনার অ্যাকাউন্ট পড়ে না।",
                   "note_en": "Follower counts are hand-logged by you — the app never reads your accounts."})
    finally:
        conn.close()


# ---------------------------------------------------------------- 294 trending
def trending_topics(h, user, body, query, params):
    """294 — what the world is reading right now, from Wikimedia's free
    most-read API (yesterday's English Wikipedia). If it is unreachable,
    says so honestly and falls back to your curated hashtag suggestions."""
    yday = (datetime.now() - timedelta(days=1)).strftime("%Y/%m/%d")
    url = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/top/"
           "en.wikipedia/all-access/%s" % yday)
    try:
        req = _urlreq.Request(url, headers={"User-Agent": "PersonalLifeAIAgent/1.0"})
        with _urlreq.urlopen(req, timeout=6) as resp:
            data = _json.loads(resp.read().decode("utf-8", "replace"))
        arts = data["items"][0]["articles"][:10]
        items = [{"title": a["article"].replace("_", " "), "views": a["views"]}
                 for a in arts]
        return ok({"date": yday.replace("/", "-"), "live_available": True,
                   "source": "Wikimedia Pageviews API (en.wikipedia most-read)",
                   "items": items,
                   "note_bn": "গতকালের সবচেয়ে পড়া উইকিপিডিয়া পাতা — লাইভ ট্রেন্ড নয়, তবে আসল তথ্য।",
                   "note_en": "Yesterday's most-read Wikipedia pages — real data, not a live trend feed."})
    except Exception:
        key = detect_topic((query.get("topic") or [""])[0] or "general")
        return ok({"date": yday.replace("/", "-"), "live_available": False,
                   "source": None,
                   "items": [],
                   "fallback_hashtags": HASHTAGS.get(key, HASHTAGS.get("general", [])),
                   "note_bn": "উইকিমিডিয়া এখন পৌঁছানো যাচ্ছে না — তাই নিচে আপনার বিষয়ের সাজানো হ্যাশট্যাগ দেওয়া হলো।",
                   "note_en": "Wikimedia is unreachable right now — showing curated hashtags for your topic instead."})


def ranked_hashtags(h, user, body, query, params):
    """294 — hashtags ranked by how often YOU used them in your own posts,
    blogs and scheduled posts."""
    conn = db.get_conn()
    try:
        texts = []
        for tbl, col in (("posts", "body"), ("content_blogs", "body"),
                         ("content_scheduled_posts", "body")):
            try:
                rows = conn.execute("SELECT %s FROM %s WHERE user_id=?" % (col, tbl),
                                    (user["id"],)).fetchall()
                texts.extend(r[0] or "" for r in rows)
            except Exception:
                continue
        counts = {}
        for t in texts:
            for tag in re.findall(r"#([\w\u0980-\u09FF]+)", t or ""):
                counts[tag.lower()] = counts.get(tag.lower(), 0) + 1
        ranked = [{"hashtag": "#" + k, "uses": v}
                  for k, v in sorted(counts.items(), key=lambda kv: -kv[1])[:20]]
        return ok({"ranked": ranked,
                   "note_bn": "শুধু আপনার নিজের লেখা থেকে গোনা — বাইরের ট্রেন্ড নয়।",
                   "note_en": "Counted only from your own writing — not outside trends."})
    finally:
        conn.close()


# ---------------------------------------------------------------- 298 podcasts
def generate_podcast(h, user, body, query, params):
    topic = clean_str(body.get("topic"), 200, required=True, name="topic")
    guest = clean_str(body.get("guest"), 100, name="guest")
    ep = clean_int(body.get("episode_no"), "episode_no", minimum=1, maximum=10000, default=1)
    lang = user.get("lang") or "en"
    if lang == "bn":
        title = "পর্ব %d: %s" % (ep, topic)
        script = ("[শুরু] স্বাগতম! আজকের বিষয়: %s।\n[পরিচয়] %s\n[প্রশ্ন ১] %s নিয়ে আপনার প্রথম ভাবনা কী?\n"
                  "[প্রশ্ন ২] শ্রোতাদের জন্য একটি ব্যবহারিক টিপস কী?\n[প্রশ্ন ৩] %s নিয়ে সবচেয়ে বড় ভুল ধারণা কী?\n"
                  "[শেষ] ধন্যবাদ! পরের পর্বে দেখা হবে।" % (topic, ("অতিথি: " + guest) if guest else "একক পর্ব", topic, topic))
    else:
        title = "Episode %d: %s" % (ep, topic)
        script = ("[Intro] Welcome! Today's topic: %s.\n[Guest] %s\n[Q1] What is your first thought about %s?\n"
                  "[Q2] One practical tip for listeners?\n[Q3] What is the biggest myth about %s?\n"
                  "[Outro] Thank you! See you next episode." % (topic, ("Guest: " + guest) if guest else "Solo episode", topic, topic))
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO content_podcasts (user_id, title, topic, episode_no, script) VALUES (?, ?, ?, ?, ?)",
            (user["id"], title, topic, ep, script))
        conn.commit()
        row = conn.execute("SELECT * FROM content_podcasts WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def list_podcasts(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _v3list(conn, user["id"], "content_podcasts", query)})
    finally:
        conn.close()


def update_podcast(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_podcasts", params.get("id"))
        sets, args = [], []
        if "script" in body:
            sets.append("script=?"); args.append(clean_str(body.get("script"), 50000, name="script"))
        if "status" in body:
            sets.append("status=?"); args.append(clean_enum(body.get("status"), ("draft", "recorded", "published"), name="status"))
        if not sets:
            raise ValueError("nothing to update")
        conn.execute("UPDATE content_podcasts SET %s WHERE id=?" % ", ".join(sets), args + [row["id"]])
        conn.commit()
        return ok({"item": dict(conn.execute("SELECT * FROM content_podcasts WHERE id=?", (row["id"],)).fetchone())})
    finally:
        conn.close()


def delete_podcast(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_podcasts", params.get("id"))
        conn.execute("DELETE FROM content_podcasts WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- 299 reputation
REP_KINDS = ("positive", "negative", "incorrect", "fake_account", "other")


def list_reputation(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _v3list(conn, user["id"], "content_reputation", query),
                   "note_bn": "অনলাইনে আপনার নাম খোঁজা এখানে স্বয়ংক্রিয় নয় — যা দেখেছেন, তা নিজে লিখে রাখুন।",
                   "note_en": "Searching the web for your name is not automatic here — log what you find yourself."})
    finally:
        conn.close()


def create_reputation(h, user, body, query, params):
    platform = clean_str(body.get("platform"), 100, required=True, name="platform")
    mention = clean_str(body.get("mention"), 2000, required=True, name="mention")
    kind = clean_enum(body.get("kind"), REP_KINDS, name="kind", default="other")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO content_reputation (user_id, platform, mention, kind) VALUES (?, ?, ?, ?)",
            (user["id"], platform, mention, kind))
        conn.commit()
        row = conn.execute("SELECT * FROM content_reputation WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def reputation_draft(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_reputation", params.get("id"))
        lang = user.get("lang") or "en"
        drafts = {
            "positive": ("ধন্যবাদ! আপনার ভালো কথার জন্য কৃতজ্ঞ।" if lang == "bn" else "Thank you! I appreciate your kind words."),
            "negative": ("আপনার মতামতের জন্য ধন্যবাদ। বিষয়টি দেখছি — বিস্তারিত জানালে সাহায্য করতে পারব।" if lang == "bn" else "Thanks for your feedback. I am looking into it — more detail would help me fix it."),
            "incorrect": ("দুঃখিত, এই তথ্যটি সঠিক নয় — সঠিক তথ্য হলো: [এখানে লিখুন]।" if lang == "bn" else "Sorry, this information is not correct — the correct information is: [write here]."),
            "fake_account": ("এই অ্যাকাউন্টটি আমার নয় — অনুগ্রহ করে রিপোর্ট করুন।" if lang == "bn" else "This account is not mine — please report it."),
            "other": ("ধন্যবাদ!" if lang == "bn" else "Thank you!"),
        }
        draft = drafts[row["kind"]]
        conn.execute("UPDATE content_reputation SET draft_reply=? WHERE id=?", (draft, row["id"]))
        conn.commit()
        return ok({"draft": draft})
    finally:
        conn.close()


def delete_reputation(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_reputation", params.get("id"))
        conn.execute("DELETE FROM content_reputation WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def list_profiles(h, user, body, query, params):
    conn = db.get_conn()
    try:
        rows = _v3list(conn, user["id"], "content_profiles", query)
        bios = {r["bio"] for r in rows if r["bio"]}
        consistent = len(bios) <= 1
        return ok({"items": rows, "bios_consistent": consistent,
                   "note_bn": "সব প্রোফাইলের বায়ো একরকম থাকলে ভালো — পার্থক্য থাকলে এখানে দেখাবে।",
                   "note_en": "Keeping the same bio everywhere is best — differences show up here."})
    finally:
        conn.close()


def create_profile(h, user, body, query, params):
    platform = clean_str(body.get("platform"), 100, required=True, name="platform")
    handle = clean_str(body.get("handle"), 100, name="handle")
    bio = clean_str(body.get("bio"), 500, name="bio")
    conn = db.get_conn()
    try:
        conn.execute(
            "INSERT INTO content_profiles (user_id, platform, handle, bio) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(user_id, platform) DO UPDATE SET handle=excluded.handle, bio=excluded.bio",
            (user["id"], platform, handle, bio))
        conn.commit()
        row = conn.execute("SELECT * FROM content_profiles WHERE user_id=? AND platform=?",
                           (user["id"], platform)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def delete_profile(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_profiles", params.get("id"))
        conn.execute("DELETE FROM content_profiles WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


# ---------------------------------------------------------------- 300 earnings
def list_earnings(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _v3list(conn, user["id"], "content_earnings", query, order="month DESC, id DESC")})
    finally:
        conn.close()


def create_earning(h, user, body, query, params):
    platform = clean_str(body.get("platform"), 100, required=True, name="platform")
    month = clean_str(body.get("month"), 7, required=True, name="month")
    if not re.fullmatch(r"\d{4}-\d{2}", month):
        raise ValueError("month must be YYYY-MM")
    amount = clean_float(body.get("amount"), "amount", minimum=0, maximum=1000000000, default=0)
    expense = clean_float(body.get("expense"), "expense", minimum=0, maximum=1000000000, default=0)
    topic = clean_str(body.get("topic"), 200, name="topic")
    sponsor = clean_str(body.get("sponsor"), 200, name="sponsor")
    note = clean_str(body.get("note"), 500, name="note")
    conn = db.get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO content_earnings (user_id, platform, month, amount, expense, topic, sponsor, note)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (user["id"], platform, month, amount, expense, topic, sponsor, note))
        conn.commit()
        row = conn.execute("SELECT * FROM content_earnings WHERE id=?", (cur.lastrowid,)).fetchone()
        return ok({"item": dict(row)}, 201)
    finally:
        conn.close()


def delete_earning(h, user, body, query, params):
    conn = db.get_conn()
    try:
        row = _v3get(conn, user["id"], "content_earnings", params.get("id"))
        conn.execute("DELETE FROM content_earnings WHERE id=?", (row["id"],))
        conn.commit()
        return ok({"deleted": True})
    finally:
        conn.close()


def earnings_report(h, user, body, query, params):
    month = (query.get("month") or [""])[0]
    conn = db.get_conn()
    try:
        args, where = [user["id"]], ""
        if month:
            if not re.fullmatch(r"\d{4}-\d{2}", month):
                raise ValueError("month must be YYYY-MM")
            where = " AND month=?"; args.append(month)
        rows = conn.execute(
            "SELECT platform, SUM(amount) AS income, SUM(expense) AS expense, COUNT(*) AS n"
            " FROM content_earnings WHERE user_id=? %s GROUP BY platform ORDER BY income DESC" % where,
            args).fetchall()
        by_topic = conn.execute(
            "SELECT topic, SUM(amount) AS income FROM content_earnings WHERE user_id=? %s AND topic<>'' GROUP BY topic ORDER BY income DESC" % where,
            args).fetchall()
        total_in = sum(r["income"] or 0 for r in rows)
        total_ex = sum(r["expense"] or 0 for r in rows)
        return ok({"month": month or "all", "by_platform": row_dicts(rows),
                   "by_topic": row_dicts(by_topic),
                   "total_income": total_in, "total_expense": total_ex,
                   "profit": total_in - total_ex,
                   "note_bn": "আপনার নিজের লেখা আয়ের হিসাব — প্ল্যাটফর্ম থেকে স্বয়ংক্রিয়ভাবে আসে না।",
                   "note_en": "From income you entered yourself — not fetched from any platform."})
    finally:
        conn.close()


# ---------------------------------------------------------------- alerts + jobs
def list_alerts(h, user, body, query, params):
    conn = db.get_conn()
    try:
        return ok({"items": _v3list(conn, user["id"], "content_alerts", query)})
    finally:
        conn.close()


def list_jobs(h, user, body, query, params):
    conn = db.get_conn()
    try:
        from modules._common import SCHEDULER_JOBS_DDL as _DDL
        conn.execute(_DDL)
        rows = conn.execute(
            "SELECT * FROM scheduler_jobs WHERE user_id=? ORDER BY run_at ASC LIMIT 100",
            (user["id"],)).fetchall()
        return ok({"items": row_dicts(rows),
                   "note_bn": "শিডিউলার শুধু সার্ভার চলা অবস্থায় কাজ করে; সার্ভার বন্ধ থাকলে নির্ধারিত কাজ পরের চালুতে হবে।",
                   "note_en": "The scheduler only runs while the server is running; due jobs run on the next start if it was off."})
    finally:
        conn.close()


def cancel_job(h, user, body, query, params):
    conn = db.get_conn()
    try:
        from modules._common import SCHEDULER_JOBS_DDL as _DDL
        conn.execute(_DDL)
        jid = _v3id(params)
        row = conn.execute("SELECT * FROM scheduler_jobs WHERE id=?", (jid,)).fetchone()
        if row is None:
            raise LookupError("not found")
        if dict(row)["user_id"] != user["id"]:
            raise PermissionError("not yours")
        conn.execute("UPDATE scheduler_jobs SET status='cancelled' WHERE id=?", (jid,))
        conn.commit()
        return ok({"cancelled": True})
    finally:
        conn.close()


V3_ROUTES = [
    ("GET", "/api/v2/content/comments", "list_comments"),
    ("GET", "/api/v2/content/comments/from-posts", "comments_from_posts"),
    ("POST", "/api/v2/content/comments", "create_comment"),
    ("POST", "/api/v2/content/comments/{id}/draft", "draft_comment_reply"),
    ("POST", "/api/v2/content/comments/{id}/reply", "reply_comment"),
    ("DELETE", "/api/v2/content/comments/{id}", "delete_comment"),
    ("GET", "/api/v2/content/greetings", "list_greetings"),
    ("GET", "/api/v2/content/greetings/upcoming", "upcoming_greetings"),
    ("POST", "/api/v2/content/greetings", "create_greeting"),
    ("POST", "/api/v2/content/greetings/{id}/schedule", "schedule_greeting"),
    ("DELETE", "/api/v2/content/greetings/{id}", "delete_greeting"),
    ("GET", "/api/v2/content/groups", "group_overview"),
    ("GET", "/api/v2/content/groups/{id}/rules", "list_group_rules"),
    ("POST", "/api/v2/content/groups/{id}/rules", "create_group_rule"),
    ("DELETE", "/api/v2/content/groups/rules/{rule_id}", "delete_group_rule"),
    ("GET", "/api/v2/content/groups/{id}/topics", "list_group_topics"),
    ("POST", "/api/v2/content/groups/{id}/topics", "create_group_topic"),
    ("GET", "/api/v2/content/groups/{id}/flags", "list_group_flags"),
    ("POST", "/api/v2/content/groups/{id}/flags", "create_group_flag"),
    ("PUT", "/api/v2/content/groups/flags/{flag_id}", "update_group_flag"),
    ("GET", "/api/v2/content/inbox", "list_inbox"),
    ("POST", "/api/v2/content/inbox", "create_inbox"),
    ("POST", "/api/v2/content/inbox/{id}/draft", "inbox_draft"),
    ("POST", "/api/v2/content/inbox/{id}/reply", "inbox_reply"),
    ("DELETE", "/api/v2/content/inbox/{id}", "delete_inbox"),
    ("POST", "/api/v2/content/factcheck", "create_factcheck"),
    ("GET", "/api/v2/content/factchecks", "list_factchecks"),
    ("GET", "/api/v2/content/factchecks/{id}", "get_factcheck"),
    ("DELETE", "/api/v2/content/factchecks/{id}", "delete_factcheck"),
    ("GET", "/api/v2/content/live", "list_live_plans"),
    ("POST", "/api/v2/content/live", "create_live_plan"),
    ("PUT", "/api/v2/content/live/{id}", "update_live_plan"),
    ("DELETE", "/api/v2/content/live/{id}", "delete_live_plan"),
    ("POST", "/api/v2/content/live/{id}/questions", "add_live_question"),
    ("POST", "/api/v2/content/live/questions/{qid}/answer", "answer_live_question"),
    ("POST", "/api/v2/content/live/{id}/announce", "live_announce"),
    ("POST", "/api/v2/content/live/{id}/summary", "live_summary"),
    ("POST", "/api/v2/content/usage", "log_usage"),
    ("GET", "/api/v2/content/usage", "list_usage"),
    ("GET", "/api/v2/content/usage/report", "usage_report"),
    ("POST", "/api/v2/content/usage/limits", "set_usage_limit"),
    ("GET", "/api/v2/content/usage/limits", "list_usage_limits"),
    ("DELETE", "/api/v2/content/usage/limits/{id}", "delete_usage_limit"),
    ("GET", "/api/v2/content/business", "list_business"),
    ("POST", "/api/v2/content/business", "create_business"),
    ("POST", "/api/v2/content/business/{id}/draft", "business_draft"),
    ("POST", "/api/v2/content/business/{id}/reply", "business_reply"),
    ("GET", "/api/v2/content/business/report", "business_report"),
    ("DELETE", "/api/v2/content/business/{id}", "delete_business"),
    ("POST", "/api/v2/content/memes", "generate_meme"),
    ("GET", "/api/v2/content/memes", "list_memes"),
    ("DELETE", "/api/v2/content/memes/{id}", "delete_meme"),
    ("GET", "/api/v2/content/events", "list_content_events"),
    ("POST", "/api/v2/content/events", "create_content_event"),
    ("DELETE", "/api/v2/content/events/{id}", "delete_content_event"),
    ("POST", "/api/v2/content/events/{id}/guests", "add_event_guest"),
    ("PUT", "/api/v2/content/events/{id}/guests/{guest_id}", "update_event_guest"),
    ("POST", "/api/v2/content/events/{id}/invite", "event_invite_draft"),
    ("POST", "/api/v2/content/events/{id}/thanks", "event_thanks"),
    ("POST", "/api/v2/content/copyright", "create_copyright_check"),
    ("GET", "/api/v2/content/copyright", "list_copyright"),
    ("DELETE", "/api/v2/content/copyright/{id}", "delete_copyright"),
    ("POST", "/api/v2/content/subtitles", "create_subtitle"),
    ("GET", "/api/v2/content/subtitles", "list_subtitles"),
    ("GET", "/api/v2/content/subtitles/{id}", "get_subtitle"),
    ("DELETE", "/api/v2/content/subtitles/{id}", "delete_subtitle"),
    ("GET", "/api/v2/content/collabs", "list_collabs"),
    ("POST", "/api/v2/content/collabs", "create_collab"),
    ("PUT", "/api/v2/content/collabs/{id}", "update_collab"),
    ("DELETE", "/api/v2/content/collabs/{id}", "delete_collab"),
    ("GET", "/api/v2/content/blogs", "list_blogs"),
    ("POST", "/api/v2/content/blogs", "generate_blog"),
    ("PUT", "/api/v2/content/blogs/{id}", "update_blog"),
    ("DELETE", "/api/v2/content/blogs/{id}", "delete_blog"),
    ("GET", "/api/v2/content/podcasts", "list_podcasts"),
    ("POST", "/api/v2/content/podcasts", "generate_podcast"),
    ("PUT", "/api/v2/content/podcasts/{id}", "update_podcast"),
    ("DELETE", "/api/v2/content/podcasts/{id}", "delete_podcast"),
    ("GET", "/api/v2/content/reputation", "list_reputation"),
    ("POST", "/api/v2/content/reputation", "create_reputation"),
    ("POST", "/api/v2/content/reputation/{id}/draft", "reputation_draft"),
    ("DELETE", "/api/v2/content/reputation/{id}", "delete_reputation"),
    ("GET", "/api/v2/content/profiles", "list_profiles"),
    ("POST", "/api/v2/content/profiles", "create_profile"),
    ("DELETE", "/api/v2/content/profiles/{id}", "delete_profile"),
    ("GET", "/api/v2/content/earnings", "list_earnings"),
    ("POST", "/api/v2/content/earnings", "create_earning"),
    ("GET", "/api/v2/content/earnings/report", "earnings_report"),
    ("DELETE", "/api/v2/content/earnings/{id}", "delete_earning"),
    ("GET", "/api/v2/content/alerts", "list_alerts"),
    ("GET", "/api/v2/content/jobs", "list_jobs"),
    ("DELETE", "/api/v2/content/jobs/{id}", "cancel_job"),
    # --- 276 cross-post drafts ---
    ("POST", "/api/v2/content/crosspost/format", "format_crosspost"),
    ("GET", "/api/v2/content/crosspost/drafts", "list_crosspost_drafts"),
    ("POST", "/api/v2/content/crosspost/drafts/{id}/approve", "approve_crosspost_draft"),
    ("DELETE", "/api/v2/content/crosspost/drafts/{id}", "delete_crosspost_draft"),
    # --- 284 follower log + report ---
    ("POST", "/api/v2/content/followers/log", "log_followers"),
    ("GET", "/api/v2/content/followers/report", "followers_report"),
    # --- 294 trending + hashtag ranking ---
    ("GET", "/api/v2/content/trending", "trending_topics"),
    ("GET", "/api/v2/content/hashtags/ranked", "ranked_hashtags"),
    # --- 297 blog publish ---
    ("POST", "/api/v2/content/blogs/{id}/publish", "publish_blog"),
]
ROUTES.extend(V3_ROUTES)


# ---------------------------------------------------------------- v3 AI intents
def ai_comment_reply(conn, user_id, message, lang):
    m = re.search(r"[“\"'](.+?)[”\"']", message)
    text = m.group(1) if m else message
    for w in ("reply to comment", "comment reply", "মন্তব্যের উত্তর", "উত্তর দাও"):
        text = text.replace(w, "").strip(" :")
    if len(text) < 2:
        return None
    kind, _ = _classify_comment(text)
    draft = "" if kind == "spam" else _comment_draft(kind, "", lang)
    if kind == "spam":
        return {"intent": "content_comment_reply",
                "reply": _t("এই মন্তব্যটি স্প্যামের মতো — উত্তর না দিয়ে লুকিয়ে রাখাই ভালো।",
                            "This comment looks like spam — better to hide it than reply.", lang),
                "sources": [], "preview": None}
    return {"intent": "content_comment_reply",
            "reply": _t("উত্তরের খসড়া:\n“%s”\nঅনুমোদন দিলে সংরক্ষণ হবে।" % draft,
                        "Reply draft:\n“%s”\nApproving saves it." % draft, lang),
            "sources": [],
            "preview": {"kind": "content_comment_reply", "summary": "Comment reply draft",
                        "payload": {"comment_text": text, "reply": draft}}}


def ai_greeting_draft(conn, user_id, message, lang):
    m = re.search(r"(birthday|জন্মদিন)", message, re.I)
    if not m:
        return None
    name = re.sub(r"(?i)\b(birthday greeting for|birthday greeting|birthday wish for|birthday wish|wish happy birthday|birthday post for|birthday post|জন্মদিনের শুভেচ্ছা|জন্মদিনের পোস্ট|happy birthday)\b", "", message).strip(" :,-")
    if len(name) < 2:
        name = _t("বন্ধু", "friend", lang)
    # A birthday wish for a KNOWN family contact is a greeting CARD
    # (mod_family card_draft), not a social-media greeting post: yield
    # so the dispatcher falls through to it (303/304/313). A wish for
    # someone who is not a family contact still gets the post draft.
    try:
        known = conn.execute(
            "SELECT 1 FROM family_contacts WHERE user_id=? AND lower(name)=lower(?)",
            (user_id, name)).fetchone()
    except Exception:
        known = None
    if known:
        return None
    draft = _greeting_text(name, "birthday", lang)
    return {"intent": "content_greeting_draft",
            "reply": _t("শুভেচ্ছা পোস্টের খসড়া:\n“%s”\nঅনুমোদন দিলে খসড়া হিসেবে সংরক্ষণ হবে — পোস্ট হবে না।" % draft,
                        "Greeting post draft:\n“%s”\nApproving saves it as a draft — nothing is posted." % draft, lang),
            "sources": [],
            "preview": {"kind": "content_greeting_create", "summary": "Birthday greeting draft for %s" % name,
                        "payload": {"friend_name": name, "occasion": "birthday",
                                    "occ_date": datetime.now().date().isoformat()}}}


def ai_factcheck(conn, user_id, message, lang):
    claim = re.sub(r"(?i)\b(is this true|check this news|ভুয়া খবর|যাচাই করো|is this fake)\b", "", message).strip(" :,-?")
    if len(claim) < 5:
        return {"intent": "content_factcheck",
                "reply": _t("কোন খবরটি যাচাই করব? খবরটি ও তার উৎস (যদি থাকে) লিখুন।",
                            "Which news should I check? Paste the claim and its source if you have one.", lang),
                "sources": [], "preview": None}
    verdict, reasons = _factcheck(claim, "", "", None, "other")
    return {"intent": "content_factcheck",
            "reply": _t("স্থানীয় যাচাই-তালিকা (লাইভ ফ্যাক্ট-চেক নয়): ফল — %s। কারণ: %s। শেয়ার করার আগে উৎস ও তারিখ মিলিয়ে নিন।"
                        % (verdict, reasons),
                        "Local checklist (not a live fact-check): result — %s. Reasons: %s. Check the source and date before sharing."
                        % (verdict, reasons), lang),
            "sources": [], "preview": None}


AI_INTENTS += [
    {"name": "content_comment_reply", "bn": ["মন্তব্যের উত্তর"], "en": ["reply to comment", "comment reply"], "fn": "ai_comment_reply"},
    {"name": "content_greeting_draft", "bn": ["জন্মদিনের শুভেচ্ছা"], "en": ["birthday greeting for", "birthday wish for", "wish happy birthday"], "fn": "ai_greeting_draft"},
    {"name": "content_factcheck", "bn": ["ভুয়া খবর", "যাচাই করো"], "en": ["is this true", "check this news", "is this fake"], "fn": "ai_factcheck"},
]


def execute_comment_reply(conn, user, payload):
    text = clean_str(payload.get("comment_text"), 2000, required=True, name="comment_text")
    reply = clean_str(payload.get("reply"), 2000, required=True, name="reply")
    kind, flagged = _classify_comment(text)
    cur = conn.execute(
        "INSERT INTO content_comments (user_id, commenter, comment_text, kind, flagged, reply_draft, reply_sent, status)"
        " VALUES (?, '', ?, ?, ?, ?, ?, 'replied')",
        (user["id"], text, kind, flagged, reply, reply))
    return {"comment_id": cur.lastrowid, "reply": reply}


def execute_greeting_create(conn, user, payload):
    name = clean_str(payload.get("friend_name"), 100, required=True, name="friend_name")
    occasion = clean_enum(payload.get("occasion"), GREET_OCCASIONS, name="occasion", default="birthday")
    occ_date = clean_date(payload.get("occ_date"), name="occ_date", required=True)
    lang = user.get("lang") or "en"
    draft = _greeting_text(name, occasion, lang)
    cur = conn.execute(
        "INSERT INTO content_greetings (user_id, friend_name, occasion, occ_date, draft)"
        " VALUES (?, ?, ?, ?, ?)", (user["id"], name, occasion, occ_date, draft))
    return {"greeting_id": cur.lastrowid, "draft": draft}


PREVIEW_EXECUTORS.update({
    "content_comment_reply": execute_comment_reply,
    "content_greeting_create": execute_greeting_create,
})


# ---------------------------------------------------------------- v3 scheduled actions
def execute_post_publish(conn, user, payload):
    """Publish a user-approved scheduled post. payload: {scheduled_post_id?,
    body, audience, group_id, image_url}. The scheduled_post_id path only
    publishes a row the user already approved at scheduling time."""
    sid = payload.get("scheduled_post_id")
    if sid is not None:
        try:
            sid = int(sid)
        except (TypeError, ValueError):
            raise ValueError("invalid scheduled_post_id")
        row = conn.execute("SELECT * FROM content_scheduled_posts WHERE id=?", (sid,)).fetchone()
        if row is None:
            raise LookupError("scheduled post not found")
        d = dict(row)
        if d["user_id"] != user["id"]:
            raise PermissionError("not yours")
        if d["status"] != "scheduled":
            return {"already": d["status"], "post_id": d.get("post_id")}
        body = d["body"]; audience = d["audience"]
    else:
        body = clean_str(payload.get("body"), 5000, required=True, name="body")
        audience = clean_enum(payload.get("audience"), AUDIENCES, name="audience", default="public")
    group_id = payload.get("group_id")
    if group_id is not None:
        group_id = clean_int(group_id, "group_id")
        g = conn.execute("SELECT * FROM groups WHERE id=?", (group_id,)).fetchone()
        if g is None or dict(g)["owner_id"] != user["id"]:
            raise PermissionError("group not yours")
    image_url = clean_str(payload.get("image_url"), 500, name="image_url") or None
    cur = conn.execute(
        "INSERT INTO posts (user_id, body, image_url, audience, group_id) VALUES (?, ?, ?, ?, ?)",
        (user["id"], body, image_url, audience, group_id))
    post_id = cur.lastrowid
    if sid is not None:
        conn.execute("UPDATE content_scheduled_posts SET status='posted', post_id=? WHERE id=?",
                     (post_id, sid))
    audit_action(conn, user["id"], "scheduler_post_publish", "post %s" % post_id)
    conn.commit()
    return {"post_id": post_id, "scheduled_post_id": sid}


def execute_birthday_alert(conn, user, payload):
    name = clean_str(payload.get("friend_name"), 100, required=True, name="friend_name")
    occasion = clean_str(payload.get("occasion"), 50, name="occasion") or "birthday"
    occ_date = clean_str(payload.get("occ_date"), 20, name="occ_date") or ""
    title = "🎂 %s — %s" % (name, occasion)
    body = ("Today is %s's %s (%s). Your greeting draft is ready in Content → Greetings."
            % (name, occasion, occ_date))
    conn.execute("INSERT INTO content_alerts (user_id, kind, title, body) VALUES (?, 'birthday_alert', ?, ?)",
                 (user["id"], title, body))
    audit_action(conn, user["id"], "scheduler_birthday_alert", title)
    conn.commit()
    return {"alert": title}


def execute_daily_digest(conn, user, payload):
    text = clean_str(payload.get("text"), 2000, name="text")
    if not text:
        sched = conn.execute(
            "SELECT COUNT(*) c FROM content_scheduled_posts WHERE user_id=? AND status='scheduled'",
            (user["id"],)).fetchone()["c"]
        greet = conn.execute(
            "SELECT COUNT(*) c FROM content_greetings WHERE user_id=? AND status='draft'",
            (user["id"],)).fetchone()["c"]
        text = "Daily digest: %d scheduled post(s), %d greeting draft(s) waiting." % (sched, greet)
    conn.execute("INSERT INTO content_alerts (user_id, kind, title, body) VALUES (?, 'daily_digest', 'Daily digest', ?)",
                 (user["id"], text))
    audit_action(conn, user["id"], "scheduler_daily_digest", text[:200])
    conn.commit()
    return {"digest": text}


SCHEDULED_ACTIONS = {
    "post_publish": execute_post_publish,
    "birthday_alert": execute_birthday_alert,
    "daily_digest": execute_daily_digest,
}
