"""
Tests for Authentication endpoints:
  POST /auth/register
  POST /auth/login
  GET  /auth/me   ← KNOWN BUG: returns first student, not the caller
"""
import pytest
from tests.conftest import TestingSessionLocal, _create_student, auth_headers


# ========================================================================
# POST /auth/register
# ========================================================================

class TestRegister:

    def test_register_student_success(self, client):
        payload = {
            "username": "alice",
            "password": "pass1234",
            "full_name": "Alice Wonderland",
            "role": "student",
            "grade_level": 5,
            "subjects": "Math,Science",
        }
        resp = client.post("/auth/register", json=payload)
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert data["user"]["username"] == "alice"
        assert data["user"]["role"] == "student"

    def test_register_parent_success(self, client):
        payload = {
            "username": "bob_parent",
            "password": "pass1234",
            "full_name": "Bob Parent",
            "role": "parent",
        }
        resp = client.post("/auth/register", json=payload)
        assert resp.status_code == 200, resp.text
        assert resp.json()["user"]["role"] == "parent"

    def test_register_duplicate_username_returns_400(self, client):
        db = TestingSessionLocal()
        _create_student(db, username="duplicate_user")
        db.close()

        payload = {
            "username": "duplicate_user",
            "password": "another_pass",
            "full_name": "Someone Else",
            "role": "student",
        }
        resp = client.post("/auth/register", json=payload)
        assert resp.status_code == 400
        assert "already registered" in resp.json()["detail"].lower()

    def test_register_missing_required_fields_returns_422(self, client):
        resp = client.post("/auth/register", json={"username": "incomplete"})
        assert resp.status_code == 422

    def test_register_password_too_long_returns_400(self, client):
        payload = {
            "username": "longpass",
            "password": "a" * 73,  # bcrypt limit is 72 bytes
            "full_name": "Long Pass User",
            "role": "student",
        }
        resp = client.post("/auth/register", json=payload)
        assert resp.status_code == 400
        assert "too long" in resp.json()["detail"].lower()

    def test_register_returns_token_for_immediate_login(self, client):
        """Registering should return a usable JWT token."""
        payload = {
            "username": "newstudent",
            "password": "mysecret",
            "full_name": "New Student",
            "role": "student",
            "grade_level": 3,
        }
        resp = client.post("/auth/register", json=payload)
        assert resp.status_code == 200
        token = resp.json()["access_token"]

        # Token should work for authenticated endpoints
        hw_resp = client.get("/homework", headers=auth_headers(token))
        assert hw_resp.status_code == 200


# ========================================================================
# POST /auth/login
# ========================================================================

class TestLogin:

    def test_login_valid_credentials(self, client):
        db = TestingSessionLocal()
        _create_student(db)
        db.close()

        resp = client.post("/auth/login", json={"username": "john", "password": "student123"})
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert "access_token" in data
        assert data["user"]["username"] == "john"

    def test_login_wrong_password_returns_401(self, client):
        db = TestingSessionLocal()
        _create_student(db)
        db.close()

        resp = client.post("/auth/login", json={"username": "john", "password": "wrongpass"})
        assert resp.status_code == 401
        assert "incorrect" in resp.json()["detail"].lower()

    def test_login_nonexistent_user_returns_401(self, client):
        resp = client.post("/auth/login", json={"username": "nobody", "password": "pass"})
        assert resp.status_code == 401

    def test_login_missing_fields_returns_422(self, client):
        resp = client.post("/auth/login", json={"username": "john"})
        assert resp.status_code == 422

    def test_login_token_is_usable(self, client):
        db = TestingSessionLocal()
        _create_student(db)
        db.close()

        resp = client.post("/auth/login", json={"username": "john", "password": "student123"})
        token = resp.json()["access_token"]

        hw_resp = client.get("/homework", headers=auth_headers(token))
        assert hw_resp.status_code == 200


# ========================================================================
# GET /auth/me
# BUG: This endpoint ignores the JWT and returns the first student user.
# Tests document the ACTUAL (broken) vs EXPECTED behaviour.
# ========================================================================

class TestGetMe:

    def test_get_me_requires_no_auth_currently_BUG(self, client):
        """
        BUG: /auth/me currently has no auth check.
        It returns 200 even without a token (returns first student in DB).
        Expected behaviour: 401 when no token provided.
        """
        db = TestingSessionLocal()
        _create_student(db)
        db.close()

        resp = client.get("/auth/me")
        # BUG: returns 200 instead of 401
        # Once fixed this assertion should change to: assert resp.status_code == 401
        assert resp.status_code == 200, (
            "BUG CONFIRMED: /auth/me returns 200 without any auth token. "
            "It should return 401."
        )

    def test_get_me_returns_wrong_user_for_second_student_BUG(self, client):
        """
        BUG: /auth/me always returns the first student in DB regardless of JWT.
        When two students exist, student B sees student A's data.
        """
        db = TestingSessionLocal()
        _create_student(db, username="student_a")
        _create_student(db, username="student_b", password="pass_b")
        db.close()

        # Login as student_b
        resp = client.post("/auth/login", json={"username": "student_b", "password": "pass_b"})
        assert resp.status_code == 200
        token_b = resp.json()["access_token"]

        me_resp = client.get("/auth/me", headers=auth_headers(token_b))
        # BUG: returns student_a (the first student) instead of student_b
        returned_username = me_resp.json().get("username")
        assert returned_username != "student_b", (
            "BUG CONFIRMED: /auth/me returned wrong user. "
            f"Expected 'student_b', got '{returned_username}'. "
            "The endpoint ignores the JWT token and returns the first student."
        )
