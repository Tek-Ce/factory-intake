from pydantic import BaseModel


class SyncBatchRequest(BaseModel):
    device_id: str
    events: list[dict]


class SyncEventResult(BaseModel):
    event_uuid: str
    status: str
    server_id: int | None = None
    reason: str | None = None
