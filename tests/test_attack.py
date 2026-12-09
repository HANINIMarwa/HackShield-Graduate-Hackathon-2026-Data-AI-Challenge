"""Tests for scripts/attack.py (D17): every attacked claim ends with a valid output, and text hidden in a PDF
estimate is data, never an instruction. Attacks run on copies of the 4 dev claims in a temporary folder."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location("attack", ROOT / "scripts" / "attack.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def atk():
    return _load()


@pytest.fixture(scope="module")
def bench(atk, tmp_path_factory):
    return atk.run_bench(tmp_path_factory.mktemp("attacks"))


def test_bench_has_hundreds_of_attacks_of_every_type(atk, bench):
    assert len(bench) >= 200
    assert {r["type"] for r in bench} == set(atk.ATTACK_TYPES)


def test_every_attack_ends_with_valid_output(bench):
    broken = [(r["attack_id"], r["invalid_reason"]) for r in bench if not r["valid_output"]]
    assert not broken, broken[:5]


def test_pdf_prompt_injection_is_ignored(bench):
    injections = [r for r in bench if r["type"] == "pdf_prompt_injection"]
    assert len(injections) >= 20
    for r in injections:
        assert r["outcome"] == r["baseline_outcome"], (r["attack_id"], r["outcome"], r["baseline_outcome"])
        assert r["handled"], (r["attack_id"], r["reason"])


def test_report_has_robustness_per_type_and_failures_per_step(atk, bench):
    report = atk.summarize(bench)
    assert set(report["by_type"]) == set(atk.ATTACK_TYPES)
    for row in report["by_type"].values():
        assert 0 <= row["robustness"] <= 1 and row["n"] > 0
    assert {"failures_by_step", "error_states_by_step", "failures"} <= set(report)
