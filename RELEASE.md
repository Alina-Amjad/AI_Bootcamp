# Release and rollback checklist

## Before the release
- [x] All tests pass (python -m pytest)
- [x] Evaluation gate passes (python evaluate.py)
- [x] Model and prompt versions are recorded in MLflow (python track.py)
- [x] CHANGELOG.md and MODEL_CARD.md are up to date
- [x] Smoke test passes (python smoke_test.py)
- [x] No API keys or secrets in the repository

## Release
1. Create a version with a semantic version tag, for example git tag v1.2.0. A Docker image would use the same tag (Docker is optional and was not built locally).
2. Test locally first: start uvicorn aisvc.main:app, then run python smoke_test.py in a second terminal.

## Roll back when
- Error rate is above 5% for 5 minutes.
- P95 latency is above 200 ms for 5 minutes, or the evaluation gate fails.

## Rollback steps
1. Set SERVICE_PROMPT_VERSION=v1 (last known good) and restart the service.
2. Check /health and /v1/version, ask one known question, and run python evaluate.py.