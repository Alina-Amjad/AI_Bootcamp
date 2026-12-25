# Observable AI Service: STARTER (Module 9 project)

Your job: finish the service so it is **observable, evaluated and release-ready**.

## Setup
```text
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest                                        # many tests fail until you finish the TODOs
```

## TODO blocks (search for `TODO (student)`)
| # | Where | What |
|---|---|---|
| 1 | `aisvc/telemetry.py` `percentile` | nearest-rank percentile (p50 and p95 of latency) |
| 2 | `aisvc/telemetry.py` middleware | one structured log line per request, with versions |
| 3 | `aisvc/evaluation.py` `gate_check` | compare metrics with thresholds (higher or lower is better) |
| 4 | `aisvc/drift.py` `psi` | population stability index |
| 5 | `.github/workflows/ci.yml` | evaluation gate, report upload, vulnerability check, in the right order |
| 6 | `RELEASE.md`, `MODEL_CARD.md` | complete the templates for your service |

## Done means
* `python -m pytest` is all green (17 tests) and you added **at least 3 tests of your own**.
* `python evaluate.py` passes with prompt v1 and **fails** with `--prompt-version v2`. Show both in the demo.
* Run the service, call it, and show a JSON log line with `request_id`, `latency_ms`, `model_version`, `prompt_version` and tokens/cost.
* You can diagnose `logs/sample_failure.jsonl`: when did it start, what changed, which alert would have caught it, what is the mitigation?
* Optional stretch: log runs to MLflow, build the Docker image, add a retrieval metric.
