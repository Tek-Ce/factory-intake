from datetime import datetime

from pydantic import BaseModel


class FlagOut(BaseModel):
    id: int
    entity_type: str
    entity_id: int
    rule_code: str
    severity: str
    message: str
    state: str
    detected_at: datetime
    disposition_by: int | None
    disposition_at: datetime | None
    disposition_notes: str | None

    model_config = {"from_attributes": True}


class FlagUpdate(BaseModel):
    state: str
    notes: str | None = None
