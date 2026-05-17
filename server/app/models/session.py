from datetime import datetime

from geoalchemy2 import Geography
from sqlalchemy import BigInteger, DateTime, Index, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class DeliverySession(Base):
    __tablename__ = "delivery_sessions"
    __table_args__ = (
        Index(
            "ix_delivery_sessions_trip_farmer_open",
            "trip_id",
            "farmer_id",
            unique=True,
            postgresql_where="status IN ('open', 'closed')",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    session_uuid: Mapped[str] = mapped_column(String(64), unique=True)
    trip_id: Mapped[int] = mapped_column(BigInteger, index=True)
    farmer_id: Mapped[int] = mapped_column(BigInteger, index=True)
    point_id: Mapped[int] = mapped_column(BigInteger, index=True)
    opened_by: Mapped[int] = mapped_column(BigInteger)
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    opened_gps = mapped_column(Geography("POINT", srid=4326), nullable=True)
    closed_by: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_gps = mapped_column(Geography("POINT", srid=4326), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="open")
    cancel_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    void_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    total_kg: Mapped[float | None] = mapped_column(Numeric(12, 3), nullable=True)
    chunk_count: Mapped[int | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class WeightChunk(Base):
    __tablename__ = "weight_chunks"
    __table_args__ = (Index("ix_weight_chunks_session_seq", "session_id", "sequence_no", unique=True),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    chunk_uuid: Mapped[str] = mapped_column(String(64), unique=True)
    session_id: Mapped[int] = mapped_column(BigInteger, index=True)
    sequence_no: Mapped[int] = mapped_column()
    weight_kg: Mapped[float] = mapped_column(Numeric(12, 3))
    captured_at_device: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    captured_at_server: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    captured_gps = mapped_column(Geography("POINT", srid=4326), nullable=True)
    gps_accuracy_m: Mapped[float | None] = mapped_column(Numeric(8, 2), nullable=True)
    scale_source: Mapped[str] = mapped_column(String(20), default="manual")
    status: Mapped[str] = mapped_column(String(20), default="valid")
    void_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
