"""Tamper-evident audit log (D50): every decision is appended to a JSON-lines file as a hash chain.

Each entry holds the claim, the decision, a SHA-256 digest of the full decision and the hash of the previous entry;
its own hash covers all of that. Changing, removing, inserting or re-ordering any past line breaks the chain from that
line on, and `verify` names the first broken entry. This detects edits; it does not prevent them, and whoever can
rewrite the whole file can rebuild a valid chain, so the head hash would have to be published (or signed) to go further.

    python -m vericlaim.audit_log verify [PATH]      # exit code 0 when the chain is intact
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from vericlaim.models import Decision

DEFAULT_LOG = Path(os.environ.get("VERICLAIM_AUDIT_LOG", "") or Path("local") / "audit-log.jsonl")
GENESIS = "0" * 64


def _canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def decision_digest(decision: Decision) -> str:
    """SHA-256 of the full decision (every field), so any later change of the stored decision is visible."""
    return _sha(_canonical(decision.model_dump(mode="json")))


def make_entry(seq: int, prev_hash: str, decision: Decision, recorded_at: Optional[str] = None) -> dict:
    """One chained entry (pure: no file access)."""
    entry = {"seq": seq, "claim_id": decision.claim_id, "decision": decision.decision, "route": decision.route,
             "fraud_score": decision.fraud_score, "decision_digest": decision_digest(decision), "prev_hash": prev_hash}
    if recorded_at:
        entry["recorded_at"] = recorded_at
    entry["hash"] = _sha(_canonical(entry))
    return entry


def read_entries(path: Path) -> list[dict]:
    """The lines of the log, parsed; a missing file reads as empty."""
    if not Path(path).is_file():
        return []
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def append_decision(path: Path, decision: Decision, now: Optional[datetime] = None) -> dict:
    """Append the decision to the log and return the new entry."""
    entries = read_entries(path)
    stamp = (now or datetime.now(timezone.utc)).isoformat(timespec="seconds")
    entry = make_entry(len(entries) + 1, entries[-1]["hash"] if entries else GENESIS, decision, stamp)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(_canonical(entry) + "\n")
    return entry


def verify_entries(entries: list[dict]) -> tuple[bool, str]:
    """(True, "") when every hash and link is right, else (False, why the first bad entry is bad)."""
    prev = GENESIS
    for index, entry in enumerate(entries, start=1):
        body = {k: v for k, v in entry.items() if k != "hash"}
        if entry.get("seq") != index:
            return False, f"entry {index}: sequence number is {entry.get('seq')}, a line was removed, added or moved"
        if entry.get("prev_hash") != prev:
            return False, f"entry {index}: does not follow the previous entry"
        if _sha(_canonical(body)) != entry.get("hash"):
            return False, f"entry {index} ({entry.get('claim_id')}): the content does not match its hash, it was edited"
        prev = entry["hash"]
    return True, ""


def verify(path: Path) -> tuple[bool, int, str]:
    """Check a log file: (intact, number of entries, reason when not intact)."""
    try:
        entries = read_entries(path)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        return False, 0, f"the file is not a valid log: {exc}"
    ok, why = verify_entries(entries)
    return ok, len(entries), why


def main(argv: Optional[list[str]] = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] != "verify":
        print("usage: python -m vericlaim.audit_log verify [PATH]")
        return 2
    path = Path(args[1]) if len(args) > 1 else DEFAULT_LOG
    if not path.is_file():
        print(f"no audit log at {path}")
        return 2
    ok, n, why = verify(path)
    print(f"OK: {n} entries, chain intact (head {read_entries(path)[-1]['hash'][:16]}...)" if ok else f"TAMPERED: {why}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
