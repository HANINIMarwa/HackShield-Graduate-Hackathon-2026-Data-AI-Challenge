"""Settlement letter draft (D9): a plain template filled from the Decision and the EvidenceStore.

No model writes the text. Every sentence about the outcome comes from the Decision; every cited clause and
evidence is quoted from the store. The letter is a DRAFT for a human to review, it always carries the disclaimer,
and it never uses fraud wording (a fraud score is an indicator, not a fact, clause C-04): any text that mentions it is
replaced by a neutral sentence, and a claim sent to `fraud_review` is described as "additional checks".
"""
from __future__ import annotations

from vericlaim.models import Decision, Evidence, EvidenceStore
from vericlaim.pipeline import DISCLAIMER

_OUTCOME = {
    "covered": "Based on the documents received, your claim appears to be covered.",
    "not_covered": "Based on the documents received, your claim does not appear to be covered by your policy.",
    "undetermined": "We could not reach a final decision on your claim with the documents received.",
}
_NEXT_STEP = {
    "automatic": "No further action is needed from you at this stage.",
    "human_review": "A claims handler will review your file and contact you if more information is needed.",
    "fraud_review": "Additional checks are needed on your file. A claims handler will contact you if more "
                    "information is needed.",
}


def _plain(text: str) -> str | None:
    """The text, or None when it mentions fraud: internal indicator wording never goes to a customer."""
    return None if "fraud" in text.lower() else text


def _clause(store: EvidenceStore, clause_id: str) -> Evidence | None:
    return next((e for e in store.evidences
                 if e.source_type == "contract" and e.attributes.get("clause_id") == clause_id), None)


def _evidence(store: EvidenceStore, evidence_id: str) -> Evidence | None:
    return next((e for e in store.evidences if e.evidence_id == evidence_id), None)


def draft_letter(decision: Decision, store: EvidenceStore) -> str:
    """The letter text for one claim. Cites only what the Decision cites; never raises on a missing evidence."""
    lines = [f"[{DISCLAIMER}]", "[DRAFT for human review, not sent to the customer]", "",
             f"Claim {decision.claim_id}", "", "Dear policyholder,", "",
             _OUTCOME[decision.decision]]
    if decision.decision == "covered" and decision.eligible_amount_eur is not None:
        lines.append(f"The eligible amount is {decision.eligible_amount_eur:g} EUR.")
    reason = _plain(decision.explanation) or "Some information in your file needs to be checked."
    lines += ["", f"Reason: {reason}", ""]
    clause_ids = [c for c in decision.citations if c.startswith("C-")]
    evidence_ids = [c for c in decision.citations if not c.startswith("C-")]
    if clause_ids:
        lines.append("Contract clauses applied:")
        for cid in clause_ids:
            found = _clause(store, cid)
            text = _plain(found.claim) if found else None
            lines.append(f"- {cid}: {text}" if text else f"- {cid} (internal review procedure)")
        lines.append("")
    if evidence_ids:
        lines.append("Documents and facts this decision rests on:")
        for eid in evidence_ids:
            found = _evidence(store, eid)
            text = _plain(found.claim) if found else None
            lines.append(f"- {eid}: {text}" if text else f"- {eid}")
        lines.append("")
    lines += [_NEXT_STEP[decision.route], "", "Kind regards,", "The claims team", "", f"[{DISCLAIMER}]"]
    return "\n".join(lines) + "\n"
