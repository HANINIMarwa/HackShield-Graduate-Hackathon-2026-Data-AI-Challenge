"""Tests for scripts/generate_claims.py (D31, D42): generated held-out claims with labels known by construction.

The generator is run in a temporary folder with a fake speaker (no OS voice needed), never on data/eval/.
"""
import importlib.util
import json
import wave
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import pytest

from vericlaim.models import Claim
from vericlaim.zones import sides_in

ROOT = Path(__file__).resolve().parents[1]
DECISIONS = {"covered", "not_covered", "undetermined"}
ROUTES = {"automatic", "human_review", "fraud_review"}
RISKS = {"low", "high", "unknown"}
CLAUSES = {"C-01", "C-02", "C-03", "C-04", "C-05"}


def _load_generator():
    spec = importlib.util.spec_from_file_location("generate_claims", ROOT / "scripts" / "generate_claims.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fake_speak(text: str, wav: Path) -> None:
    """Writes 0.1 s of silence instead of calling the OS voice."""
    with wave.open(str(wav), "wb") as f:
        f.setnchannels(1), f.setsampwidth(2), f.setframerate(16000)
        f.writeframes(b"\x00\x00" * 1600)


@pytest.fixture(scope="module")
def generated(tmp_path_factory):
    gen = _load_generator()
    out = tmp_path_factory.mktemp("generated")
    gen.generate(out, seed=42, speak=fake_speak)
    claims = json.loads((out / "claims.json").read_text(encoding="utf-8"))
    labels = {r["claim_id"]: r for r in json.loads((out / "expected-results.json").read_text(encoding="utf-8"))}
    policies = {p["policy_id"]: p for p in json.loads((out / "policies.json").read_text(encoding="utf-8"))}
    return gen, out, claims, labels, policies


def _red_shapes(svg: Path) -> int:
    root = ET.parse(svg).getroot()
    return sum(1 for el in root.iter() if (el.get("fill") or "").lower() == "#dc4b4b")


def _svg_words(svg: Path) -> str:
    root = ET.parse(svg).getroot()
    return " ".join(" ".join(el.itertext()) for el in root.iter() if el.tag.split("}")[-1] in ("title", "desc", "text"))


def test_generated_claim_is_valid(generated):
    _, out, claims, labels, policies = generated
    assert 35 <= len(claims) <= 45
    assert {c["claim_id"] for c in claims} == set(labels)
    for raw in claims:
        claim = Claim.model_validate(raw)
        assert claim.claim_id.startswith("CLM-GEN-")
        for att in claim.attachments:
            path = (out / att).resolve()
            assert path.is_file(), att
            assert out.resolve() in path.parents, f"attachment outside the set: {att}"
        label = labels[claim.claim_id]
        assert label["coverage_decision"] in DECISIONS
        assert label["route"] in ROUTES
        assert label["fraud_risk"] in RISKS
        assert set(label["required_citations"]) <= CLAUSES and label["required_citations"]
        if label["scenario"] != "unknown_policy":
            assert claim.policy_id in policies


def test_voice_statements_follow_d42_contract(generated):
    _, out, claims, labels, _ = generated
    with_voice = [c for c in claims if any(a.endswith(".wav") for a in c["attachments"])]
    assert len(with_voice) >= 4
    for c in with_voice:
        wav = next(out / a for a in c["attachments"] if a.endswith(".wav"))
        assert wav.name == "statement.wav"
        text = (wav.parent / "statement.txt").read_text(encoding="utf-8").strip()
        assert "euros" in text and ("2026" in text or "2025" in text)
        assert not any(a.endswith("statement.txt") for a in c["attachments"]), "a listed .txt is read as the estimate"


def test_photo_shows_declared_side_unless_conflict(generated):
    _, out, claims, labels, _ = generated
    for c in claims:
        svgs = [out / a for a in c["attachments"] if a.endswith(".svg")]
        scenario = labels[c["claim_id"]]["scenario"]
        if c["incident"]["type"] == "mechanical_failure":
            assert not svgs
            continue
        assert len(svgs) == 1, c["claim_id"]
        assert _red_shapes(svgs[0]) == 1
        declared = sides_in(c["incident"]["description"])
        shown = sides_in(_svg_words(svgs[0]))
        if scenario == "photo_side_conflict":
            assert declared & {"left", "right"} and shown & {"left", "right"}
            assert (declared & {"left", "right"}).isdisjoint(shown)
        else:
            assert declared <= shown | {"side"}, (c["claim_id"], declared, shown)


def test_labels_are_handler_ground_truth_with_notes(generated):
    _, _, claims, labels, _ = generated
    by_scenario = {}
    for r in labels.values():
        by_scenario.setdefault(r["scenario"], []).append(r)
    for r in by_scenario["photo_side_conflict"]:
        assert (r["coverage_decision"], r["route"], r["fraud_risk"]) == ("undetermined", "human_review", "low")
        assert "false positive" in r["notes"]
    for r in by_scenario["outside_period_contradicting_estimate"]:
        assert (r["route"], r["fraud_risk"]) == ("human_review", "high") and "false negative" in r["notes"]
    for r in by_scenario["voice_date_conflict"]:
        assert (r["route"], r["fraud_risk"]) == ("human_review", "low") and r["notes"]
    for r in labels.values():
        if r["coverage_decision"] == "covered":
            assert r["eligible_amount_eur"] > 0


def test_eligible_amount_is_estimate_minus_deductible(generated):
    _, out, claims, labels, policies = generated
    for c in claims:
        r = labels[c["claim_id"]]
        if r["coverage_decision"] != "covered":
            continue
        estimate = next(out / a for a in c["attachments"] if "repair-estimate" in a)
        if estimate.suffix == ".txt":
            amount = int(next(l for l in estimate.read_text(encoding="utf-8").splitlines() if l.startswith("Montant")).split()[3])
            assert r["eligible_amount_eur"] == amount - policies[c["policy_id"]]["deductible_eur"]


def test_scenario_mix_covers_every_case(generated):
    gen, _, _, labels, _ = generated
    counts = Counter(r["scenario"] for r in labels.values())
    assert set(counts) == set(gen.SCENARIOS)
    assert counts["honest_high_amount"] >= 3


def test_generation_is_deterministic(tmp_path):
    gen = _load_generator()
    a, b = tmp_path / "a", tmp_path / "b"
    gen.generate(a, seed=42, speak=fake_speak)
    gen.generate(b, seed=42, speak=fake_speak)
    files_a = sorted(p.relative_to(a) for p in a.rglob("*") if p.is_file())
    assert files_a == sorted(p.relative_to(b) for p in b.rglob("*") if p.is_file())
    for rel in files_a:
        assert (a / rel).read_bytes() == (b / rel).read_bytes(), rel
