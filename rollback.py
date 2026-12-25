import os
from pathlib import Path

from fastapi.testclient import TestClient

from aisvc.config import Settings
from aisvc.evaluation import gate_check, load_thresholds, run_eval
from aisvc.main import create_app

lines = []


def note(text):
    print(text)
    lines.append(text)


def gate(prompt):
    report = run_eval(Settings(prompt_version=prompt, log_to_stdout=False))
    return gate_check(report["metrics"], load_thresholds())


def deploy(prompt):
    os.environ["SERVICE_PROMPT_VERSION"] = prompt
    settings = Settings.from_env()
    settings.log_to_stdout = False
    return TestClient(create_app(settings))


def ask(app):
    return app.post("/v1/ask", json={"question": "How many days of annual leave do I get?"}).json()


note("1. Known good release: prompt v1")
result = gate("v2")
note(f"2. Candidate v2 gate passed: {result['passed']} {result['failures']}")
note(f"3. SIMULATED bad deploy of v2: {ask(deploy('v2'))['answer']}")
app = deploy("v1")
note("4. Rolled back to v1")
note(f"5. Health check: {app.get('/health').json()}")
note(f"6. Answer after rollback: {ask(app)['answer']}")
note(f"7. Gate passes again: {gate('v1')['passed']}")

Path("reports/rollback_log.txt").write_text("\n".join(lines))