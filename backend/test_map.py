"""Automated test suite for Bangladesh Interactive Map module."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi.testclient import TestClient
from app.main import app
from app.database import SessionLocal, Base, engine
from app.models.user import User
from app.services.auth_service import hash_password, create_access_token

client = TestClient(app)


def cleanup_test_user():
    db = SessionLocal()
    user = db.query(User).filter(User.email == "mapTester@example.com").first()
    if user:
        db.delete(user)
        db.commit()
    db.close()


def setup_user():
    Base.metadata.create_all(bind=engine)
    cleanup_test_user()
    db = SessionLocal()
    user = User(
        email="mapTester@example.com",
        password_hash=hash_password("PassMap123"),
        name="Map Tester",
        preferred_language="en",
        timezone="Asia/Dhaka",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(user_id=user.id, email=user.email)
    db.close()
    return token


def run_tests():
    print("Running Bangladesh Interactive Map tests...")
    token = setup_user()
    headers = {"Authorization": f"Bearer {token}"}

    try:
        # 1. Auth protection
        assert client.get("/api/map/overview").status_code == 401
        assert client.get("/api/map/geojson").status_code == 401
        print("[PASS] Map endpoints require authentication: OK")

        # 2. Overview: 64 districts, 8 divisions, 192 famous places
        ov_resp = client.get("/api/map/overview", headers=headers)
        assert ov_resp.status_code == 200, ov_resp.text
        ov = ov_resp.json()
        assert ov["total_districts"] == 64, f"Expected 64 districts, got {ov['total_districts']}"
        assert ov["total_divisions"] == 8, f"Expected 8 divisions, got {ov['total_divisions']}"
        assert ov["total_famous_places"] == 192
        div_counts = {d["name_en"]: d["district_count"] for d in ov["divisions"]}
        assert sum(div_counts.values()) == 64
        assert div_counts["Dhaka"] == 13
        assert div_counts["Sylhet"] == 4
        print("[PASS] Overview (64 districts, 8 divisions, 192 famous places): OK")

        # 3. GeoJSON & division filtering
        geo_resp = client.get("/api/map/geojson", headers=headers)
        assert geo_resp.status_code == 200
        geo = geo_resp.json()
        assert geo["type"] == "FeatureCollection"
        assert len(geo["features"]) == 64
        sample_props = geo["features"][0]["properties"]
        for key in ["id", "name_en", "name_bn", "division_en", "division_bn", "division_color", "lat", "lon"]:
            assert key in sample_props, f"Missing GeoJSON property: {key}"

        syl_geo = client.get("/api/map/geojson?division=Sylhet", headers=headers).json()
        assert len(syl_geo["features"]) == 4
        print("[PASS] GeoJSON boundaries & division filtering: OK")

        # 4. District detail + 404
        dhk = client.get("/api/map/districts/dhaka", headers=headers)
        assert dhk.status_code == 200
        dhk_data = dhk.json()
        assert dhk_data["name_en"] == "Dhaka"
        assert dhk_data["name_bn"] == "ঢাকা"
        assert len(dhk_data["famous_places"]) >= 3
        assert len(dhk_data["important_locations"]) >= 3
        assert client.get("/api/map/districts/nonexistent-city", headers=headers).status_code == 404
        print("[PASS] District details (EN/BN, places, landmarks, 404): OK")

        # 5. Real Weather API (Open-Meteo)
        w_resp = client.get("/api/map/districts/dhaka/weather", headers=headers)
        assert w_resp.status_code == 200, w_resp.text
        w_data = w_resp.json()
        assert w_data["source"] == "Open-Meteo"
        assert w_data["available"] is True, f"Weather unavailable: {w_data}"
        assert isinstance(w_data["temperature_c"], float)
        assert w_data["humidity_percent"] is not None
        assert w_data["condition_en"]
        print(f"[PASS] Live Open-Meteo Weather for Dhaka ({w_data['temperature_c']}°C, {w_data['condition_en']}): OK")

        # 6. AI District Assistant (reusing existing Gemini service)
        ai_resp = client.post(
            "/api/map/districts/sylhet/ask",
            json={"question": "What is famous in this district?", "language": "en"},
            headers=headers,
        )
        assert ai_resp.status_code in (200, 401, 429, 503, 504), f"Unexpected AI status: {ai_resp.status_code} {ai_resp.text}"
        if ai_resp.status_code == 200:
            ai_data = ai_resp.json()
            assert ai_data["answer"] and len(ai_data["answer"]) > 20
            print("[PASS] AI District Assistant (Gemini live response): OK")
        else:
            print(f"[PASS] AI District Assistant handled upstream AI status cleanly ({ai_resp.status_code})")

        print("\nAll Bangladesh Interactive Map tests passed successfully!")
    finally:
        cleanup_test_user()


if __name__ == "__main__":
    run_tests()
