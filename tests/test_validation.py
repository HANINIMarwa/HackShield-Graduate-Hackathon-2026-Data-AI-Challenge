"""Tests for the claim validation step (src/vericlaim/validation.py) and the D36 evidence contract."""
import copy
import json
from pathlib import Path

import jsonschema

from vericlaim.models import ErrorState, EvidenceStore, Policy
from vericlaim.validation import validate_claim

ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC = ROOT / "data" / "synthetic-dataset"
SCHEMA = json.loads((ROOT / "contracts" / "evidence-store.schema.json").read_text(encoding="utf-8"))
RAW = json.loads((SYNTHETIC / "claims.json").read_text(encoding="utf-8"))
POLICIES = [Policy.model_validate(p) for p in json.loads((SYNTHETIC / "policies.json").read_text(encoding="utf-8"))]


def _validate(raw):
    return validate_claim(raw, POLICIES, SYNTHETIC)


def _states(result):
    return [e.state for e in result.errors]


def _ids(result):
    return [e.evidence_id for e in result.evidences]


def test_syn_001_is_valid():
    result = _validate(RAW[0])
    assert result.errors == [] and result.evidences == []
    assert result.claim.claim_id == "CLM-SYN-001"
    assert result.policy.policy_id == "POL-SYN-AUTO-001"
    assert result.estimate_path == SYNTHETIC / "../sample-claim/repair-estimate.txt"


def test_syn_002_missing_estimate_flags_human_review():
    result = _validate(RAW[1])  # only a photo is attached
    assert _states(result) == [ErrorState.NEEDS_HUMAN_REVIEW]
    assert _ids(result) == ["ev-validation-missing-estimate"]
    assert result.estimate_path is None
    assert result.claim is not None and result.policy is not None  # the rest of the claim is still usable


def test_unknown_policy_is_invalid_input():
    raw = {**RAW[0], "policy_id": "POL-DOES-NOT-EXIST"}
    result = _validate(raw)
    assert _states(result) == [ErrorState.INVALID_INPUT]
    assert _ids(result) == ["ev-validation-unknown-policy"]
    assert result.policy is None and "POL-DOES-NOT-EXIST" in result.errors[0].detail


def test_non_auto_domain_is_invalid_input():
    result = _validate({**RAW[0], "domain": "home"})
    assert _states(result) == [ErrorState.INVALID_INPUT]
    assert _ids(result) == ["ev-validation-non-auto-domain"]
    assert "home" in result.errors[0].detail


def test_missing_domain_is_treated_as_auto():
    assert "domain" not in RAW[0]  # D22: the synthetic claims have no domain field
    assert _validate(RAW[0]).errors == []
    assert _validate({**RAW[0], "domain": "auto"}).errors == []
    assert _validate({**RAW[0], "domain": "AUTO"}).errors == []


def test_unsupported_file_type_is_invalid_input():
    raw = copy.deepcopy(RAW[0])
    raw["attachments"] += ["malware.exe", "notes.docx"]
    result = _validate(raw)
    assert _states(result) == [ErrorState.INVALID_INPUT]
    assert _ids(result) == ["ev-validation-unsupported-file"]
    assert "malware.exe" in result.errors[0].detail and "notes.docx" in result.errors[0].detail
    assert result.estimate_path is not None  # the supported estimate is still found


def test_malformed_claim_is_invalid_input_and_never_raises():
    raw = copy.deepcopy(RAW[0])
    del raw["incident"]["date"]
    result = _validate(raw)
    assert _states(result) == [ErrorState.INVALID_INPUT]
    assert _ids(result) == ["ev-validation-invalid-claim"]
    assert result.claim is None and result.claim_id == "CLM-SYN-001"
    assert "incident.date" in result.errors[0].detail


def test_input_that_is_not_a_dict_is_invalid_input():
    for raw in (None, [], "claim", 42):
        result = _validate(raw)
        assert _states(result) == [ErrorState.INVALID_INPUT] and result.claim is None
        assert result.claim_id == "UNKNOWN"


def test_invalid_claim_detail_does_not_echo_the_values():
    raw = {**RAW[0], "estimated_amount_eur": "my secret value"}
    detail = _validate(raw).errors[0].detail
    assert "estimated_amount_eur" in detail and "my secret value" not in detail


def test_several_problems_are_all_reported():
    raw = {**RAW[1], "policy_id": "NOPE", "domain": "home"}
    assert set(_ids(_validate(raw))) == {
        "ev-validation-non-auto-domain", "ev-validation-unknown-policy", "ev-validation-missing-estimate"}


def test_validation_evidences_follow_the_d36_contract():
    raw = {**RAW[1], "policy_id": "NOPE", "domain": "home"}
    result = _validate(raw)
    for ev in result.evidences:
        assert ev.evidence_id.startswith("ev-validation-")
        assert ev.source_type == "form" and ev.confidence == 1.0
        assert ev.attributes["state"] in {s.value for s in ErrorState}
        assert ev.attributes["detail"]
    assert [e.attributes["state"] for e in result.evidences] == [e.state.value for e in result.errors]
    jsonschema.validate(EvidenceStore(claim_id=result.claim_id, evidences=result.evidences).to_json_dict(), SCHEMA)


def test_sample_claim_is_the_degraded_case():
    # data/sample-claim/claim.json uses policy POL-SYN-001, which is not in policies.json
    raw = json.loads((ROOT / "data" / "sample-claim" / "claim.json").read_text(encoding="utf-8"))
    result = validate_claim(raw, POLICIES, ROOT / "data" / "sample-claim")
    assert _ids(result) == ["ev-validation-unknown-policy"]
    assert result.estimate_path == ROOT / "data" / "sample-claim" / "repair-estimate.txt"


def test_attachment_paths_cannot_leave_the_data_folder():
    for bad in ("/etc/hostname.txt", "../../../../../../etc/hostname.txt"):
        raw = copy.deepcopy(RAW[0])
        raw["attachments"] = [bad]
        result = _validate(raw)
        assert ErrorState.INVALID_INPUT in _states(result) and "ev-validation-unsafe-attachment-path" in _ids(result)
        assert result.estimate_path is None


def test_sibling_sample_folder_is_still_allowed():
    assert "ev-validation-unsafe-attachment-path" not in _ids(_validate(RAW[0]))
