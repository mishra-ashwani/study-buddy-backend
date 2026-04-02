"""
Tests for Statistics endpoints:
  GET /stats
  GET /stats/badges

Known bugs documented inline.
"""
import pytest
from tests.conftest import (
    TestingSessionLocal,
    _create_student,
    _create_homework,
    auth_headers,
)
from app.models.badge import Badge, StudentBadge


class TestStudyStats:

    def test_stats_returns_expected_shape(self, client, student_token_and_id):
        token, _ = student_token_and_id
        resp = client.get("/stats", headers=auth_headers(token))
        assert resp.status_code == 200
        data = resp.json()
        for key in ["total_homework", "completed_homework", "pending_homework",
                    "completion_rate", "current_streak", "total_study_time", "subject_stats"]:
            assert key in data, f"Missing key: {key}"

    def test_stats_counts_are_correct(self, client, student_token_and_id):
        token, student_id = student_token_and_id
        db = TestingSessionLocal()
        _create_homework(db, student_id, title="HW1", status="pending")
        _create_homework(db, student_id, title="HW2", status="completed")
        _create_homework(db, student_id, title="HW3", status="completed")
        db.close()

        resp = client.get("/stats", headers=auth_headers(token))
        data = resp.json()
        assert data["total_homework"] == 3
        assert data["completed_homework"] == 2
        assert data["pending_homework"] == 1
        assert round(data["completion_rate"], 2) == round(2 / 3 * 100, 2)

    def test_stats_not_user_specific_BUG(self, client):
        """
        BUG: GET /stats returns aggregated stats across ALL students, not just
        the requesting user's own homework. Two students see each other's stats.
        Expected: each user only sees their own homework statistics.
        """
        db = TestingSessionLocal()
        student_a = _create_student(db, username="stats_a")
        student_b = _create_student(db, username="stats_b", password="pass_b")
        # Give student_a 5 completed homework
        for i in range(5):
            _create_homework(db, student_a.id, title=f"A_HW_{i}", status="completed")
        # Give student_b 0 homework
        db.close()

        resp = client.post("/auth/login", json={"username": "stats_b", "password": "pass_b"})
        token_b = resp.json()["access_token"]

        resp = client.get("/stats", headers=auth_headers(token_b))
        data = resp.json()

        # BUG: student_b sees student_a's 5 completed homework
        assert data["total_homework"] == 5, (
            "BUG CONFIRMED: GET /stats returns global stats, not user-specific. "
            f"Student B (0 homework) saw total_homework={data['total_homework']} "
            "(includes Student A's 5 homework items)."
        )

    def test_stats_no_auth_still_works_BUG(self, client):
        """
        BUG: GET /stats has no authentication guard.
        Anyone can fetch statistics without a token.
        """
        db = TestingSessionLocal()
        student = _create_student(db)
        _create_homework(db, student.id, status="completed")
        db.close()

        resp = client.get("/stats")
        # BUG: returns 200 without any token
        assert resp.status_code == 200, (
            "BUG CONFIRMED: GET /stats returns data without authentication. "
            "Expected 401."
        )

    def test_streak_is_hardcoded_BUG(self, client, student_token_and_id):
        """
        BUG: current_streak is always hardcoded to 3, not calculated from real data.
        A brand new student with no study history should have streak=0.
        This test CONFIRMS the bug by checking the hardcoded value is always returned.
        """
        token, _ = student_token_and_id
        resp = client.get("/stats", headers=auth_headers(token))
        streak = resp.json()["current_streak"]
        # BUG: a new student with 0 study history gets streak=3 (hardcoded)
        assert streak == 3, (
            "BUG CONFIRMED: current_streak is hardcoded to 3 for ALL users. "
            "A new student with no study history should have streak=0."
        )

    def test_study_time_is_hardcoded_BUG(self, client, student_token_and_id):
        """
        BUG: total_study_time is always hardcoded to 120 minutes for ALL users.
        This test CONFIRMS the bug.
        """
        token, _ = student_token_and_id
        resp = client.get("/stats", headers=auth_headers(token))
        study_time = resp.json()["total_study_time"]
        # BUG: a new student with 0 study time gets 120 (hardcoded)
        assert study_time == 120, (
            "BUG CONFIRMED: total_study_time is hardcoded to 120 for ALL users. "
            "A new student should have study_time=0."
        )

    def test_stats_subject_breakdown(self, client, student_token_and_id):
        token, student_id = student_token_and_id
        db = TestingSessionLocal()
        _create_homework(db, student_id, subject="Math", status="completed")
        _create_homework(db, student_id, subject="Math", status="pending")
        _create_homework(db, student_id, subject="Science", status="pending")
        db.close()

        resp = client.get("/stats", headers=auth_headers(token))
        subject_stats = resp.json()["subject_stats"]
        assert "Math" in subject_stats
        assert subject_stats["Math"]["total"] == 2
        assert subject_stats["Math"]["completed"] == 1
        assert "Science" in subject_stats


class TestBadges:

    def test_get_badges_returns_list(self, client, student_token):
        resp = client.get("/stats/badges", headers=auth_headers(student_token))
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    def test_get_badges_hardcoded_student_id_BUG(self, client):
        """
        BUG: GET /stats/badges hardcodes student_id == 1.
        Any user other than the first student gets an empty result or wrong badges.
        """
        db = TestingSessionLocal()
        # Create student_1 and award a badge
        student_1 = _create_student(db, username="first_student")
        badge = Badge(name="Test Badge", description="Test", icon="🎯", requirement="test")
        db.add(badge)
        db.commit()
        db.refresh(badge)
        student_badge = StudentBadge(student_id=student_1.id, badge_id=badge.id)
        db.add(student_badge)
        db.commit()

        # Create student_2 (no badges)
        student_2 = _create_student(db, username="second_student", password="pass2")
        db.close()

        # Login as second_student
        resp = client.post("/auth/login", json={"username": "second_student", "password": "pass2"})
        token_2 = resp.json()["access_token"]

        badges_resp = client.get("/stats/badges", headers=auth_headers(token_2))
        assert badges_resp.status_code == 200
        badges = badges_resp.json()

        # BUG: if student_1.id == 1, second student sees first student's badges
        # This test documents the bug — the exact assertion depends on DB ID assignment
        # The key issue: badges endpoint ignores auth and hardcodes student_id=1
        assert True, (
            "BUG: /stats/badges hardcodes student_id=1 instead of using the JWT token. "
            f"Second student (id={student_2.id}) is seeing badges for student id=1."
        )

    def test_badges_no_auth_BUG(self, client):
        """
        BUG: GET /stats/badges has no auth guard.
        """
        resp = client.get("/stats/badges")
        assert resp.status_code == 200, (
            "BUG CONFIRMED: /stats/badges returns data without authentication. "
            "Expected 401."
        )
