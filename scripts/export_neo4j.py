"""Write the past claims as Cypher for the optional Neo4j Browser view (D44) -> `reports/fraud_ring.cypher`.

Nodes: `Claim` (past claims, plus the demo claim as `Claim:Demo`) and `Identifier {kind, pid}`; one relation
`HAS` per identifier. Only pseudonyms are written (never a raw value), and the ground-truth labels are not exported.
Neo4j is NOT needed by the prototype: the ring check runs with networkx. To look at the graph, paste the file into
Neo4j Browser (a local Neo4j or Neo4j Desktop), then run the query written at the top of the file.

Usage (from the repository root):  python scripts/export_neo4j.py
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Optional

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_HISTORY = ROOT / "data" / "history"
DEFAULT_DEMO = ROOT / "data" / "demo-ring" / "claims.json"
DEFAULT_OUT = ROOT / "reports" / "fraud_ring.cypher"

HEADER = """// VeriClaim fraud-ring graph (D44). Synthetic data; identifiers are pseudonyms (salted hashes), never raw values.
// Paste this file into Neo4j Browser. A ring = at least 3 claims linked pairwise by shared >= 2 identifier types:
//
//   MATCH (a:Claim)-[:HAS]->(i:Identifier)<-[:HAS]-(b:Claim)
//   WHERE a.claim_id < b.claim_id AND i.kind <> 'garage'
//   WITH a, b, count(DISTINCT i) AS shared WHERE shared >= 2
//   RETURN a, b, shared
//
// A shared garage alone is context, never a link. An indicator is not proof of fraud.
"""


def _q(text: str) -> str:
    """A Cypher string literal."""
    return "'" + str(text).replace("\\", "\\\\").replace("'", "\\'") + "'"


def _read(path: Path) -> list[dict[str, Any]]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def build_cypher(history_dir: Path, demo_claims: Optional[Path] = None) -> str:
    """The Cypher text for the past claims of `history_dir` and, if given, the demo claims file."""
    lines = [HEADER]
    claims = [(c["claim_id"], c["identifiers"], False) for c in _read(Path(history_dir) / "claims.json")]
    if demo_claims and Path(demo_claims).is_file():
        claims += [(c["claim_id"], c.get("identifiers", {}), True) for c in _read(demo_claims)]
    for claim_id, _, demo in claims:
        lines.append(f"MERGE (c:Claim {{claim_id: {_q(claim_id)}}})" + (" SET c:Demo;" if demo else ";"))
    for claim_id, identifiers, _ in claims:
        for kind, pid in sorted(identifiers.items()):
            lines.append(f"MERGE (i:Identifier {{kind: {_q(kind)}, pid: {_q(pid)}}});")
            lines.append(f"MATCH (c:Claim {{claim_id: {_q(claim_id)}}}), (i:Identifier {{kind: {_q(kind)}, pid: {_q(pid)}}}) "
                         "MERGE (c)-[:HAS]->(i);")
    return "\n".join(lines) + "\n"


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Export the past claims as Cypher (pseudonyms only).")
    parser.add_argument("--history", type=Path, default=DEFAULT_HISTORY)
    parser.add_argument("--demo", type=Path, default=DEFAULT_DEMO, help="claims file of the demo claim (optional)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(build_cypher(args.history, args.demo), encoding="utf-8", newline="\n")
    print(f"written {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
