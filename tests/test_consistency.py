"""Tests for the consistency auditor and the evidence-id helper (src/vericlaim/consistency.py)."""
import json
from pathlib import Path

from vericlaim.consistency import audit, evidence_ids_in
from vericlaim.extractors.estimate import extract_estimate
from vericlaim.extractors.form import extract_form
from vericlaim.models import Claim, Evidence, Policy

ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC = ROOT / "data" / "synthetic-dataset"
ESTIMATE = ROOT / "data" / "sample-claim" / "repair-estimate.txt"


def _evidences(index: int) -> list[Evidence]:
    claim = Claim.model_validate(json.loads((SYNTHETIC / "claims.json").read_text(encoding="utf-8"))[index])
    policies = json.loads((SYNTHETIC / "policies.json").read_text(encoding="utf-8"))
    policy = next(Policy.model_validate(p) for p in policies if p["policy_id"] == claim.policy_id)
    return extract_form(claim, policy)[0] + extract_estimate(ESTIMATE)[0]


def _ev(evidence_id: str, **attributes) -> Evidence:
    return Evidence(evidence_id=evidence_id, source_type="form", claim="x", confidence=1.0, attributes=attributes)


def test_syn_001_consistent():
    result = audit(_evidences(0))
    assert result.status == "consistent" and result.issues == []


def test_syn_003_two_issues():
    result = audit(_evidences(2))
    assert result.status == "inconsistent"
    assert len(result.issues) == 2
    assert "9800" in result.issues[0] and "1850" in result.issues[0]
    assert "2026-11-18" in result.issues[1] and "2026-11-25" in result.issues[1]


def test_amount_within_tolerance_is_consistent():
    evs = [_ev("ev-form-amount", amount_eur=2000), _ev("ev-pdf-estimate-amount", amount_eur=1850)]
    assert audit(evs).status == "consistent"


def test_estimate_far_after_incident_is_ambiguous_not_inconsistent():
    evs = [_ev("ev-form-incident-date", incident_date="2026-01-01"),
           _ev("ev-pdf-estimate-date", estimate_date="2026-04-01")]
    result = audit(evs)
    assert result.status == "ambiguous" and len(result.issues) == 1


def test_missing_evidences_skip_the_checks():
    assert audit([]).status == "consistent"
    assert audit([_ev("ev-form-amount", amount_eur=9800)]).issues == []


def test_evidence_ids_in_extracts_ids_in_order_without_duplicates():
    issue = "Declared (ev-form-amount) vs estimate (ev-pdf-estimate-amount), see ev-form-amount."
    assert evidence_ids_in(issue) == ["ev-form-amount", "ev-pdf-estimate-amount"]


def test_evidence_ids_in_ignores_punctuation_and_other_words():
    assert evidence_ids_in("Before ev-pdf-estimate-date. C-04 and EV-x are not ids; nor is ev-.") == [
        "ev-pdf-estimate-date"
    ]
    assert evidence_ids_in("no ids here") == []


def test_every_issue_of_syn_003_names_existing_evidences():
    evs = _evidences(2)
    known = {e.evidence_id for e in evs}
    for issue in audit(evs).issues:
        ids = evidence_ids_in(issue)
        assert len(ids) == 2 and set(ids) <= known


def test_large_amounts_are_not_written_in_scientific_notation():
    evs = [_ev("ev-form-amount", amount_eur=1_000_000), _ev("ev-pdf-estimate-amount", amount_eur=1850)]
    assert "1000000 EUR" in audit(evs).issues[0]


# ---- cross-modal: photo side vs declared side vs estimate zone (D41)

PHOTOS = ROOT / "data" / "sample-claim"


def _photo(name: str) -> list[Evidence]:
    from vericlaim.extractors.vision import extract_photo
    return extract_photo(PHOTOS / name)[0]


def _with_description(evidences: list[Evidence], text: str) -> list[Evidence]:
    return [e.model_copy(update={"attributes": {**e.attributes, "description": text}})
            if e.evidence_id == "ev-form-description" else e for e in evidences]


def _with_zone(evidences: list[Evidence], zone: str) -> list[Evidence]:
    return [e.model_copy(update={"attributes": {**e.attributes, "zone": zone}})
            if e.evidence_id == "ev-pdf-estimate-zone" else e for e in evidences]


def test_photo_side_contradicts_declared_side():
    """Photo shows damage on the left, the claimant declares the right side: clear conflict -> inconsistent."""
    evidences = _with_description(_evidences(0), "Impact on the right side while parking.") + _photo("damage-left-side.svg")
    result = audit(evidences)
    assert result.status == "inconsistent"
    (issue,) = result.issues
    assert "lateral" in issue and set(evidence_ids_in(issue)) == {"ev-photo-left-side", "ev-form-description"}


def test_photo_front_contradicts_estimate_zone_rear():
    evidences = _with_zone(_evidences(0), "pare-chocs arriere") + _photo("damage-left-side.svg")
    result = audit(evidences)
    # the left-side photo is about the front-left: front vs rear is a longitudinal conflict with the estimate
    assert result.status == "inconsistent" and "longitudinal" in result.issues[0]
    assert "ev-pdf-estimate-zone" in evidence_ids_in(result.issues[0])


def test_matching_photo_declared_side_and_estimate_zone_are_consistent():
    """SYN-001: lateral impact declared, estimate 'avant gauche', photo left side."""
    assert audit(_evidences(0) + _photo("damage-left-side.svg")).status == "consistent"
    assert audit(_with_description(_evidences(0), "Impact on the left side.") + _photo("damage-left-side.svg")).status == "consistent"


def test_damage_declared_but_photo_shows_none_is_only_ambiguous():
    """The photo may show another angle: ambiguous (human review), not inconsistent (no fraud signal)."""
    evidences = _with_description(_evidences(0), "Front impact at low speed.") + _photo("damage-front-bumper.svg")
    result = audit(evidences)
    assert result.status == "ambiguous" and len(result.issues) == 1
    assert evidence_ids_in(result.issues[0]) == ["ev-form-description", "ev-photo-front-bumper"]


def test_no_photo_or_silent_sources_add_nothing():
    assert audit(_evidences(0)).status == "consistent"
    silent = _with_description(_evidences(0), "Major damage after an alleged overnight incident.")
    assert audit(silent + _photo("damage-left-side.svg")).status == "consistent"  # no declared side to compare
    assert audit(silent + _photo("damage-rear-view.svg")).status == "consistent"  # no damage, nothing declared


# ---- voice statement vs form / photo / estimate (D42)

def _audio(text: str, tmp_path) -> list[Evidence]:
    import wave
    from vericlaim.extractors.audio import extract_audio
    wav = tmp_path / "statement.wav"
    with wave.open(str(wav), "wb") as f:
        f.setnchannels(1), f.setsampwidth(2), f.setframerate(16000)
        f.writeframes(b"\x00\x00" * 100)

    def transcribe(path):
        return text
    return extract_audio(wav, transcribe)[0]


MATCHING = "On 17 November 2026 the impact was on the left side. The repair costs 1850 euros."


def test_matching_statement_is_consistent(tmp_path):
    result = audit(_evidences(0) + _photo("damage-left-side.svg") + _audio(MATCHING, tmp_path))
    assert result.status == "consistent" and result.issues == []


def test_statement_with_another_side_is_ambiguous(tmp_path):
    result = audit(_evidences(0) + _photo("damage-left-side.svg") + _audio("The impact was on the right side.", tmp_path))
    assert result.status == "ambiguous" and len(result.issues) == 2  # vs estimate zone and vs photo (SYN-001 declares a lateral impact, no left/right)
    assert all("ev-audio-side" in evidence_ids_in(i) for i in result.issues)


def test_statement_with_another_date_is_ambiguous(tmp_path):
    result = audit(_evidences(0) + _audio("It happened on 18 November 2026.", tmp_path))
    (issue,) = result.issues
    assert result.status == "ambiguous" and set(evidence_ids_in(issue)) == {"ev-audio-date", "ev-form-incident-date"}


def test_a_date_said_without_a_year_is_compared_on_day_and_month(tmp_path):
    assert audit(_evidences(0) + _audio("Le 17 novembre, je me garais.", tmp_path)).status == "consistent"
    result = audit(_evidences(0) + _audio("Le 18/11 je me garais.", tmp_path))
    (issue,) = result.issues
    assert result.status == "ambiguous" and "18/11 (no year stated)" in issue and set(evidence_ids_in(issue)) == {"ev-audio-date", "ev-form-incident-date"}


def test_statement_with_another_amount_is_ambiguous_only_beyond_15_percent(tmp_path):
    assert audit(_evidences(0) + _audio("It costs 2000 euros.", tmp_path)).status == "consistent"  # 8% away
    result = audit(_evidences(0) + _audio("It costs 3000 euros.", tmp_path))
    assert result.status == "ambiguous" and len(result.issues) == 2  # vs declared and vs estimate


def test_statement_that_says_nothing_comparable_adds_nothing(tmp_path):
    assert audit(_evidences(0) + _audio("I was parking when it happened.", tmp_path)).status == "consistent"


def test_recognised_speech_year_is_flagged_and_not_compared(tmp_path):
    """D42: Whisper read 2026 as 2020 in 6 of 6 statements, so with a recognition engine only day and month count."""
    evidences = _audio("It happened on 17 November 2020.", tmp_path)  # the stub engine is not the exact `transcript` one
    date = next(e for e in evidences if e.evidence_id == "ev-audio-date")
    assert date.attributes["year_reliable"] is False and "year not reliable" in date.claim
    assert audit(_evidences(0) + evidences).status == "consistent"
    wrong_day = _audio("It happened on 19 November 2020.", tmp_path)
    result = audit(_evidences(0) + wrong_day)
    assert result.status == "ambiguous" and "only the day and month are compared" in result.issues[0]


def test_exact_transcript_year_is_still_compared(tmp_path):
    import wave
    from vericlaim.extractors.audio import extract_audio
    wav = tmp_path / "statement.wav"
    with wave.open(str(wav), "wb") as f:
        f.setnchannels(1), f.setsampwidth(2), f.setframerate(16000)
        f.writeframes(b"\x00\x00" * 100)
    wav.with_suffix(".txt").write_text("It happened on 17 November 2020.", encoding="utf-8")
    evidences = extract_audio(wav)[0]  # default engine: the exact transcript text file
    assert next(e for e in evidences if e.evidence_id == "ev-audio-date").attributes["year_reliable"] is True
    assert audit(_evidences(0) + evidences).status == "ambiguous"
