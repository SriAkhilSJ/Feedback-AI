"""The single filter (NFR1.1, NFR2.1, BR7.3).

Every read of a workspace-scoped table goes through :func:`scope`, and every
write through one of the ``scoped_*`` writers, which stamp ``workspace_id`` and
refuse a row that names a different one. A route that touches a table directly
is a defect: there is no second fence.

:func:`scope_public` is the one exception. It exists for the unauthenticated
public submission (BR7.4), which by definition has no session: it resolves the
workspace from the slug in the URL and refuses an unknown one with 404.

Two writes happen before any workspace-scoped session can exist — creating a
workspace and writing the creator's owner membership. They live in
``services/workspaces.py`` (called once from ``routes/workspaces.py``) beside
the one session-read helper in ``core/session.py``; both are named there rather
than scattered, so the fence has exactly one documented gap on each side.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Sequence, Tuple

from app.core.errors import AppError, not_found
from app.core.session import Session


@dataclass
class QueryResult:
    """The shape both the Supabase client and the local double return."""

    data: List[Dict[str, Any]] = field(default_factory=list)


class EmptyQuery:
    """A query that cannot match anything, used when a parent set is empty."""

    def execute(self) -> QueryResult:
        return QueryResult(data=[])


def _client(db: Any) -> Any:
    if db is None:
        raise AppError(503, "database_unavailable", "The database is not configured.")
    return db


def _check_workspace(row: Dict[str, Any], workspace_id: str) -> None:
    declared = row.get("workspace_id")
    if declared is not None and declared != workspace_id:
        raise AppError(
            403,
            "forbidden",
            "A row may not be written into another workspace.",
            field="workspace_id",
        )


def scope(
    db: Any, session: Session, table: str, columns: str = "*", count: Any = None
) -> Any:
    """Return a query on ``table`` already filtered to the session's workspace.

    ``count`` is PostgREST's `count=exact` (`"exact"`, `"planned"`, `"estimated"`):
    it asks for the filtered total in the response's `Content-Range` instead of
    inferring it from the rows returned, which is what lets a bounded read ask "how
    many are there" without loading them (NFR-SC3).
    """
    query = _client(db).table(table)
    selected = query.select(columns, count=count) if count else query.select(columns)
    return selected.eq("workspace_id", session.workspace_id)


def scope_user(db: Any, session: Session, table: str, columns: str = "*") -> Any:
    """Return a query on the caller's own rows, for `/auth/me` and `/workspaces`."""
    return _client(db).table(table).select(columns).eq("user_id", session.user_id)


def scope_public(db: Any, slug: str, table: str, columns: str = "*") -> Tuple[Any, Dict[str, Any]]:
    """Resolve a public workspace by slug and return a query filtered to it."""
    rows = (
        _client(db)
        .table("workspaces")
        .select("id,name,slug")
        .eq("slug", slug)
        .limit(1)
        .execute()
        .data
        or []
    )
    if not rows:
        raise not_found("That feedback link does not name a workspace.")
    workspace = rows[0]
    return _client(db).table(table).select(columns).eq("workspace_id", workspace["id"]), workspace


def scope_children(
    db: Any,
    session: Session,
    child_table: str,
    parent_table: str,
    parent_field: str,
    columns: str = "*",
) -> Any:
    """Return a query on ``child_table`` limited to rows whose parent is visible.

    Child tables that carry ``workspace_id`` use :func:`scope` directly; this
    helper is for a read that pivots through a parent id set and keeps the
    tenancy decision in one place instead of at each call site.
    """
    parent_ids = [
        row["id"] for row in scope(db, session, parent_table, columns="id").execute().data or []
    ]
    if not parent_ids:
        return EmptyQuery()
    return _client(db).table(child_table).select(columns).in_(parent_field, parent_ids)


def scoped_insert(db: Any, session: Session, table: str, row: Dict[str, Any]) -> Dict[str, Any]:
    """Insert one row into the session's workspace and return the stored row.

    An upsert on the primary key rather than a bare insert, so a retried request
    whose first attempt landed cannot collide with itself. Every caller supplies
    its own id, and an idempotent write is what lets the client retry a dropped
    connection (``core/db_retry.py``) without the risk of a duplicate.
    """
    payload = dict(row)
    _check_workspace(payload, session.workspace_id)
    payload["workspace_id"] = session.workspace_id
    result = _client(db).table(table).upsert(payload, on_conflict="id").execute()
    return (result.data or [payload])[0]


def scoped_insert_many(
    db: Any, session: Session, table: str, rows: Sequence[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """Insert a batch of rows, stamping the workspace on each.

    Upsert on the primary key for the same reason as :func:`scoped_insert`: the
    record ids are derived from the dedupe key, so re-sending the same batch
    stores the same rows instead of raising a duplicate-key error.
    """
    payload: List[Dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        _check_workspace(item, session.workspace_id)
        item["workspace_id"] = session.workspace_id
        payload.append(item)
    if not payload:
        return []
    result = _client(db).table(table).upsert(payload, on_conflict="id").execute()
    return result.data or payload


def scoped_upsert(
    db: Any,
    session: Session,
    table: str,
    rows: Sequence[Dict[str, Any]],
    on_conflict: str = "id",
) -> List[Dict[str, Any]]:
    """Upsert rows into the session's workspace on ``on_conflict``."""
    payload: List[Dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        _check_workspace(item, session.workspace_id)
        item["workspace_id"] = session.workspace_id
        payload.append(item)
    if not payload:
        return []
    result = _client(db).table(table).upsert(payload, on_conflict=on_conflict).execute()
    return result.data or payload


def scoped_update(
    db: Any, session: Session, table: str, row_id: str, patch: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """Update one row by id, only if it belongs to the session's workspace."""
    _check_workspace(patch, session.workspace_id)
    payload = {key: value for key, value in patch.items() if key != "workspace_id"}
    result = (
        _client(db)
        .table(table)
        .update(payload)
        .eq("workspace_id", session.workspace_id)
        .eq("id", row_id)
        .execute()
    )
    return result.data or []


def scoped_update_where(
    db: Any,
    session: Session,
    table: str,
    row_id: str,
    patch: Dict[str, Any],
    any_of: Dict[str, Sequence[Any]],
) -> List[Dict[str, Any]]:
    """Update one row by id, but only while it still matches every ``any_of`` set.

    The conditional write is what stops a background worker from overwriting a
    row another request already moved to a terminal state: an update that no
    longer matches returns no rows instead of clobbering the newer value.
    """
    _check_workspace(patch, session.workspace_id)
    payload = {key: value for key, value in patch.items() if key != "workspace_id"}
    query = (
        _client(db)
        .table(table)
        .update(payload)
        .eq("workspace_id", session.workspace_id)
        .eq("id", row_id)
    )
    for column, values in any_of.items():
        query = query.in_(column, list(values))
    result = query.execute()
    return result.data or []


def scoped_delete_where(db: Any, session: Session, table: str, **filters: Any) -> int:
    """Delete every row matching ``filters`` inside the session's workspace.

    Used where a run replaces the rows it owns (its mentions, its trend points)
    in one step; the workspace filter is still applied here, never at the call
    site.
    """
    query = (
        _client(db)
        .table(table)
        .delete()
        .eq("workspace_id", session.workspace_id)
    )
    for column, value in filters.items():
        query = query.eq(column, value)
    result = query.execute()
    return len(result.data or [])
