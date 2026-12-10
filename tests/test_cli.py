"""Tests for the command line interface (src/vericlaim/cli.py)."""
import json
from pathlib import Path

import pytest

from vericlaim.cli import main, safe_name
from vericlaim.pipeline import DISCLAIMER

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _run_in_a_temporary_folder(tmp_path_factory, monkeypatch):
    """The CLI writes `traces/` relative to the current folder: keep it out of the repository."""
    monkeypatch.chdir(tmp_path_factory.mktemp("cwd"))
DECISION_FIELDS = {"claim_id", "decision", "route", "fraud_score", "fraud_signals", "eligible_amount_eur",
                   "citations", "confidence", "needs_human_review", "explanation"}


def test_output_shows_disclaimer(capsys, tmp_path):
    assert main(["--all", "--out", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "prototype, not a real insurance decision" in out.lower()  # D21
    assert out.count(DISCLAIMER) == 2  # at the top and at the bottom


def test_all_writes_one_json_per_claim_and_the_example_decision(capsys, tmp_path):
    assert main(["--all", "--out", str(tmp_path)]) == 0
    names = sorted(p.name for p in tmp_path.iterdir())
    assert names == ["CLM-SYN-001.json", "CLM-SYN-002.json", "CLM-SYN-003.json", "CLM-SYN-004.json",
                     "example-decision.json"]
    example = json.loads((tmp_path / "example-decision.json").read_text(encoding="utf-8"))
    assert DECISION_FIELDS <= set(example) and example["decision"] == "covered"
    result = json.loads((tmp_path / "CLM-SYN-003.json").read_text(encoding="utf-8"))
    assert result["decision"]["route"] == "fraud_review" and result["disclaimer"] == DISCLAIMER
    assert {"total", "validation", "arbiter"} <= set(result["timings_ms"])


def test_output_lists_decision_citations_fraud_and_timings(capsys, tmp_path):
    assert main(["--claim", "CLM-SYN-003", "--out", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    for needle in ("=== CLM-SYN-003 ===", "fraud_review", "Fraud score: 0.80", "Citations:", "C-04", "Timings (ms):",
                   "Clause retrieval v1", "Clause retrieval v2"):
        assert needle in out
    assert not (tmp_path / "example-decision.json").exists()  # only CLM-SYN-001 writes it


def test_single_claim_file(capsys, tmp_path):
    claim_file = ROOT / "data" / "sample-claim" / "claim.json"
    assert main(["--file", str(claim_file), "--out", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "human_review" in out and "invalid_input" in out  # the degraded demo case (unknown policy)


def test_unknown_claim_id_is_a_clean_error(capsys, tmp_path):
    assert main(["--claim", "CLM-NOPE", "--out", str(tmp_path)]) == 2
    captured = capsys.readouterr()
    assert "CLM-NOPE" in captured.err and "Traceback" not in captured.err and not list(tmp_path.iterdir())


def test_missing_data_folder_is_a_clean_error(capsys, tmp_path):
    assert main(["--all", "--data", str(tmp_path / "nope"), "--out", str(tmp_path)]) == 2
    assert "file not found" in capsys.readouterr().err


def test_broken_claim_file_is_a_clean_error(capsys, tmp_path):
    bad = tmp_path / "claim.json"
    bad.write_text("{not json", encoding="utf-8")
    assert main(["--file", str(bad), "--out", str(tmp_path)]) == 2
    assert "cannot read" in capsys.readouterr().err


def test_result_file_name_cannot_escape_the_output_folder():
    assert safe_name("../../etc/passwd") == "_.._etc_passwd"
    assert "/" not in safe_name("a/b\\c") and "\\" not in safe_name("a/b\\c") and safe_name("..") == "UNKNOWN"


def test_explain_prints_and_saves_the_counterfactual(capsys, tmp_path):
    assert main(["--claim", "CLM-SYN-003", "--explain", "--out", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "What would change it:" in out and "ev-form-amount" in out
    saved = json.loads((tmp_path / "CLM-SYN-003.json").read_text(encoding="utf-8"))
    assert saved["counterfactual"]["changed"] is True and saved["counterfactual"]["new_decision"]["decision"] == "covered"


def test_without_explain_there_is_no_counterfactual(capsys, tmp_path):
    assert main(["--claim", "CLM-SYN-003", "--out", str(tmp_path)]) == 0
    assert "What would change it" not in capsys.readouterr().out
    assert "counterfactual" not in json.loads((tmp_path / "CLM-SYN-003.json").read_text(encoding="utf-8"))


def test_claim_file_saved_with_a_bom_is_accepted(capsys, tmp_path):
    """Windows editors save JSON with a BOM; it must not be refused."""
    claim = (ROOT / "data" / "sample-claim" / "claim.json").read_text(encoding="utf-8")
    bom_file = tmp_path / "claim-bom.json"
    bom_file.write_bytes(b"\xef\xbb\xbf" + claim.encode("utf-8"))
    assert main(["--file", str(bom_file), "--out", str(tmp_path / "out")]) == 0
    assert "cannot read" not in capsys.readouterr().err


def test_file_pointing_to_a_folder_is_a_clean_error(capsys, tmp_path):
    assert main(["--file", str(tmp_path), "--out", str(tmp_path / "out")]) == 2
    captured = capsys.readouterr()
    assert "cannot read" in captured.err and "Traceback" not in captured.err
