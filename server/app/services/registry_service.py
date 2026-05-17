from geoalchemy2.elements import WKTElement
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.reference import Factory, Farmer, PickingPoint, Route, Staff, Tractor
from app.schemas.registry import (
    FactoryCreate,
    FarmerCreate,
    PickingPointCreate,
    RouteCreate,
    StaffCreate,
    TractorCreate,
)
from app.services.auth_service import hash_password


def _point(lat: float | None, lon: float | None):
    if lat is not None and lon is not None:
        return WKTElement(f"POINT({lon} {lat})", srid=4326)
    return None


async def create_factory(db: AsyncSession, data: FactoryCreate) -> Factory:
    obj = Factory(
        name=data.name,
        code=data.code,
        location=_point(data.latitude, data.longitude),
    )
    db.add(obj)
    await db.flush()
    return obj


async def list_factories(db: AsyncSession) -> list[Factory]:
    result = await db.execute(select(Factory).where(Factory.status == "active"))
    return list(result.scalars().all())


async def get_factory(db: AsyncSession, factory_id: int) -> Factory | None:
    return await db.get(Factory, factory_id)


async def create_route(db: AsyncSession, data: RouteCreate) -> Route:
    obj = Route(factory_id=data.factory_id, name=data.name)
    db.add(obj)
    await db.flush()
    return obj


async def list_routes(db: AsyncSession, factory_id: int) -> list[Route]:
    result = await db.execute(
        select(Route).where(Route.factory_id == factory_id, Route.status == "active")
    )
    return list(result.scalars().all())


async def list_all_routes(db: AsyncSession) -> list[Route]:
    result = await db.execute(select(Route).where(Route.status == "active"))
    return list(result.scalars().all())


async def create_picking_point(db: AsyncSession, data: PickingPointCreate) -> PickingPoint:
    obj = PickingPoint(
        route_id=data.route_id,
        name=data.name,
        gps=_point(data.latitude, data.longitude),
        radius_m=data.radius_m,
        sequence_no=data.sequence_no,
    )
    db.add(obj)
    await db.flush()
    return obj


async def list_picking_points(db: AsyncSession, route_id: int) -> list[PickingPoint]:
    result = await db.execute(
        select(PickingPoint).where(
            PickingPoint.route_id == route_id, PickingPoint.status == "active"
        )
    )
    return list(result.scalars().all())


async def create_farmer(db: AsyncSession, data: FarmerCreate) -> Farmer:
    obj = Farmer(
        farmer_code=data.farmer_code,
        name=data.name,
        phone=data.phone,
        national_id_hash=data.national_id_hash,
        factory_id=data.factory_id,
        home_gps=_point(data.latitude, data.longitude),
        expected_yield_min=data.expected_yield_min,
        expected_yield_max=data.expected_yield_max,
    )
    db.add(obj)
    await db.flush()
    return obj


async def list_farmers(db: AsyncSession, factory_id: int) -> list[Farmer]:
    result = await db.execute(
        select(Farmer).where(Farmer.factory_id == factory_id, Farmer.status == "active")
    )
    return list(result.scalars().all())


async def list_all_farmers(db: AsyncSession) -> list[Farmer]:
    result = await db.execute(select(Farmer).where(Farmer.status == "active"))
    return list(result.scalars().all())


async def get_farmer(db: AsyncSession, farmer_id: int) -> Farmer | None:
    return await db.get(Farmer, farmer_id)


async def create_staff(db: AsyncSession, data: StaffCreate) -> Staff:
    obj = Staff(
        staff_code=data.staff_code,
        name=data.name,
        phone=data.phone,
        role=data.role,
        password_hash=hash_password(data.password),
        factory_id=data.factory_id,
    )
    db.add(obj)
    await db.flush()
    return obj


async def list_staff(db: AsyncSession, factory_id: int) -> list[Staff]:
    result = await db.execute(
        select(Staff).where(Staff.factory_id == factory_id, Staff.status == "active")
    )
    return list(result.scalars().all())


async def list_all_staff(db: AsyncSession) -> list[Staff]:
    result = await db.execute(select(Staff).where(Staff.status == "active"))
    return list(result.scalars().all())


async def create_tractor(db: AsyncSession, data: TractorCreate) -> Tractor:
    obj = Tractor(
        registration_no=data.registration_no,
        capacity_kg=data.capacity_kg,
    )
    db.add(obj)
    await db.flush()
    return obj


async def list_tractors(db: AsyncSession) -> list[Tractor]:
    result = await db.execute(select(Tractor).where(Tractor.status == "active"))
    return list(result.scalars().all())


async def deactivate_factory(db: AsyncSession, factory_id: int) -> Factory:
    factory = await db.get(Factory, factory_id)
    if factory is None:
        raise ValueError("Factory not found")

    route_ids_result = await db.execute(
        select(Route.id).where(Route.factory_id == factory_id)
    )
    route_ids = [r for (r,) in route_ids_result.all()]

    if route_ids:
        await db.execute(
            update(PickingPoint)
            .where(PickingPoint.route_id.in_(route_ids))
            .values(status="inactive")
        )

    await db.execute(
        update(Route).where(Route.factory_id == factory_id).values(status="inactive")
    )
    await db.execute(
        update(Farmer).where(Farmer.factory_id == factory_id).values(status="inactive")
    )
    await db.execute(
        update(Staff)
        .where(Staff.factory_id == factory_id, Staff.role != "super_admin")
        .values(status="inactive")
    )
    await db.execute(
        update(Tractor).values(status="inactive")
    )

    factory.status = "inactive"
    await db.flush()
    return factory
