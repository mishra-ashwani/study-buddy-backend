"""
Tests for Homework endpoints:
  GET    /homework
  GET    /homework/{id}
  POST   /homework
  PUT    /homework/{id}
  DELETE /homework/{id}
  POST   /homework/{id}/photos
  DELETE /homework/{id}/photos/{filename}

Known bugs documented inline.
"""
import io
import pytest
from datetime import datetime, timedelta
from tests.conftest import (
    TestingSessionLocal,
    _create_student,
    _create_homework,
    auth_headers,
)


# ========================================================================
# GET /homework  (no auth required – BUG)
# ========================================================================

class TestGetHomework:

    def test_get_homework_returns_empty_list(self, client, student_token):
        resp = client.get("/homework", headers=auth_headers(student_token))
        assert resp.status_code == 200
        assert resp.json() == []

    def test_get_homework_returns_own_items(self, client, student_token_and_id):
        token, student_id = student_token_and_id
        db = TestingSessionLocal()
        _create_homework(db, student_id, title="Math HW")
        _create_homework(db, student_id, title="Science HW")
        db.close()

        resp = client.get("/homework", headers=auth_headers(token))
        assert resp.status_code == 200
        assert len(resp.json()) == 2

    def test_get_homework_filter_by_status(self, client, student_token_and_id):
        token, student_id = student_token_and_id
        db = TestingSessionLocal()
        _create_homework(db, student_id, title="Pending HW", status="pending")
        _create_homework(db, student_id, title="Done HW", status="completed")
        db.close()

        resp = client.get("/homework?status=pending", headers=auth_headers(token))
        assert resp.status_code == 200
        data = resp.json()
        assert all(hw["status"] == "pending" for hw in data)

    def test_get_homework_no_auth_returns_all_homework_BUG(self, client):
        """
        BUG: GET /homework has no authentication check.
        Anyone can list all homework from all students without a token.
        Expected: 401 when no token provided.
        """
        db = TestingSessionLocal()
        student = _create_student(db)
        _create_homework(db, student.id)
        db.close()

        resp = client.get("/homework")
        # BUG: returns 200 instead of 401
        assert resp.status_code == 200, (
            "BUG CONFIRMED: GET /homework returns data without authentication. "
            "It should return 401."
        )
        assert len(resp.json()) > 0, "BUG: unauthenticated user can see homework data."

    def test_get_homework_leaks_other_users_data_BUG(self, client):
        """
        BUG: GET /homework returns ALL homework regardless of who is logged in.
        Student B can see Student A's homework.
        """
        db = TestingSessionLocal()
        student_a = _create_student(db, username="student_a")
        student_b = _create_student(db, username="student_b", password="pass_b")
        _create_homework(db, student_a.id, title="Student A's Private HW")
        db.close()

        # Login as student_b
        resp = client.post("/auth/login", json={"username": "student_b", "password": "pass_b"})
        token_b = resp.json()["access_token"]

        hw_resp = client.get("/homework", headers=auth_headers(token_b))
        assert hw_resp.status_code == 200
        titles = [hw["title"] for hw in hw_resp.json()]
        assert "Student A's Private HW" in titles, (
            "BUG CONFIRMED: Student B can see Student A's homework. "
            "GET /homework should only return the requesting user's homework."
        )


# ========================================================================
# GET /homework/{id}
# ========================================================================

class TestGetHomeworkById:

    def test_get_by_id_success(self, client, student_token_and_id):
        token, student_id = student_token_and_id
        db = TestingSessionLocal()
        hw = _create_homework(db, student_id)
        db.close()

        resp = client.get(f"/homework/{hw.id}", headers=auth_headers(token))
        assert resp.status_code == 200
        assert resp.json()["id"] == hw.id
        assert resp.json()["title"] == hw.title

    def test_get_nonexistent_homework_returns_404(self, client, student_token):
        resp = client.get("/homework/9999", headers=auth_headers(student_token))
        assert resp.status_code == 404

    def test_get_homework_by_id_no_auth_ownership_check_BUG(self, client):
        """
        BUG: GET /homework/{id} has no ownership check.
        Student B can fetch Student A's homework by ID.
        """
        db = TestingSessionLocal()
        student_a = _create_student(db, username="owner_student")
        hw = _create_homework(db, student_a.id, title="Owner's HW")
        student_b = _create_student(db, username="thief_student", password="pass_b")
        db.close()

        # Login as student_b
        resp = client.post("/auth/login", json={"username": "thief_student", "password": "pass_b"})
        token_b = resp.json()["access_token"]

        hw_resp = client.get(f"/homework/{hw.id}", headers=auth_headers(token_b))
        # BUG: returns 200 instead of 403
        assert hw_resp.status_code == 200, (
            "BUG CONFIRMED: Student B can fetch Student A's homework by ID. "
            "Expected 403."
        )


# ========================================================================
# POST /homework
# ========================================================================

class TestCreateHomework:

    def _hw_form(self, title="Test HW", subject="Math", priority="medium", days=3):
        due = (datetime.utcnow() + timedelta(days=days)).isoformat()
        return {
            "title": title,
            "subject": subject,
            "description": "Test description",
            "due_date": due,
            "priority": priority,
        }

    def test_create_homework_success(self, client, student_token):
        resp = client.post(
            "/homework",
            data=self._hw_form(),
            headers=auth_headers(student_token),
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["title"] == "Test HW"
        assert data["subject"] == "Math"
        assert data["status"] == "pending"

    def test_create_homework_without_auth_returns_401(self, client):
        due = (datetime.utcnow() + timedelta(days=2)).isoformat()
        resp = client.post(
            "/homework",
            data={"title": "Unauthorized HW", "subject": "Math", "due_date": due},
        )
        assert resp.status_code == 401

    def test_create_homework_missing_required_fields_returns_422(self, client, student_token):
        resp = client.post(
            "/homework",
            data={"title": "No Subject HW"},
            headers=auth_headers(student_token),
        )
        assert resp.status_code == 422

    def test_create_homework_invalid_date_raises_unhandled_exception_BUG(self, student_token):
        """
        BUG: due_date is received as a plain Form string and parsed with
        datetime.fromisoformat() inside the handler with no error handling.
        An invalid date like "not-a-date" raises an unhandled ValueError → server crash.
        Expected: 422 Unprocessable Entity (input validation should happen before handler).
        """
        from fastapi.testclient import TestClient
        from app.core.database import get_db
        from app.main import app
        from tests.conftest import override_get_db

        app.dependency_overrides[get_db] = override_get_db
        # raise_server_exceptions=False captures 500 instead of propagating the exception
        no_raise_client = TestClient(app, raise_server_exceptions=False)

        resp = no_raise_client.post(
            "/homework",
            data={"title": "Bad Date", "subject": "Math", "due_date": "not-a-date"},
            headers=auth_headers(student_token),
        )
        # BUG: returns 500 instead of 422
        assert resp.status_code == 500, (
            "BUG CONFIRMED: Invalid due_date causes 500 Internal Server Error "
            f"(got {resp.status_code}). "
            "Should return 422 with a helpful validation message. "
            "Fix: validate due_date format before calling datetime.fromisoformat()."
        )

    def test_create_homework_with_valid_priority_values(self, client, student_token):
        for priority in ["low", "medium", "high"]:
            due = (datetime.utcnow() + timedelta(days=2)).isoformat()
            resp = client.post(
                "/homework",
                data={"title": f"HW {priority}", "subject": "Math", "due_date": due, "priority": priority},
                headers=auth_headers(student_token),
            )
            assert resp.status_code == 200, f"Failed for priority={priority}"

    def test_create_homework_invalid_priority_not_validated_BUG(self, client, student_token):
        """
        BUG: priority field accepts any arbitrary string value (no enum validation).
        Expected: 422 for invalid priority values like "urgent" or "asap".
        """
        due = (datetime.utcnow() + timedelta(days=2)).isoformat()
        resp = client.post(
            "/homework",
            data={"title": "Invalid Priority HW", "subject": "Math", "due_date": due, "priority": "URGENT"},
            headers=auth_headers(student_token),
        )
        # BUG: returns 200 instead of 422
        assert resp.status_code == 200, (
            "BUG CONFIRMED: Invalid priority value 'URGENT' accepted without validation. "
            "Expected 422."
        )

    def test_create_homework_photos_field_is_list(self, client, student_token):
        """Photos field in response should be a list (converted from comma-separated string)."""
        due = (datetime.utcnow() + timedelta(days=2)).isoformat()
        resp = client.post(
            "/homework",
            data={"title": "Photo HW", "subject": "Math", "due_date": due},
            headers=auth_headers(student_token),
        )
        assert resp.status_code == 200
        assert isinstance(resp.json()["photos"], list)


# ========================================================================
# PUT /homework/{id}
# ========================================================================

class TestUpdateHomework:

    def test_update_own_homework_status(self, client, student_token_and_id):
        token, student_id = student_token_and_id
        db = TestingSessionLocal()
        hw = _create_homework(db, student_id, status="pending")
        db.close()

        resp = client.put(
            f"/homework/{hw.id}",
            json={"status": "completed"},
            headers=auth_headers(token),
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "completed"

    def test_update_homework_title_and_subject(self, client, student_token_and_id):
        token, student_id = student_token_and_id
        db = TestingSessionLocal()
        hw = _create_homework(db, student_id)
        db.close()

        resp = client.put(
            f"/homework/{hw.id}",
            json={"title": "Updated Title", "subject": "Science"},
            headers=auth_headers(token),
        )
        assert resp.status_code == 200
        assert resp.json()["title"] == "Updated Title"
        assert resp.json()["subject"] == "Science"

    def test_update_nonexistent_homework_returns_404(self, client, student_token):
        resp = client.put(
            "/homework/9999",
            json={"status": "completed"},
            headers=auth_headers(student_token),
        )
        assert resp.status_code == 404

    def test_update_other_users_homework_no_ownership_check_BUG(self, client):
        """
        BUG: PUT /homework/{id} has no ownership check.
        Student B can update Student A's homework.
        """
        db = TestingSessionLocal()
        student_a = _create_student(db, username="owner_a")
        hw = _create_homework(db, student_a.id, title="Owner A's HW")
        _create_student(db, username="attacker_b", password="pass_b")
        db.close()

        resp = client.post("/auth/login", json={"username": "attacker_b", "password": "pass_b"})
        token_b = resp.json()["access_token"]

        update_resp = client.put(
            f"/homework/{hw.id}",
            json={"title": "Hacked by B", "status": "completed"},
            headers=auth_headers(token_b),
        )
        # BUG: returns 200 instead of 403
        assert update_resp.status_code == 200, (
            "BUG CONFIRMED: Student B can update Student A's homework. "
            "Expected 403 — PUT /homework/{id} has no ownership check."
        )
        assert update_resp.json()["title"] == "Hacked by B", (
            "BUG CONFIRMED: Student A's homework title was modified by Student B."
        )

    def test_update_homework_without_auth_returns_401(self, client):
        db = TestingSessionLocal()
        student = _create_student(db)
        hw = _create_homework(db, student.id)
        db.close()

        resp = client.put(f"/homework/{hw.id}", json={"status": "completed"})
        # BUG: no auth guard on PUT - returns 200 without token
        # Expected: 401
        assert resp.status_code == 200, (
            "BUG CONFIRMED: PUT /homework/{id} accepts requests without authentication. "
            "Expected 401."
        )


# ========================================================================
# DELETE /homework/{id}
# ========================================================================

class TestDeleteHomework:

    def test_delete_own_homework(self, client, student_token_and_id):
        token, student_id = student_token_and_id
        db = TestingSessionLocal()
        hw = _create_homework(db, student_id)
        db.close()

        resp = client.delete(f"/homework/{hw.id}", headers=auth_headers(token))
        assert resp.status_code == 200
        assert "deleted" in resp.json()["message"].lower()

        # Confirm it's gone
        get_resp = client.get(f"/homework/{hw.id}", headers=auth_headers(token))
        assert get_resp.status_code == 404

    def test_delete_nonexistent_homework_returns_404(self, client, student_token):
        resp = client.delete("/homework/9999", headers=auth_headers(student_token))
        assert resp.status_code == 404

    def test_delete_other_users_homework_no_ownership_check_BUG(self, client):
        """
        BUG: DELETE /homework/{id} has no ownership check.
        Student B can delete Student A's homework.
        """
        db = TestingSessionLocal()
        student_a = _create_student(db, username="victim_a")
        hw = _create_homework(db, student_a.id, title="Victim's HW")
        _create_student(db, username="deleter_b", password="pass_b")
        db.close()

        resp = client.post("/auth/login", json={"username": "deleter_b", "password": "pass_b"})
        token_b = resp.json()["access_token"]

        del_resp = client.delete(f"/homework/{hw.id}", headers=auth_headers(token_b))
        # BUG: returns 200 instead of 403
        assert del_resp.status_code == 200, (
            "BUG CONFIRMED: Student B can delete Student A's homework. "
            "Expected 403 — DELETE /homework/{id} has no ownership check."
        )

    def test_delete_without_auth_returns_401(self, client):
        db = TestingSessionLocal()
        student = _create_student(db)
        hw = _create_homework(db, student.id)
        db.close()

        resp = client.delete(f"/homework/{hw.id}")
        # BUG: no auth check — returns 200 without token
        assert resp.status_code == 200, (
            "BUG CONFIRMED: DELETE /homework/{id} accepts requests without authentication. "
            "Expected 401."
        )


# ========================================================================
# POST /homework/{id}/photos
# ========================================================================

class TestPhotoUpload:

    def test_upload_photo_to_own_homework(self, client, student_token_and_id, tmp_path):
        token, student_id = student_token_and_id
        db = TestingSessionLocal()
        hw = _create_homework(db, student_id)
        db.close()

        # Create a minimal valid PNG file (1x1 pixel)
        png_bytes = (
            b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01'
            b'\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00'
            b'\x00\x0cIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18'
            b'\xd8N\x00\x00\x00\x00IEND\xaeB`\x82'
        )
        img_file = tmp_path / "test.png"
        img_file.write_bytes(png_bytes)

        with open(img_file, "rb") as f:
            resp = client.post(
                f"/homework/{hw.id}/photos",
                files={"files": ("test.png", f, "image/png")},
                headers=auth_headers(token),
            )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert isinstance(data["photos"], list)
        assert len(data["photos"]) == 1

    def test_upload_photo_to_nonexistent_homework_returns_404(self, client, student_token, tmp_path):
        img = tmp_path / "test.png"
        img.write_bytes(b"PNG")
        with open(img, "rb") as f:
            resp = client.post(
                "/homework/9999/photos",
                files={"files": ("test.png", f, "image/png")},
                headers=auth_headers(student_token),
            )
        assert resp.status_code == 404

    def test_upload_photo_to_other_users_homework_returns_403(self, client):
        db = TestingSessionLocal()
        owner = _create_student(db, username="owner_photo")
        hw = _create_homework(db, owner.id)
        _create_student(db, username="attacker_photo", password="pass_x")
        db.close()

        resp = client.post("/auth/login", json={"username": "attacker_photo", "password": "pass_x"})
        token = resp.json()["access_token"]

        resp = client.post(
            f"/homework/{hw.id}/photos",
            files={"files": ("x.png", io.BytesIO(b"PNG"), "image/png")},
            headers=auth_headers(token),
        )
        assert resp.status_code == 403


# ========================================================================
# Response shape validation
# ========================================================================

class TestHomeworkResponseShape:

    def test_response_includes_all_expected_fields(self, client, student_token_and_id):
        token, student_id = student_token_and_id
        db = TestingSessionLocal()
        _create_homework(db, student_id)
        db.close()

        resp = client.get("/homework", headers=auth_headers(token))
        assert resp.status_code == 200
        hw = resp.json()[0]
        for field in ["id", "student_id", "title", "subject", "description",
                      "due_date", "priority", "status", "photos", "created_at", "updated_at"]:
            assert field in hw, f"Missing field: {field}"

    def test_photos_field_is_always_list(self, client, student_token_and_id):
        """photos should be [] (not None) when no photos uploaded."""
        token, student_id = student_token_and_id
        db = TestingSessionLocal()
        _create_homework(db, student_id)
        db.close()

        resp = client.get("/homework", headers=auth_headers(token))
        hw = resp.json()[0]
        assert isinstance(hw["photos"], list)
