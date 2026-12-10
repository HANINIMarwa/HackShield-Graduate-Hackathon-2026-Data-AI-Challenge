"""Tests for the report builder (src/vericlaim/report_pdf.py, scripts/build_report.py)."""
import json
from pathlib import Path

import pytest

pytest.importorskip("reportlab")
from pypdf import PdfReader

from vericlaim.report_pdf import SECTIONS, assemble, build_pdf, inline, parse_flowchart, parse_markdown

ROOT = Path(__file__).resolve().parents[1]
MD = """# Title

Some **bold** text with `code` and a [link](x.md).

| A | B |
| --- | --- |
| 1 | two \\| pipes |

- one
  continued
- two

1. first
2. second

> quote

```mermaid
flowchart TD
    A["Start<br/>here"] --> B{"Choice?"}
    B -->|yes| C["Yes"]
    B -->|no| D[("Store")]
```
"""


def test_markdown_blocks():
    kinds = [b.kind for b in parse_markdown(MD)]
    assert kinds == ["heading", "para", "table", "bullets", "numbers", "quote", "mermaid"]
    blocks = parse_markdown(MD)
    assert blocks[2].rows == [["A", "B"], ["1", "two | pipes"]] and blocks[3].items == ["one continued", "two"]


def test_inline_markup_and_escaping():
    assert "<b>bold</b>" in inline("a **bold** b") and 'face="Mono"' in inline("`x < y`") and "&lt;" in inline("`x < y`")
    assert inline("see [the doc](a/b.md)") == "see the doc" and "<br/>" in inline("a<br/>b")


def test_flowchart_parser():
    flow = parse_flowchart(parse_markdown(MD)[-1].text)
    assert flow.labels["A"] == "Start\nhere" and flow.shapes["B"] == "decision" and flow.shapes["D"] == "store"
    assert ("A", "B", "") in flow.edges and ("B", "C", "yes") in flow.edges and ("B", "D", "no") in flow.edges


def test_every_mermaid_block_of_the_report_parses():
    for path in (ROOT / "docs" / "report").glob("*.md"):
        for block in parse_markdown(path.read_text(encoding="utf-8")):
            if block.kind == "mermaid":
                flow = parse_flowchart(block.text)
                assert len(flow.labels) >= 5 and flow.edges, path.name


def test_the_report_has_the_13_sections_in_order_and_marks_missing_ones_as_todo(tmp_path):
    sections, todos = assemble(ROOT / "docs" / "report", ROOT / "reports")
    assert [s[0] for s in sections] == list(range(1, 14)) == [s[0] for s in SECTIONS]
    assert todos == []  # every section has its markdown file
    (tmp_path / "01-team.md").write_text("# 1. Team\n\nUs.\n", encoding="utf-8")
    _, todos = assemble(tmp_path, tmp_path)  # a missing file becomes a TODO placeholder
    assert "4 Datasets and sources" in todos and "1 Team" not in todos


def test_build_pdf_writes_a_readable_pdf_without_mermaid_source(tmp_path):
    out = tmp_path / "r.pdf"
    todos = build_pdf(ROOT / "docs" / "report", ROOT / "reports", out)
    reader = PdfReader(str(out))
    text = "\n".join(page.extract_text() for page in reader.pages)
    assert len(reader.pages) >= 8 and todos == []
    assert "Copy Paste FC" in text and "Prototype, not a real insurance decision" in text
    assert "flowchart" not in text and "```" not in text and "this section is not written yet" not in text
    cover = reader.pages[0].extract_text()
    assert "Final report" in cover and "149bd21" in cover
    assert "DRAFT" not in cover and "TODO" not in cover and "draft" not in reader.metadata.title
    assert "TO FILL" not in text and "149bd21" in text  # held-out numbers filled, citing the baseline v1 run
    assert [f"{n}." for n in (1, 13)] and "13. Challenges and future improvements" in text
    assert any(page.images for page in reader.pages)  # the diagrams are images
    # a long table starts under its heading: no nearly empty page, and no heading alone at the bottom of a page
    section_5 = next(page.extract_text() for page in reader.pages if "5. Models, algorithms and technologies" in page.extract_text())
    assert "Algorithms" in section_5 and "Read the repair" in section_5
    assert not any(page.extract_text().rstrip().endswith("Starter project data (AXA)") for page in reader.pages)


def test_measured_tables_come_from_the_report_files(tmp_path):
    from vericlaim.report_pdf import measured_tables
    (tmp_path / "audio_wer.json").write_text(json.dumps({"engine": "e", "set": "s", "mean_wer": 0.1, "rows": [
        {"claim_id": "C1", "wer": 0.1, "facts_correct": {"day_month": True, "year": False, "amount": True, "sides": True}}]}),
        encoding="utf-8")
    table = measured_tables(tmp_path)[8][-1]
    assert table.rows[1] == ["C1", "0.100", "ok", "wrong", "ok", "ok"]
    assert measured_tables(tmp_path / "none") == {}


def test_metrics_json_is_never_dumped_as_held_out(tmp_path):
    """Section 8 carries its numbers in the markdown; a raw metrics.json (dev only) must not appear as held-out."""
    from vericlaim.report_pdf import measured_tables
    (tmp_path / "metrics.json").write_text(json.dumps({"groups_run": ["dev"], "groups": {"dev": {"n": 4}}}),
                                           encoding="utf-8")
    blocks = measured_tables(tmp_path).get(8, [])
    assert not any(b.kind == "heading" and "Held-out" in b.text for b in blocks)


def test_report_has_exactly_the_13_axa_sections_and_the_business_case_is_an_appendix(tmp_path):
    from vericlaim.report_pdf import SECTIONS
    assert [n for n, _, _ in SECTIONS] == list(range(1, 14))
    assert not list((ROOT / "docs" / "report").glob("14-*"))
    out = tmp_path / "r.pdf"
    build_pdf(ROOT / "docs" / "report", ROOT / "reports", out)
    text = "\n".join(page.extract_text() for page in PdfReader(str(out)).pages)
    assert text.index("13. Challenges and future improvements") < text.index("Appendix A. Business impact")
    assert "14. Business impact" not in text
