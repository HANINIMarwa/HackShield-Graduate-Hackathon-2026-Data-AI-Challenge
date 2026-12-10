"""Tests for the contract RAG: clause parsing, BM25 retrieval and clause evidences."""
from vericlaim.contract_rag import ClauseRetriever, build_query_v2, clause_evidence, load_clauses
from vericlaim.models import Consistency, Evidence, EvidenceStore


def test_parses_five_clauses():
    clauses = load_clauses()
    assert [c.clause_id for c in clauses] == ["C-01", "C-02", "C-03", "C-04", "C-05"]
    assert clauses[1].title == "Mechanical failure"
    assert "excluded" in clauses[1].text


def test_mechanical_failure_retrieves_c02():
    hits = ClauseRetriever(load_clauses()).retrieve("mechanical failure engine breakdown", k=1)
    assert hits[0].attributes["clause_id"] == "C-02"
    assert hits[0].attributes["selected_by"] == "bm25"


def test_missing_evidence_retrieves_c03():
    hits = ClauseRetriever(load_clauses()).retrieve("missing evidence of the damage", k=1)
    assert hits[0].attributes["clause_id"] == "C-03"


def test_rule_selected_clause_has_confidence_1():
    clause = load_clauses()[3]
    ev = clause_evidence(clause, selected_by="rule:fraud_review")
    assert ev.confidence == 1.0
    assert ev.evidence_id == "ev-clause-c-04"
    assert ev.source_type == "contract"
    assert ev.source_ref.endswith("#C-04")
    assert ev.attributes == {"clause_id": "C-04", "selected_by": "rule:fraud_review"}


def test_bm25_confidence_is_normalised_to_0_1():
    hits = ClauseRetriever(load_clauses()).retrieve("deductible repair amount", k=3)
    assert hits[0].confidence == 1.0
    assert all(0 <= h.confidence <= 1 for h in hits)


def test_query_without_known_words_returns_nothing():
    assert ClauseRetriever(load_clauses()).retrieve("zzzz qqqq", k=2) == []


# ---------------------------------------------------------------- query v2 (D38): built from store facts only


def _ev(evidence_id, source_type="form", **attributes):
    return Evidence(evidence_id=evidence_id, source_type=source_type, claim="some text", confidence=1.0,
                    attributes=attributes)


def _store(evidences=(), issues=()):
    return EvidenceStore(claim_id="CLM-X", evidences=list(evidences),
                         consistency=Consistency(status="inconsistent" if issues else "consistent", issues=list(issues)))


def test_query_v2_uses_incident_type_with_spaces():
    store = _store([_ev("ev-form-incident-type", incident_type="mechanical_failure")])
    assert build_query_v2(store) == "mechanical failure"


def test_query_v2_adds_consistency_issues_without_evidence_ids():
    issue = "Estimate dated 2026-11-18 (ev-pdf-estimate-date) is before the incident date 2026-11-25 (ev-form-incident-date)."
    query = build_query_v2(_store([_ev("ev-form-incident-type", incident_type="collision")], [issue]))
    assert query.startswith("collision ") and "before the incident date" in query
    assert "ev-" not in query and "ev-pdf-estimate-date" not in query


def test_query_v2_adds_validation_states_and_details():
    validation = _ev("ev-validation-missing-estimate", state="needs_human_review", detail="repair estimate missing")
    query = build_query_v2(_store([validation]))
    assert "needs human review" in query and "repair estimate missing" in query


def test_query_v2_ignores_the_free_text_description_and_other_evidences():
    base = [_ev("ev-form-incident-type", incident_type="collision")]
    noisy = base + [_ev("ev-form-description", description="deductible theft glass fraud"),
                    _ev("ev-form-amount", amount_eur=9800)]
    assert build_query_v2(_store(noisy)) == build_query_v2(_store(base)) == "collision"


def test_query_v2_is_empty_without_facts_and_deterministic():
    assert build_query_v2(_store()) == ""
    store = _store([_ev("ev-form-incident-type", incident_type="collision")], ["a b c"])
    assert build_query_v2(store) == build_query_v2(store)


def _store_with_deductible(amount):
    return EvidenceStore(claim_id="X", evidences=[Evidence(
        evidence_id="ev-policy-deductible", source_type="form", source_ref="policies.json", claim="deductible",
        attributes={"deductible_eur": amount}, confidence=1.0)], consistency=Consistency(status="consistent", issues=[]), validation=[])


def test_query_v2_policy_facts_add_deductible_only_when_positive():
    assert "deductible" in build_query_v2(_store_with_deductible(300), policy_facts=True)
    assert "deductible" not in build_query_v2(_store_with_deductible(0), policy_facts=True)
    assert "deductible" not in build_query_v2(_store_with_deductible(300))  # default query (D38) is unchanged


def test_hybrid_fusion_prefers_a_clause_both_rankings_like(monkeypatch):
    """Reciprocal rank fusion with a stub encoder (no model download): the clause ranked well twice wins."""
    import numpy as np

    from vericlaim import dense_rag
    clauses = load_clauses()

    def fake_embed(texts, prefix):
        vectors = np.zeros((len(texts), 5))
        for row, text in enumerate(texts):
            hit = 1 if prefix == "query: " else next((i for i, c in enumerate(clauses) if c.title in text), 0)
            vectors[row, hit if prefix == "passage: " else 1] = 1.0  # the query vector points at clause index 1 (C-02)
        return vectors
    monkeypatch.setattr(dense_rag, "embed", fake_embed)
    hits = dense_rag.HybridRetriever(clauses).retrieve("mechanical failure engine breakdown", k=2)
    assert hits[0].attributes["clause_id"] == "C-02" and hits[0].confidence == 1.0
    assert hits[0].attributes["selected_by"] == "hybrid"
    assert dense_rag.HybridRetriever(clauses).retrieve("   ") == []
