from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException
from app.models.user import User
from app.auth.service import hash_password


async def get_user_by_email(db: AsyncSession, email: str) -> User | None:

    result = await db.execute(select(User).where(User.email == email))
    return result.scalars().first()


async def get_user_by_id(db: AsyncSession, user_id: uuid.UUID) -> User | None:

    result = await db.execute(select(User).where(User.id == user_id))
    return result.scalars().first()


async def create_user(
    db: AsyncSession,
    *,
    email: str,
    first_name: str,
    last_name: str,
    plain_password: str,
) -> User:

    existing = await get_user_by_email(db, email)
    if existing is not None:
        raise AppException(
            status_code=409,
            detail=f"A user with email '{email}' already exists.",
        )

    user = User(
        email=email,
        first_name=first_name,
        last_name=last_name,
        hashed_password=hash_password(plain_password),
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)
    return user
