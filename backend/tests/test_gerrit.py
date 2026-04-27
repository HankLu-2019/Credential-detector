"""Tests for app/core/gerrit.py — Gerrit vote integration."""
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import httpx

from app.core.gerrit import _count_active_findings, maybe_vote_gerrit
from app.db.models import Scan


# ── Helpers ───────────────────────────────────────────────────────────────────

def make_scan(change_number=12345, patchset_number=3, vote_status="pending"):
    scan = MagicMock(spec=Scan)
    scan.id = uuid.uuid4()
    scan.gerrit_change_number = change_number
    scan.gerrit_patchset_number = patchset_number
    scan.gerrit_vote_status = vote_status
    return scan


# ── _count_active_findings ────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_count_active_findings_returns_zero_when_all_resolved():
    db = AsyncMock()
    scalar_result = MagicMock()
    scalar_result.scalar.return_value = 0
    db.execute.return_value = scalar_result

    count = await _count_active_findings(db, uuid.uuid4())
    assert count == 0


@pytest.mark.asyncio
async def test_count_active_findings_returns_n_when_some_active():
    db = AsyncMock()
    scalar_result = MagicMock()
    scalar_result.scalar.return_value = 3
    db.execute.return_value = scalar_result

    count = await _count_active_findings(db, uuid.uuid4())
    assert count == 3


# ── maybe_vote_gerrit — skip paths ────────────────────────────────────────────

@pytest.mark.asyncio
async def test_no_vote_when_gerrit_url_not_configured():
    scan = make_scan()
    db = AsyncMock()

    with patch("app.core.gerrit.get_settings") as mock_settings:
        mock_settings.return_value.gerrit_url = ""
        mock_settings.return_value.gerrit_user = "ci"
        mock_settings.return_value.gerrit_http_password = "secret"
        mock_settings.return_value.gerrit_label = "Credential-Check"
        mock_settings.return_value.gerrit_ssl_verify = True

        await maybe_vote_gerrit(scan, db)

    db.execute.assert_not_called()


@pytest.mark.asyncio
async def test_no_vote_when_scan_has_no_change_number():
    scan = make_scan(change_number=None)
    db = AsyncMock()

    with patch("app.core.gerrit.get_settings") as mock_settings:
        mock_settings.return_value.gerrit_url = "https://gerrit.example.com"
        mock_settings.return_value.gerrit_user = "ci"
        mock_settings.return_value.gerrit_http_password = "secret"
        mock_settings.return_value.gerrit_label = "Credential-Check"
        mock_settings.return_value.gerrit_ssl_verify = True

        await maybe_vote_gerrit(scan, db)

    db.execute.assert_not_called()


@pytest.mark.asyncio
async def test_no_vote_when_active_findings_remain():
    scan = make_scan()
    db = AsyncMock()
    scalar_result = MagicMock()
    scalar_result.scalar.return_value = 2  # still 2 active findings
    db.execute.return_value = scalar_result

    with patch("app.core.gerrit.get_settings") as mock_settings:
        mock_settings.return_value.gerrit_url = "https://gerrit.example.com"
        mock_settings.return_value.gerrit_user = "ci"
        mock_settings.return_value.gerrit_http_password = "secret"
        mock_settings.return_value.gerrit_label = "Credential-Check"
        mock_settings.return_value.gerrit_ssl_verify = True

        with patch("app.core.gerrit._post_vote") as mock_post:
            await maybe_vote_gerrit(scan, db)
            mock_post.assert_not_called()


# ── maybe_vote_gerrit — success path ─────────────────────────────────────────

@pytest.mark.asyncio
async def test_votes_plus_one_when_all_findings_resolved():
    scan = make_scan()
    db = AsyncMock()
    scalar_result = MagicMock()
    scalar_result.scalar.return_value = 0  # all resolved
    db.execute.return_value = scalar_result

    with patch("app.core.gerrit.get_settings") as mock_settings:
        mock_settings.return_value.gerrit_url = "https://gerrit.example.com"
        mock_settings.return_value.gerrit_user = "ci"
        mock_settings.return_value.gerrit_http_password = "secret"
        mock_settings.return_value.gerrit_label = "Credential-Check"
        mock_settings.return_value.gerrit_ssl_verify = True

        with patch("app.core.gerrit._post_vote", new_callable=AsyncMock) as mock_post:
            await maybe_vote_gerrit(scan, db)

    mock_post.assert_awaited_once()
    call_args = mock_post.call_args
    assert call_args.kwargs["score"] == 1
    assert scan.gerrit_vote_status == "voted"
    db.commit.assert_awaited()


# ── maybe_vote_gerrit — failure paths ────────────────────────────────────────

@pytest.mark.asyncio
async def test_sets_vote_status_failed_on_gerrit_401():
    scan = make_scan()
    db = AsyncMock()
    scalar_result = MagicMock()
    scalar_result.scalar.return_value = 0
    db.execute.return_value = scalar_result

    with patch("app.core.gerrit.get_settings") as mock_settings:
        mock_settings.return_value.gerrit_url = "https://gerrit.example.com"
        mock_settings.return_value.gerrit_user = "ci"
        mock_settings.return_value.gerrit_http_password = "wrong"
        mock_settings.return_value.gerrit_label = "Credential-Check"
        mock_settings.return_value.gerrit_ssl_verify = True

        with patch("app.core.gerrit._post_vote", new_callable=AsyncMock) as mock_post:
            mock_post.side_effect = httpx.HTTPStatusError(
                "401 Unauthorized",
                request=MagicMock(),
                response=MagicMock(status_code=401),
            )
            await maybe_vote_gerrit(scan, db)

    assert scan.gerrit_vote_status == "failed"
    db.commit.assert_awaited()


@pytest.mark.asyncio
async def test_sets_vote_status_failed_on_gerrit_timeout():
    scan = make_scan()
    db = AsyncMock()
    scalar_result = MagicMock()
    scalar_result.scalar.return_value = 0
    db.execute.return_value = scalar_result

    with patch("app.core.gerrit.get_settings") as mock_settings:
        mock_settings.return_value.gerrit_url = "https://gerrit.example.com"
        mock_settings.return_value.gerrit_user = "ci"
        mock_settings.return_value.gerrit_http_password = "secret"
        mock_settings.return_value.gerrit_label = "Credential-Check"
        mock_settings.return_value.gerrit_ssl_verify = True

        with patch("app.core.gerrit._post_vote", new_callable=AsyncMock) as mock_post:
            mock_post.side_effect = httpx.TimeoutException("Connection timed out")
            await maybe_vote_gerrit(scan, db)

    assert scan.gerrit_vote_status == "failed"
    db.commit.assert_awaited()


@pytest.mark.asyncio
async def test_sets_vote_status_failed_on_gerrit_404():
    scan = make_scan(change_number=99999)  # stale/wrong change number
    db = AsyncMock()
    scalar_result = MagicMock()
    scalar_result.scalar.return_value = 0
    db.execute.return_value = scalar_result

    with patch("app.core.gerrit.get_settings") as mock_settings:
        mock_settings.return_value.gerrit_url = "https://gerrit.example.com"
        mock_settings.return_value.gerrit_user = "ci"
        mock_settings.return_value.gerrit_http_password = "secret"
        mock_settings.return_value.gerrit_label = "Credential-Check"
        mock_settings.return_value.gerrit_ssl_verify = True

        with patch("app.core.gerrit._post_vote", new_callable=AsyncMock) as mock_post:
            mock_post.side_effect = httpx.HTTPStatusError(
                "404 Not Found",
                request=MagicMock(),
                response=MagicMock(status_code=404),
            )
            await maybe_vote_gerrit(scan, db)

    assert scan.gerrit_vote_status == "failed"
    db.commit.assert_awaited()
