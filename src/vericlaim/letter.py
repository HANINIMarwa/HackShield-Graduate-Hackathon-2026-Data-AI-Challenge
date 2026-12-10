"""Settlement letter draft (D9): a plain template filled from the Decision and the EvidenceStore.

No model writes the text. Every sentence about the outcome comes from the Decision; every cited clause and
evidence is quoted from the store. The letter is a DRAFT for a human to review, it always carries the disclaimer,
and it never uses fraud wording (a fraud score is an indicator, not a fact, clause C-04). The letter is customer-facing:
it holds the outcome, the contract clauses and the next step only. It never names a ring, another claim, another
customer or an internal evidence id; any reason that does is replaced by a neutral sentence, and a claim sent to
`fraud_review` is described as "additional checks". `lang="fr"` gives the same letter in French (D48): the reason is
built from the decision and the store (never the English explanation), and the five clauses of the synthetic contract
come with a French translation that is labelled as not contractual.
"""
from __future__ import annotations

import re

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


_INTERNAL = re.compile(r"fraud|\bring\b|network|CLM-HIS|\bev-|past claims|linked|indicator|pseudonym", re.IGNORECASE)


def _plain(text: str) -> str | None:
    """The text, or None when it holds internal wording (fraud, a ring, other claims, evidence ids)."""
    return None if _INTERNAL.search(text) else text


def _clause(store: EvidenceStore, clause_id: str) -> Evidence | None:
    return next((e for e in store.evidences
                 if e.source_type == "contract" and e.attributes.get("clause_id") == clause_id), None)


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
    if clause_ids:
        lines.append("Contract clauses applied:")
        for cid in clause_ids:
            found = _clause(store, cid)
            text = _plain(found.claim) if found else None
            lines.append(f"- {cid}: {text}" if text else f"- {cid} (internal review procedure)")
        lines.append("")
    lines += [_NEXT_STEP[decision.route], "", "Kind regards,", "The claims team", "", f"[{DISCLAIMER}]"]
    return "\n".join(lines) + "\n"


DISCLAIMER_FR = "Prototype, pas une vraie décision d'assurance."
_FR = {
    "outcome": {
        "covered": "D'après les documents reçus, votre sinistre semble être couvert.",
        "not_covered": "D'après les documents reçus, votre sinistre ne semble pas couvert par votre contrat.",
        "undetermined": "Nous n'avons pas pu prendre de décision définitive sur votre sinistre avec les documents reçus.",
    },
    "next": {
        "automatic": "Aucune démarche n'est nécessaire de votre part à ce stade.",
        "human_review": "Un gestionnaire examinera votre dossier et vous contactera si des informations complémentaires sont nécessaires.",
        "fraud_review": "Des vérifications supplémentaires sont nécessaires sur votre dossier. Un gestionnaire vous contactera si des "
                        "informations complémentaires sont nécessaires.",
    },
    "clauses": {  # translation of the synthetic contract, for the customer's convenience only
        "C-01": "Dommages de collision: les dommages de collision sont couverts lorsque l'incident survient entre les dates d'effet de la police et que les dommages déclarés sont cohérents avec l'événement déclaré.",
        "C-02": "Panne mécanique: une panne mécanique sans collision assurée est exclue de la garantie dommages de collision.",
        "C-03": "Justificatifs: l'assuré doit fournir une description de l'incident et des preuves raisonnables des dommages. L'absence de preuve ne prouve pas une fraude; elle impose un examen par une personne.",
        "C-04": "Examen approfondi: des contradictions importantes entre la date déclarée, la description des dommages, le devis de réparation et l'historique disponible imposent un examen approfondi. Un indice n'est pas, à lui seul, une preuve.",
        "C-05": "Franchise: lorsqu'un sinistre couvert est accepté, la franchise prévue par la police est déduite du montant de réparation admissible.",
    },
}


def _number(store: EvidenceStore, evidence_id: str, key: str):
    found = next((e for e in store.evidences if e.evidence_id == evidence_id), None)
    return found.attributes.get(key) if found else None


def _reason_fr(decision: Decision, store: EvidenceStore) -> str:
    """The reason in French, from the decision and the store only."""
    if decision.decision == "covered":
        estimate, deductible = _number(store, "ev-pdf-estimate-amount", "amount_eur"), _number(store, "ev-policy-deductible", "deductible_eur")
        if estimate is not None and deductible is not None:
            return f"Le montant éligible correspond au devis de réparation ({estimate:g} EUR) moins la franchise ({deductible:g} EUR)."
        return "Le montant éligible correspond au devis de réparation moins la franchise."
    if decision.decision == "not_covered":
        return "Le type d'incident déclaré n'est pas couvert par votre contrat."
    return "Certaines informations de votre dossier doivent être vérifiées."


def draft_letter_fr(decision: Decision, store: EvidenceStore) -> str:
    """The French version of `draft_letter`: same facts, same clauses, no internal wording."""
    lines = [f"[{DISCLAIMER_FR}]", "[BROUILLON à relire par une personne, non envoyé au client]", "",
             f"Sinistre {decision.claim_id}", "", "Madame, Monsieur,", "", _FR["outcome"][decision.decision]]
    if decision.decision == "covered" and decision.eligible_amount_eur is not None:
        lines.append(f"Le montant éligible est de {decision.eligible_amount_eur:g} EUR.")
    lines += ["", f"Motif: {_reason_fr(decision, store)}", ""]
    clause_ids = [c for c in decision.citations if c.startswith("C-")]
    if clause_ids:
        lines.append("Clauses du contrat appliquées (traduction non contractuelle):")
        for cid in clause_ids:  # same rule as the English letter: a clause with internal wording is not quoted
            found = _clause(store, cid)
            shown = found is not None and _plain(found.claim) and _FR["clauses"].get(cid)
            lines.append(f"- {cid}: {shown}" if shown else f"- {cid} (procédure interne de vérification)")
        lines.append("")
    lines += [_FR["next"][decision.route], "", "Cordialement,", "L'équipe sinistres", "", f"[{DISCLAIMER_FR}]"]
    return "\n".join(lines) + "\n"
