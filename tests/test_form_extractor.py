"""Tests for the claim-form + policy extractor (src/vericlaim/extractors/form.py)."""
import json
from pathlib import Path

import jsonschema

from vericlaim.extractors.form import extract_form
from vericlaim.models import Claim, ErrorState, EvidenceStore, Policy

ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC = ROOT / "data" / "synthetic-dataset"
SCHEMA = json.loads((ROOT / "contracts" / "evidence-store.schema.json").read_text(encoding="utf-8"))


def _claim(i: int) -> Claim:
    return Claim.model_validate(json.loads((SYNTHETIC / "claims.json").read_text(encoding="utf-8"))[i])


def _policy(policy_id: str) -> Policy:
    for p in json.loads((SYNTHETIC / "policies.json").read_text(encoding="utf-8")):
        if p["policy_id"] == policy_id:
            return Policy.model_validate(p)
    raise KeyError(policy_id)


def test_syn_001_form_evidences():
    claim = _claim(0)
    evidences, errors = extract_form(claim, _policy(claim.policy_id))
    ev = {e.evidence_id: e for e in evidences}
    assert errors == []
    assert ev["ev-form-incident-date"].attributes["incident_date"] == "2026-11-17"
    assert ev["ev-form-incident-type"].attributes["incident_type"] == "collision"
    assert ev["ev-form-amount"].attributes["amount_eur"] == 1850
    assert ev["ev-policy-deductible"].attributes["deductible_eur"] == 300
    assert "collision_damage" in ev["ev-policy-coverage"].attributes["coverage"]
    assert ev["ev-policy-period"].attributes == {
        "policy_id": "POL-SYN-AUTO-001", "effective_from": "2026-01-01", "effective_to": "2026-12-31"}
    assert ev["ev-form-incident-date"].source_type == "form"
    assert ev["ev-policy-coverage"].source_type == "contract"
    assert ev["ev-form-amount"].source_ref == "claims.json#/CLM-SYN-001/estimated_amount_eur"
    assert all(e.confidence == 1.0 for e in evidences)


def test_all_four_claims_give_unique_schema_valid_evidences():
    for i in range(4):
        claim = _claim(i)
        evidences, errors = extract_form(claim, _policy(claim.policy_id))
        ids = [e.evidence_id for e in evidences]
        assert len(ids) == len(set(ids)) == 7
        store = EvidenceStore(claim_id=claim.claim_id, evidences=evidences)
        jsonschema.validate(store.to_json_dict(), SCHEMA)


def test_missing_policy_gives_only_form_evidences():
    evidences, errors = extract_form(_claim(0), None)
    assert {e.evidence_id for e in evidences} == {
        "ev-form-incident-date", "ev-form-incident-type", "ev-form-amount", "ev-form-description"}
    assert errors == []  # an unknown policy is reported by validation.py, not here


def test_missing_incident_type_and_amount_are_extraction_failed():
    claim = _claim(0).model_copy(update={"estimated_amount_eur": None})
    claim.incident = claim.incident.model_copy(update={"type": None})
    evidences, errors = extract_form(claim, _policy(claim.policy_id))
    ids = {e.evidence_id for e in evidences}
    assert "ev-form-incident-type" not in ids and "ev-form-amount" not in ids
    assert [e.state for e in errors] == [ErrorState.EXTRACTION_FAILED] * 2
    assert all(e.step == "form" for e in errors)


def test_large_amounts_are_not_written_in_scientific_notation():
    claim = _claim(0).model_copy(update={"estimated_amount_eur": 1_000_000})
    policy = _policy(claim.policy_id).model_copy(update={"deductible_eur": 2_500_000})
    ev = {e.evidence_id: e for e in extract_form(claim, policy)[0]}
    assert "1000000 EUR" in ev["ev-form-amount"].claim
    assert "2500000 EUR" in ev["ev-policy-deductible"].claim
