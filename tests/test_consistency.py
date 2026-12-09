"""Tests for the consistency auditor and the evidence-id helper (src/vericlaim/consistency.py)."""
import json
from pathlib import Path

from vericlaim.consistency import audit, evidence_ids_in
from vericlaim.extractors.estimate import extract_estimate
from vericlaim.extractors.form import extract_form
from vericlaim.models import Claim, Evidence, Policy

ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC = ROOT / "data" / "synthetic-dataset"
ESTIMATE = ROOT / "data" / "sample-claim" / "repair-estimate.txt"


def _evidences(index: int) -> list[Evidence]:
    claim = Claim.model_validate(json.loads((SYNTHETIC / "claims.json").read_text(encoding="utf-8"))[index])
    policies = json.loads((SYNTHETIC / "policies.json").read_text(encoding="utf-8"))
    policy = next(Policy.model_validate(p) for p in policies if p["policy_id"] == claim.policy_id)
    return extract_form(claim, policy)[0] + extract_estimate(ESTIMATE)[0]


def _ev(evidence_id: str, **attributes) -> Evidence:
    return Evidence(evidence_id=evidence_id, source_type="form", claim="x", confidence=1.0, attributes=attributes)


def test_syn_001_consistent():
    result = audit(_evidences(0))
    assert result.status == "consistent" and result.issues == []


def test_syn_003_two_issues():
    result = audit(_evidences(2))
    assert result.status == "inconsistent"
    assert len(result.issues) == 2
    assert "9800" in result.issues[0] and "1850" in result.issues[0]
    assert "2026-11-18" in result.issues[1] and "2026-11-25" in result.issues[1]


def test_amount_within_tolerance_is_consistent():
    evs = [_ev("ev-form-amount", amount_eur=2000), _ev("ev-pdf-estimate-amount", amount_eur=1850)]
    assert audit(evs).status == "consistent"


def test_estimate_far_after_incident_is_ambiguous_not_inconsistent():
    evs = [_ev("ev-form-incident-date", incident_date="2026-01-01"),
           _ev("ev-pdf-estimate-date", estimate_date="2026-04-01")]
    result = audit(evs)
    assert result.status == "ambiguous" and len(result.issues) == 1


def test_missing_evidences_skip_the_checks():
    assert audit([]).status == "consistent"
    assert audit([_ev("ev-form-amount", amount_eur=9800)]).issues == []


def test_evidence_ids_in_extracts_ids_in_order_without_duplicates():
    issue = "Declared (ev-form-amount) vs estimate (ev-pdf-estimate-amount), see ev-form-amount."
    assert evidence_ids_in(issue) == ["ev-form-amount", "ev-pdf-estimate-amount"]


def test_evidence_ids_in_ignores_punctuation_and_other_words():
    assert evidence_ids_in("Before ev-pdf-estimate-date. C-04 and EV-x are not ids; nor is ev-.") == [
        "ev-pdf-estimate-date"
    ]
    assert evidence_ids_in("no ids here") == []


def test_every_issue_of_syn_003_names_existing_evidences():
    evs = _evidences(2)
    known = {e.evidence_id for e in evs}
    for issue in audit(evs).issues:
        ids = evidence_ids_in(issue)
        assert len(ids) == 2 and set(ids) <= known


def test_large_amounts_are_not_written_in_scientific_notation():
    evs = [_ev("ev-form-amount", amount_eur=1_000_000), _ev("ev-pdf-estimate-amount", amount_eur=1850)]
    assert "1000000 EUR" in audit(evs).issues[0]
