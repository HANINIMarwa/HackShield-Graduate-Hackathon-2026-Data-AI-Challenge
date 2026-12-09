# 10. Fraud-detection performance

> **Status: the held-out set has not been run yet.** Every cell marked "[TO FILL after the 02:30 held-out run]" is filled from
> `reports/metrics.json` after the single held-out run. **Dev numbers are not results** (4 design claims, rules
> written while looking at them).

A fraud score is an **indicator that a human should look**, never a proof of fraud. VeriClaim never rejects a
claim for fraud: a score of 0.5 or more sends the claim to `fraud_review`, where a person decides.

## How the score works (fixed before any held-out run, D14)

| Signal | Weight | Evidence it cites |
| --- | --- | --- |
| Declared amount and estimate amount more than 15% apart | 0.4 | `ev-form-amount`, `ev-pdf-estimate-amount` |
| Estimate dated before the incident | 0.4 | `ev-pdf-estimate-date`, `ev-form-incident-date` |
| Estimate dated more than 30 days after the incident | 0.2 | same |
| Photo shows damage on another side than declared | 0.4 | photo and form evidences |

The score is the sum, capped at 1.0. A high amount alone is not a signal (honest expensive repairs exist).
Voice-statement conflicts never add to the score (the speech recogniser misreads years, section 12): they only
send the claim to a human.

## How it is measured (D12)

Positive = label `high`. Predicted positive = score ≥ threshold, **whatever the route** (a claim can be
`not_covered` and still score high). Claims labelled `unknown` (fraud cannot be judged, e.g. the estimate is
missing) are excluded from precision, recall and F1 and counted. The official threshold is 0.5; 0.3 and 0.7 are
reported to show how sensitive the results are.

## Results

| Group | Threshold | Precision | Recall | F1 | TP | FP | FN | TN | `unknown` excluded |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Dev (design set) | 0.3 | 50.0 % | 100.0 % | 66.7 % | 1 | 1 | 0 | 1 | 1 |
| Dev (design set) | **0.5** | 50.0 % | 100.0 % | 66.7 % | 1 | 1 | 0 | 1 | 1 |
| Dev (design set) | 0.7 | 50.0 % | 100.0 % | 66.7 % | 1 | 1 | 0 | 1 | 1 |
| Held-out hand-labelled (16) | 0.3 / **0.5** / 0.7 | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | 4 |
| Held-out generated (40) | 0.3 / **0.5** / 0.7 | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | 8 |
| Held-out all (56) | 0.3 / **0.5** / 0.7 | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | 12 |

The number of `unknown` labels excluded is known from the labels (section 4); everything else is measured.

**Dev scores:** `CLM-SYN-001` 0.0 (label low), `CLM-SYN-002` 0.0 (unknown, excluded), `CLM-SYN-003` 0.8 (high),
`CLM-SYN-004` 0.8 (low). The thresholds 0.3, 0.5 and 0.7 give the same counts on dev because the scores are only
0.0 or 0.8. The one false positive, `CLM-SYN-004`, reuses the estimate of `CLM-SYN-001` and so shows two real
contradictions; it stays correctly `not_covered` (exclusion rule first) and is explained in section 9 (D10).

Figures written by `scripts/evaluate.py`: `reports/fig_dev_fraud_scores.png` (score per claim by label, with the 3
thresholds) and `reports/fig_dev_confusion.png`; the held-out figures (`fig_held_out_*`) are added after the run.

## Fraud review routing

Separate from the score: is the **route** `fraud_review` right? On dev, the one `fraud_review` claim is
`CLM-SYN-003`, labelled `high`: precision 100 %, recall 100 % (1 claim). `CLM-SYN-004` scores 0.8 but is
`not_covered` by rule 2 before the fraud rule runs, so it is not sent to fraud review.

Held-out fraud review routing: [TO FILL after the 02:30 held-out run]

## Errors expected by construction (written into the labels before any run)

The held-out labels are a claims handler's view, so some disagreements with the rules are known in advance and
marked in the `notes` field:

- **False positives expected:** photo-side conflicts (`CLM-EVAL-009` and 2 generated claims). The form and the
  estimate agree on one side, only the photo shows the other; a handler first asks for the right photo (label
  `low`), the rules add 0.4 and route to fraud review.
- **False negatives expected:** an incident outside the policy period with a contradicting estimate
  (`CLM-EVAL-003` and 2 generated claims). A handler sees two red flags (label `high`); the rules see one 0.4
  signal, below the 0.5 threshold.
- **Fraud label mismatch expected:** voice statements giving another date (`CLM-EVAL-010` and 2 generated claims).
  The rules cite `C-03` (evidence to be completed) and so report the fraud label `unknown`; a handler has all the
  documents and sees no fraud sign (label `low`). This does not change P/R/F1 (the label `low` is scored), only
  the fraud-label accuracy.

Whether these errors happened, and any unexpected ones: [TO FILL after the 02:30 held-out run]
