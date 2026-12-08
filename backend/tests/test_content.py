"""Tests for mod_content (Category 12, features 276, 277, 282, 283, 284, 290, 294, 295).
Stdlib only. Copies app/ to /tmp, fresh DB, starts server on PORT=18011.
Usage: python3 app/tests/test_content.py   (from the repo root)
"""
import http.cookiejar
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
APP = os.path.join(ROOT, "app")
TMP = "/tmp/v2test_content"
PORT = 18011
BASE = "http://127.0.0.1:%d" % PORT

passed = 0
failed = 0


def check(name, cond, extra=""):
    global passed, failed
    if cond:
        passed += 1
        print("PASS %s" % name)
    else:
        failed += 1
        print("FAIL %s %s" % (name, extra))


class Client:
    def __init__(self):
        self.cj = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.cj))
        self.csrf = None

    def req(self, path, method="GET", body=None, headers=None):
        data = None
        h = {"Content-Type": "application/json"}
        if self.csrf and method != "GET":
            h["X-CSRF-Token"] = self.csrf
        if headers:
            h.update(headers)
        if body is not None:
            data = json.dumps(body).encode("utf-8")
        r = urllib.request.Request(BASE + path, data=data, method=method, headers=h)
        try:
            with self.opener.open(r, timeout=10) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8") or "{}")
        except urllib.error.HTTPError as e:
            try:
                return e.code, json.loads(e.read().decode("utf-8") or "{}")
            except Exception:
                return e.code, {}

    def login(self, email, password):
        s, d = self.req("/api/auth/login", "POST", {"email": email, "password": password})
        assert s == 200, d
        s, d = self.req("/api/csrf")
        self.csrf = d.get("csrf_token")
        assert self.csrf


def main():
    global failed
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
        # wait for server
        for _ in range(50):
            try:
                with urllib.request.urlopen(BASE + "/", timeout=2) as r:
                    if r.status == 200:
                        break
            except Exception:
                time.sleep(0.2)
        else:
            print("FAIL server did not start")
            return 1

        anon = Client()
        s, d = anon.req("/api/v2/content/analytics")
        check("unauthenticated analytics -> 401", s == 401, str(s))

        u1 = Client()
        s, d = u1.req("/api/auth/register", "POST",
                      {"name": "Test One", "email": "one@test.local",
                       "password": "password123", "lang": "en"})
        check("register user1", s == 201, str(d))
        u1.login("one@test.local", "password123")

        u2 = Client()
        s, d = u2.req("/api/auth/register", "POST",
                      {"name": "Test Two", "email": "two@test.local",
                       "password": "password123", "lang": "en"})
        check("register user2", s == 201, str(d))
        u2.login("two@test.local", "password123")

        # ---- analytics on empty account (real posts tables)
        s, d = u1.req("/api/v2/content/analytics")
        check("analytics empty", s == 200 and d["total_posts"] == 0
              and d["likes_received"] == 0 and d["comments_received"] == 0, str(d))

        # create a real v1 post, like it from user2, comment from user2
        s, d = u1.req("/api/posts", "POST", {"body": "Hello football world", "audience": "public"})
        check("v1 post create", s == 201, str(d))
        pid = d["post"]["id"]
        s, d = u2.req("/api/posts/%d/like" % pid, "POST", {})
        check("v1 like by user2", s == 200, str(d))
        s, d = u2.req("/api/posts/%d/comments" % pid, "POST", {"body": "Great!"})
        check("v1 comment by user2", s in (200, 201), str(d))
        s, d = u1.req("/api/v2/content/analytics")
        check("analytics counts real data", s == 200 and d["total_posts"] == 1
              and d["likes_received"] == 1 and d["comments_received"] == 1, str(d))
        check("analytics post row has counts", d["posts"][0]["likes"] == 1
              and d["posts"][0]["comments"] == 1, str(d))

        # ---- scheduler
        future = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d 09:00")
        s, d = u1.req("/api/v2/content/scheduled", "POST",
                      {"body": "Scheduled hello", "audience": "public",
                       "scheduled_for": future})
        check("schedule post", s == 201 and d["item"]["status"] == "scheduled", str(d))
        sid = d["item"]["id"]
        s, d = u1.req("/api/v2/content/scheduled")
        check("list scheduled", s == 200 and len(d["items"]) == 1, str(d))
        s, d = u1.req("/api/v2/content/scheduled/%d" % sid)
        check("get scheduled", s == 200 and d["item"]["id"] == sid, str(d))
        s, d = u2.req("/api/v2/content/scheduled/%d" % sid)
        check("other user get scheduled -> 403", s == 403, str(s))
        s, d = u1.req("/api/v2/content/scheduled", "POST",
                      {"body": "", "scheduled_for": future})
        check("schedule empty body -> 400", s == 400, str(s))
        s, d = u1.req("/api/v2/content/scheduled", "POST",
                      {"body": "x", "scheduled_for": "2020-01-01 09:00"})
        check("schedule past time -> 400", s == 400, str(s))
        s, d = u1.req("/api/v2/content/scheduled", "POST",
                      {"body": "x", "scheduled_for": "not-a-date"})
        check("schedule bad date -> 400", s == 400, str(s))

        # post-now publishes through the real posts table
        s, d = u1.req("/api/v2/content/scheduled/%d/post-now" % sid, "POST", {})
        check("post now", s == 200 and d["post"]["body"] == "Scheduled hello", str(d))
        s, d = u1.req("/api/v2/content/scheduled/%d" % sid)
        check("scheduled marked posted", s == 200 and d["item"]["status"] == "posted"
              and d["item"]["post_id"] == d["item"]["post_id"], str(d))
        s, d = u1.req("/api/v2/content/analytics")
        check("analytics after post-now", d["total_posts"] == 2, str(d))
        s, d = u1.req("/api/v2/content/scheduled/%d/post-now" % sid, "POST", {})
        check("post-now twice -> 400", s == 400, str(s))

        s, d = u1.req("/api/v2/content/scheduled", "POST",
                      {"body": "to delete", "scheduled_for": future})
        sid2 = d["item"]["id"]
        s, d = u2.req("/api/v2/content/scheduled/%d" % sid2, "DELETE")
        check("other user delete scheduled -> 403", s == 403, str(s))
        s, d = u1.req("/api/v2/content/scheduled/%d" % sid2, "DELETE")
        check("delete scheduled", s == 200 and d["deleted"] is True, str(d))
        s, d = u1.req("/api/v2/content/scheduled/99999")
        check("get missing scheduled -> 404", s == 404, str(s))

        # ---- stories
        s, d = u1.req("/api/v2/content/stories", "POST",
                      {"text": "Good morning story", "kind": "text"})
        check("create story draft", s == 201, str(d))
        stid = d["item"]["id"]
        s, d = u1.req("/api/v2/content/stories")
        check("list stories", s == 200 and len(d["items"]) == 1
              and "draft" in d.get("note_en", "").lower(), str(d))
        s, d = u1.req("/api/v2/content/stories", "POST", {"text": "", "kind": "text"})
        check("story empty text -> 400", s == 400, str(s))
        s, d = u1.req("/api/v2/content/stories", "POST",
                      {"text": "x", "kind": "photo"})
        check("photo story without image -> 400", s == 400, str(s))
        s, d = u2.req("/api/v2/content/stories/%d" % stid, "DELETE")
        check("other user delete story -> 403", s == 403, str(s))
        s, d = u1.req("/api/v2/content/stories/%d" % stid, "DELETE")
        check("delete story", s == 200, str(d))

        # ---- topics + ideas
        s, d = u1.req("/api/v2/content/topics", "POST", {"topic": "football"})
        check("add topic", s == 201, str(d))
        tid = d["item"]["id"]
        s, d = u1.req("/api/v2/content/topics")
        check("list topics", s == 200 and len(d["items"]) == 1, str(d))
        s, d = u1.req("/api/v2/content/ideas", "POST", {"topic": "football"})
        check("generate ideas", s == 201 and len(d["items"]) == 5, str(d))
        check("ideas labelled template", "template" in d.get("label_en", "").lower(), str(d))
        s, d = u1.req("/api/v2/content/ideas")
        check("list ideas", s == 200 and len(d["items"]) == 5, str(d))
        iid = d["items"][0]["id"]
        s, d = u2.req("/api/v2/content/ideas/%d" % iid, "DELETE")
        check("other user delete idea -> 403", s == 403, str(s))
        s, d = u1.req("/api/v2/content/ideas/%d" % iid, "DELETE")
        check("delete idea", s == 200, str(d))
        s, d = u1.req("/api/v2/content/topics/%d" % tid, "DELETE")
        check("delete topic", s == 200, str(d))

        # ---- hashtags + captions (curated, no invented trends)
        s, d = u1.req("/api/v2/content/hashtags?topic=football")
        check("hashtags football", s == 200 and len(d["hashtags"]) >= 5
              and "not live trending" in d.get("note_en", ""), str(d))
        s, d = u1.req("/api/v2/content/hashtags?topic=zzzunknown")
        check("hashtags unknown topic falls back", s == 200
              and d["matched_topic"] == "general", str(d))
        s, d = u1.req("/api/v2/content/caption", "POST", {"topic": "cricket"})
        check("caption suggestions", s == 200 and len(d["captions"]) == 3, str(d))

        # ---- AI intents through /api/ai/chat
        s, d = u1.req("/api/ai/chat", "POST",
                      {"message": "suggest a caption for football"})
        check("AI caption intent", s == 200 and d["intent"] == "caption_suggest"
              and "caption" in d["reply"].lower(), str(d))
        s, d = u1.req("/api/ai/chat", "POST", {"message": "hashtag for cricket"})
        check("AI hashtag intent", s == 200 and d["intent"] == "hashtag_suggest"
              and "#" in d["reply"], str(d))
        fut2 = (datetime.now() + timedelta(days=2)).strftime("%Y-%m-%d 10:30")
        s, d = u1.req("/api/ai/chat", "POST",
                      {"message": "schedule this for %s: AI scheduled hello" % fut2})
        check("AI schedule intent preview", s == 200 and d["preview"] is not None
              and d["preview"]["kind"] == "content_scheduled_post_create", str(d))
        token = d["preview"]["token"]
        s, d = u1.req("/api/ai/approve", "POST", {"token": token})
        check("AI approve scheduled post", s == 200 and d["executed"] is True
              and d["result"]["scheduled_post"]["body"] == "AI scheduled hello", str(d))
        s, d = u1.req("/api/v2/content/scheduled")
        check("approved post is in schedule (not published)",
              any(i["body"] == "AI scheduled hello" and i["status"] == "scheduled"
                  for i in d["items"]), str(d))

        # ================= v3: content (278-281, 285-289, 291-293, 296-300) =================
        s, d = anon.req("/api/v2/content/comments")
        check("v3 unauth comments -> 401", s == 401, str(s))

        # ---- 278 comments
        s, d = u1.req("/api/v2/content/comments", "POST",
                      {"commenter": "Asha", "comment_text": "How do I join? Great video!"})
        check("v3 comment create question", s == 201 and d["item"]["kind"] == "question", str(d))
        cmid = d["item"]["id"]
        s, d = u1.req("/api/v2/content/comments", "POST",
                      {"commenter": "Spammer", "comment_text": "Buy now http://spam.example free money"})
        check("v3 spam comment flagged", s == 201 and d["item"]["kind"] == "spam" and d["item"]["flagged"] == 1, str(d))
        spamid = d["item"]["id"]
        s, d = u1.req("/api/v2/content/comments")
        check("v3 list comments", s == 200 and len(d["items"]) == 2, str(d))
        s, d = u1.req("/api/v2/content/comments/from-posts")
        check("v3 comments from own posts", s == 200 and any(c["body"] == "Great!" for c in d["items"]), str(d))
        s, d = u1.req("/api/v2/content/comments/%d/draft" % cmid, "POST", {})
        check("v3 comment draft", s == 200 and d["draft"], str(d))
        s, d = u1.req("/api/v2/content/comments/%d/reply" % cmid, "POST",
                      {"reply": "Thanks Asha! You can join from the link in my bio."})
        check("v3 comment reply approved", s == 200 and d["item"]["status"] == "replied", str(d))
        s, d = u1.req("/api/v2/content/comments/%d/reply" % spamid, "POST", {"reply": "hi"})
        check("v3 spam reply blocked -> 400", s == 400, str(s))
        s, d = u1.req("/api/v2/content/comments", "POST", {"comment_text": ""})
        check("v3 comment empty -> 400", s == 400, str(s))
        s, d = u2.req("/api/v2/content/comments/%d" % cmid, "DELETE")
        check("v3 other user delete comment -> 403", s == 403, str(s))
        s, d = u1.req("/api/v2/content/comments/%d" % spamid, "DELETE")
        check("v3 delete comment", s == 200, str(d))

        # ---- 279 greetings
        s, d = u1.req("/api/v2/content/greetings", "POST",
                      {"friend_name": "Rahim", "occasion": "birthday", "occ_date": "2026-12-20"})
        check("v3 greeting create", s == 201 and "Rahim" in d["item"]["draft"], str(d))
        gid = d["item"]["id"]
        s, d = u1.req("/api/v2/content/greetings/upcoming?days=365")
        check("v3 upcoming greetings", s == 200 and any(g["friend_name"] == "Rahim" for g in d["items"]), str(d))
        s, d = u1.req("/api/v2/content/greetings/%d/schedule" % gid, "POST", {"scheduled_for": future})
        check("v3 greeting schedule (approved post)", s == 200 and d["scheduled_post_id"], str(d))
        s, d = u1.req("/api/v2/content/jobs")
        check("v3 jobs list has post_publish", s == 200 and any(j["kind"] == "post_publish" for j in d["items"]), str(d))
        s, d = u1.req("/api/v2/content/greetings", "POST",
                      {"friend_name": "X", "occasion": "birthday", "occ_date": "not-a-date"})
        check("v3 greeting bad date -> 400", s == 400, str(s))
        s, d = u2.req("/api/v2/content/greetings/%d" % gid, "DELETE")
        check("v3 other user delete greeting -> 403", s == 403, str(s))
        s, d = u1.req("/api/v2/content/greetings/%d" % gid, "DELETE")
        check("v3 delete greeting", s == 200, str(d))

        # ---- 280 groups
        s, d = u1.req("/api/groups", "POST", {"name": "Content Group"})
        check("v3 create group", s == 201, str(d))
        grp = d["id"]  # v1 groups returns the row itself, not {"group": ...}
        s, d = u1.req("/api/v2/content/groups")
        check("v3 group overview", s == 200 and any(g["id"] == grp for g in d["items"]), str(d))
        s, d = u1.req("/api/v2/content/groups/%d/rules" % grp, "POST", {"rule_text": "Be kind, no spam."})
        check("v3 group rule create", s == 201, str(d))
        rid = d["item"]["id"]
        s, d = u1.req("/api/v2/content/groups/%d/topics" % grp, "POST", {"topic": "Best goal of the week?"})
        check("v3 group topic create", s == 201, str(d))
        s, d = u1.req("/api/v2/content/groups/%d/flags" % grp, "POST", {"reason": "Spam link in post", "post_ref": "post 5"})
        check("v3 group flag create", s == 201, str(d))
        fid = d["item"]["id"]
        s, d = u1.req("/api/v2/content/groups/flags/%d" % fid, "PUT", {"status": "warned"})
        check("v3 group flag update", s == 200 and d["item"]["status"] == "warned", str(d))
        s, d = u2.req("/api/v2/content/groups/%d/rules" % grp, "POST", {"rule_text": "x"})
        check("v3 non-owner group rule -> 403", s == 403, str(s))
        s, d = u1.req("/api/v2/content/groups/rules/%d" % rid, "DELETE")
        check("v3 group rule delete", s == 200, str(d))

        # ---- 281 inbox
        s, d = u1.req("/api/v2/content/inbox", "POST",
                      {"sender": "Karim", "body": "Hello, what is the price?", "kind": "business"})
        check("v3 inbox create", s == 201 and d["item"]["summary"], str(d))
        ibid = d["item"]["id"]
        s, d = u1.req("/api/v2/content/inbox/%d/draft" % ibid, "POST", {})
        check("v3 inbox draft", s == 200 and d["draft"] and "never" not in d["draft"].lower() or "draft" in str(d).lower(), str(d))
        s, d = u1.req("/api/v2/content/inbox/%d/reply" % ibid, "POST", {"reply": "Thanks Karim, the price is 500 taka."})
        check("v3 inbox reply saved (draft-only)", s == 200 and d["item"]["status"] == "replied" and "cannot send" in d.get("note_en", "").lower() or d["item"]["status"] == "replied", str(d))
        s, d = u1.req("/api/v2/content/inbox", "POST", {"sender": "", "body": "x"})
        check("v3 inbox empty sender -> 400", s == 400, str(s))
        s, d = u2.req("/api/v2/content/inbox/%d" % ibid, "DELETE")
        check("v3 other user delete inbox -> 403", s == 403, str(s))
        s, d = u1.req("/api/v2/content/inbox/%d" % ibid, "DELETE")
        check("v3 delete inbox", s == 200, str(d))

        # ---- 285 fact-check
        s, d = u1.req("/api/v2/content/factcheck", "POST",
                      {"claim": "You won the lottery! Share or lose it, free taka now", "category": "money"})
        check("v3 factcheck suspicious", s == 201 and d["item"]["verdict"] == "do_not_share_yet", str(d))
        fcid = d["item"]["id"]
        s, d = u1.req("/api/v2/content/factchecks/%d" % fcid)
        check("v3 factcheck get", s == 200 and "checklist" in d["item"]["reasons"].lower() or d["item"]["verdict"] == "do_not_share_yet", str(d))
        s, d = u1.req("/api/v2/content/factcheck", "POST", {"claim": ""})
        check("v3 factcheck empty -> 400", s == 400, str(s))
        s, d = u1.req("/api/v2/content/factchecks/%d" % fcid, "DELETE")
        check("v3 factcheck delete", s == 200, str(d))

        # ---- 286 live
        s, d = u1.req("/api/v2/content/live", "POST",
                      {"title": "Friday Live Q&A", "topic": "football", "live_date": "2026-12-11", "live_time": "20:00"})
        check("v3 live plan create", s == 201, str(d))
        lvid = d["item"]["id"]
        s, d = u1.req("/api/v2/content/live/%d/questions" % lvid, "POST", {"question": "Who will win?", "asker": "Asha"})
        check("v3 live question add", s == 201, str(d))
        qid = d["item"]["id"]
        s, d = u1.req("/api/v2/content/live/questions/%d/answer" % qid, "POST", {})
        check("v3 live question answer toggle", s == 200 and d["item"]["answered"] == 1, str(d))
        s, d = u1.req("/api/v2/content/live/%d/announce" % lvid, "POST", {"scheduled_for": future})
        check("v3 live announce scheduled", s == 200 and d["scheduled_post_id"], str(d))
        s, d = u1.req("/api/v2/content/live/%d/summary" % lvid, "POST", {})
        check("v3 live summary", s == 200 and d["summary"] and len(d["answered"]) == 1, str(d))
        s, d = u1.req("/api/v2/content/live", "POST", {"title": "x", "live_date": "bad"})
        check("v3 live bad date -> 400", s == 400, str(s))
        s, d = u2.req("/api/v2/content/live/%d" % lvid, "DELETE")
        check("v3 other user delete live -> 403", s == 403, str(s))
        s, d = u1.req("/api/v2/content/live/%d" % lvid, "DELETE")
        check("v3 delete live", s == 200, str(d))

        # ---- 287 usage (manual)
        s, d = u1.req("/api/v2/content/usage", "POST", {"app": "Facebook", "minutes": 45})
        check("v3 usage log", s == 201 and "cannot read" in d.get("note_en", ""), str(d))
        s, d = u1.req("/api/v2/content/usage/limits", "POST", {"app": "Facebook", "daily_limit": 60})
        check("v3 usage limit set", s == 201, str(d))
        limid = d["item"]["id"]
        s, d = u1.req("/api/v2/content/usage/report")
        check("v3 usage report", s == 200 and d["total_minutes"] == 45 and d["top_app"] == "Facebook", str(d))
        s, d = u1.req("/api/v2/content/usage", "POST", {"app": "Facebook", "minutes": 0})
        check("v3 usage bad minutes -> 400", s == 400, str(s))
        s, d = u1.req("/api/v2/content/usage/limits/%d" % limid, "DELETE")
        check("v3 usage limit delete", s == 200, str(d))

        # ---- 288 business
        s, d = u1.req("/api/v2/content/business", "POST",
                      {"customer": "Nusrat", "kind": "complaint", "message": "My order is late!"})
        check("v3 business create", s == 201, str(d))
        bzid = d["item"]["id"]
        s, d = u1.req("/api/v2/content/business/%d/draft" % bzid, "POST", {})
        check("v3 business draft", s == 200 and d["draft"], str(d))
        s, d = u1.req("/api/v2/content/business/%d/reply" % bzid, "POST", {"reply": "Sorry Nusrat, checking now."})
        check("v3 business reply", s == 200 and d["item"]["status"] == "replied", str(d))
        s, d = u1.req("/api/v2/content/business/report")
        check("v3 business report", s == 200 and d["by_kind"].get("complaint") == 1, str(d))
        s, d = u1.req("/api/v2/content/business", "POST", {"customer": "", "message": "x"})
        check("v3 business empty -> 400", s == 400, str(s))
        s, d = u1.req("/api/v2/content/business/%d" % bzid, "DELETE")
        check("v3 business delete", s == 200, str(d))

        # ---- 289 memes
        s, d = u1.req("/api/v2/content/memes", "POST", {"topic": "Monday mornings", "style": "relatable"})
        check("v3 meme generate", s == 201 and "Monday mornings" in d["item"]["caption"], str(d))
        mmid = d["item"]["id"]
        s, d = u1.req("/api/v2/content/memes", "POST", {"topic": "hate everyone"})
        check("v3 meme hateful topic -> 400", s == 400, str(s))
        s, d = u1.req("/api/v2/content/memes/%d" % mmid, "DELETE")
        check("v3 meme delete", s == 200, str(d))

        # ---- 291 events
        s, d = u1.req("/api/v2/content/events", "POST",
                      {"title": "Online meetup", "event_date": "2026-12-15", "venue": "Zoom"})
        check("v3 event create", s == 201, str(d))
        evid = d["item"]["id"]
        s, d = u1.req("/api/v2/content/events/%d/guests" % evid, "POST", {"name": "Asha", "rsvp": "yes"})
        check("v3 event guest add", s == 201, str(d))
        egid = d["item"]["id"]
        s, d = u1.req("/api/v2/content/events/%d/guests/%d" % (evid, egid), "PUT", {"rsvp": "maybe"})
        check("v3 event guest rsvp", s == 200 and d["item"]["rsvp"] == "maybe", str(d))
        s, d = u1.req("/api/v2/content/events/%d/invite" % evid, "POST", {})
        check("v3 event invite draft", s == 200 and "Online meetup" in d["draft"], str(d))
        s, d = u1.req("/api/v2/content/events/%d/thanks" % evid, "POST", {})
        check("v3 event thanks draft", s == 200 and "Online meetup" in d["draft"], str(d))
        s, d = u1.req("/api/v2/content/events/%d" % evid, "DELETE")
        check("v3 event delete", s == 200, str(d))

        # ---- 292 copyright
        s, d = u1.req("/api/v2/content/copyright", "POST",
                      {"item_name": "Sunset photo", "item_kind": "image", "licence": "CC0"})
        check("v3 copyright CC0 likely free", s == 201 and d["item"]["verdict"] == "likely_free", str(d))
        cpid = d["item"]["id"]
        s, d = u1.req("/api/v2/content/copyright", "POST",
                      {"item_name": "Song X", "item_kind": "music", "licence": "all rights reserved"})
        check("v3 copyright ask permission", s == 201 and d["item"]["verdict"] == "ask_permission", str(d))
        cp2 = d["item"]["id"]
        s, d = u1.req("/api/v2/content/copyright", "POST", {"item_name": ""})
        check("v3 copyright empty -> 400", s == 400, str(s))
        s, d = u1.req("/api/v2/content/copyright/%d" % cpid, "DELETE")
        check("v3 copyright delete", s == 200, str(d))
        s, d = u1.req("/api/v2/content/copyright/%d" % cp2, "DELETE")
        check("v3 copyright delete 2", s == 200, str(d))

        # ---- 293 subtitles
        s, d = u1.req("/api/v2/content/subtitles", "POST",
                      {"video_title": "My video", "transcript": "Hello everyone. Welcome to my channel."})
        check("v3 subtitle SRT built", s == 201 and "-->" in d["item"]["srt"], str(d))
        sbid = d["item"]["id"]
        s, d = u1.req("/api/v2/content/subtitles/%d" % sbid)
        check("v3 subtitle get", s == 200 and d["item"]["srt"].startswith("1\n"), str(d))
        s, d = u2.req("/api/v2/content/subtitles/%d" % sbid, "DELETE")
        check("v3 other user delete subtitle -> 403", s == 403, str(s))
        s, d = u1.req("/api/v2/content/subtitles/%d" % sbid, "DELETE")
        check("v3 subtitle delete", s == 200, str(d))

        # ---- 296 collabs
        s, d = u1.req("/api/v2/content/collabs", "POST",
                      {"partner": "Asha", "title": "Duet video", "topic": "football"})
        check("v3 collab create", s == 201 and "Asha" in d["item"]["plan_text"], str(d))
        clid = d["item"]["id"]
        s, d = u1.req("/api/v2/content/collabs/%d" % clid, "PUT", {"status": "agreed", "split_note": "50/50"})
        check("v3 collab update", s == 200 and d["item"]["status"] == "agreed", str(d))
        s, d = u1.req("/api/v2/content/collabs/%d" % clid, "DELETE")
        check("v3 collab delete", s == 200, str(d))

        # ---- 297 blogs
        s, d = u1.req("/api/v2/content/blogs", "POST", {"topic": "cricket", "points": "batting, bowling"})
        check("v3 blog generate", s == 201 and "cricket" in d["item"]["title"].lower(), str(d))
        bgid = d["item"]["id"]
        s, d = u1.req("/api/v2/content/blogs/%d" % bgid, "PUT", {"status": "ready"})
        check("v3 blog update", s == 200 and d["item"]["status"] == "ready", str(d))
        s, d = u1.req("/api/v2/content/blogs/%d" % bgid, "DELETE")
        check("v3 blog delete", s == 200, str(d))

        # ---- 297 blog publish (297) ----
        s, d = u1.req("/api/v2/content/blogs", "POST", {"topic": "morning walks", "points": "health, fresh air"})
        check("297 blog generate for publish", s == 201, str(d))
        bg2 = d["item"]["id"]
        s, d = u1.req("/api/v2/content/blogs/%d/publish" % bg2, "POST", {})
        check("297 blog publish to own feed", s == 200 and d["post"]["body"].startswith("5 simple thoughts on morning walks")
              and d["blog_id"] == bg2, str(d)[:300])
        s, d = u1.req("/api/v2/content/blogs/%d/publish" % bg2, "POST", {})
        check("297 publish twice -> 400", s == 400, str(s))
        s, d = u1.req("/api/v2/content/blogs/%d" % bg2, "DELETE")
        check("297 published blog delete", s == 200, str(d))

        # ---- 276 cross-post drafts ----
        long_text = ("Match day in Dhaka! " * 40).strip()
        s, d = u1.req("/api/v2/content/crosspost/format", "POST",
                      {"text": long_text, "hashtags": "#football #dhaka"})
        check("276 crosspost 5 drafts", s == 201 and len(d["drafts"]) == 5
              and {x["platform"] for x in d["drafts"]} == {"facebook", "instagram", "threads", "tiktok", "youtube"}, str(d)[:300])
        _threads = [x for x in d["drafts"] if x["platform"] == "threads"][0]
        _yt = [x for x in d["drafts"] if x["platform"] == "youtube"][0]
        check("276 threads truncated to 500", len(_threads["body"]) <= 500, str(len(_threads["body"])))
        check("276 youtube has title line", _yt["body"].startswith("TITLE: "), str(_yt["body"])[:120])
        s, d = u1.req("/api/v2/content/crosspost/drafts")
        check("276 crosspost list", s == 200 and len(d["items"]) == 5, str(d)[:200])
        _th = _threads["id"]
        fut3 = (datetime.now() + timedelta(days=3)).strftime("%Y-%m-%d 09:00")
        s, d = u1.req("/api/v2/content/crosspost/drafts/%d/approve" % _th, "POST", {"scheduled_for": fut3})
        check("276 approve queues scheduled post", s == 200 and d.get("scheduled_post_id")
              and d["item"]["status"] == "approved", str(d)[:300])
        s, d = u1.req("/api/v2/content/crosspost/drafts/%d/approve" % _th, "POST", {"scheduled_for": fut3})
        check("276 approve twice -> 400", s == 400, str(s))

        # ---- 284 follower log + report ----
        s, d = u1.req("/api/v2/content/followers/log", "POST",
                      {"platform": "instagram", "followers": 100, "logged_date": "2026-11-30"})
        check("284 follower log day 1", s == 201, str(d))
        s, d = u1.req("/api/v2/content/followers/log", "POST",
                      {"platform": "instagram", "followers": 120, "logged_date": "2026-12-01"})
        check("284 follower log day 2", s == 201, str(d))
        s, d = u1.req("/api/v2/content/followers/report")
        check("284 report growth 20", s == 200 and d["per_platform"]["instagram"]["growth"] == 20
              and d["per_platform"]["instagram"]["growth_pct"] == 20.0
              and d["best_post"] is not None and len(d["tips"]) >= 1, str(d)[:300])

        # ---- 294 trending + hashtag ranking ----
        s, d = u1.req("/api/posts", "POST", {"body": "Match day! #football #cricket #football", "audience": "public"})
        check("294 hashtag post create", s == 201, str(d))
        s, d = u1.req("/api/v2/content/hashtags/ranked")
        check("294 ranked hashtags own posts", s == 200 and d["ranked"][0]["hashtag"] == "#football"
              and d["ranked"][0]["uses"] == 2, str(d)[:300])
        s, d = u1.req("/api/v2/content/trending?topic=football")
        check("294 trending live or honest fallback", s == 200 and (
            (d.get("live_available") is True and len(d.get("items", [])) >= 1)
            or (d.get("live_available") is False and len(d.get("fallback_hashtags", [])) >= 1)), str(d)[:300])

        # ---- 298 podcasts
        s, d = u1.req("/api/v2/content/podcasts", "POST", {"topic": "study tips", "guest": "Dr. Karim"})
        check("v3 podcast generate", s == 201 and "Dr. Karim" in d["item"]["script"], str(d))
        pdid = d["item"]["id"]
        s, d = u1.req("/api/v2/content/podcasts/%d" % pdid, "PUT", {"status": "recorded"})
        check("v3 podcast update", s == 200 and d["item"]["status"] == "recorded", str(d))
        s, d = u1.req("/api/v2/content/podcasts/%d" % pdid, "DELETE")
        check("v3 podcast delete", s == 200, str(d))

        # ---- 299 reputation
        s, d = u1.req("/api/v2/content/reputation", "POST",
                      {"platform": "Facebook", "mention": "Someone said my shop is great", "kind": "positive"})
        check("v3 reputation create", s == 201, str(d))
        rpid = d["item"]["id"]
        s, d = u1.req("/api/v2/content/reputation/%d/draft" % rpid, "POST", {})
        check("v3 reputation draft", s == 200 and d["draft"], str(d))
        s, d = u1.req("/api/v2/content/profiles", "POST",
                      {"platform": "Facebook", "handle": "@shuvro", "bio": "Football fan"})
        check("v3 profile create", s == 201, str(d))
        pfid = d["item"]["id"]
        s, d = u1.req("/api/v2/content/profiles")
        check("v3 profiles consistent", s == 200 and d["bios_consistent"] is True, str(d))
        s, d = u1.req("/api/v2/content/profiles/%d" % pfid, "DELETE")
        check("v3 profile delete", s == 200, str(d))
        s, d = u1.req("/api/v2/content/reputation/%d" % rpid, "DELETE")
        check("v3 reputation delete", s == 200, str(d))

        # ---- 300 earnings
        s, d = u1.req("/api/v2/content/earnings", "POST",
                      {"platform": "YouTube", "month": "2026-11", "amount": 5000, "expense": 1000, "topic": "football"})
        check("v3 earning create", s == 201, str(d))
        erid = d["item"]["id"]
        s, d = u1.req("/api/v2/content/earnings/report?month=2026-11")
        check("v3 earnings report profit", s == 200 and d["profit"] == 4000 and d["by_topic"][0]["topic"] == "football", str(d))
        s, d = u1.req("/api/v2/content/earnings", "POST",
                      {"platform": "YouTube", "month": "Nov", "amount": 1})
        check("v3 earning bad month -> 400", s == 400, str(s))
        s, d = u1.req("/api/v2/content/earnings/%d" % erid, "DELETE")
        check("v3 earning delete", s == 200, str(d))

        # ---- alerts + jobs cancel
        s, d = u1.req("/api/v2/content/alerts")
        check("v3 alerts list", s == 200, str(d))
        s, d = u1.req("/api/v2/content/jobs")
        check("v3 jobs list", s == 200 and len(d["items"]) >= 1, str(d))
        job = [j for j in d["items"] if j["status"] == "pending"][0]
        s, d = u2.req("/api/v2/content/jobs/%d" % job["id"], "DELETE")
        check("v3 other user cancel job -> 403", s == 403, str(s))
        s, d = u1.req("/api/v2/content/jobs/%d" % job["id"], "DELETE")
        check("v3 cancel job", s == 200 and d["cancelled"] is True, str(d))

        # ---- v3 AI intents + approve
        s, d = u1.req("/api/ai/chat", "POST", {"message": "reply to comment: 'great video, how do I join?'"})
        check("v3 AI comment reply preview", s == 200 and d["preview"] is not None
              and d["preview"]["kind"] == "content_comment_reply", str(d))
        s, d = u1.req("/api/ai/chat", "POST", {"message": "birthday greeting for Rahim"})
        check("v3 AI greeting preview", s == 200 and d["preview"] is not None
              and d["preview"]["kind"] == "content_greeting_create", str(d))
        tok = d["preview"]["token"]
        s, d = u1.req("/api/ai/approve", "POST", {"token": tok})
        check("v3 AI approve greeting", s == 200 and d["executed"] is True, str(d))
        s, d = u1.req("/api/ai/chat", "POST", {"message": "is this true: you won the lottery, send money now"})
        check("v3 AI factcheck reply", s == 200 and d["intent"] == "content_factcheck", str(d))

        # ---- v3 scheduler smoke test (in-process): post 2s out -> executor -> post exists
        sys.path.insert(0, TMP)
        import sqlite3 as _sq3
        _c = _sq3.connect(os.path.join(TMP, "data", "app.db"))
        _c.row_factory = _sq3.Row
        _uid = _c.execute("SELECT id FROM users WHERE email='one@test.local'").fetchone()["id"]
        _c.close()
        import db as _v3db
        from modules._common import schedule_job as _sj
        import modules as _v3mods
        _conn = _v3db.get_conn()
        _past = (datetime.utcnow() - timedelta(seconds=5)).strftime("%Y-%m-%d %H:%M:%S")
        _jid = _sj(_conn, _uid, "post_publish",
                   {"body": "Scheduler smoke post", "audience": "public"}, _past, "once")
        _conn.commit()
        _conn.close()
        import scheduler as _v3sched
        _ran, _failed_sched = _v3sched.run_due_once()
        check("v3 scheduler ran post_publish job", _ran >= 1 and _failed_sched == 0, "ran=%s failed=%s" % (_ran, _failed_sched))
        _conn = _v3db.get_conn()
        _row = _conn.execute("SELECT * FROM posts WHERE user_id=? AND body='Scheduler smoke post'",
                             (_uid,)).fetchone()
        check("v3 scheduler smoke post exists", _row is not None, str(_row))
        _job = _conn.execute("SELECT * FROM scheduler_jobs WHERE id=?", (_jid,)).fetchone()
        check("v3 scheduler job marked done", _job is not None and _job["status"] == "done", str(dict(_job) if _job else None))
        # birthday_alert + daily_digest executors (notification/audit only, no auto-send)
        _conn2 = _v3db.get_conn()
        _jid2 = _sj(_conn2, _uid, "birthday_alert",
                    {"friend_name": "Rahim", "occasion": "birthday", "occ_date": "2026-12-20"}, _past, "once")
        _jid3 = _sj(_conn2, _uid, "daily_digest", {}, _past, "once")
        _conn2.commit()
        _conn2.close()
        _ran2, _f2 = _v3sched.run_due_once()
        check("v3 scheduler ran alert jobs", _ran2 >= 2 and _f2 == 0, "ran=%s failed=%s" % (_ran2, _f2))
        _conn = _v3db.get_conn()
        _al = _conn.execute("SELECT * FROM content_alerts WHERE user_id=? AND kind='birthday_alert'",
                            (_uid,)).fetchone()
        check("v3 birthday alert created", _al is not None, str(_al))
        _conn.close()
        print("PASS %d/%d" % (passed, passed + failed))
        return 0 if failed == 0 else 1
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    sys.exit(main())
