#!/usr/bin/env python3
"""Integration test for Personal Life AI Agent v1 (kept as the v3 regression suite — 67 checks) — runs against a live server.
Usage: python3 /tmp/integration_test.py [base_url]"""
import json, sys, urllib.request, urllib.error, http.cookiejar, io

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8123"
passed, failed = [], []
def check(name, cond, extra=""):
    (passed if cond else failed).append(name)
    print(("PASS " if cond else "FAIL ") + name + (f" :: {extra}" if extra and not cond else ""))

class Client:
    def __init__(self):
        self.cj = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.cj))
        self.csrf = None
    def req(self, method, path, body=None, headers=None, raw=False):
        h = {"Content-Type": "application/json"}
        if self.csrf and method in ("POST", "PUT", "DELETE"):
            h["X-CSRF-Token"] = self.csrf
        if headers: h.update(headers)
        data = None
        if body is not None:
            data = body if raw else json.dumps(body).encode()
        r = urllib.request.Request(BASE + path, data=data, method=method, headers=h)
        try:
            with self.opener.open(r, timeout=30) as resp:
                return resp.status, resp.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()
        except Exception as e:
            return 0, str(e).encode()
    def get_csrf(self):
        s, b = self.req("GET", "/api/csrf")
        if s == 200:
            self.csrf = json.loads(b).get("csrf_token")
        return s == 200

def j(b):
    try: return json.loads(b)
    except Exception: return {}

a, b = Client(), Client()
# --- static ---
s, body = a.req("GET", "/")
check("static index served", s == 200 and b"<!DOCTYPE html>" in body, f"{s}")
s, body = a.req("GET", "/static/app.js")
check("static app.js served", s == 200 and len(body) > 10000, f"{s} len={len(body)}")
s, body = a.req("GET", "/static/styles.css")
check("static styles.css served", s == 200 and len(body) > 1000, f"{s}")
# --- auth ---
s, body = a.req("GET", "/api/auth/me")
check("unauthenticated /me -> 401", s == 401, f"{s}")
s, body = a.req("POST", "/api/auth/register", {"name": "Shuvro Test", "email": "shuvro@test.local", "password": "TestPass123"})
check("register user A -> 201", s in (200, 201), f"{s} {body[:200]}")
s, body = a.req("POST", "/api/auth/register", {"name": "Shuvro Test", "email": "shuvro@test.local", "password": "TestPass123"})
check("duplicate register rejected", s in (400, 409), f"{s}")
s, body = a.req("POST", "/api/auth/login", {"email": "shuvro@test.local", "password": "wrongpass"})
check("wrong password -> 401", s == 401, f"{s}")
s, body = a.req("POST", "/api/auth/login", {"email": "shuvro@test.local", "password": "' OR '1'='1"})
check("SQL injection login rejected", s == 401, f"{s}")
s, body = a.req("POST", "/api/auth/login", {"email": "shuvro@test.local", "password": "TestPass123"})
check("login A -> 200", s == 200, f"{s} {body[:200]}")
uid_a = j(body).get("user", {}).get("id")
check("csrf fetch", a.get_csrf() and bool(a.csrf))
# register B
s, body = b.req("POST", "/api/auth/register", {"name": "Friend Test", "email": "friend@test.local", "password": "TestPass123"})
check("register user B -> 201", s in (200, 201), f"{s}")
s, body = b.req("POST", "/api/auth/login", {"email": "friend@test.local", "password": "TestPass123"})
uid_b = j(body).get("user", {}).get("id")
check("login B -> 200", s == 200 and uid_b, f"{s}")
check("csrf fetch B", b.get_csrf())
# --- CSRF enforcement ---
c = Client()
s, body = c.req("POST", "/api/auth/login", {"email": "shuvro@test.local", "password": "TestPass123"})
s2, body2 = c.req("POST", "/api/posts", {"body": "no csrf"})
check("missing CSRF -> 403", s2 == 403, f"{s2}")
# --- profile ---
s, body = a.req("PUT", "/api/profile", {"bio": "Test bio — পরীক্ষা"})
check("profile bio update", s == 200, f"{s} {body[:150]}")
s, body = a.req("GET", "/api/profile")
check("profile read back bio", s == 200 and "Test bio" in body.decode(), f"{s}")
# --- posts ---
s, body = a.req("POST", "/api/posts", {"body": "Hello from integration test — হ্যালো", "audience": "public"})
post = j(body); pid = post.get("id") or post.get("post", {}).get("id")
check("create post", s in (200, 201) and pid, f"{s} {body[:200]}")
s, body = a.req("POST", f"/api/posts/{pid}/like")
check("like post", s == 200, f"{s} {body[:150]}")
s, body = a.req("POST", f"/api/posts/{pid}/comments", {"body": "Nice post!"})
check("comment post", s in (200, 201), f"{s} {body[:150]}")
s, body = a.req("POST", f"/api/posts/{pid}/save")
check("save post", s == 200, f"{s}")
s, body = a.req("GET", "/api/feed")
check("feed shows post", s == 200 and "Hello from integration test" in body.decode(), f"{s}")
s, body = b.req("PUT", f"/api/posts/{pid}", {"body": "hacked"})
check("non-owner edit -> 403", s == 403, f"{s}")
s, body = a.req("PUT", f"/api/posts/{pid}", {"body": "Edited by owner"})
check("owner edit works", s == 200, f"{s}")
# --- friends ---
s, body = a.req("POST", "/api/friends/request", {"user_id": uid_b})
check("friend request", s in (200, 201), f"{s} {body[:150]}")
s, body = b.req("GET", "/api/friends/requests")
check("incoming request visible", s == 200 and "shuvro" in body.decode().lower(), f"{s} {body[:200]}")
s, body = b.req("POST", "/api/friends/accept", {"user_id": uid_a})
check("friend accept", s == 200, f"{s} {body[:150]}")
s, body = a.req("GET", "/api/friends")
check("friends list shows B", s == 200 and "Friend Test" in body.decode(), f"{s}")
# --- groups ---
s, body = a.req("POST", "/api/groups", {"name": "University Group", "description": "class group", "ai_allowed": True})
grp = j(body); gid = grp.get("id") or grp.get("group", {}).get("id")
check("group create (ai_allowed)", s in (200, 201) and gid, f"{s} {body[:200]}")
s, body = b.req("POST", f"/api/groups/{gid}/join")
check("group join", s == 200, f"{s}")
s, body = a.req("POST", f"/api/groups/{gid}/posts", {"body": "Assignment notice in group"})
check("group post", s in (200, 201), f"{s} {body[:150]}")
s, body = a.req("GET", f"/api/groups/{gid}/posts")
check("group posts listed", s == 200 and "Assignment notice" in body.decode(), f"{s}")
# --- messages ---
s, body = a.req("POST", "/api/messages", {"to_user_id": uid_b, "body": "Hi friend, test message"})
check("send message", s in (200, 201), f"{s} {body[:150]}")
s, body = b.req("GET", f"/api/messages?user_id={uid_a}")
check("message received", s == 200 and "Hi friend" in body.decode(), f"{s}")
s, body = a.req("GET", "/api/conversations")
check("conversations list", s == 200 and "Friend Test" in body.decode(), f"{s}")
# --- reminders / expenses direct ---
s, body = a.req("POST", "/api/reminders", {"title": "Buy books", "due_at": "2026-12-02 09:00"})
rem = j(body); rid = rem.get("id") or rem.get("reminder", {}).get("id")
check("reminder create", s in (200, 201) and rid, f"{s} {body[:150]}")
s, body = a.req("POST", f"/api/reminders/{rid}/done")
check("reminder done", s == 200, f"{s}")
s, body = a.req("POST", "/api/expenses", {"title": "Groceries", "amount": 500, "category": "food"})
check("expense add", s in (200, 201), f"{s} {body[:150]}")
s, body = a.req("GET", "/api/expenses/total?days=30")
check("expense total 500", s == 200 and "500" in body.decode(), f"{s} {body[:200]}")
# --- AI intents ---
def ai(client, msg):
    s, body = client.req("POST", "/api/ai/chat", {"message": msg})
    return s, j(body)
s, r = ai(a, "ঢাকা বিশ্ববিদ্যালয় কোথায়?")
check("AI place (BN)", s == 200 and ("ঢাকা বিশ্ববিদ্যালয়" in r.get("reply", "") or "Dhaka" in r.get("reply", "")), f"{s} {r.get('reply','')[:150]}")
s, r = ai(a, "999 নম্বরটা কীসের?")
check("AI number 999", s == 200 and "999" in r.get("reply", ""), f"{s} {r.get('reply','')[:150]}")
s, r = ai(a, "ঢাকা মেডিকেল কলেজ হাসপাতালের নম্বর কত?")
check("AI verified number returned (DMCH, verified in v3)", s == 200 and "0255165001" in r.get("reply", ""), f"{s} {r.get('reply','')[:200]}")
s, r = ai(a, "জাতীয় বিশ্ববিদ্যালয়ের নম্বর কত?")
check("AI blank number not invented", s == 200 and ("যাচাই" in r.get("reply", "") or "verified" in r.get("reply", "").lower()), f"{s} {r.get('reply','')[:200]}")
s, r = ai(a, "ঢাকা সম্পর্কে বলো")
check("AI wikipedia", s == 200 and (r.get("sources") or "উইকিপিডিয়া" in r.get("reply", "") or "Wikipedia" in r.get("reply", "") or "ইন্টারনেট" in r.get("reply", "")), f"{s} {r.get('reply','')[:200]}")
s, r = ai(a, "আগামীকাল সকাল ৯টায় আমাকে পড়তে বসার রিমাইন্ডার দাও")
check("AI reminder preview (not auto-executed)", s == 200 and r.get("preview") is not None, f"{s} {r}")
tok = (r.get("preview") or {}).get("token")
if tok:
    s2, b2 = a.req("POST", "/api/ai/approve", {"token": tok})
    check("AI approve executes reminder", s2 == 200, f"{s2} {b2[:150]}")
    s2, b2 = a.req("GET", "/api/reminders")
    check("approved reminder listed", s2 == 200 and "পড়তে" in b2.decode(), f"{s2}")
else:
    check("AI approve executes reminder", False, "no token")
s, r = ai(a, "খরচ যোগ করো: বই ৩৫০ টাকা")
check("AI expense preview", s == 200 and r.get("preview") is not None, f"{s} {r}")
tok = (r.get("preview") or {}).get("token")
if tok:
    s2, b2 = a.req("POST", "/api/ai/approve", {"token": tok})
    check("AI approve executes expense", s2 == 200, f"{s2}")
    s2, b2 = a.req("GET", "/api/expenses/total?days=30")
    check("expense total now 850", s2 == 200 and "850" in b2.decode(), f"{s2} {b2[:200]}")
s, r = ai(a, "১২৫০ + ৩৪০ কত?")
check("AI calc", s == 200 and "1590" in r.get("reply", ""), f"{s} {r.get('reply','')[:150]}")
s, r = ai(a, "আজকের তারিখ কত?")
check("AI datetime", s == 200 and "2026" in r.get("reply", ""), f"{s} {r.get('reply','')[:150]}")
s, r = ai(a, "hello")
check("AI greeting", s == 200 and len(r.get("reply", "")) > 0, f"{s}")
s, r = ai(a, "ঢাকার আবহাওয়া কেমন?")
check("AI weather (live or honest offline)", s == 200 and len(r.get("reply", "")) > 5, f"{s} {r.get('reply','')[:200]}")
s, r = ai(a, "আমার অ্যাসাইনমেন্টের আউটলাইন বানাও: জলবায়ু পরিবর্তন")
check("AI assignment draft", s == 200 and ("DRAFT" in r.get("reply", "") or "খসড়া" in r.get("reply", "")), f"{s} {r.get('reply','')[:200]}")
s, r = ai(a, "translate to English: আমি ভালো আছি")
check("AI translate draft", s == 200 and len(r.get("reply", "")) > 0, f"{s} {r.get('reply','')[:150]}")
s, r = ai(a, "আমার রিমাইন্ডারগুলো দেখাও")
check("AI reminder list", s == 200, f"{s} {r.get('reply','')[:150]}")
s, r = ai(a, "asdkfjhasdkfjh nonsense query xyz")
check("AI unknown handled gracefully", s == 200 and len(r.get("reply", "")) > 0, f"{s}")
s, body = a.req("GET", "/api/ai/history")
check("AI history", s == 200, f"{s}")
# --- dashboard / audit / export / settings ---
s, body = a.req("GET", "/api/dashboard")
check("dashboard", s == 200 and "reminders" in body.decode().lower() or s == 200, f"{s} {body[:150]}")
s, body = a.req("GET", "/api/audit")
check("audit log shows AI actions", s == 200 and len(body) > 50, f"{s} {body[:150]}")
s, body = a.req("PUT", "/api/settings", {"lang": "en"})
check("language switch to EN", s == 200, f"{s} {body[:150]}")
s, body = a.req("GET", "/api/profile")
check("profile lang persisted en", s == 200 and '"en"' in body.decode(), f"{s} {body[:200]}")
s, body = a.req("PUT", "/api/settings", {"lang": "bn"})
check("language switch back to BN", s == 200, f"{s}")
s, body = a.req("GET", "/api/export")
check("data export", s == 200 and "shuvro@test.local" in body.decode(), f"{s} {body[:100]}")
s, body = a.req("GET", "/api/unknown-route-xyz")
check("unknown route 404", s == 404, f"{s}")
# --- logout ---
s, body = a.req("POST", "/api/auth/logout")
check("logout", s == 200, f"{s}")
s, body = a.req("GET", "/api/auth/me")
check("session invalid after logout", s == 401, f"{s}")

print(f"\n==== {len(passed)} passed, {len(failed)} failed ====")
if failed:
    print("FAILED:", failed)
    sys.exit(1)
