from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.sync import SyncEvent


async def process_batch(
    db: AsyncSession, device_id: str, events: list[dict]
) -> list[dict]:
    results = []
    for event in events:
        event_uuid = event["event_uuid"]

        dup = await db.execute(
            select(SyncEvent).where(SyncEvent.event_uuid == event_uuid)
        )
        existing = dup.scalar_one_or_none()
        if existing is not None:
            results.append({
                "event_uuid": event_uuid,
                "status": "duplicate",
                "server_id": existing.id,
            })
            continue

        try:
            sync_event = SyncEvent(
                device_id=device_id,
                event_uuid=event_uuid,
                event_type=event.get("event_type", "unknown"),
                payload=event.get("payload", {}),
                device_seq_no=event.get("device_seq_no", 0),
                state="applied",
            )
            db.add(sync_event)
            await db.flush()
            results.append({
                "event_uuid": event_uuid,
                "status": "applied",
                "server_id": sync_event.id,
            })
        except Exception as e:
            results.append({
                "event_uuid": event_uuid,
                "status": "rejected",
                "reason": str(e),
            })

    return results
