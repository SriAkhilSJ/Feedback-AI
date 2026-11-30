"""Masking — the only egress path to the model (BR3.1–BR3.6).

``mask`` replaces e-mail addresses, phone numbers, @handles, runs of seven or
more digits and the detected customer name. ``analysis`` calls it before it
assembles a payload, and no other module holds a provider client, so there is
no second way for text to leave the system.
"""

import re
from typing import Any, Dict, Optional

from app.core.redaction import DIGITS_PATTERN, EMAIL_PATTERN, HANDLE_PATTERN, PHONE_PATTERN

EMAIL_PLACEHOLDER = "[email]"
PHONE_PLACEHOLDER = "[phone]"
HANDLE_PLACEHOLDER = "[handle]"
NUMBER_PLACEHOLDER = "[number]"
NAME_PLACEHOLDER = "[name]"


def _name_pattern(customer_name: str) -> Optional[re.Pattern[str]]:
    cleaned = " ".join(customer_name.split())
    if len(cleaned) < 2:
        return None
    words = [re.escape(word) for word in cleaned.split(" ")]
    # Flexible whitespace so "Ada  Lovelace" and "Ada Lovelace" both match.
    expression = r"\b" + r"\s+".join(words) + r"\b"
    return re.compile(expression, re.IGNORECASE)


def mask(text: Optional[str], customer_name: Optional[str] = None) -> str:
    """Return ``text`` with every personal identifier replaced by a placeholder.

    The order matters: e-mail addresses go first because an address contains a
    handle shape and a digit run, and the name goes last so a customer called
    "Ada" does not pre-empt the address she wrote.
    """
    if not text:
        return ""

    masked = EMAIL_PATTERN.sub(EMAIL_PLACEHOLDER, str(text))
    masked = PHONE_PATTERN.sub(PHONE_PLACEHOLDER, masked)
    masked = HANDLE_PATTERN.sub(HANDLE_PLACEHOLDER, masked)
    masked = DIGITS_PATTERN.sub(NUMBER_PLACEHOLDER, masked)

    if customer_name:
        pattern = _name_pattern(customer_name)
        if pattern is not None:
            masked = pattern.sub(NAME_PLACEHOLDER, masked)

    return masked


def mask_record(record: Dict[str, Any]) -> str:
    """Mask the feedback text of one record, using its customer name when present."""
    return mask(record.get("text"), record.get("customer_name"))


def is_masked(text: str) -> bool:
    """True when no identifier shape survives in ``text``."""
    from app.core.redaction import contains_identifier

    return not contains_identifier(text)
