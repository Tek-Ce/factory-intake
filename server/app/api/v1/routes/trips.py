from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import get_current_staff, require_role
from app.schemas.auth import StaffClaims
from app.schemas.trip import TripDispatch, TripOpen, TripOut
from app.services import trip_service

router = APIRouter(prefix="/trips", tags=["trips"])


@router.post("", response_model=dict)
async def dispatch_trip(
    body: TripDispatch,
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(require_role("manager")),
):
    trip = await trip_service.dispatch_trip(
        db,
        route_id=body.route_id,
        tractor_id=body.tractor_id,
        scheduled_date=body.scheduled_date,
        clerk_id=body.clerk_id,
        driver_id=body.driver_id,
        supervisor_id=body.supervisor_id,
    )
    return {"status": "success", "data": TripOut.model_validate(trip).model_dump()}


@router.post("/{trip_id}/open", response_model=dict)
async def open_trip(
    trip_id: int,
    body: TripOpen,
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(require_role("clerk", "supervisor", "manager")),
):
    try:
        trip = await trip_service.open_trip(db, trip_id, staff.staff_id)
        return {"status": "success", "data": TripOut.model_validate(trip).model_dump()}
    except ValueError as e:
        raise HTTPException(status_code=400, detail={"code": "INVALID_STATE", "message": str(e)})


@router.post("/{trip_id}/close", response_model=dict)
async def close_trip(
    trip_id: int,
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(require_role("clerk", "supervisor", "manager")),
):
    try:
        trip = await trip_service.close_trip(db, trip_id, staff.staff_id)
        return {"status": "success", "data": TripOut.model_validate(trip).model_dump()}
    except ValueError as e:
        raise HTTPException(status_code=400, detail={"code": "INVALID_STATE", "message": str(e)})


@router.get("/{trip_id}", response_model=dict)
async def get_trip(
    trip_id: int,
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(get_current_staff),
):
    trip = await trip_service.get_trip(db, trip_id)
    if trip is None:
        raise HTTPException(status_code=404, detail="Trip not found")
    return {"status": "success", "data": TripOut.model_validate(trip).model_dump()}


@router.get("", response_model=dict)
async def list_trips(
    route_id: int | None = None,
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(get_current_staff),
):
    trips = await trip_service.list_trips(db, route_id)
    return {"status": "success", "data": [TripOut.model_validate(t).model_dump() for t in trips]}
