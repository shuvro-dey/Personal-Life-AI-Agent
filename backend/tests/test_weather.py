"""Tests for mod_weather (premium Weather view).
Stdlib only. Copies app/ to /tmp, starts a fresh server, exercises the
read-only weather endpoints. Live Open-Meteo/Nominatim may be
rate-limited from this machine, so the suite accepts the honest 503
(service not responding) as a PASS for the live-data checks — but the
payload SHAPE is asserted strictly whenever the service answers.
Usage: python3 app/tests/test_weather.py   (run from repo root)
Prints PASS n/n, exits non-zero on any failure.
"""
import http.cookiejar
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

PORT = 18141
BASE = "http://127.0.0.1:%d" % PORT
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
APP = os.path.join(ROOT, "app")
TMP = "/tmp/v2test_weather"

PASSED = [0]
FAILED = []


def check(name, cond, extra=""):
    if cond:
        PASSED[0] += 1
        print("PASS %s" % name)
    else:
        FAILED.append(name)
        print("FAIL %s %s" % (name, extra))


def make_opener():
    cj = http.cookiejar.CookieJar()
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))


def req(opener, method, path, body=None, csrf=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(BASE + path, data=data, method=method)
    r.add_header("Content-Type", "application/json")
    if csrf:
        r.add_header("X-CSRF-Token", csrf)
    try:
        with opener.open(r, timeout=15) as resp:
            return resp.status, json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except Exception:
            return e.code, {}


def main():
    shutil.rmtree(TMP, ignore_errors=True)
    shutil.copytree(APP, TMP)
    dbpath = os.path.join(TMP, "data", "app.db")
    if os.path.exists(dbpath):
        os.remove(dbpath)
    env = dict(os.environ, PORT=str(PORT), CAPTCHA_TEST_MODE="1")
    proc = subprocess.Popen([sys.executable, "server.py"], cwd=TMP, env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        op = make_opener()
        for _ in range(50):
            try:
                with urllib.request.urlopen(BASE + "/", timeout=5) as resp:
                    if resp.status == 200:
                        break
            except Exception:
                time.sleep(0.2)
        else:
            print("FAIL server did not start")
            return 1

        # --- auth (register does not log in — log in explicitly) ---
        s, d = req(op, "POST", "/api/auth/register",
                   {"name": "Wx Test", "email": "wx@test.local",
                    "password": "TestPass123", "lang": "en"})
        check("register wx user", s in (200, 201), "%s %s" % (s, d))
        s, d = req(op, "POST", "/api/auth/login",
                   {"email": "wx@test.local", "password": "TestPass123"})
        check("login wx user", s == 200, "%s" % s)
        s, d = req(op, "GET", "/api/csrf")
        csrf = d.get("csrf_token") or ""
        check("csrf fetched", bool(csrf))

        # --- manifest ---
        s, d = req(op, "GET", "/api/v2")
        mods = {m["slug"]: m for m in d.get("modules", [])}
        check("manifest has weather module (no new feature IDs)",
              "weather" in mods and mods["weather"].get("features") == []
              and mods["weather"].get("group_en") == "Travel", str(mods.get("weather")))
        check("manifest totals 28 modules / 633 features",
              len(d.get("modules", [])) == 28
              and sum(len(m.get("features", [])) for m in d.get("modules", [])) == 633,
              "modules=%d" % len(d.get("modules", [])))

        # --- static JS serves ---
        try:
            with urllib.request.urlopen(BASE + "/static/v2/weather.js", timeout=10) as resp:
                js = resp.read().decode("utf-8", "replace")
                sjs = resp.status
        except urllib.error.HTTPError as e:
            sjs, js = e.code, ""
        check("weather.js serves 200 with V2PAGES + reduced-motion guard",
              sjs == 200 and 'V2PAGES["weather"]' in js
              and "prefers-reduced-motion" in js and "requestAnimationFrame" in js,
              "status=%s" % sjs)

        # --- current: Dhaka (live service or honest 503) ---
        s, d = req(op, "GET", "/api/v2/weather/current?place=Dhaka")
        if s == 200:
            cur = d.get("current", {})
            hrs = d.get("next_24h", [])
            check("current Dhaka 200 shape",
                  isinstance(cur.get("temperature_c"), (int, float))
                  and cur.get("condition", {}).get("group") in
                  ("clear", "partly", "cloudy", "fog", "drizzle", "rain", "snow", "thunder")
                  and isinstance(hrs, list) and 0 < len(hrs) <= 24
                  and all("temperature_c" in h and "time" in h for h in hrs)
                  and d.get("today", {}).get("max_c") is not None
                  and "Open-Meteo" in str(d.get("source", "")), str(d)[:300])
            check("current Dhaka resolved from verified places",
                  "places.json" in str(d.get("coords_source", "")), str(d.get("coords_source")))
            check("Dhaka resolves to the city, not an institution",
                  str(d.get("resolved_as", "")).startswith("Dhaka /"), str(d.get("resolved_as")))
        elif s == 503:
            check("current Dhaka honest 503 when Open-Meteo down",
                  "Open-Meteo" in str(d.get("error", "")), str(d)[:200])
        else:
            check("current Dhaka 200-or-honest-503", False, "status=%s %s" % (s, str(d)[:200]))

        # --- current: no place defaults to Dhaka ---
        s2, d2 = req(op, "GET", "/api/v2/weather/current")
        check("current no-place defaults (200 or honest 503)",
              s2 in (200, 503), "status=%s" % s2)

        # --- current: Bengali place name ---
        s3, d3 = req(op, "GET", "/api/v2/weather/current?place=" + urllib.parse.quote("চট্টগ্রাম"))
        check("current Bengali place name (200/404/503, never 500)",
              s3 in (200, 404, 503), "status=%s" % s3)

        # --- current: nonsense place -> 404, never invented ---
        s4, d4 = req(op, "GET", "/api/v2/weather/current?place=asdfqwerzxc")
        check("current nonsense place 404", s4 == 404, "status=%s %s" % (s4, str(d4)[:120]))

        # --- cities: always 200, four saved cities, honest per-city flags ---
        s5, d5 = req(op, "GET", "/api/v2/weather/cities")
        cities = d5.get("cities", []) if isinstance(d5, dict) else []
        names = [c.get("name_en") for c in cities]
        check("cities 200 with Dhaka/Chattogram/Cox's Bazar/Sylhet",
              s5 == 200 and names == ["Dhaka", "Chattogram", "Cox's Bazar", "Sylhet"],
              "status=%s names=%s" % (s5, names))
        check("cities entries honest (available => numeric temp)",
              all((not c.get("available")) or isinstance(c.get("temperature_c"), (int, float))
                  for c in cities)
              and all("condition" in c for c in cities), str(cities)[:300])
        live = [c for c in cities if c.get("available")]
        print("INFO cities live: %d/4 (%s)" % (len(live), [c["name_en"] for c in live]))

        print("PASS %d/%d" % (PASSED[0], PASSED[0] + len(FAILED)))
        return 1 if FAILED else 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()
        shutil.rmtree(TMP, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
