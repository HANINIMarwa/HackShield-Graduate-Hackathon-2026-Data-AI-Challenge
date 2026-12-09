"""Claim form + policy extractor: a Claim and its Policy -> ev-form-* and ev-policy-* evidences.

The form and the policy are structured data, so every evidence has confidence 1.0.
A missing incident type or amount becomes an `extraction_failed` error (the pipeline
continues). An unknown policy is not reported here: validation.py does it.
"""
from __future__ import annotations

from typing import Optional

from vericlaim.formatting import format_amount
from vericlaim.models import Claim, ErrorRecord, ErrorState, Evidence, Policy

STEP = "form"


def _ref(source: str, claim_id: str, path: str) -> str:
    """Source reference to the exact field, e.g. claims.json#/CLM-SYN-001/incident/date."""
    return f"{source}#/{claim_id}/{path}"


def extract_form(
    claim: Claim, policy: Optional[Policy], source: str = "claims.json"
) -> tuple[list[Evidence], list[ErrorRecord]]:
    """Turn the claim form (and its policy, if known) into evidences.

    Returns (evidences, errors). Evidence ids: ev-form-incident-date, ev-form-incident-type,
    ev-form-amount, ev-form-description, ev-policy-period, ev-policy-coverage, ev-policy-deductible.
    """
    cid = claim.claim_id
    evidences: list[Evidence] = []
    errors: list[ErrorRecord] = []

    evidences.append(Evidence(
        evidence_id="ev-form-incident-date", source_type="form",
        source_ref=_ref(source, cid, "incident/date"),
        claim=f"The declared incident date is {claim.incident.date.isoformat()}.",
        confidence=1.0, attributes={"incident_date": claim.incident.date.isoformat()},
    ))

    if claim.incident.type:
        evidences.append(Evidence(
            evidence_id="ev-form-incident-type", source_type="form",
            source_ref=_ref(source, cid, "incident/type"),
            claim=f"The declared incident type is '{claim.incident.type}'.",
            confidence=1.0, attributes={"incident_type": claim.incident.type},
        ))
    else:
        errors.append(ErrorRecord(state=ErrorState.EXTRACTION_FAILED, step=STEP,
                                  detail="incident type missing from the claim form"))

    if claim.estimated_amount_eur is not None:
        evidences.append(Evidence(
            evidence_id="ev-form-amount", source_type="form",
            source_ref=_ref(source, cid, "estimated_amount_eur"),
            claim=f"The declared estimated amount is {format_amount(claim.estimated_amount_eur)} EUR.",
            confidence=1.0, attributes={"amount_eur": claim.estimated_amount_eur},
        ))
    else:
        errors.append(ErrorRecord(state=ErrorState.EXTRACTION_FAILED, step=STEP,
                                  detail="estimated amount missing from the claim form"))

    if claim.incident.description:
        evidences.append(Evidence(
            evidence_id="ev-form-description", source_type="form",
            source_ref=_ref(source, cid, "incident/description"),
            claim=f"The claimant describes the incident as: \"{claim.incident.description}\"",
            confidence=1.0, attributes={"description": claim.incident.description},
        ))

    if policy is not None:
        evidences.extend(_policy_evidences(policy))
    return evidences, errors


def _policy_evidences(policy: Policy) -> list[Evidence]:
    """Policy facts used by the arbiter: period (C-01), coverage (C-01/C-02), deductible (C-05)."""
    ref = f"policies.json#/{policy.policy_id}"
    return [
        Evidence(
            evidence_id="ev-policy-period", source_type="contract",
            source_ref=f"{ref}/effective_from..effective_to",
            claim=(f"Policy {policy.policy_id} is effective from {policy.effective_from.isoformat()} "
                   f"to {policy.effective_to.isoformat()}."),
            confidence=1.0,
            attributes={"policy_id": policy.policy_id,
                        "effective_from": policy.effective_from.isoformat(),
                        "effective_to": policy.effective_to.isoformat()},
        ),
        Evidence(
            evidence_id="ev-policy-coverage", source_type="contract",
            source_ref=f"{ref}/coverage",
            claim=f"Policy {policy.policy_id} covers: {', '.join(policy.coverage)}.",
            confidence=1.0, attributes={"coverage": list(policy.coverage)},
        ),
        Evidence(
            evidence_id="ev-policy-deductible", source_type="contract",
            source_ref=f"{ref}/deductible_eur",
            claim=f"Policy {policy.policy_id} has a deductible of {format_amount(policy.deductible_eur)} EUR.",
            confidence=1.0, attributes={"deductible_eur": policy.deductible_eur},
        ),
    ]
