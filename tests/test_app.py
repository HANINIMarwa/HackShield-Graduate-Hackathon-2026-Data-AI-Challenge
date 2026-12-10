"""Tests for the Streamlit screens (app/ and src/vericlaim/portal_ui.py), run headless with AppTest."""
import importlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from vericlaim.cases import load_cases, load_portal_cases, needs_review
from vericlaim.pipeline import DISCLAIMER
from vericlaim.portal_ui import DB_ENV, SELECTED
from vericlaim.review_store import latest_review

ROOT = Path(__file__).resolve().parents[1]
HOME, CLAIM_PAGE = str(ROOT / "app" / "streamlit_app.py"), str(ROOT / "app" / "pages" / "claim_file.py")


@pytest.fixture
def db(tmp_path, monkeypatch):
    path = tmp_path / "reviews.sqlite"
    monkeypatch.setenv(DB_ENV, str(path))
    return path


def _claim_page(claim_id: str, db) -> AppTest:
    at = AppTest.from_file(CLAIM_PAGE, default_timeout=30)
    at.session_state[SELECTED] = claim_id
    return at.run()


def _texts(at: AppTest) -> str:
    parts = [e.value for e in at.markdown] + [e.value for e in at.info] + [e.value for e in at.warning]
    parts += [e.value for e in at.get("text")] + [e.value for e in at.code] + [e.value for e in at.error]
    return "\n".join(str(p) for p in parts)


def test_app_imports():
    for module in ("vericlaim.portal_ui", "vericlaim.cases", "vericlaim.evidence_graph", "vericlaim.review_store"):
        importlib.import_module(module)


def test_cases_cover_the_dataset_and_the_sample_claim():
    cases = load_cases()
    assert list(cases) == ["CLM-SYN-001", "CLM-SYN-002", "CLM-SYN-003", "CLM-SYN-004", "CLM-DEMO-001"]
    assert [cid for cid, c in cases.items() if needs_review(c)] == ["CLM-SYN-002", "CLM-SYN-003", "CLM-DEMO-001"]
    assert all(c["counterfactual"]["sentence"] and c["rule"]["id"] in range(6) for c in cases.values())


def test_portal_lists_the_same_six_claims_as_the_web_app():
    """Q1: CLM-DEMO-RING is in the Streamlit portal too (same claims as web/data/vericlaim.json)."""
    exported = json.loads((ROOT / "web" / "data" / "vericlaim.json").read_text(encoding="utf-8"))
    assert list(load_portal_cases()) == [c["claim_id"] for c in exported["claims"]]
    assert len(load_portal_cases()) == 6


def test_review_queue_lists_claims_for_humans_and_shows_the_disclaimer(db):
    at = AppTest.from_file(HOME, default_timeout=30).run()
    assert not at.exception
    assert any(DISCLAIMER.rstrip(".") in w.value for w in at.warning)
    queue = at.dataframe[0].value
    assert list(queue["claim"]) == ["CLM-SYN-002", "CLM-SYN-003", "CLM-DEMO-001", "CLM-DEMO-RING"]
    assert set(queue["review"]) == {"waiting"}


def test_claim_page_shows_graph_counterfactual_and_disclaimer(db):
    at = _claim_page("CLM-SYN-003", db)
    assert not at.exception
    assert sum(DISCLAIMER.rstrip(".") in w.value for w in at.warning) == 2  # top and bottom
    assert "ev-form-amount" in at.info[0].value and "covered/automatic" in at.info[0].value  # D18 sentence
    assert at.get("graphviz_chart")  # the evidence graph is drawn
    assert [m.value for m in at.metric][:2] == ["undetermined", "fraud_review"]


def test_clicking_a_citation_follows_it_back_to_the_raw_line(db):
    at = _claim_page("CLM-SYN-003", db)
    radio = at.radio(key="trace-CLM-SYN-003")
    assert "ev-form-amount" in radio.options
    at = radio.set_value("ev-form-amount").run()
    texts = _texts(at)
    assert "claims.json, line" in texts and '"estimated_amount_eur": 9800' in texts and "Rule 4" in texts
    at = at.radio(key="trace-CLM-SYN-003").set_value("ev-pdf-estimate-amount").run()
    assert "repair-estimate.txt, line 5" in _texts(at) and "Montant total TTC: 1850 EUR" in _texts(at)


def test_degraded_sample_claim_page_still_renders(db):
    at = _claim_page("CLM-DEMO-001", db)
    assert not at.exception and [m.value for m in at.metric][:2] == ["undetermined", "human_review"]
    assert any("invalid_input" in w.value for w in at.warning)


def test_reviewer_override_needs_a_reason_and_is_saved_when_given(db):
    at = _claim_page("CLM-SYN-003", db)
    next(r for r in at.radio if r.label == "Action").set_value("override")
    form_selects = [s for s in at.selectbox if s.label.startswith("Final")]
    form_selects[0].set_value("covered")
    form_selects[1].set_value("automatic")
    at = at.button[0].click().run()
    assert any("needs a reason" in e.value for e in at.error) and latest_review(db, "CLM-SYN-003") is None
    at.text_area[0].set_value("Estimate re-issued with the right date and amount.")
    at = at.button[0].click().run()
    assert any("Review saved" in s.value for s in at.success)
    saved = latest_review(db, "CLM-SYN-003")
    assert (saved.final_decision, saved.final_route) == ("covered", "automatic") and "re-issued" in saved.reason


def test_review_status_shows_in_the_queue_after_a_review(db):
    at = _claim_page("CLM-SYN-002", db)
    at = at.button[0].click().run()  # default action is approve
    assert latest_review(db, "CLM-SYN-002").action == "approve"
    queue = AppTest.from_file(HOME, default_timeout=30).run().dataframe[0].value
    assert dict(zip(queue["claim"], queue["review"]))["CLM-SYN-002"].startswith("approve")


def test_claim_page_shows_the_trace_of_every_step(db):
    at = _claim_page("CLM-SYN-003", db)
    traces = [d.value for d in at.dataframe if "duration_ms" in d.value.columns]
    assert len(traces) == 1
    assert list(traces[0]["step"])[:3] == ["validation", "form", "estimate"] and set(traces[0]["status"]) == {"ok"}


@pytest.mark.parametrize("page, title", [(HOME, "Review portal"), (CLAIM_PAGE, "Claim file")])
def test_pages_start_without_the_package_installed_and_from_any_folder(page, title, tmp_path):
    """Regression: `streamlit run app/streamlit_app.py` failed with "No module named 'vericlaim'"."""
    code = (f"from streamlit.testing.v1 import AppTest\n"
            f"at = AppTest.from_file({page!r}, default_timeout=30).run()\n"
            f"assert not at.exception, [e.value for e in at.exception]\n"
            f"assert at.title[0].value == {title!r}\n")
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    done = subprocess.run([sys.executable, "-c", code], cwd=tmp_path, env=env, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr[-800:]


def test_claim_page_shows_the_letter_draft(db):
    at = _claim_page("CLM-SYN-001", db)
    assert not at.exception
    assert "Contract clauses applied:" in _texts(at) and "1550 EUR" in _texts(at)


def test_known_limits_are_shown_on_both_pages(db):
    from vericlaim.cases import known_limits
    limits = known_limits()
    assert len(limits) >= 5 and any("CLM-SYN-004" in item for item in limits)
    for at in (_claim_page("CLM-SYN-001", db), AppTest.from_file(HOME, default_timeout=30).run()):
        assert not at.exception
        assert any(e.label == "Known limits of this prototype" for e in at.expander)
        assert "CLM-SYN-004" in _texts(at)


def test_claim_page_shows_the_photo_and_its_evidence(db):
    from vericlaim.cases import photo_files, source_roots
    cases_ = importlib.import_module("vericlaim.portal_ui").get_cases()
    photos = photo_files(cases_["CLM-SYN-001"], source_roots())
    assert [p[0] for p in photos] == ["ev-photo-left-side"] and photos[0][1].name == "damage-left-side.svg"
    assert photo_files(cases_["CLM-SYN-004"], source_roots()) == []
    at = _claim_page("CLM-SYN-001", db)
    assert not at.exception
    assert len(at.get("image")) == 1
    assert len(_claim_page("CLM-SYN-004", db).get("image")) == 0  # no photo attached


def test_claim_page_shows_the_voice_statement(db, tmp_path, monkeypatch):
    import wave
    from vericlaim.models import Policy
    from vericlaim.pipeline import process_claim
    syn = ROOT / "data" / "synthetic-dataset"
    folder = tmp_path / "data" / "c1"
    folder.mkdir(parents=True)
    with wave.open(str(folder / "statement.wav"), "wb") as f:
        f.setnchannels(1), f.setsampwidth(2), f.setframerate(16000)
        f.writeframes(b"\x00\x00" * 100)
    (folder / "statement.txt").write_text("The impact was on the left side.", encoding="utf-8")
    (folder / "repair-estimate.txt").write_text((ROOT / "data" / "sample-claim" / "repair-estimate.txt").read_text(encoding="utf-8"),
                                                encoding="utf-8")
    raw = json.loads((syn / "claims.json").read_text(encoding="utf-8"))[0]
    raw["attachments"] = ["repair-estimate.txt", "statement.wav"]
    policies = [Policy.model_validate(p) for p in json.loads((syn / "policies.json").read_text(encoding="utf-8"))]
    result = process_claim(raw, policies, folder)
    from vericlaim.counterfactual import explain
    result.counterfactual = explain(result.store, result.decision).to_json_dict()
    case = result.to_json_dict()
    portal = importlib.import_module("vericlaim.portal_ui")
    monkeypatch.setattr(portal, "get_cases", lambda: {case["claim_id"]: case})
    monkeypatch.setattr(portal, "source_roots", lambda: [folder])
    at = AppTest.from_file(CLAIM_PAGE, default_timeout=30)
    at.session_state[SELECTED] = case["claim_id"]
    at.run()
    assert not at.exception
    assert "The impact was on the left side." in _texts(at)
    assert any(e.type == "subheader" and e.value == "Voice statement" for e in at.main)


def test_the_portal_can_show_the_audio_dev_set_through_an_environment_variable(monkeypatch):
    from vericlaim.cases import load_cases, source_roots, voice_statement
    monkeypatch.setenv("VERICLAIM_DATA", str(ROOT / "data" / "dev-audio"))
    cases_ = load_cases()
    assert {"CLM-AUD-005", "CLM-AUD-006", "CLM-SYN-001"} <= set(cases_)
    voice = voice_statement(cases_["CLM-AUD-006"], source_roots())
    assert voice["engine"] == "transcript" and voice["path"].name == "statement.wav"
    assert cases_["CLM-AUD-006"]["decision"]["route"] == "human_review"  # day 19 vs 17


DASHBOARD = str(ROOT / "app" / "pages" / "dashboard.py")


def _dashboard(monkeypatch, reports: Path) -> AppTest:
    monkeypatch.setenv("VERICLAIM_REPORTS", str(reports))
    return AppTest.from_file(DASHBOARD, default_timeout=30).run()


def _frames(at: AppTest) -> str:
    return "\n".join(df.value.to_string() for df in at.dataframe)


def test_dashboard_reads_metrics(monkeypatch):
    reports = ROOT / "reports"
    metrics = json.loads((reports / "metrics.json").read_text(encoding="utf-8"))
    robustness = json.loads((reports / "robustness.json").read_text(encoding="utf-8"))
    at = _dashboard(monkeypatch, reports)
    assert not at.exception
    assert any(DISCLAIMER.rstrip(".") in w.value for w in at.warning)
    frames = _frames(at)
    dev = metrics["groups"]["dev"]
    assert f"{dev['decision_accuracy'] * 100:.1f} %" in frames  # dev column of the comparison table
    assert all(kind in frames for kind in robustness["by_type"])  # one row per attack type
    assert f"{robustness['robustness'] * 100:.1f} %" in _texts(at) + frames
    labels = [m.label for m in at.metric]
    assert any("p95" in l for l in labels) and any("cost" in l.lower() for l in labels)


def test_dashboard_says_when_held_out_was_not_run(monkeypatch, tmp_path):
    metrics = json.loads((ROOT / "reports" / "metrics.json").read_text(encoding="utf-8"))
    metrics["groups_run"] = ["dev"]
    metrics["groups"] = {"dev": metrics["groups"]["dev"]}
    (tmp_path / "metrics.json").write_text(json.dumps(metrics), encoding="utf-8")
    at = _dashboard(monkeypatch, tmp_path)  # no robustness.json either
    assert not at.exception
    text = _texts(at)
    assert "held-out" in text.lower() and "not run yet" in text.lower()
    assert "robustness.json" in text


def test_dashboard_without_reports_does_not_crash(monkeypatch, tmp_path):
    at = _dashboard(monkeypatch, tmp_path)
    assert not at.exception
    assert "scripts/evaluate.py" in _texts(at)


def test_claim_page_draws_the_ring_of_the_demo_claim(db, monkeypatch):
    """The ring graph (D44) is shown for CLM-DEMO-RING and not for a claim without a ring."""
    import streamlit as st
    monkeypatch.setenv("VERICLAIM_DATA", str(ROOT / "data" / "demo-ring"))
    st.cache_data.clear()
    try:
        at = _claim_page("CLM-DEMO-RING", db)
        assert not at.exception
        assert any(e.type == "subheader" and e.value.startswith("Linked past claims") for e in at.main)
        assert len(at.get("graphviz_chart")) == 2  # the ring and the evidence graph
        assert [m.value for m in at.metric][:2] == ["undetermined", "fraud_review"]
        assert not re.search(r"pid:[0-9a-f]{16}", _texts(at))
    finally:
        st.cache_data.clear()
    monkeypatch.delenv("VERICLAIM_DATA")
    at = _claim_page("CLM-SYN-001", db)
    assert not any(e.type == "subheader" and e.value.startswith("Linked past claims") for e in at.main)
