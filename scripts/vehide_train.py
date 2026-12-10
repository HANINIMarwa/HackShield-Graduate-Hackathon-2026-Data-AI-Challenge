"""Optional vision experiment: fine-tune YOLOv8n on the VehiDE sample on CPU (needs requirements-vision.txt).

    python scripts/vehide_train.py --hours 1.5

Writes runs to `data/vehide/runs/` (git-ignored). The test split is never used here: only train and val.
"""
from __future__ import annotations

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "vehide" / "yolo" / "vehide.yaml"
RUNS = ROOT / "data" / "vehide" / "runs"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--hours", type=float, default=1.5, help="hard time cap (ultralytics stops and keeps the best weights)")
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args(argv)
    from ultralytics import YOLO  # noqa: PLC0415 - optional dependency (AGPL-3.0)

    model = YOLO("yolov8n.pt")
    model.train(data=str(DATA), epochs=args.epochs, time=args.hours, imgsz=args.imgsz, batch=args.batch, device="cpu",
                workers=args.workers, seed=42, deterministic=True, project=str(RUNS), name="yolov8n-vehide", exist_ok=True,
                patience=20, plots=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
