"""Tests for scripts/evaluate.py (D12, D37, evaluation protocol in docs/decisions.md).

Only the DEV set is run here. The held-out set (data/eval/) is never run by these tests.
"""
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location("evaluate", ROOT / "scripts" / "evaluate.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def ev():
    return _load()


@pytest.fixture(scope="module")
def dev_report(ev, tmp_path_factory):
    out = tmp_path_factory.mktemp("reports")
    ev.main(["--out", str(out), "--no-figures"])
    return json.loads((out / "metrics.json").read_text(encoding="utf-8")), out


GROUP_KEYS = {"n", "decision_accuracy", "route_accuracy", "decision_and_route_accuracy", "decision_confusion",
              "route_confusion", "human_review_rate", "expected_human_review_rate", "uncited_decision_rate",
              "invalid_citation_rate", "required_citation_recall", "clause_retrieval", "fraud", "fraud_routing",
              "conflict_detection", "eligible_amount_accuracy", "error_states", "step_failures", "latency_ms",
              "per_scenario", "claims"}


def test_metrics_keys_present(dev_report):
    report, _ = dev_report
    assert {"protocol", "hardware", "cost", "groups_run", "groups"} <= set(report)
    assert report["groups_run"] == ["dev"]
    dev = report["groups"]["dev"]
    assert GROUP_KEYS <= set(dev), GROUP_KEYS - set(dev)
    assert dev["n"] == 4
    assert {"0.3", "0.5", "0.7"} == set(dev["fraud"]["thresholds"])
    assert {"mean", "p95", "max"} <= set(dev["latency_ms"])
    assert report["cost"]["api_calls_per_claim"] == 0


def test_uncited_decision_rate_is_zero(dev_report):
    dev = dev_report[0]["groups"]["dev"]
    assert dev["uncited_decision_rate"] == 0
    assert dev["invalid_citation_rate"] == 0


def test_fraud_metrics_exclude_unknown_labels(ev):
    rows = [{"fraud_risk": "high", "fraud_score": 0.8}, {"fraud_risk": "high", "fraud_score": 0.4},
            {"fraud_risk": "low", "fraud_score": 0.6}, {"fraud_risk": "low", "fraud_score": 0.0},
            {"fraud_risk": "unknown", "fraud_score": 0.9}, {"fraud_risk": "unknown", "fraud_score": 0.0}]
    m = ev.fraud_metrics(rows, threshold=0.5)
    assert m["unknown_excluded"] == 2 and m["n_scored"] == 4
    assert (m["tp"], m["fp"], m["fn"], m["tn"]) == (1, 1, 1, 1)
    assert m["precision"] == m["recall"] == m["f1"] == 0.5
    none = ev.fraud_metrics([{"fraud_risk": "low", "fraud_score": 0.0}], threshold=0.5)
    assert none["precision"] is None and none["recall"] is None  # undefined, never reported as 0 or 1


def test_held_out_is_not_run_by_default(dev_report):
    report, _ = dev_report
    ids = [c["claim_id"] for g in report["groups"].values() for c in g["claims"]]
    assert ids and all(i.startswith("CLM-SYN-") for i in ids)


def test_groups_follow_the_protocol(ev):
    sizes = {name: len(ev.load_group(name)[0]) for name in ev.GROUPS}
    assert sizes == {"dev": 4, "held_out_hand_labelled": 16, "held_out_generated": 40, "held_out_all": 56}


def test_photo_without_visible_damage_is_not_a_side_conflict(ev, dev_report):
    no_damage = ("Damage is declared (ev-form-description) but no photo shows any (ev-photo-front-bumper); "
                 "it may be another angle, so a human should look.")
    side = ("Damage seen in the photo (ev-photo-left-side: left) is on a different lateral side than the declared "
            "description (ev-form-description: right).")
    assert not ev._is_conflict(no_damage, "ev-photo") and ev._is_conflict(side, "ev-photo")
    photo = dev_report[0]["groups"]["dev"]["conflict_detection"]["photo"]
    assert photo["false_alarms"] == 0 and photo["no_damage_shown"] == 1  # CLM-SYN-002: intact AXA front photo
