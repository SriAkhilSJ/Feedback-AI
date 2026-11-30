"""The fixed log fields this Unit's two events are written with (NFR-O4).

One vocabulary, one timestamp format. `at=` is UTC with a `Z` suffix rather than
`+00:00`, because these lines are read by `grep` and by whatever the host's log
viewer calls a query, and an offset that varies with the writer's locale is the
one field that silently stops matching.
"""

from datetime import datetime, timezone


def at_now() -> str:
    """`2026-11-29T09:52:11Z` — second precision, always UTC."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
