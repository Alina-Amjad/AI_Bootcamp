import hashlib
import subprocess

import mlflow

from aisvc.config import ROOT, Settings
from aisvc.evaluation import CASES, gate_check, load_thresholds, run_eval

mlflow.set_tracking_uri("sqlite:///mlflow.db")
mlflow.set_experiment("ai-service")

code_version = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
data_version = hashlib.sha256(CASES.read_bytes()).hexdigest()[:12]

for prompt in ["v1", "v2"]:
    report = run_eval(Settings(prompt_version=prompt, log_to_stdout=False))
    result = gate_check(report["metrics"], load_thresholds())

    with mlflow.start_run(run_name=prompt):
        mlflow.log_params({
            "model_version": report["model_version"],
            "prompt_version": prompt,
            "code_version": code_version,
            "data_version": data_version,
        })
        mlflow.log_metrics(report['metrics'])
        mlflow.set_tag("gate", "passed" if result['passed'] else "blocked")
        mlflow.log_dict(report, "report.json")
    print(prompt, report["metrics"], result)