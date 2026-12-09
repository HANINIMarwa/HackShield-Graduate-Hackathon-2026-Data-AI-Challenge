"""Export the data of the static web demo (`web/`) into `web/data/`.

The page shows only what the pipeline and the evaluation already wrote; nothing is recomputed in JavaScript.
- claims: `results/<id>.json` copied unchanged when it exists (else the same pipeline output), plus what the
  Streamlit portal also shows: the counterfactual, the evidence graph with the raw source lines, the letter draft;
- `reports/metrics.json` and `reports/robustness.json` copied unchanged, and the figures they come with;
- the "Known limits" of docs/decisions.md.
Everything goes into `web/data/vericlaim.json` and `web/data/data.js` (the same object, so the page also works when
`index.html` is opened from disk, where browsers block reading JSON files).
File references keep only repository-relative names: no absolute path leaves this script.

Usage (from the repository root):  python scripts/export_web_data.py
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from vericlaim.cases import known_limits, load_cases, source_roots  # noqa: E402
from vericlaim.evidence_graph import build_graph  # noqa: E402
from vericlaim.letter import draft_letter  # noqa: E402
from vericlaim.models import Decision, EvidenceStore  # noqa: E402
from vericlaim.pipeline import DISCLAIMER  # noqa: E402

RESULTS, REPORTS, OUT = ROOT / "results", ROOT / "reports", ROOT / "web" / "data"


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def claim_entry(case: dict[str, Any]) -> dict[str, Any]:
    """One claim for the page: the saved result (or the fresh one) plus graph, counterfactual and letter."""
    saved = RESULTS / f"{case['claim_id']}.json"
    fresh = {k: v for k, v in case.items() if k != "counterfactual"}
    entry = _read(saved) if saved.is_file() else fresh
    if entry["decision"] != fresh["decision"]:  # a stale saved result: show the current pipeline output instead
        print(f"warning: {saved.name} differs from the current pipeline output; exporting the current one")
        entry = fresh
    entry["result_file"] = f"results/{saved.name}" if entry is not fresh else None
    entry["counterfactual"] = case["counterfactual"]
    entry["graph"] = build_graph(entry, source_roots())
    entry["letter"] = draft_letter(Decision.model_validate(entry["decision"]),
                                   EvidenceStore.model_validate(entry["evidence_store"]))
    return entry


def export(out: Path = OUT) -> dict[str, Any]:
    """Write `vericlaim.json`, `data.js` and the figures into `out`; return the exported object."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    cases = load_cases()
    figures = []
    for fig in sorted(REPORTS.glob("fig_*.png")):
        (out / "figures").mkdir(exist_ok=True)
        shutil.copyfile(fig, out / "figures" / fig.name)
        figures.append(f"figures/{fig.name}")
    data = {
        "disclaimer": DISCLAIMER,
        "claims": [claim_entry(case) for case in cases.values()],
        "metrics": _read(REPORTS / "metrics.json") if (REPORTS / "metrics.json").is_file() else None,
        "robustness": _read(REPORTS / "robustness.json") if (REPORTS / "robustness.json").is_file() else None,
        "figures": figures,
        "known_limits": known_limits(),
    }
    text = json.dumps(data, ensure_ascii=False, indent=1)
    (out / "vericlaim.json").write_text(text + "\n", encoding="utf-8")
    (out / "data.js").write_text(f"window.VERICLAIM_DATA = {text};\n", encoding="utf-8")
    return data


def main() -> None:
    data = export()
    print(f"web/data: {len(data['claims'])} claims, {len(data['figures'])} figures, "
          f"metrics groups {data['metrics']['groups_run'] if data['metrics'] else 'none'}, "
          f"robustness {'yes' if data['robustness'] else 'no'}")


if __name__ == "__main__":
    main()
