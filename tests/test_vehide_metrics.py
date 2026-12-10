"""The VehiDE experiment (D60): the committed metrics are consistent, and the test split is a separate source."""
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPORT = json.loads((ROOT / "reports" / "vehide_metrics.json").read_text(encoding="utf-8"))
YOLO = ROOT / "data" / "vehide" / "yolo"


def test_report_has_the_test_metrics_per_class_and_the_latency():
    test = REPORT["test"]
    assert REPORT["dataset"]["split_images"] == {"train": 300, "val": 50, "test": 50}
    assert test["images_in_split"] == 50 and 45 <= test["images_evaluated"] <= 50
    assert 0 <= test["map50_95"] <= test["map50"] <= 1
    assert set(test["per_class"]) == set(REPORT["dataset"]["classes"]) and len(test["per_class"]) == 7
    assert all(0 <= v <= 1 for c in test["per_class"].values() for v in c.values())
    assert REPORT["latency_cpu"]["mean_ms"] > 0 and REPORT["latency_cpu"]["p95_ms"] >= REPORT["latency_cpu"]["mean_ms"] * 0.5
    assert "val_not_independent" in REPORT  # the val split is shown, and labelled as not independent


def test_the_report_holds_no_image_name_and_no_personal_data():
    text = json.dumps(REPORT)
    assert ".jpg" not in text and "@" not in text and "/home/" not in text


@pytest.mark.skipif(not YOLO.is_dir(), reason="data/vehide is local and git-ignored")
def test_no_test_image_was_used_for_training_or_validation():
    names = {s: {p.name for p in (YOLO / "images" / s).glob("*")} for s in ("train", "val", "test")}
    assert not names["test"] & (names["train"] | names["val"]) and not names["train"] & names["val"]
    assert [len(v) for v in names.values()] == [300, 50, 50]


def test_vehide_images_and_weights_stay_out_of_git():
    ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "data/vehide/*" in ignored and "*.pt" in ignored
