from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from sqlalchemy import select

from app.api.v1.routes import auth, exports, flags, reconciliation, registry, sessions, sync, trips
from app.config import settings
from app.database import async_session_factory
from app.models.reference import Staff
from app.services.auth_service import hash_password

structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.dev.ConsoleRenderer(),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(0),
)

log = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    async with async_session_factory() as db:
        result = await db.execute(select(Staff).where(Staff.role == "super_admin"))
        if result.scalar_one_or_none() is None:
            admin = Staff(
                staff_code="SA-001",
                name=settings.super_admin_name,
                phone=settings.super_admin_phone,
                role="super_admin",
                password_hash=hash_password(settings.super_admin_password),
                factory_id=None,
            )
            db.add(admin)
            await db.commit()
            log.info("super_admin_seeded", phone=settings.super_admin_phone)
    yield


app = FastAPI(title="Intake — Tractor Intake System", version="0.1.0", lifespan=lifespan)

app.include_router(auth.router, prefix="/api/v1")
app.include_router(registry.router, prefix="/api/v1")
app.include_router(trips.router, prefix="/api/v1")
app.include_router(sessions.router, prefix="/api/v1")
app.include_router(sync.router, prefix="/api/v1")
app.include_router(reconciliation.router, prefix="/api/v1")
app.include_router(exports.router, prefix="/api/v1")
app.include_router(flags.router, prefix="/api/v1")


@app.get("/api/v1/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
