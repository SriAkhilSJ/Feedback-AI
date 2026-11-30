"""Retry a dropped database connection instead of failing a whole run (NFR2.1).

PostgREST is reached over HTTPS, so a connection reset mid-response is a network
event rather than a data error. Without this wrapper one reset four seconds into
a run marked the run failed, and the person saw only "RemoteProtocolError" with
no way forward.

Only transport failures are retried. Every write this app makes is idempotent —
an upsert keyed on a primary key, a delete of the rows a run owns, or an update
filtered by id and workspace — so repeating a request that may already have
landed cannot double-write.

The wrapper is installed once, on the client in ``app/database.py``, so the
protection covers reads and writes at every call site without each one opting in.
"""

import logging
import time
from typing import Any

import httpx

logger = logging.getLogger(__name__)

# One retry is not enough for a reset that happens while a pool reconnects, and
# four attempts over ~1.4 s stays well inside the run's stall window.
ATTEMPTS = 3
BACKOFF_SECONDS = (0.2, 0.6)


def _run(query_execute: Any, label: str) -> Any:
    """Call ``query_execute`` and retry the transport failures it raises."""
    for attempt in range(ATTEMPTS):
        try:
            return query_execute()
        except httpx.TransportError as exc:
            if attempt == ATTEMPTS - 1:
                raise
            logger.warning(
                "Database call %s failed (%s); retrying %d of %d.",
                label,
                type(exc).__name__,
                attempt + 1,
                ATTEMPTS - 1,
            )
            time.sleep(BACKOFF_SECONDS[min(attempt, len(BACKOFF_SECONDS) - 1)])
    return None


class RetryingQuery:
    """A query builder whose ``execute`` retries a dropped connection."""

    def __init__(self, query: Any, label: str) -> None:
        self._query = query
        self._label = label

    def __getattr__(self, name: str) -> Any:
        attribute = getattr(self._query, name)
        if not callable(attribute):
            return attribute

        def chain(*args: Any, **kwargs: Any) -> "RetryingQuery":
            # Builder methods return the query itself, so the wrapped object
            # stays the thing being extended.
            return RetryingQuery(attribute(*args, **kwargs), self._label)

        return chain

    def execute(self) -> Any:
        """Run the query, retrying a transport failure."""
        return _run(self._query.execute, self._label)


class RetryingClient:
    """The Supabase client with ``table`` and ``rpc`` builders wrapped.

    ``auth`` and the rest are passed straight through: they are not the
    PostgREST path this wrapper exists for.
    """

    def __init__(self, client: Any) -> None:
        self._client = client

    def __getattr__(self, name: str) -> Any:
        attribute = getattr(self._client, name)
        if name not in ("table", "rpc"):
            return attribute

        def builder(*args: Any, **kwargs: Any) -> RetryingQuery:
            label = f"{name} {args[0]}" if args else name
            return RetryingQuery(attribute(*args, **kwargs), label)

        return builder
