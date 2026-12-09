"""Fraud-risk indicators (D14): a score in 0..1 built from fixed, explainable signals (three from the form and the estimate, one from the photo, D41, one from the ring check, D44).

Weights are fixed before any held-out run. A high amount alone is NOT a signal. Signals are
worded as "indicator", never as a fraud fact (clause C-04). Each signal names the evidence
ids it rests on (same convention as consistency.py, parse with `evidence_ids_in`).
The decision threshold (0.5) is applied by the arbiter, not here.
"""
from __future__ import annotations

from vericlaim.consistency import AMOUNT_TOLERANCE, attribute, cross_modal, parse_date
from vericlaim.formatting import format_amount
from vericlaim.models import Evidence, Fraud

AMOUNT_MISMATCH_WEIGHT = 0.4
ESTIMATE_BEFORE_INCIDENT_WEIGHT = 0.4
LATE_ESTIMATE_WEIGHT = 0.2
PHOTO_SIDE_CONFLICT_WEIGHT = 0.4  # D41: only a clear side conflict; "damage declared, none visible" adds nothing
RING_WEIGHT = 0.5  # D44: a ring of linked claims alone reaches the 0.5 review threshold (fixed before any ring evaluation)
LATE_ESTIMATE_SIGNAL_DAYS = 30


def score_fraud(evidences: list[Evidence]) -> Fraud:
    """Score the claim from the form and estimate evidences; missing evidences add no signal."""
    score = 0.0
    signals: list[str] = []

    declared = attribute(evidences, "ev-form-amount", "amount_eur")
    estimated = attribute(evidences, "ev-pdf-estimate-amount", "amount_eur")
    if declared is not None and estimated is not None and estimated > 0:
        if abs(declared - estimated) / estimated > AMOUNT_TOLERANCE:
            score += AMOUNT_MISMATCH_WEIGHT
            signals.append(
                f"Indicator: declared amount {format_amount(declared)} EUR (ev-form-amount) and estimate amount "
                f"{format_amount(estimated)} EUR (ev-pdf-estimate-amount) differ by more than {AMOUNT_TOLERANCE:.0%}."
            )

    incident = parse_date(attribute(evidences, "ev-form-incident-date", "incident_date"))
    estimate_day = parse_date(attribute(evidences, "ev-pdf-estimate-date", "estimate_date"))
    if incident and estimate_day:
        gap = (estimate_day - incident).days
        if gap < 0:
            score += ESTIMATE_BEFORE_INCIDENT_WEIGHT
            signals.append(
                f"Indicator: estimate dated {estimate_day} (ev-pdf-estimate-date) is before the "
                f"incident date {incident} (ev-form-incident-date)."
            )
        elif gap > LATE_ESTIMATE_SIGNAL_DAYS:
            score += LATE_ESTIMATE_WEIGHT
            signals.append(
                f"Indicator: estimate dated {estimate_day} (ev-pdf-estimate-date) is {gap} days after "
                f"the incident date {incident} (ev-form-incident-date)."
            )

    conflicts, _ = cross_modal(evidences)
    if conflicts:
        score += PHOTO_SIDE_CONFLICT_WEIGHT
        signals += [f"Indicator: {text[0].lower()}{text[1:]}" for text in conflicts]

    ring = next((e for e in evidences if e.evidence_id == "ev-network-ring"), None)
    if ring is not None:
        score += RING_WEIGHT
        size, types = ring.attributes.get("size", 0), ", ".join(ring.attributes.get("shared_types", []))
        signals.append(
            f"Indicator: this claim and {size - 1} past claims are linked pairwise by at least "
            f"{ring.attributes.get('min_shared_types', 2)} shared identifier types ({types}) (ev-network-ring). "
            "Indicator, not proof."
        )

    return Fraud(score=round(min(score, 1.0), 2), signals=signals)
