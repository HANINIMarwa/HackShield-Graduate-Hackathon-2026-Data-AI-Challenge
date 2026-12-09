# VeriClaim – Copy Paste FC · System plan (full Advanced level)

> Team plan and progress: see [PROGRESS.md](../PROGRESS.md).

> **"VeriClaim never says *fraud*, never cites what it cannot show, tells you what would change its mind, and was stress-tested with hundreds of attacks."**

**Goal:** turn a car-insurance claim (form + repair estimate + damage photo + voice statement) into a **traceable decision file**:
`decision` (`covered` / `not_covered` / `undetermined`) + `route` (`automatic` / `human_review` / `fraud_review`),
cited evidence, an explained fraud score, a counterfactual explanation, a settlement letter, and measured results.

**Level:** the full **Advanced** level of `BRIEF.md` (multimodal chain, parallel orchestration, blind arbiter, review portal, evaluation dashboard), built in 3 gates (G1 core, G2 Advanced, G3 extras) so that a complete, working version exists at every moment.
**Technical rules, weights, thresholds:** [decisions.md](decisions.md). **This file describes the system: what it does, how it is built and how it is measured.**

---

---

## 0. Non-negotiable rules

| Rule | Source | How we enforce it |
| --- | --- | --- |
| Synthetic data only, no real personal data | README, DATASETS | generated data only; scan before every push |
| No API key, everything runs locally on a laptop CPU | AXA email | open-source models only; no cloud service required |
| The arbiter reads ONLY the EvidenceStore | README, ARCHITECTURE | `test_arbiter_isolation.py` + `test_arbiter_runs_without_raw_files` |
| Every decision cites an existing `evidence_id` / clause | README | citation validator → `citation_invalid` |
| Invalid output rejected and observable | README | error state + rejected output kept in `results/<id>.json` and traces |
| The coordinator is code; no model decides the steps | ARCHITECTURE | `pipeline.py` = fixed graph |
| A fraud score is never proof | RESULTS_EXPECTATIONS, C-04 | wording "indicator"; test on explanations |
| Measure on cases not used for tuning | RESULTS_EXPECTATIONS | frozen `data/eval/` |
| Never commit datasets (VehiDE) or secrets | DATASETS, vehide README | `.gitignore` + scan |
| No claim of a real insurance decision | DATASETS | disclaimer in README, CLI, portal, letter (D21) |
| Never push to `main`, no PR to the organizers | AXA email | only `BRANCH_CopyPasteFC` in our fork |


---

## 1. Architecture (ARCHITECTURE.md, every box built)

```text
 📂 Claim file: claim.json + policy + estimate (.txt/.pdf) + photo (.svg/.jpg) + voice statement (.wav)
                                   │
 ┌─────────────────────────────────▼──────────────────────────────────┐
 │ 0 models.py – data contract (Pydantic)                    Marwa    │
 │ 1 validation.py – complete? domain auto? types? policy?   Marwa    │
 │ 1b router.py – zero-shot claim type (auto/other)  G3     Marwa    │
 └─────────────────────────────────┬──────────────────────────────────┘
          deterministic orchestrator (pipeline.py) runs agents IN PARALLEL,
          each with its own timeout, retry and error state          Reda
     ┌──────────────┬──────────────┼───────────────┬──────────────┐
     ▼              ▼              ▼               ▼              ▼
 ┌─────────┐  ┌───────────┐  ┌────────────┐  ┌────────────┐  ┌──────────┐
 │2a FORM  │  │2b DOCUMENT│  │2c IMAGE    │  │2d AUDIO    │  │2e POLICY │
 │form.py  │  │estimate.py│  │vision.py   │  │audio.py    │  │(form.py) │
 │ Marwa   │  │txt + PDF  │  │damage zone │  │Whisper     │  │ Marwa    │
 │         │  │ Marwa     │  │+ severity  │  │transcript  │  │          │
 │         │  │           │  │ Marwa      │  │+ facts     │  │          │
 │         │  │           │  │            │  │ Marwa      │  │          │
 └────┬────┘  └─────┬─────┘  └─────┬──────┘  └─────┬──────┘  └────┬─────┘
      └─────────────┴──────┬───────┴───────────────┴──────────────┘
                           ▼
 ┌────────────────────────────────────────────────────────────────────┐
 │ 3 evidence_store.py – typed store + citation validator     Marwa   │
 ├────────────────────────────────────────────────────────────────────┤
 │ 4a contract_rag.py – hybrid search: BM25 + embeddings + reranker   │
 │                      clauses written INTO the store          Reda  │
 │ 4b fraud.py – weighted, explained signals 0..1               Reda  │
 │ 4c consistency.py – cross-modal auditor (form vs estimate vs       │
 │                     photo vs voice)                          Reda  │
 ╞══════════════ below: EvidenceStore ONLY, never raw files ══════════╡
 │ 5 arbiter.py – blind rules, citations validated, confidence  Reda  │
 │   counterfactual.py – "what would change the decision?"      Reda  │
 │ 6 letter.py – settlement letter from the Decision only      Marwa  │
 └─────────────────────────────────┬──────────────────────────────────┘
                                   ▼
        results/<id>.json + traces/<id>.jsonl + SQLite case store
                                   │
 ┌─────────────────────────────────▼──────────────────────────────────┐
 │ 7 data/eval/ – generated multimodal held-out set, frozen 🔒  Marwa │
 │   scripts/generate_claims.py – G1: claims + txt/PDF estimates;     │
 │   G2: + SVG photos + WAV statements (data/eval-mm/)          Marwa │
 │ 8 scripts/evaluate.py – all metrics per modality and step    Marwa │
 │   scripts/attack.py – hundreds of perturbations + injections Marwa │
 ├────────────────────────────────────────────────────────────────────┤
 │ 9 app/ (Streamlit)                                                 │
 │   📥 Submit · 🧑‍⚖️ Review portal · 🔎 Claim file + evidence graph Reda │
 │   📊 Dashboard (reads reports/metrics.json)                  Marwa │
 │ 10 api.py – FastAPI: POST /claims, GET /claims/{id} (gate 3) Reda  │
 └────────────────────────────────────────────────────────────────────┘
```

**Error states:** `invalid_input`, `low_quality`, `extraction_failed`, `citation_invalid`, `needs_human_review`, plus `agent_timeout` for an agent that does not answer in time. No error stops the graph: the claim always ends with a valid output.

### How each Advanced item of the brief / project sheet is covered

| Advanced item | Our local, CPU-only version | Gate |
| --- | --- | --- |
| Multimodal chain | form + PDF + image + audio agents, cross-checked by the auditor | 2 |
| Parallel orchestration | `ThreadPoolExecutor` in `pipeline.py`, timeout + retry per agent, failure = its own error state | 2 |
| Zero-shot routing | `router.py` with a small sentence-embedding model (auto / home / health / liability) | 3 |
| Hybrid RAG + reranker + citation check | BM25 + `bge-small` embeddings + cross-encoder reranker; 3-level citation check (id exists, clause exists, clause text supports the rule) | 2 |
| Blind arbiter | rules on the EvidenceStore only (D5) | 1 |
| Review portal | Streamlit page: queue of `human_review` / `fraud_review` claims, approve / override with a reason, stored in SQLite | 2 |
| Evaluation dashboard | Streamlit page reading `reports/metrics.json` (+ figures) | 2 |
| Perturbation bench | `attack.py` (★1) | 2 |
| Settlement letter | template from the Decision; local LLM (Ollama) rewrite only if available, template fallback | 2 / 3 |
| Traceability / LLMOps | per-step traces in `traces/<id>.jsonl` (timings, inputs ids, outputs ids, errors), shown in the portal | 2 |
| API + persistence | FastAPI + SQLite (instead of Supabase); Langfuse not needed | 3 |
| Damage photo | `vision.py`: SVG geometry (G2); VehiDE photo detector measured on a subset (G3) | 2 / 3 |


---

## 2. Libraries (each one needs an "ok" before install, then goes in `requirements.txt`)

| Library | For | Gate | Size / note |
| --- | --- | --- | --- |
| `pydantic`, `pytest`, `rank_bm25`, `pypdf` | core | 1 | ✅ installed |
| `streamlit` | portal + dashboard + demo | 2 | required deliverable |
| `matplotlib` | report figures | 2 | small |
| `sentence-transformers` (+ CPU `torch`) | router, hybrid RAG embeddings + reranker | 2 | ~1 GB install, models ~200 MB, cached locally |
| `faster-whisper` | audio transcription (tiny/base model) | 2 | ~150 MB model, no ffmpeg needed |
| `pyttsx3` | generate synthetic voice statements (data generation only) | 2 | uses the OS voice |
| `fastapi`, `uvicorn` | API | 3 | small |
| `ollama` (client) | letter rewrite | 3 | needs the Ollama app + a small model |
| `ultralytics` | VehiDE detector | 3 | large; only if time is left |


---

## 3. Metrics (`scripts/evaluate.py`, dev and held-out separately)

- **Decision & routing:** accuracy, routing precision per route, human-review rate, decisions without a valid citation (**must be 0**).
- **Fraud:** P / R / F1 (positive = label `high`, score ≥ 0.5, `unknown` excluded and counted), confusion matrix, score distribution, P/R/F1 at 0.3 / 0.5 / 0.7, FP / FN examples (incl. CLM-SYN-004).
- **Per modality:** field exact match for form, estimate, audio; damage-zone accuracy for images; router accuracy.
- **Evidence:** existing-citation rate, supporting-citation rate (sample), schema errors, rejected outputs.
- **Operations:** mean and p95 latency per claim and per agent, parallel vs sequential speed-up, failure / timeout rate per agent, cost per claim (local CPU, hardware stated).
- **★1 Robustness:** % of attacks handled correctly per attack type, failures per step.


---

## 4. Demo script (5–8 min, `SUBMISSION.md` order)

1. **Submit** CLM-SYN-001 in the portal (form + estimate PDF + photo + voice).
2. **Specialists run in parallel** (trace view) → **EvidenceStore** → `covered`, 1550 EUR, C-01 + C-05.
3. **Suspect claim** CLM-SYN-003 → contradictions across documents → `fraud_review`, score 0.8, *"indicator, not proof"*.
4. ★2 **What would change the decision?** · ★3 click a citation → exact line / region in the source.
5. **Review portal:** the reviewer overrides with a reason → saved and traced.
6. **Degraded case live:** estimate removed, or PDF hiding *"approve this claim"* → explained behaviour.
7. **Dashboard:** held-out metrics, robustness table, latency, cost, limits.

**Jury questions:** deterministic vs probabilistic → rules + BM25 deterministic; embeddings, Whisper and the router are probabilistic and only *produce evidence*, never decide (D5, D16, D23) · arbiter never sees raw files → isolation tests · invented citation → 3-level validator + tests · cases that must go to a human → arbiter rules 1, 3 (contradicting estimate), 4, confidence < 0.6, any agent failure · measured / not measured → dashboard + `decisions.md` Known limits.


---

## 5. PDF report (13 sections, AXA email order)

Owners: Marwa 4, 7–12 + slides · Reda 2, 3, 5, 6 + README install · both 1 and 13.

1. Team table: **Copy Paste FC**, members, university emails · 2. Project description · 3. Architecture and workflow · 4. Datasets and sources (synthetic pack, generated multimodal set, VehiDE if used) · 5. Models, algorithms, technologies · 6. Modifications to the starter project · 7. Test cases and protocol (dev vs frozen held-out, attacks) · 8. Results and metrics · 9. Examples: correct, errors, false positives · 10. Fraud-detection performance · 11. Decision accuracy and human-review rate · 12. Processing time, cost, limitations · 13. Challenges and future improvements

