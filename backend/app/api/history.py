import math
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.auth import require_role
from app.db.database import get_db
from app.db import crud
from app.db.models import User

router = APIRouter(prefix="/history", tags=["history"])


class ScanSummary(BaseModel):
    id: str
    repository: str | None
    commit_hash: str | None
    status: str
    created_at: datetime
    gerrit_change_number: int | None
    gerrit_vote_status: str | None
    findings_total: int
    findings_high: int
    findings_medium: int
    findings_low: int
    findings_active: int
    findings_false_positive: int
    findings_pending_review: int


class HistoryResponse(BaseModel):
    items: list[ScanSummary]
    total: int
    page: int
    page_size: int
    total_pages: int


@router.get("/repositories", response_model=list[str])
async def get_repositories(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_role("security_team"))],
):
    return await crud.list_repositories(db)


@router.get("", response_model=HistoryResponse)
async def get_history(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_role("security_team"))],
    repository: str | None = Query(None, description="Filter by repository name (partial match)"),
    from_date: datetime | None = Query(None, description="Filter scans created on or after this date"),
    to_date: datetime | None = Query(None, description="Filter scans created on or before this date"),
    status: str | None = Query(None, description="Filter by scan status"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    total, items = await crud.list_scans_history(
        db,
        repository=repository,
        from_date=from_date,
        to_date=to_date,
        status=status,
        page=page,
        page_size=page_size,
    )
    return HistoryResponse(
        items=[ScanSummary(**item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=math.ceil(total / page_size) if total else 0,
    )
