"""Export the fraud-ring explorer data: `web/data/network.js` (`window.VERICLAIM_NETWORK`).

The past claims of `data/history/` become nodes in 3D; positions are computed here with a seeded layout, so the page
only draws. An edge joins two claims that share at least 2 identifier TYPES including a strong one (ring), only weak
ones (household, context) or exactly 1 type (single, context). The file holds claim ids, dates and identifier TYPES, never
an identifier and never a pseudonym. The ring / decoy labels come from `ring_labels.json`, the dev ground truth written by
the rules author: the page says so. Whether a claim is *flagged* is computed with the same rule as the pipeline.

    python scripts/export_network.py
"""
from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from typing import Any, Optional

import networkx as nx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from vericlaim.network import RING_MIN_CLAIMS, RING_MIN_SHARED_TYPES, STRONG_TYPES, load_history  # noqa: E402
from vericlaim.pseudonym import IDENTIFIER_TYPES  # noqa: E402

HISTORY = ROOT / "data" / "history"
OUT = ROOT / "web" / "data" / "network.js"
SEED = 42
HUB_MIN = 10  # a garage is drawn as a hub from this many past claims; smaller ones are not worth a node
DEMO = "CLM-DEMO-RING"
WHY = {
    "couple": ("Couple sharing an address", "Two claims share an address and a phone: one household, only two claims, no strong identifier. Context, not scored."),
    "household": ("Household of three", "Three claims share an address and a phone, but no bank account, witness or plate. A shared home is context, not scored."),
    "busy_garage": ("Busy garage", "Many unrelated customers use the same garage. A shared garage alone is context and never adds to the fraud score."),
    "single_pairs": ("Pairs sharing one identifier", "Two claims share one identifier type only. A rule needs at least two types, one of them strong."),
    "single_trio": ("Trio sharing one identifier", "Three claims share one identifier type only. Not enough: every pair needs two types."),
}


def _kinds(history) -> dict[tuple[str, str], set[str]]:
    owners: dict[tuple[str, str], list[str]] = defaultdict(list)
    for claim in history:
        for kind, value in claim.identifiers.items():
            if kind in IDENTIFIER_TYPES:
                owners[(kind, value)].append(claim.claim_id)
    shared: dict[tuple[str, str], set[str]] = defaultdict(set)
    for (kind, _), ids in owners.items():
        for a, b in combinations(sorted(ids), 2):
            shared[(a, b)].add(kind)
    return shared


def _spread(nodes: dict[str, dict[str, Any]], groups: list[list[str]], radius: float) -> None:
    """Move the members of each small group onto a sphere around their centre, so no two claims overlap and every
    link between them can be seen. Deterministic (Fibonacci sphere, no randomness)."""
    for ids in groups:
        ids = [c for c in ids if c in nodes]
        centre = [sum(nodes[c][axis] for c in ids) / len(ids) for axis in "xyz"]
        for i, c in enumerate(ids):
            y = 1 - 2 * (i + 0.5) / len(ids)
            ring = (1 - y * y) ** 0.5
            angle = i * 2.399963229728653
            nodes[c].update(x=round(centre[0] + radius * ring * math.cos(angle), 3), y=round(centre[1] + radius * y, 3), z=round(centre[2] + radius * ring * math.sin(angle), 3))


def build(history_dir: Path = HISTORY, demo_edges: Optional[list[dict[str, Any]]] = None) -> dict[str, Any]:
    """The explorer's data: nodes with 3D positions, typed edges, garage hubs, labelled decoys."""
    history = load_history(history_dir)
    labels = json.loads((history_dir / "ring_labels.json").read_text(encoding="utf-8"))
    dates = {h.claim_id: h.date for h in history}
    garages: dict[str, list[str]] = defaultdict(list)
    for h in history:
        if "garage" in h.identifiers:
            garages[h.identifiers["garage"]].append(h.claim_id)
    hubs = {f"G{i + 1}": sorted(ids) for i, (_, ids) in enumerate(sorted(garages.items(), key=lambda kv: -len(kv[1]))) if len(ids) >= HUB_MIN}
    garage_of = {c: g for g, ids in hubs.items() for c in ids}

    edges = []
    for (a, b), kinds in sorted(_kinds(history).items()):
        if len(kinds) >= RING_MIN_SHARED_TYPES and kinds & set(STRONG_TYPES):
            kind = "ring"
        elif len(kinds) >= RING_MIN_SHARED_TYPES:
            kind = "household"
        else:
            kind = "single"
        edges.append({"a": a, "b": b, "kind": kind, "types": sorted(kinds)})
    nodes = {c: {"id": c, "date": dates[c]} for c in dates}
    if demo_edges:   # the demo claim joins the history as one more node with the edges the pipeline found
        nodes[DEMO] = {"id": DEMO, "date": "2026-11-17", "focus": True}
        edges += [{"a": e["a"], "b": e["b"], "kind": "ring", "types": e["types"]} for e in demo_edges if DEMO in (e["a"], e["b"])]

    ring_graph = nx.Graph([(e["a"], e["b"]) for e in edges if e["kind"] == "ring"])
    flagged = {c for clique in nx.find_cliques(ring_graph) if len(clique) >= RING_MIN_CLAIMS for c in clique}
    ring_of = {c: r for r, ids in labels["rings"].items() for c in ids}
    if demo_edges:
        ring_of[DEMO] = "RING-A"
    decoy_of: dict[str, str] = {}
    for kind, groups in labels["decoys"].items():
        for member in (c for g in groups for c in (g if isinstance(g, list) else [g])):
            decoy_of.setdefault(member, kind)
    for c, node in nodes.items():
        node.update({"ring": ring_of.get(c), "flagged": c in flagged, "decoy": decoy_of.get(c), "garage": garage_of.get(c), "focus": node.get("focus", False)})

    layout = nx.Graph()
    layout.add_nodes_from(sorted(nodes))
    weight = {"ring": 4.0, "household": 2.0, "single": 0.6}
    layout.add_weighted_edges_from([(e["a"], e["b"], weight[e["kind"]]) for e in edges])
    for g, ids in hubs.items():
        layout.add_weighted_edges_from([(g, c, 0.25) for c in ids])
    pos = nx.spring_layout(layout, dim=3, weight="weight", k=0.45, iterations=300, seed=SEED)
    span = max(abs(v) for p in pos.values() for v in p) or 1.0
    place = lambda key: {axis: round(float(v) / span * 6.0, 3) for axis, v in zip("xyz", pos[key])}  # noqa: E731
    for c, node in nodes.items():
        node.update(place(c))
    _spread(nodes, [sorted(ids) + ([DEMO] if r == "RING-A" and demo_edges else []) for r, ids in labels["rings"].items()], 0.9)
    small = nx.Graph([(e["a"], e["b"]) for e in edges if e["kind"] != "ring" and nodes[e["a"]]["decoy"] and nodes[e["b"]]["decoy"]])
    _spread(nodes, [sorted(c) for c in nx.connected_components(small) if len(c) <= 3], 0.55)
    return {
        "seed": SEED,
        "note": "Synthetic history written by the rules author. Ring and decoy labels are dev ground truth, not an independent test. "
                "Edges carry identifier types only, never a value.",
        "rule": f"ring edge: at least {RING_MIN_SHARED_TYPES} shared identifier types including one of {', '.join(STRONG_TYPES)}; ring: at least {RING_MIN_CLAIMS} claims, every pair linked",
        "nodes": [nodes[c] for c in sorted(nodes)], "edges": edges,
        "hubs": [{"id": g, "label": f"Garage {g[1:]}", "size": len(ids), "members": ids, **place(g)} for g, ids in hubs.items()],
        "rings": {r: sorted(ids) + ([DEMO] if r == "RING-A" and demo_edges else []) for r, ids in labels["rings"].items()},
        "decoys": {k: {"title": WHY[k][0], "why": WHY[k][1], "claims": sorted({c for c, d in decoy_of.items() if d == k})} for k in WHY if k in labels["decoys"]},
    }


def main() -> int:
    data_js = ROOT / "web" / "data" / "data.js"
    demo_edges = None
    if data_js.is_file():
        text = data_js.read_text(encoding="utf-8")
        data = json.loads(text[text.index("{"):text.rindex("}") + 1])
        demo = next((c for c in data["claims"] if c["claim_id"] == DEMO), None)
        demo_edges = demo["network"]["edges"] if demo and demo.get("network") else None
    network = build(HISTORY, demo_edges)
    OUT.write_text("window.VERICLAIM_NETWORK = " + json.dumps(network, indent=1) + ";\n", encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}: {len(network['nodes'])} claims, {len(network['edges'])} links, {len(network['hubs'])} garages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
