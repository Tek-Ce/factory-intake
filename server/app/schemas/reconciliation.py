from pydantic import BaseModel


class WeighbridgeEntry(BaseModel):
    weighbridge_kg: float


class ReconcileRequest(BaseModel):
    notes: str | None = None
