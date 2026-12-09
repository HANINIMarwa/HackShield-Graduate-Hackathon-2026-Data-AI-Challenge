"""Reviewer decisions of the review portal (D28), kept in a local SQLite file (no server, no key).

A reviewer either approves the system's outcome or overrides it; an override needs a reason and must
change the decision or the route. Nothing here changes the arbiter: the original decision is stored
next to the human one so both stay traceable. The file lives outside Git (see .gitignore).
"""
from __future__ import annotations

import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, get_args

from vericlaim.models import Decision, DecisionLabel, Route

DEFAULT_DB = Path("local") / "reviews.sqlite"
ACTIONS = ("approve", "override")
DEFAULT_REVIEWER = "reviewer"
MAX_REVIEWER = 60
MAX_REASON = 1000
_SCHEMA = """
CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_id TEXT NOT NULL,
    action TEXT NOT NULL,
    reviewer TEXT NOT NULL,
    original_decision TEXT NOT NULL,
    original_route TEXT NOT NULL,
    final_decision TEXT NOT NULL,
    final_route TEXT NOT NULL,
    reason TEXT NOT NULL,
    created_at TEXT NOT NULL
)"""
_COLUMNS = ("id", "claim_id", "action", "reviewer", "original_decision", "original_route", "final_decision",
            "final_route", "reason", "created_at")


@dataclass(frozen=True)
class Review:
    """One human review of one claim."""

    id: int
    claim_id: str
    action: str
    reviewer: str
    original_decision: str
    original_route: str
    final_decision: str
    final_route: str
    reason: str
    created_at: str


def _write_connection(db_path: Path) -> sqlite3.Connection:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute(_SCHEMA)
    return conn


def save_review(db_path: Path, original: Decision, action: str, reviewer: str = DEFAULT_REVIEWER,
                final_decision: Optional[str] = None, final_route: Optional[str] = None, reason: str = "") -> Review:
    """Record a review and return it. Raises ValueError for anything that is not a valid review."""
    reason = (reason or "").strip()[:MAX_REASON]
    reviewer = (reviewer or "").strip()[:MAX_REVIEWER] or DEFAULT_REVIEWER
    if action not in ACTIONS:
        raise ValueError(f"unknown action '{action}' (expected one of {ACTIONS})")
    if action == "approve":
        final_decision, final_route = original.decision, original.route
    else:
        if final_decision not in get_args(DecisionLabel) or final_route not in get_args(Route):
            raise ValueError("an override needs a valid final decision and route")
        if final_decision == "undetermined" and final_route == "automatic":
            raise ValueError("an 'undetermined' decision cannot be routed 'automatic'")
        if (final_decision, final_route) == (original.decision, original.route):
            raise ValueError("an override must differ from the system's decision or route")
        if not reason:
            raise ValueError("an override needs a reason")
    created = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with closing(_write_connection(db_path)) as conn, conn:
        cursor = conn.execute(
            "INSERT INTO reviews (claim_id, action, reviewer, original_decision, original_route, final_decision,"
            " final_route, reason, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (original.claim_id, action, reviewer, original.decision, original.route, final_decision, final_route,
             reason, created))
        review_id = cursor.lastrowid
    return Review(review_id, original.claim_id, action, reviewer, original.decision, original.route,
                  final_decision, final_route, reason, created)


def _select(db_path: Path, where: str = "", params: tuple = ()) -> list[Review]:
    """Read reviews, newest first; a database that does not exist yet reads as empty (never created by a read)."""
    if not Path(db_path).is_file():
        return []
    with closing(sqlite3.connect(db_path)) as conn:
        try:
            rows = conn.execute(f"SELECT {', '.join(_COLUMNS)} FROM reviews {where} ORDER BY id DESC", params).fetchall()
        except sqlite3.OperationalError:  # file exists but has no table yet
            return []
    return [Review(*row) for row in rows]


def reviews_for(db_path: Path, claim_id: str) -> list[Review]:
    """All reviews of one claim, newest first."""
    return _select(db_path, "WHERE claim_id = ?", (claim_id,))


def latest_review(db_path: Path, claim_id: str) -> Optional[Review]:
    """The newest review of a claim, or None."""
    reviews = reviews_for(db_path, claim_id)
    return reviews[0] if reviews else None


def latest_reviews(db_path: Path) -> dict[str, Review]:
    """The newest review of every reviewed claim (used by the queue)."""
    latest: dict[str, Review] = {}
    for review in _select(db_path):
        latest.setdefault(review.claim_id, review)
    return latest
