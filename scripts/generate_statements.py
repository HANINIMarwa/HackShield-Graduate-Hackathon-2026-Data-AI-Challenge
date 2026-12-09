"""Generate the synthetic voice statements of the audio dev set (D42, stage B).

For each claim of `data/dev-audio/` this writes `<claim_id>/statement.wav` (spoken with pyttsx3, i.e. the OS voice)
and `<claim_id>/statement.txt` (the exact spoken text, the label for the word error rate), and rebuilds
`data/dev-audio/claims.json` from the four synthetic dev claims plus two claims whose statement contradicts the form.
Run from the repository root:  python scripts/generate_statements.py
Same contract as the held-out set: only the `.wav` is listed in the attachments (a `.txt` would be read as the
repair estimate).
"""
from __future__ import annotations

import copy
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC = ROOT / "data" / "synthetic-dataset"
OUT = ROOT / "data" / "dev-audio"

STATEMENTS = {
    "CLM-SYN-001": "On 17 November 2026 I was parking and another car hit the left side of my car. The repair costs 1850 euros.",
    "CLM-SYN-002": "On 20 November 2026 I hit a pole at low speed and the front of my car is damaged. The cost is 4200 euros.",
    "CLM-SYN-003": "On 25 November 2026 I found major damage on the left side of my car after the night. The cost is 9800 euros.",
    "CLM-SYN-004": "On 28 November 2026 the engine of my car failed. There was no collision. The repair costs 3100 euros.",
    # contradicting statements, built on CLM-SYN-001
    "CLM-AUD-005": "On 17 November 2026 I was parking and another car hit the right side of my car. The repair costs 1850 euros.",
    "CLM-AUD-006": "On 19 November 2026 I was parking and another car hit the left side of my car. The repair costs 1850 euros.",
}
BASE = {"CLM-AUD-005": "CLM-SYN-001", "CLM-AUD-006": "CLM-SYN-001"}


def speak(text: str, wav: Path) -> None:
    import pyttsx3
    engine = pyttsx3.init()
    engine.setProperty("rate", 150)
    engine.save_to_file(text, str(wav))
    engine.runAndWait()
    engine.stop()


def shrink(wav: Path, rate: int = 16000, silence: int = 300) -> None:
    """Rewrite a WAV as mono 16-bit 16 kHz (what Whisper reads) without the silence at both ends: about 2x smaller."""
    import wave

    import numpy as np
    with wave.open(str(wav), "rb") as f:
        channels, width, source_rate, frames = f.getnchannels(), f.getsampwidth(), f.getframerate(), f.readframes(f.getnframes())
    if width != 2:
        raise ValueError(f"{wav.name}: expected 16-bit samples, got {8 * width}-bit")
    samples = np.frombuffer(frames, dtype="<i2").reshape(-1, channels).mean(axis=1)
    loud = np.flatnonzero(np.abs(samples) > silence)
    if loud.size:
        samples = samples[loud[0]:loud[-1] + 1]
    target = int(len(samples) * rate / source_rate)
    resampled = np.interp(np.linspace(0, len(samples) - 1, target), np.arange(len(samples)), samples)
    with wave.open(str(wav), "wb") as f:
        f.setnchannels(1), f.setsampwidth(2), f.setframerate(rate)
        f.writeframes(np.round(resampled).astype("<i2").tobytes())


def main() -> int:
    claims = {c["claim_id"]: c for c in json.loads((SYNTHETIC / "claims.json").read_text(encoding="utf-8"))}
    OUT.mkdir(parents=True, exist_ok=True)
    shutil.copy(SYNTHETIC / "policies.json", OUT / "policies.json")
    built = []
    for claim_id, text in STATEMENTS.items():
        folder = OUT / claim_id
        folder.mkdir(exist_ok=True)
        speak(text, folder / "statement.wav")
        shrink(folder / "statement.wav")
        (folder / "statement.txt").write_text(text + "\n", encoding="utf-8")
        claim = copy.deepcopy(claims[BASE.get(claim_id, claim_id)])
        claim["claim_id"] = claim_id
        claim["attachments"] = list(claim["attachments"]) + [f"{claim_id}/statement.wav"]
        built.append(claim)
        print(f"{claim_id}: {(folder / 'statement.wav').stat().st_size} bytes")
    (OUT / "claims.json").write_text(json.dumps(built, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
