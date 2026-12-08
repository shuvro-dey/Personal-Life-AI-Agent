#!/usr/bin/env python3
"""Tests for mod_travel (Category 7). Stdlib only.
Copies app/ to /tmp, fresh DB, starts server on PORT 18101, exercises
every travel route + negatives + AI intent via /api/ai/chat.
Usage: python3 app/tests/test_travel.py  (from repo root)
"""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import urllib.error
import http.cookiejar

PORT = 18101
BASE = "http://127.0.0.1:%d" % PORT
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DST = "/tmp/v2test_travel"

PASSED = []
FAILED = []


def check(name, cond, detail=""):
    if cond:
        PASSED.append(name)
        print("PASS %s" % name)
    else:
        FAILED.append(name)
        print("FAIL %s %s" % (name, detail))


class Client:
    def __init__(self):
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
        self.csrf = None

    def req(self, method, path, body=None, csrf=True):
        data = json.dumps(body).encode() if body is not None else None
        r = urllib.request.Request(BASE + path, data=data, method=method)
        r.add_header("Content-Type", "application/json")
        if csrf and self.csrf and method in ("POST", "PUT", "DELETE"):
            r.add_header("X-CSRF-Token", self.csrf)
        try:
            with self.opener.open(r, timeout=15) as resp:
                return resp.status, json.loads(resp.read().decode() or "{}")
        except urllib.error.HTTPError as e:
            try:
                return e.code, json.loads(e.read().decode() or "{}")
            except Exception:
                return e.code, {}
        except Exception as e:
            return 0, {"error": str(e)}

    def get_csrf(self):
        s, d = self.req("GET", "/api/csrf", csrf=False)
        self.csrf = d.get("csrf_token")
        return s == 200 and bool(self.csrf)



def crud_flow(c, base, payload, upd, label, key=None, single=None):
    """create -> list -> get -> update -> delete -> 404 for one resource.
    For sub-resources, base is the parent URL and single the item URL."""
    s, d = c.req("POST", base, payload)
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
    s, d = c.req("GET", base, csrf=False)
    check(label + " list", s == 200 and isinstance(d.get("items"), list), "got %s" % s)
    if rid:
        sb = single or (base + "/%d" % rid)
        s, d = c.req("GET", sb, csrf=False)
        check(label + " get", s == 200, "got %s %s" % (s, d))
        if upd is not None:
            s, d = c.req("PUT", sb, upd)
            check(label + " update", s == 200, "got %s %s" % (s, d))
        s, d = c.req("DELETE", sb, {})
        check(label + " delete", s == 200, "got %s" % s)
        s, _d = c.req("GET", sb, csrf=False)
        check(label + " gone 404", s == 404, "got %s" % s)
    return rid

def main():
    if os.path.exists(DST):
        shutil.rmtree(DST)
    shutil.copytree(SRC, DST, ignore=shutil.ignore_patterns("__pycache__", "app.db"))
    dbpath = os.path.join(DST, "data", "app.db")
    if os.path.exists(dbpath):
        os.remove(dbpath)
    env = dict(os.environ, PORT=str(PORT), CAPTCHA_TEST_MODE="1")
    proc = subprocess.Popen([sys.executable, "server.py"], cwd=DST, env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        c1 = Client()
        ok = False
        for _ in range(40):
            # v3.1: unauthenticated GET /api/csrf is 401 by design (no
            # token is minted without a session) — but a 401 JSON reply
            # still proves the server is up ("/" returns HTML, which
            # this client's req() cannot parse).
            s, _ = c1.req("GET", "/api/csrf", csrf=False)
            if s in (200, 401):
                ok = True
                break
            time.sleep(0.5)
        check("server up", ok)
        if not ok:
            return 1

        # unauthenticated -> 401
        anon = Client()
        s, _ = anon.req("GET", "/api/v2/travel/trips", csrf=False)
        check("401 unauth trips", s == 401, "got %s" % s)

        # register + login user1
        s, d = c1.req("POST", "/api/auth/register", {"name": "Trav One", "email": "t1@example.com", "password": "password123"}, csrf=False)
        check("register u1", s in (200, 201), "got %s %s" % (s, d))
        s, d = c1.req("POST", "/api/auth/login", {"email": "t1@example.com", "password": "password123"}, csrf=False)
        check("login u1", s == 200, "got %s" % s)
        check("csrf u1", c1.get_csrf())

        # places (local DB)
        s, d = c1.req("GET", "/api/v2/travel/places?q=Cox", csrf=False)
        check("places search", s == 200 and d.get("total", 0) >= 1 and any("Cox" in (p.get("name_en") or "") for p in d["items"]), "got %s" % d)
        s, d = c1.req("GET", "/api/v2/travel/places/1", csrf=False)
        check("place detail id=1", s == 200 and d["place"].get("name_en") == "Cox's Bazar Sea Beach", "got %s" % d)
        s, d = c1.req("GET", "/api/v2/travel/places/999999", csrf=False)
        check("place 404", s == 404, "got %s" % s)
        s, d = c1.req("GET", "/api/v2/travel/places?category=famous_place&limit=5", csrf=False)
        check("places category filter", s == 200 and len(d["items"]) <= 5, "got %s" % s)

        # live search: 200 or honest 503 offline
        s, d = c1.req("GET", "/api/v2/travel/search?q=Dhaka", csrf=False)
        check("live search 200-or-503", s in (200, 503), "got %s" % s)
        # nearby: bad lat -> 400; valid lat/lon -> 200 or honest 503
        s, d = c1.req("GET", "/api/v2/travel/nearby?kind=hospital&lat=abc&lon=90", csrf=False)
        check("nearby bad lat 400", s == 400, "got %s" % s)
        s, d = c1.req("GET", "/api/v2/travel/nearby?kind=hospital&lat=23.8103&lon=90.4125", csrf=False)
        check("nearby 200-or-503", s in (200, 503), "got %s" % s)

        # trips CRUD
        s, d = c1.req("POST", "/api/v2/travel/trips", {"name": "Cox trip", "destination": "Cox's Bazar", "place_id": 1, "trip_type": "leisure", "start_date": "2026-12-20", "end_date": "2026-12-22", "budget_estimate": 15000, "travellers": 2})
        check("trip create", s == 201 and d["trip"]["name"] == "Cox trip", "got %s %s" % (s, d))
        tid = d["trip"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/travel/trips", {"destination": "Nowhere"})
        check("trip missing name 400", s == 400, "got %s" % s)
        s, d = c1.req("POST", "/api/v2/travel/trips", {"name": "Bad", "destination": "X", "start_date": "2026-12-22", "end_date": "2026-12-20"})
        check("trip end<start 400", s == 400, "got %s" % s)
        s, d = c1.req("GET", "/api/v2/travel/trips", csrf=False)
        check("trip list", s == 200 and len(d["items"]) == 1, "got %s" % d)
        s, d = c1.req("GET", "/api/v2/travel/trips/%d" % tid, csrf=False)
        check("trip get", s == 200 and d["trip"]["destination"] == "Cox's Bazar", "got %s" % d)
        s, d = c1.req("PUT", "/api/v2/travel/trips/%d" % tid, {"notes": "Beach day"})
        check("trip update", s == 200 and d["trip"]["notes"] == "Beach day", "got %s" % d)

        # packing checklist
        s, d = c1.req("POST", "/api/v2/travel/trips/%d/packing" % tid, {"item": "Sunscreen", "kind": "packing"})
        check("packing add", s == 201, "got %s %s" % (s, d))
        pk = d["item"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/travel/trips/%d/packing" % tid, {"item": "Passport copy", "kind": "visa"})
        check("packing visa add", s == 201, "got %s" % s)
        s, d = c1.req("GET", "/api/v2/travel/trips/%d/packing?kind=visa" % tid, csrf=False)
        check("packing list kind filter", s == 200 and len(d["items"]) == 1, "got %s" % d)
        s, d = c1.req("PUT", "/api/v2/travel/packing/%d" % pk, {"done": True})
        check("packing toggle done", s == 200 and d["item"]["done"] == 1, "got %s" % d)
        s, d = c1.req("DELETE", "/api/v2/travel/packing/%d" % pk, {})
        check("packing delete", s == 200, "got %s" % s)

        # trip reminder (v1 reminder)
        s, d = c1.req("POST", "/api/v2/travel/trips/%d/remind" % tid, {"title": "Leave for Cox's Bazar", "due_at": "2026-12-20 06:00"})
        check("trip remind", s == 201 and "reminder" in d, "got %s %s" % (s, d))

        # timetables
        s, d = c1.req("POST", "/api/v2/travel/timetables", {"route": "Dhaka-Cox's Bazar", "transport": "bus", "departure_time": "22:30", "arrival_time": "06:00", "days": "Fri, Sat"})
        check("timetable create", s == 201, "got %s %s" % (s, d))
        tt = d["timetable"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/travel/timetables", {"route": "X", "departure_time": "9pm"})
        check("timetable bad time 400", s == 400, "got %s" % s)
        s, d = c1.req("GET", "/api/v2/travel/timetables", csrf=False)
        check("timetable list", s == 200 and len(d["items"]) == 1, "got %s" % d)
        s, d = c1.req("PUT", "/api/v2/travel/timetables/%d" % tt, {"departure_time": "23:00"})
        check("timetable update", s == 200 and d["timetable"]["departure_time"] == "23:00", "got %s" % d)
        s, d = c1.req("GET", "/api/v2/travel/timetables/%d" % tt, csrf=False)
        check("timetable get", s == 200, "got %s" % s)

        # fares (computed estimate)
        s, d = c1.req("POST", "/api/v2/travel/fares", {"route": "Dhaka-Cox's Bazar", "mode": "bus", "distance_km": 400, "rate_per_km": 2.5, "travellers": 2})
        check("fare create computed", s == 201 and d["fare"]["total_estimate"] == 1000.0 and d["fare"]["per_person_estimate"] == 500.0, "got %s %s" % (s, d))
        fare = d["fare"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/travel/fares", {"route": "X", "distance_km": -5, "rate_per_km": 1})
        check("fare negative 400", s == 400, "got %s" % s)
        s, d = c1.req("GET", "/api/v2/travel/fares/%d" % fare, csrf=False)
        check("fare get", s == 200, "got %s" % s)

        # documents
        s, d = c1.req("POST", "/api/v2/travel/documents", {"doc_type": "passport", "holder_name": "Trav One", "expiry_date": "2030-01-15"})
        check("document create", s == 201 and d["document"]["days_to_expiry"] is not None and d["document"]["days_to_expiry"] > 1000, "got %s %s" % (s, d))
        doc = d["document"]["id"] if s == 201 else 0
        s, d = c1.req("GET", "/api/v2/travel/documents", csrf=False)
        check("document list", s == 200 and len(d["items"]) == 1, "got %s" % d)
        s, d = c1.req("PUT", "/api/v2/travel/documents/%d" % doc, {"note": "renew early"})
        check("document update", s == 200 and d["document"]["note"] == "renew early", "got %s" % d)
        s, d = c1.req("GET", "/api/v2/travel/documents/%d" % doc, csrf=False)
        check("document get", s == 200, "got %s" % s)

        # transport summary from real expenses
        s, d = c1.req("POST", "/api/expenses", {"title": "Bus fare", "amount": 500, "category": "transport"})
        check("v1 expense for summary", s in (200, 201), "got %s" % s)
        s, d = c1.req("GET", "/api/v2/travel/transport-summary", csrf=False)
        check("transport summary", s == 200 and d.get("total_30d", 0) >= 500, "got %s" % d)

        # other-user access -> 403/404
        c2 = Client()
        s, d = c2.req("POST", "/api/auth/register", {"name": "Trav Two", "email": "t2@example.com", "password": "password123"}, csrf=False)
        s, d = c2.req("POST", "/api/auth/login", {"email": "t2@example.com", "password": "password123"}, csrf=False)
        check("login u2", s == 200, "got %s" % s)
        c2.get_csrf()
        s, d = c2.req("GET", "/api/v2/travel/trips/%d" % tid, csrf=False)
        check("other-user trip 403", s == 403, "got %s" % s)
        s, d = c2.req("GET", "/api/v2/travel/documents/%d" % doc, csrf=False)
        check("other-user doc 403", s == 403, "got %s" % s)
        s, d = c2.req("DELETE", "/api/v2/travel/fares/%d" % fare, {})
        check("other-user fare delete 403", s == 403, "got %s" % s)
        s, d = c2.req("GET", "/api/v2/travel/trips", csrf=False)
        check("u2 sees no trips", s == 200 and len(d["items"]) == 0, "got %s" % d)

        # AI intent via chat + approve
        s, d = c1.req("POST", "/api/ai/chat", {"message": "plan a trip to Sajek"})
        pv = d.get("preview") or {}
        check("ai trip preview", s == 200 and pv.get("kind") == "travel_trip_create", "got %s %s" % (s, d))
        if pv.get("token"):
            s, d = c1.req("POST", "/api/ai/approve", {"token": pv["token"]})
            check("ai trip approve", s == 200 and d.get("executed") is True, "got %s %s" % (s, d))
            s, d = c1.req("GET", "/api/v2/travel/trips", csrf=False)
            check("ai trip saved", s == 200 and any("Sajek" in (t.get("destination") or "") for t in d["items"]), "got %s" % d)
        else:
            check("ai trip approve", False, "no preview token")

        # ---- v3 additions (features 152,153,164-171) ----
        crud_flow(c1, "/api/v2/travel/flight-drafts",
                  {"route": "Dhaka-Cox's Bazar", "depart_date": "2026-12-20", "return_date": "2026-12-22", "travellers": 2, "budget": 20000, "airline_pref": "Biman", "stops_pref": "direct"},
                  {"budget": 25000}, "v3 flight draft", "flight_draft")
        s, d = c1.req("POST", "/api/v2/travel/flight-drafts", {"route": "Dhaka-Sylhet", "status": "draft"})
        check("v3 flight draft 2 create", s == 201, "got %s %s" % (s, d))
        fd = d["flight_draft"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/travel/flight-drafts/%d/options" % fd, {"airline": "US-Bangla", "price": 6500, "departure_time": "08:00", "arrival_time": "09:00", "stops": 0})
        check("v3 flight option create", s == 201, "got %s %s" % (s, d))
        fo = d["flight_option"]["id"] if s == 201 else 0
        s, d = c1.req("GET", "/api/v2/travel/flight-drafts/%d/options" % fd, csrf=False)
        check("v3 flight option list", s == 200 and len(d["items"]) == 1, "got %s" % d)
        s, d = c1.req("GET", "/api/v2/travel/flight-options/%d" % fo, csrf=False)
        check("v3 flight option get", s == 200, "got %s" % s)
        s, d = c1.req("PUT", "/api/v2/travel/flight-options/%d" % fo, {"price": 6200})
        check("v3 flight option update", s == 200 and d["flight_option"]["price"] == 6200, "got %s" % d)
        s, d = c1.req("DELETE", "/api/v2/travel/flight-options/%d" % fo, {})
        check("v3 flight option delete", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/travel/flight-drafts/%d" % fd, {})
        check("v3 flight draft 2 delete", s == 200, "got %s" % s)

        crud_flow(c1, "/api/v2/travel/hotel-drafts",
                  {"city": "Cox's Bazar", "checkin": "2026-12-20", "checkout": "2026-12-22", "guests": 2, "room_type": "family", "budget": 12000},
                  {"budget": 15000}, "v3 hotel draft", "hotel_draft")
        s, d = c1.req("POST", "/api/v2/travel/hotel-drafts", {"city": "Sajek", "checkin": "2026-12-20", "checkout": "2026-12-22"})
        check("v3 hotel draft 2 create", s == 201, "got %s %s" % (s, d))
        hd = d["hotel_draft"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/travel/hotel-drafts/%d/options" % hd, {"hotel": "Hill Resort", "nightly_rate": 4000, "rating": 4.5})
        check("v3 hotel option create", s == 201 and d["hotel_option"]["total_estimate"] == 8000.0 and d["hotel_option"]["nights"] == 2, "got %s %s" % (s, d))
        ho = d["hotel_option"]["id"] if s == 201 else 0
        s, d = c1.req("GET", "/api/v2/travel/hotel-drafts/%d/options" % hd, csrf=False)
        check("v3 hotel option list", s == 200 and len(d["items"]) == 1, "got %s" % d)
        s, d = c1.req("DELETE", "/api/v2/travel/hotel-options/%d" % ho, {})
        check("v3 hotel option delete", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/travel/hotel-drafts/%d" % hd, {})
        check("v3 hotel draft 2 delete", s == 200, "got %s" % s)

        crud_flow(c1, "/api/v2/travel/vehicles",
                  {"name": "My bike", "vehicle_type": "motorbike", "fuel_type": "octane", "odometer_km": 12500},
                  {"odometer_km": 12600}, "v3 vehicle", "vehicle")
        s, d = c1.req("POST", "/api/v2/travel/vehicles", {"name": "Car", "vehicle_type": "car", "fuel_type": "petrol"})
        check("v3 vehicle 2 create", s == 201, "got %s %s" % (s, d))
        veh = d["vehicle"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/travel/vehicles/%d/fuel-logs" % veh, {"log_date": "2026-12-01", "litres": 10, "km_driven": 350, "cost": 1300, "station": "Padma"})
        check("v3 fuel log create km/l", s == 201 and d["fuel_log"]["km_per_litre"] == 35.0, "got %s %s" % (s, d))
        fl = d["fuel_log"]["id"] if s == 201 else 0
        s, d = c1.req("GET", "/api/v2/travel/vehicles/%d/fuel-logs" % veh, csrf=False)
        check("v3 fuel log list", s == 200 and len(d["items"]) == 1, "got %s" % d)
        s, d = c1.req("GET", "/api/v2/travel/fuel-logs/%d" % fl, csrf=False)
        check("v3 fuel log get", s == 200, "got %s" % s)
        s, d = c1.req("PUT", "/api/v2/travel/fuel-logs/%d" % fl, {"cost": 1350})
        check("v3 fuel log update", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/travel/fuel-logs/%d" % fl, {})
        check("v3 fuel log delete", s == 200, "got %s" % s)
        s, d = c1.req("POST", "/api/v2/travel/vehicles/%d/services" % veh, {"service_type": "engine_oil", "last_done": "2026-11-01", "next_due": "2027-02-01", "cost": 1200, "centre": "Bike Point"})
        check("v3 service create", s == 201 and d["vehicle_service"]["overdue"] is False, "got %s %s" % (s, d))
        sv = d["vehicle_service"]["id"] if s == 201 else 0
        s, d = c1.req("GET", "/api/v2/travel/vehicles/%d/services" % veh, csrf=False)
        check("v3 service list", s == 200 and len(d["items"]) == 1, "got %s" % d)
        s, d = c1.req("PUT", "/api/v2/travel/services/%d" % sv, {"cost": 1300})
        check("v3 service update", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/travel/services/%d" % sv, {})
        check("v3 service delete", s == 200, "got %s" % s)
        s, d = c1.req("GET", "/api/v2/travel/fuel-summary?month=2026-12", csrf=False)
        check("v3 fuel summary", s == 200 and "by_vehicle" in d, "got %s" % d)
        s, d = c1.req("DELETE", "/api/v2/travel/vehicles/%d" % veh, {})
        check("v3 vehicle 2 delete", s == 200, "got %s" % s)

        crud_flow(c1, "/api/v2/travel/licences",
                  {"holder_name": "Trav One", "licence_class": "Light", "expiry_date": "2027-06-01", "renewal_fee_estimate": 2500},
                  {"note": "renew early"}, "v3 licence", "licence")
        crud_flow(c1, "/api/v2/travel/insurance-drafts",
                  {"destination": "Thailand", "days": 7, "travellers": 2, "coverage": "medical + baggage", "premium_estimate": 3500, "insurer": "ABC Insurance"},
                  {"premium_estimate": 3200}, "v3 insurance draft", "insurance_draft")
        crud_flow(c1, "/api/v2/travel/currency-rates",
                  {"from_cur": "USD", "to_cur": "BDT", "rate": 120, "source": "bank", "fee": 50, "recorded_on": "2026-12-01"},
                  {"rate": 121}, "v3 currency rate", "currency_rate")
        s, d = c1.req("POST", "/api/v2/travel/currency-rates", {"from_cur": "USD", "to_cur": "BDT", "rate": 121, "source": "bank", "fee": 50, "recorded_on": "2026-12-01"})
        check("v3 currency rate for convert", s == 201, "got %s %s" % (s, d))
        _cr = d["currency_rate"]["id"] if s == 201 else 0
        s, d = c1.req("GET", "/api/v2/travel/currency-convert?from=USD&to=BDT&amount=100", csrf=False)
        check("v3 currency convert", s == 200 and d["converted"] == 12100.0 and d["you_receive_estimate"] == 12050.0, "got %s" % d)
        s, d = c1.req("DELETE", "/api/v2/travel/currency-rates/%d" % _cr, {})
        check("v3 currency rate for convert delete", s == 200, "got %s" % s)
        s, d = c1.req("GET", "/api/v2/travel/currency-convert?from=EUR&to=BDT&amount=10", csrf=False)
        check("v3 currency convert no rate 404", s == 404, "got %s" % s)
        crud_flow(c1, "/api/v2/travel/sim-plans",
                  {"country": "Thailand", "provider": "AIS", "plan_type": "esim", "data_gb": 10, "validity_days": 7, "price": 1500},
                  {"price": 1400}, "v3 sim plan", "sim_plan")
        crud_flow(c1, "/api/v2/travel/price-watches",
                  {"kind": "flight", "route_or_hotel": "Dhaka-Cox's Bazar", "target_price": 5000, "current_price": 6000},
                  {"target_price": 5500}, "v3 price watch", "price_watch")
        s, d = c1.req("POST", "/api/v2/travel/price-watches", {"kind": "flight", "route_or_hotel": "Dhaka-Sylhet", "target_price": 4000, "current_price": 4500})
        check("v3 price watch 2 create", s == 201, "got %s %s" % (s, d))
        pw = d["price_watch"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/travel/price-watches/%d/check" % pw, {"current_price": 3800})
        check("v3 price check deal alert", s == 200 and d["watch"]["deal_alert"] is True, "got %s %s" % (s, d))
        s, d = c1.req("POST", "/api/v2/travel/price-watches/%d/schedule-check" % pw, {"run_at": "2026-12-10 09:00:00", "repeat": "daily"})
        check("v3 price watch schedule", s == 201 and d["job"]["kind"] == "travel_price_check_reminder", "got %s %s" % (s, d))
        s, d = c1.req("DELETE", "/api/v2/travel/price-watches/%d" % pw, {})
        check("v3 price watch 2 delete", s == 200, "got %s" % s)

        # 168 FX compare across bank / exchange / card (own rates only)
        _fx_ids = []
        for _src, _rate, _fee in (("bank", 121, 50), ("exchange", 122, 100), ("card", 120, 0)):
            s, d = c1.req("POST", "/api/v2/travel/currency-rates", {"from_cur": "USD", "to_cur": "BDT", "rate": _rate, "source": _src, "fee": _fee, "recorded_on": "2026-12-01"})
            check("v3 fx rate %s create" % _src, s == 201, "got %s %s" % (s, d))
            if s == 201:
                _fx_ids.append(d["currency_rate"]["id"])
        s, d = c1.req("GET", "/api/v2/travel/currency-rates/compare?from=USD&to=BDT&amount=100", csrf=False)
        check("v3 fx compare best exchange 12100", s == 200 and d.get("best", {}).get("source") == "exchange" and d["best"]["you_receive"] == 12100.0 and len(d.get("options", [])) == 3, "got %s" % d)
        s, d = c1.req("GET", "/api/v2/travel/currency-rates/compare?from=EUR&to=BDT&amount=10", csrf=False)
        check("v3 fx compare no rates 404", s == 404, "got %s" % s)
        for _fid in _fx_ids:
            c1.req("DELETE", "/api/v2/travel/currency-rates/%d" % _fid, {})

        # 158 leave-by: OSRM duration + Open-Meteo rain + buffer (no live jam)
        s, d = c1.req("GET", "/api/v2/travel/leave-by?event_time=2026-12-02%2010:00&from_lat=23.80&from_lon=90.40&to_lat=23.90&to_lon=90.45&buffer_min=30", csrf=False)
        check("v3 leave-by 200", s == 200 and d.get("travel_minutes", 0) > 0 and d.get("leave_by", "") < "2026-12-02 10:00" and d.get("distance_km") is not None, "got %s %s" % (s, d))
        check("v3 leave-by rain field", s == 200 and (d.get("rain_probability_pct") is None or isinstance(d.get("rain_probability_pct"), (int, float))), "got %s" % d)
        s, d = c1.req("GET", "/api/v2/travel/leave-by?event_time=bad&from_lat=23.80&from_lon=90.40&to_lat=23.90&to_lon=90.45", csrf=False)
        check("v3 leave-by bad time 400", s == 400, "got %s" % s)
        s, d = c1.req("GET", "/api/v2/travel/leave-by?event_time=2026-12-02%2010:00&to_lat=23.90&to_lon=90.45", csrf=False)
        check("v3 leave-by no origin 400", s == 400, "got %s" % s)
        s, d = c1.req("POST", "/api/v2/travel/leave-by/schedule", {"event_time": "2026-12-02 10:00", "from_lat": 23.80, "from_lon": 90.40, "to_lat": 23.90, "to_lon": 90.45, "buffer_min": 30, "title": "Office meeting"})
        check("v3 leave-by schedule 201", s == 201 and d.get("job_id") and d.get("leave_by", "") < "2026-12-02 10:00", "got %s %s" % (s, d))

        # 173 offline trip pack (Cox trip created above, place_id 1)
        s, d = c1.req("GET", "/api/v2/travel/trips/%d/offline-pack" % tid, csrf=False)
        check("v3 offline pack none yet 404", s == 404, "got %s" % s)
        s, d = c1.req("POST", "/api/v2/travel/trips/%d/offline-pack" % tid, {"origin_lat": 23.81, "origin_lon": 90.41})
        check("v3 offline pack 201", s == 201 and d.get("pack", {}).get("route", {}).get("distance_km", 0) > 100 and len(d["pack"].get("route", {}).get("steps", [])) > 5, "got %s" % str(d)[:400])
        check("v3 offline pack numbers 999", s == 201 and any(n.get("number") == "999" for n in d.get("pack", {}).get("emergency_numbers", [])), "got %s" % str(d)[:300])
        _pack_id = d.get("pack", {}).get("pack_id") if s == 201 else 0
        s, d = c1.req("GET", "/api/v2/travel/trips/%d/offline-pack" % tid, csrf=False)
        check("v3 offline pack get", s == 200 and d.get("pack_id") == _pack_id, "got %s" % str(d)[:300])

        crud_flow(c1, "/api/v2/travel/group-trips",
                  {"name": "Friends Cox trip", "proposed_dates": "2026-12-20 or 2026-12-27"},
                  {"notes": "beach"}, "v3 group trip", "group_trip")
        s, d = c1.req("POST", "/api/v2/travel/group-trips", {"name": "Family Sajek", "proposed_dates": "2026-12-25"})
        check("v3 group trip 2 create", s == 201, "got %s %s" % (s, d))
        gt = d["group_trip"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/travel/group-trips/%d/members" % gt, {"member_name": "Rahim", "budget": 8000})
        check("v3 group member create", s == 201, "got %s %s" % (s, d))
        gm = d["group_member"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/travel/group-trips/%d/members" % gt, {"member_name": "Karim", "budget": 8000})
        check("v3 group member 2 create", s == 201, "got %s" % s)
        s, d = c1.req("POST", "/api/v2/travel/group-trips/%d/votes" % gt, {"member_name": "Rahim", "choice": "2026-12-25", "vote": "yes"})
        check("v3 group vote create", s == 201, "got %s %s" % (s, d))
        gv = d["group_vote"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/travel/group-trips/%d/costs" % gt, {"description": "Hotel", "amount": 10000, "paid_by": "Rahim"})
        check("v3 group cost create", s == 201, "got %s %s" % (s, d))
        gc = d["group_cost"]["id"] if s == 201 else 0
        s, d = c1.req("GET", "/api/v2/travel/group-trips/%d/split" % gt, csrf=False)
        check("v3 group split", s == 200 and d["total"] == 10000 and d["per_person"] == 5000.0, "got %s" % d)
        s, d = c1.req("DELETE", "/api/v2/travel/group-costs/%d" % gc, {})
        check("v3 group cost delete", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/travel/group-votes/%d" % gv, {})
        check("v3 group vote delete", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/travel/group-members/%d" % gm, {})
        check("v3 group member delete", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/travel/group-trips/%d" % gt, {})
        check("v3 group trip 2 delete", s == 200, "got %s" % s)

        # v3 negatives
        s, d = c1.req("POST", "/api/v2/travel/flight-drafts", {"depart_date": "2026-12-20"})
        check("v3 flight draft missing route 400", s == 400, "got %s" % s)
        s, d = c1.req("POST", "/api/v2/travel/price-watches", {"kind": "rocket", "route_or_hotel": "X", "target_price": 1})
        check("v3 price watch bad kind 400", s == 400, "got %s" % s)
        s, d = c1.req("POST", "/api/v2/travel/licences", {"holder_name": "X", "expiry_date": "20-12-2026"})
        check("v3 licence bad date 400", s == 400, "got %s" % s)
        s, d = c1.req("GET", "/api/v2/travel/weather?lat=23.8&lon=90.4", csrf=False)
        check("v3 weather 200-or-503", s in (200, 503), "got %s" % s)
        s, d = c1.req("GET", "/api/v2/travel/weather?lat=abc&lon=90", csrf=False)
        check("v3 weather bad lat 400", s == 400, "got %s" % s)
        s, d = c2.req("GET", "/api/v2/travel/licences/1", csrf=False)
        check("v3 other-user licence 403-or-404", s in (403, 404), "got %s" % s)

        # v3 scheduler: schedule a trip reminder, list jobs, run executor in-process
        s, d = c1.req("POST", "/api/v2/travel/trips", {"name": "Sched trip", "destination": "Sajek", "start_date": "2026-12-20"})
        check("v3 sched trip create", s == 201, "got %s %s" % (s, d))
        st = d["trip"]["id"] if s == 201 else 0
        s, d = c1.req("POST", "/api/v2/travel/trips/%d/schedule-reminder" % st, {"run_at": "2026-12-19 06:00:00", "repeat": "once", "title": "Leave for Sajek"})
        check("v3 trip schedule reminder", s == 201 and d["job"]["kind"] == "travel_trip_reminder", "got %s %s" % (s, d))
        s, d = c1.req("POST", "/api/v2/travel/trips/%d/schedule-reminder" % st, {"run_at": "tomorrow"})
        check("v3 schedule bad run_at 400", s == 400, "got %s" % s)
        s, d = c1.req("GET", "/api/v2/travel/scheduled-jobs", csrf=False)
        check("v3 scheduled jobs list", s == 200 and any(j["kind"] == "travel_trip_reminder" for j in d["items"]), "got %s" % d)
        import sqlite3 as _sq
        sys.path.insert(0, DST)
        from modules import mod_travel as _mt
        _conn = _sq.connect(os.path.join(DST, "data", "app.db"))
        _conn.row_factory = _sq.Row
        _res = _mt.SCHEDULED_ACTIONS["travel_trip_reminder"](_conn, {"id": 1}, {"trip_id": st, "title": "Leave for Sajek", "due_at": "2026-12-19 06:00:00"})
        check("v3 scheduler trip exec", _res.get("reminder_created") is True, "got %s" % _res)
        _n = _conn.execute("SELECT COUNT(*) FROM reminders WHERE user_id=1 AND title='Leave for Sajek'").fetchone()[0]
        check("v3 scheduler reminder row", _n >= 1, "got %s" % _n)
        _conn.close()
        s, d = c1.req("DELETE", "/api/v2/travel/trips/%d" % st, {})
        check("v3 sched trip delete", s == 200, "got %s" % s)

        # v3 AI intent via chat + approve
        s, d = c1.req("POST", "/api/ai/chat", {"message": "find a flight to Cox's Bazar"})
        pv = d.get("preview") or {}
        check("v3 ai flight preview", s == 200 and pv.get("kind") == "travel_flight_draft_create", "got %s %s" % (s, d))
        if pv.get("token"):
            s, d = c1.req("POST", "/api/ai/approve", {"token": pv["token"]})
            check("v3 ai flight approve", s == 200 and d.get("executed") is True, "got %s %s" % (s, d))

        # --- 160: trip budget tracker — 80%-spent alert from daily-spend log ---
        s, d = c1.req("POST", "/api/v2/travel/trips/%d/expenses" % tid,
                      {"title": "Hotel", "amount": 9000, "category": "stay", "spend_date": "2026-12-20"})
        check("160 trip expense add", s == 201, "got %s" % s)
        s, d = c1.req("POST", "/api/v2/travel/trips/%d/expenses" % tid,
                      {"title": "Food", "amount": 3000, "category": "food", "spend_date": "2026-12-21"})
        check("160 trip expense add 2", s == 201, "got %s" % s)
        s, d = c1.req("GET", "/api/v2/travel/trips/%d/budget" % tid)
        _bs = d.get("budget_status", {})
        check("160 12000/15000 = 80% alert fires", s == 200 and _bs.get("alert_80") is True
              and _bs.get("pct_spent") == 80.0 and _bs.get("spent") == 12000.0
              and _bs.get("remaining") == 3000.0, "got %s" % d)
        s, d = c1.req("GET", "/api/v2/travel/trips/%d" % tid)
        check("160 get_trip carries budget_status", s == 200
              and d["trip"].get("budget_status", {}).get("alert_80") is True, "got %s" % d)

        # --- 609: fisherman sea weather (live Open-Meteo Marine) ---
        s, d = c1.req("GET", "/api/v2/travel/sea-weather?place=Cox%27s%20Bazar")
        if s == 200:
            check("609 sea-weather wave number",
                  isinstance(d.get("current", {}).get("wave_height_m"), (int, float)),
                  "got %s" % d)
            check("609 sea-weather resolved from DB",
                  "places.json" in str(d.get("coords_source", "")), "got %s" % d)
            check("609 sea-weather safety not official",
                  "NOT an official warning" in d.get("safety", {}).get("thresholds_en", ""),
                  "got %s" % d)
        else:
            check("609 sea-weather honest 503 when down",
                  s == 503 and "not responding" in str(d.get("error", "")), "got %s %s" % (s, d))
        s, d = c1.req("GET", "/api/v2/travel/sea-weather?place=NowhereXYZ123")
        check("609 sea-weather unknown 404 (or honest 503 if lookup down)",
              s == 404 or (s == 503 and "not responding" in str(d.get("error", ""))),
              "got %s %s" % (s, d))

        # --- 627: newcomer city guide (offline, verified DB only) ---
        s, d = c1.req("GET", "/api/v2/travel/city-guide?city=Dhaka")
        _g = d.get("groups", {})
        check("627 city-guide dhaka 78", s == 200 and d.get("total") == 78, "got %s" % d)
        check("627 city-guide hospitals + transport",
              any("Dhaka Medical College Hospital" in p.get("name_en", "")
                  for p in _g.get("public_hospital", {}).get("places", []))
              and any("Kamalapur Railway Station" in p.get("name_en", "")
                      for p in _g.get("transport_hub", {}).get("places", [])),
              "got %s" % d)
        s, d = c1.req("GET", "/api/v2/travel/city-guide?city=Zanzibar")
        check("627 city-guide unknown city honest empty",
              s == 200 and d.get("total") == 0 and d.get("empty_en"), "got %s" % d)

        # deletes (owner)
        s, d = c1.req("DELETE", "/api/v2/travel/timetables/%d" % tt, {})
        check("timetable delete", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/travel/fares/%d" % fare, {})
        check("fare delete", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/travel/documents/%d" % doc, {})
        check("document delete", s == 200, "got %s" % s)
        s, d = c1.req("DELETE", "/api/v2/travel/trips/%d" % tid, {})
        check("trip delete", s == 200, "got %s" % s)
        s, d = c1.req("GET", "/api/v2/travel/trips/%d" % tid, csrf=False)
        check("trip gone 404", s == 404, "got %s" % s)

        print("PASS %d/%d" % (len(PASSED), len(PASSED) + len(FAILED)))
        return 0 if not FAILED else 1
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    sys.exit(main())
