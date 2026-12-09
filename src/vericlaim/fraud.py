"""Fraud-risk indicators (D14): a score in 0..1 built from fixed, explainable signals (three from the form and the estimate, one from the photo, D41).

Weights are fixed before any held-out run. A high amount alone is NOT a signal. Signals are
worded as "indicator", never as a fraud fact (clause C-04). Each signal names the evidence
ids it rests on (same convention as consistency.py, parse with `evidence_ids_in`).
The decision threshold (0.5) is applied by the arbiter, not here.
"""
from __future__ import annotations

from vericlaim.consistency import AMOUNT_TOLERANCE, attribute, audio_conflicts, cross_modal, parse_date
from vericlaim.formatting import format_amount
from vericlaim.models import Evidence, Fraud

AMOUNT_MISMATCH_WEIGHT = 0.4
ESTIMATE_BEFORE_INCIDENT_WEIGHT = 0.4
LATE_ESTIMATE_WEIGHT = 0.2
AUDIO_CONFLICT_WEIGHT = 0.4  # D42: any clear conflict between the voice statement and the other evidences, counted once
PHOTO_SIDE_CONFLICT_WEIGHT = 0.4  # D41: only a clear side conflict; "damage declared, none visible" adds nothing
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

    said = audio_conflicts(evidences)
    if said:
        score += AUDIO_CONFLICT_WEIGHT
        signals += [f"Indicator: {text[0].lower()}{text[1:]}" for text in said]

    return Fraud(score=round(min(score, 1.0), 2), signals=signals)
