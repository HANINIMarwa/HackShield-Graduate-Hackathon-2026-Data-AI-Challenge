"""Store the real result of every attack on every dev claim for the static site (Attack lab "replay" mode, D59).

Runs the same `attack.run_attack` the live Attack lab uses (12 attack types x 4 dev claims) and writes
`web/data/attack_replay.json`, keyed "<attack>|<claim id>". Nothing is invented: a static page (GitHub Pages) shows
exactly what the server would answer, only without running it. Deterministic (the attack seed is fixed).

    python scripts/export_attack_replay.py
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
OUT = ROOT / "web" / "data" / "attack_replay.json"


def build() -> dict:
    """`{"<attack>|<claim>": run_attack result}` for every attack type and dev claim."""
    import attack as lab

    claims, _ = lab._dev_inputs()
    replay = {}
    for kind in lab.ATTACK_TYPES:
        for claim in claims:
            with tempfile.TemporaryDirectory(prefix="vericlaim-replay-") as work:  # a fresh folder per run, like the server
                replay[f"{kind}|{claim['claim_id']}"] = lab.run_attack(kind, claim["claim_id"], Path(work))
    return replay


def main(argv: list[str] | None = None) -> int:
    replay = build()
    OUT.write_text(json.dumps(replay, ensure_ascii=False, indent=0, sort_keys=True) + "\n", encoding="utf-8")
    print(f"{len(replay)} attack runs written to {OUT} ({OUT.stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
