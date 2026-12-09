# Technical decisions, limits, latency and cost

_To be filled as we build. Only measured numbers go here._

## Technical choices

Each decision cites the starter-project file it comes from.

| # | Decision | Source |
| --- | --- | --- |
| D1 | Python 3.11+ on Linux and Windows | team standard |
| D2 | Labels used exactly as in the starter repo, no mapping: `decision` = `covered` / `not_covered` / `undetermined`; `route` = `automatic` / `human_review` / `fraud_review` | `data/synthetic-dataset/expected-results.json`, `RESULTS_EXPECTATIONS.md` |
| D3 | Fraud score on a 0..1 scale; a high score routes to fraud review and is never presented as proof | `contracts/evidence-store.schema.json`, `RESULTS_EXPECTATIONS.md` |
| D4 | Modalities: claim form + repair estimate (+ policy) in gate G1; damage photo and voice statement added in gate G2 (superseded "no images in v1" on 2026-12-09, full Advanced scope). Images and audio only *produce evidence*; they never decide | `BRIEF.md` (Advanced level), `DATASETS.md`, `README.md` |
| D5 | Rules-based, deterministic arbiter that reads ONLY the EvidenceStore. No LLM, no API key | `ARCHITECTURE.md`, `README.md` |
| D6 | Contract clause retrieval with BM25 (`rank_bm25`) over clauses C-01..C-05 | project sheet (.docx), section 7 |
| D7 | Held-out evaluation set of ~16 synthetic claims in `data/eval/` (perturbations of the 4 cases: missing document, changed date, unreadable file, unknown policy, plus honest high-amount claims to measure false positives). Never used for tuning | `data/synthetic-dataset/README.md`, `EVALUATOR_GUIDE.md` |
| D8 | Folders: `scripts/` (evaluate.py), `app/` (streamlit_app.py), `reports/` (figures, PDF). Decision JSONs stay in `results/`, including `results/example-decision.json` | `RESULTS_EXPECTATIONS.md` |
| D9 | Settlement letter: optional, done last as a simple template generated from the Decision, only if time is left | `BRIEF.md` ("si possible") |
| D10 | Fraud is scored honestly on every claim, with no special case to match a label. CLM-SYN-004 (excluded mechanical failure) reuses the CLM-SYN-001 estimate, so it gets a high score; the decision is still `not_covered` because the exclusion rule runs before the fraud rule. It is reported as a fraud false positive against its `low` label | `data/synthetic-dataset/claims.json`, `expected-results.json`, `EVALUATOR_GUIDE.md` (no tuning on dev labels) |
| D11 | Clauses live in the EvidenceStore as `ev-clause-c-0X` evidences (`source_type` `contract`, `attributes.clause_id`). `Decision.citations` cites clauses only as `C-0X` (never `ev-clause-*`), like the example output; the validator resolves `C-0X` through `attributes.clause_id` and rejects it if no such clause evidence is in the store | `RESULTS_EXPECTATIONS.md` (example output), `contracts/evidence-store.schema.json`, `ARCHITECTURE.md` (blind arbiter) |
| D12 | Fraud metrics: positive = label `high`; predicted positive = score >= threshold (independent of the route); `unknown` labels excluded from precision / recall / F1 and counted separately; routing to `fraud_review` reported in a second table | `RESULTS_EXPECTATIONS.md` (fraud metrics), `expected-results.json` (`fraud_risk` values) |
| D13 | Coverage period: only the incident date is compared with the policy period (an estimate made after the period end is normal). Incident date outside the period + consistent estimate (dated on or after the incident, within 60 days) -> `not_covered` + `automatic`, citing C-01. If the estimate contradicts the incident date -> `undetermined` + `human_review`, citing C-01, both date evidences and `ev-policy-period` | clause C-01 (`data/synthetic-dataset/contracts/auto-policy-synthetic.md`), `README.md` (ambiguous cases go to a human) |
| D14 | Fraud signals fixed before any held-out run: amount mismatch > 15% (0.4), estimate dated before the incident (0.4), estimate dated > 30 days after the incident (0.2); score capped at 1.0; review threshold 0.5. A high amount alone is not a signal. `evaluate.py` also reports P/R/F1 at 0.3 / 0.5 / 0.7 for the report; the official threshold stays 0.5 | clause C-04 (`auto-policy-synthetic.md`), `RESULTS_EXPECTATIONS.md` (explainable signals, score distribution and threshold) |
| D15 | The estimate extractor reads `.txt` and text-based `.pdf` with `pypdf`; no OCR (a PDF without text -> `low_quality`). Synthetic PDF estimates are added to `data/eval/` | `DATASETS.md` (the .txt stands in for a document; teams may use a real PDF), project sheet (.docx) section 7 (pypdf) |
| D16 | `confidence` = minimum confidence of the evidences cited by the decision (heuristic, not a probability); below 0.6 the claim goes to `human_review`. A clause selected by an explicit rule (mechanical_failure -> C-02, missing document -> C-03, covered -> C-01, deductible -> C-05, fraud review -> C-04) has confidence 1.0; normalised BM25 is the confidence only for a clause found by text retrieval alone | `RESULTS_EXPECTATIONS.md` (confidence is an essential field), `SUBMISSION.md` (deterministic vs probabilistic) |
| D17 | ★1 Attack benchmark (`scripts/attack.py`): generated perturbed claims (dates, amounts, missing / empty / corrupted documents, unknown policy, fake citation, prompt injection hidden in a PDF) -> robustness % per attack type and failures per step. Every attack must end with a valid output; text inside documents is data, never an instruction | `EVALUATOR_GUIDE.md` (perturbation test), project sheet (.docx) sections 5 and 12 (perturbation generator, PDF injection) |
| D18 | ★2 Counterfactual explanation (`counterfactual.py`): reads the EvidenceStore only and states the smallest evidence change that would change the decision. It tries the natural fixes of a form-versus-estimate contradiction (estimate dated on the incident date, declared amount equal to the estimate) on a copy of the store, recomputes consistency and fraud, re-runs the arbiter, and keeps the smallest set that changes the decision or route. CLM-SYN-003: each fix alone only lowers the score (0.80 -> 0.40) and the route stays `fraud_review`; both fixes together give `covered` / `automatic`. Missing documents and excluded incident types have no such fix and the sentence says so. For the human reviewer only, not advice for a claimant | `BRIEF.md` (human in the loop), `EVALUATOR_GUIDE.md` traceability and fraud bands |
| D19 | ★3 Evidence graph in the demo: decision -> rule -> evidence -> source line of the raw file (the link to the raw file is display-only, never read by the arbiter). Implemented: the arbiter reports which rule fired (`decide_with_rule`, `rule` in the result JSON, no change to the `Decision` model); `evidence_graph.py` builds the graph from the result JSON alone, then looks up the raw line of each evidence (`source_ref`) only inside the dataset folders and never raises; on the claim page each citation is selectable and shown as decision -> rule -> evidence -> source line | `EVALUATOR_GUIDE.md` traceability top band, `SUBMISSION.md` demo step 3 |
| D20 | Vision agent (`extractors/vision.py`, gate G2): damage zone and severity from the synthetic SVG geometry (red damage shape -> zone) and from photos; conflict with the declared impact side goes to the consistency auditor. A VehiDE subset (Apache 2.0, never committed) is used only to measure a photo detector in gate G3 | `DATASETS.md`, `data/vehide/README.md`, `EVALUATION.md` (multimodal 20 pts) |
| D21 | Disclaimer "prototype, not a real insurance decision" shown in the README, the CLI output and the demo | `DATASETS.md` ("Interdictions": no claim of a real insurance decision) |
| D22 | Only domain `auto` is accepted: a claim whose `domain` is present and not `auto` -> `invalid_input`. The synthetic claims have no `domain` field, so a missing `domain` is treated as `auto` (otherwise the 4 required cases would be rejected) | `contracts/evidence-store.schema.json` (`domain` enum = `auto`), `data/synthetic-dataset/claims.json`, `data/sample-claim/claim.json` |
| D23 | Probabilistic components (embeddings, reranker, Whisper, router, vision, optional local LLM) only *produce evidence* with a confidence; every decision is taken by deterministic rules in the blind arbiter | `ARCHITECTURE.md` (coordinator is code), `SUBMISSION.md` (deterministic vs probabilistic) |
| D24 | Parallel orchestration: `pipeline.py` runs the specialist agents with a `ThreadPoolExecutor`, one timeout and one retry per agent; a timeout becomes the extra error state `agent_timeout` and the claim still ends with a valid output. Implemented in a lighter form: every step runs in a daemon thread with a timeout (30 s by default, `step_timeout_s`), a step that hangs is abandoned and the process can still exit, and only the two independent extractors (form, estimate) run in parallel (latency is a few milliseconds, so more parallelism would add nothing); no retry yet | `ARCHITECTURE.md` (orchestrator, retries, error states), project sheet section 5 |
| D25 | Audio agent: `faster-whisper` (tiny/base, CPU) transcribes the voice statement; rules extract date, impact side and amount as `ev-audio-*` evidences. Synthetic voice files are generated offline with the OS voice (`pyttsx3`) | `BRIEF.md` (audio), project sheet sections 3-4 (Whisper) |
| D26 | Router (gate G3): zero-shot claim-type classification with a small sentence-embedding model (auto / home / liability / health); non-auto -> `invalid_input` (with D22) | project sheet section 3 (zero-shot routing) |
| D27 | Hybrid contract RAG: BM25 + `bge-small` embeddings + cross-encoder reranker; 3-level citation check: (1) id exists, (2) clause exists in the contract, (3) the clause is the one required by the rule that fired | project sheet section 5 (hybrid search, reranker, 3-level validator) |
| D28 | Review portal: Streamlit page with the queue of `human_review` / `fraud_review` claims; a reviewer can approve or override with a mandatory reason; stored in a local SQLite file (instead of Supabase). Implemented: `review_store.py` (`local/reviews.sqlite`, git-ignored, path overridable with `VERICLAIM_REVIEW_DB`); an override needs a reason, a valid label pair and must differ from the system's outcome; the original decision is stored next to the human one and the arbiter is never changed; the reviewer id is free text and must not be personal data | `BRIEF.md` (Advanced: review portal), project sheet section 3 |
| D29 | Evaluation dashboard: Streamlit page reading `reports/metrics.json` and figures (dev vs held-out, robustness, latency, cost) | `BRIEF.md` (Advanced: dashboard), `RESULTS_EXPECTATIONS.md` |
| D30 | Traces: one JSONL line per step in `traces/<claim_id>.jsonl` (step, status `ok` / `error` / `timeout`, duration, output evidence ids, one-line summary, error); replaces Langfuse, which needs keys. Written by the CLI (`--traces DIR`), git-ignored, and shown in the trace table of the claim page | `README.md` (Langfuse optional), project sheet (LLMOps) |
| D31 | Synthetic generator `scripts/generate_claims.py` (seed 42): 40 claims in `data/eval/generated/` with .txt / text-PDF / textless-PDF estimates, SVG damage photos built like `data/sample-claim/damage-left-side.svg`, and WAV + TXT voice statements (D42 contract), across 17 scenarios. Labels are known by construction. (Changed on 2026-12-09: the planned separate `data/eval-mm/` set is replaced by `data/eval/generated/`, frozen together with the 16 hand-labelled claims of `data/eval/`.) **Labels are ground truth: what a careful claims handler would decide, not what our rules output.** When the two are expected to differ, the label keeps the handler's answer and a `notes` field says why (9 of 56 claims); labels are never changed to match the code | `data/synthetic-dataset/README.md` (separate held-out split), `DATASETS.md` (synthetic data only) |
| D32 | Gate G3 extras, only if gate G2 is green: FastAPI (`api.py`), local LLM letter rewrite via Ollama with template fallback, VehiDE photo detector measured on a subset | project sheet section 7, AXA email (no API key) |
| D33 | Build order in 3 gates: G1 core (4 synthetic cases pass, Thu 08:00), G2 Advanced (feature freeze Thu 15:30), G3 extras. A late item is dropped, never allowed to break the branch | `BRIEF.md` (complete measured chain before coverage), `README.md` |
| D34 | Ollama (local LLM) is used only in gate G3, to rewrite the settlement letter, with the template letter as fallback; it is never part of the core pipeline or of any decision | AXA email (no API key, local tools), `ARCHITECTURE.md` (coordinator is code) |
| D35 | Reda's G2 items 1-3 (parallel orchestrator + traces, review portal + claim file, counterfactual) must be done at the Fri 00:00 checkpoint; otherwise items 4-5 (cross-modal consistency, hybrid RAG) are dropped to "future improvements" | `BRIEF.md` (complete measured chain before coverage), D33 |
| D36 | Validation contract between `validation.py` and the blind arbiter: each problem found by validation is written as one evidence `ev-validation-<slug>` (e.g. `ev-validation-missing-estimate`), `source_type` `form`, confidence 1.0, `attributes.state` = an `ErrorState` value (`invalid_input`, `low_quality`, `extraction_failed` or `needs_human_review`) and `attributes.detail` = a short reason. Rule 1 of the arbiter fires on any such evidence, on an error state passed to `decide(store, errors)`, or on a missing `ev-pdf-estimate-amount` (defence in depth: a claim is never `covered` without an estimate). The arbiter reads these evidences, never the raw files | `ARCHITECTURE.md` (blind arbiter), clause C-03 (missing evidence requires human review) |
| D37 | BM25 has a measured role next to the rules: the pipeline stores all five clauses as evidences tagged `selected_by=rule:contract_load` (the arbiter's rules choose which to cite, D23), runs BM25 on `<incident type> <description>` and records its top 3 per claim. The result JSON has `rag.bm25_top3`, `rag.rule_clauses` (clauses the decision cites), `rag.recall` and `rag_agrees_with_rules` (true when every rule-chosen clause is in BM25's top 3; `null` when it cannot be measured, e.g. no claim text). `evaluate.py` turns it into the **clause retrieval recall** metric. Nothing is tuned to improve it | `RESULTS_EXPECTATIONS.md` (citations that support the conclusion), D6, D23, D27 |
| D38 | Retrieval query v2, built only from EvidenceStore facts (never from the decision or the description): the declared incident type (underscores as spaces), the consistency issue sentences (evidence ids removed) and, for each `ev-validation-*` evidence, its state and detail. v1 (`type + description`, D37) is kept and both are recorded side by side (`rag` = v1, `rag.v2`, `rag_v2_agrees_with_rules`). **Protocol:** the v2 definition is frozen at the commit that adds it and is never changed after looking at `data/eval/`; it is run once on the held-out set by `evaluate.py`. **Dev numbers (design set, optimistic):** clause retrieval recall mean 0.50 -> 0.875, agrees with the rules 1/4 -> 3/4 (CLM-SYN-001: C-05 is still not found because no fact mentions the deductible). **Caveat:** v2 uses the same facts as the rules, so part of the agreement is by construction; it shows the clause text can be found from the facts, not that retrieval replaces the rules | D37, `RESULTS_EXPECTATIONS.md` (citations that support the conclusion) |
| D39 | The settlement letter is a fixed template filled from the Decision and the EvidenceStore only (`letter.py`, no model). It quotes the cited clauses and evidences, always carries the disclaimer and a DRAFT mark, and never uses fraud wording: any text mentioning fraud is replaced by a neutral sentence and a `fraud_review` claim is described as "additional checks". Shown on the claim page; the Ollama rewrite (D34) is not built | D9, C-04, D21 |
| D40 | Audit fixes. (a) `fraud_label` next to the numeric score, to match `fraud_risk` of `expected-results.json`: `high` from 0.5 or whenever the route is `fraud_review` (a claim sent to fraud review is never labelled low, e.g. a photo side conflict with score 0.4), `unknown` when the key evidences are missing or ambiguous (C-03), else `low`. The numeric score is kept as it is. (b) An incident type outside `KNOWN_INCIDENT_TYPES` (collision, mechanical_failure) goes to `human_review` with C-03 instead of an automatic denial. (c) Attachment paths must stay inside the data folder (the parent of the claim folder, because the synthetic claims point to `../sample-claim/`); otherwise `invalid_input` and an `ev-validation-unsafe-attachment-path` evidence. (d) A runtime test checks that importing the arbiter loads no extractor, validation or pipeline module. (e) `results/example-decision.json` has no disclaimer on purpose: it keeps the flat format of `RESULTS_EXPECTATIONS.md`; the disclaimer is in the other result files, the CLI and the portal | independent audit, `expected-results.json`, C-03 |
| D41 | Photo modality and cross-modal rule, no model. `extractors/vision.py` reads the synthetic SVG photos: damage = a red-filled shape (geometry), severity from `damage_ratio` = red bounding box area / vehicle bounding box area (none, minor < 0.03, moderate < 0.20, severe); the sides a photo is about come from the words of the SVG (title, desc, captions) through `zones.py`, because a flat drawing has no left or right in its geometry. Words never create damage. Evidences `ev-photo-<view>` (`source_type: image`, confidence 0.90 damaged / 0.86 clear, the starter's values, not measured). Only `.svg` photos are analysed; `.jpg`/`.png` are ignored (known limit). Cross-modal rule in `consistency.py`: damaged photo vs declared description and vs estimate zone; a clear conflict on the lateral (left/right) or longitudinal (front/rear) axis is `inconsistent` (and adds the fraud indicator `PHOTO_SIDE_CONFLICT_WEIGHT` = 0.4, fixed before any held-out run); damage declared but no photo shows any is only `ambiguous`, because it may be another angle. Rule 4 now sends `ambiguous` evidences to `human_review` (cites C-03, not a fraud finding); before, an ambiguous store fell through to rule 5 | `BRIEF.md` (advanced multimodal), `EVALUATOR_GUIDE.md` (cross-modal conflicts), task order |
| D42 | Voice statement, two stages behind one interface (`extractors/audio.py`). A transcriber turns the audio into text, then plain rules read it: `ev-audio-transcript`, `ev-audio-date` (ISO, day-first numeric, "17th of November 2026", "November 17, 2026", French month names), `ev-audio-amount` (number next to a euro word or sign), `ev-audio-side` (via `zones.py`). Two different dates or amounts in one statement give no evidence (never guessed); relative dates and numbers written in words are not parsed. Confidence 0.8 for every audio evidence, a documented heuristic, not measured. Spoken instructions are only text. Cross-modal rule (`consistency.audio_conflicts`): another side than the description, the estimate zone or the damaged photo, another date than the form, or an amount more than 15% from the declared or estimate amount is only `ambiguous` (human review, citing C-03) and never adds to the fraud score: stage B measured that Whisper base misheard the year (2026 as 2020) in 6 of 6 dev statements and an amount in 1 of 6, so a recognition error must not look like a contradiction by the claimant (first version made it `inconsistent` with a 0.4 fraud weight; changed after that measurement, on dev data only); with a speech-recognition engine only the day and month of the statement date are compared and the year is flagged `year_reliable: false` (a prompt with domain vocabulary, "2026, euros, left side, ...", was tried on the dev set and dropped: mean WER 0.123 -> 0.146, the year right in 1 of 6 instead of 0 of 6, so no real gain; it also hard-wired the year); with the exact `transcript` engine the year is compared too; a fact the statement does not give is skipped. The counterfactual fixes a date, amount or side conflict. Engine is chosen by `VERICLAIM_ASR`: stage A `transcript` (default) reads the text file next to the audio; stage B `whisper` (faster-whisper "base", int8, CPU, greedy decoding, language en) transcribes the audio itself (`--asr whisper` on the CLI). `scripts/generate_statements.py` builds the audio dev set `data/dev-audio/` (4 dev claims + 2 contradicting ones, 16 kHz mono WAV, 1.9 MB in total) and `scripts/audio_wer.py` writes `reports/audio_wer.json`; pinned in `requirements.txt`: faster-whisper 1.2.1, av 16.1.0 (faster-whisper 1.2.1 fails with av 19), pyttsx3 2.99. The audio step runs in parallel with form, estimate and vision under the usual timeout; an unreadable audio file or a missing transcript is a blocking error state (human review). **Contract for `generate_claims.py`:** for each claim with a voice statement, write `statement.wav` (PCM WAV made with pyttsx3) and `statement.txt` (UTF-8, the exact spoken text, one line) in the same folder, list only the `.wav` in the claim `attachments` (a `.txt` attachment is read as the repair estimate), and keep the spoken text parseable: a full date with the year, an amount with `euros` or `EUR`, and the side in words. In stage B the `.txt` is only the label for the word error rate; the pipeline never reads it | D25, D4, task order |
| D43 | Static web demo next to Streamlit. `web/` is a single page (HTML, CSS, JavaScript; no build step, no server, no new Python dependency) that presents the claim files, the evidence trail and the measured results; `scripts/export_web_data.py` copies `results/*.json`, `reports/metrics.json`, `reports/robustness.json` and the figures into `web/data/` (plus `data.js`, so the page also works from disk) and adds what the portal also shows (counterfactual, evidence graph with source lines, letter draft, known limits) with the same functions; only repository-relative file names are exported. The page shows only what the JSON contains and says when the held-out set has not been run. Streamlit stays the tool for review actions (approve, override with a reason) and the backup demo. Fonts Public Sans and Courier Prime are bundled (SIL OFL 1.1, licence files next to them). | jury demo; `SUBMISSION.md` (demo) |
| D44 | Fraud-ring graph. A **ring** is a cluster of at least 3 claims (the new one and past ones) in which EVERY pair shares at least 2 identifier types among phone, plate, witness, bank account and address (`networkx`, maximal cliques around the new claim). It is an indicator, never proof: the evidence `ev-network-ring` cites the linked claim ids and the shared identifier TYPES, and says "Indicator, not proof". A shared garage, or a single shared identifier, is context only (`ev-network-context`) and adds nothing to the score. **Weight 0.5**: a ring alone reaches the review threshold, so it goes through the existing fraud score and rule 4 (no new arbiter rule, the arbiter does not import the network module). This weight was set before any ring evaluation and has nothing to do with the held-out results; the global threshold 0.5 and the D14 weights are unchanged. The past claims are `data/history/claims.json` ("the insurer's past claims database"), identifiers stored only as salted-hash pseudonyms (`pid:` + 16 hex characters, `src/vericlaim/pseudonym.py`); a claim's raw identifiers are hashed as soon as the claim is read (`Claim.identifiers` is never dumped), and no output, trace, log or page holds a raw value or even a pseudonym (only claim ids and types). New pipeline step `network` (own timeout, crash guard, trace); skipped without error when the claim has no identifiers or the history folder is missing; an unreadable history file is an error record (`needs_human_review`). **Schema fit:** `contracts/evidence-store.schema.json` (not edited) allows the source types form, image, pdf, audio and contract only, so network evidences use `form` (the identifiers come from the claim form, compared with the past claims) and `attributes.modality = "network"`; the schema accepts any `attributes`. The claim contract gets an optional `identifiers` block (`models.py`). Claims without identifiers (the 4 dev and the 56 held-out claims) skip the step, so baseline v1 is unchanged and was not re-run. Data: `scripts/generate_history.py` (seed 42): 200 past claims, 3 planted rings and innocent decoys, ground truth in `ring_labels.json` (never read by the pipeline); ring precision and recall in `reports/ring_metrics.json`, labelled "dev, generated by the rules author, not independent". Optional Neo4j view: `scripts/export_neo4j.py` -> `reports/fraud_ring.cypher` (pseudonyms only; the prototype does not need Neo4j). Demo claim `data/demo-ring/CLM-DEMO-RING`: declared right side, photo left, voice with another day, same phone and bank account as 3 past claims -> `fraud_review` citing `ev-network-ring`, the photo and the voice evidences. | `ARCHITECTURE.md`, clause C-04 (fraud indicators), `EVALUATION.md` (explainability) |

## Pipeline specification

Technical reference for [PIPELINE.md](PIPELINE.md) (the master plan). Decisions D1-D38 above are the source of each rule.

Level: full Advanced (`BRIEF.md`), built in 3 gates (D33): G1 core, G2 Advanced, G3 extras.

### Labels and error states

- `decision` = `covered` / `not_covered` / `undetermined`; `route` = `automatic` / `human_review` / `fraud_review` (D2). Fraud score in 0..1 (D3).
- Error states (`ARCHITECTURE.md`): `invalid_input`, `low_quality`, `extraction_failed`, `citation_invalid`, `needs_human_review`, plus `agent_timeout` (D24). An error state never stops the pipeline: it is recorded and the claim still gets a valid output (usually `undetermined` + `human_review`).

### Steps: input, output, error states

| Step | File | Input | Output | Error states |
| --- | --- | --- | --- | --- |
| 0 Data contract | `models.py` | `contracts/evidence-store.schema.json`, output format of `RESULTS_EXPECTATIONS.md` | `Claim`, `Policy`, `Evidence` (id `^ev-[a-z0-9-]+$`, confidence 0..1), `EvidenceStore`, `Decision`, `ErrorState` | schema violation -> validation error |
| 1 Validation | `validation.py` | raw claim, `policies.json`, attachment paths | `Claim`, `Policy` or none, error states, `ev-validation-*` evidences | `invalid_input` (missing field, unknown policy, unsupported file type, domain present and not `auto` - D22), `needs_human_review` (required document missing) |
| 2 Extractors | `extractors/form.py`, `extractors/estimate.py` | claim + policy; estimate `.txt` or text `.pdf` (D15) | `ev-form-incident-date`, `-incident-type`, `-amount`, `-description`; `ev-policy-period`, `-coverage`, `-deductible`; `ev-pdf-estimate-amount`, `-date`, `-zone` | `extraction_failed` (field not found), `low_quality` (empty file, PDF without text) |
| 3 Evidence store | `evidence_store.py` | evidences of steps 1-2 | `EvidenceStore` valid against the JSON schema; citation validator | `extraction_failed` (evidence rejected), `citation_invalid` |
| 4 Clauses, consistency, fraud | `contract_rag.py`, `consistency.py`, `fraud.py` | `EvidenceStore`, `contracts/auto-policy-synthetic.md` | `ev-clause-c-0X` evidences; `consistency {status, issues}`; `fraud {score, signals}` | `extraction_failed` (no clause), `needs_human_review` (inconsistent, score >= threshold) |
| 5 Blind arbiter | `arbiter.py` | `EvidenceStore` only | `Decision` (decision, route, fraud_score, fraud_signals, eligible_amount_eur, citations, confidence, needs_human_review, explanation) | `citation_invalid` (decision rejected -> `human_review`), `needs_human_review` |
| 6 Orchestrator | `pipeline.py`, `cli.py` | claim id or file | `results/<claim_id>.json` (decision, store, error states, timings), `results/example-decision.json` | collects all; never crashes on a bad claim |
| 7 Held-out set | `data/eval/` | perturbations of the 4 dev cases | ~16 claims + `expected-results.json` + `FROZEN.sha256` | - |
| 8 Evaluation | `scripts/evaluate.py` | dev + held-out claims and labels | `reports/metrics.json`, figures, results table | counts each error state |
| 9 Demo | `cli.py` (CLI) + `app/streamlit_app.py` | a claim chosen in the UI | evidences, decision, citations, fraud signals, error states, D21 disclaimer | shows them only |
| ★ Attack benchmark (D17) | `scripts/attack.py` | the 4 dev cases | hundreds of perturbed claims, robustness table in `reports/` | counts error states per attack type |
| ★ Counterfactual (D18) | `src/vericlaim/counterfactual.py` | `EvidenceStore` + `Decision` | "what would change the decision" sentence | - |
| ★ Vision (D20) | `src/vericlaim/extractors/vision.py` | damage photo | `ev-image-*` evidences | `low_quality` (unusable image) |
| Optional letter (D9) | `src/vericlaim/letter.py` | `Decision` | settlement letter draft | - |

### Citation format (D11)

- Each clause is stored as an evidence: `evidence_id` `ev-clause-c-01`, `source_type` `contract`, `source_ref` `contracts/auto-policy-synthetic.md#C-01`, `claim` = clause text, `attributes.clause_id` = `C-01`, `attributes.selected_by` = `rule:<name>` or `bm25`.
- `Decision.citations` cites clauses **only** as `C-0X`, never `ev-clause-*`, like `RESULTS_EXPECTATIONS.md`: e.g. `["ev-form-incident-date", "ev-pdf-estimate-amount", "C-01", "C-05"]`.
- Validator: an `ev-...` id must exist in the store; a `C-0X` id is resolved through `attributes.clause_id` and must have a clause evidence in the store. Anything else -> `citation_invalid`, decision rejected, claim routed to `human_review`.

### Fraud signals (D14), fixed before any held-out run

| Signal | Weight | Evidences cited |
| --- | ---: | --- |
| Declared amount and estimate amount differ by more than 15% | 0.4 | `ev-form-amount`, `ev-pdf-estimate-amount` |
| Estimate dated before the incident | 0.4 | `ev-form-incident-date`, `ev-pdf-estimate-date` |
| Estimate dated more than 30 days after the incident | 0.2 | `ev-form-incident-date`, `ev-pdf-estimate-date` |

Score = sum of weights, capped at 1.0. Official review threshold **0.5** (P/R/F1 also reported at 0.3 and 0.7). A high amount alone is not a signal. Signals say "indicator", never "fraud" as a fact (C-04).
Expected on dev: CLM-SYN-001 = 0.0, CLM-SYN-003 = 0.8, CLM-SYN-004 = 0.8 (D10), CLM-SYN-002 = 0.0 (no estimate, label `unknown`).

### Arbiter rules (step 5), first match wins

1. Required document missing, or an `invalid_input` / `low_quality` / `extraction_failed` state -> `undetermined`, `human_review`, cite C-03 + the `ev-validation-*` evidence.
2. Incident type not covered by the policy (e.g. `mechanical_failure` with only `third_party_liability`) -> `not_covered`, `automatic`, cite C-02 + `ev-form-incident-type` + `ev-policy-coverage`.
3. Coverage period (D13): only the incident date is compared with the policy period. Incident date outside the period:
   - estimate consistent (dated on or after the incident, within 60 days) -> `not_covered`, `automatic`, cite C-01 + `ev-form-incident-date` + `ev-policy-period`;
   - estimate contradicts it -> `undetermined`, `human_review`, cite C-01 + `ev-form-incident-date` + `ev-pdf-estimate-date` + `ev-policy-period`.
4. Consistency `inconsistent` or fraud score >= 0.5 -> `undetermined`, `fraud_review`, cite C-01 + C-04 + the evidences behind each issue.
5. Otherwise -> `covered`, `automatic`, eligible amount = estimate - deductible, cite C-01 + C-05 + `ev-form-incident-date` + `ev-pdf-estimate-amount` + `ev-policy-deductible`.

Confidence (D16): minimum confidence of the cited evidences (form/policy fields 1.0, regex extraction 0.9-0.99, a `C-0X` = its clause evidence: 1.0 if rule-selected, normalised BM25 only if found by text retrieval alone). Final check: confidence < 0.6 -> `undetermined`, `human_review`.

### Expected results on the 4 dev cases

| Case | decision | route | fraud label | citations must include |
| --- | --- | --- | --- | --- |
| CLM-SYN-001 | covered | automatic | low | C-01, C-05; eligible 1850 - 300 = 1550 EUR |
| CLM-SYN-002 | undetermined | human_review | unknown | C-03 (no estimate attached) |
| CLM-SYN-003 | undetermined | fraud_review | high | C-01, C-04; 2 issues: 9800 vs 1850 EUR, estimate 2026-11-18 before incident 2026-11-25 |
| CLM-SYN-004 | not_covered | automatic | low (our score is high, D10) | C-02 |

### Known data risks

- CLM-SYN-004 reuses the CLM-SYN-001 estimate, so it shows the same 2 contradictions as CLM-SYN-003; it stays `not_covered` (rule 2 before rule 4) and counts as a fraud false positive (D10).
- Only 4 labelled dev cases: results are reported on `data/eval/` only.

### Held-out set content (D7)

~16 claims, some estimates as synthetic text PDFs (written by a script, no extra library): missing document; incident date outside the period with a consistent estimate (`not_covered`); incident date outside with a contradicting estimate (`human_review`); incident inside but estimate dated before it (`fraud_review`); empty / unreadable estimate; unknown policy id; honest high-amount claims (false-positive check).

### Metrics (`RESULTS_EXPECTATIONS.md`), dev and held-out reported separately

- Decision and routing: accuracy, routing precision, human-review rate, rate of decisions without a valid citation (must be 0).
- Fraud (D12): positive = label `high`, predicted = score >= threshold whatever the route; `unknown` excluded and counted; P/R/F1 at 0.3 / 0.5 / 0.7; confusion matrix; score distribution; `fraud_review` routing table; false positive / negative examples.
- Extraction and evidence: exact match of extracted fields, existing-citation rate, supporting-citation rate (manual sample), schema errors and rejected outputs.
- Clause retrieval recall (D37): share of claims whose rule-chosen clauses are all in BM25's top 3 (`rag_agrees_with_rules`), and the mean of `rag.recall`; on the 4 dev cases only CLM-SYN-004 agrees (BM25 does not find C-03, C-04 or C-05 from the claim text). v2 (D38) is reported next to v1 (`rag.v2`); the held-out values decide, not the dev ones.
- Operations: mean and p95 latency per claim, failure rate per step, cost per claim (local CPU, hardware stated), behaviour when a document is missing.
- ★ Robustness (D17): % of attacks handled correctly per attack type, failures per step.

### Test catalogue (acceptance tests per file)

- `test_models.py`: `test_expected_evidence_store_loads`, `test_rejects_bad_evidence_id`, `test_rejects_confidence_above_1`
- `test_validation.py`: `test_syn_002_missing_estimate_flags_human_review`, `test_unknown_policy_is_invalid_input`, `test_unsupported_file_type_is_invalid_input`, `test_non_auto_domain_is_invalid_input`, `test_missing_domain_is_treated_as_auto`
- `test_form_extractor.py`: `test_syn_001_form_evidences`
- `test_estimate_extractor.py`: `test_reads_amount_1850_and_date`, `test_reads_same_fields_from_pdf`, `test_empty_file_is_low_quality`, `test_pdf_without_text_is_low_quality`
- `test_evidence_store.py`: `test_store_matches_json_schema`, `test_rejects_unknown_evidence_id`, `test_rejects_unknown_clause_id`, `test_accepts_clause_id_backed_by_clause_evidence`, `test_duplicate_evidence_id_rejected`
- `test_contract_rag.py`: `test_parses_five_clauses`, `test_mechanical_failure_retrieves_c02`, `test_missing_evidence_retrieves_c03`, `test_rule_selected_clause_has_confidence_1`
- `test_consistency.py`: `test_syn_003_two_issues`, `test_syn_001_consistent`
- `test_fraud.py`: `test_syn_003_high_score_with_signals`, `test_syn_001_low_score`, `test_score_in_0_1`, `test_high_amount_alone_is_not_a_signal`
- `test_arbiter.py`: `test_each_rule`, `test_confidence_is_min_of_cited_evidences`, `test_low_confidence_goes_to_human_review`, `test_arbiter_runs_without_raw_files`
- `test_arbiter_isolation.py` (exists): no `extractors` import, no file access
- `test_pipeline_cases.py`: `test_syn_001_covered_automatic`, `test_syn_002_human_review_missing_estimate`, `test_syn_003_fraud_review`, `test_syn_004_not_covered`, `test_syn_004_fraud_signals_still_reported`, `test_every_citation_exists_in_store`, `test_syn_001_confidence_not_lowered_by_bm25`, `test_clauses_cited_only_as_c_ids`
- `test_perturbations.py`: `test_removed_estimate_goes_to_human_review`, `test_incident_outside_period_consistent_estimate_not_covered`, `test_incident_outside_period_estimate_contradicts_human_review`, `test_unreadable_estimate_low_quality_still_outputs_decision`, `test_invented_citation_is_rejected`
- `test_eval_set.py`: `test_eval_set_is_valid`, `test_eval_ids_do_not_overlap_dev`, `test_eval_set_matches_frozen_hashes`
- `test_evaluate.py`: `test_metrics_keys_present`, `test_uncited_decision_rate_is_zero`, `test_fraud_metrics_exclude_unknown_labels`
- `test_app.py`: `test_app_imports`, `test_dashboard_reads_metrics`
- `test_generate_claims.py`: `test_generated_claim_is_valid`
- `test_audio.py`: `test_statement_wav_gives_incident_date`
- `test_router.py`: `test_auto_claim_routed_to_auto`
- `test_pipeline_parallel.py`: `test_slow_agent_times_out_and_claim_still_decided`
- `test_contract_rag.py` (G2): `test_hybrid_beats_or_equals_bm25_on_clause_queries`
- `test_consistency.py` (G2): `test_photo_side_contradicts_declared_side`
- `test_review_store.py`: `test_override_is_saved_with_reason`
- G3 `test_api.py`: `test_post_claim_returns_decision`; `test_letter.py`: `test_falls_back_without_ollama`
- ★ `test_attack.py`: `test_every_attack_ends_with_valid_output`, `test_pdf_prompt_injection_is_ignored`
- ★ `test_counterfactual.py`: `test_syn_003_two_edits_change_route`
- ★ `test_vision.py`: `test_left_side_image_detects_left_damage`
- optional `test_letter.py`: `test_letter_cites_decision`
- `test_cli.py`: `test_output_shows_disclaimer` (D21)

### Jury questions (`SUBMISSION.md`)

| Question | Answered by |
| --- | --- |
| Deterministic vs probabilistic? | Decisions are deterministic: rules in the blind arbiter, BM25 ranking. Probabilistic components (embeddings, reranker, Whisper, router, vision, optional local LLM) only produce evidence with a confidence; they never decide (D23). `confidence` is a documented heuristic (D16). |
| How is the arbiter kept away from raw files? | `arbiter.py` takes an `EvidenceStore` only; `test_arbiter_isolation.py`, `test_arbiter.py::test_arbiter_runs_without_raw_files`. |
| How is an invented citation detected? | Validator in `evidence_store.py`; `test_rejects_unknown_evidence_id`, `test_rejects_unknown_clause_id`, `test_invented_citation_is_rejected`. |
| Which cases must go to a human? | Arbiter rules 1, 3 (contradicting estimate), 4 and the confidence check; `test_pipeline_cases.py`, `test_perturbations.py`. |
| What was measured, what was not? | `scripts/evaluate.py` -> `reports/metrics.json`; "Results" and "Known limits" below (no scanned PDFs / OCR, images and voice are synthetic (SVG drawings, generated WAV) and only produce evidence (D23), synthetic data only, citation support checked on a sample). |

## Evaluation protocol (dev cases vs hidden test split)

- Dev set: the 4 cases of `data/synthetic-dataset/` (labels visible, rules may be tuned on them).
- Held-out set: `data/eval/`, written alone by the team member who does not write the consistency, fraud or arbiter rules, with no label review by the rules author; the rules author never opens it before the rules are final. It has two parts: 16 hand-labelled claims (`data/eval/claims.json`, one scenario each, labelled one by one) and 40 generated claims (`data/eval/generated/`, D31). Labels are claims-handler ground truth (D31). Then frozen: `data/eval/FROZEN.sha256` holds the SHA-256 of all 123 files (sha256sum format; SHA-256 of the file itself `3871b37a2597241af4efbc52ca2741d560861b4f6314bbc61632e160e7df8b9b`), checked by `tests/test_eval_set.py` (valid, no overlap with dev, hashes match) and by `cd data/eval && sha256sum -c FROZEN.sha256`; `.gitattributes` keeps Git from changing its line endings. The pipeline was never run on `data/eval/` before the freeze. Freeze commit: `bfad2193470a3bb077fc54ce21dac90ae973f8ed` ("test: freeze held-out evaluation set", 2026-12-09).
- **Reporting groups (decided at the freeze, before any held-out number exists):** `scripts/evaluate.py` reports every metric separately for 4 groups: **dev** (the 4 cases of `data/synthetic-dataset/`), **held-out hand-labelled** (16), **held-out generated** (40) and **held-out all** (56). No metric is reported for one group only, and no group is dropped after the numbers are seen.
- Only held-out numbers are presented as results; dev numbers are shown next to them as the design set (optimistic). The held-out set is run once, by Reda, after the rules are final.

## Results

**Baseline v1**: one run of `python scripts/evaluate.py --held-out` on 2026-12-09 (commit `149bd21`, `reports/metrics.json`, `reports/metrics.md`). Single run, no repetition, no tuning afterwards: no rule, weight or threshold was changed because of a held-out number. The held-out claims were scored by the script only; their contents were not read. Dev numbers are the design set (optimistic) and are shown apart from the held-out groups.

| Metric | dev (4) | held-out hand-labelled (16) | held-out generated (40) | held-out all (56) |
| --- | --- | --- | --- | --- |
| Decision accuracy | 100.0 % | 100.0 % | 100.0 % | 100.0 % |
| Route accuracy | 100.0 % | 93.8 % | 95.0 % | 94.6 % |
| Human-review rate (obtained / expected) | 50.0 / 50.0 % | 56.2 / 56.2 % | 52.5 / 52.5 % | 53.6 / 53.6 % |
| Uncited / invalid citations | 0 % / 0 % | 0 % / 0 % | 0 % / 0 % | 0 % / 0 % |
| Required clauses cited | 100.0 % | 93.8 % | 95.0 % | 94.6 % |
| BM25 clause recall (mean) | 0.500 | 0.469 | 0.600 | 0.562 |
| Fraud P / R / F1 @0.5 (official) | 50.0 / 100.0 / 66.7 % | n/a / 0.0 / 0.0 % | 100.0 / 22.2 / 36.4 % | 100.0 / 16.7 / 28.6 % |
| Fraud F1 @0.3 / @0.7 | 66.7 / 66.7 % | 85.7 / 0.0 % | 90.0 / 36.4 % | 88.9 / 28.6 % |
| Fraud routing (`fraud_review`) P / R / F1 | 100 / 100 / 100 % | 66.7 / 66.7 / 66.7 % | 77.8 / 77.8 / 77.8 % | 75.0 / 75.0 / 75.0 % |
| Photo side conflicts detected (false alarms) | 0 / 0 (0) | 1 / 1 (0) | 2 / 2 (0) | 3 / 3 (0) |
| Voice conflicts detected (false alarms) | 0 / 0 (0) | 1 / 1 (0) | 2 / 2 (0) | 3 / 3 (0) |
| Eligible amount correct | 0 / 0 | 5 / 5 | 15 / 15 | 20 / 20 |

Fraud labels `unknown` are excluded and counted (dev 1, hand-labelled 4, generated 8, all 12). All groups: 0 step crashes; error states on the 56 held-out claims: 6 `low_quality`, 3 `invalid_input`, 3 `needs_human_review`, all sent to a human.

**Honest fraud finding.**
- At the official threshold 0.5, held-out fraud **recall is 16.7 %** (2 of 12 `high` claims; precision 100 %, F1 28.6 %). At 0.3, F1 is 88.9 % (P 80 %, R 100 %, 3 false positives). The 0.5 threshold is too high for our fixed weights (D14): one signal alone scores 0.4 or 0.2 and never reaches 0.5.
- **The threshold was NOT changed after seeing the held-out result.** 0.5 stays the official value (D12, D14); 0.3 and 0.7 are reported only as extra information. Picking 0.3 now would be tuning on the test set.
- The routing is better than the score: `fraud_review` recall is 75.0 % (9 of 12), because rule 4 also routes to `fraud_review` when the consistency check says `inconsistent`, so claims with one contradiction are still sent to a human even when the fraud score is below 0.5. The cost is 3 `human_review` claims sent to `fraud_review` (route confusion), and 3 `high` claims still missed.
- Next step: calibrate the threshold (and the weights) on a separate validation set, then confirm once on a new frozen held-out set. Not done in this prototype.
- Other limits of the numbers: the held-out set is small (56 claims, 12 `high`), half of it is generated by a script, and BM25 clause recall is low (0.56), which is why the rules, not the retrieval, select the clauses (D16, D38).

## Known limits

- Fraud ring (D44): the history is synthetic and written by the rules author, so the ring numbers (`reports/ring_metrics.json`) are dev numbers, not independent results (an independent set is written separately). The match is exact after normalisation (case, spaces, dashes in phones, plates and accounts): a typo or another spelling of an address is not matched. The rule needs every pair of the cluster to share 2 identifier types, so a chain of claims or a ring whose pairs share only one type is missed. A household of three claims sharing an address and a phone is flagged by design (3 false positives in the dev history); a family or a shared car can look like a ring, which is why the indicator goes to a human and is never a finding. The 4 dev and 56 held-out claims carry no identifiers, so the ring check was not measured on them. Pseudonyms (salted SHA-256) keep raw values off screens, logs and files, but a guessable value such as a phone number could be brute-forced by someone holding the salt: this is not anonymisation against a stolen database. A real deployment would need a legal basis for comparing identifiers across claims.
- CLM-SYN-004 shares its repair estimate with CLM-SYN-001; its fraud label (`low`) disagrees with the contradictions present in its files (see D10).
- A UTF-16 `.txt` estimate (Notepad "Unicode") is read as garbage and reported as `extraction_failed` ("amount not found") instead of `low_quality`. UTF-8 (with or without BOM) and latin-1 are supported.
- In the sample-claim format (`data/sample-claim/claim.json`), the inline `policy.coverage` and `policy.deductible_eur` are ignored: the policy always comes from `policies.json`.
- Degraded demo case: `data/sample-claim/claim.json` has no incident type and its policy `POL-SYN-001` is not in `policies.json`, so the system sends it to `human_review` (`invalid_input` / `extraction_failed`). This is the intended behaviour for an incomplete claim, and we show it in the demo as our degraded case; the 4 synthetic cases are the main demo.
- Estimate amounts must be a positive number: `-500`, `0`, `1e3` or free text around the number are rejected as `extraction_failed` (no guessing). Dates are day-first (`18/11/2026`) or ISO; US dates and month names are refused.
- Photos (D41): the SVG is a synthetic stand-in for a photo. The damage side (left, right, front, rear) comes from the TEXT of the SVG (title, description, captions), not from the drawing, so a mislabelled SVG gives a wrong side. Damage and severity come from the geometry (red shape area over vehicle area); the thresholds 0.03 and 0.20 are set on three sample drawings and are not calibrated. Only `.svg` files are analysed; `.jpg` and `.png` are ignored. Vision on real photos (the VehiDE detector) is future work and is not built.
- Voice (D42): the default engine (`transcript`) reads the transcript text file and does not listen to the audio. With the real engine (`--asr whisper`, faster-whisper base, int8) the mean word error rate on the 6 dev statements is 0.123 (`reports/audio_wer.json`; dev only, one synthetic voice, short English sentences), the year was misheard in 6 of 6 (2026 read as 2020), day and month were right in 6 of 6, one amount was wrong in 6 (1800 for 9800), the sides were right in 6 of 6. For that reason a conflict between the statement and the other evidences only sends a claim to human review, it never adds to the fraud score, and the year of a recognised date is not compared. Relative dates, numbers written in words and several different dates or amounts in one statement are not understood (no evidence, no guess). The Whisper model is downloaded on first use (needs internet once).

## Latency

From `reports/metrics.json` (baseline v1, local CPU, 16 logical CPUs, 14.8 GB RAM, Linux, no GPU; default `transcript` voice engine, so Whisper is not included).

| Group | mean | p95 | max |
| --- | --- | --- | --- |
| dev (4) | 2.8 ms | 3.7 ms | 3.8 ms |
| held-out hand-labelled (16) | 6.8 ms | 20.1 ms | 66.6 ms |
| held-out generated (40) | 3.1 ms | 4.6 ms | 5.2 ms |
| held-out all (56) | 4.2 ms | 4.7 ms | 66.6 ms |

The slowest steps (mean over the 56 held-out claims) are the repair estimate read (2.1 ms, PDF parsing), the photo analysis (0.7 ms) and the BM25 check (0.55 ms). The 66.6 ms maximum is one hand-labelled claim with a PDF estimate (not investigated). The target of a few seconds per claim is met by a wide margin. The Whisper engine (`--asr whisper`) is much slower and is not part of these numbers.

## Estimated cost per claim

From `reports/metrics.json`: **0 API calls and 0 EUR of API cost per claim**; everything runs locally on a CPU, with no paid service and no API key. Mean CPU time per claim: 0.0028 s (dev), 0.0042 s (held-out all). The only download is the optional Whisper model on first use. Electricity and hardware are not counted.
