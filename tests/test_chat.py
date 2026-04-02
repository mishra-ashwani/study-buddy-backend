"""
Tests for AI Chat & Analysis endpoints:
  POST /api/homework/{id}/analyze
  POST /api/homework/{id}/chat
  GET  /api/homework/{id}/chat
  GET  /api/homework/{id}/analysis

These tests mock the AI service so they don't make real LLM API calls.
"""
import pytest
from unittest.mock import patch, AsyncMock
from tests.conftest import (
    TestingSessionLocal,
    _create_student,
    _create_homework,
    auth_headers,
)


MOCK_ANALYSIS = {
    "extracted_text": "Question 1: What is 2+2? Question 2: What is 3x3?",
    "detected_subject": "Math",
    "detected_language": "en",
    "chapter_topic": "Basic Arithmetic",
    "questions_detected": ["What is 2+2?", "What is 3x3?"],
}

MOCK_CHAT_RESPONSE = "Great question! 2+2 = 4. Let me explain step by step..."


# ========================================================================
# POST /api/homework/{id}/analyze
# ========================================================================

class TestAnalyzeHomework:

    def test_analyze_requires_auth(self, client):
        db = TestingSessionLocal()
        student = _create_student(db)
        hw = _create_homework(db, student.id)
        db.close()
        resp = client.post(f"/api/homework/{hw.id}/analyze")
        assert resp.status_code == 401

    def test_analyze_nonexistent_homework_returns_404(self, client, student_token):
        resp = client.post("/api/homework/9999/analyze", headers=auth_headers(student_token))
        assert resp.status_code == 404

    def test_analyze_homework_no_photos_returns_400(self, client, student_token_and_id):
        token, student_id = student_token_and_id
        db = TestingSessionLocal()
        hw = _create_homework(db, student_id)  # no photos
        db.close()

        resp = client.post(f"/api/homework/{hw.id}/analyze", headers=auth_headers(token))
        assert resp.status_code == 400
        assert "no photos" in resp.json()["detail"].lower()

    def test_analyze_other_users_homework_returns_403(self, client):
        db = TestingSessionLocal()
        owner = _create_student(db, username="photo_owner")
        hw = _create_homework(db, owner.id)
        hw.photos = "fake_photo.jpg"
        db.commit()
        _create_student(db, username="photo_attacker", password="pass_x")
        db.close()

        resp = client.post("/auth/login", json={"username": "photo_attacker", "password": "pass_x"})
        token = resp.json()["access_token"]

        resp = client.post(f"/api/homework/{hw.id}/analyze", headers=auth_headers(token))
        assert resp.status_code == 403

    @patch("app.routers.chat.analyze_homework_photos", new_callable=AsyncMock)
    def test_analyze_success_saves_analysis(self, mock_analyze, client, student_token_and_id):
        mock_analyze.return_value = MOCK_ANALYSIS
        token, student_id = student_token_and_id

        db = TestingSessionLocal()
        hw = _create_homework(db, student_id)
        hw.photos = "test_photo.jpg"
        db.commit()
        db.close()

        resp = client.post(f"/api/homework/{hw.id}/analyze", headers=auth_headers(token))
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["detected_subject"] == "Math"
        assert data["detected_language"] == "en"
        assert data["homework_id"] == hw.id

    @patch("app.routers.chat.analyze_homework_photos", new_callable=AsyncMock)
    def test_analyze_cached_on_second_call(self, mock_analyze, client, student_token_and_id):
        """Second call to analyze same homework should return cached result, not re-call AI."""
        mock_analyze.return_value = MOCK_ANALYSIS
        token, student_id = student_token_and_id

        db = TestingSessionLocal()
        hw = _create_homework(db, student_id)
        hw.photos = "test_photo.jpg"
        db.commit()
        db.close()

        # First call
        client.post(f"/api/homework/{hw.id}/analyze", headers=auth_headers(token))
        # Second call
        resp = client.post(f"/api/homework/{hw.id}/analyze", headers=auth_headers(token))
        assert resp.status_code == 200

        # AI should only be called once (second call returns cached analysis)
        mock_analyze.assert_called_once()


# ========================================================================
# POST /api/homework/{id}/chat
# ========================================================================

class TestSendChatMessage:

    def test_chat_requires_auth(self, client):
        db = TestingSessionLocal()
        student = _create_student(db)
        hw = _create_homework(db, student.id)
        db.close()
        resp = client.post(f"/api/homework/{hw.id}/chat", json={"message": "help me"})
        assert resp.status_code == 401

    def test_chat_nonexistent_homework_returns_404(self, client, student_token):
        resp = client.post(
            "/api/homework/9999/chat",
            json={"message": "help me"},
            headers=auth_headers(student_token),
        )
        assert resp.status_code == 404

    def test_chat_other_users_homework_returns_403(self, client):
        db = TestingSessionLocal()
        owner = _create_student(db, username="chat_owner")
        hw = _create_homework(db, owner.id)
        _create_student(db, username="chat_attacker", password="pass_c")
        db.close()

        resp = client.post("/auth/login", json={"username": "chat_attacker", "password": "pass_c"})
        token = resp.json()["access_token"]

        resp = client.post(
            f"/api/homework/{hw.id}/chat",
            json={"message": "help me"},
            headers=auth_headers(token),
        )
        assert resp.status_code == 403

    @patch("app.routers.chat.chat_with_tutor", new_callable=AsyncMock)
    def test_send_message_success(self, mock_chat, client, student_token_and_id):
        mock_chat.return_value = MOCK_CHAT_RESPONSE
        token, student_id = student_token_and_id

        db = TestingSessionLocal()
        hw = _create_homework(db, student_id)
        db.close()

        resp = client.post(
            f"/api/homework/{hw.id}/chat",
            json={"message": "What is 2+2?", "language": "en"},
            headers=auth_headers(token),
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["role"] == "assistant"
        assert data["message"] == MOCK_CHAT_RESPONSE
        assert data["homework_id"] == hw.id

    @patch("app.routers.chat.chat_with_tutor", new_callable=AsyncMock)
    def test_send_message_saves_user_and_assistant_messages(self, mock_chat, client, student_token_and_id):
        """Each chat exchange should create 2 DB records: user + assistant."""
        mock_chat.return_value = MOCK_CHAT_RESPONSE
        token, student_id = student_token_and_id

        db = TestingSessionLocal()
        hw = _create_homework(db, student_id)
        db.close()

        client.post(
            f"/api/homework/{hw.id}/chat",
            json={"message": "Hello tutor", "language": "en"},
            headers=auth_headers(token),
        )

        # Fetch history — should have 2 messages
        history_resp = client.get(
            f"/api/homework/{hw.id}/chat",
            headers=auth_headers(token),
        )
        assert history_resp.status_code == 200
        messages = history_resp.json()
        assert len(messages) == 2
        roles = [m["role"] for m in messages]
        assert "user" in roles
        assert "assistant" in roles

    @patch("app.routers.chat.chat_with_tutor", new_callable=AsyncMock)
    def test_send_message_hindi_language(self, mock_chat, client, student_token_and_id):
        mock_chat.return_value = "ठीक है! 2+2 = 4 होता है।"
        token, student_id = student_token_and_id

        db = TestingSessionLocal()
        hw = _create_homework(db, student_id)
        db.close()

        resp = client.post(
            f"/api/homework/{hw.id}/chat",
            json={"message": "2+2 क्या होता है?", "language": "hi"},
            headers=auth_headers(token),
        )
        assert resp.status_code == 200
        assert resp.json()["language"] == "hi"

    def test_send_empty_message_returns_422(self, client, student_token_and_id):
        token, student_id = student_token_and_id
        db = TestingSessionLocal()
        hw = _create_homework(db, student_id)
        db.close()

        resp = client.post(
            f"/api/homework/{hw.id}/chat",
            json={},
            headers=auth_headers(token),
        )
        assert resp.status_code == 422


# ========================================================================
# GET /api/homework/{id}/chat
# ========================================================================

class TestGetChatHistory:

    def test_get_chat_history_requires_auth(self, client):
        db = TestingSessionLocal()
        student = _create_student(db)
        hw = _create_homework(db, student.id)
        db.close()
        resp = client.get(f"/api/homework/{hw.id}/chat")
        assert resp.status_code == 401

    def test_get_chat_history_empty_initially(self, client, student_token_and_id):
        token, student_id = student_token_and_id
        db = TestingSessionLocal()
        hw = _create_homework(db, student_id)
        db.close()

        resp = client.get(f"/api/homework/{hw.id}/chat", headers=auth_headers(token))
        assert resp.status_code == 200
        assert resp.json() == []

    def test_get_chat_history_nonexistent_returns_404(self, client, student_token):
        resp = client.get("/api/homework/9999/chat", headers=auth_headers(student_token))
        assert resp.status_code == 404

    def test_get_chat_history_other_users_returns_403(self, client):
        db = TestingSessionLocal()
        owner = _create_student(db, username="hist_owner")
        hw = _create_homework(db, owner.id)
        _create_student(db, username="hist_spy", password="pass_spy")
        db.close()

        resp = client.post("/auth/login", json={"username": "hist_spy", "password": "pass_spy"})
        token = resp.json()["access_token"]

        resp = client.get(f"/api/homework/{hw.id}/chat", headers=auth_headers(token))
        assert resp.status_code == 403


# ========================================================================
# GET /api/homework/{id}/analysis
# ========================================================================

class TestGetAnalysis:

    def test_get_analysis_requires_auth(self, client):
        db = TestingSessionLocal()
        student = _create_student(db)
        hw = _create_homework(db, student.id)
        db.close()
        resp = client.get(f"/api/homework/{hw.id}/analysis")
        assert resp.status_code == 401

    def test_get_analysis_not_analyzed_returns_404(self, client, student_token_and_id):
        token, student_id = student_token_and_id
        db = TestingSessionLocal()
        hw = _create_homework(db, student_id)
        db.close()

        resp = client.get(f"/api/homework/{hw.id}/analysis", headers=auth_headers(token))
        assert resp.status_code == 404
        assert "not analyzed" in resp.json()["detail"].lower()

    @patch("app.routers.chat.analyze_homework_photos", new_callable=AsyncMock)
    def test_get_analysis_after_analyze(self, mock_analyze, client, student_token_and_id):
        mock_analyze.return_value = MOCK_ANALYSIS
        token, student_id = student_token_and_id

        db = TestingSessionLocal()
        hw = _create_homework(db, student_id)
        hw.photos = "fake.jpg"
        db.commit()
        db.close()

        # Analyze first
        client.post(f"/api/homework/{hw.id}/analyze", headers=auth_headers(token))

        # Then get analysis
        resp = client.get(f"/api/homework/{hw.id}/analysis", headers=auth_headers(token))
        assert resp.status_code == 200
        assert resp.json()["detected_subject"] == "Math"
