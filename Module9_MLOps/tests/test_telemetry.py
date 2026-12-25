"""Telemetry: request ids, metrics, structured logs and privacy."""
import json  # parse log lines
import logging  # capture logs

from aisvc.config import Settings  # settings
from aisvc.main import create_app  # app factory
from aisvc.telemetry import percentile  # helper under test
from conftest import make_client  # helper
from fastapi.testclient import TestClient  # client


def test_percentile_nearest_rank():
    assert percentile([], 95) == 0.0  # no data
    assert percentile([10, 20, 30, 40, 50], 50) == 30  # median
    assert percentile(list(range(1, 101)), 95) == 95  # p95 of 1..100


def test_metrics_count_requests_errors_and_cost():
    c = make_client()  # healthy service
    for _ in range(3):  # three good requests
        c.post("/v1/ask", json={"question": "How many days of annual leave do I get?"})
    snap = c.get("/v1/metrics").json()  # read the metrics
    assert snap["requests"] == 3 and snap["error_rate"] == 0.0  # no errors
    assert snap["prompt_tokens"] > 0 and snap["cost_usd"] > 0  # usage is tracked
    bad = make_client(simulate_failure="error")  # a failing service
    bad.post("/v1/ask", json={"question": "How many days of annual leave do I get?"})  # one failure
    assert bad.get("/v1/metrics").json()["error_rate"] == 1.0  # all requests failed


def test_log_line_has_ids_versions_and_no_question_text(caplog):
    caplog.set_level(logging.INFO, logger="aisvc")  # capture the service logger
    logging.getLogger("aisvc").propagate = True  # let pytest see it
    c = TestClient(create_app(Settings(log_to_stdout=False)))  # quiet app
    logging.getLogger("aisvc").propagate = True  # create_app switches it off, so switch it on again
    secret = "How many days of annual leave do I get?"  # private question text
    r = c.post("/v1/ask", json={"question": secret})  # one request
    fields = [rec.fields for rec in caplog.records if getattr(rec, "fields", {}).get("path") == "/v1/ask"][0]  # its log fields
    assert fields["request_id"] == r.headers["X-Request-ID"]  # same id everywhere
    assert fields["model_version"] == "mock-2025-01" and fields["status"] == 200  # versions and status
    assert "question_hash" in fields and secret not in json.dumps(fields)  # privacy: hash, never the text
