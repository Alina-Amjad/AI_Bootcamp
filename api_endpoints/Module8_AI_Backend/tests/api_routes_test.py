"""My own tests"""
import pytest
from fastapi.testclient import TestClient

from aiapi.config import Settings
from aiapi.main import create_app

READER = {"X-API-Key": "demo-key-123"}  # reader credentials
EDITOR = {"X-API-Key": "demo-key-456"}  # editor credentials
ADMIN = {"X-API-Key": "demo-key-789"}  # admin credentials


@pytest.fixture()
def client(tmp_path):
    """A fresh app with an in-memory database for every test."""
    settings = Settings(database_url="sqlite://", upload_dir=tmp_path / "uploads", report_delay_seconds=0.0,
                        provider_timeout_seconds=0.3, provider_retries=2)  # same settings as test_api.py
    with TestClient(create_app(settings)) as c:  # 'with' runs startup so the tables exist
        yield c


def test_cleanup_admin_ok(client):
    # an admin may run cleanup
    assert client.post("/v1/admin/cleanup", headers=ADMIN).status_code == 200


def test_cleanup_reader_is_403(client):
    # failure case: a reader is known but not allowed
    assert client.post("/v1/admin/cleanup", headers=READER).status_code == 403


def test_cleanup_editor_is_403(client):
    # failure case: cleanup is admin-only, so an editor is refused too
    assert client.post("/v1/admin/cleanup", headers=EDITOR).status_code == 403


def test_cleanup_without_key_is_401(client):
    # failure case: no credentials gives 401 in the standard error shape
    r = client.post("/v1/admin/cleanup")
    assert r.status_code == 401 and r.json()["error"]["code"] == "NO_CREDENTIALS"


def test_cleanup_removes_finished_jobs(client):
    # a finished report job is gone after cleanup
    job_id = client.post("/v1/reports", json={"topic": "leave policy"}, headers=EDITOR).json()["id"]
    assert client.get(f"/v1/jobs/{job_id}", headers=READER).json()["status"] == "complete"  # it finished
    client.post("/v1/admin/cleanup", headers=ADMIN)  # remove finished jobs
    assert client.get(f"/v1/jobs/{job_id}", headers=READER).status_code == 404  # now missing


def test_error_request_id_matches_header(client):
    # the request id in the error body equals the X-Request-ID header
    r = client.post("/v1/admin/cleanup")
    assert r.json()["error"]["request_id"] == r.headers["X-Request-ID"]


def test_report_without_key_makes_two_jobs(client):
    # without an Idempotency-Key every request creates a new job
    a = client.post("/v1/reports", json={"topic": "leave"}, headers=EDITOR).json()
    b = client.post("/v1/reports", json={"topic": "leave"}, headers=EDITOR).json()
    assert a["id"] != b["id"]


def test_different_idempotency_keys_make_different_jobs(client):
    # two different keys are two different requests
    a = client.post("/v1/reports", json={"topic": "leave"}, headers={**EDITOR, "Idempotency-Key": "k1"}).json()
    b = client.post("/v1/reports", json={"topic": "leave"}, headers={**EDITOR, "Idempotency-Key": "k2"}).json()
    assert a["id"] != b["id"]


def test_tampered_jwt_is_rejected(client):
    # failure case: a real token with a damaged signature must not work
    token = client.post("/v1/auth/token", headers=EDITOR).json()["access_token"]
    bad = token[:-5] + "AAAAA"  # change the end of the signature
    r = client.get("/v1/documents", headers={"Authorization": f"Bearer {bad}"})
    assert r.status_code == 401 and r.json()["error"]["code"] == "BAD_TOKEN"


def test_question_missing_text_is_422(client):
    # failure case: a body without the required 'text' field is a validation error
    r = client.post("/v1/questions", json={}, headers=READER)
    assert r.status_code == 422 and r.json()["error"]["code"] == "VALIDATION_ERROR"


def test_question_is_saved_and_readable_by_id(client):
    # persistence: a stored question can be read back from the database
    created = client.post("/v1/questions", json={"text": "expense policy limit"}, headers=READER).json()
    again = client.get(f"/v1/questions/{created['id']}", headers=READER).json()
    assert again["id"] == created["id"] and again["answer"] == created["answer"]