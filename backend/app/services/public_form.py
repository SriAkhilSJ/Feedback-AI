"""The public feedback form: the product's only anonymous door (BR9, NFR10.x).

One route, one table, two Postgres functions. Everything here assumes the caller is
hostile: the body is arbitrary, the address header is a claim, and the slug is the
only thing that decides which workspace receives the submission.

This module is the one documented exception to `core/scope.py`'s rule that every
write goes through a `scoped_*` writer: there is no session to scope by. Its writes
go through two functions that take the workspace as an argument and are granted to
`service_role` alone — so the fence is the function's signature, not a filter this
code could forget.
"""

import hashlib
import ipaddress
import logging
import re
import secrets
from typing import Any, Dict, List, Optional, Tuple

from app.config import Settings
from app.core.csv_safety import FORMULA_LEADERS, neutralise_for_export  # noqa: F401 - re-exported
from app.core.errors import AppError, invalid_input, not_found
from app.services.masking import mask

logger = logging.getLogger(__name__)

#: The whole request body, in kilobytes. A module constant, not a setting: it is
#: the ceiling that keeps one anonymous POST from filling a 512 MB worker, and no
#: deployment has a reason to raise it.
PUBLIC_MAX_BODY_KB = 32
#: A salt shorter than this makes every stored hash invertible over a 2^32 IPv4
#: space, so it is refused rather than warned about.
SALT_MIN_BYTES = 32
#: Name and email are shown and exported only; they are capped here and neutralised.
TEXT_FIELD_MAX = 320
#: `FORMULA_LEADERS` and `neutralise_for_export` live in `core/csv_safety.py`, the one
#: definition this Unit's export shares (NFR-S6); this module imports and re-exports
#: them so its own call sites and tests read as they did.
SLUG_SUFFIX = re.compile(r"^[0-9a-f]{16}$")


def config_problems(config: Settings) -> List[str]:
    """The required settings that are missing or unusable, by name.

    The service-role key is not checked here — it is a property of the database
    client, and `service_role_ready()` reads it from there. The numeric limits are:
    a limit of zero would make the door refuse every submission, which is a
    misconfiguration rather than a policy.
    """
    problems: List[str] = []
    salt = config.PUBLIC_RATE_LIMIT_SALT or ""
    if len(salt.encode("utf-8")) < SALT_MIN_BYTES:
        problems.append("PUBLIC_RATE_LIMIT_SALT")
    if config.TRUST_PROXY_HEADERS not in ("0", "1"):
        problems.append("TRUST_PROXY_HEADERS")
    if int(getattr(config, "PUBLIC_RATE_LIMIT_PER_HOUR", 0) or 0) < 1:
        problems.append("PUBLIC_RATE_LIMIT_PER_HOUR")
    if int(getattr(config, "PUBLIC_PROBE_LIMIT_PER_HOUR", 0) or 0) < 1:
        problems.append("PUBLIC_PROBE_LIMIT_PER_HOUR")
    return problems


def service_role_ready() -> bool:
    """True when the client was built with the service-role key (D7)."""
    from app import database

    return bool(getattr(database, "using_service_role", False))


def network_of(address: str) -> str:
    """The network a caller is counted as: an IPv6 /64, an IPv4 address.

    A dual-stack socket reports an IPv4 client as `::ffff:1.2.3.4`; without the
    mapped branch every IPv4 caller would collapse into the /64 of that prefix.
    """
    ip = ipaddress.ip_address(address.strip())
    if ip.version == 6 and ip.ipv4_mapped is not None:
        return str(ip.ipv4_mapped)
    if ip.version == 6:
        return str(ipaddress.IPv6Network(f"{ip}/64", strict=False).network_address)
    return str(ip)


def _is_ip(value: str) -> bool:
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return False


def caller_hash_for(address: str, salt: str) -> str:
    """`sha256(salt + network)`. Nothing the caller presents enters this key."""
    return hashlib.sha256(f"{salt}{network_of(address)}".encode("utf-8")).hexdigest()


def caller_address(request: Any, config: Settings) -> str:
    """The address to key on: the platform's own forwarded hop, else the peer.

    Only the **right-most public** `X-Forwarded-For` entry is considered, and only
    when `TRUST_PROXY_HEADERS=1`. Entries to its left are whatever the caller typed,
    and trusting them would give every request a fresh bucket. The platform's own
    hop sits to the right of the caller and is private, so it is skipped: keying on
    it would make the bucket rotate per request (the production defect this fixes).
    """
    peer = getattr(getattr(request, "client", None), "host", None) or "0.0.0.0"
    if not _is_ip(peer):
        # A test transport and an unusual proxy both report a name, not an
        # address. One shared bucket is the honest fallback: the alternative is a
        # crash on a request the product should answer.
        peer = "0.0.0.0"
    if getattr(config, "TRUST_PROXY_HEADERS", "") != "1":
        return peer
    forwarded = request.headers.get("x-forwarded-for", "")
    hops = [hop.strip() for hop in forwarded.split(",") if hop.strip()]
    if not hops:
        return peer
    # Take the right-most *public* hop. A platform proxy (Render, Fly, Cloudflare)
    # appends its own address, and that address is private and changes per request:
    # keying on it gives every submission a fresh bucket, so the rate limit and the
    # repeat check never fire (observed in production). Skipping the proxy's private
    # hop leaves the caller's public address, and any forged left-hand entry stays
    # ignored.
    for hop in reversed(hops):
        if _is_public_ip(hop):
            return hop
    return peer


def _is_public_ip(value: str) -> bool:
    """True for a routable address; private, loopback, CGNAT and reserved are not."""
    try:
        ip = ipaddress.ip_address(value)
    except ValueError:
        return False
    if ip.version == 6 and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return not (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def open_door(db: Any, slug: str) -> Optional[str]:
    """The workspace id the slug names, when that workspace has opened the door.

    Unknown, closed and under-64-bit all answer the same 404, so the door is not an
    existence oracle. The callers pass the reason; nobody is told which it was.
    """
    suffix = slug.rsplit("-", 1)[-1] if "-" in slug else ""
    if not SLUG_SUFFIX.match(suffix):
        return None
    rows = (
        db.table("workspaces")
        .select("id,settings")
        .eq("slug", slug)
        .limit(1)
        .execute()
        .data
        or []
    )
    if not rows:
        return None
    settings = rows[0].get("settings") or {}
    if settings.get("allow_public_submissions") is not True:
        return None
    return str(rows[0]["id"])


def validate_submission(body: Dict[str, Any], config: Settings) -> Dict[str, Any]:
    """Validate and shape one submission, or refuse naming the field.

    Length is checked here rather than in the pydantic model: the model would answer
    422, and the contract documents 400 with `detail.field` for every field refusal.
    """
    message = str(body.get("message") or "").strip()
    if not message:
        raise invalid_input("message", "Enter your feedback before sending.", status_code=400)
    if len(message) > config.MAX_FEEDBACK_TEXT_CHARS:
        raise invalid_input(
            "message",
            f"Keep the message under {config.MAX_FEEDBACK_TEXT_CHARS} characters.",
            status_code=400,
        )
    if _still_identifiable(message):
        raise invalid_input(
            "message",
            "Please remove the contact details or symbols and try again.",
            status_code=400,
        )

    name = str(body.get("name") or "").strip()
    if len(name) > TEXT_FIELD_MAX:
        raise invalid_input("name", f"Keep the name under {TEXT_FIELD_MAX} characters.", status_code=400)
    email = str(body.get("email") or "").strip()
    if len(email) > TEXT_FIELD_MAX:
        raise invalid_input("email", f"Keep the email under {TEXT_FIELD_MAX} characters.", status_code=400)
    if email and not _looks_like_email(email):
        raise invalid_input("email", "Enter a valid email address, or leave it blank.", status_code=400)

    rating = body.get("rating")
    if not isinstance(rating, int) or not 1 <= rating <= 5:
        rating = None  # dropped, never refused: BR1.3's posture

    return {
        "text": message,
        "name": neutralise_for_export(name) or None,
        "email": email or None,
        "rating": rating,
    }


def _still_identifiable(message: str) -> bool:
    """Would the analysis guard refuse this text?

    The guard is `contains_identifier(mask(text))`; masking is a single pass, so a
    message like `@bob@mastodon` masks to `[handle]@mastodon` and is refused. One
    such record used to fail every later run in the workspace, so the door checks
    the same condition before it stores anything.
    """
    from app.core.redaction import contains_identifier

    return contains_identifier(mask(message))


def _looks_like_email(value: str) -> bool:
    try:
        from email_validator import validate_email

        validate_email(value, check_deliverability=False)
        return True
    except Exception:  # noqa: BLE001 - any parse failure means "not an email"
        return False


def new_id(prefix: str, *parts: str) -> str:
    """A readable id derived from the parts, never from a bare timestamp."""
    digest = hashlib.md5(":".join(parts).encode("utf-8")).hexdigest()
    return f"{prefix}-{digest[:16]}-{secrets.token_hex(2)}"


def dedupe_key_for(workspace_id: str, message: str, submitted_at: str) -> str:
    """The record's content key, produced by U1's own function.

    Calling `intake.dedupe_key` rather than re-deriving it is the point: the public
    door and the CSV import must agree on what makes two records the same, and two
    implementations of the same rule agree only by accident.
    """
    from datetime import datetime

    from app.services import intake

    moment = datetime.fromisoformat(submitted_at)
    return intake.dedupe_key(
        workspace_id,
        message,
        moment,
        None,   # no source file
        0,      # no source row
        False,  # the timestamp is always present here
    )


def check_gate(db: Any, caller: str, workspace_id: Optional[str], config: Settings) -> Optional[int]:
    """Spend one metered request. Returns the wait in seconds when refused."""
    answer = _rpc(
        db,
        "public_request_gate",
        {
            "p_caller_hash": caller,
            "p_workspace_id": workspace_id,
            "p_now": _now_iso(),
            "p_probe_limit": config.PUBLIC_PROBE_LIMIT_PER_HOUR,
            "p_event_id": new_id("pe", caller, _now_iso()),
        },
    )
    if answer.get("decision") == "over_budget":
        return int(answer.get("wait_seconds") or 3600)
    return None


def attempt_admission(
    db: Any,
    workspace_id: str,
    caller: str,
    submission: Dict[str, Any],
    config: Settings,
) -> Tuple[str, int]:
    """One transaction: repeat check, window count, record and admitted row."""
    now = _now_iso()
    message_key = hashlib.md5(
        " ".join(submission["text"].split()).casefold().encode("utf-8")
    ).hexdigest()
    answer = _rpc(
        db,
        "public_submission_attempt",
        {
            "p_workspace_id": workspace_id,
            "p_caller_hash": caller,
            "p_message_key": message_key,
            "p_message": submission["text"],
            "p_name": submission["name"],
            "p_email": submission["email"],
            "p_rating": submission["rating"],
            "p_record_id": new_id("fb", workspace_id, message_key, now),
            "p_dedupe_key": dedupe_key_for(workspace_id, submission["text"], now),
            "p_event_id": new_id("pe", caller, message_key, now),
            "p_now": now,
            "p_limit": config.PUBLIC_RATE_LIMIT_PER_HOUR,
        },
    )
    return str(answer.get("decision") or "failed"), int(answer.get("wait_seconds") or 0)


def _rpc(db: Any, name: str, params: Dict[str, Any]) -> Dict[str, Any]:
    """Call one function and return its single row."""
    if db is None:
        raise AppError(503, "database_unavailable", "The database is not configured.")
    rows = db.rpc(name, params).execute().data or []
    if not rows:
        raise AppError(503, "database_unavailable", "The submission could not be recorded.")
    row = rows[0] if isinstance(rows[0], dict) else {}
    return row


def _now_iso() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).isoformat()


def rate_limited(wait_seconds: int) -> AppError:
    """A 429 that carries the wait in the body **and** in the header."""
    minutes = max(1, round(wait_seconds / 60))
    return AppError(
        429,
        "rate_limited",
        f"Too many submissions from this connection. Try again in about {minutes} minute(s).",
        headers={"Retry-After": str(int(wait_seconds))},
    )


def unknown_door() -> AppError:
    """The one 404 shape: unknown, closed and weak slug are indistinguishable."""
    return not_found("This feedback link is not active.")
