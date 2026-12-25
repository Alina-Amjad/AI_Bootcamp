from fastapi.testclient import TestClient

from aisvc.config import Settings
from aisvc.main import create_app


def client():
    return TestClient(create_app(Settings(log_to_stdout=False)))


def test_health_check():
    assert client().get("/health").json() == {"status": "ok"}


def test_short_question_is_rejected():
    assert client().post("/v1/ask", json={"question": "a"}).status_code == 422


def test_out_of_scope_question_is_refused():
    response = client().post("/v1/ask", json={"question": "What is the capital of France?"})
    assert response.json()["refused"] is True