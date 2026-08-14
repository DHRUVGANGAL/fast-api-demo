from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.service import verify_password
from app.core.exceptions import AppException
from app.models.user import User
from app.services.user_service import get_user_by_email


async def authenticate_user(
    db: AsyncSession,
    email: str,
    password: str,
) -> User:
    user = await get_user_by_email(db, email)

    if user is None or not verify_password(password, user.hashed_password):
        raise AppException(
            status_code=401,
            detail="Incorrect email or password.",
        )

    if not user.is_active:
        raise AppException(
            status_code=403,
            detail="This account has been deactivated.",
        )

    return user
