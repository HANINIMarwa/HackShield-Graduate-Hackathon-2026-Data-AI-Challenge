"""Tests for the reviewer decisions store (src/vericlaim/review_store.py, D28)."""
import sqlite3

import pytest

from vericlaim.models import Decision
from vericlaim.review_store import latest_review, latest_reviews, reviews_for, save_review


def _decision(claim_id="CLM-SYN-003", decision="undetermined", route="fraud_review") -> Decision:
    return Decision(claim_id=claim_id, decision=decision, route=route, fraud_score=0.8, citations=["C-04"],
                    confidence=0.9, needs_human_review=route != "automatic", explanation="x")


def test_override_is_saved_with_reason(tmp_path):
    db = tmp_path / "reviews.sqlite"
    saved = save_review(db, _decision(), "override", reviewer="reviewer-1", final_decision="covered",
                        final_route="automatic", reason="The estimate was re-issued with the right date.")
    [stored] = reviews_for(db, "CLM-SYN-003")  # read back with a fresh connection
    assert stored == saved and stored.id == 1
    assert (stored.original_decision, stored.original_route) == ("undetermined", "fraud_review")
    assert (stored.final_decision, stored.final_route) == ("covered", "automatic")
    assert stored.reason == "The estimate was re-issued with the right date." and stored.created_at


@pytest.mark.parametrize("reason", ["", "   ", "\n\t"])
def test_override_without_a_reason_is_rejected(tmp_path, reason):
    db = tmp_path / "reviews.sqlite"
    with pytest.raises(ValueError, match="reason"):
        save_review(db, _decision(), "override", final_decision="covered", final_route="automatic", reason=reason)
    assert reviews_for(db, "CLM-SYN-003") == []


def test_override_must_change_the_outcome(tmp_path):
    with pytest.raises(ValueError, match="differ"):
        save_review(tmp_path / "r.sqlite", _decision(), "override", final_decision="undetermined",
                    final_route="fraud_review", reason="same")


@pytest.mark.parametrize("decision, route", [("maybe", "automatic"), ("covered", "robot"), ("undetermined", "automatic"),
                                             (None, "automatic"), ("covered", None)])
def test_invalid_override_labels_are_rejected(tmp_path, decision, route):
    with pytest.raises(ValueError):
        save_review(tmp_path / "r.sqlite", _decision(), "override", final_decision=decision, final_route=route,
                    reason="because")


def test_unknown_action_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="action"):
        save_review(tmp_path / "r.sqlite", _decision(), "delete", reason="x")


def test_approve_keeps_the_original_outcome_and_needs_no_reason(tmp_path):
    db = tmp_path / "r.sqlite"
    saved = save_review(db, _decision(), "approve")
    assert (saved.final_decision, saved.final_route) == ("undetermined", "fraud_review") and saved.reason == ""


def test_latest_review_is_the_newest_and_queue_view_has_one_per_claim(tmp_path):
    db = tmp_path / "r.sqlite"
    save_review(db, _decision(), "approve")
    save_review(db, _decision(), "override", final_decision="not_covered", final_route="automatic", reason="second")
    save_review(db, _decision("CLM-SYN-002", route="human_review"), "approve")
    assert latest_review(db, "CLM-SYN-003").reason == "second"
    assert [r.id for r in reviews_for(db, "CLM-SYN-003")] == [2, 1]
    assert {c: r.action for c, r in latest_reviews(db).items()} == {"CLM-SYN-003": "override", "CLM-SYN-002": "approve"}
    assert latest_review(db, "CLM-NONE") is None


def test_text_is_stored_as_data_not_as_sql(tmp_path):
    db = tmp_path / "r.sqlite"
    evil = "x'); DROP TABLE reviews; --"
    save_review(db, _decision(), "override", reviewer=evil, final_decision="covered", final_route="automatic", reason=evil)
    assert latest_review(db, "CLM-SYN-003").reason == evil
    assert sqlite3.connect(db).execute("select count(*) from reviews").fetchone() == (1,)


def test_database_folder_is_created_and_missing_database_reads_as_empty(tmp_path):
    db = tmp_path / "nested" / "folder" / "r.sqlite"
    assert reviews_for(db, "CLM-X") == [] and not db.exists()  # reading never creates the file
    save_review(db, _decision(), "approve")
    assert db.is_file()


def test_reviewer_name_is_trimmed_and_defaults(tmp_path):
    db = tmp_path / "r.sqlite"
    assert save_review(db, _decision(), "approve", reviewer="  ").reviewer == "reviewer"
    assert save_review(db, _decision(), "approve", reviewer="a" * 200).reviewer == "a" * 60


def test_review_metrics_count_overrides_and_time(tmp_path):
    from vericlaim.review_store import review_metrics
    db = tmp_path / "r.sqlite"
    assert review_metrics(db)["reviews"] == 0 and review_metrics(db)["override_rate"] is None
    save_review(db, _decision("CLM-SYN-001", "covered", "automatic"), "approve", review_seconds=30)
    save_review(db, _decision(), "override", "r2", "undetermined", "human_review", "needs a look", review_seconds=90)
    save_review(db, _decision("CLM-SYN-001", "covered", "automatic"), "approve")  # not timed
    m = review_metrics(db)
    assert m["reviews"] == 3 and m["overridden"] == 1 and m["override_rate"] == round(1 / 3, 4)
    assert m["timed_reviews"] == 2 and m["median_review_seconds"] == 60 and m["claims_reviewed"] == 2
    assert m["by_route"]["fraud_review"] == {"reviews": 1, "overrides": 1}


def test_a_review_file_made_before_the_time_column_still_reads_and_accepts_new_reviews(tmp_path):
    from vericlaim.review_store import review_metrics
    db = tmp_path / "old.sqlite"
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE reviews (id INTEGER PRIMARY KEY AUTOINCREMENT, claim_id TEXT NOT NULL, action TEXT NOT NULL, reviewer TEXT NOT NULL,"
                     " original_decision TEXT NOT NULL, original_route TEXT NOT NULL, final_decision TEXT NOT NULL, final_route TEXT NOT NULL,"
                     " reason TEXT NOT NULL, created_at TEXT NOT NULL)")
        conn.execute("INSERT INTO reviews VALUES (1,'CLM-SYN-001','approve','reviewer','covered','automatic','covered','automatic','','2026-12-09T10:00:00+00:00')")
    assert latest_reviews(db)["CLM-SYN-001"].review_seconds is None
    save_review(db, _decision("CLM-SYN-001", "covered", "automatic"), "approve", review_seconds=12)
    assert review_metrics(db)["reviews"] == 2 and review_metrics(db)["timed_reviews"] == 1


@pytest.mark.parametrize("reviewer", ["jane.doe@example.com", "@jane", "me@", "  a@b  "])
def test_reviewer_id_with_an_at_sign_is_rejected_and_nothing_is_stored(tmp_path, reviewer):
    """Q2: an e-mail address is personal data and must never reach the store."""
    db = tmp_path / "reviews.sqlite"
    with pytest.raises(ValueError, match="'@'"):
        save_review(db, _decision(), "approve", reviewer=reviewer)
    assert not db.exists() or reviews_for(db, "CLM-SYN-003") == []
