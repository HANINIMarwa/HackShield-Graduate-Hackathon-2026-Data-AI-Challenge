"""Tests for the counterfactual explanation (src/vericlaim/counterfactual.py, D18)."""
import ast
import json
from pathlib import Path

import pytest

from vericlaim.counterfactual import explain
from vericlaim.models import Policy
from vericlaim.pipeline import process_claim

ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC = ROOT / "data" / "synthetic-dataset"
RAW = json.loads((SYNTHETIC / "claims.json").read_text(encoding="utf-8"))
POLICIES = [Policy.model_validate(p) for p in json.loads((SYNTHETIC / "policies.json").read_text(encoding="utf-8"))]
MODULE = ROOT / "src" / "vericlaim" / "counterfactual.py"


@pytest.fixture(scope="module")
def results():
    return {c["claim_id"]: process_claim(c, POLICIES, SYNTHETIC) for c in RAW}


def _explain(results, claim_id):
    r = results[claim_id]
    return explain(r.store, r.decision)


def test_syn_003_two_edits_change_route(results):
    cf = _explain(results, "CLM-SYN-003")
    assert cf.changed
    assert {e.evidence_id for e in cf.edits} == {"ev-form-amount", "ev-pdf-estimate-date"}
    assert (cf.new_decision.decision, cf.new_decision.route) == ("covered", "automatic")
    assert cf.new_decision.eligible_amount_eur == 1100  # estimate 1850 - deductible 750
    assert cf.new_decision.fraud_score == 0.0


def test_syn_003_a_single_edit_lowers_the_score_but_keeps_the_route(results):
    cf = _explain(results, "CLM-SYN-003")
    assert len(cf.single_edit_effects) == 2
    for effect in cf.single_edit_effects:
        assert (effect["fraud_score_before"], effect["fraud_score_after"]) == (0.8, 0.4)
        assert effect["route_after"] == "fraud_review" and effect["changes_route"] is False


def test_sentence_names_the_evidences_and_values(results):
    sentence = _explain(results, "CLM-SYN-003").sentence
    for needle in ("ev-form-amount", "9800", "1850", "ev-pdf-estimate-date", "2026-11-18", "2026-11-25",
                   "fraud_review", "covered"):
        assert needle in sentence
    assert "0.80 -> 0.40" in sentence  # the single-edit effect of D18


def test_syn_001_has_nothing_to_change(results):
    cf = _explain(results, "CLM-SYN-001")
    assert not cf.changed and cf.edits == [] and cf.new_decision is None
    assert "no" in cf.sentence.lower() and "covered" in cf.sentence


def test_syn_004_exclusion_cannot_be_flipped_by_fixing_the_estimate(results):
    cf = _explain(results, "CLM-SYN-004")
    assert not cf.changed and "not_covered" in cf.sentence


def test_syn_002_missing_estimate_asks_for_the_document(results):
    cf = _explain(results, "CLM-SYN-002")
    assert not cf.changed
    assert "repair estimate missing" in cf.sentence and "ev-validation-missing-estimate" in cf.sentence


def test_original_store_and_decision_are_not_modified(results):
    r = results["CLM-SYN-003"]
    before_store, before_decision = r.store.model_dump(), r.decision.model_dump()
    explain(r.store, r.decision)
    assert r.store.model_dump() == before_store and r.decision.model_dump() == before_decision


def test_json_dict_is_serialisable_and_complete(results):
    out = _explain(results, "CLM-SYN-003").to_json_dict()
    json.dumps(out)
    assert {"changed", "edits", "new_decision", "single_edit_effects", "sentence"} <= set(out)
    assert out["edits"][0] == {"evidence_id": out["edits"][0]["evidence_id"], "attribute": out["edits"][0]["attribute"],
                               "old": out["edits"][0]["old"], "new": out["edits"][0]["new"]}


def test_counterfactual_reads_the_store_only():
    """Same blindness rule as the arbiter: no extractor import, no file access."""
    tree = ast.parse(MODULE.read_text(encoding="utf-8"))
    forbidden = ("vericlaim.extractors", "pathlib", "os", "io", "shutil", "glob")
    for node in ast.walk(tree):
        names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
            [node.module or ""] if isinstance(node, ast.ImportFrom) else []
        for name in names:
            assert not any(name == f or name.startswith(f + ".") for f in forbidden), name
    calls = [n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]
    assert "open" not in calls


def test_photo_side_conflict_has_a_fix_and_the_sentence_says_so():
    """D41: 'if the declared side matched the photo' flips fraud_review back to covered."""
    import json
    from pathlib import Path
    from vericlaim.models import Policy
    from vericlaim.pipeline import process_claim
    root = Path(__file__).resolve().parents[1] / "data" / "synthetic-dataset"
    raw = json.loads((root / "claims.json").read_text(encoding="utf-8"))[0]
    raw["incident"]["description"] = "Impact on the right side while parking."
    policies = [Policy.model_validate(p) for p in json.loads((root / "policies.json").read_text(encoding="utf-8"))]
    result = process_claim(raw, policies, root)
    assert result.decision.route == "fraud_review"
    cf = explain(result.store, result.decision)
    assert cf.changed and [e.evidence_id for e in cf.edits] == ["ev-form-description"]
    assert (cf.new_decision.decision, cf.new_decision.route) == ("covered", "automatic")
    assert "declared side matched the photo (front, left) (ev-form-description)" in cf.sentence
    assert cf.single_edit_effects[0]["fraud_score_after"] == 0.0


def _audio_claim(text, tmp_path):
    import json
    import shutil
    import wave
    from pathlib import Path
    from vericlaim.models import Policy
    from vericlaim.pipeline import process_claim
    root = Path(__file__).resolve().parents[1] / "data" / "synthetic-dataset"
    (tmp_path / "ds").mkdir()
    folder = tmp_path / "ds" / "c1"
    folder.mkdir()
    for name in ("damage-left-side.svg", "repair-estimate.txt"):
        shutil.copy(root.parent / "sample-claim" / name, folder / name)
    with wave.open(str(folder / "statement.wav"), "wb") as f:
        f.setnchannels(1), f.setsampwidth(2), f.setframerate(16000)
        f.writeframes(b"\x00\x00" * 100)
    (folder / "statement.txt").write_text(text, encoding="utf-8")
    raw = json.loads((root / "claims.json").read_text(encoding="utf-8"))[0]
    raw["attachments"] = ["damage-left-side.svg", "repair-estimate.txt", "statement.wav"]
    policies = [Policy.model_validate(p) for p in json.loads((root / "policies.json").read_text(encoding="utf-8"))]
    return process_claim(raw, policies, folder)


@pytest.mark.parametrize("text, fragment", [
    ("It happened on 18 November 2026 on the left side.", "the voice statement gave 2026-11-17 instead of 2026-11-18 (ev-audio-date)"),
    ("The impact was on the left side and the repair costs 3000 euros.",
     "the voice statement gave 1850 EUR instead of 3000 EUR (ev-audio-amount)"),
    ("The impact was on the right side.", "the voice statement named the side the other evidences show (front, left) (ev-audio-side)"),
])
def test_audio_conflicts_have_a_fix(text, fragment, tmp_path):
    result = _audio_claim(text, tmp_path)
    assert result.decision.route == "human_review" and result.decision.fraud_score == 0.0  # ambiguous, not fraud
    cf = explain(result.store, result.decision)
    assert cf.changed and fragment in cf.sentence and cf.new_decision.route == "automatic"


@pytest.mark.parametrize("text, fragment", [
    ("Le 18 novembre 2026, le côté gauche de ma voiture a été heurté.", "the voice statement gave 2026-11-17 instead of 2026-11-18 (ev-audio-date)"),
    ("Le 18/11 je me garais et le côté gauche a été heurté. Réparation : 1850 euros.", "the voice statement gave 2026-11-17 instead of 18/11 (ev-audio-date)"),
    ("Le côté gauche a été heurté et la réparation coûte 3 000 €.", "the voice statement gave 1850 EUR instead of 3000 EUR (ev-audio-amount)"),
    ("L'arrière droit de ma voiture a été heurté.", "the voice statement named the side the other evidences show (front, left) (ev-audio-side)"),
])
def test_french_audio_conflicts_have_a_fix_and_never_raise_the_fraud_score(text, fragment, tmp_path):
    result = _audio_claim(text, tmp_path)
    assert result.decision.route == "human_review" and result.decision.fraud_score == 0.0  # ambiguous, not fraud
    cf = explain(result.store, result.decision)
    assert cf.changed and fragment in cf.sentence


def test_french_statement_that_agrees_is_read_and_changes_nothing(tmp_path):
    result = _audio_claim("Le 17 novembre 2026, le côté gauche de ma voiture a été heurté. Elle coûte 1 850 €.", tmp_path)
    ids = {e.evidence_id for e in result.store.evidences}
    assert {"ev-audio-date", "ev-audio-amount", "ev-audio-side"} <= ids and result.store.consistency.status == "consistent"
    assert result.decision.route == "automatic"


def _demo_ring():
    from pathlib import Path
    from vericlaim.cli import load_dataset
    from vericlaim.pipeline import process_claim
    demo = Path(__file__).resolve().parents[1] / "data" / "demo-ring"
    claims, policies = load_dataset(demo)
    return process_claim(claims[0], policies, demo)


def test_ring_claim_counterfactual_says_the_ring_alone_keeps_fraud_review():
    result = _demo_ring()
    cf = explain(result.store, result.decision)
    assert cf.changed is False
    assert "ring indicator" in cf.sentence and "ev-network-ring" in cf.sentence and "3 past claims" in cf.sentence
    assert "fraud_review" in cf.sentence and "0.50" in cf.sentence


def test_ring_claim_counterfactual_lists_what_each_fix_does_to_the_score():
    result = _demo_ring()
    cf = explain(result.store, result.decision).to_json_dict()
    tried = {t["evidence_id"]: t for t in cf["tried"]}
    assert tried["ev-form-description"]["fraud_score_after"] == 0.5 and tried["ev-form-description"]["route_after"] == "fraud_review"
    assert all(t["route_after"] == "fraud_review" for t in cf["tried"])
    assert cf["all_fixes"] == {"fraud_score_after": 0.5, "route_after": "fraud_review", "blocked_by": "ev-network-ring"}


def test_claims_without_a_ring_have_no_blocking_evidence():
    from vericlaim.cli import load_dataset
    from vericlaim.pipeline import process_claim
    claims, policies = load_dataset(SYNTHETIC)
    result = process_claim(next(c for c in claims if c["claim_id"] == "CLM-SYN-001"), policies, SYNTHETIC)
    cf = explain(result.store, result.decision).to_json_dict()
    assert cf["all_fixes"] is None and cf["tried"] == []
