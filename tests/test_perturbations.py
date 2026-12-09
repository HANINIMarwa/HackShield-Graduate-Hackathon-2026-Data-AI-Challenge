"""Perturbation tests: a dev claim is damaged on purpose and the pipeline must still end with a valid decision."""
import copy
import json
from pathlib import Path

import pytest

from vericlaim import pipeline
from vericlaim.evidence_store import invalid_citations
from vericlaim.models import Decision, ErrorState, Policy
from vericlaim.pipeline import process_claim

ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC = ROOT / "data" / "synthetic-dataset"
RAW = json.loads((SYNTHETIC / "claims.json").read_text(encoding="utf-8"))
POLICIES = [Policy.model_validate(p) for p in json.loads((SYNTHETIC / "policies.json").read_text(encoding="utf-8"))]
ESTIMATE_LINES = "Montant total TTC: {amount} EUR\nDate du devis: {date}\n"


def _claim(index=0, **changes):
    raw = copy.deepcopy(RAW[index])
    for key, value in changes.items():
        if key == "incident_date":
            raw["incident"]["date"] = value
        elif key == "attachments":
            raw["attachments"] = value
        else:
            raw[key] = value
    return raw


def _run(raw, base_dir=SYNTHETIC):
    result = process_claim(raw, POLICIES, base_dir)
    d = result.decision
    assert invalid_citations(result.store, d.citations) == []  # whatever happens, citations are real
    return result


def _states(result):
    return {e.state for e in result.decision.errors}


def test_removed_estimate_goes_to_human_review():
    r = _run(_claim(attachments=["../sample-claim/damage-left-side.svg"]))
    assert (r.decision.decision, r.decision.route) == ("undetermined", "human_review")
    assert "C-03" in r.decision.citations and r.decision.eligible_amount_eur is None


def test_incident_outside_period_consistent_estimate_not_covered(tmp_path):
    (tmp_path / "estimate.txt").write_text(ESTIMATE_LINES.format(amount=1850, date="2027-02-03"), encoding="utf-8")
    r = _run(_claim(incident_date="2027-02-01", attachments=["estimate.txt"]), tmp_path)
    assert (r.decision.decision, r.decision.route) == ("not_covered", "automatic")
    assert {"C-01", "ev-policy-period"} <= set(r.decision.citations)


def test_incident_outside_period_estimate_contradicts_human_review():
    r = _run(_claim(incident_date="2027-02-01"))  # the estimate is dated 2026-11-18, before the incident
    assert (r.decision.decision, r.decision.route) == ("undetermined", "human_review")
    assert {"C-01", "ev-pdf-estimate-date", "ev-policy-period"} <= set(r.decision.citations)


def test_incident_date_after_the_estimate_goes_to_fraud_review():
    r = _run(_claim(incident_date="2026-11-25"))  # estimate 2026-11-18 is now before the incident
    assert (r.decision.decision, r.decision.route) == ("undetermined", "fraud_review")
    assert "C-04" in r.decision.citations and r.decision.fraud_score >= 0.4


@pytest.mark.parametrize("name, content", [
    ("corrupt.pdf", b"this is not a pdf"),
    ("empty.txt", b""),
    ("blank.pdf", None),  # a PDF with no text layer, like a scan
])
def test_unreadable_estimate_low_quality_still_outputs_decision(tmp_path, make_text_pdf, name, content):
    if content is None:
        make_text_pdf([], name).rename(tmp_path / name)
    else:
        (tmp_path / name).write_bytes(content)
    r = _run(_claim(attachments=[name]), tmp_path)
    assert isinstance(r.decision, Decision)
    assert (r.decision.decision, r.decision.route) == ("undetermined", "human_review")
    assert ErrorState.LOW_QUALITY in _states(r) and "C-03" in r.decision.citations


def test_missing_estimate_file_on_disk_goes_to_human_review(tmp_path):
    r = _run(_claim(attachments=["nowhere.txt"]), tmp_path)
    assert (r.decision.decision, r.decision.route) == ("undetermined", "human_review")
    assert ErrorState.EXTRACTION_FAILED in _states(r)


def test_invented_citation_is_rejected(monkeypatch):
    real_decide = pipeline.decide_with_rule

    def lying_arbiter(store, errors=()):
        decision, rule = real_decide(store, errors)
        return decision.model_copy(update={"citations": ["C-01", "ev-invented-by-the-model"]}), rule

    monkeypatch.setattr(pipeline, "decide_with_rule", lying_arbiter)
    r = process_claim(RAW[0], POLICIES, SYNTHETIC)
    assert (r.decision.decision, r.decision.route, r.decision.needs_human_review) == ("undetermined", "human_review", True)
    assert r.decision.citations == ["C-01"] and r.decision.confidence == 0.0
    assert ErrorState.CITATION_INVALID in _states(r)


def test_unknown_policy_goes_to_human_review():
    r = _run(_claim(policy_id="POL-NOPE"))
    assert (r.decision.decision, r.decision.route) == ("undetermined", "human_review")
    assert ErrorState.INVALID_INPUT in _states(r)


def test_non_auto_domain_goes_to_human_review():
    r = _run(_claim(domain="home"))
    assert (r.decision.decision, r.decision.route) == ("undetermined", "human_review")
    assert ErrorState.INVALID_INPUT in _states(r)


@pytest.mark.parametrize("step", ["audit", "score_fraud", "extract_estimate", "extract_form"])
def test_a_crashing_step_is_recorded_and_the_claim_is_still_decided(monkeypatch, step):
    def boom(*args, **kwargs):
        raise RuntimeError("simulated crash")

    monkeypatch.setattr(pipeline, step, boom)
    r = process_claim(RAW[0], POLICIES, SYNTHETIC)
    assert (r.decision.decision, r.decision.route) == ("undetermined", "human_review")
    assert any("simulated crash" in e.detail for e in r.decision.errors)
