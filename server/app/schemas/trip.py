from datetime import datetime

from pydantic import BaseModel


class TripDispatch(BaseModel):
    route_id: int
    tractor_id: int
    scheduled_date: datetime
    clerk_id: int
    driver_id: int
    supervisor_id: int


class TripOut(BaseModel):
    id: int
    trip_code: str
    route_id: int
    tractor_id: int
    scheduled_date: datetime
    status: str
    opened_at: datetime | None
    closed_at: datetime | None
    reconciled_at: datetime | None
    weighbridge_kg: float | None
    reconciliation_variance_kg: float | None
    created_at: datetime

    model_config = {"from_attributes": True}


class TripOpen(BaseModel):
    gps_latitude: float | None = None
    gps_longitude: float | None = None
