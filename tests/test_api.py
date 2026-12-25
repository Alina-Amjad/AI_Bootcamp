"""API behaviour: success, validation, refusal and provider failure."""
from conftest import make_client  # helper


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}  # alive


def test_ask_returns_grounded_answer(client):
    r = client.post("/v1/ask", json={"question": "How many days of annual leave do I get?"})  # a normal question
    assert r.status_code == 200  # success
    body = r.json()  # the answer
    assert "24 days" in body["answer"] and body["sources"] == ["leave_policy"] and body["refused"] is False  # grounded


def test_out_of_scope_question_is_refused(client):
    body = client.post("/v1/ask", json={"question": "What is the capital of France?"}).json()  # not in the documents
    assert body["refused"] is True and body["sources"] == []  # honest refusal


def test_invalid_input_is_422(client):
    assert client.post("/v1/ask", json={"question": "hi"}).status_code == 422  # too short
    assert client.post("/v1/ask", json={}).status_code == 422  # missing field


def test_provider_timeout_becomes_clean_504():
    c = make_client(simulate_failure="timeout")  # the model always times out
    r = c.post("/v1/ask", json={"question": "How many days of annual leave do I get?"})  # ask anyway
    assert r.status_code == 504  # gateway timeout
    err = r.json()["error"]  # standard error body
    assert err["code"] == "PROVIDER_TIMEOUT" and err["request_id"] == r.headers["X-Request-ID"]  # id ties response and log


def test_version_endpoint(client):
    assert client.get("/v1/version").json() == {"model_version": "mock-2025-01", "prompt_version": "v1"}  # release info
