"""Compare the clause-retrieval variants on the DEV claims (D47): v1, v2, v2 + policy facts, hybrid.

For every dev claim the pipeline runs once (rules decide, as always); then each variant retrieves its top 3 clauses
and we check whether the clauses the rules cited are among them (recall) and how long retrieval takes. Variants:
  v1         BM25 on incident type + description
  v2         BM25 on the query built from the EvidenceStore (D38)
  v2+policy  v2 plus the word "deductible" when the policy has a deductible above 0
  hybrid     v2+policy query, BM25 and multilingual-e5-small merged by reciprocal rank fusion
Dev only: data/synthetic-dataset (4 claims) and the two extra statements of data/dev-audio. The held-out set is not used
and `reports/metrics.json` is not touched. Writes `reports/rag_compare.json`.   python scripts/compare_rag.py
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from vericlaim.contract_rag import ClauseRetriever, build_query_v2, load_clauses  # noqa: E402
from vericlaim.dense_rag import HybridRetriever  # noqa: E402
from vericlaim.models import Policy  # noqa: E402
from vericlaim.pipeline import RAG_TOP_K, process_claim  # noqa: E402

OUT = ROOT / "reports" / "rag_compare.json"
SETS = [(ROOT / "data" / "synthetic-dataset", None), (ROOT / "data" / "dev-audio", {"CLM-AUD-005", "CLM-AUD-006"})]
VARIANTS = ("v1", "v2", "v2+policy", "hybrid")


def dev_results():
    for folder, only in SETS:
        policies = [Policy.model_validate(p) for p in json.loads((folder / "policies.json").read_text(encoding="utf-8"))]
        for raw in json.loads((folder / "claims.json").read_text(encoding="utf-8")):
            if only is None or raw["claim_id"] in only:
                yield raw["claim_id"], process_claim(raw, policies, folder)


def main() -> int:
    clauses = load_clauses()
    bm25, hybrid = ClauseRetriever(clauses), HybridRetriever(clauses)
    started = time.perf_counter()
    hybrid.retrieve("warm up", k=1)
    warm = time.perf_counter() - started
    rows = []
    for claim_id, result in dev_results():
        decision, store = result.decision, result.store
        rule = [c for c in decision.citations if c.startswith("C-")]
        incident = next((e for e in store.evidences if e.evidence_id == "ev-form-description"), None)
        kind = next((e.attributes.get("incident_type", "") for e in store.evidences if e.evidence_id == "ev-form-incident-type"), "")
        v1 = f"{kind or ''} {incident.attributes.get('description', '') if incident else ''}".strip()
        queries = {"v1": v1, "v2": build_query_v2(store), "v2+policy": build_query_v2(store, policy_facts=True)}
        queries["hybrid"] = queries["v2+policy"]
        row = {"claim_id": claim_id, "rule_clauses": rule, "variants": {}}
        for name in VARIANTS:
            engine = hybrid if name == "hybrid" else bm25
            q = queries[name]
            started = time.perf_counter()
            top = [e.attributes["clause_id"] for e in engine.retrieve(q, k=RAG_TOP_K)] if q else []
            ms = (time.perf_counter() - started) * 1000
            found = [c for c in rule if c in top]
            row["variants"][name] = {"query": q, "top3": top, "recall": round(len(found) / len(rule), 3) if rule and q else None,
                                     "agrees": len(found) == len(rule) if rule and q else None, "ms": round(ms, 2)}
        rows.append(row)
    summary = {}
    for name in VARIANTS:
        cells = [r["variants"][name] for r in rows if r["variants"][name]["recall"] is not None]
        summary[name] = {"n_measurable": len(cells), "mean_recall": round(sum(c["recall"] for c in cells) / len(cells), 3) if cells else None,
                         "agrees": sum(c["agrees"] for c in cells), "mean_ms": round(sum(r["variants"][name]["ms"] for r in rows) / len(rows), 2)}
    report = {"set": "dev: 4 synthetic claims + CLM-AUD-005/006 (not held-out)", "top_k": RAG_TOP_K, "hybrid_load_and_first_query_seconds": round(warm, 2),
              "summary": summary, "rows": rows}
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{'variant':10} {'measurable':>10} {'mean recall':>12} {'all found':>10} {'mean ms':>8}")
    for name, s in summary.items():
        print(f"{name:10} {s['n_measurable']:>10} {s['mean_recall']!s:>12} {s['agrees']:>10} {s['mean_ms']:>8}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
