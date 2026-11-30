import logging
from typing import Any, Dict, Optional

from app.config import settings

logger = logging.getLogger(__name__)

supabase_client: Any = None
#: True only when the client was built with the service-role key. The public
#: feedback form writes through functions granted to `service_role` alone, so a
#: deployment on the publishable key must refuse rather than fail per submission.
using_service_role: bool = False

try:
    if settings.SUPABASE_URL and (settings.SUPABASE_SERVICE_ROLE_KEY or settings.SUPABASE_KEY):
        from supabase import create_client

        from app.core.db_retry import RetryingClient

        using_service_role = bool(settings.SUPABASE_SERVICE_ROLE_KEY)
        key_to_use = settings.SUPABASE_SERVICE_ROLE_KEY if settings.SUPABASE_SERVICE_ROLE_KEY else settings.SUPABASE_KEY
        supabase_client = RetryingClient(create_client(settings.SUPABASE_URL, key_to_use))
        logger.info("Supabase client constructed (service_role=%s).", using_service_role)
    else:
        logger.warning("Supabase credentials not set. Every workspace call will fail until they are.")
except Exception as exc:  # pragma: no cover - only reachable with a broken dependency set
    logger.error("Error initializing Supabase client: %s", exc)
    supabase_client = None


def get_db() -> Any:
    """Return the module-level Supabase client, or None when unconfigured."""
    return supabase_client


def get_database() -> Any:
    """FastAPI dependency returning the database client.

    Routes depend on this rather than on the module global so a test can
    override it with a local double through ``app.dependency_overrides``.
    """
    return supabase_client


def get_token_user(db: Any, token: str) -> Optional[Dict[str, str]]:
    """Resolve a bearer token to ``{"id", "email"}``.

    Supabase returns a ``UserResponse`` in v2 and a plain dict in other client
    versions, so both shapes are read here. Any failure is a failed
    authentication, never a 500: an unverifiable token is simply not a session.
    """
    if db is None or not token:
        return None
    try:
        response = db.auth.get_user(token)
    except Exception as exc:
        logger.info("Token verification failed: %s", type(exc).__name__)
        return None

    user = response.get("user") if isinstance(response, dict) else getattr(response, "user", None)
    if user is None:
        return None
    if isinstance(user, dict):
        user_id = user.get("id")
        email = user.get("email") or ""
    else:
        user_id = getattr(user, "id", None)
        email = getattr(user, "email", "") or ""
    if not user_id:
        return None
    return {"id": str(user_id), "email": str(email)}


def check_database_connection(db: Any) -> bool:
    """Report connectivity from a real query, not from client construction.

    BR8.1: a constructed client never reports healthy. The query is deliberately
    trivial so it never depends on a table the caller's role can or cannot read
    beyond the one row it asks for.
    """
    if db is None:
        return False
    try:
        db.table("workspaces").select("id").limit(1).execute()
        return True
    except Exception as exc:
        logger.warning("Database connectivity check failed: %s", type(exc).__name__)
        return False
