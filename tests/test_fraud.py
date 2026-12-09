"""Tests for the fraud indicators (src/vericlaim/fraud.py)."""
import json
from pathlib import Path

import pytest

from vericlaim.consistency import evidence_ids_in
from vericlaim.extractors.estimate import extract_estimate
from vericlaim.extractors.form import extract_form
from vericlaim.fraud import score_fraud
from vericlaim.models import Claim, Evidence, Policy

ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC = ROOT / "data" / "synthetic-dataset"
ESTIMATE = ROOT / "data" / "sample-claim" / "repair-estimate.txt"


def _evidences(index: int, with_estimate: bool = True) -> list[Evidence]:
    claim = Claim.model_validate(json.loads((SYNTHETIC / "claims.json").read_text(encoding="utf-8"))[index])
    policies = json.loads((SYNTHETIC / "policies.json").read_text(encoding="utf-8"))
    policy = next(Policy.model_validate(p) for p in policies if p["policy_id"] == claim.policy_id)
    return extract_form(claim, policy)[0] + (extract_estimate(ESTIMATE)[0] if with_estimate else [])


def _ev(evidence_id: str, **attributes) -> Evidence:
    return Evidence(evidence_id=evidence_id, source_type="form", claim="x", confidence=1.0, attributes=attributes)


def test_syn_003_high_score_with_signals():
    fraud = score_fraud(_evidences(2))
    assert fraud.score == 0.8
    assert len(fraud.signals) == 2


def test_syn_001_low_score():
    fraud = score_fraud(_evidences(0))
    assert fraud.score == 0.0 and fraud.signals == []


def test_syn_004_scores_high_as_documented():
    assert score_fraud(_evidences(3)).score == 0.8  # D10: known false positive


def test_syn_002_without_estimate_scores_zero():
    assert score_fraud(_evidences(1, with_estimate=False)).score == 0.0


@pytest.mark.parametrize("amount", [100, 9800, 1_000_000])
def test_score_in_0_1(amount):
    evs = [_ev("ev-form-amount", amount_eur=amount), _ev("ev-pdf-estimate-amount", amount_eur=1850),
           _ev("ev-form-incident-date", incident_date="2026-11-25"),
           _ev("ev-pdf-estimate-date", estimate_date="2026-11-18")]
    assert 0.0 <= score_fraud(evs).score <= 1.0


def test_high_amount_alone_is_not_a_signal():
    evs = [_ev("ev-form-amount", amount_eur=25000), _ev("ev-form-incident-date", incident_date="2026-11-17")]
    assert score_fraud(evs).score == 0.0
    honest = evs + [_ev("ev-pdf-estimate-amount", amount_eur=25000),
                    _ev("ev-pdf-estimate-date", estimate_date="2026-11-18")]
    assert score_fraud(honest).score == 0.0


def test_estimate_between_30_and_60_days_late_adds_only_0_2():
    evs = [_ev("ev-form-incident-date", incident_date="2026-01-01"),
           _ev("ev-pdf-estimate-date", estimate_date="2026-02-15")]
    assert score_fraud(evs).score == 0.2


def test_signals_say_indicator_never_fraud_as_a_fact():
    for index in (2, 3):
        for signal in score_fraud(_evidences(index)).signals:
            assert "fraud" not in signal.lower()
            assert signal.startswith("Indicator:")


def test_every_signal_names_existing_evidences():
    evs = _evidences(2)
    known = {e.evidence_id for e in evs}
    for signal in score_fraud(evs).signals:
        assert set(evidence_ids_in(signal)) <= known and evidence_ids_in(signal)


def test_large_amounts_are_not_written_in_scientific_notation():
    evs = [_ev("ev-form-amount", amount_eur=1_000_000), _ev("ev-pdf-estimate-amount", amount_eur=1850)]
    assert "1000000 EUR" in score_fraud(evs).signals[0]


def test_photo_side_conflict_is_an_indicator_but_a_missing_angle_is_not():
    from vericlaim.extractors.vision import extract_photo
    sample = ROOT / "data" / "sample-claim"
    base = _evidences(0)
    wrong = [e.model_copy(update={"attributes": {**e.attributes, "description": "Impact on the right side."}})
             if e.evidence_id == "ev-form-description" else e for e in base]
    result = score_fraud(wrong + extract_photo(sample / "damage-left-side.svg")[0])
    assert result.score == 0.4 and len(result.signals) == 1
    assert result.signals[0].startswith("Indicator:") and "fraud" not in result.signals[0].lower()
    assert "ev-photo-left-side" in evidence_ids_in(result.signals[0])
    front = [e.model_copy(update={"attributes": {**e.attributes, "description": "Front impact."}})
             if e.evidence_id == "ev-form-description" else e for e in base]
    assert score_fraud(front + extract_photo(sample / "damage-front-bumper.svg")[0]).score == 0.0
