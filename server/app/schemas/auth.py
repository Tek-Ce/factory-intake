from pydantic import BaseModel


class LoginRequest(BaseModel):
    phone: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    staff_id: int
    role: str
    name: str
    factory_id: int | None = None


class StaffClaims(BaseModel):
    staff_id: int
    role: str
    factory_id: int | None = None
