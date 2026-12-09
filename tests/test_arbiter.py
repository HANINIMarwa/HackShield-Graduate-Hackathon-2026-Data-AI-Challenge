"""Tests for the blind arbiter (src/vericlaim/arbiter.py): the 4 dev cases, each rule, citations, confidence."""
import json
from pathlib import Path

import pytest

from vericlaim.arbiter import RULES, decide, decide_with_rule
from vericlaim.consistency import audit
from vericlaim.evidence_store import check_decision
from vericlaim.contract_rag import clause_evidence, load_clauses
from vericlaim.extractors.estimate import extract_estimate
from vericlaim.extractors.form import extract_form
from vericlaim.fraud import score_fraud
from vericlaim.models import Claim, ErrorRecord, ErrorState, Evidence, EvidenceStore, Policy

ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC = ROOT / "data" / "synthetic-dataset"
ESTIMATE = ROOT / "data" / "sample-claim" / "repair-estimate.txt"
EXPECTED = {r["claim_id"]: r for r in json.loads((SYNTHETIC / "expected-results.json").read_text(encoding="utf-8"))}


def build_store(index: int, with_estimate: bool = True, validation: list[Evidence] = ()) -> EvidenceStore:
    """EvidenceStore of a dev case, built like the pipeline will (form + estimate + 5 clauses + audit + fraud)."""
    claim = Claim.model_validate(json.loads((SYNTHETIC / "claims.json").read_text(encoding="utf-8"))[index])
    policies = json.loads((SYNTHETIC / "policies.json").read_text(encoding="utf-8"))
    policy = next(Policy.model_validate(p) for p in policies if p["policy_id"] == claim.policy_id)
    evidences = extract_form(claim, policy)[0]
    if with_estimate:
        evidences += extract_estimate(ESTIMATE)[0]
    evidences += [clause_evidence(c, "rule:test") for c in load_clauses()] + list(validation)
    return EvidenceStore(claim_id=claim.claim_id, evidences=evidences,
                         fraud=score_fraud(evidences), consistency=audit(evidences))


def missing_estimate_validation() -> Evidence:
    return Evidence(evidence_id="ev-validation-missing-estimate", source_type="form", claim="No estimate attached.",
                    confidence=1.0, attributes={"state": "needs_human_review", "detail": "repair estimate missing"})


def replace(store: EvidenceStore, evidence_id: str, **attributes) -> EvidenceStore:
    """Copy of the store where one evidence's attributes are overridden."""
    evs = [e.model_copy(update={"attributes": {**e.attributes, **attributes}}) if e.evidence_id == evidence_id else e
           for e in store.evidences]
    return store.model_copy(update={"evidences": evs})


def test_syn_001_covered_automatic():
    d = decide(build_store(0))
    assert (d.decision, d.route, d.eligible_amount_eur) == ("covered", "automatic", 1550)
    assert {"C-01", "C-05"} <= set(d.citations) and d.confidence >= 0.9 and not d.needs_human_review


def test_syn_002_missing_estimate_with_validation_evidence():
    d = decide(build_store(1, with_estimate=False, validation=[missing_estimate_validation()]))
    assert (d.decision, d.route) == ("undetermined", "human_review")
    assert "C-03" in d.citations and "ev-validation-missing-estimate" in d.citations


def test_syn_002_missing_estimate_without_validation_evidence_is_still_human_review():
    d = decide(build_store(1, with_estimate=False))
    assert (d.decision, d.route) == ("undetermined", "human_review") and "C-03" in d.citations
    assert d.eligible_amount_eur is None


def test_syn_003_fraud_review_cites_the_evidences_behind_each_issue():
    d = decide(build_store(2))
    assert (d.decision, d.route) == ("undetermined", "fraud_review")
    assert {"C-01", "C-04", "ev-form-amount", "ev-pdf-estimate-amount",
            "ev-form-incident-date", "ev-pdf-estimate-date"} <= set(d.citations)
    assert d.fraud_score == 0.8 and "not proof" in d.explanation


def test_syn_004_not_covered_wins_over_fraud_rule():
    d = decide(build_store(3))
    assert (d.decision, d.route) == ("not_covered", "automatic") and "C-02" in d.citations
    assert d.fraud_score == 0.8 and d.fraud_signals  # still reported (D10)


@pytest.mark.parametrize("index", range(4))
def test_dev_cases_match_expected_results(index):
    store = build_store(index, with_estimate=index != 1, validation=[missing_estimate_validation()] if index == 1 else [])
    d = decide(store)
    exp = EXPECTED[store.claim_id]
    assert d.decision == exp["coverage_decision"] and d.route == exp["route"]
    assert set(exp["required_citations"]) <= set(d.citations)


def test_each_rule_outside_period_consistent_estimate_is_not_covered():
    store = replace(build_store(0), "ev-form-incident-date", incident_date="2027-02-01")
    store = replace(store, "ev-pdf-estimate-date", estimate_date="2027-02-03")
    d = decide(store)
    assert (d.decision, d.route) == ("not_covered", "automatic") and "ev-policy-period" in d.citations


def test_outside_period_with_contradicting_estimate_goes_to_human_review():
    d = decide(replace(build_store(0), "ev-form-incident-date", incident_date="2027-02-01"))  # estimate 2026-11-18
    assert (d.decision, d.route) == ("undetermined", "human_review")
    assert {"C-01", "ev-pdf-estimate-date"} <= set(d.citations)


def test_deductible_larger_than_estimate_gives_zero():
    d = decide(replace(build_store(0), "ev-policy-deductible", deductible_eur=5000))
    assert d.decision == "covered" and d.eligible_amount_eur == 0


def test_confidence_is_min_of_cited_evidences():
    store = build_store(0)
    store = store.model_copy(update={"evidences": [
        e.model_copy(update={"confidence": 0.7}) if e.evidence_id == "ev-pdf-estimate-amount" else e
        for e in store.evidences]})
    assert decide(store).confidence == 0.7


def test_low_confidence_goes_to_human_review():
    store = build_store(0)
    store = store.model_copy(update={"evidences": [
        e.model_copy(update={"confidence": 0.4}) if e.evidence_id == "ev-pdf-estimate-amount" else e
        for e in store.evidences]})
    d = decide(store)
    assert (d.decision, d.route) == ("undetermined", "human_review") and d.needs_human_review
    assert any(e.state == ErrorState.NEEDS_HUMAN_REVIEW for e in d.errors)


def test_clause_missing_from_store_is_never_cited():
    store = build_store(0)
    store = store.model_copy(update={"evidences": [e for e in store.evidences if e.evidence_id != "ev-clause-c-05"]})
    d = decide(store)
    assert (d.decision, d.route) == ("undetermined", "human_review")
    assert "C-05" not in d.citations
    assert any(e.state == ErrorState.CITATION_INVALID for e in d.errors)


def test_every_citation_exists_in_the_store():
    for index in range(4):
        store = build_store(index)
        ids = {e.evidence_id for e in store.evidences} | {e.attributes.get("clause_id") for e in store.evidences}
        assert set(decide(store).citations) <= ids


def test_blocking_error_state_forces_human_review():
    d = decide(build_store(0), [ErrorRecord(state=ErrorState.LOW_QUALITY, step="estimate", detail="empty file")])
    assert (d.decision, d.route) == ("undetermined", "human_review") and d.errors


def test_arbiter_never_raises_on_a_broken_store():
    store = build_store(0)
    broken = replace(store, "ev-policy-coverage", coverage=None)
    d = decide(broken)
    assert d.decision == "undetermined" and d.route == "human_review"


def test_arbiter_runs_without_raw_files(monkeypatch, tmp_path):
    """The store is enough: decide() works with every file-reading entry point disabled."""
    store = build_store(0)  # built BEFORE disabling file access
    monkeypatch.chdir(tmp_path)

    def forbidden(*args, **kwargs):
        raise AssertionError("arbiter touched the filesystem")

    monkeypatch.setattr(Path, "read_text", forbidden)
    monkeypatch.setattr(Path, "open", forbidden)
    monkeypatch.setattr("builtins.open", forbidden)
    assert decide(store).decision == "covered"


def test_every_decision_passes_the_citation_validator_and_cites_clauses_as_c_ids():
    for index in range(4):
        d = decide(build_store(index))
        assert check_decision(build_store(index), d) is d  # nothing for the validator to reject
        assert not any(c.startswith("ev-clause-") for c in d.citations)  # D11: clauses only as C-0X


def test_decide_with_rule_says_which_rule_fired():
    cases = {0: 5, 1: 1, 2: 4, 3: 2}  # SYN-001 covered, SYN-002 missing estimate, SYN-003 fraud, SYN-004 type excluded
    for index, rule in cases.items():
        store = build_store(index, with_estimate=index != 1, validation=[missing_estimate_validation()] if index == 1 else [])
        decision, fired = decide_with_rule(store)
        assert fired == rule and fired in RULES
        assert decision == decide(store)


def test_rule_3_and_the_safety_net_have_their_numbers():
    outside = replace(build_store(0), "ev-form-incident-date", incident_date="2027-02-01")
    assert decide_with_rule(outside)[1] == 3
    broken = replace(build_store(0), "ev-policy-coverage", coverage=None)
    assert decide_with_rule(broken)[1] == 0


def test_unknown_incident_type_goes_to_a_human_not_to_an_automatic_denial():
    """D40: an unrecognised incident type is never auto-denied."""
    d = decide(replace(build_store(0), "ev-form-incident-type", incident_type="meteor strike"))
    assert (d.decision, d.route) == ("undetermined", "human_review") and "C-03" in d.citations
    assert "unrecognised incident type" in d.explanation and d.fraud_label == "unknown"


def test_known_types_keep_their_rules():
    assert decide(build_store(3)).decision == "not_covered"  # mechanical_failure -> rule 2


def test_ambiguous_evidences_go_to_human_review_not_fraud_review():
    """D41: ambiguity (e.g. damage declared, none visible in the photo) is never automated and never a fraud finding."""
    from vericlaim.models import Consistency
    store = build_store(0)
    store = store.model_copy(update={"consistency": Consistency(
        status="ambiguous", issues=["Damage is declared (ev-form-description) but no photo shows any (ev-form-incident-date)."])})
    d, rule = decide_with_rule(store)
    assert (d.decision, d.route, rule) == ("undetermined", "human_review", 4)
    assert "C-03" in d.citations and "C-04" not in d.citations and "not a fraud finding" in d.explanation
    assert check_decision(store, d) is d
