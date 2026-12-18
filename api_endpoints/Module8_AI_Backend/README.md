# Orbit Docs AI API

A production-style AI backend built with FastAPI and SQLModel. Users upload documents, ask questions and get results from the documents, and start background report jobs.

## Features
- Versioned API (/v1), with routers, a service layer, Pydantic schemas and a repository layer
- SQLModel with SQLite for storage
- API-key and JWT authentication
- Roles: reader, editor, admin
- Rate limiting that returns HTTP 429
- Document-grounded answers through a provider adapter (mock model by default)
- Provider timeout, retries and safe 502/504 errors
- Secure uploads: type and size checks, random stored file names
- Background report jobs with idempotency keys
- Standard error format with a request ID on every response

## Setup
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn aiapi.main:app --reload
```
Open http://127.0.0.1:8000/docs for Swagger UI.

## Run the tests

python -m pytest -q


## Roles and demo keys
| Role | Header | What it may do |
|---|---|---|
| Reader | X-API-Key: demo-key-123 | ask, read, view jobs |
| Editor | X-API-Key: demo-key-456 | reader + upload, start reports |
| Admin | X-API-Key: demo-key-789 | editor + delete questions, cleanup |

POST /v1/auth/token with a key returns a JWT. Send it as Authorization: Bearer <token>.

## Endpoints
| Method | Path | Purpose |
|---|---|---|
| GET | /health | Liveness check |
| GET | /ready | Readiness check (database) |
| POST | /v1/auth/token | Get a JWT |
| POST/GET | /v1/questions | Ask / list history |
| GET/DELETE | /v1/questions/{id} | Read / delete one question |
| POST | /v1/ask/stream | Streamed answer |
| POST/GET | /v1/documents | Upload / list documents |
| POST | /v1/reports | Start a report job (Idempotency-Key header supported) |
| GET | /v1/jobs/{id} | Job status |
| POST | /v1/admin/cleanup | Remove finished jobs (admin) |

## Error format
json
{"error": {"code": "BAD_API_KEY", "message": "...", "request_id": "ab12cd34"}}

## Project structure
aiapi/ (app code), tests/, data/ (sample documents), Dockerfile, smoke_test.py.