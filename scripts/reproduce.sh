#!/usr/bin/env bash
# Rebuild everything that can be rebuilt from a fresh clone, in one command (Linux / macOS):  scripts/reproduce.sh
# Steps: venv + requirements, the dev claims through the pipeline, dev metrics, the web data, the report PDF, the audit log check.
# DEV ONLY: the held-out set is never run (no --held-out) and the committed baseline reports/metrics.json is not touched:
# everything is written to reports/reproduced/ (git-ignored). Use --skip-install when the venv already has the requirements.
set -euo pipefail
cd "$(dirname "$0")/.."
OUT=reports/reproduced
if [ "${1:-}" != "--skip-install" ]; then
  [ -d venv ] || python3 -m venv venv
  venv/bin/python -m pip install -q --upgrade pip
  venv/bin/python -m pip install -q -r requirements.txt
fi
PY=venv/bin/python
rm -rf "$OUT" && mkdir -p "$OUT"
echo "1/5 dev claims through the pipeline"
"$PY" -m vericlaim.cli --all --out "$OUT/results" --traces "$OUT/traces" --audit "$OUT/audit-log.jsonl" > "$OUT/cli.txt"
echo "2/5 dev metrics (no held-out)"
"$PY" scripts/evaluate.py --out "$OUT/metrics"
echo "3/5 web data"
"$PY" scripts/export_web_data.py --out "$OUT/web-data"
echo "4/5 report PDF"
"$PY" scripts/build_report.py --out "$OUT/VeriClaim_report.pdf"
echo "5/5 audit log"
"$PY" -m vericlaim.audit_log verify "$OUT/audit-log.jsonl"
echo "Done. Everything is in $OUT/ (open the demo with: $PY scripts/serve_web.py)"
