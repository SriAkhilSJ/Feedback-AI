"""Masking and the analysis payload (BR3.1–BR3.7)."""

import pytest

from app.core.failures import ProviderPayloadError
from app.services import analysis
from app.services.analysis import build_payload
from app.services.masking import mask


def test_email_address_is_replaced():
    assert mask("Write to ada@example.com about it") == "Write to [email] about it"


def test_phone_number_is_replaced():
    assert mask("Call +1 (415) 555-2671 today") == "Call [phone] today"


def test_handle_is_replaced():
    assert mask("Thanks @ada_lovelace for the review") == "Thanks [handle] for the review"


def test_run_of_seven_digits_is_replaced():
    assert mask("Order 1234567 is missing") == "Order [number] is missing"


def test_six_digits_are_left_alone():
    assert mask("Order 123456 is fine") == "Order 123456 is fine"


def test_customer_name_is_removed_everywhere():
    masked = mask("Ada Lovelace said adalovelace was slow, so Ada Lovelace left", "Ada Lovelace")
    assert "Ada Lovelace" not in masked
    assert masked.count("[name]") == 2


def test_name_shorter_than_two_characters_is_not_used_as_a_pattern():
    assert mask("A great coffee", "A") == "A great coffee"


def test_empty_text_masks_to_empty_string():
    assert mask(None) == ""
    assert mask("") == ""


def test_payload_carries_only_the_text_field():
    record = {
        "id": "fb-1",
        "text": "Mail ada@example.com, Ada Lovelace is unhappy",
        "customer_name": "Ada Lovelace",
        "submitter_name": "Grace Hopper",
        "submitter_email": "grace@navy.test",
        "submitter_address": "1 Navy Yard",
    }

    payload = build_payload(record)

    assert list(payload.keys()) == ["text"]
    assert payload["text"] == "Mail [email], [name] is unhappy"


def test_payload_never_carries_a_submitter_field():
    record = {
        "id": "fb-2",
        "text": "Reach me at grace@navy.test or on 5551234567",
        "submitter_name": "Grace Hopper",
        "submitter_email": "grace@navy.test",
        "submitter_address": "1 Navy Yard",
    }

    payload = build_payload(record)

    # BR3.7: no identity field is a payload key at all.
    assert set(payload.keys()) == {"text"}
    # And the identifier shapes that appear inside the text are masked out.
    assert "grace@navy.test" not in payload["text"]
    assert "5551234567" not in payload["text"]


def test_payload_is_refused_when_masking_was_bypassed(monkeypatch):
    """If masking is ever skipped, the payload is not sent (BR3.6)."""
    monkeypatch.setattr(
        analysis,
        "mask_record",
        lambda record: "Call ada@example.com right away",
    )

    with pytest.raises(ProviderPayloadError):
        build_payload({"id": "fb-3", "text": "unused"})
