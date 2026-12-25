"""The evaluation pipeline and the release gate: a gate that can fail."""
import json  # write a broken test set

import pytest  # test framework

from aisvc.config import Settings  # settings
from aisvc.evaluation import gate_check, load_cases, load_thresholds, run_eval  # pipeline


def test_good_prompt_passes_the_gate():
    report = run_eval(Settings(prompt_version="v1"))  # evaluate prompt v1
    gate = gate_check(report["metrics"], load_thresholds())  # apply the thresholds
    assert gate["passed"], gate["failures"]  # the release is allowed


def test_chatty_prompt_fails_the_gate_on_groundedness():
    report = run_eval(Settings(prompt_version="v2"))  # evaluate prompt v2 (adds invented detail)
    gate = gate_check(report["metrics"], load_thresholds())  # apply the thresholds
    assert not gate["passed"]  # the release must be blocked
    assert any(f.startswith("groundedness") for f in gate["failures"])  # and we know why
    assert report["metrics"]["correctness"] == 1.0  # keyword checks alone would have missed it


def test_gate_check_directions():
    thresholds = {"correctness": 0.9, "latency_p95_ms": 200}  # one "higher is better", one "lower is better"
    assert gate_check({"correctness": 0.95, "latency_p95_ms": 100}, thresholds)["passed"]  # both fine
    low = gate_check({"correctness": 0.5, "latency_p95_ms": 100}, thresholds)  # quality too low
    slow = gate_check({"correctness": 0.95, "latency_p95_ms": 900}, thresholds)  # too slow
    assert not low["passed"] and not slow["passed"]  # both fail


def test_broken_golden_set_is_rejected(tmp_path):
    bad = tmp_path / "bad.jsonl"  # a test set with problems
    bad.write_text(json.dumps({"id": "X1", "question": "ok?"}) + "\n" + json.dumps({"id": "X1", "question": "dup?"}) + "\n" + "not json\n")
    with pytest.raises(ValueError) as exc:  # loading must fail loudly
        load_cases(bad)
    assert "duplicate id" in str(exc.value) and "line 3" in str(exc.value)  # and say where
