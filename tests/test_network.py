"""Ring detector (D44): >= 3 claims linked pairwise by >= 2 shared identifier types. Mini histories built by hand."""
import json
import tempfile
from pathlib import Path

import pytest

from vericlaim.models import Claim, ErrorState
from vericlaim.network import (GARAGE_CONTEXT_MIN, STRONG_TYPES, HistoryClaim, extract_network, find_ring, link_graph, load_history,
                               ring_graph)
from vericlaim.pseudonym import pseudonymize


def past(claim_id, **raw):
    """A past claim whose identifiers are given as raw values and stored as pseudonyms."""
    return HistoryClaim(claim_id=claim_id, date="2026-01-01",
                        identifiers={k: pseudonymize(k, v) for k, v in raw.items()})


def new_claim(**raw) -> Claim:
    return Claim.model_validate({"claim_id": "NEW", "policy_id": "P1", "incident": {"date": "2026-11-17"},
                                 "identifiers": raw})


def write_history(folder, claims):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "claims.json").write_text(json.dumps(
        [{"claim_id": c.claim_id, "date": c.date, "identifiers": c.identifiers} for c in claims]), encoding="utf-8")
    return folder


RING = [past(f"H{i}", phone="0611", bank_account="MA-1", plate=f"P{i}") for i in (1, 2, 3)]


def test_ring_of_three_past_claims_sharing_two_identifiers_with_the_new_claim():
    ring = find_ring(link_graph(new_claim(phone="0611", bank_account="MA-1"), RING), "NEW")
    assert ring == ["NEW", "H1", "H2", "H3"]


def test_ring_made_only_of_two_claims_is_not_a_ring():
    claim = new_claim(phone="0611", bank_account="MA-1")
    assert find_ring(link_graph(claim, RING[:1]), "NEW") is None


def test_exactly_three_claims_is_a_ring():
    assert find_ring(link_graph(new_claim(phone="0611", bank_account="MA-1"), RING[:2]), "NEW") == ["NEW", "H1", "H2"]


def test_a_single_shared_identifier_is_not_a_ring_even_with_many_claims():
    history = [past(f"H{i}", phone="0611", plate=f"P{i}") for i in range(10)]
    assert find_ring(link_graph(new_claim(phone="0611"), history), "NEW") is None


def test_pairs_must_all_be_linked_to_each_other():
    """A chain NEW-H1, NEW-H2 with H1 and H2 sharing nothing is not a cluster linked pairwise."""
    history = [past("H1", phone="0611", bank_account="MA-1"), past("H2", phone="0611", bank_account="MA-1", plate="X"),
               past("H3", phone="0611", plate="X")]
    ring = find_ring(link_graph(new_claim(phone="0611", bank_account="MA-1"), history), "NEW")
    assert ring == ["NEW", "H1", "H2"]  # H3 shares only the phone with NEW, so it is left out


def test_mixed_identifiers_ring():
    """Every pair shares two types, not the same two, and each pair has a strong one: NEW-H1 phone+plate,
    NEW-H2 phone+witness, H1-H2 phone+bank."""
    history = [past("H1", phone="1", bank_account="B", plate="L"), past("H2", phone="1", bank_account="B", witness="W")]
    assert find_ring(link_graph(new_claim(phone="1", plate="L", witness="W"), history), "NEW") == ["NEW", "H1", "H2"]


def test_pairs_sharing_only_address_and_phone_are_a_household_not_a_ring_edge():
    history = [past(f"H{i}", address="12 Rue A", phone="0611", plate=f"P{i}") for i in (1, 2, 3)]
    graph = link_graph(new_claim(address="12 Rue A", phone="0611"), history)
    assert graph.number_of_edges() == 0 and find_ring(graph, "NEW") is None


def test_one_strong_identifier_is_enough_to_make_the_edge_with_a_weak_one():
    for strong in ("bank_account", "witness", "plate"):
        history = [past(f"H{i}", phone="0611", **{strong: "X"}) for i in (1, 2)]
        assert find_ring(link_graph(new_claim(phone="0611", **{strong: "X"}), history), "NEW") == ["NEW", "H1", "H2"], strong


def test_address_and_phone_plus_a_strong_one_is_a_ring():
    history = [past(f"H{i}", address="12 Rue A", phone="0611", plate="P") for i in (1, 2)]
    assert find_ring(link_graph(new_claim(address="12 Rue A", phone="0611", plate="P"), history), "NEW") == ["NEW", "H1", "H2"]


def test_strong_types_are_bank_account_witness_and_plate():
    assert set(STRONG_TYPES) == {"bank_account", "witness", "plate"}


def test_garage_alone_is_context_never_a_link():
    history = [past(f"H{i}", garage="Garage Atlas", plate=f"P{i}") for i in range(30)]
    graph = link_graph(new_claim(garage="Garage Atlas"), history)
    assert graph.number_of_edges() == 0 and find_ring(graph, "NEW") is None


def test_garage_plus_one_identifier_is_still_not_a_ring():
    history = [past(f"H{i}", garage="Garage Atlas", phone="0611") for i in range(5)]
    assert find_ring(link_graph(new_claim(garage="Garage Atlas", phone="0611"), history), "NEW") is None


def test_ring_graph_for_the_pages_has_one_edge_per_linked_pair_with_types():
    evidences, _ = extract_network_from(RING, new_claim(phone="0611", bank_account="MA-1"))
    graph = ring_graph(next(e for e in evidences if e.evidence_id == "ev-network-ring").attributes)
    assert set(graph.nodes) == {"NEW", "H1", "H2", "H3"} and graph.number_of_edges() == 6
    assert set(graph.edges["NEW", "H1"]["types"]) == {"phone", "bank_account"}


def extract_network_from(history, claim):
    folder = write_history(Path(tempfile.mkdtemp()) / "history", history)
    return extract_network(claim, folder)


def test_extract_network_ring_evidence_cites_claims_and_types_only():
    evidences, errors = extract_network_from(RING, new_claim(phone="0611", bank_account="MA-1"))
    (ring,) = [e for e in evidences if e.evidence_id == "ev-network-ring"]
    assert errors == []
    assert ring.source_type == "form" and ring.confidence == 1.0
    assert ring.attributes["claim_ids"] == ["NEW", "H1", "H2", "H3"] and ring.attributes["size"] == 4
    assert ring.attributes["shared_types"] == ["bank_account", "phone"]
    assert "Indicator" in ring.claim and "not proof" in ring.claim and "H1" in ring.claim
    text = json.dumps(ring.model_dump(mode="json"))
    assert "0611" not in text and "MA-1" not in text and "pid:" not in text


def test_extract_network_context_evidence_for_weak_links_gives_no_ring():
    history = [past("H1", phone="0611"), past("H2", plate="X")]
    evidences, errors = extract_network_from(history, new_claim(phone="0611", plate="X"))
    assert [e.evidence_id for e in evidences] == ["ev-network-context"] and errors == []
    context = evidences[0]
    assert "Context only" in context.claim and context.attributes["links"] == {"phone": 1, "plate": 1}


def test_busy_garage_is_reported_as_context():
    history = [past(f"H{i}", garage="Garage Atlas") for i in range(GARAGE_CONTEXT_MIN)]
    evidences, _ = extract_network_from(history, new_claim(garage="Garage Atlas"))
    (context,) = evidences
    assert context.attributes["links"] == {"garage": GARAGE_CONTEXT_MIN} and "normal" in context.claim


def test_no_link_no_evidence():
    assert extract_network_from(RING, new_claim(phone="999"))[0] == []


def test_claim_without_identifiers_is_skipped_without_reading_the_history(tmp_path):
    claim = Claim.model_validate({"claim_id": "NEW", "policy_id": "P1", "incident": {"date": "2026-11-17"}})
    assert extract_network(claim, tmp_path / "does-not-exist") == ([], [])


def test_missing_history_folder_gives_no_evidence_and_no_error(tmp_path):
    assert extract_network(new_claim(phone="0611"), tmp_path / "does-not-exist") == ([], [])


def test_corrupt_history_is_an_error_not_a_crash(tmp_path):
    (tmp_path / "claims.json").write_text("{not json", encoding="utf-8")
    evidences, errors = extract_network(new_claim(phone="0611"), tmp_path)
    assert evidences == [] and [e.state for e in errors] == [ErrorState.NEEDS_HUMAN_REVIEW]
    assert "0611" not in errors[0].detail


def test_history_with_the_new_claim_itself_does_not_link_it_to_itself():
    history = RING + [past("NEW", phone="0611", bank_account="MA-1")]
    evidences, _ = extract_network_from(history, new_claim(phone="0611", bank_account="MA-1"))
    ring = next(e for e in evidences if e.evidence_id == "ev-network-ring")
    assert ring.attributes["claim_ids"].count("NEW") == 1


def test_load_history_reads_pseudonyms_only(tmp_path):
    write_history(tmp_path, RING)
    loaded = load_history(tmp_path)
    assert [c.claim_id for c in loaded] == ["H1", "H2", "H3"]


def test_ring_dot_draws_claims_and_identifier_types_only():
    from vericlaim.network import ring_dot
    evidences, _ = extract_network_from(RING, new_claim(phone="0611", bank_account="MA-1"))
    dot = ring_dot(next(e for e in evidences if e.evidence_id == "ev-network-ring").attributes)
    assert dot.startswith("graph {") and '"NEW" -- "H1" [label="bank account, phone"]' in dot
    assert dot.count(" -- ") == 6 and '"NEW" [fillcolor="#fecaca"]' in dot
    assert "0611" not in dot and "MA-1" not in dot and "pid:" not in dot


def test_household_is_context_only_and_names_the_shared_types():
    history = [past(f"H{i}", address="12 Rue A", phone="0611", plate=f"P{i}") for i in (1, 2, 3)]
    evidences, errors = extract_network_from(history, new_claim(address="12 Rue A", phone="0611"))
    assert errors == [] and "ev-network-ring" not in [e.evidence_id for e in evidences]
    household = next(e for e in evidences if e.evidence_id == "ev-network-household")
    assert household.attributes["claim_ids"] == ["H1", "H2", "H3"] and household.attributes["types"] == ["address", "phone"]
    assert "Context only" in household.claim and "household" in household.claim and "no fraud score" in household.claim
    text = json.dumps(household.model_dump(mode="json"))
    assert "Rue A" not in text and "0611" not in text and "pid:" not in text


def test_no_household_evidence_when_a_strong_identifier_is_shared_too():
    history = [past("H1", address="12 Rue A", phone="0611", plate="P")]
    evidences, _ = extract_network_from(history, new_claim(address="12 Rue A", phone="0611", plate="P"))
    assert "ev-network-household" not in [e.evidence_id for e in evidences]


def test_a_single_weak_identifier_is_not_a_household():
    evidences, _ = extract_network_from([past("H1", phone="0611")], new_claim(phone="0611", address="12 Rue A"))
    assert [e.evidence_id for e in evidences] == ["ev-network-context"]
