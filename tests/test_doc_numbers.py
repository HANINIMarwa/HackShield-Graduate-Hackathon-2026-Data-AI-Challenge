"""The numbers quoted in the README, the report and the cards must match reports/*.json and the real test count."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _checker():
    spec = importlib.util.spec_from_file_location("check_doc_numbers", ROOT / "scripts" / "check_doc_numbers.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_quoted_numbers_match_the_report_files_and_the_test_count():
    assert _checker().check() == []


def test_the_checker_catches_a_stale_number(tmp_path, monkeypatch):
    module = _checker()
    stale = tmp_path / "doc.md"
    stale.write_text("We have 1 tests.", encoding="utf-8")
    monkeypatch.setattr(module, "facts", lambda: [("tests collected", ["669 tests"], [stale])])
    problems = module.check()
    assert len(problems) == 1 and "tests collected" in problems[0]
