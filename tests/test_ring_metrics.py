"""scripts/evaluate_rings.py (D44): ring precision and recall on the dev history, clearly labelled as not independent."""
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def metrics(tmp_path_factory):
    out = tmp_path_factory.mktemp("rings")
    _module("generate_history").write_all(out / "history", out / "demo")
    return _module("evaluate_rings").evaluate(out / "history", out / "history" / "ring_labels.json")


def test_every_planted_ring_claim_is_found(metrics):
    claim = metrics["claim_level"]
    assert (claim["tp"], claim["fn"]) == (10, 0) and claim["recall"] == 1.0
    assert metrics["ring_level"] == {"rings": 3, "fully_found": 3, "recall": 1.0}


def test_only_the_hard_decoy_household_is_flagged(metrics):
    claim = metrics["claim_level"]
    assert claim["fp"] == 3 and claim["precision"] == round(10 / 13, 4)
    flagged = {name: d["flagged"] for name, d in metrics["decoys"].items()}
    assert flagged == {"couple": 0, "busy_garage": 0, "single_pairs": 0, "single_trio": 0, "household": 3}
    assert metrics["decoys"]["household"]["hard"] is True and metrics["decoys"]["busy_garage"]["n"] == 15


def test_the_numbers_are_labelled_as_dev_and_not_independent(metrics):
    assert "dev" in metrics["set"] and "not independent" in metrics["set"]
    assert metrics["rule"]["min_claims"] == 3 and metrics["rule"]["min_shared_types"] == 2
    assert metrics["history_claims"] == 200


def test_script_writes_ring_metrics_json_without_any_identifier(tmp_path):
    module = _module("evaluate_rings")
    _module("generate_history").write_all(tmp_path / "history", tmp_path / "demo")
    out = tmp_path / "ring_metrics.json"
    assert module.main(["--history", str(tmp_path / "history"), "--out", str(out)]) == 0
    text = out.read_text(encoding="utf-8")
    assert json.loads(text)["claim_level"]["tp"] == 10 and "pid:" not in text


def test_the_committed_report_matches_the_committed_history():
    committed = json.loads((ROOT / "reports" / "ring_metrics.json").read_text(encoding="utf-8"))
    fresh = _module("evaluate_rings").evaluate(ROOT / "data" / "history", ROOT / "data" / "history" / "ring_labels.json")
    assert {k: v for k, v in committed.items() if k != "generated_at"} == {k: v for k, v in fresh.items() if k != "generated_at"}
