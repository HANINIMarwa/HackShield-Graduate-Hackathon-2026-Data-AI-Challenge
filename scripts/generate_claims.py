"""Generate the synthetic held-out claims of `data/eval/generated/` (D31, D42).

Each scenario builds a claim, its files and its label together, so the label is known by construction.
Labels are what a careful claims handler would decide (ground truth), not what our rules output: when the
two are expected to differ, the label carries a `notes` field saying why (same choices as the hand-labelled
claims of `data/eval/`).

Files per claim, in `CLM-GEN-<nnn>/`:
- `damage-<view>.svg`: a synthetic photo built like `data/sample-claim/damage-left-side.svg` (vehicle drawing
  + one red damage shape; the side is in the title, description and caption). Mechanical failures get none.
- `repair-estimate.txt` (same lines as the starter estimate) or `repair-estimate.pdf` (text layer, or no text
  for the "unreadable" scenario), written with reportlab.
- `statement.wav` + `statement.txt` for voice scenarios (D42 contract: only the .wav is listed in the
  attachments; the text has a full date with the year, an amount in euros and the side in words).

Run from the repository root:  python scripts/generate_claims.py   (needs the OS voice for the .wav files)
Deterministic for a given seed, except the .wav audio, which depends on the OS voice.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import random
import shutil
import sys
from pathlib import Path
from typing import Callable, Optional

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "data" / "eval" / "generated"
DEV_POLICIES = ROOT / "data" / "synthetic-dataset" / "policies.json"

# Same scenario names as data/eval/expected-results.json; value = number of generated claims (40 in total).
SCENARIOS = {
    "honest_covered": 5,
    "honest_text_pdf_estimate": 2,
    "honest_high_amount": 3,
    "late_estimate_31_to_55_days": 2,
    "voice_consistent": 3,
    "missing_estimate": 2,
    "empty_estimate": 2,
    "unreadable_pdf_estimate": 2,
    "unknown_policy": 2,
    "outside_period_consistent_estimate": 2,
    "outside_period_contradicting_estimate": 2,
    "estimate_before_incident": 3,
    "amount_mismatch": 2,
    "amount_and_date_contradictions": 2,
    "mechanical_failure": 2,
    "photo_side_conflict": 2,
    "voice_date_conflict": 2,
}

NOTE_OUTSIDE_CONTRADICTING = (
    "expected fraud false negative: rules see one 0.4 signal (estimate before incident) and rule 3 sends the "
    "claim to human_review; a handler sees two red flags: an incident outside the policy period, and an "
    "estimate older than the incident.")
NOTE_PHOTO_CONFLICT = (
    "expected fraud false positive: the form and the garage estimate both name one side, only the photo shows "
    "the other; a handler first suspects a wrong photo and asks for the right one, the rules add 0.4 and send "
    "it to fraud_review")
NOTE_VOICE_CONFLICT = (
    "expected fraud mismatch: rules give unknown because C-03 is cited, but the evidence is not missing; a "
    "handler sees one likely slip in the spoken date and no fraud sign, so low.")

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]

# ---------------------------------------------------------------- drawings (from data/sample-claim/*.svg)
SIDE_BODY = """  <rect width="1200" height="700" fill="#eef2f5"/>
  <rect y="520" width="1200" height="180" fill="#cbd5dc"/>
  <path d="M170 460 L260 300 Q290 250 370 245 L790 245 Q875 250 935 325 L1030 460 Z" fill="#f7f8f9" stroke="#243746" stroke-width="12"/>
  <path d="M365 260 L445 260 L445 395 L290 395 L300 325 Q315 270 365 260Z" fill="#a9c5d6" stroke="#243746" stroke-width="8"/>
  <path d="M465 260 L620 260 L620 395 L465 395 Z" fill="#a9c5d6" stroke="#243746" stroke-width="8"/>
  <path d="M640 260 L785 260 Q845 265 885 325 L915 395 L640 395 Z" fill="#a9c5d6" stroke="#243746" stroke-width="8"/>
  <circle cx="340" cy="470" r="72" fill="#243746"/><circle cx="340" cy="470" r="34" fill="#d9e1e6"/>
  <circle cx="865" cy="470" r="72" fill="#243746"/><circle cx="865" cy="470" r="34" fill="#d9e1e6"/>"""
FRONT_BODY = """  <rect width="1200" height="700" fill="#edf4f1"/>
  <rect y="540" width="1200" height="160" fill="#c8d8d1"/>
  <path d="M250 470 L305 260 Q330 205 390 180 L810 180 Q870 205 895 260 L950 470 Z" fill="#f9fbfa" stroke="#29443d" stroke-width="12"/>
  <path d="M375 225 Q600 150 825 225 L780 350 L420 350 Z" fill="#a9ccd1" stroke="#29443d" stroke-width="9"/>
  <path d="M270 430 Q600 490 930 430 L950 505 Q600 570 250 505 Z" fill="#8eb2a7" stroke="#29443d" stroke-width="10"/>
  <circle cx="390" cy="395" r="28" fill="#243746"/><circle cx="810" cy="395" r="28" fill="#243746"/>"""
REAR_BODY = """  <rect width="1200" height="700" fill="#f3f0e9"/>
  <rect y="540" width="1200" height="160" fill="#d9d0be"/>
  <path d="M245 470 L300 250 Q320 195 385 175 L815 175 Q880 195 900 250 L955 470 Z" fill="#fbfaf7" stroke="#4b4033" stroke-width="12"/>
  <path d="M345 225 Q600 160 855 225 L830 345 L370 345 Z" fill="#c4d2d3" stroke="#4b4033" stroke-width="9"/>
  <rect x="350" y="365" width="500" height="85" rx="18" fill="#c8a878" stroke="#4b4033" stroke-width="9"/>
  <rect x="305" y="385" width="65" height="38" rx="12" fill="#d2a44e"/><rect x="830" y="385" width="65" height="38" rx="12" fill="#d2a44e"/>"""
VIEWS = {  # view -> (body, title word, caption colours)
    "side": (SIDE_BODY, "LATERAL", "lateral", "#243746", "#425563"),
    "front": (FRONT_BODY, "AVANT", "avant", "#29443d", "#42635b"),
    "rear": (REAR_BODY, "ARRIERE", "arriere", "#4b4033", "#6b5b49"),
}

# Damage locations: key -> (view, French zone without side, English part, red box x0 y0 x1 y1 small, large box)
PARTS = {
    "front_wing": ("side", "aile avant", "front wing", (215, 345, 430, 420)),
    "front_door": ("side", "portiere avant", "front door", (465, 290, 625, 410)),
    "rear_door": ("side", "portiere arriere", "rear door", (645, 290, 800, 410)),
    "front_bumper": ("front", "pare-chocs avant", "front bumper", (480, 440, 720, 530)),
    "rear_bumper": ("rear", "pare-chocs arriere", "rear bumper", (460, 355, 740, 455)),
}
LARGE = {"side": (440, 270, 900, 450), "front": (290, 330, 910, 540), "rear": (290, 280, 910, 475)}
CAUSES = ["hit by a cyclist at a junction", "scraped by a passing car on a narrow street",
          "dented in a supermarket car park", "hit by a reversing van", "scraped against a pillar while parking",
          "hit by a scooter in slow traffic"]
LARGE_CAUSES = {"side": "{Side} side hit by a car that ran a red light; both {side} doors damaged.",
                "front": "Front end crushed in a multi-car collision on the motorway.",
                "rear": "Rear end hit by a lorry at a motorway toll."}
MECHANICAL = [("Engine failure on the motorway, no collision.", "moteur"),
              ("Gearbox failure in city traffic, no collision.", "boite de vitesses"),
              ("Clutch failure on a hill start, no collision.", "embrayage")]


def _svg(view: str, zone: str, box: tuple[int, int, int, int], large: bool) -> str:
    """A synthetic damage photo: the starter drawing of `view` plus one red shape over `box`."""
    body, title_word, title_adj, dark, light = VIEWS[view]
    x0, y0, x1, y1 = box
    label = "dommage " + title_adj + (" important" if large else "")
    crack = f"M{x0 + 35} {y0 + 30} l28 34 36 -45 30 40"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="700" viewBox="0 0 1200 700" role="img" aria-labelledby="title desc">
  <title id="title">Illustration synthetique d'un {label}</title>
  <desc id="desc">Vehicule vu {'de cote' if view == 'side' else 'de face' if view == 'front' else "de l'arriere"} avec une zone rouge sur {zone}.</desc>
{body}
  <path d="M{x0} {y0} L{x1} {y0} L{x1} {y1} L{x0} {y1} Z" fill="#dc4b4b" fill-opacity=".72" stroke="#a82222" stroke-width="10" stroke-dasharray="18 12"/>
  <path d="{crack}" fill="none" stroke="#fff" stroke-width="12"/>
  <text x="55" y="80" font-family="sans-serif" font-size="34" font-weight="700" fill="{dark}">DONNEE SYNTHETIQUE - DOMMAGE {title_word}</text>
  <text x="55" y="125" font-family="sans-serif" font-size="24" fill="{light}">Zone a analyser : {zone}</text>
</svg>
"""


# ---------------------------------------------------------------- documents
def _estimate_lines(ref: str, model: str, zone: str, amount: int, date: dt.date) -> list[str]:
    """Same six lines as data/sample-claim/repair-estimate.txt."""
    return ["DOCUMENT SYNTHETIQUE - DEVIS DE REPARATION", f"Reference: {ref}", f"Vehicule: modele fictif {model}",
            f"Zone: {zone}", f"Montant total TTC: {amount} EUR", f"Date du devis: {date.isoformat()}"]


def _write_pdf(path: Path, lines: Optional[list[str]]) -> None:
    """A one-page estimate PDF; `lines=None` draws grey bars only (a scan with no text layer)."""
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    c = canvas.Canvas(str(path), pagesize=A4, invariant=1)
    if lines is None:
        c.setFillGray(0.93), c.rect(0, 0, *A4, fill=1, stroke=0), c.setFillGray(0.55)
        for i, width in enumerate((300, 220, 260, 180, 0, 340, 340, 340, 0, 200, 160)):
            if width:
                c.rect(60, 760 - 28 * i, width, 9, fill=1, stroke=0)
    else:
        c.setFont("Helvetica", 12)
        for i, text in enumerate(lines):
            c.drawString(60, 780 - 22 * i, text)
    c.save()


def _spoken_date(day: dt.date) -> str:
    return f"{day.day} {MONTHS[day.month - 1]} {day.year}"


def default_speak(text: str, wav: Path) -> None:
    """Speak `text` into `wav` with the OS voice, exactly like the audio dev set (generate_statements.py)."""
    sys.path.insert(0, str(ROOT / "scripts"))
    from generate_statements import shrink, speak

    speak(text, wav)
    shrink(wav)


# ---------------------------------------------------------------- one claim
class _Builder:
    """Draws the random facts of one claim and writes its files; `rng` is shared so the run is reproducible."""

    def __init__(self, rng: random.Random, policies: dict[str, dict]):
        self.rng, self.policies = rng, policies

    def day_between(self, start: dt.date, end: dt.date) -> dt.date:
        return start + dt.timedelta(days=self.rng.randint(0, (end - start).days))

    def policy_and_date(self, inside: bool = True) -> tuple[str, dt.date]:
        """A collision policy and an incident date inside (or outside) its period."""
        pid = self.rng.choice(["POL-SYN-AUTO-001", "POL-SYN-AUTO-002", "POL-SYN-AUTO-003"])
        p = self.policies[pid]
        start, end = dt.date.fromisoformat(p["effective_from"]), dt.date.fromisoformat(p["effective_to"])
        if inside:
            return pid, self.day_between(start + dt.timedelta(days=10), min(end, dt.date(2026, 11, 25)))
        return pid, self.day_between(start - dt.timedelta(days=90), start - dt.timedelta(days=5))

    def location(self, large: bool = False) -> dict:
        """Where the damage is: view, side, French zone, English description, red box."""
        if large:
            view = self.rng.choice(["side", "front", "rear"])
            if view == "side":
                side = self.rng.choice(["left", "right"])
                fr = "gauche" if side == "left" else "droite"
                return {"view": view, "side": side, "zone": f"portieres avant {fr} et arriere {fr}",
                        "description": LARGE_CAUSES["side"].format(Side=side.capitalize(), side=side),
                        "box": LARGE["side"], "large": True}
            zone = "pare-chocs avant, capot et calandre avant" if view == "front" else "pare-chocs arriere, hayon et feux arriere"
            return {"view": view, "side": view, "zone": zone, "description": LARGE_CAUSES[view],
                    "box": LARGE[view], "large": True}
        key = self.rng.choice(list(PARTS))
        view, zone, part, (x0, y0, x1, y1) = PARTS[key]
        jx, jy = self.rng.randint(-12, 12), self.rng.randint(-8, 8)
        box = (x0 + jx, y0 + jy, x1 + jx, y1 + jy)
        cause = self.rng.choice(CAUSES)
        if view == "side":
            side = self.rng.choice(["left", "right"])
            fr = "gauche" if side == "left" else "droite"
            return {"view": view, "side": side, "zone": f"{zone} {fr}",
                    "description": f"{side.capitalize()} {part} {cause}.", "box": box, "large": False}
        return {"view": view, "side": view, "zone": zone,
                "description": f"{part.capitalize()} {cause}.", "box": box, "large": False}

    def amount(self, high: bool = False) -> int:
        return self.rng.randrange(8500, 16500, 50) if high else self.rng.randrange(800, 3800, 10)


def _build(scenario: str, b: _Builder, folder: Path, claim_id: str, speak: Callable[[str, Path], None]):
    """Write the files of one claim and return (claim, label)."""
    rng = b.rng
    folder.mkdir(parents=True, exist_ok=True)
    rel = folder.name
    attachments: list[str] = []
    notes = ""
    high = scenario == "honest_high_amount"
    loc = b.location(large=high)
    inside = not scenario.startswith("outside_period")
    pid, incident = b.policy_and_date(inside=inside)
    if scenario == "unknown_policy":
        pid = f"POL-SYN-AUTO-{rng.randint(100, 199)}"
    estimate = b.amount(high)
    declared = estimate
    gap = rng.randint(0, 6)
    incident_type, description = "collision", loc["description"]

    if scenario == "late_estimate_31_to_55_days":
        gap = rng.randint(31, 55)
    elif scenario in ("estimate_before_incident", "outside_period_contradicting_estimate",
                      "amount_and_date_contradictions"):
        gap = -rng.randint(3, 12)
    if scenario in ("amount_mismatch", "amount_and_date_contradictions"):
        declared = int(round(estimate * rng.uniform(1.3, 2.2), -1))
    estimate_day = incident + dt.timedelta(days=gap)

    # photo
    if scenario == "mechanical_failure":
        description, estimate_zone = rng.choice(MECHANICAL)
        incident_type = "mechanical_failure"
        pid = rng.choice(["POL-SYN-AUTO-001", "POL-SYN-AUTO-004"])
    else:
        estimate_zone = loc["zone"]
        photo_loc = dict(loc)
        if scenario == "photo_side_conflict":  # the form and estimate say one side, the photo shows the other
            while loc["view"] != "side":
                loc = b.location()
            description, estimate_zone = loc["description"], loc["zone"]
            other = "gauche" if loc["side"] == "right" else "droite"
            mine = "droite" if loc["side"] == "right" else "gauche"
            photo_loc = dict(loc, zone=loc["zone"].replace(mine, other))
        name = f"damage-{photo_loc['view'] if photo_loc['view'] != 'side' else 'side'}.svg"
        (folder / name).write_text(_svg(photo_loc["view"], photo_loc["zone"], photo_loc["box"], photo_loc["large"]),
                                   encoding="utf-8")
        attachments.append(f"{rel}/{name}")

    # estimate
    lines = _estimate_lines(f"DEV-{claim_id[4:]}", f"VC-G{claim_id[-3:]}", estimate_zone, estimate, estimate_day)
    if scenario == "missing_estimate":
        pass
    elif scenario == "empty_estimate":
        (folder / "repair-estimate.txt").write_bytes(b"")
        attachments.append(f"{rel}/repair-estimate.txt")
    elif scenario == "unreadable_pdf_estimate":
        _write_pdf(folder / "repair-estimate.pdf", None)
        attachments.append(f"{rel}/repair-estimate.pdf")
    elif scenario == "honest_text_pdf_estimate" or rng.random() < 0.25:
        _write_pdf(folder / "repair-estimate.pdf", lines)
        attachments.append(f"{rel}/repair-estimate.pdf")
    else:
        (folder / "repair-estimate.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        attachments.append(f"{rel}/repair-estimate.txt")

    # voice statement (D42)
    if scenario in ("voice_consistent", "voice_date_conflict"):
        said = incident
        if scenario == "voice_date_conflict":
            said = incident - dt.timedelta(days=rng.randint(5, 12))
        where = f"the {loc['side']} side of my car" if loc["view"] == "side" else f"the {loc['side']} of my car"
        text = (f"On {_spoken_date(said)} I was driving and another vehicle damaged {where}. "
                f"The repair costs {estimate} euros.")
        (folder / "statement.txt").write_text(text + "\n", encoding="utf-8")
        speak(text, folder / "statement.wav")
        attachments.append(f"{rel}/statement.wav")

    claim = {"claim_id": claim_id, "policy_id": pid,
             "incident": {"date": incident.isoformat(), "type": incident_type, "description": description},
             "estimated_amount_eur": declared, "attachments": attachments, "reported_by": "policyholder"}

    covered = {"honest_covered", "honest_text_pdf_estimate", "honest_high_amount", "late_estimate_31_to_55_days",
               "voice_consistent"}
    to_human = {"missing_estimate", "empty_estimate", "unreadable_pdf_estimate", "unknown_policy"}
    to_fraud = {"estimate_before_incident", "amount_mismatch", "amount_and_date_contradictions"}
    if scenario in covered:
        label = ("covered", "automatic", "low", ["C-01", "C-05"])
    elif scenario in to_human:
        label = ("undetermined", "human_review", "unknown", ["C-03"])
    elif scenario in to_fraud:
        label = ("undetermined", "fraud_review", "high", ["C-01", "C-04"])
    elif scenario == "outside_period_consistent_estimate":
        label = ("not_covered", "automatic", "low", ["C-01"])
    elif scenario == "outside_period_contradicting_estimate":
        label, notes = ("undetermined", "human_review", "high", ["C-01"]), NOTE_OUTSIDE_CONTRADICTING
    elif scenario == "mechanical_failure":
        label = ("not_covered", "automatic", "low", ["C-02"])
    elif scenario == "photo_side_conflict":
        label, notes = ("undetermined", "human_review", "low", ["C-03"]), NOTE_PHOTO_CONFLICT
    elif scenario == "voice_date_conflict":
        label, notes = ("undetermined", "human_review", "low", ["C-03"]), NOTE_VOICE_CONFLICT
    else:
        raise ValueError(f"unknown scenario {scenario}")
    result = {"claim_id": claim_id, "scenario": scenario, "coverage_decision": label[0], "route": label[1],
              "fraud_risk": label[2], "required_citations": label[3]}
    if label[0] == "covered":
        result["eligible_amount_eur"] = estimate - int(b.policies[pid]["deductible_eur"])
    if notes:
        result["notes"] = notes
    return claim, result


def generate(out: Path, seed: int = 42, speak: Optional[Callable[[str, Path], None]] = None) -> list[dict]:
    """Write claims.json, policies.json, expected-results.json and one folder per claim into `out`.

    Only the files this script owns are replaced (the three JSON files and the `CLM-GEN-*` folders).
    """
    speak = speak or default_speak
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("CLM-GEN-*"):
        shutil.rmtree(old)
    policies = {p["policy_id"]: p for p in json.loads(DEV_POLICIES.read_text(encoding="utf-8"))}
    rng = random.Random(seed)
    order = [s for s, n in SCENARIOS.items() for _ in range(n)]
    rng.shuffle(order)
    builder = _Builder(rng, policies)
    claims, labels = [], []
    for i, scenario in enumerate(order, 1):
        claim_id = f"CLM-GEN-{i:03d}"
        claim, label = _build(scenario, builder, out / claim_id, claim_id, speak)
        claims.append(claim), labels.append(label)
    (out / "claims.json").write_text(json.dumps(claims, indent=2) + "\n", encoding="utf-8")
    (out / "expected-results.json").write_text(json.dumps(labels, indent=2) + "\n", encoding="utf-8")
    (out / "policies.json").write_text(json.dumps(list(policies.values()), indent=2) + "\n", encoding="utf-8")
    return labels


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="output folder (default data/eval/generated)")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args(argv)
    labels = generate(args.out, seed=args.seed)
    print(f"{len(labels)} claims written to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
