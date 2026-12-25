"""The CI workflow must contain the stages the release process needs, in a safe order."""
from pathlib import Path  # paths

import yaml  # read the workflow file

WORKFLOW = Path(__file__).resolve().parent.parent / ".github" / "workflows" / "ci.yml"  # the file


def steps():
    data = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))  # parse the YAML
    return [s.get("name", "") for s in data["jobs"]["quality"]["steps"]]  # step names in order


def test_pipeline_has_all_stages_in_order():
    names = [n.lower() for n in steps()]  # lower-case names
    for stage in ("install", "test", "evaluation gate", "build image"):  # required stages
        assert any(stage in n for n in names), "missing stage: " + stage  # each must exist
    assert names.index(next(n for n in names if "test" in n)) < names.index(next(n for n in names if "evaluation gate" in n)) < names.index(next(n for n in names if "build image" in n))  # tests, then gate, then build


def test_workflow_never_hardcodes_secrets():
    text = WORKFLOW.read_text(encoding="utf-8").lower()  # file text
    assert "api_key=" not in text and "password" not in text.replace("secrets.", "")  # secrets come from CI settings only
