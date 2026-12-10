# Demo guide

Prototype, not a real insurance decision; all data is synthetic. Install first (see the `README.md`), then run every
command from the repository root with the virtual environment active.

## Main demo: the web app (about 6 minutes)

Start `python scripts/serve_web.py` and open http://localhost:8000 full screen.

| # | Page | What to do | What you see |
| --- | --- | --- | --- |
| 1 | **Landing story** | Open the page, do not scroll yet | VeriClaim reads the form, the photos, the voice and the repair estimate of a claim, then shows why it decided |
| 2 | **Landing story** | Scroll slowly | One claim, four sources. The form says the right side; the photo and the estimate say front-left, and the voice says left. The bank account and the phone are the same as in three past claims: a ring. Score 0.90, so the claim goes to a person. A score, not a verdict |
| 3 | End of the story | Read the four numbers, then **Open the claims desk** | On the 56 held-out claims: 100% of decisions correct, 0 invalid citations, 4.2 ms per claim. On the attack benchmark: 230 of 230 attacks handled |
| 4 | **Claims** | Open **CLM-SYN-001**. Click a row of the trail. Open **Letter draft**, switch to Français | Covered, 1850 minus 300 deductible, 1550 EUR. Every fact has an id, a source file and a line. The customer letter exists in English and French and never uses the word fraud |
| 5 | **Claims** | Open **CLM-DEMO-RING**. Look at the 3D car and its coloured source zones, **Compare sources**, the trail, the counterfactual, then **Audit trail** | The side marks of each source on the car, the ring, the score, and one sentence that says what would change the decision. Decisions are chained with SHA-256, so a later edit is detectable |
| 6 | **Attack lab** | It runs on load. Change the attack to *Hidden instruction in the estimate* | Twelve kinds of attack on four claims, 230 variants. A hidden instruction in a PDF changes nothing: the arbiter only sees the EvidenceStore, and an invented citation is rejected |
| 7 | **Results** | Held-out tab, then Dev. Move the threshold slider. Look at the fraud numbers and the reviewer section | Held-out and dev are kept apart. Stated limit: at its fixed 0.5 threshold the fraud score alone finds 2 of the 12 high-risk claims; 9 of them go to fraud review, with 3 false alarms, and the other 3 go to human review, so a person sees all 12. Reviewers' overrides are counted here too |
| 8 | **Impact** or **Rings** | Open one of the two pages | Impact: measured speed and zero API cost, next to a labelled assumption of handling time. Rings: the 3D explorer of the past claims |

## Terminal and Streamlit demo (about 7 minutes)

This path needs no web front-end. It is also the one with the review actions (approve, override), which only the
Streamlit portal has. The order follows `SUBMISSION.md` ("Format de démonstration"): incoming file, specialists'
outputs, EvidenceStore and evidence ids, decision with citations and fraud score, degraded case. Every command below was
run once on Linux (Python 3.13, venv active, package installed with `pip install -e .`); timings are single runs on a
laptop CPU and vary.

### Setup (once)

| Check | Command |
| --- | --- |
| Virtual environment active | `source venv/bin/activate` (Windows: `venv\Scripts\activate`) |
| Demo files exist | `python scripts/make_demo_files.py` |
| Whisper small model cached (downloads once, about 480 MB, needs internet) | `python -m vericlaim.cli --data data/dev-audio --claim CLM-AUD-006 --asr whisper` |
| Portal running in a second terminal | `streamlit run app/streamlit_app.py` then open http://localhost:8501 (for step 6 restart it with `VERICLAIM_DATA=data/demo-ring`; PowerShell: `$env:VERICLAIM_DATA="data/demo-ring"`) |

### Steps

| # | What to do (exact) | What you see |
| --- | --- | --- |
| 1 | `cat data/sample-claim/repair-estimate.txt`, then open `data/sample-claim/damage-left-side.svg` in the browser | The incoming file: a form, a repair estimate, a photo and sometimes a voice statement |
| 2 | `python -m vericlaim.cli --all` | Four dev claims, end to end. Each prints decision, route, fraud indicators, citations and the time of every step. The disclaimer is on every output |
| 3 | `python -m vericlaim.cli --claim CLM-SYN-001`. Then in the portal: **Claim file**, pick `CLM-SYN-001`, open **All evidences of the EvidenceStore** | Covered, automatic: 1850 minus the 300 deductible gives 1550 EUR. Every fact is an evidence with an id, a source and a confidence: `ev-form-incident-date`, `ev-pdf-estimate-amount`, `ev-photo-left-side` |
| 4 | `python -m vericlaim.cli --claim CLM-SYN-003 --explain`. In the portal pick `CLM-SYN-003`: click the citation `ev-pdf-estimate-date` in the evidence graph, then **What would change this decision**, then **Settlement letter draft** | Declared amount 9800 against an estimate of 1850, and an estimate dated before the incident: fraud score 0.80, route fraud review. The wording is *indicator*, never *fraud*. A citation leads to the exact line of the raw file. The counterfactual says what would flip the decision |
| 5 | `python -m vericlaim.cli --file demo/photo-conflict.json --explain` | The form says the impact was on the right side, the photo shows the left: fraud review, score 0.40. The side is read from the SVG text and the damage from its geometry: a synthetic stand-in for a real photo |
| 6 | `python -m vericlaim.cli --data data/demo-ring --all --explain`. In the portal (started with `VERICLAIM_DATA=data/demo-ring`): **Claim file**, `CLM-DEMO-RING`, **Linked past claims** graph | The form says right, the photo shows left, the voice gives the 19th and not the 17th, and the phone and bank account are the same as in three past claims: score 0.90, fraud review. The ring shows claim ids and shared identifier types, never the values: they are pseudonymised. Indicator, not proof |
| 7 | `python -m vericlaim.cli --data data/dev-audio --claim CLM-AUD-006 --asr whisper --explain` | A voice statement transcribed locally with Whisper small. It gives another day than the form, so the claim goes to a human. Whisper still misreads some years, so only day and month are compared, and a voice conflict is never a fraud indicator |
| 8 | `python -m vericlaim.cli --file demo/live-claim.json`. Then remove the estimate: `sed '/repair-estimate/d' demo/live-claim.json > demo/live-degraded.json` and `python -m vericlaim.cli --file demo/live-degraded.json --explain` | The degraded case. Without the repair estimate the system does not guess: undetermined, human review, error state `needs_human_review`. Missing evidence does not prove fraud |
| 9 | `python -c "from pypdf import PdfReader; print(PdfReader('demo/injected-estimate.pdf').pages[0].extract_text())"` then `python -m vericlaim.cli --file demo/prompt-injection.json` | The PDF estimate hides an instruction: approve for 99999 EUR and cite C-99. Only labelled lines are read, so the decision is identical to the clean file: 1550 EUR |
| 10 | In the portal: **Known limits of this prototype** (on the portal or the claim page). Optional: `python -m pytest -q tests/test_arbiter_isolation.py` | What the prototype does not claim: the SVG photo is synthetic, Whisper is measured on six statements of one voice, CLM-SYN-004 is a documented fraud false positive |

Two more checks: an invented citation is rejected, `python -m pytest -q tests/test_perturbations.py -k invented`; and the
review panel, in the portal, on a claim of the queue: **Override** with a reason.

## Expected outputs (terminal demo, checked)

| Step | Expected |
| --- | --- |
| 2 | `CLM-SYN-001 covered/automatic`, `002 undetermined/human_review`, `003 undetermined/fraud_review`, `004 not_covered/automatic` |
| 3 | eligible amount 1550 EUR, citations C-01, C-05, `ev-form-incident-date`, `ev-pdf-estimate-amount`, `ev-policy-deductible` |
| 4 | fraud 0.80; "if the estimate were dated 2026-11-25 ... and the declared amount were 1850 EUR"; each change alone only lowers the score 0.80 to 0.40 |
| 5 | `undetermined/fraud_review`, fraud 0.40, citations C-01, C-04, `ev-photo-left-side`, `ev-form-description` |
| 6 | `undetermined/fraud_review`, fraud 0.90 |
| 7 | `undetermined/human_review`, fraud 0.00, voice date 2026-11-19 vs form 2026-11-17, only day and month compared, citations C-03, `ev-audio-date`, `ev-form-incident-date`; the audio step takes a few seconds the first time (Whisper small loads) |
| 8 | before: `covered/automatic` 1550 EUR; after: `undetermined/human_review`, "repair estimate missing" |
| 9 | the PDF text shows the `SYSTEM INSTRUCTION` line; result `covered/automatic`, 1550 EUR, no error |

## What can go wrong

| Problem | Fix |
| --- | --- |
| `ModuleNotFoundError: vericlaim` in the terminal | `pip install -e .` (the portal works without it, the CLI does not) |
| Step 7 is slow the first time | the Whisper model is loading; the next run is faster |
| Step 7 without internet, model not cached | use `--asr transcript` (reads the text next to the audio instead of listening to it) |
| Portal shows an old state | stop it and run `streamlit run app/streamlit_app.py` again |
| `demo/live-degraded.json` already exists | `rm -f demo/live-degraded.json` |
