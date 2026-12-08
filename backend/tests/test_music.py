"""Tests for the music v2 module (feature 631 — beyond the 630).
Stdlib only. Copies app/ to /tmp, fresh DB, starts server on PORT=18301,
registers two users, exercises upload (multipart), stream with Range,
favorites, play counts, playlists, delete + ownership, and the manifest.
Prints PASS n/n and exits non-zero on any failure.
"""
import http.cookiejar
import io
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.request
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = ROOT  # this file lives in app/tests/, so the app dir is its grandparent
TMP = "/tmp/v2test_music"
PORT = 18301
BASE = "http://127.0.0.1:%d" % PORT

passed = [0]
total = [0]


def check(name, cond, extra=""):
    total[0] += 1
    if cond:
        passed[0] += 1
        print("PASS %s" % name)
    else:
        print("FAIL %s %s" % (name, extra))


def make_wav(seconds=2.0, freq=440.0, rate=8000):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        frames = b"".join(
            struct.pack("<h", int(12000 * math.sin(2 * math.pi * freq * i / rate)))
            for i in range(int(seconds * rate)))
        w.writeframes(frames)
    return buf.getvalue()


WAV = make_wav()
MP3 = b"ID3\x04\x00\x00\x00\x00\x00\x00" + b"\xff\xfb\x90\x00" + b"\x00" * 200
OGG = b"OggS\x00\x02\x00\x00\x00\x00\x00\x00\x00\x00" + b"\x00" * 100
M4A = b"\x00\x00\x00\x18ftypM4A \x00\x00\x00\x00M4A mp42" + b"\x00" * 100
BAD = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100  # a PNG pretending to be an mp3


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
                return resp.status, resp.headers, resp.read()
        except urllib.error.HTTPError as e:
            return e.code, e.headers, e.read()

    def jreq(self, path, method="GET", body=None):
        s, _h, raw = self.req(path, method, body)
        try:
            return s, json.loads(raw.decode("utf-8") or "{}")
        except Exception:
            return s, {}

    def upload(self, filename, data, fields=None):
        boundary = "----testboundary1234"
        parts = []
        for k, v in (fields or {}).items():
            parts.append(("--" + boundary + "\r\n"
                          'Content-Disposition: form-data; name="%s"\r\n\r\n%s\r\n' % (k, v)).encode())
        parts.append(("--" + boundary + "\r\n"
                      'Content-Disposition: form-data; name="file"; filename="%s"\r\n'
                      "Content-Type: application/octet-stream\r\n\r\n" % filename).encode() + data + b"\r\n")
        parts.append(("--" + boundary + "--\r\n").encode())
        body = b"".join(parts)
        return self.req("/api/v2/music/upload", "POST", raw=body,
                        headers={"Content-Type": "multipart/form-data; boundary=" + boundary})

    def register(self, name, email):
        s, d = self.jreq("/api/auth/register", "POST",
                         {"name": name, "email": email, "password": "Test12345!", "lang": "en"})
        assert s == 201, (s, d)
        self.csrf = d.get("csrf_token")
        assert self.csrf


def main():
    if os.path.exists(TMP):
        shutil.rmtree(TMP)
    shutil.copytree(APP, TMP)
    for root, _dirs, files in os.walk(TMP):
        if "__pycache__" in root:
            shutil.rmtree(root, ignore_errors=True)
    for f in ("data/app.db", "data/email.key"):
        try:
            os.remove(os.path.join(TMP, f))
        except FileNotFoundError:
            pass
    env = dict(os.environ, PORT=str(PORT), CAPTCHA_TEST_MODE="1")
    proc = subprocess.Popen([sys.executable, "server.py"], cwd=TMP, env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                with urllib.request.urlopen(BASE + "/", timeout=2) as r:
                    if r.status == 200:
                        break
            except Exception:
                time.sleep(1)
        else:
            print("FAIL server never started")
            return 1

        a = Client()
        a.register("Alice", "alice@test.com")
        b = Client()
        b.register("Bob", "bob@test.com")

        # ---- manifest ----
        s, d = a.jreq("/api/v2")
        mods = {m["slug"]: m for m in d.get("modules", [])}
        check("manifest has music module with feature 631",
              "music" in mods and mods["music"].get("features") == [631], str(mods.get("music")))
        check("manifest totals 28 modules / 633 features",
              len(d.get("modules", [])) == 28
              and sum(len(m.get("features", [])) for m in d.get("modules", [])) == 633)

        # ---- upload ----
        s, _h, raw = a.upload("tone.wav", WAV, {"title": "Test Tone", "artist": "Tester"})
        d = json.loads(raw.decode() or "{}")
        check("upload WAV 201", s == 201, "got %s %s" % (s, d))
        t1 = (d.get("track") or {})
        check("WAV duration computed (~2s)", t1.get("duration") is not None and abs(t1["duration"] - 2.0) < 0.05, str(t1.get("duration")))
        check("stream_url present", (t1.get("stream_url") or "").startswith("/api/v2/music/stream/"), str(t1))
        s, _h, raw = a.upload("song.mp3", MP3, {"title": "Fake MP3"})
        d = json.loads(raw.decode() or "{}")
        check("upload MP3 201", s == 201, "got %s %s" % (s, d))
        t2 = (d.get("track") or {})
        check("MP3 duration null until played", t2.get("duration") is None, str(t2.get("duration")))
        s, _h, raw = a.upload("sound.ogg", OGG, {"title": "Ogg One"})
        check("upload OGG 201", s == 201, "got %s" % s)
        s, _h, raw = a.upload("tune.m4a", M4A, {"title": "M4A One"})
        check("upload M4A 201", s == 201, "got %s" % s)
        s, _h, raw = a.upload("fake.mp3", BAD, {"title": "Not Audio"})
        check("PNG-as-mp3 rejected 400", s == 400, "got %s" % s)
        s, _h, raw = a.upload("empty.mp3", b"", {"title": "Empty"})
        check("empty file rejected 400", s == 400, "got %s" % s)
        s, _h, raw = a.req("/api/v2/music/upload", "POST", raw=b"not multipart",
                           headers={"Content-Type": "application/json"})
        check("no file -> 400", s == 400, "got %s" % s)

        # ---- list / search / get ----
        s, d = a.jreq("/api/v2/music/tracks")
        check("list 4 tracks", s == 200 and len(d.get("items", [])) == 4, "got %s %s" % (s, d))
        check("list total 4", d.get("total") == 4, str(d.get("total")))
        s, d = a.jreq("/api/v2/music/tracks?q=ogg")
        check("search finds Ogg One", s == 200 and len(d.get("items", [])) == 1
              and d["items"][0]["title"] == "Ogg One", str(d))
        s, d = a.jreq("/api/v2/music/tracks?q=zzzznomatch")
        check("search no-match empty", s == 200 and d.get("items") == [], str(d))
        s, d = b.jreq("/api/v2/music/tracks")
        check("other user sees none of my tracks", s == 200 and d.get("items") == [], str(d))
        s, d = a.jreq("/api/v2/music/tracks/%d" % t1["id"])
        check("get track 200", s == 200 and d.get("track", {}).get("id") == t1["id"], str(d))
        s, d = b.jreq("/api/v2/music/tracks/%d" % t1["id"])
        check("other user get -> 403", s == 403, "got %s" % s)
        s, d = a.jreq("/api/v2/music/tracks/999999")
        check("missing track -> 404", s == 404, "got %s" % s)

        # ---- stream + Range ----
        s, h, raw = a.req(t1["stream_url"])
        check("stream 200 full bytes", s == 200 and raw == WAV, "got %s len=%d" % (s, len(raw)))
        check("stream content-type audio", "audio" in (h.get_content_type() or ""), str(h.get_content_type()))
        s, h, raw = a.req(t1["stream_url"], headers={"Range": "bytes=0-99"})
        check("stream Range 206 + Content-Range", s == 206 and raw == WAV[:100]
              and h.get("Content-Range") == "bytes 0-99/%d" % len(WAV), "got %s %s" % (s, h.get("Content-Range")))
        s, h, raw = a.req(t1["stream_url"], headers={"Range": "bytes=-50"})
        check("stream suffix Range 206 last 50", s == 206 and raw == WAV[-50:], "got %s" % s)
        s, h, raw = a.req(t1["stream_url"], headers={"Range": "bytes=999999-"})
        check("stream out-of-range 416", s == 416 and h.get("Content-Range") == "bytes */%d" % len(WAV), "got %s" % s)
        s, h, raw = b.req(t1["stream_url"])
        check("other user stream -> 403", s == 403, "got %s" % s)
        s, h, raw = a.req("/api/v2/music/stream/999999")
        check("stream missing -> 404", s == 404, "got %s" % s)

        # ---- favorite / played / meta ----
        s, d = a.jreq("/api/v2/music/tracks/%d/favorite" % t1["id"], "POST", {})
        check("favorite on", s == 200 and d.get("track", {}).get("favorite") == 1, str(d))
        s, d = a.jreq("/api/v2/music/tracks?fav=1")
        check("fav filter returns it", s == 200 and len(d.get("items", [])) == 1, str(d))
        s, d = a.jreq("/api/v2/music/tracks/%d/favorite" % t1["id"], "POST", {})
        check("favorite off", s == 200 and d.get("track", {}).get("favorite") == 0, str(d))
        s, d = a.jreq("/api/v2/music/tracks/%d/played" % t1["id"], "POST", {})
        check("mark played count 1", s == 200 and d.get("track", {}).get("play_count") == 1
              and d["track"].get("last_played"), str(d))
        s, d = a.jreq("/api/v2/music/tracks?sort=plays")
        check("sort=plays puts it first", s == 200 and d["items"][0]["id"] == t1["id"], str(d))
        s, d = a.jreq("/api/v2/music/tracks/%d/meta" % t2["id"], "POST", {"duration": 12.5})
        check("meta sets MP3 duration", s == 200 and d.get("track", {}).get("duration") == 12.5, str(d))
        s, d = a.jreq("/api/v2/music/tracks/%d/meta" % t2["id"], "POST", {"duration": 99})
        check("meta does not overwrite", s == 200 and d.get("track", {}).get("duration") == 12.5, str(d))
        s, d = a.jreq("/api/v2/music/tracks/%d/meta" % t2["id"], "POST", {"duration": -3})
        check("meta bad duration 400", s == 400, "got %s" % s)
        s, d = b.jreq("/api/v2/music/tracks/%d/favorite" % t1["id"], "POST", {})
        check("other user favorite -> 403", s == 403, "got %s" % s)

        # ---- playlists ----
        s, d = a.jreq("/api/v2/music/playlists", "POST", {"name": "Evening", "description": "calm"})
        check("playlist create 201", s == 201, "got %s %s" % (s, d))
        pl = (d.get("playlist") or {})
        s, d = a.jreq("/api/v2/music/playlists/%d/tracks" % pl["id"], "POST", {"track_id": t1["id"]})
        check("add track to playlist 201", s == 201, "got %s %s" % (s, d))
        s, d = a.jreq("/api/v2/music/playlists/%d/tracks" % pl["id"], "POST", {"track_id": t1["id"]})
        check("duplicate add -> 400", s == 400, "got %s" % s)
        s, d = a.jreq("/api/v2/music/playlists/%d/tracks" % pl["id"], "POST", {"track_id": t2["id"]})
        check("add second track 201", s == 201, "got %s" % s)
        s, d = a.jreq("/api/v2/music/playlists/%d" % pl["id"])
        check("get playlist has 2 tracks", s == 200 and len(d.get("playlist", {}).get("tracks", [])) == 2, str(d))
        s, d = a.jreq("/api/v2/music/playlists/%d/tracks/%d" % (pl["id"], t2["id"]), "DELETE")
        check("remove track from playlist", s == 200, "got %s" % s)
        s, d = a.jreq("/api/v2/music/playlists/%d/tracks/%d" % (pl["id"], t2["id"]), "DELETE")
        check("remove again -> 404", s == 404, "got %s" % s)
        s, d = b.jreq("/api/v2/music/playlists/%d/tracks" % pl["id"], "POST", {"track_id": t1["id"]})
        check("other user add to my playlist -> 403", s == 403, "got %s" % s)
        s, d = a.jreq("/api/v2/music/playlists/%d" % pl["id"], "PUT", {"name": "Evening 2"})
        check("playlist rename", s == 200 and d.get("playlist", {}).get("name") == "Evening 2", str(d))
        s, d = a.jreq("/api/v2/music/playlists", "POST", {"name": ""})
        check("playlist empty name -> 400", s == 400, "got %s" % s)
        s, d = a.jreq("/api/v2/music/playlists/%d" % pl["id"], "DELETE")
        check("playlist delete", s == 200, "got %s" % s)
        s, d = a.jreq("/api/v2/music/playlists/%d" % pl["id"])
        check("playlist gone 404", s == 404, "got %s" % s)

        # ---- delete track (file gone too) ----
        s, d = b.jreq("/api/v2/music/tracks/%d" % t1["id"], "DELETE")
        check("other user delete -> 403", s == 403, "got %s" % s)
        s, d = a.jreq("/api/v2/music/tracks/%d" % t1["id"], "DELETE")
        check("delete track 200", s == 200, "got %s" % s)
        s, d = a.jreq("/api/v2/music/tracks/%d" % t1["id"])
        check("deleted track gone 404", s == 404, "got %s" % s)
        s, h, raw = a.req(t1["stream_url"])
        check("deleted track stream 404", s == 404, "got %s" % s)
        left = os.listdir(os.path.join(TMP, "uploads", "music"))
        check("file removed from disk", len(left) == 3, str(left))

        print("PASS %d/%d" % (passed[0], total[0]))
        return 0 if passed[0] == total[0] else 1
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    sys.exit(main())
