from __future__ import annotations

import uuid
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException
from app.models.customer import Customer


async def create_customer(
    db: AsyncSession,
    *,
    name: str,
    email: str,
    phone_number: Optional[str],
    created_by_id: uuid.UUID,
) -> Customer:
    existing = await db.execute(select(Customer).where(Customer.email == email))
    if existing.scalars().first() is not None:
        raise AppException(
            status_code=409,
            detail=f"A customer with email '{email}' already exists.",
        )

    customer = Customer(
        name=name,
        email=email,
        phone_number=phone_number,
        created_by_id=created_by_id,
    )
    db.add(customer)
    await db.flush()
    await db.refresh(customer)
    return customer


async def get_all_customers(db: AsyncSession) -> list[Customer]:
    result = await db.execute(select(Customer).order_by(Customer.id))
    return list(result.scalars().all())


async def get_customer_by_id(db: AsyncSession, customer_id: int) -> Customer | None:
    result = await db.execute(select(Customer).where(Customer.id == customer_id))
    return result.scalars().first()


async def delete_customer(db: AsyncSession, customer_id: int) -> None:
    customer = await get_customer_by_id(db, customer_id)
    if customer is None:
        raise AppException(status_code=404, detail=f"Customer {customer_id} not found.")
    await db.delete(customer)
    await db.flush()
