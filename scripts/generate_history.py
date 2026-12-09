"""Generate the insurer's synthetic past claims for the fraud-ring check (D44), seeded, and the demo claim.

Writes, with seed 42:
- `data/history/claims.json`: ~200 past claims, each with a date and identifiers stored ONLY as pseudonyms
  (`src/vericlaim/pseudonym.py`); the raw values exist only inside this script while it runs;
- `data/history/ring_labels.json`: the ground truth, in a separate file the pipeline never reads;
- `data/demo-ring/`: the demo claim CLM-DEMO-RING (the pitch story) as a one-claim dataset.

Planted: 3 rings (RING-A 3 claims sharing a phone and a bank account; RING-B 4 claims sharing a plate and a
witness; RING-C 3 claims sharing a phone, each pair also sharing a different strong identifier) and innocent decoys:
two couples sharing an address and a phone (pairs, not rings), a busy garage used by 15 honest clients, 8 pairs
sharing exactly one identifier, 3 claims sharing one witness, and one household of 3 sharing an address and a phone
(no strong identifier, so context only: this decoy was a false positive before the household refinement of D44). All values are invented; the data is synthetic.
These files are dev data written by the rules author: they are not an independent test set.

Usage (from the repository root):  python scripts/generate_history.py
"""
from __future__ import annotations

import datetime as dt
import json
import random
import shutil
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from vericlaim.pseudonym import pseudonymize  # noqa: E402

SEED = 42
HISTORY_DIR = ROOT / "data" / "history"
DEMO_DIR = ROOT / "data" / "demo-ring"
SYNTHETIC = ROOT / "data" / "synthetic-dataset"
SAMPLE_ATTACHMENTS = ("../sample-claim/damage-left-side.svg", "../sample-claim/repair-estimate.txt")
AUDIO_SOURCE = ROOT / "data" / "dev-audio" / "CLM-AUD-006"  # "On 19 November ... left side": another day than the form
DEMO_ID = "CLM-DEMO-RING"
FILLERS = 149
GARAGES = [f"Garage {name}" for name in (
    "Atlas", "Medina", "Oasis", "Rif", "Souss", "Tanger", "Fes", "Agdal", "Maarif", "Gauthier", "Hassan", "Palmier",
    "Corniche", "Anfa", "Bouskoura", "Settat", "Meknes", "Oujda", "Kenitra", "Safi")]
BUSY_GARAGE = "Garage Atlas"


class _Values:
    """Invented raw identifier values, unique per type; they are hashed at once and never written."""

    def __init__(self) -> None:
        self.n = {"phone": 0, "plate": 0, "witness": 0, "bank_account": 0, "address": 0}

    def new(self, kind: str) -> str:
        self.n[kind] += 1
        n = self.n[kind]
        return {"phone": f"+2126{n:08d}", "plate": f"{10000 + n}-A-{n % 90 + 1}", "witness": f"Witness {n:04d}",
                "bank_account": f"MA64{n:020d}", "address": f"{n} Rue des Tests {n % 9}"}[kind]


def _pseudo(kind: str, value: str) -> str:
    return pseudonymize(kind, value)


def build_history(seed: int = SEED) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, str]]:
    """The past claims (ids assigned after a shuffle, so groups are not consecutive), the ground-truth labels and the
    pseudonyms RING-A shares (the demo claim reuses them)."""
    rng = random.Random(seed)
    values = _Values()
    rows: list[dict[str, Any]] = []  # {"key", "identifiers"} in creation order
    groups: dict[str, list[str]] = {}

    def add(group: str, **shared: str) -> str:
        """One claim: its own value for every type, except the given shared raw values."""
        kinds = {k: shared[k] if k in shared else values.new(k) for k in ("phone", "plate", "witness", "bank_account", "address")}
        identifiers = {k: _pseudo(k, v) for k, v in kinds.items()}
        identifiers["garage"] = _pseudo("garage", shared.get("garage") or rng.choice(GARAGES[1:]))
        key = f"{group}:{len(groups.setdefault(group, []))}"
        groups[group].append(key)
        rows.append({"key": key, "identifiers": identifiers})
        return key

    def drop(key: str, *kinds: str) -> None:  # a claim that does not give every identifier (optional on a real form)
        for row in rows:
            if row["key"] == key:
                for kind in kinds:
                    row["identifiers"].pop(kind, None)

    # --- rings
    ring_a = {"phone": values.new("phone"), "bank_account": values.new("bank_account")}
    for _ in range(3):
        add("RING-A", **ring_a)
    ring_b = {"plate": values.new("plate"), "witness": values.new("witness")}
    for _ in range(4):
        add("RING-B", **ring_b)
    phone_c, bank_c, plate_c, witness_c = (values.new(k) for k in ("phone", "bank_account", "plate", "witness"))
    add("RING-C", phone=phone_c, bank_account=bank_c, plate=plate_c)  # pairs: phone + bank, phone + plate, phone + witness
    add("RING-C", phone=phone_c, bank_account=bank_c, witness=witness_c)
    add("RING-C", phone=phone_c, plate=plate_c, witness=witness_c)
    # --- decoys
    for n in range(2):  # couples: two claims, one address and one phone
        home, phone = values.new("address"), values.new("phone")
        add("couple", address=home, phone=phone)
        add("couple", address=home, phone=phone)
    home, phone = values.new("address"), values.new("phone")
    for _ in range(3):  # household of three: address and phone only, no strong identifier
        add("household", address=home, phone=phone)
    for _ in range(15):  # busy garage, otherwise unrelated clients
        add("busy_garage", garage=BUSY_GARAGE)
    pair_kinds = ["phone", "plate", "witness", "bank_account", "address", "phone", "witness", "plate"]
    for kind in pair_kinds:  # exactly one shared identifier
        shared = values.new(kind)
        add("single_pairs", **{kind: shared})
        add("single_pairs", **{kind: shared})
    witness = values.new("witness")
    for _ in range(3):  # three claims, one common witness: each pair shares a single type
        add("single_trio", witness=witness)
    for _ in range(FILLERS):
        key = add("filler")
        if rng.random() < 0.3:
            drop(key, "witness")

    order = list(range(len(rows)))
    rng.shuffle(order)
    ids = {rows[i]["key"]: f"CLM-HIS-{rank:04d}" for rank, i in enumerate(order, start=1)}
    start = dt.date(2025, 12, 1)
    claims = [{"claim_id": ids[r["key"]], "date": (start + dt.timedelta(days=rng.randrange(0, 345))).isoformat(),
               "identifiers": r["identifiers"]} for r in rows]
    claims.sort(key=lambda c: c["claim_id"])

    def mapped(name: str) -> list[str]:
        return sorted(ids[k] for k in groups[name])

    def pairs(name: str) -> list[list[str]]:
        found = mapped(name)
        return [found[i:i + 2] for i in range(0, len(found), 2)]

    labels = {
        "note": "Ground truth of the synthetic history (dev data written by the rules author, not independent). "
                "The pipeline never reads this file.",
        "rings": {name: mapped(name) for name in ("RING-A", "RING-B", "RING-C")},
        "decoys": {
            "couple": [sorted(ids[k] for k in groups["couple"][i:i + 2]) for i in (0, 2)],
            "busy_garage": mapped("busy_garage"),
            "single_pairs": [sorted(ids[k] for k in groups["single_pairs"][i:i + 2]) for i in range(0, 16, 2)],
            "single_trio": mapped("single_trio"),
            "household": mapped("household"),
        },
        "demo_claim": {"claim_id": DEMO_ID, "ring": "RING-A"},
    }
    return claims, labels, {"phone": _pseudo("phone", ring_a["phone"]), "bank_account": _pseudo("bank_account", ring_a["bank_account"])}


def _demo_claim(identifiers: dict[str, str]) -> dict[str, Any]:
    """The pitch story: declared right side, the photo shows the left, the voice gives another day, and the claimant
    shares a phone and a bank account with the 3 past claims of RING-A."""
    return {
        "claim_id": DEMO_ID,
        "policy_id": "POL-SYN-AUTO-001",
        "incident": {"date": "2026-11-17", "type": "collision", "description": "Impact on the right side while parking."},
        "estimated_amount_eur": 1850,
        "attachments": [*SAMPLE_ATTACHMENTS, f"{DEMO_ID}/statement.wav"],
        "reported_by": "policyholder",
        "identifiers": identifiers,
    }


def _write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def write_all(history_dir: Path = HISTORY_DIR, demo_dir: Path = DEMO_DIR) -> None:
    """Write the history, its labels and the demo dataset."""
    claims, labels, demo_ids = build_history()
    history_dir, demo_dir = Path(history_dir), Path(demo_dir)
    history_dir.mkdir(parents=True, exist_ok=True)
    _write_json(history_dir / "claims.json", claims)
    _write_json(history_dir / "ring_labels.json", labels)
    (demo_dir / DEMO_ID).mkdir(parents=True, exist_ok=True)
    _write_json(demo_dir / "claims.json", [_demo_claim(demo_ids)])
    shutil.copyfile(SYNTHETIC / "policies.json", demo_dir / "policies.json")
    for name in ("statement.wav", "statement.txt"):
        shutil.copyfile(AUDIO_SOURCE / name, demo_dir / DEMO_ID / name)


def main() -> None:
    write_all()
    claims, labels, _ = build_history()
    print(f"data/history: {len(claims)} past claims, {len(labels['rings'])} rings; data/demo-ring: {DEMO_ID}")


if __name__ == "__main__":
    main()
