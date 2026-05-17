from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import get_current_staff, require_role
from app.schemas.auth import StaffClaims
from app.schemas.session import ChunkAdd, ChunkOut, SessionClose, SessionOpen, SessionOut
from app.services import session_service

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.post("", response_model=dict)
async def open_session(
    body: SessionOpen,
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(require_role("clerk", "supervisor", "manager")),
):
    try:
        session = await session_service.open_session(db, body, staff.staff_id)
        return {"status": "success", "data": SessionOut.model_validate(session).model_dump()}
    except ValueError as e:
        raise HTTPException(
            status_code=400, detail={"code": "RULE_VIOLATION", "message": str(e)}
        )


@router.post("/chunks", response_model=dict)
async def add_chunk(
    body: ChunkAdd,
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(require_role("clerk", "supervisor", "manager")),
):
    try:
        chunk = await session_service.add_chunk(db, body)
        return {"status": "success", "data": ChunkOut.model_validate(chunk).model_dump()}
    except ValueError as e:
        raise HTTPException(
            status_code=400, detail={"code": "RULE_VIOLATION", "message": str(e)}
        )


@router.post("/close", response_model=dict)
async def close_session(
    body: SessionClose,
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(require_role("clerk", "supervisor", "manager")),
):
    try:
        session = await session_service.close_session(
            db, body.session_id, staff.staff_id, body.gps_latitude, body.gps_longitude
        )
        return {"status": "success", "data": SessionOut.model_validate(session).model_dump()}
    except ValueError as e:
        raise HTTPException(
            status_code=400, detail={"code": "RULE_VIOLATION", "message": str(e)}
        )


@router.get("/{session_id}", response_model=dict)
async def get_session(
    session_id: int,
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(get_current_staff),
):
    session = await session_service.get_session(db, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"status": "success", "data": SessionOut.model_validate(session).model_dump()}


@router.get("", response_model=dict)
async def list_sessions(
    trip_id: int,
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(get_current_staff),
):
    sessions = await session_service.list_sessions(db, trip_id)
    return {
        "status": "success",
        "data": [SessionOut.model_validate(s).model_dump() for s in sessions],
    }


@router.get("/{session_id}/chunks", response_model=dict)
async def list_chunks(
    session_id: int,
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(get_current_staff),
):
    chunks = await session_service.list_chunks(db, session_id)
    return {
        "status": "success",
        "data": [ChunkOut.model_validate(c).model_dump() for c in chunks],
    }
