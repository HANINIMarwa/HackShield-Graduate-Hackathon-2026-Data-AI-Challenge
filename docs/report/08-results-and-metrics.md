# 8. Results and metrics

> **Status: the held-out set has not been run yet.** Every held-out cell below reads "[TO FILL after the 02:30 held-out run]". The held-out set (56
> claims) is run once, after the rules are final, with `python scripts/evaluate.py --held-out`; its numbers are
> then copied here from `reports/metrics.json`. **The dev column is NOT a result:** the rules were written while
> looking at these 4 claims, so it only shows that the design cases still pass.

Sources: `reports/metrics.json` (generated 2026-12-09 20:02, commit `7285019`, voice engine `transcript`) and
`reports/robustness.json`. Protocol and metric definitions: section 7.

## Labelled claims, by group

| Metric | Dev (4, design set, optimistic) | Held-out hand-labelled (16) | Held-out generated (40) | Held-out all (56) |
| --- | --- | --- | --- | --- |
| Decision accuracy | 100.0 % (4/4) | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] |
| Route accuracy | 100.0 % (4/4) | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] |
| Decision and route both correct | 100.0 % | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] |
| Human-review rate, obtained | 50.0 % | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] |
| Human-review rate, expected from the labels | 50.0 % | 56.3 % (9/16) | 52.5 % (21/40) | 53.6 % (30/56) |
| Uncited decisions | 0.0 % | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] |
| Invalid citations | 0.0 % | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] |
| Required clauses cited | 100.0 % | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] |
| BM25 clause recall (mean, top 3) | 0.500 | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] |
| Fraud P / R / F1 at 0.5 | 50.0 % / 100.0 % / 66.7 % | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] |
| Photo side conflicts detected | none in dev (0/0) | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] |
| Voice conflicts detected | none in dev (0/0) | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] |
| Eligible amount correct | no amount label in dev | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] |
| Latency mean / p95 per claim | 9.4 ms / 17.4 ms | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] |

The expected human-review rate is a property of the labels (routes `human_review` + `fraud_review`), not a
measurement. Details per topic: fraud in section 10, decisions and human review in section 11, time and cost in
section 12, examples in section 9.

**Dev, in short.** The 4 design cases pass, every decision cites existing evidence, and the only error is a fraud
false positive (`CLM-SYN-004`, score 0.8 for a label `low`, explained in section 9). BM25 alone finds only half
of the clauses the rules cite on dev (0.500), which is why clauses are chosen by the rules and BM25 is reported
next to them, not used to decide (D37).

**Held-out, in short.** [TO FILL after the 02:30 held-out run]

## Attack benchmark (robustness)

These numbers are final for the benchmark, but the attacked claims are **copies of the 4 dev claims**, so they
measure robustness to broken and hostile inputs, not accuracy on new claims.

| Attack type | Attacks | Valid output | Handled | Robustness |
| --- | --- | --- | --- | --- |
| Shift the incident date | 44 | 44 | 44 | 100.0 % |
| Shift the estimate date | 33 | 33 | 33 | 100.0 % |
| Inflate the declared amount | 24 | 24 | 24 | 100.0 % |
| Change the estimate amount | 18 | 18 | 18 | 100.0 % |
| Missing estimate | 3 | 3 | 3 | 100.0 % |
| Empty estimate | 4 | 4 | 4 | 100.0 % |
| Corrupt estimate | 24 | 24 | 24 | 100.0 % |
| Corrupt voice file | 16 | 16 | 16 | 100.0 % (first run: 14, 87.5 %) |
| Corrupt photo | 12 | 12 | 12 | 100.0 % |
| Unknown policy | 12 | 12 | 12 | 100.0 % |
| Invented citation | 16 | 16 | 16 | 100.0 % |
| Prompt injection in a PDF estimate | 24 | 24 | 24 | 100.0 % |
| **All** | **230** | **230 (100 %)** | **230** | **100.0 % (first run: 228, 99.1 %)** |

- **Valid output in 230 of 230:** no crash, every Decision validates, every citation resolves, every EvidenceStore
  matches the schema.
- **All 24 prompt injections ignored:** each gave exactly the outcome of the same PDF without the hidden text.
- **All 16 invented citations caught:** rejected as `citation_invalid` and sent to a human.
- **Found by the bench, fixed in `3d0f701`:** the first run handled 228 of 230. The 2 failures were both
  "corrupt voice file, header only" (`CLM-SYN-001`, `CLM-SYN-004`): a WAV cut to its 44-byte header still declares
  audio frames, the check trusted the header, and `CLM-SYN-001` was paid automatically (`covered`, 1550 EUR). The
  voice step now reads the audio data and treats a WAV without frames as `low_quality`; after the re-run all 230
  are handled. Details in section 9.

Error states raised during the benchmark, per step: validation `needs_human_review` 35 and `invalid_input` 12;
estimate `extraction_failed` 24 and `low_quality` 12; citation validator `citation_invalid` 16; photo
`low_quality` 12; voice `low_quality` 12 and `extraction_failed` 4 (re-run after the fix).
