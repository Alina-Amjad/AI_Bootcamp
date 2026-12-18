"""Small helpers for the Module 8 notebooks (keeps the notebooks short and readable)."""
import os  # environment variables
import subprocess  # run pytest and servers
import sys  # python path and executable
import tempfile  # temporary upload folders
from pathlib import Path  # portable paths

ROOT = Path(__file__).resolve().parent  # the module8 folder
PROJECT = ROOT / "project" / "solution"  # the finished project
STARTER = ROOT / "project" / "starter"  # the version students complete
if str(PROJECT) not in sys.path:  # make "import aiapi" work in every notebook
    sys.path.insert(0, str(PROJECT))

READER = {"X-API-Key": "demo-key-123"}  # demo reader key (demo data only)
EDITOR = {"X-API-Key": "demo-key-456"}  # demo editor key
ADMIN = {"X-API-Key": "demo-key-789"}  # demo admin key


def make_app(**extra):
    """Build a fresh app: in-memory database, temporary uploads, no artificial delays."""
    from aiapi import Settings  # imported here so the path is set first
    from aiapi import create_app

    uploads = Path(tempfile.mkdtemp(prefix="uploads_"))  # a new empty folder
    values = dict(database_url="sqlite://", upload_dir=uploads, report_delay_seconds=0.0,
                  provider_timeout_seconds=0.3, provider_retries=2)  # test-friendly defaults
    values.update(extra)  # let the notebook override anything
    return create_app(Settings(**values))


def make_client(**extra):
    """Build an app AND run its start-up code (creates the tables). Returns a ready TestClient."""
    from fastapi.testclient import TestClient  # imported here to keep the top of the file light

    client = TestClient(make_app(**extra))  # pretend browser for the new app
    client.__enter__()  # run the lifespan (start-up) now; the notebook keeps the client open
    return client


def show(response, limit=400):
    """Print a response in a compact, readable way."""
    try:
        body = response.json()  # JSON body if there is one
    except Exception:
        body = response.text  # otherwise plain text
    print(response.status_code, str(body)[:limit])  # status code first


def run(args, cwd=None, tail=25):
    """Run a command, print the last lines of its output and return the exit code."""
    done = subprocess.run(args, cwd=cwd or PROJECT, capture_output=True, text=True,
                          env={**os.environ, "NO_COLOR": "1", "PY_COLORS": "0"})  # wait for it to finish
    lines = (done.stdout + done.stderr).strip().splitlines()  # everything it printed
    print("\n".join(lines[-tail:]))  # only the end (the summary)
    return done.returncode
