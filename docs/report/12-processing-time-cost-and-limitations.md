# 12. Processing time, estimated cost and limitations

> **Status: the held-out set has not been run yet.** Held-out timings are marked "[TO FILL after the 02:30 held-out run]". Dev timings are measured
> on 4 claims only.

## Hardware

All numbers below were measured on one laptop: Intel x86-64 CPU (family 6, model 165), 12 logical CPUs, 15.9 GB
RAM, Windows 10 (build 19045), Python 3.11.9, **no GPU** (`reports/metrics.json`, field `hardware`).

## Processing time per claim

Wall-clock time of the full pipeline (validation to citation check), default voice engine `transcript`:

| Group | Mean | p95 | Max |
| --- | --- | --- | --- |
| Dev (4) | 9.4 ms | 17.4 ms | 19.2 ms |
| Held-out hand-labelled (16) | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] |
| Held-out generated (40) | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] |
| Held-out all (56) | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] | [TO FILL after the 02:30 held-out run] |

Mean time per step on dev, in ms: validation 1.99, vision (SVG) 1.85, BM25 check after the decision (v1 and v2, measurement only) 1.82, estimate 1.14, form 0.59,
BM25 retrieval 0.41, arbiter 0.29, consistency 0.27, fraud 0.27, citation check 0.20, evidence store 0.19. Held-out per
step: [TO FILL after the 02:30 held-out run]

**With the real speech recogniser** (`--asr whisper`, faster-whisper base, int8, CPU), transcribing one dev
statement takes 0.84 to 1.55 s (mean 0.99 s over the 6 dev statements, `reports/audio_wer.json`), so a claim with
a voice file takes about one second; the model is loaded once. The default engine reads the transcript text
instead (see the limits).

## Estimated cost per claim

| Item | Value |
| --- | --- |
| API calls | 0 (no API key, no cloud, no paid service) |
| API cost | **0 EUR per claim** |
| CPU time per claim | 0.008 s on dev (process CPU time); held-out: [TO FILL after the 02:30 held-out run] |
| GPU | none |
| Models to download | none for the default run; the optional Whisper base model once (internet needed once) |

The only cost is the laptop's electricity and the reviewer's time for the claims sent to a human (section 11).

## Limitations

**Of the evaluation**
- Only **4 dev claims** carry the organisers' labels. The 56 held-out claims are ours: synthetic, written by a team
  member, so they reflect our idea of the hard cases, not the real distribution of claims.
- The held-out labels are one person's claims-handler judgement; there is no second annotator.
- The attack benchmark perturbs the 4 dev claims; it measures robustness, not accuracy on new claims.
- Latency is measured on one laptop with tiny files; real PDFs and photos would be slower.

**Of the system** (full list in `docs/decisions.md`, "Known limits")
- **Photos are SVG drawings**, not real photos. The damage side is read from the drawing's text, the damage size
  from its red shapes; thresholds are set on 3 sample drawings. VehiDE and real photos are not used (section 4).
- **Voice:** the default engine reads the transcript file and does not listen to the audio; it only checks that the
  WAV is readable and holds audio frames. A WAV with a valid header and no sound was the only weakness found by the
  attack benchmark (228 of 230 handled), fixed in commit `3d0f701` (230 of 230 after the re-run, section 8). A
  WAV with audio that is not speech, or speech that differs from the transcript file, is still not detected with
  this engine. With Whisper, the
  word error rate on the 6 dev statements is 0.123, and the year was misheard in 6 of 6 (2026 heard as 2020); for
  this reason a voice conflict only sends a claim to a human and the year of a spoken date is not compared.
- **Fraud score:** three date/amount signals and one photo signal with fixed weights; no learning, no history of
  the policyholder, no network of garages. It is an indicator for a human, never a proof.
- **Clause retrieval:** BM25 alone finds only half of the clauses cited on dev (recall 0.500); the clauses come
  from the rules, BM25 is only measured next to them.
- **Estimates:** labelled lines only (`Montant total TTC:`, `Date du devis:`, English equivalents); PDFs need a
  text layer (no OCR); a UTF-16 text file is reported as `extraction_failed` instead of `low_quality`.
- **Starter data:** `CLM-SYN-004` shares its estimate with `CLM-SYN-001`, which makes it a fraud false positive
  (section 9).
- **Prototype only:** every decision is a recommendation; nothing is paid or refused without a person.
