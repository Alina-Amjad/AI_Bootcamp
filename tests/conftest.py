"""Shared test fixtures."""
import pytest  # test framework
from fastapi.testclient import TestClient  # in-process web client

from aisvc.config import Settings  # settings
from aisvc.main import create_app  # app factory


def make_client(**overrides) -> TestClient:
    """A fresh app with quiet logs and any setting overridden."""
    return TestClient(create_app(Settings(log_to_stdout=False, **overrides)))  # new app each time


@pytest.fixture()
def client():
    """A normal client (prompt v1, no failures)."""
    return make_client()  # fresh app for each test
