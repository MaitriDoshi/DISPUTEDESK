import pytest
from fastapi.testclient import TestClient

from api.main import app
from app import db

client = TestClient(app)
HEADERS = {"x-api-key": "test-key", "x-visitor-id": "testvisitor1"}


@pytest.fixture(autouse=True)
def fake_setup(monkeypatch):
    monkeypatch.setenv("API_KEY", "test-key")
    monkeypatch.setattr(db, "get_cases", lambda *args: [])


def test_health():
    assert client.get("/health").status_code == 200


def test_wrong_key_is_refused():
    headers = {**HEADERS, "x-api-key": "wrong"}
    assert client.get("/cases", headers=headers).status_code == 401


def test_list_cases():
    assert client.get("/cases", headers=HEADERS).json() == []


def test_missing_case():
    assert client.get("/cases/99", headers=HEADERS).status_code == 404


def test_bad_evidence_is_refused():
    body = {"source_case_id": 1, "removed_evidence": ["everything"]}
    response = client.post("/cases", json=body, headers=HEADERS)
    assert response.status_code == 422