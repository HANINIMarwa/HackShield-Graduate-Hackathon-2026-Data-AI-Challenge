"""Optional vision experiment: sample VehiDE, convert its VIA polygons to YOLO boxes and write the dataset files.

Reads the full dataset extracted in `data/vehide/full/` (git-ignored) and writes `data/vehide/yolo/` (git-ignored):
images/{train,val,test}, labels/{train,val,test} and `vehide.yaml`. Train and val are sampled from the official
train annotations, test from the official validation annotations, so the test set is a disjoint source that is
never used for tuning. Seed 42.

    python scripts/vehide_prepare.py --train 300 --val 50 --test 50
"""
from __future__ import annotations

import argparse
import json
import random
import shutil
from collections import Counter
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
FULL = ROOT / "data" / "vehide" / "full"
OUT = ROOT / "data" / "vehide" / "yolo"
SEED = 42


def load_annotations(path: Path) -> dict[str, list[dict]]:
    """VIA file -> `{image name: [regions]}`; only images with at least one region are kept."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return {name: entry["regions"] for name, entry in data.items() if entry.get("regions")}


def yolo_line(region: dict, class_ids: dict[str, int], width: int, height: int) -> str:
    """One YOLO detection line (class, x centre, y centre, width, height; all in 0-1) from a VIA polygon."""
    x0, x1, y0, y1 = min(region["all_x"]), max(region["all_x"]), min(region["all_y"]), max(region["all_y"])
    x0, x1, y0, y1 = max(x0, 0), min(x1, width), max(y0, 0), min(y1, height)
    return f"{class_ids[region['class']]} {(x0 + x1) / 2 / width:.6f} {(y0 + y1) / 2 / height:.6f} {(x1 - x0) / width:.6f} {(y1 - y0) / height:.6f}"


def write_split(split: str, names: list[str], annos: dict, images_dir: Path, class_ids: dict[str, int], out: Path) -> int:
    """Copy the images of one split and write their label files; return the number of boxes."""
    (out / "images" / split).mkdir(parents=True, exist_ok=True)
    (out / "labels" / split).mkdir(parents=True, exist_ok=True)
    boxes = 0
    for name in names:
        src = images_dir / name
        with Image.open(src) as im:
            width, height = im.size
        lines = [yolo_line(r, class_ids, width, height) for r in annos[name]]
        shutil.copyfile(src, out / "images" / split / name)
        (out / "labels" / split / (Path(name).stem + ".txt")).write_text("\n".join(lines) + "\n", encoding="utf-8")
        boxes += len(lines)
    return boxes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--train", type=int, default=300)
    parser.add_argument("--val", type=int, default=50)
    parser.add_argument("--test", type=int, default=50)
    args = parser.parse_args(argv)
    train_annos = load_annotations(FULL / "0Train_via_annos.json")
    test_annos = load_annotations(FULL / "0Val_via_annos.json")
    classes = sorted({r["class"] for rs in (*train_annos.values(), *test_annos.values()) for r in rs})
    class_ids = {c: i for i, c in enumerate(classes)}
    rng = random.Random(SEED)
    train_pool = sorted(n for n in train_annos if (FULL / "image" / "image" / n).is_file())
    test_pool = sorted(n for n in test_annos if (FULL / "validation" / "validation" / n).is_file())
    picked = rng.sample(train_pool, args.train + args.val)
    test_names = rng.sample(test_pool, args.test)
    if OUT.exists():
        shutil.rmtree(OUT)
    sizes = {}
    sizes["train"] = write_split("train", picked[:args.train], train_annos, FULL / "image" / "image", class_ids, OUT)
    sizes["val"] = write_split("val", picked[args.train:], train_annos, FULL / "image" / "image", class_ids, OUT)
    sizes["test"] = write_split("test", test_names, test_annos, FULL / "validation" / "validation", class_ids, OUT)
    names = "\n".join(f"  {i}: {c}" for c, i in class_ids.items())
    (OUT / "vehide.yaml").write_text(f"path: {OUT.as_posix()}\ntrain: images/train\nval: images/val\ntest: images/test\nnames:\n{names}\n", encoding="utf-8")
    counts = Counter(r["class"] for rs in (train_annos[n] for n in picked) for r in rs)
    print(json.dumps({"classes": class_ids, "images": {"train": args.train, "val": args.val, "test": args.test},
                      "boxes": sizes, "train_val_class_counts": counts}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
