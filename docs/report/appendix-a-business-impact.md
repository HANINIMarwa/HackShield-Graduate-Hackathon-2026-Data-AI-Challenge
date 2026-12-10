# Appendix A. Business impact

This appendix follows the 13 sections; it supports section 12 (processing time, cost and limitations).

Every number below says where it comes from. **Measured** numbers come from the held-out run in `reports/metrics.json`
(56 claims written by us and frozen before the first run). **Assumption** numbers are ours, labelled, and meant to be changed.

| What | Value | Origin |
|---|---|---|
| Pipeline time per claim (mean) | 4.2 ms (95th percentile 4.7 ms) | Measured, held-out. Voice is read from a transcript in this run; a real speech-to-text run adds seconds (see the Whisper comparison in `docs/decisions.md`). |
| Decided automatically | 26 of 56 = 46% | Measured, held-out |
| Routed to a person | 30 of 56 = 54% (18 human review, 12 fraud review) | Measured, held-out |
| Route accuracy | 94.6% (the 3 wrong routes went to fraud review instead of human review: a person either way) | Measured, held-out |
| API cost per claim | 0 EUR, no external call | Measured (counted calls) |
| Electricity per claim | under 0.00001 EUR (4.2 ms of CPU at 30 W and 0.20 EUR per kWh) | Assumption (30 W, 0.20 EUR/kWh) |
| Time a person spends on one claim | 10 / 30 / 60 minutes | Assumption, bounded by the public figure below |

## The public figure, and how far to trust it

> "Manual processing typically handles 15 to 25 simple claims per day, with each requiring 30 to 60 minutes of staff time."
> Gennexa, "AI BPO vs Manual Claims: Which Is Faster?", blog, 7 Aug 2026 (last updated 5 Nov 2026),
> https://gennexa.ai/blog/ai-bpo-vs-manual-processing-which-is-faster-for-claims/

This is a vendor blog and the sentence has no study behind it. We found no independent per-claim minutes figure for motor
claims; the other public figures we found measure elapsed days (for example an average property claim cycle of 32.4 days,
also unsourced on that page), not hands-on minutes. So the 10, 30 and 60 minutes are our assumption range, not a measurement.

## What it means

With the measured 46% automatic share and an assumed 30 minutes per claim, 1,000 claims free about 232 hours of handling
time (1,000 x 0.46 x 30 / 60); 10 minutes gives 77 hours and 60 minutes gives 464 hours. The other 54% still go to a person: VeriClaim
prioritises and drafts, it does not replace the handler. The automatic share is measured on claims we wrote, so a real
portfolio will give a different share; this is the largest limit of these numbers. The web page `Impact` shows the same table with a 10 / 30 / 60 switch.
