# 11. Decision accuracy and human-review rate

> **Status: the held-out set has not been run yet.** Every cell marked "[TO FILL after the 02:30 held-out run]" is filled from
> `reports/metrics.json` after the single held-out run. **Dev numbers are not results.**

## Decision accuracy

| Group | Decision accuracy | Route accuracy | Both correct |
| --- | --- | --- | --- |
| Dev (4, design set) | 100.0 % (4/4) | 100.0 % (4/4) | 100.0 % |
| Held-out hand-labelled (16) | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] |
| Held-out generated (40) | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] |
| Held-out all (56) | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] |

Confusion matrices (rows = label, columns = obtained). Dev:

| Decision, dev | covered | not_covered | undetermined |
| --- | --- | --- | --- |
| covered | 1 | 0 | 0 |
| not_covered | 0 | 1 | 0 |
| undetermined | 0 | 0 | 2 |

| Route, dev | automatic | human_review | fraud_review |
| --- | --- | --- | --- |
| automatic | 2 | 0 | 0 |
| human_review | 0 | 1 | 0 |
| fraud_review | 0 | 0 | 1 |

Held-out confusion matrices (decision and route, 3 groups): [TO FILL after the 02:30 held-out run]
(`reports/fig_held_out_all_confusion.png` after the run.)

Every decision must cite existing evidence: uncited decisions and invalid citations are **0 %** on dev;
held-out: [TO FILL after the 02:30 held-out run]

## Human-review rate

A claim "goes to a human" when its route is `human_review` or `fraud_review`. A good system sends the right
claims, not as few as possible: a missing document, a broken file or a contradiction must reach a person.

| Group | Expected (from the labels) | Obtained | Automatic decisions that should have gone to a human | Claims sent to a human that a handler would decide automatically |
| --- | --- | --- | --- | --- |
| Dev (4, design set) | 50.0 % (2/4) | 50.0 % (2/4) | 0 | 0 |
| Held-out hand-labelled (16) | 56.3 % (9/16) | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] |
| Held-out generated (40) | 52.5 % (21/40) | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] |
| Held-out all (56) | 53.6 % (30/56) | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] |

Read from the route confusion matrices: the first error column is "label human or fraud review, obtained
automatic" (the dangerous error), the second is "label automatic, obtained human or fraud review" (extra work).

**Why the expected rate is high.** The held-out set is built to test the hard cases (missing, empty or unreadable
documents, unknown policies, contradictions, conflicting photos and statements), so about half of it should reach
a human. It is not an estimate of the rate on real claims, where most files are complete and consistent.

**What sends a claim to a human**, in the order of the arbiter's rules (first match wins, section 3): a missing or
unreadable document or an unknown policy (rule 1, `C-03`); an incident outside the policy period with a
contradicting estimate (rule 3); a contradiction between documents or a fraud score of 0.5 or more (rule 4, `fraud_review`,
`C-04`); an ambiguous photo or voice statement; a confidence below 0.6 (D16).

On dev, the two claims sent to a human are `CLM-SYN-002` (estimate missing, rule 1) and `CLM-SYN-003` (two
contradictions, fraud score 0.8, rule 4); both are right.
