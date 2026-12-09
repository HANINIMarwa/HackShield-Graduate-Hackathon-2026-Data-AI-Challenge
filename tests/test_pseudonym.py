"""Pseudonymisation of identifiers (D44): a salted hash, so no raw phone, plate, account or address is ever stored."""
import pytest

from vericlaim.models import Claim
from vericlaim.pseudonym import IDENTIFIER_TYPES, is_pseudonym, pseudonymize

RAW_PHONE = "+212 6 61 00 11 22"


def _claim(**identifiers):
    return Claim.model_validate({"claim_id": "C1", "policy_id": "P1", "incident": {"date": "2026-11-17"},
                                 "identifiers": identifiers})


def test_pseudonym_has_a_fixed_shape_and_hides_the_value():
    value = pseudonymize("phone", RAW_PHONE)
    assert is_pseudonym(value) and "212" not in value and "6 61" not in value


def test_same_value_same_pseudonym_with_other_formatting():
    assert pseudonymize("phone", RAW_PHONE) == pseudonymize("phone", "+212-661-001-122") == pseudonymize("phone", " +212.6.61.00.11.22 ")
    assert pseudonymize("plate", "12345-A-6") == pseudonymize("plate", "12345 a 6")
    assert pseudonymize("address", "12 Rue des Fleurs,  Casablanca") == pseudonymize("address", "12 rue des fleurs, casablanca")


def test_pseudonym_depends_on_the_identifier_type_and_the_value():
    assert pseudonymize("phone", RAW_PHONE) != pseudonymize("bank_account", RAW_PHONE)
    assert pseudonymize("phone", RAW_PHONE) != pseudonymize("phone", "+212 6 61 00 11 23")


def test_salt_changes_the_pseudonym(monkeypatch):
    before = pseudonymize("phone", RAW_PHONE)
    monkeypatch.setenv("VERICLAIM_ID_SALT", "another-salt")
    assert pseudonymize("phone", RAW_PHONE) != before


def test_unknown_type_and_empty_value_are_rejected():
    with pytest.raises(ValueError):
        pseudonymize("shoe_size", "42")
    with pytest.raises(ValueError):
        pseudonymize("phone", "   ")


def test_claim_hashes_raw_identifiers_when_it_is_read():
    claim = _claim(phone=RAW_PHONE, bank_account="MA64 0111 5000", garage="Garage Atlas")
    assert claim.identifiers.phone == pseudonymize("phone", RAW_PHONE)
    assert all(is_pseudonym(v) for v in claim.identifiers.model_dump(exclude_none=True).values())
    assert RAW_PHONE not in repr(claim) and "Atlas" not in repr(claim)


def test_claim_keeps_an_existing_pseudonym_and_ignores_blank_and_unknown_fields():
    ready = pseudonymize("phone", RAW_PHONE)
    claim = _claim(phone=ready, plate="  ", favourite_colour="red")
    assert claim.identifiers.phone == ready and claim.identifiers.plate is None


def test_identifiers_never_appear_in_a_dump_of_the_claim():
    claim = _claim(phone=RAW_PHONE)
    assert "identifiers" not in claim.model_dump() and "identifiers" not in claim.model_dump_json()


def test_claim_without_identifiers_still_valid():
    assert Claim.model_validate({"claim_id": "C1", "policy_id": "P1", "incident": {"date": "2026-11-17"}}).identifiers is None


def test_identifier_types_exclude_the_garage():
    assert set(IDENTIFIER_TYPES) == {"phone", "plate", "witness", "bank_account", "address"}
