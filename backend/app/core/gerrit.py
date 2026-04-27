"""
Gerrit REST API integration for async Credential-Check voting.

Flow:
  1. Scan created with gerrit_change_number + gerrit_patchset_number
  2. Jenkins votes -1 synchronously after the scan returns findings
  3. When the last active finding is resolved (FP approved/auto-approved),
     maybe_vote_gerrit() fires +1 on the same label/voter slot

Called from route handlers AFTER db.commit() — never inside a transaction.
"""
import logging
from base64 import b64encode

import httpx
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.models import Finding, Scan

log = logging.getLogger(__name__)


async def _count_active_findings(db: AsyncSession, scan_id) -> int:
    result = await db.execute(
        select(func.count()).where(
            Finding.scan_id == scan_id,
            Finding.status == "active",
        )
    )
    return result.scalar() or 0


async def _post_vote(scan: Scan, score: int, message: str) -> None:
    s = get_settings()
    url = (
        f"{s.gerrit_url.rstrip('/')}/a/changes/{scan.gerrit_change_number}"
        f"/revisions/{scan.gerrit_patchset_number}/review"
    )
    token = b64encode(f"{s.gerrit_user}:{s.gerrit_http_password}".encode()).decode()
    payload = {"labels": {s.gerrit_label: score}, "message": message}

    async with httpx.AsyncClient(verify=s.gerrit_ssl_verify, timeout=10.0) as client:
        resp = await client.post(
            url,
            json=payload,
            headers={"Authorization": f"Basic {token}", "Content-Type": "application/json"},
        )
        resp.raise_for_status()


async def maybe_vote_gerrit(scan: Scan, db: AsyncSession) -> None:
    """Vote +1 Credential-Check on Gerrit if all findings are resolved.

    Safe to call on every FP state change — skips if scan has no Gerrit
    metadata, or if active findings still remain.
    """
    s = get_settings()
    if not s.gerrit_url or not scan.gerrit_change_number:
        return

    active = await _count_active_findings(db, scan.id)
    if active > 0:
        return

    try:
        await _post_vote(
            scan,
            score=1,
            message="[Credential Scanner] ✓ All findings resolved or approved as false positives",
        )
        scan.gerrit_vote_status = "voted"
        await db.commit()
        log.info("Gerrit +1 voted: change=%s patchset=%s", scan.gerrit_change_number, scan.gerrit_patchset_number)
    except Exception as exc:
        scan.gerrit_vote_status = "failed"
        await db.commit()
        log.error(
            "Gerrit vote failed (change=%s patchset=%s): %s",
            scan.gerrit_change_number,
            scan.gerrit_patchset_number,
            exc,
        )
