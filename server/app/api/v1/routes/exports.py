from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import require_role
from app.schemas.auth import StaffClaims
from app.services import export_service

router = APIRouter(prefix="/exports", tags=["exports"])


@router.get("/trip/{trip_id}/manifest")
async def trip_manifest(
    trip_id: int,
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(require_role("supervisor", "manager")),
):
    try:
        content, file_hash = await export_service.generate_trip_manifest(db, trip_id)
        return Response(
            content=content,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f'attachment; filename="trip_{trip_id}_manifest.xlsx"',
                "X-File-Hash": file_hash,
            },
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/trip/{trip_id}/farmer-reconciliation")
async def farmer_reconciliation(
    trip_id: int,
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(require_role("supervisor", "manager")),
):
    try:
        content, file_hash = await export_service.generate_farmer_reconciliation(db, trip_id)
        return Response(
            content=content,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f'attachment; filename="trip_{trip_id}_farmer_recon.xlsx"',
                "X-File-Hash": file_hash,
            },
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
