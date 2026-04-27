import uuid
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from app.auth.auth import get_current_user, require_role
from app.core.gerrit import maybe_vote_gerrit
from app.db.database import get_db
from app.db import crud
from app.db.models import User

router = APIRouter(prefix="/review", tags=["review"])


class ReviewItemOut(BaseModel):
    request_id: str
    finding_id: str
    file: str
    line_number: int
    credential_type: str
    severity: str
    snippet: str
    requested_by: str
    reason: str | None
    created_at: str


class ReviewActionOut(BaseModel):
    request_id: str
    review_status: str
    finding_status: str


@router.get("", response_model=list[ReviewItemOut])
async def list_pending(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_role("security_team"))],
):
    items = await crud.list_pending_reviews(db)
    return [
        ReviewItemOut(
            request_id=str(r.id),
            finding_id=str(r.finding_id),
            file=r.finding.file,
            line_number=r.finding.line_number,
            credential_type=r.finding.credential_type,
            severity=r.finding.severity,
            snippet=r.finding.snippet,
            requested_by=r.requested_by,
            reason=r.reason,
            created_at=r.created_at.isoformat(),
        )
        for r in items
    ]


@router.put("/{request_id}/approve", response_model=ReviewActionOut)
async def approve(
    request_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role("security_team"))],
):
    fp = await crud.resolve_review(db, uuid.UUID(request_id), current_user.username, approve=True)
    if not fp:
        raise HTTPException(status_code=404, detail="Review request not found")
    await db.commit()

    # Check if all findings resolved and vote +1 on Gerrit if so.
    scan = await crud.get_scan(db, fp.finding.scan_id)
    if scan:
        await maybe_vote_gerrit(scan, db)

    return ReviewActionOut(request_id=str(fp.id), review_status=fp.review_status, finding_status="false_positive")


@router.put("/{request_id}/reject", response_model=ReviewActionOut)
async def reject(
    request_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role("security_team"))],
):
    fp = await crud.resolve_review(db, uuid.UUID(request_id), current_user.username, approve=False)
    if not fp:
        raise HTTPException(status_code=404, detail="Review request not found")
    await db.commit()
    return ReviewActionOut(request_id=str(fp.id), review_status=fp.review_status, finding_status="active")
