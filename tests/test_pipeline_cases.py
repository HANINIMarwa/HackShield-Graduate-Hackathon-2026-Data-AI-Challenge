"""End-to-end tests: the REAL extractors, RAG, consistency, fraud and arbiter on the 4 dev cases."""
import json
from pathlib import Path

import pytest

from vericlaim.contract_rag import ClauseRetriever, build_query_v2, load_clauses
from vericlaim.evidence_store import invalid_citations, validate_schema
from vericlaim.models import Policy
from vericlaim.pipeline import DISCLAIMER, process_claim

ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC = ROOT / "data" / "synthetic-dataset"
RAW = json.loads((SYNTHETIC / "claims.json").read_text(encoding="utf-8"))
POLICIES = [Policy.model_validate(p) for p in json.loads((SYNTHETIC / "policies.json").read_text(encoding="utf-8"))]
EXPECTED = {r["claim_id"]: r for r in json.loads((SYNTHETIC / "expected-results.json").read_text(encoding="utf-8"))}
IDS = [c["claim_id"] for c in RAW]
STEPS = ["validation", "form", "rag", "consistency", "fraud", "store", "arbiter", "citation_check", "rag_check", "total"]


@pytest.fixture(scope="module")
def results():
    """claim_id -> PipelineResult, each claim run once through the real pipeline."""
    return {c["claim_id"]: process_claim(c, POLICIES, SYNTHETIC) for c in RAW}


def test_syn_001_covered_automatic(results):
    d = results["CLM-SYN-001"].decision
    assert (d.decision, d.route, d.needs_human_review) == ("covered", "automatic", False)
    assert d.eligible_amount_eur == 1550  # 1850 - 300
    assert {"C-01", "C-05"} <= set(d.citations) and d.errors == []


def test_syn_002_human_review_missing_estimate(results):
    r = results["CLM-SYN-002"]
    assert (r.decision.decision, r.decision.route) == ("undetermined", "human_review")
    assert {"C-03", "ev-validation-missing-estimate"} <= set(r.decision.citations)
    assert not any(e.evidence_id.startswith("ev-pdf-") for e in r.store.evidences)


def test_syn_003_fraud_review(results):
    r = results["CLM-SYN-003"]
    assert (r.decision.decision, r.decision.route) == ("undetermined", "fraud_review")
    assert r.store.consistency.status == "inconsistent" and len(r.store.consistency.issues) == 2
    assert "9800" in r.store.consistency.issues[0] and "2026-11-18" in r.store.consistency.issues[1]
    assert {"C-01", "C-04", "ev-form-amount", "ev-pdf-estimate-amount", "ev-form-incident-date",
            "ev-pdf-estimate-date"} <= set(r.decision.citations)
    assert "not proof" in r.decision.explanation


def test_syn_004_not_covered(results):
    d = results["CLM-SYN-004"].decision
    assert (d.decision, d.route) == ("not_covered", "automatic") and "C-02" in d.citations


def test_syn_004_fraud_signals_still_reported(results):
    d = results["CLM-SYN-004"].decision
    assert d.fraud_score == 0.8 and len(d.fraud_signals) == 2  # D10: honest score, known false positive


@pytest.mark.parametrize("claim_id", IDS)
def test_results_match_expected_results_json(results, claim_id):
    d, exp = results[claim_id].decision, EXPECTED[claim_id]
    assert d.decision == exp["coverage_decision"] and d.route == exp["route"]
    assert set(exp["required_citations"]) <= set(d.citations)


@pytest.mark.parametrize("claim_id", IDS)
def test_every_citation_exists_in_store(results, claim_id):
    r = results[claim_id]
    assert r.decision.citations and invalid_citations(r.store, r.decision.citations) == []


@pytest.mark.parametrize("claim_id", IDS)
def test_clauses_cited_only_as_c_ids(results, claim_id):
    assert not any(c.startswith("ev-clause-") for c in results[claim_id].decision.citations)  # D11


def test_syn_001_confidence_not_lowered_by_bm25(results):
    r = results["CLM-SYN-001"]
    cited = [e.confidence for e in r.store.evidences if e.evidence_id in r.decision.citations]
    assert r.decision.confidence == min(cited) == 0.99  # the clauses (all tagged by rule) do not lower it


@pytest.mark.parametrize("claim_id", IDS)
def test_store_is_schema_valid_and_has_the_five_clauses(results, claim_id):
    store = results[claim_id].store
    validate_schema(store)
    assert {e.attributes["clause_id"] for e in store.evidences if e.source_type == "contract"
            and "clause_id" in e.attributes} == {"C-01", "C-02", "C-03", "C-04", "C-05"}


def test_every_step_has_a_timing(results):
    for r in results.values():
        assert set(STEPS) - {"form"} <= set(r.timings_ms)
        assert all(v >= 0 for v in r.timings_ms.values())
    assert "estimate" in results["CLM-SYN-001"].timings_ms and "estimate" not in results["CLM-SYN-002"].timings_ms


def test_rag_top3_is_recorded_and_agreement_is_computed_from_it(results):
    retriever = ClauseRetriever(load_clauses())
    for claim in RAW:
        r = results[claim["claim_id"]]
        query = f"{claim['incident']['type']} {claim['incident']['description']}"
        expected_top = [e.attributes["clause_id"] for e in retriever.retrieve(query, k=3)]
        assert r.rag["bm25_top3"] == expected_top and len(expected_top) <= 3
        rules = [c for c in r.decision.citations if c.startswith("C-")]
        assert r.rag["rule_clauses"] == rules
        assert r.rag["agrees"] == all(c in expected_top for c in rules)
        assert r.to_json_dict()["rag_agrees_with_rules"] == r.rag["agrees"]


def test_rag_agrees_with_rules_for_the_exclusion_case(results):
    assert results["CLM-SYN-004"].rag["agrees"] is True  # "mechanical_failure ... failure" finds C-02


def test_json_result_has_the_documented_fields(results):
    out = results["CLM-SYN-001"].to_json_dict()
    assert out["disclaimer"] == DISCLAIMER and out["claim_id"] == "CLM-SYN-001"
    assert {"decision", "evidence_store", "timings_ms", "rag", "rag_agrees_with_rules"} <= set(out)
    json.dumps(out)  # serialisable


@pytest.mark.parametrize("raw", [None, [], "claim", 42, {}, {"claim_id": "X"}, {"claim_id": "X", "incident": 3}])
def test_pipeline_never_raises_on_garbage(raw):
    r = process_claim(raw, POLICIES, SYNTHETIC)
    assert (r.decision.decision, r.decision.route) == ("undetermined", "human_review")
    assert r.decision.citations and invalid_citations(r.store, r.decision.citations) == []


def test_rag_v2_block_is_recorded_next_to_v1_and_built_from_the_store(results):
    retriever = ClauseRetriever(load_clauses())
    for claim_id, r in results.items():
        v2 = r.rag["v2"]
        assert v2["query"] == build_query_v2(r.store)
        expected_top = [e.attributes["clause_id"] for e in retriever.retrieve(v2["query"], k=3)]
        assert v2["bm25_top3"] == expected_top and v2["rule_clauses"] == r.rag["rule_clauses"]
        assert v2["agrees"] == all(c in expected_top for c in v2["rule_clauses"])
        assert r.to_json_dict()["rag_v2_agrees_with_rules"] == v2["agrees"]
        assert r.rag["query"] != v2["query"]  # v1 (type + description) is kept for comparison


def test_rag_recall_v1_vs_v2_on_the_dev_cases(results, capsys):
    """Records the before/after numbers of D38 (the dev cases are the design set, so they are optimistic)."""
    v1 = [r.rag["recall"] for r in results.values()]
    v2 = [r.rag["v2"]["recall"] for r in results.values()]
    with capsys.disabled():
        print(f"\nclause retrieval recall on dev: v1={v1} mean={sum(v1) / 4:.3f}  v2={v2} mean={sum(v2) / 4:.3f}")
    assert all(0.0 <= x <= 1.0 for x in v1 + v2)


def test_result_json_names_the_rule_that_fired(results):
    fired = {claim_id: r.to_json_dict()["rule"]["id"] for claim_id, r in results.items()}
    assert fired == {"CLM-SYN-001": 5, "CLM-SYN-002": 1, "CLM-SYN-003": 4, "CLM-SYN-004": 2}
    assert "clause C-04" in results["CLM-SYN-003"].to_json_dict()["rule"]["name"]


@pytest.mark.parametrize("claim_id", IDS)
def test_fraud_label_follows_expected_results_except_the_known_false_positive(results, claim_id):
    """D40: low / high / unknown. CLM-SYN-004 is the documented false positive (D10): score 0.8 -> high, label says low."""
    label = results[claim_id].decision.fraud_label
    if claim_id == "CLM-SYN-004":
        assert label == "high" and EXPECTED[claim_id]["fraud_risk"] == "low"
    else:
        assert label == EXPECTED[claim_id]["fraud_risk"]


# ---- photo modality (D41)

def _photo_ids(result):
    return sorted(e.evidence_id for e in result.store.evidences if e.evidence_id.startswith("ev-photo-"))


def test_dev_cases_carry_their_photo_evidences_and_decisions_do_not_change(results):
    assert _photo_ids(results["CLM-SYN-001"]) == ["ev-photo-left-side"]
    assert _photo_ids(results["CLM-SYN-002"]) == ["ev-photo-front-bumper"]
    assert _photo_ids(results["CLM-SYN-003"]) == ["ev-photo-left-side"]
    assert _photo_ids(results["CLM-SYN-004"]) == []
    assert results["CLM-SYN-001"].store.consistency.status == "consistent"
    assert results["CLM-SYN-002"].store.consistency.status == "ambiguous"  # front impact declared, front photo clear
    assert results["CLM-SYN-002"].decision.route == "human_review"


def test_photo_side_conflict_end_to_end_feeds_the_fraud_score_and_routes_to_fraud_review():
    raw = dict(RAW[0], incident=dict(RAW[0]["incident"], description="Impact on the right side while parking."))
    r = process_claim(raw, POLICIES, SYNTHETIC)
    d = r.decision
    assert (d.decision, d.route, d.fraud_score, d.fraud_label) == ("undetermined", "fraud_review", 0.4, "high")
    assert "ev-photo-left-side" in d.citations and r.store.consistency.status == "inconsistent"
    assert any("photo" in s.lower() for s in d.fraud_signals) and not any("fraud" in s.lower().replace("indicator", "") for s in d.fraud_signals)


def test_unreadable_photo_goes_to_a_human_and_is_traced(tmp_path):
    (tmp_path / "bad.svg").write_text("this is not an svg", encoding="utf-8")
    (tmp_path / "repair-estimate.txt").write_text((SYNTHETIC.parent / "sample-claim" / "repair-estimate.txt").read_text(encoding="utf-8"),
                                                  encoding="utf-8")
    raw = dict(RAW[0], attachments=["bad.svg", "repair-estimate.txt"])
    r = process_claim(raw, POLICIES, tmp_path)
    assert (r.decision.decision, r.decision.route) == ("undetermined", "human_review")
    assert any(e.state.value == "low_quality" and e.step == "vision" for e in r.decision.errors)
    assert next(t for t in r.trace if t["step"] == "vision")["status"] == "ok"


# ---- voice statement (D42, stage A: transcript engine)

def _claim_with_statement(tmp_path, text):
    import shutil
    import wave
    folder = tmp_path / "data" / "c1"
    folder.mkdir(parents=True)
    for name in ("damage-left-side.svg", "repair-estimate.txt"):
        shutil.copy(SYNTHETIC.parent / "sample-claim" / name, folder / name)
    with wave.open(str(folder / "statement.wav"), "wb") as f:
        f.setnchannels(1), f.setsampwidth(2), f.setframerate(16000)
        f.writeframes(b"\x00\x00" * 100)
    if text is not None:
        (folder / "statement.txt").write_text(text, encoding="utf-8")
    raw = dict(RAW[0], attachments=["damage-left-side.svg", "repair-estimate.txt", "statement.wav"])
    return raw, folder


def test_matching_statement_keeps_the_covered_decision_and_is_traced(tmp_path):
    raw, folder = _claim_with_statement(tmp_path, "On 17 November 2026 the impact was on the left side. It costs 1850 euros.")
    r = process_claim(raw, POLICIES, folder)
    assert (r.decision.decision, r.decision.route) == ("covered", "automatic")
    assert {"ev-audio-transcript", "ev-audio-date", "ev-audio-amount", "ev-audio-side"} <= {e.evidence_id for e in r.store.evidences}
    entry = next(t for t in r.trace if t["step"] == "audio")
    assert entry["status"] == "ok" and "ev-audio-date" in entry["output_ids"]


def test_contradicting_statement_goes_to_human_review_citing_the_audio_evidence_without_fraud_score(tmp_path):
    raw, folder = _claim_with_statement(tmp_path, "It happened on 18 November 2026 on the left side.")
    r = process_claim(raw, POLICIES, folder)
    d = r.decision
    assert (d.route, d.fraud_label, d.fraud_score) == ("human_review", "unknown", 0.0)  # speech recognition errs (D42)
    assert "ev-audio-date" in d.citations and invalid_citations(r.store, d.citations) == []
    assert all("fraud" not in s.lower().replace("indicator", "") for s in d.fraud_signals)


def test_missing_transcript_goes_to_a_human(tmp_path):
    raw, folder = _claim_with_statement(tmp_path, None)
    r = process_claim(raw, POLICIES, folder)
    assert (r.decision.decision, r.decision.route) == ("undetermined", "human_review")
    assert any(e.step == "audio" and e.state.value == "extraction_failed" for e in r.decision.errors)


def test_the_portal_helper_finds_the_transcript_and_the_wav(tmp_path):
    from vericlaim.cases import voice_statement
    raw, folder = _claim_with_statement(tmp_path, "The impact was on the left side.")
    case = process_claim(raw, POLICIES, folder).to_json_dict()
    voice = voice_statement(case, [folder])
    assert voice["transcript"] == "The impact was on the left side." and voice["engine"] == "transcript"
    assert voice["path"] == (folder / "statement.wav").resolve()
    assert voice_statement(case, [tmp_path / "elsewhere"])["path"] is None
