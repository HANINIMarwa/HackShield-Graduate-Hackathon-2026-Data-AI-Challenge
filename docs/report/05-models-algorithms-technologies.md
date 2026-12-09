# 5. Models, algorithms and technologies

## No neural model, by design

The current pipeline uses **no machine-learning model**. Every decision comes from explicit rules and simple
statistics that can be read, tested and explained (decision D23: probabilistic components may only *produce
evidence with a confidence*, they never decide). This also fits the constraints of the challenge: no API key, no
cloud, a laptop CPU. Models that are planned for later gates (speech recognition, embeddings, a reranker) are listed at the
end and are **not** part of any result in this report.

## Algorithms

| Purpose | Algorithm | Where | Why this choice |
| --- | --- | --- | --- |
| Read the repair estimate | Regular expressions on labelled lines (`Montant total TTC:`, `Date du devis:`, `Zone:` and the English equivalents); only labelled lines count, other text is ignored; conflicting values are not guessed | `extractors/estimate.py` | Deterministic and testable; ignores instructions hidden in a document (D15, D17) |
| Parse amounts and dates | Amount: `1850`, `1 850,00`, `1.850,50`, `1,850.50`; sign, exponent, zero and free text are rejected. Date: ISO or day-first `18/11/2026`; impossible dates and US order are refused | `parse_amount`, `parse_date` | Never guess a value that would change a decision |
| Read a PDF | `pypdf` text layer, no OCR; a PDF without text is `low_quality` | `extractors/estimate.py` | No heavy dependency; a scan is flagged instead of misread (D15) |
| Retrieve contract clauses | **BM25 (Okapi)** over the title and text of the five clauses; lower-cased alphanumeric tokens | `contract_rag.py` | Classical, deterministic, no model download (D6) |
| Retrieval query | v1: incident type and description. v2: incident type, consistency issues (evidence ids removed) and validation states, all taken from the EvidenceStore (D38) | `build_query_v2` | Make retrieval measurable next to the rules |
| Consistency audit | Threshold rules: amount gap above 15%, estimate dated before the incident, estimate more than 60 days after | `consistency.py` | Explainable; every issue names its evidences |
| Fraud indicators | Weighted sum of three indicators (0.4, 0.4, 0.2) capped at 1.0; threshold 0.5 (D14) | `fraud.py` | Explainable score; weights fixed before any held-out run |
| Decision | **Five ordered rules**, first match wins (see section 3) | `arbiter.py` | Deterministic, auditable, citations by construction (D5) |
| Confidence | Minimum confidence of the cited evidences (form and policy fields 1.0, labelled estimate lines 0.99, a clause chosen by a rule 1.0); below 0.6 an automatic decision goes to a human (D16) | `arbiter.py` | A documented heuristic, not a probability |
| Citation check | Set membership: an `ev-` id must be in the store; a `C-0X` id must be backed by a contract clause evidence (D11) | `evidence_store.py` | Rejects invented citations |
| Counterfactual | Search on a copy of the store: try the natural fixes of a form-versus-estimate contradiction (one, then two edits), recompute consistency and fraud, run the arbiter again, keep the smallest set that changes the outcome (D18) | `counterfactual.py` | Tells the reviewer what would change the decision |
| Evidence graph | Graph built from the result JSON (decision, rule, evidence, source), drawn as Graphviz DOT; raw line lookup restricted to the dataset folders | `evidence_graph.py` | Traceability down to the raw line (D19) |
| Orchestration | Fixed sequence; the two extractors run in parallel in daemon threads; per-step timeout of 30 s by default; every failure becomes an error state | `pipeline.py` | The coordinator is code (D24) |

## Technologies

| Technology | Version | Used for |
| --- | --- | --- |
| Python | 3.11 or newer required; developed and tested on 3.13 | everything |
| Pydantic | 2.14.4 installed (`>=2,<3`) | data contract: Claim, Policy, Evidence, EvidenceStore, Decision |
| jsonschema | 4.26.0 installed (`>=4,<5`) | checks every EvidenceStore against `contracts/evidence-store.schema.json` |
| rank_bm25 | 0.2.2 installed (`>=0.2,<0.3`) | BM25 clause retrieval |
| pypdf | 6.21.4 installed (`>=5,<7`) | text layer of PDF estimates |
| SQLite (`sqlite3`, standard library) | - | reviewer decisions of the portal |
| Streamlit | 1.68.0 (pinned) | review portal and claim page |
| pandas | 3.1.2, installed with Streamlit | tables in the portal |
| matplotlib | 3.11.2 (pinned) | pinned for the evaluation figures; not used by the code yet |
| pytest | 9.2.0 installed (`>=8`) | 273 tests in 20 files, run headless (Streamlit pages with `AppTest`) |

Everything is local and open source: no API key, no `.env` file is needed, and no data leaves the machine. Paths use
`pathlib` and files are read as UTF-8, so the same commands work on Linux and Windows.

## Reproducibility

Results are deterministic: there is no random component in the current pipeline, so the same claim always gives the
same decision (only the timings vary). The versions above are those of the development environment; `requirements.txt`
pins Streamlit and matplotlib exactly and gives ranges for the other libraries.

## Planned, not implemented

These come from `docs/decisions.md` and will be described with measured results only once built:

- speech recognition with `faster-whisper` for voice statements (D25);
- damage zone and severity from the synthetic SVG photos, and an optional photo detector on a VehiDE subset (D20);
- hybrid retrieval: BM25 plus `bge-small` embeddings and a cross-encoder reranker (D27), which needs
  `sentence-transformers` (not approved yet);
- a zero-shot claim-type router (D26) and a settlement letter from a template (D9).

In all cases such components would only add evidences with a confidence; the arbiter would stay rule-based.
