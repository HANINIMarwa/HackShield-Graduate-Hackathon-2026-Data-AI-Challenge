"""Measure the speech recognition of the audio dev set (D42, stage B) and write `reports/audio_wer.json`.

For every claim of `data/dev-audio/`: the word error rate of faster-whisper against the label `statement.txt`,
the facts (date, side, amount) the rules read from the Whisper text compared with the label's facts, and the
decision the pipeline reaches with the `whisper` engine. These are DEV numbers on 6 synthetic statements spoken
by one synthetic voice: they show what the step does, not how it generalises.
Run from the repository root:  python scripts/audio_wer.py
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
DATA = ROOT / "data" / "dev-audio"
REPORT = ROOT / "reports" / "audio_wer.json"


def facts(text: str) -> dict:
    from vericlaim.extractors.audio import parse_spoken_amounts, parse_spoken_dates
    from vericlaim.zones import sides_in
    dates, amounts = parse_spoken_dates(text), parse_spoken_amounts(text)
    return {"date": dates[0].isoformat() if len(dates) == 1 else None,
            "amount": amounts[0] if len(amounts) == 1 else None,
            "sides": sorted(sides_in(text) - {"side"})}


def main() -> int:
    os.environ["VERICLAIM_ASR"] = "whisper"
    from vericlaim.extractors.whisper_asr import whisper_transcriber
    from vericlaim.models import Policy
    from vericlaim.pipeline import process_claim
    from vericlaim.wer import word_error_rate

    claims = json.loads((DATA / "claims.json").read_text(encoding="utf-8"))
    policies = [Policy.model_validate(p) for p in json.loads((DATA / "policies.json").read_text(encoding="utf-8"))]
    rows = []
    for claim in claims:
        folder = DATA / claim["claim_id"]
        label = (folder / "statement.txt").read_text(encoding="utf-8").strip()
        started = time.perf_counter()
        heard = whisper_transcriber(folder / "statement.wav")
        seconds = time.perf_counter() - started
        truth, got = facts(label), facts(heard)
        result = process_claim(claim, policies, DATA)
        rows.append({
            "claim_id": claim["claim_id"], "label": label, "whisper": heard,
            "wer": round(word_error_rate(label, heard), 3), "transcribe_seconds": round(seconds, 2),
            "facts_label": truth, "facts_whisper": got,
            "facts_correct": {"day_month": (truth["date"] or "")[5:] == (got["date"] or "x")[5:],
                              "year": (truth["date"] or "")[:4] == (got["date"] or "x")[:4],
                              "amount": truth["amount"] == got["amount"], "sides": truth["sides"] == got["sides"]},
            "decision": f"{result.decision.decision}/{result.decision.route}",
            "fraud_score": result.decision.fraud_score,
            "audio_issues": [i for i in result.store.consistency.issues if "voice statement" in i],
        })
    mean = round(sum(r["wer"] for r in rows) / len(rows), 3)
    report = {"engine": whisper_transcriber.engine, "set": "data/dev-audio (dev, 6 synthetic statements, one voice)",
              "mean_wer": mean, "rows": rows}
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{'claim':12} {'WER':>6}  day+month year  amount sides  decision (whisper engine)")
    for r in rows:
        ok = r["facts_correct"]
        print(f"{r['claim_id']:12} {r['wer']:6.3f}  {'ok' if ok['day_month'] else 'WRONG':9} {'ok' if ok['year'] else 'WRONG':5} "
              f"{'ok' if ok['amount'] else 'WRONG':6} {'ok' if ok['sides'] else 'WRONG':5}  {r['decision']}")
    print(f"mean WER {mean}  ({report['engine']})  -> {REPORT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
