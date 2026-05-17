from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Delivery(Base):
    __tablename__ = "deliveries"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    delivery_code: Mapped[str] = mapped_column(String(50), unique=True)
    session_id: Mapped[int] = mapped_column(BigInteger, unique=True)
    trip_id: Mapped[int] = mapped_column(BigInteger, index=True)
    farmer_id: Mapped[int] = mapped_column(BigInteger, index=True)
    point_id: Mapped[int] = mapped_column(BigInteger, index=True)
    total_kg: Mapped[float] = mapped_column(Numeric(12, 3))
    chunk_count: Mapped[int] = mapped_column()
    closed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    flags: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="committed")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class ManagerOverride(Base):
    __tablename__ = "manager_overrides"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    actor_id: Mapped[int] = mapped_column(BigInteger, index=True)
    target_type: Mapped[str] = mapped_column(String(50))
    target_id: Mapped[int] = mapped_column(BigInteger)
    reason: Mapped[str] = mapped_column(Text)
    review_state: Mapped[str] = mapped_column(String(20), default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
