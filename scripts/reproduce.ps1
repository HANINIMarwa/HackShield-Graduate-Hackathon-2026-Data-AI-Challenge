# Rebuild everything that can be rebuilt from a fresh clone, in one command (Windows PowerShell):  scripts\reproduce.ps1
# Same steps as reproduce.sh: venv + requirements, dev claims, dev metrics (never the held-out set), web data, report PDF, audit check.
# Output goes to reports\reproduced\ (git-ignored); the committed baseline reports\metrics.json is not touched.
# Use -SkipInstall when the venv already has the requirements.
param([switch]$SkipInstall)
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$Out = "reports\reproduced"
if (-not $SkipInstall) {
  if (-not (Test-Path venv)) { python -m venv venv }
  & venv\Scripts\python.exe -m pip install -q --upgrade pip
  & venv\Scripts\python.exe -m pip install -q -r requirements.txt
}
$Py = "venv\Scripts\python.exe"
if (Test-Path $Out) { Remove-Item -Recurse -Force $Out }
New-Item -ItemType Directory -Force $Out | Out-Null
function Step($label, [scriptblock]$cmd) { Write-Host $label; & $cmd; if ($LASTEXITCODE -ne 0) { throw "step failed: $label" } }
Step "1/5 dev claims through the pipeline" { & $Py -m vericlaim.cli --all --out "$Out\results" --traces "$Out\traces" --audit "$Out\audit-log.jsonl" | Out-File -Encoding utf8 "$Out\cli.txt" }
Step "2/5 dev metrics (no held-out)" { & $Py scripts\evaluate.py --out "$Out\metrics" }
Step "3/5 web data" { & $Py scripts\export_web_data.py --out "$Out\web-data" }
Step "4/5 report PDF" { & $Py scripts\build_report.py --out "$Out\VeriClaim_report.pdf" }
Step "5/5 audit log" { & $Py -m vericlaim.audit_log verify "$Out\audit-log.jsonl" }
Write-Host "Done. Everything is in $Out\ (open the demo with: $Py scripts\serve_web.py)"
