"""Consistency auditor: cross-checks evidences across modalities (dates, amounts, damage zones).

Fills the EvidenceStore consistency block: consistent / ambiguous / inconsistent.

Issue-text convention: every issue is one sentence that names the evidence ids it rests on
(verbatim, e.g. `ev-form-amount`). `evidence_ids_in(issue)` is the ONLY place that parses
them back, so the arbiter can cite "the evidences behind each issue" without any regex.

Rules (thresholds shared with fraud.py and D13):
- declared amount vs estimate amount differ by more than 15%  -> inconsistent
- estimate dated before the incident                           -> inconsistent
- estimate dated more than 60 days after the incident          -> ambiguous
Checks whose evidences are missing are skipped (a missing document is validation's job).
"""
from __future__ import annotations

import datetime as dt
import re
from typing import Optional

from vericlaim.formatting import format_amount
from vericlaim.models import Consistency, Evidence

AMOUNT_TOLERANCE = 0.15
LATE_ESTIMATE_DAYS = 60

_EVIDENCE_ID_IN_TEXT = re.compile(r"\bev-[a-z0-9]+(?:-[a-z0-9]+)*")


def evidence_ids_in(issue: str) -> list[str]:
    """Evidence ids (`ev-...`) named in an issue sentence, in order of appearance, without duplicates."""
    return list(dict.fromkeys(_EVIDENCE_ID_IN_TEXT.findall(issue)))


def attribute(evidences: list[Evidence], evidence_id: str, key: str):
    for ev in evidences:
        if ev.evidence_id == evidence_id:
            return ev.attributes.get(key)
    return None


def parse_date(value) -> Optional[dt.date]:
    try:
        return dt.date.fromisoformat(value) if value else None
    except ValueError:
        return None


def audit(evidences: list[Evidence]) -> Consistency:
    """Cross-check the form against the repair estimate and return the consistency block."""
    hard: list[str] = []
    soft: list[str] = []

    declared = attribute(evidences, "ev-form-amount", "amount_eur")
    estimated = attribute(evidences, "ev-pdf-estimate-amount", "amount_eur")
    if declared is not None and estimated is not None and estimated > 0:
        if abs(declared - estimated) / estimated > AMOUNT_TOLERANCE:
            hard.append(
                f"Declared amount {format_amount(declared)} EUR (ev-form-amount) differs by more than "
                f"{AMOUNT_TOLERANCE:.0%} from the estimate amount {format_amount(estimated)} EUR (ev-pdf-estimate-amount)."
            )

    incident = parse_date(attribute(evidences, "ev-form-incident-date", "incident_date"))
    estimate_day = parse_date(attribute(evidences, "ev-pdf-estimate-date", "estimate_date"))
    if incident and estimate_day:
        gap = (estimate_day - incident).days
        if gap < 0:
            hard.append(
                f"Estimate dated {estimate_day} (ev-pdf-estimate-date) is before the "
                f"incident date {incident} (ev-form-incident-date)."
            )
        elif gap > LATE_ESTIMATE_DAYS:
            soft.append(
                f"Estimate dated {estimate_day} (ev-pdf-estimate-date) is {gap} days after the "
                f"incident date {incident} (ev-form-incident-date)."
            )

    status = "inconsistent" if hard else "ambiguous" if soft else "consistent"
    return Consistency(status=status, issues=hard + soft)
