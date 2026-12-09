"""Tests for the evidence graph (src/vericlaim/evidence_graph.py, D19): decision -> rule -> evidence -> source line."""
import json
from pathlib import Path

import pytest

from vericlaim.evidence_graph import build_graph, source_line, to_dot
from vericlaim.models import Policy
from vericlaim.pipeline import process_claim

ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC = ROOT / "data" / "synthetic-dataset"
SAMPLE = ROOT / "data" / "sample-claim"
ROOTS = [SYNTHETIC, SAMPLE]
RAW = json.loads((SYNTHETIC / "claims.json").read_text(encoding="utf-8"))
POLICIES = [Policy.model_validate(p) for p in json.loads((SYNTHETIC / "policies.json").read_text(encoding="utf-8"))]


@pytest.fixture(scope="module")
def results():
    return {c["claim_id"]: process_claim(c, POLICIES, SYNTHETIC).to_json_dict() for c in RAW}


def _line_of(path: Path, needle: str, after: str = "") -> int:
    lines = path.read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(lines) if after in line) if after else 0
    return next(i for i in range(start, len(lines)) if needle in lines[i]) + 1


def test_source_line_of_a_labelled_estimate_line():
    found = source_line("repair-estimate.txt#Montant total TTC", ROOTS)
    assert found["found"] and found["file"] == "repair-estimate.txt"
    assert found["line_no"] == _line_of(SAMPLE / "repair-estimate.txt", "Montant total TTC")
    assert "1850" in found["text"]


def test_source_line_of_a_claim_field_and_a_policy_field():
    found = source_line("claims.json#/CLM-SYN-003/incident/date", ROOTS)
    assert found["found"] and '"2026-11-25"' in found["text"]
    assert found["line_no"] == _line_of(SYNTHETIC / "claims.json", '"date"', after='"CLM-SYN-003"')
    found = source_line("policies.json#/POL-SYN-AUTO-003/deductible_eur", ROOTS)
    assert found["found"] and "750" in found["text"]
    assert found["line_no"] == _line_of(SYNTHETIC / "policies.json", '"deductible_eur"', after='"POL-SYN-AUTO-003"')
    assert source_line("policies.json#/POL-SYN-AUTO-001/effective_from..effective_to", ROOTS)["found"]


def test_source_line_of_a_clause_and_of_a_validation_reference():
    found = source_line("contracts/auto-policy-synthetic.md#C-04", ROOTS)
    assert found["found"] and "Clause C-04" in found["text"]
    assert found["line_no"] == _line_of(SYNTHETIC / "contracts" / "auto-policy-synthetic.md", "Clause C-04")
    found = source_line("CLM-SYN-002#/attachments", ROOTS)  # validation evidences point at the claim itself
    assert found["found"] and found["file"] == "claims.json" and "attachments" in found["text"]


@pytest.mark.parametrize("ref", ["../../../../etc/passwd#x", "/etc/passwd#x", "..\\..\\secret.txt#x", None, "", "#", "nowhere.txt#x",
                                 "claims.json#/CLM-NOPE/incident/date", "repair-estimate.txt#No such label"])
def test_source_line_never_raises_and_stays_inside_the_roots(ref):
    found = source_line(ref, ROOTS)
    assert found["found"] is False and found["text"] is None


def test_graph_links_decision_rule_evidence_and_source(results):
    result = results["CLM-SYN-001"]
    graph = build_graph(result, ROOTS)
    nodes = {n["id"]: n for n in graph["nodes"]}
    assert nodes["decision"]["kind"] == "decision" and "covered" in nodes["decision"]["label"]
    assert nodes["rule"]["kind"] == "rule" and "rule 5" in nodes["rule"]["label"].lower()
    edges = {(e["from"], e["to"]) for e in graph["edges"]}
    assert ("decision", "rule") in edges
    for citation in result["decision"]["citations"]:
        assert nodes[citation]["kind"] in {"evidence", "clause"}
        assert ("rule", citation) in edges and (citation, f"src:{citation}") in edges
        assert nodes[f"src:{citation}"]["kind"] == "source"


def test_every_citation_of_every_case_has_a_chain_with_a_source_line(results):
    for claim_id, result in results.items():
        chains = build_graph(result, ROOTS)["chains"]
        assert [c["citation"] for c in chains] == result["decision"]["citations"], claim_id
        for chain in chains:
            assert chain["decision"] and chain["rule"] and chain["evidence"]["claim"]
            assert chain["source"]["found"], (claim_id, chain["citation"], chain["source"])


def test_estimate_evidence_chain_reaches_the_raw_estimate_line(results):
    chain = next(c for c in build_graph(results["CLM-SYN-001"], ROOTS)["chains"]
                 if c["citation"] == "ev-pdf-estimate-amount")
    assert chain["source"]["file"] == "repair-estimate.txt" and "1850" in chain["source"]["text"]


def test_graph_is_complete_without_any_raw_file(results):
    graph = build_graph(results["CLM-SYN-003"], [])
    sources = [n for n in graph["nodes"] if n["kind"] == "source"]
    assert sources and not any(n["source"]["found"] for n in sources)
    assert {n["id"] for n in graph["nodes"]} >= {"decision", "rule"}


def test_dot_output_is_escaped_and_lists_every_edge(results):
    graph = build_graph(results["CLM-SYN-003"], ROOTS)
    dot = to_dot(graph)
    assert dot.startswith("digraph") and dot.rstrip().endswith("}")
    assert dot.count("->") == len(graph["edges"])
    graph["nodes"][0]["label"] = 'a "quoted" label\nnext line'
    assert '\\"quoted\\"' in to_dot(graph)


def test_dot_has_no_named_graph_and_a_rounded_rule_box(results):
    dot = to_dot(build_graph(results["CLM-SYN-001"], ROOTS))
    assert dot.startswith("digraph {") and "diamond" not in dot
    assert 'shape=box, style="filled,rounded"' in dot


def test_photo_evidences_are_in_the_graph_and_point_at_the_svg_line():
    found = source_line("damage-left-side.svg#damage", ROOTS)
    assert found["found"] and found["file"] == "damage-left-side.svg" and "#dc4b4b" in found["text"]
    assert found["line_no"] == _line_of(SAMPLE / "damage-left-side.svg", "#dc4b4b")
    clear = source_line("damage-front-bumper.svg#title", ROOTS)
    assert clear["found"] and "<title" in clear["text"]


def test_photo_evidence_is_cited_in_a_photo_conflict_decision():
    raw = dict(RAW[0], claim_id="CLM-PHOTO-X", incident=dict(RAW[0]["incident"], description="Impact on the right side."))
    result = process_claim(raw, POLICIES, SYNTHETIC).to_json_dict()
    graph = build_graph(result, ROOTS)
    node = next(n for n in graph["nodes"] if n["id"] == "ev-photo-left-side")
    assert node["kind"] == "evidence" and node["source_type"] == "image"
    chain = next(c for c in graph["chains"] if c["citation"] == "ev-photo-left-side")
    assert chain["source"]["found"] and chain["source"]["file"] == "damage-left-side.svg"


DEMO_RING = ROOT / "data" / "demo-ring" if "ROOT" in globals() else None


def test_voice_evidence_points_to_the_transcript_line():
    roots = [Path(__file__).resolve().parents[1] / "data" / "demo-ring"]
    found = source_line("CLM-DEMO-RING/statement.wav#transcript", roots)
    assert found["found"] and found["line_no"] == 1 and "19 November" in found["text"] and "transcript" in found["file"]


def test_ring_evidence_points_to_the_insurer_history_database():
    found = source_line("history-db#ring", [])
    assert found["found"] and found["file"] == "insurer history database" and found["line_no"] is None
    assert "pseudonymised" in found["text"] and "pid:" not in found["text"]


def test_clause_lines_are_found_whatever_the_dataset_shown():
    from vericlaim.cases import source_roots
    roots = source_roots(Path(__file__).resolve().parents[1] / "data" / "demo-ring")
    for clause in ("C-01", "C-04", "C-05"):
        found = source_line(f"contracts/auto-policy-synthetic.md#{clause}", roots)
        assert found["found"] and clause in found["text"], clause
