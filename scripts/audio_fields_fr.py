"""Fields (date, side, amount) read from the 2 French dev statements: right, wrong or missing (D58).

Reads three transcripts of each statement: the exact text (`transcript` engine), and what Whisper "base" and "small"
heard, taken from `reports/audio_wer_fr.json` (run `scripts/audio_wer_fr.py` first; Whisper is not run again here).
The same extractor as for English statements reads each transcript. Writes `reports/audio_fields_fr.json`.
A date heard with the wrong year counts as right when its day and month are right, like the consistency check does
for recognised speech (D42). 2 statements, one synthetic voice: a sanity check, not a benchmark.

    python scripts/audio_fields_fr.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from vericlaim.extractors.audio import extract_audio  # noqa: E402

DATA = ROOT / "data" / "dev-audio-fr"
ASR_REPORT = ROOT / "reports" / "audio_wer_fr.json"
OUT = ROOT / "reports" / "audio_fields_fr.json"
TRUTH = {  # what each statement says (see scripts/generate_statements_fr.py): date, amount, lateral / longitudinal side
    "FR-001": {"date": "2026-11-17", "amount": 1850, "sides": {"left"}},
    "FR-002": {"date": "2026-11-20", "amount": 4200, "sides": {"front"}},
}


def read_fields(transcript: str, wav: Path) -> dict:
    """The date as `YYYY-MM-DD` or `MM-DD`, the amount and the axes named, from one transcript (None when absent)."""
    evidences, _ = extract_audio(wav, lambda path: transcript)
    by_id = {e.evidence_id: e.attributes for e in evidences}
    date = by_id.get("ev-audio-date", {})
    day = date.get("statement_date") or (f"{date['statement_month']:02d}-{date['statement_day']:02d}" if "statement_day" in date else None)
    sides = set(by_id.get("ev-audio-side", {}).get("sides", [])) & {"left", "right", "front", "rear"}
    return {"date": day, "amount": by_id.get("ev-audio-amount", {}).get("amount_eur"), "sides": sorted(sides) or None}


def judge(got: dict, truth: dict) -> dict:
    """`right`, `wrong` or `missing` per field (the date is compared on day and month only)."""
    def verdict(value, ok):
        return "missing" if value is None else "right" if ok else "wrong"
    return {"date": verdict(got["date"], got["date"] is not None and got["date"][-5:] == truth["date"][-5:]),
            "amount": verdict(got["amount"], got["amount"] == truth["amount"]),
            "side": verdict(got["sides"], set(got["sides"] or []) == truth["sides"])}


def measure() -> dict:
    """Judge the fields of every transcript source; return rows and per-source totals."""
    asr = json.loads(ASR_REPORT.read_text(encoding="utf-8"))
    sources = {"exact text": {cid: (DATA / cid / "statement.txt").read_text(encoding="utf-8").strip() for cid in TRUTH}}
    for name in ("whisper-small-int8", "whisper-base-int8"):
        if name in asr:
            sources[name] = {row["claim_id"]: row["fr"]["whisper"] for row in asr[name]["rows"]}
    result = {}
    for source, texts in sources.items():
        rows = []
        for cid, truth in TRUTH.items():
            got = read_fields(texts[cid], DATA / cid / "statement.wav")
            rows.append({"claim_id": cid, "transcript": texts[cid], "read": got, "verdict": judge(got, truth)})
        totals = {k: {v: sum(r["verdict"][k] == v for r in rows) for v in ("right", "wrong", "missing")} for k in ("date", "amount", "side")}
        result[source] = {"statements": len(rows), "fields": totals, "rows": rows}
    return result


def main() -> int:
    result = measure()
    OUT.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for source, data in result.items():
        print(source, json.dumps(data["fields"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
