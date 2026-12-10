"""scripts/audio_fields_fr.py: fields read from the French dev statements, right / wrong / missing (D58)."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _module():
    spec = importlib.util.spec_from_file_location("audio_fields_fr", ROOT / "scripts" / "audio_fields_fr.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_exact_french_text_gives_every_field_right():
    result = _module().measure()["exact text"]
    assert result["statements"] == 2
    assert all(counts == {"right": 2, "wrong": 0, "missing": 0} for counts in result["fields"].values())


def test_a_misheard_field_is_missing_or_wrong_never_silently_right():
    module = _module()
    wav = ROOT / "data" / "dev-audio-fr" / "FR-002" / "statement.wav"
    heard = "Le main novembre 2006, j'ai percuté un poteau et m'étais sur la main de ma voiture. Le demi est de 2400 euros."
    got = module.read_fields(heard, wav)
    verdict = module.judge(got, module.TRUTH["FR-002"])
    assert verdict == {"date": "missing", "amount": "wrong", "side": "missing"}


def test_the_committed_report_matches_a_fresh_measurement():
    saved = json.loads((ROOT / "reports" / "audio_fields_fr.json").read_text(encoding="utf-8"))
    assert saved == _module().measure()
