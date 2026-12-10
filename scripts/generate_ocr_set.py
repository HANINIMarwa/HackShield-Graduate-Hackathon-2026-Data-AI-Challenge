"""Generate the OCR dev set `data/dev-ocr/`: dev estimates as text PDFs and as scans (image-only PDFs).

Each estimate is written three ways with the same six lines as the dev generator (`generate_claims.py`):
`est-N-text.pdf` (text layer), `est-N-scan-clean.pdf` (rendered at 200 dpi) and `est-N-scan-noisy.pdf` (slight
rotation, blur and noise, like a phone photo of a page). `truth.json` holds the fields each file must give.
Seed 42; nothing here comes from `data/eval/`.

    python scripts/generate_ocr_set.py
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
OUT = ROOT / "data" / "dev-ocr"
SEED = 42
DPI = 200


def _font(size: int):
    """DejaVu Sans, shipped with matplotlib (a requirement), so it exists on Linux and Windows."""
    import matplotlib
    from PIL import ImageFont

    return ImageFont.truetype(str(Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans.ttf"), size)


def render_page(lines: list[str], noisy: bool, rng: random.Random):
    """A4 page image with the lines in black on white; `noisy` adds rotation, blur and grain."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter

    width, height = round(8.27 * DPI), round(11.69 * DPI)
    page = Image.new("L", (width, height), 255)
    draw, font = ImageDraw.Draw(page), _font(round(DPI * 12 / 72 * 1.1))
    for i, text in enumerate(lines):
        draw.text((round(DPI * 0.8), round(DPI * (1.0 + 0.4 * i))), text, fill=20, font=font)
    if noisy:
        page = page.rotate(rng.uniform(-1.2, 1.2), expand=False, fillcolor=255, resample=Image.BICUBIC)
        page = page.filter(ImageFilter.GaussianBlur(0.8))
        grain = np.random.default_rng(SEED).normal(0, 8, (height, width))
        page = Image.fromarray(np.clip(np.asarray(page, dtype=float) + grain, 0, 255).astype("uint8"))
    return page.convert("RGB")


def write_scan(path: Path, lines: list[str], noisy: bool, rng: random.Random) -> None:
    """Write an image-only PDF (no text layer)."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas

    jpeg = io.BytesIO()
    render_page(lines, noisy, rng).save(jpeg, format="JPEG", quality=55)  # JPEG keeps the noisy scans small
    c = canvas.Canvas(str(path), pagesize=A4, invariant=1)
    c.drawImage(ImageReader(io.BytesIO(jpeg.getvalue())), 0, 0, *A4)
    c.save()


def generate(out: Path = OUT, count: int = 3) -> list[dict]:
    """Write the files and `truth.json` into `out`; return the truth records."""
    import generate_claims as gc

    rng = random.Random(SEED)
    out.mkdir(parents=True, exist_ok=True)
    parts = list(gc.PARTS.values())
    truth = []
    for n in range(1, count + 1):
        french = rng.choice(parts)[1]
        side = rng.choice(["gauche", "droite"])
        zone = f"{french} {side}" if "pare-chocs" not in french else french
        amount, day = rng.randrange(600, 4000, 10), dt.date(2026, 11, rng.randint(1, 28))
        lines = gc._estimate_lines(f"DEV-OCR-{n:03d}", f"VC-O{n:03d}", zone, amount, day)
        truth_row = {"amount_eur": amount, "estimate_date": day.isoformat(), "zone": zone}
        gc._write_pdf(out / f"est-{n}-text.pdf", lines)
        write_scan(out / f"est-{n}-scan-clean.pdf", lines, False, rng)
        write_scan(out / f"est-{n}-scan-noisy.pdf", lines, True, rng)
        for kind in ("text", "scan-clean", "scan-noisy"):
            truth.append({"file": f"est-{n}-{kind}.pdf", "kind": kind, **truth_row})
    (out / "truth.json").write_text(json.dumps(truth, indent=1) + "\n", encoding="utf-8")
    return truth


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args(argv)
    print(f"wrote {len(generate(args.out))} files to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
