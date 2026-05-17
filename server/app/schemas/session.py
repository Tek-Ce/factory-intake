from datetime import datetime

from pydantic import BaseModel


class SessionOpen(BaseModel):
    session_uuid: str
    trip_id: int
    farmer_id: int
    point_id: int
    gps_latitude: float | None = None
    gps_longitude: float | None = None
    gps_accuracy_m: float | None = None


class SessionOut(BaseModel):
    id: int
    session_uuid: str
    trip_id: int
    farmer_id: int
    point_id: int
    status: str
    total_kg: float | None
    chunk_count: int | None
    opened_at: datetime
    closed_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ChunkAdd(BaseModel):
    chunk_uuid: str
    session_id: int
    sequence_no: int
    weight_kg: float
    captured_at_device: datetime | None = None
    gps_latitude: float | None = None
    gps_longitude: float | None = None
    gps_accuracy_m: float | None = None
    scale_source: str = "manual"


class ChunkOut(BaseModel):
    id: int
    chunk_uuid: str
    session_id: int
    sequence_no: int
    weight_kg: float
    scale_source: str
    status: str
    captured_at_server: datetime
    created_at: datetime

    model_config = {"from_attributes": True}


class SessionClose(BaseModel):
    session_id: int
    gps_latitude: float | None = None
    gps_longitude: float | None = None


class OverrideRequest(BaseModel):
    target_type: str
    target_id: int
    reason: str
