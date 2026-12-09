"""Pseudonymisation of the identifiers used by the ring check (D44).

A phone number, plate, witness, bank account, address or garage is never stored or shown as it was written:
it is normalised, then replaced by `pid:` + 16 hex characters of a salted SHA-256. The same value always gives
the same pseudonym, so two claims can be linked without anyone reading the value. The salt is a constant of the
repository (the data is synthetic); `VERICLAIM_ID_SALT` replaces it. A hash of a guessable value (a phone number)
can be brute-forced by someone who has the salt: it protects the screens and logs, not a stolen database.
"""
from __future__ import annotations

import hashlib
import os
import re

IDENTIFIER_TYPES = ("phone", "plate", "witness", "bank_account", "address")  # these link claims together
CONTEXT_TYPES = ("garage",)  # shown as context only: a busy garage is normal, it never links claims
ALL_TYPES = IDENTIFIER_TYPES + CONTEXT_TYPES
DEFAULT_SALT = "vericlaim-synthetic-salt-v1"
SALT_ENV = "VERICLAIM_ID_SALT"
PSEUDONYM_RE = re.compile(r"pid:[0-9a-f]{16}")


def is_pseudonym(value: object) -> bool:
    """True when `value` has the shape of a pseudonym produced by `pseudonymize`."""
    return isinstance(value, str) and PSEUDONYM_RE.fullmatch(value) is not None


def _normalise(kind: str, value: str) -> str:
    """Spelling-independent form of a value: digits only for a phone, letters and digits for a plate or account."""
    if kind == "phone":
        return re.sub(r"\D", "", value)
    if kind in ("plate", "bank_account"):
        return re.sub(r"[^0-9a-z]", "", value.lower())
    return re.sub(r"\s+", " ", value.lower()).strip()


def pseudonymize(kind: str, value: str) -> str:
    """The pseudonym of one identifier value; ValueError for an unknown type or an empty value."""
    if kind not in ALL_TYPES:
        raise ValueError(f"unknown identifier type '{kind}'")
    normal = _normalise(kind, str(value))
    if not normal:
        raise ValueError(f"empty {kind}")
    salt = os.environ.get(SALT_ENV) or DEFAULT_SALT
    return "pid:" + hashlib.sha256(f"{salt}|{kind}|{normal}".encode("utf-8")).hexdigest()[:16]
