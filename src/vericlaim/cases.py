"""Cases shown by the portal: the dataset claims and the organizers' sample claim, run through the pipeline.

Each case is a JSON-ready dict: the pipeline result (`PipelineResult.to_json_dict`) plus its counterfactual
(D18). Everything is computed locally in a few milliseconds per claim.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Optional

from vericlaim.cli import DEFAULT_DATA, load_dataset
from vericlaim.counterfactual import explain
from vericlaim.pipeline import process_claim

SAMPLE_DIR = DEFAULT_DATA.parent / "sample-claim"
DEMO_RING_DIR = DEFAULT_DATA.parent / "demo-ring"  # the fraud-ring story (CLM-DEMO-RING, D44)


DATA_ENV = "VERICLAIM_DATA"


def active_data_dir() -> Path:
    """The dataset folder the portal shows: `VERICLAIM_DATA` if set (e.g. `data/dev-audio`), else the synthetic dataset."""
    return Path(os.environ.get(DATA_ENV) or DEFAULT_DATA)


def source_roots(data_dir: Optional[Path] = None, sample_dir: Path = SAMPLE_DIR) -> list[Path]:
    """Folders where the portal looks for the raw lines behind an evidence (display only)."""
    roots = [Path(data_dir or active_data_dir()), Path(sample_dir)]
    if DEMO_RING_DIR.is_dir() and DEMO_RING_DIR not in roots:  # the raw lines of CLM-DEMO-RING
        roots.append(DEMO_RING_DIR)
    if DEFAULT_DATA not in roots:  # the contract clauses live in the synthetic dataset, whatever dataset is shown
        roots.append(DEFAULT_DATA)
    return roots


def load_cases(data_dir: Optional[Path] = None, sample_dir: Path = SAMPLE_DIR) -> dict[str, dict[str, Any]]:
    """Run every dataset claim, then the sample claim if it exists; return `claim_id -> case`."""
    data_dir = Path(data_dir or active_data_dir())
    claims, policies = load_dataset(data_dir)
    jobs = [(raw, data_dir) for raw in claims]
    sample = Path(sample_dir) / "claim.json"
    if sample.is_file():
        jobs.append((json.loads(sample.read_text(encoding="utf-8")), Path(sample_dir)))
    cases: dict[str, dict[str, Any]] = {}
    for raw, base_dir in jobs:
        result = process_claim(raw, policies, base_dir)
        result.counterfactual = explain(result.store, result.decision).to_json_dict()
        cases[result.claim_id] = result.to_json_dict()
    return cases


def load_portal_cases() -> dict[str, dict[str, Any]]:
    """The cases of the Streamlit portal: `load_cases()` plus CLM-DEMO-RING, so both UIs list the same claims."""
    cases = load_cases()
    if DEMO_RING_DIR.is_dir():
        for cid, case in load_cases(DEMO_RING_DIR, sample_dir=DEMO_RING_DIR / "no-sample-claim").items():
            cases.setdefault(cid, case)
    return cases


def needs_review(case: dict[str, Any]) -> bool:
    """True when the system sent the claim to a human (human_review or fraud_review)."""
    return case["decision"]["route"] != "automatic"


DECISIONS_MD = Path(__file__).resolve().parents[2] / "docs" / "decisions.md"


def known_limits(decisions_md: Path = DECISIONS_MD) -> list[str]:
    """The bullets of the "Known limits" section of docs/decisions.md (empty list if the file is not there)."""
    try:
        lines = Path(decisions_md).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    start = next((i for i, line in enumerate(lines) if line.strip() == "## Known limits"), None)
    if start is None:
        return []
    items: list[str] = []
    for line in lines[start + 1:]:
        if line.startswith("## "):
            break
        if line.startswith("- "):
            items.append(line[2:].strip())
        elif line.strip() and items:  # continuation of the previous bullet
            items[-1] += " " + line.strip()
    return items


def photo_files(case: dict[str, Any], roots: list[Path]) -> list[tuple[str, Path, str]]:
    """`(evidence_id, svg file, caption)` of every SVG photo evidence of a case (display only)."""
    from vericlaim.evidence_graph import locate_file
    found = []
    for ev in case["evidence_store"]["evidences"]:
        ref = ev.get("source_ref") or ""
        if ev["source_type"] != "image" or ".svg#" not in ref:
            continue
        path = locate_file(ref.split("#", 1)[0], roots)
        if path is not None:
            found.append((ev["evidence_id"], path, f"{ev['evidence_id']}: {ev['claim']}"))
    return found


def voice_statement(case: dict[str, Any], roots: list[Path]) -> Optional[dict[str, Any]]:
    """The transcript of the voice statement of a case, the engine that produced it and the audio file if found."""
    for ev in case["evidence_store"]["evidences"]:
        if ev["evidence_id"] != "ev-audio-transcript":
            continue
        name = (ev.get("source_ref") or "").split("#", 1)[0]
        path = None
        for root in roots:
            base = Path(root).resolve()
            try:
                candidate = (base / name).resolve()
            except (OSError, ValueError):
                continue
            if candidate.is_file() and candidate.is_relative_to(base.parent):
                path = candidate
                break
        return {"transcript": ev["attributes"].get("transcript", ""), "engine": ev["attributes"].get("engine", ""),
                "path": path, "ref": name}
    return None
