from datetime import UTC, datetime, timedelta

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from jose import jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.reference import Staff

ph = PasswordHasher()


def hash_password(password: str) -> str:
    return ph.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    try:
        return ph.verify(hashed, password)
    except VerifyMismatchError:
        return False


def create_access_token(staff_id: int, role: str, factory_id: int | None) -> str:
    expire = datetime.now(UTC) + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {
        "sub": str(staff_id),
        "role": role,
        "factory_id": factory_id,
        "exp": expire,
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def decode_token(token: str) -> dict:
    return jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])


async def authenticate(db: AsyncSession, phone: str, password: str) -> Staff | None:
    result = await db.execute(
        select(Staff).where(Staff.phone == phone, Staff.status == "active")
    )
    staff = result.scalar_one_or_none()
    if staff is None or not verify_password(password, staff.password_hash):
        return None
    return staff
