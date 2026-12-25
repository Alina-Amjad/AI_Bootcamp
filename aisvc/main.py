"""The FastAPI app: /v1/ask, /health, /v1/version and /v1/metrics, with telemetry on every request."""
from fastapi import FastAPI, Request  # web framework
from fastapi.responses import JSONResponse  # error responses
from pydantic import BaseModel, Field  # input checking

from .config import Settings  # configuration
from .provider import ProviderError  # provider failures
from .service import AnswerService  # the AI feature
from .telemetry import Metrics, install_middleware, question_hash, setup_logging  # observability

STATUS_FOR = {"PROVIDER_TIMEOUT": 504, "PROVIDER_ERROR": 502}  # provider failure -> HTTP status


class AskIn(BaseModel):
    """The request body."""

    question: str = Field(min_length=3, max_length=500)  # 3 to 500 characters


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the application (a function, so tests can create fresh copies)."""
    settings = settings or Settings.from_env()  # default: read the environment
    setup_logging(settings.log_to_stdout)  # JSON logs on or off
    app = FastAPI(title="Observable AI Service", version=settings.model_version)  # the app
    app.state.settings = settings  # share the settings
    app.state.metrics = Metrics()  # counters and latencies
    app.state.service = AnswerService(settings)  # the AI feature
    install_middleware(app, settings)  # request id + timing + logs

    @app.exception_handler(ProviderError)
    async def provider_error(request: Request, exc: ProviderError):
        """Turn a provider failure into a clean error body (no stack trace for the client)."""
        request.state.telemetry["error_code"] = exc.code  # recorded in the log line
        body = {"error": {
            "code": exc.code,
            "message": exc.message,
            "request_id": request.state.request_id,
        }}
        return JSONResponse(status_code=STATUS_FOR.get(exc.code, 502), content=body)  # 504 or 502

    @app.get("/health")
    def health():
        """Is the process alive?"""
        return {"status": "ok"}  # simple answer

    @app.get("/v1/version")
    def version():
        """Which versions are running? (also in every log line)"""
        return {"model_version": settings.model_version, "prompt_version": settings.prompt_version}  # release info

    @app.get("/v1/metrics")
    def metrics():
        """A JSON snapshot of the service metrics."""
        return app.state.metrics.snapshot()  # counters, latency, tokens, cost

    @app.post("/v1/ask")
    def ask(body: AskIn, request: Request):
        """Answer a question from the documents."""
        result = app.state.service.answer(body.question)  # may raise ProviderError
        # Log usage, not the raw question or answer.
        request.state.telemetry.update(
            prompt_tokens=result["prompt_tokens"],
            completion_tokens=result["completion_tokens"],
            cost_usd=result["cost_usd"],
            question_hash=question_hash(body.question),
            refused=result["refused"],
            sources=len(result["sources"]),
        )
        return {
            "answer": result["answer"],
            "sources": result["sources"],
            "refused": result["refused"],
            "model_version": settings.model_version,
            "prompt_version": settings.prompt_version,
            "request_id": request.state.request_id,
        }

    return app


app = create_app()  # a ready app for "uvicorn aisvc.main:app"
