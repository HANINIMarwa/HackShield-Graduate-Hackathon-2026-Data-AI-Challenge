"""Compare Whisper model sizes on the dev statements (D46): word error rate, year accuracy, latency.

Runs each size in its own process (the engine reads `VERICLAIM_WHISPER_MODEL` once), on `data/dev-audio/` only, and
writes `reports/whisper_compare.json`. The held-out set is NOT used and `reports/metrics.json` is not touched.
    python scripts/compare_whisper.py            # base and small
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
DATA = ROOT / "data" / "dev-audio"
OUT = ROOT / "reports" / "whisper_compare.json"
SIZES = ("base", "small")


def measure(size: str) -> dict:
    """One model size on every dev statement (run in a child process by `main`)."""
    os.environ["VERICLAIM_WHISPER_MODEL"] = size
    from vericlaim.extractors.whisper_asr import _model, whisper_transcriber
    from vericlaim.wer import word_error_rate
    sys.path.insert(0, str(ROOT / "scripts"))
    from audio_wer import facts
    started = time.perf_counter()
    _model()
    load = time.perf_counter() - started
    rows = []
    for claim in json.loads((DATA / "claims.json").read_text(encoding="utf-8")):
        folder = DATA / claim["claim_id"]
        label = (folder / "statement.txt").read_text(encoding="utf-8").strip()
        started = time.perf_counter()
        heard = whisper_transcriber(folder / "statement.wav")
        seconds = time.perf_counter() - started
        truth, got = facts(label), facts(heard)
        rows.append({"claim_id": claim["claim_id"], "wer": word_error_rate(label, heard), "seconds": seconds, "heard": heard,
                     "year": (truth["date"] or "")[:4] == (got["date"] or "x")[:4], "day_month": (truth["date"] or "")[5:] == (got["date"] or "x")[5:],
                     "amount": truth["amount"] == got["amount"], "sides": truth["sides"] == got["sides"]})
    n = len(rows)
    return {"model": size, "statements": n, "mean_wer": round(sum(r["wer"] for r in rows) / n, 3),
            "year_correct": sum(r["year"] for r in rows), "day_month_correct": sum(r["day_month"] for r in rows),
            "amount_correct": sum(r["amount"] for r in rows), "sides_correct": sum(r["sides"] for r in rows),
            "mean_seconds": round(sum(r["seconds"] for r in rows) / n, 2), "max_seconds": round(max(r["seconds"] for r in rows), 2),
            "load_seconds": round(load, 2), "rows": [{**r, "wer": round(r["wer"], 3), "seconds": round(r["seconds"], 2)} for r in rows]}


def main() -> int:
    if len(sys.argv) > 2 and sys.argv[1] == "--one":
        print(json.dumps(measure(sys.argv[2])))
        return 0
    results = []
    for size in SIZES:
        done = subprocess.run([sys.executable, __file__, "--one", size], capture_output=True, text=True, cwd=ROOT)
        if done.returncode:
            print(done.stderr[-600:], file=sys.stderr)
            return 1
        results.append(json.loads(done.stdout.strip().splitlines()[-1]))
    OUT.write_text(json.dumps({"set": "data/dev-audio (dev, 6 synthetic statements, one voice)", "device": "CPU int8, greedy decoding", "results": results},
                              indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for r in results:
        print(f"{r['model']:6} WER {r['mean_wer']:.3f}  year {r['year_correct']}/{r['statements']}  mean {r['mean_seconds']}s  max {r['max_seconds']}s  load {r['load_seconds']}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
