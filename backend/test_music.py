"""Automated test suite for Offline Music module."""
import io
import os
import sys
import wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi.testclient import TestClient
from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.main import app
from app.models.music import MusicTrack
from app.models.user import User
from app.services.auth_service import create_access_token, hash_password
from app.services.media_service import delete_media_file

client = TestClient(app)
settings = get_settings()


def _make_wav_bytes(num_frames: int = 8000, rate: int = 8000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(b"\x00\x00" * num_frames)
    return buf.getvalue()


def cleanup_test_users():
    db = SessionLocal()
    users = db.query(User).filter(
        User.email.in_(["musicUserA@example.com", "musicUserB@example.com"])
    ).all()
    user_ids = [u.id for u in users]
    if user_ids:
        for track in db.query(MusicTrack).filter(MusicTrack.user_id.in_(user_ids)).all():
            delete_media_file(settings.MUSIC_UPLOAD_DIR, track.filename)
        for user in users:
            db.delete(user)
        db.commit()
    db.close()


def setup_users():
    Base.metadata.create_all(bind=engine)
    cleanup_test_users()

    db = SessionLocal()
    user_a = User(
        email="musicUserA@example.com",
        password_hash=hash_password("PassA12345"),
        name="Music User A",
        preferred_language="en",
        timezone="Asia/Dhaka",
    )
    user_b = User(
        email="musicUserB@example.com",
        password_hash=hash_password("PassB12345"),
        name="Music User B",
        preferred_language="en",
        timezone="Asia/Dhaka",
    )
    db.add_all([user_a, user_b])
    db.commit()
    db.refresh(user_a)
    db.refresh(user_b)

    tok_a = create_access_token(user_id=user_a.id, email=user_a.email)
    tok_b = create_access_token(user_id=user_b.id, email=user_b.email)
    db.close()
    return tok_a, tok_b


def run_tests():
    print("Running Offline Music tests...")
    tok_a, tok_b = setup_users()
    hdr_a = {"Authorization": f"Bearer {tok_a}"}
    hdr_b = {"Authorization": f"Bearer {tok_b}"}

    try:
        # 1. Auth required
        assert client.get("/api/music/tracks").status_code == 401

        # 2. Invalid audio rejected
        bad = client.post(
            "/api/music/upload",
            files={"file": ("fake.mp3", b"NOTANMP3", "audio/mpeg")},
            headers=hdr_a,
        )
        assert bad.status_code == 400

        # 3. Upload valid WAV with auto duration & default title
        wav_bytes = _make_wav_bytes(8000, 8000)
        up = client.post(
            "/api/music/upload",
            data={"artist": "Local Artist", "album": "Demo Album"},
            files={"file": ("morning_tune.wav", wav_bytes, "audio/wav")},
            headers=hdr_a,
        )
        assert up.status_code == 201, up.text
        track = up.json()["track"]
        tid = track["id"]
        assert track["title"] == "morning_tune"
        assert track["duration"] == 1.0

        # 4. Owner isolation
        assert client.get(f"/api/music/tracks/{tid}", headers=hdr_b).status_code == 403
        assert client.get(f"/api/music/stream/{tid}", headers=hdr_b).status_code == 403

        # 5. Favorite, played, meta, search
        fav = client.post(f"/api/music/tracks/{tid}/favorite", headers=hdr_a)
        assert fav.status_code == 200 and fav.json()["track"]["is_favorite"] is True

        played = client.post(f"/api/music/tracks/{tid}/played", headers=hdr_a)
        assert played.status_code == 200 and played.json()["track"]["play_count"] == 1

        listed = client.get("/api/music/tracks?q=morning&fav=1", headers=hdr_a)
        assert listed.status_code == 200 and listed.json()["total"] == 1

        # 6. Range streaming (206 / 416)
        r_206 = client.get(
            f"/api/music/stream/{tid}",
            headers={**hdr_a, "Range": "bytes=0-31"},
        )
        assert r_206.status_code == 206
        assert len(r_206.content) == 32
        assert r_206.headers["content-range"] == f"bytes 0-31/{len(wav_bytes)}"

        r_416 = client.get(
            f"/api/music/stream/{tid}",
            headers={**hdr_a, "Range": "bytes=999999-"},
        )
        assert r_416.status_code == 416

        # 7. Playlists CRUD + add/remove track
        pl = client.post(
            "/api/music/playlists",
            json={"name": "Study Beats", "description": "Focus tracks"},
            headers=hdr_a,
        )
        assert pl.status_code == 201
        pid = pl.json()["playlist"]["id"]

        add_tr = client.post(
            f"/api/music/playlists/{pid}/tracks",
            json={"track_id": tid},
            headers=hdr_a,
        )
        assert add_tr.status_code == 201
        assert client.post(
            f"/api/music/playlists/{pid}/tracks",
            json={"track_id": tid},
            headers=hdr_a,
        ).status_code == 409

        detail = client.get(f"/api/music/playlists/{pid}", headers=hdr_a).json()["playlist"]
        assert len(detail["tracks"]) == 1

        assert client.delete(f"/api/music/playlists/{pid}/tracks/{tid}", headers=hdr_a).status_code == 200
        assert client.delete(f"/api/music/playlists/{pid}", headers=hdr_a).status_code == 200
        assert client.delete(f"/api/music/tracks/{tid}", headers=hdr_a).status_code == 200
        print("[PASS] Music upload, streaming, isolation, and playlists: OK")
        print("ALL MUSIC TESTS PASSED!")
    finally:
        cleanup_test_users()


if __name__ == "__main__":
    run_tests()
