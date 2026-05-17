from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.delivery import Delivery
from app.models.flags import Flag
from app.models.trip import Trip
from app.services.rules_engine import RuleResult, SoftSignalContext, compute_soft_signals


async def set_weighbridge(
    db: AsyncSession, trip_id: int, weighbridge_kg: float
) -> Trip:
    trip = await db.get(Trip, trip_id)
    if trip is None:
        raise ValueError("Trip not found")
    if trip.status not in ("closed", "in_progress"):
        raise ValueError(f"Cannot set weighbridge for trip in status '{trip.status}'")
    trip.weighbridge_kg = weighbridge_kg
    await db.flush()
    return trip


async def reconcile_trip(
    db: AsyncSession, trip_id: int, staff_id: int, notes: str | None = None
) -> Trip:
    result = await db.execute(select(Trip).where(Trip.id == trip_id))
    trip = result.scalar_one_or_none()
    if trip is None:
        raise ValueError("Trip not found")
    if trip.status != "closed":
        raise ValueError(f"Cannot reconcile trip in status '{trip.status}'")
    if trip.weighbridge_kg is None:
        raise ValueError("Weighbridge reading required before reconciliation")

    total_result = await db.execute(
        select(func.coalesce(func.sum(Delivery.total_kg), 0)).where(
            Delivery.trip_id == trip_id, Delivery.status == "committed"
        )
    )
    delivery_total = float(total_result.scalar())

    variance_kg = float(trip.weighbridge_kg) - delivery_total
    variance_pct = (variance_kg / delivery_total * 100) if delivery_total > 0 else 0

    if abs(variance_pct) > 2.0 and not notes:
        raise ValueError(
            f"Variance {variance_pct:.1f}% exceeds 2% tolerance. Notes required."
        )

    trip.reconciliation_variance_kg = variance_kg
    trip.reconciliation_notes = notes
    trip.status = "reconciled"
    trip.reconciled_at = datetime.now(UTC)
    trip.reconciled_by = staff_id

    # Soft signal for variance
    if abs(variance_pct) > 2.0:
        flag = Flag(
            entity_type="trip",
            entity_id=trip_id,
            rule_code="RECONCILIATION_VARIANCE",
            severity="soft",
            message=f"Reconciliation variance {variance_pct:.1f}% exceeds 2% tolerance",
        )
        db.add(flag)

    await db.flush()
    return trip
