import hashlib
import io
from datetime import datetime

from openpyxl import Workbook
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.delivery import Delivery
from app.models.reference import Farmer, Route
from app.models.session import DeliverySession, WeightChunk
from app.models.trip import Trip


async def generate_trip_manifest(db: AsyncSession, trip_id: int) -> tuple[bytes, str]:
    trip = await db.get(Trip, trip_id)
    if trip is None:
        raise ValueError("Trip not found")

    chunks_q = (
        select(
            WeightChunk,
            DeliverySession.farmer_id,
            DeliverySession.session_uuid,
        )
        .join(DeliverySession, WeightChunk.session_id == DeliverySession.id)
        .where(DeliverySession.trip_id == trip_id)
        .order_by(DeliverySession.id, WeightChunk.sequence_no)
    )
    result = await db.execute(chunks_q)
    rows = result.all()

    farmer_ids = {r[1] for r in rows}
    farmers = {}
    for fid in farmer_ids:
        f = await db.get(Farmer, fid)
        if f:
            farmers[fid] = f

    wb = Workbook()
    ws = wb.active
    ws.title = "Trip Manifest"
    ws.append([
        "Trip Code", "Session UUID", "Farmer Code", "Farmer Name",
        "Sequence", "Weight (kg)", "Scale Source", "Status", "Captured At",
    ])

    for chunk, farmer_id, session_uuid in rows:
        farmer = farmers.get(farmer_id)
        ws.append([
            trip.trip_code,
            session_uuid,
            farmer.farmer_code if farmer else "",
            farmer.name if farmer else "",
            chunk.sequence_no,
            float(chunk.weight_kg),
            chunk.scale_source,
            chunk.status,
            chunk.captured_at_server.isoformat() if chunk.captured_at_server else "",
        ])

    buf = io.BytesIO()
    wb.save(buf)
    content = buf.getvalue()
    file_hash = hashlib.sha256(content).hexdigest()
    return content, file_hash


async def generate_farmer_reconciliation(db: AsyncSession, trip_id: int) -> tuple[bytes, str]:
    trip = await db.get(Trip, trip_id)
    if trip is None:
        raise ValueError("Trip not found")

    deliveries_result = await db.execute(
        select(Delivery).where(
            Delivery.trip_id == trip_id, Delivery.status == "committed"
        )
    )
    deliveries = list(deliveries_result.scalars().all())

    farmer_ids = {d.farmer_id for d in deliveries}
    farmers = {}
    for fid in farmer_ids:
        f = await db.get(Farmer, fid)
        if f:
            farmers[fid] = f

    wb = Workbook()
    ws = wb.active
    ws.title = "Farmer Reconciliation"
    ws.append([
        "Trip Code", "Farmer Code", "Farmer Name",
        "Total (kg)", "Chunk Count", "Closed At",
    ])

    for d in deliveries:
        farmer = farmers.get(d.farmer_id)
        ws.append([
            trip.trip_code,
            farmer.farmer_code if farmer else "",
            farmer.name if farmer else "",
            float(d.total_kg),
            d.chunk_count,
            d.closed_at.isoformat() if d.closed_at else "",
        ])

    buf = io.BytesIO()
    wb.save(buf)
    content = buf.getvalue()
    file_hash = hashlib.sha256(content).hexdigest()
    return content, file_hash
