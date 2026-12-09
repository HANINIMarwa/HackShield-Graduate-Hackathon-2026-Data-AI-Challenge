"""Tests for the data contract (src/vericlaim/models.py)."""
import json
from pathlib import Path

import jsonschema
import pytest
from pydantic import ValidationError

from vericlaim.models import (
    Claim,
    Decision,
    ErrorState,
    Evidence,
    EvidenceStore,
    Policy,
)

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "data" / "sample-claim"
SYNTHETIC = ROOT / "data" / "synthetic-dataset"
SCHEMA = ROOT / "contracts" / "evidence-store.schema.json"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _decision(**overrides) -> dict:
    base = {
        "claim_id": "CLM-SYN-001",
        "decision": "covered",
        "route": "automatic",
        "fraud_score": 0.0,
        "fraud_signals": [],
        "eligible_amount_eur": 1550,
        "citations": ["ev-form-incident-date", "ev-pdf-estimate-amount", "C-01", "C-05"],
        "confidence": 0.99,
        "needs_human_review": False,
        "explanation": "Covered collision; eligible amount = 1850 - 300 EUR deductible.",
    }
    base.update(overrides)
    return base


def test_expected_evidence_store_loads():
    store = EvidenceStore.model_validate(_load(SAMPLE / "expected-evidence-store.json"))
    assert store.claim_id == "CLM-DEMO-001"
    assert store.domain == "auto"
    assert len(store.evidences) == 6
    assert store.fraud.score == pytest.approx(0.12)
    assert store.consistency.status == "consistent"


def test_evidence_store_dump_validates_against_contract_schema():
    store = EvidenceStore.model_validate(_load(SAMPLE / "expected-evidence-store.json"))
    jsonschema.validate(store.to_json_dict(), _load(SCHEMA))


def test_rejects_bad_evidence_id():
    with pytest.raises(ValidationError):
        Evidence(evidence_id="EV_1", source_type="form", claim="x", confidence=1.0)


def test_rejects_confidence_above_1():
    with pytest.raises(ValidationError):
        Evidence(evidence_id="ev-form-x", source_type="form", claim="x", confidence=1.2)


def test_decision_labels():
    assert Decision.model_validate(_decision()).decision == "covered"
    for bad in ({"decision": "COVERED"}, {"route": "manual"}, {"fraud_score": 1.5}, {"fraud_score": -0.1}):
        with pytest.raises(ValidationError):
            Decision.model_validate(_decision(**bad))
    ok = Decision.model_validate(
        _decision(decision="undetermined", route="fraud_review", needs_human_review=True,
                  eligible_amount_eur=None, fraud_score=0.8)
    )
    assert ok.route == "fraud_review"


def test_decision_rejects_badly_formatted_citation():
    # D11: clauses are cited only as C-0X; evidence ids follow ^ev-...
    for bad in ("ev-clause_C01", "C1", "clause C-01"):
        with pytest.raises(ValidationError):
            Decision.model_validate(_decision(citations=["C-01", bad]))


def test_decision_route_and_review_flag_must_agree():
    with pytest.raises(ValidationError):
        Decision.model_validate(_decision(route="human_review", needs_human_review=False))
    with pytest.raises(ValidationError):
        Decision.model_validate(_decision(decision="undetermined", route="automatic"))


def test_synthetic_claims_and_policies_load():
    claims = [Claim.model_validate(c) for c in _load(SYNTHETIC / "claims.json")]
    policies = [Policy.model_validate(p) for p in _load(SYNTHETIC / "policies.json")]
    assert [c.claim_id for c in claims] == ["CLM-SYN-001", "CLM-SYN-002", "CLM-SYN-003", "CLM-SYN-004"]
    assert all(c.domain == "auto" for c in claims)  # D22: missing domain -> auto
    assert claims[3].incident.type == "mechanical_failure"
    assert len(policies) == 4
    assert "collision_damage" in policies[0].coverage
    assert policies[0].deductible_eur == 300


def test_sample_claim_format_loads():
    claim = Claim.model_validate(_load(SAMPLE / "claim.json"))
    assert claim.claim_id == "CLM-DEMO-001"
    assert claim.policy_id == "POL-SYN-001"
    assert claim.estimated_amount_eur == 1850
    assert "repair-estimate.txt" in claim.attachments


def test_non_auto_domain_is_kept_for_validation():
    # D22: the model keeps the domain; validation.py turns a non-auto domain into invalid_input.
    data = _load(SYNTHETIC / "claims.json")[0] | {"domain": "home"}
    claim = Claim.model_validate(data)
    assert claim.domain == "home"
    assert not claim.is_auto


def test_error_states():
    assert {e.value for e in ErrorState} == {
        "invalid_input", "low_quality", "extraction_failed",
        "citation_invalid", "needs_human_review", "agent_timeout",
    }
