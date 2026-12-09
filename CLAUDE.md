# Team rules - Copy Paste FC (Marwa + Reda)

Project: VeriClaim, HackShield Graduate Hackathon 2026 (Data & AI), "Intermediate" level
(claim form + repair estimate document) with a blind arbiter.

## Git
- Work only on branch `BRANCH_CopyPasteFC`. Never commit or push to `main`.
- Push to our fork (`origin` = HANINIMarwa). `upstream` = organizers' repo, read-only for us.
- Small commits, message prefixed with `feat:`, `fix:`, `docs:` or `test:`.
- Run `pytest` before every commit; do not commit if tests fail.
- Never commit secrets, `.env`, API keys, personal data or datasets (VehiDE stays local in `data/vehide/`).

## Architecture rules
- The arbiter (`src/vericlaim/arbiter.py`) reads ONLY the EvidenceStore.
  It must never import from `vericlaim.extractors` and never read raw files
  (no `open()`, `pathlib`, `os`, file paths). `tests/test_arbiter_isolation.py` enforces this.
- Every cited `evidence_id` / clause id must exist; invalid citations are rejected (`citation_invalid`).
- The orchestrator is deterministic code; no LLM decides which steps run.
- A fraud score is never presented as proof of fraud.

## Honesty
- Never invent results or metrics. Every number in docs/results must come from a command we ran.
- Log every change versus the starter project in `docs/MODIFICATIONS.md`.
- Update `HANDOFF.md` at the end of each work session.
