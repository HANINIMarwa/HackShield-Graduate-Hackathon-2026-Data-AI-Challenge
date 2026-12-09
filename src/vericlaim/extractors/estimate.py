"""Repair estimate extractor: a .txt or text-based .pdf estimate -> ev-pdf-estimate-* evidences.

Reads labelled lines only ("Montant total TTC: 1850 EUR", "Total amount: ...", "Date du devis: ...",
"Estimate date: ...", "Zone: ...", "Damaged area: ..."). Any other text in the document, including
instructions written into it, is ignored. No OCR (D15).

Errors (recorded, never fatal):
- invalid_input: unsupported file type;
- low_quality: empty file, PDF without a text layer, unreadable PDF;
- extraction_failed: file not found, amount or date missing, unparsable or conflicting.
The damaged zone is optional: no error when it is absent.
"""
from __future__ import annotations

import datetime as dt
import logging
import re
from pathlib import Path
from typing import Optional

from vericlaim.formatting import format_amount
from vericlaim.models import ErrorRecord, ErrorState, Evidence

STEP = "estimate"
CONFIDENCE = 0.99  # value read from an explicitly labelled line
SUPPORTED = {".txt", ".pdf"}

_LINE = r"^[ \t]*(?P<label>{labels})[ \t]*:[ \t]*(?P<value>[^\r\n]+?)[ \t]*$"
_PATTERNS = {
    "amount": re.compile(_LINE.format(labels=r"montant\s+total(?:\s+ttc)?|total\s+amount|total\s+ttc"),
                         re.IGNORECASE | re.MULTILINE),
    "date": re.compile(_LINE.format(labels=r"date\s+du\s+devis|estimate\s+date"), re.IGNORECASE | re.MULTILINE),
    "zone": re.compile(_LINE.format(labels=r"zone|damaged\s+area"), re.IGNORECASE | re.MULTILINE),
}
_CURRENCY = re.compile(r"\b(?:eur|euros?|ttc)\b|€", re.IGNORECASE)
_NUMBER = re.compile(r"[0-9][0-9\s\u00a0.,]*")  # ASCII digits only; no sign, no exponent


def parse_amount(text: str) -> Optional[float]:
    """Parse '1850', '1 850,00', '1.850,50' or '1,850.50 EUR' into a positive number.

    Returns None for anything else: no digits, a sign ('-500'), an exponent ('1e3'), extra words,
    or a zero amount. Currency words (EUR, euros, TTC, the euro sign) are ignored.
    """
    cleaned = _CURRENCY.sub(" ", text).strip()
    if not _NUMBER.fullmatch(cleaned):
        return None
    s = re.sub(r"[\s\u00a0]", "", cleaned).rstrip(".,")
    if "," in s and "." in s:
        dec = "," if s.rfind(",") > s.rfind(".") else "."
        s = s.replace("." if dec == "," else ",", "").replace(dec, ".")
    elif "," in s:
        s = s.replace(",", ".") if re.fullmatch(r"\d+,\d{1,2}", s) else s.replace(",", "")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", s):
        s = s.replace(".", "")
    try:
        value = float(s)
    except ValueError:
        return None
    if value <= 0:
        return None
    return int(value) if value.is_integer() else value


def parse_date(text: str) -> Optional[dt.date]:
    """Parse an ISO date (2026-11-18) or a day-first date (18/11/2026); None if invalid."""
    for pattern, order in ((r"(\d{4})-(\d{2})-(\d{2})", "ymd"), (r"(\d{2})[/.](\d{2})[/.](\d{4})", "dmy")):
        m = re.search(pattern, text)
        if m:
            a, b, c = (int(g) for g in m.groups())
            try:
                return dt.date(a, b, c) if order == "ymd" else dt.date(c, b, a)
            except ValueError:
                return None
    return None


def _read_text(path: Path) -> tuple[Optional[str], Optional[ErrorRecord]]:
    """Return the document text, or an error record."""
    if not path.is_file():
        return None, ErrorRecord(state=ErrorState.EXTRACTION_FAILED, step=STEP, detail=f"file not found: {path.name}")
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED:
        return None, ErrorRecord(state=ErrorState.INVALID_INPUT, step=STEP,
                                 detail=f"unsupported estimate type '{suffix}' (expected .txt or .pdf)")
    if suffix == ".txt":
        raw = path.read_bytes()
        try:
            text = raw.decode("utf-8-sig")  # utf-8-sig drops the BOM that Windows Notepad adds
        except UnicodeDecodeError:
            text = raw.decode("latin-1")
    else:
        try:
            from pypdf import PdfReader

            logging.getLogger("pypdf").setLevel(logging.ERROR)
            text = "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)
        except Exception as exc:  # pypdf raises many error types on broken files
            return None, ErrorRecord(state=ErrorState.LOW_QUALITY, step=STEP,
                                     detail=f"unreadable PDF: {type(exc).__name__}")
    text = text.replace("\r\n", "\n").replace("\r", "\n")  # Windows / old Mac line endings
    if not text.strip():
        what = "PDF has no text layer (no OCR)" if suffix == ".pdf" else "empty file"
        return None, ErrorRecord(state=ErrorState.LOW_QUALITY, step=STEP, detail=what)
    return text, None


def _find(field: str, text: str, parse) -> tuple[Optional[tuple[str, object]], Optional[str]]:
    """Return ((label, parsed value), None) or (None, reason) for one labelled field."""
    matches = list(_PATTERNS[field].finditer(text))
    if not matches:
        return None, f"{field} not found"
    values = {}
    for m in matches:
        value = parse(m.group("value"))
        if value is None:
            return None, f"{field} unreadable: '{m.group('value')}'"
        values.setdefault(value, m.group("label").strip())
    if len(values) > 1:
        return None, f"conflicting {field} values: {sorted(map(str, values))}"
    value, label = next(iter(values.items()))
    return (label, value), None


def extract_estimate(path: Path) -> tuple[list[Evidence], list[ErrorRecord]]:
    """Read a repair estimate and return (evidences, errors).

    Evidence ids: ev-pdf-estimate-amount, ev-pdf-estimate-date, ev-pdf-estimate-zone.
    """
    path = Path(path)
    text, error = _read_text(path)
    if error:
        return [], [error]

    evidences: list[Evidence] = []
    errors: list[ErrorRecord] = []

    found, reason = _find("amount", text, parse_amount)
    if found:
        label, amount = found
        evidences.append(Evidence(
            evidence_id="ev-pdf-estimate-amount", source_type="pdf", source_ref=f"{path.name}#{label}",
            claim=f"The repair estimate states a total amount of {format_amount(amount)} EUR.",
            confidence=CONFIDENCE, attributes={"amount_eur": amount},
        ))
    else:
        errors.append(ErrorRecord(state=ErrorState.EXTRACTION_FAILED, step=STEP, detail=reason))

    found, reason = _find("date", text, parse_date)
    if found:
        label, day = found
        evidences.append(Evidence(
            evidence_id="ev-pdf-estimate-date", source_type="pdf", source_ref=f"{path.name}#{label}",
            claim=f"The repair estimate is dated {day.isoformat()}.",
            confidence=CONFIDENCE, attributes={"estimate_date": day.isoformat()},
        ))
    else:
        errors.append(ErrorRecord(state=ErrorState.EXTRACTION_FAILED, step=STEP, detail=reason))

    found, _ = _find("zone", text, lambda v: v.strip() or None)
    if found:
        label, zone = found
        evidences.append(Evidence(
            evidence_id="ev-pdf-estimate-zone", source_type="pdf", source_ref=f"{path.name}#{label}",
            claim=f"The repair estimate covers: {zone}.",
            confidence=CONFIDENCE, attributes={"zone": zone},
        ))
    return evidences, errors
