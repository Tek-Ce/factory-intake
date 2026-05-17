from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.flags import Flag


async def list_flags(
    db: AsyncSession,
    state: str | None = None,
    entity_type: str | None = None,
) -> list[Flag]:
    q = select(Flag)
    if state:
        q = q.where(Flag.state == state)
    if entity_type:
        q = q.where(Flag.entity_type == entity_type)
    q = q.order_by(Flag.detected_at.desc())
    result = await db.execute(q)
    return list(result.scalars().all())


async def get_flag(db: AsyncSession, flag_id: int) -> Flag | None:
    return await db.get(Flag, flag_id)


async def update_flag_state(
    db: AsyncSession,
    flag_id: int,
    new_state: str,
    staff_id: int,
    notes: str | None = None,
) -> Flag:
    flag = await db.get(Flag, flag_id)
    if flag is None:
        raise ValueError("Flag not found")

    valid_transitions = {
        "open": ["investigating", "cleared", "upheld"],
        "investigating": ["cleared", "upheld"],
    }
    allowed = valid_transitions.get(flag.state, [])
    if new_state not in allowed:
        raise ValueError(f"Cannot transition from '{flag.state}' to '{new_state}'")

    from datetime import UTC, datetime
    flag.state = new_state
    flag.disposition_by = staff_id
    flag.disposition_at = datetime.now(UTC)
    flag.disposition_notes = notes
    await db.flush()
    return flag
