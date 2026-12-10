# 3. Architecture and workflow

## Overview

The pipeline is a **fixed graph written in plain Python** (`src/vericlaim/pipeline.py`): no language model decides
which step runs (decision D23, `ARCHITECTURE.md`). Specialist steps read the files that match their role and write
structured **evidences** into an **EvidenceStore**. The **blind arbiter** then reads the EvidenceStore only.

```mermaid
flowchart TD
    A["Claim file<br/>claim JSON + attachments"] --> V["1 validation<br/>domain, policy, file types,<br/>repair estimate present"]
    V --> F["2a form and policy extractor"]
    V --> E["2b repair estimate extractor<br/>.txt or text PDF"]
    V --> VE["ev-validation-* evidences<br/>(one per problem found)"]
    K["2c contract clauses C-01 to C-05<br/>(contract_rag, BM25)"]

    F --> EV["Evidences collected"]
    E --> EV
    VE --> EV
    K --> EV
    EV --> CO["3a consistency audit<br/>form vs estimate"]
    EV --> FR["3b fraud indicators<br/>score 0 to 1"]
    CO --> S[("EvidenceStore<br/>evidences + consistency + fraud")]
    FR --> S
    EV --> S

    subgraph BLIND["Blind zone: only the EvidenceStore is visible"]
        S --> AR["4 blind arbiter<br/>5 rules, first match wins"]
        AR --> CC["5 citation check<br/>every citation must exist"]
    end

    CC --> D["Decision<br/>decision, route, citations,<br/>confidence, eligible amount"]
    D --> R["results/claim_id.json"]
    D --> T["traces/claim_id.jsonl"]
    D --> CF["counterfactual<br/>what would change it"]
    D --> G["evidence graph<br/>decision, rule, evidence, source line"]
    D --> P["Review portal (Streamlit)<br/>approve or override with a reason"]
```

Steps 2a and 2b are independent and run in parallel. Every step runs with a timeout (30 s by default) and a crash
guard: a failing step becomes an error state, is recorded, and the claim still ends with a valid decision.

## Components

| Step | Module | Reads | Writes | Error states it can raise |
| --- | --- | --- | --- | --- |
| 1 Validation | `validation.py` | raw claim, policies | `ev-validation-*` evidences, claim, policy, estimate path | `invalid_input` (bad data, other domain, unknown policy, unsupported file), `needs_human_review` (no estimate) |
| 2a Form and policy | `extractors/form.py` | claim, policy | `ev-form-*` (date, type, amount, description), `ev-policy-*` (period, coverage, deductible); confidence 1.0 | `extraction_failed` (type or amount missing) |
| 2b Repair estimate | `extractors/estimate.py` | `.txt` or text `.pdf` | `ev-pdf-estimate-amount`, `-date`, `-zone`; confidence 0.99 | `invalid_input`, `low_quality` (empty, no text layer, unreadable PDF), `extraction_failed` (missing, unparsable or conflicting value) |
| 2c Clauses | `contract_rag.py` | contract file | `ev-clause-c-0X` evidences; BM25 ranking recorded per claim | - |
| 3a Consistency | `consistency.py` | evidences | `consistent` / `ambiguous` / `inconsistent` + issue sentences | - |
| 3b Fraud | `fraud.py` | evidences | score 0 to 1 + indicator sentences | - |
| EvidenceStore | `models.py`, `evidence_store.py` | evidences | typed store, checked against `contracts/evidence-store.schema.json` | duplicate id rejected |
| 4 Arbiter | `arbiter.py` | EvidenceStore only | Decision, and which rule fired | falls back to `undetermined` / `human_review` |
| 5 Citation check | `evidence_store.py` | store, Decision | the same Decision, or a rejected copy | `citation_invalid` |
| Explanations | `counterfactual.py`, `evidence_graph.py` | store, Decision, result JSON | sentence, graph | - |
| Interfaces | `cli.py`, `app/`, `portal_ui.py`, `review_store.py` | results | printed output, JSON, Streamlit pages, SQLite reviews | - |

Error states follow `ARCHITECTURE.md` (`invalid_input`, `low_quality`, `extraction_failed`, `citation_invalid`,
`needs_human_review`) plus `agent_timeout` for a step that exceeds its time limit (D24).

## The data contract: the EvidenceStore

Each evidence is a small structured fact: `evidence_id` (`ev-...`), `source_type` (`form`, `pdf`, `contract`, ...),
`source_ref` (the exact field or line it came from), `claim` (a sentence), `confidence` (0 to 1) and `attributes`
(the values). The store also holds the fraud block and the consistency block. The Pydantic models in `models.py`
match `contracts/evidence-store.schema.json` and a test validates every store against that schema.

Citations follow decision D11: a decision cites evidences by id (`ev-form-incident-date`) and clauses as `C-0X`;
a `C-0X` is valid only if a contract clause evidence with that `clause_id` is in the store.

## The blind arbiter

The arbiter is a list of five rules; the first that matches decides (`docs/decisions.md`, "Arbiter rules").

```mermaid
flowchart TD
    S["EvidenceStore + error states"] --> R1{"1 required evidence missing,<br/>or a validation / error state?"}
    R1 -->|yes| D1["undetermined / human_review<br/>cites C-03"]
    R1 -->|no| R2{"2 incident type not covered<br/>by the policy?"}
    R2 -->|yes| D2["not_covered / automatic<br/>cites C-02"]
    R2 -->|no| R3{"3 incident date outside<br/>the policy period?"}
    R3 -->|"estimate consistent"| D3a["not_covered / automatic<br/>cites C-01"]
    R3 -->|"estimate contradicts"| D3b["undetermined / human_review<br/>cites C-01"]
    R3 -->|no| R4{"4 inconsistent evidences<br/>or fraud score at least 0.5?"}
    R4 -->|yes| D4["undetermined / fraud_review<br/>cites C-01, C-04 and the evidences of each issue"]
    R4 -->|no| D5["5 covered / automatic<br/>estimate minus deductible<br/>cites C-01, C-05"]
```

After the rules, two safeguards apply: citations are checked against the store (a missing one withholds the decision),
and an automatic decision whose confidence is below 0.6 goes to `human_review`. The arbiter never raises: any
unexpected failure becomes `undetermined` / `human_review`.

Why the arbiter is *blind*: it imports no extractor and no file-access module, and never calls `open()`
(`tests/test_arbiter_isolation.py`); `test_arbiter_runs_without_raw_files` runs it with file reads disabled.

## Fraud indicators and consistency (fixed before any held-out run, D14)

| Indicator | Weight |
| --- | --- |
| declared amount and estimate amount differ by more than 15% | 0.4 |
| estimate dated before the incident | 0.4 |
| estimate dated more than 30 days after the incident | 0.2 |

The score is the sum, capped at 1.0; the review threshold is 0.5. A high amount alone is not an indicator. Indicator
sentences start with "Indicator:" and never state fraud as a fact (clause C-04; a test checks it). The consistency
audit uses the same 15% tolerance and marks an estimate more than 60 days late as `ambiguous` (decision D13).

## Traceability

- **Citations:** every decision lists the evidences and clauses it rests on; the validator rejects any that is absent.
- **Evidence graph:** on the claim page, each citation can be followed as decision, rule, evidence, source line (for
  example `ev-pdf-estimate-amount` leads to line 5 of `repair-estimate.txt`). The lookup is display-only; the arbiter
  never reads raw files.
- **Counterfactual:** the smallest set of fixes that changes the outcome. For CLM-SYN-003, fixing only the estimate date
  or only the declared amount lowers the fraud score from 0.80 to 0.40 and keeps `fraud_review`; fixing both gives
  `covered` / `automatic`.
- **Traces:** `traces/<claim_id>.jsonl` has one line per step (status, duration, evidences produced, summary).

## Workflow for one claim

1. The claim is validated; each problem becomes an error state and an `ev-validation-*` evidence.
2. The form and the estimate are read (in parallel); the five contract clauses are loaded.
3. Consistency and fraud indicators are computed from the evidences and stored.
4. The arbiter decides from the store alone; the citations are checked.
5. The result, the trace and the counterfactual are written; claims routed to a human appear in the review queue.
6. A reviewer approves or overrides with a reason; both outcomes are kept.

## Processing time

Each step takes well under a millisecond to a few milliseconds. The four development claims took **6.2, 7.2, 12.5 and
10.5 ms in total** (CLM-SYN-001 to 004), from one run of `python -m vericlaim.cli --all` on a laptop CPU (the
`timings_ms.total` field of `results/CLM-SYN-00X.json`). These are single runs, not an average; the mean and p95
over the held-out set are in section 12.

## Extensions on the same store

Photo evidence (D41), voice evidence (D42), the fraud-ring check (D44), the settlement letter (D39) and the evaluation
dashboard (D29) are built. The photo, voice and ring steps add evidences to the same store and do not change the
arbiter's blindness. Hybrid retrieval (BM25 plus embeddings) was measured on the development claims and not kept (D47).
