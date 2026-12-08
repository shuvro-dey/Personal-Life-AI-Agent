"""Tests for mod_storage (feature 632, beyond the original 630) — a
Google-Drive-like personal drive: upload, folders, search, preview,
friends-only sharing, trash, usage, and the read-only "All files" view
that includes the Music app's tracks.

Stdlib only. Copies app/ to /tmp, fresh DB, starts server on PORT=18041.
Usage: python3 app/tests/test_storage.py   (from the repo root)
"""
import http.cookiejar
import io
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
APP = os.path.join(ROOT, "app")
TMP = "/tmp/v2test_storage"
PORT = 18041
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
TEXT_BYTES = b"Hello Storage\nThis is a test note.\nSecond line.\n"
HTML_BYTES = b"<html><head><title>x</title></head><body><script>alert(1)</script></body></html>"
EXE_BYTES = b"MZ" + b"\x00" * 100


def make_wav():
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(b"\x00\x00" * 8000)  # 1 second of silence
    return buf.getvalue()


def multipart(fields, files):
    """(body_bytes, content_type) for one multipart/form-data request."""
    boundary = "----testboundary" + uuid.uuid4().hex
    body = b""
    for k, v in (fields or {}).items():
        body += ("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n"
                 % (boundary, k, v)).encode("utf-8")
    for k, (fn, data) in (files or {}).items():
        body += ("--%s\r\nContent-Disposition: form-data; name=\"%s\"; filename=\"%s\"\r\n"
                 "Content-Type: application/octet-stream\r\n\r\n"
                 % (boundary, k, fn)).encode("utf-8") + data + b"\r\n"
    body += ("--%s--\r\n" % boundary).encode("utf-8")
    return body, "multipart/form-data; boundary=" + boundary


class Client:
    def __init__(self):
        self.cj = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.cj))
        self.csrf = None
        self.uid = None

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
            with self.opener.open(r, timeout=20) as resp:
                return resp.status, resp.headers, resp.read()
        except urllib.error.HTTPError as e:
            return e.code, e.headers, e.read()

    def jreq(self, path, method="GET", body=None, raw=None, headers=None):
        s, _h, raw_b = self.req(path, method, body, raw, headers)
        try:
            return s, json.loads(raw_b.decode("utf-8") or "{}")
        except Exception:
            return s, {}

    def upload(self, filename, data, folder_id=None):
        fields = {}
        if folder_id is not None:
            fields["folder_id"] = str(folder_id)
        body, ctype = multipart(fields, {"file": (filename, data)})
        return self.jreq("/api/v2/storage/upload", "POST", raw=body,
                         headers={"Content-Type": ctype})

    def register(self, name, email):
        s, d = self.jreq("/api/auth/register", "POST",
                         {"name": name, "email": email, "password": "Test12345!"})
        assert s in (200, 201), (s, d)
        self.csrf = d.get("csrf_token")
        self.uid = (d.get("user") or {}).get("id")
        assert self.csrf and self.uid, d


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

        a, b, c = Client(), Client(), Client()
        a.register("Owner A", "owner@test.local")
        b.register("Friend B", "friendb@test.local")
        c.register("Stranger C", "stranger@test.local")
        check("register 3 users", a.uid and b.uid and c.uid)

        # ---- friends: A <-> B only ----
        s, d = a.jreq("/api/friends/request", "POST", {"user_id": b.uid})
        check("friend request A->B", s in (200, 201), "got %s %s" % (s, d))
        s, d = b.jreq("/api/friends/accept", "POST", {"user_id": a.uid})
        check("friend accept B", s == 200, "got %s %s" % (s, d))
        s, d = a.jreq("/api/friends")
        check("friends list shows B", s == 200 and any(
            f.get("name") == "Friend B" for f in d.get("friends", [])), "got %s" % d)

        # ---- manifest ----
        s, d = a.jreq("/api/v2")
        mods = {m["slug"]: m for m in d.get("modules", [])}
        check("manifest has storage 632", mods.get("storage", {}).get("features") == [632], "got %s" % mods.get("storage"))
        check("manifest has music 631", mods.get("music", {}).get("features") == [631], "got %s" % mods.get("music"))

        # ---- uploads ----
        s, d = a.upload("photo.png", PNG_1X1)
        check("upload PNG 201", s == 201 and d.get("file", {}).get("name") == "photo.png", "got %s %s" % (s, d))
        img_id = (d.get("file") or {}).get("id")
        img_stored = (d.get("file") or {}).get("stored_name")
        s, d = a.upload("notes.txt", TEXT_BYTES)
        check("upload TXT 201", s == 201, "got %s %s" % (s, d))
        txt_id = (d.get("file") or {}).get("id")
        wav = make_wav()
        s, d = a.upload("song.wav", wav)
        check("upload WAV 201", s == 201, "got %s %s" % (s, d))
        wav_id = (d.get("file") or {}).get("id")
        s, d = a.upload("page.html", HTML_BYTES)
        check("upload HTML 201 (stored, never rendered)", s == 201, "got %s %s" % (s, d))
        html_id = (d.get("file") or {}).get("id")
        s, d = a.upload("evil.exe", EXE_BYTES)
        check("upload EXE rejected 400", s == 400, "got %s %s" % (s, d))
        s, d = a.upload("empty.txt", b"")
        check("upload empty file rejected 400", s == 400, "got %s %s" % (s, d))
        s, d = a.upload("../../etc/passwd", TEXT_BYTES)
        check("upload traversal name rejected 400", s == 400, "got %s %s" % (s, d))

        # ---- list + usage ----
        s, d = a.jreq("/api/v2/storage/files")
        check("list root has 4 files", s == 200 and len(d.get("items", [])) == 4, "got %s %s" % (s, d))
        total = len(PNG_1X1) + len(TEXT_BYTES) + len(wav) + len(HTML_BYTES)
        s, d = a.jreq("/api/v2/storage/usage")
        check("usage sums sizes", s == 200 and d.get("used_bytes") == total and d.get("file_count") == 4,
              "got %s" % d)
        check("usage quota is 5GB soft", d.get("quota_bytes") == 5 * 1024 * 1024 * 1024, "got %s" % d)

        # ---- folders: create, move, rename, delete rules ----
        s, d = a.jreq("/api/v2/storage/folders", "POST", {"name": "Docs"})
        check("create folder 201", s == 201, "got %s %s" % (s, d))
        folder_id = (d.get("folder") or {}).get("id")
        s, d = a.jreq("/api/v2/storage/files/%d/move" % txt_id, "POST", {"folder_id": folder_id})
        check("move file into folder", s == 200 and d.get("file", {}).get("folder_id") == folder_id, "got %s %s" % (s, d))
        s, d = a.jreq("/api/v2/storage/files?folder_id=%d" % folder_id)
        check("folder lists 1 file", s == 200 and len(d.get("items", [])) == 1, "got %s" % d)
        s, d = a.jreq("/api/v2/storage/files")
        check("root now has 3 files", s == 200 and len(d.get("items", [])) == 3, "got %s" % d)
        s, d = a.jreq("/api/v2/storage/folders/%d" % folder_id, "DELETE")
        check("delete non-empty folder rejected 400", s == 400, "got %s %s" % (s, d))
        s, d = a.jreq("/api/v2/storage/folders/%d" % folder_id, "PUT", {"name": "Docs2"})
        check("rename folder", s == 200 and d.get("folder", {}).get("name") == "Docs2", "got %s %s" % (s, d))
        s, d = a.jreq("/api/v2/storage/folders", "POST", {"name": "Sub", "parent_id": folder_id})
        check("create subfolder", s == 201, "got %s %s" % (s, d))
        sub_id = (d.get("folder") or {}).get("id")
        s, d = a.jreq("/api/v2/storage/folders/%d/move" % folder_id, "POST", {"parent_id": sub_id})
        check("move folder into own subfolder rejected 400", s == 400, "got %s %s" % (s, d))
        s, d = a.jreq("/api/v2/storage/folders/%d/move" % folder_id, "POST", {"parent_id": folder_id})
        check("move folder into itself rejected 400", s == 400, "got %s %s" % (s, d))

        # ---- rename / star / search ----
        s, d = a.jreq("/api/v2/storage/files/%d" % img_id, "PUT", {"name": "sunset.png"})
        check("rename file", s == 200 and d.get("file", {}).get("name") == "sunset.png", "got %s %s" % (s, d))
        s, d = a.jreq("/api/v2/storage/files/%d" % img_id, "PUT", {"name": "../evil"})
        check("rename traversal rejected 400", s == 400, "got %s %s" % (s, d))
        s, d = a.jreq("/api/v2/storage/files/%d" % img_id, "PUT", {"name": "a/b.png"})
        check("rename with slash rejected 400", s == 400, "got %s %s" % (s, d))
        s, d = a.jreq("/api/v2/storage/files/%d/star" % img_id, "POST", {})
        check("star file", s == 200 and d.get("file", {}).get("starred") == 1, "got %s %s" % (s, d))
        s, d = a.jreq("/api/v2/storage/files?view=starred")
        check("starred view lists it", s == 200 and any(i["id"] == img_id for i in d.get("items", [])), "got %s" % d)
        s, d = a.jreq("/api/v2/storage/files?q=notes")
        check("search finds notes.txt", s == 200 and any(i["id"] == txt_id for i in d.get("items", [])), "got %s" % d)
        s, d = a.jreq("/api/v2/storage/files?q=zzzznomatch")
        check("search no-match empty", s == 200 and d.get("items") == [], "got %s" % d)

        # ---- preview + download (exact bytes) ----
        s, h, raw = a.req("/api/v2/storage/files/%d/preview" % img_id)
        check("preview PNG 200 + exact bytes", s == 200 and raw == PNG_1X1 and "image/png" in h.get("Content-Type", ""), "got %s %s" % (s, h.get("Content-Type")))
        check("preview has nosniff", "nosniff" in h.get("X-Content-Type-Options", ""), "got %s" % h.get("X-Content-Type-Options"))
        s, h, raw = a.req("/api/v2/storage/files/%d/preview" % txt_id)
        check("preview TXT 200 + exact bytes", s == 200 and raw == TEXT_BYTES, "got %s" % s)
        s, d = a.jreq("/api/v2/storage/files/%d/preview" % html_id)
        check("preview HTML rejected 400 (never rendered)", s == 400, "got %s %s" % (s, d))
        s, h, raw = a.req("/api/v2/storage/files/%d/preview" % img_id, headers={"Range": "bytes=0-3"})
        check("preview Range 206", s == 206 and raw == PNG_1X1[:4], "got %s %s" % (s, len(raw)))
        s, h, raw = a.req("/api/v2/storage/files/%d/download" % txt_id)
        check("download TXT exact bytes + attachment", s == 200 and raw == TEXT_BYTES and "attachment" in h.get("Content-Disposition", ""), "got %s %s" % (s, h.get("Content-Disposition")))

        # ---- sharing: friend yes, stranger no ----
        s, d = a.jreq("/api/v2/storage/files/%d/share" % img_id, "POST", {"user_id": b.uid})
        check("share with friend 201", s == 201, "got %s %s" % (s, d))
        s, d = a.jreq("/api/v2/storage/files/%d/share" % img_id, "POST", {"user_id": b.uid})
        check("share twice rejected 400", s == 400, "got %s %s" % (s, d))
        s, d = a.jreq("/api/v2/storage/files/%d/share" % img_id, "POST", {"user_id": c.uid})
        check("share with non-friend rejected 403", s == 403, "got %s %s" % (s, d))
        s, d = a.jreq("/api/v2/storage/files/%d/share" % img_id, "POST", {"user_id": 99999})
        check("share with unknown user 404", s == 404, "got %s %s" % (s, d))
        s, d = a.jreq("/api/v2/storage/files/%d/share" % img_id, "POST", {"user_id": a.uid})
        check("share with self rejected 400", s == 400, "got %s %s" % (s, d))
        s, d = b.jreq("/api/v2/storage/shared")
        check("friend sees file in shared-with-me", s == 200 and any(i["id"] == img_id for i in d.get("items", [])), "got %s" % d)
        s, h, raw = b.req("/api/v2/storage/files/%d/download" % img_id)
        check("friend downloads exact bytes", s == 200 and raw == PNG_1X1, "got %s" % s)
        s, h, raw = b.req("/api/v2/storage/files/%d/preview" % img_id)
        check("friend previews", s == 200 and raw == PNG_1X1, "got %s" % s)
        s, d = c.jreq("/api/v2/storage/files/%d" % img_id)
        check("stranger get -> 403", s == 403, "got %s %s" % (s, d))
        s, h, raw = c.req("/api/v2/storage/files/%d/download" % img_id)
        check("stranger download -> 403", s == 403, "got %s" % s)
        s, d = b.jreq("/api/v2/storage/files/%d/star" % img_id, "POST", {})
        check("friend cannot star owner's file 403", s == 403, "got %s %s" % (s, d))
        s, d = b.jreq("/api/v2/storage/files/%d" % img_id, "PUT", {"name": "hacked.png"})
        check("friend cannot rename owner's file 403", s == 403, "got %s %s" % (s, d))
        s, d = c.jreq("/api/v2/storage/shared")
        check("stranger shared-with-me empty", s == 200 and d.get("items") == [], "got %s" % d)

        # ---- unshare ----
        s, d = a.jreq("/api/v2/storage/files/%d/share/%d" % (img_id, b.uid), "DELETE")
        check("unshare 200", s == 200, "got %s %s" % (s, d))
        s, h, raw = b.req("/api/v2/storage/files/%d/download" % img_id)
        check("ex-friend download -> 403", s == 403, "got %s" % s)

        # ---- trash / restore / permanent delete ----
        s, d = a.jreq("/api/v2/storage/files/%d" % txt_id, "DELETE")
        check("permanent delete without trash rejected 400", s == 400, "got %s %s" % (s, d))
        s, d = a.jreq("/api/v2/storage/files/%d/trash" % txt_id, "POST", {})
        check("trash file", s == 200 and d.get("file", {}).get("deleted_at"), "got %s %s" % (s, d))
        s, d = a.jreq("/api/v2/storage/files")
        check("trashed file hidden from drive", s == 200 and all(i["id"] != txt_id for i in d.get("items", [])), "got %s" % d)
        s, d = a.jreq("/api/v2/storage/files?view=trash")
        check("trash view lists it", s == 200 and any(i["id"] == txt_id for i in d.get("items", [])), "got %s" % d)
        s, h, raw = a.req("/api/v2/storage/files/%d/download" % txt_id)
        check("trashed file download rejected 400", s == 400, "got %s" % s)
        s, d = a.jreq("/api/v2/storage/files/%d/restore" % txt_id, "POST", {})
        check("restore file", s == 200 and not d.get("file", {}).get("deleted_at"), "got %s %s" % (s, d))
        s, d = a.jreq("/api/v2/storage/files/%d/trash" % txt_id, "POST", {})
        check("trash again", s == 200, "got %s" % s)
        txt_stored = (d.get("file") or {}).get("stored_name")
        disk_path = os.path.join(TMP, "uploads", "files", txt_stored)
        check("file exists on disk before delete", os.path.isfile(disk_path), disk_path)
        s, d = a.jreq("/api/v2/storage/files/%d" % txt_id, "DELETE")
        check("permanent delete from trash 200", s == 200, "got %s %s" % (s, d))
        check("file gone from disk", not os.path.exists(disk_path), disk_path)
        s, d = a.jreq("/api/v2/storage/files/%d" % txt_id)
        check("deleted file get -> 404", s == 404, "got %s" % s)

        # ---- folder cleanup: move file out, delete folder + subfolder ----
        s, d = a.jreq("/api/v2/storage/files/%d/move" % wav_id, "POST", {"folder_id": folder_id})
        check("move wav into folder for cleanup check", s == 200, "got %s %s" % (s, d))
        s, d = a.jreq("/api/v2/storage/folders/%d" % folder_id, "DELETE")
        check("delete folder with subfolder rejected 400", s == 400, "got %s %s" % (s, d))
        s, d = a.jreq("/api/v2/storage/folders/%d" % sub_id, "DELETE")
        check("delete empty subfolder 200", s == 200, "got %s %s" % (s, d))
        s, d = a.jreq("/api/v2/storage/files/%d/move" % wav_id, "POST", {"folder_id": None})
        check("move wav back to root", s == 200, "got %s %s" % (s, d))
        s, d = a.jreq("/api/v2/storage/folders/%d" % folder_id, "DELETE")
        check("delete now-empty folder 200", s == 200, "got %s %s" % (s, d))

        # ---- all-files view: storage + music tracks (read-only) ----
        s, d = a.jreq("/api/v2/storage/all-files")
        check("all-files lists storage files", s == 200 and any(
            i.get("source") == "storage" and i["id"] == img_id for i in d.get("items", [])), "got %s" % d)
        # upload a real music track, then check it appears read-only here
        body, ctype = multipart({}, {"file": ("mytune.wav", wav)})
        s, d = a.jreq("/api/v2/music/upload", "POST", raw=body, headers={"Content-Type": ctype})
        check("music track upload 201", s == 201, "got %s %s" % (s, d))
        s, d = a.jreq("/api/v2/storage/all-files")
        music_items = [i for i in d.get("items", []) if i.get("source") == "music"]
        check("all-files lists music track read-only", s == 200 and len(music_items) == 1
              and music_items[0].get("read_only") is True, "got %s" % d)
        s, d = a.jreq("/api/v2/storage/usage")
        check("usage reports music bytes", s == 200 and d.get("music_bytes") == len(wav), "got %s" % d)

        print("\n================ TALLY ================")
        print("PASS: %d   FAIL: %d   TOTAL: %d" % (passed, failed, passed + failed))
        return 1 if failed else 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    sys.exit(main())
