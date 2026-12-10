"""Tests for the settlement letter template (src/vericlaim/letter.py, D9)."""
import json
import re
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
    for citation in (c for c in decision.citations if c.startswith("C-")):
        assert citation in letter  # the clauses are quoted; internal evidence ids are not (see the privacy test)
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
    assert all(c in letter for c in decision.citations if c.startswith("C-"))


LEAKS = re.compile(r"CLM-HIS|\bring\b|network|ev-|linked claims|past claims|pseudonym|indicator", re.IGNORECASE)


def _demo_ring():
    from vericlaim.cli import load_dataset
    from vericlaim.pipeline import process_claim
    demo = Path(__file__).resolve().parents[1] / "data" / "demo-ring"
    claims, policies = load_dataset(demo)
    return process_claim(claims[0], policies, demo)


def test_no_letter_mentions_a_ring_other_claims_or_internal_evidence():
    """Customer-facing text is the decision, the clauses and "additional checks are needed", nothing internal."""
    letters = {cid: draft_letter(*_load(cid)) for cid in IDS}
    demo = _demo_ring()
    letters["CLM-DEMO-RING"] = draft_letter(demo.decision, demo.store)
    for cid, letter in letters.items():
        found = LEAKS.search(letter.replace(DISCLAIMER, "").replace(cid, "CLAIM"))  # the claim's own id is allowed
        assert not found, f"{cid}: letter mentions '{found.group(0)}'"


def test_ring_claim_letter_only_says_additional_checks_are_needed():
    demo = _demo_ring()
    letter = draft_letter(demo.decision, demo.store)
    assert "Additional checks are needed" in letter and "C-04" in letter
    assert "CLM-HIS" not in letter and "ev-network" not in letter


def test_a_reason_with_internal_wording_is_replaced_by_a_neutral_sentence():
    decision, store = _load("CLM-SYN-001")
    risky = decision.model_copy(update={"explanation": "Linked to CLM-HIS-0001 by ev-network-ring."})
    letter = draft_letter(risky, store)
    assert "CLM-HIS" not in letter and "ev-network" not in letter and "needs to be checked" in letter


FR_LEAKS = re.compile(r"fraude|\banneau|r[ée]seau|CLM-HIS|\bev-|ant[ée]c[ée]dent|li[ée]s? |indice|pseudonym", re.IGNORECASE)


@pytest.mark.parametrize("claim_id", IDS)
def test_french_letter_cites_the_same_clauses_and_amount(claim_id):
    from vericlaim.letter import DISCLAIMER_FR, draft_letter_fr
    decision, store = _load(claim_id)
    letter = draft_letter_fr(decision, store)
    assert decision.claim_id in letter and letter.count(DISCLAIMER_FR) == 2
    internal = {"C-03", "C-04"}  # their text mentions fraud: the English letter hides it, so does the French one
    for citation in (c for c in decision.citations if c.startswith("C-")):
        if citation in internal:
            assert f"- {citation} (procédure interne de vérification)" in letter
        else:
            assert f"- {citation}: " in letter and "(procédure interne" not in letter.split(f"- {citation}")[1].split("\n")[0]
    if decision.decision == "covered":
        assert f"{decision.eligible_amount_eur:g} EUR" in letter
    assert not re.search(r"\b(covered|claim|Dear)\b", letter)  # no English left over


def test_french_letters_are_customer_safe_including_the_ring_claim():
    from vericlaim.letter import draft_letter_fr
    letters = {cid: draft_letter_fr(*_load(cid)) for cid in IDS}
    demo = _demo_ring()
    letters["CLM-DEMO-RING"] = draft_letter_fr(demo.decision, demo.store)
    for cid, letter in letters.items():
        found = FR_LEAKS.search(letter.replace(cid, "CLAIM"))
        assert not found, f"{cid}: French letter mentions '{found.group(0)}'"
    assert "vérifications supplémentaires" in letters["CLM-DEMO-RING"]
