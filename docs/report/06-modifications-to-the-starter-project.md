# 6. Modifications to the starter project

The starter project is the organizers' repository at its last official commit (`0209b9e`). Every change is also
logged, one line per change, in `docs/MODIFICATIONS.md`. The comparison below comes from
`git diff --name-status 0209b9e HEAD`.

## Starter files that were modified (2)

| File | Change |
| --- | --- |
| `README.md` | An English section was added on top (summary, disclaimer, install and run for Linux and Windows, demo, test, results table of the four development claims, architecture, folder map). The organizers' text is kept below it, unchanged except that its title line became "Starter kit (AXA): VeriClaim Hackathon". |
| `.gitignore` | Rules added: `.venv/`, `venv/`, `data/vehide/*` (the VehiDE dataset is never committed; its README stays), `results/*.tmp`, `traces/`, model weights (`*.pt`, `*.pth`, `*.safetensors`, `*.onnx`, `*.bin`), notebook checkpoints, editor folders, `reports/*.pdf`, build artefacts of `pip install -e .`, the local review database (`local/`, `*.sqlite`, `*.sqlite3`), our private instruction files, and the agent-skill links that Streamlit creates inside the virtual environment. |

## Starter files left untouched

All organizer documents (`BRIEF.md`, `ARCHITECTURE.md`, `DATASETS.md`, `EVALUATION.md`, `EVALUATOR_GUIDE.md`,
`SUBMISSION.md`, `COLLABORATION.md`, `RESULTS_EXPECTATIONS.md`, `.env.example`), the JSON contract
`contracts/evidence-store.schema.json`, and everything under `data/` (sample claim, synthetic dataset, VehiDE
instructions). The code was written to fit the contract, not the other way round.

## Files added

| Area | Files | Content |
| --- | --- | --- |
| `src/vericlaim/` | 16 modules + `extractors/` (3 files) | the pipeline: data contract, validation, extractors, contract retrieval, consistency, fraud, evidence store, arbiter, counterfactual, pipeline, CLI, portal code |
| `tests/` | 20 test files + `conftest.py` | 273 tests, including end-to-end tests on the four development claims, perturbation tests and headless tests of the Streamlit pages |
| `app/` | `streamlit_app.py`, `pages/claim_file.py` | the review portal and the claim page |
| `results/` | 4 result files, `example-decision.json`, `.gitkeep` | decisions written by the CLI for the four development claims, in the format of `RESULTS_EXPECTATIONS.md` |
| `docs/` | `decisions.md`, `PIPELINE.md`, `MODIFICATIONS.md`, `report/` | technical decisions D1 to D38 with their sources, system description, change log, these report drafts |
| `scripts/`, `reports/` | `scripts/evaluate.py`, `reports/.gitkeep` | placeholders for the evaluation script and its outputs (no logic yet) |
| root | `requirements.txt`, `pyproject.toml` | dependencies and package definition (Python 3.11 or newer) |
| `.claude/` | `commands/handoff.md`, `settings.json` | team tooling for end-of-shift notes; no project data |

## Dependencies added

`pydantic`, `pytest`, `rank_bm25`, `pypdf`, `jsonschema`, `streamlit` (1.68.0) and `matplotlib` (3.11.2).
No API key and no external service is required.

## Where we followed or extended the starter

- **Error states**: the five of `ARCHITECTURE.md` are used as written; one was added, `agent_timeout`, for a step
  that exceeds its time limit (D24).
- **Labels**: `decision` and `route` use exactly the values of `expected-results.json` (D2).
- **Output format**: the decision JSON has the fields of the example in `RESULTS_EXPECTATIONS.md`, plus an `errors`
  list; clauses are cited as `C-0X` like in that example (D11).
- **Evidence ids**: our ids (`ev-form-incident-date`, `ev-pdf-estimate-amount`, ...) follow the pattern of the
  schema; the policy facts use their own ids (`ev-policy-coverage`) instead of the `ev-policy-collision-coverage` of the
  sample store.
- **Domain**: a claim without a `domain` field is treated as `auto` (D22), because the four synthetic claims have none.
