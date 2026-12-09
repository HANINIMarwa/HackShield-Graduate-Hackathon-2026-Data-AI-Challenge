# PROGRESS - Copy Paste FC · team tracker

_System description for the jury: [docs/PIPELINE.md](docs/PIPELINE.md). Technical rules: [docs/decisions.md](docs/decisions.md)._
_The handover block below (Done / In progress / Next / Blockers) is rewritten at the end of every shift with `/handoff`, max 15 lines. Tick `[x]` in the checklists only when the "Done when" test passes._

# Handover

## Done
- Fork, branch, skeleton + arbiter isolation test; Python 3.11; rank_bm25 + pypdf; master plan (full Advanced, 3 gates) + decisions D1-D35

## In progress
- Housekeeping commit (waiting for "ok"); library approvals for gate G2

## Next (checklists below)
1. Marwa G1: models.py (push 12:45) -> form -> estimate -> validation -> evidence_store -> generate_claims -> data/eval (frozen) | G2: evaluate + attack -> dashboard -> SVG + vision -> letter -> WAV + audio
2. Reda G1: contract_rag -> consistency -> fraud -> arbiter -> pipeline + cli | G2: parallel + traces -> portal + claim file -> counterfactual -> cross-modal consistency -> hybrid RAG

## Blockers / decisions needed
- Approve G2 libraries (streamlit, matplotlib, sentence-transformers, faster-whisper, pyttsx3); AXA deadline + exact team name

---

# Plan

## Gates (never skip one)

| Gate | When | What must be true | If late |
| --- | --- | --- | --- |
| **G1 Core** | Thu 08:00 | form + estimate + store + RAG (BM25) + fraud + consistency + blind arbiter + CLI; **4 synthetic cases pass**; v0 pushed | stop everything else until G1 is green |
| **G2 Advanced** | Marwa's items by Thu 15:30 (**feature freeze**); Reda's items by the Fri 00:00 checkpoint (his first slot after G1 is Thu 16:30) | Marwa: evaluate + attack bench, dashboard, vision (SVG), letter, audio · Reda: parallel orchestrator + traces, review portal + claim file (★3), counterfactual (★2), cross-modal consistency, hybrid RAG | drop the item, keep it in "future improvements" |
| **G3 Extras** | until Fri 08:00, only if G2 green | Marwa: router, VehiDE detector · Reda: FastAPI, Ollama letter | skip without regret |


## Timeline (Moroccan time)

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


## Checklists (top to bottom; done = its test passes)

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

The full test list per file is in [docs/decisions.md](docs/decisions.md#test-catalogue-acceptance-tests-per-file).


## Friday final checks (before the final push)

- [ ] Fresh clone on the other laptop → README → `pytest` → CLI runs the 4 cases → portal starts
- [ ] Scan: no keys, no `.env`, no emails or surnames in public files, no dataset, no model weights
- [ ] `SUBMISSION.md` checklist ticked honestly
- [ ] PDF report pushed to the fork (AXA email), university emails only; remove the `reports/*.pdf` rule from `.gitignore` at that moment
- [ ] Branch on GitHub = final version, checked from the browser
- [ ] Confirm the exact registered team name; if needed, rename the branch to `BRANCH_<Name-With-Hyphens>` (AXA email) and delete the old one


## How we work

`git pull` → first unchecked task of **your current gate** → write its test → code → test passes → tick `[x]` → `pytest` → commit + push → `/handoff` at the end of every shift.
**Gate before stars. The branch is never left broken. Nobody tunes rules on `data/eval/`.**
