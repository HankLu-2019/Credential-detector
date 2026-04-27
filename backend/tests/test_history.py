"""Tests for GET /api/v1/history — admin scan history endpoint."""
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.db.models import Scan, Finding


# ── Helpers ───────────────────────────────────────────────────────────────────

def make_scan(repository="org/repo", commit_hash="abc123", status="completed",
              gerrit_change_number=None, gerrit_vote_status=None):
    scan = MagicMock(spec=Scan)
    scan.id = uuid.uuid4()
    scan.repository = repository
    scan.commit_hash = commit_hash
    scan.status = status
    scan.created_at = datetime(2024, 1, 15, 10, 0, 0, tzinfo=timezone.utc)
    scan.gerrit_change_number = gerrit_change_number
    scan.gerrit_patchset_number = None
    scan.gerrit_vote_status = gerrit_vote_status
    return scan


def make_db_with_scans(scans: list, total: int = None):
    """Return an AsyncMock db that yields a count then the scan list."""
    db = AsyncMock()
    count_result = MagicMock()
    count_result.scalar_one.return_value = total if total is not None else len(scans)

    scans_result = MagicMock()
    scans_result.scalars.return_value = scans

    findings_result = MagicMock()
    findings_result.all.return_value = []

    db.execute.side_effect = [count_result, scans_result, findings_result]
    return db


# ── list_scans_history CRUD tests ─────────────────────────────────────────────

@pytest.mark.asyncio
async def test_list_scans_history_returns_all_when_no_filters():
    from app.db.crud import list_scans_history

    scan1 = make_scan(repository="org/repo-a")
    scan2 = make_scan(repository="org/repo-b")
    db = make_db_with_scans([scan1, scan2])

    total, items = await list_scans_history(db)

    assert total == 2
    assert len(items) == 2
    assert items[0]["repository"] == "org/repo-a"
    assert items[0]["findings_total"] == 0


@pytest.mark.asyncio
async def test_list_scans_history_empty_result():
    from app.db.crud import list_scans_history

    db = make_db_with_scans([], total=0)
    total, items = await list_scans_history(db)

    assert total == 0
    assert items == []


@pytest.mark.asyncio
async def test_list_scans_history_respects_page_size():
    from app.db.crud import list_scans_history

    scans = [make_scan(repository=f"org/repo-{i}") for i in range(3)]
    db = make_db_with_scans(scans, total=50)

    total, items = await list_scans_history(db, page=2, page_size=3)

    assert total == 50
    assert len(items) == 3


@pytest.mark.asyncio
async def test_list_scans_history_aggregates_finding_counts():
    from app.db.crud import list_scans_history

    scan = make_scan()
    db = AsyncMock()

    count_result = MagicMock()
    count_result.scalar_one.return_value = 1

    scans_result = MagicMock()
    scans_result.scalars.return_value = [scan]

    finding_row_high_active = MagicMock()
    finding_row_high_active.scan_id = scan.id
    finding_row_high_active.severity = "high"
    finding_row_high_active.status = "active"
    finding_row_high_active.cnt = 2

    finding_row_medium_fp = MagicMock()
    finding_row_medium_fp.scan_id = scan.id
    finding_row_medium_fp.severity = "medium"
    finding_row_medium_fp.status = "false_positive"
    finding_row_medium_fp.cnt = 1

    findings_result = MagicMock()
    findings_result.all.return_value = [finding_row_high_active, finding_row_medium_fp]

    db.execute.side_effect = [count_result, scans_result, findings_result]

    total, items = await list_scans_history(db)

    assert len(items) == 1
    item = items[0]
    assert item["findings_total"] == 3
    assert item["findings_high"] == 2
    assert item["findings_medium"] == 1
    assert item["findings_low"] == 0
    assert item["findings_active"] == 2
    assert item["findings_false_positive"] == 1


@pytest.mark.asyncio
async def test_list_scans_history_scan_with_no_findings_uses_zero_counts():
    from app.db.crud import list_scans_history

    scan = make_scan()
    db = AsyncMock()

    count_result = MagicMock()
    count_result.scalar_one.return_value = 1

    scans_result = MagicMock()
    scans_result.scalars.return_value = [scan]

    findings_result = MagicMock()
    findings_result.all.return_value = []  # no findings for this scan

    db.execute.side_effect = [count_result, scans_result, findings_result]

    total, items = await list_scans_history(db)

    item = items[0]
    assert item["findings_total"] == 0
    assert item["findings_high"] == 0
    assert item["findings_pending_review"] == 0


# ── list_repositories CRUD tests ─────────────────────────────────────────────

@pytest.mark.asyncio
async def test_list_repositories_returns_sorted_distinct_names():
    from app.db.crud import list_repositories

    db = AsyncMock()
    result = MagicMock()
    result.all.return_value = [("org/repo-a",), ("org/repo-b",)]
    db.execute.return_value = result

    repos = await list_repositories(db)
    assert repos == ["org/repo-a", "org/repo-b"]


@pytest.mark.asyncio
async def test_list_repositories_empty():
    from app.db.crud import list_repositories

    db = AsyncMock()
    result = MagicMock()
    result.all.return_value = []
    db.execute.return_value = result

    repos = await list_repositories(db)
    assert repos == []


# ── GET /history/repositories endpoint tests ─────────────────────────────────

@pytest.mark.asyncio
async def test_get_repositories_requires_security_team_role():
    from fastapi.testclient import TestClient
    from app.main import app
    from app.auth.auth import get_current_user
    from app.db.database import get_db
    from app.db.models import User

    developer = MagicMock(spec=User)
    developer.role = "developer"
    developer.username = "dev"

    async def override_user():
        return developer

    async def override_db():
        yield AsyncMock()

    app.dependency_overrides[get_current_user] = override_user
    app.dependency_overrides[get_db] = override_db

    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/api/v1/history/repositories")

    app.dependency_overrides.clear()
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_get_repositories_returns_list_for_security_team():
    from fastapi.testclient import TestClient
    from app.main import app
    from app.auth.auth import get_current_user
    from app.db.database import get_db
    from app.db.models import User

    admin = MagicMock(spec=User)
    admin.role = "security_team"
    admin.username = "admin"

    db = AsyncMock()
    result = MagicMock()
    result.all.return_value = [("org/auth-service",), ("org/payments",)]
    db.execute.return_value = result

    async def override_user():
        return admin

    async def override_db():
        yield db

    app.dependency_overrides[get_current_user] = override_user
    app.dependency_overrides[get_db] = override_db

    client = TestClient(app)
    response = client.get("/api/v1/history/repositories")

    app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == ["org/auth-service", "org/payments"]


# ── GET /history endpoint tests ───────────────────────────────────────────────

@pytest.mark.asyncio
async def test_get_history_requires_security_team_role():
    """Non-security_team user gets 403."""
    from fastapi.testclient import TestClient
    from app.main import app
    from app.auth.auth import get_current_user
    from app.db.database import get_db
    from app.db.models import User

    developer = MagicMock(spec=User)
    developer.role = "developer"
    developer.username = "dev"

    async def override_user():
        return developer

    async def override_db():
        yield AsyncMock()

    app.dependency_overrides[get_current_user] = override_user
    app.dependency_overrides[get_db] = override_db

    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/api/v1/history")

    app.dependency_overrides.clear()
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_get_history_returns_paginated_response_for_security_team():
    """security_team user gets paginated scan history."""
    from fastapi.testclient import TestClient
    from app.main import app
    from app.auth.auth import get_current_user
    from app.db.database import get_db
    from app.db.models import User

    admin = MagicMock(spec=User)
    admin.role = "security_team"
    admin.username = "admin"

    scan = make_scan()
    db = make_db_with_scans([scan], total=1)

    async def override_user():
        return admin

    async def override_db():
        yield db

    app.dependency_overrides[get_current_user] = override_user
    app.dependency_overrides[get_db] = override_db

    client = TestClient(app)
    response = client.get("/api/v1/history")

    app.dependency_overrides.clear()

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["page"] == 1
    assert body["total_pages"] == 1
    assert len(body["items"]) == 1
    assert body["items"][0]["repository"] == "org/repo"


@pytest.mark.asyncio
async def test_get_history_pagination_params_forwarded():
    """page and page_size query params are passed through."""
    from fastapi.testclient import TestClient
    from app.main import app
    from app.auth.auth import get_current_user
    from app.db.database import get_db
    from app.db.models import User

    admin = MagicMock(spec=User)
    admin.role = "security_team"
    admin.username = "admin"

    db = make_db_with_scans([], total=45)

    async def override_user():
        return admin

    async def override_db():
        yield db

    app.dependency_overrides[get_current_user] = override_user
    app.dependency_overrides[get_db] = override_db

    client = TestClient(app)
    response = client.get("/api/v1/history?page=3&page_size=10")

    app.dependency_overrides.clear()

    assert response.status_code == 200
    body = response.json()
    assert body["page"] == 3
    assert body["page_size"] == 10
    assert body["total"] == 45
    assert body["total_pages"] == 5  # ceil(45/10)


@pytest.mark.asyncio
async def test_get_history_empty_result_when_no_scans():
    """Empty database returns total=0, items=[], total_pages=0."""
    from fastapi.testclient import TestClient
    from app.main import app
    from app.auth.auth import get_current_user
    from app.db.database import get_db
    from app.db.models import User

    admin = MagicMock(spec=User)
    admin.role = "security_team"
    admin.username = "admin"

    db = make_db_with_scans([], total=0)

    async def override_user():
        return admin

    async def override_db():
        yield db

    app.dependency_overrides[get_current_user] = override_user
    app.dependency_overrides[get_db] = override_db

    client = TestClient(app)
    response = client.get("/api/v1/history")

    app.dependency_overrides.clear()

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 0
    assert body["items"] == []
    assert body["total_pages"] == 0
