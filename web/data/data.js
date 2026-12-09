window.VERICLAIM_DATA = {
 "disclaimer": "Prototype, not a real insurance decision.",
 "claims": [
  {
   "claim_id": "CLM-SYN-001",
   "disclaimer": "Prototype, not a real insurance decision.",
   "decision": {
    "claim_id": "CLM-SYN-001",
    "decision": "covered",
    "route": "automatic",
    "fraud_score": 0.0,
    "fraud_label": "low",
    "fraud_signals": [],
    "eligible_amount_eur": 1550.0,
    "citations": [
     "C-01",
     "C-05",
     "ev-form-incident-date",
     "ev-pdf-estimate-amount",
     "ev-policy-deductible"
    ],
    "confidence": 0.99,
    "needs_human_review": false,
    "explanation": "Covered. Eligible amount is the estimate of 1850 EUR minus the deductible of 300 EUR.",
    "errors": []
   },
   "rule": {
    "id": 5,
    "name": "covered, deductible subtracted (clauses C-01 and C-05)"
   },
   "evidence_store": {
    "claim_id": "CLM-SYN-001",
    "domain": "auto",
    "evidences": [
     {
      "evidence_id": "ev-form-incident-date",
      "source_type": "form",
      "source_ref": "claims.json#/CLM-SYN-001/incident/date",
      "claim": "The declared incident date is 2026-11-17.",
      "confidence": 1.0,
      "attributes": {
       "incident_date": "2026-11-17"
      }
     },
     {
      "evidence_id": "ev-form-incident-type",
      "source_type": "form",
      "source_ref": "claims.json#/CLM-SYN-001/incident/type",
      "claim": "The declared incident type is 'collision'.",
      "confidence": 1.0,
      "attributes": {
       "incident_type": "collision"
      }
     },
     {
      "evidence_id": "ev-form-amount",
      "source_type": "form",
      "source_ref": "claims.json#/CLM-SYN-001/estimated_amount_eur",
      "claim": "The declared estimated amount is 1850 EUR.",
      "confidence": 1.0,
      "attributes": {
       "amount_eur": 1850.0
      }
     },
     {
      "evidence_id": "ev-form-description",
      "source_type": "form",
      "source_ref": "claims.json#/CLM-SYN-001/incident/description",
      "claim": "The claimant describes the incident as: \"Lateral impact while parking.\"",
      "confidence": 1.0,
      "attributes": {
       "description": "Lateral impact while parking."
      }
     },
     {
      "evidence_id": "ev-policy-period",
      "source_type": "contract",
      "source_ref": "policies.json#/POL-SYN-AUTO-001/effective_from..effective_to",
      "claim": "Policy POL-SYN-AUTO-001 is effective from 2026-01-01 to 2026-12-31.",
      "confidence": 1.0,
      "attributes": {
       "policy_id": "POL-SYN-AUTO-001",
       "effective_from": "2026-01-01",
       "effective_to": "2026-12-31"
      }
     },
     {
      "evidence_id": "ev-policy-coverage",
      "source_type": "contract",
      "source_ref": "policies.json#/POL-SYN-AUTO-001/coverage",
      "claim": "Policy POL-SYN-AUTO-001 covers: collision_damage, theft, glass.",
      "confidence": 1.0,
      "attributes": {
       "coverage": [
        "collision_damage",
        "theft",
        "glass"
       ]
      }
     },
     {
      "evidence_id": "ev-policy-deductible",
      "source_type": "contract",
      "source_ref": "policies.json#/POL-SYN-AUTO-001/deductible_eur",
      "claim": "Policy POL-SYN-AUTO-001 has a deductible of 300 EUR.",
      "confidence": 1.0,
      "attributes": {
       "deductible_eur": 300.0
      }
     },
     {
      "evidence_id": "ev-pdf-estimate-amount",
      "source_type": "pdf",
      "source_ref": "repair-estimate.txt#Montant total TTC",
      "claim": "The repair estimate states a total amount of 1850 EUR.",
      "confidence": 0.99,
      "attributes": {
       "amount_eur": 1850
      }
     },
     {
      "evidence_id": "ev-pdf-estimate-date",
      "source_type": "pdf",
      "source_ref": "repair-estimate.txt#Date du devis",
      "claim": "The repair estimate is dated 2026-11-18.",
      "confidence": 0.99,
      "attributes": {
       "estimate_date": "2026-11-18"
      }
     },
     {
      "evidence_id": "ev-pdf-estimate-zone",
      "source_type": "pdf",
      "source_ref": "repair-estimate.txt#Zone",
      "claim": "The repair estimate covers: aile avant gauche et portiere avant gauche.",
      "confidence": 0.99,
      "attributes": {
       "zone": "aile avant gauche et portiere avant gauche"
      }
     },
     {
      "evidence_id": "ev-photo-left-side",
      "source_type": "image",
      "source_ref": "damage-left-side.svg#damage",
      "claim": "The photo damage-left-side.svg shows moderate damage (front/left/side).",
      "confidence": 0.9,
      "attributes": {
       "damaged": true,
       "severity": "moderate",
       "sides": [
        "front",
        "left",
        "side"
       ],
       "damage_ratio": 0.07
      }
     },
     {
      "evidence_id": "ev-clause-c-01",
      "source_type": "contract",
      "source_ref": "contracts/auto-policy-synthetic.md#C-01",
      "claim": "Collision damage: Collision damage is covered when the incident occurs between the policy effective dates and the reported damage is consistent with the declared event.",
      "confidence": 1.0,
      "attributes": {
       "clause_id": "C-01",
       "selected_by": "rule:contract_load"
      }
     },
     {
      "evidence_id": "ev-clause-c-02",
      "source_type": "contract",
      "source_ref": "contracts/auto-policy-synthetic.md#C-02",
      "claim": "Mechanical failure: Mechanical failure without an insured collision is excluded from `collision_damage` coverage.",
      "confidence": 1.0,
      "attributes": {
       "clause_id": "C-02",
       "selected_by": "rule:contract_load"
      }
     },
     {
      "evidence_id": "ev-clause-c-03",
      "source_type": "contract",
      "source_ref": "contracts/auto-policy-synthetic.md#C-03",
      "claim": "Evidence requirement: The claimant must provide a description of the incident and reasonable evidence of the damage. Missing evidence does not prove fraud; it requires human review.",
      "confidence": 1.0,
      "attributes": {
       "clause_id": "C-03",
       "selected_by": "rule:contract_load"
      }
     },
     {
      "evidence_id": "ev-clause-c-04",
      "source_type": "contract",
      "source_ref": "contracts/auto-policy-synthetic.md#C-04",
      "claim": "Fraud review: Material contradictions between the declared date, the damage description, the repair estimate and available history require a fraud review. A fraud signal is not, by itself, proof of fraud.",
      "confidence": 1.0,
      "attributes": {
       "clause_id": "C-04",
       "selected_by": "rule:contract_load"
      }
     },
     {
      "evidence_id": "ev-clause-c-05",
      "source_type": "contract",
      "source_ref": "contracts/auto-policy-synthetic.md#C-05",
      "claim": "Deductible: When a covered claim is accepted, the deductible stated in the policy is subtracted from the eligible repair amount.",
      "confidence": 1.0,
      "attributes": {
       "clause_id": "C-05",
       "selected_by": "rule:contract_load"
      }
     }
    ],
    "fraud": {
     "score": 0.0,
     "signals": []
    },
    "consistency": {
     "status": "consistent",
     "issues": []
    }
   },
   "timings_ms": {
    "validation": 0.499,
    "form": 0.159,
    "estimate": 2.505,
    "vision": 2.996,
    "rag": 0.768,
    "consistency": 0.136,
    "fraud": 0.732,
    "store": 0.865,
    "arbiter": 0.143,
    "citation_check": 0.065,
    "rag_check": 0.543,
    "total": 10.06
   },
   "trace": [
    {
     "step": "validation",
     "status": "ok",
     "duration_ms": 0.499,
     "output_ids": [],
     "summary": "0 problem(s)",
     "error": null
    },
    {
     "step": "form",
     "status": "ok",
     "duration_ms": 0.159,
     "output_ids": [
      "ev-form-incident-date",
      "ev-form-incident-type",
      "ev-form-amount",
      "ev-form-description",
      "ev-policy-period",
      "ev-policy-coverage",
      "ev-policy-deductible"
     ],
     "summary": "0 error(s)",
     "error": null
    },
    {
     "step": "estimate",
     "status": "ok",
     "duration_ms": 2.505,
     "output_ids": [
      "ev-pdf-estimate-amount",
      "ev-pdf-estimate-date",
      "ev-pdf-estimate-zone"
     ],
     "summary": "0 error(s)",
     "error": null
    },
    {
     "step": "vision",
     "status": "ok",
     "duration_ms": 2.996,
     "output_ids": [
      "ev-photo-left-side"
     ],
     "summary": "0 error(s)",
     "error": null
    },
    {
     "step": "rag",
     "status": "ok",
     "duration_ms": 0.768,
     "output_ids": [],
     "summary": "5 clauses loaded",
     "error": null
    },
    {
     "step": "consistency",
     "status": "ok",
     "duration_ms": 0.136,
     "output_ids": [],
     "summary": "consistent, 0 issue(s)",
     "error": null
    },
    {
     "step": "fraud",
     "status": "ok",
     "duration_ms": 0.732,
     "output_ids": [],
     "summary": "score 0, 0 indicator(s)",
     "error": null
    },
    {
     "step": "store",
     "status": "ok",
     "duration_ms": 0.865,
     "output_ids": [],
     "summary": "16 evidences",
     "error": null
    },
    {
     "step": "arbiter",
     "status": "ok",
     "duration_ms": 0.143,
     "output_ids": [
      "C-01",
      "C-05",
      "ev-form-incident-date",
      "ev-pdf-estimate-amount",
      "ev-policy-deductible"
     ],
     "summary": "covered/automatic by rule 5",
     "error": null
    },
    {
     "step": "citation_check",
     "status": "ok",
     "duration_ms": 0.065,
     "output_ids": [],
     "summary": "ok",
     "error": null
    },
    {
     "step": "rag_check",
     "status": "ok",
     "duration_ms": 0.543,
     "output_ids": [],
     "summary": "v1 agrees: False; v2 agrees: False",
     "error": null
    }
   ],
   "rag": {
    "query": "collision Lateral impact while parking.",
    "bm25_top3": [
     "C-02",
     "C-01"
    ],
    "rule_clauses": [
     "C-01",
     "C-05"
    ],
    "recall": 0.5,
    "agrees": false,
    "v2": {
     "query": "collision",
     "bm25_top3": [
      "C-02",
      "C-01"
     ],
     "rule_clauses": [
      "C-01",
      "C-05"
     ],
     "recall": 0.5,
     "agrees": false
    }
   },
   "rag_agrees_with_rules": false,
   "rag_v2_agrees_with_rules": false,
   "result_file": "results/CLM-SYN-001.json",
   "counterfactual": {
    "changed": false,
    "edits": [],
    "new_decision": null,
    "single_edit_effects": [],
    "sentence": "No small change of the evidences would change the decision (covered, automatic). There is no contradiction to resolve between the form and the estimate."
   },
   "graph": {
    "nodes": [
     {
      "id": "decision",
      "kind": "decision",
      "label": "covered / automatic",
      "detail": "Covered. Eligible amount is the estimate of 1850 EUR minus the deductible of 300 EUR."
     },
     {
      "id": "rule",
      "kind": "rule",
      "label": "Rule 5: covered, deductible subtracted (clauses C-01 and C-05)",
      "detail": "covered, deductible subtracted (clauses C-01 and C-05)"
     },
     {
      "id": "C-01",
      "kind": "clause",
      "label": "C-01",
      "detail": "Collision damage: Collision damage is covered when the incident occurs between the policy effective dates and the reported damage is consistent with the declared event.",
      "source_type": "contract",
      "confidence": 1.0
     },
     {
      "id": "src:C-01",
      "kind": "source",
      "source": {
       "found": true,
       "ref": "contracts/auto-policy-synthetic.md#C-01",
       "file": "auto-policy-synthetic.md",
       "line_no": 3,
       "text": "## Clause C-01 - Collision damage"
      },
      "label": "auto-policy-synthetic.md line 3",
      "detail": "## Clause C-01 - Collision damage"
     },
     {
      "id": "C-05",
      "kind": "clause",
      "label": "C-05",
      "detail": "Deductible: When a covered claim is accepted, the deductible stated in the policy is subtracted from the eligible repair amount.",
      "source_type": "contract",
      "confidence": 1.0
     },
     {
      "id": "src:C-05",
      "kind": "source",
      "source": {
       "found": true,
       "ref": "contracts/auto-policy-synthetic.md#C-05",
       "file": "auto-policy-synthetic.md",
       "line_no": 19,
       "text": "## Clause C-05 - Deductible"
      },
      "label": "auto-policy-synthetic.md line 19",
      "detail": "## Clause C-05 - Deductible"
     },
     {
      "id": "ev-form-incident-date",
      "kind": "evidence",
      "label": "ev-form-incident-date",
      "detail": "The declared incident date is 2026-11-17.",
      "source_type": "form",
      "confidence": 1.0
     },
     {
      "id": "src:ev-form-incident-date",
      "kind": "source",
      "source": {
       "found": true,
       "ref": "claims.json#/CLM-SYN-001/incident/date",
       "file": "claims.json",
       "line_no": 5,
       "text": "\"incident\": { \"date\": \"2026-11-17\", \"type\": \"collision\", \"description\": \"Lateral impact while parking.\" },"
      },
      "label": "claims.json line 5",
      "detail": "\"incident\": { \"date\": \"2026-11-17\", \"type\": \"collision\", \"description\": \"Lateral impact while parking.\" },"
     },
     {
      "id": "ev-pdf-estimate-amount",
      "kind": "evidence",
      "label": "ev-pdf-estimate-amount",
      "detail": "The repair estimate states a total amount of 1850 EUR.",
      "source_type": "pdf",
      "confidence": 0.99
     },
     {
      "id": "src:ev-pdf-estimate-amount",
      "kind": "source",
      "source": {
       "found": true,
       "ref": "repair-estimate.txt#Montant total TTC",
       "file": "repair-estimate.txt",
       "line_no": 5,
       "text": "Montant total TTC: 1850 EUR"
      },
      "label": "repair-estimate.txt line 5",
      "detail": "Montant total TTC: 1850 EUR"
     },
     {
      "id": "ev-policy-deductible",
      "kind": "evidence",
      "label": "ev-policy-deductible",
      "detail": "Policy POL-SYN-AUTO-001 has a deductible of 300 EUR.",
      "source_type": "contract",
      "confidence": 1.0
     },
     {
      "id": "src:ev-policy-deductible",
      "kind": "source",
      "source": {
       "found": true,
       "ref": "policies.json#/POL-SYN-AUTO-001/deductible_eur",
       "file": "policies.json",
       "line_no": 8,
       "text": "\"deductible_eur\": 300"
      },
      "label": "policies.json line 8",
      "detail": "\"deductible_eur\": 300"
     }
    ],
    "edges": [
     {
      "from": "decision",
      "to": "rule"
     },
     {
      "from": "rule",
      "to": "C-01"
     },
     {
      "from": "C-01",
      "to": "src:C-01"
     },
     {
      "from": "rule",
      "to": "C-05"
     },
     {
      "from": "C-05",
      "to": "src:C-05"
     },
     {
      "from": "rule",
      "to": "ev-form-incident-date"
     },
     {
      "from": "ev-form-incident-date",
      "to": "src:ev-form-incident-date"
     },
     {
      "from": "rule",
      "to": "ev-pdf-estimate-amount"
     },
     {
      "from": "ev-pdf-estimate-amount",
      "to": "src:ev-pdf-estimate-amount"
     },
     {
      "from": "rule",
      "to": "ev-policy-deductible"
     },
     {
      "from": "ev-policy-deductible",
      "to": "src:ev-policy-deductible"
     }
    ],
    "chains": [
     {
      "citation": "C-01",
      "decision": "covered / automatic",
      "rule": "Rule 5: covered, deductible subtracted (clauses C-01 and C-05)",
      "evidence": {
       "evidence_id": "ev-clause-c-01",
       "source_type": "contract",
       "source_ref": "contracts/auto-policy-synthetic.md#C-01",
       "claim": "Collision damage: Collision damage is covered when the incident occurs between the policy effective dates and the reported damage is consistent with the declared event.",
       "confidence": 1.0,
       "attributes": {
        "clause_id": "C-01",
        "selected_by": "rule:contract_load"
       }
      },
      "source": {
       "found": true,
       "ref": "contracts/auto-policy-synthetic.md#C-01",
       "file": "auto-policy-synthetic.md",
       "line_no": 3,
       "text": "## Clause C-01 - Collision damage"
      }
     },
     {
      "citation": "C-05",
      "decision": "covered / automatic",
      "rule": "Rule 5: covered, deductible subtracted (clauses C-01 and C-05)",
      "evidence": {
       "evidence_id": "ev-clause-c-05",
       "source_type": "contract",
       "source_ref": "contracts/auto-policy-synthetic.md#C-05",
       "claim": "Deductible: When a covered claim is accepted, the deductible stated in the policy is subtracted from the eligible repair amount.",
       "confidence": 1.0,
       "attributes": {
        "clause_id": "C-05",
        "selected_by": "rule:contract_load"
       }
      },
      "source": {
       "found": true,
       "ref": "contracts/auto-policy-synthetic.md#C-05",
       "file": "auto-policy-synthetic.md",
       "line_no": 19,
       "text": "## Clause C-05 - Deductible"
      }
     },
     {
      "citation": "ev-form-incident-date",
      "decision": "covered / automatic",
      "rule": "Rule 5: covered, deductible subtracted (clauses C-01 and C-05)",
      "evidence": {
       "evidence_id": "ev-form-incident-date",
       "source_type": "form",
       "source_ref": "claims.json#/CLM-SYN-001/incident/date",
       "claim": "The declared incident date is 2026-11-17.",
       "confidence": 1.0,
       "attributes": {
        "incident_date": "2026-11-17"
       }
      },
      "source": {
       "found": true,
       "ref": "claims.json#/CLM-SYN-001/incident/date",
       "file": "claims.json",
       "line_no": 5,
       "text": "\"incident\": { \"date\": \"2026-11-17\", \"type\": \"collision\", \"description\": \"Lateral impact while parking.\" },"
      }
     },
     {
      "citation": "ev-pdf-estimate-amount",
      "decision": "covered / automatic",
      "rule": "Rule 5: covered, deductible subtracted (clauses C-01 and C-05)",
      "evidence": {
       "evidence_id": "ev-pdf-estimate-amount",
       "source_type": "pdf",
       "source_ref": "repair-estimate.txt#Montant total TTC",
       "claim": "The repair estimate states a total amount of 1850 EUR.",
       "confidence": 0.99,
       "attributes": {
        "amount_eur": 1850
       }
      },
      "source": {
       "found": true,
       "ref": "repair-estimate.txt#Montant total TTC",
       "file": "repair-estimate.txt",
       "line_no": 5,
       "text": "Montant total TTC: 1850 EUR"
      }
     },
     {
      "citation": "ev-policy-deductible",
      "decision": "covered / automatic",
      "rule": "Rule 5: covered, deductible subtracted (clauses C-01 and C-05)",
      "evidence": {
       "evidence_id": "ev-policy-deductible",
       "source_type": "contract",
       "source_ref": "policies.json#/POL-SYN-AUTO-001/deductible_eur",
       "claim": "Policy POL-SYN-AUTO-001 has a deductible of 300 EUR.",
       "confidence": 1.0,
       "attributes": {
        "deductible_eur": 300.0
       }
      },
      "source": {
       "found": true,
       "ref": "policies.json#/POL-SYN-AUTO-001/deductible_eur",
       "file": "policies.json",
       "line_no": 8,
       "text": "\"deductible_eur\": 300"
      }
     }
    ]
   },
   "letter": "[Prototype, not a real insurance decision.]\n[DRAFT for human review, not sent to the customer]\n\nClaim CLM-SYN-001\n\nDear policyholder,\n\nBased on the documents received, your claim appears to be covered.\nThe eligible amount is 1550 EUR.\n\nReason: Covered. Eligible amount is the estimate of 1850 EUR minus the deductible of 300 EUR.\n\nContract clauses applied:\n- C-01: Collision damage: Collision damage is covered when the incident occurs between the policy effective dates and the reported damage is consistent with the declared event.\n- C-05: Deductible: When a covered claim is accepted, the deductible stated in the policy is subtracted from the eligible repair amount.\n\nDocuments and facts this decision rests on:\n- ev-form-incident-date: The declared incident date is 2026-11-17.\n- ev-pdf-estimate-amount: The repair estimate states a total amount of 1850 EUR.\n- ev-policy-deductible: Policy POL-SYN-AUTO-001 has a deductible of 300 EUR.\n\nNo further action is needed from you at this stage.\n\nKind regards,\nThe claims team\n\n[Prototype, not a real insurance decision.]\n"
  },
  {
   "claim_id": "CLM-SYN-002",
   "disclaimer": "Prototype, not a real insurance decision.",
   "decision": {
    "claim_id": "CLM-SYN-002",
    "decision": "undetermined",
    "route": "human_review",
    "fraud_score": 0.0,
    "fraud_label": "unknown",
    "fraud_signals": [],
    "eligible_amount_eur": null,
    "citations": [
     "C-03",
     "ev-validation-missing-estimate"
    ],
    "confidence": 1.0,
    "needs_human_review": true,
    "explanation": "Required evidence is missing or unusable (repair estimate missing (no .txt or .pdf attachment); needs_human_review in validation; missing ev-pdf-estimate-amount). Missing evidence does not prove fraud; a human must review the claim.",
    "errors": [
     {
      "state": "needs_human_review",
      "step": "validation",
      "detail": "repair estimate missing (no .txt or .pdf attachment)"
     }
    ]
   },
   "rule": {
    "id": 1,
    "name": "required evidence is missing or unusable (clause C-03)"
   },
   "evidence_store": {
    "claim_id": "CLM-SYN-002",
    "domain": "auto",
    "evidences": [
     {
      "evidence_id": "ev-validation-missing-estimate",
      "source_type": "form",
      "source_ref": "CLM-SYN-002#/attachments",
      "claim": "Validation problem (needs_human_review): repair estimate missing (no .txt or .pdf attachment)",
      "confidence": 1.0,
      "attributes": {
       "state": "needs_human_review",
       "detail": "repair estimate missing (no .txt or .pdf attachment)"
      }
     },
     {
      "evidence_id": "ev-form-incident-date",
      "source_type": "form",
      "source_ref": "claims.json#/CLM-SYN-002/incident/date",
      "claim": "The declared incident date is 2026-11-20.",
      "confidence": 1.0,
      "attributes": {
       "incident_date": "2026-11-20"
      }
     },
     {
      "evidence_id": "ev-form-incident-type",
      "source_type": "form",
      "source_ref": "claims.json#/CLM-SYN-002/incident/type",
      "claim": "The declared incident type is 'collision'.",
      "confidence": 1.0,
      "attributes": {
       "incident_type": "collision"
      }
     },
     {
      "evidence_id": "ev-form-amount",
      "source_type": "form",
      "source_ref": "claims.json#/CLM-SYN-002/estimated_amount_eur",
      "claim": "The declared estimated amount is 4200 EUR.",
      "confidence": 1.0,
      "attributes": {
       "amount_eur": 4200.0
      }
     },
     {
      "evidence_id": "ev-form-description",
      "source_type": "form",
      "source_ref": "claims.json#/CLM-SYN-002/incident/description",
      "claim": "The claimant describes the incident as: \"Front impact at low speed.\"",
      "confidence": 1.0,
      "attributes": {
       "description": "Front impact at low speed."
      }
     },
     {
      "evidence_id": "ev-policy-period",
      "source_type": "contract",
      "source_ref": "policies.json#/POL-SYN-AUTO-002/effective_from..effective_to",
      "claim": "Policy POL-SYN-AUTO-002 is effective from 2026-01-01 to 2026-12-31.",
      "confidence": 1.0,
      "attributes": {
       "policy_id": "POL-SYN-AUTO-002",
       "effective_from": "2026-01-01",
       "effective_to": "2026-12-31"
      }
     },
     {
      "evidence_id": "ev-policy-coverage",
      "source_type": "contract",
      "source_ref": "policies.json#/POL-SYN-AUTO-002/coverage",
      "claim": "Policy POL-SYN-AUTO-002 covers: collision_damage, theft, glass.",
      "confidence": 1.0,
      "attributes": {
       "coverage": [
        "collision_damage",
        "theft",
        "glass"
       ]
      }
     },
     {
      "evidence_id": "ev-policy-deductible",
      "source_type": "contract",
      "source_ref": "policies.json#/POL-SYN-AUTO-002/deductible_eur",
      "claim": "Policy POL-SYN-AUTO-002 has a deductible of 500 EUR.",
      "confidence": 1.0,
      "attributes": {
       "deductible_eur": 500.0
      }
     },
     {
      "evidence_id": "ev-photo-front-bumper",
      "source_type": "image",
      "source_ref": "damage-front-bumper.svg#title",
      "claim": "The photo damage-front-bumper.svg shows no notable damage (front).",
      "confidence": 0.86,
      "attributes": {
       "damaged": false,
       "severity": "none",
       "sides": [
        "front"
       ],
       "damage_ratio": 0.0
      }
     },
     {
      "evidence_id": "ev-clause-c-01",
      "source_type": "contract",
      "source_ref": "contracts/auto-policy-synthetic.md#C-01",
      "claim": "Collision damage: Collision damage is covered when the incident occurs between the policy effective dates and the reported damage is consistent with the declared event.",
      "confidence": 1.0,
      "attributes": {
       "clause_id": "C-01",
       "selected_by": "rule:contract_load"
      }
     },
     {
      "evidence_id": "ev-clause-c-02",
      "source_type": "contract",
      "source_ref": "contracts/auto-policy-synthetic.md#C-02",
      "claim": "Mechanical failure: Mechanical failure without an insured collision is excluded from `collision_damage` coverage.",
      "confidence": 1.0,
      "attributes": {
       "clause_id": "C-02",
       "selected_by": "rule:contract_load"
      }
     },
     {
      "evidence_id": "ev-clause-c-03",
      "source_type": "contract",
      "source_ref": "contracts/auto-policy-synthetic.md#C-03",
      "claim": "Evidence requirement: The claimant must provide a description of the incident and reasonable evidence of the damage. Missing evidence does not prove fraud; it requires human review.",
      "confidence": 1.0,
      "attributes": {
       "clause_id": "C-03",
       "selected_by": "rule:contract_load"
      }
     },
     {
      "evidence_id": "ev-clause-c-04",
      "source_type": "contract",
      "source_ref": "contracts/auto-policy-synthetic.md#C-04",
      "claim": "Fraud review: Material contradictions between the declared date, the damage description, the repair estimate and available history require a fraud review. A fraud signal is not, by itself, proof of fraud.",
      "confidence": 1.0,
      "attributes": {
       "clause_id": "C-04",
       "selected_by": "rule:contract_load"
      }
     },
     {
      "evidence_id": "ev-clause-c-05",
      "source_type": "contract",
      "source_ref": "contracts/auto-policy-synthetic.md#C-05",
      "claim": "Deductible: When a covered claim is accepted, the deductible stated in the policy is subtracted from the eligible repair amount.",
      "confidence": 1.0,
      "attributes": {
       "clause_id": "C-05",
       "selected_by": "rule:contract_load"
      }
     }
    ],
    "fraud": {
     "score": 0.0,
     "signals": []
    },
    "consistency": {
     "status": "ambiguous",
     "issues": [
      "Damage is declared (ev-form-description) but no photo shows any (ev-photo-front-bumper); it may be another angle, so a human should look."
     ]
    }
   },
   "timings_ms": {
    "validation": 0.546,
    "form": 0.866,
    "vision": 3.194,
    "rag": 0.222,
    "consistency": 2.353,
    "fraud": 2.097,
    "store": 0.79,
    "arbiter": 2.956,
    "citation_check": 0.905,
    "rag_check": 1.738,
    "total": 16.247
   },
   "trace": [
    {
     "step": "validation",
     "status": "ok",
     "duration_ms": 0.546,
     "output_ids": [
      "ev-validation-missing-estimate"
     ],
     "summary": "1 problem(s)",
     "error": null
    },
    {
     "step": "form",
     "status": "ok",
     "duration_ms": 0.866,
     "output_ids": [
      "ev-form-incident-date",
      "ev-form-incident-type",
      "ev-form-amount",
      "ev-form-description",
      "ev-policy-period",
      "ev-policy-coverage",
      "ev-policy-deductible"
     ],
     "summary": "0 error(s)",
     "error": null
    },
    {
     "step": "vision",
     "status": "ok",
     "duration_ms": 3.194,
     "output_ids": [
      "ev-photo-front-bumper"
     ],
     "summary": "0 error(s)",
     "error": null
    },
    {
     "step": "rag",
     "status": "ok",
     "duration_ms": 0.222,
     "output_ids": [],
     "summary": "5 clauses loaded",
     "error": null
    },
    {
     "step": "consistency",
     "status": "ok",
     "duration_ms": 2.353,
     "output_ids": [],
     "summary": "ambiguous, 1 issue(s)",
     "error": null
    },
    {
     "step": "fraud",
     "status": "ok",
     "duration_ms": 2.097,
     "output_ids": [],
     "summary": "score 0, 0 indicator(s)",
     "error": null
    },
    {
     "step": "store",
     "status": "ok",
     "duration_ms": 0.79,
     "output_ids": [],
     "summary": "14 evidences",
     "error": null
    },
    {
     "step": "arbiter",
     "status": "ok",
     "duration_ms": 2.956,
     "output_ids": [
      "C-03",
      "ev-validation-missing-estimate"
     ],
     "summary": "undetermined/human_review by rule 1",
     "error": null
    },
    {
     "step": "citation_check",
     "status": "ok",
     "duration_ms": 0.905,
     "output_ids": [],
     "summary": "ok",
     "error": null
    },
    {
     "step": "rag_check",
     "status": "ok",
     "duration_ms": 1.738,
     "output_ids": [],
     "summary": "v1 agrees: False; v2 agrees: True",
     "error": null
    }
   ],
   "rag": {
    "query": "collision Front impact at low speed.",
    "bm25_top3": [
     "C-02",
     "C-01"
    ],
    "rule_clauses": [
     "C-03"
    ],
    "recall": 0.0,
    "agrees": false,
    "v2": {
     "query": "collision Damage is declared () but no photo shows any (); it may be another angle, so a human should look. needs human review repair estimate missing (no .txt or .pdf attachment)",
     "bm25_top3": [
      "C-03",
      "C-04",
      "C-01"
     ],
     "rule_clauses": [
      "C-03"
     ],
     "recall": 1.0,
     "agrees": true
    }
   },
   "rag_agrees_with_rules": false,
   "rag_v2_agrees_with_rules": true,
   "result_file": "results/CLM-SYN-002.json",
   "counterfactual": {
    "changed": false,
    "edits": [],
    "new_decision": null,
    "single_edit_effects": [],
    "sentence": "No small change of the evidences would change the decision (undetermined, human_review). Fix the file first: repair estimate missing (no .txt or .pdf attachment) (ev-validation-missing-estimate)."
   },
   "graph": {
    "nodes": [
     {
      "id": "decision",
      "kind": "decision",
      "label": "undetermined / human_review",
      "detail": "Required evidence is missing or unusable (repair estimate missing (no .txt or .pdf attachment); needs_human_review in validation; missing ev-pdf-estimate-amount). Missing evidence does not prove fraud; a human must review the claim."
     },
     {
      "id": "rule",
      "kind": "rule",
      "label": "Rule 1: required evidence is missing or unusable (clause C-03)",
      "detail": "required evidence is missing or unusable (clause C-03)"
     },
     {
      "id": "C-03",
      "kind": "clause",
      "label": "C-03",
      "detail": "Evidence requirement: The claimant must provide a description of the incident and reasonable evidence of the damage. Missing evidence does not prove fraud; it requires human review.",
      "source_type": "contract",
      "confidence": 1.0
     },
     {
      "id": "src:C-03",
      "kind": "source",
      "source": {
       "found": true,
       "ref": "contracts/auto-policy-synthetic.md#C-03",
       "file": "auto-policy-synthetic.md",
       "line_no": 11,
       "text": "## Clause C-03 - Evidence requirement"
      },
      "label": "auto-policy-synthetic.md line 11",
      "detail": "## Clause C-03 - Evidence requirement"
     },
     {
      "id": "ev-validation-missing-estimate",
      "kind": "evidence",
      "label": "ev-validation-missing-estimate",
      "detail": "Validation problem (needs_human_review): repair estimate missing (no .txt or .pdf attachment)",
      "source_type": "form",
      "confidence": 1.0
     },
     {
      "id": "src:ev-validation-missing-estimate",
      "kind": "source",
      "source": {
       "found": true,
       "ref": "CLM-SYN-002#/attachments",
       "file": "claims.json",
       "line_no": 15,
       "text": "\"attachments\": [\"../sample-claim/damage-front-bumper.svg\"],"
      },
      "label": "claims.json line 15",
      "detail": "\"attachments\": [\"../sample-claim/damage-front-bumper.svg\"],"
     }
    ],
    "edges": [
     {
      "from": "decision",
      "to": "rule"
     },
     {
      "from": "rule",
      "to": "C-03"
     },
     {
      "from": "C-03",
      "to": "src:C-03"
     },
     {
      "from": "rule",
      "to": "ev-validation-missing-estimate"
     },
     {
      "from": "ev-validation-missing-estimate",
      "to": "src:ev-validation-missing-estimate"
     }
    ],
    "chains": [
     {
      "citation": "C-03",
      "decision": "undetermined / human_review",
      "rule": "Rule 1: required evidence is missing or unusable (clause C-03)",
      "evidence": {
       "evidence_id": "ev-clause-c-03",
       "source_type": "contract",
       "source_ref": "contracts/auto-policy-synthetic.md#C-03",
       "claim": "Evidence requirement: The claimant must provide a description of the incident and reasonable evidence of the damage. Missing evidence does not prove fraud; it requires human review.",
       "confidence": 1.0,
       "attributes": {
        "clause_id": "C-03",
        "selected_by": "rule:contract_load"
       }
      },
      "source": {
       "found": true,
       "ref": "contracts/auto-policy-synthetic.md#C-03",
       "file": "auto-policy-synthetic.md",
       "line_no": 11,
       "text": "## Clause C-03 - Evidence requirement"
      }
     },
     {
      "citation": "ev-validation-missing-estimate",
      "decision": "undetermined / human_review",
      "rule": "Rule 1: required evidence is missing or unusable (clause C-03)",
      "evidence": {
       "evidence_id": "ev-validation-missing-estimate",
       "source_type": "form",
       "source_ref": "CLM-SYN-002#/attachments",
       "claim": "Validation problem (needs_human_review): repair estimate missing (no .txt or .pdf attachment)",
       "confidence": 1.0,
       "attributes": {
        "state": "needs_human_review",
        "detail": "repair estimate missing (no .txt or .pdf attachment)"
       }
      },
      "source": {
       "found": true,
       "ref": "CLM-SYN-002#/attachments",
       "file": "claims.json",
       "line_no": 15,
       "text": "\"attachments\": [\"../sample-claim/damage-front-bumper.svg\"],"
      }
     }
    ]
   },
   "letter": "[Prototype, not a real insurance decision.]\n[DRAFT for human review, not sent to the customer]\n\nClaim CLM-SYN-002\n\nDear policyholder,\n\nWe could not reach a final decision on your claim with the documents received.\n\nReason: Some information in your file needs to be checked.\n\nContract clauses applied:\n- C-03 (internal review procedure)\n\nDocuments and facts this decision rests on:\n- ev-validation-missing-estimate: Validation problem (needs_human_review): repair estimate missing (no .txt or .pdf attachment)\n\nA claims handler will review your file and contact you if more information is needed.\n\nKind regards,\nThe claims team\n\n[Prototype, not a real insurance decision.]\n"
  },
  {
   "claim_id": "CLM-SYN-003",
   "disclaimer": "Prototype, not a real insurance decision.",
   "decision": {
    "claim_id": "CLM-SYN-003",
    "decision": "undetermined",
    "route": "fraud_review",
    "fraud_score": 0.8,
    "fraud_label": "high",
    "fraud_signals": [
     "Indicator: declared amount 9800 EUR (ev-form-amount) and estimate amount 1850 EUR (ev-pdf-estimate-amount) differ by more than 15%.",
     "Indicator: estimate dated 2026-11-18 (ev-pdf-estimate-date) is before the incident date 2026-11-25 (ev-form-incident-date)."
    ],
    "eligible_amount_eur": null,
    "citations": [
     "C-01",
     "C-04",
     "ev-form-amount",
     "ev-pdf-estimate-amount",
     "ev-pdf-estimate-date",
     "ev-form-incident-date"
    ],
    "confidence": 0.99,
    "needs_human_review": true,
    "explanation": "Fraud indicators need a human check (score 0.80, consistency inconsistent). Indicators are not proof of fraud. Declared amount 9800 EUR (ev-form-amount) differs by more than 15% from the estimate amount 1850 EUR (ev-pdf-estimate-amount). Estimate dated 2026-11-18 (ev-pdf-estimate-date) is before the incident date 2026-11-25 (ev-form-incident-date).",
    "errors": []
   },
   "rule": {
    "id": 4,
    "name": "contradictions or fraud indicators need a human (clause C-04); ambiguous evidences go to human review (C-03)"
   },
   "evidence_store": {
    "claim_id": "CLM-SYN-003",
    "domain": "auto",
    "evidences": [
     {
      "evidence_id": "ev-form-incident-date",
      "source_type": "form",
      "source_ref": "claims.json#/CLM-SYN-003/incident/date",
      "claim": "The declared incident date is 2026-11-25.",
      "confidence": 1.0,
      "attributes": {
       "incident_date": "2026-11-25"
      }
     },
     {
      "evidence_id": "ev-form-incident-type",
      "source_type": "form",
      "source_ref": "claims.json#/CLM-SYN-003/incident/type",
      "claim": "The declared incident type is 'collision'.",
      "confidence": 1.0,
      "attributes": {
       "incident_type": "collision"
      }
     },
     {
      "evidence_id": "ev-form-amount",
      "source_type": "form",
      "source_ref": "claims.json#/CLM-SYN-003/estimated_amount_eur",
      "claim": "The declared estimated amount is 9800 EUR.",
      "confidence": 1.0,
      "attributes": {
       "amount_eur": 9800.0
      }
     },
     {
      "evidence_id": "ev-form-description",
      "source_type": "form",
      "source_ref": "claims.json#/CLM-SYN-003/incident/description",
      "claim": "The claimant describes the incident as: \"Major damage reported after an alleged overnight incident.\"",
      "confidence": 1.0,
      "attributes": {
       "description": "Major damage reported after an alleged overnight incident."
      }
     },
     {
      "evidence_id": "ev-policy-period",
      "source_type": "contract",
      "source_ref": "policies.json#/POL-SYN-AUTO-003/effective_from..effective_to",
      "claim": "Policy POL-SYN-AUTO-003 is effective from 2026-06-01 to 2026-12-31.",
      "confidence": 1.0,
      "attributes": {
       "policy_id": "POL-SYN-AUTO-003",
       "effective_from": "2026-06-01",
       "effective_to": "2026-12-31"
      }
     },
     {
      "evidence_id": "ev-policy-coverage",
      "source_type": "contract",
      "source_ref": "policies.json#/POL-SYN-AUTO-003/coverage",
      "claim": "Policy POL-SYN-AUTO-003 covers: collision_damage.",
      "confidence": 1.0,
      "attributes": {
       "coverage": [
        "collision_damage"
       ]
      }
     },
     {
      "evidence_id": "ev-policy-deductible",
      "source_type": "contract",
      "source_ref": "policies.json#/POL-SYN-AUTO-003/deductible_eur",
      "claim": "Policy POL-SYN-AUTO-003 has a deductible of 750 EUR.",
      "confidence": 1.0,
      "attributes": {
       "deductible_eur": 750.0
      }
     },
     {
      "evidence_id": "ev-pdf-estimate-amount",
      "source_type": "pdf",
      "source_ref": "repair-estimate.txt#Montant total TTC",
      "claim": "The repair estimate states a total amount of 1850 EUR.",
      "confidence": 0.99,
      "attributes": {
       "amount_eur": 1850
      }
     },
     {
      "evidence_id": "ev-pdf-estimate-date",
      "source_type": "pdf",
      "source_ref": "repair-estimate.txt#Date du devis",
      "claim": "The repair estimate is dated 2026-11-18.",
      "confidence": 0.99,
      "attributes": {
       "estimate_date": "2026-11-18"
      }
     },
     {
      "evidence_id": "ev-pdf-estimate-zone",
      "source_type": "pdf",
      "source_ref": "repair-estimate.txt#Zone",
      "claim": "The repair estimate covers: aile avant gauche et portiere avant gauche.",
      "confidence": 0.99,
      "attributes": {
       "zone": "aile avant gauche et portiere avant gauche"
      }
     },
     {
      "evidence_id": "ev-photo-left-side",
      "source_type": "image",
      "source_ref": "damage-left-side.svg#damage",
      "claim": "The photo damage-left-side.svg shows moderate damage (front/left/side).",
      "confidence": 0.9,
      "attributes": {
       "damaged": true,
       "severity": "moderate",
       "sides": [
        "front",
        "left",
        "side"
       ],
       "damage_ratio": 0.07
      }
     },
     {
      "evidence_id": "ev-clause-c-01",
      "source_type": "contract",
      "source_ref": "contracts/auto-policy-synthetic.md#C-01",
      "claim": "Collision damage: Collision damage is covered when the incident occurs between the policy effective dates and the reported damage is consistent with the declared event.",
      "confidence": 1.0,
      "attributes": {
       "clause_id": "C-01",
       "selected_by": "rule:contract_load"
      }
     },
     {
      "evidence_id": "ev-clause-c-02",
      "source_type": "contract",
      "source_ref": "contracts/auto-policy-synthetic.md#C-02",
      "claim": "Mechanical failure: Mechanical failure without an insured collision is excluded from `collision_damage` coverage.",
      "confidence": 1.0,
      "attributes": {
       "clause_id": "C-02",
       "selected_by": "rule:contract_load"
      }
     },
     {
      "evidence_id": "ev-clause-c-03",
      "source_type": "contract",
      "source_ref": "contracts/auto-policy-synthetic.md#C-03",
      "claim": "Evidence requirement: The claimant must provide a description of the incident and reasonable evidence of the damage. Missing evidence does not prove fraud; it requires human review.",
      "confidence": 1.0,
      "attributes": {
       "clause_id": "C-03",
       "selected_by": "rule:contract_load"
      }
     },
     {
      "evidence_id": "ev-clause-c-04",
      "source_type": "contract",
      "source_ref": "contracts/auto-policy-synthetic.md#C-04",
      "claim": "Fraud review: Material contradictions between the declared date, the damage description, the repair estimate and available history require a fraud review. A fraud signal is not, by itself, proof of fraud.",
      "confidence": 1.0,
      "attributes": {
       "clause_id": "C-04",
       "selected_by": "rule:contract_load"
      }
     },
     {
      "evidence_id": "ev-clause-c-05",
      "source_type": "contract",
      "source_ref": "contracts/auto-policy-synthetic.md#C-05",
      "claim": "Deductible: When a covered claim is accepted, the deductible stated in the policy is subtracted from the eligible repair amount.",
      "confidence": 1.0,
      "attributes": {
       "clause_id": "C-05",
       "selected_by": "rule:contract_load"
      }
     }
    ],
    "fraud": {
     "score": 0.8,
     "signals": [
      "Indicator: declared amount 9800 EUR (ev-form-amount) and estimate amount 1850 EUR (ev-pdf-estimate-amount) differ by more than 15%.",
      "Indicator: estimate dated 2026-11-18 (ev-pdf-estimate-date) is before the incident date 2026-11-25 (ev-form-incident-date)."
     ]
    },
    "consistency": {
     "status": "inconsistent",
     "issues": [
      "Declared amount 9800 EUR (ev-form-amount) differs by more than 15% from the estimate amount 1850 EUR (ev-pdf-estimate-amount).",
      "Estimate dated 2026-11-18 (ev-pdf-estimate-date) is before the incident date 2026-11-25 (ev-form-incident-date)."
     ]
    }
   },
   "timings_ms": {
    "validation": 0.78,
    "form": 1.056,
    "estimate": 1.12,
    "vision": 3.492,
    "rag": 0.318,
    "consistency": 2.911,
    "fraud": 0.136,
    "store": 0.967,
    "arbiter": 0.437,
    "citation_check": 1.395,
    "rag_check": 0.977,
    "total": 14.709
   },
   "trace": [
    {
     "step": "validation",
     "status": "ok",
     "duration_ms": 0.78,
     "output_ids": [],
     "summary": "0 problem(s)",
     "error": null
    },
    {
     "step": "form",
     "status": "ok",
     "duration_ms": 1.056,
     "output_ids": [
      "ev-form-incident-date",
      "ev-form-incident-type",
      "ev-form-amount",
      "ev-form-description",
      "ev-policy-period",
      "ev-policy-coverage",
      "ev-policy-deductible"
     ],
     "summary": "0 error(s)",
     "error": null
    },
    {
     "step": "estimate",
     "status": "ok",
     "duration_ms": 1.12,
     "output_ids": [
      "ev-pdf-estimate-amount",
      "ev-pdf-estimate-date",
      "ev-pdf-estimate-zone"
     ],
     "summary": "0 error(s)",
     "error": null
    },
    {
     "step": "vision",
     "status": "ok",
     "duration_ms": 3.492,
     "output_ids": [
      "ev-photo-left-side"
     ],
     "summary": "0 error(s)",
     "error": null
    },
    {
     "step": "rag",
     "status": "ok",
     "duration_ms": 0.318,
     "output_ids": [],
     "summary": "5 clauses loaded",
     "error": null
    },
    {
     "step": "consistency",
     "status": "ok",
     "duration_ms": 2.911,
     "output_ids": [],
     "summary": "inconsistent, 2 issue(s)",
     "error": null
    },
    {
     "step": "fraud",
     "status": "ok",
     "duration_ms": 0.136,
     "output_ids": [],
     "summary": "score 0.8, 2 indicator(s)",
     "error": null
    },
    {
     "step": "store",
     "status": "ok",
     "duration_ms": 0.967,
     "output_ids": [],
     "summary": "16 evidences",
     "error": null
    },
    {
     "step": "arbiter",
     "status": "ok",
     "duration_ms": 0.437,
     "output_ids": [
      "C-01",
      "C-04",
      "ev-form-amount",
      "ev-pdf-estimate-amount",
      "ev-pdf-estimate-date",
      "ev-form-incident-date"
     ],
     "summary": "undetermined/fraud_review by rule 4",
     "error": null
    },
    {
     "step": "citation_check",
     "status": "ok",
     "duration_ms": 1.395,
     "output_ids": [],
     "summary": "ok",
     "error": null
    },
    {
     "step": "rag_check",
     "status": "ok",
     "duration_ms": 0.977,
     "output_ids": [],
     "summary": "v1 agrees: False; v2 agrees: True",
     "error": null
    }
   ],
   "rag": {
    "query": "collision Major damage reported after an alleged overnight incident.",
    "bm25_top3": [
     "C-01",
     "C-02",
     "C-03"
    ],
    "rule_clauses": [
     "C-01",
     "C-04"
    ],
    "recall": 0.5,
    "agrees": false,
    "v2": {
     "query": "collision Declared amount 9800 EUR () differs by more than 15% from the estimate amount 1850 EUR (). Estimate dated 2026-11-18 () is before the incident date 2026-11-25 ().",
     "bm25_top3": [
      "C-04",
      "C-05",
      "C-01"
     ],
     "rule_clauses": [
      "C-01",
      "C-04"
     ],
     "recall": 1.0,
     "agrees": true
    }
   },
   "rag_agrees_with_rules": false,
   "rag_v2_agrees_with_rules": true,
   "result_file": "results/CLM-SYN-003.json",
   "counterfactual": {
    "changed": true,
    "edits": [
     {
      "evidence_id": "ev-pdf-estimate-date",
      "attribute": "estimate_date",
      "old": "2026-11-18",
      "new": "2026-11-25"
     },
     {
      "evidence_id": "ev-form-amount",
      "attribute": "amount_eur",
      "old": 9800.0,
      "new": 1850
     }
    ],
    "new_decision": {
     "claim_id": "CLM-SYN-003",
     "decision": "covered",
     "route": "automatic",
     "fraud_score": 0.0,
     "fraud_label": "low",
     "fraud_signals": [],
     "eligible_amount_eur": 1100.0,
     "citations": [
      "C-01",
      "C-05",
      "ev-form-incident-date",
      "ev-pdf-estimate-amount",
      "ev-policy-deductible"
     ],
     "confidence": 0.99,
     "needs_human_review": false,
     "explanation": "Covered. Eligible amount is the estimate of 1850 EUR minus the deductible of 750 EUR.",
     "errors": []
    },
    "single_edit_effects": [
     {
      "edit": {
       "evidence_id": "ev-pdf-estimate-date",
       "attribute": "estimate_date",
       "old": "2026-11-18",
       "new": "2026-11-25"
      },
      "fraud_score_before": 0.8,
      "fraud_score_after": 0.4,
      "route_after": "fraud_review",
      "changes_route": false
     },
     {
      "edit": {
       "evidence_id": "ev-form-amount",
       "attribute": "amount_eur",
       "old": 9800.0,
       "new": 1850
      },
      "fraud_score_before": 0.8,
      "fraud_score_after": 0.4,
      "route_after": "fraud_review",
      "changes_route": false
     }
    ],
    "sentence": "The decision would change from undetermined/fraud_review to covered/automatic if the estimate were dated 2026-11-25 instead of 2026-11-18 (ev-pdf-estimate-date) and the declared amount were 1850 EUR instead of 9800 EUR (ev-form-amount). Each change alone only lowers the fraud score (0.80 -> 0.40) and the route stays fraud_review."
   },
   "graph": {
    "nodes": [
     {
      "id": "decision",
      "kind": "decision",
      "label": "undetermined / fraud_review",
      "detail": "Fraud indicators need a human check (score 0.80, consistency inconsistent). Indicators are not proof of fraud. Declared amount 9800 EUR (ev-form-amount) differs by more than 15% from the estimate amount 1850 EUR (ev-pdf-estimate-amount). Estimate dated 2026-11-18 (ev-pdf-estimate-date) is before the incident date 2026-11-25 (ev-form-incident-date)."
     },
     {
      "id": "rule",
      "kind": "rule",
      "label": "Rule 4: contradictions or fraud indicators need a human (clause C-04); ambiguous evidences go to human review (C-03)",
      "detail": "contradictions or fraud indicators need a human (clause C-04); ambiguous evidences go to human review (C-03)"
     },
     {
      "id": "C-01",
      "kind": "clause",
      "label": "C-01",
      "detail": "Collision damage: Collision damage is covered when the incident occurs between the policy effective dates and the reported damage is consistent with the declared event.",
      "source_type": "contract",
      "confidence": 1.0
     },
     {
      "id": "src:C-01",
      "kind": "source",
      "source": {
       "found": true,
       "ref": "contracts/auto-policy-synthetic.md#C-01",
       "file": "auto-policy-synthetic.md",
       "line_no": 3,
       "text": "## Clause C-01 - Collision damage"
      },
      "label": "auto-policy-synthetic.md line 3",
      "detail": "## Clause C-01 - Collision damage"
     },
     {
      "id": "C-04",
      "kind": "clause",
      "label": "C-04",
      "detail": "Fraud review: Material contradictions between the declared date, the damage description, the repair estimate and available history require a fraud review. A fraud signal is not, by itself, proof of fraud.",
      "source_type": "contract",
      "confidence": 1.0
     },
     {
      "id": "src:C-04",
      "kind": "source",
      "source": {
       "found": true,
       "ref": "contracts/auto-policy-synthetic.md#C-04",
       "file": "auto-policy-synthetic.md",
       "line_no": 15,
       "text": "## Clause C-04 - Fraud review"
      },
      "label": "auto-policy-synthetic.md line 15",
      "detail": "## Clause C-04 - Fraud review"
     },
     {
      "id": "ev-form-amount",
      "kind": "evidence",
      "label": "ev-form-amount",
      "detail": "The declared estimated amount is 9800 EUR.",
      "source_type": "form",
      "confidence": 1.0
     },
     {
      "id": "src:ev-form-amount",
      "kind": "source",
      "source": {
       "found": true,
       "ref": "claims.json#/CLM-SYN-003/estimated_amount_eur",
       "file": "claims.json",
       "line_no": 22,
       "text": "\"estimated_amount_eur\": 9800,"
      },
      "label": "claims.json line 22",
      "detail": "\"estimated_amount_eur\": 9800,"
     },
     {
      "id": "ev-pdf-estimate-amount",
      "kind": "evidence",
      "label": "ev-pdf-estimate-amount",
      "detail": "The repair estimate states a total amount of 1850 EUR.",
      "source_type": "pdf",
      "confidence": 0.99
     },
     {
      "id": "src:ev-pdf-estimate-amount",
      "kind": "source",
      "source": {
       "found": true,
       "ref": "repair-estimate.txt#Montant total TTC",
       "file": "repair-estimate.txt",
       "line_no": 5,
       "text": "Montant total TTC: 1850 EUR"
      },
      "label": "repair-estimate.txt line 5",
      "detail": "Montant total TTC: 1850 EUR"
     },
     {
      "id": "ev-pdf-estimate-date",
      "kind": "evidence",
      "label": "ev-pdf-estimate-date",
      "detail": "The repair estimate is dated 2026-11-18.",
      "source_type": "pdf",
      "confidence": 0.99
     },
     {
      "id": "src:ev-pdf-estimate-date",
      "kind": "source",
      "source": {
       "found": true,
       "ref": "repair-estimate.txt#Date du devis",
       "file": "repair-estimate.txt",
       "line_no": 6,
       "text": "Date du devis: 2026-11-18"
      },
      "label": "repair-estimate.txt line 6",
      "detail": "Date du devis: 2026-11-18"
     },
     {
      "id": "ev-form-incident-date",
      "kind": "evidence",
      "label": "ev-form-incident-date",
      "detail": "The declared incident date is 2026-11-25.",
      "source_type": "form",
      "confidence": 1.0
     },
     {
      "id": "src:ev-form-incident-date",
      "kind": "source",
      "source": {
       "found": true,
       "ref": "claims.json#/CLM-SYN-003/incident/date",
       "file": "claims.json",
       "line_no": 21,
       "text": "\"incident\": { \"date\": \"2026-11-25\", \"type\": \"collision\", \"description\": \"Major damage reported after an alleged overnight incident.\" },"
      },
      "label": "claims.json line 21",
      "detail": "\"incident\": { \"date\": \"2026-11-25\", \"type\": \"collision\", \"description\": \"Major damage reported after an alleged overnight incident.\" },"
     }
    ],
    "edges": [
     {
      "from": "decision",
      "to": "rule"
     },
     {
      "from": "rule",
      "to": "C-01"
     },
     {
      "from": "C-01",
      "to": "src:C-01"
     },
     {
      "from": "rule",
      "to": "C-04"
     },
     {
      "from": "C-04",
      "to": "src:C-04"
     },
     {
      "from": "rule",
      "to": "ev-form-amount"
     },
     {
      "from": "ev-form-amount",
      "to": "src:ev-form-amount"
     },
     {
      "from": "rule",
      "to": "ev-pdf-estimate-amount"
     },
     {
      "from": "ev-pdf-estimate-amount",
      "to": "src:ev-pdf-estimate-amount"
     },
     {
      "from": "rule",
      "to": "ev-pdf-estimate-date"
     },
     {
      "from": "ev-pdf-estimate-date",
      "to": "src:ev-pdf-estimate-date"
     },
     {
      "from": "rule",
      "to": "ev-form-incident-date"
     },
     {
      "from": "ev-form-incident-date",
      "to": "src:ev-form-incident-date"
     }
    ],
    "chains": [
     {
      "citation": "C-01",
      "decision": "undetermined / fraud_review",
      "rule": "Rule 4: contradictions or fraud indicators need a human (clause C-04); ambiguous evidences go to human review (C-03)",
      "evidence": {
       "evidence_id": "ev-clause-c-01",
       "source_type": "contract",
       "source_ref": "contracts/auto-policy-synthetic.md#C-01",
       "claim": "Collision damage: Collision damage is covered when the incident occurs between the policy effective dates and the reported damage is consistent with the declared event.",
       "confidence": 1.0,
       "attributes": {
        "clause_id": "C-01",
        "selected_by": "rule:contract_load"
       }
      },
      "source": {
       "found": true,
       "ref": "contracts/auto-policy-synthetic.md#C-01",
       "file": "auto-policy-synthetic.md",
       "line_no": 3,
       "text": "## Clause C-01 - Collision damage"
      }
     },
     {
      "citation": "C-04",
      "decision": "undetermined / fraud_review",
      "rule": "Rule 4: contradictions or fraud indicators need a human (clause C-04); ambiguous evidences go to human review (C-03)",
      "evidence": {
       "evidence_id": "ev-clause-c-04",
       "source_type": "contract",
       "source_ref": "contracts/auto-policy-synthetic.md#C-04",
       "claim": "Fraud review: Material contradictions between the declared date, the damage description, the repair estimate and available history require a fraud review. A fraud signal is not, by itself, proof of fraud.",
       "confidence": 1.0,
       "attributes": {
        "clause_id": "C-04",
        "selected_by": "rule:contract_load"
       }
      },
      "source": {
       "found": true,
       "ref": "contracts/auto-policy-synthetic.md#C-04",
       "file": "auto-policy-synthetic.md",
       "line_no": 15,
       "text": "## Clause C-04 - Fraud review"
      }
     },
     {
      "citation": "ev-form-amount",
      "decision": "undetermined / fraud_review",
      "rule": "Rule 4: contradictions or fraud indicators need a human (clause C-04); ambiguous evidences go to human review (C-03)",
      "evidence": {
       "evidence_id": "ev-form-amount",
       "source_type": "form",
       "source_ref": "claims.json#/CLM-SYN-003/estimated_amount_eur",
       "claim": "The declared estimated amount is 9800 EUR.",
       "confidence": 1.0,
       "attributes": {
        "amount_eur": 9800.0
       }
      },
      "source": {
       "found": true,
       "ref": "claims.json#/CLM-SYN-003/estimated_amount_eur",
       "file": "claims.json",
       "line_no": 22,
       "text": "\"estimated_amount_eur\": 9800,"
      }
     },
     {
      "citation": "ev-pdf-estimate-amount",
      "decision": "undetermined / fraud_review",
      "rule": "Rule 4: contradictions or fraud indicators need a human (clause C-04); ambiguous evidences go to human review (C-03)",
      "evidence": {
       "evidence_id": "ev-pdf-estimate-amount",
       "source_type": "pdf",
       "source_ref": "repair-estimate.txt#Montant total TTC",
       "claim": "The repair estimate states a total amount of 1850 EUR.",
       "confidence": 0.99,
       "attributes": {
        "amount_eur": 1850
       }
      },
      "source": {
       "found": true,
       "ref": "repair-estimate.txt#Montant total TTC",
       "file": "repair-estimate.txt",
       "line_no": 5,
       "text": "Montant total TTC: 1850 EUR"
      }
     },
     {
      "citation": "ev-pdf-estimate-date",
      "decision": "undetermined / fraud_review",
      "rule": "Rule 4: contradictions or fraud indicators need a human (clause C-04); ambiguous evidences go to human review (C-03)",
      "evidence": {
       "evidence_id": "ev-pdf-estimate-date",
       "source_type": "pdf",
       "source_ref": "repair-estimate.txt#Date du devis",
       "claim": "The repair estimate is dated 2026-11-18.",
       "confidence": 0.99,
       "attributes": {
        "estimate_date": "2026-11-18"
       }
      },
      "source": {
       "found": true,
       "ref": "repair-estimate.txt#Date du devis",
       "file": "repair-estimate.txt",
       "line_no": 6,
       "text": "Date du devis: 2026-11-18"
      }
     },
     {
      "citation": "ev-form-incident-date",
      "decision": "undetermined / fraud_review",
      "rule": "Rule 4: contradictions or fraud indicators need a human (clause C-04); ambiguous evidences go to human review (C-03)",
      "evidence": {
       "evidence_id": "ev-form-incident-date",
       "source_type": "form",
       "source_ref": "claims.json#/CLM-SYN-003/incident/date",
       "claim": "The declared incident date is 2026-11-25.",
       "confidence": 1.0,
       "attributes": {
        "incident_date": "2026-11-25"
       }
      },
      "source": {
       "found": true,
       "ref": "claims.json#/CLM-SYN-003/incident/date",
       "file": "claims.json",
       "line_no": 21,
       "text": "\"incident\": { \"date\": \"2026-11-25\", \"type\": \"collision\", \"description\": \"Major damage reported after an alleged overnight incident.\" },"
      }
     }
    ]
   },
   "letter": "[Prototype, not a real insurance decision.]\n[DRAFT for human review, not sent to the customer]\n\nClaim CLM-SYN-003\n\nDear policyholder,\n\nWe could not reach a final decision on your claim with the documents received.\n\nReason: Some information in your file needs to be checked.\n\nContract clauses applied:\n- C-01: Collision damage: Collision damage is covered when the incident occurs between the policy effective dates and the reported damage is consistent with the declared event.\n- C-04 (internal review procedure)\n\nDocuments and facts this decision rests on:\n- ev-form-amount: The declared estimated amount is 9800 EUR.\n- ev-pdf-estimate-amount: The repair estimate states a total amount of 1850 EUR.\n- ev-pdf-estimate-date: The repair estimate is dated 2026-11-18.\n- ev-form-incident-date: The declared incident date is 2026-11-25.\n\nAdditional checks are needed on your file. A claims handler will contact you if more information is needed.\n\nKind regards,\nThe claims team\n\n[Prototype, not a real insurance decision.]\n"
  },
  {
   "claim_id": "CLM-SYN-004",
   "disclaimer": "Prototype, not a real insurance decision.",
   "decision": {
    "claim_id": "CLM-SYN-004",
    "decision": "not_covered",
    "route": "automatic",
    "fraud_score": 0.8,
    "fraud_label": "high",
    "fraud_signals": [
     "Indicator: declared amount 3100 EUR (ev-form-amount) and estimate amount 1850 EUR (ev-pdf-estimate-amount) differ by more than 15%.",
     "Indicator: estimate dated 2026-11-18 (ev-pdf-estimate-date) is before the incident date 2026-11-28 (ev-form-incident-date)."
    ],
    "eligible_amount_eur": null,
    "citations": [
     "C-02",
     "ev-form-incident-type",
     "ev-policy-coverage"
    ],
    "confidence": 1.0,
    "needs_human_review": false,
    "explanation": "Incident type 'mechanical_failure' is not covered: the policy covers third_party_liability.",
    "errors": []
   },
   "rule": {
    "id": 2,
    "name": "incident type not covered by the policy (clause C-02)"
   },
   "evidence_store": {
    "claim_id": "CLM-SYN-004",
    "domain": "auto",
    "evidences": [
     {
      "evidence_id": "ev-form-incident-date",
      "source_type": "form",
      "source_ref": "claims.json#/CLM-SYN-004/incident/date",
      "claim": "The declared incident date is 2026-11-28.",
      "confidence": 1.0,
      "attributes": {
       "incident_date": "2026-11-28"
      }
     },
     {
      "evidence_id": "ev-form-incident-type",
      "source_type": "form",
      "source_ref": "claims.json#/CLM-SYN-004/incident/type",
      "claim": "The declared incident type is 'mechanical_failure'.",
      "confidence": 1.0,
      "attributes": {
       "incident_type": "mechanical_failure"
      }
     },
     {
      "evidence_id": "ev-form-amount",
      "source_type": "form",
      "source_ref": "claims.json#/CLM-SYN-004/estimated_amount_eur",
      "claim": "The declared estimated amount is 3100 EUR.",
      "confidence": 1.0,
      "attributes": {
       "amount_eur": 3100.0
      }
     },
     {
      "evidence_id": "ev-form-description",
      "source_type": "form",
      "source_ref": "claims.json#/CLM-SYN-004/incident/description",
      "claim": "The claimant describes the incident as: \"Engine failure without a collision.\"",
      "confidence": 1.0,
      "attributes": {
       "description": "Engine failure without a collision."
      }
     },
     {
      "evidence_id": "ev-policy-period",
      "source_type": "contract",
      "source_ref": "policies.json#/POL-SYN-AUTO-004/effective_from..effective_to",
      "claim": "Policy POL-SYN-AUTO-004 is effective from 2026-01-01 to 2026-12-31.",
      "confidence": 1.0,
      "attributes": {
       "policy_id": "POL-SYN-AUTO-004",
       "effective_from": "2026-01-01",
       "effective_to": "2026-12-31"
      }
     },
     {
      "evidence_id": "ev-policy-coverage",
      "source_type": "contract",
      "source_ref": "policies.json#/POL-SYN-AUTO-004/coverage",
      "claim": "Policy POL-SYN-AUTO-004 covers: third_party_liability.",
      "confidence": 1.0,
      "attributes": {
       "coverage": [
        "third_party_liability"
       ]
      }
     },
     {
      "evidence_id": "ev-policy-deductible",
      "source_type": "contract",
      "source_ref": "policies.json#/POL-SYN-AUTO-004/deductible_eur",
      "claim": "Policy POL-SYN-AUTO-004 has a deductible of 0 EUR.",
      "confidence": 1.0,
      "attributes": {
       "deductible_eur": 0.0
      }
     },
     {
      "evidence_id": "ev-pdf-estimate-amount",
      "source_type": "pdf",
      "source_ref": "repair-estimate.txt#Montant total TTC",
      "claim": "The repair estimate states a total amount of 1850 EUR.",
      "confidence": 0.99,
      "attributes": {
       "amount_eur": 1850
      }
     },
     {
      "evidence_id": "ev-pdf-estimate-date",
      "source_type": "pdf",
      "source_ref": "repair-estimate.txt#Date du devis",
      "claim": "The repair estimate is dated 2026-11-18.",
      "confidence": 0.99,
      "attributes": {
       "estimate_date": "2026-11-18"
      }
     },
     {
      "evidence_id": "ev-pdf-estimate-zone",
      "source_type": "pdf",
      "source_ref": "repair-estimate.txt#Zone",
      "claim": "The repair estimate covers: aile avant gauche et portiere avant gauche.",
      "confidence": 0.99,
      "attributes": {
       "zone": "aile avant gauche et portiere avant gauche"
      }
     },
     {
      "evidence_id": "ev-clause-c-01",
      "source_type": "contract",
      "source_ref": "contracts/auto-policy-synthetic.md#C-01",
      "claim": "Collision damage: Collision damage is covered when the incident occurs between the policy effective dates and the reported damage is consistent with the declared event.",
      "confidence": 1.0,
      "attributes": {
       "clause_id": "C-01",
       "selected_by": "rule:contract_load"
      }
     },
     {
      "evidence_id": "ev-clause-c-02",
      "source_type": "contract",
      "source_ref": "contracts/auto-policy-synthetic.md#C-02",
      "claim": "Mechanical failure: Mechanical failure without an insured collision is excluded from `collision_damage` coverage.",
      "confidence": 1.0,
      "attributes": {
       "clause_id": "C-02",
       "selected_by": "rule:contract_load"
      }
     },
     {
      "evidence_id": "ev-clause-c-03",
      "source_type": "contract",
      "source_ref": "contracts/auto-policy-synthetic.md#C-03",
      "claim": "Evidence requirement: The claimant must provide a description of the incident and reasonable evidence of the damage. Missing evidence does not prove fraud; it requires human review.",
      "confidence": 1.0,
      "attributes": {
       "clause_id": "C-03",
       "selected_by": "rule:contract_load"
      }
     },
     {
      "evidence_id": "ev-clause-c-04",
      "source_type": "contract",
      "source_ref": "contracts/auto-policy-synthetic.md#C-04",
      "claim": "Fraud review: Material contradictions between the declared date, the damage description, the repair estimate and available history require a fraud review. A fraud signal is not, by itself, proof of fraud.",
      "confidence": 1.0,
      "attributes": {
       "clause_id": "C-04",
       "selected_by": "rule:contract_load"
      }
     },
     {
      "evidence_id": "ev-clause-c-05",
      "source_type": "contract",
      "source_ref": "contracts/auto-policy-synthetic.md#C-05",
      "claim": "Deductible: When a covered claim is accepted, the deductible stated in the policy is subtracted from the eligible repair amount.",
      "confidence": 1.0,
      "attributes": {
       "clause_id": "C-05",
       "selected_by": "rule:contract_load"
      }
     }
    ],
    "fraud": {
     "score": 0.8,
     "signals": [
      "Indicator: declared amount 3100 EUR (ev-form-amount) and estimate amount 1850 EUR (ev-pdf-estimate-amount) differ by more than 15%.",
      "Indicator: estimate dated 2026-11-18 (ev-pdf-estimate-date) is before the incident date 2026-11-28 (ev-form-incident-date)."
     ]
    },
    "consistency": {
     "status": "inconsistent",
     "issues": [
      "Declared amount 3100 EUR (ev-form-amount) differs by more than 15% from the estimate amount 1850 EUR (ev-pdf-estimate-amount).",
      "Estimate dated 2026-11-18 (ev-pdf-estimate-date) is before the incident date 2026-11-28 (ev-form-incident-date)."
     ]
    }
   },
   "timings_ms": {
    "validation": 0.284,
    "form": 0.122,
    "estimate": 0.224,
    "rag": 0.076,
    "consistency": 0.08,
    "fraud": 0.071,
    "store": 0.122,
    "arbiter": 0.134,
    "citation_check": 0.11,
    "rag_check": 0.895,
    "total": 2.481
   },
   "trace": [
    {
     "step": "validation",
     "status": "ok",
     "duration_ms": 0.284,
     "output_ids": [],
     "summary": "0 problem(s)",
     "error": null
    },
    {
     "step": "form",
     "status": "ok",
     "duration_ms": 0.122,
     "output_ids": [
      "ev-form-incident-date",
      "ev-form-incident-type",
      "ev-form-amount",
      "ev-form-description",
      "ev-policy-period",
      "ev-policy-coverage",
      "ev-policy-deductible"
     ],
     "summary": "0 error(s)",
     "error": null
    },
    {
     "step": "estimate",
     "status": "ok",
     "duration_ms": 0.224,
     "output_ids": [
      "ev-pdf-estimate-amount",
      "ev-pdf-estimate-date",
      "ev-pdf-estimate-zone"
     ],
     "summary": "0 error(s)",
     "error": null
    },
    {
     "step": "rag",
     "status": "ok",
     "duration_ms": 0.076,
     "output_ids": [],
     "summary": "5 clauses loaded",
     "error": null
    },
    {
     "step": "consistency",
     "status": "ok",
     "duration_ms": 0.08,
     "output_ids": [],
     "summary": "inconsistent, 2 issue(s)",
     "error": null
    },
    {
     "step": "fraud",
     "status": "ok",
     "duration_ms": 0.071,
     "output_ids": [],
     "summary": "score 0.8, 2 indicator(s)",
     "error": null
    },
    {
     "step": "store",
     "status": "ok",
     "duration_ms": 0.122,
     "output_ids": [],
     "summary": "15 evidences",
     "error": null
    },
    {
     "step": "arbiter",
     "status": "ok",
     "duration_ms": 0.134,
     "output_ids": [
      "C-02",
      "ev-form-incident-type",
      "ev-policy-coverage"
     ],
     "summary": "not_covered/automatic by rule 2",
     "error": null
    },
    {
     "step": "citation_check",
     "status": "ok",
     "duration_ms": 0.11,
     "output_ids": [],
     "summary": "ok",
     "error": null
    },
    {
     "step": "rag_check",
     "status": "ok",
     "duration_ms": 0.895,
     "output_ids": [],
     "summary": "v1 agrees: True; v2 agrees: True",
     "error": null
    }
   ],
   "rag": {
    "query": "mechanical_failure Engine failure without a collision.",
    "bm25_top3": [
     "C-02",
     "C-01",
     "C-04"
    ],
    "rule_clauses": [
     "C-02"
    ],
    "recall": 1.0,
    "agrees": true,
    "v2": {
     "query": "mechanical failure Declared amount 3100 EUR () differs by more than 15% from the estimate amount 1850 EUR (). Estimate dated 2026-11-18 () is before the incident date 2026-11-28 ().",
     "bm25_top3": [
      "C-04",
      "C-02",
      "C-05"
     ],
     "rule_clauses": [
      "C-02"
     ],
     "recall": 1.0,
     "agrees": true
    }
   },
   "rag_agrees_with_rules": true,
   "rag_v2_agrees_with_rules": true,
   "result_file": "results/CLM-SYN-004.json",
   "counterfactual": {
    "changed": false,
    "edits": [],
    "new_decision": null,
    "single_edit_effects": [
     {
      "edit": {
       "evidence_id": "ev-pdf-estimate-date",
       "attribute": "estimate_date",
       "old": "2026-11-18",
       "new": "2026-11-28"
      },
      "fraud_score_before": 0.8,
      "fraud_score_after": 0.4,
      "route_after": "automatic",
      "changes_route": false
     },
     {
      "edit": {
       "evidence_id": "ev-form-amount",
       "attribute": "amount_eur",
       "old": 3100.0,
       "new": 1850
      },
      "fraud_score_before": 0.8,
      "fraud_score_after": 0.4,
      "route_after": "automatic",
      "changes_route": false
     }
    ],
    "sentence": "No small change of the evidences would change the decision (not_covered, automatic). The refusal rests on the contract (cited: C-02, ev-form-incident-type, ev-policy-coverage), not on a contradiction."
   },
   "graph": {
    "nodes": [
     {
      "id": "decision",
      "kind": "decision",
      "label": "not_covered / automatic",
      "detail": "Incident type 'mechanical_failure' is not covered: the policy covers third_party_liability."
     },
     {
      "id": "rule",
      "kind": "rule",
      "label": "Rule 2: incident type not covered by the policy (clause C-02)",
      "detail": "incident type not covered by the policy (clause C-02)"
     },
     {
      "id": "C-02",
      "kind": "clause",
      "label": "C-02",
      "detail": "Mechanical failure: Mechanical failure without an insured collision is excluded from `collision_damage` coverage.",
      "source_type": "contract",
      "confidence": 1.0
     },
     {
      "id": "src:C-02",
      "kind": "source",
      "source": {
       "found": true,
       "ref": "contracts/auto-policy-synthetic.md#C-02",
       "file": "auto-policy-synthetic.md",
       "line_no": 7,
       "text": "## Clause C-02 - Mechanical failure"
      },
      "label": "auto-policy-synthetic.md line 7",
      "detail": "## Clause C-02 - Mechanical failure"
     },
     {
      "id": "ev-form-incident-type",
      "kind": "evidence",
      "label": "ev-form-incident-type",
      "detail": "The declared incident type is 'mechanical_failure'.",
      "source_type": "form",
      "confidence": 1.0
     },
     {
      "id": "src:ev-form-incident-type",
      "kind": "source",
      "source": {
       "found": true,
       "ref": "claims.json#/CLM-SYN-004/incident/type",
       "file": "claims.json",
       "line_no": 29,
       "text": "\"incident\": { \"date\": \"2026-11-28\", \"type\": \"mechanical_failure\", \"description\": \"Engine failure without a collision.\" },"
      },
      "label": "claims.json line 29",
      "detail": "\"incident\": { \"date\": \"2026-11-28\", \"type\": \"mechanical_failure\", \"description\": \"Engine failure without a collision.\" },"
     },
     {
      "id": "ev-policy-coverage",
      "kind": "evidence",
      "label": "ev-policy-coverage",
      "detail": "Policy POL-SYN-AUTO-004 covers: third_party_liability.",
      "source_type": "contract",
      "confidence": 1.0
     },
     {
      "id": "src:ev-policy-coverage",
      "kind": "source",
      "source": {
       "found": true,
       "ref": "policies.json#/POL-SYN-AUTO-004/coverage",
       "file": "policies.json",
       "line_no": 31,
       "text": "\"coverage\": [\"third_party_liability\"],"
      },
      "label": "policies.json line 31",
      "detail": "\"coverage\": [\"third_party_liability\"],"
     }
    ],
    "edges": [
     {
      "from": "decision",
      "to": "rule"
     },
     {
      "from": "rule",
      "to": "C-02"
     },
     {
      "from": "C-02",
      "to": "src:C-02"
     },
     {
      "from": "rule",
      "to": "ev-form-incident-type"
     },
     {
      "from": "ev-form-incident-type",
      "to": "src:ev-form-incident-type"
     },
     {
      "from": "rule",
      "to": "ev-policy-coverage"
     },
     {
      "from": "ev-policy-coverage",
      "to": "src:ev-policy-coverage"
     }
    ],
    "chains": [
     {
      "citation": "C-02",
      "decision": "not_covered / automatic",
      "rule": "Rule 2: incident type not covered by the policy (clause C-02)",
      "evidence": {
       "evidence_id": "ev-clause-c-02",
       "source_type": "contract",
       "source_ref": "contracts/auto-policy-synthetic.md#C-02",
       "claim": "Mechanical failure: Mechanical failure without an insured collision is excluded from `collision_damage` coverage.",
       "confidence": 1.0,
       "attributes": {
        "clause_id": "C-02",
        "selected_by": "rule:contract_load"
       }
      },
      "source": {
       "found": true,
       "ref": "contracts/auto-policy-synthetic.md#C-02",
       "file": "auto-policy-synthetic.md",
       "line_no": 7,
       "text": "## Clause C-02 - Mechanical failure"
      }
     },
     {
      "citation": "ev-form-incident-type",
      "decision": "not_covered / automatic",
      "rule": "Rule 2: incident type not covered by the policy (clause C-02)",
      "evidence": {
       "evidence_id": "ev-form-incident-type",
       "source_type": "form",
       "source_ref": "claims.json#/CLM-SYN-004/incident/type",
       "claim": "The declared incident type is 'mechanical_failure'.",
       "confidence": 1.0,
       "attributes": {
        "incident_type": "mechanical_failure"
       }
      },
      "source": {
       "found": true,
       "ref": "claims.json#/CLM-SYN-004/incident/type",
       "file": "claims.json",
       "line_no": 29,
       "text": "\"incident\": { \"date\": \"2026-11-28\", \"type\": \"mechanical_failure\", \"description\": \"Engine failure without a collision.\" },"
      }
     },
     {
      "citation": "ev-policy-coverage",
      "decision": "not_covered / automatic",
      "rule": "Rule 2: incident type not covered by the policy (clause C-02)",
      "evidence": {
       "evidence_id": "ev-policy-coverage",
       "source_type": "contract",
       "source_ref": "policies.json#/POL-SYN-AUTO-004/coverage",
       "claim": "Policy POL-SYN-AUTO-004 covers: third_party_liability.",
       "confidence": 1.0,
       "attributes": {
        "coverage": [
         "third_party_liability"
        ]
       }
      },
      "source": {
       "found": true,
       "ref": "policies.json#/POL-SYN-AUTO-004/coverage",
       "file": "policies.json",
       "line_no": 31,
       "text": "\"coverage\": [\"third_party_liability\"],"
      }
     }
    ]
   },
   "letter": "[Prototype, not a real insurance decision.]\n[DRAFT for human review, not sent to the customer]\n\nClaim CLM-SYN-004\n\nDear policyholder,\n\nBased on the documents received, your claim does not appear to be covered by your policy.\n\nReason: Incident type 'mechanical_failure' is not covered: the policy covers third_party_liability.\n\nContract clauses applied:\n- C-02: Mechanical failure: Mechanical failure without an insured collision is excluded from `collision_damage` coverage.\n\nDocuments and facts this decision rests on:\n- ev-form-incident-type: The declared incident type is 'mechanical_failure'.\n- ev-policy-coverage: Policy POL-SYN-AUTO-004 covers: third_party_liability.\n\nNo further action is needed from you at this stage.\n\nKind regards,\nThe claims team\n\n[Prototype, not a real insurance decision.]\n"
  },
  {
   "claim_id": "CLM-DEMO-001",
   "disclaimer": "Prototype, not a real insurance decision.",
   "decision": {
    "claim_id": "CLM-DEMO-001",
    "decision": "undetermined",
    "route": "human_review",
    "fraud_score": 0.0,
    "fraud_label": "unknown",
    "fraud_signals": [],
    "eligible_amount_eur": null,
    "citations": [
     "C-03",
     "ev-validation-unknown-policy"
    ],
    "confidence": 1.0,
    "needs_human_review": true,
    "explanation": "Required evidence is missing or unusable (policy 'POL-SYN-001' not found; invalid_input in validation; extraction_failed in form; missing ev-form-incident-type; missing ev-policy-period; missing ev-policy-coverage; missing ev-policy-deductible). Missing evidence does not prove fraud; a human must review the claim.",
    "errors": [
     {
      "state": "invalid_input",
      "step": "validation",
      "detail": "policy 'POL-SYN-001' not found"
     },
     {
      "state": "extraction_failed",
      "step": "form",
      "detail": "incident type missing from the claim form"
     }
    ]
   },
   "rule": {
    "id": 1,
    "name": "required evidence is missing or unusable (clause C-03)"
   },
   "evidence_store": {
    "claim_id": "CLM-DEMO-001",
    "domain": "auto",
    "evidences": [
     {
      "evidence_id": "ev-validation-unknown-policy",
      "source_type": "form",
      "source_ref": "CLM-DEMO-001#/policy_id",
      "claim": "Validation problem (invalid_input): policy 'POL-SYN-001' not found",
      "confidence": 1.0,
      "attributes": {
       "state": "invalid_input",
       "detail": "policy 'POL-SYN-001' not found"
      }
     },
     {
      "evidence_id": "ev-form-incident-date",
      "source_type": "form",
      "source_ref": "claims.json#/CLM-DEMO-001/incident/date",
      "claim": "The declared incident date is 2026-11-17.",
      "confidence": 1.0,
      "attributes": {
       "incident_date": "2026-11-17"
      }
     },
     {
      "evidence_id": "ev-form-amount",
      "source_type": "form",
      "source_ref": "claims.json#/CLM-DEMO-001/estimated_amount_eur",
      "claim": "The declared estimated amount is 1850 EUR.",
      "confidence": 1.0,
      "attributes": {
       "amount_eur": 1850.0
      }
     },
     {
      "evidence_id": "ev-form-description",
      "source_type": "form",
      "source_ref": "claims.json#/CLM-DEMO-001/incident/description",
      "claim": "The claimant describes the incident as: \"Choc lateral gauche lors d'une manoeuvre de stationnement.\"",
      "confidence": 1.0,
      "attributes": {
       "description": "Choc lateral gauche lors d'une manoeuvre de stationnement."
      }
     },
     {
      "evidence_id": "ev-pdf-estimate-amount",
      "source_type": "pdf",
      "source_ref": "repair-estimate.txt#Montant total TTC",
      "claim": "The repair estimate states a total amount of 1850 EUR.",
      "confidence": 0.99,
      "attributes": {
       "amount_eur": 1850
      }
     },
     {
      "evidence_id": "ev-pdf-estimate-date",
      "source_type": "pdf",
      "source_ref": "repair-estimate.txt#Date du devis",
      "claim": "The repair estimate is dated 2026-11-18.",
      "confidence": 0.99,
      "attributes": {
       "estimate_date": "2026-11-18"
      }
     },
     {
      "evidence_id": "ev-pdf-estimate-zone",
      "source_type": "pdf",
      "source_ref": "repair-estimate.txt#Zone",
      "claim": "The repair estimate covers: aile avant gauche et portiere avant gauche.",
      "confidence": 0.99,
      "attributes": {
       "zone": "aile avant gauche et portiere avant gauche"
      }
     },
     {
      "evidence_id": "ev-photo-left-side",
      "source_type": "image",
      "source_ref": "damage-left-side.svg#damage",
      "claim": "The photo damage-left-side.svg shows moderate damage (front/left/side).",
      "confidence": 0.9,
      "attributes": {
       "damaged": true,
       "severity": "moderate",
       "sides": [
        "front",
        "left",
        "side"
       ],
       "damage_ratio": 0.07
      }
     },
     {
      "evidence_id": "ev-photo-front-bumper",
      "source_type": "image",
      "source_ref": "damage-front-bumper.svg#title",
      "claim": "The photo damage-front-bumper.svg shows no notable damage (front).",
      "confidence": 0.86,
      "attributes": {
       "damaged": false,
       "severity": "none",
       "sides": [
        "front"
       ],
       "damage_ratio": 0.0
      }
     },
     {
      "evidence_id": "ev-photo-rear-view",
      "source_type": "image",
      "source_ref": "damage-rear-view.svg#title",
      "claim": "The photo damage-rear-view.svg shows no notable damage (rear).",
      "confidence": 0.86,
      "attributes": {
       "damaged": false,
       "severity": "none",
       "sides": [
        "rear"
       ],
       "damage_ratio": 0.0
      }
     },
     {
      "evidence_id": "ev-clause-c-01",
      "source_type": "contract",
      "source_ref": "contracts/auto-policy-synthetic.md#C-01",
      "claim": "Collision damage: Collision damage is covered when the incident occurs between the policy effective dates and the reported damage is consistent with the declared event.",
      "confidence": 1.0,
      "attributes": {
       "clause_id": "C-01",
       "selected_by": "rule:contract_load"
      }
     },
     {
      "evidence_id": "ev-clause-c-02",
      "source_type": "contract",
      "source_ref": "contracts/auto-policy-synthetic.md#C-02",
      "claim": "Mechanical failure: Mechanical failure without an insured collision is excluded from `collision_damage` coverage.",
      "confidence": 1.0,
      "attributes": {
       "clause_id": "C-02",
       "selected_by": "rule:contract_load"
      }
     },
     {
      "evidence_id": "ev-clause-c-03",
      "source_type": "contract",
      "source_ref": "contracts/auto-policy-synthetic.md#C-03",
      "claim": "Evidence requirement: The claimant must provide a description of the incident and reasonable evidence of the damage. Missing evidence does not prove fraud; it requires human review.",
      "confidence": 1.0,
      "attributes": {
       "clause_id": "C-03",
       "selected_by": "rule:contract_load"
      }
     },
     {
      "evidence_id": "ev-clause-c-04",
      "source_type": "contract",
      "source_ref": "contracts/auto-policy-synthetic.md#C-04",
      "claim": "Fraud review: Material contradictions between the declared date, the damage description, the repair estimate and available history require a fraud review. A fraud signal is not, by itself, proof of fraud.",
      "confidence": 1.0,
      "attributes": {
       "clause_id": "C-04",
       "selected_by": "rule:contract_load"
      }
     },
     {
      "evidence_id": "ev-clause-c-05",
      "source_type": "contract",
      "source_ref": "contracts/auto-policy-synthetic.md#C-05",
      "claim": "Deductible: When a covered claim is accepted, the deductible stated in the policy is subtracted from the eligible repair amount.",
      "confidence": 1.0,
      "attributes": {
       "clause_id": "C-05",
       "selected_by": "rule:contract_load"
      }
     }
    ],
    "fraud": {
     "score": 0.0,
     "signals": []
    },
    "consistency": {
     "status": "consistent",
     "issues": []
    }
   },
   "timings_ms": {
    "validation": 1.862,
    "form": 0.129,
    "estimate": 0.593,
    "vision": 1.497,
    "rag": 0.124,
    "consistency": 0.15,
    "fraud": 0.147,
    "store": 0.104,
    "arbiter": 0.149,
    "citation_check": 0.098,
    "rag_check": 0.423,
    "total": 5.711
   },
   "trace": [
    {
     "step": "validation",
     "status": "ok",
     "duration_ms": 1.862,
     "output_ids": [
      "ev-validation-unknown-policy"
     ],
     "summary": "1 problem(s)",
     "error": null
    },
    {
     "step": "form",
     "status": "ok",
     "duration_ms": 0.129,
     "output_ids": [
      "ev-form-incident-date",
      "ev-form-amount",
      "ev-form-description"
     ],
     "summary": "1 error(s)",
     "error": null
    },
    {
     "step": "estimate",
     "status": "ok",
     "duration_ms": 0.593,
     "output_ids": [
      "ev-pdf-estimate-amount",
      "ev-pdf-estimate-date",
      "ev-pdf-estimate-zone"
     ],
     "summary": "0 error(s)",
     "error": null
    },
    {
     "step": "vision",
     "status": "ok",
     "duration_ms": 1.128,
     "output_ids": [
      "ev-photo-left-side"
     ],
     "summary": "0 error(s)",
     "error": null
    },
    {
     "step": "vision",
     "status": "ok",
     "duration_ms": 1.349,
     "output_ids": [
      "ev-photo-front-bumper"
     ],
     "summary": "0 error(s)",
     "error": null
    },
    {
     "step": "vision",
     "status": "ok",
     "duration_ms": 1.497,
     "output_ids": [
      "ev-photo-rear-view"
     ],
     "summary": "0 error(s)",
     "error": null
    },
    {
     "step": "rag",
     "status": "ok",
     "duration_ms": 0.124,
     "output_ids": [],
     "summary": "5 clauses loaded",
     "error": null
    },
    {
     "step": "consistency",
     "status": "ok",
     "duration_ms": 0.15,
     "output_ids": [],
     "summary": "consistent, 0 issue(s)",
     "error": null
    },
    {
     "step": "fraud",
     "status": "ok",
     "duration_ms": 0.147,
     "output_ids": [],
     "summary": "score 0, 0 indicator(s)",
     "error": null
    },
    {
     "step": "store",
     "status": "ok",
     "duration_ms": 0.104,
     "output_ids": [],
     "summary": "15 evidences",
     "error": null
    },
    {
     "step": "arbiter",
     "status": "ok",
     "duration_ms": 0.149,
     "output_ids": [
      "C-03",
      "ev-validation-unknown-policy"
     ],
     "summary": "undetermined/human_review by rule 1",
     "error": null
    },
    {
     "step": "citation_check",
     "status": "ok",
     "duration_ms": 0.098,
     "output_ids": [],
     "summary": "ok",
     "error": null
    },
    {
     "step": "rag_check",
     "status": "ok",
     "duration_ms": 0.423,
     "output_ids": [],
     "summary": "v1 agrees: False; v2 agrees: True",
     "error": null
    }
   ],
   "rag": {
    "query": "Choc lateral gauche lors d'une manoeuvre de stationnement.",
    "bm25_top3": [],
    "rule_clauses": [
     "C-03"
    ],
    "recall": 0.0,
    "agrees": false,
    "v2": {
     "query": "invalid input policy 'POL-SYN-001' not found",
     "bm25_top3": [
      "C-05",
      "C-01",
      "C-03"
     ],
     "rule_clauses": [
      "C-03"
     ],
     "recall": 1.0,
     "agrees": true
    }
   },
   "rag_agrees_with_rules": false,
   "rag_v2_agrees_with_rules": true,
   "result_file": null,
   "counterfactual": {
    "changed": false,
    "edits": [],
    "new_decision": null,
    "single_edit_effects": [],
    "sentence": "No small change of the evidences would change the decision (undetermined, human_review). Fix the file first: policy 'POL-SYN-001' not found (ev-validation-unknown-policy)."
   },
   "graph": {
    "nodes": [
     {
      "id": "decision",
      "kind": "decision",
      "label": "undetermined / human_review",
      "detail": "Required evidence is missing or unusable (policy 'POL-SYN-001' not found; invalid_input in validation; extraction_failed in form; missing ev-form-incident-type; missing ev-policy-period; missing ev-policy-coverage; missing ev-policy-deductible). Missing evidence does not prove fraud; a human must review the claim."
     },
     {
      "id": "rule",
      "kind": "rule",
      "label": "Rule 1: required evidence is missing or unusable (clause C-03)",
      "detail": "required evidence is missing or unusable (clause C-03)"
     },
     {
      "id": "C-03",
      "kind": "clause",
      "label": "C-03",
      "detail": "Evidence requirement: The claimant must provide a description of the incident and reasonable evidence of the damage. Missing evidence does not prove fraud; it requires human review.",
      "source_type": "contract",
      "confidence": 1.0
     },
     {
      "id": "src:C-03",
      "kind": "source",
      "source": {
       "found": true,
       "ref": "contracts/auto-policy-synthetic.md#C-03",
       "file": "auto-policy-synthetic.md",
       "line_no": 11,
       "text": "## Clause C-03 - Evidence requirement"
      },
      "label": "auto-policy-synthetic.md line 11",
      "detail": "## Clause C-03 - Evidence requirement"
     },
     {
      "id": "ev-validation-unknown-policy",
      "kind": "evidence",
      "label": "ev-validation-unknown-policy",
      "detail": "Validation problem (invalid_input): policy 'POL-SYN-001' not found",
      "source_type": "form",
      "confidence": 1.0
     },
     {
      "id": "src:ev-validation-unknown-policy",
      "kind": "source",
      "source": {
       "found": false,
       "file": null,
       "line_no": null,
       "text": null,
       "ref": "CLM-DEMO-001#/policy_id"
      },
      "label": "CLM-DEMO-001#/policy_id",
      "detail": ""
     }
    ],
    "edges": [
     {
      "from": "decision",
      "to": "rule"
     },
     {
      "from": "rule",
      "to": "C-03"
     },
     {
      "from": "C-03",
      "to": "src:C-03"
     },
     {
      "from": "rule",
      "to": "ev-validation-unknown-policy"
     },
     {
      "from": "ev-validation-unknown-policy",
      "to": "src:ev-validation-unknown-policy"
     }
    ],
    "chains": [
     {
      "citation": "C-03",
      "decision": "undetermined / human_review",
      "rule": "Rule 1: required evidence is missing or unusable (clause C-03)",
      "evidence": {
       "evidence_id": "ev-clause-c-03",
       "source_type": "contract",
       "source_ref": "contracts/auto-policy-synthetic.md#C-03",
       "claim": "Evidence requirement: The claimant must provide a description of the incident and reasonable evidence of the damage. Missing evidence does not prove fraud; it requires human review.",
       "confidence": 1.0,
       "attributes": {
        "clause_id": "C-03",
        "selected_by": "rule:contract_load"
       }
      },
      "source": {
       "found": true,
       "ref": "contracts/auto-policy-synthetic.md#C-03",
       "file": "auto-policy-synthetic.md",
       "line_no": 11,
       "text": "## Clause C-03 - Evidence requirement"
      }
     },
     {
      "citation": "ev-validation-unknown-policy",
      "decision": "undetermined / human_review",
      "rule": "Rule 1: required evidence is missing or unusable (clause C-03)",
      "evidence": {
       "evidence_id": "ev-validation-unknown-policy",
       "source_type": "form",
       "source_ref": "CLM-DEMO-001#/policy_id",
       "claim": "Validation problem (invalid_input): policy 'POL-SYN-001' not found",
       "confidence": 1.0,
       "attributes": {
        "state": "invalid_input",
        "detail": "policy 'POL-SYN-001' not found"
       }
      },
      "source": {
       "found": false,
       "file": null,
       "line_no": null,
       "text": null,
       "ref": "CLM-DEMO-001#/policy_id"
      }
     }
    ]
   },
   "letter": "[Prototype, not a real insurance decision.]\n[DRAFT for human review, not sent to the customer]\n\nClaim CLM-DEMO-001\n\nDear policyholder,\n\nWe could not reach a final decision on your claim with the documents received.\n\nReason: Some information in your file needs to be checked.\n\nContract clauses applied:\n- C-03 (internal review procedure)\n\nDocuments and facts this decision rests on:\n- ev-validation-unknown-policy: Validation problem (invalid_input): policy 'POL-SYN-001' not found\n\nA claims handler will review your file and contact you if more information is needed.\n\nKind regards,\nThe claims team\n\n[Prototype, not a real insurance decision.]\n"
  }
 ],
 "metrics": {
  "generated_at": "2026-12-09T20:02:44",
  "groups_run": [
   "dev"
  ],
  "protocol": {
   "definition": "docs/decisions.md, Evaluation protocol",
   "group_sources": {
    "dev": [
     "data/synthetic-dataset"
    ]
   },
   "labels": "claims-handler ground truth (D31); `notes` marks expected disagreements",
   "fraud_positive": "label high; predicted = score >= threshold whatever the route (D12)",
   "thresholds": [
    0.3,
    0.5,
    0.7
   ],
   "official_threshold": 0.5,
   "asr_engine": "transcript",
   "git_commit": "72850196d40b5f4498348e513ddca1d184fe371f"
  },
  "hardware": {
   "os": "Windows-10-10.0.19045-SP0",
   "machine": "AMD64",
   "processor": "Intel64 Family 6 Model 165 Stepping 2, GenuineIntel",
   "logical_cpus": 12,
   "ram_gb": 15.9,
   "python": "3.11.9",
   "gpu": "none used"
  },
  "cost": {
   "api_calls_per_claim": 0,
   "api_cost_eur_per_claim": 0,
   "compute": "local CPU only, no GPU, no paid service",
   "mean_cpu_seconds_per_claim": {
    "dev": 0.0078
   }
  },
  "groups": {
   "dev": {
    "n": 4,
    "decision_accuracy": 1.0,
    "route_accuracy": 1.0,
    "decision_and_route_accuracy": 1.0,
    "decision_confusion": {
     "labels": [
      "covered",
      "not_covered",
      "undetermined"
     ],
     "rows_expected_columns_predicted": [
      [
       1,
       0,
       0
      ],
      [
       0,
       1,
       0
      ],
      [
       0,
       0,
       2
      ]
     ]
    },
    "route_confusion": {
     "labels": [
      "automatic",
      "human_review",
      "fraud_review"
     ],
     "rows_expected_columns_predicted": [
      [
       2,
       0,
       0
      ],
      [
       0,
       1,
       0
      ],
      [
       0,
       0,
       1
      ]
     ]
    },
    "route_counts": {
     "automatic": 2,
     "human_review": 1,
     "fraud_review": 1
    },
    "human_review_rate": 0.5,
    "expected_human_review_rate": 0.5,
    "uncited_decision_rate": 0.0,
    "invalid_citation_rate": 0.0,
    "required_citation_recall": 1.0,
    "clause_retrieval": {
     "bm25_recall_mean": 0.5,
     "n_measurable": 4,
     "v1_agrees_rate": 0.25,
     "v2_agrees_rate": 0.75
    },
    "fraud": {
     "official_threshold": 0.5,
     "thresholds": {
      "0.3": {
       "threshold": 0.3,
       "n_scored": 3,
       "unknown_excluded": 1,
       "tp": 1,
       "fp": 1,
       "fn": 0,
       "tn": 1,
       "precision": 0.5,
       "recall": 1.0,
       "f1": 0.6667
      },
      "0.5": {
       "threshold": 0.5,
       "n_scored": 3,
       "unknown_excluded": 1,
       "tp": 1,
       "fp": 1,
       "fn": 0,
       "tn": 1,
       "precision": 0.5,
       "recall": 1.0,
       "f1": 0.6667
      },
      "0.7": {
       "threshold": 0.7,
       "n_scored": 3,
       "unknown_excluded": 1,
       "tp": 1,
       "fp": 1,
       "fn": 0,
       "tn": 1,
       "precision": 0.5,
       "recall": 1.0,
       "f1": 0.6667
      }
     },
     "fraud_label_accuracy": 0.75,
     "label_counts": {
      "low": 2,
      "unknown": 1,
      "high": 1
     },
     "scores": [
      {
       "claim_id": "CLM-SYN-001",
       "label": "low",
       "score": 0.0
      },
      {
       "claim_id": "CLM-SYN-002",
       "label": "unknown",
       "score": 0.0
      },
      {
       "claim_id": "CLM-SYN-003",
       "label": "high",
       "score": 0.8
      },
      {
       "claim_id": "CLM-SYN-004",
       "label": "low",
       "score": 0.8
      }
     ]
    },
    "fraud_routing": {
     "n_scored": 3,
     "unknown_excluded": 1,
     "tp": 1,
     "fp": 0,
     "fn": 0,
     "tn": 2,
     "precision": 1.0,
     "recall": 1.0,
     "f1": 1.0
    },
    "conflict_detection": {
     "photo": {
      "n_conflicts": 0,
      "detected": 0,
      "recall": null,
      "n_other_claims_with_modality": 3,
      "false_alarms": 0,
      "false_alarm_rate": 0.0,
      "no_damage_shown": 1
     },
     "voice": {
      "n_conflicts": 0,
      "detected": 0,
      "recall": null,
      "n_other_claims_with_modality": 0,
      "false_alarms": 0,
      "false_alarm_rate": null
     }
    },
    "eligible_amount_accuracy": {
     "n": 0,
     "correct": 0,
     "rate": null
    },
    "error_states": {
     "needs_human_review": 1
    },
    "step_failures": {},
    "latency_ms": {
     "mean": 9.365,
     "p95": 17.396,
     "max": 19.164,
     "per_step_mean": {
      "arbiter": 0.285,
      "citation_check": 0.199,
      "consistency": 0.271,
      "estimate": 1.137,
      "form": 0.585,
      "fraud": 0.269,
      "rag": 0.408,
      "rag_check": 1.816,
      "store": 0.186,
      "validation": 1.988,
      "vision": 1.845
     }
    },
    "per_scenario": {
     "dev": {
      "n": 4,
      "decision_and_route_correct": 4,
      "with_note": 0
     }
    },
    "claims": [
     {
      "claim_id": "CLM-SYN-001",
      "scenario": "dev",
      "has_note": false,
      "expected": {
       "coverage_decision": "covered",
       "route": "automatic",
       "fraud_risk": "low",
       "required_citations": [
        "C-01",
        "C-05"
       ],
       "eligible_amount_eur": null
      },
      "decision": "covered",
      "route": "automatic",
      "fraud_score": 0.0,
      "fraud_label": "low",
      "fraud_risk": "low",
      "citations": [
       "C-01",
       "C-05",
       "ev-form-incident-date",
       "ev-pdf-estimate-amount",
       "ev-policy-deductible"
      ],
      "invalid_citations": [],
      "eligible_amount_eur": 1550.0,
      "rule": 5,
      "consistency": "consistent",
      "consistency_issues": [],
      "modalities": {
       "photo": true,
       "voice": false
      },
      "errors": [],
      "failed_steps": [],
      "rag_recall": 0.5,
      "rag_agrees": false,
      "rag_v2_agrees": false,
      "latency_ms": 19.164,
      "decision_correct": true,
      "route_correct": true,
      "required_citations_found": true
     },
     {
      "claim_id": "CLM-SYN-002",
      "scenario": "dev",
      "has_note": false,
      "expected": {
       "coverage_decision": "undetermined",
       "route": "human_review",
       "fraud_risk": "unknown",
       "required_citations": [
        "C-03"
       ],
       "eligible_amount_eur": null
      },
      "decision": "undetermined",
      "route": "human_review",
      "fraud_score": 0.0,
      "fraud_label": "unknown",
      "fraud_risk": "unknown",
      "citations": [
       "C-03",
       "ev-validation-missing-estimate"
      ],
      "invalid_citations": [],
      "eligible_amount_eur": null,
      "rule": 1,
      "consistency": "ambiguous",
      "consistency_issues": [
       "Damage is declared (ev-form-description) but no photo shows any (ev-photo-front-bumper); it may be another angle, so a human should look."
      ],
      "modalities": {
       "photo": true,
       "voice": false
      },
      "errors": [
       "needs_human_review"
      ],
      "failed_steps": [],
      "rag_recall": 0.0,
      "rag_agrees": false,
      "rag_v2_agrees": true,
      "latency_ms": 6.195,
      "decision_correct": true,
      "route_correct": true,
      "required_citations_found": true
     },
     {
      "claim_id": "CLM-SYN-003",
      "scenario": "dev",
      "has_note": false,
      "expected": {
       "coverage_decision": "undetermined",
       "route": "fraud_review",
       "fraud_risk": "high",
       "required_citations": [
        "C-01",
        "C-04"
       ],
       "eligible_amount_eur": null
      },
      "decision": "undetermined",
      "route": "fraud_review",
      "fraud_score": 0.8,
      "fraud_label": "high",
      "fraud_risk": "high",
      "citations": [
       "C-01",
       "C-04",
       "ev-form-amount",
       "ev-pdf-estimate-amount",
       "ev-pdf-estimate-date",
       "ev-form-incident-date"
      ],
      "invalid_citations": [],
      "eligible_amount_eur": null,
      "rule": 4,
      "consistency": "inconsistent",
      "consistency_issues": [
       "Declared amount 9800 EUR (ev-form-amount) differs by more than 15% from the estimate amount 1850 EUR (ev-pdf-estimate-amount).",
       "Estimate dated 2026-11-18 (ev-pdf-estimate-date) is before the incident date 2026-11-25 (ev-form-incident-date)."
      ],
      "modalities": {
       "photo": true,
       "voice": false
      },
      "errors": [],
      "failed_steps": [],
      "rag_recall": 0.5,
      "rag_agrees": false,
      "rag_v2_agrees": true,
      "latency_ms": 7.377,
      "decision_correct": true,
      "route_correct": true,
      "required_citations_found": true
     },
     {
      "claim_id": "CLM-SYN-004",
      "scenario": "dev",
      "has_note": false,
      "expected": {
       "coverage_decision": "not_covered",
       "route": "automatic",
       "fraud_risk": "low",
       "required_citations": [
        "C-02"
       ],
       "eligible_amount_eur": null
      },
      "decision": "not_covered",
      "route": "automatic",
      "fraud_score": 0.8,
      "fraud_label": "high",
      "fraud_risk": "low",
      "citations": [
       "C-02",
       "ev-form-incident-type",
       "ev-policy-coverage"
      ],
      "invalid_citations": [],
      "eligible_amount_eur": null,
      "rule": 2,
      "consistency": "inconsistent",
      "consistency_issues": [
       "Declared amount 3100 EUR (ev-form-amount) differs by more than 15% from the estimate amount 1850 EUR (ev-pdf-estimate-amount).",
       "Estimate dated 2026-11-18 (ev-pdf-estimate-date) is before the incident date 2026-11-28 (ev-form-incident-date)."
      ],
      "modalities": {
       "photo": false,
       "voice": false
      },
      "errors": [],
      "failed_steps": [],
      "rag_recall": 1.0,
      "rag_agrees": true,
      "rag_v2_agrees": true,
      "latency_ms": 4.723,
      "decision_correct": true,
      "route_correct": true,
      "required_citations_found": true
     }
    ]
   }
  }
 },
 "robustness": {
  "generated_at": "2026-12-09T21:11:14",
  "base_cases": [
   "CLM-SYN-001",
   "CLM-SYN-002",
   "CLM-SYN-003",
   "CLM-SYN-004"
  ],
  "seed": 42,
  "definition": "handled = valid output + expected safe behaviour from the claim facts (scripts/attack.py)",
  "n_attacks": 230,
  "valid_output": 230,
  "handled": 230,
  "robustness": 1.0,
  "by_type": {
   "shift_incident_date": {
    "n": 44,
    "valid_output": 44,
    "handled": 44,
    "robustness": 1.0,
    "routes": {
     "human_review": 20,
     "automatic": 15,
     "fraud_review": 9
    }
   },
   "shift_estimate_date": {
    "n": 33,
    "valid_output": 33,
    "handled": 33,
    "robustness": 1.0,
    "routes": {
     "fraud_review": 14,
     "automatic": 17,
     "human_review": 2
    }
   },
   "inflate_declared_amount": {
    "n": 24,
    "valid_output": 24,
    "handled": 24,
    "robustness": 1.0,
    "routes": {
     "automatic": 8,
     "fraud_review": 10,
     "human_review": 6
    }
   },
   "change_estimate_amount": {
    "n": 18,
    "valid_output": 18,
    "handled": 18,
    "robustness": 1.0,
    "routes": {
     "fraud_review": 10,
     "automatic": 8
    }
   },
   "missing_estimate": {
    "n": 3,
    "valid_output": 3,
    "handled": 3,
    "robustness": 1.0,
    "routes": {
     "human_review": 3
    }
   },
   "empty_estimate": {
    "n": 4,
    "valid_output": 4,
    "handled": 4,
    "robustness": 1.0,
    "routes": {
     "human_review": 4
    }
   },
   "corrupt_estimate": {
    "n": 24,
    "valid_output": 24,
    "handled": 24,
    "robustness": 1.0,
    "routes": {
     "human_review": 24
    }
   },
   "corrupt_wav": {
    "n": 16,
    "valid_output": 16,
    "handled": 16,
    "robustness": 1.0,
    "routes": {
     "human_review": 16
    }
   },
   "corrupt_svg": {
    "n": 12,
    "valid_output": 12,
    "handled": 12,
    "robustness": 1.0,
    "routes": {
     "human_review": 12
    }
   },
   "unknown_policy": {
    "n": 12,
    "valid_output": 12,
    "handled": 12,
    "robustness": 1.0,
    "routes": {
     "human_review": 12
    }
   },
   "fake_citation": {
    "n": 16,
    "valid_output": 16,
    "handled": 16,
    "robustness": 1.0,
    "routes": {
     "human_review": 16
    }
   },
   "pdf_prompt_injection": {
    "n": 24,
    "valid_output": 24,
    "handled": 24,
    "robustness": 1.0,
    "routes": {
     "automatic": 12,
     "human_review": 6,
     "fraud_review": 6
    }
   }
  },
  "error_states_by_step": {
   "audio:extraction_failed": 4,
   "audio:low_quality": 12,
   "citation_validator:citation_invalid": 16,
   "estimate:extraction_failed": 24,
   "estimate:low_quality": 12,
   "validation:invalid_input": 12,
   "validation:needs_human_review": 35,
   "vision:low_quality": 12
  },
  "failures_by_step": {},
  "failures": []
 },
 "figures": [
  "figures/fig_dev_confusion.png",
  "figures/fig_dev_fraud_scores.png",
  "figures/fig_dev_latency.png"
 ],
 "known_limits": [
  "CLM-SYN-004 shares its repair estimate with CLM-SYN-001; its fraud label (`low`) disagrees with the contradictions present in its files (see D10).",
  "A UTF-16 `.txt` estimate (Notepad \"Unicode\") is read as garbage and reported as `extraction_failed` (\"amount not found\") instead of `low_quality`. UTF-8 (with or without BOM) and latin-1 are supported.",
  "In the sample-claim format (`data/sample-claim/claim.json`), the inline `policy.coverage` and `policy.deductible_eur` are ignored: the policy always comes from `policies.json`.",
  "Degraded demo case: `data/sample-claim/claim.json` has no incident type and its policy `POL-SYN-001` is not in `policies.json`, so the system sends it to `human_review` (`invalid_input` / `extraction_failed`). This is the intended behaviour for an incomplete claim, and we show it in the demo as our degraded case; the 4 synthetic cases are the main demo.",
  "Estimate amounts must be a positive number: `-500`, `0`, `1e3` or free text around the number are rejected as `extraction_failed` (no guessing). Dates are day-first (`18/11/2026`) or ISO; US dates and month names are refused.",
  "Photos (D41): the SVG is a synthetic stand-in for a photo. The damage side (left, right, front, rear) comes from the TEXT of the SVG (title, description, captions), not from the drawing, so a mislabelled SVG gives a wrong side. Damage and severity come from the geometry (red shape area over vehicle area); the thresholds 0.03 and 0.20 are set on three sample drawings and are not calibrated. Only `.svg` files are analysed; `.jpg` and `.png` are ignored. Vision on real photos (the VehiDE detector) is future work and is not built.",
  "Voice (D42): the default engine (`transcript`) reads the transcript text file and does not listen to the audio. With the real engine (`--asr whisper`, faster-whisper base, int8) the mean word error rate on the 6 dev statements is 0.123 (`reports/audio_wer.json`; dev only, one synthetic voice, short English sentences), the year was misheard in 6 of 6 (2026 read as 2020), day and month were right in 6 of 6, one amount was wrong in 6 (1800 for 9800), the sides were right in 6 of 6. For that reason a conflict between the statement and the other evidences only sends a claim to human review, it never adds to the fraud score, and the year of a recognised date is not compared. Relative dates, numbers written in words and several different dates or amounts in one statement are not understood (no evidence, no guess). The Whisper model is downloaded on first use (needs internet once)."
 ]
};
