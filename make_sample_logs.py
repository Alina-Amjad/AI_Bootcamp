"""Create logs/sample_failure.jsonl: 20 minutes of traffic with a bad release at minute 12 (deterministic)."""
import hashlib  # stable fingerprints
import json  # write JSON lines
import random  # fake traffic
from pathlib import Path  # portable paths

random.seed(7)  # the same file every time
Q = ["How many days of annual leave do I get?", "What are the core hours?", "Who do I call about VPN problems?",
     "How much are meals reimbursed?", "How long is the probation period?"]  # sample questions
lines = []  # all log lines
for minute in range(20):  # twenty minutes
    bad = minute >= 12  # the bad release starts here
    for i in range(20):  # twenty requests per minute
        rid = f"{minute:02d}{i:02d}{random.randrange(16**4):04x}"  # request id
        timeout = bad and random.random() < 0.35  # many timeouts after the release
        latency = round(random.gauss(1800 if bad else 350, 300 if bad else 60), 1)  # slower after the release
        row = {"ts": f"2026-12-13T09:{minute:02d}:{i * 3:02d}", "level": "ERROR" if timeout else "INFO", "event": "request",
               "request_id": rid, "method": "POST", "path": "/v1/ask", "status": 504 if timeout else 200,
               "latency_ms": max(latency, 20.0), "model_version": "mock-2025-02" if bad else "mock-2025-01", "prompt_version": "v1",
               "prompt_tokens": random.randint(50, 70) * (2 if bad else 1), "completion_tokens": random.randint(12, 20) * (3 if bad else 1),
               "question_hash": hashlib.sha256(random.choice(Q).encode()).hexdigest()[:12]}  # one line per request
        if timeout:  # failed requests carry an error code
            row["error_code"] = "PROVIDER_TIMEOUT"
        lines.append(row)
out = Path(__file__).parent / "logs" / "sample_failure.jsonl"  # where to write
out.parent.mkdir(exist_ok=True)  # make sure the folder exists
out.write_text("\n".join(json.dumps(r) for r in lines), encoding="utf-8")  # save
print("wrote", out, len(lines), "lines")  # confirmation
