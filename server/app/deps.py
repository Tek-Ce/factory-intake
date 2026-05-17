from collections.abc import Callable

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.auth import StaffClaims
from app.services.auth_service import decode_token

security = HTTPBearer()


async def get_session(db: AsyncSession = Depends(get_db)) -> AsyncSession:
    return db


async def get_current_staff(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> StaffClaims:
    try:
        payload = decode_token(credentials.credentials)
        return StaffClaims(
            staff_id=int(payload["sub"]),
            role=payload["role"],
            factory_id=payload.get("factory_id"),
        )
    except (JWTError, KeyError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )


def require_role(*roles: str) -> Callable:
    async def checker(
        staff: StaffClaims = Depends(get_current_staff),
    ) -> StaffClaims:
        if staff.role == "super_admin":
            return staff
        if staff.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{staff.role}' not permitted. Required: {', '.join(roles)}",
            )
        return staff

    return checker
