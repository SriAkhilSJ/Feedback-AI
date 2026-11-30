"""Personal-identifier patterns, used by both masking and error redaction.

This module holds no policy of its own beyond "what shape is an identifier".
``services.masking`` replaces the shapes with masking placeholders before text
leaves the system; ``core.errors`` replaces them with ``[redacted]`` before text
reaches a log line or an error body (BR8.3).
"""

import re

EMAIL_PATTERN = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")

# A handle: @ followed by at least two handle characters, not preceded by an
# email-local character (emails are replaced before handles are looked for).
HANDLE_PATTERN = re.compile(r"(?<![\w@])@[A-Za-z0-9_.]{2,}")

# A phone-shaped number: at least nine digits, optionally with +, spaces,
# dots, dashes and parentheses. The digit floor keeps an ISO date such as
# 2024-11-20 (eight digits) out of this pattern.
PHONE_PATTERN = re.compile(r"(?<![\w+])\+?\d(?:[\d ().\-]{7,}\d)(?!\w)")

# Any run of seven or more consecutive digits (BR3.4).
DIGITS_PATTERN = re.compile(r"\d{7,}")

REDACTED = "[redacted]"


def redact(text: str) -> str:
    """Return ``text`` with every personal identifier replaced by ``[redacted]``."""
    if not text:
        return ""
    redacted = EMAIL_PATTERN.sub(REDACTED, str(text))
    redacted = PHONE_PATTERN.sub(REDACTED, redacted)
    redacted = HANDLE_PATTERN.sub(REDACTED, redacted)
    redacted = DIGITS_PATTERN.sub(REDACTED, redacted)
    return redacted


def contains_identifier(text: str) -> bool:
    """True when ``text`` still carries an email, handle, phone or long digit run."""
    if not text:
        return False
    return bool(
        EMAIL_PATTERN.search(str(text))
        or PHONE_PATTERN.search(str(text))
        or HANDLE_PATTERN.search(str(text))
        or DIGITS_PATTERN.search(str(text))
    )
