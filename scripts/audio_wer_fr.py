"""Word error rate of faster-whisper on the two French dev statements (D48); writes `reports/audio_wer_fr.json`.

Transcribes `data/dev-audio-fr/` with the language set to French and, for contrast, with English forced (what the
default pipeline would do). DEV numbers on 2 synthetic statements: a sanity check, not a benchmark.
One entry per model size in the report (set `VERICLAIM_WHISPER_MODEL`).
Run from the repository root:  python scripts/audio_wer_fr.py
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
DATA = ROOT / "data" / "dev-audio-fr"
REPORT = ROOT / "reports" / "audio_wer_fr.json"


def main() -> int:
    os.environ["VERICLAIM_ASR"] = "whisper"
    from vericlaim.extractors import whisper_asr
    from vericlaim.wer import word_error_rate

    rows = []
    for folder in sorted(p for p in DATA.iterdir() if p.is_dir()):
        label = (folder / "statement.txt").read_text(encoding="utf-8").strip()
        row = {"claim_id": folder.name, "label": label}
        for language in ("fr", "en"):
            whisper_asr.LANGUAGE = language
            started = time.perf_counter()
            heard = whisper_asr.whisper_transcriber(folder / "statement.wav")
            row[language] = {"whisper": heard, "wer": round(word_error_rate(label, heard), 3),
                             "seconds": round(time.perf_counter() - started, 2)}
        rows.append(row)
    summary = {lang: round(sum(r[lang]["wer"] for r in rows) / len(rows), 3) for lang in ("fr", "en")}
    saved = json.loads(REPORT.read_text(encoding="utf-8")) if REPORT.is_file() else {}
    saved[f"whisper-{whisper_asr.MODEL_SIZE}-{whisper_asr.COMPUTE_TYPE}"] = {"n": len(rows), "mean_wer": summary, "rows": rows}
    REPORT.write_text(json.dumps(saved, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for r in rows:
        print(f"{r['claim_id']}: WER fr {r['fr']['wer']:.3f} | en forced {r['en']['wer']:.3f}\n  fr: {r['fr']['whisper']}")
    print("mean WER", summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
