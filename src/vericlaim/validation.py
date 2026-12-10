"""Input validation of an incoming claim.

Detects incomplete claims, unknown policies, other insurance domains, unsupported file types and a
missing repair estimate (-> invalid_input / needs_human_review). It never raises and never reads the
attachments: it only looks at the claim data and the file names.

Every problem is reported twice (D36): as an `ErrorRecord` for the orchestrator and as an
`ev-validation-<slug>` evidence (`attributes.state` = the error state, `attributes.detail` = the
reason) so the blind arbiter can see it in the EvidenceStore.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from pydantic import ValidationError

from vericlaim.models import Claim, ErrorRecord, ErrorState, Evidence, Policy

STEP = "validation"
ESTIMATE_SUFFIXES = {".txt", ".pdf"}
SUPPORTED_SUFFIXES = ESTIMATE_SUFFIXES | {".svg", ".png", ".jpg", ".jpeg", ".wav"}
UNKNOWN_CLAIM_ID = "UNKNOWN"


@dataclass
class ValidationResult:
    """What validation hands to the rest of the pipeline."""

    claim_id: str
    claim: Optional[Claim] = None
    policy: Optional[Policy] = None
    estimate_path: Optional[Path] = None
    photo_paths: list[Path] = field(default_factory=list)
    real_photo_paths: list[Path] = field(default_factory=list)  # .jpg/.png: read only when VERICLAIM_REAL_PHOTO is on (D60)
    audio: list[tuple[str, Path]] = field(default_factory=list)  # (attachment as written, file)
    evidences: list[Evidence] = field(default_factory=list)
    errors: list[ErrorRecord] = field(default_factory=list)

    def add_problem(self, slug: str, state: ErrorState, detail: str, source_ref: str) -> None:
        """Record one problem as an error and as its `ev-validation-<slug>` evidence (D36)."""
        self.errors.append(ErrorRecord(state=state, step=STEP, detail=detail))
        self.evidences.append(Evidence(
            evidence_id=f"ev-validation-{slug}", source_type="form", source_ref=source_ref,
            claim=f"Validation problem ({state.value}): {detail}", confidence=1.0,
            attributes={"state": state.value, "detail": detail},
        ))


def _claim_id(raw: Any) -> str:
    """The claim id of the raw input when it has a usable one."""
    value = raw.get("claim_id") if isinstance(raw, dict) else None
    return value if isinstance(value, str) and value else UNKNOWN_CLAIM_ID


def _describe(error: ValidationError) -> str:
    """Field paths and messages of a pydantic error, without the input values (they may be private)."""
    parts = [".".join(str(p) for p in e["loc"]) + f": {e['msg']}" for e in error.errors()]
    return "claim data is invalid (" + "; ".join(parts) + ")"


def _inside(base_dir: Path, name: str) -> bool:
    """True when the attachment stays inside the data folder, the parent of `base_dir` (D40).

    The synthetic claims point to `../sample-claim/...`, so siblings of `base_dir` are allowed; absolute paths
    and `..` escapes beyond the data folder are not.
    """
    try:
        root = Path(base_dir).resolve().parent
        return (Path(base_dir) / name).resolve().is_relative_to(root)
    except (OSError, ValueError):
        return False


def validate_claim(raw: Any, policies: list[Policy], base_dir: Path) -> ValidationResult:
    """Validate one raw claim (a dict, as read from claims.json) and locate its repair estimate.

    `base_dir` is the folder the attachment paths are relative to. A missing `domain` counts as
    `auto` (D22); the repair estimate is the first attachment ending in .txt or .pdf.
    """
    result = ValidationResult(claim_id=_claim_id(raw))
    ref = f"{result.claim_id}"

    if not isinstance(raw, dict):
        result.add_problem("invalid-claim", ErrorState.INVALID_INPUT, "claim is not a JSON object", ref)
        return result

    domain = raw.get("domain")
    if domain is not None and str(domain).strip().lower() != "auto":
        result.add_problem("non-auto-domain", ErrorState.INVALID_INPUT,
                           f"domain '{domain}' is not supported (only auto)", f"{ref}#/domain")

    try:
        result.claim = Claim.model_validate(raw)
    except ValidationError as exc:
        result.add_problem("invalid-claim", ErrorState.INVALID_INPUT, _describe(exc), ref)
        return result

    result.policy = next((p for p in policies if p.policy_id == result.claim.policy_id), None)
    if result.policy is None:
        result.add_problem("unknown-policy", ErrorState.INVALID_INPUT,
                           f"policy '{result.claim.policy_id}' not found", f"{ref}#/policy_id")

    outside = [a for a in result.claim.attachments if not _inside(base_dir, a)]
    if outside:
        result.add_problem("unsafe-attachment-path", ErrorState.INVALID_INPUT,
                           "attachment path outside the claim folder: " + ", ".join(outside), f"{ref}#/attachments")
    suffixes = {a: Path(a).suffix.lower() for a in result.claim.attachments if a not in outside}
    unsupported = [a for a, s in suffixes.items() if s not in SUPPORTED_SUFFIXES]
    if unsupported:
        result.add_problem("unsupported-file", ErrorState.INVALID_INPUT,
                           "unsupported file type: " + ", ".join(unsupported), f"{ref}#/attachments")

    estimate = next((a for a, s in suffixes.items() if s in ESTIMATE_SUFFIXES), None)
    if estimate is None:
        result.add_problem("missing-estimate", ErrorState.NEEDS_HUMAN_REVIEW,
                           "repair estimate missing (no .txt or .pdf attachment)", f"{ref}#/attachments")
    else:
        result.estimate_path = Path(base_dir) / estimate
    result.photo_paths = [Path(base_dir) / a for a, suffix in suffixes.items() if suffix == ".svg"]
    result.real_photo_paths = [Path(base_dir) / a for a, suffix in suffixes.items() if suffix in {".jpg", ".jpeg", ".png"}]
    result.audio = [(a, Path(base_dir) / a) for a, suffix in suffixes.items() if suffix == ".wav"]
    return result
