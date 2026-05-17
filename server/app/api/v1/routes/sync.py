from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import get_current_staff
from app.schemas.auth import StaffClaims
from app.schemas.sync import SyncBatchRequest
from app.services import sync_service

router = APIRouter(prefix="/sync", tags=["sync"])


@router.post("/batch", response_model=dict)
async def sync_batch(
    body: SyncBatchRequest,
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(get_current_staff),
):
    results = await sync_service.process_batch(db, body.device_id, body.events)
    return {"status": "success", "data": results}
