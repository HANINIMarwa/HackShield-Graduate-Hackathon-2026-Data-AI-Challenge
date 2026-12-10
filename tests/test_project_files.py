"""The repository ships its checks: CI workflow, local check scripts, and the reproduce scripts."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_ci_runs_ruff_pytest_and_coverage_on_our_branch():
    ci = (ROOT / "ci" / "github-actions-ci.yml").read_text(encoding="utf-8")
    assert "BRANCH_CopyPasteFC" in ci and "ruff check" in ci and "pytest" in ci and "--cov" in ci and "main" not in ci.split("branches:")[1].split("]")[0]


def test_local_check_commands_exist_for_linux_and_windows():
    assert "ruff check" in (ROOT / "Makefile").read_text(encoding="utf-8")
    assert "pytest" in (ROOT / "scripts" / "check.sh").read_text(encoding="utf-8")
    assert "pytest" in (ROOT / "scripts" / "check.ps1").read_text(encoding="utf-8")
    dev = (ROOT / "requirements-dev.txt").read_text(encoding="utf-8")
    assert "ruff" in dev and "pytest-cov" in dev
