from datetime import datetime

from pydantic import BaseModel


class FactoryCreate(BaseModel):
    name: str
    code: str
    latitude: float | None = None
    longitude: float | None = None


class FactoryOut(BaseModel):
    id: int
    name: str
    code: str
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class RouteCreate(BaseModel):
    factory_id: int
    name: str


class RouteOut(BaseModel):
    id: int
    factory_id: int
    name: str
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class PickingPointCreate(BaseModel):
    route_id: int
    name: str
    latitude: float | None = None
    longitude: float | None = None
    radius_m: float = 100.0
    sequence_no: int = 0


class PickingPointOut(BaseModel):
    id: int
    route_id: int
    name: str
    radius_m: float
    sequence_no: int
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class FarmerCreate(BaseModel):
    farmer_code: str
    name: str
    phone: str | None = None
    national_id_hash: str | None = None
    factory_id: int
    latitude: float | None = None
    longitude: float | None = None
    expected_yield_min: float = 0
    expected_yield_max: float = 500


class FarmerOut(BaseModel):
    id: int
    farmer_code: str
    name: str
    phone: str | None
    factory_id: int
    expected_yield_min: float
    expected_yield_max: float
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class StaffCreate(BaseModel):
    staff_code: str
    name: str
    phone: str
    role: str
    password: str
    factory_id: int | None = None


class StaffOut(BaseModel):
    id: int
    staff_code: str
    name: str
    phone: str
    role: str
    factory_id: int | None
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class TractorCreate(BaseModel):
    registration_no: str
    capacity_kg: float


class TractorOut(BaseModel):
    id: int
    registration_no: str
    capacity_kg: float
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class Envelope(BaseModel):
    status: str = "success"
    data: dict | list | None = None


class ErrorResponse(BaseModel):
    status: str = "error"
    code: str
    message: str
    details: dict | None = None
