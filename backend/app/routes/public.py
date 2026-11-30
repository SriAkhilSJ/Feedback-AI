"""The public submission route (C2, C9, FR3.1–FR3.5, BR9).

The only unauthenticated write in the product. It resolves a workspace from the
slug alone — a bearer token or workspace header is ignored — spends one metered
request, validates, admits, and acknowledges. It returns no record id, no count and
no workspace fact.
"""

import logging
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from app.config import settings
from app.core.errors import AppError, invalid_input
from app.database import get_database
from app.services import public_form

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/public", tags=["Public"])


class PublicSubmissionBody(BaseModel):
    """The request body. No length constraints here: the validator answers 400.

    A pydantic constraint would answer 422, and the contract documents 400 with
    `detail.field` for every field refusal.
    """

    message: Optional[str] = None
    name: Optional[str] = None
    email: Optional[str] = None
    rating: Optional[int] = None


def _log(outcome: str, workspace: Optional[str] = None, **fields: Any) -> None:
    """One line per outcome. No address, no hash, no message, no name, no email."""
    parts = " ".join(f"{key}={value}" for key, value in fields.items())
    logger.info(
        "[public] outcome=%s workspace=%s at=%s %s",
        outcome,
        workspace or "-",
        public_form._now_iso(),
        parts,
    )


@router.post("/{workspace_slug}/feedback", status_code=201)
def submit_public_feedback(
    workspace_slug: str,
    body: PublicSubmissionBody,
    request: Request,
    db: Any = Depends(get_database),
) -> Dict[str, Any]:
    """Accept one anonymous submission for the workspace named in the URL."""
    problems = public_form.config_problems(settings)
    if problems:
        _log("unavailable")
        raise AppError(
            503,
            "database_unavailable",
            "The feedback form is not available right now.",
        )
    if not public_form.service_role_ready():
        # The functions are granted to service_role only; on the publishable key
        # every insert would be refused by RLS and the visitor would see an
        # unexplained 503 per submission (D7).
        _log("unavailable")
        raise AppError(
            503,
            "database_unavailable",
            "The feedback form is not available right now.",
        )

    workspace_id = public_form.open_door(db, workspace_slug)
    address = public_form.caller_address(request, settings)
    caller = public_form.caller_hash_for(address, settings.PUBLIC_RATE_LIMIT_SALT)

    # Every request is metered, and a refused door spends a unit: the 404 path is
    # not a free lookup oracle for the slug.
    wait = public_form.check_gate(db, caller, workspace_id, settings)
    if wait is not None:
        _log("rate_limited", workspace_id, wait=wait)
        raise public_form.rate_limited(wait)

    if workspace_id is None:
        _log("probe")
        raise public_form.unknown_door()

    try:
        submission = public_form.validate_submission(body.model_dump(), settings)
    except AppError as exc:
        _log("refused", workspace_id, field=exc.field or "-")
        raise

    decision, wait = public_form.attempt_admission(db, workspace_id, caller, submission, settings)

    if decision == "rate_limited":
        _log("rate_limited", workspace_id, wait=wait)
        raise public_form.rate_limited(wait)
    if decision == "repeat":
        _log("repeat_suppressed", workspace_id)
        return {"status": "accepted"}
    if decision != "stored":
        _log("unavailable", workspace_id)
        raise AppError(
            503, "database_unavailable", "The submission could not be recorded."
        )

    _log("accepted", workspace_id)
    return {"status": "accepted"}
