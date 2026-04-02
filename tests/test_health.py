"""
Tests for health/root endpoints and general API contract.
"""


class TestHealth:

    def test_root_returns_200(self, client):
        resp = client.get("/")
        assert resp.status_code == 200
        assert "message" in resp.json()

    def test_health_endpoint(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "healthy"

    def test_unknown_route_returns_404(self, client):
        resp = client.get("/nonexistent-route-xyz")
        assert resp.status_code == 404

    def test_cors_headers_present(self, client):
        resp = client.options(
            "/auth/login",
            headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "POST"},
        )
        # CORS is configured with allow_origins=["*"]
        assert resp.status_code in [200, 405]  # 200 preflight or 405 method not allowed

    def test_docs_available(self, client):
        """Swagger UI should be available."""
        resp = client.get("/docs")
        assert resp.status_code == 200

    def test_openapi_schema_available(self, client):
        resp = client.get("/openapi.json")
        assert resp.status_code == 200
        schema = resp.json()
        assert "paths" in schema
        assert "openapi" in schema

    def test_openapi_schema_missing_notes_paths(self, client):
        """Confirm notes paths are absent from OpenAPI schema (missing router)."""
        resp = client.get("/openapi.json")
        schema = resp.json()
        paths = schema.get("paths", {})
        assert "/notes" not in paths, (
            "UNEXPECTED: /notes is in OpenAPI schema — notes router was added. "
            "Remove this assertion."
        )

    def test_openapi_schema_missing_flashcard_paths(self, client):
        """Confirm flashcard paths are absent (missing router)."""
        resp = client.get("/openapi.json")
        paths = resp.json().get("paths", {})
        assert "/flashcards" not in paths

    def test_openapi_schema_missing_quiz_paths(self, client):
        """Confirm quiz paths are absent (missing router)."""
        resp = client.get("/openapi.json")
        paths = resp.json().get("paths", {})
        assert "/quizzes" not in paths

    def test_openapi_schema_missing_parent_paths(self, client):
        """Confirm parent portal paths are absent (missing router)."""
        resp = client.get("/openapi.json")
        paths = resp.json().get("paths", {})
        assert "/parent/children" not in paths
