"""Tests for the contract RAG: clause parsing, BM25 retrieval and clause evidences."""
from vericlaim.contract_rag import ClauseRetriever, clause_evidence, load_clauses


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
