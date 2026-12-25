"""Command line gate:  python evaluate.py [--prompt-version v2] [--out reports/eval_report.json]
Exit code 0 = gate passed, 1 = gate failed (so CI can block the release)."""
import argparse  # command-line options
import json  # write the report
import sys  # exit code
from pathlib import Path  # portable paths

from aisvc.config import Settings  # settings
from aisvc.evaluation import gate_check, load_thresholds, run_eval  # the pipeline


def main() -> int:
    """Run the evaluation and apply the gate."""
    ap = argparse.ArgumentParser()  # parse options
    ap.add_argument("--prompt-version", default="v1")  # which prompt to test
    ap.add_argument("--model-version", default="mock-2025-01")  # which model label to record
    ap.add_argument("--out", default="reports/eval_report.json")  # where to save the report
    args = ap.parse_args()  # read the options
    report = run_eval(Settings(prompt_version=args.prompt_version, model_version=args.model_version))  # score everything
    gate = gate_check(report["metrics"], load_thresholds())  # apply the thresholds
    report["gate"] = gate  # store the decision with the report
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)  # make sure the folder exists
    Path(args.out).write_text(json.dumps(report, indent=2), encoding="utf-8")  # save the evidence
    print("metrics:", json.dumps(report["metrics"]))  # show the numbers
    print("GATE:", "PASSED" if gate["passed"] else "FAILED " + "; ".join(gate["failures"]))  # show the decision
    return 0 if gate["passed"] else 1  # CI reads this


if __name__ == "__main__":  # run when started from the terminal
    sys.exit(main())
