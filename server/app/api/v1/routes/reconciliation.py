from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import require_role
from app.schemas.auth import StaffClaims
from app.schemas.reconciliation import ReconcileRequest, WeighbridgeEntry
from app.schemas.trip import TripOut
from app.services import reconciliation_service

router = APIRouter(prefix="/reconciliation", tags=["reconciliation"])


@router.post("/{trip_id}/weighbridge", response_model=dict)
async def set_weighbridge(
    trip_id: int,
    body: WeighbridgeEntry,
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(require_role("supervisor", "manager")),
):
    try:
        trip = await reconciliation_service.set_weighbridge(db, trip_id, body.weighbridge_kg)
        return {"status": "success", "data": TripOut.model_validate(trip).model_dump()}
    except ValueError as e:
        raise HTTPException(status_code=400, detail={"code": "INVALID_STATE", "message": str(e)})


@router.post("/{trip_id}/reconcile", response_model=dict)
async def reconcile(
    trip_id: int,
    body: ReconcileRequest,
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(require_role("supervisor", "manager")),
):
    try:
        trip = await reconciliation_service.reconcile_trip(
            db, trip_id, staff.staff_id, body.notes
        )
        return {"status": "success", "data": TripOut.model_validate(trip).model_dump()}
    except ValueError as e:
        raise HTTPException(status_code=400, detail={"code": "INVALID_STATE", "message": str(e)})
