"""Assemble docs/report/*.md in section order into reports/VeriClaim_report.pdf (draft).

Sections that are not written yet become a highlighted TODO placeholder; measured tables (audio WER, and the held-out
metrics once reports/metrics.json exists) are added from the files in reports/. Mermaid diagrams are drawn as images.
Run from the repository root:  python scripts/build_report.py [--out PATH]
Needs reportlab and matplotlib (requirements.txt). The PDF is git-ignored until the organizers say how to submit it.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=ROOT / "reports" / "VeriClaim_report.pdf")
    args = parser.parse_args(argv)
    from vericlaim.report_pdf import build_pdf
    todos = build_pdf(ROOT / "docs" / "report", ROOT / "reports", args.out)
    print(f"written: {args.out}")
    print(f"TODO sections ({len(todos)}): " + (", ".join(todos) if todos else "none"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
