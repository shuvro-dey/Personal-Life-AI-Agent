"""Automated test suite for Personal Cloud Storage (My Drive)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi.testclient import TestClient
from app.main import app
from app.database import SessionLocal, Base, engine
from app.models.user import User
from app.models.storage import StorageFile, StorageFolder, StorageShare
from app.services.auth_service import hash_password, create_access_token
from app.services.storage_service import delete_physical_file

client = TestClient(app)


def cleanup_test_users():
    db = SessionLocal()
    users = db.query(User).filter(User.email.in_(["storageUserA@example.com", "storageUserB@example.com"])).all()
    user_ids = [u.id for u in users]
    if user_ids:
        files = db.query(StorageFile).filter(StorageFile.user_id.in_(user_ids)).all()
        for f in files:
            delete_physical_file(f)
        for u in users:
            db.delete(u)
        db.commit()
    db.close()


def setup_users():
    Base.metadata.create_all(bind=engine)
    cleanup_test_users()

    db = SessionLocal()
    userA = User(
        email="storageUserA@example.com",
        password_hash=hash_password("PassA12345"),
        name="Storage User A",
        preferred_language="en",
        timezone="Asia/Dhaka",
    )
    userB = User(
        email="storageUserB@example.com",
        password_hash=hash_password("PassB12345"),
        name="Storage User B",
        preferred_language="bn",
        timezone="Asia/Dhaka",
    )
    db.add(userA)
    db.add(userB)
    db.commit()
    db.refresh(userA)
    db.refresh(userB)

    tokenA = create_access_token(user_id=userA.id, email=userA.email)
    tokenB = create_access_token(user_id=userB.id, email=userB.email)
    db.close()
    return tokenA, tokenB


def run_tests():
    print("Running Personal Cloud Storage tests...")
    tokenA, tokenB = setup_users()
    headersA = {"Authorization": f"Bearer {tokenA}"}
    headersB = {"Authorization": f"Bearer {tokenB}"}

    try:
        # 1. Unauthorized access rejected
        resp = client.get("/api/storage/usage")
        assert resp.status_code == 401, f"Expected 401 without token, got {resp.status_code}"
        print("[PASS] Unauthorized access rejected: OK")

        # 2. Initial usage & empty sections
        resp = client.get("/api/storage/usage", headers=headersA)
        assert resp.status_code == 200
        usage0 = resp.json()
        assert usage0["used_bytes"] == 0
        assert usage0["quota_bytes"] > 0
        assert usage0["available_bytes"] == usage0["quota_bytes"]

        for sec in ["my_drive", "shared", "recent", "starred", "trash", "all"]:
            r = client.get(f"/api/storage/items?section={sec}", headers=headersA)
            assert r.status_code == 200, f"Browse {sec} failed: {r.text}"
            assert r.json()["files"] == []
        print("[PASS] Initial usage & all 6 sections empty state: OK")

        # 3. Folder creation, nesting, duplicate check, rename
        resp = client.post("/api/storage/folders", json={"name": "Documents"}, headers=headersA)
        assert resp.status_code == 201, resp.text
        root_folder = resp.json()
        assert root_folder["name"] == "Documents"

        resp = client.post("/api/storage/folders", json={"name": "Documents"}, headers=headersA)
        assert resp.status_code == 400, "Duplicate sibling folder should be rejected"

        resp = client.post(
            "/api/storage/folders",
            json={"name": "Semester 7", "parent_id": root_folder["id"]},
            headers=headersA,
        )
        assert resp.status_code == 201, resp.text
        sub_folder = resp.json()

        # Circular move rejected
        resp = client.patch(
            f"/api/storage/folders/{root_folder['id']}",
            json={"parent_id": sub_folder["id"]},
            headers=headersA,
        )
        assert resp.status_code == 400, "Circular folder move should be rejected"

        # Rename subfolder
        resp = client.patch(
            f"/api/storage/folders/{sub_folder['id']}",
            json={"name": "Capstone Docs"},
            headers=headersA,
        )
        assert resp.status_code == 200
        assert resp.json()["name"] == "Capstone Docs"

        # Breadcrumbs check
        resp = client.get(f"/api/storage/items?section=my_drive&folder_id={sub_folder['id']}", headers=headersA)
        assert resp.status_code == 200
        crumbs = [c["name"] for c in resp.json()["breadcrumbs"]]
        assert crumbs == ["My Drive", "Documents", "Capstone Docs"], f"Unexpected breadcrumbs: {crumbs}"
        print("[PASS] Folder CRUD, nesting, rename & breadcrumbs: OK")

        # 4. File upload validation + multi-format upload
        bad_resp = client.post(
            "/api/storage/files/upload",
            files=[("files", ("malware.exe", b"MZ...", "application/octet-stream"))],
            headers=headersA,
        )
        assert bad_resp.status_code == 400, "Unsupported .exe upload should fail"

        txt_bytes = b"Personal Life AI Agent Capstone Architecture Notes.\nStorage module ready."
        img_bytes = b"\x89PNG\r\n\x1a\n" + b"0" * 64
        mp3_bytes = b"ID3" + b"\x00" * 40
        mp4_bytes = b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 32
        docx_bytes = b"PK\x03\x04" + b"\x00" * 20

        up_resp = client.post(
            "/api/storage/files/upload",
            data={"folder_id": str(sub_folder["id"])},
            files=[
                ("files", ("../../notes.txt", txt_bytes, "text/plain")),
                ("files", ("cover.png", img_bytes, "image/png")),
                ("files", ("lecture.mp3", mp3_bytes, "audio/mpeg")),
                ("files", ("demo.mp4", mp4_bytes, "video/mp4")),
                ("files", ("report.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")),
            ],
            headers=headersA,
        )
        assert up_resp.status_code == 201, up_resp.text
        uploaded = up_resp.json()
        assert len(uploaded) == 5
        txt_file = next(f for f in uploaded if f["original_name"] == "notes.txt")
        png_file = next(f for f in uploaded if f["original_name"] == "cover.png")

        # Ensure internal disk keys are never leaked
        assert "stored_filename" not in txt_file
        assert "relative_storage_key" not in txt_file
        assert txt_file["has_extracted_text"] is True

        # AI-ready context check
        ai_resp = client.get(f"/api/storage/files/{txt_file['id']}/ai-context", headers=headersA)
        assert ai_resp.status_code == 200
        assert "Capstone Architecture Notes" in ai_resp.json()["extracted_text"]

        # Usage check
        expected_size = len(txt_bytes) + len(img_bytes) + len(mp3_bytes) + len(mp4_bytes) + len(docx_bytes)
        usage1 = client.get("/api/storage/usage", headers=headersA).json()
        assert usage1["used_bytes"] == expected_size, f"Expected {expected_size}, got {usage1['used_bytes']}"
        assert usage1["total_files"] == 5
        assert usage1["total_folders"] == 2
        print("[PASS] Multi-format upload, validation, path safety, AI readiness & dynamic usage: OK")

        # 5. File rename, move, star, search, filter, sort, content download
        resp = client.patch(
            f"/api/storage/files/{txt_file['id']}",
            json={"original_name": "architecture.txt", "is_starred": True, "move_to_root": True},
            headers=headersA,
        )
        assert resp.status_code == 200
        updated_txt = resp.json()
        assert updated_txt["original_name"] == "architecture.txt"
        assert updated_txt["is_starred"] is True
        assert updated_txt["folder_id"] is None

        # Starred section
        starred_files = client.get("/api/storage/items?section=starred", headers=headersA).json()["files"]
        assert [f["id"] for f in starred_files] == [txt_file["id"]]

        # Search + filter + sort in All Files
        search_res = client.get("/api/storage/items?section=all&search=arch&category=document", headers=headersA).json()["files"]
        assert len(search_res) == 1 and search_res[0]["id"] == txt_file["id"]

        sorted_res = client.get("/api/storage/items?section=all&sort_by=name&sort_order=asc", headers=headersA).json()["files"]
        names = [f["original_name"] for f in sorted_res]
        assert names == sorted(names, key=str.lower), f"Name sort failed: {names}"

        # Content download
        dl = client.get(f"/api/storage/files/{txt_file['id']}/content?download=true", headers=headersA)
        assert dl.status_code == 200
        assert dl.content == txt_bytes
        print("[PASS] File rename, move, star, search, filter, sort & download: OK")

        # 6. User isolation & sharing permissions
        assert client.get(f"/api/storage/files/{txt_file['id']}", headers=headersB).status_code == 404
        assert client.get(f"/api/storage/files/{txt_file['id']}/content", headers=headersB).status_code == 404
        assert client.patch(f"/api/storage/files/{txt_file['id']}", json={"original_name": "hacked.txt"}, headers=headersB).status_code == 404
        assert client.delete(f"/api/storage/files/{txt_file['id']}", headers=headersB).status_code == 404

        # Share view-only with User B
        sh = client.post(
            f"/api/storage/files/{txt_file['id']}/share",
            json={"email": "storageUserB@example.com", "permission": "view"},
            headers=headersA,
        )
        assert sh.status_code == 201, sh.text
        share_id = sh.json()["id"]

        shared_list = client.get("/api/storage/items?section=shared", headers=headersB).json()["files"]
        assert len(shared_list) == 1 and shared_list[0]["id"] == txt_file["id"]
        assert shared_list[0]["is_shared_with_me"] is True
        assert shared_list[0]["shared_permission"] == "view"

        # User B can preview inline, blocked from attachment download while view-only
        assert client.get(f"/api/storage/files/{txt_file['id']}/content?download=false", headers=headersB).status_code == 200
        assert client.get(f"/api/storage/files/{txt_file['id']}/content?download=true", headers=headersB).status_code == 403

        # Upgrade to download & then revoke
        client.post(
            f"/api/storage/files/{txt_file['id']}/share",
            json={"email": "storageUserB@example.com", "permission": "download"},
            headers=headersA,
        )
        assert client.get(f"/api/storage/files/{txt_file['id']}/content?download=true", headers=headersB).status_code == 200

        rev = client.delete(f"/api/storage/files/{txt_file['id']}/share/{share_id}", headers=headersA)
        assert rev.status_code == 200
        assert client.get("/api/storage/items?section=shared", headers=headersB).json()["files"] == []
        print("[PASS] User isolation & real sharing permission model: OK")

        # 7. Trash, restore, permanent delete, empty trash
        tr = client.post(f"/api/storage/files/{txt_file['id']}/trash", headers=headersA)
        assert tr.status_code == 200
        assert tr.json()["is_trashed"] is True
        assert [f["id"] for f in client.get("/api/storage/items?section=trash", headers=headersA).json()["files"]] == [txt_file["id"]]

        res_file = client.post(f"/api/storage/files/{txt_file['id']}/restore", headers=headersA)
        assert res_file.status_code == 200
        assert res_file.json()["is_trashed"] is False

        # Trash whole root folder & verify nested PNG also trashed, then restore
        assert client.post(f"/api/storage/folders/{root_folder['id']}/trash", headers=headersA).status_code == 200
        assert client.get("/api/storage/items?section=all", headers=headersA).json()["files"] == [updated_txt] or len(
            client.get("/api/storage/items?section=all", headers=headersA).json()["files"]
        ) == 1
        assert client.post(f"/api/storage/folders/{root_folder['id']}/restore", headers=headersA).status_code == 200
        assert len(client.get("/api/storage/items?section=all", headers=headersA).json()["files"]) == 5

        # Permanent delete PNG & verify quota freed
        assert client.delete(f"/api/storage/files/{png_file['id']}", headers=headersA).status_code == 200
        usage2 = client.get("/api/storage/usage", headers=headersA).json()
        assert usage2["used_bytes"] == expected_size - len(img_bytes)

        # Trash remaining root folder and empty trash
        client.post(f"/api/storage/folders/{root_folder['id']}/trash", headers=headersA)
        client.post(f"/api/storage/files/{txt_file['id']}/trash", headers=headersA)
        emp = client.delete("/api/storage/trash", headers=headersA)
        assert emp.status_code == 200
        usage_final = client.get("/api/storage/usage", headers=headersA).json()
        assert usage_final["used_bytes"] == 0
        assert usage_final["total_files"] == 0
        print("[PASS] Trash, restore, permanent delete & empty trash: OK")

        print("\nAll Personal Cloud Storage tests passed successfully!")
    finally:
        cleanup_test_users()


if __name__ == "__main__":
    run_tests()
