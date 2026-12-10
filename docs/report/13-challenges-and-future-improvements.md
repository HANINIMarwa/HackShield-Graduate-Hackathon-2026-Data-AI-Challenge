# 13. Challenges and future improvements

Numbers come from `docs/decisions.md`, `reports/audio_wer.json`, `results/` and the test suite. All are
**development** numbers on synthetic data (4 claims of the challenge pack, plus 2 audio variants); none is a held-out
result. The held-out set (`data/eval/`, 56 claims) is frozen; its numbers are filled in sections 8 and 10 to 12
after its single run.

## Challenges met

| Challenge | What happened | What we did |
| --- | --- | --- |
| Keeping the arbiter blind | Several modules sit between the files and the decision, and a future import could leak a file path into the arbiter. | A static test of the arbiter's imports, plus a runtime test that imports the arbiter in a clean interpreter and checks that no extractor, validation or pipeline module loads (D40). |
| Ambiguous evidence was not handled | An independent audit found that the arbiter ignored an `ambiguous` consistency status: such a claim fell through to "covered, automatic", and so did the fallback used when the consistency step crashes. | Rule 4 now sends ambiguous evidences to human review, citing C-03 (D41). |
| Unknown incident types | An unrecognised incident type was denied automatically (rule 2). | Types other than collision and mechanical failure go to human review (D40). |
| Attachment paths | A claim could list `/etc/hostname.txt` as an attachment; it was opened and only failed afterwards. | Paths are confined to the data folder (D40). |
| A fraud false positive we keep | CLM-SYN-004 shares its repair estimate with CLM-SYN-001, so its amount and date contradict the form: fraud score 0.80, label `high`, while the challenge labels it `low`. The decision stays `not_covered` because the exclusion rule runs first. | We keep the honest score and document it (D10) instead of tuning the rules on one case. |
| Retrieval measured against the rules | Plain BM25 on the claim text cited the rules' clauses in only 1 of the 4 dev cases. | A second query built from EvidenceStore facts (type, consistency issues, validation states) raised the mean clause recall from 0.50 to 0.875 on the dev cases (agreement 1/4 to 3/4). Dev numbers, optimistic by construction (D38). |
| Speech recognition errors | faster-whisper "base" misheard the year (2026 read as 2020) in 6 of 6 dev statements and one amount in 6; the mean word error rate is 0.123. With the first rule, an honest claim became a fraud review. | A statement conflict is only `ambiguous` (human review) and never adds to the fraud score; with a recognition engine only day and month are compared. A domain-vocabulary prompt was tried and dropped (mean WER 0.123 to 0.146) (D42). |
| Library compatibility | faster-whisper 1.2.1 fails with `av` 19. | `av` is pinned to 16.1.0 in `requirements.txt`. The Windows install is verified (fresh clone, `py -3.11`, 2026-12-10). |
| Photos are synthetic | A flat SVG has no left or right in its geometry. | Damage and severity come from the geometry; the side comes from the SVG text. This is stated as a limit (D41). |
| A fixed, small time budget | Two people, two days. | Work was ordered by the evaluation criteria; optional items (hybrid retrieval, API, local LLM) were dropped. |

## Future improvements (not implemented)

| Improvement | Why | Status |
| --- | --- | --- |
| Real-photo vision on VehiDE | SVG drawings are a stand-in; a good detector on real damage photos could replace the geometry rules. It needs the full training set and a GPU. | first experiment done (D60): 300 training photos, mAP50 0.268, too weak to use; off by default |
| Speech recognition accuracy | A larger Whisper model, or a post-check of the year, could remove the year errors; compare WER on a held-out audio set and on real recordings, in several languages. | measured on 6 dev statements only |
| Hybrid retrieval | BM25 plus embeddings and a reranker, scored on clause recall against the rules. | BM25 plus embeddings measured on the dev claims and not kept (D47); no reranker built (D27) |
| Retries | Steps have timeouts and error states but no retry. | not built (D24) |
| Calibration | Fraud weights (0.4, 0.4, 0.2, photo 0.4), thresholds (0.5 review, 15% amount gap, 0.03 and 0.20 photo severity) and confidence values (form 1.0, estimate 0.99, photo 0.90 and 0.86, audio 0.8) are documented heuristics, fixed before any held-out run, not fitted. They should be calibrated on a larger labelled set. | open |
| Cross-modal sources of truth | The side of a photo and a statement is read from words; a real photo would need a model that localises damage. | open |
| Counterfactual coverage | No fix is proposed for an out-of-period incident date or for a missing document. | open (Known limits) |
| Evaluation at scale | A frozen held-out set, an attack benchmark and a dashboard. | done: frozen 56-claim held-out set, 230-attack benchmark, dashboard page; protocol in section 7, numbers in sections 8 and 10 to 12 (held-out numbers filled after the single run) |
| Settlement letter | A local language model could rewrite the template letter, with the template as fallback. | optional (D34), not built |
| Windows verification | Run the README install and run commands on Windows, not only on Linux. | done on 2026-12-10: verified on Windows 10 from a fresh clone with Python 3.11 (`py -3.11 -m venv venv`, install, `pytest`, CLI and portal) |
