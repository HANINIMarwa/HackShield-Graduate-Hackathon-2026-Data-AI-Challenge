"""Build the static site for GitHub Pages from `web/` into `build/pages/` (D59).

The site is the same front-end, with three differences: the Attack lab never calls a server (it replays
`data/attack_replay.json`, the stored results of the real pipeline), the "needs a local server" banner is removed,
and a `.nojekyll` file is added. Every URL stays relative, so the site works from a sub-path such as
`https://<user>.github.io/<repo-name>/`. The build fails if a root-relative or localhost URL is found, or if a file
the pages load is missing.

    python scripts/build_pages.py [--out build/pages]
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
OUT = ROOT / "build" / "pages"
VIDEO = ROOT / "build" / "demo" / "vericlaim-demo.mp4"   # made by `scripts/record_demo_video.py`; never committed to the working branch
VIDEO_LINK = ('<a class="demo-video" href="media/vericlaim-demo.mp4">Watch the 2-min demo</a>\n'
              '<style>.demo-video{display:none;position:fixed;z-index:60;top:1.15rem;left:50%;transform:translateX(-50%);padding:.45rem .9rem;'
              'border:1px solid rgba(255,255,255,.28);border-radius:999px;background:rgba(10,12,18,.7);color:#f3f4f6;font:500 .85rem/1 Geist,system-ui,sans-serif;'
              'text-decoration:none;backdrop-filter:blur(6px)}.on-landing .demo-video{display:block}.demo-video:hover{background:#f3f4f6;color:#0b0d12}</style>')
MARKER = '<meta name="vericlaim-mode" content="static">'
BANNER = re.compile(r"<script>\s*if \(location\.protocol === \"file:\"\).*?</script>\s*", re.DOTALL)
TEXT = {".html", ".js", ".css", ".json", ".mjs"}
# a URL that would break under /<repo-name>/ or reach a local server
BAD = [re.compile(p) for p in (r"""(?:src|href)=["']/(?!/)""", r"""fetch\(["'`]/""", r"""url\(["']?/(?!/)""", r"localhost", r"127\.0\.0\.1",
                               r"""(?:import|from)\s*["']/""")]


def build(out: Path = OUT) -> Path:
    """Copy `web/` to `out`, make it static, check it, and return `out`."""
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(WEB, out, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    index = out / "index.html"
    html = BANNER.sub("", index.read_text(encoding="utf-8"), count=1)
    index.write_text(html.replace("<head>", f"<head>\n{MARKER}", 1), encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    if VIDEO.is_file():   # the walkthrough ships with the site only: a link on the landing, the file under media/
        (out / "media").mkdir()
        shutil.copy2(VIDEO, out / "media" / VIDEO.name)
        html = index.read_text(encoding="utf-8")
        index.write_text(html.replace("<body>", "<body>\n" + VIDEO_LINK, 1), encoding="utf-8")
    problems = check(out)
    if problems:
        raise SystemExit("static site check failed:\n  " + "\n  ".join(problems))
    return out


def check(site: Path) -> list[str]:
    """Problems that would break the site under a sub-path: root-relative or local URLs, missing files."""
    problems = []
    for path in sorted(p for p in site.rglob("*") if p.is_file() and p.suffix in TEXT):
        text = path.read_text(encoding="utf-8", errors="replace")
        for pattern in BAD:
            match = pattern.search(text)
            if match:
                problems.append(f"{path.relative_to(site).as_posix()}: {match.group(0)!r} matches {pattern.pattern!r}")
    html = (site / "index.html").read_text(encoding="utf-8")
    for ref in re.findall(r"""(?:src|href)=["']([^"'#:]+?)["']""", html):
        if not (site / ref).exists():
            problems.append(f"index.html loads a missing file: {ref}")
    for required in ("data/data.js", "data/attack_replay.json", ".nojekyll", "vendor/three/three.module.js"):
        if not (site / required).exists():
            problems.append(f"missing {required}")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args(argv)
    out = build(args.out)
    size = sum(p.stat().st_size for p in out.rglob("*") if p.is_file()) / 1e6
    print(f"static site written to {out} ({size:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
