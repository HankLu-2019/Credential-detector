import uuid
from datetime import datetime, timezone
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.db.models import Scan, Finding, FPRequest, User


# ── Scans ────────────────────────────────────────────────────────────────────

async def create_scan(
    db: AsyncSession,
    commit_hash: str | None,
    repository: str | None,
    gerrit_change_number: int | None = None,
    gerrit_patchset_number: int | None = None,
) -> Scan:
    vote_status = "pending" if gerrit_change_number else None
    scan = Scan(
        commit_hash=commit_hash,
        repository=repository,
        gerrit_change_number=gerrit_change_number,
        gerrit_patchset_number=gerrit_patchset_number,
        gerrit_vote_status=vote_status,
    )
    db.add(scan)
    await db.flush()
    return scan


async def get_scan(db: AsyncSession, scan_id: uuid.UUID) -> Scan | None:
    result = await db.execute(
        select(Scan).where(Scan.id == scan_id).options(selectinload(Scan.findings))
    )
    return result.scalar_one_or_none()


async def list_scans(db: AsyncSession, skip: int = 0, limit: int = 50) -> list[Scan]:
    result = await db.execute(
        select(Scan).order_by(Scan.created_at.desc()).offset(skip).limit(limit)
    )
    return list(result.scalars())


# ── Findings ─────────────────────────────────────────────────────────────────

async def create_finding(
    db: AsyncSession,
    scan_id: uuid.UUID,
    file: str,
    line_number: int,
    credential_type: str,
    severity: str,
    snippet: str,
    confidence: float,
    llm_reason: str | None = None,
) -> Finding:
    finding = Finding(
        scan_id=scan_id,
        file=file,
        line_number=line_number,
        credential_type=credential_type,
        severity=severity,
        snippet=snippet,
        confidence=confidence,
        llm_reason=llm_reason,
    )
    db.add(finding)
    await db.flush()
    return finding


async def get_finding(db: AsyncSession, finding_id: uuid.UUID) -> Finding | None:
    result = await db.execute(select(Finding).where(Finding.id == finding_id))
    return result.scalar_one_or_none()


async def list_findings(db: AsyncSession, skip: int = 0, limit: int = 100) -> list[Finding]:
    result = await db.execute(
        select(Finding).order_by(Finding.created_at.desc()).offset(skip).limit(limit)
    )
    return list(result.scalars())


# ── False-positive workflow ───────────────────────────────────────────────────

async def request_false_positive(
    db: AsyncSession,
    finding: Finding,
    requested_by: str,
    reason: str | None,
) -> FPRequest:
    if finding.severity == "high":
        review_status = "pending"
        finding.status = "pending_review"
    else:
        review_status = "auto_approved"
        finding.status = "false_positive"

    fp = FPRequest(
        finding_id=finding.id,
        requested_by=requested_by,
        reason=reason,
        review_status=review_status,
    )
    db.add(fp)
    await db.flush()
    return fp


async def list_pending_reviews(db: AsyncSession) -> list[FPRequest]:
    result = await db.execute(
        select(FPRequest)
        .where(FPRequest.review_status == "pending")
        .options(selectinload(FPRequest.finding))
        .order_by(FPRequest.created_at.asc())
    )
    return list(result.scalars())


async def resolve_review(
    db: AsyncSession,
    request_id: uuid.UUID,
    reviewer: str,
    approve: bool,
) -> FPRequest | None:
    result = await db.execute(
        select(FPRequest).where(FPRequest.id == request_id).options(selectinload(FPRequest.finding))
    )
    fp = result.scalar_one_or_none()
    if not fp:
        return None

    fp.reviewed_by = reviewer
    fp.reviewed_at = datetime.now(timezone.utc)
    fp.review_status = "approved" if approve else "rejected"

    finding_result = await db.execute(select(Finding).where(Finding.id == fp.finding_id))
    finding = finding_result.scalar_one_or_none()
    if finding:
        finding.status = "false_positive" if approve else "active"

    await db.flush()
    return fp


# ── Users ────────────────────────────────────────────────────────────────────

async def get_user_by_username(db: AsyncSession, username: str) -> User | None:
    result = await db.execute(select(User).where(User.username == username))
    return result.scalar_one_or_none()


async def create_user(db: AsyncSession, username: str, password_hash: str, role: str = "developer") -> User:
    user = User(username=username, password_hash=password_hash, role=role)
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


# ── Admin history ─────────────────────────────────────────────────────────────

async def list_scans_history(
    db: AsyncSession,
    repository: str | None = None,
    from_date: datetime | None = None,
    to_date: datetime | None = None,
    status: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[int, list[dict]]:
    conditions = []
    if repository:
        conditions.append(Scan.repository == repository)
    if from_date:
        conditions.append(Scan.created_at >= from_date)
    if to_date:
        conditions.append(Scan.created_at <= to_date)
    if status:
        conditions.append(Scan.status == status)

    count_q = select(func.count()).select_from(Scan)
    if conditions:
        count_q = count_q.where(*conditions)
    total = (await db.execute(count_q)).scalar_one()

    skip = (page - 1) * page_size
    scans_q = select(Scan).order_by(Scan.created_at.desc()).offset(skip).limit(page_size)
    if conditions:
        scans_q = scans_q.where(*conditions)
    scans = list((await db.execute(scans_q)).scalars())

    scan_ids = [s.id for s in scans]
    counts_map: dict[uuid.UUID, dict] = {}
    if scan_ids:
        rows = (await db.execute(
            select(Finding.scan_id, Finding.severity, Finding.status, func.count().label("cnt"))
            .where(Finding.scan_id.in_(scan_ids))
            .group_by(Finding.scan_id, Finding.severity, Finding.status)
        )).all()
        for row in rows:
            sid = row.scan_id
            if sid not in counts_map:
                counts_map[sid] = {"high": 0, "medium": 0, "low": 0, "total": 0,
                                   "active": 0, "false_positive": 0, "pending_review": 0}
            counts_map[sid][row.severity] = counts_map[sid].get(row.severity, 0) + row.cnt
            counts_map[sid]["total"] += row.cnt
            counts_map[sid][row.status] = counts_map[sid].get(row.status, 0) + row.cnt

    empty = {"high": 0, "medium": 0, "low": 0, "total": 0,
             "active": 0, "false_positive": 0, "pending_review": 0}
    result: list[dict] = []
    for scan in scans:
        c = counts_map.get(scan.id, empty)
        result.append({
            "id": str(scan.id),
            "repository": scan.repository,
            "commit_hash": scan.commit_hash,
            "status": scan.status,
            "created_at": scan.created_at,
            "gerrit_change_number": scan.gerrit_change_number,
            "gerrit_vote_status": scan.gerrit_vote_status,
            "findings_total": c["total"],
            "findings_high": c["high"],
            "findings_medium": c["medium"],
            "findings_low": c["low"],
            "findings_active": c["active"],
            "findings_false_positive": c["false_positive"],
            "findings_pending_review": c["pending_review"],
        })
    return total, result


async def list_repositories(db: AsyncSession) -> list[str]:
    result = await db.execute(
        select(Scan.repository)
        .where(Scan.repository.isnot(None))
        .distinct()
        .order_by(Scan.repository)
    )
    return [row[0] for row in result.all()]
