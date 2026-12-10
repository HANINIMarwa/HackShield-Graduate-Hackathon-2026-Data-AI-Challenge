# Independent ring test set (`data/eval-rings/`)

42 synthetic past claims and their ground truth, to measure the fraud-ring check (D44) on data its author did not
write. Built and labelled by **Marwa** on **2026-12-10**, without opening the dev history (`data/history/`); only the
input format of `scripts/evaluate_rings.py` was used. The labels were decided before any run, from what each group
really is, not from the ring rule. The set is frozen (`FROZEN.sha256`, `tests/test_eval_rings.py`) and was committed
before its single evaluation run.

- `claims.json`: claim id, date and identifiers (phone, plate, witness, bank account, address, garage) as
  pseudonyms only. Every value is an obviously fake token (for example `CLM-IR-001/plate`; phones are all-zero numbers such as `000 000 001`) turned into a pseudonym by
  `vericlaim.pseudonym.pseudonymize`: there is no raw value and no real-looking personal data.
- `ring_labels.json`: `rings`, `decoys` and `hard_decoys` (claims that look like a ring but are not one).
- Rebuild: `python scripts/generate_ring_eval.py` gives the same bytes (checked by a test).
- Evaluate (run once):
  `python scripts/evaluate_rings.py --history data/eval-rings --labels data/eval-rings/ring_labels.json --out reports/ring_metrics_independent.json --name "independent (Marwa)"`

| Claims | Group | Shared identifiers | Label | Difficulty |
| --- | --- | --- | --- | --- |
| CLM-IR-001 to 005 | Ring A, staged collisions | same bank account and witness in all 5 | ring | easy |
| CLM-IR-006 to 008 | Ring B, one car and three claimants | same plate and phone in all 3 | ring | medium |
| CLM-IR-009 to 012 | Ring C, star around an organiser (009) | 009 shares bank and phone with 010, plate and address with 011, witness and phone with 012; the others share at most the phone | ring | hard |
| CLM-IR-013 to 015 | family household | address and phone | not ring | easy |
| CLM-IR-016 to 017 | couple with a joint account | address and bank account | not ring | easy |
| CLM-IR-018 to 023 | busy garage | garage only | not ring | easy |
| CLM-IR-024 to 026 | tow-truck driver as witness | witness only | not ring | medium |
| CLM-IR-027 to 030 | two pairs with a recycled phone number | one phone per pair | not ring | easy |
| CLM-IR-031 to 033 | rental car | plate and garage | not ring | medium |
| CLM-IR-034 to 036 | family with one car (hard decoy) | address and plate | not ring | hard |
| CLM-IR-037 to 039 | rental fleet with a company phone (hard decoy) | plate and phone, the same shape as ring B | not ring | hard |
| CLM-IR-040 to 042 | background | nothing shared (041 has no witness and no bank account) | not ring | easy |

Limits: 42 synthetic claims written by one person who had read the rule's code (not the dev data); the hard cases
were chosen to probe the rule's known shape (clique of claims, strong identifier), so the numbers describe those
cases, not a real portfolio.
