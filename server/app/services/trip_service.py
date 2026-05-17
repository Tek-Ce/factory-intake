import uuid
from datetime import datetime

from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.reference import StaffAssignment
from app.models.session import DeliverySession
from app.models.trip import Trip


async def dispatch_trip(
    db: AsyncSession,
    *,
    route_id: int,
    tractor_id: int,
    scheduled_date: datetime,
    clerk_id: int,
    driver_id: int,
    supervisor_id: int,
) -> Trip:
    trip_code = f"TRP-{uuid.uuid4().hex[:8].upper()}"
    trip = Trip(
        trip_code=trip_code,
        route_id=route_id,
        tractor_id=tractor_id,
        scheduled_date=scheduled_date,
        status="dispatched",
    )
    db.add(trip)
    await db.flush()

    for sid, role in [(clerk_id, "clerk"), (driver_id, "driver"), (supervisor_id, "supervisor")]:
        db.add(StaffAssignment(staff_id=sid, trip_id=trip.id, role=role))
    await db.flush()
    return trip


async def open_trip(db: AsyncSession, trip_id: int, staff_id: int) -> Trip:
    trip = await db.get(Trip, trip_id)
    if trip is None:
        raise ValueError("Trip not found")
    if trip.status != "dispatched":
        raise ValueError(f"Cannot open trip in status '{trip.status}'")
    trip.status = "in_progress"
    trip.opened_at = datetime.now(UTC)
    trip.opened_by = staff_id
    await db.flush()
    return trip


async def close_trip(db: AsyncSession, trip_id: int, staff_id: int) -> Trip:
    trip = await db.get(Trip, trip_id)
    if trip is None:
        raise ValueError("Trip not found")
    if trip.status != "in_progress":
        raise ValueError(f"Cannot close trip in status '{trip.status}'")

    open_sessions = await db.execute(
        select(func.count()).where(
            DeliverySession.trip_id == trip_id,
            DeliverySession.status == "open",
        )
    )
    if open_sessions.scalar() > 0:
        raise ValueError("Cannot close trip with open sessions")

    trip.status = "closed"
    trip.closed_at = datetime.now(UTC)
    trip.closed_by = staff_id
    await db.flush()
    return trip


async def get_trip(db: AsyncSession, trip_id: int) -> Trip | None:
    return await db.get(Trip, trip_id)


async def list_trips(db: AsyncSession, route_id: int | None = None) -> list[Trip]:
    q = select(Trip)
    if route_id:
        q = q.where(Trip.route_id == route_id)
    q = q.order_by(Trip.created_at.desc())
    result = await db.execute(q)
    return list(result.scalars().all())
