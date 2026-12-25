# Observable AI Service (Module 9: MLOps & LLMOps)

A FastAPI service that answers questions from company policy documents, with evaluation,
a release gate, monitoring, drift detection and rollback. Built from the module 8 project. The model is a local mock, so no API keys are needed.

## Setup
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Run
| Command | What it does |
|---|---|
| uvicorn aisvc.main:app | starts the API|
| python -m pytest | runs the tests |
| python evaluate.py | gate for v1 (passes) |
| python evaluate.py --prompt-version v2 | gate for v2 (blocked) |
| python track.py | logs both versions to MLflow|
| mlflow ui --backend-store-uri sqlite:///mlflow.db | opens MLflow |
| python monitor.py | 40 requests, alerts and drift |
| python rollback.py | failed gate, rollback and recovery checks |

## Versions
- v1 (baseline, released): answers only from the documents.
- v2 (candidate, blocked): adds a line that is not in the documents.

## Evidence
- reports/: evaluation, MLflow, monitoring and rollback reports
- logs/monitor_run.jsonl: request IDs, versions, status and latency
- evidence/screenshots/: screenshots
- RELEASE.md, MODEL_CARD.md, CHANGELOG.md: release documents

## Limitations
The model is a mock model.