from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import require_role
from app.schemas.auth import StaffClaims
from app.schemas.flags import FlagOut, FlagUpdate
from app.services import flags_service

router = APIRouter(prefix="/flags", tags=["flags"])


@router.get("", response_model=dict)
async def list_flags(
    state: str | None = None,
    entity_type: str | None = None,
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(require_role("supervisor", "manager")),
):
    flags = await flags_service.list_flags(db, state, entity_type)
    return {"status": "success", "data": [FlagOut.model_validate(f).model_dump() for f in flags]}


@router.get("/{flag_id}", response_model=dict)
async def get_flag(
    flag_id: int,
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(require_role("supervisor", "manager")),
):
    flag = await flags_service.get_flag(db, flag_id)
    if flag is None:
        raise HTTPException(status_code=404, detail="Flag not found")
    return {"status": "success", "data": FlagOut.model_validate(flag).model_dump()}


@router.patch("/{flag_id}", response_model=dict)
async def update_flag(
    flag_id: int,
    body: FlagUpdate,
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(require_role("supervisor", "manager")),
):
    try:
        flag = await flags_service.update_flag_state(
            db, flag_id, body.state, staff.staff_id, body.notes
        )
        return {"status": "success", "data": FlagOut.model_validate(flag).model_dump()}
    except ValueError as e:
        raise HTTPException(status_code=400, detail={"code": "INVALID_STATE", "message": str(e)})
