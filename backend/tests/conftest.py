"""Fixtures for the whole backend suite.

No fixture reaches Supabase or the model: ``fake_db`` replaces the client and
``stub_provider`` replaces the provider, so a test can assert on the payload that
would have been sent without ever sending it.
"""

import sys
from pathlib import Path
from typing import Any, Callable, Dict, List

import pytest
from fastapi.testclient import TestClient

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.failures import ProviderError  # noqa: E402
from app.config import settings  # noqa: E402
from app.core.session import Session  # noqa: E402
from app.database import get_database  # noqa: E402
from app.main import create_app  # noqa: E402
from app.services import runs  # noqa: E402
from app.services.analysis import get_provider_factory  # noqa: E402
from support.fake_db import FakeDB  # noqa: E402

WORKSPACE_A = "ws-a"
WORKSPACE_B = "ws-b"
USER_OWNER = "11111111-1111-1111-1111-111111111111"
USER_ADMIN = "22222222-2222-2222-2222-222222222222"
USER_MEMBER = "33333333-3333-3333-3333-333333333333"
USER_OUTSIDER = "44444444-4444-4444-4444-444444444444"
USER_NEW = "55555555-5555-5555-5555-555555555555"

TOKEN_OWNER = "token-owner"
TOKEN_ADMIN = "token-admin"
TOKEN_MEMBER = "token-member"
TOKEN_OUTSIDER = "token-outsider"
TOKEN_NEW = "token-new"


class RunQueue:
    """A scheduler that holds each job until the test runs it."""

    def __init__(self) -> None:
        self.jobs: List[Callable[[], None]] = []

    def schedule(self, work: Callable[[], None]) -> None:
        self.jobs.append(work)

    def run_all(self) -> None:
        while self.jobs:
            job = self.jobs.pop(0)
            job()

    def __call__(self, work: Callable[[], None]) -> None:
        self.schedule(work)


class StubProvider:
    """The provider every test sees: deterministic, and it records its calls."""

    name = "stub"

    def __init__(self) -> None:
        self.calls: List[str] = []
        self.overrides: Dict[str, Dict[str, Any]] = {}
        self.fail_times = 0
        self.error = ProviderError("stub provider failed", retryable=False)
        self.closed = False

    def close(self) -> None:
        """Record that the run closed the client it was given."""
        self.closed = True

    def classify(self, text: str) -> Dict[str, Any]:
        self.calls.append(text)
        if self.fail_times > 0:
            self.fail_times -= 1
            raise self.error

        if text in self.overrides:
            return dict(self.overrides[text])

        lowered = text.lower()
        if "love" in lowered or "great" in lowered or "fast" in lowered or "quick" in lowered:
            score = 0.8
        elif "broken" in lowered or "slow" in lowered or "crash" in lowered or "late" in lowered:
            score = -0.8
        else:
            score = 0.0

        category = "Delivery" if "deliver" in lowered else "Support"
        words = lowered.replace(",", " ").split()
        key_phrase = " ".join(words[:3])
        return {"score": score, "category": category, "key_phrase": key_phrase}


@pytest.fixture(autouse=True)
def _no_worker_carries_over():
    """Every test starts and ends with no worker thread registered.

    The registry is process-global by nature, so a test that starts a run and
    never drains the queue would otherwise make the next test's first press a
    409 for the wrong reason.
    """
    runs.reset_live_workers()
    yield
    runs.reset_live_workers()


@pytest.fixture
def fake_db() -> FakeDB:
    """Two tenants, one role each, plus an account with no workspace yet."""
    db = FakeDB(
        tables={
            "workspaces": [
                {
                    "id": WORKSPACE_A,
                    "name": "Alpha Coffee",
                    "slug": "alpha-coffee",
                    "description": "A",
                    "created_at": "2026-01-01T00:00:00+00:00",
                },
                {
                    "id": WORKSPACE_B,
                    "name": "Beta Books",
                    "slug": "beta-books",
                    "description": "B",
                    "created_at": "2026-01-01T00:00:00+00:00",
                },
            ],
            "memberships": [
                {
                    "id": "mem-owner",
                    "workspace_id": WORKSPACE_A,
                    "user_id": USER_OWNER,
                    "role": "owner",
                },
                {
                    "id": "mem-admin",
                    "workspace_id": WORKSPACE_A,
                    "user_id": USER_ADMIN,
                    "role": "admin",
                },
                {
                    "id": "mem-member",
                    "workspace_id": WORKSPACE_A,
                    "user_id": USER_MEMBER,
                    "role": "member",
                },
                {
                    "id": "mem-outsider",
                    "workspace_id": WORKSPACE_B,
                    "user_id": USER_OUTSIDER,
                    "role": "owner",
                },
            ],
        }
    )
    db.add_token(TOKEN_OWNER, USER_OWNER, "owner@alpha.test")
    db.add_token(TOKEN_ADMIN, USER_ADMIN, "admin@alpha.test")
    db.add_token(TOKEN_MEMBER, USER_MEMBER, "member@alpha.test")
    db.add_token(TOKEN_OUTSIDER, USER_OUTSIDER, "owner@beta.test")
    db.add_token(TOKEN_NEW, USER_NEW, "new@example.test")
    return db


@pytest.fixture
def stub_provider() -> StubProvider:
    return StubProvider()


@pytest.fixture
def run_queue() -> RunQueue:
    return RunQueue()


@pytest.fixture
def app(fake_db: FakeDB, stub_provider: StubProvider, run_queue: RunQueue):
    application = create_app()
    application.dependency_overrides[get_database] = lambda: fake_db
    application.dependency_overrides[get_provider_factory] = lambda: (lambda: stub_provider)
    application.dependency_overrides[runs.get_run_scheduler] = lambda: run_queue.schedule
    return application


@pytest.fixture
def client(app) -> TestClient:
    return TestClient(app)


@pytest.fixture
def owner_headers() -> Dict[str, str]:
    return {"Authorization": f"Bearer {TOKEN_OWNER}", "X-Workspace-Id": WORKSPACE_A}


@pytest.fixture
def admin_headers() -> Dict[str, str]:
    return {"Authorization": f"Bearer {TOKEN_ADMIN}", "X-Workspace-Id": WORKSPACE_A}


@pytest.fixture
def member_headers() -> Dict[str, str]:
    return {"Authorization": f"Bearer {TOKEN_MEMBER}", "X-Workspace-Id": WORKSPACE_A}


@pytest.fixture
def outsider_headers() -> Dict[str, str]:
    return {"Authorization": f"Bearer {TOKEN_OUTSIDER}", "X-Workspace-Id": WORKSPACE_B}


@pytest.fixture
def owner_session() -> Session:
    return Session(
        user_id=USER_OWNER,
        email="owner@alpha.test",
        workspace_id=WORKSPACE_A,
        workspace_slug="alpha-coffee",
        workspace_name="Alpha Coffee",
        role="owner",
    )


@pytest.fixture
def member_session() -> Session:
    return Session(
        user_id=USER_MEMBER,
        email="member@alpha.test",
        workspace_id=WORKSPACE_A,
        workspace_slug="alpha-coffee",
        workspace_name="Alpha Coffee",
        role="member",
    )


GOOD_CSV = "\n".join(
    [
        "text,date,rating,customer_name",
        '"Support was slow to reply",2024-11-01,2,Ada Lovelace',
        '"Support was slow again today",2024-11-02,1,Ada Lovelace',
        '"I love the new checkout flow",2024-11-03,5,Grace Hopper',
        '"It is fine",2024-11-04,3,',
        '"Delivery arrived broken and late",2024-11-05,1,Alan Turing',
        '"I love the quick support",2024-11-06,5,Grace Hopper',
    ]
)

MALFORMED_CSV = "\n".join(
    [
        "text,date",
        '"Good phone call",2024-11-01',
        '"" ,2024-11-02',
        '"   ",2024-11-03',
    ]
)

DATELESS_CSV = "\n".join(
    [
        "Feedback",
        '"Checkout was quick"',
        '"Checkout was quick"',
    ]
)

NO_TEXT_CSV = "\n".join(
    [
        "id,score",
        "1,5",
        "2,4",
    ]
)


@pytest.fixture(autouse=True)
def _public_form_is_configured(monkeypatch):
    """Every test runs with the public form's required settings present.

    `/health` answers 503 when they are missing — that is the point of the deploy
    gate — so a test that wants the degraded state clears them itself rather than
    every other test inheriting it. The service-role flag is set here too: it comes
    from the database client, which a test replaces with a double, and without this
    the suite would depend on a gitignored `.env` being present (review-02).
    """
    from app import database

    monkeypatch.setattr(settings, "PUBLIC_RATE_LIMIT_SALT", "s" * 32)
    monkeypatch.setattr(settings, "TRUST_PROXY_HEADERS", "1")
    monkeypatch.setattr(database, "using_service_role", True)
    yield


@pytest.fixture
def csv_folder() -> Dict[str, bytes]:
    """A good file, a partial one, a date-less one, a corrupt one and a bad header."""
    return {
        "good.csv": GOOD_CSV.encode("utf-8"),
        "malformed.csv": MALFORMED_CSV.encode("utf-8"),
        "dateless.csv": DATELESS_CSV.encode("utf-8"),
        "corrupt.csv": b"\xff\xfe\x00\x81binary\x00data",
        "no-text-column.csv": NO_TEXT_CSV.encode("utf-8"),
    }


def uploads_payload(folder: Dict[str, bytes], names: List[str]) -> List[tuple]:
    """Build the multipart ``files`` list TestClient expects."""
    return [("files", (name, folder[name], "text/csv")) for name in names]
