"""Build the PDF report with LaTeX from the same docs/report/*.md as scripts/build_report.py (no content is rewritten).

Markdown -> pandoc (scripts/report_latex/filter.lua and template.tex) -> LaTeX -> tectonic -> PDF. Mermaid diagrams are drawn
as images by `vericlaim.report_pdf`, the measured audio table is added to section 8, and three figures of reports/ are embedded.
Needs two programs that are not Python packages: pandoc 3 and tectonic (on the PATH, or given with --pandoc / --tectonic).

    python scripts/build_report_latex.py --out build/report/VeriClaim_report_latex.pdf
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
ASSETS = ROOT / "scripts" / "report_latex"
# section: (text of the paragraph the figure follows, file in reports/, caption, share of the text width)
FIGURES = {
    10: ("Figures written by `scripts/evaluate.py`", "fig_held_out_all_fraud_scores.png", "Held-out set, all 56 claims: fraud score by expected label", 0.74),
    11: ("Figures: `reports/fig_held_out_", "fig_held_out_all_confusion.png", "Held-out set, all 56 claims: expected against obtained", 0.82),
    12: ("Mean time per step", "fig_held_out_all_latency.png", "Held-out set, all 56 claims: mean time per pipeline step", 0.6),
}


def _table(rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join([lines[0], "|" + " --- |" * len(rows[0]), *lines[1:]])


def _body(text: str, number: int, work: Path) -> str:
    """The markdown of a section file without its title, mermaid blocks replaced by images, and the figure added."""
    from vericlaim.report_pdf import render_flowchart

    text = re.sub(r"\A\s*# [^\n]*\n", "", text.replace("\r\n", "\n"))

    def draw(match: re.Match[str]) -> str:
        path = work / f"diagram-{number}-{match.start()}.png"
        path.write_bytes(render_flowchart(match.group(1)))
        return f"\\begin{{center}}\\includegraphics[width=\\linewidth,height=0.72\\textheight,keepaspectratio]{{{path.name}}}\\end{{center}}".join(("```{=latex}\n", "\n```"))

    text = re.sub(r"```mermaid\n(.*?)```", draw, text, flags=re.DOTALL)
    if number in FIGURES:
        marker, file, caption, share = FIGURES[number]
        paragraphs = text.split("\n\n")
        hits = [i for i, p in enumerate(paragraphs) if marker in p]
        if len(hits) != 1:
            raise SystemExit(f"section {number}: the paragraph for {file} was not found exactly once")
        shutil.copy2(ROOT / "reports" / file, work / file)
        name = file.replace("_", r"\_")
        paragraphs.insert(hits[0] + 1, "```{=latex}\n\\begin{figure}[H]\\centering\\includegraphics[width=" + str(share) + "\\linewidth]{"
                          + file + "}\n\\caption{" + caption + " (\\code{reports/\\allowbreak{}" + name + "}).}\\end{figure}\n```")
        text = "\n\n".join(paragraphs)
    return text


def markdown(work: Path) -> str:
    """The whole report as one markdown text, in the section order of the AXA email."""
    from vericlaim.report_pdf import APPENDIX_A, SECTIONS, measured_tables

    source, extra, parts = ROOT / "docs" / "report", measured_tables(ROOT / "reports"), []
    for number, title, filename in SECTIONS:
        parts += [f"# {title}", _body((source / (filename or "01-team.md")).read_text(encoding="utf-8"), number, work)]
        for block in extra.get(number, []):
            parts.append({"heading": f"{'#' * block.level} {block.text}", "para": block.text}.get(block.kind) or _table(block.rows))
    parts += ["```{=latex}\n\\appendix\n\\titleformat{\\section}{\\Large\\bfseries\\color{brand}}{Appendix \\thesection.}{0.45em}{}[{\\color{accent}\\titlerule[0.6pt]}]\n```",
              "# Business impact", _body((source / APPENDIX_A).read_text(encoding="utf-8"), 0, work)]
    return "\n\n".join(parts)


def _plain_hyphens(source: Path, target: Path) -> None:
    """Copy the PDF, with its hyphens readable as "-" by search and copy (XeTeX maps them to U+2011)."""
    from pypdf import PdfWriter
    from pypdf.generic import NameObject, StreamObject

    writer = PdfWriter(clone_from=source)
    for obj in list(writer._objects):
        if isinstance(obj, dict) and "/ToUnicode" in obj:
            table = StreamObject()
            table.set_data(obj["/ToUnicode"].get_data().replace(b"<2011>", b"<002D>"))
            obj[NameObject("/ToUnicode")] = writer._add_object(table.flate_encode())
    writer.write(target)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=ROOT / "build" / "report" / "VeriClaim_report_latex.pdf")
    parser.add_argument("--pandoc", default="pandoc")
    parser.add_argument("--tectonic", default="tectonic")
    parser.add_argument("--keep", type=Path, help="also keep the LaTeX source and its images in this folder")
    args = parser.parse_args(argv)
    for tool in (args.pandoc, args.tectonic):
        if not shutil.which(tool):
            raise SystemExit(f"{tool} not found: install pandoc and tectonic, or use scripts/build_report.py (no LaTeX needed)")
    with tempfile.TemporaryDirectory(prefix="vericlaim-report-") as tmp:
        work = Path(tmp)
        (work / "report.md").write_text(markdown(work), encoding="utf-8")
        subprocess.run([args.pandoc, "report.md", "-f", "gfm+raw_attribute+smart", "-t", "latex", "--wrap=none", "--template", str(ASSETS / "template.tex"),
                        "--lua-filter", str(ASSETS / "filter.lua"), "-o", "report.tex"], cwd=work, check=True)
        if args.keep:
            shutil.copytree(work, args.keep, dirs_exist_ok=True)
        subprocess.run([args.tectonic, "-X", "compile", "report.tex"], cwd=work, check=True)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        _plain_hyphens(work / "report.pdf", args.out)
    print(f"written: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
