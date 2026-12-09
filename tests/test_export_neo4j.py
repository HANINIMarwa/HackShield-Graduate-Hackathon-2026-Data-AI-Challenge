"""scripts/export_neo4j.py (D44): the optional Neo4j Browser view, written as Cypher with pseudonyms only."""
import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def cypher(tmp_path_factory):
    out = tmp_path_factory.mktemp("neo")
    _module("generate_history").write_all(out / "history", out / "demo")
    module = _module("export_neo4j")
    target = out / "fraud_ring.cypher"
    assert module.main(["--history", str(out / "history"), "--demo", str(out / "demo" / "claims.json"), "--out", str(target)]) == 0
    return target.read_text(encoding="utf-8"), out


def test_every_past_claim_and_the_demo_claim_is_a_node(cypher):
    text, _ = cypher
    assert len(re.findall(r"MERGE \(c:Claim \{claim_id: 'CLM-HIS-\d{4}'\}\)", text)) == 200
    assert "CLM-DEMO-RING" in text and ":Demo" in text


def test_identifiers_are_pseudonyms_only(cypher):
    text, _ = cypher
    for raw in ("+212", "MA64", "Rue des", "Witness ", "Garage ", "-A-"):
        assert raw not in text, raw
    assert set(re.findall(r"pid: *'([^']*)'", text)) and all(re.fullmatch(r"pid:[0-9a-f]{16}", v)
                                                              for v in re.findall(r"pid: *'([^']*)'", text))


def test_ring_members_point_to_the_same_identifier_nodes(cypher):
    text, out = cypher
    labels = json.loads((out / "history" / "ring_labels.json").read_text(encoding="utf-8"))
    ring_a = labels["rings"]["RING-A"]
    demo = json.loads((out / "demo" / "claims.json").read_text(encoding="utf-8"))[0]
    phone = demo["identifiers"]["phone"]
    owners = re.findall(rf"MATCH \(c:Claim \{{claim_id: '([^']+)'\}}\), \(i:Identifier \{{kind: 'phone', pid: '{re.escape(phone)}'\}}\)", text)
    assert set(owners) == set(ring_a) | {"CLM-DEMO-RING"}


def test_the_labels_are_not_exported(cypher):
    text, _ = cypher
    assert "RING-A" not in text and "ring_labels" not in text and "decoy" not in text.lower()


def test_the_file_explains_how_to_see_the_rings(cypher):
    text, _ = cypher
    assert "shared >= 2" in text and "kind <> 'garage'" in text and "pseudonyms" in text


def test_committed_cypher_matches_the_committed_history():
    module = _module("export_neo4j")
    expected = module.build_cypher(module.DEFAULT_HISTORY, module.DEFAULT_DEMO)
    assert (ROOT / "reports" / "fraud_ring.cypher").read_text(encoding="utf-8") == expected
