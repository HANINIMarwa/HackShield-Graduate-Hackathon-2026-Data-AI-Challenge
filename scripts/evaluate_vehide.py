"""Evaluate the VehiDE YOLOv8n detector (D60) on the 50 TEST images, once, and write `reports/vehide_metrics.json`.

The test split was never used for training, early stopping or any choice (train and val only). Reports mAP50, mAP50-95,
precision and recall overall and per class, and the time per image on this CPU (single image, preprocessing and NMS included).
The val split (used by the trainer to keep the best epoch) is reported next to it, clearly marked as not independent.
No image is written or shipped: VehiDE photos carry a burned-in overlay with an assessor's e-mail address and a licence-plate
number, so only numbers leave this script.

    python scripts/evaluate_vehide.py            # needs requirements-vision.txt and the trained weights
"""
from __future__ import annotations

import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
DATA = ROOT / "data" / "vehide"
YAML = DATA / "yolo" / "vehide.yaml"
WEIGHTS = DATA / "runs" / "yolov8n-vehide" / "weights" / "best.pt"
OUT = ROOT / "reports" / "vehide_metrics.json"
sizes = {s: len(list((DATA / "yolo" / "images" / s).glob("*"))) for s in ("train", "val", "test")}


def readable(split: str) -> int:
    """Images of a split that open completely: the trainer's loader skips a truncated file, so does the count."""
    from PIL import Image

    count = 0
    for path in (DATA / "yolo" / "images" / split).glob("*"):
        try:
            with Image.open(path) as image:
                image.load()
            count += 1
        except OSError:
            pass
    return count


def split_metrics(model, split: str) -> dict:
    """mAP and per-class precision / recall of one split."""
    metrics = model.val(data=str(YAML), split=split, device="cpu", imgsz=640, batch=8, plots=False, verbose=False, workers=2)
    box = metrics.box
    names = metrics.names
    per_class = {}
    for i, cls in enumerate(box.ap_class_index):
        per_class[names[int(cls)]] = {"precision": round(float(box.p[i]), 3), "recall": round(float(box.r[i]), 3),
                                      "ap50": round(float(box.ap50[i]), 3), "ap50_95": round(float(box.ap[i]), 3)}
    return {"images_in_split": sizes[split], "images_evaluated": readable(split), "map50": round(float(box.map50), 3), "map50_95": round(float(box.map), 3),
            "precision": round(float(box.mp), 3), "recall": round(float(box.mr), 3), "per_class": per_class}


def latency(model, images: list[Path]) -> dict:
    """Seconds per image, one image at a time, on CPU (the first call, which warms up the model, is not counted)."""
    model.predict(str(images[0]), device="cpu", verbose=False)
    times = []
    for image in images:
        start = time.perf_counter()
        model.predict(str(image), device="cpu", verbose=False)
        times.append((time.perf_counter() - start) * 1000)
    times.sort()
    return {"images": len(times), "mean_ms": round(statistics.fmean(times), 1), "p95_ms": round(times[int(0.95 * (len(times) - 1))], 1),
            "max_ms": round(times[-1], 1)}


def main() -> int:
    from ultralytics import YOLO

    model = YOLO(str(WEIGHTS))
    images = sorted((DATA / "yolo" / "images" / "test").glob("*.jpg"))
    epochs = sum(1 for _ in (DATA / "runs" / "yolov8n-vehide" / "results.csv").open(encoding="utf-8")) - 1
    report = {
        "note": "YOLOv8n fine-tuned on a 300-image VehiDE sample (CPU, 1.5 h cap). Test = 50 images from the official validation "
                "annotations, never used for training or any choice. Experimental, off by default (D60).",
        "dataset": {"source": "VehiDE (Kaggle, Apache-2.0 as stated on its page)", "split_images": sizes, "epochs_trained": epochs,
                    "classes": {"be_den": "broken lamp", "mat_bo_phan": "missing part", "mop_lom": "dent", "rach": "tear",
                                "thung": "hole", "tray_son": "scratch", "vo_kinh": "broken glass"}},
        "test": split_metrics(model, "test"),
        "val_not_independent": split_metrics(model, "val"),
        "latency_cpu": latency(model, images),
    }
    OUT.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("test", "latency_cpu")}, indent=1)[:2500])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
