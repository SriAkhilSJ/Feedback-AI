"""The two public-form functions against a real Postgres (`requires_test_db`).

These tests are the only thing that can prove the rate limit, because it is a claim
about concurrency and a stubbed RPC cannot test a lock. Without a database they are
**skipped and the claim is reported unproven** — never green.

Run them against a disposable database with 001–005 applied:

    $env:SUPABASE_TEST_URL = "postgresql://postgres:postgres@127.0.0.1:54322/postgres"
    python -m pytest backend/tests/test_public_sql.py
"""

import os
import threading
import uuid
from datetime import datetime, timedelta, timezone

import pytest

DATABASE_URL = os.getenv("SUPABASE_TEST_URL", "")

pytestmark = pytest.mark.skipif(
    not DATABASE_URL,
    reason=(
        "requires_test_db: SUPABASE_TEST_URL is not set, so the atomic-admission "
        "guarantee (NFR10.14) is UNPROVEN rather than passing"
    ),
)

WORKSPACE = "ws-sql-test"
CALLER = "caller-sql-test"


def _connect():
    psycopg = pytest.importorskip("psycopg")
    return psycopg.connect(DATABASE_URL)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _gate(conn, caller=CALLER, workspace=None, event_id=None):
    with conn.cursor() as cur:
        cur.execute(
            "select decision, wait_seconds from public.public_request_gate(%s, %s, %s, %s, %s)",
            (caller, workspace, _now(), 60, event_id or f"pe-{uuid.uuid4().hex}"),
        )
        return cur.fetchone()


def _admit(conn, message, message_key, caller=CALLER, limit=5):
    with conn.cursor() as cur:
        cur.execute(
            """select decision, wait_seconds from public.public_submission_attempt(
                   %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            (
                WORKSPACE, caller, message_key, message, None, None, None,
                f"fb-{uuid.uuid4().hex}", f"dk-{uuid.uuid4().hex}",
                f"pe-{uuid.uuid4().hex}", _now(), limit,
            ),
        )
        return cur.fetchone()


@pytest.fixture()
def conn():
    """A real connection, with a workspace of its own for the FK to satisfy."""
    with _connect() as connection:
        with connection.cursor() as cur:
            cur.execute(
                "insert into public.workspaces (id, name, slug, settings) "
                "values (%s, %s, %s, %s) on conflict (id) do nothing",
                (WORKSPACE, "SQL test", "sql-test-0123456789abcdef",
                 '{"allow_public_submissions": true}'),
            )
        connection.commit()
        yield connection
        with connection.cursor() as cur:
            cur.execute("delete from public.public_submission_events where caller_hash like %s", ("%sql-test%",))
            cur.execute("delete from public.feedback_records where workspace_id like %s", (WORKSPACE + "%",))
            cur.execute("delete from public.workspaces where id like %s", (WORKSPACE + "%",))
        connection.commit()


def test_ten_concurrent_submissions_admit_exactly_five(conn):
    """NFR10.14: the whole point of the lock. Ten distinct messages, one caller."""
    decisions = []
    lock = threading.Lock()

    def submit(index):
        with _connect() as own:
            _gate(own, event_id=f"pe-{uuid.uuid4().hex}")
            result = _admit(own, f"Message number {index}", f"mk-{index}-{uuid.uuid4().hex}")
            own.commit()
            with lock:
                decisions.append(result[0])

    threads = [threading.Thread(target=submit, args=(i,)) for i in range(10)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    with conn.cursor() as cur:
        cur.execute(
            "select count(*) from public.public_submission_events "
            "where workspace_id = %s and outcome = 'admitted'",
            (WORKSPACE,),
        )
        admitted = cur.fetchone()[0]

    assert decisions.count("stored") == 5
    assert decisions.count("rate_limited") == 5
    assert admitted == 5


def test_the_sixth_submission_reports_a_wait(conn):
    for index in range(5):
        _admit(conn, f"Filler {index}", f"mk-fill-{index}-{uuid.uuid4().hex}")
    conn.commit()

    decision, wait = _admit(conn, "One too many", f"mk-over-{uuid.uuid4().hex}")

    assert decision == "rate_limited"
    assert 0 < wait <= 3600


def test_a_repeat_is_answered_before_the_limit(conn):
    key = f"mk-repeat-{uuid.uuid4().hex}"
    first = _admit(conn, "Same words", key)
    conn.commit()
    second = _admit(conn, "Same words", key)

    assert first[0] == "stored"
    assert second[0] == "repeat"


def test_the_same_message_to_two_workspaces_stores_twice(conn):
    key = f"mk-cross-{uuid.uuid4().hex}"
    _admit(conn, "Shared words", key)
    conn.commit()

    other = WORKSPACE + "-b"
    with conn.cursor() as cur:
        cur.execute(
            "insert into public.workspaces (id, name, slug, settings) "
            "values (%s, %s, %s, %s) on conflict (id) do nothing",
            (other, "SQL test B", "sql-test-b-0123456789abcdef",
             '{"allow_public_submissions": true}'),
        )
        cur.execute("select decision from public.public_submission_attempt(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                    (other, CALLER, key, "Shared words", None, None, None,
                     f"fb-{uuid.uuid4().hex}", f"dk-{uuid.uuid4().hex}",
                     f"pe-{uuid.uuid4().hex}", _now(), 5))
        assert cur.fetchone()[0] == "stored"
    conn.commit()


def test_an_expired_row_is_swept_by_the_next_request(conn):
    stale = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()
    with conn.cursor() as cur:
        cur.execute(
            "insert into public.public_submission_events "
            "(id, workspace_id, caller_hash, outcome, message_key, accepted_at) "
            "values (%s, null, %s, 'request', null, %s)",
            (f"pe-stale-{uuid.uuid4().hex}", "probe-sql-test", stale),
        )
    conn.commit()

    _gate(conn)
    conn.commit()

    with conn.cursor() as cur:
        cur.execute("select count(*) from public.public_submission_events where caller_hash = %s", ("probe-sql-test",))
        assert cur.fetchone()[0] == 0


def test_the_functions_are_not_granted_to_the_browser_roles(conn):
    with conn.cursor() as cur:
        for name in ("public_request_gate", "public_submission_attempt"):
            cur.execute(
                "select coalesce(array_to_string(p.proacl, ','), 'default') "
                "from pg_proc p join pg_namespace n on n.oid = p.pronamespace "
                "where n.nspname = 'public' and p.proname = %s",
                (name,),
            )
            acl = cur.fetchone()[0]
            assert "anon=" not in acl and "authenticated=" not in acl, name
            assert "=X/" not in acl, f"{name} still granted to PUBLIC"


def test_the_ledger_has_rls_and_no_policy(conn):
    with conn.cursor() as cur:
        cur.execute(
            "select c.relrowsecurity, "
            "(select count(*) from pg_policies p where p.tablename = 'public_submission_events') "
            "from pg_class c join pg_namespace n on n.oid = c.relnamespace "
            "where n.nspname = 'public' and c.relname = 'public_submission_events'"
        )
        rls, policies = cur.fetchone()

    assert rls is True
    assert policies == 0


def test_an_accepted_submission_writes_one_record_and_one_admitted_row(conn):
    """R-08: the 201 path, end to end at the function level, on a real workspace."""
    decision, _ = _admit(conn, "The checkout crashed", f"mk-e2e-{uuid.uuid4().hex}")
    conn.commit()

    with conn.cursor() as cur:
        cur.execute(
            "select count(*) from public.feedback_records "
            "where workspace_id = %s and source = 'public'",
            (WORKSPACE,),
        )
        records = cur.fetchone()[0]
        cur.execute(
            "select count(*) from public.public_submission_events "
            "where workspace_id = %s and outcome = 'admitted'",
            (WORKSPACE,),
        )
        admitted = cur.fetchone()[0]

    assert decision == "stored"
    assert records == 1
    assert admitted == 1
