# VeriClaim – Copy Paste FC · Master plan (full Advanced level)

> **"VeriClaim never says *fraud*, never cites what it cannot show, tells you what would change its mind, and was stress-tested with hundreds of attacks."**

**Goal:** turn a car-insurance claim (form + repair estimate + damage photo + voice statement) into a **traceable decision file**:
`decision` (`covered` / `not_covered` / `undetermined`) + `route` (`automatic` / `human_review` / `fraud_review`),
cited evidence, an explained fraud score, a counterfactual explanation, a settlement letter, and measured results.

**Level:** the full **Advanced** level of `BRIEF.md` (multimodal chain, parallel orchestration, blind arbiter, review portal, evaluation dashboard), built in 3 gates so that a complete, working version exists at every moment.
**Technical rules, weights, thresholds:** [decisions.md](decisions.md). **This file = what we build, who, when, and how we prove it.**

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

## 2. Three gates (never skip one)

| Gate | When | What must be true | If late |
| --- | --- | --- | --- |
| **G1 Core** | Thu 08:00 | form + estimate + store + RAG (BM25) + fraud + consistency + blind arbiter + CLI; **4 synthetic cases pass**; v0 pushed | stop everything else until G1 is green |
| **G2 Advanced** | Marwa's items by Thu 15:30 (**feature freeze**); Reda's items by the Fri 00:00 checkpoint (his first slot after G1 is Thu 16:30) | Marwa: evaluate + attack bench, dashboard, vision (SVG), letter, audio · Reda: parallel orchestrator + traces, review portal + claim file (★3), counterfactual (★2), cross-modal consistency, hybrid RAG | drop the item, keep it in "future improvements" |
| **G3 Extras** | until Fri 08:00, only if G2 green | Marwa: router, VehiDE detector · Reda: FastAPI, Ollama letter | skip without regret |

---

## 3. Timeline (Moroccan time)

| When | Who | What | Expected result |
| --- | --- | --- | --- |
| **Wed** 12:00–14:00 | Marwa | models (**push 12:45**) → form → estimate (txt+PDF) → validation → evidence store | data side of G1 |
| Wed 12:00–20:00 | Reda | contract_rag (BM25) → consistency → fraud → arbiter skeleton | reasoning side of G1 |
| Wed 20:00–Thu 02:00 | Marwa | generate_claims.py (claims + .txt / text-PDF estimates) → `data/eval/` frozen 🔒 → evaluate.py skeleton → attack.py v1 (written, not run) | test set locked |
| **Thu** 02:30–08:00 | Reda | arbiter complete → pipeline (sequential) + CLI → **G1: 4 cases pass, v0 pushed** | ✅ G1 |
| Thu 08:00–09:00 | Claude alone | top "Next" item of PROGRESS.md, push only if tests pass | |
| Thu 09:00–15:30 | Marwa | G2: evaluate complete + ★1 attack bench run → dashboard page → SVG generation + vision → letter → WAV generation + audio | real numbers 📊 |
| **Thu 15:30–16:30** | both | sync · G1 + Marwa's G2 check · **FEATURE FREEZE 🧊** (no new item; Reda's listed G2 items continue) | |
| Thu 16:30–20:30 | Reda | G2: parallel orchestrator + traces → review portal + claim file (★3) → ★2 counterfactual | demo ready |
| Thu 20:30–Fri 00:00 | Marwa | README · PDF report draft · slides draft | |
| **Fri** 00:00–00:30 | both | **checkpoint: complete version pushed** 🛡️ | safe if "midnight" = Thursday |
| Fri 01:15–08:00 | Reda | G2: cross-modal consistency → hybrid RAG · G3 if green · **v1 pushed by 08:00** | |
| Fri 09:00–12:00 | Reda at university · Marwa rest | small fixes only | |
| Fri 13:00–22:30 | both | final report · slides · rehearse demo · final checks · **FINAL PUSH 22:30** 🏁 | |

---

## 4. Checklists (top to bottom; done = its test passes)

Hours: Marwa ~18 h of shifts, Reda ~24 h.

### Marwa – data, perception, evaluation, dashboard

**G1**
- [ ] `models.py` · Done when: `test_models.py::test_expected_evidence_store_loads`
- [ ] `extractors/form.py` (form + policy) · Done when: `test_form_extractor.py::test_syn_001_form_evidences`
- [ ] `extractors/estimate.py` (txt + text PDF) · Done when: `test_estimate_extractor.py::test_reads_same_fields_from_pdf`
- [ ] `validation.py` · Done when: `test_validation.py::test_syn_002_missing_estimate_flags_human_review`
- [ ] `evidence_store.py` + citation validator · Done when: `test_evidence_store.py::test_rejects_unknown_clause_id`
- [ ] `scripts/generate_claims.py` (claims + .txt and text-PDF estimates only) · Done when: `test_generate_claims.py::test_generated_claim_is_valid`
- [ ] `data/eval/` (written alone, frozen) · Done when: `test_eval_set.py::test_eval_set_matches_frozen_hashes`

**G2 (in this order)**
1. [ ] `scripts/evaluate.py` + ★1 `scripts/attack.py` · Done when: `test_evaluate.py::test_fraud_metrics_exclude_unknown_labels`, `test_attack.py::test_pdf_prompt_injection_is_ignored`
2. [ ] Dashboard page `app/pages/dashboard.py` (reads `reports/metrics.json`) · Done when: `test_app.py::test_dashboard_reads_metrics`
3. [ ] SVG generation in `generate_claims.py` + `extractors/vision.py` (SVG geometry) · Done when: `test_vision.py::test_left_side_image_detects_left_damage`
4. [ ] `letter.py` (template) · Done when: `test_letter.py::test_letter_cites_decision`
5. [ ] WAV generation in `generate_claims.py` + `extractors/audio.py` (Whisper) · Done when: `test_audio.py::test_statement_wav_gives_incident_date`

The multimodal held-out claims (SVG + WAV) go in a separate set `data/eval-mm/`, frozen with its own `FROZEN.sha256` before Reda's cross-modal consistency (G2 item 4); the G1 set `data/eval/` is never modified.

**G3 (only if G2 green)**
- [ ] `router.py` (zero-shot claim type) · Done when: `test_router.py::test_auto_claim_routed_to_auto`
- [ ] VehiDE photo detector, measured on a subset · Done when: numbers in `reports/vision_metrics.json`

**Report:** sections 4, 7–12 + slides · README results + metrics.

### Reda – reasoning, orchestration, product

**G1**
- [ ] `contract_rag.py` (BM25) · Done when: `test_contract_rag.py::test_mechanical_failure_retrieves_c02`
- [ ] `consistency.py` · Done when: `test_consistency.py::test_syn_003_two_issues`
- [ ] `fraud.py` · Done when: `test_fraud.py::test_high_amount_alone_is_not_a_signal`
- [ ] `arbiter.py` · Done when: `test_arbiter.py::test_arbiter_runs_without_raw_files`
- [ ] `pipeline.py` (sequential) + `cli.py` · Done when: `test_pipeline_cases.py` (4 cases) **= G1**

**G2 (in this order)**
1. [ ] `pipeline.py` parallel + timeouts + traces · Done when: `test_pipeline_parallel.py::test_slow_agent_times_out_and_claim_still_decided`
2. [ ] Review portal + claim file page with ★3 evidence graph (`app/`) · Done when: `test_review_store.py::test_override_is_saved_with_reason`
3. [ ] ★2 `counterfactual.py` · Done when: `test_counterfactual.py::test_syn_003_estimate_date_flip_changes_route`
4. [ ] Cross-modal consistency (photo / voice vs form) · Done when: `test_consistency.py::test_photo_side_contradicts_declared_side`
5. [ ] Hybrid RAG (embeddings + reranker) · Done when: `test_contract_rag.py::test_hybrid_beats_or_equals_bm25_on_clause_queries`

**G3 (only if G2 green)**
- [ ] `api.py` (FastAPI) · Done when: `test_api.py::test_post_claim_returns_decision`
- [ ] Ollama letter rewrite with template fallback · Done when: `test_letter.py::test_falls_back_without_ollama`

**Report:** sections 2, 3, 5, 6 · README install/run + architecture.

### Both
- [ ] `/handoff` at the end of every shift (PROGRESS.md + MODIFICATIONS.md)
- [ ] README results table: 4 synthetic cases, expected vs obtained
- [ ] `docs/decisions.md`: protocol, results, known limits, latency, cost
- [ ] Report sections 1 and 13 · demo rehearsed

The full test list per file is in [decisions.md](decisions.md#test-catalogue-acceptance-tests-per-file).

---

## 5. Libraries (each one needs an "ok" before install, then goes in `requirements.txt`)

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

## 6. Metrics (`scripts/evaluate.py`, dev and held-out separately)

- **Decision & routing:** accuracy, routing precision per route, human-review rate, decisions without a valid citation (**must be 0**).
- **Fraud:** P / R / F1 (positive = label `high`, score ≥ 0.5, `unknown` excluded and counted), confusion matrix, score distribution, P/R/F1 at 0.3 / 0.5 / 0.7, FP / FN examples (incl. CLM-SYN-004).
- **Per modality:** field exact match for form, estimate, audio; damage-zone accuracy for images; router accuracy.
- **Evidence:** existing-citation rate, supporting-citation rate (sample), schema errors, rejected outputs.
- **Operations:** mean and p95 latency per claim and per agent, parallel vs sequential speed-up, failure / timeout rate per agent, cost per claim (local CPU, hardware stated).
- **★1 Robustness:** % of attacks handled correctly per attack type, failures per step.

---

## 7. Demo script (5–8 min, `SUBMISSION.md` order)

1. **Submit** CLM-SYN-001 in the portal (form + estimate PDF + photo + voice).
2. **Specialists run in parallel** (trace view) → **EvidenceStore** → `covered`, 1550 EUR, C-01 + C-05.
3. **Suspect claim** CLM-SYN-003 → contradictions across documents → `fraud_review`, score 0.8, *"indicator, not proof"*.
4. ★2 **What would change the decision?** · ★3 click a citation → exact line / region in the source.
5. **Review portal:** the reviewer overrides with a reason → saved and traced.
6. **Degraded case live:** estimate removed, or PDF hiding *"approve this claim"* → explained behaviour.
7. **Dashboard:** held-out metrics, robustness table, latency, cost, limits.

**Jury questions:** deterministic vs probabilistic → rules + BM25 deterministic; embeddings, Whisper and the router are probabilistic and only *produce evidence*, never decide (D5, D16, D23) · arbiter never sees raw files → isolation tests · invented citation → 3-level validator + tests · cases that must go to a human → arbiter rules 1, 3 (contradicting estimate), 4, confidence < 0.6, any agent failure · measured / not measured → dashboard + `decisions.md` Known limits.

---

## 8. PDF report (13 sections, AXA email order)

Owners: Marwa 4, 7–12 + slides · Reda 2, 3, 5, 6 + README install · both 1 and 13.

1. Team table: **Copy Paste FC**, members, university emails · 2. Project description · 3. Architecture and workflow · 4. Datasets and sources (synthetic pack, generated multimodal set, VehiDE if used) · 5. Models, algorithms, technologies · 6. Modifications to the starter project · 7. Test cases and protocol (dev vs frozen held-out, attacks) · 8. Results and metrics · 9. Examples: correct, errors, false positives · 10. Fraud-detection performance · 11. Decision accuracy and human-review rate · 12. Processing time, cost, limitations · 13. Challenges and future improvements

---

## 9. Before the final push (Fri)

- [ ] Fresh clone on the other laptop → README → `pytest` → CLI runs the 4 cases → portal starts
- [ ] Scan: no keys, no `.env`, no emails or surnames in public files, no dataset, no model weights
- [ ] `SUBMISSION.md` checklist ticked honestly
- [ ] PDF report pushed to the fork (AXA email), university emails only; remove the `reports/*.pdf` rule from `.gitignore` at that moment
- [ ] Branch on GitHub = final version, checked from the browser
- [ ] Confirm the exact registered team name; if needed, rename the branch to `BRANCH_<Name-With-Hyphens>` (AXA email) and delete the old one

---

## 10. How we work

`git pull` → first unchecked task of **your current gate** → write its test → code → test passes → tick `[x]` → `pytest` → commit + push → `/handoff` at the end of every shift.
**Gate before stars. The branch is never left broken. Nobody tunes rules on `data/eval/`.**
