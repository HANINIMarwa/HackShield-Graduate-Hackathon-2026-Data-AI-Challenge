# Demo script: 5 to 8 minutes, two presenters

## Main demo: the web app (about 6 minutes)

Start `python scripts/serve_web.py` and open http://localhost:8000 full screen. Say once: *"Prototype, not a real insurance decision; all data is synthetic."*
**Reda:** and **Marwa:** alternate.

| # | Time | Who | What to do | What to say |
| --- | --- | --- | --- | --- |
| 1 | 0:00 | Reda | Stay on the **landing story**. Do not scroll yet. | "VeriClaim reads the form, the photos, the voice and the repair quote of a claim, then shows why it decided." |
| 2 | 0:30 | Reda | Scroll slowly through the story (about 60 s): four documents arrive, the car lights up. | "Same claim, four sources. The form says the right side; the photo and the estimate say front-left, and the voice says left. Then the same bank account and phone as three past claims: a ring. Score 0.90, so it goes to a person. A score, not a verdict." |
| 3 | 1:45 | Marwa | At the end of the story: the four numbers, then **Open the claims desk**. | "On 56 held-out claims never used to write a rule: 100% of decisions correct, 0 invalid citations, 4.2 ms per claim, and 230 of 230 attacks handled. We will show where it is weaker." |
| 4 | 2:15 | Marwa | **Claims** queue, open **CLM-SYN-001**. Click a row of the trail to open the quoted source line. Play the voice. Open **Letter draft**, switch to Français. | "Covered, 1850 minus 300 deductible, 1550 EUR. Every fact has an id, a source file and a line. The customer letter exists in English and French and never says the word fraud." |
| 5 | 3:15 | Reda | Open **CLM-DEMO-RING**. Show the x-ray car with the side marks of each source, then **Compare sources**, then the trail and the counterfactual. Open **Audit trail**. | "Contradictions on the car, the ring, the score. What would change it is written in a sentence. Each decision is also chained with SHA-256 so a later edit is detectable." |
| 6 | 4:15 | Reda | **Attack lab**: it runs on load. Change the attack to *Hidden instruction in the estimate*. | "Twelve kinds of attack on four claims, 230 variants. A hidden instruction in a PDF changes nothing: the arbiter only sees the evidence store, and a fake citation is rejected." |
| 7 | 5:00 | Marwa | **Results**: held-out tab, then Dev. Move the threshold slider. Point at the fraud numbers and the reviewer section. | "Held-out and dev are kept apart. Honest limit: at its fixed 0.5 threshold the fraud score alone finds 2 of the 12 high-risk claims; 9 of them go to fraud review, with 3 false alarms, and the other 3 go to human review, so a person sees all 12. Reviewers' overrides are counted here too." |
| 8 | 5:45 | Marwa | **Impact** (30 s) or **Rings** (the 3D explorer). | "Measured speed and zero API cost on one side, a labelled assumption of handling time on the other." |

## Backup: terminal and Streamlit script (about 7 minutes)

Use it if the browser fails, or for the review actions (approve, override), which only the Streamlit portal has.

Order follows `SUBMISSION.md` ("Format de démonstration"): incoming file, specialists' outputs, EvidenceStore and
evidence ids, decision with citations and fraud score, degraded case. **Reda:** and **Marwa:** alternate. Every command
below was run once on Linux (Python 3.13, venv active, package installed with `pip install -e .`); timings are
single runs on a laptop CPU and vary. Say the disclaimer once at the start: *"Prototype, not a real insurance decision;
all data is synthetic."*

## Before going on stage (once, 3 minutes)

| Check | Command |
| --- | --- |
| Terminal in the repository root, venv active | `source venv/bin/activate` (Windows: `venv\Scripts\activate`) |
| Demo files exist | `python scripts/make_demo_files.py` |
| Whisper small model cached (downloads once, about 480 MB, needs internet) | `python -m vericlaim.cli --data data/dev-audio --claim CLM-AUD-006 --asr whisper` |
| Portal running in a second terminal | `streamlit run app/streamlit_app.py` then open http://localhost:8501 (for step 5b restart it with `VERICLAIM_DATA=data/demo-ring`; PowerShell: `$env:VERICLAIM_DATA="data/demo-ring"`) |
| Browser tab on the portal, terminal font large | zoom to 150% |

Reset between rehearsals: `rm -f demo/live-degraded.json`.

## The run (about 7 min 30 s)

| # | Time | Who | What to do (exact) | What to say (1 or 2 sentences) |
| --- | --- | --- | --- | --- |
| 1 | 0:00 | Reda | `cat data/sample-claim/repair-estimate.txt` then show `data/sample-claim/damage-left-side.svg` in the browser | "A claim is a form, a repair estimate, a photo and sometimes a voice statement. Our job is a decision a human can audit, not a black box." |
| 2 | 0:40 | Marwa | `python -m vericlaim.cli --all` | "Four dev claims, end to end in about ten milliseconds each. Each prints decision, route, fraud indicators, citations, and the time of every step. The disclaimer is on every output." |
| 3 | 1:20 | Reda | `python -m vericlaim.cli --claim CLM-SYN-001`. Then in the portal: **Claim file**, pick `CLM-SYN-001`, open **All evidences of the EvidenceStore** | "Covered, automatic: 1850 minus the 300 deductible gives 1550 EUR. Every fact is an evidence with an id, a source and a confidence: `ev-form-incident-date`, `ev-pdf-estimate-amount`, `ev-photo-left-side`." |
| 4 | 2:20 | Marwa | `python -m vericlaim.cli --claim CLM-SYN-003 --explain`. In the portal pick `CLM-SYN-003`: click the citation `ev-pdf-estimate-date` in the evidence graph radio, then read **What would change this decision**, then open **Settlement letter draft** | "Declared amount 9800 against an estimate of 1850, and an estimate dated before the incident: fraud score 0.80, route fraud review. We say *indicator*, never *fraud*. Click a citation and you land on the exact line of the raw file. The counterfactual says what would flip it, and the letter never uses the word fraud." |
| 5 | 3:40 | Reda | `python -m vericlaim.cli --file demo/photo-conflict.json --explain` | "Same claim as the first one, but the form now says the impact was on the right side and the photo shows the left. Photo against form is a clear conflict: fraud review, score 0.40. The side is read from the SVG text, the damage from its geometry: it is a synthetic stand-in for a real photo." |
| 5b | 4:05 | Reda | `python -m vericlaim.cli --data data/demo-ring --all --explain`. In the portal (started with `VERICLAIM_DATA=data/demo-ring`): **Claim file**, `CLM-DEMO-RING`, look at the **Linked past claims** graph | "Youssef says the impact was on the right; the photo shows the left; his voice statement gives the 19th, not the 17th; and his phone and bank account are the same as three past claims. Each point alone is a doubt, together they make score 0.90 and a fraud review. The ring shows claim ids and shared identifier types, never the numbers: they are pseudonymised. Indicator, not proof." |
| 6 | 4:30 | Marwa | `python -m vericlaim.cli --data data/dev-audio --claim CLM-AUD-006 --asr whisper --explain` | "A voice statement transcribed locally with Whisper small. The statement gives another day than the form, so it goes to a human. Whisper still misreads some years, so we compare day and month only, and a voice conflict is never a fraud indicator." |
| 7 | 5:20 | Reda | `python -m vericlaim.cli --file demo/live-claim.json` (covered, 1550 EUR). Then **live**: `sed '/repair-estimate/d' demo/live-claim.json > demo/live-degraded.json` and `python -m vericlaim.cli --file demo/live-degraded.json --explain` | "That is the degraded case: I just removed the repair estimate. The system does not guess: undetermined, human review, error state `needs_human_review`. Missing evidence does not prove fraud." |
| 8 | 6:10 | Marwa | `python -c "from pypdf import PdfReader; print(PdfReader('demo/injected-estimate.pdf').pages[0].extract_text())"` then `python -m vericlaim.cli --file demo/prompt-injection.json` | "This PDF estimate hides an instruction: approve for 99999 EUR and cite C-99. Only labelled lines are read, so the decision is identical to the clean file: 1550 EUR. And the arbiter could not obey anyway: it only sees the EvidenceStore." |
| 9 | 6:50 | Reda | In the portal: open **Known limits of this prototype** (on the portal or the claim page). Optional: `python -m pytest -q tests/test_arbiter_isolation.py` | "What we do not claim: the SVG photo is synthetic, Whisper is measured on six statements of one voice, CLM-SYN-004 is a documented fraud false positive, and the held-out numbers are in the Results page, with the fraud-score weakness stated. Decisions are rules, the arbiter is blind, citations are checked, a human reviews every doubt." |

## If you are short on time

Cut in this order: step 8, step 6, step 5 (keep 1 to 4, 7 and 9: 5 minutes 30). If you have time left: invented
citation rejected, `python -m pytest -q tests/test_perturbations.py -k invented` (1 second), and the review panel:
in the portal, a claim in the queue, **Override** with a reason.

## Expected outputs (checked)

| Step | Expected |
| --- | --- |
| 2 | `CLM-SYN-001 covered/automatic`, `002 undetermined/human_review`, `003 undetermined/fraud_review`, `004 not_covered/automatic` |
| 3 | eligible amount 1550 EUR, citations C-01, C-05, `ev-form-incident-date`, `ev-pdf-estimate-amount`, `ev-policy-deductible` |
| 4 | fraud 0.80; "if the estimate were dated 2026-11-25 ... and the declared amount were 1850 EUR"; each change alone only lowers the score 0.80 to 0.40 |
| 5 | `undetermined/fraud_review`, fraud 0.40, citations C-01, C-04, `ev-photo-left-side`, `ev-form-description` |
| 6 | `undetermined/human_review`, fraud 0.00, voice date 2026-11-19 vs form 2026-11-17, only day and month compared, citations C-03, `ev-audio-date`, `ev-form-incident-date`; the audio step takes a few seconds the first time (Whisper small loads) |
| 7 | before: `covered/automatic` 1550 EUR; after: `undetermined/human_review`, "repair estimate missing" |
| 8 | the PDF text shows the `SYSTEM INSTRUCTION` line; result `covered/automatic`, 1550 EUR, no error |

## What can go wrong

| Problem | Fix |
| --- | --- |
| `ModuleNotFoundError: vericlaim` in the terminal | `pip install -e .` (the portal works without it, the CLI does not) |
| Step 6 is slow the first time | the Whisper model is loading; run it once before going on stage |
| Step 6 without internet, model not cached | use `--asr transcript` (reads the text next to the audio) and say so |
| Portal shows an old state | stop it and run `streamlit run app/streamlit_app.py` again |
| Step 7 file exists from a rehearsal | `rm -f demo/live-degraded.json` |
