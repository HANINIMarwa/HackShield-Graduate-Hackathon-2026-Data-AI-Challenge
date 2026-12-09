"""scripts/generate_history.py (D44): ~200 synthetic past claims, planted rings, decoys, ground truth in a separate file."""
import importlib.util
import json
from pathlib import Path

import pytest

from vericlaim.network import find_ring, link_graph, load_history
from vericlaim.models import Claim
from vericlaim.pseudonym import is_pseudonym

ROOT = Path(__file__).resolve().parents[1]


def _generator():
    spec = importlib.util.spec_from_file_location("generate_history", ROOT / "scripts" / "generate_history.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("history")
    module = _generator()
    module.write_all(out / "history", out / "demo-ring")
    return out, module


def _labels(out):
    return json.loads((out / "history" / "ring_labels.json").read_text(encoding="utf-8"))


def _flagged(history, claim_id):
    """Leave-one-out: is the claim in a ring with the other past claims?"""
    own = next(c for c in history if c.claim_id == claim_id)
    claim = Claim.model_validate({"claim_id": claim_id, "policy_id": "P", "incident": {"date": "2026-01-01"},
                                  "identifiers": own.identifiers})
    return find_ring(link_graph(claim, [c for c in history if c.claim_id != claim_id]), claim_id) is not None


def test_history_has_about_two_hundred_claims_with_pseudonyms_only(built):
    out, _ = built
    text = (out / "history" / "claims.json").read_text(encoding="utf-8")
    history = load_history(out / "history")
    assert 190 <= len(history) <= 215 and len({c.claim_id for c in history}) == len(history)
    assert all(is_pseudonym(v) for c in history for v in c.identifiers.values())
    for raw_marker in ("+212", "MA64", "Rue", "Garage "):
        assert raw_marker not in text


def test_generator_is_deterministic_with_the_seed(built, tmp_path):
    out, module = built
    module.write_all(tmp_path / "history", tmp_path / "demo-ring")
    for name in ("claims.json", "ring_labels.json"):
        assert (tmp_path / "history" / name).read_bytes() == (out / "history" / name).read_bytes()


def test_labels_are_in_a_separate_file_and_name_existing_claims(built):
    out, _ = built
    labels, ids = _labels(out), {c.claim_id for c in load_history(out / "history")}
    assert 2 <= len(labels["rings"]) <= 3
    members = [i for ring in labels["rings"].values() for i in ring]
    assert members and set(members) <= ids and len(members) == len(set(members))
    assert {"couple", "busy_garage", "single_pairs", "single_trio", "household"} <= set(labels["decoys"])
    assert len(labels["decoys"]["household"]) == 3 and "hard_decoys" not in labels
    assert "ring" not in (out / "history" / "claims.json").read_text(encoding="utf-8").lower()


def test_every_planted_ring_member_is_found(built):
    out, _ = built
    history = load_history(out / "history")
    for name, members in _labels(out)["rings"].items():
        assert len(members) >= 3 and all(_flagged(history, m) for m in members), name


def test_decoys_are_not_flagged(built):
    out, _ = built
    history, decoys = load_history(out / "history"), _labels(out)["decoys"]
    for name in ("couple", "busy_garage", "single_pairs", "single_trio", "household"):
        ids = [i for group in decoys[name] for i in (group if isinstance(group, list) else [group])]
        assert ids and not any(_flagged(history, i) for i in ids), name


def test_all_decoy_and_ring_kinds_are_really_planted(built):
    out, _ = built
    decoys = _labels(out)["decoys"]
    assert len(decoys["busy_garage"]) >= 10  # a busy garage used by many honest clients
    assert len(decoys["couple"]) >= 2
    assert all(len(pair) == 2 for pair in decoys["single_pairs"]) and len(decoys["single_pairs"]) >= 3


def test_busy_garage_clients_share_only_the_garage(built):
    out, _ = built
    history = {c.claim_id: c for c in load_history(out / "history")}
    garage_ids = _labels(out)["decoys"]["busy_garage"]
    garages = {history[i].identifiers["garage"] for i in garage_ids}
    assert len(garages) == 1
    others = [{k: v for k, v in history[i].identifiers.items() if k != "garage"} for i in garage_ids]
    values = [v for d in others for v in d.values()]
    assert len(values) == len(set(values))


def test_demo_claim_shares_phone_and_bank_account_with_three_past_claims(built):
    out, _ = built
    demo = json.loads((out / "demo-ring" / "claims.json").read_text(encoding="utf-8"))
    assert [c["claim_id"] for c in demo] == ["CLM-DEMO-RING"]
    history = {c.claim_id: c for c in load_history(out / "history")}
    ring_a = _labels(out)["rings"]["RING-A"]
    assert len(ring_a) == 3
    ident = demo[0]["identifiers"]
    assert set(ident) == {"phone", "bank_account"} and all(is_pseudonym(v) for v in ident.values())
    for member in ring_a:
        assert history[member].identifiers["phone"] == ident["phone"] and history[member].identifiers["bank_account"] == ident["bank_account"]


def test_demo_claim_files_are_a_complete_dataset(built):
    out, _ = built
    demo = json.loads((out / "demo-ring" / "claims.json").read_text(encoding="utf-8"))[0]
    assert demo["incident"]["description"].lower().count("right") == 1
    assert (out / "demo-ring" / "policies.json").is_file()
    assert any(a.endswith("damage-left-side.svg") for a in demo["attachments"])
    assert any(a.endswith(".wav") for a in demo["attachments"])
    wav = next(a for a in demo["attachments"] if a.endswith(".wav"))
    assert (out / "demo-ring" / wav).is_file() and (out / "demo-ring" / wav).with_suffix(".txt").is_file()


def test_the_repository_copy_matches_the_generator():
    """data/history and data/demo-ring are the output of the generator with seed 42 (no hand edits)."""
    module = _generator()
    claims, labels, _ = module.build_history()
    committed = json.loads((ROOT / "data" / "history" / "claims.json").read_text(encoding="utf-8"))
    assert committed == claims
    assert json.loads((ROOT / "data" / "history" / "ring_labels.json").read_text(encoding="utf-8")) == labels
