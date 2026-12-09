"""The held-out evaluation set `data/eval/` is valid, separate from the dev set, and frozen (D7, D31).

`data/eval/FROZEN.sha256` lists the SHA-256 of every file of the set (sha256sum format, paths relative to
`data/eval/`). Any change, addition or removal of a file breaks `test_eval_set_matches_frozen_hashes`.
Check by hand on Linux:  cd data/eval && sha256sum -c FROZEN.sha256
"""
import hashlib
import json
from pathlib import Path

import pytest

from vericlaim.models import Claim, Policy

ROOT = Path(__file__).resolve().parents[1]
EVAL = ROOT / "data" / "eval"
DEV = ROOT / "data" / "synthetic-dataset"
FROZEN = EVAL / "FROZEN.sha256"
GROUPS = {"hand-labelled": (EVAL, 16), "generated": (EVAL / "generated", 40)}
CLAUSES = {"C-01", "C-02", "C-03", "C-04", "C-05"}


def _json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _all_files() -> list[str]:
    return sorted(p.relative_to(EVAL).as_posix() for p in EVAL.rglob("*") if p.is_file() and p != FROZEN)


@pytest.mark.parametrize("group", GROUPS)
def test_eval_set_is_valid(group):
    folder, size = GROUPS[group]
    claims = [Claim.model_validate(c) for c in _json(folder / "claims.json")]
    policies = {Policy.model_validate(p).policy_id for p in _json(folder / "policies.json")}
    labels = {r["claim_id"]: r for r in _json(folder / "expected-results.json")}
    assert len(claims) == size
    assert [c.claim_id for c in claims] == list(labels), "one label per claim, same order"
    for claim in claims:
        for att in claim.attachments:
            path = (folder / att).resolve()
            assert path.is_file(), (claim.claim_id, att)
            assert (ROOT / "data").resolve() in path.parents
        r = labels[claim.claim_id]
        assert r["coverage_decision"] in {"covered", "not_covered", "undetermined"}
        assert r["route"] in {"automatic", "human_review", "fraud_review"}
        assert r["fraud_risk"] in {"low", "high", "unknown"}
        assert r["required_citations"] and set(r["required_citations"]) <= CLAUSES
        assert r["scenario"]
        if r["scenario"] != "unknown_policy":
            assert claim.policy_id in policies
        if r["coverage_decision"] == "covered":
            assert r["eligible_amount_eur"] > 0


def test_eval_ids_do_not_overlap_dev():
    dev = {c["claim_id"] for c in _json(DEV / "claims.json")}
    held_out = [c["claim_id"] for folder, _ in GROUPS.values() for c in _json(folder / "claims.json")]
    assert len(held_out) == len(set(held_out)) == 56
    assert dev.isdisjoint(held_out)
    dev_claims = [{k: v for k, v in c.items() if k != "claim_id"} for c in _json(DEV / "claims.json")]
    for folder, _ in GROUPS.values():
        for c in _json(folder / "claims.json"):
            assert {k: v for k, v in c.items() if k != "claim_id"} not in dev_claims, c["claim_id"]


def test_eval_set_matches_frozen_hashes():
    frozen = {}
    for line in FROZEN.read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        frozen[name] = digest
    assert sorted(frozen) == _all_files(), "a file was added to or removed from data/eval/ after the freeze"
    for name, digest in frozen.items():
        assert hashlib.sha256((EVAL / name).read_bytes()).hexdigest() == digest, f"changed after the freeze: {name}"
