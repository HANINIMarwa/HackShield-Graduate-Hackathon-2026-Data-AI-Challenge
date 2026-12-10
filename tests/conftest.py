"""Shared pytest fixtures."""
import os
import tempfile
from pathlib import Path

import pytest

os.environ.setdefault("VERICLAIM_AUDIT_LOG", str(Path(tempfile.gettempdir()) / "vericlaim-test-audit-log.jsonl"))  # tests never write local/


def write_text_pdf(path: Path, lines: list[str]) -> Path:
    """Write a minimal one-page PDF whose text layer holds `lines` (ASCII), with no extra library."""
    def esc(s: str) -> str:
        return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    text = "".join(f"({esc(line)}) Tj T* " for line in lines)
    stream = f"BT /F1 11 Tf 14 TL 50 780 Td {text}ET".encode("latin-1") if lines else b""
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    out += b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    path.write_bytes(bytes(out))
    return path


@pytest.fixture
def make_text_pdf(tmp_path):
    """Factory fixture: make_text_pdf(lines, name="estimate.pdf") -> Path of a text PDF."""
    def _make(lines: list[str], name: str = "estimate.pdf") -> Path:
        return write_text_pdf(tmp_path / name, lines)
    return _make
