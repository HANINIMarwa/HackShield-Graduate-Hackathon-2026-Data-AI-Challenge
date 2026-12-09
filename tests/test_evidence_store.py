"""Tests for the EvidenceStore helpers and the citation validator (src/vericlaim/evidence_store.py)."""
import json
from pathlib import Path

import jsonschema
import pytest

from vericlaim.contract_rag import clause_evidence, load_clauses
from vericlaim.evidence_store import DuplicateEvidenceError, build_store, check_decision, invalid_citations, validate_schema
from vericlaim.extractors.estimate import extract_estimate
from vericlaim.extractors.form import extract_form
from vericlaim.models import Claim, Decision, ErrorState, Evidence, EvidenceStore, Policy

ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC = ROOT / "data" / "synthetic-dataset"
ESTIMATE = ROOT / "data" / "sample-claim" / "repair-estimate.txt"


def _store(with_clauses: bool = True) -> EvidenceStore:
    """EvidenceStore of CLM-SYN-001: form + policy + estimate (+ the 5 clauses)."""
    claim = Claim.model_validate(json.loads((SYNTHETIC / "claims.json").read_text(encoding="utf-8"))[0])
    policies = json.loads((SYNTHETIC / "policies.json").read_text(encoding="utf-8"))
    policy = next(Policy.model_validate(p) for p in policies if p["policy_id"] == claim.policy_id)
    evidences = extract_form(claim, policy)[0] + extract_estimate(ESTIMATE)[0]
    if with_clauses:
        evidences += [clause_evidence(c, "rule:test") for c in load_clauses()]
    return build_store(claim.claim_id, evidences)


def _decision(citations: list[str], decision: str = "covered", route: str = "automatic") -> Decision:
    return Decision(claim_id="CLM-SYN-001", decision=decision, route=route, fraud_score=0.0, citations=citations,
                    confidence=0.95, needs_human_review=route != "automatic", explanation="x",
                    eligible_amount_eur=1550 if decision == "covered" else None)


def test_store_matches_json_schema():
    store = _store()
    validate_schema(store)  # does not raise
    assert store.claim_id == "CLM-SYN-001" and len(store.evidences) == 10 + 5


def test_schema_validation_catches_a_broken_store():
    broken = _store().model_copy(update={"evidences": [
        Evidence.model_construct(evidence_id="ev-x", source_type="form", claim="x", confidence=5.0, attributes={})]})
    with pytest.raises(jsonschema.ValidationError):
        validate_schema(broken)


def test_rejects_unknown_evidence_id():
    assert invalid_citations(_store(), ["ev-form-amount", "ev-made-up"]) == ["ev-made-up"]


def test_rejects_unknown_clause_id():
    assert invalid_citations(_store(), ["C-01", "C-09"]) == ["C-09"]
    assert invalid_citations(_store(with_clauses=False), ["C-01"]) == ["C-01"]  # no clause evidence in the store


def test_accepts_clause_id_backed_by_clause_evidence():
    assert invalid_citations(_store(), ["C-01", "C-05", "ev-form-incident-date", "ev-pdf-estimate-amount"]) == []


def test_clause_must_be_backed_by_a_contract_evidence():
    fake = Evidence(evidence_id="ev-form-fake-clause", source_type="form", claim="x", confidence=1.0,
                    attributes={"clause_id": "C-07"})
    store = build_store("CLM-X", [fake])
    assert invalid_citations(store, ["C-07"]) == ["C-07"]


@pytest.mark.parametrize("bad", ["", "EV-FORM-AMOUNT", "foo", "C-1", "c-01", "ev-", "ev-form amount"])
def test_malformed_citations_are_invalid(bad):
    assert invalid_citations(_store(), [bad]) == [bad]


def test_duplicate_evidence_id_rejected():
    ev = _store().evidences[0]
    with pytest.raises(DuplicateEvidenceError, match=ev.evidence_id):
        build_store("CLM-SYN-001", [ev, ev])


def test_invented_citation_is_rejected():
    result = check_decision(_store(), _decision(["C-01", "ev-form-incident-date", "ev-invented"]))
    assert (result.decision, result.route, result.needs_human_review) == ("undetermined", "human_review", True)
    assert result.eligible_amount_eur is None and result.confidence == 0.0
    assert result.citations == ["C-01", "ev-form-incident-date"]  # only what really exists is kept
    assert [e.state for e in result.errors] == [ErrorState.CITATION_INVALID]
    assert "ev-invented" in result.errors[0].detail and "ev-invented" in result.explanation


def test_valid_decision_is_returned_unchanged():
    decision = _decision(["C-01", "C-05", "ev-form-incident-date"])
    assert check_decision(_store(), decision) is decision


def test_decision_without_any_citation_is_rejected():
    result = check_decision(_store(), _decision([]))
    assert result.decision == "undetermined" and result.route == "human_review"
    assert result.errors[0].state == ErrorState.CITATION_INVALID


def test_rejection_keeps_existing_errors_and_signals():
    decision = _decision(["ev-invented"]).model_copy(update={"fraud_score": 0.8, "fraud_signals": ["Indicator: x"]})
    result = check_decision(_store(), decision)
    assert result.fraud_score == 0.8 and result.fraud_signals == ["Indicator: x"]
