"""Measure how well the repair-estimate fields are read: text PDF versus scanned PDF read by OCR (D57).

Uses the dev OCR set `data/dev-ocr/` (see `generate_ocr_set.py`; never `data/eval/`). A field counts as right when
its value equals the truth exactly; for the zone the table also gives the match once spaces are ignored (OCR
often drops them). Writes `reports/ocr_metrics.json`.

    python scripts/evaluate_ocr.py            # needs rapidocr-onnxruntime
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from vericlaim.extractors import ocr  # noqa: E402
from vericlaim.extractors.estimate import extract_estimate  # noqa: E402

DATA = ROOT / "data" / "dev-ocr"
OUT = ROOT / "reports" / "ocr_metrics.json"
FIELDS = {"amount_eur": "ev-pdf-estimate-amount", "estimate_date": "ev-pdf-estimate-date", "zone": "ev-pdf-estimate-zone"}


def evaluate(data: Path = DATA) -> dict:
    """Read every file of `truth.json`; return per-kind field accuracy, mean confidence and mean time."""
    truth = json.loads((data / "truth.json").read_text(encoding="utf-8"))
    rows = {}
    for row in truth:
        scan = row["kind"] != "text"
        start = time.perf_counter()
        evidences, errors = extract_estimate(data / row["file"], ocr_on=scan)
        seconds = time.perf_counter() - start
        by_id = {e.evidence_id: e for e in evidences}
        got = {field: by_id[eid].attributes.get(field) if eid in by_id else None for field, eid in FIELDS.items()}
        rows.setdefault(row["kind"], []).append({
            "file": row["file"], "seconds": round(seconds, 3), "errors": [e.detail for e in errors],
            "confidence": min((e.confidence for e in evidences), default=None),
            "right": {f: got[f] == row[f] for f in FIELDS},
            "wrong_value": {f: got[f] is not None and got[f] != row[f] for f in ("amount_eur", "estimate_date")},
            "zone_right_ignoring_spaces": (got["zone"] or "").replace(" ", "") == row["zone"].replace(" ", ""),
            "got": got})
    summary = {}
    for kind, items in rows.items():
        n = len(items)
        summary[kind] = {
            "files": n,
            **{f"{f}_accuracy": round(sum(i["right"][f] for i in items) / n, 3) for f in FIELDS},
            "zone_accuracy_ignoring_spaces": round(sum(i["zone_right_ignoring_spaces"] for i in items) / n, 3),
            "amount_or_date_wrong_value": sum(any(i["wrong_value"].values()) for i in items),
            "all_three_fields_right": round(sum(all(i["right"].values()) for i in items) / n, 3),
            "mean_seconds_per_file": round(sum(i["seconds"] for i in items) / n, 3),
            "min_confidence": min((i["confidence"] for i in items if i["confidence"] is not None), default=None)}
    return {"note": "dev OCR set, 3 estimates x (text, clean scan, noisy scan); OCR engine rapidocr-onnxruntime 1.2.3, "
                    "off by default; scan confidence is capped at %.2f, text at 0.99" % ocr.OCR_CONFIDENCE,
            "summary": summary, "files": rows}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args(argv)
    result = evaluate()
    args.out.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result["summary"], indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
