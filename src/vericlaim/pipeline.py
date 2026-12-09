"""Deterministic orchestrator: runs validation -> extractors -> EvidenceStore -> RAG,
consistency, fraud -> blind arbiter, and handles error states and routing.

The control flow is plain code; no LLM decides which steps run. Steps run one after the other (G1).
A step that fails is recorded as an error state and the claim still ends with a valid Decision.
Each step is timed (milliseconds) so latency can be reported per step.
"""
from __future__ import annotations

import functools
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Optional, TypeVar

from vericlaim.arbiter import RULES, decide_with_rule
from vericlaim.consistency import audit
from vericlaim.contract_rag import DEFAULT_CONTRACT, Clause, ClauseRetriever, build_query_v2, clause_evidence, load_clauses
from vericlaim.evidence_store import build_store, check_decision
from vericlaim.extractors.estimate import extract_estimate
from vericlaim.extractors.form import extract_form
from vericlaim.fraud import score_fraud
from vericlaim.models import Consistency, Decision, ErrorRecord, ErrorState, Evidence, EvidenceStore, Fraud, Policy
from vericlaim.validation import ValidationResult, validate_claim

DISCLAIMER = "Prototype, not a real insurance decision."
RAG_TOP_K = 3
CLAUSE_SELECTION = "rule:contract_load"  # all clauses are loaded; the arbiter's rules choose which to cite (D37)

T = TypeVar("T")


@dataclass
class PipelineResult:
    """Everything produced for one claim."""

    claim_id: str
    store: EvidenceStore
    decision: Decision
    timings_ms: dict[str, float] = field(default_factory=dict)
    rag: dict[str, Any] = field(default_factory=dict)
    counterfactual: Optional[dict[str, Any]] = None  # filled by the CLI with --explain (D18)
    rule: int = 0  # the arbiter rule that fired (a key of arbiter.RULES), used by the evidence graph (D19)

    def to_json_dict(self) -> dict[str, Any]:
        """JSON-ready result: decision, EvidenceStore, timings and the clause-retrieval check (D37)."""
        out = {
            "claim_id": self.claim_id,
            "disclaimer": DISCLAIMER,
            "decision": self.decision.model_dump(mode="json"),
            "rule": {"id": self.rule, "name": RULES[self.rule]},
            "evidence_store": self.store.to_json_dict(),
            "timings_ms": self.timings_ms,
            "rag": self.rag,
            "rag_agrees_with_rules": self.rag.get("agrees"),
            "rag_v2_agrees_with_rules": self.rag.get("v2", {}).get("agrees"),
        }
        if self.counterfactual is not None:
            out["counterfactual"] = self.counterfactual
        return out


@functools.lru_cache(maxsize=4)
def _clauses(contract_path: Path) -> tuple[Clause, ...]:
    return tuple(load_clauses(contract_path))


def _run(name: str, fn: Callable[[], T], default: T, errors: list[ErrorRecord], timings: dict[str, float],
         state: ErrorState = ErrorState.NEEDS_HUMAN_REVIEW) -> T:
    """Run one step: time it, and turn a crash into an error state plus a safe default."""
    start = time.perf_counter()
    try:
        return fn()
    except Exception as exc:  # a failing step must never stop the claim
        errors.append(ErrorRecord(state=state, step=name, detail=f"{type(exc).__name__}: {exc}"))
        return default
    finally:
        timings[name] = round((time.perf_counter() - start) * 1000, 3)


def _fallback_decision(claim_id: str) -> Decision:
    """Last-resort decision when even the arbiter could not run: a human must look at the claim."""
    return Decision(claim_id=claim_id, decision="undetermined", route="human_review", fraud_score=0.0,
                    confidence=0.0, needs_human_review=True,
                    explanation="The pipeline could not produce a decision; a human must review the claim.")


def _rag_block(retriever: ClauseRetriever, claim_text: str, decision: Decision) -> dict[str, Any]:
    """Measure BM25 against the rules (D37): are the clauses the rules cited in BM25's top 3?"""
    rule_clauses = [c for c in decision.citations if c.startswith("C-")]
    top = [e.attributes["clause_id"] for e in retriever.retrieve(claim_text, k=RAG_TOP_K)] if claim_text else []
    found = [c for c in rule_clauses if c in top]
    measurable = bool(claim_text) and bool(rule_clauses)
    return {
        "query": claim_text,
        "bm25_top3": top,
        "rule_clauses": rule_clauses,
        "recall": round(len(found) / len(rule_clauses), 3) if measurable else None,
        "agrees": len(found) == len(rule_clauses) if measurable else None,
    }


def _rag_check(retriever: ClauseRetriever, claim_text: str, store: EvidenceStore, decision: Decision) -> dict[str, Any]:
    """v1 block (query = type + description) with the v2 block (query built from the store, D38) under `v2`."""
    block = _rag_block(retriever, claim_text, decision)
    block["v2"] = _rag_block(retriever, build_query_v2(store), decision)
    return block


def process_claim(raw: Any, policies: list[Policy], base_dir: Path,
                  contract_path: Path = DEFAULT_CONTRACT) -> PipelineResult:
    """Run one raw claim through the whole pipeline and return its Decision, EvidenceStore and timings."""
    errors: list[ErrorRecord] = []
    timings: dict[str, float] = {}
    started = time.perf_counter()

    validation = _run("validation", lambda: validate_claim(raw, policies, base_dir),
                      ValidationResult(claim_id="UNKNOWN"), errors, timings)
    errors.extend(validation.errors)
    claim, evidences = validation.claim, list(validation.evidences)

    if claim is not None:
        form_ev, form_err = _run("form", lambda: extract_form(claim, validation.policy), ([], []), errors, timings,
                                 ErrorState.EXTRACTION_FAILED)
        evidences += form_ev
        errors += form_err
    if validation.estimate_path is not None:
        est_ev, est_err = _run("estimate", lambda: extract_estimate(validation.estimate_path), ([], []), errors,
                               timings, ErrorState.EXTRACTION_FAILED)
        evidences += est_ev
        errors += est_err

    clauses = _run("rag", lambda: list(_clauses(Path(contract_path))), [], errors, timings)
    evidences += [clause_evidence(c, CLAUSE_SELECTION) for c in clauses]

    consistency = _run("consistency", lambda: audit(evidences),
                       Consistency(status="ambiguous", issues=["consistency check failed"]), errors, timings)
    fraud = _run("fraud", lambda: score_fraud(evidences), Fraud(score=0.0), errors, timings)
    store = _run("store", lambda: build_store(validation.claim_id, evidences, fraud, consistency),
                 EvidenceStore(claim_id=validation.claim_id), errors, timings)

    decision, rule = _run("arbiter", lambda: decide_with_rule(store, errors),
                          (_fallback_decision(validation.claim_id), 0), errors, timings)
    decision = _run("citation_check", lambda: check_decision(store, decision), decision, errors, timings)

    claim_text = f"{claim.incident.type or ''} {claim.incident.description}".strip() if claim else ""
    rag = _run("rag_check", lambda: _rag_check(ClauseRetriever(clauses), claim_text, store, decision), {}, errors, timings)
    timings["total"] = round((time.perf_counter() - started) * 1000, 3)
    return PipelineResult(claim_id=validation.claim_id, store=store, decision=decision, timings_ms=timings, rag=rag,
                          rule=rule)
