"""Contract RAG: loads the policy clauses (C-01..C-05) and retrieves the ones relevant to a claim.

Clauses become `ev-clause-c-0X` evidences (D11). A clause picked by an explicit rule has
confidence 1.0; a clause found by BM25 text retrieval gets its normalised BM25 score (D16).
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import NamedTuple

from rank_bm25 import BM25Okapi

from vericlaim.consistency import evidence_ids_in
from vericlaim.models import Evidence, EvidenceStore

DEFAULT_CONTRACT = (
    Path(__file__).resolve().parents[2] / "data" / "synthetic-dataset" / "contracts" / "auto-policy-synthetic.md"
)
_CLAUSE_HEADING = re.compile(r"^## Clause (C-\d{2}) - (.+)$", re.MULTILINE)
_TOKEN = re.compile(r"[a-z0-9]+")


class Clause(NamedTuple):
    """One contract clause."""

    clause_id: str
    title: str
    text: str


def parse_clauses(markdown: str) -> list[Clause]:
    """Split a contract written as `## Clause C-0X - Title` sections into clauses."""
    headings = list(_CLAUSE_HEADING.finditer(markdown))
    clauses = []
    for i, match in enumerate(headings):
        end = headings[i + 1].start() if i + 1 < len(headings) else len(markdown)
        clauses.append(Clause(match.group(1), match.group(2).strip(), markdown[match.end():end].strip()))
    return clauses


def load_clauses(path: Path = DEFAULT_CONTRACT) -> list[Clause]:
    """Read the contract file (UTF-8) and return its clauses."""
    return parse_clauses(Path(path).read_text(encoding="utf-8"))


def clause_evidence(clause: Clause, selected_by: str, confidence: float = 1.0,
                    contract_name: str = DEFAULT_CONTRACT.name) -> Evidence:
    """Build the `ev-clause-c-0X` evidence of a clause (`selected_by` = `rule:<name>` or `bm25`)."""
    return Evidence(
        evidence_id=f"ev-clause-{clause.clause_id.lower()}",
        source_type="contract",
        source_ref=f"contracts/{contract_name}#{clause.clause_id}",
        claim=f"{clause.title}: {clause.text}",
        confidence=confidence,
        attributes={"clause_id": clause.clause_id, "selected_by": selected_by},
    )


def build_query_v2(store: EvidenceStore, policy_facts: bool = False) -> str:
    """Retrieval query v2 (D38), built from facts in the EvidenceStore only: never from the decision.

    Parts, in this order: the declared incident type (underscores become spaces), the consistency issue
    sentences (evidence ids removed), and for every `ev-validation-*` evidence its state and detail.
    The free-text description and the other evidences are not used. v1 stays `type + description`.
    With `policy_facts` (D47) a policy that has a deductible above 0 adds the word "deductible", the topic of clause C-05.
    """
    parts: list[str] = []
    for ev in store.evidences:
        if ev.evidence_id == "ev-form-incident-type" and ev.attributes.get("incident_type"):
            parts.append(str(ev.attributes["incident_type"]).replace("_", " "))
    for issue in store.consistency.issues:
        for evidence_id in evidence_ids_in(issue):
            issue = issue.replace(evidence_id, "")
        parts.append(issue)
    for ev in store.evidences:
        if ev.evidence_id.startswith("ev-validation-"):
            parts.append(str(ev.attributes.get("state", "")).replace("_", " "))
            parts.append(str(ev.attributes.get("detail", "")))
    if policy_facts and any(ev.evidence_id == "ev-policy-deductible" and (ev.attributes.get("deductible_eur") or 0) > 0
                            for ev in store.evidences):
        parts.append("deductible")
    return " ".join(" ".join(p.split()) for p in parts if p.strip())


def _tokenize(text: str) -> list[str]:
    return _TOKEN.findall(text.lower())


class ClauseRetriever:
    """BM25 retrieval over clause title + text (D6)."""

    def __init__(self, clauses: list[Clause]):
        self._clauses = clauses
        self._bm25 = BM25Okapi([_tokenize(f"{c.title} {c.text}") for c in clauses])

    def retrieve(self, query: str, k: int = 2) -> list[Evidence]:
        """Top-k clauses as evidences; confidence = BM25 score divided by the best score.

        Clauses with no matching word (score <= 0) are dropped.
        """
        scores = self._bm25.get_scores(_tokenize(query))
        ranked = sorted(zip(self._clauses, scores), key=lambda p: p[1], reverse=True)[:k]
        best = ranked[0][1] if ranked else 0.0
        if best <= 0:
            return []
        return [clause_evidence(c, "bm25", round(float(s) / best, 4)) for c, s in ranked if s > 0]
