"""Tamper-evident audit log (D50): a hash chain over the decisions that detects any edit."""
import json
from pathlib import Path

import pytest

from vericlaim.audit_log import GENESIS, append_decision, main, read_entries, verify, verify_entries, make_entry
from vericlaim.models import Decision

RESULTS = Path(__file__).resolve().parents[1] / "results"
IDS = ["CLM-SYN-001", "CLM-SYN-002", "CLM-SYN-003", "CLM-SYN-004"]


def _decisions():
    return [Decision.model_validate(json.loads((RESULTS / f"{i}.json").read_text(encoding="utf-8"))["decision"]) for i in IDS]


@pytest.fixture
def log(tmp_path):
    path = tmp_path / "audit.jsonl"
    for d in _decisions():
        append_decision(path, d)
    return path


def test_chain_links_every_entry_to_the_previous_one(log):
    entries = read_entries(log)
    assert [e["seq"] for e in entries] == [1, 2, 3, 4] and entries[0]["prev_hash"] == GENESIS
    assert all(entries[i]["prev_hash"] == entries[i - 1]["hash"] for i in range(1, 4))
    assert verify(log) == (True, 4, "")


def test_an_edited_decision_is_detected_and_named(log):
    lines = log.read_text(encoding="utf-8").splitlines()
    edited = json.loads(lines[1]); edited["route"] = "automatic"; edited["decision"] = "covered"
    lines[1] = json.dumps(edited)
    log.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ok, n, why = verify(log)
    assert not ok and "entry 2" in why and "edited" in why


def test_removed_inserted_or_reordered_lines_are_detected(log):
    lines = log.read_text(encoding="utf-8").splitlines()
    for broken in (lines[:1] + lines[2:], lines[:2] + lines[:1] + lines[2:], lines[1:], list(reversed(lines))):
        log.write_text("\n".join(broken) + "\n", encoding="utf-8")
        assert not verify(log)[0]


def test_a_rewritten_hash_breaks_the_next_link(log):
    entries = read_entries(log)
    entries[0] = make_entry(1, GENESIS, Decision.model_validate({**_decisions()[0].model_dump(mode="json"), "route": "automatic"}))
    ok, why = verify_entries(entries)
    assert not ok and "entry 2" in why  # entry 2 still points at the old hash of entry 1


def test_decision_digest_covers_every_field(tmp_path):
    first = _decisions()[0]
    other = Decision.model_validate({**first.model_dump(mode="json"), "explanation": first.explanation + " "})
    assert make_entry(1, GENESIS, first)["decision_digest"] != make_entry(1, GENESIS, other)["decision_digest"]


def test_verify_command_exit_codes(log, capsys):
    assert main(["verify", str(log)]) == 0 and "OK: 4 entries" in capsys.readouterr().out
    log.write_text(log.read_text(encoding="utf-8").replace("fraud_review", "automatic"), encoding="utf-8")
    assert main(["verify", str(log)]) == 1 and "TAMPERED" in capsys.readouterr().out
    assert main(["verify", str(log.parent / "missing.jsonl")]) == 2


def test_cli_appends_each_decision_to_the_audit_log(tmp_path):
    from vericlaim.cli import main as cli_main
    audit = tmp_path / "a.jsonl"
    assert cli_main(["--all", "--out", str(tmp_path / "r"), "--traces", str(tmp_path / "t"), "--audit", str(audit)]) == 0
    assert verify(audit)[:2] == (True, 4)


def test_exported_web_data_carries_a_verified_chain():
    data = json.loads((Path(__file__).resolve().parents[1] / "web" / "data" / "vericlaim.json").read_text(encoding="utf-8"))
    assert data["audit"]["verified"] and data["audit"]["entries"] == len(data["claims"])
    assert all(c["audit"]["seq"] == i + 1 for i, c in enumerate(data["claims"]))
