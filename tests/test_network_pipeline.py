"""The ring indicator inside the pipeline (D44): fraud weight, arbiter rule 4, privacy, robustness, the demo claim."""
import json
import re
import time
from pathlib import Path

import pytest

from vericlaim import network
from vericlaim.evidence_store import validate_schema
from vericlaim.fraud import RING_WEIGHT, score_fraud
from vericlaim.models import Evidence, ErrorState, Policy
from vericlaim.pipeline import process_claim
from vericlaim.pseudonym import pseudonymize

ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC = ROOT / "data" / "synthetic-dataset"
DEMO = ROOT / "data" / "demo-ring"
POLICIES = [Policy.model_validate(p) for p in json.loads((SYNTHETIC / "policies.json").read_text(encoding="utf-8"))]
RAW_PHONE, RAW_BANK = "+212 6 61 00 99 88", "MA64 0119 9000 1234"


def base_claim(**extra):
    claim = json.loads((SYNTHETIC / "claims.json").read_text(encoding="utf-8"))[0]  # CLM-SYN-001, covered
    return {**claim, **extra}


def history_folder(tmp_path, n=3, share=("phone", "bank_account")):
    raw = {"phone": RAW_PHONE, "bank_account": RAW_BANK, "plate": "12345-A-6"}
    claims = [{"claim_id": f"CLM-HIS-{i:04d}", "date": "2026-02-01",
               "identifiers": {**{k: pseudonymize(k, raw[k]) for k in share}, "plate": pseudonymize("plate", f"PL{i}")}}
              for i in range(1, n + 1)]
    folder = tmp_path / "history"
    folder.mkdir(exist_ok=True)
    (folder / "claims.json").write_text(json.dumps(claims), encoding="utf-8")
    return folder


def run(tmp_path, n=3, **kwargs):
    raw = base_claim(identifiers={"phone": RAW_PHONE, "bank_account": RAW_BANK})
    return process_claim(raw, POLICIES, SYNTHETIC, history_dir=history_folder(tmp_path, n), **kwargs)


def ring_evidence(**attributes):
    return Evidence(evidence_id="ev-network-ring", source_type="form", claim="ring", confidence=1.0,
                    attributes={"modality": "network", "size": 4, "claim_ids": ["A", "B", "C", "D"], **attributes})


# ---------------------------------------------------------------- fraud score


def test_ring_weight_alone_reaches_the_review_threshold_but_the_threshold_is_unchanged():
    from vericlaim.arbiter import FRAUD_REVIEW_THRESHOLD
    assert RING_WEIGHT == 0.5 and FRAUD_REVIEW_THRESHOLD == 0.5


def test_ring_evidence_adds_one_indicator_worded_as_indicator_not_proof():
    fraud = score_fraud([ring_evidence()])
    assert fraud.score == 0.5 and len(fraud.signals) == 1
    signal = fraud.signals[0]
    assert signal.startswith("Indicator:") and "ev-network-ring" in signal and "not proof" in signal
    assert "fraud" not in signal.lower().replace("fraud indicator", "")


def test_household_evidence_adds_no_score():
    household = Evidence(evidence_id="ev-network-household", source_type="form", claim="Context only", confidence=1.0,
                         attributes={"modality": "network", "claim_ids": ["A", "B"], "types": ["address", "phone"]})
    assert score_fraud([household]).score == 0.0


def test_context_evidence_adds_no_score():
    context = Evidence(evidence_id="ev-network-context", source_type="form", claim="Context only", confidence=1.0,
                       attributes={"modality": "network", "links": {"garage": 12}})
    assert score_fraud([context]).score == 0.0


# ---------------------------------------------------------------- pipeline


def test_ring_alone_sends_a_covered_claim_to_fraud_review_through_rule_4(tmp_path):
    result = run(tmp_path)
    d = result.decision
    assert (d.decision, d.route, result.rule) == ("undetermined", "fraud_review", 4)
    assert d.fraud_score == 0.5 and d.fraud_label == "high"
    assert {"C-01", "C-04", "ev-network-ring"} <= set(d.citations) and d.errors == []
    assert result.store.consistency.status == "consistent"
    assert "not proof" in d.explanation


def test_two_past_claims_make_a_ring_with_the_new_one_but_one_does_not(tmp_path):
    assert run(tmp_path, n=2).decision.route == "fraud_review"
    assert run(tmp_path, n=1).decision.route == "automatic"


def test_ring_store_validates_against_the_organizers_schema(tmp_path):
    result = run(tmp_path)
    validate_schema(result.store)  # raises when the store does not fit
    ring = next(e for e in result.store.evidences if e.evidence_id == "ev-network-ring")
    assert ring.source_type == "form" and ring.attributes["modality"] == "network"


def test_network_step_is_traced_and_timed(tmp_path):
    result = run(tmp_path)
    step = next(s for s in result.trace if s["step"] == "network")
    assert step["status"] == "ok" and "ev-network-ring" in step["output_ids"] and "network" in result.timings_ms


def test_no_identifier_value_appears_in_any_output(tmp_path):
    result = run(tmp_path)
    dumped = json.dumps(result.to_json_dict()) + repr(result) + repr(result.decision) + repr(result.store)
    for needle in (RAW_PHONE, "6 61 00 99 88", "661009988", RAW_BANK, "0119 9000", pseudonymize("phone", RAW_PHONE),
                   pseudonymize("bank_account", RAW_BANK), "pid:"):
        assert needle not in dumped, needle


def test_claim_without_identifiers_has_no_network_step_and_the_same_decision():
    result = process_claim(base_claim(), POLICIES, SYNTHETIC)
    assert all(s["step"] != "network" for s in result.trace) and "network" not in result.timings_ms
    assert (result.decision.decision, result.decision.route) == ("covered", "automatic")


def test_pipeline_still_decides_when_the_history_is_missing(tmp_path):
    raw = base_claim(identifiers={"phone": RAW_PHONE})
    result = process_claim(raw, POLICIES, SYNTHETIC, history_dir=tmp_path / "nowhere")
    assert (result.decision.decision, result.decision.route, result.decision.errors) == ("covered", "automatic", [])
    assert not any(e.evidence_id.startswith("ev-network") for e in result.store.evidences)


def test_corrupt_history_falls_back_to_human_review(tmp_path):
    folder = tmp_path / "history"
    folder.mkdir(exist_ok=True)
    (folder / "claims.json").write_text("[[[", encoding="utf-8")
    result = process_claim(base_claim(identifiers={"phone": RAW_PHONE}), POLICIES, SYNTHETIC, history_dir=folder)
    assert result.decision.route == "human_review" and result.decision.fraud_score == 0.0


def test_slow_network_step_times_out_and_the_claim_is_still_decided(tmp_path, monkeypatch):
    monkeypatch.setattr(network, "extract_network", lambda *a, **k: time.sleep(2) or ([], []))
    result = process_claim(base_claim(identifiers={"phone": RAW_PHONE}), POLICIES, SYNTHETIC,
                           history_dir=history_folder(tmp_path), step_timeout_s=0.5)
    assert any(e.state == ErrorState.AGENT_TIMEOUT and e.step == "network" for e in result.decision.errors)
    assert result.decision.route == "human_review"


def test_network_step_crash_is_recorded_not_raised(tmp_path, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("graph exploded")
    monkeypatch.setattr(network, "extract_network", boom)
    result = process_claim(base_claim(identifiers={"phone": RAW_PHONE}), POLICIES, SYNTHETIC,
                           history_dir=history_folder(tmp_path))
    assert result.decision.route == "human_review"


def test_the_arbiter_module_does_not_import_the_network_module():
    source = (ROOT / "src" / "vericlaim" / "arbiter.py").read_text(encoding="utf-8")
    assert "network" not in source and "networkx" not in source


# ---------------------------------------------------------------- the demo claim (pitch story)


@pytest.fixture(scope="module")
def demo():
    from vericlaim.cli import load_dataset
    claims, policies = load_dataset(DEMO)
    assert [c["claim_id"] for c in claims] == ["CLM-DEMO-RING"]
    return process_claim(claims[0], policies, DEMO)


def test_demo_claim_ends_in_fraud_review_citing_ring_photo_and_voice(demo):
    d = demo.decision
    assert (d.decision, d.route, demo.rule) == ("undetermined", "fraud_review", 4)
    ids = set(d.citations)
    assert "ev-network-ring" in ids
    assert any(i.startswith("ev-photo-") for i in ids)
    assert any(i.startswith("ev-audio-") for i in ids)
    assert {"C-01", "C-04"} <= ids and d.errors == []


def test_demo_claim_ring_has_the_claim_and_three_past_claims(demo):
    ring = next(e for e in demo.store.evidences if e.evidence_id == "ev-network-ring")
    assert ring.attributes["size"] == 4 and ring.attributes["claim_ids"][0] == "CLM-DEMO-RING"
    assert ring.attributes["shared_types"] == ["bank_account", "phone"]
    assert demo.decision.fraud_score >= 0.9  # ring 0.5 + photo side conflict 0.4


def test_demo_claim_has_a_photo_conflict_and_a_voice_date_conflict(demo):
    issues = " ".join(demo.store.consistency.issues)
    assert "Damage seen in the photo" in issues and "different" in issues
    assert "voice statement gives the date" in issues


def test_demo_outputs_hold_no_identifier_value(demo):
    assert not re.search(r"pid:[0-9a-f]{16}", json.dumps(demo.to_json_dict()))


def test_explanation_names_a_fraud_indicator_that_no_consistency_issue_states(tmp_path):
    d = run(tmp_path).decision
    assert "linked pairwise" in d.explanation and "ev-network-ring" in d.explanation


def test_explanation_does_not_repeat_indicators_already_stated_as_issues():
    from vericlaim.cli import load_dataset
    claims, policies = load_dataset(SYNTHETIC)
    d = process_claim(next(c for c in claims if c["claim_id"] == "CLM-SYN-003"), policies, SYNTHETIC).decision
    assert "Indicator:" not in d.explanation


def test_a_household_claim_is_decided_normally_and_shown_as_household(tmp_path):
    """Address + phone of the household decoy of the dev history: context only, the claim stays automatic."""
    labels = json.loads((ROOT / "data" / "history" / "ring_labels.json").read_text(encoding="utf-8"))
    history = {c["claim_id"]: c for c in json.loads((ROOT / "data" / "history" / "claims.json").read_text(encoding="utf-8"))}
    member = history[labels["decoys"]["household"][0]]["identifiers"]
    raw = base_claim(identifiers={"address": member["address"], "phone": member["phone"]})
    result = process_claim(raw, POLICIES, SYNTHETIC)
    assert (result.decision.decision, result.decision.route, result.decision.fraud_score) == ("covered", "automatic", 0.0)
    household = next(e for e in result.store.evidences if e.evidence_id == "ev-network-household")
    assert len(household.attributes["claim_ids"]) == 3
    assert not any(e.evidence_id == "ev-network-ring" for e in result.store.evidences)
