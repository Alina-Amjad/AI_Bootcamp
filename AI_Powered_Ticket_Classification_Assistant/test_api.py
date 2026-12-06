import os
from unittest.mock import patch
from fastapi.testclient import TestClient
from api import app
import service


def test_valid_ticket_returns_200():
    with patch.dict(os.environ, {"LLM_MODE": "mock", "PROMPT_VERSION": "v2"}), TestClient(app) as client:
        response = client.post(
            "/analyze",
            json={
                "ticket": "Need an out-the-door quote and discount on a new sedan.",
                "version": "v2",
                "mode": "mock",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["category"] == "price"
        assert isinstance(data["summary"], str) and len(data["summary"]) > 0


def test_blank_and_invalid_type_return_422():
    with patch.dict(os.environ, {"LLM_MODE": "mock", "PROMPT_VERSION": "v2"}), TestClient(app) as client:
        blank_res = client.post("/analyze", json={"ticket": "   "})
        assert blank_res.status_code == 422

        missing_res = client.post("/analyze", json={})
        assert missing_res.status_code == 422

        wrong_type_res = client.post("/analyze", json={"ticket": 999})
        assert wrong_type_res.status_code == 422


def test_broken_model_output_returns_502():
    with (
        patch.dict(os.environ, {"LLM_MODE": "mock", "PROMPT_VERSION": "v2"}),
        patch.object(service, "mock_reply", return_value="not valid json"),
        TestClient(app) as client,
    ):
        response = client.post(
            "/analyze",
            json={"ticket": "The app crashes when opening service history."},
        )
        assert response.status_code == 502
        assert "detail" in response.json()