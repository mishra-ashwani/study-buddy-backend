"""
Tests confirming that entire feature areas are MISSING from the backend.

The frontend calls these endpoints, but no router exists in main.py:
  - /notes          (CRUD for study notes)
  - /flashcards     (CRUD for flashcards)
  - /quizzes        (CRUD + attempts for quizzes)
  - /parent         (parent portal)

Each test below documents a missing endpoint by confirming 404/405 is returned.
"""
import pytest
from tests.conftest import TestingSessionLocal, _create_student, auth_headers


@pytest.fixture
def token(client):
    db = TestingSessionLocal()
    _create_student(db)
    db.close()
    resp = client.post("/auth/login", json={"username": "john", "password": "student123"})
    return resp.json()["access_token"]


# ========================================================================
# NOTES – entirely missing router
# ========================================================================

class TestNotesMissingRouter:

    def test_get_notes_returns_404_MISSING(self, client, token):
        """
        MISSING: GET /notes is not registered in main.py.
        Frontend calls notesAPI.getAll() → GET /notes
        """
        resp = client.get("/notes", headers=auth_headers(token))
        assert resp.status_code == 404, (
            f"Expected 404 (router missing), got {resp.status_code}. "
            "If this passes, the notes router has been added — remove this test."
        )

    def test_create_note_returns_404_MISSING(self, client, token):
        """MISSING: POST /notes is not registered."""
        resp = client.post(
            "/notes",
            json={"subject": "Math", "title": "My Notes", "content": "Some content"},
            headers=auth_headers(token),
        )
        assert resp.status_code == 404, (
            f"Expected 404 (router missing), got {resp.status_code}."
        )

    def test_update_note_returns_404_MISSING(self, client, token):
        """MISSING: PUT /notes/{id} is not registered."""
        resp = client.put(
            "/notes/1",
            json={"content": "Updated content"},
            headers=auth_headers(token),
        )
        assert resp.status_code == 404

    def test_delete_note_returns_404_MISSING(self, client, token):
        """MISSING: DELETE /notes/{id} is not registered."""
        resp = client.delete("/notes/1", headers=auth_headers(token))
        assert resp.status_code == 404

    def test_search_notes_returns_404_MISSING(self, client, token):
        """MISSING: GET /notes/search?q=... is not registered."""
        resp = client.get("/notes/search?q=math", headers=auth_headers(token))
        assert resp.status_code == 404


# ========================================================================
# FLASHCARDS – entirely missing router
# ========================================================================

class TestFlashcardsMissingRouter:

    def test_get_flashcards_returns_404_MISSING(self, client, token):
        """MISSING: GET /flashcards is not registered."""
        resp = client.get("/flashcards", headers=auth_headers(token))
        assert resp.status_code == 404, (
            f"Expected 404 (router missing), got {resp.status_code}."
        )

    def test_create_flashcard_returns_404_MISSING(self, client, token):
        """MISSING: POST /flashcards is not registered."""
        resp = client.post(
            "/flashcards",
            json={"subject": "Math", "question": "2+2?", "answer": "4"},
            headers=auth_headers(token),
        )
        assert resp.status_code == 404

    def test_update_flashcard_returns_404_MISSING(self, client, token):
        """MISSING: PUT /flashcards/{id} is not registered."""
        resp = client.put(
            "/flashcards/1",
            json={"answer": "Updated"},
            headers=auth_headers(token),
        )
        assert resp.status_code == 404

    def test_delete_flashcard_returns_404_MISSING(self, client, token):
        """MISSING: DELETE /flashcards/{id} is not registered."""
        resp = client.delete("/flashcards/1", headers=auth_headers(token))
        assert resp.status_code == 404


# ========================================================================
# QUIZZES – entirely missing router
# ========================================================================

class TestQuizzesMissingRouter:

    def test_get_quizzes_returns_404_MISSING(self, client, token):
        """MISSING: GET /quizzes is not registered."""
        resp = client.get("/quizzes", headers=auth_headers(token))
        assert resp.status_code == 404

    def test_create_quiz_returns_404_MISSING(self, client, token):
        """MISSING: POST /quizzes is not registered."""
        resp = client.post(
            "/quizzes",
            json={
                "subject": "Math",
                "title": "Times Tables Quiz",
                "questions": [
                    {"question": "2x3=?", "options": ["5", "6", "7", "8"], "correct_answer": 1}
                ],
            },
            headers=auth_headers(token),
        )
        assert resp.status_code == 404

    def test_submit_quiz_attempt_returns_404_MISSING(self, client, token):
        """MISSING: POST /quizzes/{id}/attempt is not registered."""
        resp = client.post(
            "/quizzes/1/attempt",
            json={"answers": [0, 1, 2]},
            headers=auth_headers(token),
        )
        assert resp.status_code == 404

    def test_get_quiz_attempts_returns_404_MISSING(self, client, token):
        """MISSING: GET /quizzes/attempts is not registered."""
        resp = client.get("/quizzes/attempts", headers=auth_headers(token))
        assert resp.status_code == 404


# ========================================================================
# PARENT PORTAL – entirely missing router
# ========================================================================

class TestParentPortalMissingRouter:

    def test_get_children_returns_404_MISSING(self, client, token):
        """MISSING: GET /parent/children is not registered."""
        resp = client.get("/parent/children", headers=auth_headers(token))
        assert resp.status_code == 404

    def test_get_child_stats_returns_404_MISSING(self, client, token):
        """MISSING: GET /parent/children/{id}/stats is not registered."""
        resp = client.get("/parent/children/1/stats", headers=auth_headers(token))
        assert resp.status_code == 404

    def test_get_child_homework_returns_404_MISSING(self, client, token):
        """MISSING: GET /parent/children/{id}/homework is not registered."""
        resp = client.get("/parent/children/1/homework", headers=auth_headers(token))
        assert resp.status_code == 404
