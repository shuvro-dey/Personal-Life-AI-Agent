"""Tests for mod_map (feature 633 — premium Bangladesh 3D map).
Stdlib only. Copies app/ to /tmp, starts a fresh server, exercises the
read-only map endpoints. No live service is needed: the boundary GeoJSON
(GADM 4.1 level 2, simplified) and the places list both live inside the
app, so every check below is deterministic.
Usage: python3 app/tests/test_map.py   (run from repo root)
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

PORT = 18142
BASE = "http://127.0.0.1:%d" % PORT
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
APP = os.path.join(ROOT, "app")
TMP = "/tmp/v2test_map"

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
        with opener.open(r, timeout=20) as resp:
            return resp.status, json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except Exception:
            return e.code, {}


# Division counts verified against Wikipedia "Districts of Bangladesh".
EXPECTED_DIVISIONS = {
    "Dhaka": 13, "Chattogram": 11, "Khulna": 10, "Rajshahi": 8,
    "Rangpur": 8, "Barishal": 6, "Mymensingh": 4, "Sylhet": 4,
}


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

        # --- auth ---
        s, d = req(op, "POST", "/api/auth/register",
                   {"name": "Map Test", "email": "map@test.local",
                    "password": "TestPass123", "lang": "en"})
        check("register map user", s in (200, 201), "%s %s" % (s, d))
        s, d = req(op, "POST", "/api/auth/login",
                   {"email": "map@test.local", "password": "TestPass123"})
        check("login map user", s == 200, "%s" % s)
        s, d = req(op, "GET", "/api/csrf")
        check("csrf fetched", bool(d.get("csrf_token")))

        # --- manifest: map module claims feature 633, totals 28 / 633 ---
        s, d = req(op, "GET", "/api/v2")
        mods = {m["slug"]: m for m in d.get("modules", [])}
        check("manifest has map module (feature 633, Travel group)",
              "map" in mods and mods["map"].get("features") == [633]
              and mods["map"].get("group_en") == "Travel", str(mods.get("map")))
        check("manifest totals 28 modules / 633 features",
              len(d.get("modules", [])) == 28
              and sum(len(m.get("features", [])) for m in d.get("modules", [])) == 633,
              "modules=%d" % len(d.get("modules", [])))

        # --- static JS serves ---
        try:
            with urllib.request.urlopen(BASE + "/static/v2/map.js", timeout=10) as resp:
                js = resp.read().decode("utf-8", "replace")
                sjs = resp.status
        except urllib.error.HTTPError as e:
            sjs, js = e.code, ""
        check("map.js serves 200 with V2PAGES + 3D + reduced-motion guard",
              sjs == 200 and 'V2PAGES["map"]' in js
              and "mode3d" in js and "prefers-reduced-motion" in js
              and "64" in js, "status=%s" % sjs)

        # --- districts: exactly 64, 8 divisions, Wikipedia counts ---
        s, d = req(op, "GET", "/api/v2/map/districts")
        ds = d.get("districts", []) if isinstance(d, dict) else []
        check("districts 200 with total 64 / divisions 8",
              s == 200 and d.get("total") == 64 and d.get("divisions") == 8
              and len(ds) == 64, "status=%s total=%s" % (s, d.get("total")))
        div_counts = {}
        shape_ok = True
        for x in ds:
            div_counts[x.get("division_en")] = div_counts.get(x.get("division_en"), 0) + 1
            c = x.get("centroid", {})
            if not (x.get("id") and x.get("name_en") and x.get("name_bn")
                    and x.get("division_en") and x.get("division_bn")
                    and isinstance(c.get("lat"), (int, float))
                    and isinstance(c.get("lon"), (int, float))
                    and 88.0 <= c["lon"] <= 92.8 and 20.5 <= c["lat"] <= 26.7
                    and isinstance(x.get("places_count"), int)):
                shape_ok = False
        check("every district has id + BN/EN name + division + in-Bangladesh centroid",
              shape_ok, "bad=%s" % [x.get("id") for x in ds if not x.get("id")][:3])
        check("division counts match Wikipedia (Dhaka 13, Ctg 11, Khulna 10, Raj 8, Rang 8, Bar 6, Mym 4, Syl 4)",
              div_counts == EXPECTED_DIVISIONS, str(div_counts))
        check("district ids unique, names unique",
              len({x["id"] for x in ds}) == 64 and len({x["name_en"] for x in ds}) == 64)

        # --- district detail: Dhaka (many real places) ---
        s, d = req(op, "GET", "/api/v2/map/district/dhaka")
        check("district dhaka 200 with places",
              s == 200 and d.get("district", {}).get("name_en") == "Dhaka"
              and d.get("places_count", 0) >= 70
              and len(d.get("places", [])) == d.get("places_count"),
              "status=%s count=%s" % (s, d.get("places_count")))
        check("Dhaka places carry BN+EN names",
              all(p.get("name_bn") and p.get("name_en") for p in d.get("places", [])))

        # --- aliases + Bengali name resolve ---
        s, d = req(op, "GET", "/api/v2/map/district/" + urllib.parse.quote("কক্সবাজার"))
        check("district by Bengali name (কক্সবাজার) 200",
              s == 200 and d.get("district", {}).get("name_en") == "Cox's Bazar",
              "status=%s" % s)
        s, d = req(op, "GET", "/api/v2/map/district/Chittagong")
        check("district by old alias (Chittagong) 200 -> Chattogram",
              s == 200 and d.get("district", {}).get("name_en") == "Chattogram",
              "status=%s" % s)
        s, d = req(op, "GET", "/api/v2/map/district/Coxs%20Bazar")
        check("district by alias spelling (Coxs Bazar) 200",
              s == 200 and d.get("district", {}).get("name_en") == "Cox's Bazar",
              "status=%s" % s)

        # --- honest empty state: a district with no listed place ---
        s, d = req(op, "GET", "/api/v2/map/district/barguna")
        check("district with no listed places (Barguna) 200, empty list, honest count 0",
              s == 200 and d.get("places") == [] and d.get("places_count") == 0,
              "status=%s %s" % (s, str(d)[:150]))

        # --- unknown district -> 404, never invented ---
        s, d = req(op, "GET", "/api/v2/map/district/asdfqwerzxc")
        check("unknown district 404", s == 404, "status=%s" % s)
        s, d = req(op, "GET", "/api/v2/map/district/Zanzibar")
        check("real-but-not-Bangladeshi place 404 (Zanzibar is not a district)",
              s == 404, "status=%s" % s)

        # --- geojson: real polygons, 64 features, sane size ---
        s, d = req(op, "GET", "/api/v2/map/geojson")
        gj = d.get("geojson", {}) if isinstance(d, dict) else {}
        feats = gj.get("features", [])
        verts = 0
        for f in feats:
            for poly in f["geometry"]["coordinates"]:
                for ring in poly:
                    verts += len(ring)
        check("geojson 200, 64 MultiPolygon features, simplified (< 20000 vertices)",
              s == 200 and len(feats) == 64
              and all(f["geometry"]["type"] == "MultiPolygon" for f in feats)
              and 0 < verts < 20000, "status=%s verts=%d" % (s, verts))
        check("geojson features carry BN names + centroids",
              all(f["properties"].get("name_bn") and f["properties"].get("centroid")
                  for f in feats))
        check("geojson records its source",
              "GADM" in str(gj.get("source", "")), str(gj.get("source", ""))[:120])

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
