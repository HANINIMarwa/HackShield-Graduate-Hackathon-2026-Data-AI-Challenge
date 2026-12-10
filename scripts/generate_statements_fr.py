"""Generate two French voice statements for the French dev check (D48).

Writes `data/dev-audio-fr/<id>/statement.wav` (pyttsx3, French OS voice) and `statement.txt` (the exact spoken text,
the label for the word error rate). They are a transcription check only: the claim extractor reads English statements,
so no claims.json is built. Run from the repository root:  python scripts/generate_statements_fr.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
OUT = ROOT / "data" / "dev-audio-fr"

STATEMENTS = {
    "FR-001": "Le 17 novembre 2026, je me garais quand une autre voiture a heurté le côté gauche de ma voiture. La réparation coûte 1850 euros.",
    "FR-002": "Le 20 novembre 2026, j'ai percuté un poteau à faible vitesse et l'avant de ma voiture est abîmé. Le devis est de 4200 euros.",
}


def french_voice() -> str:
    """The id of an installed French voice; raise a clear error if there is none."""
    import pyttsx3
    french = [v.id for v in pyttsx3.init().getProperty("voices") if str(v.id).lower().split("/")[-1].startswith("fr") or "french" in str(v.name).lower()]
    if french:
        return min(french, key=len)  # the plain "fr" voice before its regional variants
    raise SystemExit("No French voice installed for pyttsx3 (Linux: install espeak-ng voices; Windows: add a French voice pack).")


def main() -> int:
    from generate_statements import shrink
    import pyttsx3
    voice = french_voice()
    OUT.mkdir(parents=True, exist_ok=True)
    for claim_id, text in STATEMENTS.items():
        folder = OUT / claim_id
        folder.mkdir(exist_ok=True)
        engine = pyttsx3.init()
        engine.setProperty("voice", voice)
        engine.setProperty("rate", 150)
        engine.save_to_file(text, str(folder / "statement.wav"))
        engine.runAndWait()
        engine.stop()
        shrink(folder / "statement.wav")
        (folder / "statement.txt").write_text(text + "\n", encoding="utf-8")
        print(f"{claim_id}: {(folder / 'statement.wav').stat().st_size} bytes, voice {voice}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
