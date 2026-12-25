"""Smoke test: is a RUNNING service alive and correct?  python smoke_test.py http://127.0.0.1:8000
Exit code 0 = healthy. Use it after every deployment (staging first)."""
import json  # parse responses
import sys  # arguments and exit code
import urllib.request  # no extra libraries needed

base = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")  # service address


def call(path, body=None):
    """GET, or POST when a body is given. Returns (status, json)."""
    data = json.dumps(body).encode() if body is not None else None  # encode the body
    req = urllib.request.Request(base + path, data=data, headers={"Content-Type": "application/json"})  # build the request
    with urllib.request.urlopen(req, timeout=10) as r:  # send it
        return r.status, json.loads(r.read())  # status and body


checks = []  # (name, ok)
status, body = call("/health")  # liveness
checks.append(("health", status == 200 and body["status"] == "ok"))
status, body = call("/v1/ask", {"question": "How many days of annual leave do I get?"})  # a real question
checks.append(("grounded answer", status == 200 and "24 days" in body["answer"]))
status, body = call("/v1/ask", {"question": "What is the capital of France?"})  # must refuse
checks.append(("refuses out-of-scope", status == 200 and body["refused"]))
status, body = call("/v1/version")  # which release is running?
checks.append(("version visible", "model_version" in body))
for name, ok in checks:  # print the report
    print(("PASS " if ok else "FAIL ") + name)
sys.exit(0 if all(ok for _, ok in checks) else 1)
