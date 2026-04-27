from typing import Annotated
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from app.auth.auth import get_current_user
from app.core.regex_engine import scan_lines, parse_unified_diff
from app.core.llm_scanner import confirm_findings
from app.db.database import get_db
from app.db import crud
from app.db.models import User

router = APIRouter(prefix="/scan", tags=["scan"])


class DiffFile(BaseModel):
    file: str
    content: str  # unified diff or raw file content


class GerritMeta(BaseModel):
    change_number: int
    patchset_number: int


class ScanRequest(BaseModel):
    commit_hash: str | None = None
    repository: str | None = None
    diffs: list[DiffFile]
    gerrit: GerritMeta | None = None


class FindingOut(BaseModel):
    id: str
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
    scan_id: str
    repository: str | None
    commit_hash: str | None
    findings: list[FindingOut]
    total_findings: int


@router.post("", response_model=ScanOut)
async def create_scan(
    body: ScanRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_user)],
):
    scan = await crud.create_scan(
        db,
        body.commit_hash,
        body.repository,
        gerrit_change_number=body.gerrit.change_number if body.gerrit else None,
        gerrit_patchset_number=body.gerrit.patchset_number if body.gerrit else None,
    )

    # Stage 1: regex scan all diffs
    all_hits = []
    for diff in body.diffs:
        lines = parse_unified_diff(diff.file, diff.content)
        if not lines:
            # Treat entire content as a plain file if no diff markers found
            lines = [(i + 1, l) for i, l in enumerate(diff.content.splitlines())]
        all_hits.extend(scan_lines(diff.file, lines))

    # Stage 2: LLM confirmation (filters false positives)
    llm_results = await confirm_findings(all_hits)

    saved: list = []
    for hit, llm in zip(all_hits, llm_results):
        if not llm.get("is_credential", True):
            continue
        finding = await crud.create_finding(
            db,
            scan_id=scan.id,
            file=hit.file,
            line_number=hit.line_number,
            credential_type=hit.credential_type,
            severity=llm.get("severity", hit.severity),
            snippet=hit.snippet,
            confidence=llm.get("confidence", 1.0),
            llm_reason=llm.get("reason"),
        )
        saved.append(finding)

    await db.commit()

    return ScanOut(
        scan_id=str(scan.id),
        repository=scan.repository,
        commit_hash=scan.commit_hash,
        findings=[
            FindingOut(
                id=str(f.id),
                file=f.file,
                line_number=f.line_number,
                credential_type=f.credential_type,
                severity=f.severity,
                snippet=f.snippet,
                confidence=f.confidence,
                status=f.status,
                llm_reason=f.llm_reason,
            )
            for f in saved
        ],
        total_findings=len(saved),
    )
