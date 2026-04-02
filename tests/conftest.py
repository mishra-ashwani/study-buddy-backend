"""
Test configuration and shared fixtures for Study Buddy backend tests.
Uses SQLite in-memory database so no real MySQL/Postgres is required.
"""
import os

# Override DATABASE_URL BEFORE any app modules are imported.
# This ensures app.core.database uses SQLite, not MySQL.
os.environ["DATABASE_URL"] = "sqlite:///./test_studybuddy.db"
# Provide dummy secrets so pydantic-settings doesn't fail
os.environ.setdefault("SECRET_KEY", "test-secret-key-not-for-production")
os.environ.setdefault("ALGORITHM", "HS256")
os.environ.setdefault("LLM_PROVIDER", "openai")
os.environ.setdefault("OPENAI_API_KEY", "sk-test-dummy")
os.environ.setdefault("GEMINI_API_KEY", "")
os.environ.setdefault("ANTHROPIC_API_KEY", "")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
from app.main import app
from app.core.security import get_password_hash
from app.models.user import User
from app.models.homework import Homework
from app.models.badge import Badge, StudentBadge
from datetime import datetime, timedelta

# -----------------------------------------------------------------------
# In-memory SQLite engine for all tests
# -----------------------------------------------------------------------
TEST_DB_URL = "sqlite:///./test_studybuddy.db"

engine = create_engine(
    TEST_DB_URL,
    connect_args={"check_same_thread": False},
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, expire_on_commit=False)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    """Create all tables once per test session."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(autouse=True)
def clean_db():
    """Wipe all data between tests."""
    yield
    db = TestingSessionLocal()
    # Delete in dependency order
    from app.models.chat import ChatMessage, HomeworkAnalysis
    db.query(ChatMessage).delete()
    db.query(HomeworkAnalysis).delete()
    db.query(StudentBadge).delete()
    db.query(Homework).delete()
    db.query(Badge).delete()
    db.query(User).delete()
    db.commit()
    db.close()


@pytest.fixture
def client():
    """FastAPI test client with DB override."""
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# -----------------------------------------------------------------------
# Helper: seed users
# -----------------------------------------------------------------------

def _create_student(db, username="john", password="student123", grade=6):
    user = User(
        username=username,
        hashed_password=get_password_hash(password),
        full_name="John Smith",
        role="student",
        grade_level=grade,
        subjects="Math,Science,English",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def _create_parent(db, username="parent1", password="parent123", child=None):
    parent = User(
        username=username,
        hashed_password=get_password_hash(password),
        full_name="Jane Smith",
        role="parent",
    )
    db.add(parent)
    db.commit()
    db.refresh(parent)
    if child:
        child.parent_id = parent.id
        db.commit()
    return parent


def _create_homework(db, student_id, title="Math HW", subject="Math", status="pending", days_offset=2):
    hw = Homework(
        student_id=student_id,
        title=title,
        subject=subject,
        description="Test homework",
        due_date=datetime.utcnow() + timedelta(days=days_offset),
        priority="medium",
        status=status,
    )
    db.add(hw)
    db.commit()
    db.refresh(hw)
    return hw


@pytest.fixture
def student_token(client):
    """Register a student and return their JWT token."""
    db = TestingSessionLocal()
    _create_student(db)
    db.close()
    resp = client.post("/auth/login", json={"username": "john", "password": "student123"})
    assert resp.status_code == 200
    return resp.json()["access_token"]


@pytest.fixture
def student_token_and_id(client):
    """Return (token, user_id) for a student."""
    db = TestingSessionLocal()
    student = _create_student(db)
    db.close()
    resp = client.post("/auth/login", json={"username": "john", "password": "student123"})
    assert resp.status_code == 200
    return resp.json()["access_token"], student.id


@pytest.fixture
def parent_token(client):
    """Register a parent (with a linked student) and return their JWT token."""
    db = TestingSessionLocal()
    student = _create_student(db)
    _create_parent(db, child=student)
    db.close()
    resp = client.post("/auth/login", json={"username": "parent1", "password": "parent123"})
    assert resp.status_code == 200
    return resp.json()["access_token"]


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}
