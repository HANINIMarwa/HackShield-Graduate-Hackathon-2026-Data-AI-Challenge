"""Scale test: generate 1,000 synthetic claims (new seed, own folder, never data/eval) and time the pipeline on them.

The claims come from the dev generator `generate_claims.py` with its 40-claim scenario mix repeated 25 times and
a silent stand-in for the text-to-speech (the default `transcript` voice engine reads `statement.txt`, not the
audio). OCR is off and no vision model is used. Claims run one after the other in one process.

    python scripts/scale_test.py --generate     # writes data/scale-test/ (git-ignored)
    python scripts/scale_test.py --run --note "YOLO training was sharing the CPU"   # writes reports/scale.json
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import statistics
import sys
import time
import wave
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

DATA = ROOT / "data" / "scale-test"
OUT = ROOT / "reports" / "scale.json"
SEED = 2026
REPEAT = 25  # 40 scenario claims x 25 = 1,000


def silent_wav(text: str, wav: Path) -> None:
    """A 1 s silent mono 16 kHz WAV: the transcript engine only needs the file to exist and to hold audio frames."""
    with wave.open(str(wav), "wb") as f:
        f.setnchannels(1), f.setsampwidth(2), f.setframerate(16000)
        f.writeframes(b"\x00\x00" * 16000)


def generate(out: Path = DATA) -> int:
    """Write the 1,000 claims, their files and policies into `out`; return how many."""
    import generate_claims as gc

    gc.SCENARIOS = {name: n * REPEAT for name, n in gc.SCENARIOS.items()}
    return len(gc.generate(out, seed=SEED, speak=silent_wav))


def peak_memory_mb() -> float | None:
    """Peak resident memory of this process in MB (Linux/macOS: `resource`; Windows: `psutil` if installed)."""
    try:
        import resource
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return round(peak / (1024 * 1024 if sys.platform == "darwin" else 1024), 1)
    except ImportError:
        try:
            import psutil
            return round(psutil.Process().memory_info().peak_wset / 2**20, 1)
        except (ImportError, AttributeError):
            return None


def run(data: Path = DATA, note: str = "") -> dict:
    """Run every claim of `data`, one after the other, and return the measurements."""
    from vericlaim.cli import load_dataset
    from vericlaim.pipeline import process_claim

    os.environ.pop("VERICLAIM_OCR", None)
    os.environ["VERICLAIM_ASR"] = "transcript"
    claims, policies = load_dataset(data)
    millis, decisions, routes, failures = [], Counter(), Counter(), 0
    started = time.perf_counter()
    for raw in claims:
        t0 = time.perf_counter()
        try:
            result = process_claim(raw, policies, data)
            decisions[result.decision.decision] += 1
            routes[result.decision.route] += 1
        except Exception:  # a crash is a finding, counted, never hidden
            failures += 1
        millis.append((time.perf_counter() - t0) * 1000)
    elapsed = time.perf_counter() - started
    millis_sorted = sorted(millis)
    return {
        "claims": len(claims), "crashes": failures, "seconds_total": round(elapsed, 2),
        "claims_per_minute": round(len(claims) / elapsed * 60, 1),
        "latency_ms": {"mean": round(statistics.fmean(millis), 2), "p50": round(statistics.median(millis), 2),
                       "p95": round(millis_sorted[int(0.95 * (len(millis) - 1))], 2), "max": round(max(millis), 2)},
        "peak_memory_mb": peak_memory_mb(), "decisions": dict(decisions), "routes": dict(routes),
        "setup": {"voice_engine": "transcript", "ocr": "off", "vision_model": "none", "processes": 1, "seed": SEED,
                  "machine": {"cpu_count": os.cpu_count(), "platform": platform.platform(), "python": platform.python_version()},
                  "note": note},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--generate", action="store_true")
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--note", default="")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args(argv)
    if args.generate:
        print(f"{generate()} claims written to {DATA}")
    if args.run:
        result = run(note=args.note)
        args.out.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
        print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
