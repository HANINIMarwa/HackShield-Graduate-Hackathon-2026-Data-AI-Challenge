# Evaluation results (2026-12-09T22:54:40)

Groups run: dev, held_out_hand_labelled, held_out_generated, held_out_all. Commit `149bd21fea5cae6258570aff808ed32181070e0a`. Hardware: x86_64, 16 logical CPUs, 14.8 GB RAM, Linux-6.14.0-37-generic-x86_64-with-glibc2.41. Cost: 0 API calls, 0 EUR API cost per claim, 0.0028 CPU s per dev claim.

| Metric | dev | held_out_hand_labelled | held_out_generated | held_out_all |
|---|---|---|---|---|
| Claims | 4 | 16 | 40 | 56 |
| Decision accuracy | 100.0 % | 100.0 % | 100.0 % | 100.0 % |
| Route accuracy | 100.0 % | 93.8 % | 95.0 % | 94.6 % |
| Decision + route accuracy | 100.0 % | 93.8 % | 95.0 % | 94.6 % |
| Human-review rate (obtained / expected) | 50.0 % / 50.0 % | 56.2 % / 56.2 % | 52.5 % / 52.5 % | 53.6 % / 53.6 % |
| Uncited decisions | 0.0 % | 0.0 % | 0.0 % | 0.0 % |
| Invalid citations | 0.0 % | 0.0 % | 0.0 % | 0.0 % |
| Required clauses cited | 100.0 % | 93.8 % | 95.0 % | 94.6 % |
| BM25 clause recall (mean) | 0.500 | 0.469 | 0.600 | 0.562 |
| Fraud P / R / F1 @0.5 | 50.0 % / 100.0 % / 66.7 % | n/a / 0.0 % / 0.0 % | 100.0 % / 22.2 % / 36.4 % | 100.0 % / 16.7 % / 28.6 % |
| Fraud TP / FP / FN / TN @0.5 | 1 / 1 / 0 / 1 | 0 / 0 / 3 / 9 | 2 / 0 / 7 / 23 | 2 / 0 / 10 / 32 |
| Fraud unknown labels excluded | 1 | 4 | 8 | 12 |
| Fraud F1 @0.3 / @0.7 | 66.7 % / 66.7 % | 85.7 % / 0.0 % | 90.0 % / 36.4 % | 88.9 % / 28.6 % |
| Photo side conflicts detected (false alarms) | 0 / 0 (0) | 1 / 1 (0) | 2 / 2 (0) | 3 / 3 (0) |
| Photo shows no damage (separate check) | 1 | 0 | 0 | 0 |
| Voice conflicts detected (false alarms) | 0 / 0 (0) | 1 / 1 (0) | 2 / 2 (0) | 3 / 3 (0) |
| Eligible amount correct | 0 / 0 | 5 / 5 | 15 / 15 | 20 / 20 |
| Latency mean / p95 / max (ms) | 2.76 / 3.693 / 3.81 | 6.771 / 20.064 / 66.551 | 3.117 / 4.625 / 5.206 | 4.161 / 4.659 / 66.551 |
