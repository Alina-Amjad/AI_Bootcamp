"""The evaluation pipeline: load a fixed test set, run the service, score it, apply a release gate."""
import json  # read cases and thresholds
import time  # measure latency
from pathlib import Path  # portable paths

from pydantic import BaseModel, ValidationError  # validate the test set

from .config import ROOT, Settings  # settings
from .main import create_app  # the app under test
from .retrieval import words  # word sets for groundedness
from fastapi.testclient import TestClient  # call the app in-process

CASES = ROOT / "eval" / "golden_cases.jsonl"  # the fixed test set
THRESHOLDS = ROOT / "eval" / "thresholds.json"  # the pass/fail rules
HIGHER_IS_BETTER = {"correctness", "groundedness", "refusal_accuracy", "retrieval_hit_at_k", "schema_valid"}  # others are "lower is better"


class GoldenCase(BaseModel):
    """One test case. Validation catches broken test data before it reaches a metric."""

    id: str  # unique id
    question: str  # what we ask
    expect_keywords: list[str] = []  # words the answer must contain
    expect_source: str = ""  # the document that should be retrieved
    should_refuse: bool = False  # True when the right behaviour is to refuse
    category: str = ""  # a group name for reports


def load_cases(path: Path = CASES) -> list[GoldenCase]:
    """Read and validate the golden set. Raises ValueError listing every bad line."""
    cases = []
    problems = []
    seen = set()  # detect duplicate IDs
    for n, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), start=1):  # each line
        if not line.strip():  # skip blank lines
            continue
        try:
            case = GoldenCase(**json.loads(line))  # parse + validate
        except (ValidationError, json.JSONDecodeError) as exc:  # broken line
            problems.append(f"line {n}: {str(exc).splitlines()[0]}")  # remember why
            continue
        if case.id in seen:  # duplicate ids make reports ambiguous
            problems.append(f"line {n}: duplicate id {case.id}")
        seen.add(case.id)
        cases.append(case)
    if problems:  # fail loudly
        raise ValueError("Invalid golden set: " + "; ".join(problems))
    return cases  # the clean test set


def grounded_ratio(answer: str, passages_text: str) -> float:
    """Share of sentences with at least 80% of their content words in the source."""
    if answer.startswith("According to ") and ": " in answer:  # the answer template names its source first
        answer = answer.split(": ", 1)[1]  # score only the claim, not the label
    sentences = [s for s in answer.split(".") if s.strip()]  # rough sentence split
    if not sentences:  # empty answer
        return 0.0
    source_words = words(passages_text)  # vocabulary of the documents
    ok = 0  # supported sentences
    for s in sentences:  # check each sentence
        sw = words(s)  # its content words
        if sw and len(sw & source_words) / len(sw) >= 0.8:  # at least 80% of its words come from the documents
            ok += 1  # supported
    return ok / len(sentences)  # the ratio


def run_eval(settings: Settings | None = None, cases: list[GoldenCase] | None = None) -> dict:
    """Run every case through the real API and return a report with metrics and per-case details."""
    settings = settings or Settings(log_to_stdout=False)  # quiet by default
    settings.log_to_stdout = False  # evaluation should not flood the console
    cases = cases or load_cases()  # the fixed test set
    client = TestClient(create_app(settings))  # the app, called in-process
    corpus = " ".join(p.text for p in client.app.state.service.passages)  # all document text
    rows, latencies = [], []  # per-case results and timings
    for c in cases:  # one request per case
        t0 = time.perf_counter()  # start the clock
        r = client.post("/v1/ask", json={"question": c.question})  # call the API
        latencies.append((time.perf_counter() - t0) * 1000)  # milliseconds
        body = r.json() if r.status_code == 200 else {}  # the answer (empty on errors)
        answer = body.get("answer", "")  # the text
        schema_ok = r.status_code == 200 and {"answer", "sources", "refused"} <= set(body)  # right shape?
        refused = bool(body.get("refused"))  # did the service refuse?
        # Expected refusals and expected answers are scored differently.
        if c.should_refuse:
            correct = refused
        else:
            keywords_found = all(k.lower() in answer.lower() for k in c.expect_keywords)
            correct = not refused and keywords_found
        grounded = 1.0 if refused else grounded_ratio(answer, corpus)  # a refusal makes no claims
        hit = (c.expect_source in body.get("sources", [])) if c.expect_source else None  # retrieval check
        rows.append({
            "id": c.id,
            "category": c.category,
            "correct": correct,
            "grounded": round(grounded, 2),
            "refusal_ok": refused == c.should_refuse,
            "retrieval_hit": hit,
            "schema_ok": schema_ok,
            "answer": answer,
        })
    hits = [r["retrieval_hit"] for r in rows if r["retrieval_hit"] is not None]  # only cases that have an expected source
    # Reuse the same averaging rule for the four per-case metrics.
    def average(key):
        return round(sum(row[key] for row in rows) / len(rows), 3)

    metrics = {
        "correctness": average("correct"),
        "groundedness": average("grounded"),
        "refusal_accuracy": average("refusal_ok"),
        "retrieval_hit_at_k": round(sum(hits) / len(hits), 3) if hits else 1.0,
        "schema_valid": average("schema_ok"),
        "latency_p95_ms": round(sorted(latencies)[max(0, int(len(latencies) * 0.95) - 1)], 2),
    }
    return {"model_version": settings.model_version, "prompt_version": settings.prompt_version,
            "cases": len(rows), "metrics": metrics, "rows": rows}


def gate_check(metrics: dict, thresholds: dict) -> dict:
    """Compare metrics with thresholds. Returns {"passed": bool, "failures": [text, ...]}."""
    failures = []  # every missed threshold
    for name, limit in thresholds.items():
        value=metrics[name]
        if name in HIGHER_IS_BETTER:
            if value <limit:
                failures.append(f"{name}: {value}<{limit}>")
        else:
            if value > limit:
                failures.append(f"{name}: {value}>{limit}>")
    return {"passed": not failures, "failures": failures}  # the gate decision


def load_thresholds(path: Path = THRESHOLDS) -> dict:
    """Read the pass/fail rules."""
    return json.loads(Path(path).read_text(encoding="utf-8"))  # a plain dict
