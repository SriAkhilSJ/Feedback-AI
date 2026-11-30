"""An in-memory stand-in for the Supabase/PostgREST builder, for tests only.

Production code talks to Supabase; the tests need the same query surface without
a network. This double implements exactly the calls ``app/core/scope.py`` and the
services make, so a query that works here is one the real client accepts.
"""

from typing import Any, Dict, Iterable, List, Optional


class FakeResult:
    """What ``execute()`` returns, matching the real client's ``.data``.

    ``count`` mirrors PostgREST's `Content-Range` total: present only when the query
    asked for one with `count=`, and `None` otherwise — including the case a real
    driver hits when the header is missing.
    """

    def __init__(self, data: List[Dict[str, Any]], count: Optional[int] = None) -> None:
        self.data = data
        self.count = count


class FakeQuery:
    """A single chained query against the double."""

    def __init__(self, db: "FakeDB", table: str) -> None:
        self._db = db
        self._table = table
        self._op = "select"
        self._columns = "*"
        self._filters: List[tuple] = []
        self._order: List[tuple] = []
        self._limit: Optional[int] = None
        self._payload: Any = None
        self._on_conflict = "id"
        self._count: Optional[str] = None

    # -- builder surface -------------------------------------------------
    def select(self, columns: str = "*", count: Optional[str] = None) -> "FakeQuery":
        self._op = "select"
        self._columns = columns
        self._count = count
        return self

    def eq(self, column: str, value: Any) -> "FakeQuery":
        self._filters.append(("eq", column, value))
        return self

    def in_(self, column: str, values: Iterable[Any]) -> "FakeQuery":
        self._filters.append(("in", column, list(values)))
        return self

    def is_(self, column: str, value: Any) -> "FakeQuery":
        self._filters.append(("is", column, value))
        return self

    def gt(self, column: str, value: Any) -> "FakeQuery":
        """Keyset paging: strictly greater than, as PostgREST's `gt` is."""
        self._filters.append(("gt", column, value))
        return self

    def order(self, column: str, desc: bool = False) -> "FakeQuery":
        self._order.append((column, desc))
        return self

    def limit(self, count: int) -> "FakeQuery":
        self._limit = count
        return self

    def insert(self, rows: Any) -> "FakeQuery":
        self._op = "insert"
        self._payload = list(rows) if isinstance(rows, list) else [rows]
        return self

    def upsert(self, rows: Any, on_conflict: str = "id") -> "FakeQuery":
        self._op = "upsert"
        self._payload = list(rows) if isinstance(rows, list) else [rows]
        self._on_conflict = on_conflict
        return self

    def update(self, patch: Dict[str, Any]) -> "FakeQuery":
        self._op = "update"
        self._payload = dict(patch)
        return self

    def delete(self) -> "FakeQuery":
        self._op = "delete"
        return self

    # -- execution -------------------------------------------------------
    def _matches(self, row: Dict[str, Any]) -> bool:
        for kind, column, value in self._filters:
            if kind == "eq":
                if row.get(column) != value:
                    return False
            elif kind == "in":
                if row.get(column) not in value:
                    return False
            elif kind == "gt":
                current = row.get(column)
                if current is None or not current > value:
                    return False
            elif kind == "is":
                if value is None:
                    if row.get(column) is not None:
                        return False
                elif row.get(column) != value:
                    return False
        return True

    def _project(self, row: Dict[str, Any]) -> Dict[str, Any]:
        if self._columns == "*":
            return dict(row)
        wanted = [column.strip() for column in self._columns.split(",") if column.strip()]
        return {column: row.get(column) for column in wanted}

    def execute(self) -> FakeResult:
        rows = self._db.tables.setdefault(self._table, [])

        failure = self._db.take_failure(self._table, self._op)
        if failure is not None:
            raise failure

        if self._op in ("insert", "upsert"):
            stored: List[Dict[str, Any]] = []
            for item in self._payload or []:
                record = dict(item)
                if self._op == "upsert":
                    keys = [key.strip() for key in self._on_conflict.split(",")]
                    existing = next(
                        (row for row in rows if all(row.get(key) == record.get(key) for key in keys)),
                        None,
                    )
                    if existing is not None:
                        existing.update(record)
                        stored.append(dict(existing))
                        continue
                rows.append(record)
                stored.append(record)
            return FakeResult([dict(row) for row in stored])

        if self._op == "update":
            updated = []
            for row in rows:
                if self._matches(row):
                    row.update(self._payload or {})
                    updated.append(dict(row))
            return FakeResult(updated)

        if self._op == "delete":
            removed = [row for row in rows if self._matches(row)]
            self._db.tables[self._table] = [row for row in rows if not self._matches(row)]
            return FakeResult([dict(row) for row in removed])

        matched = [row for row in rows if self._matches(row)]
        total = len(matched) if self._count else None
        for column, desc in reversed(self._order):
            matched.sort(
                key=lambda row: (row.get(column) is None, row.get(column, "")),
                reverse=desc,
            )
        if self._limit is not None:
            matched = matched[: self._limit]
        return FakeResult([self._project(row) for row in matched], count=total)


class FakeAuth:
    """Token verification, mirroring ``db.auth.get_user``."""

    def __init__(self, db: "FakeDB") -> None:
        self._db = db

    def get_user(self, token: str) -> Dict[str, Any]:
        user = self._db.tokens.get(token)
        if user is None:
            raise PermissionError("invalid JWT")
        return {"user": {"id": user["id"], "email": user["email"]}}


class FakeDB:
    """A database with tables, tokens and the same builder entry point."""

    def __init__(self, tables: Optional[Dict[str, List[Dict[str, Any]]]] = None) -> None:
        self.tables: Dict[str, List[Dict[str, Any]]] = {
            name: [dict(row) for row in rows] for name, rows in (tables or {}).items()
        }
        self.tokens: Dict[str, Dict[str, str]] = {}
        self.auth = FakeAuth(self)
        # (table, operation) -> exception, so a test can make one write fail the
        # way a constraint or a dropped connection would.
        self.failures: Dict[tuple, Exception] = {}

    def fail_on(self, table: str, operation: str, error: Exception) -> None:
        """Make the next ``operation`` on ``table`` raise ``error`` once."""
        self.failures[(table, operation)] = error

    def take_failure(self, table: str, operation: str) -> Optional[Exception]:
        return self.failures.pop((table, operation), None)

    def table(self, name: str) -> FakeQuery:
        self.tables.setdefault(name, [])
        return FakeQuery(self, name)

    def rows(self, name: str) -> List[Dict[str, Any]]:
        """Direct read for assertions."""
        return self.tables.setdefault(name, [])

    def add_token(self, token: str, user_id: str, email: str) -> None:
        self.tokens[token] = {"id": user_id, "email": email}
