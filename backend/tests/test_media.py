"""Tests for mod_media (Category 15, features 351, 353, 356, 364, 365, 368,
371, 375).
Stdlib only. Copies app/ to /tmp, fresh DB, starts server on PORT=18013.
Usage: python3 app/tests/test_media.py   (from the repo root)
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
import uuid
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
APP = os.path.join(ROOT, "app")
TMP = "/tmp/v2test_media"
PORT = 18013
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


# 1x1 PNG (valid magic bytes)
PNG_1X1 = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
    "0000000a49444154789c6360000000020001e221bc330000000049454e44ae426082")
# minimal MP4: size + 'ftyp' + brand
MP4_MIN = b"\x00\x00\x00\x18ftypisom\x00\x00\x00\x00isomiso2" + b"\x00" * 64


class Client:
    def __init__(self):
        self.cj = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.cj))
        self.csrf = None

    def req(self, path, method="GET", body=None, raw=None, headers=None):
        data = raw
        h = {}
        if self.csrf and method != "GET":
            h["X-CSRF-Token"] = self.csrf
        if headers:
            h.update(headers)
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            h["Content-Type"] = "application/json"
        r = urllib.request.Request(BASE + path, data=data, method=method, headers=h)
        try:
            with self.opener.open(r, timeout=15) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8") or "{}")
        except urllib.error.HTTPError as e:
            try:
                return e.code, json.loads(e.read().decode("utf-8") or "{}")
            except Exception:
                return e.code, {}

    def upload(self, title, filename, data):
        """Base64-in-JSON upload (multipart cannot reach v2 handlers:
        the loader parses every POST body as JSON first)."""
        import base64
        return self.req("/api/v2/media/upload", "POST",
                        {"title": title, "filename": filename,
                         "data": base64.b64encode(data).decode("ascii")})

    def login(self, email, password):
        s, d = self.req("/api/auth/login", "POST", {"email": email, "password": password})
        assert s == 200, d
        s, d = self.req("/api/csrf")
        self.csrf = d.get("csrf_token")
        assert self.csrf



def crud_flow(c, base, payload, upd, label, key=None, single=None):
    """create -> list -> get -> update -> delete -> 404 for one resource."""
    s, d = c.req(base, "POST", payload)
    check(label + " create", s == 201, "got %s %s" % (s, d))
    rid = 0
    if s == 201:
        obj = d.get(key) if key else None
        if obj is None:
            for v in d.values():
                if isinstance(v, dict) and "id" in v:
                    obj = v
                    break
        rid = obj["id"] if obj else 0
    s, d = c.req(base)
    check(label + " list", s == 200 and isinstance(d.get("items"), list), "got %s" % s)
    if rid:
        sb = single or (base + "/%d" % rid)
        s, d = c.req(sb)
        check(label + " get", s == 200, "got %s %s" % (s, d))
        if upd is not None:
            s, d = c.req(sb, "PUT", upd)
            check(label + " update", s == 200, "got %s %s" % (s, d))
        s, d = c.req(sb, "DELETE")
        check(label + " delete", s == 200, "got %s" % s)
        s, _d = c.req(sb)
        check(label + " gone 404", s == 404, "got %s" % s)
    return rid

def main():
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
        s, d = anon.req("/api/v2/media/books")
        check("unauthenticated books -> 401", s == 401, str(s))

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

        # ---- media library upload (magic-byte checked)
        s, d = u1.upload("My photo", "photo.png", PNG_1X1)
        check("upload photo png", s == 201 and d["item"]["kind"] == "photo"
              and d["item"]["url"].startswith("/uploads/"), str(d))
        mid_photo = d["item"]["id"]
        s, d = u1.upload("My clip", "clip.mp4", MP4_MIN)
        check("upload video mp4", s == 201 and d["item"]["kind"] == "video", str(d))
        mid_video = d["item"]["id"]
        s, d = u1.upload("Fake", "evil.png", b"this is not a png at all, just text")
        check("upload bad magic bytes -> 400", s == 400, str(s))
        s, d = u1.req("/api/v2/media/upload", "POST",
                      {"title": "Bad", "filename": "x.png", "data": "!!!not-base64!!!"})
        check("upload invalid base64 -> 400", s == 400, str(s))
        s, d = u1.req("/api/v2/media/library")
        check("list library", s == 200 and len(d["items"]) == 2, str(d))
        s, d = u1.req("/api/v2/media/library?kind=photo")
        check("list library photos only", s == 200 and len(d["items"]) == 1
              and d["items"][0]["kind"] == "photo", str(d))
        s, d = u2.req("/api/v2/media/library/%d" % mid_photo, "DELETE")
        check("other user delete media -> 403", s == 403, str(s))
        s, d = u1.req("/api/v2/media/library/%d" % mid_photo, "DELETE")
        check("delete media", s == 200, str(d))
        s, d = u1.req("/api/v2/media/library")
        check("library has 1 left", len(d["items"]) == 1, str(d))

        # ---- books
        s, d = u1.req("/api/v2/media/books", "POST",
                      {"title": "Pather Panchali", "author": "Bibhutibhushan",
                       "status": "reading", "progress": 40})
        check("create book", s == 201 and d["item"]["progress"] == 40, str(d))
        bid = d["item"]["id"]
        s, d = u1.req("/api/v2/media/books")
        check("list books", s == 200 and len(d["items"]) == 1, str(d))
        s, d = u1.req("/api/v2/media/books", "POST",
                      {"title": "", "status": "reading"})
        check("book empty title -> 400", s == 400, str(s))
        s, d = u1.req("/api/v2/media/books", "POST",
                      {"title": "x", "status": "reading", "progress": 150})
        check("book progress >100 -> 400", s == 400, str(s))
        s, d = u1.req("/api/v2/media/books", "POST",
                      {"title": "x", "status": "lost"})
        check("book bad status -> 400", s == 400, str(s))
        s, d = u1.req("/api/v2/media/books/%d" % bid, "PUT",
                      {"title": "Pather Panchali", "author": "Bibhutibhushan",
                       "status": "finished", "progress": 99})
        check("finish book forces 100%", s == 200 and d["item"]["progress"] == 100
              and d["item"]["status"] == "finished", str(d))
        s, d = u2.req("/api/v2/media/books/%d" % bid, "DELETE")
        check("other user delete book -> 403", s == 403, str(s))
        s, d = u1.req("/api/v2/media/books/99999")
        check("get missing book route -> 404", s == 404, str(s))

        # ---- watchlist
        s, d = u1.req("/api/v2/media/watchlist", "POST",
                      {"title": "Hawa", "kind": "film", "status": "want"})
        check("create watch item", s == 201, str(d))
        wid = d["item"]["id"]
        s, d = u1.req("/api/v2/media/watchlist")
        check("list watchlist labelled user-entered",
              s == 200 and len(d["items"]) == 1
              and "not taken from any outside catalogue" in d.get("note_en", ""), str(d))
        s, d = u1.req("/api/v2/media/watchlist", "POST",
                      {"title": "x", "kind": "film", "status": "want", "rating": 9})
        check("watch rating >5 -> 400", s == 400, str(s))
        s, d = u1.req("/api/v2/media/watchlist/%d" % wid, "PUT",
                      {"title": "Hawa", "kind": "film", "status": "watched", "rating": 5})
        check("mark watched with rating", s == 200 and d["item"]["rating"] == 5, str(d))
        s, d = u2.req("/api/v2/media/watchlist/%d" % wid, "DELETE")
        check("other user delete watch -> 403", s == 403, str(s))
        s, d = u1.req("/api/v2/media/watchlist/%d" % wid, "DELETE")
        check("delete watch item", s == 200, str(d))

        # ---- hobbies + logs
        s, d = u1.req("/api/v2/media/hobbies", "POST", {"name": "Gardening"})
        check("create hobby", s == 201, str(d))
        hid = d["item"]["id"]
        s, d = u1.req("/api/v2/media/hobbies")
        check("list hobbies", s == 200 and len(d["items"]) == 1
              and d["items"][0]["log_count"] == 0, str(d))
        today = date.today().isoformat()
        s, d = u1.req("/api/v2/media/hobbies/%d/logs" % hid, "POST",
                      {"log_date": today, "notes": "Watered the plants"})
        check("add hobby log", s == 201, str(d))
        log_id = d["item"]["id"]
        s, d = u1.req("/api/v2/media/hobbies/%d/logs" % hid)
        check("list hobby logs", s == 200 and len(d["items"]) == 1, str(d))
        s, d = u1.req("/api/v2/media/hobbies/%d/logs" % hid, "POST",
                      {"log_date": "not-a-date", "notes": "x"})
        check("log bad date -> 400", s == 400, str(s))
        s, d = u2.req("/api/v2/media/hobbies/%d/logs" % hid, "POST",
                      {"log_date": today, "notes": "intruder"})
        check("other user add log -> 403", s == 403, str(s))
        s, d = u2.req("/api/v2/media/logs/%d" % log_id, "DELETE")
        check("other user delete log -> 403", s == 403, str(s))
        s, d = u1.req("/api/v2/media/logs/%d" % log_id, "DELETE")
        check("delete log", s == 200, str(d))
        s, d = u1.req("/api/v2/media/hobbies/%d" % hid, "DELETE")
        check("delete hobby", s == 200, str(d))

        # ---- quotes & summary
        s, d = u1.req("/api/v2/media/quotes")
        check("list quotes labelled built-in", s == 200 and len(d["items"]) >= 6
              and "built-in" in d.get("label_en", "").lower(), str(d))
        s, d = u1.req("/api/v2/media/quotes/random")
        check("random quote", s == 200 and d.get("text"), str(d))
        s, d = u1.req("/api/v2/media/quotes/random?type=joke")
        check("random joke", s == 200 and d.get("text"), str(d))
        s, d = u1.req("/api/v2/media/summary")
        check("monthly summary from own data",
              s == 200 and d["books_finished_this_month"] == 1
              and d["media_uploaded_this_month"] == 1
              and "only from your own data" in d.get("note_en", ""), str(d))
        s, d = u1.req("/api/v2/media/summary?month=bad")
        check("summary bad month -> 400", s == 400, str(s))

        # ---- v3 additions (features 352,354,355,357-363,366,367,369,370,372-374) ----
        crud_flow(u1, "/api/v2/media/playlists",
                  {"name": "Calm evening", "mood": "calm", "activity": "reading"},
                  {"mood": "happy"}, "v3 playlist", "playlist")
        s, d = u1.req("/api/v2/media/playlists", "POST", {"name": "Workout mix", "mood": "energetic", "activity": "exercise"})
        check("v3 playlist 2 create", s == 201, "got %s %s" % (s, d))
        pl = d["playlist"]["id"] if s == 201 else 0
        s, d = u1.req("/api/v2/media/playlists/%d/tracks" % pl, "POST", {"title": "Amar Bhaier Rokte", "artist": "Abdul Gaffar Chowdhury"})
        check("v3 playlist track create", s == 201, "got %s %s" % (s, d))
        tr = d["playlist_track"]["id"] if s == 201 else 0
        s, d = u1.req("/api/v2/media/playlists/%d/tracks" % pl)
        check("v3 playlist track list", s == 200 and len(d["items"]) == 1, "got %s" % d)
        s, d = u1.req("/api/v2/media/playlist-tracks/%d" % tr, "DELETE")
        check("v3 playlist track delete", s == 200, "got %s" % s)
        s, d = u1.req("/api/v2/media/playlists/%d" % pl, "DELETE")
        check("v3 playlist 2 delete", s == 200, "got %s" % s)

        crud_flow(u1, "/api/v2/media/teams",
                  {"team": "Bangladesh", "sport": "cricket"},
                  {"note": "Tigers"}, "v3 team", "team")
        s, d = u1.req("/api/v2/media/teams", "POST", {"team": "Argentina", "sport": "football"})
        check("v3 team 2 create", s == 201, "got %s %s" % (s, d))
        tm = d["team"]["id"] if s == 201 else 0
        s, d = u1.req("/api/v2/media/teams/%d/matches" % tm, "POST", {"opponent": "Brazil", "match_date": "2026-12-01", "venue": "Dhaka", "score": "2-1", "highlights": "Messi free kick"})
        check("v3 match create", s == 201, "got %s %s" % (s, d))
        mtch = d["match"]["id"] if s == 201 else 0
        s, d = u1.req("/api/v2/media/teams/%d/matches" % tm)
        check("v3 match list", s == 200 and len(d["items"]) == 1, "got %s" % d)
        s, d = u1.req("/api/v2/media/matches/%d" % mtch, "DELETE")
        check("v3 match delete", s == 200, "got %s" % s)
        s, d = u1.req("/api/v2/media/teams/%d" % tm, "DELETE")
        check("v3 team 2 delete", s == 200, "got %s" % s)

        crud_flow(u1, "/api/v2/media/recipes",
                  {"title": "Dal Bhat", "ingredients": "dal, rice, salt", "steps": "Boil dal. Cook rice. Serve.", "servings": 4, "prep_min": 30},
                  {"prep_min": 35}, "v3 recipe", "recipe")
        s, d = u1.req("/api/v2/media/recipes", "POST", {"title": "Chicken Curry", "ingredients": "chicken, onion, spices", "steps": "Fry onion. Add chicken. Simmer."})
        check("v3 recipe 2 create", s == 201, "got %s %s" % (s, d))
        rc = d["recipe"]["id"] if s == 201 else 0
        crud_flow(u1, "/api/v2/media/menus",
                  {"week_start": "2026-12-07", "day": "mon", "meal": "lunch", "recipe_id": rc},
                  {"meal": "dinner"}, "v3 menu", "menu")
        s, d = u1.req("/api/v2/media/recipes/%d" % rc, "DELETE")
        check("v3 recipe 2 delete", s == 200, "got %s" % s)

        crud_flow(u1, "/api/v2/media/craft-lessons",
                  {"skill": "Watercolour", "level": "beginner", "steps": "Sketch, wash, dry.", "materials": "paper, paints", "progress": 20},
                  {"progress": 40}, "v3 craft lesson", "craft_lesson")
        crud_flow(u1, "/api/v2/media/games",
                  {"name": "Chess", "genre": "board", "weekly_limit_min": 60},
                  {"weekly_limit_min": 90}, "v3 game", "game")
        s, d = u1.req("/api/v2/media/games", "POST", {"name": "Cricket 24", "genre": "sports", "weekly_limit_min": 60})
        check("v3 game 2 create", s == 201, "got %s %s" % (s, d))
        gm = d["game"]["id"] if s == 201 else 0
        s, d = u1.req("/api/v2/media/games/%d/sessions" % gm, "POST", {"session_date": today, "minutes": 90})
        check("v3 game session create", s == 201, "got %s %s" % (s, d))
        gs = d["game_session"]["id"] if s == 201 else 0
        s, d = u1.req("/api/v2/media/games/%d" % gm)
        check("v3 game over limit", s == 200 and d["game"]["over_weekly_limit"] is True and d["game"]["minutes_last_7d"] == 90, "got %s" % d)
        s, d = u1.req("/api/v2/media/game-sessions/%d" % gs, "DELETE")
        check("v3 game session delete", s == 200, "got %s" % s)
        s, d = u1.req("/api/v2/media/games/%d" % gm, "DELETE")
        check("v3 game 2 delete", s == 200, "got %s" % s)

        crud_flow(u1, "/api/v2/media/plants",
                  {"name": "Money plant", "water_interval_days": 3, "last_watered": today, "health_note": "healthy"},
                  {"health_note": "new leaf"}, "v3 plant", "plant")
        s, d = u1.req("/api/v2/media/plants", "POST", {"name": "Rose", "water_interval_days": 2, "last_watered": "2026-11-25"})
        check("v3 plant 2 create", s == 201, "got %s %s" % (s, d))
        p2 = d["plant"]["id"] if s == 201 else 0
        s, d = u1.req("/api/v2/media/plants/%d" % p2)
        check("v3 plant needs water", s == 200 and d["plant"]["needs_water"] is True, "got %s" % d)
        s, d = u1.req("/api/v2/media/plants/%d/schedule-water" % p2, "POST", {"run_at": "2026-12-02 07:00:00", "repeat": "daily"})
        check("v3 plant schedule water", s == 201 and d["job"]["kind"] == "media_plant_water_reminder", "got %s %s" % (s, d))
        s, d = u1.req("/api/v2/media/plants/%d" % p2, "DELETE")
        check("v3 plant 2 delete", s == 200, "got %s" % s)

        crud_flow(u1, "/api/v2/media/photo-lessons",
                  {"topic": "Golden hour", "level": "beginner", "tips": "Shoot near sunset."},
                  {"level": "intermediate"}, "v3 photo lesson", "photo_lesson")
        crud_flow(u1, "/api/v2/media/albums",
                  {"name": "Best of 2026"},
                  {"name": "Best of 2026 (edited)"}, "v3 album", "album")
        s, d = u1.req("/api/v2/media/albums", "POST", {"name": "Family"})
        check("v3 album 2 create", s == 201, "got %s %s" % (s, d))
        al = d["album"]["id"] if s == 201 else 0
        s, d = u1.req("/api/v2/media/albums/%d/items" % al, "POST", {"media_item_id": mid_video})
        check("v3 album item create", s == 201, "got %s %s" % (s, d))
        ai = d["album_item"]["id"] if s == 201 else 0
        s, d = u1.req("/api/v2/media/album-items/%d" % ai, "DELETE")
        check("v3 album item delete", s == 200, "got %s" % s)
        s, d = u1.req("/api/v2/media/albums/%d" % al, "DELETE")
        check("v3 album 2 delete", s == 200, "got %s" % s)

        crud_flow(u1, "/api/v2/media/instruments",
                  {"instrument": "Harmonium", "level": "beginner"},
                  {"level": "intermediate"}, "v3 instrument", "instrument")
        s, d = u1.req("/api/v2/media/instruments", "POST", {"instrument": "Guitar", "level": "beginner"})
        check("v3 instrument 2 create", s == 201, "got %s %s" % (s, d))
        ins = d["instrument"]["id"] if s == 201 else 0
        s, d = u1.req("/api/v2/media/instruments/%d/practice" % ins, "POST", {"practice_date": today, "minutes": 30, "piece": "Scales"})
        check("v3 practice create", s == 201, "got %s %s" % (s, d))
        pr = d["practice"]["id"] if s == 201 else 0
        s, d = u1.req("/api/v2/media/practice/%d" % pr, "DELETE")
        check("v3 practice delete", s == 200, "got %s" % s)
        s, d = u1.req("/api/v2/media/instruments/%d" % ins, "DELETE")
        check("v3 instrument 2 delete", s == 200, "got %s" % s)

        crud_flow(u1, "/api/v2/media/sports",
                  {"sport": "Cricket", "partners": "Friends", "equipment": "Bat, ball"},
                  {"partners": "College friends"}, "v3 sport", "sport")
        s, d = u1.req("/api/v2/media/sports", "POST", {"sport": "Football", "partners": "Brothers"})
        check("v3 sport 2 create", s == 201, "got %s %s" % (s, d))
        sp = d["sport"]["id"] if s == 201 else 0
        s, d = u1.req("/api/v2/media/sports/%d/sessions" % sp, "POST", {"session_date": today, "minutes": 60})
        check("v3 sport session create", s == 201, "got %s %s" % (s, d))
        ss = d["sport_session"]["id"] if s == 201 else 0
        s, d = u1.req("/api/v2/media/sport-sessions/%d" % ss, "DELETE")
        check("v3 sport session delete", s == 200, "got %s" % s)
        s, d = u1.req("/api/v2/media/sports/%d" % sp, "DELETE")
        check("v3 sport 2 delete", s == 200, "got %s" % s)

        # 354 live scores (OpenLigaDB, football) + manual results (any sport)
        s, d = u1.req("/api/v2/media/sports/leagues")
        check("v3 sports leagues 8", s == 200 and len(d.get("leagues", [])) == 8, "got %s" % d)
        s, d = u1.req("/api/v2/media/sports/scores?league=bl1&season=2026")
        check("v3 sports bl1 scores live", s == 200 and len(d.get("matches", [])) >= 100 and d["matches"][0].get("team1"), "got %s %s" % (s, str(d)[:300]))
        s, d = u1.req("/api/v2/media/sports/scores?league=bl1&season=2026&team=Bayern")
        check("v3 sports bayern filter", s == 200 and len(d.get("matches", [])) > 0 and all("Bayern" in (m.get("team1") or "") or "Bayern" in (m.get("team2") or "") for m in d["matches"]), "got %s" % str(d)[:300])
        s, d = u1.req("/api/v2/media/sports/scores?league=xxx&season=2026")
        check("v3 sports bad league 400", s == 400, "got %s" % s)
        s, d = u1.req("/api/v2/media/sports/favourites", "POST", {"team": "FC Bayern München", "league": "bl1", "season": 2026})
        check("v3 sports fav create", s == 201, "got %s %s" % (s, d))
        _fav = d["item"]["id"] if s == 201 else 0
        s, d = u1.req("/api/v2/media/sports/digest")
        check("v3 sports digest bayern", s == 200 and len(d.get("digest", [])) == 1 and (d["digest"][0].get("latest_result") or d["digest"][0].get("next_fixture")), "got %s" % str(d)[:400])
        s, d = u1.req("/api/v2/media/sports/results", "POST", {"sport": "Cricket", "team1": "Bangladesh", "team2": "India", "score1": 250, "score2": 248, "match_date": today})
        check("v3 sports manual result", s == 201, "got %s %s" % (s, d))
        s, d = u1.req("/api/v2/media/sports/results")
        check("v3 sports manual result listed", s == 200 and any(x.get("team1") == "Bangladesh" for x in d.get("items", [])), "got %s" % str(d)[:300])
        s, d = u1.req("/api/v2/media/sports/notify", "POST", {"favourite_id": _fav, "run_at": "2026-12-05 09:00:00", "repeat": "daily"})
        check("v3 sports notify scheduled", s == 201 and d.get("job", {}).get("kind") == "sports_digest", "got %s %s" % (s, d))
        s, d = u1.req("/api/v2/media/sports/favourites/%d" % _fav, "DELETE")
        check("v3 sports fav delete", s == 200, "got %s" % s)

        crud_flow(u1, "/api/v2/media/weekly-plans",
                  {"week_start": "2026-12-07", "day": "fri", "activity_type": "family", "title": "Family movie night", "cost_estimate": 500, "mood": "happy"},
                  {"cost_estimate": 600}, "v3 weekly plan", "weekly_plan")
        crud_flow(u1, "/api/v2/media/audiobooks",
                  {"title": "Thinking Fast and Slow", "author": "Kahneman", "duration_min": 600, "progress_min": 120},
                  {"progress_min": 150}, "v3 audiobook", "audiobook")
        s, d = u1.req("/api/v2/media/audiobooks", "POST", {"title": "Panchatantra", "author": "Unknown", "duration_min": 300, "progress_min": 60})
        check("v3 audiobook 2 create", s == 201, "got %s %s" % (s, d))
        ab = d["audiobook"]["id"] if s == 201 else 0
        s, d = u1.req("/api/v2/media/audiobooks/%d/plan?daily_min=30" % ab)
        check("v3 audiobook plan", s == 200 and d["days_to_finish"] == 8, "got %s" % d)
        s, d = u1.req("/api/v2/media/audiobooks/%d" % ab, "DELETE")
        check("v3 audiobook 2 delete", s == 200, "got %s" % s)

        crud_flow(u1, "/api/v2/media/festivals",
                  {"festival": "Eid", "festival_date": "2027-03-20", "budget": 20000, "activities": "Family lunch, games"},
                  {"budget": 25000}, "v3 festival", "festival")
        crud_flow(u1, "/api/v2/media/events",
                  {"name": "Book Fair", "place": "Dhaka", "event_date": "2027-02-01", "category": "fair", "ticket_price": 0},
                  {"ticket_price": 50}, "v3 event", "event")

        # ---- 351 watchlist pick from own list ----
        s, d = u1.req("/api/v2/media/watchlist", "POST",
                      {"title": "Hawa", "kind": "film", "status": "want"})
        check("351 watch item 1", s == 201, str(d))
        w1 = d["item"]["id"]
        s, d = u1.req("/api/v2/media/watchlist", "POST",
                      {"title": "Shonibar Bikel", "kind": "film", "status": "want"})
        check("351 watch item 2", s == 201, str(d))
        w2 = d["item"]["id"]
        s, d = u1.req("/api/v2/media/watchlist/%d/tags" % w1, "POST",
                      {"genre": "comedy", "mood": "light", "family_friendly": True})
        check("351 tag family comedy", s == 200 and d["family_friendly"] == 1, str(d))
        s, d = u1.req("/api/v2/media/watchlist/%d/tags" % w2, "POST",
                      {"genre": "drama", "mood": "serious", "family_friendly": False})
        check("351 tag drama", s == 200, str(d))
        s, d = u1.req("/api/v2/media/watchlist/pick?genre=comedy&family=1")
        check("351 pick family comedy", s == 200 and d["pick"] is not None
              and d["pick"]["title"] == "Hawa", str(d)[:300])
        s, d = u1.req("/api/v2/media/watchlist/pick?genre=horror")
        check("351 pick no match", s == 200 and d["pick"] is None, str(d)[:200])
        s, d = u1.req("/api/v2/media/watchlist/%d" % w1, "DELETE")
        check("351 delete watch 1", s == 200, str(d))
        s, d = u1.req("/api/v2/media/watchlist/%d" % w2, "DELETE")
        check("351 delete watch 2", s == 200, str(d))

        # ---- 343 heuristic file/link check + quarantine ----
        s, d = u1.req("/api/v2/media/files/check", "POST",
                      {"filename": "invoice.pdf.exe"})
        check("343 double extension high", s == 200 and d["verdict"] == "high"
              and d["quarantined"] is True and d["score"] >= 70, str(d)[:300])
        _q1 = d.get("quarantine_id")
        s, d = u1.req("/api/v2/media/files/check", "POST",
                      {"filename": "photo.jpg", "first_bytes_hex": "89504e470d0a1a0a"})
        check("343 magic mismatch medium", s == 200 and d["verdict"] == "medium"
              and d["quarantined"] is True, str(d)[:300])
        s, d = u1.req("/api/v2/media/files/check", "POST",
                      {"filename": "notes.pdf", "first_bytes_hex": "255044462d312e34"})
        check("343 real pdf low", s == 200 and d["verdict"] == "low"
              and d["quarantined"] is False, str(d)[:300])
        s, d = u1.req("/api/v2/media/files/check", "POST",
                      {"filename": "setup.exe", "url": "https://bit.ly/abc123"})
        check("343 exe + shortener high", s == 200 and d["verdict"] == "high", str(d)[:300])
        s, d = u1.req("/api/v2/media/quarantine")
        check("343 quarantine list", s == 200 and len(d["items"]) == 3, str(d)[:200])
        s, d = u1.req("/api/v2/media/quarantine/%d/release" % _q1, "POST", {})
        check("343 release quarantined", s == 200 and d["item"]["status"] == "released", str(d)[:200])
        s, d = u1.req("/api/v2/media/quarantine/%d/release" % _q1, "POST", {})
        check("343 release twice -> 400", s == 400, str(s))

        # ---- 328 privacy self-search (consent-gated) ----
        s, d = u1.req("/api/v2/media/privacy/self-search", "POST", {"query": "Rahim Uddin"})
        check("328 no consent -> 400", s == 400, str(s))
        s, d = u1.req("/api/v2/media/privacy/self-search", "POST",
                      {"query": "Rahim Uddin Dhaka", "consent": True})
        check("328 self-search with consent", s == 200 and len(d.get("takedown_steps", [])) >= 4
              and isinstance(d.get("live_available"), bool), str(d)[:300])
        s, d = u1.req("/api/v2/media/privacy/searches")
        check("328 search history", s == 200 and len(d["items"]) == 1, str(d)[:200])

        # ---- 366 audiobook bookmarks + upload ----
        s, d = u1.req("/api/v2/media/audiobooks", "POST",
                      {"title": "Panchatantra", "author": "Unknown", "duration_min": 300, "progress_min": 60})
        check("366 audiobook create", s == 201, str(d))
        _ab2 = d["audiobook"]["id"]
        s, d = u1.req("/api/v2/media/audiobooks/%d/marks" % _ab2, "POST",
                      {"at_min": 45, "label": "The clever jackal"})
        check("366 bookmark create", s == 201 and d["item"]["at_min"] == 45, str(d))
        _mk = d["item"]["id"]
        s, d = u1.req("/api/v2/media/audiobooks/%d/marks" % _ab2)
        check("366 bookmark list", s == 200 and len(d["items"]) == 1, str(d)[:200])
        s, d = u1.req("/api/v2/media/audiobooks/%d/marks/%d" % (_ab2, _mk), "DELETE")
        check("366 bookmark delete", s == 200, str(d))
        import base64 as _b64
        _mp3 = _b64.b64encode(b"ID3" + b"\x00" * 100).decode()
        s, d = u1.req("/api/v2/media/audiobooks/%d/upload" % _ab2, "POST",
                      {"filename": "panchatantra.mp3", "data": _mp3})
        check("366 audio upload mp3", s == 201 and d["item"]["stored_url"].startswith("/uploads/"), str(d)[:300])
        s, d = u1.req("/api/v2/media/audiobooks/%d/files" % _ab2)
        check("366 audio files list", s == 200 and len(d["items"]) == 1, str(d)[:200])
        s, d = u1.req("/api/v2/media/audiobooks/%d" % _ab2, "DELETE")
        check("366 audiobook delete", s == 200, str(d))

        # ---- 369 events board + plan ----
        s, d = u1.req("/api/v2/media/events/board")
        check("369 board annual events", s == 200
              and any(e["name"].startswith("Pohela Boishakh") for e in d["annual_events"])
              and any("varies" in e["date_text"] for e in d["annual_events"]), str(d)[:300])
        s, d = u1.req("/api/v2/media/events", "POST",
                      {"name": "Family picnic", "place": "Safari Park", "event_date": "2026-12-20", "category": "family"})
        check("369 own event create", s == 201, str(d))
        _ev = d["event"]["id"]
        s, d = u1.req("/api/v2/media/events/board")
        check("369 board shows own event", s == 200
              and any(e["name"] == "Family picnic" for e in d["your_events"]), str(d)[:200])
        s, d = u1.req("/api/v2/media/events/%d/plan" % _ev, "POST", {})
        check("369 event plan reminder", s == 200 and d.get("job_id")
              and d.get("run_at") == "2026-12-20 09:00:00", str(d)[:200])
        s, d = u1.req("/api/v2/media/events/%d" % _ev, "DELETE")
        check("369 own event delete", s == 200, str(d))
        crud_flow(u1, "/api/v2/media/puzzle-attempts",
                  {"puzzle_key": "p1", "solved": 1, "seconds": 45, "attempt_date": today},
                  {"seconds": 30}, "v3 puzzle attempt", "puzzle_attempt")
        s, d = u1.req("/api/v2/media/puzzles")
        check("v3 puzzles list built-in", s == 200 and len(d["items"]) == 8, "got %s" % d)
        s, d = u1.req("/api/v2/media/puzzles/daily")
        check("v3 daily puzzle", s == 200 and d.get("key") and d.get("question"), "got %s" % d)
        s, d = u1.req("/api/v2/media/puzzles/daily?answer=1")
        check("v3 daily puzzle answer", s == 200 and d.get("answer"), "got %s" % d)
        s, d = u1.req("/api/v2/media/puzzles/daily?date=bad")
        check("v3 daily puzzle bad date 400", s == 400, "got %s" % s)

        crud_flow(u1, "/api/v2/media/pets",
                  {"name": "Mimi", "pet_type": "cat", "food": "Fish and rice"},
                  {"food": "Cat food"}, "v3 pet", "pet")
        s, d = u1.req("/api/v2/media/pets", "POST", {"name": "Tommy", "pet_type": "dog", "food": "Rice and meat"})
        check("v3 pet 2 create", s == 201, "got %s %s" % (s, d))
        pt = d["pet"]["id"] if s == 201 else 0
        s, d = u1.req("/api/v2/media/pets/%d/records" % pt, "POST", {"kind": "vaccination", "record_date": today, "detail": "Rabies vaccine"})
        check("v3 pet record create", s == 201, "got %s %s" % (s, d))
        prc = d["pet_record"]["id"] if s == 201 else 0
        s, d = u1.req("/api/v2/media/pets/%d/schedule-care" % pt, "POST", {"run_at": "2026-12-03 08:00:00", "repeat": "once", "kind": "feeding"})
        check("v3 pet schedule care", s == 201 and d["job"]["kind"] == "media_pet_care_reminder", "got %s %s" % (s, d))
        s, d = u1.req("/api/v2/media/pet-records/%d" % prc, "DELETE")
        check("v3 pet record delete", s == 200, "got %s" % s)
        s, d = u1.req("/api/v2/media/pets/%d" % pt, "DELETE")
        check("v3 pet 2 delete", s == 200, "got %s" % s)

        crud_flow(u1, "/api/v2/media/shows",
                  {"artist": "James", "title": "Live concert", "show_date": "2026-12-20 19:00", "link": "https://example.com/live"},
                  {"title": "Live concert (online)"}, "v3 show", "show")
        s, d = u1.req("/api/v2/media/shows", "POST", {"artist": "Shironamhin", "title": "Unplugged night", "show_date": "2026-12-21"})
        check("v3 show 2 create", s == 201, "got %s %s" % (s, d))
        sh = d["show"]["id"] if s == 201 else 0
        s, d = u1.req("/api/v2/media/shows/%d/moments" % sh, "POST", {"moment": "Best guitar solo"})
        check("v3 show moment create", s == 201, "got %s %s" % (s, d))
        sm = d["show_moment"]["id"] if s == 201 else 0
        s, d = u1.req("/api/v2/media/show-moments/%d" % sm, "DELETE")
        check("v3 show moment delete", s == 200, "got %s" % s)
        s, d = u1.req("/api/v2/media/shows/%d" % sh, "DELETE")
        check("v3 show 2 delete", s == 200, "got %s" % s)

        crud_flow(u1, "/api/v2/media/journal",
                  {"entry_date": today, "text": "A good day with family.", "mood": "happy", "favourite": 1},
                  {"mood": "calm"}, "v3 journal", "journal")
        s, d = u1.req("/api/v2/media/journal/mood-summary")
        check("v3 journal mood summary", s == 200 and "by_mood" in d, "got %s" % d)
        s, d = u1.req("/api/v2/media/journal/mood-summary?month=bad")
        check("v3 mood summary bad month 400", s == 400, "got %s" % s)

        # v3 negatives
        s, d = u1.req("/api/v2/media/recipes", "POST", {"title": "No ingredients"})
        check("v3 recipe missing ingredients 400", s == 400, "got %s" % s)
        s, d = u1.req("/api/v2/media/playlists", "POST", {"name": "X", "mood": "angry"})
        check("v3 playlist bad mood 400", s == 400, "got %s" % s)
        s, d = u2.req("/api/v2/media/playlists/1")
        check("v3 other-user playlist 403-or-404", s in (403, 404), "got %s" % s)
        s, d = u1.req("/api/v2/media/scheduled-jobs")
        check("v3 scheduled jobs list", s == 200 and any(j["kind"] == "media_plant_water_reminder" for j in d["items"]), "got %s" % d)

        # v3 scheduler executor smoke (in-process, temp DB)
        import sqlite3 as _sq
        sys.path.insert(0, TMP)
        from modules import mod_media as _mm
        _conn = _sq.connect(os.path.join(TMP, "data", "app.db"))
        _conn.row_factory = _sq.Row
        _res = _mm.SCHEDULED_ACTIONS["media_plant_water_reminder"](_conn, {"id": 1}, {"plant_id": 999999, "title": "Water plant test"})
        check("v3 scheduler plant exec", _res.get("reminder_created") is True, "got %s" % _res)
        _n = _conn.execute("SELECT COUNT(*) FROM reminders WHERE user_id=1 AND title='Water plant test'").fetchone()[0]
        check("v3 scheduler plant reminder row", _n >= 1, "got %s" % _n)
        _conn.close()

        # v3 AI intent via chat + approve
        s, d = u1.req("/api/ai/chat", "POST", {"message": "make a playlist happy"})
        pv = d.get("preview") or {}
        check("v3 ai playlist preview", s == 200 and pv.get("kind") == "media_playlist_create", "got %s %s" % (s, d))
        if pv.get("token"):
            s, d = u1.req("/api/ai/approve", "POST", {"token": pv["token"]})
            check("v3 ai playlist approve", s == 200 and d.get("executed") is True, "got %s %s" % (s, d))

        # ---- AI intents through /api/ai/chat
        s, d = u1.req("/api/ai/chat", "POST",
                      {"message": "add to watchlist: The Shawshank Redemption"})
        check("AI watchlist preview", s == 200 and d["preview"] is not None
              and d["preview"]["kind"] == "media_watch_add", str(d))
        token = d["preview"]["token"]
        s, d = u1.req("/api/ai/approve", "POST", {"token": token})
        check("AI approve watchlist", s == 200 and d["executed"] is True
              and d["result"]["watch"]["title"] == "The Shawshank Redemption", str(d))
        s, d = u1.req("/api/ai/chat", "POST",
                      {"message": "add book: Pather Panchali"})
        check("AI book preview", s == 200 and d["preview"] is not None
              and d["preview"]["kind"] == "media_book_add", str(d))
        token = d["preview"]["token"]
        s, d = u1.req("/api/ai/approve", "POST", {"token": token})
        check("AI approve book", s == 200 and d["executed"] is True
              and d["result"]["book"]["title"] == "Pather Panchali", str(d))
        s, d = u1.req("/api/ai/chat", "POST", {"message": "new quote"})
        check("AI new quote (no preview, built-in)", s == 200
              and d["preview"] is None and "built-in" in d["reply"], str(d))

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
