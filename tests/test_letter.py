"""Tests for the settlement letter template (src/vericlaim/letter.py, D9)."""
import json
from pathlib import Path

import pytest

from vericlaim.letter import draft_letter
from vericlaim.models import Decision, EvidenceStore
from vericlaim.pipeline import DISCLAIMER

RESULTS = Path(__file__).resolve().parents[1] / "results"
IDS = ["CLM-SYN-001", "CLM-SYN-002", "CLM-SYN-003", "CLM-SYN-004"]


def _load(claim_id):
    data = json.loads((RESULTS / f"{claim_id}.json").read_text(encoding="utf-8"))
    return Decision.model_validate(data["decision"]), EvidenceStore.model_validate(data["evidence_store"])


@pytest.mark.parametrize("claim_id", IDS)
def test_letter_cites_decision(claim_id):
    decision, store = _load(claim_id)
    letter = draft_letter(decision, store)
    assert decision.claim_id in letter
    assert decision.explanation in letter or "fraud" in decision.explanation.lower()
    for citation in decision.citations:
        assert citation in letter
    assert letter.count(DISCLAIMER) == 2


def test_covered_letter_states_the_eligible_amount_and_clause_text():
    decision, store = _load("CLM-SYN-001")
    letter = draft_letter(decision, store)
    assert "1550 EUR" in letter and "Collision damage is covered" in letter


@pytest.mark.parametrize("claim_id", IDS)
def test_letter_never_says_fraud(claim_id):
    decision, store = _load(claim_id)
    assert "fraud" not in draft_letter(decision, store).lower().replace(DISCLAIMER.lower(), "")


def test_fraud_review_letter_says_additional_checks():
    decision, store = _load("CLM-SYN-003")
    assert decision.route == "fraud_review" and "Additional checks" in draft_letter(decision, store)


def test_missing_evidence_does_not_break_the_letter():
    decision, _ = _load("CLM-SYN-001")
    letter = draft_letter(decision, EvidenceStore(claim_id=decision.claim_id))
    assert all(c in letter for c in decision.citations)
