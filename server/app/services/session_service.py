import uuid
from datetime import UTC, datetime

from geoalchemy2.elements import WKTElement
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.delivery import Delivery
from app.models.flags import Flag
from app.models.reference import Farmer
from app.models.session import DeliverySession, WeightChunk
from app.models.trip import Trip
from app.schemas.session import ChunkAdd, SessionOpen
from app.services.rules_engine import (
    ChunkContext,
    RuleResult,
    SessionContext,
    SoftSignalContext,
    check_hard_rules_chunk,
    check_hard_rules_session_open,
    compute_soft_signals,
)


def _point(lat: float | None, lon: float | None):
    if lat is not None and lon is not None:
        return WKTElement(f"POINT({lon} {lat})", srid=4326)
    return None


async def open_session(
    db: AsyncSession, data: SessionOpen, staff_id: int
) -> DeliverySession:
    result = await db.execute(select(Trip).where(Trip.id == data.trip_id))
    trip = result.scalar_one_or_none()
    if trip is None:
        raise ValueError("Trip not found")

    farmer = await db.get(Farmer, data.farmer_id)
    if farmer is None:
        raise ValueError("Farmer not found")

    existing = await db.execute(
        select(DeliverySession).where(
            DeliverySession.trip_id == data.trip_id,
            DeliverySession.farmer_id == data.farmer_id,
            DeliverySession.status.in_(["open", "closed"]),
        )
    )
    has_existing = existing.scalar_one_or_none() is not None

    ctx = SessionContext(
        session_total_kg=0,
        farmer_max_yield=float(farmer.expected_yield_max),
        farmer_min_yield=float(farmer.expected_yield_min),
        gps_accuracy_m=data.gps_accuracy_m,
        gps_age_seconds=None,
        farmer_has_closed_session_on_trip=has_existing,
        trip_status=trip.status,
        point_radius_m=100.0,
        gps_distance_from_point_m=None,
    )

    violations = check_hard_rules_session_open(ctx)
    failed = [v for v in violations if not v.passed]
    if failed:
        raise ValueError(f"Hard rule violation: {failed[0].message}")

    # Idempotency: check if session_uuid already exists
    dup = await db.execute(
        select(DeliverySession).where(DeliverySession.session_uuid == data.session_uuid)
    )
    existing_session = dup.scalar_one_or_none()
    if existing_session is not None:
        return existing_session

    session = DeliverySession(
        session_uuid=data.session_uuid,
        trip_id=data.trip_id,
        farmer_id=data.farmer_id,
        point_id=data.point_id,
        opened_by=staff_id,
        opened_gps=_point(data.gps_latitude, data.gps_longitude),
        status="open",
    )
    db.add(session)
    await db.flush()
    return session


async def add_chunk(db: AsyncSession, data: ChunkAdd) -> WeightChunk:
    # Idempotency
    dup = await db.execute(
        select(WeightChunk).where(WeightChunk.chunk_uuid == data.chunk_uuid)
    )
    existing = dup.scalar_one_or_none()
    if existing is not None:
        return existing

    session = await db.get(DeliverySession, data.session_id)
    if session is None:
        raise ValueError("Session not found")
    if session.status != "open":
        raise ValueError("Session is not open")

    trip = await db.get(Trip, session.trip_id)
    farmer = await db.get(Farmer, session.farmer_id)

    running_total_result = await db.execute(
        select(func.coalesce(func.sum(WeightChunk.weight_kg), 0)).where(
            WeightChunk.session_id == data.session_id,
            WeightChunk.status == "valid",
        )
    )
    running_total = float(running_total_result.scalar()) + data.weight_kg

    ctx = ChunkContext(
        running_total_kg=running_total,
        farmer_max_yield=float(farmer.expected_yield_max),
        gps_accuracy_m=data.gps_accuracy_m,
        gps_age_seconds=None,
        trip_status=trip.status,
    )
    violations = check_hard_rules_chunk(ctx)
    failed = [v for v in violations if not v.passed]
    if failed:
        raise ValueError(f"Hard rule violation: {failed[0].message}")

    chunk = WeightChunk(
        chunk_uuid=data.chunk_uuid,
        session_id=data.session_id,
        sequence_no=data.sequence_no,
        weight_kg=data.weight_kg,
        captured_at_device=data.captured_at_device,
        captured_gps=_point(data.gps_latitude, data.gps_longitude),
        gps_accuracy_m=data.gps_accuracy_m,
        scale_source=data.scale_source,
    )
    db.add(chunk)
    await db.flush()
    return chunk


async def close_session(
    db: AsyncSession, session_id: int, staff_id: int, gps_lat: float | None = None, gps_lon: float | None = None
) -> DeliverySession:
    session = await db.get(DeliverySession, session_id)
    if session is None:
        raise ValueError("Session not found")
    if session.status != "open":
        raise ValueError("Session is not open")

    chunks_result = await db.execute(
        select(WeightChunk).where(
            WeightChunk.session_id == session_id,
            WeightChunk.status == "valid",
        ).order_by(WeightChunk.sequence_no)
    )
    chunks = list(chunks_result.scalars().all())

    total_kg = sum(float(c.weight_kg) for c in chunks)
    chunk_count = len(chunks)

    session.status = "closed"
    session.closed_by = staff_id
    session.closed_at = datetime.now(UTC)
    session.closed_gps = _point(gps_lat, gps_lon)
    session.total_kg = total_kg
    session.chunk_count = chunk_count

    delivery_code = f"DLV-{uuid.uuid4().hex[:8].upper()}"
    delivery = Delivery(
        delivery_code=delivery_code,
        session_id=session_id,
        trip_id=session.trip_id,
        farmer_id=session.farmer_id,
        point_id=session.point_id,
        total_kg=total_kg,
        chunk_count=chunk_count,
        closed_at=datetime.now(UTC),
        status="committed",
    )
    db.add(delivery)

    # Compute soft signals
    chunk_weights = [float(c.weight_kg) for c in chunks]
    soft_ctx = SoftSignalContext(
        chunk_weights=chunk_weights,
        session_duration_seconds=0,
        total_kg=total_kg,
        gps_drift_m=None,
        point_radius_m=100.0,
        farmer_first_visit_to_point=False,
        reconciliation_variance_pct=None,
    )
    signals = compute_soft_signals(soft_ctx)
    flag_data = []
    for s in signals:
        flag = Flag(
            entity_type="delivery_session",
            entity_id=session_id,
            rule_code=s.rule_code,
            severity=s.severity,
            message=s.message,
        )
        db.add(flag)
        flag_data.append({"rule_code": s.rule_code, "message": s.message})

    delivery.flags = flag_data if flag_data else None

    await db.flush()
    return session


async def get_session(db: AsyncSession, session_id: int) -> DeliverySession | None:
    return await db.get(DeliverySession, session_id)


async def list_sessions(db: AsyncSession, trip_id: int) -> list[DeliverySession]:
    result = await db.execute(
        select(DeliverySession).where(DeliverySession.trip_id == trip_id)
    )
    return list(result.scalars().all())


async def list_chunks(db: AsyncSession, session_id: int) -> list[WeightChunk]:
    result = await db.execute(
        select(WeightChunk)
        .where(WeightChunk.session_id == session_id)
        .order_by(WeightChunk.sequence_no)
    )
    return list(result.scalars().all())
