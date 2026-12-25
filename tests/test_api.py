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

def test_saved_example_is_labeled():
    response = client.get("/example", headers=HEADERS)
    assert response.json()["label"].startswith("Saved example")


def test_ai_limit(monkeypatch):
    from contextlib import contextmanager
    from types import SimpleNamespace
    from api import main

    @contextmanager
    def fake_graph():
        yield SimpleNamespace(
            get_state=lambda run: SimpleNamespace(values={}, next=()))

    monkeypatch.setattr(db, "get_cases", lambda *a: [(None, "")])
    monkeypatch.setattr(db, "use_ai_call", lambda *a: False)
    monkeypatch.setattr(main, "open_graph", fake_graph)
    assert client.post("/cases/1/run", headers=HEADERS).status_code == 429