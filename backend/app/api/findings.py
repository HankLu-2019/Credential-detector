import uuid
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from app.auth.auth import get_current_user
from app.core.gerrit import maybe_vote_gerrit
from app.db.database import get_db
from app.db import crud
from app.db.models import User

router = APIRouter(tags=["findings"])


class FindingOut(BaseModel):
    id: str
    scan_id: str
    file: str
    line_number: int
    credential_type: str
    severity: str
    snippet: str
    confidence: float
    status: str
    llm_reason: str | None

    model_config = {"from_attributes": True}


class ScanOut(BaseModel):
    id: str
    commit_hash: str | None
    repository: str | None
    status: str
    created_at: str
    findings: list[FindingOut] = []

    model_config = {"from_attributes": True}


class FPRequestBody(BaseModel):
    reason: str | None = None


class FPRequestOut(BaseModel):
    id: str
    finding_id: str
    review_status: str
    message: str


@router.get("/scans", response_model=list[ScanOut])
async def list_scans(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_user)],
    skip: int = 0,
    limit: int = 50,
):
    scans = await crud.list_scans(db, skip=skip, limit=limit)
    return [
        ScanOut(
            id=str(s.id),
            commit_hash=s.commit_hash,
            repository=s.repository,
            status=s.status,
            created_at=s.created_at.isoformat(),
        )
        for s in scans
    ]


@router.get("/scans/{scan_id}", response_model=ScanOut)
async def get_scan(
    scan_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_user)],
):
    scan = await crud.get_scan(db, uuid.UUID(scan_id))
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    return ScanOut(
        id=str(scan.id),
        commit_hash=scan.commit_hash,
        repository=scan.repository,
        status=scan.status,
        created_at=scan.created_at.isoformat(),
        findings=[
            FindingOut(
                id=str(f.id),
                scan_id=str(f.scan_id),
                file=f.file,
                line_number=f.line_number,
                credential_type=f.credential_type,
                severity=f.severity,
                snippet=f.snippet,
                confidence=f.confidence,
                status=f.status,
                llm_reason=f.llm_reason,
            )
            for f in scan.findings
        ],
    )


@router.put("/findings/{finding_id}/false-positive", response_model=FPRequestOut)
async def mark_false_positive(
    finding_id: str,
    body: FPRequestBody,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    finding = await crud.get_finding(db, uuid.UUID(finding_id))
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")
    if finding.status in ("false_positive",):
        raise HTTPException(status_code=400, detail="Already marked as false positive")

    fp = await crud.request_false_positive(db, finding, current_user.username, body.reason)
    await db.commit()

    # For medium/low auto-approved FPs, check if all findings are now resolved
    # and vote +1 on Gerrit if so. Called after commit — outside the transaction.
    if fp.review_status == "auto_approved":
        scan = await crud.get_scan(db, finding.scan_id)
        if scan:
            await maybe_vote_gerrit(scan, db)

    if fp.review_status == "pending":
        msg = "Submitted for security team review (high severity requires approval)"
    else:
        msg = "Marked as false positive"

    return FPRequestOut(id=str(fp.id), finding_id=str(fp.finding_id), review_status=fp.review_status, message=msg)
