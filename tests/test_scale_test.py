"""scripts/scale_test.py: the claim generator at scale, with a silent voice stand-in, and the measurements it writes."""
import importlib.util
import json
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _module():
    spec = importlib.util.spec_from_file_location("scale_test", ROOT / "scripts" / "scale_test.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_silent_wav_has_audio_frames(tmp_path):
    _module().silent_wav("hello", tmp_path / "a.wav")
    with wave.open(str(tmp_path / "a.wav"), "rb") as f:
        assert (f.getnchannels(), f.getframerate(), f.getnframes()) == (1, 16000, 16000)


def test_small_run_generates_runs_and_measures_without_touching_data_eval(tmp_path, monkeypatch):
    module = _module()
    monkeypatch.setattr(module, "REPEAT", 1)  # 40 claims instead of 1,000
    before = sorted(p.name for p in (ROOT / "data" / "eval").iterdir())
    assert module.generate(tmp_path) == 40
    result = module.run(tmp_path, note="test")
    assert result["claims"] == 40 and result["crashes"] == 0
    assert sum(result["decisions"].values()) == 40 and sum(result["routes"].values()) == 40
    latency = result["latency_ms"]
    assert 0 < latency["mean"] <= latency["max"] and latency["p50"] <= latency["p95"] <= latency["max"]
    assert result["claims_per_minute"] > 0 and result["setup"]["ocr"] == "off" and result["setup"]["note"] == "test"
    assert sorted(p.name for p in (ROOT / "data" / "eval").iterdir()) == before


def test_the_committed_scale_report_is_for_1000_claims_and_the_data_stays_out_of_git():
    report = ROOT / "reports" / "scale.json"
    if report.is_file():
        data = json.loads(report.read_text(encoding="utf-8"))
        assert data["claims"] == 1000 and data["crashes"] == 0 and data["setup"]["seed"] == 2026
    assert "data/scale-test/" in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
