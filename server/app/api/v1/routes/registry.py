from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import require_role
from app.schemas.auth import StaffClaims
from app.schemas.registry import (
    FactoryCreate,
    FactoryOut,
    FarmerCreate,
    FarmerOut,
    PickingPointCreate,
    PickingPointOut,
    RouteCreate,
    RouteOut,
    StaffCreate,
    StaffOut,
    TractorCreate,
    TractorOut,
)
from app.services import registry_service

router = APIRouter(prefix="/registry", tags=["registry"])


@router.post("/factories", response_model=dict)
async def create_factory(
    body: FactoryCreate,
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(require_role("manager", "super_admin")),
):
    obj = await registry_service.create_factory(db, body)
    return {"status": "success", "data": FactoryOut.model_validate(obj).model_dump()}


@router.get("/factories", response_model=dict)
async def list_factories(
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(require_role("manager", "super_admin")),
):
    items = await registry_service.list_factories(db)
    return {"status": "success", "data": [FactoryOut.model_validate(i).model_dump() for i in items]}


@router.delete("/factories/{factory_id}", response_model=dict)
async def delete_factory(
    factory_id: int,
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(require_role("super_admin")),
):
    try:
        obj = await registry_service.deactivate_factory(db, factory_id)
        return {"status": "success", "data": FactoryOut.model_validate(obj).model_dump()}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/routes", response_model=dict)
async def create_route(
    body: RouteCreate,
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(require_role("manager")),
):
    obj = await registry_service.create_route(db, body)
    return {"status": "success", "data": RouteOut.model_validate(obj).model_dump()}


@router.get("/routes", response_model=dict)
async def list_routes(
    factory_id: int | None = Query(None),
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(require_role("manager", "supervisor")),
):
    fid = factory_id or staff.factory_id
    if not fid:
        items = await registry_service.list_all_routes(db)
    else:
        items = await registry_service.list_routes(db, fid)
    return {"status": "success", "data": [RouteOut.model_validate(i).model_dump() for i in items]}


@router.post("/picking-points", response_model=dict)
async def create_picking_point(
    body: PickingPointCreate,
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(require_role("manager")),
):
    obj = await registry_service.create_picking_point(db, body)
    return {"status": "success", "data": PickingPointOut.model_validate(obj).model_dump()}


@router.get("/picking-points", response_model=dict)
async def list_picking_points(
    route_id: int,
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(require_role("manager", "supervisor", "clerk")),
):
    items = await registry_service.list_picking_points(db, route_id)
    return {
        "status": "success",
        "data": [PickingPointOut.model_validate(i).model_dump() for i in items],
    }


@router.post("/farmers", response_model=dict)
async def create_farmer(
    body: FarmerCreate,
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(require_role("manager")),
):
    obj = await registry_service.create_farmer(db, body)
    return {"status": "success", "data": FarmerOut.model_validate(obj).model_dump()}


@router.get("/farmers", response_model=dict)
async def list_farmers(
    factory_id: int | None = Query(None),
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(require_role("manager", "supervisor", "clerk")),
):
    fid = factory_id or staff.factory_id
    if not fid:
        items = await registry_service.list_all_farmers(db)
    else:
        items = await registry_service.list_farmers(db, fid)
    return {"status": "success", "data": [FarmerOut.model_validate(i).model_dump() for i in items]}


@router.post("/staff", response_model=dict)
async def create_staff(
    body: StaffCreate,
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(require_role("manager", "super_admin")),
):
    if body.role == "super_admin" and staff.role != "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only super_admin can create another super_admin",
        )
    if body.role == "manager" and staff.role not in ("super_admin", "manager"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only super_admin or manager can create managers",
        )
    if body.role not in ("super_admin",) and not body.factory_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="factory_id is required for non-super_admin staff",
        )
    obj = await registry_service.create_staff(db, body)
    return {"status": "success", "data": StaffOut.model_validate(obj).model_dump()}


@router.get("/staff", response_model=dict)
async def list_staff(
    factory_id: int | None = Query(None),
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(require_role("manager", "supervisor")),
):
    fid = factory_id or staff.factory_id
    if not fid:
        items = await registry_service.list_all_staff(db)
    else:
        items = await registry_service.list_staff(db, fid)
    return {"status": "success", "data": [StaffOut.model_validate(i).model_dump() for i in items]}


@router.post("/tractors", response_model=dict)
async def create_tractor(
    body: TractorCreate,
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(require_role("manager")),
):
    obj = await registry_service.create_tractor(db, body)
    return {"status": "success", "data": TractorOut.model_validate(obj).model_dump()}


@router.get("/tractors", response_model=dict)
async def list_tractors(
    db: AsyncSession = Depends(get_db),
    staff: StaffClaims = Depends(require_role("manager", "supervisor")),
):
    items = await registry_service.list_tractors(db)
    return {"status": "success", "data": [TractorOut.model_validate(i).model_dump() for i in items]}
