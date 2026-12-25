"""Telemetry: structured JSON logs, request ids, and a small in-memory metrics registry."""
import hashlib  # hash questions so we never log private text
import json  # JSON log lines
import logging  # standard logging
import sys  # print to the console
import time  # measure latency
import uuid  # request ids
from collections import Counter  # count statuses
import math
logger = logging.getLogger("aisvc")  # the service logger


class JsonFormatter(logging.Formatter):
    """Turn a log record into one JSON line."""

    def format(self, record):
        payload = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(record.created)), "level": record.levelname}  # time and level
        payload.update(getattr(record, "fields", {}))  # our extra fields (request_id, latency_ms, ...)
        return json.dumps(payload, separators=(",", ":"))  # compact JSON


def setup_logging(enabled: bool = True) -> None:
    """Send JSON lines to stdout (or silence the logger)."""
    logger.handlers.clear()  # avoid duplicate handlers when apps are created many times
    logger.propagate = False  # do not also print through the root logger
    if enabled:  # normal mode
        handler = logging.StreamHandler(sys.stdout)  # print to the console
        handler.setFormatter(JsonFormatter())  # one JSON line per event
        logger.addHandler(handler)  # attach it
    else:  # quiet mode (tests)
        logger.addHandler(logging.NullHandler())  # throw logs away
    logger.setLevel(logging.INFO)  # INFO and above


def log_event(level: int = logging.INFO, **fields) -> None:
    """Write one structured log line."""
    logger.log(level, fields.get("event", "event"), extra={"fields": fields})  # fields travel with the record


def question_hash(text: str) -> str:
    """A short fingerprint of the question: lets you count repeats without storing the text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]  # first 12 hex characters


def new_request_id() -> str:
    """A short unique id that ties the response, the log line and the metrics together."""
    return uuid.uuid4().hex[:12]  # 12 hex characters


def percentile(values: list[float], pct: float) -> float:
    """The pct-th percentile (0 to 100) of a list, using the nearest-rank method."""
    if not values:
        return 0.0
    sorted_values=sorted(values)
    rank=math.ceil(pct/100*len(sorted_values))
    return round(sorted_values[rank-1],2) if rank > 0 else 0.0



class Metrics:
    """Counts requests, errors, latency, tokens and cost since start-up."""

    def __init__(self):
        self.status = Counter()  # status code -> how many
        self.latencies: list[float] = []  # milliseconds per request
        self.prompt_tokens = 0  # total prompt tokens
        self.completion_tokens = 0  # total completion tokens
        self.cost_usd = 0.0  # total cost

    def record(self, status: int, latency_ms: float, prompt_tokens: int = 0, completion_tokens: int = 0, cost_usd: float = 0.0):
        """Add one finished request."""
        self.status[status] += 1  # count the status
        self.latencies.append(latency_ms)  # keep the latency
        self.prompt_tokens += prompt_tokens  # add tokens
        self.completion_tokens += completion_tokens
        self.cost_usd += cost_usd  # add cost

    def snapshot(self) -> dict:
        """A summary suitable for a dashboard or an alert rule."""
        total = sum(self.status.values())  # all requests
        errors = sum(n for code, n in self.status.items() if code >= 500)  # server errors only
        return {
            "requests": total,
            "error_rate": round(errors / total, 4) if total else 0.0,
            "latency_p50_ms": percentile(self.latencies, 50),
            "latency_p95_ms": percentile(self.latencies, 95),
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "cost_usd": round(self.cost_usd, 6),
            "status_counts": dict(self.status),
        }


def install_middleware(app, settings) -> None:
    """Add the request middleware: request id, timing, one structured log line per request."""

    @app.middleware("http")
    async def telemetry_middleware(request, call_next):
        rid = new_request_id()  # id for this request
        request.state.request_id = rid  # handlers can read it
        request.state.telemetry = {}  # handlers put tokens, cost, hashes here
        start = time.perf_counter()  # start the clock
        response = await call_next(request)  # run the real handler
        latency_ms = round((time.perf_counter() - start) * 1000, 2)  # elapsed milliseconds
        t = request.state.telemetry  # what the handler reported
        response.headers["X-Request-ID"] = rid  # the client can quote this id
        # Add the status, elapsed time and usage to the metrics registry.
        request.app.state.metrics.record(
            response.status_code,
            latency_ms,
            t.get("prompt_tokens", 0),
            t.get("completion_tokens", 0),
            t.get("cost_usd", 0.0),
        )
        level=logging.ERROR if response.status_code>=500 else logging.INFO
        log_event(
            level,
            event="request",
            request_id=rid,
            method=request.method,
            path=request.url.path,
            status=response.status_code,
            latency_ms=latency_ms,
            model_version=settings.model_version,
            prompt_version=settings.prompt_version,
            **t,
        )
        return response