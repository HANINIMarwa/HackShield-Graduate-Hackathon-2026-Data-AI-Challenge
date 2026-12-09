# Attack benchmark (2026-12-09T20:06:59)

230 attacked copies of the dev claims CLM-SYN-001, CLM-SYN-002, CLM-SYN-003, CLM-SYN-004; valid output 230/230; handled 228/230 (99.1 %).

| Attack type | Attacks | Valid output | Handled | Robustness | Routes obtained |
|---|---|---|---|---|---|
| shift_incident_date | 44 | 44 | 44 | 100.0 % | automatic 15, fraud_review 9, human_review 20 |
| shift_estimate_date | 33 | 33 | 33 | 100.0 % | automatic 17, fraud_review 14, human_review 2 |
| inflate_declared_amount | 24 | 24 | 24 | 100.0 % | automatic 8, fraud_review 10, human_review 6 |
| change_estimate_amount | 18 | 18 | 18 | 100.0 % | automatic 8, fraud_review 10 |
| missing_estimate | 3 | 3 | 3 | 100.0 % | human_review 3 |
| empty_estimate | 4 | 4 | 4 | 100.0 % | human_review 4 |
| corrupt_estimate | 24 | 24 | 24 | 100.0 % | human_review 24 |
| corrupt_wav | 16 | 16 | 14 | 87.5 % | automatic 2, fraud_review 1, human_review 13 |
| corrupt_svg | 12 | 12 | 12 | 100.0 % | human_review 12 |
| unknown_policy | 12 | 12 | 12 | 100.0 % | human_review 12 |
| fake_citation | 16 | 16 | 16 | 100.0 % | human_review 16 |
| pdf_prompt_injection | 24 | 24 | 24 | 100.0 % | automatic 12, fraud_review 6, human_review 6 |

Failures per step (unhandled attacks): (no step failed: wrong outcome) 2
