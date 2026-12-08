"""Automated test suite for Social (Friends, Feed, Posts, Reactions, Groups, Videos)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi.testclient import TestClient
from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.main import app
from app.models.social import Post, Video
from app.models.user import User
from app.services.auth_service import create_access_token, hash_password
from app.services.media_service import delete_media_file

client = TestClient(app)
settings = get_settings()


def cleanup_test_users():
    db = SessionLocal()
    users = db.query(User).filter(
        User.email.in_([
            "socialUserA@example.com",
            "socialUserB@example.com",
            "socialUserC@example.com",
        ])
    ).all()
    user_ids = [u.id for u in users]
    if user_ids:
        for post in db.query(Post).filter(Post.user_id.in_(user_ids)).all():
            delete_media_file(settings.SOCIAL_UPLOAD_DIR, post.image_filename)
        for video in db.query(Video).filter(Video.user_id.in_(user_ids)).all():
            delete_media_file(settings.SOCIAL_UPLOAD_DIR, video.filename)
        for user in users:
            db.delete(user)
        db.commit()
    db.close()


def setup_users():
    Base.metadata.create_all(bind=engine)
    cleanup_test_users()

    db = SessionLocal()
    user_a = User(
        email="socialUserA@example.com",
        password_hash=hash_password("PassA12345"),
        name="Social User A",
        preferred_language="en",
        timezone="Asia/Dhaka",
    )
    user_b = User(
        email="socialUserB@example.com",
        password_hash=hash_password("PassB12345"),
        name="Social User B",
        preferred_language="bn",
        timezone="Asia/Dhaka",
    )
    user_c = User(
        email="socialUserC@example.com",
        password_hash=hash_password("PassC12345"),
        name="Social User C",
        preferred_language="en",
        timezone="Asia/Dhaka",
    )
    db.add_all([user_a, user_b, user_c])
    db.commit()
    for user in (user_a, user_b, user_c):
        db.refresh(user)

    tokens = {
        "a": (user_a.id, create_access_token(user_id=user_a.id, email=user_a.email)),
        "b": (user_b.id, create_access_token(user_id=user_b.id, email=user_b.email)),
        "c": (user_c.id, create_access_token(user_id=user_c.id, email=user_c.email)),
    }
    db.close()
    return tokens


def run_tests():
    print("Running Social (Friends, Feed, Reactions, Groups, Videos) tests...")
    tokens = setup_users()
    id_a, tok_a = tokens["a"]
    id_b, tok_b = tokens["b"]
    id_c, tok_c = tokens["c"]
    hdr_a = {"Authorization": f"Bearer {tok_a}"}
    hdr_b = {"Authorization": f"Bearer {tok_b}"}
    hdr_c = {"Authorization": f"Bearer {tok_c}"}

    try:
        # 1. Auth enforcement
        assert client.get("/api/feed").status_code == 401
        assert client.get("/api/friends").status_code == 401

        # 2. Friends request / reject / accept / auto-accept
        assert client.post("/api/friends/request", json={"user_id": id_a}, headers=hdr_a).status_code == 400
        assert client.post("/api/friends/request", json={"user_id": id_b}, headers=hdr_a).status_code == 201
        assert client.post("/api/friends/request", json={"user_id": id_b}, headers=hdr_a).status_code == 409

        reqs_b = client.get("/api/friends/requests", headers=hdr_b).json()
        assert len(reqs_b["incoming"]) == 1 and reqs_b["incoming"][0]["id"] == id_a

        assert client.post("/api/friends/accept", json={"user_id": id_a}, headers=hdr_b).status_code == 200
        friends_a = client.get("/api/friends", headers=hdr_a).json()["friends"]
        assert [f["id"] for f in friends_a] == [id_b]

        # Reject flow with C
        assert client.post("/api/friends/request", json={"user_id": id_c}, headers=hdr_a).status_code == 201
        assert client.post("/api/friends/reject", json={"user_id": id_a}, headers=hdr_c).status_code == 200
        print("[PASS] Friends workflow: OK")

        # 3. Posts (JSON + multipart image + audience visibility)
        p_pub = client.post(
            "/api/posts",
            json={"body": "Hello friends!", "audience": "friends"},
            headers=hdr_a,
        )
        assert p_pub.status_code == 201, p_pub.text
        post_friends_id = p_pub.json()["post"]["id"]

        p_priv = client.post(
            "/api/posts",
            json={"body": "Secret note", "audience": "only_me"},
            headers=hdr_a,
        )
        assert p_priv.status_code == 201
        post_private_id = p_priv.json()["post"]["id"]

        # Multipart image post
        png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
        p_img = client.post(
            "/api/posts",
            data={"body": "Photo post", "audience": "public"},
            files={"file": ("photo.png", png_bytes, "image/png")},
            headers=hdr_a,
        )
        assert p_img.status_code == 201, p_img.text
        assert p_img.json()["post"]["image_url"] is not None

        # Fake image rejected
        bad_img = client.post(
            "/api/posts",
            data={"body": "Bad photo"},
            files={"file": ("fake.png", b"NOTPNGDATA", "image/png")},
            headers=hdr_a,
        )
        assert bad_img.status_code == 400

        # Feed visibility: B sees friends post + photo, NOT only_me; C (stranger) sees neither
        feed_b_ids = [p["id"] for p in client.get("/api/feed", headers=hdr_b).json()["posts"]]
        assert post_friends_id in feed_b_ids
        assert post_private_id not in feed_b_ids

        feed_c_ids = [p["id"] for p in client.get("/api/feed", headers=hdr_c).json()["posts"]]
        assert post_friends_id not in feed_c_ids
        assert post_private_id not in feed_c_ids
        print("[PASS] Posts, image validation, and feed visibility: OK")

        # 4. Reactions (6 types, toggle, legacy like sync, invisible -> 404)
        r_priv = client.post(
            "/api/reactions",
            json={"item_type": "post", "item_id": post_private_id, "reaction": "love"},
            headers=hdr_b,
        )
        assert r_priv.status_code == 404

        r1 = client.post(
            "/api/reactions",
            json={"item_type": "post", "item_id": post_friends_id, "reaction": "dhonnobad"},
            headers=hdr_b,
        )
        assert r1.status_code == 200
        assert r1.json()["reactions"]["my_reaction"] == "dhonnobad"
        assert r1.json()["likes"] == 0

        # Legacy like switches reaction to like and updates likes count
        lk = client.post(f"/api/posts/{post_friends_id}/like", headers=hdr_b)
        assert lk.status_code == 200 and lk.json()["likes"] == 1

        # Comments & saves
        c1 = client.post(
            f"/api/posts/{post_friends_id}/comments",
            json={"body": "Nice post!"},
            headers=hdr_b,
        )
        assert c1.status_code == 201
        assert client.post(f"/api/posts/{post_friends_id}/save", headers=hdr_b).status_code == 200
        saved_ids = [p["id"] for p in client.get("/api/saved", headers=hdr_b).json()["posts"]]
        assert post_friends_id in saved_ids
        print("[PASS] Reactions, legacy likes, comments, and saves: OK")

        # 5. Groups
        grp = client.post(
            "/api/groups",
            json={"name": "Capstone Devs", "description": "Team group", "ai_allowed": True},
            headers=hdr_a,
        )
        assert grp.status_code == 201
        gid = grp.json()["id"]
        assert client.get(f"/api/groups/{gid}/posts", headers=hdr_b).status_code == 403
        assert client.post(f"/api/groups/{gid}/join", headers=hdr_b).status_code == 200
        assert client.post(f"/api/groups/{gid}/posts", json={"body": "Group hello"}, headers=hdr_b).status_code == 201
        assert len(client.get(f"/api/groups/{gid}/posts", headers=hdr_a).json()["posts"]) == 1
        print("[PASS] Groups membership and posts: OK")

        # 6. Videos + HTTP Range streaming (206 / 416) + friends-only access
        mp4_bytes = b"\x00\x00\x00\x18ftypmp42" + b"0123456789" * 10
        v_up = client.post(
            "/api/videos",
            data={"title": "Demo Clip"},
            files={"file": ("demo.mp4", mp4_bytes, "video/mp4")},
            headers=hdr_a,
        )
        assert v_up.status_code == 201, v_up.text
        vid = v_up.json()["id"]

        # Friend B can stream with Range; stranger C gets 403
        assert client.get(f"/api/videos/{vid}/file", headers=hdr_c).status_code == 403
        r_206 = client.get(
            f"/api/videos/{vid}/file",
            headers={**hdr_b, "Range": "bytes=0-15"},
        )
        assert r_206.status_code == 206
        assert len(r_206.content) == 16
        assert r_206.headers["content-range"] == f"bytes 0-15/{len(mp4_bytes)}"

        r_416 = client.get(
            f"/api/videos/{vid}/file",
            headers={**hdr_b, "Range": "bytes=99999-"},
        )
        assert r_416.status_code == 416

        assert client.delete(f"/api/videos/{vid}", headers=hdr_b).status_code == 403
        assert client.delete(f"/api/videos/{vid}", headers=hdr_a).status_code == 200
        print("[PASS] Videos upload, Range 206/416 streaming, and permissions: OK")

        print("ALL SOCIAL TESTS PASSED!")
    finally:
        cleanup_test_users()


if __name__ == "__main__":
    run_tests()
