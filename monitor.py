import json
import logging
from pathlib import Path

from fastapi.testclient import TestClient

from aisvc.config import Settings
from aisvc.drift import drift_label, psi
from aisvc.evaluation import load_cases
from aisvc.main import create_app
from aisvc.telemetry import JsonFormatter, percentile

LOG = Path("logs/monitor_run.jsonl")
LOG.parent.mkdir(exist_ok=True)
LOG.write_text("")


def send(questions, **settings):
    """Send questions to a fresh app and save its log lines."""
    client = TestClient(create_app(Settings(log_to_stdout=False, **settings)))
    handler = logging.FileHandler(LOG)
    handler.setFormatter(JsonFormatter())
    logger = logging.getLogger("aisvc")
    logger.addHandler(handler)
    for question in questions:
        client.post("/v1/ask", json={"question": question})
    logger.removeHandler(handler)
    handler.close()


normal = [case.question for case in load_cases()]
send(normal + normal[:10])  # 30 healthy requests
send(normal[:10], simulate_failure="error", provider_delay_ms=300)  # simulated incident

logs = [json.loads(line) for line in LOG.read_text().splitlines()]
error_rate = sum(row["status"] >= 500 for row in logs) / len(logs)
p95 = percentile([row["latency_ms"] for row in logs], 95)

# Input drift: users start sending much longer questions
reference = [len(q) for q in normal]
current = [len(q + " Please explain every rule, exception and deadline in full detail.") for q in normal]
drift = psi(reference, current)

alerts = []
if error_rate > 0.05:
    alerts.append(f"ALERT: error rate {error_rate:.2%} is above 5%")
if p95 > 200:
    alerts.append(f"ALERT: P95 latency {p95} ms is above 200 ms")
if drift >= 0.25:
    alerts.append(f"ALERT: input drift PSI {drift} ({drift_label(drift)})")

report = {"requests": len(logs), "error_rate": error_rate, "latency_p95_ms": p95,
          "drift_psi": drift, "alerts": alerts}
Path("reports").mkdir(exist_ok=True)
Path("reports/monitoring_report.json").write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))